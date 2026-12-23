"""Clay and rock in the round: steep sides with hard and soft beds, undercuts and fallen pieces, which a single height per place cannot show. System Python.

    V = Volume(x0, x1, y0, y1, z0, z1, dx)              a box of small cells
    V.ground(h, recess)                                 h[row y, column x] = heights at V.x, V.y; recess(k, z) = how far the sides are eaten back at height z (array like h)
    V.piece(centre, normals, distances)                 joins a flat-sided stone or clod
    P, Q = V.skin()                                     points and quads of the surface

Inside is positive. The distance to a steep side is measured sideways, level by level, so a side is a clean face however tall it is, and can be cut back under a hard crust."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "24")
import math, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
from numba import njit, prange
@njit(nogil=True, fastmath=True, cache=True)
def _slice(o, h, hd, dh, z, rec):
    """hd: the highest place close by. The hard crust is measured from there and not from a column's own top: along a steep edge the columns end lower and lower, and each kept a crust of its own: a curtain one cell thick and full of holes hung from every plate."""
    H, W = h.shape
    for j in range(H):
        for i in range(W):
            v = h[j, i] - z; a = dh[j, i]; r = rec[j, i]
            if r > 0 and (v > 0 or a > 0): t = (hd[j, i] - z - .012) / .045; t = 0.0 if t < 0 else 1.0 if t > 1 else t; a -= r * t * t * (3 - 2 * t)          # the top few centimetres are a hard crust and stay
            if v > 0: o[j, i] = v * a / math.sqrt(v * v + a * a) if a > 0 else a
            elif a > 0: o[j, i] = min(a, .01)
            else: o[j, i] = -(v * a) / math.sqrt(v * v + a * a + 1e-12)
@njit(nogil=True, fastmath=True, cache=True)
def _piece(d, i0, i1, j0, j1, k0, k1, dx, ox, oy, oz, N, D, soft):
    for k in range(k0, k1):
        for j in range(j0, j1):
            for i in range(i0, i1):
                x, y, z = ox + i * dx, oy + j * dx, oz + k * dx; m = 1e9; n = 1e9
                for q in range(len(D)):
                    s = D[q] - (N[q, 0] * x + N[q, 1] * y + N[q, 2] * z)
                    if s < m: n = m; m = s
                    elif s < n: n = s
                e = max(soft - (n - m), 0.0) / soft; m -= e * e * soft * .25                                                              # worn edges
                if m > d[k, j, i]: d[k, j, i] = m
@njit(parallel=True, cache=True)
def _count(d):
    nz, ny, nx = d.shape; c = np.zeros(nz, np.int64); q = np.zeros(nz, np.int64)
    for k in prange(nz - 1):
        a = 0; b = 0
        for j in range(ny - 1):
            for i in range(nx - 1):
                s = d[k, j, i] > 0; t = int(s) + int(d[k, j, i + 1] > 0) + int(d[k, j + 1, i] > 0) + int(d[k, j + 1, i + 1] > 0) + int(d[k + 1, j, i] > 0) + int(d[k + 1, j, i + 1] > 0) + int(d[k + 1, j + 1, i] > 0) + int(d[k + 1, j + 1, i + 1] > 0)
                if t == 0 or t == 8: continue
                a += 1
                if k > 0 and j > 0 and (d[k, j, i + 1] > 0) != s: b += 1
                if k > 0 and i > 0 and (d[k, j + 1, i] > 0) != s: b += 1
                if j > 0 and i > 0 and (d[k + 1, j, i] > 0) != s: b += 1
        c[k] = a; q[k] = b
    return c, q
@njit(parallel=True, cache=True)
def _points(d, c0, ids, V):
    nz, ny, nx = d.shape
    for k in prange(nz - 1):
        n = c0[k]; w = np.empty((2, 2, 2), np.float32)
        for j in range(ny - 1):
            for i in range(nx - 1):
                t = 0
                for a in range(2):
                    for b in range(2):
                        for c in range(2): w[a, b, c] = d[k + a, j + b, i + c]; t += w[a, b, c] > 0
                if t == 0 or t == 8: continue
                X = Y = Z = 0.0; m = 0
                for a in range(2):
                    for b in range(2):
                        p, q = w[a, b, 0], w[a, b, 1]
                        if (p > 0) != (q > 0): X += p / (p - q); Y += b; Z += a; m += 1
                        p, q = w[a, 0, b], w[a, 1, b]
                        if (p > 0) != (q > 0): Y += p / (p - q); X += b; Z += a; m += 1
                        p, q = w[0, a, b], w[1, a, b]
                        if (p > 0) != (q > 0): Z += p / (p - q); X += b; Y += a; m += 1
                V[n, 0], V[n, 1], V[n, 2] = i + X / m, j + Y / m, k + Z / m; ids[k, j, i] = n; n += 1
