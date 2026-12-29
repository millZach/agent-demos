"""At Ease, episode 1: THE OX. A broad, heavy humanoid machine in thick cast armor, 34 m standing,
about 25 m as it kneels behind its gun: left knee down, right knee up, back a little bent.

    import ox
    K = ox.build()                     # everything inside collection OX, rest pose
    K = ox.load()                      # the same handle after opening ox.blend or appending collection OX
    ox.pose(K, 'rest' | 'catch' | 'pin' | 'place')
    ox.head(K, yaw, nod)               degrees from rest: yaw + = towards its free hand (+Y), nod + = down
    ox.look(K, s)      lens on its rail: -1 = towards its gun (-Y), +1 = towards its free hand (+Y)
    ox.glass_tilt(K, x, y)             degrees: the optical tube in its ball seat, x + = down, y + = towards +Y; no numbers = 0:58
    ox.iris(K, t)      0 = small, 1 = wide open
    ox.lamp(K, v)      signal lamp behind the glass, 0 = off, 1 = the pulse at its brightest
    ox.setter(K, t)    0 = folded behind the closed palm doors, 1 = out
    ox.wrist(K, roll, bend, spin)      the small wrist behind the jaws
    ox.jaws(K, t)      0 = tips closed, 1 = wide open, or one value per jaw; ox.JAWS_PIN holds a clothespin
    ox.hold(K, ox.reach(at=, yaw=))    whole arm so that the jaws hold a clothespin at that place
    ox.gunlift(K, deg) lifts the gun about the elbow (0.4 = a hand's width at the muzzle)
Anchors (empties): OX_pin (parent the root of sock.clothespin to it, opened 1.0: the jaws of 'pin' and 'place' are closed on that one), OX_grip (between the jaw tips, local z = pointing direction), OX_pulley_a (y -0.6) and
OX_pulley_b (y +0.6): axle of the flat 0.35 m wheels (local z up), OX_muzzle. scene['wet'] = 0..1 darkens and wets every Ox material.

Run by itself it saves the .blend:
    WHO=atease room 12 nice -n 10 blender -b --python-exit-code 1 -P src/ox.py -- [nogreen]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix

import kit
from kit import Kit, V, euler, frame, unit
from ox_kit import OP, Limb, ccw, fillet, inset2, rrect, smooth, spl, vnoise

import ox_mats                                      # registers the Ox's own materials
from ox_fine import eye, glass_tilt, iris, jaws, lamp, look, setter, setter_build, wrist, close_on
from ox_fine import BASE, BAY, GRAB, HUB, JAW_DIR, KNEE, OUT_ANGLE

BODY_Y = 7.
X, Y, Z = np.eye(3)
XZ = np.stack([X, Z, -Y], 1)                        # outlines drawn in (x, z), pulled along -y

# ---- skeleton ----------------------------------------------------------------------------------
SH_R, SH_L, EL_L, GUN = V(24, 14, 18), V(24, 0, 18), V(28, 0, 9), 16.                    # GUN = elbow to muzzle face
WAIST, LEAN = V(25.8, 7, 12.2), 15.                                                        # chest leans over the gun
CHEST = np.stack([-X, -Y, Z], 1) @ euler(0, LEAN, 0)                                       # columns: forward, its left, up
EYE_C, NOD0, NODAX = V(19.5, 7, 21.5), 8., V(22.7, 7, 19.45)
HEAD = euler(0, -NOD0, 0)                                                                  # columns: into the head, +Y, up
HIP_L, HIP_R, LT, LS = V(25.7, 4.35, 10.0), V(25.7, 10.0, 10.25), 8.475, 7.0
L1, L2 = 14.9, 14.3
JOINTS_R = ('shoulder_R', 'abduct_R', 'twist_R', 'elbow_R', 'roll_R', 'wrist_R', 'yaw_R')
AX = (('y', 1), ('x', -1), ('z', 1), ('y', 1), ('z', 1), ('y', 1), ('x', 1))
HANG = np.stack([-X, Y, -Z], 1)                                                            # limb hanging: x forward, z down the limb


def chain(a, S=SH_R, ax=AX, step={3: L1, 5: L2}):
    """Angles (degrees) -> list of (axle direction, point, frame after the joint)."""
    R, P, out = HANG.copy(), V(S).copy(), []
    for i, (c, s) in enumerate(ax):
        if i in step:
            P = P + R[:, 2] * step[i]
        axle = R[:, 'xyz'.index(c)] * s
        t = a[i] * s
        R = R @ euler(*(t if q == c else 0 for q in 'xyz'))
        out.append((axle, P.copy(), R.copy()))
    return out


def solve(W, h, n, elbow, start):
    """Angles that bring the wrist to W with the fingers along h and the palm facing n; the elbow stays
    as near to 'elbow' as the arm allows."""
    h = unit(h)
    n = unit(V(n) - h * (V(n) @ h))
    T = np.stack([n, np.cross(h, n), h], 1)
    a = np.array(start, float)

    def err(a):
        c = chain(a)
        return np.concatenate([(c[6][1] - W) * 10, ((c[6][2] - T) * 30).ravel(), (c[3][1] - elbow) * .02, a * 2e-4])
    lam = 1.
    e = err(a)
    for _ in range(400):
        J = np.stack([(err(a + np.eye(7)[i] * .01) - e) / .01 for i in range(7)], 1)
        d = np.linalg.solve(J.T @ J + lam * np.eye(7) * 1e-2, -J.T @ e)
        d *= min(1, 15 / max(1e-9, np.abs(d).max()))
        e2 = err(a + d)
        if e2 @ e2 < e @ e:
            a, e, lam = a + d, e2, lam * .5
        else:
            lam *= 4
        if np.abs(d).max() < 1e-6:
            break
    c = chain(a)
    return a, np.linalg.norm(c[6][1] - W), np.linalg.norm(c[6][2] - T)


REST_W, REST_H, REST_N, REST_E = V(12.6, 21.9, 4.82), V(-.16, .02, -.99), V(1, .10, -.14), V(25., 24.5, 9.5)
# the clothespin at 0:41: root of sock.clothespin (bite at z 0, spring .034, tails to .085), upright, boards side by side for the camera
PIN_AT, PIN_YAW, PIN_LEAN, PIN_OPEN = V(-1.8, .3, 9.486), -17., 5., 1.
ROD, HAND_UP, PIN_E = unit(V(-.62, -.72, -.30)), V(-.25, .15, 1.), V(12.5, 13., 13.)
JAW_LEAN, JAW_FORE, PINCH = 38., 14., .072                   # jaws lean from upright (towards pin +x, and forward); height of the grip


def pin_points(opened):
    """Outline of the two boards of sock.clothespin as surface points, in its own frame."""
    prof = np.array([(.034, .0084), (.052, .0106), (.083, .0148), (.085, .0138), (.085, .0116), (.060, .0070), (.040, .0012)])      # as in sock.clothespin
    q = np.concatenate([np.linspace(prof[i], prof[i + 1], 40) for i in range(len(prof) - 1)])
    out = []
    for s in (-1, 1):
        a = math.radians(opened * 7.5) * s
        x, z = s * q[:, 1], q[:, 0] - .034
        out += [np.column_stack([x * math.cos(a) - z * math.sin(a), np.full(len(q), y), x * math.sin(a) + z * math.cos(a) + .034]) for y in np.linspace(-.0052, .0052, 25)]
    return np.concatenate(out)


def reach(at=PIN_AT, yaw=PIN_YAW, lean=PIN_LEAN, opened=PIN_OPEN, rod=ROD, start=(60, 0, 0, 25, 0, -40, 0), up=HAND_UP, elbow=PIN_E, jaw=(JAW_LEAN, JAW_FORE)):
    """Everything the arm needs to hold a clothespin with its root at 'at', turned by yaw. -> dict for hold()."""
    P = euler(0, 0, yaw) @ euler(0, lean, 0)                           # columns: opening direction, across, tails up
    a, b = np.radians(jaw)
    rod = unit(rod)
    dj = unit(-P[:, 2] * math.cos(a) - P[:, 0] * math.sin(a) - P[:, 1] * math.sin(b))
    u = unit(-P[:, 0] - dj * (-P[:, 0] @ dj))                           # jaw 1 goes to the board on the far side
    J = np.stack([np.cross(u, dj), u, dj], 1)
    grab = V(at) + P[:, 2] * PINCH
    knee = grab - dj * (HUB + GRAB - KNEE)
    e = unit(V(up) - rod * (rod @ V(up)))
    c, s = JAW_DIR[2], JAW_DIR[0]                                        # rod in the hand: along the palm normal and the fingers
    h, n = c * rod + s * e, s * rod - c * e
    H = np.stack([n, np.cross(h, n), h], 1)
    ang, *err = solve(knee - H @ (BASE + JAW_DIR * KNEE), h, n, elbow, start)
    C = chain(ang)[6][2] @ euler(0, OUT_ANGLE, 0)
    M = C.T @ J
    w = np.degrees([math.atan2(M[1, 2], M[0, 2]), math.acos(np.clip(M[2, 2], -1, 1)), math.atan2(M[2, 1], -M[2, 0])])
    q = (pin_points(opened) @ P.T + V(at) - (grab - dj * (HUB + GRAB - HUB))) @ J
    return dict(arm=ang, wrist=w, jaws=close_on(q), pin=(J.T @ P, J.T @ (V(at) - grab)), err=err)


A_REST, *E_REST = solve(REST_W, REST_H, REST_N, REST_E, (0, 45, 0, 80, 0, 40, 0))
PIN = reach()
A_PIN, E_PIN, JAWS_PIN = PIN['arm'], PIN['err'], PIN['jaws']
# 0:46.4: the same grip on the same clothespin, now upright over the rope at y -.755, boards on both sides of it
PLACE = reach(V(-2.38, -.74, 9.06 - PINCH), 90., 0., PIN_OPEN, V(-.62, -.55, -.55), tuple(A_PIN), V(-.25, .15, 1.), V(12.5, 12.5, 13.5))
ARM = dict(pin=PIN, place=PLACE)
LIFT = np.array([20., 30., 0, -30., 0, 0, 0])                                                # halfway the arm swings this far out and up, round the raised knee
C_REST = chain(A_REST)

# legs: hip (three axles), knee, ankle, ball of the foot
LEG = ('hip', 'hipab', 'hiptw', 'knee', 'ankle', 'toe')
LEG_AX = (('y', 1), ('x', -1), ('z', 1), ('y', 1), ('y', 1), ('y', 1))
BALL = V(2.9, 0, 1.45)                              # ball of the foot from the ankle (forward, -, down)


def leg_angles(H, knee, shin, sole, toe):
    """Joint angles from the directions of thigh, shin, foot sole and toe sole."""
    d = HANG.T @ unit(V(knee) - H)
    q, p = math.asin(d[1]), math.atan2(d[0], d[2])
    R = HANG @ euler(0, math.degrees(p), 0) @ euler(-math.degrees(q), 0, 0)
    ax = unit(np.cross(unit(V(knee) - H), shin))
    ax = R.T @ (ax if ax[1] > 0 else -ax)
    t = math.atan2(-ax[0], ax[1])
    R = R @ euler(0, 0, math.degrees(t))
    out = [math.degrees(p), math.degrees(q), math.degrees(t)]
    for z in (shin, sole, toe):
        v = R.T @ unit(z)
        k = math.degrees(math.atan2(v[0], v[2]))
        R = R @ euler(0, k, 0)
        out.append(k)
    return np.array(out)


def leg_chain(a, H):
    c = chain(a, H, LEG_AX, {3: LT, 4: LS})
    ax, P, R = c[4]
    c[5] = (c[5][0], P + R @ BALL, c[5][2])
    return c


A_LEG = dict(L=leg_angles(HIP_L, HIP_L + V(1.05, -1.5, -8.28), V(.954, .03, .30), V(.995, 0, -.1), V(0, 0, -1)),
             R=leg_angles(HIP_R, HIP_R + V(-7.6, 3.55, -1.27), V(0, 0, -1), V(0, 0, -1), V(0, 0, -1)))
C_LEG = {s: leg_chain(A_LEG[s], H) for s, H in (('L', HIP_L), ('R', HIP_R))}

FINGERS = {  # knuckle, middle, tip joint in degrees, positive = curl towards the palm; thumb: swing, bend 1, bend 2
    'rest': dict(f1=(14, 88, 34), f2=(12, 90, 36), f3=(9, 93, 38), thumb=(18, 24, 22)),
    'pin': dict(f1=(-10, 13, 10), f2=(-6, 17, 13), f3=(0, 24, 17), thumb=(-24, 6, 10)),
    'place': dict(f1=(-12, 12, 9), f2=(-9, 15, 12), f3=(-4, 22, 16), thumb=(-26, 5, 9)),
}
HEADS = dict(rest=(0, 0), catch=(-24, 6), pin=(-12, 10), place=(-14, 11))         # yaw, nod


# ---- body -----------------------------------------------------------------------------------------
# chest frame: x forward, y to its left (the gun side), z up; origin at the waist
def trunk(rows):
    """rows of (height, front, back, half width, squareness)"""
    return Limb([(z, (f + b) / 2, 0, f - b, 2 * h, n) for z, f, b, h, n in rows])


TR = trunk([(.2, 2.9, -4.2, 4.1, 2.8), (1.2, 3.5, -5.4, 4.35, 2.6), (2.4, 4.15, -6.4, 4.55, 2.5), (3.8, 4.6, -7.4, 4.65, 2.4), (5.2, 4.55, -7.9, 4.8, 2.4), (6.55, 4.0, -8.0, 4.8, 2.5)])
HU = trunk([(6.2, -2.6, -8.02, 4.8, 2.9), (7.4, -3.0, -7.85, 4.7, 2.9), (8.6, -3.35, -7.35, 4.35, 2.8), (9.5, -3.7, -6.6, 3.6, 2.8)])
deg = lambda d: d / 360
LIP = (.045, .19, 'abcd')


def collar(A, H):
    """Armor wall around the neck, high behind the head. World frame about the neck; A in turns from the front, H 0..1 upwards."""
    A, H = np.asarray(A, float), np.asarray(H, float)
    c, s = np.cos(2 * np.pi * A), np.sin(2 * np.pi * A)
    b = 1 - smooth(np.abs(A - .5), .08, .34)
    q = 4.12 - 1.22 * smooth(c, .0, .95) + .20 * H * (1 + b)
    return np.stack([-q * c, q * s, 17.75 + H * (1.15 + 2.55 * b)], -1)


def on_limb(L, a, z, off=0.):
    """Point and normal on a limb surface at angle a (degrees) and height z."""
    S = L.S(off)
    q = S(np.array([deg(a) - 1e-3, deg(a) + 1e-3, deg(a), deg(a), deg(a)]), np.array([z, z, z - .01, z + .01, z]))
    return q[4], unit(np.cross(q[1] - q[0], q[3] - q[2]))


def body(K):
    K.joint('pelvis', (25.8, 7, 10.3), axis=Z)
    K.joint('waist', WAIST, axis=Y, parent='pelvis')
    rng = K.rng
    hits = [(V(4.2, 2.4, 4.6), .5, .16), (V(4.1, -3.0, 5.5), .34, .1), (V(-7.9, 1.6, 4.4), .55, .17), (V(-6.9, -2.6, 8.6), .42, .13)]
    bl = (.125, .52, .05)
    p = OP(K, 'chest', CHEST, WAIST, warp=.022)
    TR.solid(p, 1.30, None, nu=96, nz=14)
    trunk([(-.05, 1.0, -3.2, 3.3, 3), (.8, 1.2, -4.2, 3.7, 3), (1.6, 1.8, -5.0, 4.0, 3)]).solid(p, nu=72, nz=6)          # dark waist behind the lames
    HU.solid(p, nu=80, nz=8)
    # breast: two broad plates over a row of belly lames, a narrow strip covers the joint
    for s in (1, -1):
        us = [deg(6), deg(56)] if s > 0 else [deg(-56), deg(-6)]
        TR.clad(p, us, [2.35, 6.5], .36, .30, .08, .1, .07, 'paint', LIP, bl, hits=hits, dent=.03)
        us = [deg(x) for x in (0, 38, 76, 108)] if s > 0 else [deg(-x) for x in (108, 76, 38, 0)]
        TR.clad(p, us, [1.42, 2.42], .20, .24, .07, .11, .06, 'paint', LIP, bl, hits=hits, jitter=.03)
    TR.clad(p, [deg(-5.4), deg(5.4)], [2.42, 6.45], .33, .22, .05, .1, .05, 'paint', None, (.1, .5, .04))
    p.done('waist')
    p = OP(K, 'back', CHEST, WAIST, warp=.022)
    # back: big shells like roof tiles from the hump down to the belt; the flanks run on behind the shoulders
    us = [deg(x) for x in (108, 143, 217, 252)]
    TR.clad(p, us, [.25, 1.7, 3.75, 6.35], .24, .28, .08, .12, .07, 'paint', LIP, bl, hits=hits, lap=-.16, dent=.03, jitter=.03)
    HU.clad(p, [deg(x) for x in (84, 143, 217, 276)], [6.4, 8.35, 9.35], .30, .28, .08, .12, .07, 'paint', LIP, bl, hits=hits, lap=-.10, dent=.03, jitter=.03)
    for s in (1, -1):                                              # flanks below the shoulder drums
        TR.clad(p, [deg(60), deg(107.5)] if s > 0 else [deg(-107.5), deg(-60)], [2.45, 3.95], .27, .24, .07, .1, .06, 'paint', LIP, bl, hits=hits)
    # crown of the hump: a thick lid with a raised rim
    U = np.arange(96) / 96
    rings = [HU.S(o)(U, np.full(96, 9.4)) * V(1, 1, 0) + V(0, 0, z) for z, o in ((9.30, .34), (9.46, .36), (9.52, .33), (9.54, .28), (9.545, .10), (9.53, .06), (9.56, -.3), (9.66, -1.0))]
    p.loft(rings, 'paint', (False, True))
    p.done('waist')

    p = OP(K, 'collar', None, V(NODAX[0], 7, 0), warp=.016)
    seams = [-.085, .085, .205, .335, .445, .555, .665, .795, .915]
    for i in range(8):
        l = rng.uniform(0, .04)
        S = lambda A, H, l=l: collar(A, H) + np.stack([-np.cos(2 * np.pi * A), np.sin(2 * np.pi * A), 0 * A], -1) * l
        on = p.sheet2(S, seams[i] + .0014, seams[i + 1] - .0014, 1, 0, .30, .14, .08, 'paint', (.06, .20, 'abc'), dent=.02)
        p.rimbolts(on, .13, .5, .05)
        if i in (3, 5):
            q, n = on(.5, .4)
            p.lug(q - n * .05, frame(n, V(0, 1, 0)), .5)
    p.done('waist')
    # shelf between collar and shoulders
    p = OP(K, 'shelf', CHEST, WAIST, warp=.018)
    for s in (1, -1):
        for a, b in ((-3.15, -.3), (-.25, 2.0), (2.05, 3.95)):
            def S(U, W, s=s):
                f = np.clip((U + .6) / 4.6, -1, 1)
                e = 5.0 * (1 - np.abs(f) ** 3.4) ** (1 / 3.4) * np.ones_like(W)
                y = 2.6 + (np.maximum(e, 3.0) - 2.6) * W
                return np.stack([U, s * y, 6.98 - .32 * np.clip(W, 0, 2) ** 2.2 - .10 * np.abs(f) ** 2], -1)
            on = p.sheet2(S, a, b, *((0, 1) if s > 0 else (1, 0)), .3, .16, .07, 'paint', (.045, .17, 'abcd'), dent=.02)
            p.rimbolts(on, .12, .5, .045)
    p.done('waist')

    p = OP(K, 'body_fit', CHEST, WAIST)
    f3 = lambda n, x=-Y: np.stack([unit(x - n * (n @ x)), np.cross(n, unit(x - n * (n @ x))), n], 1)
    q, n = on_limb(TR, 180, 5.05, .52)
    p.grille(q, 2.3, 1.7, 9, f3(n), .16, 'paint')
    q, n = on_limb(TR, 180, 2.7, .52)
    p.grille(q, 1.7, 1.2, 7, f3(n), .14, 'paint')
    q, n = on_limb(HU, 180, 7.3, .50)
    p.hatch(q - n * .06, f3(n), 1.0, 1.0, 'paint')
    up = unit(CHEST.T @ V(.10, 0, 1.))
    for s in (-1, 1):                                          # exhausts: short stubs behind the crown, one cap stuck open
        q = V(-7.35, s * 2.7, 8.35)
        p.lathe(q, up, [(0, .50), (.55, .50), (.55, .50), (.62, .38), (.62, .38), (1.55, .35), (1.55, .35), (1.58, .41), (1.58, .41), (1.80, .41), (1.80, .41), (1.80, .335), (1.80, .335), (.9, .32)], 36, 'steel')
        p.lathe(q, up, [(.9, 0), (.9, .33)], 36, 'dark')
        p.bolt_ring(q + up * .55, up, .44, 10, .03)
        fr = frame(up, X)
        t = math.radians(9 if s > 0 else 58)
        hinge = q + up * 1.83 - fr[:, 0] * .41
        fl = fr @ euler(0, -math.degrees(t), 0)
        p.lathe(hinge + fl[:, 0] * .41, fl[:, 2], [(0, 0), (0, .43), (.03, .44), (.03, .44), (.05, .42), (.05, 0)], 32, 'steel')
        p.cyl(hinge - Y * .16, hinge + Y * .16, .03, 12, .005, 'steel')
    for s in (1, -1):                                          # way up for a crew: irons on the flanks, hatch, grille, rails on the crown
        zz = np.arange(1.0, 8.2, .34)
        P_ = [on_limb(TR if z < 6.4 else HU, s * 122, z, .50) for z in zz]
        T_ = [unit(np.cross(n, Z)) for q, n in P_]
        p.rungs([q for q, n in P_], [n for q, n in P_], T_)
        q, n = on_limb(TR, s * 100, 5.3, .06)
        q, n = on_limb(TR, s * 128, 5.2, .52)
        pts = [HU.S(.05)(np.array([deg(s * a)]), np.array([9.4]))[0] * V(1, 1, 0) + V(0, 0, 9.54) for a in (62, 95, 128, 155)]
        p.rail(pts, CHEST.T @ Z, .95, gap=1 if s > 0 else None)
        for k, (rr, dz) in enumerate(((.10, 0), (.075, .28), (.075, .5))):      # hoses into the shoulders
            p.cable([V(2.7 - .1 * k, s * 4.3, 5.7 + dz * .4), V(2.45, s * 4.95, 6.2 + dz * .5), V(1.7, s * 5.5, 6.75 + dz * .4), V(1.1, s * 5.85, 6.55 + dz * .3)], rr, 10, 'rubber')
    q, n = on_limb(TR, 0, 4.4, .55)
    p.hatch(q - n * .03, np.stack([Y, np.cross(n, Y), n], 1), .62, .95, 'paint', False)
    p.done('waist')

    # neck: ring on the chest
    p = OP(K, 'neckring', None, V(NODAX[0], 7, 0))
    p.lathe((0, 0, 17.0), Z, [(0, 2.95), (1.42, 2.85), (1.42, 2.85), (1.48, 2.7), (1.48, 0)], 96, 'paint_dark')
    p.bolt_ring((0, 0, 18.42), Z, 2.74, 40, .045)
    p.done('waist')

    # pelvis: keel between the legs, belt ring above them, skirt plates hinged on the belt
    p = OP(K, 'pelvis', None, (25.8, 7, 0), warp=.015)
    p.rbox((0, 0, 10.3), (3.4, 2.7, 3.8), None, .45, 4, .4, 'paint_dark')
    KE = Limb([(8.7, 0, 0, 2.05, 1.65, 4.5), (9.4, 0, 0, 2.2, 1.75, 4.5), (11.2, 0, 0, 2.2, 1.75, 4.5), (11.8, 0, 0, 2.1, 1.7, 4.5)])
    KE.clad(p, [.36, .64], [8.75, 10.05, 11.65], .02, .12, .06, .12, .05, 'paint', (.05, .18, 'abcd'), (.1, .30, .036), dress=.6)
    for s in (-1, 1):                                           # drain pipe and hoses down the keel
        p.cable([V(-1.75, s * 1.05, 12.3), V(-2.35, s * 1.0, 11.6), V(-2.42, s * 1.02, 10.4), V(-2.38, s * .95, 9.2), V(-1.7, s * .8, 8.6)], .07 if s > 0 else .05, 10, 'steel' if s > 0 else 'rubber')
        for z in (11.2, 9.8):
            p.box((-2.38, s * 1.0, z), (.16, .22, .07), None, .01, 'steel')
    B = Limb([(11.7, 1.3, 0, 4.0, 6.6, 3.4), (12.1, 1.25, 0, 4.7, 7.6, 3.4), (12.75, 1.25, 0, 4.9, 7.8, 3.4)])
    B.solid(p, nu=96, nz=6, mat='paint', r=.12)
    for a in np.arange(4, 360, 9):
        q, n = on_limb(B, a, 12.42, 0)
        p.rivet(q, n, .06)
    p.done('pelvis')
    for s, n in ((-1, 'a'), (1, 'b')):                            # hold the trunk up over the keel
        K.piston('waistram_' + n, V(23.05, 7 + s * (.85 if s > 0 else 1.5), 10.9), 'pelvis', WAIST + CHEST @ V(2.55, -s * (.8 if s > 0 else 1.5), 1.30), 'waist', .26, .6, 'paint_dark')
    p = OP(K, 'skirt', None, (25.8, 7, 0), warp=.018)              # angle 0 = back, 90 = free side (+Y), 180 = front, 270 = gun side
    for a0, a1, L, fl in ((-42, 42, 3.0, .50), (43, 74, 2.8, .30), (75, 104, 1.9, .16), (163, 197, 1.5, .10), (222, 254, 1.5, .10), (256, 285, 2.6, .02), (286, 317, 2.8, .26)):
        def S(A, H, L=L, fl=fl):
            q = B.S(.13)(A, np.full(np.shape(A), 12.2))
            n = B.S(.63)(A, np.full(np.shape(A), 12.2)) - q
            H = np.asarray(H, float)[..., None]
            return q + n * 2 * (fl * np.sin(np.clip(H, -.1, 1.1) * 1.4) + .05) * V(1, 1, 0) - Z * (H * L - .12)
        on = p.sheet2(S, deg(a0) + .002, deg(a1) - .002, 1., 0., .24, .15, .07, 'paint', LIP, hits=[(V(3.6, -1.2, 10.8), .45, .13)], dent=.025)
        p.rimbolts(on, .12, .46, .046)
        for t in (.22, .78):
            q, n = on(t, .985)
            b = unit(np.cross(Z, n))
            p.cyl(q - b * .30 + n * .02, q + b * .30 + n * .02, .10, 18, .02, 'steel')
    p.done('pelvis')


def dens(poly, step):
    """More points along the straight sides of an outline."""
    out = []
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * t for t in np.linspace(0, 1, n, False)]
    return out


# ---- head: a low wide cast turret in a fork, not a face ----------------------------------------------------
_plan = lambda A, f=1.: np.stack([2.0 - 2.75 * np.cos(A) * f / (np.abs(np.cos(A)) ** 3.2 + np.abs(np.sin(A)) ** 3.2) ** (1 / 3.2),
                                  3.65 * np.sin(A) * f / (np.abs(np.cos(A)) ** 3.2 + np.abs(np.sin(A)) ** 3.2) ** (1 / 3.2)], -1)


def bend(P):
    """The front of the head is bowed: its ends fall back, the middle stays flat for the rail."""
    P = np.array(P, float)
    P[:, 0] += .60 * np.clip((np.abs(P[:, 1]) - 1.5) / 1.6, 0, 1.2) ** 2
    return P


def head_build(K):
    K.joint('headyaw', V(NODAX[0], 7, 18.5), axis=-Z, parent='waist')
    K.joint('headnod', NODAX, axis=-Y, parent='headyaw')
    # short thick neck: turntable, clevis with the nod axle, rams and hoses round it
    p = OP(K, 'neck', None, V(NODAX[0], 7, NODAX[2]), warp=.006)
    p.lathe((0, 0, 0), Z, [(-.72, 1.96), (-.60, 1.96), (-.60, 1.96), (-.56, 1.86), (-.40, 1.84), (-.40, 1.84), (-.36, 1.93), (-.24, 1.93), (-.20, 1.83), (-.20, 1.83), (-.04, 1.81), (0, 1.90), (.10, 1.90), (.14, 1.80), (.14, 1.80), (.16, 1.5), (.16, 0)], 80, 'paint')      # armored neck drum, ribbed
    p.bolt_ring((0, 0, .16), Z, 1.68, 28, .035)
    p.lathe((0, 0, -1.0), Z, [(0, 2.3), (.03, 2.55), (.03, 2.55), (.30, 2.55), (.30, 2.55), (.36, 2.35), (.36, 0)], 96, 'paint_dark')
    p.bolt_ring((0, 0, -.70), Z, 2.44, 36, .035)
    p.lathe((0, 0, 0), Z, [(-.70, 1.02), (-.60, .98), (-.60, .98), (-.56, 1.06), (-.44, 1.06), (-.40, .98), (-.36, .98), (-.32, 1.06), (-.20, 1.06), (-.16, .96), (-.10, .90), (-.10, 0)], 56, 'paint_dark')     # stem between the cheeks
    for s in (-1, 1):
        o = fillet([(-1.25, -.72), (1.25, -.72), (.72, .15), (.45, .52), (-.45, .52), (-.72, .15)], [.1, .1, .35, .3, .3, .35], 5)
        p.extr(o, -s * 1.12 - .19, -s * 1.12 + .19, XZ, (0, 0, 0), .06, 3, 'paint')
        p.disc((0, s * 1.30, 0), Y * s, .46, .16, .04, 'steel', 36)
        p.bolt_ring((0, s * 1.31, 0), Y * s, .56, 8, .03)
    p.done('headyaw')
    O = V(EYE_C)
    p = OP(K, 'headshell', HEAD, O, warp=.012)
    hits = [(V(1.6, -3.1, .7), .42, .13), (V(3.9, 2.0, .2), .5, .16)]
    _z = [-1.18, -1.02, -.62, -.05, .42, .80, 1.10, 1.30, 1.41]                # one curve from the belly up to the crown
    _f = spl(_z, [.80, .925, .99, 1., .985, .925, .80, .60, .35])
    def wall(A, H):                                            # A from the front (0) round the +Y side, H -1..1
        q = _plan(A) - V(2.0, 0)
        f = _f(H)
        return np.stack([2.0 + q[..., 0] * f, q[..., 1] * f, H * np.ones_like(f)], -1)
    seams = np.radians([44, 84, 131, 180, 229, 276, 316])
    for i in range(6):
        S = lambda A, H, l=K.rng.uniform(0, .025): wall(A, H) * V(1, 1, 1) + np.stack([-np.cos(A), np.sin(A), 0 * A], -1) * l
        on = p.sheet2(S, seams[i] + .006, seams[i + 1] - .006, .50, -1.10, .30, .12, .07, 'paint', (.040, .17, 'abc'), hits, dent=.018)
        p.rimbolts(on, .1, .42, .042)
    # roof: heavy plates over the shoulder of the dome, a crown plate on top, then the bottom
    seams = np.radians([38, 106, 180, 254, 322])
    for i in range(4):
        S = lambda A, H, l=.05 + K.rng.uniform(0, .02): wall(A, H) + np.stack([-np.cos(A) * .6, np.sin(A) * .6, 0 * A + .7], -1) * l
        on = p.sheet2(S, seams[i] + .006, seams[i + 1] - .006, 1.20, .47, .26, .12, .06, 'paint', (.038, .16, 'abcd'), hits, dent=.018)
        p.rimbolts(on, .1, .42, .042)
    A = np.linspace(0, 2 * np.pi, 96, False)
    ring = lambda f, z, dx=0.: np.column_stack([_plan(A, f) + V(dx, 0), np.full(96, z)])[::-1]
    p.loft([ring(.60, 1.10), ring(.735, 1.17), ring(.74, 1.30), ring(.725, 1.335), ring(.69, 1.35), ring(.67, 1.352), ring(.4, 1.42), ring(.1, 1.44)], 'paint', (False, True))
    p.loft([ring(.90, 1.02), ring(.70, 1.16)], 'paint_dark', (False, False))
    p.loft([ring(.30, -1.36), ring(.62, -1.32), ring(.82, -1.20), ring(.90, -1.02)], 'paint_dark', (True, False))
    for a in np.radians(np.arange(8, 360, 13)):
        q = _plan(np.array(a), .705)
        p.rivet((q[0], q[1], 1.345), Z, .046)
    p.done('headnod')

    # front block with the stepped slit
    p = OP(K, 'headfront', HEAD, O, warp=.007)

    def lp(x, a, b0, b1, r):
        q = rrect(-a, a, b0, b1, r, 7)                      # with extra points along the straight sides
        out = []
        for i in range(len(q)):
            out.append(q[i])
            m = {7: 90, 15: 26, 23: 90, 31: 26}.get(i, 0)
            out += [q[i] + (q[(i + 1) % len(q)] - q[i]) * t for t in np.linspace(0, 1, m + 2)[1:-1]]
        return np.column_stack([np.full(len(out), x), out])
    st = [(-.46, 2.25, -.56, .56, .20), (-.80, 2.36, -.61, .62, .24)]
    k = .02
    rings = [lp(-.345, *st[0][1:]), lp(-.40, *st[0][1:])]
    for i, (x, a, b0, b1, r) in enumerate(st):
        rings += [lp(x + k, a, b0, b1, r), lp(x + k * .3, a + k * .3, b0 - k * .3, b1 + k * .3, r + k * .3), lp(x, a + k, b0 - k, b1 + k, r + k)]
        if i < 1:
            rings += [lp(x, *st[i + 1][1:])]
    rings += [lp(-1.02, 2.42, -.655, .67, .27), lp(-1.10, 2.44, -.675, .69, .28), lp(-1.12, 2.47, -.70, .715, .29), lp(-1.12, 2.55, -.775, .79, .32), lp(-1.10, 2.57, -.795, .81, .33), lp(-1.045, 2.585, -.81, .825, .34),
              lp(-1.03, 2.84, -.94, .95, .34), lp(-1.0, 2.92, -.99, 1.0, .34), lp(-.92, 2.99, -1.04, 1.03, .34),
              lp(-.6, 3.12, -1.13, 1.09, .34), lp(-.1, 3.2, -1.18, 1.12, .34), lp(.5, 3.2, -1.18, 1.12, .34), lp(.9, 3.1, -1.12, 1.06, .34)]
    full = [rings[0]]
    for q in rings[1:]:                                     # close mesh: here the camera comes to one metre
        d = np.linalg.norm(q - full[-1], axis=1).max()
        n = max(1, int(d / .05))
        full += [full[-1] * (1 - t) + q * t for t in np.linspace(0, 1, n + 1)[1:]] if n > 1 else [q]
    p.bend = bend
    p.loft(full, 'ox_brow', (False, False))
    slot, pts = len(p.P) - 1, []
    for z, a in ((.885, 2.55), (-.875, 2.55)):
        for y in np.linspace(-a, a, 13):
            q = bend(V(-1.036, y, z)[None])[0]
            p.bend = None
            p.rivet(q, -X, .046, 'ox_rivet', True)
            p.bend = bend
            pts.append(q)
    for s in (-1, 1):
        for z in (-.42, 0, .42):
            q = bend(V(-1.036, s * 2.71, z)[None])[0]
            p.bend = None
            p.rivet(q, unit(V(-1, s * .35, 0)), .046, 'ox_rivet', True)
            p.bend = bend
            pts.append(q)
    p.rust(slot, np.array(pts), .046)
    G, lip = np.array(full), lp(-1.12, 2.51, -.735, .75, .30)                          # wear: rim of the slit, outer corners
    d = np.linalg.norm(G[:, :, None] - lip[None, None, ::3], axis=-1).min(-1)
    p.E[slot] = np.minimum(d * .9, .5).ravel()
    p.O[slot][:] = .74
    p.done('headnod')

    p = OP(K, 'headarmor', HEAD, O, warp=.007)
    p.bend = bend
    # rain slab over the slit in three pieces, straight and flat
    pr = fillet([(-1.27, .985), (-1.29, 1.075), (-.62, 1.30), (.60, 1.40), (.60, 1.24), (-.54, 1.155), (-1.10, 1.00), (-1.11, .985)], [.03, .05, .1, .04, .04, .08, .01, .01], 3)
    for y0, y1 in ((-3.22, -1.07), (-1.04, 1.04), (1.07, 3.22)):
        p.bend = None
        yy = np.linspace(y0, y1, 42)
        q = np.array(dens(pr, .05))
        rr = [np.column_stack([inset2(q, i), np.zeros(len(q))]) for i in (.03, .009, 0.)]
        G = [np.column_stack([rr[i][:, 0], np.full(len(q), y), rr[i][:, 1]]) for i, y in ((0, y0), (1, y0 + .009), (2, y0 + .03))] + [np.column_stack([q[:, 0], np.full(len(q), y), q[:, 1]]) for y in yy[2:-2]] + [np.column_stack([rr[i][:, 0], np.full(len(q), y), rr[i][:, 1]]) for i, y in ((2, y1 - .03), (1, y1 - .009), (0, y1))]
        p.loft(np.array([bend(g) for g in G])[::-1], 'paint')
        slot, pts = len(p.P) - 1, []
        for y in np.linspace(y0 + .16, y1 - .16, 5):
            pts.append(bend(V(-.95, y, 1.188)[None])[0])
            p.rivet(pts[-1], unit(V(-.32, 0, .95)), .046, 'ox_rivet', True)
        for y in np.linspace(y0 + .25, y1 - .25, 3):
            pts.append(bend(V(.2, y, 1.367)[None])[0])
            p.rivet(pts[-1], unit(V(-.05, 0, 1)), .046, 'ox_rivet', True)
        p.rust(slot, np.array(pts), .046)
        p.bend = bend
    for s in (-1, 1):
        p.lug(V(2.9, s * 2.72, 1.12), frame(V(0, s * .8, .6), X), .38)
    p.done('headnod')

    p = OP(K, 'headfit', HEAD, O)
    # roof: cupola with hatch, periscope stub, aerial, grab irons
    q = V(2.7, .95, 1.30)
    p.lathe(q, Z, [(0, .78), (.05, .80), (.05, .80), (.34, .72), (.34, .72), (.40, .66), (.40, .66), (.40, .58)], 56, 'paint')
    p.lathe(q, Z, [(.40, .60), (.46, .58), (.52, .50), (.56, .3), (.57, 0)], 56, 'paint')
    p.bolt_ring(q + Z * .345, Z, .69, 14, .018)
    for a in np.radians(np.arange(0, 360, 45)):                 # vision blocks round the cupola
        d = V(math.cos(a), math.sin(a), 0)
        p.box(q + d * .755 + Z * .19, (.10, .30, .11), np.stack([d, np.cross(Z, d), Z], 1) @ euler(0, -13, 0), .015, 'paint_dark')
        p.box(q + d * .80 + Z * .185, (.03, .23, .055), np.stack([d, np.cross(Z, d), Z], 1) @ euler(0, -13, 0), .005, 'glass')
    p.box(q + V(.62, 0, .47), (.16, .5, .07), None, .015, 'steel')
    q = V(1.3, -1.35, 1.32)
    p.rbox(q + Z * .22, (.42, .5, .5), None, .06, 3, None, 'paint')
    p.box(q + V(-.21, 0, .30), (.03, .34, .17), None, .006, 'glass')
    p.rbox(q + V(-.12, 0, .52), (.66, .6, .06), None, .02, 2, None, 'paint')
    q = V(3.6, -1.5, 1.30)
    p.lathe(q, Z, [(0, .16), (.12, .16), (.12, .16), (.2, .07), (.42, .06), (.42, 0)], 20, 'steel')
    b = np.linspace(0, 1, 9)
    p.cable([q + V(.30 * t ** 2, -.42 * t ** 2, .4 + 1.75 * t) for t in b], .016, 8, 'steel', 2)
    # wiring down into the neck
    pass
    for s in (-1, 1):
        p.extr(fillet([(1.95, -1.15), (4.35, -1.15), (3.75, -2.45), (3.35, -2.72), (2.95, -2.72), (2.6, -2.45)], [.1, .1, .3, .2, .2, .3], 4), -s * .70 - .17, -s * .70 + .17, XZ, (0, 0, 0), .05, 3, 'paint_dark')
    q = (NODAX - O) @ HEAD
    p.cyl(q - Y * 1.0, q + Y * 1.0, .40, 40, .03, 'steel')
    p.cyl(q - Y * .88, q + Y * .88, .82, 48, .05, 'paint_dark')
    p.done('headnod')
    for s, n in ((-1, 'a'), (1, 'b')):
        K.piston('neckram_' + n, V(24.75, 7 + s * 1.45, 18.90), 'headyaw', O + HEAD @ V(4.05, s * 1.5, -1.12), 'headnod', .15, .6, 'paint_dark')
        K.piston('neckram_' + n + '2', V(20.75, 7 + s * 1.25, 18.90), 'headyaw', O + HEAD @ V(1.05, s * 1.35, -1.26), 'headnod', .12, .6, 'paint_dark')
    p = OP(K, 'neckhose', None, V(0, 0, 0))
    for s in (-1, 1):
        for k in range(9):
            a = math.radians(14 + 17.5 * k)
            d = V(math.cos(a), s * math.sin(a), 0)
            q = V(NODAX[0], 7, 0)
            if math.degrees(a) < 56 or abs(math.degrees(a) - 147) < 7:
                continue                                              # the rams stand here
            r = (.15, .085, .12, .07, .14, .09)[k % 6]
            p.cable([q + d * 2.12 + Z * 18.74, q + d * 2.22 + Z * 19.05, q + d * 2.14 + Z * 19.45, q + d * 1.80 + Z * 19.80, q + d * 1.35 + Z * 19.98], r, 12, 'rubber' if k % 4 != 2 else 'steel')
            for z in (19.0, 19.4):
                p.ring(q + d * 2.19 + Z * z, Z, r * 1.25, r * .9, .07, 14, .01, 'steel')
    p.done('headyaw')


# ---- legs --------------------------------------------------------------------------------------------
THIGH = Limb([(1.0, 0, 0, 2.9, 2.6, 4), (2.6, .1, 0, 3.35, 3.15, 4), (4.6, .1, 0, 3.2, 3.0, 4), (6.9, 0, 0, 2.5, 2.3, 4)])
SHIN = Limb([(1.0, 0, 0, 2.6, 2.7, 4), (2.3, -.10, 0, 3.5, 3.5, 4.5), (4.2, -.05, 0, 3.5, 3.5, 4.5), (6.3, .05, 0, 2.9, 3.0, 4)])
FL = np.stack([X, Z, -Y], 1)                                 # outlines in (forward, down-the-limb)


def limb_frame(a, b, front=(-1, 0, 0)):
    a, b = V(a), V(b)
    return frame(b - a, front), a, np.linalg.norm(b - a)


def leg(K, side):
    H, c = (HIP_L if side == 'L' else HIP_R), C_LEG[side]
    s = -1 if side == 'L' else 1
    par = 'pelvis'
    for n, (ax, P, R) in zip(LEG, c):
        K.joint(f'{n}_{side}', P, axis=ax, parent=par)
        par = f'{n}_{side}'
    J = lambda n: f'{n}_{side}'
    p = OP(K, 'hipstub_' + side)
    p.cyl(V(H[0], 7 + s * 1.2, H[2]), H - Y * s * 1.38, 1.35, 56, .06, 'steel')
    p.done('pelvis')
    p = OP(K, 'hipfork_' + side, c[0][2], H)                    # pitch: fork with a cross pin
    p.lathe((0, -s * 1.42, 0), Y * s, [(0, 1.3), (.04, 1.42), (.04, 1.42), (.34, 1.42), (.34, 1.42), (.38, 1.3), (.38, 0)], 56, 'paint_dark')
    for q in (-1, 1):
        p.extr(fillet([(-1.05, -1.2), (.85, -1.2), (.95, .2), (.5, .95), (-.5, .95), (-1.05, .6)], [.2, .4, .5, .4, .4, .3], 5), q * 1.28 - .17, q * 1.28 + .17,
               np.stack([Y * (1 if s > 0 else -1), Z * (1 if s > 0 else -1) * 1., X], 1) if s > 0 else np.stack([-Y, Z, -X], 1), (0, 0, 0), .06, 3, 'paint')
        p.disc((q * 1.42, 0, 0), X * q, .55, .2, .05, 'steel', 36)
    p.done(J('hip'))
    p = OP(K, 'hipblock_' + side, c[1][2], H)
    p.cyl((-1.05, 0, 0), (1.05, 0, 0), .95, 44, .05, 'paint_dark')
    p.rbox((0, 0, .75), (1.9, 1.8, 1.3), None, .3, 3, None, 'paint_dark')
    p.done(J('hipab'))

    p = OP(K, 'thigh_' + side, c[2][2], H, .018)
    p.lathe((0, 0, 1.3), Z, [(0, 0), (0, 1.15), (.05, 1.25), (.05, 1.25), (.4, 1.25)], 56, 'steel')
    T = Limb([(1.4, 0, 0, 3.0, 2.8, 4), (2.7, .1, 0, 3.9, 3.3, 4.5), (4.8, .1, 0, 3.9, 3.3, 4.5), (6.9, 0, 0, 3.0, 2.8, 4)])
    T.solid(p, nz=12)
    T.clad(p, [.12, .38, .62, .88, 1.12], [1.7, 4.9, 6.9], .16, .24, .09, .1, .07, 'paint', LIP, (.12, .48, .05), jitter=.04, lap=.12, dent=.025,
           hits=[(V(2.0, .4, 3.9), .46, .15)])
    for q in (-1, 1):
        p.extr(fillet([(-1.3, 5.9), (1.3, 5.9), (1.45, LT), (1.03, LT + 1.05), (0, LT + 1.46), (-1.03, LT + 1.05), (-1.45, LT)], [.2, .2, .8, .8, .8, .8, .8], 6), -q * 1.62 - .27, -q * 1.62 + .27, FL, (0, 0, 0), .07, 3, 'paint')
        p.disc((0, q * 1.86, LT), Y * q, 1.12, .24, .06, 'paint', 56, .06)
        p.disc((0, q * 2.04, LT), Y * q, .50, .18, .04, 'steel', 36)
        p.bolt_ring((0, q * 2.10, LT), Y * q, .93, 14, .055)
    p.done(J('hiptw'))

    p = OP(K, 'shin_' + side, c[3][2], c[3][1], .018)
    p.cyl((0, -1.32, 0), (0, 1.32, 0), 1.30, 56, .05, 'paint_dark')
    p.rbox((0, 0, .8), (2.2, 2.4, 1.2), None, .3, 3, None, 'paint_dark')
    SHIN.solid(p, nz=12)
    SHIN.clad(p, [.12, .38, .62, .88, 1.12], [1.75, 4.6, 6.25], .16, .24, .09, .1, .07, 'paint', LIP, (.12, .48, .05), jitter=.04, lap=.10, dent=.025, skip=lambda i, j: False)
    # knee guard: thick shield in front of the axle, fixed to the shin
    S = lambda A, W: np.stack([(1.66 + .08 * np.cos(A * 1.3) - .10 * (W / 1.3) ** 4) * np.cos(A), W, -(1.66 + .08 * np.cos(A * 1.3) - .10 * (W / 1.3) ** 4) * np.sin(A)], -1)
    on = p.sheet2(S, 1.05, -.98, 1.29, -1.29, .26, .14, .08, 'paint', (.055, .2, 'abcd'), dent=.025)
    p.rimbolts(on, .12, .42, .05)
    p.rbox((1.45, 0, 1.45), (.5, 2.1, .9), None, .1, 3, None, 'paint_dark')
    for q in (-1, 1):                                            # ankle lug
        p.disc((0, q * .92, LS), Y * q, .55, .12, .03, 'steel', 32)
    p.extr(fillet([(-.95, 5.7), (.95, 5.7), (.85, LS), (.45, LS + .72), (-.45, LS + .72), (-.85, LS)], [.1, .1, .6, .4, .4, .6], 5), -.92, .92, FL, (0, 0, 0), .06, 3, 'paint_dark')
    p.done(J('knee'))

    p = OP(K, 'foot_' + side, c[4][2], c[4][1], .02)
    pr = [(-2.3, 1.62), (-2.42, .95), (-1.75, .92), (-1.2, .98), (1.3, .98), (2.62, 1.05), (2.62, 1.62)]
    p.extr(fillet(pr, [.1, .35, .3, .2, .3, .15, .05], 4), -2.1, 2.1, FL, (0, 0, 0), .12, 4, 'paint')
    p.extr(fillet([(-2.45, -2.25), (2.55, -2.42), (2.55, 2.42), (-2.45, 2.25)], [.7, .15, .15, .7], 5), 1.58, 1.98, None, (0, 0, 0), .07, 3, 'paint_dark')
    for i, x in enumerate(np.linspace(-2.05, 2.2, 8)):             # tread
        w = 2.0 if i else 1.6
        p.rbox((x, 0, 2.03), (.34, 2 * w, .22), None, .05, 2, None, 'steel')
    p.extr(fillet([(-2.55, .75), (-1.05, .55), (-1.0, 1.4), (-2.55, 1.5)], .15, 3), -1.5, 1.5, FL, (0, 0, 0), .1, 3, 'paint_dark')
    for q in (-1, 1):
        p.extr(fillet([(-1.55, 1.1), (1.55, 1.1), (.85, .1), (.62, -.45), (.25, -.72), (-.25, -.72), (-.62, -.45), (-.85, .1)], [.1, .1, .4, .3, .3, .3, .3, .4], 4), -q * 1.28 - .2, -q * 1.28 + .2, FL, (0, 0, 0), .06, 3, 'paint')
        p.disc((0, q * 1.46, 0), Y * q, .52, .16, .04, 'steel', 32)
        for x in (-1.1, -.55, .55, 1.1):
            p.bolt((x, q * 1.49, .85), Y * q, .045)
        p.disc((2.9, q * 2.24, 1.45), Y * q, .36, .16, .04, 'steel', 28)
        p.extr(fillet([(2.2, 1.0), (2.95, 1.02), (3.25, 1.45), (2.95, 1.86), (2.2, 1.9)], [.05, .3, .3, .3, .05], 4), -q * 2.24 - .12, -q * 2.24 + .12, FL, (0, 0, 0), .04, 2, 'paint')
    S = lambda U, W: np.stack([.95 + 1.85 * U, W, .72 + .30 * U ** 1.5 - .16 * (1 - (W / 1.8) ** 2)], -1)          # instep
    on = p.sheet2(S, 0.02, .95, -1.8, 1.8, .22, .16, .06, 'paint', LIP, dent=.02)
    p.rimbolts(on, .1, .4, .042)
    p.done(J('ankle'))

    p = OP(K, 'toes_' + side, c[5][2], c[5][1], .015)
    p.cyl((0, -2.05, 0), (0, 2.05, 0), .36, 32, .04, 'steel')
    for i, (y, w, L) in enumerate(((-1.56, .98, 1.75), (-.52, 1.0, 2.1), (.52, 1.0, 2.1), (1.56, .98, 1.75))):
        pr = fillet([(.12, -.52), (.55, -.62), (1.05, -.52), (L - .28, -.16), (L, .20), (L - .02, .53), (.12, .53)], [.12, .2, .3, .3, .18, .08, .05], 5)
        p.extr(pr, -y - w / 2, -y + w / 2, FL, (0, 0, 0), .15, 5, 'paint')
        for x, z in ((.36, -.56), (.80, -.58)):
            for e in (-1, 1):
                p.bolt((x, y + e * w * .3, z + .01), -Z, .045)
        for x in (.55, 1.1):
            p.rbox((x, y, .53), (.3, w * .8, .16), None, .04, 2, None, 'steel')
    p.done(J('toe'))
    for q in (-1, 1):
        a, b = c[3][1] + c[3][2] @ V(1.45, q * .62, 5.6), c[4][1] + c[4][2] @ V(2.05, q * .62, .98)
        K.piston(f'ankleram_{side}{"ab"[(q + 1) // 2]}', a, J('knee'), b, J('ankle'), .15, .6, 'paint_dark')


# ---- shoulders -----------------------------------------------------------------------------------------
_pa, _pr = spl([0, .22, .5, .74, .9, 1], [-1.15, -.3, .75, 1.65, 2.15, 2.45]), spl([0, .22, .5, .74, .9, 1], [3.35, 3.55, 3.45, 2.95, 2.15, 1.2])


def pauldron(p):
    """Turned about the shoulder axle (local y = outward), open below, so it can swing with the arm: three thick
    lames that slide over each other and a cap round the axle."""
    def S(A, Q, lift=0.):
        q = (_pr(Q) + lift) * (1 + .045 * np.cos(2 * (A - 1.25)))
        return np.stack([q * np.cos(A), _pa(Q), q * np.sin(A)], -1)
    hits = [(V(-1.9, 1.0, 2.7), .45, .15), (V(1.2, 1.7, 2.7), .36, .11)]
    for j, (q0, q1, l, a0, a1, cut) in enumerate(((0., .34, .46, 200, -20, (132, 62)), (.27, .56, .30, 195, -15, (100,)), (.49, .79, .15, 190, -10, (140, 48)), (.72, .985, 0., 186, -6, ()))):
        aa = np.radians([a0, *cut, a1])
        for i in range(len(aa) - 1):
            on = p.sheet2(lambda A, Q, l=l: S(A, Q, l), aa[i] - .008, aa[i + 1] + .008, q0, q1, .28, .16, .08, 'paint', (.055, .22, 'abd'), hits, dent=.03)
            p.rimbolts(on, .14, .60, .058)
            p.dress(on, .7)
    p.disc((0, 2.25, 0), Y, 1.24, .42, .10, 'paint', 64, .09)
    p.disc((0, 2.56, 0), Y, .46, .26, .05, 'steel', 36)
    p.bolt_ring((0, 2.665, 0), Y, 1.03, 14, .06)
    for d in (170, 90, 10):                                                                # arms that carry the shield
        q = V(math.cos(math.radians(d)), 0, math.sin(math.radians(d)))
        p.beam(q * 1.5 + Y * -.98, q * 3.25 + Y * -.72, .42, .22, Y, .04, 'paint_dark')


def shoulder(K, side, joint, R):
    """Drum on the body axle with a fork; R columns: arm forward, outward, down the arm."""
    s = 1 if side == 'R' else -1
    P = SH_R if side == 'R' else SH_L
    M = np.stack([-R[:, 0], Y * s, -R[:, 2]], 1)
    p = OP(K, 'pauldron_' + side, M, P, .012)
    pauldron(p)
    p.done(joint)
    p = OP(K, 'shoulderdrum_' + side, M, P)
    p.lathe((0, -1.98, 0), Y, [(0, 1.5), (0, 1.72), (0, 1.72), (.14, 1.78), (.14, 1.78), (.24, 1.95), (.24, 1.95), (.42, 1.95), (.42, 1.95), (.47, 1.86), (.47, 0)], 72, 'paint_dark')
    p.bolt_ring((0, -1.51, 0), Y, 1.72, 24, .045)
    p.done(joint)
    p = OP(K, 'shoulderstub_' + side, M, P)
    p.cyl((0, -3.2, 0), (0, -2.03, 0), 1.98, 72, .07, 'paint_dark')
    p.bolt_ring((0, -2.05, 0), Y, 1.84, 30, .04)
    p.done('waist')


# ---- the gun arm ----------------------------------------------------------------------------------------
def arm_L(K):
    K.joint('shoulder_L', SH_L, axis=Y, parent='waist')
    K.joint('elbow_L', EL_L, axis=Y, parent='shoulder_L')
    K.joint('muzzle', V(12, 0, 9), axis=-X, parent='elbow_L')
    R, t, L = limb_frame(SH_L, EL_L)
    shoulder(K, 'L', 'shoulder_L', R)
    p = OP(K, 'upperarm_L', R, t, .015)
    p.cyl((0, -1.48, 0), (0, 2.0, 0), .95, 48, .05, 'steel') if False else p.cyl((0, -2.0, 0), (0, 1.48, 0), .95, 48, .05, 'steel')
    p.rbox((0, 0, .3), (2.5, 2.7, 2.8), None, .45, 4, .4, 'paint_dark')
    A = Limb([(1.3, 0, 0, 2.8, 2.7, 4), (3.2, .15, 0, 3.6, 3.05, 4.5), (5.6, .10, 0, 3.6, 3.05, 4.5), (7.7, 0, 0, 2.8, 2.75, 5)])
    A.solid(p)
    A.clad(p, [.12, .38, .62, .88, 1.12], [1.9, 5.1, 7.55], .13, .22, .09, .1, .07, 'paint', LIP, (.12, .48, .048), jitter=.03, lap=.11, dent=.025)
    for q in (-1, 1):                                                                       # fork around the gun's trunnion
        p.extr(fillet([(-1.25, 6.7), (1.25, 6.7), (1.55, L), (1.1, L + 1.12), (0, L + 1.56), (-1.1, L + 1.12), (-1.55, L)], [.2, .2, .9, .9, .9, .9, .9], 6),
               -q * 1.62 - .20, -q * 1.62 + .20, np.stack([X, Z, -Y], 1), (0, 0, 0), .06, 3, 'paint')
        p.disc((0, q * 1.80, L), Y * q, 1.15, .18 if q < 0 else .06, .05, 'paint', 56, .05 if q < 0 else 0.)
        if q < 0:
            p.disc((0, q * 1.95, L), Y * q, .5, .14, .03, 'steel', 36)
            p.bolt_ring((0, q * 1.98, L), Y * q, .96, 14, .05)
    p.done('shoulder_L')

    # gun: local z along the barrel, x up
    G = np.stack([Z, Y, -X], 1)
    p = OP(K, 'gun', G, EL_L, .010)
    p.cyl((0, -1.41, 0), (0, 1.41, 0), 1.25, 56, .05, 'paint_dark')
    B = Limb([(-2.7, 0, 0, 2.4, 2.0, 4), (-1.9, 0, 0, 3.0, 2.5, 5), (0, 0, 0, 3.0, 2.6, 5), (2.6, 0, 0, 3.0, 2.6, 5), (5.2, 0, 0, 2.9, 2.6, 4), (5.9, 0, 0, 2.5, 2.4, 3)])
    B.solid(p, mat='paint_dark', nz=16)
    B.clad(p, [.13, .37, .63, .87, 1.13], [1.75, 4.0, 5.75], .10, .16, .08, .1, .06, 'paint', LIP, (.11, .44, .044), jitter=.02, lap=-.07, dent=.02)
    B.clad(p, [.13, .37, .63, .87, 1.13], [-2.65, -1.65], .08, .14, .08, .1, .06, 'paint', LIP, (.11, .44, .044), jitter=.02, dent=.02)
    p.done('elbow_L')
    p = OP(K, 'barrel', G, EL_L)
    pr = [(5.6, 1.10), (5.95, 1.12), (5.95, 1.12), (6.0, 1.24), (6.0, 1.24), (6.35, 1.24), (6.35, 1.24), (6.4, 1.1), (6.4, 1.1), (9.9, 1.08), (9.9, 1.08), (9.95, 1.2), (9.95, 1.2), (10.35, 1.2), (10.35, 1.2), (10.42, 1.12), (10.42, 1.12), (10.58, .945), (10.58, .945), (12.7, .94), (12.7, .94), (14.95, .93)]
    p.lathe((0, 0, 0), Z, pr, 96, 'paint')
    p.bolt_ring((0, 0, 10.36), Z, 1.09, 24, .03)
    p.bolt_ring((0, 0, 6.35), Z, 1.17, 24, .035)
    for z in (7.2, 8.4):
        p.ring((0, 0, z), Z, 1.135, 1.06, .16, 96, .02, 'steel')
    # muzzle brake: two heavy rings, ports between them
    p.lathe((0, 0, 0), Z, [(14.95, .93), (14.97, 1.12), (14.97, 1.12), (15.05, 1.22), (15.12, 1.3), (15.12, 1.3), (15.40, 1.3), (15.40, 1.3), (15.43, 1.27), (15.43, 1.27), (15.43, .82)], 112, 'steel')
    p.lathe((0, 0, 0), Z, [(15.43, .82), (15.67, .82)], 96, 'dark')
    p.lathe((0, 0, 0), Z, [(15.67, .82), (15.67, 1.27), (15.67, 1.27), (15.70, 1.3), (15.70, 1.3), (15.94, 1.3), (15.94, 1.3), (15.985, 1.285), (16, 1.25), (16, 1.25), (16, .78), (16, .78), (15.985, .745), (15.95, .72), (15.9, .70)], 112, 'steel')
    for i in range(14):
        a = 2 * math.pi * (i + .5) / 14
        d = V(math.cos(a), math.sin(a), 0)
        p.box(d * 1.035 + Z * 15.55, (.45, .12, .26), np.stack([d, np.cross(Z, d), Z], 1), .015, 'steel')
    # rifled bore
    n, m = 32 * 6, 60
    A, W = np.meshgrid(np.arange(n) * 2 * math.pi / n, np.linspace(15.9, 6.5, m))
    idx = np.arange(n) % 6
    rr = np.where((idx >= 1) & (idx <= 3), .728, .70)
    tw = A + (W - 16) * math.radians(9)
    p.grid(np.stack([rr * np.cos(tw), rr * np.sin(tw), W], -1), 'ox_bore', closed=True)
    p.lathe((0, 0, 6.5), Z, [(0, 0), (0, .74)], 48, 'dark')
    # recoil cylinders above and below, clamps
    for x in (-1, 1):
        for y in (-.42, .42):
            p.cyl((x * 1.46, y, 5.2), (x * 1.46, y, 9.0), .24, 28, .03, 'paint')
            p.cyl((x * 1.46, y, 9.0), (x * 1.46, y, 10.15), .11, 20, .01, 'chrome')
            p.ring((x * 1.46, y, 9.0), Z, .28, .12, .14, 28, .015, 'steel')
            p.bolt_ring((x * 1.46, y, 9.07), Z, .21, 8, .016)
        for z in (6.35, 7.9, 10.15):
            p.rbox((x * 1.42, 0, z), (.62, 1.5, .26), None, .05, 2, None, 'paint')
            for y in (-.68, .68):
                p.bolt((x * 1.73, y, z), X * x, .04)
    p.cable([(.95, 1.42, 5.0), (.80, 1.50, 5.6), (.72, 1.22, 6.6), (.7, 1.10, 7.6), (.85, 1.0, 9.9)], .055)
    p.cable([(.6, 1.42, 5.0), (.50, 1.48, 5.6), (.48, 1.30, 6.6), (.5, 1.16, 7.6), (.55, 1.14, 9.9)], .04)
    # brackets for the laundry pulleys: base on the muzzle rim, a forged fork reaching in front of the bore
    for s in (-1, 1):
        p.rbox((0, s * 1.01, 16.03), (.34, .40, .06), None, .015, 2, None, 'ox_iron')
        for x in (-.12, .12):
            for y in (.90, 1.13):
                p.bolt((x, s * y, 16.06), Z, .02, 'ox_iron')
        for e in (-1, 1):                                         # upper and lower cheek, the wheel lies flat between them
            o = fillet([(s * 1.10, 16.03), (s * .84, 16.03), (s * .70, 16.10), (s * .555, 16.24), (s * .56, 16.325), (s * .64, 16.33), (s * .76, 16.22), (s * 1.10, 16.10)], .025, 3)
            p.extr(o, -.007, .007, np.stack([Y, Z, X], 1), (e * .045, 0, 0), .003, 1, 'ox_iron')
        p.rbox((0, s * .97, 16.075), (.09, .16, .05), None, .01, 2, None, 'ox_iron')
        p.cyl((-.080, s * .6, 16.28), (.080, s * .6, 16.28), .013, 16, .003, 'ox_iron')
        p.lathe((.052, s * .6, 16.28), X, [(0, .026), (.018, .026), (.018, .026), (.021, .022), (.021, 0)], 6, 'ox_iron', False)
    p.done('elbow_L')
    for s, n in ((-1, 'a'), (1, 'b')):
        K.joint('pulley_' + n, V(28 - 16.28, s * .6, 9), axis=Z, parent='elbow_L')
    # the brace: two heavy telescopic legs folded down from the cradle, feet sunk into the square
    K.joint('ground', (26, 7, 0), axis=Z)
    p = OP(K, 'bracemount', G, EL_L)
    p.rbox((-1.50, 0, 7.8), (.5, 2.3, 1.1), None, .1, 3, .3, 'paint')
    for q in (-1, 1):
        for e in (-1, 1):
            p.extr(fillet([(-1.6, 7.35), (-1.6, 8.25), (-2.05, 8.05), (-2.2, 7.8), (-2.05, 7.55)], [.02, .02, .15, .2, .15], 4), -(q * .78 + e * .40) - .07, -(q * .78 + e * .40) + .07, np.stack([X, Z, -Y], 1), (0, 0, 0), .025, 2, 'paint')
    p.done('elbow_L')
    p = OP(K, 'bracefeet', None, (0, 0, 0), .01)
    for q in (-1, 1):
        c = V(18.9, q * 2.05, 0)
        p.lathe(c - Z * .25, Z, [(0, 1.0), (.36, 1.0), (.36, 1.0), (.42, .94), (.42, .94), (.55, .5), (.55, 0)], 48, 'paint_dark')
        p.bolt_ring(c + Z * .17, Z, .78, 10, .04)
        for e in (-1, 1):
            p.extr(fillet([(-.42, .2), (.42, .2), (.2, .82), (-.2, .82)], [.02, .02, .15, .15], 4), -(e * .38) - .07, -(e * .38) + .07, XZ, c, .025, 2, 'paint')
    p.done('ground')
    for q in (-1, 1):
        K.piston('brace_' + 'ab'[(q + 1) // 2], EL_L + G @ V(-1.95, q * .78, 7.8), 'elbow_L', V(18.9, q * 2.05, .60), 'ground', .29, .62, 'paint')


# ---- the free arm -----------------------------------------------------------------------------------------
UPPER = Limb([(2.9, 0, 0, 2.7, 2.7, 3), (4.4, .1, 0, 3.6, 3.4, 4.5), (8, .1, 0, 3.7, 3.4, 4.5), (11, 0, 0, 3.2, 3.0, 4.5), (12.6, 0, 0, 2.6, 2.7, 5)])
FORE = Limb([(1.4, 0, 0, 2.6, 2.3, 4), (3.0, .1, 0, 3.8, 3.5, 4.5), (5.2, .1, 0, 4.3, 4.0, 4.5), (8.0, 0, 0, 3.8, 3.6, 4.5), (10.8, 0, 0, 2.9, 2.9, 3.5)])


def arm_R(K):
    par = 'waist'
    for n, (ax, P, R) in zip(JOINTS_R, C_REST):
        K.joint(n, P, axis=ax, parent=par)
        par = n
    R = [c[2] for c in C_REST]
    P = [c[1] for c in C_REST]
    shoulder(K, 'R', 'shoulder_R', R[0])
    p = OP(K, 'shoulderfork_R', R[0], P[0])
    for q in (-1, 1):
        p.extr(fillet([(-2.2, -1.4), (1.1, -1.4), (1.35, .3), (.6, 1.2), (-.6, 1.2), (-2.2, 1.2)], [.2, .5, .7, .6, .4, .2], 5), q * 1.72 - .24, q * 1.72 + .24, np.stack([Y, Z, X], 1), (0, 0, 0), .07, 3, 'paint')
        p.disc((q * 1.9, 0, 0), X * q, .8, .25, .06, 'steel', 40)
        p.bolt_ring((q * 1.96, 0, 0), X * q, 1.0, 10, .055)
    p.done('shoulder_R')
    p = OP(K, 'shoulderblock_R', R[1], P[1])
    p.cyl((-1.42, 0, 0), (1.42, 0, 0), 1.25, 56, .06, 'paint_dark')
    p.rbox((0, 0, 1.25), (2.3, 2.1, 2.0), None, .35, 4, None, 'paint_dark')
    p.lathe((0, 0, 2.2), Z, [(0, 1.1), (0, 1.42), (0, 1.42), (.42, 1.42), (.42, 1.42), (.45, 1.3), (.45, 0)], 64, 'steel')
    p.bolt_ring((0, 0, 2.2), -Z, 1.28, 20, .05)
    p.done('abduct_R')

    p = OP(K, 'upperarm_R', R[2], P[2], .018)
    p.lathe((0, 0, 2.68), Z, [(0, 0), (0, 1.3), (0, 1.3), (.04, 1.46), (.04, 1.46), (.5, 1.46), (.5, 1.46), (.6, 1.2)], 64, 'steel')
    UPPER.solid(p, nz=18)
    UPPER.clad(p, [.12, .38, .62, .88, 1.12], [3.4, 8.2, 12.2], .15, .24, .09, .11, .07, 'paint', LIP, (.125, .5, .05), jitter=.04, lap=.13, dent=.03,
               hits=[(V(0, 1.9, 6), .5, .15)])
    for q in (-1, 1):                                                                          # elbow fork
        p.extr(fillet([(-1.3, 11.3), (1.3, 11.3), (1.5, L1), (1.07, L1 + 1.08), (0, L1 + 1.52), (-1.07, L1 + 1.08), (-1.5, L1)], [.2, .2, .9, .9, .9, .9, .9], 6),
               -q * 1.60 - .27, -q * 1.60 + .27, np.stack([X, Z, -Y], 1), (0, 0, 0), .08, 3, 'paint')
        p.disc((0, q * 1.83, L1), Y * q, 1.15, .26, .06, 'paint', 56, .06)
        p.disc((0, q * 2.04, L1), Y * q, .5, .2, .05, 'steel', 36)
        p.bolt_ring((0, q * 2.09, L1), Y * q, .95, 14, .055)
    p.done('twist_R')
    p = OP(K, 'forearm_R', R[3], P[3], .018)
    p.cyl((0, -1.3, 0), (0, 1.3, 0), 1.30, 56, .06, 'paint_dark')
    p.rbox((0, 0, .9), (2.2, 2.2, 1.4), None, .3, 3, None, 'paint_dark')
    FORE.solid(p, nz=18)
    FORE.clad(p, [.12, .38, .62, .88, 1.12], [2.3, 6.3, 10.7], .15, .26, .09, .11, .07, 'paint', LIP, (.125, .5, .05), jitter=.04, lap=.13, dent=.03, hits=[(V(-2.1, .5, 4.6), .5, .16)])
    p.lathe((0, 0, 10.7), Z, [(0, 1.15), (.1, 1.3), (.1, 1.3), (.5, 1.3), (.5, 1.3), (.53, 1.15), (.53, 0)], 64, 'steel')
    p.bolt_ring((0, 0, 11.2), Z, 1.22, 20, .045)
    p.done('elbow_R')
    p = OP(K, 'wristfork_R', R[4], P[4] + R[4][:, 2] * 0)
    p.lathe((0, 0, 11.27), Z, [(0, 0), (0, 1.12), (0, 1.12), (.05, 1.2), (.05, 1.2), (.5, 1.2), (.5, 1.2), (.62, 1.05), (.62, 0)], 64, 'paint_dark')
    for q in (-1, 1):
        p.extr(fillet([(-.85, 11.75), (.85, 11.75), (.8, L2), (.45, L2 + .7), (-.45, L2 + .7), (-.8, L2)], [.1, .1, .5, .4, .4, .5], 5), -q * 1.0 - .17, -q * 1.0 + .17, np.stack([X, Z, -Y], 1), (0, 0, 0), .05, 3, 'paint')
        p.disc((0, q * 1.14, L2), Y * q, .5, .2, .05, 'steel', 32)
        p.bolt_ring((0, q * 1.16, L2), Y * q, .64, 8, .035)
    p.done('roll_R')
    p = OP(K, 'wristcross_R', R[5], P[5])
    p.cyl((0, -.8, 0), (0, .8, 0), .46, 32, .04, 'steel')
    p.cyl((-.95, 0, 0), (.95, 0, 0), .42, 32, .04, 'steel')
    p.rbox((0, 0, 0), (1.05, 1.05, 1.0), None, .2, 3, None, 'paint_dark')
    p.done('wrist_R')


# ---- hand -------------------------------------------------------------------------------------------------
PH = (1.15, .95, .70)
MCP = 3.2
FY = dict(f1=1.02, f2=0., f3=-1.02)


def phalanx(p, L, w, d, tip=False):
    """One finger bone: hinge drum at the origin, armor on the back, pads towards the palm (+x)."""
    p.cyl((0, -w * .30, 0), (0, w * .30, 0), d * .47, 32, .03, 'paint_dark')
    a = Limb([(.18, 0, 0, d * .72, w * .56, 4), (L * .5, 0, 0, d * .78, w * .74, 4), (L - (.30 if not tip else .0), 0, 0, d * (.66 if not tip else .5), w * (.72 if not tip else .6), 4)])
    a.solid(p, nu=32, nz=6, mat='paint_dark', r=.05)
    z0, z1 = d * .42, L - d * .30 if not tip else L + .06
    # thick back plate with rounded sides
    c = Limb([(z0, 0, 0, d, w, 4.5), ((z0 + z1) / 2, 0, 0, d * 1.03, w, 4.5), (z1, 0, 0, d * (.92 if not tip else .66), w * (.97 if not tip else .8), 4.5 if not tip else 3.2)])
    on = p.sheet2(c.S(0.), .205, .795, z0, z1, .09, .14, .035, 'paint', (.022, .09, 'abcd'))
    p.rimbolts(on, .06, .3, .022)
    on = p.sheet2(c.S(.0), -.17, .17, z0 + .10, z1 - (.08 if not tip else .02), .10, .12, .04, 'ox_pad')
    if not tip:
        for s in (-1, 1):
            p.extr(fillet([(-d * .34, L - .52), (d * .34, L - .52), (d * .40, L), (d * .2, L + d * .36), (-d * .2, L + d * .36), (-d * .40, L)], .12, 4), -s * w * .40 - w * .075, -s * w * .40 + w * .075,
                   np.stack([X, Z, -Y], 1), (0, 0, 0), .025, 2, 'paint')
            p.disc((0, s * w * .47, L), Y * s, d * .22, .07, .02, 'steel', 24)
    else:
        p.loft([a.S(-.02)(np.arange(32) / 32, np.full(32, L)), a.S(-.02)(np.arange(32) / 32, np.full(32, L + .02))], 'paint_dark')


def hand(K):
    R, P = C_REST[6][2], C_REST[6][1]
    z0, z1, bw = BAY
    p = OP(K, 'palm', R, P, .012)
    # fork on the wrist cross
    for q in (-1, 1):
        p.extr(fillet([(-.6, -.35), (.6, -.35), (.95, .72), (-.95, .72)], [.35, .35, .05, .05], 5), q * .72 - .15, q * .72 + .15, np.stack([Y, Z, X], 1), (0, 0, 0), .04, 3, 'paint')
        p.disc((q * .85, 0, 0), X * q, .42, .16, .04, 'steel', 28)
    # palm block around the tool bay: four bars and a back
    xb, xf = -.72, .60
    p.rbox((-.42, 0, 1.9), (.6, 3.1, 2.6), None, .16, 4, .1, 'paint')
    p.rbox((.1, 0, .735), (1.0, 2.7, .30), None, .09, 3, .1, 'paint')
    p.rbox((.1, 0, z1 + .13), (1.0, 3.06, .26), None, .09, 3, .3, 'paint')
    for s in (-1, 1):
        p.rbox((.13, s * (bw + .60), 1.93), (.94, 1.16, 2.02), None, .10, 4, .08, 'paint')
        on = p.sheet2(lambda U, W, s=s: np.stack([np.full(np.shape(U), .60 + .05), W, U], -1), z1 - .05, z0 + .05, *(sorted((s * (bw + .10), s * (bw + 1.08)))), .1, .2, .04, 'ox_pad')
        p.rimbolts(on, .075, .33, .024)
    # armor on the back of the hand
    for y0, y1 in ((-1.5, -.52), (-.48, .48), (.52, 1.5)):
        on = p.sheet2(lambda U, W: np.stack([-.80 - .08 * (1 - (W / 1.6) ** 2) + .0 * U, W, U], -1), .78, 3.02, y0, y1, .13, .22, .05, 'paint', (.03, .12, 'abcd'), dent=.012)
        p.rimbolts(on, .085, .38, .032)
    # knuckle forks
    for n, y in FY.items():
        for s in (-1, 1):
            p.extr(fillet([(-.42, 2.95), (.42, 2.95), (.40, MCP), (.2, MCP + .34), (-.2, MCP + .34), (-.40, MCP)], .12, 4), -(y + s * .385) - .065, -(y + s * .385) + .065, np.stack([X, Z, -Y], 1), (0, 0, 0), .022, 2, 'paint')
            p.disc((0, y + s * .435, MCP), Y * s, .2, .06, .02, 'steel', 24)
    # thumb socket
    p.rbox((.02, 1.68, 1.25), (.85, .42, .95), None, .12, 3, None, 'paint_dark')
    p.done('yaw_R')
    # inside of the bay
    p = OP(K, 'bay', R, P)
    q = rrect(-bw, bw, z0, z1, .06, 3)
    ring = lambda x, k=0.: np.column_stack([np.full(len(q), x), q])
    p.loft([ring(.645)[::-1], ring(-.04)[::-1]], 'ox_bay', (False, False))
    p.add(ring(-.04), [tuple(range(len(q)))], 'ox_bay')
    fr0, fr1 = rrect(-bw - .07, bw + .07, z0 - .07, z1 + .07, .1, 3), rrect(-bw, bw, z0, z1, .06, 3)
    pl = lambda f, x: np.column_stack([np.full(len(f), x), f])
    p.loft([pl(fr0, .58), pl(fr0, .655), pl(fr0 * .999 + .0015, .66), pl(fr1, .66), pl(fr1, .60)], 'ox_fine', (False, False))
    p.done('yaw_R')

    par = 'yaw_R'
    for n, y in FY.items():
        at = P + R @ V(0, y, MCP)
        f = R
        pj = par
        for i, L in enumerate(PH):
            f = f @ euler(0, FINGERS['rest'][n][i], 0)
            j = f'{n}_{i + 1}'
            K.joint(j, at, axis=R[:, 1], parent=pj)
            k = 1 - .05 * i
            w = (.66, .80, .74)[i] if False else .82 * k
            p = OP(K, j, f, at, .006)
            phalanx(p, L, w if i else .80, .84 * k, i == 2)
            p.done(j)
            at = at + f[:, 2] * L
            pj = j
    # thumb: swings about an axle along the palm, then bends twice
    at = P + R @ V(.05, 1.86, 1.25)
    t = FINGERS['rest']['thumb']
    B = R @ euler(-38, 0, 0)                                                                    # points out and forward
    K.joint('th_1', at, axis=R[:, 2], parent=par)
    f = R @ euler(0, 0, t[0]).T @ euler(-38, 0, 0)
    f0 = f
    p = OP(K, 'th_1', f, at, .006)
    p.cyl((0, 0, -.42), (0, 0, .42), .40, 32, .04, 'paint_dark')
    f = f @ euler(0, t[1], 0)
    K.joint('th_2', at + f0[:, 2] * .62, axis=f0[:, 1], parent='th_1')
    for s in (-1, 1):
        p.extr(fillet([(-.36, .1), (.36, .1), (.36, .62), (.18, .94), (-.18, .94), (-.36, .62)], .12, 4), -s * .385 - .06, -s * .385 + .06, np.stack([X, Z, -Y], 1), (0, 0, 0), .022, 2, 'paint')
        p.disc((0, s * .43, .62), Y * s, .19, .06, .02, 'steel', 24)
    p.done('th_1')
    a2 = at + f0[:, 2] * .62
    p = OP(K, 'th_2', f, a2, .006)
    phalanx(p, 1.15, .82, .84)
    p.done('th_2')
    a3 = a2 + f[:, 2] * 1.15
    K.joint('th_3', a3, axis=f[:, 1], parent='th_2')
    p = OP(K, 'th_3', f @ euler(0, t[2], 0), a3, .006)
    phalanx(p, .85, .78, .80, True)
    p.done('th_3')


# ---- poses ---------------------------------------------------------------------------------------------------
def pose(K, name, mix=1.):
    """'rest', 'catch' (0:23: only its head and lens have moved), 'pin' (0:41) or 'place' (0:46.4). mix 0..1 = how far."""
    q = ARM.get(name)
    m = mix if q else 0.
    for n, t, r in zip(JOINTS_R, q['arm'] if q else A_REST, A_REST):
        K.turn(n, (t - r) * m + 4 * m * (1 - m) * LIFT[JOINTS_R.index(n)])
    for f, r in FINGERS['rest'].items():
        for i in range(3):
            t = (FINGERS[name][f][i] - r[i]) * m if q else 0.
            K.turn(f'{"th" if f == "thumb" else f}_{i + 1}', t * (-1 if f == 'thumb' and i == 0 else 1))
    setter(K, m)
    wrist(K, *((q['wrist'] if q else np.zeros(3)) * float(smooth(np.array(m), .7, 1.))))
    jaws(K, q['jaws'] if m == 1 else 0.)
    head(K, *(q * mix for q in HEADS[name]))
    look(K, dict(rest=0., catch=-.5, pin=-.3, place=-.35)[name])
    glass_tilt(K)
    iris(K, dict(rest=.3, catch=.55, pin=.8, place=.8)[name])
    lamp(K, 0.)
    gunlift(K, 0.)


def hold(K, q, jaw=True):
    """Arm, wrist and jaws from reach(); the setter must be out."""
    for n, t, r in zip(JOINTS_R, q['arm'], A_REST):
        K.turn(n, t - r)
    wrist(K, *q['wrist'])
    if jaw:
        jaws(K, q['jaws'])


def head(K, yaw=0., nod=0.):
    K.turn('headyaw', yaw)
    K.turn('headnod', nod)


def gunlift(K, deg):
    K.turn('elbow_L', deg)


class OxKit(Kit):
    """The rams of kit.piston get the Ox's own part, so they carry wear and rust like everything else."""
    gd = np.random.default_rng(41)                                # repairs and knocks, apart from all other chances

    def part(self, name):
        return OP(self, name)

    def piston(self, name, a, ja, b, jb, r=.12, rod=.6, mat='paint'):
        """As in kit, but the rod starts further out: the ram may shorten by 45 % before it bottoms out."""
        a, b = V(a), V(b)
        d, L, ends = unit(b - a), np.linalg.norm(b - a), []
        for q, j, w in ((a, ja, d), (b, jb, -d)):
            nm = f'{name}_{"ab"[len(ends)]}'
            self.joint(nm + '_pin', q, parent=j)
            self.joint(nm, q, axis=w, parent=j)
            ends.append(nm)
        for me_, other in ((ends[0], ends[1]), (ends[1], ends[0])):
            c = self.joints[me_].constraints.new('DAMPED_TRACK')
            c.target, c.track_axis = self.joints[other + '_pin'], 'TRACK_Z'
        side = frame(d)[:, 0]
        p = self.part(name + '_barrel')
        p.tube(a + d * r * .9, a + d * L * rod, r, r * .62, 36, .02, mat)
        p.ring(a + d * L * rod, d, r * 1.18, r * .60, r * .5, 36, .01, 'steel')
        p.ring(a + d * r * 1.2, d, r * 1.12, r * .6, r * .35, 36, .01, 'steel')
        p.cyl(a - side * r * .9, a + side * r * .9, r * .75, 24, .01, 'steel')
        p.cable([a + d * r * 2 + side * r * 1.05, a + d * L * rod * .5 + side * r * 1.35, a + d * L * rod * .93 + side * r * 1.05], r * .16)
        p.done(ends[0])
        p = self.part(name + '_rod')
        p.cyl(b - d * r * .6, a + d * L * rod * .74, r * .55, 32, .005, 'chrome')
        p.cyl(b - side * r * .8, b + side * r * .8, r * .7, 24, .01, 'steel')
        p.done(ends[1])


