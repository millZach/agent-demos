"""The camera for the two rides: 0 .. 5.2 s and 55.1 .. 60 s. Pure Python, no bpy. Follows ride.py.

    camera(t)  -> (position, target, lens)      world metres, millimetres on a 36 mm sensor
    fstop(t)   -> aperture; focus on focus(t)
    focus(t)   -> the point to focus on
    velocity(t)-> the camera's own velocity (for rain and motion blur)

0 .. 2 s      beside the pair, drifting from square on to a view up the road, so its end comes in from the right
2 .. 2.6      the same move goes on through the closing of the tab; the pair runs away from it toward the edge
2.6 .. 3.2    out over the end after it, dropping, coming round square
3.2 .. 4.1    square to the drive side while it turns real
4.1 .. 5.2    down behind and under it, to END, where shots.py takes over (same place, same speed)
55.1 .. 59.5  on the second one's tail, out over the edge after it, then up and back: the road, the rock, the asylum, a speck
59.5 .. 60    camera(t - 60): the opening again
"""
import math

import ride

BEGIN, HANDOVER = -0.5, ride.CRASH
END = ((-1.34, -16.39, 1.52), (0.0, -8.5, 1.93), 26.4)
END_V = ((1.6, 3.4, -0.55), (0.1, -0.35, -0.29), -4.2)          # a second; shots.py's first stretch (5.2 to 5.62)

# (t, camera off the middle of the pair, target off the middle of the pair, lens)
RIDE = (
    (-0.8, (4.92, 0.72, 0.12), (0.0, 0.20, -0.045), 44.5),
    (0.0, (4.95, 0.36, 0.13), (0.0, 0.20, -0.040), 44.5),
    (0.9, (4.84, -0.52, 0.17), (0.0, 0.30, -0.040), 43.0),
    (2.0, (4.55, -2.10, 0.42), (0.0, 0.66, -0.070), 38.0),
    (2.35, (4.50, -2.66, 0.70), (0.0, 1.05, -0.20), 34.5),
    (2.62, (4.62, -2.85, 0.90), (0.0, 1.00, -0.36), 33.0),
    (2.90, (5.25, -1.95, 0.70), (0.0, 0.46, -0.18), 35.5),
    (3.20, (5.95, -0.50, 0.22), (0.0, 0.10, 0.05), 43.0),
    (3.65, (6.05, 0.12, -0.02), (0.0, 0.06, 0.04), 49.0),
    (4.10, (5.55, -0.40, -0.30), (0.0, 0.02, 0.06), 46.0),
    (4.40, (4.60, -1.90, -1.10), (0.0, 0.00, 0.00), 38.0),
)
SPLIT = 4.10
BRAKE = (0.0, -45.0, 100.0, 0.0)                                 # how hard it pulls up over the forecourt

# the second one, in the world: (t, camera, lens)
TAIL = (
    (54.8, (1.75, -86.4, 33.40), 25.0),
    (55.1, (1.70, -80.6, 33.45), 25.0),
    (55.55, (1.50, -72.0, 33.65), 25.0),
    (56.0, (1.25, -65.2, 34.30), 25.0),
    (56.5, (1.05, -59.8, 35.70), 27.0),                            # out over the edge after it
    (57.0, (1.10, -55.0, 38.20), 33.0),
    (57.5, (1.35, -57.8, 43.80), 35.0),
    (58.1, (1.90, -74.0, 54.60), 29.5),                            # and away, up and back
    (58.6, (2.25, -86.5, 62.60), 26.0),
    (59.0, (2.50, -91.8, 66.20), 25.0),
    (59.8, (2.80, -97.5, 71.0), 25.0),
)
OVER = (1.5, -14.0, 17.0)                                          # what it ends up looking at


def _slopes(ts, vs):
    """Catmull-Rom slopes for uneven keys: smoother than a monotone cubic, and these keys are laid for it."""
    n = len(ts)
    d = [(vs[i + 1] - vs[i]) / (ts[i + 1] - ts[i]) for i in range(n - 1)]
    m = [d[0]]
    for i in range(1, n - 1):
        a, b = ts[i] - ts[i - 1], ts[i + 1] - ts[i]
        m.append((d[i - 1] * b + d[i] * a) / (a + b))
    return m + [d[-1]]


