"""Road, kerbs, pavements, plaza, paint, patches, tar seams, manholes, leaves, litter. Everything is drawn by position, no baked pictures.
Roads carry UV: u metres along the lanes, v metres across from the left kerb."""
import math

import numpy as np

from city import base, mats
from city.base import plan, rng
from city.geo import Mesh, T, inst
from city.nodes import S, mat

GOLD_NOTE = "water: low places fill first (_water), film on the rest, tyre tracks a little drier"


def _water(g, p, edge=None, bias=0.0):
    """0 dry-ish film .. 1 standing water"""
    a = g.noise(p, .13, 2, .5) * .55 + g.noise(p + (31.0, 7.0, 0.0), .46, 3, .5) * .33 + g.noise(p, 2.1, 3, .55) * .12
    a = a + bias
    if edge is not None:
        a = a + edge
    return a


STREAK, STREAK_R, STREAK_UP = 1.4, .20, .10


def high(t):
    """how strong the streaks are: from 8 m one looks into the road, not along it"""
    from common import film
    return float(np.interp(float(film.cam("city", t % film.END)[0][2]), (4.6, 8.0), (1.0, .5)))


def streaks(g, sh, amount, h, grain=None, always=True):
    """the long soft colour streaks that bright signs draw on wet ground: a second, much rougher mirror on top of the water film (which only shows sharp images).
    It is long towards the eye and narrow sideways, and leans a little to the eye (STREAK_UP): so it finds the signs and not only the white shop windows.
    amount 0..1 where the film is; h: gentle height of the ground; grain 0..1: the stones break it up. Where one looks down steeply there is less of it"""
    n = g.unit(g.bump(h, 1.0, 1.0) + g.toward * g3_(g, g.knob("STREAK_UP", STREAK_UP)))
    gaps = g.noise(g.pos, .75, 5, .62).map(.36, .62, .30, 1.25, True)                 # some places have dried a little: dark between the lights
    inc = S(g, g.n("ShaderNodeNewGeometry").outputs["Incoming"]).z
    steep = inc.map(.28, .42, 1.0, .22, True)
    k = g.fresnel(1.36) * amount * gaps * steep * g.second(lambda t: STREAK * high(t))
    if grain is not None:
        f = grain.map(0, 1, .25, 1.75)
        k = k * (f if always else g.mix(1.0, f, (1.0 - steep).map(0, .5, 0, 1, True)))      # not always: only where one looks down into the ground
    k = k.min(1.6)
    r = g.noise(g.pos, 1.7, 4, .6).map(.3, .7, .8, 1.25) * g.knob("STREAK_R", STREAK_R)
    return g.adds(sh, g.glossy(g.vec(k, k, k), r, n, .8, g.toward))


WIND = 2.1                                                                     # waves in the puddles from about 20 m on, times ripples(): a still puddle far away shows sharp shards of the signs that look like litter


def ripples(g, p):
    """height of the water in a puddle: small waves that drift, and here and there a drop from the wires with its rings"""
    t = g.second()
    q = p + g.vec(t * .10, t * .06, t * .22)
    h = g.noise(q, 7.5, 3, .5) * .00085 + g.noise(q + (3.0, 1.0, 0.0), 24, 2, .5) * .00013
    for k, (sc, off) in enumerate(((.95, (0.0, 0.0, 0.0)), (1.35, (5.3, 2.1, 0.0)))):
        v = g.vec(p.x, p.y, 0.0) + off
        d, c = g.voronoi(v, sc, "F1"), g.voronoi(v, sc, "F1", "Color")
        d.k.node.voronoi_dimensions = c.k.node.voronoi_dimensions = "2D"
        d = d / sc                                                             # metres to the middle of the drop
        age = (c.x + t * (.55 + .1 * k)).frac()
        R = age * .34
        env = ((d - R) / .045)
        ring = ((d - R) * (2 * math.pi / .032)).sin() * (env * env * -1.0).exp() * (1.0 - age) * (c.y > .62)
        h = h + ring * .00030
    return h


def g3_(g, k):
    return g.vec(k, k, k)


