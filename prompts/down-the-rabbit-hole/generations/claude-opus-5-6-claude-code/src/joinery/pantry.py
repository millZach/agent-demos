import math
import numpy as np
from mathutils import Vector, Matrix
import jlib as J
from jlib import Asset, board, sweep, lathe, fret, fielded, bez, arc, ogee
from parts import *

rot = lambda d, ax='Z': Matrix.Rotation(math.radians(d), 3, ax)
U = J.R


def tilt(p, deg, dz=0, dx=0): p.xf = Matrix.Translation((dx, 0, dz)) @ Matrix.Rotation(math.radians(deg), 4, 'Y')


def bracket_outline(d, h, kind=0):
    """side view: u = distance out from the wall, w = down from the shelf (negative)"""
    if kind == 0: return [(0, 0), (d, 0), (d, -.018)] + bez((d, -.018), (d * .8, -.03), (d * .62, -.02), (d * .55, -h * .36), 8)[1:] + bez((d * .55, -h * .36), (d * .5, -h * .62), (d * .30, -h * .52), (d * .24, -h * .74), 8)[1:] + bez((d * .24, -h * .74), (d * .2, -h * .92), (d * .1, -h * .96), (0, -h), 6)[1:]
    if kind == 1: return [(0, 0), (d, 0), (d, -.022), (.022, -h), (0, -h)]
    return [(0, 0), (d, 0), (d, -.02)] + [(.02 + (d - .02) * (1 - math.sin(a * math.pi / 20)), -.02 - (h - .035) * (1 - math.cos(a * math.pi / 20))) for a in range(1, 11)] + [(.02, -h), (0, -h)]


def bracket(p, x, z, d, h, t, mat, kind=0, y=0):
    # plate in the YZ plane, visible from both sides
    fret(p, bracket_outline(d, h, kind), t, mat, [], (x - t / 2, y, z), U=(0, -1, 0), W=(0, 0, 1), grain='w', bv=.002, grid=.04)


def scallop(x0, x1, z, dep, n, up=False):
    """lower edge cut in a run of ogee scallops"""
    w = (x1 - x0) / n; o = []
    for i in range(n):
        a = x0 + i * w
        for k in range(12): t = k / 12; o.append((a + w * t, z - dep * (abs(math.sin(math.pi * t)) ** .7)))
    return o + [(x1, z)]


def shelf_a():
    A = Asset('pan_shelf_a'); p = A.body; w = 1.0
    for x, t in ((-.31, .4), (.33, -.7)): tilt(p, t); board(p, x - .032, x + .032, -.022, -.001, .0, 1.05, 'z', 'pine2', .002, wob=.0012)
    for z, t, sg, d, mat, bk in ((.115, .9, .003, .24, 'pine', 0), (.49, -.6, .005, .25, 'pine', 0), (.865, .5, .003, .22, 'pine', 0)):
        tilt(p, t); board(p, -.5 + U.uniform(0, .012), .5 - U.uniform(0, .012), -d - .003, -.0225, z, z + .024, 'x', mat, .0025, sag=sg, wob=.0012, step=.07)
        for x in (-.31, .33):
            bracket(p, x, z - .001, d * .82, min(.18, z), .024, 'pine2', bk, -.022)
            for q in (-.05, -.15): nail(p, x + U.uniform(-.004, .004), q, z + .0235 - sg * (1 - (2 * (x + .5) - 1) ** 2), axis=(0, 0, 1))
        for x in (-.31, .33): nail(p, x, -.022, z - .1 if z > .2 else z + .06)
        ztop = z + .024 - sg
        nx = (.865 if z > .4 else .49) if z < .8 else 1.25
        A.shelf(ztop, -.47, .47, -d + .01, -.03, nx - ztop - .013 if z < .8 else .30, t)
        if z < .8: A.shelves[-1]['blocked'] = [dict(x0=x - .018, x1=x + .018, clear_h=round(nx - ztop - .19, 3), note='bracket of the shelf above') for x in (-.31, .33)]
    p.xf = None; A.note = 'z is at x=0, height at x is z + slope*x. three bare pine planks on scroll brackets, up to 0.9 deg out of level'
    return A


