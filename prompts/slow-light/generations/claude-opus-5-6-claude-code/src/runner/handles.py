"""Is there any place where one can look through the skin, like the eye of a needle? Counts the handles of the net (0: none) and says where.   python runner/handles.py"""
import pathlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
z = np.load(pathlib.Path(__file__).resolve().parent / "cache/wrap.npz"); ns = int(z["parts"][0][1]); F = z["F"]; F = F[(F < ns).all(1)]; R = z["R"][:ns]
def edges(F): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); e = e[e[:, 0] != e[:, 1]]; return np.unique(e, axis=0, return_counts=True)
E, n = edges(F); k, lab = cc(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(ns, ns)), False)
for c in range(k):
    v = np.flatnonzero(lab == c); f = F[lab[F[:, 0]] == c]
    if len(f) < 20: continue
    e, m = edges(f); b = e[m == 1]; loops = 0
    if len(b): q, l = cc(coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), shape=(ns, ns)), False); loops = len(np.unique(l[np.unique(b)]))
    chi = len(np.unique(f)) - len(e) + len(f); print(f"piece {c}: {len(v)} points, middle {R[v].mean(0).round(2)}, {loops} open rims, edges with more than two faces {int((m > 2).sum())}, handles {(2 - loops - chi) / 2:.1f}")
    # where: cut the piece into slabs 4 cm thick across the leg (by height) and look at every closed ring of faces that encloses nothing: cheap test, compare each leg by itself
    for name, box in {"right hind heel": ((.05, .25), (-.95, -.60), (.40, .70)), "left hind heel": ((-.25, -.05), (-.95, -.60), (.40, .70)), "right knee": ((.05, .30), (-.50, -.15), (.70, 1.0)), "right wrist": ((.05, .30), (.30, .55), (.28, .50)), "right elbow": ((.05, .30), (.25, .50), (.68, .95)), "hip and tail": ((-.3, .3), (-1.1, -.4), (.9, 1.4))}.items():
        o = np.ones(ns, bool)
        for a, (lo, hi) in enumerate(box): o &= (R[:, a] > lo) & (R[:, a] < hi)
        g = f[o[f].all(1)]
        if len(g) < 50: continue
        e2, m2 = edges(g); b2 = e2[m2 == 1]; q, l = cc(coo_matrix((np.ones(len(b2)), (b2[:, 0], b2[:, 1])), shape=(ns, ns)), False); lp = len(np.unique(l[np.unique(b2)])); q, l = cc(coo_matrix((np.ones(len(e2)), (e2[:, 0], e2[:, 1])), shape=(ns, ns)), False); comp = len(np.unique(l[np.unique(g)])); print(f"   {name}: {comp} pieces, {lp} rims, handles {(2 * comp - lp - (len(np.unique(g)) - len(e2) + len(g))) / 2:.1f}")
