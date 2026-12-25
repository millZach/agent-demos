"""helpers for the train world: noise, bulk geometry, path of the rails, baked keys"""
import sys; sys.path.insert(0, "/root/work/christmas/common")
from kit import *
U = .0185; ZR = -.03; RG = .7835                  # one real metre, rail top, inside of the glass
def S(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def _h(i, j, k):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 1440662683) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffffff) / 0xffffff * 2 - 1
def vn(P, f=1.0, seed=0, octv=1, gain=.5):
    P = np.asarray(P, float); P = P if P.shape[-1] == 3 else np.concatenate([P, np.zeros(P.shape[:-1] + (1,))], -1); o = 0; a = 1; t = 0
    for q in range(octv):
        X = P * f + np.array([13.7, 7.1, 3.3]) * (seed + q * 5 + 1); i = np.floor(X); u = X - i; w = u * u * u * (u * (u * 6 - 15) + 10); i = i.astype(np.int64); r = 0
        for c in range(8):
            d = [(c >> b) & 1 for b in range(3)]; g = 1
            for b in range(3): g = g * (w[..., b] if d[b] else 1 - w[..., b])
            r = r + g * _h(i[..., 0] + d[0], i[..., 1] + d[1], i[..., 2] + d[2])
        o = o + a * r; t += a; a *= gain; f *= 2.03
    return o / t
def Rz(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, l], -1)], -2)
def Ry(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, o, s], -1), np.stack([o, l, o], -1), np.stack([-s, o, c], -1)], -2)
def Rx(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([l, o, o], -1), np.stack([o, c, -s], -1), np.stack([o, s, c], -1)], -2)
def _bev():
    idx = lambda c, k: (c[0] * 4 + c[1] * 2 + c[2]) * 3 + k; co = np.zeros((24, 3)); wh = np.zeros((24, 3))
    for a in range(2):
        for b in range(2):
            for c in range(2):
                for k in range(3): s = np.array([a, b, c]) * 2 - 1; co[idx((a, b, c), k)] = s * .5; w = -s.astype(float); w[k] = 0; wh[idx((a, b, c), k)] = w
    F = []; T = []
    for k in range(3):
        u, v = [q for q in range(3) if q != k]
        for s in range(2):
            f = []
            for uu, vv in ((0, 0), (1, 0), (1, 1), (0, 1)): c = [0, 0, 0]; c[k] = s; c[u] = uu; c[v] = vv; f.append(idx(c, k))
            F.append(f)
        for su in range(2):
            for sv in range(2):
                c0 = [0, 0, 0]; c0[u] = su; c0[v] = sv; c1 = list(c0); c1[k] = 1; F.append([idx(c0, u), idx(c1, u), idx(c1, v), idx(c0, v)])
    for a in range(2):
        for b in range(2):
            for c in range(2): T.append([idx((a, b, c), k) for k in range(3)])
    X = co + wh * .1; fix = lambda f: f if np.cross(X[f[1]] - X[f[0]], X[f[2]] - X[f[0]]) @ X[f].mean(0) > 0 else f[::-1]
    return co, wh, np.array([fix(f) for f in F]), np.array([fix(f) for f in T])
