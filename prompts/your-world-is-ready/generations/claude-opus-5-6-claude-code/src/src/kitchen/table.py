"""The table and what lies on it: mug, cold noodles, napkin, charger, post, pen, tangerine, the smallest doll. And the wall lamp."""
import math

import numpy as np

from kitchen.kit import *
from kitchen.room import glass, woodmat

ZT = .74
LAMP = (-.445, .295, 1.150)       # middle of the shade


def top():
    n = NT("TABLE_TOP")
    c = n.mix(1, n.img("table2_col.png", interp="Cubic"), (1.75, 1.72, 1.62), "MULTIPLY")
    r = n.img("table2_rgh.png", data=True)
    h = n.img("table2_hgt.png", data=True, interp="Cubic")
    c = n.mix(n.mul(n.rng(n.noise(260, 3, .6), .66, .8), .25), c, (.32, .27, .2))
    bv = n.new("Bevel", {"Radius": .009}, samples=8).outputs[0]             # the edge: varnish gone, pale wood, dents
    ed = n.rng(n.new("VectorMath", {0: bv, 1: n.new("NewGeometry").outputs["Normal"]}, operation="DOT_PRODUCT").outputs["Value"], .995, .80)
    ed = n.mul(ed, n.rng(n.noise(24, 6, .7), .30, .62))
    c = n.mix(n.mul(ed, .65), c, (.36, .215, .115))
    r = n.mixf(ed, r, .62)
    h2 = n.add(n.mul(n.mul(ed, n.noise(130, 4, .6)), -.0016), n.mul(h, .0011))
    h2 = n.add(h2, 0) if False else n.add(h2, n.mul(n.noise(2.2, 3, .5), .0035))
    m = n.surf(n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(h2, 1.0), Coat_Weight=0))
    x0, x1, y0, y1, th = -.70, .70, -.39, .448, .027
    o = rrect(x1 - x0, y1 - y0, .016, 6, 0, (y0 + y1) / 2)
    ob = plate("table_top", o, th, m, None, .0045, loc=(0, 0, ZT - th), seg=4)
    me = ob.data
    L = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            k = 0 if abs(p.normal.z) > .5 else (v.z * .9)
            L.data[li].uv = ((v.x - x0) / 1.4 + k * .3, (v.y - y0) / (y1 - y0) * .995 + k * (1 if p.normal.y < -.5 else 0))
    p = paint("TABLE_LEGS", (.42, .40, .32), .4, 1.0, chips=.8, under=(.15, .08, .04), brush=(1, 1, .15))
    for y in (y0 + .055, y1 - .075):
        box("table_apron", (x0 + .07, y, ZT - th - .095), (x1 - .07, y + .020, ZT - th), p, .002)
    for x in (x0 + .055, x1 - .075):
        box("table_apron", (x, y0 + .08, ZT - th - .095), (x + .020, y1 - .08, ZT - th), p, .002)
    for x in (x0 + .070, x1 - .070):
        for y in (y0 + .070, y1 - .070):
            prof = [(.020, 0), (.022, .004), (.0235, .12), (.027, .36), (.031, .52), (.0335, .555), (.028, .565), (.0335, .575), (.034, .585), (.029, .60)]
            lathe("table_leg", prof, p, 32, loc=(x, y, 0))
            box("table_block", (x - .032, y - .032, .60), (x + .032, y + .032, ZT - th), p, .003)


