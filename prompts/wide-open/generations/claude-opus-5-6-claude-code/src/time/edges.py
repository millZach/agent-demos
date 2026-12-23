"""Is a piece really not there outside its time (scene.WHEN)? A run that touches a piece loads it for all its frames, so just outside its time it must have no size (or be behind us and shade nothing) and its lamps must be dark.
  nice -n 10 blender -b --factory-startup -t 4 -P time/edges.py -- <piece[,piece]> <own frame> <own frame> ...       processor only, no picture
Prints per frame: what is larger than 2 mm (number of copies, largest size, nearest distance, how many of them lie in the picture), and the lamps that shine."""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time", "/root/work/wideopen"]
import numpy as np, bpy, math
import look, tm_path
a = look.args(); P = a[0].split(","); F = [int(x) for x in a[1:]]; look.empty(); look.RANGE = (min(F), max(F)); import scene
S = scene.build("rough", P); s = bpy.context.scene
for f in F: scene.animate(S, f, f, cam=False)
print(f"built {P}, memory {look.memory():.1f} GB", flush=True)
for f in F:
    s.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); e = tm_path.path(f / 60); M = np.linalg.inv(np.array(e["m"], float)); tx = math.tan(math.radians(e["hfov"] / 2)); R = {}; L = {}; box = {}
    for i in d.object_instances:
        o = i.object
        if o.type == "LIGHT":
            if o.data.energy > 0: L[o.name] = round(o.data.energy, 1)
            continue
        if o.type != "MESH" or not i.show_self or o.name.startswith("time_star"): continue
        k = o.data.as_pointer()
        if k not in box:
            n = len(o.data.vertices)
            if n: v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); box[k] = (v.min(0), v.max(0))
            else: box[k] = None
        if box[k] is None: continue
        lo, hi = box[k]; C = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float) @ np.array(i.matrix_world, float).T; size = float(np.linalg.norm(C[7] - C[0])); C = C @ M.T; z = -C[:, 2]; key = (i.parent.name if i.is_instance and i.parent else o.name).rstrip("0123456789"); r = R.setdefault(key, [0, 0.0, 1e9, 0])
        if size < .002: continue
        front = z > .01; seen = front.any() and (C[front, 0] / z[front]).min() < tx and (C[front, 0] / z[front]).max() > -tx and (C[front, 1] / z[front]).min() < tx * .5625 and (C[front, 1] / z[front]).max() > -tx * .5625
        r[0] += 1; r[1] = max(r[1], size); r[2] = min(r[2], float(np.linalg.norm(C[:, :3], axis=1).min())); r[3] += bool(seen)
    print(f"--- own {f}: lamps", L); [print(f"    {k}: {r[0]} copies, largest {r[1]:.2f} m, nearest corner {r[2]:.1f} m, in the picture {r[3]}") for k, r in sorted(R.items()) if r[0]]
    sys.stdout.flush()
