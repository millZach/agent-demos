"""look.py - the drawn look of the anime remake, shared by every scene.

Cycles, emission only: the shader works out the light itself, so pictures are clean at few samples.
  toon(...)      cel material: lit / shade / deep tones, raycast cast shadow, warm rim, cool bounce, gradient
  outline(...)   ink line as a shell (geometry nodes), width measured on the picture, steady in motion
  crease(...)    ink on hard edges (machines, stone)
  lights()       one shared node group with sun, rim and aura; keyframe it once for a whole shot
  water(...)     the mirror lake
Units: metres. Z up. The sun sits on the horizon at +Y. Characters' toes point -Y at rest.
"""
import bpy, math
from mathutils import Vector

# ---------- palette (sRGB hex), taken from the first film and widened ----------
PAL = dict(
    ink='#1c1430', ink_warm='#3a1a22',
    skin='#e2a26f', skin_s='#a85c4c', skin_d='#6b3345',
    hair='#58e0c0', hair_s='#1f8f97', hair_d='#155a74', hair_h='#d9fff0',
    scarf='#e3264f', scarf_s='#99143f', scarf_d='#5a0c35',
    vest='#f7eedd', vest_s='#a99fc4', vest_d='#6f659c',
    tank='#2b2c42', tank_s='#191a30', tank_d='#0e0f22',
    pants='#7a4294', pants_s='#472563', pants_d='#2a1546',
    leather='#5a3a34', leather_s='#35212b', leather_d='#1d1220',
    boot='#4a4350', boot_s='#2a2536', boot_d='#171425',
    gaunt='#3fa596', gaunt_s='#1f6470', gaunt_d='#123c50',
    brass='#eeb863', brass_s='#a8623c', brass_d='#5f3130',
    glow='#8dffe6',
    robe='#3a4680', robe_s='#1f2454', robe_d='#121338',
    red='#d22a3a', red_s='#861530', red_d='#4a0a26',
    bone='#f6ecd2', bone_s='#a69ac8', bone_d='#635996',
    beard='#fbf7f0', beard_s='#b3abd8', beard_d='#7770b0',
    bead='#9a5230', bead_s='#5a2a28', bead_d='#2f1420',
    rope='#e6c68c', rope_s='#a0785c', rope_d='#5c3f44',
    wrap='#ece2cf', wrap_s='#a095ba', wrap_d='#67608f',
    sun='#fff2c0', rim='#ffe2a0', sky_fill='#5a7fc0',
)


def lin(h, a=1.0):
    """sRGB hex to linear rgba"""
    if not isinstance(h, str):
        return (h[0], h[1], h[2], a)
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    return (*out, a)


# ---------- small helper to write node trees ----------
class NT:
    def __init__(self, tree):
        self.t = tree

    def n(self, kind, **kw):
        node = self.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(node, k, v)
        return node

    def l(self, a, b):
        self.t.links.new(a, b)

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def m(self, op, a, b=None, c=None, clamp=False):
        x = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(x.inputs[i], v)
        return x.outputs[0]

    def v(self, op, a, b=None, s=None):
        x = self.n('ShaderNodeVectorMath', operation=op)
        self.put(x.inputs[0], a)
        if b is not None:
            self.put(x.inputs[1], b)
        if s is not None:
            self.put(x.inputs['Scale'], s)
        return x.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else x.outputs[0]

    def step(self, x, edge, soft):
        """soft step: 0 below edge, 1 above, `soft` wide"""
        lo = self.m('SUBTRACT', edge, soft) if isinstance(edge, bpy.types.NodeSocket) else edge - soft
        hi = self.m('ADD', edge, soft) if isinstance(edge, bpy.types.NodeSocket) else edge + soft
        r = self.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        self.put(r.inputs['Value'], x)
        self.put(r.inputs['From Min'], lo)
        self.put(r.inputs['From Max'], hi)
        return r.outputs[0]

    def mix(self, f, a, b, blend='MIX'):
        x = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend, clamp_factor=True)
        self.put(x.inputs[0], f)
        self.put(x.inputs[6], a)
        self.put(x.inputs[7], b)
        return x.outputs[2]


