import math
import numpy as np
from mathutils import Vector, Matrix
import jlib as J
from jlib import Asset, board, sweep, lathe, fret, fielded, bez, arc, ogee, carve
from parts import *

rot = lambda d, ax='Z': Matrix.Rotation(math.radians(d), 3, ax)
DEP = .006


def crail(p, H, x0, x1, z0, z1, y, mat, t=.024, budget=2500, dep=DEP):
    """rail with a carved front; the relief tops out near the face y"""
    board(p, x0, x1, y + dep + .0016, y + t, z0, z1, 'x', mat, .0008); carve(p, H, x0 + .0005, x1 - .0005, z0 + .0005, z1 - .0005, y + dep, mat, budget)


def cstile(p, H, x0, x1, z0, z1, y, mat, t=.024, budget=2500, dep=DEP):
    """upright with carving: H is drawn lying down (length, width)"""
    board(p, x0, x1, y + dep + .0016, y + t, z0, z1, 'z', mat, .0008); p.xf = VERT; carve(p, H, z0 + .0005, z1 - .0005, x0 + .0005, x1 - .0005, y + dep, mat, budget); p.xf = None


def cpanel(p, H, x0, x1, z0, z1, y, mat, budget=6000, st=('ogee', .012, .011), dep=.006):
    """sunk carved panel in a moulded opening"""
    sweep(p, loop(x0, x1, z0, z1, y), stick(*st), mat, FRONT, closed=True, caps=False); q = st[1] - .001
    carve(p, H, x0 + q, x1 - q, z0 + q, z1 - q, y + st[2] + .001, mat, budget, grain='z')


def panel_a():
    A = Asset('oak_panel_a'); p = A.body; w, h = 1.0, 1.2; y = -.045; m = 'oak'
    back(p, -w / 2 + .002, w / 2 - .002, 0, h - .01, -.012, .0115, 'oak2', 4)
    sw = .088; mw = .084; xs = [-w / 2 + sw, -mw / 2, mw / 2, w / 2 - sw]
    for a, b in ((-w / 2, -w / 2 + sw), (w / 2 - sw, w / 2)): cstile(p, scrollband(1.02, sw - .001, 7, .005), a, b, .10, 1.12, y, m, budget=2200); board(p, a, b, y, y + .024, 0, .0998, 'z', m, .0012)
    L = xs[2] - xs[1]
    crail(p, lunettes(w - 2 * sw - .001, .129, 5, .006), xs[0], xs[3], .985, 1.115, y, m, budget=4000)
    board(p, -w / 2, w / 2, y, y + .024, 1.1203, 1.16, 'x', m, .001); front(p, -w / 2, w / 2, y, 1.128, cornice_prof(.036, .072, 1), m); board(p, -w / 2, w / 2, y - .01, -.0005, 1.188, 1.1998, 'x', m, .0008); board(p, xs[0], xs[3], y, y + .024, .955, .9848, 'x', m, .001)
    board(p, xs[0], xs[3], y + .0002, y + .024, 0, .10, 'x', m, .001)
    crail(p, guilloche(w - 2 * sw - .001, .074, 11, .005), xs[0], xs[3], .325, .40, y, m, budget=3100)
    cstile(p, guilloche(.55, mw - .001, 7, .005), xs[1], xs[2], .4002, .9548, y, m, budget=2100); board(p, xs[1], xs[2], y, y + .024, .1002, .3248, 'z', m, .001)
    for k in (0, 2):
        x0, x1 = xs[k], xs[k + 1]; cpanel(p, arcade(x1 - x0 - .022, .5328, .0075), x0, x1, .4002, .9548, y, m, 5500)
        sweep(p, loop(x0, x1, .1002, .3248, y), stick('ogee', .012, .010), m, FRONT, closed=True, caps=False); fielded(p, x0 + .011, x1 - .011, .111, .314, y + .010, m, .03, .006, grain='x')
    for x in (-w / 2 + .044, w / 2 - .044): pegdot(p, x, y, .05, .0045, m); pegdot(p, x + .02, y, .075, .0045, m)
    A.note = 'wainscot with a carved arcade; ends flush so panels run on'; return A


