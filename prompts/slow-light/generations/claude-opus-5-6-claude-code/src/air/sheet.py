"""One sheet per small animal, close, in the film's sun and sky. Inside Blender:
  python tools/blend.py --need-gb 1.0 --who air air/sheet.py -- NAME kind[,kind] [clay=1] [w=640] [n=32] [only=0,2]
kind: flyer, hopper, walker, gnat. Pictures look/air/_NAME_kind_0.jpg ...; put together on the laptop with  python air/sheet.py NAME kind[,kind]"""
import math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "land"), str(ROOT / "air")]
import numpy as np
#          pose, height above the clay, (turn of the camera round it, degrees from its right side; how high it looks from, degrees; metres away), lens, what it looks at (y, z)
V = dict(
    flyer=[(dict(ph=.05, amp=1, t=1), .16, (0, 4, .62), 50, (-.015, 0)), (dict(ph=.62, amp=1, t=1), .16, (52, 16, .62), 50, (0, 0)), (dict(ph=.30, amp=1, t=2), .20, (-150, 38, .75), 50, (-.02, -.05)),
           (dict(fold=1, t=1), 0, (0, 6, .42), 50, (-.025, .024)), (dict(fold=1, t=1, look=.3), 0, (48, 22, .42), 50, (-.015, .022)), (dict(fold=1, t=1), 0, (28, 8, .16), 50, (.045, .038))],
    hopper=[(dict(t=1), 0, (0, 5, .46), 50, (-.03, .034)), (dict(t=1, look=-.2), 0, (50, 18, .46), 50, (-.02, .034)), (dict(t=1), 0, (30, 6, .19), 50, (.03, .046)), (dict(leap=1, t=1), .10, (0, 4, .50), 50, (-.03, .02)), (dict(t=2, look=.4), 0, (-140, 32, .55), 50, (-.03, .025)), (dict(crouch=1, t=3), 0, (100, 10, .42), 50, (0, .03))],
    walker=[(dict(ph=.1, t=1), 0, (0, 6, .17), 50, (0, .006)), (dict(ph=.35, t=2), 0, (52, 26, .17), 50, (0, .005)), (dict(ph=.6, t=3), 0, (-120, 55, .19), 50, (0, .004))],
    gnat=[(dict(ph=.1, t=1), 0, (0, 8, .115), 50, (0, .006)), (dict(ph=.35, t=2), 0, (50, 26, .115), 50, (0, .006)), (dict(ph=.6, t=3), 0, (-120, 50, .12), 50, (0, .005))])
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]; K = dict(clay="0", w="640", n="32", only="") | dict(a.split("=", 1) for a in args if "=" in a); pos = [a for a in args if "=" not in a]; name, kinds = pos[0], pos[1].split(",")
try: import bpy
except ImportError:
    from PIL import Image
    for kind in kinds:
        P = [Image.open(ROOT / "look" / "air" / f"_{name}_{kind}_{i}.jpg") for i in range(len(V[kind]))]; w, h = P[0].size; c = 3; r = -(-len(P) // c); S = Image.new("RGB", (w * c, h * r)); [S.paste(p, (i % c * w, i // c * h)) for i, p in enumerate(P)]; S.save(ROOT / "look" / "air" / f"{name}_{kind}.jpg", quality=92); print(f"look/air/{name}_{kind}.jpg", S.size)
    sys.exit()
import look, water
import forms as F, beasts as B, api as A
sc = look.start(); look.sun(); look.sky(); water.stars(); look.ground(30, 0.0); sc.render.use_motion_blur = False; mat = A.body_material(); lm = A.light_material(); w, n = int(K["w"]), int(K["n"]); clay = K["clay"] == "1"
for kind in kinds:
    k = dict(flyer=B.FLYER, hopper=B.HOPPER, walker=B.WALKER, gnat=B.GNATS)[kind]; col, make = k.Cc.copy(), k.Pp.copy()
    if clay: col[:, :3] = .42; make[:] = (0, .8, 0)
    s = A.Skin(kind, k.F, len(k.V), mat); s.put("col", col, "FLOAT_COLOR"); s.put("make", make); s.put("pat", k.U * (0 if clay else 1)); s.put("rest", k.V)
    for i, (pose, up, (turn, high, d), lens, (ty, tz)) in enumerate(V[kind]):
        if K["only"] and str(i) not in K["only"].split(","): continue
        h = math.radians(35); M = np.array([[math.cos(h), math.sin(h), 0], [-math.sin(h), math.cos(h), 0], [0, 0, 1.0]]).T; at = np.array([0, 6.0, up]); world = lambda P: P @ M.T + at; P = world(k(1, **pose)[0]); s.points(P, 0 * P)
        a, e = math.radians(turn), math.radians(high); aim = world(np.array([0, ty, tz])); eye = aim + d * (M @ np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])); L, wd, lc = k.lines(1, **pose); L = world(L[0]); X, lit, dim = A.Air.ribbon(None, L, wd, np.repeat(lc[:, None], L.shape[1], 1), eye, 36 / lens / w); ln = A.Skin("lines", A.strips(len(L), L.shape[1]), len(X), lm, shadow=False, diffuse=False, glossy=False, transmission=False, raycast=False); ln.put("pat", np.tile(np.array([[-1, 0, 0], [1, 0, 0]], "f4"), (len(X) // 2, 1))); ln.put("lit", lit, "FLOAT_COLOR"); ln.put("dim", dim, "FLOAT_COLOR"); ln.points(X, 0 * X)
        c = look.camera(tuple(eye), tuple(aim), lens); c.data.sensor_width = 36; c.data.clip_start = .01; look.shoot(f"look/air/_{name}_{kind}_{i}.jpg", w, int(w * .75), n); bpy.data.objects.remove(ln.o)
    bpy.data.objects.remove(s.o)