def m_asphalt(age=0.0, tracks=True):
    m, g = mat("asphalt")
    p = g.pos
    uv = g.uv
    stones = g.voronoi(p, 85, "F1", rnd=1.0)
    stone_c = g.voronoi(p, 85, "F1", "Color")
    fine = g.noise(p, 210, 2, .6)
    mid = g.noise(p, 5.5, 4, .6)
    big = g.noise(p, .55, 5, .6)
    v = uv.y
    edge = (v.map(0, .7, .13, 0.0)).max(v.map(8.6, 9.6, 0.0, .13))
    trk = g.val(0.0)
    if tracks:                                                               # two darker, drier bands in every lane
        w = ((v / 3.3).frac() - .5).abs() * 3.3
        trk = (w - .78).abs().map(.10, .38, 1.0, 0.0, True) * g.noise(g.vec(uv.x * .12, v * 1.5, 0.0), 1, 4, .6).ss(.36, .62)
    wat = _water(g, p, edge, .022) - trk * .030 - (mid - .5) * .05
    pud = wat.ss(.540, .566)
    film = wat.ss(.36, .52)
    cr = g.voronoi(p + g.noise(p, 1.3, 5, .65, color=True) * .9, .38, "DISTANCE_TO_EDGE")
    cr2 = g.voronoi(p + g.noise(p, 3, 4, .65, color=True) * .3, 1.9, "DISTANCE_TO_EDGE")
    crk = cr.map(.0, .010, 1.0, 0.0) * g.noise(p, .35, 3).ss(.46, .56) + cr2.map(0, .014, 1.0, 0.0) * g.noise(p + (9.0, 3.0, 0.0), .22, 3).ss(.55, .62)
    crk = crk.sat()
    base_c = g.mix((.030, .030, .032), (.052, .050, .048), big.ss(.35, .65)) * (1.0 + age)
    col = base_c * stone_c.x.map(0, 1, .55, 1.6) * mid.map(.3, .7, .8, 1.2)
    oil = g.noise(p, .9, 6, .7).ss(.60, .74)
    col = col * oil.map(0, 1, 1, .45)
    col = g.mix(col, col * .36, film.max(pud))
    col = g.mix(col, (.004, .004, .004), crk * .85)
    clump = g.voronoi(p, 34, "F1")                                            # heaps of stones, 3 cm: the grain one still sees from 25 m
    clump_c = g.voronoi(p, 34, "F1", "Color")
    tips = (stone_c.y * .55 + clump_c.x * .45)                                # which stones stick out of the film
    out = (tips > .50) * pud.map(0, .6, 1.0, 0.0)
    h = ((stones.map(0, .6, 1.0, 0.0) * .0022 + fine * .0007) * film.map(0, 1, .55, .26) + clump.map(0, .7, 1.0, 0.0) * .0016) * pud.map(0, 1, 1.0, 0.0) + mid * .0032 * pud.map(0, 1, 1, 0) - crk * .005
    n = g.bump(h + (ripples(g, p) * g.dist.map(16, 26, 1.0, WIND, True) + g.noise(p, 2.2, 2) * .0004) * pud, 1.0, 1.0)
    rough = g.mix(g.mix(trk.map(0, 1, .27, .42), g.mix(.115, .30, out), film), .010, pud)
    rough = rough * g.noise(p, 14, 4, .65).map(.3, .7, .75, 1.3)
    g.out(streaks(g, g.principled(color=col, rough=rough, ior=1.36, normal=n), film * pud.map(0, 1, 1.0, .25) * trk.map(0, 1, 1.0, .6), mid * .002, tips))
    return m


