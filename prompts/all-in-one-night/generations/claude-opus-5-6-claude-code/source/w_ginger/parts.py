"""houses, church, trees, sweets. Lengths in metres of the globe."""
from geo import *
WHITE = (1, 1, 1); RED = (.52, .012, .014); CREAM = (.86, .82, .74); BLACK = (.012, .009, .009); BROWN = (.17, .062, .018); GOLD = (.72, .42, .10); PINK = (.80, .30, .33); GREEN = (.05, .22, .06); YEL = (.80, .42, .04); BLUE = (.16, .36, .55)
U_ = lambda a, b: float(RNG.uniform(a, b))
# ---- small shapes used many times
def _tmpl(f):
    k = Bag("_t"); CUR.append(np.eye(4)); f(k); CUR.pop(); Bag.all.pop("_t"); V, F, E, R, C = k.arrays(); return V, F, E
def _almond(k):
    a, b, th = U_(.0092, .0108), U_(.0056, .0068), .0017; t = np.linspace(0, 2 * np.pi, 14, endpoint=False); q = 1 + .22 * np.maximum(np.cos(t), 0) ** 6; ox, oy = a * np.cos(t) * q, b * np.sin(t) * (1 - .18 * np.cos(t)); V, E = [], []
    for ro, z in [(0, th * .8), (.70, th), (.94, th * .85), (1, th * .4), (.90, 0)]: V.append(np.stack([ox * ro, oy * ro, 0 * t + z + .0006 * np.sin(2 * t + a * 900) * ro], 1)); E.append(np.full(14, (1 - ro) * b if z > 0 else 0))
    V = np.concatenate(V); i, j = np.meshgrid(np.arange(4), np.arange(14), indexing="ij"); x = i * 14 + j; y = i * 14 + (j + 1) % 14; k.add(V, np.stack([x, x + 14, y + 14, y], -1).reshape(-1, 4), np.concatenate(E), closed=True)
def _bisc(k):
    R = U_(.0074, .0086); pr = [(0, .0032), (R * .72, .0033), (R * .92, .0026), (R, .0014), (R * .90, 0)]; E = np.repeat([.004, .0025, .0009, 0, 0], 18); revolve(k, pr, 18, e=E, wav=lambda a, m: 1 + .05 * np.cos(9 * a) * (m > 0), noise=.0004)
ALM = [_tmpl(_almond) for _ in range(6)]; BIS = [_tmpl(_bisc) for _ in range(5)]
CHOC = [_tmpl(lambda k: rbox(k, (.0135, .0115, .0032), .0011, 4, .0004)) for _ in range(4)]
CRY = [_tmpl(lambda k: rbox(k, (1, U_(.7, 1), U_(.7, 1)), .16, 1, 0)) for _ in range(3)]
def put(bag, tm, M, c=WHITE, r=None):
    V, F, E = tm
    with at(M): bag.add(V, F, E, r, c)
def rot(): return Rz(U_(0, 6.28)) @ Rx(U_(0, 6.28)) @ Ry(U_(0, 6.28))
def cane_col(period, c0=(.88, .86, .82), c1=RED, k=1.0, share=.45):
    def f(L, A): x = (L / period + A / (2 * np.pi) * k) % 1.0; w = S(.0, .05, x) * S(share + .05, share, x); w2 = S(share + .12, share + .14, x) * S(share + .22, share + .20, x) * .9; w = np.maximum(w, w2)[:, None]; return np.asarray(c0) * (1 - w) + np.asarray(c1) * w
    return f
def cane(p, h, r=.0032, hook=.0, yaw=0.0, sides=20, c1=RED, lean=0.0):
    z = np.linspace(-.006, h, 24); P = np.stack([lean * z, 0 * z, z], 1)
    if hook: a = np.linspace(np.pi, .15 * np.pi * -1, 20)[1:]; P = np.concatenate([P, np.stack([hook + hook * np.cos(a) + lean * h, 0 * a, h + hook * np.sin(a)], 1)])
    with at(T(*p), Rz(yaw)): pipe(B("candy"), P, r, sides, step=.0014, noise=.03, cf=cane_col(.011 * r / .0032, c1=c1))
def gumdrop(p, r=.006, c=RED):
    pr = [(0, 1.45), (.38, 1.40), (.62, 1.22), (.78, .85), (.92, .35), (1.0, .10), (.93, -.02), (0, -.02)]
    with at(T(*p), Rx(U_(-.12, .12)), Rz(U_(0, 6))): revolve(B("gum"), np.array(pr) * r, 18, c=c, noise=r * .06)
