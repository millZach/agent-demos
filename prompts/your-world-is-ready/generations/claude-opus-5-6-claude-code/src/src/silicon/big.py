"""The bigger chip. One unit = its width. Ground (the paint of the board) at z = 0, the first chip at the origin."""
import math
import os

import bpy
import numpy as np

from common import film
from silicon import kit, land
from silicon.kit import Pile, T, aimed, clock, high, lift, log2, material, moving, num, ss, stand

CACHE = "/root/worlds/cache/silicon"
HX, HY = .5, .45                       # half sizes of the chip
RING = .040
DIE = 1 / 4885.3353                    # width of the first chip
AZ = -21.0                             # the sun, degrees from +Y to the left
REST = 28.95                           # the second of the final still: clouds stand at their place, the sun at its height
WIND = np.array([math.cos(math.radians(24)), math.sin(math.radians(24)), 0.0])


def sun(t):
    """height of the light over the plain in degrees, its half width, its colour. Starts as the soft box of the macro picture"""
    k = ss(t, 26.45, 28.3)
    el = 34 * (1 - k) + (11.0 + CLIMB * (t - REST)) * k
    az = -42 * (1 - k) + (AZ - 11) * k                # a little more from the side than the sun one sees
    ang = 32 * (1 - k) ** 2 + .7
    col = np.array([1.0, .93, .86]) * (1 - k) + np.array([1.0, .74, .50]) * k
    return el, az, ang, col, k


CLIMB = .35                            # degrees a second


