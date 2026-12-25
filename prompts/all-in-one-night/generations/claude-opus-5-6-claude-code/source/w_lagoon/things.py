"""what stands on the sand and on stilts"""
from base import *
BULBS = [(1.0, .05, .03), (1.0, .42, .03), (.04, .75, .12), (.05, .22, 1.0), (1.0, .10, .45), (1.0, .72, .22)]
def bow(G, c, R=None, s=.12, col=RED):
    with G.push(R, c):
        for sg in (-1, 1):
            t = np.linspace(0, 2 * pi, 22); P = np.stack([sg * s * (1 - np.cos(t)) * .62, -s * .10 - s * .22 * np.sin(t / 2), s * .48 * np.sin(t) * (.4 + .6 * np.sin(t / 2))], -1); w_ = s * .24 * (.55 + .45 * np.sin(t / 2)); G.grid("cloth", np.stack([P + [0, k, 0] * w_[:, None] for k in (-1, -.33, .33, 1)], 1), col)
            t = np.linspace(0, 1, 9); P = np.stack([sg * s * (.15 + .75 * t), -s * .16 - .03 * np.sin(t * 5), -s * 1.25 * t], -1); d = np.array([.8, 0, sg * .35]); G.grid("cloth", np.stack([P + d * k * s * (.14 + .10 * t[:, None]) for k in (-1, -.3, .3, 1)], 1), col)
        G.blob("cloth", (0, -s * .22, 0), (s * .20, s * .17, s * .19), col, 8)
def gift(G, c, size, yaw, col, rib, R=None):
    with G.push(R if R is not None else Rz(yaw), c):
        a, b, h = size; G.box("cloth", (0, 0, h / 2), size, None, .012, col); G.box("shiny", (0, 0, h / 2), (a * .16, b + .012, h + .012), None, .003, rib); G.box("shiny", (0, 0, h / 2), (a + .012, b * .16, h + .012), None, .003, rib); bow(G, (0, 0, h + .05), Rx(-.9), min(a, b) * .42, rib)
def lantern(B, z=0.0, s=1.0, col=(1, .52, .16)):
    B.tube("metal", [(0, 0, z), (0, 0, z - .16 * s)], .010 * s, 5, (.35, .22, .08)); B.lathe("metal", [(.01, z - .15 * s), (.06 * s, z - .19 * s), (.125 * s, z - .27 * s), (.13 * s, z - .295 * s), (.08 * s, z - .295 * s)], 18, (.40, .26, .10)); B.lathe("metal", [(0, z - .64 * s), (.12 * s, z - .64 * s), (.12 * s, z - .59 * s), (.07 * s, z - .575 * s), (0, z - .575 * s)], 18, (.40, .26, .10)); [B.beam("metal", (.10 * s * np.cos(q), .10 * s * np.sin(q), z - .29 * s), (.10 * s * np.cos(q), .10 * s * np.sin(q), z - .59 * s), .014 * s, (.40, .26, .10)) for q in np.arange(4) * pi / 2 + .3]; B.lathe("glass", [(.075 * s, z - .30 * s), (.092 * s, z - .44 * s), (.075 * s, z - .585 * s)], 18); B.blob("bulb", (0, 0, z - .45 * s), (.034 * s, .034 * s, .070 * s), col, 8)
def strips(G, P0, U, D, n, L, W_, seed, col=(.34, .235, .115), lift=.05):
    """one row of thatch: n palm strips hanging from the line P0..P0+U in direction D"""
    r = np.random.default_rng(seed); u = np.sort(r.random(n))[:, None]; B = np.asarray(P0, float) + u * np.asarray(U, float) + r.normal(0, .010, (n, 3)); D = unit(np.asarray(D, float) + r.normal(0, .085, (n, 3))); N_ = unit(np.cross(U, D)); N_ = N_ * np.sign(N_[:, 2:] + 1e-9); B = B + N_ * r.uniform(.0, lift, (n, 1)); c = np.asarray(col) * r.uniform(.45, 1.55, (n, 1)) + np.array([.06, .05, .03]) * (r.random((n, 1)) < .25); leafs(G, "thatch", B, D, L * r.uniform(.75, 1.2, n), W_ * r.uniform(.7, 1.2, n), N_, L * .12 * r.random(n), c, .05, 5, .3)