def shelf_b():
    A = Asset('pan_shelf_b'); p = A.body; w = 1.2
    tilt(p, -.35); back(p, -.585, .585, .03, .93, -.013, .013, 'cream', 8)
    side = [(0, 0), (.10, 0)] + bez((.10, .0), (.14, .06), (.235, .05), (.24, .14), 8)[1:] + [(.24, .20)] + bez((.24, .20), (.24, .30), (.15, .30), (.15, .40), 8)[1:] + bez((.15, .40), (.15, .48), (.23, .50), (.23, .58), 8)[1:] + [(.23, .63)] + bez((.23, .63), (.22, .76), (.12, .74), (.10, .86), 8)[1:] + bez((.10, .86), (.08, .93), (.04, .95), (0, .95), 6)[1:]
    for s in (-1, 1): fret(p, side, .02, 'cream', [], (s * .59 - .01, 0, 0), U=(0, -1, 0), W=(0, 0, 1), grain='w', bv=.002, grid=.05)
    for z, d, nx in ((.145, .235, .585), (.585, .225, .95)):
        board(p, -.5795, .5795, -d, -.0135, z, z + .021, 'x', 'cream', .002, sag=.003, wob=.0008, step=.08)
        front(p, -.579, .579, -d, z, [(0, 0), (.006, 0)] + arc(.006, .0105, .0105, -90, 90, 8) + [(0, .021)], 'cream')
        A.shelf(z + .0185, -.56, .56, -d + .005, -.018, .415 if z < .5 else .30, -.35)
        if z < .5: A.shelves[-1]['blocked'] = [dict(x0=x - .016, x1=x + .016, clear_h=.31, note='bracket of the shelf above') for x in (-.30, .30)]
        for s in (-1, 1): bracket(p, s * .30, z - .0005, .15, .10, .02, 'cream', 0, -.0135)
    board(p, -.5795, .5795, -.030, -.0135, .895, .925, 'x', 'cream', .002)
    p.xf = None; A.note = 'boarded cream shelf with shaped ends, two tiers'
    return A


def shelf_c():
    A = Asset('pan_shelf_c'); p = A.body; w = .8
    tilt(p, .6)
    for s in (-1, 1):
        sd = [(0, 0), (.20, 0), (.24, .03), (.245, .16)] + bez((.245, .16), (.24, .3), (.18, .3), (.18, .42), 7)[1:] + [(.22, .50), (.225, .58)] + bez((.225, .58), (.21, .72), (.15, .72), (.15, .82), 7)[1:] + [(.19, .90), (.19, .98)] + bez((.19, .98), (.18, 1.12), (.06, 1.08), (.05, 1.2), 8)[1:] + [(0, 1.2)]
        fret(p, sd, .019, 'blue', [], (s * .39 - .0095, 0, 0), U=(0, -1, 0), W=(0, 0, 1), grain='w', bv=.002, grid=.05)
    Z = [(.115, .235), (.515, .215), (.915, .18)]
    for i, (z, d) in enumerate(Z):
        board(p, -.3802, .3802, -d, -.004, z, z + .019, 'x', 'blue', .002, sag=.002, wob=.0008, step=.08)
        o = [(-.38, z + .0)] + scallop(-.38, .38, z - .014, .022, 5)[0:] + [(.38, z + .0)]
        fret(p, o[::-1], .012, 'blue', [], (0, -d + .004, 0), bv=.0015, grid=.012)
        # guard rail and turned spindles
        board(p, -.3802, .3802, -d + .006, -d + .018, z + .066, z + .078, 'x', 'blue', .003)
        for k in range(9):
            x = -.34 + .085 * k; lathe(p, [(0, 0), (.004, 0), (.0045, .008), (.0028, .012), (.0055, .024), (.0028, .036), (.004, .047), (0, .047)], 'blue', (x, -d + .012, z + .019), seg=9, e=.0004)
        A.shelf(z + .017, -.37, .37, -d + .022, -.006, .340 if i < 2 else .28, .6)
    board(p, -.3802, .3802, -.016, -.001, 1.10, 1.17, 'x', 'blue', .002); board(p, -.3802, .3802, -.016, -.001, .02, .08, 'x', 'blue', .002)
    p.xf = None; A.note = 'grey-blue hanging shelf with scalloped edges and a 6 cm guard rail in front of each tier; open back'
    return A


