"""Snail in a wet stone kitchen; its house has four lit windows and a smoking chimney. Light: gray wet day through the window behind."""
import numpy as np

from wallc.kit import *

D_ = 2.55                                                         # depth


def snail_skin(name):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    r = n.attr("ridge")
    a = n.noise(co, 3.2, 4, .6)
    c = n.mix((.150, .092, .048), (.33, .225, .130), n.ramp(a, .3, .7))
    c = n.mix(c, (.085, .058, .038), n.ramp(n.noise(co, 7, 5, .7), .52, .70, 0, .7))
    c = n.mix(n.mix(c, (.03, .02, .012), .75), c, n.ramp(r, .05, .75))
    c = n.mix(c, (.44, .36, .25), n.ramp(n.attr("under"), 0, 1, 0, .6))
    n.out(n.principled(Base_Color=c, Roughness=.32, Subsurface_Weight=.40, Subsurface_Radius=(.026, .015, .009), Subsurface_Scale=1.0, Coat_Weight=.75, Coat_Roughness=.085, Coat_IOR=1.34,
                       Coat_Normal=n.bump(n.noise(co, 26, 3, .5), .0035, .7)))
    return m


def rubble(name, a=(.125, .118, .105), b=(.33, .30, .25), mortar=(.36, .335, .285), wet=.7, floor=False):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    tone, mo = n.attr("tone"), n.attr("mort")
    big, mid, fine = n.noise(co, 1.1, 5, .62), n.noise(co, 14, 5, .7), n.noise(co, 95, 4, .72)
    c = n.mix(a, b, n.ramp(n.math("ADD", n.math("MULTIPLY", tone, .6), n.math("MULTIPLY", mid, .5)), .15, .95))
    c = n.mix(c, n.mix(c, (.30, .20, .11), .45), n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", tone, .62)), .10, .04))
    c = n.mix(c, n.mix((.55, .55, .55), (1.3, 1.3, 1.3), fine), 1.0, "MULTIPLY")
    c = n.mix(c, n.mix(mortar, n.mix(mortar, (0, 0, 0), .6), n.ramp(mid, .4, .7)), n.ramp(mo, .55, .95))
    z = n.sep(co)[2]
    damp = n.math("ADD", n.math("MULTIPLY", big, 1.2), n.math("MULTIPLY", z, -.16))
    f = n.ramp(damp, .52, .72) if not floor else n.ramp(big, .38, .55)
    c = n.mix(c, n.mix((0, 0, 0), c, .38), n.math("MULTIPLY", f, wet))
    g = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", n.noise(co, 5, 6, .74), .8), n.math("MULTIPLY", mo, .16)), .47, .58), n.ramp(n.math("ADD", z, n.math("MULTIPLY", big, .8)), .1, -.6, .10, 1.0))
    if not floor:
        c = n.mix(c, n.mix((.022, .036, .010), (.075, .095, .026), fine), n.math("MULTIPLY", g, .85))
    ro = n.math("SUBTRACT", n.ramp(mid, .3, .7, .78, .95), n.math("MULTIPLY", f, .42 if not floor else .58))
    p = n.principled(Base_Color=c, Roughness=ro, Specular_IOR_Level=.4, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", mid, .8), n.math("MULTIPLY", fine, .8)), .0045, .9))
    n.put(p.inputs["Coat Weight"], n.math("MULTIPLY", n.ramp(damp if not floor else big, .66 if not floor else .45, .86 if not floor else .6), wet * (.45 if not floor else 1)))
    n.put(p.inputs["Coat Roughness"], n.ramp(fine, .3, .7, .14, .34) if not floor else .08)
    n.put(p.inputs["Coat Normal"], n.bump(n.math("ADD", mid, n.math("MULTIPLY", fine, .8)), .0035, .9))
    n.out(p)
    return m


def shell_mat(name):
    m, n = material(name)
    th, ph, _ = n.sep(n.attr("tf", "Vector"))
    lines = n.attr("lines")
    k = n.node("ShaderNodeCombineXYZ", {0: th, 1: n.math("COSINE", ph), 2: n.math("SINE", ph)}).outputs[0]
    w = n.noise(k, 1.4, 4, .6)
    band = n.noise(n.comb(n.math("MULTIPLY", n.math("SINE", ph), 1.0), n.math("MULTIPLY", th, .05), 3.3), 3.1, 2, .5)
    c = n.mix((.40, .27, .145), (.60, .47, .30), n.ramp(w, .3, .7))
    c = n.mix(c, (.155, .072, .030), n.math("MULTIPLY", n.ramp(band, .46, .54), n.ramp(w, .25, .6, .55, 1.0)))
    c = n.mix(c, (.21, .115, .055), n.ramp(lines, .12, .55, 0, .55))
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    old = n.noise(co, 7, 6, .7)
    c = n.mix(c, (.60, .55, .46), n.ramp(old, .60, .68, 0, .7))    # skin of the shell worn off
    up = n.sep(n.node("ShaderNodeNewGeometry").outputs["Normal"])[2]
    alg = n.math("MULTIPLY", n.ramp(n.noise(co, 5, 6, .7), .46, .62), n.ramp(up, .2, .9), clamp=True)
    c = n.mix(c, (.045, .060, .018), n.math("MULTIPLY", alg, .7))
    n.out(n.principled(Base_Color=c, Roughness=n.ramp(old, .3, .7, .30, .5), Coat_Weight=.35, Coat_Roughness=.12, Normal=n.bump(n.noise(k, 22, 3, .6), .0018, .6)))
    return m


def pane(name, col, power):
    m, n = material(name)
    g = n.attr("g", "Vector")
    f = n.noise(g, 14, 3, .5)
    n.out(n.node("ShaderNodeEmission", {0: n.mix(np.array(col) * .55, col, n.ramp(f, .3, .7)), 1: power}))
    m.cycles.emission_sampling = "NONE"
    return m


def build(t, q="draft", seed=0):
    c = coll("snail")
    r = np.random.default_rng(300 + seed)
    d = data("snail")
    mesh("SNAIL", d["V"], d["F"], snail_skin("snail_skin"), {"ridge": d["ridge"], "under": d["under"]}, True, c)
    mesh("HOUSE", d["sV"], d["sF"], shell_mat("snail_shell"), {"tf": np.c_[d["sT"], 0 * d["sL"]], "lines": d["sL"]}, True, c)
    eye, n = material("snail_eye")
    n.out(n.principled(Base_Color=(.006, .005, .005), Roughness=.05, Coat_Weight=1))
    B = Bag(1)
    for p, w in zip(d["eyes"], d["eyedir"]):
        V, F = pebble(1, 12, (1, 1, 1), 0)
        B.add((V * .0215, F), p + w * .0265)
    B.done("EYES", eye, c)
    windows(c, d, seed)

    # ------------------------------------------------ kitchen
    st = rubble("kitchen_rubble")
    for k, f in (("back", lambda V: np.stack([V[:, 0] - X + .001, D_ - V[:, 2], V[:, 1] - Z], 1)), ("right", lambda V: np.stack([X - .045 - V[:, 2], V[:, 0] + .02, V[:, 1] - Z], 1)), ("left", lambda V: np.stack([-X + .045 + V[:, 2], V[:, 0] + .02, V[:, 1] - Z], 1))):
        w = data("kitchen_" + k)
        V = f(w["V"])
        V[:, 0] = np.clip(V[:, 0], -X + .001, X - .001)
        mesh("STONES_" + k, V, w["F"], st, {"tone": w["tone"], "mort": w["mort"]}, True, c)
    w = data("kitchen_floor")
    fl = -Z + .045
    V = np.c_[w["V"][:, 0] - X, w["V"][:, 1] + .01, w["V"][:, 2] + fl + .010 * vnoise(np.c_[w["V"][:, :2], 0 * w["V"][:, 0]], .9, 12, 2)]
    mesh("FLOOR", V, w["F"], rubble("kitchen_flags", (.085, .080, .072), (.21, .195, .165), (.12, .11, .09), .8, True), {"tone": w["tone"], "mort": w["mort"]}, True, c)
    pud, n = material("puddle")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    n.out(n.principled(Base_Color=(.012, .013, .011), Roughness=.02, Specular_IOR_Level=.5, Alpha=.55, Normal=n.bump(n.noise(co, 3, 2, .5), .002, .5)))
    V, F = quad((-X, .012, fl - .006), (X, .012, fl - .006), (X, D_, fl - .006), (-X, D_, fl - .006))
    mesh("PUDDLES", V, F, pud, None, False, c)
    mort = stone("mortar", (.10, .092, .078), (.05, .045, .038), .9, .3)
    x0, x1, z0, z1 = .485, 1.415, .0, .875
    box_wall(c, mort, D_ + .055, seed, .03, "", .004, (x0 - .002, x1 + .002, z0 - .002, z1 + .002), mort, mats.plaster("kitchen_ceiling", (.23, .22, .19), (.06, .055, .04), .8))
    beams = mats.wood("kitchen_wood", (.030, .018, .010), (.105, .062, .034), .5, dust=.1, wear=.5)
    B = Bag(3)
    for y in (.35, 1.15, 1.95):
        B.box((0, y + .15, Z - .062), (2 * X - .01, .15, .115), .012, tone=.4)
    B.done("BEAMS", beams, c)
    window(c, x0, x1, z0, z1, beams)
    # stone table, seat
    top = stone("kitchen_table", (.235, .225, .20), (.10, .095, .085), .50, .8, True, .002, 1.5)
    B = Bag(4)
    B.add(slab(1.70, .98, .10, 3, .016, 16, .006, 220, 26, .12), (.86, 1.22, DESK - .10))
    B.done("TABLE", top, c)
    from wallc.snail_block import block
    B = Bag(5)
    for x in (.22, 1.45):
        for k in range(3):
            B.add(block((.31, .64, .226), 40 + k + int(10 * x), 26, 14, .06), (x + r.normal(0, .012), 1.24, -1.08 + .225 * k), rz(r.normal(0, 2)))
    B.add(block((1.16, .64, .20), 77, 34, 14, .06), (-1.05, 1.46, -1.072))
    B.done("LEGS", stone("kitchen_block", (.27, .25, .215), (.10, .092, .08), .75, .5, True, .004, 1.6, .3), c)
    enamel = mats.enamel("snail_enamel", (.55, .54, .48), .25, .35, .05)
    blue = mats.enamel("snail_rim", (.03, .055, .13), .28, .5, .05)
    L = laptop(c, (.56, 1.07, DESK), -56, enamel, enamel, blue, .60, 14, 24 + seed, t, "sea" if seed == 0 else None, wob=.0015, power=14, top=.001)
    B = Bag(6)
    for x, y, w, h in L.keys(4, 11, (-.44, .20)):
        B.box(L.P((x, y, .034)), (w, h, .013), .004, L.R)
    B.box(L.P((0, -L.D * .36 - .015, .032)), (.17, .085, .007), .003, L.R)
    B.done("KEYS", mats.paint("snail_keys", (.42, .38, .30), .2, .5, 0, .3, .0003), c)
    L.shut()
    dolls(c, (.98, .82, DESK + .002), -8, 6, .16, (1, .12, 0), "snail", seed)
    clutter(c, r, beams)
    slime(c, d, L, r)
    lamp(c, "snail_day", ((x0 + x1) / 2, D_ + .045, (z0 + z1) / 2), 150, (.74, .88, 1.0), (x1 - x0, z1 - z0), "AREA", (.35, 0, -.35))
    lamp(c, "snail_side", (-X + .20, .75, .35), 105, (.78, .90, 1.0), (.8, .9), "AREA", (.1, 1.5, -.35), spread=110)
    return c


def window(c, x0, x1, z0, z1, wood):
    """deep opening, wooden bars, wet panes, gray garden outside"""
    out, n = material("snail_outside")
    x, y, z = n.sep(n.node("ShaderNodeTexCoord").outputs["Object"])
    q = n.comb(x, 0, z)
    sky = n.mix((.50, .60, .68), (.80, .88, .94), n.ramp(n.noise(n.vec("MULTIPLY", q, (1, 1, 2)), 1.6, 4, .6), .3, .7))
    hill = n.ramp(n.math("SUBTRACT", n.math("ADD", .33, n.math("MULTIPLY", n.noise(n.comb(x, 0, 0), 1.7, 3, .5), .30)), z), -.03, .05)
    v = n.mix(sky, n.mix((.20, .27, .27), (.30, .37, .34), n.noise(q, 7, 4, .7)), hill)
    crown = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("DIVIDE", n.math("SUBTRACT", x, 1.12), .30), 2), n.math("POWER", n.math("DIVIDE", n.math("SUBTRACT", z, .62), .26), 2)))
    leaf = n.ramp(n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", n.noise(q, 9, 6, .72), 1.3), .28), crown), -.10, .12)
    v = n.mix(v, (.055, .085, .050), n.math("MULTIPLY", leaf, .85))
    trunk = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", x, n.math("ADD", 1.13, n.math("MULTIPLY", z, .06)))), .034, .018), n.ramp(z, .60, .5))
    v = n.mix(v, (.045, .045, .035), n.math("MULTIPLY", trunk, .9))
    low = n.ramp(n.math("SUBTRACT", n.math("ADD", .06, n.math("MULTIPLY", n.noise(q, 6, 6, .75), .24)), z), -.03, .05)
    v = n.mix(v, n.mix((.035, .055, .026), (.12, .16, .07), n.noise(q, 22, 4, .7)), low)
    n.out(n.node("ShaderNodeEmission", {0: v, 1: 1.05}))
    out.cycles.emission_sampling = "NONE"
    mesh("OUTSIDE", *sheet((x0 - .75, D_ + .75, z0 - .55), (x1 - x0 + 1.4, 0, 0), (0, 0, z1 - z0 + .80), 9, 9), out, None, False, c)
    B = Bag(8)
    w, y = .045, D_ + .09
    mx, mz = (x0 + x1) / 2, (z0 + z1) / 2 + .08
    for cx, cz, sx, sz, g in ((x0 + w / 2, (z0 + z1) / 2, w, z1 - z0, 2), (x1 - w / 2, (z0 + z1) / 2, w, z1 - z0, 2), (mx, (z0 + z1) / 2, w * .7, z1 - z0, 2), (mx, z0 + w / 2, x1 - x0, w, 0), (mx, z1 - w / 2, x1 - x0, w, 0), (mx, mz, x1 - x0, w * .6, 0)):
        B.box((cx, y, cz), (sx, .05, sz), .006, grain=g)
    B.box((mx, D_ + .03, z0 - .02), (x1 - x0 + .10, .22, .05), .01)
    B.done("WINDOW", wood, c)
    m, n = material("snail_pane")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    drops = n.voro(co, 46, "F1")
    b = n.bump(n.ramp(drops, .32, .05), .004, 1)
    g = n.node("ShaderNodeBsdfGlossy", {0: (1, 1, 1), 1: .05, "Normal": b})
    fog = n.node("ShaderNodeBsdfTranslucent", {0: (.75, .8, .82)})
    a = n.node("ShaderNodeMixShader", {0: n.ramp(n.noise(co, 5, 5, .65), .35, .7, .10, .55), 1: n.node("ShaderNodeBsdfTransparent", {0: (.93, .97, .96)}).outputs[0], 2: fog.outputs[0]})
    n.out(n.node("ShaderNodeMixShader", {0: .07, 1: a.outputs[0], 2: g.outputs[0]}))
    V, F = quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))
    mesh("PANE", V, F, m, None, False, c).visible_shadow = False


