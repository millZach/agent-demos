"""World 7 helper: cells, comb and the wax city, in plain numpy.
City blocks are modelled in a hexagon of circumradius 1 whose points face +-x; z = 0 is street level. A worker bee is about 0.5 long at this size."""
from w7_geo import *
S3 = math.sqrt(3)

# ---------------------------------------------------------------- one cell, circumradius 1, mouth at z = 0
def hexr(a, rnd=0.0):      # radius of a hexagon with its points on 0, 60, ... degrees, blended towards a circle
    q = (a % (PI / 3)) - PI / 6; return (1 - rnd) * math.cos(PI / 6) / np.cos(q) + rnd * .93
def hexlathe(prof, n=12, ph=0.0):
    """Profile [(r, z, roundness)...] round a hexagon."""
    a = TAU * np.arange(n) / n; return grid(np.array([np.c_[r * hexr(a, q) * np.cos(a + ph), r * hexr(a, q) * np.sin(a + ph), np.full(n, z)] for r, z, q in prof]), wrap_v=True)
def cell(depth=1.6, n=12, mat='wax', lip=.09, floor=True):
    g = Geo(); p = [(1.0, -.25, 0), (1.0, lip * .4, 0), (.93, lip, .1), (.845, lip * .55, .35), (.80, -.22, .55), (.78, -depth, .6)] + ([(.02, -depth - .22, 1)] if floor else []); V, F = hexlathe(p, n)
    g.add((V, F), mat, rnd=.5, a=np.repeat(np.c_[[.0, .0, -.12, .02, .20, .42, .5][:len(p)], [0, .6, 1, .7, .15, 0, 0][:len(p)], np.zeros(len(p))], n, 0)); return g
def disc(r, z, mat, bow=0.0, rings=2, n=12, rnd=.5, rough=0.0, seed=0, a=0.0):
    V, F = hexlathe([(r * (1 - k / rings) + .012 * (k == rings), z + bow * (1 - (1 - k / rings) ** 2), .5 + .5 * k / rings) for k in range(rings + 1)], n); V[:, 2] += rough * Wob(seed)(V, 3.0) if rough else 0; return Geo().add((V, F), mat, rnd=rnd, a=a)
def cells(n=12, depth=1.6):
    """The library of cells: every kind comes in a few hand-made versions."""
    L = {'empty': [cell(depth, n)]}
    def k(name, d, *adds): g = cell(d, n, floor=False); [g.put(a) for a in adds]; L.setdefault(name, []).append(g)
    for q in (.12, .34, .62): k('honey', q + .2, disc(.82, -q, 'honey', -.05))
    for q in (.20, .42): k('pollen', q + .25, disc(.82, -q, 'pollen', .16, 3 if n > 6 else 2, n, rough=.05, seed=int(q * 90)))
    for q, b in ((0, .24), (1, .17), (2, .30)): k('cap', .3, disc(.97, .03, 'cap', b, 3 if n > 6 else 2, n, rough=.03, seed=q + 3))
    for q in (0, 1): k('seal', .3, disc(.99, .06, 'wax_new', -.05, 3 if n > 6 else 2, n, rough=.045, seed=q + 7))
    for q in (0, 1):      # a fat white grub curled up in its food
        g = cell(.75, n, floor=False); g.put(disc(.80, -.62, 'royal', -.04)); a = np.linspace(.3 + q, 5.3 + q, 13 if n > 6 else 8); r = np.interp(np.linspace(0, 1, len(a)), [0, .12, .5, .88, 1], [.10, .21, .25, .20, .06]) * (1 + .07 * np.cos(np.arange(len(a)) * PI)); g.add(tube(np.c_[.43 * np.cos(a), .43 * np.sin(a), -.42 + .03 * np.sin(a * 2)], r, 8 if n > 6 else 5, True), 'larva', rnd=.5); L.setdefault('larva', []).append(g)
    g = cell(.9, n); g.add(tube(curve([(.1, 0, -.95), (.06, .04, -.7), (-.05, .06, -.5)], 5), [.04, .075, .08, .07, .03], 5, True), 'larva', rnd=.5); L['egg'] = [g]
    return L
def comb(g, L, p, a, kinds, rng, M=np.eye(3), o=(0, 0, 0), ph=0.0, age=0.0, wob=.05, tint=None):
    """Cells with circumradius a at p (n,2) in the plane M, o. kinds (n,) names. age (n,) goes into the first mask."""
    kinds = np.asarray(kinds); age = np.broadcast_to(age, (len(p),)); M = np.asarray(M, float); tint = rng.random(len(p)) if tint is None else tint
    for k in np.unique(kinds):
        i = np.flatnonzero(kinds == k); v = rng.integers(0, len(L[k]), len(i))
        for j, proto in enumerate(L[k]):
            q = i[v == j]
            if len(q): z = rng.normal(0, wob * a, len(q)); P = np.c_[p[q], z] @ M.T + np.asarray(o, float); g.many(proto, P, (M @ rz(ph))[None] if np.ndim(ph) == 0 else np.array([M @ rz(x) for x in ph[q]]), a * 1.004, rnd=tint[q], da=np.c_[age[q], 0 * q, 0 * q])
    return g
def soften(g, amp, f, seed):
    """Nothing here was made with a ruler."""
    return g.warp(lambda V: V + wob3(V, amp, f, seed) * [1, 1, .6])

# ---------------------------------------------------------------- small architecture
def hexprism(r, z0, z1, r1=None, bev=.03, ph=0.0, belly=0.0):
    r1 = r if r1 is None else r1; p = [(r, z0)] + ([((r + r1) / 2 + belly, (z0 + z1) / 2)] if belly else []) + [(r1, z1 - bev), (r1 - bev, z1), (.01, z1)]; return lathe(p, 6, ph)
def ring6(r, z, w, h, ph=0.0, n=6): return lathe([(r, z), (r + w, z + h * .25), (r + w, z + h * .75), (r, z + h)], n, ph)
def faces6(r, ph=0.0):
    """Middle of each side of a hexagonal shaft, with a frame: x along the wall, y up, z outwards."""
    out = []
    for k in range(6): a = ph + PI / 6 + k * PI / 3; n = np.array([math.cos(a), math.sin(a), 0]); out.append((n * r * math.cos(PI / 6), np.c_[np.cross([0, 0, 1], n), [0, 0, 1], n]))
    return out
