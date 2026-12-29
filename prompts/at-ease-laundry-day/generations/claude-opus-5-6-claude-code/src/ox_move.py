"""The Ox through the whole minute, 0 to 60 s. Seconds t, picture f = 1 + 60 t. Numpy only until apply() or key() is called.
  state(t)       every joint of the Ox at that moment (dict)
  grip(t)        4x4 of the spare clothespin's root (sock.clothespin, bite at z 0, tails +z): on the far rope until 39.69, in the jaws
                 until 47.50, then on the cuff, swaying with the rope (since 28 Dec. the rope lies in the middle between the boards)
  pin_open(t)    0 = shut on the bare rope .. 1 = spread wide;  pin_gap(t) the same as the number 'opened' of sock.clothespin
  jaw(t)         0..1, how far the three jaws stand open
  hand(t)        4x4 of the hand (x out of the palm, y to the thumb, z to the fingers), elbow(t), tool(t) = 4x4 of the hub of the jaws
  apply(K, t)    sets the pose;  key(K, f0, f1) one key per picture from f0 - 1 to f1 + 1, straight lines between them
  python ox_move.py bake     (numpy only, half a minute; uses ox.py and ox_fine.py for the measures)
The arm: the jaws have a path of their own in space, seven axles are solved for it once per 1/240 s. On the way there and back every axle has
its own law of time: shoulder first, hand last. The arm leaves at 33.6 s while the camera only sees the eye, else it would have to
fly at 10 m/s through the picture; what the camera sees from 36.3 on is the long braking."""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import line_move as line
FPS, HZ, T0, T1 = 60, 240, 0., 60.
V = lambda *a: np.array(a, float)
ARMJ = ['shoulder_R', 'abduct_R', 'twist_R', 'elbow_R', 'roll_R', 'wrist_R', 'yaw_R']
AX = (('y', 1), ('x', -1), ('z', 1), ('y', 1), ('z', 1), ('y', 1), ('x', 1))
FING = [f'{f}_{i}' for f in ('f1', 'f2', 'f3', 'th') for i in (1, 2, 3)]
WAIST = V(25.8, 7, 12.2)
WF = np.stack([V(0, 0, 1), V(1, 0, 0), V(0, 1, 0)], 1)               # axes of the waist joint: turning axle = Y
# ---- when --------------------------------------------------------------------------------------
GRASP0, GRASP, FREE = 39.52, 39.69, 39.84                             # jaws touch the spare pin, hold it, it is off the far rope
BITE, PART = 47.00, 47.50                                             # the pin shuts on the cuff, the jaws let go
FARX, CUFFX = -.2, -2.41
WAIT, SEEN, DOWN = 44.70, 45.84, 46.94                              # the pin stands over the finger and waits; the sock slides, it comes down; it is down
HIGH, ASIDE = .50, V(.10, .10, 0)                                     # so far over the rope and beside it: the whole tool is in the picture, .21 m from the finger
OLD = V(.01, -.0045, 0)                                               # the old bite place against the new one: only for the way home
PIN_AT, PIN_YAW, PIN_LEAN = V(-1.8, .3, 9.486), -17., 5.              # the look at the pin, 41 s
ROD_PIN, ROD_PLACE = V(-.62, -.72, -.30), V(-.62, -.55, -.55)
E_PIN, E_PLACE = V(12.5, 13., 13.), V(12.5, 12.5, 13.5)
BACK = V(-.2349, .598, .765)                                          # the way the open jaws go back from a pin on a rope
SHUT = 1.45                                                           # how far the pin stays open on rope and wool (more than 1.7: its tails touch); bake again after a change
PLAIN = False                                                         # True: without the wind on the plants


# ================================================================================================
# laws of time
# ================================================================================================
_u = np.linspace(0, 1, 2049)
_T = {}


def ease(t, t0, t1, a=3., b=3.):
    """0 to 1. a, b = softness of start and end (3 and more: no step in the acceleration)."""
    k = (a, b)
    if k not in _T:
        w = _u ** (a - 1) * (1 - _u) ** (b - 1)
        c = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
        _T[k] = c / c[-1]
    return float(np.interp(min(1., max(0., (t - t0) / (t1 - t0))), _u, _T[k]))


def law(t, t0, t1, up=.38):
    """0 to 1 with one soft acceleration (share up of the time) and one long brake."""
    k = ('law', up)
    if k not in _T:
        f = lambda q: q ** 3 * (10 - 15 * q + 6 * q * q)
        w = f(np.clip(_u / up, 0, 1)) ** .75 * f(np.clip((1 - _u) / (1 - up), 0, 1)) ** .85
        c = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
        _T[k] = c / c[-1]
    return float(np.interp(min(1., max(0., (t - t0) / (t1 - t0))), _u, _T[k]))


def ring(t, t0, f, d, up=.10):
    """A thing that swings out: starts at t0, f times a second, dies with e^-d."""
    x = t - t0
    return 0. if x <= 0 else ease(x, 0, up) * math.exp(-d * x) * math.sin(2 * math.pi * f * x)


lerp = lambda a, b, s: a + (b - a) * s


def euler(rx=0, ry=0, rz=0):
    a, b, c = np.radians([rx, ry, rz])
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cb * cc, sa * sb * cc - ca * sc, ca * sb * cc + sa * sc], [cb * sc, sa * sb * sc + ca * cc, ca * sb * sc - sa * cc], [-sb, sa * cb, ca * cb]])


unit = lambda v: v / math.sqrt(v @ v)


def mat(R, p):
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, p
    return M


