"""How far every point of the walls lies from the nearest line where three walls meet, once all bursts are over -> out/foam/line.npz, d (float16, mm, at most 2). From far away film near such a line is drawn pale: that stands for the water in the seam, which would be thinner than a pixel, and which the outer sheet does not have at all.
PYTHONPATH=lib:src:foam py/bin/python foam/lines.py"""
import numpy as np, time
from scipy.spatial import cKDTree
from move import Foam
t0 = time.time(); f = Foam(); Q = f.Q[f.alive(60.)].astype(np.int64); n = len(f.V0); e = np.concatenate([np.stack([np.minimum(Q[:, i], Q[:, (i + 1) % 4]), np.maximum(Q[:, i], Q[:, (i + 1) % 4])], 1) for i in range(4)]); k = np.sort(e[:, 0] * n + e[:, 1]); u, c = np.unique(k, return_counts=True); s = u[c >= 3]; a, b = s // n, s % n; V = f.V0
m = np.concatenate([V[a], V[b], (V[a] + V[b]) / 2]); d = np.minimum(cKDTree(m).query(V, distance_upper_bound=2., workers=10)[0], 2.); np.savez("out/foam/line.npz", d=d.astype(np.float16)); print(len(s), "pieces of seam; share of the points nearer than .1 .2 .4 mm:", [(d < q).mean().round(3) for q in (.1, .2, .4)], f"{time.time() - t0:.0f} s")
