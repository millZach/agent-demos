import sys, time; sys.path.insert(0, "/root/work/christmas/w_harbour"); from parts import *; import parts, mats
t0 = time.time(); s = clean(); W = coll("WORLD"); FX = W; org = bpy.data.objects.new("H origin", None); W.objects.link(org); M = mats.make(org); mt = {k: v for k, v in M.items() if k[0] != "_"}; G = Geo()
say = lambda *a: print(round(time.time() - t0, 1), *a, flush=True)
# ---- land ----
SX = np.array([-34, -22, -12, -2, 5, 11, 20, 34.0]); SY = np.array([-9.5, -8.5, -6.0, -.5, 5, 13, 21, 32.0]); shore = lambda x: np.interp(x, SX, SY) + 1.6 * (noise(np.asarray(x) * .35, 0 * np.asarray(x) + 3, 4) - .5)
LH = np.array([14.2, -4.5]); LHZ = WL + 4.7
pads = []                                                             # x, y, half w, half d, yaw, z: flat places for the houses
def land0(x, y):
    d = y - shore(x); up_ = 1.7 * sm(-.3, 1.7, d) + .60 * np.maximum(d, 0) + 1.5 * (fbm(x * .16, y * .16, 4, 21) - .5) * sm(0, 5, d); dn = -np.minimum(-d * .95, 8.3 + 2.4 * sm(4, 18, -d)) + .9 * (fbm(x * .3, y * .3, 4, 31) - .5) * sm(0, 4, -d); h = WL + np.where(d > 0, up_, dn)
    r = np.hypot((x - LH[0]) / 1.25, y - LH[1]); q = fbm(x * .38 + 3, y * .38, 5, 41); isl = LHZ + .2 - 9.8 * np.clip((r - 2.9 - 2.3 * q) / 6.5, 0, 4) ** .8 - .8 * (1 - q); return np.maximum(h, np.where(r < 22, isl, -99))
def land(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); h = land0(x, y)
    for px, py, w, d, a, z in pads: c, s_ = np.cos(a), np.sin(a); u = np.abs((x - px) * c + (y - py) * s_) - w; v = np.abs(-(x - px) * s_ + (y - py) * c) - d; k = 1 - sm(.1, 1.9, np.maximum(u, v)); h = h * (1 - k) + z * k + .42 * np.exp(-((np.maximum(u, v) - .75) / .42) ** 2) * sm(.30, .75, noise(x * .55 + py, y * .55, 77))
    return h + .10 * (fbm(x * 1.1, y * 1.1, 4, 61) - .5)
def surf(name, zf, keep, step, zb=None):
    """height field whose rim is pulled in until it lies on the glass"""
    g = np.arange(-RG, RG + step, step); X, Y = np.meshgrid(g, g, indexing="ij"); Z = zf(X, Y); out_ = X * X + Y * Y + Z * Z > RG * RG; lo = np.zeros(out_.sum()); hi = np.ones(out_.sum()); zb = zb or zf; xo, yo = X[out_], Y[out_]
    for _ in range(11): m = (lo + hi) / 2; b = (xo * m) ** 2 + (yo * m) ** 2 + zb(xo * m, yo * m) ** 2 > RG * RG; hi = np.where(b, m, hi); lo = np.where(b, lo, m)
    near = np.hypot(xo, yo) * (1 - lo) < step * 3; X[out_] *= lo; Y[out_] *= lo; Z[out_] = zf(X[out_], Y[out_]); k = np.ones(X.shape, bool); t = k[out_]; t[~near] = False; k[out_] = t; k &= keep(X, Y, Z); return X, Y, Z, k
# houses on the slope: x, y, yaw(deg), w, d, h, slope, colour, options
HL = [(-20.5, 1.2, -8, 6.4, 5.4, 2.7, .95, OCHRE, dict(dorm=(0,), chim=(.45,), seed=2)), (-12.2, 3.0, 4, 7.2, 5.6, 4.6, .80, RED, dict(floors=2, chim=(-.4,), balcony=True, seed=3)), (-4.0, 6.2, 82, 6.6, 5.2, 4.7, 1.0, WHITE, dict(floors=2, chim=(.1,), seed=4, trim=(.10, .17, .24), dcol=BLUE)), (3.6, 9.6, 12, 6.2, 5.0, 2.7, .9, GREYW, dict(chim=(.4,), dorm=(-.25,), seed=5, mat="wood")),
      (-20.8, 9.2, -84, 5.8, 5.0, 2.9, 1.05, BLUE, dict(chim=(-.2,), seed=6, bare=((-1.2, 2.3, 1.5), (-2.0, 1.2, .9)))), (-13.8, 11.2, -4, 6.6, 5.2, 2.7, .95, CREAM, dict(dorm=(-.4, .4), chim=(0,), seed=7, trim=(.16, .06, .03), dcol=RED)), (-6.0, 14.0, 10, 5.6, 4.8, 2.6, .9, RED, dict(chim=(.5,), seed=8, bare=((-1.5, -2.3, 2.1), (-1.0, -1.2, 1.5)))), (1.6, 17.0, -80, 5.0, 4.4, 2.6, 1.0, GREEN, dict(chim=(.3,), seed=9)), (9.9, 14.2, -76, 5.4, 4.6, 2.5, .95, (.33, .06, .03), dict(chim=(), seed=31, trim=GREYW, dcol=TIMB)), (7.4, 20.4, 14, 4.4, 3.8, 2.5, 1.05, GREYW, dict(chim=(.4,), seed=32, mat="wood", dorm=()))]
for h in HL: z = float(land0(np.array(h[0]), np.array(h[1] - .8))) + .12; pads.append((h[0], h[1], h[3] / 2 + .3, h[4] / 2 + .5, np.radians(h[2]), z)); h[8]["z"] = z + .10
HL += []
CH = (-11.5, 18.6); FALL = [(-7.0, 10.9), (-7.7, 11.2), (-6.5, 11.3), (-7.2, 11.6)]; pads.append((*CH, 2.6, 4.2, 0, float(land0(np.array(CH[0]), np.array(CH[1] - 2)))))
X, Y, Z, k = surf("land", land, lambda x, y, z: np.ones(x.shape, bool), .16)
# paths trodden between the doors
PATH = [[(-20.6, -4.5), (-17, -2.5), (-12.6, -1.6), (-8.4, .8), (-6.9, 3.4), (-1, 3.6), (2.2, 5.6)], [(-8.4, .8), (-8.6, 6.4), (-12.4, 7.4), (-17, 6.0), (-19.0, 7.2)], [(-12.4, 7.4), (-9.6, 9.4), (-8.8, 14), (-10.6, 14.0)], [(-8.8, 11.2), (-4, 10.6), (-.4, 13), (-.8, 15.2)], [(2.2, 5.6), (6.4, 9.4), (7.0, 13.2), (5.4, 16.4), (7.0, 18.0)], [(7.0, 13.2), (8.0, 14.6)]]
dm = np.full(X.shape, 99.0)
for pa in PATH:
    for a, b in zip(pa[:-1], pa[1:]): a, b = np.array(a), np.array(b); d = b - a; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1); dm = np.minimum(dm, np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]))
