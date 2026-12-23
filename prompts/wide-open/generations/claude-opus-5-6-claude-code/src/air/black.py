"""python air/black.py out/air/q out/air/q200    where the first set is darker than the second: layers beyond the bounce limit. Also makes look/air/sheet_q.jpg"""
import sys, pathlib
import numpy as np
from PIL import Image
a, b = map(pathlib.Path, sys.argv[1:3]); ims = []
for f in sorted(a.glob("*.jpg")):
    A, B = (np.asarray(Image.open(p / f.name).convert("RGB")).astype(float) @ (.2126, .7152, .0722) for p in (a, b)); d = B - A; print(f.stem, "pixels darker by more than 8:", int((d > 8).sum()), "lighter by more than 8:", int((d < -8).sum()), "worst", round(float(d.max()), 1)); ims.append(Image.open(f).resize((640, 360)))
s = Image.new("RGB", (1920, 360 * ((len(ims) + 2) // 3))); [s.paste(x, ((i % 3) * 640, (i // 3) * 360)) for i, x in enumerate(ims)]; s.save("look/air/sheet_q.jpg", quality=92)
