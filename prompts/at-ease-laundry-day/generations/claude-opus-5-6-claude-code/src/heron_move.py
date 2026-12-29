"""The Heron moves, the whole minute: rest, iris and look, the finger tears free, the catch (0:20 to 0:25 is approved), the carry,
the wait over the rope, the sock slid off behind the rope (2026-12-28), the way back to the tower.

    import heron_move as hm           # numpy only until apply() or key() is called
    hm.tip(t)                         # 4x4 world matrix of HER_index_tip, 0 to 60 s
    P, F = hm.tip_mesh()              # triangles of the last bone with its rubber in the tip's own coordinates
    hm.muzzle(t), hm.pulleys(t)       # 4x4 of HER_muzzle; places of the two pulleys (y = -0.6, y = +0.6)
    S = hm.state(t)                   # dict: 'joints' {name: degrees}, 'iris', 'head' {yaw, nod, shift, lean}, 'swing' {empty: (x, y)}, 'gun' (lift, swing)
    hm.apply(K, t)                    # poses the machine K = heron.load() without keys
    hm.key(K, 1201, 1500)             # one key per picture (frame = 1 + 60 t), straight lines between them

The movement is laid down as curves in space and time below, solved once for all joints (python heron_move.py bake) and
kept in heron_move.npz, so every second gives the same answer from any start. 20.0 to 25.0 is copied from heron_move_clip.npz
(the clip Zach approved). Switching HER_moss_rest / HER_moss_catch is not done here (see heron_tear.py); key(..., moss=True)
does it at TEAR for tests.

2026-12-28, changed by SOCK (the lead said the sock has the last word on 43.5 to 46.5): the finger's path from 42.70 to 47.58 is now the one the sock was
simulated with (DRAPE and over() below). The sock hangs over the side of the finger that faces us, not over the nose: the foot goes down in front of the
rope, the finger moves over the rope, lays the leg across it, rolls that side down, and draws away to the left. The version of 10:32 is kept as over_v2().
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
T0, T1, HZ, FPS = -1.0, 61.0, 240, 60
CLIP = (19.0, 25.0)                                                # approved: copied, not calculated again
TEAR = 20.75
V = lambda *a: np.array(a, float)

_z = np.load(os.path.join(HERE, 'heron_move_rig.npz'))
_meta = json.loads(str(_z['meta']))
NAMES = [str(n) for n in _z['names']]
REL = dict(zip(NAMES, _z['rel']))
PARENT, POSES, LOOKS, HANG = (_meta[k] for k in ('parent', 'poses', 'looks', 'hang'))
ARM = ['shoulder_R', 'swing_R', 'twist_R', 'elbow_R', 'roll_R', 'wrist_R', 'wrist2_R']
FING = [f'{n}_{k}' for n in ('index', 'middle', 'ring', 'little') for k in (1, 2, 3)] + ['thumb_0', 'thumb_1', 'thumb_2']
POSED = ARM + FING
HEAD = ['yaw', 'nod', 'sx', 'sy', 'sz', 'lx', 'ly']
HANGS = list(HANG)
CATCH = {j: POSES['catch'].get(j, 0.) for j in POSED}


# ================================================================================================
# geometry without Blender
# ================================================================================================
def rz(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]])


def euler(x, y, z=0.):
    """Blender's XYZ order, degrees."""
    a, b, c = (math.radians(q) for q in (x, y, z))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def fk(A, names, H=None):
    """World matrices of the named joints. A = joint angles in degrees, H = head (yaw, nod, shift, lean)."""
    W = {'root': np.eye(4)}
    A = dict(A)
    base = np.eye(4)
    if H is not None:
        A['neck'], A['head'] = H['yaw'], H['nod']
        base[:3, :3], base[:3, 3] = euler(*H['lean']), H['shift']

    def w(n):
        if n not in W:
            M = w(PARENT[n]) @ REL[n]
            W[n] = M @ base if n == 'neck_base' else (M @ rz(A[n]) if A.get(n) else M)
        return W[n]
    return {n: w(n) for n in names}


def rotation(az, pitch, roll=0.):
    """As in heron.py: columns = pointing direction, left, up."""
    a, e, r = (math.radians(q) for q in (az, pitch, roll))
    f = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
    l = V(-math.sin(a), math.cos(a), 0)
    u = np.cross(f, l)
    return np.stack([f, l * math.cos(r) + u * math.sin(r), u * math.cos(r) - l * math.sin(r)], 1)


_W0 = fk({}, ['wrist2_R', 'shoulder_R', 'elbow_R'])
_HF = V(.5, -math.sqrt(.75), 0)
_HAND = np.stack([_HF, np.cross(V(0, 0, 1), _HF), V(0, 0, 1)], 1)
_LOC = _W0['wrist2_R'][:3, :3].T @ _HAND                          # the hand's own axes in its last joint
SH = _W0['shoulder_R'][:3, 3]


def hand_of(A):
    """wrist place, azimuth, pitch and roll of the hand, swivel of the elbow (0 = straight behind, + = away from the body)."""
    W = fk(A, ['wrist2_R', 'elbow_R'])
    M = W['wrist2_R']
    G = M[:3, :3] @ _LOC
    f = G[:, 0]
    az, pi = math.degrees(math.atan2(f[1], f[0])), math.degrees(math.asin(f[2]))
    B = rotation(az, pi)
    ro = math.degrees(math.atan2(G[:, 1] @ B[:, 2], G[:, 1] @ B[:, 1]))
    return M[:3, 3], az, pi, ro, swivel(W['elbow_R'][:3, 3], M[:3, 3])


def swivel(E, Wr):
    d = Wr - SH
    d = d / np.linalg.norm(d)
    a = V(-1, 0, 0)
    a = a - d * (a @ d)
    a /= np.linalg.norm(a)
    b = np.cross(a, d)
    b = b if b[1] < 0 else -b
    q = E - SH
    return math.degrees(math.atan2(q @ b, q @ a))


_rel = [REL['shoulder_R']] + [REL[j] for j in ARM[1:]]
_pre = fk({}, ['waist'])['waist']


def _chain(x):
    M = _pre
    E = None
    for r, a, n in zip(_rel, x, ARM):
        M = M @ r @ rz(a)
        if n == 'elbow_R':
            E = M[:3, 3]
    return M, E


def ik(P, G, sw, x):
    """Seven joint angles for a place of the wrist, an attitude of the hand and a swivel of the elbow, near x."""
    R = G @ _LOC.T

    def res(x):
        M, E = _chain(x)
        D = R.T @ M[:3, :3]
        return np.concatenate([M[:3, 3] - P, [(D[2, 1] - D[1, 2]) * 4, (D[0, 2] - D[2, 0]) * 4, (D[1, 0] - D[0, 1]) * 4], [(swivel(E, M[:3, 3]) - sw) * .1]])
    r = res(x)
    for _ in range(40):
        J = np.stack([(res(x + e) - r) / 1e-4 for e in np.eye(7) * 1e-4], 1)
        dx = np.linalg.solve(J.T @ J + 1e-9 * np.eye(7), -J.T @ r)
        dx *= min(1., 12. / np.abs(dx).max())
        x = x + dx
        r = res(x)
        if np.abs(dx).max() < 1e-9:
            break
    return x, np.linalg.norm(r)


# ================================================================================================
# curves in time
# ================================================================================================
_u = np.linspace(0, 1, 4001)


def ease(t, t0, t1, a=3., b=3.):
    """0 to 1 between t0 and t1. a, b = softness of start and end (3 and more: no step in the acceleration)."""
    k = (a, b)
    if k not in _T:
        w = _u ** (a - 1) * (1 - _u) ** (b - 1)
        c = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
        _T[k] = c / c[-1]
    return np.interp(np.clip((np.asarray(t, float) - t0) / (t1 - t0), 0, 1), _u, _T[k])


_T = {}


def bump(t, t0, t1, a=3., b=3.):
    """0, up to 1 and back to 0; a, b = softness of both ends."""
    u = np.clip((np.asarray(t, float) - t0) / (t1 - t0), 0, 1)
    p = a / (a + b)
    return u ** a * (1 - u) ** b / (p ** a * (1 - p) ** b)


def lerp(a, b, s):
    return a + (b - a) * s


P0, AZ0, PI0, RO0, SW0 = hand_of({})
P1, AZ1, PI1, RO1, SW1 = hand_of(CATCH)