def window(g, c, M, w, h=None, lit=False, frame='wax_new'):
    """A six-sided light with a thick lip, set into a wall."""
    s = np.array([w, h or w, w]); V, F = lathe([(1.22, -.02), (1.20, .16), (1.06, .26), (.90, .20), (.84, -.05)], 6, PI / 2); g.add((V * s, F), frame, M, c, rnd=.5, a=(.0, .8, 0)); V, F = lathe([(.90, .02), (.02, .02)], 6, PI / 2); g.add((V * s, F), 'lit' if lit else 'dark', M, c)
def arch_pts(w, h, n=9, point=.35):
    c = w * point; R_ = w / 2 + c; top = math.sqrt(max(R_ ** 2 - c ** 2, 1e-6)); a = np.linspace(PI, PI - math.acos(c / R_), n); L = np.r_[[[-w / 2, 0]], np.c_[c + R_ * np.cos(a), h - top + R_ * np.sin(a)]]; L[-1, 0] = 0; return np.r_[L, (L * [-1, 1])[::-1][1:]]
def doorway(g, c, M, w, h, t=.035, lit=False, mat='wax_new'):
    """A pointed doorway: a fat moulding and the dark (or the light) behind it."""
    p = arch_pts(w, h); q = np.c_[p, np.full(len(p), .01)]; g.add(tube(q, t, 7, True), mat, M, c, rnd=.5, a=(.0, .6, 0)); g.add(tube(q * [1.22, 1.10, 1] - [0, 0, .01], t * .7, 6, True), mat, M, c, rnd=.5, a=(.1, .4, 0)); n = len(p); V = np.r_[np.c_[p, np.full(n, .012)], [[0, h * .4, .012]]]; i = np.arange(n - 1); g.add((V, [np.c_[i + 1, i, np.full(n - 1, n)], np.array([[0, n - 1, n]])]), 'lit' if lit else 'dark', M, c)
def drip(g, p, L, r, mat='wax', n=7):
    p = np.asarray(p, float); z = np.array([0, .25, .6, .82, .94, 1.0]); g.add(tube(p - np.c_[0 * z, 0 * z, z * L], r * np.array([1.2, .62, .42, .62, .55, .08]), n, True), mat, rnd=.5, a=.0)
def dome(g, r, z, h, mat='cap', n=24, ribs=6, rib='wax', ph=0.0, lantern=True):
    t = np.linspace(0, PI / 2, 9); g.add(lathe(np.c_[np.maximum(np.cos(t), .01) * r, z + np.sin(t) ** .9 * h], n, ph), mat, rnd='f' if n < 13 else .5, a=(.0, .1, 0))
    for k in range(ribs): a = ph + k * TAU / ribs; q = np.linspace(0, PI / 2 * .96, 9); g.add(tube(np.c_[np.cos(q) * r * 1.01 * math.cos(a), np.cos(q) * r * 1.01 * math.sin(a), z + np.sin(q) ** .9 * h * 1.01], r * .055 * np.linspace(1, .55, 9), 6), rib, rnd=.5, a=(.1, .5, 0))
    if lantern: g.add(lathe([(r * .20, z + h * .97), (r * .20, z + h * 1.12), (r * .26, z + h * 1.14), (r * .15, z + h * 1.34), (r * .04, z + h * 1.5), (r * .045, z + h * 1.62), (.001, z + h * 1.68)], 8), 'wax_new', rnd=.5, a=(0, .5, 0))
def skep(g, c, r, h, rng, door=None, mat='wax', rings=9):
    """A coiled straw-hive shape, the oldest house there is."""
    z, p = 0.0, []
    for k in range(rings): q = (k + .5) / rings; rr = r * (1 - q ** 2.6) ** .55 * (1 + .12 * math.sin(q * PI)); dz = h / rings; p += [(rr * .955, z), (rr * 1.02, z + dz * .30), (rr * 1.02, z + dz * .70)]; z += dz
    p += [(r * .12, z), (.001, z + h * .02)]; g.add(lathe(p, 14, rng.random()), mat, t=c, rnd=.5, a=(rng.uniform(0, .5), .2, 0)); a = rng.uniform(0, TAU) if door is None else door; n = np.array([math.cos(a), math.sin(a), 0]); doorway(g, np.asarray(c) + n * r * 1.00 + [0, 0, .0], np.c_[np.cross([0, 0, 1], n), [0, 0, 1], n], r * .50, h * .36, r * .06, rng.random() < .25); g.add(ball(r * .13, 8, 6), 'wax_new', t=np.asarray(c) + [0, 0, h * 1.02])
def heap(g, c, r, rng, col=None, n=46):
    """A heap of pollen pellets, each the size of a bee's head."""
    col = rng.random() if col is None else col; k = np.arange(n); q = np.sqrt(k / n); a = k * 2.39996; P = np.c_[r * q * np.cos(a), r * q * np.sin(a), r * .75 * (1 - q) ** .9] + rng.normal(0, r * .04, (n, 3)); s = r * .19 * rng.uniform(.75, 1.2, n); g.many(Geo(int(col * 1e4)).add(ball(1, 6, 4), 'pollen', rnd=col), np.asarray(c) + P, rng.uniform(0, TAU, n), np.c_[s, s, s * .85], rnd=np.clip(col + rng.normal(0, .015, n), 0, .999))
def bowl(g, c, r, rng, fill='honey', h=.5, mat='wax', col=.5): g.add(lathe([(r * .55, 0), (r * .85, r * h * .35), (r, r * h), (r * .93, r * h * 1.04), (r * .84, r * h * .85)], 12), mat, t=c, rnd=.5, a=(.3, .3, 0)); g.put(disc(r * .95, r * h * .86, fill, r * (.16 if fill == 'pollen' else -.02), 2, 12, col), t=c)
def stall(g, c, rot, s, rng):
    """Four propolis posts, a petal for an awning, and bowls of pollen under it."""
    M = rz(rot); c = np.asarray(c, float); T = lambda p: np.asarray(p, float) @ M.T * s + c
    for x, y, h in ((-.5, -.36, .62), (.5, -.36, .62), (-.5, .36, .84), (.5, .36, .84)): g.add(tube(T([[x, y, 0], [x, y, h]]), .030 * s, 5, True), 'propolis', rnd=.5)
    u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 7), indexing='ij'); w = np.sqrt(1 - .30 * u ** 2); P = np.stack([u * .68, v * .54 * w - .03, .74 + .13 * v - .10 * u ** 2 + .025 * np.sin(u * 9) * (1 + v)], -1); g.add((T(P.reshape(-1, 3)), grid(P)[1]), 'petal', a=np.c_[(u.ravel() + 1) / 2, (v.ravel() + 1) / 2, 0 * u.ravel()])
    for x in (-.32, 0, .32): k = rng.random(); (heap(g, T([x, rng.uniform(-.1, .1), .02]), .15 * s, rng, k, 22) if rng.random() < .6 else bowl(g, T([x, rng.uniform(-.1, .1), 0]), .15 * s, rng, 'pollen' if rng.random() < .6 else 'honey', .7, col=k))

