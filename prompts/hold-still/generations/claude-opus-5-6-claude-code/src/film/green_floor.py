"""Hold Still, green: the ground of today from the air. The meadow in the south, fresh in June, and what lies and grows on the forest floor on both sides and behind the tree: whitethorn, bare grey shrubs, silver logs, dry limbs.
Called by green_under.put for every picture; the young firs of half a metre to three metres are ordinary trees of green.forest (green.saplings)."""
import numpy as np, film
from green_under import noise, smooth
_da = lambda a, b: np.abs((a - b + 180) % 360 - 180)
AZ, R0, R1 = (143., 226.), 24., 75.                                             # the meadow: compass, metres
rad = np.radians


def outer_r(az):
    """the outer fence of folk_today, repeated here so that no bpy module is needed"""
    s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); az = np.asarray(az, float) % 360; return 9.3 + 7.2 * s(118., 150., az) * (1 - s(178., 206., az)) + 5.6 - 1.2 * np.exp(-((az - 192) / 14) ** 2)


_T = _M = _I = None
def big():
    """trees of today: x, y, stem radius, crown radius, height"""
    global _T
    if _T is None: import green; F = green.forest(2026.4, None, 130.); q = F['h'] > 3.5; _T = np.stack([F['x'], F['y'], np.clip(F['h'] * .012, .1, None) * np.where(F['kind'] >= 6, 3.2, 1.), np.clip(F['r'], 1.2, 7.), F['h']], 1)[q]
    return _T


def meadow():
    """every tuft of the meadow: x, y, size, spin, rnd, tint, moment"""
    global _M
    if _M is not None: return _M
    g = np.random.default_rng(420); sp = .355; m = int(84 / sp) + 1; x, y = [q.ravel() * sp for q in np.meshgrid(np.arange(-m, m + 1), np.arange(-m, 1))]; n = len(x); x, y = x + g.uniform(-.5, .5, n) * sp, y + g.uniform(-.5, .5, n) * sp; r = np.hypot(x, y); a = np.degrees(np.arctan2(x, y)) % 360; ok = (r > 15) & (r < 84) & (_da(a, 184.5) < 58); x, y, r, a = x[ok], y[ok], r[ok], a[ok]
    n1, n2, n3 = noise(x, y, 7.5, 91), noise(x, y, 2.3, 92), noise(x, y, 16., 93); w = 9 * (n1 - .5) * 2.2; e = np.minimum(a - AZ[0], AZ[1] - a) * np.pi / 180 * r * .9 + w * .9; d = smooth(-3.5, 4.5, e) * smooth(outer_r(a) + .35, outer_r(a) + 1.9 + 2.6 * np.abs(n2 - .5), r + .5 * (n1 - .5)) * (1 - smooth(34, 52, r) * smooth(26, 36, _da(a, 182.5))) * (1 - smooth(R1 - 9, R1 + 4, r + w * 1.2))
    d = d * (1 - .55 * smooth(.74, .86, n2) * smooth(.45, .62, n1))                                                    # a few thin places
    shade = np.zeros(len(x))
    for X, Y, rs, rc, h in big():
        q = np.hypot(x - X, y - Y); i = q < rc * 1.15 + rs; d[i] *= smooth(rs * 1.1 + .15, rs + .45 + .28 * rc, q[i]) * .75 + .25 * smooth(rc * .7, rc * 1.15, q[i]); shade[i] = np.maximum(shade[i], 1 - q[i] / (rc * 1.15 + rs))
    k = g.random(len(x)) < d ** .8; x, y, d, n1, n2, n3, shade = [q[k] for q in (x, y, d, n1, n2, n3, shade)]; n = len(x); r = np.hypot(x, y); n4, n5, n6, n7 = noise(x, y, 1.15, 94), noise(x, y, 5.2, 95), noise(x, y, 3.1, 96), noise(x, y, 3.6, 97)
    dry = np.clip(2.0 * (smooth(.42, .78, .55 * n3 + .45 * n5) + .5 * smooth(.55, .8, n2) - .35 + .35 * (1 - np.clip(d, 0, 1))), 0, 1) * (1 - .6 * shade)          # straw coloured rises, fresh hollows
    tall = g.random(n) < .045 + .13 * dry + .05 * smooth(.6, .8, n6); white = (smooth(.62, .74, n6) * .20 > g.random(n)) & ~tall; gold = (smooth(.64, .76, n7) * .20 > g.random(n)) & ~tall & ~white; model = np.where(tall, 5 + g.integers(0, 2, n), np.where(white, 7, np.where(gold, 8, g.integers(0, 5, n))))
    size = (.58 + .34 * np.clip(d, 0, 1)) * (.62 + .30 * n3 + .62 * n4) * g.uniform(.78, 1.25, n) * (1 - .28 * shade) * (1 - .16 * dry); _M = dict(x=x, y=y, size=np.where(model > 4, np.clip(size, .72, 1.2), size), spin=g.uniform(0, 6.283, n), rnd=g.random(n), model=model, tint=np.clip((n1 - .5) * .9 + (n4 - .5) * .7 + .55 * dry - .45 * shade + g.normal(0, .20, n), -1, 1), brown=np.clip(.08 + .46 * dry + g.normal(0, .07, n), 0, .75), late=g.random(n)); print('meadow', n, 'tufts, dry', round(float(dry.mean()), 2), 'with ears', int(tall.sum()), 'white', int(white.sum()), 'yellow', int(gold.sum())); return _M