@lift
def direction(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


# ------------------------------------------------------------------ surfaces. All sizes hang on the size of a picture point px
def mats(px, layer, unit=1.0):
    """layer = typical size of a part: sets how large scratches and stains are"""
    f = 1 / layer
    out = []
    img = kit.load(CACHE + "/board.png")

    def base(name):
        m, n = material(f"{name}_{layer:.4g}")
        out.append(m)
        P = n.pos()
        r = n.attr("rnd")
        big = n.noise(P, f * .12, 5, .62)
        mid = n.noise(P, f * 1.3, 5, .66)
        fine = n.noise(P, f * 9, 4, .65)
        return n, P, r, big, mid, fine

    # paint of the board with its tracks, used where a district has a floor of its own
    n, P, r, big, mid, fine = base("MASK")
    paint(n, P, img, px, layer, big, mid, unit)
    n, P, r, big, mid, fine = base("COPPER")
    tone = r * .5 + big * .5
    c = n.mix(tone.step(.25, .75), (.80, .37, .22), (.93, .53, .36))
    c = n.mix((mid * .6 + big * .4).step(.50, .66) * .65, c, (.36, .17, .11))
    c = n.mix((big * .7 + fine * .3).step(.58, .70) * .35, c, (.20, .24, .18))
    # rows of holes through the copper, seams of the plates: only while they are larger than a picture point
    see = ss(log2(layer * .22 / px), -.6, .8)
    hole = n.voronoi(P, f * .85, dim="2D", rand=.18).step(.10, .15, see, 0) * n.noise(P, f * .05, 2).step(.42, .50)
    c = n.mix(hole * .85, c, (.05, .035, .03))
    rub = n.noise(n.vm("MULTIPLY", P, (f * .25, f * 5.0, 1)), 1.0, 4, .65)                      # rolled sheet: long streaks
    c = n.mix(rub.step(.45, .75) * .30, c, (.55, .27, .16))
    ro = .24 + .26 * (mid - .3) + .16 * r + .12 * (fine - .5) + .22 * (rub - .5) + .25 * hole
    n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=ro.max(.12), Normal=n.bump(mid * (.012 * layer) + fine * (.004 * layer), 1, 1)))
    n, P, r, big, mid, fine = base("GOLD")
    c = n.mix(mid.step(.4, .7), (1.0, .68, .28), (.86, .56, .25))
    n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=.20 + .2 * mid, Normal=n.bump(mid * (.012 * layer) + fine * (.004 * layer), 1, 1)))
    n, P, r, big, mid, fine = base("TIN")
    c = n.mix(r, (.52, .52, .53), (.80, .79, .77))
    c = n.mix(mid.step(.5, .7) * .5, c, (.30, .29, .28))
    rub = n.noise(n.vm("MULTIPLY", P, (f * 4.0, f * .3, 1)), 1.0, 4, .65)
    c = n.mix(rub.step(.45, .8) * .35, c, (.24, .24, .245))
    n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=.26 + .22 * mid + .2 * (rub - .5), Normal=n.bump(mid * (.02 * layer) + fine * (.005 * layer), 1, 1)))
    n, P, r, big, mid, fine = base("EPOXY")
    c = n.mix(r, (.012, .012, .014), (.040, .038, .038))
    c = n.mix((mid * .7 + fine * .3).step(.48, .7) * .5, c, (.10, .092, .085))
    n.finish(n.pbr(Base_Color=c, Roughness=.42 + .3 * (mid - .4), Normal=n.bump(fine * (.03 * layer), 1, 1)))
    n, P, r, big, mid, fine = base("CERAMIC")
    c = n.mix(r, (.46, .44, .41), (.68, .67, .65))
    c = n.mix((mid * .5 + big * .5).step(.5, .68) * .45, c, (.33, .29, .24))
    c = n.mix(n.voronoi(P, f * .5, dim="2D", rand=.6, metric="CHEBYCHEV").step(.40, .47) * .22, c, (.20, .185, .17))
    n.finish(n.pbr(Base_Color=c, Roughness=.5 + .2 * (mid - .5), Normal=n.bump(mid * (.014 * layer) + fine * (.012 * layer), 1, 1)))
    n, P, r, big, mid, fine = base("BEIGE")
    c = n.mix(r, (.30, .19, .11), (.50, .36, .23))
    n.finish(n.pbr(Base_Color=n.mix(mid.step(.45, .7) * .4, c, (.2, .14, .1)), Roughness=.45, Normal=n.bump(mid * (.04 * layer), 1, 1)))
    # silicon: thin layers, a colour for each piece, changes with the angle
    n, P, r, big, mid, fine = base("SHEEN")
    L = np.load(CACHE + "/lut.npy")
    lut = bpy.data.images.get("FILM") or kit.picture("FILM", np.repeat(L[0][None], 4, 0))
    cv = n.vm("DOT_PRODUCT", n.geo("Incoming"), (0, 0, 1)).abs()
    dist = n.white(n.vm("FLOOR", n.vm("SCALE", P, scale=f * .055)))
    path = (150 + 230 * dist + 26 * r + 90 * (big - .5)) * 2.92 * (1.0 - (1.0 - cv * cv) / 2.13).sqrt()
    c = n.hsv(n.img(lut, n.vec(path / 3000.0, .5)), s=1.35, v=1.5)
    grain = n.noise(n.vm("MULTIPLY", P, (f * 6, f * 30, 1)), 1, 2)
    c = n.mix(.35 * grain, c, (.75, .62, .45))
    n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=.15 + .16 * mid + .1 * grain, Normal=n.bump(grain * (.004 * layer), 1, 1)))
    n, P, r, big, mid, fine = base("PRINT")
    n.finish(n.pbr(Base_Color=n.mix(mid.step(.4, .75) * .6, (.74, .73, .69), (.36, .35, .33)), Roughness=.6))
    n, P, r, big, mid, fine = base("PLASTIC")
    c = n.ramp(r, [(0, (.018, .020, .024)), (.35, (.03, .034, .040)), (.62, (.055, .075, .10)), (.80, (.33, .31, .27)), (.93, (.05, .10, .075)), (1, (.16, .06, .03))], "CONSTANT")
    n.finish(n.pbr(Base_Color=c, Roughness=.38 + .2 * mid, Normal=n.bump(mid * (.03 * layer), 1, 1)))
    # copper that has lain in the air: brown spots, no mirror (land.lanes)
    n, P, r, big, mid, fine = base("DULL")
    c = n.mix((r * .6 + big * .4).step(.25, .75), (.60, .265, .145), (.78, .40, .245))
    c = n.mix((mid * .6 + big * .4).step(.50, .66) * .55, c, (.33, .155, .10))
    rub = n.noise(n.vm("MULTIPLY", P, (f * 5.0, f * .25, 1)), 1.0, 4, .65)
    c = n.mix(rub.step(.45, .75) * .30, c, (.48, .235, .14))
    n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=(.56 + .20 * (mid - .4) + .14 * (rub - .5) + .06 * r).max(.46), Normal=n.bump(mid * (.012 * layer) + fine * (.004 * layer), 1, 1)))
    return out