def strain(t):
    """The pull before the tear: 0 to 1, uneven, with two small slips."""
    return .30 * ease(t, 20.14, 20.38) - .09 * ease(t, 20.35, 20.47) + .30 * ease(t, 20.42, 20.62) - .06 * ease(t, 20.59, 20.70) + .55 * ease(t, 20.62, 20.86)


def law(t, t0, t1, up=.42, down=.58):
    """0 to 1 with one soft acceleration (share up of the time) and one long brake (share down)."""
    k = ('law', up, down)
    if k not in _T:
        f = lambda q: q ** 3 * (10 - 15 * q + 6 * q * q)
        w = f(np.clip(_u / up, 0, 1)) ** .72 * f(np.clip((1 - _u) / down, 0, 1)) ** .72
        c = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
        _T[k] = c / c[-1]
    return np.interp(np.clip((np.asarray(t, float) - t0) / (t1 - t0), 0, 1), _u, _T[k])


def bend(rest, *deg):
    return [(deg[i] - (deg[i - 1] if i else 0)) - (rest[i] - (rest[i - 1] if i else 0)) for i in range(3)]


# how far the other fingers close: tighter than FIST in heron.py, whose middle finger ends inside the tower wall
CURL = {'middle': bend((40, 82, 101), 50, 124, 178), 'ring': bend((43, 87, 108), 57, 131, 186), 'little': bend((40, 80, 97), 64, 138, 190)}
# start and length of the curl of joints 1 to 3; before it each finger lifts off the stones and opens (degrees, end).
# Found by a search over the clearance to the tower: closed any later they would sweep through its wall.
ROLL = {'middle': ((20.93, .98), (20.94, .96), (20.93, .97), -30., 22.60), 'ring': ((21.09, .97), (21.10, .97), (20.96, 1.10), -20., 22.62), 'little': ((21.08, 1.00), (21.08, .99), (21.04, 1.02), -4., 22.3)}


def fingers(t, pull=True):
    A = {}
    k = strain(t) * (1 - ease(t, 20.75, 21.35)) if pull else 0.
    A['index_1'] = CATCH['index_1'] * law(t, 20.70, 22.12, .44, .60) - .62 * k
    A['index_2'] = CATCH['index_2'] * law(t, 20.76, 22.22, .46, .56) - .25 * k
    A['index_3'] = CATCH['index_3'] * law(t, 20.84, 22.30, .48, .54)
    for n, (r1, r2, r3, up, end) in ROLL.items():
        for j, (t0, d) in enumerate((r1, r2, r3)):
            A[f'{n}_{j + 1}'] = CURL[n][j] * ease(t, t0, t0 + d, 3, 3.4) + (up * bump(t, 20.80, end, 3, 4) if j == 0 else 0.)
    A['thumb_0'] = CATCH['thumb_0'] * ease(t, 21.35, 22.45, 3, 3.4)
    A['thumb_1'] = CATCH['thumb_1'] * ease(t, 21.45, 22.50, 3, 3.4) - 13 * bump(t, 20.80, 22.10, 3, 4)
    A['thumb_2'] = CATCH['thumb_2'] * ease(t, 21.50, 22.55, 3, 3.4) - 8 * bump(t, 20.80, 22.10, 3, 4)
    return A


CARRY = dict(t0=24.20, ramp=.60, a=2.72, d=V(.447, .895, .0), az=20., rise=.7)


def travel(t):
    """Metres along the carry: the acceleration grows softly to a and stays there."""
    r, a = CARRY['ramp'], CARRY['a']
    x = max(0., t - CARRY['t0'])
    u = min(x / r, 1.)                                            # acceleration = a * smootherstep(u), integrated twice
    v = r * (u ** 6 - 3 * u ** 5 + 2.5 * u ** 4)
    s = r * r * (u ** 7 / 7 - u ** 6 / 2 + u ** 5 / 2)
    return a * (s + v * max(0., x - r) + max(0., x - r) ** 2 / 2)


TIP0, C1, C2 = fk({}, ['index_tip'])['index_tip'][:3, 3], V(-18.35, -25.75, 5.75), V(-17.72, -26.75, 10.2)
_q = np.linspace(0, 1, 2001)[:, None]


def _way():
    """The path of the pad from the wall to the catch, by its length."""
    if 'way' not in _T:
        P = (1 - _q) ** 3 * TIP0 + 3 * (1 - _q) ** 2 * _q * C1 + 3 * (1 - _q) * _q ** 2 * C2 + _q ** 3 * _c['index_tip'][:3, 3]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        _T['way'] = L / L[-1], P
    return _T['way']


def _index(A):
    """The pad seen from the wrist, in the hand's own axes."""
    W = fk({k: v for k, v in A.items() if k.startswith('index')}, ['wrist2_R', 'index_tip'])
    M = W['wrist2_R']
    return (M[:3, :3] @ _LOC).T @ (W['index_tip'][:3, 3] - M[:3, 3])


def hand_goal(t):
    """Place of the wrist, attitude of the hand, swivel of the elbow. The pad has its own path and one law of time,
    the wrist is where hand and finger need it."""
    if t <= CARRY['t0']:
        k = strain(t) * (1 - ease(t, 20.75, 21.35))
        l, W = _way()
        s = law(t, 20.72, 22.24)
        tp = np.array([np.interp(s, l, W[:, i]) for i in range(3)]) + V(0, 0, .013) * bump(t, 22.06, 22.41, 3, 3.2)
        A0, A1 = fingers(t, False), fingers(t)
        az = lerp(AZ0, AZ1, law(t, 20.80, 22.26, .46, .56))
        pi = lerp(PI0, PI1, law(t, 20.80, 22.28, .46, .56)) - 3. * bump(t, 20.95, 22.25, 3, 3)
        ro = lerp(RO0, RO1, law(t, 20.84, 22.28, .46, .56))
        G = rotation(az, pi, ro)
        P = tp - G @ _index(A0) + V(0, 0, .024 * k)
        # behind the hand that already stands, elbow and shoulder still run out; at 24.04 the elbow takes the load
        x = max(0., t - 22.05)
        sw = lerp(SW0, SW1, law(t, 20.76, 22.34, .46, .56)) + .42 * float(ease(t, 22.05, 22.35)) * math.exp(-2.6 * x) * math.sin(2 * math.pi * 1.45 * x) * float(1 - ease(t, 23.2, 24.0))
        sw += SAG * ease(t, 24.02, 24.30, 3, 3)
        return P, G, sw
    return after(t)


SAG = .6


def smooth5(u):
    u = np.clip(u, 0, 1)
    return u ** 3 * (10 - 15 * u + 6 * u * u)


class Law:
    """Metres along a path: acceleration runs softly through values at given seconds. The values are the calmest ones that meet the marks.
    marks: (second, 's' | 'v' | 'a', value)."""
    H = 1 / 960

    def __init__(s, tk, marks, s0=0., v0=0., soft=(), calm=.15, w=None):
        s.t0, n = tk[0], len(tk)
        s.t = np.arange(tk[0], tk[-1] + s.H / 2, s.H)
        B = np.zeros((len(s.t), n))
        for i in range(n):                                        # hat with soft flanks for every knot
            if i:
                k = (s.t >= tk[i - 1]) & (s.t <= tk[i])
                B[k, i] = smooth5((s.t[k] - tk[i - 1]) / (tk[i] - tk[i - 1]))
            if i < n - 1:
                k = (s.t >= tk[i]) & (s.t <= tk[i + 1])
                B[k, i] = 1 - smooth5((s.t[k] - tk[i]) / (tk[i + 1] - tk[i]))
        I = lambda Q: np.concatenate([np.zeros((1, n)), np.cumsum((Q[1:] + Q[:-1]) / 2 * s.H, axis=0)])
        BV = I(B)
        BS = I(BV)
        w = np.gradient(np.asarray(tk, float)) if w is None else np.asarray(w, float)

        def row(m):
            i = int(round((m[0] - s.t0) / s.H))
            x = (m[0] - s.t0)
            return {'a': (B[i], m[2]), 'v': (BV[i], m[2] - v0), 's': (BS[i], m[2] - s0 - v0 * x)}[m[1]]
        C, d = (np.array(q) for q in zip(*map(row, marks)))
        D = np.diff(np.eye(n), axis=0) / np.sqrt(np.diff(tk))[:, None]
        Q = np.diag(w) + calm * D.T @ D
        g = np.zeros(n)
        for m in soft:                                            # marks that are only wished for: (second, kind, value, weight)
            b, v = row(m)
            Q = Q + m[3] * np.outer(b, b)
            g += m[3] * v * b
        K = np.block([[Q, C.T], [C, np.zeros((len(C), len(C)))]])
        x = np.linalg.lstsq(K, np.concatenate([g, d]), rcond=None)[0][:n]
        s.k = dict(zip(np.round(tk, 2).tolist(), x.round(2).tolist()))
        s.a, s.v, s.s = B @ x, v0 + BV @ x, s0 + v0 * (s.t - s.t0) + BS @ x

    def __call__(s, t):
        return float(np.interp(t, s.t, s.s))


