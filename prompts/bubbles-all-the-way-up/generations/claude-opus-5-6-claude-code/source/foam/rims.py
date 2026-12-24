"""Water that sat round a wall which bursts has to go when the wall is gone. Which points are that?   PYTHONPATH=lib:foam py/bin/python foam/rims.py m      out/wet_<m>.npz, net.npz -> out/foam/water_<m>.npz"""
import sys, numpy as np; from scipy.spatial import cKDTree; from move import *
import os; name = sys.argv[1]; f = Foam(); made = f"out/foam/water_{name}.npz"; old = not os.path.exists(f"out/wet_{name}.npz"); w = np.load(made if old else f"out/wet_{name}.npz"); W, F, tw = w["W"], w["F"], w["tw"]; sv = np.nonzero(f.deg >= 2)[0]; tree = cKDTree(f.V0[sv]); ev = np.zeros(len(W), np.int8); amount = np.zeros(len(W), np.float32); evn = np.zeros(len(f.V0), np.int8); an = np.zeros(len(f.V0), np.float32)
near_w, _ = tree.query(W * 1e3, workers=12); fi = np.nonzero(f.fine)[0]; near_n, _ = tree.query(f.V0[fi], workers=12)
for k, (nm, (i, *_)) in enumerate(f.go.items()):
    rim = np.intersect1d(np.unique(f.Q[i]), sv); isrim = np.isin(sv, rim); tr = cKDTree(f.V0[rim]); to = cKDTree(f.V0[sv[~isrim]])
    for P, near, e, a, back in ((W * 1e3, near_w, ev, amount, None), (f.V0[fi], near_n, evn, an, fi)):
        d, _ = tr.query(P, distance_upper_bound=1.6, workers=12); q = np.nonzero(np.isfinite(d))[0]; o, _ = to.query(P[q], workers=12); g = np.clip((o - d[q]) / .5 + .5, 0, 1); g = g * g * (3 - 2 * g); q, g = q[g > 0], g[g > 0]; q = q if back is None else back[q]; m = g > a[q]; e[q[m]] = k + 1; a[q[m]] = g[m]
    print(nm, "rim points", len(rim), "water", int((ev == k + 1).sum()), flush=True)
q = np.unique(f.Q[f.fine[f.Q].all(1)]); inw = np.full(len(f.V0), -20., np.float32); inw[q] = w["inw"][q] if old else w["inw"]                # the water itself is there already: only which wall it belongs to is new
np.savez(f"out/foam/water_{name}.npz", W=W, F=F, tw=tw, wn=w["wn"], ev=ev, amount=amount, inw=inw, evn=evn, an=an, names=np.array(list(f.go))); print("saved", len(W), "points", len(F), "faces")