def panel_b():
    A = Asset('oak_panel_b'); p = A.body; w, h = 1.0, 1.2; y = -.042; m = 'oak'
    back(p, -w / 2 + .002, w / 2 - .002, 0, h - .01, -.012, .0115, 'oak2', 4); sw = .075; mw = .062; n = 3; cw = (w - 2 * sw - 2 * mw) / 3
    X = [-w / 2 + sw + i * (cw + mw) for i in range(3)]
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - sw))); board(p, a, b, y, y + .024, 0, 1.13, 'z', m, .0014, wob=.0004); [pegdot(p, (a + b) / 2 + .015 * q, y, z + .02 * q, .0045, m) for z in (.05, .55, 1.09) for q in (-1, 1)]
    crail(p, scrollband(w - 2 * sw - .001, .099, 8, .0055), -w / 2 + sw, w / 2 - sw, 1.03, 1.13, y, m, budget=3700)
    board(p, -w / 2 + sw, w / 2 - sw, y + .0003, y + .024, .52, .60, 'x', m, .001); board(p, -w / 2 + sw, w / 2 - sw, y + .0003, y + .024, 0, .09, 'x', m, .001)
    for x in (-.30, 0, .30):  # turned bosses on the middle rail
        lathe(p, [(0, 0), (.026, 0), (.026, .003), (.022, .006), (.020, .006), (.018, .010), (.011, .016), (0, .018)], 'ebony', (x, y, .56), FRONT, 20)
    for i in range(2):
        a = X[i] + cw; board(p, a, a + mw, y + .0004, y + .024, .0902, .5198, 'z', m, .001); board(p, a, a + mw, y + .0004, y + .024, .6002, 1.0298, 'z', m, .001)
        c = a + mw / 2; lathe(p, [(0, 0), (.011, 0), (.014, .008), (.010, .018), (.010, .024), (.016, .032), (.018, .10), (.013, .18), (.011, .235), (.015, .243), (.015, .252), (.010, .26), (.017, .275), (.017, .285), (.007, .30), (0, .302)], 'ebony', (c, y + .002, .665), (0, 0, 1), 16)  # split turnings, half sunk
    for i in range(3):
        cpanel(p, lozenge(cw - .022, .4076, .0065), X[i], X[i] + cw, .6002, 1.0298, y, m, 3600); cpanel(p, linenfold(cw - .022, .4076, .010, 3), X[i], X[i] + cw, .0902, .5198, y - .0, m, 2400, ('ogee', .012, .013))
    board(p, -w / 2, w / 2, y, y + .024, 1.1303, 1.17, 'x', m, .001); front(p, -w / 2, w / 2, y, 1.138, cornice_prof(.034, .062, 0), m); board(p, -w / 2, w / 2, y - .008, -.0005, 1.188, 1.1998, 'x', m, .0008)
    A.note = 'wainscot, three lozenge panels over linenfold, ebonised split turnings'; return A


