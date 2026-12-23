"""Who sits where, and what everybody does at film time t. Numbers only, no Blender.
person(seat) -> body.Person. pose(seat, t) -> pose for body.solve, in the person's own space. place(seat, t) -> 4x4 from the person's space to the room."""
import math, sys
import numpy as np
from body import Person, solve, matrices, BONES, IX
try:
    import clock
except ImportError:
    sys.path.insert(0, "/root/work/wideopen/src"); import clock
SEATS = (2, 3, 4, 5, 6, 7, 8, 9); MAT = .014
smooth, smoother = clock.smooth, clock.smoother


def P(**k):
    return k


WHO = {
    5: P(age=75, female=1, H=1.49, fat=.25, seed=5, head=.955, stoop=9, wide=1.05, jaw=1.03, nose_w=1.22, nose_h=1.02, nose_l=1.15, tip=-.3, lips=1.0, mouth_w=1.12, eye=.94, open=.62, tilt=.03, hood=.8, cheek=1.22, chin=.98, brow=.8, smile=.95, gap=1.5, ear=1.05),
    4: P(age=27, female=0, H=1.80, fat=-.35, muscle=.6, seed=4, wide=.97, jaw=.98, nose_w=1.36, nose_h=.92, nose_l=1.0, lips=1.42, mouth_w=1.10, eye=1.02, open=.84, tilt=.02, cheek=1.02, brow=1.0, chin=1.02, smile=.42),
    6: P(age=52, female=1, H=1.63, fat=.8, seed=6, wide=1.04, jaw=1.0, nose_w=1.0, nose_h=1.16, nose_l=1.12, tip=-.2, lips=.95, mouth_w=1.0, eye=1.0, open=.88, hood=.35, cheek=1.04, brow=.8, chin=.95, smile=.5),
    3: P(age=25, female=1, H=1.61, fat=-.1, seed=3, wide=1.0, jaw=.92, nose_w=1.02, nose_h=.80, nose_l=.90, tip=.5, lips=1.10, mouth_w=.93, eye=1.0, open=.82, tilt=.06, hood=.75, cheek=1.12, brow=.5, chin=.92, smile=.45),
    7: P(age=67, female=0, H=1.76, fat=1.0, muscle=.2, seed=7, stoop=4, wide=1.05, jaw=1.08, nose_w=1.18, nose_h=1.15, nose_l=1.25, tip=-.1, lips=.75, mouth_w=1.05, eye=.95, open=.8, hood=.6, cheek=1.0, brow=1.35, chin=1.05, smile=.45),
    2: P(age=38, female=1, H=1.70, fat=.15, muscle=.3, seed=2, wide=.98, jaw=1.0, nose_w=1.28, nose_h=.95, nose_l=1.0, lips=1.5, mouth_w=1.08, eye=1.04, open=.88, tilt=.04, cheek=1.14, brow=.8, chin=1.0, smile=.5),
    8: P(age=21, female=0, H=1.83, fat=-.45, muscle=.2, seed=8, wide=.95, jaw=.94, nose_w=.90, nose_h=1.10, nose_l=1.05, tip=.3, lips=1.0, mouth_w=1.0, eye=1.0, open=.9, cheek=.95, brow=1.05, chin=1.05, smile=.4),
    9: P(age=61, female=1, H=1.66, fat=.2, seed=9, wide=.98, jaw=.96, nose_w=1.05, nose_h=1.10, nose_l=1.1, lips=.85, mouth_w=1.0, eye=1.0, open=.88, hood=.4, cheek=1.0, brow=.8, chin=1.0, smile=.5),
}
_p = {}


def person(k):
    if k not in _p:
        _p[k] = Person(**WHO[k])
    return _p[k]


def seat(k):
    a = math.radians(-90 + 36 * k); return np.array([1.85 * math.cos(a), 1.85 + 1.85 * math.sin(a), 0])


def turn(yaw):
    """Person's +y towards compass yaw (0 = room +y, plus = right)."""
    a = math.radians(yaw); return np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])


# where they stand from 58 s and where they sit from 65 s: x, y, facing
STAND = {5: (0, 3.55, 180), 4: (1.10, 3.30, 212), 3: (1.86, 2.50, 238), 2: (2.02, 1.42, 262), 6: (-.98, 3.30, 160), 7: (-1.48, 2.92, 148), 8: (-1.90, 1.55, 75), 9: (-1.30, .20, 40)}
END = {5: (0, 3.70, 170), 4: (1.02, 3.42, 66), 3: (1.24, 2.93, 62), 2: (1.50, 2.44, 58), 6: (-1.30, 3.45, 80), 7: (-1.42, 2.94, 78), 8: (-1.72, 1.50, 66), 9: (-1.05, .42, 60)}
DRIFT = {2: (1.96, 2.00, 250)}                                  # where they have danced to before they sit down


# sitting down, everybody at another moment and in another way: begins, seated, how far the hips go back, how far the body bows, leans to its left (+) or right, how the turn runs against the sinking
DOWN = {3: (62.72, 64.20, .12, 28, 4, 1.0), 2: (63.02, 64.62, .02, 12, -9, 1.5), 4: (63.38, 64.95, .16, 8, 7, 1.3), 6: (62.90, 64.50, .10, 26, 0, 1.), 7: (63.00, 64.65, .10, 26, 0, 1.), 8: (63.10, 64.80, .10, 26, 0, 1.), 9: (62.90, 64.50, .10, 26, 0, 1.), 5: (63.10, 64.80, .10, 26, 0, 1.)}
GLANCE = {4: ("us", 64.45), 3: (2, 64.05), 2: ("us", 64.30)}         # whom they look at while they sit down, and until when; then the sun


def down(k, t):
    return smoother(DOWN[k][0], DOWN[k][1], t)


