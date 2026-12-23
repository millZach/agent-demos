"""What is that thing?  Casts rays from our eyes in a small window of directions and names what they hit.
  tools/b light river/what.py -- 201 -25.3 -1.3 1.6        frame, degrees right of ahead, degrees up, half width of the window"""
import math, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/river"]
import bpy, mathutils
import look, parts
f, az, el, w = (float(x) for x in look.args()[:4]); f = int(f); look.empty(); look.RANGE = (f, f + 1); r = parts.get("river"); h = r.load("final"); r.animate(h, f, f + 1); m = parts.get("maloca"); k = m.load("final", parts=("roof", "frame", "mats", "things", "growth")); m.animate(k, f, f + 1)
s = bpy.context.scene; s.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); hit = {}
for i in range(-40, 41):
    for j in range(-40, 41):
        a, e = math.radians(az + w * i / 40), math.radians(el + w * j / 40); v = mathutils.Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))); ok, p, n, _, o, _ = s.ray_cast(d, mathutils.Vector((0, .045, .826)), v)
        if ok:
            q = hit.setdefault(o.name, [0, 1e9, None, []]); q[0] += 1; q[3].append((round(math.degrees(a), 2), round(math.degrees(e), 2)))
            if (p - v * 0).length < q[1]:
                q[1], q[2] = p.length, tuple(round(c, 2) for c in p)
for n, q in sorted(hit.items(), key=lambda t: t[1][1]):
    print(f"HIT {n}: {q[0]} rays, nearest {q[1]:.2f} m at {q[2]}, around {q[3][len(q[3]) // 2]}")
