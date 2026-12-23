"""Clocks 6 to 10, a carriage clock, a painted wall clock and floating debris."""
from clib import *
import clocks_a as a
from clocks_a import coll, ang, handpart, add_hand, add_pend, frame2d, bob, column_ends, ball_finial, book, crossband, escutcheon, dial_square, woodface, fretloops, INFO
M = {}


def ring_disc(b, r0, r1, t, at, uv, mat, seg=128): b.add(yax(lathe([(r0, 0), (r0, t - .0002), (r0 + .0002, t), (r1 - .0003, t), (r1, t - .0003), (r1, 0)], seg, 30)).at(*at).planar(*uv), mat)


# ------------------------------------------------------------------ 6
def tavern():
    A = 'CLK_tavern'; C = coll(A); b = Builder(); L = M['lacquer']; cz = -.365; R = .352; G = M['gilt']; yd = -.150
    # dial: three boards, lacquered as one
    b.add(yax(lathe([(R, 0), (R * .5, .0006), (0, .0008)], 128, 60)).at(0, yd, cz).planar(0, cz, R), M['d_tavern'])
    b.add(woodface(yax(lathe([(.335, -.030), (.372, -.028), (.3785, -.018), (.380, -.004), (.3775, .004), (.372, .0085), (.3705, .0125), (.3655, .0165), (.3595, .0165), (.3565, .012), (.3545, .0045), (.3505, .0025), (.349, -.002)], 160, 25))).at(0, yd, cz), L)
    b.add(yax(lathe([(.3545, .0048), (.3555, .0085), (.3570, .0122), (.3580, .0127)], 160)).at(0, yd - .0004, cz), G); b.add(yax(lathe([(0, -.030), (.340, -.029)], 96)).at(0, yd, cz), M['inside'])
    b.add(woodface(yax(lathe([(.30, 0), (.300, .125)], 64))).at(0, -.005, cz), M['inside'])
    # trunk with ears at the shoulders
    tw = .134; z1 = -.66; z0 = -1.262; yt = -.128
    b.add(rbox(-tw, tw, yt, 0, z0, z1, .003, 'z'), L)
    ear = spline([(tw, -.960), (tw + .006, -.935), (tw + .038, -.905), (tw + .062, -.862), (tw + .050, -.820), (tw + .028, -.812), (tw + .034, -.785), (tw + .070, -.765), (tw + .102, -.715), (tw + .110, -.655)], 5); q = [(0, -.95), (tw - .004, -.95)] + ear + [(.12, -.60), (0, -.60)]; b.add(plate([mir([(x, z) for x, z in q])], .030, .0025, res=3).at(0, yt + .010, 0), L)
    for s in (-1, 1): e = [(x * s - s * .007, yt - .0058, z + .004) for x, z in ear[3:-2]]; b.add(tube(e, .0016, 6), G)
    b.add(rbox(-.040, .040, yt - .010, yt + .01, -.765, -.722, .002, 'x'), L)
    # door with its painted garden, gilt edge
    dx = .096; d0, d1 = -1.225, -.975; d1 = -.790 - .02
    b.add(rbox(-dx, dx, yt - .012, yt + .002, d0, d1, .003, 'z', cut=.05), L); q = rbox(-dx + .010, dx - .010, yt - .0135, yt - .008, d0 + .010, d1 - .010, .0008); b.add(q.planar(0, (d0 + d1) / 2, dx - .010, (d1 - d0) / 2 - .010), M['t_panel'])
    frame2d(b, -dx, dx, d0, d1, yt, [(-.004, .010), (-.002, .014), (.001, .0155), (.004, .014), (.006, .010), (.008, .006), (.010, 0)], L); escutcheon(b, dx - .016, (d0 + d1) / 2, yt - .0137, .75)
    for z in (d0 + .06, d1 - .06): b.add(tube([(-dx - .004, yt - .015, z - .016), (-dx - .004, yt - .015, z + .016)], .003, 10), M['brass'])
    # moulding and the shaped foot
    b.add(mould(sides3(2 * tw, yt, 0), chain(('z', .004), bead(.008), ('o', .002), ogee(.020, -.004), ('z', .004), o0=.012, z0=z0 - .020)), L)
    P = [(.150, 0), (.152, -.018), (.146, -.040), (.128, -.062), (.120, -.084), (.112, -.092), (.085, -.096), (.0, -.098)]; q = [(0, 0)] + spline(P, 5); f = [mir([(x, z) for x, z in reversed(q)])]
    b.add(plate(f, .012, .002, res=3).at(0, yt - .012, z0 - .016), L); b.add(rbox(-.143, .143, yt - .010, 0, z0 - .056, z0 - .014, .003, 'x'), L); b.add(rbox(-.112, .112, yt - .008, 0, z0 - .104, z0 - .05, .004, 'x'), L)
    for s in (-1, 1): e = [(x * s * .93, yt - .0185, z0 - .020 + z * .90) for x, z in spline(P[:-1], 5)]; b.add(tube(e, .0014, 6), G)
    b.add(plate([circle(.018, 28, (0, .012)), circle(.006, 16, (0, .016))], .003).at(0, -.002, 0), M['iron'])
    body = b.make(A, C); t = ang(8, 47)
    H = [(0, -.030), (.012, -.026), (.017, -.010), (.017, .008), (.010, .020), (.0068, .032), (.0062, .100), (.010, .108), (.030, .124), (.034, .144), (.021, .168), (.007, .186), (.0015, .206), (0, .207)]; N_ = [(0, -.108), (.010, -.106), (.017, -.092), (.013, -.076), (.006, -.064), (.0065, -.022), (.012, -.012), (.0135, 0), (.012, .012), (.0065, .022), (.0050, .12), (.0032, .262), (.0008, .278), (0, .279)]
    add_hand(A, 'hour', body, C, handpart(H, [[(0, .118), (.016, .134), (.012, .150), (0, .165), (-.012, .150), (-.016, .134)]], .0022).at(0, -.0012, 0), (0, yd - .007, cz), t['hour'], 'gilt'); add_hand(A, 'minute', body, C, handpart(N_, (), .002).at(0, -.001, 0), (0, yd - .013, cz), t['minute'], 'gilt', (.010, .009)); return A


