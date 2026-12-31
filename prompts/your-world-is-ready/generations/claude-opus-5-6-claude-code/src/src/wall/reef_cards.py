"""The living reef for the cards of the wall: the middle of raw/<round>/reef/f#####.exr (film's camera, 21.15 to 21.75 s) in one small file that far.py can read without Blender.
    ./W -m 2 -t 1 src/wall/reef_cards.py <round>     -> raw/<round>/reef/cards.npz. After the reef has drawn, before far.py"""
import glob
import os
import sys

import numpy as np
import OpenImageIO as oiio

from common import film

to = sys.argv[sys.argv.index("--") + 1]
d, out = f"/root/worlds/raw/{to}/reef", {}
for p in sorted(glob.glob(f"{d}/f?????.exr")):
    n = int(os.path.basename(p)[1:6])
    if not 1269 <= n <= 1305:
        continue
    i = oiio.ImageInput.open(p)
    s = i.spec()
    a = np.asarray(i.read_image(0, 0, 0, 3, oiio.FLOAT), np.float16).reshape(s.height, s.width, 3)
    i.close()
    w = int(s.width / film.view("room", n / film.FPS) / 2) + 3                # half a place in points and a little more
    h = int(w * 9 / 16) + 3
    out[f"f{n}"], out["W"] = a[s.height // 2 - h:s.height // 2 + h, s.width // 2 - w:s.width // 2 + w], np.array(s.width)
np.savez(f"{d}/cards.part.npz", **out)
os.replace(f"{d}/cards.part.npz", f"{d}/cards.npz")
print("REEF CARDS", to, len(out) - 1, "pictures", {k: v.shape for k, v in list(out.items())[:3]}, flush=True)
