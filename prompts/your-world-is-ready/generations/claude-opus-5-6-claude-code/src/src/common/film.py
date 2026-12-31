"""The clock and the one long zoom of "Your World Is Ready". Pure numpy, works inside and outside Blender.

r(t)   how fast the view widens, in doublings per second. One smooth curve, the same value at 0 and at END.
Z(a,b) doublings between two moments.
Every world has its own place, units and camera. film.cam(world, t) gives position, look-at point and lens.
"""
import os

import numpy as np

FPS = 60
END = 40.5
FRAMES = 2430
LENS, SENSOR = 28.0, 36.0            # millimetres, all worlds with rooms and streets
HALF = SENSOR / 2 / LENS             # tan of half the horizontal angle
BEAT, BAR = 0.75, 2.25

# where a world's picture gets edges, the click on Post, the lid
EDGE = {"kitchen": 3.75, "moth": 9.75, "reef": 14.25}
CLICK = {"kitchen": 6.75, "moth": 11.25, "reef": 15.75, "wall": 20.25}
LID = {"kitchen": 8.25, "moth": 12.75, "reef": 17.25, "wall": 21.75}
HAND = {"kitchen": .70, "moth": 1.0, "reef": 1.0}   # seconds in which the inner camera hands the motion to the outer one
LIFT = .0095                         # metres, see cam("kitchen")
OVER = 1.05                          # a clip shows 5 % more than the frame did, so that its edges can come in softly

KEYS = [(-5.0, 3.9), (-4.0, 2.6), (-3.0, 1.25), (-2.0, .54), (-1.0, .22), (0, .125), (2.5, .125), (3.5, .15), (4.4, 0.4), (5.1, 0.46), (5.9, 0.5), (6.75, 0.77),
        (8.25, .93), (9.75, .97), (14.25, 1.03), (16.5, 1.12), (18.75, 1.24), (20.25, 1.36), (21.75, 1.75), (23.25, 2.25),
        (26.25, 2.85), (29.25, 3.4), (33.0, 3.9), (35.5, 3.9)]
_k = [(t + END, v) for t, v in KEYS if t < 0] + [(t, v) for t, v in KEYS if t >= 0]
_k = sorted(_k)
_dt = 1 / 960
_n = int(round(END / _dt))
_tt = np.arange(3 * _n) * _dt - END


def _build():
    t = np.array([k[0] for k in _k])
    v = np.log(np.array([k[1] for k in _k]))
    T = np.concatenate([t - END, t, t + END])
    V = np.concatenate([v, v, v])
    y = np.interp(_tt, T, V)
    w = int(0.9 / _dt)                # three soft averages: continuous speed and acceleration
    ker = np.hanning(w)
    ker /= ker.sum()
    for _ in range(2):
        y = np.convolve(np.pad(y, w, mode="edge"), ker, mode="same")[w:-w]
    return np.exp(y)[_n:2 * _n]


def _hold(y):
    """WALL_HOLD=1 (lead, 12-30, second version of the wall): the camera slows down from 18.9 to 20.0 s, so that the ring of eight rooms round the reef stays in the picture about twice as long, with everybody's
    click at 20.25 in the middle of it. From 20.2 s on it gathers way until 21.8 s and keeps one even speed until 22.8 s (third form, lead 16:20: a fresh viewer felt the second one brake and rush; this one brakes
    45 % and speeds up 37 % more gently, the ring stays 1.08 s instead of 1.15 s; at every second it sees as many rooms as the second form or up to 6 % fewer).
    Up to 18.9 and from 23.3 s on the zoom is the same as without it, to the last digit that matters (sum and speed)."""
    t = np.arange(_n) * _dt

    def s(a, b):
        x = np.clip((t - a) / (b - a), 0, 1)
        return x ** 3 * (x * (6 * x - 15) + 10)
    slow, lo, hi = np.log(y) - .75 * s(18.9, 20.0), .5, 5.0
    for _ in range(60):
        c = (lo + hi) / 2
        g = slow + (np.log(c) - slow) * s(20.2, 21.8)
        z = np.exp(g + (np.log(y) - g) * s(22.8, 23.3))
        lo, hi = (c, hi) if z.sum() < y.sum() else (lo, c)
    return z


HOLD = os.environ.get("WALL_HOLD", "0") == "1"
_r = _hold(_build()) if HOLD else _build()
_c = np.concatenate([[0.0], np.cumsum(_r) * _dt])
TOTAL = _c[-1]


def r(t):
    return np.interp(np.mod(t, END), np.arange(_n) * _dt, _r, period=END)


def _cum(t):
    t = np.asarray(t, float)
    k = np.floor(t / END)
    return k * TOTAL + np.interp(t - k * END, np.arange(_n + 1) * _dt, _c)


