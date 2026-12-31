"""Stick insect in a room full of dry branches. Light: late sun through a window in the left wall, long shadows of twigs on the walls."""
import numpy as np

from wallc.kit import *

D_ = 2.6


def bark(name, dark, light, lichen=.5, obj=False, scale=1.0):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"] if obj else n.attr("g", "Vector")
    tone = n.attr("tone")
    q = n.vec("MULTIPLY", co, (8 * scale, 60 * scale, 60 * scale)) if not obj else n.vec("SCALE", co, scale=34 * scale)
    a = n.noise(q, 1.0, 5, .65, .4)
    b = n.noise(co, 7 * scale, 5, .7)
    c = n.mix(dark, light, n.ramp(a, .3, .7))
    c = n.mix(c, n.mix((.55, .52, .5), (1.35, 1.3, 1.2), tone), 1.0, "MULTIPLY") if not obj else c
    c = n.mix(c, (.31, .33, .24), n.math("MULTIPLY", n.ramp(b, .54, .66), lichen))
    c = n.mix(c, np.array(dark) * .5, n.ramp(n.noise(co, 15 * scale, 4, .7), .58, .72, 0, .7))
    n.out(n.principled(Base_Color=c, Roughness=.78, Specular_IOR_Level=.3, Normal=n.bump(a, .004, .8)))
    return m


def twig(B, r, p, d, L, rad, depth=2, straight=.22, n=None, kids=(3, 7)):
    """dry branch: straight pieces with small bends at the buds"""
    k = max(5, int(L / .10))
    P, q = [np.asarray(p, float)], unit(np.asarray(d, float))
    for i in range(k - 1):
        q = unit(q + r.normal(0, straight * .5, 3))
        P.append(P[-1] + q * L / (k - 1))
    P = np.array(P)
    m = max(8, int(L / .035))
    Q = np.stack([np.interp(np.linspace(0, k - 1, m), np.arange(k), P[:, a]) for a in range(3)], 1)
    Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
    R = rad * (1 - .72 * np.linspace(0, 1, m) ** 1.2) * (1 + .10 * r.normal(0, 1, m))
    B.tube(Q, R, 8 if rad > .012 else 6)
    if depth:
        for _ in range(int(r.integers(*kids))):
            i = int(r.uniform(.15, .97) * (m - 1))
            t = unit(Q[min(i + 1, m - 1)] - Q[max(i - 1, 0)])
            o = unit(np.cross(t, unit(r.normal(0, 1, 3))))
            a = r.uniform(.5, 1.0)
            twig(B, r, Q[i], unit(t * np.cos(a) + o * np.sin(a)), L * r.uniform(.22, .5), R[i] * r.uniform(.42, .7), depth - 1, straight * 1.1, None, kids)


