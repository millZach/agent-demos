"""Grey heron in a flooded office of the 1960s. Gray day through blinds on the left. Body from heron_build.py"""
import numpy as np

from common import film
from wall import mats, parts, screen
from wall.bl import CACHE, Bag, N, bpy, coll, hair, lamp, material, mesh, quad, rbox, rot, rz, sheet, spline, unit, vnoise

X, Z = 2.121, 1.193
D = 4.3
WATER = -.715
DESK = -.445


def feather_mat():
    m, n = material("FEATHER")
    c = n.attr("col", "Color")
    x, y, _ = n.sep(n.attr("fuv", "Vector"))
    ax = n.math("ABSOLUTE", x)
    barb = n.math("SINE", n.math("ADD", n.math("MULTIPLY", y, 240), n.math("MULTIPLY", ax, -46)))
    shaft = n.ramp(ax, .10, .03)
    edge = n.ramp(ax, .62, 1.0)
    c = n.mix(c, n.mix(c, (1, 1, 1), .22), n.math("MULTIPLY", edge, .8))
    c = n.mix(c, n.mix(c, (0, 0, 0), .55), n.math("MULTIPLY", shaft, .7))
    c = n.mix(c, n.mix(c, (0, 0, 0), .45), n.ramp(barb, -.2, .9, 0, .38))
    p = n.principled(Base_Color=c, Roughness=.62, Sheen_Weight=.25, Specular_IOR_Level=.35, Normal=n.bump(barb, .0004, .5))
    t = n.node("ShaderNodeBsdfTranslucent", {0: c})
    n.out(n.node("ShaderNodeMixShader", {0: .12, 1: p.outputs[0], 2: t.outputs[0]}))
    return m


def strand_mat():
    m, n = material("PLUME")
    c = n.attr("col", "Vector")
    p = n.principled(Base_Color=c, Roughness=.6, Specular_IOR_Level=.3)
    t = n.node("ShaderNodeBsdfTranslucent", {0: c})
    n.out(n.node("ShaderNodeMixShader", {0: .3, 1: p.outputs[0], 2: t.outputs[0]}))
    return m


def bird(c, q):
    d = np.load(f"{CACHE}/heron.npz")
    m, n = material("HERON_SKIN")
    n.out(n.principled(Base_Color=n.attr("col", "Color"), Roughness=.7))
    one = lambda a: np.c_[a, np.ones(len(a))]
    mesh("HERON", d["V"], d["F"], m, {"col": one(d["C"])}, True, c)
    mesh("HERON_FEATHERS", d["fV"], d["fF"], feather_mat(), {"col": one(d["fC"]), "fuv": np.c_[d["fU"], np.zeros(len(d["fU"]))]}, True, c)
    s = strand_mat()
    k = 1 if q == "still" else 2
    P, R, C = d["hP"][::k], d["hR"][::k] * (1 if k == 1 else 1.35), d["hC"][::k]
    tip = np.array([1, 1, .9, .65, .2])
    hair("HERON_NECK", P, R[:, None] * tip, s, {"col": C}, c)
    P, R, C = d["pP"], d["pR"], d["pC"]
    hair("HERON_PLUMES", P, R[:, None] * np.linspace(1, .25, P.shape[1]), s, {"col": C}, c)
    m, n = material("BILL")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    b = n.noise(co, 90, 5, .65)
    n.out(n.principled(Base_Color=n.mix(n.attr("col", "Color"), (.05, .035, .02), n.ramp(b, .5, .8, 0, .5)), Roughness=n.ramp(b, .2, .8, .28, .46), Subsurface_Weight=.15, Subsurface_Radius=(.01, .004, .002),
                      Normal=n.bump(b, .0008, .4)))
    mesh("BILL", d["bV"], d["bF"], m, {"col": one(d["bC"])}, True, c)
    m, n = material("LEG")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    v = n.voro(n.vec("MULTIPLY", co, (170, 170, 95)), 1.0, "DISTANCE_TO_EDGE")
    b = n.noise(co, 30, 4, .6)
    n.out(n.principled(Base_Color=n.mix(n.mix((.115, .095, .045), (.06, .052, .032), b), (.02, .017, .012), n.ramp(v, .10, .02, 0, .7)), Roughness=.42, Normal=n.bump(n.ramp(v, 0, .14), .0009, .8)))
    mesh("LEGS", d["lV"], d["lF"], m, None, True, c)
    ft, f0 = Bag(19), np.asarray(d["foot"], float)                  # the rest of the leg down to the drowned floor, four long toes
    f1 = np.array([f0[0] - .018, f0[1], -Z + .022])
    ft.tube(np.linspace(f0 + (0, 0, .012), f1, 8), np.linspace(.0105, .0125, 8), 12)
    for a_, l_ in ((180, .17), (142, .15), (218, .15), (8, .10)):
        u_ = np.linspace(0, 1, 9)[:, None]
        e_ = np.array([np.cos(np.radians(a_)), np.sin(np.radians(a_)), 0])
        ft.tube(f1 + e_ * l_ * u_ + np.array([0, 0, -.014]) * u_ ** .5, np.linspace(.0085, .003, 9) * (1 + .18 * np.sin(np.arange(9) * 2.2)), 8)
    ft.done("FOOT", m, c)
    # eyes: ball with iris and pupil, looking sideways and a little forwards
    m, n = material("HERON_EYE")
    p = n.attr("p", "Vector")
    r = n.math("SQRT", n.math("ADD", n.math("POWER", n.sep(p)[0], 2), n.math("POWER", n.sep(p)[1], 2)))
    col = n.curve(r, [(0, (.002, .002, .002)), (.40, (.002, .002, .002)), (.44, (.62, .36, .02)), (.74, (.75, .50, .05)), (.80, (.02, .015, .01)), (1, (.05, .045, .02))])
    n.out(n.principled(Base_Color=col, Roughness=.08, Coat_Weight=1.0, Coat_Roughness=.02))
    from wall.bl import lathe
    a = np.linspace(-np.pi / 2, np.pi / 2, 20)
    V, F = lathe(np.c_[np.cos(a), np.sin(a)], 28)
    f = d["eye_f"]
    for e, sd in zip(d["eye"], (-1, 1)):
        z = unit(np.array([0, sd, 0]) + f * .22 + np.array([0, 0, -.05]))
        x = unit(np.cross((0, 0, 1), z))
        R = np.stack([x, np.cross(z, x), z], 1)
        mesh("EYE", V * float(d["eye_r"]) @ R.T + e, F, m, {"p": V}, True, c)
    return d["foot"]