def place(k, t):
    s = seat(k); f = np.array([0, 1.85, 0]) - s; y0 = math.degrees(math.atan2(f[0], f[1])) % 360
    if t < 45:
        x, y, a = s[0], s[1], y0
    else:
        q = down(k, t); p0, p1 = STAND[k], END[k]; g = smoother(59.0, 62.6, t) if k in DRIFT else 0; p0 = tuple(np.array(p0) * (1 - g) + np.array(DRIFT.get(k, p0)) * g); d = (p1[2] - p0[2] + 180) % 360 - 180; d = d - 360 if k == 2 and d > 0 else d; x, y, a = p0[0] + (p1[0] - p0[0]) * q, p0[1] + (p1[1] - p0[1]) * q, p0[2] + d * q ** DOWN[k][5]       # seat 2 turns past us, not past the river
    M = np.eye(4); M[:3, :3] = turn(a); M[:3, 3] = (x, y, MAT); return M


def wander(t, seed, rate=.3):
    r = np.random.default_rng(seed); return sum(math.sin(2 * math.pi * rate * r.uniform(.4, 1.6) * t + r.uniform(0, 6.28)) * r.uniform(.5, 1) for _ in range(4)) / 2.6


# ------------------------------------------------------------------ ways to sit
def crossed(h=.0, spread=1.0, tilt=-9, fold=16):
    return P(hips=(0, -.02, .100 + h), tilt=(tilt, 0, 0), spine=(fold, 0, 0), footR=(-.055, .235, .062), kneeR=(1, .95 * spread, .16 - h), toeR=(-1, .12, -.10), soleR=(.05, .86, .42), footL=(.045, .365, .058), kneeL=(-1, .95 * spread, .12 - h), toeL=(1, .10, -.12), soleL=(-.05, .88, .36),
             handR=(.29, .27, .245), elbowR=(1, -.6, -.25), fingersR=(-.25, 1, -.55), palmR=(-.1, -.35, -1), handL=(-.29, .27, .245), elbowL=(-1, -.6, -.25), fingersL=(.25, 1, -.55), palmL=(.1, -.35, -1), curlR=(.2, .3, .33, .36, .4), curlL=(.2, .28, .33, .38, .42))


SIT = {
    5: dict(crossed(.055, .92, -8, 9), handR=(.290, .435, .445), elbowR=(.75, -.45, -1), fingersR=(-.35, .75, .50), palmR=(-.95, .1, -.2), curlR=(.62, .74, .76, .78, .80), handL=(-.265, .25, .295), fingersL=(.22, 1, -.45), palmL=(.1, -.3, -1), curlL=(.15, .2, .24, .3, .34)),
    4: P(hips=(0, 0, .100), tilt=(-17, 0, 0), spine=(40, 0, 3), footR=(.115, .50, .076), kneeR=(.30, .3, 1), toeR=(.18, 1, 0), footL=(-.125, .455, .076), kneeL=(-.34, .3, 1), toeL=(-.26, 1, 0), handR=(.035, .455, .330), elbowR=(1, -.05, -.10), fingersR=(-1, .05, -.12), palmR=(.0, -1, -.1), handL=(-.055, .485, .305), elbowL=(-1, -.05, -.12), fingersL=(1, .10, -.10), palmL=(0, -1, .1), curlR=(.45, .50, .52, .55, .6), curlL=(.3, .38, .42, .46, .5), shrug=(3, 3), reach=(14, 14)),
    6: dict(crossed(.04, .95, -7, 14), handR=(.075, .225, .205), elbowR=(1, -.5, -.3), fingersR=(-1, .35, -.05), palmR=(.1, .1, 1), handL=(-.075, .245, .225), elbowL=(-1, -.5, -.3), fingersL=(1, .25, -.05), palmL=(-.1, .1, 1), curlR=(.25, .30, .32, .36, .40), curlL=(.25, .30, .34, .36, .40)),
    3: P(hips=(0, 0, .098), tilt=(-4, 10, -8), spine=(10, -19, 6), footR=(-.335, .215, .058), kneeR=(.35, 1, .05), toeR=(-.86, -.42, -.10), soleR=(-.40, .72, .42), footL=(-.40, .035, .060), kneeL=(-.55, 1, .30), toeL=(-.45, -.88, -.08), soleL=(-.80, .42, .42), handR=(.355, -.115, .028), elbowR=(.35, -1, .15), fingersR=(.85, .35, -.12), palmR=(0, 0, -1), handL=(-.115, .30, .225), elbowL=(-1, -.4, -.35), fingersL=(.15, 1, -.42), palmL=(.1, -.38, -1), curlR=(.05, .04, .04, .05, .07), curlL=(.18, .24, .28, .34, .38), spreadR=.8, shrug=(13, 0)),
    7: dict(crossed(.07, 1.0, -10, 20), handR=(.27, .275, .275), elbowR=(1, -.3, -.2), handL=(-.05, .27, .24), fingersL=(1, .3, -.1), palmL=(.05, -.3, -1), elbowL=(-1, -.4, -.35), spine=(20, 0, -4)),
    2: P(hips=(0, 0, .098), tilt=(-10, -3, 0), spine=(17, 6, 6), footR=(.135, .445, .076), kneeR=(.30, .35, 1), toeR=(.22, 1, 0), footL=(.045, .315, .058), kneeL=(-1, .85, .05), toeL=(1, .12, -.10), soleL=(-.05, .88, .36), handR=(.145, .395, .480), elbowR=(1, -.2, -.1), fingersR=(-.45, .75, -.62), palmR=(-.25, -.55, -.8), handL=(-.285, .23, .205), elbowL=(-1, -.65, -.15), fingersL=(.20, 1, -.42), palmL=(.1, -.35, -1), curlR=(.25, .30, .36, .42, .50), curlL=(.2, .26, .3, .36, .4)),
    8: P(hips=(0, .02, .102), tilt=(-22, -5, 4), spine=(16, 7, 4), footR=(.165, .50, .076), kneeR=(.35, .35, 1), toeR=(.28, 1, 0), footL=(.02, .36, .058), kneeL=(-1, .9, .08), toeL=(1, .2, -.10), soleL=(-.1, .88, .36), handL=(-.255, -.275, .028), elbowL=(-.5, -1, .1), fingersL=(-.65, -.75, -.10), palmL=(0, 0, -1), handR=(.17, .385, .475), elbowR=(1, -.2, -.2), fingersR=(-.15, .85, -.65), palmR=(-.25, -.6, -.75), curlL=(.05, .05, .05, .06, .08), curlR=(.22, .24, .30, .38, .46), spreadL=.7, shrug=(0, 10)),
    9: P(hips=(0, -.06, .245), tilt=(3, 0, 0), spine=(6, 0, 0), legscale=True, footR=(.095, -.074, .070), kneeR=(.28, 1, .0), toeR=(-.12, -1, -.06), soleR=(.05, .1, -1), footL=(-.095, -.074, .070), kneeL=(-.28, 1, .0), toeL=(.12, -1, -.06), soleL=(-.05, .1, -1), handR=(.10, .255, .275), elbowR=(1, -.6, -.3), fingersR=(-.55, 1, -.32), palmR=(-.1, -.25, -1), handL=(-.10, .235, .275), elbowL=(-1, -.6, -.3), fingersL=(.55, 1, -.32), palmL=(.1, -.25, -1), curlR=(.2, .22, .26, .3, .34), curlL=(.2, .22, .26, .3, .34)),
}
# together, watching the sun: 4 and 3 lean on each other, 6 and 7 too
TOGETHER = {
    5: dict(crossed(.055, .92, -8, 10), handR=(.055, .165, .515), elbowR=(1, -.1, -.55), fingersR=(-1, .1, .22), palmR=(-.1, -1, -.05), curlR=(.12, .14, .16, .2, .24), handL=(-.265, .25, .295)),
    4: dict(crossed(.0, 1.0, -9, 18), handR=(.50, .02, .50), elbowR=(.7, -.6, -.4), fingersR=(.75, .55, -.25), palmR=(-.3, -.1, -1), handL=(-.27, .26, .25), spine=(16, 5, 0)),
    3: dict(SIT[9], handL=(-.05, .24, .30), handR=(.10, .24, .29), spine=(6, -10, 0), tilt=(2, -4, 0)),
    2: dict(SIT[9], handR=(.12, .25, .28), handL=(-.10, .25, .28), spine=(5, 0, 0)),
    6: dict(crossed(.04, .95, -7, 14), handR=(.075, .225, .205), fingersR=(-1, .35, -.05), palmR=(.1, .1, 1), handL=(-.50, .0, .46), elbowL=(-.7, -.6, -.4), fingersL=(-.75, .5, -.3), palmL=(.3, -.1, -1), spine=(12, -6, 0)),
    7: dict(crossed(.07, 1.0, -10, 18), spine=(18, 6, 0)),
    8: dict(SIT[4], hips=(0, 0, .102)),
    9: dict(SIT[9]),
}


