"""What the butterfly does in the room, as a pure function of film time. Only numpy: pose(t) gives matrices, api.py turns them into keyframes.
Root frame: metres, +y to its head, +x its right, +z its back. World: DESIGN.md."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import clock, eyes
from clock import BEAT, MUSIC, smooth, smoother, lerp

MM = .001
RIM_R, RIM_IN, RIM_Z = .0565, .0537, .0120        # the cup's lip (hands/cupshape.py): outer and inner grip, crest height above the brew. set_rim() changes them
HIP = {0: (1.1, 3.6, -3.3), 1: (1.4, .7, -3.8), 2: (1.4, -2.2, -3.6)}; LEN = {0: (5.2, 5.0, 4.6), 1: (7.4, 7.2, 6.6), 2: (7.8, 8.4, 7.4)}
LAND, OPEN, OFF, FLASH, GONE = 6.66, 7.007, 13.60, 55 * BEAT, 24.62      # lands, opens, takes off, opens over our eyes (24.088), has slipped up between our brows. The strongest picture is on the beat, not the start of the move:
                                                                     # blue flash 7.00, both wings blue to us over our eyes 24.09, first great stroke 68.33
SHUT = dict(F=88.7, H=84.6)                                          # as far as the wings close (degrees): the two sides just do not touch. frames.py measures it
LAND2, OPEN2, OFF2, GONE2 = 63.40, 63.94, 129 * MUSIC - 7.0 - MUSIC / 8, 70.0      # in the last part of the film the music's beats lie at k * MUSIC - 7. It leaps at 68.256: the middle of the first pull down is on 68.328
THERE = ((5.30, GONE), (62.30, GONE2))            # when it exists at all


def set_rim(outer=None, inner=None, height=None):
    global RIM_R, RIM_IN, RIM_Z
    RIM_R, RIM_IN, RIM_Z = outer or RIM_R, inner or RIM_IN, height if height is not None else RIM_Z


# ---------------------------------------------------------------- small maths
def rx(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unit(v):
    return v / (np.linalg.norm(v) + 1e-12)


def frame(y, z):
    """Rotation whose y axis is y and whose z axis is as near to z as can be."""
    y = unit(np.asarray(y, float)); x = np.cross(y, z); x = unit(x); return np.stack([x, y, np.cross(x, y)], 1)


def mat(R, p):
    m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m


def quat(R):
    w = math.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    if w > .1:
        q = np.array([w, (R[2, 1] - R[1, 2]) / 4 / w, (R[0, 2] - R[2, 0]) / 4 / w, (R[1, 0] - R[0, 1]) / 4 / w])
    else:
        i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(max(1e-12, 1 + R[i, i] - R[j, j] - R[k, k])) * 2; q = np.zeros(4); q[0] = (R[k, j] - R[j, k]) / s; q[1 + i] = s / 4; q[1 + j] = (R[j, i] + R[i, j]) / s; q[1 + k] = (R[k, i] + R[i, k]) / s
    return q / np.linalg.norm(q)


def unquat(q):
    w, x, y, z = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def blend(A, B, k):
    """Turns from rotation A to B."""
    if k <= 0 or k >= 1:
        return A if k <= 0 else B
    a, b = quat(A), quat(B); d = a @ b; b = -b if d < 0 else b; th = math.acos(min(1, abs(d)))
    return unquat(unit(a * math.sin((1 - k) * th) + b * math.sin(k * th)) if th > 1e-4 else unit(lerp(a, b, k)))


class Spline:
    """Smooth curve (continuous bending) through keys (t, values...)."""
    def __init__(s, keys):
        k = np.array(keys, float); s.t, y = k[:, 0], k[:, 1:]; n = len(k); h = np.diff(s.t); A = np.zeros((n, n)); r = np.zeros_like(y); A[0, 0] = A[-1, -1] = 1
        for i in range(1, n - 1):
            A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
        s.m, s.y, s.h = np.linalg.solve(A, r), y, h

    def __call__(s, t):
        t = min(max(t, s.t[0]), s.t[-1]); i = min(max(int(np.searchsorted(s.t, t, side="right")) - 1, 0), len(s.h) - 1); h = s.h[i]; a, b = (s.t[i + 1] - t) / h, (t - s.t[i]) / h
        return a * s.y[i] + b * s.y[i + 1] + ((a**3 - a) * s.m[i] + (b**3 - b) * s.m[i + 1]) * h * h / 6


def keyed(keys, t):
    """Eased steps between (t, value) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t < b:
            return lerp(x, y, smoother(a, b, t))
    return keys[-1][1]


