"""Things in the village: the old woman's house with its balcony, the broken tower, the tree, tools, plants."""
import math

import numpy as np

import village_house as H
from village_geo import (Geo, backing, blobs, box, cells, clip, fbm, frame, frames_along, lash, leaves, noise, plank, pole, rects, rock, rope,
                         rotx, roty, rotz, seeds_blue, seeds_rubble, slates, smooth, spline, stones, tube, unit)

X, Y, Z = np.eye(3)
UPR = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])                # local x, up, towards -y


def lathe(g, prof, mat, seg=24, at=(0, 0, 0), sm=True, wob=0.):
    """prof = [(z, r), ...] turned about z."""
    a = np.arange(seg) * 2 * math.pi / seg
    pr = np.array(prof, float)
    n = len(pr)
    r = pr[:, 1][:, None] * (1 + wob * noise(np.column_stack([np.tile(np.cos(a), n), np.tile(np.sin(a), n), np.repeat(pr[:, 0], seg)]) + g.rng.uniform(0, 50), 1.5).reshape(n, seg) if wob else np.ones((n, seg)))
    P = np.stack([r * np.cos(a), r * np.sin(a), np.repeat(pr[:, :1], seg, 1)], -1) + np.array(at, float)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(seg), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
    rm = pr[:, 1].max()
    o = g.rng.uniform(0, 9)
    U = np.stack([np.stack([(j + q) * 2 * math.pi / seg * rm + o, s[i + p] + o], 1) for p, q in ((0, 0), (0, 1), (1, 1), (1, 0))], 1)
    g.add(P.reshape(-1, 3), [F], mat, uv=[U], smooth=sm)


# ================================================================================================
# the old woman's house and the balcony beside the gun (world coordinates)
# ================================================================================================
OW = dict(x=17.5, y=-7.3, w=7.4, d=7.0, h=7.85, pitch=47, floor=7.7, door=(15.93, 16.87), dh=1.86)


def old_house():
    """World coordinates. Returns packed mesh, shutters."""
    g, S = Geo(77), []
    W = H.W
    c = H.block(g, S, x=OW['x'], y=OW['y'], rot=90, clump=14, w=OW['w'], d=OW['d'], h=OW['h'], pitch=OW['pitch'], ov=.22, og=.20, sag=.09, size=.25, plaster=.0, wall='stone', slate='slate_old', moss=1.1, lod=1, rise=(.008, .042),
                # B looks at the square (-X): u runs from the gun corner southwards. R looks at the gun (+Y): u runs from x = 21 to 14
                open={'B': [('door', 1.55, 1.0, 2.0, dict(lintel='stone')), W(3.55, .95, .8, 1.05), W(1.65, 3.45, .8, 1.05), W(5.1, 3.75, .8, 1.05), W(4.3, 6.05, .72, .92), W(6.35, 6.05, .72, .92)],
                      'R': [('gap', 4.6, OW['dh'], OW['door'][1] - OW['door'][0], OW['floor'], [(.42, 7.67), (6.58, 7.67), (6.58, 8.05), (3.5, 11.30), (.42, 8.05)]), W(4.9, 1.0, .8, 1.05), W(2.0, 3.55, .8, 1.05), W(5.3, 3.55, .7, .95), W(2.2, 6.0, .6, .8)],
                      'L': [W(2.0, 1.0), W(5.0, 1.0), W(2.0, 3.55), W(5.0, 3.55), W(3.5, 6.05), W(3.5, 8.75, .6, .75, bars=(1, 2))],
                      'F': [W(2.0, 1.0), W(5.4, 1.0), W(2.0, 3.55), W(5.4, 3.55), W(3.7, 6.05)]},
                chim=(), ivy={'B': (5.0, 2.3, 6.6, 15), 'L': (.2, 5.0, 8.6, 22), 'R': (5.7, 1.2, 6.6, 9)})
    H.chimney(g, 17.5, -10.42, 10.6, 12.75, .92, .92, 'pots')
    H.warp(g, .022, 5, (.0, .0))
    for s in S:
        s['at'] = H.warp_pts(s['at'], .022, 5, (0, 0))[0]
    return g.pack(), S


def attic_door():
    """Leaf of the attic door: hinge at the origin, closed along +x, z up, outside towards +y. World hinge: (OW door x0, -3.6-.24, 7.7)."""
    g = Geo(91)
    rng = g.rng
    w, h = OW['door'][1] - OW['door'][0] - .05, OW['dh'] - .06
    x = 0
    for q in (.17, .20, .15, .19, w - .71):
        plank(g, (x + q / 2, 0, .012 + rng.uniform(0, .012)), (x + q / 2, 0, h - rng.uniform(0, .01)), q - .006, .034, Y, 'door', .002, .5, .005)
        x += q
    for z in (.26, h - .3):
        plank(g, (.03, -.03, z), (w - .03, -.03, z), .11, .026, Y, 'door', .002, .5, .005)
        box(g, (w * .38, .022, z), (w * .78, .007, .045), 'iron', chamfer=.002)
        tube(g, [(0, .02, z - .05), (0, .02, z + .05)], .012, 9, 'iron')
        for t in np.linspace(.06, .72, 6):
            box(g, (w * t, .029, z), (.02, .008, .02), 'nail', chamfer=.004)
    plank(g, (.06, -.03, .36), (w - .08, -.03, h - .4), .10, .024, Y, 'door', .002, .5, .005)
    box(g, (w - .08, .022, .98), (.05, .008, .17), 'iron', chamfer=.003)
    tube(g, [(w - .08, .02, 1.02), (w - .08, .07, 1.02), (w - .17, .078, 1.02)], .008, 8, 'iron')
    return g.pack()


def balcony():
    """The laundry balcony: x 12.6..17, y -3.6..-1.4, deck 7.7. World coordinates.
    Beams come out of the house wall, two long ones carry the end that hangs over the square."""
    g = Geo(303)
    rng = g.rng
    D = OW['floor']
    top = D - .038                                                 # top of the joists
    yo, yi = -1.60, -3.46                                          # the two long carriers
    zb = top - .15 - .085                                          # their middle
    kw = dict(wob=.006, step=.18, bev=.012, split=.012)
    # carriers along x: the inner one lies on the house corner, the outer one on the wall beams and in the ropes
    plank(g, (12.46, yo, zb), (17.12, yo, zb), .15, .17, Z, 'silver', **kw)
    plank(g, (12.52, yi, zb), (14.9, yi, zb), .15, .17, Z, 'silver', **kw)
    # wall beams under the outer carrier, braced down to the wall
    for x in (14.32, 15.55, 16.95):
        z = zb - .085 - .075
        plank(g, (x, -3.95, z), (x, -1.36, z), .14, .15, Z, 'silver', **kw)
        plank(g, (x, -3.56, z - 1.05), (x, -2.05, z - .05), .10, .11, Z, 'silver', **kw)
        rock(g, (x, -3.60, z - 1.13), (.22, .24, .13), 'quoin', r=.2, amp=.1)
        for s in (-1, 1):
            box(g, (x + s * .075, -1.6, z + .01), (.012, .05, .24), 'iron', chamfer=.003)
    # brace from the house corner out to the free end
    plank(g, (13.98, yi, zb - 1.12), (12.86, yi, zb - .10), .10, .11, Z, 'silver', **kw)
    plank(g, (13.95, yi + .06, zb - 1.0), (12.95, yo - .02, zb - .13), .09, .10, Z, 'silver', **kw)
    # joists along y
    jx = [12.66, 13.30, 13.92, 14.55, 15.15, 15.78, 16.38, 16.96]
    for x in jx:
        plank(g, (x, -3.60 + (.02 if x < 14 else .06), top - .075), (x, -1.42 + rng.uniform(-.02, .02), top - .075), .10, .15, Z, 'silver', **kw)
    # deck boards along x, two lengths, joints on a joist, gaps, worn hollow in the middle
    y = -3.585
    row = 0
    while y < -1.74:
        w = min(rng.uniform(.150, .225), -1.72 - y)
        if -1.72 - y - w < .08:
            w = -1.72 - y
        j = jx[3] if row % 2 else jx[4]
        for a, b in ((12.60 + rng.uniform(-.045, .03), j - .003), (j + .003, 17.02 + rng.uniform(-.03, .04))):
            m = y + w / 2
            dz = rng.uniform(-.004, .004)
            plank(g, (a, m, D - .019 + dz), (b, m, D - .019 + dz + rng.uniform(-.003, .003)), w - rng.uniform(.006, .014), .036, Z, 'deck', .0035, .16, .006, split=.008)
            for x in jx:
                if a < x < b + .02:
                    for e in (-.32, .32):
                        nail(g, (x + rng.normal(0, .008) + (-.02 if abs(x - j) < .01 and b < j + .1 else .02 if abs(x - j) < .01 else 0), m + e * w, D + dz + .0005), Z)
        y += w
        row += 1
    # rail: posts run down past the deck and are pegged and lashed to the carriers
    P = {'a': (12.70, yi - .02), 'b': (12.70, -2.52), 'c': (12.70, yo + .02), 'd': (14.62, yo + .035), 'e': (16.98, yo + .035), 'f': (13.60, yi - .02)}
    ht = {'a': 1.06, 'b': 1.02, 'c': 1.10, 'd': 1.04, 'e': 1.08, 'f': 1.04}
    for k, (x, y) in P.items():
        lo = zb - .20 if k != 'b' else top - .16
        plank(g, (x, y, lo - rng.uniform(0, .05)), (x + rng.normal(0, .008), y + rng.normal(0, .008), D + ht[k] + .04), .085, .085, X, 'silver', .006, .16, .012, split=.012)
    H1, H2 = D + .985, D + .50
    r = .031
    rail = lambda a, b, z, rr=r: pole(g, (a[0], a[1], z + rng.normal(0, .008)), (b[0], b[1], z + rng.normal(0, .008)), rr, rr * .9, 14, .010, 'pole', .10)
    q = .073
    # west end, looks at the square
    for z in (H1, H2):
        rail((P['a'][0] - q, P['a'][1] - .22), (P['c'][0] - q, P['c'][1] + .20), z)
    # north, along the gun: one rail and a rope
    rail((P['c'][0] - .22, P['c'][1] + q), (P['e'][0] + .16, P['e'][1] + q), H1 - .062)
    rail((P['c'][0] - .20, P['c'][1] + q), (P['e'][0] + .12, P['e'][1] + q), H2 - .062, .027)
    # uprights in the west end and the south side: split sticks, no two alike
    for k in range(9):
        y = P['a'][1] + .17 + k * .195 + rng.normal(0, .012)
        if abs(y - P['b'][1]) < .07:
            continue
        a = rng.normal(0, .012)
        plank(g, (12.70 - .035, y, D - .12), (12.70 - .035, y + a, H1 + rng.uniform(.0, .07)), rng.uniform(.028, .042), .02, X, 'silver', .004, .14, .005, split=.008)
    # lashings
    L = lambda c, a, b, ra, rb, r=.0075, t=5, m='rope', both=True: lash(g, c, a, b, ra, rb, r, t, m, both=both)
    pr = .046
    for k in 'abc':
        for z in (H1, H2):
            L((P[k][0] - .0425, P[k][1], z), Z, Y, pr, r, m='rope' if rng.random() < .6 else 'ropeold')
    for k in 'cde':
        L((P[k][0], P[k][1] + .0425, H1 - .062), Z, X, pr, r)
        L((P[k][0], P[k][1] + .0425, H2 - .062), Z, X, pr, .027, m='ropeold')
    for x in (12.66, 13.30, 13.92):                                # joists held on the carriers by iron dogs
        for y in (yo, yi):
            for e in (-1, 1):
                box(g, (x + e * .058, y - .082, zb + .085), (.014, .012, .17), 'iron', chamfer=.003)
    for x in (14.32, 15.55, 16.95):
        L((x, yo, zb - .085), Y, X, .075, .085, .010, 5)
    L((12.90, yi + .0, zb - .085), unit((1.12, 0, -1.02)), X, .055, .085, .009, 5, both=False)
    stair(g, rng)
    # iron arm for the pin basket: swings on the post c2, hook at (13.2, -2.3)
    px, py = 13.20, yo + .035
    plank(g, (px, py, zb - .1), (px, py, D + 1.36), .075, .075, X, 'silver', .005, .16, .010, split=.012)
    L((px, py + .0425, H1 - .062), Z, X, .042, r)
    za = D + 1.20
    for z in (za, za - .30):
        tube(g, [(px, py - .038, z - .03), (px, py - .055, z - .03), (px, py - .055, z + .03), (px, py - .038, z + .03)], .008, 8, 'iron')
    tube(g, spline([(px, py - .055, za - .36), (px, py - .055, za + .02), (px, py - .075, za + .05), (px, py - .12, za + .055), (px, -2.27, za + .015), (px, -2.31, za - .01), (px, -2.305, za - .045), (px, -2.27, za - .04)], 6), .009, 9, 'iron')
    tube(g, spline([(px, py - .055, za - .30), (px, py - .20, za - .12), (px, py - .42, za + .035)], 5), .0065, 8, 'iron')
    # what stands here every day
    lathe(g, [(0, 0), (0, .235), (.012, .243), (.20, .275), (.235, .282), (.245, .292), (.255, .284), (.245, .272), (.03, .232), (.028, 0)], 'zinc', 36, (14.42, -3.20, D + .002))
    for s in (-1, 1):
        tube(g, spline([(14.42 + s * .283, -3.26, D + .20), (14.42 + s * .33, -3.24, D + .215), (14.42 + s * .33, -3.16, D + .215), (14.42 + s * .283, -3.14, D + .20)], 5), .007, 7, 'iron')
    stool(g, (15.18, -3.28, D), .32, 12)
    pot(g, (15.10, -3.30, D + .30), .085, 'clay', 'herb')
    pot(g, (16.72, -1.90, D), .12, 'clay', 'herb')
    pot(g, (16.42, -1.88, D), .09, 'clay', 'grass')
    broom(g, (15.60, -3.40, D), (15.46, -3.555, D + 1.42))
    # cleat with the spare line, coil on the wall
    for k, rr in enumerate((.115, .125, .135, .12)):
        a = np.linspace(0, 2 * math.pi, 40)
        rope(g, np.column_stack([15.16 + rr * np.cos(a) * .8, np.full(40, -3.60 + .035 + k * .016), D + 1.28 - .06 + rr * 1.35 * np.sin(a)]), .0075, 'rope', smooth_=False)
    box(g, (15.16, -3.60, D + 1.395), (.02, .16, .02), 'iron', R=rotx(8), chamfer=.004)
    # moss and dirt in the corners, grass on the beam ends
    n = 90
    P_ = np.column_stack([rng.uniform(12.6, 17.0, n), np.where(rng.random(n) < .7, rng.normal(-3.55, .03, n), rng.normal(-1.76, .02, n)), np.full(n, D + .001)])
    blobs(g, P_, np.tile(Z, (n, 1)), rng.gamma(2., .009, n).clip(.006, .045), 'moss')
    return g.pack()


