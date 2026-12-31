"""Her head and neck as a distance field: a woman of thirty, mouth from closed to a full yawn. Grown out of our older child head (older/bubbles/girl/shape.py): same method, grown-up landmarks.
Head space: millimetres, x her right, y where the face looks, z up, origin in the middle between the eyeballs.   build(J, jaw, shut) -> dict(v, f, zone colours) in world metres
  ./W -p -m 3 -t 4 src/woman/head.py up"""
import math, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from numba import njit, prange
from scipy.interpolate import RBFInterpolator, CubicSpline
from woman import pose, nets
from woman.nets import smin, smax

C0 = np.array([0., -52., -4.]); NT, NP = 720, 361; EX = 31.0
KID = """
0 -70 114 ; 0 -30 108.5 ; 0 -6 97 ; 0 9.5 82 ; 0 18.6 66 ; 0 23.6 52 ; 0 25.4 39 ; 0 24.6 27 ; 0 21.0 16.5 ; 0 15.0 6.5 ; 0 11.5 -8 ; 0 12.5 -22 ; 0 16.6 -34 ; 0 19.8 -44 ; 0 19.6 -54 ; 0 17.2 -62 ; 0 13.4 -68.5 ; 0 15.8 -77 ; 0 14.4 -85 ; 0 7 -91.5 ; 0 -7 -91.5 ; 0 -26 -86
0 -108 107 ; 0 -139 87 ; 0 -156 60 ; 0 -161 30 ; 0 -149 -2 ; 0 -124 -32
30 -70 108.5 ; 54 -70 93 ; 69.5 -72 69 ; 28 -31 102 ; 50.5 -32 85.5 ; 26.5 -3 90 ; 46 -10 73 ; 30 -108 100 ; 53 -106 81 ; 30 -139 79 ; 51 -130 59 ; 30 -153 38 ; 54 -136 30 ; 30 -143 2 ; 52 -126 0 ; 28 -122 -30
15 17.2 65.5 ; 30 12.6 65 ; 46 0 65 ; 58 -18 65 ; 67 -42 66
15 22.2 51 ; 30 17.6 51 ; 44.5 6.6 51 ; 56.5 -11 51 ; 65.5 -32 51 ; 71 -55 50 ; 73.5 -82 48 ; 68.5 -115 46
15 24.2 38 ; 30 20.0 38 ; 44 10.5 38 ; 54.5 -4.5 38 ; 62 -23 38 ; 68 -45 38 ; 73.5 -78 36
14 23.4 26 ; 28 20.2 26 ; 40 13.8 26 ; 50 3.5 26 ; 57.5 -11.5 26 ; 63.5 -30 26 ; 69 -54 26 ; 72.5 -78 24 ; 68.5 -112 22
12 18.6 14 ; 22 17.0 14 ; 33 14.6 14 ; 43 9.4 13.5 ; 51.5 -.5 13 ; 58.5 -17 12 ; 64.5 -40 12 ; 69.5 -68 12
12 10.5 0 ; 17 5.5 0 ; 29 6.5 0 ; 41 4.4 0 ; 48 -2.5 0 ; 56 -16.5 0 ; 62.5 -37 0 ; 67 -60 0
12.5 10.5 -10 ; 22 11.6 -11 ; 32 11.9 -11 ; 42 8.6 -10.5 ; 51.5 -1.0 -10 ; 59 -17.5 -10 ; 64 -36 -10 ; 66 -58 -10
13 11.5 -20 ; 23 14.2 -20 ; 33 14.0 -20 ; 44 9.6 -20 ; 53.5 -.5 -20 ; 60 -17.5 -20 ; 63.4 -34 -20 ; 64.6 -54 -20
13 13.6 -31 ; 23 14.6 -31 ; 33 12.9 -31 ; 44 7.0 -31 ; 52.8 -4.5 -31 ; 58.6 -20 -31 ; 61 -36 -31 ; 62.6 -56 -31
13 16.8 -43 ; 23 15.0 -43 ; 33 11.3 -43 ; 43 4.4 -43 ; 51 -7.6 -43 ; 56.6 -24 -43 ; 59.0 -40 -43 ; 59.4 -58 -43
12 17.6 -54 ; 22 14.4 -54 ; 31.5 9.4 -54 ; 40 2.0 -54 ; 48 -10.6 -54 ; 53.6 -27.5 -54 ; 56 -43 -54 ; 55.6 -58 -54
11 15.0 -65 ; 20 12.0 -65 ; 29 6.6 -65 ; 37.5 -2.6 -65 ; 44.6 -14.6 -65 ; 49.8 -29.5 -65 ; 52 -44 -65 ; 51.4 -57 -65
10 14.4 -75 ; 18 10.4 -75 ; 26 3.6 -75 ; 33.4 -6.6 -75 ; 39.5 -18.6 -75 ; 44.6 -33 -74 ; 46.6 -46 -72
8.5 12.6 -84 ; 16 7.4 -84 ; 23.0 -2 -83 ; 29 -12.6 -82 ; 35 -24.6 -80 ; 40.5 -38 -77
8 6.6 -90.5 ; 15 -.6 -89.5 ; 21 -12 -87.5 ; 27 -25 -84
9 -7 -90.5 ; 15 -21 -87 ; 26 -39 -79 ; 42 -55 -67 ; 53 -80 -34 ; 59 -92 -12
"""
from woman.jaw import TMJ, jawed
ZL = 1.18


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def landmarks(jaw):
    p = np.array([[float(q) for q in b.split()] for l in KID.strip().splitlines() for b in l.split(";") if b.strip()]); z0 = p[:, 2].copy()
    p[:, 2] = np.where(z0 < 0, z0 * ZL, z0 * 1.035); p[:, 0] *= np.where(z0 > 10, .985, .975); back = p[:, 1] < -60; p[back, 1] = -60 + (p[back, 1] + 60) * 1.02
    p[:, 1] -= 3.0 * np.exp(-((p[:, 2] - 66) / 17) ** 2) * (p[:, 1] > -20)                                                       # a woman`s forehead leans back more than a child`s
    x, y, z = p.T; w = ss(-60, -84, z + .40 * (y + 10) * (y < -10)) * ss(-62, -30, y)                                           # what belongs to the lower jaw
    q = jawed(p, jaw, w); k = jaw / 27.; q[:, 0] *= 1 - .055 * k * np.exp(-((z + 62) / 26) ** 2) * ss(-40, -5, y)                    # cheeks are drawn in and long
    q[:, 1] -= 2.5 * k * np.exp(-((x - 36) / 13) ** 2 - ((z + 52) / 18) ** 2); return q


