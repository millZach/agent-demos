"""Puts the six camsheet pictures of some looks on one sheet. usage: python tools/sheet.py <out.jpg> <prefix> [prefix ...]"""
import sys
from PIL import Image
out, *pre = sys.argv[1:]
first = Image.open(f"{pre[0]}_1.png")
w, h = first.width, first.height
s = Image.new("RGB", (w * 2 * len(pre), h * 3))
for i, p in enumerate(pre):
    for n in range(6):
        s.paste(Image.open(f"{p}_{n + 1}.png").convert("RGB"), ((i * 2 + n % 2) * w, n // 2 * h))
s.save(out, quality=90)
print(out, s.size)
