"""the round timber hall, the cellar under it, the frozen ground, the snow outside"""
from wl import *
cs = lambda a: np.array([math.cos(a), math.sin(a), 0.0]); D2 = np.radians
WIN = D2(39.0); WW = .122                          # window: direction, half width along the wall
STAIR = np.array([-.478, .140]); SR = .066
A0, A1 = D2(-3), D2(183)                           # the wall goes round behind, the glass cuts it at both sides
RI = .722                                          # inside of the timber shell: hall and roof are one ball in the ball
def rw(z): return math.sqrt(RI * RI - z * z)
R0G = (.565, .535)                                 # inner edge of the two galleries
def sh(a, e, dr=0.0): return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]) * (RI + dr)     # on the shell: direction, height angle
SPOTS = []                                         # places for toys: (x, y, z, facing angle, free width)
CELL = -.60                                        # cellar floor
def radial(a): return np.stack([-np.array([-math.sin(a), math.cos(a), 0]), cs(a), [0, 0, 1.0]], 1)     # x along the wall, y outwards, z up (columns)
def hall(W, M):
    r = np.random.default_rng(5)
    # ---- floor: boards to the glass, joists under them
    g = G(1); w = .0225; C, D = [], []
    for y in np.arange(-.72, .66, w):
        L = math.sqrt(max(.775 ** 2 - ZF ** 2 - y ** 2, .001)); x = -L - .02
        while x < L:
            l = r.uniform(.22, .52); l = min(l, L + .02 - x); C.append((x + l / 2, y + w / 2, ZF - .0045 + r.uniform(-.0004, .0004))); D.append((l - .0020, w - .0022, .009)); x += l
    g.boxes(C, D, None, .0011, "floor"); hd = np.array([(c[0] + s * (d[0] / 2 - .007), c[1] + q * .006, ZF + .0002) for c, d in zip(C, D) for s in (-1, 1) for q in (-1, 1)]); g.boxes(hd, (.0030, .0030, .0010), None, .0006, "iron")
    for x in np.arange(-.68, .71, .07): L = math.sqrt(max(.775 ** 2 - .30 ** 2 - x ** 2, .001)); g.box((x, 0, ZF - .026), (.020, 2 * L, .034), "beam", b=.002)
    for y in (-.36, .02, .40): L = math.sqrt(.775 ** 2 - .34 ** 2 - y ** 2); g.box((0, y, ZF - .060), (2 * L, .036, .036), "beam", b=.003)
    g.obj("floor", W, M, clip=True)
    # ---- wall: round logs lying on each other, bent ribs in front of them that go on as rafters
    g = G(2); zs = np.arange(ZF + .012, .37, .0235); t = np.arange(A0, A1 + .001, D2(4)); inw = lambda a, z: abs(a - WIN) < D2(14) and .02 < z < .355
    for i, z in enumerate(zs):
        q0 = rw(z) + .012
        for j in range(0, len(t) - 1, 3):
            a, b = t[j], t[min(j + 3, len(t) - 1)]
            if inw((a + b) / 2, z): continue
            u = np.linspace(a, b, 5); q = .0128 * (1 + .06 * r.normal()); g.tube(np.stack([q0 * np.cos(u), q0 * np.sin(u), 0 * u + z], 1), q, "log", 10)
        for a, sg in ((A0, -1), (A1, 1)): c = cs(a) * q0 + np.array([0, 0, z]); e = np.array([-math.sin(a), math.cos(a), 0]) * sg; g.lathe([(0, 0), (.0118, 0), (.0127, -.0008), (.0127, -.004)], c + e * .0006, "z", "raw", 14, frames(e[None])[0], a=r.random() * .6)
        for sg, e_ in ((-1, WIN - D2(11.4)), (1, WIN + D2(11.4))):
            if .02 < z < .355: u = np.linspace(e_, WIN + sg * D2(15.5), 3); g.tube(np.stack([q0 * np.cos(u), q0 * np.sin(u), 0 * u + z], 1), .0127, "log", 10)
    el = np.linspace(math.asin(ZF / RI), D2(83), 26)
    for a in np.arange(A0, A1 + .01, D2(186 / 12)):
        for i in range(len(el) - 1):
            if inw(a, RI * math.sin(el[i])) or inw(a, RI * math.sin(el[i + 1])): continue
            g.beam(sh(a, el[i], -.011), sh(a, el[i + 1], -.011), .020, .024, "beam", .0018, None, sh(a, (el[i] + el[i + 1]) / 2), .0025)
        for k, z in enumerate(GA):
            if not (k and abs(a - WIN) < D2(14)): g.beam(cs(a) * (rw(z - .07) - .02) + np.array([0, 0, z - .070]), cs(a) * (rw(z) - .090) + np.array([0, 0, z - .014]), .013, .013, "beam", .0015)
    # ---- galleries: joists, boards, edge beam, posts, railing
    st = math.atan2(STAIR[1], STAIR[0])
    for k, z in enumerate(GA):
        gaps = [(WIN - D2(14), WIN + D2(14)), (st - D2(9), st + D2(9))] if k == 1 else []; r0 = R0G[k]; R1 = rw(z) + .004; w3 = (R1 - r0 - .012) / 3
        for a in np.arange(A0, A1, D2(1.8)):
            m = a + D2(.9)
            if any(p < m < q for p, q in gaps): continue
            R_ = radial(m); [g.box(cs(m) * (r0 + .012 + w3 * (v + .5)) + np.array([0, 0, z - .004 + r.uniform(-.0003, .0003)]), ((r0 + .012 + w3 * (v + .5)) * D2(1.8) - .0011, w3 - .001, .008), "floor", R_, .001) for v in range(3)]
        cut = [A0] + [v for p in gaps for v in p] + [A1]
        for lo, hi in zip(cut[::2], cut[1::2]):
            u = np.linspace(lo, hi, int((hi - lo) / D2(3)) + 2); X = np.stack([np.stack([rr * np.cos(u), rr * np.sin(u), 0 * u + zz], 1) for rr, zz in ((r0 - .005, z - .030), (r0 - .005, z - .002), (r0 - .002, z + .001), (r0 + .010, z + .001), (r0 + .013, z - .002), (r0 + .013, z - .030), (r0 - .005, z - .030))]); g.grid(X, "oak", False, .5, False, loc=np.stack([np.broadcast_to(u * .5, X.shape[:2]), X[..., 2], 0 * X[..., 2] + z], -1))
            X = np.stack([np.stack([rr * np.cos(u), rr * np.sin(u), 0 * u + zz], 1) for rr, zz in ((r0 - .0055, z - .021), (r0 - .0060, z - .012), (r0 - .0055, z - .010))]); g.grid(X, "gold", True, .5)
            q = r0 + .002; g.tube(np.stack([q * np.cos(u), q * np.sin(u), 0 * u + z + .088], 1), .0050, "oak", 8); g.tube(np.stack([q * np.cos(u), q * np.sin(u), 0 * u + z + .012], 1), .0032, "oak", 6)
            for a in np.arange(lo + D2(1), hi, D2(1.8)): g.lathe([(.0022, .012), (.0030, .022), (.0044, .034), (.0026, .046), (.0036, .050), (.0026, .054), (.0024, .070), (.0032, .078), (.0022, .086)], cs(a) * q + np.array([0, 0, z]), "z", "oak", 8)
            for a in np.linspace(lo, hi, max(2, int((hi - lo) / D2(18.6)) + 1)): c = cs(a) * q + np.array([0, 0, z]); g.box(c + (0, 0, .048), (.012, .012, .100), "beam", radial(a), .0015); g.lathe([(.0075, .098), (.0080, .101), (.0040, .104), (.0066, .110), (.0066, .114), (.0040, .119), (0, .121)], c, "z", "gold", 14)
    for a in np.arange(A0, A1 + .01, D2(186 / 8)):
        g.lathe([(.0125, ZF), (.0125, ZF + .012), (.0095, ZF + .016), (.0085, ZF + .10), (.0078, -.055), (.0110, -.048), (.0130, -.036), (.0130, -.030)], cs(a) * (R0G[0] + .006), "z", "oak", 14)
        if abs(a - WIN) > D2(14) and abs(a - st) > D2(9): g.lathe([(.0095, .001), (.0095, .012), (.0070, .016), (.0062, .16), (.0090, .180), (.0100, .195)], cs(a) * (R0G[1] + .036), "z", "oak", 12)
        for s in (-1, 1): e = np.array([-math.sin(a), math.cos(a), 0]) * s; g.beam(cs(a) * (R0G[0] + .006) + (0, 0, -.085), cs(a) * (R0G[0] + .006) + e * .050 + (0, 0, -.030), .010, .010, "beam", .0015)
    g.obj("wall and galleries", W, M, clip=True)
    # ---- shelves
    g = G(3); bays = np.arange(A0, A1 + .01, D2(186 / 12)); RS = (.652, .688, .628)
    for i in range(len(bays) - 1):
        a, b = bays[i], bays[i + 1]; m = (a + b) / 2; R_ = radial(m)
        for k, (z0, z1) in enumerate(((ZF, -.035), (0, .190), (.225, .345))):
            hw = RS[k] * math.sin((b - a) / 2) - .013; rr = RS[k] * math.cos((b - a) / 2) - .022
            if abs(m - WIN) < D2(19) and k > 0: continue
            if k == 0 and i in (6, 7, 8) and abs(cs(m)[0] * .6 + .30) < .12: continue     # the forge stands there
            n = (5, 4, 2)[k]; h = (z1 - z0) / n
            for s in (-1, 1): g.box(cs(m) * rr + R_[:, 0] * s * hw + np.array([0, 0, (z0 + z1) / 2]), (.004, .044, z1 - z0), "pine", R_, .0008)
            g.box(cs(m) * (rr + .020) + np.array([0, 0, (z0 + z1) / 2]), (2 * hw, .003, z1 - z0), "beam", R_, .0006)
            for j in range(n + 1):
                z = z0 + j * h + (.004 if j == 0 else 0); g.box(cs(m) * rr + np.array([0, 0, z]), (2 * hw, .044, .0036), "pine", R_, .0008); g.box(cs(m) * (rr - .0215) + np.array([0, 0, z + .0024]), (2 * hw, .0014, .0050), "pine", R_, .0005)
                if j < n:
                    x = -hw + .010
                    while x < hw - .010:
                        s = r.uniform(.72, .98) * min(1, h / .036); wd = .0215 * s; o = cs(m) * (rr - r.uniform(.002, .010)) + R_[:, 0] * x; SPOTS.append((o[0], o[1], z + .0019, m - np.pi / 2, s, k)); x += wd * r.uniform(.94, 1.12)
                        if r.random() < .75: o = cs(m) * (rr + .012) + R_[:, 0] * (x - wd * .5); SPOTS.append((o[0], o[1], z + .0019, m - np.pi / 2, s * 1.05, k))
    # the ladder on its rail at the first gallery
    u = np.linspace(D2(112), D2(180), 24); g.tube(np.stack([.640 * np.cos(u), .640 * np.sin(u), 0 * u + .178], 1), .0022, "brass", 8)
    for a_, z0, z1, r0, r1 in ((D2(148), .001, .184, .602, .640), (D2(22), ZF, -.055, .550, .600)):
        e = np.array([-math.sin(a_), math.cos(a_), 0]); [g.beam(cs(a_) * r0 + e * s * .015 + (0, 0, z0), cs(a_) * r1 + e * s * .013 + (0, 0, z1), .0050, .0030, "oak", .0008) for s in (-1, 1)]
        for q in np.arange(.08, .97, .115): c = cs(a_) * (r0 + (r1 - r0) * q) + np.array([0, 0, z0 + (z1 - z0) * q]); g.rod(c - e * .015, c + e * .015, .0017, "oak", 7)
        [g.lathe([(0, -.002), (.0050, -.002), (.0050, .002), (0, .002)], cs(a_) * r1 + e * s * .013 + (0, 0, z1), "z", "brass", 12, frames(cs(a_)[None])[0]) for s in (-1, 1)]
    g.obj("shelves", W, M, clip=True)
    # ---- window: tall, arched, bent with the wall, old panes
    g = G(4); R_ = radial(WIN); T = lambda x, y, z: cs(WIN) * (rw(z) * math.cos(x / .7) + .004 + y) + R_[:, 0] * x + np.array([0, 0, z]); z0, z1 = .030, .245; top = lambda x: z1 + math.sqrt(max(WW ** 2 - x ** 2, 0)) * .82
    ar = [T(-WW, 0, z) for z in np.linspace(z0, z1, 8)] + [T(-WW * math.cos(v), 0, z1 + .82 * WW * math.sin(v)) for v in np.linspace(0, np.pi, 17)[1:-1]] + [T(WW, 0, z) for z in np.linspace(z1, z0, 8)]; g.tube(np.array(ar), .0095, "oak", 8, .6); g.box(T(0, -.012, z0 - .004), (2 * WW + .03, .044, .010), "oak", R_, .002)
    for x in np.linspace(-WW, WW, 6)[1:-1]: g.tube(np.array([T(x, 0, z) for z in np.linspace(z0, top(x), 9)]), .0021, "beam", 6)
    for z in np.arange(z0 + .036, z1 + .07, .036): x = WW if z < z1 else math.sqrt(max(WW ** 2 - ((z - z1) / .82) ** 2, 0)); g.tube(np.array([T(v, 0, z) for v in np.linspace(-x, x, 7)]), .0019, "beam", 6)
    x = np.linspace(-WW, WW, 41); X = np.stack([np.stack([T(q, .001, z0 + (top(q) - z0) * v) for q in x]) for v in np.linspace(0, 1, 50)]); fx = np.minimum((np.linspace(0, 1, 50)[:, None]), 1 - np.abs(x / WW)[None]); g.grid(X, "pane", False, 1 - np.clip(fx * 3, 0, 1) * .9)
    for q in (-1, 1):                              # curtains with folds, candles on the sill
        v = np.linspace(0, 1, 26); X = np.stack([np.stack([T(q * (WW + .012 - .034 * v_ * (1 - .55 * math.exp(-((h_ - .35) / .16) ** 2))), -.016 - .0045 * math.cos(v_ * 26), z0 + .012 + (z1 + .075 - z0) * h_) for v_ in v]) for h_ in np.linspace(0, 1, 24)]); g.grid(X, "cloth", True, 0.0, c=(.30, .015, .02))
    g.rod(T(-WW - .025, -.016, z1 + .088), T(WW + .025, -.016, z1 + .088), .0026, "gold", 10); [g.lathe([(0, 0), (.0030, 0), (.0027, .015 + .004 * i), (0, .0155 + .004 * i)], T(-.05 + .045 * i, -.018, z0 + .001), "z", "paper", 10, c=(.85, .78, .62)) for i in range(3)]; fl = [T(-.05 + .045 * i, -.018, z0 + .0215 + .004 * i) for i in range(3)]
    g.obj("window", W, M)
    # ---- roof: boards on the ribs, purlins, a ring at the top
    g = G(5); U_ = np.linspace(math.asin(.350 / RI), D2(86), 17)
    for i in range(len(U_) - 1):
        n = max(5, int(26 * math.cos(U_[i])) + 1); aa = np.linspace(A0, A1, n + 1) + (0 if i % 2 else D2(3)); aa[0], aa[-1] = A0, A1
        for j in range(n):
            v = np.linspace(aa[j] + .0008, aa[j + 1] - .0008, 5); d = (U_[i + 1] - U_[i]) * .02; X = np.array([[sh(q, e, dr) for q in v] for e, dr in ((U_[i] + d, .012), (U_[i] + d, .001), (U_[i + 1] - d, .001), (U_[i + 1] - d, .012), (U_[i] + d, .012))]); L = np.array([[((q - v[0]) * .6, .02 * (k in (2, 3)), .01 * (k in (0, 3))) for q in v] for k in range(5)]); g.grid(X, "oak", False, r.uniform(.1, .75), False, loc=L)
            for e_ in (0, -1): V = X[:4, e_]; g.add(V, [(0, 1, 2, 3) if e_ else (3, 2, 1, 0)], "raw", False, .3)
    for e in D2(np.array([38.0, 54.0, 70.0])): v = np.linspace(A0, A1, 40); g.tube(np.array([sh(a, e, -.029) for a in v]), .0085, "oak", 8)
    g.lathe([(.075, .655), (.082, .664), (.082, .684), (.070, .692)], (0, 0, 0), "z", "beam", 32); g.lathe([(0, .668), (.075, .668)], (0, 0, 0), "z", "oak", 24); g.obj("roof", W, M, clip=True)
    # snow on the roof, a narrow band of night, snow and firs between wall and glass
    g = G(6); u = np.linspace(D2(30), D2(90), 40); a = np.linspace(A0 + D2(.3), A1 - D2(.3), 130); q = np.array([[sh(a_, u_, .022 + .024 * S(D2(30), D2(38), u_)) for a_ in a] for u_ in u]); q += (vn(q, 14, 3, 3) * .008)[..., None] * q / np.linalg.norm(q, axis=2, keepdims=True); q2 = np.array([[sh(a_, u_, .012) for a_ in a] for u_ in u]); g.grid(q, "snow", True); g.grid(np.stack([q[:, 0], q2[:, 0]]), "snow"); g.grid(np.stack([q[:, -1], q2[:, -1]]), "snow", flip=True); g.grid(np.stack([q[0], q2[0]]), "snow", flip=True)
    a = np.linspace(A0 - D2(.6), A1 + D2(.6), 160); X = np.array([[(lambda q_, z: (q_ * math.cos(a_), q_ * math.sin(a_), z))(.742 + .047 * v, -.045 - .050 * v + .020 * float(vn(np.array([math.cos(a_), math.sin(a_), v * .1]), 5, 2, 3))) for a_ in a] for v in np.linspace(0, 1, 9)]); g.grid(X, "nightsnow", True, flip=True)
    for i, sg in ((0, 1), (-1, -1)):               # the snow bank, cut by the glass: a few snowfalls on each other, frozen ground below
        for h0, h1, mt, k_ in ((0.0, .45, "nightsnow", 0), (.45, 1.0, "earth", 2)):
            zz = np.linspace(h0, h1, 12); Y = np.array([[(lambda z: (math.copysign(rw(max(z, ZF)) + .020 + (math.sqrt(.7865 ** 2 - z * z) - rw(max(z, ZF)) - .020) * v, X[0, i, 0]), X[0, i, 1] - .004 - .010 * math.sin(np.pi * (h - h0) / (h1 - h0)) ** .6, z))((X[int(v * 8), i, 2]) * (1 - h) - .300 * h) for v in np.linspace(0, 1, 9)] for h in zz]); Y[..., 1] -= .006 * vn(Y, 30, 40 + k_, 3); g.grid(Y, mt, True, flip=sg > 0)
    for i in range(60): a_ = r.choice([-1, 1]) * r.uniform(-.04, .4); a_ = a_ if i % 2 else np.pi + a_; l = r.gamma(2.0, .008); g.lathe([(0, -l), (.0009, -l * .7), (.0021, -.002), (.0023, .003)], cs(a_) * (rw(.352) + .026) + np.array([0, 0, .350]), "z", "ice", 6)
    g.obj("snow outside", W, M, clip=True)
    o = ball("night", .7825, W, M["night"], 128, 96); q = o.data; import bmesh; b = bmesh.new(); b.from_mesh(q); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.y < -.05 or v.co.z < -.2 or v.co.z > .60], context="VERTS"); b.to_mesh(q); b.free(); o.visible_shadow = False; o.visible_diffuse = False
    # ---- spiral stairs, two storeys, brass and iron
    g = G(7); c = np.array([*STAIR, 0]); n = 40; z = np.linspace(ZF, GA[1], n + 1)[1:]; a = D2(-60) + np.arange(n) * D2(24)
    g.lathe([(.0090, ZF), (.0090, ZF + .008), (.0055, ZF + .012), (.0055, GA[1] + .10), (.0080, GA[1] + .104), (.0080, GA[1] + .112), (0, GA[1] + .118)], c, "z", "brass", 14); hp = []
    for i in range(n):
        for (r0, w0, w1) in ((.006, .010, .036),): e, p = cs(a[i]), np.array([-math.sin(a[i]), math.cos(a[i]), 0]); q = [c + e * r0 - p * w0 / 2, c + e * r0 + p * w0 / 2, c + e * SR + p * w1 / 2, c + e * SR - p * w1 / 2]; V = np.array([v + (0, 0, z[i]) for v in q] + [v + (0, 0, z[i] - .0045) for v in q]); g.add(V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "oak", False, None, V @ np.stack([e, p, [0, 0, 1]], 1)); g.rod(c + e * .061 + (0, 0, z[i]), c + e * .061 + (0, 0, z[i] + .080), .0014, "iron", 6); hp.append(c + e * .061 + (0, 0, z[i] + .082))
    g.tube(spline(np.array(hp), 260), .0030, "gold", 8, .5); g.tube(spline(np.array(hp) - (0, 0, .088), 260), .0036, "iron", 6, .5); g.obj("spiral stairs", W, M)
    # ---- forge behind the great wheel: brick, hood, embers
    g = G(8); o = np.array([-.300, .400, ZF]); C, D = [], []
    for i in range(9):
        for j in range(-5, 6):
            for q in range(2):
                if q == 0 or abs(j) == 5: C.append(o + (j * .0205 + (i % 2) * .010 - .005, -.052 + (.04 if q else 0), .0055 + i * .0105)); D.append((.0195, .0105 if q == 0 else .07, .0095))
    C = np.array(C); ok = ~((np.abs(C[:, 0] - o[0]) < .045) & (C[:, 2] < ZF + .055)); g.boxes(C[ok], np.array(D)[ok], None, .0014, "brick"); g.box(o + (0, 0, .046), (.205, .092, .088), "mortar"); g.box(o + (0, -.004, .098), (.236, .118, .010), "stone", b=.003)
    for i in range(36):
        v = i / 36; wd = .095 - .058 * min(1, v * 1.8); z = .190 + v * .40; q = -.030 + .018 * min(1, v * 1.8); n = max(2, int(wd * 2 / .020)); w = 2 * wd / n
        for j in range(n + i % 2): x = -wd + w * (j + (.0 if i % 2 else .5)); x0, x1 = max(-wd, x - w / 2), min(wd, x + w / 2); g.box(o + ((x0 + x1) / 2, q, z), (x1 - x0 - .001, .012, .0102), "brick", b=.0012)
        [g.box(o + (s * (wd - .006), q + .034, z), (.012, .056, .0102), "brick", b=.0012) for s in (-1, 1)]
    g.box(o + (0, -.034, .186), (.226, .016, .014), "beam", b=.002); [g.box(o + (s * .100, .01, .143), (.014, .070, .084), "brick") for s in (-1, 1)]; g.ell(o + (0, -.004, .102), (.075, .042, .020), "ember", nz=.35, seed=4, seg=40, rings=14); [g.ell(o + (r.normal(0, .035), r.normal(-.004, .018), .108 + r.uniform(0, .010)), r.uniform(.003, .008), "coal" if r.random() < .5 else "ember", nz=.5, seed=i, seg=8, rings=5) for i in range(46)]
    g.obj("forge", W, M)
    return dict(flames=fl)
