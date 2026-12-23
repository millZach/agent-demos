"""Puts pictures on one sheet (laptop): python space/lay.py DIR OUT.jpg 1900-1960:4 [width] [columns]"""
import os, sys
from PIL import Image, ImageDraw
d, out, what = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 640; c = int(sys.argv[5]) if len(sys.argv) > 5 else 4; L = []
for b in what.split(","): r, _, st = b.partition(":"); lo, _, hi = r.partition("-"); L += range(int(lo), int(hi or lo) + 1, int(st or 1))
L = [f for f in L if os.path.exists(f"{d}/{f}.jpg")]; H = W * 9 // 16
if not L: sys.exit("no pictures yet")
S = Image.new("RGB", (W * c, H * ((len(L) + c - 1) // c)))
for i, f in enumerate(L): im = Image.open(f"{d}/{f}.jpg").convert("RGB").resize((W, H), Image.LANCZOS); ImageDraw.Draw(im).text((8, 6), str(f), fill="yellow"); S.paste(im, ((i % c) * W, (i // c) * H))
S.save(out, quality=88); print(len(L), "pictures", L[0], L[-1])
