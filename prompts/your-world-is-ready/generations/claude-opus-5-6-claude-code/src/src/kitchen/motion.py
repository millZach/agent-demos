"""What moves in the kitchen, as plain numbers of the second t. No Blender in here: every curve can be printed and drawn before a picture is made.
Each movement copies something real; which one is written beside it."""
import math

import numpy as np

A = np.array
LIDSHUT = 8.25
NOTICE = 8.93                                                          # the light comes in at 8.9: about 50 ms later the pupils and ears are there, then the head


def ease(t, a, b):
    """from 0 to 1, speed and acceleration zero at both ends"""
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * x * (x * (x * 6 - 15) + 10)


def keys(t, K):
    """numbers at given seconds, smooth in between, never beyond the neighbours: still means still"""
    T = [k[0] for k in K]
    i = int(np.clip(np.searchsorted(T, t, "right") - 1, 0, len(K) - 2))
    e = ease(t, T[i], T[i + 1])
    return A(K[i][1], float) * (1 - e) + A(K[i + 1][1], float) * e


def ring(t, t0, f, damp):
    """a push at t0 and how it dies away: 0 before, largest a quarter of a swing later"""
    x = t - t0
    return 0.0 if x <= 0 else math.exp(-damp * x) * math.sin(2 * math.pi * f * x)


# ---------------------------------------------------------------- breath: a watching cat breathes 25 to 30 times a minute, holds it before the jump, pants a little after it
_T = np.arange(3.0, 15.5, 1 / 240)
_rate = np.interp(_T, [3.0, 8.9, 9.1, 9.5, 10.2, 10.5, 12.0, 14.0, 15.5], [.47, .50, .30, .12, .8, 1.25, 1.0, .72, .60])
_size = np.interp(_T, [3.0, 8.9, 9.15, 9.55, 10.15, 10.5, 12.5, 15.5], [1.0, 1.0, .45, .10, .3, 1.5, 1.25, 1.0])
_ph = np.cumsum(_rate) / 240


def breath(t):
    """-1 empty .. 1 full: in is quicker than out, a short rest at the end"""
    p = np.interp(t, _T, _ph) % 1.0
    v = ease(p, 0, .38) - ease(p, .42, .90)
    return float((2 * v - 1) * np.interp(t, _T, _size))


# ---------------------------------------------------------------- the light on the wall
def dot(t):
    """place of the bright dot in the room (plane of the window wall), None before it comes and after the kitchen has become a clip"""
    from common import film, post
    p = post.pointer("moth", t)
    if p is None:
        return None
    w = film.LAPTOP["moth"]["clip"] / film.OVER
    x, y = p[0] / w + .5, p[1] / (w * 9 / 16) + .5
    pos, look, lens = film.cam("kitchen", t)
    pos, look = A(pos, float), A(look, float)
    f = look - pos
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1])
    r /= np.linalg.norm(r)
    d = f + r * (x - .5) * 36 / lens + np.cross(r, f) * (y - .5) * 36 * 9 / 16 / lens
    return pos + d * ((.44 - pos[1]) / d[1])


# ---------------------------------------------------------------- the pot
KICK = 9.69
PLACE = A([.834, .456, .930])
G = 9.81
_d = A([.10, -.995, 0])
_d = _d / np.linalg.norm(_d)
RIM, FOOT, HIGH = .0640, .040, .126                                     # radius of the pot above and below, its height
FLOOR = 0.0


TIP, WAY = 2.75, .30                                                   # rad/s, m/s: found with local/fall.py, it has to pass between sill, table and the chair with the washing


def _lean(k):
    """how far the pot leans and how far it has gone along the kick: hit by a foot it starts almost at once"""
    return TIP * (k - .022 * (1 - math.exp(-k / .022))) + .9 * max(k - .12, 0) ** 2, WAY * (k + .055 * (1 - math.exp(-k / .03)))


def _rim(a, s):
    """points of the outline (along the kick, up) measured from the place where the pot stood"""
    c, q = math.cos(a), math.sin(a)
    return [(FOOT + s + (x - FOOT) * c + y * q, -(x - FOOT) * q + y * c) for x, y in ((-FOOT, 0), (FOOT, 0), (RIM, HIGH), (-RIM, HIGH), (0, HIGH), (.055, .09), (-.055, .09))]


