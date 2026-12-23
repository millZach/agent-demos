"""The head as a distance field, in millimetres. No Blender in here.
Axes: x = the person's right, y = forward (where the face looks), z = up. Origin = the middle between the two eyeballs.
A base form passes through about 150 landmark points (thin plate spline on directions from a middle point); nose, lips, lids, ears and neck are
added to it as solid parts, and small forms (philtrum, folds, tendons) as strokes. The mouth is sculpted a little open; closing it is a muscle (muscles.py).

  mesh(who) -> dict(v, f, sym)      v in mm, f quads, sym = v in the symmetric space all the features and muscles are written in"""
import math
import numpy as np
from numba import njit, prange
from scipy.interpolate import RBFInterpolator

C0 = np.array([0., -55., -5.])
EX, EYE_R, LID_R = 31.5, 12.0, 13.75

# ---------------------------------------------------------------- landmark points, half a face (x >= 0), no nose, no lips, eyes as shallow sockets
US = """
0 -75 120 ; 0 -30 113.5 ; 0 0 98.5 ; 0 13 82 ; 0 20.5 64 ; 0 24.2 48 ; 0 25.6 34 ; 0 25.0 20 ; 0 18.5 8 ; 0 14 -10 ; 0 16.5 -30
0 21.5 -46 ; 0 23.2 -58 ; 0 21.6 -69 ; 0 20.6 -78 ; 0 18.6 -86 ; 0 22.6 -98 ; 0 18.0 -107 ; 0 7 -111.5 ; 0 -10 -110 ; 0 -30 -106
0 -118 112 ; 0 -148 88 ; 0 -160 60 ; 0 -166 30 ; 0 -153 -5 ; 0 -130 -40
30 -75 114 ; 55 -75 97 ; 70 -78 72 ; 30 -30 107 ; 52 -35 88 ; 28 -2 93 ; 48 -10 74 ; 30 -118 106 ; 54 -115 86 ; 30 -148 82 ; 52 -138 62 ; 30 -160 40 ; 55 -143 32
30 -150 2 ; 55 -132 0 ; 30 -132 -35
15 19 64 ; 31 13.5 64 ; 46 1 64 ; 58 -17 64 ; 67 -42 66
15 23 48 ; 30 18.2 48 ; 45 7 48 ; 57 -11 48 ; 66 -32 48 ; 71.5 -55 48 ; 75 -85 48 ; 70 -120 48
15 24.6 34 ; 30 20.2 34 ; 44 10 34 ; 54 -5.5 34 ; 61 -24 34 ; 67 -45 34 ; 74 -80 34
14 24.8 21 ; 27 22.6 21 ; 40 15.8 21 ; 50 4.5 21 ; 57 -11.5 21 ; 63 -30 21 ; 69 -55 21 ; 73.5 -80 21 ; 70 -115 20
13 17.5 10 ; 23 14.8 11 ; 34 13.4 12 ; 44 9 12 ; 52.5 -2 11 ; 59.5 -19 10 ; 66 -42 10 ; 71 -70 10
12 11.5 0 ; 18 5.0 0 ; 31 5.5 0 ; 44 2.5 0 ; 50.5 -5.5 0 ; 57.8 -18 0 ; 64.2 -38 0 ; 69 -62 0
13 11.5 -10 ; 23 11.6 -11 ; 34 11.4 -11 ; 44 7.2 -10 ; 53.5 -3 -10 ; 61.5 -19 -10 ; 66.5 -36 -10 ; 69 -60 -10
14 12.2 -20 ; 24 15.0 -20 ; 34 15.8 -20 ; 45 11 -20 ; 55 -1.8 -20 ; 62.8 -18 -20 ; 66.6 -34 -20 ; 68 -55 -20
14 14.4 -32 ; 24 16.4 -32 ; 34 15.8 -32 ; 45 9.8 -32 ; 54.5 -4.4 -32 ; 61 -21 -32 ; 64 -38 -32 ; 65 -58 -32
14 17.2 -46 ; 24 16.0 -46 ; 34 12.6 -46 ; 44 5.6 -46 ; 52.4 -9 -46 ; 58 -26 -46 ; 60.6 -42 -46 ; 61 -60 -46
12 21.4 -60 ; 22 17.6 -60 ; 32 11.4 -60 ; 42 2.2 -60 ; 49.5 -11.4 -60 ; 55 -29 -60 ; 57.4 -45 -60 ; 57.5 -60 -60
12 20 -72 ; 22 16.2 -72 ; 31 9.4 -72 ; 40 -1 -72 ; 47 -14 -72 ; 52.4 -30 -72 ; 54.6 -47 -72 ; 54 -60 -72
12 17.8 -84 ; 21 13.4 -84 ; 30 5 -84 ; 37.6 -6 -84 ; 43.6 -20 -84 ; 48.4 -36 -84 ; 50 -50 -83
10 20.4 -97 ; 18.4 13.6 -97 ; 26 3 -96 ; 33 -9 -95 ; 39.6 -23 -93 ; 45 -38 -90
9 16.6 -106 ; 17 9.5 -105.5 ; 25 -2 -104 ; 32 -14 -102 ; 38 -28 -98.5
10 4 -110 ; 17 -9 -107.5 ; 22 -26 -103 ; 30 -45 -92 ; 46 -62 -78 ; 58 -90 -40 ; 64 -100 -15
"""


