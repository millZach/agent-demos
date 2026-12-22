"""Town: street furniture on the terraces, the market at the foot of the grand stair, and the docks."""
from town_house import *
RS = lambda k: L.R0 + L.RW * k
_TR = None
def clear(x, y, rad=1.1):
    """No tree trunk within rad of this spot."""
    global _TR
    if _TR is None: T = L.trees(); _TR = np.c_[T['x'], T['y']]
    return float(np.min(np.hypot(_TR[:, 0] - x, _TR[:, 1] - y))) > rad
def open_at(k, a, half=.8, stair=.35, canal=.5):
    """Is the terrace edge free here: not at a stair, the canal, the lake or the rim? half = half length of the thing."""
    r = RS(k) + 15.7; x, y = L.from_polar(r, a)
    if k == 6 and -108 < a < -82.5: return bool(L.river(x, y) > L.river_width(r) / 2 + half + canal and abs(L.adiff(a, L.GRAND_STAIR)) * math.pi / 180 * r > half + 5.2)      # the quay over the lake is level right up to its wall
    return bool(L.in_town(a) > .93 and min(abs(L.adiff(a, s)) * math.pi / 180 * r - w / 2 for s, w in L.STAIRS) > half + stair and L.river(x, y) > L.river_width(r) / 2 + half + canal and L.edge(x, y) > 11 and L.lake(x, y) > 4.5 and np.hypot(x - L.TEMPLE[0], y - L.TEMPLE[1]) > 58)