wob = noise(X * .9, Y * .9, 71); Z -= .24 * (1 - sm(.32, .62, dm + .3 * (wob - .5))) - .10 * np.exp(-((dm - .78) / .2) ** 2) + .05 * (noise(X * 3.1, Y * 3.1, 5) - .5) * (dm < .5); G.grid("ground", np.stack([X, Y, Z], -1), keep=k); say("land")
# cut earth and the dome
nu, nv = 720, 150; u = np.linspace(0, 2 * pi, nu, endpoint=False); v = np.linspace(0, pi, 1600); D_ = np.stack([np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones(nu), -np.cos(v))], -1) * RG; ab = D_[..., 2] > land(D_[..., 0], D_[..., 1]); vr = v[ab.argmax(1)] + .001; v = vr[:, None] * np.linspace(0, 1, nv)[None]; D = np.stack([np.cos(u)[:, None] * np.sin(v), np.sin(u)[:, None] * np.sin(v), -np.cos(v)], -1) * RG; G.grid("earth", D, close=True)
# ---- ice ----
r = np.random.default_rng(3); g = np.arange(-32, 32, 2.15); px, py = np.meshgrid(g, g, indexing="ij"); C = np.stack([px.ravel(), py.ravel()], -1) + r.uniform(-.95, .95, (px.size, 2)); C = C[np.hypot(*C.T) < 32]; tilt = r.normal(0, .016, C.shape); hc = r.uniform(.10, .26, len(C)); rad = r.uniform(1.0, 1.9, len(C)); rc = r.random(len(C)); gone = r.random(len(C)) < .10
pool = (noise(C[:, 0] * .17 + 2.2, C[:, 1] * .24 + 5.1, 88) > .43) & (C[:, 1] < -13) & (np.hypot(C[:, 0] + 2.2, (C[:, 1] + 22) * .55) > 3.6); gone = gone | (pool & (r.random(len(C)) < .86)); LEAD = np.array([(3.5, -31), (2.2, -24), (4.2, -19.5), (3.4, -14), (6.8, -9), (6.5, -2), (11.5, 4), (16, 10), (19, 22)], float); BT = []
def icef(X, Y):
    P = np.stack([X.ravel(), Y.ravel()], -1); f1 = np.empty(len(P)); f2 = np.empty(len(P)); i1 = np.empty(len(P), int); i2 = np.empty(len(P), int); w = np.stack([noise(P[:, 0] * .9, P[:, 1] * .9, 81), noise(P[:, 0] * .9, P[:, 1] * .9, 82)], -1) - .5; Q = P + w * .55
    for a in range(0, len(P), 20000): d = ((Q[a:a + 20000, None] - C[None]) ** 2).sum(-1); o = np.argpartition(d, 2, 1)[:, :3]; dd = np.take_along_axis(d, o, 1); q = np.argsort(dd, 1); i1[a:a + 20000] = np.take_along_axis(o, q, 1)[:, 0]; i2[a:a + 20000] = np.take_along_axis(o, q, 1)[:, 1]; f1[a:a + 20000] = np.take_along_axis(dd, q, 1)[:, 0]; f2[a:a + 20000] = np.take_along_axis(dd, q, 1)[:, 1]
    e = (f2 - f1) / (2 * np.linalg.norm(C[i1] - C[i2], axis=1) + 1e-9); e = np.minimum(e - .05 - .10 * rc[i1], rad[i1] - np.sqrt(f1)); ld = np.full(len(P), 99.0)
    for a, b in zip(LEAD[:-1], LEAD[1:]): d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); ld = np.minimum(ld, np.hypot(*(P - a - t[:, None] * d).T))
    e = np.where(gone[i1], -.2, np.minimum(e, (ld - 1.55 - .9 * noise(P[:, 0] * .5, P[:, 1] * .5, 9)) * .8))
    for bx, by, ya, L, B in BT: c, s_ = np.cos(ya), np.sin(ya); a = ((P[:, 0] - bx) * c + (P[:, 1] - by) * s_) / (L / 2 + .55); b = (-(P[:, 0] - bx) * s_ + (P[:, 1] - by) * c) / (B / 2 + .45); e = np.minimum(e, (np.sqrt(a * a + np.abs(b) ** 2.2) - 1) * 1.6)
    f = sm(0, .20, e); h = WL - .12 + f * (.12 + hc[i1] + ((P - C[i1]) * tilt[i1]).sum(-1)) + f * (.13 * np.exp(-((e - .20) / .11) ** 2) * (.4 + 1.2 * noise(P[:, 0] * 2.3, P[:, 1] * 2.3, 83)) + .15 * fbm(P[:, 0] * .8, P[:, 1] * .8, 4, 84) * sm(.1, .5, e)); return h.reshape(X.shape), f.reshape(X.shape), rc[i1].reshape(X.shape)
BOATS = [("hero", 8.2, -17.2, 28, dict(L=11.5, B=3.7, fb=1.2, col=WHITE, stripe=BLUE, cab=(.55, .53, .46), tree=True, seed=1)), ("b2", -7.5, -20.0, 172, dict(L=9.0, B=3.0, fb=1.0, col=(.05, .12, .13), stripe=WHITE, cab=WHITE, seed=2, lit=0)), ("b3", -18.0, -16.6, 14, dict(L=8.0, B=2.8, fb=.95, col=(.30, .17, .075), stripe=(.36, .05, .03), cab=OCHRE, seed=3, lit=.5)), ("b4", 1.6, -8.6, 100, dict(L=8.6, B=2.9, fb=1.0, col=RED, stripe=WHITE, cab=WHITE, seed=4, lit=.8)), ("b5", 12.4, 7.2, 200, dict(L=10.0, B=3.2, fb=1.1, col=(.42, .42, .40), stripe=GREEN, cab=GREEN, seed=5, lit=.9)), ("b6", 21.0, 4.5, 158, dict(L=8.0, B=2.7, fb=.95, col=BLUE, stripe=OCHRE, cab=WHITE, seed=6, lit=0, sail=False))]
for n, x, y, a, o in BOATS: BT.append((x, y, np.radians(a), o["L"], o["B"]))
fz = {}; zf = lambda x, y: (lambda q: (fz.__setitem__("f", q[1]), fz.__setitem__("c", q[2]), q[0])[2])(icef(x, y)); X, Y, Z, k = surf("ice", zf, lambda x, y, z: land(x, y) < z + .35, .115, lambda x, y: 0 * x + WL + .2)
# fishing hole and footprints on the ice
hole = (-1.6, -24.6); q = np.hypot(X - hole[0], Y - hole[1]); Z -= .5 * (1 - sm(.24, .36, q)) - .07 * np.exp(-((q - .5) / .12) ** 2); _, F, CC = icef(X, Y)
def prints(P0, X, Y, Z, dep=.10, stride=.62, w=.17):
    P0 = np.array(P0, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))]; t = np.arange(0, L[-1], stride); c = np.stack([np.interp(t, L, P0[:, i]) for i in (0, 1)], -1); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    for i, (p, e) in enumerate(zip(c, d)): o = np.array([-e[1], e[0]]); p = p + o * (.13 if i % 2 else -.13); m = (np.abs(X - p[0]) < .5) & (np.abs(Y - p[1]) < .5); a = ((X[m] - p[0]) * e[0] + (Y[m] - p[1]) * e[1]) / w; b = ((X[m] - p[0]) * o[0] + (Y[m] - p[1]) * o[1]) / (w * .55); r_ = np.sqrt(a * a + b * b); Z[m] += -dep * (1 - sm(.7, 1.15, r_)) + dep * .3 * np.exp(-((r_ - 1.35) / .25) ** 2)