def hut(G, lights):
    """palm hut on stilts. Own axes: x along the front, -y to the viewer, floor at z = 0"""
    r = np.random.default_rng(5); w, d, h = 3.3, 2.7, 1.95; pt = lambda x, y: (x, y)
    for x in (-w / 2 - .25, -.55, .95, w / 2 + .25):
        for y in (-d / 2 - 1.25, -d / 2, d / 2): b = np.array([x + r.normal() * .06, y + r.normal() * .05, -6.5]); G.tube("wood", curve([b, [x + r.normal() * .05, y, -2.6], [x, y, (.98 if y < -d / 2 - 1 else .02)]], 12), np.linspace(.105, .075, 12), 9, TIMB)
    for y in (-d / 2 - 1.2, -d / 2 + .1, d / 2 - .1): G.tube("wood", [(-w / 2 - .55, y, -.13), (0, y, -.15), (w / 2 + .55, y, -.13)], .062, 8, TIMB)
    for i, x in enumerate(np.arange(-w / 2 - .45, w / 2 + .5, .155)): G.boxes("wood", [[x, -.60 + r.normal() * .03, -.045 + r.normal() * .006]], [[.070, d / 2 + .75 + r.uniform(-.03, .05), .020]], Rz(r.normal() * .006), .006, np.array(GREYW) * r.uniform(.75, 1.25))
    # braces, ladder into the water
    for x, s in ((-w / 2 - .25, 1), (w / 2 + .25, -1)): G.tube("wood", [(x, -d / 2 - 1.25, -1.6), (x + s * 1.1, -d / 2 - 1.22, -.16)], .04, 7, TIMB); G.tube("wood", [(x, d / 2, -1.6), (x, d / 2 - 1.1, -.16)], .04, 7, TIMB)
    for x in (.10, .62): G.tube("wood", [(x, -d / 2 - 1.98, -2.7), (x, -d / 2 - 1.40, .55)], .034, 7, TIMB)
    for k in range(8): t = k / 8 + .03; G.tube("wood", [(.05, -d / 2 - 1.98 + .58 * t, -2.7 + 3.25 * t), (.67, -d / 2 - 1.98 + .58 * t, -2.7 + 3.25 * t)], .026, 6, TIMB)
    # woven walls with frame, door hole with warm light, window with a paper star
    WC = (.50, .37, .20); y = -d / 2; z0 = 0
    for x0, x1, a, b in ((-w / 2, -.62, 0, h), (.22, .70, 0, h), (1.38, w / 2, 0, h), (-.62, .22, 1.72, h), (.70, 1.38, 0, .75), (.70, 1.38, 1.45, h)): G.box("weave", ((x0 + x1) / 2, y, (a + b) / 2), (x1 - x0, .035, b - a), None, .004, WC)
    for x in (-w / 2, w / 2): G.box("weave", (x, 0, h / 2), (.035, d, h), None, .004, WC)
    G.box("weave", (0, d / 2, h / 2), (w, .035, h), None, .004, WC); G.box("pane", (.2, d / 2 - .10, h * .52), (w - .3, .01, h * .9), None, .001); [G.tube("wood", [(x, y - .03, 0), (x, y - .03, h)], .038, 7, TIMB) for x in (-w / 2, -.66, .26, .67, 1.41, w / 2)]; [G.tube("wood", [(a_, y - .04, z), (b_, y - .04, z)], .032, 7, TIMB) for a_, b_, z in ((-w / 2, w / 2, h - .03), (-.66, .26, 1.72), (.67, 1.41, .75), (.67, 1.41, 1.45))]
    G.box("cloth", (-.98 + .05, y - .07, .95), (.42, .03, 1.65), Rz(-.12), .01, (.50, .05, .045)); star_shape(G, "bulb", (1.04, y - .05, 1.12), .24, .10, .03, (0, -1, 0), (1.0, .34, .05), pi / 2)
    a = np.linspace(0, 2 * pi, 40, endpoint=False); q = r.uniform(0, 2 * pi, 240); c = np.stack([np.cos(q) * .23, 0 * q - .10, 1.28 + np.sin(q) * .23], -1) + [-1.24, y, .02]; leafs(G, "leaf", c, unit(np.stack([-np.sin(q), r.uniform(-.7, .1, 240), np.cos(q)], -1) + np.stack([np.cos(q), 0 * q, np.sin(q)], -1) * r.uniform(-.3, .8, (240, 1))), .15, .018, (0, -1, 0), .03, np.array([.05, .15, .03]) * r.uniform(.6, 1.4, (240, 1)), .0, 4); bow(G, (-1.24, y - .16, 1.10), None, .12); [G.blob("petal", (-1.24 + .23 * np.cos(k), y - .17, 1.30 + .23 * np.sin(k)), .035, (.9, .35, .05), 6) for k in (0.3, 1.4, 2.5, 3.5, 5.7)]
    # roof
    e, ov, rz = 1.55, .62, h + 1.55; X = w / 2 + ov
    for s in (-1, 1):
        Y = d / 2 + .75 if s > 0 else d / 2 + 1.42; run = np.array([0, s * Y, -(rz - h + .10 if s > 0 else rz - h + .42)]); lr = np.linalg.norm(run); m = 13
        G.add("thatch", np.array([[-X + .05, 0, rz - .05], [X - .05, 0, rz - .05], [X - .05, run[1] * .97, rz + run[2] * .97 - .06], [-X + .05, run[1] * .97, rz + run[2] * .97 - .06]]), [[0, 1, 2, 3] if s < 0 else [3, 2, 1, 0]], (.10, .07, .035))
        for k in range(m): t = (k + .15) / m; strips(G, np.array([-X, 0, rz]) + run * t, (2 * X, 0, 0), run, 330 if s < 0 else 170, .52, .030, 50 + k + 40 * (s > 0), lift=.07)
        for x in np.linspace(-X + .12, X - .12, 9): G.tube("wood", [(x, 0, rz - .10), (x, run[1] * .99, rz + run[2] * .99 - .10)], .030, 6, TIMB)
        G.tube("wood", [(-X, run[1] * .93, rz + run[2] * .93 - .16), (X, run[1] * .93, rz + run[2] * .93 - .16)], .045, 7, TIMB)
    for s in (-1, 1): strips(G, (-X, -.05 * s, rz + .08), (2 * X, 0, 0), (0, s * 1.0, -.55), 260, .46, .034, 90 + s, (.27, .18, .085), .05); [G.box("weave", (s * (w / 2 + .01), 0, h + .52 * (k + .5)), (.03, d * (1 - .33 * (k + .5)), .52), None, .004, WC) for k in range(3)]
    G.tube("wood", [(-X - .12, 0, rz + .13), (X + .12, 0, rz + .13)], .05, 8, TIMB)
    for x in (-w / 2 - .25, w / 2 + .25): G.tube("wood", [(x, -d / 2 - 1.25, .9), (x, -d / 2 - 1.22, h + .12)], .055, 8, TIMB)
    # rail with stockings
    ry = -d / 2 - 1.27
    for a_, b_ in ((-w / 2 - .25, -.02), (.75, w / 2 + .25)): [G.tube("wood", [(a_, ry, z), ((a_ + b_) / 2, ry, z - .015), (b_, ry, z)], .032, 7, TIMB) for z in (.92, .48)]; G.tube("wood", [(b_ if a_ < 0 else a_, ry, 0), (b_ if a_ < 0 else a_, ry, 1.0)], .045, 7, TIMB)
    for i, (x, c1) in enumerate(((-1.62, (.55, .03, .03)), (-1.22, (.04, .26, .10)), (-.80, (.80, .75, .66)), (-.40, (.55, .03, .03)), (1.25, (.05, .20, .42)))):
        c2 = (.86, .82, .74) if i != 2 else (.55, .03, .03); sw = r.normal() * .05; P = curve([[x, ry - .06, .88], [x + sw, ry - .07, .62], [x + sw, ry - .07, .46], [x + sw + .09, ry - .07, .40], [x + sw + .17, ry - .07, .41]], 16); V, F = polytube(P, np.interp(np.linspace(0, 1, 16), [0, .5, .72, .95, 1], [.072, .058, .070, .058, .02]), 12); V[:, 1] = ry - .07 + (V[:, 1] - ry + .07) * .62; k = np.repeat(np.arange(16), 12); G.add("cloth", V, F, np.where((k < 3)[:, None] | (k > 12)[:, None], c2, c1)); G.blob("fur", (x, ry - .06, .86), (.085, .062, .04), (.86, .83, .76), 8, .15, 3)
    # porch things: rolled mat, stool, basket of fruit, ukulele, sleeping cat
    G.tube("weave", [(-1.55, ry + .55, .10), (-1.0, ry + .62, .10)], .10, 14, (.62, .46, .22)); G.lathe
    with G.push(None, (1.35, ry + .50, .0)): G.lathe("weave", [(0, .02), (.18, .02), (.24, .16), (.25, .22), (.22, .22), (.20, .12), (0, .10)], 22, (.52, .36, .17)); [G.blob("shiny", (.11 * np.cos(k), .11 * np.sin(k), .21), (.062, .062, .058), c, 9) for k, c in ((0, (.75, .25, .02)), (1.6, (.75, .25, .02)), (3.0, (.60, .06, .02)), (4.4, (.62, .50, .04)))]
    with G.push(Rx(-.22) @ Ry(.10), (.52, y - .16, .02)): G.blob("wood", (0, 0, .16), (.155, .045, .16), (.42, .19, .06), 12); G.blob("wood", (0, 0, .36), (.115, .042, .12), (.42, .19, .06), 12); G.box("wood", (0, -.03, .62), (.045, .03, .42), None, .006, (.12, .06, .03)); G.box("wood", (0, -.02, .86), (.075, .03, .12), None, .008, (.40, .18, .06)); G.blob("wood", (0, -.042, .25), (.045, .008, .045), (.02, .015, .01), 10)
    with G.push(None, (-.72, ry + .42, .0)): G.blob("fur", (0, 0, .11), (.24, .16, .12), (.62, .34, .12), 12, .06, 2); G.blob("fur", (.20, -.06, .13), (.095, .085, .080), (.62, .34, .12), 9); [G.blob("fur", (.20 + k, -.05, .205), (.022, .014, .035), (.5, .25, .09), 5) for k in (-.045, .045)]; a = np.linspace(2.6, 5.4, 14); G.tube("fur", np.stack([.27 * np.cos(a), .20 * np.sin(a), .05 + 0 * a], -1), np.linspace(.035, .022, 14), 8, (.55, .29, .10))
    # coloured lights along the eaves
    Pz = rz - (rz - h + .42) * .955 - .10; Py = -(d / 2 + 1.42) * .955; q = np.linspace(-X, X, 15)
    for i in range(14): G.rope("rope", (q[i], Py, Pz), (q[i + 1], Py, Pz), .010, .07, 6, 4, (.05, .08, .04)); lights.append(((q[i] + q[i + 1]) / 2 * np.array([1, 0, 0]) + [0, Py - .01, Pz - .13], BULBS[i % 6]))