def paint(n, P, img, px, layer, big, mid, unit=1.0):
    """dark green-black paint, copper tracks under it, bare rings of metal. The pattern comes in several sizes: each only while it is larger than the picture points"""
    x, y, z = n.xyz(P)
    tr = me = None
    if moving():                                                     # too far away for all of the sizes: their mean
        far = 1 - ss(log2(.26 * unit / 4096 * 30 / px), -1.0, 1.0)
        tr, me = n.val(.4 * far), n.val(.02 * far)
    for k, size in enumerate((.26 * unit, .043 * unit, .0072 * unit, 9.0 * DIE * unit)):
        t = size / 4096
        near = ss(log2(t * 30 / px), -1.0, 1.0) * (1 - ss(log2(size / (px * 2560)), 3.0, 4.6))      # too fine: gone. too coarse: gone
        if not moving() and near <= .001:
            continue
        a, ox, oy = (.3 + k * 1.1, .13 * k, .37 * k) if k < 3 else (0.0, .21, .47)
        u = n.vec((x * math.cos(a) - y * math.sin(a)) / size + ox, (x * math.sin(a) + y * math.cos(a)) / size + oy)
        r, g, b = n.rgb(n.img(img, u, "Linear", "REPEAT"))
        q, w = r * near, (g - b).max(0) * (near * (1 - ss(log2(t * 8 / px), 2.2, 3.6)))        # rings larger than a few points look like stickers
        tr = q if tr is None else tr.max(q)
        me = w if me is None else me.max(w)
    if tr is None:
        tr, me = n.val(.4), n.val(.02)
    c = n.mix(big.step(.35, .65), (.006, .016, .012), (.012, .030, .020))
    c = n.mix(tr, c, (.030, .075, .042))
    c = n.mix((mid * .5 + big * .5).step(.52, .68) * .35, c, (.055, .050, .040))      # dust
    ro = .33 + .24 * (mid - .3) + .10 * big
    c = n.mix(me.step(.35, .6), c, (.90, .60, .36))
    n.finish(n.pbr(Base_Color=c, Metallic=me.step(.35, .6), Roughness=ro, Coat_Weight=.0, Normal=n.bump(tr * (.011 * layer) + mid * (.004 * layer), 1, 1)))


# ------------------------------------------------------------------ the land
def ground(sc, px):
    m, n = material("GROUND")
    P = n.pos()
    lay = kit.low(high(px * 12, 2e-5), .0035)
    if moving():                                                     # stains of four fixed sizes that go over into each other: with a size that follows the camera they would swim
        x = log2(.0035 / lay) / math.log2(5.5)
        w = [high(1 - lift(abs)(x - i), 0.0) for i in range(4)]
        norm = (w[0] ** 2 + w[1] ** 2 + w[2] ** 2 + w[3] ** 2) ** .5
        big = mid = .5
        for i, q in enumerate(w):
            f = 5.5 ** i / .0035
            big = (n.noise(P, .12 * f, 5, .62) - .5) * (q / norm) + big
            mid = (n.noise(P, 1.3 * f, 5, .66) - .5) * (q / norm) + mid
    else:
        big, mid = n.noise(P, .12 / lay, 5, .62), n.noise(P, 1.3 / lay, 5, .66)
    paint(n, P, kit.load(CACHE + "/board.png"), px, lay, big, mid)
    p = Pile()
    v, q = kit.loft([(HX, HY, .004, -.010), (HX, HY, .004, -.0006), (HX - .0006, HY - .0006, .0035, 0)], 6)
    p.add(v, q)
    return p.mesh("GROUND", [m], sc)