# ---------------------------------------------------------------- blocks
CA = .732 / 7.0                               # circumradius of a cell in a block: sixty-one of them fill it
def curb(g, r=.90, h=.07, w=.055, z=0.0, mat='wax', bump=True):
    """The low wall round a block, thick and worn on top."""
    n = 8; P = np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b in zip(ngon(6, r), np.roll(ngon(6, r), -1, 0))]); e = len(P); rr = lambda o: P * (1 - o / (np.linalg.norm(P, axis=1)[:, None] + 1e-9)); t = .5 + .5 * np.sin(np.arange(e) * TAU / n * 1.0)
    L = [(0, z - .02, 0), (0, z + h * .6, 0), (w * .25, z + h, 1), (w * .75, z + h, 1), (w, z + h * .55, .3), (w * 1.05, z + .004, 0), (w * 2.1, z - .030, 0), (w * 2.2, z - .25, 0)]; V, F = grid(np.array([np.c_[rr(o), np.full(e, q) + (.012 * t if k in (2, 3) else 0)] for k, (o, q, _) in enumerate(L)]), wrap_v=True); g.add((V, F), mat, rnd=.5, a=np.repeat([[0, q, 0] for _, _, q in L], e, 0))
def base(g, r=.88, z=0.0, mat='wax', a=.2): V, F = fan_top(ngon(6, r), z, 4); g.add((V, F), mat, rnd=.5, a=(a, 0, 0))
def block_comb(L, seed, mix, age=.3, a=CA, rise=0.0):
    """A block of working comb. mix = {kind: share}; kinds cluster, the way bees fill a comb."""
    rng = np.random.default_rng(seed); g = Geo(seed); p = hexgrid(a, .95, PI / 6); p = p[in_hex(p, 4.02 * S3 * a)]; w = Wob(seed, 8); q = np.c_[p, 0 * p[:, :1]]; v = w(q, 1.1) + rng.normal(0, .25, len(p)); o = np.argsort(np.argsort(v)) / len(p); ks = list(mix); c = np.cumsum([mix[k] for k in ks]); c = c / c[-1]; kinds = np.array(ks)[np.minimum(np.searchsorted(c, o), len(ks) - 1)]
    z = rise * (1 - (np.hypot(*p.T) / .9) ** 2); P = np.c_[p, z]
    for k in np.unique(kinds):
        i = np.flatnonzero(kinds == k); va = rng.integers(0, len(L[k]), len(i))
        for j, pr in enumerate(L[k]):
            m = i[va == j]
            if len(m): g.many(pr, P[m] + np.c_[0 * m, 0 * m, rng.normal(.03, .05 * a, len(m))], np.full(len(m), PI / 6), a * 1.004, rnd=rng.random(len(m)) if k != 'pollen' else np.clip(.5 + .28 * w(q[m] + 7, .9) + rng.normal(0, .06, len(m)), 0, .999), da=np.c_[age + .16 * w(q[m], 1.4), 0 * m, 0 * m])
    curb(g); return soften(g, .010, 1.6, seed)
def shaft(g, c, r, z0, z1, rng, rows=2, cols=1, taper=.92, lit=.12, mat='wax', age=.2, ph=0.0, but=True):
    """One storey of a tower: a hexagonal shaft with corner ribs, lights and a moulded head."""
    c = np.asarray(c, float); r1 = r * taper; g.add(lathe([(r * 1.10, z0), (r * 1.08, z0 + .05 * r), (r, z0 + .13 * r), ((r + r1) / 2 * 1.015, (z0 + z1) / 2), (r1, z1 - .10 * r), (r1 * 1.12, z1 - .03 * r), (r1 * 1.12, z1), (.01, z1)], 6, ph), mat, t=c, rnd=.5, a=(age, 0, 0))
    if but:
        for k in range(6): a = ph + k * PI / 3; u = np.array([math.cos(a), math.sin(a), 0]); g.add(tube(c + np.array([u * r * 1.10 + [0, 0, z0], u * r * 1.08 + [0, 0, z0 + (z1 - z0) * .35], u * (r + r1) / 2 * 1.02 + [0, 0, z0 + (z1 - z0) * .7], u * r1 * 1.0 + [0, 0, z1 - .05 * r]]), r * np.array([.13, .115, .085, .06]), 6, True), mat, rnd=.5, a=(age + .12, .4, 0))
    for (p, M) in faces6((r + r1) / 2, ph):
        for j in range(rows):
            zz = z0 + (z1 - z0) * (j + .62) / (rows + .25)
            for i in range(cols): x = (i - (cols - 1) / 2) * r * .95 / cols; window(g, c + p * 1.012 + M @ np.array([x, 0, 0]) + [0, 0, zz], M, r * (.15 if cols == 1 else .115), r * (.22 if cols == 1 else .165), rng.random() < lit * .5)
