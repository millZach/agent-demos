"""Other faces of the same head: where every point of the accepted skin goes when her lips let go, when she wonders, grins, blinks. No Blender in here.

HOW. The pursed face (shape.py) stays what it is. For another face there is a second distance field (`sdf_b`): the same skull, other flesh, with its landmarks in E (lips long, thin and back against the teeth, cheeks up and round ...).
A point travels in three steps: (1) `lead` takes it along with landmarks (edges of the red, corners of the mouth, wings of the nose, cheeks), one set for everything above the line between the lips and one for everything below, so that the lips can part;
(2) `settle` lays it on the new skin, the fine relief stays on it; (3) the lids slide on the eyeball (`lids_to`). Nothing here makes a new mesh, so skin stays the same skin.
Everything in the symmetric space of shape.py, head units; x > 0 is her right.
  bash girl/py.sh girl/faces.py            -> out/girl/faces.npz (offsets in metres for every point of head.npz, and for brows, lashes, down)"""
import math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape
if os.path.getmtime(shape.__file__) > os.path.getmtime(__file__): os.utime(__file__)      # numba keeps compiled code as long as this file is unchanged
import numpy as np
from numba import njit, prange
from scipy.interpolate import RBFInterpolator
import paint, place, face_time as moments
from shape import base, cone, smin, smax, ell, seg, g1, ss, ear, lids, fold, EX, KE, LZ, LY, LID_R, XI, XO, MID, RIM, NA, NB, NR, NO, NN, SL, SR
ROOT = os.environ.get("PLANCK", ".")

# ---------------------------------------------------------------- the landmarks of a mouth that is not pursed
NAMES = "X dX zc dz zU pU zL pL hU hL yU yL yk bU bL back pit apple ax az wx wz fold fw light under chin bulge tub deep jaw seal held".split()
GRIN = dict(X=19.2, dX=-.7, zc=-46.9, dz=-.6,         # corners of the mouth: distance from the middle, height (higher than the middle of the upper lip); her left one a little further out and higher
            zU=-50.9, pU=1.9, zL=-56.7, pL=2.3,       # lower edge of the upper lip and upper edge of the lower lip in the middle, how they run to the corner
            hU=4.1, hL=5.3,                           # how much of the red shows
            yU=17.7, yL=17.0, yk=.0265,               # how far forward the lips stand, how they run back round the teeth
            bU=3.5, bL=4.2,                           # how thick they are
            back=1.9, pit=2.6,                        # the skin round the mouth goes back; behind each corner lies a small dent
            apple=5.6, ax=33.0, az=-26.8, wx=12.6, wz=11.0,      # the cheeks lifted into two round apples
            fold=.85, fw=3.8, light=1.7, under=.55, chin=.50, bulge=.9, tub=.75, deep=5.4, jaw=.3, seal=0., held=1.)                       # seal: 1 = the lips lie on each other; held: 1 = every formula exactly as in the grin that has been accepted (2026-12-23, 18:20): do not touch
SOFT = dict(GRIN, held=0., X=14.8, dX=-.2, zc=-54.6, dz=-.2, zU=-54.0, pU=2.2, zL=-55.2, pL=2.4, hU=5.6, hL=6.5, yU=21.4, yL=19.9, yk=.021, bU=4.6, bL=4.9, back=.2, pit=.7, apple=.3, fold=.15, light=1.0, under=.50, chin=.6, bulge=.1, tub=.75, deep=6.0, jaw=.9)      # just let go: she holds her breath, the lips soft and nearly closed (1 mm)
SHY = dict(GRIN, held=0., X=17.4, dX=-.5, zc=-49.9, dz=-.5, zU=-52.9, pU=1.9, zL=-53.7, pL=2.3, hU=4.7, hL=5.6, yU=19.6, yL=18.6, yk=.0235, bU=4.1, bL=4.5, back=1.0, pit=1.9, apple=2.7, fold=.50, light=1.4, under=.60, chin=.55, bulge=.9, tub=.40, deep=5.8, jaw=.0, seal=1.)      # the grin on its way: lips closed, corners up
SMILE = dict(GRIN, held=0., X=18.5, dX=-.7, zc=-48.9, dz=-.6, zU=-51.5, pU=1.9, zL=-55.3, pL=2.4, hU=4.5, hL=5.5, yU=18.6, yL=17.8, yk=.0225, bU=3.8, bL=4.3, back=1.4, pit=2.2, apple=3.5, fold=.80, light=1.8, under=.60, chin=.55, bulge=1.1, tub=.65, deep=5.6, jaw=.0)      # what stays of it: the lips a little open, a line of teeth
WAYS = dict(soft=(.50, .0), shy=(.76, .60), grin=(1., 1.), smile=(.90, .75))      # how much of the way of the landmarks round the mouth: sideways, upwards
vec = lambda q: np.array([float(q[k]) for k in NAMES])


@njit(cache=True)
def lips(ax, sd, E):
    """at |x|: corner (distance, height), share of the way there, and four heights: lower edge of the upper lip, upper edge of the lower lip, upper and lower edge of the red"""
    X = E[0] + E[1] * sd; zc = E[2] + E[3] * sd; q = min(ax / X, 1.0); w = min(1.0, E[8] / 4.0)
    iu = E[4] + (zc - E[4]) * q ** E[5] - E[28] * g1(ax, 3.4); il = zc - (zc - E[6]) * max(1 - q ** E[7], 0.0) ** .66; il += E[31] * (iu + .30 - il)
    ou = iu + .8 + (E[8] - .8) * max(1 - q ** 2.6, 0.0) ** .7 + (.75 * g1(ax - 4.4, 2.5) - .60 * g1(ax, 2.1)) * w + E[28] * g1(ax, 3.4) * .5; ol = il - .9 - (E[9] - .9) * max(1 - q ** 2.4, 0.0) ** .7
    return X, zc, q, iu, il, ou, ol


@njit(cache=True)
def crest(ax, X, E, up):
    a = min(ax, X if E[32] > .5 else X + 5.0); return (E[10] if up else E[11]) - E[12] * a * a - 1.9 * ss(X - 5.0, X + 1.0, ax)                # towards the corner the lips sink in


@njit(inline="always", cache=True)
def opens(y, z):
    """how much a place goes down with the jaw"""
    return ss(-50.0, -66.0, z) * ss(-84.0, -30.0, y) * ss(-116.0, -97.0, z)


