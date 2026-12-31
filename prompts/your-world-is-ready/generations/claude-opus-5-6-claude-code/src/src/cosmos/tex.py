"""The pictures that all wafers share.   ./W -p -m 3 -t 4 src/cosmos/tex.py arms|die|sheet

arms.exr   4 x 4 galaxies seen from above, each 1024 wide: R old warm light, G young blue light, B rose spots, A share of dead chips (dark lanes)
die_a.exr  2 x 2 chip layouts: R rank of each block (which light up first), G fine lights inside (mean 1), B pitch of its grating, A direction of its grating
die_b.exr  the same layouts: RGB colour of the bare metal and silicon, A roughness
All in linear numbers.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.environ.get("WORLDS", "/root/worlds") + "/src")
from cosmos import exr                                                # noqa: E402

ROOT = os.environ.get("WORLDS", "/root/worlds")
OUT = ROOT + "/cache/cosmos"
LOOK = ROOT + "/out/cosmos/tex"
os.makedirs(OUT, exist_ok=True)
os.makedirs(LOOK, exist_ok=True)
S = 1024
DIE_ASPECT = .62                                                       # height of a chip / width


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Noise:
    """soft value noise, periodic in the second direction if wanted"""

    def __init__(self, rng, n=64):
        self.g, self.n = rng.random((n, n)).astype(np.float32), n

    def __call__(self, u, v):
        n = self.n
        iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - iu, v - iv
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        g = self.g
        a, b = g[iu % n, iv % n], g[(iu + 1) % n, iv % n]
        c, d = g[iu % n, (iv + 1) % n], g[(iu + 1) % n, (iv + 1) % n]
        return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def fbm(rng, u, v, octs, gain=.55, n=64):
    out, w, tot = 0, 1.0, 0
    for k in range(octs):
        out = out + w * Noise(rng, n)(u * 2 ** k + 17.3 * k, v * 2 ** k + 5.1 * k)
        tot += w
        w *= gain
    return out / tot


# kind: arms, how steep they open (degrees), how sharp, how torn, bar, bulge, young
KINDS = [dict(m=2, pitch=19, sharp=2.6, torn=.55, bar=.0, bulge=.115, young=1.0),            # 0 ours
         dict(m=2, pitch=14, sharp=2.2, torn=.45, bar=.30, bulge=.10, young=1.0),
         dict(m=3, pitch=22, sharp=2.0, torn=.8, bar=.0, bulge=.09, young=1.2),
         dict(m=4, pitch=24, sharp=1.8, torn=.85, bar=.0, bulge=.08, young=1.2),
         dict(m=2, pitch=26, sharp=3.4, torn=.5, bar=.22, bulge=.12, young=.9),
         dict(m=2, pitch=11, sharp=1.8, torn=.4, bar=.0, bulge=.17, young=.7),
         dict(m=5, pitch=20, sharp=1.1, torn=1.15, bar=.0, bulge=.06, young=1.2),
         dict(m=2, pitch=17, sharp=3.0, torn=.6, bar=.40, bulge=.12, young=1.0),
         dict(m=1, pitch=16, sharp=1.6, torn=.9, bar=.0, bulge=.08, young=1.1),
         dict(m=3, pitch=15, sharp=2.2, torn=.7, bar=.12, bulge=.10, young=1.0),
         dict(m=2, pitch=32, sharp=3.6, torn=.6, bar=.0, bulge=.09, young=1.0),
         dict(m=4, pitch=17, sharp=1.4, torn=1.0, bar=.18, bulge=.09, young=1.1),
         dict(m=0, pitch=20, sharp=.0, torn=.10, bar=.0, bulge=.20, young=.0),                # 12 old and round
         dict(m=0, pitch=20, sharp=.0, torn=.16, bar=.15, bulge=.16, young=.04),              # 13 old with a lens
         dict(m=2, pitch=11, sharp=1.0, torn=.45, bar=.0, bulge=.20, young=.28),               # 14 old spiral
         dict(m=0, pitch=20, sharp=.0, torn=1.5, bar=.0, bulge=.03, young=1.0)]               # 15 irregular


def galaxy(k):
    c = KINDS[k]
    rng = np.random.default_rng(900 + k)
    y, x = np.mgrid[S - .5:0:-1, .5:S]
    x, y = (x / S * 2 - 1) * 1.02, (y / S * 2 - 1) * 1.02
    wx, wy = fbm(rng, x * 2 + 9, y * 2 + 9, 4) - .5, fbm(rng, x * 2 + 9, y * 2 + 9, 4) - .5
    off = rng.normal(0, .02, 2)
    X, Y = x + .16 * wx + off[0], y + .16 * wy + off[1]
    r, th = np.hypot(X, Y) + 1e-4, np.arctan2(Y, X)
    lr = np.log(r / .12)
    tp = np.tan(np.radians(c["pitch"]))
    w = th - lr / tp + rng.uniform(0, 6.28)                            # constant along an arm
    # torn lumps that follow the turning of the disc: noise in the coordinates of the arms
    ang = w / (2 * np.pi)
    ang = ang - np.floor(ang)
    N1 = 8
    tear = fbm(rng, lr * 5.0, ang * N1, 5, .62, n=N1 * 1)              # n = N1 keeps it closed round the circle
    fine = fbm(rng, lr * 15.0, ang * 16, 4, .7, n=16)
    m = max(c["m"], 1)
    ph = m * w + 1.7 * (fbm(rng, lr * 2, ang * 4, 3, .5, n=4) - .5) * 2
    arm = np.exp(c["sharp"] * (np.cos(ph) - 1)) if c["m"] else np.ones_like(r)
    if c["m"] == 2:                                                    # the two are never equal
        arm = arm * (1 + .22 * np.cos(w + .4))
    lane = np.exp(5.5 * (np.cos(ph + .85) - 1)) if c["m"] else 0 * r
    spur = smooth(.42, .72, tear)
    young = (arm * (1 - .75 * c["torn"] * .6) + c["torn"] * .8 * arm ** .6 * spur + .10 * c["torn"] * spur)
    young = young * (.45 + 1.1 * smooth(.30, .75, fine)) * smooth(.07, .24, r) * np.exp(-((r / .74) ** 2.6)) * 1.25
    young = young * np.exp(-r / .55) * 2.0
    b = np.radians(rng.uniform(0, 180))
    bx, by = X * np.cos(b) + Y * np.sin(b), -X * np.sin(b) + Y * np.cos(b)
    old = 5.0 * np.exp(-(r / (c["bulge"] * .62)) ** .95) + .42 * np.exp(-r / .20) * (.55 + .9 * arm) + .035 * np.exp(-((r / .8) ** 4))
    if c["bar"]:
        q = np.sqrt((bx / c["bar"]) ** 2 + (by / (c["bar"] * .30)) ** 2)
        old = old + 1.0 * np.exp(-q ** 2.2)
    if not c["m"]:
        old = 4.5 * np.exp(-(r / (c["bulge"] * .6)) ** .75) + .20 * np.exp(-r / .33)
        if k == 15:
            old = .3 * np.exp(-r / .3)
            blot = fbm(rng, x * 2.2 + 3, y * 2.2 + 3, 5, .6)
            young = 1.8 * smooth(.48, .75, blot) * np.exp(-(r / .62) ** 2) * (.5 + fine)
        else:
            young = young * c["young"]
    if c["m"] and k != 0:
        pass
    dust = np.clip(lane * smooth(.05, .16, r) * (.55 + .9 * smooth(.3, .7, tear)) + .55 * smooth(.56, .80, tear) * smooth(.12, .3, r) * c["torn"], 0, 1)
    dust = dust * (1 if c["m"] or k == 15 else .15)
    if k == 14:                                                        # an old spiral has soft, broken lanes, no drawn lines
        soft = np.exp(1.8 * (np.cos(ph + .85) - 1)) * smooth(.10, .30, r) * (.15 + .85 * smooth(.38, .70, tear)) * (.5 + .7 * fine)
        dust = np.clip(.62 * soft + .4 * smooth(.56, .80, tear) * smooth(.15, .4, r), 0, 1)
    rose = np.zeros_like(r)
    if c["young"] > .3:
        cand = np.argwhere((young > np.percentile(young, 91)) & (r < .85))
        for q in cand[rng.integers(0, len(cand), int(46 * c["young"]))]:
            sg = abs(rng.normal(0, 5)) + 3
            a, e = int(sg * 4), q
            s0, s1, t0, t1 = max(e[0] - a, 0), min(e[0] + a, S), max(e[1] - a, 0), min(e[1] + a, S)
            yy, xx = np.mgrid[s0:s1, t0:t1]
            rose[s0:s1, t0:t1] += rng.uniform(.4, 1.3) * np.exp(-((yy - e[0]) ** 2 + (xx - e[1]) ** 2) / 2 / sg ** 2)
    return np.stack([old, young * c["young"], rose, dust], -1).astype(np.float32)


def arms():
    big = np.zeros((4 * S, 4 * S, 4), np.float32)
    for k in range(16):
        g = galaxy(k)
        i, j = 3 - k // 4, k % 4                                       # cell 0 at the lower left, like Blender's pictures
        big[i * S:(i + 1) * S, j * S:(j + 1) * S] = g
        print("galaxy", k, "mean", g.mean((0, 1)).round(3), flush=True)
    exr.write(OUT + "/arms.exr", big)
    s = big[::4, ::4]
    c = s[..., :1] * np.array([1.0, .74, .48]) + s[..., 1:2] * np.array([.62, .78, 1.0]) * .8 + s[..., 2:3] * np.array([1.0, .35, .42])
    c = c * (1 - .85 * s[..., 3:])
    exr.png(LOOK + "/arms.png", (1 - np.exp(-c * 1.5)) ** (1 / 2.2))


def split(rng, box, out, depth, small):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if depth == 0 or (max(w, h) < small) or (depth < 4 and rng.random() < .16):
        out.append(box)
        return
    f = rng.choice([.5, .5, .333, .667, .4, .6, .25, .75])
    if w > h * rng.uniform(.8, 1.3):
        c = x0 + w * f
        split(rng, (x0, y0, c, y1), out, depth - 1, small)
        split(rng, (c, y0, x1, y1), out, depth - 1, small)
    else:
        c = y0 + h * f
        split(rng, (x0, y0, x1, c), out, depth - 1, small)
        split(rng, (x0, c, x1, y1), out, depth - 1, small)


def die(k, W=2048):
    rng = np.random.default_rng(70 + k)
    H = W // 2                                                         # stored 2:1, used at any height
    A = np.zeros((H, W, 4), np.float32)
    B = np.zeros((H, W, 4), np.float32)
    A[..., 0], A[..., 2] = 9, 0                                        # streets: never lit, no grating: mirror
    B[:] = (.42, .43, .45, .10)
    mx, my = .016, .024                                                # half a street
    parts = []
    split(rng, (mx, my, 1 - mx, 1 - my), parts, 9, .085)
    fams = [(.36, .37, .40), (.34, .36, .37), (.40, .36, .33), (.31, .34, .40), (.38, .34, .39), (.35, .39, .37)]
    X, Y = (np.arange(W) + .5) / W, (np.arange(H) + .5) / H
    u, v = np.meshgrid(X, Y)
    for (x0, y0, x1, y1) in parts:
        g = .0022
        a, b, c, d = int((x0 + g) * W), int((x1 - g) * W), int((y0 + 2 * g) * H), int((y1 - 2 * g) * H)
        if b - a < 3 or d - c < 3:
            continue
        sl = (slice(c, d), slice(a, b))
        area = (x1 - x0) * (y1 - y0)
        A[sl + (0,)] = rng.random() ** .9
        kind = rng.choice(3, p=[.5, .3, .2])                           # memory (fine rows), logic (noise), wide wires
        yy, xx = np.mgrid[c:d, a:b]
        cell = rng.integers(7, 15)
        lit = rng.random(((d - c) // cell + 2, (b - a) // cell + 2))
        lum = np.where(lit < rng.uniform(.25, .6), rng.lognormal(0, .8, lit.shape), 0)
        gx, gy = (xx - a) % cell, (yy - c) % cell
        dot = np.exp(-(((gx - cell / 2) / (cell * .24)) ** 2 + ((gy - cell / 2) / (cell * .24)) ** 2))
        e = lum[(yy - c) // cell, (xx - a) // cell] * dot
        rowmod = .6 + .8 * rng.random(((d - c) // (cell * 3) + 1))
        e = e * rowmod[(yy - c) // (cell * 3)]
        A[sl + (1,)] = e / max(e.mean(), 1e-6)
        # nearly all of a chip has the same finest pitch, a few blocks half or one and a half of it: that is why whole wafers show broad bands
        A[sl + (2,)] = rng.normal(1.0, .035) * rng.choice([1, 1, 1, 1, 1, 1, 1.5, .5, 1.25])
        A[sl + (3,)] = rng.random() < .28
        col = np.array(fams[rng.integers(len(fams))]) * rng.uniform(.55, 1.15)
        t = 1 + .10 * rng.standard_normal((d - c, b - a))
        if kind == 2:
            t = t * np.where((yy // rng.integers(3, 6)) % 2, 1.12, .9)
        if kind == 0:
            t = t * np.where((xx // rng.integers(10, 26)) % 2, 1.05, .95)
        B[sl + (slice(0, 3),)] = np.clip(col * t[..., None], .02, .9)
        B[sl + (3,)] = {0: .20, 1: .34, 2: .27}[kind] * rng.uniform(.8, 1.2)
        # a line of pads along some blocks
    p = 26                                                             # ring of pads
    for i in range(p):
        s = .02 + (i + .3) / p * .96
        for (cx, cy, w, h) in ((s, .035, .008, .012), (s, .965, .008, .012)):
            sl = (slice(int((cy - h) * H), int((cy + h) * H)), slice(int((cx - w) * W), int((cx + w) * W)))
            B[sl] = (.75, .60, .34, .3)
            A[sl + (0,)], A[sl + (2,)] = 9, 0
    return A[::-1], B[::-1]


def dies():
    a, b = np.zeros((2048, 4096, 4), np.float32), np.zeros((2048, 4096, 4), np.float32)
    for k in range(4):
        i, j = 1 - k // 2, k % 2
        A, B = die(k)
        a[i * 1024:(i + 1) * 1024, j * 2048:(j + 1) * 2048] = A
        b[i * 1024:(i + 1) * 1024, j * 2048:(j + 1) * 2048] = B
        print("chip", k, "blocks lit at half:", ((A[..., 0] < .5).mean()).round(2), flush=True)
    exr.write(OUT + "/die_a.exr", a)
    exr.write(OUT + "/die_b.exr", b)
    exr.png(LOOK + "/die_b.png", b[::2, ::2, :3] ** .45)
    exr.png(LOOK + "/die_e.png", np.repeat((np.where(a[..., :1] < .6, a[..., 1:2], 0) * .25)[::2, ::2] ** .45, 3, 2))


what = [w for w in sys.argv[1:] if w != "--"]
if "arms" in what:
    arms()
if "die" in what:
    dies()
