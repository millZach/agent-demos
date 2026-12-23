"""farm, numpy only: where the cloth of our shirt pinches (edges with more than two faces, normals that turn round)"""
import sys, collections, numpy as np
d = np.load("out/face/us.npz"); V, F = d["shirt_v"].astype(float), d["shirt_f"].astype(int)
e = np.sort(np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2), 1); u, n = np.unique(e, axis=0, return_counts=True); p = V[u[n > 2]].mean(1); print("pinched edges", len(p))
a, b, c, dd = (V[F[:, i]] for i in range(4)); N = np.cross(c - a, dd - b); A = np.linalg.norm(N, axis=1); N /= np.maximum(A, 1e-9)[:, None]
vn = np.zeros_like(V); [np.add.at(vn, F[:, i], N * A[:, None]) for i in range(4)]; vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
turn = np.stack([(vn[F[:, i]] * N).sum(1) for i in range(4)], 1).min(1); m = V[F].mean(1)
front = (m[:, 1] > -20) & (m[:, 2] > -260) & (N[:, 1] > .2)
for name, q in (("normal off by more than 60 degrees", (turn < .5) & front),):
    print(name, q.sum()); c_ = m[q]
    while len(c_):
        k = np.linalg.norm(c_ - c_[0], axis=1) < 6; print("   ", k.sum(), "faces at", c_[k].mean(0).round(1)); c_ = c_[~k]
for t in ((-141.2, 1.6, -181.9), (-139.4, 14.3, -195.8)):
    r = np.linalg.norm(m - t, axis=1); i = np.argsort(r)[:14]; print("around", t, "pinches within 8 mm:", (np.linalg.norm(p - t, axis=1) < 8).sum(), "nearest", np.linalg.norm(p - t, axis=1).min().round(1)); print("   area", A[i].round(2), "turn", turn[i].round(2))
q = p[(p[:, 1] > -20) & (p[:, 2] > -260)]; print("pinches in sight", len(q)); 
while len(q):
    k = np.linalg.norm(q - q[0], axis=1) < 6; print("   ", k.sum(), q[k].mean(0).round(1)); q = q[~k]