def windows(c, d, seed):
    frame = mats.wood("house_wood", (.035, .020, .011), (.12, .07, .036), .5, 3, dust=0, wear=.4)
    B, G = Bag(1), Bag(2)
    for w in d["wins"]:
        p, nn, ww, hh = w[:3], w[3:6], w[6], w[7]
        up = unit(np.array([0, 0, 1.0]) - nn * nn[2])
        R = np.stack([np.cross(up, nn), up, nn], 1)                 # x right, y up, z out
        k = 14
        a = np.linspace(0, np.pi, k)
        path = np.vstack([[(ww / 2, -hh / 2)], np.stack([ww / 2 * np.cos(a), hh / 2 - ww / 2 + ww / 2 * np.sin(a)], 1), [(-ww / 2, -hh / 2), (ww / 2, -hh / 2)]])
        P3 = np.c_[path, np.full(len(path), .006)]
        B.tube(np.repeat(P3, 1, 0) @ R.T + p, ww * .085, 6, up=nn)
        B.box(p + R @ (0, -hh / 2 - ww * .06, .012), (ww * 1.35, ww * .16, .034), .003, R)
        B.box(p + R @ (0, 0, .006), (ww * .075, hh, .010), .001, R, grain=1)
        B.box(p + R @ (0, -hh * .05, .006), (ww, ww * .075, .010), .001, R)
        n = len(path) - 1
        V = np.vstack([[(0, 0, .003)], np.c_[path[:-1], np.full(n, .003)]])
        F = np.array([[0, 1 + i, 1 + (i + 1) % n, 1 + (i + 1) % n] for i in range(n)])
        G.add((V, F), p, R)
    B.done("HOUSE_FRAMES", frame, c)
    G.done("HOUSE_PANES", pane("house_pane", (1, .52, .17), 9.0), c)
    # chimney: a small stack of bricks with a clay pot
    p, nn = d["chimney"][:3], unit(d["chimney"][3:] * (1, 1, .4) + (0, 0, 1.2))
    B = Bag(4)
    r = np.random.default_rng(3)
    p = p - (0, 0, .03)
    for k in range(7):
        for i, (dx, dy) in enumerate(((-.024, -.024), (.024, -.024), (-.024, .024), (.024, .024))):
            s = (.052, .040) if (k + i) % 2 else (.044, .046)
            B.box(p + (dx, dy, .024 * k), (s[0], s[1], .021), .003, rz(r.normal(0, 3)))
    B.box(p + (0, 0, .024 * 7), (.118, .118, .016), .004)
    B.done("CHIMNEY", mats.paint("house_brick", (.24, .085, .045), .85, .3, .3, .6, .003), c)
    B = Bag(5)
    B.lathe([(.026, .17), (.030, .18), (.026, .22), (.030, .235), (.024, .236), (.020, .20)], p, k=20)
    B.done("POT", mats.paint("house_pot", (.30, .12, .06), .7, .3, .2, .4, .002), c)
    smoke(c, p + (0, 0, .235))


