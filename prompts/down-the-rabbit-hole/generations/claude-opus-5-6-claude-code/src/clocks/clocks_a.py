"""Clocks 1 to 5."""
from clib import *
import clib
M = {}
INFO = {}


def coll(n):
    c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); INFO[n] = []; return c


def ang(h, m, s=0): return dict(hour=360 * ((h % 12) + m / 60) / 12, minute=6 * (m + s / 60), second=6 * s)


def handpart(half, holes=(), t=.0012, sc=1., n=5, b=.0002):
    o = [(x * sc, z * sc) for x, z in spline(half, n)]; L = [mir(o)]
    for h in holes:
        q = [(x * sc, z * sc) for x, z in spline(h, n, True)]; L.append(q)
        if min(x for x, z in q) > 0: L.append([(-x, z) for x, z in q][::-1])
    return plate(L, t, b, 'z', ang=40)


def add_hand(asset, part, body, col, shape, pos, deg, mat, boss=None, bm='brass', note=''):
    b = Builder(); b.add(shape.at(*pos), M[mat])
    if boss: r, l = boss; b.add(yax(lathe([(0, l), (r * .55, l * .96), (r * .9, l * .6), (r, l * .1), (r, 0)], 20)).at(*pos), M[bm])
    o = b.make(f'{asset}__{part}', col, body, pos, (0, rad(deg), 0), ao=0); INFO[asset].append(dict(object=o.name, axis='local Y', note=note or f'{part} hand. rotation_euler[1]: 0 = XII, positive = clockwise from the front. one turn = 2 pi')); return o


def add_pend(asset, body, col, b, pivot, note, deg=1.4):
    o = b.make(f'{asset}__pendulum', col, body, pivot, (0, rad(deg), 0), ao=0); INFO[asset].append(dict(object=o.name, axis='local Y', note=note)); return o


def frame2d(b, x0, x1, z0, z1, y, prof, mat): return b.add(mould([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], prof, True).rot('X', 90).at(0, y, 0), mat)


def bob(r, t, seg=56, bead_=True):
    P = [(0, 0)] + [(r * math.sin(PI / 2 * i / 10), t / 2 * (1 - math.cos(PI / 2 * i / 10))) for i in range(1, 10)]   # lens
    f = [(r * k / 10, t / 2 * math.sqrt(max(0, 1 - (k / 10) ** 2.4))) for k in range(0, 11)]; prof = [(q[0], -q[1]) for q in f[:-1]] + [(r, -.0008), (r * 1.004, 0), (r, .0008)] + [q for q in f[:-1]][::-1]
    return yax(lathe(prof, seg, 50))


def twistcol(h, r, turns, hand=1, seg=28, n=None):
    n = n or int(turns * 26); t = np.arange(seg) / seg * 2 * PI; z = np.linspace(0, 1, n); TT, ZZ = np.meshgrid(t, z, indexing='ij'); en = np.minimum(1, np.minimum(ZZ, 1 - ZZ) * 14); k = .56 + .44 * np.abs(np.cos(TT - hand * ZZ * turns * PI)) ** .8; k = en * k + (1 - en) * .80
    V = np.stack([r * k * np.cos(TT), r * k * np.sin(TT), ZZ * h], -1).reshape(-1, 3); f = grid(seg, n, closeu=True); fi = np.arange(len(f)) // (n - 1); fj = np.arange(len(f)) % (n - 1)
    uv = np.stack([(np.stack([fj, fj, fj + 1, fj + 1], 1) / n * h).ravel(), (np.stack([fi, fi + 1, fi + 1, fi], 1) / seg * 6.28 * r).ravel()], 1); p = Part(V, f.ravel(), np.full(len(f), 4), uv=uv + rng.random(2)); p.e = np.clip((k.ravel() - .93) / .07, 0, 1) * .5; return p.auto(80)


def column_ends(r): return [(r * .6, 0), (r * 1.45, 0), (r * 1.5, .003), (r * 1.45, .006), (r * 1.2, .008), (r * 1.15, .011), (r * 1.3, .013), (r * 1.3, .016), (r * 1.0, .019), (r * .9, .022), (r * .6, .022)]


def ball_finial(h, r, seg=28):
    return lathe([(0, 0), (r * .8, 0), (r * .82, h * .06), (r * .5, h * .11), (r * .32, h * .17), (r * .36, h * .21)] + [(r * math.sin(rad(a)), h * .50 - h * .30 * math.cos(rad(a))) for a in range(20, 165, 12)] + [(r * .26, h * .82), (r * .32, h * .85), (r * .14, h * .90), (r * .10, h * .96), (0, h)], seg)


def book(p, cx=0, ou=0., ov=0.): q = p.v[p.l]; p.uv = np.stack([np.abs(q[:, 0] - cx) + ou + q[:, 1] * .3, q[:, 2] + ov], 1); return p


def skin(x0, x1, z0, z1, y, hole, ou, ov, c=.008):
    """one sheet of figured veneer, folded like a book about x=0, with a round hole whose ragged edge hides under the brass ring"""
    nx = 2 * int(round((x1 - x0) / c / 2)) + 1; nz = int((z1 - z0) / c) + 1; X, Z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz), indexing='ij'); f = grid(nx, nz); r = np.hypot(X.ravel() - hole[0], Z.ravel() - hole[1]); f = f[(r[f] > hole[2]).all(1)]
    p = Part(np.stack([X.ravel(), np.full(X.size, y), Z.ravel()], 1), f.ravel(), np.full(len(f), 4), nor=np.tile((0., -1., 0.), (len(f) * 4, 1)), tone=1.); return book(p, 0, ou, ov)


def crossband(b, x0, x1, z0, z1, y, w, mat, line='string', pr=.0009, hole=None):
    """border strips of veneer laid across, with a fine pale line on the inside"""
    for a, c in ((z0, z0 + w), (z1 - w, z1)): b.add(rbox(x0, x1, y - pr, y + .002, a, c, .0004, 'z'), M[mat])
    for a, c in ((x0, x0 + w), (x1 - w, x1)): b.add(rbox(a, c, y - pr, y + .002, z0 + w, z1 - w, .0004, 'x'), M[mat])
    if line:
        l = .0022; i = w
        for a in (z0 + i, z1 - i - l): b.add(rbox(x0 + i, x1 - i, y - pr * .9, y + .002, a, a + l, .0002, 'x'), M[line])
        for a in (x0 + i, x1 - i - l): b.add(rbox(a, a + l, y - pr * .9, y + .002, z0 + i, z1 - i, .0002, 'z'), M[line])


def escutcheon(b, x, z, y, s=1., mat='brass'):
    L = [(x + a * s, z + c * s) for a, c in spline(mir([(0, -.024), (.004, -.020), (.010, -.014), (.007, -.006), (.012, .002), (.009, .012), (.004, .016), (.0045, .021), (0, .026)])[:-1] if False else mir([(0, -.024), (.004, -.020), (.010, -.014), (.007, -.006), (.012, .002), (.009, .012), (.004, .016), (.0045, .021), (0, .026)]), 3, True)]
    k = [(x + a * s, z + c * s) for a, c in [(-.0011, -.008), (.0011, -.008), (.0014, .000), (.0026, .003), (.0014, .0058), (-.0014, .0058), (-.0026, .003), (-.0014, 0)]]
    b.add(plate([L, k], .0012, .0003).at(0, y - .0005, 0), M[mat]); b.add(rbox(x - .004 * s, x + .004 * s, y - .0003, y + .0004, z - .01 * s, z + .008 * s, .0001), M['black'])


