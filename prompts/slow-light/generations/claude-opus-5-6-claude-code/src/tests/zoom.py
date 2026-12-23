"""Cuts places out of a picture and shows them enlarged side by side.   python tests/zoom.py in.jpg out.jpg 560 x0,y0,x1,y1 [x0,y0,x1,y1 ...]"""
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB"); h = int(sys.argv[3]); q = []
for s in sys.argv[4:]: x0, y0, x1, y1 = (int(v) for v in s.split(",")); c = im.crop((x0, y0, x1, y1)); q.append(c.resize((max(1, round(c.width * h / c.height)), h), Image.LANCZOS))
o = Image.new("RGB", (sum(c.width for c in q) + 8 * (len(q) - 1), h), (255, 0, 255)); x = 0
for c in q: o.paste(c, (x, 0)); x += c.width + 8
o.save(sys.argv[2], quality=92); print(sys.argv[2], o.size)
