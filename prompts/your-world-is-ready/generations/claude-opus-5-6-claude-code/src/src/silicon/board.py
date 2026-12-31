"""The circuit board round the first chip, used by both places. Built in widths of the first chip, board surface at z = 0 of its own object.
die.py puts it at z = -.30 (one unit = one width), big.py puts it into the ground of the big chip, 4885 times smaller."""
import math

import bpy
import numpy as np

from silicon import kit, land
from silicon.kit import Pile, material

HOLE = 8.6                       # half width of the board that is built here (half height .86 of it)
FOOT = -.30
LIDS = [(3.35, .55, 0), (-3.45, -.35, 0), (.45, 3.10, 0), (-3.30, 3.45, 0), (4.05, 3.85, 0), (3.6, -3.0, 0), (-.2, -3.35, 0), (-7.0, 1.6, 0), (7.4, 1.9, 0), (0.9, 6.5, 0), (-4.2, 7.2, 0), (6.2, 7.0, 0), (-7.4, 5.6, 0), (8.0, 5.4, 0), (-7.6, -3.2, 0), (7.4, -2.4, 0)]


def text_picture(name, lines, size, w, h, logo=None):
    """white letters on black, computed with Pillow or, without it, with Blender's own font drawing"""
    import blf
    raise NotImplementedError


def letters(p, text, x, y, size, z, mat, font="BarlowCondensed-Medium.ttf", space=1.06, depth=.0):
    """real letters as flat faces, from the font's outlines"""
    f = bpy.data.fonts.get(font) or bpy.data.fonts.load("/root/worlds/src/common/fonts/" + font)
    c = bpy.data.curves.new("txt", "FONT")
    c.body, c.font, c.size, c.space_character, c.align_x, c.align_y = text, f, size, space, "CENTER", "CENTER"
    c.resolution_u = 3
    ob = bpy.data.objects.new("txt", c)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    n = len(me.vertices)
    v = np.zeros(n * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3) + (x, y, z)
    me.calc_loop_triangles()
    q = np.zeros(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", q)
    q = q.reshape(-1, 3)
    p.add(v, np.c_[q, q[:, 2]], mat, .5)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


def nested(p, x, y, e, z, mat, w=.085):
    for f in (1.0, .64, .28):
        a, t = e * f / 2, e * w
        for r in ((-a, -a, a, -a + t), (-a, a - t, a, a), (-a, -a + t, -a + t, a - t), (a - t, -a + t, a, a - t)):
            p.add([(x + r[0], y + r[1], z), (x + r[2], y + r[1], z), (x + r[2], y + r[3], z), (x + r[0], y + r[3], z)], [[0, 1, 2, 3]], mat, .5)


def lid_metal():
    """nickel lid with brushed lines, rubbed edges and half a fingerprint in the side light"""
    m, n = material("LID")
    P = n.obj()
    x, y, z = n.xyz(P)
    brush = n.noise(n.vm("MULTIPLY", P, (7.0, 420.0, 1)), 1.0, 4, .6)
    mid = n.noise(P, 6, 5, .62)
    fine = n.noise(P, 160, 4, .65)
    c = n.mix(mid.step(.35, .7), (.66, .61, .53), (.80, .76, .69))
    # the print: ridges round a loop, only where the finger really touched
    fx, fy = x - 2.62, y - .66
    a = .5
    u, v = fx * math.cos(a) - fy * math.sin(a), fx * math.sin(a) + fy * math.cos(a)
    warp = n.noise(P, 5.0, 2, .5) * .16
    ring = ((u * 1.25) ** 2.0 + (v - .05) ** 2.0 + .004).sqrt() + warp
    ridge = ((ring * (6.2832 / .036)).sin() * .5 + .5).step(.35, .75)
    touch = ((u / .27) ** 2.0 + (v / .36) ** 2.0).step(.45, 1.0, 1, 0) * n.noise(P, 9.0, 3, .6).step(.36, .52) * (fx + .10 * n.noise(P, 11, 2) + .12).step(0, .16)
    grease = ridge * touch
    ro = .20 + .16 * (brush - .5) + .14 * (mid - .4) + .06 * fine + grease * .30
    c = n.mix(grease * .35, c, (.40, .38, .34))
    c = n.mix(fine.step(.66, .78) * .4, c, (.25, .21, .16))
    n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=ro, Normal=n.bump(brush * .0011 + mid * .0016 + grease * .0004, 1, 1)))
    return m