# ================================================================================================
# body, head, gun: plain curves
# ================================================================================================
def tremble(t):
    """The drive: three coughs, then it catches and runs quieter and quieter. Degrees at the waist, metres up."""
    q = 0.
    for t0, a in ((29.20, .16), (29.46, .11), (29.70, .20)):
        q += a * ring(t, t0, 5.6, 6., .05)
    run = ease(t, 29.62, 29.95) * (1 - .86 * ease(t, 30.1, 31.6)) * (1 - ease(t, 31.8, 33.0))
    n = math.sin(2 * math.pi * 8.7 * t) + .6 * math.sin(2 * math.pi * 6.1 * t + 1) + .4 * math.sin(2 * math.pi * 11.3 * t + 2)
    return q + .030 * run * n, (.0035 * run) * math.sin(2 * math.pi * 8.7 * t + .7) + .05 * q


def gun(t):
    """Degrees the own gun is lifted: with the rope (line_move.tight), a soft give when it stops, a deeper one when it lands."""
    s5 = lambda a, b: float(line.s5(a, b, t))
    return .40 * (s5(30.05, 31.15) - s5(49.05, 50.10)) + .020 * ring(t, 31.02, 1.35, 3.) - .035 * ring(t, 49.98, 1.2, 2.4)


def waist(t):
    """(about Y: + = leans back over the hips, about X: - = right side sinks), degrees; and metres up."""
    q, up = tremble(t)
    lean = -.10 * (ease(t, 30.05, 31.3) - ease(t, 49.0, 50.4))                              # the raised gun pulls it forward a little
    load = ease(t, 36.0, 38.4) - ease(t, 47.9, 52.6)                                        # the reaching arm pulls its side down (not while we look into the eye)
    return q + lean - .16 * load, -.22 * load + .25 * q, up


def head(t):
    """yaw (- = to the gun and the Heron), nod (+ = down)"""
    y = -7.5 * law(t, 28.02, 29.5, .36) - .35 * ring(t, 29.15, 1.1, 2.6, .25)
    n = 2.6 * law(t, 28.10, 29.55, .36)
    y += 5.0 * law(t, 30.4, 32.3)                                     # to its own gun while that lifts
    n += .9 * law(t, 30.5, 32.2)
    n += 3.1 * law(t, 33.18, 33.80, .42) + .20 * ring(t, 33.62, 1.6, 4., .15)                 # nods to its own bore
    y += -6.3 * law(t, 34.00, 34.72, .40)                                                    # and along the rope to the finger
    n += -2.6 * law(t, 34.04, 34.74, .40)
    y += -3.2 * law(t, 36.3, 38.9)                                    # then it follows its hand
    n += 6.0 * law(t, 36.3, 38.9)
    y += -2. * law(t, 42.9, 45.0); n += .3 * law(t, 42.9, 45.0) + .7 * law(t, 45.74, 46.24, .36)                 # down to the sliding sock, after the lens
    k = 1 - law(t, 49.6, 53.4, .42)
    return y * k, n * k


def look(t):
    """The lens on its rail, -1 .. 1 (1.45 m each way); - = to the Heron."""
    q = -.60 * law(t, 27.58, 28.74, .34) - .050 * ease(t, 28.52, 28.76) * (1 - ease(t, 28.78, 28.97, 3, 2.4)) + .008 * ring(t, 28.96, 5., 9., .05)
    q += .48 * law(t, 30.2, 32.0)                                     # to its own gun (out of the picture)
    q += -.12 * law(t, 32.75, 33.7) * 0
    q += -.50 * law(t, 33.96, 34.78, .36) + .006 * ring(t, 34.76, 4.5, 9., .05)
    q += .30 * law(t, 36.6, 38.8)
    q += .07 * (law(t, 43.0, 44.8) - law(t, 45.68, 45.96, .36))        # with its pin, then quickly to the sock that starts to slide (cause of the tool's way down)
    return q * (1 - law(t, 50.0, 52.6))


def iris(t):
    q = .30 + .12 * ease(t, 28.05, 28.95) - .05 * ease(t, 30.2, 31.) - .08 * ease(t, 34.0, 34.85)
    q += .51 * ease(t, 35.17, 35.68, 2.4, 3.4)
    x = max(0., t - 59.78) / .26                                       # it snaps shut; the film ends while the blades still run
    return q - .74 * min(1., x) ** 1.7


def lamp(t):
    """The red point: one slow pulse, 57.65 up, 58.35 full, 59.48 dark."""
    return ease(t, 57.60, 58.35, 2.6, 2.6) * (1 - ease(t, 58.42, 59.50, 2.6, 2.8))


# ================================================================================================
# the hand: fingers, doors, tool
# ================================================================================================
def _finger(names, rest, pin, place):
    return {n: (r, a, b) for n, r, a, b in zip(names, rest, pin, place)}


def fingers(t, F):
    """F = rest, pin, place (12 numbers each): the palm opens on the way, one finger after the other, the tips last."""
    out = np.zeros(12)
    for i in range(12):
        f, j = divmod(i, 3)
        a = 35.35 + (.16, .08, .0, .22)[f] + .14 * j
        b = law(t, a, a + 2.55 + .12 * j, .36) + .012 * ring(t, a + 2.2, 1.2, 2.2, .3)
        c = law(t, 42.7 + .09 * f, 45.2 + .09 * f)
        d = law(t, 48.35 + (.20, .10, .0, .05)[f] + .16 * (2 - j), 52.3 + .15 * j, .40)
        q = lerp(lerp(F[0][i], F[1][i], b), F[2][i], c)
        out[i] = lerp(q, F[0][i], d) - F[0][i]
    return out