def water_mat():
    m, n = material("FLOOD")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = n.sep(co)
    a = n.noise(co, 5.5, 3, .5, .3)
    b = n.noise(n.vec("MULTIPLY", co, (1, 1.6, 1)), 17, 2, .5, .2)
    h = n.math("ADD", n.math("MULTIPLY", a, 1), n.math("MULTIPLY", b, .25))
    for i, (cx, cy, amp, f, fall) in enumerate(((.03, 1.06, .55, 78, 2.6), (-.95, 1.55, .20, 90, 3.0))):      # rings round the leg and the desk
        r = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("SUBTRACT", x, cx), 2), n.math("POWER", n.math("SUBTRACT", y, cy), 2)))
        w = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", r, f)), n.math("EXPONENT", n.math("MULTIPLY", r, -fall)))
        h = n.math("ADD", h, n.math("MULTIPLY", w, amp * .32))
    film_ = n.ramp(n.noise(co, 2.6, 7, .68, .8), .54, .66)
    spec = n.voro(co, 46)
    spec2 = n.math("MULTIPLY", n.ramp(spec, .16, .10), n.ramp(n.noise(co, 3.1, 4, .7), .50, .66))
    col = n.mix((.0105, .0110, .0060), (.034, .034, .020), n.math("MULTIPLY", film_, .8))
    col = n.mix(col, (.12, .13, .035), spec2)
    rough = n.math("ADD", n.math("ADD", .015, n.math("MULTIPLY", film_, .05)), n.math("MULTIPLY", spec2, .4))
    p = n.principled(Base_Color=col, Roughness=rough, IOR=1.33, Specular_IOR_Level=.5, Normal=n.bump(h, .0075, .55))
    tr = n.node("ShaderNodeBsdfTransparent", {0: (.62, .60, .40)})
    n.out(n.node("ShaderNodeMixShader", {0: .72, 1: tr.outputs[0], 2: p.outputs[0]}))
    return m


def murk(c):
    """the flood seen through its cut front: thin curtains of cloudy water one behind the other, lighter near the surface and near the windows"""
    m, n = material("MURK")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = n.sep(co)
    b = n.noise(n.vec("MULTIPLY", co, (1, 1, 1.6)), 3.2, 5, .6)
    d = n.ramp(z, -Z, WATER, 0, 1, "LINEAR")
    k = n.math("MULTIPLY", n.math("ADD", .10, n.math("MULTIPLY", n.math("POWER", d, 2.2), .90)), n.ramp(x, 2.2, -2.3, .45, 1.25, "LINEAR"))
    k = n.math("MULTIPLY", k, n.ramp(b, .2, .8, .55, 1.35))
    e = n.node("ShaderNodeEmission", {0: (.235, .240, .135), 1: k})
    t = n.node("ShaderNodeBsdfTransparent", {0: (.96, .97, .93)})
    n.out(n.node("ShaderNodeMixShader", {0: n.ramp(b, .2, .8, .055, .135), 1: t.outputs[0], 2: e.outputs[0]}))
    m.cycles.emission_sampling = "NONE"
    for y in (.012, .22, .5, .8, 1.15, 1.6, 2.1, 2.7, 3.4, 4.2):
        o = mesh("MURK", *quad((-X, y, -Z), (X, y, -Z), (X, y, WATER - .001), (-X, y, WATER - .001)), m, None, False, c)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    b = Bag(7)                                                     # the rim of the water at the glass
    b.tube(np.array([(x, .007, WATER + .0025 + .0012 * np.sin(x * 9)) for x in np.linspace(-X, X, 60)]), .0042, 8)
    b.done("MENISCUS", mats.paint("MENISCUS", (.10, .105, .07), .08, .8, 0, 0, 0), c)


