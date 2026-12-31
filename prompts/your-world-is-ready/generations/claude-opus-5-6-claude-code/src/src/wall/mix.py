"""The wall for the rough and the final film: real rooms (raw/<round>_real/wall), cards (raw/<round>_far/wall) and, between 21.2 and 21.45 s, both laid over each other, linear -> raw/<round>/wall/f#####.exr
    ./W -m 2 -t 2 src/wall/mix.py rough 18.75 23.45 30"""
import os
import shutil
import sys

import bpy
import numpy as np

from common import film
from wall import scene, tint
from wall.exr import exr

to, t0, t1, fps = sys.argv[sys.argv.index("--") + 1:]
R = f"/root/worlds/raw/{to}"
os.makedirs(f"{R}/wall", exist_ok=True)


def read(f):
    im = bpy.data.images.load(f)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.colorspace_settings.name = "Non-Color"                      # the numbers as they are
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1]
    bpy.data.images.remove(im)
    return a


missing, mixed, copied, lit = [], [], 0, 0
LIGHTS = os.path.exists(f"{R}_far/lights")                          # the cards were drawn with every repeated room in its own light (tint.py): then the real rooms get it too, the same in every place
every = film.FPS // int(fps)
for n in [n for n in range(round(float(t0) * film.FPS), round(float(t1) * film.FPS) + 1) if n % every == 0]:
    w = float(np.clip((n / film.FPS - scene.OVER[0]) / (scene.OVER[1] - scene.OVER[0]), 0, 1))
    w = w * w * (3 - 2 * w)
    a, b, c = (f"{R}{x}/wall/f{n:05d}.exr" for x in ("_real", "_far", ""))
    need = [f for f, k in ((a, w < 1), (b, w > 0)) if k]
    if not all(os.path.exists(f) for f in need):
        missing.append(n)
        continue
    x = read(a) if LIGHTS and w < 1 else None
    y = x if x is None else tint.tint(x, n)
    if len(need) == 1 and y is not x:
        exr(c + ".part", y)
        lit += 1
    elif len(need) == 1:
        shutil.copyfile(need[0], c + ".part")
        copied += 1
    else:
        x, y = read(a) if y is None else y, read(b)                                       # with alpha: 0 in the hole where the reef belongs (join.py), the cards have none
        assert x.shape == y.shape, (x.shape, y.shape)
        exr(c + ".part", x * (1 - w) + y * w)
        mixed.append((n, round(w, 2), f"mean {x.mean():.4f} | {y.mean():.4f}"))
    os.replace(c + ".part", c)
print(f"MIX {to}: {copied} copied, {lit} with the lights of tint.py, {len(mixed)} mixed {mixed}, missing {missing}, lights {LIGHTS}", flush=True)