# ------------------------------------------------------------------ 7
def handle(b, w, h, z, mat, r=.0034):
    """bail handle with a turned grip, on two posts"""
    k = w / 2; q = spline([(-k, 0, 0), (-k * 1.10, 0, h * .30), (-k * .98, 0, h * .66), (-k * .62, 0, h * .90), (0, 0, h), (k * .62, 0, h * .90), (k * .98, 0, h * .66), (k * 1.10, 0, h * .30), (k, 0, 0)], 7); n = len(q); rr = []
    for i in range(n): x = q[i][0] / k; m = abs(x); up = q[i][2] > h * .5; rr.append(r * (.80 + (.62 * math.exp(-(m / .17) ** 2) + .35 * math.exp(-((m - .42) / .05) ** 2) + .30 * math.exp(-((m - .62) / .05) ** 2) if up else 0)))
    b.add(tube(q, rr, 16).at(0, 0, z), mat)
    for s in (-1, 1): b.add(lathe([(0, -.010), (r * 1.9, -.010), (r * 2.0, -.008), (r * 1.2, -.005), (r * 1.6, -.001), (r * 1.7, .003), (r * 1.0, .006), (0, .0065)], 24).at(s * k, 0, z), mat)


def bracket():
    A = 'CLK_bracket'; C = coll(A); b = Builder(); E = M['ebon']; w = .228; yf = -.068; yb = .072; cz = .150; B = M['brass']
    for x in (-.100, .100):
        for y in (-.062, .062): b.add(lathe([(0, 0), (.007, 0), (.0115, .003), (.0125, .007), (.0105, .0115), (.006, .013), (.006, .015), (0, .015)], 24).at(x, y, 0), B)
    pt = sides3(w, yf, yb); b.add(rbox(-w / 2 - .010, w / 2 + .010, yf - .010, yb + .001, .013, .024, .002, 'x'), E); b.add(mould(pt, chain(('z', .005), ogee(.012, -.008), ('o', -.002), ('z', .002), o0=.011, z0=.0235)), E)
    for s in (-1, 1):
        b.add(rbox(min(s * w / 2, s * (w / 2 - .010)), max(s * w / 2, s * (w / 2 - .010)), yf + .012, yb, .036, .266, .0015, 'z'), E)
        L = [rect(-.045, .050, .165, .225)]; n = 5     # brass sound frets in the sides
        for i in range(n):
            for j in range(3): L.append([(-.045 + (i + .5) * .019 + .0065 * math.sin(k) * (1 + .3 * math.cos(3 * k)), .165 + (j + .5) * .020 + .0072 * math.cos(k) * (1 + .3 * math.cos(3 * k))) for k in np.arange(16) / 16 * 2 * PI])
        b.add(plate(L, .0014, .0002).rot('Z', 90).at(s * (w / 2 + .0006), 0, 0), B); b.add(rbox(min(s * (w / 2), s * (w / 2 + .0002)), max(s * w / 2, s * (w / 2 + .0002)), -.044, .049, .166, .224, .0001), M['black'])
    b.add(rbox(-w / 2, w / 2, yb - .008, yb, .036, .266, .0015, 'z'), E); b.add(rbox(-w / 2, w / 2, yf + .012, yb, .262, .268, .001, 'x'), E); b.add(rbox(-w / 2, w / 2, yf + .012, yb, .034, .038, .001, 'x'), E)
    ho = w / 2; hi = .0875; hb, ht = .036, .266       # door
    b.add(rbox(-ho, ho, yf, yf + .011, hb, cz - hi, .0015, 'x'), E); b.add(rbox(-ho, ho, yf, yf + .011, cz + hi, ht, .0015, 'x'), E)
    for s in (-1, 1): b.add(rbox(min(s * hi, s * ho), max(s * hi, s * ho), yf, yf + .011, cz - hi, cz + hi, .0015, 'z'), E); escutcheon(b, s * (ho + hi) / 2, cz - .01, yf - .0004, .50)
    frame2d(b, -hi, hi, cz - hi, cz + hi, yf, [(-.0035, -.008), (-.0035, .0005), (-.002, .002), (0, .003), (.002, .002), (.0035, 0), (.0035, -.001)], E)
    L = [rect(-.072, .072, cz + hi + .0055, ht - .006)]; [L.append([(x + .0062 * math.sin(k) * (1 + .3 * math.cos(4 * k)), (cz + hi + ht) / 2 + .0062 * math.cos(k) * (1 + .3 * math.cos(4 * k))) for k in np.arange(16) / 16 * 2 * PI]) for x in np.linspace(-.062, .062, 8)]
    b.add(plate(L, .0014, .0002).at(0, yf - .0005, 0), B); b.add(rbox(-.071, .071, yf - .0002, yf + .001, cz + hi + .0065, ht - .007, .0001), M['black'])
    dial_square(b, 0, cz, .0885, yf + .017, 'd_bracket', .575, .90, 'bracket', None, True, 1.0); b.add(rbox(-.07, .07, yf + .02, .035, cz - .07, cz + .075, .001), M['brass_dull'])
    b.add(mould(pt, chain(bead(.004), ('o', .001), ogee(.009, .007), ('o', .002), ('z', .003), ovolo(.004, .003), ('z', .002), o0=0, z0=.2645)), E); b.add(rbox(-w / 2 - .012, w / 2 + .012, yf - .012, yb, .284, .2885, .0015, 'x'), E)
    rc = [(-.104, -.058), (.104, -.058), (.104, .062), (-.104, .062)]; b.add(mould(rc, [(0, 0), (0, .003), (-.002, .004), (-.003, .009), (-.008, .016), (-.018, .021), (-.032, .024), (-.042, .029), (-.047, .036), (-.048, .040), (-.045, .041), (-.045, .044), (-.046, .0445)], True).at(0, 0, .288), E); b.add(rbox(-.0595, .0595, -.0135, .0175, .327, .3326, .0006), E)
    for x in (-.106, .106):
        for y in (-.062,): b.add(ball_finial(.030, .0072, 20).at(x, y, .288), B)
    handle(b, .078, .040, .3345, B); body = b.make(A, C)
    g = Builder(); g.add(pane(-hi - .002, hi + .002, cz - hi - .002, cz + hi + .002, yf + .0055, seed=21), M['glass']); g.make(A + '__glass', C, body, ao=0); t = ang(8, 21); s_ = .60; ya = yf + .0148
    add_hand(A, 'hour', body, C, handpart(a.HOUR1, a.HOUR1H, .0010, s_).at(0, -.0008, 0), (0, ya - .0012, cz), t['hour'], 'blued'); add_hand(A, 'minute', body, C, handpart(a.MIN1, [[(0, .0195), (.0032, .024), (0, .031), (-.0032, .024)]], .0009, .62).at(0, -.0008, 0), (0, ya - .0035, cz), t['minute'], 'blued', (.0028, .003))
    p = Builder(); pv = (0, ya + .0016, cz + .005); p.add(yax(lathe([(0, .0008), (.0036, .0007), (.0040, .0003), (.0040, 0)], 24)).at(0, pv[1], cz + .34 * .0885), B); p.add(rbox(-.0003, .0003, pv[1] - .0001, pv[1] + .0001, cz + .025, cz + .029, .00005), M['black'])
    add_pend(A, body, C, p, pv, 'mock pendulum: the small brass disc that shows in the curved slot under XII. swing +-22 degrees, period 0.9 s', -13); return A


