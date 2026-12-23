"""World 1 helper: cloth, plants, people, animals, trade, boats, airships, statues, in metres."""
from w1_geo import *

def awning(g, x, z, w, dp, rng):
    k = max(4, int(w / .3)); U, Vv = np.meshgrid(np.linspace(-w / 2, w / 2, k + 1), np.linspace(0, 1, 6)); r = rng.random(); u = U[0]
    P = np.stack([x + U, -Vv * dp, z - Vv * dp * .42 - .12 * np.sin(Vv * math.pi) + .02 * np.cos(U * 9)], -1); g.add(grid(P[::-1]), 'cloth', rnd=np.where(np.tile(np.arange(k) % 2, 5), r, .02))
    Q = np.stack([np.stack([x + u, np.full(k + 1, -dp - .02), z - dp * .42 - .28 - .06 * (np.arange(k + 1) % 2)], -1), np.stack([x + u, np.full(k + 1, -dp), np.full(k + 1, z - dp * .42)], -1)]); g.add(grid(Q), 'cloth', rnd=np.where(np.arange(k) % 2, r, .02))
    for sx in (-1, 1): g.add(rod([x + sx * w / 2, 0, z - .9], [x + sx * w / 2, -dp, z - dp * .42], .025, 4), 'iron')
def laundry(g, a, b, rng, mat='cloth'):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); t = np.linspace(0, 1, 9)[:, None]; dr = (b - a) / L; n = np.array([-dr[1], dr[0], 0]); sag = lambda q: .12 * L * (q / L) * (1 - q / L)
    g.add(tube(a + (b - a) * t - sag(t * L) * [0, 0, 1], .012, 3), 'iron'); x = .4
    while x < L - .6:
        w, h = rng.uniform(.4, 1.1), rng.uniform(.5, 1.3); ph = rng.uniform(0, 6); Q = [[a + dr * q - [0, 0, sag(q) + h * r] + n * (.1 * r * math.sin(q * 5 + ph + r * 2)) for q in np.linspace(x, min(x + w, L - .2), 4)] for r in np.linspace(0, 1, 4)]; g.add(grid(np.array(Q)), mat); x += w + rng.uniform(.05, .3)

# ---------------------------------------------------------------- plants
def leaves(g, c, rad, n, size, mat, rng, up=0.0):
    """Small leaf cards scattered on and in an ellipsoid."""
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; p = np.asarray(c) + d * np.asarray(rad) * rng.uniform(.6, 1.05, n)[:, None]; nr = d + rng.normal(0, .55, (n, 3)); nr[:, 2] += up; nr /= np.linalg.norm(nr, axis=1)[:, None]
    a = np.cross(nr, rng.normal(size=(n, 3))); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(nr, a); s = size * rng.uniform(.6, 1.3, n)[:, None]
    g.add((np.stack([p - a * s, p - b * s * .5, p + a * s, p + b * s * .5], 1).reshape(-1, 3), [np.arange(4 * n).reshape(n, 4)]), mat, rnd='each')
