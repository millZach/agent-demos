"""What costs memory: loads the stranger for one late frame without some of his parts, renders small, says the peak.   tools/b light face/mem.py -- 58.5 nothing|nobody|nohead|nohair|all"""
import sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/face"]
import bpy
import look, eyes
a = look.args(); t = float(a[0]); w = a[1]; f = round(t * 60); n = next((int(x[1:]) for x in a if x[0] == "+"), 0); look.RANGE = (f, f + n); look.empty(); look.setup((480, 270), 4); cam = look.camera(); import api
if w != "nothing":
    h = api.load("final", "stranger"); api.animate(h, f, f + n)
    for o in list(bpy.data.objects):
        n = o.name
        if (w == "nobody" and n.startswith("face_man")) or (w == "nohead" and n.startswith("face_stranger") and o.type in ("MESH", "CURVES")) or (w == "nohair" and o.type == "CURVES") or (w == "skin" and not (n.startswith("face_stranger_skin") or o.type in ("EMPTY", "CAMERA", "ARMATURE"))):
            bpy.data.objects.remove(o)
    if "flat" in a:
        for o in bpy.data.objects:
            for m in list(o.modifiers):
                if m.type in ("SUBSURF", "SOLIDIFY"):
                    o.modifiers.remove(m)
    if "plain" in a:
        for m in bpy.data.materials:
            if m.name.startswith("face_man"):
                m.node_tree.nodes.clear(); n = m.node_tree.nodes; m.node_tree.links.new(n.new("ShaderNodeBsdfDiffuse").outputs[0], n.new("ShaderNodeOutputMaterial").inputs[0])
s = bpy.context.scene; W = bpy.data.worlds.new("w"); s.world = W; s.frame_set(f); look.aim(cam, eyes.eye(t)); m0 = look.memory(); look.shoot(f"out/mem/x_{w}.jpg"); print(f"MEM {w}: loaded {m0:.2f}, rendered {look.memory():.2f}")