def tower(seed, kind=0):
    """0: three-storey keep with a capped dome, 1: slim spire, 2: a keep that carries an open honey tank."""
    rng = np.random.default_rng(40 + seed); g = Geo(seed); base(g); curb(g); H = [(.62, 0, .85, 2, 2), (.47, .85, 1.62, 2, 1), (.33, 1.62, 2.28, 1, 1)] if kind == 0 else [(.46, 0, .9, 2, 1), (.35, .9, 1.75, 2, 1), (.26, 1.75, 2.55, 2, 1), (.17, 2.55, 3.1, 1, 1)] if kind == 1 else [(.66, 0, .75, 2, 2), (.56, .75, 1.35, 1, 2)]
    for k, (r, z0, z1, ro, co) in enumerate(H):
        shaft(g, (0, 0, 0), r, z0, z1, rng, ro, co, .93, age=.15 + .1 * k * (seed % 2))
        if k < len(H) - 1 or kind == 2:      # a walk with brackets under it
            R_ = r * 1.12; g.add(ring6(R_ * .86, z1 - .02, R_ * .36, .05), 'wax', rnd=.5, a=(.2, .5, 0)); [g.add(tube([np.array([math.cos(a), math.sin(a), 0]) * R_ * .90 + [0, 0, z1 - .17], np.array([math.cos(a), math.sin(a), 0]) * R_ * 1.18 + [0, 0, z1 - .01]], [.030, .042], 5), 'wax_old') for a in np.arange(12) * PI / 6]
            [g.add(tube([p, p + [0, 0, .09]], .015, 4, True), 'wax_new') for p in np.concatenate([np.linspace(a, b, 4, endpoint=False) for a, b in zip(ngon(6, R_ * 1.17), np.roll(ngon(6, R_ * 1.17), -1, 0))]) @ np.array([[1.0, 0, 0], [0, 1, 0]]) + [0, 0, z1 + .02]]; V, F = ring6(R_ * 1.14, z1 + .10, .035, .030); g.add((V, F), 'wax_new', rnd=.5, a=(0, .7, 0))
    r, z1 = H[-1][0] * .93, H[-1][2]
    if kind == 0: dome(g, r * 1.02, z1, .42)
    elif kind == 1: g.add(lathe([(r * 1.2, z1), (r * 1.05, z1 + .05), (r * .72, z1 + .42), (r * .30, z1 + .85), (r * .12, z1 + 1.05), (r * .20, z1 + 1.10), (.001, z1 + 1.25)], 6), 'cap', rnd='f', a=(0, .2, 0))
    else:
        g.add(hexlathe([(r * 1.0, z1, 0), (r * 1.16, z1 + .20, 0), (r * 1.18, z1 + .34, 0), (r * 1.08, z1 + .37, 0), (r * 1.02, z1 + .22, .2)], 12), 'wax_new', rnd=.5, a=(0, .5, 0)); g.put(disc(r * 1.06, z1 + .28, 'honey', -.01, 3)); [drip(g, np.array([math.cos(a), math.sin(a), 0]) * r * 1.13 + [0, 0, z1 + .30], rng.uniform(.15, .5), .030, 'honey') for a in rng.uniform(0, TAU, 5)]
    for k in range(6):      # piers and flying buttresses at the foot
        a = k * PI / 3 + PI / 6; u = np.array([math.cos(a), math.sin(a), 0]); r0 = H[0][0]
        if kind != 1 and k % 2 == 0: doorway(g, u * r0 * .90 + [0, 0, .0], np.c_[np.cross([0, 0, 1], u), [0, 0, 1], u], .20, .30, .026, rng.random() < .25); continue
        o = min(r0 + .20, .74); g.add(lathe([(.065, 0), (.055, .32), (.07, .35), (.02, .47)], 6), 'wax', t=u * o, rnd=.5, a=(.2, .3, 0)); g.add(tube(curve([u * o + [0, 0, .34], u * (o * .5 + r0 * .45) + [0, 0, .58], u * r0 * .86 + [0, 0, .70]], 7), .030, 6), 'wax', rnd=.5, a=(.1, .5, 0))
    return soften(g, .014, 1.3, seed)
def pipes(seed, L):
    """A hill of comb columns, stepped like basalt, each with its own cell on top."""
    rng = np.random.default_rng(70 + seed); g = Geo(seed); a = .732 / 4; p = hexgrid(a, .95, PI / 6); p = p[in_hex(p, 2.02 * S3 * a)]; w = Wob(seed, 6); r = np.hypot(*p.T); h = np.clip(.95 - r * .85 + .22 * w(np.c_[p, 0 * r], 1.2), .06, None) * (1 + .5 * (seed % 2)); curb(g)
    for q, z in zip(p, h): g.add(lathe([(a * .985, -.25), (a * .985, z * .5), (a * .97, z)], 6, PI / 6), 'wax', t=(*q, 0), rnd=rng.random(), a=np.repeat([[.55, 0, 0], [.35, 0, 0], [.08, .5, 0]], 6, 0))
    k = rng.choice(['cap', 'cap', 'honey', 'empty', 'seal'], len(p)); comb(g, L, p, a * .985, k, rng, ph=PI / 6, age=.15, wob=0, tint=None) if False else [g.many(L[q][rng.integers(len(L[q]))], [(*x, z)], np.array([PI / 6]), a * .985, rnd=[rng.random()], da=[[.12, 0, 0]]) for q, x, z in zip(k, p, h)]
    for q, z in zip(p, h):
        if rng.random() < .45 and z > .3: f = faces6(a, PI / 6)[rng.integers(6)]; window(g, np.r_[q, z * .6] + f[0] * 1.0, f[1], a * .26, a * .36, rng.random() < .15)
    return soften(g, .010, 1.4, seed)
def hall(seed):
    """A vaulted hall: six great doors, ribs that meet in a lantern, light inside."""
    rng = np.random.default_rng(90 + seed); g = Geo(seed); base(g); curb(g); r, h = .62, .56; g.add(lathe([(r * 1.06, 0), (r * 1.04, .05), (r, .09), (r, h - .06), (r * 1.08, h), (r * 1.08, h + .04), (r * .94, h + .05)], 6), 'wax', rnd=.5, a=(.15, 0, 0))
    for n_, (p, M) in enumerate(faces6(r)): doorway(g, p * 1.01, M, .36, .44, .032, n_ % 3 == 0); [window(g, p * 1.012 + M @ np.array([x, 0, 0]) + [0, 0, .40], M, .045, .06, False) for x in (-.24, .24)]
    t = np.linspace(0, PI / 2, 10); n = 24; a = np.arange(n) * TAU / n; R_ = (r * .98 * np.cos(t) ** .85)[:, None] * hexr(a, 0)[None] * (1 + .05 * np.abs(np.cos(a * 3))[None] * np.sin(2 * t)[:, None]); g.add(grid(np.stack([R_ * np.cos(a), R_ * np.sin(a), np.repeat((h + .04 + .62 * np.sin(t))[:, None], n, 1)], -1), wrap_v=True), 'cap', rnd=.5, a=(0, .1, 0))
    for k in range(6):
        b = k * PI / 3; q = np.linspace(0, PI / 2 * .95, 9); u = np.array([math.cos(b), math.sin(b)]); rr = r * 1.0 * np.cos(q) ** .85 * 1.02; g.add(tube(np.c_[np.outer(rr, u), h + .04 + .62 * np.sin(q)], .030 * np.linspace(1.1, .7, 9), 6), 'wax_new', rnd=.5, a=(0, .5, 0)); o = .80; U = np.array([*u, 0]); g.add(lathe([(.075, 0), (.060, .42), (.080, .45), (.075, .49), (.015, .66)], 6), 'wax', t=U * o, rnd=.5, a=(.2, .3, 0)); g.add(tube(curve([U * o + [0, 0, .44], U * .72 + [0, 0, .60], U * r * .97 + [0, 0, .66]], 7), .028, 6), 'wax', rnd=.5, a=(.1, .5, 0))
    g.add(lathe([(.13, h + .62), (.12, h + .80), (.15, h + .82), (.08, h + .93), (.02, h + 1.06), (.001, h + 1.15)], 6), 'wax_new', rnd=.5); [window(g, p + [0, 0, h + .72], M, .032, .05, False) for p, M in faces6(.125)]; return soften(g, .010, 1.3, seed)
