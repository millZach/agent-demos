"""Where everything is in the space part. Only numpy. EARTH coordinates = the film's room coordinates (maloca in the middle, +y ahead, z up).
The scene itself is built with its zero point in the star flight (O), so that the hand is exact there: scene = earth - O.
  eye(t)      -> same dict as eyes.eye(t), in SCENE coordinates
  river       -> sampled centre line with frame: R.s, R.p (scene), R.t, R.n (up from the water), R.b (right), R.w (half width)
  hand / flower / butterfly times are all here too"""
import math, os, sys
import numpy as np
for q in ("/root/work/wideopen/src", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")):
    if os.path.isdir(q): sys.path.insert(0, q)
import clock, eyes
from clock import smooth, smoother, BEAT, BAR, T

B = lambda n: n * BEAT                       # film time of beat n on the old grid. Beat 64 = 28.029, the drop
M_ = lambda k: 64 * BEAT + k * clock.MUSIC / 2          # film time of the k-th half beat of the music since the drop
LATE = 7 / 3                                 # since 22 Dec, 17:52 this part is 2.3333 s longer: hand, giant and last star play as before, only this much later
WATER = -2.2


def spline(x, y):
    """Natural cubic spline through keys (y may have columns)."""
    x = np.asarray(x, float); y = np.asarray(y, float); y = y.reshape(len(x), -1); n = len(x); h = np.diff(x)
    A = np.zeros((n, n)); r = np.zeros_like(y); A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, r)

    def at(t):
        t = np.atleast_1d(np.asarray(t, float)); i = np.clip(np.searchsorted(x, t, side="right") - 1, 0, n - 2); a = (x[i + 1] - t)[:, None]; b = (t - x[i])[:, None]; H = h[i][:, None]
        return (M[i] * a**3 + M[i + 1] * b**3) / (6 * H) + (y[i] / H - M[i] * H / 6) * a + (y[i + 1] / H - M[i + 1] * H / 6) * b
    return at


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- the river, on the ground and up
GROUND = [(-2300, -1500), (-1500, -1250), (-1000, -760), (-620, -640), (-400, -330), (-150, -230), (-72, -60), (-52, 28), (0, 56), (52, 28), (76, -60), (170, -200), (360, -190), (470, 10), (430, 170), (250, 262), (95, 345),
          (12, 470), (30, 620), (112, 760), (122, 900), (48, 1030), (4, 1160), (34, 1300), (40, 1430)]
SKY = [(24, 1570, 4), (58, 1770, 52), (100, 1970, 178), (140, 2120, 390), (165, 2215, 640), (155, 2262, 880), (115, 2262, 1085), (40, 2185, 1290), (-60, 2010, 1470), (-190, 1740, 1610), (-318, 1360, 1720), (-312, 800, 1860), (-216, 0, 2010), (-72, -1200, 2160), (142, -2800, 2150)]          # the last four stand on the belt of the room's sky (river/env.py), as seen from the roof: it blooms into our river


class R: pass