def setter(t):
    """doors (degrees), swing arm (share), four stages (metres still inside)"""
    d = ease(t, 37.61, 38.20, 2.6, 3.4) + .015 * ring(t, 38.1, 3., 6., .1) - law(t, 49.25, 49.95)
    s = law(t, 37.78, 38.52, .42) - law(t, 48.72, 49.5, .42)
    o = [law(t, 38.10 + .12 * i, 38.86 + .12 * i, .40) - law(t, 47.80 + .13 * (3 - i), 48.62 + .13 * (3 - i), .42) for i in range(4)]
    return 116 * d, s, [1 - q for q in o]


def pin_gap(t):
    """'opened' of sock.clothespin: .55 on the bare rope, squeezed open, 1 on the way, 2.05 over the cuff, 1.45 shut on it."""
    q = .55 + .85 * ease(t, GRASP - .02, FREE, 2.4, 2.6) - .40 * ease(t, 40.15, 40.75)
    q += 1.05 * ease(t, 46.28, 46.70)
    return q - (2.05 - SHUT) * ease(t, 46.945, BITE + .004, 2.6, 1.2)


def pin_open(t):
    return (pin_gap(t) - .55) / 1.5


def far(t):
    """Root of the spare clothespin on the far rope."""
    y, z = line.strand(FARX, .6, t)
    return V(FARX, float(y), float(z) - .012)


def cuff(t):
    """Root of the clothespin on the cuff."""
    y, z = line.strand(CUFFX, -.6, t)
    return V(CUFFX, float(y), float(z) - .018)                                                                      # the rope in the middle between the boards


def goal(t):
    """Where the pin in the jaws should be: root, yaw, lean, direction of the rod, elbow. Before the grasp and after the release the
    empty jaws keep the same attitude and stand off along BACK."""
    Z = V(0, 0, 1)
    a, b, c = far(float(np.clip(t, 38.2, 40.5))), PIN_AT, cuff(float(np.clip(t, 43., PART)))
    p = a + BACK * .62 * (1 - law(t, 38.30, GRASP0 - .02, .36))
    p = p + Z * .17 * ease(t, GRASP + .02, 40.28, 3, 3) * (1 - ease(t, 40.25, 41.0))                                   # off the rope, straight up first
    s = law(t, 39.90, 41.05, .44)
    p = p + (b - a) * s
    p = p + V(.0010, 0, .0024) * ring(t, 40.92, 1.5, 3.2, .2)
    s = law(t, 42.50, WAIT, .42); h = law(t, 42.90, 44.62, .42); d = law(t, SEEN, DOWN, .40)                          # over the place while the finger comes in below; down in a flat curve
    p = p + (c + Z * HIGH + ASIDE - b) * V(s, s, h) - Z * HIGH * d - ASIDE * law(t, SEEN, 46.62, .42)
    p = p + V(.0016, .0010, .0030) * ring(t, WAIT - .22, 1.3, 3.0, .25)
    p = p + (BACK * .75 + OLD) * law(t, PART + .05, 48.60, .40)
    yaw = lerp(90., PIN_YAW, law(t, 40.02, 40.98, .44)) + .8 * ring(t, 40.88, 1.7, 3.4, .15)
    yaw = lerp(yaw, 90., law(t, 42.66, 44.72, .44))
    lean = PIN_LEAN * (law(t, 40.05, 41.0) - .5 * law(t, 42.7, 44.6) - .5 * law(t, SEEN + .04, 46.66, .42))
    r = ease(t, 39.85, 41.2) - ease(t, 42.55, 44.85)
    E = lerp(E_PLACE, E_PIN, r) + V(-.10, .16, -.16) * ring(t, 38.9, .75, 1.5, .4) + V(0, .05, -.08) * lerp(ring(t, 44.45, .8, 1.6, .4), ring(t, 45.6, .8, 1.6, .4), ease(t, 46.0, PART))
    return p, yaw, lean, unit(lerp(ROD_PLACE, ROD_PIN, r)), E


# ---- the way there and back (in the chest): places of the wrist and the elbow from the rest beside the house round the raised knee;
# never nearer than 18.5 m to the shoulder, there upper arm and forearm would meet. w, e: law of time of wrist and elbow,
# turn: of the three axles of the hand (start, end, share of the acceleration)
OUT = dict(wrist=[(11.0, 23.0, 7.7), (7.6, 19.4, 12.2), (4.7, 11.0, 13.4)], elbow=[(23.6, 25.9, 10.8), (18.0, 24.4, 13.2), (12.4, 18.8, 13.9)],
           w=(33.60, 39.20, .28), e=(33.60, 38.95, .28), turn=((34.3, 38.5, .42), (34.0, 38.8, .30), (34.4, 39.1, .40)))
HOME = dict(wrist=[(2.9, 6.0, 12.2), (5.8, 12.4, 13.0), (7.5, 18.9, 12.2), (10.8, 22.9, 7.6)], elbow=[(11.5, 15.5, 13.8), (16.5, 22.4, 14.0), (22.6, 25.8, 11.6)],
            w=(47.72, 54.6, .26), e=(47.60, 54.3, .26), turn=((49.6, 53.6, .40), (50.3, 54.4, .40), (49.8, 54.2, .40)))
BUSY = 29.1, 55.0                                                     # outside of this the arm rests and the body does not move


# ================================================================================================
# chains
# ================================================================================================
def body(t):
    """4x4 of everything above the waist."""
    y, x, up = waist(t)
    R = WF @ euler(0, x, y) @ WF.T
    return mat(R, WAIST - R @ WAIST + V(0, 0, up))


