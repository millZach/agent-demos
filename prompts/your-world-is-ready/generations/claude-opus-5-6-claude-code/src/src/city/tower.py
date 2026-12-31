"""The tower where the avenues part, with the big sign, its steel frame, catwalks, the news ribbon and the entrances."""
import math

import bpy
import numpy as np

from city import hang, houses, mats
from city.base import plan, rng
from city.geo import Mesh, T, catenary, inst

X = 9.5


def build(sc, t, spill):
    r = rng("tower")
    F = T(-X, .6, 0)
    W = 2 * X
    dk = mats.get("paint", (.060, .062, .068), .34, .12)
    bl = mats.get("paint", (.034, .035, .038), .36, .35)
    st, stone = mats.get("steel"), mats.get("stone", (.20, .19, .18), 1.5, .75)
    alu = mats.get("steel", (.40, .41, .42), .34, .2)
    # --- body
    M = Mesh()
    M.boxes([[.0, W, .38, 33.4, 5.6, 62]], dk)
    zz = np.arange(6.8, 62, 1.3)
    M.boxes([[0, W, -.0, .38, z + .02, z + 1.28] for z in zz], dk)            # panels with open joints
    M.boxes([[x - .06, x + .06, -.09, .05, 6.8, 62] for x in np.linspace(.06, W - .06, 9)], bl)
    M.boxes([[-.02, .4, -.12, 33.4, 6.6, 62], [W - .4, W + .02, -.12, 33.4, 6.6, 62]], bl)
    houses.cornice(M, -.1, W + .1, 61.6, .8, dk, 1.2)
    ob = M.obj("tower", sc, F)
    # side walls: windows
    for sd, G in ((-1, T(-X, 34, 0, rz=-math.pi / 2)), (1, T(X, .6, 0, rz=math.pi / 2))):
        houses.facade(sc, G @ T(0, -.02, 0), 33.4, 6.8, 61, rng("tower side", sd), mats.get("concrete"), stone, "office", 3.7, 1.9, 2.0, .95, 12, .55, 0, (.8, .8, .82), 0, 3, 0, name="tower side")
    # --- street level: stone piers, five entrances, lobby with depth
    M = Mesh()
    px = [0, 3.0, 6.9, 12.1, 16.0, 19.0]
    for i, x in enumerate(px):
        a, b = max(-.05, x - .42), min(W + .05, x + .42)
        M.box(a, b, -.28, .6, 0, 6.5, stone, ch=.03)
        M.box(a - .06, b + .06, -.36, .6, 0, .55, stone, ch=.03)
        M.box(a - .05, b + .05, -.34, .6, 6.0, 6.5, stone, ch=.03)
    M.box(-.05, W + .05, -.22, .6, 5.5, 6.05, stone, ch=.02)
    M.box(-.25, W + .25, -.55, .5, 6.5, 6.85, bl, ch=.02)
    gl = mats.get("glass", .012, (.82, .87, .86), .5)
    for i in range(5):
        a, b = px[i] + .42, px[i + 1] - .42
        w = b - a
        M.boxes([[a, b, .05, .17, 5.4, 5.5], [a, b, .03, .17, 2.55, 2.72], [a, a + .07, .05, .17, 0, 5.5], [b - .07, b, .05, .17, 0, 5.5]], alu)
        n = max(2, round(w / 1.05))
        xs = np.linspace(a, b, n + 1)
        M.boxes([[x - .03, x + .03, .05, .15, 0, 5.4] for x in xs[1:-1]], alu)
        M.quad((a, .10, 2.7), (b, .10, 2.7), (b, .10, 5.4), (a, .10, 5.4), gl, uv=None)
        for j in range(n):
            p, q = xs[j] + .04, xs[j + 1] - .04
            op = r.random() < .18
            if op:                                                            # a door stands open
                M.boxes([[p, p + .05, .1, .95, .03, 2.5]], alu)
            else:
                M.boxes([[p, p + .06, .08, .13, .03, 2.5], [q - .06, q, .08, .13, .03, 2.5], [p, q, .08, .13, .03, .28], [p, q, .08, .13, 2.42, 2.5]], alu)
                M.quad((p, .10, .25), (q, .10, .25), (q, .10, 2.45), (p, .10, 2.45), gl, uv=None)
                M.boxes([[q - .16, q - .13, .02, .05, .85, 1.35]], alu)
    from city import rooms
    rooms.build(sc, F, [(px[i] + .42, px[i + 1] - .42) for i in range(5)])
    # lamps on the piers: light up and down the stone
    for x in px:
        q = min(max(x, .25), W - .25)
        M.box(q - .07, q + .07, -.42, -.28, 2.95, 3.55, bl, ch=.02)
        M.boxes([[q - .05, q + .05, -.40, -.30, 3.55, 3.56], [q - .05, q + .05, -.40, -.30, 2.94, 2.95]], mats.get("lamp", (1, .76, .48), 9.0))
        for up in (1, -1):
            work_light(sc, F @ T(q, -.40, 3.25 + up * .36, rx=math.pi * (up > 0) - .12), 34)
    # canopy over the middle entrance, lettering panels over the others
    a, b = px[2] - .2, px[3] + .2
    M.box(a, b, -2.3, .1, 3.35, 3.62, mats.get("paint", (.040, .041, .044), .4, .05), ch=.03)
    M.boxes([[a + .1, b - .1, -2.33, -2.29, 3.38, 3.59]], alu)
    for x in (a + .5, b - .5):
        M.tube([(x, -2.0, 3.6), (x, 0, 5.3)], .022, st, 6)
    for x in np.linspace(a + .5, b - .5, 6):
        for y in (-1.8, -.7):
            M.lathe([(0, 3.335), (.075, 3.338), (.085, 3.35)], (x, y, 0), mats.get("lamp", (1, .78, .5), 5.0), 10)
    M.obj("tower street level", sc, F)
    # --- news ribbon, runs round the corners
    M = Mesh()
    z0, h = 7.12, 1.5
    M.box(-X - .62, X + .62, -.72 + .02, 8, z0 - .14, z0 + h + .14, bl, ch=.03)
    M.boxes([[-X - .66, X + .66, -.78, 8, z0 - .2, z0 - .1], [-X - .66, X + .66, -.78, 8, z0 + h + .1, z0 + h + .2]], bl)
    M.obj("ribbon box", sc)
    w, h = hang.size("news", 19.4, h)
    s = min(1.0, 1.5 / h)
    hang.one(sc, "news", T(-w * s / 2, -.715, z0 + (1.5 - h * s) / 2, s=(s, 1, s)), w, h, t, light=True, col=(.35, .16, .025), box=False)
    # --- frame of the big sign
    sw, sh = plan_sign()
    big_frame(sc, sw, sh, 14.5, bl, st, r)
    hang.one(sc, "earth", T(-sw / 2, 0, 14.5 - sh / 2), sw, sh, t, light=True, col=(.04, .07, .13), box=False)
    hang.words(sc, t, sw, sh)
    # --- above
    for n, w, h, z, col in (("chips", 14.35, 7.54, 24.44, (.80, .52, .08)), ("news2", 15.2, 1.33, 29.75, (.3, .3, .3)), ("airline", 14, 9, 36.2, (.25, .45, .7)), ("soda", 14, 7, 49.5, (.7, .1, .06))):
        w1, h1 = hang.size(n, w, h)
        k = min(w / w1, h / h1)
        w, h = w1 * k, h1 * k
        hang.one(sc, n, T(-w / 2, .02, z - h / 2), w, h, t, "plain" if n == "chips" else "flank", light=n == "chips", col=col)


