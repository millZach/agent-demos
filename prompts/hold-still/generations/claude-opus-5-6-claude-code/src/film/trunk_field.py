"""Hold Still, trunk: the surface of the General Sherman Tree as a function of (compass angle, height, age).
Everything is computed point by point with numba, so it is exact at any mesh density and continuous in the age.
Bark keeps its compass angle and its height; a level of ridges only shows when the trunk is wide enough for it.
"""
import os, sys, math
os.environ.setdefault("NUMBA_CACHE_DIR", "/root/work/holdstill/trunk/nbcache")
if sys.version_info[:2] == (3, 13): sys.path.append("/root/work/holdstill/trunk/pylib")
import numpy as np
import numba
from numba import njit, prange
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film

TAU = 2 * math.pi
R0 = 3.5                                   # metres: turns angles into "metres along the bark" for the pattern coordinates
_a = np.arange(256) * TAU / 256
GX, GY = np.cos(_a), np.sin(_a)

# distance of the bark from the axis today, from the laser scan: compass, then at 1.5 / 3.5 / 6.25 / 10.5 m (the dent of the hollow, 78 to 113, is left out: it is added below)
SCAN = np.array([(0, 4.2, 3.6, 3.3, 2.8), (15, 4.8, 3.7, 3.4, 2.9), (30, 4.5, 3.8, 3.4, 3.0), (45, 4.0, 3.5, 3.3, 3.1), (60, 4.9, 4.0, 3.6, 3.1), (75, 4.6, 3.8, 3.5, 3.2), (97, 4.2, 3.6, 3.35, 3.1), (120, 4.0, 3.4, 3.2, 2.9), (135, 3.9, 3.6, 3.2, 2.9), (150, 3.5, 3.3, 2.85, 2.75),
                 (165, 3.25, 3.1, 2.85, 2.75), (180, 3.7, 3.4, 3.1, 2.8), (195, 4.0, 3.3, 3.0, 2.7), (210, 4.0, 3.2, 2.9, 2.7), (225, 4.1, 3.3, 3.0, 2.7), (240, 4.3, 3.4, 3.1, 2.8), (255, 3.9, 3.2, 2.8, 2.6), (270, 4.4, 3.7, 3.1, 2.8), (285, 4.7, 4.1, 3.6, 3.0), (300, 4.2, 3.9, 3.3, 3.0),
                 (315, 3.6, 3.3, 3.0, 3.0), (330, 3.4, 3.0, 2.8, 2.6), (345, 3.5, 3.3, 3.1, 2.6)])


def _form():
    g = np.arange(360.); k = np.exp(-(np.arange(-18, 19) / 6.5) ** 2); k /= k.sum(); o = []
    for c in range(1, 5):
        a = np.interp(g, np.r_[SCAN[:, 0] - 360, SCAN[:, 0], SCAN[:, 0] + 360], np.tile(SCAN[:, c], 3)); a = np.convolve(np.r_[a[-18:], a, a[:18]], k, "valid"); o.append(a / a.mean())
    o.append(1 + .45 * (o[-1] - 1)); return np.array([o[0]] + o)


FORM, FORMZ = _form(), np.array([-2., 1.5, 3.5, 6.25, 10.5, 32.])
def _wide(F, w=16.): k = np.exp(-(np.arange(-48, 49) / w) ** 2); k /= k.sum(); return np.array([np.convolve(np.r_[f[-48:], f, f[:48]], k, "valid") for f in F])
FORMS = _wide(FORM)                                                          # the same outline without its single lobes
# clefts between the broad lobes: compass, depth of the cleft (m) low down and at 12 m, half width (m)
UP = np.array([(12., .20, .12, .16), (45., .26, .14, .16), (68., .14, .12, .16), (96., .00, .12, .16), (138., .16, .10, .15), (165., .46, .16, .13), (196., .30, .13, .14), (222., .18, .12, .18), (252., .25, .12, .18), (300., .20, .14, .16), (330., .25, .16, .2), (350., .15, .12, .14)])
# toes at the ground: compass of the gaps, reach of the toe that follows (m), how high the gap runs (m), depth of the gap (m)
TOE = np.array([(4., .16, 1.6, .3), (19., .62, 2.0, .3), (45., .14, 2.6, .45), (58., .70, 1.5, .3), (81., .10, .5, .05), (112., .35, 1.4, .3), (128., .38, 2.2, .5), (146., .40, 1.4, .6), (163., .28, 2.6, 1.05), (180., .42, 1.8, .6), (190., .22, .9, .35), (199., .34, 1.3, .6), (209., .42, 1.1, .5),
                (224., 1.25, 1.7, .6), (250., .22, 1.8, .4), (259., .85, 2.2, .5), (283., .34, 2.0, .5), (293., .72, 1.8, .5), (314., .14, 1.4, .5), (327., .45, 2.0, .5), (348., .30, 1.8, .45)])
# how strongly ribbed the bark is, over the compass
# one-shot version: the hollow is turned to the camera, and its surroundings on the bark come with it (the toes beside it, the calm place above it, the bare streak over its tip); the fists and the cleft that were there go
TURN = film.HOLLOW_AZ - 96.
if abs(TURN) > 1.:
    _off = lambda a: np.abs((np.asarray(a) - film.HOLLOW_AZ + 180.) % 360. - 180.)
    UP = UP[_off(UP[:, 0]) > 20.]; UP = np.concatenate([UP, [(film.HOLLOW_AZ, .00, .12, .16)]]); UP = UP[np.argsort(UP[:, 0])]
    TOE = TOE[_off(TOE[:, 0]) > 24.]; TOE = np.concatenate([TOE, [(81. + TURN, .10, .5, .05), (112. + TURN, .35, 1.4, .3)]]); TOE = TOE[np.argsort(TOE[:, 0])]
RIB = np.interp(np.arange(361), [0, 30, 60, 85, 115, 138, 155, 185, 208, 232, 265, 300, 330, 360], [.95, 1., .95, 1., .90, .60, .41, .41, .72, 1., .7, .65, .8, .95])
# long places without bark: compass, height of the middle, half width, half length (m), depth (m)
BARE = np.array([(187.5, .74, .13, .13, .03), (256.5, .85, .26, 1.05, .05), (98., 11.2, .26, 1.45, .15), (328., 1.35, .62, 1.75, .34), (331., 3.6, .22, 1.5, .16), (22., 27., .16, 5.0, .06), (251., 17.5, .14, 3.4, .06), (188., 44., .22, 5.5, .07), (302., 36., .2, 6.0, .07), (118., 33., .13, 3.6, .05)])


