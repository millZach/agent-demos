"""World 7: the meadow of seeds, under a ringed planet."""
import math
import numpy as np
import bpy
from kit import *
import things
from glide import glide

EYE, GATE = 2.5, (0.0, 16.8, 3.0)
FOLK = ((2.9, 12.4), (-2.8, 11.6), (-4.1, 12.6))            # where they stand


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); q = np.hypot(x, y); return fbm2(x, y, 55, 3, 3) * 9 * ss(14, 120, q) + fbm2(x, y, 12, 8, 2) * .5 * ss(3, 20, np.abs(x)) + 13 * ss(110, 380, q) * (.6 + .6 * fbm2(x, y, 90, 6, 2)) + .5 * ss(2, 10, np.abs(x))


def planet(g, d, way_, radius, sun, ring_tilt=(.30, -.52, .80)):
    """A pale banded world with rings, painted into the sky: a ball of angular radius `radius` degrees in the direction way_. -> (colour, cover)"""
    c = unit(way_); D = 1 / math.sin(math.radians(radius)); pole = unit(np.array(ring_tilt)); b = g.dot(d, (c * D).tolist()); h = b * b - (D * D - 1); hit = g.step(0, .012, h); t = b - g.m("SQRT", g.max(h, 0.0)); P = d * t - tuple(c * D); lat = g.dot(P, pole.tolist())
    wob = g.noise(P + g.noise3(P, 2.0, 3) * .3, 2.4, 6, .6); band = g.noise(g.xyz(lat * 7.0 + wob * .55, 0.0, 0.0), 1.6, 5, .65); col = g.ramp(band, [(.25, (.42, .09, .05)), (.40, (.72, .28, .10)), (.50, (.88, .58, .30)), (.60, (.58, .20, .30)), (.75, (.24, .13, .50))])
    s = unit(sun); lit = g.step(-.12, .75, g.dot(P, (unit(s * np.array([1, -.25, 1]) + np.array([0, -.55, .1]))).tolist())); col = g.scale(col, .05 + lit * .86)
    # rings: where the look crosses the plane of the equator
    dn = g.dot(d, pole.tolist()); tr = float(np.dot(c * D, pole)) / dn; Q = d * tr - tuple(c * D); rr = g.length(Q); infront = g.m("LESS_THAN", tr, t) ; ok = g.m("GREATER_THAN", tr, 0.0) * g.step(1.28, 1.34, rr) * g.step(2.30, 2.22, rr); lines_ = g.noise(g.xyz(rr * 9.0, 0, 0), 2.0, 6, .75); gap = 1.0 - g.step(.035, .015, g.abs(rr - 1.86)); dens = ok * gap * g.lin(.28, .62, lines_, .25, 1.0)
    shade = g.step(.96, 1.06, g.length(Q - g.scale(g.xyz(*s.tolist()), g.min(g.dot(Q, s.tolist()), 0.0)))); rc = g.scale(g.mix(lin("#fff0dc"), lin("#e6c3e0"), g.step(1.4, 2.2, rr)), .16 + .62 * shade); front = g.m("MAXIMUM", infront, 1.0 - hit); a_r = g.clamp(dens * 1.15) * front
    return g.mix(col, rc, a_r), g.max(hit, a_r)