def _river():
    c = np.array([(a, b, WATER) for a, b in GROUND] + SKY, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1) ** .75)]
    g = np.linspace(0, d[-1], 40000); p = spline(d, c)(g)
    ground = g < d[len(GROUND) - 1]; p[ground, 2] = WATER
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; S = np.arange(0, s[-1], 1.0); p = np.stack([np.interp(S, s, p[:, k]) for k in range(3)], 1)
    k = np.ones(41) / 41; p = np.stack([np.convolve(np.pad(p[:, j], 20, mode="reflect", reflect_type="odd"), k, "valid") for j in range(3)], 1)
    R.lift = float(np.interp(d[len(GROUND) - 1], g, s)) + 40                             # here the river leaves the land

    def frame(p):
        t = unit(np.gradient(p, axis=0)); n = np.zeros_like(p); n[0] = (0, 0, 1)
        for i in range(1, len(p)):
            v = n[i - 1] - t[i] * (n[i - 1] @ t[i]); n[i] = v / np.linalg.norm(v)
        return t, n, np.cross(t, n)
    t, n, b = frame(p); R.fly = R.lift + 950                                                 # middle of the star flight
    w = np.clip((S - (R.fly - 330)) / 160, 0, 1) * np.clip((R.fly + 900 - S) / 400, 0, 1); w = w * w * (3 - 2 * w); q = S - R.fly
    calm = .42 + .58 * smoothv(110, 380, q); p = p + b * (w * calm * (7.0 * np.sin(2 * np.pi * q / 185 + .4) + 6 * np.sin(2 * np.pi * q / 420)))[:, None] + n * (w * .45 * np.sin(2 * np.pi * q / 118 + 1.0))[:, None]
    t, n, b = frame(p); i = int(R.fly); side = np.array([t[i, 1], -t[i, 0], 0]); side /= np.linalg.norm(side); a = math.atan2(-(n[i] @ side), b[i] @ side) * smoothv(R.lift - 100, R.fly - 200, S)[:, None]          # the stream turns about itself on the way up, so that we need not roll over to lie on it
    n, b = n * np.cos(a) + b * np.sin(a), b * np.cos(a) - n * np.sin(a)
    R.n0 = n.copy()
    # lean into the bends
    cur = np.gradient(t, axis=0); side = np.einsum("ij,ij->i", cur, b); lean = np.convolve(np.arctan(side * 45**2 / 26), np.ones(31) / 31, "same") * w * calm; lean = np.clip(lean, -.6, .6)
    n, b = n * np.cos(lean)[:, None] + b * np.sin(lean)[:, None], b * np.cos(lean)[:, None] - n * np.sin(lean)[:, None]
    R.s, R.p, R.t, R.n, R.b = S, p, t, n, b
    near = np.exp(-((S - R.lift) / 500) ** 2)
    R.w = 41 + 9 * np.sin(S / 210) * smoothv(900, 1300, S) + 14 * near - 21 * w + 26 * smoothv(R.fly + 700, R.fly + 1600, S)
    R.w = np.maximum(R.w, 18)


