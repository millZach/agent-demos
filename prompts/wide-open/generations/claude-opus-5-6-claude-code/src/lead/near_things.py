"""What is nearest to our eyes in given film pictures: builds a part as the final does and asks Blender where every single copy is. Draws nothing.
  blender -b --factory-startup -t 8 -P lead/near_things.py -- time 2588,2589,2590 [metres 1.5]"""
import math, os, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np
import look, parts, film
x = look.args(); part_, F = x[0], [int(v) for v in x[1].split(",")]; far = float(x[2]) if len(x) > 2 else 1.5; look.empty()
own = {f: film.own(part_, f) for f in F}; look.RANGE = (math.floor(min(own.values())), math.ceil(max(own.values()))); part = parts.get(part_, "scene"); S = part.build("final"); s = bpy.context.scene; look.SHOTS = sorted(own.values()); part.animate(S, *look.RANGE)
for f in F:
    w = film.rate(f)
    for d in (-.25, -.12, 0, .12, .25):
        u = own[f] + d * w; i = math.floor(u); s.frame_set(i, subframe=u - i); dg = bpy.context.evaluated_depsgraph_get(); cam = np.array(s.camera.evaluated_get(dg).matrix_world); R = cam[:3, :3] / np.linalg.norm(cam[:3, :3], axis=0); half = math.tan(s.camera.data.angle_x / 2); L = []
        for q in dg.object_instances:
            o = q.object
            if o.type != "MESH" or not q.show_self or (not q.is_instance and o.hide_render): continue
            m = np.array(q.matrix_world); bb = np.array(o.bound_box); c = (np.c_[bb, np.ones(8)] @ m.T)[:, :3]; mid = c.mean(0); r = np.linalg.norm(c - mid, axis=1).max(); v = (mid - cam[:3, 3]) @ R; D = np.linalg.norm(v)
            if r < 1.5 and D - r < far: L.append((D - r, D, r, v, o.name, q.persistent_id[0] if q.is_instance else -1, q.parent.name if q.is_instance and q.parent else ""))
        L.sort(key=lambda a: a[0]); print(f"SEE {f} {u:.3f}  " + " | ".join(f"{n}#{k} of {p}: {D:.2f} m, r {r:.2f} (right {v[0]:+.2f} up {v[1]:+.2f} ahead {-v[2]:+.2f})" for _, D, r, v, n, k, p in L[:5]), flush=True)