def reeds(c, places, seed=0):
    r = np.random.default_rng(seed)
    b, h, pan = Bag(seed), Bag(seed + 1), Bag(seed + 2)
    for (x, y, n, spread, hi) in places:
        for _ in range(n):
            px, py = x + r.normal(0, spread), y + r.normal(0, spread * .8)
            L = hi * r.uniform(.55, 1.05)
            lean = r.normal(0, .16, 2)
            u = np.linspace(0, 1, 12)[:, None]
            P = np.array([px, py, -Z]) + np.array([lean[0], lean[1], 1]) * L * u + np.array([lean[0], lean[1], 0]) * .7 * L * u ** 3
            P[:, 0], P[:, 1] = np.clip(P[:, 0], -X + .03, X - .03), np.maximum(P[:, 1], .10)
            b.tube(P, np.linspace(.0055, .0022, 12), 6)
            for k in range(int(r.integers(4, 8))):                 # blades
                i = int(r.integers(2, 10))
                a = r.uniform(0, 6.28)
                Lb = r.uniform(.22, .50)
                v = np.linspace(0, 1, 10)[:, None]
                e = np.array([np.cos(a), np.sin(a), 0])
                up = r.uniform(.5, 1.0)
                Q = P[i] + e * Lb * .75 * v + np.array([0, 0, 1]) * Lb * (up * v - r.uniform(.5, 1.1) * v ** 2.2)
                sd = np.array([-np.sin(a), np.cos(a), 0]) + np.array([0, 0, r.uniform(-.5, .5)])
                w = .0085 * np.sqrt(np.minimum(v / .12, 1)) * (1 - v) ** .7 + .0005
                V = np.stack([Q - sd * w, Q + np.array([0, 0, -.002]), Q + sd * w], 1).reshape(-1, 3)
                V[:, 0], V[:, 1] = np.clip(V[:, 0], -X + .01, X - .01), np.maximum(V[:, 1], .03)
                V[:, 2] = np.maximum(V[:, 2], -Z)
                I, K = np.meshgrid(np.arange(9), np.arange(2), indexing="ij")
                h.add((V, np.stack([I * 3 + K, I * 3 + K + 1, (I + 1) * 3 + K + 1, (I + 1) * 3 + K], -1).reshape(-1, 4)), g=V)
            if r.random() < .5:                                     # flower head: a loose brown panicle that leans over
                n_ = 26
                top = P[-1]
                side = unit(np.array([lean[0], lean[1], 0]) + r.normal(0, .15, 3) * [1, 1, 0])
                axis = top + np.outer(np.linspace(0, .20, n_), [0, 0, .9]) + np.outer(np.linspace(0, .20, n_) ** 1.7 * 2.6, side) - np.outer(np.linspace(0, .20, n_) ** 2.4 * 3.5, [0, 0, 1])
                for i in range(n_):
                    for _k in range(5):
                        d_ = unit(side * .8 + np.array([0, 0, -.15 + .5 * (1 - i / n_)]) + r.normal(0, .55, 3))
                        l_ = .062 * np.sin(np.pi * (i + 2) / (n_ + 3)) * r.uniform(.5, 1.2)
                        Q = axis[i] + d_ * l_ * np.linspace(0, 1, 4)[:, None] + np.array([0, 0, -.35]) * l_ * np.linspace(0, 1, 4)[:, None] ** 2
                        Q[:, 0], Q[:, 1] = np.clip(Q[:, 0], -X + .02, X - .02), np.maximum(Q[:, 1], .06)
                        pan.tube(Q, np.array([.0011, .0024, .0022, .0006]), 4, .78 + .2 * r.random())
    m, n = material("REED")
    tone = n.attr("tone")
    co = n.attr("g", "Vector")
    col = n.curve(tone, [(0, (.070, .085, .022)), (.45, (.12, .125, .035)), (.75, (.26, .20, .085)), (1, (.36, .28, .15))])
    col = n.mix(col, (.10, .07, .03), n.ramp(n.noise(co, 22, 5, .7), .5, .8, 0, .6))
    p, t = n.principled(Base_Color=col, Roughness=.5), n.node("ShaderNodeBsdfTranslucent", {0: col})
    n.out(n.node("ShaderNodeMixShader", {0: .3, 1: p.outputs[0], 2: t.outputs[0]}))
    b.done("REED_STEMS", m, c)
    h.done("REED_LEAVES", m, c)
    pan.done("REED_HEADS", mats.paint("PANICLE", (.135, .080, .045), .8, .2, 0, .35, .0004, trans=.35), c)


