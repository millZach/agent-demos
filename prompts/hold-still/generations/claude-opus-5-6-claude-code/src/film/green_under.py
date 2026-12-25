"""Hold Still, green: what grows low on the ground around the tree, for any year (used by green.under). Every plant keeps its place and size for life, it only grows and withers."""
import numpy as np, film
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
SIS = [(9, 1., .02), (11, .86, .05), (12, 1.06, -.05), (15, .74, .03), (17, .93, -.02)]   # five sister seedlings, built anew for every picture: seed, how fast they grow, how much earlier they came up
# year -> share of the places that are taken
DENS = dict(fern=[(-179.6, 0), (-178.6, .25), (-176, .85), (-150, .8), (-90, .35), (200, .22), (1300, .26), (1860, .24), (1890, .12), (2021.8, .10), (2023.6, .36), (2030, .36)],
            lupine=[(-179.5, 0), (-178.2, .7), (-172, .75), (-150, .35), (-100, .12), (300, .12), (1300, .20), (1860, .20), (1890, .06), (2021.8, .05), (2023.6, .24), (2030, .24)],
            brush=[(-178.5, 0), (-174, .5), (-160, .75), (-120, .45), (-60, .10), (300, .10), (1300, .12), (1860, .10), (1880, .16), (2019.4, .14), (2019.8, .02), (2021.8, .03), (2023.8, .22), (2030, .22)],
            grass=[(-179.6, 0), (-178.5, .30), (-160, .25), (-60, .12), (300, .22), (1300, .42), (1860, .42), (1890, .16), (2021.8, .16), (2023.6, .40), (2030, .40)])
NAMES = ['brush_0', 'brush_1', 'brush_2', 'fern_0', 'fern_1', 'fern_2', 'grass_0', 'grass_1', 'grass_2', 'grass_3', 'lupine_0', 'lupine_1', 'lupine_2', 'sis_0', 'sis_1', 'sis_2', 'sis_3', 'sis_4']


def noise(x, y, s, seed):
    G = np.random.default_rng(seed).random((64, 64)); x, y = x / s + 32, y / s + 32; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); a = lambda p, q: G[(j + q) % 64, (i + p) % 64]; return (a(0, 0) * (1 - u) + a(1, 0) * u) * (1 - v) + (a(0, 1) * (1 - u) + a(1, 1) * u) * v


_P = None
def plants():
    global _P
    if _P is not None: return _P
    g = np.random.default_rng(77); L = []
    def grid(sp, r0, r1, kind, size, key, az=None):
        m = int(r1 / sp) + 1; x, y = [q.ravel() * 1. for q in np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1))]; n = len(x); x, y = (x + g.uniform(-.5, .5, n)) * sp, (y + g.uniform(-.5, .5, n)) * sp; r = np.hypot(x, y); a = np.degrees(np.arctan2(x, y)) % 360; ok = (r > r0) & (r < r1); u = g.random(n) * .55 + .45 * np.clip((noise(x, y, 5.5, key) - .5) * 1.6 + .5, 0, 1)
        if az: ok &= np.abs((a - az[0] + 180) % 360 - 180) < az[1] * np.minimum(1, 28 / np.maximum(r, 1)) ** .3
        L.append(np.stack([x, y, u, np.full(n, kind), size * g.uniform(.65, 1.25, n), g.uniform(0, 6.283, n), g.random(n), r, a, np.zeros(n)], 1)[ok])
    grid(1.15, .55, 44, 1, 1., 1); grid(.62, .16, 34, 2, .9, 2); grid(2.7, 1.3, 60, 0, 1., 3); grid(.50, .10, 34, 3, .85, 4)
    n0 = sum(len(q) for q in L); grid(.75, 30, 105, 3, 1.55, 5, (187, 40)); L[-1][:, 9] = 1              # the meadow on the south side, golden from June on
    # small sisters that never become trees
    n = 1500; r = .05 + 6.5 * g.random(n) ** .7; a = g.uniform(0, 6.283, n); L.append(np.stack([np.sin(a) * r, np.cos(a) * r, np.exp(g.uniform(np.log(.8), np.log(9), n)), np.full(n, 4.), g.uniform(.6, 1.05, n), g.uniform(0, 6.283, n), g.random(n), r, np.degrees(a), np.zeros(n)], 1))
    n = 70; r = .032 + .48 * g.random(n) ** .75; a = g.uniform(0, 6.283, n); L.append(np.stack([np.sin(a) * r, np.cos(a) * r, np.exp(g.uniform(np.log(.7), np.log(3), n)), np.full(n, 4.), g.uniform(.7, 1.1, n), g.uniform(0, 6.283, n), g.random(n), r, np.degrees(a), np.zeros(n)], 1))      # and those right beside it in the ash
    A = np.concatenate(L); _P = dict(x=A[:, 0], y=A[:, 1], u=A[:, 2], kind=A[:, 3].astype(int), size=A[:, 4], spin=A[:, 5], rnd=A[:, 6], r=A[:, 7], az=A[:, 8], mead=A[:, 9] > 0); p = _P
    cam = film.VIEW_AZ; w = np.abs((p['az'] - cam + 180) % 360 - 180); clear = (p['r'] < 5.5) & (w < np.where(p['kind'] <= 1, 34, 16) + 14 / np.maximum(p['r'], .3)) & (p['kind'] != 3) & ~((p['kind'] == 4) & (p['r'] > .06) & (w > 20)); side = np.where(w < 100, np.abs(p['r'] * np.sin(np.radians(w))), 9.); clear |= (p['kind'] == 1) & (p['r'] < 3.2) & (side < .80) | (p['kind'] == 2) & (p['r'] < 2.) & (side < .24) | (p['kind'] == 0) & (p['r'] < 3.2) & (side < .95)          # no frond hangs between the lens and the seedling
    along = p['r'] * np.cos(np.radians(w)); clear |= (p['kind'] == 4) & (p['r'] > .6) & (along > .2) & (side < .85 + .30 * along)          # an open lane between the lens and our tree, also for the sisters of its first twelve years
    _P = {k: v[~clear] for k, v in p.items()}; return _P