def cellar(W, M):
    r = np.random.default_rng(9); g = G(20)
    # vault of bricks along the glass behind, flagstones, foundation
    C, R_, D = [], [], []
    for i, z in enumerate(np.arange(CELL + .004, ZF - .016, .0112)):
        q = math.sqrt(.770 ** 2 - z * z) - .055; n = int(q * np.pi * 1.06 / .0245)
        for j in range(n): a = D2(-5) + (j + .5 * (i % 2)) / n * D2(190); C.append(cs(a) * q + np.array([0, 0, z])); R_.append(radial(a)); D.append((.0232, .012, .0102))
    g.boxes(C, D, np.array(R_), .0014, "brick"); u = np.linspace(D2(-6), D2(186), 60); z = np.linspace(CELL - .02, ZF - .011, 14); g.grid(np.array([[(( math.sqrt(.770 ** 2 - z_ * z_) - .050) * math.cos(a), (math.sqrt(.770 ** 2 - z_ * z_) - .050) * math.sin(a), z_) for a in u] for z_ in z]), "mortar", True)
    for y in np.arange(-.50, .46, .052):
        x = -.50 + r.uniform(0, .04)
        while x < .52:
            w = r.uniform(.045, .085)
            if math.hypot(x + w / 2, y) < .53: g.box((x + w / 2, y, CELL - .008 + r.uniform(-.0012, .0012)), (w - .003, .049, .018), "stone", b=.003)
            x += w
    for x in (-.300, 0, .300):                       # brick piers with arches between them carry the hall
        for y in (-.30, .12):
            for i, z in enumerate(np.arange(CELL + .006, ZF - .078, .0118)): g.boxes([(x + s * .0125, y + t * .0125, z) for s in (-1, 1) for t in (-1, 1)], (.0240, .0240, .0108), None, .0014, "brick")
    hs, ris = .1255, .052; Ra = (hs * hs + ris * ris) / (2 * ris); z0 = ZF - .130; za = math.asin(hs / Ra)      # flat arches from pier to pier, bricks on edge, wall above them
    for xc in (-.450, -.150, .150, .450):
        inn = lambda x, z: x * x + .09 + z * z < .762 ** 2
        for a in np.linspace(-za, za, 25):
            p = (xc + (Ra + .012) * math.sin(a), -.30, z0 + ris - Ra + (Ra + .012) * math.cos(a))
            if inn(p[0], p[2]): g.box(p, (.0098, .050, .025), "brick", Ry(a), .0012)
        for i, z in enumerate(np.arange(z0 + .004, ZF - .062, .0112)):
            for x in np.arange(-.150 + (i % 2) * .0122, .151, .0244):
                if (x ** 2 + (z - z0 - ris + Ra) ** 2) > (Ra + .029) ** 2 and abs(x) < .148 and inn(xc + x, z): g.box((xc + x, -.30, z), (.0232, .044, .0102), "brick", b=.0012)
    g.obj("cellar walls", W, M, clip=True)
    g = G(21)
    # beside the cellar: the ground cut open, stones and roots in it, the snow lies on top
    for a0, sg in ((D2(-4), 1), (D2(184), -1)):
        z = np.linspace(-.215, CELL - .012, 46); w = np.linspace(0, 1, 16); X = np.array([[(lambda q: (q * math.cos(a0), q * math.sin(a0), z_))((math.sqrt(.770 ** 2 - z_ * z_) - .062 if z_ < -.30 else rw(max(z_, ZF)) + .010) * (1 - v) + math.sqrt(RG ** 2 - z_ * z_) * v) for v in w] for z_ in z]); X[..., 1] -= .012 * vn(X, 16, 3, 3); g.grid(X, "earth", True, flip=sg < 0)
        for i in range(70): z_ = r.uniform(CELL, -.24); q = math.sqrt(RG ** 2 - z_ * z_) - r.uniform(.004, .060); s = r.uniform(.005, .015); g.ell((q * math.cos(a0), q * math.sin(a0) - .004, z_), (s, s * .6, s * .75), "stone", Ry(r.uniform(0, 3)), 10, 7, .35, i)
        for i in range(9): z_ = -.22; q = r.uniform(.66, .73); P = [(q * math.cos(a0), q * math.sin(a0) - .010, z_)]; [P.append((P[-1][0] + r.normal(-.004 * sg, .008), P[-1][1], P[-1][2] - r.uniform(.012, .026))) for _ in range(6)]; g.tube(spline(P, 24), np.linspace(.0022, .0004, 24), "log", 5)
    g.obj("ground beside", W, M, clip=True)
    # boilers with fire doors, a chimney, pipes along the ceiling
    g = G(22); fires = []
    for x, R0, m in ((-.420, .084, "copper"), (.150, .102, "bronze")):
        o = np.array([x, .02, CELL + .036 + R0]); g.lathe([(0, -.262), (R0 * .55, -.258), (R0 * .9, -.246), (R0, -.232), (R0, .20), (R0 * .6, .225), (0, .23)], o, "y", m, 48); [g.lathe([(R0, 0), (R0 + .0035, .0008), (R0 + .0035, .0112), (R0, .012)], o + (0, y, 0), "y", "brass", 48) for y in (-.226, -.10, .02, .14)]
        for t in np.linspace(0, 2 * np.pi, 28, endpoint=False): g.ell(o + np.array([math.cos(t) * R0 * .93, -.2475, math.sin(t) * R0 * .93]), .0026, "steel", seg=8, rings=5)
        g.plate(np.array([(math.cos(t) * .036, math.sin(t) * .030) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)]), np.array([(math.cos(t) * .026, math.sin(t) * .021) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)]), 0, .010, "iron"); g.V[-1] = g.V[-1]
        for q in range(8): g.V[-1 - q] = g.V[-1 - q] + o + np.array([0, -.268, -.024])
        firebox(g, o + np.array([0, -.268, -.024])); fires.append(o + np.array([0, -.29, -.024])); [g.rod(o + (s, -.2925, -.024 - math.sqrt(.029 ** 2 - s * s)), o + (s, -.2925, -.024 + math.sqrt(.029 ** 2 - s * s)), .0015, "iron", 7) for s in (-.0195, -.0117, -.0039, .0039, .0117, .0195)]
        door = o + np.array([.046, -.292, -.024]); (m == "bronze") and g.lathe([(0, 0), (.034, 0), (.036, .002), (.036, .006), (0, .008)], door + (.024, -.022, 0), "z", "iron", 24, frames(np.array([[.65, -.75, 0]]))[0]); g.lathe([(0, 0), (.015, 0), (.0165, .002), (.0165, .006), (.014, .007), (0, .007)], o + (0, -.268, .034), "y", "brass", 24, np.diag([1.0, 1, 1])); g.lathe([(0, 0), (.0135, 0), (.0135, .0008), (0, .0008)], o + (0, -.2692, .034), "y", "paper", 24, c=(.42, .36, .25)); [g.box(o + (.0110 * math.cos(v), -.2696, .034 + .0110 * math.sin(v)), (.0030, .0005, .0007), "iron", Ry(-v), .0001) for v in np.linspace(-.6, 3.7, 11)]; g.lathe([(.0165, -.004), (.0180, -.003), (.0165, 0), (.0140, -.001)], o + (0, -.268, .034), "y", "gold", 24); g.box(o + (.003, -.2700, .038), (.0014, .0006, .011), "paint", Ry(.6), .0002, 0, RED_)
        [g.box(o + (s * R0 * .62, y, -R0 * .95), (.018, .030, .050), "brick") for s in (-1, 1) for y in (-.19, 0, .15)]; g.lathe([(.022, 0), (.022, .012), (.017, .016), (.017, .14)], o + (0, .05, R0 * .92), "z", m, 20)
    run_ = [(( -.420, -.12, -.42), (-.420, -.12, -.365), (-.30, -.13, -.350), (-.10, -.16, -.350), (.02, -.12, -.350), (.10, -.12, -.352), (.235, -.12, -.36), (.265, -.12, -.40), (.268, -.12, -.59)), ((-.46, -.20, -.352), (-.20, -.205, -.352), (.10, -.21, -.352), (.52, -.20, -.352)), ((-.40, -.36, -.348), (0, -.365, -.348), (.40, -.36, -.348)), ((.150, -.14, -.41), (.150, -.14, -.37), (.20, -.17, -.366), (.30, -.18, -.366), (.44, -.16, -.37), (.47, -.12, -.44), (.47, -.12, -.56))]
    for P, q, m in zip(run_, (.0085, .0065, .0050, .0075), ("copper", "brass", "copper", "iron")): X = spline(P, 90); g.tube(X, q, m, 12, .6); [g.lathe([(q, -.004), (q * 1.45, -.0035), (q * 1.45, .0035), (q, .004)], X[i], "z", "brass", 14, frames((X[min(i + 1, 89)] - X[i - 1])[None])[0]) for i in range(8, 88, 16)]
    for o in ((.268, -.130, -.47), (.30, -.193, -.366), (-.33, -.215, -.352)): g.tube(np.array([(o[0] + .014 * math.cos(t), o[1] - .008, o[2] + .014 * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 21)]), .0022, "paint", 6, 0.0, True); g.C[-1] = np.broadcast_to(np.array(RED_), g.C[-1].shape); [g.beam((o[0] - .013 * math.cos(t), o[1] - .008, o[2] - .013 * math.sin(t)), (o[0] + .013 * math.cos(t), o[1] - .008, o[2] + .013 * math.sin(t)), .002, .002, "iron", .0004) for t in (.4, 1.97)]
    g.obj("boilers", W, M, clip=True)
    # coal: heap, barrow, bucket. Right: shelves with crates, barrels, jars
    g = G(23)
    for i in range(1500): a_ = r.uniform(0, 6.28); q = .125 * math.sqrt(r.random()); h = .062 * (1 - q / .125) ** .9; p = np.array([-.232 + q * .52 * math.cos(a_), -.215 + q * .52 * math.sin(a_), CELL + .003 + h * r.uniform(.75, 1.0)]); s = r.uniform(.0045, .0105); g.ell(p, (s, s * .8, s * .7), "coal", Rz(r.uniform(0, 6)) @ Rx(r.uniform(0, 3)), 7, 4, .45, i)
    for i in range(60): p = (r.normal(-.27, .04), r.normal(-.30, .030), CELL + .004); s = r.uniform(.002, .006); g.ell(p, s, "coal", nz=.4, seed=i, seg=6, rings=4)
    spots = []
    for a_ in (D2(18), D2(42), D2(-8)):
        R_ = radial(a_); q = .455; z0, z1 = CELL + .004, CELL + .200
        for s in (-1, 1): [g.box(cs(a_) * (q + y) + R_[:, 0] * s * .082 + np.array([0, 0, (z0 + z1) / 2]), (.007, .007, z1 - z0), "beam", R_) for y in (-.024, .024)]
        for j in range(4):
            z = z0 + .012 + j * .060; g.box(cs(a_) * q + np.array([0, 0, z]), (.172, .058, .005), "pine", R_); x = -.070
            while x < .072 and j < 3:
                k = r.integers(0, 3); o = cs(a_) * (q - .004) + R_[:, 0] * x + np.array([0, 0, z + .0025])
                if k == 0: h = r.uniform(.020, .036); g.box(o + (0, 0, h / 2), (.030, .034, h), "pine", R_ @ Rz(r.normal(0, .06))); [g.box(o + (0, 0, h * f) - cs(a_) * .0175, (.031, .002, .004), "oak", R_) for f in (.15, .85)]; x += .036
                elif k == 1: g.lathe([(0, 0), (.0085, 0), (.0100, .003), (.0100, .020), (.0070, .025), (.0070, .028), (0, .028)], o, "z", "paint", 14, a=0.0, c=[(.42, .10, .03), (.10, .22, .06), (.50, .30, .05), (.25, .03, .06)][r.integers(0, 4)]); g.lathe([(0, .028), (.0078, .028), (.0078, .032), (0, .032)], o, "z", "brass", 14); x += .023
                else: barrel(g, o + np.array([0, 0, .0135]), .0125, .034, R_ @ Ry(np.pi / 2) if False else R_); x += .032
    for p, s in (((.362, -.275, CELL + .034), 1.0), ((.425, -.215, CELL + .034), 1.05), ((.392, -.245, CELL + .100), .95), ((.300, -.375, CELL + .028), .8), ((-.06, -.43, CELL + .026), .72)): barrel(g, np.array(p), .029 * s, .066 * s, Rz(r.uniform(0, 6)))
    g.obj("cellar store", W, M, clip=True)
    return fires