prints([(-3.4, -14.6), (-3.0, -17.5), (-1.9, -20), (-1.7, -23.7)], X, Y, Z); G.grid("floes", np.stack([X, Y, Z], -1), np.stack([F, F, F], -1).reshape(-1, 3), CC.ravel(), keep=k & (Z > WL - .2)); say("ice")
Xw, Yw, Zw, kw = surf("water", lambda x, y: 0 * x + WL, lambda x, y, z: land(x, y) < WL + .3, .3); fw = icef(Xw, Yw)[1]; G.grid("water", np.stack([Xw, Yw, Zw], -1), np.stack([fw] * 3, -1).reshape(-1, 3), keep=kw)
# the cut edge of the ice against the glass
a = np.linspace(0, 2 * pi, 1100); rr = np.sqrt(RG ** 2 - WL ** 2) - .02; x, y = rr * np.cos(a), rr * np.sin(a); zt, fe, _ = icef(x[:, None], y[:, None]); zt = zt[:, 0]; fe = fe[:, 0]; bot = WL - .05 - fe * (.55 + .5 * noise(np.cos(a) * 9, np.sin(a) * 9, 7)); v = np.linspace(0, 1, 7); z = zt[:, None] * v + bot[:, None] * (1 - v); q = np.sqrt(np.maximum(RG ** 2 - z ** 2, 0)); ok = (land(x, y) < WL + .2) & (y < 12); P = np.stack([q * np.cos(a)[:, None], q * np.sin(a)[:, None], z], -1); G.grid("icecut", P, keep=np.repeat((ok & (fe > .10))[:, None], 7, 1)); idx = np.where(ok & (fe > .4))[0][::4]; G.icicles(np.stack([x[idx] * .985, y[idx] * .985, bot[idx] + .1], -1), rng.uniform(.2, 1.1, len(idx)) * (rng.random(len(idx)) < .5) + .05, .07)
# ---- houses ----
for x, y, a, w, d, h, tp, col, o in HL: o = dict(o); z = o.pop("z"); house(G, x, y, z, np.radians(a), w, d, h, tp, col, **o)
FL = WL + 2.75                                                         # floor over the ice
house(G, -10.0, -8.6, FL, 0, 19.0, 6.6, 3.3, .80, GREYW, stilts=WL - 5, chim=(), seed=12, clue=True, T=.62, shed=True, mat="wood", wins=[((-7.6 + 2.35 * i, -3.33, 1.75), 0, .85, .85, [0, .7, .9, 0, .5][i % 5], TIMB, 2, 2) for i in range(1, 7) if i != 4] + [((9.53, 0, 1.6), pi / 2, .9, .9, .6, TIMB, 2, 2), ((9.53, 0, 4.4), pi / 2, .8, .8, 0, TIMB, 2, 2)])
house(G, -23.0, -9.4, FL + .1, pi / 2 - .10, 5.8, 4.6, 2.7, .95, RED, stilts=WL - 5, chim=(.3,), seed=13)
house(G, 4.6, -1.6, FL + .2, pi / 2 + .05, 7.2, 5.4, 4.8, .95, OCHRE, stilts=WL - 5, chim=(-.3,), seed=14, floors=2, trim=WHITE, dcol=RED)
with G.push(None, (-10, -8.6, FL)):                                    # big sliding doors, ladder, lifebuoy, oars, nets on the shed
    for e, x in ((0, -8.2), (1, 2.2)):
        G.boxes("wood", [[x + .27 * j, -3.40, 1.35] for j in range(-4, 5)], [.125, .035, 1.3], None, .01, (.20, .06, .04) if e else TIMB); G.boxes("wood", [[x, -3.45, .5], [x, -3.45, 2.2]], [1.2, .03, .08], None, .01, TIMB); G.beam("wood", (x - 1.1, -3.45, .55), (x + 1.1, -3.45, 2.15), .1, TIMB)
    G.box("iron", (0, -3.47, 2.75), (13, .04, .07)); netwall(G, (3.8, -3.55, 2.7), (8.9, -3.55, 2.7), 1.7); [G.beam("wood", (-3.9 + q, -4.25, 0), (-3.9 + q, -3.42, 3.1), .06, GREYW) for q in (0, .5)]; [G.beam("wood", (-3.95, -4.25 + .83 * t, 3.1 * t), (-3.35, -4.25 + .83 * t, 3.1 * t), .045, GREYW) for t in np.linspace(.08, .95, 10)]
    a_ = np.linspace(0, 2 * pi, 25); G.tube("cloth", np.stack([-2.2 + .33 * np.cos(a_), 0 * a_ - 3.5, 1.95 + .33 * np.sin(a_)], -1), .075, 8, (.6, .1, .05)); wreath(G, (2.2, -3.47, 1.9), 0, .42)
    for e in (0, .16): G.tube("wood", [(-5.6 + e, -3.75, 0), (-5.35 + e, -3.45, 2.6)], .028, 6, (.3, .2, .1)); G.box("wood", (-5.35 + e, -3.45, 2.7), (.16, .04, .7), None, .015, (.36, .05, .03))