def lerp(a, b, q):
    out = {}
    for k in set(a) | set(b):
        x, y = a.get(k, b.get(k)), b.get(k, a.get(k)); out[k] = x if isinstance(x, bool) or x is None else tuple(np.asarray(x, float) * (1 - q) + np.asarray(y, float) * q) if np.ndim(x) else x * (1 - q) + y * q
    return out


def aim(k, t, world, base=(0, 0, 0)):
    """Look at a place in the room: (yaw, pitch, roll) in the person's space."""
    M = place(k, t); p = person(k); h = .74 if t < 45 else 1.52 - .78 * down(k, t); eye = M[:3, 3] + M[:3, :3] @ np.array([0, .15 - .10 * (h - .74) / .78, h * p.u]); d = M[:3, :3].T @ (np.asarray(world, float) - eye); y, q = math.degrees(math.atan2(d[0], d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))); return np.array([max(-72, min(72, y)) + base[0], q + base[1], base[2]])


US = (0, .05, .82)
# glances: time, place in the room (or a seat number, or "down")
LOOKS = {
    5: [(0, (0, .4, .55)), (2.7, US), (7.4, (0, 1.6, .35)), (9.6, US), (12.0, (-.5, 2.2, 1.5)), (14.6, US), (17.0, US), (18.6, (0, .6, .5)), (20.2, (0, 1.85, 4.5))],
    4: [(0, (0, 3.4, .5)), (2.95, US), (4.1, (.2, 3.5, .7)), (4.75, US), (6.2, (.2, 3.5, .7)), (8.4, (.4, 1.6, .42)), (10.2, (.05, 3.05, 1.0)), (11.45, (.05, 3.0, 1.6)), (12.7, (.3, 1.6, 1.4)), (15.2, (-1.7, 4.1, 2.4)), (16.75, US), (17.9, (.85, 3.0, .5)), (18.8, (0, 1.85, 5))],
    6: [(0, (0, 3.5, .6)), (3.7, (-.2, .9, .62)), (4.7, US), (6.3, (0, 3.5, .7)), (9.2, (-.3, 1.7, .42)), (10.45, (-.10, 3.05, 1.0)), (11.75, (-.1, 3.0, 1.6)), (12.9, (-.4, 1.8, 1.5)), (14.8, (-1.7, 4.0, 2.6)), (16.8, US), (17.8, (-.8, 2.9, .45)), (18.6, (0, 1.85, 5))],
    3: [(0, (.3, 1.6, .45)), (3.15, US), (4.25, (1.2, .6, .6)), (4.65, US), (5.65, (0, 3.6, .7)), (9.8, (.7, 1.8, .42)), (11.8, (.3, 2.2, 1.4)), (15.0, (1.7, 4.0, 2.4)), (16.85, US), (17.8, (1.45, 2.3, .45)), (18.4, (0, 1.85, 5))],
    7: [(0, (-.3, 2.0, .1)), (4.4, (0, 3.6, .7)), (9.0, (-.6, 2, .42)), (10.75, (-.10, 3.05, 1.0)), (12.0, (-.1, 3.0, 1.6)), (13.0, (-.5, 1.9, 1.4)), (14.4, (-1.7, 4.1, 2.2)), (17.4, (-1.4, 2.3, .45)), (18.8, (0, 1.85, 5))],
    2: [(0, (.4, 1.6, .1)), (3.45, US), (4.85, (1.05, .4, .7)), (5.5, (0, 3.6, .7)), (9.2, (.7, 1.5, .42)), (12.0, (.4, 1.8, 1.4)), (15.0, (1.7, 4.0, 2.4)), (17.0, (1.45, 1.4, .45)), (18.6, (0, 1.85, 5))],
    8: [(0, (0, 3.5, .6)), (4.2, (-.4, 1.8, .1)), (5.6, (0, 3.6, .7)), (9.0, (-.6, 1.5, .42)), (12.0, (-.4, 1.8, 1.5)), (14.2, (-1.7, 4.0, 2.4)), (17.2, (-1.4, 1.4, .45)), (18.8, (0, 1.85, 5))],
    9: [(0, (0, 1.8, .1)), (4.0, (0, 3.6, .7)), (9.0, (-.4, 1, .42)), (12.0, (0, 1.8, 1.4)), (15.0, (-1.7, 4.0, 2.4)), (18.8, (0, 1.85, 5))],
}


