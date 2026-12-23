"""World 1 helper: the things that fill streets, roofs and squares, in metres."""
from w1_land import *

def altana(seed, P):
    """Timber terrace on posts above a roof, with washing, pots and somebody up there."""
    rng = np.random.default_rng(seed); g = Geo(seed); w, d = rng.uniform(3.6, 5.2), rng.uniform(2.8, 3.6)
    for x in np.arange(-w / 2, w / 2 + .01, w / 3):
        for y in (-d / 2, d / 2): g.add(box(x - .07, x + .07, y - .07, y + .07, -3.4, 1.0), 'wood')
    for y in np.arange(-d / 2, d / 2 - .1, .24): g.add(box(-w / 2 - .15, w / 2 + .15, y, y + .2, -.1, 0), 'wood')
    rail(g, [[-w / 2, -d / 2, 0], [w / 2, -d / 2, 0], [w / 2, d / 2, 0], [-w / 2, d / 2, 0], [-w / 2, -d / 2, 0]], 1.0, 'wood', .4, .03)
    if seed % 3:
        for y in (-d * .3, d * .2): [g.add(rod([x, y, 0], [x, y, 2.1], .05, 4), 'wood') for x in (-w / 2 + .1, w / 2 - .1)]; laundry(g, [-w / 2 + .1, y, 2.05], [w / 2 - .1, y, 2.05], rng)
    else:
        for x in (-w / 2, w / 2): [g.add(rod([x, y, 0], [x, y, 2.3], .06, 4), 'wood') for y in (-d / 2, d / 2)]
        g.add(grid(np.stack([*np.meshgrid(np.linspace(-w / 2, w / 2, 9), np.linspace(-d / 2, d / 2, 4))] + [2.3 - .12 * np.sin(np.linspace(0, math.pi, 9))[None] * np.ones((4, 1))], -1)), 'cloth')
    for _ in range(4): q = np.array([rng.uniform(-.45, .45) * w, rng.choice([-.4, .4]) * d, 0]); g.add(lathe([(.16, 0), (.24, .4), (.2, .42)], 7), 'tile', t=q); leaves(g, q + [0, 0, .7], (.3, .3, .35), 24, .16, str(rng.choice(['leaf', 'bloom', 'leaf'])), rng)
    g.put(P[seed % len(P)], rotz(rng.uniform(0, 6)), [rng.uniform(-.3, .3) * w, 0, 0]); return g
def stepwall(seed, H, w=6.0):
    """Six metres of the wall where the terrace steps down: an arched shop or store under a balustrade. Top at z=0, front to +y."""
    rng = np.random.default_rng(seed); f = Geo(seed); ah = min(H - .9, 3.5); aw = min(3.6, ah * 1.15); L, Rr = outline('round', aw, ah, 9); f.add(hole_wall(-w / 2, w / 2, 0, H, L, Rr), 'stone', rnd=.5); f.add(reveal(L, Rr, 0, 1.5), 'trim'); f.add(pane(L, Rr, 1.5), 'glass' if rng.random() < .55 else 'dark', rnd=.93); f.add(trim(L, Rr, [(0, 0), (0, -.1), (.22, -.15), (.3, -.08), (.32, 0)]), 'trim')
    for x in (-w / 2, w / 2): f.add(cbox(x - .4, x + .4, -.32, .1, -1.5, H - .25, .05), 'trim')
    f.add(mould(rect(w + .01, 1.0), [(0, H - .5), (.1, H - .45), (.15, H - .3), (.4, H - .12), (.42, H), (-.5, H + .02)]), 'trim', t=[0, .5, 0]); balustrade(f, [-w / 2, .1, H], [w / 2, .1, H], 1.05)
    k = seed % 4
    if k < 2 and ah > 2.3: awning(f, 0, ah - .3, aw * 1.15, 1.9, rng)
    if k == 2: [leaves(f, [rng.uniform(-w / 2, w / 2), -.15, H - rng.uniform(0, 1.6)], (.9, .25, .9), 90, .2, str(rng.choice(['leaf', 'leafd', 'bloom'], p=[.5, .25, .25])), rng) for _ in range(5)]
    if k == 3: f.put(lamp(), None, [w / 2 - .1, .1, H + .9])
    for _ in range(3): crate(f, rng, rng.uniform(.4, .7), rng.uniform(-w / 2 + .6, w / 2 - .6), -rng.uniform(.5, 1.0))
    g = Geo(seed); g.put(f, rotz(math.pi), [0, .25, -H]); return g