# ---- church on the hill ----
zc = pads[-1][5]
with G.push(None, (*CH, zc)):
    house(G, 0, 1.0, 0, pi / 2, 6.6, 4.4, 3.4, 1.15, WHITE, chim=(), seed=21, wins=[((-1.2, -2.23, 1.8), 0, .7, 1.5, 1.5, WHITE, 2, 3), ((1.2, -2.23, 1.8), 0, .7, 1.5, 1.5, WHITE, 2, 3)]); q = 1.0
    siding(G, (-q, -3.6), (q, -3.6), 0, lambda t: 6.0, WHITE, .17); siding(G, (q, -1.6), (-q, -1.6), 0, lambda t: 6.0, WHITE, .17); siding(G, (q, -3.6), (q, -1.6), 0, lambda t: 6.0, WHITE, .17); siding(G, (-q, -1.6), (-q, -3.6), 0, lambda t: 6.0, WHITE, .17); G.box("trim", (0, -2.6, 3), (1.9, 1.9, 5.9)); a_ = np.linspace(0, 2 * pi, 40); G.tube("trim", np.stack([.46 * np.cos(a_), 0 * a_ - 3.66, 3.15 + .46 * np.sin(a_)], -1), .06, 6, WHITE); u_, v_ = np.meshgrid(np.linspace(0, 1, 6), a_, indexing="ij"); G.grid("pane", np.stack([.44 * u_ * np.cos(v_), 0 * u_ - 3.65, 3.15 + .44 * u_ * np.sin(v_)], -1), np.stack([0 * u_ + 1.6, 0 * u_ + .5, 0 * u_ + .5], -1).reshape(-1, 3), .9); [G.beam("trim", (-.44 * np.cos(q__), -3.68, 3.15 - .44 * np.sin(q__)), (.44 * np.cos(q__), -3.68, 3.15 + .44 * np.sin(q__)), .035, WHITE) for q__ in (0, pi / 3, 2 * pi / 3)]; door(G, (0, -3.64, .05), 0, 1.1, 2.1, RED); window(G, (0, -3.64, 4.6), 0, .62, 1.1, 1.5, WHITE, 2, 3); window(G, (1.04, -2.6, 4.6), pi / 2, .62, 1.1, .8, WHITE, 2, 3)
    R_ = np.array([[1.35, 6.0], [1.02, 6.5], [.62, 7.6], [.30, 9.0], [.05, 10.4]]); P = np.stack([np.stack([rr_ * np.cos(b_) * 1.38, -2.6 + rr_ * np.sin(b_) * 1.38, zz_ + 0 * b_], -1) for rr_, zz_ in R_], 1) if False else np.stack([np.stack([rr_ * np.cos(np.arange(8) * pi / 4 + pi / 8) * 1.1, -2.6 + rr_ * np.sin(np.arange(8) * pi / 4 + pi / 8) * 1.1, 0 * np.arange(8) + zz_], -1) for rr_, zz_ in R_], 1); G.grid("stone", P, (.05, .045, .045), close=True, smooth=False); P2 = P.copy(); P2[..., :2] = (P2[..., :2] - [0, -2.6]) * 1.05 + [0, -2.6]; P2[..., 2] += .07; G.grid("snow", P2[4:7], (.9, .9, .9)); G.grid("snow", P2[:, 1:3], (.9, .9, .9), close=True); G.beam("brass", (0, -2.6, 10.3), (0, -2.6, 11.5), .06); G.beam("brass", (-.28, -2.6, 11.1), (.28, -2.6, 11.1), .06)
say("houses")
# ---- pier ----
def deck(x0, x1, y0, y1, z, along="y"):
    if along == "y": xs = np.arange(x0 + .1, x1, .21); G.boxes("wood", np.stack([xs, 0 * xs + (y0 + y1) / 2 + rng.normal(0, .025, len(xs)), 0 * xs + z - .04 + rng.normal(0, .008, len(xs))], -1), [.095, (y1 - y0) / 2, .04], None, .012, GREYW)
    else: ys = np.arange(y0 + .1, y1, .21); G.boxes("wood", np.stack([0 * ys + (x0 + x1) / 2 + rng.normal(0, .025, len(ys)), ys, 0 * ys + z - .04 + rng.normal(0, .008, len(ys))], -1), [(x1 - x0) / 2, .095, .04], None, .012, GREYW)
    for x in np.arange(x0 + .3, x1, (x1 - x0 - .6) / max(1, round((x1 - x0) / 2.6)) - 1e-6):
        for y in ((y0 + .2, y1 - .2) if y1 - y0 < 5 else np.arange(y0 + .2, y1, 2.5)): post(G, (x, y, z - .1), float(land(x, y)) - .3, .16)
    for y in (y0 + .12, y1 - .12): G.beam("wood", (x0, y, z - .2), (x1, y, z - .2), .16, TIMB, .24)
    for x in (x0 + .12, x1 - .12): G.beam("wood", (x, y0, z - .2), (x, y1, z - .2), .16, TIMB, .24)
    n = int((x1 - x0) * 3.2); xi = rng.uniform(x0, x1, n); G.icicles(np.stack([xi, 0 * xi + y0 - .01, 0 * xi + z - .1], -1), .1 + 1.1 * np.clip(fbm(xi * .7, xi * 0, 3, 5) - .3, 0, 1) * rng.uniform(.3, 1.3, n), .035); n = int((y1 - y0) * 3); yi = rng.uniform(y0, y1, n); [G.icicles(np.stack([0 * yi + xx, yi, 0 * yi + z - .1], -1), rng.uniform(.08, .6, n), .032) for xx in (x0 - .01, x1 + .01)]
def snowdeck(x0, x1, y0, y1, z, T, pr=(), res=.075):
    nu, nv = int((x1 - x0) / res), int((y1 - y0) / res); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"); X = x0 + u * (x1 - x0); Y = y0 + v * (y1 - y0); e = lambda q: np.clip(1 - np.abs(2 * q - 1) ** 14, 0, 1) ** .5; Z = T * e(u) * e(v) * (.6 + .9 * fbm(X * .7, Y * .7, 4, 91)); Z *= 1 - .62 * (1 - sm(.30, .55, np.abs(X - LANE + .12 * (noise(Y * .8, 0 * Y, 3) - .5)))) * (Y > -20.6) * (Y < -12.3); Z0 = Z.copy()
    for p, dp in pr: prints(p, X, Y, Z, dp)
    G.grid("snow", np.stack([X, Y, np.maximum(Z, .02 * e(u) * e(v)) + z], -1), (.9, .9, .9))
