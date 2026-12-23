"""tools/b light people/poseshot.py -- out.jpg t t ...   clay bodies seen by our own eyes, in one sheet"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import bpy, numpy as np, look, eyes, clay
a = look.args(); ts = [float(x) for x in a[1:]]; look.empty(); cols = {2: (.40, .12, .07), 3: (.66, .59, .46), 4: (.09, .15, .26), 5: (.75, .72, .66), 6: (.50, .27, .08), 7: (.25, .33, .23), 8: (.21, .29, .37), 9: (.05, .08, .16)}; m = {k: clay.clay(f"c{k}", c, .7) for k, c in cols.items()}; clay.light((55, 200), .7); bpy.ops.mesh.primitive_plane_add(size=16); bpy.context.object.data.materials.append(clay.clay("floor", (.22, .15, .10))); look.setup((800, 450), 16); c = look.camera(); old = []
for t in ts:
    for o in old:
        bpy.data.objects.remove(o)
    d = np.load(f"/root/work/wideopen/people/cache/pose_{t:g}.npz"); old = [clay.mesh("b", d[f"v{i}"], d[f"f{i}"], None, [m[k]]) for i, k in enumerate((2, 3, 4, 5, 6, 7, 8, 9))]; look.aim(c, dict(m=eyes.eye(t)["m"], hfov=eyes.eye(t)["hfov"])); look.shoot(f"{a[0][:-4]}_{t:g}.jpg")
