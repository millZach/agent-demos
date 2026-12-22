"""The thatched village by the lake: which building stands on which plot, how it is turned, the yards between them, and the thatched buildings themselves.
Plots come from layout.py and are never left; yard things stand only in the ring round a plot that layout.py keeps free of trees, and off paths and docks."""
import os, types
from town_house import *
from town_house import _loop
# ---------------------------------------------------------------- who stands where
GROUPS = [(343, 355), (319, 329), (357, 341, 315), (339, 364), (348, 345, 334), (313, 359, 320), (335, 356, 314, 325), (346, 324), (322, 347), (327, 309, 352, 340), (337, 317, 344), (316, 332), (338, 326, 323), (318, 342), (349, 333, 331, 350), (353, 358), (336, 311)]
ROLE = {'steep': (346, 320, 333, 311, 321, 328, 352), 'long': (357, 313, 335, 327, 322, 317, 338, 318, 310, 330, 358, 354), 'ell': (355, 315, 334, 359, 325, 340, 347, 316, 323, 312, 351, 336), 'small': (343, 348, 356, 324, 337, 326, 331)}      # the rest are low hipped huts. Steep: hearth smoke rises from these plots
_P = None
def _free(x, y, r):
    """True where a thing of radius r stands clear of paths, trees, docks, water and the rim."""
    x, y = np.asarray(x, float), np.asarray(y, float); ok = (L.lake(x, y) > 2.4 + r * .5) & (L.edge(x, y) > 9) & (L.outfall(x, y) > 1.5 + r)
    for Q, k in ((_P.path, 0), (_P.tree, 1)):                # paths are pieces (x0, y0, x1, y1, half width), trees (x, y, size)
        if not len(Q): continue
        Q = np.asarray(Q, float); X, Y = x[..., None], y[..., None]
        if k: ok &= (np.hypot(X - Q[:, 0], Y - Q[:, 1]) > .55 * Q[:, 2] + .35 + r).all(-1)
        else: v = Q[:, 2:4] - Q[:, :2]; t = np.clip(((X - Q[:, 0]) * v[:, 0] + (Y - Q[:, 1]) * v[:, 1]) / np.maximum((v ** 2).sum(1), 1e-6), 0, 1); ok &= (np.hypot(X - Q[:, 0] - t * v[:, 0], Y - Q[:, 1] - t * v[:, 1]) > Q[:, 4] + .25 + r).all(-1)
    for a, b, yaw, l in L.DOCKS: t = np.clip((x - a) * math.cos(yaw) + (y - b) * math.sin(yaw), -4, l); ok &= np.hypot(x - a - t * math.cos(yaw), y - b - t * math.sin(yaw)) > 2.2 + r
    return ok
def _box(x, y, rz, a, b, n=3):
    """Points over a rectangle, a deep along rz and b across. x, y, rz may be arrays: one row of points each."""
    u, v = np.meshgrid(np.linspace(-a / 2, a / 2, n), np.linspace(-b / 2, b / 2, n)); u, v = u.ravel(), v.ravel(); x, y, rz = (np.asarray(q, float)[..., None] for q in (x, y, rz)); return x + u * np.cos(rz) - v * np.sin(rz), y + u * np.sin(rz) + v * np.cos(rz)
def _hit(x, y, B, pad):
    """Which points lie inside any of the rectangles B (x, y, yaw, deep, across)."""
    out = np.zeros(np.shape(x), bool)
    for bx, by, rz, a, b in B: dx, dy = x - bx, y - by; c, s = math.cos(rz), math.sin(rz); out |= (np.abs(dx * c + dy * s) < a / 2 + pad) & (np.abs(-dx * s + dy * c) < b / 2 + pad)
    return out
