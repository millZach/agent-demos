"""Two more early designs for the clock walls: a hooded wall clock with everything hanging in the open, and a narrow ebonised longcase."""
from clib import *
import clocks_a as a
from clocks_a import coll, ang, handpart, add_hand, add_pend, frame2d, bob, column_ends, ball_finial, escutcheon, dial_square, INFO
M = {}
CI = lambda h, o, n=8: [(-o * math.sin(PI / 2 * i / n), h * (1 - math.cos(PI / 2 * i / n))) for i in range(n + 1)]


def hood(b, w, yf, yb, z0, cz, half, W, dialmat, spname, ri, ro, col=.0115):
    """architectural hood: rail, columns with gilt caps, glazed door, entablature and a low triangular pediment. returns top z"""
    B = M['brass']; G = M['gilt']; k = w / 2; zt = cz + half + .040; hi = half - .0025; ho = half + .024; yh = yf + .006
    b.add(rbox(-k, k, yf, yb, z0, z0 + .026, .002, 'x'), W); b.add(mould(sides3(w, yf, yb), chain(('z', .004), ovolo(.007, .003), ('z', .002), ogee(.009, -.005), o0=.001, z0=z0 + .002)), W)
    za = z0 + .026
    for s in (-1, 1): b.add(rbox(min(s * k * .97, s * (k * .97 - .012)), max(s * k * .97, s * (k * .97 - .012)), yf + .022, yb, za, zt, .0015, 'z'), W)
    b.add(rbox(-k * .95, k * .95, yb - .008, yb, za, zt + .02, .001, 'z'), M['inside'])
    for s in (-1, 1):
        for y, r in ((yf + .012, col), (yb - .016, col * .9)):
            x = s * (k - .016 if y < 0 else k * .99); e = column_ends(r); H = zt - za; b.add(lathe(e, 24).at(x, y, za), G); b.add(lathe([(p, -z) for p, z in e][::-1], 24).at(x, y, zt), G); b.add(lathe([(r * .98, .02), (r * 1.05, H * .33), (r * .86, H - .02)], 24).at(x, y, za), W)
    b.add(rbox(-ho, ho, yh, yh + .014, za, cz - hi, .0015, 'x'), W); b.add(rbox(-ho, ho, yh, yh + .014, cz + hi, zt, .0015, 'x'), W)
    for s in (-1, 1): b.add(rbox(min(s * hi, s * ho), max(s * hi, s * ho), yh, yh + .014, cz - hi, cz + hi, .0015, 'z'), W); escutcheon(b, s * (hi + ho) / 2, cz, yh - .0004, .52)
    frame2d(b, -hi, hi, cz - hi, cz + hi, yh, [(-.004, -.009), (-.004, .001), (-.002, .0028), (0, .0034), (.0025, .0025), (.004, 0), (.004, -.001)], W)
    dial_square(b, 0, cz, half, yh + .021, dialmat, ri, ro, spname); q = half + .012
    for r in ((-q, q, cz - q, cz - hi), (-q, q, cz + hi, cz + q), (-q, -hi, cz - hi, cz + hi), (hi, q, cz - hi, cz + hi)): b.add(rbox(r[0], r[1], yh + .013, yh + .024, r[2], r[3], .0005), M['black'])
    b.add(rbox(-half * .7, half * .7, yh + .025, yb - .03, cz - half * .8, cz + half * .8, .0015), M['brass_dull'])
    b.add(rbox(-k * .985, k * .985, yf + .001, yb, zt - .001, zt + .034, .002, 'x'), W)
    for s in (-1, 0, 1):       # cast mounts on the frieze: a winged mask made of leaves
        for i, (dx, dz, an) in enumerate(((0, 0, 0), (.011, .001, 62), (-.011, .001, -62), (.022, -.001, 78), (-.022, -.001, -78))): b.add(plate([mir([(0, -.007), (.0032, -.004), (.0045, .001), (.0026, .007), (0, .011)])], .0030, .0009).rot('Y', an).at(s * k * .60 + dx, yf - .0006 - i * .0002, zt + .016 + dz), G)
    b.add(mould(sides3(w * .985, yf + .001, yb), chain(bead(.005), ('o', .002), ogee(.012, .009), ('o', .002), ('z', .004), ovolo(.005, .003), ('z', .002), o0=.001, z0=zt + .030)), W); e = k * .985 + .017; z1 = zt + .0605; b.add(rbox(-e, e, yf - .015, yb, z1 - .006, z1 + .001, .0015, 'x'), W)
    ph = w * .17; b.add(plate([[(-e + .002, z1), (e - .002, z1), (0, z1 + ph)]], .016, .001).at(0, yf + .010, 0), W)
    sl = math.degrees(math.atan2(ph, e)); L = math.hypot(ph, e)
    for s in (-1, 1): r = rbox(0, L + .003, yf - .016, yb, -.002, .009, .002, 'x'); r2 = rbox(0, L - .004, yf - .010, yf + .004, -.008, -.001, .002, 'x'); [b.add(q.rot('Y', sl) if s > 0 else q.rot('Y', sl).mirx(), W) and q.at(0, 0, z1 + ph) for q in (r, r2)]
    for dx, dz, an, sc in ((0, .008, 0, 1.5), (.016, .002, 65, 1.4), (-.016, .002, -65, 1.4), (.034, -.002, 80, 1.3), (-.034, -.002, -80, 1.3)): b.add(plate([mir([(x * sc, z * sc) for x, z in ((0, -.007), (.0032, -.004), (.0045, .001), (.0026, .007), (0, .011))])], .0034, .001).rot('Y', an).at(dx, yf + .0012, z1 + ph * .30 + dz), G)
    b.add(ball_finial(.052, .0115).at(0, yf + .012, z1 + ph + .006), B); [b.add(ball_finial(.044, .0100).at(s * (e - .010), yf + .006, z1 + .003), B) for s in (-1, 1)]
    g = Builder(); g.add(pane(-hi - .002, hi + .002, cz - hi - .002, cz + hi + .002, yh + .007, seed=int(w * 1000)), M['glass']); return g, yh