def points(text, edit=None):
    p = np.array([[float(q) for q in b.split()] for l in text.strip().splitlines() for b in l.split(";") if b.strip()])
    return p if edit is None else edit(p)


def edit_stranger(p):
    """Broader, squarer, heavier: brow ridge, jaw corners, chin, deeper temples and cheeks."""
    p = p.copy(); x, y, z = p.T
    g = lambda a, s: np.exp(-(a / s) ** 2)
    p[:, 1] += 2.6 * g(z - 20, 9) * g(x - 12, 26) - 2.0 * g(z - 48, 18) * g(x, 40) + 2.6 * g(z + 98, 12) * g(x, 20) - 1.6 * g(z + 46, 14) * g(x - 38, 13) - 1.0 * g(z + 8, 7) * g(x - 24, 14)
    p[:, 0] *= 1 + .075 * g(z + 84, 28) + .03 * g(z + 15, 14) - .02 * g(z - 25, 14)
    p[:, 2] -= 4.0 * np.clip((-z - 60) / 45, 0, 1)
    return p


class Head:
    pass


def head(who):
    h = Head(); h.who = who; m = who == "stranger"; h.points = points(US, edit_stranger if m else None)
    # numbers the features use. order matters: see N below
    d = dict(
        W=25.0 if not m else 27.0, gap=4.4, lipz=-68.6 if not m else -70.0, lipy=27.4 if not m else 27.0,         # mouth: half width, opening, height, forward
        hu=8.3 if not m else 6.5, hl=10.0 if not m else 9.1, full=1.0 if not m else .90,                            # heights of the red of the lips, fullness
        eu=4.25 if not m else 4.55, el=5.15 if not m else 4.9, tilt=1.0 if not m else -.3,                           # lids above and below the line of the corners, tilt
        nw=1.0 if not m else 1.13, nl=0.0 if not m else 2.2, nb=0.0 if not m else 1.6,                             # nose: width, length, bridge
        neck=46.0 if not m else 57.0, adam=.5 if not m else 3.2, hood=.6 if not m else 1.15, lines=.35 if not m else 1.0, ear=1.0 if not m else .965)
    h.p = d; h.a = np.array([d[k] for k in N]); h.table = table(h.points); return h


N = ["W", "gap", "lipz", "lipy", "hu", "hl", "full", "eu", "el", "tilt", "nw", "nl", "nb", "neck", "adam", "hood", "lines", "ear"]
W_, GAP, LIPZ, LIPY, HU, HL, FULL, EU, EL, TILT, NW, NL, NB, NECK, ADAM, HOOD, LINES, EAR = range(18)
NT, NP = 720, 361


def table(p):
    q = np.concatenate([p, p[p[:, 0] > 0] * [-1, 1, 1]]) - C0; r = np.linalg.norm(q, axis=1); d = q / r[:, None]
    f = RBFInterpolator(d, r, kernel="thin_plate_spline", smoothing=2e-5, degree=1)
    th = np.arange(NT) * 2 * np.pi / NT - np.pi; ph = np.linspace(-np.pi / 2, np.pi / 2, NP); T, P = np.meshgrid(th, ph, indexing="ij")
    D = np.stack([np.sin(T) * np.cos(P), np.cos(T) * np.cos(P), np.sin(P)], -1); R = f(D.reshape(-1, 3)).reshape(NT, NP)
    gt = (np.roll(R, -1, 0) - np.roll(R, 1, 0)) / (4 * np.pi / NT) / np.maximum(np.cos(P), .05); gp = np.gradient(R, ph, axis=1)
    K = 1 / np.sqrt(1 + (gt ** 2 + gp ** 2) / R ** 2)
    return np.stack([R, K], -1)


# ---------------------------------------------------------------- small tools
@njit(inline="always")
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * .25


@njit(inline="always")
def smax(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * .25


@njit(inline="always")
def ell(x, y, z, a, b, c):
    k0 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2); k1 = math.sqrt((x / a / a) ** 2 + (y / b / b) ** 2 + (z / c / c) ** 2)
    return k0 * (k0 - 1) / max(k1, 1e-6) if k0 > 1e-6 else -min(a, b, c)