SWEET = [(.42, .012, .012), (.50, .20, .02), (.05, .22, .05), (.45, .06, .14), (.55, .36, .05), (.20, .05, .22), (.62, .60, .55)]
def sweet(): return SWEET[int(RNG.integers(len(SWEET)))]
def pearl(p, r=.0024, c=(.80, .78, .74), bag="candy"): blob(B(bag), p, r, 9, .03, c=c)
def anise(M, r=.011):
    """star anise: eight open boats with a seed"""
    with at(M):
        for i in range(8):
            q = r * U_(.8, 1.08); x = np.linspace(0, 1, 8)
            with at(Rz(i * np.pi / 4 + U_(-.09, .09))):
                for sd in (-1, 1): pipe(B("cinnamon"), np.stack([x * q, sd * .24 * q * np.sin(np.pi * x ** .8), .0010 + .16 * q * np.sin(np.pi * x * .9)], 1), np.interp(x, [0, .4, 1], [.0014, .0017, .0005]) * r / .011, 6, noise=.15, rr=.1)
                blob(B("candy"), (q * .52, 0, .0018), (.0022 * r / .011, .0012 * r / .011, .0012 * r / .011), 8, .03, c=(.12, .035, .012))
        blob(B("cinnamon"), (0, 0, .001), .0022 * r / .011, 8, .2, rr=.2)
