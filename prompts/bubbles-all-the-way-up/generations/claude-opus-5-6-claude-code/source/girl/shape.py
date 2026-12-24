"""The head of a nine-year-old as a distance field, made from nothing. No Blender in here. Grown out of our own adult kit (wide-open/face/shape.py), with other landmarks.
Units: 1 unit = SCALE mm. x = the girl's right, y = where the face looks, z = up. Origin = the middle between the two eyeballs.
She is blowing: lips pushed forward round a small opening, cheeks a little full, eyes turned down and inwards to the front of the bubble.
  mesh() -> dict(v, f, sym)"""
import math
import os
import dims, place
if max(os.path.getmtime(q.__file__) for q in (dims, place)) > os.path.getmtime(__file__): os.utime(__file__)      # numba keeps compiled code as long as this file is unchanged, and would go on with old numbers from dims.py
import numpy as np
from numba import njit, prange
from scipy.interpolate import RBFInterpolator

from dims import SCALE, EX, LZ, LY, KE
C0 = np.array([0., -52., -2.])
EYE_R, LID_R = 12.0, 13.10
_U = 1e3 / SCALE; NA, NB, NO = (tuple(place.back(q)) for q in (dims.NECK_A, dims.NECK_B, dims.NOTCH)); NR = tuple(q * _U for q in dims.NECK_R)      # the body's places, in head units
NN = tuple(place.back(np.array(dims.NECK_B) + dims.NAPE)); SL, SR = (tuple(place.back(np.array(dims.SHOULDER[k]) + [-.010 * g, dims.BONE[0], dims.BONE[1]])) for k, g in (("L", 1), ("R", -1)))      # nape, and the bone on top of each shoulder
KID = """
0 -70 114 ; 0 -30 108.5 ; 0 -6 97 ; 0 9.5 82 ; 0 18.6 66 ; 0 23.6 52 ; 0 25.4 39 ; 0 24.6 27 ; 0 21.0 16.5 ; 0 15.0 6.5 ; 0 11.5 -8 ; 0 12.5 -22 ; 0 16.6 -34 ; 0 19.8 -44 ; 0 19.6 -54 ; 0 17.2 -62 ; 0 14.8 -68.5 ; 0 16.6 -77 ; 0 13.4 -86 ; 0 5 -91.5 ; 0 -9 -91 ; 0 -26 -87
0 -108 107 ; 0 -139 87 ; 0 -156 60 ; 0 -161 30 ; 0 -149 -2 ; 0 -124 -32
30 -70 108.5 ; 54 -70 93 ; 69.5 -72 69 ; 28 -31 102 ; 50.5 -32 85.5 ; 26.5 -3 90 ; 46 -10 73 ; 30 -108 100 ; 53 -106 81 ; 30 -139 79 ; 51 -130 59 ; 30 -153 38 ; 54 -136 30 ; 30 -143 2 ; 52 -126 0 ; 28 -122 -30
15 17.2 65.5 ; 30 12.6 65 ; 46 0 65 ; 58 -18 65 ; 67 -42 66
15 22.2 51 ; 30 17.6 51 ; 44.5 6.6 51 ; 56.5 -11 51 ; 65.5 -32 51 ; 71 -55 50 ; 73.5 -82 48 ; 68.5 -115 46
15 24.2 38 ; 30 20.0 38 ; 44 10.5 38 ; 54.5 -4.5 38 ; 62 -23 38 ; 68 -45 38 ; 73.5 -78 36
14 23.4 26 ; 28 20.2 26 ; 40 13.8 26 ; 50 3.5 26 ; 57.5 -11.5 26 ; 63.5 -30 26 ; 69 -54 26 ; 72.5 -78 24 ; 68.5 -112 22
12 18.6 14 ; 22 17.0 14 ; 33 14.6 14 ; 43 9.4 13.5 ; 51.5 -.5 13 ; 58.5 -17 12 ; 64.5 -40 12 ; 69.5 -68 12
12 10.5 0 ; 17 5.5 0 ; 29 6.5 0 ; 41 4.4 0 ; 48 -2.5 0 ; 56 -16.5 0 ; 62.5 -37 0 ; 67 -60 0
12.5 10.5 -10 ; 22 11.6 -11 ; 32 11.9 -11 ; 42 8.6 -10.5 ; 51.5 -1.0 -10 ; 59 -17.5 -10 ; 64 -36 -10 ; 66 -58 -10
13 11.5 -20 ; 23 15.2 -20 ; 33 16.0 -20 ; 44 11.6 -20 ; 53.5 .5 -20 ; 60 -16.5 -20 ; 63.4 -34 -20 ; 64.6 -54 -20
13 13.6 -31 ; 23 16.6 -31 ; 33 16.9 -31 ; 44 12.0 -31 ; 53.8 -.5 -31 ; 59.6 -18 -31 ; 62 -36 -31 ; 62.6 -56 -31
13 16.8 -43 ; 23 16.4 -43 ; 33 14.8 -43 ; 43.5 9.4 -43 ; 52.4 -3.6 -43 ; 57.6 -22 -43 ; 59.6 -40 -43 ; 59.4 -58 -43
12 17.6 -54 ; 22 15.2 -54 ; 31.5 11.4 -54 ; 41 5.0 -54 ; 49.5 -7.6 -54 ; 54.6 -25.5 -54 ; 56 -43 -54 ; 55.6 -58 -54
11 15.0 -65 ; 20 12.5 -65 ; 29 7.6 -65 ; 38 -.6 -65 ; 45.4 -12.6 -65 ; 50.4 -28.5 -65 ; 52 -44 -65 ; 51.4 -57 -65
10 14.4 -75 ; 18 10.4 -75 ; 26 3.6 -75 ; 33.4 -5.6 -75 ; 40 -17.6 -75 ; 45 -32 -74 ; 47 -46 -72
8.5 11.6 -84 ; 16 6.4 -84 ; 23.5 -2 -83 ; 30 -12.6 -82 ; 36 -24.6 -80 ; 41.5 -38 -77
8 5.6 -90 ; 15 -.6 -89 ; 22 -12 -87 ; 28 -25 -84
9 -7 -90.5 ; 15 -21 -87 ; 26 -39 -79 ; 42 -55 -67 ; 53 -80 -34 ; 59 -92 -12
"""


