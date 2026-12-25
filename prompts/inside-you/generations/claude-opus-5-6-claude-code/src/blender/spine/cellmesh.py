"""Tools for closed cell parts: fields of round tubes, meshes with exact wall thickness, checks, glb and bin export."""
import os, sys, json, numpy as np
os.environ.setdefault('NUMBA_NUM_THREADS', '24'); os.environ.setdefault('NUMBA_CACHE_DIR', '/root/work/insideyou/spine/tmp/nb')
sys.path.insert(0, '/root/work/insideyou/spine/pylib')
import numba as nb
from skimage import measure
import fast_simplification as fs, manifold3d
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

# ---------- noise ----------
@nb.njit(inline='always')
def _h(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return n ^ (n >> 16)
@nb.njit(inline='always')
def _g(h, x, y, z):
    h &= 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if h == 12 or h == 14 else z)
    return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)
@nb.njit
def noise(x, y, z, s):
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); x -= i; y -= j; z -= k
    u = x * x * x * (x * (x * 6 - 15) + 10); v = y * y * y * (y * (y * 6 - 15) + 10); w = z * z * z * (z * (z * 6 - 15) + 10)
    r = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r += (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w) * _g(_h(i + a, j + b, k + c, s), x - a, y - b, z - c)
    return r

# ---------- tubes ----------
@nb.njit(inline='always')
def _seg(px, py, pz, S, i):
    ax, ay, az, ra, bx, by, bz, rb = S[i, 0], S[i, 1], S[i, 2], S[i, 3], S[i, 4], S[i, 5], S[i, 6], S[i, 7]
    dx, dy, dz = bx - ax, by - ay, bz - az; L = dx * dx + dy * dy + dz * dz + 1e-12
    t = ((px - ax) * dx + (py - ay) * dy + (pz - az) * dz) / L; t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    ex, ey, ez = px - ax - t * dx, py - ay - t * dy, pz - az - t * dz
    return np.sqrt(ex * ex + ey * ey + ez * ez) - (ra + t * (rb - ra))
@nb.njit(parallel=True, cache=True)
def tubes(P, S, start, k):
    """P (n,3). S rows a(3) ra b(3) rb. Path j owns S[start[j]:start[j+1]]. Blend width k between paths."""
    out = np.empty(len(P))
    for q in nb.prange(len(P)):
        x, y, z = P[q, 0], P[q, 1], P[q, 2]; m = 1e9; acc = 0.0
        for j in range(len(start) - 1):
            d = 1e9
            for i in range(start[j], start[j + 1]):
                e = _seg(x, y, z, S, i)
                if e < d: d = e
            if d < m:
                acc = acc * np.exp((d - m) / k) + 1.0 if m < 1e8 else 1.0; m = d
            else: acc += np.exp((m - d) / k)
        out[q] = m - k * np.log(acc)
    return out
@nb.njit(parallel=True, cache=True)
def rough(P, a, l, s):
    out = np.empty(len(P))
    for q in nb.prange(len(P)): out[q] = a * noise(P[q, 0] / l, P[q, 1] / l, P[q, 2] / l, s)
    return out
def smax(a, b, k): h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)
def smin(a, b, k): return -smax(-a, -b, k)

def curve(pts, radii, n=8):
    """Smooth path through points: list of segments with radii."""
    p = np.array(pts, float); r = np.array(radii, float) * np.ones(len(p)); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); rr = np.r_[r[0], r, r[-1]]
    X, R = [], []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            f = lambda a, b, c, d: 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            X.append(f(*q[i - 1:i + 3])); R.append(rr[i] + (rr[i + 1] - rr[i]) * (t * t * (3 - 2 * t)))
    X.append(p[-1]); R.append(r[-1]); X, R = np.array(X), np.array(R)
    return np.c_[X[:-1], R[:-1], X[1:], R[1:]]
class Tubes:
    def __init__(s, paths, k): s.S = np.vstack(paths); s.start = np.r_[0, np.cumsum([len(p) for p in paths])].astype(np.int64); s.k = k
    def __call__(s, P): return tubes(P, s.S, s.start, s.k)