RED_ = (.55, .02, .015)
def firebox(g, o):
    """round mouth of a furnace, .026 deep: iron ring, dark sides, burning coal, a sheet of flame at the back"""
    c = np.array([1.0, 1, 1]); g.lathe([(.029, 0), (.029, -.026), (.0305, -.0275), (.0365, -.0275), (.038, -.026), (.038, 0)], o, "y", "iron", 40); t = np.linspace(0, 2 * np.pi, 41); X = np.array([[(q * math.cos(a), -.0015, q * math.sin(a)) for a in t] for q in (0.0001, .008, .016, .023, .029)]) + o; g.grid(X, "firebox", True, (X[..., 2] - o[2]) / .058 + .5); k = np.random.default_rng(3)
    for i in range(26): x = k.uniform(-.024, .024); g.ell(o + (x, k.uniform(-.020, -.004), -math.sqrt(.029 ** 2 - x * x) + k.uniform(.002, .0065)), k.uniform(.0030, .0052), "ember" if i % 3 else "coal", nz=.5, seed=i, seg=8, rings=5)
def barrel(g, o, q, h, R):
    v = np.linspace(-1, 1, 11); wob = lambda t: 1 + .012 * np.cos(t * 14); g.lathe([(0, -h / 2 + .002 * h / .066)] + [(q * (1 - .20 * x * x), x * h / 2) for x in v] + [(0, h / 2 - .003)], o, "z", "oak", 28, R, True, None, wob); [g.lathe([(q * (1 - .20 * x * x) * 1.012, x * h / 2 - h * .035), (q * (1 - .20 * x * x) * 1.035, x * h / 2 - h * .03), (q * (1 - .20 * x * x) * 1.035, x * h / 2 + h * .03), (q * (1 - .20 * x * x) * 1.012, x * h / 2 + h * .035)], o, "z", "iron", 28, R) for x in (-.80, -.36, .36, .80)]