# ---------- the shared light ----------
def lights():
    """node group every material reads. Values are plain nodes, so they can be keyframed per shot:
    key_dir (towards the light), rim_dir, key_col, rim_col, shade_tint, aura_pos, aura_pow, aura_col, flash"""
    g = bpy.data.node_groups.get('LIGHTS')
    if g:
        return g
    g = bpy.data.node_groups.new('LIGHTS', 'ShaderNodeTree')
    t = NT(g)
    out = t.n('NodeGroupOutput')
    out.name = 'out'

    def add(name, kind, val):
        s = g.interface.new_socket(name, in_out='OUTPUT', socket_type={'V': 'NodeSocketVector', 'C': 'NodeSocketColor', 'F': 'NodeSocketFloat'}[kind])
        if kind == 'V':
            n = t.n('ShaderNodeCombineXYZ')
            for i in range(3):
                n.inputs[i].default_value = val[i]
            o = n.outputs[0]
        elif kind == 'C':
            n = t.n('ShaderNodeRGB')
            n.outputs[0].default_value = val
            o = n.outputs[0]
        else:
            n = t.n('ShaderNodeValue')
            n.outputs[0].default_value = val
            o = n.outputs[0]
        n.name = name
        t.l(o, out.inputs[name])
    add('key_dir', 'V', Vector((-.55, .35, .62)).normalized())
    add('rim_dir', 'V', Vector((.35, .90, .25)).normalized())
    add('key_col', 'C', (1.0, .93, .80, 1))
    add('rim_col', 'C', lin(PAL['rim']))
    add('shade_tint', 'C', (1, 1, 1, 1))
    add('aura_pos', 'V', (0, 0, 1))
    add('aura_pow', 'F', 0.0)
    add('aura_col', 'C', lin(PAL['glow']))
    add('rim_pow', 'F', 1.0)
    return g


def set_light(name, val, frame=None):
    """set (and keyframe) one value of the shared light"""
    n = lights().nodes[name]
    if n.type == 'COMBXYZ':
        for i in range(3):
            n.inputs[i].default_value = val[i]
            if frame is not None:
                n.inputs[i].keyframe_insert('default_value', frame=frame)
    else:
        n.outputs[0].default_value = val
        if frame is not None:
            n.outputs[0].keyframe_insert('default_value', frame=frame)