# ---------- meshing ----------
def grad(f, P, e=0.02):
    g = np.empty_like(P)
    for a in range(3): d = np.zeros(3); d[a] = e; g[:, a] = (f(P + d) - f(P - d)) / (2 * e)
    return g
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
def true(f):
    """Distance in first order: f over the length of its gradient."""
    def g(P): return f(P) / np.clip(np.linalg.norm(grad(f, P), axis=1), 0.35, 3)
    return g
def field(f, lo, hi, h):
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]; V = np.empty([len(a) for a in ax], np.float32)
    n = 12
    for i in range(0, len(ax[0]), n):
        g = np.stack(np.meshgrid(ax[0][i:i + n], ax[1], ax[2], indexing='ij'), -1); V[i:i + n] = f(g.reshape(-1, 3)).reshape(g.shape[:3])
    return V, np.array([a[0] for a in ax])
def surface(f, lo, hi, h, target=None, keep=None, steps=3, VO=None):
    """Closed mesh of f = 0. target: triangle count. keep: smallest component volume."""
    V, o = VO or field(f, lo, hi, h); v, t, _, _ = measure.marching_cubes(V, 0.0, spacing=(h,) * 3); v = v + o; t = t[:, ::-1] if vol(v, t) < 0 else t
    if keep is not None: v, t = parts(v, t, keep)
    v = snap(f, v, steps, h)
    if target and len(t) > target:
        whole = not loops_any(t)
        for agg, more in ((3, 1), (7, 1), (5, 1.15), (3, 1.4), (1, 2)):                          # until the result is a clean closed surface
            a, b = v, t
            for _ in range(4):                                                                   # one pass can stop early
                if len(b) <= target * more * 1.03: break
                a, b = fs.simplify(a.astype(np.float32), b.astype(np.int32), target_reduction=1 - target * more / len(b), agg=agg); a, b = clean(a.astype(float), b.astype(np.int64)); a = snap(f, a, 1, h * 2)
            if not whole or solid(a, b): break
        v, t = a, b; v = snap(f, v, 2, h * 2)
    return v, t
def solid(v, t):
    try: return 'No' in str(manifold3d.Manifold(manifold3d.Mesh(vert_properties=v.astype(np.float32), tri_verts=t.astype(np.uint32))).status())
    except Exception: return False
def loops_any(t): e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).astype(np.int64); M = t.max() + 1; return len(np.setdiff1d(e[:, 0] * M + e[:, 1], e[:, 1] * M + e[:, 0])) > 0
def snap(f, v, n, cap):
    for _ in range(n):
        g = grad(f, v); s = f(v) / np.maximum((g * g).sum(1), 0.05); v = v - np.clip(s, -cap, cap)[:, None] * g
    return v
def clean(v, t):
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; u, i = np.unique(t, return_inverse=True); return v[u], i.reshape(-1, 3)
def vol(v, t): a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; return float((a * np.cross(b, c)).sum() / 6)
def area(v, t): a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)
def labels(n, t):
    e = np.vstack([t[:, :2], t[:, 1:]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)[1]
def parts(v, t, keep):
    l = labels(len(v), t)[t[:, 0]]; out = [k for k in np.unique(l) if vol(v, t[l == k]) >= keep]
    return clean(v, t[np.isin(l, out)])
def clip(v, t, axis, at, side, near=0.03):
    """Keep side*(x[axis]-at) <= 0. The new edge lies exactly in the plane."""
    v = v.copy(); d = side * (v[:, axis] - at); m = np.abs(d) < near; v[m, axis] = at; d[m] = 0
    new, V = {}, [*v]
    def cut(a, b):
        key = (min(a, b), max(a, b))
        if key not in new: s = d[a] / (d[a] - d[b]); p = v[a] + s * (v[b] - v[a]); p[axis] = at; new[key] = len(V); V.append(p)
        return new[key]
    inside = (d[t] <= 0).all(1); T = [tuple(x) for x in t[inside]]
    for tri in t[~inside]:
        if (d[tri] >= 0).all(): continue
        poly = []
        for i in range(3):
            a, b = tri[i], tri[(i + 1) % 3]
            if d[a] <= 0: poly.append(a)
            if d[a] * d[b] < 0: poly.append(cut(a, b))
        for i in range(1, len(poly) - 1): T.append((poly[0], poly[i], poly[i + 1]))
    return clean(np.array(V), np.array(T, np.int64))
def loops(t):
    """Open edges as loops, in the direction the triangles use them."""
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); s = set(map(tuple, e)); nxt = {a: b for a, b in s if (b, a) not in s}; out = []
    while nxt:
        a, b = nxt.popitem(); L = [a]
        while b != a: L.append(b); b = nxt.pop(b)
        out.append(L)
    return out
