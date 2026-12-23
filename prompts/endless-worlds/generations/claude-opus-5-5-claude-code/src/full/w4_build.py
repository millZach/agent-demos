"""World 4 helper: houses and monasteries, in metres. Fronts face -y. Battered walls, black window surrounds, timber galleries, gilded roofs, and snow on all of it."""
from w4_geo import *
from w1_geo import _hash
Z3 = np.zeros(3)

# ---------------------------------------------------------------- snow and roofs
def pillow(g, w, d, z, th=.55, t=(0, 0), seed=0, mat='cap', over=.18, M=None, rough=.16):
    """A slab of settled snow with rounded, drooping edges."""
    nx, ny = max(6, min(26, int(w / .7))), max(6, min(26, int(d / .7))); a = np.sin(np.linspace(-1, 1, nx) * math.pi / 2); b = np.sin(np.linspace(-1, 1, ny) * math.pi / 2); U, V = np.meshgrid(a, b, indexing='ij'); X, Y = U * (w / 2 + over), V * (d / 2 + over)
    e = np.clip(1 - np.abs(U) ** 8, 0, 1) ** .5 * np.clip(1 - np.abs(V) ** 8, 0, 1) ** .5; n = noise3(p3(X * .42 + seed, Y * .42, seed * 1.7), 3).reshape(X.shape); Z = z - .12 + (th + .12) * e * (1 + rough * 2.2 * n) ; P = np.stack([X, Y, Z], -1); g.add(grid(P.transpose(1, 0, 2)), mat, M, [*t, 0])
def gablecap(g, w, L, z, rise, th=.5, t=(0, 0), seed=0, M=None, over=.12, bare=0.0):
    """Snow on a low gabled roof: ridge along y, slopes to +-x. bare > 0 lets the lower part of one slope show."""
    n, m = 30 if bare > 0 else 18, max(6, min(30, int(L / (.5 if bare > 0 else .8)))); u = np.sin(np.linspace(-1, 1, n) * math.pi / 2); v = np.sin(np.linspace(-1, 1, m) * math.pi / 2); U, V = np.meshgrid(u, v, indexing='ij'); X, Y = U * (w / 2 + over), V * (L / 2 + over); nz = noise3(p3(X * .4 + seed * 3.1, Y * .4, seed), 5).reshape(X.shape)
    e = np.clip(1 - np.abs(U) ** 10, 0, 1) ** .5 * np.clip(1 - np.abs(V) ** 10, 0, 1) ** .5; base = z + rise * (1 - np.abs(U)); Z = base - .10 + (th * (1 + .5 * nz) + .10) * e
    if bare > 0: n2 = noise3(p3(X * 1.3 + seed * 5.3, Y * .55, seed + 9), 8).reshape(X.shape); k = ss(.0, .16, U * (1 if seed % 2 else -1) - (1 - bare) + .42 * nz + .20 * n2) * e; Z = Z - k * (th + .25)
    g.add(grid(np.stack([X, Y, Z], -1).transpose(1, 0, 2)), 'cap', M, [*t, 0])
def eaves(g, w, d, z, n, rng, lo=.25, hi=1.3, r=.07, sides=(0, 1, 2, 3)):
    """Icicles along the edge of a w x d roof."""
    for k in sides:
        L, D = (w, d) if k % 2 == 0 else (d, w); m = int(n * L / (w + d)); x = np.sort(rng.uniform(-L / 2, L / 2, m)); h = rng.uniform(lo, hi, m) * (.4 + .9 * np.abs(np.sin(x * .9 + k))); R = rotz(k * math.pi / 2)
        for a, b in zip(x, h): g.add(lathe([(1e-3, -b), (r * .45, -b * .55), (r * (1 + .3 * b), 0)], 5), 'ice', R, R @ [a, -D / 2, 0] + [0, 0, z])
