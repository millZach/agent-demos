"""Contact sheet of finished pictures in the film's colours, plain: ./W -m 2 -t 1 -p src/signs/sheetpy.py out_name height name name ...
    ./W -m 1 -t 1 -p src/signs/sheetpy.py check          only the check of the text boxes"""
import sys

import numpy as np
from PIL import Image

from signs.kit import faults, lin, seen
from signs.spec import CACHE, S

if sys.argv[1] == "check":                                                    # only the test for texts that run into each other: sheetpy.py check [names]
    bad = [l for n in (sys.argv[2:] or list(S)) for l in faults(n)]
    print("\n".join("TEXT FAULT " + l for l in bad) or "text boxes: all clear", flush=True)
    sys.exit(0)
out, h = sys.argv[1], int(sys.argv[2])
ims, x = [], 0
bad = [l for n in sys.argv[3:] for l in faults(n)]
print('\n'.join('TEXT FAULT ' + l for l in bad) or 'text boxes: all clear', flush=True)
for n in sys.argv[3:]:
    im = Image.open(f"{CACHE}/{n}.png").convert("RGB")
    w = int(im.width * h / im.height)
    if w > 1900:
        w = 1900
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    a = seen(lin(np.asarray(im, np.float32)) * S.get(n, S.get(n.split("_")[0], (0, 0, 0, 0, 3.0)))[4])
    ims.append(Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + .5)))
rows, row, x = [], [], 0
for im in ims:
    if x + im.width > 1920 and row:
        rows.append(row)
        row, x = [], 0
    row.append(im)
    x += im.width + 10
rows.append(row)
H = sum(max(i.height for i in r) + 10 for r in rows)
W = max(sum(i.width + 10 for i in r) for r in rows)
o = Image.new("RGB", (W, H), (40, 40, 44))
y = 0
for r in rows:
    x = 0
    for i in r:
        o.paste(i, (x, y))
        x += i.width + 10
    y += max(i.height for i in r) + 10
o.save(f"/root/worlds/out/signs/{out}.jpg", quality=93)