LANE = .56; PZ = FL - .12; G.boxes("wood", [(-9.1, -11.7, PZ - .42)], [(11.9, 1.35, .04)], col=(.06, .05, .045));   # boards that keep the lamp light off the ice under the shed
deck(-21.0, 2.8, -15.4, -12.0, PZ); snowdeck(-21.0, 2.8, -15.4, -12.05, PZ, .20, [([(-20.5, -13.2), (-16, -13.7), (-11, -13.2), (-7.4, -13.9), (-3.4, -14.3)], .15), ([(-17.8, -12.6), (-14.5, -14.4), (-9, -14.0), (-6, -13.0)], .14), ([(-4, -13.2), (-.5, -13.6), (1.2, -14.9)], .15)])
deck(-.9, 1.7, -23.4, -15.4, PZ, "x"); snowdeck(-.85, 1.65, -23.35, -15.3, PZ, .20, [([(1.2, -14.9), (.5, -18), (.2, -20.5), (.6, -22.6)], .15), ([(.0, -22.5), (.8, -19.4), (.3, -15.6)], .13)])
rail(G, [(-21.0, -15.25, PZ), (-13.0, -15.25, PZ)]); rail(G, [(-9.6, -15.25, PZ), (-4.6, -15.25, PZ)]); rail(G, [(-.75, -15.4, PZ), (-.75, -20.4, PZ)]); stairs(G, (-3.4, -16.6, WL + .3), (-3.4, -15.4, PZ), 1.1); [post(G, (x, y, PZ + .75), WL - 6, .19, True) for x, y in ((-.95, -23.45), (1.75, -23.45), (1.8, -19.4), (-21.1, -15.5), (-13.0, -15.55), (-7.0, -15.55))]
stairs(G, (-20.4, -6.3, FL + .1), (-20.6, -2.7, float(land(-20.6, -2.7)) + .1)); stairs(G, (-8.0, -.9, float(land(-8.0, -.9)) + .1), (-7.6, 2.4, float(land(-7.6, 2.4)) + .15)); stairs(G, (-9.4, 8.0, float(land(-9.4, 8.0)) + .1), (-9.0, 11.4, float(land(-9.0, 11.4)) + .15)); stairs(G, (.9, 1.2, FL + .3), (.4, 4.4, float(land(.4, 4.4)) + .15))
# things people left
for x, y in ((-19.9, -12.6), (-19.2, -12.9), (-19.6, -13.3), (1.36, -15.9), (-5.3, -12.7), (2.2, -12.6)): barrel(G, (x, y, PZ + .02), rng.uniform(.8, .95), rng.uniform(.29, .34), (.16, .10, .06) if rng.random() < .6 else (.06, .10, .13))
for p, sz, a in (((-12.4, -12.7, PZ), (1.0, .7, .55), .1), ((-12.3, -12.75, PZ + .55), (.8, .6, .45), -.2), ((-11.2, -12.65, PZ), (.9, .65, .5), .3), ((-8.6, -14.6, PZ), (1.0, .65, .5), -.1), ((-.48, -18.6, PZ), (.46, .8, .5), 0), ((1.40, -17.3, PZ), (.46, .8, .5), 0)): crate(G, p, sz, a)
netheap(G, (-10.9, -14.5, PZ + .1), (.95, .65, .6), 7); netheap(G, (1.36, -18.9, PZ + .1), (.30, .6, .34), 9, (.16, .10, .06)); coil(G, (-6.2, -14.6, PZ + .1)); coil(G, (1.25, -22.7, PZ + .1), .28, 4); coil(G, (-17.0, -14.7, PZ + .1), .36, 6); sledge(G, (-5.2, -13.7, PZ + .16), .18); cat(G, (-8.9, -14.65, PZ + .72), .4, (.36, .16, .05))
G.lathe; [G.tube("iron", np.stack([-8.35 + .055 * np.cos(b), 0 * b - 14.5 + .055 * np.sin(b), 0 * b + PZ + .72 + .0], -1), .05, 7, (.4, .4, .42)) for b in [np.linspace(0, 6.3, 12)]]
bx = np.array([-17.5, -14.6, PZ + .1])                                  # upturned rowing boat with snow on its back
with G.push(Rz(.12) @ Rx(pi), (-10.6 + 6.6 - 1.2, -13.0, PZ + .72)): P, tt, s_, sh = hull(3.6, 1.35, .42); [G.grid("hull", (P * [1, m, 1])[:, ::(1 if m < 0 else -1)] * [1, 1, .75], (.34, .30, .20), .5) for m in (1, -1)]
G.slab((-6.7, -13.32, PZ + 1.32), (3.0, .35, 0), (-.05, .62, 0), .22, .07, 4)
codrack(G, (-16.3, -13.35, PZ + .1), .04, 4.4, 2.5) ; codrack(G, (6.2, 14.4, float(land(6.2, 14.4))), .5, 4.4, 2.6); post(G, (2.55, -12.35, PZ + 2.55), PZ - .3, .08, True); post(G, (7.7, -8.0, PZ + 2.65), WL - 5, .13, True); laundry(G, (2.55, -12.35, PZ + 2.45), (7.7, -8.0, PZ + 2.5), 4); laundry(G, (-1.2, 7.4, float(land(-1.2, 7.4)) + 2.2), (1.3, 8.0, float(land(1.3, 8.0)) + 2.4), 5); [G.beam("wood", (x, y, float(land(x, y)) - .2), (x, y, float(land(x, y)) + h_), .11, GREYW) for x, y, h_ in ((-1.2, 7.4, 2.3), (1.3, 8.0, 2.5))]
sledge(G, (-9.9, -.6, float(land(-9.9, -.6)) + .55), 1.45, 1.1, False)
for a, b in (((-24.5, 4.6), (-16.8, 3.8)), ((-16.6, 7.8), (-10.4, 7.9)), ((-3.8, 10.2), (1.4, 11.8)), ((-8.6, 16.6), (-3.2, 18)), ((7.6, 9.0), (7.9, 12.2)), ((3.0, 14.4), (4.6, 18.6)), ((9.0, 17.4), (12.6, 18.6))):                        # fences
    a, b = np.array(a), np.array(b); n = int(np.linalg.norm(b - a) / .33)
    for i in range(n): p = a + (b - a) * (i + rng.uniform(-.2, .2)) / n; z = float(land(*p)); G.beam("wood", (*p, z - .2), (*(p + rng.normal(0, .03, 2)), z + rng.uniform(.65, .95)), .07, GREYW, .03)
    for h_ in (.35, .65): t = np.linspace(0, 1, 9)[:, None]; p = a + (b - a) * t; G.tube("wood", np.c_[p, land(p[:, 0], p[:, 1]) + h_], .035, 5, GREYW)
# crane on the pier head
with G.push(Rz(-.55), (-.60, -21.6, PZ)):
    G.beam("wood", (0, 0, 0), (0, 0, 4.4), .24, TIMB); G.beam("wood", (-.3, 0, 3.6), (3.0, 0, 4.9), .18, TIMB); G.beam("wood", (0, 0, 1.9), (1.9, 0, 4.35), .13, TIMB); G.lathe; G.tube("iron", [(2.9, 0, 4.8), (2.9, 0, 2.4)], .018, 4); t = np.linspace(-2.4, 1.6, 14); G.tube("iron", np.stack([2.9 + .14 * np.cos(t), 0 * t, 2.25 + .14 * np.sin(t)], -1), .03, 6); G.rope("iron", (0, -.14, 1.2), (2.9, 0, 4.85), .014, .05); G.tube("iron", [(-.22, -.16, 1.2), (.22, -.16, 1.2)], .10, 9); G.beam("iron", (.24, -.16, 1.2), (.24, -.45, 1.35), .035); G.slab((-.3, -.09, 3.72), (3.25, 0, 1.28), (0, .18, 0), .17, .07); G.icicles(np.stack([np.linspace(.1, 2.8, 16), 0 * np.arange(16.), np.linspace(3.66, 4.72, 16)], -1), rng.uniform(.08, .5, 16), .025)
