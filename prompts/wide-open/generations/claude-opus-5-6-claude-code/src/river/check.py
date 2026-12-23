"""Quick proof that light() and load() work together, whatever age the asset has. No picture.  tools/b light river/check.py"""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/river"]
import bpy
import look, api, env
for order in ("load first", "light first"):
    look.empty(); bpy.context.scene.world = None
    if order == "load first":
        h = api.load("final"); api.light(h, 100, 130)
    else:
        api.light(None, 100, 130); h = api.load("final"); api.light(h, 100, 130)
    api.animate(h, 100, 130); api.light(h, 3600, 3630); api.animate(h, 3600, 3630); g = [t.name for t in bpy.data.node_groups]; e = bpy.data.node_groups["river_env"]; s = bpy.context.scene; v = []
    for f in (100, 130, 3600, 3630):
        s.frame_set(f); v.append(round(e.nodes["t"].outputs[0].default_value, 3))
    users = [m.name for m in bpy.data.materials if m.node_tree and any(n.type == "GROUP" and n.node_tree.name.startswith("river_env") and n.node_tree != e for n in m.node_tree.nodes)]
    print("CHECK", order, "groups", g, "clock", v, "want", [round(f / 60, 3) for f in (100, 130, 3600, 3630)], "materials on another clock:", users, "world", s.world.name)
    assert not users and all(abs(a - f / 60) < .01 for a, f in zip(v, (100, 130, 3600, 3630)))
print("CHECK ok")
