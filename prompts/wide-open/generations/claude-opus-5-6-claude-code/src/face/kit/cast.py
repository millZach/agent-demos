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
    4: P(age=27, female=0, H=1.80, fat=-.35, muscle=.6, seed=4, wide=.97, jaw=.98, nose_w=1.36, nose_h=.92, nose_l=1.0, lips=1.42, mouth_w=1.10, eye=1.04, tilt=.02, cheek=1.02, brow=1.0, chin=1.02, smile=.42),
    6: P(age=52, female=1, H=1.63, fat=.8, seed=6, wide=1.04, jaw=1.0, nose_w=1.0, nose_h=1.16, nose_l=1.12, tip=-.2, lips=.95, mouth_w=1.0, eye=1.0, hood=.35, cheek=1.04, brow=.8, chin=.95, smile=.5),
    3: P(age=25, female=1, H=1.61, fat=-.1, seed=3, wide=1.0, jaw=.92, nose_w=1.02, nose_h=.80, nose_l=.90, tip=.5, lips=1.10, mouth_w=.93, eye=1.0, open=.82, tilt=.06, hood=.75, cheek=1.12, brow=.5, chin=.92, smile=.45),
    7: P(age=67, female=0, H=1.76, fat=1.0, muscle=.2, seed=7, stoop=4, wide=1.05, jaw=1.08, nose_w=1.18, nose_h=1.15, nose_l=1.25, tip=-.1, lips=.75, mouth_w=1.05, eye=.95, open=.8, hood=.6, cheek=1.0, brow=1.35, chin=1.05, smile=.45),
    2: P(age=38, female=1, H=1.70, fat=.15, muscle=.3, seed=2, wide=.98, jaw=1.0, nose_w=1.28, nose_h=.95, nose_l=1.0, lips=1.5, mouth_w=1.08, eye=1.06, tilt=.04, cheek=1.14, brow=.8, chin=1.0, smile=.5),
    8: P(age=21, female=0, H=1.83, fat=-.45, muscle=.2, seed=8, wide=.95, jaw=.94, nose_w=.90, nose_h=1.10, nose_l=1.05, tip=.3, lips=1.0, mouth_w=1.0, eye=1.0, cheek=.95, brow=1.05, chin=1.05, smile=.4),
    9: P(age=61, female=1, H=1.66, fat=.2, seed=9, wide=.98, jaw=.96, nose_w=1.05, nose_h=1.10, nose_l=1.1, lips=.85, mouth_w=1.0, eye=1.0, hood=.4, cheek=1.0, brow=.8, chin=1.0, smile=.5),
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
STAND = {5: (0, 3.55, 180), 4: (1.10, 3.30, 212), 3: (1.86, 2.50, 238), 2: (2.02, 1.42, 285), 6: (-.98, 3.30, 160), 7: (-1.48, 2.92, 148), 8: (-1.90, 1.55, 75), 9: (-1.30, .20, 40)}
END = {5: (0, 3.70, 170), 4: (1.02, 3.42, 66), 3: (1.52, 3.02, 60), 2: (2.02, 1.62, 42), 6: (-1.0, 3.40, 80), 7: (-1.45, 2.95, 74), 8: (-1.72, 1.50, 66), 9: (-1.05, .42, 60)}


def place(k, t):
    s = seat(k); f = np.array([0, 1.85, 0]) - s; y0 = math.degrees(math.atan2(f[0], f[1])) % 360
    if t < 45:
        x, y, a = s[0], s[1], y0
    else:
        q = smoother(62.9 + .10 * (k % 3), 64.5 + .15 * (k % 3), t); p0, p1 = STAND[k], END[k]; d = (p1[2] - p0[2] + 180) % 360 - 180; x, y, a = p0[0] + (p1[0] - p0[0]) * q, p0[1] + (p1[1] - p0[1]) * q, p0[2] + d * q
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
    9: P(hips=(0, -.06, .235), tilt=(3, 0, 0), spine=(6, 0, 0), legscale=True, footR=(.095, -.20, .070), kneeR=(.28, 1, .0), toeR=(-.12, -1, -.06), soleR=(.05, .1, -1), footL=(-.095, -.20, .070), kneeL=(-.28, 1, .0), toeL=(.12, -1, -.06), soleL=(-.05, .1, -1), handR=(.10, .255, .275), elbowR=(1, -.6, -.3), fingersR=(-.55, 1, -.32), palmR=(-.1, -.25, -1), handL=(-.10, .235, .275), elbowL=(-1, -.6, -.3), fingersL=(.55, 1, -.32), palmL=(.1, -.25, -1), curlR=(.2, .22, .26, .3, .34), curlL=(.2, .22, .26, .3, .34)),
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
    M = place(k, t); p = person(k); h = 1.52 if 58 < t < 63.6 else .74; eye = M[:3, 3] + M[:3, :3] @ np.array([0, .15 if h < 1 else .05, h * p.u]); d = M[:3, :3].T @ (np.asarray(world, float) - eye); y, q = math.degrees(math.atan2(d[0], d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))); return np.array([max(-72, min(72, y)) + base[0], q + base[1], base[2]])