def table(p):
    q = np.concatenate([p, p[p[:, 0] > 0] * [-1, 1, 1]]) - C0; r = np.linalg.norm(q, axis=1); d = q / r[:, None]; f = RBFInterpolator(d, r, kernel="thin_plate_spline", smoothing=1.2e-4, degree=1)
    th = np.arange(NT) * 2 * np.pi / NT - np.pi; ph = np.linspace(-np.pi / 2, np.pi / 2, NP); T, P = np.meshgrid(th, ph, indexing="ij"); D = np.stack([np.sin(T) * np.cos(P), np.cos(T) * np.cos(P), np.sin(P)], -1); R = f(D.reshape(-1, 3)).reshape(NT, NP)
    gt = (np.roll(R, -1, 0) - np.roll(R, 1, 0)) / (4 * np.pi / NT) / np.maximum(np.cos(P), .05); gp = np.gradient(R, ph, axis=1); return np.stack([R, 1 / np.sqrt(1 + (gt ** 2 + gp ** 2) / R ** 2)], -1)


def lipring(jaw):
    """middle line of the lips as a closed line and its half thickness. Upper lip stays, lower one goes with the jaw, corners half way"""
    k = jaw / 27.; U = np.array([0, 20.0 - 2.5 * k, -60.2 + 1.5 * k]); L = jawed([[0, 18.4, -70.0]], jaw)[0] + [0, 0, 1.0 * k]; c = jawed([[0, 8.0, -65.0]], jaw * .5)[0]; wx = 24.5 - 3.0 * k; c[1] -= 1.0 * k
    um = np.array([wx * .60, U[1] * .80 + c[1] * .20, U[2] * .86 + c[2] * .14 - .6]); lm = np.array([wx * .60, L[1] * .78 + c[1] * .22, L[2] * .86 + c[2] * .14]); M = np.array([-1, 1, 1]); C = np.array([wx, c[1], c[2]]); ub = U + [0, -.8, .4 - .8 * k]; up = np.array([5.5, U[1] + .3, U[2] + 1.1 * (1 - k)])
    P = np.array([C, um, up, ub, up * M, um * M, C * M, lm * M, L, lm]); R = np.array([2.1, 4.2, 4.6, 4.3, 4.6, 4.2, 2.1, 5.0, 5.7, 5.0]) * (1 - .22 * k); R[[0, 6]] *= 1 + .3 * k
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]; f = CubicSpline(t, np.c_[np.r_[P, P[:1]], np.r_[R, R[:1]]], bc_type="periodic"); return f(np.linspace(0, t[-1], 73)[:-1])