def cabinet(b, dark, brass, x, y, w, h, deep, drawers, top, seed, lean=0.0, open_=None):
    """filing cabinet, front towards -y, its top at height top"""
    r = np.random.default_rng(seed)
    R = rot((0, 1, 0), lean)
    o = np.array([x, y + deep / 2, top - h / 2])
    P = lambda p: np.asarray(p, float) @ R.T + o
    b.box(P((0, 0, 0)), (w, deep, h), .006, R, r.random())
    dh = (h - .05) / drawers
    for k in range(drawers):
        z = h / 2 - .025 - dh * (k + .5)
        out = .20 if open_ == k else r.uniform(0, .006)
        b.box(P((0, -deep / 2 - .008 - out / 2, z)), (w - .045, .022 + out, dh - .016), .005, R, r.random())
        f = -deep / 2 - .021 - out
        brass.tube([P((-.055, f, z - .02)), P((-.052, f - .022, z - .022)), P((.052, f - .022, z - .022)), P((.055, f, z - .02))], .005, 8)
        brass.box(P((0, f - .001, z + .045)), (.085, .004, .040), .001, R)
        dark.box(P((0, f - .0035, z + .045)), (.070, .003, .026), .001, R, .9)


def build(t, q="draft", seed=0):
    c = coll(f"heron_{seed}")
    r = np.random.default_rng(100 + seed)
    # ---- shell
    wall = mats.plaster("OFFICE_WALL", (.235, .245, .200), (.085, .070, .035), .75, .8, WATER, .0012)
    ceil = mats.plaster("OFFICE_CEIL", (.34, .33, .29), (.16, .10, .045), .9, .9, None, .002)
    floor = mats.plaster("OFFICE_FLOOR", (.05, .05, .03), (.02, .02, .01), .5, .8)
    wins = [(.40, 1.66), (2.04, 3.20)]                              # y from, to
    z0, z1 = -.20, .93
    b = Bag(1)                                                     # left wall with two windows, .10 thick
    ys = [.05] + [v for w in wins for v in w] + [D]
    for i in range(0, len(ys), 2):
        b.box((-X - .009, (ys[i] + ys[i + 1]) / 2, 0), (.018, ys[i + 1] - ys[i], 2 * Z), .003)
    for a, e in wins:
        b.box((-X - .009, (a + e) / 2, (-Z + z0) / 2), (.018, e - a, z0 + Z), .003)
        b.box((-X - .009, (a + e) / 2, (Z + z1) / 2), (.018, e - a, Z - z1), .003)
    b.done("WALL_L", wall, c)
    parts.shell(c, D, wall, floor, None, wall, left=False, seed=3)
    # ceiling of tiles, one missing, one hanging
    b, grid_ = Bag(2), Bag(3)
    tw = 2 * X / 7
    for i in range(7):
        for j in range(7):
            x, y = -X + tw * (i + .5), .055 + tw * (j + .5)
            if (i, j) in ((4, 3), (2, 5)):
                continue
            R = rot((1, 0, 0), 24) @ rot((0, 1, 0), 9) if (i, j) == (4, 4) else rot((1, .3, 0), r.normal(0, .5))
            b.box((x, y, Z - .032 - (.06 if (i, j) == (4, 4) else r.uniform(0, .006))), (tw - .022, tw - .022, .016), .003, R)
    b.done("TILES", ceil, c)
    for i in range(8):
        grid_.box((np.clip(-X + tw * i, -X + .012, X - .012), D / 2, Z - .040), (.024, D, .012), .002)
        grid_.box((0, min(.013 + tw * i, D - .02), Z - .0405), (2 * X, .024, .011), .002)
    grid_.done("TGRID", mats.enamel("TGRID", (.36, .35, .32), .5, .6), c)
    mesh("ABOVE", *quad((-X, 0, Z + .0), (X, 0, Z), (X, D, Z), (-X, D, Z)), mats.paint("ABOVE", (.015, .014, .012), .9), None, False, c)
    # skirting board and picture rail on the back wall, pipes
    trim = Bag(4)
    trim.box((0, D - .012, .985), (2 * X, .024, .045), .006, grain=0)
    trim.done("RAIL", mats.wood("OFFICE_WOOD", (.05, .024, .012), (.15, .075, .035), .4), c)
    # ---- windows: frames, blinds, grey day
    fr = Bag(5)
    slat = Bag(6)
    for k, (a, e) in enumerate(wins):
        m = (a + e) / 2
        for yy, w in ((a + .02, .04), (e - .02, .04), (m, .03)):
            fr.box((-X + .006, yy, (z0 + z1) / 2), (.034, w, z1 - z0), .004)
        for zz in (z0 + .02, z1 - .02, .42):
            fr.box((-X + .006, m, zz), (.030, e - a, .035), .004)
        fr.box((-X + .035, m, z0 - .012), (.13, e - a + .06, .022), .005)
        n = 31
        for i in range(n):                                         # slats, some bent, some hanging
            z = z1 - .05 - i * (z1 - z0 - .09) / (n - 1)
            tilt = 34 + r.normal(0, 3) + (26 if (k, i) in ((0, 17), (0, 18), (1, 9)) else 0)
            sag = r.uniform(0, .004)
            kink = (r.random() < .16) * r.uniform(-.03, .03)
            yk = r.uniform(.2, .8)
            V, F = sheet((-.0165, a + .02, 0), (.033, 0, 0), (0, e - a - .04, 0), 5, 26,
                         lambda s, u: np.stack([0 * s, 0 * s, .0035 * (1 - (2 * s - 1) ** 2) - sag * 4 * u * (1 - u) + kink * np.maximum(0, 1 - np.abs(u - yk) / .10)], -1))
            R = rot((0, 1, 0), tilt)
            V = V @ R.T
            slat.add((V, F), (-X + .045, 0, z))
        for yy in (a + .16, e - .16):
            slat.tube([(-X + .045, yy, z1 - .02), (-X + .045, yy, z0 + .03)], .0012, 5)
        slat.box((-X + .045, m, z1 - .022), (.045, e - a - .02, .034), .004)
    fr.done("WINDOW_FRAMES", mats.enamel("WINFRAME", (.36, .355, .31), .45, .7), c)
    slat.done("BLINDS", mats.paint("BLIND", (.42, .40, .34), .42, .5, .35, .10, .0002, trans=.12), c)
    m, n = material("OVERCAST")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    z = n.sep(co)[2]
    sky = n.mix((.42, .50, .56), (.86, .93, 1.0), n.ramp(z, -.1, .8))
    sky = n.mix(sky, (.13, .16, .14), n.ramp(n.math("ADD", z, n.math("MULTIPLY", n.noise(co, 3, 6, .7), -.5)), -.16, -.26))
    n.out(n.node("ShaderNodeEmission", {0: sky, 1: 2.4}))
    m.cycles.emission_sampling = "NONE"
    for a, e in wins:
        mesh("SKY", *quad((-X - .016, a, z0), (-X - .016, e, z0), (-X - .016, e, z1), (-X - .016, a, z1)), m, None, False, c)
    day = (.80, .90, 1.0)
    k = {0: 1, 1: .8, 2: 1.15, 3: .6}[seed % 4]
    for i, (a, e) in enumerate(wins):                               # the light of the sky enters behind the slats
        lamp(c, f"DAY{i}", (-X + .085, (a + e) / 2, (z0 + z1) / 2), (330, 210)[i] * k, day, (e - a - .05, z1 - z0 - .05), "AREA", (0.6, (a + e) / 2 + (.0, -.5)[i], -.35), 165)
    # ---- water with things in it
    w = mesh("WATER", *sheet((-X, .0, WATER), (2 * X, 0, 0), (0, D, 0), 2, 2), water_mat(), None, False, c)
    murk(c)
    # ---- desk of steel with linoleum, its legs in the water
    st = mats.enamel("DESK_STEEL", (.105, .125, .110), .40, .55, .2, wet=WATER + .02)
    b = Bag(8)
    dx, dy = -1.05, 1.36
    b.box((dx, dy, DESK - .0225), (1.42, .86, .035), .010)
    b.box((dx - .52, dy, DESK - .40), (.36, .78, .68), .008)
    b.box((dx + .62, dy, DESK - .40), (.05, .76, .68), .008)
    b.box((dx + .05, dy + .36, DESK - .25), (1.1, .02, .40), .004)
    for i in range(3):
        b.box((dx - .52, dy - .395, DESK - .14 - .2 * i), (.33, .018, .18), .004)
    b.done("DESK", st, c)
    lino = Bag(9)
    lino.box((dx, dy, DESK - .003), (1.385, .825, .007), .002)
    lino.done("LINO", mats.paint("LINO", (.045, .060, .045), .42, .4, .35, 0, .0003), c)
    # laptop of woven reed on two old telephone books
    bk = Bag(10)
    for i, (w_, d_, h_, a, dx_) in enumerate(((.47, .40, .026, 55, 0), (.45, .385, .021, 61, .01))):
        zz = DESK + .013 + (.026 if i else 0) * .92
        bk.box((-.985 + dx_, 1.235, zz + (0 if i == 0 else .0)), (w_, d_, h_), .004, rz(a))
    bk.done("PHONEBOOKS", mats.paint("PHONEBOOK", (.33, .26, .12), .8, .2, .3, .2), c)
    top = DESK + .0475
    L = parts.Laptop(c, (-.985, 1.235, top), 57, .56, 15, 11 + seed, t, .024)
    laptop_reed(c, L, seed)
    # ---- the bird
    foot = bird(c, q)
    # ---- filing cabinets half under water, clock, notice board, chair, papers
    b, dk, br = Bag(12), Bag(13), Bag(14)
    cabinet(b, dk, br, .34, D - .64, .46, 1.33, .60, 4, .30, 1)
    cabinet(b, dk, br, .84, D - .62, .46, 1.33, .60, 4, .27, 2, 1.6)
    cabinet(b, dk, br, 1.36, D - .66, .46, 1.33, .60, 4, .315, 3, -.8, 1)
    cabinet(b, dk, br, 1.86, D - .60, .46, 1.02, .58, 3, -.02, 4)
    b.done("CABINETS", mats.enamel("CABINET", (.120, .150, .125), .42, .55, .3, wet=WATER + .06), c)
    br.done("HANDLES", mats.metal("HANDLE", (.42, .40, .36), .35, (.10, .07, .04), .6), c)
    dk.done("LABELS", mats.paint("LABEL", (.55, .50, .38), .7), c)
    bx = Bag(15)
    parts.shelf_of_books(bx, .62, 1.06, D - .52, .272, (.20, .28), .22, 3, .3, .5)
    parts.shelf_of_books(bx, 1.62, 2.02, D - .48, -.018, (.22, .30), .22, 4, .4, .4)
    bx.done("FOLDERS", mats.paint("FOLDER", (.27, .20, .11), .7, .3, .3, .5), c)
    clock(c, (-.52, D - .03, .62), .175, t, seed)
    pin = Bag(16)
    pin.box((-1.20, D - .014, .28), (.86, .02, .58), .004)
    pin.done("PINBOARD", mats.paint("CORK", (.16, .095, .045), .9, .1, 0, 0, .002), c)
    pp, r2 = Bag(17), np.random.default_rng(9)
    for i in range(13):
        s = r2.uniform(.09, .2)
        V, F = sheet((-s / 2, 0, -s * .65), (s, 0, 0), (0, 0, s * 1.3), 6, 6, lambda a_, b_: np.stack([0 * a_, -.018 * (1 - b_) ** 2 * r2.uniform(.2, 1.3) - .012 * a_ ** 2 * r2.uniform(0, 1), 0 * a_], -1))
        pp.add((V, F), (r2.uniform(-1.52, -.88), D - .027 - .001 * i, r2.uniform(.10, .46)), rot((0, 1, 0), r2.normal(0, 5)))
    for i in range(9):                                             # sheets that swim
        s = .2
        V, F = sheet((-s / 2, -s * .7, 0), (s, 0, 0), (0, s * 1.4, 0), 8, 8, lambda a_, b_: np.stack([0 * a_, 0 * a_, .0026 * np.sin(a_ * 4 + i) * np.sin(b_ * 5 + 2 * i) + .012 * np.clip(a_ - .78, 0, 1) * (i % 3 == 0) + .0022], -1))
        pp.add((V, F), ((.75, 1.45, .55, 1.75, -.1, 1.2, .2, 1.6, .95)[i], (.55, .85, 2.0, 1.7, 2.5, 2.8, .35, 2.4, 1.35)[i], WATER + .001), rz(r2.uniform(0, 180)))
    pp.done("SHEETS", mats.paint("SHEET", (.52, .48, .37), .8, .2, 0, .25, .001, trans=.2), c)
    chair(c, (1.42, 1.75), 205, WATER - .30)
    reeds(c, [(-1.55, 3.3, 24, .16, 1.55), (1.86, 2.85, 16, .13, 1.75), (1.93, .62, 13, .09, 1.25), (-1.98, .30, 8, .05, .95), (-.55, 3.75, 12, .12, 1.2)], 5 + seed)
    ceiling_lamp(c)
    desk_things(c, dx, dy, seed)
    return c


