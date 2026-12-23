"""Paints every texture of this folder with numpy. Run:  py/bin/python bloom/tex.py [bark petals leaves ...]   -> bloom/tex/*.png
bark    tiles, .8 m x .8 m: bark_c (colour), bark_h (height)
petals  atlas 6 x 4 cells of 512 px: columns = kinds (magenta, white, gold, spotted green, violet, coral), rows = sepal, petal, lip, free petal. v up = foot to tip.
        petals_c colour, petals_h veins and cells
leaves  atlas 4 x 1 cells of 512 x 1024: glossy broad leaf, young bronze leaf, orchid strap, fern pinna"""
import os, sys
import cv2
import numpy as np
from scipy.spatial import cKDTree

OUT = "/root/work/wideopen/bloom/tex"; os.makedirs(OUT, exist_ok=True)


def fbm(h, w, scale=(8, 8), seed=0, rough=.5, octaves=6):
    """Noise that tiles. scale = cycles across (x, y) of the coarsest octave. mean 0, about -1 to 1"""
    r = np.random.default_rng(seed); fy, fx = np.meshgrid(np.fft.fftfreq(h) * h / scale[1], np.fft.rfftfreq(w) * w / scale[0], indexing="ij"); f = np.hypot(fx, fy)
    amp = np.where(f < .6, 0, np.maximum(f, .6) ** (-(1 + -np.log2(rough))) * np.exp(-(f / 2 ** octaves) ** 2)); s = np.fft.rfft2(r.standard_normal((h, w))) * amp; o = np.fft.irfft2(s, s=(h, w)); return o / o.std() * .45


def st(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def lerp(a, b, k):
    k = np.asarray(k)[..., None]; return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


def save(name, lin):
    """lin: linear light colour (h, w, 3) or grey (h, w), first row = top."""
    x = np.clip(lin, 0, 1)
    if x.ndim == 3:
        x = np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)[..., ::-1]
    small = dict(bark=1024, petals=1536, leaves=1024)[name.split("_")[0]]; x = cv2.resize(x, (small, round(x.shape[0] * small / x.shape[1])), interpolation=cv2.INTER_AREA)          # painted large, kept no larger than it is ever seen
    cv2.imwrite(f"{OUT}/{name}.png", (x * 255 + .5).astype(np.uint8)); print(name, x.shape, round(float(x.mean()), 3))


def bark(n=1536):
    y, x = np.mgrid[0:n, 0:n] / n; r = np.random.default_rng(5)
    wx, wy = fbm(n, n, (3, 2), 1), fbm(n, n, (4, 3), 2); X = (x + .050 * wx + .018 * fbm(n, n, (14, 4), 3)) % 1; Y = (y + .05 * wy) % 1
    nx, ny = 11, 4; gx, gy = np.meshgrid(np.arange(nx), np.arange(ny)); p = np.stack([(gx.ravel() + .5 * (gy.ravel() % 2) + r.uniform(.1, .9, nx * ny)) / nx, (gy.ravel() + r.uniform(0, 1, nx * ny)) / ny], 1) % 1
    sy = .30; tr = cKDTree(p * [1, sy], boxsize=[1, sy]); d, i = tr.query(np.stack([X.ravel(), Y.ravel() * sy], 1) % [1, sy], k=2, workers=4); e = (d[:, 1] - d[:, 0]).reshape(n, n); k = i[:, 0].reshape(n, n)
    fib = fbm(n, n, (40, 4), 7, .62, 5); fine = fbm(n, n, (60, 30), 8, .7, 5); plate = r.uniform(0, 1, nx * ny)[k]
    deep = st(-.5, .5, fbm(n, n, (6, 3), 15)); crack = np.maximum(st(.0, .016 + .030 * deep, e + .007 * fib), .75 - .75 * deep); edge = st(.0, .085, e + .008 * fib); sub = st(-.20, .22, fbm(n, n, (22, 3), 9, .62) + .18)               # fine splits inside the plates
    h = crack * (.30 + .45 * edge ** .6 + .14 * plate) * (.55 + .45 * sub) + .10 * fib + .045 * fine
    h = (h - h.min()) / (h.max() - h.min())
    c = lerp((.035, .021, .013), (.215, .148, .098), st(.12, .62, h)); c = lerp(c, (.33, .265, .205), st(.55, .95, h) * .75); c *= (1 + .30 * (plate - .5) + .22 * fib + .16 * fine)[..., None]
    c = lerp(c, np.array((.24, .115, .055)), .45 * st(.1, .9, fbm(n, n, (3, 3), 11)) * st(.2, .6, h))                                              # warm inner bark shows
    li = st(.32, .62, fbm(n, n, (5, 5), 12, .62) + .30 * fbm(n, n, (30, 30), 13)) * st(.38, .6, h); c = lerp(c, np.array((.40, .47, .36)) * (1 + .3 * fine[..., None]), .72 * li)     # lichen
    save("bark_c", c); save("bark_h", h); np.save(f"{OUT}/bark_h.npy", h[::4, ::4].astype(np.float32))


