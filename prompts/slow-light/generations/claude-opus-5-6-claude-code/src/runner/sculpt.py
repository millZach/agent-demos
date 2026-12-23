"""(Copied from giant/sculpt.py, then changed for the runner.) Slow Light sculpting tools: build an animal out of bones, muscles, pads and folds, get a clean quad mesh back. System Python (numpy + numba), no Blender.

    s = Sculpt()
    s.tube([(0,0,0),(0,1,0)], ra=.3, rb=.2, side=(1,0,0), k=.1)     a swept ellipse: ra along `side`, rb across it. ra/rb/k may be lists
    s.muscle([a, mid, b], r=.2, end=.08, flat=1.6)                  a spindle that swells in the middle
    s.ball(c, (rx,ry,rz), R, k=.1)                                  an ellipsoid
    with s.group(k=.08): ...                                        parts that blend crisply with each other, then softly with the rest
    op="cut" takes away; s.ridge(points, width, height) raises (or with a negative height, creases) the finished surface along a line
    s.project(points)                                               moves points onto the surface made so far, so lines can be drawn on the skin
    V, F = s.mesh(voxel=.03)                                        quads

Distances are first order (exact at the surface), metres everywhere."""
import ctypes, math, os, time
from contextlib import contextmanager
import numpy as np, numba as nb
try:                                                      # stay out of the way of the person using this laptop
    _k = ctypes.windll.kernel32; _k.GetCurrentProcess.restype = ctypes.c_void_p; _k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint]; _k.SetPriorityClass(_k.GetCurrentProcess(), 0x4000)
except Exception: pass
nb.set_num_threads(nb.config.NUMBA_NUM_THREADS)
ADD, CUT, RIDGE, CREASE, PUSH, POP = 0, 1, 2, 3, 4, 5
SAFE = .5                                                 # distances to flattened shapes can come out short, so nothing is skipped until it is well out of reach
NS = 30                                                   # numbers kept per segment

# ---------------------------------------------------------------- small geometry helpers
def V3(*a): return np.array(a, float)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def spline(P, n=16, closed=False):
    """Centripetal Catmull-Rom through the rows of P (any number of columns; the first three set the spacing), n rows back, evenly spaced."""
    P = np.asarray(P, float)
    if len(P) == 2 and not closed: t = np.linspace(0, 1, n)[:, None]; return P[0] + (P[1] - P[0]) * t
    Q = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []; m = max(8, 4 * n // max(len(P) - 1, 1))
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1:i + 3]; d = [max(np.linalg.norm((b - a)[:3]), 1e-9) ** .5 for a, b in ((p0, p1), (p1, p2), (p2, p3))]
        t0, t1 = 0, d[0]; t2 = t1 + d[1]; t3 = t2 + d[2]; t = np.linspace(t1, t2, m, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2; A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    out = np.vstack(out + [Q[-2 if not closed else -2][None] if not closed else P[:1]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))]; s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, out[:, c]) for c in range(out.shape[1])], 1)