def drift(t, seed, rate=.5):
    r = np.random.default_rng(seed); return sum(math.sin(2 * math.pi * rate * r.uniform(.5, 1.9) * t + r.uniform(0, 6.28)) * r.uniform(.5, 1) for _ in range(4)) / 2.4


# ---------------------------------------------------------------- flight
def beat(t):
    """Wing beats: two on every beat of the music (3.4 a second). Each flight begins, or ends on the rim, with the wings up (whole number)."""
    return 2 * (t - (LAND if t < 10 else OFF if t < 40 else LAND2 if t < 66 else OFF2)) / MUSIC


def spread(t, a, b):
    """The wings open: 0 shut at a, 1 wide at b. Fast at first, a tiny swing past flat, then rest."""
    x = min(1.0, max(0.0, (t - a) / (b - a))) ** .56; return x * x * (3 - 2 * x)


def flap(ph, deep=1.0):
    """Wing angle (degrees, 90 = shut over the back) at phase ph: slow at the top, a hard pull down."""
    x = 2 * math.pi * (ph % 1.0); return 24 + 57 * deep * math.cos(x - .30 * math.sin(x))


PATH1 = Spline([(5.10, -1.40, 2.72, 1.19), (5.40, -.854, 2.165, 1.074), (5.70, -.408, 1.624, .985), (6.00, -.165, 1.115, .835), (6.15, -.095, .903, .728), (6.30, -.064, .715, .640), (6.43, -.058, .556, .583), (6.54, -.062, .446, .552), (6.61, -.0590, .387, .5335), (LAND, -.0545, .3627, .5235)])      # between the low sun and the healer's face, sinking evenly with our eyes
PATH2 = Spline([(13.60, -.0475, .3828, .5235), (13.78, -.10, .47, .62), (14.05, -.36, .78, .84), (14.45, -.86, 1.55, 1.18), (14.95, -1.20, 2.55, 1.52), (15.5, -.85, 3.30, 2.15), (16.1, -1.35, 3.75, 2.95), (16.9, -2.35, 2.9, 3.6), (17.8, -2.0, 1.2, 4.4),
                (18.8, .2, .6, 5.0), (19.7, 1.7, 1.6, 5.5), (20.4, .9, 2.0, 5.9), (21.0, -1.05, 1.0, 6.1), (21.45, -1.45, -.55, 6.15), (21.9, .1, -1.55, 6.05), (22.3, 1.25, -.55, 5.75), (22.62, .75, .62, 4.95), (22.92, -.40, .60, 3.95), (23.2, -.30, .47, 2.95),
                (23.46, .08, .22, 2.10), (23.66, .06, .085, 1.50), (23.82, .015, .030, 1.19), (23.98, .002, .006, 1.086), (24.10, 0, .001, 1.066), (24.20, 0, -.008, 1.060), (24.32, .006, -.052, 1.040), (24.44, .018, -.150, 1.000), (GONE, .05, -.36, .95)])
PATH3 = Spline([(62.2, 1.3, 2.6, 2.5), (62.6, .95, 1.75, 1.75), (62.9, .15, 1.15, 1.10), (63.12, -.22, .72, .78), (63.28, -.09, .50, .615), (63.40, -.030, .403, .5235)])
PATH4 = Spline([(OFF2, -.030, .403, .5235), (68.42, -.004, .428, .563), (68.60, .078, .520, .585), (68.80, .240, .665, .612), (69.0, .465, .815, .682), (69.2, .745, .935, .779), (69.4, 1.06, 1.01, .898), (69.6, 1.41, 1.04, 1.035), (GONE2, 2.15, 1.02, 1.37)])