def fretloops(x0, x1, z0, z1, n):
    L = [rect(x0, x1, z0, z1)]; w = (x1 - x0) / n; h = z1 - z0; c = (z0 + z1) / 2
    for i in range(n):
        x = x0 + (i + .5) * w; L.append([(x + w * .36 * math.sin(a) * (1 + .25 * math.cos(4 * a)), c + h * .33 * math.cos(a) * (1 + .25 * math.cos(4 * a))) for a in np.arange(20) / 20 * 2 * PI])
        if i:
            x = x0 + i * w
            for s in (-1, 1): L.append(circle(h * .085, 10, (x, c + s * h * .28)))
    return L


def dial_square(b, cx, cz, half, y, mat, ri, ro, name, sec=None, spand=True, depth=1.0):
    """brass plate with raised chapter ring (all share one drawing), cast corners screwed on"""
    b.add(rbox(cx - half, cx + half, y, y + .0025, cz - half, cz + half, .0006).planar(cx, cz, half), M[mat])
    def rg(r0, r1, h, c=(0, 0)): b.add(yax(lathe([(r0 * half, 0), (r0 * half, h - .0003), (r0 * half + .0003, h), (r1 * half - .0003, h), (r1 * half, h - .0003), (r1 * half, 0)], 128, 30)).at(cx + c[0] * half, y, cz + c[1] * half).planar(cx, cz, half), M[mat])
    rg(ri, ro, .0022)
    if sec: rg(sec[0], sec[1], .0016, (0, .335))
    if spand:
        for k in range(4):
            p = relief(name, half * .97, depth); a = [0, 90, 180, 270][k]; p.at(-half * .97, 0, -half * .97).rot('Y', a).at(cx, y - .0002, cz); b.add(p, M['gilt'])


# ------------------------------------------------------------------ 1
HOUR1 = [(0, -.009), (.0065, -.0065), (.009, 0), (.0065, .0065), (.0028, .010), (.0024, .018), (.006, .022), (.0135, .030), (.015, .038), (.010, .046), (.005, .049), (.0105, .054), (.009, .061), (.0035, .066), (.0018, .074), (.0009, .086), (0, .088)]
HOUR1H = [[(.0022, .027), (.007, .0305), (.0105, .0375), (.006, .0425), (.0022, .043)], [(.0016, .0525), (.006, .0565), (.0045, .0605), (.0016, .061)]]
MIN1 = [(0, -.007), (.005, -.005), (.007, 0), (.005, .005), (.0024, .009), (.0021, .016), (.0058, .021), (.0064, .027), (.0026, .034), (.0019, .042), (.0015, .09), (.0009, .121), (0, .1225)]
SEC1 = [(0, -.012), (.0016, -.011), (.0009, -.005), (.0024, -.002), (.0024, .002), (.0009, .005), (.0006, .025), (0, .0285)]


def xg(*a, **k):
    p = mould(*a, **k); p.uv = p.uv[:, ::-1].copy(); return p


