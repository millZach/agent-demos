"""four finer toys for the belt, each raw and painted, named like the builder's: "<stage><index> <kind>". Modelled in real metres (.26 x .22 x .32 at most), nose to -x or face to -y"""
import sys; sys.path.insert(0, "/root/work/christmas/w_workshop_parts"); from pl import *
WOOD, WD2 = (.62, .40, .19), (.50, .30, .13); RED, GRN, BLU, YEL, CRM, BLK, GLD = (.52, .018, .012), (.018, .19, .05), (.02, .07, .36), (.80, .42, .03), (.80, .72, .56), (.018, .016, .015), (.85, .55, .20)
M = lambda VF, R=None, t=(0, 0, 0), k=1.0: ((VF[0] * k if R is None else VF[0] * k @ np.asarray(R).T) + A(*t), VF[1])
X_ = lambda VF, t=(0, 0, 0): M((VF[0][:, [2, 0, 1]], VF[1]), None, t)      # turned part lying along x
Y_ = lambda VF, t=(0, 0, 0): M((VF[0][:, [1, 2, 0]], VF[1]), None, t)      # lying along y
def disc(r, w, hub=.35): return [(0, -w * .62), (r * hub * .6, -w * .62), (r * hub, -w * .5), (r * hub, -w * .34), (r * .74, -w * .34), (r * .80, -w * .5), (r * .95, -w * .5), (r, -w * .36), (r, w * .36), (r * .95, w * .5), (r * .80, w * .5), (r * .74, w * .34), (r * hub, w * .34), (r * hub, w * .5), (r * hub * .6, w * .62), (0, w * .62)]
def wheel(g, x, y, r, w, col, m, spokes=0, c2=YEL):
    if not spokes: g.add(Y_(lathe_(disc(r, w), 28), (x, y, r)), lambda V: np.where((np.hypot(V[:, 0] - x, V[:, 2] - r) < r * .40)[:, None], A(*c2), A(*col)), m); return
    g.add(Y_(lathe_([(r * .80, -w * .5), (r * .96, -w * .5), (r, -w * .3), (r, w * .3), (r * .96, w * .5), (r * .80, w * .5), (r * .80, -w * .5)], 32), (x, y, r)), col, m); g.add(Y_(lathe_([(0, -w * .8), (r * .20, -w * .7), (r * .24, -w * .4), (r * .24, w * .4), (r * .20, w * .7), (0, w * .8)], 16), (x, y, r)), c2, m)
    for i in range(spokes): a = i * 2 * np.pi / spokes + .2; g.add(tube_([A(x, y, r) + A(math.cos(a), 0, math.sin(a)) * r * q for q in (.15, .5, .85)], (r * .085, r * .06, r * .085), 6), col, m)
