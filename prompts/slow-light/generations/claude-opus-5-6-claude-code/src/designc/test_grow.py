"""Is a giant that update() moved from pose A to pose B the same as one that dress() makes in pose B? Compares every point; no picture.   python tools/blend.py --who designc designc/test_grow.py -- near hero hero_2.7 hero_7"""
import pathlib, sys, time
import bpy, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from designc import hide_grow as g
body, look, A, B = sys.argv[sys.argv.index("--") + 1:]; z, q = g.read(body, look); K = np.load(ROOT / "designc" / "cache" / "poses.npz"); names = [str(b) for b in K["bones"]]; own = [str(b) for b in z["bones"]]
def pose(k):
    M = K[k][[names.index(b) for b in own]].astype(float); put = lambda V, W, w: np.einsum("nkij,nj->ni", M[W] * w[..., None, None], np.c_[V, np.ones(len(V))]); V = put(z["V"].astype(float), z["W"].astype(int), z["w"].astype(float))
    def rigid(p, b): return put(p, z[f"{b}_W"].astype(int), z[f"{b}_w"].astype(float)) if b.startswith("ear") else p @ M[own.index(b)][:, :3].T + M[own.index(b)][:, 3]
    return V, g.normals(V, z["F"]), rigid
def read(o):
    r = {}
    for c in (o, *o.children):
        d = c.data
        if hasattr(d, "vertices"): x = np.zeros(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", x)
        else: a = d.attributes["position"].data; x = np.zeros(len(a) * 3, np.float32); a.foreach_get("vector", x)
        r[c.get("part", "skin")] = x.reshape(-1, 3)
    return r
a, b = pose(A), pose(B); t = time.time(); one = g.dress(z, q, a[0], a[1], "one", 1.0, a[2]); t1 = time.time() - t; before = read(one); t = time.time(); g.update(one, z, q, b[0], b[1], 1.0, b[2]); t2 = time.time() - t; two = g.dress(z, q, b[0], b[1], "two", 1.0, b[2]); x, y = read(one), read(two); bad = 0
for k in y: d = float(np.abs(x[k] - y[k]).max()); m = float(np.abs(before[k] - y[k]).max()); bad += d > 1e-5; print(f"  {k:9} {len(y[k]):7} points   moved up to {m:6.2f} m   difference {d * 1000:.4f} mm", "" if d <= 1e-5 else "  <- NOT THE SAME")
print("PASSED" if not bad and set(x) == set(y) else "FAILED", f"building {t1:.1f} s, moving {t2:.1f} s"); sys.exit(bool(bad))