def cinnamon(M, L=.05, r=.0058):
    """rolled bark: two scrolls that meet"""
    with at(M):
        a = np.linspace(0, 2 * np.pi * 1.35, 40); rr = r * (.42 + .58 * a / a[-1]); sec = []
        for sg in (1, -1): sec.append(np.stack([sg * (rr * np.cos(a) * .62 - r * .60), rr * np.sin(a) * .9], 1))
        for q in sec:
            nz = np.linspace(-L / 2, L / 2, max(6, int(L / .004))); th = .0009; tn = np.gradient(q, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; nn = np.stack([-tn[:, 1], tn[:, 0]], 1); ring = np.concatenate([q + nn * th, (q - nn * th)[::-1]]); m = len(ring)
            V = np.concatenate([np.stack([np.full(m, z), ring[:, 0], ring[:, 1]], 1) for z in nz]); sd = int(RNG.integers(999)); V = V + .0007 * np.stack([0 * V[:, 0], pn(V, 60, sd), pn(V, 60, sd + 1)], 1); i, j = np.meshgrid(np.arange(len(nz) - 1), np.arange(m), indexing="ij"); x = i * m + j; y = i * m + (j + 1) % m
            F = [np.stack([x, y, y + m, x + m], -1).reshape(-1, 4)]; h = m // 2; k = np.arange(h - 1)
            for o in (0, (len(nz) - 1) * m): F.append(np.stack([o + k, o + k + 1, o + m - 2 - k, o + m - 1 - k], 1))
            B("cinnamon").add(V, np.concatenate(F), 1, U_(0, 1))
def pretzel_fence(P, zf, h=.022, step=.0105):
    Q = resample(np.asarray(P, float), step); c = (.20, .065, .016)
    for i, (x, y) in enumerate(Q):
        z = zf(x, y); hh = h * U_(.86, 1.12); tl = (U_(-.002, .002), U_(-.002, .002)); pipe(B("candy"), [(x, y, z - .006), (x + tl[0] * .5, y + tl[1] * .5, z + hh * .5), (x + tl[0], y + tl[1], z + hh)], .0016, 8, step=.0028, c=c, noise=.1)
        for _ in range(4): put(B("crystal"), CRY[int(RNG.integers(3))], T(x + U_(-.0016, .0016), y - .0014, z + U_(.002, hh)) @ rot() @ Sc(U_(.0007, .0012)), (.85, .85, .85))
        blob(B("icing"), (x + tl[0], y + tl[1], z + hh + .0004), (.0021, .0021, .0012), 8, .15)
        if i and RNG.random() > .06:
            x0, y0 = Q[i - 1]; z0 = zf(x0, y0)
            for f in (.42, .78): pipe(B("candy"), [(x0, y0 - .001, z0 + h * f), (x, y - .001, z + h * f + U_(-.0015, .0015))], .0011, 7, step=.003, c=c)
# ---- windows, roofs, houses
def window(M, out, kind="amber", lev=0.0, dly=1.0, trim=.0022, mull=1, hot=None, s=.0016, sill=True, dep=.0042):
    out = np.asarray(out, float); lo, hi = out.min(0), out.max(0); hc = ((lo + hi) / 2) if hot is None else np.asarray(hot, float); sg = max(hi[1] - lo[1], .02) * .38; sd = int(RNG.integers(9999))
    cf = lambda e, U: np.stack([np.full(len(U), lev), np.full(len(U), dly), np.exp(-((U - hc) ** 2).sum(1) / (2 * sg * sg))], 1)
    sheet(B(kind), lambda U: poly_sd(U, out) - .0012, (*(lo - .003), *(hi + .003)), s, lambda e, U: -dep - .0012 + .0022 * rnd_prof(e, .004, 2) + .0007 * pn(U, 90, sd), plane(M), cf=cf)
    L3 = lambda P, z: app(np.asarray(M), np.concatenate([np.asarray(P, float), np.full((len(P), 1), z)], 1)); cx = (lo[0] + hi[0]) / 2
    pipe(B("icing"), L3(resample(out, .003, True)[:-1], .0008), trim, 9, closed=True, bead=.16, blen=.005, noise=.16)
    if mull: pipe(B("icing"), L3([(cx, lo[1]), (cx, (lo[1] + hi[1]) / 2), (cx, hi[1])], -.0012), trim * .50, 6, noise=.16)
    for k in range(1, mull + 1): y = lo[1] + (hi[1] - lo[1]) * k / (mull + 1) * 1.02; pipe(B("icing"), L3([(lo[0], y), (cx, y + .0004), (hi[0], y)], -.0012), trim * .50, 6, noise=.16)
    if sill:
        with at(M, T(cx, lo[1] - trim * .8, .0022)): blob(B("icing"), (0, 0, 0), ((hi[0] - lo[0]) * .66, trim * 1.0, .0052), 16, .14); blob(B("icing"), (U_(-.004, .004), trim * .7, .0010), ((hi[0] - lo[0]) * .42, trim * .8, .0034), 12, .2)
def tiles(kind, mp, half, L, frm=0.0):
    sp, wd = dict(almond=(.0115, .0118), biscuit=(.0112, .0148), choc=(.0100, .0140))[kind]; n = int((L - frm) / sp) + 1
    for i in range(n):
        v = L - .004 - i * sp; k = int(2 * half / wd)
        if v < frm: break
        for j in range(k + (i % 2)):
            u = -half + (j + .5 - .5 * (i % 2)) * (2 * half / k) + U_(-.0009, .0009)
            if abs(u) > half + .001 or RNG.random() < .012: continue
            q = np.array([[u, v + U_(-.0009, .0009)], [u, v + .004], [u + .004, v]]); O = mp(q[:1], .0011)[0]; D = mp(q[1:2], .0011)[0] - O; X = mp(q[2:3], .0011)[0] - O; D /= np.linalg.norm(D); X -= D * (X @ D); X /= np.linalg.norm(X); Nn = np.cross(X, D); Nn = Nn if Nn[2] > 0 else -Nn; ti = .17
            D2 = D * math.cos(ti) + Nn * math.sin(ti); N2 = Nn * math.cos(ti) - D * math.sin(ti); M = frame(O + Nn * .0012, D2, np.cross(N2, D2), N2) @ Rz(U_(-.16, .16))
            if kind == "almond": put(B("almond"), ALM[int(RNG.integers(6))], M @ Sc((U_(.92, 1.08), U_(.9, 1.1), 1.0)))
            elif kind == "biscuit": put(B("biscuit"), BIS[int(RNG.integers(5))], M @ Rz(U_(0, 6)), np.array([1, 1, 1]) * U_(.65, 1.05))
            else: put(B("matt"), CHOC[int(RNG.integers(4))], M @ Rz(np.pi / 2), np.array((.060, .022, .010)) * U_(.75, 1.35))
def icicles(O, D, X, L, half, sg):
    """clear boiled sugar that ran from the eave and set: in groups, every length, with a bead at the tip here and there"""
    o = app(CUR[-1], np.array([O], float))[0]; r = np.random.default_rng(abs(int((o[0] * 7919 + o[1] * 104729 + o[2] * 1299709 + sg) * 1000)) % 2 ** 31); u = -half + r.uniform(.002, .012)
    while u < half - .002:
        if r.random() < .72:
            ln = min(float(np.exp(r.normal(math.log(.0160), .5))), .042); r0 = .0015 + ln * .062; g = np.linspace(0, 1, 9); P = np.asarray(O) + np.asarray(D, float) * (L + r.uniform(-.0005, .0025)) + np.asarray(X, float) * u + np.array([0, 0, -.0010]) - np.array([0, 0, 1.0]) * (g * ln)[:, None] + (g ** 2)[:, None] * r.normal(0, .0007, 3); pipe(B("clear"), P, r0 * (1 - g) ** .75 * (1 + .16 * np.sin(g * 9 + u * 900)) + .00035, 8, noise=.10, step=max(ln / 9, .0014), seed=int(r.integers(9999)))
        u += r.uniform(.0035, .0125) if r.random() < .75 else r.uniform(.016, .034)
def roof(w, l, hw, p, oh=.013, eave=.012, style="snow", s=.0026, snow=None, drip=1.0, base="ginger", th=.0065, trims=True, lod=1.0, y0=0.0):
    """saddle roof over a house of width w and length l, ridge along y"""
    zr = hw + w / 2 * math.tan(p) + th * 1.1; L = (w / 2 + eave) / math.cos(p); half = l / 2 + oh; c, sn = math.cos(p), math.sin(p)
    for sg in (-1, 1):
        O = np.array([0, y0, zr]); D = (sg * c, 0, -sn); Nn = (sg * sn, 0, c); X = (0, 1, 0); M = frame(O, X, D, Nn); slab(B(base), rect(-half, 0, half, L), M, th, s, back=True, wob=.0010)
        if lod < 1.2 and l > .06: icicles(O, D, X, L, half, sg)
        mp = roofmap(O, D, Nn, X, L, p); top = roofmap(O + np.array(Nn) * .0034, D, Nn, X, L, p)
        si = .0020 * lod
        if style == "snow": icing(B("icing"), mp, half + .0015, L - .001, L, .0078, si, int(half * 2 / .0125 * drip), (.004, .024), (.0026, .0050), .0045)
        else:
            tiles(style, mp, half, L); f = U_(.28, .5) if snow is None else snow; icing(B("icing"), top, half + .001, L * f, L, .0062, si, int(half * 2 / .015), (.004, L * .30), (.0024, .0046), .010)
            icing(B("icing"), top, half + .001, L + .0012, L, .0050, si, int(half * 2 / .014 * drip), (.003, .022), (.0021, .0041), .0030, vtop=L - .0085)
        if trims:
            for e in (-1, 1):
                v = np.linspace(.002, L - .001, 30); pipe(B("icing"), mp(np.stack([np.full(30, e * (half + .0012)), v], 1), -.001), .0032, 10, bead=.30, blen=.0066, noise=.14)
    yy = np.linspace(-half - .003, half + .003, 24) + y0; pipe(B("icing"), np.stack([.0012 * pn(np.stack([yy, 0 * yy], 1), 40, 3), yy, zr + .0050 + .0012 * pn(np.stack([yy, 0 * yy], 1), 30, 8)], 1), .0072, 12, noise=.22)
    return zr, L, half
def chimney(x, y, z, h=.042, w=.017):
    with at(T(x, y, z)):
        k = int(h / .0095)
        for i in range(k):
            for q in range(4): a = q * np.pi / 2 + (i % 2) * .0; sx, sy = (w * .5, w * .25) if (i + q) % 2 else (w * .5, w * .25); ox, oy = [(-.25, -.25), (.25, -.25), (.25, .25), (-.25, .25)][q]; rbox_at((ox * w, oy * w, i * .0095 + .0045), (w * .49, w * .49, .0088), "ginger", U_(-.05, .05))
        with at(T(0, 0, k * .0095 + .002)): rbox(B("ginger"), (w * 1.28, w * 1.28, .005), .002, 5, .0007)
        blob(B("icing"), (0, 0, k * .0095 + .0066), (w * .66, w * .66, .0062), 18, .18, flat=.35)
        for a in range(5): t = U_(0, 6.28); pipe(B("icing"), [(w * .60 * math.cos(t), w * .60 * math.sin(t), k * .0095 + .006), (w * .68 * math.cos(t), w * .68 * math.sin(t), k * .0095 + .001), (w * .68 * math.cos(t), w * .68 * math.sin(t), k * .0095 - U_(.002, .010))], [.0026, .0022, .0026], 8)
def rbox_at(p, size, bag, yaw=0.0, c=WHITE, r=.0014, n=4, rr=None, nz=.0006):
    with at(T(*p), Rz(yaw)): rbox(B(bag), size, r, n, nz, c, rr)
def swags(M, x0, x1, y, n, d, r=.0015, bag="icing", c=WHITE):
    for i in range(n):
        t = np.linspace(0, 1, 10); a = x0 + (x1 - x0) * i / n; b = x0 + (x1 - x0) * (i + 1) / n; P = np.stack([a + (b - a) * t, y - d * 4 * t * (1 - t) * U_(.8, 1.15), 0 * t + .0010], 1); pipe(B(bag), app(M, P), r, 8, noise=.16, c=c); pearl(app(M, [(a, y, .0024)])[0], .0021, sweet() if RNG.random() < .5 else (.80, .78, .74))
def door(M, cx, w, h, col=None):
    o = arch(cx, 0, w, h); col = col or (.075, .026, .011); slab(B("matt"), o, M @ T(0, 0, .0030), .004, .0018, c=col, b=.0015)
    for k in (-1, 0, 1): pipe(B("matt"), app(M, [(cx + k * w * .24, .003, .0031), (cx + k * w * .24, h * .5, .0031), (cx + k * w * .24, h * (.93 - .06 * abs(k)), .0031)]), .0006, 5, c=(.03, .01, .005))
    pipe(B("icing"), app(M, np.concatenate([resample(o[1:].tolist() + [o[0]], .003), ], 0) @ np.array([[1, 0, 0], [0, 1, 0]]) + [0, 0, .0022]), .0024, 9, bead=.2, blen=.0055, noise=.15); pearl(app(M, [(cx + w * .30, h * .42, .0052)])[0], .0018, GOLD)
def house(M, w=.12, l=.12, hw=.075, p=.85, style="snow", win=(), side=1, lit=0.0, dly=1.0, s=.0026, lod=1.0, chim=True, deco=1, dcol=None, porch=False, timber=False, attic=True):
    """front towards -y; win: number of columns on the front; side windows are automatic"""
    with at(M):
        g = np.array([(-w / 2, 0), (w / 2, 0), (w / 2, hw), (0, hw + w / 2 * math.tan(p)), (-w / 2, hw)]); FR = frame((0, -l / 2, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); dw = min(.030, w * .27); dh = min(.050, hw * .74); dx = float(RNG.choice([0, 0, -w * .24, w * .24])) if w > .1 else 0.0; holes, ws = [], []
        ww = w * .17; wh = min(.030, hw * .42); wy = hw * .34
        for x in ((-w * .31, w * .31) if dx == 0 else ((-np.sign(dx) * w * .06, -np.sign(dx) * w * .33))): ws.append(arch(x, wy, ww, wh) if RNG.random() < .5 else rect(x - ww / 2, wy, x + ww / 2, wy + wh * .9))
        if attic: ws.append(arch(0, hw + w / 2 * math.tan(p) * .16, ww * .95, wh * 1.0))
        slab(B("ginger"), g, FR, .008, s, holes=ws, b=.0035)
        for i, o in enumerate(ws): window(FR, o, "amber", lit * U_(.75, 1.1) if (lit and RNG.random() < .85) else 0.0, dly + i * .13, .0016, int(RNG.integers(1, 3)), s=.0017 * lod)
        for sd in (-1, 1):
            FS = frame((sd * w / 2, 0, 0), (0, sd, 0), (0, 0, 1), (sd, 0, 0)); n = max(1, int(l / .058)); os = [rect(-l / 2 + l * (i + .5) / n - ww * .5, wy, -l / 2 + l * (i + .5) / n + ww * .5, wy + wh * .9) for i in range(n)]; slab(B("ginger"), rect(-l / 2, 0, l / 2, hw + .004), FS, .008, s, holes=os, b=.0035)
            for i, o in enumerate(os): window(FS, o, "amber", lit * U_(.6, 1.0) if (lit and RNG.random() < .6) else 0.0, dly + .3 + i * .2, .0016, 1, s=.002 * lod)
            for e in (-1, 1): pipe(B("icing"), [(sd * w / 2, e * l / 2, z) for z in np.linspace(0, hw + .003, 12)], .0036, 10, bead=.26, blen=.0068, noise=.18)
            if deco: swags(FS, -l / 2 + .005, l / 2 - .005, hw * .93, max(3, int(l / .022)), .006)
        slab(B("ginger"), g, frame((0, l / 2, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), .008, .006, b=.0035)
        door(FR, dx, dw, dh, dcol); rbox_at((dx, -l / 2 - .009, .0016), (dw * 1.5, .018, .005), "biscuit"); rbox_at((dx, -l / 2 - .020, -.0012), (dw * 1.9, .016, .005), "biscuit")
        if timber:
            for x in (-w * .47, -w * .16, w * .16, w * .47): pipe(B("cinnamon"), app(FR, [(x, .001, .0012), (x, hw * .5, .0012), (x, hw, .0012)]), .0024, 7, rr=.4)
            for y in (hw * .995,): pipe(B("cinnamon"), app(FR, [(-w / 2, y, .0014), (0, y, .0014), (w / 2, y, .0014)]), .0027, 7, rr=.5)
        elif deco:
            swags(FR, -w / 2 + .004, w / 2 - .004, hw * .985, max(4, int(w / .021)), .0065)
            if deco > 1:
                for sg in (-1, 1):
                    a = np.linspace(0, 4.6, 26); q = .0095 * (1 - a / 6.2); pipe(B("icing"), app(FR, np.stack([sg * (w * .22 + q * np.cos(a)), hw + w * .20 + q * np.sin(a), 0 * a + .0010], 1)), .0014, 7)
        zr, L, half = roof(w, l, hw, p, style=style, s=s * 1.2, lod=lod)
        if chim: cx = float(RNG.choice([-1, 1])) * w * .24; chimney(cx, U_(-.2, .3) * l, hw + (w / 2 - abs(cx)) * math.tan(p) - .006, U_(.034, .048), .0165)
        if style == "snow" and RNG.random() < .75:
            c1 = sweet(); mpx = [roofmap(np.array([0, 0, zr]), (sg * math.cos(p), 0, -math.sin(p)), (sg * math.sin(p), 0, math.cos(p)), (0, 1, 0), L, p) for sg in (-1, 1)]; k = int(2 * half / .019)
            for mp in mpx:
                for r_ in range(3):
                    for i in range(k + r_ % 2):
                        u = -half + (i + .5 - .5 * (r_ % 2)) * 2 * half / k
                        if abs(u) < half - .003: q = mp(np.array([[u + U_(-.0012, .0012), L * (.24 + .27 * r_)]]), .0072)[0]; (gumdrop(q, .0040, c1 if (i + r_) % 2 else sweet()) if RNG.random() < .5 else pearl(q, .0030, c1))
        elif style != "snow":
            for y in np.linspace(-half + .006, half - .006, max(4, int(2 * half / .017))): (gumdrop((0, y, zr + .0105), .0046, sweet()) if deco else None)
        if porch:
            for sx in (-1, 1): cane((dx + sx * dw * .95, -l / 2 - .021, 0), dh * 1.08, .0026, 0)
            sl = dw * 1.35; mp = roofmap(np.array([dx, -l / 2 + .002, dh * 1.42]), (0, -.9, -.436), (0, -.436, .9), (1, 0, 0), .034, .45); sheet(B("ginger"), lambda U: poly_sd(U, rect(-sl, 0, sl, .034)), (-sl - .003, -.002, sl + .003, .037), .002, lambda e, U: -.002 + .002 * rnd_prof(e, .002, 3), mp, lambda e, U: -.002 - .002 * rnd_prof(e, .002, 3)); icing(B("icing"), mp, sl, .0345, .034, .0055, .0017, 7, (.004, .016), (.002, .004), .003)
        # sugar drift against the walls
        for sx, sy, dxx, dyy in [(-1, -1, 1, 0), (1, -1, 0, 1), (-1, -1, 0, 1)]:
            for q in np.arange(0, (w if dxx else l), .011): blob(B("icing2"), (sx * w / 2 + dxx * q, sy * l / 2 + dyy * q, -.0015), (U_(.006, .011), U_(.005, .009), U_(.003, .0065)), 9, .25)
    return zr
def fir(p, h=.1, style=0, lod=1.0, lean=0.0, bag="green", star=False, balls=False):
    with at(T(p[0], p[1], p[2] - h * .035), Rz(U_(0, 6)), Ry(lean)):
        tone = U_(0, 1); R0 = h * U_(.30, .37); blob(B("icing2"), (0, 0, -.002), (R0 * .55, R0 * .5, .006), 12, .25)
        pipe(B("cinnamon"), [(0, 0, -.004), (0, 0, h * .06), (0, 0, h * .14)], .0042 * h / .1, 8)
        if style == 0:
            nt = max(7, int(h / .0095)); 
            for i in range(nt):
                f = i / (nt - 1); z = h * (.08 + .86 * f); ro = R0 * (1 - f) ** .88 + .0022; n = max(4, int(2 * np.pi * ro / (.0080 * lod))); tw = U_(0, 6)
                for j in range(n):
                    a = 2 * np.pi * j / n + tw + U_(-.1, .1); q = ro * U_(.90, 1.10); x = np.array([.30, .55, .80, 1.0]); dz = np.array([.0022, .0020, -.0006, -.0048]) * (.8 + ro / .02 * .5); V = np.stack([np.cos(a) * q * x, np.sin(a) * q * x, z + dz], 1); pipe(B(bag), V, np.array([.0036, .0046, .0036, .0011]) * U_(.9, 1.1) * (.62 + .45 * ro / R0), (7 if h > .06 else 6) if lod < 1.3 else 5, 4, .20, step=.0032 * lod, noise=.10, rr=tone)
            pipe(B(bag), [(0, 0, h * .90), (0, 0, h * .97), (.0006, 0, h * 1.03)], [.0042, .0026, .0008], 8, 5, .2, rr=tone)
        else:
            nt = h / .0118; t = np.linspace(0, 1, int(nt * 16)); ro = R0 * (1 - t) ** .92; a = t * nt * 2 * np.pi; P = np.stack([ro * .72 * np.cos(a), ro * .72 * np.sin(a), h * (.07 + .93 * t)], 1); pipe(B(bag), P, .0078 * (1 - t) ** .5 * (.6 + .4 * h / .1) + .0009, int(16 / lod ** .5), 6, .24, 90.0, step=.0026 * lod, noise=.08, rr=tone)
        if balls:
            for i in range(int(balls)): f = U_(.05, .85); a = U_(0, 6.28); q = (R0 * (1 - f) ** .88 + .001) * 1.03; pearl((q * math.cos(a), q * math.sin(a), h * (.07 + .86 * f) - .002), U_(.0026, .0042), sweet())
        if star: star_biscuit(T(0, 0, h * 1.03 + .012) @ Rx(np.pi / 2), .014)
def star_stack(p, h, lod=1.0, lean=0.0):
    """fir of star biscuits, big to small, each one turned a little, icing squeezed out between them"""
    with at(T(p[0], p[1], p[2] - .003), Rz(U_(0, 6)), Ry(lean)):
        R0 = h * U_(.36, .42); th = .0056 * U_(.9, 1.1); gp = .0022; n = max(6, int(round(h * .93 / (th + gp)))); pts = int(RNG.choice([5, 6, 6])); green = RNG.random() < .35; tw = U_(0, 6); blob(B("icing2"), (0, 0, 0), (R0 * .7, R0 * .66, .006), 14, .25)
        for i in range(n):
            f = i / (n - 1); R = (R0 * (1 - f) ** .92 + .0052) * U_(.95, 1.05); z = i * (th + gp) + .006; tw += math.pi / pts * U_(.55, 1.2); sd = int(RNG.integers(9999)); s = min(.0017 + R * .022, .0026) * lod; mp = lambda U, w_, z=z, q=(U_(-.05, .05), U_(-.05, .05)): np.c_[U, z + w_ + U @ np.array(q)]
            def df(U, R=R, k=0.0, amp=.27, tw=tw, sd=sd): a = np.arctan2(U[:, 1], U[:, 0]) + tw; return (np.hypot(U[:, 0], U[:, 1]) - R * (1 - amp + amp * np.cos(a * pts)) + k + .0007 * pn(U, 70, sd)) * .82
            sheet(B("biscuit"), df, (-R * 1.05, -R * 1.05, R * 1.05, R * 1.05), s, lambda e, U: th / 2 * rnd_prof(e, th * .55, 2.6) + .0006 * pn(U, 60, sd), mp, lambda e, U: -th / 2 * rnd_prof(e, th * .55, 2.6), c=(U_(.80, 1.05),) * 2 + (U_(.75, 1.0),))
            blob(B("icing"), (0, 0, z - th / 2 - gp * .5), (R * .56, R * .54, gp * 1.5), 14, .30)
            cov = U_(.0, .0035) + R * .10; sheet(B("green" if green and i % 2 == 0 else "icing2"), lambda U: df(U, k=cov) + .0018 * pn(U, 120, sd + 3), (-R, -R, R, R), s, lambda e, U: th / 2 + .0016 * rnd_prof(e, .0018, 2.0) + .0004 * pn(U, 90, sd), mp)
            if RNG.random() < .7:
                for k in range(pts):
                    if RNG.random() < .5: a = (2 * math.pi * k) / pts - tw; q = R * .80; pearl((q * math.cos(a), q * math.sin(a), z + th / 2 + .0018), .0016 + R * .015, sweet())
        star_biscuit(T(0, 0, n * (th + gp) + .015) @ Rx(np.pi / 2), .0105)
def cut_fir(p, h, lod=1.0, yaw=0.0):
    """flat fir cut from the dough, set upright in a lump of icing"""
    with at(T(p[0], p[1], p[2] - .004), Rz(yaw), Rx(U_(-.10, .03))):
        w = h * U_(.30, .36); m = int(RNG.integers(3, 5)); P = [(h * .055, 0), (h * .055, h * .13)]
        for i in range(m): f0, f1 = i / m, (i + 1) / m; P += [(w * (1 - f0 * .72), h * (.13 + .02 + .84 * f0)), (w * (1 - f0 * .72) * .97, h * (.16 + .84 * f0))]; P += [(w * (1 - f0 * .72) * .46 * (1 if i < m - 1 else .0), h * (.13 + .84 * f1))]
        P = np.array(P); P[-1, 0] = .0; Q = np.concatenate([P, (P * [-1, 1])[::-1][1:]]); F = frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); slab(B("ginger"), Q, F, .0068, .0019 * lod, back=True, b=.0030, wob=.0009); blob(B("icing2"), (0, 0, .001), (w * .50, .016, .007), 14, .25)
        z = .0012; L = lambda A: app(F, np.c_[np.asarray(A, float), np.full(len(A), z)])
        for i in range(m): f0 = i / m; y = h * (.185 + .84 * f0); q = w * (1 - f0 * .72) * .80; x = np.linspace(-q, q, 15); pipe(B("icing"), L(np.c_[x, y + h * .020 * np.abs(np.sin(np.linspace(0, 3 * np.pi, 15)))]), .0017, 7, noise=.2); [pearl(app(F, [(u, y + h * .06, .0020)])[0], .0021, sweet()) for u in np.linspace(-q * .45, q * .45, 3 if i < m - 1 else 1)]
        blob(B("icing"), app(F, [(0, h * .955, -.002)])[0], (h * .055, .0056, h * .045), 12, .25)
def meringue(p, h, lod=1.0, lean=0.0):
    """piped egg white, dried in the oven: ridges, a curl on top, browned where it stands out"""
    with at(T(p[0], p[1], p[2] - .003), Rz(U_(0, 6)), Ry(lean)):
        R0 = h * U_(.36, .44); n = max(4, int(h / .017)); t = np.linspace(0, 1, n * 22); ro = R0 * (1 - t) ** .80; a = t * n * 2 * np.pi; P = np.stack([ro * .60 * np.cos(a), ro * .60 * np.sin(a), h * (.06 + .94 * t)], 1); P[-3:, :2] += [[.0004, 0], [.0012, .0003], [.0026, .0006]]
        tone = U_(.7, 1.0); cf = lambda l, A: (lambda b_: np.array([.88, .81, .68]) * (1 - b_) + np.array([.52, .25, .075]) * b_)((tone * S(.0, .9, np.cos(7 * A + 60 * l)) * S(-.6, .2, pn(np.c_[l * 1.0, np.cos(A) * .01], 45, 5)))[:, None])
        pipe(B("tint"), P, .0098 * (1 - t) ** .55 * (.55 + .45 * h / .08) + .0008, int(18 / lod ** .5), 7, .26, 60.0, step=.0026 * lod, noise=.07, cf=cf)
def star_biscuit(M, r=.014, t=.0045, bag="biscuit", rim=True):
    a = np.arange(10) * np.pi / 5 + np.pi / 2; q = np.where(np.arange(10) % 2 == 0, r, r * .47); P = np.stack([q * np.cos(a), q * np.sin(a)], 1); slab(B(bag), P, M @ T(0, 0, t / 2), t, .0014, back=True, wob=.0003, rough=.0004)
    if rim: pipe(B("icing"), app(M, np.concatenate([P * .72, np.full((10, 1), t / 2 + .0004)], 1)), .0010, 7, closed=True)
def man_sd(k, pose=0, girl=False):
    def f(U):
        U = U / k; d = np.linalg.norm(U - (0, .80), axis=1) - .185; d = smin(d, caps_sd(U, (0, .58), (0, .40), .155, .165), .05); al, ar = [((-.36, .60), (.36, .60)), ((-.34, .74), (.36, .50)), ((-.38, .44), (.30, .82))][pose]
        d = smin(d, caps_sd(U, (-.10, .57), al, .085, .092), .05); d = smin(d, caps_sd(U, (.10, .57), ar, .085, .092), .05)
        if girl: d = smin(d, poly_sd(U, [(-.13, .5), (.13, .5), (.30, .16), (-.30, .16)]) - .03, .04)
        ll, lr = ((-.17, .09), (.17, .09)) if pose != 2 else ((-.12, .08), (.26, .20)); d = smin(d, caps_sd(U, (-.07, .34), ll, .10, .098), .05); return smin(d, caps_sd(U, (.07, .34), lr, .10, .098), .05) * k
    return f
def gingerman(M, h=.036, pose=0, girl=False, scarf=RED, s=None):
    k = h; t = h * .13; s = s or h / 30; df = man_sd(k, pose, girl)
    with at(M):
        F = frame((0, -t / 2, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); sheet(B("ginger"), df, (-.55 * k, -.06 * k, .55 * k, 1.06 * k), s, lambda e, U: -t / 2 + t / 2 * rnd_prof(e, t * .55, 2.4), plane(F), lambda e, U: -t / 2 - t / 2 * rnd_prof(e, t * .55, 2.4), r=.75)
        q = lambda P: app(F, np.concatenate([np.asarray(P, float) * k, np.full((len(P), 1), t * .03)], 1)); ln = lambda P, r=.018: pipe(B("icing"), q(smoothline(resample(np.asarray(P, float), .04), 2)), r * k, 6, noise=.12, step=h * .03)
        for y in (.56, .46, .36): pearl(q([(0, y)])[0], .026 * k, scarf)
        for x in (-.065, .065): pearl(q([(x, .84)])[0], .016 * k, (.75, .73, .7))
        ln([(-.075, .755), (0, .725), (.075, .755)], .012)
        for sg in (-1, 1): ln([(sg * .06 - .05, .15), (sg * .13 - .02, .19), (sg * .13 + .02, .15), (sg * .13 + .08, .19)], .015)
        with at(T(0, 0, .655 * k), Sc((1, .62, 1))): pipe(B("matt"), np.stack([.155 * k * np.cos(np.linspace(0, 2 * np.pi, 16, endpoint=False)), .155 * k * np.sin(np.linspace(0, 2 * np.pi, 16, endpoint=False)), 0 * np.arange(16)], 1), .045 * k, 7, closed=True, c=scarf)
        pipe(B("matt"), [(.05 * k, -t * .62, .64 * k), (.075 * k, -t * .72, .54 * k), (.07 * k, -t * .66, .45 * k)], .032 * k, 6, flat=.5, c=scarf)
def bag_objects(names, mats, c, prefix=""):
    """turn bags into Blender meshes"""
    import bpy; out = []
    for nm in list(Bag.all) if names is None else names:
        b = Bag.all.pop(nm, None)
        if b is None or not b.V: continue
        V, F, E, R, C = b.arrays(); m = bpy.data.meshes.new(prefix + nm); m.vertices.add(len(V)); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); m.update(calc_edges=True); m.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        for a, v in (("e", E), ("rnd", R)): m.attributes.new(a, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
        m.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1), np.float32)], 1).astype(np.float32).ravel()); m.materials.append(mats[dict(icing2="icing").get(nm, nm)]); o = bpy.data.objects.new(prefix + nm, m); c.objects.link(o); out.append(o); print(f"{prefix}{nm:10s} {len(F):9d} triangles", flush=True)
    return out