def cupcase(A, w, d, h, mat, imat, shelves, mid=True, foot=.045):
    """carcase with face frame, plank back, cornice and plinth. returns opening x0,x1,z0,z1 and front y"""
    p = A.body; t = .019; fy = -d
    for s in (-1, 1):
        a, b = sorted((s * w / 2, s * (w / 2 - t))); board(p, a, b, fy + .021, -.001, 0, h - .02, 'z', mat, .0016, wob=.0005, step=.12)
    back(p, -w / 2 + t, w / 2 - t, foot - .01, h - .025, -.012, .011, imat, 6)
    board(p, -w / 2 + t + .0003, w / 2 - t - .0003, fy + .0215, -.0125, foot, foot + .018, 'x', imat, .001, step=.10)
    fo = .052; z1 = h - .105
    board(p, -w / 2, -w / 2 + fo, fy, fy + .0208, 0, h - .02, 'z', mat, .0018, wob=.0006, step=.03); board(p, w / 2 - fo, w / 2, fy, fy + .0208, 0, h - .02, 'z', mat, .0018, wob=.0006, step=.03)
    board(p, -w / 2 + fo + .0003, w / 2 - fo - .0003, fy + .0004, fy + .0208, z1, h - .02, 'x', mat, .0008)
    o = [(-w / 2 + fo, foot + .02), (-w / 2 + fo, .0)] + bez((-w / 2 + fo, 0), (-w / 2 + fo + .02, .03), (-w / 2 + fo + .05, .028), (-w / 2 + fo + .09, .028), 6)[1:]
    o = o + [(-a, b) for a, b in o[::-1]]
    fret(p, o, .0202, mat, [], (0, fy + .0006, 0), bv=.0015, grid=.015)
    for x in (-w / 2 + fo * .5, w / 2 - fo * .5):
        for z in (h - .06, h - .085, foot): pegdot(p, x + U.uniform(-.004, .004), fy, z, .0035, mat)
    board(p, -w / 2 - .004, w / 2 + .004, fy - .004, -.0005, h - .02, h, 'x', mat, .002, wob=.0006, step=.12)
    three(p, w, d, h - .064, cornice_prof(.028, .0435, 2), mat)
    for z in shelves: board(p, -w / 2 + t + .0003, w / 2 - t - .0003, fy + .045, -.0125, z, z + .016, 'x', imat, .0014, sag=.0015, step=.08)
    A.shelf(h, -w / 2 + .01, w / 2 - .01, fy + .01, -.01, .30)
    return -w / 2 + fo, w / 2 - fo, foot + .02, z1, fy


def pdoor(A, suf, hx, sgn, w, z0, z1, y, mat, imat, rails, ang=0, note='', st=('ogee', .011, .008), knob_z=None, lock=True, knobm='knob', hing='strap'):
    """panelled door, origin on the hinge line. sgn=1: hinge at left, door runs +x"""
    d = A.part(suf, (hx, y, z0), rot(ang), 'z', note); h = z1 - z0; t = .021
    x0, x1 = (0.0015, w - .0012) if sgn > 0 else (-w + .0012, -.0015)
    frame(d, x0, x1, .0018, h - .0018, 0, t, .062, [(.0018, .085)] + rails(h) + [(h - .066, h - .0018)], mat, mat, st, wob=.0004)
    # inside face of the panels is flat, paler and unpolished
    board(d, x0 + .058, x1 - .058, t - .008, t - .003, .07, h - .055, 'z', imat, .0005, step=.12)
    kx = x1 - .031 if sgn > 0 else x0 + .031; kz = knob_z or h * .52
    knob(d, kx, 0, kz, .0145, knobm, 0)
    if lock: escutcheon(d, kx, 0, kz - .062, 'iron', 1, .85)
    for z in (h * .16, h * .85):
        if hing == 'strap': straphinge(d, .0 if sgn > 0 else 0, 0, z, w * .36, 'iron', sgn, .024)
        else: butt(d, 0, -.002, z, .055, 'iron')
    return d