# ------------------------------------------------------------------ 8
def longcase_oak():
    A = 'CLK_longcase_oak'; C = coll(A); b = Builder(); W = M['oak']; yb = .115; yf = -.108; yT = -.070; I = M['inside']
    b.add(rbox(-.205, .205, yf, yb, .055, .47, .004, 'z'), W); q = [(0, .062)] + [(.10, .062)] + spline([(.10, .062), (.125, .052), (.133, .030), (.150, .012), (.158, 0)], 4)[1:] + [(.219, 0), (.219, .080), (0, .080)]; L = [(x, z) for x, z in q]; b.add(plate([L[1:-1] + [(-x, z) for x, z in reversed(L[1:-1])]], .014, .0015).at(0, yf - .008, 0), W)
    for s in (-1, 1): b.add(plate([[(-.108, 0), (-.060, 0), (-.045, .035), (-.02, .055), (.05, .055), (.075, .03), (.085, 0), (.115, 0), (.115, .08), (-.108, .08)]], .013, .0015).rot('Z', 90).at(s * .2125, 0, 0), W)
    b.add(mould(sides3(.410, yf - .001, yb), chain(bead(.006), ('o', -.006), o0=.014, z0=.079)), W)
    # fielded panel in the base
    b.add(rbox(-.150, .150, yf - .0065, yf + .002, .135, .415, .005, 'z', seg=3), W); frame2d(b, -.158, .158, .127, .423, yf, [(-.004, 0), (-.003, .003), (0, .0045), (.003, .003), (.004, 0)], W)
    ci = lambda h, o, n=8: [(-o * math.sin(PI / 2 * i / n), h * (1 - math.cos(PI / 2 * i / n))) for i in range(n + 1)]
    b.add(mould(sides3(.31, yT, yb), chain(('z', .008), ('o', -.005), ci(.042, .038), ('o', -.002), ('z', .005), ('o', -.003), o0=.053, z0=.468)), W)
    for s in (-1, 1): b.add(rbox(min(s * .155, s * .141), max(s * .155, s * .141), yT, yb, .47, 1.44, .003, 'z'), W); b.add(rbox(min(s * .142, s * .113), max(s * .142, s * .113), yT, yT + .017, .47, 1.44, .001, 'z'), W)
    b.add(rbox(-.141, .141, yb - .012, yb, .47, 1.9, .001, 'z'), I); b.add(rbox(-.115, .115, yT, yT + .017, .47, .565, .001, 'x'), W); b.add(rbox(-.115, .115, yT, yT + .017, 1.36, 1.44, .001, 'x'), W); b.add(rbox(-.141, .141, yT + .017, yb - .012, .47, .480, .001), I)
    b.add(mould(sides3(.31, yT, yb), chain(bead(.007), ('o', .003), cavetto(.036, .036), ('o', .004), ('z', .006), o0=.001, z0=1.418)), W)
    # hood
    b.add(rbox(-.206, .206, -.127, yb, 1.465, 1.507, .003, 'x'), W); b.add(mould(sides3(.412, -.127, yb), chain(('z', .006), ovolo(.008, .004), ('z', .003), ogee(.012, -.007), o0=.001, z0=1.474)), W)
    for s in (-1, 1): b.add(rbox(min(s * .198, s * .184), max(s * .198, s * .184), -.100, yb, 1.507, 1.905, .002, 'z'), W)
    b.add(rbox(-.19, .19, yb - .01, yb, 1.48, 1.93, .001, 'z'), I); zc0, zc1 = 1.507, 1.880
    for s in (-1, 1):
        x = s * .183; h = zc1 - zc0; sh = [(.0125, .030), (.0135, .05), (.0138, h * .33), (.0125, h * .7), (.0112, h - .030)]; b.add(lathe([(0, 0), (.0185, 0), (.0185, .012), (.0165, .013), (.0178, .017), (.0165, .021), (.0145, .023), (.0150, .026)] + sh + [(.0140, h - .027), (.0140, h - .023), (.0118, h - .021), (.0135, h - .015), (.0172, h - .011), (.0178, h - .010), (.0178, h), (0, h)], 32).at(x, -.108, zc0), W)
    ho, hi = .1625, .148; cz = 1.692; yh = -.112; z0h, z1h = 1.512, 1.876
    b.add(rbox(-ho, ho, yh, yh + .017, z0h, cz - hi, .0015, 'x'), W); b.add(rbox(-ho, ho, yh, yh + .017, cz + hi, z1h, .0015, 'x'), W)
    for s in (-1, 1): b.add(rbox(min(s * hi, s * ho), max(s * hi, s * ho), yh, yh + .017, cz - hi, cz + hi, .0015, 'z'), W)
    frame2d(b, -hi, hi, cz - hi, cz + hi, yh, [(-.004, -.011), (-.004, 0), (-.002, .002), (.001, .002), (.003, 0), (.003, -.002)], W); b.add(tube([(ho + .0015, yh - .002, 1.56), (ho + .0015, yh - .002, 1.59)], .0025, 8), M['brass'])
    b.add(rbox(-.152, .152, yh + .030, yh + .032, cz - .152, cz + .152, .0006, cut=.03).planar(0, cz, .150), M['d_oak']); b.add(rbox(-.08, .08, yh + .034, .055, 1.60, 1.80, .002), M['brass_dull']); b.add(rbox(-.13, .13, -.06, .09, 1.462, 1.478, .002, 'x'), I)
    for q in ((-.17, .17, cz - .165, cz - hi), (-.17, .17, cz + hi, cz + .165), (-.17, -hi, cz - hi, cz + hi), (hi, .17, cz - hi, cz + hi)): b.add(rbox(q[0], q[1], yh + .019, yh + .031, q[2], q[3], .0005), M['black'])
    b.add(rbox(-.199, .199, -.120, yb, 1.880, 1.925, .002, 'x'), W); b.add(mould(sides3(.398, -.120, yb), chain(bead(.005), ('o', .002), ogee(.014, .010), ('o', .002), ('z', .005), ('o', .003), ('z', .004), o0=.001, z0=1.918)), W); b.add(rbox(-.214, .214, -.136, yb, 1.940, 1.948, .002, 'x'), W)
    # swan neck pediment: two S curves ending in brass-centred scrolls
    lo = [(.214, 0), (.214, .020), (.190, .022), (.160, .034), (.132, .062), (.112, .094), (.092, .116), (.068, .126), (.050, .120), (.040, .104), (.046, .088), (.060, .084), (.070, .094)]; inn = [(.070, .080), (.052, .070), (.040, .055), (.036, .030), (.034, 0)]
    for s in (-1, 1):
        L = [(s * x, z) for x, z in [lo[0]] + spline(lo[1:10], 5) + spline(inn, 4)]; b.add(plate([L], .018, .0015, res=3).at(0, -.120, 1.947), W)
        rail = [(s * x, -.1335, 1.947 + z + .0015) for x, z in spline(lo[1:], 6)]; b.add(tube(rail, .0062, 10), W); rail = [(s * x * (1 if x < .1 else .985), -.1330, 1.947 + z - .011) for x, z in spline(lo[1:8], 6)]; b.add(tube(rail, .0028, 8), W)
        b.add(yax(lathe([(0, .0075), (.0035, .007), (.0055, .005), (.0095, .0045), (.0125, .003), (.0135, 0)], 28)).at(s * .058, -.1285, 1.947 + .104), M['brass'])
    b.add(rbox(-.020, .020, -.128, -.092, 1.947, 1.985, .002, 'z'), W); b.add(ball_finial(.090, .0175).at(0, -.110, 1.985), M['brass'])
    # weights and lines in the open trunk
    for x, z in ((-.062, .74), (.062, .98)):
        for s in (-1, 1): b.add(tube([(x + s * .014, .030, 1.47), (x + s * .014, .030, z + .225)], .0010, 6), M['gut'])
        b.add(yax(lathe([(.002, -.004), (.017, -.004), (.0145, 0), (.017, .004), (.002, .004)], 24)).at(x, .030, z + .225), M['brass']); b.add(tube([(x, .030, z + .172), (x, .030, z + .225)], .002, 6), M['iron']); b.add(lathe([(0, 0), (.027, .001), (.0285, .004), (.028, .168), (.025, .173), (.006, .176), (0, .176)], 28).wob(.0006, 40).at(x, .030, z), M['iron'])
    body = b.make(A, C); g = Builder(); g.add(pane(-hi - .003, hi + .003, cz - hi - .003, cz + hi + .003, yh + .010, seed=31), M['glass']); g.make(A + '__glass', C, body, ao=0)
    # trunk door left ajar
    d = Builder(); dx, d0, d1 = .1115, .567, 1.358; q = [(-dx, d0), (dx, d0), (dx, d1 - .040)] + spline([(dx, d1 - .040), (dx - .018, d1 - .036), (dx - .035, d1 - .018), (dx - .060, d1 - .006), (0, d1)], 5)[1:]; q += [(-x, z) for x, z in reversed(q[2:-1])]; p = plate([q], .018, .0012, 'z').at(0, yT - .004 + .009, 0); d.add(p, W)
    out = [(x * 1.0, z) for x, z in q]; d.add(mould(out, [(-.003, .0), (-.003, .003), (0, .006), (.004, .0055), (.0065, .003), (.0065, 0)], True).rot('X', 90).at(0, yT - .001, 0), W); escutcheon(d, -dx + .017, .985, yT - .0045, .9)
    for z in (.68, 1.24): d.add(tube([(dx + .003, yT - .005, z - .02), (dx + .003, yT - .005, z + .02)], .003, 10), M['brass'])
    o = d.make(A + '__door', C, body, (dx + .003, yT - .005, d0), (0, 0, rad(66)), ao=.05); INFO[A].append(dict(object=o.name, axis='local Z', note='trunk door, hinged on the right. 0 = shut, positive opens outward; delivered 66 degrees open so the pendulum and weights show'))
    t = ang(3, 5, 17); ya = yh + .0285; H = [(0, -.009), (.006, -.007), (.0085, 0), (.006, .007), (.0030, .011), (.0024, .040), (.0055, .046), (.0105, .053), (.0100, .062), (.0050, .069), (.0022, .076), (.0008, .092), (0, .093)]; N_ = [(0, -.034), (.004, -.031), (.0018, -.014), (.0050, -.006), (.0066, 0), (.0050, .006), (.0024, .011), (.0018, .075), (.0045, .081), (.0060, .088), (.0030, .095), (.0014, .101), (.0006, .131), (0, .132)]
    add_hand(A, 'hour', body, C, handpart(H, [[(0, .049), (.0062, .057), (0, .0665), (-.0062, .057)]], .0013).at(0, -.001, 0), (0, ya - .0015, cz), t['hour'], 'brass'); add_hand(A, 'minute', body, C, handpart(N_, [[(0, .083), (.0030, .088), (0, .093), (-.0030, .088)]], .0012).at(0, -.001, 0), (0, ya - .005, cz), t['minute'], 'brass', (.004, .005)); add_hand(A, 'second', body, C, handpart(a.SEC1, (), .0008, .82), (0, ya - .0005, cz + .33 * .150), t['second'], 'blued', (.0018, .002))
    p = Builder(); py = -.012; zB = .700; p.add(tube([(0, py, 1.685), (0, py, zB + .03)], .0022, 8), M['iron']); p.add(bob(.055, .024).at(0, py, zB), M['bob']); p.add(rbox(-.004, .004, py - .001, py + .001, zB - .085, zB - .05, .0004), M['steel']); p.add(lathe([(0, 0), (.007, 0), (.0075, .006), (0, .008)], 18).at(0, py, zB - .073), M['brass'])
    add_pend(A, body, C, p, (0, py, 1.685), 'one second pendulum (period 2 s), swing up to +-2 degrees, seen through the open trunk door', -1.3); return A


