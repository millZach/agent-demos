"""collector for merged meshes, all in real metres; S turns real metres into globe metres"""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
S = .025; RG = 31.35; WL = -14.0; pi = np.pi
rng = np.random.default_rng(11)
def Rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def Rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])
def sm(a, b, v): u = np.clip((np.asarray(v, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def _h(i, j, k=0, s=0):
    i = np.asarray(i); j = np.asarray(j); np.seterr(over="ignore")
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + np.asarray(k).astype(np.int64) * 2147483647 + s * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n = ((n ^ (n >> 16)) * 2246822519) & 0xffffffff; return ((n ^ (n >> 13)) & 0xffffff) / float(0xffffff)
def noise(x, y, s=0):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); i = i.astype(np.int64); j = j.astype(np.int64)
    return (_h(i, j, 0, s) * (1 - u) + _h(i + 1, j, 0, s) * u) * (1 - v) + (_h(i, j + 1, 0, s) * (1 - u) + _h(i + 1, j + 1, 0, s) * u) * v
def fbm(x, y, o=4, s=0, g=.5):
    a, r, t = 1.0, 0, 0
    for k in range(o): r = r + a * noise(np.asarray(x) * 2 ** k + 17.3 * k, np.asarray(y) * 2 ** k - 9.1 * k, s + k); t += a; a *= g
    return r / t
def noise3(P, s=0):
    P = np.asarray(P, float); I = np.floor(P); f = P - I; f = f * f * (3 - 2 * f); I = I.astype(np.int64); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + _h(I[..., 0] + a, I[..., 1] + b, I[..., 2] + c, s) * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return r
# chamfered box template
_SG = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float); _TS = np.repeat(_SG, 3, 0); _IN = np.ones((24, 3))
for _c in range(8):
    for _a in range(3): _IN[_c * 3 + _a, _a] = 0
def _tmpl():
    P = _TS - _TS * _IN * .2; ci = lambda x, y, z: ((x + 1) // 2) * 4 + ((y + 1) // 2) * 2 + (z + 1) // 2; Q, T = [], []
    def fix(f): p = P[f]; n = np.cross(p[1] - p[0], p[2] - p[0]); return f if n @ p.mean(0) > 0 else f[::-1]
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            f = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)): w = [0, 0, 0]; w[a] = s; w[b] = u; w[c] = v; f.append(ci(*w) * 3 + a)
            Q.append(fix(f))
        for u in (-1, 1):
            for v in (-1, 1):
                w0 = [0, 0, 0]; w0[a] = -1; w0[b] = u; w0[c] = v; w1 = list(w0); w1[a] = 1; Q.append(fix([ci(*w0) * 3 + b, ci(*w0) * 3 + c, ci(*w1) * 3 + c, ci(*w1) * 3 + b]))
    for c in range(8): T.append(fix([c * 3, c * 3 + 1, c * 3 + 2]))
    return np.array(Q), np.array(T)
_BQ, _BT = _tmpl()
def polytube(P, r, sides=6, cap=True):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; n = np.cross(T[0], [.31, .22, .92]); V = []; r = np.broadcast_to(r, len(P)); a = np.linspace(0, 2 * pi, sides, endpoint=False)
    for p, t, q in zip(P, T, r): n = n - t * (n @ t); n /= np.linalg.norm(n) + 1e-12; b = np.cross(t, n); V.append(p + q * (np.outer(np.cos(a), n) + np.outer(np.sin(a), b)))
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); A = i * sides + j; B = i * sides + (j + 1) % sides; F = [np.stack([A, B, B + sides, A + sides], -1).reshape(-1, 4)]
    if cap: F += [np.arange(sides)[::-1][None], (np.arange(sides) + (len(P) - 1) * sides)[None]]
    return np.concatenate(V), F
