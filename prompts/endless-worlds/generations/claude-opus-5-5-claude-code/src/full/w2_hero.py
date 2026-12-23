"""World 2 hero pieces, in world units round the origin: the dropper, the round platform and jewel under the drop, the crew that tends it.
Nothing here may come inside radius .158 (RC is .156 and the drop's skin sits at .1578)."""
from w2_parts import *
HS = .46                       # scale of the crew and their things on the platform (a storey = .07 * HS)
ROMAN = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
CAM0 = math.radians(-80)       # where the camera stands, seen from above, while it is close

def knurl(g, r, z0, z1, n, mat, d=.05, b=.004):
    """Knurled grip: a ring of small ridges with chamfered ends."""
    a = np.arange(n * 4) * TAU / (n * 4); rr = r * np.where(np.isin(np.arange(n * 4) % 4, (1, 2)), 1.0, 1 - d); P = np.c_[rr * np.cos(a), rr * np.sin(a)]; m = n * 4; i = np.arange(m); j = (i + 1) % m
    L = [(P * (1 - d), z0), (P, z0 + b), (P, z1 - b), (P * (1 - d), z1)]
    for l in range(3): V = np.r_[np.c_[L[l][0], np.full(m, L[l][1])], np.c_[L[l + 1][0], np.full(m, L[l + 1][1])]]; g.add(V, np.c_[i, j, m + j, m + i], mat)
def hexnut(g, r, z0, z1, mat, edge, c=.12, ph=0.0):
    P = circ(r, 6, ph); P = np.concatenate([np.linspace(P[k], P[(k + 1) % 6], 7)[:-1] for k in range(6)]); rad = np.linalg.norm(P, axis=1); h = z1 - z0; cut = (rad - rad.min()) * .7; n = len(P); i = np.arange(n); j = (i + 1) % n; q = P * (rad.min() / rad)[:, None] * .97
    L = [(q, np.full(n, z0)), (P, z0 + .001 + cut), (P, z1 - .001 - cut), (q, np.full(n, z1))]
    for l, m in enumerate((edge, mat, edge)): V = np.r_[np.c_[L[l][0], L[l][1]], np.c_[L[l + 1][0], L[l + 1][1]]]; g.add(V, np.c_[i, j, n + j, n + i], m)
    g.add(np.c_[q, np.full(n, z1)], np.arange(n)[None], edge); g.add(np.c_[q, np.full(n, z0)], np.arange(n)[None, ::-1], edge)
def ring(r, z, mat, w=.006, h=.006): return [(mat, [(r, z), (r + w, z + h * .25), (r + w, z + h * .75), (r, z + h)])]

