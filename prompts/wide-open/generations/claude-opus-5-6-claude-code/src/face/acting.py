"""Who feels what when: strengths of the muscles over film time. Numbers only, no Blender."""
import math, os
import numpy as np

# time: {muscle: strength}. Between two rows every muscle eases over; what a row leaves out is 0.
US = [
    (49.0, dict(close=.95, brow_r=.10, brow_l=.04, down=.03, smile_r=.17, smile_l=.12, squint=.08)),
    (52.6, dict(close=.95, brow_r=.10, brow_l=.04, down=.03, smile_r=.17, smile_l=.12, squint=.08)),                                             # quiet and curious
    (55.36, dict(close=.05, brow_r=.80, brow_l=.72, wide=.50, jaw=.42, smile_r=.62, smile_l=.52, teeth=.50, cover=.3)),
    (55.70, dict(brow_r=.66, brow_l=.57, jaw=.62, smile_r=1.0, smile_l=.88, teeth=.66, squint=.16, cover=.7, wide=.06)),       # and that is a joy: cheeks, lids, open mouth
    (56.10, dict(brow_r=.57, brow_l=.49, jaw=.70, smile_r=1.08, smile_l=.95, teeth=.72, squint=.36, cover=.8)),                  # lead, 20:01: laughing eyes, lower lids up. They were wide open before, which looked startled
    (56.50, dict(brow_r=.45, brow_l=.39, jaw=.50, smile_r=1.05, smile_l=.94, teeth=.62, squint=.46, cover=.7)),
    (56.80, dict(brow_r=.24, brow_l=.20, jaw=.36, smile_r=.70, smile_l=.62, teeth=.35, squint=.38, pucker=.25, cover=.4)),
    (57.15, dict(brow_r=.16, brow_l=.12, jaw=.42, smile_r=.28, smile_l=.26, pucker=.72, down=.35, close=.05)),  # to the rim
    (57.6, dict(brow_r=.10, brow_l=.10, jaw=.46, smile_r=.22, smile_l=.20, pucker=.80, down=.55, close=.05)),
    (59.0, dict(brow_r=.10, brow_l=.10, jaw=.46, smile_r=.22, smile_l=.20, pucker=.80, down=.55, close=.05)),
]
WARM = [                                                                                                      # 52.6 to 55.5 s in one movement (monotone curves through these rows): calm, she knows us, a closed smile grows, opens with the teeth in it, bursts
    (52.6, dict(close=.95, brow_r=.10, brow_l=.05, down=.03, smile_r=.17, smile_l=.13, squint=.08)),
    (53.3, dict(close=.95, brow_r=.11, brow_l=.09, down=.01, smile_r=.21, smile_l=.19, squint=.06)),
    (53.8, dict(close=.95, brow_r=.17, brow_l=.15, smile_r=.36, smile_l=.33, squint=.14)),
    (54.2, dict(close=.95, brow_r=.22, brow_l=.20, smile_r=.60, smile_l=.56, squint=.20)),
    (54.5, dict(close=.90, brow_r=.27, brow_l=.25, smile_r=.77, smile_l=.72, squint=.23, teeth=.12, cover=.2)),
    (54.7, dict(close=.52, brow_r=.33, brow_l=.31, smile_r=.84, smile_l=.78, squint=.23, teeth=.50, cover=.45)),
    (54.9, dict(close=.16, brow_r=.42, brow_l=.39, smile_r=.88, smile_l=.81, squint=.20, teeth=.66, cover=.6, jaw=.07)),
    (55.15, dict(close=.0, brow_r=.56, brow_l=.51, smile_r=.91, smile_l=.83, squint=.16, teeth=.68, cover=.62, jaw=.20, wide=.10)),
    (55.40, dict(close=.0, brow_r=.69, brow_l=.61, smile_r=.93, smile_l=.84, squint=.10, teeth=.67, cover=.63, jaw=.42, wide=.20)),
]
STRANGER = [
    (2.5, dict(close=1, smile_r=.12, smile_l=.12, brow_r=.05)),
    (3.40, dict(close=1, smile_r=.22, smile_l=.20, brow_r=.08, brow_l=.07, squint=.06)),
    (3.72, dict(close=1, worry=.10, smile_r=.24, smile_l=.21, brow_r=.12, brow_l=.10, squint=.05)),
    (4.02, dict(close=1, worry=.50, smile_r=.46, smile_l=.46, brow_r=.62, brow_l=.56, squint=.02, wide=.42, cheek_r=.14, cheek_l=.09)),       # he finds us: for a moment the brows go up and the eyes open
    (4.46, dict(close=1, worry=.44, smile_r=.95, smile_l=1.0, brow_r=.32, brow_l=.29, squint=.34, wide=.14, joy=.90, cheek_r=.72, cheek_l=.54)),                # and it becomes a warm closed smile, more on his right: cheeks and lower lids come up with it. A small nod
    (4.85, dict(close=1, worry=.38, smile_r=.92, smile_l=.96, brow_r=.27, brow_l=.24, squint=.31, wide=.12, joy=.80, cheek_r=.66, cheek_l=.49)),
    (5.45, dict(close=1, worry=.12, smile_r=.56, smile_l=.48, brow_r=.16, brow_l=.15, squint=.18, cheek_r=.20, cheek_l=.14)),
    (6.5, dict(close=1, smile_r=.18, smile_l=.16, brow_r=.05)),
    # late: the warm closed smile of 4.4 s is his home. It opens a little (upper teeth only), one short real laugh, and beside us it is soft again
    # since 19:20 the dance has the smile of the muscle "joy": lips one curve, corners high, cheeks and lower lids up, the inner ends of the brows a little raised. The laugh swells and settles
    (57.5, dict(close=1, worry=.40, smile_r=.92, smile_l=.88, brow_r=.36, brow_l=.34, squint=.28, joy=.12)),
    (58.4, dict(close=.6, worry=.48, smile_r=.96, smile_l=.92, teeth=.30, jaw=.12, cover=.45, brow_r=.40, brow_l=.38, squint=.28, joy=.24)),
    (58.95, dict(worry=.54, smile_r=1.00, smile_l=.96, teeth=.54, jaw=.38, cover=.46, brow_r=.43, brow_l=.41, squint=.30, joy=.40)),       # everybody on their feet: he laughs with his whole face
    (59.45, dict(worry=.55, smile_r=1.03, smile_l=.98, teeth=.57, jaw=.48, cover=.50, brow_r=.46, brow_l=.43, squint=.33, joy=.42)),
    (60.05, dict(worry=.52, smile_r=.98, smile_l=.94, teeth=.50, jaw=.27, cover=.46, brow_r=.40, brow_l=.38, squint=.29, joy=.34)),
    (60.45, dict(worry=.52, smile_r=.98, smile_l=.94, teeth=.50, jaw=.27, cover=.46, brow_r=.40, brow_l=.38, squint=.29, joy=.34)),
    (60.85, dict(worry=.56, smile_r=1.06, smile_l=1.0, teeth=.62, jaw=.60, cover=.55, brow_r=.50, brow_l=.47, squint=.36, joy=.44)),       # a second of laughter
    (61.25, dict(worry=.56, smile_r=1.05, smile_l=1.0, teeth=.60, jaw=.54, cover=.54, brow_r=.48, brow_l=.45, squint=.37, joy=.44)),
    (61.80, dict(worry=.50, smile_r=.98, smile_l=.94, teeth=.48, jaw=.25, cover=.45, brow_r=.39, brow_l=.37, squint=.29, joy=.34)),
    (62.40, dict(worry=.55, smile_r=1.02, smile_l=.98, teeth=.55, jaw=.42, cover=.48, brow_r=.45, brow_l=.43, squint=.32, joy=.42)),
    (63.00, dict(worry=.50, smile_r=.99, smile_l=.95, teeth=.50, jaw=.30, cover=.46, brow_r=.41, brow_l=.39, squint=.30, joy=.37)),
    (63.75, dict(close=.4, worry=.36, smile_r=.95, smile_l=.91, teeth=.30, jaw=.10, cover=.46, brow_r=.37, brow_l=.35, squint=.27, joy=.21)),
    (64.5, dict(close=.95, worry=.26, smile_r=.90, smile_l=.86, brow_r=.34, brow_l=.32, squint=.27, joy=.15)),
    (65.15, dict(worry=.38, smile_r=.92, smile_l=.88, teeth=.45, jaw=.18, cover=.50, brow_r=.38, brow_l=.36, squint=.31, joy=.28)),       # he has our hand
    (65.75, dict(worry=.42, smile_r=.95, smile_l=.91, teeth=.48, jaw=.24, cover=.48, brow_r=.40, brow_l=.38, squint=.32, joy=.32)),
    (66.20, dict(worry=.48, smile_r=.99, smile_l=.95, teeth=.52, jaw=.34, cover=.48, brow_r=.43, brow_l=.41, squint=.34, joy=.38)),       # we look up at him: he laughs quietly with us
    (66.65, dict(worry=.46, smile_r=.98, smile_l=.94, teeth=.50, jaw=.26, cover=.47, brow_r=.41, brow_l=.39, squint=.34, joy=.36)),
    (67.25, dict(close=.95, worry=.32, smile_r=.93, smile_l=.89, brow_r=.36, brow_l=.34, squint=.30, joy=.20)),                            # soft, from the eyes
    (68.45, dict(close=1, worry=.26, smile_r=.86, smile_l=.82, brow_r=.32, brow_l=.30, squint=.25, joy=.10)),
    (69.05, dict(worry=.36, smile_r=.92, smile_l=.88, teeth=.46, jaw=.26, cover=.46, brow_r=.48, brow_l=.46, squint=.24, wide=.05, joy=.32)),       # it flies: he looks after it, glad
    (70.3, dict(worry=.36, smile_r=.92, smile_l=.88, teeth=.46, jaw=.20, cover=.46, brow_r=.43, brow_l=.41, squint=.26, wide=.03, joy=.32)),
]