def chain(a, C):
    """[(axle, point, frame)] of the seven joints in the chest at rest."""
    R, P, out = np.stack([V(-1, 0, 0), V(0, 1, 0), V(0, 0, -1)], 1), C['SH'].copy(), []
    for i, (c, s) in enumerate(AX):
        if i in (3, 5):
            P = P + R[:, 2] * C['L'][int(i == 5)]
        axle = R[:, 'xyz'.index(c)] * s
        t = a[i] * s
        R = R @ euler(*(t if q == c else 0 for q in 'xyz'))
        out.append((axle, P, R))
    return out


def solve(W, T, elbow, a, C):
    """The seven angles for wrist W and hand frame T, elbow as near to 'elbow' as the arm allows (same weights as ox.solve)."""
    for _ in range(40):
        c = chain(a, C)
        A = np.array([q[0] for q in c])
        r = np.radians(1.)
        dR = T @ c[6][2].T
        w = .5 * V(dR[2, 1] - dR[1, 2], dR[0, 2] - dR[2, 0], dR[1, 0] - dR[0, 1])
        e = np.concatenate([(W - c[6][1]) * 10, w * 42.4, (elbow - c[3][1]) * .02, -a * 2e-4])
        J = np.zeros((16, 7))
        for i in range(7):
            J[:3, i] = np.cross(A[i], c[6][1] - c[i][1]) * r * 10
            J[3:6, i] = A[i] * r * 42.4
            if i < 3:
                J[6:9, i] = np.cross(A[i], c[3][1] - c[i][1]) * r * .02
        J[9:] = np.eye(7) * 2e-4
        d = np.linalg.solve(J.T @ J + 1e-9 * np.eye(7), J.T @ e)
        d *= min(1., 12 / max(1e-9, np.abs(d).max()))
        a = a + d
        if np.abs(d).max() < 1e-7:
            break
    c = chain(a, C)
    return a, float(np.linalg.norm(c[6][1] - W)), float(np.linalg.norm(c[6][2] - T))


def solve4(W, elbow, a, C):
    """Shoulder and elbow for wrist W, the elbow as near as possible to 'elbow'; the hand's axles stay."""
    for _ in range(40):
        c = chain(a, C); r = np.radians(1.)
        e = np.concatenate([(W - c[6][1]) * 10, (elbow - c[3][1]) * .3])
        J = np.zeros((6, 4))
        for i in range(4):
            J[:3, i] = np.cross(c[i][0], c[6][1] - c[i][1]) * r * 10
            if i < 3:
                J[3:, i] = np.cross(c[i][0], c[3][1] - c[i][1]) * r * .3
        d = np.linalg.solve(J.T @ J + 1e-9 * np.eye(4), J.T @ e)
        d *= min(1., 12 / max(1e-9, np.abs(d).max()))
        a = a + np.r_[d, 0, 0, 0]
        if np.abs(d).max() < 1e-6:
            break
    return a, float(np.linalg.norm(chain(a, C)[6][1] - W))


def aim(g, C):
    """Hand frame, wrist and hub for a goal() -> (W, H, J)"""
    p, yaw, lean, rod, _ = g
    P = euler(0, 0, yaw) @ euler(0, lean, 0)
    J = P @ C['PR'].T
    grab = p - J @ C['PO']
    knee = grab - J[:, 2] * (C['HUB'] + C['GRAB'] - C['KNEE'])
    e = V(-.25, .15, 1.); e = unit(e - rod * (rod @ e))
    s, c = C['DIR'][0], C['DIR'][2]
    h, n = c * rod + s * e, s * rod - c * e
    H = np.stack([n, np.cross(h, n), h], 1)
    return knee - H @ (C['BASE'] + C['DIR'] * C['KNEE']), H, J


CH = ['a%d' % i for i in range(7)] + ['r', 'b', 's'] + FING + ['door', 'swing', 'o1', 'o2', 'o3', 'o4', 'j1', 'j2', 'j3', 'yaw', 'nod', 'look', 'iris', 'lamp', 'gun', 'wy', 'wx', 'up']


