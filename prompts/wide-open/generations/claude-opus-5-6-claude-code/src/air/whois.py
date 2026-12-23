"""Whose thing is at this point of the picture? Processor only.
ONLY=bloom,butterfly,air LOOSE=1 blender -b --factory-startup -t 4 -P air/whois.py -- 3960 3570 840,34 868,458     film frame, first frame of the run (what gets loaded), points in a 1280x720 picture"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, parts, eyes
a = look.args(); f, first = int(a[0]), int(a[1]); pts = [tuple(float(q) for q in x.split(",")) for x in a[2:]]; look.empty(); look.RANGE = (first, f); r = parts.get("room", "scene"); S = r.build("rough"); r.animate(S, f - 3, f + 1); bpy.context.scene.frame_set(f)
if hasattr(r, "update"): r.update(S, f)
e = eyes.eye(f / 60); M = np.linalg.inv(np.array(e["m"])); k = 640 / math.tan(math.radians(e["hfov"] / 2)); d = bpy.context.evaluated_depsgraph_get(); found = {i: [] for i in range(len(pts))}; cache = {}
for i in d.object_instances:
    o = i.object
    if o.type != "MESH": continue
    key = o.data.name + o.name
    if key not in cache:
        c = np.zeros(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", c); cache[key] = c.reshape(-1, 3)
    W = np.array(i.matrix_world); c = cache[key]
    if not len(c): continue
    w = c @ W[:3, :3].T + W[:3, 3]; v = w @ M[:3, :3].T + M[:3, 3]; ok = v[:, 2] < -.05
    if not ok.any(): continue
    x, y = 640 + k * v[ok, 0] / -v[ok, 2], 360 - k * v[ok, 1] / -v[ok, 2]
    for n, (px, py) in enumerate(pts):
        r_ = np.hypot(x - px, y - py)
        if r_.min() < 6 and np.ptp(x) < 60:
            found[n].append((round(float(r_.min()), 1), i.parent.name if i.parent else "", o.name, [m.material.name for m in o.material_slots if m.material][:2], "px wide", round(float(np.ptp(x)), 1), "m away", round(float(-v[ok, 2].mean()), 2)))
for n, p in enumerate(pts):
    print("WHO", p, *sorted(found[n], key=lambda q: q[0])[:6], sep="\n    ", flush=True)