def plan():
    """Everything about the village that does not depend on the shot. house[i] = role, yaw, x, y, across, deep; things = (name, x, y, yaw, plot); fences = (kind, x, y, yaw)."""
    global _P
    if _P is not None: return _P
    H = L.houses(); T = L.trees(); I = [int(i) for i in np.flatnonzero(H['kind'] == 2)]; _P = types.SimpleNamespace(house={}, things=[], fences=[], sheds=[], path=[], tree=[]); rg = np.random.default_rng(29); X, Y, A, W_, D = (H[q] for q in ('x', 'y', 'yaw', 'w', 'd'))
    pf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'terrain_paths.npy'); path = np.load(pf) if os.path.exists(pf) else np.zeros((0, 5)); near = lambda x, y, r: np.hypot(X[I][:, None] - x, Y[I][:, None] - y).min(0) < r
    path = path[near(path[:, 0], path[:, 1], 13)] if len(path) else path; k = near(T['x'], T['y'], 13); tree = np.r_[np.c_[T['x'], T['y'], T['s']][k], [(117.9, -107.1, 1.0)]];       # the last is a villager's spot
    role = {i: r for r, v in ROLE.items() for i in v}; grp = {i: g for g in GROUPS for i in g}
    # ---- turn every building towards its yard as far as its plot allows, and push it off the middle
    for i in I:
        r = role.get(i, 'hip'); w, d = float(W_[i]), float(D[i]); g = grp.get(i, (i,)); cx, cy = float(np.mean(X[list(g)])), float(np.mean(Y[list(g)])); want = math.atan2(cy - Y[i], cx - X[i]) if len(g) > 1 else float(A[i])
        bw, bd = {'steep': (w - .1, min(d, 7.8)), 'long': (max(w, d) - .1, min(w, d, 6.7)), 'ell': (max(w, d) - .2, min(w, d) - .1), 'hip': (min(rg.uniform(6.1, 6.9), w - .3), min(rg.uniform(5.3, 5.9), d - .3)), 'small': (rg.uniform(4.6, 5.2), rg.uniform(3.9, 4.3))}[r]
        best = None
        for th in np.radians(np.arange(-180, 180, 4)):
            ex, ey = abs(bd * math.cos(th)) + abs(bw * math.sin(th)), abs(bd * math.sin(th)) + abs(bw * math.cos(th))
            if ex <= d + .35 and ey <= w + .35: q = abs((A[i] + th - want + math.pi) % (2 * math.pi) - math.pi) + rg.uniform(0, .5); best = (q, th, max(d - ex, 0) / 2, max(w - ey, 0) / 2) if best is None or q < best[0] else best
        _, th, sx, sy = best; t = want - A[i]; away = -1 if r in ('small', 'hip') else 1; ox, oy = (0, 0) if r == 'steep' else (np.clip(-away * math.cos(t) * 9 * rg.uniform(.3, 1), -1, 1) * sx, np.clip(-away * math.sin(t) * 9 * rg.uniform(.3, 1), -1, 1) * sy); c, s = math.cos(A[i]), math.sin(A[i])
        _P.house[i] = types.SimpleNamespace(role=r, yaw=float(A[i] + th), x=float(X[i] + ox * c - oy * s), y=float(Y[i] + ox * s + oy * c), w=float(bw), d=float(bd), yard=want)
    B = [(q.x, q.y, q.yaw, q.d, q.w) for q in _P.house.values()] + [(X[i], Y[i], A[i], D[i], W_[i]) for i in np.flatnonzero(H['kind'] != 2) if near(X[i], Y[i], 30)[0]]; used = []
    def place(i, a, b, along=None, yard=0.0, pad=.35):
        """A free spot for a thing a deep and b across in the ring of plot i; near its house, on the yard side if yard > 0. Returns x, y, yaw or None."""
        q = _P.house[i]; R = W_[i] * .62 + .85; mine = path[np.hypot(path[:, 0] - X[i], path[:, 1] - Y[i]) < R + 4] if len(path) else path; _P.path, _P.tree = mine, tree[np.hypot(tree[:, 0] - X[i], tree[:, 1] - Y[i]) < R + 4]; door = (q.x + math.cos(q.yaw) * (q.d / 2 + 1.0), q.y + math.sin(q.yaw) * (q.d / 2 + 1.0), q.yaw, 2.2, 2.4)
        N = 420; f, u = rg.uniform(0, 6.283, N), np.sqrt(rg.uniform(.12, 1, N)) * R; x, y = X[i] + u * np.cos(f), Y[i] + u * np.sin(f); rz = q.yaw + math.pi / 2 * rg.integers(0, 4, N) + rg.normal(0, .05, N) if along is None else np.full(N, q.yaw + along); px, py = _box(x, y, rz, a, b)
        ok = (np.hypot(px - X[i], py - Y[i]) < R + .15).all(1); loc = [o for o in B if math.hypot(o[0] - X[i], o[1] - Y[i]) < 22]; ok &= ~_hit(px, py, loc, pad).any(1) & ~_hit(px, py, [o for o in used if math.hypot(o[0] - X[i], o[1] - Y[i]) < 16], .25).any(1) & ~_hit(px, py, [door], 0).any(1); hx, hy = _box(q.x, q.y, q.yaw, q.d, q.w, 7); k = np.flatnonzero(ok)
        if not len(k): return None
        dx, dy = hx - x[k, None], hy - y[k, None]; c, s = np.cos(rz[k])[:, None], np.sin(rz[k])[:, None]; k = k[~((np.abs(dx * c + dy * s) < a / 2 + pad) & (np.abs(-dx * s + dy * c) < b / 2 + pad)).any(1)]
        if len(k): k = k[_free(px[k], py[k], .05).all(1)]
        if not len(k): return None
        s = np.hypot(px[k][:, :, None] - hx, py[k][:, :, None] - hy).min((1, 2)) * .35 - yard * np.cos(np.arctan2(y[k] - Y[i], x[k] - X[i]) - q.yard) + rg.uniform(0, .6, len(k)); j = k[s.argmin()]; best = (0, float(x[j]), float(y[j]), float(rz[j]))
        used.append((*best[1:], a, b)); return best[1:]
    order = sorted(I, key=lambda i: ({'small': 0, 'hip': 1}.get(_P.house[i].role, 2), i))
    for g in GROUPS:                                            # one well in every larger yard
        if len(g) > 2: 
            for i in g:
                if (p := place(i, 2.7, 2.1, yard=2)) is not None: _P.things.append(('well', *p, i)); break
    for i in order:                                             # gardens first, they need the room
        r = _P.house[i].role
        if (r == 'small' or rg.random() < (.6 if r == 'hip' else .35)) and (p := place(i, 2.5, 3.3, yard=-.5)) is not None: _P.sheds.append((*p, i))
        for a, b, n in ((4.3, 3.4, 4), (3.2, 3.4, 3), (2.1, 3.4, 2)):
            if r == 'steep' and rg.random() < .4: break
            if (p := place(i, a, b, yard=.4)) is not None: c, s = math.cos(p[2]), math.sin(p[2]); k = rg.integers(0, 5, 2); _P.things += [(f'bed:{k[int(j > n // 2)]}', p[0] + c * (j - (n - 1) / 2) * 1.05, p[1] + s * (j - (n - 1) / 2) * 1.05, p[2] + math.pi * (j % 2), i) for j in range(n)]; break
    for i in order:
        for nm, a, b, pr, yd in (('fishrack:0' if i % 2 else 'net_', 1.4, 3.7, .75, .8), ('daikon_rack', 1.3, 3.3, .45, .8), ('wood_:%d' % (i % 3), .7, 1.7, .8, -.3), ('straw', 1.9, 1.9, .3, -.4), ('fishrack:1', 1.4, 3.7, .35, 0), ('crab', .8, .8, .5, .5)):
            if rg.random() < pr and (p := place(i, a, b, yard=yd)) is not None: _P.things.append((nm, *p, i))
    # ---- broken lines of fence round each group
    _P.path, _P.tree = path, tree
    for g in GROUPS + [(312,), (321,), (328,), (351,), (354,)]:
        P = np.concatenate([np.c_[_box(X[i], Y[i], A[i], D[i] + 1.5, W_[i] + 1.5, 2)] for i in g]); Pc = sorted(map(tuple, P)); hull = []
        for S in (Pc, Pc[::-1]):
            h = []
            for p in S:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
                h.append(p)
            hull += h[:-1]
        kind = ['brush', 'railb', 'brush'][rg.integers(3)]
        for p, q in zip(hull, hull[1:] + hull[:1]):
            l = math.hypot(q[0] - p[0], q[1] - p[1])
            if l < 1.2 or rg.random() < .22: continue
            n = max(1, round(l / 1.6)); yaw = math.atan2(q[1] - p[1], q[0] - p[0]); t = (np.arange(n) + .5) / n; fx, fy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t; ok = np.ones(n, bool)
            for e in (-.75, 0, .75): ux, uy = fx + e * math.cos(yaw), fy + e * math.sin(yaw); ok &= _free(ux, uy, .6) & ~_hit(ux, uy, B, .3) & ~_hit(ux, uy, used, .15) & ~_hit(ux, uy, [(X[j], Y[j], A[j], D[j], W_[j]) for j in I if j not in g], 1.0)
            run = ok & (np.r_[False, ok[:-1]] | np.r_[ok[1:], False]); _P.fences += [(kind, float(a), float(b), yaw + math.pi / 2, l / n / 1.6) for a, b in zip(fx[run], fy[run])]
    _P.path = _P.tree = (); return _P