def cell(n=512):
    """u 0 foot to 1 tip (row 0 is the tip), v -1 to 1 across"""
    v = (np.arange(n) + .5) / n * 2 - 1; u = 1 - (np.arange(n) + .5) / n; return np.meshgrid(u, v, indexing="ij")


def veins(u, v, count=5, seed=0, forks=(.22, .5), width=.055, sway=.05):
    """Veins that fan out from the foot and fork. 0 to 1"""
    n = u.shape[0]; w = v + sway * fbm(n, n, (2, 2), seed) * u; out = np.exp(-(w / .035) ** 2) * .9; k = count
    for lv in range(3):
        start = 0 if lv == 0 else forks[lv - 1]; ph = 0 if lv == 0 else .5; x = w * k * (1 + .10 * (1 - u)) + ph; d = np.abs(x - np.round(x)) / k; on = st(start, start + .10, u) * (1 - .35 * st(.75, 1, u))
        d = d + (1 - st(start, start + .22, u)) * .5 / k * (0 if lv == 0 else 1); out = np.maximum(out, np.exp(-(d / (width / k ** .35 * .32)) ** 2) * on * (.95 - .22 * lv)); k = k if lv == 0 else k * 2
    cross = fbm(n, n, (22, 30), seed + 3, .6, 3); return np.clip(out + .10 * st(.3, .9, np.abs(cross)), 0, 1)


def spots(u, v, count, size, seed, rows=0, long=1.6):
    r = np.random.default_rng(seed); o = np.zeros_like(u)
    for _ in range(count):
        a, b = r.uniform(.05, .97), r.uniform(-.92, .92)
        if rows: b = np.round(b * rows) / rows + r.normal(0, .02)
        s = size * r.uniform(.45, 1.3); q = np.hypot((u - a) / long, (v - b) / 2 * 1.4) / s; q += .16 * np.sin(np.arctan2(v - b, u - a) * 3 + r.uniform(0, 6)); o = np.maximum(o, 1 - st(.75, 1.05, q))
    return o


