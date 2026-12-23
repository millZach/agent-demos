"""Does he load and move without an error? No picture, no graphics card.   bash face/try 3490,3540   (or: 3980,4000 / 234,280)"""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src"]
import bpy, look, parts
a = look.args(); f0, f1 = (int(x) for x in a[0].split(",")); look.RANGE = (f0, f1); look.empty(); s = look.setup((320, 180), 1); t = time.time(); face = parts.get("face"); h = face.load("final", who="stranger"); print(f"load {time.time() - t:.1f} s"); t = time.time(); parts.get("river").light(None, f0, f1)
if 58.1 < f1 / 60:
    parts.get("air").infect([o for o in s.objects if o.type == "MESH"])
face.animate(h, f0, f1); print(f"animate {time.time() - t:.1f} s")
for f in (f0, (f0 + f1) // 2, f1):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); b = h["body"]["late" if f / 60 > 45 else "sit"]; m = b["o"]["shirt"].data.materials[0].node_tree.nodes; print(f, "heart", round(m["Heart"].outputs[0].default_value, 3) if "Heart" in m else None, "lamp", [round(x, 3) for x in b["heart"]["lamp"].location] if "heart" in b else None, "face.chest", [round(float(x), 3) for x in face.chest(f / 60)] if f / 60 > 45 else None, "shirt", len(b["o"]["shirt"].evaluated_get(dg).data.vertices))
for n in ("river_up", "river_ripple"):
    c = bpy.data.objects[n].light_linking.receiver_collection; print(n, "leaves out", [(o.name, k.light_linking.link_state) for o, k in zip(c.objects, c.collection_objects)][:20] if c else None)
import numpy as np
if f1 / 60 > 58:                                                              # is the light of the heart on the cloth?
    s.frame_set(f0); dg = bpy.context.evaluated_depsgraph_get(); e = h["body"]["late"]["o"]["shirt"].evaluated_get(dg).data; V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", V); V = V.reshape(-1, 3); print("nearest cloth to face.chest", round(float(np.linalg.norm(V - np.array(face.chest(f0 / 60)), axis=1).min()) * 1000), "mm")
    import mathutils
    for t in (58.6, 59.2, 60.0, 61.2, 62.4, 62.9):
        f = round(t * 60)
        if f0 <= f <= f1:
            s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = h["body"]["late"]["o"]["shirt"].evaluated_get(dg); a, b = (mathutils.Vector(np.array(face.chest(t, o)).tolist()) for o in (0., .5)); hit = e.ray_cast(b, (a - b).normalized()); print(t, "front of the cloth is", round((hit[1] - a).length * 1000) if hit[0] else None, "mm in front of the heart")
print("TRY FINE")