def laptop_reed(c, L, seed):
    """two frames of bound reed, keys are flat river pebbles"""
    reed = mats.wood("REEDMAT", (.13, .085, .03), (.36, .26, .12), .5, .6, .05, wear=.1)
    b = Bag(20)
    r = np.random.default_rng(3)
    W, Dp = L.W, L.D
    n = 30
    for i in range(n):                                              # base: stalks side by side
        y = -Dp / 2 + Dp * (i + .5) / n
        rr = Dp / n * .52
        P = [L.P((x, y + r.normal(0, .0006), L.base - rr - .001 + r.normal(0, .0006))) for x in np.linspace(-W / 2, W / 2, 5) * r.uniform(.985, 1.0)]
        b.tube(np.array(P), rr, 8)
        P = [L.P((x, y, rr)) for x in (-W / 2 * .99, W / 2 * .99)]
        b.tube(np.array(P), rr, 6)
    for x in (-W / 2 * .93, -W * .16, W * .16, W / 2 * .93):       # bindings
        for k in range(3):
            xx = x + .0045 * (k - 1)
            b.tube(np.array([L.P((xx, y, L.base + .0025)) for y in np.linspace(-Dp / 2 - .003, Dp / 2, 24)]), .0022, 5)
    b.done("LAPTOP_BASE", reed, c)
    lid = Bag(21)
    H = L.h + 2 * L.border
    for y, k in ((L.border * .5, 0), (H - L.border * .5, 1)):       # frame of thicker canes, crossing at the corners
        for o in (-.0085, .0085):
            lid.tube(np.array([L.L((x, y + o, .008 + r.normal(0, .001))) for x in np.linspace(-W / 2 - .012, W / 2 + .012, 6)]), .0088, 9)
    for x in (-W / 2 + L.border * .5, W / 2 - L.border * .5):
        for o in (-.0085, .0085):
            lid.tube(np.array([L.L((x + o, y, .013)) for y in np.linspace(-.008, H + .012, 6)]), .0088, 9, up=(1, 0, 0))
    for i in range(26):                                             # woven back
        y = H * (i + .5) / 26
        lid.tube(np.array([L.L((x, y, -.006 + .003 * np.sin(i * np.pi + x * 60))) for x in np.linspace(-W / 2, W / 2, 30)]), H / 26 * .52, 6)
    for sx in (-1, 1):                                              # corner lashings
        for y in (L.border * .5, H - L.border * .5):
            for k in range(5):
                a = np.linspace(0, 6.283, 14)
                q = [L.L((sx * (W / 2 - L.border * .5) + (k - 2) * .0052 + .020 * np.cos(u) * .15, y + .021 * np.sin(u), .010 + .021 * np.cos(u))) for u in a]
                lid.tube(np.array(q), .0024, 5)
    L.on_lid(lid.done("LAPTOP_LID", reed, c))
    L.screen(.0165, None, 2.3)
    m, n = material("PEBBLE")
    tone, co = n.attr("tone"), n.attr("g", "Vector")
    col = n.curve(tone, [(0, (.055, .052, .046)), (.4, (.12, .115, .10)), (.7, (.20, .16, .11)), (1, (.30, .29, .26))])
    n.out(n.principled(Base_Color=n.mix(col, (.02, .02, .018), n.ramp(n.noise(co, 60, 5, .7), .5, .8, 0, .5)), Roughness=.38))
    k = Bag(22)
    from wall.bl import lathe
    a = np.linspace(-np.pi / 2, np.pi / 2, 9)
    ball = lathe(np.c_[np.cos(a), np.sin(a)], 14)
    for (x, y, w, d) in L.keys(4, 10):
        s = np.array([w * .52, d * .52, .0065]) * r.uniform(.86, 1.06, 3)
        V = ball[0] * s
        V = V @ rz(r.normal(0, 9)).T
        k.add((V @ L.R.T, ball[1]), L.P((x, y, L.base + .0035)))
    k.done("KEYS", m, c)
    L.shut()


