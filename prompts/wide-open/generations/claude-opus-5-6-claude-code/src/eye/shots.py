"""Pictures for looking:  tools/b light eye/shots.py -- <great|cup|pour> <t,t,...> <width> <spp> [q] [name]"""
import os, sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/eye"]
import look, bpy, scene
a = look.args(); which, ts, w, spp = a[0], [float(x) for x in a[1].split(",")], int(a[2]), int(a[3]); q = a[4] if len(a) > 4 else "final"; tag = a[5] if len(a) > 5 else which
t0 = time.time(); look.empty(); S = scene.build(q); look.setup((w, w * 9 // 16), spp); fr = [round(t * 60) for t in ts]
for f in fr:
    scene.animate(S, f, f)
print(f"LOADED {time.time() - t0:.1f} s, memory {look.memory():.1f} GB", flush=True)
for t, f in zip(ts, fr):
    if hasattr(scene, "update"):
        scene.update(S, f)
    look.shoot(f"look/eye/{tag}_{t:05.2f}.jpg", f)
