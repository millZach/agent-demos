"""Does the sock go through itself? blender -b -t 1 -P sock_self.py -- <npz | sock_move> <first> <last> <per second>
Every crossing of two pieces of the knit that are not neighbours, with its depth: how far the smaller side has gone through."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils.bvhtree import BVHTree
q = sys.argv[sys.argv.index('--') + 1:]
if q[0] == 'sock_move':
    import sock_move; cloth = sock_move.cloth
else:
    d = np.load(q[0]); P_, T_ = d['P'], d['T']; cloth = lambda t: P_[int(np.clip(round((t - T_[0]) * 60), 0, len(P_) - 1))].astype(float)
R, K = 60, 36; F = []
for i in range(R):
    for j in range(K):
        a, b, c, e = i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j; F += [(a, b, c), (a, c, e)]
F = np.array(F); row, col = (np.arange(len(F)) // 2) // K, (np.arange(len(F)) // 2) % K
a, b, n = (float(x) for x in q[1:4]); o = []
for t in np.arange(round((b - a) * n)) / n + a:
    P = cloth(t); pr = np.array(BVHTree.FromPolygons(P.tolist(), F.tolist(), all_triangles=True).overlap(BVHTree.FromPolygons(P.tolist(), F.tolist(), all_triangles=True)), int)
    if not len(pr): print('EMPTY', t, P.shape, np.isfinite(P).all(), P.mean(0))
    pr = pr.reshape(-1, 2); pr = pr[pr[:, 0] < pr[:, 1]]; i, j = pr.T
    dc = np.abs(col[i] - col[j]); far = (np.abs(row[i] - row[j]) > 1) | (np.minimum(dc, K - dc) > 1); i, j = i[far], j[far]
    if not len(i): o.append((t, 0, 0, 0)); continue
    def side(A, B):                                                      # corners of A over and under the plane of B
        n = np.cross(P[F[B, 1]] - P[F[B, 0]], P[F[B, 2]] - P[F[B, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-15
        h = ((P[F[A]] - P[F[B, 0]][:, None]) * n[:, None]).sum(2); return np.minimum(h.max(1), -h.min(1)).clip(0)
    dep = np.minimum(side(i, j), side(j, i)); m = dep.argmax()
    o.append((t, len(i), dep[m] * 1000, row[i[m]]))
o = np.array(o); m = o[:, 2].argmax()
print('SELF', q[0], f'{a:g} to {b:g}: pictures {len(o)}, with a crossing deeper than .3 mm {(o[:, 2] > .3).sum()}, deeper than 1 mm {(o[:, 2] > 1).sum()}; deepest mm {o[m, 2]:.2f} at {o[m, 0]:.2f} (ring {o[m, 3]:.0f}); most pieces crossing {o[:, 1].max():.0f} at {o[o[:, 1].argmax(), 0]:.2f}')
if 'show' in q: [print('  %.2f  pieces %d  deepest %.2f mm  ring %d' % tuple(r)) for r in o if r[2] > .3]
