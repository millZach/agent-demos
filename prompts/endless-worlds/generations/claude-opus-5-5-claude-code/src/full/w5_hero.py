"""World 5 helper: the mount that holds the round tile, and the people of the plaza. Mount units: 1 = .158, the first radius outside the globe."""
from w5_kit import *
from w1_clock import polar, screw
U5 = .158
def safe(prof): p = np.asarray(prof, float); d = np.hypot(p[:, 0], p[:, 1]); assert d.min() >= .9999, f'mount reaches inside the globe: {d.min():.4f}'; return p
def turn(g, prof, mat, n=256): g.add(lathe(safe(prof)[::-1], n), mat, rnd=.5)      # listed from the inside out; faces look up
FLOOR_U = ZF / U5
def mount():
    g = Geo(51); f = -.2848      # built for a floor at f, then lowered so that the whole ball shows over it
    # bezel: a thin lip that hugs the glass, a twisted cord, a milled ring
    turn(g, [(.972, -.245), (1.0035, -.052), (1.010, -.040), (1.022, -.038), (1.031, -.046), (1.033, -.085)], 'mgold'); s = Geo().add(ball(.0150, 8, 6, (.62, 1.75, .9)), 'mgold', rotz(.62)); polar(g, s, 1.0455, 150, -.066); turn(g, [(1.033, -.085), (1.060, -.085)], 'mbrass'); turn(g, [(1.058, -.095), (1.060, -.066), (1.066, -.060), (1.084, -.060), (1.090, -.068), (1.092, -.110)], 'mgold'); polar(g, Geo().add(cbox(-.0030, .0030, -.010, .010, -.006, .0045, .0014), 'mgold'), 1.075, 220, -.060)
    # lapis enamel with a gold scroll, turquoise and garnet stones in collets
    turn(g, [(1.092, -.088), (1.188, -.122)], 'elapis'); n = 24; tl = -.034 / .096; z_at = lambda r: -.088 + (r - 1.092) * tl
    for k in range(n):
        a = k * TAU / n; r = 1.140; M = rotz(a); c = M @ [r, 0, z_at(r)]; rr = .0235 if k % 2 else .0165; T = M @ roty(math.atan(-tl)); g.add(lathe([(rr * 1.42, -.004), (rr * 1.42, .004), (rr * 1.22, .011), (rr * 1.02, .011), (rr * .98, .004)], 22), 'mgold', T, c); q = np.linspace(0, math.pi / 2, 7); g.add(lathe(np.c_[np.maximum(np.cos(q), 1e-3) * rr, .004 + np.sin(q) * rr * .62], 20), 'eturq' if k % 2 else 'egarnet', T, c)
        [g.add(ball(.0032, 6, 4), 'mgold', T, c + T @ [rr * 1.62 * math.cos(b), rr * 1.62 * math.sin(b), .004]) for b in np.arange(12 if k % 2 else 8) * TAU / (12 if k % 2 else 8)]
        for sg, way in ((-1, -1), (1, -1), (-1, 1), (1, 1)):      # vines that curl away to both sides and put out leaves
            t = np.linspace(0, 1, 16); aa = a + way * (.22 + .78 * t) * TAU / n / 2; rv = r + sg * .024 * np.sin(t * math.pi * 1.0) * (1 - .25 * t); P = np.c_[rv * np.cos(aa), rv * np.sin(aa), z_at(rv) + .0022]; g.add(tube(P, np.linspace(.0030, .0016, 16), 5), 'mgold'); 
            for j in (4, 8, 12): b = math.atan2(*(P[j] - P[j - 1])[[1, 0]]); g.add(ball(1, 6, 4, (.0095, .0042, .0026)), 'mgold', rotz(b + sg * way * .9), P[j] + rotz(b + sg * way * .9) @ [.008, 0, 0])
    turn(g, [(1.186, -.130), (1.188, -.108), (1.194, -.102), (1.206, -.102), (1.212, -.110), (1.213, -.150)], 'mgold'); polar(g, Geo().add(ball(.0062, 8, 5), 'mgold'), 1.200, 200, -.101)
    # engraved band, held by screws, with twelve small plaques
    turn(g, [(1.213, -.122), (1.325, -.150)], 'mgrave'); polar(g, Geo().put(screw(.0075, 'mgold')), 1.226, 48, -.1245, TAU / 96); polar(g, Geo().put(screw(.0075, 'mgold')), 1.312, 48, -.146, TAU / 96)
    for k in range(12):
        a = (k + .5) * TAU / 12; M = rotz(a) @ roty(.245); c = rotz(a) @ [1.269, 0, -.1345]; p = np.array([[math.cos(b) * q, math.sin(b) * q] for b, q in zip(np.arange(16) * TAU / 16, [.036, .0275] * 8)]); g.add(prism(p * 1.12, 0, .0065, p * 1.04), 'mgold', M, c); g.add(prism(p * .93, .006, .0085, p * .86), 'elapis', M, c); g.add(prism(p * .48, .008, .0125, p * .40), 'ebone', rotz(0) @ M, c); g.add(ball(.0062, 10, 6, (1, 1, .7)), 'egarnet', M, c + M @ [0, 0, .0125])
    turn(g, [(1.323, -.170), (1.325, -.136), (1.331, -.130), (1.341, -.130), (1.347, -.137), (1.349, -.180), (1.349, -.240)], 'mgold')
    # two rows of petals, the sunburst
    def petal(L, w, hump, mat): u, v = np.meshgrid(np.linspace(0, 1, 11), np.linspace(-1, 1, 9), indexing='ij'); wd = w * np.sin(np.clip(u * .86 + .14, 0, 1) * math.pi) ** .75; P = np.stack([u * L, v * wd, hump * np.sin(u * math.pi * .92) * (1 - v ** 2) + .006 * np.exp(-(v * 5) ** 2) * np.sin(u * math.pi) - .42 * u * L * .42 - .004 * np.abs(v) ** 3], -1); return Geo().add(grid(P[:, ::-1]), mat)
    for off, L, w, z, mat in ((.5, .200, .050, -.168, 'mbrass'), (0, .172, .046, -.150, 'mgold')):
        p = petal(L, w, .022, mat); a = (np.arange(36) + off) * TAU / 36; g.many(p, np.c_[1.340 * np.cos(a), 1.340 * np.sin(a), np.full(36, z)], a)
    turn(g, [(1.345, -.232), (1.470, -.262)], 'mgrave2'); turn(g, [(1.470, -.285), (1.472, -.246), (1.480, -.238), (1.502, -.238), (1.510, -.246), (1.512, -.268)], 'mgold'); a = np.arange(72) * TAU / 72; g.many(Geo().add(ball(.0105, 9, 6, (1, 1, .75)), 'mbrass'), np.c_[1.491 * np.cos(a), 1.491 * np.sin(a), np.full(72, -.238)]); turn(g, [(1.512, -.268), (1.540, -.268), (1.546, -.274), (1.548, f - .02)], 'mbrass')
    for k in range(8): a = (k + .5) * TAU / 8; g.add(cbox(-.030, .030, -.022, .022, -.03, .016, .006), 'mbrass', rotz(a), rotz(a) @ [1.525, 0, -.272]); g.put(screw(.011, 'mgold'), rotz(a), rotz(a) @ [1.525, 0, -.256])
    dz = FLOOR_U - f; o = Geo(52); o.put(g, None, [0, 0, dz])
    # the seat: a cove that hugs the ball well below its widest part, with a row of beads
    turn(o, [(.884, -.480), (.892, -.458), (.906, -.452), (.948, -.446), (.990, -.408), (1.0035, -.052 + dz)], 'mgold'); polar(o, Geo().add(ball(.0165, 10, 7), 'mbrass'), .932, 120, -.440); polar(o, Geo().add(ball(.0062, 7, 5), 'mgold'), .9735, 180, -.4205); return o
