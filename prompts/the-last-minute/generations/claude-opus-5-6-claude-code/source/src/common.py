"""The Last Minute: shared numbers and helpers. Owner: the lead. Do not edit; ask for changes.
Meters, Z up. Standing in the Well and facing the wall of years: +X is right, +Y goes into the wall."""
import bpy, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

# ------------------------------------------------------------------ the world
R_DRUM = 2.5          # drum radius
L_DRUM = 22.0         # drum length, front cap to back cap, along local Y
DAY = L_DRUM / 365.0  # one plate and its gap
WALL_Y = 45.0         # face of the wall of years (the Well is x -45..45, y -45..45, corners cut by 10)
CAP_Y = 41.0          # front cap of a drum that rests in its cradle (it sticks out 4 m)
COL_P, ROW_P, RAIL = 6.5, 8.0, 6.0   # column pitch, row pitch, width of the central rail slot
Z_2020 = -16.0        # centre height of the 2020s row
Z_CEIL, Z_STREET, Z_LEDGE = 60.0, 92.0, 132.0   # Well ceiling, road surface, top of the rooftop ledge
THROAT = (0.0, -22.0)  # centre (x, y) of the road hatch and of the shaft below it
THROAT_R = 11.0        # half width of that octagonal shaft
FACADE_Y = -37.0       # front face of the building whose roof we start on; the street is at y > FACADE_Y
Z_BOTTOM = -4300.0

def col_x(digit):
    s, k = (1, digit - 5) if digit >= 5 else (-1, 4 - digit)
    return s * (RAIL / 2 + COL_P / 2 + k * COL_P)

def row_z(year):
    return Z_2020 - (2020 - year // 10 * 10) / 10 * ROW_P

def cradle(year):
    """centre of the FRONT CAP of this year's drum at rest"""
    return Vector((col_x(year % 10), CAP_Y, row_z(year)))

def days(year):
    return 366 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 365

# ------------------------------------------------------------------ motion helpers
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lerp(a, b, k): return a + (b - a) * k
def ease(t, a, b):
    """0 before a, 1 after b, smooth start and stop"""
    k = clamp((t - a) / (b - a)); return k * k * k * (k * (k * 6 - 15) + 10)
def ease_in(t, a, b, p=2.0): return clamp((t - a) / (b - a)) ** p
def ease_out(t, a, b, p=2.0): return 1 - (1 - clamp((t - a) / (b - a))) ** p

# ------------------------------------------------------------------ scene helpers
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c

def add(name, data, c, loc=(0, 0, 0), rot=None, scale=None, mat=None):
    o = bpy.data.objects.new(name, data); c.objects.link(o)
    o.rotation_mode = 'QUATERNION'; o.location = loc
    if rot is not None: o.rotation_quaternion = rot if isinstance(rot, Quaternion) else Euler(rot).to_quaternion()
    if scale is not None: o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if mat is not None and data is not None and hasattr(data, 'materials'):
        if len(data.materials): data.materials[0] = mat
        else: data.materials.append(mat)
    return o

def mesh(name, verts, faces, smooth=False):
    """fast mesh from lists or numpy arrays. faces: list of index tuples, or an (n,3) or (n,4) array"""
    me = bpy.data.meshes.new(name)
    v = np.asarray(verts, dtype=np.float32).reshape(-1, 3)
    if isinstance(faces, np.ndarray):
        n, k = faces.shape; li = faces.astype(np.int32).ravel(); ls = np.arange(n, dtype=np.int32) * k
    else:
        n = len(faces); li = np.fromiter((i for f in faces for i in f), dtype=np.int32)
        ls = np.concatenate([[0], np.cumsum([len(f) for f in faces])[:-1]]).astype(np.int32) if n else np.zeros(0, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li)
    me.polygons.add(n); me.polygons.foreach_set('loop_start', ls)
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(n, dtype=bool))
    me.update(calc_edges=True); me.validate(); return me

def revolve(profile, seg=96, axis='Y', closed=False):
    """verts, faces (quads) of a profile [(r, h), ...] turned round an axis"""
    p = np.asarray(profile, float); n = len(p); a = np.arange(seg) * 2 * math.pi / seg
    r, h = p[:, 0][:, None], np.repeat(p[:, 1][:, None], seg, 1); c, s = r * np.cos(a), r * np.sin(a)
    v = {'Y': np.stack([c, h, s], -1), 'Z': np.stack([c, s, h], -1), 'X': np.stack([h, c, s], -1)}[axis].reshape(-1, 3)
    m = n if closed else n - 1; i = np.arange(m)[:, None]; j = np.arange(seg)[None]; i2 = (i + 1) % n; j2 = (j + 1) % seg
    f = np.stack([i * seg + j, i * seg + j2, i2 * seg + j2, i2 * seg + j], -1).reshape(-1, 4)
    return v, f

def box(sx, sy, sz, c=(0, 0, 0)):
    x, y, z = sx / 2, sy / 2, sz / 2
    v = np.array([(a * x + c[0], b * y + c[1], d * z + c[2]) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)])
    return v, np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

def join(parts):
    """merge [(verts, faces), ...] into one (verts, faces list)"""
    V, F, n = [], [], 0
    for v, f in parts:
        v = np.asarray(v, float); V.append(v); F += [tuple(int(i) + n for i in q) for q in f]; n += len(v)
    return np.concatenate(V), F

