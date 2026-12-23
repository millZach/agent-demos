"""Contact sheet of rendered frames (runs on the laptop, PIL only).  python space/sheet.py look/space/rough 1720-2130:20 out.jpg [columns] [width]"""
import sys
from PIL import Image, ImageDraw
d, r, out = sys.argv[1:4]; col = int(sys.argv[4]) if len(sys.argv) > 4 else 4; w = int(sys.argv[5]) if len(sys.argv) > 5 else 480; F = []
for b in r.split(","):
    a, _, st = b.partition(":"); lo, _, hi = a.partition("-"); F += range(int(lo), int(hi or lo) + 1, int(st or 1))
T = []
for f in F:
    try: im = Image.open(f"{d}/{f:04d}.jpg").convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
    except OSError: continue
    ImageDraw.Draw(im).text((6, 4), f"{f}  {f / 60:.2f} s", fill=(255, 255, 255)); T.append(im)
S = Image.new("RGB", (w * col, w * 9 // 16 * -(-len(T) // col)))
for i, im in enumerate(T): S.paste(im, (i % col * w, i // col * (w * 9 // 16)))
S.save(out, quality=90); print(len(T), "frames")