def niche():
    A = Asset('oak_niche'); p = A.body; w, d, h = .75, .315, 2.4; m = 'oak'; y = -d; sw = .063; xi = w / 2 - sw
    zt = .055 + 2.255
    for s in (-1, 1):
        a, b = sorted((s * w / 2, s * (w / 2 - .022))); board(p, a, b, y + .025, -.0005, 0, h - .012, 'z', 'oak2', .0012, step=.14); a, b = sorted((s * (w / 2 - .0225), s * xi)); board(p, a, b, y + .0245, -.0135, .055, zt, 'z', 'oak2', .001, step=.14)
        a, b = sorted((s * w / 2, s * xi)); L = 1.40
        cstile(p, guilloche(L - .001, sw - .001, 22, .0045), a, b, .62, .62 + L, y, m, budget=6800); board(p, a, b, y, y + .024, 0, .6198, 'z', m, .0014); board(p, a, b, y, y + .024, .6202 + L, zt + .0, 'z', m, .0014)
        capbase(p, a, b, y, .588, m, True, .034, .010, flush=s); capbase(p, a, b, y, .6202 + L, m, False, .034, .010, flush=s)
        c = (a + b) / 2; sweep(p, loop(a + .012, b - .012, .12, .565, y), stick('ovolo', .006, .005), m, FRONT, closed=True, caps=False); sweep(p, loop(a + .012, b - .012, .66 + L, zt - .012, y), stick('ovolo', .006, .005), m, FRONT, closed=True, caps=False)
        board(p, a, b, y - .006, y + .001, 0, .10, 'z', m, .002); front(p, a, b, y - .006, .092, cornice_prof(.006, .02, 2)[::1], m)
    # panelled back
    fr = [(.0555, .13), (.78, .86), (1.50, 1.58), (zt - .07, zt)]
    frame(p, -xi, xi, .0555, zt, -.036, .02, .07, fr, 'oak2', 'oak2', ('ogee', .012, .009), .04, .006, muntins=[(i, -.03, .03) for i in range(3)], peg=False)
    board(p, -w / 2 + .022, w / 2 - .022, -.0155, -.0005, 0, h - .02, 'z', 'oak2', .001)
    board(p, -xi - .02, xi + .02, y + .012, -.014, .03, .055, 'x', 'oak2', .0014, step=.09); board(p, -xi, xi, y + .002, y + .024, 0, .0548, 'x', m, .001); front(p, -xi, xi, y + .002, .036, [(0, 0), (.003, 0)] + arc(.003, .008, .008, -90, 90, 7) + [(0, .0185)], m)
    board(p, -w / 2 + .022, w / 2 - .022, y + .025, -.014, zt, zt + .018, 'x', 'oak2', .001)
    crail(p, lunettes(w - .001, .0535, 13, .005), -w / 2, w / 2, zt + .0002, zt + .054, y, m, budget=5500); front(p, -w / 2, w / 2, y, h - .037, cornice_prof(.034, .037, 1), m); board(p, -w / 2, w / 2, y, y + .024, h - .037, h - .012, 'x', m, .0008); board(p, -w / 2, w / 2, y - .01, -.0005, h - .012, h - .0002, 'x', m, .0008)
    A.shelf(.055, -xi + .003, xi - .003, y + .02, -.045, zt - .055 - .001); A.note = 'clear opening %.3f wide, %.3f tall, back panels at y=-0.045: a standing clock goes at y=-0.045 minus its depth' % (2 * xi, zt - .055); return A