def street(S):
    P, W, cl = S.P, S.W, S.cloth; P.frame(0, (0, 0, 0)); rg = np.random.default_rng(41); near = lambda x, y, z: float(W.near((x, y, z))[0]); H = L.houses()
    def at(k, t, a): x, y = L.from_polar(RS(k) + t, a); return float(x), float(y), L.Z0 - L.DZ * k
    def put(name, k, t, a, turn_=0.0, **q): x, y, z = at(k, t, a); clear(x, y, .8) and P(name, (x, y, z), math.radians(a) + turn_, **q)      # turn 0: front looks out over the edge; pi: looks at the houses
    def light(name, p, rz=0.0, sc=1.0): P(name, p, rz, sc=sc, group='swing')
    def rope(p, q, sag, n=12, r=.011): t = np.linspace(0, 1, n); G = np.asarray(p)[None] * (1 - t[:, None]) + np.asarray(q)[None] * t[:, None]; G[:, 2] -= 4 * sag * t * (1 - t); S.far.frame(); S.far.tube(G, r, STRAW, c3('5f5138'), 5, False); return G
    def string(k, a, n=6, kinds=('lampw', 'lampr')):
        """Paper lanterns on a rope over the street, between two bamboo poles."""
        x0, y0, z = at(k, 10.55, a); x1, y1, _ = at(k, 15.45, a + rg.normal(0, .15)); d = near(x0, y0, z + 3)
        if d > 170 or not clear(x0, y0, 1.0) or not clear(x1, y1, 1.0): return
        P('pole', (x0, y0, z), rg.uniform(0, 6), sc=(1, 1, .92)); P('pole', (x1, y1, z), rg.uniform(0, 6), sc=(1, 1, .95)); G = rope((x0, y0, z + 4.25), (x1, y1, z + 4.4), .32, 25)
        for i in range(n): q = G[int((i + 1) * 24 / (n + 1))]; light(kinds[i % len(kinds)], q, rg.uniform(0, 3), rg.uniform(.9, 1.05))
    def banner(k, t, a, col=None, ex=None, l=3.0):
        x, y, z = at(k, t, a)
        if not clear(x, y, 1.0): return
        P('pole', (x, y, z), rg.uniform(0, 6), sc=(.9, .9, 1.0)); d = near(x, y, z + 3); c = np.array(CLOTHS[rg.choice([1, 2, 2, 3, 5, 4, 6])]) * rg.uniform(.95, 1.3) if col is None else np.array(CLOTHS[col]) * 1.15; q = math.radians(a) + math.pi; u = np.array([math.cos(q), math.sin(q), 0]); p = np.array([x, y, z + 4.62]); S.far.frame(); S.far.tube([p + (0, 0, .03) - u * .06, p + (0, 0, .03) + u * .64], .012, BAMBOO, BAM, 5); cl.flag((0.0, np.zeros(3)), p + u * .05, q, l, .56, c, (rg.integers(1, 4) if c.max() < .5 else rg.choice([0, 1])) if ex is None else ex, 0 if d < 28 else 1 if d < 90 else 2)
    def washing(k, t, a):
        x, y, z = at(k, t, a); clear(x, y, 1.6) and (P('rackp', (x, y, z), math.radians(a)), wash(cl, (math.radians(a), np.array([x, y, z])), 0, -1.35, 1.35, 2.04, rg, 1 if near(x, y, z) < 90 else 2))
    # ---- railings
    ST = ['rails', 'railw:0', 'rails', 'railw:1', 'railw:1', 'rails', 'railw:0']
    for k in range(L.RN):
        r = RS(k) + 15.72; da = math.degrees(1.6 / r); A = np.arange(-206, 26, da); A = np.array([a for a in A if open_at(k, a, .8)]); xy = np.array([at(k, 15.72, a) for a in A]); f = rg.uniform(.35, .7, len(A)); P(ST[k], xy, np.radians(A), sc=(1, 1.004, 1), tint=(1 if k % 2 else 2 if k != 4 else 6) + f)
    # ---- lantern posts, stone lanterns beside the stairs
    for k in range(L.RN):
        for a in np.arange(-203, 24, math.degrees(11.5 / RS(k))):
            if open_at(k, a, .5) and not (k == 4 and -112 < a < -79): put(f'andon:{k % 2}', k, 15.3, a, math.pi)
        for s, w in L.STAIRS:
            for sd in (-1, 1):
                a = s + sd * math.degrees((w / 2 + .65) / RS(k + 1)); x, y, z = at(k, 15.0, a)
                if L.in_town(a) > .95 and L.lake(x, y) > 5 and L.edge(x, y) > 12 and clear(x, y, .7) and L.river(x, y) > L.river_width(RS(k)) / 2 + 1: P('toro' if w > 5 or k % 2 else 'andon:1', (x, y, z), math.radians(a))
    # ---- everything else along the edge
    for k in range(L.RN):
        r = RS(k) + 15; a = -204.0
        while a < 24:
            a += math.degrees(rg.uniform(3.2, 7.5) / r); q = rg.random(); x, y, z = at(k, 15.0, a)
            if (k == 4 and -113 < a < -78) or not open_at(k, a, 1.4) or near(x, y, z) > 240: continue
            if q < .20: put('bench_:1', k, 14.95, a, math.pi + rg.normal(0, .06))
            elif q < .36: put(f'cart:{rg.integers(4)}', k, 14.75, a, math.pi / 2 * rg.choice([-1, 1]) + rg.normal(0, .06))
            elif q < .50: put(f'pots:{rg.integers(4)}', k, 15.2, a, math.pi)
            elif q < .60: washing(k, 15.1, a)
            elif q < .72: banner(k, 15.45, a)
            elif q < .80: put(f'crate:{rg.integers(4)}', k, 15.1, a, rg.uniform(0, 6))
            elif q < .88: put('komo', k, 15.05, a, math.pi)
            else: put('firetub', k, 15.1, a)
    # ---- strings of lanterns, at the gaps between houses
    K, _ = L.terrace(H['x'], H['y']); _, Ah = L.polar(H['x'], H['y'])
    for k in range(L.RN):
        i = np.where(K == k)[0]; i = i[np.argsort(Ah[i])]
        for j, (p, q) in enumerate(zip(i[:-1], i[1:])):
            r = RS(k) + 5.4; wa, wb = (math.degrees(H['w'][n] / 2 / r) for n in (p, q)); g = (Ah[p] + wa + Ah[q] - wb) / 2
            if Ah[q] - Ah[p] < wa + wb + 1.2 and ((k == 4 and -113 < g < -84) or (j + 2 * k) % 5 == 0) and open_at(k, g, .3): string(k, g, 6 + (k + j) % 2, ('lampw', 'lampr') if (j + k) % 3 else ('lampw',))
            x, y, z = at(k, 5.4, g)                                         # close the gap with a plank door
            if Ah[q] - Ah[p] < wa + wb + 1.0 and near(x, y, z) < 130: r2 = RS(k) + 9.0; w_ = math.radians(Ah[q] - wb - Ah[p] - wa) * r2 + .1; X = at(k, 9.0, g); P('gate', X, math.radians(g), sc=(1, max(w_, .4) / 1.0, 1.05), tint=2.5)
    # ---- the stretch the street shot walks along
    k = 4
    for name, t, a, tn in (('pots:0', 15.2, -86.6, math.pi), ('andon:0', 15.3, -88.6, math.pi), ('bench_:1', 14.95, -91.6, math.pi), ('pots:3', 15.2, -92.7, math.pi), ('cart:1', 14.85, -96.9, -math.pi / 2 + .04), ('andon:0', 15.3, -94.4, math.pi), ('komo', 15.0, -99.2, math.pi), ('andon:0', 15.3, -100.6, math.pi), ('bench_:1', 14.95, -102.9, math.pi), ('pots:1', 15.2, -103.9, math.pi), ('firetub', 15.05, -105.2, 0), ('andon:0', 15.3, -106.6, math.pi), ('crate:1', 15.0, -84.6, 1.0), ('crate:3', 15.0, -107.4, 1.0),
                            ('counter:umbrella:0', 10.5, -92.75, 0), ('counter:pottery:1', 10.45, -98.0, 0), ('crate:1', 10.45, -96.95, .4), ('counter:veg:0', 10.45, -102.6, 0), ('crate:2', 10.4, -88.95, .2)): put(name, k, t, a, tn)
    for a, c, e in ((-90.3, 1, 1), (-97.9, 3, 1), (-101.8, 5, 3), (-104.4, 2, 2), (-107.0, 1, 1)): banner(k, 15.45, a, c, e)
    # ---- the quay above the lake: a row of stalls against the terrace wall, goods waiting for the boats, nets drying
    KN = ['fish', 'veg', 'pottery', 'sweets', 'tea', 'cloth', 'hats', 'umbrella']; n = 0; done = []; k = 6
    for i, a in enumerate(np.arange(-88.6, -98.2, -1.18)): x, y, z = at(k, 5.2 + .3 * math.sin(i * 2.1), a); clear(x, y, 1.7) and P(f'stall:{KN[(i * 3) % 8]}:{(2, 3, 1, 5, 3, 4)[i % 6]}', (x, y, z), math.radians(a) + rg.normal(0, .03))
    for i, a in enumerate(np.arange(-87.6, -99.5, -1.05)): nm, t = [('bales', 14.2), ('komo', 14.6), ('cart:1', 13.9), ('net_', 14.0), ('crate:1', 14.6), ('fishrack:0', 14.2), ('bench_:1', 14.8), ('cart:2', 13.9), ('crate:0', 14.4), ('firetub', 14.8)][i % 10]; put(nm, k, t, a, math.pi / 2 if nm[:4] == 'cart' else rg.normal(0, .08) + (math.pi if nm[:5] == 'bench' else 0))
    for a, c in ((-89.4, 2), (-92.6, 1), (-95.9, 5), (-98.8, 3)): banner(k, 15.3, a, c, 1)
    for a in (-90.2, -93.9, -97.4): string(k, a, 7)
    # ---- market by the lake at the foot of the grand stair
    for r, tn, off in ((191.2, 0.0, 0), (197.6, math.pi, .55)):
        for a in np.arange(-78.2 + off, -59, 1.13):
            x, y = L.from_polar(r, a); q = [L.from_polar(r + u, a + v) for u in (-1.2, 1.4) for v in (-.45, .45)]
            if min(float(L.lake(*p)) for p in q) < 3.2 or not clear(x, y, 2.0) or np.min(np.hypot(H['x'] - x, H['y'] - y) - H['w'] * .62) < 1.2 or any(math.hypot(x - u, y - v) < 3.0 for u, v in done): continue
            z = min(float(gnd(*p)) for p in q); done.append((x, y)); kd = KN[n % 8]; P(f'stall:{kd}:{(1, 2, 3, 5, 4)[n % 5]}', (x, y, z + .02), math.radians(a) + tn + rg.normal(0, .04)); n += 1
            if rg.random() < .5: c = L.from_polar(r - 1.6 * (1 if tn == 0 else -1), a + .55); P(f'crate:{rg.integers(4)}', (*map(float, c), float(gnd(*c))), rg.uniform(0, 6))
    S.stalls = n