def points(text):
    return np.array([[float(q) for q in b.split()] for l in text.strip().splitlines() for b in l.split(";") if b.strip()])


NT, NP = 720, 361


def table(p):
    q = np.concatenate([p, p[p[:, 0] > 0] * [-1, 1, 1]]) - C0; r = np.linalg.norm(q, axis=1); d = q / r[:, None]
    f = RBFInterpolator(d, r, kernel="thin_plate_spline", smoothing=6e-5, degree=1)
    th = np.arange(NT) * 2 * np.pi / NT - np.pi; ph = np.linspace(-np.pi / 2, np.pi / 2, NP); T, P = np.meshgrid(th, ph, indexing="ij")
    D = np.stack([np.sin(T) * np.cos(P), np.cos(T) * np.cos(P), np.sin(P)], -1); R = f(D.reshape(-1, 3)).reshape(NT, NP)
    gt = (np.roll(R, -1, 0) - np.roll(R, 1, 0)) / (4 * np.pi / NT) / np.maximum(np.cos(P), .05); gp = np.gradient(R, ph, axis=1)
    return np.stack([R, 1 / np.sqrt(1 + (gt ** 2 + gp ** 2) / R ** 2)], -1)


# ---------------------------------------------------------------- small tools
@njit(inline="always", cache=True)
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * .25


@njit(inline="always", cache=True)
def smax(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * .25


@njit(inline="always", cache=True)
def ell(x, y, z, a, b, c):
    k0 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2); k1 = math.sqrt((x / a / a) ** 2 + (y / b / b) ** 2 + (z / c / c) ** 2)
    return k0 * (k0 - 1) / max(k1, 1e-6) if k0 > 1e-6 else -min(a, b, c)


@njit(inline="always", cache=True)
def seg(x, y, z, ax, ay, az, bx, by, bz):
    ux, uy, uz = bx - ax, by - ay, bz - az; px, py, pz = x - ax, y - ay, z - az
    h = (px * ux + py * uy + pz * uz) / (ux * ux + uy * uy + uz * uz); h = min(1.0, max(0.0, h))
    return math.sqrt((px - ux * h) ** 2 + (py - uy * h) ** 2 + (pz - uz * h) ** 2), h


@njit(inline="always", cache=True)
def cone(x, y, z, ax, ay, az, ra, bx, by, bz, rb):
    d, h = seg(x, y, z, ax, ay, az, bx, by, bz)
    return d - (ra + (rb - ra) * h)


@njit(inline="always", cache=True)
def g1(a, s):
    return math.exp(-(a / s) ** 2)


@njit(inline="always", cache=True)
def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