# ------------------------------------------------------------------ wheels shared by 9, 10 and the debris
def pinion(n, r, l, seg=0):
    L = []
    for i in range(n):
        k = 2 * PI * i / n; s = 2 * PI / n
        for u, q in ((-.30, .62), (-.24, .92), (0, 1.), (.24, .92), (.30, .62)): L.append((r * q * math.sin(k + u * s), r * q * math.cos(k + u * s)))
    return plate([L], l, .0001)


def wheelset(b, x, z, yw, n, r, y0, y1, spokes=4, pin=None, mat='brass', kind='cog', t=.0020, ar=.0012, phase=0., collet=True):
    """wheel, hub collet, arbor with pivots, and its pinion"""
    b.add(wheel(n, r, spokes=spokes, t=t, kind=kind).rot('Y', phase).at(x, yw, z), M[mat]); b.add(arbor(y0, y1, ar).at(x, 0, z), M['steel'])
    if collet: b.add(yax(lathe([(ar, -t / 2 - .0022), (ar * 2.4, -t / 2 - .0020), (ar * 3.0, -t / 2), (ar * 3.0, t / 2), (ar * 2.2, t / 2 + .0008), (ar, t / 2 + .0010)], 20)).at(x, yw, z), M[mat])
    if pin: b.add(pinion(pin[0], pin[1], pin[2]).rot('Y', 11).at(x, pin[3], z), M['steel'])