def rocking(p):
    g = Acc(); P_, m, W_ = "p paint" if p else "p wood", ("p paint" if p else "p wood"), (lambda c, w=WOOD: c if p else w)
    # carved body, neck, head and legs in one piece
    H = A(-.092, 0, .238); mz = A(-.128, 0, .206)
    def f(P):
        q = P * [1, 1, 1]; d = line(q, [(-.052, 0, .150), (.0, 0, .144), (.054, 0, .152)], (.036, .034, .038), sq=(1, 1.12, 1), k=.02); d = su(d, line(q, [(-.054, 0, .160), (-.078, 0, .200), tuple(H - [.0, 0, .006])], (.034, .024, .021), sq=(1, 1.25, 1), k=.02), .022); d = su(d, line(q, [tuple(H), tuple((H + mz) / 2), tuple(mz)], (.0225, .0165, .0135), sq=(1, 1.2, 1), k=.01), .010)
        for s in (-1, 1):
            d = su(d, line(q, [(-.050, s * .020, .140), (-.074, s * .030, .098), (-.088, s * .034, .040)], (.019, .0115, .0078), k=.01), .014); d = su(d, line(q, [(.052, s * .020, .142), (.070, s * .030, .098), (.086, s * .034, .040)], (.022, .0120, .0078), k=.01), .014); d = np.minimum(d, cap(q, (-.088, s * .034, .040), (-.091, s * .035, .028), .0092, .0105)); d = np.minimum(d, cap(q, (.086, s * .034, .040), (.089, s * .035, .028), .0092, .0105)); d = su(d, cap(q, H + [.006, s * .010, .018], H + [.002, s * .013, .036], .0070, .0036), .005)
        d = np.maximum(d, -(np.abs(q[:, 2] - (mz[2] - .003) - (q[:, 0] - mz[0]) * .3) - .0012) * 1.0 - 0 * d) if False else d; return d
    def paint(P):
        c = np.broadcast_to(A(*CRM), P.shape).copy()
        if not p: return np.broadcast_to(A(*WOOD), P.shape)
        sp = vn(P, 34, 3) + .4 * vn(P, 70, 4); c[(sp > .42) & (P[:, 2] > .10)] = (.20, .19, .19); c[P[:, 2] < .046] = BLK; mu = np.linalg.norm(P - mz, axis=1) < .0165; c[mu] = (.62, .40, .33); return c
    g.add(sdf(f, (-.150, -.052, .012), (.105, .052, .285), .0066), paint, m)
    for s in (-1, 1):
        g.add(ball_(.0046, H + [-.012, s * .0165, .006], 10, 8), BLK if p else WD2, "p paint"); g.add(ball_(.0024, mz + [-.009, s * .0068, .003], 7, 5), (.05, .02, .02) if p else WD2, m)
        # rockers with a painted line
        t = np.linspace(-1, 1, 25); arc = np.stack([.128 * t, 0 * t + s * .036, .0095 + .034 * t ** 2 * np.abs(t) ** .3], 1); V, F = tube_(arc, .0088, 8, False, .62); g.add((V, F), W_(RED), m); g.add(tube_(arc + [0, s * .0052, .0], .0022, 5), W_(YEL, WD2), m)
    for x in (-.075, .075): z = .0095 + .034 * abs(x / .128) ** 2.3 + .008; g.add(tube_([(x, -.036, z), (x, .036, z)], .0062, 8), W_(GRN), m)
    # saddle, blanket, girth, bridle, reins
    a = np.linspace(-1.75, 1.75, 17); bl = [np.stack([0 * a + x, .0405 * np.sin(a), .1445 + .0395 * np.cos(a)], 1) for x in np.linspace(-.026, .034, 7)]; V = np.concatenate(bl); i, j = np.meshgrid(np.arange(6), np.arange(16), indexing="ij"); q = i * 17 + j; F = np.stack([q, q + 17, q + 18, q + 1], -1).reshape(-1, 4); up = V.copy(); up[:, 1:] = (V[:, 1:] - [0, .1445]) * 1.05 + [0, .1445]; g.add((V, F[:, ::-1]), W_(BLU), "p cloth" if p else m); g.add((up, F), lambda P: (np.where(((np.abs(P[:, 0] - .004) > .0255) | (np.abs(P[:, 1]) > .0385))[:, None], A(*YEL), A(*BLU)) if p else A(*WOOD)), "p cloth" if p else m)
    g.add(sdf(lambda P: su(su(ell(P, (.004, 0, .188), (.026, .024, .0085)), ell(P, (.026, 0, .196), (.0085, .021, .0125)), .012), ell(P, (-.018, 0, .197), (.0075, .012, .0115)), .012), (-.034, -.032, .172), (.040, .032, .215), .0042), W_((.30, .075, .02), WD2), "p leather" if p else m); a = np.linspace(0, 2 * np.pi, 25)
    lea = W_((.26, .03, .02), WD2); g.add(tube_(np.stack([0 * a - .008, .0395 * np.cos(a), .1455 + .0375 * np.sin(a)], 1)[:-1], .0030, 5, True, .5), lea, m); d1 = nz(mz - H); u1 = nz(np.cross(d1, [0, 1.0, 0]))
    for q_, r_ in ((.82, .0168), (.10, .0240)): c = H + (mz - H) * q_; g.add(tube_(np.array([c + r_ * (math.cos(v) * A(0, .86, 0) + math.sin(v) * u1) for v in a[:-1]]), .0022, 5, True), lea, m)
    for s in (-1, 1): g.add(tube_(spl([H + (mz - H) * .82 + [0, s * .0145, 0], (-.082, s * .030, .186), (-.040, s * .025, .196), (-.018, s * .004, .206)], 14), .0019, 5), lea, m); g.add(ball_(.0040, H + (mz - H) * .82 + [0, s * .0150, 0], 8, 6), GLD if p else WD2, "p metal" if p else m); g.add(tube_([(.002, s * .040, .150), (.002, s * .043, .118)], .0018, 5), lea, m); g.add(tube_(np.array([(.002 + .008 * math.cos(v), s * .0435, .110 + .008 * math.sin(v)) for v in a[:-1:2]]), .0020, 5, True), GLD if p else WD2, "p metal" if p else m)
    # mane and tail: real hair on the painted one, carved locks on the raw one
    hb = (.115, .052, .022)
    ridge = spl([H + [-.014, 0, .024], H + [.012, 0, .026], (-.062, 0, .216), (-.034, 0, .186)], 22); tail = spl([(.086, 0, .166), (.112, 0, .172), (.124, 0, .140), (.120, 0, .098)], 16)
    if p:
        r = np.random.default_rng(3); L = []
        for i in range(105): b = ridge[r.integers(0, 22)] + r.normal(0, .0022, 3); s = r.choice([-1, 1]); l = r.uniform(.028, .050); q = [b, b + [.010, s * .012, -.002], b + [.016, s * (.022 + r.uniform(0, .006)), -l * .55], b + [.014 + r.normal(0, .004), s * (.024 + r.uniform(0, .005)), -l]]; L.append(tube_(spl(q, 5), np.linspace(.0036, .0009, 5), 3))
        for i in range(60): o_ = r.normal(0, .0055, 3); t = np.linspace(0, 1, 16)[:, None]; L.append(tube_((tail + o_ * (.35 + 1.1 * np.sin(np.pi * t * .8)))[::3], np.linspace(.0038, .0009, 6), 3))
        for v in L: g.add(v, np.array(hb) * r.uniform(.7, 1.4), "p fur", True, True)
    g.add(tube_(ridge + [0, 0, -.004], .0088 if not p else .0062, 7), W_(hb, WD2), "p wool" if p else m); g.add(tube_(tail, np.interp(np.arange(16), [0, 4, 11, 15], [.006, .011, .010, .003]) * (1 if not p else .72), 8), W_(hb, WD2), "p wool" if p else m)
    return g
