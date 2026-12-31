"""Bodies out of round cones and ellipsoids that melt into each other (plain python, numba).
    s = Shape(); s.ball(c, (rx, ry, rz), R); s.line(points, radii, k=.05, flat=(1, .7)); s.cut_ball(...); V, F = s.mesh(h=.006)
    s.dist(P) -> [n, groups] distance to every group in the order they were added (names in s.names)"""
import numpy as np

from wallc import sdf
from wallc.sdf import J, nb, smin


@nb.njit(inline="always", **J)
def _one(x, y, z, q):
    ax, ay, az = x - q[0], y - q[1], z - q[2]
    u = q[3] * ax + q[4] * ay + q[5] * az
    v = q[6] * ax + q[7] * ay + q[8] * az
    w = q[9] * ax + q[10] * ay + q[11] * az
    L, r0, r1 = q[12], q[13], q[14]
    e = np.sqrt(v * v + w * w)
    if L <= 1e-9:
        d = np.sqrt(u * u + e * e)
        n = max(d, 1e-9)
        gu, gv, gw, d = u / n, v / n, w / n, d - r0
    else:
        b = min(max((r0 - r1) / L, -.98), .98)
        a = np.sqrt(1 - b * b)
        k = -b * e + a * u
        if k < 0:
            d = np.sqrt(u * u + e * e)
            n = max(d, 1e-9)
            gu, gv, gw, d = u / n, v / n, w / n, d - r0
        elif k > a * L:
            t = u - L
            d = np.sqrt(t * t + e * e)
            n = max(d, 1e-9)
            gu, gv, gw, d = t / n, v / n, w / n, d - r1
        else:
            d = e * a + u * b - r0
            n = max(e, 1e-9)
            gu, gv, gw = b, a * v / n, a * w / n
    X = q[3] * gu + q[6] * gv + q[9] * gw
    Y = q[4] * gu + q[7] * gv + q[10] * gw
    Z = q[5] * gu + q[8] * gv + q[11] * gw
    return d / max(np.sqrt(X * X + Y * Y + Z * Z), 1e-9)


@nb.njit(parallel=True, **J)
def _eval(P, out, Q, G, NZ):
    """G: first row, last row, blend, sign"""
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        t = 1e9
        for g in range(len(G)):
            d = 1e9
            for r in range(int(G[g, 0]), int(G[g, 1])):
                d = min(d, _one(x, y, z, Q[r]))
            k = G[g, 2]
            if G[g, 3] > 0:
                t = min(t, d) if (k <= 0 or t > 1e8) else smin(t, d, k)
            else:
                t = max(t, -d) if k <= 0 else -smin(-t, d, k)
        if abs(t) < .2:
            for n in range(len(NZ)):
                t += NZ[n, 0] * sdf.fbm1(x * NZ[n, 1], y * NZ[n, 1], z * NZ[n, 1], int(NZ[n, 2]), int(NZ[n, 3]), .5)
        out[i] = t


@nb.njit(parallel=True, **J)
def _dist(P, out, Q, G):
    for i in nb.prange(len(P)):
        for g in range(len(G)):
            d = 1e9
            for r in range(int(G[g, 0]), int(G[g, 1])):
                d = min(d, _one(P[i, 0], P[i, 1], P[i, 2], Q[r]))
            out[i, g] = d


def spline(p, n):
    p = np.asarray(p, float)
    q = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t = np.linspace(0, 1, 16, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [q[-2:-1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, out[:, k]) for k in range(out.shape[1])], 1)