@njit(cache=True)
def sdf_b(x, y, z, T, E):
    """shape.sdf with another mouth and other cheeks; neck, ears, bones, nose and eyes are copied from there"""
    ax = abs(x); down = E[30] * opens(y, z); d = base(x, y + .35 * down, z + down, T)
    if z < 5:
        n = cone(x, y, z, NA[0], NA[1], NA[2], NR[0], NB[0], NB[1], NB[2], NR[1]); n = max(n, z + 22)
        for k in (-1, 1):
            n = smin(n, cone(x, y, z, 50. * k, -82, -42, 7, NO[0] + 11 * k, NO[1], NO[2], 6.5), 14.0)
            S = SR if k > 0 else SL; n = smin(n, cone(x, y, z, NN[0] + 8 * k, NN[1], NN[2], 21, S[0], S[1], S[2], 20), 46.0)
        n = smin(n, cone(x, y, z, 0, -33, -100, 9, NO[0], NO[1] - 3, NO[2] + 4, 8), 16.0); d = smin(d, n, 17.0)
    if ax > 44 and y < -34 and y > -122 and -58 < z < 46:
        d = smin(d, ear(ax, y, z, .93), 3.5)
    if y > -95 and ax > 25 and -90 < z < 85:
        d += 4.6 * math.exp(-((ax - 63) / 10) ** 2 - ((y + 25) / 23) ** 2 - ((z - 27) / 16) ** 2)
        d -= 1.7 * math.exp(-((ax - 61) / 9) ** 2 - ((y + 24) / 17) ** 2 - ((z + 9) / 9) ** 2)
        d += .7 * math.exp(-((ax - 61) / 9) ** 2 - ((y + 24) / 16) ** 2 - ((z + 27) / 7) ** 2)
        d -= 2.5 * math.exp(-((ax - 57) / 12) ** 2 - ((y + 20) / 20) ** 2 - ((z + 40) / 15) ** 2)
        d += .9 * math.exp(-((ax - 52) / 9) ** 2 - ((y + 46) / 15) ** 2 - ((z + 67) / 9) ** 2)
    if not (y > -20 and z < 100 and z > -105):
        return d
    side = math.tanh(x / 9); X, zc, q, iu, il, ou, ol = lips(ax, side, E)
    # ---- the soft forms of this face
    d += E[15] * math.exp(-(ax / 21.0) ** 2 - ((z - LZ) / 11.0) ** 2) * ss(-6, 8, y)                               # nothing pushes the lips forward any more
    d += E[16] * math.exp(-((ax - X - 1.6) / 5.0) ** 2 - ((z - zc) / 4.8) ** 2) * ss(-20, -4, y)                    # the corners go back
    a = E[17] * (1 - .06 * side); d -= a * math.exp(-((ax - E[18]) / E[20]) ** 2 - ((z - E[19] + .8 * side) / E[21]) ** 2) * ss(-20, 0, y)      # cheeks up, round
    d -= E[24] * math.exp(-((ax - 32) / 13) ** 2 - ((z + 23) / 9) ** 2) * ss(-20, 2, y)
    d -= E[27] * math.exp(-((ax - X - 9.0) / 5.0) ** 2 - ((z - zc + 5.0) / 9.0) ** 2) * ss(-20, 0, y)               # the flesh that has been pushed aside lies beside the corner
    a = 1e3                                                                                                       # the fold from the wing of the nose round the corner of the mouth: soft
    for p0, p1, p2, p3 in ((15.4, -31.5, 19.8, -36.5), (19.8, -36.5, X + 3.6, zc + 4.5), (X + 3.6, zc + 4.5, X + 5.4, zc - 3.5)): a = smin(a, seg(ax, 0., z, p0, 0., p1, p2, 0., p3)[0], 2.0)
    k = ss(-30.0, -36.0, z) * ss(zc - 6.5, zc + 1.0, z); d += E[22] * g1(a, E[23]) * k * ss(-20, 0, y);
    d += E[25] * g1(ax, 15.0) * g1(y - 13, 12.0) * (g1(z - (ol - 4.2 if ax < X else LZ - 14.0), 3.6) if E[32] > .5 else (1 - .85 * ss(.45 * X, X + 2.0, ax)) * g1(z - ol + 4.4, 4.2))                     # under the lower lip
    d -= E[26] * math.exp(-(ax / 11) ** 2 - ((z + 78 + down) / 7) ** 2) * ss(-2, 8, y)
    # ---- bones, as in shape.py
    d -= .85 * math.exp(-((ax - 23) / 14) ** 2 - ((z - 57) / 14) ** 2) * ss(-20, 0, y); d += .45 * math.exp(-(ax / 8) ** 2 - ((z - 50) / 20) ** 2) * ss(-10, 8, y)
    d -= (.95 + .10 * side) * g1(seg(ax, y, z, 13, 22.0, 18.5, 38, 13, 22.0)[0], 6.6); d += .55 * math.exp(-(ax / 6.5) ** 2 - ((z - 12) / 5.5) ** 2) * ss(4, 14, y)
    d -= 1.05 * math.exp(-((ax - 47) / 10) ** 2 - ((z + 15.5) / 7.5) ** 2) * ss(-20, 0, y); d -= 1.55 * math.exp(-((ax - 49.0) / 7.5) ** 2 - ((z - 11.5) / 8.5) ** 2) * ss(-16, 1, y)
    d += .55 * g1(seg(ax, y, z, 15.5, 11.5, -8, 28, 12, -15.5)[0], 4.4); d -= .35 * g1(ax - 10, 8.0) * g1(z - 17, 7.0) * g1(y - 20, 12.0)
    # ---- nose
    n = cone(ax, y, z, 0, 11.4, 6, 4.1, 0, 21.9, -20.5, 5.0); n = smin(n, cone(ax, y, z, 3.4, 7.6, -3, 4.4, 6.0, 13.0, -24.5, 5.9), 6.5); n = smin(n, ell(math.sqrt(ax * ax + 2.4) - 1.5, y - 24.9, z + 28.0, 6.9, 7.6, 6.3), 9.0)
    wide = .55 * min(1.0, E[17] / 4.0); c, s = math.cos(.36), math.sin(.36); u, v = ax - 10.1 - wide, y - 16.9; u, v = u * c + v * s, -u * s + v * c; n = smin(n, ell(u, v, z + 31.0 + .12 * v, 4.7, 8.0, 5.8), 6.0)      # the wings go apart a little when she grins
    n = smin(n, cone(ax, y, z, 0, 27.0, -32.6, 3.0, 0, 18.4, -36.8, 3.3), 4.0); n = smin(n, cone(ax, y, z, 11.4 + wide, 12.4, -35.4, 2.0, 7.8, 17.2, -37.2, 1.4), 2.5); d = smin(d, n, 3.6 + 6.2 * ss(-33, -14, z))
    d += .55 * g1(seg(ax, y, z, 15.0 + wide, 14.2, -28.0, 15.4 + wide, 12.6, -34.5)[0], 1.8); d += .40 * g1(seg(ax, y, z, 11.6 + wide, 19.6, -25.4, 7.8, 25.6, -26.4)[0], 2.6)
    c, s = math.cos(.42), math.sin(.42); u, v = ax - 6.2 - .5 * wide, y - 20.2; u, v = u * c + v * s, -u * s + v * c; d = smax(d, -ell(u + .10 * (z + 36.5), v - 1.3, z + 35.0, 2.6, 4.5, 4.0), 2.0); d = smax(d, -ell(ax - 4.4, y - 18.6, z + 30.0, 2.2, 3.8, 4.4), 1.8)
    f0 = g1(y - 19, 9.0) * ss(ou - 1.0, ou + 2.5, z) * (1 - ss(-39.5, -35.5, z)); d += (.42 * g1(ax, 2.6) - .26 * g1(ax - 4.9, 2.5)) * f0                                  # philtrum: flatter, the lip is stretched
    # ---- lips: two long thin rolls that run back round the teeth, the opening between them, room behind
    if ax < X + 12 and abs(z - LZ) < 30 and y > -30:
        over = max(ax - X, 0.0); sl = 1 / math.sqrt(1 + (2 * E[12] * min(ax, X if E[32] > .5 else X + 5.0)) ** 2)
        for up in (True, False):
            yl = crest(ax, X, E, up); b = (E[13] if up else E[14]) * (1 - .45 * q * q); hi, lo = (ou, iu) if up else (il, ol); hw = .5 * (hi - lo) + .5; zm = .5 * (hi + lo) + (.10 if up else -.10) * hw
            r = ell(over, (y - yl + b) * sl, z - zm, 2.0, b, hw); d = smin(d, r, (4.4 if up else 4.0) + 2.2 * q * q)
            t = abs(z - (hi if up else lo)); d -= (.20 if up else .10) * (1 - q * q) * g1(t - .15, .8) * g1(y - yl + 2, 5.0)                                                 # the pale rim along the red
        d -= .40 * g1(ax, 3.2) * g1(z - iu - 1.6, 1.8) * g1(y - E[10] + 2, 5.0); d += .30 * g1(ax, 2.2) * g1(z - il + 2.6, 2.4) * g1(y - E[11] + 2, 5.0)
        o = max(max(z - iu, il - z), ax - X); d = smax(d, -o, 1.7)
        yl = crest(ax, X, E, z > .5 * (iu + il)); o = max(max(y - yl + E[29], abs(z - .5 * (iu + il)) - (13.0 if E[32] > .5 else 8.5)), max(ax - X - 2.5, -26.0 - y)); d = smax(d, -o, 1.2)
    # ---- eyes, as in shape.py
    if -20 < z < 28 and 5 < ax < 60:
        d += .9 * math.exp(-((ax - EX - (XI + .6) * KE) / 4.2) ** 2 - ((z + 1.5) / 6.0) ** 2) * ss(1, 7, y); d /= KE; y, z = y / KE, z / KE; X = (ax - EX) / KE; bx = X + 31.5; r = math.sqrt(X * X + y * y + z * z); zu, zl, u = lids(EX + X); q = min(1.0, max(0.0, u))
        e0 = ss(0, .16, u) * (1 - ss(.80, 1.0, u)); sh = r - LID_R - (.62 * g1(z - zl + 2.7, 2.1) - .12 * g1(z - zl, .8)) * e0 - .10 * g1(z - zu - .7, .9); d -= 1.25 * g1(seg(bx, y, z, 23, 11.5, 14.5, 45, 6.0, 12.5)[0], 4.6)
        if z > -6:
            zf, far, g, Xc = fold(X); yf = math.sqrt(max(LID_R ** 2 - Xc * Xc - zf * zf, 1.0)); m = (LID_R + .85 + .60 * ss(-7, 9, X) - 3.0) / LID_R; cy, cz = yf * m - 1.02 * far, zf + 2.75 - .52 * far
            s1 = max(Xc, 0.0) * m / yf * (1 - g) + 1.02 * g; s2 = .43 * ss(0, 8, X) * (1 - g) + .52 * g; slant = 1 / math.sqrt(1 + s1 * s1 + s2 * s2); rp = 3.0 * ss(-.20, .16, u) - .34 * far - .07 * far * far - 7.0 * (1 - ss(-.40, -.02, u)); d = smin(d, math.sqrt((y - cy) ** 2 + (z - cz) ** 2) * slant - rp, 5.0) if rp > -9.0 else d
        d = smin(d, sh, 4.0 - 3.25 * ss(-2.5, 1.5, z)); d = smin(d, ell(X - XI - .4, y - 4.4, z - MID, 4.6, 4.2, 4.6), 3.5)
        e1 = ss(.02, .16, u) * (1 - ss(.88, 1.0, u)); o = max(z - zu, zl - RIM * e1 * max(0.0, smin(r - 12.12, 1.7, .6)) - z); ins = max(o, max(-u, u - 1) * 30.0); ins = max(ins, -1.0 - y); d = smax(d, -ins, .42); d = smax(d, 12.12 - r, .40); d += .30 * g1(seg(bx, y, z, 21, 12.4, -10.8, 42, 8.0, -11.2)[0], 1.9); d *= KE
    return d


