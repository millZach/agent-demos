"""Do hair and teeth sit on the heads? Processor only: distance between the middle of each head and of its hair and teeth, with or without air (ONLY=...)."""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, parts
fs = [int(x) for x in look.args()[0].split(",")]; look.empty(); look.RANGE = (min(fs), max(fs)); r = parts.get("room", "scene"); S = r.build("rough")
for f in fs: r.animate(S, f - 1, f + 1)
for f in fs:
    bpy.context.scene.frame_set(f)
    if hasattr(r, "update"): r.update(S, f)
    d = bpy.context.evaluated_depsgraph_get(); mid = {}
    for o in bpy.data.objects:
        if o.name.startswith("people") and o.type in ("MESH", "CURVES", "CURVE") and any(w in o.name.lower() for w in ("face", "head", "hair", "teeth", "tooth")):
            e = o.evaluated_get(d); b = [e.matrix_world @ __import__("mathutils").Vector(q) for q in e.bound_box]; mid[o.name] = np.mean([list(q) for q in b], 0).round(3).tolist()
    print("HEADS", f, dict(sorted(mid.items())), flush=True)
