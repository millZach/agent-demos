"""Colour, shine and blood of her skin, one value for every point of the mesh (points stand .6 mm apart, finer than the camera sees). No Blender in here.
Everything is painted from the place of the point in the symmetric space of shape.py."""
import os
import numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
import shape
from shape import EX, LZ, LY, KE
IN = 29.6 - EX                                         # how far eyes and brows moved inwards after the face had been painted: everything round them moves with them


@njit(fastmath=True, cache=True)
def h3(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return ((h ^ (h >> 16)) & 0xFFFFFF) / 0x1000000


@njit(fastmath=True, cache=True)
def vn(x, y, z, s):
    i, j, k = np.floor(x), np.floor(y), np.floor(z); u, v, w = x - i, y - j, z - k; i, j, k = int(i), int(j), int(k); u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); o = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                o += (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w) * h3(i + a, j + b, k + c, s)
    return o * 2 - 1


@njit(parallel=True, cache=True)
def _n(P, s, o):
    r = np.zeros(len(P))
    for i in prange(len(P)):
        a = 1.0; x, y, z = P[i]
        for q in range(o):
            r[i] += a * vn(x, y, z, s + q); a *= .5; x *= 2.03; y *= 2.03; z *= 2.03
    return r


def noise(P, seed, octaves=1):
    return _n(np.ascontiguousarray(np.asarray(P, float)), int(seed), octaves)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def g(a, s):
    return np.exp(-(a / s) ** 2)


@njit(parallel=True)                                  # not kept on disk: numba does not notice when shape.py has changed
def _mouth(ax, z):
    o = np.empty((len(ax), 5))
    for i in prange(len(ax)): o[i] = shape.mouth(ax[i], z[i])
    return o


@njit(parallel=True)
def _lids(ax):
    o = np.empty((len(ax), 3))
    for i in prange(len(ax)): o[i] = shape.lids(ax[i])
    return o


@njit(parallel=True)
def _fold(ax):
    o = np.empty(len(ax))
    for i in prange(len(ax)): q = shape.fold(ax[i] - shape.EX); o[i] = q[0] - .52 * q[1]
    return o


def eye(S):
    """the place of every point in the measures of the eye next to it: x (as in shape.lids), y, z, distance from its middle, edges of the lids, u along them, and v: 0 at the edge of the upper lid, 1 at the fold above it"""
    x, y, z = EX + (np.abs(S[:, 0]) - EX) / KE, S[:, 1] / KE, S[:, 2] / KE; zu, zl, u = _lids(x).T; zf = _fold(x); return x, y, z, np.sqrt((x - EX) ** 2 + y ** 2 + z ** 2), zu, zl, u, zf, (z - zu) / np.maximum(zf - zu, .6)


# height of the hairline by the angle round the head (0 = front)
LINE = ([0, 14, 28, 40, 50, 58, 65, 72, 78, 86, 94, 104, 114, 126, 150, 180], [47, 47, 43.5, 37, 27, 14.5, 2, -7, -12, 17, 25, 19, 2, -26, -42, -45])


def angle(P):
    return np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 1] + 58))


def hairline(P, soft=1.0):
    h = np.interp(angle(P), *LINE) + 3.6 * noise(P * .11, 3) + 2.0 * noise(P * .4, 4); return ss(-3.0 * soft, 5.5 * soft, P[:, 2] - h) * (P[:, 2] > -64)


def browmask(P):
    """light, loose, a little uneven. Returns density, u along the brow, e across it"""
    ax = np.abs(P[:, 0]) + IN; u = (ax - 11.0) / 36.0 + .02 * noise(P * .9, 41); mid = np.interp(u, [0, .25, .60, .85, 1.0], [18.8, 20.6, 22.9, 21.7, 18.0]); half = np.interp(u, [-.02, .05, .3, .62, .9, 1.02], [2.6, 3.3, 3.1, 2.4, 1.3, .7])
    e = (P[:, 2] - mid) / half; thin = np.interp(u, [-.12, -.02, .12, .35, .75, 1.0], [.05, .20, .55, 1, .85, .30]); return np.exp(-np.abs(e) ** 2.0) * thin * ss(-.13, -.02, u) * ss(1.08, .9, u) * (P[:, 1] > -14), u, e


