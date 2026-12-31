"""Globe -> the pictures for the big sign (18 x 10.125 m), linear, a white cloud in full sun is about .8.
./W -p -m 2 -t 1 src/pixel/sign.py   -> cache/pixel/earth_7200x4050.exr, earth_1800x1012.exr
./W -p -m 2 -t 1 src/pixel/sign.py globe_coast.npy new_   from another globe, all names with new_ in front (to be exchanged in one go afterwards)"""
import os
import sys

import numpy as np

sys.path.insert(0, "/root/worlds/src")
from cosmos.exr import write

DIR = "/root/worlds/cache/pixel/"
src, pre = (sys.argv[1:] + ["", ""])[:2] if len(sys.argv) > 2 else ("globe_keep.npy", "")
#                                  # 400 points per metre, the globe that hangs on the sign
a = np.load(DIR + src).astype(np.float32)
f = int(round(a.shape[0] / 2640))                        # -> 400 points per metre
if f > 1:
    a = a.reshape(2640, f, 2640, f, 3).mean((1, 3))
W, H = 7200, 4050
im = np.zeros((H, W, 4), np.float16)
im[..., 3] = 1
cy = int(round((10.125 / 2 - .08 * 10.125) * 400))
y0, x0 = cy - 1320, W // 2 - 1320
c = max(0, -y0)
im[y0 + c:y0 + 2640, x0:x0 + 2640, :3] = a[c:]
write(DIR + pre + "earth_7200x4050.exr", im)
s = im[1:4049].astype(np.float32).reshape(1012, 4, 1800, 4, 4).mean((1, 3))
write(DIR + pre + "earth_1800x1012.exr", s)
# the lamps as our film sees them close by: round our LED they carry the finer clouds of the near picture, so that the dots melt into the same clouds
led = s[..., :3].astype(np.float32).copy()
if os.path.exists(DIR + "near_led.npz"):
    z = np.load(DIR + "near_led.npz")
    q, (j0, i0) = z["led"], z["at"]
    h, k = q.shape[:2]
    e = lambda n, w: (lambda v: v * v * (3 - 2 * v))(np.clip((np.minimum(np.arange(n), np.arange(n)[::-1]) + .5) / w, 0, 1))
    m = (e(h, 10)[:, None] * e(k, 12)[None])[..., None]
    led[j0:j0 + h, i0:i0 + k] = led[j0:j0 + h, i0:i0 + k] * (1 - m) + q * m
np.save(DIR + pre + "led.npy", led)
write(DIR + pre + "dots.exr", np.concatenate([led, np.ones(led.shape[:2] + (1,), np.float32)], -1))
print("sign pictures written, mean", im[..., :3].astype(np.float32).mean((0, 1)))

# the same light for scene.py: the film needs 382 points per metre at 36.6 s
g = np.load(DIR + src)
write(DIR + pre + "globe.exr", np.concatenate([g, np.ones(g.shape[:2] + (1,), g.dtype)], -1))
