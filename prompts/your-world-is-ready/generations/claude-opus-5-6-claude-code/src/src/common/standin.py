"""Stand-in pictures for the clips on the three laptops, until the real inner worlds are drawn: right mean colours and light, soft shapes.
   ./W -m 2 src/common/standin.py        writes cache/clips/<inner>_standin.exr (linear)"""
import os

import bpy
import numpy as np

OUT = "/root/worlds/cache/clips"
os.makedirs(OUT, exist_ok=True)
W, H = 1280, 720
x, y = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-.5625, .5625, H))        # y grows upwards, like Blender's pictures


def blob(cx, cy, sx, sy, p=2):
    return np.exp(-(np.abs((x - cx) / sx) ** p + np.abs((y - cy) / sy) ** p))


def box(cx, cy, w, h, soft=.006):
    s = lambda q: 1 / (1 + np.exp(-q / soft))
    return s(w / 2 - np.abs(x - cx)) * s(h / 2 - np.abs(y - cy))


def save(name, a):
    im = bpy.data.images.new(name, W, H, float_buffer=True, alpha=False)
    im.colorspace_settings.name = "Linear Rec.709"
    px = np.ones((H, W, 4), np.float32)
    px[..., :3] = np.clip(a, 0, 12)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = f"{OUT}/{name}.exr", "OPEN_EXR"
    im.save()
    print("wrote", name, "mean", a.reshape(-1, 3).mean(0).round(3))


rng = np.random.default_rng(5)
c = lambda *v: np.array(v, float)[None, None]
# the square: blue sky, dark buildings, signs, mirror images on the street
a = np.ones((H, W, 3)) * c(.035, .055, .12) * (1 - .4 * y[..., None])
for s in (-1, 1):
    m = 1 / (1 + np.exp(-(s * x - .30 - .1 * np.sin(6 * y)) / .02))
    a = a * (1 - m[..., None]) + c(.012, .013, .018) * m[..., None]
m = box(0, .08, .56, .9)
a = a * (1 - m[..., None]) + c(.012, .013, .018) * m[..., None]
signs = [(0, .20, .52, .29, (.10, .20, .42)), (.62, .15, .30, .42, (1.6, 1.35, 1.05)), (-.55, .22, .24, .30, (.75, .18, .08)), (-.8, .05, .2, .3, (.20, .45, .30)),
         (.40, .33, .10, .22, (.9, .55, .12)), (-.36, .02, .1, .2, (.8, .75, .7)), (.86, .34, .16, .2, (.2, .3, .9)), (0, -.0, .54, .05, (1.1, .45, .06))]
for cx, cy, w, h, col in signs:
    m = box(cx, cy, w, h)
    a = a * (1 - m[..., None]) + c(*col) * m[..., None]
    a += c(*col) * (blob(cx, -.12 - .8 * max(cy, .05), w * .55, h * .9) * .22 * (.6 + .4 * np.sin(y * 160 + 3 * np.sin(x * 40))))[..., None] * (y < -.1)[..., None]
for _ in range(90):
    px_, py_ = rng.uniform(-1, 1), rng.uniform(-.56, -.10)
    q = .02 + .06 * (-.05 - py_)
    m = blob(px_, py_, q, q * 2.6, 4)
    a = a * (1 - .9 * m[..., None]) + c(.012, .012, .015) * rng.uniform(.4, 3) * m[..., None]
save("city_standin", a)
# the kitchen: one warm lamp left, blue-gray window, dark
a = np.ones((H, W, 3)) * c(.010, .009, .008)
a += c(1.0, .52, .20) * (blob(-.62, .10, .55, .45) * .20)[..., None] + c(1.0, .55, .25) * (blob(-.62, .16, .05, .06) * 6)[..., None]
m = box(.12, .16, .42, .34)
a = a * (1 - m[..., None]) + c(.05, .07, .10) * m[..., None]
m = np.maximum(blob(-.12, -.18, .15, .34, 4), blob(-.12, .18, .07, .08, 3))
a = a * (1 - m[..., None]) + c(.05, .045, .042) * m[..., None]
a += c(.5, .3, .15) * (box(-.02, -.32, .9, .10, .02) * .16)[..., None]
save("kitchen_standin", a)
# the moth's room: amber lamps, rust wings
a = np.ones((H, W, 3)) * c(.030, .018, .009)
for _ in range(26):
    lx, ly = rng.uniform(-1, 1), rng.uniform(.05, .52)
    a += c(1.0, .48, .13) * (blob(lx, ly, .16, .16) * .10 + blob(lx, ly, .024, .03) * 2.2)[..., None]
m = np.clip(blob(-.42, .02, .42, .26, 3) + blob(.42, .02, .42, .26, 3), 0, 1)
a = a * (1 - m[..., None]) + c(.20, .085, .035) * m[..., None]
for s in (-1, 1):
    m = blob(s * .36, -.05, .055, .055, 6)
    a = a * (1 - m[..., None]) + c(.012, .012, .02) * m[..., None]
    a += c(.5, .34, .1) * ((np.abs(np.hypot(x - s * .36, y + .05) - .075) < .014) * .5)[..., None]
m = blob(0, -.05, .09, .32, 4)
a = a * (1 - m[..., None]) + c(.28, .20, .13) * m[..., None]
save("moth_standin", a)