def line2(a, b, pts, wob=0., seed=1):
    """distance in the plane (a, b) to a drawn line through pts, and the place along it from 0 to 1"""
    pts = np.array(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; best, pos = np.full(len(a), 99.), np.zeros(len(a)); Q = np.stack([a, b], 1)
    if wob: q = np.stack([a, b, 0 * a], 1) * .33; Q = Q + wob * np.stack([noise(q, seed, 2), noise(q, seed + 7, 2)], 1)
    for i in range(len(pts) - 1):
        o, e = pts[i], pts[i + 1] - pts[i]; t = np.clip(((Q - o) @ e) / (e @ e), 0, 1); d = np.linalg.norm(Q - o - t[:, None] * e, axis=1); m = d < best; best[m] = d[m]; pos[m] = (L[i] + t[m] * (L[i + 1] - L[i])) / L[-1]
    return best, pos


def freckles(S, seed=5, n=3900):
    """three thousand of them: most are faint and small, a few are strong; they crowd over the nose and the upper cheeks and grow into each other there. Uneven edges."""
    if os.path.exists(FR): h = np.load(FR); Q, R, A = (h[k].astype(float) for k in "QRA")              # those of the approved still: they were drawn by lot from the points of the mesh, another mesh would give her others
    else: Q, R, A = freckles_new(S, seed, n)
    wob = 1 + .30 * noise(S * 1.15, 94, 2); T = cKDTree(S); out = np.ones(len(S))
    for q, rad, a, near in zip(Q, R, A, T.query_ball_point(Q, 2.3 * R)):
        if near: d = np.linalg.norm(S[near] - q, axis=1) * wob[near] / rad; out[near] *= 1 - a * np.exp(-np.abs(d) ** 2.3)
    return 1 - out


FR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "freckles.npz")


def freckles_new(S, seed=5, n=3900):
    r = np.random.default_rng(seed); ok = np.flatnonzero(S[:, 1] > -34); Q = S[r.choice(ok, 90000)]; ax = np.abs(Q[:, 0]); patch = .55 + .75 * ss(-.35, .45, noise(Q * .07, 93, 2))
    w = (1.0 * g(ax - 13, 26) * g(Q[:, 2] + 15, 13) + .70 * g(ax, 11) * g(Q[:, 2] + 11, 14) + .20 * g(Q[:, 2] - 36, 24) + .13 * g(Q[:, 2] + 48, 26) * (ax > 13) + .05) * patch; w = w * np.where(np.hypot(ax - EX, Q[:, 2]) < 13.6, .22, 1.); Q = Q[r.random(len(Q)) < w / w.max()]; keep = []; T = cKDTree(Q); used = np.zeros(len(Q), bool)
    for i in range(len(Q)):
        if not used[i]: keep.append(i); used[T.query_ball_point(Q[i], .45 + 1.0 * r.random())] = True
        if len(keep) >= n: break
    Q = Q[keep] + r.normal(0, .2, (len(keep), 3)); m = len(Q); R = np.clip(.46 * r.lognormal(0, .46, m), .20, 1.7); A = .10 + .34 * r.random(m) ** 1.6; strong = r.random(m) < .085 * (R > .4) * 1.9; A[strong] = r.uniform(.5, .95, strong.sum()); A *= np.clip(1.15 - .22 * R, .6, 1.1)
    return Q, R, A


LINE_ = float(shape.V_.get("LINE", .93))                   # how dark the line of the lash roots is


SCRATCH = 0.                                                                                    # 1 = the healing scratch on her left cheek is back