def edge(P, G, rng):
    """border: rails, pads, balls, wires as thick as mountains"""
    x, y = HX - RING, HY - RING
    for o, w, m in ((.0365, .0022, land.COPPER), (.0325, .0011, land.TIN), (.0040, .0014, land.COPPER)):
        a, b = HX - o, HY - o
        P.track(np.array([(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b)]), w, .0004, m)
    n = 58
    L = []
    for i in range(n):
        f = (i + .5) / n
        L += [(-x + 2 * x * f, HY - .0185, 0, 1), (-x + 2 * x * f, -HY + .0185, 0, -1)]
    for i in range(52):
        f = (i + .5) / 52
        L += [(-HX + .0185, -y + 2 * y * f, -1, 0), (HX - .0185, -y + 2 * y * f, 1, 0)]
    for cx, cy, dx, dy in L:
        bare = rng.random() < .13
        P.add(cx, cy, 0, .0112, .0112, .0006, land.TIN, rng=rng)
        P.add(cx, cy, .0006, .0100, .0100, .0004, land.GOLD, rng=rng)
        for _ in range(3):                                              # marks of the test needles
            P.add(cx + rng.normal() * .002, cy + rng.normal() * .002, .0010, .0013, .0007, .00008, land.COPPER, rng=rng)
        # small things between the pads
        s = .0011
        for q in (-1, 1):
            land.smd(P, np.array([cx + (dy != 0) * q * .0070]), np.array([cy + (dx != 0) * q * .0070]), s, s * .5, s * .5, 1.0 * (dy == 0), rng.random(1), rng)
        if bare or kit.AOV:
            continue
        r = .00120 * rng.uniform(.95, 1.06)
        c = np.array([cx, cy, .0010]) + (*rng.normal(size=2) * .0004, 0)
        h = np.array([0, .0006, .0022, .0040, .0052, .0060, .0082]) * .55
        rb = np.array([.0056, .0066, .0071, .0062, .0044, .0029, r / .55]) * .55
        v, q = kit.tube(c + np.c_[0 * h, 0 * h, h], rb, 28)
        G.add(v, q, 0, rng.random(), True)
        top, far = .013 + .023 * rng.random() ** 1.4, rng.uniform(.10, .19)
        if dx:
            top, far = top * .75, far * .5
        side = (cx * .46 if dy else cy * .46) + rng.normal() * .010                  # they fan out
        u = np.linspace(0, 1, 90)[:, None]
        from math import comb
        K = np.array([[0, .0044], [0, top * .75], [.10, top * 1.25], [.42, top * 1.2], [.80, top * .2], [1.0, -.10]])
        z = sum(comb(5, i) * u ** i * (1 - u) ** (5 - i) * K[i] for i in range(6))
        q3 = np.c_[c[0] + dx * z[:, 0] * far + abs(dy) * side * u[:, 0] ** 1.5, c[1] + dy * z[:, 0] * far + abs(dx) * side * u[:, 0] ** 1.5, c[2] + z[:, 1]]
        v, q = kit.tube(q3, r, 24)
        G.add(v, q, 0, rng.random(), True)


LEVELS = [                              # name, half size of the filled part, half size of the hole, size of a part, from which width of the view it is needed
    ("A", None, .050, .00150, (.03, 99)),
    ("B", .0490, .0106, .00032, (.0065, 4)),
    ("C", .0104, .00178, .000075, (.0012, .10)),
]


def build(sc, t, px):
    for i, (name, S, H, s, (lo, hi)) in enumerate(LEVELS):
        if not moving() and not lo < film.view("big", t) < hi:      # the film has all of them all the time, so that nothing pops up
            continue
        rng = np.random.default_rng(100 + i)
        P = land.Box()
        hole = (-H, -H * .86, H, H * .86)
        if S is None:
            rect = (-HX + RING + .001, -HY + RING + .001, HX - RING - .001, HY - RING - .001)
            G = Pile()
            edge(P, G, rng)
            print(name, land.fill(P, rect, s, rng, hole, (12, 95), (1.0, 2.4)))
            m = mats(px, s)
            if G.v:                                                  # none in the picture from above for `cosmos`
                G.mesh("WIRES", [m[land.GOLD]], sc)
        else:
            rect = (-S, -S * .86, S, S * .86)
            print(name, land.fill(P, rect, s, rng, hole, (9, 60), (.9, 2.4)))
            m = mats(px, s)
        P.done("LAND_" + name, m, sc)