def engine(p):
    g = Acc(); m = "p paint" if p else "p wood"; met = "p metal" if p else "p wood"; w = lambda c, q=WOOD: c if p else q; gold = w(GLD, WD2); zb = .108
    g.add(box_((.236, .070, .014), (.010, 0, .054), None, .18), w(BLK), m, False); g.add(box_((.228, .080, .007), (.010, 0, .0645), None, .2), w(RED), m, False)
    # boiler with bands and rivets
    g.add(X_(lathe_([(0, -.106), (.030, -.106), (.0395, -.104), (.0425, -.098), (.0425, -.072), (.0405, -.070), (.0405, .036)], 36), (0, 0, zb)), lambda P: w(np.where((P[:, :1] < -.071), A(.05, .05, .055), A(*GRN))) if p else A(*WOOD), m)
    for x in (-.070, -.034, .004, .030): g.add(X_(lathe_([(.0395, -.0032), (.0425, -.0032), (.0430, 0), (.0425, .0032), (.0395, .0032)], 36), (x, 0, zb)), gold, met)
    for i in range(14): a = i * 2 * np.pi / 14; g.add(ball_(.0021, (-.105, .0335 * math.cos(a), zb + .0335 * math.sin(a)), 6, 4), gold, met)
    g.add(X_(lathe_([(0, -.007), (.0060, -.006), (.022, -.0035), (.0265, 0), (.027, .002)], 28), (-.105, 0, zb)), w((.06, .06, .065), WD2), m); g.add(tube_([(-.114, -.014, zb), (-.1135, .014, zb)], .0020, 6), gold, met); g.add(ball_(.0042, (-.113, 0, zb), 10, 8), gold, met)
    # chimney, domes, whistle, lamp
    g.add(lathe_([(.0165, 0), (.0135, .004), (.0105, .009), (.0100, .040), (.0125, .046), (.0200, .064), (.0205, .070), (.0185, .072), (.0150, .070), (.0110, .056), (0, .054)], 28, None, (-.084, 0, zb + .037)), w(BLK, WD2), m); g.add(lathe_([(.0196, 0), (.0216, .001), (.0216, .005), (.0196, .006)], 28, None, (-.084, 0, zb + .101)), gold, met)
    for x, h, k in ((-.050, .026, 1), (-.012, .031, 1.1)): g.add(lathe_([(.0165 * k, 0), (.0140 * k, .004), (.0128 * k, h * .55), (.0100 * k, h * .85), (.0045 * k, h), (0, h * 1.02)], 24, None, (x, 0, zb + .037)), gold if x < -.03 else w(RED, WD2), met if x < -.03 else m)
    g.add(lathe_([(.0030, 0), (.0030, .010), (.0052, .012), (.0052, .022), (.0020, .026), (0, .026)], 12, None, (.020, 0, zb + .038)), gold, met); g.add(box_((.018, .018, .020), (-.104, 0, zb + .050), None, .2), gold, met, False); g.add(X_(lathe_([(0, -.0025), (.0062, -.002), (.0070, 0)], 16), (-.1132, 0, zb + .050)), (.95, .80, .45) if p else WD2, "p paint")
    # cab with windows and a bent roof
    for s in (-1, 1):
        for x in (.043, .097): g.add(box_((.010, .006, .086), (x, s * .041, .110), None, .15), w(RED), m, False)
        g.add(box_((.062, .006, .040), (.070, s * .041, .088), None, .12), w(RED), m, False); g.add(box_((.062, .006, .010), (.070, s * .041, .149), None, .15), w(RED), m, False); g.add(tube_([(x, s * .0445, z) for x, z in ((.0475, .1095), (.0925, .1095), (.0925, .1435), (.0475, .1435))], .0018, 5, True), gold, met); g.add(box_((.040, .002, .020), (.070, s * .0445, .087), None, .2), w(GRN, WD2), m, False)
    g.add(box_((.006, .078, .086), (.041, 0, .110), None, .1), w(RED), m, False); g.add(box_((.060, .078, .004), (.070, 0, .070), None, .1), w((.30, .16, .07)), "p wood", False)
    for y in (-.022, .022): g.add(X_(lathe_([(0, -.0048), (.0105, -.0045), (.0118, -.003), (.0118, 0)], 20), (.0395, y, .128)), (.10, .16, .22) if p else WD2, "p paint")
    a = np.linspace(-1, 1, 9); poly = [(.056 * t, .012 * (1 - t * t)) for t in a] + [(.056 * t, .012 * (1 - t * t) - .006) for t in a[::-1]]; V, F = extrude_(poly, .082); g.add((V[:, [1, 0, 2]] + [.070, 0, .152], F[:, ::-1]), w(BLK), m)
    # wheels with spokes, rods, cylinders, buffers, cowcatcher
    for s in (-1, 1):
        for x in (-.072, -.020, .032): wheel(g, x, s * .047, .0295, .013, w(RED), m, 9, gold if p else WD2)
        wheel(g, .092, s * .047, .0195, .012, w(RED), m, 8, gold if p else WD2); y = s * .0575; g.add(tube_([(-.078, y, .0205), (.038, y, .0205)], .0038, 6, False, .5), w((.60, .60, .62), WD2), met); g.add(tube_([(-.020, y + s * .003, .0205), (-.088, y + s * .003, .052)], .0026, 6), w((.60, .60, .62), WD2), met)
        for x in (-.072, -.020, .032): g.add(ball_(.0044, (x, y + s * .002, .0205), 8, 6), gold, met)
        g.add(X_(lathe_([(0, -.018), (.0105, -.018), (.0115, -.016), (.0115, .016), (.0105, .018), (0, .018)], 20), (-.094, s * .047, .066)), w(GRN), m); [g.add(X_(lathe_([(.0112, -.0015), (.0122, -.001), (.0122, .001), (.0112, .0015)], 20), (-.094 + d, s * .047, .066)), gold, met) for d in (-.012, .012)]
        g.add(X_(lathe_([(0, -.008), (.0085, -.0075), (.0090, -.005), (.0085, -.004), (.0035, -.003), (.0035, .012)], 16), (-.118, s * .026, .054)), gold, met)
    for i in range(7): y = (i - 3) * .0105; g.add(tube_([(-.108, y, .046), (-.128 + abs(i - 3) * .0035, y * 1.05, .010)], .0027, 6), w(RED), m)
    r = np.random.default_rng(4); g.add(box_((.022, .070, .030), (.122, 0, .080), None, .1), w(GRN), m, False); [g.add(box_(r.uniform(.010, .016, 3), (.122 + r.uniform(-.005, .005), r.uniform(-.026, .026), .097 + r.uniform(0, .004)), Rz(r.uniform(0, 3)) @ Rx(r.uniform(-.5, .5)), .22), w((.02, .02, .022), WD2), m, False) for _ in range(14)]
    return g.place(None, (-.004, 0, 0), .93)