@njit(cache=True)
def cubic(T, ch, u, v):
    i = int(math.floor(u)); j = int(math.floor(v)); a = u - i; b = v - j; out = 0.0
    wa = (-.5 * a + a * a - .5 * a ** 3, 1 - 2.5 * a * a + 1.5 * a ** 3, .5 * a + 2 * a * a - 1.5 * a ** 3, -.5 * a * a + .5 * a ** 3)
    wb = (-.5 * b + b * b - .5 * b ** 3, 1 - 2.5 * b * b + 1.5 * b ** 3, .5 * b + 2 * b * b - 1.5 * b ** 3, -.5 * b * b + .5 * b ** 3)
    for m in range(4):
        for n in range(4):
            out += wa[m] * wb[n] * T[(i + m - 1) % NT, min(NP - 1, max(0, j + n - 1)), ch]
    return out


@njit(cache=True)
def base(x, y, z, T):
    dx, dy, dz = x - C0[0], y - C0[1], z - C0[2]; r = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9
    u = (math.atan2(dx, dy) + math.pi) / (2 * math.pi) * NT; v = (math.asin(max(-1.0, min(1.0, dz / r))) + math.pi / 2) / math.pi * (NP - 1)
    return (r - cubic(T, 0, u, v)) * cubic(T, 1, u, v)


# ---------------------------------------------------------------- lids: she looks down, so the upper lid has come down with the iris and the lower one has gone with it
V_ = dict(q.split("=") for q in os.environ.get("GIRL_EYE", "").split(",") if q)      # other lids for a comparison, for example GIRL_EYE=EU=3.4,EL=6 (needs its own NUMBA_CACHE_DIR: numbers are compiled in)
EU, EL, TILT, FO, MID, RIM = (float(V_.get(k, v)) for k, v in (("EU", 3.5), ("EL", 6.45), ("TILT", 1.0), ("FO", 3.35), ("MID", -2.35), ("RIM", .80)))      # upper and lower lid from the line between the corners, how much higher the outer corner stands, the fold above the upper lid, height of the inner corner (they follow the look downwards), slope of the lower rim
XI, XO = -14.3, 12.6                                          # inner and outer corner, from the middle of the eye


@njit(cache=True)
def lids(ax):
    """for |x|: height of the upper and the lower lid edge, and u from the inner (0) to the outer (1) corner"""
    xi, xo = EX + XI, EX + XO; u = (ax - xi) / (xo - xi); q = min(1.0, max(0.0, u)); mid = MID + (1.0 + TILT) * q
    up = q ** .78; lo = q ** 1.22
    return mid + EU * (1 - abs(2 * up - 1) ** 2.4), mid - EL * (1 - abs(2 * lo - 1) ** 2.2), u


@njit(inline="always", cache=True)
def fold(X):
    """the fold over the upper lid at X (from the middle of the eye): height of its lower edge, how far it has run out past the outer corner, and the slope of that"""
    t = X - 8.0; w = math.sqrt(t * t + 16.0); far = .5 * (t + w); g = .5 * (1 + t / w); Xc = X - far; zc = lids(EX + Xc); qc = min(1.0, max(0.0, zc[2])); return zc[0] + FO - .46 * FO * abs(2 * qc - 1) ** 2 + .16 * math.sin(.62 * X + .7), far, g, Xc      # `far` grows softly from nothing: a sudden bend showed as an upright edge in the skin


@njit(cache=True)
def mouth(ax, z):
    """polar round the opening of the lips: r, inner edge, outer edge of the red, forward place of the crest, cosine"""
    Z = z - LZ; r = math.sqrt(ax * ax + Z * Z) + 1e-6; c, s = ax / r, Z / r; up = s > 0
    ez = 6.5 + .9 * g1(ax - 4.0, 2.2) - .8 * g1(ax, 2.0) if up else 7.7; ex = 11.4; oz = 1.45 if up else 1.95; ox = 3.4
    p = 1.72; e = (abs(c / ex) ** p + abs(s / ez) ** p) ** (-1 / p); o = 1 / math.sqrt((c / ox) ** 2 + (s / oz) ** 2)
    return r, o, e, LY - 5.0 * c * c + (.7 if up else -.7) * abs(s), c


HELIX = None


