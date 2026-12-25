"""Hold Still, green: Blender side. Meshes from soups, materials, the instancer, a simple test light."""
import bpy, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import green_mesh as G
TEX = '/root/work/holdstill/tex'


def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def coll(name, parent=None, hide=False):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent is None and not hide and name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    if parent is not None and c.name not in parent.children: parent.children.link(c)
    return c


SMALL = False          # True in the shared libraries: colour data in 4 bytes a point instead of 16
def mesh(name, s, mat=None, smooth=False, uv=None, mats=None, mi=None):
    """soup -> mesh; colour data in the attribute 'g'"""
    v, f = s['v'], s['f']; m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.astype(np.float32).ravel()); m.loops.add(len(f) * 3); m.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
    m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, len(f) * 3, 3, dtype=np.int32)); m.polygons.foreach_set('use_smooth', np.full(len(f), smooth))
    if 'c' in s and s['c'] is not None: a = m.attributes.new('g', 'BYTE_COLOR' if SMALL and s['c'].min() >= 0 and s['c'].max() <= 1 else 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', s['c'].astype(np.float32).ravel())
    if uv is not None: u = m.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv.astype(np.float32).ravel())
    for x in (mats or ([mat] if mat else [])): m.materials.append(x)
    if mi is not None: m.polygons.foreach_set('material_index', mi.astype(np.int32))
    m.update(); return m


def obj(name, me, c):
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o


class Nodes:
    def __init__(s, t): s.t = t
    def __call__(s, kind, **k):
        n = s.t.nodes.new(kind); inp = k.pop('inp', {})
        for a, b in k.items(): setattr(n, a, b)
        for a, b in inp.items():
            i = n.inputs[a]
            if isinstance(b, bpy.types.NodeSocket): s.t.links.new(b, i)
            else: i.default_value = b
        return n
    def link(s, a, b): s.t.links.new(a, b)
    def math(s, op, a, b=0., c=None, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(x, bpy.types.NodeSocket): s.t.links.new(x, n.inputs[i])
            else: n.inputs[i].default_value = x
        return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_factor = True
        for i, x in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(x, bpy.types.NodeSocket): s.t.links.new(x, i)
            else: i.default_value = x if not isinstance(x, tuple) or len(x) == 4 else (*x, 1)
        return n.outputs[2]
    def ramp(s, f, stops):
        n = s.t.nodes.new('ShaderNodeValToRGB'); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if len(c) == 3 else c
        s.t.links.new(f, n.inputs[0]); return n.outputs[0]


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, Nodes(m.node_tree)


# kind: dark, middle, light of the living green (linear), brown of dead twigs, wood; share of light that passes through
LEAF = dict(sequoia=((.085, .118, .042), (.225, .268, .088), (.400, .420, .140), (.25, .150, .080), (.170, .090, .052), .34),
            seqold=((.025, .031, .011), (.180, .203, .068), (.670, .650, .262), (.27, .150, .075), (.170, .090, .052), .12),
            fir=((.042, .076, .034), (.118, .172, .070), (.245, .300, .122), (.26, .125, .048), (.110, .084, .062), .32),
            pine=((.040, .072, .025), (.112, .168, .056), (.225, .285, .100), (.25, .135, .050), (.120, .074, .046), .24),
            cedar=((.045, .068, .021), (.108, .142, .043), (.200, .232, .074), (.22, .100, .030), (.130, .066, .034), .26),
            fern=((.060, .090, .022), (.135, .180, .042), (.225, .265, .070), (.24, .13, .045), (.15, .11, .04), .42),
            lupine=((.050, .080, .030), (.100, .150, .055), (.170, .215, .095), (.24, .17, .07), (.10, .11, .05), .38),
            brush=((.040, .060, .022), (.080, .115, .042), (.130, .175, .068), (.20, .11, .05), (.12, .08, .05), .25),
            grass=((.060, .080, .020), (.120, .140, .040), (.210, .210, .080), (.30, .22, .10), (.25, .2, .1), .40))


def leaf_mat(kind, gain=1., tag=""):
    """green stuff. Reads the mesh attribute g (random, wood, along, dead), the instance attribute 'tint' (-1..1: darker/bluer .. lighter/yellower) and 'brown' (0..1)"""
    if bpy.data.materials.get('green_leaf_' + kind + tag): return bpy.data.materials['green_leaf_' + kind + tag]
    dk, md, lt, br, wd, tr = LEAF[kind]; dk, md, lt = [tuple(q * gain for q in c) for c in (dk, md, lt)]; m, N = new_mat('green_leaf_' + kind + tag); out = N('ShaderNodeOutputMaterial')
    a = N('ShaderNodeAttribute', attribute_name='g'); sp = N('ShaderNodeSeparateColor', inp={0: a.outputs['Color']}); r, w, al, dd = sp.outputs[0], sp.outputs[1], sp.outputs[2], a.outputs['Alpha']
    ti = N('ShaderNodeAttribute', attribute_name='tint', attribute_type='INSTANCER').outputs['Fac']; bi = N('ShaderNodeAttribute', attribute_name='brown', attribute_type='INSTANCER').outputs['Fac']; oi = N('ShaderNodeObjectInfo').outputs['Random']
    x = N.math('ADD', N.math('MULTIPLY', r, .34 if kind == 'meadow' else .55), N.math('MULTIPLY', al, .48 if kind == 'meadow' else .36 if kind == 'seqold' else .22)); x = N.math('ADD', x, N.math('MULTIPLY', ti, .32)); x = N.math('ADD', x, N.math('MULTIPLY', N.math('SUBTRACT', oi, .5), .16)); x = N.math('ADD', x, .06, clamp=True)
    col = N.ramp(x, [(0., dk), (.48, md), (1., lt)])
    if kind in ('sequoia', 'seqold'): col = N.mix(N.math('MULTIPLY', N.math('GREATER_THAN', r, .80), .40 if kind == 'sequoia' else .12), col, (.215, .285, .200))   # grey bloom on some twigs
    de = N.math('MAXIMUM', dd, N.math('GREATER_THAN', bi, N.math('ADD', N.math('MULTIPLY', r, .8), .1))); col = N.mix(de, col, N.mix(r, tuple(.5 * q for q in br), br))
    col = N.mix(N.math('SMOOTH_MIN', N.math('MULTIPLY', w, w), 1., .1), col, wd)
    if kind == 'lupine': col = N.mix(N.math('GREATER_THAN', r, 1.5), col, N.mix(al, (.13, .10, .42), (.34, .27, .62)))       # flowers
    if kind == 'meadow': col = N.mix(N.math('GREATER_THAN', r, 1.5), col, (.62, .60, .52)); col = N.mix(N.math('GREATER_THAN', r, 2.5), col, (.62, .42, .045))       # small flowers
    p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .52, 'Specular IOR Level': .30}); tl = N('ShaderNodeBsdfTranslucent', inp={'Color': N.mix(.65, col, tuple(min(1, 2.2 * q) for q in lt), 'MIX')})
    f = N.math('MULTIPLY', N.math('SUBTRACT', 1., N.math('MAXIMUM', w, de)), tr); mx = N('ShaderNodeMixShader', inp={0: f}); N.link(p.outputs[0], mx.inputs[1]); N.link(tl.outputs[0], mx.inputs[2]); N.link(mx.outputs[0], out.inputs[0]); m.use_backface_culling = False; return m


