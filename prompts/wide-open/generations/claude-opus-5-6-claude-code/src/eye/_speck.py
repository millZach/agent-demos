"""farm, processor only: what are the dark specks on our shirt? CUDA_VISIBLE_DEVICES= timeout 100 blender -b --factory-startup -t 4 --python-exit-code 3 -P eye/_speck.py"""
import sys, collections
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/eye"]
import bpy, numpy as np, look, mathutils, path as way, cup as K
from mathutils.bvhtree import BVHTree
d = np.load(f"{look.HERE}/out/face/us.npz"); V, F = d["shirt_v"], d["shirt_f"]; print("shirt", V.shape, F.shape, "box", V.min(0), V.max(0), "skin box", d["skin_v"].min(0), d["skin_v"].max(0))
E = collections.Counter(tuple(sorted((int(a), int(b)))) for f in F for a, b in zip(f, np.roll(f, -1)) if a != b); bd = [e for e, n in E.items() if n == 1]; print("open edges", len(bd), "shared by more than two", sum(n > 2 for n in E.values()))
adj = collections.defaultdict(list)
for a, b in bd: adj[a].append(b); adj[b].append(a)
seen = set()
for a in list(adj):
    if a in seen: continue
    st, L = [a], []
    while st:
        x = st.pop()
        if x in seen: continue
        seen.add(x); L.append(x); st += adj[x]
    print("  loop of", len(L), "middle", V[L].mean(0).round(4), "size", np.ptp(V[L], axis=0).round(4))
S = .001 if np.abs(V).max() > 5 else 1.
ob = {}
for n, v, f in [("shirt", V, F), ("skin", d["skin_v"], d["skin_f"])]:
    ob[n] = BVHTree.FromPolygons((v * S).tolist(), f.tolist())
t = 3252 / 60; c = way.cup(t); M = np.array(c["m"]); H = np.linalg.inv(np.array(K.head(t))); tan = np.tan(np.radians(c["hfov"]) / 2)
for px, py in ((1801, 1315), (1813, 1383), (1720, 1300), (1150, 1330)):
    r = np.array([(px + .5 - 1280) / 1280 * tan, -(py + .5 - 720) / 1280 * tan, -1.]); r = M[:3, :3] @ (r / np.linalg.norm(r)); o = M[:3, 3]; o = o + r * (K.CUP[2] - o[2]) / r[2]; s = r[:2] * 1.33; r = np.array([s[0], s[1], np.sqrt(1 - s @ s)])
    o, r = (H @ np.append(o, 1))[:3], H[:3, :3] @ r; print("pixel", px, py)
    for n, b in ob.items():
        q, k = mathutils.Vector(o), 0
        while k < 5:
            h = b.ray_cast(q, mathutils.Vector(r))
            if h[0] is None: break
            print("   ", n, "at", np.round(np.array(h[0]), 4), "distance %.4f" % (h[0] - mathutils.Vector(o)).length, "facing us %.2f" % -(h[1] @ mathutils.Vector(r)), "face", h[2]); q = h[0] + mathutils.Vector(r) * 1e-5; k += 1