def glide(t):
    """0 = beating, 1 = gliding on stiff wings: short rests between bursts, as morphos do."""
    g = 0.0
    for a, b in ((14.62, 14.98), (15.75, 16.2), (17.3, 17.9), (19.2, 19.8), (21.25, 21.5), (22.02, 22.24), (62.45, 62.66), (69.62, 69.9)):
        g = max(g, smooth(a - .09, a + .05, t) * (1 - smooth(b - .05, b + .09, t)))
    return g


def fly(t, path):
    """Position, rotation, wings in free flight."""
    ph, g = beat(t), glide(t); d = .05; edge = min(smooth(path.t[0], path.t[0] + .16, t), 1 - smooth(path.t[-1] - .16, path.t[-1] - .02, t)) if path is not PATH4 else smooth(path.t[0], path.t[0] + .16, t)
    if path is PATH1:
        edge = 1 - smooth(6.0, LAND - .02, t)                 # calmer and calmer as it comes down
    if path is PATH2:
        edge *= 1 - .92 * smooth(23.62, 23.90, t)
    p = path(t); v = (path(t + d) - path(t - d)) / (2 * d); wide = .16; a = (path(t + wide) - 2 * path(t) + path(t - wide)) / wide**2; x = 2 * math.pi * ph
    p = p + edge * (np.array([.020 * drift(t, 3, 1.5), .020 * drift(t, 4, 1.4), .012 * drift(t, 5, 1.7)]) + np.array([0, 0, .017 * (1 - .8 * g) * math.cos(x - 1.5 * math.pi)]))
    vw = (path(t + .13) - path(t - .13)) / .26; h = np.array([vw[0], vw[1], 0]); sp = np.linalg.norm(h); h = unit(h) if sp > .05 else np.array([0, 1.0, 0]); side = np.cross(h, [0, 0, 1.0]); lat = float(a @ side)
    bank = math.degrees(math.atan2(lat, 9.8)) * 1.5; bank = max(-78, min(78, bank)) + 7 * drift(t, 6, .9); climb = math.degrees(math.atan2(v[2], max(sp, .4)))
    pitch = 17 + .38 * max(-60, min(60, climb)) + (1 - g) * 9 * math.sin(x + .5) * edge
    R = np.stack([side, h, [0, 0, 1.0]], 1) @ rx(pitch) @ ry(bank); wings = lerp(flap(ph, .93 + .10 * drift(t, 7, .6)), 13 + 3 * drift(t, 8, 2.0), g); vel = -math.sin(x - .3 * math.sin(x)) * (1 - g)
    return p, R, dict(phi=wings, lag=(9.0 * vel), sweep=lerp(-4 + 7 * math.cos(x), -9, g), twist=-1.15 * vel, bend=-.95 * vel + .28 * (1 - g), ripple=.7 * math.sin(x + 1.2) * (1 - g))


# ---------------------------------------------------------------- on the cup's rim
STRIDE = 5.6            # degrees of rim a step
TH, TH2 = 172.0, 134.0; YAW = (-38.0, -8.0, -10.0)  # where on the rim it lands (degrees, 0 = right, 90 = far side): evening, morning


def steps(t):
    return keyed([(8.30, 0.), (8.78, 1.), (8.90, 1.), (9.38, 2.), (11.10, 2.), (11.55, 3.), (12.55, 3.), (12.95, 4.)], t) if t < 40 else keyed([(64.6, 0.), (65.0, 1.), (65.1, 1.), (65.5, 2.)], t)


def rim(t, deg, r=None, up=0.0):
    c = eyes.cup(t)["pos"]; a = math.radians(deg); r = RIM_R if r is None else r; return c + np.array([math.cos(a) * r, math.sin(a) * r, RIM_Z + up])