class Geo:
    def __init__(s): s.b = {}; s.st = [(np.eye(3), np.zeros(3))]
    def push(s, R=None, t=(0, 0, 0)): A, b = s.st[-1]; R = np.eye(3) if R is None else R; s.st.append((A @ R, A @ np.asarray(t, float) + b)); return s
    def __enter__(s): return s
    def __exit__(s, *a): s.st.pop()
    def add(s, mat, V, F, col=(.5, .5, .5), rnd=None, smooth=True):
        A, b = s.st[-1]; V = np.asarray(V, float).reshape(-1, 3) @ A.T + b; F = F if isinstance(F, list) else [F]; d = s.b.setdefault(mat, dict(V=[], F=[], C=[], S=[], n=0))
        C = np.empty((len(V), 4)); C[:, :3] = col; C[:, 3] = rng.random() if rnd is None else rnd; d["V"].append(V); d["C"].append(C)
        for f in F:
            f = np.asarray(f, np.int64); f = f.reshape(-1, f.shape[-1])
            if len(f): d["F"].append(f + d["n"]); d["S"].append(np.full(len(f), smooth))
        d["n"] += len(V)
    def boxes(s, mat, C, H, R=None, b=.012, col=(.5, .5, .5), rnd=None):
        C = np.asarray(C, float).reshape(-1, 3); n = len(C); H = np.broadcast_to(np.asarray(H, float), (n, 3)); b = np.minimum(b, H.min(1) * .45)[:, None, None]
        P = _TS[None] * H[:, None] - _TS[None] * _IN[None] * b
        if R is not None: P = np.einsum("nij,nkj->nki", np.broadcast_to(R, (n, 3, 3)), P)
        P = P + C[:, None]; o = (np.arange(n) * 24)[:, None, None]; rnd = rng.random(n) if rnd is None else np.broadcast_to(rnd, n); col = np.broadcast_to(np.asarray(col, float), (n, 3))
        s.add(mat, P.reshape(-1, 3), [(_BQ[None] + o).reshape(-1, 4), (_BT[None] + o).reshape(-1, 3)], np.repeat(col, 24, 0), np.repeat(rnd, 24), False)
    def box(s, mat, c, size, R=None, b=.012, col=(.5, .5, .5)): s.boxes(mat, [c], [np.array(size) / 2], R, b, col)
    def beam(s, mat, p, q, w, col=(.5, .5, .5), h=None, b=.01):
        """square timber from p to q"""
        p, q = np.asarray(p, float), np.asarray(q, float); z = q - p; L = np.linalg.norm(z); z = z / L; x = np.cross(z, [0, 0, 1.0]) if abs(z[2]) < .95 else np.cross(z, [0, 1.0, 0]); x /= np.linalg.norm(x); s.boxes(mat, [(p + q) / 2], [[w / 2, (h or w) / 2, L / 2]], np.stack([x, np.cross(z, x), z], 1), b, col)
    def tube(s, mat, P, r, sides=6, col=(.5, .5, .5), cap=True): V, F = polytube(P, r, sides, cap); s.add(mat, V, F, col)
    def rope(s, mat, p, q, r=.02, sag=.2, n=14, sides=4, col=(.5, .5, .5)):
        t = np.linspace(0, 1, n)[:, None]; P = np.asarray(p, float) * (1 - t) + np.asarray(q, float) * t; P[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]; s.tube(mat, P, r, sides, col)
    def grid(s, mat, P, col=(.5, .5, .5), rnd=None, close=False, smooth=True, keep=None):
        nu, nv = P.shape[:2]; i, j = np.meshgrid(np.arange(nu - (0 if close else 1)), np.arange(nv - 1), indexing="ij"); a = i * nv + j; b = ((i + 1) % nu) * nv + j; F = np.stack([a, b, b + 1, a + 1], -1).reshape(-1, 4)
        if keep is not None: F = F[keep.ravel()[F].any(1)]
        s.add(mat, P.reshape(-1, 3), F, np.asarray(col).reshape(-1, 3) if np.ndim(col) > 1 else col, rnd, smooth)
    def lathe(s, mat, prof, seg=48, col=(.5, .5, .5), wob=0, seed=0):
        a = np.linspace(0, 2 * pi, seg, endpoint=False); pr = np.asarray(prof, float); r = pr[None, :, 0] * np.ones((seg, 1))
        if wob: r = r * (1 + wob * (noise(np.cos(a)[:, None] * 2 + 9, np.sin(a)[:, None] * 2 + pr[None, :, 1] * 1.3, seed) - .5))
        P = np.stack([r * np.cos(a)[:, None], r * np.sin(a)[:, None], pr[None, :, 1] * np.ones((seg, 1))], -1); s.grid(mat, P, col if np.ndim(col) == 1 else np.broadcast_to(np.asarray(col, float)[None], (seg, len(pr), 3)).copy(), close=True)
    def blob(s, mat, c, r, col=(.5, .5, .5), n=14, amp=.0, freq=1.0, seed=0, R=None, flat=None):
        u = np.linspace(0, 2 * pi, 2 * n, endpoint=False); v = np.linspace(0, pi, n + 1); D = np.stack([np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones(2 * n), np.cos(v))], -1); q = np.ones(D.shape[:2])
        if amp: q = 1 + amp * (noise3(D * freq + 5 + seed * 3.7, seed) - .5) * 2 + amp * .5 * (noise3(D * freq * 2.3 + 1 + seed, seed + 5) - .5) * 2 + amp * .25 * (noise3(D * freq * 5.1 + 1 + seed, seed + 9) - .5) * 2
        P = D * q[..., None] * np.asarray(r, float)
        if flat is not None: P[..., 2] = np.maximum(P[..., 2], flat)
        if R is not None: P = P @ R.T
        s.grid(mat, (P + np.asarray(c, float))[:, ::-1], col, close=True)
    def icicles(s, P, L, r, mat="icicle"):
        P = np.asarray(P, float); n = len(P); t = np.array([0, .12, .35, .65, .88, 1.0]); w = np.array([1, .8, .55, .33, .16, .02]); a = np.linspace(0, 2 * pi, 5, endpoint=False); L = np.asarray(L); r = np.broadcast_to(r, n)
        k = 1 + .25 * (rng.random((n, 6)) - .5); V = np.zeros((n, 6, 5, 3)); V[..., 0] = (r[:, None] * w * k)[..., None] * np.cos(a) + P[:, None, None, 0]; V[..., 1] = (r[:, None] * w * k)[..., None] * np.sin(a) + P[:, None, None, 1]; V[..., 2] = (P[:, 2, None] - L[:, None] * t)[..., None]
        i, j = np.meshgrid(np.arange(5), np.arange(5), indexing="ij"); A = i * 5 + j; B = i * 5 + (j + 1) % 5; f = np.stack([A, A + 5, B + 5, B], -1).reshape(-1, 4); s.add(mat, V.reshape(-1, 3), (f[None] + (np.arange(n) * 30)[:, None, None]).reshape(-1, 4), (.7, .8, .9), np.repeat(rng.random(n), 30))
    def slab(s, o, U, W, T, res=.12, seed=0, mat="snow", fn=None, up=(0, 0, 1.0), p=6.0):
        """snow lying on the parallelogram o + u U + w W, thickness T measured along up, round edges"""
        o, U, W, up = [np.asarray(q, float) for q in (o, U, W, up)]; lu, lw = np.linalg.norm(U), np.linalg.norm(W); nu, nw = max(9, int(lu / res)), max(9, int(lw / res)); c = lambda n: (1 - np.cos(np.linspace(0, pi, n))) / 2 * .5 + np.linspace(0, 1, n) * .5
        u, w = np.meshgrid(c(nu), c(nw), indexing="ij"); e = lambda q: np.clip(1 - np.abs(2 * q - 1) ** p, 0, 1) ** .5; h = T * e(u) * e(w) * (.72 + .56 * fbm(u * lu * .8 + seed * 7.7, w * lw * .8 + seed * 3.1, 3, seed))
        if fn is not None: h = fn(u, w, h)
        P = o + u[..., None] * U + w[..., None] * W + (h - .015)[..., None] * up; s.grid(mat, P if np.cross(U, W) @ up > 0 else P[:, ::-1], (.9, .9, .9))
    def build(s, c, mats, prefix="", origin=(0, 0, 0), clip=False):
        out = {}
        for k, d in s.b.items():
            V = np.concatenate(d["V"]) - np.asarray(origin, float)
            if clip: l_ = np.linalg.norm(V, axis=1); V *= np.minimum(1, (RG - .03) / np.maximum(l_, 1e-6))[:, None]
            V = V * S; m = bpy.data.meshes.new(prefix + k); L = np.concatenate([f.ravel() for f in d["F"]]).astype(np.int32); sz = np.concatenate([np.full(len(f), f.shape[1]) for f in d["F"]]); st = np.concatenate([[0], np.cumsum(sz)[:-1]]).astype(np.int32)
            m.vertices.add(len(V)); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); m.loops.add(len(L)); m.loops.foreach_set("vertex_index", L); m.polygons.add(len(sz)); m.polygons.foreach_set("loop_start", st); m.update(calc_edges=True); m.polygons.foreach_set("use_smooth", np.concatenate(d["S"]))
            m.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(d["C"]).astype(np.float32).ravel()); m.materials.append(mats[k]); m.validate(); o = bpy.data.objects.new(prefix + k, m); o.location = np.asarray(origin, float) * S; c.objects.link(o); out[k] = o
        return out