BC, BW, BF, BT = _bev()
class G:
    """collects geometry in real metres (or globe metres with scale 1), several materials, one object"""
    def __init__(s): s.V, s.F4, s.F3, s.M4, s.M3, s.A, s.n = [], [], [], [], [], [], 0; s.S4, s.S3 = [], []
    def add(s, V, F, m=0, smooth=True, a=0.0):
        V = np.asarray(V, float); F = np.asarray(F, int); s.V.append(V); s.A.append(np.broadcast_to(np.asarray(a, float), len(V))); q = F.shape[1] == 4
        (s.F4 if q else s.F3).append(F + s.n); (s.M4 if q else s.M3).append(np.broadcast_to(np.asarray(m, int), len(F))); (s.S4 if q else s.S3).append(np.full(len(F), smooth)); s.n += len(V)
    def boxes(s, C, D, R=None, b=.02, m=0, a=None):
        C = np.atleast_2d(np.asarray(C, float)); n = len(C); D = np.broadcast_to(np.asarray(D, float), (n, 3)); b = np.minimum(np.broadcast_to(np.asarray(b, float), (n,)), D.min(1) * .45)
        L = BC[None] * D[:, None] + BW[None] * b[:, None, None]
        if R is not None: L = np.einsum("nij,nkj->nki", np.broadcast_to(R, (n, 3, 3)), L)
        V = (L + C[:, None]).reshape(-1, 3); o = np.arange(n)[:, None, None] * 24; a = np.zeros(n) if a is None else np.broadcast_to(a, (n,)); m = np.broadcast_to(np.asarray(m), (n,))
        k = s.n; s.V.append(V); s.A.append(np.repeat(a, 24)); s.F4.append((BF[None] + o).reshape(-1, 4) + k); s.F3.append((BT[None] + o).reshape(-1, 3) + k); s.M4.append(np.repeat(m, len(BF))); s.M3.append(np.repeat(m, len(BT)))
        s.S4.append(np.zeros(n * len(BF), bool)); s.S3.append(np.zeros(n * len(BT), bool)); s.n += len(V)
    def box(s, c, d, m=0, R=None, b=.02, a=0.0): s.boxes([c], [d], None if R is None else R[None], b, m, a)
    def lathe(s, prof, o=(0, 0, 0), ax="x", m=0, seg=24, R=None, smooth=True, a=0.0, sq=None):
        """prof: (radius, position along the axis)"""
        p = np.asarray(prof, float); t = np.linspace(0, 2 * np.pi, seg, endpoint=False); r = np.maximum(p[:, :1], 1e-5); c, q = np.cos(t), np.sin(t)
        X = np.stack([r * c, r * q, np.broadcast_to(p[:, 1:2], (len(p), seg))], -1).reshape(-1, 3)
        X = X[:, [2, 0, 1]] if ax == "x" else X[:, [1, 2, 0]] if ax == "y" else X
        if R is not None: X = X @ R.T
        i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing="ij"); x = i * seg + j; y = i * seg + (j + 1) % seg; F = np.stack([x, y, y + seg, x + seg], -1).reshape(-1, 4)
        s.add(X + np.asarray(o, float), F, m, smooth, a)
    def tube(s, P, r, m=0, sides=8, a=0.0):
        P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; n = np.cross(T[0], [.31, .22, .92]); V = []; r = np.broadcast_to(r, len(P)); t = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        for p, q, w in zip(P, T, r): n = n - q * (n @ q); n /= np.linalg.norm(n) + 1e-12; V.append(p + w * (np.outer(np.cos(t), n) + np.outer(np.sin(t), np.cross(q, n))))
        i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); x = i * sides + j; y = i * sides + (j + 1) % sides; s.add(np.concatenate(V), np.stack([x, y, y + sides, x + sides], -1).reshape(-1, 4), m, True, a)
    def grid(s, X, m=0, smooth=True, a=0.0, flip=False):
        """X (i, j, 3)"""
        h, w = X.shape[:2]; i, j = np.meshgrid(np.arange(h - 1), np.arange(w - 1), indexing="ij"); x = i * w + j; F = np.stack([x, x + 1, x + w + 1, x + w], -1).reshape(-1, 4); s.add(X.reshape(-1, 3), F[:, ::-1] if flip else F, m, smooth, a if np.ndim(a) == 0 else np.asarray(a).ravel())
    def ell(s, c, r, m=0, R=None, seg=14, rings=9, nz=0.0, seed=0, a=0.0, half=False):
        v = np.linspace(1e-3, np.pi * (.5 if half else 1) - 1e-3, rings + 1); u = np.linspace(0, 2 * np.pi, seg, endpoint=False); D = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), 0 * u + 1)], -1).reshape(-1, 3)
        X = D * np.asarray(r, float) * (1 + nz * vn(D, 1.7, seed, 2))[:, None]; X = X if R is None else X @ R.T
        i, j = np.meshgrid(np.arange(rings), np.arange(seg), indexing="ij"); x = i * seg + j; y = i * seg + (j + 1) % seg; s.add(X + np.asarray(c, float), np.stack([x, x + seg, y + seg, y], -1).reshape(-1, 4), m, True, a)
    def obj(s, name, c, mats, scale=U, loc=None):
        V = (np.concatenate(s.V) * scale).astype(np.float32); f4 = np.concatenate(s.F4) if s.F4 else np.zeros((0, 4), int); f3 = np.concatenate(s.F3) if s.F3 else np.zeros((0, 3), int)
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); lo = np.concatenate([f4.ravel(), f3.ravel()]).astype(np.int32); me.loops.add(len(lo)); me.loops.foreach_set("vertex_index", lo)
        me.polygons.add(len(f4) + len(f3)); me.polygons.foreach_set("loop_start", np.concatenate([np.arange(len(f4)) * 4, len(f4) * 4 + np.arange(len(f3)) * 3]).astype(np.int32))
        for x in mats: me.materials.append(x)
        me.polygons.foreach_set("material_index", np.concatenate(s.M4 + s.M3).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.concatenate(s.S4 + s.S3)); me.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(s.A).astype(np.float32)); me.update(calc_edges=True)
        o = bpy.data.objects.new(name, me); c.objects.link(o)
        if loc is not None: o.location = loc
        return o