US = (0, .05, .82)
# glances: time, place in the room (or a seat number, or "down")
LOOKS = {
    5: [(0, (0, .4, .55)), (2.7, US), (7.4, (0, 1.6, .35)), (9.6, US), (12.0, (-.5, 2.2, 1.5)), (14.6, US), (17.0, US), (18.6, (0, .6, .5)), (20.2, (0, 1.85, 4.5))],
    4: [(0, (0, 3.4, .5)), (3.2, US), (4.6, (.2, 3.5, .7)), (8.4, (.4, 1.6, 0)), (10.4, (0, 3.5, .7)), (12.2, (.3, 1.6, 1.4)), (15.2, (-1.7, 4.1, 2.4)), (17.2, (.85, 3.0, .5)), (18.8, (0, 1.85, 5))],
    6: [(0, (0, 3.5, .6)), (3.7, (-.2, .6, .55)), (5.6, (0, 3.5, .7)), (9.4, (-.3, 1.7, 0)), (11.2, (0, 3.6, .7)), (12.8, (-.4, 1.8, 1.5)), (14.8, (-1.7, 4.0, 2.6)), (17.0, (-.8, 2.9, .45)), (18.6, (0, 1.85, 5))],
    3: [(0, (.3, 1.6, .2)), (3.6, US), (4.5, (1.2, .6, .6)), (5.4, (0, 3.6, .7)), (9.8, (.7, 1.8, 0)), (11.8, (.3, 2.2, 1.4)), (15.0, (1.7, 4.0, 2.4)), (17.0, (1.45, 2.3, .45)), (18.4, (0, 1.85, 5))],
    7: [(0, (-.3, 2.0, .1)), (4.4, (0, 3.6, .7)), (9.0, (-.6, 2, 0)), (11.0, (0, 3.6, .7)), (12.6, (-.5, 1.9, 1.4)), (14.4, (-1.7, 4.1, 2.2)), (17.4, (-1.4, 2.3, .45)), (18.8, (0, 1.85, 5))],
    2: [(0, (.4, 1.6, .1)), (3.3, US), (4.35, (1.05, .4, .7)), (5.4, (0, 3.6, .7)), (9.2, (.7, 1.5, 0)), (12.0, (.4, 1.8, 1.4)), (15.0, (1.7, 4.0, 2.4)), (17.0, (1.45, 1.4, .45)), (18.6, (0, 1.85, 5))],
    8: [(0, (0, 3.5, .6)), (4.2, (-.4, 1.8, .1)), (5.6, (0, 3.6, .7)), (9.0, (-.6, 1.5, 0)), (12.0, (-.4, 1.8, 1.5)), (14.2, (-1.7, 4.0, 2.4)), (17.2, (-1.4, 1.4, .45)), (18.8, (0, 1.85, 5))],
    9: [(0, (0, 1.8, .1)), (4.0, (0, 3.6, .7)), (9.0, (-.4, 1, 0)), (12.0, (0, 1.8, 1.4)), (15.0, (-1.7, 4.0, 2.4)), (18.8, (0, 1.85, 5))],
}