def path(P, n=4000, ends=None):
    """Smooth curve (natural cubic, by length) through places. Returns lengths and points; ends = directions at start and end."""
    P = np.asarray(P, float)
    u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for _ in range(3):
        m = len(u)
        h = np.diff(u)
        A, R = np.eye(m), np.zeros_like(P)
        for i in range(1, m - 1):
            A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
            R[i] = 6 * ((P[i + 1] - P[i]) / h[i] - (P[i] - P[i - 1]) / h[i - 1])
        if ends:
            A[0, :2], R[0] = (2 * h[0], h[0]), 6 * ((P[1] - P[0]) / h[0] - ends[0])
            A[-1, -2:], R[-1] = (h[-1], 2 * h[-1]), 6 * (ends[1] - (P[-1] - P[-2]) / h[-1])
        M = np.linalg.solve(A, R)
        q = np.linspace(0, u[-1], n + 1)
        i = np.clip(np.searchsorted(u, q) - 1, 0, m - 2)
        a, b = (u[i + 1] - q) / h[i], (q - u[i]) / h[i]
        X = a[:, None] * P[i] + b[:, None] * P[i + 1] + ((a ** 3 - a)[:, None] * M[i] + (b ** 3 - b)[:, None] * M[i + 1]) * (h[i] ** 2)[:, None] / 6
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
        u = np.interp(u, q, L)
    return L, X


def along(LX, s):
    return np.array([np.interp(s, LX[0], LX[1][:, i]) for i in range(3)])


def arm(t, x):
    A = digits(t)
    x, r = ik(*hand_goal(t), x)
    A.update(zip(ARM, x))
    return A, x, r


_c = fk(CATCH, ['wrist2_R', 'index_tip'])


# ------------------------------------------------------------------------------------------------
# after 0:24.2
# ------------------------------------------------------------------------------------------------
PIN, PLACE = ({j: POSES[p].get(j, 0.) for j in POSED} for p in ('pin', 'place'))
for _q0 in (PIN, PLACE):
    for _n in CURL:                                               # the other fingers stay in the fist that is clear of everything
        _q0.update({f'{_n}_{j + 1}': CURL[_n][j] for j in range(3)})
_, AZ2, PI2, RO2, SW2 = hand_of(PIN)
_, AZ3, PI3, RO3, SW3 = hand_of(PLACE)
TP1, TP2, TP3 = _c['index_tip'][:3, 3], fk(PIN, ['index_tip'])['index_tip'][:3, 3], fk(PLACE, ['index_tip'])['index_tip'][:3, 3]
WAIT, LOWER, THERE, AWAY, DOWN = 39.9, 42.70, 45.9, 47.58, 51.37      # stands over the rope; lowers; cuff on the rope; draws away; touches the tower

# the carry: d is the direction of the approved start, the rest of the way bends off it later
SE = float(CARRY['d'] @ (TP2 - TP1) / (CARRY['d'] @ CARRY['d']))
OFF = TP2 - TP1 - CARRY['d'] * SE
_t25 = 25.0
_e = 1e-3
CARRYLAW = Law([25.0, 25.7, 26.6, 27.6, 28.6, 29.6, 30.5, 31.3, 32.1, 33.2, 34.6, 35.9, 36.8, 37.9, 39.0, WAIT],
               [(25.0, 'a', CARRY['a']), (31.0, 's', 21.9), (30.5, 'v', 2.7), (32.6, 'v', .42), (35.8, 'v', .36), (34.2, 'v', .37), (WAIT, 'a', 0.), (WAIT, 'v', 0.), (WAIT, 's', SE)],
               s0=travel(25.0), v0=(travel(25.0 + _e) - travel(25.0 - _e)) / (2 * _e))


def run(t):
    return travel(t) if t <= 25. else CARRYLAW(min(t, WAIT))


def carried(t):
    """The pad on its way from the catch to the rope."""
    s = run(t)
    out = V(.80, -.60, 0) * 2.3 * float(bump(s, .6, SE + .15, 3, 3.2))                                 # round the shoulder, not straight past it
    up = V(0, 0, 1.) * (CARRY['rise'] * float(ease(t, 24.2, 26.6, 3.6, 3)) + 1.1 * float(bump(s, 1.0, SE, 3, 3)))
    off = OFF - V(0, 0, CARRY['rise'])
    return TP1 + CARRY['d'] * s + out + up + V(off[0], off[1], 0) * float(ease(s, 1., SE, 3, 3)) + V(0, 0, off[2]) * float(ease(s, 6., SE, 3, 2.2))


# ------------------------------------------------------------------------------------------------
# 42.74 to 47.58: over the rope, tip the finger so that the sock slides down behind it, draw the finger back, wait.
# THE FINGER NOW FOLLOWS `DRAPE` (see over()); the numbers from here to over_v2() belong to the version of 10:32 and move nothing any more, except FLEX and T_DIP.
# THESE NUMBERS DECIDED THE DRAPE. Change them, then `python heron_move.py bake` (about 20 s), nothing else needs to follow.
# The front strand of the rope (it carries the sock) runs along x at y = -0.757, z = 8.950, the returning strand at y = -0.447, z = 8.978.
# ------------------------------------------------------------------------------------------------
ROPE_X = -2.55                # where the middle line of the finger crosses the front strand. The sock lies about .1 m to the right of that line: its middle then meets the rope at x = -2.41
FINGER_AZ = 42.               # direction of the finger seen from above, degrees (0 = along the rope to the Ox, 90 = square across to the far side). Free of any touch from 31 to 43;
#                               up to 58 the arm still reaches, but the barrel of the elbow's ram rubs on the upper arm (never in the picture)
REACH = .15                   # nose beyond the rope, m, along the finger. The nose is round: its middle then stands about .13 m behind the rope, the returning strand is .31 m behind it
GAP = .035                    # air between the rope and the underside of the rubber, m
DIP0, DIP1 = -24., -42.       # slope of the finger, degrees: when it stands over the rope, and tipped. It turns about the rope, so GAP and REACH stay
T_OVER = 44.0                 # it stands over the rope
T_DIP = (44.0, 45.0)          # it tips
T_PULL = (45.0, 46.0)         # it draws back
PULL = .35                    # how far back, m
PULL_AZ, PULL_PITCH = None, None    # direction of the way back, degrees (the way the finger points, it goes the other way); None = the finger's own line
ASIDE, T_ASIDE = V(-.13, -.07, -.08), (45.40, 46.15)      # as soon as the nose is off the rope it also makes room for the pin of the Ox (to the left in the picture)
FLEX = (6., 5., 3.)           # share of the tipping that the three finger joints take, degrees; the hand does the rest


def _slope(R):
    """azimuth, pitch and roll of a matrix as in rotation()"""
    f = R[:, 0]
    az, pi = math.degrees(math.atan2(f[1], f[0])), math.degrees(math.asin(f[2]))
    B = rotation(az, pi)
    return az, pi, math.degrees(math.atan2(R[:, 1] @ B[:, 2], R[:, 1] @ B[:, 1]))


_AZT, _PIT, _ROT = _slope(fk(PIN, ['index_tip'])['index_tip'][:3, :3])                            # the pad at 42.74


def _turned(A):
    """The pad's attitude seen from the hand."""
    W = fk({k: v for k, v in A.items() if k.startswith('index')}, ['wrist2_R', 'index_tip'])
    return (W['wrist2_R'][:3, :3] @ _LOC).T @ W['index_tip'][:3, :3]


def _padslope(t):
    p = lerp(_PIT, DIP0, float(ease(t, LOWER, T_OVER, 3.2, 3.4))) + (DIP1 - DIP0) * float(ease(t, *T_DIP, 3., 3.2))
    return lerp(_AZT, FINGER_AZ, float(ease(t, LOWER + .03, T_OVER + .55, 3.0, 3.6))), p, lerp(_ROT, 2., float(ease(t, LOWER + .10, T_OVER + .2, 3.2, 3.6)))