def _stamps():
    """knots, holes, lumps: compass, height, half width, half height, kind (0 lump, 1 hole, 2 knot), size out or in (m)"""
    rg = np.random.default_rng(7)
    S = [(147., 5.55, .09, .11, 1, .30), (144., 6.9, .14, .14, 1, .30), (133., 3.4, .11, .08, 1, .28), (138., 6.5, .20, .28, 2, .10), (176., 5.0, .12, .2, 2, .06), (184., 4.2, .10, .16, 2, .06), (131., 3.05, .5, .30, 0, .12), (128., 7.7, .07, .07, 1, .2), (112., 9.6, .13, .13, 1, .28), (101., 10.4, .34, .42, 2, .14), (99., 12.75, .24, .26, 1, .35),
         (76., 7.6, .09, .10, 1, .22), (66., 5.2, .12, .10, 2, .07), (52., 8.6, .09, .12, 1, .2), (30., 6.1, .15, .13, 2, .08), (58., 2.1, .22, .3, 2, .05),
         (154., 1.4, .42, .36, 0, .30), (143., .65, .36, .30, 0, .30), (170., .7, .40, .32, 0, .20), (124., 1.8, .8, .6, 0, .20), (184., 1.65, .6, .35, 0, .16), (322., 3.4, .5, .4, 0, .22), (338., 2.6, .45, .5, 0, .28),
         (133., 20.5, .55, .75, 0, .62), (131., 19.6, .4, .4, 0, .3), (136., 20.0, .22, .2, 1, .3)]
    # the foot on the side of the visitors: fists, shoulders and the dark gap between them (two photographs of the foot, seen from compass 192 and 202)
    S += [(215., .52, .46, .55, 3, .50), (204.5, .48, .30, .46, 3, .40), (193., 1.22, .50, .46, 3, .56), (185., .40, .44, .55, 3, .52), (172.5, 1.85, .72, .95, 3, .36), (179.2, 1.05, .12, .40, 1, .50), (238., .80, .80, .72, 3, .30), (205., 1.95, .75, .42, 3, .13), (216., 1.75, .58, .45, 3, .15), (229., 2.15, .66, .75, 3, .17),
          (143., .50, .40, .42, 3, .22), (155., .45, .34, .40, 3, .26), (288., .60, .50, .55, 3, .36), (303., .45, .42, .45, 3, .28), (268., .55, .5, .5, 3, .30), (340., .60, .42, .45, 3, .28)]
    for i in range(95):
        z = 2.5 + 62 * rg.random() ** 1.5; k = rg.random()
        s = rg.uniform(.05, .13)
        S.append((rg.random() * 360, z, s, s * rg.uniform(.8, 1.7), 1 if k < .5 else 2, s * rg.uniform(1., 2.2) if k < .5 else s * .7))
    for i in range(70):
        s = rg.uniform(.2, .55); S.append((rg.random() * 360, 1.0 + 50 * rg.random() ** 1.7, s, s * rg.uniform(.5, 1.1), 0, s * rg.uniform(.10, .24)))
    for i in range(16):                                                        # swollen feet of the great limbs
        s = rg.uniform(.32, .6); S.append((rg.random() * 360, rg.uniform(38., 68.), s, s * rg.uniform(1.1, 1.7), 0, s * rg.uniform(.28, .5)))
    S = np.array(S, float); return S[np.argsort(S[:, 1])]


ST = _stamps()
if abs(TURN) > 1.:
    BARE = np.concatenate([BARE[~((_off(BARE[:, 0]) < 20.) & (BARE[:, 1] < 14.))], [(98. + TURN, 11.2, .26, 1.45, .15)]])
    ST = ST[~((_off(ST[:, 0]) < 21.) & (ST[:, 1] < 10.2))]; ST = np.concatenate([ST, [(101. + TURN, 10.4, .34, .42, 2, .14), (99. + TURN, 12.75, .24, .26, 1, .35)]]); ST = ST[np.argsort(ST[:, 1])]
# hollow: height above the ground, full width of the opening (m), depth (m), left shift of the middle (m)
HOL = np.array([(-3., 2.55, 1.4, .0), (0.3, 2.5, 1.45, .0), (1.2, 2.35, 1.5, .0), (2.25, 2.10, 1.45, .02), (3.25, 1.74, 1.35, .03), (5.05, 1.32, 1.1, .04), (6.6, .90, .85, .03), (8.0, .50, .58, .0), (9.0, .22, .30, -.06), (9.8, .0, .0, -.12), (90., .0, .0, -.12)])


@njit(inline="always")
def hs(i, j, s):
    h = (i * 374761393 + j * 668265263 + s * 974711 + 1013904223) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    h = h ^ (h >> 16)
    h = (h * 2246822519) & 0xffffffff
    return h ^ (h >> 13)


@njit(inline="always")
def rn(i, j, s): return hs(i, j, s) / 4294967296.0


@njit(inline="always")
def ss(a, b, x):
    t = (x - a) / (b - a); t = 0. if t < 0. else (1. if t > 1. else t)
    return t * t * (3. - 2. * t)


@njit(cache=True)
def gn(u, n, y, s):
    """gradient noise, n cells around the trunk (closes on itself), about -1..1"""
    x = u * n; ix = int(math.floor(x)); iy = int(math.floor(y)); fx = x - ix; fy = y - iy
    a = fx * fx * fx * (fx * (fx * 6. - 15.) + 10.); b = fy * fy * fy * (fy * (fy * 6. - 15.) + 10.)
    i0 = ix % n; i1 = (ix + 1) % n
    h = hs(i0, iy, s) & 255; v00 = GX[h] * fx + GY[h] * fy
    h = hs(i1, iy, s) & 255; v10 = GX[h] * (fx - 1.) + GY[h] * fy
    h = hs(i0, iy + 1, s) & 255; v01 = GX[h] * fx + GY[h] * (fy - 1.)
    h = hs(i1, iy + 1, s) & 255; v11 = GX[h] * (fx - 1.) + GY[h] * (fy - 1.)
    p = v00 + (v10 - v00) * a; q = v01 + (v11 - v01) * a
    return 1.5 * (p + (q - p) * b)


@njit(cache=True)
def vor(u, n, y, s):
    """long cells, n around: distance to the nearest border (in cells), number of the cell, place in the cell"""
    x = u * n; ix = int(math.floor(x)); iy = int(math.floor(y)); fx = x - ix; fy = y - iy
    best = 9.; bi = 0; bj = 0; bx = 0.; by = 0.
    for j in range(-1, 2):
        for i in range(-1, 2):
            c = (ix + i) % n; r = hs(c, iy + j, s)
            px = i + .1 + .8 * ((r & 65535) / 65536.) - fx; py = j + .1 + .8 * ((r >> 16) / 65536.) - fy
            d = px * px + py * py
            if d < best: best = d; bi = i; bj = j; bx = px; by = py
    e = 9.
    for j in range(bj - 1, bj + 2):
        for i in range(bi - 1, bi + 2):
            if i == bi and j == bj: continue
            c = (ix + i) % n; r = hs(c, iy + j, s)
            px = i + .1 + .8 * ((r & 65535) / 65536.) - fx; py = j + .1 + .8 * ((r >> 16) / 65536.) - fy
            dx = px - bx; dy = py - by; l = math.sqrt(dx * dx + dy * dy) + 1e-9
            d = (.5 * (px + bx) * dx + .5 * (py + by) * dy) / l
            if d < e: e = d
    return e, hs((ix + bi) % n, iy + bj, s + 77), -bx, -by