STAR_U = (math.log(U5 * 1.552), math.log(RI) - .001)
def star_band():
    """The first ring of mosaic round the mount: forty-eight twelve-pointed stars between two cords."""
    u0, u1 = STAR_U; w = u1 - u0; a = TAU / 48; b = (w - a) / 2; c = lambda d, n, ar: 'lapis' if d < .10 else 'bone' if d < .24 else 'turq' if d < .36 else 'terra' if d < .46 else 'ochre' if n > 4 else 'bone2'; S = twelve(a, math.radians(75), .0021, .0004, c, u0 + b, a, 0, a); n = 48; T = Tiles()      # one star, then its eleven neighbours
    for j in range(12): T.P += [p + [0, j * a] for p in S.P]; T.k += S.k; T.h += list(S.h)
    for x0, x1 in ((u0, u0 + b), (u1 - b, u1)): T.rows(x0 + .0004, x0 + b * .25, n, 'strap', 0, TAU / 4, .5); T.rows(x0 + b * .28, x0 + b * .72, n * 2, lambda j: 'lapis2' if j % 2 else 'amber', 0, TAU / 4, 0, lean=b * .4); T.rows(x0 + b * .75, x1 - .0004, n, 'strap', 0, TAU / 4, .5)
    return T
GAPS = [(-2.62, .23), (-.50, .20), (.95, .15)]      # angles and half widths of the stretches where the setters are still at work
def unfinished(c): a = [(abs((c[1] - g + math.pi) % TAU - math.pi), h) for g, h in GAPS]; return any(d < h * (1 + .25 * math.sin(c[0] * 90 + c[1] * 40) + .18 * math.sin(c[0] * 47 - c[1] * 71)) for d, h in a)