def _onrope(R, pitch):
    """Place of the pad when the front strand passes REACH behind its nose and GAP under it."""
    if 'under' not in _T:
        import line_move
        y, z = (float(q) for q in line_move.strand(ROPE_X, -.6, 45.))
        P = _z['tipP'].astype(float)
        P = P[P[:, 0] > -.9]
        x = P[np.abs(P[:, 1]) < .04, 0].max() - REACH

        def lift(p):                                              # so far under the pad's origin the rope lies, that nothing of the rubber comes nearer than GAP
            Q = P @ rotation(FINGER_AZ, p, 2.).T
            u = rotation(FINGER_AZ, p, 2.)
            lo, hi = .0, .8
            for _ in range(30):
                m = (lo + hi) / 2
                o = u @ V(x, 0., -m)
                if np.hypot(Q[:, 1] - o[1], Q[:, 2] - o[2]).min() < GAP or (Q[np.abs(Q[:, 1] - o[1]) < .02, 2].min() < o[2]):
                    lo = m
                else:
                    hi = m
            return hi
        _T['under'] = V(ROPE_X, y, z), x, lift(DIP0), lift(DIP1)
    r, x, a, b = _T['under']
    return r - R @ V(x, 0., -lerp(a, b, min(max((pitch - DIP0) / (DIP1 - DIP0), 0.), 1.)))


def over_v2(t):
    """The pad from LOWER to AWAY: place, attitude, finger joints."""
    at = _padslope(t)
    R = rotation(*at)
    if 'in' not in _T:                                            # the way in, seen from the place over the rope: forward first, then down
        d = TP2 - _onrope(rotation(_AZT, _PIT, _ROT), DIP0)
        _T['in'] = path([d, d * V(.62, .62, .80), d * V(.24, .22, .36), d * 0.])
    L = _T['in'][0][-1]
    p = _onrope(R, at[1]) + along(_T['in'], L * float(ease(t, LOWER, T_OVER + .06, 3.2, 3.6)))
    a, b, _ = at
    back = rotation(a if PULL_AZ is None else PULL_AZ, b if PULL_PITCH is None else PULL_PITCH)[:, 0]
    p = p - back * (PULL * float(ease(t, *T_PULL, 3., 3.4)) + .005 * float(bump(t, T_PULL[1] - .15, AWAY, 3, 3)))       # and stands almost still
    p = p + ASIDE * float(ease(t, *T_ASIDE, 3., 3.4))
    F = dict(PLACE)
    for j, (a, b) in enumerate(((-.05, -.04), (.0, .03), (.05, .0))):
        n = f'index_{j + 1}'
        F[n] = PIN[n] + FLEX[j] * float(ease(t, T_DIP[0] + a, T_DIP[1] + b, 3., 3.2))
    return p, R, F


# second, then where the edge of the pad over which the sock hangs (EDGE, in the pad's own coordinates) stands against the front strand at x = DRAPE_X:
# along the rope, towards us, above it (metres), then azimuth, pitch and roll of the finger (degrees, roll + = the side towards us goes down)
DRAPE_X, EDGE = -2.41, V(.03, -.125, -.045)
DRAPE = """43.7,-.029,.16,.23,18,-22,14
44.3,-.029,.14,.20,15,-23,28
44.8,-.029,.01,.18,14,-24,34
45.2,-.029,-.03,.102,14,-24,42
45.4,-.029,-.03,.102,14,-24,42
46.1,-.40,-.03,.27,14,-24,42"""
UNTURN, T_UNTURN = V(-.02, 0, .03, 10., 0., -26.), (46.2, AWAY)      # the wool has left it: while the pin bites it slowly begins to turn back, so that the way home is calmer
T_BEND = (43.8, 45.0)          # the finger's own joints take their share of the turning (FLEX)


def over(t):
    """The pad from LOWER to AWAY: place, attitude, finger joints. The sock of sock_move is simulated on exactly this path: change nothing here without a new bake of the sock."""
    if 'drape' not in _T:
        import line_move
        from curve import Curve
        y, z = (float(np.ravel(q)[0]) for q in line_move.strand(np.array([DRAPE_X]), -.6, 45.))
        o, f = V(DRAPE_X, y, z), V(1, -1, 1)
        K = [[LOWER, *((TP2 + rotation(_AZT, _PIT, _ROT) @ EDGE - o) * f), _AZT, _PIT, _ROT]] + [[float(q) for q in k.split(',')] for k in DRAPE.split()]
        _T['drape'] = o, f, Curve([k[0] for k in K], [k[1:] for k in K], v0=np.zeros(6), v1=np.zeros(6)), K[-1][0]
    o, f, c, end = _T['drape']
    q = np.ravel(c(min(max(t, LOWER), end))) + UNTURN * float(ease(t, *T_UNTURN, 3., 3.2))
    R = rotation(*q[3:])
    F = dict(PLACE)
    for j, (a, b) in enumerate(((-.05, -.04), (.0, .03), (.05, .0))):
        n = f'index_{j + 1}'
        F[n] = PIN[n] + FLEX[j] * float(ease(t, T_BEND[0] + a, T_BEND[1] + b, 3., 3.2))
    return o + q[:3] * f - R @ EDGE, R, F


def _away():
    """What is different at AWAY from the old way home: pad, hand, finger; it fades until HOMEWARD."""
    if 'away' not in _T:
        p, R, F = over(AWAY)
        a = _slope(R @ _turned(F).T)
        _T['away'] = p - TP3, a[0] - AZ3, a[1] - PI3, a[2] - RO3, [F[f'index_{k}'] - PLACE[f'index_{k}'] for k in (1, 2, 3)]
    return _T['away']


HOMEWARD = 48.6                                                   # from here on everything is as in the version of 2026-12-26

# back to the tower. The hand has a path of its own here: away along the finger's line, up and round the shoulder, down on the stones.
_f3 = fk(PLACE, ['wrist2_R', 'index_1', 'index_tip'])
WR3, WR0 = _f3['wrist2_R'][:3, 3], P0
_out = V(-.80, -.46, .20)                                         # away towards -X first: the pad leaves the cuff along the rope
_out = _out / np.linalg.norm(_out)
# Searched for the smallest accelerations while it is in the picture (47.58 to 48.4, and from 50.35). In between nobody sees it, there it covers most of the way.
HOME = path([WR3, WR3 + _out * .9, V(-12.996, -7.193, 13.241), V(-14.338, -12.555, 14.953), V(-21.242, -19.906, 10.848), WR0], ends=(_out, V(-.10, .05, -1.)))
HOMELAW = Law([AWAY, 47.9, 48.2, 48.5, 48.8, 49.2, 49.65, 50.05, 50.4, 50.8, 51.1, DOWN],
              [(AWAY, 'a', 0.), (DOWN, 'a', 0.), (DOWN, 'v', 0.), (DOWN, 's', HOME[0][-1]), (50.4, 's', HOME[0][-1] - 1.803), (50.4, 'v', 4.767)], calm=.05)


def flat(n, *deg):
    return bend({'index': (42, 86, 106), 'middle': (40, 82, 101), 'ring': (43, 87, 108), 'little': (40, 80, 97)}[n], *deg)


# the open hand it comes with, and how it lies in the end: the index a little higher than before
OPEN = {'index': flat('index', 17, 50, 64), 'middle': flat('middle', 19, 52, 68), 'ring': flat('ring', 22, 56, 72), 'little': flat('little', 21, 54, 68)}
LAID = {'index': flat('index', 31, 84, 103), 'middle': [0., 0., 0.], 'ring': [0., 0., 0.], 'little': [0., 0., 0.]}
#        opens from .. to, lies down from .. to (joint 1; the next joints follow a little later)
UNROLL = {'index': (47.85, 49.7, 49.75, 51.62), 'middle': (47.95, 49.75, 49.62, 51.37), 'ring': (48.05, 49.8, 49.55, 51.30), 'little': (48.2, 49.85, 49.50, 51.24)}