def longcase_walnut():
    A = 'CLK_longcase_walnut'; C = coll(A); b = Builder(); W = M['walnut']; yb = .1175; yf = -.1175; yT = -.0725
    # base
    b.add(rbox(-.21, .21, yf, yb, .02, .475, .003, 'z'), W); b.add(xg(sides3(.42, yf, yb), chain(('z', .062), ('o', -.003), bead(.008), [(0, 0), (-.004, .002), (-.008, .008), (-.0085, .014)], o0=.013)), W)
    b.add(rbox(-.21, .21, yb - .012, yb, 0, .03, .001), M['inside'])
    q = rbox(-.158, .158, yf - .0010, yf + .002, .137, .413, .0005, 'z', cut=.04); b.add(book(q, 0, .31, .12), M['burr']); crossband(b, -.195, .195, .10, .45, yf, .034, 'walnut'); b.add(rbox(-.2095, .2095, yf - .0004, yf + .002, .078, .474, .0003, 'x'), W)
    ci = lambda h, o, n=8: [(-o * math.sin(PI / 2 * i / n), h * (1 - math.cos(PI / 2 * i / n))) for i in range(n + 1)]
    b.add(xg(sides3(.33, yT, yb), chain(('z', .006), ('o', -.004), ci(.040, .036), ('o', -.002), bead(.007), ('o', -.003), o0=.052, z0=.473)), W); b.add(rbox(-.21, .21, yf + .001, yb, .468, .476, .002), W)
    # trunk, hollow
    for s in (-1, 1): b.add(rbox(min(s * .165, s * .151), max(s * .165, s * .151), yT, yb, .47, 1.47, .002, 'z'), W); b.add(rbox(min(s * .152, s * .127), max(s * .152, s * .127), yT, yT + .016, .47, 1.47, .0008, 'z'), W)
    b.add(rbox(-.151, .151, yb - .010, yb, .47, 1.90, .001, 'z'), M['inside']); b.add(rbox(-.13, .13, yT, yT + .016, .47, .572, .0008, 'x'), W); b.add(rbox(-.13, .13, yT, yT + .016, 1.398, 1.47, .0008, 'x'), W); b.add(rbox(-.15, .15, yT, yb, .47, .482, .001), M['inside'])
    # door with the round glass
    zL = .775; yD = yT - .003; d = plate([rect(-.1245, .1245, .5745, 1.3955), circle(.054, 56, (0, zL))], .018, .0006).at(0, yD + .009, 0); b.add(d, W); b.add(skin(-.1205, .1205, .5785, 1.3915, yD - .0003, (0, zL, .0545), .07, .43), M['burr']); crossband(b, -.1205, .1205, .5785, 1.3915, yD, .021, 'walnut')
    frame2d(b, -.1245, .1245, .5745, 1.3955, yT, [(-.004, 0), (-.004, .0045)] + [(-.004 + .010 * (1 - math.cos(PI * i / 8)) / 2, .0045 + .0045 * math.sin(PI * i / 8)) for i in range(1, 8)] + [(.006, .003), (.006, 0)], W)
    b.add(yax(lathe([(.0535, -.004), (.0535, .002), (.0545, .005), (.058, .0065), (.0620, .0052), (.0645, .0022), (.0665, .0016), (.0670, 0)], 72)).at(0, yD, zL), M['brass'])
    escutcheon(b, -.106, 1.00, yD - .001, .8)
    for z in (.70, 1.27): b.add(tube([(.1295, yT - .006, z - .018), (.1295, yT - .006, z + .018)], .0028, 10), M['brass'])
    # throat and hood
    b.add(xg(sides3(.33, yT, yb), chain(bead(.007), ('o', .002), cavetto(.034, .034), ('o', .004), ('z', .005), o0=.002, z0=1.446)), W)
    b.add(rbox(-.212, .212, -.1300, yb, 1.490, 1.535, .003, 'x'), W); b.add(xg(sides3(.424, -.130, yb), chain(('z', .006), ovolo(.010, .004), ('z', .004), ogee(.014, -.006), o0=.001, z0=1.496)), W)
    for s in (-1, 1): b.add(rbox(min(s * .204, s * .190), max(s * .204, s * .190), -.105, yb, 1.535, 1.90, .002, 'z'), W); b.add(rbox(min(s * .2055, s * .2030), max(s * .2055, s * .2030), -.06, .09, 1.57, 1.865, .001, 'z').boxuv('z'), M['burr'])
    b.add(rbox(-.2, .2, yb - .01, yb, 1.5, 1.93, .001, 'z'), M['inside'])
    for s in (-1, 1):
        for y, r in ((-.1180, .0125), (.100, .0115)):
            x = s * (.1880 if y < 0 else .2090); e = column_ends(r); b.add(lathe(e, 24).at(x, y, 1.535), M['brass']); b.add(lathe([(a, -z) for a, z in e][::-1], 24).at(x, y, 1.897), M['brass']); b.add(twistcol(.326, r * 1.10, 8, s).at(x, y, 1.553), W)
    ho, hi = .168, .1375; cz = 1.72; yh = -.120; b.add(rbox(-.176, .176, yh + .002, yh + .016, 1.530, 1.5575, .0015, 'x'), W); b.add(rbox(-.176, .176, yh + .002, yh + .016, 1.8925, 1.90, .001, 'x'), W)
    for s in (-1, 1): b.add(rbox(min(s * .169, s * .192), max(s * .169, s * .192), -.104, -.090, 1.53, 1.9, .001, 'z'), W)
    for a, c in ((cz - ho + .006, cz - hi), (cz + hi, cz + ho + .004)): b.add(rbox(-ho, ho, yh, yh + .016, a, c, .0015, 'x'), W)
    for s in (-1, 1): b.add(rbox(min(s * hi, s * ho), max(s * hi, s * ho), yh, yh + .016, cz - hi, cz + hi, .0015, 'z'), W)
    frame2d(b, -hi, hi, cz - hi, cz + hi, yh, [(-.0045, -.010), (-.0045, .001), (-.003, .003), (0, .0045), (.004, .004), (.007, .0015), (.007, -.001)], W)
    for a in ((-.15, .15, cz - .150, cz - .137), (-.15, .15, cz + .137, cz + .150), (-.15, -.137, cz - .137, cz + .137), (.137, .15, cz - .137, cz + .137)): b.add(rbox(a[0], a[1], -.103, -.080, a[2], a[3], .001), M['black'])
    dial_square(b, 0, cz, .140, -.084, 'd_walnut', .60, .905, 'walnut', (.135, .215)); b.add(rbox(-.09, .09, -.07, .05, 1.62, 1.83, .002), M['brass_dull'])
    b.add(rbox(-.205, .205, -.126, yb, 1.895, 1.948, .002, 'x'), W); b.add(plate(fretloops(-.196, .196, 1.902, 1.941, 13), .0024, .0004).at(0, -.1272, 0), W); b.add(rbox(-.197, .197, -.1265, -.12, 1.901, 1.942, .0003), M['black'])
    b.add(xg(sides3(.41, -.126, yb), chain(bead(.006), ('o', .002), ogee(.016, .010), ('o', .003), ('z', .006), cavetto(.018, .014), ('o', .003), ('z', .007), ovolo(.006, .003), ('z', .002), o0=.001, z0=1.943)), W); b.add(rbox(-.236, .236, -.157, yb, 1.998, 2.006, .002, 'x'), W)
    rc = [(-.19, -.11), (.19, -.11), (.19, yb), (-.19, yb)]; b.add(xg(rc, [(0, 0), (.0, .008), (-.004, .010), (-.006, .018), (-.012, .030), (-.028, .040), (-.050, .046), (-.068, .056), (-.076, .070), (-.077, .078), (-.072, .080), (-.072, .086), (-.074, .087)], True).at(0, 0, 2.004), W); b.add(rbox(-.1185, .1185, -.0385, .0460, 2.080, 2.0912, .0012, 'x'), W)
    for x in (-.205, .205): b.add(rbox(x - .015, x + .015, -.142, -.112, 2.004, 2.022, .002), W); b.add(ball_finial(.078, .0165).at(x, -.127, 2.021), M['brass'])
    b.add(ball_finial(.060, .013).at(0, 0, 2.090), M['brass'])
    body = b.make(A, C)
    g = Builder(); g.add(pane(-hi - .003, hi + .003, cz - hi - .003, cz + hi + .003, yh + .009, seed=3), M['glass']); g.add(yax(lathe([(.0555, 0), (.04, .0035), (.022, .0062), (.0, .0075)], 40, 80)).at(0, yD - .001, zL).boxuv('x'), M['glass']); g.make(A + '__glass', C, body, ao=0)
    t = ang(10, 22, 41); ya = -.0862; add_hand(A, 'hour', body, C, handpart(HOUR1, HOUR1H, .0014).at(0, -.0012, 0), (0, ya - .002, cz), t['hour'], 'blued'); add_hand(A, 'minute', body, C, handpart(MIN1, [[(0, .0195), (.0032, .024), (0, .031), (-.0032, .024)]], .0013).at(0, -.0012, 0), (0, ya - .0055, cz), t['minute'], 'blued', (.0042, .006))
    add_hand(A, 'second', body, C, handpart(SEC1, (), .0008), (0, ya - .0018, cz + .335 * .14), t['second'], 'blued', (.0018, .002))
    p = Builder(); py = -.036; p.add(tube([(0, py, 1.70), (0, py, zL + .03)], .0021, 10), M['steel']); p.add(bob(.047, .026).at(0, py, zL), M['bob']); p.add(yax(lathe([(.0, .0128), (.006, .0132), (.007, .0125)], 20)).at(0, py, zL), M['brass']); p.add(rbox(-.0045, .0045, py - .0012, py + .0012, zL - .072, zL - .045, .0004), M['steel']); p.add(lathe([(0, 0), (.007, 0), (.0075, .002), (.0075, .006), (.007, .008), (0, .008)], 20).at(0, py, zL - .062), M['brass'])
    add_pend(A, body, C, p, (0, py, 1.70), 'one second pendulum (period 2 s). swing up to +-2.2 degrees; the bob is seen through the round trunk glass, centre z 0.775'); return A


# ------------------------------------------------------------------ 2
def woodface(p): q = p.v[p.l]; p.uv = np.stack([q[:, 0], q[:, 2] + q[:, 1] * .7], 1) + rng.random(2); return p