def _at(rows, t):
    if t <= rows[0][0]:
        return dict(rows[0][1])
    for (a, A), (b, B) in zip(rows, rows[1:]):
        if t <= b:
            x = (t - a) / (b - a); x = x * x * (3 - 2 * x); return {k: A.get(k, 0) * (1 - x) + B.get(k, 0) * x for k in set(A) | set(B)}
    return dict(rows[-1][1])


def _curve(x, y):
    """a smooth curve through the points that never swings beyond them"""
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = d[:-1] * d[1:] > 0; a, b = np.where(ok, d[:-1], 1), np.where(ok, d[1:], 1); m[1:-1] = np.where(ok, (w1 + w2) / (w1 / a + w2 / b), 0); m[-1] = d[-1]

    def f(t):
        i = min(len(h) - 1, max(0, int(np.searchsorted(x, t, "right")) - 1)); u = (t - x[i]) / h[i]; return (1 + 2 * u) * (1 - u) ** 2 * y[i] + u * (1 - u) ** 2 * h[i] * m[i] + u * u * (3 - 2 * u) * y[i + 1] + u * u * (u - 1) * h[i] * m[i + 1]
    return f


def _warm():
    """the rows of WARM, then samples of the laugh itself, so that both are one curve"""
    rows = WARM + [(x, _at(US, x)) for x in (55.62, 55.66, 55.70)]; ks = sorted({k for _, r in rows for k in r}); T = [r[0] for r in rows]; return {k: _curve(T, [r[1].get(k, 0) for r in rows]) for k in ks}