@njit(cache=True)
def tab(x, xs, ys):
    if x <= xs[0]: return ys[0]
    for i in range(1, len(xs)):
        if x < xs[i]:
            t = (x - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[i - 1] + (ys[i] - ys[i - 1]) * t
    return ys[-1]


@njit(cache=True)
def lobe(azd, B):
    """place between two gaps: number of the gap below, -1..1 across, width in degrees"""
    n = len(B)
    for i in range(n):
        b0 = B[i, 0]; b1 = B[(i + 1) % n, 0]
        if i == n - 1: b1 += 360.
        a = azd
        if a < B[0, 0]: a += 360.
        if b0 <= a < b1: return i, 2. * (a - b0) / (b1 - b0) - 1., b1 - b0
    return 0, 0., 40.


@njit(cache=True)
def spline(x, xs, ys):
    """smooth table"""
    if x <= xs[0]: return ys[0]
    for i in range(1, len(xs)):
        if x < xs[i]:
            t = (x - xs[i - 1]) / (xs[i] - xs[i - 1]); t = .5 * t + .5 * t * t * (3. - 2. * t); return ys[i - 1] + (ys[i] - ys[i - 1]) * t
    return ys[-1]


@njit(cache=True)
def hollow(zl, hw, hd):
    """width, depth, shift at a height for a hollow that has reached hw (0..1) of its width and hd of its depth"""
    z2 = zl / max((.10 + .90 * hw) * min(1., hw / .42) ** .7, .02) if zl > 0 else zl          # the first fire opens it from the ground upwards, the later ones carry it higher
    return spline(z2, HOL[:, 0], HOL[:, 1]) * hw, spline(z2, HOL[:, 0], HOL[:, 2]) * hd, spline(z2, HOL[:, 0], HOL[:, 3])


@njit(cache=True)
def kept(azd, year):
    """1 = the foot with its toes as on the photographs (from about 1900 on, compass 12 to 262), 0 = a calm ring of flat ridges that widens into the soil"""
    return ss(1872., 1899., year) * ss(2., 20., azd) * ss(276., 256., azd)


@njit(cache=True)
def point(az, z, R, kr, age, gz, res, hw, hd, lip, burn, deadtop, P, C, X, UV, i):
    """one point of the surface. az radians, z metres, R mean radius here at this age, kr = R / R today, gz = ground height here"""
    u = az / TAU; u -= math.floor(u); zl = z - gz; azd = u * 360.
    ztop = z
    # --- how the grain runs: slow lean, wander, a little shake
    flow = .30 * gn(u, 7, z / 6.5, 1) + .10 * gn(u, 17, z / 3.2, 2) + .018 * gn(u, 60, z / 1.1, 3)
    low = math.exp(-max(zl, 0.) / 1.6)
    flow += low * (.22 * gn(u, 24, z / 1.1, 4))
    # --- knots, holes, lumps
    dk = 0.; hole = 0.; knot = 0.; bulge = 0.; fist = 0.
    grown = ss(.18, .6, kr); keep = kept(azd, age - 180.); calm = 1. - keep; d3 = 1. - .70 * calm * ss(2.3, 1.2, zl)
    for k in range(len(ST)):
        dz = (zl if ST[k, 4] > 2.5 or ST[k, 1] < 1.3 else z) - ST[k, 1]                     # the low ones are measured from the ground under them
        if ST[k, 4] < .5 and dz < 0: rz = ST[k, 3] * .8
        elif dz < 0 and ST[k, 4] < 1.5: rz = ST[k, 3] * 2.1
        elif dz < 0 and ST[k, 4] > 2.5 and ST[k, 1] < .9: rz = ST[k, 3] * 1.55       # the low ones stand on the ground
        else: rz = ST[k, 3]
        if dz > 3.5 * rz + .5: continue
        if dz < -4.5: break
        if dz < -3.5 * rz - .5: continue
        dx = azd - ST[k, 0]; dx = dx - 360. * round(dx / 360.)
        dx = dx * TAU / 360. * R0
        if abs(dx) > 5. * ST[k, 2]: continue
        q2 = (dx / ST[k, 2]) ** 2 + (dz / rz) ** 2
        if q2 > 16.: continue
        kind = ST[k, 4]; a = ST[k, 5]
        if kind < .5: bulge += a * math.exp(-1.1 * q2)
        elif kind > 2.5:                                                        # a fist: round all over, with a crease where it meets the rest
            q = math.sqrt(q2) * (1. + .16 * gn(u, 30, z / .5, 97) + .07 * gn(u, 90, z / .16, 98)); b = max(0., 1. - q * q); upw = ss(-1., 1., dz / ST[k, 3]); fist = max(fist, keep * ss(1.25, .6, q)); flow += -dx * .15 * math.exp(-.7 * q2)
            bulge += (1. - .85 * calm) * kr * a * (b ** (.72 + .62 * upw) * (1. - .22 * gn(u, 26, z / .42, 99) - .08 * gn(u, 70, z / .17, 104)) - .13 * ss(.15, .40, a) * (1. - .9 * upw) * math.exp(-((q - 1.04) / .13) ** 2))
        else:
            q = math.sqrt(abs(dx / ST[k, 2]) ** 1.5 + abs(dz / rz) ** 1.6); q *= 1. + ss(1.9, .8, q) * (.55 * gn(u, 90, z / .19, 40) + .30 * gn(u, 230, z / .08, 41))      # ragged only near the rim, otherwise rims show up far away
            flow += -dx * .35 * math.exp(-.5 * q2)                       # the grain runs around it
            if kind < 1.5:
                # a hood over the hole: steep above, open below
                up_ = ss(-.95, .55, dz / rz); hole = max(hole, (1. - ss(.35, 1.0, q)) * up_ ** 1.5); bulge += .15 * a * math.exp(-1.5 * (q - 1.5) ** 2) * up_; dk += a * (1. - ss(.15, 1.1, q)) * (.04 + .96 * up_)
            else:
                knot = max(knot, math.exp(-1.2 * q2)); bulge += a * (.9 * math.exp(-1.6 * (q - .9) ** 2) - .5 * math.exp(-4 * q2))
    uw = u + flow / (TAU * R0); uw -= math.floor(uw)
    # --- broad lobes, clefts, toes
    aw = uw * 360. + low * (3.0 * gn(u, 40, z / .6, 5) + 5.0 * gn(u, 11, z / 1.3, 83)); aw = aw % 360.
    k = 0
    while k < 4 and z > FORMZ[k + 1]: k += 1
    fz = min(1., max(0., (z - FORMZ[k]) / (FORMZ[k + 1] - FORMZ[k]))); ia = int(aw) % 360; fa = aw - math.floor(aw); ib = (ia + 1) % 360
    form = (FORM[k, ia] * (1. - fa) + FORM[k, ib] * fa) * (1. - fz) + (FORM[k + 1, ia] * (1. - fa) + FORM[k + 1, ib] * fa) * fz
    fs = (FORMS[k, ia] * (1. - fa) + FORMS[k, ib] * fa) * (1. - fz) + (FORMS[k + 1, ia] * (1. - fa) + FORMS[k + 1, ib] * fa) * fz; form = fs + (form - fs) * d3
    r = R * (1. + (form - 1.) * ss(.10, .75, kr))
    r += R * ss(8., 17., z) * ss(.3, .8, kr) * (.050 * gn(u, 3, z / 8.5, 80) + .030 * gn(u, 5, z / 3.1, 81) + .014 * gn(u, 9, z / 1.4, 82))
    t12 = ss(3., 13., zl)
    li, lx, lw = lobe(aw, UP); a = (.10 * math.exp(-max(z, 0.) / 18.) + .055) * kr
    r += a * ((1. - abs(lx) ** 2.4) ** .6 - .74)
    j = li if lx < 0 else (li + 1) % len(UP); d = abs((1. - abs(lx)) * lw * .5 * TAU / 360. * R + (.10 * gn(u, 5, z / .9, 64) + .05 * gn(u, 5, z / .33, 65)) * (1. if lx < 0 else -1.))
    dep = (UP[j, 1] + (UP[j, 2] - UP[j, 1]) * t12) * (1. - .6 * ss(14., 34., z)) * (.75 + .5 * gn(u, 9, z / 1.7, 6)); w = UP[j, 3] * (1. + .5 * gn(u, 9, z / .8, 7))
    wk = max(kr, .2); cl = .72 * math.exp(-(d / (w * .34 * wk)) ** 1.3) * ss(-.55, .15, gn(u, 7, z / 1.3, 66)) + .28 * math.exp(-(d / (w * 1.7 * wk)) ** 1.6); cleft = max(dep, 0.) * kr * cl; cleft *= 1. - .85 * fist; clc = cleft * ss(.25, .7, cl)
    toe = ss(.12, .75, kr); zt = max(zl, -.4)
    li, lx, lw = lobe(aw, TOE); shp = (1. - abs(lx) ** 2.3) ** .62
    a = (.20 * math.exp(-max(zt, 0.) / 1.5) + .07 * math.exp(-max(zt, 0.) / 5.)) * toe
    r += a * (shp - .72) * d3
    # the toe itself: round on top, bulging, tucked in at the ground
    hh = 1.15 + .5 * TOE[li, 1] + .35 * gn(u, 20, z / 5., 8)
    s = zt / hh; prof = 0.
    if s < 1.: prof = (1. - max(s, 0.) ** 1.5) ** 1.15 * (1. - .13 * math.exp(-max(zt + .05, 0.) / .12))
    r += (TOE[li, 1] * toe * shp * prof - .16 * toe * max(0., 1. - max(zt, 0.) / 1.2)) * d3 * (1. - .5 * calm)
    if calm > 0.: r += calm * toe * (.36 * math.exp(-max(zt, 0.) / .55) + .16 * math.exp(-max(zt, 0.) / .16)) * (1. + .40 * gn(u, 8, z / 4., 110) + .22 * gn(u, 21, z / 2.5, 111))      # the ring runs out into the soil
    j = li if lx < 0 else (li + 1) % len(TOE); d = (1. - abs(lx)) * lw * .5 * TAU / 360. * R
    g = TOE[j, 3] * toe * d3 * (1. - .4 * calm) * (1. - ss(.35, 1., max(zt, 0.) / TOE[j, 2])); wg = (.045 + .11 * (1. - ss(0., .8, zt))) * (2.1 if TOE[j, 3] > .95 else 1.)
    gap = g * math.exp(-(d / wg) ** 1.3) * (1. - .85 * fist * ss(.55, .95, zl))
    r += bulge * grown * (.6 + .4 * kr)
    # --- bark
    rib = RIB[int(azd)] + (RIB[min(int(azd) + 1, 360)] - RIB[int(azd)]) * (azd - int(azd))
    front = keep * math.exp(-(((azd - 208.) / 46.) ** 2) ** 2) * ss(4.2, 1.2, zl) * ss(.3, .8, kr); plain = max(.16 * front, .10 * fist * ss(.3, .8, kr))      # a little smoother over the foot, but furrowed down to the soil
    rib *= (1. - plain); rib += .30 * keep * low * (1. - rib) + .25 * fist
    rib = max(.15, rib * (1. + .55 * gn(u, 11, z / 5.5, 9))) * (1. + .15 * ss(12., 25., z)) * (1. - .45 * ss(33., 47., z))
    lowz = keep * ss(2.6, 1., zl) * ss(.3, .8, kr); h = 0.; cav = 0.; vis = ss(118., 140., azd) * ss(222., 200., azd)              # the visitors' side: sharp plates between dark furrows, as on the photograph of 2021
    cc = TAU * R; mid = ss(.085, .030, res); mid2 = ss(.13, .05, res)
    # ragged rims: every border below wanders by this much
    rgl = gn(uw, 160, z / .30, 10); zw = z + .10 * rgl + .06 * gn(uw, 90, z / .13, 60); rg1 = (.6 * gn(uw, 270, zw / .15, 19) + .6 * gn(uw, 640, zw / .061, 61)) * (.35 + 1.1 * abs(rgl)); rg2 = gn(uw, 1500, zw / .027, 20)
    # ridges: long flat-topped cells that split and join, with narrow furrows between them
    e, c0, px, py = vor(uw + .0010 * rgl, 82, z / 4.4 + .10 * rgl, 11)
    W = cc / 82; wt = ss(.03, .10, W); D = min(.62 * W, .20) * wt
    m = .12 + .88 * ss(-.30, .45, gn(uw, 34, z / 1.9, 12)); m += (1. - m) * .55 * lowz; em = max(0., (e + .055 * rg1 + .030 * rg2 + .02 * rgl)) * W
    pr = 1. - .62 * math.exp(-(em / (.017 + .016 * m)) ** 1.15) - .38 * max(0., 1. - em / (.45 * W)) ** 2.2
    f = D * m * rib * (1. - pr); h -= f - .22 * D * m * rib; cav += f
    ridge = pr
    # the layers of the bark show on the walls of the furrows
    v = cav / .017 + .9 * rgl + .8 * rg1; v -= math.floor(v); h += .0065 * ss(.006, .03, cav) * wt * (ss(0., .22, v) - v)
    # each ridge stands a little higher or lower than its neighbours and is not flat across
    h += .030 * wt * rib * (((c0 >> 8) & 255) / 255. - .5) * ss(0., .05, em)
    e, c1, px1, py1 = vor(uw + .0009 * rgl, 205, z / 1.7 + .10 * rgl, 14)
    W = cc / 205; wt = ss(.025, .07, W) * mid; D = min(.50 * W, .044 + .020 * vis + .022 * lowz) * wt
    m = ss(-.05 + .05 * vis, .65 - .27 * vis, gn(uw, 70, z / .9, 15) + .30 * vis * gn(u, 14, z / 1.9, 112)); m += (1. - m) * lowz * (.45 + .45 * ss(-.3, .3, gn(uw, 60, z / .6, 113))); em = max(0., (e + .05 * rg1 + .03 * rg2)) * W
    pr = 1. - .75 * math.exp(-(em / (.014 + .003 * vis)) ** 1.35) - .25 * max(0., 1. - em / (.5 * W)) ** 2.
    f = D * m * (.45 + .55 * rib) * (1. - pr); h -= f - .2 * D * m; cav += f * 1.2
    h += .010 * wt * (((c1 >> 8) & 255) / 255. - .5)
    # broken cracks: thin black slits, open in places only
    e, c2, px2, py2 = vor(uw + .0013 * rgl, 96, z / 2.4, 17)
    W = cc / 96; m = ss(.10, .60, gn(uw, 60, z / .95, 18)) * ss(.05, .16, W) * mid2 * (.12 + .88 * ss(-.15 - .25 * vis, .45 - .20 * vis, gn(u, 8, z / 4.5, 84) + .4 * gn(u, 21, z / 1.7, 85))) * (1. - .85 * ss(.016, .042, res)); m += (1. - m) * lowz * .55 * ss(-.05, .35, gn(uw, 50, z / .5, 114)) * mid2
    wc = .005 + (.011 + .006 * vis) * m + .35 * max(0., res - .012); f = (.085 + .030 * vis) * m * math.exp(-(max(0., e + .05 * rg1 + .03 * rg2 + .02 * rgl) * W / wc) ** 1.5); h -= f; cav += f * 1.3; crack = f / .085 * (1. - .6 * ss(.016, .042, res))
    # plates and strips that come off: every cell lies a little higher or lower, tilted, with a ragged rim
    rag = .00085 * rg1 + .00042 * rg2
    thick = ss(.10, 1.6, R) * mid
    e, c3, px3, py3 = vor(uw + rag, 200, z / .52 + .10 * rg1 + .05 * rg2, 22)
    q = (c3 & 1023) / 1023.; q2 = ((c3 >> 10) & 1023) / 1023.; q3 = ((c3 >> 20) & 1023) / 1023.
    off = (-1. if q < .24 else (.75 if q > .74 else .3 * (q - .5)))
    pl = (.017 + .007 * vis) * thick * (1. - .65 * plain) * (off + (q2 - .5) * 1.5 * py3 + .6 * (q3 - .5) * px3); h += pl
    fresh = 1. if q < .24 else 0.
    e, c4, px4, py4 = vor(uw + rag * .6, 520, z / .19 + .12 * rg1 + .07 * rg2, 24)
    p1 = (c4 & 1023) / 1023.; p2 = ((c4 >> 10) & 1023) / 1023.; p3 = ((c4 >> 20) & 1023) / 1023.
    fine = ss(.022, .010, res)
    h += (.0075 + .003 * vis) * thick * fine * (1. - .5 * plain) * ((-1. if p1 < .27 else .7 * p1) + (p2 - .5) * 1.5 * py4)
    # folds across the grain, each ridge on its own; strongest low down where the trunk carries the weight
    sh = .30 * (c0 & 1023) / 1023.; fo = (.18 + .95 * math.exp(-max(zl - 2.8, 0.) / 1.6) + .14 * ss(.25, .8, gn(u, 12, z / 1.6, 62))) * ss(.3, .9, kr) * (1. - .65 * calm * ss(4., 2., zl))
    x1 = gn(uw, 22, (z + sh * .4) / .30 + .9 * gn(u, 34, z / .7, 25), 26); x2 = gn(uw, 52, (z + sh) / .10 + .8 * gn(uw, 90, z / .3, 63), 27)
    fd = .042 * (x1 - .6 * abs(x1)) + .017 * (x2 - .4 * abs(x2)) * (.4 + .6 * ridge)
    fold = fo * fd * (1. - .60 * fist); h += fold; h += plain * (.011 * gn(u, 120, z / .19, 100) + .005 * gn(u, 320, z / .07, 101))
    lump = gn(uw, 30, z / .75, 28); h += .018 * lump * ss(.2, .8, kr)
    # pits
    p = gn(uw, 300, z / .10, 29); pit = ss(.60, .95, p) * ss(.2, .8, kr); h -= .018 * pit; cav += .02 * pit
    # fibre
    fb = gn(uw, 1500, z / .15, 30) * .65 + gn(uw, 760, z / .24, 31) * .65
    h += .0034 * fine * thick * (1. - .8 * plain) * fb
    # --- dead top: bare splintered wood
    dtop = deadtop * ss(69., 74.5, z + 2.2 * gn(u, 9, z / 2.5, 32))
    streak = 0.
    if lip > .01:
        for k in range(len(BARE)):
            dz = ((zl if BARE[k, 1] < 1. else z) - BARE[k, 1]) / BARE[k, 3]
            if abs(dz) > 1.3: continue
            dx = azd - BARE[k, 0]; dx = (dx - 360. * round(dx / 360.)) * TAU / 360. * R / BARE[k, 2]
            if abs(dx) > 1.6: continue
            q = math.sqrt(dx * dx + dz * dz * (1. + .5 * dz * dz)) + .28 * rgl + .16 * gn(u, 60, z / .5, 74)
            w = (1. - ss(.72, 1.02, q)) * lip; streak = max(streak, w); r += .05 * lip * math.exp(-((q - 1.15) / .16) ** 2) - w * BARE[k, 4] * (1. + .5 * gn(uw, 60, z / 1.6, 75)); h *= 1. - .8 * w; h += w * (.030 * gn(uw, 120, z / 1.3, 76) - .03 * abs(gn(uw, 210, z / 2.2, 77))); cav = cav * (1. - w) + w * .08 * ss(.1, .7, -gn(uw, 120, z / 1.3, 76))
    if dtop > 0. or z > 30.:
        streak = max(streak, .50 * dtop)
    if dtop > 0.:
        sp = gn(uw, 18, z / 5.0, 33); sp2 = gn(uw, 44, z / 1.9, 34); q = u * 11. + .5 * gn(u, 9, z / 3., 86); iq = math.floor(q); jag = 1. - abs(2. * (q - iq) - 1.)
        zs = 73.6 + 5.2 * rn(int(iq) % 11, 5, 87) * jag ** 1.5 + 1.3 * jag; shell = 1. - ss(-.12, .12, z - zs)
        rc = max(.60 * R, .15) * (1. + .34 * gn(u, 3, z / 1.7, 88) + .20 * sp2); rs = max(R * (.92 + .16 * sp - .10 * abs(sp2)), rc); hd2 = rc + (rs - rc) * shell
        r += (hd2 - r) * dtop; h *= 1. - .85 * dtop; cav = cav * (1. - dtop) + dtop * (.05 * ss(.1, .7, -sp2) + .05 * (1. - shell) * ss(.5, -.1, z - zs)); cleft *= 1. - dtop
    hf = (r - cleft - gap - dk * grown + h)
    cav += .35 * clc + .5 * gap + dk * grown
    # --- the hollow
    char = 0.; pale = 0.; inside = 0.; gloss = 0.; lat = 0.; uwall = 0.
    if hw > .001:
        ow, od, shf = hollow(zl, hw, hd)
        if ow > .004:
            wob = .055 * gn(u, 30, z / 1.1, 35) + .010 * gn(u, 90, z / .45, 36)
            x = (azd - film_HOL); x = x - 360. * round(x / 360.); x = x * TAU / 360. * max(R, .3) - shf + wob * min(1., ow * 2.)
            hwid = ow * .5; ex = abs(x) - hwid                                     # metres outside the edge
            if ex < 0.:
                t = -ex / hwid                                                     # 0 at the edge, 1 in the middle
                wall = 1. - (1. - min(1., t / .34)) ** 3.2
                lw2 = .10 + (.10 if x > 0. else .05) * lip * min(1., ow * 1.5); rough = .85 if x > 0. else .22; edge = hf - (h * rough + fold * (1. - rough)) * lip - .62 * lw2 + .10 * lip * math.exp(-2.25)
                back = edge * (1. - wall) + (r - R * .02 - od) * wall
                uh = u + math.copysign(od * wall, x) / (TAU * R); uwall = uh - u
                zq = z + .16 * gn(uh, 34, z / .7, 37) + .05 * gn(uh, 90, z / .3, 70); rip = .008 * gn(uh, 60, zq / .42, 38) + .004 * gn(uh, 160, zq / .16, 39) + .020 * gn(uh, 150, z / 1.5, 89) + .055 * gn(uh, 20, z / .8, 41) + .030 * gn(uh, 60, z / 1.1, 71)
                ec, k0, k1, k2 = vor(uh + .0016 * rgl, 420, z / .16 + .25 * rgl, 72); rip += -.016 * math.exp(-(ec / .10) ** 1.3) * ss(-.3, .4, gn(uh, 40, z / .6, 73)) - .05 * max(0., gn(uh, 40, z / 2.2, 43)) + .006 * fb * fine + .010 * rg1
                back += rip * wall * min(1., od)
                back += .16 * od * math.exp(-((x + .28 * hwid) / (.30 * hwid)) ** 2) * wall * ss(6.5, 2., zl)       # the broad rounded rib of old wood in the back
                hf = back; inside = wall; lat = math.copysign(.17 * od * wall * (1. - ss(.25, .75, t)), x)          # wider inside than at the mouth: the lips hang over
                if x > 0.:                                                     # the pale wood goes round the edge before the char begins
                    pz = lip * ss(.3, 1.1, zl) * ss(5.6, 3.9, zl); w = wall + .08 * gn(u, 60, z / .5, 44) + .008 * rg1; pale = max(pale, pz * (1. - ss(.10, .24, w))); char = max(char, ss(.01, .09, wall) * (1. - pz) + pz * ss(.10, .28, w))
                else: char = max(char, ss(.01, .09, wall))
                cav *= 1. - wall
                gloss = wall
                if x < 0. and lip > .01:                                       # the far lip: grey weathered wood instead of char (seen from the south)
                    w = lip * (1. - ss(.12, .34, t + .10 * gn(uh, 50, z / .8, 90))) * ss(2.2, 4.5, zl + .6 * gn(u, 30, z / .7, 91)); streak = max(streak, .15 * w); char *= 1. - .22 * w; gloss *= 1. - w; cav = max(cav, .07 * w * ss(.0, .5, gn(uh, 150, z / 1.5, 89)))
            else:
                # lips: new bark rolled over the edge, round and smoother
                lw2 = .10 + (.10 if x > 0. else .05) * lip * min(1., ow * 1.5); s = ex / lw2; rough = .85 if x > 0. else .22
                if s < 1.6:
                    roll = math.sqrt(max(0., 1. - (1. - min(1., s)) ** 2.)); smooth = (1. - ss(.35, 1.5, s)) * lip
                    hf += -.62 * lw2 * (1. - roll) + .10 * lip * math.exp(-((s - .75) / .5) ** 2) - (h * rough + fold * (1. - rough)) * smooth
                    cav *= 1. - .8 * smooth
                    if x > 0.: pale = max(pale, lip * (1. - ss(.45, .85, s * (1.75 - .60 * ss(3.2, 1., zl)) + .28 * gn(u, 60, z / .5, 44) + .04 * rg1)) * ss(.3, 1.1, zl) * ss(5.6, 3.9, zl))
                    char = max(char, (1. - ss(.0, .55, s + .5 * gn(u, 50, z / .35, 45))) * (1. - pale) * (1. - .45 * lip))
    # --- char near the ground and in the furrows
    n1 = gn(u, 16, z / 1.3, 46); n2 = gn(uw, 60, z / .5, 47); n3 = gn(uw, 240, z / .12, 48)
    reach = burn * (2.6 + 2.2 * gn(u, 5, .5, 49))
    cb = ss(0., .40, burn) * ss(.15, .9, (1. - zl / max(reach, .05)) + .55 * n1 + .3 * n2) if burn > .001 else 0.
    chf = ss(.02, .10, cav + .02 * n3) * burn * ss(9., 3., zl)
    char = max(char, max(.85 * cb, .8 * chf) * (1. - pale))
    # --- colour (linear)
    cavn = ss(.008, .090, cav + .008 * n3)
    st = (1. - .8 * plain) * (.55 * fb + .45 * gn(uw, 2600, z / .3, 50)); bl = gn(u, 40, z / .45, 51); b2 = gn(uw, 90, z / .16, 52); b3 = gn(u, 9, z / 3.2, 53)
    b4 = gn(uw, 170, zw / .115, 67); b5 = gn(uw, 380, zw / .055, 68)
    wea = ss(-.15, .95, .45 * b3 + .40 * bl + .35 * (ridge - .6) + .30 * n2 + .25 * b4 + 5. * h + .45 * ss(22., 58., z) + .5 * gn(uw, 15, z / 9., 92)) * (1. - .75 * cavn) * (1. - .55 * fresh)
    cr = .212; cg = .083; cb_ = .039                                      # cinnamon
    a = wea * .80; cr += (.305 - cr) * a; cg += (.152 - cg) * a; cb_ += (.088 - cb_) * a      # weathered, greyer
    a = fresh * .6 * (1. - cavn); cr += (.215 - cr) * a; cg += (.074 - cg) * a; cb_ += (.036 - cb_) * a   # fresh red under a lost strip
    a = .46 * ss(33., 47., z + 5. * gn(u, 7, z / 6., 95)) * ss(-.55, .35, gn(uw, 30, z / 5., 96) + .5 * b2) * (1. - .7 * cavn); cr += (.365 - cr) * a; cg += (.210 - cg) * a; cb_ += (.145 - cb_) * a      # high up: pale, pinkish, smoother (photograph from the south-west)
    a = plain * (.55 + .35 * n2 + .25 * b4 + .60 * gn(u, 150, z / .15, 102) + .35 * gn(u, 30, z / .7, 103)) * (1. - cavn) * (.38 + .62 * ss(2.4, .7, zl)); a = min(1., max(0., a)) * .4; cr += (.300 - cr) * a; cg += (.150 - cg) * a; cb_ += (.090 - cb_) * a
    a = .94 * cavn; cr += (.054 - cr) * a; cg += (.0225 - cg) * a; cb_ += (.0125 - cb_) * a         # furrow
    a = ss(.30, .85, crack) * .68; cr *= 1. - a; cg *= 1. - a; cb_ *= 1. - a
    br = (1. + .12 * st) * (1. + .15 * b4 + .13 * b5) * (1. - .30 * ss(.10, .75, gn(uw, 60, zw / .24, 69) + .4 * b4)) * (1. + .20 * (p2 - .5) * 2. * fine) * (1. + .15 * (q2 - .5) * 2.) * (1. + .16 * b2) * (1. + .14 * x1 * fo) * (1. + .20 * gn(uw, 23, z / 7., 93) + .13 * gn(uw, 52, z / 4., 94))
    wet = math.exp(-max(zl, 0.) / 1.1) * .25; br *= (1. - wet) * (1. - .22 * fist)
    br *= 1. - .35 * ss(.25, .8, -bl - .3 * n2) * (1. - wea)
    br = max(.3, br); cr *= br; cg *= br; cb_ *= br
    a = (hole * grown) * .92; cr += (.010 - cr) * a; cg += (.007 - cg) * a; cb_ += (.006 - cb_) * a
    a = knot * .45 * grown; cr += (.07 - cr) * a; cg += (.035 - cg) * a; cb_ += (.024 - cb_) * a
    al = ss(.25, .8, gn(u, 13, z / 1.6, 54) + .4 * n2) * .16 * ss(0., .6, kr); cr += (.105 - cr) * al; cg += (.100 - cg) * al; cb_ += (.050 - cb_) * al        # thin green film
    g1 = 1. + .3 * st + .15 * n3
    a = pale; cr += (.40 * g1 - cr) * a; cg += (.30 * g1 - cg) * a; cb_ += (.205 * g1 - cb_) * a
    a = streak; g1 *= 1. - .75 * cavn; cr += (.195 * g1 - cr) * a; cg += (.138 * g1 - cg) * a; cb_ += (.088 * g1 - cb_) * a
    chc = .021 + .010 * max(0., st) + .022 * ss(-.1, .9, n1 + .5 * n2 + .4 * bl) * inside - .010 * n3 * inside
    chc *= 1. - .45 * inside                                             # one-shot version: the sun shines into the hollow and it has to stay black as in the photographs
    a = min(1., char) * .96; cr += (chc * 1.18 - cr) * a; cg += (chc * .98 - cg) * a; cb_ += (chc * .86 - cb_) * a
    C[i, 0] = cr; C[i, 1] = cg; C[i, 2] = cb_; C[i, 3] = 1. - plain * (1. - inside)
    X[i, 0] = min(1., char); X[i, 1] = gloss * .25; X[i, 2] = max(pale, streak); X[i, 3] = cavn
    # --- place
    a2 = az + lat / max(hf, .2); hf = max(hf, .003)
    P[i, 0] = math.sin(a2) * hf; P[i, 1] = math.cos(a2) * hf; P[i, 2] = z
    UV[i, 0] = (uw + uwall) * TAU * R0; UV[i, 1] = z


film_HOL = film.HOLLOW_AZ


@njit(parallel=True, cache=True)
def run(T, Z, RZ, KR, age, G, RS, hw, hd, lip, burn, deadtop, P, C, X, UV):
    nc = len(T); nr = len(Z); ng = len(G)
    for j in prange(nr):
        z = Z[j]; R = RZ[j]; res = RS[j]
        for i in range(nc):
            az = T[i]; g = az / TAU; g = (g - math.floor(g)) * ng; k = int(g); gz = G[k % ng] + (G[(k + 1) % ng] - G[k % ng]) * (g - k)
            if hw > .001:                                                       # pull the columns towards the edges of the hollow
                ow, od, shf = hollow(z - gz, hw, hd)
                if ow > .004:
                    x = az - film_HOL * TAU / 360.; x = (x - TAU * round(x / TAU)) * max(R, .3) - shf; am = .74 * min(1., ow / .35); dx = 0.
                    for sgn in (-1., 1.):
                        d = x - sgn * ow * .5; dx -= d * am * math.exp(-(d / (.10 + .13 * min(1., ow))) ** 2)
                    az += dx / max(R, .3)
            point(az, z, R, KR[j], age, gz, res, hw, hd, lip, burn, deadtop, P, C, X, UV, j * nc + i)


@njit(parallel=True, cache=True)
def run_at(A, Z, RZ, KR, age, G, RS, hw, hd, lip, burn, deadtop, P, C, X, UV):
    ng = len(G)
    for i in prange(len(A)):
        g = A[i] / TAU; g = (g - math.floor(g)) * ng; k = int(g); gz = G[k % ng] + (G[(k + 1) % ng] - G[k % ng]) * (g - k)
        point(A[i], Z[i], RZ[i], KR[i], age, gz, RS[i], hw, hd, lip, burn, deadtop, P, C, X, UV, i)


FIRES = np.array([(699.6, .42), (802., .55), (905., .66), (1005., .78), (1130., .90), (1297., 1.0)])      # year, how far the hollow has burned after it


def state(year):
    """hollow and char at a year: width 0..1, depth 0..1, how far the lips have grown, char on the outside 0..1, dead top 0..1"""
    ez = lambda a, b, x: float(np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)))
    # each fire eats deeper; spread over some decades because the film runs through about four years per picture there
    hw = 0.; prev = 0.
    for i, (y, a) in enumerate(FIRES): hw += (a - prev) * (ez(699.5930, 699.6190, year) if i == 0 else ez(y + .05, y + 60., year)); prev = a          # the wound of 699 burns open while the film stands still in that summer (13.95 to 15.45 s)
    hd = hw; lip = ez(760., 1700., year)
    # the outside: the fire of 699 climbs while the film stands still in that summer; the later ones pass as low tide lines and fade
    burn = 0.
    for i, (y, a) in enumerate(FIRES):
        up = ez(699.583, 699.609, year) if i == 0 else ez(y - 6., y + 10., year); burn = max(burn, (1.9 if i == 0 else 1.25) * up * (.22 + .78 * math.exp(-max(year - y, 0.) / 130.)))
    if year > 1300.: burn = max(burn * (1. - ez(1300., 1850., year)), .28 - .20 * ez(1400., 1850., year))
    dead = float(np.clip((year - 1290.) / 40., 0, 1))
    return hw, hd, lip, burn, dead