def english_dial():
    A = 'CLK_english_dial'; C = coll(A); b = Builder(); W = M['mahog']; cz = -.17; y0 = -.100
    pr = [(.185, 0), (.206, 0), (.2125, .0015), (.2175, .006), (.2195, .012), (.2185, .018), (.2145, .0225), (.2095, .024), (.2085, .026), (.2045, .031), (.1985, .0335), (.1955, .0345), (.1945, .037), (.1905, .038), (.186, .036), (.182, .028)]
    b.add(woodface(yax(lathe(pr, 128, 25))).at(0, y0, cz), W)
    b.add(yax(lathe([(.1905, .034), (.1912, .039), (.1895, .0425), (.1865, .0440), (.1840, .0425), (.1825, .0438), (.1800, .0445), (.1775, .0425), (.1765, .038), (.1765, .024)], 128, 30)).at(0, y0, cz), M['brass'])
    b.add(yax(lathe([(.1785, .0235), (.12, .0250), (.06, .0258), (0, .026)], 96, 60)).at(0, y0, cz).planar(0, cz, .178), M['d_english'])
    # the box behind, with its curved foot and two little doors, held by pegs
    for s in (-1, 1): b.add(rbox(min(s * .15, s * .138), max(s * .15, s * .138), y0, -.002, cz - .10, cz + .15, .0015, 'z'), W)
    b.add(rbox(-.15, .15, y0, -.002, cz + .138, cz + .15, .0015, 'x'), W); b.add(rbox(-.15, .15, -.010, 0, cz - .11, cz + .15, .001, 'z'), M['inside'])
    aa = [(.150 * math.cos(rad(a)), -.10 - .105 * abs(math.sin(rad(a))) ** .9) for a in np.linspace(0, -180, 25)]; q = [(x, y0 + .001, z + cz) for x, z in aa] + [(x, -.002, z + cz) for x, z in aa]; f = grid(2, 25); b.add(Part(q, f[:, ::-1].ravel(), np.full(len(f), 4)).boxuv('x').auto(50), W); b.add(plate([[(x, z + cz) for x, z in aa] + [(-.15, cz + .1), (.15, cz + .1)]], .006, .0004).at(0, y0 + .006, 0), W)
    b.add(rbox(-.045, .045, y0 + .02, -.02, cz - .212, cz - .204, .001, 'x'), W); b.add(rbox(.1495, .1535, y0 + .018, -.02, cz - .05, cz + .07, .001, 'z'), W)
    for z in (-.03, .05): b.add(tube([(.1545, -.022, cz + z - .012), (.1545, -.022, cz + z + .012)], .0022, 8), M['brass'])
    b.add(lathe([(0, 0), (.004, 0), (.003, .004), (.006, .008), (.006, .012), (0, .014)], 16).rot('Y', 90).at(.1535, y0 + .03, cz + .01), M['brass'])
    b.add(plate([circle(.016, 28, (0, -.002)), circle(.006, 18, (0, 0))], .002).at(0, -.0012, 0), M['brass_dull']); b.add(rbox(-.014, .014, -.0025, 0, -.035, -.008, .0005), M['brass_dull'])
    for a in (40, 140, 220, 320): r = .152; b.add(tube([(.150 * math.sin(rad(a)) * 1.0, y0 + .002, cz + r * .8 * math.cos(rad(a))), (.150 * math.sin(rad(a)), y0 + .03, cz + r * .8 * math.cos(rad(a)))], .005, 8), W)
    body = b.make(A, C); g = Builder(); R = .177; sg = .020; g.add(yax(lathe([(R * math.sin(k), .0415 + sg * (math.cos(k) - math.cos(1.0)) / (1 - math.cos(1.0))) for k in np.linspace(1.0, 0, 14)] if False else [(R * k, .0415 + sg * (1 - k * k)) for k in np.linspace(1, 0, 14)], 72, 80)).at(0, y0, cz).boxuv('x'), M['glass']); g.make(A + '__glass', C, body, ao=0)
    t = ang(1, 52); H = [(0, -.013), (.007, -.010), (.010, 0), (.007, .009), (.0042, .013), (.0036, .060), (.0045, .066), (.0135, .072), (.0165, .083), (.0105, .097), (.0035, .108), (.0008, .122), (0, .123)]; N_ = [(0, -.038), (.0062, -.035), (.0042, -.014), (.0068, -.008), (.0085, 0), (.0068, .008), (.0042, .013), (.0032, .08), (.0018, .154), (0, .156)]
    ya = y0 - .026; add_hand(A, 'hour', body, C, handpart(H, (), .0013).at(0, -.0008, 0), (0, ya - .0035, cz), t['hour'], 'blued'); add_hand(A, 'minute', body, C, handpart(N_, (), .0012).at(0, -.0008, 0), (0, ya - .0075, cz), t['minute'], 'blued', (.0055, .006)); return A


# ------------------------------------------------------------------ 3
def scrollfret(w, h, var=0):
    """pierced and engraved brass cresting: two dolphins, heads down at the outside, tails curled up to a leafy middle"""
    P = []; k = w / 2; U = lambda q: [(x * k, z * h) for x, z in q]; n = 0
    def add(q, f, t=.0018, m=7):
        nonlocal n; p = plate([ribbon2d(spline(U(q), m), f)], t, .0003).at(0, n * .00005, 0); n += 1; P.extend([p, p.copy().mirx()])
    body = [(.70, .20), (.82, .26), (.90, .40), (.84, .57), (.68, .62), (.54, .52), (.44, .40), (.33, .42), (.29, .56), (.36, .68)]
    add(body, lambda t: h * (.06 + .20 * math.sin(math.pi * min(1, .18 + t * .80)) ** 1.3), m=9)
    add([(.36, .66), (.44, .80), (.56, .84)], lambda t: h * (.05 + .10 * math.sin(math.pi * t * .9 + .1))); add([(.35, .66), (.30, .82), (.20, .88)], lambda t: h * (.05 + .10 * math.sin(math.pi * t * .9 + .1)))     # tail flukes
    add([(.73, .22), (.62, .18), (.56, .10)], lambda t: h * (.13 - .04 * t)); add([(.70, .28), (.60, .30), (.53, .25)], lambda t: h * (.08 - .04 * t))     # open mouth
    add([(.84, .55), (.92, .68), (.88, .80)], lambda t: h * (.10 - .08 * t)); add([(.90, .40), (.98, .34), (.97, .10)], lambda t: h * .06)       # fin, stay to the corner
    add([(.44, .10), (.40, .24), (.26, .30), (.18, .20), (.24, .13)], lambda t: h * (.09 - .04 * t)); add([(.20, .30), (.13, .48), (.17, .64), (.08, .74)], lambda t: h * (.10 - .05 * t))
    leaf = mir(spline(U([(0, .08), (.10, .20), (.055, .34), (.12, .50), (.06, .62), (.085, .76), (0, 1.02)]), 5)); P.append(plate([leaf], .0021, .0004))
    P.append(plate([rect(-k, k, 0, h * .12)], .0019, .0003))
    G_ = []          # graver work: eye, gill, scales along the back, veins of the leaf
    c = np.array(spline(U(body), 9)); T_ = np.gradient(c, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True)
    for a in range(10, 66, 5):
        q = c[a]; nn = np.array([-T_[a][1], T_[a][0]]); r = h * .065 * (1 - .4 * a / 80); G_.append([tuple(q + nn * r * math.cos(v) + T_[a] * r * .8 * math.sin(v)) for v in np.linspace(0, PI, 7)])
    G_.append(circle(h * .022, 10, (.765 * k, .275 * h)) + [(.765 * k, .297 * h)])
    for z in (.24, .38, .52, .66): G_.append([(0, z * h), (.05 * k, (z + .09) * h)])
    G_.append([(0, .14 * h), (0, .92 * h)])
    for g in G_: e = tube([(x, -.00112, z) for x, z in g], .00022, 4, cap=False); e.dark = True; m = e.copy().mirx(); m.dark = True; P += [e, m]
    return P