def stair(g, rng, foot=-10.35, x0=12.68, x1=13.46):
    """Steep stair from the square up the west wall to the open end of the balcony: two long stringers, plank treads,
    a trestle under the middle, a rail on the outside and a rope on the wall side."""
    D = OW['floor']
    a, b = np.array([0, foot, .02]), np.array([0, -3.62, D - .03])
    d = b - a
    L = np.linalg.norm(d)
    u = d / L
    up = np.cross(X, u)                                             # square to the slope
    kw = dict(wob=.010, step=.25, bev=.010, split=.012)
    for x in (x0, x1):                                               # stringers, spliced once
        m = .56
        plank(g, a + X * x - u * .10, a + X * x + d * m, .055, .25, up, 'silver', **kw)
        plank(g, a + X * x + d * (m + .002), a + X * x + d * .995, .055, .25, up, 'silver', **kw)
        s = 1 if x == x1 else -1
        plank(g, a + X * (x + s * .048) + d * (m - .075), a + X * (x + s * .048) + d * (m + .075), .04, .20, up, 'silver', **kw)
        for t in (-.055, -.02, .02, .055):
            box(g, a + X * (x + s * .072) + d * (m + t) + up * rng.uniform(-.05, .05), (.012, .03, .03), 'nail', chamfer=.004)
    n = 33
    for i in range(n):                                               # treads, hollowed by forty years of feet
        p = a + d * ((i + .75) / n)
        w = rng.uniform(.17, .20)
        ov = rng.uniform(.03, .075, 2)
        R = rotx(rng.normal(0, 1.0)) @ roty(rng.normal(0, .7))
        e0, e1 = np.array([x0 - ov[0], p[1], p[2] + .02]), np.array([x1 + ov[1], p[1], p[2] + .02])
        plank(g, e0 + Z * rng.normal(0, .004), e1 + Z * rng.normal(0, .004), w, .038, R @ Z, 'deck', .004, .14, .008, split=.008)
        for x in (x0, x1):
            for e in (-.05, .05):
                nail(g, (x, p[1] + e, p[2] + .0395), Z)
        if i % 8 == 3:                                               # some are propped with a cleat, some are tied
            for x in (x0 - .045, x1 + .045):
                plank(g, (x, p[1] - .09, p[2] - .02), (x, p[1] + .09, p[2] - .02), .035, .05, Z, 'silver', **kw)
    # trestles with braces
    for t in (.36, .70):
        p = a + d * t
        zt = p[2] - .13 / abs(u[1])
        for x, s in ((x0, -1), (x1, 1)):
            pole(g, (x + s * .10, p[1] + .02, .05), (x + s * .015, p[1], zt + .20), .058, .050, 12, .010, 'pole', .25)
        pole(g, (x0 - .20, p[1] - .055, zt - .02), (x1 + .18, p[1] - .055, zt + .01), .045, .042, 11, .008, 'pole', .2)
        pole(g, (x0 - .14, p[1] + .075, .5), (x1 + .10, p[1] + .075, zt - .25), .034, .030, 10, .012, 'pole', .2)
        if t > .5:
            pole(g, (x1 + .13, p[1] - .075, .6), (x0 - .10, p[1] - .075, zt - .3), .034, .030, 10, .012, 'pole', .2)
        for x in (x0, x1):
            lash(g, (x, p[1] - .015, zt), Z, X, .05, .043, .0095, 5, 'ropeold' if x == x0 else 'rope')
        rock(g, (x0 - .10, p[1] + .02, .10), (.34, .30, .16), 'quoin')
        rock(g, (x1 + .08, p[1] + .02, .10), (.24, .30, .16), 'quoin')
    # rail outside
    ps = np.linspace(.035, .955, 6)
    tops = []
    for t in ps:
        p = a + d * t
        q0, q1 = p + X * (x0 - .055) - up * .10, p + X * (x0 - .055) + Z * (.93 + rng.uniform(-.02, .05)) + Z * .05
        pole(g, q0, q1, .032, .027, 11, .010, 'pole', .15)
        tops.append(q1 - Z * .05)
    for f, r in ((0, .029), (.46, .022)):
        q = np.array(tops) - Z * f - X * .045
        pole(g, q[0] - u * .25, q[3] + u * .12, r, r * .9, 11, .010, 'pole', .2)
        pole(g, q[2] - u * .15 - X * .03, q[-1] + u * .30, r, r * .85, 11, .010, 'pole', .2)
    for q in tops:
        lash(g, q - X * .022, Z, u, .028, .028, .0075, 4, 'rope' if rng.random() < .5 else 'ropeold')
    # rope rail through rings in the wall
    pts = []
    for t in np.linspace(.08, .80, 5):
        p = a + d * t
        q = np.array([13.93, p[1], p[2] + .92])
        pts += [q, a + d * (t + .087) + np.array([13.90 - 0, 0, .92 - .09])]
        tube(g, [q + X * .10, q + X * .02, q + (.0, .0, -.03), q + (-.025, 0, .0), q + (.0, 0, .025)], .008, 7, 'iron')
    pts = np.array(pts[:-1])
    pts[:, 0] = 13.92
    rope(g, pts, .013, 'ropeold', per=10)
    rock(g, (13.07, foot - .18, .06), (1.6, .75, .20), 'quoin', r=.12, amp=.04)


def flower_box(g):
    """Wooden trough with white flowers, hangs on a rail."""
    rng = g.rng
    for y in (-.09, .09):
        plank(g, (-.36, y, .09), (.36, y, .09), .17, .018, Y, 'silver', .002, .2)
    for x in (-.35, .35):
        plank(g, (x, -.09, .09), (x, .09, .09), .17, .018, X, 'silver', .002, .2)
    box(g, (0, 0, .13), (.68, .16, .03), 'room')
    m = 420
    C = np.column_stack([rng.normal(0, .2, m), rng.normal(-.05, .10, m), .20 + rng.normal(0, .07, m) - .5 * np.maximum(0, rng.normal(0, .12, m))])
    leaves(g, C, np.column_stack([rng.normal(0, .5, m), rng.normal(-.5, .5, m), np.ones(m)]), rng.uniform(.03, .06, m), 'leaf', 'oval')
    m = 260
    C = np.column_stack([rng.normal(0, .2, m), rng.normal(-.09, .10, m), .24 + rng.normal(0, .07, m) - .5 * np.maximum(0, rng.normal(0, .12, m))])
    leaves(g, C, np.column_stack([rng.normal(0, .5, m), rng.normal(-.7, .5, m), np.ones(m)]), rng.uniform(.024, .042, m), 'blossom', 'bloom')