def bake(path=os.path.join(HERE, 'ox_move.npz'), hz=HZ):
    try:
        import bpy                                                     # noqa: the measures come from the model scripts, nothing of Blender is used
    except ImportError:
        from unittest.mock import MagicMock
        for m in ('bpy', 'mathutils', 'bmesh', 'mathutils.geometry'):
            sys.modules[m] = MagicMock()
    import ox, ox_fine
    C = dict(SH=ox.SH_R, L=V(ox.L1, ox.L2), REST=ox.A_REST, BASE=ox.BASE, DIR=ox.JAW_DIR, HUB=ox.HUB, GRAB=ox.GRAB, KNEE=ox.KNEE, PR=ox.PIN['pin'][0], PO=ox.PIN['pin'][1], OUT=ox.OUT_ANGLE, STEP=ox_fine.STEP)
    F = [np.array([ox.FINGERS[n][f][i] * (-1 if f == 'thumb' and i == 0 else 1) for f in ('f1', 'f2', 'f3', 'thumb') for i in range(3)], float) for n in ('rest', 'pin', 'place')]
    gaps = np.linspace(.4, 2.2, 37)
    n = J_ = ox.PIN
    G = []
    for g in gaps:                                                     # how far every jaw stands when it holds the pin squeezed that far
        q = ox.pin_points(g) @ C['PR'].T + C['PO'] + V(0, 0, C['GRAB'])
        G.append(ox.close_on(q))
    G = np.array(G)
    C.update(gaps=gaps, G=G)
    ts = np.arange(int(round((T1 - T0) * hz)) + 1) / hz + T0
    Q = np.zeros((len(ts), len(CH)))
    A = np.tile(C['REST'], (len(ts), 1)); S = np.zeros((len(ts), 3)); worst = [0., 0.]
    import curve
    c0 = chain(C['REST'], C); W0, E0, H0 = c0[6][1], c0[3][1], c0[6][2]
    class Way:
        """Places joined by a soft line, asked for by its length 0..1"""
        def __init__(s, P):
            P = np.array(P, float); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .7)]
            c = curve.Curve(q, P); s.P = c(np.linspace(0, q[-1], 1500)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))]; s.L, s.l = l[-1], l / l[-1]
        def __call__(s, k): return np.array([np.interp(k, s.l, s.P[:, j]) for j in range(3)])
    def full(t, a):
        """The seven angles that bring the jaws to goal(t), and what the small wrist has to do."""
        g = goal(t); B = body(t); W, H, J = aim(g, C)
        a, e0, e1 = solve(B[:3, :3].T @ (W - B[:3, 3]), B[:3, :3].T @ H, B[:3, :3].T @ (g[4] - B[:3, 3]), a, C)
        M = (H @ euler(0, C['OUT'], 0)).T @ J
        return a, np.degrees([math.atan2(M[1, 2], M[0, 2]), math.acos(np.clip(M[2, 2], -1, 1)), math.atan2(M[2, 1], -M[2, 0])]), max(e0, e1)
    f1, f2 = (chain(full(t, ox.A_PIN.copy())[0], C) for t in (38.2, 49.2))
    way = [Way([W0] + OUT['wrist'] + [f1[6][1]]), Way([E0] + OUT['elbow'] + [f1[3][1]]), Way([f2[6][1]] + HOME['wrist'] + [W0]), Way([f2[3][1]] + HOME['elbow'] + [E0])]
    print('length of the ways', [round(float(w.L), 1) for w in way])
    i0, i1, im = (int(np.searchsorted(ts, x)) for x in (*BUSY, 41.5))
    TILT = np.zeros(3)
    q = chain(C['REST'], C); dR = body(33.60)[:3, :3].T
    TILT = np.linalg.solve(np.stack([q[j][0] for j in (4, 5, 6)], 1), np.degrees(.5 * V(dR[2, 1] - dR[1, 2], dR[0, 2] - dR[2, 0], dR[1, 0] - dR[0, 1])))
    for run in (range(im, i1), range(im - 1, i0, -1)):
        a, last = ox.A_PIN.copy(), V(*ox.PIN['wrist']); x = None
        for i in run:
            t = ts[i]; a, w, e = full(t, a)
            w[[0, 2]] += 360 * np.round((last - w)[[0, 2]] / 360); last = S[i] = w
            c = chain(a, C); B = body(t); wt, et = B[:3, :3].T @ (W0 - B[:3, 3]) - W0, 0.             # the resting hand stays on the ground while the body trembles
            if t < 43:
                k, ke, m = law(t, *OUT['w']), law(t, *OUT['e']), np.array([law(t, *q) for q in OUT['turn']])
                W = way[0](k) + (c[6][1] - f1[6][1]) * ease(k, .1, .85) + wt * (1 - ease(k, 0, .5)); E = way[1](ke) + (c[3][1] - f1[3][1]) * ease(ke, .1, .85)
            else:
                k, ke, m = law(t, *HOME['w']), law(t, *HOME['e']), 1 - np.array([law(t, *q) for q in HOME['turn']])
                W = lerp(c[6][1], f2[6][1], ease(k, 0, .3)) + way[2](k) - f2[6][1] + wt * k ** 2; E = lerp(c[3][1], f2[3][1], ease(ke, 0, .3)) + way[3](ke) - f2[3][1]
            x = a.copy() if x is None else x
            x[4:] = C['REST'][4:] + (a[4:] - C['REST'][4:]) * m
            x, e4 = solve4(W, E, x, C)
            if BUSY[0] < t < 34.3:                                      # and does not tilt with it
                q = chain(x, C) if t < 33.60 else None
                if q:
                    dR = B[:3, :3].T @ H0 @ q[6][2].T
                    tilt = np.linalg.solve(np.stack([q[j][0] for j in (4, 5, 6)], 1), np.degrees(.5 * V(dR[2, 1] - dR[1, 2], dR[0, 2] - dR[2, 0], dR[1, 0] - dR[0, 1])))
                    x[4:] += tilt
                else:
                    x[4:] += TILT * (1 - ease(t, 33.60, 34.3))
            worst = [max(worst[0], e), max(worst[1], e4)]
            A[i] = x
        print('ends at rest within', np.abs(x - C['REST']).max().round(4), 'degrees')
    lo, hi = A.min(0), A.max(0)
    print('angles of the arm: smallest', lo.round(0).tolist(), 'largest', hi.round(0).tolist(), 'rest', C['REST'].round(0).tolist())
    for i, t in enumerate(ts):
        Q[i, :7] = A[i] - C['REST']
        d, s, o = setter(t)
        k = law(t, 38.45, 39.35) - law(t, 47.95, 48.72, .45)
        Q[i, 7:10] = S[i] * k
        Q[i, 10:22] = fingers(t, F)
        hold = np.array([np.interp(pin_gap(t), gaps, G[:, k_]) for k_ in range(3)])
        op = law(t, 38.80, 39.35)
        j = hold if GRASP <= t <= PART else lerp(np.ones(3) * op, hold, ease(t, GRASP0, GRASP, 2.6, 2.2)) if t < GRASP else lerp(hold + .14 * ease(t, PART, 47.62, 2.4, 3) + .22 * ease(t, 47.70, 47.95), np.zeros(3), law(t, 48.0, 48.7))
        y = waist(t)
        Q[i, 22:] = [d, s, *o, *j, *head(t), look(t), iris(t), lamp(t), gun(t) - y[0], y[0], y[1], y[2]]
    np.savez_compressed(path, t=ts, Q=Q, **{'C_' + k: np.asarray(v, float) for k, v in C.items()})
    _D.clear()
    print('BAKED', len(ts), 'times; worst rest of the solver', worst, '; small wrist at grasp, look, place', [np.round(S[int(np.searchsorted(ts, x))]).tolist() for x in (39.6, 41.5, 46.9)])
    return A, S, ts


