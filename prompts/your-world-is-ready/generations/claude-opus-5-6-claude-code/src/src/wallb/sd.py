"""Sculpting with distance fields, plain python: ./W -p -m 3 -t 4 src/wallb/build_x.py  -> cache/wallb/x.npz
Based on src/reef/lib.py (same noise and marching cubes). A body is a table of round cones and ellipsoids that melt into each other (Body), then every creature
adds its own folds, cracks and grain in a small numba function."""
import os
import sys

os.environ.setdefault("NUMBA_CACHE_DIR", "/root/worlds/cache/wallb/numba")
sys.path.insert(0, "/root/worlds/cache/reef/pylib")
import numba as nb
import numpy as np

CACHE = "/root/worlds/cache/wallb"
os.makedirs(CACHE, exist_ok=True)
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
def ridge1(x, y, z, s, octv, gain):
    """sharp ridges, 0..1"""
    a, r, f, n = 1.0, 0.0, 1.0, 0.0
    for o in range(octv):
        r += a * (1 - min(1.0, abs(noise1(x*f, y*f, z*f, s + o*17)) * 2.2))
        n += a
        a *= gain
        f *= 2.07
    return r / n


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
    if k <= 0:
        return min(a, b)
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


# ------------------------------------------------------------ bodies
def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def rot(axis, deg):
    a = np.radians(deg)
    x, y, z = unit(axis)
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, c + y*y*C, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])


def catmull(p, n=12):
    p = np.asarray(p, float)
    q = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2*b + (c - a)*t + (2*a - 5*b + 4*c - d)*t**2 + (3*b - a - 3*c + d)*t**3))
    out.append(q[-2:-1])
    return np.vstack(out)


class Body:
    """table of melted forms. k = how softly a form melts into everything before it, part = number that the skin remembers (attribute)"""
    def __init__(self):
        self.r = []

    def cone(self, a, b, ra, rb, k=.03, part=0, cut=False):
        a, b = np.asarray(a, float), np.asarray(b, float)
        c = (a + b) / 2
        R = np.linalg.norm(b - a) / 2 + max(ra, rb)
        self.r.append(np.r_[0 + 10 * cut, a, b, ra, rb, k, np.zeros(9), np.zeros(3), c, R, part])
        return self

    def ball(self, c, r, k=.03, part=0, R=None, cut=False):
        """r one number or three (along the columns of R)"""
        r = np.broadcast_to(np.asarray(r, float), (3,))
        R = np.eye(3) if R is None else np.asarray(R, float)
        self.r.append(np.r_[1 + 10 * cut, c, c, 0, 0, k, R.T.ravel(), r, c, r.max(), part])
        return self

    def line(self, pts, rad, k=.03, part=0, n=6):
        """soft tube through points with changing radius"""
        p = catmull(np.column_stack([np.asarray(pts, float), np.broadcast_to(rad, (len(pts),))]), n)
        for a, b in zip(p[:-1], p[1:]):
            self.cone(a[:3], b[:3], a[3], b[3], k if len(self.r) else 0, part)
        return self

    def table(self):
        return np.array(self.r)


@nb.njit(**J)
def prim(x, y, z, r):
    t = r[0] % 10
    if t == 0:
        ax, ay, az, bx, by, bz = r[1], r[2], r[3], r[4], r[5], r[6]
        r1, r2 = r[7], r[8]
        bax, bay, baz = bx-ax, by-ay, bz-az
        l2 = bax*bax + bay*bay + baz*baz
        rr = r1 - r2
        a2 = l2 - rr*rr
        px, py, pz = x-ax, y-ay, z-az
        if a2 <= 1e-12 or l2 < 1e-12:
            return min(np.sqrt(px*px+py*py+pz*pz) - r1, np.sqrt((x-bx)**2+(y-by)**2+(z-bz)**2) - r2)
        il2 = 1.0 / l2
        yy = px*bax + py*bay + pz*baz
        zz = yy - l2
        cx, cy, cz = px*l2 - bax*yy, py*l2 - bay*yy, pz*l2 - baz*yy
        x2 = cx*cx + cy*cy + cz*cz
        y2 = yy*yy*l2
        z2 = zz*zz*l2
        k = np.sign(rr)*rr*rr*x2
        if np.sign(zz)*a2*z2 > k:
            return np.sqrt(x2 + z2)*il2 - r2
        if np.sign(yy)*a2*y2 < k:
            return np.sqrt(x2 + y2)*il2 - r1
        return (np.sqrt(x2*a2*il2) + yy*rr)*il2 - r1
    dx, dy, dz = x-r[1], y-r[2], z-r[3]
    u = r[10]*dx + r[11]*dy + r[12]*dz
    v = r[13]*dx + r[14]*dy + r[15]*dz
    w = r[16]*dx + r[17]*dy + r[18]*dz
    k0 = np.sqrt((u/r[19])**2 + (v/r[20])**2 + (w/r[21])**2)
    k1 = np.sqrt((u/r[19]**2)**2 + (v/r[20]**2)**2 + (w/r[21]**2)**2)
    if k1 < 1e-9:
        return -min(r[19], min(r[20], r[21]))
    return k0*(k0-1.0)/k1