_W = {}


def _us(t):
    if not WARM[0][0] < t < 55.66:
        return _at(US, t)
    _W.update(_W or _warm()); return {k: float(f(t)) for k, f in _W.items()}


def _wave(t, s, rate):
    r = np.random.default_rng(s); return sum(math.sin(6.2832 * rate * r.uniform(.5, 1.6) * t + r.uniform(0, 6.28)) for _ in range(4)) / 4


BLINKS = {"us": [], "stranger": [3.52, 5.28, 60.30, 63.30, 67.50, 68.52]}


def face(who, t):
    v = _us(t) if who == "us" else _at(STRANGER, t)
    for i, k in enumerate(("brow_r", "brow_l", "smile_r", "smile_l", "squint", "jaw")):                       # a living face is never quite still
        v[k] = v.get(k, 0) + .022 * _wave(t, i + 20, 1.1) * (1 if k != "jaw" else .7)
    if who == "us" and 55.6 < t < 56.8:                                                                      # a laugh that shakes a little
        k = math.sin(math.pi * (t - 55.6) / 1.2); v["jaw"] += .055 * k * math.sin(6.2832 * 4.4 * t); v["squint"] += .03 * k * math.sin(6.2832 * 4.4 * t + .6)
    if who == "stranger" and 60.4 < t < 61.6:                                                                # laughter shakes
        k = math.sin(math.pi * (t - 60.4) / 1.2) ** 2; v["jaw"] += .07 * k * math.sin(6.2832 * 4.6 * t); v["squint"] += .04 * k * math.sin(6.2832 * 4.6 * t + .6)
    if who == "stranger" and 65.9 < t < 67.1:                                                                # and a little beside us
        k = math.sin(math.pi * (t - 65.9) / 1.2) ** 2; v["jaw"] += .035 * k * math.sin(6.2832 * 4.6 * t); v["squint"] += .02 * k * math.sin(6.2832 * 4.6 * t + .6)
    if who == "stranger" and 57.5 < t < 63.5:                                                                 # the laugh goes with the music: on every beat the mouth, the cheeks and the lower lids a little more
        k = beat(t)[1]; v["jaw"] += .09 * k; v["smile_r"] += .03 * k; v["smile_l"] += .03 * k; v["squint"] += .05 * k; v["joy"] = v.get("joy", 0) + .05 * k; v["brow_r"] += .07 * k; v["brow_l"] += .07 * k
        k = glance(t)[0]; v["squint"] -= .16 * k; v["wide"] = v.get("wide", 0) + .16 * k; v["brow_r"] += .12 * k; v["brow_l"] += .12 * k     # open eyes for the others
    b = 0
    for c in BLINKS[who]:
        q = .7 if who == "stranger" and c > 45 else 1.; d = (t - c) / ((.055 if t < c else .11) * q); b = max(b, math.exp(-abs(d) ** 2.6))
    if who == "stranger" and 64.8 < t < 65.8:                                                                  # he looks down at our hands: the lids go half way with the eyes
        f = lambda a, b_: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - a) / (b_ - a)))); b = max(b, .34 * f(64.86, 65.02) * (1 - f(65.52, 65.68)))
    v["seal"] = v.get("close", 0) * .5 * (v.get("smile_r", 0) + v.get("smile_l", 0)); v["cheek_r"], v["cheek_l"] = v.get("cheek_r", v.get("joy", 0)), v.get("cheek_l", v.get("joy", 0)); v["joy"] = v.get("joy", 0) * (1 - .8 * v.get("close", 0))
    v["blink"] = b; v["blinkmid"] = 4 * b * (1 - b); v["wide"] = v.get("wide", 0) * (1 - b); return v