def mask_paint(px):
    """dark green-black paint over copper tracks"""
    m, n = material("BOARD")
    P = n.obj()
    x, y, z = n.xyz(P)
    img = kit.load("/root/worlds/cache/silicon/board.png")
    r, g, b = n.rgb(n.img(img, n.vec(x / 9.0 + .21, y / 9.0 + .47), "Linear", "REPEAT"))
    bare = (g - b).max(0).step(.3, .6)
    hole = b.step(.4, .7)
    weave = (n.xyz(n.vm("SCALE", P, scale=52.0))[0].sin() * n.xyz(n.vm("SCALE", P, scale=52.0))[1].sin())
    big, mid, fine = n.noise(P, .5, 4, .6), n.noise(P, 5, 5, .65), n.noise(P, 90, 4, .65)
    c = n.mix(big, (.006, .018, .012), (.010, .026, .018))
    c = n.mix(r.step(.2, .8), c, (.022, .066, .036))
    flux = n.noise(P, 1.7, 5, .6).step(.57, .70)
    c = n.mix(flux * .30, c, (.11, .075, .030))
    lint = fine.step(.60, .80) * mid.step(.35, .65)
    c = n.mix(lint * .35, c, (.16, .15, .13))
    c = n.mix(bare, c, (.72, .70, .66))
    c = n.mix(hole, c, (.004, .004, .004))
    ro = .22 + .18 * (mid - .35) + .16 * lint + .10 * flux
    h = r.step(.1, .9) * .010 + bare * .006 - hole * .03 + weave * .0009 + mid * .004 + fine * .0008
    n.finish(n.pbr(Base_Color=c, Metallic=bare * (1.0 - hole), Roughness=ro, Coat_Weight=.35 * (1.0 - bare), Coat_Roughness=.10, Normal=n.bump(h, 1, 1)))
    return m


def materials(px):
    from silicon import die
    s = die.simple
    m = {k: bpy.data.materials.get(k) for k in ("CERAMIC", "GOLD_PLATE", "GOLD_WIRE")}
    m["CERAMIC"] = m["CERAMIC"] or die.ceramic()
    m["GOLD_PLATE"] = m["GOLD_PLATE"] or die.gold("GOLD_PLATE", .26)
    names = ["paint", "copper", "gold", "tin", "epoxy", "ceramic", "beige", "sheen", "print", "plastic", "lid", "flux"]
    mats = [mask_paint(px), s("COPPER_", (.90, .46, .30), .30, 1, 0, 14, .002), m["GOLD_PLATE"], s("SOLDER", (.62, .61, .60), .22, 1, 0, 11, .006), s("EPOXY_", (.022, .021, .022), .46, 0, 0, 120, .0012), m["CERAMIC"],
            s("MLCC", (.42, .29, .18), .38, 0, .3, 24, .0015), s("SHEET", (.70, .69, .67), .30, 1, 0, 9, .003), s("SILK", (.72, .72, .69), .62, 0, 0, 60, .0005), s("PLASTIC_", (.020, .021, .024), .36, 0, .15, 40, .001), lid_metal(),
            s("FLUX", (.30, .17, .05), .10, 0, 1.0, 6, .004, .55)]
    return mats, {k: i for i, k in enumerate(names)}


# ------------------------------------------------------------------ parts, each made of a few lofts. r = turn in quarter turns
def put_(p, v, q, x, y, turn, mat, rnd=.5, smooth=False, tilt=0.0):
    c, s = math.cos(turn), math.sin(turn)
    w = v.copy()
    w[:, 0], w[:, 1] = x + v[:, 0] * c - v[:, 1] * s, y + v[:, 0] * s + v[:, 1] * c
    p.add(w, q, mat, rnd, smooth)


def rbox(hx, hy, z0, z1, b, r=None, top=1.0):
    """box with round edges"""
    r = b if r is None else r
    k = [(hx - b * (1 - math.cos(a)), hy - b * (1 - math.cos(a)), r, z1 - b + b * math.sin(a)) for a in np.linspace(0, math.pi / 2, 4)]
    return kit.loft([(hx * top, hy * top, r, z0)] + k, 3)


def fillet(hx, hy, h, w):
    """solder that climbs up the end of a part"""
    a = np.linspace(0, 1, 6)
    return kit.loft([(hx + w * (1 - t) ** 1.8, hy + w * .5 * (1 - t) ** 1.8, .3 * w + .01, h * t ** 1.5) for t in a], 3, cap_top=True)