# ---------------------------------------------------------------- people
def arm(g, a, e, m, rnd, sk, r=.08): g.add(tube([a, e, m], [r, r * .82, r * .62], 6, caps=True), 'robe', rnd=rnd); g.add(ball(.06, 6, 4), 'skin', t=m, rnd=sk)
def head(g, p, seed, sk, r2, hat=None):
    p = np.asarray(p, float); g.add(ball(.14, 10, 7, (.9, 1, 1.12)), 'skin', t=p, rnd=sk); h = seed % 3 if hat is None else hat
    if h == 0: g.add(lathe([(.155, -.02), (.19, .06), (.17, .14), (.08, .20), (1e-4, .21)], 10), 'white', t=p)      # wound turban
    elif h == 1: g.add(lathe([(.15, .0), (.155, .07), (.11, .17), (1e-4, .19)], 9), 'robe', t=p, rnd=r2)
    else: g.add(ball(.155, 9, 6, (.95, 1, 1)), 'dark', t=p + [0, .03, .035])
def sit(seed, hat=None):
    """Sitting on a stool, in a turban or cap like everybody here (world 1's straw hats are pale discs from above)."""
    g = sitter(2 * seed + 1); rng = np.random.default_rng(seed); head(g, [0, -.02, 1.29], seed, rng.random(), rng.random(), [0, 1, 0, 2][seed % 4] if hat is None else hat); return g
def kneeler(seed, reach=.62, tool=True):
    """Somebody on their knees, leaning over the work in front of them (-y)."""
    rng = np.random.default_rng(700 + seed); g = Geo(seed); r1, r2, sk = rng.random(3); t = rng.uniform(.5, .8); top = np.array([0, -.50 * math.sin(t), .36 + .56 * math.cos(t)])
    for q in (-1, 1): g.add(tube([[q * .13, .10, .34], [q * .17, -.30, .13], [q * .15, .16, .07], [q * .14, .42, .06]], [.14, .12, .085, .06], 7), 'robe', rnd=r2)
    g.add(tube([[0, .10, .30], top * .55 + [0, .03, .14], top], [.21, .23, .19], 9, caps=True), 'robe', rnd=r1); g.add(tube([top, top + [0, -.09, .13]], .07, 6), 'skin', rnd=sk); head(g, top + [0, -.16, .22], seed, sk, r2)
    for q in (-1, 1): s = top + [q * .22, 0, -.03]; m = np.array([q * rng.uniform(.06, .26), -reach - rng.uniform(0, .14), .07 if q < 0 or not tool else .20]); arm(g, s, (s + m) / 2 + [q * .10, 0, .02], m, r1, sk)
    if tool: g.add(rod(m + [0, .10, .04], m + [0, -.14, .0], .016, 5), 'wood'); g.add(cbox(-.09, .09, -.03, .03, -.03, .03, .008), 'iron', t=m + [0, -.14, 0])
    return g
