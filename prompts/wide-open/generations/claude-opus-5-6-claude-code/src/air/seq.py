"""A short run of my stand-in room, to see movement and flicker. tools/b light air/seq.py -- start_s frames WxH spp tag"""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, look, eyes, stand, api, parts
a = look.args(); starts = [int(float(x) * 60) for x in a[0].split(",")]; f0 = min(starts); n = int(a[1]); res = tuple(int(x) for x in a[2].split("x")); tag = a[4]; look.RANGE = (f0, max(starts) + n); look.empty(); stand.build(3.6); look.setup(res, int(a[3])); cam = look.camera(); h = api.load()
if max(starts) >= 414: api.infect([o for o in bpy.data.objects if o.name.startswith("stand") and o.type == "MESH" and "river" not in o.name and "jungle" not in o.name])
for f in [s + i for s in starts for i in range(n)]:
    t = f / 60; look.aim(cam, eyes.eye(t)); api.set_time(h, t); parts.get("river").light(None, f, f); bpy.context.scene.cycles.seed = f; bpy.context.scene.frame_set(f); look.shoot(f"out/air/{tag}/{f:04d}.jpg")