def market(seed):
    """Stalls round an open middle where pollen is weighed and heaped."""
    rng = np.random.default_rng(110 + seed); g = Geo(seed); base(g, a=.05, mat='floor'); curb(g, h=.05)
    for k in range(9):
        a = k * TAU / 9 + .2; stall(g, (.60 * math.cos(a), .60 * math.sin(a), .0), a + PI / 2 + rng.uniform(-.2, .2), .30 * rng.uniform(.85, 1.1), rng)
    for k in range(5): a = rng.uniform(0, TAU); r = rng.uniform(.05, .30); heap(g, (r * math.cos(a), r * math.sin(a), 0), rng.uniform(.06, .12), rng)
    for k in range(6): a = rng.uniform(0, TAU); r = rng.uniform(.30, .42); bowl(g, (r * math.cos(a), r * math.sin(a), 0), rng.uniform(.035, .06), rng, rng.choice(['honey', 'pollen', 'royal']), col=rng.random())
    return soften(g, .006, 1.4, seed)
def village(seed):
    """Skeps huddled round a little yard."""
    rng = np.random.default_rng(130 + seed); g = Geo(seed); base(g, a=.1, mat='floor'); curb(g, h=.05); P = [(0, 0, .25)] if seed % 2 else []
    for _ in range(400):
        q = rng.uniform(-.75, .75, 2); r = rng.uniform(.11, .24)
        if in_hex(q[None], .86 - r * 1.15)[0] and all(math.hypot(q[0] - x, q[1] - y) > (r + s) * 1.06 for x, y, s in P) and len(P) < 12: P.append((*q, r))
    for x, y, r in P: skep(g, (x, y, 0), r, r * rng.uniform(1.5, 2.1), rng, math.atan2(-y, -x) + rng.uniform(-.5, .5), rng.choice(['wax', 'wax', 'wax_new', 'cap']))
    for k in range(7): a = rng.uniform(0, TAU); r = rng.uniform(.1, .7); (heap if rng.random() < .5 else bowl)(g, (r * math.cos(a), r * math.sin(a), 0), rng.uniform(.03, .05), rng)
    return soften(g, .007, 1.4, seed)
def works(seed, L):
    """Where wax is made: tongues of fresh comb hang from a propolis frame, vats of honey, stacks of wax plates."""
    rng = np.random.default_rng(150 + seed); g = Geo(seed); base(g, a=.25, mat='floor'); curb(g, h=.05)
    for x in (-.34, .02, .38):
        w = .50 if x else .62; [g.add(tube(curve([(x, s * w, 0), (x + rng.uniform(-.03, .03), s * w * .98, .5), (x, s * w * .92, .98)], 6), [.035, .030, .028, .028, .026, .026], 6, True), 'propolis', rnd=.5) for s in (-1, 1)]; g.add(tube(curve([(x, -w, .95), (x, 0, 1.02), (x, w, .95)], 8), .030, 6, True), 'propolis', rnd=.5)
        a = .052; p = hexgrid(a, w, 0); e = .10 + .74 * np.sqrt(np.clip(1 - (p[:, 0] / (w * .86)) ** 2, 0, 1)) * (.9 + .1 * Wob(seed + int(abs(x) * 10) + 5)(np.c_[p, 0 * p[:, :1]] * [1, 0, 0], 2.5)); keep = (p[:, 1] < -.02) & (-p[:, 1] < e) & (np.abs(p[:, 0]) < w * .82); p = p[keep]
        for s in (-1, 1): M = np.c_[[0, s * 1.0, 0], [0, 0, 1], [s * 1.0, 0, 0]]; comb(g, L, p * [1, 1], a, rng.choice(['empty', 'empty', 'empty', 'honey', 'seal'], len(p)), rng, M, (x + s * .028, 0, .96), PI / 6 * 0, age=-.1 + .5 * (p[:, 1] > -.2))
    for k in range(4): a = rng.uniform(-.6, .6) + (k % 2) * PI; r = .70; bowl(g, (r * math.cos(a) * .95, r * math.sin(a) * .8, 0), .10, rng, 'honey', .9)
    for k in range(8):
        a = rng.uniform(0, TAU); r = rng.uniform(.55, .74); c = np.array([r * math.cos(a), r * math.sin(a), 0]); [g.add(hexprism(.055, .03 * j, .03 * j + .026, bev=.005, ph=rng.random()), 'wax_new', t=c + np.r_[rng.normal(0, .004, 2), 0], rnd=.5) for j in range(rng.integers(2, 7))]
    return soften(g, .008, 1.4, seed)
def dance(seed):
    """The dance floor: polished, a worn figure of eight, steps all round."""
    g = Geo(seed); base(g, .62, .02, 'polish', .0); [g.add(lathe([(.62 + .065 * k, .0), (.62 + .065 * k, .05 + .045 * k), (.645 + .065 * k, .06 + .045 * k), (.69 + .065 * k, .055 + .045 * k)], 6), 'wax', rnd=.5, a=(.1 * k, .5, 0)) for k in range(4)]; t = np.linspace(0, TAU, 60, endpoint=False); p = np.c_[.16 * np.sin(2 * t), .33 * np.sin(t), np.full(60, .026)]; g.add(tube(np.r_[p, p[:1]], .010, 5), 'wax_old', rnd=.5); return soften(g, .006, 1.4, seed)