def rows(z0, z1, fine_to, step, coarse):
    """heights: step up to fine_to, then growing towards coarse"""
    z = [z0]
    while z[-1] < z1:
        d = step if z[-1] < fine_to else min(coarse, step + (z[-1] - fine_to) * .012); z.append(z[-1] + d)
    z[-1] = z1; return np.array(z)


def columns(look_az, step, r=3.6, back=.09, wide=1.62, floor=.46):
    """angles (radians, closed ring without the last point): step in metres where the camera looks, coarser at the back. look_az None = the same all around"""
    a = np.linspace(0, 360, 7201)[:-1]
    if look_az is None: w = np.ones_like(a)
    else:
        d = np.radians((a - look_az + 180) % 360 - 180); w = np.where(np.abs(d) < wide, np.maximum(np.cos(d), floor), back)
        k = np.exp(-np.linspace(-3, 3, 121) ** 2); w = np.convolve(np.r_[w[-60:], w, w[:60]], k / k.sum(), "valid")
    c = np.r_[0, np.cumsum(w)]; per = c[-1] * (a[1] - a[0]); n = int(math.radians(per) * r / step)
    return np.radians(np.interp(np.arange(n) / n * c[-1], c, np.r_[a, 360.]))


def net(cam, tip, lens=30., width=2560, tris=1.5e6, R=3.6, fine=1.3):
    """columns, rows and mesh size per row for a camera at cam (x, y, z): about `fine` pixels between points, never more than `tris` triangles"""
    az = math.atan2(cam[0], cam[1]); D = max(math.hypot(cam[0], cam[1]), R + .25); px = 36. / (lens * width) * fine
    a = np.linspace(0, TAU, 3601); d = np.abs((a - az + math.pi) % TAU - math.pi); dist = np.sqrt(D * D + R * R - 2 * D * R * np.cos(d)); lim = math.acos(min(R / D, .999)) + .16
    face = np.clip((D * np.cos(d) - R) / dist, 0, 1); w = np.where(d < lim, np.maximum(face, .40), .06) / dist
    z = np.linspace(-1.6, tip, 4001); dz = np.sqrt((D - R) ** 2 + (z - cam[2]) ** 2); wz = np.maximum((D - R) / dz, .35) / dz
    f = math.sqrt(max(1., np.trapezoid(w, a) * R / px * np.trapezoid(wz, z) / px * 2 / tris)); px *= f
    c = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2 * np.diff(a))] * R / px; n = max(int(c[-1]), 60); T = np.interp(np.arange(n) / n * c[-1], c, a)
    c = np.r_[0, np.cumsum((wz[1:] + wz[:-1]) / 2 * np.diff(z))] / px; m = max(int(c[-1]), 40); Z = np.interp(np.linspace(0, c[-1], m), c, z); return T, Z, np.maximum(px * np.interp(Z, z, dz), .002)