def wall(v, t, f, thick, planes=()):
    """Closed solid between the surface and the same surface moved in by thick. planes: [(axis, value)] where the piece ends flat."""
    n = unit(grad(f, v)); w = v - n * thick; d = f(w) / np.maximum(np.linalg.norm(grad(f, v), axis=1), 0.35)
    bad = d > -0.6 * thick                                  # too thin there: move in less
    if bad.any(): w[bad] = v[bad] - n[bad] * thick * 0.35
    for a, at in planes: m = np.abs(v[:, a] - at) < 1e-9; w[m, a] = at
    N = len(v); T = [t, t[:, ::-1] + N]
    for L in loops(t):
        L = np.array(L); M = np.roll(L, -1); T += [np.c_[M, L, L + N], np.c_[M, L + N, M + N]]
    return np.vstack([v, w]), np.vstack(T), np.vstack([n, -n]), int(bad.sum())
def tidy(V, h, solid_, hole):
    """Takes loose bits smaller than solid_ and shut holes smaller than hole out of a field, so that both sides of a wall have the same pieces."""
    from scipy.ndimage import label
    l, n = label(V < 0); c = np.bincount(l.ravel()) * h ** 3; c[0] = 1e9; V = np.where(c[l] < solid_, .3, V)
    l, n = label(V >= 0); c = np.bincount(l.ravel()) * h ** 3; c[0] = 1e9; V = np.where(c[l] < hole, -.3, V); return V.astype(np.float32)
def apart(v, t, by=3e-4):
    """Corners of one body that touch in a point or an edge are drawn a hair apart (0.03 nm)."""
    _, i, c = np.unique(np.round(v, 5), axis=0, return_inverse=True, return_counts=True); m = c[i.reshape(-1)] > 1; n = np.zeros(v.shape); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); [np.add.at(n, t[:, k], f) for k in range(3)]; v = v.copy(); v[m] -= unit(n[m]) * by; print('corners drawn apart', int(m.sum())); return v
def shell(f, lo, hi, h, target, thick, planes=(), keep=1.0, share=.8, ends=None):
    """Closed wall whose inner side is its own level of the same field, so that it cannot cross itself. Returns wall (v, t, n) and the inner side (v, t)."""
    V, o = field(f, lo, hi, h); g = lambda P: f(P) + thick; V = tidy(V, h, keep, .012)
    a, s = surface(f, lo, hi, h, target, None, VO=(V, o)); b, u = surface(g, lo, hi, h, int(target * share), None, VO=(tidy(V + thick, h, .006, .012), o))
    for _ in range(3):                                                                           # exact distance to the outer side
        r = np.random.default_rng(0); T = a[s]; w = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); i = r.choice(len(s), 900000, p=w / w.sum()); q = r.random((len(i), 2)); m = q.sum(1) > 1; q[m] = 1 - q[m]
        P = T[i, 0] + q[:, :1] * (T[i, 1] - T[i, 0]) + q[:, 1:] * (T[i, 2] - T[i, 0]); d, _ = cKDTree(np.vstack([a, P])).query(b, workers=8); b = b - unit(grad(f, b)) * np.clip(thick - d, -.02, .02)[:, None] * .8
    for x, at in ends or planes: a, s = clip(a, s, x, at, np.sign(at)); b, u = clip(b, u, x, at, np.sign(at))
    VV, TT, NN, c = [a, b], [s, u[:, ::-1] + len(a)], [unit(grad(f, a)), -unit(grad(f, b))], len(a) + len(b); W = np.vstack([a, b]); O = np.vstack(TT); faces = {}
    for x in loops(O): x = np.array(x); p = W[x]; k = int(np.argmin(np.ptp(p, axis=0))); faces.setdefault((k, round(float(p[0, k]), 4)), []).append(x)
    for (k, at), G in faces.items():
        o = [(k + 1) % 3, (k + 2) % 3]; R = [W[x][:, o][::-1] for x in G]; ar = sum((x[:, 0] * np.roll(x[:, 1], -1) - x[:, 1] * np.roll(x[:, 0], -1)).sum() for x in R); fl = ar < 0
        if fl: R = [x[::-1] for x in R]
        r = np.asarray(manifold3d.triangulate([x.astype(np.float64) for x in R], 1e-9)).reshape(-1, 3).astype(np.int64); r = r[:, ::-1] if fl else r; e = np.zeros(3); e[k] = np.sign(at); p = np.vstack([W[x] if fl else W[x][::-1] for x in G]); VV.append(p); NN.append(np.tile(e, (len(p), 1))); TT.append(r + c); c += len(p)
    return (np.vstack(VV), np.vstack(TT), np.vstack(NN)), (b, u)
