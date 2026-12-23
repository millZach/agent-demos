"""How much veil the air lays over the picture. python air/veil.py out/air/with out/air/without 0330 0660   (laptop, no Blender)"""
import sys, pathlib
import numpy as np
from PIL import Image
a, b = map(pathlib.Path, sys.argv[1:3]); ims = []
for f in sys.argv[3:]:
    A, B = (np.asarray(Image.open(p / f"{f}.jpg").convert("RGB")).astype(float) for p in (a, b)); keep = B.max(2).max(1) > 6; A, B = A[keep], B[keep]      # without the black bars
    for n, x in (("with", A), ("without", B)):
        l = x @ (.2126, .7152, .0722); d = l <= np.percentile(l, 2); print(f, f"{n:8s} mean rgb", x.mean((0, 1)).round(1), "darkest 2%: value", round(float(l[d].mean()), 1), "rgb", x[d].mean(0).round(1))
    l = B @ (.2126, .7152, .0722); d = l <= np.percentile(l, 2); print(f, "the same dark places, with air:", A[d].mean(0).round(1)); ims.append(np.hstack([A, B]))
im = Image.fromarray(np.vstack(ims).astype("uint8")); im.save("look/air/veil.jpg", quality=92); print(im.size)