def mug(loc, rot=2.5):
    """hand-thrown mug, half full of cold tea, string of the bag over the rim"""
    n = NT("MUG")
    x, y, z = n.sep(n.obj())
    edge = n.add(z, n.mul(n.noise(35, 4), .010))
    c = n.mix(n.rng(edge, .022, .026), (.23, .135, .075), n.mix(n.noise(18, 4, .6), (.10, .165, .185), (.15, .225, .24)))
    c = n.mix(n.mul(n.rng(n.vor(330), .08, .17, 1, 0), .7), c, (.045, .028, .018))
    c = n.mix(n.mul(n.rng(z, .0885, .0925), .7), c, (.24, .14, .075))
    r = n.mixf(n.rng(edge, .022, .026), .75, n.mixf(n.noise(22, 5), .06, .20))
    m = n.surf(n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(n.add(n.mul(n.m1("SINE", n.mul(z, 1100)), .5), n.mul(n.noise(60, 3), 1.2)), .00035)))
    e = empty("MUG", loc, (0, 0, rot))
    lathe("mug", [(0, .003), (.029, .003), (.030, 0), (.034, .0), (.0365, .004), (.0405, .03), (.0415, .06), (.0405, .0925), (.0395, .0945), (.0378, .0935), (.0378, .06), (.0365, .03), (.033, .008), (0, .007)], m, 72, e, wob=.006)
    tube("mug_ear", [(.0385, 0, .080), (.053, 0, .084), (.068, 0, .074), (.071, 0, .055), (.064, 0, .036), (.050, 0, .024), (.0375, 0, .022)], [.0062, .0056, .0055, .0056, .0056, .006, .0068], m, 14, e, 6, flat=(1.0, 1.45))
    t = NT("TEA")
    tm = t.surf(t.bsdf(Base_Color=(.055, .017, .004), Roughness=.03, IOR=1.33))
    lathe("tea", [(0, .052), (.030, .052), (.0366, .0522), (.0374, .0532)], tm, 48, e)
    st = cloth("TEA_STRING", (.6, .58, .5), thread=.001)
    tube("tea_string", [(.020, .010, .053), (.030, .016, .075), (.0355, .0165, .0945), (.0412, .018, .092), (.0435, .019, .06), (.0435, .020, .045)], .0005, st, 6, e, 5)
    tg = NT("TEA_TAG")
    gm = tg.surf(tg.bsdf(Base_Color=tg.mix(tg.m1("LESS_THAN", tg.sep(tg.obj())[1], -.002), (.60, .57, .46), (.34, .07, .045)), Roughness=.6))
    sheet("tea_tag", .018, .021, gm, 6, 6, lambda x, y: .0007 * np.sin(x * 160), e, loc=(.0447, .0205, .034), rot=(math.pi / 2 - .05, 0, math.pi / 2 + .5))
    return e


