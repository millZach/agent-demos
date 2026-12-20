"""Puts pictures on one sheet. usage: python tools/sheet.py <out.jpg> <width of one> <across> <picture...>"""
import sys

from PIL import Image

out, w, across, files = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
ims = [Image.open(f).convert("RGB") for f in files]
ims = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in ims]
h = max(i.height for i in ims)
s = Image.new("RGB", (w * across, h * -(-len(ims) // across)))
for k, i in enumerate(ims):
    s.paste(i, ((k % across) * w, (k // across) * h))
s.save(out, quality=90)
