"""engine, tender, coaches in real metres (x ahead, y left, z up, rail top 0), then everything baked onto the curve"""
from tl import *
def spokes(g, r, y0, t, red, steel, ns=14, weight=0.0):
    g.lathe([(r * .86, y0 - t / 2), (r * .86, y0 + t / 2), (r, y0 + t / 2), (r, y0 - t / 2), (r * .86, y0 - t / 2)], ax="y", m=steel, seg=40); g.lathe([(r + .035, y0 - np.sign(y0) * t * .5), (r + .035, y0 - np.sign(y0) * t * .72), (r * .9, y0 - np.sign(y0) * t * .72)], ax="y", m=steel, seg=40)
    g.lathe([(r * .74, y0 - t * .36), (r * .74, y0 + t * .36), (r * .87, y0 + t * .36), (r * .87, y0 - t * .36), (r * .74, y0 - t * .36)], ax="y", m=red, seg=40); g.lathe([(.001, y0 - t * .62), (r * .2, y0 - t * .62), (r * .22, y0), (r * .2, y0 + t * .62), (.001, y0 + t * .62)], ax="y", m=red, seg=16)
    a = np.arange(ns) * 2 * np.pi / ns; C = np.stack([np.sin(a) * r * .48, 0 * a + y0, np.cos(a) * r * .48], 1); g.boxes(C, (.055, t * .5, r * .62), Ry(a), .015, red)
    if weight: b = np.linspace(-.6, .6, 7) + np.pi + weight; g.boxes(np.stack([np.sin(b) * r * .64, 0 * b + y0, np.cos(b) * r * .64], 1), (r * .17, t * .72, r * .26), Ry(b), .01, red)
def axle(name, r, c, M, big=False):
    g = G(); g.lathe([(.001, -.8), (.07, -.8), (.07, .8), (.001, .8)], ax="y", m=1, seg=10)
    for sy, al in ((1, 0.0), (-1, np.pi / 2)):
        spokes(g, r, .755 * sy, .13, 0, 1, 15 if big else 9, (al if al else .0001) if big else 0.0)
        if big: g.lathe([(.001, .74 * sy), (.085, .74 * sy), (.085, 1.13 * sy), (.001, 1.13 * sy)], o=(np.sin(al) * RC, 0, np.cos(al) * RC), ax="y", m=1, seg=12)
    return g.obj(name, c, [M["red"], M["steel"]])
RB, RC, RS = .76, .33, .46                         # driver, crank, small wheel
def ring_rivets(g, x, r, n, m, size=.022, a0=0, a1=2 * np.pi, z=2.55): t = np.linspace(a0, a1, n, endpoint=False); g.boxes(np.stack([0 * t + x, np.sin(t) * r, z + np.cos(t) * r], 1), size * 2, Rx(-t), size * .8, m)
def snowcap(g, x0, x1, y0, y1, zf, th, m, nx=40, ny=14, seed=0):
    """a lying sheet of snow, thick in the middle, thin and wavy at the edge; zf(x, y) is what it lies on"""
    u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing="ij"); x = (x0 + x1) / 2 + u * (x1 - x0) / 2; y = (y0 + y1) / 2 + v * (y1 - y0) / 2; P = np.stack([x, y, 0 * x + seed * 9.1], -1)
    e = np.minimum(1, (1 - np.abs(u)) * 5) ** .5 * np.minimum(1, (1 - np.abs(v)) * 2.6) ** .5; w = vn(P, 1.5, seed, 3); x = x + (1 - e) * w * .12; y = y + (1 - e) * w * .10; g.grid(np.stack([x, y, zf(x, y) - .015 + th * e * (1 + .55 * w)], -1), m, True)
