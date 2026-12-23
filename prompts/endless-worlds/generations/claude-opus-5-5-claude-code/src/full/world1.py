"""World 1: the Spiral Canyon City. Land in w1_land, buildings in w1_kit / w1_props / w1_cliff, clock tower in w1_tower, clock in w1_clock, materials in w1_mats.
Debug switches (environment): W1_SHEET=1 lays the parts out on a table, W1_CAM=x,y,z,tx,ty,tz,fov moves the camera, W1_SKIP=tower,clock,town leaves things out, W1_SET="sun_w=9,..." overrides the look."""
from w1_clock import *
from w1_life import *
from w1_open import opening, HALF
import w1_mats, time as _time
ENV = os.environ.get; SKIP = set(ENV('W1_SKIP', '').split(','))
HOUSES = [(10, 11, 2, 'flat'), (8, 8, 3, 'dome'), (9, 8, 3, 'flat'), (11, 10, 2, 'dome'), (8, 8, 2, 'hip'), (9, 8, 3, 'hip'), (10, 8, 3, 'gable'), (8, 11, 3, 'gable'), (11, 9, 2, 'hip'), (12, 9, 3, 'hip'), (9, 9, 4, 'hip'), (10, 10, 3, 'flat'), (8, 9, 2, 'flat'), (11, 8, 4, 'gable'), (12, 10, 4, 'hip'), (9, 12, 2, 'flat'), (7, 9, 3, 'gable'), (7, 7, 4, 'hip'), (10, 9, 2, 'dome'), (12, 8, 3, 'flat'), (9, 7, 2, 'gable'), (11, 11, 5, 'hip'), (8, 8, 5, 'hip'), (13, 9, 2, 'gable')]

class Bag:
    """Collects placements per kind of part, then hands each kind to W.instances in one go."""
    def __init__(s): s.d = {}
    def put(s, kind, pos, scale, rot, pick=0, tint=1.0):
        pos = np.atleast_2d(pos); n = len(pos)
        if n: s.d.setdefault(kind, []).append((pos, np.broadcast_to(np.asarray(scale, float).reshape(-1, 1) if np.ndim(scale) < 2 else scale, (n, 3)), np.broadcast_to(rot, (n,)), np.broadcast_to(pick, (n,)), np.broadcast_to(tint, (n,))))
    def get(s, kind): return [np.concatenate([np.asarray(q[i], float) for q in s.d[kind]]) for i in range(5)]
def norm_u(n, u): k = np.floor(np.asarray(u) / LU); return n - k, u - k * LU
def place(n, u, a, h=0.0): n, u = norm_u(n, np.asarray(u, float)); return spot(n, u, np.asarray(a, float), h)

def bsp(rng, r, out):
    u0, u1, a0, a1 = r; w, h = u1 - u0, a1 - a0
    if max(w, h) < 13.5 and (w * h < 125 or rng.random() < .3): out.append(r); return
    c = rng.uniform(.36, .64); gap = (2.6 if w * h > 700 else 1.7 if w * h > 320 and rng.random() < .6 else 0.0) / 2
    if w > h * rng.uniform(.85, 1.15): m = u0 + w * c; bsp(rng, (u0, m - gap, a0, a1), out); bsp(rng, (m + gap, u1, a0, a1), out)
    else: m = a0 + h * c; bsp(rng, (u0, u1, a0, m - gap), out); bsp(rng, (u0, u1, m + gap, a1), out)