def instancer(name, c, pick, pos, rot, scl, idx, tint=None, brown=None, realize=False):
    """an object whose geometry nodes put copies of the objects in collection `pick` (alphabetical order) at the points"""
    n = len(pos); m = bpy.data.meshes.new(name); m.vertices.add(n); m.vertices.foreach_set('co', np.asarray(pos, np.float32).ravel()); fill(m, rot, scl, idx, tint, brown); o = obj(name, m, c); g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = Nodes(g); i, u = N('NodeGroupInput'), N('NodeGroupOutput')
    ci = N('GeometryNodeCollectionInfo', transform_space='ORIGINAL', inp={'Collection': pick, 'Separate Children': True, 'Reset Children': True}); at = lambda a, t: N('GeometryNodeInputNamedAttribute', data_type=t, inp={'Name': a}).outputs[0]
    p = N('GeometryNodeInstanceOnPoints', inp={'Points': i.outputs[0], 'Instance': ci.outputs[0], 'Pick Instance': True, 'Instance Index': at('idx', 'INT'), 'Rotation': at('rot', 'QUATERNION'), 'Scale': at('scl', 'FLOAT_VECTOR')}); e = p.outputs[0]
    if realize: e = N('GeometryNodeRealizeInstances', inp={0: e}).outputs[0]
    N.link(e, u.inputs[0]); k = o.modifiers.new('green', 'NODES'); k.node_group = g; return o