def noodles(loc, rot=.45):
    """paper pail with cold noodles and two chopsticks"""
    n = NT("PAIL")
    im = n.img("box.png")
    gre = n.rng(n.noise(28, 5, .65), .56, .70)
    c = n.mix(n.mul(gre, .55), im, (.45, .30, .14))
    m = n.surf(n.bsdf(Base_Color=c, Roughness=n.mixf(gre, .42, .22), Normal=n.bump(n.noise(20, 3), .0007), Subsurface_Weight=.08, Subsurface_Radius=(.002, .0015, .001)))
    e = empty("NOODLES", loc, (0, 0, rot))
    a, b, h = (.046, .037), (.061, .050), .088
    th = .0009
    def ring(q, z):
        return [(-q[0], -q[1], z), (q[0], -q[1], z), (q[0], q[1], z), (-q[0], q[1], z)]
    V = ring(a, .001) + ring(b, h)
    F = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    uv = [(.2, .2), (.8, .2), (.8, .8), (.2, .8)] * 1
    luv = [(.02, .02), (.05, .02), (.05, .05), (.02, .05)] + [(0, 0), (1, 0), (1, 1), (0, 1)] * 4
    ob = mesh("pail", V, F, m, False, e, uv=luv)
    s = ob.modifiers.new("T", "SOLIDIFY")
    s.thickness, s.offset = th, -1
    bevel(ob, .0012, 2, 30)
    # four flaps, bent open by different amounts
    for k, (ang, L) in enumerate(((.55, .036), (1.25, .046), (.75, .036), (1.05, .046))):
        w = (b[0] if k % 2 == 0 else b[1]) - .001
        d = (b[1] if k % 2 == 0 else b[0])
        o = empty("flapj", (0, 0, h), (0, 0, k * math.pi / 2), e)
        o2 = empty("flapk", (0, -d, 0), (ang, 0, 0), o)
        n1 = 10
        f = lambda x, y, L=L: .0022 * np.sin(x * 40 + k) * (y / L + .5) + .10 * (y + L / 2) ** 2 * (-1 if k % 2 else 1) * 3
        x, y = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-L / 2, L / 2, 9))
        tp = 1 - .16 * (y / L + .5)
        VV = np.stack([x * w * tp, f(x, y) * 0 + (.0022 * np.sin(x * 2.2 + k) * (y / L + .5)), y + L / 2], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(8), np.arange(10), indexing="ij")
        q = (i * 11 + j).ravel()
        fl = mesh("flap", VV, np.stack([q, q + 1, q + 12, q + 11], -1), m, True, o2, uv=np.stack([x * .02 + .05, y * .02 + .05], -1).reshape(-1, 2))
        sm = fl.modifiers.new("T", "SOLIDIFY")
        sm.thickness, sm.offset = th, 0
    wr = metal("WIRE", (.55, .55, .54), .25)
    tube("pail_wire", [(-.055, 0, .070), (-.064, 0, .074), (-.070, -.035, .085), (-.055, -.078, .098), (0, -.095, .101), (.055, -.078, .098), (.070, -.035, .085), (.064, 0, .074), (.055, 0, .070)], .0009, wr, 8, e, 6)
    # noodles: long strands laid in loops
    nn = NT("NOODLE")
    r = nn.new("NewGeometry").outputs["Random Per Island"]
    nm = nn.surf(nn.bsdf(Base_Color=nn.mix(r, (.50, .285, .085), (.66, .43, .17)), Roughness=nn.mixf(nn.noise(90, 3), .15, .35), Subsurface_Weight=.35, Subsurface_Radius=(.004, .002, .0008), Subsurface_Scale=1))
    rs = np.random.RandomState(9)
    parts = []
    for k in range(120):
        c = rs.uniform(-1, 1, 2) * (.030, .022)
        R = rs.uniform(.010, .034)
        a0, turns = rs.uniform(0, 6.28), rs.uniform(1.0, 2.3)
        s_ = np.linspace(0, turns * 6.28, 34)
        z = .060 + rs.uniform(0, .024) + .006 * np.sin(s_ * 1.7 + k)
        el = rs.uniform(.6, 1)
        P = np.stack([c[0] + R * np.cos(s_ + a0) * (1 + .2 * np.sin(s_ * .7 + k)), c[1] + R * el * np.sin(s_ + a0), z], -1)
        lim = np.array(b) * .90
        P[:, 0], P[:, 1] = np.clip(P[:, 0], -lim[0], lim[0]), np.clip(P[:, 1], -lim[1], lim[1])
        P[:, 2] += .016 * np.exp(-(np.hypot(P[:, 0] + .01, P[:, 1]) / .026) ** 2)
        parts.append(sweep(smoothpath(P, 2), .00155, 7))
    for k in range(4):                                              # two or three hang over the edge
        x = -.02 + k * .013
        P = [(x, -.03, .080), (x + .004, -.044, .096), (x + .005, -.0525, .096), (x + .008, -.0555, .080), (x + .004, -.0535, .052 + k * .009)]
        parts.append(sweep(smoothpath(P, 6), .0016, 7))
    V, F = join(parts)
    mesh("noodle", V, F, nm, True, e)
    gr = NT("SCALLION")
    gm = gr.surf(gr.bsdf(Base_Color=(.10, .22, .035), Roughness=.3))
    V, F = join([sweep([(x, y, .090 + rs.uniform(0, .004)), (x + .002, y + .003, .092 + rs.uniform(0, .004))], .0022, 8) for x, y in rs.uniform(-1, 1, (11, 2)) * (.03, .022)])
    mesh("scallion", V, F, gm, True, e)
    wd = woodmat("CHOPSTICK", (.42, .27, .12), .55, 2)
    for a_, b_, sp in (((-.012, .006, .058), (.105, .072, .222), 1), ((.004, -.008, .058), (.128, .045, .214), 1)):
        a_, b_ = np.array(a_), np.array(b_)
        q = (Vector(b_ - a_)).to_track_quat("Z", "Y").to_matrix()
        L = float(np.linalg.norm(b_ - a_)) + .03
        o = plate("chopstick", rrect(.0062, .0056, .0012, 3), L, wd, e, .0006, loc=a_ - (b_ - a_) / L * .02)
        o.rotation_euler = q.to_euler()
    return e


