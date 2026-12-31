"""where the finished cloth sits too deep:  ./W -p -m 1 -t 2 src/woman/clothcheck.py up push click type push_7.90   (push_<second> = a snapshot while the lid goes down)"""
import sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from woman import cloth, body, pose
if not sys.argv[1:]: sys.exit("which pose? up push click type push_<second>")
for k in sys.argv[1:]:
    d = np.load(f"{env.CACHE}/cloth_{k}.npz"); X = d["x"].astype(float); J = pose.at(float(k.split("_")[1]) if "_" in k else k); L, R = body.prims(J); D = np.zeros(len(X)); N = np.zeros((len(X), 3)); cloth.skin(X, L, R, cloth.BOX, 24., D, N); nm = list(d["names"]); m = D < -.002; print(k, f"{len(X)} points, deeper than 2 mm: {m.sum()} ({100 * m.mean():.2f} %), deepest {D.min() * 1e3:.1f} mm")
    for i, n in enumerate(nm):
        q = m & (d["wp"] == i)
        if q.any(): print("   ", n, q.sum(), "middle", X[q].mean(0).round(3), "spread", X[q].std(0).round(3))
    print("    shR", J["shR"].round(3), "elR", J["elR"].round(3), "T12", J["T12"].round(3), "hip", J["hip"].round(3))