def town(n, B, K):
    """Streets, houses, squares and gardens of one turn. n counts turns outwards."""
    rng = np.random.default_rng(1000 + n); rng_q = np.random.default_rng(5000 + n); lots, squares, gardens, big = [], [], [], []; R0 = lambda a, b, k=None: rng.uniform(a, b, k); A0, A1 = 7.0, F_Q * AU - 10; mid = (A0 + A1) / 2; Pu = np.r_[P_, P_[0] + 1] * LU; street = []; clk = 0
    def put(kind, pos, scale, rot, pick=0, tint=1.0):      # in the inner turns people are a third larger, darker against the paving and easier to read
        if kind in ('person', 'crowd') and n <= 4: kind += '2'; scale = np.asarray(scale) * 1.3
        B.put(kind, pos, scale, rot, pick, tint)
    for k in range(7):
        u0, u1 = Pu[k] + 13, Pu[k + 1] - 2.5; m = max(1, int(round((u1 - u0) / 58))); e = np.linspace(u0, u1 + 5, m + 1)
        for i in range(m):
            street.append((e[i] - 2.5 if i else Pu[k] + 6, A0 - 4, A1 + 4))
            for a0, a1 in ((A0, mid - 3), (mid + 3, A1)):
                r = (e[i], e[i + 1] - 5, a0, a1); p = rng.random(); inner = a0 < mid
                if (n == 0 and inner) or (n == 1 and inner and .56 < e[i] / LU % 1 < .93): clk += 1; (gardens if clk % 3 == 1 else big if clk % 6 == 5 else squares).append(r)
                elif p < .10: squares.append(r)
                elif p < .17: gardens.append(r)
                elif p < .29: big.append(r)
                else: bsp(rng, r, lots)
    L = np.array(lots); du, da = L[:, 1] - L[:, 0], L[:, 3] - L[:, 2]; uc, ac = (L[:, 0] + L[:, 1]) / 2, (L[:, 2] + L[:, 3]) / 2; pos, m, th = place(n, uc, ac); q = rng.random(len(L)); small = np.minimum(du, da) < 5.2; yard = small | (q < .07); tw = ~yard & (q < .088); cm = ~yard & ~tw & (q < .112); hs = ~yard & ~tw & ~cm
    # houses: pick the plan that fits the plot best, turned by quarter turns
    quarter = ss(*((.50, .62) if n < 5 else (.44, .56)), vnoise(uc / 95, ac / 60, 21 + n)) * (rng.random(len(L)) < (.22 if n >= 6 else .9)); flat_ = np.array([HOUSES[j % len(HOUSES)][3] in ('flat', 'dome') for j in range(len(K['house_g']))])      # white flat-roofed quarters among the tiled ones
    D = np.array([g.size for g in K['house_g']]); ns = np.array([g.ns for g in K['house_g']]); want = 1.4 + 4.0 * vnoise(uc / 45, ac / 32, 5 + n); c0 = np.abs(np.log(da[:, None] / D[None, :, 0])) + np.abs(np.log(du[:, None] / D[None, :, 1])); c1 = np.abs(np.log(du[:, None] / D[None, :, 0])) + np.abs(np.log(da[:, None] / D[None, :, 1])); C = np.stack([c0, c1], -1) + .13 * np.abs(ns[None] - want[:, None])[..., None] + np.where(flat_[None], .9 * (1 - quarter[:, None]), .9 * quarter[:, None])[..., None] + .30 * rng.random((len(L), len(D), 2)); b = C.reshape(len(L), -1).argmin(1); pk, turn = b // 2, b % 2
    sx = np.where(turn == 0, da, du) / D[pk, 0]; sy = np.where(turn == 0, du, da) / D[pk, 1]; sz = np.clip(np.sqrt(sx * sy), .8, 1.15) * R0(.85, 1.28, len(L)); rot = th + turn * math.pi / 2 + math.pi * rng.integers(0, 2, len(L)) + rng.normal(0, .012, len(L)); sc = np.c_[sx * .995, sy * .995, sz] * m[:, None]
    pb = pk
    if n >= 6: pk = K['rich0'] + pk % len(HOUSES)      # the same plans with roofs that stand a close look
    tint = np.ones(len(L)) if n < 5 else np.select([vnoise(uc / 80, ac / 55, 61 + n) > .74, vnoise(uc / 60, ac / 48, 81 + n) > (.82 if n >= 6 else .76), vnoise(uc / 90, ac / 60, 101 + n) > .56], [3, 4, 2], 1) * 1.0; tint = np.where(rng_q.random(len(L)) < .12, 1.0, tint); put('house', pos[hs], sc[hs], rot[hs], pk[hs], tint[hs]); hip = np.array([HOUSES[j % len(HOUSES)][3] in ('hip', 'gable') for j in pk]); al = hs & hip & (rng.random(len(L)) < (.42 if n >= 5 else .24)); zt = np.array([g.height for g in K['house_all']])[pk] * sc[:, 2]; put('altana', pos[al] + np.c_[0 * m, 0 * m, zt + 2.9 * m][al], m[al], rot[al] + math.pi / 2 * (D[pb, 1] > D[pb, 0])[al], rng.integers(0, K['altana'], al.sum())); sm = hs & (rng.random(len(L)) < .05); top = np.array([g.smoke for g in K['house_all']])[pk] * sc; put('smoke', (pos + np.c_[top[:, 0] * np.cos(rot) - top[:, 1] * np.sin(rot), top[:, 0] * np.sin(rot) + top[:, 1] * np.cos(rot), top[:, 2]])[sm], np.c_[m * 5, m * 5, m * R0(12, 20, len(L))][sm], 0.0)
    ts = m[tw] * np.clip(np.minimum(du, da)[tw] / 7.6, .7, 1.15); tk = rng.integers(0, K['slim'], tw.sum()); put('slim', pos[tw], ts, th[tw], tk); put('flag', pos[tw] + np.c_[0 * ts, 0 * ts, (K['slim_h'][tk] - .8) * ts], ts * 1.5, .35, rng.integers(0, K['flag'], tw.sum())); put('campanile', pos[cm], m[cm] * np.clip(np.minimum(du, da)[cm] / 7.0, .8, 1.5), th[cm], rng.integers(0, K['campanile'], cm.sum())); y = yard & (rng.random(len(L)) < .85); put('tree', pos[y], m[y] * R0(.6, 1.0, y.sum()), R0(0, 6, y.sum()), rng.integers(0, K['tree'], y.sum())); put('stuff', pos[yard], m[yard], R0(0, 6, yard.sum()), rng.integers(0, K['stuff'], yard.sum()))
    def scat(kind, r, k, scale=(1, 1), pad=0.0, rot=None, h=0.0):
        u, a = R0(r[0] + pad, r[1] - pad, k), R0(r[2] + pad, r[3] - pad, k); p, mm, t = place(n, u, a, h); put(kind, p, mm * R0(*scale, k), R0(0, TAU, k) if rot is None else t + rot, rng.integers(0, K[kind], k))
    for i, r in enumerate(squares):
        market = i % 2 == 0
        w, h = r[1] - r[0], r[3] - r[2]; c = ((r[0] + r[1]) / 2, (r[2] + r[3]) / 2); p, mm, t = place(n, *c); put('plaza', p, np.c_[mm * (h - 3) / 40, mm * (w - 3) / 40, mm], t); put('monument' if rng.random() < .4 else 'fountain', p + [0, 0, .3 * mm], mm * 1.35, t); lane = c[1] + np.array([-12.5, 12.5]); lane = lane[(lane > r[2] + 6) & (lane < r[3] - 6)]; U, A = np.meshgrid(np.arange(r[0] + 7, r[1] - 5, 4.35), np.concatenate([[q - 1.75, q + 1.75] for q in lane])); row = np.indices(U.shape)[0].ravel(); U, A = U.ravel(), A.ravel(); k = market & (np.hypot(U - c[0], A - c[1]) > 11) & (rng.random(len(U)) < .93); U, A, row = U[k], A[k], row[k]; p, mm, t = place(n, U, A); put('stall', p, mm * 1.12, t - math.pi / 2 + math.pi * (row % 2 == 0) + math.pi, rng.integers(0, K['stall'], len(U))); v = np.arange(r[2] + 8, r[3] - 6, 11.0); p, mm, t = place(n, np.full(len(v), c[0] - w * .24), v); put('festoon', p, mm, t + math.pi / 2, rng.integers(0, K['festoon'], len(v))); p, mm, t = place(n, np.full(len(v), c[0] + w * .24), v); put('festoon', p, mm, t + math.pi / 2, rng.integers(0, K['festoon'], len(v)))
        if market: [(scat('crowd', (r[0] + 4, r[1] - 4, q + 4.2, q + 8.5), 9, (1.0, 1.2)), scat('person', (r[0] + 4, r[1] - 4, q - 9, q - 4), 46, (1.05, 1.25))) for q in lane]; scat('cart', r, 2)
        else:
            scat('person', r, int(w * h / 15), (1.05, 1.25)); scat('crowd', r, 16, (1.0, 1.2)); q = np.arange(12) * TAU / 12; p, mm, t = place(n, c[0] + np.cos(q) * (w / 2 - 5), c[1] + np.sin(q) * (h / 2 - 5)); put('tree', p, mm * .9, q, rng.integers(0, 4, 12)); p, mm, t = place(n, c[0] + np.cos(q + .26) * (w / 2 - 5), c[1] + np.sin(q + .26) * (h / 2 - 5)); put('lamp', p, mm * 1.2, q)
        e = np.arange(r[0] + 2, r[1] - 1, 7.5)
        for a in (r[2] + 1.5, r[3] - 1.5): p, mm, t = place(n, e, np.full(len(e), a)); put('tree', p, mm * R0(.7, .95, len(e)), R0(0, 6, len(e)), rng.integers(K['round0'], K['tree'], len(e)))
    for i, r in enumerate(gardens):
        p, mm, t = place(n, (r[0] + r[1]) / 2, (r[2] + r[3]) / 2); put('parterre', p, np.c_[mm * (r[3] - r[2] - 2) / 40, mm * (r[1] - r[0] - 2) / 36, mm], t, i % K['parterre']); scat('person', r, 60); scat('tree', r, 16, (.6, 1.0), 2)
    for i, r in enumerate(big):
        w, h = r[1] - r[0], r[3] - r[2]; c = ((r[0] + r[1]) / 2, (r[2] + r[3]) / 2); p, mm, t = place(n, *c)
        if i % 2 == 0: s = min(w / 46, h / 25, 1.2); put('basilica', p, mm * s, t + math.pi * rng.integers(0, 2), rng.integers(0, K['basilica']))
        else: s = min(w / 29, h / 27, 1.35); put('palace', p, mm * s, t + math.pi / 2 * rng.integers(0, 4), rng.integers(0, K['palace']))
        e = r[0] + 1, r[1] - 1; v = np.arange(r[2] + 2, r[3] - 1, 4.6)
        for q in e: p, mm, t = place(n, np.full(len(v), q), v); put('tree', p, mm * R0(.75, .95, len(v)), R0(0, 6, len(v)), rng.integers(0, 4, len(v)))
        if w > 44:
            for q in (r[0] + 7, r[1] - 7): p, mm, t = place(n, q, c[1]); put('parterre', p, np.c_[mm * (h - 4) / 40, mm * 10 / 36, mm * .8], t, i % K['parterre'])
        scat('crowd', (r[0], r[0] + 12, r[2], r[3]), 10); scat('person', (r[0], r[0] + 12, r[2], r[3]), 60); scat('person', (r[1] - 12, r[1], r[2], r[3]), 50); scat('stall', (r[0] + 1, r[0] + 10, r[2], r[3]), 4)
    # streets, quay, promenade
    u = np.arange(0, LU, 1.0); ok = lambda v, lo=1.5, hi=13.0: np.min((v[:, None] / LU - P_[None]) % 1 * LU, 1) > hi; ok2 = lambda v, d: ok(v, hi=d) & (np.min((P_[None] - v[:, None] / LU) % 1 * LU, 1) > 4)
    def line(kind, a, every, jit, pr, scale=(1, 1), rot=None, gap=12.0, spread=0.0, lo=0):
        v = np.arange(every / 2, LU, every); v = v + R0(-jit, jit, len(v)); v = v[(rng.random(len(v)) < pr)]; v = v[ok2(v % LU, gap)]; p, mm, t = place(n, v, a + R0(-spread, spread, len(v))); put(kind, p, mm * R0(*scale, len(v)), R0(0, TAU, len(v)) if rot is None else t + rot, rng.integers(lo, K[kind], len(v)))
    line('tree', F_Q * AU - 4.2, 9, 1.2, .72, (.62, .95), gap=2, lo=K['round0']); line('tree', 3.4, 7.5, 1.0, .42, (.6, .9), gap=2); line('lamp', F_Q * AU - 1.4, 16, 0, 1, rot=0.0, gap=2); line('lamp', mid + 2.4, 18, 0, .9, rot=0.0); line('bush', 2.0, 5, 2, .5, (.5, 1.1), gap=1)
    for a, sp in ((mid, 2.3), (F_Q * AU - 5, 3.6), (3.6, 1.6), (F_P * AU + 1.7, 1.0)): line('person', a, 1.5, .7, .8, (1.05, 1.25), spread=sp, gap=1); line('crowd', a, 15, 6, .7 if sp > 2 else 0, spread=1, gap=8)
    line('flag', F_Q * AU - 1.9, 21, 2, .8, (1.0, 1.4)); line('cart', mid, 42, 14, .8, rot=0.0); line('cart', F_Q * AU - 5, 50, 16, .8, rot=math.pi, spread=1.5); line('stuff', F_Q * AU - 2.6, 13, 5, .6, spread=.6, gap=2); line('stall', F_Q * AU - 7.6, 13, 3, .42, rot=-math.pi / 2, gap=9); line('stuff', F_P * AU + 2.0, 30, 9, .6, (.6, .8))
    for s0, a0, a1 in street: k = 22; a = R0(a0, a1, k); p, mm, t = place(n, np.full(k, s0) + R0(-1.6, 1.6, k), a); put('person', p, mm, R0(0, 6, k), rng.integers(0, K['person'], k))
    # on and over the water
    v = np.arange(7) * 0; W_ = (F_Q + F_P) / 2 * AU
    for k in range(7):
        L_ = Pu[k + 1] - Pu[k]
        for q in ((.30, .72) if L_ > 150 else (.5,)): p, mm, t = place(n, Pu[k] + L_ * q, W_); put('bridge', p, mm, t, rng.integers(0, K['bridge']))
        g = rng.integers(3, 6); v = Pu[k] + 24 + (L_ - 40) * (np.arange(g) + R0(.1, .9, g)) / g; p, mm, t = place(n, v, W_ + R0(-3.5, 3.5, g), -1.65); put('boat', p, mm, t + math.pi * rng.integers(0, 2, g) + R0(-.1, .1, g), rng.integers(0, K['boat'], g)); g = 5; v = Pu[k] + 20 + (L_ - 30) * rng.random(g); p, mm, t = place(n, v, np.full(g, F_Q * AU + 2.0), -1.65); put('moored', p, mm * .9, t + R0(-.08, .08, g), rng.integers(0, K['moored'], g))
        p, mm, t = place(n, Pu[k] + 1.2, F_Q * AU - 6.0); put('mill', p, mm, t + math.pi / 2, k % K['mill']); p, mm, t = place(n, Pu[k] + 4.4, F_Q * AU + 1.3, .3); put('wheel', p, mm, t - math.pi / 2); p, mm, t = place(n, Pu[k] + .2, W_, 0.0); H = drop(k); p, mm, t = place(n, Pu[k] - .4, W_, -1.6); put('fall', p, mm, t, k); p, mm, t = place(n, Pu[k] + R0(3, 7, 3), W_ + np.array([-5, 0, 5]), -2.0); put('mist', p, np.c_[mm * 9, mm * 9, mm * 12], 0.0)
        for a in (A0 + 4, mid, A1 + 4): p, mm, t = place(n, Pu[k] + .6, a); put('stair', p, mm, t, k)
        v = np.arange(3.6, A1 + 9, 6.0); v = v[np.min(np.abs(v[:, None] - np.array([A0 + 4, mid, A1 + 4])), 1) > 4.4]; j = len(v); p, mm, t = place(n, np.full(j, Pu[k] - .75), v); put('stepwall', p, mm * np.c_[np.full(j, 1.01), np.ones(j), np.ones(j)] if j == 1 else mm[:, None] * [1.01, 1, 1], t, k * 4 + rng.integers(0, 4, j)); v = np.arange(5.0, A1 + 6, 7.4); p, mm, t = place(n, np.full(len(v), Pu[k] + 8.6), v); put('tree', p, mm * R0(.7, .95, len(v)), R0(0, 6, len(v)), rng.integers(K['round0'], K['tree'], len(v)))
    if n >= 5:      # green banks on the middle and outer turns: a second row of trees, hedges along the quay, climbers over the far wall
        for kind, a, every, pr, sc_ in (('tree', F_Q * AU - 10.2, 8.0, .75, (.7, 1.05)), ('bush', F_Q * AU - 2.9, 3.6, .7, (.7, 1.3)), ('bush', F_P * AU + .9, 4.0, .75, (.8, 1.7)), ('tree', F_P * AU + 3.4, 10.0, .6, (.5, .85))):
            v = np.arange(every / 2, LU, every); v = v + rng_q.uniform(-.3, .3, len(v)) * every; v = v[rng_q.random(len(v)) < pr]; v = v[ok2(v % LU, 4)]; p, mm, t = place(n, v, a + rng_q.uniform(-.5, .5, len(v))); put(kind, p, mm * rng_q.uniform(*sc_, len(v)), rng_q.uniform(0, TAU, len(v)), rng_q.integers(K['round0'] if kind == 'tree' else 0, K[kind], len(v)))
    # on the cliff
    for s in SITES:
        p, mm, t = cliff_at(s['x'], s['v'] / CH, 0.0, n)
        if s['kind'] != 'alcove': put(s['kind'], p, mm, t - math.pi / 2, rng.integers(0, K[s['kind']]))
        else: w = np.linspace(-s['w'] / 2 + 7, s['w'] / 2 - 7, 5); p, mm, t = cliff_at(s['x'] + w / LU, (s['v'] + 1.2) / CH, 4.5 + R0(-1, 1, 5), n); put('house', p, mm * R0(.72, .9, 5), t - math.pi / 2 + rng.normal(0, .06, 5), rng.integers(0, K['house'], 5)); p, mm, t = cliff_at(s['x'] + w / LU, (s['v'] + 1) / CH, 10.0, n); put('person', p, mm, t, rng.integers(0, K['person'], 5))
    free = lambda x, v: np.all([np.abs((x - s['x'] + .5) % 1 - .5) * LU > s['w'] / 2 + 2 for s in SITES if True], 0) | False; k = 330; x, ts = rng.random(k), rng.choice([.42, .80, .99, .62, .2], k, p=[.28, .25, .27, .1, .1]) + rng.normal(0, .012, k); p, mm, t = cliff_at(x, ts, .5, n); put('ivy', p, mm * R0(.5, 1.3, k), t - math.pi / 2, rng.integers(0, K['ivy'], k)); k = 420; x, ts = rng.random(k), np.r_[R0(.403, .43, k // 2), R0(.784, .806, k - k // 2)]; p, mm, t = cliff_at(x, ts, -.2, n); ky = rng.random(k) < .3; put('bush', p[~ky], (mm * R0(.7, 1.7, k))[~ky], R0(0, 6, (~ky).sum()), rng.integers(0, K['bush'], (~ky).sum())); put('tree', p[ky], (mm * R0(.35, .75, k))[ky], R0(0, 6, ky.sum()), rng.integers(0, K['tree'], ky.sum()))
    for i in range(K['cascade']): x = K['cascade_x'][i]; p, mm, t = cliff_at(x, 0.0, 0.0, n); put('cascade', np.r_[rho(0, F_C, x) * math.cos(TAU * x) * 2.0 ** n, rho(0, F_C, x) * math.sin(TAU * x) * 2.0 ** n, Z0 + A_ * 2.0 ** (n - x)], mm, t - math.pi / 2, i); p, mm, t = place(n, x * LU + R0(-2, 2, 2), np.full(2, F_P * AU - 1.5), -1.8); put('mist', p, np.c_[mm * 7, mm * 7, mm * 13], 0.0)

def stair(H, w=4.5):
    """Steps down the wall of a river step: top at the origin, going down towards +y."""
    g = Geo(int(H * 10)); n = int(H / .3); t = .62
    for i in range(n): g.add(cbox(-w / 2, w / 2, i * t, (i + 1) * t + .05, -H - 1, -i * H / n - .0, .02), 'trim')
    for s in (-1, 1): q = np.array([[0, .9], [0, -H - 1], [n * t, -H - 1], [n * t, -H + .9]]); g.add(prism(q[::-1], -.22, .22), 'stone', np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float), [s * (w / 2 + .2), 0, 0]); g.add(tube([[s * (w / 2 + .2), -.2, .95], [s * (w / 2 + .2), n * t, -H + .95]], .3, 4, caps=True), 'trim')
    return g
def cascade(x0, w=5.0):
    """A stream that drops down the cliff ledge by ledge, following the rock."""
    ts = np.linspace(1.02, -.03, 110); xs = x0 + np.linspace(-w / 2, w / 2, 9) / LU; X, T = np.meshgrid(xs, ts); f = F_C + (.988 - F_C) * np.interp(T, TS, RN); inw = (rho(0, F_C, x0) - rho(0, f, x0)) / (MET * rho(0, .9, x0)) + disp(X, T); inw = np.maximum.accumulate(inw, 0); inw = (inw + inw.mean(1, keepdims=True)) / 2 + .5; return Geo(int(x0 * 999)).add(grid(np.stack([(X - x0) * LU * (1 + .25 * (1 - T)), -inw, T * CH], -1)), 'fall', rnd=.35)
def card(): return Geo(0).add(grid(np.stack(np.meshgrid(np.linspace(-1, 1, 3), [0.0], np.linspace(0, 1, 4), indexing='ij'), -1)[:, 0].transpose(1, 0, 2)), 'smoke', rnd=.5)

def library(W, M):
    """Make every part. Returns the Blender objects per kind and the numbers the layout needs."""
    P = [person(i, p) for i, p in enumerate(['stand', 'walk', 'stand', 'walk', 'carry', 'stand', 'walk', 'stand', 'carry', 'walk'])]; G = dict(person=P); rng = np.random.default_rng(3); hg = []
    for j in range(3):
        for i, (w, d, ns, roof) in enumerate(HOUSES): s = 100 * j + i; h = house(s, w, d, ns, roof, 'stone' if rng.random() < .22 else 'lime', shop=rng.random() < .4); h.ns = ns; hg.append(h)
    G['house'] = hg; G['slim'] = [slim_tower(40 + i, H, r, k, n) for i, (H, r, k, n) in enumerate([(38, 2.6, 'cone', 12), (46, 2.5, 'onion', 12), (30, 2.8, 'dome', 8), (52, 2.7, 'cone', 8), (34, 2.3, 'onion', 8), (42, 3.0, 'cone', 12)])]
    G['tree'] = [tree('cypress', i) for i in range(4)] + [tree('palm', 10 + i) for i in range(2)] + [tree('plane', 20 + i) for i in range(4)] + [tree('olive', 30 + i) for i in range(2)]; G['bush'] = [bush(i) for i in range(4)] + [bush(9, 'olive'), bush(10, 'bloom')]; G['ivy'] = [ivy(i) for i in range(5)]
    G['crowd'] = [crowd(i, 8, 2.6, P) for i in range(7)]; G['stall'] = [stall(i, P) for i in range(8)]; G['stuff'] = [barrels(i) for i in range(5)]; G['cart'] = [cart(i, P) for i in range(4)]; G['boat'] = [boat(k, i, P) for i, k in enumerate(['sail', 'barge', 'sail', 'skiff', 'sail', 'barge'])]; G['moored'] = [boat(k, 20 + i, P) for i, k in enumerate(['skiff', 'barge', 'skiff'])]
    G['lamp'] = [lamp()]; G['fountain'] = [fountain(1)]; G['basilica'] = [basilica(1), basilica(2)]; G['palace'] = [palace(1), palace(2)]; G['bridge'] = [bridge(19.5, 4.6, 1), bridge(19.5, 3.6, 2, .24)]; G['mill'] = [house(700 + i, 9, 10, 3, 'gable', 'stone') for i in range(2)]; G['wheel'] = [wheel()]; G['flag'] = [flag(i) for i in range(5)]; G['altana'] = [altana(i, P) for i in range(6)]; G['stepwall'] = [stepwall(4 * k + j, drop(k)) for k in range(7) for j in range(4)]; G['monument'] = [monument(1), monument(2)]; G['parterre'] = [parterre(i) for i in (1, 2, 3, 4)]; G['festoon'] = [festoon(i) for i in range(4)]; G['plaza'] = [plaza(40, 40)]; G['campanile'] = [campanile(60 + i, H, w) for i, (H, w) in enumerate([(18, 5), (25, 5.5), (14, 4.6), (31, 6)])]
    G['temple'] = [temple(1, P=P), temple(2, P=P)]; G['caves'] = [caves(i, P=P) for i in range(7)]; G['loggia'] = [loggia(i, P=P) for i in range(3)]; G['fall'] = [fall_sheet(drop(k), 16.2, 3.0, k) for k in range(7)]; G['stair'] = [stair(drop(k)) for k in range(7)]; cx = []
    for x in rng.random(400):
        if len(cx) < 6 and all(abs((x - s['x'] + .5) % 1 - .5) * LU > s['w'] / 2 + 5 for s in SITES) and all(abs((x - q + .5) % 1 - .5) > .1 for q in cx): cx.append(float(x))
    G['cascade'] = [cascade(x) for x in cx]; G['ship'] = [airship(i, P) for i in range(5)]; G['smoke'] = [card()]; m2 = Geo(0); m2.put(card(), remap={'smoke': 'mist'}); G['mist'] = [m2]
    P2 = [figure(i, q) for i, q in enumerate(['walk', 'walk', 'stand', 'walk', 'carry', 'walk', 'walk', 'stand', 'carry', 'walk'])]; birds = [pigeon(i) for i in range(6)]; G['house'] = hg + [rich_house(i, q, P2, birds, 'stone' if i % 5 == 3 else 'lime') for i, q in enumerate(HOUSES)]
    for k, v in (('person2', P2), ('crowd2', [crowd(i, 8, 2.6, P2) for i in range(7)])): G[k] = [Geo(0).put(g, remap={'robe': 'robe2'}) for g in v]
    for p in P: p.keep = True
    obs = {k: [to_mesh(W, f'{k}{i}', g, M) for i, g in enumerate(v)] for k, v in G.items()}; N = {k: len(v) for k, v in G.items()}; N.update(slim_h=np.array([g.height for g in G['slim']]), camp_h=np.array([g.height for g in G['campanile']]), house_g=hg, house_all=G['house'], house=len(hg), rich0=3 * len(HOUSES), round0=6, cascade_x=cx); W.polys = sum(len(o.data.polygons) for v in obs.values() for o in v); return obs, N, P

def build():
    t0 = _time.time(); look = dict(horizon='b4c0cb', haze_len=170, haze_max=.22, sky='clear', sky_rot=3.14, sky_strength=.40, sky_tint=(.72, .93, 1.34), sun_dir=(57, -72), sun=(1, .85, .66), sun_w=13.0, aperture=.0005, exposure=.12); look.update(eval(f"dict({ENV('W1_SET', '')})")); W = World(0, 'Spiral canyon city', **look); M = w1_mats.make(W); say = lambda *a: print('  w1', *a, f'{_time.time() - t0:.1f}s', flush=True); clock_mats(W, M); obs, K, P = library(W, M); say('library', W.polys)
    if ENV('W1_SHEET'): sheet_mode(W, obs, M)
    else:
        build_land(W, M); say('land'); B = Bag()
        if 'tower' not in SKIP: build_tower(W, M, P); say('tower')
        if 'clock' not in SKIP: build_clock(W, M, P); say('clock')
        if 'town' not in SKIP: [town(n, B, K) for n in range(-2, 8)]
        ships(W, obs, K); say('layout')
        for kind in B.d:
            p, s, r, k, ti = B.get(kind); H = {'slim': 55, 'campanile': 30, 'basilica': 30, 'palace': 30, 'temple': 24, 'monument': 24}.get(kind, 12); rad = {'house': 6, 'slim': 4, 'basilica': 16, 'palace': 15, 'campanile': 3, 'parterre': 14, 'monument': 4}.get(kind, 1.5); ok = keep(W, p, s[:, 2], H, rad)
            if kind == 'flag': r = .35 + .12 * np.sin(p[:, 0] * 40 / np.linalg.norm(p, axis=1) + 9 * r)
            if kind in ('smoke', 'mist'): r = np.c_[np.full(len(p), math.radians(-28)), 0 * r, np.full(len(p), math.radians(-8))]
            ob = W.instances(kind, obs[kind], p[ok], s[ok], r[ok], k[ok].astype(int), ti[ok]); W.tot = getattr(W, 'tot', 0) + int(ok.sum())
            if kind == 'boat': drift(W, ob, p[ok], s[ok], r[ok])
        say('instances', W.tot)
    spin = obs['wheel'][0].data; v0 = np.empty(len(spin.vertices) * 3, 'f4'); spin.vertices.foreach_get('co', v0); v0 = v0.reshape(-1, 3)
    fl = []
    for i, o in enumerate(obs['flag']): q = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', q); fl.append((o.data, q.reshape(-1, 3), i * 1.7))
    def tick(fr, u):
        t = fr['t'] - 60 * (fr['t'] > 30)
        for v in W.times: v.outputs[0].default_value = t
        for v in W.opens: v.outputs[0].default_value = 1 - float(ss(.14, .27, u))
        a = t * .9; c, s = math.cos(a), math.sin(a); spin.vertices.foreach_set('co', np.c_[v0[:, 0] * c - v0[:, 2] * s, v0[:, 1], v0[:, 0] * s + v0[:, 2] * c].astype('f4').ravel()); spin.update()
        for me, q, ph in fl:
            x = np.clip(q[:, 0] - .16, 0, None); w = q.copy(); w[:, 1] += .16 * x * np.sin(2.3 * q[:, 0] - 8.5 * t + ph) + .05 * x * np.sin(5.1 * q[:, 0] - 13 * t + 2 * ph + q[:, 2]); w[:, 2] -= .05 * x * x + .05 * x * np.sin(1.9 * q[:, 0] - 8.5 * t + ph + 1); me.vertices.foreach_set('co', w.ravel()); me.update()
        if ENV('W1_CAM'): cam_override(W)
    import w1_crust; w1_crust.add(W)
    clouds(W); W.tick.append(tick); W.tick.append(no_lights); W.tick.append(lambda fr, u: mem('frame')); mem('built'); return W
def no_lights(*_):
    """The haze puts an emission node in every material, so Cycles would treat every triangle of every copy as a lamp (8 GB of light tree). Lit windows still show; they just are not sampled."""
    for m in bpy.data.materials:
        if m.name.startswith('W1_') and m.cycles.emission_sampling != 'NONE': m.cycles.emission_sampling = 'NONE'
def clouds(W):
    """Shadows of clouds that are never seen: a patterned sheet high up towards the sun. In the opening frame they leave the light on the clock tower and the river bend; then they part, and from frame 45 on only a few far patches remain."""
    a, b = math.radians(W.sun_dir[0]), math.radians(W.sun_dir[1]); d = -(rotz(b) @ rotx(a) @ np.array([0, 0, -1.0])); ob = W.mesh('clouds', np.array([[-62, -62, 0], [62, -62, 0], [62, 62, 0], [-62, 62, 0]], float), np.array([[0, 1, 2, 3]])); m = bpy.data.materials.new('W1_clouds'); m.use_nodes = True; m.node_tree.nodes.clear(); n = NT(m.node_tree); h = w1_mats.H(n)
    v = n('ShaderNodeValue'); W.times.append(v); g = n('ShaderNodeValue'); W.opens.append(g); g = g.outputs[0]; o = h.obj(); vm = lambda x, y, op: n('ShaderNodeVectorMath', {0: x, 1: y}, operation=op).outputs[0]
    q = h.noise(vm(o, h.comb(h.m('MULTIPLY', v.outputs[0], .35), 0.0, 3.7), 'ADD'), .062, 4, .5); r = n('ShaderNodeVectorMath', {0: o}, operation='LENGTH').outputs[1]; k = h.m('MULTIPLY', h.m('MULTIPLY', h.mr(q, .47, .60), h.mr(r, 3.0, 9.0)), h.m('SUBTRACT', 1.0, g))
    N = 1024; c = (np.arange(N) + .5) / N * 2 * HALF - HALF; X, Y = np.meshgrid(c, c); T = opening(X, Y).astype('f4'); im = bpy.data.images.new('W1_opening', N, N, float_buffer=True, is_data=True); warm = ss(.55, 1.0, T)[..., None]; im.pixels.foreach_set(np.concatenate([T[..., None] * (1 - warm * [0.0, .09, .28]), np.ones((N, N, 1))], -1).astype('f4').ravel()); im.update(); im.pack()
    s = h.m('MULTIPLY', h.mr(g, 0, 1, .45, 1, False), .5 / HALF); uv = vm(h.n('ShaderNodeVectorMath', {0: o, 3: s}, operation='SCALE').outputs[0], (.5, .5, 0), 'ADD'); t = n('ShaderNodeTexImage', {'Vector': uv}, image=im, extension='EXTEND').outputs[0]
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeBsdfTransparent', {0: h.mix(g, h.mix(k, 'ffffff', '868c94'), t)})}); ob.data.materials.append(m); ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = mathutils.Matrix(face_to(d).tolist()).to_quaternion(); ob.location = d * 75
    for k in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'): setattr(ob, k, False)
def mem(tag):
    """Print this process's memory and what the machine has left (Linux only)."""
    try: q = dict(l.split(':') for l in open('/proc/self/status')); a = dict(l.split(':') for l in open('/proc/meminfo')); g = lambda d, k: int(d[k].split()[0]) / 1048576; print(f"  w1 memory {tag}: now {g(q, 'VmRSS'):.1f} GB, peak {g(q, 'VmHWM'):.1f} GB, swapped {g(q, 'VmSwap'):.1f} GB, machine has {g(a, 'MemAvailable'):.1f} GB free", flush=True)
    except OSError: pass
def keep(W, p, m, H, rad):
    """Inside the globe, clear of the camera's way, and not where the clock tower stands."""
    top = p + np.c_[0 * m, 0 * m, m * H]; ok = (np.linalg.norm(p, axis=1) < 39.2) & (np.linalg.norm(top, axis=1) < 39.4) & (p[:, 2] > Z0 - .01); x, y = p[:, 0], p[:, 1]; e = rad * m; ok &= ~((np.abs(x) < .37 + e) & (y > .36 - e) & (y < .86 + e))
    for cx, cy in ((-.49, .51), (.49, .51)): ok &= np.hypot(x - cx, y - cy) > .125 + e
    ok &= np.hypot(x, y) > .05 + e
    for h in (.1, .5, 1): ok &= ~W.clear(p + (top - p) * h, e, .05)
    return ok
def drift(W, ob, p, s, r):
    d = np.c_[-np.sin(r), np.cos(r), 0 * r]; v = s[:, :1] * 1.6
    def fn(fr, u): t = fr['t'] - 60 * (fr['t'] > 30); q = p + d * v * t + np.c_[0 * t * r, 0 * r, s[:, 0] * .06 * np.sin(t * 2 + r * 9)]; ob.data.vertices.foreach_set('co', q.astype('f4').ravel()); ob.data.update()
    W.tick.append(fn)
def ships(W, obs, K):
    rng = np.random.default_rng(12); r = .75 * 1.16 ** np.arange(25); r = np.concatenate([r, r * 1.07])[:48]; r = r * rng.uniform(.95, 1.05, len(r)); th = rng.uniform(0, TAU, len(r)); g = np.array([max(floor_(n, a / TAU) for n in range(-1, 8) if rho(n, 0, a / TAU) <= q) for q, a in zip(r, th)]); z = g + r * rng.uniform(.13, .30, len(r)); p = np.c_[r * np.cos(th), r * np.sin(th), z]; s = MET * r * rng.uniform(.5, .8, len(r)); ok = (np.linalg.norm(p, axis=1) < 37) & ~W.clear(p, 24 * s, .10) & ((np.abs(p[:, 0]) > .8) | (np.abs(p[:, 1] - .6) > .6)); p, s = p[ok], s[ok]; h = th[ok] + math.pi / 2 + rng.normal(0, .5, ok.sum()) + math.pi * rng.integers(0, 2, ok.sum()); ob = W.instances('ships', obs['ship'], p, s, h, rng.integers(0, K['ship'], len(p))); d = np.c_[np.cos(h), np.sin(h), 0 * h]
    def fn(fr, u): t = fr['t'] - 60 * (fr['t'] > 30); q = p + d * (s * 3.2 * t)[:, None] + np.c_[0 * h, 0 * h, s * .8 * np.sin(t * .8 + h * 7)]; ob.data.vertices.foreach_set('co', q.astype('f4').ravel()); ob.data.update()
    W.tick.append(fn)
def cam_override(W):
    q = [float(a) for a in ENV('W1_CAM').split(',')]; p, t = np.array(q[:3]), np.array(q[3:6]); f = (t - p) / np.linalg.norm(t - p); rt = np.cross(f, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, f); c = bpy.context.scene.camera; c.matrix_world = mathutils.Matrix.Translation(p) @ mathutils.Matrix(np.c_[rt, up, -f].tolist()).to_4x4(); c.data.angle = math.radians(q[6]); c.data.dof.use_dof = False; c.data.clip_start = np.linalg.norm(t - p) * .01
def sheet_mode(W, obs, M):
    """Parts on a table, 1 m = .01 units, grouped by kind."""
    want = ENV('W1_SHEET').split(','); x = y = 0.0; row = 0.0
    for kind in want:
        for ob in obs[kind]:
            V = np.empty(len(ob.data.vertices) * 3, 'f4'); ob.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); w, d = np.ptp(V[:, 0]) + 3, np.ptp(V[:, 1]) + 3
            if x + w > 120: x, y, row = 0.0, y + row, 0.0
            W.instances(f'{ob.name}s', [ob], [[(x + w / 2 - 60) * .01, (y + d / 2) * .01, 0]], .01); x += w; row = max(row, d)
        x, y, row = 0.0, y + row + 2, 0.0
    W.mesh('table', np.array([[-9, -9, 0], [9, -9, 0], [9, 9, 0], [-9, 9, 0]], float), np.array([[0, 1, 2, 3]]), [W.mat('table', lambda n: n('ShaderNodeBsdfPrincipled', {'Base Color': srgb('b59a78'), 'Roughness': .9}))])