def monument(seed):
    """Honour column with a bronze figure, stepped base, 24 m."""
    g = Geo(seed)
    for k in range(4): r = 4.6 - .55 * k; g.add(prism(ngon(8, r, math.pi / 8), -.5, .28 * (k + 1), ngon(8, r - .03, math.pi / 8)), 'trim')
    g.add(cbox(-1.5, 1.5, -1.5, 1.5, 1.1, 3.6, .06), 'stone', rnd=.5); g.add(mould(rect(3, 3), [(0, 3.2), (.1, 3.3), (.3, 3.6), (.3, 3.8), (-1.2, 3.85)]), 'trim'); [g.add(mould(rect(3, 3), [(.25, 1.1), (.25, 1.3), (0, 1.5)]), 'trim')]; g.put(column(14, .85, n=20), None, [0, 0, 3.8])
    for q in np.linspace(5.6, 15.6, 60): a = q * 3.1; g.add(ball(.16, 5, 3), 'trim', t=[.8 * math.cos(a), .8 * math.sin(a), q])
    g.put(statue(seed, True, 'brass'), np.eye(3) * 4.6, [0, 0, 17.8]); [g.put(statue(seed + 3 + k, False), rotz(k * TAU / 4) @ np.eye(3) * 2.1, [2.3 * math.sin(k * TAU / 4), -2.3 * math.cos(k * TAU / 4), 1.1]) for k in range(4)]; return g
