"""which people and things are seen at which second and where they stand (compass, distance from the tree, height over the ground): blender -b -P src_s/who.py -- 18.3,19,..."""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); bpy.ops.wm.read_factory_settings(use_empty=True); import film, ground, folk, things, beasts
from mathutils import Vector
seen = {}
for t in [float(x) for x in sys.argv[sys.argv.index("--") + 1].split(",")]:
    for m in (folk, things, beasts):
        try: m.film(t)
        except Exception as e: print("trouble", m.__name__, t, repr(e)[:200])
    bpy.context.view_layer.update(); vis = {o.name for o in bpy.context.view_layer.objects if o.visible_get() and not o.hide_render}
    for c in bpy.data.collections:
        if c.hide_render: vis -= {o.name for o in c.all_objects}
    for o in bpy.data.objects:
        if o.name not in vis or o.type == "EMPTY": continue
        r = o
        while r.parent: r = r.parent
        b = np.array([list(o.matrix_world @ Vector(q)) for q in o.bound_box]); c = b.mean(0); k = (r.name, o.name); az, d = math.degrees(math.atan2(c[0], c[1])) % 360, math.hypot(c[0], c[1]); seen.setdefault(k, []).append((t, round(az), round(d, 1), round(float(b[:, 2].min() - ground.height(c[0], c[1])), 2), round(float((b.max(0) - b.min(0)).max()), 1)))
for k, v in sorted(seen.items(), key=lambda q: (q[1][0][0], q[0])): print("WHO", k[0], "/", k[1], "|", "; ".join(f"{a:g}s az{b} r{c} z{d} size{e}" for a, b, c, d, e in v[:3]), f"({len(v)} of the times)")