_EDGE = (PLACE[1] - .372) / abs(_d[1])                                  # so far along the kick the sill ends
_pk = np.arange(0, 1.2, 1 / 960)
_need = A([max([-z for x, z in _rim(*_lean(k)) if x < _EDGE] + [-9.0]) for k in _pk])      # so high it has to be so that nothing of it is inside the wood
_need[0] = 0


def _drop():
    for i in range(40, 400):                                           # it falls freely from the first moment in which that leads past the wood
        x = np.maximum(_pk - _pk[i], 0)
        v = (_need[i] - _need[i - 4]) * 240
        z = _need[i] + v * x - .5 * G * x * x
        if (z[i:] >= _need[i:] - .0015).all():
            return i, v
    raise ValueError("the pot never leaves the sill")


_di, _dv = _drop()


def pot(t):
    """lean (radians round the horizontal axis across the kick), way along the kick, height, while the pot is whole: tips over the edge of its foot, slides over the edge of the sill, falls"""
    k = max(0.0, t - KICK)
    a, s = _lean(k)
    x = k - _pk[_di]
    z = float(np.interp(k, _pk, _need)) if x < 0 else float(_need[_di] + _dv * x - .5 * G * x * x)
    return a, s, z


def _low(t):
    a, s, z = pot(t)
    return PLACE[2] + z + min(q for _, q in _rim(a, s))


_k = np.arange(KICK, KICK + 1.2, 1 / 960)
CRASH = float(_k[np.argmax(A([_low(x) for x in _k]) < FLOOR)])         # the second in which the pot reaches the floor
HEARD = CRASH + .055                                                   # a startled cat answers after about 50 ms


# ---------------------------------------------------------------- the cat's head, ears, eyes, tail
# where the head goes before the light is there (second, up, left, tilt, as the difference to the pose of the stills): a cat looks in small quick steps and stays in between, she never glides.
# First drops that run down the glass, at 8.25 the lid claps shut: she looks round at the woman, then back to the window
STEPS = [(3.0, 0, 0, 0), (4.1, 4, -5, 0), (4.9, -3, 2, 0), (5.7, 2, -3, 0), (6.5, -4, 1, 0), (7.02, 4, -5, -2), (7.27, -2, 3, 0), (7.46, 5, -6, -3), (7.61, -4, -3, 0), (7.78, 0, 0, 0), (7.99, -6, -5, -3), (8.08, -12, -6, -3), (8.18, -8, -2, 0),
         (8.32, -12, 21, 5), (8.47, -15, 30, 8), (8.69, -4, 7, 0), (8.80, 2, -4, 0)]
LOOKS = [NOTICE + .01, 9.03, 9.12, 9.21, 9.30, 9.385]                   # then she takes aim at the light again and again, about ten times a second
TILT = [0, 4, -3, 5, -2, 0]


def _want():
    """head turned towards its target in steps, with the speed of a head that is thrown round by muscles (60 to 70 ms for a step)"""
    n = len(_T)
    S = np.zeros((3, n))
    for i, t in enumerate(_T):
        if t < LOOKS[0]:
            S[:, i] = next(k[1:] for k in reversed(STEPS) if k[0] <= t)
        elif t < 9.46:
            k = max(j for j, x in enumerate(LOOKS) if x <= t)
            q = dot(LOOKS[k] + .06)                                    # to where it will be
            f, z = .515 - q[0] - .116, q[2] - .930 - .150
            S[:, i] = (np.clip(.85 * (math.degrees(math.atan2(z, max(f, .05))) - 38), -20, 6), np.interp(LOOKS[k], [8.93, 9.12, 9.385], [-10, -6, 0]), TILT[k])
    out = []
    for s in S:                                                        # critically damped follower: 19 ms
        x = v = 0.0
        o = np.zeros(n)
        w = 1 / .019
        for i in range(n):
            for _ in range(4):
                v += (w * w * (s[i] - x) - 2 * w * v) / 960
                x += v / 960
            o[i] = x
        out.append(o)
    return out


_head = []