def smoke(c, p):
    """thin thread of smoke, a small volume"""
    m, n = material("house_smoke")
    g = n.attr("g", "Vector")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = n.sep(n.vec("SUBTRACT", co, tuple(p)))
    k = n.ramp(z, 0, .75, 0, 1, "LINEAR")
    w = n.node("ShaderNodeTexNoise", {"Vector": n.comb(0, 0, z), "Scale": 4.0, "Detail": 2}).outputs["Color"]
    wx, wy, _ = n.sep(w)
    x = n.math("SUBTRACT", x, n.math("MULTIPLY", n.math("SUBTRACT", wx, .5), n.math("MULTIPLY", k, .50)))
    x = n.math("SUBTRACT", x, n.math("MULTIPLY", k, .10))
    y = n.math("SUBTRACT", y, n.math("MULTIPLY", n.math("SUBTRACT", wy, .5), n.math("MULTIPLY", k, .30)))
    r = n.math("DIVIDE", n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y))), n.math("ADD", .016, n.math("MULTIPLY", k, .10)))
    f = n.math("MULTIPLY", n.ramp(r, 1, .1), n.ramp(n.noise(n.vec("MULTIPLY", co, (1, 1, .55)), 24, 4, .65, .6), .40, .66))
    f = n.math("MULTIPLY", f, n.math("POWER", n.math("SUBTRACT", 1.0, k), 1.3))
    v = n.node("ShaderNodeVolumeScatter", {"Color": (.86, .88, .9), "Density": n.math("MULTIPLY", f, 26), "Anisotropy": .35})
    n.out(None, volume=v)
    V, F = rbox((.50, .40, .75), .002, 1)
    mesh("SMOKE", V + p + (.05, 0, .375), F, m, None, False, c)