def jetty(G, r):
    """crooked jetty from the sand to deeper water; returns the posts' tops"""
    C = curve([[-3.7, -1.1, WL + .72], [-4.7, -2.8, WL + .66], [-4.5, -4.3, WL + .60], [-5.35, -5.9, WL + .66], [-5.1, -7.2, WL + .58]], 60); T = unit(np.gradient(C, axis=0)); tops = []; n = 58
    for i in range(1, 59):
        if i in (17, 40, 41): continue
        t = T[i]; R = np.stack([np.r_[t[1], -t[0], 0], t, [0, 0, 1.0]], 1) @ Rz(r.normal() * .055) @ Ry(r.normal() * .035); G.boxes("wood", [C[i] + [0, 0, r.normal() * .010]], [[.56 + r.uniform(-.05, .07), .064, .021]], R, .006, np.array(GREYW) * r.uniform(.62, 1.35))
    for s in (-1, 1): G.tube("wood", C + np.stack([T[:, 1], -T[:, 0], 0 * T[:, 0]], -1) * s * .40 - [0, 0, .075], .042, 7, TIMB)
    for i in (4, 14, 24, 33, 43, 52, 59):
        for s in (-1, 1):
            p = C[i] + np.array([T[i][1], -T[i][0], 0]) * s * .57; up = r.uniform(.12, .55) + (.55 if i == 59 or (i == 33 and s < 0) else 0); tp = p + [r.normal() * .05, r.normal() * .05, up]; bt = p + [r.normal() * .10, r.normal() * .10, 0]; bt[2] = float(land0(bt[0], bt[1])) - .4; Q = curve([bt, (bt + tp) / 2 + r.normal(0, .03, 3), tp], 16); G.tube("wood", Q, np.linspace(.095, .074, 16) * (1 + .06 * r.normal(size=16)), 10, TIMB); G.lathe; tops.append(tp)
            for _ in range(26): z = r.uniform(-1.7, -.02); q = r.uniform(0, 2 * pi); f = np.interp(WL + z, Q[:, 2], np.arange(16)); c = Q[int(f)] * (1 - f % 1) + Q[min(15, int(f) + 1)] * (f % 1); G.blob("shell", c + [np.cos(q) * .085, np.sin(q) * .085, 0], r.uniform(.018, .036), (.42, .38, .34) if r.random() < .6 else (.06, .06, .09), 5)
        if i in (14, 33, 52): a_, b_ = tops[-2], tops[-1]; G.tube("rope", np.stack([a_ + [.09 * np.cos(q), .09 * np.sin(q), -.10 - .012 * q] for q in np.linspace(0, 14, 40)]), .014, 5, (.42, .32, .18))
    e = C[59]; G.tube("rope", curve([tops[-1] - [0, 0, .12], tops[-1] + [.5, .2, -.62], tops[-1] + [.9, .3, -.95]], 14), .016, 5, (.45, .34, .19)); return C, tops