def screw(b, x, y, z, r=.0022, mat='blued', s=-1):
    q = yax(lathe([(r, 0), (r, r * .35), (r * .85, r * .55), (0, r * .62)], 18)); k = rbox(-r * .95, r * .95, -r * .66, -r * .50, -r * .11, r * .11, r * .02).rot('Y', float(rng.uniform(0, 180)))
    if s > 0: q.rot('Z', 180); k.rot('Z', 180)
    b.add(q.at(x, y, z), M[mat]); b.add(k.at(x, y, z), M['black'])


def pillar(l, r): return lathe([(0, 0), (r * .8, 0), (r * .8, l * .05), (r * 1.25, l * .06), (r * 1.25, l * .10), (r * .72, l * .13), (r * .62, l * .22), (r * .80, l * .40), (r * 1.05, l * .45), (r * 1.25, l * .48), (r * 1.25, l * .52), (r * 1.05, l * .55), (r * .80, l * .60), (r * .62, l * .78), (r * .72, l * .87), (r * 1.25, l * .90), (r * 1.25, l * .94), (r * .8, l * .95), (r * .8, l), (0, l)], 24).rot('X', 90)


def anchor(w, h, t):
    """recoil anchor: two curved arms with pallets"""
    H = [(0, h * .16), (w * .16, h * .13), (w * .40, -h * .10), (w * .56, -h * .50), (w * .60, -h * .95), (w * .50, -h * 1.0), (w * .42, -h * .62), (w * .28, -h * .30), (w * .10, -h * .16), (0, -h * .15)]; return plate([mir(spline(H, 4))], t, .0002)


# ------------------------------------------------------------------ 9
def skeleton():
    A = 'CLK_skeleton'; C = coll(A); b = Builder(); B = M['brass']; E = M['ebon']; cz = .228
    ov = lambda p: p.xf(Matrix.Diagonal((1, .74, 1, 1))) ; b.add(ov(lathe([(0, 0), (.126, 0), (.133, .003), (.134, .010), (.131, .014), (.127, .016), (.124, .022), (.1235, .026), (.126, .028), (.126, .031), (.1215, .033), (.1205, .0295), (.1125, .0295), (.1115, .034), (.108, .036), (0, .036)], 128, 30)), E)
    b.add(ov(lathe([(.100, .036), (.099, .0385), (0, .0386)], 96)), M['velvet'])
    # two pierced plates built of scrolled strokes
    S = [([(.074, .040), (.078, .052), (.066, .066), (.052, .080), (.046, .104), (.052, .130), (.060, .152)], lambda t: .0135 - .004 * t), ([(.060, .150), (.066, .176), (.074, .206), (.074, .236), (.062, .268), (.040, .292), (.016, .312), (0, .338)], lambda t: .0105 - .003 * t), ([(.046, .104), (.030, .116), (.012, .112), (0, .100)], lambda t: .008), ([(.052, .130), (.034, .140), (.016, .148), (0, .150)], lambda t: .009),
         ([(.066, .066), (.050, .058), (.036, .062), (.032, .074), (.040, .082), (.048, .077)], lambda t: .0075 - .004 * t), ([(.062, .268), (.076, .276), (.086, .268), (.086, .256), (.077, .252)], lambda t: .007 - .004 * t), ([(.030, .300), (.040, .312), (.036, .324), (.026, .322)], lambda t: .006 - .003 * t), ([(.074, .225), (.050, .228), (.020, .228), (0, .228)], lambda t: .0075), ([(.040, .292), (.022, .286), (0, .288)], lambda t: .0075)]
    for y in (-.022, .022):
        for i, (q, f) in enumerate(S): p = plate([ribbon2d(spline(q, 8), f)], .0032, .0004).at(0, y + i * .00005, 0); b.mirror(p, B)
        b.add(plate([rect(-.0055, .0055, .100, .338)], .0033, .0004).at(0, y - .0002, 0), B); b.add(plate([circle(.012, 32, (0, .150))], .0036, .0004).at(0, y, 0), B); b.add(plate([circle(.011, 32, (0, cz))], .0036, .0004).at(0, y, 0), B); b.add(plate([circle(.010, 28, (0, .288))], .0036, .0004).at(0, y, 0), B)
        b.add(plate([mir([(0, .345), (.007, .350), (.011, .345), (.007, .357), (.003, .362), (0, .376)])], .003, .0004).at(0, y, 0), B)
        for s in (-1, 1): b.add(lathe([(0, 0), (.012, 0), (.0125, .002), (.009, .004), (.007, .007), (.009, .009), (.0085, .011), (0, .012)], 24).at(s * .074, y, .0385 - .004), B)
    for x, z in ((.052, .130), (-.052, .130), (.074, .236), (-.074, .236), (.040, .292), (-.040, .292), (.066, .066), (-.066, .066)):
        b.add(pillar(.042, .0036).at(x, .021, z), B); screw(b, x, -.0238, z); screw(b, x, .0238, z, s=1)
    # train: great wheel and fusee, centre, third, escape
    wheelset(b, 0, .150, -.006, 96, .042, -.026, .024, 6, None, t=.0024, ar=.0022); fus = [(.006, 0)]
    for i in range(9): z = .002 + i * .0020; r = .0235 - .0095 * (i / 8) ** .8; fus += [(r, z), (r - .0010, z + .0006), (r - .0010, z + .0012), (r, z + .0018)]
    b.add(yax(lathe(fus + [(.006, .0215)], 40)).at(0, .0165, .150), B); wheelset(b, 0, cz, .010, 84, .033, -.030, .024, 5, (10, .0048, .009, -.004)); wheelset(b, .034, .262, .001, 72, .025, -.024, .024, 5, (8, .0040, .008, .011), phase=9)
    b.add(yax(lathe([(0, 0), (.022, 0), (.0225, .001), (.0225, .030), (.022, .031), (0, .031)], 48)).at(-.048, .016, .100), B); b.add(arbor(-.024, .024, .0018).at(-.048, 0, .100), M['steel']); b.add(tube([(-.048, -.004, .1228), (-.020, -.002, .1270), (-.006, -.002, .1275)], .0009, 6), M['steel'])
    b.add(wheel(48, .018, spokes=4, t=.0014).at(0, -.0290, cz), B); b.add(wheel(40, .013, spokes=0, t=.0012).at(-.030, -.0290, cz + .006), B)
    # the ring dial on four feet
    r = .066; yd = -.0345; ring_disc(b, .625 * r, r, .0016, (0, yd, cz), (0, cz, r), M['d_skeleton'])
    for k in (45, 135, 225, 315): b.add(yax(lathe([(.0018, 0), (.0018, .012)], 10)).at(.055 * math.sin(rad(k)), -.0225, cz + .055 * math.cos(rad(k))), B)
    b.add(rbox(-.004, .004, .020, .034, .331, .336, .0006), B)
    body = b.make(A, C, ao=.03)
    def turning(nm, x, z, build, note):
        q = Builder(); build(q); o = q.make(f'{A}__{nm}', C, body, (x, 0, z), ao=0); INFO[A].append(dict(object=o.name, axis='local Y', note=note))
    turning('escape_wheel', 0, .288, lambda q: wheelset(q, 0, .288, .012, 30, .0215, -.024, .024, 4, (8, .0036, .008, .001), kind='esc', t=.0012), 'escape wheel. steps 6 degrees clockwise (positive) at every half swing')
    q = Builder(); q.add(anchor(.030, .016, .0036).at(0, .012, .3155), M['steel']); q.add(arbor(-.020, .030, .0013).at(0, 0, .3155), M['steel']); q.add(tube([(0, .029, .3155), (0, .029, .235)], .0012, 8), M['steel']); o = q.make(A + '__anchor', C, body, (0, 0, .3155), (0, rad(3), 0), ao=0); INFO[A].append(dict(object=o.name, axis='local Y', note='anchor and crutch, rocks with the pendulum (same angle)'))
    g = Builder(); D = [(.1155, .030), (.1155, .250)] + [(.1155 * math.cos(k) ** .85, .250 + .148 * math.sin(k)) for k in np.linspace(0, PI / 2, 16)][1:-1] + [(.012, .3975), (0, .398)]; g.add(ov(lathe(D, 96, 80)).boxuv('z'), M['dome']); g.make(A + '__dome', C, body, ao=0)
    t = ang(5, 56); add_hand(A, 'hour', body, C, handpart(a.HOUR1, a.HOUR1H, .0009, .47).at(0, -.0006, 0), (0, yd - .0032, cz), t['hour'], 'blued'); add_hand(A, 'minute', body, C, handpart(a.MIN1, [[(0, .0195), (.0032, .024), (0, .031), (-.0032, .024)]], .0008, .52).at(0, -.0006, 0), (0, yd - .0052, cz), t['minute'], 'blued', (.0024, .003))
    p = Builder(); py = .033; p.add(tube([(0, py, .333), (0, py, .095)], .0013, 8), M['steel']); p.add(bob(.021, .009, 40).at(0, py, .088), M['bob']); p.add(lathe([(0, 0), (.0035, 0), (.0035, .003), (0, .004)], 14).at(0, py, .062), B); add_pend(A, body, C, p, (0, py, .333), 'short pendulum behind the plates, period 1.0 s, swing up to +-6 degrees', 4); return A