def smoothv(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


_river()


def at(s, k="p"):
    a = getattr(R, k); return np.array([np.interp(s, R.s, a[:, j]) for j in range(3)])


# ---------------------------------------------------------------- how fast we go along it
_g = np.arange(29.0, 38.6, 1 / 480)
SPEED = [(29.0, 12), (29.3, 17), (29.8, 34), (30.4, 52), (31.2, 62), (31.9, 66), (32.35, 105), (32.75, 590), (33.1, 1720), (33.5, 2050), (33.85, 1700), (34.2, 960), (34.55, 330), (34.8, 105), (35.05, 52), (35.35, 44), (36.23, 42), (36.93, 46), (37.43, 54), (38.6, 60)]          # metres a second along our whole way; it only grows until the river of stars has us
_v = _soft = np.exp(eyes._pchip([k[0] for k in SPEED], [math.log(k[1]) for k in SPEED])(_g))
_w = np.exp(-.5 * (np.arange(-96, 97) / 480 / .07) ** 2); _v = np.convolve(np.pad(_v, 96, mode="edge"), _w / _w.sum(), "valid")          # no corners in the speed
_S = np.r_[0, np.cumsum((_v[1:] + _v[:-1]) / 2 / 480)]; _S += R.fly - np.interp(33.3 + LATE, _g, _S)

def along(t):
    return float(np.interp(t, _g, _S))


def speed(t):
    return float(np.interp(t, _g, _v))


O = at(R.fly) + at(R.fly, "n") * 1.0       # scene zero
R.p = R.p - O
EARTH = -O                                     # where the maloca's floor middle lands in the scene
FLOWER_T = 35.42 + LATE                               # we pass through its heart
FLOWER_S = along(FLOWER_T)

# ---------------------------------------------------------------- our eyes
# Up out of the roof with the room's own eyes until T_OFF, then one curve through these points (x, y, z on the land): on upwards and back over the trees, round in a wide swing, forward past the house and along the river until
# we are over the place where it leaves the land. How far we are on the curve comes from the one speed curve above, so nothing ever stops or jumps.
T_OFF, MEET = 29.30, (33.20, 33.62)
WAY = [(0, -1.5, 14), (-1, -6, 21.5), (-5, -21, 30), (-10, -48, 36), (-13, -84, 40), (-6, -115, 43), (14, -130, 46), (33, -116, 49), (43, -78, 51), (49, 20, 54), (54, 190, 56), (58, 440, 57), (60, 720, 55), (60, 960, 50)]
_h = eyes._pchip([31.0, 33.2, 33.5, 33.9, 34.25, 34.55, 34.8, 35.0, 35.33, 36.1, 36.45, 36.78, 37.1, 37.43, 37.753, 38.6], [60, 52, 42, 27, 12, 3.6, 1.1, .40, .305, .325, 1.5, 5.2, 11, 17, 23, 32])
_x = eyes._pchip([31.0, 33.9, 34.4, 34.8, 36.13, 36.63, 37.33, 38.6], [0, 5, 2.0, 1.0, -.15, -.1, 0, 0])


def _river_way(t):
    s = along(t); wide = .30 * speed(t) * (1 - smooth(34.2, 34.8, t)); line = at(s) if wide <= 0 else sum(at(s + wide * k) * (1 - abs(k) * .8) for k in np.linspace(-1, 1, 11)) / sum(1 - abs(k) * .8 for k in np.linspace(-1, 1, 11)); return line + at(s, "n0") * float(_h(t)) * (1 - smooth(34.2, 34.7, t)) + at(s, "n") * float(_h(t)) * smooth(34.2, 34.7, t) + at(s, "b") * float(_x(t))


_OLD = eyes.eye(T_OFF)["pos"][2] > 30             # the first, fast launch: replaced here by a gentle one until src/eyes.py has its own


def _room(t):
    """Our eyes on the way up through the roof."""
    p = np.array(eyes.eye(t)["pos"], float)
    if _OLD: p[2] = .86 + 5.64 * (max(0, t - 28.03) / 1.27) ** 3.83
    return p


def _way():
    e = _room; p0 = e(T_OFF); d0 = (e(T_OFF) - e(T_OFF - .02)) / .02
    ends = [_river_way(t) + O for t in np.arange(33.42, 33.80, .06)]; p = np.array([p0 - unit(d0) * 1.5, p0, p0 + unit(d0) * 2.5] + [np.array(q, float) + (0, 0, p0[2] - 6.5) * np.array([1, 1, max(0, 1 - i / 6)]) for i, q in enumerate(WAY)] + ends)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .6)]; g = np.linspace(0, d[-1], 60000); q = spline(d, p)(g); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s0 = np.interp(d[1], g, s); s1 = np.interp(d[-len(ends)], g, s)
    # the curve is a little longer or shorter than the speed curve wants: the difference is shared out where we are fast
    want = along(33.42) - along(T_OFF); more = (s1 - s0) - want; f = lambda t: s0 + along(t) - along(T_OFF) + more * smoother(31.9, 33.42, t); return s, q, f, more


_wy = {}


def _free(t):
    if not _wy: _wy["s"], _wy["q"], _wy["f"], _wy["more"] = _way()
    x = _wy["f"](t); return np.array([np.interp(x, _wy["s"], _wy["q"][:, j]) for j in range(3)])


# From the lake to the place where the river lifts (frames 1936 to 2031) we fly on one even curve: it starts and ends with the place, speed and pull of the old way, gains speed evenly, and rises in a soft arc to 122 m over the water, because
# the land would otherwise rush through the lower part of the picture (1.4 widths a second at 1966). The old way also ran backwards for some frames (2000 to 2004), where its two pieces met. Measure: glide.py, lead/motion.py.
ARC = (32.25, 33.86)          # from, to
ARC_Y, ARC_Z = (-115.74, 57.54, -53.83, 11.16), (65.14, -9.65, 57.37, -185.25)          # how the way ahead and the height differ from the plainest curve between the two ends (metres; bell times 1, x, x^2, x^3 with x from -1 to 1). Found by a search for the calmest land: fit_arc.py, glide.py
_arc = {}