def clutter(c, r, wood):
    """copper pots on a rail, jars and bowls on a shelf at the right wall, cabbage leaf"""
    cop = mats.metal("kitchen_copper", (.60, .27, .14), .30, (.05, .035, .022), .55, dust=.05)
    B = Bag(11)
    xw = X - .16
    B.tube([(xw, .45, .52), (xw, 1.3, .515), (xw, 2.2, .52)], .010, 8)
    for y, s in ((.62, .15), (.98, .19), (1.38, .13), (1.72, .165)):
        R = rot((0, 1, 0), -90) @ rz(r.normal(0, 10))
        prof = spline([(0, 0), (s * .8, 0), (s * .97, .02), (s, s * .7), (s * 1.06, s * .72), (s * .98, s * .70), (s * .93, .03), (0, .012)], 40)
        B.lathe(prof, (xw - .03, y, .52 - .10 - s), rot((0, 1, 0), -90), k=48)
        B.tube([(xw - .03, y, .52 - .10), (xw - .012, y, .47), (xw - .004, y, .535)], .007, 6)
    B.done("POTS", cop, c)
    B = Bag(12)
    B.box((X - .22, 1.30, -.16), (.24, 1.75, .035), .006, grain=1)
    for y in (.6, 2.0):
        B.box((X - .22, y, -.24), (.20, .035, .13), .006)
    B.done("SHELF", wood, c)
    B = Bag(13)
    y = .52
    while y < 2.05:
        s = r.uniform(.045, .085)
        h = s * r.uniform(1.4, 2.8)
        y += s
        B.lathe(spline([(0, 0), (s * .8, 0), (s, h * .2), (s, h * .6), (s * .6, h * .85), (s * .66, h), (s * .55, h * .98), (s * .5, h * .8)], 30), (X - .22 + r.normal(0, .02), y, -.142), k=28)
        y += s + r.uniform(.01, .08)
    B.done("JARS", mats.enamel("kitchen_ware", (.30, .24, .16), .22, .2, .15), c)


