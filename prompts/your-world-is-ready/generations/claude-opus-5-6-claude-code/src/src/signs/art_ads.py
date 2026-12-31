"""The eight advertisements of the second round: things from Blender (p_loop ... p_sequel) with their words. ./W -m 3 -t 2 -p src/signs/art_ads.py [name ...]"""
import os
import sys

import numpy as np

from signs.art_big import merge, photo
from signs.art_small import ABR, ANT, ARCH, BAR, BASK, BEB, COR, INT, JOST, PAC, PLAY, PLAYI, rect      # noqa: F401
from signs.kit import Art, blur, fbm, film, have, lay, lin, load, lum, ss, vignette
from signs.spec import PARTS

DO = {}
YES = "YesevaOne-Regular.ttf"


def blur3(q, r):
    return np.stack([blur(q[..., i], r) for i in range(3)], -1)


def ad(f):
    DO[f.__name__] = f
    return f


def base(name, dev, **kw):
    a = Art(name)
    if have(name):
        photo(a, name, dev)
    return a, Art(name, clear=True)


def close(name, a, w, peak=.95):
    merge(name, a, w, peak=peak)
    a.save(name + "_photo", peak=peak)
    w.save(name + "_words", peak=peak)


# ---------------------------------------------------------------- steam: a thin veil that is folded over itself again and again; where it lies double it is brighter
CUP, RING, RR = (12.3, -4.9), (7.5, .85), 7.55                                    # centimetres in the picture of p_loop.py: cup, middle and radius of the ring
WIDE = 36.5


def steam(a, seed, drift=0.0, n=7_000_000):
    H, W = a.H, a.W
    r = np.random.default_rng(3)
    k = W / WIDE
    f0 = np.arctan2(CUP[1] - RING[1], CUP[0] - RING[0])
    f1 = np.radians(257)                                                       # ends at the handle
    M = 1024
    la = [np.random.default_rng(seed + i) for i in range(4)]

    def field(i, nu, nv):
        """smooth noise over (way, across), about -1..1"""
        q = fbm(nv, M * 2, M / nu, 3, .5, seed * 7 + i, (nv / 64 * .35, 1))
        return (q - .5) * 2.4
    A1, A2, B1, B2 = field(1, 5, 64), field(2, 5, 64), field(3, 14, 64), field(4, 14, 64)
    D = fbm(64, M * 2, M / 22, 4, .6, seed * 7 + 9, (.10, 1.4))                       # threads along the way

    def take(F, u, v):
        y, x = np.clip((v * .5 + .5) * 63, 0, 62.99), np.clip((u + drift) * M, 0, 2 * M - 2.01)
        i, j = y.astype(np.int32), x.astype(np.int32)
        p, q = y - i, x - j
        return F[i, j] * (1 - p) * (1 - q) + F[i + 1, j] * p * (1 - q) + F[i, j + 1] * (1 - p) * q + F[i + 1, j + 1] * p * q
    o = np.zeros(H * W, np.float64)
    for part in range(7):
        m = n // 7
        u, v = r.random(m).astype(np.float32), (r.random(m) * 2 - 1).astype(np.float32)
        f = f0 + (f1 - f0) * u
        grow = ss(u, .0, .22) * (1 - .80 * ss(u, .72, 1.0))                      # narrow at the coffee, wide on the way, narrow again at the handle
        w = .30 + 1.05 * grow
        amp = .10 + 1.15 * grow
        across = v * w + amp * (.95 * take(A1, u, v * .8) + .42 * take(B1, u, v))
        along = amp * (.9 * take(A2, u, v * .8) + .45 * take(B2, u, v))
        rad = RR + across + .85 * ss(u, .72, 1.0)                               # the handle's end lies a little outside the ring
        x = RING[0] + rad * np.cos(f) - along * np.sin(f)
        y = RING[1] + rad * np.sin(f) + along * np.cos(f)
        g = ss(take(D, u, v), .22, .80) * .85 + .15
        g = g * (1 - np.abs(v) ** 3) * ss(u, 0, .05) * (1 - ss(u, .965, 1.0)) * (.75 + .5 * (1 - grow))
        px, py = (x + WIDE / 2) * k, H / 2 - y * k
        i, j = np.floor(px - .5).astype(np.int32), np.floor(py - .5).astype(np.int32)
        fx, fy = px - .5 - i, py - .5 - j
        ok = (i >= 0) & (j >= 0) & (i < W - 1) & (j < H - 1)
        i, j, fx, fy, g = i[ok], j[ok], fx[ok], fy[ok], g[ok]
        for dx, dy, q in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            o += np.bincount((j + dy) * W + i + dx, q * g, H * W)
    o = (o.reshape(H, W) / (n / (2 * np.pi * RR * 2.4 * k * k))).astype(np.float32)
    o = blur(o, 1.1) * .6 + blur(o, 5) * .28 + blur(o, 22) * .20
    return 1 - np.exp(-1.15 * o)