def lantern():
    A = 'CLK_lantern'; C = coll(A); b = Builder(); B = M['brass']; D = M['brass_dull']; cy = -.100; w = .064; zt = -.030; zb = -.212; zc = -.122
    for z in (zt, zb): b.add(rbox(-w - .006, w + .006, cy - w - .006, cy + w + .006, z, z + .005, .0012), B); b.add(mould([(-w - .006, cy - w - .006), (w + .006, cy - w - .006), (w + .006, cy + w + .006), (-w - .006, cy + w + .006)], [(-.001, 0), (.0015, .0012), (.0022, .0025), (.0015, .0038), (-.001, .005)], True).at(0, 0, z), B)
    h = zt - zb - .005; cp = [(0, 0), (.0085, 0), (.0088, .004), (.0066, .006), (.0060, .009), (.0074, .011), (.0074, .013), (.0056, .015), (.0053, .020), (.0058, h * .45), (.0052, h - .020), (.0056, h - .015), (.0074, h - .013), (.0074, h - .011), (.0060, h - .009), (.0066, h - .006), (.0088, h - .004), (.0085, h), (0, h)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * w, cy + sy * w; b.add(lathe(cp, 24).at(x, y, zb + .005), B); b.add(lathe([(0, -.030), (.004, -.029), (.0095, -.022), (.0108, -.015), (.0092, -.008), (.005, -.004), (.0062, -.002), (.0062, 0), (0, 0)], 24).at(x, y, zb), B); b.add(ball_finial(.058, .0088, 24).at(x, y, zt + .005), B)
    for sg, rz in ((1, 0), (1, 90), (1, -90)):
        for p in scrollfret(.112, .050): b.add(p.at(0, -w - .004, 0).rot('Z', rz).at(0, cy, zt + .005), M['black'] if getattr(p, 'dark', False) else B)
    # bell on its straps
    R = .056; bz = zt + .012; b.add(lathe([(R * 1.05, bz), (R * 1.02, bz + .004), (R * .97, bz + .014), (R * .90, bz + .028), (R * .74, bz + .042), (R * .48, bz + .051), (R * .2, bz + .0545), (0, bz + .055)], 64, 40).at(0, cy, 0), M['bell']); b.add(lathe([(0, bz + .052), (R * .48, bz + .0485), (R * .72, bz + .0395), (R * .88, bz + .026), (R * .95, bz + .012), (R * 1.05, bz)], 48, 40).at(0, cy, 0), M['bell'])
    for r0 in (45, 135):
        q = spline([(-w * 1.41, 0, zt + .046), (-R * 1.12, 0, bz + .034), (-R * .75, 0, bz + .054), (0, 0, bz + .065), (R * .75, 0, bz + .054), (R * 1.12, 0, bz + .034), (w * 1.41, 0, zt + .046)], 6); q2 = [(x, z) for x, y, z in q]; o = ribbon2d(q2, .0022); p = plate([o], .009, .0006); b.add(p.rot('Z', r0).at(0, cy, 0), B)
    b.add(ball_finial(.040, .0085, 24).at(0, cy, bz + .064), B)
    # plates, side doors, wheels between
    b.add(rbox(-.052, .052, cy - w + .002, cy - w + .0045, zb + .005, zt, .0005, 'z'), B); b.add(rbox(-.052, .052, cy + w - .003, cy + w, zb + .005, zt, .0005, 'z'), M['iron'])
    for s in (-1, 1): b.add(rbox(s * w - .001, s * w + .001, cy - .049, cy + .049, zb + .007, zt - .002, .0005, 'z'), B); b.add(tube([(s * (w + .002), cy + .046, zb + .02), (s * (w + .002), cy + .046, zt - .015)], .0018, 8), B); b.add(lathe([(0, 0), (.003, 0), (.002, .003), (.0042, .006), (.003, .009), (0, .010)], 14).rot('Y', 90 * s).at(s * (w + .001), cy - .038, zc), B)
    # chapter ring much wider than the body, as they were
    r1 = .0815; yd = cy - w - .0075; b.add(yax(lathe([(.55 * r1, 0), (.55 * r1, .0018), (.552 * r1 + .0003, .0022), (.985 * r1 - .0003, .0022), (.985 * r1, .0018), (.985 * r1, 0), (.55 * r1, 0)], 128, 30)).at(0, yd, zc).planar(0, zc, r1), M['d_lantern']); b.add(yax(lathe([(.56 * r1, 0), (.56 * r1, .0008), (0, .0008)], 64)).at(0, yd + .0006, zc).planar(0, zc, r1), M['d_lantern'])
    for s in (-1, 1): b.add(rbox(s * .045 - .004, s * .045 + .004, yd - .0002, cy - w + .003, zc - .050 if s < 0 else zc + .040, zc - .040 if s < 0 else zc + .050, .0005), B)
    # hoop and spurs to the wall
    b.add(tube([(-.03, cy + w, zt + .002), (-.03, -.020, zt + .002), (-.026, -.006, zt + .006), (0, -.003, zt + .032), (.026, -.006, zt + .006), (.03, -.020, zt + .002), (.03, cy + w, zt + .002)], .0024, 8), M['iron'])
    for s in (-1, 1): b.add(tube([(s * .045, cy + w, zb + .003), (s * .045, -.001, zb + .003)], [.0026, .0008], 8), M['iron'])
    b.add(lathe([(0, 0), (.0025, 0), (.0025, .018), (.0055, .019), (.0055, .021), (0, .022)], 12).rot('X', 90).at(0, 0, .001), M['iron'])
    # rope, weight, and the little lead ring on the free end
    xa, xb = -.022, .022; ry = cy; zw = -.560; rope = lambda pts: tube(pts, .0024, 9, twist=(3, 90, .30))
    def sw(x, z0, z1, a): n = int((z0 - z1) / .0022); return [(x + a * math.sin(i / n * PI) * .5, ry + a * math.sin(i / n * 5) * .3, z0 + (z1 - z0) * i / n) for i in range(n + 1)]
    b.add(rope(sw(xa, zb + .01, zw + .012, .0015)), M['rope']); b.add(rope(sw(xb, zb + .01, -.43, .006)), M['rope'])
    b.add(tube([(xa + .006 * math.sin(a), ry, zw + .006 + .008 * math.cos(a)) for a in np.arange(20) / 20 * 2 * PI], .0014, 8, True), M['iron']); b.add(lathe([(0, 0), (.0205, .0005), (.022, .003), (.0218, .075), (.020, .080), (.008, .084), (.003, .090), (0, .091)], 32).wob(.0005, 60).at(xa, ry, zw - .093), M['lead'])
    b.add(tube([(xb, ry + .012 * math.sin(a), -.440 + .012 * math.cos(a)) for a in np.arange(24) / 24 * 2 * PI], .0045, 10, True), M['lead'])
    body = b.make(A, C); t = ang(7, 10)
    H = [(0, -.030), (.0035, -.027), (.0052, -.022), (.0022, -.014), (.0045, -.007), (.0060, 0), (.0045, .007), (.0024, .012), (.0030, .020), (.0085, .026), (.0095, .033), (.0040, .040), (.0022, .046), (.0013, .056), (0, .0585)]
    add_hand(A, 'hour', body, C, handpart(H, [[(0, .0235), (.0050, .029), (0, .0365), (-.0050, .029)]], .0016).at(0, -.001, 0), (0, yd - .0032, zc), t['hour'], 'iron', (.0045, .004), note='the only hand (hours). rotation_euler[1]: 0 = XII, positive = clockwise from the front')
    p = Builder(); py = -.021; p.add(tube([(0, py, zt - .004), (0, py, -.285)], .0013, 8), M['iron']); p.add(lathe([(0, 0), (.004, .0005), (.0125, .006), (.0165, .014), (.0160, .021), (.0100, .029), (.004, .033), (.003, .038), (0, .039)], 32).at(0, py, -.315), M['brass'])
    add_pend(A, body, C, p, (0, py, zt - .004), 'short pendulum behind the clock, bob shows below the feet. period about 1.05 s, swing up to +-9 degrees', 6.); return A


# ------------------------------------------------------------------ 4
def regulator():
    A = 'CLK_regulator'; C = coll(A); b = Builder(); W = M['mahog']; E = M['ebon']; zt = -.060; zb = -1.055; hw = .158; yf = -.150; cz = -.300
    b.add(rbox(-hw, hw, -.014, 0, zb, zt, .0015, 'z'), M['walnut']); b.add(rbox(-hw, hw, yf, -.0, zt - .016, zt, .002, 'x'), W); b.add(rbox(-hw, hw, yf, 0, zb, zb + .016, .002, 'x'), W)
    for s in (-1, 1):
        for y0, y1 in ((-.034, -.013), (yf, yf + .020)): b.add(rbox(min(s * hw, s * (hw - .017)), max(s * hw, s * (hw - .017)), y0, y1, zb + .016, zt - .016, .002, 'z'), W)
        for z0, z1 in ((zb + .016, zb + .040), (zt - .040, zt - .016)): b.add(rbox(min(s * hw, s * (hw - .017)), max(s * hw, s * (hw - .017)), yf + .02, -.034, z0, z1, .0015, 'y'), W)
    # door: slim frame, black bead round the glass
    y1 = yf; y0 = yf - .018; st = .026
    for s in (-1, 1): b.add(rbox(min(s * hw, s * (hw - st)), max(s * hw, s * (hw - st)), y0, y1 - .001, zb + .004, zt - .004, .0025, 'z'), W)
    for a, c in ((zb + .004, zb + .036), (zt - .036, zt - .004)): b.add(rbox(-hw + st, hw - st, y0, y1 - .001, a, c, .002, 'x'), W)
    gx, g0, g1 = hw - st, zb + .036, zt - .036; frame2d(b, -gx, gx, g0, g1, y0, [(-.0055, -.012), (-.0055, -.001), (-.003, .002), (0, .003), (.003, .002), (.0045, 0), (.0045, -.002)], E)
    escutcheon(b, hw - st / 2, -.56, y0 - .0005, .62); [b.add(tube([(-hw - .001, y0 + .012, z - .016), (-hw - .001, y0 + .012, z + .016)], .003, 10), M['brass']) for z in (-.2, -.9)]
    # cornice, pediment, base mouldings, turned drops
    pt = sides3(2 * hw, y0, 0); b.add(mould(pt, chain(bead(.006), ('o', .002), ('z', .012), ogee(.014, .010), ('o', .002), ('z', .005), ovolo(.005, .003), ('z', .002), o0=.0, z0=zt - .002)), W); b.add(rbox(-hw - .016, hw + .016, y0 - .016, 0, zt + .042, zt + .050, .002, 'x'), W)
    ped = [(0, 0), (.150, 0), (.150, .012), (.128, .020), (.112, .040), (.088, .046), (.070, .038), (.062, .052), (.066, .072), (.050, .098), (.022, .112), (0, .116)]; q = [ped[1], ped[2]] + spline(ped[2:], 5)[1:]; b.add(plate([mir([(0, 0)] + q)], .020, .0015, res=3).at(0, y0 + .022, zt + .050), W)
    b.add(plate([circle(.030, 40, (0, 0))], .006, .001).at(0, y0 + .010, zt + .110), E); b.add(yax(lathe([(0, .006), (.006, .0055), (.012, .003), (.016, .0032), (.019, 0)], 32)).at(0, y0 + .008, zt + .110), M['brass'])
    fin = [(0, 0), (.0135, 0), (.014, .004), (.008, .008), (.0065, .014), (.0125, .022), (.0140, .031), (.0095, .042), (.004, .047), (.0055, .051), (.003, .056), (0, .058)]
    for s in (-1, 1): b.add(lathe(fin, 28).at(s * .148, y0 + .012, zt + .050), W)
    ci = [(-.030 * math.sin(PI / 2 * i / 7), -.026 * (1 - math.cos(PI / 2 * i / 7))) for i in range(8)]
    b.add(mould(pt, ([(-.012, 0), (.010, 0), (.0125, -.003), (.0125, -.010), (.009, -.013), (.004, -.015), (.004, -.019)] + [(.004 + a, -.019 + z) for a, z in ci] + [(-.03, -.050), (-.06, -.050)])[::-1]).at(0, 0, zb), W); b.add(rbox(-hw + .02, hw - .02, y0 + .02, 0, zb - .050, zb + .002, .002, 'x'), W)
    for x, k in ((0, 1.), (-.105, .72), (.105, .72)): b.add(lathe([(r * 1.15 * k, -z * k) for r, z in fin][::-1], 28).at(x, -.09, zb - .050), W)
    # dial, movement, weight and pulley, beat scale
    r = .086; yd = -.118; b.add(yax(lathe([(r * .99, 0), (.553 * r, .0012), (.549 * r, .0004), (0, .0006)], 96, 25)).at(0, yd, cz).planar(0, cz, r), M['d_regulator']); b.add(yax(lathe([(r * 1.09, -.010), (r * 1.10, .002), (r * 1.075, .0058), (r * 1.045, .0072), (r * 1.015, .0055), (r * .985, .0022), (r * .978, .0005)], 96)).at(0, yd, cz), M['brass'])
    b.add(yax(lathe([(r * 1.05, -.012), (r * 1.05, 0)], 64)).at(0, yd, cz), M['brass']); b.add(yax(lathe([(0, -.0121), (r * 1.05, -.012)], 64)).at(0, yd, cz).rot('Z', 0), M['brass_dull'])
    for y in (-.108, -.062): b.add(rbox(-.048, .048, y, y + .003, cz - .060, cz + .055, .0006, 'z'), M['brass'])
    for sx in (-1, 1):
        for z in (-.052, .047): b.add(lathe([(.0045, 0), (.003, .004), (.003, .039), (.0045, .043)], 14).rot('X', 90).at(sx * .040, -.062, cz + z), M['brass'])
    wh = wheel(80, .030, spokes=5, t=.0018); b.add(wh.at(-.006, -.088, cz - .018), M['brass']); b.add(wheel(60, .020, spokes=5, t=.0015).at(.018, -.078, cz + .018), M['brass']); b.add(yax(lathe([(0, 0), (.014, 0), (.014, .018), (0, .018)], 28)).at(-.006, -.082 + .012, cz - .018), M['brass'])
    for s in (-1, 1): b.add(rbox(s * .035 - .006, s * .035 + .006, -.064, -.013, cz - .010, cz - .002, .001, 'y'), M['iron'])
    zw = -.560; pr = .015; wy = -.086
    for s in (-1, 1): b.add(tube([(s * pr, wy, cz - .035), (s * pr, wy, zw + .026)], .0009, 6), M['gut'])
    b.add(yax(lathe([(.003, -.003), (pr + .002, -.003), (pr - .0005, 0), (pr + .002, .003), (.003, .003)], 32)).at(0, wy, zw + .026), M['brass']); b.add(tube([(pr * math.cos(a), wy, zw + .026 + pr * math.sin(a)) for a in np.linspace(PI, 2 * PI, 16)], .0009, 6), M['gut'])
    for y in (-.0045, .0045): b.add(rbox(-.004, .004, wy + y - .0006, wy + y + .0006, zw - .004, zw + .032, .0004), M['brass'])
    b.add(lathe([(0, -.100), (.0215, -.0995), (.0228, -.097), (.0228, -.010), (.0215, -.007), (.010, -.005), (.004, -.002), (0, 0)], 48).at(0, wy, zw), M['brass'])
    sc = [(q * math.sin(rad(a)), -.165 - q * math.cos(rad(a))) for q, rg in ((.860, np.linspace(-5, 5, 24)), (.842, np.linspace(5, -5, 24))) for a in rg]; b.add(plate([sc], .003, .0005).at(0, -.030, 0), M['ivory'])
    for a in np.linspace(-4, 4, 17): r0, r1_ = .844, .852 + (.004 if abs(a % 1) < .01 else 0); b.add(plate([ribbon2d([(r0 * math.sin(rad(a)), -.165 - r0 * math.cos(rad(a))), (r1_ * math.sin(rad(a)), -.165 - r1_ * math.cos(rad(a)))], .0007)], .0004, .0001).at(0, -.0317, 0), M['black'])
    b.add(rbox(-.02, .02, -.05, -.013, -.166, -.150, .001), M['brass_dull'])
    body = b.make(A, C); g = Builder(); g.add(pane(-gx - .004, gx + .004, g0 - .004, g1 + .004, y0 + .010, seed=8), M['glass'])
    for s in (-1, 1): p = pane(-.058, .058, zb + .036, zt - .036, 0, seed=9 + s); g.add(p.rot('Z', 90).at(s * (hw - .008), -.092, 0), M['glass'])
    g.make(A + '__glass', C, body, ao=0); t = ang(4, 37); H = [(0, -.011), (.0032, -.009), (.0014, -.005), (.0036, -.003), (.0044, 0), (.0036, .003), (.0016, .006), (.0013, .030), (.0040, .034), (.0052, .039), (.0030, .044), (.0010, .047), (.0004, .056), (0, .057)]; N_ = [(0, -.016), (.0032, -.014), (.0012, -.007), (.0032, -.003), (.0040, 0), (.0032, .003), (.0014, .006), (.0011, .052), (.0031, .056), (.0036, .060), (.0019, .064), (.0007, .067), (.0003, .079), (0, .080)]
    add_hand(A, 'hour', body, C, handpart(H, [[(0, .0345), (.0032, .039), (0, .043), (-.0032, .039)]], .0008), (0, yd - .0030, cz), t['hour'], 'blued'); add_hand(A, 'minute', body, C, handpart(N_, [[(0, .0565), (.0021, .060), (0, .063), (-.0021, .060)]], .0008), (0, yd - .0055, cz), t['minute'], 'blued', (.0026, .004))
    p = Builder(); py = -.046; zp = -.165; zB = -.930; p.add(rbox(-.0055, .0055, py - .0035, py + .0035, zB + .02, zp - .03, .0014, 'z'), M['mahog']); p.add(rbox(-.004, .004, py - .001, py + .001, zp - .034, zp, .0004), M['steel']); p.add(rbox(-.0075, .0075, py - .005, py + .005, zp - .050, zp - .030, .001), M['brass']); p.add(rbox(-.0075, .0075, py - .0048, py + .0048, zB + .062, zB + .100, .001), M['brass'])
    p.add(bob(.074, .026, 72).at(0, py, zB), M['bob']); p.add(yax(lathe([(.0, .0136), (.010, .0138), (.0115, .0128)], 28)).at(0, py, zB), M['brass']); p.add(tube([(0, py, zB - .070), (0, py, zB - .108)], [.0022, .0010], 10), M['steel']); p.add(lathe([(0, 0), (.0075, 0), (.0085, .002), (.0085, .006), (.0075, .008), (0, .008)], 24).at(0, py, zB - .090), M['brass'])
    add_pend(A, body, C, p, (0, py, zp), 'large brass bob in full view behind the glass. true period 1.75 s, swing up to +-3 degrees (the case leaves room for 5)', 2.); return A


# ------------------------------------------------------------------ 5
def ribbed(prof, n, depth, sub=4, ang_=35):
    """lathe whose radius carries n small ridges where the third profile value is 1"""
    P = np.array(prof, float); m = n * sub; a = np.arange(m) / m * 2 * PI; tooth = np.array([1, 1, 0, 0] if sub == 4 else [1, 0]); tt = np.tile(tooth, n); R_ = P[None, :, 0] - depth * P[None, :, 2] * (1 - tt)[:, None]
    V = np.stack([R_ * np.cos(a)[:, None], R_ * np.sin(a)[:, None], np.broadcast_to(P[None, :, 1], R_.shape)], -1).reshape(-1, 3); f = grid(m, len(P), closeu=True); return Part(V, f.ravel(), np.full(len(f), 4)).boxuv('x').auto(ang_)


def pocketwatch():
    A = 'CLK_pocketwatch'; C = coll(A); b = Builder(); S = M['silver']; R = .0262; tilt = Matrix.Rotation(-PI / 2, 4, 'X')
    y = lambda p: yax(p)
    b.add(y(lathe([(0, 0), (.010, .0001), (.0180, .0006), (.0225, .0016), (.0247, .0029), (.0256, .0040), (.0259, .0046), (.0252, .0048)], 144, 40)), S)
    b.add(y(ribbed([(.0252, .0048, 0), (.0261, .0049, 0), (.0263, .0052, 1), (.0263, .0078, 1), (.0261, .0081, 0), (.0252, .0082, 0)], 170, .00022)), S)
    b.add(y(lathe([(.0252, .0082), (.0258, .0083), (.0260, .0087), (.0257, .0095), (.0250, .0103), (.0241, .0108), (.0232, .0110), (.0228, .01095), (.0226, .0106), (.0225, .0098), (.0224, .0084)], 144, 40)), S)
    r = .0225; b.add(y(lathe([(r, .0083), (r * .7, .00845), (r * .3, .00853), (0, .00855)], 96, 60)).planar(0, 0, r * 1.0), M['d_pocket'])
    # neck, crown and bow at XII
    n = lathe([(.0036, 0), (.0034, .0015), (.0030, .0028), (.0030, .0040), (.0034, .0046), (.0036, .0052), (.0034, .0058), (.0020, .0060)], 40).at(0, -.0062, .0252); b.add(n, S)
    b.add(ribbed([(.0015, 0, 0), (.0033, .0001, 0), (.0040, .0007, 1), (.0041, .0014, 1), (.0041, .0030, 1), (.0038, .0036, 1), (.0030, .0041, 0), (.0014, .0044, 0), (0.00001, .0044, 0)], 30, .00038).at(0, -.0062, .0312), S)
    bow = [(.0112 * math.sin(a) * (1 - .10 * math.cos(a)), 0, .0092 - .0108 * math.cos(a)) for a in np.linspace(rad(28), rad(332), 44)]; bw = tube(bow, [.0011 + .00035 * math.sin(PI * i / 43) for i in range(44)], 14).rot('X', 26).at(0, -.0062, .0294); b.add(bw, S)
    for s in (-1, 1): b.add(lathe([(0, 0), (.0011, 0), (.0015, .0004), (.0015, .0011), (.0009, .0015), (0, .0016)], 18).rot('Y', 90 * s).at(s * .0032, -.0062, .0294), S)
    # hinge at IX
    hx, hy = -.0268, -.0094
    for i, z in enumerate(np.linspace(-.0044, .0022, 4)):
        if i % 2 == 0: b.add(lathe([(0, 0), (.0008, 0), (.0009, .0001), (.0009, .0020), (.0008, .0021), (0, .0021)], 18).at(hx, hy, z), S)
    b.add(rbox(hx, hx + .0022, hy - .0003, hy + .0014, -.0046, .0046, .0002), S)
    for z in (-.0008 + 0, .0044 - 0): pass
    sc = .285 * r; body = None
    for p in b.p: p.xf(tilt)
    body = b.make(A, C, ao=.012)
    def reuse(bb): [p.xf(tilt) for p in bb.p]; return bb
    g = Builder(); g.add(y(lathe([(.0227, .0104), (.0224, .0110), (.0212, .0119), (.0185, .0127), (.013, .0133), (.007, .0136), (0, .0137)], 96, 80)).boxuv('x'), M['crystal']); reuse(g).make(A + '__crystal', C, body, ao=0)
    # hands, blued, spade pattern
    def wh(nm, shape, zo, off, deg, note, boss):
        q = Builder(); q.add(shape, M['blued']); q.add(yax(lathe([(0, .0006), (boss * .7, .00055), (boss, .0003), (boss, -.0002)], 18)), M['blued']); o = q.make(f'{A}__{nm}', C, body, (0, 0, 0), ao=0); o.location = (0, off, zo); o.rotation_mode = 'YXZ'; o.rotation_euler = (-PI / 2, rad(deg), 0); INFO[A].append(dict(object=o.name, axis='local Y', note=note))
    t = ang(4, 8, 33); nt = 'rotation mode is YXZ with x fixed at -90 degrees (the watch lies on its back): animate only rotation_euler[1], positive = clockwise seen on the dial'
    H = [(0, -.0032), (.0007, -.0030), (.0005, -.0014), (.0013, -.0006), (.0013, .0006), (.0005, .0014), (.00042, .0066), (.0010, .0072), (.0019, .0083), (.0013, .0098), (.0004, .0112), (.0001, .0136), (0, .0137)]; N_ = [(0, -.0046), (.0007, -.0043), (.0004, -.0016), (.0011, -.0006), (.0011, .0006), (.0004, .0014), (.00034, .0125), (.0008, .0131), (.0014, .0141), (.0009, .0155), (.0003, .0168), (.0001, .0201), (0, .0202)]; Z_ = [(0, -.0022), (.00022, -.0021), (.00012, -.0006), (.0005, -.0002), (.0005, .0002), (.00012, .0006), (.00006, .0050), (0, .0052)]
    wh('hour', handpart(H, (), .00024, n=6, b=.00007), .00915, 0, t['hour'], 'hour hand. ' + nt, .0010); wh('minute', handpart(N_, (), .00022, n=6, b=.00007), .00965, 0, t['minute'], 'minute hand. ' + nt, .0009); wh('second', handpart(Z_, (), .00014, n=5, b=.00004), .00895, -.44 * r, t['second'], 'small seconds at VI. ' + nt, .0003)
    # lid, opened to the left on its hinge
    l = Builder(); K = [(.0256, .0), (.0259, .0003), (.0259, .0010), (.0254, .0017), (.0236, .0027), (.0200, .0035), (.0130, .0041), (.0060, .0043), (0, .00435)]; inn = [(0, .0037), (.006, .00365), (.013, .00345), (.0198, .0029), (.0232, .0021), (.0246, .0012), (.0249, .0), (.0256, .0)]
    l.add(y(lathe(K, 144, 40)), S); il = y(lathe(inn, 144, 40)).planar(0, 0, .0262); il.uv[:, 0] = 1 - il.uv[:, 0]; l.add(il, M['lid']);
    for p in l.p: p.at(0, -.0108, 0)
    for z in (-.0022, .0022): l.add(lathe([(0, 0), (.0008, 0), (.0009, .0001), (.0009, .0020), (.0008, .0021), (0, .0021)], 18).at(hx, hy, z), S)
    l.add(rbox(hx, hx + .0016, hy - .0016, hy - .0002, -.0024, .0044, .0002), S); [p.xf(tilt) for p in l.p]
    o = l.make(A + '__lid', C, body, (hx, 0, -hy), (0, rad(-158), 0), ao=.012); INFO[A].append(dict(object=o.name, axis='local Y', note='hinged front lid at IX. rotation_euler[1] = 0 is shut, -158 degrees is as delivered (open)'))
    # chain: loose curb links laid on the ground from the bow, ending in a T bar
    bowtop = Vector((0, .0294 + .0200 * math.cos(rad(26)), .0062 + .020 * math.sin(rad(26)))); PTS = [(0, bowtop.y + .0052, .0092), (.003, .0590, .0054), (.012, .0660, .0027), (.032, .068, .0024), (.050, .056, .0024), (.056, .036, .0024), (.046, .016, .0024), (.044, -.004, .0024), (.058, -.020, .0024), (.080, -.018, .0024), (.092, .002, .0026), (.084, .022, .0040), (.066, .026, .0046), (.052, .030, .0062), (.036, .028, .0040), (.034, .014, .0024), (.036, -.012, .0024), (.030, -.036, .0024), (.012, -.046, .0024), (-.010, -.050, .0024), (-.026, -.044, .0024)]
    q = np.array(spline(PTS, 40)); dl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); pitch = .00345; nl = int(dl[-1] / pitch); c = Builder(); r_ = np.random.default_rng(4)
    a = np.arange(20) / 20 * 2 * PI; jc = bowtop + Vector((0, .0022, -.0025)); c.add(tube([(jc.x + .0004 * math.sin(2 * k), jc.y + .0036 * math.cos(k), jc.z + .0036 * math.sin(k)) for k in a], .00062, 9, True), S)
    for i in range(nl):
        s_ = i * pitch; pos = np.array([np.interp(s_, dl, q[:, k]) for k in range(3)]); nx = np.array([np.interp(s_ + .001, dl, q[:, k]) for k in range(3)]); T_ = Vector(nx - pos).normalized(); sd = T_.cross(Vector((0, 0, 1))).normalized(); up_ = sd.cross(T_); ro = (38 if i % 2 else -38) + r_.normal() * 7; ro = rad(ro); u = sd * math.cos(ro) + up_ * math.sin(ro)
        lp = [tuple(Vector(pos) + T_ * (.00275 * math.cos(k)) + u * (.00165 * math.sin(k) * (1 + .10 * math.cos(2 * k)))) for k in a]; c.add(tube(lp, .00056, 8, True), S)
    e = Vector(q[-1]); c.add(tube([tuple(e + Vector((-.002, .002, 0)) + Vector((.0032 * math.cos(k), .0032 * math.sin(k), .0002))) for k in a], .0006, 8, True), S); d = Vector((.45, .9, 0)).normalized(); f = e + Vector((-.0060, .0050, -.0003)); bar = [tuple(f + d * u) for u in np.linspace(-.014, .014, 23)]; c.add(tube(bar, [.0013 + .0005 * (abs(i - 11) / 11) ** 3 for i in range(23)], 16), S)
    for k in (-1, 1): c.add(lathe([(.0017 * math.sin(v), -.0017 * math.cos(v)) for v in np.linspace(0.001, PI - .001, 10)], 16).at(*(f + d * .0142 * k)), S)
    c.add(tube([tuple(f + Vector((.0022, -.0018, .0006)) + Vector((.0024 * math.cos(k), .0024 * math.sin(k) * .6, .0018 * math.sin(k)))) for k in a], .00055, 8, True), S)
    c.make(A + '__chain', C, body, ao=.006, rays=12); return A
