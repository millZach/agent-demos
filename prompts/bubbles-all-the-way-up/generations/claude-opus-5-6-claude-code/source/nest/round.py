"""nest, round 2: the clear windows of the walls. Wet foam has froth in the corners between its seams, so what stays clear in a wall is round. Over every wall a skin is stretched that bulges a little; its height lines follow the seams at the edge and cut the corners.
PYTHONPATH=lib py/bin/python nest/round.py     after nest/big.py -> out/nest/round.npz (processor, some seconds):   rd = distance from the seam, rounded: hardly grows in the corners;   dome = where the bulging skin leans to, 0 in the middle, 1 long at the edge (frame of the place)"""
import numpy as np, time
from scipy.sparse import csr_matrix
t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True); z = np.load("out/nest/foam.npz"); F, vi, wall, X = z["F"].astype(np.int64), z["vi"], z["wall"], z["X"].astype(np.float64); n = len(vi); P = X[vi]
seam = np.zeros(len(X), bool); seam[z["seam"].ravel()] = True; free = ~seam[vi]; d0, d1 = P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]]; nn = np.cross(d0, d1); a2 = (nn ** 2).sum(1) + 1e-20; area = .5 * np.sqrt(a2); mass = np.bincount(F.ravel(), np.repeat(area / 4, 4), n)
e = np.unique(np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0); i, j = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; k = free[i] & free[j]; G = csr_matrix((np.ones(k.sum(), np.float64), (i[k], j[k])), (n, n)); deg = np.bincount(i, minlength=n).astype(np.float64)
b = np.where(free, mass, 0.); u = np.zeros(n); r = b.copy(); m = 1 / np.maximum(deg, 1); q = r * m; p = q.copy(); rq = r @ q; stop = 1e-10 * rq        # conjugate gradients: deg*u - neighbours = area
for it in range(400):
    A = np.where(free, deg * p - G @ p, 0.); al = rq / (p @ A); u += al * p; r -= al * A; q = r * m; new = r @ q
    if new < stop: break
    p = q + new / rq * p; rq = new
top = np.zeros(wall.max() + 1); np.maximum.at(top, wall, u); a = 2 * np.sqrt(top[wall]); rho = np.sqrt((1 - u / np.maximum(top[wall], 1e-20)).clip(0, 1)); rd = a * (1 - rho); say("bulge solved in", it, "rounds; half width of the windows", np.percentile(2 * np.sqrt(top), [5, 50, 95]).round(4), "walls without an inside", (top <= 0).sum())
g = ((u[F[:, 2]] - u[F[:, 0]])[:, None] * np.cross(d1, nn) + (u[F[:, 3]] - u[F[:, 1]])[:, None] * np.cross(nn, d0)) / a2[:, None]; g = np.stack([np.bincount(F.ravel(), np.repeat(g[:, c] * area, 4), n) for c in range(3)], 1); g /= -(np.linalg.norm(g, axis=1)[:, None] + 1e-20)
np.savez("out/nest/round.npz", rd=rd.astype(np.float32), dome=(g * rho[:, None]).astype(np.float16)); ds = z["ds"]; say("rounded against plain distance: middle of the edges", np.percentile(rd[free] / ds[vi][free].clip(1e-4), [5, 50, 95]).round(2), "points", n)