# ---------- cel material ----------
def toon(name, lit, shade, deep=None, edge=.08, soft=.012, deep_edge=-.55, rim=1.0, rim_w=.42, spec=None, spec_pow=.86,
         band=None, cast=True, tex=None, grad=None, glow=0.0, line=None, bump=None, ao=0.0, normal='tn', cast_len=6.0, cast_bias=.004, bounce=.25):
    """lit/shade/deep: hex or linear colours, or a socket factory f(nt)->socket for painted ones.
    edge: where light turns to shade (N.L). normal: name of the smoothed normal attribute, '' for the real one.
    spec: colour of a hard highlight. band: colour of the hair ring. grad: (hex, z0, z1, strength) tints from z0 to z1 (world height)
    tex: f(nt) -> (factor socket, colour) painted over the base before light."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    m.node_tree.nodes.clear()
    t = NT(m.node_tree)
    L = t.n('ShaderNodeGroup', node_tree=lights())
    geo = t.n('ShaderNodeNewGeometry')
    if normal:
        at = t.n('ShaderNodeAttribute', attribute_name=normal)
        ln = t.v('LENGTH', at.outputs['Vector'])
        has = t.m('GREATER_THAN', ln, .2)
        mx = t.n('ShaderNodeMix', data_type='VECTOR')
        t.put(mx.inputs[0], has)
        t.l(geo.outputs['Normal'], mx.inputs[4])
        t.l(at.outputs['Vector'], mx.inputs[5])
        N = t.v('NORMALIZE', mx.outputs[1])
    else:
        N = geo.outputs['Normal']
    if bump:
        N = bump(t, N)
    P = geo.outputs['Position']
    V = geo.outputs['Incoming']
    col = lambda c: c(t) if callable(c) else lin(c)
    ndl = t.v('DOT_PRODUCT', N, L.outputs['key_dir'])
    if ao:
        a = t.n('ShaderNodeAttribute', attribute_name='occ')
        ndl = t.m('SUBTRACT', ndl, t.m('MULTIPLY', a.outputs['Fac'], ao))
    f = t.step(ndl, edge, soft)
    if cast:
        # real shadow, asked with one ray from slightly above the skin
        o = t.v('ADD', P, t.v('SCALE', geo.outputs['True Normal'], s=cast_bias))
        rc = t.n('ShaderNodeRaycast')
        t.l(o, rc.inputs['Position'])
        t.l(L.outputs['key_dir'], rc.inputs['Direction'])
        rc.inputs['Length'].default_value = cast_len
        f = t.m('MULTIPLY', f, t.m('SUBTRACT', 1.0, rc.outputs['Is Hit']))
    base = t.mix(1.0, col(lit), L.outputs['key_col'], 'MULTIPLY')
    sh = col(shade)
    if deep is not None:
        d = t.step(ndl, deep_edge, soft * 1.6)
        sh = t.mix(d, col(deep), sh)
    if bounce:
        # light thrown back up by the lake: undersides warm a little
        up = t.n('ShaderNodeSeparateXYZ')
        t.l(N, up.inputs[0])
        b = t.m('MULTIPLY', t.m('MULTIPLY', up.outputs[2], -1.0, clamp=True), bounce)
        sh = t.mix(b, sh, lin('#e0805e'))
    sh = t.mix(1.0, sh, L.outputs['shade_tint'], 'MULTIPLY')
    c = t.mix(f, sh, base)
    if grad:
        gc, z0, z1, gs = grad
        s = t.n('ShaderNodeSeparateXYZ')
        t.l(P, s.inputs[0])
        r = t.n('ShaderNodeMapRange')
        t.l(s.outputs[2], r.inputs['Value'])
        r.inputs['From Min'].default_value = z0
        r.inputs['From Max'].default_value = z1
        c = t.mix(t.m('MULTIPLY', r.outputs[0], gs), c, lin(gc), 'SOFT_LIGHT')
    facing = t.v('DOT_PRODUCT', N, V)
    if rim:
        # hot edge from the sun behind them
        fr = t.m('SUBTRACT', 1.0, facing, clamp=True)
        rl = t.v('DOT_PRODUCT', N, L.outputs['rim_dir'])
        w = t.m('MULTIPLY', t.step(fr, 1.0 - rim_w, .03), t.step(rl, .12, .05))
        w = t.m('MULTIPLY', w, t.m('MULTIPLY', L.outputs['rim_pow'], rim), clamp=True)
        c = t.mix(w, c, L.outputs['rim_col'])
    if spec:
        H = t.v('NORMALIZE', t.v('ADD', L.outputs['key_dir'], V))
        s = t.step(t.v('DOT_PRODUCT', N, H), spec_pow, .012)
        c = t.mix(t.m('MULTIPLY', s, f), c, col(spec))
    if band:
        # the ring of light on drawn hair, broken into strands by attribute `lock`
        at = t.n('ShaderNodeAttribute', attribute_name='band')
        w = t.step(at.outputs['Fac'], .5, .05)
        c = t.mix(t.m('MULTIPLY', w, t.m('ADD', .35, t.m('MULTIPLY', f, .65))), c, col(band))
    # light of the aura
    d = t.v('SUBTRACT', L.outputs['aura_pos'], P)
    dn = t.v('NORMALIZE', d)
    au = t.step(t.v('DOT_PRODUCT', N, dn), .30, .05)
    au = t.m('MULTIPLY', au, L.outputs['aura_pow'], clamp=True)
    c = t.mix(au, c, t.mix(.55, c, L.outputs['aura_col'], 'SCREEN'))
    if tex:
        c = tex(t, c, f)
    em = t.n('ShaderNodeEmission')
    t.put(em.inputs[0], c)
    em.inputs[1].default_value = 1.0 + glow
    o = t.n('ShaderNodeOutputMaterial')
    t.l(em.outputs[0], o.inputs[0])
    m['line'] = line or PAL['ink']
    return m


def flat(name, colour, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    t = NT(m.node_tree)
    em = t.n('ShaderNodeEmission')
    t.put(em.inputs[0], colour(t) if callable(colour) else lin(colour))
    em.inputs[1].default_value = strength
    o = t.n('ShaderNodeOutputMaterial')
    t.l(em.outputs[0], o.inputs[0])
    return m


def ink(name='INK', colour=None):
    """material of the shell: only the side turned away from the viewer is drawn"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    t = NT(m.node_tree)
    em = t.n('ShaderNodeEmission')
    em.inputs[0].default_value = lin(colour or PAL['ink'])
    tr = t.n('ShaderNodeBsdfTransparent')
    geo = t.n('ShaderNodeNewGeometry')
    mx = t.n('ShaderNodeMixShader')
    t.l(geo.outputs['Backfacing'], mx.inputs[0])
    t.l(em.outputs[0], mx.inputs[1])
    t.l(tr.outputs[0], mx.inputs[2])
    o = t.n('ShaderNodeOutputMaterial')
    t.l(mx.outputs[0], o.inputs[0])
    return m