def frames(P, side):
    """Unit side vectors along a polyline, square to it. `side` is one vector or one per point."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0) if len(P) > 1 else V3(0, 0, 1)[None]; T = unit(T); S = np.broadcast_to(np.asarray(side, float), P.shape)
    S = S - (S * T).sum(1, keepdims=True) * T; return unit(S), T
def rot(axis, deg):
    a = unit(axis); c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K

# ---------------------------------------------------------------- the distance kernel
@nb.njit(fastmath=True, inline="always")
def _seg(S, s, x, y, z):
    """Where a point sits in the cross-section of one segment. The section plane turns smoothly from one end to the other, so neighbouring segments meet without rings."""
    px, py, pz = x - S[s, 0], y - S[s, 1], z - S[s, 2]
    t = (px * S[s, 3] + py * S[s, 4] + pz * S[s, 5]) * S[s, 6]
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    for _ in range(5):
        tx, ty, tz = S[s, 13] + t * S[s, 26], S[s, 14] + t * S[s, 27], S[s, 15] + t * S[s, 28]
        den = S[s, 3] * tx + S[s, 4] * ty + S[s, 5] * tz
        if den < 1e-9: break
        t += ((px - t * S[s, 3]) * tx + (py - t * S[s, 4]) * ty + (pz - t * S[s, 5]) * tz) / den
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    tx, ty, tz = S[s, 13] + t * S[s, 26], S[s, 14] + t * S[s, 27], S[s, 15] + t * S[s, 28]
    n = 1.0 / math.sqrt(tx * tx + ty * ty + tz * tz + 1e-20); tx *= n; ty *= n; tz *= n
    dx, dy, dz = px - t * S[s, 3], py - t * S[s, 4], pz - t * S[s, 5]
    ax, ay, az = S[s, 7] + t * S[s, 10], S[s, 8] + t * S[s, 11], S[s, 9] + t * S[s, 12]; q = ax * tx + ay * ty + az * tz; ax -= q * tx; ay -= q * ty; az -= q * tz
    n = 1.0 / math.sqrt(ax * ax + ay * ay + az * az + 1e-20); ax *= n; ay *= n; az *= n
    bx, by, bz = ty * az - tz * ay, tz * ax - tx * az, tx * ay - ty * ax
    u, v, w = dx * ax + dy * ay + dz * az, dx * bx + dy * by + dz * bz, dx * tx + dy * ty + dz * tz
    return t, u, v, w, S[s, 16] + t * S[s, 17], S[s, 18] + t * S[s, 19]
@nb.njit(fastmath=True, inline="always")
def _ell(u, v, w, ra, rb, rc, p):
    U, W_, V = u / ra, w / rc, v / rb
    if p == 2.0:
        k1 = math.sqrt(U * U + V * V + W_ * W_); k2 = math.sqrt((U / ra) ** 2 + (V / rb) ** 2 + (W_ / rc) ** 2)
        if k1 < 0.02 or k2 < 1e-9: return -min(ra, rb)
        return k1 * (k1 - 1.0) / k2
    U, V, W_ = abs(U) + 1e-9, abs(V) + 1e-9, abs(W_) + 1e-9; q = (U ** p + V ** p + W_ ** p) ** (1 / p)
    if q < 0.02: return -min(ra, rb)
    g = q ** (1 - p) * math.sqrt((U ** (p - 1) / ra) ** 2 + (V ** (p - 1) / rb) ** 2 + (W_ ** (p - 1) / rc) ** 2); return (q - 1) / max(g, 1e-9)
@nb.njit(fastmath=True, inline="always")
def _dist(S, s, x, y, z):
    """Distance to one segment. Past an inner joint the next segment takes over, so this one only fades out; past a free end it is rounded."""
    t, u, v, w, ra, rb = _seg(S, s, x, y, z); rc = S[s, 20] if w < 0 else S[s, 29]
    if rc > 0: return _ell(u, v, w, ra, rb, rc, S[s, 21])
    q = _ell(u, v, 0.0, ra, rb, 1.0, S[s, 21]); w = abs(w) - .0015
    if w <= 0: return q
    return math.sqrt(q * q + w * w) if q > 0 else max(q, w)
@nb.njit(fastmath=True, inline="always")
def _box2(B, i, x, y, z):
    ex, ey, ez = max(B[i, 0] - x, 0.0, x - B[i, 3]), max(B[i, 1] - y, 0.0, y - B[i, 4]), max(B[i, 2] - z, 0.0, z - B[i, 5]); return ex * ex + ey * ey + ez * ez
@nb.njit(fastmath=True, cache=True)
def _eval(I, K, B, S, x, y, z):
    """I: op, first seg, end seg, jump. K: blend, seam depth, seam width, reserved."""
    d = 1e6; stack0 = stack1 = stack2 = 1e6; level = 0; i = 0; n = len(I)
    while i < n:
        op = I[i, 0]; k = K[i, 0]
        if op == PUSH:
            lim = d + k
            if lim <= 0 or _box2(B, i, x, y, z) * SAFE > lim * lim: i = I[i, 3]; continue
            if level == 0: stack0 = d
            elif level == 1: stack1 = d
            else: stack2 = d
            level += 1; d = 1e6; i += 1; continue
        if op == POP:
            level -= 1; o = stack0 if level == 0 else (stack1 if level == 1 else stack2)
            h = max(k - abs(o - d), 0.0); m = min(o, d) - h * h / (4 * k + 1e-9)
            if K[i, 1] != 0 and abs(o) < 1e5 and abs(d) < 1e5: g = (o - d) / K[i, 2]; m += K[i, 1] * math.exp(-g * g)
            d = m; i += 1; continue
        if op == ADD:
            lim = d + k
            if lim <= 0 or _box2(B, i, x, y, z) * SAFE > lim * lim: i += 1; continue
            e = 1e6
            for s in range(I[i, 1], I[i, 2]):
                r = math.sqrt((x - S[s, 22]) ** 2 + (y - S[s, 23]) ** 2 + (z - S[s, 24]) ** 2) - S[s, 25]
                if r > 0 and (r * .72 > e or r * .72 > lim): continue
                q = _dist(S, s, x, y, z)
                if q < e: e = q
            if e < 1e5:
                h = max(k - abs(d - e), 0.0); m = min(d, e) - h * h / (4 * k + 1e-9)
                if K[i, 1] != 0 and abs(d) < 1e5: g = (d - e) / K[i, 2]; m += K[i, 1] * math.exp(-g * g)
                d = m
        elif op == CUT:
            lim = k - d; b = _box2(B, i, x, y, z)
            if b > 0 and (lim <= 0 or b * SAFE > lim * lim): i += 1; continue      # never skip inside the cut: the field would jump there
            e = 1e6
            for s in range(I[i, 1], I[i, 2]):
                q = _dist(S, s, x, y, z)
                if q < e: e = q
            h = max(k - abs(d + e), 0.0); d = max(d, -e) + h * h / (4 * k + 1e-9)
        else:                                             # RIDGE and CREASE: ra is the half width, rb the height, both along the line
            if _box2(B, i, x, y, z) > 0 or abs(d) > 1.0: i += 1; continue
            best = 1e6; amp = 0.0
            for s in range(I[i, 1], I[i, 2]):
                t, u, v, w, ra, rb = _seg(S, s, x, y, z); q = math.sqrt(u * u + v * v + w * w) / max(ra, 1e-6)
                if q < best: best = q; amp = rb
            if best < 1: d -= amp * ((1 - best * best) ** 2 if op == RIDGE else (1 - best) ** 1.6)
        i += 1
    return d
@nb.njit(parallel=True, fastmath=True, cache=True)
def _field(I, K, B, S, P):
    out = np.empty(len(P))
    for i in nb.prange(len(P)): out[i] = _eval(I, K, B, S, P[i, 0], P[i, 1], P[i, 2])
    return out
@nb.njit(parallel=True, fastmath=True, cache=True)
def _grad(I, K, B, S, P, e):
    out = np.empty((len(P), 4))
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        a = _eval(I, K, B, S, x + e, y - e, z - e); b = _eval(I, K, B, S, x - e, y - e, z + e); c = _eval(I, K, B, S, x - e, y + e, z - e); d = _eval(I, K, B, S, x + e, y + e, z + e)
        out[i, 0] = (a - b - c + d) / (4 * e); out[i, 1] = (-a - b + c + d) / (4 * e); out[i, 2] = (-a + b - c + d) / (4 * e); out[i, 3] = (a + b + c + d) / 4
    return out
@nb.njit(parallel=True, fastmath=True, cache=True)
def _grid(I, K, B, S, o, h, nx, ny, nz, M):
    """Distance on a grid, worked out only in blocks of M cells the surface can reach."""
    D = np.empty((nx, ny, nz), np.float32); bx, by, bz = (nx + M - 1) // M, (ny + M - 1) // M, (nz + M - 1) // M; R = .5 * M * h * 1.7321
    for q in nb.prange(bx * by):
        i0, j0 = (q // by) * M, (q % by) * M
        for kb in range(bz):
            k0 = kb * M; d = _eval(I, K, B, S, o[0] + (i0 + M / 2) * h, o[1] + (j0 + M / 2) * h, o[2] + (k0 + M / 2) * h); far = abs(d) > R * 1.8 + .06
            for i in range(i0, min(i0 + M, nx)):
                for j in range(j0, min(j0 + M, ny)):
                    for k in range(k0, min(k0 + M, nz)): D[i, j, k] = (1.0 if d > 0 else -1.0) if far else _eval(I, K, B, S, o[0] + i * h, o[1] + j * h, o[2] + k * h)
    return D
@nb.njit(fastmath=True, cache=True)
def _nets(D, o, h):
    nx, ny, nz = D.shape; ID = np.full((nx, ny, nz), -1, np.int32); n = 0; q = 0
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                a = D[i, j, k] < 0
                if a != (D[i + 1, j, k] < 0) or a != (D[i, j + 1, k] < 0) or a != (D[i, j, k + 1] < 0) or a != (D[i + 1, j + 1, k] < 0) or a != (D[i + 1, j, k + 1] < 0) or a != (D[i, j + 1, k + 1] < 0) or a != (D[i + 1, j + 1, k + 1] < 0): ID[i, j, k] = n; n += 1
    V = np.empty((n, 3))
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                v = ID[i, j, k]
                if v < 0: continue
                sx = sy = sz = 0.0; c = 0
                for a in range(12):
                    ax = a // 4; b0, b1 = (a % 4) & 1, (a % 4) >> 1
                    if ax == 0: p = (0, b0, b1); r = (1, b0, b1)
                    elif ax == 1: p = (b0, 0, b1); r = (b0, 1, b1)
                    else: p = (b0, b1, 0); r = (b0, b1, 1)
                    d0, d1 = D[i + p[0], j + p[1], k + p[2]], D[i + r[0], j + r[1], k + r[2]]
                    if (d0 < 0) != (d1 < 0): t = d0 / (d0 - d1); sx += p[0] + t * (r[0] - p[0]); sy += p[1] + t * (r[1] - p[1]); sz += p[2] + t * (r[2] - p[2]); c += 1
                V[v, 0] = o[0] + (i + sx / c) * h; V[v, 1] = o[1] + (j + sy / c) * h; V[v, 2] = o[2] + (k + sz / c) * h
    F = np.empty((n * 3, 4), np.int32)
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = D[i, j, k] < 0
                if a != (D[i + 1, j, k] < 0):
                    f = (ID[i, j - 1, k - 1], ID[i, j, k - 1], ID[i, j, k], ID[i, j - 1, k])
                    if min(f) >= 0:
                        for c in range(4): F[q, c] = f[c] if a else f[3 - c]
                        q += 1
                if a != (D[i, j + 1, k] < 0):
                    f = (ID[i - 1, j, k - 1], ID[i - 1, j, k], ID[i, j, k], ID[i, j, k - 1])
                    if min(f) >= 0:
                        for c in range(4): F[q, c] = f[c] if a else f[3 - c]
                        q += 1
                if a != (D[i, j, k + 1] < 0):
                    f = (ID[i - 1, j - 1, k], ID[i, j - 1, k], ID[i, j, k], ID[i - 1, j, k])
                    if min(f) >= 0:
                        for c in range(4): F[q, c] = f[c] if a else f[3 - c]
                        q += 1
    return V, F[:q]

# ---------------------------------------------------------------- meshes
@nb.njit(fastmath=True, cache=True)
def _average(V, F, amount):
    A = np.zeros_like(V); n = np.zeros(len(V))
    for f in range(len(F)):
        for c in range(4):
            a, b = F[f, c], F[f, (c + 1) % 4]
            for x in range(3): A[a, x] += V[b, x]; A[b, x] += V[a, x]
            n[a] += 1; n[b] += 1
    for i in range(len(V)):
        if n[i] > 0:
            for x in range(3): A[i, x] = V[i, x] + amount[i] * (A[i, x] / n[i] - V[i, x])
        else:
            for x in range(3): A[i, x] = V[i, x]
    return A
def average(V, F, amount=1.0, times=1):
    """Pull every vertex towards its neighbours. amount may be one number per vertex."""
    a = np.broadcast_to(np.asarray(amount, float), (len(V),)).copy()
    for _ in range(times): V = _average(V, F, a)
    return V
def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.zeros_like(V)
    for c in range(4): N += np.stack([np.bincount(F[:, c], n[:, x], len(V)) for x in range(3)], 1)
    return unit(N)
def weld(V, F):
    """Drop loose vertices and tiny loose islands."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]]]); _, lab = connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(len(V), len(V))), directed=False)
    size = np.bincount(lab); keep = size[lab] >= max(64, .002 * len(V)); F = F[keep[F[:, 0]]]; m = np.full(len(V), -1); used = np.unique(F); m[used] = np.arange(len(used)); return V[used], m[F].astype(np.int32)