def hands(A, body, C, cz, ya, half, t, second=False):
    s_ = half / .14; add_hand(A, 'hour', body, C, handpart(a.HOUR1, a.HOUR1H, .0012, s_).at(0, -.001, 0), (0, ya - .0014, cz), t['hour'], 'blued'); add_hand(A, 'minute', body, C, handpart(a.MIN1, [[(0, .0195), (.0032, .024), (0, .031), (-.0032, .024)]], .0011, s_).at(0, -.001, 0), (0, ya - .0045, cz), t['minute'], 'blued', (.0036, .004))


def hooded_wall():
    A = 'CLK_hooded_wall'; C = coll(A); b = Builder(); W = M['ebon']; yf = -.185; w = .300; half = .110; cz = -.215; z0 = -.385
    g, yh = hood(b, w, yf, -.004, z0, cz, half, W, M_DIAL('hooded'), 'bracket', .60, .90)
    # oak bracket it stands on
    b.add(rbox(-w / 2 - .004, w / 2 + .004, yf - .004, 0, z0 - .018, z0, .0025, 'x'), M['ebon'])
    for s in (-1, 1): q = [(0, 0), (.150, 0), (.150, -.014)] + spline([(.150, -.014), (.120, -.030), (.095, -.030), (.070, -.055), (.062, -.090), (.040, -.105), (.018, -.112), (.012, -.145), (0, -.150)], 5)[1:]; b.add(plate([[(-x, z) for x, z in q]], .020, .0018, res=3).rot('Z', 90).at(s * .118, 0, z0 - .018), W)
    b.add(rbox(-.13, .13, -.016, 0, z0 - .10, z0 - .018, .002, 'x'), W)
    # ropes, brass-cased weights and the free ends
    rope = lambda pts: tube(pts, .0024, 9, twist=(3, 90, .30)); y = -.105
    def line(x, z1, zb_, m=.002): n = int((z1 - zb_) / .0024); return [(x + m * math.sin(i / n * 7), y + m * .6 * math.sin(i / n * 5), z1 + (zb_ - z1) * i / n) for i in range(n + 1)]
    for x, zw, xf, ze in ((-.070, -.80, -.040, -.62), (.070, -1.02, .042, -.72)):
        b.add(rope(line(x, z0 - .015, zw + .010, .0012)), M['rope']); b.add(rope(line(xf, z0 - .015, ze, .006)), M['rope']); b.add(tube([(xf, y + .010 * math.sin(k), ze - .010 + .010 * math.cos(k)) for k in np.arange(20) / 20 * 2 * PI], .0032, 9, True), M['lead'])
        b.add(tube([(x + .0065 * math.sin(k), y, zw + .005 + .0075 * math.cos(k)) for k in np.arange(18) / 18 * 2 * PI], .0013, 8, True), M['iron']); b.add(lathe([(0, -.175), (.024, -.1745), (.0262, -.171), (.0262, -.166), (.0252, -.164), (.0252, -.014), (.0262, -.012), (.0262, -.007), (.024, -.003), (.010, 0), (0, .001)], 40).wob(.0002, 50).at(x, y, zw), M['brass'])
    b.add(rbox(-.012, .012, -.004, 0, -.055, -.010, .001), M['iron'])
    body = b.make(A, C); g.make(A + '__glass', C, body, ao=0); t = ang(11, 13); hands(A, body, C, cz, yh + .0188, half, t)
    p = Builder(); py = -.050; zB = -1.165; p.add(tube([(0, py, -.170), (0, py, zB + .02)], .0021, 8), M['iron']); p.add(bob(.050, .024).at(0, py, zB), M['bob']); p.add(lathe([(0, 0), (.007, 0), (.0075, .006), (0, .008)], 18).at(0, py, zB - .070), M['brass']); p.add(rbox(-.0035, .0035, py - .001, py + .001, zB - .080, zB - .045, .0004), M['steel'])
    add_pend(A, body, C, p, (0, py, -.170), 'long one second pendulum swinging in the open below the hood (period 2 s), swing up to +-2.5 degrees', 1.7); return A