def vat(seed):
    """One great tank of honey with a sluice."""
    rng = np.random.default_rng(170 + seed); g = Geo(seed); g.add(hexlathe([(.92, -.25, 0), (.90, .24, 0), (.94, .30, 0), (.90, .35, 0), (.83, .34, 0), (.80, .24, .05), (.79, .10, .1)], 36), 'wax', rnd=.5, a=np.repeat([[.4, 0, 0], [.2, .2, 0], [0, .8, 0], [0, 1, 0], [0, .7, 0], [.2, .1, 0], [.3, 0, 0]], 36, 0)); g.put(disc(.84, .22, 'honey', -.004, 4, 36))
    for a in rng.uniform(0, TAU, 5): u = np.array([math.cos(a), math.sin(a), 0]); drip(g, u * .90 * hexr(np.array([a]))[0] * 1.03 + [0, 0, .33], rng.uniform(.15, .32), .028, 'honey')
    for k in range(6): a = k * PI / 3; u = np.array([math.cos(a), math.sin(a), 0]); g.add(lathe([(.085, 0), (.075, .36), (.095, .40), (.085, .45), (.03, .56), (.001, .62)], 6, a), 'wax_new', t=u * .90, rnd=.5, a=(.05, .4, 0))
    return soften(g, .010, 1.2, seed)
def plinth(seed, L, face=True, depth=2.4):
    """What a block stands on. face=True shows comb on its sides, cells opening outwards as bees build them."""
    rng = np.random.default_rng(190 + seed); g = Geo(seed); r = .895; a = CA * 1.05; z = np.linspace(-depth, -.215, 9); V, F = lathe([(r * (1.0 if not face else .97) * (1 + .012 * math.sin(k * 2.2 + seed)), q) for k, q in enumerate(z)] + [(r * .98, -.210), (.01, -.210)], 6); g.add((V, F), 'wax', rnd=.5, a=np.repeat(np.c_[np.r_[.9 + .9 * z / depth * 0 - .5 * (z / depth + 1), .2, .2], np.zeros(11), np.zeros(11)], 6, 0))
    if face:
        p0 = hexgrid(a, 3.0, PI / 6)
        for k, (c, M) in enumerate(faces6(r * .985)):
            p = p0[(np.abs(p0[:, 0]) < r * .5 - a * .6) & (np.abs(p0[:, 1]) < depth / 2 - a)]; zz = p[:, 1] - depth / 2; v = Wob(seed * 7 + k)(np.c_[p, 0 * p[:, :1]], .8) + rng.normal(0, .3, len(p)); kd = np.where(v > 1.1, 'honey', np.where(v > .2, 'cap', np.where(v > -.5, 'empty', np.where(v > -1.0, 'seal', 'pollen')))); comb(g, L, p, a, kd, rng, M, c - [0, 0, depth / 2], PI / 6, age=.12 - zz / depth * .65, wob=.2)
    return soften(g, .014, 1.1, seed)

# ---------------------------------------------------------------- wards: seven blocks together
def ward_centres(): return np.r_[[[0, 0]], S3 * ngon(6, 1.0, PI / 6)]
def ward_outline(r=1.0):
    """The eighteen corners round seven hexagons, counter-clockwise."""
    P = np.concatenate([c + ngon(6, 1.0) for c in ward_centres()]); k = np.round(P, 4); u, n = np.unique(k, axis=0, return_counts=True); u = u[n < 3]; return u[np.argsort(np.arctan2(u[:, 1], u[:, 0]))] * r
def plate(seed, depth=3.4, inset=.13):
    """The ground a ward stands on, with a bank towards the canals."""
    P = ward_outline(); Q = np.concatenate([np.linspace(a, b, 5, endpoint=False) for a, b in zip(P, np.roll(P, -1, 0))]); n = len(Q); w = Wob(seed, 8); j = 1 + .006 * w(np.c_[Q, 0 * Q[:, :1]], 1.4)[:, None]; g = Geo(seed); pr = [(inset - .05, -depth), (inset - .03, -.40), (inset, -.16), (inset + .01, -.07), (inset + .05, -.055), (inset + .10, -.06)]; R_ = [np.c_[offset(P, 0) if False else shrink(Q, o) * j, np.full(n, z)] for o, z in pr]; V, F = grid(np.array(R_), wrap_v=True); g.add((V, F), 'wax', rnd=.5, a=np.repeat([[.9, 0, 0], [.6, 0, 0], [.3, .4, 0], [.1, .9, 0], [.1, .6, 0], [.25, 0, 0]], n, 0)); c = R_[-1]; g.add((np.r_[c, [[0, 0, -.06]]], [np.c_[np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)]]), 'floor', rnd=.5, a=(.25, 0, 0)); return g
def dense(P, n=5): return np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b in zip(P, np.roll(P, -1, 0))])
def inside(p, Q):
    """Points inside a closed outline."""
    x, y = p[:, 0][:, None], p[:, 1][:, None]; a, b = Q[None], np.roll(Q, -1, 0)[None]; c = ((a[..., 1] > y) != (b[..., 1] > y)) & (x < (b[..., 0] - a[..., 0]) * (y - a[..., 1]) / (b[..., 1] - a[..., 1] + 1e-12) + a[..., 0]); return c.sum(1) % 2 == 1
def shrink(Q, o):
    r = np.linalg.norm(Q, axis=1)[:, None]; e = unit(np.roll(Q, -1, 0) - np.roll(Q, 1, 0)); return Q - np.c_[e[:, 1], -e[:, 0]] * o
def lake(seed):
    """A ward that is all honey: still, deep, with moorings. The quiet place between towns."""
    rng = np.random.default_rng(210 + seed); P = ward_outline(); Q = np.concatenate([np.linspace(a, b, 5, endpoint=False) for a, b in zip(P, np.roll(P, -1, 0))]); n = len(Q); g = Geo(seed); pr = [(.10, -3.4), (.12, -.1), (.13, .07), (.17, .12), (.24, .12), (.29, .06), (.31, -.10)]; R_ = np.array([np.c_[shrink(Q, o), np.full(n, z)] for o, z in pr]); R_ += wob3(R_, .012, 1.2, seed); g.add(grid(R_, wrap_v=True), 'wax', rnd=.5, a=np.repeat([[.8, 0, 0], [.3, .2, 0], [0, .9, 0], [0, 1, 0], [0, .8, 0], [.1, .4, 0], [.2, 0, 0]], n, 0)); g.add((np.r_[np.c_[shrink(Q, .30), np.full(n, -.02)], [[0, 0, -.02]]], [np.c_[np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)]]), 'honey', rnd=.5)
    for k in range(5):      # stepping stones of wax and a jetty
        a = rng.uniform(0, TAU); c = np.array([math.cos(a), math.sin(a)]) * rng.uniform(.5, 1.5); g.add(hexprism(rng.uniform(.10, .22), -.05, .05, bev=.02, ph=rng.random()), 'wax_new', t=(*c, 0), rnd=.5, a=(0, .4, 0))
    for a in rng.uniform(0, TAU, 2): u = np.array([math.cos(a), math.sin(a), 0]); v = np.cross([0, 0, 1], u); [g.add(tube([u * 2.25 + v * s + [0, 0, .07], u * 1.35 + v * s + [0, 0, .07]], .030, 5, True), 'wax_old') for s in (-.07, 0, .07)]; [g.add(tube([u * q + v * s - [0, 0, .1], u * q + v * s + [0, 0, .16]], .022, 5, True), 'propolis') for q in (1.4, 1.7, 2.0) for s in (-.12, .12)]
    return g