def dropper(W):
    """From the tip upwards: oily lip, polished needle, knurled nut, hex nut, sight glass with the oil level, engraved reservoir, then ever wider telescoping tubes."""
    g = G(); seg = 96
    # oil wetting the lip and running down on to the drop, just outside the globe's skin
    s = np.linspace(.258, .345, 16); rr = .1582 + .0049 * ((.345 - s) / .087) ** 2.8; g.lathe([('oil', np.c_[rr * np.sin(s), rr * np.cos(s)][::-1])], None, seg)
    g.lathe([('oil', [(.0395, .1615), (.0440, .1640), (.0468, .1680), (.0470, .1725), (.0440, .1760)])], None, seg)
    g.lathe([('steel_p', [(.0385, .1600), (.0430, .1630), (.0452, .1680), (.0452, .1740), (.0425, .1790)]), ('steel_c', [(.0425, .1790), (.0335, .1815)]), ('steel_p', [(.0335, .1815), (.0325, .1860), (.0325, .2010), (.0345, .2060)]), ('gold_p', [(.0345, .2060), (.0385, .2070), (.0385, .2110), (.0350, .2120)]),
             ('steel_c', [(.0350, .2120), (.0372, .2240), (.0420, .2420)]), ('ink', [(.0420, .2420), (.0414, .2426), (.0418, .2436), (.0426, .2440)]), ('steel_c', [(.0426, .2440), (.0480, .2640), (.0545, .2880)]), ('ink', [(.0545, .2880), (.0538, .2886), (.0542, .2896), (.0551, .2900)]), ('steel_c', [(.0551, .2900), (.0625, .3140), (.0690, .3300)]),
             ('steel_p', [(.0690, .3300), (.0720, .3330), (.0720, .3390), (.0700, .3410)]), ('blue_p', [(.0700, .3410), (.0640, .3440), (.0640, .3520), (.0700, .3550)])], None, seg)
    knurl(g, .088, .355, .405, 72, 'brass_s', .045, .005); g.lathe([('brass_p', [(.084, .355), (.060, .353)][::-1]), ('brass_c', [(.084, .405), (.060, .405)]), ('gun_p', [(.066, .405), (.066, .420)]), ('gun_p', [(.066, .420), (.072, .424), (.072, .430), (.066, .434)])], None, seg)
    hexnut(g, .098, .434, .486, 'brass_s', 'brass_p', ph=.35); g.lathe([('gold_p', [(.075, .486), (.082, .489), (.082, .496), (.075, .499)]), ('brass_c', [(.112, .512), (.112, .524)]), ('brass_p', [(.112, .524), (.109, .528)]), ('brass_c', [(.109, .528), (.070, .528)]), ('brass_s', [(.070, .499), (.070, .512), (.112, .512)])], None, seg)
    # sight glass: oil level and float inside four guard rods
    g.lathe([('oil', [(.064, .528), (.064, .603), (.061, .605), (.0, .604)])], None, 64); g.lathe([('glass', [(.071, .528), (.071, .672)])], None, 64); g.cyl((0, 0, .604), .010, .05, 'brass_p', 12); g.ball((0, 0, .607), .016, 'rose_p', 16, .6)
    for k in range(6): a = k * TAU / 6 + .2; g.cyl((.095 * math.cos(a), .095 * math.sin(a), .520), .0055, .160, 'steel_p', 12); [g.cyl((.095 * math.cos(a), .095 * math.sin(a), z), .0105, .010, 'blue_p', 6, .002, smooth=False) for z in (.528, .662)]
    for k in range(12): z = .538 + k * .010; g.lathe([('ink', [(.0713, z), (.0713, z + .0008)])], None, 14 if k % 5 else 26, arc=(CAM0 - (.10 if k % 5 else .22), CAM0 + (.10 if k % 5 else .22)))
    g.lathe([('brass_c', [(.070, .672), (.114, .672), (.114, .690)][::1]), ('brass_p', [(.114, .690), (.111, .694)]), ('brass_c', [(.111, .694), (.095, .694)])], None, seg)
    # gallery round the dropper: the crew's main deck
    g.lathe([('bronze_s', [(.095, .694), (.150, .700)]), ('bronze_s', [(.150, .700), (.236, .706)]), ('brass_p', [(.236, .706), (.238, .712), (.236, .718)]), ('deck', [(.236, .718), (.140, .718)])], None, seg); a = np.linspace(0, TAU, 49); railing(g, np.c_[.231 * np.cos(a), .231 * np.sin(a), np.full(49, .718)], .0125, 'brass_s', 1, .0009)
    for k in range(12):
        a = k * TAU / 12; R_ = rz(a); P = np.array([[.100, .640], [.112, .640], [.160, .680], [.228, .700], [.228, .706], [.100, .706]]); V = np.r_[np.c_[P[:, 0], np.full(6, -.004), P[:, 1]], np.c_[P[:, 0], np.full(6, .004), P[:, 1]]] @ R_.T; i = np.arange(6); j = (i + 1) % 6; g.add(V, [np.arange(6)[None], np.arange(11, 5, -1)[None], np.c_[j, i, 6 + i, 6 + j]], 'brass_s')
    # reservoir: engraved barrel with rows of cabins behind glass
    b0, b1, rb = .718, 2.05, .150; runs = []
    z = b0
    for k, zz in enumerate(np.linspace(b0, b1, 6)[1:]): runs += [('brass_c' if k % 2 == 0 else 'nickel_c', [(rb, z), (rb, zz - .022)])] + ring(rb, zz - .022, 'gold_p' if k % 2 else 'brass_p', .010, .022); z = zz
    g.lathe(runs, None, seg)
    for k, zz in enumerate(np.linspace(b0, b1, 6)[1:]): [screw(g, ((rb + .009) * math.cos(a), (rb + .009) * math.sin(a), zz - .011), .0062, ang=a * 5, rot=facing((math.cos(a), math.sin(a), 0))) for a in np.arange(16) * TAU / 16]
    rng = np.random.default_rng(3)
    for zz in (1.38, 1.74):
        for a in CAM0 + .30 + np.linspace(-2.1, 2.1, 8):
            R_ = facing((math.cos(a), math.sin(a), 0)); c = np.array([rb * math.cos(a), rb * math.sin(a), zz]); g.lathe([('brass_c', [(.0250, -.002), (.0250, .0045), (.0185, .0060), (.0170, .0020)]), ], None, 24, c, R_); V = np.r_[np.c_[circ(.0175, 16), np.full(16, .0022)]] @ R_.T + c; g.add(V, np.arange(16)[None], 'win', False, rng.random())
    def wrap(body, size, z, mat='ink', da=0.0):
        t = G(); t.text(body, size, mat, depth=.0012, spacing=1.1); V = t.V[0]; a = CAM0 + da + V[:, 0] / rb; t.V[0] = np.c_[(rb + .0012) * np.cos(a), (rb + .0012) * np.sin(a), z + V[:, 1]]; g.put(t)
    wrap('OLEUM', .060, 1.135, da=.24); wrap('PERPETVVM', .026, 1.098, da=.24); wrap('No. 2', .030, .822, da=.22); wrap('ADJUSTED · EIGHT WORLDS', .0125, .790, da=.22)
    for k in range(41): z = 1.28 + k * .018; L = .11 if k % 10 == 0 else .07 if k % 5 == 0 else .04; g.lathe([('ink', [(rb + .0012, z), (rb + .0012, z + .0022)])], None, 8, arc=(CAM0 - .42, CAM0 - .42 + L * 2))
    # telescoping tubes above, each almost twice as wide
    for r0, r1, z0, z1, m in ((.150, .285, 2.05, 5.0, 'nickel_c'), (.285, .54, 5.0, 12.0, 'brass_c'), (.54, 1.02, 12.0, 24.0, 'bronze_c'), (1.02, 1.9, 24.0, 30.0, 'brass_c')):
        k = r1 / .285; runs = [('brass_c', [(r0, z0), (r1 * 1.12, z0 + .05 * k)]), ('brass_p', [(r1 * 1.12, z0 + .05 * k), (r1 * 1.22, z0 + .09 * k), (r1 * 1.22, z0 + .15 * k), (r1 * 1.12, z0 + .19 * k)]), ('gun_r', [(r1 * 1.12, z0 + .19 * k), (r1, z0 + .19 * k)])]; zz = np.linspace(z0 + .19 * k, z1, 7)
        for j in range(6):
            runs += [(m if j % 2 == 0 else 'brass_c', [(r1 * (1 if j % 2 == 0 else .93), zz[j]), (r1 * (1 if j % 2 == 0 else .93), zz[j + 1] - .05 * k)])] + ring(r1, zz[j + 1] - .05 * k, 'gold_p' if j % 3 == 1 else 'bronze_s', .02 * k, .05 * k)
            if j % 2: knurl(g, r1 * 1.01, zz[j] + .02 * k, zz[j + 1] - .07 * k, 30, m, .055, .02 * k)          # fluted length
            for a_ in (CAM0 - .55, CAM0 + .9): g.tube([(r1 * 1.06 * math.cos(a_), r1 * 1.06 * math.sin(a_), zz[j]), (r1 * 1.06 * math.cos(a_), r1 * 1.06 * math.sin(a_), zz[j + 1])], .016 * k, 'rose_s', 8)
        g.lathe(runs, None, seg); a = np.linspace(0, TAU, 49); railing(g, np.c_[r1 * 1.19 * np.cos(a), r1 * 1.19 * np.sin(a), np.full(49, z0 + .165 * k)], .035 * k, 'brass_s', 1, .0022 * k)
        for j in (1, 3, 5):
            for q in ((.5,) if j != 3 else ()):
                for a in CAM0 + .12 + np.linspace(-1.75, 1.75, 6): R_ = facing((math.cos(a), math.sin(a), 0)); c = np.array([r1 * math.cos(a), r1 * math.sin(a), zz[j - 1] + (zz[j] - zz[j - 1]) * (.26 + .30 * q)]); g.lathe([('brass_c', [(.046 * k, -.004 * k), (.046 * k, .009 * k), (.033 * k, .012 * k), (.030 * k, .003 * k)])], None, 24, c, R_); g.add(np.c_[circ(.031 * k, 24), np.full(24, .004 * k)] @ R_.T + c, np.arange(24)[None], 'win', False, rng.random())
        for a in np.arange(9) * TAU / 9: g.box((r1 * 1.17 * math.cos(a), r1 * 1.17 * math.sin(a), z0 + .055 * k), (.02 * k, .02 * k, .03 * k), 'lamp')
    # feed pipes from the deck down to the hex nut, and oil runs on the needle
    for a, m, r in ((CAM0 + 1.45, 'rose_s', .0075), (CAM0 - 1.35, 'steel_p', .0060), (CAM0 + 2.5, 'rose_s', .0070)):
        u = np.array([math.cos(a), math.sin(a), 0]); p = [u * .205 + [0, 0, .70], u * .205 + [0, 0, .60], u * .200 + [0, 0, .50], u * .180 + [0, 0, .465], u * .140 + [0, 0, .460], u * .090 + [0, 0, .460]]; t = np.linspace(0, 5, 40); P = np.stack([np.interp(t, range(6), [q[k] for q in p]) for k in range(3)], 1); P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; g.tube(P, r, m, 10)
        for q in (p[1], p[2]): g.lathe([('brass_p', [(r, -.005), (r * 1.8, -.004), (r * 1.8, .004), (r, .005)])], None, 8, q, smooth=False)
        g.lathe([('brass_p', [(r, -.008), (r * 1.9, -.007), (r * 1.9, .007), (r, .008)])], None, 6, u * .112 + [0, 0, .460], facing(u), smooth=False)
    for a, z0, z1, r in ((CAM0 + .62, .318, .226, .0026), (CAM0 - .40, .262, .214, .0020), (CAM0 - 1.15, .300, .232, .0024)):
        z = np.linspace(z0, z1, 24); rad = np.interp(z, [.18, .186, .201, .206, .2115, .224, .242, .264, .288, .314, .330, .345], [.0345, .0328, .0328, .038, .0372, .0374, .0422, .0482, .0547, .0627, .0692, .0722]) + .0004; w = a + .05 * np.sin(z * 70); g.tube(np.c_[rad * np.cos(w), rad * np.sin(w), z], r * (.30 + .70 * np.linspace(0, 1, 24) ** 2), 'bead', 10); g.ball((rad[-1] * math.cos(w[-1]), rad[-1] * math.sin(w[-1]), z1), r * 1.30, 'bead', 12, 1.35)
    return g.obj(W, 'dropper')