def m_flags(sx=1.52, sy=1.52, tint=(.135, .130, .122), discs=False, rot=0.0):
    """pavement: concrete flags, joints, chewing gum, stains, shallow water"""
    m, g = mat("flags")
    p = g.pos
    q = g.rot(p, rot) if rot else p
    if discs:
        row = (q.y / sy).floor()
        qx = q.x / sx + row * .37
        qx2, qy2 = qx, q.y / sy
    else:
        qx2, qy2 = q.x / sx, q.y / sy
    fx, fy = (qx2.frac() - .5).abs() * sx, (qy2.frac() - .5).abs() * sy
    j = fx.map(sx / 2 - .009, sx / 2 - .003).max(fy.map(sy / 2 - .009, sy / 2 - .003))
    cell = g.vec(qx2.floor(), qy2.floor(), 0.0)
    r1 = g.white(cell)
    r2 = g.white(cell + (7.0, 3.0, 1.0))
    fine = g.noise(p, 170, 3, .65)
    mid = g.noise(p, 4, 6, .65)
    c = g.rgb(tint) * r1.map(0, 1, .68, 1.18) * mid.map(.3, .7, .75, 1.2) * fine.map(.3, .7, .82, 1.15)
    gum = g.voronoi(p, 3.1, "F1").map(.045, .06, 1.0, 0.0) * (g.voronoi(p, 3.1, "F1", "Color").x > .45)
    c = g.mix(c, (.022, .021, .021), gum * .8)
    st = g.noise(p, .8, 7, .7).ss(.56, .72)
    c = c * st.map(0, 1, 1, .5)
    c = g.mix(c, (.012, .011, .010), j)
    wat = _water(g, p, None, .012) + (r2 - .5) * .022 - (mid - .5) * .05
    pud = wat.ss(.548, .568)
    film = wat.ss(.36, .52)
    c = g.mix(c, c * .30, film.max(pud))
    h = (fine * .0005 + mid * .0022 + (r1 - .5) * .0010) * pud.map(0, 1, 1, .0) - j * .005 * pud.map(0, 1, 1, .15)
    tilt = g.vec((r1 - .5) * .010, (r2 - .5) * .010, 0.0)
    rip = ripples(g, p) * g.dist.map(13, 21, .35, WIND, True)
    n = g.bump(h + rip * pud + ((q.x * (r1 - .5) + q.y * (r2 - .5)) * .006) * pud.map(0, 1, 1, 0), 1.0, 1.0)
    shore = wat.ss(.535, .612)                                                # the mirror comes slowly: a puddle has no cut edge
    rough = g.mix(g.mix(.32, .10, film), g.mix(.085, .012, shore), pud) * g.noise(p, 11, 4, .65).map(.3, .7, .75, 1.3)
    metal = g.val(0.0)
    if discs:
        d = g.vec((qx.frac() - .2) * sx, (qy2.frac() - .5) * sy, 0.0)
        ln = g.n("ShaderNodeVectorMath", operation="LENGTH")
        g.put(ln.inputs[0], d)
        from city.nodes import S
        disc = (S(g, ln.outputs["Value"]) < .021) * (r2 > .45)
        c = g.mix(c, (.55, .55, .55), disc)
        rough = g.mix(rough, .22, disc)
        metal = disc
    g.out(streaks(g, g.principled(color=c, rough=rough, ior=1.36, normal=n, metal=metal), film * pud.map(0, 1, 1.0, .25), mid * .0014 + (r1 - .5) * .001, g.noise(p, 42, 3, .65).map(.36, .64), False))
    return m


def m_kerb():
    m, g = mat("kerb")
    p = g.pos
    f, v = g.noise(p, 120, 3, .7), g.noise(p, 3, 6, .65)
    j = ((g.uv.x / 1.8).frac() - .5).abs().ss(.494, .498)
    c = g.mix((.17, .165, .16), (.10, .097, .094), v.ss(.4, .6)) * f.map(.3, .7, .7, 1.3)
    c = g.mix(c, (.01, .01, .01), j)
    g.out(g.principled(color=c * .6, rough=v.map(.3, .7, .12, .42), ior=1.36, normal=g.bump(f * .001 + v * .003 - j * .006, 1.0)))
    return m


def m_paint_road(col=(.52, .51, .47), wear=.5):
    """road paint: thick in some places, gone in others, wet"""
    m, g = mat("road paint")
    p = g.pos
    a = g.noise(p, 2.3, 8, .72)
    st = g.voronoi(p, 85, "F1")
    cov = (a * .7 + st * .35).ss(.36 + .16 * wear, .44 + .16 * wear)
    d = g.noise(p, 1.1, 6, .7)
    c = g.rgb(col) * d.map(.3, .7, .45, 1.0)
    wat = _water(g, p, None, .022)
    pud, film = wat.ss(.540, .566), wat.ss(.36, .52)
    c = g.mix(c, c * .62, film)
    n = g.bump(st * -.0006 * pud.map(0, 1, 1, .1) + g.noise(p, 5.5, 4, .6) * .0032 * pud.map(0, 1, 1, 0), 1.0)
    sh = g.principled(color=c, rough=g.mix(g.mix(.30, .11, film), .008, pud), ior=1.36, normal=n)
    g.out(g.mixs(g.clear(), sh, cov * .94))
    return m