@njit(inline="always")
def seg(x, y, z, ax, ay, az, bx, by, bz):
    """distance to a line piece, and where along it"""
    ux, uy, uz = bx - ax, by - ay, bz - az; px, py, pz = x - ax, y - ay, z - az
    h = (px * ux + py * uy + pz * uz) / (ux * ux + uy * uy + uz * uz); h = min(1.0, max(0.0, h))
    return math.sqrt((px - ux * h) ** 2 + (py - uy * h) ** 2 + (pz - uz * h) ** 2), h


@njit(inline="always")
def cone(x, y, z, ax, ay, az, ra, bx, by, bz, rb):
    d, h = seg(x, y, z, ax, ay, az, bx, by, bz)
    return d - (ra + (rb - ra) * h)


@njit(inline="always")
def g1(a, s):
    return math.exp(-(a / s) ** 2)


@njit(inline="always")
def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


@njit
def cubic(T, ch, u, v):
    i = int(math.floor(u)); j = int(math.floor(v)); a = u - i; b = v - j; out = 0.0
    wa = (-.5 * a + a * a - .5 * a ** 3, 1 - 2.5 * a * a + 1.5 * a ** 3, .5 * a + 2 * a * a - 1.5 * a ** 3, -.5 * a * a + .5 * a ** 3)
    wb = (-.5 * b + b * b - .5 * b ** 3, 1 - 2.5 * b * b + 1.5 * b ** 3, .5 * b + 2 * b * b - 1.5 * b ** 3, -.5 * b * b + .5 * b ** 3)
    for m in range(4):
        for n in range(4):
            out += wa[m] * wb[n] * T[(i + m - 1) % NT, min(NP - 1, max(0, j + n - 1)), ch]
    return out


@njit
def base(x, y, z, T):
    dx, dy, dz = x - C0[0], y - C0[1], z - C0[2]; r = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9
    u = (math.atan2(dx, dy) + math.pi) / (2 * math.pi) * NT; v = (math.asin(max(-1.0, min(1.0, dz / r))) + math.pi / 2) / math.pi * (NP - 1)
    return (r - cubic(T, 0, u, v)) * cubic(T, 1, u, v)


# ---------------------------------------------------------------- where the eye and mouth openings run (used by the paint and the muscles too)
@njit
def lids(ax, a):
    """for |x|: height of the upper and the lower lid edge, and u from the inner (0) to the outer (1) corner"""
    xi, xo = EX - 15.4, EX + 13.4; u = (ax - xi) / (xo - xi); q = min(1.0, max(0.0, u)); mid = -1.6 + (1.0 + a[TILT]) * q
    up = q ** .80; lo = q ** 1.28
    U = a[EU] * (1 - abs(2 * up - 1) ** 2.3); L = a[EL] * (1 - abs(2 * lo - 1) ** 2.2)
    return mid + U, mid - L, u


@njit
def mouth(ax, a):
    """for |x|: lip line, half opening up and down, outer edge of the red above and below, forward place of the lip line"""
    q = min(1.0, ax / a[W_]); s = 1 - q * q; zc = a[LIPZ] - .6 * g1(ax, 5.0) + .5 * g1(ax - 9, 6.0) - .3 * q ** 4
    g = a[GAP] * math.sqrt(max(0.0, 1 - (ax / (a[W_] - 1.2)) ** 2)) + .02
    ub = a[LIPZ] + (a[HU] + .9 * g1(ax - 5.2, 3.6) - .9 * g1(ax, 2.6)) * (1 - q ** 1.7) ** .9
    lb = a[LIPZ] - a[HL] * max(0.0, 1 - q ** 2.4) ** .85
    y = a[LIPY] - 12.6 * q ** 2.1
    return zc, .36 * g, .64 * g, ub, lb, y


@njit
def lip(y, z, zin, zout, yl, up, full, q):
    """one lip in the up-and-forward plane at this x: a full roll between the opening (zin) and the outer edge of the red (zout)"""
    c = .5 * (zin + zout); hh = .5 * abs(zout - zin) + .9 - .3 * q; b = (6.2 if up else 6.8) * full * (1 - .52 * q * q) + 1.2
    f = yl + (2.0 if up else 1.0) * full * (1 - q * q) - b                    # middle of the roll
    t = (z - c) / max(hh, .3); f -= (.9 if up else -.2) * t * (1 - q)         # the upper lip leans back towards its outer edge
    k0 = math.sqrt(((y - f) / b) ** 2 + ((z - c) / hh) ** 2); k1 = math.sqrt(((y - f) / b / b) ** 2 + ((z - c) / hh / hh) ** 2)
    return k0 * (k0 - 1) / max(k1, 1e-6) if k0 > 1e-6 else -min(b, hh)


# ---------------------------------------------------------------- our shoulders: the head is bent down, so the chest comes forward under the chin
N0 = np.array([0., -84., -158.])                                   # pit of the neck, back a little
A = math.radians(38)                                                # how far the chest is turned towards the face
D = np.array([0., math.sin(A), -math.cos(A)]); F = np.array([0., math.cos(A), math.sin(A)])      # down the body, out of the chest