def relief(S):
    """small forms along the skin (units, outwards): creases that run into the pursed mouth, folds at its corners, a few soft lines round the eyes, unevenness"""
    ax, y, z = np.abs(S[:, 0]), S[:, 1], S[:, 2]; r, o, e, yl, c = _mouth(ax, z).T; ph = np.arctan2(z - LZ, S[:, 0]); t = (r - o) / np.maximum(e - o, .5); near = (ax < 26) & (np.abs(z - LZ) < 22) & (y > 6); d = np.zeros(len(S)); R = np.random.default_rng(8)
    k = 21; A = np.sort((np.arange(k) + R.uniform(-.40, .40, k)) * 2 * np.pi / k - np.pi); W = R.uniform(.045, .10, k); H = R.uniform(.25, 1., k)
    for a, w, h in zip(A, W, H):
        q = (ph - a + np.pi) % (2 * np.pi) - np.pi; q = q + .05 * np.sin(r * .42 + a * 7); up = np.abs(np.sin(a)) ** .5; v = -np.exp(-(q / w) ** 2) + .30 * np.exp(-((np.abs(q) - 2.1 * w) / (1.2 * w)) ** 2); d += h * v * .085 * up * ss(-.08, .22, t) * ss(1.06, .66, t) * near
    k = 13; A = (np.arange(k) + R.uniform(-.38, .38, k)) * 2 * np.pi / k - np.pi; H = R.uniform(.3, 1., k)                               # the skin round the lips is drawn in as well, softly
    for a, h in zip(A, H):
        q = (ph - a + np.pi) % (2 * np.pi) - np.pi; d += near * -.07 * h * (np.sin(a) > .4) * np.exp(-(q / .085) ** 2) * ss(1.0, 1.25, t) * ss(1.8, 1.3, t)
    q = np.hypot(ax - 8.0, z - LZ + .9) - 7.2 + .4 * noise(S * .25, 17); a_ = np.arctan2(z - LZ + .9, ax - 8.0); d -= .085 * near * np.exp(-(q / 1.0) ** 2) * ss(.95, .30, np.abs(a_ + .15))                      # a soft bent fold round each corner
    ae = ax + IN; under = g(ae - 27, 11) * (y > 0); cc = z + 12.0 + 5.65 * (KE - 1) - .012 * (ae - 30) ** 2; wv = .5 * noise(S * .3, 9)
    d -= .10 * under * g(cc + wv, .65) + .07 * under * g(cc + 2.6 - .7 * wv, .6) + .05 * under * g(cc - 2.1 + wv, .5)                                                                                                     # fine lines under the eye: she looks hard at something near
    for k_, (a, zz) in enumerate(((-.12, 1.0), (.10, -1.6), (.32, -4.0))): q = z - zz + a * (ae - 47) + .3 * wv; d -= .07 * np.exp(-(q / .5) ** 2) * ss(44.5, 47, ae) * ss(55, 49, ae) * (y > -14)                        # at the outer corner
    fr = np.exp(-((S[:, 0] - 4.4) / .95) ** 2) + .55 * np.exp(-((S[:, 0] + 5.0) / .9) ** 2); d -= .20 * fr * g(z - 15.5, 5.0) * (y > 5); d += .12 * np.exp(-(S[:, 0] / 2.6) ** 2) * g(z - 15.5, 5.5) * (y > 5)           # the smallest frown
    xe, ye, ze, rr, zu, zl, u, zf, v = eye(S); up_ = (rr < 17.5) * (ye > 0) * ss(.02, .14, u); w1 = .20 * noise(S * .33, 87, 2)
    for v0, k_, l_ in ((.30, .045, 1.02), (.52, .055, 1.02), (.76, .055, 1.05), (1.34, .10, 1.25), (1.72, .09, 1.3), (2.2, .07, 1.3)): d -= k_ * up_ * ss(l_ + .1, l_ - .12, u) * np.exp(-(((v - v0 + w1 * max(1., v0)) * 2.0) / (.34 + .10 * v0)) ** 2) * ss(-.35, .30, noise(S * np.array([.24, .24, .8]), 88 + int(v0 * 10)))          # the thin skin of the lid lies in fine folds, and hangs a little loose above the crease
    d += .16 * np.exp(-((xe - (EX + shape.XI + 1.5)) / 1.9) ** 2 - ((ze - shape.MID - .2) / 1.9) ** 2) * (ye > -3) * ss(10, 8, ye) * noise(S * .95, 99, 2)                                                                                      # the pink corner is a small uneven bump, not a plate
    d += .17 * up_ * ss(1.0, 1.35, v) * ss(4.6, 2.2, v) * noise(S * np.array([.20, .20, .42]), 97, 2)
    calm = (1 - .70 * ss(30, 43, ax)) * (1 - .30 * ss(12, 24, z))                                                                   # a child's temples and the sides of her cheeks are smooth: the light grazes them and shows every lump
    d += (.19 * noise(S * .09, 12, 2) + .080 * calm * noise(S * .30, 13, 2)) * (.45 + .55 * calm) * ss(-14, 0, y) * (1 - .6 * g(ae - 31, 17) * g(z, 9)) + .13 * noise(S * .09, 12, 2) * (1 - ss(-14, 0, y)) + .026 * noise(S * .8, 14); return d      # flesh is never even: broad shine breaks up in it