def params(J, jaw, shut):
    H = J["Rh"]; o = J["head"]; h = lambda q: H.T @ (np.asarray(q, float) - o) * 1e3; Rc = J["Rc"]
    A = h(J["C1"] + J["Rh"] @ [0, .016, -.004]); B = h(J["C7"] + Rc @ [0, .026, -.012]); n = [*A, *B, *h(J["notch"]), *h(J["C7"] + (J["C1"] - J["C7"]) * .55), *h(J["acrR"]), *h(J["acrL"]), *h(J["T12"] + Rc @ [0, .03, .20])]
    ring = lipring(jaw); mid = ring[:, :3].mean(0); hx, hz = np.ptp(ring[:, 0]) / 2, np.linalg.norm(ring[18, :3] - ring[54, :3]) / 2; a = ring[18, :3] - ring[54, :3]; tilt = math.atan2(a[1], a[2]); chin = jawed([[0, 9.0, -101.0]], jaw)[0]
    return np.array(n + [*mid, hx, hz, tilt, jaw, shut, *chin], float), ring


def curve(p, n=36):
    p = np.array(p, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return CubicSpline(t, p)(np.linspace(0, t[-1], n))


HELIX = curve([[-7, 2, -1.5], [-9, 8, 1.0], [-10.5, 16, 2.6], [-8, 24, 3.2], [-1, 29.6, 3.6], [8, 29.5, 4.4], [14.5, 24, 5.6], [17.6, 15, 6.8], [17.6, 5, 7.2], [15, -5, 6.6], [11, -13, 5.0], [6, -20, 3.4], [1, -26, 2.2]])
ANTI = curve([[-3, 18, 1.4], [3, 15.5, 2.8], [8.6, 10, 4.6], [10, 3, 5.4], [8.4, -5, 5.2], [4, -11.5, 4.6], [-1.5, -14.5, 4.4]], 16)
g_ = dict(inline="always", fastmath=True)


@njit(**g_)
def g1(a, s): return math.exp(-(a / s) ** 2)


@njit(**g_)
def s1(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


@njit(**g_)
def ell(x, y, z, a, b, c):
    k0 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2); k1 = math.sqrt((x / a / a) ** 2 + (y / b / b) ** 2 + (z / c / c) ** 2); return k0 * (k0 - 1) / max(k1, 1e-6) if k0 > 1e-6 else -min(a, b, c)


@njit(**g_)
def seg(x, y, z, ax, ay, az, bx, by, bz):
    ux, uy, uz = bx - ax, by - ay, bz - az; px, py, pz = x - ax, y - ay, z - az; h = (px * ux + py * uy + pz * uz) / (ux * ux + uy * uy + uz * uz); h = min(1.0, max(0.0, h)); return math.sqrt((px - ux * h) ** 2 + (py - uy * h) ** 2 + (pz - uz * h) ** 2), h


@njit(**g_)
def cone(x, y, z, ax, ay, az, ra, bx, by, bz, rb):
    d, h = seg(x, y, z, ax, ay, az, bx, by, bz); return d - (ra + (rb - ra) * h)


@njit(fastmath=True)
def base(x, y, z, T):
    dx, dy, dz = x - C0[0], y - C0[1], z - C0[2]; r = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9; u = (math.atan2(dx, dy) + math.pi) / (2 * math.pi) * NT; v = (math.asin(max(-1.0, min(1.0, dz / r))) + math.pi / 2) / math.pi * (NP - 1)
    i = int(math.floor(u)); j = int(math.floor(v)); a = u - i; b = v - j; o0 = 0.0; o1 = 0.0
    wa = (-.5 * a + a * a - .5 * a ** 3, 1 - 2.5 * a * a + 1.5 * a ** 3, .5 * a + 2 * a * a - 1.5 * a ** 3, -.5 * a * a + .5 * a ** 3); wb = (-.5 * b + b * b - .5 * b ** 3, 1 - 2.5 * b * b + 1.5 * b ** 3, .5 * b + 2 * b * b - 1.5 * b ** 3, -.5 * b * b + .5 * b ** 3)
    for m in range(4):
        for n in range(4):
            w = wa[m] * wb[n]; q = (i + m - 1) % NT; k = min(NP - 1, max(0, j + n - 1)); o0 += w * T[q, k, 0]; o1 += w * T[q, k, 1]
    return (r - o0) * o1


@njit(fastmath=True)
def ear(ax, y, z, s):
    X, Y, Z = (ax - 64.5) / s, (y + 76.0) / s, (z + 11.0) / s; c, d = math.cos(.21), math.sin(.21); e1, e2 = -(Y * c + Z * d), Z * c - Y * d; out = .42; c, d = math.cos(out), math.sin(out); o = X * c - (e1 + 9) * d; e1 = (e1 + 9) * c + X * d - 9
    if e1 * e1 + e2 * e2 + o * o > 60 ** 2: return 1e3
    plate = ell(e1 - 2.5, e2 - 3.5, o - 2.0 - .16 * e1, 15.0, 25.5, 40.0); sheet = abs(o - 2.2 - .17 * e1) - 1.6; d0 = smax(plate, sheet, 2.0); m = 1e3
    for i in range(len(HELIX) - 1):
        A, B = HELIX[i], HELIX[i + 1]; r = 2.3 - .7 * abs(i - 17) / 17; m = min(m, seg(e1, e2, o, A[0], A[1], A[2], B[0], B[1], B[2])[0] - r)
    d0 = smin(d0, m, 2.2); m = 1e3
    for i in range(len(ANTI) - 1):
        A, B = ANTI[i], ANTI[i + 1]; m = min(m, seg(e1, e2, o, A[0], A[1], A[2], B[0], B[1], B[2])[0] - 2.2)
    d0 = smin(d0, m, 3.2); d0 = smin(d0, ell(e1 - 1.0, e2 + 22.5, o - 1.8, 6.0, 7.4, 3.0), 5.0); d0 = smin(d0, max(ell(e1 - 1.0, e2 + 2.0, o - 4.4, 10.2, 13.0, 8.8), o - 3.4), 2.5); d0 = smin(d0, ell(e1 + 3.0, e2 - 2.0, o + 5.0, 10.0, 20.0, 8.0), 4.0)
    d0 = smax(d0, -ell(e1 - 1.0, e2 + 2.0, o - 5.4, 7.8, 10.6, 7.4), 1.8); d0 = smin(d0, cone(e1, e2, o, -9.0, -1.0, 2.0, 3.0, -4.6, -5.0, 4.2, 2.4), 3.0); d0 = smax(d0, -ell(e1 + 3.5, e2 + 5.0, o + 1.0, 2.8, 3.4, 6.0), 1.5); return d0 * s


@njit(fastmath=True)
def field(x, y, z, T, p, ring):
    ax = abs(x); d = base(x, y, z, T); jaw = p[27]; k = jaw / 27.0; shut = p[28]; C = p[29:32]
    # neck
    if z < 10:
        n = cone(x, y, z, p[0], p[1], p[2], 48.5, p[3], p[4], p[5], 53.0); n = max(n, z + 14)
        for q in (0, 1):
            sg = 1.0 - 2 * q; n = smin(n, cone(x, y, z, 53.0 * sg, -84, -34, 8.0, p[6] + 10 * sg, p[7], p[8], 7.0), 15.0); S = p[12:15] if q == 0 else p[15:18]; n = smin(n, cone(x, y, z, p[9] + 18 * sg, p[10] - 10, p[11], 24.0, S[0], S[1], S[2], 21.0), 40.0)
            n = smin(n, cone(x, y, z, p[6] + 15 * sg, p[7] - 4, p[8] - 3, 10.0, S[0], S[1] + 10, S[2] - 4, 11.0), 16.0)
        n = smin(n, cone(x, y, z, 0, C[1] - 46, C[2] - 2 + 12 * k, 11.0, p[6], p[7] - 4, p[8] + 6, 9.0), 18.0); n -= 2.2 * g1(x, 9.0) * g1(z - (C[2] - 20), 12.0) * s1(-75, -45, y)      # windpipe with a trace of the larynx
        n += 4.0 * math.exp(-((x - p[6]) ** 2 + (y - p[7]) ** 2 + (z - p[8] - 2) ** 2) / 130.0); n = smin(n, ell(x - p[18], y - p[19], z - p[20], 128, 84, 66), 36.0); d = smin(d, n, 16.0)
    if ax > 44 and y < -34 and y > -124 and -60 < z < 46: d = smin(d, ear(ax, y, z, .97), 3.5)
    if y > -95 and ax > 25 and -120 < z < 85:
        d += 3.4 * math.exp(-((ax - 62) / 10) ** 2 - ((y + 25) / 23) ** 2 - ((z - 26) / 16) ** 2); d -= 2.6 * math.exp(-((ax - 58) / 9) ** 2 - ((y + 20) / 18) ** 2 - ((z + 10) / 8) ** 2); d += (1.8 + 1.6 * k) * math.exp(-((ax - 52) / 10) ** 2 - ((y + 16) / 17) ** 2 - ((z + 40 + 6 * k) / 15) ** 2)
        d -= 1.6 * math.exp(-((ax - 50) / 8) ** 2 - ((y + 52) / 12) ** 2 - ((z + 80) / 9) ** 2) * (1 - .5 * k)                                     # corner of the jaw
    if not (y > -62 and z < 100 and z > -150): return d
    f = s1(-20, 0, y)
    d -= .5 * math.exp(-((ax - 23) / 14) ** 2 - ((z - 57) / 14) ** 2) * f; d -= 1.3 * g1(seg(ax, y, z, 13, 21.0, 19.0, 41, 12, 21.0)[0], 6.4); d += .6 * math.exp(-(ax / 6.5) ** 2 - ((z - 13) / 5.5) ** 2) * s1(4, 14, y); d -= 1.3 * math.exp(-((ax - 46) / 10) ** 2 - ((z + 18) / 8) ** 2) * f
    fold = .9 + .8 * k; d += fold * g1(seg(ax, y, z, 16.5, 15, -41, 27.5 + 2 * k, 9 - 3 * k, -62 - 8 * k)[0], 3.4) - .7 * k * g1(seg(ax, y, z, 21.5, 15, -40, 33.5, 8, -61)[0], 5.0)          # fold from the nose to the corner of the mouth
    d += .6 * g1(seg(ax, y, z, 15.5, 11.5, -9, 30, 11, -17)[0], 4.0)
    # nose
    n = cone(ax, y, z, 0, 10.8, 6, 4.0, 0, 30.5, -31.0, 5.0); n = smin(n, ell(ax, y - 19.6, z + 11.0, 5.0, 5.2, 9.0), 6.0); n = smin(n, cone(ax, y, z, 3.8, 6.5, -4, 4.8, 6.4, 16.5, -34.0, 6.2), 7.0); n = smin(n, ell(math.sqrt(ax * ax + 2.4) - 1.5, y - 31.6, z + 35.6, 6.6, 7.0, 6.0), 8.0)
    c, s = math.cos(.34), math.sin(.34); u, v = ax - 11.0 - .8 * k, y - 21.0; u, v = u * c + v * s, -u * s + v * c; n = smin(n, ell(u, v, z + 39.4 - .10 * v, 4.8, 8.6, 6.2), 5.5); n = smin(n, cone(ax, y, z, 0, 33.0, -40.4, 2.9, 0, 19.0, -44.6, 3.3), 4.0); n = smin(n, cone(ax, y, z, 12.4, 14.4, -43.0, 2.2, 8.2, 20.2, -44.6, 1.5), 2.5)
    d = smin(d, n, 3.6 + 6.2 * s1(-38, -16, z)); d += .7 * g1(seg(ax, y, z, 16.6, 16.0, -36.0, 16.6, 14.0, -43.0)[0], 1.8); d += .40 * g1(seg(ax, y, z, 12.6, 24.6, -32.4, 8.4, 31.6, -33.8)[0], 2.6)
    c, s = math.cos(.42), math.sin(.42); u, v = ax - 6.8, y - 24.4; u, v = u * c + v * s, -u * s + v * c; d = smax(d, -ell(u + .10 * (z + 44), v - 1.3, z + 43.4, 2.7, 5.2, 4.2), 2.0); d = smax(d, -ell(ax - 4.8, y - 22.6, z + 37.5, 2.2, 4.2, 5.0), 1.8); fi = g1(y - 21, 8.0) * s1(-59, -54, z) * (1 - s1(-47, -43.5, z)); d += (.7 * g1(ax, 2.6) - .35 * g1(ax - 4.9, 2.3)) * fi
    # chin
    d -= 1.4 * math.exp(-(ax / 12) ** 2 - ((z - C[2] - 8) / 9) ** 2 - ((y - C[1]) / 16) ** 2); d += 1.3 * math.exp(-(ax / 17) ** 2 - ((z - C[2] - 23) / 5.5) ** 2 - ((y - C[1] - 5) / 13) ** 2)
    # lips and the hollow of the mouth
    if ax < 40 and y > -58 and z < -40:
        best = 1e9; r = 0.0; m = len(ring); w = 0
        for i in range(m):
            q = (x - ring[i, 0]) ** 2 + (y - ring[i, 1]) ** 2 + (z - ring[i, 2]) ** 2
            if q < best: best = q; w = i
        for i in (w - 1, w):
            a, b = ring[i % m], ring[(i + 1) % m]; e, h = seg(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2]); e -= a[3] + (b[3] - a[3]) * h; r = e if i == w - 1 else min(r, e)
        d = smin(d, r, 5.0 - 1.0 * k); c, s = math.cos(p[26]), math.sin(p[26]); u, v, w_ = x - p[21], y - p[22], z - p[23]; v, w_ = v * c - w_ * s, v * s + w_ * c; hx, hz = p[24] - 3.0, p[25] - 4.6
        if k > .08: d = smax(d, -max(ell(u, v + 6, w_, hx, 46.0, max(hz, .5)), -v - 44), 3.0); d = smax(d, -ell(u, v + 24, w_ - 2, hx + 5, 20.0, max(hz + 1, 1.0)), 4.0)
        else:
            zc = -65.0 + .02 * ax * ax - .7 * g1(ax, 4.0); d += 1.6 * g1(z - zc, .8) * s1(-2, 8, y) * (1 - s1(22, 25, ax))
    # eyes, shut: the lid is a ball under skin, a curved line where both lids meet, small rays at the outer corner when she squeezes them
    if -30 < z < 32 and 8 < ax < 66:
        X = ax - EX; r = math.sqrt(X * X + y * y + z * z) - 13.4; d = smin(d, r, 4.5); q = X / 15.5; line = -5.0 + 2.6 * q * q + 1.2 * q; on = 1 - s1(.80, 1.12, abs(q)); d += 1.0 * g1(z - line, .85) * on - .45 * g1(z - line - 2.2, 1.5) * on - .35 * g1(z - line + 2.4, 1.6) * on
        up = 7.0 - 2.2 * q * q - 2.4 * shut; d += (.9 + .5 * shut) * g1(z - up, 1.6) * (1 - s1(.95, 1.35, abs(q))); d -= 1.6 * shut * g1(z - 15 - .06 * X, 5.0) * g1(X, 20.0); d += .5 * g1(z + 15.0 - .010 * X * X, 2.2) * on
        for j in (-1.5, -.4, .7, 1.7): d += .55 * shut * g1(seg(ax, y, z, 47.5, -2.5, -3.0 + 2.0 * j, 60.0, -17.0, -2.0 + 8.5 * j)[0], 1.1)
    return d