def build(q="final"):
    W = World(7, "seeds", (-26, 10), (.40, .28, .66), (.95, .50, .16), .0018, start=20, reach=9, most=.90, eye=EYE); r = rng(7)
    W.key(12.0, (1.0, .74, .44), 3); W.key(.9, (.80, .78, 1.0), 90, name="skyfill", way=(.5, -.5, .8))
    from w5 import clouds

    def sky(g, d):
        up = g.clamp(d.z); c = g.ramp(up, [(0, (.92, .40, .12)), (.06, (.88, .36, .28)), (.16, (.46, .24, .60)), (.36, (.15, .18, .62)), (1, (.04, .08, .46))]); a, l = clouds(g, d, W.sun, .8, .60, 7.0, 7, .30); pc, pa = planet(g, d, (math.sin(.27), math.cos(.27), .085), 20, W.sun); hz = g.step(-.02, .30, d.z)
        c = g.mix(c, g.mix((.42, .16, .30), (1.0, .56, .30), l), a * g.step(.02, .2, d.z) * .60); c = g.mix(c, c * .10 + pc * .62, pa * (.62 + .36 * hz)); s = g.max(g.dot(d, W.sun.tolist()), 0.0); return c * .95 + g.scale(g.xyz(1.0, .52, .12), s ** 12 * .26 + s ** 70 * 1.2 + s ** 1200 * 14.0)
    W.dome(sky, fill=.6)
    ys = np.concatenate([np.linspace(-40, -6, 12), np.linspace(-5, 60, 84), np.geomspace(61, 385, 60)]); xs = np.concatenate([-np.geomspace(380, 26, 52), np.linspace(-25, 25, 70), np.geomspace(26, 380, 52)]); xx, yy = np.meshgrid(xs, ys); zz = ground(xx, yy); zz[np.hypot(xx, yy) > 398] = -20
    m, g, fin = W.mat("earth"); p = g.here(); fin(g.pbr(g.mix(lin("#6f7a3a"), lin("#c9a56a"), g.step(.4, .65, g.noise(p, .12, 5))), .9, g.bump(g.noise(p, 1.2, 6), .8, .4), Sheen_Weight=.6, Sheen_Tint=(1, .85, .6))); W.add(mesh(W.id + "_ground", np.stack([xx, yy, zz], -1).reshape(-1, 3), grid_faces(len(ys), len(xs)), m))

    # soft grass in waves
    gm, g, fin = W.mat("grass"); t, rr = g.attr("t"), g.attr("r"); a = g.attr("col", 0, True); wind = gust(g) ** 3.0; c = g.mix(a * .22, a, g.step(0, .6, t)); c = g.mix(c, g.mix(a, lin("#ffe08a"), .5), wind * g.step(.25, .9, t) * .36); c = g.mix(c, lin("#ffd890"), g.step(.6, 1.0, t) * .08) * (.75 + .5 * rr); fin(g.blend(g.pbr(c, .38, Sheen_Weight=.2), g.through(c * 1.5), .60))
    for i in range(4):
        v, f, u, a = things.tuft(50 + i, 46, 1.0, .34, 6, .0055, .85); W.part(mesh(f"{W.id}_tuft{i}", v, f, gm, u, a), "tufts")
    GR = np.array([lin("#4f9a2c"), lin("#86b834"), lin("#d8bb42"), lin("#5fa862"), lin("#dc7fa6")])

    def sow(name, x0, x1, y0, y1, st, h0, h1, cut=None):
        a, b = np.meshgrid(np.arange(x0, x1, st), np.arange(y0, y1, st)); a = (a + r.uniform(-.5, .5, a.shape) * st).ravel(); b = (b + r.uniform(-.5, .5, b.shape) * st).ravel(); k = np.abs(a) < 8 + (b + 6) * .95
        if cut: k &= cut(a, b)
        a, b = a[k], b[k]; n = len(a); z = ground(a, b); tone = np.clip((fbm2(a, b, 14, 77, 3) + .55) / 1.1 * 4 + r.normal(0, .35, n), 0, 3.99); i = tone.astype(int); u = (tone - i)[:, None]; c = GR[i] * (1 - u) + GR[i + 1] * u; cl = fbm2(a, b, 2.6 * (st / .34) ** .5, 61, 2); s = r.uniform(h0, h1, n) * np.clip(1.0 + 1.5 * cl, .45, 1.7); lean = np.stack([.25 + 0 * a, .12 + 0 * a, 1 + 0 * a], 1); low = np.where(np.abs(a) < 1.6, .75, 1)
        for x, y in FOLK: low = np.where((np.abs(a - x * (b / y).clip(0, 1)) < .9) & (b > y - 5) & (b < y + .8), .38, low)
        W.scatter(name, bpy.data.collections[W.id + "_tufts"], np.c_[a, b, z - .05], qmul(quat_from_axes(*[np.broadcast_to(e, (n, 3)) for e in np.eye(3)]), qmul(qaxis((-.3, 1, 0), np.full(n, .22)), qaxis((0, 0, 1), r.uniform(0, 6.28, n)))), np.c_[s, s, s * low], r.integers(0, 4, n), c, sway=((1, .25, 0), .25 * r.uniform(.7, 1.2, n), 4.0, -(a * .8 + b * .5) / 11 + r.normal(0, .025, n)))
    sow("grass0", -20, 20, -4, 40, .34, .75, 1.35); sow("grass1", -70, 70, -4, 120, 1.1, 1.6, 2.6, lambda a, b: ~((np.abs(a) < 20) & (b < 40))); sow("grass2", -330, 330, 20, 330, 4.2, 4.5, 7.5, lambda a, b: ~((np.abs(a) < 70) & (b < 120)) & (np.hypot(a, b) < 370))

    # what stands in the grass: tall grasses in seed, and flowers in drifts, lilac and yellow
    pm, g, fin = W.mat("husk"); t, rr = g.attr("t"), g.attr("r"); c = g.mix(lin("#b7a45a"), g.mix(lin("#ffe6ae"), lin("#e8b79a"), g.rand()), t) * (.8 + .4 * rr); fin(g.blend(g.pbr(c, .5, Sheen_Weight=.4), g.through(c * 1.7), .62))
    fm, g, fin = W.mat("flower"); t, rr, y_ = g.attr("t"), g.attr("r"), g.uv().y; a = g.attr("col", 0, True); pet = g.mix(g.mix(a, (1, 1, .95), .45), a, g.step(.0, .75, y_)) * (.85 + .3 * rr); c = g.mix(g.mix(lin("#6d9a3a"), lin("#ffb21c"), g.step(.2, .5, t)), pet, g.step(.6, .9, t)); fin(g.blend(g.pbr(c, .5, Sheen_Weight=.3), g.through(c * 1.7), .60))
    for i in range(3):
        v, f, u, a = things.panicle(70 + i, 1.0, (30, 38, 24)[i]); W.part(mesh(f"{W.id}_husk{i}", v, f, pm, u, a), "husks")
    for i, k in enumerate((dict(petals=11, cup=.25, narrow=.30), dict(petals=6, cup=.75, narrow=.62, size=.085), dict(petals=8, rows=2, cup=.45, narrow=.42), dict(petals=5, cup=.55, narrow=.75, size=.07))):
        v, f, u, a = things.flower(75 + i, h=(.92, .80, 1.0, .86)[i], **k); W.part(mesh(f"{W.id}_flower{i}", v, f, fm, u, a), "flowers")

    def clear_(a, b):                                       # not in front of those who greet us
        ok = np.ones(len(a), bool)
        for x, y in FOLK:
            q = (b / y).clip(0, 1); ok &= ~((np.abs(a - x * q) < .75) & (b > y - 4.5) & (b < y + .6))
        return ok

    def dot(name, group, n, y1, spread, h0, h1, kinds, cols, patch, cut, amp):
        b = -2.5 + (y1 + 2.5) * r.random(n) ** 1.5; a = r.uniform(-1, 1, n) * (spread + b * .85); k = fbm2(a, b, *patch, 2) + r.normal(0, .06, n) > cut; k &= (np.hypot(a, b) > 1.5) & clear_(a, b); a, b = a[k], b[k]; n = len(a); far = np.interp(b, [10, 60], [1, 1.9]); lee = qmul(qaxis((-.3, 1, 0), np.full(n, .16)), qaxis((0, 0, 1), r.uniform(0, 6.28, n))); s = r.uniform(h0, h1, n) * far
        c = np.array([lin(x) for x in cols])[r.integers(0, len(cols), n)]; W.scatter(name, bpy.data.collections[f"{W.id}_{group}"], np.c_[a, b, ground(a, b) - .04], lee, np.c_[s * 1.25, s * 1.25, s] if group == "flowers" else s, np.array(kinds)[r.integers(0, len(kinds), n)], c, sway=((1, .25, 0), amp * r.uniform(.8, 1.2, n), 4.0, -(a * .8 + b * .5) / 11 + r.normal(0, .025, n)))
    dot("husks", "husks", 7000, 80, 9, .95, 1.55, (0, 1, 2), ("#ffffff",), (7, 41), .04, .30)
    dot("lilac", "flowers", 9000, 75, 8, .80, 1.35, (0, 2, 3), ("#b48cf0", "#c9a2ff", "#9a7ae8", "#e3b4f4"), (9, 43), .06, .24); dot("yellow", "flowers", 9000, 75, 8, .75, 1.25, (0, 1, 2), ("#ffd21f", "#ffe356", "#ffb91a"), (8, 47), .0, .24); dot("white", "flowers", 2600, 60, 8, .75, 1.15, (0, 3), ("#fff8ee", "#ffe2ea"), (12, 49), -.02, .24)

    # seed heads like trees
    um, g, fin = W.mat("seed"); t = g.attr("t"); lo = g.uv().y; c = g.mix(lin("#fff6e8"), lin("#ffe9cf"), t); c = g.mix(lin("#c98a4a"), c, g.step(.0, .45, lo)); sh = g.blend(g.pbr((1, .97, .92), .5, Sheen_Weight=.4), g.through((1, .96, .9)), .55); sh = g.blend(g.blend(g.pbr(c, .5), g.through(c), .4), sh, g.step(.1, .5, lo)); fin(g.blend(sh, g.clear(), g.path("Is Shadow Ray") * .72))
    for i in range(3):
        v, f, u, a = things.umbrella(60 + i); W.part(mesh(f"{W.id}_umb{i}", v, f, um, u, a), "umb")
    n = 62; y = 3.5 + 170 * (np.arange(n) / n) ** 1.7 + r.uniform(-1, 1, n); sd = np.where(np.arange(n) % 2, 1, -1); x = sd * (4.4 + r.gamma(1.6, 3.4, n) + .10 * y); H = r.uniform(5.0, 9.5, n) * np.interp(np.abs(x), [4, 14], [.9, 1.2]); R = r.uniform(.62, .95, n) * np.interp(y, [0, 60], [1, 1.15]); P, Q, S_, I, SW = [], [], [], [], []; stems = []
    for i in range(n):
        z0 = float(ground(x[i], y[i])); b = np.array([r.uniform(-1.5, 1.5), r.uniform(-.9, .9)]); s = np.linspace(0, 1, 14); st = np.stack([x[i] + b[0] * s ** 2, y[i] + b[1] * s ** 2, z0 - .3 + (H[i] + .3) * s], 1); stems.append(tube(st, (.075 - .035 * s) * (H[i] / 7) ** .7, 9)[:2] + (None, {})); top = st[-1]
        k = 150 if y[i] < 45 else 90; o = np.arange(k) + .5; ph = np.arccos(1 - 2 * o / k * .97); th = math.pi * (1 + 5 ** .5) * o; d = np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), np.cos(ph)], 1); gone = r.random(k) < r.choice([.02, .05, .30, .5], p=[.45, .3, .15, .1]) * (.5 + d[:, 0] * .5); d = unit(d + r.normal(0, .035, d.shape))[~gone]
        size = R[i] * .92; P.append(top + d * (R[i] * .18 + size)); Q.append(frame(d, np.cross(d, [.3, .2, .93]))); S_.append(np.full(len(d), size)); I.append(r.integers(0, 3, len(d))); v, f = things.blob(12, 14); stems.append((v * R[i] * .20 * [1, 1, .85] + top, f, None, {}))
    m, g, fin = W.mat("stem"); p = g.here(); fin(g.blend(g.pbr(g.mix(lin("#c98f8a"), lin("#a8bf74"), g.step(.35, .65, g.noise(p * (1, 1, .3), .8, 4))) * (.75 + .5 * g.noise(p * (30, 30, .5), 1.0, 2)), .5, Sheen_Weight=.8), g.through(lin("#e6c39a")), .4)); W.add(mesh(W.id + "_stems", *join(stems)[:2], m)); P, Q, S_, I = map(np.concatenate, (P, Q, S_, I)); W.scatter("heads", bpy.data.collections[W.id + "_umb"], P, Q, S_, I, None, sway=((1, .3, 0), .05, 2.0, P[:, 1] / 13))
    # and by the thousand in the air
    n = 1500; y = r.uniform(-2, 130, n) ** 1.0; x = r.normal(0, 1, n) * (5 + y * .33); z = ground(x, y) + r.uniform(1.0, 14, n) + y * .13 * r.random(n); far = np.hypot(x, z - np.interp(y, [0, GATE[1]], [EYE, GATE[2]])) > np.where(y < 18, 1.7 + .1 * y, .5); x, y, z = x[far], y[far], z[far]; n = len(x)
    W.scatter("flying", bpy.data.collections[W.id + "_umb"], np.c_[x, y, z], qmul(qaxis((0, 0, 1), r.uniform(0, 6.28, n)), qaxis((1, 0, 0), r.normal(0, .28, n))), r.uniform(.6, 1.35, n), r.integers(0, 3, n), None, sway=((1, .4, 0), .20, 4.0, r.random(n)), bob=((.12, 0, .22), 2.0, y / 20 + r.normal(0, .1, n)), vel=np.c_[r.normal(.25, .1, n), r.normal(0, .1, n), r.uniform(.25, .7, n)])
    _gate(W, r); _greeters(W); W.lamp("face", (0, 4.0, EYE + 1.8), 260, (1, .90, .82), 1.8); import crowd; crowd.light(W, "warm", (3.5, 4.0, EYE + .4), 1700, (1, .80, .58), 2.0); crowd.light(W, "cool", (-5.0, 5.0, EYE + 3.0), 700, (.78, .80, 1.0), 2.0); return W.out(glide(GATE[1], EYE, GATE[2]), views=[((0, .3, EYE), (0, 3, 0)), ((-1, 1, EYE + 1), (16, 2, 0)), ((1, 2, EYE), (-20, 3, 0)), ((0, 5, EYE), (0, 4, 0)), ((0, 3, EYE + 3), (10, -10, 0)), ((-1, 6, EYE), (28, 10, 0)), ((1, 6, EYE - .3), (-34, 8, 0)), ((0, 2, EYE + .5), (24, 8, 0))])


