"""World 1 helper: people who read as people from above, and the life on the roofs nearest the camera in the opening frame, in metres."""
from w1_extra import *

def figure(seed, pose='walk'):
    """A person made to be read from above: broad shoulders, a clear head, a long step, arms that swing."""
    rng = np.random.default_rng(900 + seed); g = Geo(seed); r1, r2, sk = rng.random(3); st = .34 if pose == 'walk' else .04; lean = -.06 if pose == 'walk' else 0.0; flat_ = np.diag([1.0, .66, 1.0]); gown = pose != 'walk' and rng.random() < .6
    for q in (-1, 1): g.add(tube([[q * .10, -q * st, .05], [q * .11, -q * st * .45 - .05, .48], [q * .10, 0, .90]], [.065, .085, .12], 6), 'robe', rnd=r2); g.add(bar(q * .10, -q * st - .06, .05, .11, .28, .1), 'dark')
    g.add(lathe([(.31, .16), (.27, .55), (.23, .95), (.25, 1.2), (.29, 1.38), (.20, 1.47), (.08, 1.52)] if gown else [(.27, .72), (.23, .95), (.26, 1.2), (.30, 1.38), (.21, 1.47), (.08, 1.52)], 10), 'robe', flat_, [0, lean * .5, 0], rnd=r1)
    sw = {'walk': (.55, -.55), 'carry': (1.35, 1.35), 'stand': tuple(rng.uniform(-.1, .5, 2))}[pose]
    for q, a in zip((-1, 1), sw): s = np.array([q * .29, lean, 1.37]); e = s + [q * .07, -.27 * math.sin(a), -.27 * math.cos(a)]; m = e + [0, -.25 * math.sin(a + .5), -.24 * math.cos(a + .5)]; g.add(tube([s, e, m], [.085, .07, .055], 6), 'robe', rnd=r1); g.add(ball(.06, 6, 4), 'skin', t=m, rnd=sk)
    g.add(tube([[0, lean, 1.45], [0, lean, 1.6]], .065, 6), 'skin', rnd=sk); g.add(ball(.14, 10, 7, (.9, 1, 1.12)), 'skin', t=[0, lean - .02, 1.69], rnd=sk); hat = seed % 4      # few straw hats: from above they are pale discs on pale paving
    if seed % 9 == 0: g.add(lathe([(.34, 1.72), (.16, 1.77), (.12, 1.9), (1e-4, 1.93)], 12), 'straw', t=[0, lean, 0])
    elif hat in (1, 0): g.add(lathe([(.155, 1.66), (.17, 1.77), (.1, 1.87), (1e-4, 1.89)], 10), 'robe', t=[0, lean, 0], rnd=r2)
    else: g.add(ball(.152, 10, 6, (.95, 1, 1)), 'dark', t=[0, lean + .03, 1.735])
    if pose == 'carry': g.add(cbox(-.3, .3, lean - .72, lean - .3, 1.0, 1.36, .04), 'wood')
    elif seed % 10 == 7: g.add(lathe([(.1, 1.84), (.34, 2.0), (.36, 2.12), (.3, 2.1), (1e-4, 2.08)], 11), 'wood', t=[0, lean, 0]); [g.add(ball(.09, 6, 4), 'goods', t=[.17 * math.cos(b), lean + .17 * math.sin(b), 2.14]) for b in (0, 1.3, 2.5, 3.8, 5.0)]
    return g
def sitter(seed):
    """Somebody sitting on a stool, facing -y."""
    rng = np.random.default_rng(950 + seed); g = Geo(seed); r1, r2, sk = rng.random(3); g.add(cyl(.2, 0, .42, 8), 'wood')
    for q in (-1, 1): g.add(tube([[q * .11, .02, .52], [q * .13, -.42, .52], [q * .13, -.46, .06]], [.11, .09, .07], 6), 'robe', rnd=r2); s = np.array([q * .27, 0, .98]); g.add(tube([s, s + [q * .05, -.14, -.24], s + [-q * .05, -.38, -.28]], [.08, .065, .05], 6), 'robe', rnd=r1)
    g.add(lathe([(.24, .45), (.23, .75), (.28, .98), (.2, 1.07), (.08, 1.12)], 10), 'robe', np.diag([1, .7, 1.0]), rnd=r1); g.add(ball(.14, 10, 7, (.9, 1, 1.12)), 'skin', t=[0, -.03, 1.28], rnd=sk); g.add(ball(.152, 10, 6, (.95, 1, 1)) if seed % 2 else lathe([(.34, .0), (.16, .05), (.12, .18), (1e-4, .2)], 12), 'dark' if seed % 2 else 'straw', t=[0, 0, 1.32]); return g