# when each of them begins to see it too: a breath, brows, open eyes, then the smile
SEES = {6: 10.70, 4: 10.90, 7: 11.20, 3: 11.05, 2: 11.30, 8: 11.45, 9: 11.60}


def awe(k, t):
    """(the breath it takes away, wide open eyes, the smile that stays), 0 to 1 each"""
    if k not in SEES:
        return 0., 0., 0.
    x = t - SEES[k]; return smooth(0, .55, x) * (1 - smooth(.85, 2.1, x)), smooth(.05, .40, x) * (1 - smooth(1.5, 3.2, x)), smooth(.25, 1.25, x)


def soft(p, lo=-15., hi=26.):
    """Heads bow and rise only so far, the eyes do the rest: a bowed head with eyes turned up looks angry."""
    return lo + (p - lo) * .32 if p < lo else hi + (p - hi) * .40 if p > hi else p


# standing, 58 to 63 s: butterflies, each other (seat numbers) and us, so that we see laughing faces
GLAD = {5: [(0, US)], 4: [(0, (.3, 1.7, 2.5)), (59.0, US), (60.0, 3), (60.7, US)], 3: [(0, US), (59.6, (.8, 1.6, 2.3)), (61.3, US), (62.3, 2)], 2: [(0, (.9, 1.3, 2.1)), (61.6, US)],
        6: [(0, (-.6, 1.9, 2.2)), (58.9, US), (60.2, 7), (61.0, US)], 7: [(0, 6), (59.4, US), (60.9, (-.7, 1.9, 2.3)), (61.6, 6)], 8: [(0, (-.6, 1.7, 2.6)), (59.6, US), (61.0, (-.4, 1.8, 2.5))], 9: [(0, US)]}


def glad(k, t):
    at_ = lambda w: aim(k, t, w if not np.isscalar(w) else (STAND[w][0], STAND[w][1], 1.5 * person(w).H / 1.7 if w != 2 else 1.55)); L = GLAD[k]; y = at_(L[0][1])
    for t0, w in L[1:]:
        if t > t0:
            y = y + (at_(w) - y) * smoother(t0, t0 + .38, t)
    y = np.array(y, float); y[0] = max(-50, min(50, y[0])); y[1] = soft(y[1], -16, 16); return y


def look(k, t):
    L = LOOKS[k]; y = aim(k, t, L[0][1])
    for t0, w in L[1:]:
        d = .42 + .05 * (k % 3)
        if t > t0:
            y = y + (aim(k, t, w) - y) * smoother(t0, t0 + d, t)
    y = y.copy(); y[1] = soft(y[1])
    return y + np.array([1.4 * wander(t, 50 + k, .22), 1.0 * wander(t, 60 + k, .25), 1.6 * wander(t, 70 + k, .16)])


# ---- the end: the butterfly leaves our cup, passes them on their right and flies out into the morning; heads and eyes go with it
_fly = {}


