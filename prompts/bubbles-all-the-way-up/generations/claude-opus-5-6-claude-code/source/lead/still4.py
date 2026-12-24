"""The lit window in the hull. b lead/still4.py -- tag WxH spp [ex=1.2 d=22 lens=35 lamps=16 thick=3 roll=-7 aim=0,0 out=..]   lamps = how much brighter the cabin's lamps are than inside: the camera's eye is set for hard sunlight out here"""
import bpy, sys, time; bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, "./lead")
from world import *
a = sys.argv[sys.argv.index("--") + 1:]; tag = a[0]; W, H = map(int, a[1].split("x")); spp = int(a[2]); kw = dict(x.split("=") for x in a[3:]); num = lambda k, d: [float(q) for q in kw.get(k, str(d)).split(",")]; t0 = time.time()
sc = setup(W, H, spp, num("ex", 1.2)[0], bounces=16); giant(); hull, win, cabin, girl = [load(n) for n in ("hull", "window", "cabin", "girl")]
for o in cabin.all_objects:
    if o.type == "LIGHT": o.data.energy *= num("lamps", 16)[0]
import numpy as np
for n in ("girl_hair", "girl_wisps"): c = bpy.data.objects[n].data; q = np.empty(len(c.points), np.float32); c.points.foreach_get("radius", q); c.points.foreach_set("radius", q * num("thick", 3)[0])          # single hairs are far thinner than a pixel from here and would fade
x, z = num("aim", "0,0"); camera(VIEW * num("d", 22)[0] + Vector((x, 0, z)), (x, WALL_OUT, z), num("lens", 35)[0], roll=num("roll", -7)[0]); print(f"scene ready {time.time() - t0:.1f} s", flush=True)
if "crop" in kw: x0, x1, y0, y1 = num("crop", ""); r = sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1
shoot(kw.get("out", f"look/lead/s4_{tag}.jpg"))