def _over_forest(t):
    a, b = ARC; T = b - a
    if not _arc:
        e = 1 / 240; f = _old_pos; q = lambda x, d: (f(x), (f(x + d) - f(x - d)) / (2 * d), (f(x + d) - 2 * f(x) + f(x - d)) / d ** 2); (p0, v0, a0), (p1, v1, a1) = q(a, e), q(b, e); M = np.array([[1, 1, 1], [3, 4, 5], [6, 12, 20]], float); r = np.stack([p1 - p0 - v0 * T - a0 * T * T / 2, v1 * T - v0 * T - a0 * T * T, a1 * T * T - a0 * T * T]); _arc["c"] = np.concatenate([np.stack([p0, v0 * T, a0 * T * T / 2]), np.linalg.solve(M, r)])
    u = (t - a) / T; x = 2 * u - 1; bell = 64 * (u * (1 - u)) ** 3; more = lambda k: bell * sum(c * x ** i for i, c in enumerate(k)); return sum(c * u ** i for i, c in enumerate(_arc["c"])) + np.array([0, more(ARC_Y), more(ARC_Z)])


def _pos(t):
    return _over_forest(t) if ARC[0] < t < ARC[1] else _old_pos(t)


def _old_pos(t):
    if t <= T_OFF: return _room(t) - O
    k = smoother(*MEET, t); out = 0
    if k < 1: out = out + (_free(t) - O) * (1 - k)
    if k > 0: out = out + _river_way(t) * k
    return out


# looking, first as in the room (yaw, pitch, roll in earth), later in the river's own frame (yaw, pitch against the way ahead)
# 1. from the zenith slowly down to the land (A), 2. on without a stop, up along the river of stars (B, against the way ahead in the river's own frame), 3. into the heart of the last star. turned() gives turns that start and stop softly.
RATE, SOFT = 42.0, 54.0                      # degrees a second at most, and how much that may change in a second. The limit for the whole film is 45 and 60.
DOWN = (29.03, 99.0)                         # start, how far: from 90 to -9 degrees
END = 29.25 + 99.0 / RATE + RATE / SOFT      # when that turn is over (32.385 s). Since 22 Dec, 21:30 it starts .22 s earlier and is a little slower instead (37 degrees a second), so that from 31.7 s on nothing has changed
DOWN_RATE = SOFT / 2 * (END - DOWN[0] - math.sqrt((END - DOWN[0]) ** 2 - 4 * DOWN[1] / SOFT))
UP = 32.30                                   # from here on we look up along the river
LOOK_B = [(30.5, 7, -5, 0), (34.6, 7, -5, 0), (35.1, 11, -6.2, .5), (35.6, 15, -6.2, 1), (38.6, 15, -6.2, 1)]
LENS = [(27, 76), (29.3, 76), (31.0, 78), (34.0, 78), (35.6, 77), (36.5, 75), (37.33, 77), (38.5, 78)]
FOCUS = [(27, 30, 5.6), (31.0, 200, 5.6), (33.8, 300, 8), (34.45, 60, 8), (34.75, 3, 8), (35.0, .75, 8), (35.6, .85, 8), (35.95, 1.4, 8), (36.3, 60, 5.6), (36.83, 60, 5.6), (37.33, 16, 5.6), (37.68, 4, 5.6), (38.5, 4, 5.6)]


def turned(t, t0, angle, rate=RATE, soft=SOFT):
    """How far a turn of `angle` degrees that starts at t0 has come. It speeds up and slows down evenly."""
    v = min(rate, math.sqrt(angle * soft)); a = v / soft; whole = angle / v + a; x = min(max(t - t0, 0), whole)
    return .5 * soft * x * x if x < a else v * (x - a / 2) if x < whole - a else angle - .5 * soft * (whole - x) ** 2


class _Look:
    def __init__(s, keys):
        k = np.array(keys, float); s.g = np.arange(k[0, 0], k[-1, 0], 1 / 240); s.c = [eyes._spring(eyes._pchip(k[:, 0], k[:, j])(np.minimum(s.g + .055, k[-1, 0])), 2.6, .8) for j in (1, 2, 3)]

    def at(s, t): return [float(np.interp(t, s.g, c)) for c in s.c]