def yard_line(g, L=5.2):
    """Small laundry line between two crooked posts, white things hanging still. Along x."""
    rng = g.rng
    for s in (-1, 1):
        pole(g, (s * L / 2, 0, -.1), (s * (L / 2 + .12), rng.normal(0, .04), 1.95), .045, .035, 9, .015, 'pole', .25)
        pole(g, (s * (L / 2 + .75), 0, 0), (s * (L / 2 + .08), 0, 1.5), .03, .026, 8, .01, 'pole', .3)
    t = np.linspace(-1, 1, 25)
    f = lambda x: 1.86 - .16 * (1 - (x / (L / 2)) ** 2)
    rope(g, np.column_stack([t * L / 2, 0 * t, f(t * L / 2)]), .006, 'rope', smooth_=False, step=.02)
    x = -L / 2 + .35
    while x < L / 2 - .7:
        w, h = [(.55, .7), (.8, .62), (1.05, 1.0), (.42, .5)][int(rng.integers(0, 4))]
        if x + w > L / 2 - .15:
            break
        n, m = max(4, int(w / .05)), max(4, int(h / .06))
        U, V_ = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, m + 1), indexing='ij')
        ph = rng.uniform(0, 6)
        yy = V_ ** 1.2 * (.045 * np.sin(U * w * 9 + ph) + .03 * np.sin(U * w * 21 + ph * 2)) + .05 * V_ ** 2
        xx = x + U * w + .02 * np.sin(V_ * 4 + ph) * V_
        zz = f(xx) - V_ * h - .02 * np.abs(np.sin(U * math.pi * 2)) * (1 - V_)
        i, j = np.meshgrid(np.arange(n), np.arange(m), indexing='ij')
        i, j = i.ravel(), j.ravel()
        g.add(np.stack([xx, yy, zz], -1).reshape(-1, 3), np.stack([i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1], 1), 'linen', uv=np.stack([U.ravel() * w, V_.ravel() * h], 1), rnd=rng.random(), smooth=True)
        for q in (.06, .94):
            box(g, (x + q * w, 0, f(x + q * w) - .02), (.012, .02, .075), 'silver', chamfer=.003)
        x += w + rng.uniform(.12, .35)


def gun_ropes(rad=.945):
    """Ropes from the outer carrier round the Ox's barrel. Own object: they may follow the gun."""
    g = Geo(41)
    rng = g.rng
    zb = OW['floor'] - .038 - .15 - .085
    for x, turns in ((13.42, 4), (16.15, 5)):
        for k in range(turns):
            xx = x + (k - turns / 2) * .030 + rng.normal(0, .003)
            R = rad + .016
            a = np.radians(np.linspace(-150, 148, 46))               # over the barrel
            c = np.column_stack([np.full(46, xx), np.sin(a) * R * 1.0, 9 + np.cos(a) * R])
            lo = [(xx + .004, -1.60 + .092, zb + .02), (xx + .004, -1.60 + .085, zb - .100), (xx, -1.60, zb - .104), (xx - .004, -1.60 - .085, zb - .100), (xx - .004, -1.60 - .092, zb + .02)]
            Q = np.concatenate([[lo[0]], c[::-1][:-1] if False else c[::-1], [[xx, -1.60 - .092, 8.35]], [lo[4]], [lo[3]], [lo[2]], [lo[1]], [lo[0]]])
            # from the beam's gun side up round the far side of the barrel, over, down on the balcony side, under the beam
            rope(g, _loop(xx, R, zb), .0105, 'rope' if k % 2 else 'ropeold', smooth_=False)
        q = np.array([x + .1, -1.60 - .095, zb + .32])
        rope(g, [q, q + (0, -.03, -.08), q + (.01, -.035, -.25), q + (.02, -.03, -.42)], .0105, 'rope')
        for z in np.linspace(0, .10, 5):                              # frapping turns that pull the loops together
            a = np.linspace(0, 2 * math.pi, 24)
            rope(g, np.column_stack([x - .015 + np.cos(a) * (turns * .016 + .018), -1.60 - .055 + np.sin(a) * .028, np.full(24, zb + .26 + z)]), .0095, 'rope', smooth_=False)
    return g.pack()


def _loop(x, R, zb):
    """Closed rope path: tangent from the carrier (y = -1.60) round a barrel (radius R, axis y 0, z 9)."""
    pts = []
    for s in (1, -1):                                               # two tangents from the beam's edges to the circle
        p = np.array([-1.60 + s * .086, zb + (.085 if s > 0 else .085)])
        d = np.array([0, 9.]) - p
        L = np.linalg.norm(d)
        b = math.asin(min(1, R / L))
        a = math.atan2(d[1], d[0]) - s * b
        t = p + np.array([math.cos(a), math.sin(a)]) * math.sqrt(L * L - R * R)
        pts.append((p, t))
    (p0, t0), (p1, t1) = pts
    a0, a1 = math.atan2(t0[1] - 9, t0[0]), math.atan2(t1[1] - 9, t1[0])
    if a1 < a0:
        a1 += 2 * math.pi
    A = np.linspace(a0, a1, 60)
    arc = np.column_stack([np.cos(A) * R, 9 + np.sin(A) * R])
    lo = np.array([[-1.60 - .086, zb + .085], [-1.60 - .084, zb - .085], [-1.60 - .070, zb - .096], [-1.60 + .070, zb - .096], [-1.60 + .084, zb - .085], [-1.60 + .086, zb + .085]])
    q = np.concatenate([[p0], arc, lo])
    return np.column_stack([np.full(len(q), x), q])


def nail(g, p, n, r=.0055):
    a = np.arange(7) * 2 * math.pi / 7 + g.rng.uniform(0, 1)
    p = np.asarray(p, float) + g.rng.normal(0, .003, 3) * np.array([1, 1, 0])
    P = np.concatenate([np.column_stack([np.cos(a) * r, np.sin(a) * r, np.zeros(7)]), np.column_stack([np.cos(a) * r * .8, np.sin(a) * r * .8, np.full(7, .0018)])]) + p
    i = np.arange(7)
    g.add(P, [np.stack([i, (i + 1) % 7, (i + 1) % 7 + 7, i + 7], 1), (i + 7)[None]], 'nail')


# ================================================================================================
# small things
# ================================================================================================
def stool(g, p, w=.32, seed=0, h=.30):
    p = np.array(p, float)
    lathe(g, [(h - .035, 0), (h - .035, w / 2 - .01), (h - .025, w / 2), (h - .006, w / 2), (h, w / 2 - .008), (h, 0)], 'silver', 22, p, sm=False)
    for a in (.3, 2.4, 4.5):
        d = np.array([math.cos(a), math.sin(a), 0])
        pole(g, p + d * w * .30 + Z * (h - .02), p + d * w * .52, .015, .018, 8, 0, 'silver', .1)


def pot(g, p, r=.12, mat='clay', plant='herb', h=None):
    rng = g.rng
    p = np.array(p, float)
    h = h or r * 1.75
    lathe(g, [(0, 0), (0, r * .68), (h * .78, r * .96), (h * .78, r * 1.10), (h, r * 1.13), (h, r * .98), (h * .84, r * .94), (h * .84, 0)], mat, 22, p, wob=.015)
    lathe(g, [(h * .85, r * .93), (h * .88, r * .5), (h * .87, 0)], 'room', 12, p)
    n = {'herb': 90, 'grass': 0, 'bush': 220}.get(plant, 60)
    if n:
        for _ in range(9 if plant == 'herb' else 16):
            a, l = rng.uniform(0, 6.3), rng.uniform(.8, 1.9) * r
            q = p + np.array([math.cos(a) * r * .5, math.sin(a) * r * .5, h * .85])
            e = q + np.array([math.cos(a) * l * .5, math.sin(a) * l * .5, l * 1.2])
            tube(g, [q, (q + e) / 2 + rng.normal(0, .01, 3), e], .0022, 4, 'leaf')
            m = n // 9
            t = rng.uniform(.25, 1.05, m)[:, None]
            C = q + (e - q) * t + rng.normal(0, .012, (m, 3))
            leaves(g, C, np.array([math.cos(a) * .5, math.sin(a) * .5, 1.]) + rng.normal(0, .5, (m, 3)), rng.uniform(.018, .034, m) * (1 if plant == 'herb' else 1.6), 'leaf', 'long')
    if plant == 'grass':
        blades(g, p + Z * h * .85, 26, r * 1.9, r * .5)


def blades(g, c, n, L, spread, mat='grass', w=.0045, lean=.45):
    """One tuft: curved blades from one spot."""
    rng = g.rng
    a = rng.uniform(0, 2 * math.pi, n)
    o = np.column_stack([np.cos(a), np.sin(a), np.zeros(n)])
    s = np.column_stack([-np.sin(a), np.cos(a), np.zeros(n)])
    r0 = spread * np.sqrt(rng.random(n))[:, None]
    l = L * rng.uniform(.5, 1.1, n)[:, None]
    k = lean * rng.uniform(.2, 1.5, n)[:, None]
    B = np.asarray(c, float) + o * r0
    ts = np.array([0, .4, .75, 1.])
    P = []
    for t, ww in zip(ts, (1., .9, .6, .08)):
        m = B + o * k * l * t ** 1.8 + Z * l * (t - .35 * k * t ** 2.2)
        P += [m - s * w * ww * l / L, m + s * w * ww * l / L]
    P = np.stack(P, 1)
    F = np.array([(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)])
    off = np.arange(n)[:, None, None] * 8
    rn = rng.random(n)
    g.add(P.reshape(-1, 3), (F[None] + off).reshape(-1, 4), mat, uv=np.zeros((8 * n, 2)), rnd=np.repeat(rn, 3), smooth=True)


def broom(g, a, b):
    a, b = np.array(a, float), np.array(b, float)
    d = unit(b - a)
    pole(g, a + d * .25, b, .013, .012, 8, .008, 'pole', .15)
    rng = g.rng
    P = np.tile(a + d * .42, (70, 1)) + rng.normal(0, .012, (70, 3))
    E = a + rng.normal(0, .045, (70, 3)) * np.array([1, .6, .2]) + d * .02
    for p, e in zip(P, E):
        tube(g, [p, (p + e) / 2 + rng.normal(0, .006, 3), e], .0022, 3, 'wicker', caps=False)
    for z in (.33, .37, .40):
        tube(g, [a + d * z, a + d * (z + .014)], .026, 9, 'rope')


def bench(g, L=1.7, back=False):
    for x in (-L / 2 + .22, L / 2 - .22):
        rock(g, (x, 0, .19), (.22, .34, .42), 'quoin', r=.15, amp=.08)
    plank(g, (-L / 2, -.09, .435), (L / 2, -.09, .435), .19, .055, Z, 'silver', .006, .3, .010, split=.02)
    plank(g, (-L / 2 + .02, .10, .43), (L / 2 + .03, .10, .43), .17, .055, Z, 'silver', .006, .3, .010, split=.02)


