"""The one camera of this part. A: towards the great eye (stands at OE, looks up +z, we come down -z). B: inside the cup, looking up (+z, top of the picture = +y).
C: the rush of gold (stands at OP). The two jumps happen between two frames, while amber (52.408) and gold (56.942) fill the view."""
import math
import numpy as np
import eyes

JUMP1, JUMP2 = 3144.5 / 60, 3416.5 / 60
OE = np.array([0.0, 0.0, -40.0]); OP = np.array([0.0, 100.0, 0.0])
CUP = np.array([0.0, .245, .565]); RB = .052                 # middle of the brew's surface, its radius
WS = 8.0                     # the pupil's depth is a copy of the cup's inside, this many times bigger


def spline(x, y):
    """Smooth (C2) curve through the keys, natural ends."""
    x, y = np.asarray(x, float), np.asarray(y, float); y = y.reshape(len(x), -1); n = len(x); h = np.diff(x); A = np.eye(n); B = np.zeros_like(y)
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; B[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, B)

    def at(t):
        i = int(np.clip(np.searchsorted(x, t, side="right") - 1, 0, n - 2)); a, b = x[i + 1] - t, t - x[i]
        if t < x[0] or t > x[-1]:                              # straight on outside the keys
            e = x[0] if t < x[0] else x[-1]; d = 1e-4 * (1 if t < x[0] else -1); return at(e) + (t - e) * (at(e + d) - at(e)) / d
        return (m[i] * a ** 3 + m[i + 1] * b ** 3) / (6 * h[i]) + (y[i] / h[i] - m[i] * h[i] / 6) * a + (y[i + 1] / h[i] - m[i + 1] * h[i] / 6) * b
    return at


# t, x, y, z, the point looked at x, y, z, hfov      (eye units: iris radius 1)
A = np.array([
    (48.40, .95, .55, 5.00, .10, .05, 0, 66), (49.05, .80, .44, 4.25, .06, .03, 0, 66), (49.75, .62, .22, 3.20, .03, .00, 0, 67), (50.40, .63, -.06, 2.13, .03, -.02, -.02, 68), (50.95, .66, -.23, 1.34, .07, -.04, -.12, 70),
    (51.35, .55, -.23, .86, .06, -.03, -.22, 72), (51.70, .37, -.16, .50, .035, -.015, -.38, 73), (52.00, .19, -.08, .23, .015, -.005, -.60, 74), (52.25, .06, -.022, .005, 0, 0, -.85, 75), (52.41, .015, -.006, -.13, 0, 0, -.98, 76), (52.60, 0, 0, -.30, 0, 0, -1.4, 76)])
# t, x, y (metres from the middle of the cup), depth under the surface, tilt right, tilt up (degrees), hfov, focus, fstop
B = np.array([
    (52.20, 0, 0, .1900, 0, 0, 76, .30, 16), (52.41, 0, 0, .1660, 0, 0, 76, .30, 16), (53.00, .002, .001, .1290, .8, -.5, 75.5, .36, 16), (53.70, .001, .003, .1080, -.6, .4, 74, .42, 14), (54.50, -.002, .001, .0920, .4, .2, 75, .47, 16),
    (55.40, .001, .000, .0830, -.2, -.2, 75, .30, 40), (55.90, .000, .000, .0800, 0, 0, 75, .29, 40), (56.35, .000, -.002, .0765, 0, -.8, 75, .29, 38), (56.62, .001, -.007, .0690, 0, -3.6, 75, .30, 14), (56.80, .001, -.016, .0450, 0, -8, 78, .20, 34), (56.95, 0, -.027, .0100, 0, -12.5, 81, .12, 40), (57.1, 0, -.038, -.03, 0, -17, 84, .1, 40)])
# the glide through the honey: y (how far we have come, in half widths of the tunnel), x, z, hfov, roll. A long shallow curve: down a little, past the heart, up a little into the eye of light.
WALL, GO = 27.0, 30.4                                       # the eye of light stands at y = WALL; GO = the way of the whole stretch
C = np.array([
    (-5, 0, 1.22, 84, 0), (0, 0, 0, 84, 0), (3, -.05, -.70, 83, .6), (7, -.35, -1.47, 82, 1.8), (11, -.72, -1.98, 81, 2.4), (15, -.95, -2.17, 80, 1.2), (19, -.88, -2.05, 80, -.8), (23, -.55, -1.66, 81, -1.2), (27, -.18, -1.14, 82, -.4), (30.4, 0, -.68, 83, 0), (40, .2, .62, 84, 0)])
C = np.column_stack([56.94 + 1.46 * C[:, 0] / GO, C[:, 1], C[:, 0], C[:, 2], C[:, 3], C[:, 4]])          # the first column is only a name for a place on that line (56.94 to 58.40); _faster() says when we are there
_a, _b, _g = (spline(k[:, 0], k[:, 1:]) for k in (A, B, C))                          # _g is the way through the honey as a line in space; _c below is how we fly along it


def _faster():
    """Along that way ever faster, without a jolt: from half the mean speed at 56.94 to a good one and a half times at 58.62 s."""
    T = np.linspace(56.94, 58.40, 1200); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array([_g(t)[:3] for t in T]), axis=0), axis=1))]); x = np.linspace(0, 1, 1200); return x * 1.68 + 56.94, np.interp((.5 * x + .5 * x ** 2.2) * L[-1], L, T)