def dervish(seed):
    """White skirt flung out flat, one palm up and one down, tall felt hat."""
    g = Geo(seed); n = 40; a = np.arange(n) * TAU / n; rows = []
    for k, (r, z, w) in enumerate(((.15, 1.06, 0), (.21, .92, .004), (.32, .74, .02), (.46, .55, .05), (.60, .39, .08), (.69, .29, .10), (.70, .26, .10))): rows.append(np.c_[r * np.cos(a), r * np.sin(a), z + w * np.sin(a * 7 + k * .35 + seed)])
    cut = [(0, 5, 'white', 0), (4, 7, 'coat', (.42, .2, .78, .30, .62)[seed % 5])] if seed % 2 else [(0, 3, 'coat', .1 + .13 * seed), (2, 4, 'white', 0), (3, 6, 'coat', .1 + .13 * seed), (5, 7, 'white', 0)]; [g.add(grid(np.array(rows[i:j][::-1]), wrap_v=True), m, rnd=q) for i, j, m, q in cut]; g.add(tube([[0, 0, .02], [0, 0, .55], [0, 0, .95]], [.10, .12, .14], 8), 'white'); g.add(lathe([(.18, .98), (.20, 1.15), (.24, 1.36), (.17, 1.46), (.07, 1.51)], 10), 'robe', np.diag([1, .72, 1]), rnd=(.42, .2, .78, .30, .62)[seed % 5]); g.add(lathe([(.175, 1.0), (.185, 1.03), (.18, 1.09)], 10), 'robe', rnd=.25); g.add(tube([[0, 0, 1.46], [.02, 0, 1.6]], .06, 6), 'skin', rnd=.6); g.add(ball(.135, 10, 7, (.9, 1, 1.12)), 'skin', t=[.05, 0, 1.69], rnd=.6); g.add(lathe([(.135, 1.75), (.125, 1.95), (.105, 2.06), (1e-3, 2.08)], 10), 'hide', t=[.06, 0, 0], rnd=.15)
    for q, hz in ((-1, .34), (1, -.10)): s = np.array([q * .21, 0, 1.37]); e = s + [q * .34, -.05, .05 + hz * .35]; m = e + [q * .27, .03, hz * .9]; g.add(tube([s, e, m], [.085, .075, .065], 6), 'white'); g.add(ball(.055, 6, 4), 'skin', t=m + [q * .04, 0, .02], rnd=.6)
    return g
def dancer(seed):
    """One link of a round dance: arms out to the neighbours at both sides, one knee up, facing -y."""
    rng = np.random.default_rng(800 + seed); g = Geo(seed); r1, r2, sk = rng.random(3); n = 24; a = np.arange(n) * TAU / n; up = seed % 2; rows = [np.c_[r * np.cos(a) * 1.0, r * .84 * np.sin(a), z + w * np.sin(a * 5 + seed)] for r, z, w in ((.52, .22, .05), (.44, .45, .03), (.30, .75, .01), (.18, 1.02, 0))]; g.add(grid(np.array(rows), wrap_v=True), 'robe', rnd=r1); g.add(lathe([(.17, 1.0), (.20, 1.2), (.25, 1.38), (.17, 1.47), (.07, 1.52)], 10), 'robe', np.diag([1, .7, 1]), rnd=r2)
    for q in (-1, 1): g.add(tube([[q * .10, 0, .45], [q * .11, -.18 if q > 0 and up else .02, .24], [q * .11, -.10 if q > 0 and up else .0, .06]], [.07, .06, .045], 6), 'skin', rnd=sk); arm(g, np.array([q * .24, 0, 1.38]), np.array([q * .50, 0, 1.22]), np.array([q * .76, 0, 1.34]), r2, sk, .075)
    g.add(tube([[0, 0, 1.46], [0, 0, 1.6]], .06, 6), 'skin', rnd=sk); head(g, [0, -.01, 1.70], seed, sk, r1, seed % 3); return g
def drummer(seed):
    g = sit(seed); q = Geo(); q.add(lathe([(.23, 0), (.27, .16), (.26, .34)], 14), 'wood'); q.add(lathe([(.26, .34), (1e-3, .35)], 14), 'white'); g.put(q, None, [0, -.50, .36]); return g
