"""How bright are the panoramas (tex/worlds/pano.exr)? tools/b light worlds/panolook.py"""
import bpy, numpy as np
im = bpy.data.images.load("/root/work/wideopen/tex/worlds/pano.exr"); print(im.size[:], im.colorspace_settings.name, im.is_float, im.channels, im.alpha_mode)
im.colorspace_settings.name = "Linear Rec.709"; a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)
for k in range(0, 28, 3):
    b = a[k * 640:(k + 1) * 640, :, :3]; print(k, "percent 1/10/50/90/99 of green", np.percentile(b[..., 1], [1, 10, 50, 90, 99]).round(3), "mean", b.mean((0, 1)).round(3))