# mooring lines, buoys in the ice, stool, bucket and line at the fishing hole
for p, q, sg in (((5.4, -20.0, WL + 1.5), (1.8, -19.4, PZ + .6), .5), ((-3.4, -20.4, WL + 1.3), (-.95, -23.45, PZ + .6), .4), ((-11.4, -19.6, WL + 1.3), (-13.0, -15.55, PZ + .6), .4), ((-14.6, -15.9, WL + 1.4), (-13.0, -15.55, PZ + .6), .2)): G.rope("rope", p, q, .035, sg, 24, 6, (.30, .24, .14)); G.rope("snow", np.array(p) + [0, 0, .04], np.array(q) + [0, 0, .04], .03, sg, 24, 5, (.9, .9, .9))
for x, y, c in ((-12.8, -23.6, (.5, .06, .02)), (4.4, -26.0, (.5, .22, .03)), (13.5, -19.8, (.5, .06, .02)), (-22.4, -18.4, (.45, .42, .36))): G.blob("paint", (x, y, WL + .28), (.36, .36, .40), c, 10); G.blob("snow", (x, y, WL + .5), (.30, .30, .22), (.9, .9, .9), 8, .1, 1, 2)
crate(G, (-2.3, -24.6, WL + .25), (.45, .4, .42), .3, TIMB, False); G.tube("wood", [(-2.0, -24.75, WL + .3), (-1.7, -24.65, WL + .95)], .018, 5); G.tube("rope", [(-1.7, -24.65, WL + .95), (-1.62, -24.6, WL)], .007, 3, (.6, .6, .6)); G.lathe
with G.push(None, (-1.0, -24.9, WL + .22)): G.lathe("iron", [(0, .02), (.14, 0), (.19, .34), (.18, .34), (.13, .05)], 16)
say("pier")
[G.blob("snow", (x, y, float(land(x, y)) + .1), (.75, .5, .42), (.9, .9, .9), 10, .4, 2.2, i) for i, (x, y) in enumerate(FALL)]   # the snow that slid off the roof above
# rocks on the shore and round the lighthouse
for i in range(150):
    if i < 60: a = rng.uniform(0, 2 * pi); rr = rng.uniform(3.4, 7.4); x, y = LH[0] + rr * 1.2 * np.cos(a), LH[1] + rr * np.sin(a)
    else: x = rng.uniform(-27, 15); y = float(shore(x)) + rng.normal(.2, 1.0) if i < 120 else float(shore(x)) + rng.uniform(4, 22)
    z = float(land(x, y)); q = rng.uniform(.25, 1.05) * (1.35 if i < 60 else 1)
    if x * x + y * y + z * z > 29 ** 2: continue
    if any(abs(x - p_[0]) < p_[2] + 1.2 and abs(y - p_[1]) < p_[3] + 1.4 for p_ in pads): continue
    R_ = Rz(rng.uniform(0, 6)) @ Rx(rng.normal(0, .3)); G.blob("stone", (x, y, z + q * .1), (q * 1.25, q, q * .75), np.array((.17, .165, .16)) * rng.uniform(.6, 1.4), 13, .42, 1.3, i, R_)
    if z > WL: G.blob("snow", (x, y, z + q * .36), (q * 1.02, q * .82, q * .50), (.9, .9, .9), 11, .28, 1.5, i, R_)
for i in range(120):                                                    # stones, weed and lost things on the sea floor
    a = rng.uniform(pi * 1.02, pi * 1.98); rr = rng.uniform(12, 24); x, y = rr * np.cos(a), rr * np.sin(a) - 2; z = float(land(x, y))
    if z > WL - 2 or x * x + y * y + z * z > 29.5 ** 2: continue
    q = rng.uniform(.2, .9); G.blob("stone", (x, y, z), (q * 1.2, q, q * .7), np.array((.12, .125, .11)) * rng.uniform(.5, 1.6), 10, .35, 1.4, i)
    if i % 2:
        for j in range(11): t = np.linspace(0, 1, 16); L = min(rng.uniform(1.2, 3.8), max(.3, WL - .7 - z)); b_ = rng.uniform(0, 7, 3); c0 = np.array([x, y, z]) + np.r_[rng.normal(0, .35, 2), .2]; P = c0 + np.stack([.45 * t * np.sin(t * 5 + b_[0]) + .3 * t, .4 * t * np.cos(t * 4 + b_[1]), L * t], -1); wd = .15 * np.sin(t * pi * .92 + .15) ** .6; G.grid("weed", np.stack([P - np.array([np.cos(b_[2]), np.sin(b_[2]), 0]) * wd[:, None], P + np.array([0, 0, .02]), P + np.array([np.cos(b_[2]), np.sin(b_[2]), 0]) * wd[:, None]], 1), (.17, .19, .045), np.repeat(t ** 1.4 * L / 3.8, 3))
r3 = np.random.default_rng(21); cnt_ = 0
for i in range(2600):
    a = r3.uniform(pi * 1.0, pi * 2.0); rr = 27 - 14 * r3.random() ** 1.6; x, y = rr * np.cos(a), rr * np.sin(a); z = float(land(x, y)); l_ = np.sqrt(x * x + y * y + z * z)
    if z > WL - 1.2 or l_ > RG - .35 or l_ < RG - 8: continue
    cnt_ += 1; q = r3.uniform(.09, .24) * (2.2 if r3.random() < .12 else 1); k_ = r3.random()
    if k_ < .80: G.blob("stone", (x, y, z + q * .15), (q * 1.25, q, q * .72), np.array([(.20, .22, .20), (.36, .36, .30), (.10, .12, .12), (.30, .22, .16)][int(r3.integers(4))]) * r3.uniform(.7, 1.3), 6, .28, 1.4, i, Rz(r3.uniform(0, 6)))
    elif k_ < .93:                                                         # scallops and mussels
        with G.push(Rz(r3.uniform(0, 6)) @ Rx(r3.uniform(-.5, .9)), (x, y, z + .10)): u, v = np.meshgrid(np.linspace(-1.05, 1.05, 15), np.linspace(.02, 1, 7), indexing="ij"); q = r3.uniform(.15, .27); G.grid("stone", np.stack([q * v * np.sin(u), q * v * np.cos(u) * 1.05, q * (.34 * (1 - v ** 2) + .05 * np.cos(u * 21) * v)], -1), (.62, .50, .40) if r3.random() < .6 else (.07, .09, .16))
    else:                                                                  # starfish
        with G.push(Rz(r3.uniform(0, 6)), (x, y, z + .07)): a_ = np.linspace(0, 2 * pi, 31)[:-1]; ra = .055 + .20 * np.abs(np.cos(a_ * 2.5)) ** 2.2; u = np.linspace(0, 1, 5); G.grid("stone", np.stack([np.outer(ra * np.cos(a_), u), np.outer(ra * np.sin(a_), u), np.outer(np.ones(30), .07 * (1 - u ** 2))], -1), (.62, .16, .05), close=True)