def plan_sign():
    from common import film
    return film.SIGN_W, film.SIGN_H


def big_frame(sc, w, h, zc, bl, st, r):
    """channels round the screen, trusses at the sides, catwalk above and below with grating and railing, ladders, cables, junction boxes"""
    M = Mesh()
    z0, z1, a = zc - h / 2, zc + h / 2, w / 2
    b = .26
    # the screen's own cabinet
    M.box(-a - .06, a + .06, .012, .45, z0 - .06, z1 + .06, bl, ch=.01)
    # steel channels: web and two flanges, bolted plates
    for x0, x1, q0, q1 in ((-a - b, a + b, z1 + .05, z1 + .05 + b), (-a - b, a + b, z0 - .05 - b, z0 - .05)):
        M.boxes([[x0, x1, -.06, .5, q0, q0 + .03], [x0, x1, -.06, .5, q1 - .03, q1], [x0, x1, .02, .06, q0, q1]], bl)
        xs = np.arange(x0 + .4, x1, 1.0)
        M.boxes([[x - .012, x + .012, -.05, .05, q0, q1] for x in xs], bl)
    for x0, x1 in ((-a - b, -a - .05), (a + .05, a + b)):
        M.boxes([[x0, x0 + .025, -.06, .5, z0 - .3, z1 + .3], [x1 - .025, x1, -.06, .5, z0 - .3, z1 + .3], [x0, x1, .02, .06, z0 - .3, z1 + .3]], bl)
        M.boxes([[x0, x1, -.05, .05, z - .012, z + .012] for z in np.arange(z0, z1, 1.0)], bl)
    bolt = Mesh()
    bolt.lathe([(.022, 0), (.022, .014), (0, .018)], (0, 0, 0), st, 6)
    me = bolt.mesh("bolt")
    for x in np.arange(-a, a + .1, .5):
        for z in (z1 + .05 + b * .5, z0 - .05 - b * .5):
            inst(sc, me, T(x + float(r.normal(0, .004)), .02, z, rx=math.pi / 2), None, "bolt")
    # ledge on top: narrow grating on the upper channel, posts with two steel ropes, lamps on the wall behind. The pigeons sit on its front edge.
    gal = mats.get("steel", (.30, .31, .32), .45)
    z = z1 + .05 + b
    xs = np.linspace(-a - .2, a + .2, int((w + .4) / .045))
    M.boxes([[x - .004, x + .004, -.10, .58, z, z + .03] for x in xs], gal)
    M.boxes([[-a - .24, a + .24, -.13, -.10, z - .06, z + .075], [-a - .24, a + .24, .2, .21, z, z + .03]], gal)
    for x in np.linspace(-a - .1, a + .1, 12):
        M.boxes([[x - .02, x + .02, .52, .56, z, z + .74]], gal)
    for q in (.36, .71):
        xs = np.linspace(-a - .1, a + .1, 12 * 5 + 1)
        M.tube(np.stack([xs, np.full(len(xs), .54), z + q - .035 * np.sin((xs + a) * np.pi * 11 / (w + .2)) ** 2], 1), .007, gal, 5)
    wl = mats.get("lamp", (1, .74, .46), 5.0)
    for x in (-7.9, -4.1, -.2, 3.8, 7.6):
        M.box(x - .13, x + .13, .50, .6, z + .44, z + .62, bl, ch=.02)
        M.box(x - .10, x + .10, .46, .50, z + .46, z + .58, wl, ch=.02)
        work_light(sc, T(x, .40, z + .50, rx=-math.pi / 2 + .5), 26)
    # catwalk below
    z, d = z0 - .36, .8
    xs = np.linspace(-a - .2, a + .2, int((w + .4) / .045))
    M.boxes([[x - .004, x + .004, -d, .1, z - .03, z] for x in xs], gal)
    M.boxes([[-a - .2, a + .2, y - .005, y + .005, z - .03, z] for y in np.linspace(-d, .1, 7)], gal)
    M.boxes([[-a - .22, a + .22, -d - .04, -d, z - .10, z + .02], [-a - .22, a + .22, .05, .10, z - .10, z]], gal)
    for x in np.linspace(-a - .1, a + .1, 10):
        M.boxes([[x - .03, x + .03, -d, .3, z - .11, z - .04]], bl)
        M.tube([(x, -d + .05, z - .1), (x, .3, z - .75)], .022, bl, 6)
    for q in (.30, .58):                                                       # low rail, does not cover the picture
        xs = np.linspace(-a - .2, a + .2, 30)
        M.tube(np.stack([xs, np.full(30, -d), z + q * .55 + .008 * np.sin(xs * 1.7 + q * 9)], 1), .014, gal, 6)
    for x in np.linspace(-a - .2, a + .2, 13):
        M.tube([(x + float(r.normal(0, .01)), -d, z), (x, -d, z + .32)], .015, gal, 6)
    for x in (-6.2, -2.2, 1.9, 6.1):                                           # lamps under the catwalk, light on the ribbon box and the wall
        M.box(x - .11, x + .11, -.12, .0, z - .42, z - .32, bl, ch=.02)
        M.box(x - .09, x + .09, -.11, -.01, z - .435, z - .42, wl)
        work_light(sc, T(x, -.06, z - .46), 12)
    # ladder on the right, feeding cables on the left, boxes
    for x in (a + .30, a + .62):
        M.tube([(x, -.25, z0 - .4), (x, -.25, z1 + 1.4)], .02, st, 6)
    M.boxes([[a + .30, a + .62, -.26, -.24, z, z + .022] for z in np.arange(z0 - .3, z1 + 1.2, .3)], st)
    for k in range(7):
        x = -a - .31 - .035 * k
        zz = np.linspace(z0 - .2, z1 + .4, 24)
        M.tube(np.stack([x + .012 * np.sin(zz * 1.1 + k), np.full(24, -.02 - .02 * (k % 2)), zz], 1), .012 + .004 * (k % 3), bl, 5)
    for z in np.linspace(z0 + .5, z1 - .5, 5):
        M.boxes([[-a - .58, -a - .28, -.055, -.03, z - .02, z + .02]], st)
    for x, zq in ((-8.2, z0 - .95), (-2.1, z0 - .9), (3.3, z0 - .98), (7.7, z0 - .92)):
        M.box(x, x + .55, -.0, .3, zq, zq + .5, st, ch=.015)
        M.tube(catenary((x + .1, .05, zq), (x + .9, .1, zq + .1), .2, 9), .014, bl, 5)
    M.tube(catenary((-7.6, -.05, z0 - .5), (-2.0, -.05, z0 - .5), .16, 20), .013, bl, 5)
    M.tube(catenary((-1.5, -.05, z0 - .5), (3.4, -.05, z0 - .5), .22, 20), .013, bl, 5)
    M.obj("sign frame", sc)
    # pigeons along the upper rail
    ze = z1 + .05 + b + .075
    pigeons(sc, [(x, -.115, ze) for x in perch(r, -a, a, 30)] + [(x, -.8, z0 - .36 + .335) for x in (-7.3, -7.05, 5.2)], r)