def clock(c, at, r, t, seed):
    from wall.bl import lathe
    R = rot((1, 0, 0), 90)                                          # axis towards -y
    b = Bag(30)
    b.lathe([(0, 0), (r * 1.06, 0), (r * 1.10, .015), (r * 1.10, .05), (r * 1.03, .062), (r, .060), (r * .985, .045)], at, R, k=56)
    b.done("CLOCK", mats.enamel("CLOCKCASE", (.05, .05, .045), .35, .3), c)
    f = Bag(31)
    f.lathe([(0, .042), (r * .99, .042)], at, R, k=56)
    f.done("FACE", mats.plaster("CLOCKFACE", (.56, .53, .43), (.27, .17, .07), .75, .5, None, .0002), c)
    k = Bag(32)
    A = np.asarray(at, float)
    for i in range(12):
        a = i * np.pi / 6
        e = np.array([np.sin(a), 0, np.cos(a)])
        k.box(A + e * r * .84 + (0, -.0435, 0), (.007 if i % 3 else .012, .002, r * .15), .0005, rot((0, 1, 0), np.degrees(a)))
    for a, l, w in ((np.radians(142), r * .50, .011), (np.radians(47), r * .74, .007)):
        e = np.array([np.sin(a), 0, np.cos(a)])
        k.box(A + e * l * .42 + (0, -.046, 0), (w, .002, l * 1.15), .0008, rot((0, 1, 0), np.degrees(a)))
    k.done("HANDS", mats.paint("BLACKPAINT", (.012, .012, .012), .4), c)