def barrel(g, h=.86, r=.29, lid=False):
    t = np.linspace(0, 1, 9)
    prof = [(h * q, r * (1 + .16 * math.sin(math.pi * q))) for q in t]
    lathe(g, prof + [(h, r * .93), (h * .9, r * .92)], 'beam', 28, sm=False)
    for q in (.06, .24, .76, .93):
        rr = r * (1 + .16 * math.sin(math.pi * q)) + .004
        lathe(g, [(h * q - .018, rr), (h * q - .018, rr + .004), (h * q + .018, rr + .004), (h * q + .018, rr)], 'iron', 28, sm=False)
    if lid:
        for i in range(4):
            y = (i - 1.5) * r * .48
            L = math.sqrt(max(r * r - y * y, .01)) * 1.05
            plank(g, (-L, y, h + .012), (L, y, h + .012), r * .46, .022, Z, 'silver', .003)
    else:
        lathe(g, [(h * .9, r * .925), (h * .9, 0)], 'water', 24)
        lathe(g, [(h * .7, r * .97), (h * .7, 0)], 'soot', 24)


def bucket(g, p=(0, 0, 0), r=.14, h=.27, R=None, water=False):
    with g.at(p, R):
        lathe(g, [(0, 0), (0, r * .8), (h, r), (h, r * .93), (.02, r * .74), (.02, 0)], 'silver', 20, sm=False)
        for q in (.15, .8):
            rr = r * (.8 + .2 * q) + .003
            lathe(g, [(h * q - .012, rr), (h * q - .012, rr + .003), (h * q + .012, rr + .003), (h * q + .012, rr)], 'iron', 20, sm=False)
        a = np.linspace(0, math.pi, 12)
        tube(g, np.column_stack([np.cos(a) * r * 1.02, np.sin(a) * r * .75, h + np.sin(a) * r * .7]), .005, 6, 'iron')


def ladder(g, L=3.6, w=.42):
    """Lies along z, rungs along x."""
    for s in (-1, 1):
        pole(g, (s * w / 2, 0, 0), (s * (w / 2 - .05), 0, L), .032, .026, 9, .012, 'pole', .3)
    for i in range(1, int(L / .29)):
        x = w / 2 - .05 * i * .29 / L + .02
        pole(g, (-x, 0, i * .29), (x, 0, i * .29), .015, .015, 7, .0, 'pole', .2)


def wheel(g, r=.55, n=10, mat='silver'):
    """In the xz plane, axle along y."""
    a = np.linspace(0, 2 * math.pi, 33)[:-1]
    P, F = [], []
    for rr, y in ((r, -.032), (r, .032), (r - .07, .028), (r - .07, -.028)):
        P.append(np.column_stack([np.cos(a) * rr, np.full(32, y), np.sin(a) * rr]))
    i = np.arange(32)
    for k in range(4):
        F.append(np.stack([k * 32 + i, ((k + 1) % 4) * 32 + i, ((k + 1) % 4) * 32 + (i + 1) % 32, k * 32 + (i + 1) % 32], 1))
    g.add(np.concatenate(P), np.concatenate(F), mat)
    P = [np.column_stack([np.cos(a) * (r + e), np.full(32, y), np.sin(a) * (r + e)]) for e, y in ((.0, -.03), (.008, -.03), (.008, .03), (0, .03))]
    F = [np.stack([k * 32 + i, (k + 1) * 32 + i, (k + 1) * 32 + (i + 1) % 32, k * 32 + (i + 1) % 32], 1) for k in range(3)]
    g.add(np.concatenate(P), np.concatenate(F), 'iron')
    tube(g, [(0, -.09, 0), (0, -.05, 0), (0, .05, 0), (0, .09, 0)], [.05, .075, .075, .05], 12, mat)
    for k in range(n):
        t = 2 * math.pi * k / n
        d = np.array([math.cos(t), 0, math.sin(t)])
        pole(g, d * .06, d * (r - .06), .018, .015, 7, 0, mat, .2)


def cart(g):
    """Two-wheeled hay cart resting on its shafts."""
    rng = g.rng
    with g.at((0, 0, .62), roty(9)):
        for y in (-.42, .42):
            plank(g, (-1.15, y, .06), (2.35, y * .82, .06), .08, .10, Z, 'silver', .01, .4, .01)
        for x in np.arange(-1.1, 1.05, .19):
            plank(g, (x, -.62, .13), (x, .62, .13), .17, .025, Z, 'silver', .004, .4, .004)
        for s in (-1, 1):
            for x in (-1.05, -.35, .35, 1.0):
                pole(g, (x, s * .60, .13), (x, s * .78, .72), .02, .018, 7, .01, 'pole', .2)
            for z, q in ((.36, .675), (.68, .768)):
                pole(g, (-1.15, s * q, z), (1.1, s * q, z), .022, .02, 8, .012, 'pole', .3)
        n = 700
        P = np.column_stack([rng.uniform(-1.0, .95, n), rng.uniform(-.58, .58, n), .16 + rng.random(n) ** 1.4 * .42])
        H.straws(g, P, .26, 0)
        box(g, (-.03, 0, .26), (1.9, 1.05, .2), 'straw', chamfer=.08)
    pole(g, (0, -.78, .55), (0, .78, .55), .035, .035, 9, 0, 'iron')
    for s in (-1, 1):
        with g.at((0, s * .74, .56)):
            wheel(g, .55)


def trough(g):
    """Hollowed trunk with running water from a wooden spout."""
    rng = g.rng
    n, L = 14, 2.7
    th = np.radians(np.linspace(-100, 100, 13))
    P = []
    for r, dz in ((.30, 0), (.235, .0)):
        for x in np.linspace(-L / 2, L / 2, n):
            q = r * (1 + .05 * noise(np.array([[x, r, 0]]), 2.1, 3)[0])
            P.append(np.column_stack([np.full(13, x), np.sin(th) * q, .42 - np.cos(th) * q + dz]))
    P = np.concatenate(P)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(12), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j], 1)
    m = n * 13
    rim = [np.stack([np.arange(n - 1) * 13 + q, (np.arange(n - 1) + 1) * 13 + q, (np.arange(n - 1) + 1) * 13 + q + m, np.arange(n - 1) * 13 + q + m], 1) for q in (0, 12)]
    uv = np.column_stack([P[:, 1] * 1.4 + P[:, 2], P[:, 0]])
    g.add(P, [F[:, ::-1], F + m, rim[0], rim[1][:, ::-1]], 'beam', uv=uv, smooth=False)
    for s in (-1, 1):
        a = np.arange(16) * 2 * math.pi / 16
        q = np.column_stack([np.full(16, s * (L / 2 - .05)), np.sin(a) * .28, .42 - np.cos(a) * .28])
        g.add(q[q[:, 2] < .50], np.arange((q[:, 2] < .50).sum()), 'beam')
        rock(g, (s * .85, 0, .06), (.3, .55, .2), 'quoin')
    g.add([(-L / 2 + .06, -.24, .40), (L / 2 - .06, -.24, .40), (L / 2 - .06, .24, .40), (-L / 2 + .06, .24, .40)], np.arange(4), 'water')
    plank(g, (-.9, .42, 0), (-.9, .42, 1.15), .16, .16, X, 'beam', .01, .3, .02)
    tube(g, [(-.9, .45, .95), (-.9, .10, .90)], .035, 10, 'silver')
    tube(g, spline([(-.9, .10, .89), (-.9, .04, .82), (-.9, .01, .6), (-.9, 0, .41)], 4), [.011, .009, .008, .008, .008, .008, .008, .008, .008, .008, .008, .008, .009], 7, 'water')


def well(g):
    """Round well with a small slate roof and a windlass."""
    rng = g.rng
    R0 = .78
    f = lambda P: np.column_stack([np.cos(P[:, 0] / R0) * (R0 + P[:, 2]), np.sin(P[:, 0] / R0) * (R0 + P[:, 2]), P[:, 1]])
    W = 2 * math.pi * R0
    out = [(0, -.2), (W, -.2), (W, .78), (0, .78)]
    backing(g, out, [], 'mortar', 0, f, .25)
    stones(g, cells(rng, seeds_rubble(rng, (0, -.2), (W, .78), .23), out, [], 1.6, .012), 'stone', (.01, .04), fmap=f)
    r1 = .56
    fi = lambda P: np.column_stack([np.cos(-P[:, 0] / r1) * (r1 - P[:, 2]), np.sin(-P[:, 0] / r1) * (r1 - P[:, 2]), P[:, 1]])
    w1 = 2 * math.pi * r1
    stones(g, cells(rng, seeds_rubble(rng, (0, .1), (w1, .78), .24), [(0, .1), (w1, .1), (w1, .78), (0, .78)], [], 1.6, .012), 'stone_dark', (.0, .02), fmap=fi)
    lathe(g, [(.35, r1 + .02), (.35, 0)], 'soot', 20)
    for k in range(11):
        a = 2 * math.pi * k / 11 + rng.normal(0, .03)
        rock(g, (math.cos(a) * .69, math.sin(a) * .69, .83), (.36, .43, .12), 'quoin', R=rotz(math.degrees(a)), r=.2, amp=.08)
    for s in (-1, 1):
        plank(g, (s * .72, 0, .1), (s * .72, 0, 2.2), .13, .13, X, 'silver', .008, .3, .012)
        plank(g, (s * .72, -.62, 2.18), (s * .72, 0, 2.62), .09, .09, X, 'silver')
        plank(g, (s * .72, .62, 2.18), (s * .72, 0, 2.62), .09, .09, X, 'silver')
        plank(g, (s * .72, -.62, 2.18), (s * .72, .62, 2.18), .09, .08, X, 'silver')
    for s in (-1, 1):
        c, sn = math.cos(math.radians(36)), math.sin(math.radians(36))
        with g.at((-1.12 * s, -.78 * s, 2.13), np.stack([(s, 0, 0), (0, s * c, sn), (0, -s * sn, c)], 1)):
            q = [(0, 0), (2.24, 0), (2.24, .97), (0, .97)]
            slates(g, q, 'slate_old', size=(.2, .4), expo=(.2, .16), thick=(.012, .024), h0=.012)
            for y in np.arange(.1, .95, .2):
                plank(g, (0, y, -.012), (2.24, y, -.012), .185, .022, Z, 'board')
            n = 60
            P = rng.uniform((0, 0), (2.24, .97), (n, 2))
            blobs(g, np.column_stack([P, np.full(n, .045)]), np.tile(Z, (n, 1)), rng.gamma(2.2, .015, n).clip(.01, .09), 'moss')
    H.ridge(g, (-1.1, 0, 2.70), (1.1, 0, 2.70), 36, rng, .2)
    tube(g, [(-.9, 0, 1.55), (.9, 0, 1.55)], .02, 9, 'iron')
    pole(g, (-.6, 0, 1.55), (.6, 0, 1.55), .085, .085, 14, 0, 'silver', .2)
    a = np.linspace(0, 9 * 2 * math.pi, 9 * 14)
    rope(g, np.column_stack([-.2 + a / a[-1] * .28, np.cos(a) * .098, 1.55 + np.sin(a) * .098]), .0105, 'rope', smooth_=False)
    rope(g, [(.09, .1, 1.55), (.09, .1, 1.2), (.09, .08, 1.13)], .0105, 'rope')
    tube(g, [(.9, 0, 1.55), (.93, 0, 1.55), (.95, .05, 1.28), (.97, .05, 1.27), (1.10, .05, 1.27)], .013, 7, 'iron')
    bucket(g, (.09, .08, .82), .13, .25)