@ad
def loop():
    a, w = base("loop", film(.02, 1.06, 1.06, 5))
    st = []
    for i, d in enumerate((0.0, .10)):
        s = Art("loop", clear=True)
        q = steam(s, 23, d)
        q = np.clip(q * 1.02, 0, .96)
        s.a = q[..., None] * np.array([1.0, .985, .965], np.float32)
        s.al = q
        st.append(s)
    w.text("LOOP", JOST, .205, .048, .420, "#4a1720", wght=700, track=.01, align="l", fit=.375)
    w.text("You\u2019ve had", JOST, .058, .053, .560, "#4a1720", wght=500, align="l")
    w.text("this before.", JOST, .058, .053, .655, "#4a1720", wght=500, align="l")
    b = Art("loop")
    b.a = a.a.copy()
    b.a = b.a * (1 - st[0].al[..., None]) + st[0].a
    merge("loop", b, w, peak=.95)
    a.save("loop_photo", peak=.95)
    st[0].save("loop_steam", peak=.95)
    st[1].save("loop_steam2", peak=.95)
    w.save("loop_words", peak=.95)


@ad
def smallworld():
    a, w = base("smallworld", film(.05, 1.08, 1.04, 5))
    w.text("SMALL WORLD", ARCH, .076, .5, .115, "#2d1c55", fit=.90, track=-.005)
    w.text("SELF STORAGE", JOST, .030, .5, .172, "#2d1c55", wght=600, track=.26)
    w.text("It all fits.", JOST, .056, .5, .945, "#2d1c55", wght=600)
    close("smallworld", a, w)


@ad
def goldfish():
    a, w = base("goldfish", film(.05, 1.06, 1.06, 6))
    w.text("GOLDFISH", YES, .165, .040, .325, "#fff6e2", align="l", fit=.462, track=.02)
    w.text("INSURANCE", JOST, .052, .044, .435, "#ffd9a0", align="l", wght=600, track=.30)
    w.text("You won\u2019t remember.", JOST, .078, .043, .690, "#ffffff", align="l", wght=500, fit=.462)
    w.text("We will.", JOST, .078, .043, .840, "#ffffff", align="l", wght=500)
    close("goldfish", a, w)


@ad
def snail():
    dev = film(.05, 1.08, 1.06, 6)
    a, w = base("snail", dev)
    if have("snail"):                                                          # the lamp's shade throws an edge across the empty backdrop, right through the name: painted over with the colour below it
        q = load("snail")[..., :3]
        h, n = q.shape[:2]
        l = lum(blur3(q[:int(h * .26)], 1.5))
        g = int(h * .012)
        y = np.argmax(l[2 * g:] / np.maximum(l[:-2 * g], 1e-4), 0) + g                     # the largest jump of each column
        ok = np.abs(y - np.median(y)) < h * .08
        k = np.polyfit(np.arange(n)[ok], y[ok], 1)
        edge = np.polyval(k, np.arange(n)) + h * .016
        c = blur3(q, 6)[np.clip(edge + h * .012, 0, h - 1).astype(int), np.arange(n)]      # colour just under the edge
        c = np.stack([np.convolve(np.pad(c[:, i], 60, "edge"), np.ones(121) / 121, "valid") for i in range(3)], -1)
        up = np.maximum(edge[None] - np.arange(h)[:, None], 0) / h
        m = ss(up, 0, .012)[..., None]
        q = q * (1 - m) + c[None] * (1 - 1.1 * up[..., None]) * m
        q = np.concatenate([q, np.ones_like(q[..., :1])], -1).astype(np.float32)
        a.a = dev(lay(q, a.W, a.H, a.W * .5, a.H * .5, a.W * 1.002)[..., :3])
    w.text("SNAIL MAIL", ANT, .225, .5, .300, "#24340c", fit=.925, track=.045)
    w.text("Overnight.", JOST, .062, .050, .560, "#24340c", wght=600, align="l")
    w.text("Not this one.", JOST, .062, .050, .665, "#24340c", wght=600, align="l")
    close("snail", a, w)


