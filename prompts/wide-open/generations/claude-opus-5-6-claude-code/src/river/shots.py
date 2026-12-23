"""Pictures of the outside through our eyes.   tools/b light river/shots.py -- 0,3.35,12.1 [--res 960x540] [--spp 32] [--tag a] [--nostage] [--load] [--yaw 20 --pitch 3 --hfov 62]
A time can carry its own view: 5.9@-21/3/40 = yaw -21, pitch 3, 40 degrees wide."""
import argparse, os, sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/river"]
import bpy
import numpy as np
import look, eyes, api, stage
p = argparse.ArgumentParser(); p.add_argument("times"); p.add_argument("--res", default="960x540"); p.add_argument("--spp", type=int, default=32); p.add_argument("--tag", default="v"); p.add_argument("--nostage", action="store_true"); p.add_argument("--empty", action="store_true", help="room without people")
p.add_argument("--load", action="store_true"); p.add_argument("--blur", action="store_true"); p.add_argument("--q", default="final"); p.add_argument("--exp", type=float, default=0); p.add_argument("--from", dest="src", default="0,.05,.82")
a = p.parse_args(look.args()); look.empty(); look.setup(tuple(int(x) for x in a.res.split("x")), a.spp, blur=a.blur); bpy.context.scene.view_settings.exposure = a.exp
if not a.nostage:
    stage.build(not a.empty)
t0 = time.time(); h = api.load(a.q) if a.load else None; cam = look.camera(); print(f"loaded {time.time() - t0:.1f} s")
for t in a.times.split(","):
    t, _, v = t.partition("@"); t = float(t); f = round(t * 60); t0 = time.time(); api.light(h, f, f); t1 = time.time()
    if h:
        api.animate(h, f, f)
    e = eyes.eye(t); name = f"{a.tag}_{t:05.2f}"
    if v:
        yw, pt, fv = (float(x) for x in v.split("/")); e["m"] = eyes.matrix(np.array([float(x) for x in a.src.split(",")]), yw, pt); e["hfov"] = fv; e["focus"] = 40; e["fstop"] = 8; name += f"_{yw:.0f}"
    look.aim(cam, e); print(f"light {t1 - t0:.2f} s, animate {time.time() - t1:.2f} s"); look.shoot(f"look/river/{name}.jpg", f)
