"""One sheet of a menutest run: a row for each version. usage: python menusheet.py <prefix> <out.jpg> [width of one picture]"""
import sys, os
from PIL import Image
pre, out = sys.argv[1:3]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 760
rows = [[Image.open(f"{pre}_{v}_{i}.png").convert("RGB") for i in (1, 2, 3, 4, 5) if os.path.exists(f"{pre}_{v}_{i}.png")] for v in "ABC"]
rows = [r for r in rows if r]; h = round(w * rows[0][0].height / rows[0][0].width); n = max(map(len, rows))
s = Image.new("RGB", (n * (w + 6), len(rows) * (h + 6)), (255, 255, 255))
for j, r in enumerate(rows):
    for i, m in enumerate(r): s.paste(m.resize((w, h), Image.LANCZOS), (i * (w + 6), j * (h + 6)))
s.save(out, quality=90)
