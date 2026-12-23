"""How much the limit for see-through layers changes a picture.   tools/b light time/tb.py -- <parts> <film frame> <limit> <limit> ...   -> out/tb/<limit>/<frame>.jpg"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time", "/root/work/wideopen"]
import os, time, bpy, look, film
a = look.args(); f = int(a[1]); u = film.own("time", f); look.empty(); look.RANGE = (math.floor(u), math.ceil(u)); import scene
S = scene.build("rough", a[0].split(",")); s = look.setup((1280, 720), 32); scene.animate(S, *look.RANGE); i = math.floor(u); s.frame_set(i, subframe=u - i); s.cycles.seed = f
for n in map(int, a[2:]):
    s.cycles.transparent_max_bounces = n; os.makedirs(f"{look.HERE}/out/tb/{n}", exist_ok=True); s.render.filepath = f"{look.HERE}/out/tb/{n}/{f:04d}.jpg"; t = time.time(); bpy.ops.render.render(write_still=True); print(f"limit {n}: {time.time() - t:.1f} s", flush=True)
