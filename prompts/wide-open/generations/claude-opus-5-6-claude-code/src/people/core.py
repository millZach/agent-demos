"""Shapes from formulas: rounded parts that melt into each other, turned into a mesh. Runs in py/bin/python (numba), not in Blender.
A part is a row of 24 numbers: A(0-2) B(3-5) U(6-8) V(9-11) radii at A along U,V (12,13), at B (14,15), end caps at A,B (16,17), melt width k (18), group (19), cut (20: 0 add, 1 cut), bone at A (21), bone at B (22), region (23).
Groups (arms, legs, fingers) melt into what came before only near a joint: G row = k, joint x y z, reach."""
import math
import numpy as np
try:
    from numba import njit, prange
except ImportError:                      # inside Blender only the poses are used
    prange = range

    def njit(*a, **k):
        return a[0] if a and callable(a[0]) else (lambda f: f)

NP = 24


def part(A, B, U, V, ra, rb=None, cap=None, k=.02, g=0, cut=0, bone=0, bone2=None, region=0):
    A, B, U, V = (np.asarray(x, float) for x in (A, B, U, V)); ra = (ra, ra) if np.isscalar(ra) else ra; rb = ra if rb is None else (rb, rb) if np.isscalar(rb) else rb
    cap = (min(ra), min(rb)) if cap is None else (cap, cap) if np.isscalar(cap) else cap
    U = U / np.linalg.norm(U); V = V - U * (U @ V); V = V / np.linalg.norm(V)
    return np.array([*A, *B, *U, *V, *ra, *rb, *cap, k, g, cut, bone, bone if bone2 is None else bone2, region], float)


def ball(C, r, k=.02, g=0, cut=0, bone=0, region=0, U=(1, 0, 0), V=(0, 1, 0)):
    """Ellipsoid: r = (along U, along V, along the third)."""
    r = (r, r, r) if np.isscalar(r) else r
    return part(C, C, U, V, (r[0], r[1]), None, r[2], k, g, cut, bone, None, region)


def rod(A, B, ra, rb=None, side=(0, 1, 0), k=.02, g=0, cut=0, bone=0, bone2=None, region=0, cap=None):
    """Tapered limb from A to B. radii (across `side`-ish direction V, and U) given as (u, v): v is along `side`."""
    A, B = np.asarray(A, float), np.asarray(B, float); w = B - A; w = w / np.linalg.norm(w); v = np.asarray(side, float); v = v - w * (v @ w); v /= np.linalg.norm(v); u = np.cross(v, w)
    return part(A, B, u, v, ra, rb, cap, k, g, cut, bone, bone2, region)


@njit(cache=True, fastmath=True)
def one(q, x, y, z):
    ax, ay, az = q[3] - q[0], q[4] - q[1], q[5] - q[2]; L2 = ax * ax + ay * ay + az * az
    px, py, pz = x - q[0], y - q[1], z - q[2]; h = 0.0
    if L2 > 1e-12:
        h = (px * ax + py * ay + pz * az) / L2; h = 0.0 if h < 0 else 1.0 if h > 1 else h
        px -= h * ax; py -= h * ay; pz -= h * az
    a = q[12] + (q[14] - q[12]) * h; b = q[13] + (q[15] - q[13]) * h; c = q[16] + (q[17] - q[16]) * h
    u = px * q[6] + py * q[7] + pz * q[8]; v = px * q[9] + py * q[10] + pz * q[11]
    w = px * (q[7] * q[11] - q[8] * q[10]) + py * (q[8] * q[9] - q[6] * q[11]) + pz * (q[6] * q[10] - q[7] * q[9])
    u /= a; v /= b; w /= c; k0 = math.sqrt(u * u + v * v + w * w)
    if k0 < 1e-5:
        return -min(a, min(b, c))
    u /= a; v /= b; w /= c
    return k0 * (k0 - 1) / math.sqrt(u * u + v * v + w * w)