@njit(parallel=True, cache=True)
def at_b(P, T, E):
    o = np.empty(len(P))
    for i in prange(len(P)): o[i] = sdf_b(P[i, 0], P[i, 1], P[i, 2], T, E)
    return o


@njit(parallel=True, cache=True)
def at_a(P, T):
    o = np.empty(len(P))
    for i in prange(len(P)): o[i] = shape.sdf(P[i, 0], P[i, 1], P[i, 2], T)
    return o


def grad(fn, P, e=.05): return np.stack([(fn(P + np.eye(3)[i] * e) - fn(P - np.eye(3)[i] * e)) / (2 * e) for i in range(3)], 1)


def front(fn, x, z, top=44., deep=70.):
    """how far forward the skin stands at (x, z)"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); x, z = x.ravel(), z.ravel(); y = np.full(len(x), top); on = np.ones(len(x), bool)
    for _ in range(400):
        d = fn(np.stack([x, y, z], 1)); on &= (d > .004) & (y > top - deep); y = np.where(on, y - np.maximum(.45 * d, .006), y)
        if not on.any(): break
    return y


# ---------------------------------------------------------------- where the landmarks go
TIP = 9.1                                              # here the opening between the pursed lips really ends in the mesh (measured)


def slit(ax):
    """the line between the pursed lips (shape.sdf)"""
    k = np.clip((np.asarray(ax, float) - 1.5) / 10.0, 0, 1); return LZ - .15 - .9 * k * k + .30 * np.sin(3.0 * k)


def red_a(ax):
    """upper and lower edge of the red of the pursed lips"""
    u = np.clip(np.asarray(ax, float) / 11.4, 0, 1); k = (1 - u ** 1.72) ** (1 / 1.72); return LZ + (6.5 + .9 * paint.g(ax - 4.0, 2.2) - .8 * paint.g(ax, 2.0)) * k, LZ - 7.7 * k


# places of the face that go along: |x|, z -> |x|, z in the grin. (`much` scales the way for smaller faces)
WAY = """
0 -41 : 0 -40.4 ; 6 -40 : 6.4 -39.2 ; 12 -40.5 : 13.6 -38.4
14.6 -31 : 15.2 -30.6 ; 9 -36.6 : 9.3 -36.5 ; 0 -36.8 : 0 -36.8 ; 0 -28 : 0 -28.2 ; 10 -26 : 10.2 -25.8 ; 0 -14 : 0 -14 ; 9 -12 : 9 -12 ; 0 2 : 0 2 ; 8 4 : 8 4
18 -37 : 20.2 -34.8 ; 17.5 -44 : 23.2 -39.9 ; 24 -41 : 28.4 -36.5 ; 22 -51 : 29.6 -46.6 ; 30 -47 : 34.8 -42.8 ; 38 -46 : 40.8 -42.6 ; 47 -45 : 48.2 -43.0
22 -29 : 22.8 -25.8 ; 30 -34 : 31.6 -28.6 ; 39 -34 : 40.4 -29.4 ; 48 -32 : 48.6 -29.4 ; 30 -24 : 30.8 -20.3 ; 40 -23 : 40.8 -19.8 ; 20 -20 : 20.2 -18.4 ; 50 -20 : 50.2 -18.8
28 -17 : 28.2 -14.6 ; 38 -15.5 : 38.4 -13.4 ; 18 -14 : 18.0 -13.2
0 -70.5 : 0 -70.2 ; 9 -70 : 10.4 -69.6 ; 17 -60 : 23.2 -57.2 ; 26 -57 : 31.8 -53.2 ; 18 -68 : 21.0 -66.6 ; 30 -65 : 32.6 -62.8 ; 40 -58 : 41.2 -56.0 ; 0 -78 : 0 -78.2 ; 12 -78 : 12.6 -77.8 ; 24 -76 : 24.6 -75.4 ; 0 -87 : 0 -87.0 ; 14 -87 : 14 -86.8
"""
STILL = """
0 14 ; 14 14 ; 28 15 ; 42 13 ; 52 4 ; 28 34 ; 0 34 ; 50 30 ; 28 60 ; 0 70
58 -10 ; 58 -28 ; 56 -46 ; 51 -62 ; 40 -74 ; 28 -83 ; 12 -90.5
"""
FAR = np.array([[0, -70, 114.], [0, -160, 20], [70, -80, 40], [70, -80, -20], [62, -60, -50], [50, -60, -80], [30, -40, -110], [0, -20, -118], [0, -60, -150], [40, -80, -150], [0, -149, -30]])


def marks(fa, fb, E, much=(1., 1.)):
    """pairs of places (pursed, new) for the upper and the lower half. fa, fb: the two distance fields"""
    W = np.array([[float(q) for q in p.replace(":", " ").split()] for l in WAY.strip().splitlines() for p in l.split(";") if p.strip()]); K = np.array([[float(q) for q in p.split()] for l in STILL.strip().splitlines() for p in l.split(";") if p.strip()]); both, sets = [], ([], [])
    for s in (1, -1):
        way = np.r_[W, np.c_[K, K]].copy(); way[:, 2:] = way[:, :2] + (way[:, 2:] - way[:, :2]) * much * (1 - .05 * s); way[:, 3] -= E[30] * paint.ss(-50., -66., way[:, 1]) * (way[:, 0] < 46); a = np.c_[way[:, 0] * s, front(fa, way[:, 0] * s, way[:, 1]), way[:, 1]]; b = np.c_[way[:, 2] * s, front(fb, way[:, 2] * s, way[:, 3]), way[:, 3]]; k = np.ones(len(way), bool)
        if s < 0: k = way[:, 0] > 0
        both.append(np.stack([a, b], 1)[k]); f = FAR if s > 0 else FAR[FAR[:, 0] > 0]; f = f * [s, 1, 1]; both.append(np.stack([f, f], 1)); sd = lambda x: np.tanh(x * s / 9)
        X = E[0] + E[1] * s; u = np.array([0., .14, .28, .42, .56, .70, .84, .95]); u = u if s > 0 else u[1:]; xa = TIP * u; xb = X * u ** 1.03
        L = np.array([lips(q, sd(q), E) for q in xb]); iu, il, ou, ol = L[:, 3], L[:, 4], L[:, 5], L[:, 6]; m_ = .5 * (iu + il); iu, il = np.maximum(iu, m_ + .04), np.minimum(il, m_ - .04); mid = slit(xa); au, al = red_a(xa); hole = np.sqrt(np.clip(1 - (xa / 3.4) ** 2, 0, 1)); gap = .30 + .46 * (1 - np.clip((xa - 1.5) / 10, 0, 1) ** 2); gu, gl = np.maximum(LZ + 1.45 * hole, mid + gap), np.minimum(LZ - 1.95 * hole, mid - gap)
        for up in (0, 1):
            ia, oa, ib, ob = (gl, al, il, ol) if up else (gu, au, iu, ou); g = -1 if up else 1; yc = np.array([crest(q, X, E, not up) for q in xb])
            for h in (1.0, 1.35, .55, .22) if E[32] else (1.0, .55, .22):                                                                # across the red: outer edge, middle, near the wet line
                za, zb = ia + h * (oa - ia), ib + h * (ob - ib); a = np.c_[xa * s, front(fa, xa * s, za), za]; b = np.c_[xb * s, front(fb, xb * s, zb), zb]; (both if h > .9 else sets[up]).append(np.stack([a, b], 1))      # what lies outside the red belongs to both halves: beside the corners they must agree
            for da, db in ((.7, .5), (1.7, 1.25), (3.0, 2.3), (4.8, 3.9)):                              # the skin next to the red: pursed it stands steeply, in the grin it lies flat
                k = (1 - .75 * u ** 2); za, zb = oa + g * da * k, ob + g * db * k; a = np.c_[xa * s, front(fa, xa * s, za), za]; b = np.c_[xb * s, front(fb, xb * s, zb), zb]; both.append(np.stack([a, b], 1)[u < .8] if E[32] else np.stack([a, b], 1))
            for ya, yb, ha, hb in ((24.6, 4.0, .3, .5), (19.0, 6.4, 1.5, 3.0)): sets[up].append(np.stack([np.c_[xa * s, np.full(len(xa), ya) - 1.6 * u ** 2, ia + g * ha], np.c_[xb * s, yc - yb, ib + g * hb]], 1))      # the inner side of the lips
            sets[up].append(np.stack([np.array([[4. * s, 13., -53.6 + g * 7.6], [10. * s, 10., -53.6 + g * 5.]]), np.array([[7. * s, -6., -52.6 + g * 12.5], [18. * s, -8., -52.6 + g * 10.]])], 1))
        for xa_, xb_, k in ((TIP + .15, X + .15, 0.), (10.3, X + .8, 0.), (11.5, X + 1.6, 0.), (13.2, X + 2.8, 0.), (15.5, X + 4.4, 0.), (10.3, X + .8, 1.), (10.3, X + .8, -1.)):      # beyond the end of the opening the lips lie on each other: a short line, no star of creases
            za = float(slit(xa_)) if not k else float(red_a(xa_)[0 if k > 0 else 1]); zb = E[2] + E[3] * s + .75 * k - .10 * (xb_ - X); a = np.c_[xa_ * s, front(fa, xa_ * s, za), za]; b = np.c_[xb_ * s, front(fb, xb_ * s, zb), zb]; both.append(np.stack([a, b], 1))
        both.append(np.array([[[14.2 * s, 13., -53.6], [(X + 3.) * s, -6., -52.]], [[6. * s, 2.6, -53.6], [9. * s, -26., -52.]]]))
    both = np.concatenate(both); return [np.concatenate([both] + q) for q in sets]


def thin(M, gap=.35):
    """no two landmarks in the same place"""
    keep = []
    for i in range(len(M)):
        if all(np.linalg.norm(M[i, 0] - M[j, 0]) > gap for j in keep): keep.append(i)
    return M[keep]


def lead(S, M):
    out = []
    for m in M: m = thin(m); out.append(RBFInterpolator(m[:, 0], m[:, 1] - m[:, 0], kernel="thin_plate_spline", smoothing=.02, degree=1)(S))
    ax = np.abs(S[:, 0]); w = .04 + 2.2 * paint.ss(TIP - .1, 11.5, ax) + 7.0 * paint.ss(11.0, 27.0, ax); h = (.5 + .5 * np.tanh((S[:, 2] - slit(ax)) / w))[:, None]; return out[0] * h + out[1] * (1 - h)


def inner(S):
    """0 on the skin and the red, 1 deep between and behind the lips"""
    ax, y, z = np.abs(S[:, 0]), S[:, 1], S[:, 2]; r, o, e, yl, c = paint._mouth(ax, z).T; b = 4.8 - 1.5 * c * c; room = np.sqrt((ax / 15.6) ** 2 + ((y - (LY - 17.6)) / 11.9) ** 2 + ((z - LZ - .4) / 9.3) ** 2) < 1; chan = ((np.abs(z - slit(ax)) < 1.3) & (ax < 12)) | (r < o + 1.0)
    return np.where(room & (y < yl - b), 1., np.where(chan, paint.ss(yl - b + .8, yl - b - 2.2, y), 0.))


def wet(S, C):
    """colours of the inner side of the lips and cheeks: dark red, darker further back (in the accepted still nobody can see in there, in the grin one can)"""
    w = paint.ss(.3, .9, inner(S))[:, None]; k = paint.ss(22., 11., S[:, 1])[:, None]; return C * (1 - w) + (np.array([.46, .155, .130]) * (1 - k) + np.array([.15, .042, .036]) * k) * w


def pursed(S):
    """the part of paint.relief that only a pursed mouth has: rays round the lips and a bent fold at each corner. In every other face the skin there is smooth again"""
    ax, y, z = np.abs(S[:, 0]), S[:, 1], S[:, 2]; r, o, e, yl, c = paint._mouth(ax, z).T; ph = np.arctan2(z - LZ, S[:, 0]); t = (r - o) / np.maximum(e - o, .5); near = (ax < 26) & (np.abs(z - LZ) < 22) & (y > 6); d = np.zeros(len(S)); R = np.random.default_rng(8); [R.uniform(size=21) for _ in range(3)]
    k = 13; A = (np.arange(k) + R.uniform(-.38, .38, k)) * 2 * np.pi / k - np.pi; H = R.uniform(.3, 1., k)
    for a, h in zip(A, H): q = (ph - a + np.pi) % (2 * np.pi) - np.pi; d += near * -.07 * h * (np.sin(a) > .4) * np.exp(-(q / .085) ** 2) * paint.ss(1.0, 1.25, t) * paint.ss(1.8, 1.3, t)
    q = np.hypot(ax - 8.0, z - LZ + .9) - 7.2 + .4 * paint.noise(S * .25, 17); a_ = np.arctan2(z - LZ + .9, ax - 8.0); return d - .085 * near * np.exp(-(q / 1.0) ** 2) * paint.ss(.95, .30, np.abs(a_ + .15))


def squeezed(Q, P, A):
    """how much shorter the way to the neighbours has become (1 = as before), a little evened out"""
    C = A.tocoo(); a = np.linalg.norm(Q[C.row] - Q[C.col], axis=1); b = np.linalg.norm(P[C.row] - P[C.col], axis=1); n = np.maximum(np.bincount(C.row, a, len(Q)), 1e-9); q = np.minimum(np.bincount(C.row, b, len(Q)) / n, 1.); q = np.where(n > 1e-6, q, 1.); return smooth(q[:, None], A, np.ones(len(Q)), 6, .6)[:, 0]


def around(S):
    """the skin round the red of the lips, 0 on the red and far away: here the way is evened out, so that no line of skin is piled up beside the corner"""
    ax, y, z = np.abs(S[:, 0]), S[:, 1], S[:, 2]; r, o, e, yl, c = paint._mouth(ax, z).T; t = (r - o) / np.maximum(e - o, .5); return paint.ss(1.02, 1.30, t) * paint.ss(19., 12., np.hypot(np.maximum(ax - 9., 0), z - LZ + .5)) * paint.ss(-40.5, -44., z) * (y > 2)


def settle(P, lev, w, fb, steps=12):
    for i in range(steps): d = fb(P) - lev; G = grad(fb, P); P = P - (np.clip(d / np.maximum((G ** 2).sum(1), .25), -1.2, 1.2) * w)[:, None] * G
    return P


def smooth(D, A, w, n=6, k=.5):
    s = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    for _ in range(n): D = D + k * w[:, None] * (A @ D / s - D)
    return D


def face(S, f, E, much=(1., 1.), say=print):
    """S: the points at rest (symmetric space). Returns where they stand in the face E"""
    T = shape.tab(); fa, fb = lambda P: at_a(np.ascontiguousarray(P), T), lambda P: at_b(np.ascontiguousarray(P), T, E); t0 = time.time(); near = (S[:, 1] > -58) & (S[:, 2] > -112) & (S[:, 2] < 40); out = S.copy(); idx = np.flatnonzero(near); M = marks(fa, fb, E, much); Q = S[idx]; lev = fa(Q); lev = np.where(inner(Q) < .5, np.clip(lev - pursed(Q), -.45, .45), lev); D = lead(Q, M)
    D *= (paint.ss(-58, -30, Q[:, 1]) * paint.ss(-112, -96, Q[:, 2]) * paint.ss(16, 2, Q[:, 2]))[:, None]; xe, ye, ze, rr, *_ = paint.eye(Q); eye_ = paint.ss(20.5, 15.0, rr) * (ye > -6); D *= (1 - eye_)[:, None]; inn = inner(Q); w = (1 - inn) * (1 - eye_) * paint.ss(-50, -30, Q[:, 1]) * paint.ss(-108, -96, Q[:, 2]) * paint.ss(12, 4, Q[:, 2])
    new = np.full(len(S), -1); new[idx] = np.arange(len(idx)); g = new[f]; g = g[(g >= 0).all(1)]; A = shape.neighbours(len(idx), g); say(f"  lead {time.time() - t0:.1f} s"); ring = around(Q) * (1 - inn); lev = lev - ring * smooth(lev[:, None], A, (ring > 0) * 1., 40, .7)[:, 0]      # round the mouth only pores and small creases come along, not the broad steps of the pursed skin
    P = settle(Q + D, lev, w, fb); D2 = smooth(P - Q, A, w * paint.ss(.0, 1., 1 - inn), 8, .5); D2 = smooth(D2, A, ring * w, 110, .7)
    if not E[32]: lev = lev * np.clip(1.25 * squeezed(Q, Q + D2, A), 0, 1)                                      # where the skin is squeezed its creases get shallower, not steeper
    P = settle(Q + D2, lev, w, fb, 6); sd = np.sign(Q[:, 0]); mid = np.stack([(E[0] + E[1] * sd) * sd, P[:, 1], E[2] + E[3] * sd], 1); c = np.exp(-(np.linalg.norm(P - mid, axis=1) / 1.5) ** 2) * (1 - eye_)      # the corners: the ends of the line between the lips are ragged in the mesh, here they are drawn smooth
    for it in range(3):
        n0, n1 = shape.normals(Q, g), shape.normals(P, g); bad = (((n0 * n1).sum(1) < .1) & (inn < .5) & (np.linalg.norm(P - Q, axis=1) > .3)).astype(float)
        for _ in range(7): bad = np.maximum(bad, .86 * np.asarray((A.multiply(bad[None, :])).max(1).todense()).ravel())
        P0 = P; P = smooth(P, A, np.clip(np.maximum(c, bad * (1 - eye_)), 0, 1), 14, .6); G = grad(fb, P); G /= np.maximum(np.linalg.norm(G, axis=1), .1)[:, None]; P = P - (((P - P0) * G).sum(1) * c * (1 - inn))[:, None] * G; P = settle(P, lev, w, fb, 3)
    out[idx] = P; say(f"  settled {time.time() - t0:.1f} s, off the new skin (95 %, most): {np.percentile(np.abs(fb(P) - lev)[w > .9], [95, 100]).round(3)}"); return out


# ---------------------------------------------------------------- the lids
def dome(P, side, at):
    """how far the cornea stands out of the ball (radius 12) in the direction of P (measures of the eye, x away from the nose), when the eye looks at `at`"""
    from inside import LIMB, CORNEA
    g_ = np.stack([look_dir(k, at) for k in (1, -1)])[np.where(side > 0, 0, 1)]; c = np.clip((P * g_).sum(1) / np.maximum(np.linalg.norm(P, axis=1), 1e-6), -1, 1); y0 = np.sqrt(144. - LIMB ** 2) - np.sqrt(CORNEA ** 2 - LIMB ** 2) + .12; s2 = 1 - c * c; r = y0 * c + np.sqrt(np.maximum(CORNEA ** 2 - y0 * y0 * s2, 0)); r = np.where(c > .5, r, 0); k = .5; h = np.maximum(k - np.abs(r - 12.), 0) / k; return np.maximum(r, 12.) + h * h * k * .25 - 12.


def look_dir(s, at):
    """where the eye of side s looks, in the measures of the eye (x away from the nose, y forward, z up), when her eyes rest on the place `at` (room metres)"""
    c = shape.to_world([[EX * s, 0, 0]])[0]; p = place.back(np.array([at], float))[0]; d = p - c; d = d * [s, 1, 1]; return d / np.linalg.norm(d)


GAZE_GRIN, GAZE_BLINK = tuple(moments.look(23.9)), tuple(moments.look(moments.BLINK + .11))      # the bubble when she grins and when she blinks


def over(y, z, y1, z1, X, S, on, least=.12, at=GAZE_GRIN):
    """how far a point of a lid that has slid from (X, y, z) to (X, y1, z1) must go outwards there, so that it stays at least `least` above the eye, bulge of the cornea included"""
    s = np.sign(S[:, 0]); a, b = dome(np.stack([X, y, z], 1), s, at), dome(np.stack([X, y1, z1], 1), s, at); r = np.sqrt(X ** 2 + y1 ** 2 + z1 ** 2); k = np.where(on, 12 + b + np.maximum(r - 12 - a, least) - r, 0) * paint.ss(17., 13.8, r) * paint.ss(11.4, 12.05, r) / np.maximum(r, 1); return np.stack([X * k, y1 * k, z1 * k], 1)


def between(dz, a, b, z, zu, zl, flesh):
    """what lies in the opening goes with the upper lid (a) or the lower one (b) by its place between them; otherwise the two halves of the inner corner would fold over each other"""
    if not flesh: return dz
    q = np.clip((z - zl) / np.maximum(zu - zl, .2), 0, 1); return np.where((z < zu) & (z > zl), a * q + b * (1 - q), dz)


def lids_to(S, up=0., low=0., bag=0., flesh=False):
    """how far every point goes when the middle of the upper lid slides up by `up` and that of the lower lid by `low` (measures of the eye); bag: the small cushion under the eye that a smile pushes up. Every point keeps its distance from the middle of the eyeball. flesh: the small red flesh in the inner corner, between the lids, is squeezed evenly (for the skin; tear line, lashes and edges go with their lid)"""
    x, y, z, rr, zu, zl, u, zf, v = paint.eye(S); X = x - EX; q = np.clip(u, 0, 1); pu, pl = 1 - np.abs(2 * q ** .78 - 1) ** 2.4, 1 - np.abs(2 * q ** 1.0 - 1) ** 2.4; on = (y > -4) & (np.abs(X) < 22) & (rr < 27); h, k = z - zu, zl - z; top = h > -.5 * np.maximum(zu - zl, .2)
    wu = np.interp(h, [0, .5, 1.6, 3.35, 5.5, 8.0, 11.5], [1, .99, .86, .52, .22, .07, 0]); wl = np.interp(k, [0, .8, 3.0, 6.0, 10., 15.], [1, .98, .80, .46, .16, 0]); fade = paint.ss(26., 19., rr); dz = between(np.where(top, up * pu * wu, low * pl * wl), up * pu, low * pl, z, zu, zl, flesh) * fade * on * paint.ss(-.5, 2.0, y); z1 = z + dz; R2 = rr ** 2 - X ** 2      # only in front of the middle of the ball
    y1 = np.where(on & (dz != 0), np.sqrt(np.maximum(R2 - z1 ** 2, 0)) * np.where(y < 0, -1, 1), y); o = over(y, z, y1, z1, X, S, on & (np.abs(dz) > 1e-6)); D = np.stack([o[:, 0] * np.sign(S[:, 0]), y1 - y + o[:, 1], dz + o[:, 2]], 1) * KE
    if bag:
        wide = np.exp(-(np.abs(X + .8) / 9.6) ** 3.0) * on * fade; n = np.stack([X * np.sign(S[:, 0]), y, z], 1) / np.maximum(rr, 1)[:, None]; out = bag * wide * (np.exp(-((k - 3.4) / 2.2) ** 2) - .26 * np.exp(-((k - 7.6) / 2.3) ** 2)) * (k > -1.5) * paint.ss(12.6, 13.2, rr)
        for a, z0, h_ in ((-.42, 3.2, .07), (-.10, .5, .11), (.24, -2.4, .10), (.52, -5.0, .06)): w = z - z0 + a * (X - 13.0) + .25 * np.sin(X * 1.1 + z0); out -= h_ * bag * np.exp(-(w / .70) ** 2) * paint.ss(12.4, 15.0, X) * paint.ss(23., 17., X) * (y > -14)          # small creases at the outer corner
        D = D + n * out[:, None]
    return D


def brow_up(S, inside=0., outside=0.):
    """the skin of the brows and the forehead slides up over the bone"""
    ax, y, z = np.abs(S[:, 0]), S[:, 1], S[:, 2]; a = inside + (outside - inside) * paint.ss(10., 42., ax); w = paint.ss(5.5, 17., z) * paint.ss(66., 26., z) * paint.ss(-34, -10, y); T = shape.tab(); P = S.copy(); m = w > 1e-4; Q = S[m].copy(); lev = at_a(Q, T); Q[:, 2] += (a * w)[m]; Q[:, 0] += (.28 * a * w)[m] * np.sign(Q[:, 0]) * paint.ss(3., 12., np.abs(Q[:, 0])); fa = lambda P: at_a(np.ascontiguousarray(P), T); P[m] = settle(Q, lev, np.ones(m.sum()), fa, 5); return P - S


def turned(a, b, X):
    """turns the vectors X (n, k, 3) by the smallest turn that brings the direction a to b"""
    v = np.cross(a, b); c = (a * b).sum(1); k = 1 / np.maximum(1 + c, .2); return X * c[:, None, None] + np.cross(v[:, None], X) + v[:, None] * ((X @ v[:, :, None]) * k[:, None, None])


def ride(H, v, v2, f):
    """small hairs ride on the skin and turn with it. H (n, points, 3); v, v2: the skin before and after (head units). Returns the hairs after"""
    from scipy.spatial import cKDTree
    d, i = cKDTree(v).query(H[:, 0], 6); w = 1 / np.maximum(d, .02) ** 2; w = (w / w.sum(1)[:, None])[..., None]; n0, n1 = shape.normals(v, f), shape.normals(v2, f); a, b = ((n[i] * w).sum(1) for n in (n0, n1)); a, b = (q / np.linalg.norm(q, axis=1)[:, None] for q in (a, b)); return H[:, :1] + ((v2 - v)[i] * w).sum(1)[:, None] + turned(a, b, H - H[:, :1])


def lash_to(H, **k):
    """lashes turn with the edge of their lid round the middle of the eyeball. H (n, points, 3) symmetric space"""
    R = H[:, 0]; D = lids_to(R, **dict(k, bag=0.)); a = np.arctan2(R[:, 2] + D[:, 2], R[:, 1] + D[:, 1]) - np.arctan2(R[:, 2], R[:, 1]); c, s = np.cos(a)[:, None], np.sin(a)[:, None]; return np.stack([H[..., 0], H[..., 1] * c - H[..., 2] * s, H[..., 1] * s + H[..., 2] * c], -1)


# ---------------------------------------------------------------- a fast look without Blender
@njit(cache=True)
def raster(V, F, C, N, W, H, Z, I, L):
    for q in range(len(F)):
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, b, c = F[q, tri[0]], F[q, tri[1]], F[q, tri[2]]; x0, y0, x1, y1, x2, y2 = V[a, 0], V[a, 1], V[b, 0], V[b, 1], V[c, 0], V[c, 1]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(D) < 1e-12: continue
            for j in range(max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1) + 1):
                for i in range(max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1) + 1):
                    px, py = i + .5, j + .5; u = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / D; v = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / D
                    if u < -1e-6 or v < -1e-6 or u + v > 1 + 1e-6: continue
                    w = 1 - u - v; z = w * V[a, 2] + u * V[b, 2] + v * V[c, 2]
                    if z < Z[j, i]:
                        Z[j, i] = z; nx, ny, nz = (w * N[a, k] + u * N[b, k] + v * N[c, k] for k in range(3)) if False else (w * N[a, 0] + u * N[b, 0] + v * N[c, 0], w * N[a, 1] + u * N[b, 1] + v * N[c, 1], w * N[a, 2] + u * N[b, 2] + v * N[c, 2]); s = max(0.0, nx * L[0] + ny * L[1] + nz * L[2]) * .9 + .10 * max(0., nx * L[3] + ny * L[4] + nz * L[5]) + .05
                        for k in range(3): I[j, i, k] = s * (w * C[a, k] + u * C[b, k] + v * C[c, k])


CAM = np.array([.1306, -.3437, -.0413]), np.array([0, .035, .012])


def show(parts, out, look=None, half=.062, cam=CAM[0], roll=-4., size=(900, 1000), light=(.62, -.70, .42)):
    """parts: (points in world metres, quads, colours (n, 3) or one). look: the middle of the picture (world), half: half its width in metres"""
    from PIL import Image
    look = place.world(np.array([-2., 10., -34.])) if look is None else np.asarray(look, float); W, H = size; F = look - cam; dist = np.linalg.norm(F); F /= dist; R = np.cross(F, [0, 0, 1.]); R /= np.linalg.norm(R); U = np.cross(R, F); a = math.radians(roll); R, U = R * math.cos(a) + U * math.sin(a), U * math.cos(a) - R * math.sin(a); Z = np.full((H, W), 1e9); I = np.zeros((H, W, 3)); I[:] = (.02, .025, .03); l = np.array(light, float); l /= np.linalg.norm(l); L = np.r_[l, np.array([-.7, -.6, -.1])]; k = W / 2 / half * dist
    for v, f, c in parts:
        v = np.asarray(v, float); f = np.asarray(f, np.int64); n = shape.normals(v, f); n = n if ((v[f[::97, 0]] - v.mean(0)) * n[f[::97, 0]]).sum() > 0 else -n; q = v - cam; d = q @ F; V = np.stack([W / 2 + k * (q @ R) / d, H / 2 - k * (q @ U) / d, d], 1); c = np.broadcast_to(np.asarray(c, float), (len(v), 3)).copy(); raster(V, f, c, n, W, H, Z, I, L)
    Image.fromarray((255 * np.clip(I * 1.5, 0, 1) ** (1 / 2.2)).astype(np.uint8)).save(out, quality=92); print("SHOW", out, flush=True)


def check(S, P, f):
    """how much the skin is stretched and whether it is folded over"""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]]); a = np.linalg.norm(S[e[:, 0]] - S[e[:, 1]], axis=1); b = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1); m = S[e].mean(1); on = (inner(m) < .01) & (m[:, 1] > -30) & (a > .1); r = (b / np.maximum(a, 1e-6))[on]; n0, n1 = shape.normals(S, f), shape.normals(P, f); q = np.percentile(r, [.1, 1, 50, 99, 99.9]).round(2); fl = ((n0 * n1).sum(1) < -.2) & (inner(S) < .01); print("  stretch .1/1/50/99/99.9 %:", q, " turned over:", int(fl.sum()), flush=True)


def world(P): return place.world(shape.to_world(P))


def pose(d, tag, kv):
    """the whole head in one other face, as a head.npz that build.py can take (GIRL_HEAD=...): for a still before the movement is there"""
    t0 = time.time(); v, f = d["skin_rest"].astype(float), d["skin_f"].astype(np.int64); S = shape.to_sym(v); E = vec(dict(FACES[kv.get("face", "grin")], **{k: float(q) for k, q in kv.items() if k in GRIN})); g = lambda k, x: float(kv.get(k, x)); print(f"  {len(S)} points {time.time() - t0:.1f} s", flush=True)
    P = face(S, f, E, WAYS[kv.get("face", "grin")]); check(S, P, f); lid = dict(up=g("up", -.5), low=g("low", 3.4)); P = P + lids_to(S, bag=g("bag", 1.25), **lid) + brow_up(S, g("bi", 1.3), g("bo", 1.9)); out = {k: d[k] for k in d.files}; out["skin_c"] = wet(S, d["skin_c"]).astype("f4"); v2 = shape.to_world(P); W = place.world(v2); out["skin_v"] = W.astype("f4"); n = shape.normals
    sym = lambda q: shape.to_sym(place.back(np.asarray(d[q], float).reshape(-1, 3))); q = sym("tears_v"); out["tears_v"] = world(q + lids_to(q, **lid)).astype("f4"); H = sym("h_lashes_p").reshape(d["h_lashes_p"].shape); out["h_lashes_p"] = world(lash_to(H, **lid).reshape(-1, 3)).reshape(H.shape).astype("f4")
    for k in ("brows", "down"): H = place.back(np.asarray(d[f"h_{k}_p"], float).reshape(-1, 3)).reshape(d[f"h_{k}_p"].shape); out[f"h_{k}_p"] = place.world(ride(H, v, v2, f).reshape(-1, 3)).reshape(H.shape).astype("f4")
    print(f"  face {time.time() - t0:.1f} s", flush=True); return out, W, f, S


# ---------------------------------------------------------------- the faces as offsets, for the asset
SQUINT = dict(low=3.4, bag=1.25)                      # the eyes of the grin
AT_BLINK = moments.values(moments.BLINK + .115)["squint"]      # so much of it is there when she blinks


def closing(S, k, flesh=False):
    """both lids on their way, k = 1: closed. The upper lid does nine tenths of what is still open, the lower one a tenth. The wet rims turn towards each other, so that they lie on each other over their whole breadth. While the lids slide they stay .3 mm above the eye"""
    x, y, z, rr, zu, zl, u, zf, v = paint.eye(S); X = x - EX; q = np.clip(u, 0, 1); pl = 1 - np.abs(2 * q - 1) ** 2.4; on = (y > -4) & (np.abs(X) < 22) & (rr < 27) & (u > -.02) & (u < 1.02); h = z - zu; top = h > -.5 * np.maximum(zu - zl, .2); low0 = SQUINT["low"] * AT_BLINK * pl; low1 = low0 + .10 * np.maximum(zu - zl - low0, 0)
    g = np.clip(rr - 12.12, 0, None); t = np.maximum(.6 - np.abs(g - 1.7), 0) / .6; rim = RIM * paint.ss(.02, .16, u) * (1 - paint.ss(.88, 1.0, u)) * np.maximum(np.minimum(g, 1.7) - t * t * .6 * .25, 0); goal = zl + low1 - .6 * rim + .02; d = zl - rim - z      # rim: how much lower the edge of the lower lid lies further out (shape.sdf)
    w = np.interp(h, [0, .5, 1.6, 3.35, 5.5, 8.0, 11.5], [1, .98, .84, .36, .15, .05, 0]); wl = np.interp(zl - z, [0, .8, 3.0, 6.0, 10., 15.], [1, .98, .80, .46, .16, 0]); wr = np.interp(d, [0, .6, 2.0, 5.0], [1, .95, .5, 0]); low2 = low0 + k * (low1 - low0); dz = between(np.where(top, k * (goal - zu) * w, low2 * wl + k * .4 * rim * wr), k * (goal - zu), low2 + k * .4 * rim, z, zu, zl, flesh) * paint.ss(26., 19., rr) * on * paint.ss(-.5, 2.0, y); z1 = z + dz; y1 = np.where(dz != 0, np.sqrt(np.maximum(rr ** 2 - X ** 2 - z1 ** 2, 0)) * np.where(y < 0, -1, 1), y)
    o = over(y, z, y1, z1, X, S, on & (np.abs(dz) > 1e-6), .12 + .22 * k, GAZE_BLINK); return np.stack([o[:, 0] * np.sign(S[:, 0]), y1 - y + o[:, 1], dz + o[:, 2]], 1) * KE


def shut(S, k, flesh=False): return closing(S, k, flesh) - AT_BLINK * lids_to(S, low=SQUINT["low"], flesh=flesh)      # what comes on top of the squint


def lash_shut(H, k):
    R = H[:, 0]; D = closing(R, k); a = np.arctan2(R[:, 2] + D[:, 2], R[:, 1] + D[:, 1]) - np.arctan2(R[:, 2], R[:, 1]); a = a * (1 - .30 * k * (R[:, 2] > -5)); c, s = np.cos(a)[:, None], np.sin(a)[:, None]; P = np.stack([H[..., 0], H[..., 1] * c - H[..., 2] * s, H[..., 1] * s + H[..., 2] * c], -1); P = P + (R + D - P[:, 0])[:, None]; return P - AT_BLINK * (lash_to(H, low=SQUINT["low"]) - H)


def small(S, v, f):
    """little movements while she blows: cheeks fuller, wings of the nose wider, lips tighter. One unit (a millimetre) each"""
    ax, y, z = np.abs(S[:, 0]), S[:, 1], S[:, 2]; n = shape.normals(v, f); s = np.sign(S[:, 0]); g = paint.g; on = paint.ss(-24, 0, y); out = {}
    out["puff"] = n * (g(ax - 37, 15.) * g(z + 46, 15.) * on)[:, None]; w = g(ax - 13.5, 4.5) * g(y - 14, 9.) * g(z + 31.5, 6.5); out["nose"] = np.stack([s * w, .15 * w, .10 * w], 1); r = np.hypot(ax, z - LZ); w = paint.ss(25, 9, r) * (y > 6); out["tight"] = np.stack([-S[:, 0] * .035 * w, .55 * w, -(z - LZ) * .045 * w], 1); return out


FACES = dict(soft=SOFT, shy=SHY, grin=GRIN, smile=SMILE)


def one(d, n):
    v, f = d["skin_rest"].astype(float), d["skin_f"].astype(np.int64); S = shape.to_sym(v); P = face(S, f, vec(FACES[n]), WAYS[n]); check(S, P, f); os.makedirs(f"{ROOT}/tmp", exist_ok=True); np.save(f"{ROOT}/tmp/face_{n}.npy", P)


def offsets(d):
    """every face as the way each point goes from the accepted face, in metres -> out/girl/faces.npz"""
    t0 = time.time(); v, f = d["skin_rest"].astype(float), d["skin_f"].astype(np.int64); S = shape.to_sym(v); R3 = place.matrix()[:3, :3]; m = lambda D: (D @ R3.T).astype("f4"); out = {}; D = {}; h0 = shape.to_world(S)
    import subprocess
    at_a(np.zeros((4, 3)), shape.tab()), at_b(np.zeros((4, 3)), shape.tab(), vec(SOFT))      # compiled once, for all four
    jobs = {n: subprocess.Popen([sys.executable, os.path.abspath(__file__), "one", n], env=dict(os.environ, NUMBA_NUM_THREADS="5"), stdout=subprocess.PIPE, text=True) for n in FACES if not (n in os.environ.get("REUSE", "").split("+") and os.path.exists(f"{ROOT}/tmp/face_{n}.npy"))}      # four at the same time. REUSE=grin+smile: those of the last run
    for n, j in jobs.items():
        say = j.communicate()[0]; print(f"{n}\n{say}".rstrip(), flush=True); q = f"{ROOT}/tmp/face_{n}.npy"; assert j.returncode == 0
    for n in FACES: D[n] = shape.to_world(np.load(f"{ROOT}/tmp/face_{n}.npy")) - h0
    print(f"  faces {time.time() - t0:.1f} s", flush=True)
    D["squint"] = lids_to(S, **SQUINT, flesh=True); D["lift"] = lids_to(S, up=1.5, flesh=True); D["brow"] = brow_up(S, 1., 1.46); D.update(small(S, v, f)); shuts = {f"shut{i}": i / 4 for i in (1, 2, 3, 4)}
    for n, k in shuts.items(): D[n] = shut(S, k, True)
    for n, q in D.items(): out["skin_" + n] = m(q)
    sym = lambda q: shape.to_sym(place.back(np.asarray(q, float).reshape(-1, 3))); T = sym(d["tears_v"]); L = sym(d["lids"]); H = sym(d["h_lashes_p"]).reshape(d["h_lashes_p"].shape); lids_ = {k: v_ for k, v_ in (("squint", dict(low=SQUINT["low"])), ("lift", dict(up=1.5)))}
    for n, kw in lids_.items(): out["tears_" + n], out["lids_" + n], out["lashes_" + n] = m(lids_to(T, **kw)), m(lids_to(L, **kw)), m((lash_to(H, **kw) - H).reshape(-1, 3))
    for n, k in shuts.items(): out["tears_" + n], out["lids_" + n], out["lashes_" + n] = m(shut(T, k)), m(shut(L, k)), m((lash_shut(H, k) - H).reshape(-1, 3))
    for part, names in (("brows", ("brow", "grin")), ("down", ("soft", "shy", "grin", "smile", "squint", "brow", "puff"))):
        H = place.back(np.asarray(d[f"h_{part}_p"], float).reshape(-1, 3)).reshape(d[f"h_{part}_p"].shape)
        for n in names: out[f"{part}_{n}"] = m((ride(H, v, v + D[n], f) - H).reshape(-1, 3))
    out["in_i"] = np.flatnonzero(inner(S) > .3).astype("i4"); out["in_c"] = wet(S, d["skin_c"])[out["in_i"]].astype("f4"); out["apple"] = (np.exp(-((np.abs(S[:, 0]) - 35.) / 15.) ** 2 - ((S[:, 2] + 24.) / 13.) ** 2) * (S[:, 1] > -30)).astype("f4")
    import mouth
    for k, (P, q, val, num) in mouth.parts().items(): out[f"m_{k}_v"], out[f"m_{k}_f"], out[f"m_{k}_e"], out[f"m_{k}_n"] = world(P).astype("f4"), q.astype("i4"), val.astype("f4"), num.astype("f4")
    p = f"{ROOT}/out/girl/faces.npz"; np.savez(p[:-4] + ".tmp.npz", **out); os.replace(p[:-4] + ".tmp.npz", p); print(f"  saved faces.npz, {len(out)} parts, {os.path.getsize(p) // 1000000} MB, {time.time() - t0:.1f} s", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["one"]: one(np.load(f"{ROOT}/out/girl/head.npz"), sys.argv[2]); sys.exit()
    if "keys" in sys.argv: offsets(np.load(f"{ROOT}/out/girl/head.npz")); sys.exit()
    import mouth
    d = np.load(f"{ROOT}/out/girl/head.npz"); tag = sys.argv[1] if len(sys.argv) > 1 else "fa"; kv = dict(q.split("=") for q in sys.argv[2:] if "=" in q); os.makedirs(f"{ROOT}/look/girl", exist_ok=True); t0 = time.time(); out, w, f, S = pose(d, tag, kv); M = mouth.parts(); L = [(w, f, out["skin_c"])]; ey = np.array(place.world(d["eyes"]))
    for k, (P, q, val, num) in M.items(): L.append((world(P), q, np.array(mouth.COLOUR[k])))
    for i in (0, 1):
        c = ey[i]; y = np.array([.003, -.012, .016]) - c; y /= np.linalg.norm(y); u = np.array([0, 0, 1.]); x = np.cross(y, u); x /= np.linalg.norm(x); z = np.cross(x, y); B = d["ball_v"] * 1.0272e-3; r = np.hypot(d["ball_v"][:, 0], d["ball_v"][:, 2]) * (d["ball_v"][:, 1] > 0) + 20 * (d["ball_v"][:, 1] <= 0); C = np.where((r < 2.4)[:, None], (.01, .008, .008), np.where((r < 6.1)[:, None], (.16, .07, .03), (.62, .58, .55))); L.append((c + B[:, :1] * x + B[:, 1:2] * y + B[:, 2:] * z, d["ball_f"], C))
    if "save" in kv:
        for k, (P, q, val, num) in M.items(): out[f"m_{k}_v"], out[f"m_{k}_f"], out[f"m_{k}_e"], out[f"m_{k}_n"] = world(P).astype("f4"), q.astype("i4"), val.astype("f4"), num.astype("f4")
        out["gaze"] = np.array([.0045, -.012, .0155]); np.savez(f"{ROOT}/out/girl/head_{tag}.npz", **out); print("  saved", f"out/girl/head_{tag}.npz", flush=True)
    show(L, f"{ROOT}/look/girl/{tag}_col.jpg"); show(L, f"{ROOT}/look/girl/{tag}_corner.jpg", look=world(np.array([[-22., 8., -48.]]))[0], half=.011, size=(1000, 760)); show(L, f"{ROOT}/look/girl/{tag}_mouth.jpg", look=world(np.array([[-1., 10., -52.]]))[0], half=.030, size=(1000, 760)); show([(a, b, (.62, .55, .50) if i == 0 else c) for i, (a, b, c) in enumerate(L)], f"{ROOT}/look/girl/{tag}_clay.jpg"); print(f"  {time.time() - t0:.1f} s", flush=True)
