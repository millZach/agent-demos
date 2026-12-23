"""Close look at one place of the sculpted hand in grey: py/bin/python hands/close.py R x y z half(mm) from(x,y,z) out.jpg ..."""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), "/root/work/wideopen/src"]
import numpy as np
from PIL import Image
import sketch
z = np.load(f"hands/tex/{sys.argv[1]}.npz"); v = z["v"] * 1e3; f = sketch.tris(z["f"]); n = sketch.normals(v, f); ims = []
for a in sys.argv[3:]:
    x, y, zz, h, dx, dy, dz = map(float, a.split(",")); c = np.array([x, y, zz]); d = np.array([dx, dy, dz]); d /= np.linalg.norm(d); r = np.cross((0, 1, 0) if abs(d[1]) < .9 else (0, 0, 1), d); r /= np.linalg.norm(r); u = np.cross(d, r); q = v - c; W = 620; s = W / 2 / h
    P = np.stack([W / 2 + q @ r * s, W / 2 - q @ u * s, 100 - q @ d], 1); keep = (np.abs(q @ r) < h * 1.1) & (np.abs(q @ u) < h * 1.1); g = f[keep[f].all(1)]; Z = np.full((W, W), 1e9); I = np.zeros((W, W, 3)); L = d + .9 * r + .7 * u; L /= np.linalg.norm(L); s_ = np.clip(n @ L, 0, 1) * .8 + .15; C = np.repeat(s_[:, None], 3, 1); sketch.raster(P, g, C, W, W, Z, I); ims.append(np.clip(I, 0, 1) ** .6 * 255)
Image.fromarray(np.concatenate(ims, 1).astype(np.uint8)).save(sys.argv[2], quality=92)