def _seen(x, y, t, margin=6.):
    (ex, ey, ez), yaw, pit, lens = film.camera(t); return _da(np.degrees(np.arctan2(x - ex, y - ey)), yaw) < np.degrees(np.arctan(18. / lens)) + margin


def items():
    """single things on the floor: kind 0 whitethorn, 1 bare grey shrub, 2 log, 3 dry limb; place, size, turn, model, first year. A log never appears in the picture: it comes in the last moment in which the camera looks elsewhere"""
    global _I
    if _I is not None: return _I
    import green
    g = np.random.default_rng(77); T = big(); C = np.array([film.camera(t)[0] for t in np.arange(24., 45., .1)]); L = []; free = []
    def clear(x, y, own, line, water=None):
        a, r = np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y)
        if r < outer_r(a) + 1.2 + own * .6 or np.min(np.hypot(T[:, 0] - x, T[:, 1] - y) - T[:, 2]) < .5 + own * .35: return False
        if min((np.hypot(C[:, 0] - x, C[:, 1] - y) + 1.5 * np.maximum(C[:, 2] - 3, 0)).min(), 99) < 2.4 + own: return False
        if free and min(np.hypot(x - p, y - q) - s - own * .8 for p, q, s in free) < 0: return False
        if line:                                                       # nothing between the lens and the stem in the last seven seconds
            for e in C[142:]:
                w = np.clip(-((x - e[0]) * e[0] + (y - e[1]) * e[1]) / (e[0] ** 2 + e[1] ** 2), 0, 1)
                if w < .98 and np.hypot(x - e[0] * (1 - w), y - e[1] * (1 - w)) < 5.: return False
        return True
    A_ = green.forest(2026.4, None, 90.); A_ = np.stack([A_['x'], A_['y'], np.where(A_['h'] > 3.5, A_['h'] * .012 * np.where(A_['kind'] >= 6, 3.4, 1.), .12 * A_['h'])], 1)
    def lies(x, y, half, a):
        """a log or limb crosses no stem, no young fir and no fence"""
        u = np.linspace(-1, 1, 25)[:, None]; px, py = x + np.cos(a) * half * u[:, 0], y + np.sin(a) * half * u[:, 0]
        return np.min(np.hypot(px[:, None] - A_[None, :, 0], py[:, None] - A_[None, :, 1]) - A_[None, :, 2]) > .55 and np.all(np.hypot(px, py) > outer_r(np.degrees(np.arctan2(px, py))) + 1.2)
    def first(x, y):
        if not _seen(x, y, 38.35): return film.year(38.35) + .02
        for t in np.arange(38.3, 25., -.05):
            if not _seen(x, y, t): return film.year(t)
        return None
    def put(kind, n, r0, r1, az, size, own, models, tries=400):
        k = 0
        for _ in range(tries):
            if k == n: break
            a = g.uniform(*az); r = np.sqrt(g.uniform(r0 ** 2, r1 ** 2)); x, y = np.sin(rad(a)) * r, np.cos(rad(a)) * r; s = g.uniform(*size); o = own * s
            if kind != 1 and _da(a, 182.5) < 36 and r < 76 and g.random() < .93: continue                  # hardly anything lies in the meadow
            if not clear(x, y, o, kind != 1): continue
            w = g.uniform(0, 6.283)
            if kind >= 2 and not lies(x, y, own * s, w): continue
            y0 = first(x, y) if kind >= 2 else 0.
            if y0 is None: continue
            free.append((x, y, o * .8)); L.append((x, y, kind, s, w, g.integers(models), y0, g.random())); k += 1
        return k
    a = put(2, 9, 19, 58, (215, 510), (.75, 1.1), 6.4, 5, 6000); b = put(3, 26, 18, 56, (215, 510), (.7, 1.25), 1.6, 5, 3000)
    # whitethorn in loose groups
    here = [(229, 21), (243, 29), (259, 21), (277, 22), (294, 31), (313, 27), (331, 22), (350, 28), (112, 25), (128, 24), (141, 33)]
    for j in range(30):
        t, r = here[j] if j < len(here) else (g.uniform(215, 510), np.sqrt(g.uniform(20 ** 2, 58 ** 2))); cx, cy = np.sin(rad(t)) * r, np.cos(rad(t)) * r
        for _ in range(int(g.integers(2, 8))):
            x, y, s = cx + g.normal(0, 1.7), cy + g.normal(0, 1.7), g.uniform(.7, 1.7)
            if clear(x, y, .45 * s, True) and not (_da(np.degrees(np.arctan2(x, y)), 182.5) < 34 and np.hypot(x, y) < 76): free.append((x, y, .3 * s)); L.append((x, y, 0, s, g.uniform(0, 6.283), g.integers(3), 0., g.random()))
    c = put(1, 6, 22.5, 28, (204, 217), (.9, 1.5), .5, 3); c += put(1, 7, 28, 60, (203, 219), (.8, 1.4), .5, 3); c += put(1, 4, 24, 60, (146, 154), (.7, 1.2), .5, 3); A = np.array(L); _I = {k: A[:, i] for i, k in enumerate(('x', 'y', 'kind', 'size', 'spin', 'model', 'year', 'rnd'))}; print('forest floor of today: logs', a, 'dry limbs', b, 'whitethorn', int((A[:, 2] == 0).sum()), 'grey shrubs', c, flush=True); return _I


