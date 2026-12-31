"""Full-size pieces out of a finished 2560x1440 picture: the ten nearest people, the cab, the pigeons.
    python3 src/people/nearest.py 0.0 out/people/t00.00_2560.jpg          (small; no Blender)   -> out/people/near_00.00.jpg"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import film, plan          # noqa: E402
from people import crowd              # noqa: E402

W, H = 2560, 1440


def project(P, t):
    c, l = [np.array(x, float) for x in film.cam("city", t % film.END)[:2]]
    f = l - c; f /= np.linalg.norm(f)
    r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    d = np.asarray(P, float) - c
    z = d @ f
    return W / 2 + d @ r / z / film.HALF * W / 2, H / 2 - d @ u / z / film.HALF * W / 2, z


def people(t, n=10):
    L = []
    for p in crowd.PEOPLE:
        x, y, z, h = crowd.place(p, t)
        hh = {"k01": 1.22, "k02": 1.12, "h03": 1.14, "r01": 1.3}.get(p["id"], 1.75) + (.55 if p["id"] == "k10" else 0)
        a, b, d = project((x, y, z + hh), t)
        a2, b2, _ = project((x, y, z), t)
        if d < 2 or not 30 < a < W - 30 or not 0 < b < H - 60:
            continue
        L.append((d, p["id"], a, b, b2))
    return sorted(L)[:n]


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    t, f = float(sys.argv[1]), sys.argv[2]
    im = Image.open(f)
    tiles = []
    for d, i, a, b, b2 in people(t):
        w = 340
        x0 = int(np.clip(a - w / 2, 0, W - w)); y0 = int(np.clip(b - 60, 0, H - 420))
        q = im.crop((x0, y0, x0 + w, y0 + 420))
        ImageDraw.Draw(q).text((6, 4), f"{i} {d:.1f} m", fill=(255, 255, 255))
        tiles.append(q)
        print(i, f"{d:.1f} m at {a:.0f},{b:.0f}")
    out = Image.new("RGB", (340 * 5, 840))
    for k, q in enumerate(tiles):
        out.paste(q, (340 * (k % 5), 420 * (k // 5)))
    o = os.path.join(os.path.dirname(os.path.abspath(f)), f"near_{t:05.2f}.jpg")
    out.save(o, quality=95)
    print(o)