class _Track:
    """Keys joined by cubics and then smoothed a little, so that speed and turn both change gently."""

    def __init__(self, keys, sigma):
        self.ts = [k[0] for k in keys]
        rows = [[x for part in k[1:] for x in (part if isinstance(part, tuple) else (part,))] for k in keys]
        self.ch = list(zip(*rows))
        self.m = [_slopes(self.ts, c) for c in self.ch]
        self.sigma = sigma

    def raw(self, t):
        ts = self.ts
        if t <= ts[0]:
            return [c[0] + m[0] * (t - ts[0]) for c, m in zip(self.ch, self.m)]
        if t >= ts[-1]:
            return [c[-1] + m[-1] * (t - ts[-1]) for c, m in zip(self.ch, self.m)]
        i = max(k for k in range(len(ts) - 1) if ts[k] <= t)
        h = ts[i + 1] - ts[i]
        u = (t - ts[i]) / h
        a, b = (1 + 2 * u) * (1 - u) ** 2, u * (1 - u) ** 2 * h
        c, d = u * u * (3 - 2 * u), u * u * (u - 1) * h
        return [v[i] * a + m[i] * b + v[i + 1] * c + m[i + 1] * d for v, m in zip(self.ch, self.m)]

    def at(self, t):
        if not self.sigma:
            return self.raw(t)
        tot, acc = 0.0, None
        for k in range(-6, 7):
            w = math.exp(-0.5 * (k / 2.6) ** 2)
            v = self.raw(t + k / 2.6 * self.sigma)
            tot += w
            acc = [w * q for q in v] if acc is None else [p + w * q for p, q in zip(acc, v)]
        return [p / tot for p in acc]


_ride, _tail = _Track(RIDE, 0.075), _Track(TAIL, 0.10)


def _add(a, b, k=1.0):
    return tuple(p + q * k for p, q in zip(a, b))


def _mix(a, b, k):
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def _shake(t, size, seed):
    """Handheld: a few slow, unrelated swings and a little tremor. Metres."""
    out = []
    for axis in range(3):
        s = seed * 1.7 + axis * 2.31
        out.append(size * (0.55 * math.sin(t * 2.9 + s) + 0.32 * math.sin(t * 5.3 + s * 2.2)
                           + 0.20 * math.sin(t * 9.7 + s * 3.1) + 0.09 * math.sin(t * 17.9 + s * 4.7)))
    return tuple(out)


def _hand(t):
    """How much the hand shakes: easy by the sea, harder once it is after a falling bicycle, still at the handover."""
    s = ride.smooth
    return 0.012 + 0.030 * s(2.0, 2.5, t) * (1 - s(3.0, 3.4, t)) + 0.014 * s(3.0, 3.4, t) - 0.026 * s(4.7, HANDOVER, t)


def _centre(t):
    """The middle of the pair for a camera to hang on: ride.centre, going on without its landing."""
    if t <= ride.EDGE:
        return ride.centre(t)
    u = t - ride.EDGE
    return (ride.LANE, ride.ROAD_END + ride.LAUNCH * u, ride.ROAD_Z + 0.6 * ride.BIRD - 0.5 * ride.G * u * u)


def _beside(t):
    c = _centre(t)
    v = _ride.at(t)
    h = _hand(t)
    return _add(_add(c, v[0:3]), _shake(t, h, 1.0)), _add(_add(c, v[3:6]), _shake(t, h * 0.8, 5.0)), v[6]


def _quintic(p0, v0, a0, p1, v1, a1, h, u):
    """From (p0, v0, a0) to (p1, v1, a1) in h seconds; u = 0 .. 1."""
    d = p1 - p0
    v0, v1, a0, a1 = v0 * h, v1 * h, a0 * h * h, a1 * h * h
    c3 = 10 * d - 6 * v0 - 4 * v1 - 1.5 * a0 + 0.5 * a1
    c4 = -15 * d + 8 * v0 + 7 * v1 + 1.5 * a0 - a1
    c5 = 6 * d - 3 * (v0 + v1) - 0.5 * a0 + 0.5 * a1
    return p0 + v0 * u + 0.5 * a0 * u * u + c3 * u ** 3 + c4 * u ** 4 + c5 * u ** 5