def curve(p, n=36):
    from scipy.interpolate import CubicSpline
    p = np.array(p, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return CubicSpline(t, p)(np.linspace(0, t[-1], n))


HELIX = curve([[-7, 2, -1.5], [-9, 8, 1.0], [-10.5, 16, 2.6], [-8, 24, 3.2], [-1, 29.6, 3.6], [8, 29.5, 4.4], [14.5, 24, 5.6], [17.6, 15, 6.8], [17.6, 5, 7.2], [15, -5, 6.6], [11, -13, 5.0], [6, -20, 3.4], [1, -26, 2.2]])
ANTI = curve([[-3, 18, 1.4], [3, 15.5, 2.8], [8.6, 10, 4.6], [10, 3, 5.4], [8.4, -5, 5.2], [4, -11.5, 4.6], [-1.5, -14.5, 4.4]], 16)


@njit(cache=True)
def ear(ax, y, z, s):
    X, Y, Z = (ax - 65.0) / s, (y + 74.0) / s, (z + 9.0) / s
    c, d = math.cos(.21), math.sin(.21); e1, e2 = -(Y * c + Z * d), Z * c - Y * d
    out = .46; c, d = math.cos(out), math.sin(out); o = X * c - (e1 + 9) * d; e1 = (e1 + 9) * c + X * d - 9
    if e1 * e1 + e2 * e2 + o * o > 60 ** 2:
        return 1e3
    plate = ell(e1 - 2.5, e2 - 3.5, o - 2.0 - .16 * e1, 15.0, 25.5, 40.0); sheet = abs(o - 2.2 - .17 * e1) - 1.7
    d0 = smax(plate, sheet, 2.0); m = 1e3
    for i in range(len(HELIX) - 1):
        A, B = HELIX[i], HELIX[i + 1]; r = 2.4 - .7 * abs(i - 17) / 17; m = min(m, seg(e1, e2, o, A[0], A[1], A[2], B[0], B[1], B[2])[0] - r)
    d0 = smin(d0, m, 2.4); m = 1e3
    for i in range(len(ANTI) - 1):
        A, B = ANTI[i], ANTI[i + 1]; m = min(m, seg(e1, e2, o, A[0], A[1], A[2], B[0], B[1], B[2])[0] - 2.3)
    d0 = smin(d0, m, 3.4)
    d0 = smin(d0, ell(e1 - 1.0, e2 + 21.5, o - 1.8, 6.6, 6.8, 3.2), 5.0)
    d0 = smin(d0, max(ell(e1 - 1.0, e2 + 2.0, o - 4.4, 10.2, 13.0, 8.8), o - 3.4), 2.5)
    d0 = smin(d0, ell(e1 + 3.0, e2 - 2.0, o + 5.0, 10.0, 20.0, 8.0), 4.0)
    d0 = smax(d0, -ell(e1 - 1.0, e2 + 2.0, o - 5.4, 7.8, 10.6, 7.4), 1.8)
    d0 = smin(d0, cone(e1, e2, o, -9.0, -1.0, 2.0, 3.0, -4.6, -5.0, 4.2, 2.4), 3.0)
    d0 = smax(d0, -ell(e1 + 3.5, e2 + 5.0, o + 1.0, 2.8, 3.4, 6.0), 1.5)
    return d0 * s


@njit(cache=True)
def sdf(x, y, z, T):
    """distance to the skin in the symmetric space"""
    ax = abs(x); d = base(x, y, z, T)
    if z < 5:                                                                                   # the neck: from the shoulders forward up to the skull. It belongs to the body, so it is not the same on both sides of the head
        n = cone(x, y, z, NA[0], NA[1], NA[2], NR[0], NB[0], NB[1], NB[2], NR[1]); n = max(n, z + 22)
        for k in (-1, 1):
            n = smin(n, cone(x, y, z, 50. * k, -82, -42, 7, NO[0] + 11 * k, NO[1], NO[2], 6.5), 14.0)              # the muscle from behind the ear to the collar bones
            S = SR if k > 0 else SL; n = smin(n, cone(x, y, z, NN[0] + 8 * k, NN[1], NN[2], 21, S[0], S[1], S[2], 20), 46.0)      # and the one from the nape to the shoulder
        n = smin(n, cone(x, y, z, 0, -33, -100, 9, NO[0], NO[1] - 3, NO[2] + 4, 8), 16.0); d = smin(d, n, 17.0)
    if ax > 44 and y < -34 and y > -122 and -58 < z < 46:
        d = smin(d, ear(ax, y, z, .93), 3.5)
    if y > -95 and ax > 25 and -90 < z < 85:                                                        # the outline of the face. These forms reach far back, so they stand before the line below: cut off at y = -20 they left a step, one straight upright edge from temple to jaw
        d += 4.6 * math.exp(-((ax - 63) / 10) ** 2 - ((y + 25) / 23) ** 2 - ((z - 27) / 16) ** 2)       # hollow at the temple,
        d -= 1.7 * math.exp(-((ax - 61) / 9) ** 2 - ((y + 24) / 17) ** 2 - ((z + 9) / 9) ** 2)          # out over the cheekbone,
        d += .7 * math.exp(-((ax - 61) / 9) ** 2 - ((y + 24) / 16) ** 2 - ((z + 27) / 7) ** 2)          # a little in below it,
        d -= 2.5 * math.exp(-((ax - 57) / 12) ** 2 - ((y + 20) / 20) ** 2 - ((z + 40) / 15) ** 2)       # round over the full cheek,
        d += .9 * math.exp(-((ax - 52) / 9) ** 2 - ((y + 46) / 15) ** 2 - ((z + 67) / 9) ** 2)          # and soft round the corner of the jaw
    if not (y > -20 and z < 100 and z > -105):
        return d
    # ---- soft forms of the face
    side = math.tanh(x / 9)
    d -= 6.6 * math.exp(-(ax / 17.0) ** 2 - ((z - LZ + .6) / 13.5) ** 2) * ss(-6, 8, y)             # the lips push the skin round them forward
    d -= (3.3 + .55 * side) * math.exp(-((ax - 37) / 15) ** 2 - ((z + 46) / 15) ** 2) * ss(-20, 0, y)   # cheeks full of air, one more than the other
    # ---- bone under the skin: two bumps of the forehead, the ridge under the brows, hollow temples, cheekbones
    d -= .85 * math.exp(-((ax - 23) / 14) ** 2 - ((z - 57) / 14) ** 2) * ss(-20, 0, y); d += .45 * math.exp(-(ax / 8) ** 2 - ((z - 50) / 20) ** 2) * ss(-10, 8, y)
    d -= (.95 + .10 * side) * g1(seg(ax, y, z, 13, 22.0, 18.5, 38, 13, 22.0)[0], 6.6); d += .55 * math.exp(-(ax / 6.5) ** 2 - ((z - 12) / 5.5) ** 2) * ss(4, 14, y)
    d -= 1.05 * math.exp(-((ax - 47) / 10) ** 2 - ((z + 15.5) / 7.5) ** 2) * ss(-20, 0, y)
    d -= 1.55 * math.exp(-((ax - 49.0) / 7.5) ** 2 - ((z - 11.5) / 8.5) ** 2) * ss(-16, 1, y)          # the hollow between the end of the brow and the cheekbone: deep in grown-ups, nearly flat in a child
    d -= 1.6 * math.exp(-((ax - 32) / 13) ** 2 - ((z + 23) / 9) ** 2) * ss(-20, 2, y)                # and lifted by delight
    d += 1.0 * g1(seg(ax, y, z, 17.5, 17, -52, 18.5, 15, -60)[0], 4.6)                              # small hollow beside the pursed mouth
    d += .45 * g1(seg(ax, y, z, 15.5, 15, -36, 22.5, 14, -49)[0], 3.6)                              # a trace of the fold from nose to mouth
    d += .55 * g1(seg(ax, y, z, 15.5, 11.5, -8, 28, 12, -15.5)[0], 4.4)                             # under the inner corner of the eye
    d -= .35 * g1(ax - 10, 8.0) * g1(z - 17, 7.0) * g1(y - 20, 12.0)
    d += 1.0 * g1(ax, 16.0) * g1(z - (LZ - 14.0), 3.6) * g1(y - 15, 9.0)                            # under the lower lip
    d -= .7 * math.exp(-(ax / 10) ** 2 - ((z + 78) / 7) ** 2) * ss(-2, 8, y)                        # a small round chin
    # ---- nose: short, soft, turned up a little
    n = cone(ax, y, z, 0, 11.4, 6, 4.1, 0, 21.9, -20.5, 5.0)
    n = smin(n, cone(ax, y, z, 3.4, 7.6, -3, 4.4, 6.0, 13.0, -24.5, 5.9), 6.5)
    n = smin(n, ell(math.sqrt(ax * ax + 2.4) - 1.5, y - 24.9, z + 28.0, 6.9, 7.6, 6.3), 9.0)
    c, s = math.cos(.36), math.sin(.36); u, v = ax - 10.1, y - 16.9; u, v = u * c + v * s, -u * s + v * c
    n = smin(n, ell(u, v, z + 31.0 + .12 * v, 4.7, 8.0, 5.8), 6.0)
    n = smin(n, cone(ax, y, z, 0, 27.0, -32.6, 3.0, 0, 18.4, -36.8, 3.3), 4.0)
    n = smin(n, cone(ax, y, z, 11.4, 12.4, -35.4, 2.0, 7.8, 17.2, -37.2, 1.4), 2.5)
    d = smin(d, n, 3.6 + 6.2 * ss(-33, -14, z))
    d += .55 * g1(seg(ax, y, z, 15.0, 14.2, -28.0, 15.4, 12.6, -34.5)[0], 1.8)                         # crease round the wing
    d += .40 * g1(seg(ax, y, z, 11.6, 19.6, -25.4, 7.8, 25.6, -26.4)[0], 2.6)
    c, s = math.cos(.42), math.sin(.42); u, v = ax - 6.2, y - 20.2; u, v = u * c + v * s, -u * s + v * c
    d = smax(d, -ell(u + .10 * (z + 36.5), v - 1.3, z + 35.0, 2.6, 4.5, 4.0), 2.0); d = smax(d, -ell(ax - 4.4, y - 18.6, z + 30.0, 2.2, 3.8, 4.4), 1.8)
    f0 = g1(y - 22, 8.0) * ss(-47.5, -44, z) * (1 - ss(-39.5, -35.5, z)); d += (.60 * g1(ax, 2.4) - .34 * g1(ax - 4.6, 2.3)) * f0      # philtrum
    # ---- lips: an upper and a lower roll, thin at the corners, that grow out of the skin and leave a small opening
    if ax < 30 and abs(z - LZ) < 26 and y > -14:
        r, o, e, yl, c = mouth(ax, z); ub = ss(-.42, .42, (z - LZ) / r); b = 4.8 - 1.5 * c * c; f = yl - b; hw = .5 * (e - o) + .55; m = o + .47 * (e - o); q = r - m; h_ = .5 + .5 * math.tanh(q / .7); w = hw * (1.0 + .10 * h_); q += .16 * hw * max(-1.0, min(1.2, (y - f) / b)) * (.4 + .6 * h_)
        k0 = math.sqrt((q / w) ** 2 + ((y - f) / b) ** 2); k1 = math.sqrt((q / w / w) ** 2 + ((y - f) / b / b) ** 2); ring = k0 * (k0 - 1) / max(k1, 1e-6) if k0 > 1e-6 else -w
        d = smin(d, ring, 4.2 + 1.2 * ub + 1.5 * c * c)
        t = (r - o) / (e - o); wy = g1(y - yl + 3, 7.0)
        d -= ((.10 + .20 * ub) * (1 - .8 * c * c)) * g1(t - 1.06, .09) * wy                                # the pale rim along the red
        d -= .55 * g1(ax, 2.8) * g1(z - LZ - 4.0, 2.4) * wy - .38 * g1(ax, 1.9) * g1(z - LZ + 5.8, 3.2) * wy    # bead of the upper lip, dent of the lower
        d += .16 * g1(seg(ax, y, z, 11.0, LY - 5.5, LZ - .6, 13.2, LY - 8.5, LZ - 1.9)[0], 1.8)               # the corner is drawn in
        hole = (r / o - 1) * o * .8; d = smax(d, -max(hole, (LY - 14.0) - y), 2.6)
        if 1.5 < ax < 11.5:                                                                                    # beside the opening the two lips lie on each other: a dark line that runs to the corner
            k = (ax - 1.5) / 10.0; zc = LZ - .15 - .9 * k * k + .30 * math.sin(3.0 * k); slit = max(abs(z - zc) - .46 * (1 - k * k), min(yl - 4.6 * (1 - k) - .4, LY - 17.0 if k < .93 else 99.0) - y); d = smax(d, -slit, 1.0 - .5 * k)      # it goes right through into the mouth, so that the lips can part as far as the corners when she grins
        d = smax(d, -ell(ax, y - (LY - 17.6), z - LZ - .4, 14.5, 10.8, 8.2), 1.0)                                   # room behind them
    # ---- eye: ball, lids of real thickness that ride on it, a fold above
    if -20 < z < 28 and 5 < ax < 60:
        d += .9 * math.exp(-((ax - EX - (XI + .6) * KE) / 4.2) ** 2 - ((z + 1.5) / 6.0) ** 2) * ss(1, 7, y)            # the side of the nose gives way to the inner corner
        d /= KE; y, z = y / KE, z / KE; X = (ax - EX) / KE; bx = X + 31.5; r = math.sqrt(X * X + y * y + z * z); zu, zl, u = lids(EX + X); q = min(1.0, max(0.0, u))
        e0 = ss(0, .16, u) * (1 - ss(.80, 1.0, u)); sh = r - LID_R - (.62 * g1(z - zl + 2.7, 2.1) - .12 * g1(z - zl, .8)) * e0 - .10 * g1(z - zu - .7, .9)      # the lower lid is a little plump: she smiles with her eyes
        d -= 1.25 * g1(seg(bx, y, z, 23, 11.5, 14.5, 45, 6.0, 12.5)[0], 4.6)
        if z > -6:                                                                                              # above the lid the skin of the brow hangs over it: a real fold, that runs out over the outer corner
            zf, far, g, Xc = fold(X)
            yf = math.sqrt(max(LID_R ** 2 - Xc * Xc - zf * zf, 1.0)); m = (LID_R + .85 + .60 * ss(-7, 9, X) - 3.0) / LID_R; cy, cz = yf * m - 1.02 * far, zf + 2.75 - .52 * far
            s1 = max(Xc, 0.0) * m / yf * (1 - g) + 1.02 * g; s2 = .43 * ss(0, 8, X) * (1 - g) + .52 * g; slant = 1 / math.sqrt(1 + s1 * s1 + s2 * s2)            # the roll runs aslant there: its true distance, without a step
            rp = 3.0 * ss(-.20, .16, u) - .34 * far - .07 * far * far - 7.0 * (1 - ss(-.40, -.02, u)); d = smin(d, math.sqrt((y - cy) ** 2 + (z - cz) ** 2) * slant - rp, 5.0) if rp > -9.0 else d
        d = smin(d, sh, 4.0 - 3.25 * ss(-2.5, 1.5, z))
        d = smin(d, ell(X - XI - .4, y - 4.4, z - MID, 4.6, 4.2, 4.6), 3.5)
        e1 = ss(.02, .16, u) * (1 - ss(.88, 1.0, u)); o = max(z - zu, zl - RIM * e1 * max(0.0, smin(r - 12.12, 1.7, .6)) - z); ins = max(o, max(-u, u - 1) * 30.0); ins = max(ins, -1.0 - y)
        d = smax(d, -ins, .42); d = smax(d, 12.12 - r, .40)
        d = smin(d, min(smin(ell(X - XI - 2.0, y - 4.10, z - MID - .25, 1.75, 2.55, 1.10), ell(X - XI - 3.0, y - 1.6, z - MID - .2, 2.2, 3.0, 3.4), 1.1), ell(X - XO + .5, y + 1.0, z - MID - 2.0, 2.6, 3.2, 2.6)), .55)     # the moist pink corner: a small round knob that stands out, and the fold between it and the ball
        d += .30 * g1(seg(bx, y, z, 21, 12.4, -10.8, 42, 8.0, -11.2)[0], 1.9); d *= KE
    return d


# ---------------------------------------------------------------- nobody is the same on both sides
JAW, CHIN = .042, .064


@njit(cache=True)
def shift(x, y, z):
    t = math.tanh(x / 24)
    dx = .7 * g1(z + 28, 14.0) * g1(x, 18.0) + .7 * g1(z + 82, 20.0) - .5 * g1(z - LZ, 12.0) + .5 * g1(z - 5, 14.0) * t
    dz = 1.25 * t * g1(z - 21, 8.0) - .5 * t * g1(z - LZ, 11.0) - .55 * t * g1(z, 12.0) + .35 * t * g1(z + 32, 8.0); dy = .6 * t * g1(z + 25, 22.0) - .4 * t * g1(z + 75, 18.0)
    # a child's jaw: the corners 4 % narrower, the chin 6 % smaller. Done here and not in the table of points, so that freckles, colours and all landmarks move with the skin
    j = JAW * (1 - ss(-62, -34, z)) * (1 - ss(-22, 4, y)) * ss(-112, -86, z); c = CHIN * (1 - ss(-70, -58, z)) * ss(-32, -6, y) * (1 - ss(22, 42, abs(x))) * ss(-112, -94, z)
    return dx - (j + c) * x, dy - c * (y - 2.0), dz - c * (z + 62.0)


@njit(parallel=True, cache=True)
def to_sym(P):
    out = np.empty_like(P)
    for i in prange(len(P)):
        dx, dy, dz = shift(P[i, 0], P[i, 1], P[i, 2]); out[i, 0] = P[i, 0] - dx; out[i, 1] = P[i, 1] - dy; out[i, 2] = P[i, 2] - dz
    return out


def grow(P):
    """from the eye's own measures to the head (her right eye, x > 0)"""
    q = np.array(P, float); q[..., 0] = EX + (q[..., 0] - EX) * KE; q[..., 1:] *= KE; return q


def to_world(q):
    q = np.atleast_2d(np.asarray(q, float)); p = q.copy()
    for _ in range(8):
        p = q + (p - to_sym(p))
    return p


@njit(cache=True)
def world(x, y, z, T):
    dx, dy, dz = shift(x, y, z); return sdf(x - dx, y - dy, z - dz, T)


@njit(parallel=True, cache=True)
def at(P, T):
    o = np.empty(len(P))
    for i in prange(len(P)):
        o[i] = world(P[i, 0], P[i, 1], P[i, 2], T)
    return o


@njit(parallel=True, cache=True)
def fill(X, Y, Z, T, B=8):
    F = np.empty((len(X), len(Y), len(Z)), np.float32); nb = (len(X) + B - 1) // B
    for bi in prange(nb):
        i0, i1 = bi * B, min(len(X), bi * B + B)
        for j0 in range(0, len(Y), B):
            j1 = min(len(Y), j0 + B)
            for k0 in range(0, len(Z), B):
                k1 = min(len(Z), k0 + B); cx, cy, cz = .5 * (X[i0] + X[i1 - 1]), .5 * (Y[j0] + Y[j1 - 1]), .5 * (Z[k0] + Z[k1 - 1])
                h = math.sqrt((X[i1 - 1] - X[i0]) ** 2 + (Y[j1 - 1] - Y[j0]) ** 2 + (Z[k1 - 1] - Z[k0]) ** 2) * .5; d = world(cx, cy, cz, T)
                if abs(d) > 1.5 * h + 3:
                    F[i0:i1, j0:j1, k0:k1] = d; continue
                for i in range(i0, i1):
                    for j in range(j0, j1):
                        for k in range(k0, k1):
                            F[i, j, k] = world(X[i], Y[j], Z[k], T)
    return F


def axis(lo, hi, a, b, fine, coarse):
    v = list(np.arange(a, b + fine, fine)); s = fine
    while v[-1] < hi:
        s = min(coarse, s * 1.12); v.append(v[-1] + s)
    s = fine
    while v[0] > lo:
        s = min(coarse, s * 1.12); v.insert(0, v[0] - s)
    return np.array(v)


def nets(F, X, Y, Z):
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


_T = None


def tab():
    global _T
    if _T is None:
        _T = table(points(KID))
    return _T


def mesh(fine=.6, coarse=1.8, steps=4):
    import time
    t0 = time.time(); T = tab(); X = axis(-92, 92, -52, 52, fine, coarse); Y = axis(-170, 44, -12, 40, fine, coarse); Z = axis(-175, 120, -84, 96, fine, coarse)          # fine up to the hairline: with coarse cells on the forehead their edges showed as a small lattice in the skin
    F = fill(X, Y, Z, T); F[:, :, :2] = 5.; P, f = nets(F, X, Y, Z); P, f = biggest(P, f); A = neighbours(len(P), f); w = np.asarray(A.sum(1)).ravel()[:, None]

    def grad(P):
        e = .05; return np.stack([(at(P + np.eye(3)[i] * e, T) - at(P - np.eye(3)[i] * e, T)) / (2 * e) for i in range(3)], 1)
    low = P[:, 2] < Z[2] + 3
    for it in range(steps):
        G = grad(P); G2 = np.maximum((G ** 2).sum(1), .2); d = at(P, T); P = P - (np.clip(d / G2, -.4, .4) * ~low)[:, None] * G
        if it < steps - 1:
            L = A @ P / w - P; n = G / np.sqrt(G2)[:, None]; L -= (L * n).sum(1)[:, None] * n; P = P + .5 * L
    print(f"head: grid {F.shape}, {len(P)} points, bad {(~np.isfinite(P).all(1)).sum()}, {time.time() - t0:.1f} s", flush=True)
    return dict(v=P, f=f, sym=to_sym(P))


def normals(v, f):
    n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); N = np.zeros_like(v)
    for i in range(4):
        for k in range(3):
            N[:, k] += np.bincount(f[:, i], n[:, k], len(v))
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]


if __name__ == "__main__":
    import os, sys
    ROOT = os.environ.get("PLANCK", "."); os.makedirs(f"{ROOT}/out/girl", exist_ok=True); r = mesh(float(sys.argv[1]) if len(sys.argv) > 1 else .8)
    np.savez(f"{ROOT}/out/girl/form.npz", v=r["v"], f=r["f"].astype("i4"), sym=r["sym"], eyes=to_world([[EX, 0, 0], [-EX, 0, 0]]))
