"""Contact sheet of rendered film frames, made on the farm so that only one picture travels: py/bin/python worlds/roughsheet.py folder out.jpg first last count"""
import glob, math, os, sys
from PIL import Image, ImageDraw
d, out, a, b, n = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); F = [f for f in sorted(glob.glob(d + "/*.jpg")) if os.path.basename(f)[:4].isdigit() and a <= int(os.path.basename(f)[:4]) <= b]; print(len(F), "pictures", F[-1:] )
F = [F[round(i * (len(F) - 1) / max(1, n - 1))] for i in range(min(n, len(F)))]; S = Image.new("RGB", (2560, 360 * math.ceil(len(F) / 4)))
for i, f in enumerate(F):
    im = Image.open(f).convert("RGB").resize((640, 360), Image.LANCZOS); ImageDraw.Draw(im).text((8, 6), os.path.basename(f)[:4], fill=(255, 255, 0)); S.paste(im, (640 * (i % 4), 360 * (i // 4)))
os.makedirs(os.path.dirname(out), exist_ok=True); S.save(out, quality=88)
