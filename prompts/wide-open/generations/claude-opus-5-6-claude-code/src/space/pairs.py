"""Room and space on top of each other in the frames both show (laptop).   python space/pairs.py ROOM_DIR SPACE_DIR OUT.jpg 1740,1746,1752"""
import sys, numpy as np
from PIL import Image, ImageDraw
r, s, out, F = sys.argv[1], sys.argv[2], sys.argv[3], [int(f) for f in sys.argv[4].split(",")]; S = Image.new("RGB", (3 * 640, len(F) * 360))
for j, f in enumerate(F):
    a, b = (Image.open(f"{d}/{f:04d}.jpg").convert("RGB") for d in (r, s)); d = np.abs(np.asarray(a, float) - np.asarray(b, float)); print(f, "mean difference", d.mean().round(2), "| parts of the picture that differ by more than 60:", (100 * (d.max(-1) > 60).mean()).round(2), "% | mean colour", np.asarray(a).mean((0, 1)).round(1), np.asarray(b).mean((0, 1)).round(1))
    for i, x in enumerate((a, b, Image.fromarray(np.clip(d * 4, 0, 255).astype(np.uint8)))): x = x.resize((640, 360)); ImageDraw.Draw(x).text((5, 5), f"{f} {('room', 'space', 'difference x4')[i]}"); S.paste(x, (i * 640, j * 360))
S.save(out, quality=88)
