"""World 4 helper: monks, villagers, yaks, bells, bridges, frozen falls, firs, flags, in metres."""
from w4_build import *

# ---------------------------------------------------------------- people: broad, simple shapes that read from far off. Facing -y
def monk(seed, pose='walk', lantern=False, staff=False, lay=False):
    rng = np.random.default_rng(700 + seed); g = Geo(seed); r1, r2, sk = rng.random(3); cl, sh = ('wool', 'wool') if lay else ('robe', 'robe'); st = .24 if pose == 'walk' else 0.0; ln = -.07 if pose == 'walk' else 0.0
    if pose == 'sit':
        g.add(ball(.46, 12, 6, (1, .85, .42)), cl, t=[0, -.08, .18], rnd=r1); top = -.62
    else:
        n = 14; a = np.arange(n + 1) * TAU / n; z = np.array([.04, .10, .5, .9, 1.15]); rr = np.array([.40, .41, .34, .27, .27]); A, K = np.meshgrid(a, np.arange(5)); fold = 1 + .10 * np.sin(A * 7 + seed) * np.array([1, 1, .8, .4, 0])[K]; swing = st * np.array([1, 1, .6, .2, 0])[K]
        X = rr[K] * fold * np.cos(A); Y = rr[K] * fold * np.sin(A) * .78 + swing * np.sign(np.cos(A)) * np.abs(np.cos(A)) * .55; g.add(grid(np.stack([X, Y + ln * z[K], z[K]], -1)), cl, rnd=r1); top = 0.0
        for q in (-1, 1): g.add(ball(.13, 7, 4, (.75, 1.5, .55)), 'timber', t=[q * .15, -q * st * .9 - .05, .07])
    T = np.array([0, ln, top]); g.add(lathe([(.27, 1.0), (.28, 1.2), (.315, 1.38), (.27, 1.5), (.14, 1.58)], 12), cl, np.diag([1, .72, 1.0]), T, rnd=r1)
    b = np.linspace(-2.6, .6, 9); g.add(tube(np.c_[.30 * np.cos(b) * 1.0, .24 * np.sin(b) - .02, 1.16 + .17 * np.cos(b + .5)], .075, 6), 'saffron' if not lay and seed % 3 == 0 else sh, t=T, rnd=r2)      # the shawl thrown over one shoulder
    g.add(tube([[0, 0, 1.5], [0, -.02, 1.64]], .065, 6), 'skin', t=T, rnd=sk); hd = T + [0, -.03, 1.77]; g.add(ball(.145, 12, 8, (.9, 1, 1.15)), 'skin', t=hd, rnd=sk)
    if lay or seed % 4 == 1: g.add(lathe([(.19, -.02), (.20, .07), (.15, .18), (1e-3, .23)], 10), 'wool' if lay else 'saffron', t=hd, rnd=r2)
    elif seed % 4 == 3: g.add(lathe([(.165, -.02), (.15, .12), (.06, .34), (1e-3, .40)], 10), 'saffron', t=hd, rnd=r2)
    else: g.add(ball(.150, 10, 5, (.92, 1, 1.02)), 'hair' if seed % 2 else 'skin', t=hd + [0, .018, .022], rnd=sk)
    ar = {'walk': (.5, -.4), 'stand': (.25, .35), 'sit': (.8, .8), 'reach': (2.3, 2.1), 'pray': (1.5, 1.5)}[pose]
    if lantern or staff: ar = (ar[0], 1.25)
    for q, a in zip((-1, 1), ar):
        s = T + [q * .27, 0, 1.40]; e = s + [q * .09, -.25 * math.sin(a), -.27 * math.cos(a)]; m = e + [-q * (.16 if pose in ('pray', 'sit') else .02), -.26 * math.sin(a + .35), -.26 * math.cos(a + .35)]; g.add(tube([s, e, m], [.10, .085, .055], 7), cl if q < 0 or lay else 'skin' if seed % 2 else cl, rnd=r1 if q < 0 or lay else sk); g.add(ball(.058, 6, 4), 'skin', t=m, rnd=sk)
        if q == 1 and lantern: p = m + [.02, -.06, 0]; g.add(rod(p - [0, 0, .25], p + [0, -.35, 1.05], .025, 5), 'timber'); h = p + [0, -.42, .86]; g.add(rod(h, p + [0, -.35, 1.05], .012, 3), 'iron'); g.add(lathe([(.02, -.40), (.12, -.38), (.14, -.20), (.11, -.04), (.02, 0)], 8), 'paper', t=h); g.add(lathe([(.15, -.05), (.03, .03)], 8), 'iron', t=h)
        elif q == 1 and staff: g.add(rod(m * [1, 1, 0], m + [0, -.04, .75], .028, 5), 'timber')
    if lay and seed % 2: g.add(cbox(-.26, .26, .18, .52, 1.0, 1.62, .07), 'rope', t=T); g.add(ball(.3, 8, 5, (.9, .6, .5)), 'cloth', t=T + [0, .35, 1.66], rnd=r2)
    if seed % 5 == 2 and not lay and pose == 'walk' and not lantern: g.add(rod([0, ln - .42, 1.28], [0, ln - 1.2, 1.18], .05, 6), 'bronze'); g.add(lathe([(.05, 0), (.16, .35)], 10), 'bronze', face_to([0, -1, -.12]), [0, ln - 1.1, 1.19])      # a long horn
    return g