def tuft(seed):
    """a square foot of meadow in June: 130 blades to the knee, some with a pale ear"""
    import green_mesh as G
    from green_plants import ribbons
    from green_mesh import Cords
    g = np.random.default_rng(seed); n = 130; a = g.uniform(0, 6.283, n); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); up = np.array([0, 0, 1.]); L = .50 * g.uniform(.42, 1.12, n); C = Cords(f * (.20 * np.sqrt(g.random(n)))[:, None], up + f * g.uniform(.05, .50, n)[:, None], L, f * g.uniform(.10, .55, n)[:, None] - up * g.uniform(.05, .38, n)[:, None], .0026, .0005, g.random(n), 0., 0., (g.random(n) < .05) * 1.); out = [ribbons(C, 4, g)]
    m = 9; a = g.uniform(0, 6.283, m); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); S = Cords(f * (.18 * g.random(m))[:, None], up + f * g.uniform(.03, .22, m)[:, None], .62 * g.uniform(.8, 1.15, m), f * .12, .0009, .0007, g.uniform(.6, 1, m), 0., 0., .0); out.append(S.tubes(3, 3)); p, d = S.at(np.arange(m), np.full(m, .86)); out.append(Cords(p, d, .075, f * .1, .0032, .0006, .98, 0., 0., 0.).tubes(3, 4)); return G.join(out)


def ears(seed):
    """a tall tuft: thin stalks to the hip with pale, slightly nodding ears"""
    import green_mesh as G
    from green_plants import ribbons
    from green_mesh import Cords
    g = np.random.default_rng(seed); up = np.array([0, 0, 1.]); n = 60; a = g.uniform(0, 6.283, n); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); C = Cords(f * (.15 * np.sqrt(g.random(n)))[:, None], up + f * g.uniform(.05, .45, n)[:, None], .52 * g.uniform(.45, 1.1, n), f * g.uniform(.1, .5, n)[:, None] - up * .2, .0026, .0005, g.random(n), 0., 0., (g.random(n) < .22) * 1.); m = 17; a = g.uniform(0, 6.283, m); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); S = Cords(f * (.14 * g.random(m))[:, None], up + f * g.uniform(.03, .26, m)[:, None], .86 * g.uniform(.72, 1.15, m), f * .16, .0015, .0010, g.uniform(.5, 1, m), 0., 0., 1.); p, d = S.at(np.arange(m), np.full(m, .97)); return G.join([ribbons(C, 4, g), S.tubes(4, 3), Cords(p, d + f * .15, .12 * g.uniform(.7, 1.2, m), f * .2 - up * .1, .0065, .0012, .95, 0., 0., 1.).tubes(3, 4)])