def _state(t, e=1e-3):
    a, b, c = (sum(([*x[0], x[2]] for x in [_beside(t + d)]), []) for d in (-e, 0.0, e))
    return b, [(r - p) / (2 * e) for p, r in zip(a, c)], [(p - 2 * q + r) / (e * e) for p, q, r in zip(a, b, c)]


_S0 = _state(SPLIT)


def _down(t):
    """From square beside it to the old key on the forecourt, behind and below it all the way."""
    h = HANDOVER - SPLIT
    u = min(1.0, (t - SPLIT) / h)
    end, endv = (*END[0], END[2]), (*END_V[0], END_V[2])
    v = [_quintic(p, q, a, e, w, b, h, u) for p, q, a, e, w, b in zip(*_S0, end, endv, BRAKE)]
    pos = tuple(v[:3])
    if t >= LET_GO:
        return pos, _add(pos, _ray(*_aim(t))), v[3]
    j = ride.smooth(4.1, 4.4, t)
    held = _add(_centre(t), _shake(t, _hand(t) * 0.8, 5.0))
    return pos, _mix(_beside(t)[1], held, j) if t < 4.4 else held, v[3]


LET_GO = 4.88                                                      # from here it swings down to the place shots.py looks at


def _angles(p, q):
    d = [b - a for a, b in zip(p, q)]
    far = math.sqrt(sum(x * x for x in d))
    return math.atan2(d[0], d[1]), math.asin(d[2] / far), far


def _ray(yaw, pitch, far):
    return far * math.sin(yaw) * math.cos(pitch), far * math.cos(yaw) * math.cos(pitch), far * math.sin(pitch)


_swing = {}


def _aim(t):
    """Yaw, pitch and distance of the look, one smooth swing from the pair to the handover, arriving as shots.py leaves."""
    if not _swing:
        e = 2e-3
        a = [_angles(*_down(LET_GO - k * e)[:2]) for k in (1, 2, 3)]
        now = [3 * x - 3 * y + z for x, y, z in zip(*a)]
        v0 = [(x - y) / e - 0.0 for x, y, _ in zip(*a)]
        ends = []
        for late in (-e, 0.0):
            ends.append(_angles(_add(END[0], END_V[0], late), _add(END[1], END_V[1], late)))
        v1 = [(y - x) / e for x, y in zip(*ends)]
        _swing.update(p0=now, v0=v0, p1=ends[1], v1=v1)
    h = HANDOVER - LET_GO
    u = min(1.0, (t - LET_GO) / h)
    w = _swing
    return [_quintic(p, v, 0.0, q, z, 0.0, h, u) for p, v, q, z in zip(w['p0'], w['v0'], w['p1'], w['v1'])]


def _second(t):
    v = _tail.at(t)
    u = min(t, ride.LAND_2)
    p = ride.pair2(u)['pos']
    ahead = 3.4 * (1 - ride.smooth(55.6, 56.5, t))                 # up the road at first, to see the end of it coming
    on = (p[0], p[1] + ahead, p[2] + 0.75 - 0.10 * ahead)
    k = ride.smooth(57.2, 58.5, t)
    s = 0.05 - 0.025 * ride.smooth(56.0, 57.0, t)
    drift = _add(OVER, (0.0, 0.35, 0.25), t - 59.0)
    return _add(tuple(v[:3]), _shake(t, s, 2.0)), _add(_mix(on, drift, k), _shake(t, s * 1.2, 7.0)), v[3]


def camera(t):
    if t >= ride.LOOP:
        t -= ride.DURATION
    if t > 20.0:
        return _second(t)
    return _beside(t) if t <= SPLIT else _down(t)


def velocity(t, e=1.0 / 240):
    if t >= ride.LOOP:
        t -= ride.DURATION
    f = _second if t > 20.0 else lambda q: _beside(q) if q <= SPLIT else _down(q)
    a, b = f(t - e)[0], f(t + e)[0]
    return tuple((q - p) / (2 * e) for p, q in zip(a, b))


def focus(t):
    if t >= ride.LOOP:
        t -= ride.DURATION
    if t > 20.0:
        p = ride.pair2(min(t, ride.LAND_2))['pos']
        return (p[0], p[1], p[2] + 0.72)
    return ride.centre(t)