def pigeon(seed):
    rng = np.random.default_rng(seed); g = Geo(seed); r = rng.random(); g.add(ball(.13, 8, 6, (.8, 1.5, .85)), 'bird', t=[0, 0, .2], rnd=r); g.add(ball(.07, 7, 5), 'bird', t=[0, -.2, .36], rnd=(r + .35) % 1); g.add(tube([[0, -.12, .24], [0, -.2, .34]], [.08, .055], 6), 'bird', rnd=(r + .35) % 1); g.add(box(-.07, .07, .14, .42, .17, .21), 'bird', rnd=r); g.add(box(-.02, .02, -.31, -.25, .34, .37), 'straw')
    for q in (-1, 1): g.add(ball(.11, 7, 4, (.35, 1.7, .6)), 'bird', t=[q * .1, .04, .22], rnd=(r + .1) % 1); g.add(rod([q * .05, 0, 0], [q * .05, 0, .12], .012, 3), 'goods', rnd=.2)
    if seed % 6 == 0:      # wings open, just landing
        for q in (-1, 1): g.add((np.array([[q * .08, -.12, .28], [q * .40, -.02, .40], [q * .36, .16, .38], [q * .08, .18, .26]]), [np.array([[0, 1, 2, 3]])]), 'bird', rnd=(r + .1) % 1)
    return g
def cat(seed, pose='walk'):
    g = Geo(seed); r = (.05, .62, .9)[seed % 3]; m = 'fur'
    if pose == 'walk':
        g.add(tube([[0, .3, .34], [0, .1, .37], [0, -.12, .35], [0, -.28, .36]], [.09, .12, .11, .08], 8, caps=True), m, rnd=r); g.add(ball(.1, 8, 6, (1, 1, .9)), m, t=[0, -.38, .44], rnd=r); g.add(tube([[0, .3, .37], [0, .46, .5], [.03, .5, .72], [.08, .44, .86]], [.04, .035, .03, .02], 6), m, rnd=r)
        for x, y, s in ((-.06, -.24, -.06), (.06, -.2, .07), (-.06, .22, .07), (.06, .26, -.05)): g.add(tube([[x, y, .3], [x, y + s, 0]], [.045, .03], 5), m, rnd=r)
        h = np.array([0, -.38, .44])
    else:      # asleep in the sun
        a = np.linspace(.4, 5.0, 9); g.add(tube(np.c_[.17 * np.cos(a), .17 * np.sin(a), np.full(9, .1)], [.06, .1, .12, .13, .13, .12, .11, .08, .04], 8, caps=True), m, rnd=r); h = np.array([.17, .09, .16]); g.add(ball(.095, 8, 6), m, t=h, rnd=r)
    for q in (-1, 1): g.add(lathe([(.035, 0), (1e-4, .08)], 4), m, t=h + [q * .055, .01, .07], rnd=r)
    return g
def pots(g, x, y, z, h, rng, along=0.0):
    """A tall old stack: brick bands, a corbelled cap and a row of clay pots that do not match."""
    k = int(rng.integers(2, 5)); L = .42 * k + .25; M = rotz(along); t = [x, y, 0]; g.add(cbox(-L / 2, L / 2, -.36, .36, z - 1.6, z + h, .04), 'lime', M, t); [g.add(cbox(-L / 2 - e, L / 2 + e, -.36 - e, .36 + e, z + h + a, z + h + b, .02), 'trim' if i else 'tile', M, t) for i, (a, b, e) in enumerate([(-.5, -.38, .05), (-.12, .0, .07), (.0, .1, .13)])]
    for i in range(k):
        q = M @ np.array([(i - (k - 1) / 2) * .42, 0, 0]) + t; hh = rng.uniform(.45, .95); r = rng.uniform(.12, .155); g.add(lathe([(r * 1.1, z + h + .08), (r, z + h + .16), (r * .86, z + h + hh), (r * 1.15, z + h + hh + .03), (r * 1.12, z + h + hh + .12), (r * .7, z + h + hh + .1), (r * .6, z + h + .4)], 9), 'tile', t=q)
        if rng.random() < .35: [g.add(rod(q + [r * c, r * s, z + h + hh + .1], q + [r * c, r * s, z + h + hh + .34], .02, 3), 'iron') for c, s in ((1, 0), (-.5, .87), (-.5, -.87))]; g.add(lathe([(r * 1.7, z + h + hh + .32), (1e-4, z + h + hh + .52)], 9), 'iron', t=q)
    return np.array([x, y, z + h + .1])