def bloom(seed, colour):
    """a tuft with small open flowers just above the grass; colour 2 = white, 3 = yellow"""
    import green_mesh as G
    from green_mesh import Cords
    g = np.random.default_rng(seed); up = np.array([0, 0, 1.]); m = 15; a = g.uniform(0, 6.283, m); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); S = Cords(f * (.17 * g.random(m))[:, None], up + f * g.uniform(.05, .30, m)[:, None], .56 * g.uniform(.7, 1.15, m), f * .12, .0014, .0010, .4, 0., 0., 0.); p, _ = S.at(np.arange(m), np.ones(m)); k = 6; th = np.arange(k) * 1.0472; w = g.uniform(.011, .021, m) * (1.25 if colour == 2 else 1.); v = []; F = []
    for j in range(m): o = len(v); v += [p[j] + up * .006] + [p[j] + np.array([np.cos(t) * w[j], np.sin(t) * w[j], .3 * w[j] * np.sin(t * 2 + j)]) for t in th] + [p[j] - up * .012]; F += [[o, o + 1 + q, o + 1 + (q + 1) % k] for q in range(k)] + [[o + k + 1, o + 1 + (q + 1) % k, o + 1 + q] for q in range(k)]
    return G.join([tuft(seed), S.tubes(3, 3), G.soup(np.array(v), np.array(F), np.tile([float(colour), 0, 1., 0], (len(v), 1)))])