say("sea floor things", cnt_)
SB = np.array([-5.6, -14.6]); zb = float(land(*SB))                        # the boat that went down long ago
with G.push(Rz(.42) @ Rx(.42) @ Ry(-.10), (*SB, zb + .75)):
    P, tt, s_, sh = hull(6.2, 2.1, .62, 44, 7); u_, w_ = np.meshgrid(np.arange(44), np.arange(P.shape[1]), indexing="ij"); hole_ = (noise(u_ * .21, w_ * .30, 5) > .80) | ((u_ > 25) & (u_ < 31) & (w_ > 7)); ce = np.array((.42, .36, .24)) * (.55 + .9 * noise(u_ * .3, w_ * .5, 6))[..., None]
    for m in (1, -1): ke = ~hole_ if m > 0 else ~np.roll(hole_, 13, 0); Q = P * [1, m, 1]; nk = ke[:-1, :-1] & ke[1:, :-1] & ke[1:, 1:] & ke[:-1, 1:]; i_, j_ = np.where(nk); n_ = P.shape[1]; a_ = i_ * n_ + j_; f_ = np.stack([a_, a_ + n_, a_ + n_ + 1, a_ + 1], -1); G.add("stone", Q.reshape(-1, 3), f_ if m < 0 else f_[:, ::-1], ce.reshape(-1, 3), .5); G.add("stone", (Q * [1, .955, 1] + [0, 0, .03]).reshape(-1, 3), f_ if m > 0 else f_[:, ::-1], .6 * ce.reshape(-1, 3), .5)
    for k_ in range(4, 42, 5): a_ = np.concatenate([P[k_, ::-1] * [1, -1, 1], P[k_]]) * [1, .93, 1]; G.tube("stone", a_, .05, 6, (.34, .28, .19))
    [G.box("stone", (x_, 0, .28), (.30, 1.75, .06), None, .01, (.38, .32, .22)) for x_ in (-1.7, -.2)]; G.tube("stone", [(1.0, .1, -.7), (1.15, .15, .5), (1.2, .2, 1.7)], [.075, .07, .05], 8, (.36, .30, .20))
    for i in range(40): k_ = int(r3.integers(4, 40)); m = r3.choice([-1, 1]); j_ = int(r3.integers(6, P.shape[1])); G.blob("stone", P[k_, j_] * [1, m, 1], (.06, .05, .08), (.09, .11, .18) if r3.random() < .6 else (.55, .52, .45), 4)
with G.push(Rz(.5) @ Ry(.5) @ Rx(.25), (5.0, -15.6, float(land(5.0, -15.6)) + 1.1)):     # old anchor
    G.tube("stone", [(0, 0, -1.1), (0, 0, 1.5)], .11, 8, (.12, .06, .035)); t = np.linspace(-1.15, 1.15, 15) - pi / 2; G.tube("stone", np.stack([1.25 * np.cos(t), 0 * t, .2 + 1.3 * np.sin(t)], -1), .12, 8, (.12, .06, .035)); G.tube("stone", [(0, -.9, 1.2), (0, .9, 1.2)], .08, 7, (.10, .07, .05)); [G.blob("stone", (e * 1.12, 0, -.3), (.2, .26, .2), (.12, .06, .035), 5) for e in (-1, 1)]; t = np.linspace(0, 6.3, 16); G.tube("stone", np.stack([.2 * np.cos(t), 0 * t, 1.7 + .2 * np.sin(t)], -1), .045, 6, (.12, .06, .035))
# ---- lighthouse ----
with G.push(None, (*LH, LHZ)):
    rf = lambda z: 2.35 - .72 * (z / 12.6) ** .85; z = np.linspace(0, 12.6, 70); band = lambda q: RED if (1.9 < q < 4.3) or (6.7 < q < 9.1) else (.66, .65, .60); zz = np.sort(np.r_[z, 1.9, 1.901, 4.3, 4.301, 6.7, 6.701, 9.1, 9.101]); G.lathe("tower", [(rf(q), q) for q in zz], 72, np.array([band(q) for q in zz])); G.lathe("stone", [(2.75, -1.2), (2.72, .35), (2.62, .48), (2.3, .5)], 48, (.17, .165, .16), .03); G.slab
    a_ = np.linspace(0, 2 * pi, 60); [G.tube("snow", np.stack([2.56 * np.cos(a_), 2.56 * np.sin(a_), .52 + .03 * np.sin(a_ * 5)], -1), .15, 8, (.9, .9, .9))]
    door(G, (0, -2.36, .55), 0, 1.0, 2.1, GREEN); stairs(G, (0, -4.3, -.75), (0, -2.9, .45), 1.3)
    for q, a in ((3.4, -.25), (6.4, .35), (9.3, -.15), (5.0, 1.45), (8.0, 1.2)): R_ = Rz(a); c = R_ @ np.array([0, -rf(q) - .01, q]); window(G, c, a, .55, .95, .85, (.55, .54, .5), 2, 2)
    G.lathe("tower", [(1.63, 12.3), (1.75, 12.5), (2.0, 12.72), (2.45, 12.95), (2.47, 13.1), (1.4, 13.1)], 64, (.62, .61, .57)); [G.beam("trim", (1.68 * np.cos(b), 1.68 * np.sin(b), 12.1), (2.35 * np.cos(b), 2.35 * np.sin(b), 12.9), .12, (.6, .59, .55), .2) for b in np.arange(16) * pi / 8]
    nb = 44; b = np.arange(nb) * 2 * pi / nb; [G.beam("iron", (2.36 * np.cos(q), 2.36 * np.sin(q), 13.1), (2.36 * np.cos(q), 2.36 * np.sin(q), 14.1), .035) for q in b]; a_ = np.linspace(0, 2 * pi, 80); [G.tube("iron", np.stack([2.36 * np.cos(a_), 2.36 * np.sin(a_), 0 * a_ + h_], -1), r_, 6) for h_, r_ in ((14.1, .045), (13.6, .022))]; q = np.stack([2.36 * np.cos(a_), 2.36 * np.sin(a_), 0 * a_ + 14.15], -1); G.tube("snow", q, .045 + .03 * noise(q[:, 0] * 2, q[:, 1] * 2), 6, (.9, .9, .9)); n = 90; b = rng.uniform(0, 2 * pi, n); G.icicles(np.stack([2.45 * np.cos(b), 2.45 * np.sin(b), 0 * b + 12.98], -1), .08 + .8 * np.clip(noise(b * 2, 0 * b) - .3, 0, 1) * rng.uniform(.4, 1.3, n), .032)
    r1, r2 = np.meshgrid(np.linspace(1.42, 2.44, 9), np.linspace(0, 2 * pi, 90), indexing="ij"); G.grid("snow", np.stack([r1 * np.cos(r2), r1 * np.sin(r2), 13.09 + .22 * np.clip(1 - np.abs((r1 - 1.93) / .515) ** 5, 0, 1) ** .5 * (.6 + .8 * noise(r1 * np.cos(r2) * 1.4, r1 * np.sin(r2) * 1.4, 6))], -1), (.9, .9, .9))
    G.lathe("redroof", [(1.36, 13.05), (1.38, 13.75), (1.42, 13.8), (1.30, 13.82)], 48); nm = 10; b = np.arange(nm) * 2 * pi / nm + .31; [G.beam("redroof", (1.30 * np.cos(q), 1.30 * np.sin(q), 13.8), (1.30 * np.cos(q), 1.30 * np.sin(q), 16.0), .055) for q in b]; [G.tube("redroof", np.stack([1.30 * np.cos(a_), 1.30 * np.sin(a_), 0 * a_ + h_], -1), .03, 6) for h_ in (14.9,)]; q_ = Rz(-.62) @ np.array([0, -1, 0]); G.tube("iron", [q_ * (rf(z_) + .05) + [0, 0, z_] for z_ in np.linspace(.4, 12.2, 26)], .028, 5); [G.box("iron", q_ * (rf(z_) + .03) + [0, 0, z_], (.12, .12, .05), None, .01) for z_ in np.arange(1, 12, 1.4)]; G.lathe; G.tube("brass", [(1.9, -1.35, 13.5), (2.35, -1.75, 13.62)], [.07, .20], 14); G.lathe("lampglass", [(1.27, 13.82), (1.27, 15.98)], 60)
    G.lathe("redroof", [(1.30, 15.95), (1.62, 15.95), (1.64, 16.08), (1.40, 16.35), (1.05, 16.75), (.62, 17.08), (.30, 17.25), (.24, 17.55), (.32, 17.7), (.24, 17.86), (0, 17.92)], 48); P = np.array([[1.50, 16.24], [1.42, 16.48], [1.05, 16.90], [.62, 17.20], [.30, 17.33]]); G.lathe("snow", P[::1], 40, (.9, .9, .9), .10, 3); G.tube("iron", [(0, 0, 17.8), (0, 0, 19.3)], .025, 6); G.beam("iron", (-.5, 0, 18.4), (.6, 0, 18.4), .03); G.add("iron", [(.6, 0, 18.62), (.95, 0, 18.4), (.6, 0, 18.18)], [[0, 1, 2]], (.1, .1, .1), None, False); n = 40; b = rng.uniform(0, 2 * pi, n); G.icicles(np.stack([1.62 * np.cos(b), 1.62 * np.sin(b), 0 * b + 15.98], -1), rng.uniform(.05, .38, n), .025); G.tube("iron", [(0, 0, 13.1), (0, 0, 14.0)], .22, 12)