def nest(g, p, rng):
    """A stork's nest, with the stork."""
    for i in range(70): a, b = rng.uniform(0, TAU, 2); r = rng.uniform(.35, .75); q = np.array([r * math.cos(a), r * math.sin(a), rng.uniform(.05, .4)]); d = np.array([-math.sin(a), math.cos(a), rng.uniform(-.25, .25)]) * rng.uniform(.3, .55); g.add(rod(p + q - d, p + q + d, .022, 3), 'straw' if i % 3 else 'wood')
    g.add(cyl(.55, 0, .25, 10), 'straw', t=p); g.add(ball(.24, 10, 7, (.8, 1.45, .85)), 'bird', t=p + [0, 0, 1.0], rnd=.99); g.add(ball(.2, 8, 5, (.75, 1.2, .5)), 'dark', t=p + [0, .26, 1.0]); g.add(tube(p + np.array([[0, -.25, 1.05], [0, -.42, 1.3], [0, -.4, 1.5]]), [.09, .06, .06], 6), 'bird', rnd=.99); g.add(ball(.09, 7, 5), 'bird', t=p + [0, -.42, 1.55], rnd=.99); g.add(tube(p + np.array([[0, -.48, 1.55], [0, -.85, 1.42]]), [.035, .008], 5), 'goods', rnd=.15); [g.add(rod(p + [q, 0, .25], p + [q, .02, .85], .02, 4), 'goods', rnd=.15) for q in (-.08, .08)]
def bougain(g, p, rad, rng, kind='bloom', n=260):
    """A climber that has reached the roof and spread over the edge."""
    p, rad = np.asarray(p, float), np.asarray(rad, float)
    for _ in range(5): c = p + rng.uniform(-.75, .75, 3) * rad * [1, 1, .2]; leaves(g, c, rad * rng.uniform(.35, .6), n // 5, .2, kind, rng, .5); leaves(g, c - [0, 0, .08], rad * .5, n // 8, .2, 'leaf', rng, .4)
def tray(g, p, M, rng):
    """Fruit or peppers drying on a mat."""
    w, d = rng.uniform(1.0, 1.5), rng.uniform(1.4, 2.1); g.add(cbox(-w / 2, w / 2, -d / 2, d / 2, .02, .07, .015), 'straw', M, p); r = float(rng.choice([.02, .16, .45, .6])); n = int(w * d * 26); q = np.c_[rng.uniform(-w / 2 + .08, w / 2 - .08, n), rng.uniform(-d / 2 + .08, d / 2 - .08, n), np.full(n, .1)]; g.many(Geo(1).add(ball(.085, 5, 3), 'goods', rnd=r), p + q @ np.asarray(M).T, vary=False)
def loft(g, p, M, rng, birds):
    """A pigeon loft: a painted box on legs with rows of doors and a landing board."""
    q = Geo(5); q.add(cbox(-1.0, 1.0, -.5, .5, .7, 2.0, .03), 'paint', rnd=.3); [q.add(rod([x, y, 0], [x, y, .72], .05, 4), 'wood') for x in (-.9, .9) for y in (-.4, .4)]
    for z in (.95, 1.45): q.add(box(-1.0, 1.0, -.75, -.5, z - .1, z - .06), 'wood'); [q.add(box(x - .12, x + .12, -.515, -.49, z, z + .28), 'dark') for x in (-.7, -.25, .25, .7)]
    q.add((np.array([[-1.2, -.8, 1.95], [1.2, -.8, 1.95], [1.2, .7, 2.5], [-1.2, .7, 2.5]]), [np.array([[0, 1, 2, 3]])]), 'tile'); [q.put(birds[i % len(birds)], rotz(rng.uniform(0, 6)), [x, -.64, .9 + .5 * (i % 2)]) for i, x in enumerate((-.8, .1, .6))]; g.put(q, M, p)
def hatch(g, p, M, rng, up):
    """A roof light in the slope: M's columns run along the roof, up the slope, out of it."""
    w, d = rng.uniform(.9, 1.25), rng.uniform(1.2, 1.7); g.add(cbox(-w / 2 - .12, w / 2 + .12, -d / 2 - .12, d / 2 + .12, -.1, .30, .03), 'trim', M, p); g.add(box(-w / 2, w / 2, -d / 2, d / 2, .25, .31), 'dark' if up else 'sky', M, p); L = np.eye(3)
    if up: a = .95; L = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); g.add(box(-w / 2, w / 2, -d, 0, .0, .05), 'sky', M @ L.T, p + M @ [0, d / 2, .33])
    for x in (-w / 2, 0, w / 2):
        if up: g.add(box(x - .04, x + .04, -d, 0, -.02, .08), 'paintw', M @ L.T, p + M @ [0, d / 2, .33], rnd=.1)
        else: g.add(box(x - .04, x + .04, -d / 2, d / 2, .28, .35), 'paintw', M, p, rnd=.1)
    if up and rng.random() < .8: f = figure(int(rng.integers(40)), 'stand'); g.put(f, rotz(rng.uniform(0, 6)), p + [0, 0, -.75])