def snowman(G, p):
    with G.push(Rz(.18), p):
        G.blob("figure", (0, 0, .40), (.56, .54, .47), (.8, .7, .5), 30, .035, 2.4, 1); G.blob("figure", (.01, -.01, 1.02), (.40, .385, .35), (.8, .7, .5), 26, .035, 2.4, 2); G.blob("figure", (.0, -.03, 1.52), (.285, .28, .265), (.8, .7, .5), 24, .03, 2.4, 3)
        for x in (-.095, .095): G.blob("shiny", (x, -.285, 1.58), (.034, .022, .036), (.01, .008, .008), 8)
        G.lathe; V, F = polytube([(0, -.27, 1.50), (.01, -.40, 1.49), (.015, -.53, 1.475)], [.040, .026, .004], 10); G.add("shell", V, F, (.75, .26, .05)); a = np.linspace(-.95, .95, 7); [G.blob("shell", (.125 * np.sin(q), -.265 - .012 * np.cos(q), 1.435 - .05 * np.cos(q)), (.018, .012, .014), (.88, .80, .74), 6) for q in a]
        star_shape(G, "shell", (.0, -.40, 1.09), .165, .055, .05, (0, -1, .12), (.72, .16, .045), .3); [G.blob("shell", (0, -.52 - .02 * (z < .5), z), (.045, .022, .045), (.85, .62, .55), 8) for z in (.32, .56)]
        for s in (-1, 1): Q = curve([[s * .34, -.02, 1.10], [s * .62, -.08, 1.20 + .06 * s], [s * .86, -.12, 1.42 + .05 * s]], 10); G.tube("wood", Q, np.linspace(.024, .012, 10), 6, (.30, .22, .15)); [G.tube("wood", [Q[-1], Q[-1] + np.array([s * .11 * np.cos(b), -.02, .11 * np.sin(b)])], [.011, .005], 5, (.30, .22, .15)) for b in (.2, .9, 1.6)]
        a = np.linspace(0, 2 * pi, 30); G.tube("weed", np.stack([.265 * np.cos(a), -.015 + .265 * np.sin(a), 1.295 + .02 * np.sin(2 * a)], -1), .050, 8, (.035, .20, .05)); leafs(G, "leaf", np.array([[-.13, -.27, 1.28], [-.10, -.29, 1.27], [-.17, -.26, 1.28]]), np.array([[-.25, -.35, -1], [.05, -.42, -1], [-.5, -.30, -1.]]), .46, .042, (0, -1, 0), .02, np.array([[.035, .20, .05]] * 3), 0, 7)
        with G.push(Rx(-.06) @ Ry(.10), (0, -.03, 1.70)): a = np.linspace(0, 2 * pi, 26, endpoint=False); t = np.linspace(0, 1, 14); cx = .02 + .34 * t ** 2.0; cz = .03 + .40 * t - .30 * t ** 2.4; rr = .245 * (1 - t) ** .85 + .018; P = np.stack([cx + np.outer(np.cos(a), rr), np.outer(np.sin(a), rr) * 1.0, cz + np.outer(np.cos(a), -rr * .55 * t) + .012 * np.sin(np.outer(a * 3, t * 5))], -1); G.grid("cloth", P, (.56, .020, .018), close=True); b = np.linspace(0, 2 * pi, 40); G.tube("fur", np.stack([.245 * np.cos(b), .245 * np.sin(b), .035 + .008 * np.sin(b * 5)], -1), .058, 12, (.90, .87, .80)); G.blob("fur", (.37, 0, .10), .078, (.90, .87, .80), 12, .12, 3)