def aumbry():
    A = Asset('oak_aumbry'); p = A.body; w, d, h = .87, .325, .95; m = 'oak'; y = -d; t = .026; fo = .085
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - t))); board(p, a, b, y + .0265, -.0005, 0, h - .034, 'z', m, .002, wob=.0008)
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - fo))); board(p, a, b, y, y + .026, 0, h - .034, 'z', m, .002, wob=.0007)
    back(p, -w / 2 + t, w / 2 - t, .08, h - .03, -.018, .016, 'oak2', 4); board(p, -w / 2 + t, w / 2 - t, y + .027, -.019, .115, .137, 'x', 'oak2', .0015); board(p, -w / 2 + t, w / 2 - t, y + .05, -.019, .50, .522, 'x', 'oak2', .0015)
    x0, x1 = -w / 2 + fo, w / 2 - fo; cm = .07; z0, z1 = .145, h - .13
    crail(p, scrollband(x1 - x0 - .001, .0945, 9, .0055), x0, x1, z1 + .0005, h - .035, y, m, budget=5000)
    o = [(x0, .1445), (x0, .05)] + bez((x0, .05), (x0 + .10, .055), (-.10, .07), (0, .115), 10)[1:] + bez((0, .115), (.10, .07), (x1 - .10, .055), (x1, .05), 10)[1:] + [(x1, .1445)]; fret(p, o[::-1], .025, m, [], (0, y + .0006, 0), bv=.002, grid=.05)
    board(p, -cm / 2, cm / 2, y + .0004, y + .026, z0, z1, 'z', m, .0016)
    for k, z in enumerate((.36, .60)): rs = .058; carve(p, rosette(rs, .006, 8 if k else 6), -rs / 2, rs / 2, z - rs / 2, z + rs / 2, y + .0006, m, 1500)
    for s in (-1, 1):
        for z in (.10, h - .08, h - .055): pegdot(p, s * (w / 2 - .04) + J.R.uniform(-.01, .01), y, z, .0055, m)
    board(p, -w / 2 - .014, w / 2 + .014, y - .020, -.0005, h - .034, h, 'x', m, .003, wob=.0008, step=.10); three(p, w, d, h - .058, cornice_prof(.012, .0238, 2), m)
    H = z1 - z0; W = x1 - cm / 2 - .0015
    for suf, hx, sg in (('door_l', x0, 1), ('door_r', x1, -1)):
        q = A.part(suf, (hx, y - .001, z0), rot(-.6 if sg > 0 else .3), 'z', 'pierced tracery; hinge ' + ('left, opens with negative z rotation' if sg > 0 else 'right, opens with positive z rotation')); W = (x1 - x0 - cm) / 2
        c = sg * W / 2; holes = []; wide = []
        def two(f): holes.append(f(0.)); wide.append(f(.0042))
        if sg > 0:   # two lights under a circle of four lobes
            for u in (-1, 1): two(lambda e, u=u: lancet(c + u * .054, .085 - e, .080 + 2 * e, .30 + 2.4 * e))
            two(lambda e: quatre(c, .465, .062 + e, 4, math.pi / 4)); two(lambda e: quatre(c - .104, .420, .018 + e, 3, math.pi / 2, .5, 30)); two(lambda e: quatre(c + .104, .420, .018 + e, 3, math.pi / 2, .5, 30))
            for u in (-1, 1): two(lambda e, u=u: quatre(c + u * .098, .565, .021 + e, 3, math.pi / 2 - u * .6, .5, 30))
        else:        # wheel window above three small lights
            for u in (-1, 0, 1): two(lambda e, u=u: lancet(c + u * .080, .080 - e, .056 + 2 * e, .20 + 2.4 * e))
            for k in range(6): a = k * 1.0472 + .5236; two(lambda e, a=a: quatre(c + .078 * math.cos(a), .435 + .078 * math.sin(a), .031 + e, 3, a, .5, 30))
            two(lambda e: quatre(c, .435, .030 + e, 6, 0, .6, 36))
            for u in (-1, 1): two(lambda e, u=u: quatre(c + u * .112, .572, .017 + e, 4, 0, .5, 28)); two(lambda e, u=u: quatre(c + u * .112, .305, .015 + e, 4, 0, .5, 28))
        a, b = sorted((sg * .0015, sg * (W - .0015))); o = [(a, .0015), (b, .0015), (b, H - .0015), (a, H - .0015)]; bd = J.newbid()
        fret(q, o, .0075, m, wide, (0, 0, 0), grain='w', bv=.0022, grid=.035, bid=bd, back=False); fret(q, o, .0155, m, holes, (0, .0078, 0), grain='w', bv=.0022, grid=.035, bid=bd)
        for z in (.045, H - .042): straphinge(q, 0, 0, z, W * .62, 'iron', sg, .034)
        if sg > 0: lk = W - .036; fret(q, [(lk - .026, .285), (lk - .02, .28), (lk + .02, .28), (lk + .026, .285), (lk + .024, .345), (lk + .03, .355), (lk, .372), (lk - .03, .355), (lk - .024, .345)], .0022, 'iron', [[(lk + a, .318 + b) for a, b in keyhole(.0042, .013)]], (0, -.0022, 0), grid=0, bv=.0006, back=False); fret(q, [(lk + a * 1.3, .318 + b * 1.2) for a, b in keyhole(.0042, .013)], .0003, 'black', [], (0, -.0003, 0), grid=0, bv=.0001, back=False)
        rx = sg * (W - .036); rz = .40 if sg > 0 else .325; lathe(q, [(0, 0), (.012, 0), (.011, .002), (.004, .004), (.004, .008), (0, .010)], 'iron', (rx, 0, rz), FRONT, 12, e=.0003); tube(q, [(rx + .017 * math.sin(a), -.007 - .004 * (1 - math.cos(a)) / 2, rz - .017 + .017 * math.cos(a)) for a in np.linspace(0, 6.2832, 19)], .0026, 'iron', 7, caps=False)
    A.shelf(h, -.43, .43, -d, -.012, .3); A.note = 'pierced tracery doors, the inside is dark and shows a shelf at 0.522'; return A


