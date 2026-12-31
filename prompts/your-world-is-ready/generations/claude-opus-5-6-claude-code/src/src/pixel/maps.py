"""Coast lines -> maps on disk. ./W -p -m 4 -t 4 src/pixel/maps.py
cache/pixel/world.npz: water (1/60 degree, lon -180..180, lat -60..90, 255 = water), dist (km to the coast, 1/10 degree, land +, sea -), high (km, 1/20 degree), bank, river
cache/pixel/near.npz: water round New York (1/400 degree, lon -84..-60, lat 32..48)"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/root/worlds/src")
from pixel import geo

Image.MAX_IMAGE_PIXELS = None
OUT = "/root/worlds/cache/pixel/"
os.makedirs(OUT, exist_ok=True)
T0 = time.time()


def bumps(lon, lat):
    """how broken a coast is: sandy south, rocky north, fjords"""
    r = np.full(lon.shape, .11)
    r[(lat < 41) & (lat > 24.5) & (lon > -98) & (lon < -73)] = .045       # barrier coast of the south and the Gulf
    r[(lat < 41.5) & (lat > 36) & (lon > -78) & (lon < -71)] = .05
    r[(lat > 43) & (lat < 46) & (lon < -60) & (lon > -71)] = .16
    r[(lat > 46.5) & (lon < -50) & (lon > -66)] = .17
    r[(lat > 60)] = .2
    r[(lat > 48) & (lon < -122)] = .22
    r[(lat > 57) & (lon > 4) & (lon < 25)] = .22
    r[(lat > 55) & (lon > -8) & (lon < -3)] = .2
    r[(lat < 12) & (lon < -34)] = .06
    r[(lat < 36) & (lon > -18)] = .05
    r[(lat < -38) & (lon < -70)] = .25
    return r


def rough(pts, seed, fine=.9, gain=1.0):
    """midpoints pushed aside again and again until a piece is `fine` km long"""
    rng = np.random.default_rng(seed)
    p = np.array(pts, float)
    p = np.vstack([p, p[:1]])
    for _ in range(12):
        a, b = p[:-1], p[1:]
        k = np.cos(np.radians((a[:, 1] + b[:, 1]) / 2)).clip(.08)
        d = (b - a) * np.stack([k, np.ones_like(k)], 1)
        L = np.hypot(d[:, 0], d[:, 1])
        m = (a + b) / 2
        s = np.clip(rng.normal(size=len(L)), -2.2, 2.2) * bumps(m[:, 0], m[:, 1]) * gain * L
        s[L * 111 < fine] = 0
        n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(L, 1e-9)[:, None]
        n[:, 0] /= k
        m = m + n * s[:, None]
        q = np.empty((len(a) * 2 + 1, 2))
        q[0:-1:2], q[1::2], q[-1] = a, m, p[-1]
        keep = np.ones(len(q), bool)
        keep[1::2] = L * 111 >= fine
        p = q[keep]
        if (L * 111 < fine).all():
            break
    return p


SHAPES = []                                                     # (points, land?)
n = 0
for name, pts in [("america", geo.AMERICA), ("eurasia", geo.EURASIA), ("africa", geo.AFRICA)]:
    SHAPES.append((rough(pts, 100 + n), 1)); n += 1
for name, pts in geo.ISLANDS.items():
    SHAPES.append((rough(pts, 200 + n), 1)); n += 1
for name, pts in geo.LAKES.items():
    SHAPES.append((rough(pts, 300 + n, gain=.9), 0)); n += 1
print("points", sum(len(s[0]) for s in SHAPES), f"{time.time() - T0:.0f} s", flush=True)


FROZEN = [p for p, land in SHAPES if not land and p[:, 1].mean() > 49 and p[:, 0].mean() < -60]
SHAPES = [q for q in SHAPES if not any(q[0] is f for f in FROZEN)]


def small_things(rng):
    """skerries, small islands and small lakes that nobody types"""
    out = []
    A = SHAPES[0][0]
    isl = [s[0] for s in SHAPES[3:] if s[1]]
    C = np.vstack([A] + isl + [SHAPES[1][0]])
    for (lo0, lo1, la0, la1, num, big, far) in [(-70.5, -66.5, 43.3, 45, 260, 4, .12), (-66, -52, 46, 61, 700, 6, .15), (-136, -122.5, 47.5, 59.5, 700, 14, .5), (-100, -60, 60, 78, 1200, 14, .6),
                                                (-56, -44, 60, 74, 700, 9, .3), (4, 22, 57.5, 70.5, 900, 8, .3), (-8, -5, 55, 59, 90, 10, .3), (-82, -80.5, 44.7, 46.2, 120, 5, .15), (17, 25, 59, 60.7, 160, 6, .4), (-80, -76, 21.8, 23, 120, 4, .15)]:
        c = C[(C[:, 0] > lo0) & (C[:, 0] < lo1) & (C[:, 1] > la0) & (C[:, 1] < la1)]
        if len(c) == 0:
            continue
        for q in c[rng.integers(0, len(c), num)]:
            r = big / 111 * rng.power(.45) * .6 + .004
            k = np.cos(np.radians(q[1]))
            q = q + rng.normal(size=2) * far * np.array([1 / k, 1]) * rng.random()
            w = np.linspace(0, 2 * np.pi, 11)[:-1] + rng.uniform(-.2, .2, 10)
            rr = r * (1 + .45 * rng.normal(size=10)).clip(.3, 2)
            e, tu = rng.uniform(.35, 1), rng.uniform(0, 3.1)
            x, y = np.cos(w) * rr, np.sin(w) * rr * e
            out.append((np.stack([q[0] + (x * np.cos(tu) - y * np.sin(tu)) / k, q[1] + x * np.sin(tu) + y * np.cos(tu)], 1), 1))
    # the lakes of the Canadian shield, thousands of them
    for _ in range(12000):
        lo, la = rng.uniform(-117, -58), rng.uniform(45, 65)
        shield = (la > 45.5 + abs(lo + 80) * .06 + 2.2 * rng.random()) and (la < 64 - 3 * rng.random()) and not (lo < -100 + 4 * rng.random() and la < 54 + (-102 - lo) * .45)
        if not shield:
            continue
        r = .02 + .11 * rng.power(.3)
        k = np.cos(np.radians(la))
        w = np.linspace(0, 2 * np.pi, 11)[:-1]
        rr = r * (1 + .5 * rng.normal(size=10)).clip(.25, 2)
        e, tu = rng.uniform(.2, .8), rng.normal(.8, .5)
        x, y = np.cos(w) * rr, np.sin(w) * rr * e
        FROZEN.append(np.stack([lo + (x * np.cos(tu) - y * np.sin(tu)) / k, la + x * np.sin(tu) + y * np.cos(tu)], 1))
    return out


SHAPES += small_things(np.random.default_rng(5))


def raster(lo0, lo1, la0, la1, per):
    W, H = int(round((lo1 - lo0) * per)), int(round((la1 - la0) * per))
    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)
    for p, land in SHAPES:
        x, y = (p[:, 0] - lo0) * per, (la1 - p[:, 1]) * per
        if x.max() < 0 or x.min() > W or y.max() < 0 or y.min() > H:
            continue
        d.polygon(np.stack([x, y], 1).ravel().tolist(), fill=0 if land else 255)
    return np.asarray(im)


water = raster(-180, 180, -60, 90, 60)
near = raster(-84, -60, 32, 48, 400)
print("raster", water.shape, near.shape, f"{time.time() - T0:.0f} s", flush=True)

# distance to the coast in km on a coarse map, by jumping
S = 6
small = np.asarray(Image.fromarray(water).resize((3600, 1500), Image.BOX)) > 127
H, W = small.shape
lon = np.radians((np.arange(W) + .5) / 10 - 180)
lat = np.radians(90 - (np.arange(H) + .5) / 10)
X = np.stack([np.cos(lat)[:, None] * np.cos(lon), np.cos(lat)[:, None] * np.sin(lon), np.repeat(np.sin(lat)[:, None], W, 1)], -1).astype(np.float32)
edge = np.zeros_like(small)
edge[:, 1:] |= small[:, 1:] != small[:, :-1]
edge[1:] |= small[1:] != small[:-1]
best = np.full((H, W), 9., np.float32)
seed = np.zeros((H, W, 3), np.float32)
seed[edge], best[edge] = X[edge], 0
for st in (512, 256, 128, 64, 32, 16, 8, 4, 2, 1, 1):
    for dy in (-st, 0, st):
        for dx in (-st, 0, st):
            if dx == dy == 0:
                continue
            y = np.clip(np.arange(H) + dy, 0, H - 1)
            s2 = np.roll(seed[y], dx, 1)
            b2 = np.roll(best[y], dx, 1)
            d2 = ((s2 - X) ** 2).sum(-1)
            d2[b2 > 8] = 9
            m = d2 < best
            best[m], seed[m] = d2[m], s2[m]
dist = np.sqrt(best) * 6371 * np.where(small, -1, 1)
print("distance", f"{time.time() - T0:.0f} s", flush=True)

# ridges: envelope of the height
H, W = 1500, 3600
LO, LA = np.meshgrid((np.arange(W) + .5) / 10 - 180, 90 - (np.arange(H) + .5) / 10)
high = np.zeros((H, W), np.float32)
for h, wd, pts in geo.RIDGES:
    p = np.array(pts)
    y0, y1 = p[:, 1].min() - 3.5 * wd, p[:, 1].max() + 3.5 * wd
    k0 = np.cos(np.radians(np.clip(np.abs(p[:, 1]).max(), 0, 84)))
    x0, x1 = p[:, 0].min() - 3.5 * wd / k0, p[:, 0].max() + 3.5 * wd / k0
    j0, j1 = int(max(0, (90 - y1) * 10)), int(min(H, (90 - y0) * 10))
    i0, i1 = int(max(0, (x0 + 180) * 10)), int(min(W, (x1 + 180) * 10))
    lo, la = LO[j0:j1, i0:i1], LA[j0:j1, i0:i1]
    k = np.cos(np.radians(la))
    dd = np.full(lo.shape, 1e9)
    for a, b in zip(p[:-1], p[1:]):
        ux, uy = (b[0] - a[0]) * k, b[1] - a[1]
        px, py = (lo - a[0]) * k, la - a[1]
        t = np.clip((px * ux + py * uy) / (ux * ux + uy * uy), 0, 1)
        dd = np.minimum(dd, (px - ux * t) ** 2 + (py - uy * t) ** 2)
    e = h * np.exp(-dd / (2 * wd * wd * .36))
    high[j0:j1, i0:i1] = np.maximum(high[j0:j1, i0:i1], e) + .25 * np.minimum(high[j0:j1, i0:i1], e)


def soft(shapes, per, blur, line=0):
    from PIL import ImageFilter
    im = Image.new("L", (360 * per, 150 * per), 0)
    d = ImageDraw.Draw(im)
    for p in shapes:
        p = np.asarray(p)
        q = np.stack([(p[:, 0] + 180) * per, (90 - p[:, 1]) * per], 1).ravel().tolist()
        if line:
            d.line(q, fill=255, width=line, joint="curve")
        else:
            d.polygon(q, fill=255)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)))


bank = soft([rough(v, 900 + i, 6, 1.6) for i, v in enumerate(geo.BANKS.values())], 20, 2.0)
fro = Image.new("L", (360 * 40, 150 * 40), 0)
_d = ImageDraw.Draw(fro)
for p in FROZEN:
    _d.polygon(np.stack([(p[:, 0] + 180) * 40, (90 - p[:, 1]) * 40], 1).ravel().tolist(), fill=255)
fro = np.asarray(fro)
river = []
for i, v in enumerate(geo.RIVERS):
    r = rough(v + v[-2:0:-1], 950 + i, 6, 1.4)
    river.append(r[:len(r) // 2])
river = soft(river, 20, .8, 2)
np.savez(OUT + "world.npz", water=water, dist=dist.astype(np.float16), high=high.astype(np.float16), bank=bank, river=river, frozen=fro)
np.savez(OUT + "near.npz", water=near)
Image.fromarray(255 - water[600:5400, 2400:12000]).resize((2400, 1200), Image.BOX).save("/root/worlds/out/pixel/map.jpg")
Image.fromarray(255 - near).resize((2400, 1600), Image.BOX).save("/root/worlds/out/pixel/map_near.jpg")
print(f"done {time.time() - T0:.0f} s", flush=True)
