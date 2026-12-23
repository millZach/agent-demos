"""World 3 helper: who lives here, in metres. Divers face -y; animals have their noses towards +y. Also the old stone kings, sunk long ago."""
from w3_coral import *
PI = math.pi

def diver(seed, pose='stand', helmet=True):
    """Canvas suit, big copper helmet with a round window, lead boots. 1.9 m tall, facing -y. The round head is what makes it read when small."""
    rng = np.random.default_rng(400 + seed); g = Part(seed); r1, r2 = rng.random(2); B_ = lambda p, r, rn: g.add(tube(p, r, 7, caps=True), 'suit', rnd=rn, a=.6); lean = {'polish': -.10, 'push': -.22, 'walk': -.08, 'carry': .04, 'kneel': -.14}.get(pose, 0.0); hip = np.array([0, 0, .98]); ch = np.array([0, lean * 1.0, 1.42]); st = {'walk': .34, 'push': .42, 'polish': .16, 'carry': .24}.get(pose, .06)
    if pose == 'kneel': hip = np.array([0, .10, .62]); ch = np.array([0, -.06, 1.05]); B_([[-.13, .1, .60], [-.16, -.36, .56], [-.16, -.40, .10]], [.14, .115, .10], r2); B_([[.13, .1, .60], [.16, -.10, .16], [.16, .40, .10]], [.14, .115, .10], r2); feet = [(-.16, -.46), (.16, .46)]
    else: B_([[-.12, 0, .98], [-.14, -st * .6 - .04, .54], [-.14, -st, .10]], [.15, .12, .10], r2); B_([[.12, 0, .98], [.14, st * .3 - .04, .54], [.14, st, .10]], [.15, .12, .10], r2); feet = [(-.14, -st - .05), (.14, st - .05)]
    for x, y in feet: g.add(cbox(x - .10, x + .10, y - .17, y + .15, 0, .17, .04), 'lead', a=.6)
    g.add(tube([hip - [0, 0, .05], (hip + ch) / 2 + [0, .02, 0], ch + [0, 0, .08]], [.21, .23, .20], 9, caps=True), 'suit', rnd=r1, a=.6); g.add(cyl(.235, 0, .10, 10), 'lead', t=hip + [0, 0, -.02], a=.5); sh = ch + [0, 0, .10]
    arms = dict(stand=[(-.34, -.06, -.52), (.34, -.04, -.52)], walk=[(-.32, -.30, -.40), (.32, .26, -.42)], push=[(-.2, -.62, -.12), (.2, -.62, -.12)], polish=[(-.12, -.56, .34), (.16, -.50, .02)], carry=[(-.2, -.52, -.16), (.2, -.52, -.16)], kneel=[(-.14, -.50, -.22), (.18, -.44, -.32)], lamp=[(-.30, -.48, .12), (.34, -.04, -.52)], swim=[(-.36, -.20, .46), (.34, .10, -.50)])[pose]
    for s, a in zip((-1, 1), arms): a = np.array(a); s0 = sh + [s * .22, 0, -.02]; B_([s0, s0 + a * .5 + [s * .10, .05, -.04], s0 + a], [.11, .09, .075], r1); g.add(ball(.085, 7, 5), 'skin', t=s0 + a * 1.05)
    hd = sh + [0, lean * .25, .30]
    if helmet:
        g.add(lathe([(.30, -.22), (.31, -.15), (.22, -.06), (.17, .0)], 14), 'copper', t=hd - [0, 0, .06], a=.6); g.add(ball(.225, 16, 10, (1, 1.02, 1.04)), 'copper', t=hd + [0, 0, .06], a=.8)
        for q, r in ((0, .115), (1.35, .075), (-1.35, .075)): M = rotz(q); g.add(lathe([(r, 0), (r * 1.15, .03), (r * 1.1, .07), (r * .8, .07)], 12), 'brass', M @ rotx(PI / 2), hd + [0, 0, .07] + M @ [0, -.19, 0], a=.9); g.add(lathe([(r * .82, .045), (1e-3, .065)], 10), 'visor', M @ rotx(PI / 2), hd + [0, 0, .07] + M @ [0, -.19, 0])
        g.add(cbox(-.15, .15, .20, .40, -.40, .14, .05), 'copper', t=sh, a=.5); g.add(tube([sh + [.1, .34, .1], hd + [.12, .30, .12], hd + [.08, .18, .16]], .035, 5), 'lead')
    else: g.add(ball(.135, 10, 7, (.9, 1, 1.15)), 'skin', t=hd); g.add(ball(.15, 10, 6), 'hair', t=hd + [0, .035, .05])
    s0 = sh + [-.22, 0, -.02] + np.array(arms[0]) * 1.08
    if pose == 'lamp' or (pose in ('walk', 'swim') and seed % 3 == 0): g.add(cyl(.10, -.36, -.12, 8), 'lamp', t=s0); g.add(lathe([(.13, -.14), (.11, -.06), (.02, .0)], 8), 'brass', t=s0, a=.8); g.add(cyl(.13, -.40, -.35, 8), 'brass', t=s0)
    if pose == 'polish': e = s0; d = unit(np.array([.10, -.62, .78])); g.add(rod(e - d * .9, e + d * 1.5, .022, 5), 'wood'); g.add(ball(.16, 9, 6, (1, .6, 1)), 'cloth', t=e + d * 1.55, rnd=.15)
    if pose == 'carry': g.add(cbox(-.30, .30, -.86, -.42, -.02, .30, .04), 'wood', t=[0, 0, .98]); [g.add(ball(.11, 7, 5), 'pearl', t=[x, -.64, 1.34]) for x in (-.14, .1)]
    if pose == 'swim': g.warp(lambda V: (V - [0, 0, 1.1]) @ rotx(math.radians(70)).T * [-1, -1, 1])
    return g

