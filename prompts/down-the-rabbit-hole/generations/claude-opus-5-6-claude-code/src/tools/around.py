"""around.py <graded dir> <out.jpg> <half size px> <gain> <frame:x:y,...> : for every event the same place (x, y as shares of the picture, y from below) three frames before to three after (every second frame)"""
import sys, os; from PIL import Image, ImageDraw
d, dst, h, g = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]); st = int(os.environ.get('STEP', 2)); rows = []
for e in sys.argv[5].split(','):
    f, x, y = e.split(':'); f = int(f); k = f - f % st if st > 1 else f; r = []
    for q in range(k - 3 * st, k + 4 * st, st):
        p = f'{d}/{q:05d}.png'
        if not os.path.exists(p): r.append(Image.new('RGB', (2 * h, 2 * h))); continue
        im = Image.open(p).convert('RGB'); cx, cy = int(float(x) * im.width), int((1 - float(y)) * im.height); c = im.crop((cx - h, cy - h, cx + h, cy + h)).point(lambda v: min(255, int(255 * (v / 255) ** (1 / g)))); ImageDraw.Draw(c).text((4, 3), str(q), fill=(255, 255, 0)); r.append(c)
    s = Image.new('RGB', (2 * h * len(r) + 4 * len(r), 2 * h + 4)); [s.paste(c, (i * (2 * h + 4), 0)) for i, c in enumerate(r)]; rows.append(s)
o = Image.new('RGB', (max(r.width for r in rows), sum(r.height for r in rows))); t = 0
for r in rows: o.paste(r, (0, t)); t += r.height
o.save(dst, quality=90)
