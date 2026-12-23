"""What one of the people costs in memory: tools/b light worlds/memfolk.py"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, parts, numpy as np
m = lambda s: print(f"STEP {s}: {look.memory('VmRSS') * 1024:.0f} MB", flush=True)
look.empty(); bpy.context.scene.world = bpy.data.worlds.new("w"); s = look.setup((640, 360), 4); cam = look.camera(); cam.location = (0, 4, 1.0); cam.rotation_mode = "XYZ"; cam.rotation_euler = (1.5708, 0, 3.1416); s.render.filepath = "/tmp/worlds_mf.jpg"
bpy.ops.mesh.primitive_plane_add(size=20); m("empty"); bpy.ops.render.render(write_still=True); m("empty rendered"); F = parts.get("folk"); col = s.collection; l = bpy.data.lights.new("s", "SUN"); l.energy = 4; lo = bpy.data.objects.new("s", l); col.objects.link(lo); lo.rotation_euler = (.8, .3, 2.6); s.world.color = (.4, .5, .7)
import os; os.makedirs("/root/work/wideopen/look/worlds/far", exist_ok=True)
for i, k in enumerate(("jump", "wave", "open")):
    o = F.person(f"q{i}", col, i, kind=k); o.location = (i - 1, 0, 0); F.person_keys(o, np.arange(0, 100), np.arange(0, 100) / 60, 0); m(f"{k} loaded"); s.frame_set(10); bpy.ops.render.render(write_still=True); m(f"{k} rendered")
s.render.filepath = "/root/work/wideopen/look/worlds/far/a.jpg"; s.render.resolution_x, s.render.resolution_y, s.cycles.samples = 1280, 720, 64; bpy.ops.render.render(write_still=True)
import far; far.lighten(list(col.objects)); m("lightened"); [F.person_keys(q, np.arange(0, 100), np.arange(0, 100) / 60, 0) for q in col.objects if q.name in ("q0", "q1", "q2")]; s.render.filepath = "/root/work/wideopen/look/worlds/far/b.jpg"; s.render.resolution_x, s.render.resolution_y, s.cycles.samples = 1280, 720, 64; bpy.ops.render.render(write_still=True); m("lightened rendered")
h = [c for c in o.children if c.type == "CURVES"][0]; print("hair points", len(h.data.points), "attributes", [(a.name, a.data_type, a.domain) for a in h.data.attributes]); print("mesh attributes", [(a.name, a.data_type, a.domain) for a in o.data.attributes], "keys", len(o.data.shape_keys.key_blocks))
bpy.ops.render.render(write_still=True); m("not persistent")
