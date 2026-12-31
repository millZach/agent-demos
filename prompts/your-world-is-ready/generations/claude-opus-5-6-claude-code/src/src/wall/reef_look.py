"""The reef for its opening in the wall, drawn from the newest files of the helper `reef` (nothing of his is changed). At 18.75 s the view is exactly one place wide, from middle of copper to middle of copper.
    ./W -m 6 -t 4 src/wall/reef_look.py [samples]     -> cache/wall/reef_1875.exr (linear, scene.py), cache/wall/reef_1875.npy (384 x 218, far.py), out/wall/reef_1875.jpg"""
import os
import sys

import numpy as np
import OpenImageIO as oiio

from common import look
from reef import scene as reef

a = sys.argv[sys.argv.index("--") + 1:]
sc = look.fresh()
g = reef.load(sc, 18.75, "still")
cam = look.camera(sc, "reef", 18.75)
cam.data.dof.use_dof, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = True, float(g["fstop"]), float(g["focus"](t) if callable(g["focus"]) else g["focus"])
out = "/root/worlds/out/wall/reef_1875"
look.shoot(sc, out, (1280, 720), int(a[0]) if a else 256, .008, True)
to = "/root/worlds/cache/wall/reef_1875"
os.replace(out + ".exr", to + ".exr")
b = oiio.ImageBuf(to + ".exr")
b = oiio.ImageBufAlgo.resize(b, roi=oiio.ROI(0, 384, 0, 218, 0, 1, 0, 3), filtername="box")
p = b.get_pixels(oiio.FLOAT)[..., :3]
np.save(to + ".npy", p.astype(np.float32))
print("REEF", p.shape, "mean", p.mean((0, 1)).round(3), flush=True)