def cupboard_a():
    A = Asset('pan_cupboard_a'); w, d, h = .844, .30, 1.0
    x0, x1, z0, z1, y = cupcase(A, w, d, h, 'sage', 'pine2', [.42])
    m = (x0 + x1) / 2
    r = lambda h: [(h * .50, h * .50 + .062)]
    a = pdoor(A, 'door_l', x0, 1, m - x0 - .0005, z0, z1, y - .0015, 'sage', 'pine', r, 0, 'hinge left, opens toward the viewer with negative z rotation', hing='butt', knob_z=.40)
    b = pdoor(A, 'door_r', x1, -1, x1 - m - .0005, z0, z1, y - .0015, 'sage', 'pine', r, .8, 'hinge right, opens with positive z rotation', lock=False, hing='butt', knob_z=.41)
    board(a, m - x0 - .006, m - x0 + .006, -.004, .0, .003, z1 - z0 - .003, 'z', 'sage', .0025)
    A.note = 'sage, two doors closed'; return A


def cupboard_b():
    A = Asset('pan_cupboard_b'); w, d, h = .744, .30, 1.0
    Z = [.335, .635]; x0, x1, z0, z1, y = cupcase(A, w, d, h, 'cream', 'pine', Z)
    p = A.body
    for z in Z:
        for s in (-1, 1): a, b = sorted((s * (w / 2 - .0195), s * (w / 2 - .036))); board(p, a, b, y + .05, -.02, z - .018, z - .0004, 'y', 'pine2', .001)
    tops = [.063] + [z + .0145 for z in Z]
    for i, z in enumerate(tops): A.shelf(z, x0 + .008, x1 - .008, y + (.05 if i else .03), -.018, (Z[i] if i < 2 else .90) - z - .012)
    r = lambda h: [(h * .46, h * .46 + .062)]
    D = pdoor(A, 'door_r', x1, -1, x1 - x0 - .001, z0, z1, y - .0015, 'cream', 'cream', r, 106, 'hinge right, modelled standing open 106 deg; rotation z=0 is shut', knob_z=.42, hing='butt')
    # latch keeper on the frame, turn button
    fret(p, [(-.007, -.022), (.007, -.022), (.008, 0), (.007, .022), (-.007, .022), (-.008, 0)], .007, 'pine2', [], (x0 - .013, y - .0072, z0 + .42), bv=.0015, grid=0); lathe(p, [(0, 0), (.0035, 0), (.003, .0015), (0, .002)], 'iron', (x0 - .013, y - .0072, z0 + .42), FRONT, 8, e=.0003)
    A.note = 'cream, single door standing open to the right, finished pine inside with three shelf levels'; return A


def dresser():
    A = Asset('pan_dresser'); p = A.body; w, h = 1.2, 1.2
    side = [(0, 0), (.20, 0), (.20, .03)] + bez((.20, .03), (.20, .10), (.155, .10), (.155, .17), 7)[1:] + [(.155, 1.09), (.20, 1.12), (.20, 1.14), (0, 1.14)]
    for s in (-1, 1): fret(p, side, .022, 'blue', [], (s * .574 - .011, 0, 0), U=(0, -1, 0), W=(0, 0, 1), grain='w', bv=.002, grid=.06)
    back(p, -.5625, .5625, .0, 1.13, -.012, .011, 'blue', 9)
    Z = [.036, .40, .755]
    for i, z in enumerate(Z):
        d = .195 if i == 0 else .152; x = .5628
        # plate groove: the shelf is three strips with a sunk strip between
        board(p, -x, x, -d, -.062, z, z + .02, 'x', 'blue', .0014, sag=.0015, step=.08, bid=None); board(p, -x, x, -.0615, -.0535, z, z + .013, 'x', 'blue', .0006, sag=.0015); board(p, -x, x, -.053, -.0125, z, z + .02, 'x', 'blue', .0014, sag=.0015, step=.08)
        front(p, -x, x, -d, z + .001, [(0, 0), (.004, 0)] + arc(.004, .009, .009, -90, 90, 8) + [(0, .018)], 'blue')
        A.shelf(z + .0185, -.55, .55, -d + (.028 if i else .004), -.016, ([.40, .755, 1.06][i]) - z - .025)
        if i:
            board(p, -x, x, -d + .012, -d + .024, z + .10, z + .116, 'x', 'blue', .003)   # plate bar
            for k in range(8):
                hx = -.49 + k * .14; c = [(hx, -d + .012, z + .001), (hx, -d + .012, z - .014)] + [(hx, -d + .012 - .010 * math.sin(a), z - .024 - .010 * math.cos(a) + .010) for a in ()]
                tube(p, [(hx, -d + .02, z), (hx, -d + .02, z - .012)] + [(hx, -d + .02 - .011 + .011 * math.cos(t), z - .012 - .013 * math.sin(t)) for t in np.linspace(.3, 3.5, 9)], .0016, 'brass', 6)
    fr = [(-.5628, 1.13), (-.5628, 1.02)] + bez((-.5628, 1.02), (-.52, 1.09), (-.45, 1.045), (-.38, 1.075), 8)[1:] + scallop(-.38, .38, 1.075, -.014, 6)[1:-1] + [(.38, 1.075)] + bez((.38, 1.075), (.45, 1.045), (.52, 1.09), (.5628, 1.02), 8)[1:] + [(.5628, 1.13)]
    fret(p, fr[::-1], .016, 'blue', [], (0, -.155, 0), bv=.0016, grid=.02)
    board(p, -.585, .585, -.17, -.0005, 1.1405, 1.16, 'x', 'blue', .002); three(p, 1.156, .171, 1.135, cornice_prof(.022, .06, 0), 'blue'); board(p, -.60, .60, -.195, -.0005, 1.1805, 1.196, 'x', 'blue', .002, step=.12)
    A.shelf(1.196, -.57, .57, -.17, -.01, .3)
    A.note = 'grey-blue plate rack, plate groove at y=-0.057, plate bar 0.1 above the two upper shelves, eight brass hooks under each'; return A