_B = _Look(LOOK_B); _lens = eyes._pchip([k[0] for k in LENS], [k[1] for k in LENS]); _foc = eyes._pchip([k[0] for k in FOCUS], [math.log(k[1]) for k in FOCUS]); _fst = eyes._pchip([k[0] for k in FOCUS], [k[2] for k in FOCUS])


def _basis(ahead, up, yaw, pitch, roll):
    """Columns right, up, back of a head that looks yaw/pitch away from `ahead`."""
    a, b, c = map(math.radians, (yaw, pitch, roll)); f0 = unit(ahead); u0 = unit(up - f0 * (up @ f0)); r0 = np.cross(f0, u0)
    f = f0 * math.cos(a) * math.cos(b) + r0 * math.sin(a) * math.cos(b) + u0 * math.sin(b); r = r0 * math.cos(a) - f0 * math.sin(a); u = np.cross(r, f)
    r, u = r * math.cos(c) - u * math.sin(c), r * math.sin(c) + u * math.cos(c); return np.stack([r, u, -f], 1)


def _slerp(A, C, k):
    """From rotation A to rotation C (both 3x3)."""
    if k <= 0: return A
    if k >= 1: return C
    D = A.T @ C; ang = math.acos(max(-1, min(1, (np.trace(D) - 1) / 2)))
    if ang < 1e-6: return C
    ax = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / (2 * math.sin(ang)); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); q = ang * k
    return A @ (np.eye(3) + math.sin(q) * K + (1 - math.cos(q)) * K @ K)


_rb = {}


def _smooth_rows(a, g, sigma):
    """Soft average over time (sigma seconds) of rows sampled at the times g."""
    k = int(4 * sigma / (g[1] - g[0])); w = np.exp(-.5 * (np.arange(-k, k + 1) * (g[1] - g[0]) / sigma) ** 2); w /= w.sum(); p = np.pad(a, ((k, k), (0, 0)), mode="edge"); return np.stack([np.convolve(p[:, j], w, "valid") for j in range(a.shape[1])], 1)


def river_basis(t):
    """The river's own frame a little ahead of us: ahead, up. At full speed the banking of the bends is left out (it would throw us from side to side), later we lean with it."""
    if not _rb:
        g = np.arange(30.4, 38.5, 1 / 240); f, u = [], []
        for x in g:
            s = along(x); v = speed(x); d = max(8, v * .20); f.append(unit(at(s + d) - at(s) + at(s, "t") * d * .5)); k = 1 - smooth(60, 700, v); q = s + d * .35; u.append(unit(at(q, "n0") * (1 - .8 * k) + at(q, "n") * .8 * k))
        _rb.update(g=g, f=_smooth_rows(np.array(f), g, .085), u=_smooth_rows(np.array(u), g, .11))
    f = unit(np.array([np.interp(t, _rb["g"], _rb["f"][:, j]) for j in range(3)])); u = np.array([np.interp(t, _rb["g"], _rb["u"][:, j]) for j in range(3)]); return f, unit(u - f * (u @ f))


_hd = {}
HAND_OVER = (28.95, 29.45)                   # breath, drift and focus pass from the room's eyes into ours


def _head(t):
    """Which way we look from 28.36 s on (3x3), before breath and drift."""
    if not _hd:
        g = np.arange(28.2, 38.41, 1 / 240); rows = []; C = lambda x: _basis(*river_basis(x), *_B.at(x)); A = lambda x: eyes.matrix((0, 0, 0), 0, 90 - turned(x, *DOWN, DOWN_RATE), 0)[:3, :3]; far = lambda a, b: math.degrees(math.acos(max(-1, min(1, (np.trace(a.T @ b) - 1) / 2)))); whole = far(A(34.0), C(34.95)); late = lambda x: 34.95 + .14 * math.log1p(math.exp(min(60, (x - 34.95) / .14)))
        for x in g:
            k = turned(x, UP, whole) / whole; M = A(x) if k <= 0 else _slerp(A(x), C(late(x)), k)
            j = smoother(35.66, 37.52, x)
            if j > 0:                                       # from here on we look into the heart of the star that opens
                f, u = river_basis(x); to = unit(last_matrix()[:3, 3] - _pos(x)) if x < FLOWER_T - .10 else None; w_ = smooth(FLOWER_T - .42, FLOWER_T - .14, x); way = unit(_pos(x + .02) - _pos(x)); d = way if to is None else unit(to * (1 - w_) + way * w_); M = _slerp(M, _basis(d, u, 0, 0, 0), j)
            rows.append(M.ravel())
        _hd.update(g=g, a=_smooth_rows(np.array(rows), g, .10), whole=whole)
    M = np.array([np.interp(t, _hd["g"], _hd["a"][:, j]) for j in range(9)]).reshape(3, 3); u, _, v = np.linalg.svd(M); return u @ v