@nb.njit(**J)
def body1(x, y, z, A):
    """distance and the part number of the nearest form"""
    d, who, best = 9.0, 0.0, 9.0
    for i in range(len(A)):
        r = A[i]
        far = np.sqrt((x-r[22])**2 + (y-r[23])**2 + (z-r[24])**2) - r[25]
        if r[0] >= 10:
            if far > r[9] + .0 - d:
                continue
            q = prim(x, y, z, r)
            d = smax(d, -q, r[9])
            continue
        if far > d + r[9]:
            continue
        q = prim(x, y, z, r)
        if q < best:
            best, who = q, r[26]
        d = smin(d, q, r[9])
    return d, who


@nb.njit(parallel=True, **J)
def body(P, out, A):
    for i in nb.prange(len(P)):
        out[i] = body1(P[i, 0], P[i, 1], P[i, 2], A)[0]


@nb.njit(parallel=True, **J)
def _which(P, A, out):
    for i in nb.prange(len(P)):
        out[i] = body1(P[i, 0], P[i, 1], P[i, 2], A)[1]


def which(P, A):
    out = np.empty(len(P))
    _which(np.ascontiguousarray(np.asarray(P, float)), A, out)
    return out


@nb.njit(**J)
def along1(x, y, z, L):
    """nearest place on a line of points L (n, 3+): distance, place 0..1, index part"""
    best, s, n = 1e9, 0.0, len(L) - 1
    for i in range(n):
        bx, by, bz = L[i+1, 0]-L[i, 0], L[i+1, 1]-L[i, 1], L[i+1, 2]-L[i, 2]
        px, py, pz = x-L[i, 0], y-L[i, 1], z-L[i, 2]
        t = (px*bx+py*by+pz*bz) / max(bx*bx+by*by+bz*bz, 1e-12)
        t = min(max(t, 0.0), 1.0)
        d = (px-t*bx)**2 + (py-t*by)**2 + (pz-t*bz)**2
        if d < best:
            best, s = d, (i + t) / n
    return np.sqrt(best), s


@nb.njit(parallel=True, **J)
def _along(P, L, out):
    for i in nb.prange(len(P)):
        out[i, 0], out[i, 1] = along1(P[i, 0], P[i, 1], P[i, 2], L)


def along(P, L):
    out = np.empty((len(P), 2))
    _along(np.ascontiguousarray(np.asarray(P, float)), np.ascontiguousarray(np.asarray(L, float)), out)
    return out


# ------------------------------------------------------------ meshes
def mesh_sdf(f, lo, hi, h, block=40, slack=1.0, args=()):
    """marching cubes over a box, only in blocks that the surface crosses. f(P, out, *args): distance, negative inside"""
    from skimage.measure import marching_cubes
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    nb_ = np.ceil(n / block).astype(int)
    B = np.stack(np.meshgrid(*[np.arange(k) for k in nb_], indexing="ij"), -1).reshape(-1, 3)
    c = lo + (B + .5) * block * h
    d = np.empty(len(c))
    f(c, d, *args)
    keep = B[np.abs(d) < slack * (1.35 * block * h * .5 * 3 ** .5 + 2 * h) + .02]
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
        VV.append(a + o); FF.append(t + base); base += len(a)
    V, F = np.concatenate(VV), np.concatenate(FF)
    key = np.round(V * 512).astype(np.int64)
    key = key[:, 0] * (1 << 42) + key[:, 1] * (1 << 21) + key[:, 2]
    _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    V, F = V[first], inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    V = lo + V * h
    ok = ((V <= hi + 1e-6) & (V >= lo - 1e-6)).all(1)                          # whole blocks reach over the edge of the box
    F = F[ok[F].all(1)]
    use = np.unique(F)
    new = np.full(len(V), -1)
    new[use] = np.arange(len(use))
    V, F = V[use], new[F]
    # outward: the field grows along the normal
    N = normals(V, F)
    m = np.linspace(0, len(V) - 1, min(len(V), 2000)).astype(int)
    a, b = np.empty(len(m)), np.empty(len(m))
    f(V[m] + N[m] * h, a, *args); f(V[m] - N[m] * h, b, *args)
    if (a - b).sum() < 0:
        F = F[:, ::-1]
    return V, F.astype(np.int32)