def drawers():
    A = Asset('pan_drawers'); p = A.body; w, d, h = .9, .24, .6; t = .016
    for s in (-1, 1): a, b = sorted((s * w / 2, s * (w / 2 - t))); board(p, a, b, -d, -.001, .03, h - .018, 'z', 'pine', .0018, wob=.0004)
    board(p, -w / 2 - .006, w / 2 + .006, -d - .008, -.0005, h - .018, h, 'x', 'pine', .0025, wob=.0005, step=.12)
    three(p, w, d, h - .042, cornice_prof(.016, .0238, 2), 'pine')
    board(p, -w / 2 + t, w / 2 - t, -.008, -.001, .03, h - .02, 'x', 'pine2', .001)
    three(p, w, d, 0, base_prof(.013, .05), 'pine')
    nx, nz = 6, 5; X0, X1, Z0, Z1 = -w / 2 + t, w / 2 - t, .052, h - .042; g = .009; cw = (X1 - X0 + g) / nx; ch = (Z1 - Z0 + g) / nz
    board(p, X0, X1, -d + .001, -.009, .034, Z0 + .0005, 'x', 'pine2', .001); board(p, X0, X1, -d + .001, -d + .02, Z1 - .001, h - .019, 'x', 'pine', .001)
    for i in range(1, nx): board(p, X0 + i * cw - g, X0 + i * cw, -d + .0012, -.009, Z0, Z1, 'z', 'pine2', .001)
    for j in range(1, nz):
        for i in range(nx): board(p, X0 + i * cw + .0002, X0 + (i + 1) * cw - g - .0002, -d + .0018, -.009, Z0 + j * ch - g, Z0 + j * ch, 'x', 'pine2', .001)
    k = 0
    for j in range(nz):
        for i in range(nx):
            if j == 0 and i % 2: continue
            a = X0 + i * cw; b = a + (2 * cw if j == 0 else cw) - g; z0 = Z0 + j * ch; z1 = z0 + ch - g
            q = A.part('drawer_%02d' % k, ((a + b) / 2, -d + U.uniform(-.0035, .001) - (.028 if k == 13 else 0), z0), rot(U.uniform(-.25, .25)), '-y', 'slides out to 0.16'); W = (b - a) / 2 - .0013; H = z1 - z0 - .0022; k += 1
            m = 'pine' if U.random() < .75 else 'pine2'
            board(q, -W, W, 0, .012, .0008, H, 'x', m, .0018)
            for s in (-1, 1): x0_, x1_ = sorted((s * (W - .002), s * (W - .009))); board(q, x0_, x1_, .0122, .19, .002, H - .008, 'y', 'pine2', .0008)
            board(q, -W + .009, W - .009, .0122, .19, .003, .008, 'x', 'pine2', .0006); board(q, -W + .009, W - .009, .183, .19, .008, H - .008, 'x', 'pine2', .0006)
            knob(q, U.uniform(-.0015, .0015), 0, H * .33, .0095 if j else .0115, 'knob' if U.random() < .85 else 'bone', 1, 14)
            if U.random() < .93:
                lw = .036 if j else .05; lz = H * .73; a_ = math.radians(U.uniform(-1.6, 1.6)); u = (math.cos(a_), 0, math.sin(a_)); v = (-math.sin(a_), 0, math.cos(a_))
                o = [(-lw + c, -.0105) for c in (.003,)] + [(lw - .003, -.0105), (lw, -.0075), (lw, .0075), (lw - .003, .0105), (-lw + .003, .0105), (-lw, .0075), (-lw, -.0075)]
                q.xf = Matrix.Translation((U.uniform(-.001, .001), 0, lz)) @ Matrix.Rotation(a_, 4, 'Y'); lh = lw * 75 / 256; r_, c_ = divmod((k * 7 + 3) % 32, 4); q.add([(-lw, -.0004, -lh), (lw, -.0004, -lh), (lw, -.0004, lh), (-lw, -.0004, lh)], [FRONT] * 4, [(0, 1, 2, 3)], [(c_ / 4, 1 - (r_ + 1) / 8), ((c_ + 1) / 4, 1 - (r_ + 1) / 8), ((c_ + 1) / 4, 1 - r_ / 8), (c_ / 4, 1 - r_ / 8)], [(0, 2 * lw, 0, 2 * lh), (2 * lw, 0, 0, 2 * lh), (2 * lw, 0, 2 * lh, 0), (0, 2 * lw, 2 * lh, 0)], 'label'); q.xf = None
    A.shelf(h, -.43, .43, -d + .01, -.01, .3); A.note = '27 drawers with labels, one standing out a little'; return A