def henhouse(g):
    """Boards on stilts, roof of a piece of old armour plate."""
    rng = g.rng
    w, d, z0, h = 2.0, 1.5, .55, 1.0
    for x in (-w / 2 + .06, w / 2 - .06):
        for y in (-d / 2 + .06, d / 2 - .06):
            pole(g, (x, y, -.1), (x, y, z0 + .05), .05, .045, 9, .01, 'pole', .2)
    plank(g, (-w / 2, -d / 2 + .06, z0), (w / 2, -d / 2 + .06, z0), .09, .09, Z, 'beam')
    plank(g, (-w / 2, d / 2 - .06, z0), (w / 2, d / 2 - .06, z0), .09, .09, Z, 'beam')
    for s, ww in (('F', w), ('R', d), ('B', w), ('L', d)):
        c = dict(w=w, d=d)
        O, R, W = H.side(c, s)
        with g.at((0, 0, z0)), g.at(O, R):
            top = {'F': h, 'B': h + .42}.get(s, h)
            hole = [(.28, .05, .62, .48), (1.25, .45, 1.65, .75)] if s == 'F' else []
            out = [(0, 0), (W, 0), (W, h if s != 'R' else h + .42), (0, h if s != 'L' else h + .42)] if s in 'RL' else [(0, 0), (W, 0), (W, top), (0, top)]
            backing(g, out, hole, 'soot', -.02)
            H.boards(g, out, hole, .0, 'silver', (.11, .2))
            if hole:
                box(g, (1.45, .6, -.3), (.42, .32, .5), 'soot')
                box(g, (.45, .26, -.3), (.36, .45, .5), 'soot')
                for x in np.arange(1.27, 1.65, .06):
                    plank(g, (x, .44, .02), (x, .76, .02), .02, .012, Z, 'silver', .001)
    t = math.atan2(.42, d)
    with g.at((0, 0, z0 + h + .21 + .035), rotx(math.degrees(t))):
        P = np.array([(-1.22, -.95), (.55, -1.02), (1.25, -.9), (1.20, .92), (-.4, .98), (-1.18, .84)])
        n = len(P)
        i = np.arange(n)
        g.add(np.concatenate([np.column_stack([P, np.full(n, .03)]), np.column_stack([P, np.zeros(n)])]), [i[None], (i[::-1] + n)[None], np.stack([i + n, (i + 1) % n + n, (i + 1) % n, i], 1)], 'plate_b')
        for x in (-.95, -.3, .35, 1.0):
            for y in (-.72, .7):
                lathe(g, [(.03, .03), (.05, .028), (.058, .018), (.06, 0)], 'iron', 6, (x, y, 0), sm=False)
        for q in ((-.7, .1), (.6, -.3)):
            rock(g, (q[0], q[1], .11), (.3, .25, .16), 'stone', r=.4, amp=.25)
    with g.at((-w / 2 + .45, -d / 2, z0 + .03)):
        plank(g, (0, 0, 0), (0, -1.05, -.52), .24, .025, Z, 'silver')
        for t in np.linspace(.12, .92, 7):
            plank(g, (-.11, -1.05 * t, -.52 * t + .02), (.11, -1.05 * t, -.52 * t + .02), .025, .015, Z, 'silver')
    for s in (-1, 1):
        n = 60
        H.straws(g, np.column_stack([rng.uniform(-1, 1, n), rng.uniform(-1.6, -.8, n), np.full(n, .13)]), .2, 0)


def tools(g):
    """Rake, spade, fork and scythe leaning on a wall behind them (y = 0)."""
    rng = g.rng
    for x, kind in ((-.5, 'rake'), (-.15, 'spade'), (.2, 'fork'), (.62, 'scythe')):
        a, b = np.array([x, -.42, .02]), np.array([x + rng.normal(0, .05), -.04, 1.55 + rng.uniform(-.1, .2)])
        d = unit(b - a)
        if kind == 'scythe':
            pole(g, a, b, .018, .016, 8, .03, 'pole', .15)
            A = np.linspace(0, 1, 12)
            Q = b + np.outer(A, (.75, 0, -.12)) + np.outer(np.sin(A * 2.2), (0, 0, .10)) - np.array([0, .02, 0])
            w = .05 * (1 - A ** 2) + .004
            g.add(np.concatenate([Q, Q - np.outer(w, Z)]), np.stack([np.arange(11), np.arange(1, 12), np.arange(1, 12) + 12, np.arange(11) + 12], 1), 'iron')
            continue
        pole(g, a, b, .016, .015, 8, .012, 'pole', .15)
        if kind == 'rake':
            plank(g, b + (-.3, 0, 0), b + (.3, 0, 0), .035, .03, Z, 'silver')
            for t in np.linspace(-.27, .27, 10):
                pole(g, b + (t, 0, 0), b + (t, -.09, .0), .005, .004, 5, 0, 'silver', .05, False)
        elif kind == 'spade':
            q = b
            P = np.array([(-.09, 0), (.09, 0), (.095, .2), (.05, .27), (0, .285), (-.05, .27), (-.095, .2)])
            g.add(np.column_stack([q[0] + P[:, 0], np.full(7, q[1]), q[2] + P[:, 1]]), np.arange(7), 'iron')
        else:
            for t in (-.09, -.03, .03, .09):
                tube(g, spline([b, b + (t, 0, .03), b + (t, -.01, .16), b + (t, -.05, .33)], 3), .006, 6, 'iron')


def hive(g):
    rng = g.rng
    for s in (-1, 1):
        rock(g, (0, s * .16, .12), (.4, .12, .26), 'quoin')
    z = .27
    for h in (.26, .20):
        plank(g, (0, 0, z), (0, 0, z + h), .44, .40, Y, 'painted', .002, .1, .006)
        z += h + .004
    plank(g, (0, -.3, z + .02), (0, .3, z + .02), .52, .03, Z, 'zinc', .002)
    box(g, (0, -.215, .30), (.16, .02, .02), 'soot', chamfer=.002)
    rock(g, (.04, .02, z + .09), (.22, .18, .11), 'stone', r=.4, amp=.2)


def logpile(g, W=2.6, h=1.25, cover=True):
    with g.at((-W / 2, -.24, .05), UPR):
        H.logs(g, W, h, .46)
    for s in (-1, 1):
        pole(g, (s * (W / 2 + .06), -.02, -.1), (s * (W / 2 + .06), .02, h + .25), .035, .03, 8, .01, 'pole', .2)
    if cover:
        rng = g.rng
        x = -W / 2 - .1
        while x < W / 2 + .05:
            w = rng.uniform(.35, .6)
            rock(g, (x + w / 2, 0, h + .10 + rng.uniform(0, .03)), (w, .62, .035), 'slate', R=rotx(-7) @ rotz(rng.normal(0, 4)), r=.3, amp=.3)
            x += w * .94


def block_axe(g):
    rng = g.rng
    lathe(g, [(-.05, .27), (.1, .25), (.42, .235), (.44, .22), (.44, 0)], 'bark', 16, wob=.12)
    lathe(g, [(.441, .222), (.445, .2), (.446, 0)], 'endgrain', 16)
    pole(g, (.03, 0, .47), (.42, .1, .92), .015, .017, 8, .02, 'pole', .1)
    with g.at((.02, 0, .49), rotz(14) @ roty(40)):
        box(g, (0, 0, 0), (.16, .03, .11), 'iron', chamfer=.008)
    with g.at((.55, -.2, 0)):
        for _ in range(9):
            with g.at((rng.uniform(-.5, .5), rng.uniform(-.5, .3), .05), rotz(rng.uniform(0, 360))):
                pole(g, (-.18, 0, 0), (.18, 0, rng.uniform(-.01, .05)), rng.uniform(.04, .07), None, 6, 0, 'pole', .2)


def table(g):
    for y in np.linspace(-.3, .3, 4):
        plank(g, (-.95, y, .74), (.95, y, .74), .19, .04, Z, 'silver', .004, .3, .006, split=.02)
    for x in (-.7, .7):
        for y in (-.25, .25):
            pole(g, (x * 1.05, y * 1.15, 0), (x, y, .72), .035, .035, 8, .01, 'silver', .2)
        plank(g, (x, -.33, .69), (x, .33, .69), .08, .05, Z, 'silver')
    pot(g, (.2, .05, .76), .08, 'clay', 'herb')
    bucket(g, (-.45, .02, .76), .11, .2)


def crate(g):
    for z in (.06, .18, .30):
        for s in (-1, 1):
            plank(g, (-.3, s * .2, z), (.3, s * .2, z), .10, .014, Y, 'silver', .002)
            plank(g, (s * .3, -.2, z), (s * .3, .2, z), .10, .014, X, 'silver', .002)
    for y in np.linspace(-.15, .15, 4):
        plank(g, (-.3, y, .012), (.3, y, .012), .09, .012, Z, 'silver', .002)


def beans(g, L=4.0):
    """Row of crossed bean poles with leaves."""
    rng = g.rng
    n = int(L / .55)
    for i in range(n + 1):
        x = -L / 2 + i * .55
        t = rng.normal(0, .06, 2)
        for s in (-1, 1):
            a, b = np.array([x, s * .32, -.05]), np.array([x + t[0], -s * .07, 2.05 + rng.uniform(-.1, .15)])
            pole(g, a, b, .013, .009, 6, .012, 'pole', .3)
            m = 70
            u = rng.random(m) ** .8 * rng.uniform(.75, 1.0)
            C = a + (b - a) * u[:, None] + rng.normal(0, .06, (m, 3))
            leaves(g, C, np.array([0, s * 1., .5]) + rng.normal(0, .5, (m, 3)), rng.uniform(.05, .10, m), 'leaf', 'oval')
    pole(g, (-L / 2 - .2, 0, 1.90), (L / 2 + .2, 0, 1.92), .014, .012, 7, .012, 'pole', .3)


def cabbage(g, r=.17):
    rng = g.rng
    lathe(g, [(.02, r * .3), (r * .5, r * .62), (r * 1.0, r * .5), (r * 1.2, 0)], 'cabbage', 12, wob=.12)
    for k in range(11):
        a = k * 2.4
        l = r * (1.5 if k > 5 else 1.05) * rng.uniform(.85, 1.15)
        o, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        up = .75 if k < 6 else .35
        P, F = [], []
        for i, (t, w) in enumerate(((.05, .15), (.45, .62), (.8, .7), (1.05, .35))):
            for v in (-1, -.4, .4, 1):
                P.append(o * l * t + s * v * w * l * .75 + Z * (.03 + l * up * t ** 1.3 * (1 - .35 * t) + .06 * r * math.sin(v * 9 + i * 2 + k) + abs(v) * .12 * l))
        for i in range(3):
            for j in range(3):
                F.append((i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4))
        g.add(P, np.array(F), 'cabbage', uv=np.zeros((16, 2)), smooth=True)