class Shape:
    def __init__(self):
        self.Q, self.G, self.names, self.NZ = [], [], [], []

    def _row(self, o, A, L, r0, r1):
        """A rows: axes divided by their scale"""
        self.Q.append(np.r_[o, np.asarray(A).ravel(), L, r0, r1])

    def _group(self, n0, k, sign, name):
        self.G.append((n0, len(self.Q), k, sign))
        self.names.append(name)
        return self

    def ball(self, c, r, R=None, k=.03, name="", sign=1):
        """ellipsoid; R columns = its axes"""
        r = np.broadcast_to(np.asarray(r, float), (3,))
        R = np.eye(3) if R is None else np.asarray(R, float)
        n0 = len(self.Q)
        self._row(np.asarray(c, float), R.T / r[:, None], 0, 1, 1)
        return self._group(n0, k, sign, name)

    def line(self, p, r, k=.03, flat=(1, 1), up=(0, 0, 1), name="", sign=1, n=None):
        """smooth line of round cones through p with radii r. flat = (sideways, up) section; up = direction of the second number"""
        p = np.asarray(p, float)
        r = np.broadcast_to(np.asarray(r, float), (len(p),))
        f = np.asarray(flat, float)
        f = np.broadcast_to(f, (len(p), 2)) if f.ndim == 1 else f
        q = np.c_[p, r, f]
        if len(p) > 2 or n:
            q = spline(q, n or 6 * (len(p) - 1) + 1)
        n0 = len(self.Q)
        for a, b in zip(q[:-1], q[1:]):
            x = b[:3] - a[:3]
            L = np.linalg.norm(x)
            x = x / L
            s = np.cross(up, x)
            s = s / max(np.linalg.norm(s), 1e-9)
            w = np.cross(x, s)
            m = (a[3:] + b[3:]) / 2
            self._row(a[:3], np.stack([x, s / m[1], w / m[2]]), L, a[3], b[3])
        return self._group(n0, k, sign, name)

    def noise(self, amp, scale, seed=0, octaves=3):
        self.NZ.append((amp, scale, seed, octaves))
        return self

    def arrays(self):
        return np.array(self.Q), np.array(self.G, float), np.array(self.NZ, float).reshape(-1, 4)

    def field(self, P):
        Q, G, NZ = self.arrays()
        P = np.ascontiguousarray(np.asarray(P, float))
        out = np.empty(len(P))
        _eval(P, out, Q, G, NZ)
        return out

    def dist(self, P):
        Q, G, _ = self.arrays()
        P = np.ascontiguousarray(np.asarray(P, float))
        out = np.empty((len(P), len(G)))
        _dist(P, out, Q, G)
        return out

    def box(self, pad=.03):
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for (a, b, k, s) in self.G:
            if s < 0:
                continue
            for q in self.Q[a:b]:
                A = np.linalg.inv(q[3:12].reshape(3, 3))
                rr = max(q[13], q[14])
                e = np.sqrt((A ** 2).sum(1)) * rr
                for u in (0, q[12]):
                    c = q[:3] + A[:, 0] * u
                    lo, hi = np.minimum(lo, c - e), np.maximum(hi, c + e)
        return lo - pad, hi + pad

    def mesh(self, h=.006, lo=None, hi=None, smooth=1, small=.02):
        a, b = self.box()
        lo, hi = a if lo is None else np.asarray(lo, float), b if hi is None else np.asarray(hi, float)
        V, F = sdf.mesh_sdf(_eval, lo, hi, h, 32, args=self.arrays())
        if small:
            V, F = sdf.parts(V, F, small)
        if smooth:
            V = sdf.smooth(V, F, smooth)
        return V, F


def sample(V, F, n, rng, W=None):
    """n random points on a mesh: place, normal, triangle, barycentric. W = wish per vertex (density)"""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if W is not None:
        ar = ar * W[F].mean(1)
    t = rng.choice(len(F), n, p=ar / ar.sum())
    u, v = rng.random(n), rng.random(n)
    m = u + v > 1
    u[m], v[m] = 1 - u[m], 1 - v[m]
    bc = np.stack([1 - u - v, u, v], 1)
    N = sdf.normals(V, F)
    return (V[F[t]] * bc[..., None]).sum(1), unit((N[F[t]] * bc[..., None]).sum(1)), t, bc


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def thin(P, r, first=None):
    """keeps points that are at least r (number or one per point) away from all points kept before: numbers of the kept ones"""
    from scipy.spatial import cKDTree
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    T = cKDTree(P)
    alive = np.ones(len(P), bool)
    keep = []
    order = range(len(P)) if first is None else first
    for i in order:
        if alive[i]:
            keep.append(i)
            alive[T.query_ball_point(P[i], r[i])] = False
    return np.array(keep)
