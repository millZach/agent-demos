"""full.py OUT FRAME[:x,y] ...      four pieces of 960 x 540 pixels of finished finals at full size (1:1), x,y = left upper corner in pixels (default the middle)."""
import sys
from PIL import Image, ImageDraw
o = sys.argv[1]; L = sys.argv[2:]; W = Image.new("RGB", (1920, 540 * ((len(L) + 1) // 2)))
for i, s in enumerate(L):
    f, _, p = s.partition(":"); m = Image.open("out/final_done/%04d.png" % int(f)).convert("RGB"); x, y = map(int, p.split(",")) if p else (800, 450); m = m.crop((x, y, x + 960, y + 540)); ImageDraw.Draw(m).text((8, 6), "%s at %d,%d" % (f, x, y), fill=(255, 255, 255)); W.paste(m, (i % 2 * 960, i // 2 * 540))
W.save(o, quality=94)