def fstop(t):
    """The sunny page a little shallow, like a lens on a small, close thing; the storm deeper, so the road's end is
    sharp; open again for the transformation; deep for the view down."""
    if t >= ride.LOOP:
        t -= ride.DURATION
    s = ride.smooth
    if t > 20.0:
        return 4.0 + 4.0 * s(56.0, 57.5, t)
    v = 3.2 + 1.8 * s(1.9, 2.4, t)
    v += (2.4 - 5.0) * s(2.8, 3.25, t)
    return v + 0.6 * s(4.1, 5.0, t)


def on_screen(t, points, size=(2560, 1440)):
    """Where world points fall in the picture, for checks: a list of (x, y, depth) in pixels."""
    pos, target, lens = camera(t)
    f = [b - a for a, b in zip(pos, target)]
    n = math.sqrt(sum(q * q for q in f))
    f = [q / n for q in f]
    r = (f[1], -f[0], 0.0)
    n = math.hypot(*r[:2])
    r = (r[0] / n, r[1] / n, 0.0)
    up = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    k = lens / 36.0 * size[0]
    out = []
    for p in points:
        d = [a - b for a, b in zip(p, pos)]
        x, y, z = (sum(a * b for a, b in zip(d, q)) for q in (r, up, f))
        out.append((size[0] / 2 + k * x / z, size[1] / 2 - k * y / z, z) if z > 1e-3 else (None, None, z))
    return out


if __name__ == '__main__':
    def box(p):
        """The pair's outline in the world, from its own size: tyres, tail, crest and bill."""
        h, q, r = (math.radians(p[k]) for k in ('heading', 'pitch', 'roll'))
        out = []
        for x, y, z in ((-0.71, 0, 0.27), (0.71, 0, 0.27), (-0.45, 0, 0.0), (0.45, 0, 0.0), (-0.42, 0, 0.75), (0.12, 0, 1.08),
                        (0.72, 0, 0.80), (0.2, 0, 1.0)):
            x, y, z = (v * p['scale'] for v in (x, y, z))
            y, z = y * math.cos(r) - z * math.sin(r), y * math.sin(r) + z * math.cos(r)
            x, z = x * math.cos(q) + z * math.sin(q), -x * math.sin(q) + z * math.cos(q)
            x, y = x * math.cos(h) - y * math.sin(h), x * math.sin(h) + y * math.cos(h)
            out.append((p['pos'][0] + x, p['pos'][1] + y, p['pos'][2] + z))
        return out

    last = None
    for k in range(-6, 63):
        t = k / 12.0
        pos, tgt, lens = camera(t if t >= 0 else t + 60)
        s = [q for q in on_screen(t if t >= 0 else t + 60, box(ride.pair(t)))]
        xs, ys = [q[0] for q in s if q[0] is not None], [q[1] for q in s if q[0] is not None]
        v = velocity(t if t >= 0 else t + 60)
        yaw = math.degrees(math.atan2(tgt[1] - pos[1], pos[0] - tgt[0]))
        print('%6.2f cam %6.2f %7.2f %6.2f  lens %4.1f  yaw %5.1f  speed %5.1f  dist %4.1f  pair x %5.0f..%5.0f  y %5.0f..%5.0f'
              % (t, *pos, lens, yaw, math.hypot(*v), math.dist(pos, ride.centre(t)), min(xs), max(xs), min(ys), max(ys)))
    print()
    for k in range(0, 45, 3):
        t = 55.1 + k / 10
        pos, tgt, lens = camera(t)
        P = [(0, -58, 31), (0, -9, 0), (0, 3, 46), (-52, 0, 15), (52, 0, 15), tuple(focus(t))]
        print('%6.2f cam %5.2f %7.2f %6.2f  speed %5.1f | road end, gate, spire, wings, bird: %s' % (
            t, *pos, math.hypot(*velocity(t)), '  '.join('%5.0f,%5.0f' % q[:2] if q[0] is not None else 'behind' for q in on_screen(t, P))))
    print('handover', camera(5.2), velocity(5.2 - 1 / 240))
    print('loop', camera(0.0), camera(60.0))