_D = {}


def _data():
    if not _D:
        z = np.load(os.path.join(HERE, 'ox_move.npz'))
        _D.update({k: z[k] for k in z.files})
        _D['C'] = {k[2:]: (float(v) if v.ndim == 0 else v) for k, v in _D.items() if k.startswith('C_')}
    return _D


def _at(Q, t):
    x = min(max((t - T0) * HZ, 0.), len(Q) - 1.)
    i = min(int(x), len(Q) - 2)
    u = x - i
    p0, p1, p2, p3 = Q[max(i - 1, 0)], Q[i], Q[i + 1], Q[min(i + 2, len(Q) - 1)]
    return p1 + .5 * u * (p2 - p0 + u * (2 * p0 - 5 * p1 + 4 * p2 - p3 + u * (3 * (p1 - p2) + p3 - p0)))


def state(t):
    return dict(zip(CH, _at(_data()['Q'], t).tolist()))


def arm(t):
    """World 4x4 of the seven joints' frames, elbow at [3], hand at [6]."""
    D = _data(); q = _at(D['Q'], t); B = body(t)
    return [B @ mat(R, P) for _, P, R in chain(D['C_REST'] + q[:7], D['C'])]


def hand(t):
    return arm(t)[6]


def elbow(t):
    return arm(t)[3][:3, 3]


def tool(t):
    """Hub of the jaws (their axis = z). Right for any state of the telescope."""
    D = _data(); C = D['C']; s = state(t)
    H = hand(t) @ mat(np.eye(3), C['BASE']) @ mat(euler(0, C['OUT'] * s['swing'], 0), V(0, 0, 0))
    H = H @ mat(np.eye(3), V(0, 0, -C['STEP'] * (s['o1'] + s['o2'] + s['o3'] + s['o4'])))
    return H @ mat(euler(0, 0, s['r']), V(0, 0, 0)) @ mat(euler(0, s['b'], 0), V(0, 0, C['KNEE'])) @ mat(euler(0, 0, s['s']), V(0, 0, 0)) @ mat(np.eye(3), V(0, 0, C['HUB'] - C['KNEE']))


def grip(t):
    if t < GRASP:
        return mat(euler(0, 0, 90), far(t))
    if t > PART:
        return mat(euler(0, 0, 90), cuff(t))
    C = _data()['C']
    return tool(t) @ mat(C['PR'], C['PO'] + V(0, 0, C['GRAB']))


def jaw(t):
    s = state(t)
    return (s['j1'] + s['j2'] + s['j3']) / 3


# ================================================================================================
# Blender side
# ================================================================================================
def _channels(K, t):
    """(object, path, values) of everything that moves."""
    import bpy
    s, r, J, C = state(t), math.radians, K.joints, _data()['C']
    turn = lambda n, z, x=0., y=0.: (J[n], 'rotation_euler', (r(x), r(y), r(z)))
    slide = lambda n, z: (J[n], 'location', (0., 0., z))
    O = [turn(n, s[f'a{i}']) for i, n in enumerate(ARMJ)] + [turn(n, s[n]) for n in FING]
    O += [turn('door_a', s['door']), turn('door_b', -s['door']), turn('set_1', C['OUT'] * s['swing'])]
    O += [slide(f'set_{i + 2}', -C['STEP'] * s[f'o{i + 1}']) for i in range(4)]
    O += [turn('set_roll', s['r']), turn('set_wrist', s['b']), turn('set_spin', s['s'])]
    for k in (1, 2, 3):
        q = min(1., max(0., s[f'j{k}']))
        O += [turn(f'jaw_{k}', 24 * q), turn(f'jawtip_{k}', -5 * q)]
    O += [turn('headyaw', s['yaw']), turn('headnod', s['nod']), slide('look', 1.45 * min(1., max(-1., s['look']))), turn('elbow_L', s['gun'])]
    a = 2 * math.degrees(math.asin((.262 - (.035 + .227 * min(1., max(0., s['iris'])))) / .624))
    O += [turn(f'iris_{i}', a) for i in range(1, 12)]
    O += [turn('waist', s['wy'], 0., s['wx']), (J['waist'], 'location', (s['up'], 0., 0.))]
    if not PLAIN:
        O.append((plants(K), 'location', (t, breeze(t), 0.)))
    O.append((bladelight(K).data, 'energy', (bladeglow(t),)))
    O.append((bpy.data.materials['ox_lamp'].node_tree.nodes['strength'].outputs[0], 'default_value', (s['lamp'],)))
    return O


def breeze(t):
    """Wind on the Ox's plants, 0 .. 1: the weather of the clothes line, it arrives here last."""
    return max(0., float(line._gust(t - .9)))


