"""How he moves: his head in the film's camera, one small picture every few frames.   tools/b light face/strip.py -- 3500-3700:8 tag [width of a frame] [spp]
Only he and the light of the scene. Every picture is cut out round his head at the film's own scale and blur."""
import math, os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/face"]
import bpy, mathutils, numpy as np, look, eyes, parts, api, manbody
a = look.args(); r, st = a[0].split(":"); f0, f1 = (int(x) for x in r.split("-")); tag = a[1]; w = int(a[2]) if len(a) > 2 else 1280; spp = int(a[3]) if len(a) > 3 else 16; look.RANGE = (f0, f1); look.empty(); s = look.setup((w, w * 9 // 16), spp); cam = look.camera(); h = api.load("final", "stranger"); parts.get("river").light(None, f0, f1); api.animate(h, f0, f1); look.key_camera(cam, eyes.eye, f0, f1); made = []; s.render.use_border = s.render.use_crop_to_border = True
for f in range(f0, f1 + 1, int(st)):
    e = eyes.eye(f / 60); m = np.linalg.inv(np.array(e["m"], float)); p = m @ np.append(manbody.frame(f / 60)[:3, 3] - [0, 0, .03], 1); k = 1 / math.tan(math.radians(e["hfov"]) / 2) / 2; x, y = .5 + k * p[0] / -p[2], .5 + k * p[1] / -p[2] * 16 / 9; q = .19 * k / -p[2]
    if p[2] > -.1 or x < -q or x > 1 + q or y < -q or y > 1 + 2 * q:
        print(f, "out of the picture"); continue
    s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = max(0, x - q), min(1, x + q), max(0, y - q * 16 / 9), min(1, y + q * 16 / 9); s.frame_set(f); o = f"{HERE}/out/face/strip/{tag}_{f}.jpg"; look.shoot(o); made.append(o)
open(f"{HERE}/out/face/strip/{tag}.txt", "w").write("\n".join(made)); os.system(f"cd {HERE}; py/bin/python face/strip_sheet.py {tag}")