def _greeters(W):
    import crowd, greet
    z = lambda x, y: float(ground(x, y)); W.greet = []; pale = dict(tone=(.62, .40, .28), hair=(.14, .07, .03))
    W.greet += crowd.add(W, "woman", (2.9, 12.4, z(2.9, 12.4)), 164, "lift", 1.0, cloth=((.80, .62, .92), (1, .95, .85)), seed=11, best=.36, skirt=1.0, child=dict(kind="jump", size=.50, cloth=((1, .72, .20), (1, .95, .8)), seed=12, **pale), **pale)
    W.greet += crowd.add(W, "man", (-2.8, 11.6, z(-2.8, 11.6)), 198, "jump", 1.06, cloth=((.92, .90, .84), (.55, .70, .40)), seed=13, best=.44, skirt=.1, curly=.6, tone=(.26, .14, .085), hair=(.012, .008, .006))
    W.greet += crowd.add(W, "girl", (-4.1, 12.6, z(-4.1, 12.6)), 192, "jump", .68, cloth=((.98, .50, .55), (1, .92, .8)), seed=14, best=.54, curly=1.0, tone=(.34, .19, .12))

    def ride(g, fr, f):                                     # a child that flies along with us for a while under its own parachute, slower than we do, and laughs down at us
        s = greet.since(7, fr); w = 2 * math.pi * s / (4 * clock.MUSIC); at = g["at"]; go = np.where(s < -2.5, 0.0, 4.6 * (np.clip(s, -2.5, 3) - .85)); z = greet.yaw(7, at[0], at[1], fr); look.keys(g["o"], "location", f, np.c_[at[0] + .22 * np.sin(w), at[1] + go, at[2] + .12 * np.sin(2 * w) + .05 * go]); look.keys(g["o"], "rotation_euler", f, np.c_[.10 * np.sin(w + .6), .16 * np.cos(w), z])
    b = crowd.add(W, "flier", (2.25, 13.6, EYE + 1.15), 168, "hang", .64, cloth=((.35, .55, .95), (1, .95, .8)), seed=15, best=.45, curly=.7, hang=ride, **pale); W.greet += b
    v, f, u, a = things.umbrella(77, 90, 7, .0030, .62, 4); o = mesh(W.id + "_riderseed", v * 3.1, f, bpy.data.materials[W.id + "_seed"], u, a, into=W.c); o.parent = b[0]["o"]; o.location = (0, .02, 1.98 + 3.1 * .62)


