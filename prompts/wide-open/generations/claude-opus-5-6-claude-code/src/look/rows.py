"""One piece of a run of pictures at full size, side by side, to see steps from picture to picture:  python look/rows.py OUT.jpg x,y,w,h WIDTH FOLDER EXT FRAME…"""
import sys, os
from PIL import Image, ImageDraw
o, a, w, d, e = sys.argv[1], [float(v) for v in sys.argv[2].split(",")], int(sys.argv[3]), sys.argv[4], sys.argv[5]; F = [int(x) for x in sys.argv[6:]]; h = round(w * a[3] / a[2] * 9 / 16); per = max(1, 1920 // w); W = Image.new("RGB", (per * w, ((len(F) + per - 1) // per) * (h + 4)))
for i, f in enumerate(F):
    p = f"{d}/{f:04d}.{e}"
    if not os.path.exists(p):
        continue
    m = Image.open(p).convert("RGB"); X, Y = m.size; m = m.crop((int(a[0] * X), int(a[1] * Y), int((a[0] + a[2]) * X), int((a[1] + a[3]) * Y))).resize((w, h), 1); ImageDraw.Draw(m).text((5, 3), str(f), fill=(255, 255, 255)); W.paste(m, (i % per * w, i // per * (h + 4)))
W.save(o, quality=93)