def eye(t):
    n = eyes.life(t)
    calm = .4 + .6 * smooth(29.4, 30.6, t); M = _head(t); early = 1 - smooth(*HAND_OVER, t)          # until 28.95 s these are exactly the room's eyes (src/eyes.py)
    a, b, c = np.radians([-n["yaw"] * calm, n["pitch"] * calm, -n["roll"] * calm])          # breath and drift, about our own axes
    M = M @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]) @ np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    if early > 0 and t > 28.3:
        q = eyes.eye(t); up = eyes.matrix((0, 0, 0), 0, 90, 0)[:3, :3]; own = up @ (_head(t).T @ M); M = _slerp(np.eye(3), np.array(q["m"], float)[:3, :3] @ own.T, early) @ M
    m = np.eye(4); m[:3, :3] = M; m[:3, 3] = _pos(t) + (M @ np.array([n["pos"][0], n["pos"][2], n["pos"][1]]) if t > T_OFF else 0) * smooth(T_OFF, 30.2, t)
    out = dict(m=m, pos=m[:3, 3], hfov=float(_lens(t)), focus=float(math.exp(_foc(t))), fstop=float(_fst(t)))
    if early > 0 and t > 28.3: out.update(hfov=out["hfov"] * (1 - early) + q["hfov"] * early, focus=math.exp(math.log(out["focus"]) * (1 - early) + math.log(q["focus"]) * early), fstop=out["fstop"] * (1 - early) + q["fstop"] * early)
    return out


def frame_on_river(s, lat=0., hgt=0.):
    """4x4: x = right, y = ahead, z = up from the water, at river metre s."""
    M = np.eye(4); t, n = unit(at(s, "t")), at(s, "n"); b = unit(np.cross(t, n)); M[:3, 0], M[:3, 1], M[:3, 2] = b, t, np.cross(b, t); M[:3, 3] = at(s) + b * lat + M[:3, 2] * hgt; return M


# ---------------------------------------------------------------- our hand
_side = eyes._pchip([34.5, 34.9, 35.3, 35.8, 36.23], [.22, .235, .26, .285, .28])


def hand_pose(t):
    """Middle of the palm in river terms: metres ahead of our eyes, across, over the water. It comes in from below at 34.4, trails from 34.9 to 36.1 and leaves."""
    k = smoother(34.22, 34.82, t) * (1 - smoother(36.15, 36.60, t)); a = lambda x, y: x + (y - x) * k; h = float(_h(t))
    return dict(ahead=a(.20, .55), lat=a(.42, float(_side(t))) + .018 * math.sin(t * 3.1) * k, hgt=max(h - .56, a(h - .50, .071 + .003 * math.sin(math.pi * t / BEAT))), k=k)


def eye_ground(t):
    """River metre and side of the point of water under our eyes."""
    return along(t), float(_x(t))


def fingertips(t):
    h = hand_pose(t); s, x = eye_ground(t); return s + h["ahead"] + .09, x + h["lat"] - .01, max(.0, h["hgt"] - .05)


_turn = eyes._pchip([34.4, 34.7, 35.0, 35.4, 35.8, 36.1, 36.5], [3, 1, -2, -6, -9, -8, -4])          # the hand turns with our gaze, so that we see its back and all fingers