_W0, _W1 = _faster()


def _c(t):
    return _g(t if t <= 56.94 else float(np.interp(t, _W0, _W1)) if t < 58.62 else t - .22)


def frame_matrix(pos, fwd, up):
    f = np.asarray(fwd, float); f = f / np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, pos; return m


def turn(m, yaw, pitch, roll):
    """Small head movements in the picture's own axes, degrees: right, up, clockwise."""
    a, b, c = map(math.radians, (-yaw, pitch, -roll)); Y = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); o = m.copy(); o[:3, :3] = m[:3, :3] @ Y @ X @ Z; return o


def _look(m):
    """Which way a camera looks: right, up, roll, degrees."""
    f = -m[:3, 2]; return np.degrees([math.atan2(f[0], -f[2]), math.asin(f[1]), math.atan2(m[1, 0], m[1, 1])])


def _join(t, m):
    """The last second and a half before the jump: our look comes round to exactly the way we look in the cup one picture later, and as slowly. Without this the picture hopped by one degree (15 pixels of 1280) at 3144.5."""
    if t <= 51.0:
        return m
    if not _AIM:
        q = lambda x: _look(np.diag([-1., 1., -1.]) @ cup(x)["m"][:3, :3]); _AIM.append(q(JUMP1)); _AIM.append((q(JUMP1 + 1 / 60) - _AIM[0]) * 60)
    u = min(1., (t - 51.0) / (JUMP1 - 51.0)); k = u ** 3 * (6 * u * u - 15 * u + 10); y, p, r = np.radians(_look(m) * (1 - k) + (_AIM[0] + _AIM[1] * (t - JUMP1)) * k); o = turn(frame_matrix(m[:3, 3], (math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)), (0, 1, 0)), 0, 0, -math.degrees(r)); return o


_AIM = []


def great(t):
    v = _a(t); n = eyes.life(t); pos, tgt = v[:3], v[3:6]; m = frame_matrix(OE + pos + n["pos"] * 1.5 * min(1, abs(pos[2]) + .2), tgt - pos, (0, 1, 0)) if True else None
    return dict(m=_join(t, turn(m, n["yaw"], n["pitch"], n["roll"])), hfov=v[6], focus=max(.25, float(np.linalg.norm(pos))), fstop=90)


def _open(t):
    """In the pupil everything is sharp; in the cup the lens opens slowly, so that petals, bubbles and threads grow soft by and by (3145 to 3170) and nothing changes at the jump."""
    u = min(1., max(0., (t - JUMP1) / .42)); return max(.004, u ** 3 * (6 * u * u - 15 * u + 10))


def cup(t):
    v = _b(t); n = eyes.life(t); k = min(1, max(.2, v[2] / .1)); pos = CUP + np.array([v[0], v[1], -v[2]]) + n["pos"] * .45 * k; m = frame_matrix(pos, (0, 0, 1), (0, 1, 0))
    return dict(m=turn(m, v[3] + n["yaw"], v[4] + n["pitch"], n["roll"]), hfov=v[5], focus=float(v[6]), fstop=float(v[7]) * (1 + 9 * float(min(1, max(0, (t - 56.42) / .20)))) / _open(t))


def pour(t):
    v = _c(t); w = _c(t + .075); n = eyes.life(t); up = np.array([0, .0, 1.0]); m = frame_matrix(OP + v[:3] + n["pos"] * 3, w[:3] - v[:3], up); return dict(m=turn(m, n["yaw"], n["pitch"], v[4] + n["roll"]), hfov=v[3], focus=6., fstop=60 * (1 + 6 * float(min(1, max(0, (57.50 - t) / .10))) + 9 * float(min(1, max(0, (t - 58.25) / .08)))))


# cup coordinates (from the middle of the surface) to the eye's: half a turn about y, WS times bigger, placed so that both cameras see the same at the jump
def _well():
    e = great(JUMP1)["m"][:3, 3]; c = cup(JUMP1)["m"][:3, 3] - CUP; return e - WS * np.array([-c[0], c[1], -c[2]])


WELL = _well()


def camera(t):
    return great(t) if t < JUMP1 else cup(t) if t < JUMP2 else pour(t)


def key(cam, f0, f1):
    """Keys on every frame, straight lines between, and at a jump two keys a hair apart in the closed part of the shutter."""
    import look
    from lib import linear
    ts = [(f, camera(f / 60)) for f in range(f0 - 1, f1 + 2)]
    for J, before, after in ((JUMP1, great, cup), (JUMP2, cup, pour)):
        j = J * 60
        if f0 - 1 <= j <= f1 + 1:
            ts += [(j - .05, before((j - .05) / 60)), (j + .05, after((j + .05) / 60))]
    for f, e in sorted(ts, key=lambda x: x[0]):
        look.aim(cam, e); cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f); cam.data.dof.keyframe_insert("focus_distance", frame=f); cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
    linear(cam); linear(cam.data)


if __name__ == "__main__":
    for t in np.arange(48.5, 58.71, .1):
        c = camera(t); f = -c["m"][:3, 2]; print(f"{t:6.2f} pos {np.round(c['m'][:3, 3], 3)} fwd {np.round(f, 2)} hfov {c['hfov']:.0f}")