def tip(t):
    """our head tips a few degrees to the side and back as we laugh: 4x4 in the space of the head, about a point behind the nose"""
    f = lambda a, b: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - a) / (b - a)))); k = f(55.3, 55.8) * (1 - f(56.55, 57.0)); r, n = math.radians(5.5 * k + .8 * _wave(t, 90, .5)), math.radians(2.5 * k); R = np.eye(4); c, s, d, e = math.cos(r), math.sin(r), math.cos(n), math.sin(n)
    R[:3, :3] = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ np.array([[1, 0, 0], [0, d, -e], [0, e, d]]); p = np.array([0, -.01, -.045]); R[:3, 3] = p - R[:3, :3] @ p; return R


STEP2 = not os.environ.get("FACE_OLD")                                                               # the new dance is in the film since 22 December, 19:46 (until then a file out/face/step2 switched it on; that folder is not in the project copy, so a restored project would have lost it)
GLANCES = [(58.72, 59.20, 15.), (62.00, 62.52, 13.)]                                                          # the eyes go, the eyes come back, degrees the head goes with them


def glance(t):
    """in the dance he looks across the circle to the others and back to us: share of the eyes 0 to 1, turn of the head in degrees to his right. The head comes a little later and more slowly"""
    f = lambda a, b: (lambda x: x * x * x * (10 - 15 * x + 6 * x * x))(min(1, max(0, (t - a) / (b - a)))); return (0., 0.) if not STEP2 else (sum(f(a, a + .11) * (1 - f(b, b + .12)) for a, b, _ in GLANCES), sum(d * f(a + .03, a + .33) * (1 - f(b + .03, b + .40)) for a, b, d in GLANCES))