@njit(cache=True, fastmath=True)
def smin(a, b, k):
    h = k - abs(a - b)
    return min(a, b) if h <= 0 else min(a, b) - h * h / (4 * k)


@njit(cache=True, fastmath=True)
def field1(P, G, idx, n, x, y, z):
    """Distance to everything in P[idx[:n]] (sorted by group)."""
    tot = 1e3; cur = -1; d = 1e3; ch = 0; pend = 1e3; op = 0; pk = .01
    for m in range(n + 1):
        g = -2 if m == n else int(P[idx[m], 19]); c = 0 if m == n else int(P[idx[m], 20]) // 2
        if ch and (c != ch or g != cur):
            if op:
                h = pk - abs(d + pend); d = max(d, -pend) if h <= 0 else max(d, -pend) + h * h / (4 * pk)
            else:
                d = min(d, pend) if d > 900 else smin(d, pend, pk)
            ch = 0; pend = 1e3
        if g != cur:
            if cur >= 0:
                r = G[cur]; k = r[0]
                if r[4] > 0:
                    f = 1 - math.sqrt((x - r[1]) ** 2 + (y - r[2]) ** 2 + (z - r[3]) ** 2) / r[4]; k = k * f if f > 0 else 0.0
                tot = min(tot, d) if k < 1e-6 or tot > 900 else smin(tot, d, k)
            if m == n:
                break
            cur = g; d = 1e3
        q = P[idx[m]]; e = one(q, x, y, z)
        if c:
            ch = c; op = int(q[20]) % 2; pk = q[18]; pend = min(pend, e)
        elif q[20] > 0:
            h = q[18] - abs(d + e); d = max(d, -e) if h <= 0 else max(d, -e) + h * h / (4 * q[18])
        else:
            d = min(d, e) if d > 900 else smin(d, e, q[18])
    return tot


@njit(cache=True, parallel=True, fastmath=True)
def field(P, G, X):
    n = len(P); out = np.empty(len(X)); idx = np.arange(n)
    for i in prange(len(X)):
        out[i] = field1(P, G, idx, n, X[i, 0], X[i, 1], X[i, 2])
    return out


def groups(X, size):
    """Points sorted into boxes: order, start of every box, middle of every box."""
    c = np.floor(X / size).astype(np.int64); key = (c[:, 0] + 4096) * 8192 * 8192 + (c[:, 1] + 4096) * 8192 + c[:, 2] + 4096; o = np.argsort(key, kind="stable"); k = key[o]; s = np.flatnonzero(np.concatenate([[True], k[1:] != k[:-1]])); return o, np.append(s, len(X)), (c[o[s]] + .5) * size


def grad(P, G, X, e, size=None):
    size = size or max(e * 24, .012); o, s, m = groups(X, size); return _grad(P, G, X, e, o, s, m, size * .87)


@njit(cache=True, parallel=True, fastmath=True)
def _grad(P, G, X, e, order, start, mid, rad):
    N = len(P); out = np.empty((len(X), 4))
    for bx in prange(len(start) - 1):
      ds = np.empty(N); mm = 1e9
      for q in range(N):
        ds[q] = one(P[q], mid[bx, 0], mid[bx, 1], mid[bx, 2])
        if P[q, 20] % 2 == 0 and ds[q] < mm:
            mm = ds[q]
      idx = np.empty(N, np.int64); n = 0
      for q in range(N):
        if ds[q] < mm + 3.4 * rad + .05:
            idx[n] = q; n += 1
      for ii in range(start[bx], start[bx + 1]):
        i = order[ii]; x, y, z = X[i]; a = field1(P, G, idx, n, x + e, y - e, z - e); b = field1(P, G, idx, n, x - e, y - e, z + e); c = field1(P, G, idx, n, x - e, y + e, z - e); d = field1(P, G, idx, n, x + e, y + e, z + e)
        gx, gy, gz = a - b - c + d, -a - b + c + d, -a + b - c + d; L = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-12
        out[i, 0] = gx / L; out[i, 1] = gy / L; out[i, 2] = gz / L; out[i, 3] = (a + b + c + d) / 4 / max(.3, L / (4 * e))
    return out