def homefingers(t):
    F = {}
    for n, (a, b, c, d) in UNROLL.items():
        for j in range(3):
            q = lerp(PLACE[f'{n}_{j + 1}'], OPEN[n][j], float(ease(t, a + .05 * (2 - j), b + .04 * (2 - j), 3, 3)))
            F[f'{n}_{j + 1}'] = lerp(q, LAID[n][j], float(ease(t, c + .06 * j, d + .03 * j, 3, 3.6)))
    for j, a, b in (('thumb_0', 48.1, 50.6), ('thumb_1', 48.0, 50.4), ('thumb_2', 48.0, 50.2)):
        F[j] = PLACE[j] * (1 - float(ease(t, a, b, 3, 3))) - {'thumb_1': 14., 'thumb_2': 8.}.get(j, 0.) * float(bump(t, 49.2, DOWN + .05, 3, 3.4))
    return F


def goal(t):
    """Pad (from AWAY on: wrist), attitude of the hand (azimuth, pitch, roll, or its matrix), swivel and fingers after 0:24.2."""
    if LOWER < t <= AWAY:
        p, R, F = over(t)
        return p, R @ _turned(F).T, lerp(SW2, SW3, float(ease(t, LOWER - .02, THERE - .25, 3.0, 3.6))), F
    if t <= LOWER:
        F = dict(CATCH)
        for n in CURL:
            F.update({f'{n}_{j + 1}': CURL[n][j] for j in range(3)})
        k = float(ease(t, 27., 38., 3, 3))
        for j in ('index_1', 'index_2', 'index_3'):
            F[j] = lerp(CATCH[j], PIN[j], k)
        az = AZ1 + CARRY['az'] * float(ease(t, 24.30, 27.8, 3.4, 3)) + (AZ2 - AZ1 - CARRY['az']) * float(ease(t, 26.4, 39.0, 3, 3))
        pi = lerp(PI1, PI2, float(ease(t, 25.4, 38.4, 3, 3.2)))
        ro = lerp(RO1, RO2, float(ease(t, 25.8, 37.6, 3, 3)))
        sw = SW1 + SAG * float(ease(t, 24.02, 24.30, 3, 3)) + 30 * float(ease(t, 24.22, 28.0, 3.4, 3)) + (SW2 - SW1 - 30 - SAG) * (.82 * float(ease(t, 25.0, 33.4, 3, 3.2)) + .18 * float(ease(t, 35.4, 39.4, 3, 3.2)))
        sw -= 38 * float(bump(t, 25.6, 38.2, 3, 7.)) + 9 * float(bump(t, 25.5, 30.4, 3, 3)) + 7 * float(bump(t, 30.4, 39.2, 3, 3))            # the elbow stays lower and further back, else the fork of the shoulder turns into the chest
        return carried(t), (az, pi, ro), sw, F
    W, u = along(HOME, HOMELAW(min(t, DOWN))), (t - AWAY) / (DOWN - AWAY)
    az = lerp(AZ3, AZ0, float(ease(u, .101, .698)))
    pi = lerp(PI3, PI0, float(ease(u, .012, .593))) + .34 * float(bump(u, .4, 1.))
    ro = lerp(RO3, RO0, float(ease(u, .013, .988)))
    sw = lerp(SW3, SW0, float(ease(u, .02, .97, 3, 3.2))) - 54 * float(bump(t, 48.3, 51.25, 3, 4.1))
    F = homefingers(t)
    if t < HOMEWARD:                                              # from the new place over to the old way
        G = rotation(az, pi, ro)
        p = W + G @ _index(F)
        d, a, b, c, f = _away()
        k = lambda x, y: 1 - float(ease(t, AWAY + x, HOMEWARD - y, 3, 3))
        for i in (1, 2, 3):
            F[f'index_{i}'] += f[i - 1] * k(.02 * i, .02 * (3 - i))
        G = rotation(az + a * k(.0, .0), pi + b * k(.05, .02), ro + c * k(.03, .04))
        W = p + d * k(.10, .0) - G @ _index(F)
        return W, G, sw, F
    return W, (az, pi, ro), sw, F


def after(t):
    tp, at, sw, F = goal(t)
    G = at if isinstance(at, np.ndarray) else rotation(*at)
    return (tp if t > AWAY else tp - G @ _index(F)), G, sw


# While the finger is rolled over (see DRAPE) the curled middle finger and the thumb would cut through the front strand: they open a little and close again.
# degrees for joints 1 to 3 (thumb 0 to 2), then opens from .. to, closes from .. to
SPREAD = {'middle': ((-38., -20., -8.), 43.75, 45.05, 47.15, 48.5), 'ring': ((-13., -8., -4.), 43.85, 45.15, 47.10, 48.5), 'thumb': ((0., -22., -16.), 42.75, 43.75, 47.45, 48.55)}


def digits(t):
    if t <= CARRY['t0']:
        return fingers(t)
    F = goal(t)[3]
    for n, (d, a, b, c, e) in SPREAD.items():
        k = float(ease(t, a, b, 3., 3.2)) * (1 - float(ease(t, c, e, 3., 3.2)))
        for i, q in enumerate(d):
            F[f'{n}_{i if n == "thumb" else i + 1}'] += q * k
    return F


def _aim(H, P, g=None):
    """Turn yaw and nod of H until the point P stands in the head where the pad stands in the approved look (or in the direction g)."""
    g = _T['gaze'] if g is None else g
    for _ in range(6):
        def d(yaw, nod):
            M = fk({}, ['head'], dict(H, yaw=yaw, nod=nod))['head']
            q = M[:3, :3].T @ (P - M[:3, 3])
            return q / np.linalg.norm(q)
        f = d(H['yaw'], H['nod'])
        r = g - f
        G = np.stack([(d(H['yaw'] + .01, H['nod']) - f) / .01, (d(H['yaw'], H['nod'] + .01) - f) / .01], 1)
        s = np.linalg.lstsq(G, r, rcond=None)[0]
        H = dict(H, yaw=H['yaw'] + s[0], nod=H['nod'] + s[1])
    return H


# what it looks at after the catch
OXEYE = V(18.8, 5.2, 21.0)
CUFFP = V(-2.4, -.70, 8.95)
_OXH = np.array([(35.0, 11.5, 21.5, 4.5), (35.9, 11, 21, 6.), (36.6, 9, 18, 11.), (37.5, 5, 11, 13.), (38.4, 1.5, 4, 11.5), (39.3, -.1, 1.0, 9.8), (39.7, -.25, .7, 9.5),
                 (40.2, -.8, .6, 9.8), (40.9, -1.8, .3, 9.5), (43.0, -1.8, .3, 9.5)])


def oxhand(t):
    """Where the hand (from 38 s the tool) of the Ox is: from ox_move when that is baked, else a sketch of its way."""
    if 'ox' not in _T:
        try:
            import ox_move
            if not os.path.exists(os.path.join(HERE, 'ox_move.npz')):
                raise RuntimeError('ox_move.npz missing')
            q = np.arange(34., 44.01, .05)                          # its hand; from 38.2 on more and more the pin in its tool
            k = np.array([float(ease(x, 38.0, 39.5)) for x in q])[:, None]
            _T['ox'] = np.array([ox_move.hand(x)[:3, 3] for x in q]) * (1 - k) + np.array([ox_move.grip(x)[:3, 3] for x in q]) * k
        except Exception as e:
            print('no ox_move yet, sketch of its hand used:', str(e)[:80])
            q = np.arange(34., 44.01, .05)
            _T['ox'] = np.stack([np.interp(q, _OXH[:, 0], _OXH[:, i]) for i in (1, 2, 3)], 1)
    q = t - np.linspace(.10, .55, 12)                              # it follows a moment behind, softly
    return np.array([np.interp(q, np.arange(34., 44.01, .05), _T['ox'][:, i]).mean() for i in range(3)])


