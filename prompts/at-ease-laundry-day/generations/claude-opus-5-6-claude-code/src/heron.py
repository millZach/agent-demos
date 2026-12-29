"""HERON: walker for At Ease, episode 1, kneeling. Old cream-white to pale grey, slim, long-fingered, one round eye.

    import heron
    K = heron.build()                 # everything in collection HER, posed at rest
    heron.pose(K, 'catch')            # 'rest', 'catch' (0:23), 'pin' (0:41), 'place' (0:46.4)
    heron.iris(K, .6)                 # 0 = nearly shut, 1 = fully open
    heron.head(K, yaw, nod)           # degrees from rest, yaw + = to its left, nod + = down. Every named pose sets its own look
    heron.head(K, **heron.look(K, (x, y, z)))   # aims the lens at a place
    heron.gun(K, lift, swing)         # degrees; lift .35 = a hand's width at the muzzle
    A = heron.reach(K, tip, az, pitch)   # joint angles for any place of the index pad; heron.pose(K, A)

After loading heron.blend (or appending collection HER): K = heron.load() gives the same handle.
Anchors (empties): HER_index_tip (where the sock lies, Z = out of the pad, X = along the finger), HER_muzzle,
HER_pot (mint), HER_pulley_a (y -0.6), HER_pulley_b (y +0.6).
scene['wet'] = 0..1 darkens and wets every Heron material (default 0 = dry).

    blender -b -P heron.py -- /work/atease/heron/heron.blend
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                       # noqa: E402
import numpy as np                                               # noqa: E402
from mathutils import Matrix                                     # noqa: E402

import kit                                                       # noqa: E402
from kit import V, euler, frame, unit                            # noqa: E402
import heron_mat                                                 # noqa: E402,F401
from heron_kit import (Dome, Form, HKit, X, Y, Z, at, bones, cheeks, core, fr, hatch, hose, hub, lug,   # noqa: E402
                       octa, pin, plate, rail, ram, rivets, rungs, slew, solid)

MID = -6.                                                        # the machine's own middle plane, y

# ---- fixed places (SPEC.md version 2: kneeling) --------------------------------------------------
GZ = 9.                                                          # height of the gun line
SL, EL, MUZ = V(-28, 0, 22), V(-27.4, 0, GZ), V(-12, 0, GZ)
SR, UP, FO = V(-28, -12, 22), 13.5, 13.0
EYE, NECKT, HEADP = V(-26, -6, 26.2), V(-29.3, -6, 24.20), V(-29.3, -6, 24.82)
TIP_CATCH, TIP_PIN, TIP_PLACE = V(-18, -26, 12.8), V(-3, -.9, 9.6), V(-2.52, -.80, 9.025)
TOWER = dict(c=V(-22, -22, 8.6), r=3.4)                          # what the resting hand is shaped for
#         hip                    knee                  ankle                  foot direction    toe direction
LEGS = {
    'L': (V(-31.0, -4.55, 14.7), V(-20.5, 3.0, 10.5), V(-20.45, 3.04, 1.30), V(.821, .571, 0), V(.821, .571, 0)),
    'R': (V(-31.0, -7.45, 14.7), V(-28.2, -9.0, 1.6), V(-37.35, -9.3, 2.15), V(-.25, 0, -.97), V(1, .03, 0)),
}
BALL = V(1.9, 0, -.85)                                           # toe hinge in the foot's own coordinates

# ---- right hand at rest -----------------------------------------------------------------------
AZ = math.radians(-60)
HF = V(math.cos(AZ), math.sin(AZ), 0)                            # where the hand points
HS = np.cross(Z, HF)                                             # thumb side
CARP = V(-21.72, -21.64, 9.42)                                   # middle of the finger-root axle
WRIST = CARP - HF * 1.80 + Z * .40
HAND = np.stack([HF, HS, Z], 1)
META = 2.4
#        name      side  splay  lengths            rest angles (1, 2, 3; degrees below the hand, down = +)  half widths
FINGERS = {
    'index':  (1.05, 0, (2.0, 1.5, 1.3), (42, 86, 106), (.300, .268, .238)),
    'middle': (.35, -2, (2.15, 1.6, 1.3), (40, 82, 101), (.298, .264, .234)),
    'ring':   (-.35, -5, (2.05, 1.5, 1.3), (43, 87, 108), (.292, .258, .230)),
    'little': (-1.05, -10, (1.75, 1.25, 1.15), (40, 80, 97), (.280, .246, .222)),
}
THUMB = ((1.55, 1.25), (24, 66), (.285, .245))
NOSE, SHOW = .20, .43                                            # rubber: length of the egg-shaped end, visible length
ELBOW_PHI = float(os.environ.get('HER_PHI', -24))                # swings the right elbow about shoulder-wrist


def elbow_r():
    d = WRIST - SR
    L = np.linalg.norm(d)
    d = d / L
    ca = (UP ** 2 + L ** 2 - FO ** 2) / (2 * UP * L)
    e = unit(np.cross(d, Z))                                     # 0 = back and sideways, 90 = up
    g = np.cross(e, d)
    p = math.radians(ELBOW_PHI)
    return SR + d * UP * ca + (e * math.cos(p) + g * math.sin(p)) * UP * math.sqrt(1 - ca ** 2)


ER = elbow_r()


# ================================================================================================
# joints
# ================================================================================================
def make_joints(K):
    J = K.joint
    J('body', (-31, MID, 14.7), Z)
    J('waist', (-30.9, MID, 15.7), Z, 'body')
    J('neck_base', NECKT, Z, 'waist', x=(1, 0, 0))
    J('neck', NECKT, Z, 'neck_base')
    J('head', HEADP, Y, 'neck')
    # gun arm
    J('shoulder_L', SL, Y, 'waist')
    J('twist_L', SL + (EL - SL) * .40, EL - SL, 'shoulder_L')
    J('elbow_L', EL, Y, 'twist_L')
    J('barrel', (-20, 0, GZ), X, 'elbow_L')
    # free arm
    U, F = unit(ER - SR), unit(WRIST - ER)
    a = math.atan2(-U[0], -U[2])
    B = V(math.cos(a), 0, -math.sin(a))                          # abduction axle, square to Y and to the arm
    N = unit(np.cross(U, F))
    N = N if N[1] > 0 else -N
    K.arm = dict(U=U, F=F, B=B, N=N)
    J('shoulder_R', SR, Y, 'waist')
    J('swing_R', SR, B, 'shoulder_R')
    J('twist_R', SR + U * 2.9, U, 'swing_R')
    J('elbow_R', ER, N, 'twist_R')
    J('roll_R', ER + F * 2.5, F, 'elbow_R')
    A1 = unit(np.cross(F, HS))
    K.arm['A1'] = A1
    J('wrist_R', WRIST, A1, 'roll_R')
    J('wrist2_R', WRIST, HS, 'wrist_R')
    # fingers: three hinges each with parallel axles, the palm is one solid piece
    K.fing = {}
    for nm, (sd, spl, Ls, ang, W) in FINGERS.items():
        sp = math.radians(spl)
        f = HF * math.cos(sp) + HS * math.sin(sp)
        s = np.cross(Z, f)
        root = CARP + HS * sd
        q, frs, par = root + f * META, [(root, fr(f, s), META)], 'wrist2_R'
        for k, L in enumerate(Ls):
            t = math.radians(ang[k])
            d = f * math.cos(t) - Z * math.sin(t)
            J(f'{nm}_{k + 1}', q, s, par)
            par = f'{nm}_{k + 1}'
            frs.append((q, fr(d, s), L))
            q = q + d * L
        K.fing[nm] = dict(f=f, s=s, seg=frs, tip=q, W=W)
    root = CARP - HF * .55 + HS * 1.72 - Z * .05                 # thumb: a swing at the root and two hinges
    f0 = unit(HF * .62 + HS * .78)
    s0 = np.cross(Z, f0)
    J('thumb_0', root, Z, 'wrist2_R')
    q, frs, par = root + f0 * .38, [], 'thumb_0'
    for k, (L, t) in enumerate(zip(*THUMB[:2])):
        t = math.radians(t)
        d = f0 * math.cos(t) - Z * math.sin(t)
        J(f'thumb_{k + 1}', q, s0, par)
        par = f'thumb_{k + 1}'
        frs.append((q, fr(d, s0), L))
        q = q + d * L
    K.fing['thumb'] = dict(f=f0, s=s0, seg=frs, tip=q, root=root, W=THUMB[2])
    # legs: a turntable under the pelvis, then hip, knee, ankle and toe hinges with one parallel axle
    K.leg = {}
    for sd, (H, KN, A, fd, td) in LEGS.items():
        n = unit(np.cross(KN - H, A - KN))
        R = fr(fd, n)
        T = A + R @ BALL
        J('hipyaw_' + sd, H + Z * 1.0, Z, 'body')
        par = 'hipyaw_' + sd
        for nm, q in zip(('hip', 'knee', 'ankle', 'toe'), (H, KN, A, T)):
            J(f'{nm}_{sd}', q, n, par)
            par = f'{nm}_{sd}'
        K.leg[sd] = dict(n=n, R=R, T=T)
    # eye
    K.iris_x = EYE[0] - .30
    for i in range(9):
        a = 2 * math.pi * i / 9
        J(f'iris_{i}', (K.iris_x, MID + .985 * math.cos(a), EYE[2] + .985 * math.sin(a)), X, 'head')


# ================================================================================================
# body
# ================================================================================================
UPR = np.stack([Z, X, Y], 1)                                     # local x = up, y = front (+X), z = left (+Y)
CHEST = Form([16.9, 17.8, 19.2, 20.8, 22.0, 22.9], [1.35, 1.75, 2.35, 2.80, 2.55, 1.75], [1.60, 2.10, 3.00, 3.75, 3.70, 2.55],
             yn=[1.15, 1.40, 1.70, 1.90, 1.80, 1.35], cy=[-30.7, -30.5, -30.0, -29.5, -29.35, -29.45], e=2.45)
PELV = Form([13.2, 13.9, 15.1, 15.7], [.75, 1.35, 1.50, 1.25], [.60, .74, .76, 1.05], cy=-31., e=2.6)


def body(K):
    p = K.part('pelvis')
    with at(p, (0, MID, 0), UPR):
        solid(p, PELV, 13.3, 15.6, -.16, 'dark', 28, 6)
        plate(p, PELV, (-34, 34, -44, 44), (13.35, 15.55), bow=(-.25, .15), t=.12, riv=.42)
        for s in (1, -1):
            q = (50, 88) if s > 0 else (-88, -50)
            plate(p, PELV, q, (14.0, 15.5), t=.10)
        plate(p, PELV, (112, 176), (13.6, 15.5), bow=(-.2, 0), t=.11)
        plate(p, PELV, (184, 248), (13.6, 15.5), bow=(-.2, 0), t=.11)
    slew(p, (-30.9, MID, 15.78), Z, 1.20, .26, 30, .03)
    # a rounded cap over each hip, open where the thigh comes out
    for s in (1, -1):
        c = V(-31.05, MID + s * 1.60, 14.72)
        R = np.stack([Y * s, X, np.cross(Y * s, X)], 1)          # pole outwards; front is up + 90 on the left, up - 90 on the right
        up = -90 if s > 0 else 90
        a, b = (-112, 52) if s > 0 else (-112, 114)
        kw = dict(riv=.38, rr=.032, cell=.24, drip=.5)
        with at(p, c, R):
            D, E = Dome((0, 0, 0), (1.72, 1.86, 1.86)), Dome((0, 0, 0), (1.86, 2.00, 2.00))
            plate(p, D, (up - 177, up + 177, up + a, up + b), (8, 66), t=.10, lip=.026, edge=.12, side=(12, -12), **kw)
            p.lathe((1.63, 0, 0), X, [(0, .34), (.06, .33), (.06, .33), (.10, .29), (.10, .29), (.10, .16), (.10, .16), (.07, .14), (.07, 0)], 40, 'paint')
            p.bolt_ring((1.73, 0, 0), X, .225, 10, .02)
            plate(p, E, (up + a + 4, up + b - 4, up + a + 12, up + b - 10), (54, 106), t=.11, lip=.030, edge=.14, bow=(0, 5), **kw)
    p.done('body')

    # waist: a dark column with six rams and hoses, the thinnest part of the machine
    p = K.part('waist')
    with at(p, (-30.85, MID, 0)):
        for i, z in enumerate(np.linspace(15.98, 17.3, 6)):
            p.lathe((.05 * i, 0, z), Z, [(0, .62), (.03, .80 - .02 * (i % 2)), (.15, .80 - .02 * (i % 2)), (.18, .62), (.24, .60)], 40, 'steel' if i % 2 else 'dark')
        p.cyl((0, 0, 15.8), (.2, 0, 17.6), .58, 28, .02, 'dark')
        for i in range(8):
            a = 2 * math.pi * (i + .5) / 8
            c, s = math.cos(a), math.sin(a)
            A, B = V(1.02 * c, 1.12 * s, 15.92), V(.15 + 1.12 * c, 1.42 * s, 17.7)
            d = unit(B - A)
            p.cyl(A, A + (B - A) * .58, .125, 20, .012, 'paint' if i % 2 else 'paint_dark')
            p.ring(A + (B - A) * .58, d, .145, .06, .08, 20, .01, 'steel')
            p.cyl(A + (B - A) * .5, B, .07, 16, .005, 'chrome')
            p.box(A, (.3, .3, .16), frame(d), .03, 'steel')
        for i in range(7):
            a = 2 * math.pi * i / 7 + .2
            c, s = math.cos(a), math.sin(a)
            p.cable([(.92 * c, .95 * s, 15.85), (1.30 * c, 1.32 * s, 16.35), (1.22 * c, 1.30 * s, 17.0), (1.02 * c, 1.2 * s, 17.75)], .045 + .015 * (i % 3), 8, 'rubber', 6)
    p.done('waist')

    p = K.part('chest')
    with at(p, (0, MID, 0), UPR):
        solid(p, CHEST, 17.4, 22.75, -.26, 'dark', 36, 12)
        S = CHEST
        for s in (1, -1):
            m = (lambda a, b: (a, b)) if s > 0 else (lambda a, b: (-b, -a))
            f = lambda a0, b0, a1, b1, s=s: (*m(a0, b0), *m(a1, b1))
            # breast plate with a dropped centre line, rib plate below, narrow belly plate, flank, back
            plate(p, S, f(3, 74, 4, 70), (20.05, 22.38), bow=(-.55, .0), lift=.13, t=.10, lip=.03, edge=.14, riv=.42, rr=.034, tuck=.05)
            plate(p, S, f(4, 74, 6, 70), (22.26, 22.80), lift=-.03, t=.07, riv=.36, lip=.014)     # gorget under the edge of the breast plate
            plate(p, S, f(128, 177, 126, 176), (22.26, 22.78), lift=-.03, t=.07, riv=.36, lip=.014)
            plate(p, S, f(20, 66, 8, 80), (17.55, 20.25), bow=(-.3, -.45), lift=.02, t=.10, riv=.5)
            plate(p, S, f(1.5, 17, 1.5, 6), (17.2, 19.75), bow=(-.12, 0), lift=.05, t=.10, riv=.4)
            plate(p, S, f(72, 128, 86, 124), (17.7, 19.7), bow=(-.2, .1), lift=.0, t=.10, riv=.5)
            plate(p, S, f(128, 177, 124, 176), (19.85, 22.38), bow=(-.3, .0), lift=.10, t=.10, riv=.5)
            plate(p, S, f(134, 176, 130, 177), (17.4, 19.75), bow=(-.2, -.1), lift=.0, t=.10, riv=.5)
        for z in (18.2, 19.4, 20.6, 21.8):                       # spine
            p.box((z, -30.95 + (z - 18) * .10, 0), (.62, .5, .42), None, .06, 'steel')
        o, n = S(41, 18.9, .06), unit(S(41, 18.9, .5) - S(41, 18.9, 0))
        hatch(p, o, n, (1, 0, 0), .62, .85)
        rungs(p, S, -150, 17.8, 22.4, lift=.12)
    # collar
    c = V(-29.4, MID, 22.92)
    p.lathe(c, Z, [(-.35, 1.62), (-.12, 1.52), (-.12, 1.52), (.05, 1.30), (.05, 1.30), (.10, 1.22), (.10, 1.22), (.08, 1.08), (.08, 1.08), (-.25, 1.0)], 56, 'paint')
    p.lathe(c, Z, [(-.2, 1.02), (-.2, 0)], 40, 'dark')
    p.bolt_ring(c + Z * .02, unit(V(0, 0, 1)), 1.40, 22, .026)
    for s in (1, -1):                                            # shoulder beams and bearings
        with at(p, (-28.7, MID, 0), np.stack([Y * s, -X * s, Z], 1)):
            core(p, [(2.4, octa(.72, .78, .2, 0, 21.7)), (3.6, octa(.66, .70, .2, 0, 21.8)), (4.15, octa(.92, .92, .3, -.7 * s, 22.0))], 'steel')
        slew(p, V(-28, MID + s * 4.32, 22), Y, 1.18, .30, 28, .03)
        for a in (20, 95, 170, 245, 320):                        # hoses into the shoulder
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            p.cable([V(-28.9 + .5 * c_, MID + s * 3.0, 21.7 + .8 * s_), V(-28.3 + 1.1 * c_, MID + s * 3.6, 21.9 + 1.15 * s_), V(-28 + .98 * c_, MID + s * 4.25, 22 + .98 * s_)], .055, 8, 'rubber', 5)
    for s in (1, -1):                                            # painted cover from the collar out to the shoulder joint
        with at(p, (-28.75, MID, 0), np.stack([Y * s, -X * s, Z], 1)):
            S = Form([1.7, 2.6, 3.6, 4.75], [1.35, 1.39, 1.35, 1.35], [1.25, 1.23, 1.25, 1.31], zn=[1.0, 1.1, 1.2, 1.26], cy=[-.05 * s, -.2 * s, -.5 * s, -.75 * s], cz=[21.67, 21.77, 21.91, 22.05], e=2.6)
            m = (lambda a, b: (180 - b, 180 - a)) if s > 0 else (lambda a, b: (a, b))
            kw = dict(t=.09, riv=.40)                             # each ends where the breast and back plates come through
            plate(p, S, m(34, 92), (1.88, 4.62), bow=(-.12, .05), lift=.03, **kw)
            plate(p, S, m(-34, 37), (3.12, 4.62), bow=(-.04, .05), **kw)
            plate(p, S, m(90, 146), (1.88, 4.62), bow=(-.12, .05), **kw)
            plate(p, S, m(143, 214), (3.98, 4.62), bow=(0, .05), lift=.03, **kw)
    p.done('waist')


def neck_head(K):
    A, B = V(-29.45, MID, 22.8), NECKT - Z * .12
    hose(K, 'neck_core', A - Z * .1, 'waist', Z * .75, B, 'neck_base', Z * .75, .29)
    for i in range(6):                                           # loose rings round the core share the movement of the head
        f = (i + .6) / 6.4
        q = A + (B - A) * f
        J_ = K.joint(f'neck_ring{i}', q, Z, 'waist')
        t = K.joint(f'neck_goal{i}', q, Z, 'neck_base')
        c = J_.constraints.new('COPY_TRANSFORMS')
        c.target, c.influence = t, f ** 1.4
        p = K.part(f'neck_vertebra{i}', True)
        p.ring(q, B - A, .50 - .012 * i, .27, .11, 40, .02, 'steel' if i % 2 else 'paint_dark')
        p.bolt_ring(q + unit(B - A) * .055, B - A, .40 - .012 * i, 8, .014)
        p.done(f'neck_ring{i}')
    for i in range(6):                                           # the rams stand in pairs like the legs of a trestle
        a0, a1 = math.radians(60 * i + 30 + (13 if i % 2 else -13)), math.radians(60 * i + 30 + (-17 if i % 2 else 17))
        ram(K, f'neckram_{i}', A + V(.88 * math.cos(a0), .94 * math.sin(a0), .07), 'waist', B + V(.62 * math.cos(a1), .66 * math.sin(a1), .02), 'neck_base', .085, .63, .63, 'paint', hose=False, lm=.62)
    for i in range(7):
        a = 2 * math.pi * i / 7 + .3
        c, s = math.cos(a), math.sin(a)
        hose(K, f'neck_cable{i}', A + V(.66 * c, .70 * s, 0), 'waist', V(.10 * c, .10 * s, .75), B + V(.44 * c, .48 * s, -.02), 'neck_base', V(-.06 * c, -.06 * s, .6), .030 + .010 * (i % 3))
    p = K.part('neck_foot', True)
    p.cyl(A - Z * .12, A + Z * .05, .60, 36, .02, 'steel')
    p.done('waist')
    p = K.part('neck', True)
    p.cyl(B - Z * .06, B + Z * .02, .74, 40, .015, 'paint_dark')
    slew(p, NECKT - Z * .02, Z, .78, .20, 22, .022)
    p.done('neck_base')
    p = K.part('neck_top', True)
    p.cyl(NECKT + Z * .06, NECKT + Z * .12, .60, 36, .02, 'paint_dark')
    for s in (-1, 1):
        p.box(HEADP + V(0, s * .52, -.18), (.62, .16, .80), None, .04, 'paint')
    pin(p, HEADP, Y, .13, 1.36, 6, br=.016)
    p.done('neck')

    p = K.part('head', True)
    p.box(HEADP + V(0, 0, .05), (.32, .82, .26), None, .05, 'steel')
    p.box(HEADP + V(0, 0, .20), (1.15, 1.3, .16), None, .04, 'paint_dark')
    # housing: a rounded box with a domed lid, small for the body
    H = Form([-30.75, -30.55, -29.9, -28.5, -27.55, -27.35], [1.02, 1.22, 1.34, 1.34, 1.26, 1.10], [1.10, 1.28, 1.38, 1.38, 1.30, 1.16], cz=26.28, e=3.7)
    with at(p, (0, MID, 0)):
        solid(p, H, -30.70, -27.42, -.10, 'dark', 40, 8)
        kw = dict(t=.07, lip=.014, edge=.08, cell=.22, riv=.27, rr=.019, dent=.008)
        plate(p, H, (47, 133), (-30.55, -27.48), **{**kw, 'lift': .03})           # lid
        for a, b in ((-44, 44), (136, 224)):
            plate(p, H, (a, b), (-30.55, -28.95), **kw)
            plate(p, H, (a, b), (-28.90, -27.48), **kw)
        plate(p, H, (227, 313), (-30.55, -28.6), **kw)
        plate(p, H, (227, 313), (-28.55, -27.48), **kw)
        for x, e in ((-30.72, -1), (-27.38, 1)):                                    # end caps
            q = [H(u, x) for u in np.arange(48) * 7.5]
            p.plate([V(x, *v[1:]) for v in (q if e > 0 else q[::-1])], .06, .02, 'paint')
        p.grille((-30.76, 0, 26.35), 1.5, 1.1, 7, frame((-1, 0, 0)), .08)
        n = unit(H(8, -29.7, .5) - H(8, -29.7, 0))
        hatch(p, H(8, -29.72, .02), n, Z, .5, .7)
        n = unit(H(172, -29.7, .5) - H(172, -29.7, 0))
        hatch(p, H(172, -29.72, .02), n, Z, .5, .7)
        # knobs, lifting eyes and vents on the lid
        for x, y, r, h in ((-28.35, .35, .20, .26), (-29.1, -.30, .26, .18), (-29.85, .45, .13, .34)):
            z = H(90, x)[2]
            p.lathe((x, y, z), Z, [(-.05, r * 1.35), (.03, r * 1.35), (.03, r * 1.35), (.05, r), (h - .05, r), (h - .05, r), (h, r * .8), (h, r * .8), (h, 0)], 28, 'paint')
            p.bolt_ring((x, y, z + .03), Z, r * 1.18, 8, .012)
        for x in (-30.2, -27.85):
            for y in (-.8, .8):
                lug(p, (x, y, H(90, x)[2] + .02), Z, X, .14)
        # aerials: two telescopic masts on a bracket at the back
        for x, y, top, r in ((-30.98, .58, 32.6, .085), (-30.98, .02, 30.7, .07)):
            p.box((x + .06, y, 25.75), (.32, .26, .16), None, .03, 'steel')
            p.box((x + .06, y, 27.0), (.32, .22, .12), None, .03, 'steel')
            p.lathe((x, y, 25.45), Z, [(0, 0), (0, r * 1.9), (.5, r * 1.9), (.5, r * 1.9), (.56, r * 1.3), (.66, r * 1.8), (.72, r * 1.3), (.82, r * 1.8), (.88, r * 1.3), (.98, r * 1.7), (1.04, r * 1.2), (1.1, 0)], 24, 'paint')
            z, seg = 26.5, (top - 26.5) / 3
            for i in range(3):
                q = r * (1 - .28 * i)
                p.cyl((x, y, z), (x, y, z + seg), q, 16, .008, 'steel')
                p.ring((x, y, z + seg), Z, q * 1.35, q * .5, .12, 16, .01, 'steel')
                z += seg
            p.cyl((x, y, z), (x, y, z + .10), .05, 12, .02, 'steel')
        p.cable([(-30.98, .58, 25.5), (-30.95, .5, 25.1), (-30.5, .4, 24.95), (-29.9, .3, 25.0)], .03, 8, 'rubber', 5)
        # lens barrel: stepped rings, a geared focus ring, deep black tunnel
        e = EYE[0]
        z0 = EYE[2]
        prof = [(-27.5, 1.05), (-27.32, 1.05), (-27.32, 1.05), (-27.28, 1.16), (-27.28, 1.16), (-27.05, 1.16), (-27.05, 1.16), (-27.02, 1.08), (-27.02, 1.08), (-26.42, 1.08), (-26.42, 1.08), (-26.38, 1.18), (-26.38, 1.18), (e + .22, 1.20), (e + .22, 1.20), (e + .26, 1.16), (e + .26, 1.16), (e + .26, 1.10)]
        p.lathe((0, 0, z0), X, prof, 96, 'paint')
        p.lathe((0, 0, z0), X, [(e + .24, 1.125), (e + .29, 1.12), (e + .29, 1.12), (e + .305, 1.105), (e + .305, 1.105), (e + .305, .985), (e + .305, .985), (e + .29, .965), (e + .29, .965), (e + .08, .885), (e + .08, .885), (e + .065, .87), (e + .065, .87), (e + .065, .835), (e + .065, .835), (e + .05, .825), (e + .05, .825), (e - .10, .815)], 128, 'her_bezel')
        p.lathe((0, 0, z0), X, [(e - .10, .815), (e - .26, .815)], 96, 'her_bezel')
        p.lathe((0, 0, z0), X, [(e - .26, .82), (e - .26, 1.14), (e - .26, 1.14), (e - .95, 1.14)], 64, 'her_velvet')
        for i in range(64):                                                          # teeth of the focus ring
            a = 2 * math.pi * i / 64
            R = np.stack([X, V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a))], 1)
            p.box(V(-26.72, 0, z0) + R[:, 1] * 1.095, (.26, .07, .058), R, .008, 'steel')
        for x in (-26.95, -26.50):
            p.ring((x, 0, z0), X, 1.13, 1.0, .06, 64, .01, 'steel')
        p.bolt_ring((e + .305, 0, z0), X, 1.045, 18, .019)
        p.bolt_ring((-27.28 + .23, 0, z0), X, 1.12, 24, .012)
        # focus motor beside the barrel
        p.cyl((-27.3, 1.24, z0 - .55), (-26.55, 1.24, z0 - .55), .15, 20, .02, 'paint')
        p.cyl((-26.55, 1.24, z0 - .55), (-26.50, 1.24, z0 - .55), .11, 16, .01, 'steel')
        p.cable([(-27.3, 1.26, z0 - .55), (-27.5, 1.40, z0 - .6), (-27.75, 1.45, z0 - .9), (-28.0, 1.2, z0 - 1.35)], .028, 8, 'rubber', 5)
        # rain hood: a short lip over the glass
        S = lambda u, v: np.stack(np.broadcast_arrays(u, -np.sin(v) * 1.235, np.cos(v) * 1.235 + z0 + np.maximum(0, u - e) * .10), -1)
        U, W = np.meshgrid(np.linspace(e - .05, e + .52, 8), np.linspace(-1.02, 1.02, 26), indexing='ij')
        W = W * (1 - .22 * np.clip((U - e) / .52, 0, 1) ** 2)
        G = S(U, W)
        N = np.stack([0 * U, -np.sin(W), np.cos(W)], -1)
        p.grid(G + N * .03, 'paint')
        p.grid(G, 'paint_dark', True)
        rim = [(i, 0) for i in range(8)] + [(7, j) for j in range(1, 26)] + [(i, 25) for i in range(6, -1, -1)] + [(0, j) for j in range(24, 0, -1)]
        ri, rj = np.array(rim).T
        p.grid(np.stack([(G + N * .03)[ri, rj], G[ri, rj]]), 'paint', closed=True, smooth=False)
        rivets(p, np.array([S(e + .04, v) + V(0, -math.sin(v), math.cos(v)) * .03 for v in np.linspace(-.95, .95, 9)]), np.array([V(0, -math.sin(v), math.cos(v)) for v in np.linspace(-.95, .95, 9)]), .02)
        # wiper parked at the lower edge
        w0 = V(e + .335, .76, z0 - .84)
        p.cyl(w0 - X * .10, w0 + X * .05, .07, 18, .01, 'steel')
        w1 = V(e + .20, -.42, z0 - .60)
        p.beam(w0 + X * .02, w1 + X * .02, .05, .02, X, .005, 'steel')
        p.beam(w1 + V(-.03, .42, -.06), w1 + V(-.03, -.40, .10), .022, .05, X, .004, 'rubber')
        p.beam(w1 + V(.0, .40, -.055), w1 + V(.0, -.38, .095), .035, .012, X, .003, 'steel')
        # baffles behind the iris and the inner lens
        for i in range(4):
            x = K.iris_x - .16 - i * .16
            p.lathe((x, 0, z0), X, [(-.05, 1.12), (0, .74 - .07 * i), (0, .74 - .07 * i), (.02, .76 - .07 * i), (.02, 1.12)], 56, 'her_velvet')
        p.lathe((K.iris_x - .85, 0, z0), X, [(0, 0), (0, 1.1)], 40, 'her_velvet')
        p.lathe((K.iris_x - .78, 0, z0), X, [(0, .56), (.04, .52), (.10, .40), (.14, .22), (.155, 0)], 48, 'her_lens2')
        p.ring((K.iris_x - .72, 0, z0), X, .60, .52, .06, 56, .01, 'steel')
        p.ring((K.iris_x + .06, 0, z0), X, 1.13, .82, .03, 72, .006, 'steel')
        p.bolt_ring((K.iris_x + .075, 0, z0), X, .90, 18, .012)
        rungs(p, H, -20, -30.4, -27.7, .32, .03, .3, .011)
    p.done('head')
    g = K.part('eye_glass')
    c = EYE + V(0, 0, 0)
    prof = [(-.20, 0), (-.20, .80), (-.20, .80), (-.13, .80), (-.13, .80)] + [(-.13 + .27 * (1 - (r / .80) ** 2), r) for r in np.linspace(.79, 0, 24)]
    g.lathe(c, X, prof, 96, 'her_glass')
    g.done('head')
    # iris: nine leaves, each turns about its own pin; stacked like a fan so none cut each other
    ri, ro = .66, 1.10
    ang = np.radians(np.linspace(-9, 150, 40))
    for i in range(9):
        a0 = 2 * math.pi * i / 9
        t = (ang - ang[0]) / (ang[-1] - ang[0])
        out = ro - (ro - ri) * .5 * np.clip((t - .6) / .4, 0, 1) ** 2
        x = K.iris_x - .05 + .020 * np.degrees(ang) / 40
        G = np.stack([np.stack([x, r * np.cos(ang + a0), r * np.sin(ang + a0)], 1) for r in (np.full(40, ri), ri + (out - ri) * .33, ri + (out - ri) * .67, out)]) + V(0, MID, EYE[2])
        b = K.part(f'iris_leaf_{i}')
        b.grid(G + X * .004, 'her_blade')
        q_ = np.stack([G[0] + X * .0045, G[0] + (G[1] - G[0]) * .085 + X * .0045])
        b.grid(q_, 'her_blade_edge')
        for t in np.linspace(3, 36, 5).astype(int):              # small rivets on the leaf
            o = G[2][t] + X * .004
            b.cyl(o, o + X * .007, .014, 10, .002, 'her_blade_edge')
        b.grid(G - X * .004, 'her_blade', True)
        rim = [(k, 0) for k in range(4)] + [(3, j) for j in range(1, 40)] + [(k, 39) for k in range(2, -1, -1)] + [(0, j) for j in range(38, 0, -1)]
        r_, s_ = np.array(rim).T
        b.grid(np.stack([(G + X * .004)[r_, s_], (G - X * .004)[r_, s_]]), 'her_blade', closed=True, smooth=False)
        b.done(f'iris_{i}')


# ================================================================================================
# arms
# ================================================================================================
def pauldron(p, c, out, front):
    """Rounded shoulder: a cap that wraps far down in front and behind, and a wide lame that reaches in over the chest."""
    R = np.stack([out, front, np.cross(out, front)], 1)
    up = math.degrees(math.atan2(R[2, 2], R[2, 1]))               # u angle that points up
    kw = dict(riv=.36, rr=.033, cell=.22, drip=.5)
    with at(p, c, R):
        D = Dome((0, 0, -.05), (1.50, 1.62, 1.66))
        E = Dome((0, 0, -.05), (1.66, 1.78, 1.82))
        plate(p, D, (up - 177, up + 177, up - 106, up + 106), (8, 66), t=.10, lip=.026, edge=.12, side=(12, -12), **kw)
        plate(p, E, (up - 112, up + 112, up - 78, up + 78), (52, 112), t=.11, lip=.030, edge=.14, bow=(0, 6), **kw)
        p.lathe((1.42, 0, -.05), X, [(0, .30), (.05, .29), (.05, .29), (.08, .26), (.08, .26), (.08, 0)], 36, 'paint')
        p.bolt_ring((1.50, 0, -.05), X, .19, 8, .02)


def arm_l(K):
    U = unit(EL - SL)
    L = np.linalg.norm(EL - SL)
    R = fr(U, Y)
    p = K.part('shoulder_L')
    hub(p, SL - Y * .32, Y, 1.12, 2.2, 12, .035, 'paint', (1,))
    with at(p, SL, R):
        core(p, [(.3, octa(.62, .62, .2)), (1.5, octa(.70, .74, .22)), (5.0, octa(.52, .56, .18))], 'steel')
        slew(p, (5.05, 0, 0), X, .74, .28, 22, .026)
        S = Form([1.3, 2.6, 4.7], [.72, .84, .74], [.78, .92, .80])
        for a, b in ((22, 158), (202, 338)):
            plate(p, S, (a, b), (1.55, 4.72), bow=(-.3, .1), t=.09)
    pauldron(p, SL, Y, X)
    p.done('shoulder_L')
    p = K.part('upperarm_L')
    with at(p, SL, R):
        S = Form([5.2, 7.0, 9.4, 11.2], [.74, .80, .74, .66], [.78, .90, .80, .66], yn=[.66, .56, .52, .56])   # slim beside the thigh
        bones(p, 5.08, 11.3, .60, .56, .85, .7, 4, 6, 1)
        plate(p, S, (28, 152), (5.32, 8.2), bow=(0, .25), t=.09)
        plate(p, S, (32, 148), (8.35, 11.0), bow=(-.25, .2), t=.09)
        plate(p, S, (200, 340), (5.32, 10.4), bow=(0, .4), t=.09)
        for a, b in ((-14, 22), (158, 194)):
            plate(p, S, (a, b), (6.0, 10.2), bow=(-.2, .2), t=.08, lift=-.03)
        cheeks(p, (L, 0, 0), Y, .88, 1.24, .17, (-1, 0, 0), 2.3, 1.15, bolts=12, br=.028)
        hub(p, (L, 0, 0), Y, .62, 1.80, 8, .026)
    p.done('twist_L')
    ram(K, 'gunram', SL + U * 7.3 - V(1.28, 0, 0), 'twist_L', V(-29.02, 0, GZ - .45), 'elbow_L', .20, .52, .66)
    p = K.part('gunram_ear')
    p.box(SL + U * 7.3 - V(1.02, 0, 0), (.62, .30, .40), None, .05, 'steel')
    p.done('twist_L')

    # ---- gun ---------------------------------------------------------------------------------
    p = K.part('gun')
    with at(p, (0, 0, GZ)):
        pin(p, (EL[0], 0, 0), Y, .84, 1.18, 0, cap=False)
        core(p, [(-29.22, octa(.20, .30, .1, 0, -.42)), (-28.0, octa(.50, .46, .16, 0, -.1)), (-26.6, octa(.56, .70, .2)), (-25.7, octa(.78, .84, .26))], 'steel')
        S = Form([-25.8, -25.4, -23.0, -20.6, -19.2], [.90, .98, 1.0, .98, .92], [.92, 1.0, 1.02, 1.0, .94], e=3.6)
        solid(p, S, -25.75, -19.25, -.10, 'dark', 32, 5)
        for a, b in ((40, 140), (145, 215), (220, 320), (-35, 35)):
            plate(p, S, (a, b), (-25.7, -22.75), t=.09, riv=.38, cell=.3)
            plate(p, S, (a, b), (-22.6, -19.95), t=.09, riv=.38, cell=.3)
        for x, w in ((-25.72, .22), (-22.67, .20), (-19.85, .28), (-19.35, .18)):      # clamp bands
            p.lathe((x, 0, 0), X, [(-w / 2, .9), (-w / 2, 1.10), (-w / 2, 1.10), (-w / 2 + .03, 1.13), (-w / 2 + .03, 1.13), (w / 2 - .03, 1.13), (w / 2 - .03, 1.13), (w / 2, 1.10), (w / 2, 1.10), (w / 2, .85)], 56, 'paint')
            for a in (40, 140, 220, 320):
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                p.box((x, 1.17 * c, 1.17 * s), (w * 1.2, .20, .14), np.stack([X, V(0, c, s), V(0, -s, c)], 1), .02, 'steel')
                p.bolt((x, 1.27 * c, 1.27 * s), V(0, c, s), .03)
        p.lathe((0, 0, 0), X, [(-19.3, .90), (-18.9, .88), (-18.7, .84), (-18.7, .84), (-18.7, .70)], 56, 'paint')
        # recoil cylinders and sight tube on top, in clamps
        for y, r, x0, x1 in ((-.40, .19, -25.2, -20.4), (.40, .19, -25.2, -20.4)):
            p.cyl((x0, y, 1.36), (x1, y, 1.36), r, 24, .03, 'paint')
            for x in (x0 + .1, x1 - .08):
                p.ring((x, y, 1.36), X, r * 1.22, r * .5, .14, 24, .015, 'steel')
            p.cyl((x1, y, 1.36), (-17.85, y, 1.36), r * .5, 18, .006, 'chrome')
        p.cyl((-24.6, 0, 1.78), (-22.2, 0, 1.78), .20, 28, .03, 'paint')
        p.lathe((0, 0, 1.78), X, [(-22.2, .20), (-22.1, .26), (-21.7, .26), (-21.7, .26), (-21.7, .22), (-21.85, .20), (-21.85, 0)], 28, 'paint')
        for x in (-24.3, -22.6):
            p.box((x, 0, 1.52), (.16, .34, .5), None, .03, 'steel')
        for x in (-24.9, -22.9, -20.8):
            p.box((x, 0, 1.24), (.26, 1.36, .36), None, .05, 'paint_dark')
            for y in (-.60, .60):
                p.bolt((x, y, 1.42), Z, .035)
        p.cable([(-25.4, -.75, .95), (-25.0, -.98, 1.1), (-23.4, -1.04, 1.02), (-21.4, -.98, 1.08), (-20.2, -.92, .95)], .05, 8)
        p.cable([(-25.4, .85, .9), (-24.6, 1.04, .96), (-22.8, 1.02, 1.0), (-21.0, 1.06, .92), (-20.1, .95, .85)], .04, 8)
        for y in (-1, 1):                                                                # hatches on the flanks
            hatch(p, S(0 if y > 0 else 180, -24.2, .03), V(0, y, 0), Z, .7, .8)
        # tray under the housing
        p.box((-23.0, 0, -1.18), (3.6, .9, .26), None, .06, 'paint_dark')
        for x in np.linspace(-24.5, -21.5, 6):
            p.bolts((x, -.47, -1.18), (x, -.47, -1.18), -Y, 1, .03)
    p.done('elbow_L')

    p = K.part('barrel', True)
    with at(p, (0, 0, GZ)):
        p.lathe((0, 0, 0), X, [(-19.6, .60), (-19.6, .80), (-19.6, .80), (-17.6, .80), (-17.6, .80), (-17.55, .74)], 72, 'steel')       # sliding part
        p.lathe((0, 0, 0), X, [(-18.35, .81), (-18.35, 1.02), (-18.35, 1.02), (-18.31, 1.06), (-18.31, 1.06), (-17.84, 1.06), (-17.84, 1.06), (-17.8, 1.02), (-17.8, 1.02), (-17.8, .81)], 64, 'paint')
        for y in (-.40, .40):                                                            # yoke of the recoil rods
            p.box((-18.07, y, 1.24), (.40, .42, .52), None, .05, 'paint')
            p.cyl((-17.86, y, 1.36), (-17.74, y, 1.36), .12, 6, .01, 'steel')
        # painted tube in two lengths, then the big jacket at the mouth
        kw = dict(t=.05, lip=.012, edge=.075, riv=.30, rr=.024, cell=.12, dent=.007, drip=.55)
        T_ = Form([-17.7, -15.0], [.80, .84], [.80, .84], e=2.)
        solid(p, T_, -17.7, -15.0, -.05, 'dark', 40, 3)
        for u in ((-88, 92), (92, 272)):
            plate(p, T_, u, (-17.62, -16.42), **kw)
            plate(p, T_, (u[0] + 40, u[1] + 40), (-16.34, -15.02), **kw)
        for x in (-16.38, ):
            p.lathe((0, 0, 0), X, [(x - .07, .82), (x - .07, .875), (x - .07, .875), (x + .07, .875), (x + .07, .875), (x + .07, .82)], 64, 'paint')
            p.bolt_ring((x + .07, 0, 0), X, .85, 20, .012)
        p.lathe((0, 0, 0), X, [(-15.10, .78), (-15.10, .93), (-15.10, .93), (-15.06, .95), (-14.78, 1.115), (-14.78, 1.115), (-14.74, 1.13), (-14.74, 1.13), (-14.60, 1.13), (-14.60, 1.13), (-14.58, 1.09)], 80, 'paint')
        rivets(p, np.array([(-14.67, 1.13 * math.cos(q), 1.13 * math.sin(q)) for q in np.arange(26) * 2 * math.pi / 26]), np.array([(0, math.cos(q), math.sin(q)) for q in np.arange(26) * 2 * math.pi / 26]), .026)
        S = Form([-14.7, -12.0], [1.085, 1.085], [1.085, 1.085], e=2.)
        solid(p, S, -14.65, -12.3, -.05, 'dark', 56, 3)
        for i in range(4):
            u = 62 + 90 * i
            plate(p, S, (u, u + 90), (-14.60, -13.42), **{**kw, 'cell': .085, 'lift': .012 * (i % 2)})
            plate(p, S, (u + 38, u + 128), (-13.30, -12.36), **{**kw, 'cell': .085, 'lift': .012 * (i % 2)})
        p.lathe((0, 0, 0), X, [(-13.44, 1.07), (-13.44, 1.135), (-13.44, 1.135), (-13.42, 1.15), (-13.42, 1.15), (-13.30, 1.15), (-13.30, 1.15), (-13.28, 1.135), (-13.28, 1.135), (-13.28, 1.07)], 88, 'paint')
        q = np.arange(28) * 2 * math.pi / 28 + .1
        rivets(p, np.stack([0 * q - 13.36, 1.15 * np.cos(q), 1.15 * np.sin(q)], 1), np.stack([0 * q, np.cos(q), np.sin(q)], 1), .024)
        # the rim: one heavy ring in four welded quarters
        p.lathe((0, 0, 0), X, [(-12.38, 1.07), (-12.38, 1.17), (-12.38, 1.17), (-12.35, 1.195), (-12.35, 1.195), (-12.04, 1.20), (-12.02, 1.195), (-12.004, 1.18), (-12.0, 1.155),
                               (-12.0, 1.155), (-12.0, .70), (-12.0, .70), (-12.008, .675), (-12.03, .662), (-12.07, .656), (-12.12, .655)], 144, 'paint')
        for i in range(4):
            q = math.radians(28 + 90 * i)
            d, e = V(0, math.cos(q), math.sin(q)), V(0, -math.sin(q), math.cos(q))
            p.beam(V(-11.998, 0, 0) + d * .69, V(-11.998, 0, 0) + d * 1.17, .008, .010, X, .002, 'dark')
            p.beam(V(-12.36, 0, 0) + d * 1.198, V(-12.02, 0, 0) + d * 1.198, .008, .010, d, .002, 'dark')
        q = (np.arange(18) + .5) * 2 * math.pi / 18
        rivets(p, np.stack([0 * q - 12.0, .955 * np.cos(q), .955 * np.sin(q)], 1), np.tile([1., 0, 0], (18, 1)), .043)
        q = np.arange(24) * 2 * math.pi / 24
        rivets(p, np.stack([0 * q - 12.2, 1.198 * np.cos(q), 1.198 * np.sin(q)], 1), np.stack([0 * q, np.cos(q), np.sin(q)], 1), .030)
        # climbing hoops over the top
        for x in (-13.98, -13.62):
            p.cable([V(x, r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a, r in [(-24, 1.08), (-20, 1.24)] + [(a, 1.27) for a in range(-10, 192, 10)] + [(200, 1.24), (204, 1.08)]], .017, 8, 'steel', 3)
        for a in range(-12, 196, 16):
            c, k = math.cos(math.radians(a)), math.sin(math.radians(a))
            p.cyl((-13.99, 1.27 * c, 1.27 * k), (-13.61, 1.27 * c, 1.27 * k), .014, 10, .002, 'steel')
            if a % 32 == 4:
                for x in (-13.98, -13.62):
                    p.cyl((x, 1.10 * c, 1.10 * k), (x, 1.27 * c, 1.27 * k), .013, 8, .002, 'steel')
        for a in (208, 330):                                                             # strap along the jacket
            c, k = math.cos(math.radians(a)), math.sin(math.radians(a))
            p.beam(V(-14.5, 1.115 * c, 1.115 * k), V(-13.5, 1.115 * c, 1.115 * k), .07, .02, V(0, c, k), .004, 'steel')
        # rifled bore: 36 grooves with a slow twist, dark at the end
        n, m = 36 * 4, 60
        A, W = np.meshgrid(np.arange(n) * 2 * math.pi / n, np.linspace(-12.10, -19.4, m))
        rr = np.where(np.arange(n) % 4 < 2, .650, .672)
        rr = rr + (.66 - rr) * np.clip(1 - (-12.10 - W) / .12, 0, 1)
        tw = A + (W + 12) * math.radians(11)
        p.grid(np.stack([W, rr * np.cos(tw), rr * np.sin(tw)], -1), 'her_bore', closed=True)
        p.lathe((0, 0, 0), X, [(-19.4, .70), (-19.4, 0)], 48, 'dark')
    p.done('barrel')


def noise(a, b):
    from heron_kit import noise3
    return noise3(np.stack(np.broadcast_arrays(a, b, np.zeros(np.shape(a))), -1), 1., 5)


def arm_r(K):
    U, F, B, N, A1 = (K.arm[k] for k in ('U', 'F', 'B', 'N', 'A1'))
    p = K.part('shoulder_R')
    hub(p, SR + Y * .45, Y, 1.02, 1.8, 12, .03, 'steel', (-1,))
    pin(p, SR, B, .40, 2.20, 8, br=.028)
    p.done('shoulder_R')
    p = K.part('shoulder_fork_R')
    with at(p, SR, fr(U, B)):
        cheeks(p, (0, 0, 0), Y, .74, 1.90, .16, (1, 0, 0), 2.45, 1.10, 'paint', 10, .028)
        S = Form([.8, 1.5, 2.5], [1.16, 1.16, .98], [1.20, 1.16, .96], e=3.)
        for a, b in ((30, 150), (210, 330)):
            plate(p, S, (a, b), (1.15, 2.60), bow=(.25, .10), t=.09, riv=.36)
        core(p, [(1.45, octa(.96, .54, .16)), (2.75, octa(.70, .62, .2))], 'steel')
        slew(p, (2.80, 0, 0), X, .78, .26, 20, .026)
    with at(p, SR, fr(U, B)):                                     # ribbed boot over the joint
        q = np.radians(np.linspace(28, 142, 61))
        r = .93 + .035 * np.sign(np.sin(np.arange(61) * math.pi / 3 + .1))
        p.lathe((0, 0, 0), X, [(-math.cos(a) * k, math.sin(a) * k) for a, k in zip(q[::-1], r)][::-1], 48, 'rubber')
    out = unit(-Y * .75 + Z * .45 - X * .25)                      # the cap leans with the arm
    fw = unit(X - out * (X @ out))
    pauldron(p, SR, out, fw)
    p.done('swing_R')
    p = K.part('upperarm_R')
    with at(p, SR, fr(U, N)):
        S = Form([2.9, 4.6, 7.4, 10.4, 11.9], [.80, .90, .84, .68, .60], [.86, 1.00, .92, .70, .60])
        bones(p, 2.84, 11.9, .82, .60, .9, .62, 4, 8, 2)
        plate(p, S, (24, 156), (3.05, 7.3), bow=(.1, .5), t=.10, lift=.02)
        plate(p, S, (30, 150), (7.55, 11.6), bow=(-.5, .25), t=.09)
        plate(p, S, (206, 334), (3.05, 6.2), bow=(.1, .4), t=.10, lift=.02)
        plate(p, S, (212, 328), (6.45, 10.9), bow=(-.4, .45), t=.09)
        for a, b in ((-20, 18), (162, 200)):
            plate(p, S, (a, b), (4.3, 9.9), bow=(-.3, .4), t=.08, lift=-.05)
        cheeks(p, (UP, 0, 0), Y, .62, .84, .14, (-1, 0, 0), 1.75, .86, bolts=8, br=.024)
        hub(p, (UP, 0, 0), Y, .52, 1.36, 8, .022)
        rungs(p, S, 90, 3.4, 7.0, lift=.03)
    p.done('twist_R')
    p = K.part('elbow_R')
    with at(p, ER, fr(F, N)):
        pin(p, (0, 0, 0), Y, .56, .80, 0, cap=False)
        core(p, [(.42, octa(.36, .38, .12)), (1.1, octa(.46, .50, .15)), (2.34, octa(.50, .54, .16))], 'steel')
        slew(p, (2.40, 0, 0), X, .72, .24, 20, .024)
        for s in (-1, 1):
            p.cable([(.9, s * .42, .3), (1.4, s * .62, .42), (2.0, s * .60, .42), (2.3, s * .48, .36)], .04, 8)
    p.done('elbow_R')
    p = K.part('forearm_R')
    with at(p, ER, fr(F, A1)):
        S = Form([2.55, 4.0, 6.6, 9.6, 11.5], [.74, .84, .74, .52, .42], [.80, .94, .80, .54, .42])
        bones(p, 2.44, 11.6, .78, .40, .84, .40, 4, 9, 3)
        plate(p, S, (18, 162), (2.62, 7.4), bow=(.1, .6), t=.09, lift=.02)
        plate(p, S, (24, 156), (7.65, 11.4), bow=(-.6, .2), t=.08)
        plate(p, S, (196, 344), (2.62, 6.0), bow=(.1, .5), t=.09, lift=.02)
        plate(p, S, (204, 336), (6.25, 11.0), bow=(-.5, .3), t=.08)
        cheeks(p, (FO, 0, 0), Y, .38, .78, .11, (-1, 0, 0), 1.5, .58, bolts=8, br=.018)
    p.done('roll_R')
    # elbow ram along the back of the arm
    M = fr(U, N)
    zz = M[:, 2]
    sgn = -1. if zz @ F > 0 else 1.                               # away from the forearm
    M2 = fr(F, N)
    s2 = 1. if M2[:, 2] @ U > 0 else -1.                          # forearm side away from the upper arm
    hornp = ER + unit(zz * sgn * .9 + F * .25) * .94
    ram(K, 'elbowram', SR + U * 9.6 + zz * sgn * 1.12, 'twist_R', hornp, 'elbow_R', .14, .50, .62)
    p = K.part('elbow_horn')
    for s in (-1, 1):
        p.beam(ER + N * s * .17, hornp + N * s * .13, .07, .34, unit(np.cross(N, hornp - ER)), .015, 'steel')
    p.done('elbow_R')
    p = K.part('elbow_ram_foot')
    p.box(SR + U * 9.6 + zz * sgn * .86, (.5, .42, .66), fr(U, N), .05, 'steel')
    p.done('twist_R')
    p = K.part('wrist', True)
    pin(p, WRIST, A1, .20, 1.02, 6, br=.018)
    pin(p, WRIST, HS, .20, 1.38, 6, br=.018)
    p.box(WRIST, (.54, .54, .54), np.stack([A1, HS, np.cross(A1, HS)], 1), .10, 'steel')
    p.done('wrist_R')


# ================================================================================================
# legs
# ================================================================================================
def leg(K, sd):
    H, KN, A, fd, td = LEGS[sd]
    g = K.leg[sd]
    n, RF, T = g['n'], g['R'], g['T']
    out = n if sd == 'L' else -n                                  # away from the body
    p = K.part('hipblock_' + sd)
    p.cyl(H + Z * .55, H + Z * 1.05, .62, 32, .03, 'steel')
    with at(p, H, fr(-Z, V(n[0], n[1], 0))):
        cheeks(p, (0, 0, 0), Y, .52, .90, .13, (-1, 0, 0), .72, .92, 'steel')
    p.done('hipyaw_' + sd)
    p = K.part('thigh_' + sd)
    L = np.linalg.norm(KN - H)
    M = fr(KN - H, n)
    o1, o2 = (1, -1) if sd == 'L' else (-1, 1)                    # outer, inner side as the sign of local y
    with at(p, H, M):
        pin(p, (0, 0, 0), Y, .52, .84, 0, cap=False)
        hub(p, (0, 0, 0), Y, .86, 1.72, 12, .03, 'paint')
        core(p, [(.35, octa(.36, .40, .12)), (1.1, octa(.40, .5, .12))], 'steel')
        wo, wi = [.72, .84, .80, .78, .74, .66], [.72, .86, .94, .86, .74, .66]
        S = Form([.7, 2.0, 4.2, 7.6, 10.6, 12.6], wo if o1 > 0 else wi, [.86, 1.24, 1.44, 1.18, .88, .76], yn=wi if o1 > 0 else wo,
                 zn=[.76, 1.08, 1.28, 1.00, .80, .72], e=2.4)
        bones(p, 1.0, 12.2, .72, .62, 1.0, .70, 5, 9, 4 if sd == 'L' else 5, 5)
        plate(p, S, (40, 140, 34, 146), (1.45, 6.3), bow=(-.30, .55), t=.12, lift=.05, lip=.026)
        plate(p, S, (40, 140, 48, 132), (6.6, 12.35), bow=(-.55, .3), t=.11)
        for s in (1, -1):
            q = (lambda a, b, c, d: (a, b, c, d)) if s > 0 else (lambda a, b, c, d: (180 - b, 180 - a, 180 - d, 180 - c))
            plate(p, S, q(-52, 30, -58, 26), (2.05, 7.0), bow=(-.4, .5), t=.10)
            plate(p, S, q(-50, 28, -36, 40), (7.3, 12.0), bow=(-.5, .35), t=.10)
        plate(p, S, (244, 296, 240, 300), (2.4, 7.8), bow=(-.3, .3), t=.09, lift=-.06)
        cheeks(p, (L, 0, 0), Y, .80, .94, .17, (-1, 0, 0), 2.0, 1.22, 'steel', 12, .028)
        hub(p, (L, 0, 0), Y, .84, 1.62, 12, .03)
        c, nn = S(0 if o1 > 0 else 180, 4.6, .03), V(0, o1, 0)
        hatch(p, c, nn, X, .66, .9)
        for x in (1.6, 6.5, 11.6):
            lug(p, S(90, x, .10), Z, X, .16)
    p.done('hip_' + sd)

    p = K.part('shin_' + sd)
    L2 = np.linalg.norm(A - KN)
    M = fr(A - KN, n)
    with at(p, KN, M):
        pin(p, (0, 0, 0), Y, .74, .90, 0, cap=False)
        core(p, [(.55, octa(.40, .5, .14)), (1.2, octa(.44, .6, .14))], 'steel')
        S = Form([.6, 1.6, 3.0, 5.4, 7.4, 8.4], [.72, .94, .98, .74, .54, .48], [.90, 1.02, 1.00, .78, .58, .52],
                 zn=[.72, 1.10, 1.28, .90, .56, .50], e=2.4)
        bones(p, .9, 8.3, .78, .46, .92, .48, 5, 7, 7 if sd == 'L' else 8, 5)
        plate(p, S, (56, 124, 60, 120), (1.05, 8.05), bow=(-.3, .3), t=.11, lift=.05, lip=.026)
        for s in (1, -1):
            q = (lambda a, b, c, d: (a, b, c, d)) if s > 0 else (lambda a, b, c, d: (180 - b, 180 - a, 180 - d, 180 - c))
            plate(p, S, q(-66, 42, -60, 40), (1.25, 5.0), bow=(-.4, .45), t=.10)
            plate(p, S, q(-56, 42, -40, 40), (5.25, 8.0), bow=(-.45, .2), t=.09)
        cheeks(p, (L2, 0, 0), Y, .46, .74, .13, (-1, 0, 0), 1.5, .80, 'steel', 8, .022)
        hub(p, (L2, 0, 0), Y, .48, 1.16, 8, .02)
        # knee cap: a rounded shield in front of the hinge, outside everything that turns there
        D = Dome((0, 0, 0), (1.42, 1.12, 1.42))
        with at(p, (.10, 0, .05), np.stack([unit(V(-.35, 0, 1)), Y, np.cross(unit(V(-.35, 0, 1)), Y)], 1)):
            plate(p, D, (0, 180), (1.5, 58), t=.12, lip=.028, riv=.4, cell=.26, drip=.4)
            plate(p, D, (180, 360), (1.5, 52), t=.12, lip=.028, riv=.4, cell=.26, drip=.4)
        if sd == 'L':
            rungs(p, S, 90, 5.0, 7.4, lift=.05)
    p.done('knee_' + sd)
    # calf ram behind the knee and ankle rams
    zf = M[:, 2]
    MT = fr(KN - H, n)
    for s in (-1, 1):
        ram(K, f'ankleram_{sd}{"ab"[(s + 1) // 2]}', KN + M @ V(5.9, s * .22, -1.02 if False else -.80), 'knee_' + sd, A + RF @ V(-1.0, s * .22, -.10), 'ankle_' + sd, .10, .52, .62)

    p = K.part('foot_' + sd)
    with at(p, A, RF):
        pin(p, (0, 0, 0), Y, .42, .68, 0, cap=False)
        zb = BALL[2]
        p.box((0, 0, -.42), (.8, .60, .66), None, .10, 'steel')
        S = Form([-1.75, -1.35, -.4, .8, 1.75], [.52, .80, .92, 1.02, 1.08], [.30, .62, .78, .62, .36], zn=[.36, .42, .44, .42, .36], cz=zb + .02, e=3.2)
        solid(p, S, -1.68, 1.70, -.10, 'dark', 28, 6)
        plate(p, S, (28, 152), (-1.72, -.52), bow=(-.05, -.1), t=.09, riv=.34, cell=.25)          # heel cap
        plate(p, S, (30, 150), (.42, 1.10), bow=(-.12, .15), t=.09, riv=.34, cell=.25, lift=.05)   # lames over the instep
        plate(p, S, (30, 150), (1.05, 1.72), bow=(-.12, .12), t=.09, riv=.34, cell=.25)
        for a, b in ((-58, 24), (156, 238)):
            plate(p, S, (a, b), (-1.7, 1.7), t=.09, riv=.36, cell=.3)
        p.plate([V(x, y, zb - .43) for x, y in ((-1.6, -.75), (1.75, -1.0), (1.75, 1.0), (-1.6, .75))][::-1], .10, .02, 'rubber')
        p.cyl((BALL[0], -1.12, zb), (BALL[0], 1.12, zb), .17, 24, .02)
        p.box((-1.0, 0, -.12), (.30, .74, .50), None, .05, 'steel')
    p.done('ankle_' + sd)
    p = K.part('toes_' + sd)
    td = unit(V(td) - n * (V(td) @ n))
    with at(p, T, fr(td, n)):
        for i, (y, a, Lt) in enumerate(((-.78, -5, 2.05), (-.26, -1.5, 2.25), (.26, 1.5, 2.25), (.78, 5, 2.05))):
            with at(p, (0, y, 0), euler(0, 0, a)):
                p.cyl((0, -.20, 0), (0, .20, 0), .27, 24, .02, 'steel')
                S = Form([.10, .4, 1.0, 1.6, Lt], [.21, .245, .24, .22, .15], [.24, .28, .25, .20, .08], zn=[.22, .30, .32, .33, .32], cz=[0, 0, -.03, -.06, -.10], e=3.2)
                solid(p, S, .10, Lt - .02, -.05, 'dark', 20, 8)
                kw = dict(t=.05, lip=.012, edge=.05, riv=.26, rr=.017, cell=.2, dent=.006)
                plate(p, S, (-20, 200), (.14, Lt * .52), **{**kw, 'lift': .015})
                plate(p, S, (-20, 200), (Lt * .55, Lt - .04), **kw)
    p.done('toe_' + sd)


def brace(K):
    """The pad on the inside of the raised knee that has carried the gun for forty years."""
    H, KN, A, *_ = LEGS['L']
    n = K.leg['L']['n']
    p = K.part('gun_brace')
    c = V(-20.7, 1.24, GZ - .10)
    p.box(c + V(0, -.05, 0), (1.5, .14, 1.15), None, .05, 'rubber')
    p.box(c + V(0, .09, 0), (1.7, .16, 1.32), None, .05, 'paint')
    for x in (-.7, .7):
        for z in (-.5, .5):
            p.bolt(c + V(x, .17, z), Y, .035)
    k = KN - n * .92 + V(0, 0, 0)
    a = KN + fr(A - KN, n) @ V(1.0, -.86, .0)
    p.beam(a, c + V(.25, .14, .3), .22, .34, Z, .04, 'paint')
    p.beam(a + V(0, 0, -.9), c + V(.2, .14, -.35), .18, .26, Z, .03, 'steel')
    p.box(a + V(0, .06, -.45), (.5, .30, 1.5), fr(n, Z), .05, 'steel')
    p.done('knee_L')


# ================================================================================================
# hand
# ================================================================================================
def rub_pad(p, prof, w, T=.07, step=.078, gw=.017, gd=.018, chev=.32, wear=None, du=.006, nv=40, narrow=0.):
    """Molded rubber on a curved path in the local xz plane, grooved. prof runs from the palm side out to the
    tip and back over the top, the outside is on its right-hand side."""
    Q = np.asarray(prof, float)
    if len(Q) > 2:
        E = np.concatenate([[2 * Q[0] - Q[1]], Q, [2 * Q[-1] - Q[-2]]])
        C = []
        for i in range(1, len(E) - 2):
            for t in np.linspace(0, 1, 40, False):
                a, b, c, d = E[i - 1:i + 3]
                C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        Q = np.array(C + [Q[-1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    n = int(s[-1] / du)
    q = np.linspace(0, s[-1], n + 1)
    C = np.stack([np.interp(q, s, Q[:, k]) for k in (0, 1)], 1)
    k = np.ones(9) / 9
    Cs = np.stack([np.convolve(np.pad(C[:, i], 4, 'edge'), k, 'valid') for i in (0, 1)], 1)
    tg = np.gradient(Cs, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    nr = np.stack([tg[:, 1], -tg[:, 0]], 1)
    b = np.linspace(-1, 1, nv + 1)
    b = np.sign(b) * (1 - (1 - np.abs(b)) ** 1.35)                # finer near the edges
    S_, B_ = np.meshgrid(q, b, indexing='ij')
    half = w * (1 - narrow * np.clip((S_ / s[-1] - .55) / .45, 0, 1) ** 2)
    yy = B_ * half
    drop = T * (1 - (1 - np.minimum(np.abs(B_), 1) ** 5) ** .2) + .012 * B_ ** 2
    f = np.abs(((S_ + chev * np.abs(yy)) / step) % 1 - .5) * step
    g = gd * np.clip((gw * .75 - f) / (gw * .35), 0, 1)
    ends = np.clip(np.minimum(S_, s[-1] - S_) / .03, 0, 1)
    if wear is not None:
        g = g * (1 - .8 * np.exp(-((S_ - wear) / .20) ** 2 - (yy / .12) ** 2))
        drop = drop + .006 * np.exp(-((S_ - wear) / .20) ** 2 - (yy / .12) ** 2)
    off = -(drop + g * ends)
    P = np.stack([C[:, 0][:, None] + nr[:, 0][:, None] * off, yy, C[:, 1][:, None] + nr[:, 1][:, None] * off], -1)
    p.grid(P, 'rubber', True)
    return lambda t, y=0.: (np.array([np.interp(t, q, C[:, 0]), y, np.interp(t, q, C[:, 1])]), np.array([np.interp(t, q, nr[:, 0]), 0, np.interp(t, q, nr[:, 1])])), s[-1]


def nose(p, L, a, b, back=.62, hero=False):
    """The rubber end of a finger: round in section (half axes a, b), egg-shaped in front, moulded in two halves."""
    du = .0055 if hero else .016
    n, m = int(math.pi * (a + b) / du / 4) * 4, int((back + .06) / du)
    x = np.concatenate([np.linspace(L - back, L - NOSE, int((back - NOSE) / du), False), L - NOSE + NOSE * np.sin(np.linspace(0, math.pi / 2, int(NOSE * 1.45 / du)))])
    u = np.arange(n) * 2 * math.pi / n
    U, W = np.meshgrid(u, x)
    s = np.clip((W - (L - NOSE)) / NOSE, 0, 1)
    r = np.sqrt(np.maximum(0, 1 - s ** 2.25)) * (1 + .018 * np.exp(-((W - (L - .22)) / .09) ** 2))
    P = np.stack([W, a * r * np.cos(U), b * r * np.sin(U)], -1)
    d = .0028 * noise(P[..., 0] * 5, U * 3) + .0012 * noise(P[..., 0] * 22, U * 9 + 3)
    side = np.minimum(np.abs(np.sin(U)) * b * r, 1)              # parting line along both flanks: a low flash with a cut
    d = d + np.where(np.abs(np.cos(U)) > .3, .0035 * np.exp(-(side / .006) ** 2) - .0025 * np.exp(-(side / .0022) ** 2), 0)
    d = d - .0045 * np.exp(-((W - (L - .375)) / .0045) ** 2) + .002 * np.exp(-((W - (L - .363)) / .006) ** 2)      # groove of the collar
    low = np.clip(-np.sin(U), 0, 1) ** 3 * np.exp(-((W - (L - .18)) / .13) ** 2)
    d = d - .010 * low                                            # flattened where it has lain on stone
    if hero:                                                      # an old cut in the flank, closed with wire staples
        uu = (np.degrees(U) - 150) * math.pi / 180 * (a + b) / 2          # metres round the finger, metres along
        ww = W - (L - .285)
        t = ww * math.cos(.5) + uu * math.sin(.5)
        c = -ww * math.sin(.5) + uu * math.cos(.5) + .006 * np.sin(t * 60)
        cut = np.clip(1 - (np.abs(t) / .062) ** 4, 0, 1)
        d = d - .0085 * cut * np.exp(-(c / .0042) ** 2) + .0028 * cut * np.exp(-((np.abs(c) - .012) / .007) ** 2)
    N = np.stack([s * 1.1 * b, np.cos(U), np.sin(U)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    p.grid(P + N * d[..., None], 'rubber', True, closed=True)
    p.add((P + N * d[..., None])[0], [tuple(range(n - 1, -1, -1))], 'rubber')
    if hero:
        def on(t, c, h):
            c = c - .006 * math.sin(t * 60)
            ww, uu = t * math.cos(.5) - c * math.sin(.5), t * math.sin(.5) + c * math.cos(.5)
            x_, u_ = L - .285 + ww, math.radians(150) + uu / ((a + b) / 2)
            q = min(max((x_ - (L - NOSE)) / NOSE, 0), 1)
            r_ = math.sqrt(1 - q ** 2.25) * (1 + .018 * math.exp(-((x_ - (L - .22)) / .09) ** 2))
            n_ = unit(V(q * 1.1 * b, math.cos(u_), math.sin(u_)))
            return V(x_, a * r_ * math.cos(u_), b * r_ * math.sin(u_)) + n_ * h
        for i, t in enumerate((-.046, -.024, -.001, .021, .044)):
            k = .017 + .002 * (i % 2)
            p.cable([on(t + .002, -k, -.006), on(t + .002, -k, .0045), on(t, 0, .0050), on(t - .002, k, .0045), on(t - .002, k, -.006)], .0022, 8, 'her_iron', 4)


def knuckle(p, y, r=.175, own=False):
    """What the next finger bone brings to a hinge: a steel drum between the two lugs, and its neck."""
    p.cyl((0, -y + .012, 0), (0, y - .012, 0), r, 40, .014, 'steel')
    for s in (-1, 1):
        p.ring((0, s * (y - .05), 0), Y, r + .012, r - .03, .035, 48, .004, 'steel')
    core(p, [(.05, octa(y * .80, r * .72, .03)), (.30, octa(y * .86, r * .86, .03)), (.52, octa(y * .74, r * .80, .03))], 'steel')


def lugs(p, L, w, r=.205, back=.55, t=.055):
    """The two round ears at the end of a finger bone with the axle through them: dark steel, ringed caps, one bolt."""
    for s in (-1, 1):
        o = V(L, s * w, 0)
        a = np.radians(np.linspace(-90, 90, 17))
        pts = [o + V(math.cos(q) * r, 0, math.sin(q) * r) for q in a] + [o + V(-back * .45, 0, r * .62), o + V(-back, 0, r * .40), o + V(-back, 0, -r * .40), o + V(-back * .45, 0, -r * .62)]
        nn = sum(np.cross(pts[i] - pts[0], pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1))
        p.plate(pts if nn[1] * s > 0 else pts[::-1], t, .010, 'steel')
        k = [(-.01, .93), (.009, .93), (.009, .93), (.014, .905), (.014, .905), (.014, .735), (.014, .735), (.004, .725), (.004, .725), (.004, .675), (.004, .675), (.018, .665),
             (.018, .665), (.022, .645), (.022, .645), (.022, .415), (.022, .415), (.018, .395), (.018, .395), (.002, .390), (.002, .390), (.002, .270), (.002, .270), (.030, .260), (.030, .260),
             (.035, .235), (.035, .235), (.035, .085), (.035, .085), (.030, .080), (.030, .080), (.030, 0)]
        p.lathe(o, Y * s, [(h, q * r) for h, q in k], 72, 'steel')
        q = np.arange(6) * math.pi / 3 + .3
        for c, e in zip(np.cos(q) * r * .53, np.sin(q) * r * .53):
            u = o + V(c, s * .022, e)
            p.cyl(u, u + Y * s * .003, .0165, 20, .001, 'steel')
            p.cyl(u + Y * s * .003, u + Y * s * .014, .0125, 6, .002, 'steel')
        q = np.arange(10) * math.pi / 5
        for c, e in zip(np.cos(q) * r * .82, np.sin(q) * r * .82):
            u = o + V(c, s * .014, e)
            p.cyl(u, u + Y * s * .004, .0085, 16, .0015, 'steel')
        u = o + Y * s * .030                                      # grease nipple
        p.cyl(u, u + Y * s * .012, .0095, 6, .001, 'steel')
        p.lathe(u + Y * s * .012, Y * s, [(0, .0055), (.010, .0050), (.013, .0068), (.017, .0072), (.021, .0050), (.022, 0)], 16, 'steel')
    p.cyl((L, -w, 0), (L, w, 0), r * .45, 24, 0, 'steel')


def sleeve(p, S, x0, x1, top=(.16, .17), low=(.05, -.05), hero=False, seam=-10, split=False):
    """Armour round a finger bone: a riveted upper and lower shell. The upper one reaches over the hinges."""
    kw = dict(t=.030, lip=.008, edge=.050, riv=.235, rr=.0205, cell=.055 if hero else .10, dent=.005, drip=.5)
    if split:                                                    # a lengthwise joint along the back
        plate(p, S, (seam, 97), (x0, x1), bow=(-top[0] * .8, top[1] * .8), side=(0, 0), **{**kw, 'lift': .012})
        plate(p, S, (93, 180 - seam), (x0, x1), bow=(-top[0] * .8, top[1] * .8), **kw)
    else:
        plate(p, S, (seam, 180 - seam), (x0, x1), bow=(-top[0], top[1]), **{**kw, 'lift': .012})
    plate(p, S, (seam - 2, -(180 + seam) + 2), (x0 + .01, x1 - .01), bow=(low[0], low[1]), **kw)


def finger(K, nm):
    g = K.fing[nm]
    seg, W, th, hero = g['seg'], g['W'], nm == 'thumb', nm == 'index'
    segs = seg if th else seg[1:]
    n = len(segs)
    for k, (q, R, L) in enumerate(segs):
        w, last = W[k], k == n - 1
        jn = f'{nm}_{k + 1}'
        p = K.part(f'{nm}_seg{k + 1}', True)
        yp = (W[k - 1] if k else (.30 if not th else .25)) - .075    # inner half width of the ears this bone turns in
        with at(p, q, R):
            knuckle(p, yp - .060)
            if last:
                a, b = (.170, .145) if hero else (w * .74, w * .63)
                nose(p, L, a, b, .56, hero)
                xe = L - SHOW
                S = Form([.16, .38, .62, xe], [w + .010, w + .012, w * .5 + a * .5 + .022, a + .016], [w * .97, w * .96, w * .45 + b * .5 + .030, b + .017], zn=[w * .92, w * .90, w * .42 + b * .5 + .030, b + .015], e=2.25)
                solid(p, S, .34, xe - .03, -.030, 'dark', 28, 4)
                sleeve(p, S, .22, xe, (.13, .0), (.05, -.0), hero)
                if hero:
                    s0 = .36                                     # top front of the nose, where it starts to fall away
                    x = L - NOSE + NOSE * s0
                    g['pad'] = (q + R @ V(x, 0, b * math.sqrt(1 - s0 ** 2.25)), R[:, 2], R[:, 0])
            else:
                S = Form([.10, .42, L - .5, L - .05], [w - .012, w + .012, w + .006, w - .004], [w * .92, w * .98, w * .95, w * .93], zn=[w * .86, w * .92, w * .90, w * .84], e=2.5)
                solid(p, S, .36, L - .40, -.034, 'dark', 28, 4)
                lugs(p, L, w - .075 + .052)
                sleeve(p, S, .24, L - .25, (.15, .165), (.05, -.05), hero, split=k == 0)
                if hero:                                         # grease nipple and a small data plate
                    o = S(150, .62, .012)
                    p.cyl(o, o + unit(S(150, .62, .2) - S(150, .62, 0)) * .035, .012, 10, .003, 'steel')
        p.done(jn)
        if not last:                                             # two hoses that cross the hinge on top, under the armour
            q2, R2, L2 = segs[k + 1]
            for s in (-1, 1):
                hose(K, f'{nm}_hose{k + 1}{"ab"[(s + 1) // 2]}', q + R @ V(L - .40, s * .085, w * .80), jn, R @ V(.40, 0, .02),
                     q2 + R2 @ V(.40, s * .085, W[k + 1] * .80), f'{nm}_{k + 2}', R2 @ V(.40, 0, -.02), .016)
    if not th:
        q, R, L = seg[0]
        q1, R1, _ = seg[1]
        for s in (-1, 1):
            hose(K, f'{nm}_hose0{"ab"[(s + 1) // 2]}', q + R @ V(L - .42, s * .09, .235), 'wrist2_R', R @ V(.40, 0, .02), q1 + R1 @ V(.42, s * .09, .235), f'{nm}_1', R1 @ V(.40, 0, -.02), .018)
    if hero:
        o, nn, al = g['pad']
        K.anchor('index_tip', o, 'index_3', nn, al)


def hand(K):
    p = K.part('hand', True)
    kw = dict(t=.040, lip=.010, edge=.06, riv=.27, rr=.023, cell=.09, dent=.007, drip=.5)
    for nm, (sd, spl, Ls, ang, W) in FINGERS.items():             # four metacarpals with an armour strip each
        q, R, L = K.fing[nm]['seg'][0]
        with at(p, q, R):
            core(p, [(-.2, octa(.22, .22, .05)), (1.2, octa(.25, .26, .05)), (L - .42, octa(.20, .20, .05))], 'steel')
            lugs(p, L, .30 - .075 + .052, .215, .62, .06)
            S = Form([-.30, .4, 1.4, L], [.335, .335, .335, .325], [.36, .36, .345, .30], zn=[.42, .42, .40, .34], e=3.0)
            plate(p, S, (14, 166), (-.05, L - .27), bow=(-.05, .20), **{**kw, 'lift': .015})
            if nm in ('index', 'little'):                         # the edge of the hand
                a, b = (-68, 10) if nm == 'index' else (170, 248)
                plate(p, S, (a, b), (-.02, L - .29), bow=(0, -.02), **kw)
            rub_pad(p, [(.10, -.20), (.14, -.38), (.30, -.44), (1.62, -.42), (1.78, -.36), (1.82, -.20)], .29, .08, .16, .026, .024, du=.014, nv=18)
            for x in (.35, 1.75):
                p.box((x, 0, -.24), (.16, .60, .12), None, .02, 'steel')
    with at(p, CARP, HAND):
        S = Form([-1.40, -1.1, -.6, .10], [.78, 1.08, 1.42, 1.50], [.40, .46, .50, .46], zn=[.36, .44, .48, .46], cz=[.20, .13, .03, 0], e=3.6)
        solid(p, S, -1.24, .02, -.05, 'dark', 36, 6)
        plate(p, S, (12, 91), (-1.26, .14), bow=(.06, .16), **{**kw, 'lift': .055})
        plate(p, S, (89, 168), (-1.26, .14), bow=(.06, .16), **{**kw, 'lift': .042})
        plate(p, S, (172, 238), (-1.26, .10), **kw)
        plate(p, S, (-58, 8), (-1.26, -.98), **kw)
        plate(p, S, (242, 298), (-1.24, .05), **{**kw, 'mat': 'paint_dark'})
        cheeks(p, (-1.80, 0, .40), Y, .36, 1.06, .13, (1, 0, -.12), .85, .62, 'steel', 8, .018)
        rub_pad(p, [(-1.20, -.20), (-1.16, -.44), (-1.0, -.53), (-.45, -.56), (-.26, -.52), (-.20, -.30)], 1.15, .10, .16, .03, .03, du=.02, nv=50)
        for y in (-.42, .42):                                     # ears for the wrist rams under the hand
            for t in (-.10, .10):
                p.box((-.92, y + t, -.64), (.26, .045, .48), None, .012, 'steel')
    p.done('wrist2_R')
    g = K.fing['thumb']
    p = K.part('thumb_root', True)
    p.cyl(g['root'] - Z * .30, g['root'] + Z * .30, .26, 32, .03, 'steel')
    p.cyl(g['root'] + Z * .30, g['root'] + Z * .36, .15, 6, .01, 'steel')
    with at(p, g['root'], fr(g['f'], g['s'])):
        core(p, [(.05, octa(.24, .24, .05)), (.20, octa(.20, .20, .05))], 'steel')
        lugs(p, .38, .25 - .075 + .052, .19, .34, .05)
    p.done('thumb_0')
    p = K.part('thumb_seat', True)
    with at(p, CARP, HAND):
        for s in (-1, 1):
            p.plate([V(x, y, s * .36 + (.05 if s > 0 else 0)) for x, y in ((-.95, 1.0), (-.10, 1.0), (-.22, 1.80), (-.42, 2.02), (-.68, 2.02), (-.88, 1.80))], .05, .010, 'steel')
    p.done('wrist2_R')
    for nm in list(FINGERS) + ['thumb']:
        finger(K, nm)
    A1, F = K.arm['A1'], K.arm['F']
    M = fr(F, A1)
    e = 1 if A1 @ HS > 0 else -1
    lo = -1. if M[:, 2] @ Z > 0 else 1.                            # which side of the forearm is underneath
    dn = -1. if A1 @ Z > 0 else 1.                               # below the forearm
    hs = 1 if M[:, 2] @ HS > 0 else -1
    for s, nm in ((-1, 'a'), (1, 'b')):
        ram(K, 'wristram_' + nm, ER + M @ V(FO - 3.0, dn * .84, s * .36), 'roll_R', CARP + HAND @ V(-.92, s * hs * .42, -.80), 'wrist2_R', .080, .58, .72)
        p = K.part(f'wristram_ear{nm}')
        for t in (-.105, .105):
            p.box(ER + M @ V(FO - 3.0, dn * .62, s * .36 + t), (.26, .62, .045), M, .015, 'steel')
        p.done('roll_R')
        a, b = ER + M @ V(11.5, s * .2, -lo * .36), CARP + HAND @ V(-1.2, s * e * .35, .56)
        hose(K, 'wristhose_' + nm, a, 'roll_R', F * .9 - M[:, 2] * lo * .5, b, 'wrist2_R', HF * .6 - Z * .2, .04)


# ================================================================================================
# posing
# ================================================================================================
CHAIN = ['waist', 'shoulder_R', 'swing_R', 'twist_R', 'elbow_R', 'roll_R', 'wrist_R', 'wrist2_R']


class Rig:
    """Light handle on the joints of a Heron that is already in the file."""
    def __init__(s, root):
        pre = root.name[:-len('_root')] + '_'
        s.root, s.prefix = root, pre[:-1]
        s.joints = {o.name[len(pre):]: o for o in root.children_recursive if o.type == 'EMPTY'}

    turn = HKit.turn


def load(prefix='HER'):
    return Rig(bpy.data.objects[prefix + '_root'])


FRONT = (.64 * NOSE, 0, -.145 * math.sqrt(1 - .36 ** 2.25))        # foremost point of the pad seen from HER_index_tip
SOCK_CATCH, LEAN_CATCH = (-17.95, -26.1, 12.75), (.80, .34, .50, -7., 15.)
LIMIT = dict(shoulder_R=(-125, 70, .5), swing_R=(-75, 75, .5), twist_R=(-120, 120, .4), elbow_R=(-125, 88, .3), roll_R=(-175, 175, .3), wrist_R=(-64, 64, 1.2), wrist2_R=(-60, 60, 1.0))
_F, _A = unit(WRIST - ER), unit(np.cross(unit(WRIST - ER), HS))
WRIST0 = math.degrees(math.atan2(np.cross(_F, HF) @ _A, _F @ HF))    # the wrist is already bent this much at rest


def rotation(az, pitch, roll=0.):
    """Columns: pointing direction, left, up. Degrees; pitch + = up, roll + = its left side up."""
    a, e, r = (math.radians(q) for q in (az, pitch, roll))
    f = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
    l = V(-math.sin(a), math.cos(a), 0)
    u = np.cross(f, l)
    return np.stack([f, l * math.cos(r) + u * math.sin(r), u * math.cos(r) - l * math.sin(r)], 1)


def bend(nm, *deg):
    """Joint angles for a finger whose bones stand 'deg' below the line of the hand."""
    r = FINGERS[nm][3] if nm in FINGERS else THUMB[1]
    k = len(r)
    return {f'{nm}_{i + 1}': (deg[i] - (deg[i - 1] if i else 0)) - (r[i] - (r[i - 1] if i else 0)) for i in range(k)}


FIST = {**bend('middle', 60, 118, 158), **bend('ring', 67, 128, 170), **bend('little', 74, 136, 176), 'thumb_0': -30., **bend('thumb', 38, 92)}
OPEN = {}


def reach(K, tip, az, pitch, index=(3., 5., 7.), roll=0., curl=1., start=None, elbow=None, end='top', quiet=False):
    """Joint angles that bring the top of the index pad (HER_index_tip) to 'tip', the last bone pointing to azimuth az
    and pitch degrees up. index = how far its three bones hang below the line of the hand. curl = how closed the other
    fingers are (0 rest shape, 1 = fist). start = angles of a neighbouring pose, so a movement stays smooth.
    elbow = wanted height of the elbow. end='front' brings the foremost point of the rubber to 'tip'. Give the result to pose(K, dict)."""
    at_ = {j: np.array(K.at[j]) if hasattr(K, 'at') else np.array(eval(K.root['at'])[j]) for j in CHAIN + ['index_1', 'index_2', 'index_3', 'index_tip']}
    fingers = {**{j: a * curl for j, a in FIST.items()}, **bend('index', *index)}
    rot = lambda a: np.array([[math.cos(a), -math.sin(a), 0, 0], [math.sin(a), math.cos(a), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]])
    T = np.eye(4)                                                # fingertip seen from the hand
    par = 'wrist2_R'
    for j in ('index_1', 'index_2', 'index_3'):
        T = T @ np.linalg.inv(at_[par]) @ at_[j] @ rot(math.radians(fingers[j]))
        par = j
    T = T @ np.linalg.inv(at_['index_3']) @ at_['index_tip']
    if end == 'front':
        T = T @ np.array(Matrix.Translation(FRONT))
    hand_ = np.eye(4)                                            # the hand's own axes seen from its last joint
    hand_[:3, :3] = HAND
    hand_ = np.linalg.inv(at_['wrist2_R']) @ hand_
    G = rotation(az, pitch + index[2], roll)                     # where the hand points
    W = np.eye(4)
    W[:3, :3] = G @ hand_[:3, :3].T
    W[:3, 3] = V(tip) - W[:3, :3] @ T[:3, 3]
    rel, par = [], None
    for j in CHAIN:
        rel.append(np.linalg.inv(at_[par]) @ at_[j] if par else at_[j])
        par = j
    names = CHAIN[1:]
    lo, hi, w = (np.array([LIMIT[j][i] for j in names], float) for i in range(3))
    lo[5], hi[5] = lo[5] - WRIST0, hi[5] - WRIST0
    ref = np.array([(start or {}).get(j, 0.) for j in names], float)

    def chain(x):
        M, el = rel[0], 0.
        for i, r in enumerate(rel[1:]):
            M = M @ r @ rot(math.radians(x[i]))
            if names[i] == 'elbow_R':
                el = M[2, 3]
        return M, el

    def res(x):
        M, el = chain(x)
        r = [(M[:3, 3] - W[:3, 3]) * 5, ((M[:3, :3] - W[:3, :3]) * 12).ravel(), (np.maximum(0, x - hi) + np.maximum(0, lo - x)) * .6, (x - ref) * w * .002]
        if elbow is not None:
            r.append([(el - elbow) * .3])
        return np.concatenate(r)
    best = None
    for x in ([ref] if start else [np.array([a, b, c, 0, 0, 0, 0.]) for a in (-60, 0, 40) for b in (-40, 0, 40) for c in (-60, 0, 60)]):
        lam, r = 1., res(x)
        for _ in range(150):
            J = np.stack([(res(x + e) - r) / 1e-3 for e in np.eye(7) * 1e-3], 1)
            dx = np.linalg.solve(J.T @ J + lam * np.diag(np.diag(J.T @ J) + 1e-6), -J.T @ r)
            r2 = res(x + dx)
            if r2 @ r2 < r @ r:
                done = np.abs(dx).max() < 1e-4
                x, r, lam = x + dx, r2, max(lam * .4, 1e-7)
                if done:
                    break
            else:
                lam = min(lam * 3, 1e8)
        if best is None or r @ r < best[1] @ best[1]:
            best = x, r
    x, r = best
    A = {**fingers, **{j: float(a) for j, a in zip(names, x)}}
    M, el = chain(x)
    A_miss = float(np.linalg.norm((M @ T)[:3, 3] - V(tip)))
    if not quiet or A_miss > .02:
        print('REACH', np.round(tip, 2), 'fingertip off by', round(A_miss * 1000, 1), 'mm, elbow z', round(float(el), 1), {j: round(A[j], 1) for j in names}, flush=True)
    return A


def solve_poses(K):
    P = {'rest': {}}
    P['catch'] = reach(K, TIP_CATCH, -13, 8, (2., 5., 8.), roll=12, elbow=12.)
    P['pin'] = reach(K, TIP_PIN, 22, -21, (2., 6., 11.), roll=4, elbow=14.)
    P['place'] = reach(K, TIP_PLACE, 30, -26, (2., 6., 11.), roll=4, elbow=14., end='front', start=P['pin'])
    K.root['poses'] = json.dumps(P)
    K.root['looks'] = json.dumps({
        'rest': dict(yaw=0., nod=0., shift=(0, 0, 0), lean=(0, 0)),
        'catch': look(K, SOCK_CATCH, LEAN_CATCH[:3], LEAN_CATCH[3:]),                 # leans past its own shoulder to see the sock
        'pin': look(K, (-2.6, -.6, 9.35), (.15, 0, .05), (0, 5)),
        'place': look(K, (-2.4, -.755, 8.95), (.2, 0, .05), (0, 6))})
    print('LOOK', K.root['looks'])
    K.root['at'] = repr({j: np.round(np.array(K.at[j]), 7).tolist() for j in CHAIN + ['index_1', 'index_2', 'index_3', 'index_tip']})
    return P


POSED = ['shoulder_R', 'swing_R', 'twist_R', 'elbow_R', 'roll_R', 'wrist_R', 'wrist2_R'] + [f'{n}_{k}' for n in FINGERS for k in (1, 2, 3)] + ['thumb_0', 'thumb_1', 'thumb_2']


def pose(K, name, moss=None):
    """'rest', 'catch', 'pin', 'place' or a dict of angles from reach(). Switches between the grown-over and the torn moss
    (moss='rest'/'catch' forces one)."""
    A = json.loads(K.root['poses'])[name] if isinstance(name, str) else name
    for j in POSED:
        K.turn(j, z=A.get(j, 0.))
    if isinstance(name, str):
        head(K, **json.loads(K.root['looks'])[name])
    m = moss or ('rest' if name == 'rest' else 'catch')
    for o in K.root.children_recursive:
        n = o.name[len(K.prefix) + 1:]
        if n.startswith('moss_rest') or n.startswith('moss_catch'):
            o.hide_render = o.hide_viewport = not n.startswith('moss_' + m)
    bpy.context.view_layer.update()


def iris(K, open_):
    """0 = nearly shut (aperture 6 cm), 1 = fully open (1.3 m)."""
    a = 36.3 * (1 - .90 * min(1., max(0., open_)))
    for i in range(9):
        K.turn(f'iris_{i}', z=a)


def head(K, yaw=0., nod=0., shift=None, lean=None):
    """Turn the head: yaw +-110, nod -10 (up) .. +36 (down). The neck can also move its platform: shift = (x, y, z) in
    metres (about .7 at most), lean = (to its right, forward) in degrees (about 18). None leaves the neck as it is."""
    K.turn('neck', z=yaw)
    K.turn('head', z=min(36., max(-10., nod)))
    if shift is not None or lean is not None:
        n = K.joints['neck_base']
        if shift is not None:
            n.location = shift
        if lean is not None:
            n.rotation_euler = [math.radians(q) for q in (*lean, 0.)]


def look(K, target, shift=(0., 0., 0.), lean=(0., 0.)):
    """Yaw and nod that point the lens exactly at a place in space, for a given attitude of the neck.
    Use: heron.head(K, **heron.look(K, (x, y, z)))"""
    Rx, Ry = (np.array(Matrix.Rotation(math.radians(q), 3, a)) for q, a in zip(lean, 'XY'))
    Q = Ry @ Rx                                                  # Euler XYZ, x first
    b = NECKT + V(shift)

    def miss(v):
        a, n = (math.radians(q) for q in v)
        R = Q @ np.array(Matrix.Rotation(a, 3, 'Z')) @ np.array(Matrix.Rotation(n, 3, 'Y'))
        h = b + Q @ np.array(Matrix.Rotation(a, 3, 'Z')) @ (HEADP - NECKT)
        d = R.T @ (V(target) - h - R @ (EYE - HEADP))
        return np.array([math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))])
    v = np.zeros(2)
    for _ in range(40):
        m = miss(v)
        v = v + np.clip(np.array([m[0], -m[1]]) * .8, -25, 25)
        if np.abs(m).max() < 1e-4:
            break
    return dict(yaw=float(v[0]), nod=float(v[1]), shift=tuple(shift), lean=tuple(lean))


def gun(K, lift=0., swing=0., recoil=0.):
    K.turn('elbow_L', z=-lift)
    K.turn('twist_L', z=-swing)
    K.turn('barrel', slide=(0, 0, -recoil))


def check_rams(K):
    """Do all rods stay inside their barrels in every pose?"""
    bad = 0
    for ps in ('rest', 'catch', 'pin', 'place'):
        pose(K, ps)
        for n, (L, lb, lr, lm, r) in K.rams.items():
            a = K.joints[n + '_a'].matrix_world.translation
            b = K.joints[n + '_b'].matrix_world.translation
            d = (a - b).length
            top = lb + lr - r * .4 + max(0., lm - 1.2 * r)
            if d < lr + r * .3 or d < lb + r or d > top:
                bad += 1
                print(f'RAM {ps} {n}: rest {L:.2f} now {d:.2f}, allowed {max(lr + r * .3, lb + r):.2f} .. {top:.2f}')
    print('RAM problems', bad, flush=True)
    pose(K, 'rest')


def save_tip(K, path, ps='catch'):
    """World-space triangles of the last index bone with its rubber, for draping the sock."""
    pose(K, ps)
    ob = K.parts['index_seg3']
    M = np.array(ob.matrix_world)
    me = ob.data
    P = np.empty(len(me.vertices) * 3, 'f')
    me.vertices.foreach_get('co', P)
    P = (P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    me.calc_loop_triangles()
    F = np.empty(len(me.loop_triangles) * 3, 'i')
    me.loop_triangles.foreach_get('vertices', F)
    A = np.array(K.joints['index_tip'].matrix_world)
    np.savez(path, P=P, F=F.reshape(-1, 3), tip=A[:3, 3], up=A[:3, 2], along=A[:3, 0])
    k = P @ A[:3, 0]
    print('TIP', ps, len(P), 'points', len(F) // 3, 'triangles, box', np.round(P.min(0), 3), np.round(P.max(0), 3), 'front end', np.round(P[k.argmax()], 3), flush=True)
    pose(K, 'rest')


# ================================================================================================
def build(plants=True):
    kit.PAINT = 'heron'
    K = HKit(11, 'HER')
    make_joints(K)
    body(K)
    neck_head(K)
    arm_l(K)
    arm_r(K)
    hand(K)
    for s in 'LR':
        leg(K, s)
    brace(K)
    K.anchor('muzzle', MUZ, 'barrel', X)
    K.anchor('pot', (-12.45, 0, GZ - .655), 'barrel')
    K.anchor('pulley_a', (-11.72, -.6, GZ), 'barrel')
    K.anchor('pulley_b', (-11.72, .6, GZ), 'barrel')
    K.write_drips()
    solve_poses(K)
    if plants:
        try:
            import heron_plants
            heron_plants.grow(K)
        except ImportError:
            print('no plants yet')
    iris(K, .45)
    pose(K, 'rest')
    return K


if __name__ == '__main__':
    import time
    t0 = time.time()
    out = sys.argv[sys.argv.index('--') + 1]
    kit.fresh()
    K = build('bare' not in sys.argv)
    check_rams(K)
    for ps in ('catch', 'pin', 'place'):
        save_tip(K, os.path.join(os.path.dirname(out), f'tip_{ps}.npz'), ps)
    bpy.context.view_layer.update()
    n = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in K.col.objects if o.type == 'MESH')
    print('HERON triangles', n, 'objects', len(K.col.objects), 'seconds', round(time.time() - t0))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