def corbel(p, x, z, w, D, Hh, m, dep=.012):
    """scroll corbel hanging from height z, out D at the top, Hh tall, w wide, leaf-carved face"""
    path = bez((D, z - .012), (D * 1.02, z - Hh * .30), (D * .62, z - Hh * .34), (D * .46, z - Hh * .52), 14) + bez((D * .46, z - Hh * .52), (D * .32, z - Hh * .70), (D * .42, z - Hh * .90), (D * .16, z - Hh), 14)[1:]
    path = path[::-1]; side = [(0, z - Hh * .98)] + path + [(D, z), (0, z)]
    fret(p, side, w, m, [], (x - w / 2, 0, 0), U=(0, -1, 0), W=(0, 0, 1), grain='w', bv=.003, grid=.035)
    f, L = oncurve([(a - .001, b) for a, b in path]); H = acanthus(w - .012, L * .98, dep); carve(p, H, x - w / 2 + .006, x + w / 2 - .006, 0.001, L * .985, 0, m, 4200, grain='z', map3=f, punch=False)
    for s in (-1, 1):  # scroll eyes on the cheeks
        for (a, b, r) in ((D * .72, z - .010 - Hh * .15, Hh * .125), (D * .20, z - Hh * .83, Hh * .085)):
            tube(p, [(x + s * (w / 2 + .0005), -(a + r * (1 - .75 * i / 30) * math.cos(i * .42)), b + r * (1 - .75 * i / 30) * math.sin(i * .42)) for i in range(31)], .0032, m, 6, [1 - .5 * i / 30 for i in range(31)]); None


def shelf():
    A = Asset('oak_shelf'); p = A.body; m = 'oak'; h = .38; w = 1.076; d = .30
    for a, b in ((-d - .0, -.146), (-.1455, -.0005)): board(p, -w / 2, w / 2, a, b, h - .034, h, 'x', m, .0012, sag=.002, wob=.0004, step=.07)
    three(p, w - .002, d - .001, h - .0335, [(0, 0), (.002, 0)] + ogee((.002, .001), (.009, .013), 7, True) + arc(.004, .0235, .0085, -50, 90, 8) + [(0, .032)], m)
    crail(p, gadroon(w - .06, .050, 34, .011), -w / 2 + .03, w / 2 - .03, h - .086, h - .0342, -d + .03, m, t=.03, budget=5200, dep=.012)
    for s in (-1, 1): a, b = sorted((s * (w / 2 - .0305), s * (w / 2 - .052))); board(p, a, b, -d + .061, -.0005, h - .085, h - .0342, 'y', m, .0015)
    board(p, -w / 2 + .03, w / 2 - .03, -.024, -.0005, h - .14, h - .0342, 'x', m, .0015)
    for x in (-.36, .36): corbel(p, x, h - .0865, .092, .235, .285, m)
    A.shelf(h - .0015, -w / 2 + .01, w / 2 - .01, -d - .004, -.012, .5); A.note = 'gadrooned oak shelf on two leaf-carved corbels'; return A


def wbracket():
    A = Asset('oak_bracket'); p = A.body; m = 'ebony'; h = .36
    board(p, -.163, .163, -.226, -.0005, h - .018, h, 'x', m, .0012, step=.06); three(p, .325, .2255, h - .0178, [(0, 0), (.001, 0)] + ogee((.001, .001), (.007, .009), 6, True) + arc(.006, .0135, .004, -80, 90, 6) + [(0, .0175)], m)
    three(p, .30, .213, h - .052, cornice_prof(.012, .034, 0), m); board(p, -.15, .15, -.213, -.0005, h - .052, h - .0182, 'x', m, .0008)
    crail(p, gadroon(.284, .030, 14, .008), -.142, .142, h - .084, h - .0522, -.205, m, t=.03, budget=2600, dep=.009); board(p, -.1418, .1418, -.176, -.0005, h - .084, h - .0522, 'x', m, .0008)
    o = [(0, .012)] + bez((0, .012), (.03, .03), (.03, .06), (.055, .075), 7)[1:] + bez((.055, .075), (.10, .085), (.075, .14), (.105, .165), 8)[1:] + bez((.105, .165), (.15, .185), (.12, .23), (.142, h - .084), 8)[1:]; o = [(-a, b) for a, b in o[::-1]] + o[1:]; fret(p, o, .02, m, [], (0, -.0205, 0), bv=.002, grid=.04, grain='w')
    corbel(p, 0, h - .0845, .10, .175, .235, m, .012)
    lathe(p, [(0, -.03), (.006, -.028), (.011, -.018), (.010, -.008), (.005, -.002), (.014, .004), (.016, .010), (.010, .016), (0, .018)], m, (0, -.022, .030), (0, 0, 1), 16)
    A.shelf(h, -.155, .155, -.225, -.008, .6); A.note = 'ebonised bracket for a bracket clock'; return A


ALL = dict(oak_panel_a=panel_a, oak_panel_b=panel_b, oak_niche=niche, oak_aumbry=aumbry, oak_shelf=shelf, oak_bracket=wbracket)