def teddy(p):
    g = Acc(); c = A(.46, .235, .085) if p else A(.72, .60, .42); c2 = A(.74, .54, .30) if p else A(.78, .69, .53); HC = A(0, -.004, .204)
    def bod(P): return su(ell(P, (0, .002, .092), (.062, .052, .078)), ell(P, (0, .001, .135), (.047, .040, .046)), .02)
    def hd(P): return su(ell(P, HC, (.058, .052, .052)), ell(P, HC + [0, -.044, -.013], (.027, .024, .021)), .012)
    parts = [(sdf(bod, (-.075, -.065, .005), (.075, .065, .185), .0096), 1), (sdf(hd, (-.07, -.085, .140), (.07, .06, .265), .0084), 1)]
    for s in (-1, 1):
        ear = lambda P: np.maximum(ell(P, HC + [s * .046, .003, .044], (.0215, .0110, .0215)), -ell(P, HC + [s * .047, -.0105, .045], (.0135, .0065, .0135))); parts.append((sdf(ear, HC + [s * .046 - .026, -.012, .020], HC + [s * .046 + .026, .018, .070], .0052), 0)); parts.append((sdf(lambda P: line(P, [(s * .050, -.004, .148), (s * .080, -.022, .112), (s * .078, -.040, .082)], (.0215, .0200, .0195), k=.01), (s * .07 - .055, -.070, .055), (s * .07 + .055, .025, .175), .0080), 1)); parts.append((sdf(lambda P: su(cap(P, (s * .036, -.016, .036), (s * .054, -.062, .029), .0275, .0245), ell(P, (s * .056, -.076, .036), (.0245, .0155, .033)), .012), (s * .05 - .045, -.100, .0), (s * .05 + .045, .020, .075), .0080), 1))
    for k, (vf, _) in enumerate(parts):
        co = lambda P: np.where((np.linalg.norm((P - (HC + [0, -.052, -.013])) / [.027, .024, .021], axis=1) < 1.0)[:, None], c2, c) * (1 + .18 * vn(P, 30, 2)[:, None]); g.add(vf, lambda P: co(P) * .80, "p fur")
        g.fur(vf, (1250, 1150, 210, 480, 480, 210, 480, 480)[k], .0085, .0026, co, k, .55, mess=.38, keep=lambda P: 1.0 - .92 * ((np.linalg.norm((P - (HC + [0, -.062, -.008])) / [.016, .02, .012], axis=1) < 1) | ((P[:, 1] < -.0845) & (P[:, 2] < .07))))
    dk = A(.03, .018, .014)
    for s in (-1, 1):
        g.add(ball_(.0062, HC + [s * .0205, -.0475, .0085], 14, 10), (.045, .018, .008), "p paint"); g.add(ball_(.0017, HC + [s * .0205 - .0022, -.0532, .0115], 6, 5), (.95, .95, .95), "p paint"); P_ = A(s * .056, -.0925, .037); g.add(M(ball_(1.0, (0, 0, 0), 18, 10), np.diag([.0165, .0030, .0225]), P_), c2 * .95, "p cloth"); g.add(M(ball_(1.0, (0, 0, 0), 14, 8), np.diag([.0075, .0032, .0085]), P_ + [0, -.0012, -.008]), A(.42, .17, .09) if p else c * .8, "p cloth"); [g.add(ball_(.0033, P_ + [math.cos(t) * .0105, -.0018, .0075 + math.sin(t) * .0075], 7, 5), A(.42, .17, .09) if p else c * .8, "p cloth") for t in (.35, 1.57, 2.8)]
    n0 = HC + [0, -.0675, -.004]; g.add(sdf(lambda P: su(ell(P, n0 + [0, .001, .002], (.0098, .0062, .0056)), ell(P, n0 + [0, .001, -.003], (.0050, .0056, .0056)), .006), n0 - .014, n0 + .014, .0022), dk, "p leather"); [g.add(tube_(spl(q, 8), .0010, 5), dk, "p leather") for q in ([n0 + [0, -.0010, -.006], n0 + [0, -.0012, -.012], n0 + [0, .0006, -.0165]], [n0 + [0, .0006, -.0165], n0 + [.006, .0012, -.0195], n0 + [.0115, .0045, -.0165]], [n0 + [0, .0006, -.0165], n0 + [-.006, .0012, -.0195], n0 + [-.0115, .0045, -.0165]])]
    # sewn seam on the belly, a patch, a big silk bow
    if p:
        z = np.linspace(.040, .140, 12); g.add(tube_([(0, -.0515 * math.sqrt(max(.02, 1 - ((q - .092) / .080) ** 2)) - .0035, q) for q in z], .0012, 5), (.16, .07, .03), "p cloth")
        rb = lambda P: A(*RED) * (1 + .2 * vn(P, 60, 1)[:, None]); a = np.linspace(0, 2 * np.pi, 28, endpoint=False); g.add(tube_(np.stack([.0435 * np.cos(a), .0390 * np.sin(a) - .002, .1600 + .003 * np.sin(a)], 1), .0075, 6, True, .55), rb, "p cloth")
        for s in (-1, 1): g.add(sdf(lambda P: np.maximum(ell(P, (s * .0235, -.0500, .157), (.0225, .0085, .0170)), -(np.abs(np.abs(P[:, 2] - .157) - .0070) - .0009 - .02 * np.maximum(0, .006 - np.abs(P[:, 0]))) - .0) if False else ell(P, (s * .0235, -.0500, .157), (.0225, .0085, .0170)) + .0016 * np.sin((P[:, 2] - .157) / .0030) * ss(0, .02, np.abs(P[:, 0])), (s * .0235 - .027, -.062, .136), (s * .0235 + .027, -.038, .178), .0042), rb, "p cloth"); g.add(tube_(spl([(s * .004, -.0520, .152), (s * .015, -.0585, .132), (s * .021, -.0585, .108)], 8), np.linspace(.0075, .0110, 8), 6, False, .22), rb, "p cloth")
        g.add(ball_(.0082, (0, -.0540, .156), 12, 8), rb, "p cloth")
    return g
