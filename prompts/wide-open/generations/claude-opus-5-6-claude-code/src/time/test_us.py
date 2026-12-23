"""tools/b light time/test_us.py -- us_0t.npz name        a few figures side by side, whole and close"""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time"]
import look, tm_sky, tm_us, tm_path, eyes, math, numpy as np
from tm_nodes import *
a = look.args(); look.empty(); tm_sky.world(); L = tm_sky.lights(); d = np.load(f"{look.HERE}/assets/time/{a[0]}"); names = sorted({k[:-2] for k in d})[:8]; m = tm_us.person()
for i, n in enumerate(names):
    o = obj(n, mesh(n, d[n + "_v"], d[n + "_f"], m, {"reg": tm_us.regions(d[n + "_v"], d[n + "_c"])})); o.location = (i * 1.25, 0, 0); o["u"] = i / (len(names) - 1); o["wave"] = .05; o["rnd"] = 0.0
tm_sky.animate(L, 2320, 2320); s = look.setup((1500, 640), 48); s.frame_set(2320); cam = look.camera(); n = len(names); back = tm_sky.lamp("AREA", "b", (n * .6, -4, 4), (n * .6, 0, 1), 500, (1, .66, .34), 3.0); tm_sky.lamp("AREA", "c", (n * .6, 4, 3.5), (n * .6, 0, 1), 260, (1, .85, .7), 3.0)
def view(p, to, fov, nm):
    e = np.array(to) - p; look.aim(cam, dict(m=eyes.matrix(np.array(p, float), math.degrees(math.atan2(e[0], e[1])), math.degrees(math.atan2(e[2], math.hypot(e[0], e[1])))), hfov=fov, focus=None)); look.shoot(f"look/time/{a[1]}_{nm}.jpg")
view(((n - 1) * .625, 5.2, 1.5), ((n - 1) * .625, 0, .9), 74, "row")
for i, z in ((min(3, n - 1), 1.62), (n - 1, 1.5)): view((i * 1.25 + .3, 1.6, z + .1), (i * 1.25, 0, z - .15), 50, f"near{i}")