@ad
def unravel():
    a, w = base("unravel", film(.05, 1.08, 1.06, 5))
    w.text("UNRAVEL", ABR, .066, .5, .112, "#7a0f36", fit=.86, track=.03)
    w.text("Pull", JOST, .050, .115, .880, "#7a0f36", wght=600, align="l")
    w.text("here.", JOST, .050, .115, .950, "#7a0f36", wght=600, align="l")
    close("unravel", a, w)


@ad
def dusk():
    a, w = base("dusk", film(.08, 1.08, 1.08, 6))
    w.text("DUSK", COR, .215, .050, .420, "#ffe3b4", wght=600, align="l", fit=.385, track=.03)
    w.text("Sky by", JOST, .070, .056, .590, "#f6c9b0", wght=500, align="l")
    w.text("Thursday.", JOST, .070, .056, .710, "#f6c9b0", wght=500, align="l")
    close("dusk", a, w)


@ad
def odd():
    a, w = base("odd", film(.03, 1.08, 1.06, 5))
    w.text("ODD", ARCH, .270, .628, .470, "#1c2c4a", align="l", fit=.330, track=-.01)
    w.text("One left.", JOST, .098, .632, .680, "#1c2c4a", wght=600, align="l", fit=.32)
    close("odd", a, w)


@ad
def sequel():
    a, w = base("sequel", film(.15, 1.08, 1.04, 6))
    q = ss(a.xy[1], .70, .97)[..., None]
    a.a = a.a * (1 - .80 * q)
    w.text("THE SEQUEL", BEB, .118, .5, .905, "#f7e7c4", fit=.86, track=.05)
    w.text("This time it\u2019s the same.", JOST, .029, .5, .960, "#f7e7c4", wght=500, fit=.86, track=.02)
    close("sequel", a, w)


def board(out="/root/worlds/out/signs/new8.jpg"):
    """contact sheet: all eight as the film shows them, each with its name on the square"""
    from PIL import Image
    H, g = 560, 16
    row = []
    for ns in (("loop", "snail", "odd"), ("goldfish", "dusk", "smallworld"), ("unravel", "sequel")):
        im = [Image.open(f"/root/worlds/out/signs/a_{n}.jpg") for n in ns if os.path.exists(f"/root/worlds/out/signs/a_{n}.jpg")]
        row.append([i.resize((int(i.width * H / i.height), H), Image.LANCZOS) for i in im])
    # portrait ones stand together at the right, two rows high
    tall = row.pop()
    T = 2 * H + g
    tall = [i.resize((int(i.width * T / i.height), T), Image.LANCZOS) for i in [Image.open(f"/root/worlds/out/signs/a_{n}.jpg") for n in ("unravel", "sequel") if os.path.exists(f"/root/worlds/out/signs/a_{n}.jpg")]]
    wd = [sum(i.width for i in q) + g * (len(q) - 1) for q in row]
    W = max(wd)
    rows = []
    for q, w_ in zip(row, wd):                                                  # both rows equally wide
        k = (W - g * (len(q) - 1)) / (w_ - g * (len(q) - 1))
        rows.append([i.resize((int(i.width * k), int(i.height * k)), Image.LANCZOS) for i in q])
    hh = sum(q[0].height for q in rows) + g
    tall = [i.resize((int(i.width * hh / i.height), hh), Image.LANCZOS) for i in tall]
    o = Image.new("RGB", (W + sum(i.width + g for i in tall) + 2 * g, hh + 2 * g), (18, 18, 20))
    y = g
    for q in rows:
        x = g
        for i in q:
            o.paste(i, (x, y))
            x += i.width + g
        y += q[0].height + g
    x = W + 2 * g
    for i in tall:
        o.paste(i, (x, g))
        x += i.width + g
    o.save(out, quality=92)
    print("sheet", o.size)


if __name__ == "__main__":
    a = sys.argv[1:]
    for n in ([x for x in a if x != "sheet"] or ([] if a else list(DO))):
        DO[n]()
    if not a or "sheet" in a:
        board()
