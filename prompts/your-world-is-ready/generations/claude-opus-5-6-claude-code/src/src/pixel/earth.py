"""The Earth, from nothing. Plain python with torch on the card.

    ./W -p -m 3 -t 2 src/pixel/earth.py globe 400          whole globe, 400 points per metre of the sign -> cache/pixel/globe_400.npy
    ./W -p -m 3 -t 2 src/pixel/earth.py near 2400          the piece round New York

One recipe for both. The globe is computed four times finer and averaged: a small cloud is smaller than a point of the picture, so fields of them are soft and half transparent.

Unit of the picture: metres on the big sign, measured from the middle of the globe. Light: a white sheet in full sun = 1.
"""
import math
import os
import sys
import time

import numpy as np
import torch

sys.path.insert(0, "/root/worlds/src")
from common.card import card
from pixel.noise import fbm, perlin, worley

DIR = "/root/worlds/cache/pixel/"
R_SIGN = .62 * 10.125 / 2              # radius of the globe on the sign, metres
CENTER = (0.0, .08 * 10.125)           # its middle, measured from the middle of the sign
LAT0, LON0, FAR = 40.0, -62.0, 9.0     # the point under the camera, distance in Earth radii
SUN = np.array([-.52, .22, 0.0])       # direction of the sun in the picture (right, up), towards us is computed
SUN[2] = math.sqrt(1 - SUN[0] ** 2 - SUN[1] ** 2)
KM = 6371.0
D = os.environ.get("PIXEL_DEV", "cuda")           # cpu: for small pieces when the card is busy