def beat(t):
    """how much the dance has him, 0 to 1, and the swell on every beat of the music"""
    import clock
    k = STEP2 * clock.smoother(57.75, 58.45, t) * (1 - clock.smoother(62.65, 63.35, t)); return k, k * clock.pulse(t) if k else 0.


def moves(t):
    """what his head does on top of the baked dance, degrees: nod (+ down) on the beat, turn to his right"""
    import clock
    k = beat(t)[0]; return -2.0 * k * math.cos(2 * math.pi * (t / clock.MUSIC - .08)), glance(t)[1]


def nod(t):
    """the stranger's small nod as he sees us, degrees: down, up, and once more, less"""
    g = lambda c, w: math.exp(-((t - c) / w) ** 2); return 6.0 * g(4.19, .13) - 1.6 * g(4.38, .10) + 3.0 * g(4.54, .12)


def gaze(who, t):
    """point the eyes look at, metres in the space of the head"""
    if who == "us":
        k = (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - 53.12) / .10))); return (.030 * (1 - k), .23, -.022 - .030 * (1 - k))        # first into the brew, then she finds us
    return (0, 1.05, -.02)


def target(t):
    """where the stranger's eyes rest, in the room: the healer's side of the circle, us, our hand, us again"""
    import eyes
    e = np.array(eyes.eye(t)["m"], float)[:3, 3]; ss = lambda a, b: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - a) / (b - a))))
    if t < 45:
        k = ss(3.46, 3.60) * (1 - ss(5.22, 5.36)); return np.array([0, 3.7, .75]) * (1 - k) + e * k
    k = glance(t)[0]; e = e * (1 - k) + np.array([-.98, .25, 1.40]) * k                                                                                                       # in the dance twice a look across the circle, and back to us
    k = ss(64.88, 65.0) * (1 - ss(65.55, 65.68)); p = e * (1 - k) + np.array([.40, .32, .56]) * k; k = ss(67.44, 67.56); p = p * (1 - k) + np.array([-.02, .40, .53]) * k          # us, our hand, us, the butterfly on our cup
    k = ss(68.32, 69.1); return p * (1 - k) + np.array([.80, 3.6, 1.45]) * k                                                                                                   # and out after it


def flick(t, who):
    """the tiny jumps of living eyes, as a share of the distance"""
    s = 0 if who == "us" else 50; step = .37; i = math.floor(t / step + .2 * math.sin(t * 1.3)); a = np.random.default_rng(int(i) + 1000 + s).normal(0, .010, 2); b = np.random.default_rng(int(i) + 1001 + s).normal(0, .010, 2); x = (t / step + .2 * math.sin(t * 1.3)) - i; k = min(1, max(0, (x - .92) / .08)); p = a + (b - a) * k * k * (3 - 2 * k); return np.array([p[0], 0, p[1] * .6])
