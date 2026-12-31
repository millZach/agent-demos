"""Bakes the film's colour settings into cache/pixel/agx.npy (48 x 48 x 48 x 3, axes b g r, log2 light -12..5), so that plain python can show pictures. ./W -m 2 -t 2 src/pixel/lut.py"""
import sys

import bpy
import numpy as np

sys.path.insert(0, "/root/worlds/src")
from common import look

N = 48
sc = look.fresh()
v = 2.0 ** np.linspace(-12, 5, N)
b, g, r = np.meshgrid(v, v, v, indexing="ij")
px = np.stack([r, g, b, np.ones_like(r)], -1).reshape(N, N * N, 4).astype(np.float32)
im = bpy.data.images.new("L", N * N, N, float_buffer=True)
im.pixels.foreach_set(px.ravel())
s = sc.render.image_settings
if hasattr(s, "media_type"):
    s.media_type = "IMAGE"
s.file_format, s.color_mode, s.color_depth = "PNG", "RGB", "16"
im.save_render("/root/worlds/cache/pixel/agx.png", scene=sc)
q = bpy.data.images.load("/root/worlds/cache/pixel/agx.png")
q.colorspace_settings.name = "Non-Color"
a = np.empty(N * N * N * 4, np.float32)
q.pixels.foreach_get(a)
a = a.reshape(N, N, N, 4)[..., :3]
np.save("/root/worlds/cache/pixel/agx.npy", a)
print("LUT", a[0, 0, 0], a[-1, -1, -1], a[30, 30, 30])