def two_ends(p, M, x, y, L, W, H, turn, kind, rng, code=None):
    """capacitor (kind 0) or resistor (kind 1) with solder at both ends"""
    r = rng.random()
    b = min(W, H) * .12
    v, q = rbox(L * .5 - L * .02, W * .5 * .97, .004, H, b)
    put_(p, v, q, x, y, turn, M["beige"] if kind == 0 else M["epoxy"], r, True)
    c, s = math.cos(turn), math.sin(turn)
    for e in (-1, 1):
        o = e * L * .39
        v, q = rbox(L * .115, W * .5, .003, H * 1.03, b)
        put_(p, v, q, x + o * c, y + o * s, turn, M["tin"], rng.random(), True)
        o = e * L * .44
        v, q = fillet(L * .06, W * .46, H * rng.uniform(.5, .9), L * rng.uniform(.13, .20))
        put_(p, v, q, x + o * c, y + o * s, turn, M["tin"], rng.random(), True)
    if kind == 1:
        letters(p, code or str(rng.choice(["103", "472", "220", "101", "000", "331", "1002"])), 0, 0, W * .62, 0, M["print"])
        w = p.v[-1]
        xx, yy = w[:, 0].copy(), w[:, 1].copy()
        w[:, 0], w[:, 1], w[:, 2] = x + xx * c - yy * s, y + xx * s + yy * c, H + .0012
    if rng.random() < .35:                                              # a thin puddle of flux round it
        v, q = kit.blob((0, 0, .001), (L * rng.uniform(.6, .8), W * rng.uniform(.7, 1.1), .004), 26, 8, int(rng.integers(1e6)), .12)
        put_(p, v, q, x, y, turn, M["flux"], 0, True)


def closed_case(p, M, x, y, turn, rng, w=1.10, h=.90):
    v, q = kit.loft([(w, h, .03, .012), (w, h, .03, .345), (w - .004, h - .004, .028, .355), (w - .012, h - .012, .024, .358)], 5)
    put_(p, v, q, x, y, turn, M["ceramic"], rng.random(), True)
    v, q = kit.loft([(w - .235, h - .225, .06, .3575), (w - .235, h - .225, .06, .3605), (w - .237, h - .227, .06, .3612)], 6)
    put_(p, v, q, x, y, turn, M["gold"], rng.random(), True)
    a, b = w - .285, h - .275
    v, q = kit.loft([(a, b, .055, .360), (a, b, .055, .384), (a - .003, b - .003, .053, .388), (a - .010, b - .010, .05, .3895)], 6)
    put_(p, v, q, x, y, turn, M["lid"], rng.random(), True)
    k = len(p.v)
    nested(p, -.42, .22, .30, .3903, M["print"])
    letters(p, "assembled in new york", -.17, -.30, .085, .3903, M["print"])
    letters(p, f"{rng.integers(10, 99)}{rng.choice(list('ABCDEFGH'))} {rng.integers(1000, 9999)}-{rng.integers(1, 9)}", .30, .28, .085, .3903, M["print"])
    letters(p, f"LOT {rng.integers(100, 999)}", .27, .14, .070, .3903, M["print"])
    c, s = math.cos(turn), math.sin(turn)
    for i in range(k, len(p.v)):
        g = p.v[i]
        xx, yy = g[:, 0].copy(), g[:, 1].copy()
        g[:, 0], g[:, 1] = x + xx * c - yy * s, y + xx * s + yy * c
    legs(p, M, x, y, w, h, turn, rng, .118, "gold")


def legs(p, M, x, y, w, h, turn, rng, pitch, mat, hi=.16):
    """bent legs all round, each with its solder"""
    prof = np.array([[-.02, hi], [.045, hi], [.062, hi - .010], [.085, .030], [.100, .014], [.190, .012]])
    t, wd = .010, pitch * .42
    for side, (L, o) in enumerate(((w, h), (h, w), (w, h), (h, w))):
        n = int(2 * L / pitch) - 1
        a = turn + (0, math.pi / 2, math.pi, -math.pi / 2)[side]
        ca, sa = math.cos(a), math.sin(a)
        for i in range(n):
            u = (i - (n - 1) / 2) * pitch
            v = []
            for d, z in prof:
                for e, zz in ((-1, -t), (1, -t), (1, t), (-1, t)):
                    v.append((u + e * wd / 2, -(o + d), z + zz * .5 + (0 if d > .05 else 0)))
            v = np.array(v)
            q = []
            for k in range(len(prof) - 1):
                for j in range(4):
                    q.append([k * 4 + j, k * 4 + (j + 1) % 4, k * 4 + 4 + (j + 1) % 4, k * 4 + 4 + j])
            q.append([20, 21, 22, 23])
            for vv, qq, mm in ((v, np.array(q), M[mat]),):
                g = vv.copy()
                g[:, 0], g[:, 1] = x + vv[:, 0] * ca - vv[:, 1] * sa, y + vv[:, 0] * sa + vv[:, 1] * ca
                p.add(g, qq, mm, rng.random())
            f, fq = kit.blob((0, 0, .004), (wd * .85, .062, .015 * rng.uniform(.8, 1.3)), 10, 6, int(rng.integers(1e6)), .06)
            f = f + (u, -(o + .150), 0)
            g = f.copy()
            g[:, 0], g[:, 1] = x + f[:, 0] * ca - f[:, 1] * sa, y + f[:, 0] * sa + f[:, 1] * ca
            p.add(g, fq, M["tin"], rng.random(), True)