def platform(W):
    """The bearing being oiled: a giant ruby with its oil cup, in a gold setting, inside an engraved, railed platform (fixed, radius under .30)."""
    g = G(); z = -.300; seg = 144
    g.lathe([('gold_c', [(.1170, z + .004), (.1030, z - .004), (.0880, z - .016), (.0680, z - .027), (.0450, z - .034), (.0220, z - .037)])], None, seg)          # gold cup behind the ruby, so it glows
    g.lathe([('ruby', [(.1180, z + .010), (.1120, z + .0125), (.1030, z + .0095), (.0880, z - .001), (.0680, z - .0120), (.0450, z - .0190), (.0260, z - .0220)]), ('steel_p', [(.0215, z - .030), (.0215, z - .012), (.0170, z - .0065), (.0080, z - .0035), (0, z - .0030)]), ('ink', [(.0260, z - .0220), (.0260, z - .034), (.02, z - .034)])], None, seg)
    g.lathe([('oil', [(.0560, z - .0155), (.0540, z - .0150), (.0240, z - .0160), (.0216, z - .0140)])], None, seg)
    g.lathe([('gold_p', [(.1420, z + .004), (.1390, z + .0125)]), ('gold_c', [(.1390, z + .0125), (.1235, z + .0125)]), ('gold_p', [(.1235, z + .0125), (.1180, z + .0085)])], None, seg)
    for k in range(3): a = CAM0 + .55 + k * TAU / 3; screw(g, (.1500 * math.cos(a), .1500 * math.sin(a), z + .003), .0165, ang=a + .7, h=.0120)
    g.lathe([('steel_p', [(.2060, z - .004), (.2060, z + .0025)]), ('steel_p', [(.2060, z + .0025), (.2040, z + .0045)]), ('steel_c', [(.2040, z + .0045), (.1440, z + .0045)]), ('steel_p', [(.1440, z + .0045), (.1420, z + .0020)])], None, seg)
    for k in range(120): a = k * TAU / 120; L = .0130 if k % 10 == 0 else .0085 if k % 5 == 0 else .0050; g.box((( .2020 - L / 2) * math.cos(a), (.2020 - L / 2) * math.sin(a), z + .0046), (L, .0010 if k % 5 else .0016, .0003), 'ink', rot=a)
    for k in range(12): a = CAM0 + .05 + k * TAU / 12; t = G(); t.text(str(k * 5), .0105, 'ink'); g.put(t, (.1810 * math.cos(a), .1810 * math.sin(a), z + .0049), rz(a + PI / 2))
    g.lathe([('enamel', [(.2600, z + .0035), (.2590, z + .0050), (.2080, z + .0050), (.2065, z + .0035)]), ('gold_p', [(.2640, z - .004), (.2640, z + .0055)]), ('gold_p', [(.2640, z + .0055), (.2625, z + .0070), (.2605, z + .0070), (.2595, z + .0050)])], None, seg)
    for k, s in enumerate(ROMAN): a = CAM0 + PI - k * TAU / 12; t = G(); t.text(s, .0300, 'ink', spacing=.9); V = t.V[0]; V[:, 0] *= .72; g.put(t, (.2330 * math.cos(a), .2330 * math.sin(a), z + .0053), rz(a + PI / 2))
    for k in range(60): a = CAM0 + k * TAU / 60; g.box((.2545 * math.cos(a), .2545 * math.sin(a), z + .0051), (.0055, .0026 if k % 5 == 0 else .0011, .0003), 'ink', rot=a)
    for rr in (.2515, .2575): g.lathe([('ink', [(rr + .0004, z + .0053), (rr - .0004, z + .0053)])], None, seg)
    g.lathe([('brass_p', [(.2990, z - .040), (.2990, z + .0025)]), ('brass_p', [(.2990, z + .0025), (.2975, z + .0045)]), ('brass_c', [(.2975, z + .0045), (.2640, z + .0045)])], None, seg); a = np.linspace(0, TAU, 97); railing(g, np.c_[.2950 * np.cos(a), .2950 * np.sin(a), np.full(97, z + .0045)], .0100, 'brass_s', 1, .0007)
    return g.obj(W, 'platform')