def skin(S, cave=None):
    """S: points in the symmetric space; cave: 0 to 1, how deep a point lies in a crease (make.py). Returns colour (n, 3) linear; mask (n, 3): roughness, wet, blood; zone (n, 3): pores, lines, oil; lipc (n, 3): place on the lips; lip (n,); and the two hair masks"""
    ax, y, z = np.abs(S[:, 0]), S[:, 1], S[:, 2]; n1, n2, n3 = noise(S * .040, 11, 3), noise(S * .16, 21, 3), noise(S * .7, 31, 3); on = ss(-14, 0, y); scalp = hairline(S); brow, bu_, be_ = browmask(S); brow = brow * (1 - scalp)
    r, o, e, yl, c = _mouth(ax, z).T; xe, ye, ze, rr, zu, zl, u, zf, v_ = eye(S); ae = ax + IN; zr = zl - shape.RIM * np.clip(rr - 12.12, 0, 1.6); t = (r - o) / np.maximum(e - o, .5); near = (ax < 19) & (np.abs(z - LZ) < 16) & (y > LY - 14); edge = .09 * n2 + .05 * n3; lip = np.where(near, ss(1.15, .80, t + 1.3 * edge), 0); hole = np.where((ax < 7) & (np.abs(z - LZ) < 6) & (y > -8), ss(.06, -.30, t), 0) * (y < yl + 1)
    bridge = np.exp(-(ax / 7.5) ** 2 - ((z + 9) / 15) ** 2) * (y > 6); tip = np.exp(-(ax / 8.5) ** 2 - ((z + 28) / 7.5) ** 2) * (y > 18); wing = np.exp(-((ax - 11.5) / 4) ** 2 - ((y - 15) / 7) ** 2 - ((z + 31) / 6.5) ** 2); cheek = np.exp(-((ax - 35) / 14) ** 2 - ((z + 29) / 14) ** 2) * on; bone = np.exp(-((ax - 41) / 12) ** 2 - ((z + 15) / 7) ** 2) * on
    chin = np.exp(-(ax / 14) ** 2 - ((z + 78) / 10) ** 2) * on; fore = ss(14, 32, z) * on; philt = np.exp(-(ax / 13) ** 2 - ((z + 41) / 4.5) ** 2) * (y > 6)
    lid = ss(16.8, 14.4, rr) * on; m = np.minimum(np.abs(ze - zu), np.abs(ze - zl)); margin = np.where((rr < 15) & (ye > -3), np.maximum(ss(.8, .12, m) * ss(13.65, 12.9, rr), ss(12.95, 12.55, rr)), 0); rim_ = ss(.50, .18, np.abs(ze - zr)) * ss(13.9, 13.45, rr) * (rr > 12.0) * (ye > -3) * on * ss(.03, .12, u) * ss(1.0, .92, u); inc = np.exp(-((xe - (EX + shape.XI + 1.9)) / 1.55) ** 2 - ((ze - shape.MID - .30) / 1.45) ** 2) * on * ss(11, 9, ye); plica = np.exp(-((xe - (EX + shape.XI + 3.4)) / 1.7) ** 2) * (rr < 12.95) * (ye > -2) * on
    under = np.exp(-((ae - 24) / 11) ** 2 - ((z + 12.9) / 5.0) ** 2) * on; ear = ss(64, 69.5, ax) * ss(-52, -60, y) * ss(-112, -104, y); nost = np.where((z < -30) & (ax < 11) & (y > 10), ss(-37.5, -34.0, z) * np.exp(-((ax - 6.0) / 3.0) ** 2 - ((y - 19.0) / 5.5) ** 2) * ss(23.5, 20.0, y), 0)
    # ---- the colours of the zones
    C = np.tile(np.array([.625, .425, .328]), (len(S), 1))

    def put(w, q):
        nonlocal C
        w = np.clip(w, 0, 1)[:, None]; C = C * (1 - w) + w * np.array(q)
    put(.75 * fore, (.650, .462, .330)); put(.60 * cheek * (1 + .28 * n2), (.658, .334, .254)); put(.55 * bone * (1 + .4 * n2), (.655, .360, .275)); put(.35 * bridge, (.650, .400, .300)); put(.64 * tip, (.632, .300, .230)); put(.58 * wing, (.605, .292, .226)); put(.60 * chin * (1 + .5 * n2), (.630, .355, .272))
    put(.34 * np.exp(-((r - 14.5) / 4.0) ** 2) * near + .10 * philt, (.650, .455, .352)); put(.55 * under * (1 + .25 * n2), (.505, .335, .310)); put(.55 * lid, (.560, .340, .285)); put(.5 * np.exp(-((ae - 13.8) / 4.5) ** 2 - ((z + 5) / 6) ** 2) * on, (.52, .325, .285)); put(.75 * ear, (.640, .305, .235))
    # ---- the upper lid: thin skin, darker and redder than the forehead, a dark crease over it
    lidu = on * ss(17.6, 15.6, rr) * (ye > 0); plat = lidu * ss(-.20, .0, v_) * ss(1.30, 1.0, v_) * ss(-.04, .08, u) * ss(1.16, .98, u); put(.78 * plat * (1 + .20 * n2), (.470, .262, .205)); put(.45 * lidu * ss(.9, 1.2, v_) * ss(3.1, 1.3, v_) * (1 + .5 * n2), (.550, .350, .278))
    put((.52 + .36 * ss(.25, .85, u)) * lidu * np.exp(-((ze - zf - .28) / (.46 + .16 * ss(.3, .9, u))) ** 2) * ss(-.02, .18, u) * ss(1.42, .98, u) * (1 + .25 * n3), (.215, .088, .062))
    # ---- blotches: blood comes and goes under the skin
    b1 = np.clip(1.5 * n1 + .9 * n2, -1.2, 1.4); C *= 1 + b1[:, None] * np.array([.008, -.050, -.047]); C *= 1 + n3[:, None] * np.array([.015, -.030, -.032]); C *= (1 + .035 * noise(S * .30, 23, 2) + .02 * noise(S * 1.6, 24))[:, None]; C *= 1 - .10 * ss(-92, -108, z)[:, None]
    # ---- fine veins: one at each temple, a net on the lids, one beside the nose
    for (a, b, pts, w, k, ok) in ((y, z, [(-30, 52), (-24, 43), (-27, 34), (-21, 25), (-14, 19), (-12, 11)], 1.0, .07, ax > 44), (y, z, [(-24, 43), (-17, 40), (-9, 41), (-2, 46)], .8, .05, ax > 40), (ax, z, [(17, -16), (20, -21), (19, -27), (22, -33)], .7, .16, y > 6), (ae, z, [(19, 7), (24, 9.6), (29, 9.0), (35, 9.8), (41, 7.5)], .45, .30, y > 0), (ae, z, [(24, 9.6), (26, 12.5), (31, 13.8)], .4, .24, y > 0), (ae, z, [(35, 9.8), (38, 12.2), (42, 12.6)], .4, .22, y > 0)):
        d, q = line2(a, b, pts, 1.5, 61); C *= 1 - (ok * k * np.exp(-(d / w) ** 2) * ss(0, .12, q) * ss(1, .85, q) * (.7 + .5 * n2))[:, None] * np.array([.62, .30, .12])
    # ---- freckles, one small mole; the scratch that heals is switched off (SCRATCH): nothing on her may look like a streak
    f = freckles(S) * (1 - lip) * (1 - .55 * lid) * (1 - .4 * ear) * (1 - .92 * np.exp(-(np.abs(be_) / 2.1) ** 3) * ss(-.18, -.05, bu_) * ss(1.15, 1.0, bu_)); C *= 1 - f[:, None] * np.array([.34, .53, .63]); d = np.hypot(S[:, 0] + 29.5, z + 49.5) * (1 + .15 * n3); mole = np.exp(-(d / .82) ** 3) * on; put(.80 * mole, (.215, .110, .072))
    d, q = line2(S[:, 0], z, [(-46.5, -20.5), (-43.6, -23.0), (-41.0, -24.6), (-38.6, -27.3)], .8, 65); d2, q2 = line2(S[:, 0], z, [(-44.0, -25.8), (-42.2, -27.0), (-41.0, -28.6)], .6, 66); crust = np.exp(-(d / .34) ** 2) * ss(.02, .2, q) * ss(1., .8, q) * ss(-.5, .15, noise(S * .9, 67, 2)) + .6 * np.exp(-(d2 / .26) ** 2) * ss(.02, .3, q2) * ss(1, .7, q2); halo = np.exp(-(d / 1.7) ** 2) * ss(-.0, .12, q) + .5 * np.exp(-(d2 / 1.3) ** 2)
    crust *= on * SCRATCH; halo = halo * SCRATCH; put(.30 * halo * on, (.640, .290, .230)); put(.80 * crust, (.235, .062, .040))
    dry = ss(.18, .62, noise(S * np.array([.55, .55, .42]), 68, 3)) * np.clip(np.exp(-((r - 17) / 5.0) ** 2) * near * 1.0 + .55 * chin + .35 * np.exp(-((ax - 24) / 6) ** 2 - ((z - LZ + 4) / 9) ** 2) * on, 0, 1) * (1 - lip); put(.30 * dry, (.700, .540, .450))
    b = np.clip(brow * .22, 0, 1); C *= 1 - b[:, None] * np.array([.55, .64, .66]); rise = z - np.interp(angle(S), *LINE); under = ss(-3.0, 5.5, rise - 3.6 - 1.4 * noise(S * .11, 3)) * (z > -64); sc = (under * (.12 + .56 * ss(0, 14, rise - 3 + 5 * n2)))[:, None]; C = C * (1 - sc) + sc * np.array([.060, .035, .025])
    # ---- lips: pink, paler where they are dry, deeper and wet inside
    v = 1 + .10 * n2 + .08 * n3; L = np.stack([.588 * v, .250 * v, .210 * v], 1); inner = ss(.46, .02, t); L = L * (1 - inner[:, None]) + inner[:, None] * np.array([.520, .165, .150]); fur = noise(np.stack([np.cos(ph_ := np.arctan2(z - LZ, S[:, 0])) * 9, np.sin(ph_) * 9, r * .12], 1), 81, 3); L *= (1 - .08 * ss(.0, .5, fur))[:, None]
    flake = ss(.22, .55, noise(np.stack([np.cos(ph_) * 7, np.sin(ph_) * 7, r * .45], 1), 91, 3)) * ss(.30, .6, t); L = L * (1 - .10 * flake)[:, None] + .10 * flake[:, None] * np.array([.70, .50, .42]); k = (lip * .90)[:, None]; C = C * (1 - k) + L * k
    put(.50 * margin, (.640, .330, .285)); put(.72 * margin * (np.abs(ze - zu) < np.abs(ze - zl)), (.300, .118, .092)); put(.80 * rim_ * (1 + .12 * n3), (.650, .372, .322)); put(.55 * rim_ * ss(12.75, 12.35, rr), (.600, .250, .208)); put(.66 * plica, (.430, .165, .132)); put(.84 * inc, (.575, .268, .222))
    clump = .74 + .42 * noise(np.stack([xe * .85, 0 * ax, np.sign(S[:, 0]) * 3], 1), 95, 2); put(LINE_ * np.clip(clump, .35, 1) * on * (rr > 12.7) * (rr < 15.2) * (ye > 0) * np.exp(-(np.maximum(np.abs(ze - zu - .30) - .20 - .14 * ss(.45, .95, u), 0) / .32) ** 2) * ss(.03, .16, u) * ss(1.03, .97, u) * (.55 + .45 * ss(.15, .70, u)), (.050, .023, .015)); put(.42 * np.clip(clump, .3, 1) * on * (rr > 13.0) * (rr < 15) * np.exp(-((ze - zl + 1.28) / .36) ** 2) * ss(.25, .55, u) * ss(1.02, .93, u), (.255, .115, .082))                    # the roots of the lashes: a soft dark line along the upper lid, a trace along the lower one
    if cave is not None: k = (np.clip(cave, 0, 1) * lidu * ss(-.1, .15, v_))[:, None]; C = C * (1 - k * np.array([.36, .55, .62]))                    # deep in the crease the skin is darker and redder; put(nost, (.150, .042, .032)); put(hole, (.100, .018, .016))
    # ---- shine: a thin oily film, different in every zone; pores; lines
    oil = np.clip(.95 * tip + .70 * wing + .75 * bridge + .32 * fore * ss(44, 6, ax) + .18 * fore + .60 * chin + .50 * bone + .28 * cheek + .30 * lid - .20 * plat + .30 * philt + .35 * ear + .10, 0, 1) * (1 - .8 * dry) * (1 - .6 * under); pore = np.clip(1.0 * tip + 1.0 * wing + .7 * bridge + .85 * np.exp(-((ax - 21) / 9) ** 2 - ((z + 25) / 10) ** 2) * on + .45 * chin + .40 * cheek + .35 * fore * ss(40, 10, ax) + .16, 0, 1) * (1 - lid) * (1 - lip) * (1 - ear)
    lines = np.clip(.55 + .45 * lid + .5 * under + .3 * np.exp(-((r - 16) / 6) ** 2) * near + .4 * ss(-88, -100, z), 0, 1.2) * (1 - lip) * (1 - .4 * tip)
    ro = .50 - .10 * oil + .05 * n2 + .04 * n3 + .14 * dry; ro = ro * (1 - lip) + lip * (.42 - .10 * (z < LZ - 2) + .06 * n3 + .05 * flake); rim = lip * ss(.34, .10, t); wet = np.clip(np.maximum(np.maximum(np.maximum(margin * (1 - .5 * rim_), rim_ * (.45 + .55 * ss(12.95, 12.40, rr))), inc), np.maximum(hole, .85 * rim)), 0, 1); ro = ro * (1 - wet) + .14 * wet; ro = ro * (1 - .8 * crust) + .36 * crust
    M = np.stack([np.clip(ro, .06, 1), np.maximum(wet, (.30 + .28 * ss(LZ + .5, LZ - 2.5, z)) * lip * (1 - .6 * flake)), np.clip(.22 + .55 * np.maximum(np.maximum(1.6 * ear, lip), np.maximum(1.2 * wing, .8 * tip)) + .15 * lid, 0, 1.2)], 1)
    return np.clip(C, .002, .95), M, np.stack([pore, lines, oil], 1), np.stack([np.cos(ph_), np.sin(ph_), t], 1), lip * (1 - hole), scalp, brow