def engine(c, M):
    ks = ["black", "soot", "brass", "steel", "red", "snow", "needles_", "fire", "dark", "cream", "wood", "lens"]; m = {k: i for i, k in enumerate(ks)}; g = G(); K, B, T, R_ = m["black"], m["brass"], m["steel"], m["red"]; z0 = 2.55
    for y in (-.53, .53): g.box((-.2, y, 1.02), (10.6, .07, .62), K, b=.02)
    g.lathe([(.02, -2.7), (.86, -2.7), (.86, 1.0), (.81, 3.25), (.02, 3.25)], (0, 0, z0), "x", K, 48); g.lathe([(.86, 3.2), (.89, 3.2), (.89, 4.85), (.86, 4.9), (.80, 4.93)], (0, 0, z0), "x", m["soot"], 48)
    g.lathe([(.80, 4.92), (.74, 4.97), (.70, 4.98), (.66, 5.02), (.45, 5.11), (.2, 5.16), (.001, 5.17)], (0, 0, z0), "x", m["soot"], 40); g.lathe([(.70, 4.96), (.735, 4.99), (.735, 5.02), (.69, 5.02)], (0, 0, z0), "x", T, 40)
    for x, r in ((-2.4, .87), (-1.4, .87), (-.35, .87), (.7, .87), (1.7, .853), (2.6, .838), (3.18, .895)): g.lathe([(r - .02, x - .05), (r + .016, x - .045), (r + .016, x + .045), (r - .02, x + .05)], (0, 0, z0), "x", B if x > -2 else T, 48)
    ring_rivets(g, 3.36, .89, 46, m["soot"]); ring_rivets(g, 4.78, .89, 46, m["soot"]); ring_rivets(g, 4.95, .765, 30, m["soot"], .016)
    for z in (2.22, 2.88): g.box((5.10, .12, z), (.05, 1.15, .07), m["soot"], b=.015)                        # hinge straps
    g.tube([(5.18, 0, 2.55), (5.32, 0, 2.55)], .03, T); g.tube([(5.30, -.16, 2.42), (5.30, .16, 2.68)], .018, T)
    g.box((-3.25, 0, 2.28), (1.25, 1.75, 2.1), K, b=.28); g.boxes([(x, s * .885, z) for x in np.linspace(-3.7, -2.8, 6) for z in np.linspace(1.6, 2.9, 7) for s in (-1, 1)], .035, None, .012, K)
    # chimney, domes, safety valves, whistle
    g.lathe([(.44, 3.36), (.34, 3.46), (.27, 3.62), (.25, 3.9), (.27, 4.18)], (4.2, 0, 0), "z", m["soot"], 28); g.lathe([(.27, 4.16), (.335, 4.20), (.35, 4.27), (.32, 4.34), (.24, 4.33), (.22, 4.0)], (4.2, 0, 0), "z", B, 28)
    g.lathe([(.46, 3.32), (.38, 3.42), (.36, 3.70), (.33, 3.86), (.22, 3.98), (.001, 4.02)], (1.15, 0, 0), "z", B, 28); g.lathe([(.42, 3.32), (.33, 3.42), (.32, 3.62), (.26, 3.76), (.12, 3.82), (.10, 3.90), (.001, 3.91)], (2.75, 0, 0), "z", K, 24)
    for y in (-.13, .13): g.lathe([(.10, 3.3), (.08, 3.55), (.11, 3.6), (.10, 3.75), (.03, 3.8), (.001, 3.82)], (-1.2, y, 0), "z", B, 14)
    g.tube([(-2.1, .2, 3.35), (-2.1, .2, 3.62)], .025, B); g.lathe([(.001, 3.6), (.05, 3.6), (.05, 3.82), (.001, 3.86)], (-2.1, .2, 0), "z", B, 12)
    # running boards, rails, pipes
    for s in (-1, 1):
        g.box((.55, s * 1.13, 1.80), (8.4, .52, .05), K, b=.012); g.box((.55, s * 1.385, 1.73), (8.4, .03, .17), R_, b=.008); g.box((5.0, s * 1.13, 1.52), (.9, .52, .05), K, R=Ry(.62), b=.012)
        X = np.linspace(-3.4, 4.9, 24); g.tube(np.stack([X, 0 * X + s * .99, 0 * X + 3.02], 1), .022, B, 6); g.boxes([(x, s * .955, 3.0) for x in np.linspace(-3.2, 4.7, 8)], (.05, .12, .06), None, .015, B)
        P = np.array([(-3.5, .72, 2.95), (-1.6, .88, 2.86), (.4, .93, 2.62), (2.4, .90, 2.42), (3.6, .95, 2.3), (4.0, 1.05, 1.95), (3.95, 1.12, 1.62)]); u = np.linspace(0, 6, 40); g.tube(np.stack([np.interp(u, range(7), P[:, k]) * (s if k == 1 else 1) for k in range(3)], 1), .045, T if s < 0 else B, 8)
        g.tube([(-3.4, s * .97, 2.05), (0, s * 1.0, 2.05), (3.2, s * .97, 2.05)], .03, K, 6); g.boxes([(x, s * 1.0, 1.9) for x in (-2, -.4, 1.6, 3.0)], (.09, .30, .24), None, .02, K)
        g.lathe([(.001, 3.15), (.36, 3.15), (.42, 3.18), (.42, 3.25), (.37, 3.27), (.37, 4.35), (.42, 4.37), (.42, 4.44), (.36, 4.47), (.12, 4.52), (.001, 4.52)], (0, s * 1.16, 1.02), "x", K, 28); ring = np.arange(12) * np.pi / 6; g.boxes(np.stack([0 * ring + 4.47, s * 1.16 + np.sin(ring) * .34, 1.02 + np.cos(ring) * .34], 1), .05, None, .015, T); g.box((3.8, s * 1.0, 1.52), (.95, .5, .4), K, b=.05)
        for z in (.86, .66 + .52): g.box((2.55, s * 1.16, z), (1.3, .10, .055), T, b=.01)                    # slide bars
        g.box((5.45, s * .95, .82), (.10, .10, .5), K, b=.02); g.boxes([(-4.7, s * 1.33, z) for z in (.55, .95, 1.35)], (.5, .24, .04), None, .01, K); g.boxes([(-4.93, s * 1.4, .95), (-4.47, s * 1.4, .95)], (.03, .03, 1.0), None, .008, K)
        # injector and air pump
        g.lathe([(.001, 1.9), (.17, 1.9), (.17, 2.2), (.11, 2.24), (.11, 2.32), (.17, 2.36), (.17, 2.68), (.001, 2.72)], (2.05 if s < 0 else .9, s * 1.10, 0), "z", K, 16)
        # cab side: panels round a window
        g.box((-4.65, s * 1.42, 2.05), (1.9, .05, 1.12), K, b=.012); g.boxes([(-5.45, s * 1.42, 3.05), (-3.85, s * 1.42, 3.05), (-4.75, s * 1.42, 3.05)], [(.3, .05, .9), (.3, .05, .9), (.07, .05, .9)], None, .01, K); g.box((-4.65, s * 1.42, 3.57), (1.9, .05, .16), K, b=.01)
        for z, h in ((1.55, .02), (2.56, .02)): g.box((-4.65, s * 1.452, z), (1.8, .012, h), B, b=.003)
        for x in (-5.55, -3.76): g.box((x, s * 1.452, 2.06), (.02, .012, 1.0), B, b=.003)
        g.box((-4.65, s * 1.455, 2.05), (.62, .02, .24), B, b=.008); g.boxes([(-4.65 + d, s * 1.468, 2.05) for d in (-.18, -.06, .06, .18)], (.055, .012, .15), None, .004, K)
        g.tube([(-3.70, s * 1.46, 1.35), (-3.70, s * 1.46, 2.9)], .02, B, 6)
    g.box((-3.72, 0, 2.7), (.05, 2.8, 2.1), K, b=.01); g.box((-4.65, 0, 1.55), (1.95, 2.8, .06), m["wood"], b=.01); g.box((-3.78, 0, 2.05), (.03, .55, .38), m["fire"], b=.01); g.boxes([(-3.69, s * .98, 3.12) for s in (-1, 1)], (.02, .46, .5), None, .004, m["fire"])
    y = np.linspace(-1.58, 1.58, 26); x = np.array([-5.95, -5.9, -3.45, -3.40]); zr = lambda y: 3.62 + .42 * np.sqrt(np.clip(1 - (y / 1.72) ** 2, 0, 1)); Y, X = np.meshgrid(y, x); g.grid(np.stack([X, Y, zr(Y) + .02], -1), K); g.grid(np.stack([X, Y, zr(Y) - .04], -1), K, flip=True); snowcap(g, -5.85, -3.55, -1.35, 1.35, lambda x, y: zr(y) + .02, .20, m["snow"], 30, 20, 3)
    # driver and fireman, seen as shapes in the cab
    for x, y0, s in ((-4.55, -.98, 1.0), (-4.9, .55, .95)): g.ell((x, y0, 2.35), (.24, .27, .62), m["dark"], nz=.15); g.ell((x + .02, y0, 3.10), (.13, .12, .16), m["dark"]); g.ell((x + .03, y0, 3.2), (.19, .17, .08), m["dark"])
    # front: beam, buffers, coupling, marker lamps, number, wreath
    g.box((5.42, 0, 1.12), (.12, 2.75, .52), R_, b=.02); g.boxes([(5.49, y, z) for y in np.linspace(-1.25, 1.25, 12) for z in (.93, 1.31)], .04, None, .014, R_)
    for s in (-1, 1): g.lathe([(.17, 5.46), (.15, 5.62), (.10, 5.64), (.09, 5.90), (.10, 5.92), (.25, 5.93), (.26, 5.96), (.2, 5.99), (.001, 6.01)], (0, s * .88, 1.14), "x", T, 22); g.lathe([(.001, 5.35), (.11, 5.35), (.13, 5.55), (.14, 5.58), (.11, 5.58)], (0, s * 1.2, 1.58), "x", B, 16); g.ell((5.56, s * 1.2, 1.58), (.02, .10, .10), m["cream"])
    g.tube([(5.5, 0, 1.1), (5.72, 0, 1.08), (5.8, 0, .98), (5.74, 0, .88), (5.66, 0, .92)], .035, T); r_ = np.random.default_rng(2)
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False); rr = .50 + r_.normal(0, .045, 220); P = np.stack([5.24 + r_.normal(0, .035, 220), np.sin(a) * rr, 2.55 + np.cos(a) * rr], 1); g.boxes(P, np.stack([r_.uniform(.02, .04, 220), 0 * a + .055, r_.uniform(.16, .26, 220)], 1), Rx(-a + r_.normal(np.pi / 2, .75, 220)), .008, m["needles_"], r_.random(220))
    b = np.arange(9) * 2 * np.pi / 9 + .2; [g.ell((5.31, np.sin(q) * .5, 2.55 + np.cos(q) * .5), .045, R_ if i % 3 else B, seg=10, rings=6) for i, q in enumerate(b)]; [g.box((5.33, s * .13, 3.02), (.05, .24, .16), R_, R=Rx(np.array(s * .35)), b=.03) for s in (-1, 1)]; [g.box((5.33, s * .10, 2.82), (.03, .07, .34), R_, R=Rx(np.array(s * .28)), b=.01) for s in (-1, 1)]
    # headlamp
    g.box((4.98, 0, 3.52), (.42, .5, .08), K, b=.02); g.lathe([(.001, 4.62), (.20, 4.62), (.27, 4.70), (.27, 5.12), (.31, 5.13), (.32, 5.20), (.285, 5.21), (.26, 5.12), (.14, 4.95), (.001, 4.92)], (0, 0, 3.86), "x", B, 30); g.lathe([(.09, 4.1), (.06, 4.22), (.10, 4.25), (.001, 4.3)], (4.9, 0, 0), "z", B, 12)
    # snow plough: two curved shares and what sticks to them
    u, v = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 14), indexing="ij")
    for s in (-1, 1):
        X = 6.42 - 1.02 * u ** .9 - .42 * np.sin(v * 1.5) * (1 - .3 * u); Yy = s * (.02 + 1.42 * u + .10 * v * v * u); Z = .10 + 1.10 * v + .06 * u; g.grid(np.stack([X, Yy, Z], -1), R_, flip=s > 0); g.grid(np.stack([X - .05, Yy, Z], -1), K, flip=s < 0); q = vn(np.stack([X, Yy, Z], -1), 3.0, 5 + s, 3); th = np.clip(.75 - v + .5 * q, 0, .6) * .22 * np.minimum(1, (1 - u) * 6); g.grid(np.stack([X + th, Yy + s * th * .4, Z + .02], -1), m["snow"], flip=s > 0)
        g.box((5.3, s * .6, .75), (.7, .06, .08), K, R=Ry(np.array(.3)), b=.01)
    for s in (-1, 1): snowcap(g, -2.9, 4.6, s * 1.13 - .2, s * 1.13 + .2, lambda x, y: 0 * x + 1.825, .11, m["snow"], 60, 9, 7 + s)
    snowcap(g, -.9, .7, -.42, .42, lambda x, y: z0 + np.sqrt(.88 ** 2 - y ** 2), .07, m["snow"], 24, 10, 12)
    n = N("t lens"); lw = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=n("NewGeometry").outputs["Incoming"], i1=n("NewGeometry").outputs["Normal"]).outputs["Value"]; on = n("Value"); on.name = "ON"
    n.out(n("Emission", None, Color=(1.0, .80, .52), Strength=n.math("MULTIPLY", on.outputs[0], n.math("ADD", 9.0, n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", lw, 0.0), 60.0), 32.0))))); LAMP.append(on.outputs[0]); n.m.node_tree.animation_data_create()
    g.lathe([(.265, 5.14), (.18, 5.175), (.001, 5.19)], (0, 0, 3.86), "x", m["lens"], 30); q = N("t wreath"); tt = q("Attribute", dict(attribute_name="tone")).outputs["Fac"]; wr = q.out(q("BsdfPrincipled", None, Base_Color=q.ramp(tt, [(0, (.010, .035, .018)), (.8, (.035, .09, .04)), (.93, (.7, .75, .82))]), Roughness=.6))
    return g.obj("engine", c, [M["black"], M["soot"], M["brass"], M["steel"], M["red"], M["snow"], wr, M["fire"], M["dark"], M["cream"], M["wood"], n.m])
LAMP = []
def tender(c, M):
    g = G(); g.box((0, 0, 1.15), (6.1, 2.4, .25), 0, b=.03); g.box((0, 0, 2.05), (5.9, 2.7, 1.55), 0, b=.10)
    for s in (-1, 1):
        g.box((0, s * 1.40, 2.95), (5.9, .05, .42), 0, R=Rx(np.array(-s * .28)), b=.01); g.boxes([(x, s * 1.352, z) for x in np.linspace(-2.85, 2.85, 46) for z in (1.36, 2.74)], .03, None, .01, 0); g.boxes([(x, s * 1.352, z) for x in (-1.0, 1.0) for z in np.linspace(1.4, 2.7, 13)], .03, None, .01, 0)
        for z in (1.5, 2.62): g.box((0, s * 1.358, z), (5.4, .012, .025), 1, b=.003)
        for x in (-2.7, 2.7): g.box((x, s * 1.358, 2.06), (.025, .012, 1.14), 1, b=.003)
        g.box((0, s * 1.36, 2.06), (1.5, .015, .36), 1, b=.01); g.boxes([(-.6 + i * .2, s * 1.372, 2.06) for i in range(7)], (.09, .012, .22), None, .006, 4); g.tube([(-3.0, s * 1.2, 1.3), (-3.0, s * 1.2, 2.9)], .02, 1, 6)
        g.lathe([(.16, -3.05), (.09, -3.12), (.09, -3.32), (.25, -3.33), (.22, -3.38), (.001, -3.40)], (0, s * .88, 1.14), "x", 2, 18)
    r = np.random.default_rng(5); n = 520; x = r.uniform(-1.6, 2.7, n); y = r.uniform(-1.15, 1.15, n); z = 2.85 + .55 * (1 - (y / 1.35) ** 2) * S(-1.9, .4, x) + r.uniform(-.05, .10, n); g.boxes(np.stack([x, y, z], 1), r.uniform(.12, .34, (n, 3)), np.einsum("nij,njk->nik", Rz(r.uniform(0, 6, n)), Rx(r.uniform(0, 6, n))), .05, 4, r.random(n)); g.box((.5, 0, 2.85), (4.6, 2.3, .4), 4, b=.05)
    snowcap(g, -2.85, -.9, -1.2, 1.2, lambda x, y: 0 * x + 2.86, .22, 3, 24, 18, 21); snowcap(g, -.8, 1.6, -.9, .3, lambda x, y: 2.9 + .55 * (1 - (y / 1.35) ** 2) * S(-1.9, .4, x), .10, 3, 24, 14, 22)
    return g.obj("tender", c, [M["black"], M["brass"], M["steel"], M["snow"], M["coal"]])
def bogie(name, c, M, base=2.1):
    g = G()
    for s in (-1, 1):
        g.box((0, s * .98, .62), (base + .7, .09, .16), 0, b=.02); g.boxes([(x, s * 1.0, .50) for x in (-base / 2, base / 2)], (.30, .16, .32), None, .04, 0); g.boxes([(d, s * 1.02, .36 + i * .035) for i in range(5) for d in (0,)], [(1.0 - .16 * i, .10, .03) for i in range(5)], None, .006, 0); g.boxes([(x, s * 1.09, .50) for x in (-base / 2, base / 2)], (.16, .04, .16), None, .02, 1)
        g.boxes([(x * (base / 2 + .54), s * .76, .46) for x in (-1, 1)], (.08, .12, .3), None, .02, 0)
    g.box((0, 0, .72), (.5, 1.9, .2), 0, b=.03); return g.obj(name, c, [M["soot"], M["steel"]])
LC = 11.5
def coach(i, c, M, van=False):
    r = np.random.default_rng(40 + i); g = G(); body, br, dk, sn, cab, pan, cur, wool, cream, st = range(10); W = 1.42; H0, H1 = 1.10, 3.32; L = LC
    g.box((0, 0, 1.08), (L, 2.7, .16), dk, b=.03); g.boxes([(s * (L / 2 - .03), 0, 2.25) for s in (-1, 1)], (.06, 2.75, 2.3), None, .02, body); g.boxes([(s * (L / 2 + .16), 0, 2.15) for s in (-1, 1)], (.36, 1.15, 2.05), None, .06, dk)
    nw = 8 if not van else 3; ww = .92; pitch = (L - 1.9) / nw; wx = (np.arange(nw) - (nw - 1) / 2) * pitch; z0, z1 = 2.02, 2.92
    g.box((0, 0, 2.3), (L - .3, .04, 1.9), cab, b=.005)
    for s in (-1, 1):
        g.box((0, s * W, (H0 + z0) / 2), (L, .06, z0 - H0), body, b=.012, a=.5); g.box((0, s * W, (z1 + H1) / 2), (L, .06, H1 - z1), body, b=.012, a=.6); e = np.concatenate([[-L / 2], np.stack([wx - ww / 2, wx + ww / 2], 1).ravel(), [L / 2]]).reshape(-1, 2); g.boxes([((a + b) / 2, s * W, (z0 + z1) / 2) for a, b in e], [(b - a, .06, z1 - z0) for a, b in e], None, .012, body, .5)
        n4 = np.ones(nw); C = lambda dx, z: np.stack([wx + dx, n4 * s * (W + .035), n4 * z], 1)
        g.boxes(C(0, z0 - .02), (ww + .12, .04, .06), None, .012, br); g.boxes(C(0, z1 + .02), (ww + .12, .04, .05), None, .012, br); [g.boxes(C(d * ww / 2, (z0 + z1) / 2), (.05, .035, z1 - z0), None, .012, br) for d in (-1, 1)]; g.boxes(C(0, z1 - .22), (ww, .025, .025), None, .006, br)
        g.boxes(np.stack([wx, n4 * s * (W - .012), n4 * (z0 + z1) / 2], 1), (ww, .006, z1 - z0), None, .001, pan); g.boxes(C(0, z0 + .03), np.stack([n4 * ww * .96, n4 * .07, r.uniform(.04, .12, nw)], 1), None, .02, sn)
        for z, h in ((1.22, .02), (1.86, .022), (3.10, .022)): g.box((0, s * (W + .034), z), (L - .3, .012, h), cream, b=.003)
        px = np.linspace(-L / 2 + .15, L / 2 - .15, nw * 2 + 2); g.boxes(np.stack([px, 0 * px + s * (W + .034), 0 * px + 1.54], 1), (.018, .012, .62), None, .003, cream); g.boxes([(d * .9, s * (W + .036), 1.54) for d in (-2.2, 2.2)], (1.1, .014, .16), None, .004, br)
        for d in (-1, 1): g.box((d * (L / 2 - .42), s * (W + .036), 2.2), (.03, .02, 2.0), dk, b=.004); g.tube([(d * (L / 2 - .1), s * (W + .07), 1.5), (d * (L / 2 - .1), s * (W + .07), 2.5)], .018, br, 6); g.boxes([(d * (L / 2 - .4), s * 1.36, z) for z in (.62, .9)], (.7, .3, .04), None, .01, dk)
        g.tube([(-3.4, s * 1.2, 1.0), (-1.6, s * 1.2, .62), (1.6, s * 1.2, .62), (3.4, s * 1.2, 1.0)], .025, dk, 6); g.boxes([(-.9, s * 1.05, .74), (.8, s * 1.05, .74)], [(1.3, .5, .44), (1.0, .5, .40)], None, .03, dk)
        for k, x in enumerate(wx):                 # behind each window: curtains, a table lamp, somebody
            for d in (-1, 1): f = np.linspace(0, 1, 9); w = r.uniform(.14, .24); u, v = np.meshgrid(np.linspace(0, 1, 6), f); g.grid(np.stack([x + d * (ww / 2 - u * w * (1 - .45 * np.sin(v * np.pi) * (r.random() > .3))), s * (W - .10 + .025 * np.sin(u * 14)), z1 - v * (z1 - z0) * 1.05], -1), cur)
            if van: continue
            q = r.random()
            if q < .80:
                n = 1 + (r.random() < .45)
                for j in range(n):
                    dx = r.uniform(-.10, .10) + (j - (n - 1) / 2) * .44; y = s * r.uniform(.72, 1.02); h = r.uniform(-.10, .12); g.ell((x + dx, y, 2.06 + h), (.19, .17, .34), wool, nz=.12, seed=k * 7 + j, a=r.random()); g.ell((x + dx + .02, y, 2.52 + h), (.092, .10, .125), wool, seg=12, a=r.random())
                    if r.random() < .5: g.ell((x + dx + .02, y, 2.60 + h), (.17, .17, .045), wool); g.ell((x + dx + .02, y, 2.65 + h), (.10, .10, .09), wool)
            if q > .45: g.lathe([(.10, 2.16), (.16, 2.02)], (x + .30, s * .95, .06), "z", cab, 12); g.tube([(x + .30, s * .95, 1.9), (x + .30, s * .95, 2.1)], .015, br, 5)
    y = np.linspace(-1.56, 1.56, 40); zr = lambda y: H1 + .04 + .60 * np.sqrt(np.clip(1 - (np.abs(y) / 1.62) ** 2.3, 0, 1)); X, Y = np.meshgrid(np.array([-L / 2 - .14, -L / 2 - .1, 0, L / 2 + .1, L / 2 + .14]), y, indexing="ij"); g.grid(np.stack([X, Y, zr(Y)], -1), dk, flip=False); g.grid(np.stack([X, Y, zr(Y) - .05], -1), dk, flip=True); g.boxes([(0, s * 1.55, H1 + .03) for s in (-1, 1)], (L + .2, .04, .05), None, .01, br)
    Yc = np.linspace(-1, 1, 30); g.add(np.concatenate([np.stack([0 * Yc + s * (L / 2 + .02), Yc * 1.5, zr(Yc * 1.5) - .02], 1) for s in (-1, 1)] + [np.stack([0 * Yc + s * (L / 2 + .02), Yc * 1.5, 0 * Yc + H1 - .05], 1) for s in (-1, 1)]), np.concatenate([np.stack([np.arange(29) + k * 30, np.arange(29) + 1 + k * 30, np.arange(29) + 61 + k * 30, np.arange(29) + 60 + k * 30], 1) for k in (0, 1)]), body)
    snowcap(g, -L / 2 - .08, L / 2 + .08, -1.40, 1.40, lambda x, y: zr(y), .24, sn, 90, 26, 30 + i)
    for x in np.linspace(-4.4, 4.4, 5): g.lathe([(.09, 3.9), (.09, 4.22), (.17, 4.25), (.15, 4.34), (.001, 4.38)], (x, .0, 0), "z", dk, 14); g.ell((x, 0, 4.33), (.17, .17, .10), sn, half=True)
    ic = r.uniform(-L / 2, L / 2, 46)
    for x in ic: s = r.choice([-1, 1]); h = r.uniform(.08, .30); g.lathe([(.022, 0), (.014, -h * .5), (.001, -h)], (x, s * 1.555, H1 + .01), "z", 10, 6)
    for s in (-1, 1): [g.lathe([(.15, s * L / 2), (.09, s * (L / 2 + .08)), (.09, s * (L / 2 + .28)), (.23, s * (L / 2 + .29)), (.001, s * (L / 2 + .33))], (0, q * .88, 1.14), "x", st, 16) for q in (-1, 1)]
    return g.obj(f"coach {i}", c, [M["green" if van else "wine"], M["brass"], M["soot"], M["snow"], M["cabin"], M["pane"], M["curtain"], M["wool"], M["cream"], M["steel"], M["ice"]])
def run(c, M):
    """builds the train and bakes it. s of the engine origin = plough tip - 6.42 m"""
    F = np.arange(int(14.2 * 60), int(21.8 * 60) + 1); Fs = F[::3]; tf = front(F / 60); ts = front(Fs / 60); axB = axle("driver", RB, c, M, True); axS = axle("small wheel", RS, c, M); used = [0, 0]; out = {}
    def body(o, off, a, b, z=0.0):
        s = ts + (off - 6.42) * U; p, q = pos(s + a * U), pos(s - b * U); d = p - q; yaw = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); L = q + (p - q) * (b / (a + b)); L[:, 2] = ZR + z; o.rotation_mode = "XYZ"; bake(o, "location", Fs, L); bake(o, "rotation_euler", Fs, np.stack([.004 * np.sin(s * 95 + off), .003 * np.sin(s * 71 + off * 2), yaw], 1)); return s
    def wheel(par, x, r, src, k):
        o = src if used[k] == 0 else bpy.data.objects.new(src.name, src.data)
        if used[k]: c.objects.link(o)
        used[k] += 1; o.parent = par; o.location = (x * U, 0, r * U); o.rotation_mode = "XYZ"; bake(o, "rotation_euler", F, np.stack([0 * tf, tf / (r * U), 0 * tf], 1)); return o
    e = engine(c, M); body(e, 0, 3.6, 2.4); out["engine"] = e; DX = (1.35, -.55, -2.45)
    for x in DX: wheel(e, x, RB, axB, 0)
    fb = bogie("engine bogie", c, M, 1.7); fb.parent = e; fb.location = (4.15 * U, 0, 0); [wheel(e, x, RS, axS, 1) for x in (3.3, 5.0)]
    phi = tf / (RB * U)
    for s, al in ((1, 0.0), (-1, np.pi / 2)):
        g = G(); g.boxes([(-.0, 0, 0)], (3.8, .05, .13), None, .02, 0); [g.lathe([(.001, -.045), (.13, -.045), (.13, .045), (.001, .045)], (x, 0, 0), "y", 0, 18) for x in (-1.9, 0, 1.9)]; o = g.obj("coupling rod", c, [M["steel"]]); o.parent = e; px, pz = RC * np.sin(phi + al), RB + RC * np.cos(phi + al); bake(o, "location", F, np.stack([-.55 + px, 0 * px + s * .92, pz], 1) * U)
        L = 2.75; g = G(); g.box((L / 2, 0, 0), (L, .05, .12), 0, b=.02); [g.lathe([(.001, -.05), (.15, -.05), (.15, .05), (.001, .05)], (x, 0, 0), "y", 0, 18) for x in (0, L)]; o = g.obj("connecting rod", c, [M["steel"]]); o.parent = e; dz = 1.02 - pz; o.rotation_mode = "XYZ"; bake(o, "location", F, np.stack([-.55 + px, 0 * px + s * 1.06, pz], 1) * U); be = -np.arcsin(dz / L); bake(o, "rotation_euler", F, np.stack([0 * be, be, 0 * be], 1))
        g = G(); g.box((0, 0, 0), (.36, .16, .26), 0, b=.03); g.tube([(0, 0, 0), (1.35, 0, 0)], .05, 0, 10); o = g.obj("crosshead", c, [M["steel"]]); o.parent = e; bake(o, "location", F, np.stack([-.55 + px + L * np.cos(be), 0 * px + s * 1.16, 0 * px + 1.02], 1) * U)
    t = tender(c, M); OT = -9.05; body(t, OT, 1.7, 1.7); bodies = [(t, OT, 3.1)]
    def bogies(o, off, xs, base):
        for x in xs:
            b = bogie("bogie", c, M, base); s = ts + (off + x - 6.42) * U; b.rotation_mode = "XYZ"; bake(b, "location", Fs, pos(s)); bake(b, "rotation_euler", Fs, np.stack([0 * s, 0 * s, head(s)], 1)); w = [wheel(b, q * base / 2, RS, axS, 1) for q in (-1, 1)]; hid.append(([b] + w, off + x + 1.5))
    hid = [([e], 6.4), ([t], OT + 3.2)]; bogies(t, OT, (-1.6, 1.6), 1.6); off = OT - 3.45 - .45 - LC / 2
    for i in range(5): o = coach(i, c, M, van=(i == 0)); body(o, off, 3.9, 3.9); hid.append(([o], off + LC / 2 + .4)); bogies(o, off, (-3.9, 3.9), 2.1); off -= LC + .80
    for obs, tip in hid:                          # inside the mountain there is no room behind the glass: a car starts to exist when its nose reaches the portal
        t0 = float(birth(-.012 - (tip - 6.42) * U)); f0 = int(np.floor(t0 * 60))
        if f0 > 14.3 * 60:
            for o in obs:
                for f, v in ((0, True), (f0, False)): o.hide_render = v; o.keyframe_insert("hide_render", frame=f)
                o.hide_render = False
    return out