def keeper(seed, pose='stand'):
    """A lantern keeper, seen from close by: pleated robe, sash, a shawl wound over one shoulder, sleeves, hands, a face. Facing -y, 1.85 tall."""
    rng = np.random.default_rng(900 + seed); g = Geo(seed); r1, r2, sk = rng.random(3); sit = pose == 'sit'; lean = {'reach': -.10, 'pray': -.05}.get(pose, -.02); drop = -.60 if sit else 0.0
    n = 56; a = np.linspace(0, TAU, n + 1); bend = lambda P: np.stack([P[..., 0], P[..., 1] + lean * P[..., 2] + (.06 if sit else 0), P[..., 2] + drop], -1)
    if sit:
        v = np.linspace(0, 1, 9); A, K = np.meshgrid(a, v); r = np.interp(K, [0, .25, .7, 1], [.52, .55, .40, .24]); r = r * (1 + .05 * np.sin(A * 9 + seed) * (1 - K)); g.add(grid(np.stack([r * np.cos(A) * 1.12, r * np.sin(A) * .95 - .10 * (1 - K), .02 + .42 * K ** .8], -1)), 'robek', rnd=r1)
    else:
        v = np.linspace(0, 1, 13); A, K = np.meshgrid(a, v); r = np.interp(K, [0, .04, .35, .72, 1], [.385, .40, .33, .275, .262]); pl = (np.abs(np.sin(A * 8 + seed + .5 * np.sin(A * 3))) - .5) * .085 * (1 - K) ** .7 + .02 * np.sin(A * 3 + seed) * (1 - K); hem = .035 + .03 * np.sin(A * 4 + seed) * (1 - K); r = r * (1 + pl); g.add(grid(bend(np.stack([r * np.cos(A), r * np.sin(A) * .80, hem * (1 - K) + 1.08 * K], -1))), 'robek', rnd=r1)
        for q in (-1, 1): g.add(ball(.12, 12, 7, (.8, 1.7, .62)), 'timber', t=[q * .14, -.17, .055])
    Zt = np.array([.98, 1.03, 1.12, 1.24, 1.35, 1.44, 1.50, 1.545]); rx = np.array([.262, .268, .272, .292, .300, .262, .190, .105]); ry = np.array([.205, .210, .212, .222, .215, .185, .140, .095]); A, K = np.meshgrid(a, np.arange(8)); f = 1 + .025 * np.sin(A * 5 + K * 1.3 + seed); g.add(grid(bend(np.stack([rx[K] * f * np.cos(A), ry[K] * f * np.sin(A), Zt[K]], -1))), 'robek', rnd=(r1 + .15) % 1)
    t = np.linspace(0, TAU, 33); g.add(tube(bend(np.c_[.285 * np.cos(t), .226 * np.sin(t), 1.02 + .012 * np.sin(t * 3)]), .035, 7), 'saffron', rnd=r2)      # sash
    for i, w in enumerate((.0, .065, .13)):      # the shawl: three soft folds from the left hip over the right shoulder, and a tail down the back
        b = np.linspace(0, TAU, 41); side = np.cos(b); P = np.c_[(.300 + .012 * i) * side, (.232 + .010 * i) * np.sin(b), 1.235 + (.185 - .01 * i) * side * -1 + w * .75 - .05]; P[:, 2] = np.minimum(P[:, 2], 1.50); g.add(tube(bend(P), .052 - .006 * i, 8), 'saffron' if seed % 3 == 0 else 'robek', rnd=(r2 + .2 * i) % 1)
    g.add(tube(bend(np.array([[-.20, .12, 1.47], [-.20, .235, 1.30], [-.17, .27, 1.0], [-.15, .30, .72]])), [.07, .09, .085, .06], 9, caps=True), 'saffron' if seed % 3 == 0 else 'robek', np.diag([1, 1, 1.0]), rnd=r2)
    T = np.array([0, lean * 1.6, drop]); g.add(tube(np.array([[0, .005, 1.50], [0, -.015, 1.63]]) + T, [.068, .060], 12), 'skin', rnd=sk); hd = T + [0, -.03, 1.755]; tilt = rotx(-.34 if pose == 'reach' else .30 if pose == 'pray' else .05)
    g.add(ball(.135, 24, 16, (.88, 1.0, 1.16)), 'skin', tilt, hd, rnd=sk); g.add(ball(.030, 8, 6, (.8, 1.1, 1.2)), 'skin', t=hd + tilt @ [0, -.137, -.012], rnd=sk); [g.add(ball(.032, 8, 6, (.45, .9, 1.4)), 'skin', t=hd + tilt @ [q * .122, .01, -.005], rnd=sk) for q in (-1, 1)]; g.add(ball(.05, 10, 6, (1.1, .7, .6)), 'skin', t=hd + tilt @ [0, -.088, -.105], rnd=sk)
    if seed % 3 == 1: g.add(lathe([(.150, -.01), (.158, .03), (.150, .10), (.118, .22), (.062, .34), (.02, .385), (1e-3, .39)], 28), 'saffron', tilt, hd + tilt @ [0, .01, .03], rnd=r2); [g.add(grid(np.stack([np.full((6, 4), q * .146) + .012 * np.sin(np.linspace(0, 5, 6))[:, None], np.linspace(-.05, .09, 4)[None] + np.zeros((6, 1)), np.linspace(.05, -.20, 6)[:, None] + np.zeros((1, 4))], -1)), 'saffron', tilt, hd, rnd=r2) for q in (-1, 1)]
    else: g.add(ball(.138, 24, 10, (.90, 1.0, 1.10)), 'hair', tilt, hd + tilt @ [0, .016, .020], rnd=sk)
    for q, an in zip((-1, 1), {'stand': (.35, .30), 'sit': (.75, .75), 'reach': (2.35, 2.05), 'pray': (1.25, 1.25)}[pose]):      # sleeves that hang, then hands
        s = T + [q * .255, 0, 1.40]; e = s + [q * .10, -.25 * math.sin(an), -.26 * math.cos(an)]; inw = {'pray': .26, 'sit': .22, 'stand': .10}.get(pose, .06); m = e + [-q * inw, -.25 * math.sin(an + .45), -.25 * math.cos(an + .45)]; c = np.array([s, (s + e) / 2 + [q * .015, 0, 0], e, (e + m) / 2, m]); g.add(tube(c, [.105, .100, .092, .088, .096], 14), 'robek', rnd=r1); g.add(tube(np.array([m - (m - e) * .25, m + (m - e) * .16]), [.048, .040], 10), 'skin', rnd=sk); g.add(ball(.050, 12, 8, (.8, .9, 1.25)), 'skin', t=m + (m - e) * .30, rnd=sk)
    return g
