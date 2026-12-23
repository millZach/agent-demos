"""python sheet.py out.jpg a.jpg b.jpg ...   puts pictures side by side (at most 4 in a row)"""
import sys
from PIL import Image
o, p = sys.argv[1], [Image.open(x) for x in sys.argv[2:]]; n = min(4 if len(p) > 6 else 3 if len(p) > 4 else 2 if len(p) == 4 else len(p), 4); w, h = p[0].size; r = (len(p) + n - 1) // n
s = Image.new("RGB", (w * n, h * r))
for i, q in enumerate(p):
    s.paste(q.resize((w, h)), (i % n * w, i // n * h))
s.save(o, quality=92)