def m_tar():
    m, g = mat("tar")
    n = g.noise(g.pos, 14, 5, .6)
    g.out(g.principled(color=(.006, .006, .0065), rough=n.map(.3, .7, .06, .30), ior=1.5, normal=g.bump(n, .006, .7)))
    return m


def m_iron():
    m, g = mat("iron")
    n = g.noise(g.obco, 9, 6, .65)
    g.out(g.principled(color=g.mix((.045, .042, .040), (.075, .045, .028), n.ss(.5, .65)), rough=n.map(.3, .7, .16, .45), metal=.7, normal=g.bump(n, .002, .5)))
    return m


def outline(P, rad):
    """convex polygon (counter-clockwise) with round corners"""
    out = []
    P = [np.asarray(p, float) for p in P]
    n = len(P)
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        ang = math.acos(np.clip(u @ v, -1, 1))
        R = rad[i] if isinstance(rad, (list, tuple)) else rad
        if R < .01 or ang > 3.0:
            out.append(b)
            continue
        l = R / math.tan(ang / 2)
        o = b + (u + v) / np.linalg.norm(u + v) * R / math.sin(ang / 2)
        p0, p1 = b + u * l, b + v * l
        a0, a1 = math.atan2(*(p0 - o)[::-1]), math.atan2(*(p1 - o)[::-1])
        while a1 < a0:
            a1 += 2 * math.pi
        out += [o + R * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(a0, a1, 10)]
    return np.array(out)


def island(M, P, rad, top, kerb, sides=True):
    O = outline(P, rad)
    n = len(O)
    d1 = O - np.roll(O, 1, 0)
    d2 = np.roll(O, -1, 0) - O
    d1 /= np.maximum(np.linalg.norm(d1, axis=1, keepdims=True), 1e-9)
    d2 /= np.maximum(np.linalg.norm(d2, axis=1, keepdims=True), 1e-9)
    nr = np.stack([-(d1 + d2)[:, 1], (d1 + d2)[:, 0]], 1)
    nr /= np.linalg.norm(nr, axis=1, keepdims=True)                         # inwards
    I = O + nr * .17
    K = plan.KERB
    cen = I.mean(0)
    j = np.arange(n)
    jj = (j + 1) % n
    V = np.concatenate([np.column_stack([I, np.full(n, K)]), [[*cen, K]]])
    M.add(V, np.stack([j, jj, np.full(n, n), np.full(n, n)], 1), top)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(O, -1, 0) - O, axis=1))])
    rings = [(O, -.02), (O + nr * .012, K - .022), (O + nr * .030, K + .003), (I, K + .003), (I + nr * .004, K - .01)]
    for (A, za), (B, zb), w in zip(rings[:-1], rings[1:], range(9)):
        V = np.concatenate([np.column_stack([A, np.full(n, za)]), np.column_stack([B, np.full(n, zb)])])
        uv = np.stack([np.stack([L[j], np.full(n, w * .1)], 1), np.stack([L[j + 1], np.full(n, w * .1)], 1), np.stack([L[j + 1], np.full(n, w * .1 + .1)], 1), np.stack([L[j], np.full(n, w * .1 + .1)], 1)], 1)
        M.add(V, np.stack([j, jj, jj + n, j + n], 1), kerb, uv=uv, smooth=w in (1,))


def bent(side, x, y):
    return plan.bend(side, x, y)[:2]


def ribbon(M, P, w, z, m, r):
    """flat stripe along points, uneven width"""
    P = np.asarray(P, float)
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    k = len(P)
    a, b = w * (.7 + .5 * r.random(k)), w * (.7 + .5 * r.random(k))
    V = np.concatenate([np.column_stack([P - n * a[:, None] / 2, np.full(k, z)]), np.column_stack([P + n * b[:, None] / 2, np.full(k, z)])])
    i = np.arange(k - 1)
    M.add(V, np.stack([i, i + 1, i + 1 + k, i + k], 1), m)