def yak(seed, load=True):
    """Shaggy skirt to the knees, high shoulders, low head with horns. Facing -y."""
    rng = np.random.default_rng(800 + seed); g = Geo(seed); n, m = 20, 15; y = np.linspace(-1.25, 1.25, m); a = np.arange(n + 1) * TAU / n; Y, A = np.meshgrid(y, a, indexing='ij'); k = np.clip(1 - (np.abs(Y) / 1.3) ** 3.2, .05, 1) ** .6; hump = .22 * np.exp(-((Y + .62) / .42) ** 2); top = 1.02 + hump
    R_ = np.where(np.sin(A) > 0, .48 + hump, .80); shag = 1 + .07 * np.sin(A * 9 + Y * 7) * (np.sin(A) < .2) + .06 * noise3(p3(Y * 5, A * 3, seed), seed).reshape(A.shape); X = .43 * k * np.cos(A) * shag; Z = 1.12 + R_ * k * np.sin(A) * shag; g.add(grid(np.stack([X, Y, Z], -1)[:, ::-1]), 'hair', rnd=.3)
    for x, yy, s in ((-.24, -.8, .10), (.24, -.74, -.12), (-.24, .78, -.10), (.24, .84, .12)): g.add(tube([[x, yy, .75], [x, yy + s, .38], [x, yy + s * .6, 0]], [.17, .10, .09], 7), 'hair', rnd=.5)
    h = np.array([0, -1.62, 1.12]); g.add(tube([[0, -1.0, 1.42], [0, -1.35, 1.30], h], [.42, .30, .21], 10), 'hair', rnd=.3); g.add(tube([h + [0, .05, .05], h + [0, -.22, -.16], h + [0, -.34, -.30]], [.22, .16, .13], 9, caps=True), 'hair', rnd=.6); g.add(ball(.12, 7, 4, (1, .6, .7)), 'horn', t=h + [0, -.36, -.31])
    for q in (-1, 1): g.add(tube([h + [q * .13, .04, .16], h + [q * .40, .0, .20], h + [q * .56, -.06, .42], h + [q * .50, -.10, .62]], [.062, .055, .036, .008], 6), 'horn'); g.add(ball(.09, 6, 3, (1.3, .5, .6)), 'hair', t=h + [q * .26, .06, .06])
    g.add(tube([[0, 1.2, 1.35], [0, 1.42, 1.05], [0, 1.46, .55]], [.08, .15, .05], 7), 'hair', rnd=.2)
    if load:
        g.add(cbox(-.47, .47, -.55, .65, 1.60, 1.72, .05), 'cloth', rnd=rng.random())
        for q in (-1, 1): g.add(ball(.42, 9, 6, (.72, 1.35, .82)), 'wool' if seed % 2 else 'cloth', t=[q * .62, .02, 1.28], rnd=rng.random()); g.add(tube([[q * .98, -.2, 1.2], [q * .6, -.2, 1.68], [0, -.2, 1.78]], .02, 3), 'rope')
        g.add(cbox(-.36, .36, -.36, .40, 1.70, 2.10, .09), 'rope' if seed % 3 else 'timber'); g.add(tube([[0, -.95, 1.86], [0, -.95, 2.25]], .02, 3), 'timber'); g.add((np.array([[0, -.95, 2.25], [0, -.62, 2.18], [0, -.95, 2.02]]), [np.array([[0, 1, 2]])]), 'flag', rnd=.5); g.add(ball(.14, 7, 4, (1.6, .5, .9)), 'cloth', t=h + [0, .02, .26], rnd=.12)
    return g