# ---------------------------------------------------------------- the buildings
AGED = [c3(q) for q in ('7f766a', '928877', '6c655c', '87796a', '776f66')]; NEW = [c3(q) for q in ('b8a684', 'ab9873')]; MOSSY = [c3(q) for q in ('66645a', '6f6b5e')]
def thatch(h, x0, x1, y0, y1, ze, pitch=.80, ov=.85, gab=.40, th=.5, col=None, moss=.3, cap=0):
    """Thick straw roof, ridge along y. gab: how far down the ends the small smoke gable reaches (1 = plain hipped roof). moss 0..1, grows on the shaded side. cap 1 = ridge covered with dark bark instead of a straw roll."""
    m, rg = h.m, h.rg; A, B = (x1 - x0) / 2 + ov, (y1 - y0) / 2 + ov; xc, yc = (x0 + x1) / 2, (y0 + y1) / 2; H_ = A * math.tan(pitch); st = (.14, .3, .6)[h.lvl]; ns, nl, nv = max(4, int(2 * A / st)), max(4, int(2 * B / st)), max(6, int(A / math.cos(pitch) / st)); hg = max(.05, min(A * gab, B - .7)); V, U, E = [], [], []; col = np.array(AGED[0] if col is None else col); o = rg.uniform(0, 99)
    for ins, z, e in ((-1.15, -.62, 1), (-.16, 0, 1), (-.02, th * .8, 1), (0, th, 0)): p = _loop(A + ins, B + ins, .7, ns, nl); V.append(np.c_[p, np.full(len(p), ze + z + (.55 if ins < -1 else 0))]); E.append(np.full(len(p), e)); U.append(ins if ins > -1 else -1.5)
    for v in np.linspace(0, 1, nv + 1)[1:]: p = _loop(A * (1 - v * .985), B - min(A * v, hg), .7 * (1 - v) + .02, ns, nl); V.append(np.c_[p, np.full(len(p), ze + th + H_ * v + .10 * math.sin(v * math.pi))]); E.append(np.zeros(len(p))); U.append(v * A / math.cos(pitch))
    n = len(V[0]); V = np.array(V); per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V[3][:, :2], axis=0), axis=1))]; uw = np.stack([np.repeat(-np.array(U, float)[:, None], n, 1), np.repeat(per[None], len(V), 0), np.zeros((len(V), n))], -1)
    V[..., 2] += .06 * L.fbm(V[..., 0] * 1.1 + o, V[..., 1] * 1.1 + V[..., 2], 3, 3) + .02 * L.noise(V[..., 0] * 5 + o, V[..., 1] * 5 + V[..., 2] * 3); V[1:4, :, 2] += (.035 * L.noise(per * 1.7 + o, per * 0))[None]; yr = B - hg; V[4:, :, 2] -= (.10 * np.clip(1 - (V[4:, :, 1] / max(yr, .5)) ** 2, 0, 1) * np.linspace(0, 1, nv)[:, None]); V[..., 0] += xc; V[..., 1] += yc      # an old ridge sags
    i = (np.arange(len(V) - 1)[:, None] * n + np.arange(n)).ravel(); j = (np.arange(len(V) - 1)[:, None] * n + (np.arange(n) + 1) % n).ravel(); m.add(V.reshape(-1, 3), np.c_[i, j, j + n, i + n], None, THATCH, col, uw.reshape(-1, 3), moss, np.repeat(np.array([e[0] for e in E]), n)); zr = ze + th + H_; h.zr = zr; h.xr = xc
    q = np.linspace(-yr - .25, yr + .25, max(5, int(yr * 4))); sg = lambda y: zr - .02 - .10 * np.clip(1 - (y / max(yr, .5)) ** 2, 0, 1); big = H_ > 3.2
    if cap: P_ = lambda a, z: np.c_[np.full(len(q), xc + a), yc + q, sg(q) + z]; m.sheet(np.stack([P_(-.62, -.50 * math.tan(pitch) + .06), P_(-.30, .10), P_(0, .24), P_(.30, .10), P_(.62, -.50 * math.tan(pitch) + .06)], 1), SHINGLE, c3('5d534a')); [m.tube([(xc + a, yc - yr - .3, zr + z), (xc + a, yc, zr + z - .10), (xc + a, yc + yr + .3, zr + z)], .04, BAMBOO, BAMD, 6) for a, z in ((0, .27), (.34, .10), (-.34, .10))]
    else: m.tube(np.c_[np.full(len(q), xc), yc + q, sg(q) + .02 * np.sin(q * 5)], .34 if big else .26, THATCH, col * .85, 12, ex=.3, rnd=0); [m.tube([(xc + a, yc - yr - .3, zr + z), (xc + a, yc, zr + z - .10), (xc + a, yc + yr + .3, zr + z)], .035, BAMBOO, BAMD, 6) for a, z in ((0, .36 if big else .27), (.24, .24 if big else .16), (-.24, .24 if big else .16))]
    if big or cap: nr = max(2, round(2 * yr / (.9 if big else 1.3))); h.P('rider', np.c_[np.full(nr, xc), yc + np.linspace(-yr + .1, yr - .1, nr), np.full(nr, zr - (.0 if big else .10))], rg.normal(0, .03, nr), sc=.95 if big else .72)
    vg = hg / A
    if vg < .8:
        aw = A * (1 - vg) * .72; zg = ze + th + H_ * vg
        for s in (-1, 1): m.prism([(-aw, zg + .12), (aw, zg + .12), (0, zr - .22)], .03, DARK, c3('1d1712'), R=rot(math.pi / 2), at=(xc, yc + s * (yr + .035) - .015, 0)); [m.beam((xc - aw * (1 - t), yc + s * (yr + .06), zg + .12 + t * (zr - .34 - zg)), (xc + aw * (1 - t), yc + s * (yr + .06), zg + .12 + t * (zr - .34 - zg)), .03, .04, BAMBOO, BAMD, bv=0) for t in (.05, .3, .55, .78)]
    if h.lvl < 2: p = V[2]; k = max(1, int(.42 / st)); I = np.arange(0, n, k); nx = np.roll(p, -1, 0)[I] - np.roll(p, 1, 0)[I]; h.P([f'fringe:{v}' for v in rg.integers(0, 4, len(I))], p[I] - (0, 0, th * .72), np.arctan2(-nx[:, 0], nx[:, 1]), sc=np.array((1, .95, 1.1)))