def napkin(loc, seed=2, s=.16, rot=.3, amp=.020):
    n = NT("NAPKIN")
    st = n.rng(n.noise(28, 4, .6), .58, .68)
    c = n.mix(n.mul(st, .6), (.60, .585, .55), (.30, .15, .055))
    w = n.m1("SINE", n.mul(n.sep(n.uv())[0], 700))
    m = n.surf(n.adds(n.mixs(.3, n.sh("BsdfDiffuse", Color=c, Normal=n.bump(w, .0002)), n.sh("BsdfTranslucent", Color=c)), n.sh("Emission", Strength=0)))
    k = 120
    x, y = np.meshgrid(np.linspace(-1, 1, k), np.linspace(-1, 1, k))
    P = np.stack([x.ravel() * 1.6, y.ravel() * 1.6, np.zeros(k * k)], -1)
    rid = lambda q, sd: 1 - np.abs(vnoise(q, sd)) * 2
    h = .55 * rid(P * 1.0, seed) + .30 * rid(P * 2.3 + 3, seed + 1) + .14 * rid(P * 5 + 7, seed + 2)
    pull = 1 - .42 * np.exp(-(x ** 2 + y ** 2).ravel() * .8)
    wx, wy = vnoise(P * 1.4, seed + 5), vnoise(P * 1.4 + 9, seed + 6)
    X = (x.ravel() * pull * .72 + .16 * wx) * s / 2
    Y = (y.ravel() * pull * .72 + .16 * wy) * s / 2
    r2 = np.sqrt((x ** 2 + y ** 2).ravel())
    Z = np.maximum(0, (h - .02) * amp * (1.25 - .55 * r2)) + .0006
    i, j = np.meshgrid(np.arange(k - 1), np.arange(k - 1), indexing="ij")
    q = (i * k + j).ravel()
    return mesh("napkin", np.stack([X, Y, Z], -1), np.stack([q, q + 1, q + k + 1, q + k], -1), m, True, loc=loc, rot=(0, 0, rot), uv=np.stack([x, y], -1).reshape(-1, 2) * .5 + .5)