def hull(G, L=6.3):
    """outrigger canoe, bow at +x, water line at z = 0"""
    t = np.linspace(-1, 1, 60); a = np.linspace(0, pi, 19); w = .315 * (1 - np.abs(t) ** 2.6) ** .72 + .012; keel = -.24 + .62 * np.abs(t) ** 4.2 + .10 * np.clip(t, 0, 1) ** 6; top = .30 + .42 * np.abs(t) ** 3.4 + .20 * np.clip(t, 0, 1) ** 5; x = t * L / 2 * (1 + .03 * np.abs(t) ** 4)
    def skin(o_, z_off=0.0): yv = np.outer(w - o_, np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .62); zz = top[:, None] + (keel + o_ - top)[:, None] * np.sin(a)[None] ** .85; return np.stack([np.broadcast_to(x[:, None], yv.shape), yv, zz + z_off], -1)
    Q = skin(0); hh = (Q[..., 2] - keel[:, None]) / (top - keel)[:, None]; c = np.where((hh > .80)[..., None], (.66, .055, .030), np.where((hh > .67)[..., None], (.86, .80, .66), (.020, .30, .34))); zig = (np.abs((x[:, None] * 2.6) % 1 - .5) * .22 + .67 > hh) & (hh > .67); c = np.where((zig & (hh < .80))[..., None], (.92, .52, .06), c); G.grid("paint", Q[:, ::-1], c[:, ::-1].reshape(-1, 3)); G.grid("wood", skin(.028), (.34, .20, .10))
    for s in (-1, 1): G.tube("wood", np.stack([x, s * (w - .012), top + .012], -1), .026, 7, (.36, .20, .09))
    for u in (-.55, -.12, .30): i = int((u + 1) / 2 * 59); G.box("wood", (x[i], 0, top[i] - .07), (.22, 2 * w[i] - .03, .030), None, .008, (.42, .27, .14))
    for s in (0, 59): G.blob("wood", (x[s] * .995, 0, top[s] + .02), (.10, .035, .09), (.30, .16, .07), 8)
    # cross spars and float on the viewer's side
    for u in (-.42, .22): i = int((u + 1) / 2 * 59); P = curve([[x[i], w[i] + .16, top[i] + .05], [x[i], -.05, top[i] + .09], [x[i], -1.0, top[i] + .12], [x[i], -1.62, .20], [x[i], -1.75, .02]], 22); G.tube("wood", P, np.linspace(.046, .034, 22), 8, (.40, .25, .12)); [G.tube("rope", np.stack([x[i] + .045 * np.sin(q), 0 * q + yy + .012 * q / 6, zz + .07 * np.cos(q)], -1), .010, 4, (.66, .55, .36)) for yy, zz in ((-w[i] + .02, top[i] + .05), (w[i] - .10, top[i] + .05), (-1.76, .02)) for q in [np.linspace(0, 26, 60)]]
    f = np.linspace(-1, 1, 30); G.tube("paint", np.stack([f * 1.75 - .30, 0 * f - 1.76, -.045 + .20 * np.abs(f) ** 4], -1), .085 * (1 - np.abs(f) ** 5) ** .5 + .006, 12, (.86, .80, .66)); return x, w, top
