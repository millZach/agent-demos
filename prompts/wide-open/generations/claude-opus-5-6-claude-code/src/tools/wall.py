"""Newest pictures of the builders on one sheet (laptop only).  python tools/wall.py out.jpg maloca:3 face:2 ...   or no names: two of everybody"""
import pathlib, sys
from PIL import Image, ImageDraw
R = pathlib.Path(__file__).resolve().parent.parent; out = sys.argv[1]; names = sys.argv[2:] or [f"{n}:2" for n in "maloca river hands butterfly face people air bloom space time worlds worlds2 eye".split()]
pics = []
for n in names:
    n, _, k = n.partition(":"); fs = [f for f in (R / "look" / n).glob("**/*") if f.suffix in (".jpg", ".png") and not f.name.startswith(".")]; pics += [(n, f) for f in sorted(fs, key=lambda f: -f.stat().st_mtime)[:int(k or 2)]]
c = 3 if len(pics) > 4 else 2; w = 1920 // c; h = w * 9 // 16; W = Image.new("RGB", (w * c, h * -(-len(pics) // c)))
for i, (n, f) in enumerate(pics):
    try:
        m = Image.open(f).convert("RGB"); m.thumbnail((w, h))
    except Exception:
        continue
    x, y = i % c * w, i // c * h; W.paste(m, (x, y)); ImageDraw.Draw(W).text((x + 6, y + 4), f"{n} / {f.name}", fill=(255, 255, 0))
W.save(out, quality=86); print(W.size, len(pics))
