"""compare.py (Blender's python): is a picture drawn here the same as the one we have?   compare.py -- out.json a.exr b.exr [a2.exr b2.exr ...]
Shown values (a plain curve, 255 steps). Visible = the middle of all points differs by more than .8 steps, or patches of 12 points by more than 5 (worst thousandth)."""
import json
import sys

import numpy as np
import OpenImageIO as oiio


def px(p):
    i = oiio.ImageInput.open(p)
    s = i.spec()
    a = np.asarray(i.read_image(0, 0, 0, 3, oiio.FLOAT), np.float32).reshape(s.height, s.width, 3)
    i.close()
    return a


show = lambda a: (np.log2(np.clip(a, 2 ** -10, 2 ** 4)) + 10) / 14 * 255
a = sys.argv[sys.argv.index("--") + 1:]
R = []
for p, q in zip(a[1::2], a[2::2]):
    x, y = px(p), px(q)
    if x.shape != y.shape:
        R.append(dict(a=p, same=False, why=f"size {x.shape} {y.shape}"))
        continue
    d = show(x) - show(y)
    h, w = (v // 12 * 12 for v in d.shape[:2])
    b = d[:h, :w].reshape(h // 12, 12, w // 12, 12, 3).mean((1, 3))
    r = dict(a=p, middle=round(float(np.abs(d).mean()), 3), patch=round(float(np.percentile(np.abs(b), 99.9)), 2), light=round(float(x.mean() / max(y.mean(), 1e-9)), 4))
    r["same"] = r["middle"] < .8 and r["patch"] < 5 and abs(r["light"] - 1) < .01
    R.append(r)
json.dump(R, open(a[0], "w"))
print("COMPARE", json.dumps(R), flush=True)