def _path():
    """the butterfly builder's own flight (numpy only), so that a new timing there needs nothing here"""
    if "m" not in _fly:
        import importlib.util, os
        try:
            s = importlib.util.spec_from_file_location("people_butterfly_path", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "butterfly", "perform.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.pose(m.OFF2 + .3)["root"]; _fly["m"] = m
        except Exception as x:
            print("people: the butterfly's path could not be read, heads follow a simple one", x); _fly["m"] = None
    return _fly["m"]


def flight():
    """when it takes off and when it is gone"""
    m = _path(); return (m.OFF2, m.GONE2) if m else (68.35, 70.2)


def flyer(t):
    """where the butterfly is"""
    a, b = flight(); q = round(min(max(t, a - .2), b - .06), 2)
    if q not in _fly:
        m = _path(); x = min(1., max(0., (q - a) / (b - a))); p = m.pose(q)["root"] if m else None
        _fly[q] = np.array([.05 + 4.5 * x * x, .42 + 3.5 * x ** 1.5, .55 + 1.2 * x]) if p is None else np.asarray(p)[:3, 3].astype(float)
    return _fly[q]


def follow(k, t):
    """how much a person is with the butterfly (0 to 1), and the way to it (yaw, pitch), a moment late as heads are"""
    a, b = flight(); d = {5: .02, 2: .08, 3: .16, 4: .22, 6: .30, 7: .42, 8: .26, 9: .12}[k]; w = smoother(a + d - .10, a + d + .55, t)
    if k == 5:                                                                     # she goes half the way with it and comes back to us
        w *= .55 * (1 - smoother(b - .35, b + .45, t))
    if w <= 0:
        return 0., np.zeros(3)
    return w, sum(aim(k, t, flyer(t - d * .5 - x)) for x in (.04, .10, .16)) / 3


def mirth(k, t):
    """soft laughter after they have sat down: now and then, and all of them when the butterfly goes"""
    if t < 66.1:
        return 0.
    a, b = flight(); return (1 - .45 * smooth(b + .2, b + 1.4, t)) * smooth(66.1, 66.8, t) * min(1., .55 * smooth(.15, .8, wander(t, 300 + k, .3)) + .95 * smooth(a + .15 + .05 * (k % 4), a + .75 + .05 * (k % 4), t))


def beat(t, shift=0.):
    """-1 to 1 swing, one way per beat."""
    return math.sin(math.pi * (clock.beats(t) + shift))


def shake(t):
    """The healer's hand: a sharp down stroke that lands on the beat, with a softer one between. 0 = up, 1 = down."""
    x = clock.beats(t) % 1.0; return math.exp(-((x if x < .5 else x - 1) / .17) ** 2) + .42 * math.exp(-((x - .5) / .13) ** 2)


def bare(k, t):
    """The pose without the arms that hold somebody."""
    p = person(k); b = math.sin(2 * math.pi * (t / (3.9 + .23 * k) + k * .37)); sway = .45 + .55 * (smooth(5.0, 7.0, t) if k == 5 else smooth(8.0, 11.0, t)); late_ = (k * 5 % 8) * .035
    if t < 45:
        q = dict(SIT[k]); s = math.sin(math.pi * (clock.beats(t) / 2 - late_)) * sway * (1 if k == 5 else .75 + .12 * (k % 4)) * (1 if k not in (3, 8) else .6); ti, sp = np.array(q["tilt"], float), np.array(q["spine"], float); ti += (0, 2.0 * s, 0); sp += (1.2 * b, 3.2 * s, 1.6 * s); q["tilt"], q["spine"] = tuple(ti), tuple(sp); h = np.array(q["hips"], float); h[0] += .010 * s; q["hips"] = tuple(h); sh = q.get("shrug", (0, 0)); q["shrug"] = (sh[0] + 1.6 * b, sh[1] + 1.6 * b); br = awe(k, t)[0]; q["spine"] = (q["spine"][0] - 3.4 * br, *q["spine"][1:]); q["shrug"] = tuple(x + 6 * br for x in q["shrug"])
        l = look(k, t); l[2] += -3.5 * s; q["look"] = tuple(l)
        for i, S in enumerate("RL"):                                                # hands live too: a little drift, fingers that keep the beat now and then
            if k == 5 and S == "R":
                continue
            c = np.array(q.get("curl" + S, (.1,) * 5), float); on = smooth(.0, .5, wander(t, 210 + 7 * k + i, .16)); tap = max(0., math.sin(2 * math.pi * (clock.beats(t) - late_ * 2))) ** 3; c = c + np.array([.02, .05, .05, .04, .04]) * np.array([wander(t, 220 + 7 * k + i * 3 + j, .35) for j in range(5)]); c[1:4] += on * tap * np.array([.10, .13, .09]); q["curl" + S] = tuple(np.maximum(c, .02)); q["hand" + S] = tuple(np.array(q["hand" + S], float) + .0022 * np.array([wander(t, 230 + k + i, .3), wander(t, 240 + k + i, .3), 0]))
        if k == 5:
            d = shake(t); hr = np.array(q["handR"]) + (.004 * wander(t, 3), .018 * d - .01, .030 - .072 * d); q["handR"] = tuple(hr); f = np.array(q["fingersR"], float) + (0, .10 * d, .28 - .62 * d); q["fingersR"] = tuple(f); q["look"] = tuple(np.array(q["look"]) + (0, 1.2 - 2.4 * d * .8, 0))
        return q
    st = standing(k, t); q = down(k, t)
    if q <= 0:
        return st
    e = dict(TOGETHER[k]); s = math.sin(math.pi * (clock.beats(t) / 2 - late_)); sp = np.array(e["spine"], float) + (1.3 * b, 2.0 * s + .6 * wander(t, k), .8 * s); mi = mirth(k, t); sp += (.45 * mi * math.sin(2 * math.pi * 3.7 * t + k) - 1.2 * mi, 0, 0); e["spine"] = tuple(sp); sun = (60, 42, 5.5); e["look"] = tuple(np.array([0, 0, -2.0 * s]) + aim(k, t, US if k == 5 else sun) + np.array([1.5 * wander(t, 50 + k, .2), 1.2 * wander(t, 60 + k, .2) + (0 if k == 5 else 3), 2 * wander(t, 70 + k, .15)])); w, to = follow(k, t)
    if w > 0:
        l = np.array(e["look"]); g = np.array([max(-60, min(60, to[0])), soft(to[1], -14, 14), l[2] + 3]); e["look"] = tuple(l + (g - l) * w * .92)
    if q >= 1:
        return e
    _, _, hb, bow, side, _ = DOWN[k]; arc = math.sin(math.pi * q); m = lerp(st, e, q); hp = np.array(m["hips"]); hp[1] -= hb * arc; m["hips"] = tuple(hp); ti = np.array(m["tilt"], float); ti += (bow * arc, side * arc, 0); m["tilt"] = tuple(ti)
    if k in GLANCE:                                                            # they keep their faces with us or with each other for as long as a neck allows
        who, end = GLANCE[k]; w = smoother(DOWN[k][0] - .05, DOWN[k][0] + .35, t) * (1 - smoother(end, end + .6, t)); to = aim(k, t, US if who == "us" else (*place(who, t)[:2, 3], .74 + .78 * (1 - down(who, t)))); l = np.array(m["look"], float); g = np.array([max(-56, min(56, to[0])), soft(to[1], -14, 14), l[2] + (4 if k == 4 else -4)]); m["look"] = tuple(l + (g - l) * w)
    if k == 3:                                                                 # her arms come down outside, not across her face
        w = math.sin(math.pi * min(1., q * 1.25))
        for S, x in (("R", 1), ("L", -1)):
            h = np.array(m["hand" + S], float); m["hand" + S] = tuple(h + (x * .24 * w, .05 * w, 0))
    if k == 4:                                                                 # one hand to the boards behind him, then he lets himself down
        x = (t - DOWN[4][0]) / (DOWN[4][1] - DOWN[4][0]); w = smoother(.0, .62, x) * (1 - smoother(.60, 1.05, x)) * .72; h = np.array(m["handL"], float); m["handL"] = tuple(h + (np.array([-.42, -.02, .22]) - h) * w); m["fingersL"] = tuple(np.array(m["fingersL"], float) * (1 - w) + np.array([-.5, -.8, -.15]) * w); m["palmL"] = tuple(np.array(m["palmL"], float) * (1 - w) + np.array([0, 0, -1.]) * w)
    if k == 2:                                                                 # a hand on her knee as she goes down
        w = math.sin(math.pi * q) ** 2 * .7; h = np.array(m["handR"], float); kn = np.array([.20, .34, .30 + .30 * (1 - q)]); m["handR"] = tuple(h + (kn - h) * w)
    for S in "RL":                                                             # feet clear the mat on the way down
        fo = np.array(m["foot" + S], float); fo[2] += (.050 if k == 2 else .018) * math.sin(math.pi * q) ** .8; m["foot" + S] = tuple(fo)
    return m


def standing(k, t):
    """On their feet, 58 to 63 s: weight goes from foot to foot on the beat."""
    p = person(k); r = np.random.default_rng(k + 900); amp = {5: .8, 4: 1.2, 3: 1.1, 2: 1.0, 6: .6, 7: .5, 8: 1.3, 9: .7}[k]; s = beat(t, .1 * (k % 3)) ; w = .090; bounce = (.5 + .5 * math.cos(2 * math.pi * (clock.beats(t) - .04 * (k % 3)))) * (.022 + .022 * amp); b = math.sin(2 * math.pi * (t / 1.9 + k * .3))
    hip = np.array([.060 * s * amp, .01, .905 - .012 * (1 - s * s) - bounce]); q = P(hips=tuple(hip), tilt=(3, -4.0 * s * amp, 5 * s * amp), spine=(-2 + 1.5 * b, 6.0 * s * amp, -7 * s * amp), kneeR=(.22, 1, 0), kneeL=(-.22, 1, 0), toeR=(.22, 1, 0), toeL=(-.22, 1, 0))
    for S, x in (("R", 1), ("L", -1)):
        up = max(0, -s * x) ** 1.5 * amp; a = math.radians(-26 * up); q["foot" + S] = (x * (w + .02), .02 * (k % 2) * x - .012, .075 + .040 * up); q["toe" + S] = (x * .22 * math.cos(a), math.cos(a), math.sin(a)); q["sole" + S] = (0, -math.sin(a), math.cos(a)); q["toes" + S] = 26 * up
    q["look"] = tuple(glad(k, t) + np.array([4 * wander(t, 80 + k, .5), 3 * wander(t, 90 + k, .5), 5 * s * amp * .6]))
    y = 1.42 * 1.0; c = beat(t, .5 + .13 * k); fl = beat(t, .1 * (k % 3) - .28); fb = -math.cos(2 * math.pi * (clock.beats(t) - .30))      # arms float after the beat
    if k == 5:                                                                     # claps in front of her chest, laughing
        g = clock.beats(t) % 1.0; o = .5 - .5 * math.cos(2 * math.pi * g); o = o ** .8; hz = 1.16 + .03 * b
        q.update(handR=(.052 + .115 * o, .355, hz), handL=(-.052 - .115 * o, .355, hz), elbowR=(1, -.3, -.7), elbowL=(-1, -.3, -.7), fingersR=(-.10 + .25 * o, .62, .85), fingersL=(.10 - .25 * o, .62, .85), palmR=(-1, .05, .1), palmL=(1, .05, .1), curlR=(.1, .06, .07, .09, .12), curlL=(.1, .06, .07, .09, .12))
    elif k in (4, 8, 3):                                                           # arms up, waving
        a, z = {4: (.30, .52), 8: (.24, .56), 3: (.27, .44)}[k]; q.update(shrug=(16, 16))
        for S, x in (("R", 1), ("L", -1)):
            q["hand" + S] = (x * (a + .045 * c * x) + .055 * fl * amp, .10 + .05 * b, y + z + .03 * fl * x + .022 * fb); q["elbow" + S] = (x * 1, .2, -.35); q["fingers" + S] = (x * (.25 + .30 * c * x) + .18 * beat(t, .1 * (k % 3) - .5), .1 - .10 * fb, 1); q["palm" + S] = (-x * .35, 1, -.1); q["curl" + S] = (.08, .10, .12, .16, .2); q["spread" + S] = 1.
    elif k == 2:                                                                   # an open hand held out low (seat 3's face stays free), one on the heart
        q.update(handR=(.34 + .03 * fl, .30, 1.10 + .02 * b + .022 * fb), elbowR=(.6, -.5, -1), fingersR=(.30, 1, .05), palmR=(-.1, .10, 1), curlR=(.12, .10, .14, .20, .26), handL=(-.045, .185, 1.27), elbowL=(-1, .0, -.55), fingersL=(1, .10, .22), palmL=(.1, -1, 0), curlL=(.12, .12, .14, .18, .22)); w = smoother(62.35, 63.10, t); q["handR"] = tuple(np.array(q["handR"]) * (1 - w) + np.array([.31, .16, .93]) * w); q["fingersR"] = tuple(np.array(q["fingersR"], float) * (1 - w) + np.array([.10, .55, -.75]) * w); q["palmR"] = tuple(np.array(q["palmR"], float) * (1 - w) + np.array([-1., .1, .1]) * w)      # the hand is down before seat 3 sinks past it
    elif k == 6:                                                                   # 6 and 7 hold each other (see HOLD), the free hands wave
        q.update(handR=(.42, -.02, 1.25), handL=(-.30 + .04 * fl, .25, 1.72 + .03 * c + .020 * fb), elbowL=(-1, .1, -.5), fingersL=(-.2 - .3 * c, .15, 1), palmL=(.4, 1, 0), spreadL=1., curlL=(.1, .1, .12, .16, .2), shrug=(4, 10))
    elif k == 7:
        q.update(handL=(-.42, .0, 1.28), handR=(.26 + .03 * fl, .36, 1.36 + .03 * c + .018 * fb), elbowR=(1, -.2, -.6), fingersR=(.1, .6, .8), palmR=(-.4, 0, .9), curlR=(.15, .18, .22, .28, .34))
    else:
        q.update(handR=(.18, .32, 1.30), handL=(-.18, .32, 1.30), elbowR=(1, -.3, -.6), elbowL=(-1, -.3, -.6), fingersR=(-.3, .4, 1), fingersL=(.3, .4, 1), palmR=(-1, .2, 0), palmL=(1, .2, 0))
    return q


# arms round each other: side, whom, wrist place at the other's chest (rest pose: x to the right, y forward; metres for a grown-up), fingers, palm, elbow (own space), when it begins (None = all the time)
HOLD = {7: ("L", 6, (.030, -.165, 1.33), (-1, .10, -.12), (0, 1, .1), (-.5, -.8, -.5), None), 6: ("R", 7, (-.040, -.185, 1.20), (1, .10, -.05), (0, 1, .1), (.5, -.8, -.6), None),
        4: ("R", 3, (.030, -.160, 1.35), (1, .10, -.15), (0, 1, .1), (.5, -.9, -.3), 63.95), 2: ("L", 3, (.070, -.160, 1.22), (-1, .10, -.10), (0, 1, .1), (-.5, -.9, -.4), 63.75)}


def pose(k, t):
    q = bare(k, t)
    if t < 45 or k not in HOLD:
        return q
    S, o, c, fi, pa, el, t0 = HOLD[k]; w = 1. if t0 is None else smoother(t0, t0 + 1.3, t)
    if w <= 0:
        return q
    po = person(o); W = place(o, t) @ matrices(solve(po, bare(o, t)))[IX["chest"]]; X = W[:3, :3] @ np.array([c[0] * po.wx, c[1] * po.wy, po.Z(c[2])]) + W[:3, 3]; M = place(k, t); X = M[:3, :3].T @ (X - M[:3, 3]) / person(k).u; mix_ = lambda a, b: tuple(np.asarray(a, float) * (1 - w) + np.asarray(b, float) * w)
    q["hand" + S] = mix_(q["hand" + S], X); q["fingers" + S] = mix_(q.get("fingers" + S, fi), fi); q["palm" + S] = mix_(q.get("palm" + S, pa), pa); q["elbow" + S] = mix_(q.get("elbow" + S, el), el); q["curl" + S] = mix_(q.get("curl" + S, (.1,) * 5), (.12, .16, .18, .22, .26)); q["spread" + S] = .4; return q


_ref = {}


def ref(k, t):
    """The pose in which the assets were built: 4.0 s (seated), 60.0 and 66.0 s (late). The seated one is frozen in ref_sit.npz (the pose of 17:22), so acting at 4 s may change freely.
    For late, world(k, 60.0) and world(k, 66.0) must stay as they are: people/posecheck.sh after every change here."""
    if t != 4.0:
        return world(k, t)
    if not _ref:
        import os
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref_sit.npz")) as z:
            _ref.update({n: z[n].copy() for n in z.files})
    return _ref[str(k)].copy()


def world(k, t):
    """Bone matrices in the room at film time t."""
    M = place(k, t); return np.einsum("ij,njk->nik", M, matrices(solve(person(k), pose(k, t))))


AP = {5: 7.6, 4: 9.2, 6: 8.9, 3: 8.7, 7: 8.4, 2: 9.6, 8: 9.2, 9: 8.8}      # height of the open eye, mm


def mix(k, smile=0., teeth=0., jaw=0., round_=0., eyes=0., blink=0., brow=0., worry=0., lean=.06, wide=0.):
    """Muscles of the kit (people/headkit/muscles.py) from what one wants to see. The heads rest with the mouth closed.
    smile 0 to 1, teeth 0 to 1 (upper lip lifted), jaw 0 to .6 (.6 = a finger), round_ 0 to 1 (lips forward), eyes 0 to 1 = how far they are closed by the smile (.6 = laughing), blink 0 to 1, wide 0 to 1 (upper lids 2.5 mm up)"""
    o = min(1., max(0., jaw / .10 + teeth / .30)); o = o * o * (3 - 2 * o); a = AP[k]; s = max(0., smile); auto = 2.35 * min(s, 1.6) / a; q = min(1., max(0., (max(eyes, auto) - auto) * a / 4.3)); shut = min(.97, max(auto + 4.3 * q / a, eyes)); rest = 1 - auto - 4.3 * q / a; b = min(1., max(0., shut - auto - 4.3 * q / a) + (rest - max(0., shut - auto - 4.3 * q / a)) * blink)
    return dict(close=-o, jaw=jaw, smile_r=smile * (1 + lean), smile_l=smile * (1 - lean), teeth=teeth, pucker=round_, squint=q, blink=b, blinkmid=4 * b * (1 - b) * .6, brow_r=brow * (1 + lean), brow_l=brow * (1 - lean), worry=worry, wide=wide * (1 - b), press=.22 * min(.8, max(0, smile - .3)) * (1 - o))


LEAN = {5: .05, 4: .14, 6: -.08, 3: -.12, 7: .10, 2: .07, 8: -.15, 9: .09}


def face(k, t):
    """The muscles of the face at a moment. Mouths stay small; everybody is glad."""
    r = np.random.default_rng(k * 17); bl = 0.; tb = .35 + .37 * ((k * 5) % 8); L = LEAN[k]
    while tb < 76:
        d = abs(t - tb)
        if d < .14:
            bl = 1 - smooth(.03, .14, d)
        tb += r.uniform(2.2, 5.6)
    if k == 5 and t < 45:
        on = smooth(4.85, 5.15, t) * (1 - smooth(20.4, 21.2, t)); warm = 1.10 + .42 * smooth(2.7, 3.4, t); x = clock.beats(t) / 2; n = int(math.floor(x)); u = x - n        # sings: soft open vowels over the beat
        def vowel(i):
            q = np.random.default_rng(i + 300); return q.uniform(.22, .48), q.uniform(.10, .60)
        (a, o), (a2, o2) = vowel(n), vowel(n + 1); m = smooth(.70, 1, u); shut = 1 - .70 * math.exp(-((u - .84) / .08) ** 2); breath = 1 if n % 4 != 3 else 1 - .75 * smooth(.45, .62, u) * (1 - smooth(.85, 1, u)); j = on * (a + (a2 - a) * m) * shut * breath * (.94 + .06 * math.sin(2 * math.pi * 5.2 * t) * smooth(.2, .4, u)); o = on * (o + (o2 - o) * m)
        return mix(k, smile=warm - on * (.12 + .45 * o), teeth=0., jaw=j, round_=o * .8, eyes=.95 - .11 * smooth(2.7, 3.1, t) * (1 - smooth(4.6, 5.2, t)), blink=bl * .8, brow=.10 + .30 * on * (.5 + .5 * math.sin(x * 1.7)), lean=L)
    if t < 45:
        meet = 0.
        for i, (t0, w) in enumerate(LOOKS[k]):                                      # whoever looks at us smiles at us
            if w is US:
                t1 = LOOKS[k][i + 1][0] if i + 1 < len(LOOKS[k]) else 99; meet = max(meet, smooth(t0 + .05, t0 + .50, t) * (1 - smooth(t1 + .15, t1 + 1.1, t)))
        s = {4: .66, 6: .60, 3: .56, 7: .62, 2: .58, 8: .62, 9: .64}.get(k, .6) + .06 * wander(t, 30 + k, .15) + .40 * meet; br, wide, glow = awe(k, t); s = min(1.10, s - .10 * smooth(8.5, 9.5, t) + .42 * glow - .10 * wide * (1 - glow)); show = {4: .8, 2: .9, 3: .5, 8: .6, 6: .3, 7: .2, 9: 0.}.get(k, 0.) * smooth(.78, 1.0, s) * smooth(-.6, .5, wander(t, 40 + k, .2))
        return mix(k, smile=1.25 * s, teeth=.50 * show + .10 * wide, jaw=.05 * show + .07 * wide * (1 - .5 * glow), eyes=.14 + .26 * s - .22 * wide, blink=bl * (1 - .7 * wide), worry=.06, brow={4: .46, 7: .36, 8: .32}.get(k, .22) + .42 * wide + .22 * smooth(11, 12.5, t) * (.6 + .4 * wander(t, 20 + k, .2)), lean=L)
    mi = mirth(k, t); hello = max(smooth(59.25, 59.65, t) * (1 - smooth(60.35, 60.8, t)), smooth(61.25, 61.7, t) * (1 - smooth(63.1, 63.7, t))) if k == 5 else 0.; G = 1 - smooth(63.0, 65.2, t); wave = .5 + .5 * math.sin(2 * math.pi * 3.9 * t + k) * smooth(0, .5, math.sin(t * 2.2 + k)); big = {5: 0., 9: .55, 7: .8}.get(k, 1.) * G * (.72 + .28 * wander(t, k, .8)); big = max(big, 1.15 * smooth(60.0, 60.5, t) * (1 - smooth(62.9, 63.5, t))) if k in (4, 6) else big
    see = smooth(58.6, 59.2, t) * (1 - smooth(63.2, 64.4, t)) * (0. if k in (5, 9) else 1.); u = .5 + .5 * wander(t, 60 + k, .7)      # they laugh with open eyes: the iris is seen, the lower lids are up
    return mix(k, wide=see * {8: .62, 6: .50, 7: .50, 4: .30, 2: .15, 3: .25}.get(k, 0.) * (.75 + .25 * u), smile=1.05 + .22 * G + (.25 if k == 5 else 0) + .14 * mi, teeth={2: .44, 7: 1.0}.get(k, .60) * big + (.42 if k not in (5, 7) else .0) * mi + .30 * hello, jaw=big * (.16 + .26 * wave) * (.72 if k == 2 else 1.) + hello * (.09 + .05 * math.sin(2 * math.pi * 3.4 * t)) + mi * (.07 + .05 * math.sin(2 * math.pi * 3.7 * t + k)) * (1 if k != 5 else .5), eyes=(.43 + .05 * wave - (.07 * see if k == 8 else 0.) if k in (2, 3, 4, 8) else .34 + (.30 + .06 * wave) * G * (1 - .72 * see)) + (.33 if k == 5 else 0) * (1 - .15 * (1 - G)) - .46 * hello, blink=bl * (1 - .5 * G), brow=.15 + .30 * G + .22 * mi, lean=L)


def lines(m):
    """How strongly the lines of a smile and of raised brows show for these muscles."""
    return min(1.2, .85 * max(m["smile_r"], m["smile_l"], 0) + .35 * m["squint"]), min(1., m["brow_r"])


HEART = np.array([-.012, .035, 1.325])


def chest(k, t, out=0.):
    """The middle of the heart in the room, metres. out = metres in front of it."""
    p = person(k); c = np.array([HEART[0] * p.wx, HEART[1] * p.wy + out, p.Z(HEART[2])]); W = world(k, t)[IX["chest"]]; return W[:3, :3] @ c + W[:3, 3]


def heart(t):
    """How bright every heart is, 0 to 1: all together on the beat."""
    on = max(smooth(15.4, 15.9, t) * (1 - smooth(18.2, 18.9, t)), smooth(58.1, 58.5, t) * (1 - smooth(62.4, 63.2, t))); return on * (.40 + .60 * clock.pulse(t, 1, .16, .62))


def shine(k, t):
    """Glints in the eyes: (candles, the light that grows), later (the open side behind us, the flowers)."""
    if t < 45:
        return .55 + .10 * math.sin(2 * math.pi * 1.7 * t + k) * wander(t, 400 + k, .6), 1.25 * smooth(10.3, 12.0, t) * (1 - .5 * smooth(18.5, 20.5, t))
    q = (1 - smooth(63.2, 64.6, t)) * {4: .6, 2: .7}.get(k, 1.); return .95 * q, .55 * q


def gaze(k, t):
    """Where the eyes stand in the head, degrees right and up: they get there before the head does, and never stay quite still."""
    L = LOOKS[k] if t < 45 else None; y = p = 0.
    if L:
        now = look(k, t); w = L[0][1]; at = 0
        for t0, q in L[1:]:
            if t > t0 - .06:
                w, at = q, t0
        s = smoother(at - .06, at + .05, t); d = aim(k, t, w) - now; y, p = d[0] * (s if at else 1), d[1] * (s if at else 1)
        for i, (t0, q) in enumerate(L[1:]):
            if t0 == at and s < 1:
                d0 = aim(k, t, L[i][1]) - now; y, p = y + d0[0] * (1 - s), p + d0[1] * (1 - s)
    if t > 66:
        w, to = follow(k, t)
        if w > 0:
            now = bare(k, t)["look"]; w = min(1., w * 1.6); y, p = (to[0] - now[0]) * w, (to[1] - now[1]) * w
    r = np.random.default_rng(int(t / .62 + k * .37) * 31 + k); y += r.normal(0, .9); p += r.normal(0, .6); return max(-26, min(26, y)), max(-15, min(6 if t < 45 else 10, p))