def fill(m, rot, scl, idx, tint=None, brown=None):
    n = len(m.vertices); s = np.asarray(scl, np.float32); s = np.repeat(s[:, None], 3, 1) if s.ndim == 1 else s
    def put(a, t, k, d):
        q = m.attributes.get(a) or m.attributes.new(a, t, 'POINT'); q.data.foreach_set(k, d)
    put('idx', 'INT', 'value', np.asarray(idx, np.int32)); put('rot', 'QUATERNION', 'value', np.asarray(rot, np.float32).ravel()); put('scl', 'FLOAT_VECTOR', 'vector', s.ravel())
    put('tint', 'FLOAT', 'value', np.asarray(np.zeros(n) if tint is None else tint, np.float32)); put('brown', 'FLOAT', 'value', np.asarray(np.zeros(n) if brown is None else brown, np.float32))


def tex(N, name, vec=None, col=False, **k):
    im = bpy.data.images.load(f'{TEX}/{name}', check_existing=True); im.colorspace_settings.name = 'sRGB' if col else 'Non-Color'; n = N('ShaderNodeTexImage', image=im, **k)
    if vec is not None: N.link(vec, n.inputs[0])
    return n


def bark_mat(name, base, tint=(1, 1, 1), sat=1., val=1., rough=.9, bump=1., lichen=None, dark=.0, shoot=False, relief=False):
    """bark on a trunk whose UV is in metres (around, up) / 1; two sizes of the same photo mixed against repeats"""
    m, N = new_mat('green_bark_' + name); out = N('ShaderNodeOutputMaterial'); uv = N('ShaderNodeUVMap', uv_map='UVMap').outputs[0]; oi = N('ShaderNodeObjectInfo'); mp = N('ShaderNodeMapping', inp={0: uv}); N.link(N('ShaderNodeCombineXYZ', inp={0: N.math('MULTIPLY', oi.outputs['Random'], 7.3), 1: N.math('MULTIPLY', oi.outputs['Random'], 31.7)}).outputs[0], mp.inputs[1])
    a = tex(N, base + '_diffuse_2k.jpg', mp.outputs[0], True); mp2 = N('ShaderNodeMapping', inp={0: mp.outputs[0], 'Scale': (.37, .29, 1), 'Location': (.31, .77, 0)}); b = tex(N, base + '_diffuse_2k.jpg', mp2.outputs[0], True); gp = N('ShaderNodeVectorMath', operation='ADD', inp={0: N('ShaderNodeTexCoord').outputs['Object'], 1: N('ShaderNodeCombineXYZ', inp={i: N.math('MULTIPLY', oi.outputs['Random'], 40. + 9 * i) for i in range(3)}).outputs[0]}).outputs[0]
    n1 = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': .7, 'Detail': 5}).outputs[0]; col = N.mix(N.math('MULTIPLY', n1, .75), a.outputs[0], b.outputs[0]); col = N('ShaderNodeHueSaturation', inp={'Saturation': sat, 'Value': val, 'Color': col}).outputs[0]; col = N.mix(1., col, tint, 'MULTIPLY')
    n2 = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': .23, 'Detail': 4}).outputs[0]; col = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', n2, .42), 2.6, clamp=True), col, (.35, .33, .32), 'MULTIPLY')
    if lichen: n3 = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 2.1, 'Detail': 7, 'Roughness': .7}).outputs[0]; col = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', n3, .54), 7., clamp=True), col, lichen)
    cv = tex(N, base + '_displacement_2k.jpg', mp.outputs[0]).outputs[0]; col = N.mix(.85, col, N.ramp(cv, [(.15, (.22, .20, .19)), (.50, (.92, .92, .92)), (.85, (1.35, 1.35, 1.35))]), 'MULTIPLY')
    if relief: hh = N('ShaderNodeSeparateColor', inp={0: N('ShaderNodeAttribute', attribute_name='g').outputs['Color']}).outputs[1]; col = N.mix(1., col, N.ramp(hh, [(.18, (.16, .10, .08)), (.55, (.72, .66, .62)), (.95, (1.18, 1.18, 1.18))]), 'MULTIPLY')
    if shoot: sr = N('ShaderNodeSeparateColor', inp={0: N('ShaderNodeAttribute', attribute_name='g').outputs['Color']}).outputs[0]; col = N.mix(N.math('SUBTRACT', N.math('MULTIPLY', sr, 1.25), .2, clamp=True), col, (.26, .075, .045))
    p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': rough, 'Specular IOR Level': .2}); d = tex(N, base + '_displacement_2k.jpg', mp.outputs[0]); bp = N('ShaderNodeBump', inp={'Strength': bump, 'Distance': .03, 'Height': d.outputs[0]}); N.link(bp.outputs[0], p.inputs['Normal']); N.link(p.outputs[0], out.inputs[0]); return m