def _frame(h, yaw, at): h.fr = (yaw, np.asarray(at, float)); h.m.frame(*h.fr); h.P.frame(*h.fr)
def walls(h, x0, x1, w2, ze, front=True):
    """Earthen walls between posts, a veranda and paper doors on the front (+x)."""
    rg, m, P = h.rg, h.m, h.P; m.box(x0, x1, -w2, w2, .1, ze + .5, PLASTER, h.wall, bv=0); n = max(3, round(2 * w2 / .98)); Y = np.linspace(-w2, w2, n + 1)
    if h.lvl == 2 and h.S.W.near(h.fr[1])[0] > 260: return Y, 0
    [m.box(x - .06, x + .06, y - .06, y + .06, .1, ze + .45, WOOD, h.wc) for x in (x0, x1) for y in Y[::2]]; [m.box(x - .05, x + .05, -w2, w2, z, z + .13, WOOD, h.wc) for x in (x0, x1) for z in (.16, 1.95)]; X = np.linspace(x0, x1, 4 if x1 - x0 > 3.4 else 3); [m.box(x - .05, x + .05, s * w2 - .05, s * w2 + .05, .1, ze + .45, WOOD, h.wc) for x in X for s in (-1, 1)]; [m.box(x0, x1, s * w2 - .045, s * w2 + .045, z, z + .12, WOOD, h.wc) for s in (-1, 1) for z in (.16, 1.1, 1.95)]; [h.pan(rg.choice(['board:b', 'clap']), s * w2 + s * .02, a, b, .28, 1.1, h.lt, s * math.pi / 2) for s in (-1, 1) for a, b in zip(X[:-1], X[1:])]
    [h.pan('clap' if rg.random() < .6 else 'board:b', x0 - .03, -b, -a, .28, 1.95 if rg.random() < .4 else 1.1, h.lt, math.pi) if 0 else m.box(x0 - .05, x0 - .02, a + .05, b - .05, .28, 1.1, WOOD, h.wc * rg.uniform(.8, 1.15)) for a, b in zip(Y[:-1], Y[1:])]
    if not front: return Y, 0
    m.box(x1, x1 + .72, Y[1], Y[-1], .36, .42, WOOD, c3('8a7761')); [m.box(x1 + .62, x1 + .70, y - .04, y + .04, .1, .37, WOOD, h.wc) for y in Y[1::2]]; d = int(rg.integers(0, 2)); g = h.lit(.55)
    for i, (a, b) in enumerate(zip(Y[:-1], Y[1:])):
        if i == d: m.box(x1 + .01, x1 + .02, a, b, .2, 1.95, DARK, c3('17110d'), bv=0); h.pan(f'door:{g}', x1 + .05, a + .25, b + .2, .2, 1.95); rg.random() < .6 and h.noren(x1 + .08, a + .05, b - .05, 1.95, .7)
        elif rg.random() < .62: h.pan(f'shoji:{g}', x1 + (.06 if i % 2 else .03), a, b, .42, 1.95)
        else: h.pan('board:a', x1 + .04, a, b, .42, 1.95)
    return Y, d
