"""several pictures in one: python folk/joined.py out.jpg cols a.jpg b.jpg ..."""
import sys
from PIL import Image
a = [Image.open(p).convert("RGB") for p in sys.argv[3:]]; c = int(sys.argv[2]); w, h = a[0].size; S = Image.new("RGB", (w * c, h * ((len(a) + c - 1) // c)))
for i, x in enumerate(a):
    S.paste(x.resize((w, h)), (i % c * w, i // c * h))
S.save(sys.argv[1], quality=90)
