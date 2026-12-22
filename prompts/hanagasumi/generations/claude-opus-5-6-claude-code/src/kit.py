"""Shared Blender helpers: meshes from numpy, cheap instancing, materials with golden haze. Import with `from kit import *`."""
import bpy, math
import numpy as np
import layout as L
SUN = np.array([math.sin(math.radians(L.SUN_AZ)) * math.cos(math.radians(L.SUN_EL)), math.cos(math.radians(L.SUN_AZ)) * math.cos(math.radians(L.SUN_EL)), math.sin(math.radians(L.SUN_EL))])      # unit vector pointing to the sun

def srgb(h):
    """'c0392b' -> linear RGBA"""
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return tuple(float(v) for v in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.0,)
class NT:
    """Tiny helper for node trees: n('ShaderNodeX', {input: value or socket or node}, attribute=value)."""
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
    def math(s, op, a, b=0.0, c=0.0): return s('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op).outputs[0]
    def mix(s, f, a, b, blend='MIX'): return s('ShaderNodeMix', {0: f, 6: a, 7: b}, data_type='RGBA', blend_type=blend).outputs[2]
    def ramp(s, f, stops):
        """stops: [(position, 'hex' or rgba)]"""
        r = s('ShaderNodeValToRGB', {0: f}); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(1.0)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = srgb(c) if isinstance(c, str) else c
        return r.outputs[0]
    def attr(s, name, kind='GEOMETRY', out='Fac'):
        """kind GEOMETRY for a mesh attribute, INSTANCER for a per-copy value from W.instances (such as 'tint')."""
        return s('ShaderNodeAttribute', attribute_name=name, attribute_type=kind).outputs[out]

class Kit:
    """W in every part file. W.cams is the camera path of the shot being rendered; W.shot its name ('free' for a test camera)."""
    def __init__(s, cams, shot, targets=None, lens=30):
        s.cams, s.shot, s.targets, s.lens = np.atleast_2d(cams).astype(float), shot, None if targets is None else np.atleast_2d(targets).astype(float), lens
        s.tick, s.part, s.mats, s.cols = [], 'x', {}, {}; s.lib = bpy.data.collections.new('Library'); s._haze()
    def begin(s, part): s.part = part; s.cols[part] = bpy.data.collections.new(part); bpy.context.scene.collection.children.link(s.cols[part])
    # ---- which copies are close, which are in view
    def near(s, pos):
        """Smallest distance from each point to the camera during this shot."""
        pos = np.atleast_2d(pos); d = np.full(len(pos), 1e9)
        for c in s.cams[::3]: d = np.minimum(d, np.linalg.norm(pos - c, axis=1))
        return d
    def seen(s, pos, rad=0.0, margin=1.25):
        """True where a ball of radius rad could be in the picture at some time in this shot. Things out of view still cast shadows and show in water, so use it for small detail only."""
        pos = np.atleast_2d(pos); rad = np.broadcast_to(rad, len(pos)); out = np.zeros(len(pos), bool)
        if s.targets is None: return ~out
        hx = 18 / s.lens * margin; hy = hx * 9 / 16 * 1.1
        for c, t in zip(s.cams[::3], s.targets[::3]):
            f = t - c; f = f / np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); v = pos - c; z = v @ f; out |= (z > -rad) & (np.abs(v @ r) < np.maximum(z, 0) * hx + rad * 1.5) & (np.abs(v @ u) < np.maximum(z, 0) * hy + rad * 1.5)
        return out
    # ---- objects
    def link(s, ob): s.cols[s.part].objects.link(ob) if ob.name not in s.cols[s.part].objects else None; return ob
    def mesh(s, name, V, F, mats=(), smooth=False, proto=False, mi=None, attrs=None):
        """Mesh from numpy verts (n,3) and faces ((m,3) or (m,4) array, or list of index lists). mi = material index per face.
        attrs = {name: (kind, domain, values)} e.g. {'age': ('FLOAT', 'POINT', arr)}. proto=True keeps it out of the scene, for W.instances."""
        me = bpy.data.meshes.new(f'{s.part}_{name}'); V = np.asarray(V, 'f4')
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
        """Move an object made any other way (bmesh, modifiers) into the library."""
        for c in list(ob.users_collection): c.objects.unlink(ob)
        s.lib.objects.link(ob); return ob
    def instances(s, name, protos, pos, scale=1.0, rot=None, pick=None, tint=None):
        """Many copies, almost free. pos (n,3); scale number/(n,)/(n,3); rot (n,3) euler or (n,) about z; pick (n,) index into protos.
        tint (n,) is readable in materials: n.attr('tint', 'INSTANCER')."""
        pos = np.asarray(pos, 'f4').reshape(-1, 3); n = len(pos)
        if n == 0: return None
        sc = np.asarray(scale, 'f4'); sc = np.full((n, 3), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else np.broadcast_to(sc, (n, 3))
        ro = np.zeros((n, 3), 'f4') if rot is None else np.asarray(rot, 'f4'); ro = np.c_[np.zeros((n, 2), 'f4'), ro] if ro.ndim == 1 else ro
        pk = np.zeros(n, 'i4') if pick is None else np.asarray(pick, 'i4'); ti = np.ones(n, 'f4') if tint is None else np.asarray(tint, 'f4')
        me = bpy.data.meshes.new(f'{s.part}_{name}_pts'); me.vertices.add(n); me.vertices.foreach_set('co', pos.ravel())
        for an, kind, v in (('i_scale', 'FLOAT_VECTOR', sc), ('i_rot', 'FLOAT_VECTOR', ro), ('i_pick', 'INT', pk), ('tint', 'FLOAT', ti)):
            me.attributes.new(an, kind, 'POINT').data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'value', np.ascontiguousarray(v).ravel())
        col = bpy.data.collections.new(f'{me.name}_protos')
        for j, p in enumerate(protos): q = p.copy(); q.name = f'{me.name}_{j:03d}'; q.parent = None; col.objects.link(q)      # picked in name order
        g = bpy.data.node_groups.new(me.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        N = NT(g); gi, go = N('NodeGroupInput'), N('NodeGroupOutput'); at = lambda a, t: next(o for o in N('GeometryNodeInputNamedAttribute', {'Name': a}, data_type=t).outputs if o.enabled)
        ci = N('GeometryNodeCollectionInfo', {'Collection': col, 'Separate Children': True, 'Reset Children': True})
        io = N('GeometryNodeInstanceOnPoints', {'Points': gi.outputs[0], 'Instance': ci.outputs[0], 'Pick Instance': True, 'Rotation': N('FunctionNodeEulerToRotation', {0: at('i_rot', 'FLOAT_VECTOR')}).outputs[0], 'Instance Index': at('i_pick', 'INT'), 'Scale': at('i_scale', 'FLOAT_VECTOR')})
        g.links.new(io.outputs[0], go.inputs[0]); ob = bpy.data.objects.new(me.name, me); ob.modifiers.new('inst', 'NODES').node_group = g; return s.link(ob)
    def move_instances(s, ob, pos=None, rot=None, scale=None):
        """Update an object made by instances(), from inside a tick."""
        me = ob.data
        if pos is not None: me.vertices.foreach_set('co', np.asarray(pos, 'f4').ravel())
        for an, v in (('i_rot', rot), ('i_scale', scale)):
            if v is not None: me.attributes[an].data.foreach_set('vector', np.asarray(v, 'f4').ravel())
        me.update()
    # ---- materials
    def _haze(s):
        """Distance haze on what the camera sees: golden towards the sun, soft rose-blue away from it, thicker near the cloud sea."""
        g = s.haze = bpy.data.node_groups.new('Haze', 'ShaderNodeTree'); g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
        n = NT(g); gi, go = n('NodeGroupInput'), n('NodeGroupOutput'); M = n.math; v = lambda x: n('ShaderNodeValue'); s.haze_len, s.haze_max = v(0), v(0); s.haze_len.outputs[0].default_value, s.haze_max.outputs[0].default_value = 4200.0, .85
        geo = n('ShaderNodeNewGeometry'); z = n('ShaderNodeSeparateXYZ', {0: geo.outputs['Position']}).outputs[2]
        low = M('ADD', 1, M('MULTIPLY', 2.2, n('ShaderNodeMapRange', {0: z, 1: 0.0, 2: -170.0}, clamp=True).outputs[0])); d = M('MULTIPLY', n('ShaderNodeCameraData').outputs['View Distance'], low)
        f = M('MULTIPLY', M('SUBTRACT', 1, M('EXPONENT', M('MULTIPLY', -1, M('DIVIDE', d, s.haze_len.outputs[0])))), s.haze_max.outputs[0])
        t = M('MULTIPLY', n('ShaderNodeVectorMath', {0: geo.outputs['Incoming'], 1: tuple(-SUN)}, operation='DOT_PRODUCT').outputs['Value'], 1.0); t = M('POWER', n('ShaderNodeMapRange', {0: t, 1: -1.0, 2: 1.0}).outputs[0], 5)
        s.haze_cool, s.haze_warm = n('ShaderNodeRGB'), n('ShaderNodeRGB'); s.haze_cool.outputs[0].default_value, s.haze_warm.outputs[0].default_value = (.42, .36, .38, 1), (1.25, .72, .34, 1)
        em = n('ShaderNodeEmission', {0: n.mix(t, s.haze_cool.outputs[0], s.haze_warm.outputs[0]), 1: 1.0}); g.links.new(n('ShaderNodeMixShader', {0: M('MULTIPLY', f, n('ShaderNodeLightPath').outputs['Is Camera Ray']), 1: gi.outputs[0], 2: em}).outputs[0], go.inputs[0])
    def mat(s, name, build, disp=None, haze=True):
        """build(n) gets an NT helper and returns a shader; haze is added. For leaves and other cut-outs return (mask, shader): the rest is clear.
        disp(n) may return a displacement socket. Asking for the same name twice within a part gives the same material."""
        key = f'{s.part}_{name}'
        if key in s.mats: return s.mats[key]
        m = s.mats[key] = bpy.data.materials.new(key)
        if not m.node_tree: m.use_nodes = True
        m.cycles.emission_sampling = 'NONE'      # haze emits light; without this Cycles treats every triangle as a lamp. Turn it on by hand for real lamps
        m.node_tree.nodes.clear(); n = NT(m.node_tree); sh = build(n); mask, sh = sh if isinstance(sh, tuple) else (None, sh); sh = sh if isinstance(sh, bpy.types.NodeSocket) else sh.outputs[0]
        if haze: h = n('ShaderNodeGroup', node_tree=s.haze); m.node_tree.links.new(sh, h.inputs[0]); sh = h.outputs[0]
        out = n('ShaderNodeOutputMaterial', {'Surface': sh if mask is None else n('ShaderNodeMixShader', {0: mask, 1: n('ShaderNodeBsdfTransparent'), 2: sh}).outputs[0]})
        if disp: m.node_tree.links.new(disp(n), out.inputs['Displacement']); m.displacement_method = 'BOTH'
        return m
    def plain(s, name, color, rough=.7, metal=0.0, **more):
        """Simple one-colour material, for blockouts and tiny parts."""
        return s.mat(name, lambda n: n('ShaderNodeBsdfPrincipled', {'Base Color': srgb(color), 'Roughness': rough, 'Metallic': metal, **more}))

# ---------------------------------------------------------------- numpy geometry
class Geo:
    """Collects pieces into one mesh: g = Geo(); g.add(V, F, mi); W.mesh('x', *g.get(), mats=[...], mi=g.mi())"""
    def __init__(s): s.V, s.F, s.M, s.n = [], [], [], 0
    def add(s, V, F, mi=0):
        V = np.asarray(V, float).reshape(-1, 3); s.V.append(V); s.F += [[int(i) + s.n for i in f] for f in F]; s.M += [mi] * len(F); s.n += len(V); return s
    def get(s): return np.vstack(s.V), s.F
    def mi(s): return np.array(s.M)
BOX_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def box(cx, cy, z0, w, d, h): x, y = w / 2, d / 2; return np.array([(cx + a, cy + b, z0 + c) for c in (0, h) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]), BOX_F
def turn(V, yaw, at=(0, 0, 0)): c, q = math.cos(yaw), math.sin(yaw); V = np.asarray(V, float); return np.c_[V[:, 0] * c - V[:, 1] * q, V[:, 0] * q + V[:, 1] * c, V[:, 2]] + np.asarray(at, float)
def grid(x, y, z):
    """Quads over a height grid: x (nx,), y (ny,), z (ny, nx)."""
    X, Y = np.meshgrid(x, y); nx = len(x); i = np.arange((len(y) - 1) * nx).reshape(-1, nx)[:, :-1].ravel(); return np.c_[X.ravel(), Y.ravel(), np.asarray(z).ravel()], np.c_[i, i + 1, i + 1 + nx, i + nx]
