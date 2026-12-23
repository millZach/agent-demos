"""Contact sheet of raw or finished frames, on the farm: py/bin/python lead/rsheet.py out.jpg folder 3010-3240:10 [columns] [width of one picture]"""
import sys, os
from PIL import Image, ImageDraw
out, d, r = sys.argv[1:4]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 6; W = int(sys.argv[5]) if len(sys.argv) > 5 else 426
fs = []
for part in r.split(","):
    a, _, s = part.partition(":"); a, _, b = a.partition("-"); fs += list(range(int(a), int(b or a) + 1, int(s or 1)))
fs = [f for f in fs if os.path.exists(f"{d}/{f:04d}.jpg")]
if not fs: sys.exit("no frames")
H = W * 9 // 16; S = Image.new("RGB", (W * n, H * -(-len(fs) // n)))
for i, f in enumerate(fs):
    im = Image.open(f"{d}/{f:04d}.jpg").convert("RGB").resize((W, H), Image.LANCZOS); ImageDraw.Draw(im).text((6, 4), str(f), fill=(255, 255, 0)); S.paste(im, ((i % n) * W, (i // n) * H))
S.save(out, quality=88); print(len(fs), fs[0], fs[-1], S.size)