# ---------------------------------------------------------------- things
def bell_frame():
    """Timber frame with a gilded roof for a great bell; the bell itself is bell4, hung at (0,0,6.2)."""
    g = Geo(5); g.add(cbox(-3.6, 3.6, -3.6, 3.6, -3, .5, .1), 'stone'); pillow(g, 7.4, 7.4, .45, .3, seed=2)
    for x in (-2.5, 2.5): [g.add(tube([[x * 1.08, y * 1.08, .4], [x, y, 7.2]], [.34, .28], 8), 'timber') for y in (-2.5, 2.5)]
    for z in (6.9, 1.4): [g.add(box(*(q + (z, z + .42))), 'trim', rnd=.1 if z > 5 else .3) for q in ((-3, 3, -2.75, -2.3), (-3, 3, 2.3, 2.75), (-2.75, -2.3, -3, 3), (2.3, 2.75, -3, 3))]
    g.add(box(-2.8, 2.8, -.3, .3, 6.9, 7.5), 'timber'); curved_roof(g, 6.6, 6.6, 7.5, 2.4, over=1.7, ridge=.12, seed=3, lift=1.0); return g
def bell4():
    g = Geo(6); g.add(lathe([(1.62, -3.9), (1.72, -3.75), (1.50, -3.2), (1.36, -2.2), (1.28, -1.3), (1.05, -.75), (.5, -.5), (.02, -.45)], 24), 'bronze'); [g.add(lathe([(r, z - .06), (r + .07, z), (r, z + .06)], 24), 'gold') for r, z in ((1.58, -3.4), (1.39, -2.3), (1.30, -1.35))]; g.add(lathe([(1.5, -3.85), (1.2, -2.2), (.9, -.8)], 18)[0:2], 'black'); g.add(tube([[-.3, 0, -.6], [-.25, 0, -.1], [0, 0, .05], [.25, 0, -.1], [.3, 0, -.6]], .09, 6), 'bronze'); g.add(tube([[0, 0, -.8], [0, 0, -3.6]], .09, 6), 'iron'); g.add(ball(.36, 8, 6), 'iron', t=[0, 0, -3.8]); return g