# ---------- ink lines ----------
def _gn(name):
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    return g


def outline_group():
    """shell round the finished (posed, simulated) mesh. Width is in thousandths of the picture height,
    so lines keep their weight in close-ups and far shots; attribute `lw` (0..2, default 1) thickens or thins it."""
    g = bpy.data.node_groups.get('OUTLINE')
    if g:
        return g
    g = _gn('OUTLINE')
    for n, k, d in (('Width', 'NodeSocketFloat', 2.2), ('Blur', 'NodeSocketInt', 0), ('Face normals', 'NodeSocketInt', 0),
                    ('Max', 'NodeSocketFloat', .03), ('Material', 'NodeSocketMaterial', None)):
        s = g.interface.new_socket(n, in_out='INPUT', socket_type=k)
        if d is not None:
            s.default_value = d
    N = g.nodes
    L = g.links

    def n(k, **kw):
        x = N.new(k)
        for a, b in kw.items():
            setattr(x, a, b)
        return x
    gi, go = n('NodeGroupInput'), n('NodeGroupOutput')
    # smoothed normal for clean light on faces: weight attribute `nb` says where
    nor = n('GeometryNodeInputNormal')
    bl = n('GeometryNodeBlurAttribute', data_type='FLOAT_VECTOR')
    L.new(nor.outputs[0], bl.inputs['Value'])
    L.new(gi.outputs['Face normals'], bl.inputs['Iterations'])
    nb = n('GeometryNodeInputNamedAttribute', data_type='FLOAT')
    nb.inputs[0].default_value = 'nb'
    sw = n('GeometryNodeSwitch', input_type='FLOAT')
    L.new(nb.outputs['Exists'], sw.inputs[0])
    sw.inputs[1].default_value = 1.0
    L.new(nb.outputs[0], sw.inputs[2])
    L.new(sw.outputs[0], bl.inputs['Weight'])
    st = n('GeometryNodeStoreNamedAttribute', data_type='FLOAT_VECTOR', domain='POINT')
    st.inputs['Name'].default_value = 'tn'
    L.new(gi.outputs[0], st.inputs[0])
    L.new(bl.outputs[0], st.inputs['Value'])
    # distance to the camera -> metres per picture height
    cam = n('GeometryNodeInputActiveCamera')
    ob = n('GeometryNodeObjectInfo', transform_space='RELATIVE')
    L.new(cam.outputs[0], ob.inputs[0])
    ci = n('GeometryNodeCameraInfo')
    L.new(cam.outputs[0], ci.inputs[0])
    pos = n('GeometryNodeInputPosition')
    ds = n('ShaderNodeVectorMath', operation='DISTANCE')
    L.new(pos.outputs[0], ds.inputs[0])
    L.new(ob.outputs['Location'], ds.inputs[1])
    # picture height at distance 1 = sensor / focal * aspect ; focal length in mm, 36 mm wide sensor, 16:9
    fl = n('ShaderNodeMath', operation='DIVIDE')
    fl.inputs[0].default_value = 36.0 * 9 / 16
    L.new([o for o in ci.outputs if 'Focal' in o.name][0], fl.inputs[1])
    a = n('ShaderNodeMath', operation='MULTIPLY')
    L.new(ds.outputs['Value'], a.inputs[0])
    L.new(fl.outputs[0], a.inputs[1])
    b = n('ShaderNodeMath', operation='MULTIPLY')
    L.new(a.outputs[0], b.inputs[0])
    L.new(gi.outputs['Width'], b.inputs[1])
    c = n('ShaderNodeMath', operation='MULTIPLY')
    L.new(b.outputs[0], c.inputs[0])
    c.inputs[1].default_value = .001
    mn = n('ShaderNodeMath', operation='MINIMUM')
    L.new(c.outputs[0], mn.inputs[0])
    L.new(gi.outputs['Max'], mn.inputs[1])
    lw = n('GeometryNodeInputNamedAttribute', data_type='FLOAT')
    lw.inputs[0].default_value = 'lw'
    s2 = n('GeometryNodeSwitch', input_type='FLOAT')
    L.new(lw.outputs['Exists'], s2.inputs[0])
    s2.inputs[1].default_value = 1.0
    L.new(lw.outputs[0], s2.inputs[2])
    d = n('ShaderNodeMath', operation='MULTIPLY')
    L.new(mn.outputs[0], d.inputs[0])
    L.new(s2.outputs[0], d.inputs[1])
    # the shell
    bn = n('GeometryNodeBlurAttribute', data_type='FLOAT_VECTOR')
    L.new(nor.outputs[0], bn.inputs['Value'])
    L.new(gi.outputs['Blur'], bn.inputs['Iterations'])
    nz = n('ShaderNodeVectorMath', operation='NORMALIZE')
    L.new(bn.outputs[0], nz.inputs[0])
    sc = n('ShaderNodeVectorMath', operation='SCALE')
    L.new(nz.outputs[0], sc.inputs[0])
    L.new(d.outputs[0], sc.inputs['Scale'])
    sp = n('GeometryNodeSetPosition')
    L.new(gi.outputs[0], sp.inputs[0])
    L.new(sc.outputs[0], sp.inputs['Offset'])
    fp = n('GeometryNodeFlipFaces')
    L.new(sp.outputs[0], fp.inputs[0])
    sm = n('GeometryNodeSetMaterial')
    L.new(fp.outputs[0], sm.inputs[0])
    L.new(gi.outputs['Material'], sm.inputs['Material'])
    # vertices with lw 0 have no line at all
    jn = n('GeometryNodeJoinGeometry')
    L.new(st.outputs[0], jn.inputs[0])
    L.new(sm.outputs[0], jn.inputs[0])
    L.new(jn.outputs[0], go.inputs[0])
    return g