def chair(c, at, turn, seat):
    """swivel chair that has sunk to its seat"""
    R = rz(turn)
    P = lambda p: np.asarray(p, float) @ R.T + (at[0], at[1], seat)
    b, m = Bag(40), Bag(41)
    b.box(P((0, 0, .0)), (.46, .44, .07), .03, R, seg=4)
    V, F = sheet((-.21, 0, 0), (.42, 0, 0), (0, 0, .30), 12, 10, lambda s, t: np.stack([0 * s, .05 * (2 * s - 1) ** 2 * -1 + .03 * t, 0 * s], -1))
    V2 = V + (0, .035, 0)
    n = len(V)
    b.add((np.vstack([V, V2]), np.vstack([F, F[:, ::-1] + n])), P((0, .24, .30)), R @ rot((1, 0, 0), -8))
    m.tube(np.array([P((0, .12, -.04)), P((0, .30, -.02)), P((0, .315, .15)), P((0, .30, .42))]), .013, 9)
    m.tube(np.array([P((0, 0, -.05)), P((0, 0, -.16))]), .022, 10)
    b.done("CHAIR", mats.paint("CHAIRCLOTH", (.17, .055, .030), .75, .25, .2, .1, .001), c)
    m.done("CHAIRMETAL", mats.metal("CHROME", (.55, .55, .53), .22, (.12, .07, .04), .5), c)