def state(year):
    """points: x, y, model, scale, spin, rnd"""
    P = plants(); K = P['kind']; s = np.zeros(len(K)); r = P['r']
    for j, n in enumerate(('brush', 'fern', 'lupine', 'grass')):
        q = (K == j) & ~P['mead']; d = np.array(DENS[n]); D = np.interp(year, d[:, 0], d[:, 1]) * np.ones(q.sum()); rr = r[q]
        if j < 2: D = D * (1 - smooth(1330, 1385, year) * ((rr > 10.5) & (rr < 23)))                         # room for camera and people
        import green_floor as FL; now = smooth(2021.8, 2023., year); fence = FL.outer_r(P['az'][q]); D = D * (1 - smooth(1868, 1903, year) * (1 - (smooth(15, 21, rr) * (1 - now) + now * smooth(fence + .3, fence + 2.6, rr)) * (.55 if j == 3 else 1.)))           # trodden bare once visitors come
        D = D * (1 + (1.1 if j != 3 else .5) * now * (1 - smooth(27, 38, rr)))                               # green right behind the fence, where the last picture looks
        D = D * (1 - now * ((rr < FL.outer_r(P['az'][q]) + .5) | (np.abs((P['az'][q] - 184.5 + 180) % 360 - 180) < 34) & (rr < 60)))       # not on the visitors' path, and the meadow has its own grass
        D = np.where(rr < film.radius(0., film.age(year)) + (.25 if j != 0 else .8), 0, D); s[q] = np.clip((D - P['u'][q]) / .10, 0, 1) ** .6 * P['size'][q]
    q = P['mead']; s[q] = np.where(P['u'][q] < .80, P['size'][q], 0) * smooth(1250, 1500, year) * (1 - smooth(2021.8, 2023.4, year) * (np.abs((P['az'][q] - 182.5 + 180) % 360 - 180) < 34) * (P['r'][q] < 77))          # from 2022 on the dense fresh meadow of green_floor stands there
    q = K == 4; a = film.age(year); s[q] = P['size'][q] * ((a > .02) & (a < 12)) * (lambda u: np.clip((u - a) / np.interp(u, [0, 3, 6, 12], [.35, .5, 1.7, 2.6]), 0, 1) ** .6)(np.where(P['u'][q] > 4, 4 + (P['u'][q] - 4) * 1.54, P['u'][q]))          # the tall ones give up one after the other until the twelfth year, not all in the ninth
    M = np.select([K == 0, K == 1, K == 2, K == 3], [(P['rnd'] * 3).astype(int), 3 + (P['rnd'] * 3).astype(int), 10 + (P['rnd'] * 3).astype(int), 6 + (P['rnd'] * 4).astype(int)], 13); M[q] = 13 + (P['rnd'][q] * 5).astype(int)
    k = s > .03; return dict(x=P['x'][k], y=P['y'][k], model=M[k], scale=s[k], spin=P['spin'][k], rnd=P['rnd'][k], mead=P['mead'][k])