def slime(c, d, L, r):
    """clear film on keys and table, threads from the feelers"""
    m, n = material("slime")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    nn = n.bump(n.noise(co, 34, 3, .55), .006, .8)
    fr = n.node("ShaderNodeFresnel", {0: 1.36, "Normal": nn}).outputs[0]
    gl = n.node("ShaderNodeBsdfGlossy", {0: (1, 1, 1), 1: .05, "Normal": nn})
    a = n.node("ShaderNodeMixShader", {0: n.math("ADD", fr, .05), 1: n.node("ShaderNodeBsdfTransparent", {0: (.93, .95, .88)}).outputs[0], 2: gl.outputs[0]})
    n.out(a)
    B = Bag(41)
    for k, (x, y, w, h) in enumerate(((-.06, -.05, .30, .17), (.10, .02, .20, .15), (-.16, -.13, .16, .13), (.02, -.17, .22, .08))):
        V, F = slab(w, h, .0035, 60 + k, .030, 2.6, .0012, f=11)
        B.add((V, F), L.P((x, y, .0400)), L.R)
    for x, y, w, h, a in ((.12, .98, .46, .13, 12), (.02, 1.22, .30, .22, 0), (.34, .80, .34, .07, -14)):
        V, F = slab(w, h, .006, int(90 + 100 * x), .035, 2.4, .002, f=8)
        B.add((V, F), (x, y, DESK + .0005), rz(a))
    keys = [L.P((-.10, -.04, .047)), L.P((-.02, -.10, .047)), L.P((.05, .0, .047)), L.P((.01, .05, .047)), L.P((.12, -.02, .047))]
    st = [d["feel"][0] + (0, 0, .015), d["feel"][0] + (-.01, .01, .05), d["feel"][1] + (0, 0, -.012), d["feel"][1] + (.004, 0, -.01), d["feel"][1] + (.0, .01, .0)]
    for a, b in zip(st, keys):
        s = np.linspace(0, 1, 18)
        P = a + (b - a) * s[:, None] + np.array([0, 0, -.022]) * (np.sin(np.pi * s) * r.uniform(.4, 1.2))[:, None]
        B.tube(P, .0012 + .0045 * (np.abs(2 * s - 1) ** 4) + .0016 * np.exp(-((s - r.uniform(.4, .7)) / .05) ** 2), 7)
    B.done("SLIME", m, c)