def ceiling_lamp(c):
    b, g = Bag(50), Bag(51)
    R = rot((0, 1, 0), 5) @ rot((1, 0, 0), 2)
    b.box((.55, 2.35, .985), (1.25, .20, .05), .008, R)
    for y in (-.05, .05):
        g.tube(np.array([(-.04, 2.35 + y, .985), (1.14, 2.35 + y, .882)]), .014, 12)
    for x, z in ((.05, 1.03), (1.05, .94)):
        b.tube(np.array([(x, 2.35, z), (x, 2.35, Z - .03)]), .0025, 5)
    b.done("TUBELAMP", mats.enamel("TUBELAMP", (.40, .39, .35), .4, .6), c)
    g.done("TUBES", mats.paint("TUBE", (.50, .50, .47), .2, .6, .2, .05), c)


def desk_things(c, dx, dy, seed):
    r = np.random.default_rng(60 + seed)
    own = dict(cloth=(.20, .225, .26), skin=(.55, .54, .51), ground=(.030, .034, .042), eyes=(.55, .34, .03))
    parts.dolls(c, (-1.56, 1.60, DESK), 30, 5, .155, (.98, .12, 0), own, seed)
    b, m = Bag(61), Bag(62)
    b.lathe([(0, 0), (.036, 0), (.040, .01), (.040, .085), (.036, .09), (.0355, .088), (.036, .02), (0, .018)], (-1.62, 1.12, DESK), k=36)     # mug
    a = np.linspace(-1.3, 1.3, 14)
    b.tube(np.array([(-1.62 + .036 + .026 * np.cos(u), 1.12, DESK + .048 + .026 * np.sin(u)) for u in a]), .0045, 8, up=(0, 1, 0))
    b.done("MUG", mats.paint("MUG", (.42, .39, .31), .22, .5, .05, 0, .0002), c)
    # tray with letters
    for i in range(2):
        z = DESK + .012 + .065 * i
        m.box((-.62, 1.62, z), (.27, .20, .004), .001)
        for x in (-.755, -.485):
            m.box((x, 1.62, z + .02), (.003, .20, .045), .001)
        m.box((-.62, 1.72, z + .02), (.27, .003, .045), .001)
    m.done("TRAY", mats.enamel("TRAY", (.09, .10, .09), .4, .4), c)
    parts.papers(c, mats.paint("PAPER", (.56, .52, .41), .8, .2, 0, .15, .0008, trans=.15), [(-.62, 1.62, DESK + .016 + .0016 * i + (.065 if i > 6 else 0), 90 + r.normal(0, 4)) for i in range(12)] + [(-1.50, 1.16, DESK + .001, 20), (-1.46, 1.22, DESK + .003, 44)], seed)


if __name__ == "__main__":
    pass