def hut(h, role):
    """One building of the village; h.fr, h.w (across) and h.d (deep) are already those of the building."""
    rg, m, P = h.rg, h.m, h.P; w2, x0, x1 = h.w / 2 - .7, h.x0 + .7, h.x1 - .7; ze = {'steep': 2.35, 'long': 2.15, 'ell': 2.15, 'hip': 2.0, 'small': 1.9}[role] + rg.uniform(-.08, .1); h.wall = np.array([P_MUD, P_OCHRE, P_CREAM, P_MUD][rg.integers(4)]) * rg.uniform(.85, 1.05); q = rg.random(); q = q if role != 'steep' else q * .75; col, moss = (AGED[rg.integers(5)], rg.uniform(.1, .5)) if q < .62 else (NEW[rg.integers(2)], 0.0) if q > .84 else (MOSSY[rg.integers(2)], rg.uniform(.8, 1)); col = np.array(col) * rg.uniform(.88, 1.12); k = dict(col=col, moss=moss, cap=int(rg.random() < .4))
    if role == 'long': x1 -= .9                                  # room for the board roof over the veranda
    if role == 'ell': xm = x0 + min(3.5, (x1 - x0) * .56)
    h.footing(x0 - .7, x1 + .75, -w2 - .5, w2 + .5, .16); m.box(x0 - .7, x1 + .75, -w2 - .5, w2 + .5, h.dep, .16, STONE, c3('857b6c')); fr = h.fr
    if role == 'ell':
        s = 1; ww = min(2.9, w2 * .8); at = lambda x, y: fr[1] + rot(fr[0]) @ np.array([x, y, 0]); mid = (x0 + xm) / 2; Y, d = walls(h, x0, xm, w2, ze); thatch(h, x0, xm, -w2, w2, ze, rg.uniform(.64, .72), gab=.35, **k); L_ = (x1 - mid) / 2
        _frame(h, fr[0] - math.pi / 2, at((x1 + mid) / 2, w2 - ww / 2)); f = MB; walls(h, -ww / 2, ww / 2, L_, ze - .12, front=False); thatch(h, -ww / 2, ww / 2, -L_, L_, ze - .06, rg.uniform(.60, .66), gab=.35, **k)
        _frame(h, *fr); h.lvl < 2 and h.pan('shoji:0', x1 + .03, w2 - ww * .72, w2 - ww * .28, .9, 1.85); xf = xm
    else:
        Y, d = walls(h, x0, x1, w2, ze); p, g = {'steep': (rg.uniform(.80, .87), .40), 'long': (rg.uniform(.60, .68), .30), 'hip': (rg.uniform(.50, .58), 1.0), 'small': (rg.uniform(.62, .74), rg.choice([.35, 1.0]))}[role]; thatch(h, x0, x1, -w2, w2, ze, p, gab=g, **k); xf = x1
        if role == 'long': r = 1.95; h.slope((x1 + r, 0, ze - .72), 0, 2 * w2 - .7, r, .26, kind='shing', raft=False, under=True, t=1 + rg.integers(0, 3) + rg.uniform(.3, .6)); [m.beam((x1 + r - .2, y, h.dep * 0 + .1), (x1 + r - .2, y, ze - .72), .09, .09, WOOD, h.wc) for y in np.linspace(-w2 + .45, w2 - .45, 4)]; m.box(x1 + .72, x1 + r - .1, -w2 + .3, w2 - .3, h.dep, .10, STONE, c3('857b6c'))
    if h.lvl == 2: return
    s = -1; P(f'wood_:{rg.integers(3)}', ((x0 + xf) / 2, s * (w2 + .28), .16), s * math.pi / 2, sc=(1, min(1.35, (xf - x0) / 1.9), 1)); rg.random() < .6 and P('broom', (xf + .1, w2 - .3, .42), 0) if role != 'ell' else None; P(f'pots:{rg.integers(4)}', (xf + .95, Y[d] + 2.0, .10 if role == 'long' else .0), rg.normal(0, .1), sc=.9); h.lamp('lampw', (xf + .55, Y[d] + .5, ze - .06))
