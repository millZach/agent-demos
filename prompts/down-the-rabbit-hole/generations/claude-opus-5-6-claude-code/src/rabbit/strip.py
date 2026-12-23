"""strip.py <out.jpg> <columns> <half w> <half h> <scale> <dir> <first> <last> [step]: the middle of consecutive frames side by side"""
import sys, os
from PIL import Image, ImageDraw
o, n, hw, hh, k, d, a, b = sys.argv[1], *map(int, sys.argv[2:5]), float(sys.argv[5]), sys.argv[6], int(sys.argv[7]), int(sys.argv[8]); st = int(sys.argv[9]) if len(sys.argv) > 9 else 1; F = [f for f in range(a, b + 1, st) if os.path.exists(f'{d}/{f:05d}.png')]
w, h = int(2 * hw * k), int(2 * hh * k); S = Image.new('RGB', (n * w, -(-len(F) // n) * h)); D = ImageDraw.Draw(S)
for i, f in enumerate(F): im = Image.open(f'{d}/{f:05d}.png').convert('RGB'); x, y = im.width // 2, im.height // 2; S.paste(im.crop((x - hw, y - hh, x + hw, y + hh)).resize((w, h), Image.LANCZOS), (i % n * w, i // n * h)); D.text((i % n * w + 3, i // n * h + 2), str(f), fill=(255, 220, 90))
S.save(o, quality=90)
