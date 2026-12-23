"""Approved film over the final, one column per frame:  python look/two.py OUT.jpg WIDTH FRAME…   (both as they lie on the machine: out/rough2_done jpg, out/final_done png)"""
import sys, glob, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
o, w, F = sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3:]]; h = w * 9 // 16; per = max(1, 1920 // w)


def one(j):
    i, f, d, e = j; p = f"{d}/{f}.{e}"; p = p if os.path.exists(p) else f"{d}/{f:06d}.{e}"
    if not os.path.exists(p):
        return j, None
    m = Image.open(p); m.draft("RGB", (w, h)); return j, m.convert("RGB").resize((w, h), 1)


J = [(i, f, d, e) for i, f in enumerate(F) for d, e in (("out/rough2_done", "jpg"), ("out/final_done", "png"))]; rows = (len(F) + per - 1) // per; W = Image.new("RGB", (per * w, rows * (2 * h + 6)))
with ThreadPoolExecutor(8) as X:
    for (i, f, d, e), m in X.map(one, J):
        if m is None:
            print("missing", f, d); continue
        ImageDraw.Draw(m).text((6, 4), f"{f} {'approved' if 'rough' in d else 'final'}", fill=(255, 255, 255)); W.paste(m, (i % per * w, i // per * (2 * h + 6) + (h if "final" in d else 0)))
W.save(o, quality=90)