def ground_ring(year=film.TODAY):
    """height of the ground around the trunk, one value per degree, where the bark or the toe there meets it (from the lead's ground.py)"""
    az = np.arange(360.); k = max(float(film.radius(0., film.age(year))) / 4.95, .02); m = np.r_[(TOE[:, 0] + np.r_[TOE[1:, 0], TOE[0, 0] + 360]) / 2]; reach = np.interp(az, np.r_[m - 360, m, m + 360], np.tile(TOE[:, 1], 3)); q = np.array([kept(float(a), float(year)) for a in az]); reach = reach * q + .30 * (1 - q); r = (4.35 + .85 * reach) * k
    try:
        import ground
        return np.asarray(ground.height(np.sin(np.radians(az)) * r, np.cos(np.radians(az)) * r), float)
    except Exception as e:
        print("trunk: no ground.py yet, using a plain slope", e); return .16 * r * np.cos(np.radians(az - 40.))


def surface(year, T, Z, res, ground=None, threads=8, force=None, at=False):
    """points, colours, masks, pattern coordinates for all (row, column) pairs"""
    numba.set_num_threads(min(threads, numba.get_num_threads()))
    age = film.age(year); R1 = max(float(film.radius(0., age)) / 4.95, .004); w = .20 * R1; Zs = np.where(Z < 8. * w, w * np.logaddexp(0., np.minimum(Z / w, 30.)), Z)       # the flare runs out round below the zero height, it does not stop with an edge
    RZ = np.maximum(film.radius(Zs, age), .0015); RZ = RZ + .10 * np.clip(-Z, 0., 1.) * R1; KR = RZ / np.maximum(film.radius(Zs, film.AGE_TODAY), .0015)
    n = len(Z) if at else len(T) * len(Z); P = np.empty((n, 3), np.float32); C = np.empty((n, 4), np.float32); X = np.empty((n, 4), np.float32); UV = np.empty((n, 2), np.float32)
    G = ground_ring(year) if ground is None else ground
    s = state(year) if force is None else force
    (run_at if at else run)(T, Z, RZ, KR, age, G, np.broadcast_to(np.asarray(res, float), Z.shape).copy(), *[float(v) for v in s], P, C, X, UV)
    return P, C, X, UV