def seat(t):
    """Where the body rests on the rim: position, rotation, wings."""
    first = t < 40; land, op = (LAND, OPEN) if first else (LAND2, OPEN2); th0 = TH if first else TH2; th = th0 - STRIDE * steps(t); s = t - land; p = rim(t, th, (RIM_R + RIM_IN) / 2)
    a = math.radians(th); ahead = np.array([math.sin(a), -math.cos(a), 0])
    # a landing has weight: the legs give, the body rocks and comes to rest; it steadies itself with its wings
    rock = (.5 if first else 1) * math.exp(-5.2 * max(s, 0)) * smooth(-.02, .05, s); dip = -.0026 * rock * math.cos(17 * s) * smooth(0, .03, s); br = math.sin(2 * math.pi * t / 1.9)
    walk = abs(math.sin(math.pi * steps(t))); up = .0103 + dip + .00018 * br + .0005 * walk; t0, t1 = (op - .107, op + .072) if first else (op - .26, op + .10); opened = spread(t, t0, t1)
    lean = lerp(-34, -8.0, smoother(t0 - .08, op + .13, t)); lean = lerp(-8, lean, smoother(0, .30, s)) + 9 * rock * math.sin(15 * s) + 1.2 * drift(t, 21, .5) + 2.2 * walk * math.sin(2 * math.pi * steps(t))
    pitch = lerp(16, 9, opened) + 10 * rock * math.cos(13 * s) + .8 * drift(t, 22, .4); head = lerp(YAW[0], YAW[1], smoother(t0 - .08, op + .20, t)) + YAW[2] * smooth(8.6, 9.5, t)
    if not first:
        lean = lerp(-20, 2, smoother(t0, op + .3, t)) + 9 * rock * math.sin(15 * s); head = lerp(4, 10, opened)
    crouch = smooth(OFF - .16, OFF - .03, t) if first else smoother(OFF2 - .30, OFF2 - .01, t); up -= .0022 * crouch; pitch += 9 * crouch
    R = frame(ahead, [0, 0, 1.0]) @ rz(head) @ rx(pitch) @ ry(lean); p = p + np.array([0, 0, up]) + R[:, 0] * 0.0
    # wings: up at touchdown, one steadying half beat, shut; then the slow opening on the music
    shut = 78 + 9 * smoother(0, .20, s) if first else 60 + 28 * smoother(.02, .34, s) - 30 * math.exp(-((s - .125) / .055) ** 2)      # in the evening they simply close: one movement less before the blue
    wave = smooth(op + .45, op + 1.1, t); breathe = .5 - .5 * math.cos(2 * math.pi * (t - (OPEN if first else 128 * MUSIC - 7.0)) / clock.MUSIC_BAR); deep = lerp(10, 34, smooth(9.2, 10.6, t)) if first else 40      # it breathes: flat on every bar, half raised between
    openphi = 7 + 1.6 * drift(t, 23, .45) - 11 * math.exp(-((t - t1 - .035) / .065) ** 2) * opened + 2.5 * math.exp(-((t - t1 - .19) / .07) ** 2) + wave * deep * breathe; phi = lerp(shut, openphi, opened)
    for w0 in ((8.30, 9.38), (11.1, 12.95)) if first else ((64.6, 65.5),):                         # it half lifts its wings for balance when it walks
        phi += 10 * smooth(w0[0] - .1, w0[0] + .3, t) * (1 - smooth(w0[1] - .2, w0[1] + .4, t))
    phi = lerp(phi, 84, crouch); return p, R, dict(phi=phi, lag=0.0, sweep=lerp(-24, -15, opened) - 9 * crouch, twist=.10 * drift(t, 24, .7), bend=.12 + .55 * math.sin(math.pi * opened) + .05 * drift(t, 25, .8), ripple=.25)