# ------------------------------------------------------------------ light and air
def share(t):
    """light at the change from `die` to `big` (26.45 s): the soft box of the first chip goes, the sun comes, the same in both places"""
    return ss(t, 26.0, 26.8)


def sun_lamp(sc, t):
    el, az, ang, col, k = sun(t)
    d = bpy.data.lights.new("SUN", "SUN")
    num(d, "energy", (9.6 * k + 6.3 * (1 - k)) * share(t))
    num(d, "color", col)
    num(d, "angle", ang * (math.pi / 180))
    ob = bpy.data.objects.new("SUN", d)
    sc.collection.objects.link(ob)
    stand(ob, lambda s: aimed(direction(sun(s)[1], sun(s)[0]) * 3), t)


def sky(sc, t):
    el, az, ang, col, k = sun(t)
    D = direction(az, el)
    w = bpy.data.worlds.new("SKY")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    n = T(w.node_tree)
    g = n.node("ShaderNodeTexCoord", "Generated")
    x, y, z = n.xyz(g)
    c = n.vm("DOT_PRODUCT", g, D)
    flat = n.vm("DOT_PRODUCT", n.vm("NORMALIZE", n.vec(x, y, 0)), direction(az, 0))
    up = z.max(0)
    # what the metals mirror: warm band over the edge under the sun, pale blue higher up, deep blue at the top
    warm = (flat * .5 + .5) ** 3.0
    low = n.mix(warm, (.10, .15, .24), (1.0, .52, .26))
    sky_ = n.mix(up.step(0, .22), low, (.12, .20, .36))
    sky_ = n.mix(up.step(.18, .9), sky_, (.022, .045, .105))
    halo = c.step(.80, 1.0) ** 3.0
    s1 = n.node("ShaderNodeBackground", Color=n.mix(k, (.085, .088, .09), n.scale(n.vm("ADD", sky_, n.scale((1.0, .62, .34), halo * 1.6)), .62)), Strength=1.0)
    if moving() or share(t) < 1:
        from silicon import die
        s1 = n.mixs(share(t), die.room(n), s1)
    # what the camera sees: black, a few faint stars
    vo = n.raw("ShaderNodeTexVoronoi", None, {"Vector": g, "Scale": 95})
    star = n.out(vo, "Distance").step(.012, .040, 1, 0) * (n.rgb(n.out(vo, "Color"))[0] ** 9.0)
    s2 = n.node("ShaderNodeBackground", Color=(.9, .95, 1), Strength=star * .9 * k)
    lp = n.raw("ShaderNodeLightPath")
    o = n.raw("ShaderNodeOutputWorld")
    w.node_tree.links.new(n.mixs(n.out(lp, "Is Camera Ray"), s1, s2).s, o.inputs[0])
    sun_lamp(sc, t)
    return D, k


def flat(sc, name, r, z, mat):
    p = Pile()
    x0, y0, x1, y1 = r
    p.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [[0, 1, 2, 3]])
    ob = p.mesh(name, [mat], sc)
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(ob, a, False)
    return ob


def air(sc, t, k):
    """thin air: one sheet above the clouds, the longer the way through it the more it shows. It ends softly a little beyond the edge"""
    v = kit.view("big", t)
    amt = ss(log2(v), math.log2(.02), math.log2(.35)) * (1 - .55 * ss(v, .85, 2.2))
    if not moving() and amt <= 0:
        return
    m, n = material("AIR")
    P = n.pos()
    x, y, z = n.xyz(P)
    cv = n.vm("DOT_PRODUCT", n.geo("Incoming"), (0, 0, 1)).abs().max(.05)
    tau = (.068 * amt) / cv
    T_ = 1.0 - (-tau).exp()
    vx, vy, vz = n.xyz(n.geo("Incoming"))
    gx, gy = x - vx * (z / vz.max(.02)), y - vy * (z / vz.max(.02))                  # where this ray meets the ground
    beyond = (gy.abs() - HY).max(gx.abs() - HX).max(0)
    edge_ = (-(beyond / .016)).exp()
    I = n.vm("SCALE", n.geo("Incoming"), scale=-1.0)
    s = n.vm("DOT_PRODUCT", I, tuple(direction(AZ, -17)))
    near = s.step(.80, 1.0) ** 2.0
    c = n.mix(near, (.055, .120, .240), (.66, .50, .38))
    c = n.mix((beyond / .004).clamp() * .7, c, (.10, .26, .60))                        # the thin blue line over the edge
    a = T_ * edge_
    n.finish(n.add(n.node("ShaderNodeBsdfTransparent", Color=n.mix(a, (1, 1, 1), (.25, .22, .18))), n.node("ShaderNodeEmission", Color=c, Strength=a * 1.5)))
    flat(sc, "AIR", (-1.6, -1.2, 1.6, HY + .20), .0150, m)