def subdivide(V, F):
    """Each quad into four (no smoothing: project afterwards). Returns V, F and, for carrying attributes over, the four parents of every vertex."""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e.sort(1); key = e[:, 0].astype(np.int64) * len(V) + e[:, 1]; u, inv = np.unique(key, return_inverse=True); a, b = u // len(V), u % len(V)
    n, m, q = len(V), len(u), len(F); E = n + inv.reshape(4, -1).T; C = n + m + np.arange(q); parents = np.concatenate([np.repeat(np.arange(n)[:, None], 4, 1), np.stack([a, a, b, b], 1), F]).astype(np.int32)
    G = np.concatenate([np.stack([F[:, i], E[:, i], C, E[:, (i - 1) % 4]], 1) for i in range(4)]).astype(np.int32); return V[parents].mean(1), G, parents

# ---------------------------------------------------------------- the sculpt
class Sculpt:
    dense = 2                                             # smooth curves get this many times the points asked for
    def __init__(self): self.I, self.K, self.B, self.S, self.open, self.c = [], [], [], [], [], None
    def _put(self, op, segs, k, seam=0.0, seamw=.05, pad=0.0):
        a = sum(len(s) for s in self.S); segs = np.asarray(segs, float).reshape(-1, NS); self.S.append(segs); lo = (segs[:, 22:25] - segs[:, 25:26]).min(0) - pad if len(segs) else V3(9e9, 9e9, 9e9); hi = (segs[:, 22:25] + segs[:, 25:26]).max(0) + pad if len(segs) else -V3(9e9, 9e9, 9e9)
        self.I.append([op, a, a + len(segs), 0]); self.K.append([k, seam, seamw, 0]); self.B.append(np.r_[lo, hi]); self.c = None
        if op == ADD:
            for g in self.open: self.B[g] = np.r_[np.minimum(self.B[g][:3], lo), np.maximum(self.B[g][3:], hi)]
        return len(self.I) - 1
    def tube(self, P, ra, rb=None, side=(1, 0, 0), k=.1, n=None, cap=1.0, p=2.0, op="add", seam=0.0, seamw=.05, closed=False):
        """Swept ellipse through P. ra along side, rb across. n: resample through a smooth curve. cap: length of the round ends against the smaller radius. seam: depth of the crease left where it meets what is there already."""
        P = np.atleast_2d(np.asarray(P, float)); rb = ra if rb is None else rb; m = len(P); ra, rb = np.broadcast_to(np.asarray(ra, float), (m,)) if np.size(ra) in (1, m) else np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(ra)), ra), np.broadcast_to(np.asarray(rb, float), (m,)) if np.size(rb) in (1, m) else np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(rb)), rb)
        side = np.broadcast_to(np.asarray(side, float), (m, 3))
        if n or closed: Q = spline(np.column_stack([P, ra, rb, side]), (n or 24) * (self.dense if op not in ("ridge", "crease") else 1), closed); P, ra, rb, side = Q[:, :3], Q[:, 3], Q[:, 4], Q[:, 5:8]
        keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]; P, ra, rb, side = P[keep], ra[keep], rb[keep], side[keep]; m = len(P)
        D = np.diff(P, axis=0); L = np.linalg.norm(D, axis=1); E = unit(D); T = unit(np.vstack([E[:1], unit(E[:-1] + E[1:] + 1e-9), E[-1:]]))
        if closed: T[0] = T[-1] = unit(E[0] + E[-1])
        sq = lambda A, T: unit(A - (A * T).sum(1, keepdims=True) * T); A0, A1 = sq(side[:-1], T[:-1]), sq(side[1:], T[1:]); cp = np.broadcast_to(np.asarray(cap, float), (2,)); s = np.zeros((len(D), NS))
        s[:, 0:3], s[:, 3:6], s[:, 6], s[:, 7:10], s[:, 10:13], s[:, 13:16], s[:, 26:29] = P[:-1], D, 1 / np.maximum(L * L, 1e-14), A0, A1 - A0, T[:-1], np.diff(T, axis=0); line = op in ("ridge", "crease")
        s[:, 16], s[:, 17], s[:, 18], s[:, 19] = ra[:-1], np.diff(ra), rb[:-1], np.diff(rb); s[:, 20] = s[:, 29] = -1
        if not closed: s[0, 20] = max(cp[0] * min(ra[0], rb[0]), 1e-3); s[-1, 29] = max(cp[1] * min(ra[-1], rb[-1]), 1e-3)
        s[:, 21] = p; s[:, 22:25] = (P[:-1] + P[1:]) / 2; big = np.maximum(ra[:-1], ra[1:]) if line else np.maximum(np.maximum(ra[:-1], ra[1:]), np.maximum(rb[:-1], rb[1:])); s[:, 25] = L / 2 + np.maximum(big * (1 if p <= 2 else 2 ** (.5 - 1 / p)), np.maximum(s[:, 20], s[:, 29])); ok = slice(None)
        return self._put(dict(add=ADD, cut=CUT, ridge=RIDGE, crease=CREASE)[op], s[ok], k, seam, seamw)
    def muscle(self, P, r, end=None, flat=1.0, side=(1, 0, 0), k=.06, n=14, seam=0.0, seamw=.05, peak=.45, power=1.0, op="add", rest=None):
        """A spindle through P: radius `end` at both ends, r at `peak` along it. flat > 1 widens it along side and thins it across. rest: its length at rest, so it bulges when it shortens."""
        n *= self.dense; Q = spline(np.asarray(P, float), n); t = np.linspace(0, 1, n); e = np.broadcast_to(np.asarray(r * .35 if end is None else end, float), (2,)); g = np.where(t < peak, t / peak, (1 - t) / (1 - peak)); b = np.sin(np.pi / 2 * g) ** (1.4 * power); R = lerp(e[0], e[1], t) * (1 - b) + r * b
        if rest: R = R * np.clip((rest / max(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum(), 1e-6)) ** .5, .8, 1.3)
        f = math.sqrt(flat); sd = np.asarray(side, float)
        if sd.ndim == 2: sd = np.stack([np.interp(t, np.linspace(0, 1, len(sd)), sd[:, c]) for c in range(3)], 1)
        return self.tube(Q, R * f, R / f, sd, k, seam=seam, seamw=seamw, op=op)
    def ball(self, c, r, R=None, k=.1, op="add", p=2.0, seam=0.0, seamw=.05):
        """Ellipsoid with radii r along the columns of R."""
        r = np.broadcast_to(np.asarray(r, float), (3,)); R = np.eye(3) if R is None else np.asarray(R, float); s = np.zeros(NS); s[0:3] = c; s[7:10] = R[:, 0]; s[13:16] = R[:, 2]; s[16], s[18], s[20] = r[0], r[1], r[2]; s[29] = r[2]; s[21] = p; s[22:25] = c; s[25] = r.max() * (1 if p <= 2 else 1.25)
        return self._put(dict(add=ADD, cut=CUT)[op], [s], k, seam, seamw)
    def ridge(self, P, width, height, n=None, snap=True, sharp=False, closed=False):
        """Raise the skin (height > 0) or crease it (height < 0) along a line. snap: first drop the line onto the surface made so far."""
        P = np.asarray(P, float)
        if n or closed: P = spline(P, n or 16, closed)
        m = len(P); fade = np.ones(m)
        if snap:                                          # where neighbours land on different parts of the body the line dies out instead of tearing
            Q = self.project(P); ds = lambda A: np.linalg.norm(np.diff(A, axis=0), axis=1)
            for i in np.nonzero(ds(Q) > 2.2 * ds(P) + .01)[0]: fade = np.minimum(fade, smooth((np.abs(np.arange(m) - i - .5) - 1) / 4))
            P = Q
        w, h = (np.interp(np.linspace(0, 1, m), np.linspace(0, 1, np.size(a)), np.atleast_1d(np.asarray(a, float))) for a in (width, height)); h = h * fade; side = np.zeros((m, 3)); T = unit(np.gradient(P, axis=0)); side = np.cross(T, np.where(np.abs(T[:, 2:3]) < .9, V3(0, 0, 1), V3(1, 0, 0)))
        return self.tube(P, w, h, side, k=0, op="crease" if sharp else "ridge")
    @contextmanager
    def group(self, k=.1, seam=0.0, seamw=.05):
        g = self._put(PUSH, np.zeros((0, NS)), k); self.open.append(g); yield self; self.open.pop(); self.I[g][3] = len(self.I) + 1; self._put(POP, np.zeros((0, NS)), k, seam, seamw)
        for o in self.open: self.B[o] = np.r_[np.minimum(self.B[o][:3], self.B[g][:3]), np.maximum(self.B[o][3:], self.B[g][3:])]
    def compiled(self):
        if self.c is None:
            I, K, B, S = np.array(self.I, np.int64), np.array(self.K, float), np.array(self.B, float), np.vstack(self.S)
            if self.open:                                 # used half way through a group: close it for now
                for g in reversed(self.open): I = np.vstack([I, [POP, 0, 0, 0]]); K = np.vstack([K, K[g]]); B = np.vstack([B, B[g]]); I[g, 3] = len(I)
            self.c = (I, K, B, S)
        return self.c
    def field(self, P): return _field(*self.compiled(), np.asarray(P, float).reshape(-1, 3))
    def grad(self, P, e=.004): return _grad(*self.compiled(), np.asarray(P, float).reshape(-1, 3), e)
    def project(self, P, times=8, e=.004, limit=.5):
        P = np.array(P, float).reshape(-1, 3)
        for _ in range(times): g = self.grad(P, e); P -= np.clip(g[:, 3:4] / np.maximum((g[:, :3] ** 2).sum(1, keepdims=True), .15), -limit, limit) * g[:, :3]
        return P
    def ray(self, O, D, far=6.0):
        """First hit of rays from O along D, marched carefully; nan where they miss."""
        O, D = np.atleast_2d(O).astype(float), unit(np.atleast_2d(D)); t = np.zeros(len(O)); done = np.zeros(len(O), bool)
        for _ in range(160): d = self.field(O + D * t[:, None]); done |= np.abs(d) < 5e-4; t = np.where(done, t, t + np.clip(d * .6, -.1, .25))
        return np.where((done & (t < far))[:, None], O + D * t[:, None], np.nan)
    def mesh(self, voxel=.03, relax=2, project=3, block=6, box=None, say=False):
        """Quads on the surface. box: (centre, half size) to cut out one region for a close look."""
        t0 = time.time(); c = self.compiled(); add = c[0][:, 0] == ADD; lo, hi = c[2][add, :3].min(0) - 3 * voxel, c[2][add, 3:].max(0) + 3 * voxel
        if box is not None: lo, hi = np.maximum(lo, np.asarray(box[0]) - box[1]), np.minimum(hi, np.asarray(box[0]) + box[1])
        n = np.ceil((hi - lo) / voxel).astype(int) + 1; D = _grid(*c, lo, voxel, *n, block); t1 = time.time(); V, F = _nets(D, lo, voxel); del D; V, F = weld(V, F)
        for _ in range(relax): V = average(V, F, .5); V = self.project(V, 1, voxel * .3, voxel)
        V = self.project(V, project, voxel * .25, voxel)
        if say: print(f"mesh {voxel * 100:.1f} cm: {len(V)} points, {len(F)} quads, grid {n[0]}x{n[1]}x{n[2]}, {t1 - t0:.1f} + {time.time() - t1:.1f} s")
        return V, F
    def shade(self, V, N, reach=(.03, .08, .2, .5, 1.1)):
        """How open to the sky every point is, 0 to 1, measured from the solid itself."""
        occ = np.zeros(len(V)); w = 1.0; tot = 0.0
        for h in reach: occ += w * np.clip((h - self.field(V + N * h)) / h, 0, 1); tot += w; w *= .8
        return np.clip(1 - occ / tot, 0, 1)