def shed(h, x, y, rz):
    """Open lean-to: board roof held down with stones, for wood, straw and a cart."""
    rg, m = h.rg, h.m; z = float(gnd(x, y)); _frame(h, rz, (x, y, z)); d, w = 2.1, 2.9; p = .24; t = 1 + rg.integers(0, 3) + rg.uniform(.3, .65)
    h.slope((-d / 2 - .3, 0, 1.62), math.pi, w + .5, d + .7, p, kind='shing', raft=False, t=t); [m.box(a - .05, a + .05, b - .05, b + .05, -.6, 1.62 + (a + d / 2 + .3) * math.tan(p) - .03, WOOD, h.wc) for a in (-d / 2, d / 2) for b in (-w / 2, 0, w / 2)]; [m.box(-d / 2 - .02, -d / 2 + .02, a, a + .235, -.3, 1.66, WOOD, h.wc * rg.uniform(.75, 1.2)) for a in np.arange(-w / 2, w / 2 - .1, .242)]; [m.box(-d / 2, d / 2 - .5, s * w / 2 - .02, s * w / 2 + .02, a, a + .22, WOOD, h.wc * rg.uniform(.75, 1.2)) for s in (-1, 1) for a in (.05, .30, .55, .80, 1.05)]
    if h.lvl < 2 or h.S.W.near([(x, y, z)])[0] < 260: k = rg.integers(3); h.P(('wood_:1', 'bales', 'wood_:2')[k], (-.45, -.55 if k != 1 else 0, 0), 0); k != 1 and h.P('tub', (-.2, .85, 0), 0)