def weed(g):
    rng = g.rng
    n = 16
    a = rng.uniform(0, 6.3, n)
    leaves(g, np.column_stack([np.cos(a) * .03, np.sin(a) * .03, np.full(n, .05)]), np.column_stack([np.cos(a) * -.2, np.sin(a) * -.2, np.ones(n)]), rng.uniform(.12, .24, n), 'leaf', 'long')
    blades(g, (0, 0, 0), 14, .30, .04, 'grass')


def hen(g, mat='white', head=0.):
    """A hen, small in the frame. Beak forward = +x. No red comb: a grey-brown one."""
    prof = [(-.17, .0), (-.155, .03), (-.10, .075), (-.02, .105), (.06, .095), (.12, .06), (.155, .025), (.165, 0)]
    a = np.arange(14) * 2 * math.pi / 14
    P = []
    for x, r in prof:
        P.append(np.column_stack([np.full(14, x), np.cos(a) * r * .82, .23 + np.sin(a) * r + (.06 * max(0, -x - .05) * 6 if x < -.05 else .03 * max(0, x) * 6)]))
    i, j = np.meshgrid(np.arange(len(prof) - 1), np.arange(14), indexing='ij')
    i, j = i.ravel(), j.ravel()
    F = np.stack([i * 14 + j, i * 14 + (j + 1) % 14, (i + 1) * 14 + (j + 1) % 14, (i + 1) * 14 + j], 1)
    g.add(np.concatenate(P), F, mat, smooth=True)
    hx, hz = (.17, .40) if head < .5 else (.25, .08)
    tube(g, spline([(.08, 0, .27), (.14, 0, .32 if head < .5 else .26), (hx, 0, hz)], 4), np.linspace(.06, .032, 9), 9, mat)
    tube(g, [(hx - .02, 0, hz), (hx + .025, 0, hz + .005), (hx + .035, 0, hz)], [.03, .028, .012], 9, mat)
    tube(g, [(hx + .03, 0, hz), (hx + .062, 0, hz - .012)], [.010, .002], 6, 'straw')
    for k in range(5):
        with g.at((-.15, 0, .27), roty(38 + k * 9)):
            plank(g, (0, (k - 2) * .012, 0), (-.13, (k - 2) * .02, .02), .035, .006, Z, mat, 0)
    for s in (-1, 1):
        tube(g, [(0, s * .035, .15), (.005, s * .037, .02)], .006, 5, 'straw')
        for t in (-.5, 0, .5):
            tube(g, [(.005, s * .037, .012), (.05, s * .037 + t * .05, .006)], .004, 4, 'straw')


def swing(g, H0=7.62, r=.853):
    """Child's swing on the Heron's barrel. Origin on the barrel's axis (z = 9 above the ground), x along the barrel."""
    rng = g.rng
    for s in (-1, 1):
        x = s * .27
        for k in range(3):                                          # three turns round the barrel
            a = np.linspace(0, 2 * math.pi, 60)
            rope(g, np.column_stack([np.full(60, x + (k - 1) * .024), np.sin(a) * (r + .013), np.cos(a) * (r + .013)]), .012, 'ropeold', smooth_=False)
        zs = np.linspace(-r - .02, -9 + .56, 30)
        rope(g, np.column_stack([x + (s * -.04) * (np.linspace(0, 1, 30)), .004 * np.sin(np.linspace(0, 9, 30)), zs]), .0125, 'ropeold', smooth_=False, step=.03, seg=8)
        rope(g, [(x - s * .04, 0, -9 + .60), (x - s * .04, 0, -9 + .52), (x - s * .04, .03, -9 + .485), (x - s * .04, .05, -9 + .40)], .0125, 'ropeold')
        tube(g, [(x - s * .04, 0, -9 + .60), (x - s * .04, 0, -9 + .55)], .024, 9, 'ropeold')
    plank(g, (-.33, 0, -9 + .52), (.33, 0, -9 + .52), .21, .032, Z, 'silver', .003, .1, .008, split=.012)


# ================================================================================================
# the broken tower under the Heron's hand
# ================================================================================================
TW = dict(x=-22., y=-22., R=3.36, ri=2.42, top=8.0)


def tower_top(th):
    """Height of the broken rim. Whole where the hand and its fingers lie, fallen in on the far side."""
    th = np.asarray(th, float)
    d = np.abs((th - math.radians(-30) + math.pi) % (2 * math.pi) - math.pi)          # away from the fingers and thumb
    P = np.column_stack([np.cos(th).ravel() * 2.2, np.sin(th).ravel() * 2.2, np.zeros(th.size)])
    n = noise(P, 1.1, 3) * .5 + noise(P, 2.7, 4) * .3
    f = smooth(d, 1.85, 2.75)
    return (TW['top'] - .10 - .10 * np.abs(n.reshape(th.shape)) - f * (2.6 + 1.1 * n.reshape(th.shape)))


def _finger_dent(P):
    """Stones worn flat where the Heron's ring finger lies against the wall (world -20.5, -25.05, 5.3 to 6.1)."""
    r = np.hypot(P[:, 0], P[:, 1])
    az = np.degrees(np.arctan2(P[:, 1], P[:, 0]))
    e = np.maximum(np.maximum(np.abs(az + 64.5) - 6.0, 0) / 7., np.maximum(np.abs(P[:, 2] - 5.8) - .85, 0) / .5)
    lim = 3.235 + .35 * np.clip(e, 0, 1) ** 2 + 9 * (e > 1) + 9 * (r < 2.95)
    k = np.minimum(1, lim / np.maximum(r, 1e-6))
    P[:, 0] *= k
    P[:, 1] *= k


def tower():
    g = Geo(501)
    rng = g.rng
    R, ri = TW['R'], TW['ri']
    seam = math.radians(118)
    W = 2 * math.pi * R
    f = lambda P: np.column_stack([np.cos(P[:, 0] / R + seam) * (R + .018 * (8 - P[:, 1]) + P[:, 2]), np.sin(P[:, 0] / R + seam) * (R + .018 * (8 - P[:, 1]) + P[:, 2]), P[:, 1]])
    out = [(0, -.3), (W, -.3), (W, 8.3), (0, 8.3)]
    u = lambda deg: ((math.radians(deg) - seam) % (2 * math.pi)) * R
    slits = [(u(-15) - .14, 2.4, u(-15) + .14, 3.5), (u(-80) - .16, 4.6, u(-80) + .16, 5.7), (u(65) - .14, 3.2, u(65) + .14, 4.3)]
    d0 = u(15)
    gate = (d0 - .55, -.4, d0 + .55, 2.05)
    holes, cut = [], []
    for a, b, c, d in slits + [gate]:                                 # frame stones round slits and gate
        cut.append((a, b, c, d))
        holes.append((a, b, c, d))
        wj = .30 if (a, b, c, d) != gate else .42
        for s, x in ((-1, a), (1, c)):
            y = max(b, -.2)
            while y < d - .05:
                h = min(rng.uniform(.25, .42), d - y)
                w = wj * rng.uniform(.7, 1.25)
                xm = x + s * w / 2
                p = f(np.array([[xm, y + h / 2, -.12]]))[0]
                an = xm / R + seam
                rock(g, p, (.34, w, h - .014), 'tower', R=rotz(math.degrees(an)), r=.12, amp=.07)
                holes.append((min(x, x + s * w), y, max(x, x + s * w), y + h))
                y += h
        xm = (a + c) / 2
        p = f(np.array([[xm, d + .14, -.10]]))[0]
        rock(g, p, (.40, c - a + .5, .28), 'tower', R=rotz(math.degrees(xm / R + seam)), r=.12, amp=.06)
        holes.append((a - .25, d, c + .25, d + .28))
    S = seeds_rubble(rng, (0, -.3), (W, 8.3), .30)
    keep = S[:, 1] < tower_top(S[:, 0] / R + seam) - .08
    back = [q for q in _quads(out, cut, .22) if q[3] < min(tower_top(np.array([q[0], q[2]]) / R + seam)) - .1]
    for a, b, c, d in back:
        P = np.array([(a, b, -.01), (c, b, -.01), (c, d, -.01), (a, d, -.01)])
        g.add(f(P), np.arange(4), 'mortar', uv=P[:, :2].copy(), rnd=.5)
    stones(g, cells(rng, S, out, holes, 1.8, .014, keep=keep), 'tower', (.005, .065), base=-.10, tilt=.09, rough=.009, fmap=f)
    # inside
    Wi = 2 * math.pi * ri
    fi = lambda P: np.column_stack([np.cos(-P[:, 0] / ri + seam) * (ri - P[:, 2]), np.sin(-P[:, 0] / ri + seam) * (ri - P[:, 2]), P[:, 1]])
    S = seeds_rubble(rng, (0, -.2), (Wi, 8.3), .34)
    keep = S[:, 1] < tower_top(-S[:, 0] / ri + seam) - .05
    gi = ((seam - math.radians(15)) % (2 * math.pi)) * ri
    stones(g, cells(rng, S, [(0, -.2), (Wi, -.2), (Wi, 8.3), (0, 8.3)], [(gi - .5, -.4, gi + .5, 2.0)], 1.8, .014, keep=keep), 'tower', (.0, .05), base=-.10, tilt=.09, rough=.009, fmap=fi)
    for a, b, c, d in _quads([(0, -.2), (Wi, -.2), (Wi, 8.3), (0, 8.3)], [(gi - .5, -.4, gi + .5, 2.0)], .22):
        if d < min(tower_top(-np.array([a, c]) / ri + seam)) - .1:
            P = np.array([(a, b, -.01), (c, b, -.01), (c, d, -.01), (a, d, -.01)])
            g.add(fi(P), np.arange(4), 'mortar', uv=P[:, :2].copy(), rnd=.5)
    for s in (-1, 1):                                                 # gate passage
        an = math.radians(15) + s * .55 / 3
        d = np.array([math.cos(an), math.sin(an), 0])
        g.add([d * 2.3, d * 3.4, d * 3.4 + Z * 2.05, d * 2.3 + Z * 2.05], np.arange(4)[::s], 'mortar')
    a0, a1 = math.radians(15) - .19, math.radians(15) + .19
    g.add([(math.cos(a) * r, math.sin(a) * r, 2.05) for a, r in ((a0, 2.3), (a0, 3.45), (a1, 3.45), (a1, 2.3))], np.arange(4)[::-1], 'mortar')
    # broken crown: heart of the wall, loose stones, moss, grass
    M, N, q = [], [], 0
    th = 0.
    while th < 2 * math.pi:
        t0 = float(tower_top(np.array([th]))[0])
        slope = float(tower_top(np.array([th + .08]))[0] - tower_top(np.array([th - .08]))[0]) / (.16 * R)
        for r in (R - .16, R - .48, ri + .17):
            r_ = r + rng.normal(0, .05)
            s = np.array([rng.uniform(.26, .44), rng.uniform(.30, .48), rng.uniform(.16, .28)])
            z = t0 - s[2] * .55 + rng.uniform(-.05, .02)
            A = rotz(math.degrees(th) + rng.normal(0, 14)) @ rotx(math.degrees(math.atan(slope)) * .8 + rng.normal(0, 6)) @ roty(rng.normal(0, 6))
            rock(g, (math.cos(th) * r_, math.sin(th) * r_, z), s, 'tower', A, r=.24, amp=.16)
            if rng.random() < .8:
                M.append((math.cos(th) * r_ + rng.normal(0, .1), math.sin(th) * r_ + rng.normal(0, .1), z + s[2] * .5))
        if abs(slope) > .5:                                           # more of the core shows where it broke
            for _ in range(3):
                r_ = rng.uniform(ri + .1, R - .1)
                rock(g, (math.cos(th) * r_, math.sin(th) * r_, t0 - rng.uniform(.2, .6)), rng.uniform(.18, .36, 3), 'tower', rotz(rng.uniform(0, 180)) @ rotx(rng.uniform(-30, 30)), r=.3, amp=.2, n=3)
        th += rng.uniform(.085, .125)
    M = np.array(M)
    blobs(g, M, np.tile(Z, (len(M), 1)) + rng.normal(0, .15, (len(M), 3)), rng.uniform(.05, .16, len(M)), 'moss')
    M2 = np.repeat(M, 3, 0) + rng.normal(0, .12, (len(M) * 3, 3)) * np.array([1, 1, .25])
    blobs(g, M2, np.tile(Z, (len(M2), 1)), rng.uniform(.02, .07, len(M2)), 'moss')
    for m in M[rng.random(len(M)) < .5]:
        blades(g, m + (0, 0, .02), int(rng.integers(14, 30)), rng.uniform(.16, .34), .06, 'grass' if rng.random() < .6 else 'dry')
    # what fell down
    for _ in range(95):
        a = rng.normal(math.radians(150), .75)
        r_ = R + .3 + abs(rng.normal(0, 1.2))
        s = rng.uniform(.15, .5, 3) * np.array([1, .8, .6])
        rock(g, (math.cos(a) * r_, math.sin(a) * r_, .10 + s[2] * .25), s, 'tower', rotz(rng.uniform(0, 180)) @ rotx(rng.uniform(-20, 20)), r=.25, amp=.16)
    for _ in range(70):
        a, r_ = rng.uniform(0, 6.3), ri * math.sqrt(rng.random())
        s = rng.uniform(.18, .55, 3) * np.array([1, .8, .6])
        rock(g, (math.cos(a) * r_, math.sin(a) * r_, .10 + s[2] * .3 + .35 * max(0, math.cos(a - math.radians(150)))), s, 'tower', rotz(rng.uniform(0, 180)) @ rotx(rng.uniform(-20, 20)), r=.25, amp=.16, n=3)
    # ivy: thick on the shaded side, thin elsewhere
    for a, w, h, n in ((68, 3.4, 7.0, 22), (150, 3.0, 4.8, 13), (-128, 3.2, 6.2, 14), (28, 1.6, 4.2, 6)):
        x0 = u(a) - w / 2
        fm = lambda P, x0=x0: f(P + np.array([x0, 0, .03]))
        H.ivy(g, None, None, None, w, h, n, 95, (.06, .125), int(a) + 200, fm, inside=lambda C, x0=x0: C[:, 1] < tower_top((C[:, 0] + x0) / R + seam) - .02)
    for P in g.P:
        _finger_dent(P)
    return g.pack()


