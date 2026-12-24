"""kit.py - small tools for the monk: stage and camera, tubes, locks, projections"""
import bpy, sys, os, math, time
sys.path.insert(0, '/root/work/anime/src')
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import look, mh
P = look.PAL
TMP = '/root/work/anime/tmp/master/'
BUNDLE = '/root/work/anime/assets/human_base_meshes_bundle.blend'


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a + 1e-12), 0, 1)
    return t * t * (3 - 2 * t)


def mesh(name, v, f, col=None, mat=None, smooth_shade=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(i) for i in q) for q in f])
    me.update()
    me.polygons.foreach_set('use_smooth', [smooth_shade] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.collection).objects.link(ob)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []):
        me.materials.append(m)
    return ob


def co(ob):
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


def setco(ob, a):
    ob.data.vertices.foreach_set('co', np.asarray(a, float).ravel())
    ob.data.update()


def attr(ob, name, val):
    a = ob.data.attributes.get(name) or ob.data.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(val, dtype=np.float32))


def group(ob, name, w):
    vg = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)
    for i, x in enumerate(w):
        if x > 1e-4:
            vg.add([i], float(x), 'REPLACE')
    return vg


def catmull(pts, n):
    """n points evenly along a smooth curve through pts"""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False):
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return resample(np.array(out), n)


def resample(c, n):
    c = np.asarray(c, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, c[:, k]) for k in range(c.shape[1])], 1)


def frames(c, up=(0, -1, 0)):
    """tangent, side, normal along a curve; normal stays as near to `up` as it can (up may be an array)"""
    T = np.gradient(c, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    U = np.broadcast_to(np.asarray(up, float), c.shape).copy()
    N = U - (U * T).sum(1)[:, None] * T
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    S = np.cross(T, N)
    return T, S, N


def sweep(c, rx, ry, prof=None, k=12, up=(0, -1, 0), closed=False, cap=True):
    """cross-section swept along c. rx along side, ry along normal, prof: (k,2) unit outline. returns v,f, (t along, u around)"""
    n = len(c)
    if prof is None:
        a = np.linspace(0, 2 * np.pi, k, endpoint=False)
        prof = np.stack([np.cos(a), np.sin(a)], 1)
    k = len(prof)
    T, S, N = frames(c, up)
    rx, ry = np.broadcast_to(rx, n), np.broadcast_to(ry, n)
    v = (c[:, None] + S[:, None] * (prof[None, :, 0:1] * rx[:, None, None]) + N[:, None] * (prof[None, :, 1:2] * ry[:, None, None])).reshape(-1, 3)
    f = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for q in range(k):
            r = (q + 1) % k
            f.append((i * k + q, i * k + r, j * k + r, j * k + q))
    if cap and not closed:
        f.append(tuple(range(k - 1, -1, -1)))
        f.append(tuple((n - 1) * k + q for q in range(k)))
    t = np.repeat(np.linspace(0, 1, n), k)
    u = np.tile(np.arange(k) / k, n)
    return v, f, t, u


def join(parts):
    """list of (v, f) -> v, f"""
    V, F, o = [], [], 0
    for v, f in parts:
        V.append(np.asarray(v))
        F += [tuple(i + o for i in q) for q in f]
        o += len(v)
    return np.vstack(V), F


def bvh(v, f):
    return BVHTree.FromPolygons([tuple(p) for p in v], [tuple(q) for q in f])


# ---------- pictures ----------
def stage(res=(1200, 1200), spp=16, bg=('#7a5a86', '#e08a72')):
    s = look.setup(res=res, spp=spp)
    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    t = look.NT(w.node_tree)
    b = w.node_tree.nodes['Background']
    tc = t.n('ShaderNodeTexCoord')
    sp = t.n('ShaderNodeSeparateXYZ')
    t.l(tc.outputs['Window'], sp.inputs[0])
    t.put(b.inputs[0], t.mix(sp.outputs[1], look.lin(bg[1]), look.lin(bg[0])))
    c = bpy.data.cameras.new('c')
    cam = bpy.data.objects.new('c', c)
    bpy.context.scene.collection.objects.link(cam)
    s.camera = cam
    return s, cam


def shot(name, at, size, az=0, el=0, lens=85, res=None):
    """picture `size` metres tall round `at`; az 0 = from the front (-Y), + = towards his left (+X)"""
    s = bpy.context.scene
    if res:
        s.render.resolution_x, s.render.resolution_y = res
    cam = s.camera
    cam.data.lens = lens
    rx, ry = s.render.resolution_x, s.render.resolution_y
    h = 36 * min(1, ry / rx)
    if ry > rx:
        h = 36
    d = size * lens / h
    a, e = math.radians(az), math.radians(el)
    at = Vector(at)
    cam.location = at + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start = .02
    s.render.image_settings.file_format = 'JPEG'
    s.render.image_settings.quality = 92
    s.render.filepath = TMP + name + '.jpg'
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('SHOT', name, round(time.time() - t, 1))


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bundle(*names):
    with bpy.data.libraries.load(BUNDLE) as (a, b):
        b.objects = [n for n in names]
    for o in b.objects:
        o.parent = None
        bpy.context.collection.objects.link(o)
    return b.objects