# ---------------------------------------------------------------- animals
def loft(st, sec, n=18):
    """Rings along y. st = positions, sec = (half width, up, down, centre height) arrays. Second result: 0 on the back, 1 on the belly."""
    a = np.arange(n) * TAU / n; w, u, d, c = sec; s = np.sin(a); P = np.stack([w[:, None] * np.cos(a), np.repeat(st[:, None], n, 1), c[:, None] + np.where(s > 0, u[:, None] * s, d[:, None] * s)], -1); V, F = grid(P, wrap_v=True); return (V, [F[0], np.arange(n)[None], (np.arange(n) + (len(st) - 1) * n)[None, ::-1]]), np.tile(.5 - .5 * s, len(st))
def fin(root, tip, c0, c1, th, sweep=0.0, k=8):
    """Flat tapered blade from root to tip; chords along y."""
    root, tip = np.asarray(root, float), np.asarray(tip, float); t = np.linspace(0, 1, k); c = c0 + (c1 - c0) * t ** 1.3; c = c * np.sqrt(np.clip(1 - t ** 6, .02, 1)); p = root + (tip - root) * t[:, None] + np.outer(sweep * np.sin(t * PI), [0, 1, 0]); nrm = unit(np.cross(tip - root, [0, 1.0, 0])); rows = []
    for u, q in ((.5, 0), (.2, 1), (-.2, .8), (-.5, 0), (-.2, -.8), (.2, -1)): rows.append(p + np.outer(u * c, [0, 1, 0]) + np.outer(q * th * (1 - .75 * t), nrm))
    return grid(np.stack(rows, 1), wrap_v=True)
def whale(seed=0):
    """Humpback, 14 m, long white-edged flippers, grooved throat."""
    g = Part(seed); s = np.linspace(0, 1, 44); y = 7.0 - 14 * s; f = lambda *v: np.interp(s, np.linspace(0, 1, len(v)), v); w = f(.12, .95, 1.35, 1.55, 1.62, 1.50, 1.25, .92, .60, .36, .20, .10); u = f(.10, .50, .85, 1.15, 1.35, 1.35, 1.15, .90, .66, .48, .34, .20); d = f(.14, .95, 1.40, 1.60, 1.60, 1.35, 1.05, .78, .55, .40, .28, .16); (V, F), a = loft(y, (w, u, d, 0 * s), 40); V = V.copy(); th = np.tile(np.arange(40) * TAU / 40, 44); sy = np.repeat(s, 40)
    gro = np.clip(-np.sin(th) - .12, 0, 1) ** .5 * (1 - ss(.40, .56, sy)) * ss(.02, .08, sy); k = 1 + .035 * gro * np.sign(np.cos(th * 20)); V[:, [0, 2]] *= k[:, None]; g.add((V, F), 'whale', rnd=.5, a=a)
    for q in (-1, 1): g.add(fin([q * 1.35, 3.3, -.7], [q * 5.0, 1.2, -1.9], 1.35, .35, .16, .25), 'whale', rnd=.5, a=.75); g.add(fin([q * .05, -6.7, .02], [q * 2.5, -7.7, .22], 1.35, .16, .09, .35), 'whale', rnd=.5, a=.30); g.add(ball(.09, 6, 4), 'lead', t=[q * 1.20, 4.8, -.05])
    g.add(fin([0, -2.2, 1.0], [0, -3.1, 1.75], 1.3, .2, .08), 'whale', rnd=.5, a=.1); return g