def curved_roof(g, w, d, z, h, over=1.6, ridge=.45, mat='goldroof', lift=.9, snow=.35, seed=0, tip=True, hip=.55):
    """Hip roof with sagging slopes and corners that turn up. ridge = share of the long side the ridge takes."""
    rng = np.random.default_rng(seed); turn = d > w; R0 = rotz(math.pi / 2) if turn else np.eye(3); W, D = (d, w) if turn else (w, d); W2, D2 = W / 2 + over, D / 2 + over; rl = W2 * ridge; nv = 9
    def surf(x0, x1, y0, y1, n):      # (u along the eave, v from the eave up) for one slope; corners of the eave at x0..x1
        pass
    for sg in (0, 1):
        for long_ in (True, False):
            Le, Lr = (W2, rl) if long_ else (D2, 0.0); run = D2 if long_ else W2 - rl; nr = max(6, int(Le * 2 / .62)); u = np.linspace(-1, 1, nr * 2 + 1); v = np.linspace(0, 1, nv); U, Vv = np.meshgrid(u, v); X = U * (Le + (Lr - Le) * Vv); Y = (D2 if long_ else W2) - run * Vv; pz = Vv ** 1.55 * .78 + Vv * .22; cor = np.abs(U) ** 5 * (1 - Vv) ** 2; Z = z + h * pz + lift * cor + .07 * (np.arange(nr * 2 + 1) % 2)[None] * (1 - .3 * Vv); X = X * (1 + .035 * cor)
            P = np.stack([X, -Y, Z], -1); A = R0 @ rotz(math.pi * sg + (0 if long_ else math.pi / 2)); V, F = grid(P); row = np.repeat(np.arange(nv - 1), nr * 2); r = _hash(np.tile(np.arange(nr * 2) // 4, nv - 1).astype(np.int64), row.astype(np.int64), seed + 7 * sg + 3 * long_); g.add((V, F), mat, A, rnd=r)
            lo = P[0]; g.add(grid(np.stack([lo - [0, 0, .34], lo - [0, 0, .02]])), 'trim', A, rnd=.3); g.add(grid(np.stack([np.c_[lo[:, 0] * .84, lo[:, 1] + over * .95, np.full(len(lo), z - .75)], lo - [0, 0, .34]])), 'timber', A, rnd=.4)      # fascia and soffit
            if snow > 0:      # what the wind left on the slope
                k = noise3(p3(X * .28, Y * .28, sg * 3.0 + long_ + seed), 9).reshape(X.shape); top = ss(.02, .30, k + .42 * Vv - .30 + snow * .6) * np.clip(1 - np.abs(U) ** 12, 0, 1); Pn = np.stack([X, -Y, Z - .16 + .44 * top], -1); g.add(grid(Pn), 'cap', A)
            c0, c1 = P[0, 0], P[-1, 0]; m = 7; cv = P[:, 0]; g.add(tube(cv + [0, 0, .12], .16, 5, caps=True), 'gold', A, rnd=.5)
            q = cv[0] - (cv[1] - cv[0]) * .25 + [0, 0, .2]; g.add(tube([cv[0] + [0, 0, .1], q + [0, 0, .25], q + [0, 0, .9]], [.16, .12, .03], 5), 'gold', A, rnd=.5)
    top = z + h; g.add(cbox(-rl - .1, rl + .1, -.24, .24, top - .15, top + .42, .08), 'gold', R0)
    if tip:
        for x in ((-rl, 0, rl) if rl > 1.4 else (0,)): finial(g, np.array([R0 @ [x, 0, 0]])[0] + [0, 0, top + .35], 1.0 if x == 0 else .62)
    return top
def finial(g, p, s=1.0): g.add(lathe(np.array([(.34, 0), (.46, .18), (.30, .34), (.18, .55), (.38, .85), (.44, 1.05), (.30, 1.28), (.13, 1.45), (.17, 1.62), (.07, 1.85), (.04, 2.5), (1e-3, 2.7)]) * s, 9), 'gold', t=p)
def shed_roof(g, w, L, z, rise, t=(0, 0), M=None, seed=0, snow=.5, bare=0.0, over=.0):
    """Low shingled gable on poles, weighted with stones, under snow. Ridge along y."""
    M = np.eye(3) if M is None else M; t = np.array([*t, 0.0]); rng = np.random.default_rng(seed); n = 7
    for sg in (-1, 1):
        v = np.linspace(0, 1, n); m = max(3, int(L / 1.1)); u = np.linspace(-L / 2, L / 2, m + 1); U, Vv = np.meshgrid(u, v); X = sg * (w / 2) * (1 - Vv); Z = z + rise * Vv + .05 * ((np.arange(n) % 2)[:, None]); P = np.stack([X, U, Z], -1); V, F = grid(P if sg < 0 else P[:, ::-1]); g.add((V, F), 'shingle', M, M @ t, rnd='each')
    for y in (-L / 2 + .05, L / 2 - .05): g.add(tube([[-w / 2, y, z - .08], [0, y, z + rise - .08], [w / 2, y, z - .08]], .12, 4), 'timber', M, M @ t)
    if snow > 0: gablecap(g, w, L, z + .06, rise, snow, seed=seed, M=M, t=tuple((M @ t)[:2]), bare=bare)
    for q in range(int(w * L / 9)): x, y = (rng.integers(-2, 3) * .19 + rng.normal(0, .012)) * w, rng.uniform(-.46, .46) * L; zz = z + rise * (1 - abs(x) / (w / 2)); r = rng.uniform(.17, .34); g.add(ball(r, 8, 5, (1, rng.uniform(.8, 1.3), .72)), 'stone', M, M @ (t + [x, y, zz + (snow * rng.uniform(.75, 1.05) if snow else .1)]))

# ---------------------------------------------------------------- walls and windows
def _win(w=1.15, h=1.7, kind=0):
    """Window on a wall whose outside is -y: black surround wider at the foot, deep pane, stepped timber head, pleated valance."""
    g = Geo(1); a, b = w / 2, w / 2 * 1.02; s = .30; V = np.array([[-b - s * 1.25, -.05, -.14], [b + s * 1.25, -.05, -.14], [a + s, -.05, h + .10], [-a - s, -.05, h + .10]]); g.add((V, [np.array([[0, 1, 2, 3]])]), 'black', rnd=.5)
    g.add(box(-a, a, -.09, -.05, 0, h), 'glass', rnd=0.0); g.add(bar(0, -.11, h / 2, .07, .06, h), 'timber'); g.add(bar(0, -.11, h * .62, w, .06, .07), 'timber')
    for q in (-1, 1): g.add(bar(q * a, -.12, h / 2, .09, .10, h), 'timber')
    g.add(box(-a - s * 1.4, a + s * 1.4, -.34, 0, -.26, -.12), 'stone'); g.add(box(-a - .25, a + .25, -.30, 0, h + .10, h + .22), 'trim', rnd=.1); g.add(box(-a - .42, a + .42, -.46, 0, h + .22, h + .36), 'timber'); g.add(box(-a - .55, a + .55, -.62, 0, h + .36, h + .46), 'stone')
    g.add(ball(.5, 8, 4, (w * 1.15, .5, .34)), 'cap', t=[0, -.28, h + .48]); g.add(ball(.5, 7, 3, (w * .95, .30, .2)), 'cap', t=[0, -.2, -.1])
    if kind: g.add((np.array([[-a - .2, -.5, h + .22], [a + .2, -.5, h + .22], [a + .2, -.54, h - .18], [-a - .2, -.54, h - .18]]), [np.array([[3, 2, 1, 0]])]), 'cloth', rnd=.2)
    return g
WIN = [_win(), _win(kind=1), _win(.8, 1.2), _win(1.5, 2.0, 1)]
for _g in WIN: _g.keep = True
def slit():
    g = Geo(2); g.add(box(-.16, .16, -.05, 0, 0, .8), 'black'); return g
SLIT = slit()
def block(g, w, d, z0, z1, mat, c=(0, 0), b=.07, rows=None, win=0, band=None, rng=None, faces=(0, 1, 2, 3), snow=.5, yaw=0.0, parapet=True, step=2.9, dens=.9):
    """Battered block. rows: heights (from z0) of window rows. band = height of the dark brushwood band under the parapet. Returns the roof level."""
    rng = rng or np.random.default_rng(int(w * 100 + d * 10 + z1)); H = z1 - z0; R = rotz(yaw); c3 = np.array([*c, 0.0]); lo, hi = rect(w, d), rect(w - 2 * b * H, d - 2 * b * H); g.add(prism(lo, z0, z1, hi, caps=False), mat, R, c3, rnd=rng.random()); wt, dt = w - 2 * b * H, d - 2 * b * H
    if band:
        q = lambda z: rect(w - 2 * b * (z - z0), d - 2 * b * (z - z0)); zb = z1 - band
        for zz, m, e, hh in ((zb - .22, 'trim', .18, .22), (zb, 'penbe', .10, band - .5), (z1 - .5, 'trim', .24, .2), (z1 - .3, 'stone', .42, .3)): p = mould(q(zz), [(0, zz), (e, zz), (e, zz + hh), (0, zz + hh)]); g.add(p, m, R, c3, rnd=.35)
        for k in faces:      # gilded roundels on the band
            L, D = ((wt, dt) if k % 2 == 0 else (dt, wt)); A = R @ rotz(k * math.pi / 2); n = max(1, int(L / 4.2))
            for i in range(n): g.add(ball(.34, 8, 5, (1, .3, 1)), 'gold', A, c3 + A @ [(i + .5) / n * L - L / 2, -D / 2 - .18 - b * band / 2, z1 - band * .52])
    elif parapet: g.add(mould(hi, [(0, z1 - .35), (.22, z1 - .3), (.22, z1), (-.5, z1)]), 'stone', R, c3)
    g.add(prism(rect(wt, dt), z1 - .6, z1 - .08), 'stone', R, c3)
    if snow: pillow(g, wt, dt, z1 - .05, snow, t=tuple(c3[:2]), seed=int(rng.integers(99)), M=R, over=.12)
    for j, zr in enumerate(rows if rows is not None else []):
        for k in faces:
            L, D = ((w, d) if k % 2 == 0 else (d, w)); L = L - 2 * b * zr - 2.2; n = int(L / step)
            if n < 1: continue
            A = R @ rotz(k * math.pi / 2); tilt = np.array([[1, 0, 0], [0, 1, b], [0, -b, 1.0]]); xs = (np.arange(n) - (n - 1) / 2) * L / n; keep = rng.random(n) < dens
            for x in xs[keep]: g.put(WIN[win if np.isscalar(win) else win[j % len(win)]], A @ tilt, c3 + A @ [x, -D / 2 + b * zr, z0 + zr], rshift=float(rng.random()))
    return z1
def gallery(g, w, z, h, dp, M, t, rng, snow=True, strut=True):
    """Timber gallery hung on a wall (outside -y): posts, lattice, painted beams, little roof, struts down to the wall."""
    t = np.asarray(t, float); P = Geo(int(rng.integers(1 << 30))); P.add(box(-w / 2, w / 2, -dp, .3, z - .25, z), 'timber', rnd=.3); P.add(box(-w / 2 + .1, w / 2 - .1, -dp + .25, .2, z, z + h), 'black', rnd=.2); n = max(2, int(w / 1.35)); x = np.linspace(-w / 2 + .1, w / 2 - .1, n + 1)
    for a in x: P.add(box(a - .10, a + .10, -dp - .02, -dp + .18, z, z + h), 'timber', rnd=.6)
    for a, b_ in zip(x[:-1], x[1:]): P.add(box(a + .1, b_ - .1, -dp + .05, -dp + .12, z, z + .95), 'trim', rnd=(.15 if int((a + 50) / 1.35) % 2 else .5)); P.add(box(a + .22, b_ - .22, -dp + .20, -dp + .24, z + 1.05, z + h - .35), 'glass')
    for q, m in ((z + .95, 'timber'), (z + h - .28, 'trim'), (z + h - .08, 'timber')): P.add(box(-w / 2 - .1, w / 2 + .1, -dp - .12, -dp + .2, q, q + .18), m, rnd=.08)
    V = np.array([[-w / 2 - .5, -dp - .8, z + h + .05], [w / 2 + .5, -dp - .8, z + h + .05], [w / 2 + .4, .2, z + h + .75], [-w / 2 - .4, .2, z + h + .75]]); P.add((V, [np.array([[0, 1, 2, 3]])]), 'shingle')
    if snow: u, v = np.meshgrid(np.sin(np.linspace(-1, 1, 12) * 1.57), np.sin(np.linspace(-1, 1, 7) * 1.57), indexing='ij'); e = np.clip(1 - u ** 8, 0, 1) ** .5 * np.clip(1 - v ** 8, 0, 1) ** .5; P.add(grid(np.stack([u * (w / 2 + .55), -dp - .85 + (v + 1) / 2 * (dp + 1.0), z + h + .08 + .7 * (v + 1) / 2 + .42 * e], -1).transpose(1, 0, 2)), 'cap')
    if strut:
        for a in x[::2]: P.add(rod([a, -dp + .2, z - .2], [a, .1, z - dp * 1.25 - .4], .10, 4), 'timber')
    for a in rng.uniform(-w / 2, w / 2, int(w * 1.2)): hh = rng.uniform(.3, 1.1); P.add(lathe([(1e-3, -hh), (.03, -hh * .5), (.07, 0)], 4), 'ice', t=[a, -dp - .8, z + h + .06])
    g.put(P, M, t)
def stairs(g, a, b, w, mat='stone', rail=True):
    """Straight flight from a (foot) to b (head)."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; H = d[2]; L = math.hypot(*d[:2]); n = max(3, int(H / .42)); e = np.array([d[0], d[1], 0]) / L; s = np.array([-e[1], e[0], 0]); M = np.c_[s, e, [0, 0, 1]]
    if np.linalg.det(M) < 0: M[:, 0] *= -1
    for i in range(n): g.add(box(-w / 2, w / 2, i / n * L, (i + 1) / n * L + .05, i / n * H - 1.2, (i + 1) / n * H), mat, M, a, rnd=.5); g.add(box(-w / 2 * .96, w / 2 * .96, i / n * L + .04, (i + .8) / n * L, (i + 1) / n * H, (i + 1) / n * H + .05), 'cap', M, a)
    if rail:
        for q in (-1, 1): P = np.array([a + M @ [q * w / 2, 0, 0], b + M @ [q * w / 2, 0, 0]]); g.add(tube(P + [0, 0, .75], .22, 4, caps=True), mat); g.add(tube(P + [0, 0, 1.0], .20, 5, caps=True), 'cap')

# ---------------------------------------------------------------- crags
def crag(g, r0, r1, z0, z1, seed, n=72, m=26, sq=(1, 1), t=(0, 0), rough=1.0, mat='rock', ledges=5.0, pw=1.0):
    """A weathered rock stump: r0 at the foot, r1 at the top."""
    a = np.arange(n) * TAU / n; v = np.linspace(0, 1, m); A, Vv = np.meshgrid(a, v); r = r0 + (r1 - r0) * Vv ** pw; Z = z0 + (z1 - z0) * Vv; c, s = np.cos(A), np.sin(A); k = 1 / max(r0, r1); q = p3(c * 2.2, s * 2.2, Z * k * 1.3); n1 = fbm3(q, seed, 4).reshape(A.shape); n2 = ridged3(q * 2.1, seed + 5, 3).reshape(A.shape); st = Z / ledges + 1.2 * noise3(q * .8, seed + 8).reshape(A.shape); f = st - np.floor(st)
    r = r * (1 + rough * (.20 * n1 + .16 * (n2 - .55) + .06 * ss(.0, .8, f) - .03)); X, Y = r * c * sq[0] + t[0], r * s * sq[1] + t[1]; Zz = Z + rough * .10 * r0 * n1 * Vv * (1 - Vv) * 2; V, F = grid(np.stack([X, Y, Zz], -1), wrap_v=True); g.add((V, F), mat); o = len(V) - n
    g.add((np.r_[V[o:], [[t[0], t[1], z1 + .02 * r1]]], [np.array([[i, (i + 1) % n, n] for i in range(n)])]), mat); pillow(g, r1 * 1.5 * sq[0], r1 * 1.5 * sq[1], z1 + .1, .7, t=t, seed=seed)
def mast(g, p, h, rng, dar=True):
    """Tall pole with a long vertical prayer flag (darchor)."""
    p = np.asarray(p, float); g.add(tube([p, p + [0, 0, h]], [.12, .06], 5, caps=True), 'timber'); g.add(lathe([(.1, 0), (.22, .15), (.08, .4), (1e-3, .7)], 6), 'gold', t=p + [0, 0, h])
    if dar:
        a = rng.uniform(2.4, 3.6); z = np.linspace(.18, .97, 14) * h; w = .75; u = np.linspace(0, 1, 4); Z, U = np.meshgrid(z, u, indexing='ij'); ph = rng.uniform(0, 6); off = .16 * np.sin(Z * 1.6 + U * 3 + ph) * U; g.add(grid(np.stack([p[0] + U * w * math.cos(a) - off * math.sin(a), p[1] + U * w * math.sin(a) + off * math.cos(a), p[2] + Z - .1 * U], -1)), 'flag', rnd=float(rng.choice([.1, .3, .5, .7, .9])))
def wood_stack(g, p, L, h, M, rng):
    n = int(L / .24); m = int(h / .22); X, Z = np.meshgrid(np.arange(n) * .24 - L / 2, np.arange(m) * .22 + .1); pos = np.asarray(p, float) + np.stack([X + .12 * (np.arange(m)[:, None] % 2), 0 * X, Z], -1).reshape(-1, 3) @ np.asarray(M).T
    g.many(Geo(3).add(cyl(.115, -.42, .42, 6), 'bark', rotx(math.pi / 2)), pos, np.repeat(np.asarray(M)[None], len(pos), 0))

# ---------------------------------------------------------------- village houses
def house4(seed, w, d, fl, roof):
    rng = np.random.default_rng(4000 + seed); g = Geo(seed); body = ['wallw', 'wallw', 'stone', 'wallw', 'wallo', 'stone', 'wallw'][seed % 7]; H = 2.9 * fl; b = .05; g.add(prism(rect(w + .6, d + .6), -5, .12, rect(w + .5, d + .5)), 'stone')
    up_ = fl >= 2 and seed % 5 != 3; zt = H - 2.9 if up_ else H; block(g, w, d, 0, zt, body, b=b, rows=[1.0 + 2.9 * k for k in range(fl - (1 if up_ else 0))], win=[2, 0], rng=rng, snow=0 if up_ else (.5 if roof == 'flat' else 0), dens=.75, parapet=not up_)
    g.add(box(-.75, .75, -d / 2 - .06, -d / 2 + .3, 0, 2.1), 'black'); g.add(box(-.6, .6, -d / 2 - .12, -d / 2, 0, 1.95), 'trim', rnd=rng.random()); g.add(box(-1.0, 1.0, -d / 2 - .5, -d / 2, 2.1, 2.3), 'timber'); g.add(box(-1.1, 1.1, -d / 2 - .9, -d / 2 - .1, -.2, .14), 'stone')
    if up_:      # timber storey, wider than the walls under it
        W, D = w - .1, d - .1; g.add(box(-W / 2 - .45, W / 2 + .45, -D / 2 - .45, D / 2 + .45, zt - .18, zt + .10), 'timber'); g.add(box(-W / 2 - .2, W / 2 + .2, -D / 2 - .2, D / 2 + .2, zt, H), 'wallw' if seed % 2 else 'timber', rnd=.4)
        for k in range(4): L, Dd = (W, D) if k % 2 == 0 else (D, W); gallery(g, L * (.96 if k != 2 else .6), zt + .08, 2.55, .45, rotz(k * math.pi / 2), rotz(k * math.pi / 2) @ [0, -Dd / 2 - .1, 0], rng, snow=False, strut=False)
    if roof == 'gable':
        zr = H + .55; g.add(box(-w / 2 + .3, w / 2 - .3, -d / 2 + .3, d / 2 - .3, H, H + .16), 'timber')
        for x in (-w / 2 + .4, 0, w / 2 - .4): [g.add(rod([x, y, H], [x, y, zr + (.9 if x == 0 else .1)], .10, 4), 'timber') for y in (-d / 2 + .4, 0, d / 2 - .4)]
        shed_roof(g, w + 2.6, d + 2.4, zr, 1.25, seed=seed, snow=rng.uniform(.40, .75), bare=float(rng.choice([0, .45, .7, .85]))); eaves(g, w + 2.6, d + 2.4, zr, 40, rng, sides=(1, 3)); top = zr + 1.4
    else:      # flat roof: brushwood and firewood round the edge, a hatch, a mast with flags
        W, D = w - 2 * b * zt, d - 2 * b * zt
        if up_: W, D = w + .5, d + .5; g.add(box(-W / 2, W / 2, -D / 2, D / 2, H, H + .3), 'timber'); pillow(g, W - .6, D - .6, H + .25, .42, seed=seed)
        for k in range(4): L, Dd = (W, D) if k % 2 == 0 else (D, W); R = rotz(k * math.pi / 2); wood_stack(g, R @ [0, -Dd / 2 + .35, 0] + [0, 0, H + .25], L - .4, .72, R, rng); pillow(g, L - .3, .9, H + .98, .22, M=R, t=tuple((R @ [0, -Dd / 2 + .35, 0])[:2]), seed=seed + k, over=.05)
        g.add(cbox(W * .12, W * .12 + 2.2, D * .1, D * .1 + 2.2, H, H + 2.1, .05), body); pillow(g, 2.3, 2.3, H + 2.1, .4, t=(W * .12 + 1.1, D * .1 + 1.1), seed=seed + 9); g.add(box(W * .12 + .6, W * .12 + 1.5, D * .1 - .04, D * .1, H + .3, H + 1.8), 'black'); mast(g, [-W / 2 + .5, D / 2 - .5, H], 4.2, rng); top = H + 1.2
    cx, cy = rng.uniform(-.25, .25) * w, rng.uniform(-.05, .25) * d; g.add(cbox(cx - .38, cx + .38, cy - .38, cy + .38, H - .5, top + 1.1, .05), 'stone'); g.add(cbox(cx - .5, cx + .5, cy - .5, cy + .5, top + 1.0, top + 1.2, .04), 'stone'); pillow(g, .8, .5, top + 1.2, .16, t=(cx, cy + .3), seed=2, over=.05); g.smoke = np.array([cx, cy, top + 1.3])
    if seed % 3 == 0: wood_stack(g, [w / 2 + .75, 0, 0], d * .6, 1.5, rotz(math.pi / 2), rng); pillow(g, 1.1, d * .62, 1.5, .3, t=(w / 2 + .75, 0), seed=seed)
    if seed % 3 == 1:      # yard wall
        for a, b_, c_, e in ((-w / 2 - 3.5, -w / 2 - 3.1, -d / 2 - 3, d / 2), (-w / 2 - 3.5, w / 2, -d / 2 - 3.4, -d / 2 - 3.0)): g.add(cbox(a, b_, c_, e, -3, 1.25, .08), 'stone'); pillow(g, b_ - a, e - c_, 1.25, .28, t=((a + b_) / 2, (c_ + e) / 2), seed=seed, over=.08)
    pillow(g, w + 2.6, d + 2.6, -.75, .95, seed=seed + 4, over=.8); g.size = (w, d); g.keep = False; return g

# ---------------------------------------------------------------- monasteries (about 40 x 28 m, 45 to 70 m tall)
def tower4(g, w, z0, h, mat, c, rng, roof='gold', rows=3, win=0, band=2.2):
    z1 = z0 + h; block(g, w, w, z0, z1, mat, c=c, b=.055, rows=[h * (i + .55) / (rows + .5) for i in range(rows)], win=win, band=band, rng=rng, step=2.6); q = w - .11 * h; o = Geo(int(rng.integers(1 << 30)))
    if roof: o.add(box(-q * .36, q * .36, -q * .36, q * .36, z1, z1 + 1.7), 'timber'); curved_roof(o, q * .8, q * .8, z1 + 1.6, q * .34, over=1.3, ridge=.12, mat='goldroof' if roof == 'gold' else 'shingle', lift=.8, seed=int(rng.integers(99)), snow=.3 if roof == 'gold' else .9); g.put(o, None, [*c, 0])
    return z1
def potala(seed):
    """Palace monastery: white battered walls climbing a crag, the red house on top, gilded roofs, a zigzag stair up the front."""
    rng = np.random.default_rng(seed); g = Geo(seed); crag(g, 27, 23, -14, 5, seed, sq=(1, .72), ledges=4)
    block(g, 44, 24, 0, 17, 'wallw', rng=rng, b=.10, rows=[4, 7.6, 11, 14], win=[2, 0, 0, 1], c=(0, 1), snow=.5); block(g, 15, 18, 8, 25, 'wallw', rng=rng, c=(-14.5, 3), b=.06, rows=[3, 6.6, 10, 13.2], win=[0, 0, 1, 1], band=1.8); block(g, 13, 16, 8, 22, 'wallo', rng=rng, c=(15, 3), b=.06, rows=[3, 6.6, 10], win=[0, 0, 1], band=1.8)
    block(g, 20, 17, 12, 35, 'wallr', rng=rng, c=(0, 3.5), b=.05, rows=[3.5, 7, 10.5, 14, 17.5], win=[0, 3, 0, 3, 0], band=2.6)
    for z in (21.5, 28.5): gallery(g, 7.5, z, 2.7, 1.1, np.eye(3), [0, 3.5 - 8.5 + .05 * (z - 12) + .1, 0], rng)
    o = Geo(seed + 1); o.add(box(-5.5, 5.5, -4, 4, 35, 37.2), 'timber'); curved_roof(o, 12, 8.5, 37, 3.6, seed=seed); o.add(box(-3.4, 3.4, -2.2, 2.2, 40, 42), 'trim', rnd=.1); curved_roof(o, 6.8, 4.6, 41.6, 2.6, over=1.2, seed=seed + 1); g.put(o, None, [0, 3.5, 0])
    for x, z in ((-14.5, 25), (15, 22)): o = Geo(seed + 2); o.add(box(-2.6, 2.6, -2.4, 2.4, z, z + 1.9), 'timber'); curved_roof(o, 5.6, 5.2, z + 1.8, 2.2, over=1.2, ridge=.3, seed=seed + 3); g.put(o, None, [x, 4, 0])
    for s in (-1, 1): x = s * 21; g.add(lathe([(4.6, -3), (3.9, 15)], 18), 'wallw', t=[x, -7, 0]); g.add(lathe([(4.05, 13.2), (4.15, 13.2), (4.15, 15), (3.5, 15)], 18), 'penbe', t=[x, -7, 0]); pillow(g, 6.2, 6.2, 15, .6, t=(x, -7), seed=3); g.add(lathe([(2.2, 15), (2.1, 17)], 12), 'timber', t=[x, -7, 0]); g.add(lathe([(3.3, 16.9), (1.9, 17.7), (.5, 19.2), (.1, 20)], 12), 'goldroof', t=[x, -7, 0]); finial(g, [x, -7, 19.8], .7)
    y = -11.5      # the stair: ramps against the wall, each with a solid parapet
    for i, (x0, x1, z0, z1) in enumerate(((-14, 4, 0, 4.5), (5, -11, 4.5, 8.5), (-12, 2, 8.5, 12.5))): yy = y - 3.4 + i * 1.9; stairs(g, [x0, yy, z0], [x1, yy, z1], 1.9, 'wallw'); g.add(box(min(x1, x1 + 3 * np.sign(x1 - x0)), max(x1, x1 + 3 * np.sign(x1 - x0)), yy - 1.1, yy + 2.4, z1 - 3, z1), 'stone')
    mast(g, [-6, -7.5, 17], 9, rng); mast(g, [7, -7.5, 17], 9, rng); g.smoke = np.array([11.0, 5, 24]); g.tops = [np.array([0, 3.5, 46.0]), np.array([-14.5, 4, 30.0]), np.array([15, 4, 27.0])]; return g
def dzong(seed):
    """Fortress monastery: a walled court with corner towers round a tall central keep."""
    rng = np.random.default_rng(seed); g = Geo(seed); crag(g, 25, 23, -14, 2.5, seed + 3, sq=(1, .86), ledges=3)
    for k, (c, w, d) in enumerate((((0, -13), 36, 6), ((0, 13), 36, 6), ((-15.5, 0), 6, 24), ((15.5, 0), 6, 24))): block(g, w, d, 0, 13, 'wallw', c=c, b=.06, rows=[5.2, 9.0], win=[2, 0], band=1.6, rng=rng)
    for x in (-16, 16):
        for y in (-13, 13): tower4(g, 9.5, -1, 20, 'wallw', (x, y), rng, roof='gold' if y < 0 else 'shingle', rows=4)
    g.add(box(-2.3, 2.3, -16.6, -15.4, 0, 6.2), 'black'); g.add(box(-1.8, 1.8, -16.75, -16.5, 0, 5.2), 'trim', rnd=.05); gallery(g, 9, 8, 3, 1.6, np.eye(3), [0, -15.2, 0], rng); stairs(g, [0, -25.5, -3.6], [0, -16.8, .2], 4.4, 'stone')
    block(g, 15, 14, 0, 33, 'wallw', c=(0, 2), b=.045, rows=[15, 19, 23, 27], win=[0, 3, 0, 3], band=3.2, rng=rng)
    for z in (17.5, 24.5): gallery(g, 6.2, z, 2.8, 1.2, np.eye(3), [0, 2 - 7 + .045 * z + .1, 0], rng)
    o = Geo(seed + 1); o.add(box(-5, 5, -4.6, 4.6, 33, 35.2), 'timber'); curved_roof(o, 11, 10.4, 35, 3.0, over=2.0, ridge=.3, seed=seed); o.add(box(-3, 3, -2.8, 2.8, 37.4, 40), 'trim', rnd=.1); curved_roof(o, 6.6, 6.2, 39.8, 2.4, over=1.5, ridge=.2, seed=seed + 2); o.add(box(-1.6, 1.6, -1.5, 1.5, 41.8, 43.6), 'gold'); curved_roof(o, 3.4, 3.2, 43.5, 1.9, over=.9, ridge=.05, seed=seed + 4); g.put(o, None, [0, 2, 0])
    mast(g, [-5, -6.5, 1], 12, rng); mast(g, [6, -6.5, 1], 12, rng); g.smoke = np.array([-9.0, 4, 13]); g.tops = [np.array([0, 2, 48.0]), np.array([-16, -13, 25.0]), np.array([16, -13, 25.0])]; return g
def pagoda(seed):
    """Temple of five gilded roofs on a stepped plinth."""
    rng = np.random.default_rng(seed); g = Geo(seed); crag(g, 22, 19, -13, 1, seed + 5, ledges=3)
    for i, (w, z0, z1) in enumerate(((33, 0, 3.2), (27.5, 3.2, 6.2), (22.5, 6.2, 9.0))): g.add(mould(rect(w, w), [(0, z0 - 2), (0, z1 - .5), (.35, z1 - .4), (.35, z1), (-3.2, z1)]), 'wallw' if i != 1 else 'wallo'); [g.add(p, 'cap') for p in [mould(rect(w - .4, w - .4), [(.45, z1), (.35, z1 + .3), (-.6, z1 + .36), (-2.3, z1 + .30), (-2.6, z1 + .02)])]]
    stairs(g, [0, -23, -2.6], [0, -10.6, 9.2], 4.2, 'stone'); z = 9.0; w = 17.0
    for i in range(5):
        h = 7.0 - .75 * i; block(g, w, w, z, z + h, ['wallw', 'wallr', 'wallo', 'wallw', 'wallr'][i], b=.04, rows=[1.9] if h < 6 else [1.6, 4.1], win=[1, 0] if i % 2 else [0, 1], rng=rng, snow=0, step=2.6, parapet=False); gallery(g, w * .42, z + h * .30, 2.5, .9, np.eye(3), [0, -w / 2 + .1, 0], rng, strut=True)
        r = curved_roof(g, w * .92, w * .92, z + h + .2, 2.5 if i < 4 else 3.8, over=2.5 - .28 * i, ridge=.62 if i < 4 else .05, seed=seed + i, lift=1.2, tip=i == 4, snow=.35 + .1 * (i % 2)); z += h + 1.5; w *= .775
    finial(g, [0, 0, r + .3], 2.1); g.smoke = np.array([-9.5, -9.5, 10.0]); g.tops = [np.array([0, 0, r + 4.0])]
    for x in (-13, 13): mast(g, [x, -13, 3], 13, rng)
    return g
def meteora(seed, H=58):
    """A rock pillar with a monastery hung on its head: timber galleries over the drop, a hoist with its net, steps cut round the stone."""
    rng = np.random.default_rng(seed); g = Geo(seed); crag(g, 17.5, 13.5, -14, H, seed + 11, n=110, m=64, rough=.95, ledges=7.0, pw=.6); z = H
    for r0, r1, hh, x, y, sd in ((13, 5.5, .70, 12.5, 9.5, 21), (12, 4.5, .50, -13.5, 7.5, 22), (9, 3.4, .34, 14.5, -7.5, 23), (8, 2.6, .24, -12.5, -10.5, 24)): crag(g, r0, r1, -14, H * hh, seed + sd, n=56, m=34, rough=1.25, ledges=6.0, pw=.75, t=(x, y))
    block(g, 17, 12, z - 3, z + 10, 'wallw', c=(0, 2), b=.03, rows=[4.8, 9], win=[0, 1], rng=rng, snow=0); shed_roof(g, 15, 19.5, z + 10.3, 3.2, M=rotz(math.pi / 2), t=(2, 0), seed=seed, snow=.6); block(g, 9, 10, z - 4, z + 15, 'wallo', c=(-7.5, -2.5), b=.03, rows=[6, 10, 14.5], win=[2, 0, 1], rng=rng, snow=0); shed_roof(g, 11.5, 12.5, z + 15.3, 2.8, t=(-7.5, -2.5), seed=seed + 1, snow=.55)
    block(g, 10, 9, z - 4, z + 7.5, 'stone', c=(8, -3.5), b=.03, rows=[5.5], win=1, rng=rng, snow=0); shed_roof(g, 12.5, 11.5, z + 7.8, 2.4, t=(8, -3.5), seed=seed + 2, snow=.6, bare=.4); tower4(g, 6.4, z - 2, 24, 'wallw', (1.5, 5), rng, rows=4, band=1.8)
    for w, zz, x, y, a in ((8.5, z + 1.5, -7.5, -7.4, 0), (8.5, z + 5.2, -7.5, -7.2, 0), (9, z + 2.2, 8, -7.8, 0), (8, z + 3, 12.9, -3.5, math.pi / 2), (9, z + 4, -11.9, -2.5, -math.pi / 2)): gallery(g, w, zz, 2.7, 1.9, rotz(a), [x, y, 0], rng)
    g.add(box(-.5, 4.2, -13.6, -8.2, z + .2, z + .5), 'timber'); [g.add(rod([x, -13.2, z + .4], [x, -8.4, z - 5.5], .16, 5), 'timber') for x in (0, 3.6)]; [g.add(rod([x, -13, z + .4], [x, -13, z + 4], .14, 5), 'timber') for x in (0, 3.6)]; shed_roof(g, 5.4, 6.6, z + 4, 1.4, t=(1.8, -11), seed=seed + 4, snow=.5); g.add(rod([1.8, -13.4, z + 3.6], [1.8, -13.4, 14], .05, 4), 'rope'); g.add(ball(1.0, 9, 7, (1, 1, 1.25)), 'rope', t=[1.8, -13.4, 13.6]); g.add(ball(.6, 7, 5), 'wool', t=[1.8, -13.4, 13.3])
    k = 150; a = np.linspace(-2.2, 5.4, k); zz = np.linspace(-1, H - 2, k); rr = 17.5 + (13.5 - 17.5) * ((zz + 14) / (H + 14)) ** .6 + 1.5      # the cut steps, with a rail
    for i in range(k): q = np.array([rr[i] * math.cos(a[i]), rr[i] * math.sin(a[i]), zz[i]]); g.add(box(-2.6, 1.1, -.55, .55, -.5, .12), 'timber' if i % 2 else 'stone', rotz(a[i]), q); i % 4 == 0 and g.add(rod(q + rotz(a[i]) @ [1.0, 0, 0], q + rotz(a[i]) @ [1.0, 0, 1.2], .06, 4), 'timber')
    R = np.stack([(rr + 1.0) * np.cos(a), (rr + 1.0) * np.sin(a), zz + 1.2], -1); g.add(tube(R, .05, 4), 'rope'); g.smoke = np.array([-7.5, -1, z + 19.5]); g.tops = [np.array([1.5, 5, z + 28.0]), np.array([-7.5, -2.5, z + 18.0]), np.array([8, -3.5, z + 10.0])]; return g
def taktsang(seed):
    """White temples stepping up a broken crag, joined by stairs."""
    rng = np.random.default_rng(seed); g = Geo(seed); crag(g, 24, 19, -14, 3, seed, sq=(1, .9), ledges=4); crag(g, 15, 9.5, 0, 17, seed + 1, t=(5, 6), n=60, m=26, ledges=4.5); crag(g, 9, 5.5, 10, 31, seed + 2, t=(9, 8), n=50, m=24, ledges=4)
    for (w, d, z0, z1, c, m, rows, rf) in ((17, 12, 1, 14, (-10, -7), 'wallw', [4, 8.4], (12, 8.5)), (13, 10, 2, 11, (7, -9), 'wallo', [3.6], (10, 7.5)), (12, 10, 15, 27, (2, 2), 'wallw', [3.6, 7.6], (9.5, 7.5)), (9, 8, 29, 41, (9, 7.5), 'wallw', [3.4, 7.6], (7, 6))):
        block(g, w, d, z0 - 3, z1, m, c=c, b=.05, rows=[r + 3 for r in rows], win=[0, 1], band=1.9, rng=rng); o = Geo(int(z1)); o.add(box(-rf[0] * .42, rf[0] * .42, -rf[1] * .42, rf[1] * .42, z1, z1 + 1.8), 'timber'); curved_roof(o, rf[0], rf[1], z1 + 1.7, rf[1] * .34, over=1.5, seed=int(z1 * 7) + seed); g.put(o, None, [*c, 0]); gallery(g, w * .5, z0 + (z1 - z0) * .40, 2.6, 1.1, np.eye(3), [c[0], c[1] - d / 2 + .05 * 6, 0], rng)
    stairs(g, [1.5, -15, 1.5], [1.5, -5, 12], 2.2); stairs(g, [-5.5, -1, 13.5], [-2.6, 6.5, 18.5], 1.8); stairs(g, [-12, -21, -4.5], [-10.5, -13.4, 1.4], 2.6)
    for i, (x, y, z) in enumerate(((-18, -3, 2.5), (14, -5, 2.5))): mast(g, [x, y, z], 12, rng)
    g.smoke = np.array([-15.0, -4, 15]); g.tops = [np.array([9, 7.5, 47.0]), np.array([-10, -7, 19.0]), np.array([2, 2, 32.0])]; return g
def stupa4(seed, s=1.0, crown=True):
    """Great chorten: stepped base, white dome, gilded cube with painted eyes, thirteen rings and a parasol."""
    rng = np.random.default_rng(seed); g = Geo(seed); z = 0.0
    for i, (w, h) in enumerate(((34, 3.4), (28.5, 2.8), (23.5, 2.4))): e = w / 2; q = e * .62; p = np.array([[-q, -e], [q, -e], [q, -q], [e, -q], [e, q], [q, q], [q, e], [-q, e], [-q, q], [-e, q], [-e, -q], [-q, -q]]); g.add(mould(p, [(0, z - 4 if i == 0 else z - .5), (0, z + h - .5), (.3, z + h - .4), (.3, z + h), (-2.9, z + h)]), ('wallo', 'wallw', 'wallr')[i]); g.add(mould(p, [(.28, z + h), (.18, z + h + .32), (-.8, z + h + .42), (-2.6, z + h + .30), (-2.75, z + h)]), 'cap'); z += h
    for k in range(4):      # niches with lamps
        A = rotz(k * math.pi / 2); [g.put(WIN[2], A, A @ [x, -17.05, .7]) for x in np.linspace(-8, 8, 6)]
    stairs(g, [0, -24, -2], [0, -11.8, z + .2], 3.8, 'stone'); a = np.linspace(0, 1, 15) * math.pi / 2; R_ = 9.6; prof = np.r_[[(R_ * 1.06, z - .2), (R_ * 1.06, z + .9), (R_, z + 1.0)], np.c_[R_ * np.cos(a * .93), z + 1.0 + 9.2 * np.sin(a * .93)]]; g.add(lathe(prof, 48), 'wallw'); zz = z + 1.0 + 9.2 * math.sin(math.pi / 2 * .93) - .2
    u = np.arange(49) * TAU / 48; v = np.linspace(0, 1, 9); A, Vv = np.meshgrid(u, v, indexing='ij'); n = fbm3(p3(np.cos(A) * 2, np.sin(A) * 2, Vv * 3), seed, 3).reshape(A.shape); b = math.pi / 2 * (.93 - .40 * Vv * (1 + .9 * n)); g.add(grid(np.stack([(R_ * np.cos(b) + .05) * np.cos(A), (R_ * np.cos(b) + .05) * np.sin(A), z + 1.0 + 9.2 * np.sin(b) + .34 * (1 - Vv ** 3) - .05], -1)), 'cap')      # snow on the crown of the dome
    for k in range(16): t = k / 16 * TAU; g.add(tube([[1.005 * R_ * math.cos(t + q * TAU / 16) * math.cos(.55 - .18 * math.sin(q * math.pi)), 1.005 * R_ * math.sin(t + q * TAU / 16) * math.cos(.55 - .18 * math.sin(q * math.pi)), z + 1 + 9.3 * math.sin(.55 - .18 * math.sin(q * math.pi))] for q in np.linspace(0, 1, 7)], .13, 4), 'saffron')
    g.add(cbox(-2.5, 2.5, -2.5, 2.5, zz - .3, zz + 3.6, .1), 'gold')
    for k in range(4):
        A = rotz(k * math.pi / 2)
        for q in (-1, 1): g.add(ball(.5, 10, 5, (1.5, .18, .55)), 'wallw', A, A @ [q * 1.1, -2.52, zz + 2.1]); g.add(ball(.3, 8, 4, (1, .3, 1)), 'black', A, A @ [q * 1.1, -2.6, zz + 2.1]); g.add(tube([[q * .3, -2.6, zz + 2.75], [q * 1.1, -2.6, zz + 3.0], [q * 2.0, -2.6, zz + 2.7]], .09, 4), 'black', A)
    g.add(cbox(-3.1, 3.1, -3.1, 3.1, zz + 3.6, zz + 4.1, .1), 'gold'); pillow(g, 6, 6, zz + 4.1, .35, seed=4); z = zz + 4.1
    for i in range(13): r = 2.3 * (1 - i / 15.5); g.add(lathe([(r * .82, z), (r, z + .12), (r, z + .44), (r * .82, z + .56)], 20), 'gold', rnd=.3 + .03 * i); z += .62
    g.add(lathe([(.5, z), (1.9, z + .35), (1.95, z + .75), (.7, z + .95), (.5, z + 1.5), (.8, z + 1.9), (.35, z + 2.4), (.08, z + 3.4), (1e-3, z + 3.8)], 18), 'gold'); g.add(lathe([(1.8, z + .76), (1.2, z + 1.02), (.6, z + .97)], 18), 'cap'); pillow(g, 37, 37, -.9, .9, seed=5, over=1.0); g.smoke = np.array([-13.0, -13, 3]); g.tops = [np.array([0, 0, z + 2.0])]; return g