def Z(a, b):
    return _cum(b) - _cum(a)


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def outer(world, t):
    """doublings the camera of a laptop world has made since its picture got edges"""
    e = EDGE[world]
    t = np.atleast_1d(np.asarray(t, float))
    out = []
    for x in t:
        if x <= e:
            out.append(0.0)
            continue
        s = np.linspace(e, x, 400)
        g = r(s) * _smooth((s - e) / HAND[world])
        out.append(float(np.sum((g[1:] + g[:-1]) / 2) * (s[1] - s[0])))
    return np.array(out)


def inner(nxt, t):
    """doublings the inner camera still makes after the next world has taken its picture, measured from that moment"""
    e = EDGE[nxt]
    t = np.atleast_1d(np.asarray(t, float))
    out = []
    for x in t:
        if x <= e:
            out.append(-float(Z(x, e)))
            continue
        s = np.linspace(e, min(x, e + HAND[nxt]), 400)
        g = r(s) * (1 - _smooth((s - e) / HAND[nxt]))
        out.append(float(np.sum((g[1:] + g[:-1]) / 2) * (s[1] - s[0])))
    return np.array(out)


def frame(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- cameras
def _spline(xs, ys):
    """natural cubic spline through a few points, constant outside"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    n = len(xs)
    h = np.diff(xs)
    A = np.zeros((n, n))
    b = np.zeros((n,) + ys.shape[1:])
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        b[i] = 6 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, b)

    def f(x):
        x = float(np.clip(x, xs[0], xs[-1]))
        i = int(min(np.searchsorted(xs, x, side="right") - 1, n - 2))
        t0, t1 = x - xs[i], xs[i + 1] - x
        return (m[i] * t1 ** 3 + m[i + 1] * t0 ** 3) / (6 * h[i]) + (ys[i] / h[i] - m[i] * h[i] / 6) * t1 + (ys[i + 1] / h[i] - m[i + 1] * h[i] / 6) * t0
    return f


def _dir(az, el):
    az, el = np.radians(az), np.radians(el)
    return np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])


# A laptop world: C the middle of the clip on the open screen, tilt how far the screen leans back, clip its width.
# The path: q = doublings since the picture got edges -> direction (azimuth from -Y towards +X, height angle) and look-at offset from C.
LAPTOP = {
    "kitchen": dict(C=(0, 0, .872), tilt=18, clip=.25,
                    q=[0, .35, .9, 1.45, 2.1, 2.9, 3.7, 4.6], az=[0, 2.5, 12, 23, 30, 34, 36, 37], el=[18, 19, 24, 27, 24, 18, 14, 12.5],
                    off=[(0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (-.01, 0, .01), (-.06, 0, .04), (-.12, 0, .09), (-.16, 0, .12)]),
    "moth": dict(C=(0, 0, .95), tilt=18, clip=.30,
                 q=[0, .35, .9, 1.45, 2.1, 2.9, 3.7, 4.6], az=[0, -2.5, -12, -21, -25, -20.5, -12, -7], el=[18, 19, 24, 27, 25.5, 20, 14.5, 12],
                 off=[(0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, .02), (.01, 0, .07), (.03, 0, .10), (.04, 0, .10)]),
    # the reef stands in a box whose front looks along -Y. The shell on the desk is turned by -38 degrees.
    "reef": dict(C=(.10, 0, -.30), tilt=18, clip=.34, turn=-38,
                 q=[0, .35, .9, 1.45, 2.1, 2.9, 3.7, 4.6], az=[-38, -36, -27, -14, -5, -2, -1, -.97], el=[18, 19, 24, 27, 23, 13, 5.5, 2.9],
                 off=[(0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, .01), (-.02, 0, .04), (-.05, 0, .14), (-.08, 0, .25), (-.10, 0, .30)]),
}
for _w in LAPTOP.values():
    _w["fa"], _w["fe"], _w["fo"] = _spline(_w["q"], _w["az"]), _spline(_w["q"], _w["el"]), _spline(_w["q"], np.array(_w["off"], float))
    _w["d0"] = _w["clip"] / OVER / 2 / HALF
FRONT = 2.6                           # the glass of the reef's box stands at y = -FRONT
BOX = 4.242                           # width of a room in the wall, height 9/16 of it
WALLT = .05                           # copper between two rooms


def distance(world, t):
    """metres from the camera to the middle of the clip"""
    w = LAPTOP[world]
    if world == "reef" and t > 18.75:
        return float(w["d0"] * 2 ** (outer("reef", 18.75)[0] + Z(18.75, t)))
    q = float(outer(world, t)[0])
    nxt = {"kitchen": "moth", "moth": "reef"}.get(world)
    if nxt and t > EDGE[nxt]:
        q = float(outer(world, EDGE[nxt])[0] + inner(nxt, t)[0])
    return float(w["d0"] * 2 ** q)


def cam(world, t):
    """position, look-at point, lens (mm on a 36 mm sensor). Up is always +Z."""
    t = float(t)
    if world in LAPTOP or world == "wall":
        w = LAPTOP["reef" if world == "wall" else world]
        d = distance("reef" if world == "wall" else world, t)
        q = np.log2(d / w["d0"])
        C = np.array(w["C"], float)
        if q > 4.55 and w is LAPTOP["reef"]:
            pos = np.array([0, -d, 0.0])
            return pos, np.array([0, 0, 0.0]), LENS
        pos = C + d * _dir(w["fa"](q), w["fe"](q))
        look = C + w["fo"](q)
        if world == "kitchen":                                    # the picture rises a little, so that the caption above the clip comes in early
            up = LIFT * float(_smooth((t - 3.80) / 1.05) * (1 - _smooth((t - 5.0) / 2.2)))
            pos, look = pos + np.array([0, .309, .951]) * up, look + np.array([0, .309, .951]) * up
        if w is LAPTOP["reef"]:
            k = float(_smooth((q - 2.6) / 1.9))
            pos = pos * (1 - k) + np.array([0, -d, 0.0]) * k
            look = look * (1 - k) + np.array([0, 0, 0.0]) * k
        return pos, look, LENS
    if world == "city":
        return _city(t)
    raise KeyError(world)


# ---------------------------------------------------------------- the square. The sign stands in the plane y = 0 and looks along -Y.
SIGN_W, SIGN_H = 18.0, 10.125
SIGN_C = (0.0, 0.0, 14.5)
VIEW0 = 55.0                          # metres seen across at the sign in the first frame
_cz = _spline([14, 18, 24, 32, 38, 42.8, 50, 60, 72], [14.5, 13.6, 10.9, 6.9, 4.9, 4.1, 3.9, 4.1, 4.6])
_cp = _spline([14, 18, 24, 32, 38, 42.8, 50, 60, 72], [0, .6, 2.6, 5.2, 6.1, 6.4, 6.2, 5.6, 5.0])


def view_city(t):
    """metres seen across at the sign: t from 33.75 to 40.5 (coming out of the pixel) or 0 to 11.25"""
    if t > 20:
        return VIEW0 * 2 ** float(Z(END, t))
    return VIEW0 * 2 ** float(Z(0, t) if t <= EDGE["kitchen"] else Z(0, EDGE["kitchen"]) + inner("kitchen", t)[0])


def _sink(D):
    """height and tilt of the camera follow this distance instead of D. Straight on until 14 m, then both curves would begin with full speed: at 37.33 s the picture went up by 0, 0, 1.9, 4.8 points a picture (1280),
    seen as a jerk in the joined film (12-30 15:20 UTC). So it lags up to 1.5 m behind at first and has caught up at 38 m (39.5 s). From there on, and in the whole beginning of the film, exactly D"""
    s = D - 14
    return D - 1.5 * (1 - np.exp(-s / 1.5)) * (1 - _smooth((s - 6) / 18))


def _city(t):
    D = view_city(t) / 2 / HALF
    if D < 14:
        return np.array([0, -D, SIGN_C[2]]), np.array([0, 0, SIGN_C[2]]), LENS
    E = _sink(D)
    p = np.radians(_cp(E))
    pos = np.array([0, -D, _cz(E)])
    return pos, pos + np.array([0, np.cos(p), np.sin(p)]) * D, LENS


# ---------------------------------------------------------------- the straight part: chips, wafers, the block, the pixel
# width of the view in the middle of the picture, in the unit of each place
ANCHOR = {"room": (18.75, 1.0),       # rooms across (true only from about 21 s on, before that use cam("wall", t))
          "die": (25.0, 1.0),         # widths of the first chip's bare silicon
          "big": (29.25, 1.4),        # widths of the big chip
          "wafer": (29.25, 1.4 / 22), # diameters of a wafer, 22 big chips side by side
          "block": (32.25, 1 / 7.0),  # long sides of the blue block
          "pixel": (33.75, .0056)}    # metres


def view(place, t):
    if place == "room":
        d = distance("reef", t) - FRONT
        return d * 2 * HALF / (BOX + WALLT)
    t0, v = ANCHOR[place]
    return v * 2 ** float(Z(t0, t)) * (_sign(t) if place == "pixel" else 1.0)


def wide(world, t):
    """how large a wide picture (w#####.exr) has to be drawn, 1 = full size: it fills the frame until shortly after the hand-over, from then on it is only seen on the next maker's screen, which gets smaller and smaller. A quarter more than its size there, so that nothing gets softer"""
    nxt = {"city": "kitchen", "kitchen": "moth", "moth": "reef"}.get(world)
    return 1.0 if nxt is None or t < EDGE[nxt] + .5 else min(1.0, 1.25 * 2 ** -float(outer(nxt, t)[0]))


_fit = VIEW0 * 2 ** float(Z(END, 37.0)) / (ANCHOR["pixel"][1] * 2 ** float(Z(ANCHOR["pixel"][0], 37.0)))


def _sign(t):
    """measured by the LEDs the square sees its sign 5.3 % wider than this place did: the Earth got 5 % smaller in one picture where the square takes over (seen 12-30 05:35 UTC).
    It is led there slowly between 33.7 and 37.0 s (at most 1 % of the camera's speed); from 37.0 on view("pixel", t) = view_city(t)"""
    x = min(1.0, max(0.0, (t - 33.7) / 3.3))
    return _fit ** (x * x * x * (x * (6 * x - 15) + 10))


_ft = _spline([20, 21.75, 23.25, 25, 26.25, 28, 29.25, 30.5, 32.25, 33.4, 34.6, 35.8, 38], [0, 0, 9, 25, 37, 50, 54, 55, 47, 32, 13, 0, 0])


def tilt(t):
    """degrees the camera leans away from the straight view on the chip (towards the lower edge of the picture)"""
    return max(0.0, float(_ft(t))) if 21.75 < t < 35.8 else 0.0


def plane(place, t, up=(0, 1, 0)):
    """camera over a flat place lying in the xy plane, normal +Z, middle of the picture at the origin.
    Returns position, look-at point, lens, up vector. The far edge of the place is at the top of the picture."""
    d = view(place, t) / 2 / HALF
    a = np.radians(tilt(t))
    return np.array([0, -np.sin(a) * d, np.cos(a) * d]), np.zeros(3), LENS, np.array(up, float)


if __name__ == "__main__":
    print("total doublings", round(TOTAL, 2))
    marks = [0, 3.75, 5, 6.75, 8.25, 9.75, 11.25, 12.75, 14.25, 15.75, 17.25, 18.75, 20.25, 21.75, 23.25, 25, 26.25, 29.25, 32.25, 33.75, 35.5, 36.5, 37.5, 38.5, 39.5, 40.5]
    for a, b in zip(marks, marks[1:]):
        print(f"{a:6.2f} to {b:6.2f}: {Z(a, b):6.2f} doublings = x{2 ** Z(a, b):9.1f}   speed at start {r(a):.3f}")
    for w, ts in (("kitchen", (5, 6.75, 8.25, 9.75, 10.75)), ("moth", (11.25, 12.75, 14.25, 15.25)), ("reef", (15.75, 17.25, 18.75))):
        print(w, [(t, round(float(2 ** outer(w, t)[0]), 2)) for t in ts])
    for n in EDGE:
        print("inner after", n, round(float(inner(n, 99)[0]), 3))
    W0 = 55.0
    for t in (37.4, 38.5, 39.5, 0, 1.5, 3.75, 4.75):
        w = W0 * 2 ** (float(Z(END, t)) if t > 20 else float(inner("kitchen", t)[0] - inner("kitchen", 0)[0]))
        d = w / 2 / HALF
        print(f"square t={t:5.2f} view {w:6.1f} m, distance {d:5.1f} m, speed {r(t) * .6931 * d:5.1f} m/s")
    for w, c in (("kitchen", .25), ("moth", .30), ("reef", .34)):
        nxt = {"kitchen": "moth", "moth": "reef"}.get(w)
        d0 = c / OVER / 2 / HALF
        row = [(t, round(float(d0 * 2 ** outer(w, t)[0]), 3)) for t in (CLICK[w], LID[w], LID[w] + .75, {"kitchen": 9.75, "moth": 14.25, "reef": 18.75}[w])]
        far = d0 * 2 ** float(outer(w, {"kitchen": 9.75, "moth": 14.25, "reef": 18.75}[w])[0] + (inner(nxt, 99)[0] if nxt else 0))
        print(w, "distance at start", round(d0, 4), row, "farthest", round(far, 2))
    d = .34 / OVER / 2 / HALF * 2 ** float(outer("reef", 18.75)[0])
    B = (d - 2.6) * 2 * HALF
    print("box width", round(B, 3))
    for t in (18.75, 19.5, 20.25, 21, 21.75, 22.5, 23.25):
        D = d * 2 ** float(Z(18.75, t)) - 2.6
        print(f"wall t={t}: distance to the front {D:8.1f} m, boxes across {D * 2 * HALF / B:7.2f}")