@njit(parallel=True, cache=True)
def _quads(d, q0, ids, Q):
    nz, ny, nx = d.shape
    for k in prange(nz - 1):
        n = q0[k]
        for j in range(ny - 1):
            for i in range(nx - 1):
                s = d[k, j, i] > 0
                if k > 0 and j > 0 and (d[k, j, i + 1] > 0) != s:
                    a, b, c, e = ids[k - 1, j - 1, i], ids[k - 1, j, i], ids[k, j, i], ids[k, j - 1, i]; Q[n, 0] = a; Q[n, 1] = b if s else e; Q[n, 2] = c; Q[n, 3] = e if s else b; n += 1
                if k > 0 and i > 0 and (d[k, j + 1, i] > 0) != s:
                    a, b, c, e = ids[k - 1, j, i - 1], ids[k, j, i - 1], ids[k, j, i], ids[k - 1, j, i]; Q[n, 0] = a; Q[n, 1] = b if s else e; Q[n, 2] = c; Q[n, 3] = e if s else b; n += 1
                if j > 0 and i > 0 and (d[k + 1, j, i] > 0) != s:
                    a, b, c, e = ids[k, j - 1, i - 1], ids[k, j - 1, i], ids[k, j, i], ids[k, j, i - 1]; Q[n, 0] = a; Q[n, 1] = b if s else e; Q[n, 2] = c; Q[n, 3] = e if s else b; n += 1
def normals(P, Q):
    f = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]]); n = np.stack([sum(np.bincount(Q[:, j], f[:, c], len(P)) for j in range(4)) for c in range(3)], -1); return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def only(P, Q, keep):
    """Keep some of the quads and drop the points nobody uses."""
    Q = Q[keep]; u = np.zeros(len(P), bool); u[Q.ravel()] = True; new = np.cumsum(u) - 1; return P[u], new[Q].astype("i4"), u