def meadow(seed, L):
    """A ward of sealed comb, gently domed: pale, calm, with a few cells being opened."""
    rng = np.random.default_rng(230 + seed); g = Geo(seed); a = .150; p = hexgrid(a, 2.7, PI / 6 + .33); p = p[inside(p, shrink(dense(ward_outline()), .20 + a * .8))]; r = np.hypot(*p.T); z = .34 * (1 - (r / 2.6) ** 2); w = Wob(seed)(np.c_[p, 0 * r], .55); k = np.where(w > 1.35, 'empty', np.where(rng.random(len(p)) < .03, 'honey', 'cap' if seed % 2 else 'seal')); k = np.where((w > 1.0) & (w <= 1.35), 'larva' if seed % 2 else 'honey', k)
    for q in np.unique(k):
        i = np.flatnonzero(k == q); v = rng.integers(0, len(L[q]), len(i)); [g.many(pr, np.c_[p[i[v == j]], z[i[v == j]] + rng.normal(0, .008, (v == j).sum())], np.full((v == j).sum(), PI / 6 + .33), a * 1.004, rnd=rng.random((v == j).sum()), da=np.c_[.10 + .10 * w[i[v == j]], 0 * i[v == j], 0 * i[v == j]]) for j, pr in enumerate(L[q]) if (v == j).any()]
    Q = ward_outline(); Q = np.concatenate([np.linspace(x, y, 5, endpoint=False) for x, y in zip(Q, np.roll(Q, -1, 0))]); n = len(Q); pr = [(.08, -3.4), (.09, -.1), (.10, .05), (.14, .10), (.20, .08), (.27, .02), (.60, -.06), (1.2, -.02)]; g.add(grid(np.array([np.c_[shrink(Q, o) if o < .5 else Q * (1 - o / 2.4), np.full(n, q)] for o, q in pr]), wrap_v=True), 'wax', rnd=.5, a=np.repeat([[.8, 0, 0], [.3, .2, 0], [0, .9, 0], [0, 1, 0], [.1, .5, 0], [.3, 0, 0], [.5, 0, 0], [.5, 0, 0]], n, 0)); return soften(g, .012, .9, seed)
def cathedral(seed):
    """The landmark of a province: a great stepped tower with six lesser ones joined to it by flying buttresses."""
    rng = np.random.default_rng(250 + seed); g = Geo(seed); V, F = fan_top(ngon(6, 2.25, PI / 6), .0, 3); g.add((V, F), 'floor', rnd=.5, a=(.1, 0, 0)); H = [(1.05, 0, 1.2, 2, 3), (.80, 1.2, 2.3, 2, 2), (.58, 2.3, 3.3, 2, 2), (.40, 3.3, 4.1, 1, 1)]
    for r, z0, z1, ro, co in H: shaft(g, (0, 0, 0), r, z0, z1, rng, ro, co, .94, .10, age=.12, ph=PI / 6); g.add(ring6(r * .94, z1 - .03, r * .18, .07, PI / 6), 'wax_new', rnd=.5, a=(0, .6, 0)); [g.add(lathe([(.05, 0), (.045, .16), (.065, .18), (.001, .36)], 6), 'wax_new', t=(*q, z1 + .03), rnd=.5) for q in ngon(6, r * 1.06, PI / 6)]
    dome(g, .39, 4.1, .62, ph=PI / 6)
    for p, M in faces6(1.04, PI / 6): doorway(g, p * 1.0, M, .42, .66, .05, rng.random() < .4)
    for k in range(6):
        u = np.r_[ngon(6, 1.0)[k], 0]; c = u * 1.72; h = 1.5 + .5 * (k % 2) + rng.uniform(-.1, .2); shaft(g, c, .30, 0, h * .6, rng, 2, 1, .92, .10, age=.2); shaft(g, c, .24, h * .6, h, rng, 1, 1, .92, .10, age=.15); g.add(lathe([(.27, h), (.24, h + .05), (.15, h + .38), (.05, h + .72), (.07, h + .76), (.001, h + .90)], 6), 'cap', t=c, rnd='f', a=(0, .2, 0))
        for z0, z1, r in ((h * .55, 1.15, .050), (h * .95, 2.2, .042)): q = curve([c - u * .22 + [0, 0, z0], u * 1.25 + [0, 0, (z0 + z1) / 2 + .22], u * (.98 if z1 < 2 else .78) + [0, 0, z1 + .12]], 9); g.add(tube(q, r, 7), 'wax', rnd=.5, a=(.1, .5, 0)); [drip(g, q[j], rng.uniform(.10, .26), .018, 'wax') for j in (3, 5)]
    return soften(g, .022, .8, seed)
def bridge(seed):
    """A hump of wax over a canal, along x, one long, with a rail of little cells."""
    rng = np.random.default_rng(270 + seed); g = Geo(seed); x = np.linspace(-.62, .62, 15); top = .16 * np.cos(x * 2.45) ** 1.0; low = np.where(np.abs(x) < .40, .13 * np.sqrt(np.clip(1 - (x / .40) ** 2, 0, 1)) - .06, -.35); w = .13 + .035 * (np.abs(x) / .62) ** 2
    V = np.stack([np.c_[x, -w, low], np.c_[x, -w, top], np.c_[x, w, top], np.c_[x, w, low]], 1); P, F = grid(V, wrap_v=True); g.add((P, [q[:, ::-1] for q in F]), 'wax', rnd=.5, a=np.tile([[.4, 0, 0], [.1, .7, 0], [.1, .7, 0], [.4, 0, 0]], (15, 1)))
    for s in (-1, 1): q = np.c_[x, s * (w - .012), top + .085]; g.add(tube(q, .016, 6, True), 'wax_new', rnd=.5, a=(0, .6, 0)); [g.add(tube([p - [0, 0, .09], p], .010 if i % 7 else .022, 5), 'wax_new' if i % 7 else 'propolis') for i, p in enumerate(q)]
    [drip(g, (x[i], rng.uniform(-.1, .1), low[i] + .01), rng.uniform(.05, .12), .014, 'wax') for i in (5, 7, 8, 10)]; return soften(g, .008, 1.5, seed)