def parterre(seed):
    """Garden 40 x 36 m, four plans: clipped hedges round a long pool, an orchard, lawns with crossing walks, a water garden."""
    rng = np.random.default_rng(seed); g = Geo(seed); w, d = 40, 36; g.add(prism(rect(w, d), -2, .05), 'gravel'); g.add(mould(rect(w, d), [(0, -1), (0, .5), (-.5, .55), (-.5, 0)]), 'trim'); kind = seed % 4
    def lawn(x0, x1, y0, y1, n=1.0): g.add(prism(np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]), 0, .16), 'lawn', rnd=.5); m = int((x1 - x0) * (y1 - y0) * 2.2 * n); p = np.c_[rng.uniform(x0, x1, m), rng.uniform(y0, y1, m), np.full(m, .18)]; a = rng.normal(size=(m, 3)); a[:, 2] = np.abs(a[:, 2]) + .4; a *= .2 / np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, [0, 0, 1.0]) * .9; g.add((np.stack([p - b, p + b, p + a], 1).reshape(-1, 3), [np.arange(3 * m).reshape(-1, 3)]), 'leaf', rnd='each')
    if kind == 2:      # orchard on grass, with a pergola walk down the middle
        for sy in (-1, 1): lawn(-18.5, 18.5, *sorted((sy * 2.6, sy * 16.6))); [g.put(tree(['olive', 'plane'][(i + j) % 5 == 0], seed * 30 + i * 4 + j), rotz(rng.uniform(0, 6)) * rng.uniform(.62, .85), [x + rng.uniform(-.4, .4), sy * y, 0]) for i, x in enumerate(np.linspace(-16, 16, 7)) for j, y in enumerate((5.2, 9.8, 14.2))]
        for x in np.arange(-18, 18.1, 3.0): [g.add(box(x - .09, x + .09, y - .09, y + .09, 0, 2.7), 'wood') for y in (-1.7, 1.7)]; g.add(box(x - .08, x + .08, -2.2, 2.2, 2.7, 2.86), 'wood')
        [g.add(box(-18.6, 18.6, y - .06, y + .06, 2.86, 2.98), 'wood') for y in (-1.7, -.6, .6, 1.7)]; [leaves(g, [x, rng.uniform(-.6, .6), 3.05], (1.7, 1.6, .28), 110, .22, str(rng.choice(['leaf', 'leaf', 'bloom'])), rng) for x in np.arange(-17, 17.5, 2.4)]; return g
    if kind == 3:      # lawns, crossing walks and a round basin
        for sx in (-1, 1):
            for sy in (-1, 1): lawn(*sorted((sx * 2.2, sx * 18.4)), *sorted((sy * 2.0, sy * 16.4)), .8); [g.put(tree(k, seed * 40 + j + 3 * sx + sy + 9), rotz(j) * s, [sx * x, sy * y, 0]) for j, (k, x, y, s) in enumerate((('palm', 5, 5, .9), ('plane', 13, 11.5, .85), ('cypress', 17, 4, .75), ('cypress', 4, 15, .8)))]; [leaves(g, [sx * x, sy * 2.5, .35], (1.6, .35, .3), 90, .2, 'bloom', rng) for x in (6, 10, 14)]
        g.add(prism(ngon(40, 7.4), 0, .2), 'mosaic'); g.put(fountain(seed), np.eye(3) * 1.5, [0, 0, .2]); return g
    if kind == 0:      # water garden: four sunk basins with planting between
        for sx in (-1, 1):
            for sy in (-1, 1): c = [sx * 9.6, sy * 8.8, 0]; g.add(mould(rect(14, 12), [(0, 0), (0, .42), (-.5, .45), (-.5, .1)]), 'trim', t=c); g.add(prism(rect(13.1, 11.1), 0, .28), 'pool', t=c); [leaves(g, [c[0] + rng.uniform(-5.5, 5.5), c[1] + rng.uniform(-4.5, 4.5), .32], (1.1, 1.0, .05), 34, .34, 'leaf', rng, 3.0) for _ in range(7)]; g.put(statue(seed + sx + 2 * sy + 4), np.eye(3) * 2.6, c); [g.put(tree('palm' if k % 2 else 'cypress', seed + k + 5), np.eye(3) * .75, [sx * (18.6 - k * 8.2), sy * 16.6, 0]) for k in range(3)]
        g.put(fountain(seed), np.eye(3) * .9, [0, 0, .1]); [leaves(g, [x, y, .5], (1.5, .5, .5), 120, .2, str(rng.choice(['bloom', 'leafd'])), rng) for x in (-15, -9, -4, 4, 9, 15) for y in (-1.5, 1.5)]; return g
    def hedge(P, r=.42, h=.85):
        P = np.asarray(P, float); n = len(P) * 1; g.add(tube(np.c_[P, np.full(n, h * .45)], r * 1.15, 6, caps=True, flat=None), 'leafd', rnd='each'); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = int(L[-1] / .35); q = np.linspace(0, L[-1], m); c = np.c_[np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1]), np.full(m, h * .5)]
        e = rng.normal(size=(m * 12, 3)); e /= np.linalg.norm(e, axis=1)[:, None]; e[:, 2] = np.abs(e[:, 2]) * 1.0; p = np.repeat(c, 12, 0) + e * [r, r, h * .55]; a = np.cross(e, rng.normal(size=e.shape)); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(e, a); s = .16; g.add((np.stack([p - a * s, p - b * s, p + a * s, p + b * s], 1).reshape(-1, 3), [np.arange(4 * len(p)).reshape(-1, 4)]), 'leaf' if seed % 2 else 'leafd', rnd='each')
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = np.array([sx * 11.2, sy * 10.2]); a = np.linspace(0, TAU, 25); hedge(c + np.c_[np.cos(a), np.sin(a)] * 3.4); hedge(c + np.array([[-7, -6], [7, -6], [7, 6], [-7, 6], [-7, -6.0]])); [hedge(c + np.array([[3.9 * math.cos(q), 3.9 * math.sin(q)], [6.6 * math.cos(q) * 1.25, 6.6 * math.sin(q)]])) for q in np.arange(4) * TAU / 4 + TAU / 8]; g.put(tree('olive', seed * 4 + sx + 2 * sy + 5), np.eye(3) * .9, [*c, 0])
            [leaves(g, [*(c + [5.3 * math.cos(q), 4.3 * math.sin(q)]), .3], (1.1, .9, .25), 80, .2, 'bloom', rng) for q in np.arange(4) * TAU / 4]; [g.put(tree('cypress', k + 3), np.eye(3) * .8, [sx * (19 - k * 5.6), sy * 17.0, 0]) for k in range(3)]
    g.add(mould(rect(5, 27), [(0, 0), (0, .5), (-.45, .52), (-.45, .1)]), 'trim'); g.add(prism(rect(4.2, 26.2), 0, .36), 'pool'); g.put(fountain(seed), np.eye(3) * .8, [0, 0, .1]); return g