def build(sc, t):
    from common import film
    r = rng("street")
    A, Aold = m_asphalt(), m_asphalt(.55, False)
    M = Mesh()

    def road(c, u, v0=0.0, v1=None, m=A, z=0.0):
        """four corners counter-clockwise, u along the first edge"""
        c = [np.array([*q, z]) for q in c]
        lu, lv = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
        M.quad(*c, m, uv=((u, 0), (u + lu, 0), (u + lu, lv), (u, lv)))
    road([(-120, -33), (120, -33), (120, -24), (-120, -24)], 0)                # street B
    road([(-120, -13), (12, -13), (12, -3), (-120, -3)], 40)                   # street A
    for y0, y1 in ((-140, -33), (-24, -3)):                                    # avenue R
        road([(22, y0), (22, y1), (12, y1), (12, y0)], y0)
    y0, y1 = -3, 700
    road([bent("R", 22, y0), bent("R", 22, y1), bent("R", 12, y1), bent("R", 12, y0)], 0)
    road([bent("L", -12, y0), bent("L", -12, y1), bent("L", -22, y1), bent("L", -22, y0)], 0)
    M.quad((-400, -160, -.004), (400, -160, -.004), (400, 720, -.004), (-400, 720, -.004), Aold, uv=((0, 4), (800, 4), (800, 5), (0, 5)))   # below everything, seen in the round corners
    M.obj("road", sc)
    # pavements
    M = Mesh()
    fl, pz, kb = m_flags(), m_flags(1.05, .42, (.120, .118, .118), True), m_kerb()
    island(M, [(12, -140), (12, -33), (-140, -33), (-140, -140)], [0, 2.5, 0, 0], pz, kb)
    island(M, [(12, -24), (12, -13), (-140, -13), (-140, -24)], [2.2, 2.2, 0, 0], pz, kb)
    island(M, [(-12, -3), (12, -3), bent("R", 12, 700), bent("L", -12, 700)], [2.0, 2.0, 0, 0], fl, kb)
    island(M, [(22, -140), (140, -140), (140, -33), (22, -33)], [0, 0, 0, 3.0], fl, kb)
    island(M, [(22, -24), (140, -24), (260, 700), bent("R", 22, 700), (22, -3)], [3.0, 0, 0, 0, 0], fl, kb)
    island(M, [(-22, -3), bent("L", -22, 700), (-260, 700), (-140, -3)], [2.5, 0, 0, 0], fl, kb)
    M.obj("pavement", sc)
    paint(sc, r)
    repairs(sc, r, Aold)
    irons(sc, r)
    litter(sc, r)