def _adj(n, F):
    from scipy.sparse import coo_matrix
    i = np.concatenate([F[:, k] for k in range(F.shape[1])])
    j = np.concatenate([F[:, (k + 1) % F.shape[1]] for k in range(F.shape[1])])
    A = coo_matrix((np.ones(2 * len(i), np.float32), (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr()
    A.data[:] = 1
    return A


def parts(V, F, smallest=.02):
    from scipy.sparse.csgraph import connected_components
    _, lab = connected_components(_adj(len(V), F), directed=False)
    cnt = np.bincount(lab)
    ok = cnt[lab] >= smallest * len(V)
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
    return unit(N)


def smoother(V, F):
    from scipy.sparse import diags
    A = _adj(len(V), F)
    return diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def smooth(V, F, n=1, lam=.5, M=None):
    M = smoother(V, F) if M is None else M
    for _ in range(n):
        V = V + lam * (M @ V - V)
    return V


def cavity(V, F, n=6, M=None, N=None):
    """-1 in cracks .. +1 on edges, looked at over about n cells"""
    M = smoother(V, F) if M is None else M
    N = normals(V, F) if N is None else N
    S = V.copy()
    for _ in range(n):
        S = M @ S
    c = np.einsum("ij,ij->i", V - S, N)
    for _ in range(2):
        c = M @ c
    return np.clip(c / (2.2 * np.std(c) + 1e-9), -1, 1)


def grid_faces(nu, nv, wrap_v=False, wrap_u=False, base=0):
    i = np.arange(nu if wrap_u else nu - 1)
    j = np.arange(nv if wrap_v else nv - 1)
    I, K = np.meshgrid(i, j, indexing="ij")
    return (np.stack([I*nv + K, ((I+1) % nu)*nv + K, ((I+1) % nu)*nv + (K+1) % nv, I*nv + (K+1) % nv], -1).reshape(-1, 4) + base).astype(np.int32)


@nb.njit(parallel=True, **J)
def _sky(P, N, A, dirs, far, step, out):
    """how much of the given directions is free of the body: soft shadow from above for dust and snow"""
    for i in nb.prange(len(P)):
        s = 0.0
        for q in range(len(dirs)):
            t, free = step * 2, 1.0
            x0, y0, z0 = P[i, 0] + N[i, 0]*step, P[i, 1] + N[i, 1]*step, P[i, 2] + N[i, 2]*step
            while t < far:
                d = body1(x0 + dirs[q, 0]*t, y0 + dirs[q, 1]*t, z0 + dirs[q, 2]*t, A)[0]
                if d < 0:
                    free = 0.0
                    break
                t += max(d, step)
            s += free
        out[i] = s / len(dirs)


def sky(P, N, A, dirs=((0, 0, 1), (.4, 0, 1), (-.4, 0, 1), (0, .4, 1), (0, -.4, 1)), far=1.0, step=.012):
    out = np.empty(len(P))
    _sky(np.ascontiguousarray(P), np.ascontiguousarray(N), A, unit(np.array(dirs, float)), far, step, out)
    return out


def save(name, **k):
    k = {a: (v.astype(np.float32) if isinstance(v, np.ndarray) and v.dtype == np.float64 else v) for a, v in k.items()}
    tmp = f"{CACHE}/.{name}.{os.getpid()}.npz"                               # others may be reading: change the file in one step
    np.savez(tmp, **k)
    os.replace(tmp, f"{CACHE}/{name}.npz")
    print("saved", name, {a: getattr(v, "shape", v) for a, v in k.items()}, flush=True)


def load(name):
    return np.load(f"{CACHE}/{name}.npz")