SUNSET = (28.45, 28.85)                 # seconds: disc and glare go out softly before join.py lights the wafer of `cosmos` round our chip (ROUND, 28.70 to 28.86 s). The lamp, the sky and the air stay


def disc(sc, t, k):
    """the sun one sees, and the light it throws into the lens. Two cards: the sun itself far behind everything, so that a wire can pass in front of it,
    and the glow of the lens in front of everything. Both go with the camera"""
    if not moving() and film.view("big", t) < .2:
        return
    come = ss(kit.view("big", t), .18, .34) * (1 - ss(t, *SUNSET)) if moving() else 1.0

    def card(far, size):
        def f(s):
            pos = np.array(film.plane("big", s)[0])
            a = math.radians(AZ)                                     # just above the edge, seen from here
            e = np.array([math.tan(a) * (HY - pos[1]), HY - pos[1], -pos[2]])
            ele = math.asin(e[2] / np.linalg.norm(e)) + math.radians(1.7 + CLIMB * (s - REST))
            d = np.array([math.sin(a) * math.cos(ele), math.cos(a) * math.cos(ele), math.sin(ele)])
            D = np.linalg.norm(pos)
            v = -pos / D
            x = np.cross(v, [0, 0, 1.0])
            x /= np.linalg.norm(x)
            m = np.eye(4)
            w = D * far * size
            m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x * w, np.cross(x, v) * w, -v * w, pos + d * D * far / max(float(d @ v), .05)
            return m
        return f
    for name, far, size in (("SUNDISC", 6.0, .06), ("GLARE", .12, 2.6)):
        m, n = material(name)
        q = n.vm("LENGTH", n.obj()) * size
        if name == "SUNDISC":
            light = 46.0 * (-((q / .0068) ** 3.0)).exp() + 5.0 * (-(q / .0085)).exp()                # no hard rim
            tint = n.mix((q / .012).clamp(), (1, .95, .86), (1, .72, .42))
        else:
            light = .55 / ((q / .020) ** 2.0 + .16) + .13 * (-(q / .07)).exp() + .018 * (-(q / .40)).exp()
            tint = n.mix((q / .035).clamp(), (1, .90, .74), (1, .66, .38))
        n.finish(n.add(n.node("ShaderNodeBsdfTransparent", Color=(1, 1, 1)), n.node("ShaderNodeEmission", Color=tint, Strength=light * come)))
        p = Pile()
        p.add([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [[0, 1, 2, 3]])
        ob = p.mesh(name, [m], sc)
        for a in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
            setattr(ob, a, False)
        stand(ob, card(far, size), t)


# name: from which width of the view it is needed, until which; how fast it drifts (widths of the chip a second), at which second it stands at its place
DRIFT = {"low": (0, .36, .0020, 27.4), "mid": (0, .36, .0045, REST), "far": (.070, 99, .0045, REST)}


def sunk(t):
    """the camera of `die` aims at the silicon, .30 of its widths over the board. Here the ground is z = 0, so everything stands that much lower, otherwise the picture
    jumps by 1.3 % at 26.45 s. From far away it is nothing (under a fifth of a picture point at 28.95 s), the stills there stay as they were"""
    return -.30 * DIE if moving() or film.view("big", t) < .055 else 0.0


def weather(sc, t):
    """`low` = a few thin shreds under the others, near the middle, from about 27.0 s on. `mid` = the finer clouds near the middle, `far` = the whole field.
    `mid` and `far` change over while we rise fast (28.4 to 28.65 s); before that `far` is only outside of the box of `mid`. All drift with the wind"""
    from silicon.clouds import SETS, BASE
    T_ = clock(t)
    late, z0 = ss(kit.view("big", T_), .20, .36), sunk(t)
    (x0, x1), (y0, y1) = SETS["mid"]["x"], SETS["mid"]["y"]
    for name, (lo, hi, speed, rest) in DRIFT.items():
        if not moving() and not lo <= film.view("big", t) < hi:
            continue
        f = f"{CACHE}/cloud_{name}{'' if name == 'low' else '_torn'}.vdb"         # tear.py: the round ones that pass closest under the camera at 28.2 to 28.6 s are shreds
        if not os.path.exists(f):
            print("no clouds yet", name)
            continue
        d = bpy.data.volumes.new("CLOUDS")
        d.filepath = f
        ob = bpy.data.objects.new("CLOUDS_" + name.upper(), d)
        sc.collection.objects.link(ob)

        def go(s, ob=ob, lo=lo, hi=hi, speed=speed, rest=rest):         # no blur of its own: it moves less than a tenth of a picture point while the light falls in
            q = WIND * (speed * (s - rest))
            ob.location = (q[0], q[1], z0 if lo <= film.view("big", s) < hi else -60.0)         # not needed: far below, where no ray meets it
        go(t)
        if moving():
            from common import move
            move.call(go)
        m, n = material("CLOUD")
        a = n.node("ShaderNodeAttribute", "Fac", dict(attribute_name="density"))
        col = (.996, .996, .997)
        if moving() or late < 1:
            if name == "low":
                a = a * (1 - late)
            else:
                x, y, z = n.xyz(n.obj())
                inside = x.step(x0 + .004, x0 + .016) * x.step(x1 - .016, x1 - .004, 1, 0) * y.step(y0 + .004, y0 + .016) * y.step(y1 - .016, y1 - .004, 1, 0) * (1 - late)
                a = a * (inside if name == "mid" else 1 - inside)
        x, y, z_ = n.xyz(n.pos())
        if name == "far":                                               # what drifts over the edge of the chip dissolves
            a = a * (x.abs() - HX).max(y.abs() - HY).step(-.0062, -.0010, 1, 0)
        if name != "low":
            col = n.mix(z_.step(BASE - .0002, BASE + .0016), (.972, .976, .984), col)                  # a little darker at the floor
        vol = n.node("ShaderNodeVolumePrincipled", 0, None, Color=col, Density=a * 3400.0, Anisotropy=.40)
        for l in list(m.node_tree.links):
            if l.to_socket.name == "Density Attribute":
                m.node_tree.links.remove(l)
        vol.s.node.inputs["Density Attribute"].default_value = ""
        n.finish(vol=vol)
        d.materials.append(m)
        d.render.space = "WORLD"
        if name == "mid":
            d.render.step_size = .00015                                 # two cells a step: looks the same as one, a third less time
        if name == "low":
            d.render.step_size = .00010
    sc.cycles.volume_biased = True                                      # the newer way gives points below zero at the rims, and the denoiser makes black dots of them
    sc.cycles.volume_bounces = 8                                        # white clouds need light that turns several times
    sc.cycles.max_bounces = 16


def load(sc, t, q="draft"):
    T_ = clock(t)                                                       # t itself for a still, a number that follows the film otherwise
    v = kit.view("big", T_)
    px = v / 2560
    ground(sc, px)
    build(sc, t, px)
    if moving() or v < .055:
        from silicon import board
        board.load(sc, t, q, DIE)
    for ob in sc.objects:                                               # all that stands on the ground; the lights and the clouds see to themselves
        ob.location.z += sunk(t)
    D, k = sky(sc, T_)
    if moving() or share(t) < 1:
        from silicon import die
        die.studio(sc, t, DIE)
    weather(sc, t)
    air(sc, T_, k)
    disc(sc, T_ if moving() else t, k)
    if moving():
        sc.render.use_persistent_data = True                            # everything that stands still stays on the card from picture to picture
    d = v / 2 / film.HALF
    blur = .0054 * (1 - ss(T_, 26.45, 27.4))
    if moving() or blur > 1e-5:
        return {"fstop": film.LENS / 1000 / (high(blur, 1e-6) * v * 6.0), "focus": d}
    return {}