def village(h, farm=False):
    if int(h.wt) == 3: h.wt -= 1; h.wc = np.array(WOODS[2]) * (.5 + h.wt % 1)      # iron red paint belongs in town
    if int(h.lt) == 3: h.lt -= 1
    q = None if farm else plan().house[h.i]
    if farm: hut(h, 'steep' if h.i % 2 else 'long'); x1, w2 = h.x1 - .7, h.w / 2 - .7
    else: z = h.fr[1][2]; h.w, h.d, h.x0, h.x1 = q.w, q.d, -q.d / 2, q.d / 2; _frame(h, q.yaw, (q.x, q.y, z)); hut(h, q.role); return
    def gput(name, x, y, rz=0.0, **k):
        q = rot(h.fr[0]) @ np.array([x, y, 0]) + h.fr[1]
        if float(L.lake(q[0], q[1])) > 2.2 and float(L.edge(q[0], q[1])) > 8: h.P(name, (x, y, float(gnd(q[0], q[1])) - h.fr[1][2]), rz, **k)
    gput('straw', x1 + 3.6, -w2 - 1.5); gput('straw', x1 + 5.0, -w2 + .4, 1.0, sc=.85); gput('straw', x1 + 4.4, w2 + 2.4, 2.0, sc=1.1); gput('tools', x1 + .55, w2 - .6); gput('cart:1', x1 + 3.4, 1.6, .4); gput('well', x1 + 2.6, w2 + 3.2); gput('rackp', h.x0 - .9, 0)
