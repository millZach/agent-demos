"""Shared base for the full-detail worlds (Cycles). Same nesting as the rough cut: every world is built round its own origin,
the next world sits at that origin at 1/256 scale inside a globe, and sizes grow with distance from the origin."""
import bpy, json, math, os, sys
import numpy as np
import mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
R, S = 40.0, 1 / 256.0          # globe radius, scale of the next world
RC = R * S                      # radius of the next globe, in this world's units (0.156)
TAU, LN = 2 * math.pi, math.log(256)
ASPECT = .8                     # picture width / height; still.py sets it from --size before the worlds are built
FR = json.load(open(os.path.join(ROOT, 'out', 'timeline.json')))['frames']
SKY = {'clear': os.path.join(ROOT, 'assets', 'kloppenheim_01_puresky_4k.hdr'), 'sunset': os.path.join(ROOT, 'assets', 'industrial_sunset_02_puresky_4k.hdr')}

def ss(a, b, x): y = np.clip((x - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
def srgb(h):
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.0,)
def cam_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
def state(f):
    fr = FR[f % len(FR)]; tau = fr['tau'] % 8; i = int(tau) % 8; return fr, i, tau - int(tau)
def path_of(k, lo=-.3, hi=1.0):
    """Camera positions in world k's own units, from just before it is entered to just before it is left."""
    out = []
    for fr in FR[::3]:
        u = (fr['tau'] - k + 4) % 8 - 4
        if lo <= u <= hi: out.append(R * math.exp(-u * LN) * cam_dir(fr['az'], fr['el']))
    return np.array(out)

class NT:
    """Tiny helper for node trees: n('ShaderNodeX', key=value, inputs={...}), link by passing sockets as inputs."""
    def __init__(s, tree): s.t = tree
    def __call__(s, kind, inputs=None, **attrs):
        n = s.t.nodes.new(kind)
        for k, v in attrs.items(): setattr(n, k, v)
        for k, v in (inputs or {}).items():
            sock = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
            else: sock.default_value = v
        return n

class World:
    def __init__(s, k, name, horizon='d9c7a8', haze_len=90, haze_max=.6, sky='clear', sky_rot=0.0, sky_strength=1.0, sky_tint=(1, 1, 1),
                 sun_dir=(48, -38), sun=(1, .9, .78), sun_w=4.0, aperture=.004, exposure=0.0):
        """sun_dir = (degrees from vertical, azimuth). aperture = lens radius as a fraction of the focus distance."""
        s.__dict__.update({a: v for a, v in locals().items() if a != 's'})
        s.path = path_of(k); s.col = bpy.data.collections.new(f'World{k + 1}'); bpy.context.scene.collection.children.link(s.col)
        s.lib = bpy.data.collections.new(f'Lib{k + 1}')              # prototypes: never linked to the scene, only instanced
        s.root = s.empty('root', parent=None); s.tick = []           # tick: functions(fr, u) run on every frame
        s.mats, s.going = [], False; s._unit(); s._haze(); s._ghost()
    # ---- objects
    def link(s, ob, parent='root'):
        if ob.name not in s.col.objects: s.col.objects.link(ob)
        if parent == 'root': ob.parent = s.root
        return ob
    def empty(s, name, parent='root'): return s.link(bpy.data.objects.new(f'W{s.k + 1}_{name}', None), parent)
    def mesh(s, name, V, F, mats=(), smooth=False, proto=False, mi=None, attrs=None):
        """Mesh from numpy verts (n,3) and faces (an (m,4) or (m,3) array, or a list of index lists). proto=True puts it in the library only."""
        me = bpy.data.meshes.new(f'W{s.k + 1}_{name}'); V = np.asarray(V, 'f4')
        if isinstance(F, np.ndarray): ln = np.full(len(F), F.shape[1]); fl = F.ravel()
        else: ln = np.array([len(q) for q in F]); fl = np.concatenate([np.asarray(q) for q in F])
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl.astype('i4'))
        me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4'))
        if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, 'i4'))
        for an, (kind, dom, val) in (attrs or {}).items(): me.attributes.new(an, kind, dom).data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'color' if kind == 'FLOAT_COLOR' else 'value', np.asarray(val).ravel())
        me.update(calc_edges=True); (me.shade_smooth if smooth else me.shade_flat)()
        for m in mats: me.materials.append(m)
        ob = bpy.data.objects.new(me.name, me)
        if proto: s.lib.objects.link(ob); return ob
        return s.link(ob)
    def proto(s, ob):
        """Move an object you made any other way (bmesh, bpy.ops, modifiers) into the library."""
        for c in list(ob.users_collection): c.objects.unlink(ob)
        s.lib.objects.link(ob); return ob
    def instances(s, name, protos, pos, scale=1.0, rot=None, pick=None, tint=None):
        """Place many copies cheaply. pos (n,3); scale scalar/(n,)/(n,3); rot (n,3) euler or (n,) about z; pick (n,) index into protos.
        'tint' (n,) is readable in materials with an Attribute node (type Instancer, name 'tint')."""
        pos = np.atleast_2d(np.asarray(pos, 'f4')); n = len(pos)
        sc = np.asarray(scale, 'f4'); sc = np.full((n, 3), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else np.broadcast_to(sc, (n, 3))
        ro = np.zeros((n, 3), 'f4') if rot is None else np.asarray(rot, 'f4'); ro = np.c_[np.zeros((n, 2), 'f4'), ro] if ro.ndim == 1 else ro
        pk = np.zeros(n, 'i4') if pick is None else np.asarray(pick, 'i4'); ti = np.ones(n, 'f4') if tint is None else np.asarray(tint, 'f4')
        me = bpy.data.meshes.new(f'W{s.k + 1}_{name}_pts'); me.vertices.add(n); me.vertices.foreach_set('co', pos.ravel())
        for an, kind, v in (('i_scale', 'FLOAT_VECTOR', sc), ('i_rot', 'FLOAT_VECTOR', ro), ('i_pick', 'INT', pk), ('tint', 'FLOAT', ti)):
            me.attributes.new(an, kind, 'POINT').data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'value', np.ascontiguousarray(v).ravel())
        col = bpy.data.collections.new(f'{me.name}_protos')
        for j, p in enumerate(protos):     # children are picked in name order, so give them ordered empties-free copies
            q = p.copy(); q.name = f'{me.name}_{j:03d}'; q.parent = None; col.objects.link(q)
        g = bpy.data.node_groups.new(me.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        n_ = NT(g); gi, go = n_('NodeGroupInput'), n_('NodeGroupOutput')
        at = lambda a, t: n_('GeometryNodeInputNamedAttribute', {'Name': a}, data_type=t)
        ci = n_('GeometryNodeCollectionInfo', {'Collection': col, 'Separate Children': True, 'Reset Children': True})
        e2r = n_('FunctionNodeEulerToRotation', {0: next(o for o in at('i_rot', 'FLOAT_VECTOR').outputs if o.enabled)})
        io = n_('GeometryNodeInstanceOnPoints', {'Points': gi.outputs[0], 'Instance': ci.outputs[0], 'Pick Instance': True, 'Rotation': e2r.outputs[0],
                'Instance Index': next(o for o in at('i_pick', 'INT').outputs if o.enabled), 'Scale': next(o for o in at('i_scale', 'FLOAT_VECTOR').outputs if o.enabled)})
        g.links.new(io.outputs[0], go.inputs[0])
        ob = bpy.data.objects.new(me.name, me); ob.modifiers.new('inst', 'NODES').node_group = g
        return s.link(ob)
    def clear(s, pts, rad, cone=.11):
        """True where a sphere of radius rad at pts would block the camera or its view of the target."""
        pts = np.atleast_2d(pts); rad = np.broadcast_to(rad, len(pts)); d = np.linalg.norm(s.path, axis=1); bad = np.zeros(len(pts), bool)
        for dj, uj in zip(d, s.path / d[:, None]):
            k = np.clip(pts @ uj, 0, dj * 1.05); bad |= np.linalg.norm(pts - k[:, None] * uj, axis=1) < rad + cone * k
        return bad
    # ---- materials
    def _haze(s):
        g = s.haze = bpy.data.node_groups.new(f'Haze{s.k + 1}', 'ShaderNodeTree')
        g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
        n = NT(g); gi, go = n('NodeGroupInput'), n('NodeGroupOutput'); m = lambda op, a, b=0.0: n('ShaderNodeMath', {0: a, 1: b}, operation=op)
        s.v_scale, s.v_off = n('ShaderNodeValue'), n('ShaderNodeValue'); s.v_scale.outputs[0].default_value = 1
        dist = m('DIVIDE', m('MAXIMUM', m('SUBTRACT', n('ShaderNodeCameraData').outputs['View Distance'], s.v_off), 0), s.v_scale)
        fac = m('MULTIPLY', m('SUBTRACT', 1, m('EXPONENT', m('MULTIPLY', dist, -1 / s.haze_len))), s.haze_max)
        fac = m('MULTIPLY', fac, n('ShaderNodeLightPath').outputs['Is Camera Ray'])
        em = n('ShaderNodeEmission', {0: srgb(s.horizon), 1: 1.0})
        g.links.new(n('ShaderNodeMixShader', {0: fac, 1: gi.outputs[0], 2: em}).outputs[0], go.inputs[0])
    def _unit(s):
        """How much this world is shrunk right now (1 or 1/256), for sizes that Blender takes in scene units."""
        g = s.unit = bpy.data.node_groups.new(f'Unit{s.k + 1}', 'ShaderNodeTree'); g.interface.new_socket('Scale', in_out='OUTPUT', socket_type='NodeSocketFloat')
        n = NT(g); s.v_unit = n('ShaderNodeValue'); s.v_unit.outputs[0].default_value = 1.0; g.links.new(s.v_unit.outputs[0], n('NodeGroupOutput').inputs[0])
    def _sized(s, t):
        """Relief, rounding, shading and scattering sizes that are plain numbers shrink with the world. Without this, relief is 256 times too strong while the world still sits inside the last one."""
        n = NT(t); SIZE = {'BUMP': 'Distance', 'BEVEL': 'Radius', 'AMBIENT_OCCLUSION': 'Distance', 'BSDF_PRINCIPLED': 'Subsurface Scale'}
        for q in [q for q in t.nodes if q.type in SIZE]:
            i = q.inputs[SIZE[q.type]]; w = q.inputs.get('Subsurface Weight')
            if w is not None and not w.is_linked and w.default_value == 0: continue
            if i.is_linked:      # already worked out from something; only plain number times plain number still needs it
                c = i.links[0].from_node
                if c.type != 'MATH' or any(p.is_linked for p in c.inputs): continue
                now = i.links[0].from_socket
            else: now = i.default_value
            t.links.new(n('ShaderNodeMath', {0: n('ShaderNodeGroup', node_tree=s.unit).outputs[0], 1: now}, operation='MULTIPLY').outputs[0], i)
    def let_go(s, amount):
        """Put the ghost group on the end of every material while amount > 0, and take it off again after: all other frames keep the plain material."""
        s.v_ghost.outputs[0].default_value = amount
        if (amount > 0) == s.going: return
        s.going = amount > 0
        for m in s.mats:
            t = m.node_tree; end = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL').inputs['Surface']; src = end.links[0].from_socket
            if s.going:
                g = t.nodes.new('ShaderNodeGroup'); g.node_tree = s.ghost; g.name = 'let_go'; t.links.new(src, g.inputs[0]); t.links.new(g.outputs[0], end)
            else:
                g = t.nodes['let_go']; t.links.new(g.inputs[0].links[0].from_socket, end); t.nodes.remove(g)
    def _ghost(s):
        """v_ghost 0..1: once the camera is inside the next globe, this world stops blocking and reflecting light in there (the camera itself still sees it)."""
        g = s.ghost = bpy.data.node_groups.new(f'Ghost{s.k + 1}', 'ShaderNodeTree')
        g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
        n = NT(g); gi, go = n('NodeGroupInput'), n('NodeGroupOutput'); m = lambda op, a, b=0.0: n('ShaderNodeMath', {0: a, 1: b}, operation=op)
        s.v_ghost = n('ShaderNodeValue'); s.v_ghost.outputs[0].default_value = 0.0
        lp, ge = n('ShaderNodeLightPath').outputs, n('ShaderNodeNewGeometry').outputs      # where the ray started: a ray that starts inside the next globe never meets this world
        back = n('ShaderNodeVectorMath', {0: ge['Incoming'], 3: lp['Ray Length']}, operation='SCALE').outputs[0]
        start = n('ShaderNodeVectorMath', {0: n('ShaderNodeVectorMath', {0: ge['Position'], 1: back}, operation='ADD').outputs[0]}, operation='LENGTH').outputs['Value']
        f = m('MULTIPLY', m('MULTIPLY', s.v_ghost, m('SUBTRACT', 1, lp['Is Camera Ray'])), m('LESS_THAN', start, R * S * 1.005))
        g.links.new(n('ShaderNodeMixShader', {0: f, 1: gi.outputs[0], 2: n('ShaderNodeBsdfTransparent')}).outputs[0], go.inputs[0])
    def mat(s, name, build, disp=None):
        """build(n) gets an NT helper and returns a shader socket/node; haze is added. disp(n) may return a displacement socket.
        For smoke, leaves or glass cards return (mask, shader): the rest is clear and stays free of haze."""
        m = bpy.data.materials.new(f'W{s.k + 1}_{name}')
        if not m.node_tree: m.use_nodes = True
        m.cycles.emission_sampling = 'NONE'      # haze emits light; without this Cycles treats every triangle as a lamp
        m.node_tree.nodes.clear(); n = NT(m.node_tree)
        hz = n('ShaderNodeGroup', node_tree=s.haze); sh = build(n); mask, sh = sh if isinstance(sh, tuple) else (None, sh); m.node_tree.links.new(sh if isinstance(sh, bpy.types.NodeSocket) else sh.outputs[0], hz.inputs[0])
        out = n('ShaderNodeOutputMaterial', {'Surface': hz.outputs[0] if mask is None else n('ShaderNodeMixShader', {0: mask, 1: n('ShaderNodeBsdfTransparent'), 2: hz.outputs[0]}).outputs[0]}); s.mats.append(m); s._sized(m.node_tree)
        if disp: m.node_tree.links.new(disp(n), out.inputs['Displacement']); m.displacement_method = 'BOTH'
        return m
    # ---- sky globe, sunlight, next world's outside
    def finish(s, globe=None):
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=R); bmesh.ops.reverse_faces(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f'W{s.k + 1}_dome'); bm.to_mesh(me); bm.free(); me.shade_smooth()
        m = bpy.data.materials.new(me.name)
        if not m.node_tree: m.use_nodes = True
        m.node_tree.nodes.clear(); n = NT(m.node_tree)
        env = n('ShaderNodeTexEnvironment', {'Vector': n('ShaderNodeMapping', {'Vector': n('ShaderNodeTexCoord').outputs['Object'], 'Rotation': (0, 0, s.sky_rot)})}, image=bpy.data.images.load(SKY[s.sky], check_existing=True))
        tint = n('ShaderNodeMix', {'Factor': 1.0, 6: env.outputs[0], 7: tuple(s.sky_tint) + (1,)}, data_type='RGBA', blend_type='MULTIPLY')
        em = n('ShaderNodeEmission', {0: tint.outputs[2], 1: s.sky_strength})
        mx = n('ShaderNodeMixShader', {0: n('ShaderNodeNewGeometry').outputs['Backfacing'], 1: em, 2: n('ShaderNodeBsdfTransparent')})
        n('ShaderNodeOutputMaterial', {0: mx}); me.materials.append(m)
        s.dome = s.link(bpy.data.objects.new(me.name, me))
        for a in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_volume_scatter'): setattr(s.dome, a, False)
        s.sun_ob = bpy.data.objects.new(f'W{s.k + 1}_sun', bpy.data.lights.new(f'W{s.k + 1}_sun', 'SUN')); bpy.context.scene.collection.objects.link(s.sun_ob)
        s.sun_ob.data.color, s.sun_ob.data.energy, s.sun_ob.data.angle = s.sun, s.sun_w, math.radians(.6)
        s.sun_ob.rotation_euler = (math.radians(s.sun_dir[0]), 0, math.radians(s.sun_dir[1]))
        s.sun_ob.light_linking.receiver_collection = s.col; s.sun_ob.light_linking.blocker_collection = s.col   # each world has its own sun
        s.shell = None
        if globe:      # globe(world) -> (object of radius R, value node that is 1 = closed, 0 = clear)
            s.shell, s.v_closed = globe(s); s.shell_col = bpy.data.collections.new(f'Shell{s.k + 1}'); bpy.context.scene.collection.children.link(s.shell_col); s.shell_col.objects.link(s.shell); s.shell.parent = s.root; s.shell.visible_shadow = False
        return s

def rough_world(k):
    """A rough-cut world dressed for Cycles, to stand in wherever the next world is not built yet."""
    import kit, worlds as WD
    lk = WD.LOOK[k]; W = World(k, WD.NAMES[k], horizon=lk[1], haze_len=lk[2] * 1.5, haze_max=lk[6] * .8, sun=lk[3], sun_w=lk[4])
    w = kit.World(k, WD.NAMES[k], lk[0], lk[1], lk[2], W.path, sun=lk[3], sun_w=lk[4], amb=lk[5], haze_max=lk[6] * .8)
    WD.BUILD[k](w, np.random.default_rng(100 + k)); w.finish(lambda i: kit.shell_material(i, *WD.SHELL[i]))
    for o in (w.dome, w.shell): bpy.data.objects.remove(o)
    for o in list(w.col.objects):
        w.col.objects.unlink(o); W.col.objects.link(o)
    w.root.parent = W.root
    W.tick.append(lambda fr, u: (setattr(w.scale_node.outputs[0], 'default_value', W.v_scale.outputs[0].default_value), setattr(w.offset_node.outputs[0], 'default_value', W.v_off.outputs[0].default_value)))
    return W