def feet(t):
    """The six claws on the lip (world), in the order of legs 0 to 2, right then left. Each foot stays where it was set until its own step."""
    first = t < 40; th0 = TH if first else TH2; p = steps(t); out = {}
    for k, ahead in ((0, 12.2), (1, .5), (2, -11.6)):
        for j, sd in enumerate("RL"):
            off = .5 if (k + j) % 2 else 0.0; q = p + off; n = math.floor(q); u = q - n; sw = smoother(.55, 1.0, u); go = (n + sw - (.5 if off else 0)) * STRIDE + (1.6 if j else -1.0)
            out[k, sd] = rim(t, th0 - go - ahead, RIM_IN if sd == "R" else RIM_R, -.0021 + .0032 * math.sin(math.pi * sw))
    return out


# ---------------------------------------------------------------- legs
def leg(k, sd, claw, back):
    """Two-bone reach from the hip to a foot. claw: tip of the foot in the root frame, mm; back: direction from the claw to the ankle. Gives three matrices in the root frame (metres)."""
    m = 1 if sd == "R" else -1; hip = np.array(HIP[k], float) * [m, 1, 1]; f, t, g = LEN[k]; ankle = claw + unit(back) * (g + .35); d = ankle - hip; L = np.linalg.norm(d); lim = (f + t) * .985
    if L > lim:                                             # too far: the foot stretches out towards it
        for _ in range(8):
            ankle = hip + unit(ankle - hip) * lim; ankle = claw + unit(ankle - claw) * (g + .35)
        d = ankle - hip; L = min(np.linalg.norm(d), lim); d = unit(d) * L; ankle = hip + d
    L = max(L, abs(f - t) + .3); e = unit(d); pole = np.array([m * .75, (.35, .1, -.35)[k], 1.0]); pole = unit(pole - e * (pole @ e)); c = (f * f + L * L - t * t) / (2 * f * L); knee = hip + e * f * c + pole * f * math.sqrt(max(0, 1 - c * c))
    return [mat(frame(knee - hip, pole), hip * MM), mat(frame(ankle - knee, pole), knee * MM), mat(frame(claw - ankle, pole), ankle * MM)]


TUCK = {0: ((1.5, 1.0, -6.6), (.1, .9, .5)), 1: ((1.9, -8.5, -5.6), (.1, 1, .15)), 2: ((1.6, -15.5, -4.6), (0, 1, .12))}


