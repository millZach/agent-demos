import sys; sys.path[:0] = ["/root/work/wideopen/eye"]
import bpy, pinch, numpy as np, time
p = "/root/work/wideopen/assets/face_us.blend"
with bpy.data.libraries.load(p) as (a, b):
    b.objects = [n for n in a.objects if n.endswith("shirt")]
o = b.objects[0]; bpy.context.scene.collection.objects.link(o); print(o.name, len(o.data.vertices), len(o.data.polygons), [x.name for x in o.data.attributes], "smooth", all(q.use_smooth for q in o.data.polygons), "mods", [m.type for m in o.modifiers], "box", [tuple(round(c, 3) for c in v) for v in (o.bound_box[0], o.bound_box[6])])
t = time.time(); pinch.mend(o); print("%.1f s" % (time.time() - t), len(o.data.vertices), len(o.data.polygons), [x.name for x in o.data.attributes], "smooth", all(q.use_smooth for q in o.data.polygons), len(o.data.materials), "valid", not o.data.validate())