def camel(seed, rider=None, load=True):
    """Dromedary with its load, walking towards -y."""
    rng = np.random.default_rng(300 + seed); g = Geo(seed); m = 'camel'; g.add(ball(1, 14, 9, (.40, .98, .50)), m, t=[0, 0, 1.55]); g.add(ball(1, 10, 7, (.27, .42, .36)), m, t=[0, .08, 2.02]); g.add(tube([[0, -.80, 1.55], [0, -1.22, 1.42], [0, -1.55, 1.72], [0, -1.68, 2.18], [0, -1.74, 2.36]], [.27, .20, .15, .12, .11], 8), m); g.add(tube([[0, -1.66, 2.42], [0, -1.92, 2.38], [0, -2.16, 2.27]], [.13, .115, .075], 7, caps=True), m); [g.add(ball(.05, 5, 4, (.5, .5, 1.2)), m, t=[q * .09, -1.66, 2.56]) for q in (-1, 1)]; g.add(tube([[0, .92, 1.65], [0, 1.06, 1.35], [0, 1.04, 1.0]], [.05, .03, .04], 5), m)
    for x, y, s in ((-.20, -.62, -.26), (.20, -.62, .22), (-.20, .62, .24), (.20, .62, -.24)): g.add(tube([[x, y, 1.45], [x, y + s * .35, .88], [x, y + s * .75 + .04, .80], [x, y + s, .10], [x, y + s - .05, .0]], [.17, .10, .085, .055, .09], 6), m)
    r = rng.random(); u, v = np.meshgrid(np.linspace(-1.15, 1.15, 9), np.linspace(-.58, .66, 5)); g.add(grid(np.stack([.46 * np.sin(u), v, 1.60 + .56 * np.cos(u) + .18 * np.exp(-((v - .08) * 3) ** 2) * np.cos(u)], -1)), 'cloth', rnd=r)
    if load:
        for q in (-1, 1): g.add(ball(1, 9, 6, (.26, .46, .40)), str(rng.choice(['sack', 'cloth', 'sack'])), t=[q * .58, .06, 1.62], rnd=rng.random()); g.add(tube([[q * .56, -.42, 2.02], [q * .56, .58, 2.02]], .13, 7, caps=True), 'cloth', rnd=rng.random())
        g.add(tube([[-.3, .06, 2.44], [.3, .06, 2.44]], .16, 8, caps=True), 'cloth', rnd=rng.random())
    if rider is not None: g.put(rider, np.eye(3), [0, .0, 1.92], rshift=rng.random())
    return g
def bird(seed):
    """A hawk gliding along -y, wings spread, tips up."""
    g = Geo(seed); g.add(ball(1, 8, 6, (.10, .30, .09)), 'bird', rnd=.4); g.add(ball(.075, 7, 5), 'bird', t=[0, -.32, .03], rnd=.2); g.add((np.array([[-.05, .22, 0], [.05, .22, 0], [.15, .56, .01], [-.15, .56, .01]]), [np.array([[0, 1, 2, 3]])]), 'bird', rnd=.45)
    for q in (-1, 1): P = np.array([[[0, -.16, .03], [q * .36, -.24, .10], [q * .72, -.16, .15], [q * 1.02, .06, .22]], [[0, .14, .02], [q * .36, .10, .09], [q * .70, .13, .14], [q * .98, .22, .21]]], float); g.add(grid(P if q > 0 else P[:, ::-1] * 1.0), 'bird', rnd=.42)
    return g
def kite(seed):
    """A paper kite with a ribbon tail, about 2 m across, flat side down, tail towards +y."""
    g = Geo(seed); r = (seed * .137) % 1; P = np.array([[0, -1.0, 0], [.8, 0, .1], [0, 1.0, 0], [-.8, 0, .1]]); c = np.array([0, 0, .16]); g.add((np.r_[P, [c]], [np.array([[0, 1, 4], [2, 3, 4]])]), 'cloth', rnd=r); g.add((np.r_[P, [c]], [np.array([[1, 2, 4], [3, 0, 4]])]), 'cloth', rnd=(r + .4) % 1); [g.add(rod(a, b, .02, 4), 'wood') for a, b in ((P[0], P[2]), (P[1], P[3]))]; t = np.linspace(0, 1, 18); C = np.c_[.28 * np.sin(t * 11) * t, 1.0 + t * 4.2, -.9 * t + .15 * np.sin(t * 8)]; g.add(grid(np.stack([C - [.07, 0, 0], C + [.07, 0, 0]])), 'cloth', rnd=(r + .2) % 1); return g

# ---------------------------------------------------------------- work and play on the quiet rings, in metres, front towards the globe (-y)
def heap(g, x, y, r, rng, mats=('tq', 'lp', 'bn', 'goods'), n=70, s=.10):
    m = str(rng.choice(mats)); c = Geo().add(cbox(-s / 2, s / 2, -s / 2, s / 2, 0, s * .45, .012), m); a = rng.uniform(0, TAU, n); q = r * rng.random(n) ** .8; z = np.maximum(0, (r - q) * .55) * rng.random(n); R_ = np.array([rotz(b) @ rotx(e) for b, e in zip(rng.uniform(0, 6, n), rng.normal(0, .4, n))]); g.many(c, np.c_[x + q * np.cos(a), y + q * np.sin(a), z], R_)