def yards(S):
    """Gardens, racks, wells, sheds and fences between the houses."""
    pl = plan(); S.P.frame(0, (0, 0, 0)); H = L.houses()
    if not len(pl.things): return
    T = np.array([t[1:4] for t in pl.things]); z = gnd(T[:, 0], T[:, 1]); d = S.W.near(np.c_[T[:, :2], z]); k = d < 480
    for j in np.flatnonzero(k): n = pl.things[j][0]; S.P(n, (T[j, 0], T[j, 1], z[j] - (.02 if n[:3] == 'bed' else 0)), T[j, 2])
    for g in GROUPS:                                            # trodden earth: from every door to the middle of the yard
        q = [pl.house[i] for i in g if i in pl.house]
        if len(q) < 2: continue
        F_ = np.array([(o.x + math.cos(o.yaw) * (o.d / 2 + .4), o.y + math.sin(o.yaw) * (o.d / 2 + .4)) for o in q]); c = F_.mean(0); lo, hi = F_.min(0) - 5, F_.max(0) + 5; X, Y = np.meshgrid(np.arange(lo[0], hi[0], .75), np.arange(lo[1], hi[1], .75), indexing='ij'); e = np.hypot(X - c[0], Y - c[1]) / (3.6 + .7 * len(q))
        for f in F_: v = c - f; t = np.clip(((X - f[0]) * v[0] + (Y - f[1]) * v[1]) / max(v @ v, 1e-6), 0, 1); e = np.minimum(e, np.hypot(X - f[0] - t * v[0], Y - f[1] - t * v[1]) / (2.6 - .8 * t * (1 - t)))
        e = np.where((L.lake(X, Y) < 3) | (L.edge(X, Y) < 9) | (L.outfall(X, Y) < 2), 9, e); z = gnd(X, Y); far = float(S.W.near([(*c, float(gnd(*c)))])[0]); V = np.stack([X, Y, z + min(.03 + .0006 * far, .22)], -1); n = X.shape; j = np.arange(n[0] * n[1]).reshape(n); Q = np.stack([j[:-1, :-1], j[1:, :-1], j[1:, 1:], j[:-1, 1:]], -1).reshape(-1, 4); Q = Q[(e.ravel()[Q] < 1.25).any(1)]
        if not len(Q): continue
        use, Q = np.unique(Q, return_inverse=True); S.far.frame(0, (0, 0, 0)); S.far.add(V.reshape(-1, 3)[use], Q.reshape(-1, 4), None, YARD, c3('8b7862'), V.reshape(-1, 3)[use], .5, np.clip(e.ravel()[use], 0, 1.6))
    F = np.array([f[1:] for f in pl.fences]); z = gnd(F[:, 0], F[:, 1]); a, b = np.cos(F[:, 2] + math.pi / 2) * .75, np.sin(F[:, 2] + math.pi / 2) * .75; tilt = np.arctan2(gnd(F[:, 0] + a, F[:, 1] + b) - gnd(F[:, 0] - a, F[:, 1] - b), 1.5); names = [f"brush:{i % 3}" if f[0] == 'brush' else 'railb' for i, f in enumerate(pl.fences)]
    S.P(names, np.c_[F[:, :2], z], F[:, 2], 0, tilt, sc=np.c_[np.ones(len(F)), F[:, 3], np.ones(len(F))])
    for x, y, rz, i in pl.sheds:
        dd = float(S.W.near([(x, y, 12)])[0]); sn = bool(S.W.seen([(x, y, 12)], 4)[0]); lvl = 0 if sn and dd < 48 else 1 if sn and dd < 135 else 2; h = House(S, i, x, y, 0.0, rz, 3.4, 2.6, 2, int(H['seed'][i]) + 1, lvl); h.low = 0; shed(h, x, y, rz)
