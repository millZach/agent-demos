"""look at one world through its glass with the real film camera and film light.
WHO=christmas LIGHT=1 gpu blender -b --factory-startup -t 8 --python-exit-code 3 -P /root/work/christmas/common/preview.py -- --world ice --blend world.blend --at 0.2,1.2,2.4 --w 1280 --samples 64 --out look
writes look_0072.png ... ; --at is film seconds"""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
a = args(world="ice", blend="world.blend", at="1.2", w="1280", samples="64", out="look", blur="0"); s = clean(); k = WORLDS.index(a["world"]); fr = [round(float(x) * FPS) for x in a["at"].split(",")]
film_camera(s, int(a["w"]), int(a["w"]) * 9 // 16, sorted({f + d for f in fr for d in (-1, 0, 1)})); moonlight(s); place_world(k, os.path.abspath(a["blend"]), s.collection); cycles(s, int(a["samples"]), a["blur"] == "1")
for f in fr: s.frame_set(f); s.render.filepath = os.path.abspath(f"{a['out']}_{f:04d}.png"); bpy.ops.render.render(write_still=True); print("WROTE", s.render.filepath, flush=True)