def petals():
    n = 512; u, v = cell(n); C = np.zeros((4 * n, 6 * n, 3)); H = np.zeros((4 * n, 6 * n)); a = np.abs(v)
    kinds = [  # base, foot, edge, vein, spot
        dict(base=(.66, .075, .36), foot=(.93, .62, .74), edge=(.80, .20, .52), vein=(.42, .012, .20), spot=None),
        dict(base=(.86, .84, .80), foot=(.66, .74, .42), edge=(.93, .90, .88), vein=(.80, .62, .66), spot=None),
        dict(base=(.93, .50, .035), foot=(.90, .62, .10), edge=(.96, .62, .08), vein=(.62, .12, .015), spot=(.40, .045, .012)),
        dict(base=(.47, .60, .13), foot=(.70, .76, .34), edge=(.62, .70, .26), vein=(.24, .34, .05), spot=(.22, .012, .045)),
        dict(base=(.25, .115, .66), foot=(.74, .66, .88), edge=(.38, .23, .80), vein=(.095, .022, .36), spot=None),
        dict(base=(.90, .20, .055), foot=(.95, .66, .20), edge=(.95, .36, .14), vein=(.62, .035, .03), spot=None)]
    for k, q in enumerate(kinds):
        for row in range(4):
            s = 100 * k + row; ve = veins(u, v, 4 if row == 0 else 6, s); big = fbm(n, n, (3, 3), s + 1); cells = fbm(n, n, (70, 70), s + 2, .7, 3)
            c = lerp(q["base"], q["foot"], (1 - st(.02, .34 + .08 * big, u)) * .85); c = lerp(c, q["edge"], st(.55, 1.02, a + .14 * big) * .75); c = lerp(c, q["vein"], ve * (.62 if k not in (1,) else .30) * st(.0, .12, u))
            if k == 4: net = np.abs(fbm(n, n, (13, 13), s + 5, .35, 3)); c = lerp(c, (.12, .03, .42), (1 - st(.03, .13, net)) * .50 * st(.12, .4, u))                        # the chequered violet
            if q["spot"]: c = lerp(c, q["spot"], spots(u, v, 74 if k == 3 else 40, .026 if k == 3 else .032, s + 6, 6) * (1 - .55 * st(.45, .95, u)) * .92)
            if row == 2:     # the lip: its own colours, with a golden throat and lines leading in
                lip = [((.46, .008, .13), (.96, .60, .05)), ((.90, .80, .72), (.95, .52, .03)), ((.97, .66, .03), (.45, .04, .012)), ((.86, .80, .50), (.36, .012, .06)), ((.13, .03, .50), (.94, .86, .70)), ((.95, .50, .08), (.60, .02, .02))][k]
                c = lerp(lip[0], np.array(lip[0]) * .5 + .28, st(.72, 1.0, a + .10 * big) * .6); c = lerp(c, lip[1], np.exp(-((u - .22) / .20) ** 2 - (v / .55) ** 2)); lines = veins(u, v, 7, s + 9, (.15, .35), .05)
                c = lerp(c, np.array(lip[0]) * .30 if k != 1 else (.55, .03, .06), lines * .62 * (1 - st(.45, .85, u)))
                if k in (1, 3): c = lerp(c, (.45, .012, .05), spots(u, v, 60, .024, s + 8) * (1 - st(.35, .75, u)) * .85)
            c = c * (1 + .10 * big + .07 * cells)[..., None]
            y, x = row * n, k * n; C[y:y + n, x:x + n] = c; h = .5 - .32 * ve + .16 * cells + .10 * fbm(n, n, (26, 7), s + 4, .5, 3); H[y:y + n, x:x + n] = h
    save("petals_c", C); save("petals_h", H)


def leaves():
    w, hh = 512, 1024; v = (np.arange(w) + .5) / w * 2 - 1; u = 1 - (np.arange(hh) + .5) / hh; u, v = np.meshgrid(u, v, indexing="ij"); a = np.abs(v); C, H = [], []
    looks = [((.055, .150, .022), (.26, .37, .10), (.105, .23, .035)), ((.30, .10, .035), (.52, .34, .10), (.20, .22, .035)), ((.060, .165, .030), (.11, .24, .055), (.10, .22, .04)), ((.070, .20, .024), (.20, .33, .08), (.13, .28, .04))]
    for k, (dark, vein, light) in enumerate(looks):
        big, fine = fbm(hh, w, (2, 4), 40 + k, .55), fbm(hh, w, (45, 90), 50 + k, .7, 4); mid = np.exp(-(v / (.030 + .035 * (1 - u))) ** 2)
        if k == 2: side = np.exp(-((np.abs(v * 11 - np.round(v * 11))) / .16) ** 2) * .45
        else:
            x = u * (9 if k < 2 else 6) - a * 1.55 + .10 * big; d = np.abs(x - np.round(x)); side = np.exp(-(d / (.055 + .03 * (1 - a))) ** 2) * (1 - .55 * a); x2 = u * 40 + v * 11 + .6 * big; side = np.maximum(side, .28 * np.exp(-(np.abs(x2 - np.round(x2)) / .14) ** 2) * (1 - st(.8, 1, a)))
        c = lerp(dark, light, st(-.6, .8, big) * .8); c = lerp(c, vein, np.clip(mid + side * .62, 0, 1)); c *= (1 + .13 * fine + .10 * big)[..., None]
        c = lerp(c, (.30, .22, .06), (st(.66, .85, fbm(hh, w, (7, 13), 60 + k, .6)) * .5 + st(.94, 1.0, a + .05 * big) * .35) * (.8 if k != 1 else .3))                      # blemishes and a dry rim
        C.append(c); H.append(np.clip(.55 + (.35 * mid if k == 2 else -.45 * mid - .30 * side) + .07 * fine + .12 * big, 0, 1))
    save("leaves_c", np.concatenate(C, 1)); save("leaves_h", np.concatenate(H, 1))


if __name__ == "__main__":
    for w in sys.argv[1:] or ["bark", "petals", "leaves"]: globals()[w]()