def plants(K):
    """The ivy hangs down however the arm stands and sways with the wind; grass and saplings bend, leaves flutter. Works on the finished
    ox.blend: adds a node modifier to the plants and an empty that carries time and wind (OX_wind: x = seconds, y = strength)."""
    import bpy
    w = bpy.data.objects.get('OX_wind')
    if w:
        return w
    w = bpy.data.objects.new('OX_wind', None); K.col.objects.link(w); w.hide_render = True
    Z = np.load(os.path.join(HERE, 'ox_move_ivy.npz'))

    def tree(name, strand):
        g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        N, L = g.nodes, g.links

        def node(ty, *inp, out=0, **kw):
            q = N.new(ty)
            for k, v in kw.items(): setattr(q, k, v)
            ins = [i for i in q.inputs if i.enabled]
            for i, v in zip(ins, inp):
                if v is None: continue
                if hasattr(v, 'is_output'): L.new(v, i)
                else: i.default_value = v
            return [o for o in q.outputs if o.enabled][out]
        m = lambda op, *a: node('ShaderNodeMath', *a, operation=op)
        v = lambda op, *a, out=0: node('ShaderNodeVectorMath', *a, operation=op, out=out)
        add, mul = lambda a, b: m('ADD', a, b), lambda a, b: m('MULTIPLY', a, b)
        attr = lambda n, ty: node('GeometryNodeInputNamedAttribute', n, data_type=ty)
        scale = lambda a, k: (lambda q: q)(node('ShaderNodeVectorMath', a, k, operation='SCALE'))
        sin = lambda a: m('SINE', a)
        gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
        R = node('GeometryNodeObjectInfo', node('GeometryNodeSelfObject'), out=2)
        back = node('FunctionNodeInvertRotation', R)
        o = N.new('GeometryNodeObjectInfo'); o.inputs['Object'].default_value = w
        x = N.new('ShaderNodeSeparateXYZ'); L.new(o.outputs['Location'], x.inputs[0]); T, G = x.outputs[0], x.outputs[1]
        P = node('GeometryNodeInputPosition')
        down = node('FunctionNodeRotateVector', (.24, -.97, 0.), back); side = node('FunctionNodeRotateVector', (.97, .24, 0.), back); axis = node('FunctionNodeRotateVector', (.97, .24, 0.), back)
        geo = gi.outputs[0]
        if strand:
            A, S, PH, F = attr('iv_a', 'FLOAT_VECTOR'), attr('iv_s', 'FLOAT'), attr('iv_p', 'FLOAT'), attr('iv_f', 'FLOAT')
            q = N.new('FunctionNodeRotationToAxisAngle'); L.new(back, q.inputs[0])
            Q = node('FunctionNodeAxisAngleToRotation', q.outputs[0], mul(q.outputs[1], F))
            d = scale(node('FunctionNodeRotateVector', v('SUBTRACT', P, A), Q), node('ShaderNodeMix', node('ShaderNodeMapRange', q.outputs[1], .35, .9, 0., 1., interpolation_type='SMOOTHSTEP'), 1., attr('iv_c', 'FLOAT')))
            k = mul(m('DIVIDE', m('POWER', S, 1.3), add(mul(S, .30), 1.)), G)
            wave = lambda f, c, l, a: mul(sin(add(add(mul(T, f), mul(PH, c)), mul(S, l))), a)
            along = mul(k, add(add(wave(2.3, 1., -.8, .13), wave(4.1, 2.3, -1.5, .055)), .10)); across = mul(k, add(wave(1.9, 1.7, -.7, .075), wave(5.2, .6, -1.9, .03)))
            pos = v('ADD', v('ADD', A, d), v('ADD', scale(down, along), scale(side, across)))
        else:
            S, PH = 0., v('DOT_PRODUCT', P, (1.7, 2.3, .9), out=0)
            Q = None
        r = node('FunctionNodeEulerToRotation', attr('rot', 'FLOAT_VECTOR'))
        if Q: r = node('FunctionNodeRotateRotation', r, Q)
        flut = mul(G, add(add(mul(sin(add(mul(T, 6.7), mul(PH, 5.))), .10 if strand else .05), mul(sin(add(mul(T, 2.6), PH)), .06 if strand else .07)), .0 if strand else .09))
        r = node('FunctionNodeRotateRotation', r, node('FunctionNodeAxisAngleToRotation', axis, flut))
        if strand != 'stem':
            q = N.new('GeometryNodeStoreNamedAttribute'); q.data_type, q.domain = 'FLOAT_VECTOR', 'POINT'; q.inputs['Name'].default_value = 'rot'
            L.new(geo, q.inputs[0]); L.new(node('FunctionNodeRotationToEuler', r), next(i for i in q.inputs if i.enabled and i.name == 'Value')); geo = q.outputs[0]
        if strand:
            q = N.new('GeometryNodeSetPosition'); L.new(geo, q.inputs[0]); L.new(pos, q.inputs['Position']); geo = q.outputs[0]
        L.new(geo, go.inputs[0])
        return g
    TR = {k: tree('OX_sway_' + (k or 'grass'), k) for k in ('stem', 'leaf', '')}
    for o in K.col.all_objects:
        if not o.name.startswith('OX_g_') or o.name.startswith('OX_g_moss'):
            continue
        k = 'stem' if '_vines_' in o.name else 'leaf' if '_ivy_' in o.name else ''
        if k:
            q = Z[o.name]
            for n, ty, d in (('iv_a', 'FLOAT_VECTOR', q[:, :3]), ('iv_s', 'FLOAT', q[:, 3]), ('iv_p', 'FLOAT', q[:, 4]), ('iv_f', 'FLOAT', q[:, 5]), ('iv_c', 'FLOAT', q[:, 6])):
                a = o.data.attributes.new(n, ty, 'POINT'); a.data.foreach_set('vector' if ty == 'FLOAT_VECTOR' else 'value', np.ascontiguousarray(d, 'f').ravel())
        md = o.modifiers.new('sway', 'NODES'); md.node_group = TR[k]
        if len(o.modifiers) > 1: o.modifiers.move(len(o.modifiers) - 1, 0)
    return w