def rich_house(j, plan, P, birds, mat):
    """House plan j again, with a roof that has been lived on."""
    w, d, ns, roof = plan; g = house(j, w, d, ns, roof, mat, old=j + 7); rng = np.random.default_rng(7000 + j); z = g.height
    if roof in ('hip', 'gable'):
        turn = d > w; M0 = rotz(math.pi / 2) if turn else np.eye(3); L, D = (d, w) if turn else (w, d); over = .45; W2, D2 = L / 2 + over, D / 2 + over; zz = z - over * g.rise / (D / 2); H = g.rise + z - zz; run = D2 if roof == 'hip' else 1e-3; c, s = D2 / math.hypot(D2, H), H / math.hypot(D2, H)
        def on(x, y, lift=.14):      # x along the ridge, y across: the point on the tiles and its frame (along, up the slope, out)
            sg = -1 if y < 0 else 1; k = min(1 - abs(y) / D2, (W2 - abs(x)) / run); return M0 @ np.array([x, y, 0]) + [0, 0, zz + H * k + lift], M0 @ np.array([[-sg, 0, 0], [0, -sg * c, sg * s], [0, s, c]])
        Rl = max(W2 - (D2 if roof == 'hip' else .1), .3); top = np.array([0, 0, zz + H + .22])
        for q in range(2 if L * D > 80 else 1): x, y = rng.uniform(-.55, .55) * L / 2, rng.choice([-1, 1]) * rng.uniform(.4, .6) * D2; p, M = on(x, y, .05); hatch(g, p, M, rng, rng.random() < .55)
        x, y = rng.uniform(-.5, .5) * L, rng.choice([-1, 1]) * .22 * D2; p, _ = on(np.clip(x, -Rl, Rl), y, 0); st = pots(g, p[0], p[1], p[2], rng.uniform(1.0, 1.7), rng, math.pi / 2 * turn)
        if j % 4 == 1: nest(g, st + [0, 0, .5], rng)
        else:      # a washing line from the stack to a pole
            e = M0 @ np.array([np.clip(x, -Rl, Rl) + (4.6 if x < 0 else -4.6), y * 1.6, 0]); pe, _ = on(*(M0.T @ e)[:2], 0); t1 = pe + [0, 0, 1.9]; g.add(rod(pe - [0, 0, .3], t1 + [0, 0, .1], .05, 5), 'wood'); laundry(g, np.array([st[0], st[1], max(st[2] - .2, pe[2] + 1.7)]), t1, rng, 'linen')
        n = int(rng.integers(7, 15)); xs = np.clip(rng.normal(rng.uniform(-.5, .5) * Rl, 1.1, n), -Rl, Rl); [g.put(birds[rng.integers(len(birds))], M0 @ rotz(rng.choice([0, math.pi]) + rng.normal(0, .5)) * .95, top + M0 @ [a, 0, 0]) for a in xs if abs(a) < Rl]
        for _ in range(8): x, y = rng.uniform(-.8, .8) * Rl, rng.uniform(-.85, .85) * D2; p, _ = on(x, y, .13); g.put(birds[rng.integers(len(birds))], rotz(rng.uniform(0, 6)) * .95, p)
        if j % 2 == 0: g.put(cat(j, 'walk' if j % 4 else 'sleep'), M0 @ rotz(math.pi / 2) * 1.45, top + M0 @ [-.62 * Rl, 0, .02])
        if j % 3 == 0:      # somebody mending the tiles, with a ladder laid on the slope and a stack of new ones
            x, y = -.35 * L / 2, -.55 * D2; p, M = on(x, y, .22); [g.add(rod(p + M @ [q, -1.9, 0], p + M @ [q, 1.9, 0], .045, 4), 'wood') for q in (-.25, .25)]; [g.add(rod(p + M @ [-.25, q, 0], p + M @ [.25, q, 0], .03, 4), 'wood') for q in np.arange(-1.7, 1.8, .34)]; g.put(figure(3 * j + 1, 'carry'), M0 @ rotz(.4), p + [0, 0, -.1]); p, M = on(x + 1.1, y, .1); [g.add(tube([[q * .17 - .34, -.22, .08 + .1 * k], [q * .17 - .34, .22, .08 + .1 * k]], .085, 5, caps=True), 'tile', M, p, rnd=.95) for q in range(5) for k in range(3)]
        if j % 3 == 1: x = rng.choice([-1, 1]) * (W2 - 1.2); p, M = on(x * (.55 if roof == 'hip' else 1), -.86 * D2, .05); bougain(g, p, (1.5, 1.2, .5), rng, 'bloom' if j % 2 else 'leaf', 420)
        for _ in range(9): x = rng.uniform(-.9, .9) * (W2 - .3); y = rng.choice([-1, 1]) * rng.uniform(.8, .97) * D2; p, _ = on(x * (.8 if roof == 'hip' else 1), y, .02); leaves(g, p + [0, 0, .05], (.22, .22, .12), 12, .12, str(rng.choice(['leaf', 'olive', 'olive'])), rng, .8)
    else:      # a terrace: company, carpets, trays of fruit, plants all round the edge, a loft with its birds
        a, b = w / 2 - .75, d / 2 - .75; c = np.array([-.18 * w, -.02 * d, z + .03]) if roof == 'flat' else np.array([.22 * w, -.24 * d, z + .03])
        g.add(cyl(.55, .40, .47, 14), 'wood', t=c); g.add(cyl(.07, 0, .42, 6), 'wood', t=c); [g.add(ball(.07, 6, 4), 'goods', t=c + [.22 * math.cos(q), .22 * math.sin(q), .52]) for q in (0, 1.6, 3.1, 4.4)]
        for i, q in enumerate(rng.uniform(-.3, .3, 3) + [.3, 2.4, 4.5]): g.put(sitter(3 * j + i), rotz(q - math.pi / 2) , c + [1.02 * math.cos(q), 1.02 * math.sin(q), 0])
        for i in range(3): g.put(figure(5 * j + i, ['stand', 'carry', 'walk'][i]), rotz(rng.uniform(0, 6)), [rng.uniform(-.8, .8) * a, rng.uniform(-.8, .2) * b, z + .03])
        for i in range(3): tray(g, np.array([rng.uniform(-.7, .7) * a, rng.uniform(-.85, -.2) * b, z + .02]), rotz(rng.choice([0, math.pi / 2]) + rng.normal(0, .08)), rng)
        for q in np.arange(-.95, .96, .16):
            for e in ((q * a, b), (a if j % 2 else -a, q * b)):
                if rng.random() < .62: p = np.array([*e, z]); k = rng.uniform(.8, 1.35); g.add(lathe(np.array([(.17, 0), (.26, .42), (.28, .46), (.22, .45)]) * k, 8), 'tile', t=p); leaves(g, p + [0, 0, .8 * k], np.array((.36, .36, .45)) * k, 34, .17, str(rng.choice(['leaf', 'bloom', 'leaf', 'olive', 'leafd'])), rng)
        if min(w, d) > 8.5: loft(g, np.array([-a + 1.1, b - 1.4, z + .02]), rotz(rng.uniform(-.1, .1)), rng, birds)
        for _ in range(11): e = rng.integers(4); q = rng.uniform(-.95, .95); p = np.array([[q * w / 2, -d / 2 + .1], [q * w / 2, d / 2 - .1], [-w / 2 + .1, q * d / 2], [w / 2 - .1, q * d / 2]][e]); g.put(birds[rng.integers(len(birds))], rotz(rng.uniform(0, 6)) * .95, [*p, z + 1.07])
        g.put(cat(j, 'sleep' if j % 2 else 'walk'), rotz(rng.uniform(0, 6)) * 1.45, [.55 * a, -.1 * b, z + .03]); e = np.array([-.9 * a, -.9 * b, z]); f = np.array([.75 * a, -.82 * b, z]); [g.add(rod(q, q + [0, 0, 2.1], .05, 5), 'wood') for q in (e, f)]; laundry(g, e + [0, 0, 2.05], f + [0, 0, 2.05], rng, 'linen')
        if roof == 'dome': k = 12; u = np.linspace(-1.5, 1.5, k + 1); q = np.array([-.45 * a, -.62 * b, z]); U, V = np.meshgrid(u, np.linspace(-1.1, 1.1, 6)); g.add(grid(np.stack([U, V, 2.3 - .16 * np.cos(V * 1.2) + .06 * np.sin(U * 4)], -1)), 'linen', t=q, rnd=np.where(np.tile(np.arange(k) % 2, 5), .31, .02)); [g.add(rod(q + [x, y, 0], q + [x, y, 2.2], .04, 4), 'wood') for x in (-1.4, 1.4) for y in (-1, 1)]
    return g