def nutcracker(p):
    g = Acc(); m = "p paint" if p else "p wood"; met = "p metal" if p else "p wood"; w = lambda c, q=WOOD: c if p else q; gold = w(GLD, WD2); skin = w((.74, .43, .26)); T = lambda prof, o, c, mm=None, n=24: g.add(lathe_(prof, n, None, o), c, mm or m)
    g.add(box_((.112, .088, .016), (0, 0, .008), None, .2), w(GRN), m, False); g.add(box_((.098, .074, .007), (0, 0, .0195), None, .25), w(YEL, WD2), m, False)
    for s in (-1, 1):
        T([(0, 0), (.0150, 0), (.0160, .003), (.0145, .010), (.0130, .030), (.0145, .040), (.0150, .043), (.0125, .046), (.0128, .060), (.0140, .080), (0, .080)], (s * .0205, .002, .022), lambda P: np.where((P[:, 2:] < .067), A(*BLK), A(*CRM)) if p else A(*WOOD)); g.add(sdf(lambda P: ell(P, (s * .0205, -.012, .0285), (.0140, .0220, .0095)), (s * .0205 - .018, -.038, .021), (s * .0205 + .018, .012, .040), .0034), w(BLK), m); T([(.0148, 0), (.0160, .0015), (.0148, .003)], (s * .0205, .002, .0635), gold, met)
    coat = lambda P: (np.where(((np.abs(P[:, 0]) < .0065) & (P[:, 1] < 0))[:, None], A(*CRM), A(*RED)) if p else A(*WOOD))
    T([(0, 0), (.0400, 0), (.0440, .003), (.0420, .012), (.0345, .026), (.0330, .031), (.0365, .042), (.0405, .058), (.0400, .068), (.0330, .076), (.0160, .080), (0, .080)], (0, 0, .098), coat, n=36); T([(.0325, 0), (.0365, .001), (.0370, .005), (.0365, .009), (.0325, .010)], (0, 0, .1235), w(BLK, WD2), n=36); g.add(box_((.018, .006, .013), (0, -.0375, .1285), None, .25), gold, met, False)
    for i in range(4): z = .1410 + i * .0088; r_ = np.interp(z - .098, [.031, .042, .058, .068, .076], [.0330, .0365, .0405, .0400, .0330]); [g.add(ball_(.0031, (s * .0125, -r_ * .955, z), 8, 6), gold, met) for s in (-1, 1)]; g.add(tube_([(-.0125, -r_ * .965, z), (0, -r_ * 1.02, z), (.0125, -r_ * .965, z)], .0014, 5), gold, met)
    # arms, shoulders with fringes, sabre
    for s in (-1, 1):
        sh = A(s * .0530, 0, .1640); T([(0, 0), (.0100, 0), (.0118, .004), (.0112, .012), (.0100, .020), (.0110, .040), (.0125, .060), (.0095, .067), (0, .068)], (sh[0], 0, .1000), lambda P: (np.where((P[:, 2:] < .114), A(*CRM), A(*RED)) if p else A(*WOOD)), n=18); g.add(ball_(.0105, (sh[0], -.001, .0945), 14, 10), w(CRM), m); T([(.0118, 0), (.0130, .001), (.0130, .003), (.0118, .004)], (sh[0], 0, .1125), gold, met, 18)
        g.add(M(ball_(1.0, (0, 0, 0), 20, 10), np.diag([.0195, .0175, .0070]), (s * .0490, 0, .1690)), gold, met); [g.add(tube_([(s * .0490 + .0185 * math.cos(a), .0165 * math.sin(a), .1680), (s * .0490 + .0200 * math.cos(a), .0180 * math.sin(a), .1560)], .0016, 4), gold, met) for a in np.linspace(0, 2 * np.pi, 20, endpoint=False)]
    g.add(tube_([(-.0530, -.0120, .0990), (-.0560, -.0360, .1400), (-.0590, -.0480, .1880)], (.0030, .0026, .0008), 6, False, .4), w((.70, .70, .72), WD2), met); g.add(tube_([(-.0530, -.0050, .0860), (-.0530, -.0120, .0990)], .0036, 6), gold, met); g.add(ball_(.0052, (-.0532, -.0125, .1000), 8, 6), gold, met)
    # head: big jaw, moustache, hat
    T([(0, 0), (.0280, 0), (.0315, .003), (.0325, .012), (.0315, .040), (.0300, .044), (0, .044)], (0, 0, .177), skin, n=32); g.add(box_((.0230, .0120, .0170), (0, -.0300, .1880), None, .12), w((.78, .47, .30), WD2), m, False); g.add(box_((.0170, .0030, .0052), (0, -.0368, .1925), None, .15), w((.92, .90, .84), WOOD), m, False); [g.add(box_((.0006, .0034, .0052), (x, -.0369, .1925), None, .1), (.10, .06, .04), "p wood", False) for x in (-.0057, -.0028, 0, .0028, .0057)]
    [g.add(tube_([(s * .0116, -.0325, .1800), (s * .0116, -.0325, .1985)], .0008, 4), (.10, .05, .03), "p wood") for s in (-1, 1)]; g.add(sdf(lambda P: su(ell(P, (0, -.0365, .2040), (.0042, .0075, .0050)), cap(P, (0, -.0310, .2110), (0, -.0370, .2050), .0026, .0036), .004), (-.010, -.050, .194), (.010, -.024, .218), .0018), w((.80, .40, .26), WD2), m)
    for s in (-1, 1):
        g.add(M(ball_(1.0, (0, 0, 0), 12, 8), np.diag([.0052, .0030, .0050]), (s * .0115, -.0300, .2105)), (.93, .92, .88) if p else WOOD, m); g.add(ball_(.0028, (s * .0112, -.0325, .2103), 8, 6), (.02, .06, .16) if p else WD2, m); g.add(tube_(spl([(s * .0055, -.0322, .2170), (s * .0120, -.0310, .2195), (s * .0180, -.0262, .2170)], 7), (.0010, .0018, .0021, .0021, .0019, .0014, .0006), 5), w(BLK, WD2), m); g.add(tube_(spl([(s * .0010, -.0385, .1992), (s * .0090, -.0372, .1985), (s * .0170, -.0320, .2000), (s * .0215, -.0280, .2045)], 9), (.0022, .0032, .0036, .0034, .0030, .0024, .0018, .0012, .0005), 6), w(BLK, WD2), m); g.add(M(ball_(1.0, (0, 0, 0), 10, 6), np.diag([.0048, .0016, .0040]), (s * .0190, -.0262, .2030)), w((.80, .22, .15), WOOD), m)
    T([(0, 0), (.0335, 0), (.0350, .002), (.0345, .010), (.0330, .012), (.0350, .040), (.0385, .066), (.0400, .069), (.0385, .074), (.0100, .078), (0, .078)], (0, .001, .219), lambda P: w(np.where((P[:, 2:] > .2875), A(*RED), A(*BLK))) if p else A(*WOOD), n=36); T([(.0343, 0), (.0362, .001), (.0362, .006), (.0343, .007)], (0, .001, .2215), gold, met, 36); T([(.0383, 0), (.0412, .001), (.0412, .0045), (.0383, .0055)], (0, .001, .2860), gold, met, 36)
    v = np.linspace(.35, np.pi - .35, 10); poly = [(.036 * math.cos(q), -.0215 * math.sin(q)) for q in v] + [(.030 * math.cos(q), -.004 * math.sin(q)) for q in v[::-1]]; V, F = extrude_(poly, .0030); g.add((V[:, [0, 2, 1]] @ Rx(.32).T + [0, -.0150, .2205], F), w(BLK, WD2), m, False); star = [((.0125 if i % 2 == 0 else .0055) * math.sin(i * np.pi / 5), (.0125 if i % 2 == 0 else .0055) * math.cos(i * np.pi / 5)) for i in range(10)]; V, F = extrude_(star, .004); g.add((V + [0, -.0365, .2550], F), gold, met, False); g.add(ball_(.0080, (0, -.0040, .3000), 12, 8), w(RED, WD2), "p wool" if p else m)
    if p:
        r = np.random.default_rng(6); base = lathe_([(.0290, 0), (.0325, .004), (.0325, .036), (.0290, .040)], 28, None, (0, .002, .180)); g.add(base, (.70, .68, .64), "p wool"); g.fur(base, 1300, .0085, .0011, (.86, .84, .80), 3, .8, mess=.35, keep=lambda P: (P[:, 1] > -.004) * 1.0); br = sdf(lambda P: su(ell(P, (0, -.0315, .1760), (.0150, .0080, .0120)), ell(P, (0, -.0300, .1620), (.0085, .0060, .0120)), .008), (-.022, -.046, .144), (.022, -.018, .190), .0036); g.add(br, (.70, .68, .64), "p wool"); g.fur(br, 700, .0100, .0011, (.88, .86, .82), 4, 1.1, mess=.3)
    return g
KINDS = dict(rocking=(0, rocking), engine=(1, engine), teddy=(2, teddy), nutcracker=(4, nutcracker))
def make(c, which="all", rays=14):
    for k, (i, f) in KINDS.items():
        if which != "all" and k not in which.split(","): continue
        for st in (0, 1):
            t = time.time(); g = f(bool(st)); V = np.concatenate(g.V); lo, hi = V.min(0), V.max(0); g.place(None, (-(lo[0] + hi[0]) / 2 if k == "nutcracker" else 0, 0, -lo[2])); s = hi - lo; q = min(1.0, .26 / s[0], .24 / s[1], .34 / s[2]); g.place(None, (0, 0, 0), q); o = g.obj(f"{st}{i} {k}", c, SC, rays); print(o.name, "triangles", sum(len(p.vertices) - 2 for p in o.data.polygons), "size (globe)", np.round(np.array(o.dimensions), 4), "scaled", round(q, 3), "materials", len(o.data.materials), round(time.time() - t, 1), "s", flush=True)
if __name__ == "__main__":
    a = args(only="all", out="toys.blend"); s = clean(); c = coll("TOYS"); make(c, a["only"]); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, a["out"]))