def basket(g, x, y, rng, m='goods'): g.add(lathe([(.18, 0), (.27, .16), (.28, .24), (.24, .23), (.2, .12)], 12), 'straw', t=[x, y, 0]); heap(g, x, y, .18, rng, (m,), 24, .09);
def setters(seed):
    """Tile setters at the edge of the finished work: kneeling men, sorted heaps, a chalk line, a level, tea."""
    rng = np.random.default_rng(seed); g = B(seed); [g.put(kneeler(seed * 5 + i, .62, i % 2 == 0), rotz(rng.normal(0, .35)), [x, rng.uniform(-.2, .35), 0], rshift=rng.random(), remap={'robe': 'coat'}) for i, x in enumerate((-1.3, .1, 1.4))]; [heap(g, x, y, rng.uniform(.26, .42), rng, (m,)) for x, y, m in ((-.7, -.55, 'lp'), (.75, -.7, 'tq'), (-1.9, .1, 'bn'), (2.1, -.3, 'goods'), (.7, .95, 'lp'))]; basket(g, -.5, .9, rng); basket(g, 1.8, .9, rng, 'tq'); g.add(cbox(-.5, .5, -.06, .06, 0, .09, .012), 'wood', rotz(.4), [.6, -1.25, 0]); g.add(lathe([(.10, 0), (.16, .12), (.10, .26), (.05, .30), (.06, .34)], 10), 'mbrass', t=[-1.0, 1.15, 0]); return g
def cutter(seed):
    """A tile cutter at a low bench, chipping shapes from glazed squares."""
    rng = np.random.default_rng(seed); g = B(seed); g.put(sit(seed), None, [0, .35, 0]); g.add(cbox(-.55, .55, -.70, -.30, .0, .42, .03), 'wood'); [g.add(cbox(-.16, .16, -.16, .16, z, z + .035, .006), m, rotz(rng.normal(0, .2)), [x, -.5, 0]) for x, m in ((-.3, 'tq'), (.28, 'lp')) for z in np.arange(.42, .42 + .04 * rng.integers(2, 7), .04)]; [heap(g, x, y, .28, rng) for x, y in ((-.9, -.4), (.95, -.5), (-.6, .9))]; basket(g, .8, .6, rng); return g
def potter(seed, P):
    """Potters: a wheel, a domed kiln with a fire in its mouth, boards of drying pots."""
    rng = np.random.default_rng(seed); g = B(seed); pots = [Geo(i).add(lathe(np.array(p) * rng.uniform(.8, 1.2), 12), 'pot', rnd=rng.random()) for i, p in enumerate(([(.10, 0), (.24, .22), (.20, .42), (.09, .52), (.13, .60), (.10, .60)], [(.12, 0), (.26, .10), (.30, .20), (.26, .20)], [(.09, 0), (.17, .16), (.19, .34), (.10, .50), (.07, .62), (.11, .70), (.08, .70)]))]
    g.put(sit(seed), None, [0, .4, 0]); g.add(cyl(.36, .30, .38, 16), 'wood', t=[0, -.35, 0]); g.add(cyl(.07, 0, .32, 6), 'wood', t=[0, -.35, 0]); g.put(pots[0], None, [0, -.35, .38]); q = np.linspace(0, 1.35, 8); g.add(lathe(np.r_[[(1.05, 0)], np.c_[np.cos(q) * 1.05, .45 + np.sin(q) * 1.15], [(.16, 1.72), (.13, 1.5)]], 18), 'mud', t=[2.0, .9, 0]); L, Rr = persian(.6, .62, 6); g.add(pane(L, Rr, -1.07), 'ember', rotz(-.5), [2.0, .9, .05]); g.add(trim(L, Rr, [(0, .05), (0, -.1), (.12, -.1), (.14, .1)]), 'mud', rotz(-.5), np.array([2.0, .9, .05]) + rotz(-.5) @ [0, -1.04, 0])
    for j, y in enumerate((-.9, -.3, .3, .9)): g.add(cbox(-2.9, -.9, y - .17, y + .17, .02, .08, .01), 'wood'); g.many(pots[j % 3], np.c_[np.linspace(-2.7, -1.1, 5), np.full(5, y), np.full(5, .08)], rng.uniform(0, 6, 5), rng.uniform(.75, 1.0, 5))
    g.put(P[4], rotz(1.2) * 1.0, [1.0, -1.2, 0], rshift=.4); return g