@njit(fastmath=True)
def body(x, y, z):
    """the body in its own space: x right, d down from the pit of the neck, f out of the chest"""
    ax = abs(x); px, py, pz = y - N0[1], z - N0[2], 0.0; d = px * D[1] + py * D[2]; f = px * F[1] + py * F[2]
    r = cone(ax, f, d, 0, -18, 34, 62, 128, -14, 42, 50); r = smin(r, ell(ax, f + 14, d - 170, 158, 96, 175), 70.0); r = smin(r, cone(ax, f, d, 138, -14, 44, 49, 196, 34, 250, 43), 26.0)
    r = smin(r, cone(ax, f, d, 0, -30, -52, 50, 62, -26, 8, 42), 45.0); return r, ax, d, f


# helix, inner ridge, concha: ear in its own plane. e1 = back, e2 = up (mm), drawn for a 62 mm ear with its middle at 0, 0
def curve(p, n=36):
    """smooth line through points"""
    from scipy.interpolate import CubicSpline
    p = np.array(p, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return CubicSpline(t, p)(np.linspace(0, t[-1], n))


HELIX = curve([[-7, 2, -1.5], [-9, 8, 1.0], [-10.5, 16, 2.6], [-8, 24, 3.2], [-1, 29.6, 3.6], [8, 29.5, 4.4], [14.5, 24, 5.6], [17.6, 15, 6.8], [17.6, 5, 7.2], [15, -5, 6.6], [11, -13, 5.0], [6, -20, 3.4], [1, -26, 2.2]])
ANTI = curve([[-3, 18, 1.4], [3, 15.5, 2.8], [8.6, 10, 4.6], [10, 3, 5.4], [8.4, -5, 5.2], [4, -11.5, 4.6], [-1.5, -14.5, 4.4]], 16)


@njit
def ear(ax, y, z, s):
    """outer ear. Placed at the side of the head, turned out by 28 degrees and leaning back by 12"""
    X, Y, Z = (ax - 68.0) / s, (y + 82.0) / s, (z + 7.0) / s
    c, d = math.cos(.21), math.sin(.21); e1, e2 = -(Y * c + Z * d), Z * c - Y * d                       # leaning back
    out = .42 if s > .98 else .27; c, d = math.cos(out), math.sin(out); o = X * c - (e1 + 9) * d; e1 = (e1 + 9) * c + X * d - 9     # out from the skull
    if e1 * e1 + e2 * e2 + o * o > 60 ** 2:
        return 1e3, 0.0
    plate = ell(e1 - 2.5, e2 - 3.5, o - 2.0 - .16 * e1, 15.0, 25.5, 40.0); sheet = abs(o - 2.2 - .17 * e1) - 1.8
    d0 = smax(plate, sheet, 2.0); m = 1e3
    for i in range(len(HELIX) - 1):
        A, B = HELIX[i], HELIX[i + 1]; r = 2.5 - .7 * abs(i - 17) / 17; m = min(m, seg(e1, e2, o, A[0], A[1], A[2], B[0], B[1], B[2])[0] - r)
    d0 = smin(d0, m, 2.2); m = 1e3
    for i in range(len(ANTI) - 1):
        A, B = ANTI[i], ANTI[i + 1]; m = min(m, seg(e1, e2, o, A[0], A[1], A[2], B[0], B[1], B[2])[0] - 2.4)
    d0 = smin(d0, m, 3.0)
    d0 = smin(d0, ell(e1 - 1.0, e2 + 22.5, o - 1.8, 7.0, 7.4, 3.2), 4.5)                     # lobe
    d0 = smin(d0, max(ell(e1 - 1.0, e2 + 2.0, o - 4.4, 10.2, 13.0, 8.8), o - 3.4), 2.5)       # bowl
    root = ell(e1 + 3.0, e2 - 2.0, o + 5.0, 10.0, 20.0, 8.0); d0 = smin(d0, root, 4.0)
    d0 = smax(d0, -ell(e1 - 1.0, e2 + 2.0, o - 5.4, 7.8, 10.6, 7.4), 1.6)
    d0 = smin(d0, cone(e1, e2, o, -9.0, -1.0, 2.0, 3.0, -4.6, -5.0, 4.2, 2.4), 3.0)           # tragus
    d0 = smax(d0, -ell(e1 + 3.5, e2 + 5.0, o + 1.0, 2.8, 3.4, 6.0), 1.5)                      # canal
    return d0 * s, 1.0


@njit
def sdf(x, y, z, T, a):
    """distance to the skin in the symmetric space"""
    ax = abs(x); d = base(x, y, z, T); f = y > -20 and z < 60 and z > -125
    # neck: throat, the two cords from behind the ear to the breastbone, windpipe
    if z < 10:
        yy = y + 82 + .10 * (z + 110); r = a[NECK] + 9 * ss(-160, -205, z) + 4 * ss(-60, -20, z)
        n = (math.sqrt((x / .98) ** 2 + (yy / 1.04) ** 2 + 1e-9) - r) * .98; n = max(n, z + 20)
        n = smin(n, cone(ax, y, z, 54, -92, -45, 8, 13, -34, -205, 7.5), 12.0)                # sternomastoid
        n = smin(n, cone(ax, y, z, 0, -36, -118, 11 + a[ADAM], 0, -38, -200, 10), 14.0)       # windpipe
        n = smin(n, ell(ax, y + 33.5 - a[ADAM], z + 132, 9, 9, 11), 8.0) if a[ADAM] > 1 else n
        n = smin(n, cone(ax, y, z, 22, -118, -100, 20, 78 if a[ADAM] < 1 else 112, -112, -214 if a[ADAM] < 1 else -222, 26), 30.0)            # trapezius
        d = smin(d, n, 15.0)
        if a[ADAM] < 1 and z < -95:
            d = smin(d, max(max(body(ax, y, z)[0] + 2.0, ax - 96), z + 100), 22.0)
        if a[ADAM] > 1 and z < -120:                                                                                       # an upright man: shoulders, breastbone, collarbones, as far as an open collar shows
            b = smin(cone(ax, y, z, 20, -104, -209, 38, 165, -102, -222, 42), ell(ax, y + 100, z + 330, 156, 88, 163), 40.0); b = smin(b, cone(ax, y, z, 13, -40, -205, 6.5, 118, -80, -190, 6.0), 9.0)
            b += 3.0 * g1(seg(ax, y, z, 0, -30, -204, 0, -34, -196)[0], 9.0) + 2.0 * g1(seg(ax, y, z, 40, -52, -186, 85, -72, -178)[0], 9.0); d = smin(d, max(b, z + 145), 24.0)
    if ax > 45 and y < -40 and y > -130 and -60 < z < 50:
        e, on = ear(ax, y, z, a[EAR])
        if on:
            d = smin(d, e, 3.5)
    if not f:
        if a[ADAM] < 1:
            return max(d, -208 - z)
        if z < -150:                                                                                                       # under his shirt the skin steps back, and ends
            r = math.sqrt(x * x + (.92 * (y + 103)) ** 2 + (.62 * (z + 137)) ** 2); d = max(d + 11.0 * ss(64, 96, r) * ss(-150, -168, z), math.sqrt(x * x + (y + 88) ** 2 + (z + 190) ** 2) - 130)
        return d
    # ---- strokes on the big forms
    d += .9 * g1(seg(ax, y, z, 17, 13, -9, 31, 13, -18)[0], 4.2) * (.5 + .7 * a[LINES])                                  # hollow under the inner corner of the eye
    d += (.40 + .95 * a[LINES]) * g1(seg(ax, y, z, 20.5, 17, -44, 32, 12, -66)[0], 3.0)                                 # fold from the nose to the corner of the mouth
    d -= (.7 + .6 * a[LINES]) * g1(seg(ax, y, z, 27, 17, -38, 38, 11, -58)[0], 7.0)                                     # the cheek beside it
    d += .5 * g1(seg(ax, y, z, 28, 13, -76, 25, 12, -88)[0], 4.5) * (1 + a[LINES])                                      # below the corners of the mouth
    d -= (.3 + .9 * a[LINES]) * g1(ax - 10, 8.0) * g1(z - 17, 7.0) * g1(y - 24, 12.0)                                                    # the two inner brow swellings
    d += .7 * g1(ax, 5.0) * g1(z - 16, 9.0) * g1(y - 25, 9.0)
    d -= (.4 + .6 * a[LINES]) * g1(seg(ax, y, z, 40, 12, 17, 53, -2, 9)[0], 5.0)                                                          # outer end of the brow bone
    d += .5 * g1(ax, 2.6) * g1(z + 98, 6.0) * g1(y - 23, 6.0)                                                           # chin: a trace of a cleft
    # ---- nose
    nz = a[NL] * ss(5, -35, z); zz = z + nz; nx = ax / a[NW]
    n = cone(ax, y, zz, 0, 12.3 + a[NB] * .6, 9, 6.0, 0, 27.8 + a[NB], -29, 7.7)
    n = smin(n, cone(nx, y, zz, 0, 21 + a[NB], -14, 8.4, 0, 24.5 + a[NB] * .6, -31, 9.4), 6.0)                          # side walls
    n = smin(n, cone(ax, y, zz, 3.6, 10.6 + a[NB] * .4, -8, 8.2, 8.0, 14.2, -33, 9.2), 10.0)                             # which spread towards the cheeks
    t = ell(math.sqrt(nx * nx + 2.4) - 1.9, y - 32.0, zz + 37.6, 7.6, 8.9, 8.0); n = smin(n, t, 8.0)                                          # tip
    c, s = math.cos(.34), math.sin(.34); u, v = nx - 12.0, y - 20.6; u, v = u * c + v * s, -u * s + v * c
    w = ell(u, v, zz + 41.0 + .10 * v, 5.5, 9.8, 7.6); n = smin(n, w, 6.5)                                              # wing
    n = smin(n, cone(nx, y, zz, 0, 33.5, -43.0, 3.6, 0, 22.0, -48.6, 3.9), 4.0)                                         # the bridge between the nostrils
    n = smin(n, cone(nx, y, zz, 14.0, 13.5, -46.8, 2.4, 9.5, 20.0, -49.0, 1.6), 3.0)                                    # sill
    k = 4.2 + 15.0 * ss(-46, -25, z)
    d = smin(d, n, k)
    d += .8 * g1(seg(nx, y, zz, 18.4, 15.5, -39, 18.2, 14.5, -46)[0], 2.2)                                              # the crease round the wing
    d += .7 * g1(seg(nx, y, zz, 14.0, 24.5, -34.2, 9.0, 33.0, -35.5)[0], 2.6)                                           # between wing and tip
    c, s = math.cos(.42), math.sin(.42); u, v = nx - 7.4, y - 25.0; u, v = u * c + v * s, -u * s + v * c
    h = ell(u + .10 * (zz + 48), v, zz + 47.0, 3.3, 7.0, 7.4)
    d = smax(d, -h, 1.8)
    d = smax(d, -ell(nx - 4.6, y - 21, zz + 39.0, 2.5, 5.0, 6.0), 2.0)                                                  # and up into the dark
    # ---- philtrum
    f0 = g1(y - 27, 9.0) * ss(-62.5, -58, z) * (1 - ss(-52, -46, z))
    d += (.95 * g1(ax, 2.5) - .75 * g1(ax - 5.0, 2.2)) * f0
    # ---- mouth: hollow behind the lips, the opening, then a lip above and below
    zc, gu, gl, ub, lb, yl = mouth(ax, a); q = min(1.0, ax / a[W_])
    yb = yl - 8.2 if ax < a[W_] else yl - 8.2 - .9 * (ax - a[W_])                                                       # inside of the lips
    yb2 = yb - 1.7 * max(0.0, a[LIPZ] - 5 - z) - .35 * max(0.0, z - a[LIPZ] - 7)
    hol = smax(smax(y - yb2, ax - 28.5, 9.0), smax(abs(z - a[LIPZ]) - 15.0, -32 - y, 9.0), 9.0); d = smax(d, -hol, 2.0)
    slab = max(max(z - (zc + gu), (zc - gl) - z), max(ax - a[W_] + 1.2, yb - 4 - y)); d = smax(d, -slab, 1.0)
    if ax < a[W_] + 5.0 and y > 0 and abs(z - a[LIPZ]) < 25:
        fade = 1.5 * ss(a[W_] - 3.0, a[W_] + 1.0, ax) + 12.0 * ss(a[W_] - .5, a[W_] + 5.0, ax)                                                                    # the lips sink away at the corners
        d = smin(d, lip(y, z, zc + gu, ub, yl, True, a[FULL], q) + fade, 2.6)
        d = smin(d, lip(y, z, zc - gl, lb, yl, False, a[FULL], q) + fade, 3.0)
        d = smax(d, -slab, 1.5)                                                                                           # keep the opening open, with round inner edges
        d -= .55 * g1(z - (zc + gu + 1.6), 2.2) * g1(ax, 3.4) * g1(y - yl, 6.0)                                         # the little bead in the middle of the upper lip
        d += .5 * g1(ax, 2.4) * g1(z - (zc - gl - 4.0), 4.0) * g1(y - yl, 6.0) * a[FULL]                                 # the lower lip is two cushions
        d -= .35 * g1(z - ub - .5, 1.0) * g1(y - yl, 7.0) * (1 - q ** 3)                                                  # the pale rim along the red
    d += .55 * g1(seg(ax, y, z, a[W_] + 1.0, 13.0, a[LIPZ] - .4, a[W_] + 2.0, 11.5, a[LIPZ] - 3.5)[0], 3.0)              # the corner of the mouth
    d -= .6 * g1(seg(ax, y, z, a[W_] + 6.0, 10.0, a[LIPZ] + 1.0, a[W_] + 5.5, 10, a[LIPZ] - 8)[0], 4.0)                 # the muscle knot beside it
    d += 1.0 * g1(ax, 15.0) * g1(z - (a[LIPZ] - a[HL] - 6.5), 3.4) * g1(y - 21, 8.0)                                    # below the lower lip
    # ---- eye: ball, lids of real thickness that ride on it, a fold above
    if -18 < z < 26 and 8 < ax < 60:
        X = ax - EX; r = math.sqrt(X * X + y * y + z * z); zu, zl, u = lids(ax, a); q = min(1.0, max(0.0, u))
        sh = r - LID_R - .25 * g1(z + 7.5, 2.5) - .25 * g1(z - zu - 1.2, 1.6)
        fold = zu + 5.0 - 1.4 * abs(2 * q - 1) ** 2                                                                      # height of the crease in the upper lid
        d = smin(d, sh, 4.5 if z < 0 else 2.6)
        d -= (1.4 + 1.1 * a[HOOD]) * g1(seg(ax, y, z, 23, 13.0, 12.5, 45, 6.5, 10.5 - a[HOOD])[0], 4.2)                 # the skin that hangs over the crease
        d += .75 * g1(z - fold, 1.1) * g1(r - LID_R, 2.6) * ss(.02, .2, q) * (1 - ss(.9, 1.08, u))
        d = smin(d, ell(ax - 16.6, y - 4.6, z + 1.8, 5.0, 4.6, 5.0), 4.0)                                                # inner corner
        o = max(z - zu, zl - z)                                                                                          # the opening between the lids
        ins = max(o, max(-u, u - 1) * 30.0); ins = max(ins, -1.0 - y)
        d = smax(d, -ins, .9)
        d = smax(d, 12.12 - r, .5)
        d = smin(d, min(ell(ax - 18.0, y - 3.7, z + 1.7, 2.9, 3.9, 2.6), ell(ax - 44.2, y + 1.6, z - .1, 2.6, 3.2, 2.6)), .8)                                                 # the pink bead in the inner corner
        d += .38 * g1(seg(ax, y, z, 20, 13.0, -8.8, 42, 8.5, -9.6)[0], 1.9) * (.5 + .8 * a[LINES])                        # lower lid crease
    return d


# ---------------------------------------------------------------- nobody is the same on both sides: place in the world -> place in the symmetric space
@njit
def shift(x, y, z, m):
    """what to take off a point. m: 0 us, 1 stranger"""
    s = 1.0 if m == 0 else -1.2; t = math.tanh(x / 26)
    dx = s * (.9 * g1(z + 38, 16.0) * g1(x, 20.0) + .9 * g1(z + 98, 22.0) - .5 * g1(z + 66, 12.0)) + .5 * g1(z - 5, 14.0) * t
    dz = s * (.75 * t * g1(z - 20, 9.0) - .55 * t * g1(z + 68, 11.0) - .45 * t * g1(z, 12.0) + .4 * t * g1(z + 42, 8.0))
    dy = s * (.7 * t * g1(z + 25, 22.0) - .4 * t * g1(z + 85, 18.0))
    return dx, dy, dz


@njit(parallel=True)
def to_sym(P, m):
    out = np.empty_like(P)
    for i in prange(len(P)):
        dx, dy, dz = shift(P[i, 0], P[i, 1], P[i, 2], m); out[i, 0] = P[i, 0] - dx; out[i, 1] = P[i, 1] - dy; out[i, 2] = P[i, 2] - dz
    return out


def to_world(q, m):
    q = np.atleast_2d(np.asarray(q, float)); p = q.copy()
    for _ in range(8):
        p = q + (p - to_sym(p, m))
    return p


@njit
def world(x, y, z, T, a, m):
    dx, dy, dz = shift(x, y, z, m); return sdf(x - dx, y - dy, z - dz, T, a)


@njit(parallel=True)
def at(P, T, a, m):
    o = np.empty(len(P))
    for i in prange(len(P)):
        o[i] = world(P[i, 0], P[i, 1], P[i, 2], T, a, m)
    return o


@njit(parallel=True)
def dist(P, T, a):
    """distance to the skin for points of the symmetric space"""
    o = np.empty(len(P))
    for i in prange(len(P)):
        o[i] = sdf(P[i, 0], P[i, 1], P[i, 2], T, a)
    return o


@njit(parallel=True)
def fill(X, Y, Z, T, a, m, B=8):
    F = np.empty((len(X), len(Y), len(Z)), np.float32); nb = (len(X) + B - 1) // B
    for bi in prange(nb):
        i0, i1 = bi * B, min(len(X), bi * B + B)
        for j0 in range(0, len(Y), B):
            j1 = min(len(Y), j0 + B)
            for k0 in range(0, len(Z), B):
                k1 = min(len(Z), k0 + B); cx, cy, cz = .5 * (X[i0] + X[i1 - 1]), .5 * (Y[j0] + Y[j1 - 1]), .5 * (Z[k0] + Z[k1 - 1])
                h = math.sqrt((X[i1 - 1] - X[i0]) ** 2 + (Y[j1 - 1] - Y[j0]) ** 2 + (Z[k1 - 1] - Z[k0]) ** 2) * .5; d = world(cx, cy, cz, T, a, m)
                if abs(d) > 1.5 * h + 6:
                    F[i0:i1, j0:j1, k0:k1] = d; continue
                for i in range(i0, i1):
                    for j in range(j0, j1):
                        for k in range(k0, k1):
                            F[i, j, k] = world(X[i], Y[j], Z[k], T, a, m)
    return F


def axis(lo, hi, a, b, fine, coarse):
    """grid lines: `fine` steps between a and b, growing to `coarse` outside"""
    v = list(np.arange(a, b + fine, fine)); s = fine
    while v[-1] < hi:
        s = min(coarse, s * 1.12); v.append(v[-1] + s)
    s = fine
    while v[0] > lo:
        s = min(coarse, s * 1.12); v.insert(0, v[0] - s)
    return np.array(v)


def nets(F, X, Y, Z):
    """surface nets: one point per crossed cell, one quad per crossed grid line"""
    S = F < 0; c = np.zeros(tuple(n - 1 for n in F.shape), np.int8)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c += S[i:F.shape[0] - 1 + i, j:F.shape[1] - 1 + j, k:F.shape[2] - 1 + k]
    act = (c > 0) & (c < 8); I = np.argwhere(act); idx = -np.ones(act.shape, np.int32); idx[act] = np.arange(len(I)); P = np.zeros((len(I), 3)); W = np.zeros(len(I)); ax = [X, Y, Z]
    for d in range(3):
        o = [e for e in range(3) if e != d]
        for u in (0, 1):
            for v in (0, 1):
                A = I.copy(); A[:, o[0]] += u; A[:, o[1]] += v; B = A.copy(); B[:, d] += 1; fa, fb = F[tuple(A.T)], F[tuple(B.T)]; x = (fa < 0) != (fb < 0)
                t = np.where(x, fa / np.where(x, fa - fb, 1), 0); q = np.stack([ax[e][A[:, e]] for e in range(3)], 1).astype(float); q[:, d] += t * (ax[d][B[:, d]] - ax[d][A[:, d]]); P += q * x[:, None]; W += x
    P /= W[:, None]; quads = []
    for d in range(3):
        o = [(d + 1) % 3, (d + 2) % 3]; A = np.moveaxis(S, d, 0); e = A[:-1] != A[1:]; inside = A[:-1] & e; e = np.moveaxis(e, 0, d); inside = np.moveaxis(inside, 0, d); E = np.argwhere(e)
        E = E[(E[:, o[0]] > 0) & (E[:, o[1]] > 0) & (E[:, o[0]] < F.shape[o[0]] - 1) & (E[:, o[1]] < F.shape[o[1]] - 1)]; way = inside[tuple(E.T)]; q = []
        for u, v in ((1, 1), (0, 1), (0, 0), (1, 0)):
            K = E.copy(); K[:, o[0]] -= u; K[:, o[1]] -= v; q.append(idx[tuple(K.T)])
        q = np.stack(q, 1); q[~way] = q[~way][:, ::-1]; quads.append(q)
    q = np.concatenate(quads); return P, q[(q >= 0).all(1)]


def biggest(P, f):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]]]); n, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P), len(P))), directed=False)
    keep = l == np.bincount(l).argmax(); new = np.cumsum(keep) - 1; return P[keep], new[f[keep[f[:, 0]]]]


