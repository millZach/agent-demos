import sys, os, time; sys.path.insert(0, "/root/work/christmas/common"); sys.path.insert(0, "/root/work/christmas/w_moon"); from kit import *
HERE = "/root/work/christmas/w_moon/"; TEX = HERE + "tex/"; CACHE = HERE + "cache/"; os.makedirs(CACHE, exist_ok=True)
_T = np.random.default_rng(5).random((32, 32, 32)).astype(np.float32) * 2 - 1
def vn(P, sc=1.0, seed=0):
    """value noise -1..1 for points (n,3)"""
    q = np.asarray(P, np.float32) * sc + np.float32(seed * 7.31 + 100); i = np.floor(q).astype(np.int32); f = q - i; f = f * f * (3 - 2 * f); i &= 31; j = (i + 1) & 31
    a, b, c = i.T; d, e, g = j.T; x, y, z = f.T
    l = lambda u, v, w: u + (v - u) * w
    return l(l(l(_T[a, b, c], _T[d, b, c], x), l(_T[a, e, c], _T[d, e, c], x), y), l(l(_T[a, b, g], _T[d, b, g], x), l(_T[a, e, g], _T[d, e, g], x), y), z)
def fbm(P, sc=1.0, oct=4, seed=0, g=.5):
    s = 0; a = 1; t = 0
    for k in range(oct): s = s + a * vn(P, sc * 2.03 ** k, seed + k); t += a; a *= g
    return s / t
ss = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
rz = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]])
rx = lambda a: np.array([[1.0, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
ry = lambda a: np.array([[np.cos(a), 0, np.sin(a)], [0, 1.0, 0], [-np.sin(a), 0, np.cos(a)]])
SUN = np.array([-.68, .49, .545]); SUN /= np.linalg.norm(SUN)
# hero numbers: S = globe metres per real metre
S = .225; H = np.array([.185, -.175, -.215]); TURN = np.radians(-58); SWITCH = np.array([-.43, -.56, .43])
def hero(p): return H + (np.asarray(p, float) @ rz(TURN).T) * S
DOME = np.array([hero(SWITCH)[0] - .150, hero(SWITCH)[1] - .018, -.217])
def join(name, objs, c):
    """one mesh from many (keeps materials)"""
    V, F, M, mats, n, L = [], [], [], [], 0, []
    bm = bpy.data.meshes.new(name); import bmesh; b = bmesh.new()
    for o in objs:
        me = o.data; mp = []
        for m in (me.materials[:] or [None]):
            if m not in mats: mats.append(m)
            mp.append(mats.index(m))
        k = len(b.faces); me.transform(o.matrix_basis); b.from_mesh(me); b.faces.ensure_lookup_table()
        for f in b.faces[k:]: f.material_index = mp[min(f.material_index, len(mp) - 1)]
    b.to_mesh(bm); b.free()
    for m in mats: bm.materials.append(m)
    for o in objs:
        me = o.data; bpy.data.objects.remove(o)
        if me.users == 0: bpy.data.meshes.remove(me)
    o = bpy.data.objects.new(name, bm); c.objects.link(o); return o
def box(name, size, c, mat, loc=(0, 0, 0), rot=None, bev=.12, seg=2):
    """box with round edges, bev = share of the smallest side"""
    import bmesh; b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0)
    for v in b.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(b, geom=b.edges[:], offset=min(size) * bev, segments=seg, profile=.5, affect="EDGES"); m = bpy.data.meshes.new(name); b.to_mesh(m); b.free()
    m.polygons.foreach_set("use_smooth", [True] * len(m.polygons)); m.materials.append(mat); o = bpy.data.objects.new(name, m); c.objects.link(o)
    R_ = np.eye(3) if rot is None else rot; M = Matrix(R_.tolist()).to_4x4(); M.translation = Vector(loc); o.matrix_basis = M; return o
def lathe(name, prof, c, mat, loc=(0, 0, 0), rot=None, n=64):
    """turn a profile [(radius, height)] round z"""
    p = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False); V = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.outer(p[:, 1], np.ones(n))], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(n), indexing="ij"); x = i * n + j; y = i * n + (j + 1) % n
    o = quads(name, V, np.stack([x, y, y + n, x + n], -1).reshape(-1, 4), c, mat); M = Matrix((np.eye(3) if rot is None else rot).tolist()).to_4x4(); M.translation = Vector(loc); o.matrix_basis = M; return o
def rod(name, a, b, r, c, mat, sides=10):
    a, b = np.asarray(a, float), np.asarray(b, float); return tube(name, np.linspace(a, b, 3), r, c, mat, sides)
def curve(pts, n=80):
    """smooth line through points"""
    p = np.asarray(pts, float); p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); o = []
    k = max(2, n // (len(p) - 3))
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, k, endpoint=False)[:, None]; a, b, c_, d = p[i - 1:i + 3]; o.append(.5 * (2 * b + (c_ - a) * t + (2 * a - 5 * b + 4 * c_ - d) * t ** 2 + (3 * b - a - 3 * c_ + d) * t ** 3))
    return np.concatenate(o + [p[-2:-1]])
def attr(o, name, v):
    v = np.asarray(v, np.float32)
    if v.ndim == 1: o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", v)
    else: o.data.attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([v, np.ones((len(v), 1), np.float32)], 1).ravel())
def verts(o): v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3)