def look(k, t):
    L = LOOKS[k]; y = aim(k, t, L[0][1])
    for t0, w in L[1:]:
        d = .42 + .05 * (k % 3)
        if t > t0:
            y = y + (aim(k, t, w) - y) * smoother(t0, t0 + d, t)
    return y + np.array([1.4 * wander(t, 50 + k, .22), 1.0 * wander(t, 60 + k, .25), 1.6 * wander(t, 70 + k, .16)])


def beat(t, shift=0.):
    """-1 to 1 swing, one way per beat."""
    return math.sin(math.pi * (clock.beats(t) + shift))


def shake(t):
    """The healer's hand: a sharp down stroke that lands on the beat, with a softer one between. 0 = up, 1 = down."""
    x = clock.beats(t) % 1.0; return math.exp(-((x if x < .5 else x - 1) / .17) ** 2) + .42 * math.exp(-((x - .5) / .13) ** 2)


def pose(k, t):
    p = person(k); b = math.sin(2 * math.pi * (t / (3.9 + .23 * k) + k * .37)); sway = smooth(5.0, 7.0, t) if k == 5 else smooth(8.0, 11.0, t)
    if t < 45:
        q = dict(SIT[k]); s = beat(t / 2, 0) * sway * (1 if k == 5 else .55 + .1 * (k % 4)) * (1 if k not in (3, 8) else .45); ti, sp = np.array(q["tilt"], float), np.array(q["spine"], float); ti += (0, 2.0 * s, 0); sp += (1.2 * b, 3.2 * s, 1.6 * s); q["tilt"], q["spine"] = tuple(ti), tuple(sp); h = np.array(q["hips"], float); h[0] += .010 * s; q["hips"] = tuple(h); sh = q.get("shrug", (0, 0)); q["shrug"] = (sh[0] + 1.6 * b, sh[1] + 1.6 * b)
        l = look(k, t); l[2] += -3.5 * s; q["look"] = tuple(l)
        if k == 5:
            d = shake(t); hr = np.array(q["handR"]) + (.004 * wander(t, 3), .018 * d - .01, .030 - .072 * d); q["handR"] = tuple(hr); f = np.array(q["fingersR"], float) + (0, .10 * d, .28 - .62 * d); q["fingersR"] = tuple(f); q["look"] = tuple(np.array(q["look"]) + (0, 1.2 - 2.4 * d * .8, 0))
        return q
    st = standing(k, t); q = smoother(62.9 + .10 * (k % 3), 64.5 + .15 * (k % 3), t)
    if q <= 0:
        return st
    e = dict(TOGETHER[k]); sp = np.array(e["spine"], float) + (1.3 * b, 1.0 * wander(t, k), 0); e["spine"] = tuple(sp); sun = (60, 42, 5.5); e["look"] = tuple(aim(k, t, US if k == 5 else sun) + np.array([1.5 * wander(t, 50 + k, .2), 1.2 * wander(t, 60 + k, .2) + (0 if k == 5 else 3), 2 * wander(t, 70 + k, .15)]))
    if q >= 1:
        return e
    m = lerp(st, e, q); hp = np.array(m["hips"]); hp[1] -= .10 * math.sin(math.pi * q); m["hips"] = tuple(hp); ti = np.array(m["tilt"], float); ti[0] += 26 * math.sin(math.pi * q); m["tilt"] = tuple(ti); return m