def eye(t):
    """iris, yaw, nod, shift, lean"""
    L = LOOKS['catch']
    ir = .30 + .50 * ease(t, 19.14, 19.66, 3, 4) - .22 * ease(t, 22.80, 23.40) + .17 * ease(t, 23.45, 24.05)          # it focuses: closes, then opens a little
    ir += -.20 * ease(t, 30.52, 31.05, 3, 4) + .15 * ease(t, 36.15, 36.95) - .10 * ease(t, 40.2, 41.2) + .14 * ease(t, 43.0, 44.4) - .44 * ease(t, 48.9, 51.6)
    s = ease(t, 20.28, 22.55, 3, 3.6)
    yaw = L['yaw'] * s
    nod = 2.5 * ease(t, 19.60, 20.35) + 15.0 * ease(t, 20.32, 22.50, 3, 3.6) + (L['nod'] - 17.5) * (1.06 * ease(t, 22.72, 23.75) - .06 * ease(t, 23.65, 24.10))      # lands: it still looks over the finger, then bows to the sock
    n = ease(t, 20.45, 22.75, 3, 3.6) * (1 - .35 * ease(t, 24.5, 28.5, 3, 3))
    sh, le = [np.array(L[k], float) * n for k in ('shift', 'lean')]
    if t <= 24.2:
        return ir, yaw, nod, sh, le
    # the head comes upright while it looks at the Ox, bends over the rope, and settles back at the end
    for k, a, b in (('pin', 30.35, 32.3), ('place', 42.5, 44.9), ('rest', 48.7, 52.1)):
        q = float(ease(t, a, b, 3, 3.4))
        sh, le = (x + (np.array(LOOKS[k][m] if k != 'rest' else (0., 0., 0.)[:len(x)], float) - x) * q for x, m in ((sh, 'shift'), (le, 'lean')))
    H0 = dict(yaw=yaw, nod=nod, shift=sh, lean=le)
    G = _T['gaze']
    ahead = G + (V(0, 1., 0) - G) * float(ease(t, 30.3, 32., 3, 3))
    ahead /= np.linalg.norm(ahead)
    Y, N = [], []

    def to(P, g, a, b, late=.05):
        """turn over to the point P between a and b; the nod starts and ends a little later than the yaw"""
        H = _aim(dict(H0, yaw=(Y or [yaw])[-1], nod=(N or [nod])[-1]), P, g) if P is not None else dict(yaw=0., nod=0.)
        wy, wn = (float(law(t, a, b, .40, .60)), float(law(t, a + late, b + 2 * late, .42, .58))) if Y else (1., 1.)
        Y.append(H['yaw'] if not Y else lerp(Y[-1], H['yaw'], wy))
        N.append(H['nod'] if not N else lerp(N[-1], H['nod'], wn))

    if t < 32.5:                                                  # the eye stays with the sock, a moment behind it
        to(np.mean([carried(q) for q in t - np.linspace(.02, .22, 9)], 0), G, 0, 0)
    if t > 30.4:
        to(OXEYE, ahead, 30.42, 31.85)                              # from its hand to the Ox
    if t > 35.8:
        to(oxhand(t), ahead, 35.95, 37.45, .08)                     # a hand comes up over there; from now on it follows that
    if t > 42.4:
        to(CUFFP + V(0, 0, .3) * (1 - float(ease(t, 43., 45.5))), ahead, 42.62, 43.95, .06)
    if t > 48.5:
        to(None, None, 48.75, 51.75, .12)                           # and up again, to where it has always looked
    return ir, Y[-1], N[-1], sh, le


_M = fk({}, ['head'], dict(LOOKS['catch'], shift=LOOKS['catch']['shift'], lean=LOOKS['catch']['lean']))['head']
_T['gaze'] = _M[:3, :3].T @ (_c['index_tip'][:3, 3] - _M[:3, 3])
_T['gaze'] /= np.linalg.norm(_T['gaze'])


# ================================================================================================
# ivy that lies against metal: it may swing only this share, or it would cut into the plate beside it (measured on the meshes)
HELD = dict(hand2=.12, hand3=.4, hand4=.2, armR0=.45, armR1=.5, armR2=.25, armR3=.2, armR4=.4, armR5=.35, armR7=.25, foreR6=.35, hipR4=.15, hipR7=.25, chest2=.3, gun0=.3, gun2=.35, mouth0=.5, capR6=.6, thighL11=.5)


def gun(t):
    """Degrees the gun is lifted, and swung to its left (+Y)."""
    s5 = lambda a, b: float(smooth5((t - a) / (b - a)))
    ring = lambda t0, f, d: 0. if t <= t0 else float(ease(t, t0, t0 + .12)) * math.exp(-d * (t - t0)) * math.sin(2 * math.pi * f * (t - t0))
    up = .40 * (s5(30.85, 31.95) - s5(49.55, 50.75)) + .016 * ring(31.84, 1.1, 2.8) - .026 * ring(50.62, 1.0, 2.6)       # with the rope: line_move.tight
    return up + .22 * float(bump(t, 36.95, 41.9, 3.4, 3.8)), .10 * float(bump(t, 36.6, 41.6, 3, 4))          # it follows the tool, a very little


def gunjoints(t):
    a, b = gun(t)
    return {'elbow_L': -a, 'twist_L': -b}


def weather(t):
    """Strength of the wind on hoses and ivy, 1 = the storm of the approved clip."""
    return .26 + .74 * ease(t, 9.75, 13.2, 3, 3) - .45 * ease(t, 40., 46., 3, 3) - .20 * ease(t, 46., 50., 3, 3)


def gusts(t, n, seed):
    """Storm wind on n strands, about -1 to 1, two directions: slow, never the same twice, passing from strand to strand."""
    g = np.random.default_rng(seed)
    f = np.array([.17, .31, .47, .73, 1.09]) * (1 + .22 * g.uniform(-1, 1, (n, 2, 5)))
    p = g.uniform(0, 2 * np.pi, (1, 2, 5)) + g.uniform(-.9, .9, (n, 2, 5)) * np.array([.4, .6, 1., 1.6, 3.])
    return (np.array([.5, .42, .34, .24, .15]) * np.sin(2 * np.pi * f * t + p)).sum(2)


def hanging(ts, J, E):
    """Every strand as a pendulum of its own length: driven by its joint and the wind, slowed by the air. Degrees about x and y."""
    n = len(HANGS)
    par = [PARENT[h] for h in HANGS]
    P = np.empty((len(ts), n, 3))
    for i, t in enumerate(ts):
        W = fk(dict(zip(POSED, J[i]), **gunjoints(t)), sorted(set(par)), dict(yaw=E[i, 1], nod=E[i, 2], shift=E[i, 3:6], lean=E[i, 6:8]))
        P[i] = [(W[q] @ REL[h])[:3, 3] for q, h in zip(par, HANGS)]
    dt = 1 / HZ
    v = np.gradient(P, dt, axis=0)
    a = np.gradient(v, dt, axis=0)
    low = np.array([_meta['low'][h] for h in HANGS])
    L = np.maximum(.67 * low, .16)[:, None]
    ivy = np.array(['root_' not in h and 'hang_ivy_' not in h for h in HANGS])[:, None]
    lim = np.where(ivy, 19., 30.) * math.pi / 180
    air = np.where(ivy, 1.0, .8)                                  # a falling strand would reach about 10 m/s
    wind = np.where(ivy, .42, .55)                                # m/s2
    q, w = np.zeros((n, 2)), np.zeros((n, 2))
    out = np.empty((len(ts), n, 2))
    sub = 4
    for i in range(-6 * HZ, len(ts)):
        k = max(i, 0)
        F = wind * float(weather(T0 + i * dt)) * gusts(T0 + i * dt, n, 11)
        if i > 0:
            F = F - a[k, :, :2] - air * v[k, :, :2]
        ge = np.maximum(9.81 + (a[k, :, 2:] + air * v[k, :, 2:] if i > 0 else 0.), 3.5)
        for _ in range(sub):
            s = np.linalg.norm(q, axis=1, keepdims=True) / lim
            acc = F / L - ge / L * q * (1 + 2.5 * s ** 4) - (air + .30 * np.sqrt(9.81 / L)) * w
            w = w + acc * dt / sub
            q = q + w * dt / sub
        if i >= 0:
            out[i] = q
    r = np.linalg.norm(out, axis=2, keepdims=True) / (1.1 * lim) + 1e-9
    q = out * np.tanh(r) / r                                      # soft end, so nothing jerks
    q = q * np.array([HELD.get(h[5:], 1.) for h in HANGS])[:, None]
    return np.degrees(np.stack([q[:, :, 1], -q[:, :, 0]], 2))


MASTS = ((V(-30.98, -5.42), 32.7, .95), (V(-30.98, -5.98), 30.8, 1.5))    # the two aerials: foot, top, own swings a second