def longcase_ebony():
    A = 'CLK_longcase_ebony'; C = coll(A); b = Builder(); W = M['ebon']; yb = .100; yf = -.095; yT = -.062; half = .1215; cz = 1.590; z0 = 1.405; w = .335
    b.add(rbox(-.170, .170, yf, yb, .055, .40, .003, 'z'), W); b.add(mould(sides3(.340, yf, yb), chain(('z', .050), bead(.008), CI(.016, .010), o0=.013, z0=.018)), W)
    for sx in (-1, 1):
        for sy in (yf + .018, yb - .020): b.add(lathe([(0, 0), (.012, 0), (.021, .005), (.023, .011), (.020, .018), (.010, .021), (0, .021)], 24).at(sx * .155, sy, 0), W)
    def panel(x0, x1, z0_, z1_, y): b.add(rbox(x0 + .012, x1 - .012, y - .006, y + .002, z0_ + .012, z1_ - .012, .004, 'z', seg=3), W); frame2d(b, x0, x1, z0_, z1_, y, [(-.007, 0), (-.0065, .003), (-.003, .0062), (0, .0070), (.002, .0055), (.003, .003), (.006, .0025), (.007, 0)], W)
    panel(-.128, .128, .125, .365, yf); b.add(mould(sides3(.250, yT, yb), chain(('z', .005), ('o', -.003), CI(.034, .032), ('o', -.002), bead(.006), ('o', -.003), o0=.047, z0=.396)), W)
    for s in (-1, 1): b.add(rbox(min(s * .125, s * .113), max(s * .125, s * .113), yT, yb, .395, z0 - .015, .002, 'z'), W); b.add(rbox(min(s * .114, s * .095), max(s * .114, s * .095), yT, yT + .014, .395, z0 - .015, .0008, 'z'), W)
    b.add(rbox(-.113, .113, yb - .010, yb, .395, 1.70, .001, 'z'), M['inside']); b.add(rbox(-.097, .097, yT, yT + .014, .395, .478, .0008, 'x'), W); b.add(rbox(-.097, .097, yT, yT + .014, 1.345, z0 - .01, .0008, 'x'), W); b.add(rbox(-.113, .113, yT, yb, .395, .405, .001), M['inside'])
    zL = .640; yD = yT - .003; b.add(plate([rect(-.0935, .0935, .480, 1.343), circle(.046, 48, (0, zL))], .016, .0008, 'z').at(0, yD + .008, 0), W); panel(-.078, .078, .735, 1.030, yD); panel(-.078, .078, 1.062, 1.325, yD)
    b.add(yax(lathe([(.0455, -.004), (.0455, .002), (.0465, .0048), (.0500, .0062), (.0535, .0050), (.0560, .0020), (.0580, .0014), (.0585, 0)], 64)).at(0, yD, zL), M['brass']); escutcheon(b, -.0825, 1.045, yD - .0005, .62); [b.add(tube([(.0975, yT - .004, z - .016), (.0975, yT - .004, z + .016)], .0026, 10), M['brass']) for z in (.58, 1.24)]
    b.add(mould(sides3(.250, yT, yb), chain(bead(.006), ('o', .002), cavetto(.030, .030), ('o', .003), ('z', .004), o0=.001, z0=z0 - .044)), W)
    g, yh = hood(b, w, -.112, yb, z0, cz, half, W, M_DIAL('ebony'), 'bracket', .66, .90)
    body = b.make(A, C); g.add(yax(lathe([(.047, 0), (.034, .003), (.018, .0055), (0, .0065)], 36, 80)).at(0, yD - .001, zL).boxuv('x'), M['glass']); g.make(A + '__glass', C, body, ao=0); t = ang(2, 28); hands(A, body, C, cz, yh + .0188, half, t)
    p = Builder(); py = -.030; p.add(tube([(0, py, 1.560), (0, py, zL + .03)], .0020, 8), M['steel']); p.add(bob(.0400, .024).at(0, py, zL), M['bob']); p.add(lathe([(0, 0), (.006, 0), (.0065, .005), (0, .007)], 18).at(0, py, zL - .056), M['brass'])
    add_pend(A, body, C, p, (0, py, 1.560), 'one second pendulum behind the round trunk glass (centre z 0.640), period 2 s, swing up to +-2.2 degrees', -1.2); return A


def M_DIAL(n): return 'd_' + n


F = {'hooded_wall': hooded_wall, 'longcase_ebony': longcase_ebony}