def standing(k, t):
    """On their feet, 58 to 63 s: weight goes from foot to foot on the beat."""
    p = person(k); r = np.random.default_rng(k + 900); amp = {5: .8, 4: 1.2, 3: 1.1, 2: 1.0, 6: .6, 7: .5, 8: 1.3, 9: .7}[k]; s = beat(t, .1 * (k % 3)) ; w = .090; bounce = abs(math.cos(math.pi * clock.beats(t))) * .020 * amp; b = math.sin(2 * math.pi * (t / 1.9 + k * .3))
    hip = np.array([.052 * s * amp, .01, .905 - .012 * (1 - s * s) - bounce]); q = P(hips=tuple(hip), tilt=(3, -4.0 * s * amp, 5 * s * amp), spine=(-2 + 1.5 * b, 6.0 * s * amp, -7 * s * amp), kneeR=(.22, 1, 0), kneeL=(-.22, 1, 0), toeR=(.22, 1, 0), toeL=(-.22, 1, 0))
    for S, x in (("R", 1), ("L", -1)):
        up = max(0, -s * x) ** 1.5 * amp; a = math.radians(-26 * up); q["foot" + S] = (x * (w + .02), .02 * (k % 2) * x - .012, .075 + .040 * up); q["toe" + S] = (x * .22 * math.cos(a), math.cos(a), math.sin(a)); q["sole" + S] = (0, -math.sin(a), math.cos(a)); q["toes" + S] = 26 * up
    look_up = {5: (0, .4, 1.1), 4: (.3, 1.6, 2.6), 3: (.6, 1.4, 2.2), 2: (.9, 1.3, 1.9), 6: (-.9, 2.4, 1.9), 7: (-.7, 2.2, 2.1), 8: (-.6, 2.0, 2.9), 9: (0, 2, 2.2)}[k]; q["look"] = tuple(aim(k, t, look_up) + np.array([4 * wander(t, 80 + k, .5), 3 * wander(t, 90 + k, .5), 5 * s * amp * .6]))
    y = 1.42 * 1.0; c = beat(t, .5 + .13 * k)
    if k == 5:                                                                     # claps in front of her chest, laughing
        g = clock.beats(t) % 1.0; o = .5 - .5 * math.cos(2 * math.pi * g); o = o ** .8; hz = 1.16 + .03 * b
        q.update(handR=(.052 + .115 * o, .355, hz), handL=(-.052 - .115 * o, .355, hz), elbowR=(1, -.3, -.7), elbowL=(-1, -.3, -.7), fingersR=(-.10 + .25 * o, .62, .85), fingersL=(.10 - .25 * o, .62, .85), palmR=(-1, .05, .1), palmL=(1, .05, .1), curlR=(.1, .06, .07, .09, .12), curlL=(.1, .06, .07, .09, .12))
    elif k in (4, 8, 3):                                                           # arms up, waving
        a, z = {4: (.30, .52), 8: (.24, .56), 3: (.27, .44)}[k]; q.update(shrug=(16, 16))
        for S, x in (("R", 1), ("L", -1)):
            q["hand" + S] = (x * (a + .05 * c * x), .10 + .05 * b, y + z + .03 * s * x); q["elbow" + S] = (x * 1, .2, -.35); q["fingers" + S] = (x * (.25 + .30 * c * x), .1, 1); q["palm" + S] = (-x * .35, 1, -.1); q["curl" + S] = (.08, .10, .12, .16, .2); q["spread" + S] = 1.
    elif k == 2:                                                                   # one hand out for a butterfly, one on the heart
        q.update(handR=(.30, .46, 1.52 + .02 * b), elbowR=(.9, -.1, -.7), fingersR=(.12, 1, .28), palmR=(-.2, -.25, 1), curlR=(.15, .12, .20, .30, .38), handL=(-.045, .185, 1.27), elbowL=(-1, .0, -.55), fingersL=(1, .10, .22), palmL=(.1, -1, 0), curlL=(.12, .12, .14, .18, .22))
    elif k == 6:                                                                   # 6 and 7 hold each other
        q.update(handL=(-.42, -.02, 1.36), elbowL=(-.6, -.6, -.5), fingersL=(-.8, .45, -.25), palmL=(.3, .3, -1), handR=(.30, .25, 1.72 + .04 * c), elbowR=(1, .1, -.5), fingersR=(.2 + .3 * c, .15, 1), palmR=(-.4, 1, 0), spreadR=1., curlR=(.1, .1, .12, .16, .2), shrug=(10, 4))
    elif k == 7:
        q.update(handR=(.42, .0, 1.28), elbowR=(.6, -.6, -.5), fingersR=(.8, .45, -.25), palmR=(-.3, .3, -1), handL=(-.24, .36, 1.36 + .03 * c), elbowL=(-1, -.2, -.6), fingersL=(-.1, .6, .8), palmL=(.4, 0, .9), curlL=(.15, .18, .22, .28, .34))
    else:
        q.update(handR=(.18, .32, 1.30), handL=(-.18, .32, 1.30), elbowR=(1, -.3, -.6), elbowL=(-1, -.3, -.6), fingersR=(-.3, .4, 1), fingersL=(.3, .4, 1), palmR=(-1, .2, 0), palmL=(1, .2, 0))
    return q


