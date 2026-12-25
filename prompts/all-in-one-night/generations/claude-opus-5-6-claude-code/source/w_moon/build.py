"""the moon, built from nothing. blender -b --factory-startup -P build.py -- --parts ground,suit,props --out world.blend"""
import sys, os, time; sys.path.insert(0, "/root/work/christmas/w_moon"); from base import *
import importlib; T0 = time.time(); a = args(parts="ground,rocks,sky,suit,tree,props", out="world.blend"); s = clean(); W = coll("WORLD"); P = a["parts"].split(",")
if "sky" in P:
    import sky; sky.sky(W); sky.sun(W)
if "ground" in P:
    import ground; reg = ground.ground(W)
    if "rocks" in P: ground.rocks(W, reg)
if "suit" in P: import suit; suit.suit(W)
if "tree" in P: import fir; fir.fir(W)
if "props" in P: import props; props.props(W)
for o in list(W.all_objects):
    if o.name.startswith(("rock ", "grain ")): o.location = (0, 0, 0)
tri = sum(sum(len(p.vertices) - 2 for p in m.polygons) if len(m.polygons) < 300000 else 2 * len(m.polygons) for m in bpy.data.meshes if m.users); print("triangles", tri, "lamps", len(bpy.data.lights), "objects", len(W.all_objects))
f = HERE + a["out"]; bpy.ops.file.pack_all(); print("not packed:", [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file]); bpy.ops.wm.save_as_mainfile(filepath=f + ".new.blend", compress=False); os.replace(f + ".new.blend", f); print("SAVED", f, round(time.time() - T0, 1), "s")