def wheels4(n=9):
    """A row of prayer wheels under a little roof, along x."""
    g = Geo(7); L = n * 1.25; g.add(cbox(-L / 2 - .5, L / 2 + .5, -.2, .9, -3, .75, .06), 'wallw'); g.add(box(-L / 2 - .5, L / 2 + .5, .55, .9, .7, 2.9), 'wallo')
    for i in range(n): x = (i - (n - 1) / 2) * 1.25; g.add(lathe([(.05, .95), (.42, .98), (.44, 1.08), (.40, 1.15), (.40, 2.0), (.44, 2.07), (.42, 2.17), (.05, 2.2)], 14), 'gold' if i % 3 else 'trim', t=[x, .12, 0], rnd=.05); g.add(box(x + .56, x + .68, -.15, .6, .7, 2.6), 'timber')
    shed_roof(g, 3.0, L + 1.8, 2.75, .8, M=rotz(math.pi / 2), t=(.3, 0), seed=1, snow=.42); return g
def chorten4(seed):
    """Wayside chorten, 6 m."""
    g = Geo(seed); m = 'wallw' if seed % 3 else 'wallo'; z = 0.0
    for w, h in ((3.4, .8), (2.9, .9), (2.4, .4), (2.0, .35)): g.add(cbox(-w / 2, w / 2, -w / 2, w / 2, z - (2 if z == 0 else 0), z + h, .07), m); pillow(g, w * .96, w * .96, z + h - .02, .16, seed=seed, over=.06); z += h
    g.add(lathe([(.82, z), (1.02, z + .5), (.98, z + .95), (.66, z + 1.35), (.3, z + 1.45)], 18), 'wallw'); g.add(ball(1, 12, 5, (.80, .80, .30)), 'cap', t=[0, 0, z + 1.28]); g.add(cbox(-.32, .32, -.32, .32, z + 1.4, z + 1.95, .04), 'gold'); g.add(lathe([(.30, z + 1.95), (.10, z + 3.2), (.28, z + 3.3), (.26, z + 3.42), (.05, z + 3.5), (.02, z + 4.0)], 12), 'gold'); return g
def lamp_post4():
    """Stone lantern that lines the streets; small warm light."""
    g = Geo(9); g.add(cbox(-.35, .35, -.35, .35, -2, .3, .06), 'stone'); g.add(tube([[0, 0, .2], [0, 0, 1.7]], [.17, .13], 7), 'stone'); g.add(cbox(-.36, .36, -.36, .36, 1.65, 1.8, .04), 'stone'); g.add(cbox(-.17, .17, -.17, .17, 1.8, 2.2, .03), 'paper')
    [g.add(box(x - .05, x + .05, y - .05, y + .05, 1.8, 2.25), 'stone') for x in (-.26, .26) for y in (-.26, .26)]; g.add(lathe([(.58, 2.22), (.50, 2.34), (.16, 2.62), (.05, 2.85)], 8), 'stone'); g.add(ball(.5, 9, 4, (1, 1, .42)), 'cap', t=[0, 0, 2.42]); return g
def sang4():
    """White incense burner."""
    g = Geo(10); g.add(lathe([(1.15, -2), (1.1, .2), (.95, 1.2), (1.15, 1.9), (1.0, 2.5), (.5, 3.2), (.34, 3.9), (.2, 3.9), (.2, 3.0)], 18), 'wallw'); g.add(box(-.35, .35, -1.15, -.8, .4, 1.1), 'black'); g.add(ball(.2, 7, 4), 'lamp', t=[0, -1.0, .55]); g.smoke = np.array([0, 0, 3.9]); return g
def tent4(seed):
    """Caravan tent: dark yak hair or white cotton with blue appliqué, guyed out."""
    g = Geo(seed); m, r = ('wool', .33) if seed % 2 else ('cloth', .02); w, L, h = 5.2, 6.2, 2.9; n = 10; v = np.linspace(-1, 1, n * 2 + 1); u = np.linspace(-1, 1, 9); U, Vv = np.meshgrid(u, v, indexing='ij'); Z = h * (1 - np.abs(Vv) ** .8 * .88) - .25 * np.sin(np.abs(Vv) * math.pi) - .28 * (1 - U ** 2) * (1 - np.abs(Vv)); g.add(grid(np.stack([Vv * w / 2, U * L / 2, Z], -1)), m, rnd=r); g.add(grid(np.stack([Vv * w / 2, U * L / 2, Z + .04 + .20 * np.clip(1 - np.abs(Vv) ** 4, 0, 1) * ss(-.3, .5, np.sin(U * 4 + seed))], -1)), 'cap')
    for q in (-1, 1):
        g.add((np.array([[-w / 2, q * L / 2, .3], [w / 2, q * L / 2, .3], [0, q * L / 2, h]]), [np.array([[0, 1, 2]])]), m, rnd=r); g.add(rod([0, q * L / 2, -.5], [0, q * L / 2, h + .6], .07, 4), 'timber')
        for a in (-1, 0, 1): g.add(rod([q * w * .38, a * L / 2, 1.2], [q * (w / 2 + 2.0), a * L / 2 * 1.3, -.2], .025, 3), 'rope')
    g.add(box(-.5, .5, -L / 2 - .03, -L / 2, .2, 1.7), 'black'); return g