def docks(S):
    P, rg = S.P, np.random.default_rng(9)
    for i, (x, y, a, l) in enumerate(L.DOCKS):
        c = np.array([x, y, 0.0]); d = float(S.W.near((x + math.cos(a) * l / 2, y + math.sin(a) * l / 2, 9))[0]); m = S.near if d < 60 else S.far; m.frame(a, c); P.frame(a, c); Z = L.DOCK_Z; s = -2.2; wd = 1.02
        while s < l:
            w = rg.uniform(.17, .24); e = rg.normal(0, .035, 2); col = np.array(c3('8c8072')) * rg.uniform(.72, 1.18) * ((1, 1, 1) if rg.random() < .8 else (1.05, .93, .8)); R = rot(rg.normal(0, .008), rg.normal(0, .010), rg.normal(0, .006))
            if rg.random() > .025: m.raw((s + w / 2, (e[0] + e[1]) / 2, Z - .025 + rg.normal(0, .004)), (w / 2 - .006, wd + (e[0] - e[1]) / 2, .025), WOOD, col, R=R); 
            s += w
        [m.box(-2.2, l - .1, q - .06, q + .06, Z - .21, Z - .05, WOOD, c3('5f5548')) for q in (-.75, 0, .75)]; S_ = np.arange(1.2, l, 2.9); top = {}
        for q in S_: P('dpost', [(q, -wd - .06, Z + rg.uniform(-.05, .12)), (q, wd + .06, Z + rg.uniform(-.05, .12))], rg.uniform(0, 6, 2)); m.box(q - .06, q + .06, -wd - .1, wd + .1, Z - .36, Z - .21, WOOD, c3('5a5044')); m.beam((q, -wd - .04, Z - .45), (q, wd + .04, Z - 1.3), .05, .11, WOOD, c3('554c40'))
        for q0, q1 in zip(S_[:-1], S_[1:]):          # mooring rope slung between the posts on one side
            if (i % 2 == 0) or rg.random() < .5: t = np.linspace(0, 1, 12); m.tube(np.c_[q0 + (q1 - q0) * t, np.full(12, (wd + .06) * (1 if i % 2 else -1)), Z + .36 - .9 * t * (1 - t)], .017, STRAW, ROPE, 6, False)
        P('andon:0', (l - .5, -wd + .2, Z), 0); P('andon:0', (1.2, wd - .2, Z), 0); P('bollard', (l - .35, wd - .22, Z)); P('coil', (l - 1.0, wd - .42, Z), 1.0); P('bollard', (l * .5, wd - .2, Z)); sd = -1
        for q, name, off in ((l * .30, 'crab', .55), (l * .30 + .7, 'crab', .6), (l * .33 + .3, 'crate:1', .52), (l * .62, 'tub', .62), (l * .66, 'crate:3', .55), (l * .74, 'coil', .6), (l * .45, 'crate:0', .6)):
            if rg.random() < .85: P(name, (q, sd * off if rg.random() < .7 else -sd * off, Z), rg.uniform(0, 6))
        q = l * .30 + .35; P('crab', (q, sd * .57, Z + .27), 1.3)
        x_, y_ = x - math.cos(a) * 4.6 - math.sin(a) * 3.4, y - math.sin(a) * 4.6 + math.cos(a) * 3.4
        if L.lake(x_, y_) > 2.5 and clear(x_, y_, 1.5): P.frame(0, (0, 0, 0)); P('net_' if i % 2 else 'fishrack:0', (x_, y_, float(gnd(x_, y_))), a + .3)
    P.frame(0, (0, 0, 0))
