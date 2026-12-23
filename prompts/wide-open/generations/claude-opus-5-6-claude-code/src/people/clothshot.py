"""Clay check of hung clothes on the body. tools/b light people/clothshot.py -- out.jpg phase seat ..."""
import sys, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import bpy, numpy as np, look, clay
a = look.args(); look.empty(); cols = [(.42, .40, .36), (.66, .62, .55), (.5, .3, .25), (.3, .4, .5)]; m = [clay.clay(f"c{i}", c, .85) for i, c in enumerate(cols)]; sk = [clay.clay("skin", (.42, .27, .19), .5)]; ks = a[2:]
for i, k in enumerate(ks):
    for j, r in enumerate((0, 2.2)):
        x, y = i * 1.2, -j * 0; z = -j * 1.25; d = np.load(f"people/cache/cloth_{k}_{a[1]}.npz"); n = sum(q.startswith("v") for q in d.files)
        for q in range(n):
            if not len(d[f"f{q}"]):
                continue
            clay.mesh("c", d[f"v{q}"], d[f"f{q}"], None, [m[min(q, 3)]], loc=(x, 0, z)).rotation_euler = (0, 0, r)
        b = np.load(f"people/cache/skin_{k}_{a[1]}.npz"); clay.mesh("b", b["v0"], b["f0"], None, sk, loc=(x, 0, z)).rotation_euler = (0, 0, r)
clay.light((55, 215), .45); look.setup((640 * len(ks), 1180), 32); c = look.camera(); hi = float(1.0 if a[1] != "stand" else 1.9); w = 1.2 * len(ks); clay.cam_at(c, ((len(ks) - 1) * .6, 9.0, 1.1), ((len(ks) - 1) * .6, 0, -.18), 2 * math.degrees(math.atan(w / 2 / 9.05))); look.shoot(a[0])