EDGE = .022          # metres: as wide as the broken edge of a plate
def fixed(P, Q, stands):
    """Which squares belong to something that stands on the ground. stands(points) says which points lie where the mesh is cut off (below, or at its sides); whatever has none of these hangs in the air or is a bubble inside the rock."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    a, b = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]]]).T; n, L = connected_components(coo_matrix((np.ones(len(a), "u1"), (a, b)), shape=(len(P), len(P))), directed=False); ok = np.zeros(n, bool); ok[L[stands(P)]] = True; return ok[L[Q[:, 0]]], L, ok
class Volume:
    def __init__(s, x0, x1, y0, y1, z0, z1, dx):
        s.dx, s.o = dx, (x0, y0, z0); s.x, s.y, s.z = (np.arange(int(round((b - a) / dx)) + 1) * dx + a for a, b in ((x0, x1), (y0, y1), (z0, z1))); s.d = np.empty((len(s.z), len(s.y), len(s.x)), np.float32)
    def grid(s): return np.meshgrid(s.x, s.y)
    def ground(s, h, recess=None, blur=2.2, reach=.4, threads=16):
        h = np.ascontiguousarray(h, "f4"); q_ = max(3, round(EDGE / s.dx)) * 2 + 1; hd = np.ascontiguousarray(cv2.dilate(h, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (q_, q_))), "f4"); none = np.zeros_like(h); R = reach / s.dx; box = np.ones((int(.055 / s.dx) * 2 + 1,) * 2, "u1"); dist = lambda m: np.minimum(cv2.distanceTransform(m, cv2.DIST_L2, 5), R)
        def level(k):
            m = (h > s.z[k]).astype("u1"); n = int(m.sum())
            if n == 0: dh = np.full_like(h, -reach)
            elif n == m.size: dh = np.full_like(h, reach)
            else: dh = (dist(m) - np.maximum(dist(1 - m), 0) + np.where(m > 0, -.5, .5).astype("f4")) * s.dx; dh = cv2.GaussianBlur(dh, (0, 0), blur) if blur else dh
            rec = none
            if recess:          # a narrow block is not eaten through: at most half of its half width goes, or its crust would hang in the air
                rec = np.ascontiguousarray(recess(k, float(s.z[k])), "f4"); rec = np.minimum(rec, .5 * np.maximum(cv2.dilate(dh.astype("f4"), box), 0)) if n else rec
            _slice(s.d[k], h, hd, np.ascontiguousarray(dh, "f4"), float(s.z[k]), np.ascontiguousarray(rec, "f4"))
        with ThreadPoolExecutor(threads) as T: list(T.map(level, range(len(s.z))))
    def piece(s, c, N, D, soft=.012):
        c, N, D = np.asarray(c, float), np.asarray(N, float), np.asarray(D, float); r = float(D.max()) * 1.6; lo = [max(0, int((c[a] - r - s.o[a]) / s.dx)) for a in range(3)]; hi = [min(n, int((c[a] + r - s.o[a]) / s.dx) + 2) for a, n in enumerate((len(s.x), len(s.y), len(s.z)))]
        if all(h > l for l, h in zip(lo, hi)): _piece(s.d, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], s.dx, *s.o, N, D + N @ c, soft)
    def skin(s):
        c, q = _count(s.d); c0, q0 = np.concatenate([[0], np.cumsum(c)[:-1]]), np.concatenate([[0], np.cumsum(q)[:-1]]); V = np.empty((int(c.sum()), 3), np.float32); Q = np.empty((int(q.sum()), 4), np.int32); ids = np.empty(s.d.shape, np.int32); _points(s.d, c0, ids, V); _quads(s.d, q0, ids, Q); return V.astype("f8") * s.dx + np.array(s.o), Q
def block(r, a, b, c, more=6, jitter=.16):
    """Flat sides for a broken piece with half sizes a, b, c, turned at random about the upright and tipped a little: normals and distances from its middle."""
    n = np.concatenate([np.eye(3), -np.eye(3)]) + r.normal(0, jitter, (6, 3)); d = np.array([a, b, c, a, b, c]) * r.uniform(.82, 1.05, 6); m = r.normal(size=(more, 3)); m /= np.linalg.norm(m, axis=1, keepdims=True); n = np.concatenate([n, m]); n /= np.linalg.norm(n, axis=1, keepdims=True); d = np.concatenate([d, np.sqrt((m[:, 0] * a) ** 2 + (m[:, 1] * b) ** 2 + (m[:, 2] * c) ** 2) * r.uniform(.72, 1.0, more)]); g, t, u = r.uniform(0, 6.283), r.normal(0, .28), r.normal(0, .28)
    if r.random() < .25: t += r.choice([-1, 1]) * r.uniform(.5, 1.4)
    Z = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]]); X = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]); Y = np.array([[math.cos(u), 0, math.sin(u)], [0, 1, 0], [-math.sin(u), 0, math.cos(u)]]); return n @ (Z @ X @ Y).T, d
if __name__ == "__main__":                                              # a small self-check: a step with a soft bed under a crust, and a block on it
    t = time.time(); V = Volume(0, 1, 0, 1, -.1, .5, .01); X, Y = V.grid(); V.ground(np.where(Y > .5 + .03 * np.sin(20 * X), .4, 0.0), lambda k, z: np.full(X.shape, .08 * (.1 < z < .3))); V.piece((.5, .2, .06), *block(np.random.default_rng(1), .1, .08, .06)); P, Q = V.skin(); n = normals(P, Q)
    e = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True); f = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]]); top = np.abs(P[:, 2] - .4) < .004; print(f"{len(P)} points, {len(Q)} quads, {time.time() - t:.1f} s"); print("edges used by 1, 2, more quads:", (c == 1).sum(), (c == 2).sum(), (c > 2).sum()); print("top looks up:", float(n[top, 2].mean()).__round__(3), " lowest height of the soft bed's roof points looking down:", int((n[:, 2] < -.5).sum()), "points look down (roof of the undercut)")
    y = P[(np.abs(P[:, 0] - .8) < .02) & (P[:, 1] > .3)]; print("side at three heights, y =", [round(float(np.median(y[np.abs(y[:, 2] - z) < .012, 1])), 3) for z in (.05, .2, .36)], "expected: about .49, .57, .49")
