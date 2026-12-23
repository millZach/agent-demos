"""Puts pictures side by side for a quick look (on the laptop):  python bloom/sheet.py out.jpg columns a.jpg b.jpg ..."""
import sys
from PIL import Image
out, c = sys.argv[1], int(sys.argv[2]); im = [Image.open(f"look/bloom/{f}.jpg") for f in sys.argv[3:]]; w, h = im[0].size; o = Image.new("RGB", (w * c, h * -(-len(im) // c)))
for i, x in enumerate(im): o.paste(x.resize((w, h)), (w * (i % c), h * (i // c)))
o.save(f"look/bloom/{out}.jpg", quality=92)