# ---------------------------------------------------------------- everything together
def pose(t):
    """dict(root = 4x4 world, parts = {name: 4x4 in the root or head frame}, keys = {object: {shape key: value}}), or None when it is not there."""
    if not any(a <= t <= b for a, b in THERE):
        return None
    grip, planted = 0.0, None
    if t < LAND + .5 or 62 < t < LAND2 + .5:
        path, land = (PATH1, LAND) if t < 40 else (PATH3, LAND2); q, Q, w = seat(t); planted = feet(t); near = smoother(land - .30, land + .0, t); turn = smooth(land - .60, land + .02, t) if t < 40 else near; grip = smooth(land - .13, land, t)
        if t < land:
            p, R, x = fly(t, path); s = land - t; flare = smooth(land - .34, land - .12, t) * (1 - smooth(land - .07, land + .02, t)); R = blend(R @ rx(34 * flare), Q, turn)
            x["phi"] = lerp(x["phi"], w["phi"], smooth(land - .09, land, t)); x["sweep"] = lerp(x["sweep"], w["sweep"], near) + 9 * flare; x["twist"] = lerp(x["twist"], w["twist"], near); x["bend"] = lerp(x["bend"], w["bend"], near) + .5 * flare; x["ripple"] *= 1 - near; x["lag"] *= 1 - near
            p = p + smoother(land - .12, land, t) * (q - path(land)); w = x
        else:
            p, R = q, Q
    elif t < OFF or LAND2 < t < OFF2:
        p, R, w = seat(t); planted = feet(t); grip = 1.0
    elif t < 40:
        p, R, w = fly(t, PATH2); q, Q, x = seat(min(t, OFF)); k = smoother(OFF, OFF + .22, t); p = p + (1 - k) * (seat(OFF)[0] - PATH2(OFF)); R = blend(Q, R, k); planted = feet(OFF); grip = 1 - smooth(OFF + .015, OFF + .07, t)
        w["phi"] = lerp(84, w["phi"], smooth(OFF, OFF + .10, t))
        if t > 23.3:                                           # over our eyes: it glides down with the light of the opening in its wings, shuts them, rolls over, and opens its blue to us on the beat; then it slips up between our brows
            k = smoother(23.36, 23.64, t); roll = 180 * smoother(23.83, 24.03, t) - 78 * smoother(24.20, 24.37, t); still = smooth(23.60, 23.70, t)
            over = rz(180 + 7 * math.sin(3.1 * (t - 23.9))) @ rx(9 * math.sin(5.0 * (t - 24.02)) + 14 * smooth(23.5, 23.66, t) * (1 - smooth(23.74, 23.86, t))) @ ry(roll + 6 * drift(t, 31, 1.2) * (1 - smooth(23.7, 23.9, t))); R = blend(R, over, k)
            opened = spread(t, FLASH - .080, FLASH + .008); phi = lerp(w["phi"], 7, still); phi = lerp(phi, 86, smoother(23.81, 23.95, t)); phi = lerp(phi, 2, opened) - 7 * math.exp(-((t - FLASH - .040) / .026) ** 2) * opened; phi = lerp(phi, 86, smoother(24.19, 24.33, t))
            w = dict(phi=phi, lag=w["lag"] * (1 - still), sweep=lerp(w["sweep"], -9 - 5 * opened, still), twist=w["twist"] * (1 - still), bend=lerp(w["bend"], .15 + .8 * math.sin(math.pi * opened) - .5 * math.sin(math.pi * smoother(24.19, 24.33, t)), still), ripple=w["ripple"] * (1 - still) + .2 * still)
    else:
        p, R, w = fly(t, PATH4); q, Q, x = seat(OFF2); k = smoother(OFF2, OFF2 + .2, t); p = p + (1 - k) * (q - PATH4(OFF2)); R = blend(Q, R, k); planted = feet(OFF2); grip = 1 - smooth(OFF2 + .015, OFF2 + .07, t); w["phi"] = lerp(84, w["phi"], smooth(OFF2, OFF2 + .05, t))
    parts, keys = {}, {}; air = 1 - grip
    flat = 1 - smooth(62, 84, w["phi"]); w = dict(w, bend=lerp(-.10, w["bend"], flat), twist=w["twist"] * flat, ripple=w["ripple"] * flat)      # shut wings lie smooth against each other
    for sd, m in (("R", 1), ("L", -1)):
        n = {"R": 0, "L": 9}[sd]; phi = w["phi"] + .8 * drift(t, 40 + n, .8)
        for k, extra, lag in (("F", 3.4, 0.0), ("H", 0.0, 1.0)):
            f = min(phi + extra + lag * w["lag"] * .55, SHUT[k]); sw = w["sweep"] if k == "F" else -.25 * w["sweep"] - 2
            parts[f"{k}_{sd}"] = mat(ry(-f * m) @ rz(sw * m) @ rx(3.0 * w["twist"]), None if False else np.array({"F": (2.6, 1.6, 1.8), "H": (2.6, -1.8, .75)}[k]) * [m, 1, 1] * MM)
            keys[f"{k}_{sd}"] = dict(bend=w["bend"] * (1.0 if k == "F" else .8), twist=w["twist"] * (1.0 if k == "F" else .7), ripple=w["ripple"])
    still = 1 - air; parts["head"] = mat(rz(5 * drift(t, 50, .35) * still) @ rx(-6 + 4 * drift(t, 51, .3) * still), np.array([0, 6.0, -.3]) * MM)
    beatx = 2 * math.pi * beat(t); parts["abdomen"] = mat(rx((3.5 * math.sin(beatx + 2.2) - 4) * air + (2.0 + 1.3 * math.sin(2 * math.pi * t / 1.9)) * still) @ rz(1.5 * drift(t, 52, .3)), np.array([0, -4.0, -.6]) * MM); keys["abdomen"] = dict(curl=.15 + .22 * air * math.sin(beatx + 1.6) + .10 * drift(t, 53, .4))
    for sd, m in (("R", 1), ("L", -1)):
        n = 60 if m > 0 else 70; tap = max(0, drift(t, n + 3, .55) - .45) * 24 * still; parts[f"antenna_{sd}"] = mat(rz(-m * (23 + 5 * drift(t, n, .7) - 4 * air)) @ rx(27 + 6 * drift(t, n + 1, .9) - tap - 5 * air), np.array([m * .55, 1.9, 1.15]) * MM)
        keys[f"antenna_{sd}"] = dict(bend=.25 + .35 * drift(t, n + 2, .8) + .35 * air * math.sin(beatx + .7) - tap * .02, side=.25 * drift(t, n + 4, .6))
    inv = np.linalg.inv(mat(R, p))
    for k in (0, 1, 2):
        for sd, m in (("R", 1), ("L", -1)):
            claw, back = [np.array(v, float) * [m, 1, 1] for v in TUCK[k]]; claw = claw + np.array([.3 * drift(t, 80 + k, 1.2), .5 * drift(t, 83 + k, 1.1), .4 * drift(t, 86 + k, 1.3)])
            if planted is not None and grip > 0:
                c = (inv @ np.r_[planted[k, sd], 1])[:3] / MM; b = inv[:3, :3] @ np.array([0, 0, 1.0]); reach = (.25, -.0, -.0)[k]; b = unit(b * .95 + np.array([-m * .10, (-.75, .10, .75)[k], 0]) * .8); claw = lerp(claw, c, grip); back = lerp(unit(back), b, grip)
            for part, M in zip(("femur", "tibia", "foot"), leg(k, sd, claw, back)):
                parts[f"leg{k}_{part}_{sd}"] = M
    return dict(root=mat(R, p), parts=parts, keys=keys, phi=w["phi"], grip=grip)