def mail():
    rs = np.random.RandomState(2)
    at = ((.500, .084, .25), (.489, .075, .31), (.478, .066, .40))        # from below: a stack that was put down once, only a little fanned
    W, H, T = .220, .100, .0005

    def lies(k):
        """height of envelope k: flat on the wood, and one paper higher wherever another one is under it. It sinks to the wood within two centimetres"""
        c, si = math.cos(at[k][2]), math.sin(at[k][2])

        def f(x_, y_):
            wx, wy = at[k][0] + c * x_ - si * y_, at[k][1] + si * x_ + c * y_
            z = .00028 + .00012 * (np.sin(x_ * 31 + k) + 1) * (.5 - np.abs(x_) / W)
            for m in range(k):
                cm, sm = math.cos(at[m][2]), math.sin(at[m][2])
                u, v = np.abs((wx - at[m][0]) * cm + (wy - at[m][1]) * sm) - W / 2, np.abs(-(wx - at[m][0]) * sm + (wy - at[m][1]) * cm) - H / 2
                d = np.clip(np.hypot(np.maximum(u, 0), np.maximum(v, 0)) - .003, 0, .022) / .022
                z = z + .00068 * (1 - d * d * (3 - 2 * d))
            return z
        return f
    for k, (x, y, r) in enumerate(at):
        n = NT(f"ENVELOPE{k}")
        im = n.img(f"envelope{(2, 0, 1)[k]}.png")
        m = n.surf(n.bsdf(Base_Color=n.mix(1, im, (.78, .77, .74), "MULTIPLY"), Roughness=.6, Normal=n.bump(n.noise(14, 4), .0008)))
        ob = sheet("envelope", W, H, m, 88, 40, lies(k), loc=(x, y, ZT), rot=(0, 0, r), thick=T)
    pb = plastic("PEN", (.028, .055, .13), .22, coat=.5)
    o = empty("PEN", (.485, .055, ZT + .0063), (0, math.pi / 2 - .002, -.62))
    lathe("pen_body", [(0, -.070), (.0006, -.070), (.0022, -.061), (.0040, -.052), (.0042, .038), (.0042, .058), (.0036, .064), (0, .065)], pb, 24, o)
    box("pen_clip", (-.0056, -.0012, .024), (-.0049, .0012, .062), metal("PEN_CLIP", (.6, .6, .6), .18), .0003, 2, o)


def charger():
    wh = plastic("CHARGER", (.56, .555, .53), .32, .7)
    cb = plastic("CABLE", (.50, .495, .47), .45, .8)
    box("brick", (-.345, .285, ZT + .0002), (-.268, .362, ZT + .0282), wh, .007, 4, rot=(0, 0, .22))
    Z = ZT + .0021
    P = [(-.196, -.062, .7508), (-.212, -.062, .7490), (-.232, -.055, Z), (-.252, -.02, Z), (-.235, .05, Z), (-.20, .11, Z), (-.215, .18, Z), (-.28, .20, Z), (-.33, .165, Z + .0042), (-.30, .10, Z), (-.235, .085, Z + .0040), (-.20, .15, Z + .0040), (-.205, .235, Z), (-.240, .275, Z + .002), (-.274, .305, Z + .010)]
    tube("cable", P, .0019, cb, 10, smooth=8)
    box("cable_plug", (-.197, -.0665, .7480), (-.179, -.0575, .7535), wh, .002, 3)
    P = [(-.342, .335, ZT + .012), (-.38, .385, Z + .001), (-.46, .405, Z + .001), (-.56, .395, Z + .001), (-.64, .385, Z + .001), (-.695, .380, Z + .001), (-.712, .383, Z - .006), (-.722, .392, .70), (-.76, .425, .55), (-.90, .437, .46), (-1.06, .435, .55), (-1.17, .425, .80), (-1.225, .405, .99), (-1.235, .384, 1.075), (-1.236, .388, 1.10)]
    tube("mains", P, .0030, cb, 10, smooth=8)
    dk = bpy.data.materials["PLUG_BLACK"]
    for k, (x, w, d) in enumerate(((-1.27, .10, .05), (-1.21, -.20, .16), (-1.268, -.10, .0))):
        q = [(x, .375, 1.12 - .03 * (k > 1)), (x + .002, .362, 1.09), (x + .02 + w * .2, .40, .98), (x + w * .6, .425, .93 + d), (x + w, .44, .915 + d)]
        tube("cable_b", q, .0032, dk, 10, smooth=8)