def foot(year=film.TODAY):
    """where the trunk ends on the ground: distance from the axis in metres, one value per compass degree. For litter, plants and people that must not stand inside it."""
    A = np.radians(np.arange(0, 360, .5)); G = ground_ring(year); g = np.interp(np.arange(0, 360, .5), np.arange(361), np.r_[G, G[:1]]); r = np.zeros(720)
    for d in (.0, .05, .12, .2, .3): P, *_ = surface(year, A, g + d, .02, G, at=True); r = np.maximum(r, np.hypot(P[:, 0], P[:, 1]))
    return np.maximum(r[::2], np.roll(r, -1)[::2])


if __name__ == "__main__":
    import time
    t = time.time(); T = columns(150., .02); Z = rows(-1., 12., 12., .02, .1); P, C, X, UV = surface(2021.7, T, Z, .02); print("first", time.time() - t, P.shape)
    t = time.time(); P, C, X, UV = surface(2021.7, T, Z, .02); print("second", time.time() - t, P.min(0), P.max(0), np.isfinite(P).all(), np.isfinite(C).all(), C.min(), C.max())
    surface(2021.7, T[:50], np.linspace(1, 8, 50), .012, at=True)          # compiled and kept for the loose strips as well
    r = foot(2021.7); print("foot of the tree, metres from the axis every 30 degrees:", r[::30].round(2))