def manta(seed=0):
    g = Part(seed); u = np.linspace(-1, 1, 33); v = np.linspace(0, 1, 11); U, V_ = np.meshgrid(u, v, indexing='ij'); a = np.abs(U); le = 1.15 - .12 * a - 1.05 * a ** 2.1; te = -1.75 + 1.50 * a ** .78 - .12 * a ** 4; y = te + (le - te) * V_; th = (.30 * (1 - a) ** 1.4 + .012) * np.sin(np.clip(V_, 0, 1) * PI) ** .8
    for s in (1, -1): q, F = grid(np.stack([U * 2.9, y, s * th * (1.0 if s > 0 else .8) - .34 * a ** 2.6], -1)); g.add((q, [F[0] if s < 0 else F[0][:, ::-1]]), 'manta', rnd=.5, a=((.16 + .72 * np.exp(-((a - .30) / .13) ** 2 - ((V_ - .70) / .15) ** 2)).ravel() if s > 0 else .95))
    for q in (-1, 1): (V, F), _ = tubes(np.array([[[q * .42, .95, -.02], [q * .50, 1.35, -.10], [q * .40, 1.65, -.22]]]), np.array([[.16, .11, .04]]), 6, flat=np.array([[.4, .5, .6]])); g.add((V, F), 'manta', a=.3)
    (V, F), _ = tubes(np.array([[[0, -1.55, .02], [0, -2.5, .04], [.05, -3.9, .02]]]), np.array([[.07, .035, .01]]), 5); g.add((V, F), 'manta', a=.1); return g
def fish(seed, deep=.34, L=1.0):
    g = Part(seed); s = np.linspace(0, 1, 9); w = np.interp(s, [0, .12, .35, .6, .85, 1], [.02, .11, .15, .11, .045, .025]); h = np.interp(s, [0, .12, .35, .6, .85, 1], [.03, .55, 1, .8, .3, .20]) * deep * .5; (V, F), a = loft(L * (.5 - .84 * s), (w * .8, h, h, 0 * s), 10); g.add((V, F), 'fish', rnd=.5, a=a); yb = -.34 * L; X = lambda p: (np.array([[0, q[0], q[1]] for q in p], float), [np.array([[0, 1, 2, 3]])])
    g.add(X([[yb, .02], [yb - .20, deep * .62], [yb - .13, 0], [yb, -.02]]), 'fish', rnd=.9, a=.3); g.add(X([[yb, .02], [yb - .13, 0], [yb - .20, -deep * .62], [yb, -.02]]), 'fish', rnd=.9, a=.3); g.add(X([[.22, deep * .42], [.0, deep * .78], [-.24, deep * .46], [-.20, deep * .26]]), 'fish', rnd=.9, a=.2); g.add(X([[.02, -deep * .42], [-.12, -deep * .70], [-.26, -deep * .42], [-.20, -deep * .24]]), 'fish', rnd=.9, a=.6); return g
def turtle(seed=0):
    g = Part(seed); n = 24; a = np.arange(n) * TAU / n; e = np.linspace(0, PI / 2, 7); P = np.stack([.52 * np.cos(e)[:, None] * np.cos(a) * (1 + .06 * np.cos(2 * a)), .64 * np.cos(e)[:, None] * np.sin(a) + .02, np.repeat(.26 * np.sin(e)[:, None], n, 1)], -1); s, F = grid(P, wrap_v=True); g.add((s, F), 'turtle', rnd=.2, a=.8); P = P * [1, 1, -.35]; s, F = grid(P[::-1], wrap_v=True); g.add((s, F), 'turtle', rnd=.7, a=.9); g.add(ball(.15, 10, 7, (.85, 1.25, .8)), 'turtle', t=[0, .78, .02], rnd=.7, a=.5)
    for q in (-1, 1): g.add(fin([q * .42, .40, -.02], [q * 1.05, -.02, -.16], .34, .12, .04, .10), 'turtle', rnd=.7, a=.5); g.add(fin([q * .34, -.46, -.02], [q * .62, -.78, -.06], .24, .10, .03), 'turtle', rnd=.7, a=.5)
    return g
