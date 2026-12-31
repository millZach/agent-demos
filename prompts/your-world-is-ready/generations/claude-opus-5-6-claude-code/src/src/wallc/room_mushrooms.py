"""Colony of pale mushrooms over an armchair, in the shape of someone bent over a desk; cellar with a barred window high up. Light: one beam of day through the bars."""
import numpy as np

from wallc.kit import *

D_ = 2.9


def cap_mat(name):
    m, n = material(name)
    k = n.attr("k")
    rnd = n.node("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    c = n.curve(n.ramp(k, 0, 1, 0, 1, "LINEAR"), [(0, (.36, .20, .095)), (.28, (.52, .36, .21)), (.75, (.68, .57, .43)), (1, (.76, .68, .56))])
    c = n.mix(c, (.78, .74, .66), n.ramp(rnd, .35, .8, 0, .75))
    stem = n.mix((.50, .40, .28), (.80, .76, .68), n.ramp(n.noise(co, 5, 3, .6), .3, .7))
    c = n.mix(stem, c, n.ramp(k, -.5, 0))
    c = n.mix(c, (.60, .46, .33), n.ramp(k, 1.4, 1.6))
    spots = n.ramp(n.noise(co, 9, 6, .75), .60, .70, 0, .55)
    c = n.mix(c, (.16, .085, .04), spots)
    p = n.principled(Base_Color=c, Roughness=n.ramp(n.noise(co, 6, 3, .6), .3, .7, .28, .55), Subsurface_Weight=.6, Subsurface_Radius=(.030, .020, .011), Subsurface_Scale=1.0, Coat_Weight=.25, Coat_Roughness=.12,
                     Normal=n.bump(n.noise(co, 60, 3, .6), .0010, .5))
    n.out(p)
    return m


def velvet(name):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    a, b = n.noise(co, 2.6, 5, .65), n.noise(co, 60, 3, .7)
    c = n.mix((.020, .036, .030), (.060, .088, .066), n.ramp(a, .3, .7))
    c = n.mix(c, (.17, .13, .085), n.ramp(n.noise(co, 5, 7, .74), .55, .68, 0, .85))   # worn to the backing
    mold = n.math("MULTIPLY", n.ramp(n.noise(co, 3.3, 6, .7), .50, .66), n.ramp(b, .35, .6))
    c = n.mix(c, (.42, .42, .36), n.math("MULTIPLY", mold, .55))
    n.out(n.principled(Base_Color=c, Roughness=.9, Sheen_Weight=.7, Sheen_Roughness=.4, Sheen_Tint=(.30, .38, .32), Normal=n.bump(b, .003, .7)))
    return m


def build(t, q="draft", seed=0):
    c = coll("mushrooms")
    r = np.random.default_rng(200 + seed)
    d, w = data("mush_body"), data("mush_places")
    myc, n = material("mycelium")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    a = n.noise(co, 11, 6, .7)
    n.out(n.principled(Base_Color=n.mix((.16, .115, .07), (.66, .62, .54), n.ramp(a, .32, .58)), Roughness=.9, Subsurface_Weight=.4, Subsurface_Radius=(.03, .02, .012), Subsurface_Scale=1.0, Normal=n.bump(a, .012, .8)))
    mesh("MYCELIUM", d["V"], d["F"], myc, None, True, c)
    mesh("CHAIR", d["cV"], d["cF"], velvet("mush_velvet"), None, True, c)
    fz = w["fz"]
    hair("FUZZ", fz, np.linspace(1, .4, 5) * .0009, mats.paint("mush_fuzz", (.66, .63, .56), .8, .2, 0, .1, 0), None, c)
    kinds, kd = coll("mush_kinds"), data("mush_kinds")
    cm = cap_mat("mush_cap")
    for i in range(int(kd["count"])):
        mesh(f"M{i:03d}", kd[f"V{i}"], kd[f"F{i}"], cm, {"k": kd[f"c{i}"]}, True, kinds)
    tone = r.random(len(w["P"])) * .6 + .4 * (.5 + .5 * vnoise(w["P"], 3, 5 + seed, 2))
    # the prototypes are about one high: size = width of the cap
    scatter("COLONY", w["P"] - (0, 0, .004), w["q"], w["s"] * 1.05, w["k"], kinds, c, {"tone": tone})
    fingers(c, w, cm, r)
    cellar(c, r, seed)
    # desk of old boards on crates
    wood = weathered("cellar_wood", (.052, .040, .029), (.205, .155, .105), (.20, .125, .068), .5, .78, .35)
    B = Bag(3)
    for i in range(5):
        B.box((-.42 + r.normal(0, .012), .80 + .195 * i, DESK - .022), (1.62, .185, .042), .005, rz(r.normal(0, .4)))
    for x in (-1.0, .05):
        B.box((x, 1.19, DESK - .075), (.09, .92, .06), .005, grain=1)
    for x, y in ((-1.02, .85), (-1.02, 1.52), (.05, .85), (.05, 1.52)):
        B.box((x, y, -.80), (.075, .075, .76), .006, rot((0, 1, 0), r.normal(0, .8)), grain=2)
    for y in (.85, 1.52):
        B.box((-.48, y, -.98), (1.05, .035, .08), .005)
    B.done("DESK", wood, c)
    cork = mats.paint("cork", (.20, .115, .058), .85, .2, .3, .7, .004)
    L = laptop(c, (-.36, 1.08, DESK), 58, wood, wood, cork, .60, 15, 32 + seed, t, "clouds" if seed == 0 else None, wob=.003, power=12, top=.002)
    kc, ko = [], []
    B = Bag(6)
    for x, y, wd, h in L.keys(4, 10, (-.44, .20)):
        s = min(wd, h) * .62
        k = r.integers(30, 33)
        V = kd[f"V{k}"].copy()
        F, col = kd[f"F{k}"], kd[f"c{k}"]
        V = V - (0, 0, V[:, 2].max() - .30)
        ok = V[:, 2] > -.02
        V[:, 2] = np.maximum(V[:, 2], -.02)
        B.add((V * (s * 1.75, s * 1.5, s * 1.1), F), L.P((x, y, .031)), L.R @ rz(r.uniform(-9, 9)))
        kc.append(np.where(col < 0, .9, col))
    B.done("KEYS", cm, c, attrs={"k": np.concatenate(kc)})
    B = Bag(7)
    B.add(slab(.18, .085, .008, 5, .003, 6), L.P((0, -L.D * .36 - .012, .030)), L.R)
    B.done("PAD", cork, c)
    L.shut()
    dolls(c, (-1.12, .84, DESK), 8, 5, .17, (1, .06, 0), "mushrooms", seed)
    return c


def fingers(c, w, cm, r):
    """long thin ones that lie on the keys with their caps"""
    B, k = Bag(2), []
    for p, d, L in zip(w["fp"], w["fd"], w["fs"]):
        e = p + d * L
        e[2] = -.372 + r.uniform(0, .004)
        P = spline([p - d * .05, p, p + d * L * .5 + (0, 0, .028), e], 14)
        B.tube(P, .0068, 8)
        k.append(np.full(14 * 8 + 2, -.6))
        V, F = pebble(int(r.integers(0, 50)), 9, (1, 1, .72), .06)
        B.add((V * .0185, F), e)
        k.append(np.full(len(V), .55))
    B.done("FINGERS", cm, c, attrs={"k": np.concatenate(k)})


def cellar(c, r, seed):
    wall = mats.plaster("cellar_plaster", (.33, .315, .27), (.085, .070, .045), .75, .9, None, .004, True, .6)
    dirt = soil("cellar_floor", (.085, .066, .048), (.028, .022, .016), (.16, .135, .10), .95, .5, .005)
    XL = -X + .34                                                   # the left wall is thick: its inner face
    y0, y1, z0, z1 = .14, .92, .46, 1.02
    from wallc.parts import shell
    shell(c, D_, wall, dirt, wall, None, False, True, .05, .012, -Z + .022, Z - .02, seed=seed)
    B = Bag(3)
    for a, e, f, g in ((.05, y0, -Z, Z), (y1, D_, -Z, Z), (y0, y1, -Z, z0), (y0, y1, z1, Z)):
        n, m = max(2, int((e - a) / .05)), max(2, int((g - f) / .05))
        B.add(sheet((XL, a, f), (0, e - a, 0), (0, 0, g - f), n, m, lambda u, v: np.stack([.010 * np.sin(u * 5) * np.sin(v * 7) * u * (1 - u) * v * (1 - v) * 16, 0 * u, 0 * u], -1)))
    B.add(sheet((-X, .05, -Z), (XL + X, 0, 0), (0, 0, 2 * Z), 6, 40))
    B.done("WALL_L", wall, c)
    brick = mats.paint("cellar_brick", (.25, .105, .062), .9, .2, .5, .8, .005)
    B = Bag(4)                                                      # bricks where the plaster has fallen
    for k in range(31):
        for i in range(20):
            x, z = -X + .11 + .225 * i + .11 * (k % 2), -Z + .04 + .078 * k
            h = vnoise(np.array([x, z * 1.2, 1.7]), 1.05, 4 + seed, 3)
            if h > .10:
                B.box((x, D_ - .012 - .02 * min(1, (h - .10) * 8), z), (.212, .05, .066), .006, rot((0, 1, 0), r.normal(0, .5)))
            y = .16 + .225 * i + .11 * (k % 2)
            h = vnoise(np.array([3.3, y, z * 1.2]), 1.05, 4 + seed, 3)
            if h > .06 and y < D_ - .1 and not (y0 - .16 < y < y1 + .16 and z0 - .06 < z < z1 + .06):
                B.box((XL + .012 + .02 * min(1, (h - .06) * 8), y, z), (.05, .212, .066), .006, rot((1, 0, 0), r.normal(0, .5)), grain=1)
    B.done("BRICKS", brick, c)
    B = Bag(5)                                                      # the well of light
    e = -X + .005
    for a, b_, f in (((XL, y0, z0), (e, y0, z0 + .10), (XL, y1, z0)), ((XL, y0, z1), (XL, y1, z1), (e, y0, z1)), ((XL, y0, z0), (XL, y0, z1), (e, y0, z0 + .05)), ((XL, y1, z0), (e, y1, z0 + .05), (XL, y1, z1))):
        B.add(sheet(a, np.subtract(b_, a), np.subtract(f, a), 8, 8))
    B.done("WELL", wall, c)
    B = Bag(6)
    xb = XL - .10
    for i in range(5):
        y = y0 + (y1 - y0) * (i + .5) / 5
        B.tube(spline([(xb, y, z0 - .02), (xb, y + r.normal(0, .006), (z0 + z1) / 2), (xb, y, z1 + .02)], 12), .0125, 10)
    B.box((xb, (y0 + y1) / 2, (z0 + z1) / 2 + .02), (.009, y1 - y0 + .02, .030), .002)
    B.done("BARS", mats.metal("cellar_iron", (.16, .13, .11), .6, (.07, .032, .016), .8, rust=.8), c)
    out, n = material("cellar_day")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    g = n.ramp(n.math("SUBTRACT", n.math("ADD", n.sep(co)[2], n.math("MULTIPLY", n.noise(co, 9, 5, .7), .22)), .62), .0, .08)
    n.out(n.node("ShaderNodeEmission", {0: n.mix((.035, .055, .022), (.82, .92, 1.0), g), 1: 3.2}))
    out.cycles.emission_sampling = "NONE"
    V, F = quad((e, y0, z0), (e, y1, z0), (e, y1, z1), (e, y0, z1))
    mesh("DAY", V, F, out, None, False, c)
    way = unit((.95, .27, -.34))                                    # the beam: past the screen onto head, shoulder and arms
    mid = np.array([e + .05, (y0 + y1) / 2 - .02, (z0 + z1) / 2 + .03])
    lamp(c, "cellar_beam", mid, 230, (.90, .96, 1.0), (.84, .56), "AREA", mid + way, spread=8)
    lamp(c, "cellar_soft", mid + (.16, 0, 0), 95, (.74, .87, 1.0), (y1 - y0, z1 - z0), "AREA", mid + (1, .35, -.45))
    # air with a little dust, and spores
    air, n = material("cellar_air")
    n.out(None, volume=n.node("ShaderNodeVolumeScatter", {"Color": (.9, .92, .95), "Density": .045, "Anisotropy": .45}))
    V, F = rbox((2 * X - .01, D_ - .02, 2 * Z - .01), .001, 1)
    mesh("AIR", V + (0, D_ / 2 + .03, 0), F, air, None, False, c)
    n_ = 2600
    P = np.stack([r.uniform(-X, X, n_), r.uniform(.05, D_ - .05, n_), r.uniform(-Z, Z, n_)], 1)
    w = data("mush_places")["P"]
    k = r.integers(0, len(w), 2600)
    P = np.vstack([P, w[k] + r.normal(0, .16, (2600, 3)) + (-.05, 0, .10)])
    sp = protos("spores", [pebble(3, 5, (1, 1, .8), .1)], mats.paint("spore", (.75, .72, .62), .8, .3, 0, .1, 0))
    scatter("SPORES", P, rand_rot(r, len(P)), .0011 + .0016 * r.random(len(P)) ** 3, np.zeros(len(P), int), sp, c)
    # shelves with old bottles at the left wall, a crate, a pipe
    wood = weathered("cellar_shelf", (.035, .026, .018), (.135, .100, .066), (.13, .08, .045), .4, .85, .45)
    B, G = Bag(8), Bag(9)
    for z in (-.55, -.05):
        B.box((XL + .17, 1.75, z), (.27, 1.7, .03), .004, rot((1, 0, 0), r.normal(0, .5)), grain=1)
        y = 1.02
        while y < 2.52:
            s = r.uniform(.036, .052)
            y += s + .006
            h = r.uniform(.25, .33)
            if r.random() < .82:
                G.lathe(spline([(0, .006), (s, 0), (s * 1.02, .02), (s, h * .58), (s * .45, h * .76), (s * .33, h * .84), (s * .34, h * .97), (s * .40, h * .975), (s * .38, h), (0, h)], 44), (XL + .17 + r.normal(0, .03), y, z + .015), k=26)
            y += s + r.uniform(0, .05)
    for y in (.94, 2.56):
        B.box((XL + .27, y, -.60), (.05, .05, 1.17), .005, grain=2)
        B.box((XL + .06, y, -.60), (.05, .05, 1.17), .005, grain=2)
    B.done("RACK", wood, c)
    m, n = material("bottle")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    dust = n.math("MULTIPLY", n.ramp(n.sep(n.node("ShaderNodeNewGeometry").outputs["Normal"])[2], -.3, .7, .25, 1), n.ramp(n.noise(co, 9, 5, .7), .3, .6), clamp=True)
    n.out(n.principled(Base_Color=n.mix((.010, .022, .010), (.24, .22, .18), dust), Roughness=n.math("ADD", .10, n.math("MULTIPLY", dust, .7))))
    G.done("BOTTLES", m, c)
    B = Bag(10)
    B.tube(spline([(-X, 2.70, .93), (-1.75, 2.70, .94), (0, 2.70, .955), (1.2, 2.70, .97), (X, 2.70, .98)], 40), .032, 14)
    for x in (-1.7, .15, 1.55):
        B.lathe([(.034, -.03), (.045, -.03), (.045, .03), (.034, .03)], (x, 2.70, .94 if x < 0 else .96 if x < 1 else .974), rot((0, 1, 0), 90), k=16)
    B.done("PIPE", mats.metal("cellar_pipe", (.20, .15, .12), .5, (.08, .04, .02), .8, rust=.7), c)