def work_light(sc, F, watt):
    l = bpy.data.lights.get(f"work {watt}") or bpy.data.lights.new(f"work {watt}", "AREA")
    l.shape, l.size, l.size_y, l.color, l.energy, l.spread = "RECTANGLE", .3, .16, (1, .74, .46), watt, 2.8
    o = bpy.data.objects.new("work light", l)
    o.matrix_world = F
    o.visible_camera = o.visible_glossy = False
    sc.collection.objects.link(o)


def perch(r, a, b, n):
    """birds sit in groups with gaps"""
    x = []
    c = [r.uniform(a + .5, b - .5) for _ in range(5)]
    while len(x) < n:
        q = c[r.integers(5)] + r.normal(0, .8)
        if a < q < b and all(abs(q - y) > .17 for y in x):
            x.append(q)
    return x


def pigeons(sc, P, r):
    try:
        from people.birds import pigeon                                       # +y is ahead
        birds = [pigeon(k, 60 + i) for i, k in enumerate(("sit", "sit", "sit", "sit", "walk", "sit", "sit", "peck", "sit"))]
        for i, p in enumerate(P):
            inst(sc, birds[int(r.integers(len(birds)))], T(*p, rz=float(r.normal(0, .5)) + (math.pi if r.random() < .55 else 0)), None, "pigeon")
        return
    except Exception as e:
        if hang.STRICT[0]:
            print("STOP: people.birds does not load, no stand-in pigeons in a film or final still", flush=True)
            raise
        print("pigeons: stand-ins,", type(e).__name__, flush=True)
    M = Mesh()
    g = mats.get("flat", (.09, .095, .11), .6)
    a = np.linspace(0, 1, 12)
    M.tube(np.stack([-.15 + .30 * a, 0 * a, .10 + .05 * a + .05 * a ** 3], 1), .058 * np.sin(np.pi * np.clip(a * .93 + .05, 0, 1)) ** .7 + .004, g, 10)
    M.lathe([(0, .19), (.022, .20), (.026, .215), (.02, .235), (0, .245)], (.14, 0, 0), g, 8)
    M.tube([(.16, 0, .217), (.185, 0, .21)], [.006, .001], g, 5)
    for y in (-.02, .02):
        M.tube([(0, y, .0), (.0, y, .08)], .004, mats.get("flat", (.25, .06, .05), .6), 4)
    me = M.mesh("pigeon")
    for p in P:
        inst(sc, me, T(*p, rz=float(r.uniform(-.6, .6)) + math.pi / 2 * (1 if r.random() < .6 else -1), s=float(r.uniform(.9, 1.1))), None, "pigeon")