def giant_mat(name='giant', deep=.085, tint_=None):
    """bark of a giant sequoia for trunks made by green_trees.giant_trunk (green_bark.py)"""
    import green_bark; return green_bark.giant_mat(name, deep, tint_)


def wood_mat(name='green_wood', a=(.060, .034, .020), b=(.155, .092, .058)):
    """thin branches: no picture, noise only. g.b (dead) turns it grey"""
    m, N = new_mat(name); out = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute', attribute_name='g'); gp = N('ShaderNodeTexCoord').outputs['Object']; n = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 14., 'Detail': 7, 'Roughness': .65}).outputs[0]
    col = N.ramp(n, [(.30, a), (.68, b)]); gr = N.ramp(n, [(.3, (.040, .031, .024)), (.68, (.112, .088, .068))]); col = N.mix(N.math('MULTIPLY', at.outputs['Alpha'], N.math('GREATER_THAN', N.math('ADD', at.outputs['Fac'], 0.), .0)), col, gr); p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .85, 'Specular IOR Level': .2}); w = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 60., 'Detail': 5}).outputs[0]
    bp = N('ShaderNodeBump', inp={'Strength': .7, 'Distance': .008, 'Height': N.math('ADD', n, N.math('MULTIPLY', w, .4))}); N.link(bp.outputs[0], p.inputs['Normal']); N.link(p.outputs[0], out.inputs[0]); return m


# ------------------------------------------------ test light and render
def test_light(el=38, az=230, sun=1., strength=.22):
    sc = bpy.context.scene; w = bpy.data.worlds.new('test'); sc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); N = Nodes(t); s = N('ShaderNodeTexSky')
    for q in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING'):
        try: s.sky_type = q; break
        except TypeError: pass
    s.sun_elevation = np.radians(el); s.sun_rotation = np.radians(az); s.altitude = 2100
    try: s.sun_intensity = sun
    except Exception: pass
    N.link(N('ShaderNodeBackground', inp={0: s.outputs[0], 1: strength}).outputs[0], N('ShaderNodeOutputWorld').inputs[0])


def cam(pos, look, fov=45., fstop=None, focus=None):
    from mathutils import Vector
    c = bpy.data.cameras.new('test'); c.angle = np.radians(fov); o = bpy.data.objects.new('test', c); bpy.context.scene.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); c.clip_end = 5000; c.clip_start = .01; bpy.context.scene.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus or float((Vector(look) - Vector(pos)).length)
    return o


def draw(path, w=1280, h=720, spp=96, expo=0., gpu=True):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles
    if gpu:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        cy.device = 'GPU'
    cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.max_bounces = 8; cy.transmission_bounces = 6; cy.diffuse_bounces = 4; cy.transparent_max_bounces = 8
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = expo
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    r.image_settings.file_format = 'JPEG' if path.endswith('jpg') else 'PNG'; r.image_settings.quality = 93; r.filepath = os.path.abspath(path); os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    import time; t = time.time(); bpy.ops.render.render(write_still=True); print('DREW', path, round(time.time() - t, 1), 's', flush=True)


def argv():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; return dict(x.split('=', 1) if '=' in x else (x, '1') for x in a)


# ------------------------------------------------ the same object again with new content, for moving pictures
def renew(o, me):
    """gives the object a new mesh and throws the old one away"""
    old = o.data; me.name = old.name
    if not me.materials:
        for m in old.materials: me.materials.append(m)
    o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)


def points(name, c, pick, pos, rot, scl, idx, tint=None, brown=None):
    """instancer that can be called again: the second call only exchanges the points"""
    o = bpy.data.objects.get(name)
    if o is None: return instancer(name, c, pick, pos, rot, scl, idx, tint, brown)
    n = len(pos); m = bpy.data.meshes.new(name); m.vertices.add(n); m.vertices.foreach_set('co', np.asarray(pos, np.float32).ravel()); fill(m, rot, scl, idx, tint, brown); renew(o, m); o.hide_render = o.hide_viewport = n == 0; return o


def soupobj(name, c, s, mat, smooth=False, uv=None):
    o = bpy.data.objects.get(name)
    if s is None or not len(s['v']): s = dict(v=np.zeros((3, 3)), f=np.array([[0, 1, 2]]), c=np.zeros((3, 4))); uv = None
    m = mesh(name, s, mat, smooth, uv)
    if o is None: return obj(name, m, c)
    renew(o, m); return o