# ------------------------------------------------------------------ 10
def movement():
    A = 'CLK_movement'; C = coll(A); b = Builder(); B = M['brass']; D = M['brass_dull']; w, h = .056, .072; ya, yb = -.027, .027; O = -.006
    HO = [(-.018, -.034), (.0, .000), (.026, .020), (-.022, .030), (-.004, .050)]
    foot = lambda k: [(-w, -h), (-w * .52, -h), (-w * .45, -h + .012), (w * .45, -h + .012), (w * .52, -h), (w, -h), (w, h * .72), (w * .86, h * .80), (w * .60, h * .84), (w * .46, h), (-w * .46, h), (-w * .60, h * .84), (-w * .86, h * .80), (-w, h * .72)]
    win = [[(-.046, -.056), (-.024, -.062), (.004, -.060), (.012, -.048), (.004, -.018), (-.008, -.010), (-.030, -.010), (-.047, -.020)], [(.022, -.056), (.044, -.058), (.047, -.030), (.044, .002), (.036, .010), (.020, .006), (.010, -.008), (.014, -.034)], [(-.046, .004), (-.032, -.001), (-.012, .002), (-.006, .012), (-.012, .021), (-.034, .022), (-.047, .018)], [(-.044, .038), (-.020, .042), (-.012, .050), (-.015, .058), (-.034, .056), (-.045, .050)], [(.008, .034), (.026, .030), (.044, .026), (.046, .046), (.028, .058), (.010, .058), (.004, .046)]]
    b.add(plate([foot(0)] + [spline(q, 5, True) for q in win], .0030, .0005).at(0, ya, 0), B); b.add(plate([foot(0)], .0030, .0005).at(0, yb, 0), B)
    for sx in (-1, 1):
        for z in (-h * .86, h * .62): b.add(pillar(.052, .0044).at(sx * w * .84, yb - .001, z), B); screw(b, sx * w * .84, ya - .0015, z, .0032); screw(b, sx * w * .84, yb + .0015, z, .0032, s=1)
    for x, z in HO:
        for y, s in ((ya - .0014, 1), (yb + .0014, -1)): q = yax(lathe([(.0028, 0), (.0027, .0005), (.0014, .0006), (.0010, .0002)], 20)); q = q if s > 0 else q.rot('Z', 180); b.add(q.at(x, y, z), D)
    # six wheels
    wheelset(b, HO[0][0], HO[0][1], .016, 96, .0335, -.034, .031, 4, None, t=.0026, ar=.0022); b.add(yax(lathe([(.0025, 0), (.0215, 0), (.0215, .0016)] + [x for i in range(12) for x in ((.0170, .0020 + i * .0018), (.0178, .0029 + i * .0018))] + [(.0205, .0240), (.0205, .0255), (.0025, .0255)], 44)).at(HO[0][0], .0140, HO[0][1]), B)
    b.add(tube([(HO[0][0] + .0186 * math.cos(k), .0125 - k * .000286, HO[0][1] + .0186 * math.sin(k)) for k in np.linspace(0, 2 * PI * 7, 150)] + [(HO[0][0] + .0187, .0125 - .0127, HO[0][1] - .036)], .0008, 6), M['gut'])
    b.add(wheel(24, .0110, spokes=0, t=.0016, kind='esc').at(HO[0][0], .0190, HO[0][1]), M['steel']); b.add(plate([ribbon2d(spline([(.004, -.019), (.000, -.026), (-.008, -.030)], 5), lambda t: .004 - .0025 * t)], .0014).at(0, .0190, 0), M['steel'])
    wheelset(b, *HO[1], .006, 80, .0270, -.050, .031, 4, (10, .0050, .009, .017)); wheelset(b, *HO[2], -.004, 72, .0225, -.031, .031, 4, (8, .0042, .009, .006), phase=7); wheelset(b, *HO[3], -.012, 64, .0190, -.031, .031, 4, (8, .0038, .008, -.004), phase=4)
    b.add(wheel(60, .0205, spokes=4, t=.0014).at(0, ya - .0065, 0), B); b.add(wheel(44, .0140, spokes=0, t=.0014).at(.0320, ya - .0050, -.004), B); b.add(yax(lathe([(.0032, 0), (.0032, .013), (.0024, .0135)], 20)).at(0, ya - .0065, 0), B); b.add(arbor(ya - .010, ya, .0016).at(.032, 0, -.004), M['steel'])
    b.add(plate([ribbon2d([(-.0265, .0615), (.0265, .0615)], .0075), circle(.0016, 12, (0, .0615))], .0030, .0005).at(0, yb + .010, 0), B); [b.add(rbox(s * .0225 - .003, s * .0225 + .003, yb + .001, yb + .009, .0585, .0645, .0006), B) or screw(b, s * .0225, yb + .0115, .0615, .0022, s=1) for s in (-1, 1)]
    b.add(rbox(-.003, .003, yb + .011, yb + .024, .066, .070, .0005), B); b.add(rbox(-.004, .004, yb + .001, yb + .012, .0640, .0685, .0006), B)
    body = b.make(A, C, ao=.025)
    q = Builder(); wheelset(q, *HO[4], .004, 30, .0185, -.031, .031, 4, (7, .0034, .008, -.012), kind='esc', t=.0012); o = q.make(A + '__escape_wheel', C, body, (HO[4][0], 0, HO[4][1]), ao=0); INFO[A].append(dict(object=o.name, axis='local Y', note='escape wheel, 30 teeth; positive = clockwise from the front'))
    q = Builder(); q.add(anchor(.0265, .0135, .0036).at(-.001, .004, .0740), M['steel']); q.add(arbor(-.030, .038, .0014).at(-.001, 0, .0740), M['steel']); q.add(tube(spline([(-.001, .037, .0740), (-.001, .040, .050), (-.001, .041, .012), (-.001, .046, .006), (-.001, .052, .006)], 6), .0011, 8), M['steel']); o = q.make(A + '__anchor', C, body, (-.001, 0, .0740), (0, rad(-3), 0), ao=0); INFO[A].append(dict(object=o.name, axis='local Y', note='anchor with crutch, rocks +-4 degrees')); return A


