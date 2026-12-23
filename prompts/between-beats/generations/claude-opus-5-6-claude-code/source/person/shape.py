"""Small changes to the neutral head, the same for skin, hair, drops: the ears a little smaller, the crease under the jaw filled.
py/bin/python person/shape.py -> person/out/shape.npy (offsets, added by ictface.mix). Nothing within 6 cm of the target moves, so cheek.npz stays right."""
import os, numpy as np, ictface
F_ = f"{ictface.HERE}/out/shape.npy"
if os.path.exists(F_): os.remove(F_)
import pose
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
V = ictface.mix(pose.ids(), {}).astype(float); n = 11248; D = np.zeros_like(V); T = pose.tri(0, 11144); N = pose.normals(V, T); tgt = pose.frame()["w"] @ V[pose.frame()["tri"]]
from scipy.sparse import coo_matrix
i = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); A = coo_matrix((np.ones(2 * len(i)), (np.r_[i[:, 0], i[:, 1]], np.r_[i[:, 1], i[:, 0]])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
# jaw: smooth a band along its lower edge, mostly outwards
line = np.array([(5.9, -2.6, 1.2), (5.2, -4.4, 3.2), (4.6, -5.4, 5.0), (3.4, -6.1, 6.8), (1.8, -6.6, 8.2), (0, -6.8, 8.8)]); L = np.vstack([line + (np.roll(line, -1, 0) - line) * t for t in np.linspace(0, 1, 12)[:-1]]); L = np.vstack([q for q in L.reshape(11, 6, 3)[:, :5].reshape(-1, 3)]); P = np.abs(V[:n] * [1, 0, 0]) + V[:n] * [0, 1, 1]
from scipy.spatial import cKDTree
d = cKDTree(L).query(P)[0]; m = np.zeros(len(V)); m[:n] = S(2.3, .7, d) * S(6.0, 6.8, np.linalg.norm(V[:n] - tgt, axis=1)); W = V.copy()
for _ in range(30): W += .5 * m[:, None] * (A @ W / dg - W)
e = W - V; k = (e * N).sum(1); e += N * (np.maximum(k, -.10) - k)[:, None]
for _ in range(4): e = e + .5 * (m > 0)[:, None] * (A @ e / dg - e)
D += e * (m > 0)[:, None]; print("jaw: moved up to", np.linalg.norm(e, axis=1).max(), "vertices", (m > .1).sum())
# ears: 7 percent smaller round the place where they are fixed
w = np.interp(V[:n, 1], [-3, 0, 2, 4, 6, 8], [6.0, 6.7, 7.1, 7.7, 7.9, 7.9]); q = S(.05, .8, np.abs(V[:n, 0]) - w) * S(-3.2, -2.2, V[:n, 1]) * S(4.4, 3.4, V[:n, 1]) * S(-2.2, -1.2, V[:n, 2]) * S(3.4, 2.2, V[:n, 2]); c = np.stack([np.sign(V[:n, 0]) * 6.9, np.full(n, 1.0), np.full(n, .7)], 1); D[:n] += (c - V[:n]) * .08 * q[:, None]; D[:n, 0] -= np.sign(V[:n, 0]) * np.maximum(np.abs(V[:n, 0]) - w, 0) * .16 * q; print("ear vertices", (q > .5).sum())
near = np.linalg.norm(V - tgt, axis=1) < 5.9; print("moved near the target", np.abs(D[near]).max()); np.save(F_, D.astype(np.float32))