def cairn4(seed):
    rng = np.random.default_rng(seed); g = Geo(seed); z = -.3
    for i in range(9): r = .9 * (1 - i / 11); g.add(ball(r, 8, 5, (1, rng.uniform(.75, 1), .42)), 'rock', rotz(rng.uniform(0, 6)), [rng.normal(0, .05), rng.normal(0, .05), z + r * .35]); z += r * .62
    mast(g, [0, 0, z - .3], 3.4, rng); return g
def boulder4(seed):
    g = Geo(seed); crag(g, 2.6, 1.3, -1.2, 2.4, seed + 60, n=22, m=10, rough=1.4, ledges=1.3); return g
def fir4(seed):
    """Fir bowed under snow."""
    rng = np.random.default_rng(seed); g = Geo(seed); H = rng.uniform(9, 13); g.add(tube([[0, 0, -2], [0, 0, H * .5], [0, 0, H]], [.28, .18, .03], 6), 'bark'); n = 13
    for i in range(n):
        t = i / (n - 1); z = H * (.14 + .84 * t); R_ = (1 - t) ** .85 * H * .25 + .18; k = max(5, int(11 * (1 - t) + 5)); ph = rng.uniform(0, 6)
        for j in range(k):
            a = ph + j * TAU / k + rng.normal(0, .12); L = R_ * rng.uniform(.8, 1.15); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); w = L * .34; dr = -.42 * L; p0 = np.array([0, 0, z]); pts = [p0, p0 + d * L * .5 + [0, 0, dr * .30] + s * w, p0 + d * L + [0, 0, dr], p0 + d * L * .5 + [0, 0, dr * .30] - s * w]; V = np.array(pts); r = rng.random()
            g.add((np.r_[V, V[1:4] - [0, 0, .22 * L]], [np.array([[0, 3, 2, 1]]), np.array([[1, 2, 5, 4], [2, 3, 6, 5]])]), 'fir', rnd=r)
            if rng.random() < .80: c = p0 + d * L * .60 + [0, 0, dr * .46 + .05 * L]; M = np.c_[d + [0, 0, -.42], s, [.35 * d[0], .35 * d[1], 1]]; g.add(ball(1, 6, 4, (L * .42, w * .74, .13 * L + .05)), 'cap', M, c)
    g.add(ball(.3, 6, 4, (.7, .7, 1.5)), 'cap', t=[0, 0, H * .97]); return g
def icicles4(seed, w=4.0):
    """A fringe of icicles under a lip, wall behind at +y, top at z = 0."""
    rng = np.random.default_rng(seed); g = Geo(seed); n = 15
    for i in range(n): x = (i + rng.uniform(0, .9)) / n * w - w / 2; h = rng.gamma(2.0, .75) * (1.3 - abs(x) / w); r = .06 + .075 * h ** .6; z = np.linspace(0, 1, 5); g.add(lathe(np.c_[np.maximum(r * z ** .75, 1e-3) * (1 + .12 * np.sin(z * 14 + i)), -h * (1 - z)], 6), 'ice', t=[x, rng.uniform(-.3, .2), .12], rnd=rng.random())
    g.add(ball(1, 12, 5, (w * .53, .55, .34)), 'cap', t=[0, .05, .16]); return g
