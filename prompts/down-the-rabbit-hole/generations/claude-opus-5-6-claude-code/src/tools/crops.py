"""crops.py <seen.json> <graded dir> <out.jpg> [how many 24] [box 420] : a close-up of every spot the check of fixed things found, where it is seen best"""
import sys, json, re, os
from PIL import Image, ImageDraw
L = json.load(open(sys.argv[1])); d, out = sys.argv[2], sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 24; B = int(sys.argv[5]) if len(sys.argv) > 5 else 420
num = lambda s: (re.findall(r'_(\d+)$', s) or [''])[0]
L = [x for x in L if not (x[0].startswith('CLK') and x[1].startswith('CLK') and num(x[0]) == num(x[1]))]; print('spots', len(L)); L = L[:n]; C = 6; o = Image.new('RGB', (C * (B + 6), -(-len(L) // C) * (B + 6)))
for k, x in enumerate(L):
    a, b, size, f, u, v, m = x[:7]; g = next((q for q in (f, f + 2, f - 2, f + 4, f - 4) if os.path.exists(f'{d}/{q:05d}.jpg')), None); print(k, 'frame', f, 'shown', g, '%.0f px' % (size * 1440), a, '|', b, '| %.2f m' % m, x[7:])
    if g is None: continue
    i = Image.open(f'{d}/{g:05d}.jpg').convert('RGB'); W, H = i.size; cx, cy = u * W, v * H; c = i.crop((int(cx - B / 2), int(cy - B / 2), int(cx + B / 2), int(cy + B / 2))); q = ImageDraw.Draw(c); q.text((6, 4), f'{k}: {g} {a[:20]} | {b[:22]}', fill=(255, 255, 0)); q.rectangle((B // 2 - 3, B // 2 - 3, B // 2 + 3, B // 2 + 3), outline=(0, 255, 0)); o.paste(c, ((k % C) * (B + 6), (k // C) * (B + 6)))
o.save(out, quality=88)