def tangerine():
    n = NT("TANGERINE")
    po = n.vor(620, None, "SMOOTH_F1")
    c = n.mix(n.noise(20, 4), (.58, .19, .018), (.66, .27, .03))
    m = n.surf(n.bsdf(Base_Color=c, Roughness=.34, Normal=n.bump(po, .0011), Subsurface_Weight=.2, Subsurface_Radius=(.004, .0015, .0004)))
    o = lathe("tangerine", smoothpath([(0, .004), (.008, .001), (.018, .003), (.027, .012), (.0315, .025), (.029, .038), (.020, .048), (.009, .0505), (.003, .049), (0, .0485)], 5), m, 96, loc=(.545, -.205, ZT), wob=.012)
    lathe("tang_star", [(0, .0512), (.0025, .0508), (.0035, .0495)], woodmat("STALK", (.10, .11, .04)), 8, loc=(.545, -.205, ZT))
    # peel of another one
    wh = NT("PEEL_IN")
    g = wh.rng(wh.sep(wh.new("NewGeometry").outputs["True Normal"])[2], -.05, .05)
    pm = wh.surf(wh.bsdf(Base_Color=wh.mix(g, (.60, .22, .025), (.62, .52, .34)), Roughness=.55, Normal=wh.bump(wh.vor(900, None, "SMOOTH_F1"), .0005)))
    # taken off in one piece: five lobes round the stalk, white side up, plus one torn bit
    for k, (x, y, r, R, lob, amp) in enumerate(((.462, -.240, .3, .043, 5, .50), (.522, -.275, 2.1, .013, 2, .25))):
        na, nr = 90, 16
        a = np.linspace(0, 2 * np.pi, na, endpoint=False)
        rs = np.random.RandomState(4 + k)
        ph = rs.uniform(0, 6.28, 3)
        rad = R * (1 - amp * np.abs(np.cos(a * lob / 2 + .15 * np.sin(a * 2 + ph[0]))) ** 5 + .10 * np.sin(a * 2 + ph[1]) + .04 * np.sin(a * 7 + ph[2]))
        q = np.linspace(.02, 1, nr)
        curl = .75 + .45 * np.sin(a * lob / 2 * 1 + ph[0]) * 0 + .35 * np.sin(a + ph[1])
        X = np.outer(q, rad * np.cos(a)) * (1 - .10 * q[:, None] ** 2 * curl)
        Y = np.outer(q, rad * np.sin(a)) * (1 - .10 * q[:, None] ** 2 * curl)
        Z = .0014 + .0215 * (R / .036) * q[:, None] ** 2.0 * curl + .0010 * np.sin(q[:, None] * 9 + a * 3)
        V = np.stack([X, Y, Z], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(nr - 1), np.arange(na), indexing="ij")
        i, j = i.ravel(), j.ravel()
        F = np.stack([i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j][::-1], -1)
        F = [tuple(f) for f in F] + [tuple(range(na))[::-1]]
        ob = mesh("peel", V, F, pm, True, loc=(x, y, ZT + .0009), rot=(0, 0, r))
        md = ob.modifiers.new("T", "SOLIDIFY")
        md.thickness, md.offset, md.use_rim = .0018, 0, True
        ob.data.materials.append(pm)


def doll(loc, rot):
    """5 cm, solid wood, painted as its owner"""
    n = NT("DOLL")
    c = n.img("doll.png")
    r = n.mixf(n.rng(n.noise(90, 5, .7), .35, .7), .12, .34)
    m = n.surf(n.bsdf(Base_Color=c, Roughness=r, Coat_Weight=.35, Coat_Roughness=.10, Normal=n.bump(n.noise(260, 3), .00010)))
    p = [(0, 0), (.0105, 0), (.0118, .0008), (.0128, .004), (.0145, .011), (.0148, .017), (.0135, .0235), (.0110, .0282), (.0100, .0305), (.0106, .0335), (.0118, .0375), (.0117, .0420), (.0098, .0462), (.0062, .0490), (.0025, .0500), (0, .0501)]
    P = smoothpath(np.array(p), 4)
    k = 72
    a = np.linspace(0, 2 * np.pi, k + 1)
    V = np.stack([np.outer(P[:, 0], np.sin(a)), -np.outer(P[:, 0], np.cos(a)), np.repeat(P[:, 1:2], k + 1, 1)], -1)
    uv = np.stack([np.broadcast_to((a / (2 * np.pi) + .5) % 1.0001, V.shape[:2]), V[..., 2] / .0501], -1)
    uu = np.tile(np.linspace(-.5, .5, k + 1) + .5, (len(P), 1))
    a2 = np.linspace(-np.pi, np.pi, k + 1)
    V = np.stack([np.outer(P[:, 0], np.sin(a2)), -np.outer(P[:, 0], np.cos(a2)), np.repeat(P[:, 1:2], k + 1, 1)], -1)
    uv = np.stack([uu, V[..., 2] / .0501], -1)
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(k), indexing="ij")
    q = (i * (k + 1) + j).ravel()
    return mesh("DOLL", V.reshape(-1, 3), np.stack([q, q + 1, q + k + 2, q + k + 1], -1), m, True, uv=uv.reshape(-1, 2), loc=loc, rot=(0, 0, rot))