def canoe(G, r):
    x, w, top = hull(G); zi = lambda q: float(np.interp(q, x, top))
    for i, (px, py, sz, yw, c, rb) in enumerate(((2.35, .0, (.30, .30, .26), .2, (.55, .03, .03), (.85, .70, .30)), (1.98, .02, (.40, .36, .30), -.1, (.03, .24, .12), (.82, .06, .05)), (1.55, -.02, (.34, .32, .40), .25, (.86, .80, .70), (.62, .03, .03)), (1.18, .03, (.36, .30, .22), -.2, (.07, .16, .42), (.86, .82, .74)), (1.98, .03, (.27, .24, .22), .5, (.82, .52, .10), (.55, .03, .03)), (1.20, .02, (.24, .22, .20), .3, (.55, .05, .22), (.88, .82, .70)))): gift(G, (px, py, (.10 if i < 4 else [0, 0, 0, 0, .50, .39][i]) + (.12 if px > 2.2 else 0)), tuple(1.32 * q_ for q_ in sz), yw, c, rb)
    # paddles, coiled rope, garland of flowers round the bow
    for s, yw in ((-.09, .03), (.10, -.04)): 
        with G.push(Rz(yw) @ Ry(-.07), (-1.0, s, .30)): G.tube("wood", [(-1.0, 0, 0), (.45, 0, 0)], .020, 7, (.44, .27, .12)); G.blob("wood", (.78, 0, 0), (.36, .012, .095), (.44, .27, .12), 12)
    a = np.linspace(0, 2 * pi, 46); xb = 2.72; wb, tb = float(np.interp(xb, x, w)), zi(xb); q = np.stack([xb + .05 * np.sin(a * 3), (wb + .035) * np.cos(a) * 1.05, tb - .20 + (.26) * np.sin(a)], -1); G.tube("leaf", q, .018, 5, (.04, .13, .03))
    for i in range(46): D = unit(np.array([[np.cos(k), np.cos(a[i]) + np.sin(k) * .5, np.sin(a[i]) + .3 * np.sin(k)] for k in np.arange(5) * 1.2566])); leafs(G, "petal", np.repeat(q[i][None], 5, 0), D, .060, .024, (1, 0, .2), .0, np.tile([(.90, .86, .74), (.82, .10, .22), (.88, .46, .06)][i % 3], (5, 1)), 0, 4)
    G.tube("wood", [(-2.55, 0, zi(-2.55) - .1), (-2.62, 0, zi(-2.55) + 1.15)], [.020, .012], 6, (.40, .25, .12)); return zi