def masts(ts, E):
    """How far the tips of the aerials stand off, metres along the head's own x and y."""
    M0 = fk({}, ['head'], dict(yaw=0., nod=0., shift=(0, 0, 0), lean=(0, 0)))['head']
    M = np.array([fk({}, ['head'], dict(yaw=e[1], nod=e[2], shift=e[3:6], lean=e[6:8]))['head'] for e in E])
    dt = 1 / HZ
    out = []
    for i, (foot, top, f) in enumerate(MASTS):
        q = np.linalg.inv(M0) @ np.array([*foot, 26.5 + .7 * (top - 26.5), 1.])
        a = np.gradient(np.gradient(M @ q, dt, axis=0), dt, axis=0)[:, :3]
        a = np.einsum('ij,tkj,tk->ti', M0[:3, :3], M[:, :3, :3], a)[:, :2]
        w, x, v = 2 * math.pi * f, np.zeros(2), np.zeros(2)
        o = np.empty((len(ts), 2))
        for k in range(-8 * HZ, len(ts)):
            F = .55 * float(weather(T0 + k * dt)) * gusts(T0 + k * dt, 1, 31 + i)[0] - (1.25 * a[k] if k > 0 else 0.)
            for _ in range(4):
                v = v + (F - w * w * x - 2 * .09 * w * v) * dt / 4
                x = x + v * dt / 4
            if k >= 0:
                o[k] = x
        out.append(o)
    return np.concatenate(out, 1)


HOSES = {'wristhose_a': ('roll_R', 'wrist2_R'), 'wristhose_b': ('roll_R', 'wrist2_R'), **{f'neck_cable{i}': ('waist', 'neck_base') for i in range(7)}}
SWING = V(-15.8, 0, 9.)                                           # the children's swing hangs from the barrel here


def _sprung(ts, F, w, z, sub=4):
    """What a sprung thing does under the acceleration F(k) (k < 0: before the start). w = own circle frequency, z = damping."""
    q = v = np.zeros_like(F(0))
    out = np.empty((len(ts),) + q.shape)
    dt = 1 / HZ
    for k in range(-8 * HZ, len(ts)):
        f = F(k)
        for _ in range(sub):
            v = v + (f - w * w * q - 2 * z * w * v) * dt / sub
            q = q + v * dt / sub
        if k >= 0:
            out[k] = q
    return out


def hoses(ts, J, E):
    """How far the middle of every hose stands off its quiet curve, metres in the world: the hand's jolts and the wind. Still from 20.0 to 25.0 (approved)."""
    P = np.empty((len(ts), len(HOSES), 3))
    for i, t in enumerate(ts):
        W = fk(dict(zip(POSED, J[i])), ['wrist2_R', 'neck_base'], dict(yaw=E[i, 1], nod=E[i, 2], shift=E[i, 3:6], lean=E[i, 6:8]))
        P[i] = [W[b][:3, 3] for a, b in HOSES.values()]
    a = np.gradient(np.gradient(P, 1 / HZ, axis=0), 1 / HZ, axis=0)
    n = len(HOSES)
    w = 2 * math.pi * np.array([1.25, 1.42] + [1.7, 1.45, 1.3, 1.6, 1.4, 1.25, 1.5])[:, None]
    lim = np.array([.034, .034] + [.02] * 7)[:, None]
    side = np.array([.9, 1., .3])

    def F(k):
        t = T0 + k / HZ
        g = gusts(t * 1.7, n, 51)
        return 1.0 * float(weather(t)) * np.concatenate([g, .3 * g[:, :1]], 1) - (side * a[k] if k > 0 else 0.)
    q = _sprung(ts, F, w, .13)
    r = np.linalg.norm(q, axis=2, keepdims=True) / lim + 1e-9
    q = q * np.tanh(r) / r
    e = 1 - smooth5((ts - 19.2) / .75) + smooth5((ts - 25.02) / .9)
    return q * e[:, None, None]


def swinging(ts):
    """The children's swing in the wind: radians about the barrel, - = towards the village side (-Y)."""
    F = lambda k: float(weather(T0 + k / HZ)) * (np.array([-.16]) + .15 * gusts(T0 + k / HZ, 1, 77)[0, :1]) / 7.5
    return _sprung(ts, F, math.sqrt(9.81 / 7.5), .07, 1)


def _part(job):
    """One share of the bake: joints from 23.0 on, joints before it, or the look."""
    ts = np.arange(int(round((T1 - T0) * HZ)) + 1) / HZ + T0
    k0 = int(np.searchsorted(ts, 23.))
    if job == 'look':                                             # smooth, 60 a second are enough
        return np.array([[q[0], q[1], q[2], *q[3], *q[4]] for q in map(eye, np.arange(int(round((T1 - T0) * 60)) + 1) / 60 + T0)]), 0.
    x, worst, out = np.array([CATCH[j] for j in ARM]), 0., []
    for i in range(k0, len(ts)) if job == 'on' else range(k0 - 1, -1, -1):
        A, x, r = arm(ts[i], x)
        worst = max(worst, r)
        out.append([A[j] for j in POSED])
    return np.array(out if job == 'on' else out[::-1]), worst