@njit(parallel=True, fastmath=True)
def at(P, T, p, ring):
    o = np.empty(len(P))
    for i in prange(len(P)): o[i] = field(P[i, 0], P[i, 1], P[i, 2], T, p, ring)
    return o


@njit(parallel=True, fastmath=True)
def grid(X, Y, Z, T, p, ring):
    F = np.empty((len(X), len(Y), len(Z)), np.float32); B = 8; nb = (len(X) + B - 1) // B
    for bi in prange(nb):
        i0, i1 = bi * B, min(len(X), bi * B + B)
        for j0 in range(0, len(Y), B):
            j1 = min(len(Y), j0 + B)
            for k0 in range(0, len(Z), B):
                k1 = min(len(Z), k0 + B); h = .5 * math.sqrt((X[i1 - 1] - X[i0]) ** 2 + (Y[j1 - 1] - Y[j0]) ** 2 + (Z[k1 - 1] - Z[k0]) ** 2); d = field(.5 * (X[i0] + X[i1 - 1]), .5 * (Y[j0] + Y[j1 - 1]), .5 * (Z[k0] + Z[k1 - 1]), T, p, ring)
                if abs(d) > 1.6 * h + 6: F[i0:i1, j0:j1, k0:k1] = d; continue
                for i in range(i0, i1):
                    for j in range(j0, j1):
                        for k in range(k0, k1): F[i, j, k] = field(X[i], Y[j], Z[k], T, p, ring)
    return F