def build(t, q="draft", seed=0):
    c = coll("stick")
    r = np.random.default_rng(500 + seed)
    d = data("stick")
    skin, n = material("stick_skin")
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    f = n.attr("f")
    a = n.noise(co, 9, 5, .7)
    k = n.mix((.075, .048, .026), (.235, .165, .090), n.ramp(f, -.35, .35))
    k = n.mix(k, (.20, .20, .115), n.ramp(a, .52, .66, 0, .6))
    k = n.mix(k, (.035, .022, .013), n.ramp(n.noise(co, 30, 4, .7), .58, .70, 0, .7))
    n.out(n.principled(Base_Color=k, Roughness=.55, Subsurface_Weight=.12, Subsurface_Radius=(.01, .006, .003), Subsurface_Scale=1.0, Normal=n.bump(n.noise(co, 90, 3, .6), .0015, .6)))
    mesh("STICK", d["V"], d["F"], skin, {"f": d["f"]}, True, c)
    B = Bag(1)
    for A in d["A"]:
        B.tube(A, np.linspace(.0052, .0018, 60) * (1 + .18 * (np.arange(60) % 5 == 0)), 6)
    B.done("ANTENNAE", bark("stick_ant", (.06, .038, .02), (.20, .14, .08), 0), c)
    eye, n = material("stick_eye")
    n.out(n.principled(Base_Color=(.10, .055, .02), Roughness=.12, Coat_Weight=1))
    B = Bag(1)
    for p in d["eyes"]:
        V, F = pebble(1, 10, (1, 1, 1), 0)
        B.add((V * .0125, F), p)
    B.done("EYES", eye, c)

    # the room: limewashed walls, floor boards under leaves
    wall = mats.plaster("stick_wall", (.52, .455, .345), (.26, .19, .11), .5, .9, None, .0025, True, .35)
    boards = mats.wood("stick_floor", (.055, .033, .018), (.21, .135, .075), .6, dust=.35, wear=.6)
    box_wall(c, wall, D_, seed, .05, "LRBC", .010, None, wall, wall)
    B = Bag(3)
    y = .01
    while y < D_ - .02:
        w = min(r.uniform(.13, .17), D_ - y)
        x = -X
        while x < X:
            L = min(r.uniform(.9, 2.2), X - x)
            B.box((x + L / 2, y + w / 2, -Z + .012 + r.normal(0, .0012)), (L - .004, w - .005, .022), .003)
            x += L
        y += w
    B.box((0, D_ - .012, -Z + .085), (2 * X, .022, .13), .004)
    B.box((X - .012, D_ / 2, -Z + .085), (.022, D_ - .1, .13), .004, grain=1)
    B.done("FLOOR_BOARDS", boards, c)
    dry = bark("twig_bark", (.060, .040, .025), (.215, .155, .095), .45)
    # branches from floor to ceiling, in bundles, some across; the middle in front of the animal stays open
    B = Bag(5 + seed)
    k = 0
    while k < 34:
        x, y = r.uniform(-X + .06, X - .06), r.uniform(.12, D_ - .08)
        rad = r.uniform(.012, .034)
        clear = (-1.45 < x < 1.25 and y < 1.62)                     # animal, desk
        if clear:
            continue
        lean = r.normal(0, .16, 2)
        twig(B, r, (x, y, -Z + .01), (lean[0], lean[1] * .5, 1), 2.36, rad, 2, .16, None, (4, 8))
        k += 1
    for x, y, a in ((-1.86, .30, .10), (1.80, .34, -.12), (1.45, .60, -.10), (-1.62, .55, .14)):   # in front at the sides
        twig(B, r, (x, y, -Z + .01), (a, .05, 1), 2.4, r.uniform(.02, .036), 2, .14, None, (5, 9))
    for i in range(12):                                              # hang from the ceiling
        x, y = r.uniform(-X + .1, X - .1), r.uniform(.2, D_ - .1)
        twig(B, r, (x, y, Z - .01), (r.normal(0, .5), r.normal(0, .3), -1), r.uniform(.4, .9), r.uniform(.008, .018), 2, .25)
    for i in range(16):                                              # lie on the floor
        x, y, a = r.uniform(-X + .2, X - .5), r.uniform(.12, D_ - .2), r.uniform(0, 6.28)
        twig(B, r, (x, y, -Z + .045), (np.cos(a), .4 * np.sin(a), .02), r.uniform(.3, .8), r.uniform(.006, .016), 1, .2)
    V = np.vstack(B.V)
    V[:, 0], V[:, 1], V[:, 2] = np.clip(V[:, 0], -X + .012, X - .012), np.clip(V[:, 1], .012, D_ - .012), np.clip(V[:, 2], -Z + .02, Z - .004)
    mesh("BRANCHES", V, np.vstack(B.F), dry, {"g": np.vstack(B.g), "tone": np.concatenate(B.t)}, True, c)
    # seat: a forked stump; desk: poles tied together
    B = Bag(7)
    B.tube(spline([(-1.06, 1.12, -Z), (-1.05, 1.13, -1.06), (-1.04, 1.12, -.935)], 14), np.linspace(.10, .085, 14) * (1 + .05 * r.normal(0, 1, 14)), 16)
    twig(B, r, (-1.10, 1.17, -1.02), (-.5, .25, .8), .42, .028, 1, .2)
    for i in range(17):
        y = .72 + .052 * i
        rr = r.uniform(.022, .027)
        x0, x1 = -.10 + r.uniform(-.05, .05), 1.22 + r.uniform(-.06, .06)
        B.tube(spline([(x0, y, DESK - rr), ((x0 + x1) / 2, y + r.normal(0, .004), DESK - rr + r.normal(0, .002)), (x1, y, DESK - rr)], 22), rr * (1 + .04 * r.normal(0, 1, 22)), 10)
    for x in (.02, 1.10):
        B.tube(spline([(x, .66, DESK - .075), (x, 1.62, DESK - .078)], 14), .028, 10)
        for y in (.76, 1.52):
            B.tube(spline([(x, y, DESK - .03), (x + r.normal(0, .02), y, -.8), (x + r.normal(0, .05), y + r.normal(0, .03), -Z)], 18), .030 * (1 + .05 * r.normal(0, 1, 18)), 12)
    B.tube(spline([(.0, 1.52, -1.02), (1.12, 1.53, -.62)], 14), .020, 9)
    B.done("DESK", bark("desk_bark", (.075, .050, .030), (.26, .185, .110), .3), c)
    birch, n = material("birch")
    g = n.attr("g", "Vector")
    a = n.noise(g, 5, 5, .65)
    k = n.mix((.42, .37, .30), (.66, .61, .52), n.ramp(a, .3, .7))
    len_ = n.ramp(n.noise(n.vec("MULTIPLY", g, (26, 3.6, 26)), 1.0, 3, .6), .60, .66)
    k = n.mix(k, (.045, .032, .024), len_)
    n.out(n.principled(Base_Color=k, Roughness=.6, Subsurface_Weight=.1, Subsurface_Radius=(.01, .008, .005), Subsurface_Scale=1, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", len_, .6), a), .002, .7)))
    L = laptop(c, (.50, 1.06, DESK), -56, birch, birch, dry, .60, 15, 54 + seed, t, "deep" if seed == 0 else None, wob=.006, power=11, top=.003)
    cut, n = material("twig_cut")
    g = n.attr("g", "Vector")
    x, y, z = n.sep(n.attr("p", "Vector"))
    rad = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", y, y)))
    ring = n.math("SINE", n.math("ADD", n.math("MULTIPLY", rad, 26), n.math("MULTIPLY", n.noise(g, 30, 2, .5), 3)))
    k = n.mix((.42, .29, .16), (.62, .47, .29), n.ramp(ring, -.6, .6))
    k = n.mix(k, (.075, .046, .026), n.ramp(rad, .86, .92))
    n.out(n.principled(Base_Color=k, Roughness=.6))
    B, pp = Bag(6), []
    for x, y, w, h in L.keys(4, 11, (-.44, .20)):
        V, F = lathe([(0, 0), (.97, 0), (1.0, .1), (1.0, .85), (.96, 1.0), (.5, 1.02), (0, 1.02)], 20)
        B.add((V * (w * .47, h * .46, .014), F), L.P((x, y, .029)), L.R @ rz(r.uniform(-6, 6)))
        pp.append(V)
    B.done("KEYS", cut, c, attrs={"p": np.vstack(pp)})
    B = Bag(8)
    V, F = slab(.17, .085, .008, 5, .003, 6)
    B.add((V, F), L.P((0, -L.D * .36 - .012, .029)), L.R)
    B.done("PAD", dry, c)
    L.shut()
    dolls(c, (.92, .80, DESK + .003), -8, 6, .16, (1, .10, 0), "stick", seed)
    leaves(c, r)
    # late sun, low and from the side; a little sky from the same window
    way = unit((.90, .30, -.27))
    mid = np.array([-X + .10, 1.02, .30])
    lamp(c, "late_sun", mid, 400, (1, .69, .40), (2.0, 1.7), "AREA", mid + way, spread=3.0)
    lamp(c, "stick_sky", (-X + .09, 1.0, .35), 26, (.80, .88, 1.0), (1.4, 1.3), "AREA", (.6, 1.2, -.3))
    return c


def leaves(c, r):
    """dry leaves on the floor, some still on the twigs"""
    m, n = material("dry_leaf")
    rnd = n.node("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
    k = n.curve(rnd, [(0, (.10, .050, .022)), (.4, (.21, .115, .045)), (.7, (.33, .20, .075)), (1, (.26, .20, .10))])
    s = n.node("ShaderNodeMixShader", {0: .3, 1: n.node("ShaderNodeBsdfDiffuse", {0: k}).outputs[0], 2: n.node("ShaderNodeBsdfTranslucent", {0: k}).outputs[0]})
    n.out(s)
    sh = []
    for i in range(7):
        u, v = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 7), indexing="ij")
        w = .30 * np.sin(np.pi * u ** .8) ** .9 + .004
        cu, tw = r.uniform(.3, 1.3), r.uniform(-.8, .8)
        P = np.stack([u, v * w, .25 * cu * (np.abs(v) * w) + .22 * r.uniform(-1, 1) * np.sin(np.pi * u) + .25 * tw * v * w * u], -1)
        I, K = np.meshgrid(np.arange(11), np.arange(6), indexing="ij")
        sh.append((P.reshape(-1, 3) - (.5, 0, 0), np.stack([I * 7 + K, (I + 1) * 7 + K, (I + 1) * 7 + K + 1, I * 7 + K + 1], -1).reshape(-1, 4)))
    pr = protos("dry_leaves", sh, m)
    n_ = 900
    P = np.stack([r.uniform(-X + .05, X - .05, n_), r.uniform(.05, D_ - .05, n_), -Z + .035 + .02 * r.random(n_)], 1)
    keep = vnoise(P * (1, 1, 0), 1.3, 5, 2) + .5 * (np.abs(P[:, 0]) / X) ** 2 > r.uniform(-.4, .5, n_)
    P = P[keep]
    scatter("LEAVES", P, rand_rot(r, len(P), 32), r.uniform(.05, .13, len(P)), r.integers(0, 7, len(P)), pr, c, {"tone": r.random(len(P))})