def head(t):
    """(pitch, yaw, roll) to add to the pose, and how much of the yaw the neck takes"""
    if not _head:
        _head.extend(_want())
    h = A([float(np.interp(t, _T, q)) for q in _head])
    # after the landing (pose: looking up, pitch 46, yaw 4): where is it? then the crash behind her: she ducks and whips round, stays, looks at the woman, looks up again
    c = HEARD
    k = keys(t, [(10.20, (0, 0, 0)), (c, (4, -6, 0)), (c + .06, (-22, 6, 0)), (c + .27, (-66, 92, -10)), (c + .55, (-72, 88, -12)), (c + .95, (-72, 90, -12)), (c + 1.20, (-77, 95, -9)),
                 (c + 1.62, (-75, 93, -9)), (c + 1.98, (-38, 58, 0)), (c + 2.75, (-37, 60, 2)), (c + 3.10, (-12, 6, 0)), (c + 3.60, (-9, 2, 3)), (c + 3.95, (-16, -5, 0)), (15.5, (-15, -4, 0))])
    p, y, r = h + k
    if t < 9.0 or t > c + .5:                                          # never quite still
        g = (1 - ease(t, 8.8, 9.0)) if t < 9.5 else ease(t, c + .5, c + 1.0)
        p += g * (.7 * math.sin(t * 1.31 + .4) + .4 * math.sin(t * 2.93))
        y += g * (.8 * math.sin(t * .97 + 1.1) + .4 * math.sin(t * 2.31 + 2))
    return p, y, r


def ears(t, s):
    """(turn, fold) in degrees for the left (s = 1) and right ear: 0 = forward and up as in the stills. turn: opening goes outwards and back; fold: lies down backwards"""
    c = HEARD
    if s > 0:                                                          # the ear on her side turns to the clap of the lid
        K = [(7.62, (0, 0)), (7.70, (16, 5)), (7.80, (0, 0)), (LIDSHUT + .05, (0, 0)), (LIDSHUT + .15, (52, 6)), (8.62, (46, 5)), (8.80, (14, 2)), (NOTICE, (12, 2)), (NOTICE + .11, (-8, 0)), (9.15, (-8, 0)), (9.20, (34, 9)), (9.29, (-8, 0)), (9.50, (-8, 0)), (9.68, (22, 20)),
             (9.95, (18, 16)), (10.12, (4, 4)), (c, (0, 0)), (c + .07, (62, 58)), (c + .32, (50, 42)), (c + .62, (-4, 2)), (c + 1.30, (-4, 2)), (c + 1.42, (24, 6)), (c + 1.60, (0, 0)), (c + 2.30, (10, 2)), (c + 3.2, (0, 0)), (15.5, (0, 0))]
    else:
        K = [(LIDSHUT + .07, (0, 0)), (LIDSHUT + .19, (24, 3)), (8.50, (8, 1)), (NOTICE + .01, (8, 1)), (NOTICE + .13, (-6, 0)), (9.51, (-6, 0)), (9.69, (24, 22)), (9.96, (18, 16)), (10.14, (4, 4)), (c, (0, 0)), (c + .08, (62, 60)),
             (c + .40, (56, 46)), (c + .85, (14, 6)), (c + 1.75, (12, 5)), (c + 1.95, (0, 0)), (c + 2.62, (0, 0)), (c + 2.70, (28, 10)), (c + 2.82, (0, 0)), (15.5, (0, 0))]
    return tuple(keys(t, K))


def lid(t):
    """how far the eyes are open: a blink of a cat takes about a quarter of a second, the slow one after the crash is a second long"""
    c = HEARD
    o = 1.0
    for a, b, d in ((8.02, .10, .17), (c - .005, .05, .16), (c + 1.70, .10, .18), (c + 2.28, .30, .42)):
        o *= 1 - ease(t, a, a + b) * (1 - ease(t, a + b + .02, a + b + .02 + d))
    wide = .10 * ease(t, NOTICE, NOTICE + .12) * (1 - ease(t, 10.3, 11.6))
    return float(np.clip(o * (.95 + wide - .10 * ease(t, c + 2.0, c + 2.3) * (1 - ease(t, c + 3.0, c + 3.2))), .02, 1.05))


def look(t):
    """(up, left) of the eyes against the head in degrees: eyes are at the target before the head"""
    if not _head:
        _head.extend(_want())
    lead = float(np.interp(t + .05, _T, _head[0]) - np.interp(t, _T, _head[0]))
    c = HEARD
    k = keys(t, [(8.28, (0, 0)), (8.34, (-4, 9)), (8.60, (-4, 6)), (8.74, (0, 0)), (NOTICE - .01, (0, 0)), (NOTICE + .04, (-7, -8)), (9.12, (-3, -3)), (9.40, (0, 0)), (c + .02, (0, 0)), (c + .09, (-10, 14)), (c + .30, (-6, 4)), (c + .90, (-9, 3)),
                 (c + .96, (-4, -5)), (c + 1.40, (-4, -5)), (c + 1.46, (-10, 4)), (c + 1.64, (-9, 2)), (c + 1.72, (0, -9)), (c + 1.98, (0, 0)), (c + 2.84, (0, 0)), (c + 2.90, (6, -9)), (c + 3.12, (2, 0)), (15.5, (0, 0))])
    side = float(np.interp(t + .05, _T, _head[1]) - np.interp(t, _T, _head[1]))
    return float(k[0] + np.clip(1.2 * lead, -8, 8)), float(np.clip(k[1] + 1.2 * side, -10, 14))


