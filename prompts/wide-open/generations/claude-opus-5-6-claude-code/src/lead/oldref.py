"""Which pose were the sitting people baked in? py/bin/python lead/oldref.py     (farm, numpy only)
Compares world(k, 4.0) of the packed cast.py (/tmp/oldpeople) with today's, and both with the pose that is in people/cache/body_K_sit.npz itself (fitted from points that hang on one bone only)."""
import sys, os, json, subprocess
import numpy as np
R = "/root/work/wideopen"
code = """
import sys, numpy as np
sys.path[:0] = [sys.argv[1] + "/people", sys.argv[1] + "/src"]
import cast; from body import BONES, IX
np.savez(sys.argv[2], bones=np.array(BONES), ix=np.array([IX[b] for b in BONES]), **{str(k): np.asarray(cast.world(k, 4.0)) for k in cast.SEATS}, **{f"J{k}": np.array([cast.person(k).J[b] for b in BONES]) for k in cast.SEATS})
"""
ps = [subprocess.Popen([sys.executable, "-c", code, d, o]) for d, o in (("/tmp/oldpeople/wideopen", "/tmp/w_old.npz"), (R, "/tmp/w_new.npz"))]; [p.wait() for p in ps]
A, B = np.load("/tmp/w_old.npz"), np.load("/tmp/w_new.npz"); names = list(B["bones"])
for k in range(2, 10):
    h = names.index("head"); i = B["ix"][h]; d = np.load(f"{R}/people/cache/body_{k}_sit.npz"); W = {}
    for part in ("bust", "armR", "armL", "handR", "handL", "footR", "footL"):
        if part + "_v" not in d.files: continue
        v, r, w = d[part + "_v"].astype(float), d[part + "_rest"].astype(float), d[part + "_w"]
        for b in range(w.shape[1]):
            m = w[:, b] > .9995
            if m.sum() >= 12 and b not in W:
                a, c = r[m], v[m]; ca, cc = a.mean(0), c.mean(0); U, s, Vt = np.linalg.svd((a - ca).T @ (c - cc)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Q = Vt.T @ D @ U.T; W[b] = (Q, cc - Q @ ca, float(np.abs((a @ Q.T + cc - Q @ ca) - c).max()))
    def off(M):
        return {b: float(np.linalg.norm((M[b][:3, :3] @ d_ + M[b][:3, 3]) - (W[b][0] @ d_ + W[b][1]))) * 1e3 for b in W for d_ in [B[f"J{k}"][[int(x) for x in B["ix"]].index(b)] + np.array([.05, .05, .05])]}
    o, n = off(A[str(k)]), off(B[str(k)]); print(f"seat {k}: bones fitted {len(W)} (head {'yes' if int(i) in W else 'no'}, worst fit {max(x[2] for x in W.values()) * 1e3:.2f} mm); packed cast.py off by {max(o.values()):.1f} mm (bone {names[[int(x) for x in B['ix']].index(max(o, key=o.get))]}), today's off by {max(n.values()):.1f} mm (bone {names[[int(x) for x in B['ix']].index(max(n, key=n.get))]})")