def filling(v, t, f, depth, planes=(), back=0.0):
    """Closed solid just inside a wall. back: how far the flat ends lie behind the end of the wall."""
    n = unit(grad(f, v)); w = v - n * depth; T = [t]
    for a, at in planes: m = np.abs(v[:, a] - at) < 1e-9; w[m, a] = at - np.sign(at) * back
    V = [w]; N = [n]; c = len(w); L = [np.array(x) for x in loops(t)]; faces = {}
    for x in L: p = w[x]; a = int(np.argmin(np.ptp(p, axis=0))); faces.setdefault((a, round(float(p[0, a]), 4)), []).append(x)
    for (a, at), G in faces.items():
        o = [(a + 1) % 3, (a + 2) % 3]; s = np.sign(at); ids = np.concatenate(G); q = [w[x][:, o] if s < 0 else w[x][:, o] for x in G]
        # the cap runs against the open edge: seen from outside its rings are reversed for s > 0 meshes
        R = [x[::-1] for x in q]; ar = sum(((r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1)).sum()) for r in R); flip = ar < 0
        if flip: R = [r[::-1] for r in R]
        r = np.asarray(manifold3d.triangulate([x.astype(np.float64) for x in R], 1e-9)).reshape(-1, 3).astype(np.int64)
        back_ = np.concatenate([(x if flip else x[::-1]) for x in G]); m = {int(g): k for k, g in enumerate(ids)}; r = np.array([m[int(g)] for g in back_])[r]
        if flip: r = r[:, ::-1]
        nn = np.zeros(3); nn[a] = s; V.append(w[ids]); N.append(np.tile(nn, (len(ids), 1))); T.append(r + c); c += len(ids)
    return np.vstack(V), np.vstack(T), np.vstack(N)
def weld(v, t): u, i = np.unique(np.round(v, 6), axis=0, return_inverse=True); return u, i.reshape(-1)[t]
def report(name, v, t):
    a, b = weld(v, t); b = b[(b[:, 0] != b[:, 1]) & (b[:, 1] != b[:, 2]) & (b[:, 0] != b[:, 2])]
    e = np.vstack([b[:, [0, 1]], b[:, [1, 2]], b[:, [2, 0]]]).astype(np.int64); k = e[:, 0] * len(a) + e[:, 1]; r = e[:, 1] * len(a) + e[:, 0]
    x, y = np.unique(k, return_counts=True), np.unique(r, return_counts=True); ok = len(x[0]) == len(y[0]) and (x[0] == y[0]).all() and (x[1] == y[1]).all()
    try: man = str(manifold3d.Manifold(manifold3d.Mesh(vert_properties=a.astype(np.float32), tri_verts=b.astype(np.uint32))).status()).split('.')[-1]
    except Exception as x: man = str(x)[:40]
    return dict(name=name, triangles=len(t), closed=bool(ok), manifold=man, open_edges=int(abs(len(np.setxor1d(k, r))) // 2), volume=round(vol(v, t), 3), area=round(area(v, t), 2))
