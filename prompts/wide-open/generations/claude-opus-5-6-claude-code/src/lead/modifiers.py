"""What costs memory and time in a part, without rendering: tools/b light lead/modifiers.py -- <part> <first> <last>   (part = room, space, time, worlds, eye)
Lists objects with modifiers, instancers, lamps made of glowing surfaces, moving things and the number of points after evaluation."""
import sys, time, collections
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts
a = look.args(); part, f0, f1 = a[0], int(a[1]), int(a[2]); look.empty(); look.RANGE = (f0, f1); p = parts.get(part, "scene"); S = p.build("rough"); p.animate(S, f0, f1); m0 = look.memory("VmRSS")
bpy.context.scene.frame_set(f0); d = bpy.context.evaluated_depsgraph_get(); print(f"GB before {m0:.2f}, after evaluation {look.memory('VmRSS'):.2f}")
g = collections.defaultdict(lambda: [0, 0, 0, 0, 0, collections.Counter()])
for o in bpy.context.scene.objects:
    k = o.name.split("_")[0]; r = g[k]; r[0] += 1
    for m in o.modifiers:
        r[5][m.type + (f"{m.levels}/{m.render_levels}" if m.type == "SUBSURF" else "")] += 1
    if o.type in ("MESH", "CURVES", "POINTCLOUD"):
        e = o.evaluated_get(d).data; n = len(e.vertices) if o.type == "MESH" else len(e.points) if hasattr(e, "points") else 0; r[1] += n
        if o.type == "MESH" and e.shape_keys: r[3] += 1
        if o.type == "MESH" and o.data.shape_keys: r[4] += len(o.data.shape_keys.key_blocks) * len(o.data.vertices)
inst = collections.Counter()
for i in d.object_instances:
    if i.is_instance: inst[i.parent.name.split("_")[0] if i.parent else "?"] += 1
for k, r in sorted(g.items(), key=lambda x: -x[1][1]):
    print(f"{k:14s} objects {r[0]:5d}  points {r[1]/1e6:6.2f} M  shape-key points {r[4]/1e6:6.1f} M  copies {inst.get(k, 0):7d}  {dict(r[5])}")
glow = [m.name for m in bpy.data.materials if m.use_nodes and m.users and m.cycles.emission_sampling != "NONE" and any(n.type == "EMISSION" or (n.type == "BSDF_PRINCIPLED" and (n.inputs["Emission Strength"].is_linked or n.inputs["Emission Strength"].default_value > 0)) for n in m.node_tree.nodes)]
print("glowing materials that count as lamps:", len(glow), glow[:60]); print("motion blur on instances off for:", sum(1 for o in bpy.context.scene.objects if not o.cycles.use_motion_blur), "objects")