def _gate(W, r):
    """A great parachute seen from below, whose dish turns into the last golden petal."""
    v, f, u = disc(2.26); m, g, fin = W.mat("window", air=False); fin(W.portal(g)); o = W.add(mesh(W.id + "_gate", v, f, m)); o.location = GATE; W.gates.append(o)
    # rays of the dish: many fine hairs from the rim outward, like a seed's parachute round a golden eye
    parts = []; n = 230
    for i in range(n):
        w = 2 * math.pi * (i + r.uniform(-.4, .4)) / n; d = np.array([math.cos(w), 0, math.sin(w)]); s = np.linspace(0, 1, 9); l = r.uniform(1.7, 2.3); y = -.9 * s + .5 * s ** 2 + r.normal(0, .05) * s; p = d * (r.uniform(2.20, 2.34) + l * s)[:, None] + np.stack([0 * s, y, 0 * s], 1); a, b, c = tube(p, .0085 * (1 - .6 * s), 4); parts.append((a, b, np.c_[c[:, 0], np.full(len(a), .8)], dict(t=np.repeat(s, 4))))
        for j in range(6):
            q = r.uniform(.30, .97); e = np.array([np.interp(q, s, p[:, k]) for k in range(3)]); w2 = w + r.choice([-1, 1]) * r.uniform(.16, .42); e2 = e + np.array([math.cos(w2), r.normal(0, .3), math.sin(w2)]) * r.uniform(.16, .36); a, b, c = tube(np.stack([e, (e + e2) / 2, e2]), .0034, 3)
            b = b; parts.append((a, np.asarray(b), np.c_[c[:, 0], np.full(len(a), .8)], dict(t=np.full(len(a), .9))))
    v, f, u, a = join(parts); o = W.add(mesh(W.id + "_dish", v, f, bpy.data.materials[W.id + "_seed"], u, a)); o.location = GATE
    # the gold behind the opening lights its petals from within, and the grass in front once they are open
    o = W.lamp("heart", (GATE[0], GATE[1] - .02, GATE[2]), 150, (1.0, .50, .04), 3.6, "AREA"); o.rotation_euler = (math.radians(-90), 0, 0)
    # petals: soft gold leaves that lie shut over the eye and open outward
    m, g, fin = W.mat("petal"); q = g.uv(); vein = g.noise(g.xyz(q.x * 26.0, q.y * 1.6, 0.0), 1.0, 4); fine = g.noise(g.xyz(q.x * 90.0, q.y * 5.0, 1.0), 1.0, 3); edge = g.abs(q.x - .5) * 2.0; c = g.ramp(q.y + (vein - .5) * .16 + (edge - .5) * .08, [(0, (.72, .36, .01)), (.30, (.80, .52, .02)), (.62, (.84, .66, .06)), (.84, (.84, .62, .07)), (1, (.86, .44, .05))]); c = c * (.62 + .76 * fine) * (1.0 - .45 * edge ** 4.0); fin(g.plus(g.blend(g.pbr(c, .40, g.bump(vein * .6 + fine * .4, .45, .015), Sheen_Weight=.5), g.through(c * .95), .55), g.glow(g.scale(g.mix((1.0, .34, 0.0), (1.0, .46, .02), g.step(.25, .95, q.y)), (.35 + .9 * vein) * g.step(.0, 1.0, q.y) * (1.0 - .75 * edge ** 3.0)), .24)))
    U, V_ = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 61), indexing="ij"); wd = 1.12 * np.sin(np.clip(V_, 0, 1) ** .80 * math.pi * .90 + .16) ** .80 * (1 - .45 * ss(.80, 1.0, V_)); ruf = .030 * np.sin(V_ * 13 + 2.2 * np.sign(U)) * ss(.55, 1, np.abs(U)) + .012 * np.sin(U * 9) * ss(.75, 1, V_); pv = np.stack([U * wd * .98, V_ * 2.35 * (1 - .06 * U ** 2), .22 * np.sin(V_ * math.pi * .7) ** 2 - .15 * U ** 2 * wd + ruf - .02 * np.exp(-(U / .05) ** 2)], -1).reshape(-1, 3); me = mesh(W.id + "_petal", pv, grid_faces(41, 61), m, np.stack([U * .5 + .5, V_], -1).reshape(-1, 2)); W.petals = []
    for row in range(2):
        for i in range((8, 13)[row]):
            o = bpy.data.objects.new(f"{W.id}_petal{row}_{i:02d}", me.data); W.add(o); o["angle"] = 2 * math.pi * (i + .5 * row) / (8, 13)[row]; o["row"] = row; W.petals.append(o)
    turn(W, 0.0)


