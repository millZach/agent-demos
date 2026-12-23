# blender -b --factory-startup -t 2 -P people/haircheck.py -- seat phase      is the cut hair really in the asset?
import bpy, sys, numpy as np
k, ph = sys.argv[-2:]; R = "/root/work/wideopen"; T = np.load(f"{R}/people/cache/trim_{k}_{ph}.npz"); H = np.load(f"{R}/people/cache/hair{k}.npz"); hs = float(np.load(f"{R}/people/cache/fullhead{k}.npz")["hs"])
with bpy.data.libraries.load(f"{R}/assets/people_{k}_{ph}.blend") as (a, b):
    b.objects = [n for n in a.objects if n.endswith("h_hair")]
o = b.objects[0]; n = len(o.data.points); P = np.empty(n * 3, np.float32); o.data.points.foreach_get("position", P); P = P.reshape(-1, 3)
print("CHECK", o.name, n, "points; far from the cut hair by at most", round(float(np.abs(P - T["s0"].reshape(-1, 3) * hs).max()) * 1000, 3), "mm; from the old hair", round(float(np.abs(P - H["s0"].reshape(-1, 3) * hs).max()) * 1000, 1), "mm; follow", "follow" in o.modifiers)