# ------------------------------------------------------------------ extras
def carriage():
    A = 'CLK_carriage'; C = coll(A); b = Builder(); B = M['brass']; w, d = .041, .036; z0, z1 = .014, .114
    def slab(z, st):  # stepped moulding round a rectangle
        b.add(mould([(-w, -d), (w, -d), (w, d), (-w, d)], st, True).at(0, 0, z), B)
    slab(0, [(-.03, 0), (.0055, 0), (.0062, .001), (.0062, .004), (.0045, .0055), (.0040, .0075), (.0015, .0095), (.0010, .0115), (.0012, .0140), (-.004, .0142)]); slab(z1, [(-.004, 0), (.0012, 0), (.0010, .002), (.0016, .0045), (.0040, .0065), (.0046, .0085), (.0046, .0110), (.0035, .0125), (-.010, .0127)])
    b.add(rbox(-w, w, -d, d, .012, .0142, .0004), B)
    for a_ in ((-w, w, -d, -.024), (-w, w, .024, d), (-w, -.028, -.024, .024), (.028, w, -.024, .024)): b.add(rbox(*a_, z1 + .006, z1 + .0132, .0008), B)
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = sx * (w - .003), sy * (d - .003); b.add(rbox(x - .003, x + .003, y - .003, y + .003, z0, z1, .0008, 'z'), B)
    b.add(rbox(-.0335, .0335, -.027, -.0255, z0 + .002, z1 - .003, .0003).planar(0, (z0 + z1) / 2, .040, .0475), M['d_carriage'])
    for y in (-.021, .014): b.add(rbox(-.028, .028, y, y + .002, z0, z1 - .012, .0004), B)
    for s in (-1, 1): b.add(pillar(.033, .0028).at(s * .024, .0135, z0 + .01), B); b.add(pillar(.033, .0028).at(s * .024, .0135, z1 - .020), B)
    b.add(yax(lathe([(0, 0), (.019, 0), (.0195, .001), (.0195, .012), (0, .013)], 48)).at(0, .010, .042), B); wheelset(b, 0, .042, -.006, 80, .021, -.02, .015, 0); wheelset(b, .010, .070, .002, 64, .014, -.02, .015, 4, (8, .003, .006, -.008)); wheelset(b, -.012, .084, .008, 56, .011, -.02, .015, 4)
    b.add(rbox(-.020, .020, -.020, .013, z1 - .012, z1 - .010, .0003), B); b.add(wheel(30, .0085, spokes=3, t=.001, rim=.2).rot('X', 90).at(0, -.004, z1 - .004), B); b.add(tube([(.0045 * (1 - i / 60) * math.cos(i * .5), -.004 + .0045 * (1 - i / 60) * math.sin(i * .5), z1 - .0015) for i in range(56)], .00018, 5), M['blued']); b.add(rbox(-.002, .002, -.010, .013, z1 - .0002, z1 + .0012, .0002), B)
    handle(b, .058, .030, z1 + .016, B, .0024); body = b.make(A, C, ao=.02); g = Builder(); i0, i1 = z0 - .0005, z1 + .001
    for s in (-1, 1): g.add(pane(-.036, .036, i0, i1, s * (d - .003), 0), M['glass']); g.add(pane(-.031, .031, i0, i1, 0, 0).rot('Z', 90).at(s * (w - .003), 0, 0), M['glass'])
    g.add(pane(-.029, .029, -.025, .025, 0, 0).rot('X', 90).at(0, 0, z1 + .010), M['glass']); g.make(A + '__glass', C, body, ao=0)
    t = ang(9, 18); zc = .064 + .22 * .0475; H = [(0, -.004), (.0014, -.003), (.0018, 0), (.0008, .003), (.0006, .0105), (.0022, .0125), (.0014, .0155), (.0003, .0185), (0, .019)]; N_ = [(0, -.005), (.0012, -.0045), (.0016, 0), (.0007, .003), (.0005, .017), (.0017, .019), (.0010, .0215), (.0002, .026), (0, .0263)]
    add_hand(A, 'hour', body, C, handpart(H, (), .0005, b=.0001).at(0, 0, 0), (0, -.0282, zc), t['hour'], 'blued'); add_hand(A, 'minute', body, C, handpart(N_, (), .0004, b=.0001).at(0, 0, 0), (0, -.0290, zc), t['minute'], 'blued', (.001, .0012)); return A