def small_ic(p, M, x, y, w, h, turn, rng):
    v, q = kit.loft([(w * .97, h * .97, .012, .03), (w, h, .014, .085), (w * .972, h * .972, .014, .165), (w * .968, h * .968, .014, .170)], 3)
    put_(p, v, q, x, y, turn, M["epoxy"], rng.random(), True)
    k = len(p.v)
    letters(p, f"{rng.choice(list('KLMNR'))}{rng.integers(100, 999)}{rng.choice(list('ACX'))}", 0, h * .22, min(w, h) * .36, .1706, M["print"])
    letters(p, f"{rng.integers(1000, 9999)}", 0, -h * .28, min(w, h) * .28, .1706, M["print"])
    c, s = math.cos(turn), math.sin(turn)
    for i in range(k, len(p.v)):
        g = p.v[i]
        xx, yy = g[:, 0].copy(), g[:, 1].copy()
        g[:, 0], g[:, 1] = x + xx * c - yy * s, y + xx * s + yy * c
    legs(p, M, x, y, w, h, turn, rng, .085, "tin", .085)


def header(p, M, x, y, n, turn, rng):
    """black plastic strip with two rows of gold pins"""
    P = .254
    c, s = math.cos(turn), math.sin(turn)
    for i in range(n):
        for j in (-.5, .5):
            u, w = (i - (n - 1) / 2) * P, j * P
            X, Y = x + u * c - w * s, y + u * s + w * c
            v, q = kit.loft([(.118, .118, .03, .0), (.121, .121, .03, .20), (.114, .114, .03, .25)], 2)
            put_(p, v, q, X, Y, turn, M["plastic"], rng.random())
            b = rng.normal(size=2) * .006
            v, q = kit.loft([(.032, .032, .002, .2), (.032, .032, .002, .80), (.014, .014, .001, .86)], 1)
            v[:, :2] += b * (v[:, 2:] / .8)
            put_(p, v, q, X, Y, turn, M["gold"], rng.random())


def screw(p, M, x, y, turn, rng):
    a = np.linspace(0, math.pi / 2, 7)
    v, q = kit.loft([(.40, .40, .40, 0), (.40, .40, .40, .012), (.39, .39, .39, .015)], 9)
    put_(p, v, q, x, y, 0, M["tin"], .5, True)
    prof = [(.30, .30, .30, .015), (.30, .30, .30, .05)] + [(.30 * math.cos(t) * 1.0 + 0, .30 * math.cos(t), .30 * math.cos(t), .05 + .11 * math.sin(t)) for t in a[1:5]] + [(.16, .16, .16, .152), (.155, .155, .155, .146), (.150, .150, .150, .05)]
    v, q = kit.loft(prof, 9)
    put_(p, v, q, x, y, turn, M["lid"], .5, True)


def can(p, M, x, y, r, h, rng):
    v, q = rbox(r * 1.05, r * 1.05, 0, .07, .01, r * .3)
    put_(p, v, q, x, y, 0, M["plastic"], rng.random(), True)
    b = .02
    v, q = kit.loft([(r * .96, r * .96, r, .06), (r, r, r, .09), (r, r, r, .16), (r * .95, r * .95, r, .19), (r, r, r, .22), (r, r, r, h - .05), (r * .985, r * .985, r, h - .02), (r * .93, r * .93, r, h), (r * .90, r * .90, r, h - .004), (r * .88, r * .88, r, h - .010)], 9)
    put_(p, v, q, x, y, rng.random() * 6, M["sheen"], rng.random(), True)
    v, q = kit.loft([(r * .86, r * .30, r * .05, h - .0095), (r * .86, r * .30, r * .05, h - .0085)], 3)
    put_(p, v, q, x, y, .4, M["plastic"], .5)