def world(k, t):
    """Bone matrices in the room at film time t."""
    M = place(k, t); return np.einsum("ij,njk->nik", M, matrices(solve(person(k), pose(k, t))))


def face(k, t):
    """Weights of the face's shape keys: jaw, smile, blink, brow, oo."""
    r = np.random.default_rng(k * 17); v = dict(jaw=0., smile=0., blink=0., brow=0., oo=0.); tb = r.uniform(.4, 2.5)
    while tb < 71:
        d = abs(t - tb)
        if d < .14:
            v["blink"] = 1 - smooth(.03, .14, d)
        tb += r.uniform(2.2, 5.6)
    if k == 5 and t < 21.5:                                                        # sings: long open vowels over the beat
        on = smooth(4.9, 5.2, t) * (1 - smooth(20.4, 21.2, t)); x = clock.beats(t) / 2; n = int(math.floor(x)); u = x - n; q = np.random.default_rng(n + 300); a, o = q.uniform(.45, .95), q.uniform(0, .75); a2, o2 = np.random.default_rng(n + 301).uniform(.45, .95), np.random.default_rng(n + 301).uniform(0, .75); m = smooth(.72, 1, u); shut = 1 - .75 * math.exp(-((u - .84) / .07) ** 2); breath = 1 if n % 4 != 3 else 1 - .8 * smooth(.45, .6, u) * (1 - smooth(.85, 1, u))
        v["jaw"] = on * (a + (a2 - a) * m) * shut * breath * (.86 + .14 * math.sin(2 * math.pi * 5.2 * t) * smooth(.2, .4, u)); v["oo"] = on * (o + (o2 - o) * m) * .7; v["smile"] = -.10 * v["oo"] + .15 * smooth(2.7, 3.4, t) * (1 - on * .5); v["brow"] = .35 * on * (.5 + .5 * math.sin(x * 1.7)) + .2
    elif t < 45:
        v["smile"] = .22 * wander(t, 30 + k, .15) + {3: .7 * smooth(3.7, 4.2, t) * (1 - smooth(5.4, 6.2, t)), 4: .8 * smooth(3.4, 3.9, t) * (1 - smooth(4.9, 5.6, t)), 2: .7 * smooth(3.5, 4.0, t) * (1 - smooth(5, 6, t)), 6: .5 * smooth(5.4, 6.2, t)}.get(k, .3 * smooth(5.2, 6.2, t)) + .75 * smooth(9, 12.5, t); v["brow"] = .8 * smooth(11, 12.5, t) * (.7 + .3 * wander(t, 20 + k, .2)); v["jaw"] = .28 * smooth(12, 14.5, t) * (.6 + .4 * wander(t, 40 + k, .2))
    else:
        L = 1 - smooth(63.2, 65.5, t); lau = L * (.62 + .28 * math.sin(2 * math.pi * 4.1 * t + k) * smooth(0, .5, math.sin(t * 2.2 + k)) + .12 * wander(t, k, .8)); v["jaw"] = lau * (.95 if k != 9 else .6) + .10 * (1 - L); v["smile"] = .95 if k != 5 else .30; v["smile"] *= .8 + .2 * L; v["brow"] = .45 * L + .15; v["blink"] = max(v["blink"], .22 * L)
    return {n: float(x) for n, x in v.items()}


HEART = np.array([-.012, .035, 1.325])


def chest(k, t, out=0.):
    """The middle of the heart in the room, metres. out = metres in front of it."""
    p = person(k); c = np.array([HEART[0] * p.wx, HEART[1] * p.wy + out, p.Z(HEART[2])]); W = world(k, t)[IX["chest"]]; return W[:3, :3] @ c + W[:3, 3]


def heart(t):
    """How bright every heart is, 0 to 1: all together on the beat."""
    on = max(smooth(15.4, 15.9, t) * (1 - smooth(18.2, 18.9, t)), smooth(58.1, 58.5, t) * (1 - smooth(62.4, 63.2, t))); return on * (.40 + .60 * clock.pulse(t, 1, .16, .62))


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
    r = np.random.default_rng(int(t / .62 + k * .37) * 31 + k); y += r.normal(0, .9); p += r.normal(0, .6); return max(-26, min(26, y)), max(-16, min(16, p))