def board(G, p):
    """surfboard stuck in the sand with a bow"""
    with G.push(Rz(-.30) @ Ry(.10) @ Rx(-.07), p):
        t = np.linspace(0, 1, 40); w = .275 * np.sin(np.clip(t * .97 + .015, 0, 1) * pi) ** .55 * (1 - .10 * t); a = np.linspace(0, 2 * pi, 20, endpoint=False); P = np.stack([np.outer(np.cos(a), w), np.outer(np.sin(a), .036 * np.sin(np.clip(t + .02, .02, .98) * pi) ** .5) - .16 * np.clip(t - .55, 0, 1)[None] ** 2, np.broadcast_to(t * 2.55 - .32, (20, 40))], -1); u = P[..., 0] / (w + 1e-6); st = np.abs(P[..., 0]); c = np.where((st < .014)[..., None], (.25, .12, .05), np.where(((st > .075) & (st < .135))[..., None], (.03, .42, .44), (.90, .84, .70))); c = np.where(((t > .74) & (t < .80))[None, :, None], (.85, .22, .05), c); G.grid("shiny", P, c.reshape(-1, 3), close=True); zb = 1.18; k = np.interp((zb + .32) / 2.55, t, w); G.box("cloth", (0, 0, zb), (2 * k + .015, .085, .105), None, .02, RED); bow(G, (0, -.055, zb), None, .23)
