"""Our eyes and our cup in the room, 0 to 29.3 s and 58.2 to 72.4 s. No Blender in here, only numpy. The one source for both:
   eye(t)  -> dict(pos, yaw, pitch, roll, m (4x4 camera matrix, camera looks along its -z), hfov (degrees), focus (metres), fstop)
   cup(t)  -> dict(pos = middle of the brew's surface, tip = degrees the cup is tipped towards our mouth, held)
Metres. +y = ahead to the healer, +x = right, +z = up, floor = 0. yaw: 0 ahead, plus = right. pitch: -90 straight down, +90 straight up.
Looking straight down, the top of the picture is +y. Looking straight up, the top of the picture is -y."""
import math
import numpy as np

# t, yaw, pitch, roll, x, y, z, hfov, focus, fstop
# Since 18:00, 22 December (Zach: smooth and fluid, nothing knee-jerk): no turn faster than about 65 degrees a second, every turn starts and stops softly, fewer stops on the way. Check with python lead/speed.py room
ROOM_A = [
    (0.00, 0, -87.6, 0, 0, .235, .800, 50, .245, 16),       # straight down into the cup: the eye in the brew
    (0.45, 0, -87.3, 0, 0, .234, .800, 50, .245, 16),
    (0.80, 0, -80, 0, 0, .205, .808, 51, .235, 13),         # it comes up to us while our head comes up, one movement
    (1.20, 0, -57, 0, 0, .135, .830, 53.5, .22, 8),         # it fills the view
    (1.60, 0, -31.5, 0, 0, .074, .850, 56, .55, 5.6),       # over the rim
    (2.00, 0, -6.5, 0, 0, .042, .857, 59, 3.0, 4),
    (2.35, 0, 11, 0, 0, .020, .862, 61, 6.0, 4),
    (2.72, 0, 20, 0, 0, .006, .865, 62, 6.5, 4),            # head back, the last swallow: the golden roof above the cup's far rim
    (3.125, 9.5, 16, .2, .002, .024, .852, 62, 4.2, 4),     # down again and round in one even curve: the room passes
    (3.51, 29.5, 7, .7, .006, .040, .833, 62, 2.0, 4),
    (3.895, 49.5, -1.5, 1.05, .009, .045, .823, 62, 1.1, 4),
    (4.26, 58, -4, 1.1, .010, .045, .821, 62, 1.0, 4),      # the stranger beside us, three quarters across the picture
    (4.42, 58, -4, 1.1, .010, .045, .821, 62, 1.0, 4),
    (4.78, 48.5, -3.8, .85, .009, .045, .821, 62, 1.5, 4),
    (5.14, 27.5, -3.3, .45, .005, .045, .821, 62, 3.0, 4),
    (5.50, 6.5, -2.8, .1, .001, .045, .820, 62, 3.6, 4),
    (5.86, -3.2, -2.8, 0, 0, .046, .820, 62, 3.6, 4),       # the healer; the butterfly crosses the light
    (6.22, -3, -12, 0, 0, .058, .814, 61, 1.6, 4),          # we follow it down: it lands on the rim
    (6.55, -2, -30, 0, 0, .080, .800, 59, .55, 5),
    (6.90, -.5, -44, 0, 0, .110, .782, 56, .42, 5.6),
    (7.20, 0, -47.5, 0, 0, .126, .770, 54, .38, 5.6),
    (7.60, 0, -48.5, 0, 0, .140, .757, 52.5, .36, 5.6),
    (8.40, 0, -50, 0, 0, .160, .735, 50, .32, 5.6),         # leaning in: the blue
    (9.50, -4, -31, 0, 0, .100, .790, 58, 1.2, 4),          # following it along the floor
    (10.5, -2, -8, 0, 0, .060, .820, 62, 3.4, 4),
    (12.1, -9, 10, -.5, 0, .050, .822, 64, 2.2, 4),         # lace in the smoke
    (13.4, 5, 7, .5, 0, .050, .822, 62, .55, 4),            # dust turned to jewels, close to our eyes
    (14.5, -21, 7, -.8, 0, .050, .820, 64, 4.2, 4),         # the left post blooms
    (15.6, -17, 13, -.5, 0, .050, .820, 64, 4.2, 4),
    (17.1, 17, -2, .8, 0, .050, .820, 64, 2.6, 4),          # hearts around the circle
    (18.1, 4, -17, 0, 0, .050, .820, 62, 1.2, 4),           # the mats fold; our hands come up
    (19.15, 0, -11, 0, 0, .046, .822, 62, .42, 4),          # light in our veins
    (19.75, 0, 3, 0, 0, .042, .825, 63, 1.2, 4),
    (20.6, 0, 40, 0, 0, .030, .831, 66, 5.0, 4),
    (21.4, 0, 73, 0, 0, .014, .836, 69, 7.2, 5),
    (22.1, 0, 86, 0, 0, .006, .839, 70, 7.5, 5.6),          # the wheel of rafters
    (24.0, 0, 88, 0, 0, .000, .840, 70, 7.5, 5.6),          # the butterfly has landed between our eyes
    (27.6, 0, 90, 0, 0, .000, .845, 72, 8.0, 5.6),
    (29.2, 0, 90, 0, 0, .000, .850, 76, 30., 5.6),
    (30.2, 0, 90, 0, 0, .000, .850, 76, 30., 5.6),
]
ROOM_B = [
    (58.0, 3, 14, 0, 0, .050, .835, 88, 3.0, 5.6),          # bursting back out through our own eyes
    (58.9, 4, 18, 0, 0, .050, .835, 82, 2.6, 5.6),          # high enough that the man beside us, on his feet, keeps his head (lead/heads.py shows where every head is)
    (60.3, -17, 18, -1, 0, .050, .830, 75, 3.2, 5.6),       # everybody on their feet
    (61.9, 19, 21, 1, 0, .050, .828, 72, 2.4, 5.6),
    (62.9, 27, 20, .8, 0, .050, .826, 69, 2.2, 5.6),        # the visions settle; he lets himself fall down beside us and we follow him
    (63.65, 40, 11, .5, 0, .050, .824, 66, 2.2, 5.6),
    (64.5, 52, 0, 0, .005, .050, .822, 62, 20., 5.6),       # the sun comes up over the river
    (64.6, 52, -1, 0, .005, .050, .822, 62, 12., 5.6),
    (65.45, 44, -31, 0, .010, .060, .815, 60, .60, 4),      # our hand is grabbed
    (65.6, 45, -30.5, 0, .010, .060, .815, 60, .60, 4),
    (66.35, 60, -5, 1, .012, .050, .820, 60, 1.0, 4),       # the laughing face
    (66.70, 60, -4, 1, .012, .050, .820, 60, 1.0, 4),
    (68.00, 17, -40, 0, 0, .080, .806, 59, .50, 5.6),       # the butterfly on our cup, our hand still in his
    (68.30, 17, -39.5, 0, 0, .080, .806, 59, .50, 5.6),
    (69.30, 29, -9, 0, .004, .060, .818, 62, 6.0, 5.6),     # it flies out into the morning
    (69.45, 28.5, -9.8, 0, .004, .060, .818, 62, 5.0, 5.6),
    (69.80, 26, -19, 0, .003, .075, .815, 60.5, 2.2, 6),    # and down, slowly
    (70.20, 19, -38.5, 0, .002, .115, .810, 58, .80, 8),
    (70.60, 10, -58, 0, .001, .165, .805, 55, .42, 11),
    (71.00, 3, -75.5, 0, 0, .213, .801, 52, .28, 14),
    (71.40, 0, -86.6, 0, 0, .234, .800, 50, .245, 16),      # the first picture again, wide open, and time to look at it
    (72.6, 0, -87.6, 0, 0, .235, .800, 50, .245, 16),
]
# t, x, y, z of the brew's middle, tip towards our mouth in degrees
CUP_A = [
    (0.00, 0, .245, .565, 0), (0.45, 0, .245, .567, 0), (0.80, 0, .221, .623, 1.5), (1.20, 0, .171, .732, 8), (1.60, 0, .127, .778, 15), (2.00, 0, .117, .801, 26), (2.35, 0, .109, .822, 38), (2.72, 0, .098, .853, 53),
    (3.02, 0, .135, .800, 36), (3.55, 0, .315, .563, 3), (3.85, 0, .350, .505, 0), (13.6, 0, .355, .500, 0), (16.8, 0, .355, .490, 0), (17.7, 0, .430, .095, 0), (30.0, 0, .430, .095, 0)]