def build(mats, M):
    rng = np.random.default_rng(21)
    p = Pile()
    H = HOLE * .86
    taken = [(0, 0, 1.36, 1.16)]

    def free(x, y, w, h):
        if abs(x) + w > HOLE or abs(y) + h > H:
            return False
        for a, b, c, d in taken:
            if abs(x - a) < w + c and abs(y - b) < h + d:
                return False
        taken.append((x, y, w, h))
        return True
    # our own case stands open: only its legs and its writing are made here
    legs(p, M, 0, 0, 1.10, .90, 0, rng, .118, "gold", .13)
    for x, y, r in LIDS:
        if free(x, y, 1.36, 1.16):
            closed_case(p, M, x + rng.normal() * .01, y + rng.normal() * .01, r + rng.normal() * .006, rng)
    for x, y, n, r in ((1.9, 1.95, 7, 0), (-1.75, -1.75, 6, 0), (5.9, -.3, 8, math.pi / 2), (-5.55, 3.4, 9, math.pi / 2), (2.2, 4.75, 9, 0), (-5.6, -2.4, 6, math.pi / 2)):
        l = n * .254 / 2 + .06
        if free(x, y, *((l, .32) if r == 0 else (.32, l))):
            header(p, M, x, y, n, r, rng)
    for x, y in ((-1.95, 1.75), (5.75, 2.2), (-5.6, .6), (2.1, -4.6), (-1.6, 5.1), (9.8, .4), (-9.6, 3.6), (3.4, 5.9)):
        if free(x, y, .46, .46):
            screw(p, M, x, y, rng.random() * 3, rng)
    for x, y, w, h in ((-1.55, 2.75, .42, .30), (1.95, -1.70, .50, .34), (5.65, 4.2, .40, .30), (-5.3, 5.3, .5, .34), (-1.95, -3.2, .40, .30), (5.5, -2.2, .4, .3), (-2.0, 4.0, .34, .26)):
        if free(x, y, w + .25, h + .25):
            small_ic(p, M, x, y, w, h, 0, rng)
    for x, y, r, h in ((2.45, 2.75, .30, .62), (2.0, 3.45, .30, .62), (-1.85, .55, .24, .50), (-1.85, -.15, .24, .50), (5.6, 5.3, .33, .7), (-5.4, 7.2, .33, .7), (-5.55, -.9, .28, .55)):
        if free(x, y, r + .05, r + .05):
            can(p, M, x, y, r, h, rng)
    # groups of small parts in rows, then single ones
    n = 0
    for k in range(5200):
        x, y = rng.uniform(-HOLE, HOLE), rng.uniform(-H, H)
        near = abs(x) < 6 and abs(y) < 6
        if k < 420:
            L = float(rng.choice([.16, .20, .20, .32]))
            m, turn = int(rng.integers(2, 8)), int(rng.random() < .5)
            W = L * .5
            g = W * rng.uniform(1.7, 2.2)
            hx, hy = (m * g / 2, L * .8) if turn else (L * .8, m * g / 2)
            if free(x, y, hx + .03, hy + .03):
                kind = int(rng.random() < .45)
                for i in range(m):
                    o = (i - (m - 1) / 2) * g
                    if rng.random() < .05:
                        continue
                    a = rng.normal() * .025
                    two_ends(p, M, x + (o if turn else 0) + rng.normal() * .004, y + (0 if turn else o) + rng.normal() * .004, L, W, L * (.45 if kind == 0 else .26), turn * math.pi / 2 + a, kind, rng)
                    n += 1
        else:
            L = float(rng.choice([.10, .16, .16, .20]))
            turn = int(rng.random() < .5)
            hx, hy = (L * .5, L * .8) if turn else (L * .8, L * .5)
            if (rng.random() < (.55 if near else .8)) and free(x, y, hx + .02, hy + .02):
                kind = int(rng.random() < .4)
                two_ends(p, M, x, y, L, L * .5, L * (.48 if kind == 0 else .26), turn * math.pi / 2 + rng.normal() * .03, kind, rng)
                n += 1
        if n > 1500:
            break
    # white print: names and frames beside the parts
    i = 0
    for x, y, w, h in list(taken):
        if w < .34 and rng.random() < .75 and abs(x) < 7:
            letters(p, f"{rng.choice(list('CRLD'))}{rng.integers(1, 400)}", x + (w + .11 if rng.random() < .5 else 0) * 1.0, y + h + .055, .095, .0016, M["print"])
            i += 1
        elif w > .3:
            t = .007
            a, b = w - .02, h - .02
            for r in ((-a, -b, a, -b + t), (-a, b - t, a, b), (-a, -b, -a + t, b), (a - t, -b, a, b)):
                p.add([(x + r[0], y + r[1], .0014), (x + r[2], y + r[1], .0014), (x + r[2], y + r[3], .0014), (x + r[0], y + r[3], .0014)], [[0, 1, 2, 3]], M["print"], .5)
            letters(p, f"U{rng.integers(1, 40)}", x - a + .16, y + b - .10, .13, .0016, M["print"])
    # a stray fiber and lint
    for j, (fx, fy, fz, l, r) in enumerate(((1.35, -1.25, .012, 1.9, .0042), (-2.4, 1.9, .39, .8, .0028), (3.0, 1.5, .40, .5, .0025), (-1.4, 1.5, .02, .6, .0025))):
        g = np.random.default_rng(40 + j)
        k = 70
        a = np.cumsum(np.convolve(g.normal(size=k), np.hanning(9), "same") * .10) + g.uniform(0, 6)
        q3 = np.c_[fx + np.cumsum(np.cos(a)) * l / k, fy + np.cumsum(np.sin(a)) * l / k, fz + .05 * np.abs(np.sin(np.linspace(.2, 6, k)))]
        v, q = kit.tube(q3, r, 8)
        p.add(v, q, M["print"], .3, True)
    for j in range(500):
        x, y = rng.uniform(-6, 6), rng.uniform(-5, 6)
        v, q = kit.blob((x, y, .004), rng.uniform(.5, 1.6, 3) * .004 * math.exp(rng.normal() * .5), 7, 4, j, .25)
        p.add(v, q, M["print"], .5, True)
    print("board: small parts", n, "names", i, "faces", sum(len(a) for a in p.q), flush=True)
    return p