def bladelight(K):
    """A small light in the lens tube that only the iris blades receive: behind the mirroring glass they are else black on black and nobody
    sees the iris open (35.17) or snap shut (59.78). Off from 37.4 to 59.76, so the approved picture of 58 s stays as it is."""
    import bpy
    from mathutils import Matrix
    o = bpy.data.objects.get('OX_bladelight')
    if o:
        return o
    l = bpy.data.lights.new('OX_bladelight', 'AREA'); l.shape, l.size, l.color, l.energy = 'DISK', .60, (1., .95, .88), 0.
    o = bpy.data.objects.new('OX_bladelight', l); K.col.objects.link(o)
    o.visible_camera = o.visible_transmission = False
    C = bpy.data.collections.new('OX_BLADES')
    for i in range(1, 12):
        for q in K.joints[f'iris_{i}'].children:
            if q.type == 'MESH': C.objects.link(q)
    o.light_linking.receiver_collection = o.light_linking.blocker_collection = C                                # nothing but the blades takes this light or stops it (the glasses in front would)
    B = np.mean([np.array(K.joints[f'iris_{i}'].matrix_world)[:3, 3] for i in range(1, 12)], axis=0)              # middle of the ring of pins
    A = np.array(K.joints['glass'].matrix_world); n = A[:3, 2]                                                  # the axis of the tube, into the head
    up = V(0, 0, 1.) - n * n[2]; up /= np.linalg.norm(up); side = np.cross(up, n)
    at = B - n * .30 + up * .02 - side * .06
    z = unit(at - (B - up * .05)); x = unit(np.cross(V(0, 0, 1.), z)); M = mat(np.stack([x, np.cross(z, x), z], 1), at)
    o.parent = K.joints['glass']; o.matrix_parent_inverse = K.joints['glass'].matrix_world.inverted(); o.matrix_basis = Matrix(M.tolist())
    return o


def bladeglow(t):
    """Watts of that light."""
    return SHOW[0] * ease(t, 26.6, 27.4) * (1 - ease(t, 36.6, 37.4)) + SHOW[1] * ease(t, 59.76, 59.86)


SHOW = float(os.environ.get('BLADE', 1.2)), 4.                                  # 8 W was right for the stormy day; at night the blades stood in the glass as a pale disc


def noglare():
    """Takes the wide storm lamp LAND_gap off the Ox's lens glass, there it stands as a white disc right over the pupil (33 to 37). Everything
    else keeps its light and shine. Safe to call again; call it after anything that gives LAND_gap a new receiver collection."""
    import bpy
    G = [o for o in bpy.data.objects if o.name.startswith('OX_') and o.type == 'MESH' and any(m.material and m.material.name == 'ox_glass' for m in o.material_slots)]
    for A in bpy.data.objects:
        if A.type != 'LIGHT' or not A.name.startswith('LAND_gap'):
            continue
        C = A.light_linking.receiver_collection
        if C and not any(q.light_linking.link_state == 'EXCLUDE' for q in (*C.collection_objects, *C.collection_children)):
            continue                                                                        # a lamp for a few chosen things: the glass is not one of them
        if not C:
            C = A.light_linking.receiver_collection = bpy.data.collections.new('NOT_OX_GLASS')
        for o in G:
            if o.name not in C.objects: C.objects.link(o)
        for q, o in zip(C.collection_objects, C.objects):
            if o in G: q.light_linking.link_state = 'EXCLUDE'
    return G


def apply(K, t):
    import bpy
    for o, path, v in _channels(K, t):
        setattr(o, path, v if len(v) > 1 else v[0])
    bpy.context.view_layer.update()


def key(K, f0=1, f1=3600):
    """One key per picture from f0 - 1 to f1 + 1, straight lines between them."""
    import bpy
    noglare()
    fr = np.arange(f0 - 1, f1 + 2)
    tab = [_channels(K, (f - 1) / FPS) for f in fr]
    for k, (o, path, v0) in enumerate(tab[0]):
        Q = np.array([q[k][2] for q in tab])
        for i in range(Q.shape[1]):
            if Q.shape[1] > 1 and not np.ptp(Q[:, i]) and abs(Q[0, i]) < 1e-12:
                w = list(getattr(o, path)); w[i] = 0.; setattr(o, path, w)
                continue
            _curve(bpy, o, path, i, fr, Q[:, i])


def _curve(bpy, o, path, i, fr, v):
    if path == 'default_value':
        o, path = o.id_data, o.path_from_id('default_value')
        i = 0
    if not o.animation_data:
        o.animation_data_create()
    if not o.animation_data.action:
        o.animation_data.action = bpy.data.actions.new(o.name + '_move')
    act = o.animation_data.action
    c = act.fcurve_ensure_for_datablock(o, path, index=i)
    c.keyframe_points.clear()
    c.keyframe_points.add(len(fr))
    c.keyframe_points.foreach_set('co', np.stack([fr, v], 1).astype('f').ravel())
    for q in c.keyframe_points:
        q.interpolation = 'LINEAR'
    c.update()


if __name__ == '__main__' and 'bake' in sys.argv:
    bake()