# ------------------------------------------------------------ the rails, seen from above. s = way along them, 0 at the tunnel mouth
_s = np.arange(-.5, 1.8, .001); _th = np.interp(_s, [.08, .80, .88, 1.34], [-17, -83.5, -83.5, 4]); _w = np.exp(-.5 * (np.arange(-150, 151) / 45.) ** 2); _w /= _w.sum(); _th = np.radians(np.convolve(np.pad(_th, 150, mode="edge"), _w, "valid"))
_x = np.cumsum(np.cos(_th)) * .001; _y = np.cumsum(np.sin(_th)) * .001; _i = np.searchsorted(_s, .85); _x += .10 - _x[_i]; _y += -.195 - _y[_i]
def pos(s, lat=0.0, z=0.0):
    """point on the rails; lat = to the left of the train"""
    s = np.asarray(s, float); a = np.interp(s, _s, _th); return np.stack([np.interp(s, _s, _x) - np.sin(a) * lat, np.interp(s, _s, _y) + np.cos(a) * lat, ZR + 0 * s + z], -1)
def head(s): return np.interp(s, _s, _th)
def rail_near(x, y):
    """distance to the rails, way along them, side (+ left of the train)"""
    q = np.arange(0, len(_s), 14); X = np.stack([np.ravel(x), np.ravel(y)], 1); d = np.full(len(X), 9.0); w = np.zeros(len(X)); sd = np.zeros(len(X))
    for a in range(0, len(X), 60000):
        D = X[a:a + 60000, None] - np.stack([_x[q], _y[q]], 1)[None]; e = (D ** 2).sum(-1); k = e.argmin(1); r = np.arange(len(k)); d[a:a + 60000] = np.sqrt(e[r, k]); w[a:a + 60000] = _s[q][k]; t = _th[q][k]; sd[a:a + 60000] = np.sign(-np.sin(t) * D[r, k, 0] + np.cos(t) * D[r, k, 1])
    sh = np.shape(x); return d.reshape(sh), w.reshape(sh), sd.reshape(sh)
VEL = .205
_tt = np.arange(13, 27, 1 / 240); _v = VEL * (1 - S(19.2, 21.6, _tt)); _d = np.cumsum(_v) / 240; _d += .85 - np.interp(18.1, _tt, _d)
def front(t): return np.interp(t, _tt, _d)         # way of the plough tip
def birth(s): return np.interp(s, _d, _tt)          # second at which the plough tip passes s
def bake(o, path, fr, val, interp="LINEAR"):
    val = np.asarray(val, float); val = val if val.ndim == 2 else val[:, None]; one = val.shape[1] == 1; o.keyframe_insert(path, frame=float(fr[0])); ac = o.animation_data.action; fc = [f for f in ac.layers[0].strips[0].channelbags[0].fcurves if f.data_path == path]
    for k, f in enumerate(sorted(fc, key=lambda f: f.array_index)):
        n = len(fr); f.keyframe_points.add(n - len(f.keyframe_points)); f.keyframe_points.foreach_set("co", np.stack([fr, val[:, k]], 1).astype(np.float32).ravel()); f.keyframe_points.foreach_set("interpolation", np.full(n, dict(CONSTANT=0, LINEAR=1, BEZIER=2)[interp], np.int32)); f.update()