house(G, 19.6, -3.4, LHZ - .9, -.14, 4.4, 3.6, 2.4, .95, WHITE, chim=(.4,), seed=16, trim=RED, dcol=RED, T=.45); G.boxes("stone", [[19.6, -3.4, LHZ - 2.6]], [[2.6, 2.2, 1.75]], Rz(-.14), .2, (.12, .118, .115)); rail(G, [(11.6, -8.0, float(land(11.6, -8.0))), (14.2, -8.6, float(land(14.2, -8.6))), (17.0, -7.4, float(land(17.0, -7.4)))])
say("lighthouse")
# ---- boats: each one an object with its own centre, so that it can rock ----
wt = lambda n: [i * .4 for i in range(int(n / .4) + 1)]
for n, x, y, a, o in BOATS:
    B = Geo(); parts.trees.clear(); i = boat(B, **o); e = bpy.data.objects.new("H " + n, None); W.objects.link(e); e.location = (x * S, y * S, (WL + .05) * S); e.rotation_euler = (0, 0, np.radians(a)); e.empty_display_size = .01; amp = .013 if n == "hero" else .003
    if n == "hero":
        F_ = fir(2.6, 5, "t", W, mt, True); F_.st = [(np.eye(3), np.zeros(3))]
        for kk, d in F_.b.items():
            for v_, f_, c_, s__ in [(np.concatenate(d["V"]), d["F"], np.concatenate(d["C"]), d["S"])]:
                q = B.b.setdefault(kk, dict(V=[], F=[], C=[], S=[], n=0)); q["V"].append(v_ + np.array(i["mast"]) - [0, 0, .5]); q["C"].append(c_); q["F"] += [g_ + q["n"] for g_ in f_]; q["S"] += s__; q["n"] += len(v_)
    for ob in B.build(W, mt, n + " ").values(): ob.parent = e
    ph = hash(n[-1]) % 7; ph = {"o": 0, "2": 1.3, "3": 2.1, "4": 4.0, "5": 5.1, "6": 3.3}[n[-1]]
    for t in wt(46): e.rotation_euler = (amp * math.sin(t * 1.35 + ph) + amp * .4 * math.sin(t * .77 + ph), amp * .35 * math.sin(t * 1.05 + ph), np.radians(a)); e.keyframe_insert("rotation_euler", frame=t * 60)
say("boats")
# ---- trees ----
src = [fir(h, sd, "f", W, mt).build(W, mt, f"fir{i} ") for i, (h, sd) in enumerate([(5.2, 1), (4.2, 2), (3.0, 3)])]; H0 = [5.2, 4.2, 3.0]; cnt = 0
for i in range(1900):
    x, y = rng.uniform(-28, 12), rng.uniform(-6, 28); d = y - float(shore(x)); z = float(land(x, y))
    if d < 3 or x * x + y * y + (z + 3) ** 2 > 28.8 ** 2 or any(abs(x - p_[0]) < p_[2] + 1.7 and abs(y - p_[1]) < p_[3] + 1.9 for p_ in pads): continue
    if d < 17 and rng.random() < .55: continue
    pt = np.array([x, y]); dd = 9.0
    for pa in PATH:
        for a, b in zip(pa[:-1], pa[1:]): a, b = np.array(a), np.array(b); e = b - a; dd = min(dd, np.linalg.norm(pt - a - np.clip((pt - a) @ e / (e @ e), 0, 1) * e))
    if dd < 1.4 or any(np.hypot(x - q[0], y - q[1]) < 1.15 for q in parts.trees): continue
    parts.trees.append((x, y)); j = int(rng.integers(3)); sc = rng.uniform(.65, 1.15); cnt += 1; rz = rng.uniform(0, 7); tl = rng.normal(0, .03, 2)
    for ob in src[j].values(): o = bpy.data.objects.new(ob.name + f".{cnt}", ob.data); W.objects.link(o); o.location = np.array([x, y, z - .15]) * S; o.scale = [sc] * 3; o.rotation_euler = (*tl, rz)
    if cnt > 130: break
for q in src: [bpy.data.objects.remove(o) for o in q.values()]
say("trees", cnt); st = G.build(W, mt, "H ", clip=True); say("meshes"); exec(open("/root/work/christmas/w_harbour/moving.py").read())
tri = {}; [tri.__setitem__(o.data.name, sum(len(p.vertices) - 2 for p in o.data.polygons)) for o in W.all_objects if o.type == "MESH"]; print("TRIANGLES", sum(tri.values()), sorted(tri.items(), key=lambda q: -q[1])[:14])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath="/root/work/christmas/w_harbour/world_new.blend", compress=False); os.replace("/root/work/christmas/w_harbour/world_new.blend", "/root/work/christmas/w_harbour/world.blend"); say("saved")