def center_wheel(W):
    """The platform's outer ring is the hub of the whole movement: 140 teeth that mesh with the first wheel of every arm."""
    g = G(); s = .36713; b = .0016; tooth_band(g, 140, 0, .0135, .337, 'rose_c', 'rose_p', 'rose_s', b, scale=s)
    g.lathe([('rose_p', [(.337, .0135), (.336, .0125)]), ('ink', [(.336, .0125), (.3345, .0125)]), ('rose_p', [(.3345, .0125), (.3335, .0135)]), ('rose_c', [(.3335, .0135), (.3050, .0135)]), ('rose_p', [(.3050, .0135), (.3035, .012)]), ('rose_s', [(.3035, .012), (.3035, 0)])], None, 144)
    for k in range(20): a = k * TAU / 20; jewel(g, (.3190 * math.cos(a), .3190 * math.sin(a), .0135), .0042, screws=0) if k % 2 else screw(g, (.3190 * math.cos(a), .3190 * math.sin(a), .0135), .0052, ang=a * 3)
    return g.obj(W, 'center_wheel')

def stand(W, bag):
    """Everything that tends the drop: a horseshoe gallery open towards the camera, lamp arms, gauges, winches and the crew. Fills 'bag' with people and props."""
    g = G(); z = -.2955; c = lambda a, r, zz: np.array([r * math.cos(a), r * math.sin(a), zz]); a0, a1 = CAM0 + math.radians(78), CAM0 + math.radians(282); zg = -.045; a = np.linspace(a0, a1, 73); rng = np.random.default_rng(21)
    g.lathe([('brass_p', [(.2480, zg - .006), (.2480, zg)]), ('deck', [(.2480, zg), (.2040, zg)]), ('brass_p', [(.2040, zg), (.2040, zg - .006)]), ('bronze_s', [(.2040, zg - .006), (.2480, zg - .006)])], None, 73, arc=(a0, a1))
    for e in (a0, a1): g.box(c(e, .226, zg - .006), (.046, .004, .007), 'brass_p', rot=e)
    railing(g, np.array([c(q, .2462, zg) for q in a]), .0100, 'brass_s', 2, .0007); railing(g, np.array([c(q, .2058, zg) for q in a]), .0100, 'brass_s', 2, .0007)
    for q in np.linspace(a0 + .06, a1 - .06, 9):
        g.lathe([('steel_p', [(.0075, 0), (.0075, .006), (.0045, .012)]), ('steel_p', [(.0045, .012), (.0036, .120), (.0045, .228)]), ('gold_p', [(.0045, .228), (.0080, .236), (.0080, .243)])], None, 16, c(q, .2840, z)); u = np.linspace(0, 1, 9); g.tube(np.array([c(q, .284 - .050 * k, z + .243 - .022 * (1 - k) ** 2 * 0 + .0025 * k) for k in u]), .0035, 'steel_p', 6); g.tube(np.array([c(q, .283 - .045 * k, z + .20 + .046 * k ** 1.5) for k in u]), .0022, 'brass_p', 6)
    ar = [(a0 + .03, .252), (a1 - .03, .252)]
    for q, r in ar: g.put(ladder(1.02, .030), c(q, r, z), rz(q + PI / 2), .25)
    # lamp arms: jointed brass arms with shaded lamps turned on the drop, and one big lens
    for q, r, hz, out, hd in ((CAM0 + 1.18, .276, .105, .205, .0125), (CAM0 - 1.22, .276, .125, .208, .0125), (CAM0 + 2.05, .232, .330, .205, .0140), (CAM0 - 2.15, .232, .345, .205, .0140), (CAM0 + PI, .232, .300, .205, .0130)):
        base = c(q, r, z if r > .25 else zg); g.lathe([('brass_p', [(.0110, 0), (.0110, .004), (.0060, .008), (.0040, .012)])], None, 20, base); el = c(q, r + .010, z + hz); tip = c(q, out, z + hz + .020); g.tube([base + [0, 0, .010], el], .0026, 'brass_s', 8); g.ball(el, .0058, 'steel_p', 12); g.tube([el, tip], .0022, 'brass_s', 8); d = -tip / np.linalg.norm(tip); R_ = facing(d)
        g.lathe([('brass_p', [(.0030, -.010), (.0050, -.006)]), ('rose_p', [(.0050, -.006), (hd, .010), (hd * 1.04, .011)]), ('enamel', [(hd * .98, .0105), (.004, -.002)])], None, 24, tip, R_); g.ball(tip + R_ @ [0, 0, .002], .0048, 'lamp', 10)
    # small wheelwork that drives the feed, standing on the platform on both sides
    for q, r, s, m, st in ((CAM0 + .92, .2800, .0150, 'brass', 'a4'), (CAM0 - .95, .2800, .0165, 'rose', 's5'), (CAM0 + 1.62, .279, .0140, 'steel', 'a4'), (CAM0 - 1.66, .279, .0150, 'brass', 'a4')):
        R_ = facing(c(q + PI / 2, 1, 0)); p = c(q, r, z + .024); g.put(wheel(30, st, m), p, R_, s); g.put(wheel(18, 'rim', 'steel'), p + c(q, s * .42, s * 1.42), R_, s * .6); g.box(c(q, r, z) + R_ @ [0, 0, -.003], (.0040, .0320, .0300), 'nickel_g', rot=rz(q), bev=.0008); g.tube([p - R_ @ [0, 0, .004], p + R_ @ [0, 0, .006]], .0020, 'steel_p', 8, caps=True)
    P = lambda n, q, r, zz, f, s=1.0: bag(n, c(q, r, zz), HS * s, f)          # f: which way they face (their +x)
    L = lambda q: q + PI                                                        # facing the drop
    for k, (dq, r, n) in enumerate(((.30, .272, 'p3'), (.44, .282, 'p7'), (-.28, .270, 'p1'), (-.46, .281, 'p6'), (.70, .272, 'p5'), (-.70, .272, 'p0'), (1.05, .270, 'p3'), (-1.08, .271, 'p11'), (1.32, .283, 'p8'), (-1.40, .284, 'p2'), (1.85, .275, 'p4'), (-1.9, .276, 'p1'), (2.4, .275, 'p5'), (-2.5, .276, 'p0'), (0.02, .281, 'p10'), (-.12, .270, 'p8'), (.14, .186, 'p3'), (-.62, .176, 'p3'), (.86, .180, 'p11'), (-1.30, .182, 'p6'), (1.5, .178, 'p0'), (2.2, .180, 'p3'), (-2.3, .18, 'p11'))): P(n, CAM0 + dq, r, z if r > .264 else -.2955, L(CAM0 + dq) + (rng.uniform(-.4, .4) if r > .264 else 0))
    for k, q in enumerate(np.linspace(a0 + .10, a1 - .10, 17)): P(('p4', 'p3', 'p0', 'p4', 'p11', 'p5', 'p4')[k % 7], q + rng.uniform(-.04, .04), .2120 if k % 3 else .238, zg, L(q) + rng.uniform(-.2, .2))
    for dq, r, n in ((-.22, .226, 'p2'), (-.30, .232, 'p3'), (.52, .222, 'p8'), (.60, .236, 'p1'), (-.95, .228, 'p11'), (1.18, .232, 'p3'), (.10, .246, 'p9'), (-1.5, .235, 'p5'), (1.62, .226, 'p7')): P(n, CAM0 + dq, r, -.2948, L(CAM0 + dq) + rng.uniform(-1.2, 1.2))
    for dq, r, n in ((-.18, .240, 'barrel'), (.56, .240, 'crates2'), (-1.02, .240, 'barrel2'), (1.12, .240, 'cart')): bag(n, c(CAM0 + dq, r, -.2948), HS * .8, CAM0 + dq + .8)
    for dq in np.arange(-3.0, 3.1, .42): bag('lamp', c(CAM0 + dq + .07, .2905, z), HS * .75, 0)
    for dq, n, r in ((.36, 'barrel', .288), (.40, 'barrel', .288), (.385, 'barrel2', .281), (-.36, 'crates', .286), (.62, 'cart', .282), (-.82, 'barrel', .288), (-.86, 'barrel2', .287), (1.22, 'crates2', .287), (-1.18, 'crates', .288), (-.58, 'spare0', .283), (.80, 'spare1', .290), (.18, 'gauge', .290), (-.20, 'gauge', .290), (1.0, 'gauge', .290), (1.76, 'barrel', .286), (-1.78, 'crates', .286)): bag(n, c(CAM0 + dq, r, z), HS * (.9 if n[0] != 's' else .55), CAM0 + dq + 1.2)
    for q in np.linspace(a0 + .22, a1 - .22, 8): bag('lamp', c(q, .2440, zg), HS * .7, 0)
    # the crew on the dropper's gallery and the men on ropes beside the needle
    zd = .718
    for k, dq in enumerate(np.linspace(-2.6, 2.6, 19)): P(('p0', 'p4', 'p1', 'p5', 'p10', 'p7', 'p3')[k % 7], CAM0 + dq + rng.uniform(-.05, .05), rng.uniform(.170, .222), zd, rng.uniform(0, TAU), 1.1)
    for dq in np.linspace(-2.7, 2.7, 10): bag('lamp', c(CAM0 + dq, .226, zd), HS, 0)
    for dq, n in ((.9, 'barrel'), (.97, 'barrel'), (-.8, 'crates'), (-1.5, 'spare0'), (1.8, 'crates2'), (.3, 'barrel2')): bag(n, c(CAM0 + dq, .205, zd), HS * .9, dq)
    for q, r, zz, n in ((CAM0 + 1.25, .098, .262, 'p4'), (CAM0 - 1.30, .104, .286, 'p3'), (CAM0 - .9, .118, .384, 'p6')):
        p = c(q, r, zz); g.box(p - [0, 0, .0012], (.0090, .0130, .0012), 'paint', rot=q, col=(.30, .19, .1, 1)); [g.tube([p + rz(q) @ [0, s * .006, 0], c(q, r + .002, zz + .022), c(q, .220, .705)], .0005, 'paint', 4, col=(.40, .33, .22, 1)) for s in (-1, 1)]; P(n, q, r, zz, L(q))
    return g.obj(W, 'stand')