def paint(sc, r):
    M = Mesh()
    w1, w2, ye = m_paint_road(wear=.45), m_paint_road(wear=.85), m_paint_road((.50, .33, .05), .55)
    z = .0016

    def q(x0, x1, y0, y1, m):
        a = r.normal(0, .02, 4)
        M.quad((x0 + a[0], y0, z), (x1 + a[1], y0, z), (x1 + a[2], y1, z), (x0 + a[3], y1, z), m, uv=None)
    X = plan.CROSSINGS
    for k in ("B", "A"):                                                       # stripes along the way people walk, seen end-on
        x0, x1, y0, y1 = X[k]
        x = x0
        while x < x1:
            q(x, x + .6, y0 + .5, y1 - .5, w1 if r.random() < .7 else w2)
            x += 1.22
        for yy in (y0 + .1, y1 - .42):
            q(x0 - .2, x1 + .2, yy, yy + .30, w2)
    for k in ("R_far", "R_near", "L"):
        x0, x1, y0, y1 = X[k]
        y = y0
        while y < y1:
            q(x0 + .3, x1 - .3, y, y + .55, w1 if r.random() < .6 else w2)
            y += 1.15
    q(12.3, 21.7, -16.9, -16.4, w1)
    q(-11.3, -10.8, -32.6, -24.4, w1)
    q(12.3, 21.7, -40.4, -39.9, w1)
    for x in (15.35, 18.65):                                                   # lanes on the right avenue
        y = -90
        while y < 260:
            if not (-41 < y < -15.5):
                a, b = bent("R", x, y), bent("R", x, y + 3)
                c = plan.bend("R", x, y)[2]
                dx = np.array([math.cos(c), math.sin(c)]) * .06
                M.quad((*(np.array(a) - dx), z), (*(np.array(a) + dx), z), (*(np.array(b) + dx), z), (*(np.array(b) - dx), z), w1, uv=None)
            y += 9
    for x in (-15.35, -18.65):
        y = 3
        while y < 260:
            a, b = bent("L", x, y), bent("L", x, y + 3)
            c = plan.bend("L", x, y)[2]
            dx = np.array([math.cos(c), math.sin(c)]) * .06
            M.quad((*(np.array(a) - dx), z), (*(np.array(a) + dx), z), (*(np.array(b) + dx), z), (*(np.array(b) - dx), z), w1, uv=None)
            y += 9
    for x in np.arange(-56, 11, 6.0):
        if not (-7.5 < x + 1.2 < 7.5):
            q(x, x + 2.6, -8.15, -8.03, w1)
    for x in list(np.arange(-56, -12, 6.0)) + list(np.arange(24, 60, 6.0)):
        q(x, x + 2.6, -28.55, -28.43, w1)
    for x in (12.25, 21.65):                                                   # yellow lines at the kerb
        q(x, x + .11, -24 + 2, -4, ye)
    q(-9.6, 9.6, -3.42, -3.3, ye)
    # arrow, straight on
    for x, y in ((13.8, -11), (17.0, -11.4), (20.2, -11)):
        q(x - .09, x + .09, y, y + 1.9, w1)
        M.add([(x - .4, y + 1.9, z), (x + .4, y + 1.9, z), (x, y + 2.9, z)], [[0, 1, 2, 2]], w1)
    M.obj("paint", sc)