def jelly(seed):
    rng = np.random.default_rng(seed); g = Part(seed); n = 24; a = np.arange(n) * TAU / n; pr = np.array([(1e-3, .62), (.35, .58), (.62, .42), (.78, .18), (.80, .0), (.70, -.05), (.60, .10), (.3, .34), (1e-3, .40)]); w = 1 + .05 * np.cos(8 * a); P = np.stack([pr[:, :1] * w * np.cos(a), pr[:, :1] * w * np.sin(a), np.repeat(pr[:, 1:], n, 1)], -1); s, F = grid(P[::-1], wrap_v=True); g.add((s, F), 'jelly', rnd=.5, a=.6)
    t = np.linspace(0, 1, 10); b = np.arange(20) * TAU / 20; L = rng.uniform(1.4, 3.2, 20); C = np.stack([.74 * np.cos(b)[:, None] * (1 - .25 * t) + .10 * np.sin(6 * t + b[:, None] * 3), .74 * np.sin(b)[:, None] * (1 - .25 * t) + .10 * np.cos(5 * t + b[:, None] * 2), -L[:, None] * t], -1); (V, F), u = tubes(C, np.full((20, 10), .011), 3, cap=False); g.add((V, F), 'jelly', rnd=.8, a=.3)
    for q in np.arange(5) * TAU / 5: t = np.linspace(0, 1, 14); c = np.stack([.16 * math.cos(q) + .12 * np.sin(8 * t + q), .16 * math.sin(q) + .12 * np.cos(7 * t + q), .3 - 2.3 * t], -1); wd = (.13 * (1 - t) + .02)[:, None] * np.array([math.cos(q * 2), math.sin(q * 2), 0]); P = np.stack([c - wd, c + wd + .05 * np.sin(t * 30)[:, None]], 1); g.add(grid(P), 'jelly', rnd=.3, a=.9)
    return g

# ---------------------------------------------------------------- the old kings
def face_on(b, c, s, crown=True):
    """Head of a bearded sea king, melted into blob b. c = centre of the skull, s = size."""
    c = np.asarray(c, float); p = lambda *q: c + np.array(q, float) * s; R_ = lambda *q: np.array(q, float) * s; k = .05 * s
    b.ell(p(0, 0, 0), R_(.46, .56, .62), None, k); b.ell(p(0, -.20, -.36), R_(.33, .36, .32), None, k * 2); b.cap(p(0, -.56, .10), p(0, -.72, -.14), .065 * s, .115 * s, k * .8); [b.ell(p(q * .085, -.64, -.16), .07 * s, None, k * .5) for q in (-1, 1)]
    for q in (-1, 1): b.ell(p(q * .20, -.55, .06), R_(.135, .12, .085), None, k * .6, True); b.ell(p(q * .20, -.455, .05), R_(.095, .085, .075), None, k * .2); b.cap(p(q * .07, -.555, .155), p(q * .34, -.46, .16), .055 * s, .04 * s, k * .6); b.ell(p(q * .27, -.40, -.16), R_(.13, .12, .10), None, k); b.cap(p(q * .46, .02, .08), p(q * .45, .0, -.14), .07 * s, .05 * s, k * .4)
    b.cap(p(-.13, -.545, -.315), p(.13, -.545, -.315), .042 * s, None, k * .4); b.cap(p(-.10, -.545, -.395), p(.10, -.545, -.395), .05 * s, None, k * .4); b.cap(p(-.16, -.575, -.355), p(.16, -.575, -.355), .014 * s, None, k * .2, True)
    for i in range(9): x = (i - 4) * .085; m = p(x * 1.5 + .05 * math.sin(i * 2), -.60 + .7 * x * x, -.95 - .22 * math.cos(x * 4)); b.cap(p(x, -.50 + .9 * x * x, -.50), m, .075 * s, .045 * s, k * .5); b.cap(m, p(x * 1.3, -.66 + .5 * x * x, -1.18 - .22 * math.cos(x * 4)), .048 * s, .02 * s, k * .4)
    for q in (-1, 1):
        b.cap(p(q * .05, -.60, -.275), p(q * .27, -.50, -.43), .05 * s, .025 * s, k * .4)
        for i in range(6): b.cap(p(q * (.40 + .02 * i), -.26 + .12 * i, .22 - .02 * i), p(q * (.52 + .03 * (i % 2)), -.14 + .13 * i, -.72 - .06 * (i % 3)), .095 * s, .05 * s, k * .5)
    if crown:
        for u in np.arange(28) * TAU / 28: b.cap(p(.50 * math.cos(u), .04 + .58 * math.sin(u), .34), p(.50 * math.cos(u + TAU / 28), .04 + .58 * math.sin(u + TAU / 28), .34), .065 * s, None, k * .4)
        for i in range(11):
            if i in (3, 4): continue          # two points broken off
            u = i * TAU / 11 - PI / 2; b.cap(p(.52 * math.cos(u), .04 + .60 * math.sin(u), .36), p(.60 * math.cos(u), .04 + .69 * math.sin(u), .78 + .10 * (i % 2)), .075 * s, .02 * s, k * .4)
