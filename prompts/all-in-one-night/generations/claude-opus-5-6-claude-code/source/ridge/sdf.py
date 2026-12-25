"""soft solids from capsules and balls on a grid, meshed with openvdb. numpy only"""
import numpy as np, openvdb
class Vol:
    def __init__(s, lo, hi, vox, big=None):
        s.lo = np.array(lo, float); s.v = vox; s.n = np.ceil((np.array(hi, float) - s.lo) / vox).astype(int) + 1
        s.big = big or vox * 6; s.f = np.full(s.n, s.big, np.float32)
    def _box(s, lo, hi):
        a = np.clip(np.floor((np.asarray(lo) - s.lo) / s.v).astype(int), 0, s.n); b = np.clip(np.ceil((np.asarray(hi) - s.lo) / s.v).astype(int) + 1, 0, s.n)
        if (b <= a).any(): return None
        sl = tuple(slice(i, j) for i, j in zip(a, b)); g = [s.lo[i] + s.v * np.arange(a[i], b[i], dtype=np.float32) for i in range(3)]
        return sl, g[0][:, None, None], g[1][None, :, None], g[2][None, None, :]
    def _join(s, sl, d, k):
        f = s.f[sl]
        if k > 0: h = np.clip(k - np.abs(f - d), 0, None) / k; s.f[sl] = np.minimum(f, d) - h * h * k * .25
        else: s.f[sl] = np.minimum(f, d)
    def cap(s, a, b, ra, rb=None, k=0.0, sc=(1, 1, 1)):
        """cone with round ends; sc squeezes space (radius along x is ra * sc[0] ...)"""
        rb = ra if rb is None else rb; a = np.asarray(a, float); b = np.asarray(b, float); sc = np.asarray(sc, float); m = max(ra, rb) * sc.max() + s.big + k
        q = s._box(np.minimum(a, b) - m, np.maximum(a, b) + m)
        if q is None: return
        sl, X, Y, Z = q; A = a / sc; D = b / sc - A; L = max(D @ D, 1e-12); x, y, z = X / sc[0] - A[0], Y / sc[1] - A[1], Z / sc[2] - A[2]
        t = np.clip((x * D[0] + y * D[1] + z * D[2]) / L, 0, 1); d = np.sqrt((x - t * D[0]) ** 2 + (y - t * D[1]) ** 2 + (z - t * D[2]) ** 2) - (ra + (rb - ra) * t)
        s._join(sl, (d * sc.min()).astype(np.float32), k)
    def ell(s, c, r, k=0.0): r = np.asarray(r, float); m = r.min(); s.cap(c, np.asarray(c) + 1e-6, m, None, k, r / m)
    def chain(s, P, R, k=0.0):
        R = np.broadcast_to(R, len(P))
        for i in range(len(P) - 1): s.cap(P[i], P[i + 1], R[i], R[i + 1], k)
    def cut(s, fn):
        """keep only where fn(x, y, z) < 0"""
        g = [s.lo[i] + s.v * np.arange(s.n[i], dtype=np.float32) for i in range(3)]; s.f = np.maximum(s.f, fn(g[0][:, None, None], g[1][None, :, None], g[2][None, None, :]).astype(np.float32))
    def mesh(s, iso=0.0):
        g = openvdb.FloatGrid(float(s.big)); g.copyFromArray(np.ascontiguousarray(s.f)); P, Q = g.convertToQuads(iso); return P * s.v + s.lo, Q[:, ::-1].copy()
def spline(P, n):
    """smooth curve through points (Catmull-Rom), n samples evenly in length"""
    P = np.asarray(P, float); E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(len(P) - 1):
        a, b, c, d = E[i:i + 4]; t = np.linspace(0, 1, 24, endpoint=i == len(P) - 2)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    Q = np.vstack(out); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; return np.stack([np.interp(np.linspace(0, L[-1], n), L, Q[:, i]) for i in range(Q.shape[1])], 1)
def ss(a, b, x): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