def crab(B):
    """hermit of the feast: a crab that carries a red ball. Body middle at the origin, faces the viewer"""
    c = (.62, .13, .035); B.blob("shiny", (0, 0, .13), (.17, .115, .070), c, 14, .05, 3); [B.tube("shiny", [(x, -.10, .17), (x * 1.2, -.12, .235)], .012, 5, c) for x in (-.05, .05)]; [B.blob("shiny", (x * 1.2, -.12, .245), .020, (.01, .01, .01), 7) for x in (-.05, .05)]
    for s in (-1, 1): P = np.array([[s * .15, -.06, .14], [s * .27, -.10, .20], [s * .22, -.10, .33]]); B.tube("shiny", curve(P, 9), np.linspace(.030, .036, 9), 8, c); B.blob("shiny", (s * .165, -.10, .365), (.062, .040, .050), c, 9)
    B.blob("bauble", (0, -.09, .47), .115, (.75, .015, .02), 18); B.lathe; B.tube("metal", [(0, -.09, .575), (0, -.09, .62)], .026, 8, (.75, .55, .2))
def legs(B, s, ph):
    for i in range(4): y = -.06 + i * .05; up = .05 if (i + ph) % 2 else 0; B.tube("shiny", curve([[s * .14, y, .12], [s * .27, y * 1.7 - .01, .20 + up], [s * .36, y * 2.2, .03 + up]], 9), np.linspace(.022, .007, 9), 6, (.55, .11, .03))
def gull(G, c, a, s=1.15):
    with G.push(Rz(a), c):
        G.push(np.eye(3) * s); G.blob("feather", (0, 0, .20), (.115, .24, .115), (.86, .86, .84), 14, .03, 2); G.blob("feather", (0, -.035, .235), (.125, .225, .10), (.46, .49, .53), 14, .03, 2); G.blob("feather", (0, .20, .345), (.068, .082, .072), (.88, .88, .86), 12); V, F = polytube([(0, .15, .26), (0, .19, .32)], [.075, .062], 10); G.add("feather", V, F, (.88, .88, .86)); V, F = polytube([(0, .27, .34), (0, .33, .333), (0, .365, .315)], [.021, .016, .004], 8); G.add("shiny", V, F, (.85, .48, .03))
        for x in (-.045, .045): G.blob("shiny", (x * 1.32, .235, .362), .011, (.01, .01, .01), 6); G.tube("shiny", [(x, 0, .11), (x, .01, 0), (x, .055, .004)], .010, 5, (.75, .42, .05))
        [G.blob("feather", (sx * .040, -.26, .205), (.022, .14, .020), (.03, .03, .035), 8) for sx in (-1, 1)]; G.blob("feather", (0, -.28, .19), (.045, .10, .016), (.86, .86, .84), 8); G.st.pop()
def bottle(B):
    """a letter in a bottle, lying on its side along x"""
    t = np.array([[0, -.17], [.062, -.17], [.070, -.15], [.070, .03], [.058, .075], [.026, .12], [.024, .19], [.030, .195], [.030, .215], [.020, .215]]); 
    with B.push(Ry(pi / 2)): B.lathe("glass", t, 20); B.lathe("wood", [(0, .17), (.020, .17), (.021, .235), (0, .235)], 12, (.45, .28, .14)); B.lathe("cloth", [(0, -.13), (.032, -.13), (.032, .05), (0, .05)], 14, (.88, .78, .56)); B.lathe("cloth", [(.034, -.055), (.036, -.05), (.036, -.03), (.034, -.025)], 14, RED)