def washers(seed, P):
    """Carpets being washed: one under the brushes, the rest laid out to dry in the sun, one on a frame."""
    rng = np.random.default_rng(seed); g = B(seed); carpet(g, 2.0, 3.0, rotz(.04), [0, -.4, .02], rng); g.add(prism(ngon(18, 1.0) * [1.5, 2.0] + rng.normal(0, .05, (18, 2)), -.02, .012), 'pool', t=[0, -.4, 0]); [g.put(kneeler(seed * 3 + i, .5, True), rotz(a), [x, y, 0], rshift=rng.random()) for i, (x, y, a) in enumerate(((-1.45, -.6, math.pi / 2), (1.45, .1, -math.pi / 2), (.1, 1.75, 0.0)))]
    for x, y in ((-3.6, -.9), (-3.5, 1.5), (3.7, -.7), (3.6, 1.7)): carpet(g, rng.uniform(1.5, 1.9), rng.uniform(1.9, 2.3), rotz(rng.normal(0, .08) + math.pi / 2 * (rng.random() < .5)), [x, y, .02], rng)
    g.put(P[4], rotz(2.2), [2.4, -1.6, 0], rshift=.7); g.add(lathe([(.16, 0), (.2, .3), (.21, .34), (.17, .3)], 10), 'wood', t=[-1.1, 1.3, 0]); return g
def band_(seed):
    """Musicians on a carpet."""
    rng = np.random.default_rng(seed); g = B(seed); carpet(g, 4.2, 2.2, np.eye(3), [0, .2, .0], rng); [g.put(drummer(seed * 7 + i), rotz((x * .2)), [x, .25 + .12 * x * x, 0], rshift=rng.random()) for i, x in enumerate((-1.5, -.5, .5, 1.5))]; return g
def seated(seed, n=7):
    """Onlookers on the ground in two rows."""
    rng = np.random.default_rng(seed); g = B(seed)
    for i in range(n): x = (i - (n - 1) / 2) * .78 + rng.normal(0, .08); q = sit(seed * 11 + i) if i % 3 == 0 else kneeler(seed * 11 + i, .34, False); g.put(q, rotz(rng.normal(0, .25)), [x, rng.uniform(-.1, .1) + .75 * (i % 2), 0], rshift=rng.random())
    return g
def lantern(seed):
    g = Geo(seed); g.add(lathe([(.30, 0), (.30, .12), (.10, .25), (.07, 2.5), (.16, 2.6)], 10), 'mbrass'); g.add(lathe([(.16, 2.6), (.26, 2.9), (.16, 3.25)], 8), 'glass', rnd=.5); g.add(lathe([(.20, 3.2), (.06, 3.5), (.02, 3.8)], 8), 'mbrass'); return g
def tent(seed):
    """Black goat-hair tent, long and low, open on one side."""
    rng = np.random.default_rng(seed); g = B(seed); u, v = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 9)); z = 2.5 * (1 - .72 * np.abs(v) ** 1.3) * (1 - .30 * np.abs(u) ** 3) + .28 * np.cos(u * math.pi * 2.0) * (1 - np.abs(v)); g.add(grid(np.stack([u * 4.6, v * 2.9, z], -1)), 'hide' if seed % 3 else 'cloth', rnd=np.where(np.tile(np.arange(16) % 5 == 2, 8), .6, .55 if seed % 3 else .1)); [g.add(rod([x, y, 0], [x, y, 2.6 - .7 * abs(y)], .06, 4), 'wood') for x in (-4.4, -2.2, 0, 2.2, 4.4) for y in (-1.0, 1.0)]; carpet(g, 3.4, 2.2, np.eye(3), [0, 0, .02], rng); [g.add(rod([s * 4.5, y, 1.5], [s * 6.2, y * 1.5, 0], .025, 3), 'iron') for s in (-1, 1) for y in (-2.4, 0, 2.4)]; [g.add(ball(.4, 7, 5, (1.2, .8, .65)), 'sack', t=[rng.uniform(-3.5, 3.5), rng.uniform(1.2, 2.2), .25]) for _ in range(7)]; return g