def _set(mod, name, val):
    for it in mod.node_group.interface.items_tree:
        if it.item_type == 'SOCKET' and it.in_out == 'INPUT' and it.name == name:
            try:
                mod[it.identifier] = val
            except Exception:
                getattr(mod.properties.inputs, it.identifier).value = val
            return
    raise KeyError(name)


def outline(ob, width=2.2, blur=0, face=0, cap=.03, material=None):
    md = ob.modifiers.new('ink', 'NODES')
    md.node_group = outline_group()
    _set(md, 'Width', float(width))
    _set(md, 'Blur', int(blur))
    _set(md, 'Face normals', int(face))
    _set(md, 'Max', float(cap))
    _set(md, 'Material', material or ink())
    return md


# ---------- picture settings ----------
def setup(res=(1920, 1080), pct=100, spp=24, fps=24, device='OPTIX', exposure=0.0, denoise=False, transparent=False):
    import addon_utils
    addon_utils.enable('cycles')
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    try:
        pr.compute_device_type = device
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type == device
        s.cycles.device = 'GPU'
    except Exception as e:
        print('no card, processor instead', e)
    s.cycles.samples = spp
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .02
    s.cycles.adaptive_min_samples = 8
    s.cycles.use_denoising = denoise
    s.cycles.max_bounces = 8
    s.cycles.transparent_max_bounces = 24
    s.cycles.glossy_bounces = 4
    s.cycles.diffuse_bounces = 0
    s.cycles.transmission_bounces = 4
    s.cycles.sample_clamp_direct = 0
    s.cycles.sample_clamp_indirect = 0
    s.cycles.caustics_reflective = True
    s.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
    s.cycles.filter_width = 1.3
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = pct
    s.render.fps = fps
    s.render.film_transparent = transparent
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.view_settings.exposure = exposure
    s.view_settings.gamma = 1.0
    s.render.use_persistent_data = True
    # nothing is lit by lamps: without this Cycles sorts every glowing triangle as a lamp for each picture (5 times slower)
    for m in bpy.data.materials:
        m.cycles.emission_sampling = 'NONE'
    if s.world:
        s.world.cycles.sampling_method = 'NONE'
    return s
