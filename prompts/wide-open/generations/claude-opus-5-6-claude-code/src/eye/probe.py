"""tools/b light eye/probe.py      Shape of the shirt and throat that come with our face, in the head's space (mm). About 1 GB."""
import sys, os
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/eye"]
import bpy, look, parts, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
look.empty(); fa = parts.get("face"); h = fa.load("final", who="us"); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
print("ROOT", [tuple(round(v, 3) for v in r) for r in h["root"].matrix_world])
for k, o in h["o"].items():
    print("OBJ", k, o.type, len(o.data.vertices) if o.type == "MESH" else "", "mw-identity" if (o.matrix_world - h["root"].matrix_world).to_3x3().row[0].length < 1e-5 else "moved", [m.name for m in getattr(o.data, "materials", [])] if o.data else "", [a.name for a in o.data.attributes][:12] if o.type == "MESH" else "")
for k in ("shirt", "skin"):
    o = h["o"][k]; b = BVHTree.FromObject(o, dg); print("FRONT of", k, "  rows z, columns x 0 10 .. 120 (and -40)")
    for z in range(-90, -260, -10):
        row = []
        for x in list(range(0, 130, 10)) + [-40]:
            r = b.ray_cast(Vector((x / 1000, .4, z / 1000)), Vector((0, -1, 0))); row.append(f"{r[0].y * 1000:5.0f}" if r[0] else "    .")
        print("Z", z, *row)
m = h["o"]["shirt"].data.materials[0]
for n in m.node_tree.nodes: print("NODE", n.bl_idname, n.name, [round(v, 3) if isinstance(v, float) else tuple(round(q, 3) for q in v) for v in [i.default_value for i in n.inputs if hasattr(i, "default_value") and not isinstance(i.default_value, str)][:3] if isinstance(v, float) or hasattr(v, "__len__")])