def safe():
    A = Asset('pan_safe'); w, d, h = .676, .33, .85; p = A.body
    for sx in (-1, 1):
        for sy in (0, 1):
            a, b = sorted((sx * w / 2, sx * (w / 2 - .038))); y = -d if sy == 0 else -.039; board(p, a, b, y, y + .038, 0, h - .02, 'z', 'cream', .002, wob=.0005)
        # side frames with pierced tin
        a, b = sorted((sx * (w / 2 - .002), sx * (w / 2 - .024)))
        for z0, z1 in ((.06, .12), (h - .085, h - .02)): board(p, a, b, -d + .0385, -.0395, z0, z1, 'y', 'cream', .0012)
        x = sx * (w / 2 - .012); tinpanel(p, .285, h - .205, (x, -d + .0375 if sx > 0 else -.0375, .12), (0, sx, 0), sx)
    back(p, -w / 2 + .039, w / 2 - .039, .06, h - .02, -.02, .015, 'pine2', 4)
    board(p, -w / 2 + .0385, w / 2 - .0385, -d + .002, -d + .03, .06, .105, 'x', 'cream', .0012); board(p, -w / 2 + .0385, w / 2 - .0385, -d + .002, -d + .03, h - .07, h - .02, 'x', 'cream', .0012)
    board(p, -w / 2 - .012, w / 2 + .012, -d - .014, -.0005, h - .02, h, 'x', 'cream', .003, wob=.0008, step=.12)
    for z in (.09, .44): board(p, -w / 2 + .03, w / 2 - .03, -d + .035, -.021, z, z + .015, 'x', 'pine2', .001)
    x0 = -w / 2 + .038; x1 = w / 2 - .038; z0 = .105; z1 = h - .07; H = z1 - z0; W = x1 - x0
    q = A.part('door', (x0, -d - .001, z0), rot(-1.2), 'z', 'hinge left, opens with negative z rotation')
    frame(q, .0015, W - .0015, .0015, H - .0015, 0, .02, .05, [(.0015, .055), (H - .055, H - .0015)], 'cream', None, pan=None, wob=.0004)
    tinpanel(q, W - .10 + .012, H - .11 + .012, (.05 - .006, .009, .055 - .006), (1, 0, 0), 1, star=True)
    sweep(q, loop(.05, W - .05, .055, H - .055, 0), stick('plain', .006, .0085), 'cream', FRONT, closed=True, caps=False)
    knob(q, W - .025, 0, H * .5, .013, 'knob', 0); escutcheon(q, W - .025, 0, H * .5 - .055, 'iron', 1, .8)
    for z in (.10, H - .10): butt(q, 0, -.002, z, .05, 'iron')
    A.shelf(h, -.34, .34, -d + .005, -.01, .3); A.note = 'cream meat safe, pierced tin door and sides; shelves inside at 0.105 and 0.455 (not visible when shut)'; return A