def worn(b, s, seed, amt=.02):
    ph = np.random.default_rng(seed).uniform(0, 6, 6); return b.warp(lambda X, Y, Z: amt * s * (np.sin(X * 9 / s + ph[0]) * np.sin(Y * 8 / s + ph[1]) * np.sin(Z * 10 / s + ph[2]) + .6 * np.sin(X * 21 / s + ph[3]) * np.sin(Y * 23 / s + ph[4]) * np.sin(Z * 19 / s + ph[5])))
def idol(seed=0):
    """A colossal stone head lying where it fell. 1 unit = the width of the face."""
    b = Blob((-1.0, -1.15, -1.7), (1.0, .85, 1.15), 120); face_on(b, (0, 0, 0), 1.0); b.cap((0, .12, -.4), (0, .2, -1.2), .34, .42, .12); worn(b, 1.0, 3, .012); V, F = b.skin(); g = Part(seed); g.add((V, F), 'statue', rnd=.5, a=.6); return g
def king(seed=0):
    """Standing sea king with a trident, 10 m, one arm broken short."""
    b = Blob((-2.5, -1.9, -.2), (2.2, 1.5, 10.2), 190); b.cap((0, .05, .3), (0, .05, 3.9), 1.30, .86, .2); b.ell((0, 0, 4.7), (.98, .66, 1.25), None, .25); [b.ell((q * .42, -.34, 5.15), (.50, .34, .40), None, .15) for q in (-1, 1)]; [b.ell((q * 1.02, 0, 5.62), (.46, .42, .40), None, .2) for q in (-1, 1)]; b.cap((0, 0, 5.7), (0, -.06, 6.5), .34, .30, .15)
    for i in range(15): a = -PI / 2 + (i - 7) * .34; b.cap((.80 * math.cos(a), .62 * math.sin(a), 4.1 + .25 * math.sin(i * 2.1)), (1.35 * math.cos(a + .12 * math.sin(i)), 1.06 * math.sin(a), .1), .13, .20, .10)
    for i in range(6): t = i / 5; b.cap((-.95 + .25 * t, -.42 - .12 * t, 5.75 - .25 * t), (.75 + .25 * t, -.62 + .2 * t, 4.35 - .42 * t), .13, .12, .08)          # cloak thrown across
    b.cap((-1.05, 0, 5.6), (-1.72, -.45, 5.35), .34, .27, .12); b.cap((-1.72, -.45, 5.35), (-1.78, -1.05, 6.35), .26, .20, .1); b.ell((-1.78, -1.12, 6.5), .24, None, .06); b.cap((-1.80, -1.16, .3), (-1.80, -1.16, 9.0), .085, None, .03)
    for q in (-.42, 0, .42): b.cap((-1.80 + q, -1.16, 8.75), (-1.80 + q * 1.05, -1.16, 9.85), .08, .035, .04)
    b.cap((-2.24, -1.16, 8.72), (-1.36, -1.16, 8.72), .085, None, .04); b.cap((1.05, 0, 5.6), (1.50, -.16, 4.75), .33, .27, .12); face_on(b, (0, -.08, 7.15), .92); b.box((0, 0, 0), (1.5, 1.25, .22), None, .05, .05); worn(b, 1.6, 5, .012); V, F = b.skin(); g = Part(seed); g.add((V, F), 'statue', rnd=.5, a=.6); return g