def fall4(seed, H=30.0, w=13.0):
    """Frozen waterfall: curtains of ice columns merged into steps, with a spilled skirt. Wall behind at +y, top at z=0."""
    rng = np.random.default_rng(seed); g = Geo(seed); nx, nz = 110, 96; u = np.linspace(-1, 1, nx); v = np.linspace(0, 1, nz); U, Vv = np.meshgrid(u, v, indexing='ij'); Z = -H * Vv; W_ = w * (.36 + .22 * Vv + .10 * np.sin(Vv * 9 + seed) * Vv); X = U * W_ + .5 * noise3(p3(Z * .1, U * 2, seed), 3).reshape(U.shape)
    col = ridged3(p3(X * .55, Z * .055, seed), 11, 3).reshape(U.shape); fine = noise3(p3(X * 1.9, Z * .22, seed + 3), 13).reshape(U.shape); st = Vv * 4.2 + .8 * noise3(p3(X * .25, Z * .03, seed), 17).reshape(U.shape); f = st - np.floor(st); step = ss(0, .35, f) * (1 - .55 * f)
    D = 1.4 + 1.9 * col + .35 * fine + 1.3 * step + 3.2 * ss(.82, 1, Vv) ** 2; D = D * np.clip(1 - np.abs(U) ** 6, 0, 1) ** .5; P = np.stack([X, -D + .9, Z], -1); g.add(grid(P[::-1]), 'ice', rnd='each')
    for i in range(46): x = rng.uniform(-.9, .9); k = rng.integers(0, 4); zz = -H * (k + .9) / 4.2 + rng.uniform(-1, 1); h = rng.uniform(1.0, 5.5); r = .10 + .07 * h ** .7; y = -2.6 - rng.uniform(0, 1.3); ix = int((x + 1) / 2 * (nx - 1)); zc = np.clip(int(-zz / H * (nz - 1)), 0, nz - 1); p = P[ix, zc]; g.add(lathe([(1e-3, -h), (r * .5, -h * .55), (r, -.05), (r * .5, .25)], 6), 'ice', t=p + [0, -.15, .2], rnd=rng.random())
    g.add(grid(np.stack(np.broadcast_arrays(np.linspace(-.46, .46, 14)[:, None] * w, 1.5 - np.linspace(0, 1, 6)[None] * 4.0, .35 - .9 * np.linspace(0, 1, 6)[None] ** 3 + .1 * np.sin(np.arange(14) * 1.7)[:, None]), -1)[::-1]), 'cap'); return g
def switch4(seed, H=30.0, w=13.0, n=6):
    """Switchback stair pinned to a cliff: flights, landings, struts, rails, lamps. Wall at y = 0, outside -y, foot at z = -H, head at z = 0."""
    g = Geo(seed); dz = H / n
    for i in range(n):
        s = 1 if i % 2 else -1; z0 = -H + i * dz; y = -2.4; a = np.array([-s * (w / 2 - 1.6), y, z0]); b = np.array([s * (w / 2 - 1.6), y, z0 + dz]); k = int(dz / .36); e = (b - a) / k
        for j in range(k): p = a + e * (j + .5); g.add(bar(p[0], y, p[2] + e[2] / 2, abs(e[0]) * 1.25, 1.9, .16), 'timber', rnd=.3 + .4 * (j % 3) / 3); j % 2 == 0 and g.add(ball(.5, 6, 3, (abs(e[0]) * 1.1, 1.7, .22)), 'cap', t=[p[0], y, p[2] + e[2] / 2 + .09])
        for yy in (y - .95, y + .9): g.add(tube([a + [0, yy - y, -.15], b + [0, yy - y, -.15]], .14, 4), 'timber')
        g.add(tube([a + [0, -.95, 1.15], b + [0, -.95, 1.15]], .055, 4), 'rope'); m = 7; [g.add(rod(a + (b - a) * q / m + [0, -.95, 0], a + (b - a) * q / m + [0, -.95, 1.25], .05, 4), 'timber') for q in range(m + 1)]
        L = np.array([s * (w / 2 - .4), -2.3, z0 + dz]); g.add(bar(*(L + [0, 0, -.1]), 2.9, 3.4, .28), 'timber', rnd=.5); pillow(g, 2.7, 1.2, z0 + dz + .02, .2, t=(L[0], L[1] - .9), seed=i, over=.03)
        for q in (-1.1, 1.1): g.add(rod(L + [q, -1.4, -.2], L + [q, 2.2, -3.4], .13, 4), 'timber')
        if i % 2 == 0: g.add(rod(L + [s * 1.2, -1.5, 0], L + [s * 1.2, -1.5, 2.3], .06, 4), 'timber'); g.add(cbox(-.2, .2, -.2, .2, 0, .5, .05), 'paper', t=L + [s * 1.2, -1.5, 2.2])
    s = 1 if (n - 1) % 2 else -1; cx = s * (w / 2 - 1.8)      # the head: a small deck let into the snow, rail on the drop side, two poles with flags
    for q in range(9): g.add(bar(cx - 2.0 + q * .5, .2, .02, .46, 4.2, .10), 'timber', rnd=.25 + .5 * ((q * 7) % 5) / 5)
    pillow(g, 3.6, 2.2, .06, .34, t=(cx + .2, 1.0), seed=3, over=.05)
    for q in (-1, 1): g.add(tube([[cx + q * 2.1, -1.8, -.2], [cx + q * 2.15, -1.8, 3.6]], .09, 5), 'timber'); g.add(tube([[cx + q * 2.1, -1.8, 1.15], [cx + q * 2.1, 2.2, 1.2]], .06, 4), 'timber'); g.add(rod([cx + q * 2.1, 2.2, -.3], [cx + q * 2.1, 2.2, 1.3], .08, 4), 'timber'); [g.add(box(cx + q * 2.12, cx + q * 2.12 + .75, -1.82, -1.79, 3.0 - .62 * z, 3.5 - .62 * z), 'flag', rnd=.1 + .2 * ((z + (q > 0) * 2) % 5)) for z in range(3)]
    return g
