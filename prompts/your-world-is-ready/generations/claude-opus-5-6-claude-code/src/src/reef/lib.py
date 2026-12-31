"""Tools for the builders of the reef (plain python: ./W -p): noise, distance fields, marching cubes in blocks. Needs cache/reef/pylib."""
import os
import sys

sys.path.insert(0, "/root/worlds/cache/reef/pylib")
import numba as nb
import numpy as np

CACHE = os.environ.get("REEF_CACHE", "/root/worlds/cache/reef")
nb.set_num_threads(max(1, min(int(os.environ.get("OMP_NUM_THREADS", "4")), nb.get_num_threads())))
J = dict(fastmath=True, cache=True)


@nb.njit(inline="always", **J)
def _h(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 974634777) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 0xFFFFFFFF


@nb.njit(inline="always", **J)
def _g(h, x, y, z):
    h &= 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if h == 12 or h == 14 else z)
    return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)


@nb.njit(**J)
def noise1(x, y, z, s):
    """gradient noise, about -1..1"""
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    x -= i; y -= j; z -= k
    u, v, w = x*x*x*(x*(x*6-15)+10), y*y*y*(y*(y*6-15)+10), z*z*z*(z*(z*6-15)+10)
    r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                q = (u if a else 1-u) * (v if b else 1-v) * (w if c else 1-w)
                r += q * _g(_h(i+a, j+b, k+c, s), x-a, y-b, z-c)
    return r


@nb.njit(**J)
def fbm1(x, y, z, s, octv, gain):
    a, r, f = 1.0, 0.0, 1.0
    for o in range(octv):
        r += a * noise1(x*f, y*f, z*f, s + o*17)
        a *= gain
        f *= 2.03
    return r


@nb.njit(**J)
def cell1(x, y, z, s):
    """distances to the nearest two random points, and the random number of the nearest"""
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    d1, d2, idn = 9.0, 9.0, 0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                h = _h(i+a, j+b, k+c, s)
                px = i+a + (h & 1023) / 1023.0
                py = j+b + ((h >> 10) & 1023) / 1023.0
                pz = k+c + ((h >> 20) & 1023) / 1023.0
                d = np.sqrt((px-x)**2 + (py-y)**2 + (pz-z)**2)
                if d < d1:
                    d2 = d1; d1 = d; idn = h
                elif d < d2:
                    d2 = d
    return d1, d2, ((idn * 2654435761) & 0xFFFFFFFF) / 4294967295.0


@nb.njit(parallel=True, **J)
def _fbm(P, s, o, g, out):
    for i in nb.prange(len(P)):
        out[i] = fbm1(P[i, 0], P[i, 1], P[i, 2], s, o, g)


@nb.njit(parallel=True, **J)
def _cell(P, s, out):
    for i in nb.prange(len(P)):
        out[i, 0], out[i, 1], out[i, 2] = cell1(P[i, 0], P[i, 1], P[i, 2], s)


def fbm(P, scale=1.0, seed=0, octaves=4, gain=.5):
    """scale = lumps per metre (or a tuple)"""
    P = np.asarray(P, float) * scale
    sh = P.shape[:-1]
    out = np.empty(P.reshape(-1, 3).shape[0])
    _fbm(np.ascontiguousarray(P.reshape(-1, 3)), seed, octaves, gain, out)
    return out.reshape(sh)


def cell(P, scale=1.0, seed=0):
    P = np.asarray(P, float) * scale
    sh = P.shape[:-1]
    out = np.empty((P.reshape(-1, 3).shape[0], 3))
    _cell(np.ascontiguousarray(P.reshape(-1, 3)), seed, out)
    return out.reshape(sh + (3,))


@nb.njit(inline="always", **J)
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h*h*k*.25


@nb.njit(inline="always", **J)
def smax(a, b, k):
    return -smin(-a, -b, k)