def lamp():
    """table lamp on the back left corner: old glazed foot, brass neck, linen shade"""
    br = metal("LAMP_BRASS", (.46, .32, .13), .26, .7)
    x, y, z = LAMP
    n = NT("LAMP_FOOT")
    ox, oy, oz = n.sep(n.obj())
    cz = n.rng(n.vor(150, None, "DISTANCE_TO_EDGE"), .05, .012)
    c = n.mix(n.rng(n.add(oz, n.mul(n.noise(16, 4), .05)), .03, .15), (.13, .155, .105), (.33, .335, .235))
    c = n.mix(n.mul(cz, .55), c, (.07, .055, .035))
    fm = n.surf(n.bsdf(Base_Color=c, Roughness=n.mixf(n.rng(n.noise(14, 6, .7), .35, .7), .08, .22), Normal=n.bump(n.noise(30, 3), .0010)))
    lathe("lamp_foot", smoothpath([(0, .012), (.045, .012), (.052, .016), (.050, .024), (.047, .034), (.062, .060), (.070, .092), (.066, .124), (.048, .152), (.030, .172), (.023, .188), (.021, .200), (0, .202)], 5), fm, 72, loc=(x, y, ZT), wob=.004)
    lathe("lamp_base", [(0, 0), (.054, 0), (.0565, .003), (.0555, .009), (.050, .0125), (0, .0125)], br, 64, loc=(x, y, ZT + .0002))
    lathe("lamp_neck", [(.0235, .200), (.024, .204), (.014, .210), (.0095, .222), (.0085, .262), (.012, .268), (.0165, .274), (.0165, .318), (.019, .322), (.019, .330), (0, .332)], br, 40, loc=(x, y, ZT))
    tube("lamp_switch", [(x + .010, y - .012, ZT + .298), (x + .022, y - .027, ZT + .298)], [.0028, .0036], br, 10)
    wx = wy = wz = 0
    # linen shade: cone, seams, wire rings; its glow is worked out from the bulb inside (strength falls off with distance)
    n = NT("SHADE")
    px, py, pz = n.sep(n.obj())
    ang = n.m1("ARCTAN2", py, px)
    w = n.mul(n.add(n.m1("ABSOLUTE", n.m1("SINE", n.mul(ang, 620))), n.m1("ABSOLUTE", n.m1("SINE", n.mul(pz, 5200)))), .5)
    slub = n.noise(1, 4, .7, v=n.comb(n.mul(ang, 1.6), n.mul(pz, 520), 0))
    slub2 = n.noise(1, 4, .7, v=n.comb(n.mul(ang, 85), n.mul(pz, 12), 3))
    base = n.mix(n.rng(slub, .35, .7), (.60, .50, .34), (.46, .37, .24))
    hot = n.m1("DIVIDE", 1, n.add(1, n.mul(n.m1("POWER", n.m1("DIVIDE", n.add(pz, .012), .062), 2), 1.0)))
    lum = n.mul(hot, n.mixf(n.rng(slub, .35, .72), 1.15, .58))
    lum = n.mul(lum, n.mixf(n.rng(slub2, .4, .75), 1.06, .70))
    lum = n.mul(lum, n.mixf(w, .82, 1.06))
    seam = n.rng(n.m1("ABSOLUTE", n.add(ang, 1.1)), .010, .022, .45, 1)
    lum = n.mul(lum, seam)
    rimd = n.rng(n.m1("ABSOLUTE", pz), .078, .083, 1, .35)
    lum = n.mul(lum, rimd)
    col = n.mix(hot, (1.0, .47, .19), (1.0, .69, .40))
    e = n.sh("Emission", Color=col, Strength=n.mul(lum, 3.9))
    lp = n.new("LightPath")
    body = n.adds(n.sh("BsdfDiffuse", Color=base, Normal=n.bump(w, .0004)), e)
    sm = n.surf(n.mixs(lp.outputs["Is Shadow Ray"], body, n.sh("BsdfTransparent", Color=(.33, .285, .22))))      # a third of the bulb's light goes through the linen
    sm.cycles.emission_sampling = "NONE"
    lathe("lamp_shade", [(.128, -.088), (.082, .088), (.0812, .088), (.1272, -.088)], sm, 128, loc=(x, y, z), rot=(.05, -.035, 0), close=True, wob=.004)
    bind = cloth("SHADE_BIND", (.55, .44, .28), thread=.0009)             # cloth tape sewn round both edges
    tilt = empty("SHADE_TILT", (x, y, z), (.05, -.035, 0))
    for r, zz in ((.1280, -.0850), (.0822, .0852)):
        a = np.linspace(0, 2 * np.pi, 73)
        tube("shade_edge", np.stack([r * np.cos(a) * (1 + .004 * (np.sin(a * 2 + 1) + .6 * np.sin(a * 3 + 2.2))), r * np.sin(a) * (1 + .004 * (np.sin(a * 2 + 1) + .6 * np.sin(a * 3 + 2.2))), np.full(73, zz)], -1), .0017, bind, 8, tilt, flat=(.6, 2.2))
    wire = br
    for r, zz in ((.0808, .080),):
        for k in range(3):
            b = k * 2.094 + .4
            tube("shade_wire", [(x, y, z + zz - .012), (x + r * math.cos(b), y + r * math.sin(b), z + zz)], .0012, wire, 6)
    tube("shade_post", [(x, y, z - .02), (x, y, z + .072)], .002, wire, 8)
    bulb = emit("BULB", (1.0, .70, .42), 30)
    lathe("bulb", [(0, -.040), (.012, -.038), (.0135, -.030), (.022, -.012), (.0265, .006), (.022, .022), (.011, .031), (0, .033)], bulb, 32, loc=(x, y, z - .012))
    dk = bpy.data.materials["PLUG_BLACK"]
    tube("lamp_flex", [(x - .045, y + .030, ZT + .008), (x - .075, y + .055, ZT + .0028), (x - .10, y + .11, ZT + .0028), (x - .15, .430, ZT + .0028), (x - .19, .441, ZT - .02), (x - .24, .436, .62), (-.95, .440, .60), (-1.12, .430, .80), (-1.20, .41, 1.00), (-1.206, .390, 1.10)], .0026, dk, 8, smooth=8)
    L = bpy.data.lights.new("LAMP_LIGHT", "POINT")
    L.energy, L.color, L.shadow_soft_size = 30, (1.0, .64, .335), .034
    o = bpy.data.objects.new("LAMP_LIGHT", L)
    link(o)
    o.location = (x, y, z - .012)
    bpy.data.objects["bulb"].visible_shadow = False


def build():
    top()
    mug((-.27, -.12, ZT))
    noodles((-.385, .115, ZT))
    napkin((-.47, .015, ZT))
    mail()
    charger()
    tangerine()
    doll((.285, -.105, ZT + .0002), .52)
    lamp()