SPAN = .325 / MET
def bridge4(seed, L=SPAN):
    """Rope bridge along x, ends at z=0: planks, hand ropes, hangers, flags, stone piers."""
    rng = np.random.default_rng(seed); g = Geo(seed); sag = L * .095; f = lambda x: -sag * (1 - (2 * x / L) ** 2); n = int(L / .62); x = (np.arange(n) + .5) / n * L - L / 2
    for i, a in enumerate(x): g.add(bar(a, rng.normal(0, .05), f(a), .48, 2.3 + rng.normal(0, .12), .12), 'timber', roty(-8 * sag * a / L ** 2 * .5) if 0 else None, rnd=rng.random()); (i % 3 == 0) and g.add(ball(.5, 6, 3, (.5, 1.6, .14)), 'cap', t=[a, 0, f(a) + .08])
    k = 25; q = np.linspace(-L / 2, L / 2, k)
    for y in (-1.15, 1.15):
        top = np.c_[q, np.full(k, y * 1.12), f(q) + 1.45 + .55 * (2 * q / L) ** 4]; g.add(tube(top, .085, 5), 'rope'); g.add(tube(np.c_[q, np.full(k, y), f(q) - .06], .09, 5), 'rope'); [g.add(rod(top[i], [q[i], y, f(q[i]) - .05], .035, 3), 'rope') for i in range(0, k)]
        for i in range(int(L / .8)): a = (i + .5) * .8 - L / 2; zt = np.interp(a, q, top[:, 2]); sw = rng.normal(0, .12); g.add((np.array([[a - .3, y * 1.12, zt], [a + .3, y * 1.12, zt], [a + .3, y * 1.12 + sw, zt - .62], [a - .3, y * 1.12 + sw, zt - .62]]), [np.array([[0, 1, 2, 3]])]), 'flag', rnd=(i % 5) * .2 + .1)
    for s in (-1, 1):
        g.add(cbox(s * L / 2 - 1.4, s * L / 2 + 1.4, -2.2, 2.2, -5, .02, .1), 'stone'); pillow(g, 2.6, 4.2, 0, .12, t=(s * (L / 2 + .2), 0), seed=3, over=.05)
        for y in (-1.55, 1.55): g.add(cbox(s * L / 2 - .45, s * L / 2 + .45, y - .45, y + .45, -1, 3.0, .08), 'stone'); g.add(ball(.6, 8, 4, (1, 1, .5)), 'cap', t=[s * L / 2, y, 3.0]); g.add(rod([s * L / 2, y, 2.4], [s * (L / 2 + 4), y * 1.2, -.3], .08, 4), 'rope')
    return g
def flag_one(j):
    """One prayer flag hanging from z = 0, .62 wide along x, rippling. rnd picks the colour."""
    g = Geo(j); u, v = np.meshgrid(np.linspace(-.31, .31, 4), np.linspace(0, 1, 5), indexing='ij'); ph = j * 1.3; y = (.10 * np.sin(v * 3.6 + ph) + .07 * np.sin(u * 7 + v * 2 + ph * 2)) * v; g.add(grid(np.stack([u, y, -.70 * v], -1)), 'flag', rnd=(j % 5) * .2 + .1); return g

# ---------------------------------------------------------------- cards (x -1..1, z 0..1), facing -y
def card4(W, M, name): return W.mesh(f'card_{name}', np.array([[-1, 0, 0], [1, 0, 0], [1, 0, 1], [-1, 0, 1]], 'f4'), np.array([[0, 1, 2, 3]]), mats=(M[name],), proto=True)