def festoon(seed, L=24.0):
    """Two poles and a sagging line of small pennants."""
    rng = np.random.default_rng(seed); g = Geo(seed); t = np.linspace(0, 1, 26); z = 6.2 - 1.5 * 4 * t * (1 - t); x = (t - .5) * L; [(g.add(tube([[s * L / 2, 0, 0], [s * L / 2, 0, 6.5]], [.09, .06], 5), 'wood'), g.add(ball(.16, 6, 4), 'brass', t=[s * L / 2, 0, 6.6])) for s in (-1, 1)]; g.add(tube(np.c_[x, 0 * x, z], .02, 3), 'iron')
    for k in range(1, 25): q = rng.uniform(-.25, .25); g.add((np.array([[x[k] - .24, 0, z[k]], [x[k] + .24, 0, z[k]], [x[k], q, z[k] - .72]]), [np.array([[0, 1, 2]])]), 'cloth')
    return g
def cradle(seed, P, w=9.0):
    """Keepers' balcony on the clock's bezel: level floor, dial behind it at +y, curved brass brackets below."""
    rng = np.random.default_rng(seed); g = Geo(seed); d = 4.2; [g.add(box(-w / 2, w / 2, -d + i * .6, -d + .5 + i * .6, -.22, 0), 'straw') for i in range(8)]; g.add(tube([[-w / 2, 1.2, -.2], [-w / 2, -d, -.2], [w / 2, -d, -.2], [w / 2, 1.2, -.2]], .26, 6), 'polish'); pz = [[-w / 2, .8, 0], [-w / 2, -d, 0], [w / 2, -d, 0], [w / 2, .8, 0]]; [g.add(tube(np.array(pz) + [0, 0, z], r, 6), 'polish') for z, r in ((1.7, .13), (.9, .07))]; a = np.r_[[np.array([x, -d, 0]) for x in np.linspace(-w / 2, w / 2, 9)], [np.array([s * w / 2, y, 0]) for s in (-1, 1) for y in (-2.6, -1.0)]]; g.many(Geo().add(lathe([(.09, 0), (.14, .6), (.07, .9), (.1, 1.7)], 6), 'polish'), a)
    for x in (-w * .38, w * .38): q = np.linspace(0, math.pi / 2, 8); g.add(tube(np.c_[np.full(8, x), -d * .9 * np.cos(q) + .6, -.2 - 3.6 * np.sin(q)], np.linspace(.2, .42, 8), 6), 'ckbrass')
    for k in range(3): g.put(P[int(rng.integers(len(P)))], rotz(math.pi + rng.uniform(-.8, .8)) * 1.65, [(k - 1) * w * .28 + rng.uniform(-.5, .5), -1.5 - .9 * (k % 2), 0], rshift=rng.random())
    g.add(lathe([(.4, 0), (.55, .9), (.5, .9), (.36, .1)], 10), 'iron', t=[w * .42, -3.2, 0]); g.add(rod([-w * .25, -1.4, 1.2], [-w * .12, 2.4, 4.8], .07, 5), 'wood'); g.add(cbox(-w * .12 - .5, -w * .12 + .5, 2.2, 2.6, 4.6, 5.0, .08), 'straw'); g.add(lathe([(.1, 2.9), (.34, 3.5), (.34, 3.7), (.05, 4.2)], 7), 'glow', t=[-w / 2, -d, 0]); g.add(rod([-w / 2, -d, 1.6], [-w / 2, -d, 3.0], .07, 5), 'polish'); return g