def pupil(t):
    """half width and half height of the pupil (1 = the ball): wide in the moment it sees the light, widest after the fright"""
    return tuple(keys(t, [(NOTICE - .02, (.36, .57)), (NOTICE + .16, (.51, .62)), (9.7, (.51, .62)), (10.2, (.46, .60)), (HEARD + .25, (.53, .62)), (HEARD + 2.2, (.44, .60)), (15.5, (.40, .58))]))


def puff(t):
    """hair on tail and back stands up after the fright and lies down slowly"""
    return float(ease(t, HEARD + .03, HEARD + .26) * (1 - ease(t, HEARD + .9, HEARD + 2.9)))


def tail(t, u):
    """(n, 3) to add along the tail, u = 0 root .. 1 tip. Only the last third plays while she watches: uneven flicks, no pendulum"""
    e = np.clip((u - .35) / .65, 0, 1) ** 1.6
    e2 = np.clip((u - .55) / .45, 0, 1) ** 1.8
    lag = lambda a, f, d: A([ring(t - .09 * x, a, f, d) for x in u])
    calm = (1 - ease(t, 9.45, 9.55)) + ease(t, 10.15, 10.6)
    o = np.zeros((len(u), 3))
    slow = .55 * np.sin(t * 1.9 - 1.6 * u + .3) + .45 * np.sin(t * 3.07 - 2.2 * u + 1.9)
    o[:, 0] += calm * .0065 * e * slow
    o[:, 1] += calm * .0030 * e * np.sin(t * 2.4 - 2 * u)
    for a, s, f, d in ((7.38, .034, 2.8, 8), (7.93, -.038, 2.8, 8), (8.40, .050, 2.8, 8), (8.71, -.030, 2.8, 8), (8.97, -.060, 3.4, 9), (9.13, .058, 3.4, 9), (9.27, -.055, 3.4, 9), (9.39, .050, 3.4, 9),
                       *((HEARD + x, y, 2.1, 7.5) for x, y in ((.75, .030), (1.22, -.024), (1.86, .034), (2.31, .018), (2.95, -.028), (3.55, .022)))):
        w = lag(a, f, d) * e2 * s * (1 if a < 9 or t > 10 else (1 - ease(t, 9.45, 9.55)))
        o[:, 0] += w
        o[:, 2] += np.abs(w) * .35
    return o


def sink(t):
    """the last half second: the chest sinks between the elbows, behind stays up"""
    return float(ease(t, NOTICE + .02, NOTICE + .20) * (1 - ease(t, 9.48, 9.59)))


def body(t):
    """small shifts of the trunk in metres: (pelvis down, front down, forward, whole body down after the fright)"""
    st = sink(t)
    sh = keys(t, [(7.0, (0,)), (7.55, (0,)), (7.95, (0,)), (8.62, (.0016,)), (8.86, (0,)), (15.5, (0,))])[0]
    fr = keys(t, [(HEARD, (0,)), (HEARD + .09, (1,)), (HEARD + .45, (.55,)), (HEARD + 1.5, (.35,)), (HEARD + 2.6, (0,)), (15.5, (0,))])[0]
    go = keys(t, [(8.95, (0,)), (9.10, (.007,)), (9.33, (-.007,)), (9.50, (-.003,)), (9.58, (0,)), (15.5, (0,))])[0]      # weight forward, then back over the hind feet
    return -.0085 * st + sh, .0150 * st, float(go), .0095 * fr


def wiggle(t):
    """behind goes from one hind foot to the other before the jump, five times a second, growing: (swing -1..1, strength). A cat tries out the ground; two and a half swings are what is left before 9.5"""
    w = float(ease(t, 8.99, 9.08) * (1 - ease(t, 9.45, 9.53)))
    return math.sin(2 * math.pi * 5.0 * (t - 9.0)), w * (.75 + .25 * float(ease(t, 9.05, 9.3)))