def focus(t):
    """(distance, f-stop) for our eyes while they look at it: the middle of the wings, with the small pupil of a real eye."""
    if 22.9 < t < 24.95:                                       # over our eyes: bright light, a pupil like a pinhole. Wings and roof are both clear
        k = smoother(22.9, 23.6, t) * (1 - smoother(24.4, 24.95, t)); return 1 / lerp(1 / 7.5, 1 / .36, k), 5.6 * (22 / 5.6) ** k
    q = pose(t); e = np.linalg.inv(eyes.eye(t)["m"]); d = []
    for sd, m in (("R", 1), ("L", -1)):
        for k, c in (("F", (34, 10)), ("H", (25, -24))):
            d.append(-(e @ q["root"] @ q["parts"][f"{k}_{sd}"] @ np.array([c[0] * m * MM, c[1] * MM, 0, 1]))[2])
    return float(np.mean(sorted(d)[:3]) * .5 + np.mean(d) * .5), 11.0


if __name__ == "__main__":
    last = None
    for t in np.r_[np.arange(5.4, 7.8, .1), np.arange(13.5, 26.4, .4), np.arange(62.4, 68.8, .2)]:
        q = pose(float(t)); e = eyes.eye(float(t)); P = np.linalg.inv(e["m"]) @ q["root"][:, 3]; h = math.tan(math.radians(e["hfov"] / 2)); d = np.linalg.norm(P[:3]); on = f"x {P[0] / -P[2] / h:5.2f} y {P[1] / -P[2] / h:5.2f}" if P[2] < 0 else "behind        "
        print(f"{t:6.2f} pos {np.round(q['root'][:3, 3], 3)} {on} dist {d:5.2f} wide {2 * math.degrees(math.atan(.07 / d)) / e['hfov']:.2f} phi {q['phi']:5.0f} grip {q['grip']:.2f}")