def neighbours(n, f):
    from scipy.sparse import coo_matrix
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1
    return A


def mesh(h, fine=.5, coarse=1.7, steps=4):
    import time
    t0 = time.time(); m = int(h.who == "stranger")
    coarse = coarse if h.who == "us" else coarse * .8; X = axis(-140, 140, -50, 50, fine, coarse); Y = axis(-172, 48, -2, 46, fine, coarse); Z = axis(-208 if h.who == "us" else -322, 124, -84, 18, fine, coarse)
    F = fill(X, Y, Z, h.table, h.a, m); P, f = nets(F, X, Y, Z); P, f = biggest(P, f); A = neighbours(len(P), f); w = np.asarray(A.sum(1)).ravel()[:, None]

    def grad(P):
        e = .05; return np.stack([(at(P + np.eye(3)[i] * e, h.table, h.a, m) - at(P - np.eye(3)[i] * e, h.table, h.a, m)) / (2 * e) for i in range(3)], 1)
    for it in range(steps):
        G = grad(P); G2 = np.maximum((G ** 2).sum(1), .2); d = at(P, h.table, h.a, m); P = P - np.clip(d / G2, -.4, .4)[:, None] * G
        if it < steps - 1:                                                                                     # spread the points evenly along the surface
            L = A @ P / w - P; n = G / np.sqrt(G2)[:, None]; L -= (L * n).sum(1)[:, None] * n; P = P + .5 * L
    P = P[:, :]; bad = ~np.isfinite(P).all(1); print(f"{h.who}: grid {F.shape}, {len(P)} points, {len(f)} faces, bad {bad.sum()}, {time.time() - t0:.1f} s", flush=True)
    return dict(v=P, f=f, sym=to_sym(P, m))