def ll(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.array([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])


C = ll(LON0, LAT0)
EAST = np.cross([0, 0, 1], C); EAST /= np.linalg.norm(EAST)
NORTH = np.cross(C, EAST)
S = SUN[0] * EAST + SUN[1] * NORTH + SUN[2] * C
TANR = math.tan(math.asin(1 / FAR))


def where(lon, lat):
    """lon, lat -> metres on the sign from the middle of the globe"""
    p = ll(lon, lat)
    z = FAR - p @ C
    return np.array([p @ EAST, p @ NORTH]) / z / TANR * R_SIGN


def T(a):
    return torch.as_tensor(np.asarray(a, np.float32), device=D)


def step(a, b, x):
    t = ((x - a) / (b - a)).clamp(0, 1)
    return t * t * (3 - 2 * t)


def dot(a, b):
    return a[..., 0] * b[0] + a[..., 1] * b[1] + a[..., 2] * b[2]


def norm(a):
    return a / a.norm(dim=-1, keepdim=True).clamp_min(1e-9)


def project(p):
    """points on the sphere -> metres on the sign"""
    z = FAR - dot(p, C)
    k = R_SIGN / TANR / z
    return dot(p, EAST) * k, dot(p, NORTH) * k


# ---------------------------------------------------------------- the weather: whirls that move and grow, winds of the zones
# lon, lat now | lon, lat three days ago | radius km | strongest wind m/s (+ = low of the north) | strength three days ago
WHIRL = [
    (-43, 46.5, -71, 35, 620, 36, .10),      # the big low over the North Atlantic
    (-20, 61, -36, 54, 780, 24, .6),         # the old one near Iceland
    (-101, 53, -124, 54, 700, 12, .3),       # prairie
    (-141, 47, -158, 41, 760, 25, .3),       # Gulf of Alaska
    (-16, 36, -26, 42, 420, 15, .4),         # cut off near Madeira
    (-66, 60, -80, 57, 500, 9, .5),          # Labrador
    (-82, 35.5, -98, 38, 950, -14, .6),      # high over the east of the States
    (-33, 29, -40, 29, 1100, -13, 1.0),      # high of the Azores
    (-60, 25, -70, 24, 800, -8, .7),
    (-122, 33, -126, 32, 900, -11, 1.0),
    (-90, 24.5, -96, 27, 420, 9, .2),        # weak trough in the Gulf
    (-47, 12, -36, 11, 380, 8, .7),          # easterly waves
    (-66, 13, -54, 12, 380, 7, .7),
    (-108, 9, -100, 9, 420, 9, .6),
    (-45, -35, -60, -38, 700, -26, .3), (-20, -28, -28, -28, 1100, 12, 1), (-95, -28, -98, -28, 1200, 13, 1), (-60, -14, -60, -14, 700, 6, 1),
    (8, 51, -12, 47, 700, 13, .3), (20, 38, 5, 40, 500, 12, .5), (14, 68, -5, 64, 500, 12, .5),
]


def trace(p, days, hours=1.5):
    """where the air at p was `days` ago (and on the way: list)"""
    marks = sorted(days)
    out, t = {}, 0.0
    W = [(ll(a, b), ll(c, d), r / KM, v * 86400 / (r * 1000), g) for a, b, c, d, r, v, g in WHIRL]
    dt = hours / 24
    while marks:
        def wind(p, t):
            lat = p[..., 2].clamp(-1, 1)
            # zones: westerlies in the middle, trades, rad / day round the axis
            ang = torch.asin(lat)
            u = 15 * torch.exp(-((ang - .75) / .24) ** 2) + 13 * torch.exp(-((ang + .8) / .26) ** 2) - 7.5 * torch.exp(-((ang - .17) / .2) ** 2) - 4 * torch.exp(-((ang + .2) / .22) ** 2)
            w = u * 86400 / 6.371e6 / torch.cos(ang).clamp_min(.12)
            v = torch.stack([-p[..., 1] * w, p[..., 0] * w, torch.zeros_like(w)], -1)
            for c1, c0, r, om, g in W:
                k = min(1.0, t / 3.0)
                c = c1 * (1 - k) + c0 * k
                c = c / np.linalg.norm(c)
                a = 1 - k * (1 - g)
                d2 = (2 - 2 * dot(p, c)) / (r * r)
                w = om * a * (.72 * torch.exp(-.5 * d2) + .5 / (1 + d2) ** 1.6)
                c = T(c)
                v = v + w[..., None] * torch.linalg.cross(c.expand_as(p), p)
            return v
        h = min(dt, marks[0] - t)
        v1 = wind(p, t)
        m = norm(p - v1 * h / 2)
        p = norm(p - wind(m, t + h / 2) * h)
        t += h
        if t >= marks[0] - 1e-6:
            out[marks.pop(0)] = p
    return out


# ---------------------------------------------------------------- land: lon, lat, colour of the ground, winter 
LANDS = """
-75,41 .080,.074,.046|-71,44 .055,.062,.040|-80,38 .078,.072,.044|-84,41 .118,.104,.066|-88,40 .135,.112,.070|-93,42 .140,.115,.072|-90,35 .085,.080,.045|-85,33 .066,.074,.040|-80,34 .066,.074,.042
-78,36 .068,.074,.042|-82,30 .050,.066,.034|-81,27 .058,.076,.036|-92,31 .062,.070,.038|-96,31 .100,.095,.055|-98,35 .150,.115,.068|-98,39 .158,.128,.078|-99,44 .150,.128,.086|-104,41 .175,.142,.092|-103,33 .200,.150,.094
-101,29 .170,.135,.085|-107,34 .208,.158,.096|-112,33 .225,.166,.096|-111,38 .222,.160,.098|-116,40 .190,.155,.108|-115,34 .262,.200,.122|-120,37 .110,.100,.056|-122,44 .040,.055,.030|-119,46 .140,.120,.080|-112,46 .090,.085,.056
-107,43 .160,.132,.092|-107,49 .160,.138,.094|-106,53 .110,.105,.070|-85,49 .036,.048,.030|-95,52 .036,.048,.030|-75,49 .036,.048,.030|-65,52 .044,.052,.036|-110,57 .036,.048,.030|-125,57 .040,.050,.032|-66,46 .044,.056,.034
-56,48.5 .060,.062,.044|-70,58 .115,.110,.088|-100,63 .125,.115,.092|-150,64 .070,.072,.052|-107,29 .175,.130,.080|-105,25 .160,.125,.076|-101,24 .200,.155,.100|-103,20 .088,.086,.046|-99,19 .110,.095,.054|-97,17 .070,.076,.038
-98,22 .066,.082,.036|-93,17 .038,.066,.024|-89,20 .046,.072,.028|-90,15 .042,.066,.026|-85,14 .040,.068,.025|-84,10.5 .034,.064,.022|-80,8.5 .036,.064,.023|-79,21.8 .060,.080,.036|-71,19 .058,.074,.036|-77,18.2 .044,.070,.027|-66.5,18.2 .046,.070,.028
-75,5 .044,.068,.028|-69,7 .090,.102,.046|-65,9 .082,.092,.044|-62,5 .034,.062,.022|-65,-3 .026,.054,.019|-55,-3 .027,.054,.019|-72,-6 .026,.054,.019|-55,3 .027,.054,.019|-50,-9 .062,.078,.034|-43,-6 .110,.098,.052|-39,-8 .150,.115,.064|-46,-15 .092,.090,.044
-55,-14 .070,.082,.036|-48,-22 .074,.082,.038|-60,-20 .078,.080,.040|-70,-16 .165,.128,.086|-69,-23 .260,.190,.125|-77,-10 .170,.135,.090|-64,-30 .130,.110,.064|-60,-36 .098,.100,.052|-68,-44 .165,.135,.090|-72,-42 .046,.060,.034
-5,40 .130,.108,.062|-8,42.5 .060,.074,.038|0,47 .078,.090,.044|8,49 .062,.076,.040|-2,53 .070,.088,.042|-8,53 .060,.088,.038|10,62 .050,.056,.038|20,52 .080,.084,.048|14,43 .080,.086,.048|30,55 .070,.074,.048|-6,33 .185,.142,.086|-2,31 .330,.240,.140
0,25 .420,.300,.172|-12,22 .430,.310,.182|10,28 .400,.290,.165|20,25 .420,.300,.170|-10,17 .330,.245,.145|0,14 .215,.165,.090|-10,12 .125,.110,.054|-8,7 .050,.074,.030|5,7 .054,.076,.032|15,3 .032,.060,.022|35,30 .38,.28,.17|-19,65 .090,.084,.068
"""
_L = [w.split() for w in LANDS.replace("\n", "|").split("|") if w.strip()]
L_POS = np.array([ll(*[float(x) for x in a.split(",")]) for a, b in _L])
L_COL = np.array([[float(x) for x in b.split(",")] for a, b in _L])


# ---------------------------------------------------------------- air
AIR = .31                                      # the photographs we know have a good part of the haze taken out
BR = np.array([5.9e-3, 12.6e-3, 27.5e-3]) * AIR   # scattering of clean air at the ground, 1/km, red green blue
BA = np.array([4.2e-3, 4.6e-3, 5.0e-3]) * .55  # haze
OZ = np.array([1.1e-3, 1.35e-3, .12e-3])       # ozone, 15 to 35 km
HR, HA, TOP = 8.0, 1.4, 70.0


def dens(h):
    return torch.exp(-h / HR), torch.exp(-h / HA), (1 - (h - 25).abs() / 13).clamp_min(0)


def lut_sun():
    """what is left of the sun at height h (0..70 km), cosine -0.35..1"""
    h = (torch.linspace(0, 1, 96, device=D) ** 2 * TOP)[:, None]
    mu = torch.linspace(-.35, 1, 768, device=D)[None]
    r = KM + h
    b = r * mu
    L = -b + torch.sqrt((b * b - r * r + (KM + TOP) ** 2).clamp_min(0))
    n = 160
    tau = torch.zeros(96, 768, 3, device=D)
    low = torch.full((96, 768), 1e9, device=D)
    for k in range(n):
        s = ((k + .5) / n) ** 1.5 * L
        ds = (((k + 1) / n) ** 1.5 - (k / n) ** 1.5) * L
        hh = torch.sqrt(r * r + s * s + 2 * r * s * mu) - KM
        low = torch.minimum(low, hh)
        a, b2, o = dens(hh.clamp_min(0))
        tau += ((a[..., None] * T(BR) + b2[..., None] * T(BA) * 1.1 + o[..., None] * T(OZ)) * ds[..., None])
    t = torch.exp(-tau) * step(-6., 3., low)[..., None]
    return t.permute(2, 0, 1)[None]


def sun_at(lut, h, mu):
    x = (mu + .35) / 1.35 * 2 - 1
    y = torch.sqrt((h / TOP).clamp(0, 1)) * 2 - 1
    g = torch.stack([x, y], -1)[None]
    if g.dim() == 3:
        g = g[None]
    return torch.nn.functional.grid_sample(lut, g, align_corners=True, padding_mode="border")[0].permute(1, 2, 0)


def air(lut, o, d, t0, t1, n=26):
    """light the air adds between t0 and t1 along the rays, and what it lets through (lengths in Earth radii)"""
    col = torch.zeros(d.shape, device=D)
    tau = torch.zeros(d.shape, device=D)
    mu = dot(d, S)
    pr = .75 * (1 + mu * mu) / 4
    g = .72
    pa = (1 - g * g) / (1 + g * g - 2 * g * mu) ** 1.5 / 4
    for k in range(n):
        a, b = k / n, (k + 1) / n
        a, b = 1 - (1 - a) ** 1.7, 1 - (1 - b) ** 1.7                    # finer near the ground
        s = t0 + (t1 - t0) * (a + b) / 2
        ds = (t1 - t0) * (b - a) * KM
        p = o + d * s[..., None]
        r = p.norm(dim=-1)
        h = (r - 1) * KM
        a1, a2, a3 = dens(h.clamp_min(0))
        ex = (a1[..., None] * T(BR) + a2[..., None] * T(BA) * 1.1 + a3[..., None] * T(OZ)) * ds[..., None]
        sun = sun_at(lut, h, dot(p, S) / r)
        sc = (a1 * pr)[..., None] * T(BR) + (a2 * pa)[..., None] * T(BA)
        more = (a1[..., None] * T(BR) * .25 + a2[..., None] * T(BA) * .1) * .55 * sun.mean(-1, keepdim=True) ** .7   # light scattered twice and more
        col += torch.exp(-tau - ex / 2) * (sc * sun + more) * ds[..., None]
        tau += ex
    return col, torch.exp(-tau)


# ---------------------------------------------------------------- pictures of maps
_MAPS = {}


def maps():
    """the maps of maps.py on the card, loaded once"""
    if not _MAPS:
        m = np.load(DIR + "world.npz")
        eight = lambda n: torch.as_tensor(m[n], device=D).float() / 255
        _MAPS.update(water=soften(eight("water"), .8), bank=soften(eight("bank"), 2.4), river=eight("river"), frozen=eight("frozen"), dist=T(m["dist"]), high=T(m["high"]))
        _MAPS["wn"] = soften(torch.as_tensor(np.load(DIR + "near.npz")["water"], device=D).float() / 255, 1.0)
    return _MAPS


def tex(m, lon, lat, box, mode="bilinear"):
    """m: H x W (first row = north), box lon0 lon1 lat0 lat1"""
    x = (lon - box[0]) / (box[1] - box[0]) * 2 - 1
    y = 1 - (lat - box[2]) / (box[3] - box[2]) * 2
    y = 2 * (box[3] - lat) / (box[3] - box[2]) - 1
    return torch.nn.functional.grid_sample(m[None, None], torch.stack([x, y], -1)[None], mode=mode, padding_mode="border", align_corners=False)[0, 0]


def soften(m, s):
    n = int(s * 3) + 1
    k = torch.exp(-.5 * (torch.arange(-n, n + 1, device=D) / s) ** 2)
    k /= k.sum()
    m = torch.nn.functional.conv2d(torch.nn.functional.pad(m[None, None], (n, n, 0, 0), mode="replicate"), k[None, None, None])
    return torch.nn.functional.conv2d(torch.nn.functional.pad(m, (0, 0, n, n), mode="replicate"), k[None, None, :, None])[0, 0]


def up(a, H, W):
    """H x W x c, smoothly larger"""
    return torch.nn.functional.interpolate(a.permute(2, 0, 1)[None], (H, W), mode="bicubic", align_corners=False)[0].permute(1, 2, 0)


def pool(f, km, px):
    """mean over about km"""
    n = max(1, int(km / px / 12))
    g = torch.nn.functional.avg_pool2d(f[None, None], n, n, ceil_mode=True) if n > 1 else f[None, None]
    for _ in range(2):
        g = torch.nn.functional.avg_pool2d(g, 7, 1, 3, count_include_pad=False)
    return torch.nn.functional.interpolate(g, f.shape, mode="bilinear", align_corners=False)[0, 0]


def blobs(p, L):
    """soft spots: lon, lat, radius in degrees, strength"""
    return sum(s * torch.exp(-(2 - 2 * dot(p, ll(lo, la))) * 3283 / (2 * r * r)) for lo, la, r, s in L)


COAST = os.environ.get("PIXEL_COAST", "1") == "1"               # 0: without the low cloud off Peru and Chile, as until 12-30


def coast_sheet(p, lat, lon, dist, q0, q1, mid, fine, fin):
    """low sheets of broken cloud over the cold sea off Peru and northern Chile, with tongues over the shore, and a breath of haze over sea and desert: without them one sees the bend of
    the coast at Arica as a corner cut with scissors (the lead, 12-30). Exactly 0 outside 96 to 58 west, 2 to 43 south -> thickness of the cloud, of the haze"""
    reg = step(-2., -11., lat) * (1 - step(-32., -43., lat)) * step(-96., -88., lon) * (1 - step(-66., -61., lon))
    n, m = fbm(q1, 10, 4, .5, 301), fbm(q0, 32, 6, .48, 302)
    shore = step(150., -90., dist + 75 * n + 55 * m)                                      # some tongues reach 200 km inland, in other places the shore is free
    s1, s2, r = worley((p * .6 + q0 * .4) * 165 + .5 * perlin(p * 140, 303)[..., None], 304)
    x = 1.02 * shore + .34 * n + .30 * m + .10 * fine - .60 - 1.2 * (1 - step(0., .35, reg * shore))
    sheet = 6.5 * x.clamp(0, 1.15) ** 1.35 * torch.exp(.38 * mid + .24 * fine + .35 * (r - .5) - .60 * s1 + .1) + .8 * step(-.45, .3, x) ** 2 * torch.exp(.4 * mid)
    wide = torch.exp(-((lon + 71.5) / 9) ** 2 - ((lat + 22) / 10) ** 2) * reg ** .5
    return sheet * step(0., .15, reg * shore), 2.6 * wide * torch.exp(.25 * n + .15 * m)


def clouds(p, lat, lon, dist, land, q, px):
    """p points, q dict of older places, px km per picture point -> low and deep cloud (thickness, top km), high veil thickness"""
    fin = KM / px / 2.2
    q0, q1, q3 = q[.3], q[1.2], q[3.2]
    la3 = torch.rad2deg(torch.asin(q3[..., 2].clamp(-1, 1)))
    lo3 = torch.rad2deg(torch.atan2(q3[..., 1], q3[..., 0]))
    sea = 1 - land
    # base noises: the k^(-5/3) law of cloud water, in air that has been drawn out by the wind
    big = fbm(q1, 5, 4, .5, 1)
    mid = fbm(q1 * .5 + p * .5, 22, 12, .36, 2, finest=fin)
    sm = fbm(q1 * .6 + p * .4, 20, 12, .56, 6, finest=fin)          # the same with softer edges
    fine = .8 * fbm(p * .75 + q0 * .25, 70, 10, .34, 3, finest=fin)
    bil = fbm(p + .004 * mid[..., None], 90, 9, .42, 4, "billow", finest=fin)
    fib = fbm(q3 * .35 + q1 * .65, 40, 11, .42, 5, finest=min(fin, 420))        # ice clouds have soft edges
    grainy = torch.exp(.62 * mid + .40 * fine + .30 * bil + .25 * big - .30)           # thick and thin inside every cloud
    clear = blobs(p, ((-76, 38, 9, 1.5), (-84, 31, 9, 1.3), (-79, 25, 6, 1.0), (-87, 43, 7, 1.0), (-100, 33, 9, .8), (-89, 21, 5, .9), (-66, 43, 5, .8), (-73, 40, 4, .9)))
    dry = blobs(p, ((-108, 31, 8, 1.1), (-115, 37, 6, .8), (-102, 38, 7, .8), (-94, 41, 8, .7), (-84, 37, 8, .7), (-82, 40.5, 4, 1.3), (-83, 33, 5, .8), (-79, 35, 4, .7), (-102, 25, 5, .8), (-1, 23, 12, 1.3), (-11, 22, 8, 1.2), (14, 24, 12, 1.3), (-3, 33, 5, .7), (-70, -23, 6, 1.0))).clamp(0, 1.4)
    # small clouds are heaps of round puffs, of every size
    puff = 0
    for size, w, k in ((13., .60, 17), (6., .42, 19), (3.1, .30, 23)):
        if size > 2 * px:
            puff = puff + w * (.66 - worley(p * (KM / size) + .25 * perlin(p * (KM / size * 1.85), k - 1)[..., None], k)[0] * 1.35) / .27
    bil = .35 * bil + .70 * puff
    # --- fronts: a belt of moist air that lay along 33 north three days ago
    la_f = 34.5 + 2.5 * perlin(q3 * 6, 60) * 2
    a = la3 - la_f
    warm = torch.exp(-((a + .8) / 2.6) ** 2)
    env = step(-112., -98., lo3) * (1 - step(-38., -26., lo3))
    core = torch.exp(-((a - .4) / 1.3) ** 2)
    xf = env * (1.9 * warm + 1.0 * core) - 1.05 - .95 * clear - 1.1 * dry + .45 * big + .42 * sm + .05 * fine
    tf = 15 * xf.clamp_min(0) ** 1.75 * grainy + .9 * step(-.45, .35, xf) ** 2 * torch.exp(.6 * mid)
    # --- everywhere: weather that belongs to other lows
    w2 = fbm(q3, 3.2, 3, .6, 21) * .8 + .5 * fbm(q1, 9, 3, .5, 22)
    belt = .30 * step(44., 56., lat) - .45 * step(50., 60., lat) * torch.exp(-((lon + 88) / 24) ** 2) + .25 * step(-24., -36., lat) - .75 * torch.exp(-((lat - 24) / 9) ** 2) - .35 * torch.exp(-((lat + 14) / 12) ** 2) * sea
    xw = w2 * .8 + belt - clear - 1.1 * dry - .42 + .36 * sm + .05 * fine
    tw = 11 * xw.clamp_min(0) ** 1.75 * grainy + .7 * step(-.45, .35, xw) ** 2 * torch.exp(.6 * mid)
    # --- towers near the equator
    itc = torch.exp(-((lat - 6.5 - 2.5 * perlin(p * 4, 41) * 2) / 3.6) ** 2) * (.45 + .55 * sea) + .75 * torch.exp(-((lat + 8) / 9) ** 2) * land
    tow = fbm(p + .01 * big[..., None], 17, 3, .4, 42) * .62 + .5 * fbm(q0, 48, 9, .5, 43, "billow", finest=fin)
    xi = 1.5 * itc + tow - 1.75 - 2.0 * (1 - step(.04, .30, itc))                   # only there: else single white lumps stand over deserts and open sea
    ti = 24 * xi.clamp_min(0) ** 1.35 * grainy ** .7
    deep = tf + tw + ti
    beside = (pool(deep, 330, px) / 5).clamp(0, 1)                                  # 1 beside the big systems
    # --- polar air over the warm sea: open cells, rows near the coast
    cold = step(1.5, 7., a) * (1 - step(63., 72., lat)) * step(20., 27., lat) * sea
    fetch = step(120., 420., -dist)
    pw = q0 * .5 + p * .5
    c1, c2, r1 = worley(pw * 118 + .55 * perlin(p * 150, 7)[..., None] + .30 * perlin(p * 420, 8)[..., None], 11)
    e1, e2, r3 = worley(pw * 74 + .6 * perlin(p * 95, 9)[..., None], 13)
    w1 = torch.exp(-((c2 - c1) / .20) ** 2)
    w3 = torch.exp(-((e2 - e1) / .17) ** 2)
    pick = step(-.5, .7, fbm(q0, 13, 3, .5, 14))
    wall = (w1 * (1 - pick) + w3 * pick) * (.75 + .30 * bil).clamp(.2, 1.3)
    clump = fbm(q0, 26, 5, .5, 15)
    xc = cold * fetch * (.16 + .74 * wall + .26 * (r1 - .5) + .46 * clump + .35 * beside) - .74 + .26 * bil + .22 * fine + .30 * big
    tc = 8.0 * xc.clamp_min(0) ** 1.35 * torch.exp(.45 * bil + .3 * fine) + .5 * step(-.5, .3, xc) ** 2 * cold
    # rows along the wind where the cold air first meets the warm water
    rm = cold * step(70., 230., -dist) * (1 - step(500., 1000., -dist)) * step(-80., -74., lon) * (1 - step(-58., -50., lon))
    tc = tc * (1 - .7 * rm) + streets(p, fine, puff) * rm
    # --- small clouds: fields and clear sea between them, denser towards the big systems
    lats = torch.exp(-((lat - 17) / 11) ** 2) + .8 * torch.exp(-((lat + 17) / 9) ** 2) + .5 * torch.exp(-((lat - 34) / 7) ** 2)
    lats = lats.clamp(0, 1) * (.25 + .75 * sea) * (1 - .8 * clear.clamp(0, 1)) * (1 - .8 * cold)
    f1, f2 = fbm(q0, 9, 3, .5, 31), fbm(q0 * .6 + p * .4, 30, 6, .42, 35)
    field = lats * step(-.25, 2.0, .72 * f1 + .58 * f2 + .9 * beside + .18 - 1.4 * dry)
    field = torch.maximum(field, .85 * blobs(p, ((-73.6, 40.46, .42, 1.0),)))       # a patch beside our lamp, so that the first rows show cloud and sea
    small = .50 * fbm(p, 120, 9, .30, 32, "billow", finest=fin) + .62 * puff
    xt = 2.1 * field ** .8 + .58 * small + .18 * fine - 1.42 - 1.2 * (1 - step(0, .16, field))       # none at all outside the fields
    tt = 4.6 * xt.clamp_min(0) ** 1.3 * torch.exp(.3 * fine) + 1.1 * field ** 1.5 * step(-.9, .5, xt) * torch.exp(.5 * mid)
    # --- grey sheets over the cold land and over the cold sea in the east
    sh = fbm(q1, 8, 3, .5, 51)
    s1, s2, r2 = worley((p * .6 + q0 * .4) * 190 + .5 * perlin(p * 150, 52)[..., None], 53)
    xs = sh * .75 + .12 * step(43., 52., lat) * land - clear * .9 - dry * .8 - .84 + .26 * sm + .55 * torch.exp(-((lat - 30) / 7) ** 2) * step(-32., -20., lon) + .5 * torch.exp(-((lat - 28) / 7) ** 2) * (1 - step(-124., -117., lon)) * sea
    ts = 6.0 * xs.clamp(0, 1.1) ** 1.5 * torch.exp(.42 * mid + .25 * fine + .35 * (r2 - .5) - .55 * s1 + .1) + .5 * step(-.4, .3, xs) ** 2 * torch.exp(.5 * mid)
    low = tc + tt + ts
    if COAST:
        sheet, haze = coast_sheet(p, lat, lon, dist, q0, q1, mid, fine, fin)
        low = low + sheet
    # tops
    zl = 1.0 + 1.6 * (low / 12).clamp(0, 1) ** .6
    zd = 2.5 + 8.5 * (deep / 32).clamp(0, 1) ** .55
    k = deep / (deep + low + 1e-4)
    top = (zl * (1 - k) + zd * k) + (.35 * fine + .35 * bil) * (.3 + .7 * k) * .6
    # --- ice veils: fibres
    jet = env * step(-4.5, -.5, a) * (1 - step(3., 7., a))
    out = (pool(ti, 90, px) / 9).clamp(0, 1)
    soft_front = env * torch.exp(-((a + .6) / 5.0) ** 2)
    xv = fib * .42 + .5 * big + .35 * sm + .8 * jet + .55 * soft_front + .8 * out + .25 * step(40., 60., lat) - clear * .75 - .9 * dry - .62
    veil = 2.2 * xv.clamp_min(0) ** 1.6 * torch.exp(.45 * fib)
    thin = step(.1, 1.7, fbm(q1, 7, 4, .5, 57) + .35 * fib + .7 * beside - .7 * clear - .5 * dry)          # and a breath of it between the systems
    veil = veil + .75 * thin * torch.exp(.75 * fib)
    if COAST:
        veil = veil + haze
    return low + deep, top.clamp_min(.3), veil


def stream(p):
    """stream function of today's wind: lines of equal value run with the wind (rad^2 / day), and the wind itself in rad / day"""
    mu = torch.linspace(-.999, .999, 8192, device=D)
    ang = torch.asin(mu)
    u = 15 * torch.exp(-((ang - .75) / .24) ** 2) + 13 * torch.exp(-((ang + .8) / .26) ** 2) - 7.5 * torch.exp(-((ang - .17) / .2) ** 2) - 4 * torch.exp(-((ang + .2) / .22) ** 2)
    w = u * 86400 / 6.371e6 / torch.cos(ang).clamp_min(.12)
    f = torch.cumsum(w.double(), 0) * (mu[1] - mu[0]).double()
    x = (p[..., 2] + .999) / 1.998 * 8191
    i = x.floor().clamp(0, 8190).long()
    k = x - i
    f = f.float()
    psi = f[i] * (1 - k) + f[i + 1] * k
    for a, b, c, d, r, v, g in WHIRL:
        cen, rr, om = ll(a, b), r / KM, v * 86400 / (r * 1000)
        d2 = (2 - 2 * dot(p, cen)) / (rr * rr)
        psi = psi + om * rr * rr * (.72 * torch.exp(-.5 * d2) + .4167 * (1 + d2) ** -.6)
    return psi


def streets(p, fine, puff, km=16.0, wind=15.0):
    """cloud streets: rows of small round puffs that bend with the wind, about `km` apart, each 5 to 10 times as long as wide, thinner towards both ends"""
    phi = stream(p) / (wind * 86400 / 6.371e6 * km / KM) + .45 * perlin(p * 32, 201) / .27 * .5
    row = torch.floor(phi)
    u = (phi - row - .5) * km
    c = ll(-66, 38)
    e = np.cross([0, 0, 1], c); e /= np.linalg.norm(e)
    n = np.cross(c, e)
    way = e * .93 - n * .37                                        # east-south-east
    a = dot(p, way) * KM
    rnd = lambda k: torch.frac(torch.sin(row * 12.9898 + k * 78.233) * 43758.547).abs()
    zero = torch.zeros_like(a)
    env = perlin(torch.stack([row * 5.37 + .5, a / 92.0, zero + 3.3], -1), 202) / .27
    env = step(.10, 1.45, env + .55 * perlin(p * 22, 203) / .27)                # most of a row is open sea
    j1, j2 = perlin(p * 1150, 204) / .27, perlin(p * 1150, 205) / .27          # outlines are ragged, rows wander a little
    u = u + 1.1 * j1 + 1.5 * perlin(p * 260, 206) / .27
    s = a / 6.4 + rnd(1.0) * 9
    gap = zero + 1
    for o in (-1, 0, 1):                                           # puffs along the row that grow into each other
        i = torch.floor(s) + o
        h = lambda k: torch.frac(torch.sin(i * 41.37 + row * 17.13 + k * 9.71) * 24634.63).abs()
        along = (s - i - .5 - .7 * (h(1) - .5)) * 6.4 + 1.0 * j2
        across = u - 4.6 * (h(2) - .5)
        size = (1.6 + 4.4 * h(3) ** 1.5) * (.55 + .6 * env)
        gap = gap * (1 - (.35 + .6 * h(4)) * torch.exp(-1.1 * (along ** 2 + across ** 2) / (size * size)))
    out = (1 - gap) * (1 + .22 * puff + .22 * fine)
    return 15.0 * env ** .8 * (out - .20).clamp_min(0) ** 1.35


def ground_second(p, lat, lon, high, river, dist, land, fin, m, box):
    """the land as it hung on the sign on 29 December, 22:33. Kept as the measure for how bright every region is (see `level`)"""
    mu = torch.zeros_like(lat)
    wp = norm(p + .012 * torch.stack([fbm(p, 14, 6, .5, 70 + i, finest=fin) for i in range(3)], -1) * .5)
    ws = torch.zeros_like(mu)
    col = torch.zeros(*mu.shape, 3, device=D)
    for i in range(len(L_POS)):
        w = 1 / ((2 - 2 * dot(wp, L_POS[i])) * 3283 + 1.5) ** 3.2
        ws += w
        col += w[..., None] * T(L_COL[i])
    col /= ws[..., None]
    n1 = fbm(p, 60, 9, .28, 71, finest=fin)
    n2 = fbm(p, 24, 10, .3, 72, "ridge", finest=fin)
    crest = fbm(p + .003 * n1[..., None], 46, 9, .55, 73, "ridge", finest=fin)
    hgt = high * (.62 + .30 * crest).clamp_min(.05) + .10 * n1 + .12 * n2 * (high * .4 + .3)
    n3 = fbm(p + .0035 * torch.stack([n1, n2, -n1], -1), 130, 9, .22, 90, "ridge", finest=fin)
    col = col * torch.exp(.09 * n1 + .15 * n2 + .19 * n3 - .22 * (hgt - .35).clamp(0, 1.4))[..., None] * (1 + T([.05, .0, -.05]) * fbm(p, 90, 6, .3, 74, finest=fin)[..., None])
    rock = step(1.4, 3.0, hgt)
    col = col * (1 - .5 * rock[..., None]) + .5 * rock[..., None] * T([.16, .135, .105])
    rv = step(.15, .8, river) * land
    col = col * (1 - .55 * rv[..., None]) + .55 * rv[..., None] * T([.050, .058, .036])
    # towns are pale grey patches with ragged edges
    for lo, la, km in ((-73.95, 40.75, 26), (-74.2, 40.8, 24), (-75.15, 39.98, 20), (-71.08, 42.36, 18), (-76.6, 39.3, 13), (-77.03, 38.92, 18), (-73.0, 41.25, 9), (-72.7, 41.77, 9), (-75.98, 36.85, 11), (-87.75, 41.85, 26), (-83.1, 42.35, 20),
                       (-81.7, 41.45, 13), (-79.45, 43.7, 16), (-84.4, 33.75, 20), (-80.85, 35.2, 12), (-80.0, 40.45, 12), (-73.6, 45.5, 14), (-90.25, 38.65, 15), (-84.5, 39.1, 12), (-86.15, 39.78, 12), (-77.45, 37.55, 9), (-78.7, 35.8, 11)):
        ur = torch.exp(-(2 - 2 * dot(p, ll(lo, la))) * KM ** 2 / (2 * (km * .75) ** 2)) * (1 + .35 * n1 + .28 * n3)
        col = col + (step(.35, 1.0, ur) * .55)[..., None] * (T([.118, .114, .101]) - col)
    # snow
    froz = tex(m['frozen'], lon, lat, box)
    inland = step(0, 500, dist)
    sn = (lat - 45.5) * .22 + .35 * (hgt - .3) + .5 * fbm(p, 16, 9, .4, 75, finest=fin) * .6 + .5 * (inland - .5) + .4 * torch.exp(-((lon + 97) / 9) ** 2) + 1.2 * step(1.9, 3.1, hgt) * step(30, 38, lat.abs()) + step(4.3, 5, hgt)
    sn = sn - 1.6 * step(-14, -8, lon) * (1 - step(1.2, 2.2, hgt)) * (1 - step(58, 63, lat)) + 3 * step(59, 62, lat) * step(-58, -50, lon) * (1 - step(-18, -12, lon))
    snow = step(-.12, .40, sn + .14 * n3 + .08 * n1)
    wood = 1.12 * torch.exp(-((lat - 52.5) / 7.0) ** 4) * (1 - .75 * torch.exp(-(((lon + 106) / 9) ** 2 + ((lat - 51.5) / 3.5) ** 2)))
    wood = (wood * (.80 + .20 * fbm(p, 50, 8, .3, 76, finest=fin) + .10 * n3)).clamp(0, .96) * (1 - .8 * step(1.5, 2.4, hgt)) * (1 - step(-60, -56, lon) * step(58, 60, lat))
    wood = wood * (1 - .92 * step(.3, .7, froz))
    snowc = T([.65, .69, .745]) * torch.exp(.15 * n1 + .07 * n3 + .08 * n2).clamp(.55, 1.2)[..., None] * (1 - .92 * wood[..., None]) + T([.042, .050, .040]) * .92 * wood[..., None]
    col = col * (1 - snow[..., None]) + snowc * snow[..., None]
    tb2 = NORTH * .72 + EAST * .69
    fold = fbm(p - T(tb2) * (dot(p, tb2) * .86)[..., None], 230, 4, .25, 92, "ridge", finest=fin)
    app = torch.exp(-((lon + 78.2 - (lat - 40) * 1.05) / 2.1) ** 2) * step(33.5, 35.5, lat) * (1 - step(41.3, 42.3, lat))
    hgt = hgt + .14 * app * fold
    col = col * torch.exp(-.16 * app * fold)[..., None]
    col = col * T([.86, .87, .84])
    return col, hgt, n1


REL = {}
_e = np.cross([0, 0, 1], ll(2, 23)); _e /= np.linalg.norm(_e)
DRAW = _e * .78 + np.cross(ll(2, 23), _e) * .62                 # the way of the trade wind over the Sahara


def relief(lon, lat):
    """what running water made of the land (relief.py): height km, log10 of the area that drains through (km2), salt lakes, height over the ground around it (15 km, 60 km), flood plain, how much of all this there is"""
    if not REL:
        for n in ("north", "south", "africa"):
            f = np.load(DIR + f"relief_{n}.npz")
            z, a, salt = (torch.as_tensor(f[k].astype(np.float32), device=D) for k in ("z", "area", "salt"))
            la = torch.log10(a.clamp_min(1))
            REL[n] = torch.stack([z, la, salt, z - soften(z, 4), z - soften(z, 16), soften(((la - 3.6) / 1.8).clamp(0, 1), 2.2)]), f["box"]
    out, ws = torch.zeros((6,) + lat.shape, device=D), torch.zeros_like(lat)
    for t, b in REL.values():
        w = step(b[0], b[0] + 2.5, lon) * (1 - step(b[1] - 2.5, b[1], lon)) * step(b[2], b[2] + 2.5, lat) * (1 - step(b[3] - 2.5, b[3], lat))
        if float(w.max()) > 0:
            g = torch.stack([(lon - b[0]) / (b[1] - b[0]) * 2 - 1, 2 * (b[3] - lat) / (b[3] - b[2]) - 1], -1)[None]
            out += w * torch.nn.functional.grid_sample(t[None], g.float(), mode="bicubic", padding_mode="border", align_corners=False)[0]
            ws += w
    return out / ws.clamp_min(1), ws.clamp(0, 1)                               # where two windows overlap: their mean


def stairs(x, k, soft=.16):
    """a soft field becomes patches of even tone with irregular, fairly sharp borders; every step has its own random tone, -1..1"""
    y = x * k
    i = torch.floor(y)
    f = step(.5 - soft, .5 + soft, y - i)
    r = lambda n: torch.frac(torch.sin(n * 91.17 + k * 7.31) * 43758.547).abs() * 2 - 1
    return r(i) * (1 - f) + r(i + 1) * f


def mix(a, b, k):
    return a + (T(b) - a) * k[..., None]


def ground(p, lat, lon, high, river, dist, land, fin, m, box):
    """colour of the land with its snow, height (km) for light and shade"""
    vec = lambda f, o, h, s: torch.stack([fbm(p, f, o, h, s + i, finest=fin) for i in range(3)], -1)
    (h, la, salt, over, wide, flood), there = relief(lon, lat)
    warp = vec(26, 7, .5, 170)
    # what the country is like at large
    wp, ws, col = norm(p + .006 * warp), torch.zeros_like(lat), torch.zeros(*lat.shape, 3, device=D)
    for i in range(len(L_POS)):
        w = 1 / ((2 - 2 * dot(wp, L_POS[i])) * 3283 + 1.5) ** 3.2
        ws += w
        col += w[..., None] * T(L_COL[i])
    col /= ws[..., None]
    lum = col.mean(-1)
    dry = step(.115, .165, lum)
    sahara = step(.17, .25, lum) * step(-20, -17, lon) * step(12, 16, lat)
    n1 = fbm(p, 60, 9, .28, 71, finest=fin)
    n2 = fbm(p, 200, 6, .35, 171, finest=fin)
    crest = fbm(p + .003 * n1[..., None], 90, 8, .55, 73, "ridge", finest=fin)
    old = high * (.62 + .30 * crest).clamp_min(.05)
    h = h.clamp_min(0) * there + old * (1 - there)
    hill = (h * .6).clamp(.04, 1)
    hgt = h + .055 * crest * hill + .012 * n2 * hill.sqrt()
    low = (-wide * 6).clamp(0, 1)                                              # 1 in deep wide valleys
    # rock and soil: patches of every size, the borders follow the height as layers of rock do
    f1 = fbm(p + .010 * warp, 19, 7, .75, 172, finest=fin) + .5 * h
    f2 = fbm(p + .004 * warp, 58, 7, .60, 173, finest=fin) + 1.2 * over
    f3 = fbm(p + .002 * warp, 170, 5, .50, 174, finest=fin)
    s1, s2, s3 = stairs(f1, 2.1), stairs(f2, 1.9), stairs(f3, 1.4, .25)
    tone = .20 * s1 + .17 * s2 + .11 * s3 + .06 * n2
    tint = .5 * stairs(f1 + 9, 2.6) + .5 * stairs(f2 + 9, 1.5)
    col = col * torch.exp((.45 + .75 * dry) * tone)[..., None] * (1 + T([.085, .0, -.105]) * (tint * (.5 + .5 * dry))[..., None])
    # deserts of sand: orange seas of dunes with streaks along the trade wind between dark stony plains
    drawn = p - T(DRAW) * (dot(p, DRAW) * .82)[..., None]                          # noise drawn out from north-east to south-west
    dune = fbm(drawn, 150, 5, .35, 181, "ridge", finest=fin)
    streak = fbm(drawn, 60, 5, .5, 182, finest=fin)
    sand = step(.05, .30, fbm(p + .012 * warp, 12, 6, .7, 183, finest=fin) - .9 * step(.25, .8, h) + .10 * streak)
    stony = mix(mix(col, (.345, .255, .158), torch.full_like(lat, .5)) * torch.exp(.5 * tone + .07 * streak)[..., None], (.150, .118, .092), .75 * step(.35, 1.0, h + .12 * s2))
    sea_ = (T([.505, .362, .196]) * torch.exp(.10 * dune + .05 * streak + .12 * s1)[..., None])
    col = col * (1 - sahara[..., None]) + (stony * (1 - sand[..., None]) + sea_ * sand[..., None]) * sahara[..., None]
    # woods on dry mountains, bare rock above them
    west = dry * (1 - sahara)
    wood = west * step(.95, 1.45, h + .14 * n1 + .10 * s2 + .5 * over) * (1 - step(2.7, 3.2, h)) * (.45 + .55 * step(-.5, .3, f2)) * step(26, 31, lat.abs())
    col = mix(col, (.050, .055, .034), .74 * wood)
    rock = step(2.6, 3.3, h + .1 * crest)
    col = mix(col, (.165, .142, .115), .6 * rock)
    # wet country: woods on the hills and along the rivers, fields between them
    wet = (1 - dry) * step(23, 27, lat) * (1 - step(48, 52, lat))
    farm = blobs(p, ((-92, 41.5, 4.5, 1.1), (-86, 40.5, 3.0, 1.0), (-98, 44, 4.0, 1.0), (-99, 38, 4.0, .9), (-101, 34, 2.6, .8), (-100, 48.5, 3.5, .9), (-107, 51.5, 4.0, 1.0), (-90.6, 34.5, 1.7, 1.1), (-119, 46.8, 1.3, .9), (-120.6, 37, 1.6, .9), (2, 48, 5, .9), (-62, -34, 5, .9))).clamp(0, 1)
    ff = .55 * fbm(p + .003 * warp, 46, 7, .45, 184, finest=fin) + .40 * f3 - 2.2 * step(.22, .55, h + .6 * over) + 1.3 * farm + .5 * flood - .35
    field = step(-.18, .18, ff)
    col = col * (1 + wet * (.42 * field - .30 * (1 - field)))[..., None]
    col = col * (1 + (wet * (1 - field))[..., None] * T([-.10, .03, -.08]))
    # fields: squares of a county, a farm, in rows from west to east
    def squares(km, k):
        v = lat * 111.2 / km
        u = lon * 111.2 * torch.cos(torch.deg2rad(torch.floor(v) * km / 111.2)) / km + .37 * torch.floor(v)
        i, j = torch.floor(u), torch.floor(v)
        return torch.frac(torch.sin(i * 12.9898 + j * 78.233 + k * 37.719) * 43758.547).abs() - .5
    q1, q2_, q3_ = squares(15.5, 1.), squares(7.3, 2.), squares(23., 3.)
    plot = farm * step(-.5, .3, ff) * (1 - .8 * step(.8, 1.2, h))
    col = col * torch.exp(plot * (.42 * q1 + .46 * q2_ + .26 * q3_))[..., None] * (1 + plot[..., None] * T([-.10, .10, -.05]) * (q3_ + q1)[..., None])
    # rivers: green threads in dry country, dark woods along them elsewhere; the larger the wider
    thin, thick = step(2.9, 4.1, la), step(4.0, 5.3, la)
    k = (.26 * thin + .40 * thick + .24 * flood) * there * (1 - .75 * sahara)
    col = mix(col, (.064, .069, .038), (k * (.55 + .45 * dry) * (1 - .5 * step(2.4, 3.0, h))).clamp(0, .85))
    col = mix(col, (.34, .28, .19), .30 * thin * sahara * there)                    # dry river beds are pale
    rv = step(.15, .8, river) * land
    col = mix(col, (.050, .058, .036), .55 * rv)
    # salt lakes in basins without a way out
    col = mix(col, (.47, .44, .385), (.9 * salt * dry * (.75 + .25 * n2)).clamp(0, .9))
    col = col * torch.exp(-1.1 * (-over).clamp(0, .35) - .25 * low * dry)[..., None]              # less sky in the valleys
    for lo, la_, km in ((-73.95, 40.75, 26), (-74.2, 40.8, 24), (-75.15, 39.98, 20), (-71.08, 42.36, 18), (-76.6, 39.3, 13), (-77.03, 38.92, 18), (-73.0, 41.25, 9), (-72.7, 41.77, 9), (-75.98, 36.85, 11), (-87.75, 41.85, 26), (-83.1, 42.35, 20),
                        (-81.7, 41.45, 13), (-79.45, 43.7, 16), (-84.4, 33.75, 20), (-80.85, 35.2, 12), (-80.0, 40.45, 12), (-73.6, 45.5, 14), (-90.25, 38.65, 15), (-84.5, 39.1, 12), (-86.15, 39.78, 12), (-77.45, 37.55, 9), (-78.7, 35.8, 11)):
        ur = torch.exp(-(2 - 2 * dot(p, ll(lo, la_))) * KM ** 2 / (2 * (km * .75) ** 2)) * (1 + .35 * n1 + .28 * n2)
        col = mix(col, (.118, .114, .101), step(.35, 1.0, ur) * .55)                 # towns: pale grey patches with ragged edges
    # snow: it lies longer on the heights and in the woods' clearings, valleys and lee sides are bare; its border is torn at every size
    froz = tex(m["frozen"], lon + .05 * n1, lat + .03 * n2, box)
    inland, hs = step(0, 500, dist), (h - .12).clamp_min(0)
    torn = .30 * fbm(p + .006 * warp, 15, 9, .42, 75, finest=fin) + .20 * f2 + .12 * s2 + .10 * f3 + .10 * n2 + 1.1 * over - .22 * flood
    sn = (lat - 45.5) * .22 + .30 * (hs - .2) + .5 * (inland - .5) + .4 * torch.exp(-((lon + 97) / 9) ** 2) + 1.3 * step(2.1, 3.0, h + .3 * over) * step(30, 38, lat.abs()) + step(4.3, 5, h) + torn
    sn = sn - 1.6 * step(-14, -8, lon) * (1 - step(1.6, 2.4, h)) * (1 - step(58, 63, lat)) + 3 * step(59, 62, lat) * step(-58, -50, lon) * (1 - step(-18, -12, lon))
    snow = step(-.05, .14, sn) * (.62 + .38 * step(.05, .75, sn))                 # thin and patchy at the border: the ground shows
    north = 1.12 * torch.exp(-((lat - 52.5) / 7.0) ** 4) * (1 - .75 * torch.exp(-(((lon + 106) / 9) ** 2 + ((lat - 51.5) / 3.5) ** 2)))
    burnt = step(.55, .75, stairs(fbm(p + .004 * warp, 36, 5, .5, 185, finest=fin), 2.3, .06))        # where the forest has burnt the snow lies open
    trees = north * (.74 + .26 * fbm(p + .002 * warp, 70, 8, .32, 76, finest=fin) + .16 * s2 + .10 * n2 + .25 * (-over * 4).clamp(-.5, .5)) * (1 - .62 * burnt)
    trees = trees.clamp(0, .94) * (1 - .8 * step(1.9, 2.6, h)) * (1 - step(-60, -56, lon) * step(58, 60, lat))
    trees = trees * (1 - .80 * step(.35, .75, froz)) * (1 - .55 * step(4.0, 4.7, la) * there)          # frozen lakes and rivers
    drift = .10 * n1 + .07 * n2 + .10 * s1 + .06 * s3 + .10 * fbm(drawn, 110, 6, .35, 186, finest=fin) * step(56, 62, lat)
    snowc = T([.66, .695, .745]) * (torch.exp(drift) * (1 - .9 * (-over).clamp(0, .3))).clamp(.5, 1.2)[..., None]
    snowc = snowc * (1 - .92 * trees[..., None]) + T([.040, .048, .038]) * .92 * trees[..., None]
    col = col * (1 - snow[..., None]) + snowc * snow[..., None]
    # the long folds of the Appalachians
    tb2 = NORTH * .72 + EAST * .69
    fold = fbm(p - T(tb2) * (dot(p, tb2) * .86)[..., None], 230, 4, .25, 92, "ridge", finest=fin)
    app = torch.exp(-((lon + 78.2 - (lat - 40) * 1.05) / 2.1) ** 2) * step(33.5, 35.5, lat) * (1 - step(41.3, 42.3, lat))
    hgt = hgt + .14 * app * fold
    return col * torch.exp(-.13 * app * fold)[..., None] * T([.86, .87, .84]) * level_map(p)[..., None], hgt, n1


def level_map(p):
    """how much the new land has to be brightened or darkened, region by region (some 500 km), to be as bright as the old one: earth.py level"""
    f = DIR + "level.npy"
    if not os.path.exists(f) or LEVELS[0] is False:
        return torch.ones(p.shape[:-1], device=D)
    if LEVELS[0] is None:
        LEVELS[0] = torch.as_tensor(np.load(f).astype(np.float32), device=D)
    x, y = project(p)
    return torch.nn.functional.grid_sample(LEVELS[0][None, None], torch.stack([x / 3.3, -y / 3.3], -1)[None], mode="bicubic", padding_mode="border", align_corners=False)[0, 0]


LEVELS = [None]


NEW = True                                                      # False: the land of 29 December


def render(x0, x1, y0, y1, ppm, log=print, only=None):
    t00 = time.time()
    W, H = int(round((x1 - x0) * ppm)), int(round((y1 - y0) * ppm))
    lut = lut_sun()
    ax = x0 + (torch.arange(W, device=D) + .5) / ppm
    ay = y1 - (torch.arange(H, device=D) + .5) / ppm
    Y, X = torch.meshgrid(ay, ax, indexing="ij")
    k = TANR / R_SIGN
    d = norm(-T(C) + (X * k)[..., None] * T(EAST) + (Y * k)[..., None] * T(NORTH))
    o = T(C * FAR)
    b = dot(d, C * FAR)
    dd2 = (FAR ** 2 - b * b)                                    # nearest approach squared
    near2 = ((o + d * (-b)[..., None]) ** 2).sum(-1)
    hit = near2 < 1
    th = -b - torch.sqrt((1 - near2).clamp_min(0))
    p = norm(o + d * th[..., None])
    lat = torch.rad2deg(torch.asin(p[..., 2].clamp(-1, 1)))
    lon = torch.rad2deg(torch.atan2(p[..., 1], p[..., 0]))
    px = KM * k * (FAR - 1) / ppm                               # km per point in the middle
    fin = KM / px / 2.2
    # maps
    m = maps()
    box = (-180, 180, -60, 90)
    water = tex(m["water"], lon, lat, box)
    nb = (-84, -60, 32, 48)
    if px < 3:
        inn = (step(-84, -83.5, lon) * (1 - step(-60.5, -60, lon)) * step(32, 32.3, lat) * (1 - step(47.7, 48, lat)))
        water = water * (1 - inn) + inn * tex(m["wn"], lon, lat, nb)
    dist = tex(m["dist"], lon, lat, box)
    high = tex(m["high"], lon, lat, box)
    river = tex(m["river"], lon, lat, box)
    water = step(.5 - .22, .5 + .22, water)
    land = 1 - water
    # air of the last days
    hh, ww = H // 2, W // 2
    if max(hh, ww) > 3000:
        f = 3000 / max(hh, ww)
        hh, ww = int(hh * f), int(ww * f)
    ps = norm(torch.nn.functional.interpolate(p.permute(2, 0, 1)[None], (hh, ww), mode="bilinear", align_corners=False)[0].permute(1, 2, 0))
    q = trace(ps, [.3, 1.2, 3.2])
    q = {a: norm(up(v, H, W)) for a, v in q.items()}
    log(f"traced {time.time() - t00:.1f} s, {W}x{H}, {px:.2f} km per point")
    tau, top, veil = clouds(p, lat, lon, dist, land, q, px)
    del q
    D == "cuda" and torch.cuda.empty_cache()
    log(f"clouds {time.time() - t00:.1f} s")
    mu = dot(p, S)
    st = norm(T(S) - p * mu[..., None])                          # direction to the sun along the ground

    def look_up(maps, km):
        s = norm(p + st * (km / KM)[..., None])
        a, b2 = project(s)
        g = torch.stack([(a - x0) / (x1 - x0) * 2 - 1, (y1 - b2) / (y1 - y0) * 2 - 1], -1)[None]
        return torch.nn.functional.grid_sample(maps, g, padding_mode="border", align_corners=False)[0]

    # shadows: walk towards the sun
    pack = torch.stack([tau, top])[None]
    slope = (mu.clamp_min(.045) / torch.sqrt((1 - mu * mu).clamp_min(1e-4)))     # height won per km
    def shadow(start, n=16):
        s = torch.zeros_like(mu)
        reach = ((13 - start).clamp_min(0) / slope).clamp(max=230)
        for i in range(n):
            u = ((i + .7) / n) ** 1.6 * reach
            a = look_up(pack, u)
            over = step(-.4, 1.2, a[1] - start - u * slope)
            s = torch.maximum(s, over * (1 - torch.exp(-a[0] * .16)))
        return s
    sh_g = shadow(torch.zeros_like(mu) + .0)
    sh_c = shadow(top)
    # form of the cloud tops
    def slope_light(z, gain):
        e = px * 1.0
        dz = (look_up(z[None, None], torch.full_like(mu, e))[0] - look_up(z[None, None], torch.full_like(mu, -e))[0]) / (2 * e)
        return -dz * gain
    zt = top * (1 - torch.exp(-tau * .35))
    rel = slope_light(zt, 1.0)
    log(f"shadows {time.time() - t00:.1f} s")

    # ------------ ground
    col, hgt, n1 = (ground if NEW else ground_second)(p, lat, lon, high, river, dist, land, fin, m, box)
    if only == "ground":
        return col, land * hit, hit
    rg = slope_light(hgt, 5.0 if NEW else 7.0)
    mg = (mu + rg.clamp(-.55, .5)).clamp_min(0)
    # sea
    depth = -dist
    lime = step(-90, -86, lon) * (1 - step(-70, -62, lon)) * step(14, 19, lat) * (1 - step(27, 30, lat))
    shelf = torch.exp(-depth.clamp_min(0) / 70) * .7 + .3 * torch.exp(-depth.clamp_min(0) / 14)
    pat = fbm(p, 30, 9, .4, 77, finest=fin)
    curl = fbm(p + .02 * torch.stack([perlin(p * 30, 81), perlin(p * 30, 82), perlin(p * 30, 83)], -1), 24, 9, .45, 78, finest=fin)
    green = (step(33, 47, lat) * .55 + .35 * shelf + .12 * curl).clamp(0, 1.2)
    seac = T([.0035, .0105, .030]) * (1 - green[..., None]) + T([.0050, .0190, .0265]) * green[..., None]
    seac = seac * .82 * torch.exp(.18 * curl)[..., None]
    seac = seac + (shelf * (.35 + .25 * pat).clamp_min(0) * (1 - step(48, 55, lat)))[..., None] * T([.010, .028, .024])
    # shallows: from the deep over blue-green to pale sand, with channels, grass and sand waves
    w_ = [fbm(p, 55, 6, .45, 79 + 11 * i, finest=fin) for i in range(2)]
    bank = tex(m["bank"], lon + .16 * w_[0], lat + .16 * w_[1], box)
    grass = fbm(p + .004 * torch.stack([w_[0], w_[1], -w_[0]], -1), 100, 8, .35, 80, finest=fin)
    sand = fbm(p + .003 * torch.stack([w_[1], -w_[0], w_[0]], -1), 210, 6, .3, 84, "ridge", finest=fin)
    e = bank * (1.24 + .15 * grass + .12 * w_[1])
    for lo_, hi_, k_, c_ in ((.05, .45, .85, (.0048, .034, .056)), (.30, .85, .85, (.014, .078, .100)), (.62, 1.25, .8, (.050, .160, .165)), (1.0, 1.6, .7, (.12, .25, .22))):
        k_ = k_ * step(lo_, hi_, e + (.16 * sand * bank if lo_ > .5 else 0))
        seac = seac * (1 - k_[..., None]) + k_[..., None] * T(c_)
    mud = torch.exp(-(2 - 2 * dot(p, ll(-89.6, 29.1))) * 3283 / 1.6) + torch.exp(-(2 - 2 * dot(p, ll(-49.5, 1.5))) * 3283 / 12) + .8 * torch.exp(-(2 - 2 * dot(p, ll(-60, 9))) * 3283 / 4)
    mud = (mud * (.7 + .4 * pat)).clamp(0, 1)
    seac = seac * (1 - .7 * mud[..., None]) + .7 * mud[..., None] * T([.075, .072, .042])
    ice = step(.0, .5, torch.maximum((lat - 66.5) * .16, 1.15 * torch.exp(-(((lon + 88) / 9) ** 2 + ((lat - 58.5) / 5.5) ** 2))) + .25 * pat - .35 - 1.2 * step(-58, -45, lon) * (1 - step(75, 80, lat)) - 2 * step(-30, -10, lon) * (1 - step(80, 84, lat)))
    w1, w2, _ = worley(p * 170 + .4 * perlin(p * 90, 85)[..., None], 86)
    ice = ice * (.55 + .45 * step(.02, .12, w2 - w1)) * (.8 + .2 * step(-1, 1, n1))
    seac = seac * (1 - ice[..., None]) + ice[..., None] * T([.55, .61, .675])
    # glitter of the sun
    v = -d
    hv = norm(v + T(S))
    ca = (hv * p).sum(-1).clamp(.05, 1)
    rough = .030 * torch.exp(.35 * fbm(p, 12, 7, .5, 88, finest=fin))
    pd = torch.exp(-(1 - ca * ca) / (ca * ca) / rough) / (math.pi * rough * ca ** 4)
    vh = (v * hv).sum(-1).clamp(0, 1)
    fr = .02 + .98 * (1 - vh) ** 5
    muv = (v * p).sum(-1).clamp_min(.03)
    glint = math.pi * fr * pd / (4 * muv) * (mu > 0) * (1 - ice) * .28

    floor_ = col * land[..., None] + seac * water[..., None]
    sun_g = sun_at(lut, torch.full_like(mu, .1), mu)
    sky = (torch.exp(-1.8 / (mu.clamp_min(0) + .12)) * 1.1)[..., None] * T([.09, .14, .24]) + (step(-.12, .15, mu) * .010)[..., None] * T([.5, .8, 1.5])
    light = sun_g * ((mg * land + mu.clamp_min(0) * water) * (1 - .93 * sh_g))[..., None] + sky
    Lg = floor_ * light + (glint * water * (1 - sh_g))[..., None] * sun_g
    # cloud
    g1 = .085
    al = g1 * tau / (1 + g1 * tau)
    al = al * (1 + .10 * (1 - mu.clamp(0, 1)))
    seen = 1 - torch.exp(-tau * .30 / muv.clamp_min(.25))
    mc = (mu + (rel * 2.4).clamp(-.5, .5) * step(-.05, .45, mu) ).clamp_min(0) * .72 + .28 * mu.clamp_min(0)
    sun_c = sun_at(lut, top, mu)
    Lc = al.clamp(0, .92)[..., None] * (sun_c * (mc * (1 - .62 * sh_c * step(.0, .5, mu)))[..., None] * 1.05 + sky * 1.9)
    # what is under a thin cloud still shows through it
    thru = ((1 - al) ** 2)[..., None]
    L = Lg * thru + Lc
    # ice veil
    av = .13 * veil / (1 + .13 * veil) * 1.2
    sun_v = sun_at(lut, torch.full_like(mu, 10.), mu)
    L = L * ((1 - av) ** 2)[..., None] + av[..., None] * sun_v * mu.clamp_min(0)[..., None] * T([.98, 1., 1.03]) + av[..., None] * sky
    # air: full path to the ground, less over high clouds
    r_top = 1 + TOP / KM
    tb = torch.sqrt((r_top ** 2 - near2).clamp_min(0))
    t_in, t_out = -b - tb, torch.where(hit, th, -b + tb)
    inair = near2 < r_top ** 2
    A = torch.zeros(H, W, 3, device=D)
    Tr = torch.ones(H, W, 3, device=D)
    rows = max(1, int(6e6 // W))
    for y in range(0, H, rows):
        s = slice(y, y + rows)
        A[s], Tr[s] = air(lut, o, d[s], t_in[s], t_out[s])
        # the rim itself: a point that is half ground, half air
    A[~inair], Tr[~inair] = 0, 1
    hz = (top * (al / .5).clamp(0, 1)).clamp(0, 14) * step(.02, .34, mu)     # where the sun is low the haze lies in front of the clouds too
    part = torch.exp(-hz / HR)[..., None]
    A2 = A * part
    Tr2 = Tr ** part
    img = torch.where(hit[..., None], L * Tr2 + A2, A)
    img = torch.where(inair[..., None], img, torch.zeros_like(img))
    # the dark side: a last blue of dusk, clouds in the light of the moon, the thin glowing rim of the air (it runs round the whole globe)
    white = (al + .6 * av).clamp(0, .9)
    dusk = torch.exp((mu * 9).clamp(max=0)) * (1 - step(.0, .32, mu)) * .024
    dark = (white * .0150 + .0013)[..., None] * T([.60, .78, 1.15]) * (.45 + .55 * muv)[..., None] + (dusk * (.35 + white))[..., None] * T([.45, .75, 1.4])
    rim = .00075 / ((v * p).sum(-1).clamp_min(0) + .030)
    over = ((near2.clamp_min(1).sqrt() - 1) * KM)
    rim = torch.where(hit, rim, .025 * torch.exp(-over / 13))
    img = img + dark * hit[..., None] + rim[..., None] * T([.26, .58, 1.30])
    # towns at night
    night = (1 - step(-.10, .06, mu)) * hit * land * (1 - (al * 1.6).clamp(0, .95))
    from pixel import geo
    lamp = torch.zeros_like(mu)
    tw = geo.TOWNS
    rng = np.random.default_rng(3)
    pop = [(a, b2, 1.0, 0) for a, b2 in tw]
    for a, b2 in tw:
        for _ in range(16):
            pop.append((a + rng.normal() * 2.4, b2 + rng.normal() * 1.7, .05 + .35 * rng.random() ** 3, 1))
    for a, b2, w, _ in pop:
        c = ll(a, b2)
        if c @ S > .1 or c @ C < .12:
            continue
        xx, yy = where(a, b2)
        i, j = int((xx - x0) * ppm), int((y1 - yy) * ppm)
        r = int(max(3, 60 / px))
        if i < -r or j < -r or i > W + r or j > H + r:
            continue
        sl = (slice(max(0, j - r), max(0, j + r)), slice(max(0, i - r), max(0, i + r)))
        dk = torch.sqrt((2 - 2 * dot(p[sl], c)).clamp_min(0)) * KM
        lamp[sl] += w * torch.exp(-(dk / (5 + 9 * w)) ** 1.3)
    grain = torch.exp(1.1 * fbm(p, 420, 4, .1, 91, finest=fin * 1.3))
    img = img + (lamp * grain * night)[..., None] * T([1.0, .62, .28]) * .42 * Tr
    img = img * 1.0
    log(f"done {time.time() - t00:.1f} s" + (f", {torch.cuda.max_memory_allocated() / 2**30:.1f} GB on the card" if D == "cuda" else ""))
    return img.clamp_min(0)


GAIN = 2.5


def show(im, out, gain=GAIN, wide=1600):
    """linear picture on the card -> jpg with the film's colours (table from lut.py)"""
    from PIL import Image
    f = max(1, int(round(im.shape[1] / wide)))
    x = (im.permute(2, 0, 1)[None].float() * gain)
    if f > 1:
        x = torch.nn.functional.avg_pool2d(x, f)
    x = ((torch.log2(x.clamp(2 ** -12, 2 ** 5)) + 12) / 17 * 2 - 1)[0].permute(1, 2, 0)[None, None]
    t = torch.as_tensor(np.load(DIR + "agx.npy"), device=D).permute(3, 0, 1, 2)[None]
    y = torch.nn.functional.grid_sample(t, x, align_corners=True, padding_mode="border")[0, :, 0].permute(1, 2, 0)
    Image.fromarray((y.clamp(0, 1) * 255 + .5).byte().cpu().numpy()).save(out, quality=92)


def tiled(x0, x1, y0, y1, ppm, ss=1, side=2112, turn=9):
    """a large picture in tiles, ss times finer and averaged. Small enough for the second place on the card (6 to 7 GB); lets others in after `turn` tiles"""
    f = ppm * ss
    W, H = int(round((x1 - x0) * ppm)), int(round((y1 - y0) * ppm))
    step_, edge = side // ss, int(math.ceil(250 / (KM / R_SIGN / f) / ss))                 # edge: 250 km, as far as a shadow reaches
    out = np.zeros((H, W, 3), np.float16)
    jobs = [(i, j) for j in range(0, H, step_) for i in range(0, W, step_)]
    t0 = time.time()
    for n in range(0, len(jobs), turn):
        with card(small=True), torch.no_grad():
            for i, j in jobs[n:n + turn]:
                i1, j1 = min(W, i + step_), min(H, j + step_)
                a, b, c, d = i - edge, i1 + edge, j - edge, j1 + edge
                im = render(x0 + a / ppm, x0 + b / ppm, y1 - d / ppm, y1 - c / ppm, f, log=lambda *_: None)
                if ss > 1:
                    im = torch.nn.functional.avg_pool2d(im.permute(2, 0, 1)[None], ss)[0].permute(1, 2, 0)
                out[j:j1, i:i1] = im[edge:edge + j1 - j, edge:edge + i1 - i].half().cpu().numpy()
                del im
            print(f"{min(n + turn, len(jobs))} of {len(jobs)} tiles, {time.time() - t0:.0f} s, {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB on the card", flush=True)
            _MAPS.clear()
            torch.cuda.empty_cache()
    return out


def shows(im, what, name):
    """whole and a few pieces at full size"""
    im = torch.as_tensor(im, device=D)
    o = "/root/worlds/out/pixel/" + name
    show(im, o + ".jpg")
    H, W = im.shape[:2]
    w = WIN[what]
    for n, (x, y) in enumerate(CROPS[what]):
        i, j, h = int((x - w[0]) / (w[1] - w[0]) * W), int((w[3] - y) / (w[3] - w[2]) * H), 700
        i, j = min(max(i, h), W - h), min(max(j, 450), H - 450)
        show(im[j - 450:j + 450, i - h:i + h], f"{o}_{n}.jpg", wide=99999)


NY = where(-73.62, 40.28)                                       # near our lamp: blue sea just off New York
WIN = {"globe": (-3.3, 3.3, -3.3, 3.3), "near": (NY[0] - 1.15, NY[0] + 1.15, NY[1] - .72, NY[1] + .72)}
CROPS = {"globe": ((-1.31, -.12), (-.35, -1.0), (2.0, -1.4), (-2.3, .1), (.9, .9)), "near": [(NY[0] - .23, NY[1] + .07), (NY[0] + .28, NY[1] + .17), (NY[0], NY[1]), (NY[0] + .69, NY[1] - .07)]}


TRY = ((-110, 38), (-90, 40), (-86, 52), (-9, 24), (-103, 23), (-62, 2))      # west, middle, Canada, Sahara, Mexico, Amazon


def level():
    """compares old and new land without light and cloud, region by region -> level.npy (see level_map)"""
    global NEW
    LEVELS[0] = False
    out = []
    for NEW in (False, True):
        c, land, hit = render(-3.3, 3.3, -3.3, 3.3, 200, only="ground")
        c = (c * land[..., None]).permute(2, 0, 1)[None]
        c, w = (torch.nn.functional.avg_pool2d(v, 10) for v in (c, land[None, None]))
        out.append((soften(c.mean(1)[0], 5), soften(w[0, 0], 5)))
    k = (out[0][0] / out[1][0].clamp_min(1e-4)).clamp(.55, 1.8)
    k = torch.where(out[0][1] > .02, k, torch.ones_like(k))
    print("LEVEL new land times", k[out[0][1] > .3].mean().item(), k[out[0][1] > .3].min().item(), k[out[0][1] > .3].max().item(), flush=True)
    np.save(DIR + "level.npy", k.cpu().numpy())
    LEVELS[0] = None


def trial(name, places=TRY):
    """a few pieces before and after, one to one as they hang on the sign -> out/pixel/<name>_<n>_old.jpg, _new.jpg"""
    global NEW
    w, h, ss = .90, .56, 4
    for n, (lo, la) in enumerate(places):
        x, y = where(lo, la)
        e = math.ceil(250 / (KM / R_SIGN / 400))
        x0, y1 = round((x - w / 2) * 400), round((y + h / 2) * 400)
        W, H = int(w * 400), int(h * 400)
        for NEW in (False, True):
            if not NEW and os.path.exists(f"/root/worlds/out/pixel/land_{n}_old.jpg"):
                continue
            im = render((x0 - e) / 400, (x0 + W + e) / 400, (y1 - H - e) / 400, (y1 + e) / 400, 400 * ss, log=lambda *_: None)
            im = torch.nn.functional.avg_pool2d(im.permute(2, 0, 1)[None], ss)[0].permute(1, 2, 0)[e:e + H, e:e + W]
            show(im, f"/root/worlds/out/pixel/{name if NEW else 'land'}_{n}_{'new' if NEW else 'old'}.jpg", wide=99999)
            print(f"TRIAL {n} {'new' if NEW else 'old'} mean {im.mean((0, 1)).cpu().numpy().round(4)} {torch.cuda.max_memory_allocated() / 2 ** 30 if D == 'cuda' else 0:.1f} GB", flush=True)
            torch.cuda.empty_cache()


def main():
    """pairs: globe 400 near 2400 ... ; name=xyz: other file names, for trials.  level: brightness of the new land against the old one.  try: six pieces before and after"""
    a = [w for w in sys.argv[1:] if "=" not in w]
    name = dict(w.split("=") for w in sys.argv[1:] if "=" in w).get("name")
    if a[0] in ("level", "try"):
        with card(small=True), torch.no_grad():
            if "level" in a:
                level()
            if "try" in a:
                trial(name or "land")
        return
    from cosmos.exr import write
    for what, ppm in zip(a[0::2], map(int, a[1::2])):
        im = tiled(*WIN[what], ppm, 4 if what == "globe" else 1)
        with card(small=True), torch.no_grad():
            shows(im, what, name or f"{what}_{ppm}")
            torch.cuda.empty_cache()
        if what == "near":
            write(DIR + "near.exr", np.concatenate([im, np.ones(im.shape[:2] + (1,), im.dtype)], -1))
            w = WIN[what]
            b = np.array([w[0], w[1], w[2] + CENTER[1], w[3] + CENTER[1]])
            np.save(DIR + "near_box.npy", b)
            n = ppm // 100                                                 # mean light over each lamp of the sign (1 cm), for sign.py
            i0, j0 = int(np.ceil(b[0] * 100)) + 900, 506 - int(np.floor(b[3] * 100))
            c, r = round(((i0 - 900) / 100 - b[0]) * ppm), round((b[3] - (506 - j0) / 100) * ppm)
            q = im[r:, c:].astype(np.float32)
            h, k = q.shape[0] // n, q.shape[1] // n
            np.savez(DIR + "near_led.npz", led=q[:h * n, :k * n].reshape(h, n, k, n, 3).mean((1, 3)), at=np.array([j0, i0]))
        else:
            np.save(DIR + f"{name or f'{what}_{ppm}'}.npy", im)
        print("saved", what, im.shape, "mean", im.astype(np.float32).mean((0, 1)), flush=True)


if __name__ == "__main__":
    main()