CUP_B = [
    (58.0, 0, .355, .500, 0), (69.4, 0, .355, .500, 0), (71.2, 0, .245, .565, 0), (72.6, 0, .245, .565, 0)]
HOLE_T, HOLE_A = np.array([27.45, 27.72, 28.03, 28.35, 28.65, 28.95, 29.15, 29.5]), np.array([5.1, 7.7, 12.2, 19.6, 30.5, 46.5, 60.0, 82.0])        # half the angle of open sky over us while the roof opens like an iris (degrees). It widens evenly, never in a jump: half the picture's height at the drop, gone from its corners at 28.9 s. maloca and bloom read it here
RIM = .058          # outer radius of the cup's rim; the brew itself has a radius of .052
RATE = 240
SOFT = .11          # seconds
LIFT = 27.70, 2.2   # when we begin to rise through the roof, and how: metres = 2.2 * seconds ** 3. 0.1 m at the drop, 1 m at 28.5 s, 4.8 m at 29.0, 9 m (17 m/s) at 29.3, where `space` carries on


def _pchip(x, y):
    """Smooth curve through the keys that never swings past them."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.zeros(len(x))
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def at(t):
        t = np.clip(t, x[0], x[-1]); i = np.clip(np.searchsorted(x, t, side="right") - 1, 0, len(h) - 1); s = (t - x[i]) / h[i]
        return (2 * s**3 - 3 * s**2 + 1) * y[i] + (s**3 - 2 * s**2 + s) * h[i] * m[i] + (3 * s**2 - 2 * s**3) * y[i + 1] + (s**3 - s**2) * h[i] * m[i + 1]
    return at


def _spring(v, hz, damp):
    """A head has weight: it lags a little, goes a touch too far and settles."""
    w, dt = 2 * math.pi * hz, 1 / RATE; out = np.empty_like(v); p, q = v[0], 0.0
    for i, g in enumerate(v):
        q += dt * (w * w * (g - p) - 2 * damp * w * q); p += dt * q; out[i] = p
    return out


def _wander(t, seed, rate):
    """Slow aimless drift, about -1 to 1, the same every time."""
    r = np.random.default_rng(seed); v = 0
    for k in range(5):
        v = v + math.sin(2 * math.pi * rate * r.uniform(.4, 1.7) * t + r.uniform(0, 6.28)) * r.uniform(.5, 1)
    return v / 3


def _soft(v, sec):
    """Average over time with a bell of `sec` seconds, without any lag: every turn starts and stops softly."""
    k = int(4 * sec * RATE); w = np.exp(-.5 * (np.arange(-k, k + 1) / (sec * RATE)) ** 2); return np.convolve(np.pad(v, k, mode="edge"), w / w.sum(), "valid")


class _Path:
    def __init__(s, keys):
        k = np.array(keys, float); s.t0, s.t1 = k[0, 0], k[-1, 0]; g = np.arange(s.t0, s.t1 + 1.5 / RATE, 1 / RATE); s.g = g
        s.c = [_pchip(k[:, 0], k[:, j])(g + (.055 if j in (1, 2) else .03)) for j in range(1, k.shape[1])]
        for j in (0, 1, 2):
            s.c[j] = _spring(_soft(s.c[j], SOFT), 2.6, .82)
        for j in range(3, 7):
            s.c[j] = _soft(s.c[j], .06)

    def at(s, t):
        return [float(np.interp(t, s.g, c)) for c in s.c]


_paths = {}


def _path(t):
    n = "A" if t < 45 else "B"
    if n not in _paths:
        _paths[n] = _Path(ROOM_A if n == "A" else ROOM_B)
    return _paths[n]


def matrix(pos, yaw, pitch, roll=0):
    """Camera matrix (camera looks along -z, its y is up in the picture)."""
    a, b, c = map(math.radians, (yaw, pitch, roll)); f = np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
    r = np.array([math.cos(a), -math.sin(a), 0]); u = np.cross(r, f); r, u = r * math.cos(c) - u * math.sin(c), r * math.sin(c) + u * math.cos(c)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, pos; return m


def life(t):
    """Breath and small drift of a living head: metres and degrees to add. Also for the parts outside the room."""
    b = math.sin(2 * math.pi * t / 3.5036)
    return dict(pos=np.array([.0016 * _wander(t, 1, .30), .0022 * b + .0014 * _wander(t, 2, .28), .0034 * b + .0010 * _wander(t, 3, .4)]),
                yaw=.34 * _wander(t, 4, .33), pitch=.30 * _wander(t, 5, .36) + .22 * b, roll=.28 * _wander(t, 6, .22))


def eye(t):
    yaw, pitch, roll, x, y, z, hfov, focus, fstop = _path(t).at(t); n = life(t)
    calm = 1 - .6 * max(0, abs(pitch) - 70) / 20 if t < 45 else 1
    launch = LIFT[1] * (t - LIFT[0]) ** 3 if LIFT[0] < t < 45 else 0.0      # up through the open roof: it begins before the drop, so softly that nobody can say when
    pos = np.array([x, y, z + launch]) + n["pos"] * calm; yaw += n["yaw"] * calm; pitch = min(90.0, pitch + n["pitch"] * calm); roll += n["roll"] * calm
    if 17.6 < t < 20.5:                                                 # our raised hands with the light running through them stand 36 cm away: sharp from 18.1 to 19.9 s
        up, off = (min(1, max(0, (t - a) / w)) for a, w in ((17.8, .3), (19.9, .45))); k = up * up * (3 - 2 * up) * (1 - off * off * (3 - 2 * off)); focus = math.exp(math.log(focus) * (1 - k) + math.log(.355) * k)
    return dict(pos=pos, yaw=yaw, pitch=pitch, roll=roll, m=matrix(pos, yaw, pitch, roll), hfov=hfov, focus=focus, fstop=fstop)


_cups = {}


def cup(t):
    n = "A" if t < 45 else "B"
    if n not in _cups:
        k = np.array(CUP_A if n == "A" else CUP_B, float); _cups[n] = [_pchip(k[:, 0], k[:, j]) for j in range(1, 5)]
    x, y, z, tip = [float(c(t)) for c in _cups[n]]; held = not (17.9 < t < 45)
    if held:
        d = life(t - .12)["pos"]; x, y, z = x + d[0] * .7, y + d[1] * .7, z + d[2] * .7
    return dict(pos=np.array([x, y, z]), tip=tip, held=held)


if __name__ == "__main__":
    for t in np.arange(0, 28.8, .4):
        e, c = eye(t), cup(t); print(f"{t:5.1f}  yaw {e['yaw']:6.1f} pitch {e['pitch']:6.1f}  eye {np.round(e['pos'], 3)}  hfov {e['hfov']:.0f}  cup {np.round(c['pos'], 3)} tip {c['tip']:.0f}")