def setup(J, n):
    jaw, shut = float(n["jaw"]), float(n["shut"]); p, ring = params(J, jaw, shut); return table(landmarks(jaw)), p, ring


def axis(lo, hi, a, b, fine, coarse):
    v = list(np.arange(a, b + fine, fine)); s = fine
    while v[-1] < hi: s = min(coarse, s * 1.12); v.append(v[-1] + s)
    s = fine
    while v[0] > lo: s = min(coarse, s * 1.12); v.insert(0, v[0] - s)
    return np.array(v)


def build(key, fine=.9, coarse=2.2):
    n = pose.numbers(key); J = pose.joints(n); S = setup(J, n); T, p, ring = S; X = axis(-150, 150, -76, 76, fine, coarse); Y = axis(-215, 46, -100, 44, fine, coarse); Z = axis(-205, 124, -132, 60, fine, coarse)
    def fill():
        F = grid(X, Y, Z, *S); F[:, :, :2] = 5.; F[:2] = 5.; F[-2:] = 5.; F[:, :2] = 5.; return F
    P, f = nets.surface(fill, X, Y, Z, lambda P: at(P, *S), 4); return P, f, S, J, n


def zones(P, S):
    """painted places: blood, lips, shadow of the hair, oil, dark round the eyes, inside of the mouth"""
    from woman import hair
    T, p, ring = S; x, y, z = P.T; ax = np.abs(x); g = lambda c, r: np.exp(-(((ax - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)); d = np.full(len(P), 99.); lo = np.zeros(len(P))
    for q in ring: e = np.linalg.norm(P - q[:3], axis=1) - q[3]; m = e < d; d[m] = e[m]
    lip = np.clip(1 - (d - .1) / 1.1, 0, 1) * (y > ring[:, 1].min() - 4) * (ax < p[24] + 3); c = ring[:, :3].mean(0); c2, s2 = math.cos(p[26]), math.sin(p[26]); v, w = y - p[22], z - p[23]; v, w = v * c2 - w * s2, v * s2 + w * c2; inn = np.clip((-v - 4.5) / 3, 0, 1) * ((x / (p[24] + 6)) ** 2 + (w / (p[25] + 6)) ** 2 < 1) * (p[27] > 3) * (d > -.5); lip = lip * (1 - inn)
    red = .55 * g((0, 34, -36), (11, 14, 10)) + .42 * g((40, 6, -26), (15, 20, 14)) + .8 * (ax > 66) * (z < 26) * (z > -46) * (y < -58) * (y > -112) + .25 * g((0, 8, -98), (14, 16, 10)) + .30 * g((31, 10, 2), (16, 9, 7)) + .25 * g((14, 18, -44), (6, 9, 6)); oil = g((0, 30, -28), (13, 14, 22)) + .8 * g((0, 22, 45), (34, 18, 20)) + .4 * g((0, 12, -95), (14, 15, 10)); ringd = .8 * g((30, 9, -13), (13, 9, 6)) + .35 * g((18, 14, 2), (6, 9, 8)); hl = hair.hairline(P); sc = np.clip((hl - 1) / 9, 0, 1) * (z > -90) * (ax < 90); ear_ = (ax > 65.5) & (y < -55) & (y > -112) & (z < 26); sc[ear_] = 0
    return np.stack([np.clip(red, 0, 1), lip, sc], 1).astype("f4"), np.stack([np.clip(oil, 0, 1), ringd, inn], 1).astype("f4")


def world(P, J): return P @ J["Rh"].T * 1e-3 + J["head"]


def save(k):
    P, f, S, J, n = build(k); T, p, ring = S; z1, z2 = zones(P, S); env.save(f"{env.CACHE}/head_{k}.npz", v=world(P, J).astype("f4"), f=f.astype("i4"), rest=P.astype("f4"), z1=z1, z2=z2, ring=ring, p=p, T=T.astype("f4")); print("head", k, len(P), "bad", (~np.isfinite(P).all(1)).sum(), flush=True)


if __name__ == "__main__":
    for k in sys.argv[1:] or ("up", "type"): save(k)
