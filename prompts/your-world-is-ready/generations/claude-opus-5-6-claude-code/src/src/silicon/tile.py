"""A tile of circuit board without seams, 4096 x 4096: tracks, holes, pads. ./W -m 2 -t 2 -p src/silicon/tile.py
board.png: R tracks under the paint, G bare metal rings and pads, B holes"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 4096
rng = np.random.default_rng(7)
tr, me, ho = (Image.new("L", (N, N), 0) for _ in range(3))
D = [ImageDraw.Draw(k) for k in (tr, me, ho)]


def wrap(f):
    for a in (-N, 0, N):
        for b in (-N, 0, N):
            f(a, b)


def path(p, w, v=255):
    lo, hi = np.min(p, 0) - w, np.max(p, 0) + w
    for a in (-N, 0, N):
        for b in (-N, 0, N):
            if lo[0] + a < N and hi[0] + a > 0 and lo[1] + b < N and hi[1] + b > 0:
                D[0].line([(x + a, y + b) for x, y in p], fill=v, width=int(w), joint="curve")


def dot(x, y, r, d, v=255):
    for a in (-N, 0, N):
        for b in (-N, 0, N):
            if -r < x + a < N + r and -r < y + b < N + r:
                D[d].ellipse((x + a - r, y + b - r, x + a + r, y + b + r), fill=v)


dirs = [(1, 0), (0, 1), (.7071, .7071), (.7071, -.7071)]
# planes of copper under the paint
for _ in range(26):
    x, y, w, h = *rng.integers(0, N, 2), *(rng.uniform(120, 620, 2))
    for a in (-N, 0):
        for b in (-N, 0):
            D[0].rectangle((x + a, y + b, x + a + w, y + b + h), fill=200)
for k in range(230):
    n = int(rng.choice([1, 2, 3, 6, 9, 14]))
    w = float(rng.choice([5, 6, 7, 10, 18])) if n < 6 else float(rng.choice([4, 5, 6]))
    pitch = w * rng.uniform(1.9, 2.6)
    p = [rng.uniform(0, N, 2)]
    d = int(rng.integers(0, 2))
    s = rng.choice([-1, 1])
    for _ in range(int(rng.integers(2, 6))):
        L = rng.uniform(120, 900)
        p.append(p[-1] + s * np.array(dirs[d]) * L)
        d = int(rng.choice([2, 3])) if d < 2 else int(rng.integers(0, 2))
        if rng.random() < .15:
            s = -s if d > 1 else s
    p = np.array(p)
    t = np.diff(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    q = np.stack([-t[:, 1], t[:, 0]], -1)
    a, b = np.vstack([q[:1], q]), np.vstack([q, q[-1:]])
    m = a + b
    m /= np.maximum((m * a).sum(1), .35)[:, None]
    halo = p
    path(halo, (n + 1) * pitch, 0)
    for i in range(n):
        c = p + m * (i - (n - 1) / 2) * pitch
        path(c, w)
        for e in (c[0], c[-1]):
            if rng.random() < .8:
                dot(*e, min(w * 1.5, pitch * .5), 0)
                dot(*e, min(w * 1.25, pitch * .40), 1)
                dot(*e, min(w * .62, pitch * .20), 2)
for _ in range(900):
    x, y = rng.uniform(0, N, 2)
    r = rng.choice([5, 5, 6, 8])
    dot(x, y, r * 1.2, 0)
    dot(x, y, r, 1)
    dot(x, y, r * .5, 2)
for _ in range(26):                                                    # fields of holes
    x, y = rng.uniform(0, N, 2)
    r, g = rng.choice([5, 7]), rng.uniform(26, 44)
    for i in range(int(rng.integers(4, 14))):
        for j in range(int(rng.integers(4, 12))):
            dot(x + i * g, y + j * g, r, 1)
            dot(x + i * g, y + j * g, r * .5, 2)
Image.merge("RGB", [k.filter(ImageFilter.GaussianBlur(.8)) for k in (tr, me, ho)]).save("/root/worlds/cache/silicon/board.png", compress_level=2)
Image.merge("RGB", [tr, me, ho]).resize((1024, 1024)).save("/root/worlds/out/silicon/tile.jpg")