def load(sc, t, q="draft", scale=1.0):
    """scale 1 for `die`, 1/4885 for `big`"""
    from common import film
    from silicon import die
    kit.BUMP = scale
    mats, M = materials(1)
    dz = FOOT * 0 if scale != 1.0 else FOOT
    p = build(mats, M)
    p.mesh("BOARD", mats, sc, (0, 0, dz), scale)
    if scale == 1.0:
        g = Pile()
        e = 60.0
        g.add([(-e, -e, 0), (e, -e, 0), (e, e, 0), (-e, e, 0)], [[0, 1, 2, 3]])
        g.mesh("BOARD_FLOOR", mats[:1], sc, (0, 0, dz))
        from silicon import big                                          # farther away: the same land as in the big place, 4885 times larger
        k = 1 / big.DIE
        name, S, H, size, _ = big.LEVELS[2]
        B = land.Box()
        land.fill(B, (-S, -S * .86, S, S * .86), size, np.random.default_rng(102), (-H, -H * .86, H, H * .86), (9, 60), (.9, 2.4))
        px = kit.view("die", kit.clock(t)) / 2560
        B.done("FAR", big.mats(px, size * k, k), sc, (0, 0, dz), k)
    else:
        for f in (die.silicon_far, die.case, die.dust, die.writing):
            ob = f(sc)
            for o in [ob]:
                o.scale = (scale,) * 3
                o.location = (0, 0, -FOOT * scale)
        kit.BUMP = 1.0
        # the green paint of `die` lies here too and gives way to the paint of the land soon after the change
        w = kit.ss(kit.clock(t), 26.55, 27.15)
        if kit.moving() or w < 1:
            m = mats[0].copy()
            if kit.moving() or w > 0:
                n = kit.T(m.node_tree)
                o = [k for k in m.node_tree.nodes if k.type == "OUTPUT_MATERIAL"][0]
                src = o.inputs[0].links[0].from_socket
                mix = n.mixs(w, kit.S(m.node_tree, src), n.node("ShaderNodeBsdfTransparent", Color=(1, 1, 1)))
                m.node_tree.links.new(mix.s, o.inputs[0])
            g = Pile()
            e = 60.0
            g.add([(-e, -e, 0), (e, -e, 0), (e, e, 0), (-e, e, 0)], [[0, 1, 2, 3]])
            g.mesh("BOARD_FLOOR", [m], sc, (0, 0, 0), scale)
            sc.objects["GROUND"].location.z = -.001 * scale