def hand_matrix(t):
    h = hand_pose(t); s, x = eye_ground(t); M = frame_on_river(s + h["ahead"], x + h["lat"], h["hgt"]); a, b = math.radians(-36 + 3 * math.sin(t * 2.2)), math.radians(float(_turn(t))); ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b); M[:3, :3] = M[:3, :3] @ np.array([[cb, -sb, 0], [sb, cb, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[.978, 0, .208], [0, 1, 0], [-.208, 0, .978]]); return M


# ---------------------------------------------------------------- the last star
CROSS_R = 27.0           # radius of the last flower in metres


GROWN = 2236 / 60          # from here on the last star is exactly as it was, because `time` takes it over at 2242


def last_open(t):
    """The star straight ahead: seen as a small closed bud from about 2150 on, it opens in one even move from 2176 to 2236 (one second; before, it went from a point to the whole picture in .33 s) and is wide at 37.4 s."""
    if t < GROWN: a = 2168 / 60; w = GROWN - a; u = min(1, max(0, (t - a) / w)); o1, v1 = _wide_open(GROWN), (_wide_open(GROWN + .005) - _wide_open(GROWN - .005)) / .01; o0 = .04 + .09 * smooth(2130 / 60, a, t); return float((2 * u ** 3 - 3 * u * u + 1) * o0 + (3 * u * u - 2 * u ** 3) * o1 + (u ** 3 - u * u) * w * v1)
    return _wide_open(t)


def _wide_open(t):
    t = t - LATE; return float(.04 + .20 * smooth(34.02, 34.36, t) + .34 * smooth(34.28, 34.72, t) + .42 * smooth(34.58, 35.06, t) + .22 * smooth(35.0, 35.5, t))


def last_scale(t): return float(CROSS_R * (.012 + .99 * smooth(2140 / 60, 2222 / 60, t)))          # full size from 37.03 s on


def last_rosy(t): return 1 - smooth(2184 / 60, 2222 / 60, t)          # from rose bud to mother-of-pearl, the whole flower at once. By distance (49 to 64 m) the back petals stayed white under the front ones, like two flowers (2190 to 2199)


def last_matrix():
    M = frame_on_river(FLOWER_S, 0, float(_h(FLOWER_T))); f = np.eye(4); f[:3, 0], f[:3, 1], f[:3, 2], f[:3, 3] = M[:3, 0], M[:3, 2], -M[:3, 1], M[:3, 3]; return f        # faces us


def crossing(t):
    """For the part after this one (t = its own clock, in which the change to it lies at 35.036 s): the last flower as our eyes see it. m = 4x4 of the flower in the camera's own frame (x right, y up, z back; put your camera's matrix in front of it), scale, open."""
    t = t + LATE; return dict(m=np.linalg.inv(eye(t)["m"]) @ last_matrix(), scale=last_scale(t), open=last_open(t), hfov=eye(t)["hfov"])


def project(t, p, res=(2560, 1440)):
    """Where a scene point lands in the picture at t: x, y in 0..1 (0, 0 = top left) and its distance ahead."""
    e = eye(t); m = e["m"]; q = m[:3, :3].T @ (np.asarray(p) - m[:3, 3]); k = 1 / math.tan(math.radians(e["hfov"]) / 2); return .5 + .5 * k * q[0] / -q[2], .5 - .5 * k * q[1] / -q[2] * res[0] / res[1], -q[2]


if __name__ == "__main__":
    print("lift", R.lift, "fly", R.fly, "length", R.s[-1], "O", np.round(O, 1), "flower s", FLOWER_S - R.fly)
    last = None
    for t in np.arange(28.2, 35.61, .1):
        e = eye(t); p = e["pos"] + O; f = -e["m"][:3, 2]; v = 0 if last is None else np.linalg.norm(p - last[0]) / .1; w = 0 if last is None else math.degrees(math.acos(min(1, f @ last[1]))) / .1; last = (p, f)
        print(f"{t:5.1f} pos {np.round(p, 1)} v {v:6.0f} m/s look {np.round(f, 2)} turn {w:4.0f} deg/s  s-fly {along(max(t, 30.5)) - R.fly:7.1f} hfov {e['hfov']:.0f} focus {e['focus']:.2f}")