def painted_wall():
    A = 'CLK_painted_wall'; C = coll(A); b = Builder(); W = M['oak']; w = .125; z0, z1 = -.245, .010; cz = -.135; yf = -.092; H = .150
    # shield board: square with an arched head
    zc_ = -.085; L = [(-w, z0), (w, z0), (w, zc_ + .030), (w - .012, zc_ + .036)] + [((w - .012) * math.cos(k), zc_ + .036 + .100 * math.sin(k)) for k in np.linspace(0, PI, 24)][1:-1] + [(-w + .012, zc_ + .036), (-w, zc_ + .030)]; p = plate([L], .011, .002, res=3, grain='z').at(0, yf, 0); p.planar(0, (z0 + zc_ + .136) / 2, (zc_ + .136 - z0) / 2); b.add(p, M['d_shield'])
    [b.add(rbox(q_ * .078 - .006, q_ * .078 + .006, -.037, 0, z0 + .03, zc_ + .066, .001, 'z'), M['inside']) for q_ in (-1, 1)]; b.add(rbox(-.085, .085, yf + .006, -.036, z0 + .025, zc_ + .070, .002, 'z'), M['inside']); b.add(rbox(-.090, .090, yf + .010, -.034, z0 + .018, z0 + .027, .002, 'x'), W); b.add(rbox(-.090, .090, yf + .010, -.034, zc_ + .068, zc_ + .077, .002, 'x'), W); b.add(plate([circle(.012, 24, (0, 0)), circle(.004, 14, (0, .002))], .002).at(0, -.0015, 0), M['iron']); b.add(rbox(-.006, .006, -.028, 0, -.034, -.028, .0005), M['iron']); b.add(rbox(-.074, .074, -.004, 0, -.045, .006, .001, 'x'), M['inside'])
    # chains and plain iron weights
    k = np.arange(14) / 14 * 2 * PI
    for x, ze, wt in ((-.034, -.62, True), (.034, -.50, True), (-.018, -.42, False), (.018, -.47, False)):
        n = int((z0 + .022 - ze) / .0072)
        for i in range(n):
            z = z0 + .022 - i * .0072; r = i % 2; q = [(x + (.0025 * math.sin(a_) if r else 0), -.050 + (0 if r else .0025 * math.sin(a_)), z + .0050 * math.cos(a_)) for a_ in k]; b.add(tube(q, .00065, 6, True), M['brass_dull'])
        if wt: b.add(tube([(x + .005 * math.sin(a_), -.050, ze - .002 + .007 * math.cos(a_)) for a_ in k], .0011, 6, True), M['iron']); b.add(lathe([(0, 0), (.0150, .001), (.0168, .004), (.0168, .088), (.0150, .092), (.005, .096), (.003, .102), (0, .103)], 28).wob(.0004, 60).at(x, -.050, ze - .109), M['iron'])
        else: b.add(tube([(x + .009 * math.sin(a_), -.050, ze - .006 + .009 * math.cos(a_)) for a_ in np.arange(20) / 20 * 2 * PI], .0014, 8, True), M['brass_dull'])
    body = b.make(A, C); t = ang(6, 41); zc = (z0 + zc_ + .136) / 2 - .31 * (zc_ + .136 - z0) / 2; k_ = .62 * w / .125
    H_ = [(0, -.012), (.005, -.010), (.007, 0), (.004, .008), (.0022, .012), (.002, .026), (.008, .032), (.008, .040), (.002, .048), (.0006, .057), (0, .058)]; N_ = [(0, -.012), (.0045, -.010), (.006, 0), (.0035, .008), (.0018, .012), (.0016, .046), (.0058, .052), (.0050, .060), (.0012, .067), (.0005, .076), (0, .077)]
    add_hand(A, 'hour', body, C, handpart(H_, (), .0012, 1.12).at(0, 0, 0), (0, yf - .0085, zc), t['hour'], 'brass'); add_hand(A, 'minute', body, C, handpart(N_, (), .0011, 1.10).at(0, 0, 0), (0, yf - .0110, zc), t['minute'], 'brass', (.003, .004))
    p = Builder(); py = -.024; p.add(tube([(0, py, -.03), (0, py, -.355)], .0011, 8), M['iron']); p.add(bob(.026, .008, 40).at(0, py, -.368), M['bob']); add_pend(A, body, C, p, (0, py, -.03), 'thin wire pendulum behind the board, bob swings below it. period 1.17 s, up to +-8 degrees', -5); return A


def debris(name, build, note):
    def f():
        A = 'CLK_debris_' + name; C = coll(A); b = Builder(); build(b); b.make(A, C, ao=.01); INFO[A] = []; return A
    return f


def d_great(b): wheelset(b, 0, 0, 0, 96, .034, -.026, .030, 4, None, t=.0026, ar=.0022); b.add(yax(lathe([(.0025, 0), (.0190, 0), (.0190, .0016)] + [x for i in range(9) for x in ((.0150, .0020 + i * .0018), (.0158, .0029 + i * .0018))] + [(.0182, .0186), (.0182, .0200), (.0025, .0200)], 40)).at(0, -.002, 0), M['brass'])
def d_hour(b): b.add(handpart(a.HOUR1, a.HOUR1H, .0014).at(0, 0, -.040), M['blued'])
def d_minute(b): b.add(handpart(a.MIN1, [[(0, .0195), (.0032, .024), (0, .031), (-.0032, .024)]], .0013).at(0, 0, -.058), M['blued'])
def d_bell(b): R = .045; b.add(lathe([(R * 1.04, 0), (R * 1.01, .003), (R * .96, .012), (R * .88, .022), (R * .72, .032), (R * .46, .038), (.004, .040), (.0035, .0385), (R * .45, .0360), (R * .70, .0300), (R * .86, .0205), (R * .94, .0105), (R * 1.0, .0), (R * 1.04, 0)], 64, 40).at(0, 0, -.018), M['bell'])


F = {'tavern': tavern, 'bracket': bracket, 'longcase_oak': longcase_oak, 'skeleton': skeleton, 'movement': movement, 'carriage': carriage, 'painted_wall': painted_wall,
     'debris_greatwheel': debris('greatwheel', d_great, ''), 'debris_centrewheel': debris('centrewheel', lambda b: wheelset(b, 0, 0, .004, 72, .026, -.026, .026, 4, (8, .0044, .010, -.010)), ''), 'debris_escapewheel': debris('escapewheel', lambda b: wheelset(b, 0, 0, 0, 30, .0195, -.022, .022, 4, (7, .0036, .009, .010), kind='esc', t=.0013), ''),
     'debris_smallwheel': debris('smallwheel', lambda b: wheelset(b, 0, 0, 0, 56, .015, -.018, .018, 3, (8, .0034, .008, .008)), ''), 'debris_hourhand': debris('hourhand', d_hour, ''), 'debris_minutehand': debris('minutehand', d_minute, ''), 'debris_bell': debris('bell', d_bell, ''), 'debris_pillar': debris('pillar', lambda b: b.add(pillar(.052, .0046).at(0, .026, 0), M['brass']), '')}
