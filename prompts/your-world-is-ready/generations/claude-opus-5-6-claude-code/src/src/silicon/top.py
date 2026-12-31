"""The whole big chip straight from above for `cosmos`: ./W -m 4 -t 2 src/silicon/top.py
cache/silicon/big_top_color.exr   linear colour                          4096 x 3686
cache/silicon/big_top_mr.exr      R metal, G roughness
cache/silicon/big_top_height.exr  height over the ground, in widths of the chip"""
import os
import sys

import bpy
import numpy as np

from common import look
from silicon import big, kit

kit.AOV = True
C = "/root/worlds/cache/silicon"
if "split" not in sys.argv:
    sc = look.fresh()
    W, H = 4096, int(round(4096 * big.HY / big.HX))
    big.ground(sc, 1 / W)
    big.build(sc, 29.25, 1 / W)
    vl = sc.view_layers[0]
    for n in ("COL", "MR"):
        a = vl.aovs.add()
        a.name, a.type = n, "COLOR"
    vl.use_pass_position = True
    d = bpy.data.cameras.new("TOP")
    d.type, d.ortho_scale, d.clip_start, d.clip_end = "ORTHO", 1.0, .01, 10
    cam = bpy.data.objects.new("TOP", d)
    cam.location = (0, 0, 1)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    s = sc.render.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "MULTI_LAYER_IMAGE"
    s.file_format, s.color_depth, s.exr_codec = "OPEN_EXR_MULTILAYER", "32", "ZIP"
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.cycles.samples, sc.cycles.use_adaptive_sampling = 24, False
    sc.render.filepath = C + "/top_all.exr"
    from common.card import card
    with card(small=True):
        bpy.ops.render.render(write_still=True)
import OpenImageIO as oiio
f = oiio.ImageInput.open(C + "/top_all.exr")
names, parts, k = [], [], 0
while f.seek_subimage(k, 0):                       # every pass is a part of its own in this file
    sp = f.spec()
    names += list(sp.channelnames)
    parts.append(np.asarray(f.read_image(k, 0, 0, sp.nchannels, "float")).reshape(sp.height, sp.width, -1))
    k += 1
f.close()
a = np.concatenate(parts, -1)
print(names)


def pick(key, ch):
    for i, n in enumerate(names):
        if key in n and n.split(".")[-1] in ch:
            return a[..., i]
    raise KeyError(key)


def save(name, *c):
    x = np.stack(c, -1).astype(np.float32)
    o = oiio.ImageOutput.create(f"{C}/{name}.exr")
    q = oiio.ImageSpec(x.shape[1], x.shape[0], x.shape[2], "half" if "height" not in name else "float")
    q.attribute("compression", "zip")
    o.open(f"{C}/{name}.exr", q)
    o.write_image(np.ascontiguousarray(x))
    o.close()
    print(name, x.shape, "mean", x.reshape(-1, x.shape[-1]).mean(0).round(4), "max", x.max())


save("big_top_color", *(pick("COL.", k) for k in ("R", "G", "B")))
save("big_top_mr", pick("MR.", "R"), pick("MR.", "G"), 0 * a[..., 0])
save("big_top_height", *(pick("Position", "Z"),) * 3)
os.remove(C + "/top_all.exr")
