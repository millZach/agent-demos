"""His head as the film shows it: real size (2560 wide), the film's camera, the light of the room, single frames far apart.
  tools/b light face/spots.py -- 3564,3676,3750 tag [spp] [scale]      -> look/face/spots_<tag>.jpg"""
import math, os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/face"]
import bpy, numpy as np, look, eyes, parts, api, manbody
a = look.args(); T = [int(x) for x in a[0].split(",")]; tag = a[1]; spp = int(a[2]) if len(a) > 2 else 48; k_ = float(a[3]) if len(a) > 3 else 1.; w = int(2560 * k_); look.RANGE = (min(T), max(T)); look.empty(); s = look.setup((w, w * 9 // 16), spp); cam = look.camera(); h = api.load("final", "stranger"); parts.get("river").light(None, min(T), max(T)); made = []; s.render.use_border = s.render.use_crop_to_border = True
for f in T:
    api.animate(h, f, f); look.key_camera(cam, eyes.eye, f, f)
for f in T:
    e = eyes.eye(f / 60); m = np.linalg.inv(np.array(e["m"], float)); p = m @ np.append(manbody.frame(f / 60)[:3, 3] - [0, 0, .02], 1); k = 1 / math.tan(math.radians(e["hfov"]) / 2) / 2; x, y = .5 + k * p[0] / -p[2], .5 + k * p[1] / -p[2] * 16 / 9; q = .17 * k / -p[2]
    if os.environ.get("SPOT"):                                                  # another place: x,y,half width at 1280 x 720, one for each frame, with a slash between
        z = [float(v) for v in os.environ["SPOT"].split("/")[T.index(f)].split(",")]; x, y, q = z[0] / 1280, 1 - z[1] / 720, z[2] / 1280
    s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = max(0, x - q), min(1, x + q), max(0, y - q * 16 / 9), min(1, y + q * 16 / 9); s.frame_set(f); o = f"{HERE}/out/face/strip/{tag}_{f}.jpg"; look.shoot(o); made.append(o)
open(f"{HERE}/out/face/strip/{tag}.txt", "w").write("\n".join(made)); os.system(f"cd {HERE}; py/bin/python face/spots_sheet.py {tag}"); print(f"memory {look.memory():.2f} GB")