@nb.njit(inline="always", **J)
def sst(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t*t*(3-2*t)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mesh_sdf(f, lo, hi, h, block=48, margin=None, args=()):
    """marching cubes over a box, only in blocks that the surface crosses.
    f(P [n,3], out [n], *args) numba function, distance (negative inside), Lipschitz about 1.
    returns verts, faces (triangles, outward)"""
    from skimage.measure import marching_cubes
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    nb_ = np.ceil(n / block).astype(int)
    B = np.stack(np.meshgrid(*[np.arange(k) for k in nb_], indexing="ij"), -1).reshape(-1, 3)
    c = lo + (B + .5) * block * h
    d = np.empty(len(c))
    f(c, d, *args)
    r = block * h * .5 * 3 ** .5
    keep = B[np.abs(d) < (margin or 1.35 * r + 2 * h)]
    VV, FF, base = [], [], 0
    g = np.arange(block + 1)
    G = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    for b in keep:
        o = b * block
        P = lo + (o + G) * h
        out = np.empty(len(P))
        f(P, out, *args)
        v = out.reshape(block + 1, block + 1, block + 1).astype(np.float32)
        if v.min() >= 0 or v.max() <= 0:
            continue
        v[v == 0] = 1e-9
        a, t, _, _ = marching_cubes(v, 0.0, allow_degenerate=False)
        VV.append(a + o)
        FF.append(t + base)
        base += len(a)
    V, F = np.concatenate(VV), np.concatenate(FF)
    key = np.round(V * 512).astype(np.int64)
    key = key[:, 0] * (1 << 42) + key[:, 1] * (1 << 21) + key[:, 2]
    _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    V, F = V[first], inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    V = lo + V * h
    # outward
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0:
        F = F[:, ::-1]
    return V, F.astype(np.int32)


def parts(V, F, smallest=.02):
    """throws away crumbs (pieces with less than a part of the vertices)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(V)
    m = coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n))
    _, lab = connected_components(m, directed=False)
    cnt = np.bincount(lab)
    ok = cnt[lab] >= smallest * n
    new = np.cumsum(ok) - 1
    return V[ok], new[F[ok[F].all(1)]].astype(np.int32)


def normals(V, F):
    N = np.zeros_like(V)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    if F.shape[1] == 4:
        n = np.cross(c - a, V[F[:, 3]] - b)
    for i in range(F.shape[1]):
        for k in range(3):
            N[:, k] += np.bincount(F[:, i], n[:, k], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)


def smooth(V, F, n=1, lam=.5):
    from scipy.sparse import coo_matrix, diags
    m = len(V)
    i = np.concatenate([F[:, k] for k in range(F.shape[1])])
    j = np.concatenate([F[:, (k + 1) % F.shape[1]] for k in range(F.shape[1])])
    A = coo_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), (m, m)).tocsr()
    A.data[:] = 1
    D = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1))
    M = D @ A
    for _ in range(n):
        V = V + lam * (M @ V - V)
    return V


def grid_faces(nu, nv, wrap_v=False, wrap_u=False, base=0):
    i = np.arange(nu if wrap_u else nu - 1)
    j = np.arange(nv if wrap_v else nv - 1)
    I, K = np.meshgrid(i, j, indexing="ij")
    a = I * nv + K
    b = I * nv + (K + 1) % nv
    c = ((I + 1) % nu) * nv + (K + 1) % nv
    d = ((I + 1) % nu) * nv + K
    return (np.stack([a, d, c, b], -1).reshape(-1, 4) + base).astype(np.int32)


def frames(P, up):
    """parallel frames along a line: T, A (sideways), B; B starts as near as possible to up"""
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    B = np.empty_like(P)
    b = np.asarray(up, float)
    for i in range(len(P)):
        b = b - T[i] * (b @ T[i])
        b = b / max(np.linalg.norm(b), 1e-9)
        B[i] = b
    return T, np.cross(B, T), B


def tube(P, R, nv=12, up=(0, 0, 1), cap=True):
    """round tube along the points P with radii R: verts, quads (caps closed by a point ring)"""
    P = np.asarray(P, float)
    R = np.broadcast_to(np.asarray(R, float), (len(P),))
    T, A, B = frames(P, up)
    a = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    V = P[:, None] + R[:, None, None] * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])
    V = V.reshape(-1, 3)
    F = grid_faces(len(P), nv, wrap_v=True)[:, ::-1]
    if cap:
        m = len(V)
        V = np.concatenate([V, P[:1], P[-1:]])
        k = np.arange(nv)
        e = (len(P) - 1) * nv
        F = np.concatenate([F, np.stack([np.full(nv, m), (k + 1) % nv, k, k], 1), np.stack([np.full(nv, m + 1), e + k, e + (k + 1) % nv, e + (k + 1) % nv], 1)]).astype(np.int32)
    return V, F


def join(items):
    """[(V, F, value)] -> V, F(4 columns, triangles repeat the last), value per vertex"""
    VV, FF, A, b = [], [], [], 0
    for it in items:
        V, F = it[0], it[1]
        if F.shape[1] == 3:
            F = np.concatenate([F, F[:, 2:]], 1)
        VV.append(V); FF.append(F + b); b += len(V)
        if len(it) > 2:
            a = np.asarray(it[2], float)
            A.append(np.broadcast_to(a, (len(V),) + a.shape) if a.ndim < 2 or len(a) != len(V) else a)
    return np.concatenate(VV), np.concatenate(FF).astype(np.int32), (np.concatenate(A) if A else None)


def save(name, **k):
    os.makedirs(CACHE, exist_ok=True)
    k = {a: (v.astype(np.float32) if isinstance(v, np.ndarray) and v.dtype == np.float64 else v) for a, v in k.items()}
    np.savez(f"{CACHE}/{name}.npz", **k)
    print("saved", name, {a: getattr(v, "shape", v) for a, v in k.items()}, flush=True)