def _quads(outline, holes, step):
    X_, Y_ = [p[0] for p in outline], [p[1] for p in outline]
    for a, b, c, d in rects(max(X_), max(Y_), holes, min(X_), min(Y_)):
        nx, ny = max(1, int((c - a) / step)), max(1, int((d - b) / step))
        xs, ys = np.linspace(a, c, nx + 1), np.linspace(b, d, ny + 1)
        for i in range(nx):
            for j in range(ny):
                yield xs[i], ys[j], xs[i + 1], ys[j + 1]


# ================================================================================================
# the old tree
# ================================================================================================
def tree(seed=7, crown=((.2, 0, 5.1), (3.1, 3.1, 2.5)), trunk=(.36, 2.1), n=620, leafn=2400):
    """Old lime tree by space colonisation. Returns packed wood and leaf points (P, N, scale)."""
    g = Geo(seed)
    rng = g.rng
    c, r = np.array(crown[0]), np.array(crown[1])
    A = rng.normal(0, 1, (n * 3, 3))
    A = A / np.linalg.norm(A, axis=1, keepdims=True) * rng.random((n * 3, 1)) ** (1 / 2.3)
    A = A[(A[:, 2] > -.75)][:n]
    A = c + A * r * (1 + (.34 if r[0] > 2.5 else .50) * noise(A * 1.7 + 5, 1., seed)[:, None])       # lopsided, with gaps
    P = [np.array([0, 0, -.15])]
    par = [-1]
    k0 = max(.55, r[0] / 3.1)                                        # smaller trees grow in smaller steps
    d = .28 * k0
    x = np.zeros(3)
    while P[-1][2] < trunk[1]:                                        # crooked trunk
        x = x * .8 + rng.normal(0, .06, 3)
        P.append(P[-1] + unit(np.array([x[0], x[1], 1])) * d)
        par.append(len(P) - 2)
    alive = np.ones(len(A), bool)
    for it in range(150):
        Q = np.array(P)
        a = A[alive]
        if len(a) < 6:
            break
        D = np.linalg.norm(a[:, None] - Q[None], axis=2)
        k = D.argmin(1)
        m = D[np.arange(len(a)), k]
        new = {}
        for i, q in enumerate(k):
            if m[i] < 2.6 * k0 + .5:
                new.setdefault(q, []).append((a[i] - Q[q]) / m[i])
        if not new:
            break
        for q, v in new.items():
            o = unit(np.sum(v, 0) + rng.normal(0, .25, 3) + np.array([0, 0, .08]))
            P.append(Q[q] + o * d)
            par.append(int(q))
        Q = np.array(P)
        D = np.linalg.norm(A[:, None] - Q[None, -len(new):], axis=2).min(1)
        alive &= D > .42 * k0
    P = np.array(P)
    kids = [[] for _ in P]
    for i, q in enumerate(par):
        if q >= 0:
            kids[q].append(i)
    R = np.zeros(len(P))
    for i in range(len(P) - 1, -1, -1):
        R[i] = max(.009, sum(R[k] ** 2.35 for k in kids[i]) ** (1 / 2.35)) if kids[i] else .009
    ends = np.array([i for i in range(len(P)) if R[i] < .0205])       # twigs that carry leaves (before scaling)
    R = trunk[0] * (R / R[0]) ** (math.log(trunk[0] / .008) / math.log(R[0] / .009))
    R = np.maximum(R, .007)
    done, st = set(), [0]
    while st:                                                         # one tube per limb, following the thickest child
        i = st.pop()
        ch = [i] if par[i] < 0 else [par[i], i]
        while kids[ch[-1]]:
            ks = sorted(kids[ch[-1]], key=lambda k: -R[k])
            st += ks[1:]
            ch.append(ks[0])
        q = P[ch]
        rr = R[ch].copy()
        if par[i] >= 0:
            rr[0] = rr[1]
        if len(q) < 2:
            continue
        if par[i] < 0:                                                # root flare
            rr = rr * (1 + .55 * np.exp(-np.maximum(q[:, 2], 0) / .28))
        if len(q) > 2:
            s = np.arange(len(q))
            t = np.linspace(0, len(q) - 1, 2 * len(q) - 1)
            Q = spline(q, 2)
            rr = np.interp(t, s, rr)
        else:
            Q = q
        o = noise(Q + seed, 1.7, seed)
        tube(g, Q, rr * (1 + .10 * o), 14 if rr.max() > .1 else 8 if rr.max() > .03 else 5, 'bark')
    k1 = trunk[0] / .36
    for k in range(5):                                                # roots
        a = k * 1.3 + rng.normal(0, .2)
        dv = np.array([math.cos(a), math.sin(a), 0])
        tube(g, spline([dv * .1 + Z * .4, dv * .42 + Z * .16, dv * .85 + Z * .07, dv * 1.4 - Z * .12], 4) * [k1, k1, 1], np.linspace(.22, .04, 13) * k1, 9, 'bark')
    w = rng.choice(ends[P[ends, 2] > trunk[1]], leafn)
    o = rng.normal(0, 1, (leafn, 3))
    o /= np.linalg.norm(o, axis=1, keepdims=True)
    L = P[w] + o * rng.uniform(.02, .16, (leafn, 1))
    N = unit_rows(unit_rows(L - (c - np.array([0, 0, 1.2]))) + rng.normal(0, .45, (leafn, 3)) + np.array([0, 0, .5]))
    return g.pack(), L, N


def unit_rows(a):
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)


def twig(seed, n=15, r=.20, size=(.045, .085), mat='leaf'):
    """Leaf cluster: local z = outwards."""
    g = Geo(seed)
    rng = g.rng
    C = np.column_stack([rng.normal(0, r * .55, (n, 2)), rng.uniform(-.04, .12, n)])
    for q in C[::3]:
        tube(g, [(0, 0, -.06), q], [.004, .002], 3, 'bark', caps=False)
    leaves(g, C, np.column_stack([rng.normal(0, .45, (n, 2)), np.ones(n)]), rng.uniform(*size, n) * (1.1 if mat == 'blossom' else 1.), mat, 'bloom' if mat == 'blossom' else 'oval')
    return g.pack()