def petal_quat(o, k):
    w, row = o["angle"], o["row"]; c, s = math.cos(w), math.sin(w); e = clock.smoother(0, 1, min(1, max(0, k * 1.1))); tilt = 2.45 + .35 * e + .07 * math.sin(w * 5) if row else .42 + e * 1.95; sw = .12 if row else .35 * (1 - e); inward, tang, toward = np.array([-c, 0, -s]), np.array([-s, 0, c]), np.array([0, -1.0, 0]); d = inward * math.cos(sw) + tang * math.sin(sw); d2 = d * math.cos(tilt) + toward * math.sin(tilt); up = unit(toward * math.cos(tilt) - d * math.sin(tilt)); x = np.cross(d2, up); b = .34; up, x = up * math.cos(b) + x * math.sin(b), x * math.cos(b) - up * math.sin(b)
    return quat_from_axes(x[None], d2[None], up[None])[0]


def turn(W, k):
    for o in W.petals:
        w, row = o["angle"], o["row"]; o.rotation_mode = "QUATERNION"; o.location = (GATE[0] + math.cos(w) * 2.1, GATE[1] - .06 - .05 * row, GATE[2] + math.sin(w) * 2.1); g = .84 if row else .95; o.scale = (g, g, g); o.rotation_quaternion = petal_quat(o, k)


def animate(h, f0, f1):
    import crowd, greet
    W = h["W"]; crowd.keys(W, f0, f1); key_turn(W.petals, petal_quat, greet.opening(7, np.arange(f0 - 1, f1 + 2)), f0 - 1)


VIEWS = dict(a=((0, 0, 2.5), (0, 16.8, 3.3), 70), b=((0, 7, 2.6), (0, 16.8, 3.1), 70), c=((-1, 1, 4.4), (7, 20, 6.5), 70), d=((1, 4, 3), (-8, 16, 4), 60), g=((1.0, 8.0, 2.4), (2.9, 12.4, 1.9), 40), h=((-1, 7.6, 2.2), (-3.2, 11.8, 1.3), 36))