def gate(seed):
    """Two small towers and an arch between them, red with propolis."""
    rng = np.random.default_rng(290 + seed); g = Geo(seed)
    for s in (-1, 1): shaft(g, (0, s * .25, 0), .12, 0, .50, rng, 1, 1, .94, .3, 'wax', .2); g.add(lathe([(.135, .5), (.12, .53), (.06, .72), (.001, .86)], 6), 'propolis', t=(0, s * .25, 0), rnd='f')
    p = arch_pts(.30, .44, 9); [g.add(tube(np.c_[np.full(len(p), x), p], .030, 6), 'propolis' if x else 'wax', rnd=.5) for x in (-.05, 0, .05)]; g.add(hexlathe([(.085, -.02, 0), (.085, .02, 0), (.06, .035, .5), (.01, .04, 1)], 12), 'propolis', np.c_[[0, 1, 0], [0, 0, 1], [1, 0, 0]], (.06, 0, .47)); return soften(g, .006, 1.6, seed)

# ---------------------------------------------------------------- hanging comb, in the x-z plane, top at z = 0, one wide, facing -y
def hanging(seed, L, a=.0150, tall=1.15, both=True):
    """A natural comb: a tongue that grows downwards. Sealed honey in an arch along the top, then pollen, then brood; new pale wax at the lip."""
    rng = np.random.default_rng(310 + seed); g = Geo(seed); p = hexgrid(a, tall * 1.1, PI / 6); p = p[(np.abs(p[:, 0]) < .5) & (p[:, 1] < -a) & (p[:, 1] > -tall)]; w = Wob(seed, 6); x, z = p.T; u = x * 2; edge = tall * (.26 + .74 * np.clip(1 - np.abs(u) ** 2.4, 0, 1) ** .62) * (1 + .055 * w(np.c_[x, 0 * x, 0 * x], 2.4)); lob = -z / edge; sid = (.97 - .04 * w(np.c_[0 * z, z, 0 * z], 2.0)) - np.abs(u) * (1 - .10 * ss(-.18, 0, z)) - .06 * np.clip(-z / tall, 0, 1) ** 2; keep = (lob < 1) & (sid > 0); p, x, z, lob, sid = p[keep], x[keep], z[keep], lob[keep], sid[keep]
    m = np.minimum(1 - lob, sid * .6); n = w(np.c_[p, 0 * x], 2.2) * .05 + rng.normal(0, .025, len(p)); d = np.hypot(x * 1.15, (z / tall + .56) * 1.0 * tall) + n; k = np.where(d < .25, 'cap', np.where(d < .31, 'larva', np.where(d < .37, 'pollen', np.where(m + n * .5 < .10, 'empty', np.where(z > -.40 * tall + n, 'seal', 'honey'))))); k = np.where((rng.random(len(p)) < .05) & (k == 'cap'), 'empty', k)
    age = np.clip(.62 - 1.35 * d + .25 * (z > -.2) + n * 2, -.1, .7) * ss(.02, .22, m); bend = lambda X, Z: .055 * np.sin(X * 4.3 + seed) * (.4 - Z) + .02 * np.sin(Z * 7 + seed * 2)
    for s in ((-1, 1) if both else (-1,)): M = np.c_[[-s * 1.0, 0, 0], [0, 0, 1], [0, s * 1.0, 0]]; comb(g, L, p * [-s, 1], a, k if s < 0 else np.where(k == 'larva', 'empty', k), rng, M, (0, s * a * 1.9, 0), PI / 6, age=age, wob=.10)
    g.warp(lambda V: V + np.c_[0 * V[:, 0], bend(V[:, 0], V[:, 2]), 0 * V[:, 0]]); info = dict(p=p, y=lambda X, Z: bend(X, Z) - a * 2.0, age=age)
    for q in np.flatnonzero(m < .022)[::5]: (drip(g, (x[q], bend(x[q], z[q]), z[q]), rng.uniform(.02, .06), .0055, rng.choice(['wax_new', 'honey']), 6) if rng.random() < .5 and lob[q] > .9 else None)
    return g, info
def frame6(seed, L, fill=None):
    """One light of the hive wall: a six-sided opening in thick old wax, circumradius 1, looking along -z. fill: None open, 'comb' walled up, 'half'."""
    rng = np.random.default_rng(330 + seed); g = Geo(seed); pr = [(1.02, -.45, 0), (1.02, .06, 0), (.96, .17, .05), (.86, .20, .12), (.77, .12, .22), (.74, -.05, .28), (.76, -.45, .25)]; V, F = hexlathe(pr, 36); g.add((V, F), 'wax', rnd=.5, a=np.repeat([[.7, 0, 0], [.5, .2, 0], [.25, .8, 0], [.2, 1, 0], [.25, .7, 0], [.5, .1, 0], [.6, 0, 0]], 36, 0))
    a = .082; p = hexgrid(a, 1.0, PI / 6); r = np.hypot(*p.T)
    if fill: m = in_hex(p, .80) & ((p[:, 1] + .3 * Wob(seed)(np.c_[p, 0 * r], .9) > -.1) if fill == 'half' else True); q = p[m]; v = Wob(seed + 3)(np.c_[q, 0 * q[:, :1]], 1.1); comb(g, L, q, a, np.where(v > .9, 'honey', np.where(v > -.2, 'seal', np.where(v > -.9, 'empty', 'cap'))), rng, o=(0, 0, -.12 + .0 * len(q)), ph=PI / 6, age=.25 + .15 * v)
    for k in range(6): c = np.r_[ngon(6, 1.0)[k], .10]; g.add(ball(1, 12, 8, (.14, .14, .16)), 'propolis' if rng.random() < .4 else 'wax', t=c, rnd=.5, a=(.4, .5, 0))
    return soften(g, .020, .9, seed)
