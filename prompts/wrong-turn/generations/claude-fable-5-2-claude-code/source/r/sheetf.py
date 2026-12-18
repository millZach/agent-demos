# usage: python r/sheetf.py <shot> <out.png> [first last] [cols] [w]  -- contact sheet of full-quality frames with frame numbers
import sys, glob, os
from PIL import Image, ImageDraw
s, out = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob('f24/%s/*.png' % s))
a = int(sys.argv[3]) if len(sys.argv) > 3 else 0
b = int(sys.argv[4]) if len(sys.argv) > 4 else len(fs) - 1
cols = int(sys.argv[5]) if len(sys.argv) > 5 else 6
w = int(sys.argv[6]) if len(sys.argv) > 6 else 300
n = cols * 2 if (b - a + 1) > cols else (b - a + 1)
idx = [a + round(i * (b - a) / (n - 1)) for i in range(n)] if n > 1 else [a]
h = w * 1350 // 1080
rows = (len(idx) + cols - 1) // cols
sh = Image.new('RGB', (cols * w, rows * h))
d = ImageDraw.Draw(sh)
for k, i in enumerate(idx):
    im = Image.open(fs[i]).convert('RGB').resize((w, h), Image.LANCZOS)
    x, y = (k % cols) * w, (k // cols) * h
    sh.paste(im, (x, y)); d.rectangle((x, y, x + 46, y + 16), fill=(0, 0, 0)); d.text((x + 4, y + 2), '%d' % i, fill=(255, 255, 0))
sh.save(out); print(out, sh.size, idx)