def build(green=True, seed=7):
    kit.PAINT = 'ox'
    K = OxKit(seed, 'OX')
    body(K)
    head_build(K)
    eye(K, HEAD, EYE_C)
    leg(K, 'L')
    leg(K, 'R')
    arm_L(K)
    arm_R(K)
    hand(K)
    setter_build(K, C_REST[6][2], C_REST[6][1])
    g = K.joints['grip']                                              # place of the clothespin root in the closed jaws
    e = bpy.data.objects.new('OX_pin', None)
    K.col.objects.link(e)
    K.joints['pin'], e.parent, e.empty_display_size = e, g, .05
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = PIN['pin']
    e.matrix_local = Matrix(m)
    for n in bpy.data.materials['ox_rail'].node_tree.nodes:           # the rails end at the lens tube wherever it stands
        if n.name == 'at_lens':
            n.object = K.joints['look']
    if green:
        import ox_green
        ox_green.grow(K)
    pose(K, 'rest')
    return K


def load(prefix='OX'):
    """K for an opened or appended Ox: enough for pose() and all the small functions."""
    K = Kit.__new__(Kit)
    K.prefix, K.col, K.root = prefix, bpy.data.collections[prefix], bpy.data.objects[prefix + '_root']
    K.joints = {o.name[len(prefix) + 1:]: o for o in K.col.all_objects if o.type == 'EMPTY'}
    K.parts = {o.name[len(prefix) + 1:]: o for o in K.col.all_objects if o.type == 'MESH'}
    K.at, K.rng = {}, np.random.default_rng(7)
    return K


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    sc = kit.fresh()
    print('PIN', {k: np.round(v, 3) for k, v in PIN.items() if k in ('wrist', 'jaws')})
    print('IK rest', A_REST.round(1), E_REST, '\nIK pin', A_PIN.round(1), E_PIN)
    print('elbow at rest', C_REST[3][1].round(2), 'in pin', chain(A_PIN)[3][1].round(2), 'legs', {k: v.round(1) for k, v in A_LEG.items()})
    K = build('nogreen' not in args)
    sc['wet'] = 0.
    tri = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in K.col.all_objects if o.type == 'MESH'}
    print('TRIANGLES', sum(tri.values()), 'objects', len(K.col.all_objects), sorted(tri.items(), key=lambda q: -q[1])[:12])
    out = os.environ.get('OX_OUT', '/work/atease/ox/ox.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=False)
    print('SAVED', out)