def repairs(sc, r, old):
    """squares cut out and filled again, trench across street B, tar on the cracks"""
    M = Mesh()
    tar = m_tar()
    P = [(-6.2, -29.6, 3.4, 2.0), (3.6, -26.4, 2.2, 1.5), (9.8, -31.0, 2.8, 1.3), (-15.5, -27.2, 5, 2.2), (14.5, -20.0, 1.9, 2.8), (18.6, -7.4, 2.2, 3.0), (-3.6, -8.8, 4.4, 1.9),
         (5.6, -5.4, 2.6, 1.5), (-13.0, -6.0, 2.4, 1.8), (24, -28.2, 4, 2), (0.6, -31.4, 1.6, 1.3)]
    for x, y, w, h in P:
        a = r.normal(0, .02)
        c, s = math.cos(a), math.sin(a)
        C = [(x + c * u * w / 2 - s * v * h / 2, y + s * u * w / 2 + c * v * h / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        M.quad(*[(*q, .0011) for q in C], old, uv=None)
        for i in range(4):
            k = 14
            t = np.linspace(0, 1, k)[:, None]
            ribbon(M, np.array(C[i]) * (1 - t) + np.array(C[(i + 1) % 4]) * t + r.normal(0, .006, (k, 2)), .055, .0021, tar, r)
    M.quad((-11.4, -33, .0012), (-10.2, -33, .0012), (-10.5, -24, .0012), (-11.7, -24, .0012), old, uv=None)
    for x in (-11.45, -10.25):
        y = np.linspace(-33, -24, 40)
        ribbon(M, np.column_stack([x - (y + 33) * .033 + r.normal(0, .008, 40), y]), .06, .0022, tar, r)
    for k in range(46):                                                        # snakes of tar
        zone = [(-24, 24, -33, -24), (12, 22, -23, 40), (-24, 12, -13, -3)][r.integers(3)]
        x, y, a = r.uniform(*zone[:2]), r.uniform(*zone[2:]), r.uniform(0, 6.28)
        Q = [(x, y)]
        for i in range(r.integers(12, 60)):
            a += r.normal(0, .22)
            x, y = x + math.cos(a) * .12, y + math.sin(a) * .12
            if not (zone[0] < x < zone[1] and zone[2] + .3 < y < zone[3] - .3):
                break
            Q.append((x, y))
        if len(Q) > 5:
            ribbon(M, Q, r.uniform(.03, .07), .0024 + k * 1e-5, tar, r)
    M.obj("repairs", sc)


def irons(sc, r):
    """manhole covers, drains, gratings, valve caps"""
    ir = m_iron()
    M = Mesh()
    M.lathe([(.39, .0), (.40, .008), (.36, .010), (.355, .004), (.33, .004), (.33, .009), (0, .009)], (0, 0, 0), ir, 40)
    for a in range(12):
        for q in range(3):
            c, s = math.cos(a * math.pi / 6 + q * .26), math.sin(a * math.pi / 6 + q * .26)
            x, y = c * (.09 + q * .09), s * (.09 + q * .09)
            M.box(x - .026, x + .026, y - .012, y + .012, .008, .014, ir, ch=.002)
    man = M.mesh("manhole")
    for x, y in ((-4.4, -27.6), (6.8, -29.9), (15.4, -28.4), (-17.0, -29.6), (2.2, -7.2), (-9.2, -9.6), (17.1, -10.2), (13.9, 6), (16.2, -22), (-18.6, 9), (18, 26)):
        x, y = (bent("R", x, y) if x > 0 else bent("L", x, y)) if y > -3 else (x, y)
        inst(sc, man, T(x, y, .0015, rz=float(r.uniform(0, 6))), None, "manhole")
    M = Mesh()
    M.boxes([[-.45, .45, -.25, .25, -.06, -.05]], mats.get("flat", (.002, .002, .002), .9))
    M.boxes([[-.47, .47, -.27, -.23, -.05, .006], [-.47, .47, .23, .27, -.05, .006], [-.47, -.43, -.25, .25, -.05, .006], [.43, .47, -.25, .25, -.05, .006]] +
            [[x - .011, x + .011, -.25, .25, -.04, .005] for x in np.linspace(-.42, .42, 17)], ir)
    dr = M.mesh("drain")
    for x, y, a in ((-12.8, -24.35, 0), (10.6, -24.35, 0), (-9.8, -32.6, 0), (9.6, -32.6, 0), (21.6, -16.5, 1.57), (12.4, -14.2, 1.57), (-9, -3.4, 0), (9.2, -3.4, 0), (-9.5, -12.6, 0)):
        inst(sc, dr, T(x, y, .008, rz=a), None, "drain")
    M = Mesh()                                                                 # big grating in the pavement, dark below
    M.boxes([[-1.4, 1.4, -.6, .6, -.02, -.01]], mats.get("flat", (.002, .002, .002), .9))
    M.boxes([[x - .006, x + .006, -.6, .6, -.01, .012] for x in np.linspace(-1.4, 1.4, 70)] + [[-1.42, 1.42, y - .008, y + .008, -.01, .010] for y in np.linspace(-.6, .6, 5)], ir)
    gr = M.mesh("grating")
    for x, y, a in ((-16.5, -19.0, 0), (-13.4, -19.0, 0), (4.2, -14.6, 0), (24.2, -14, 1.57), (24.2, -10.6, 1.57), (6.4, -1.5, 0), (-6.6, -1.5, 0)):
        inst(sc, gr, T(x, y, plan.KERB + .006, rz=a), None, "grating")


def leaf_mesh(r, m):
    M = Mesh()
    n = 9
    a = np.linspace(0, 1, n)
    w = .5 * np.sin(np.pi * a ** .8) * (1 + .25 * np.sin(a * 20))
    c = r.uniform(-.25, .25)
    L = np.stack([a - .5, -w * .8, .05 + c * w + .03 * np.sin(a * 5)], 1)
    R = np.stack([a - .5, w * .8, .05 + c * w * .6 + .03 * np.sin(a * 5 + 1)], 1)
    C = np.stack([a - .5, 0 * a, .02 + 0 * a], 1)
    V = np.concatenate([L, C, R])
    i = np.arange(n - 1)
    M.add(V, np.concatenate([np.stack([i, i + 1, i + 1 + n, i + n], 1), np.stack([i + n, i + 1 + n, i + 1 + 2 * n, i + 2 * n], 1)]), m, smooth=True)
    M.tube([(-.5, 0, .02), (-.72, .03, .03)], .012, m, 4)
    return M.mesh("leaf")


def litter(sc, r):
    m, g = mat("leaf")
    n = g.noise(g.obco, 4, 5, .65)
    g.out(g.principled(color=g.obcol * n.map(.3, .7, .5, 1.3), rough=n.map(.3, .7, .12, .4), ior=1.4))
    lv = [leaf_mesh(r, m) for _ in range(6)]
    cols = [(.16, .085, .02), (.10, .035, .012), (.21, .15, .035), (.055, .032, .016)]
    # wind has pushed them against the kerbs and into wet corners
    spots = [(-20, 10, -24.3, .22), (-20, 10, -23.6, .3), (-9, 9, -13.4, .3), (-22, 11, -33.3, .3), (-9, 9, -2.8, .25), (12.2, 12.6, -18, 4), (21.6, 21.9, -12, 6)]
    for k in range(420):
        s = spots[r.integers(len(spots))] if r.random() < .72 else (-22, 24, -18, 14)
        x, y = r.uniform(s[0], s[1]), r.normal(s[2], s[3])
        if y > -3.1 and not -2.95 < y < .3:
            continue
        z = plan.KERB if (-24 < y < -13 or y < -33 or y > -3) and x < 12 or x > 22 else 0.0
        inst(sc, lv[r.integers(6)], T(x, y, z + .001, rz=float(r.uniform(0, 6.3)), s=float(r.uniform(.05, .11))), (*[c * float(r.uniform(.7, 1.3)) for c in cols[r.integers(4)]], 1), "leaf")
    # newspaper sheets, wet and half stuck; paper cups; a lost glove
    from city.mats import get
    pm, g = mat("newsprint")
    uv = g.uv
    lines = ((uv.y * 46).frac() > .45) * (g.noise(g.vec(uv.x * 60, (uv.y * 46).floor() * 3.1, 0.0), 1, 1) > .42) * ((uv.x * 4).frac() > .08) * (uv.y < .74)
    head = (uv.y > .80) * (uv.y < .92) * (g.noise(g.vec(uv.x * 9, 1.0, 2.0), 1, 0) > .44)
    c = g.mix((.30, .29, .26), (.03, .03, .03), (lines * .75 + head).sat()) * g.noise(uv, 3, 4).map(.3, .7, .55, 1.1)
    g.out(g.principled(color=c, rough=.3, ior=1.4))
    for x, y, z, a, s in ((-2.7, -25.6, 0, .4, 1), (2.4, -29.4, 0, 1.9, .9), (-8.3, -15.2, .15, 2.4, 1), (6.1, -22.6, .15, .9, 1), (13.4, -24.9, 0, 2.2, 1), (-5.6, -34.0, .15, 1.2, 1)):
        nx, ny = 22, 28
        X, Y = np.meshgrid(np.linspace(-.29, .29, nx), np.linspace(-.38, .38, ny))
        Z = .003 + .02 * np.maximum(0, np.sin(X * 9 + s * 5 + a) * np.sin(Y * 7 + a * 3)) ** 2 + .05 * np.maximum(0, X - .16) * 3 * np.maximum(0, np.sin(Y * 5 + a))
        M = Mesh()
        i = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1].ravel()
        F = np.stack([i, i + 1, i + nx + 1, i + nx], 1)
        U = np.stack([(X.ravel() + .29) / .58, (Y.ravel() + .38) / .76], 1)
        M.add(np.stack([X, Y, Z], -1).reshape(-1, 3), F, pm, uv=U[F], smooth=True)
        M.obj("newspaper", sc, T(x, y, z, rz=a, s=s))
    M = Mesh()
    M.lathe([(.029, 0), (.041, .11), (.044, .112), (.044, .118), (.040, .12), (0, .121)], (0, 0, 0), get("flat", (.55, .53, .48), .45), 18)
    M.lathe([(.034, .035), (.0385, .085)], (0, 0, 0), get("flat", (.16, .05, .025), .5), 18)
    cup = M.mesh("cup")
    for x, y, z in ((-1.3, -26.9, .042), (5.3, -23.2, .19), (-10.2, -14.9, .19), (13.0, -20.2, .042), (3.1, -33.6, .19)):
        inst(sc, cup, T(x, y, z, rz=float(r.uniform(0, 6)), ry=1.62), None, "cup")