def models():
    """the hidden collection with the plants"""
    import bpy, green_bpy as B, green_plants as Q, green_mesh as G
    import green_seedling as Y
    c = bpy.data.collections.get('green_u_under')
    if c: return c
    c = B.coll('green_u_under', hide=True)
    for k, n in (('brush', 3), ('fern', 3), ('grass', 4), ('lupine', 3)):
        for j in range(n): nm = f'green_un_{k}_{j}'; B.obj(nm, B.mesh(nm, getattr(Q, k)(j + 1), B.leaf_mat(k)), c)
    for j in range(len(SIS)): nm = f'green_un_sis_{j}'; B.obj(nm, B.mesh(nm, dict(v=np.zeros((3, 3)), f=np.array([[0, 1, 2]]), c=np.zeros((3, 4))), smooth=True, mats=[Y.mat(), B.leaf_mat('sequoia')], mi=np.zeros(1)), c)
    return c


_S = {}
def sisters(a):
    """the five sister seedlings at this very age"""
    import bpy, green_bpy as B, green_mesh as G, green_seedling as Y
    from green_hero import Hero
    if not _S: _S['sp'] = [G.sequoia_spray(j + 21, detail=0) for j in range(3)]; _S['h'] = [Hero(seed=k[0]) for k in SIS]
    for j, (h, (seed, f, early)) in enumerate(zip(_S['h'], SIS)):
        b = a * f + early * min(1., a / .2); one = [Y.stem(b, seed, 10, 40), h.needles(b)]; two = []; one = [k for k in one if k is not None]
        if b > .55:
            st = h.state(b); q = st.get('spray')
            if len(st['wood'][0]['v']): (one if b < 2.6 else two).append(Y.shift(Y.tender(G.join(st['wood']), b), b, seed) if b < 2.6 else G.join(st['wood']))
            if q is not None and b > 2: R = G.rot_to(q['dir'], q['spin']); two += [G.place(_S['sp'][i], q['pos'][q['idx'] % 3 == i], R[q['idx'] % 3 == i], q['scl'][q['idx'] % 3 == i] * float(smooth(1.9, 2.8, b))) for i in range(3)]
        n1 = sum(len(k['f']) for k in one); m = G.join(one + ([Y.shift(G.join(two), b, seed)] if two else [])); mi = (np.arange(len(m['f'])) >= n1) * 1; nm = f'green_un_sis_{j}'; B.renew(bpy.data.objects[nm], B.mesh(nm, m, smooth=True, mi=mi))


def put(year, height, dry=True, t=None):
    import bpy, green_bpy as B
    F = state(year); c = models(); a = film.age(year)
    if t is not None and 12.8 < t < 18.2: F['scale'] = F['scale'] * float(1 - .97 * smooth(13.0, 13.9, t) * (1 - smooth(16.3, 18.1, t)))          # the fire of 699 takes the ferns and tufts, they come back between the later fires
    if .02 < a < 12: sisters(a)
    import green_floor; green_floor.put(year, height)
    C = bpy.data.collections.get('green_low') or B.coll('green_low'); w = F['spin'] / 2; z = height(F['x'], F['y']); n = len(z); sis = F['model'] >= 13; lean = np.where(sis, .16, .05)
    if t is not None and t < 3.95:                                              # the lead's bed of fine ash around the seed, until the snow lies on it
        import seed_film; r = np.hypot(F['x'], F['y']); z = z + (seed_film.ground_z(F['x'], F['y']) - .010 * np.clip((r - .10) / .07, 0, 1) ** 2) * (r < .17) * (1 - smooth(3.6, 3.95, t))
    q = np.stack([np.cos(w), lean * (F['rnd'] - .5), lean * ((F['rnd'] * 7) % 1 - .5), np.sin(w)], 1); B.points('green_low', C, c, np.stack([F['x'], F['y'], z - np.where(sis, 0., .004 * F['scale'])], 1), q / np.linalg.norm(q, axis=1)[:, None], F['scale'], F['model'], (F['rnd'] - .5) * 1.2 + F['mead'] * .5, F['mead'] * .55 * dry); return n