def bevel(o, width=0.01, seg=2, angle=0.6):
    m = o.modifiers.new('bevel', 'BEVEL'); m.width = width; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = angle
    m.harden_normals = False; return m

def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; return o

def scatter(name, src, mats, c, props=None):
    """thousands of cheap copies of one object (or collection). mats: list of Matrix or an (n,4,4) array. props: {name: array of n floats},
    read in the shader with an Attribute node set to INSTANCER. The source object is taken out of the render."""
    M = np.asarray([np.asarray(m) for m in mats], float).reshape(-1, 4, 4); n = len(M)
    loc = M[:, :3, 3]; sc = np.linalg.norm(M[:, :3, :3], axis=1); q = np.empty((n, 4))
    for i in range(n): q[i] = Matrix((M[i, :3, :3] / sc[i]).tolist()).to_quaternion()
    me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', loc.astype(np.float32).ravel())
    a = me.attributes.new('rot', 'QUATERNION', 'POINT'); a.data.foreach_set('value', q.astype(np.float32).ravel())
    a = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', sc.astype(np.float32).ravel())
    for k, v in (props or {}).items():
        a = me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, np.float32))
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree'); N, L = ng.nodes, ng.links
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); ip = N.new('GeometryNodeInstanceOnPoints')
    if isinstance(src, bpy.types.Collection):
        s = N.new('GeometryNodeCollectionInfo'); s.inputs['Collection'].default_value = src; so = s.outputs[0]
    else:
        s = N.new('GeometryNodeObjectInfo'); s.inputs['Object'].default_value = src; s.inputs['As Instance'].default_value = True; so = s.outputs['Geometry']; src.hide_render = True
    ra, sa = N.new('GeometryNodeInputNamedAttribute'), N.new('GeometryNodeInputNamedAttribute')
    ra.data_type = 'QUATERNION'; ra.inputs['Name'].default_value = 'rot'; sa.data_type = 'FLOAT_VECTOR'; sa.inputs['Name'].default_value = 'scl'
    out = lambda nd: [x for x in nd.outputs if x.enabled and x.name == 'Attribute'][0]
    L.new(gi.outputs[0], ip.inputs['Points']); L.new(so, ip.inputs['Instance']); L.new(out(ra), ip.inputs['Rotation']); L.new(out(sa), ip.inputs['Scale']); L.new(ip.outputs[0], go.inputs[0])
    o = bpy.data.objects.new(name, me); c.objects.link(o); md = o.modifiers.new('copies', 'NODES'); md.node_group = ng; return o

def ghost(o, camera=True, shadow=False, diffuse=False, glossy=False, transmission=False):
    """choose which rays see an object: glow shells, light bulbs and other tricks"""
    o.visible_camera, o.visible_shadow, o.visible_diffuse, o.visible_glossy, o.visible_transmission = camera, shadow, diffuse, glossy, transmission; o.visible_volume_scatter = False; return o

# ------------------------------------------------------------------ animation: pose(t) sets things, bake() turns them into keys so motion blur works
DYN, DYNV = [], []
def dyn(*objs):
    """register objects that pose() moves (location, rotation_quaternion, scale of the object itself)"""
    for o in objs: o.rotation_mode = 'QUATERNION'; DYN.append(o)
    return objs[0]
def dynval(owner, path, index=-1):
    """register one number that pose() changes: dynval(light.data, 'energy'), dynval(mat.node_tree, 'nodes["x"].outputs[0].default_value')"""
    DYNV.append((owner, path, index))

def bake(poses, frames, fps):
    fr = np.asarray(sorted(frames), float); R = {}; Q = {i: [] for i in range(len(DYNV))}
    for f in fr:
        for p in poses: p(f / fps)
        for i, o in enumerate(DYN): R.setdefault(i, []).append((*o.location, *o.rotation_quaternion, *o.scale))
        for i, (ow, path, ix) in enumerate(DYNV):
            v = ow.path_resolve(path); Q[i].append(float(v if ix < 0 else v[ix]))
    def curve(idb, path, ix, vals):
        if np.ptp(vals) < 1e-9: return
        if not idb.animation_data: idb.animation_data_create()
        ad = idb.animation_data
        if not ad.action: ad.action = bpy.data.actions.new(idb.name + '_a')
        fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=max(ix, 0)) if ix >= 0 else ad.action.fcurve_ensure_for_datablock(idb, path)
        fc.keyframe_points.clear(); fc.keyframe_points.add(len(fr)); co = np.empty(2 * len(fr)); co[::2] = fr; co[1::2] = vals
        fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.ones(len(fr), dtype=np.int32)); fc.update()
    for i, o in enumerate(DYN):
        a = np.array(R[i]); q = a[:, 3:7]
        for k in range(1, len(q)):
            if q[k] @ q[k - 1] < 0: q[k] *= -1
        for j, (path, ix) in enumerate([('location', 0), ('location', 1), ('location', 2)] + [('rotation_quaternion', k) for k in range(4)] + [('scale', k) for k in range(3)]): curve(o, path, ix, a[:, j])
    for i, (ow, path, ix) in enumerate(DYNV): curve(ow if isinstance(ow, bpy.types.ID) else ow.id_data, path, ix, np.array(Q[i]))

def rng(*key):
    """repeatable random numbers: rng('wall', year). Never use random, noise_vector or hash(): they differ between runs."""
    import zlib; return np.random.default_rng(zlib.crc32(repr(key).encode()))
