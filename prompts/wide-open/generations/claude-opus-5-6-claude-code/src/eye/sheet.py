"""Puts pictures side by side for looking (runs on the laptop): python eye/sheet.py out.jpg cols width a.jpg b.jpg ..."""
import sys
from PIL import Image
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); im = [Image.open(p).convert("RGB") for p in sys.argv[4:]]; h = round(w * im[0].height / im[0].width); r = -(-len(im) // c); s = Image.new("RGB", (c * w + 4 * (c - 1), r * h + 4 * (r - 1)))
for i, m in enumerate(im):
    s.paste(m.resize((w, h), Image.LANCZOS), ((i % c) * (w + 4), (i // c) * (h + 4)))
s.save(o, quality=92)
