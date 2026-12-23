"""Heads in clay, large: front, three quarters, side. tools/b light people/headshot.py -- out.jpg seat,seat [px]"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import bpy, numpy as np, look, clay
a = look.args(); px = int(a[2]) if len(a) > 2 else 520; look.empty(); m = [clay.clay("skin", (.50, .34, .26), .48), clay.clay("white", (.75, .72, .68), .08), clay.clay("iris", (.10, .05, .025), .08), clay.clay("pupil", (.004, .004, .004), .08)]; ks = a[1].split(","); H = .27; W = .25
for i, k in enumerate(ks):
    d = np.load(f"/root/work/wideopen/people/cache/head{k}.npz")
    for j, r in enumerate((0, .62, 1.45)):
        clay.mesh("h", d["v0"], d["f0"], d["k0"], m, loc=(j * W, 0, -i * H)).rotation_euler = (0, 0, -r)
clay.light((50, 215), .40); look.setup((int(px * 3 * W / H), px * len(ks)), 32); c = look.camera(); w = 3 * W; clay.cam_at(c, (W, 4.0, -(len(ks) - 1) * H / 2 + .015), (W, 0, -(len(ks) - 1) * H / 2 + .015), 2 * np.degrees(np.arctan((w if w > H * len(ks) else H * len(ks)) / 2 / 4.0))); look.shoot(a[0])