@njit(cache=True, parallel=True, fastmath=True)
def grid(P, G, lo, h, nx, ny, nz):
    B = 8; D = np.empty((nx, ny, nz), np.float32); bx, by, bz = (nx + B - 1) // B, (ny + B - 1) // B, (nz + B - 1) // B; N = len(P); rad = h * B * .87 * 1.7
    for bi in prange(bx * by * bz):
        i0, j0, k0 = (bi // (by * bz)) * B, (bi // bz % by) * B, (bi % bz) * B; cx, cy, cz = lo[0] + (i0 + B / 2) * h, lo[1] + (j0 + B / 2) * h, lo[2] + (k0 + B / 2) * h
        e = np.empty(N); m = 1e9
        for q in range(N):
            e[q] = one(P[q], cx, cy, cz)
            if P[q, 20] % 2 == 0 and e[q] < m:
                m = e[q]
        idx = np.empty(N, np.int64); n = 0
        for q in range(N):
            if e[q] < m + 2 * rad + .05:
                idx[n] = q; n += 1
        d = field1(P, G, idx, n, cx, cy, cz); far = abs(d) > rad * 1.6 + .02
        for i in range(i0, min(nx, i0 + B)):
            for j in range(j0, min(ny, j0 + B)):
                for k in range(k0, min(nz, k0 + B)):
                    D[i, j, k] = d if far else field1(P, G, idx, n, lo[0] + i * h, lo[1] + j * h, lo[2] + k * h)
    return D


@njit(cache=True)
def nets(D):
    """Surface nets: one point per crossed cell, one quad per crossed edge. Even, grid-like meshes."""
    nx, ny, nz = D.shape; I = np.full((nx, ny, nz), -1, np.int32); V = []; F = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                s = 0
                for a in range(8):
                    s += D[i + (a & 1), j + (a >> 1 & 1), k + (a >> 2)] < 0
                if s == 0 or s == 8:
                    continue
                px = py = pz = 0.0; n = 0
                for a in range(8):
                    for ax in range(3):
                        if a >> ax & 1:
                            continue
                        b = a | 1 << ax; da = D[i + (a & 1), j + (a >> 1 & 1), k + (a >> 2)]; db = D[i + (b & 1), j + (b >> 1 & 1), k + (b >> 2)]
                        if (da < 0) != (db < 0):
                            t = da / (da - db); px += (a & 1) + (t if ax == 0 else 0); py += (a >> 1 & 1) + (t if ax == 1 else 0); pz += (a >> 2) + (t if ax == 2 else 0); n += 1
                I[i, j, k] = len(V); V.append((i + px / n, j + py / n, k + pz / n))
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                s = D[i, j, k] < 0
                if s != (D[i + 1, j, k] < 0):
                    q = (I[i, j - 1, k - 1], I[i, j, k - 1], I[i, j, k], I[i, j - 1, k]); F.append(q if s else (q[3], q[2], q[1], q[0]))
                if s != (D[i, j + 1, k] < 0):
                    q = (I[i - 1, j, k - 1], I[i - 1, j, k], I[i, j, k], I[i, j, k - 1]); F.append(q if s else (q[3], q[2], q[1], q[0]))
                if s != (D[i, j, k + 1] < 0):
                    q = (I[i - 1, j - 1, k], I[i, j - 1, k], I[i, j, k], I[i - 1, j, k]); F.append(q if s else (q[3], q[2], q[1], q[0]))
    return V, F


def edges(F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = e[e[:, 0] != e[:, 1]]; e.sort(1)
    return np.unique(e, axis=0)


def near(F, n):
    """Neighbour table (start, list) of a mesh."""
    e = edges(F); e = np.concatenate([e, e[:, ::-1]]); e = e[np.argsort(e[:, 0], kind="stable")]; s = np.zeros(n + 1, np.int64); np.add.at(s, e[:, 0] + 1, 1); return np.cumsum(s), e[:, 1].astype(np.int64)


@njit(cache=True, parallel=True)
def average(X, s, l):
    out = X.copy()
    for i in prange(len(X)):
        n = s[i + 1] - s[i]
        if n:
            for c in range(X.shape[1]):
                a = 0.0
                for m in range(s[i], s[i + 1]):
                    a += X[l[m], c]
                out[i, c] = a / n
    return out


def normals(V, F):
    a, b, c, d = (V[F[:, i]] for i in range(4)); n = np.cross(c - a, d - b); N = np.zeros_like(V)
    for i in range(4):
        np.add.at(N, F[:, i], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def mesh(P, G, lo, hi, h, relax=3, sharp=None):
    """Mesh of the parts inside the box lo..hi with cells of h metres. Open where the box cuts it."""
    P = P[np.argsort(P[:, 19], kind="stable")]; lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.maximum(4, np.ceil((hi - lo) / h).astype(int) + 1)
    D = grid(P, G, lo, h, int(n[0]), int(n[1]), int(n[2])); V, F = nets(D)
    V = lo + np.array(V, float).reshape(-1, 3) * h; F = np.array(F, np.int64).reshape(-1, 4); F = F[(F >= 0).all(1)]
    s, l = near(F, len(V)); rim = border(F, len(V))
    for i in range(relax + 1):
        if i:
            m = average(V, s, l) - V; N = normals(V, F); m -= N * (m * N).sum(1)[:, None]; m[rim] = 0; V = V + .6 * m
        g = grad(P, G, V, h * .4); step = np.clip(g[:, 3], -h, h); V = V - g[:, :3] * step[:, None]
    return V, F


def border(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e.sort(1); u, c = np.unique(e, axis=0, return_counts=True); r = np.zeros(n, bool); r[u[c == 1].ravel()] = True; return r


def bounds(P, pad=.03, pick=None):
    Q = P[P[:, 20] % 2 == 0]; Q = Q if pick is None else Q[pick(Q)]; r = Q[:, 12:18].max(1)[:, None]
    return np.minimum(Q[:, :3] - r, Q[:, 3:6] - r).min(0) - pad, np.maximum(Q[:, :3] + r, Q[:, 3:6] + r).max(0) + pad


def keep(V, F, mask, *more):
    """Only faces whose points are all in mask; drops unused points."""
    F = F[mask[F].all(1)]; u = np.zeros(len(V), bool); u[F.ravel()] = True; m = np.cumsum(u) - 1
    return (V[u], m[F]) + tuple(x[u] for x in more) + (u,)


@njit(cache=True, parallel=True, fastmath=True)
def bonedist(P, X, nb):
    """Distance from every point to the parts of every bone."""
    out = np.full((len(X), nb), 9.0)
    for i in prange(len(X)):
        for q in range(len(P)):
            if P[q, 20] % 2 == 0:
                b = int(P[q, 21]); d = one(P[q], X[i, 0], X[i, 1], X[i, 2])
                if d < out[i, b]:
                    out[i, b] = d
    return out


def rot(axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def noise(p, seed=0):
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); u = p - i; u = u * u * u * (u * (u * 6 - 15) + 10); out = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); out += w * ((h & 0xFFFFFF) / 0x7FFFFF - 1)
    return out


def noise3(p, seed=0):
    return np.stack([noise(p, seed * 3 + 11), noise(p + 7.3, seed * 3 + 12), noise(p - 3.1, seed * 3 + 13)], 1)


def chain(parts, no):
    """Marks neighbouring parts as one shape: no swelling where they meet."""
    for q in parts:
        q[20] = q[20] % 2 + 2 * no
    return parts