def bake(path=os.path.join(HERE, 'heron_move.npz'), quiet=False):
    ts = np.arange(int(round((T1 - T0) * HZ)) + 1) / HZ + T0
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as ex:
        (Jb, w0), (Ja, w1), (E, _) = ex.map(_part, ('back', 'on', 'look'))
    J, worst = np.concatenate([Jb, Ja]), max(w0, w1)
    E = np.array([_spline(E, (t - T0) * 60) for t in ts])
    c = np.load(os.path.join(HERE, 'heron_move_clip.npz'))        # the approved clip: copied, not calculated again
    k = np.searchsorted(ts, c['t'][0] - 1e-6)
    m = slice(k, k + len(c['t']))
    assert np.abs(ts[m] - c['t']).max() < 1e-6
    q = c['t'][:, None]
    w = smooth5((q - 19.4) / .5) * smooth5((25.6 - q) / .55)        # 1 from 19.9 to 25.05
    far = {n: float(np.abs((X[m] - c[n]) * w).max()) for n, X in (('J', J), ('E', E))}
    J[m] += (c['J'] - J[m]) * w
    E[m] += (c['E'] - E[m]) * w
    W, M = hanging(ts, J, E), masts(ts, E)
    w2 = smooth5((q - 19.) / .9) * smooth5((27.1 - q) / 2.)
    far.update({n: float(np.abs((X[m] - c[n].reshape(X[m].shape)) * w2.reshape((-1,) + (1,) * (X.ndim - 1))).max()) for n, X in (('W', W), ('M', M))})
    W[m] += (c['W'] - W[m]) * w2[:, :, None]
    M[m] += (c['M'] - M[m]) * w2
    np.savez_compressed(path, t=ts, J=J, E=E, W=W[::HZ // 60].astype('f'), M=M[::HZ // 60], H=hoses(ts, J, E)[::HZ // 60].astype('f'), S=swinging(ts)[::HZ // 60])      # hanging things: 60 a second, exact at every picture
    _D.clear()
    if not quiet:
        print('BAKED', len(ts), 'times, worst rest of the solver', worst, '; new against the approved clip before copying (largest):', far)


_D = {}


def _data():
    if not _D:
        z = np.load(os.path.join(HERE, 'heron_move.npz'))
        _D.update({k: z[k] for k in z.files})
    return _D


def _at(Q, t):
    return _spline(Q, (t - T0) * HZ)


def _spline(Q, x):
    """Smooth curve through the table (cubic)."""
    x = min(max(x, 0.), len(Q) - 1.)
    i = min(int(x), len(Q) - 2)
    u = x - i
    p0, p1, p2, p3 = Q[max(i - 1, 0)], Q[i], Q[i + 1], Q[min(i + 2, len(Q) - 1)]
    return p1 + .5 * u * (p2 - p0 + u * (2 * p0 - 5 * p1 + 4 * p2 - p3 + u * (3 * (p1 - p2) + p3 - p0)))


def state(t):
    D = _data()
    e = _at(D['E'], t)
    return dict(joints=dict(zip(POSED, _at(D['J'], t).tolist()), **gunjoints(t)), iris=float(e[0]), gun=gun(t),
                head=dict(yaw=float(e[1]), nod=float(e[2]), shift=tuple(e[3:6].tolist()), lean=tuple(e[6:8].tolist())),
                swing=dict(zip(HANGS, _spline(D['W'], (t - T0) * 60).tolist())), aerial=_spline(D['M'], (t - T0) * 60).tolist(),
                hose=dict(zip(HOSES, _spline(D['H'], (t - T0) * 60))), childswing=float(_spline(D['S'], (t - T0) * 60)[0]))


def tip(t):
    return fk(state(t)['joints'], ['index_tip'])['index_tip']


def muzzle(t):
    return W0B(t) @ _at4(-12., 0., 9.)


def pulleys(t):
    """Middle of the two iron pulleys under the muzzle: y = -0.6 and y = +0.6."""
    M = W0B(t)
    return [(M @ _at4(-11.72, y, 9.))[:3, 3] for y in (-.6, .6)]


def _at4(*p):
    M = np.eye(4)
    M[:3, 3] = p
    return M


_W0B = fk({}, ['barrel'])['barrel']


def tip_mesh():
    return _z['tipP'].astype(float), _z['tipF'].copy()


# ================================================================================================
# Blender side
# ================================================================================================
def _swings(K):
    """Every hanging strand copies its attitude from an own empty HER_swing_* under the root, so it can swing."""
    import bpy
    out = {}
    for n in HANGS:
        h = K.joints[n]
        c = next(q for q in h.constraints if q.type == 'COPY_ROTATION')
        nm = f'{K.prefix}_swing_{n[5:]}'
        o = bpy.data.objects.get(nm)
        if o is None:
            o = bpy.data.objects.new(nm, None)
            o.empty_display_size = .1
            for col in K.root.users_collection:
                col.objects.link(o)
            o.parent = K.root
        c.target = o
        out[n] = o
    return out


def _aerials(K):
    """Four shape keys on the head: the tips of the two aerials one metre along x and y, bent like a rod held at its foot."""
    for o in K.joints['head'].children:
        if o.type == 'MESH' and len(o.data.vertices) > 5000:
            P = np.empty(len(o.data.vertices) * 3, 'f')
            o.data.vertices.foreach_get('co', P)
            P = P.reshape(-1, 3)
            if P[:, 2].max() > 32:
                break
    if not o.data.shape_keys:
        o.shape_key_add(name='Basis', from_mix=False)
        for i, (foot, top, _) in enumerate(MASTS):
            m = (np.abs(P[:, :2] - foot).max(1) < .17) & (P[:, 2] > 26.5)
            u = np.clip((P[:, 2] - 26.5) / (top - 26.5), 0, 1) * m
            for k in (0, 1):
                b = o.shape_key_add(name=f'aerial_{i}{"xy"[k]}', from_mix=False)
                b.slider_min, b.slider_max = -2., 2.
                Q = P.copy()
                Q[:, k] += u * u * (3 - u) / 2
                b.data.foreach_set('co', Q.ravel())
    kb = o.data.shape_keys.key_blocks
    return [kb[f'aerial_{i}{k}'] for i in range(len(MASTS)) for k in 'xy']


def _sways(K):
    """Six shape keys on every hose that swings: its two inner handles along x, y, z (in the rest places, the hooks turn them later)."""
    import bpy
    out = {}
    for n in HOSES:
        o = bpy.data.objects[f'{K.prefix}_{n}']
        if not o.data.shape_keys:
            o.shape_key_add(name='Basis', from_mix=False)
            for i, h in ((0, 'handle_right'), (1, 'handle_left')):
                for k in range(3):
                    b = o.shape_key_add(name=f'sway_{i}{"xyz"[k]}', from_mix=False)
                    b.slider_min, b.slider_max = -1., 1.
                    q = getattr(b.data[i], h).copy()
                    q[k] += 4 / 3                                    # so that 1 moves the middle of the hose one metre
                    setattr(b.data[i], h, q)
        kb = o.data.shape_keys.key_blocks
        out[n] = [kb[f'sway_{i}{k}'] for i in (0, 1) for k in 'xyz']
    return out


_REST = fk({}, ['roll_R', 'wrist2_R', 'waist', 'neck_base'])


def _channels(K, t, sw, ae, ho):
    """(object, 'rotation_euler', 'location' or 'value', values) of everything that moves."""
    S = state(t)
    r = math.radians
    C = [(K.joints[j], 'rotation_euler', (0., 0., r(a))) for j, a in S['joints'].items()]
    a = 36.3 * (1 - .90 * min(1., max(0., S['iris'])))
    C += [(K.joints[f'iris_{i}'], 'rotation_euler', (0., 0., r(a))) for i in range(9)]
    H = S['head']
    C += [(K.joints['neck'], 'rotation_euler', (0., 0., r(H['yaw']))), (K.joints['head'], 'rotation_euler', (0., 0., r(H['nod']))),
          (K.joints['neck_base'], 'location', H['shift']), (K.joints['neck_base'], 'rotation_euler', (r(H['lean'][0]), r(H['lean'][1]), 0.))]
    C += [(sw[n], 'rotation_euler', (r(v[0]), r(v[1]), 0.)) for n, v in S['swing'].items()]
    C += [(b, 'value', (v,)) for b, v in zip(ae, S['aerial'])]
    W = fk(S['joints'], list(_REST), H)
    for n, (a, b) in HOSES.items():
        q = [(W[j][:3, :3] @ _REST[j][:3, :3].T).T @ S['hose'][n] for j in (a, b)]
        C += [(b, 'value', (float(v),)) for b, v in zip(ho[n], np.concatenate(q))]
    o = _childswing()
    if o:
        P = W0B(t) @ np.append(SWING, 1)
        C += [(o, 'location', tuple(P[:3].tolist())), (o, 'rotation_euler', (S['childswing'], 0., 0.))]
    return C


def _childswing():
    """The swing on the barrel belongs to the village; if it is in the scene it moves with the gun and the wind."""
    import bpy
    o = bpy.data.objects.get('VIL_swing')
    return o if o and not o.library and (V(*o.location) - SWING) @ (V(*o.location) - SWING) < .25 else None


def W0B(t):
    """What the gun does to a thing that rides on its barrel."""
    return fk(gunjoints(t), ['barrel'])['barrel'] @ np.linalg.inv(_W0B)


def apply(K, t):
    import bpy
    for o, path, v in _channels(K, t, _swings(K), _aerials(K), _sways(K)):
        setattr(o, path, v if len(v) > 1 else v[0])
    bpy.context.view_layer.update()


def key(K, f0=1201, f1=1500, moss=False):
    """One key per picture from f0 - 1 to f1 + 1, straight lines between them."""
    import bpy
    sw, ae, ho = _swings(K), _aerials(K), _sways(K)
    fr = np.arange(f0 - 1, f1 + 2)
    tab = [_channels(K, (f - 1) / FPS, sw, ae, ho) for f in fr]
    for k, (o, path, _) in enumerate(tab[0]):
        Q = np.array([q[k][2] for q in tab])
        for i in range(Q.shape[1]):
            if (path == 'rotation_euler' and i < 2 or path == 'value') and not np.ptp(Q[:, i]) and not Q[0, i]:
                if path == 'value': o.value = 0.                  # say the zero: a new shape key starts at 1 (hoses bent a metre off, film 1462 to 1673)
                else: getattr(o, path)[i] = 0.                    # and pose() may have left a lean behind (head, film 1352 to 1407)
                continue
            _curve(bpy, o, path, i, fr, Q[:, i])
    if moss:
        for o in K.root.children_recursive:
            n = o.name[len(K.prefix) + 1:]
            if n.startswith(('moss_rest', 'moss_catch')):
                off = [float(((f - 1) / FPS < TEAR) == n.startswith('moss_catch')) for f in fr]
                for path in ('hide_render', 'hide_viewport'):
                    _curve(bpy, o, path, -1, fr, off, 'CONSTANT')


def _curve(bpy, o, path, i, fr, v, how='LINEAR'):
    if path == 'value':
        o, path = o.id_data, o.path_from_id('value')
    if not o.animation_data:
        o.animation_data_create()
    if not o.animation_data.action:
        o.animation_data.action = bpy.data.actions.new(o.name + '_move')
    act = o.animation_data.action
    c = act.fcurve_ensure_for_datablock(o, path, index=max(i, 0)) if hasattr(act, 'fcurve_ensure_for_datablock') else act.fcurves.find(path, index=max(i, 0)) or act.fcurves.new(path, index=max(i, 0))
    c.keyframe_points.clear()
    c.keyframe_points.add(len(fr))
    c.keyframe_points.foreach_set('co', np.stack([fr, v], 1).astype('f').ravel())
    for k in c.keyframe_points:
        k.interpolation = how
    c.update()


if __name__ == '__main__' and 'bake' in sys.argv:
    bake()