# ---- walls, fences ---------------------------------------------------------------------------------
def drywall(g, a, b, h=.85, t=.42, z=None, size=.31, mat='stone', caps=True):
    """Dry stone wall from a to b (x, y), both faces, cap stones, moss."""
    rng = g.rng
    a, b = np.array([*a, 0.]), np.array([*b, 0.])
    d = b - a
    L = np.linalg.norm(d)
    u = d / L
    n = np.cross(u, Z)
    top = lambda x: h * (1 + .06 * noise(np.column_stack([x + a[0] * 3, x * 0 + a[1]]), .8, 5))
    for s in (1, -1):
        O = a + n * s * t / 2 if s > 0 else b + n * s * t / 2
        R = np.stack([u * s, Z, n * s], 1)
        out = [(0, -.2), (L, -.2), (L, h), (0, h)]
        fm = lambda P: np.column_stack([P[:, 0], P[:, 1], P[:, 2] - .08 * (P[:, 1] / h)])
        with g.at(O, R):
            backing(g, out, [], 'soot', -.03, fm, 2.)
            stones(g, cells(rng, seeds_rubble(rng, (0, -.2), (L, h), size), out, [], 1.6, .018), mat, (.0, .055), base=-.09, tilt=.10, rough=.010, fmap=fm, fine=False)
    for e, s in ((a, -1), (b, 1)):                                    # ends
        with g.at(e - n * t / 2 * s * -1 + 0 * u, np.stack([n * -s, Z, u * s], 1)):
            stones(g, cells(rng, seeds_rubble(rng, (0, -.2), (t, h), size), [(0, -.2), (t, -.2), (t - .06, h), (.06, h)], [], 1.6, .018), mat, (.0, .04), base=-.09, fine=False)
    if caps:
        x = 0.
        M = []
        while x < L - .05:
            w = min(rng.uniform(.28, .62), L - x + .05)
            q = a + u * (x + w / 2) + Z * (h + .045 + rng.uniform(-.01, .02))
            hh = rng.uniform(.08, .14)
            R = np.stack([u, np.cross(Z, u), Z], 1) @ rotz(rng.normal(0, 5)) @ rotx(rng.normal(0, 3)) @ roty(rng.normal(0, 2.5))
            rock(g, q, (w - .01, t * rng.uniform(.9, 1.15), hh), mat, R, r=.22, amp=.14, n=2)
            M += [q + Z * hh * .5 + rng.normal(0, .08, 3) * np.array([1, 1, 0]) for _ in range(2)]
            x += w
        M = np.array(M)
        blobs(g, M, np.tile(Z, (len(M), 1)), rng.gamma(2.2, .022, len(M)).clip(.015, .12), 'moss')


def fence(g, pts, h=.95):
    """Split-rail fence."""
    rng = g.rng
    pts = [np.array([*p, .05]) for p in pts]
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(b - a)
        n = max(1, int(round(L / 1.9)))
        for i in range(n + 1):
            q = a + (b - a) * i / n
            pole(g, q - Z * .15, q + Z * (h + rng.uniform(-.05, .12)) + rng.normal(0, .03, 3), .045, .038, 8, .015, 'pole', .3)
        sd = unit(np.cross(b - a, Z)) * .055
        for i in range(n):
            for z in (.35, .78):
                pole(g, a + (b - a) * (i - .06) / n + sd + Z * (z * h + rng.normal(0, .03)), a + (b - a) * (i + 1.06) / n + sd + Z * (z * h + rng.normal(0, .03)), .03, .024, 7, .02, 'pole', .4)


def planter(g, q, z0, z1, n=30):
    """Earth held by old boards on a boot: q = corners (x, y) in order, plants on top."""
    rng = g.rng
    q = [np.array([*p, 0.]) for p in q]
    c = sum(q) / len(q)
    for a, b in zip(q, q[1:] + q[:1]):
        u = unit(b - a)
        out = np.cross(u, Z)
        for k, zz in enumerate(np.linspace(z0, z1, max(2, int((z1 - z0) / .17) + 1))[:-1]):
            h = (z1 - z0) / max(1, int((z1 - z0) / .17))
            plank(g, a - u * .05 + Z * (zz + h / 2), b + u * .05 + Z * (zz + h / 2 + rng.normal(0, .008)), h - .012, .032, out, 'silver', .004, .3, .01, split=.02)
        plank(g, a + Z * (z0 - .1), a + Z * (z1 + rng.uniform(.03, .10)), .07, .07, out, 'silver', .006, .2, .01)
    top = [p * .985 + c * .015 + Z * (z1 - .05) for p in q]
    g.add(top + [c + Z * (z1 + .03)], np.array([(i, (i + 1) % len(q), len(q)) for i in range(len(q))]), 'soil', uv=np.zeros((len(q) + 1, 2)), smooth=True)
    w = rng.dirichlet(np.ones(len(q)), n)
    P = np.array([sum(wi * p for wi, p in zip(r, q)) for r in w]) * .9 + c * .1
    for i, p in enumerate(P):
        p = p + Z * (z1 - .02)
        t = i % 5
        if t < 2:
            blades(g, p, 12, .30, .05, 'grass', .005)
        elif t == 2:
            with g.at(p):
                cabbage(g, .11)
        elif t == 3:
            with g.at(p):
                weed(g)
        else:                                                         # white daisies on stalks
            blades(g, p, 9, .34, .06, 'leaf', .004)
            for _ in range(7):
                e = p + np.array([*rng.normal(0, .07, 2), rng.uniform(.22, .40)])
                tube(g, [p, (p + e) / 2 + rng.normal(0, .012, 3), e], .0024, 4, 'leaf', caps=False)
                leaves(g, np.tile(e, (7, 1)), np.tile([0, 0, 1.], (7, 1)) + rng.normal(0, .25, (7, 3)), rng.uniform(.018, .028, 7), 'blossom', 'long')


def giants():
    """What the village built on, under and against the kneeling machines. World coordinates, measured on heron.blend and ox.blend."""
    import village_house as H
    g = Geo(611)
    rng = g.rng
    # gardens on the two front boots
    planter(g, [(-19.02, 4.12), (-18.30, 3.52), (-17.72, 4.42), (-18.46, 5.02)], .60, 1.02, 26)
    planter(g, [(14.50, 14.45), (15.42, 14.40), (15.62, 15.95), (14.98, 15.98)], .74, 1.20, 34)
    pot(g, (-20.02, 4.02, 1.10), .13, 'clay', 'herb')
    pot(g, (19.98, 13.05, 1.42), .16, 'clay', 'bush')
    pot(g, (20.02, 12.55, 1.42), .11, 'clay', 'grass')
    # ladder to the Ox's knee, tied to a pin of the armour
    a, b = np.array([14.15, 12.55, .05]), np.array([16.02, 12.72, 6.75])
    z = unit(b - a)
    x = unit(np.cross(Z, z))
    with g.at(a, np.stack([x, np.cross(z, x), z], 1)):
        ladder(g, float(np.linalg.norm(b - a)), .44)
    # wood shed with its roof on the Heron's shin
    H.lean_to(g, -33.4, -10.30, 1.72, 5.0, 2.42, 1.55, rot=-90)
    # bread oven against the Heron's knee, its pipe goes up the thigh
    drywall(g, (-30.0, -11.12), (-27.55, -11.12), 1.45, 1.42, size=.27, mat='stone')
    box(g, (-28.8, -11.90, .92), (.62, .10, .52), 'soot', chamfer=.01)
    box(g, (-29.32, -11.99, .92), (.05, .50, .50), 'iron', R=rotz(-28), chamfer=.004)
    rock(g, (-28.8, -11.98, .60), (.95, .34, .10), 'quoin', r=.2, amp=.06)
    rock(g, (-28.8, -11.90, 1.26), (1.0, .22, .18), 'quoin', r=.2, amp=.06)
    zs = np.linspace(3.1, 10.9, 9)
    path = [(-28.9, -10.62, 1.35), (-28.9, -10.62, 2.2), (-28.9, -10.45, 2.62), (-28.92, -9.98, 2.95), (-28.94, -9.76, 3.35)] + [(-28.95 - .012 * (z - 3), -9.72 + .030 * max(0, z - 5.0), z) for z in zs[1:]]
    tube(g, spline(np.array(path), 5), .072, 14, 'zinc')
    for z in (4.4, 6.0, 7.6, 9.2, 10.5):                              # sleeves and straps
        y = -9.72 + .030 * max(0, z - 5.0)
        x0 = -28.95 - .012 * (z - 3)
        tube(g, [(x0, y, z - .05), (x0, y, z + .05)], .080, 14, 'zinc')
        t = np.radians(np.linspace(-180, 0, 13))
        tube(g, np.concatenate([[(x0 - .085, y + .34, z)], np.column_stack([x0 + .085 * np.cos(t), y + .085 * np.sin(t), np.full(13, z)]), [(x0 + .085, y + .34, z)]]), .010, 6, 'iron')
    y = -9.72 + .030 * 5.9
    for q in range(3):
        t = q * 2.1
        tube(g, [(-29.045 + .06 * math.cos(t), y + .06 * math.sin(t), 10.88), (-29.045 + .06 * math.cos(t), y + .06 * math.sin(t), 11.06)], .006, 5, 'iron')
    lathe(g, [(0, .16), (.09, .02), (.10, 0)], 'zinc', 16, (-29.045, y, 11.05))
    # low walls that end on a shin or a boot
    drywall(g, (21.15, 14.75), (27.8, 16.6), .85, size=.30)
    drywall(g, (-22.5, 2.6), (-27.6, 4.6), .80, size=.30, mat='stone_dark')
    # planks and steps
    for i in range(3):
        rock(g, (-17.35 + .30 * i, 3.05 - .16 * i, .30 - .10 * i), (.40, .95, .34 - .1 * i), 'quoin', R=rotz(-24), r=.16, amp=.06)
    # moss and grass where earth has come up round the steel
    ring = [(-21.9, 1.75), (-20.3, 2.0), (-22.0, 3.4), (-20.6, 4.35), (-19.2, 5.25), (-17.6, 6.1), (14.6, 13.0), (13.6, 14.3), (14.4, 16.3), (17.4, 16.2), (20.6, 14.4), (20.9, 12.6), (18.4, 11.3), (16.0, 12.5), (18.1, -2.3), (18.1, 2.4)]
    for px, py in ring:
        n = 26
        P = np.column_stack([px + rng.normal(0, .42, n), py + rng.normal(0, .30, n), np.full(n, .13)])
        blobs(g, P, np.tile(Z, (n, 1)), rng.gamma(2.4, .035, n).clip(.03, .20), 'moss')
    return g.pack()


PROPS = dict(bench=bench, barrel=barrel, ladder=ladder, cart=cart, trough=trough, well=well, henhouse=henhouse, tools=tools, hive=hive, logs=logpile, block=block_axe, table=table,
             crate=crate, beans=beans, cabbage=cabbage, weed=weed, swing=swing, bucket=bucket, flower_box=flower_box, yard_line=yard_line, hen_a=lambda g: hen(g, 'white'), hen_b=lambda g: hen(g, 'hen_b'), hen_c=lambda g: hen(g, 'hen_b', 1.),
             pot_a=lambda g: pot(g, (0, 0, 0), .16, 'clay', 'bush'), pot_b=lambda g: pot(g, (0, 0, 0), .12, 'clay', 'herb'), pot_c=lambda g: pot(g, (0, 0, 0), .2, 'clay', 'grass'),
             barrel_lid=lambda g: barrel(g, .8, .27, True), logs_long=lambda g: logpile(g, 4.2, 1.5))


def make(name):
    g = Geo(sum(map(ord, name)) * 7 + len(name))
    PROPS[name](g)
    return g.pack()


def tuft(seed, n=16, L=.24, mat='grass', spread=.05):
    g = Geo(seed)
    blades(g, (0, 0, -.01), n, L, spread, mat, .0042)
    return g.pack()