def models():
    import bpy, green_bpy as B, green_plants as Q, green_mesh as G, green_dead as D
    c = bpy.data.collections.get('green_u_floor')
    if c: return c, bpy.data.collections['green_u_meadow']
    B.LEAF['meadow'] = ((.040, .047, .017), (.108, .124, .038), (.300, .335, .098), (.34, .275, .135), (.25, .2, .1), .26); mm = B.leaf_mat('meadow'); m = B.coll('green_u_meadow', hide=True)
    for j, q in enumerate([tuft(300 + j) for j in range(5)] + [ears(320), ears(321), bloom(330, 2), bloom(331, 3)]): B.obj(f'green_mea_{j}', B.mesh(f'green_mea_{j}', q, mm), m)
    c = B.coll('green_u_floor', hide=True); dry = B.wood_mat('green_drywood', (.120, .106, .094), (.350, .325, .295)); silver = D.silver_mat('green_floor_silver'); k = 0

    def add(s, mat, smooth_=False):
        nonlocal k
        nm = f'green_fl_{k:02d}'; me = B.mesh(nm, s, mat, smooth_); k += 1
        if 'grain' in s: a = me.attributes.new('grain', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', s['grain'].astype(np.float32).ravel())
        B.obj(nm, me, c)
    for j in range(3): add(Q.brush(j + 11, 1.5, .62), B.leaf_mat('brush'))                                                        # 0..2
    for j in range(3): add(Q.brush(j + 21, 1.35, 1.0, bare=True), dry)                                                             # 3..5
    g = np.random.default_rng(31)
    for j, (L, r, bk) in enumerate(((13.5, .42, .0), (9., .30, .55), (16., .55, .35), (7.2, .24, .0), (11., .36, .7))):              # 6..10: lying along +X, middle at 0
        w = D.crooked([-L / 2, 0, 0], [1, 0, 0], L, g, .012, 60); w[:, 2] = (w[:, 2] - w[:, 2].mean()) * .3; q = np.linspace(1, .55, 60); P = [D.log(w, r * q, 60 + j, 72, .07, .06, 5., 1., .06, [(L * g.uniform(.1, .9), g.uniform(0, 6), r * g.uniform(.3, .5)) for _ in range(7)], (lambda T, Z, n, b=bk: D.smooth(0, .04, n - (1 - b) * .95)) if bk else None, None, 'torn', 'torn', 1.2)]; n = 9; i = g.integers(12, 58, n); t = g.uniform(-.4, 3.5, n); d = np.stack([g.normal(.35, .3, n), np.cos(t), np.sin(t)], 1); P += D.twigs([w[a] + e * r * q[a] * .8 for a, e in zip(i, d)], d, g.uniform(.25, 1.3, n), g.uniform(.015, .05, n), g); add(D.join(P), silver, True)
    for j in range(5):                                                                                                               # 11..15 dry limbs with their side branches
        L = g.uniform(2.6, 5.2); r = g.uniform(.05, .10); w = D.crooked([-L / 2, 0, 0], [1, 0, 0], L, g, .07, 40); w[:, 2] = (w[:, 2] - w[:, 2].min()) * .5; q = np.linspace(1, .25, 40); P = [D.log(w, r * q, 80 + j, 20, .07, .1, 5., 1., .07, [], None, None, None, 'torn', 2.)]; n = 11; i = g.integers(6, 39, n); t = g.uniform(-.2, 3.3, n); d = np.stack([g.uniform(.3, 1., n), np.cos(t), .45 * np.sin(t)], 1); P += D.twigs([w[a] for a in i], d, g.uniform(.4, 1.7, n) * (1.1 - i / 45), np.clip(r * q[i] * .6, .008, .04), g); S = D.join(P); z = S['v'][:, 2]; S['v'][:, 2] = np.where(z > .35, .35 + .30 * (z - .35), z); add(S, silver, True)          # lies flat, nothing stands up
    return c, m


def put(year, height):
    """points of the meadow and the floor for that year"""
    import bpy, green_bpy as B
    I = items() if year > 1996 else None
    if I is None: [setattr(o, a, True) for o in (bpy.data.objects.get('green_meadow'), bpy.data.objects.get('green_floor')) if o for a in ('hide_render', 'hide_viewport')]; return 0
    c, m = models(); C = bpy.data.collections.get('green_low') or B.coll('green_low'); kd = I['kind'].astype(int); s = I['size'] * np.where(kd <= 1, smooth(2021.76, 2023.2 + .8 * I['rnd'], year), year >= I['year']); i = np.where(s > .02)[0]; F = {k: v[i] for k, v in I.items()}; s = s[i]; kd = kd[i]; x, y = F['x'], F['y']; a = F['spin']; half = np.array([.5, .4, 5., 1.6])[kd] * s; dx, dy = np.cos(a), np.sin(a)
    u = np.linspace(-1, 1, 9)[:, None]; Z = height((x + dx * half * u).ravel(), (y + dy * half * u).ravel()).reshape(9, -1) if len(i) else np.zeros((9, 0)); sl = (Z * u).sum(0) / (u * u).sum() / np.maximum(half, .1); pit = -np.arctan(np.where(kd >= 2, sl, 0.)); mid = np.where(kd >= 2, Z.mean(0), Z[4] if len(i) else 0.); R = np.array([.42, .30, .55, .24, .36]); r = np.where(kd == 2, R[np.clip(F['model'].astype(int), 0, 4)] * .62, np.where(kd == 3, .015, -.03)) * s
    q1 = np.stack([np.cos(a / 2), 0 * a, 0 * a, np.sin(a / 2)], 1); q2 = np.stack([np.cos(pit / 2), 0 * a, np.sin(pit / 2), 0 * a], 1); w1, x1, y1, z1 = q1.T; w2, x2, y2, z2 = q2.T; q = np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], 1); base = np.array([0, 3, 6, 11])[kd] + F['model'].astype(int)
    B.points('green_floor', C, c, np.stack([x, y, mid + r], 1), q, s, base, (F['rnd'] - .5) * .9, 0 * x)
    M = meadow(); w = smooth(0, 1, (year - 2021.76 - .7 * M['late']) / 1.1); i = np.where(w > .02)[0]; a = M['spin'][i] / 2; rn = M['rnd'][i]; q = np.stack([np.cos(a), .10 * (rn - .5), .10 * ((rn * 7) % 1 - .5), np.sin(a)], 1); q /= np.linalg.norm(q, axis=1)[:, None]; x, y = M['x'][i], M['y'][i]; B.points('green_meadow', C, m, np.stack([x, y, height(x, y) - .015], 1), q, M['size'][i] * w[i], M['model'][i], M['tint'][i], M['brown'][i]); return len(i)