def tinpanel(p, w, h, O, Ud, sgn, star=False):
    """tin sheet punched with real holes in a star pattern"""
    holes = []; pts = []
    c = (w / 2, h * .5); R1 = min(w, h) * .40
    def add(x, z, r=.0028):
        if .014 < x < w - .014 and .014 < z < h - .014 and all((x - a) ** 2 + (z - b) ** 2 > (r + s + .0012) ** 2 for a, b, s in pts): pts.append((x, z, r))
    cs = [c] if not star else [(w / 2, h * .73), (w / 2, h * .27)]; R1 = min(w, h * .5 if star else h) * .42
    for cx, cz in cs:
        add(cx, cz, .004)
        for k in range(8):
            a = k * math.pi / 4
            for r in np.arange(.22, 1.0, .13 if star else .15):
                add(cx + R1 * r * math.cos(a), cz + R1 * r * math.sin(a), .0032)
                for s in (-1, 1): b = a + s * (1 - r) * .52; add(cx + R1 * r * math.cos(b), cz + R1 * r * math.sin(b))
        n = 40 if star else 34
        for k in range(n): add(cx + R1 * 1.12 * math.cos(k * 6.2832 / n), cz + R1 * 1.12 * math.sin(k * 6.2832 / n), .0025)
    for k in range(int(w / .014)): add(.018 + k * .014, .018); add(.018 + k * .014, h - .018)
    for k in range(int(h / .014)): add(.018, .018 + k * .014); add(w - .018, .018 + k * .014)
    for x, z, r in pts: holes.append([(x + r * math.cos(t * 1.0472 + .3), z + r * math.sin(t * 1.0472 + .3)) for t in range(6)])
    f = Vector(Ud).cross(Vector((0, 0, 1)))
    fret(p, [(0, 0), (w, 0), (w, h), (0, h)], .0006, 'tin', holes, O, U=Ud, W=(0, 0, 1), bv=.0002, grid=.05, ang=70)


def pegrail():
    A = Asset('pan_pegrail'); p = A.body
    P = [(-.0, .0), (.012, 0)] ; h = .095
    board(p, -.6, .6, -.02, -.0005, .0, h, 'x', 'sage', .002, wob=.0006, step=.025)
    front(p, -.6, .6, -.02, h - .012, [(0, 0), (.001, 0)] + arc(.001, .005, .005, -90, 90, 6) + [(0, .010)], 'sage'); front(p, -.6, .6, -.02, .002, [(0, 0), (.001, 0)] + arc(.001, .005, .005, -90, 90, 6) + [(0, .010)], 'sage')
    for i in range(6):
        x = -.5 + .2 * i; a = Vector((U.uniform(-.03, .03), -1, .16 + U.uniform(-.03, .03)))
        lathe(p, [(0, 0), (.0105, 0), (.0105, .004), (.0065, .008), (.0060, .020), (.0075, .036), (.0068, .050), (.0072, .056), (.0125, .064), (.0145, .070), (.0135, .077), (.007, .082), (0, .083)], 'knob', (x, -.0195, .046), a, 16, e=.0006)
    for x in (-.40, .0, .40): nail(p, x, -.02, .047 + U.uniform(-.01, .01), .004)
    A.note = 'six turned pegs at x=-0.5..0.5 step 0.2, peg shank z 0.052, from y=-0.03 to y=-0.085'; return A


ALL = dict(pan_shelf_a=shelf_a, pan_shelf_b=shelf_b, pan_shelf_c=shelf_c, pan_dresser=dresser, pan_cupboard_a=cupboard_a, pan_cupboard_b=cupboard_b, pan_drawers=drawers, pan_safe=safe, pan_pegrail=pegrail)