def tree(kind, seed):
    rng = np.random.default_rng(seed); g = Geo(seed)
    if kind == 'cypress':
        H = rng.uniform(9, 13); n = 2600; t = rng.beta(1.2, 1.5, n); a = rng.uniform(0, TAU, n); r = 1.25 * np.sin(np.clip(t * .96 + .03, 0, 1) ** .62 * math.pi) ** .8 * rng.uniform(.75, 1.06, n) * (1 + .18 * np.sin(a * 3 + t * 9)); p = np.c_[r * np.cos(a), r * np.sin(a), .7 + t * H]
        u = np.c_[np.cos(a) * .35, np.sin(a) * .35, np.ones(n)] + rng.normal(0, .18, (n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; b = np.cross(u, np.c_[np.cos(a), np.sin(a), 0 * a] + rng.normal(0, .5, (n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; s = rng.uniform(.22, .42, n)[:, None]
        g.add((np.stack([p - u * s, p - b * s * .34, p + u * s * 1.3, p + b * s * .34], 1).reshape(-1, 3), [np.arange(4 * n).reshape(n, 4)]), 'leafd', rnd='each'); g.add(tube([[0, 0, -1], [0, 0, 2], [0, 0, H * .5]], [.2, .16, .4], 6), 'bark')
    elif kind == 'palm':
        H = rng.uniform(7, 11); lean = rng.normal(0, .9, 2); z = np.linspace(-.6, H, 12); P = np.c_[lean[0] * (z / H) ** 2, lean[1] * (z / H) ** 2, z]; g.add(tube(P, np.where(np.arange(12) % 2, .2, .26), 7), 'bark')
        for k in range(20):
            a = k * 2.4; e = rng.uniform(-.2, 1.1); L = rng.uniform(2.6, 3.6); s = np.linspace(0, 1, 9); x = L * s * math.cos(e * .8); zz = L * s * math.sin(e) - 1.9 * s ** 2.2; C = P[-1] + np.c_[x * math.cos(a), x * math.sin(a), zz]; sd = np.array([-math.sin(a), math.cos(a), 0]); w = .52 * np.sin(s * 2.6 + .35); T = C[1:] - C[:-1]
            for q in (1, -1): A, B = C[:-1], C[:-1] + T * .42; o = sd * q * w[:-1, None] + T * .7 - np.array([0, 0, .3]) * w[:-1, None]; g.add((np.stack([A, B, B + o, A + o], 1).reshape(-1, 3), [np.arange(32).reshape(8, 4)]), 'leaf', rnd='each')
    else:      # round crowns: plane tree or olive
        ol = kind == 'olive'; H = rng.uniform(3, 4) if ol else rng.uniform(6.5, 9.5); R_ = H * (.48 if ol else .4); top = np.array([0, 0, H * .68]); g.add(tube([[0, 0, -.8], [.1, 0, H * .2], [.0, .1, H * .45]], [.26, .2, .12] if ol else [.3, .2, .16], 7), 'bark')
        for k in range(11 if ol else 15):
            d = rng.normal(size=3); d[2] = abs(d[2]) * .7 - .15; d /= np.linalg.norm(d); c = top + d * R_ * rng.uniform(.35, .78) * [1, 1, .75]; g.add(tube([[0, .1, H * .42], (c + [0, 0, H * .5]) / 2, c], [.09, .06, .02], 4), 'bark'); q = R_ * rng.uniform(.3, .48); leaves(g, c, (q, q, q * .75), 230 if ol else 300, .17 if ol else .24, 'olive' if ol else 'leaf', rng, up=.5)
    return g
def bush(seed, mat='leaf'):
    rng = np.random.default_rng(seed); g = Geo(seed)
    for _ in range(4): r = rng.uniform(.4, .9); leaves(g, [rng.normal(0, .6), rng.normal(0, .6), r * .6], (r, r, r * .8), 120, .15, mat, rng, up=.4)
    return g
def ivy(seed, w=5.0, h=7.0):
    """Creeper hanging on a wall: front to -y, top at z=0."""
    rng = np.random.default_rng(seed); g = Geo(seed); n = 900; x = rng.normal(0, w * .3, n); dep = h * np.exp(-(x / w * 1.6) ** 2) * (.55 + .45 * np.sin(x * 2.1 + seed) ** 2); p = np.c_[x, -rng.uniform(.05, .5, n), -rng.uniform(0, 1, n) ** .8 * dep]
    a = rng.normal(size=(n, 3)) * [1, .5, 1]; a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, np.array([0, -1, .5]) + rng.normal(0, .3, (n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; s = rng.uniform(.14, .3, n)[:, None]
    g.add((np.stack([p - a * s, p - b * s * .6, p + a * s, p + b * s * .6], 1).reshape(-1, 3), [np.arange(4 * n).reshape(n, 4)]), 'leaf', rnd='each'); return g

# ---------------------------------------------------------------- people, animals, trade
def person(seed, pose='stand', hat=None):
    rng = np.random.default_rng(seed); g = Geo(seed); r1, r2, sk = rng.random(3); st = .16 if pose == 'walk' else 0.0
    for q in (-1, 1): g.add(tube([[q * .09, -q * st, .0], [q * .1, -q * st * .5, .42], [q * .09, 0, .86]], [.05, .07, .1], 5), 'robe', rnd=r2); g.add(bar(q * .09, -q * st - .05, .04, .09, .24, .08), 'dark')
    g.add(lathe([(.29, .12), (.25, .5), (.2, .95), (.21, 1.2), (.22, 1.38), (.08, 1.5)] if rng.random() < .5 else [(.21, .78), (.19, .98), (.21, 1.25), (.22, 1.38), (.08, 1.5)], 8), 'robe', rnd=r1); ar = rng.uniform(-.2, .7, 2) if pose != 'carry' else (1.2, 1.2)
    for q, a in zip((-1, 1), ar): s = np.array([q * .23, 0, 1.36]); e = s + [q * .08, -.26 * math.sin(a), -.27 * math.cos(a)]; m = e + [0, -.25 * math.sin(a + .4), -.24 * math.cos(a + .4)]; g.add(tube([s, e, m], [.07, .055, .04], 5), 'robe', rnd=r1); g.add(ball(.05, 5, 3), 'skin', t=m, rnd=sk)
    g.add(tube([[0, 0, 1.44], [0, 0, 1.58]], .055, 5), 'skin', rnd=sk); g.add(ball(.115, 8, 6, (.9, 1, 1.15)), 'skin', t=[0, -.01, 1.65], rnd=sk); hat = rng.integers(3) if hat is None else hat
    if hat == 0: g.add(lathe([(.3, 1.68), (.13, 1.72), (.1, 1.84), (1e-4, 1.87)], 9), 'straw')
    elif hat == 1: g.add(lathe([(.125, 1.63), (.14, 1.72), (.08, 1.8), (1e-4, 1.82)], 8), 'robe', rnd=r2)
    else: g.add(ball(.125, 8, 4, (.95, 1, 1)), 'dark', t=[0, .025, 1.69])
    if pose == 'carry': g.add(box(-.28, .28, -.66, -.26, 1.0, 1.34), 'straw')
    o = Geo(); o.put(g, np.eye(3) * rng.uniform(.94, 1.06)); return o
def crowd(seed, n, R_, protos):
    rng = np.random.default_rng(seed); g = Geo(seed); p = []
    while len(p) < n:
        q = rng.uniform(-R_, R_, 2)
        if np.hypot(*q) < R_ and all(np.hypot(*(q - o)) > .6 for o in p): p.append(q)
    for q in p: g.put(protos[rng.integers(len(protos))], rotz(rng.uniform(0, TAU)), [q[0], q[1], 0], rshift=rng.random())
    return g
def crate(g, rng, s, x, y, z=0.0): g.add(cbox(-s / 2, s / 2, -s / 2, s / 2, 0, s, .02), 'wood', rotz(rng.uniform(0, 1.5)), [x, y, z])
def stall(seed, ppl):
    rng = np.random.default_rng(seed); g = Geo(seed); w, d = rng.uniform(2.6, 3.8), 2.2; k = 8; r = rng.random(); u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, k + 1)); z = 2.75 - .55 * np.abs(v) - .07 * np.cos(u * math.pi * 2) * (1 - np.abs(v)); P = np.stack([u * (w / 2 + .25), v * (d / 2 + .35), z], -1)
    g.add(grid(P), 'cloth', rnd=np.where(np.tile(np.arange(10) % 2, k), r, .02) if rng.random() < .7 else r)
    for i in (-1, 1):
        for j in (-1, 1): g.add(box(i * w / 2 - .04, i * w / 2 + .04, j * d / 2 - .04, j * d / 2 + .04, 0, 2.3), 'wood')
        g.add(rod([-w / 2, i * d / 2, 2.22], [w / 2, i * d / 2, 2.22], .035, 4), 'wood')
    g.add(box(-w / 2, w / 2, -d / 2 - .1, -d / 2 + .7, .72, .8), 'wood'); V = np.array([[-w / 2, -d / 2 - .14, .1], [w / 2, -d / 2 - .14, .1], [w / 2, -d / 2 - .12, .8], [-w / 2, -d / 2 - .12, .8]]); g.add((V, [np.array([[0, 1, 2, 3]])]), 'cloth', rnd=r)
    for c in range(int(w / .5)): x = -w / 2 + .28 + c * .5; g.add(box(x - .22, x + .22, -d / 2 - .05, -d / 2 + .6, .8, .9), 'straw'); g.many(Geo().add(ball(.08, 5, 3), 'goods', rnd=rng.random()), np.c_[x + rng.uniform(-.17, .17, 14), -d / 2 + .27 + rng.uniform(-.25, .25, 14), rng.uniform(.9, 1.02, 14)], vary=False)
    pk = lambda: ppl[rng.integers(len(ppl))]; g.put(pk(), None, [rng.uniform(-.6, .6), .35, 0], rshift=rng.random())
    for _ in range(2): g.put(pk(), rotz(math.pi + rng.uniform(-.5, .5)), [rng.uniform(-w / 2, w / 2), -d / 2 - rng.uniform(.6, 1.1), 0], rshift=rng.random())
    for _ in range(4): crate(g, rng, rng.uniform(.4, .65), rng.uniform(-w / 2, w / 2), d / 2 + rng.uniform(.1, .7))
    return g
def barrels(seed):
    rng = np.random.default_rng(seed); g = Geo(seed); b = Geo().add(lathe([(1e-4, 0), (.26, 0), (.34, .45), (.26, .9), (1e-4, .88)], 10), 'wood'); [b.add(cyl(.345, z, z + .06, 10), 'iron') for z in (.2, .64)]
    for _ in range(7): g.put(b, None, [*rng.uniform(-1.2, 1.2, 2), 0], rshift=rng.random())
    for _ in range(8): crate(g, rng, rng.uniform(.5, .9), *rng.uniform(-1.6, 1.6, 2))
    for _ in range(4): g.add(ball(.42, 8, 5, (1, .8, .62)), 'sack', rotz(rng.uniform(0, 3)), [*rng.uniform(-1.6, 1.6, 2), .22])
    return g
def cart(seed, ppl):
    rng = np.random.default_rng(seed); g = Geo(seed); wh = Geo().add(lathe([(.62, -.05), (.7, -.05), (.7, .05), (.62, .05), (.62, -.05)], 14), 'wood'); wh.add(cyl(.1, -.09, .09, 7), 'wood')
    for a in np.arange(8) * TAU / 8: wh.add(rod([0, 0, 0], [.64 * math.cos(a), .64 * math.sin(a), 0], .035, 4), 'wood')
    g.add(box(-.7, .7, -1.3, 1.3, .85, .95), 'wood')
    for q in (-1, 1): g.put(wh, roty(math.pi / 2), [q * .82, 0, .7]); g.add(box(q * .7 - .03, q * .7 + .03, -1.3, 1.3, .95, 1.35), 'wood'); g.add(rod([q * .42, -1.2, .9], [q * .42, -3.2, 1.0], .045, 4), 'wood')
    if rng.random() < .5: leaves(g, [0, 0, 1.35], (.62, 1.2, .45), 260, .16, 'straw', rng)
    else: [g.add(ball(.36, 7, 5, (1, .8, .7)), 'sack', rotz(rng.uniform(0, 3)), [rng.uniform(-.4, .4), rng.uniform(-.9, .9), 1.2 + .3 * (k > 5)]) for k in range(10)]
    r = rng.random(); g.add(ball(.42, 10, 7, (.75, 1.75, .85)), 'hide', t=[0, -2.5, 1.18], rnd=r); g.add(tube([[0, -3.1, 1.35], [0, -3.45, 1.8], [0, -3.6, 1.95]], [.24, .17, .12], 7), 'hide', rnd=r); g.add(tube([[0, -3.52, 1.98], [0, -3.95, 1.72]], [.14, .08], 6, caps=True), 'hide', rnd=r); g.add(tube([[0, -1.75, 1.4], [0, -1.6, .8]], [.06, .03], 4), 'dark')
    for x in (-.17, .17):
        for y in (-3.0, -1.95): g.add(tube([[x, y, 1.0], [x, y + rng.uniform(-.2, .2), .5], [x, y, 0]], [.11, .07, .05], 5), 'hide', rnd=r)
    g.put(ppl[0], rotz(.2), [.9, -3.3, 0]); return g
def boat(kind, seed, ppl):
    """Bow to +y, waterline z=0."""
    rng = np.random.default_rng(seed); g = Geo(seed); L, B = {'barge': (13, 3.6), 'sail': (9.5, 2.7), 'skiff': (6.5, 1.5)}[kind]; n = 13; y = np.linspace(-1, 1, n); w = B / 2 * np.clip(1 - np.abs(y) ** (4 if kind == 'barge' else 2.4), .03, 1); sh = .45 * np.abs(y) ** 2.4 * (1.6 if kind == 'skiff' else 1); a = np.linspace(0, math.pi, 9)
    R_ = np.array([np.c_[-w[i] * np.cos(a) * (1 - .12 * np.sin(a)), np.full(9, y[i] * L / 2), .55 + sh[i] - 1.05 * np.sin(a) ** .7 * (w[i] / (B / 2)) ** .4] for i in range(n)]); V, F = grid(R_); g.add((V, F), 'hull', rnd=rng.random()); g.add((V * [.94, .97, 1] + [0, 0, .04], F), 'wood')
    for sx in (0, 8): g.add(tube(R_[:, sx] + [0, 0, .04], .07, 5), 'wood')
    g.add(box(-B / 2 * .82, B / 2 * .82, -L * .36, L * .36, .1, .16), 'wood')
    if kind == 'sail':
        g.add(tube([[0, .6, 0], [0, .5, 8.2]], [.11, .06], 6), 'wood'); p, q = np.array([0, 3.9, 2.0]), np.array([0, -2.6, 9.4]); g.add(tube([p, (p + q) / 2, q], [.05, .08, .04], 5), 'wood'); u, v = np.meshgrid(np.linspace(0, 1, 12), np.linspace(0, 1, 9)); top = p + (q - p) * u[..., None]; foot = np.array([0, 3.6, 1.7]) + np.array([0, -7.4, -.2]) * u[..., None]; P = top + (foot - top) * v[..., None]; P[..., 0] += 1.15 * np.sin(v * math.pi) * np.sin(u * math.pi) ** .7
        g.add(grid(P), 'sail', rnd=np.repeat(rng.random(8) * .3, 11)); g.add(box(-.9, .9, -L * .36, -L * .12, .3, 1.5), 'wood')
    elif kind == 'barge':
        for k in range(16): crate(g, rng, rng.uniform(.6, .95), rng.uniform(-1, 1) * B * .28, rng.uniform(-.05, .34) * L, .16 + (.8 if k > 10 else 0))
        P = np.stack([np.c_[-np.cos(a) * B * .42, np.full(9, q), .9 + 1.25 * np.sin(a)] for q in np.linspace(-L * .4, -L * .12, 7)]); g.add(grid(P), 'cloth', rnd=np.repeat(np.where(np.arange(6) % 2, rng.random(), .02), 8))
    else:
        for q in (-1.2, .4): g.add(box(-B * .4, B * .4, q - .15, q + .15, .42, .48), 'wood')
        g.add(rod([.5, -2.2, 1.8], [1.3, -2.9, -.6], .03, 4), 'wood')
    for k in range({'barge': 4, 'sail': 3, 'skiff': 2}[kind]): g.put(ppl[rng.integers(len(ppl))], rotz(rng.uniform(0, 6)), [rng.uniform(-.25, .25) * B, (-.4 + .2 * k) * L * (.8 if kind != 'skiff' else 1), .16], rshift=rng.random())
    return g
def lamp():
    g = Geo(1); g.add(lathe([(.16, 0), (.16, .15), (.05, .3), (.04, 3.0), (.09, 3.05)], 7), 'iron'); g.add(lathe([(.1, 3.05), (.2, 3.45), (.2, 3.5)], 6), 'glow'); g.add(lathe([(.25, 3.48), (.05, 3.75), (.01, 3.95)], 6), 'iron'); return g
def fountain(seed):
    g = Geo(seed); g.add(lathe([(3.6, -.5), (3.6, .12), (3.1, .16), (3.1, .7), (3.2, .78), (2.9, .8), (2.8, .5), (1e-4, .5)], 28), 'trim'); g.add(cyl(2.85, .4, .62, 28), 'pool'); g.add(lathe([(.5, .4), (.35, .9), (.3, 1.5), (1.5, 2.0), (1.55, 2.12), (1.3, 2.1), (.3, 1.95), (.22, 2.6), (.75, 2.9), (.7, 3.0), (.12, 2.95), (.1, 3.5), (.2, 3.7), (1e-4, 3.95)], 18), 'trim'); t = np.linspace(0, 1, 7)
    for a in np.arange(10) * TAU / 10: x = 1.5 + .8 * t; g.add(tube(np.c_[x * math.cos(a), x * math.sin(a), 2.1 - 1.5 * t ** 2], .05, 4), 'foam')
    return g
def statue(seed, staff=True, mat='trim'):
    """Draped standing figure, 1 unit tall with its small base, facing -y."""
    rng = np.random.default_rng(seed); g = Geo(seed); n, m = 22, 20; z = np.linspace(0, 1, m); a = np.arange(n) * TAU / n; rx_ = np.interp(z, [0, .1, .45, .62, .76, .9, 1], [.145, .135, .115, .095, .125, .115, .04]); ry = rx_ * np.interp(z, [0, .5, .8, 1], [.85, .75, .62, .9]); ph = rng.uniform(0, 6)
    fold = 1 + .13 * np.interp(z, [0, .5, .85, 1], [1, .75, .3, 0])[:, None] * np.sin(a[None] * 7 + ph + 1.5 * np.sin(z[:, None] * 3 + ph)) + .06 * np.sin(a[None] * 3 + z[:, None] * 8 + ph); lean = .025 * np.sin(z * 3 + ph)
    P = np.stack([rx_[:, None] * fold * np.cos(a) + lean[:, None], ry[:, None] * fold * np.sin(a), np.repeat(z[:, None] * .82 + .06, n, 1)], -1); g.add(grid(P, wrap_v=True), mat); g.add(ball(.06, 10, 8, (.86, .95, 1.2)), mat, t=[lean[-1], -.012, .945]); g.add(lathe([(.065, .96), (.07, .99), (.075, 1.03), (.05, 1.0)], 9), mat, t=[lean[-1], 0, 0]); g.add(cbox(-.16, .16, -.13, .13, 0, .065, .015), mat)
    for q in (-1, 1): e = rng.uniform(.5, 1.3); s = np.array([q * .12, 0, .76]); k = s + [q * .05, -.05, -.15]; h = k + [-q * .05 * e, -.11, .06 * e]; g.add(tube([s, k, h], [.045, .042, .026], 7), mat); g.add(ball(.025, 6, 4), mat, t=h)
    if staff: g.add(tube([[h[0], h[1], .06], [h[0], h[1], 1.05]], .011, 5), mat); g.add(ball(.026, 6, 4), mat, t=[h[0], h[1], 1.06])
    return g
def airship(seed, ppl):
    """Nose to +x, 46 m long, origin at the envelope's middle."""
    rng = np.random.default_rng(seed); g = Geo(seed); L, Rr, n, m = 46, 6.6, 24, 34; t = np.linspace(0, 1, m); x = -L / 2 + L * t; r = Rr * (np.sin(np.clip(t, 1e-4, 1 - 1e-4) ** .86 * math.pi) ** .58); a = np.arange(n * 2) * TAU / n / 2; rr = r[:, None] * np.where(np.arange(n * 2) % 2, 1, .965); P = np.stack([np.repeat(x[:, None], n * 2, 1), rr * np.cos(a), rr * np.sin(a)], -1)
    band = .2 + .75 * rng.random(2); row = np.repeat(np.arange(m - 1), n * 2); col = np.tile(np.arange(n * 2) // 2, m - 1); g.add(grid(P, wrap_v=True), 'canvas', rnd=np.where((col % (4 + 2 * (seed % 2)) == seed % 2) | (abs(row - 17) < 2) | (row < 3) | (row > 29), band[0], .05 + .1 * rng.random((m, n))[row, col])); c = np.arange(25) * TAU / 24
    for k in (5, 10, 16, 22, 28): g.add(tube(np.c_[np.full(25, x[k]), r[k] * 1.005 * np.cos(c), r[k] * 1.005 * np.sin(c)], .07, 4), 'wood')
    g.add(lathe([(1.4, 0), (1.3, .5), (.5, 1.0), (.05, 1.6)], 12), 'brass', roty(math.pi / 2), [L / 2 - .7, 0, 0])
    for a in np.arange(4) * TAU / 4 + TAU / 8: M = rotx(a); V = np.array([[-L / 2 + 8, 3.6, 0], [-L / 2 + 1, 1.0, 0], [-L / 2 - 4, 6.6, 0], [-L / 2 + 1, 7.4, 0]]); [g.add((V + [0, 0, q], [np.array([[0, 1, 2, 3]])]), 'canvas', M, rnd=band[0]) for q in (-.06, .06)]; [g.add(rod(V[i], V[(i + 1) % 4], .09, 4), 'wood', M) for i in range(4)]
    z = -10.2; g.put(boat('barge', seed + 1, ppl), rotz(-math.pi / 2) @ np.diag([1.25, .95, 1.2]), [1, 0, z]); g.add(box(-6, 1, -1.3, 1.3, z + .3, z + 2.6), 'wood'); [g.add(bar(q, sg * 1.32, z + 1.6, .9, .06, .9), 'glass', rnd=.95) for q in (-5, -3.5, -2, -.5) for sg in (-1, 1)]; g.add(cbox(-6.4, 1.4, -1.6, 1.6, z + 2.6, z + 2.8, .05), 'brass')
    for q in np.linspace(-6, 8, 8): [g.add(rod([q, sg * 1.6, z + .7], [q * 1.35, sg * 5.2, -4.0], .05, 3), 'iron') for sg in (-1, 1)]
    for sg in (-1, 1): g.add(rod([-3, 0, z + 2], [-3, sg * 4.2, z + 2], .14, 5), 'wood'); g.add(lathe([(.1, -1.2), (.5, -.8), (.55, .6), (.2, 1.2)], 10), 'brass', roty(-math.pi / 2), [-3, sg * 4.2, z + 2]); [g.add(box(-.1, .1, -.22, .22, .2, 2.0), 'wood', rotx(q) @ rotz(.6), [-4.4, sg * 4.2, z + 2]) for q in (.3, .3 + TAU / 3, .3 + 2 * TAU / 3)]
    g.length = L; return g
def flag(seed, L=3.4, H=1.5, pole=5.5):
    """Pennant on a pole, flying towards +x. The cloth is waved every frame by world1."""
    g = Geo(seed); g.add(tube([[0, 0, -.5], [0, 0, pole]], [.07, .045], 5), 'wood'); g.add(ball(.12, 6, 4), 'brass', t=[0, 0, pole + .08]); u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 6)); tail = .5 * u if seed % 2 else 0 * u; P = np.stack([.05 + u * L, 0 * u, pole - .15 - H * (.5 + (v - .5) * (1 - tail))], -1); r = g.rng.random(); row = np.repeat(np.arange(5), 12); g.add(grid(P), 'cloth', rnd=np.where((row // (2 if seed % 3 else 1)) % 2, r, .02) if seed % 3 != 1 else r); return g
