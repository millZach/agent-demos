"""Trunk: the foil of September 2021, second version: single sheets of stiff foil, each folded into flat facets with sharp straight creases. This is the one the film shows (trunk_foil.KIND = "new"); relics.crinkle and the terms in trunk_foil.creases belong to the first version.
make (no Blender, no card):  python src/trunk_foil2.py grid=out/foilgrid.npz crew=out/crew.npz out=out/foil_new.npz
   third pass, 24 Dec (higher top edge, long folds, calm panels), on the farm:  python src/trunk_foil2.py grid=out/f3/foilgrid3.npz plan=out/f3/foilgrid2.npz crew=out/f3/crew.npz out=foil_2021.npz panel=1.3 mid=.18 little=.25 tiny=.3 bend=.08 long=1.4 fan=1.1 round=1 feet=1 steep=.7 thin=.7 spread=.10 slope=.17 seam=.5 big=.7
   plan = the grid on which the photograph was laid out (old top edge); grid = the same with src/trunk_foil_top.npy of today. foil_2021.npz and trunk_foil_top.npy belong together: always replace both
in Blender:                  trunk_foil2.build("out/foil_new.npz")          -> object trunk_foil, flat faces
A point of a sheet = column i and row j on the smooth sheet of trunk_foil.shape (without creases) and a height h along its normal; so it can be pulled up with trunk_foil's own `up`."""
import sys, os, math, time, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
# --- read off the photograph of the Park Service (pixels of 1280 x 960) ------------------------------------------------------------------
SHEETS = [      # from the lowest to the uppermost: name, outline
    ("toe", [(60, 812), (84, 778), (138, 738), (205, 700), (262, 658), (312, 622), (344, 598), (362, 600), (418, 584), (470, 566), (512, 548), (545, 600), (500, 680), (430, 770), (380, 815), (300, 812), (210, 806)]),
    ("low9", [(868, 640), (950, 632), (1045, 640), (1060, 735), (985, 752), (905, 756), (858, 745)]),
    ("out8", [(1024, 516), (1054, 506), (1080, 545), (1108, 600), (1156, 655), (1158, 712), (1105, 730), (1040, 736), (1003, 700), (1012, 600)]),
    ("hood3", [(362, 772), (376, 734), (402, 712), (430, 712), (480, 660), (540, 612), (610, 610), (668, 690), (690, 800), (600, 812), (500, 822), (425, 832), (384, 818)]),
    ("dark7", [(938, 486), (985, 501), (1003, 499), (1041, 513), (1058, 540), (1062, 640), (985, 668), (900, 652), (884, 600), (936, 580)]),
    ("pole2", [(484, 560), (514, 530), (540, 494), (562, 484), (602, 480), (652, 474), (668, 530), (664, 604), (610, 634), (540, 640), (497, 612)]),
    ("low6", [(628, 622), (700, 612), (763, 606), (880, 574), (906, 590), (912, 640), (884, 664), (850, 690), (813, 716), (756, 756), (700, 782), (630, 806), (604, 770)]),
    ("fan4", [(596, 482), (640, 470), (690, 483), (727, 500), (748, 493), (775, 500), (830, 540), (884, 566), (880, 590), (822, 606), (763, 626), (700, 644), (640, 640), (604, 590)]),
    ("peak5", [(748, 500), (768, 479), (820, 460), (872, 443), (891, 444), (915, 464), (950, 493), (955, 545), (950, 592), (884, 592), (806, 606), (768, 566)]),
    ("tape1", [(946, 488), (953, 488), (955, 586), (948, 586)]), ("tape2", [(764, 621), (842, 597), (844, 603), (766, 627)]), ("tape3", [(430, 622), (470, 640), (467, 646), (427, 628)]), ("tape4", [(596, 560), (602, 559), (610, 628), (603, 629)])]
FANS = [(742, 547, 105, 1.), (233, 707, 85, .9), (551, 540, 62, .8), (545, 500, 50, .5), (890, 444, 60, .6), (950, 496, 50, .8), (892, 645, 150, .9), (1041, 512, 55, .7), (1152, 668, 100, .7), (640, 468, 45, .5), (355, 592, 60, .6), (408, 716, 45, .6)]          # creases run away from here: x, y, reach, strength
TOPLINE = [(300, 640), (352, 592), (418, 584), (470, 566), (510, 548), (540, 494), (562, 484), (602, 480), (640, 470), (690, 483), (727, 500), (748, 498), (768, 479), (820, 460), (872, 443), (891, 444), (915, 464), (950, 493), (985, 501), (1003, 499), (1041, 513), (1054, 507), (1080, 545), (1110, 600)]
LINES = [((300, 745), (470, 606)), ((330, 765), (480, 640)), ((285, 715), (430, 594)), ((690, 765), (886, 662)), ((690, 725), (884, 636)), ((720, 690), (884, 610)), ((1015, 556), (1146, 656)), ((1000, 610), (1130, 700)), ((950, 486), (951, 585)), ((620, 780), (760, 700)),
         ((890, 446), (806, 604)), ((889, 446), (846, 602)), ((893, 448), (884, 590)), ((900, 460), (962, 560)), ((1042, 514), (1134, 676)), ((1030, 516), (1076, 706)), ((1052, 508), (1150, 654)),          # from the peaks down, fanning out
         ((875, 618), (757, 719)), ((875, 660), (764, 744)), ((880, 588), (764, 630)), ((880, 640), (724, 742)),          # the fan that runs down to the left behind man 4 and 5
         ((556, 484), (528, 604)), ((560, 484), (598, 628)), ((606, 482), (560, 640)), ((648, 474), (664, 640)), ((742, 502), (706, 630)), ((746, 502), (770, 610)),          # from the pole and the staples in the middle
         ((356, 602), (140, 772)), ((486, 574), (300, 712)), ((500, 602), (316, 734)), ((462, 660), (356, 756)), ((368, 756), (438, 702)), ((438, 702), (500, 664)), ((560, 640), (470, 806)), ((600, 640), (560, 806))]      # long pulled folds
CALM = [(560, 575, 34, 26), (470, 630, 40, 22), (240, 760, 44, 20), (700, 560, 30, 20), (800, 545, 34, 40), (850, 600, 40, 16), (1060, 590, 26, 34), (640, 560, 26, 24), (500, 720, 34, 26), (345, 740, 40, 20), (850, 520, 44, 60), (522, 520, 34, 46), (875, 470, 30, 22), (990, 540, 30, 26), (975, 585, 30, 20), (185, 745, 34, 24), (395, 655, 48, 24), (420, 752, 34, 26), (620, 500, 26, 18), (1095, 640, 26, 28), (300, 690, 30, 22), (840, 640, 40, 14)]
CRUSH = [(560, 655, 46, 42), (570, 735, 46, 40), (700, 520, 60, 28), (690, 600, 60, 30), (250, 797, 110, 12), (800, 615, 60, 12), (500, 560, 34, 18), (1040, 690, 40, 26), (1010, 512, 26, 12), (470, 585, 40, 14)]


TUNE = dict(size=1., crush=1., hug=.7, slope=.21, bend=.45, long=1., fan=1., mid=.85, little=.5, tiny=.35, hem=.8, lean=.30, lip=.03, ragged=1., mesh=.034, panel=.52, big=1., round=2., seam=.75, feet=.65, thin=1., steep=1., spread=.15, taut=.9)          # slope of the folds; how many soft bends, long, fan, middle, little and tiny folds; crumpled hem; hanging outwards; free edges; longest edge of a triangle


def bil(A, i, j):
    """value of a grid (row, column, ...) at column i, row j"""
    r, c = A.shape[:2]; i = np.clip(i, 0, c - 1.0001); j = np.clip(j, 0, r - 1.0001); a, b = i.astype(int), j.astype(int); u, v = i - a, j - b
    if A.ndim > 2: u, v = u[..., None], v[..., None]
    return (A[b, a] * (1 - u) + A[b, a + 1] * u) * (1 - v) + (A[b + 1, a] * (1 - u) + A[b + 1, a + 1] * u) * v


def normals(P):
    """outward normals of the smooth sheet, calmed over about 15 cm"""
    k_ = np.exp(-np.arange(-12, 13) ** 2 / 32.); k_ /= k_.sum(); gf = lambda a, *_, **__: np.apply_along_axis(lambda v: np.convolve(np.pad(v, 12, "edge"), k_, "valid"), 0, np.apply_along_axis(lambda v: np.convolve(np.pad(v, 12, "edge"), k_, "valid"), 1, a))          # 4 grid steps, without scipy (Blender's Python)
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); n = np.cross(du, dv); n *= np.sign((n[..., :2] * P[..., :2]).sum(-1) + 1e-9 + .3 * n[..., 2])[..., None]; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    for k in range(3): n[..., k] = gf(n[..., k], (4, 4), mode=("nearest", "nearest"))
    m = np.linalg.norm(n, axis=-1, keepdims=True); return np.where(m > 1e-9, n / np.maximum(m, 1e-9), (0., 0., 1.))          # where the sheet still lies folded flat on the ground it has no direction of its own: straight up


def calm(P, w=1.6):
    """takes the grain of the 3 cm grid out of the smooth sheet (without scipy)"""
    k = np.exp(-np.arange(-5, 6) ** 2 / (2 * w * w)); k /= k.sum(); Q = np.asarray(P, float)
    for ax in (0, 1): R = np.concatenate([np.repeat(np.take(Q, [0], ax), 5, ax), Q, np.repeat(np.take(Q, [-1], ax), 5, ax)], ax); n = Q.shape[ax]; Q = sum(c * np.take(R, np.arange(m, m + n), ax) for m, c in enumerate(k))
    return Q


class Sheet:
    def __init__(s, G):
        s.P = G["P"].astype(float); s.N = normals(s.P); s.S = G["UV"][0, :, 0]; s.V = G["UV"][..., 1]; s.nup = int(G["nup"]); s.rows, s.cols = s.P.shape[:2]; s.az = np.degrees(np.arctan2(s.P[s.rows // 2, :, 0], s.P[s.rows // 2, :, 1])) % 360; s.bark, s.baz, s.bz = G["bark"], G["baz"], G["bz"]; s.G, s.gx = G["g"], G["gx"]
        s.k = 3; s.fi, s.fj = np.arange(0, s.cols - 1 + 1e-6, 1 / s.k), np.arange(0, s.rows - 1 + 1e-6, 1 / s.k); s.floor = s.kept(G); s.h0 = np.zeros((s.rows, s.cols)); s.pin = np.zeros((s.rows, s.cols))

    def at(s, i, j, h=0.): h = np.asarray(h, float); return bil(s.P, i, j) + bil(s.N, i, j) * (h[..., None] if h.ndim else h)

    def ground(s, x, y): return bil(s.G, (np.asarray(x) - s.gx[0]) / .1, (np.asarray(y) - s.gx[0]) / .1)

    def inside(s, X):
        """how deep a point lies in bark or soil, metres (positive = inside)"""
        a = np.degrees(np.arctan2(X[..., 0], X[..., 1])) % 360; r = np.hypot(X[..., 0], X[..., 1]); B = np.concatenate([s.bark, s.bark[:, :1]], 1); b = bil(B, a / .16, (X[..., 2] - s.bz[0]) / .02); return np.maximum(b + .010 - r, s.ground(X[..., 0], X[..., 1]) + .004 - X[..., 2])

    def solid(s):
        """for every point of the smooth sheet: the height along the normal where bark or soil begins"""
        I, J = np.meshgrid(s.fi, s.fj); p, n = bil(s.P, I, J), bil(s.N, I, J); out = np.full(I.shape, -1.9)
        p, n = p.reshape(-1, 3), n.reshape(-1, 3); o = out.ravel(); left = np.arange(len(p))
        for h in np.arange(.40, -1.9, -.02):                                                   # from outside inwards, until it is hit
            m = s.inside(p[left] + n[left] * h) > 0; o[left[m]] = h + .02; left = left[~m]
            if not len(left): break
        out = o.reshape(I.shape)
        from scipy.ndimage import maximum_filter as mf, gaussian_filter as gf
        return np.maximum(gf(mf(out, 3), .8), out)

    def kept(s, G):
        """the floor of this grid, kept in a file beside it"""
        f = G.fid.name[:-4] + "_floor.npy" if getattr(G, "fid", None) is not None else ""
        if f and os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(G.fid.name): return np.load(f).astype(float)
        a = s.solid(); f and np.save(f, a.astype(np.float32)); return a

    def low(s, i, j): return bil(s.floor, np.asarray(i) * s.k, np.asarray(j) * s.k)

    def press(s, i, j, h, F, d=.005):
        """this layer lies on the ones below it: their upper side becomes the new floor. -> the places it covers"""
        old = s.floor; s.floor = np.full(old.shape, -9.)
        for _ in range(1):
            a, b, c = F.T; e = np.maximum.reduce([np.abs(i[a] - i[b]) + np.abs(j[a] - j[b]), np.abs(i[c] - i[b]) + np.abs(j[c] - j[b]), np.abs(i[a] - i[c]) + np.abs(j[a] - j[c])]); n = np.clip(np.ceil(e * s.k * 1.3).astype(int), 1, 60)
            for m in np.unique(n):
                q = n == m; u, v = np.meshgrid(np.arange(m + 1) / m, np.arange(m + 1) / m); k = u + v <= 1.0001; u, v = u[k], v[k]; w = 1 - u - v; A, B, C = a[q], b[q], c[q]; f = lambda x: x[A][:, None] * w + x[B][:, None] * u + x[C][:, None] * v
                x, y = np.rint(f(i) * s.k).astype(int).ravel(), np.rint(f(j) * s.k).astype(int).ravel(); ok = (x >= 0) & (y >= 0) & (x < s.floor.shape[1]) & (y < s.floor.shape[0]); np.maximum.at(s.floor, (y[ok], x[ok]), f(h).ravel()[ok] + d)
        got = s.floor > -8; s.floor = np.maximum(old, s.floor); return got


def pixel_map(s, c, E):
    """photo pixels -> (column, row) of the smooth sheet, for the side the camera sees"""
    import trunk_foilcam as C; from scipy.interpolate import LinearNDInterpolator as L, NearestNDInterpolator as Q
    J, I = np.mgrid[0:s.rows, 0:s.cols]; X = s.P.reshape(-1, 3); px, z = C.project(X, c, E); d = E - X; d /= np.linalg.norm(d, axis=1, keepdims=True); ok = (z > 1) & ((s.N.reshape(-1, 3) * d).sum(1) > .02) & (px[:, 0] > -200) & (px[:, 0] < 1500); v = np.stack([I.ravel(), J.ravel()], 1).astype(float)[ok]; f, g = L(px[ok], v), Q(px[ok], v)
    def to(p): p = np.atleast_2d(np.asarray(p, float)); a = f(p); b = g(p); return np.where(np.isfinite(a), a, b)
    return to


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def value_noise(X, scale, seed):
    """soft random values 0..1 over points in space"""
    q = X / scale; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); o = 0
    for k in range(8):
        d = np.array([k & 1, k >> 1 & 1, k >> 2 & 1]); a = i + d; n = (a[:, 0] * 73856093 ^ a[:, 1] * 19349663 ^ a[:, 2] * 83492791 ^ seed * 2654435761) & 0xffffffff; n = (n ^ n >> 15) * 2246822519 & 0xffffffff; n = (n ^ n >> 13) * 3266489917 & 0xffffffff; o = o + (n ^ n >> 16) / 4294967296. * np.where(d, f, 1 - f).prod(1)
    return o


class Look:
    """how finely and in which direction the foil is folded at a point (in space)"""
    def __init__(s, sh, to, extra=None):
        p3 = lambda q: (lambda a: sh.at(a[:, 0], a[:, 1]))(to(q)); m = .0092; s.fans = [(p3((x, y))[0], r * m, w) for x, y, r, w in FANS]; s.lines = [(lambda a: (a[0], a[1]))(p3([a, b])) for a, b in LINES]; s.calm = [(p3((x, y))[0], (a + b) / 2 * m, a / b) for x, y, a, b in CALM]; s.crush = [(p3((x, y))[0], (a + b) / 2 * m, a / b) for x, y, a, b in CRUSH]

    def zone(s, X, L):
        o = np.zeros(len(X))
        for c, r, k in L: d = X - c; e = np.hypot(np.hypot(d[:, 0], d[:, 1]) / math.sqrt(k), d[:, 2] * math.sqrt(k)) / r; o = np.maximum(o, 1 - ss(.75, 1.15, e))
        return o

    def __call__(s, X):
        """-> size of the facets across the folds, direction, how long they are along it, calm, crushed"""
        T = np.zeros((len(X), 3)); W = np.full(len(X), .02); size = TUNE["size"] * .062 * 5. ** value_noise(X, .60, 5) * 1.5 ** (value_noise(X, .21, 6) - .5); near = np.full(len(X), 9.)
        for c, r, w in s.fans:
            d = X - c; e = np.linalg.norm(d, axis=1) + 1e-6; k = w * np.exp(-(e / r) ** 2) * 3.; t = d / e[:, None]; t *= np.sign((t * T).sum(1) + 1e-12)[:, None]; T += t * k[:, None]; W += k; near = np.where(k > .6, np.minimum(near, .018 + .20 * e), near)
        for a, b in s.lines:
            t = b - a; L = np.linalg.norm(t); t = t / L; u = np.clip((X - a) @ t, 0, L); e = np.linalg.norm(X - a - u[:, None] * t, axis=1); k = 1.6 * np.exp(-(e / .22) ** 2); g = np.sign((t * T).sum(1) + 1e-12); T += t * (k * g)[:, None]; W += k
        l = np.linalg.norm(T, axis=1); st = np.clip(l / W, 0, 1) * ss(.05, .8, l); long = 1.25 + 6. * st; c = s.zone(X, s.calm) * (1 - .4 * st); q = s.zone(X, s.crush) * (1 - c); size = size * (1 - c) + .55 * c; size = size * (1 - q) + np.minimum(size, .055 * TUNE["crush"]) * q; size = np.minimum(size, near); return size, T / (l[:, None] + 1e-9), long, c, q


def jit(f):
    import numba; return numba.njit(cache=True, fastmath=True)(f)


# a fold (one row of K): 0-2 middle, 3-5 along, 6-8 across, 9 10 lengths, 11 12 widths, 13 height, 14-16 outwards, 17 how much it widens, 18 how it curves, 19 shape of the flanks, 20 21 how it ends (1 = in a point, 0 = fades out), 22 sharp crest, 23 sharp feet too
def _lift(X, K):
    o = np.zeros(len(X))
    for i in range(len(X)):
        for k in range(len(K)):
            c = K[k]; dx, dy, dz = X[i, 0] - c[0], X[i, 1] - c[1], X[i, 2] - c[2]; s = dx * c[3] + dy * c[4] + dz * c[5]; L = c[10] if s > 0 else c[9]; u = abs(s) / L
            if u >= 1 or abs(dx * c[14] + dy * c[15] + dz * c[16]) > .5: continue
            d = dx * c[6] + dy * c[7] + dz * c[8] - c[18] * s * s; w = 1 + c[17] * s / L; v = abs(d) / ((c[12] if d > 0 else c[11]) * w)
            if v >= 1: continue
            e = c[21] if s > 0 else c[20]; o[i] += c[13] * w * ((1 - u ** 5) if e > .5 else (1 - u * u) ** 1.5) * ((1 - v) ** c[19] if c[22] > .5 else (1 - v * v) ** 2)
    return o


def _cross(P, Q, K, eps):
    """for every edge: where it crosses the first sharp crest (0 = nowhere)"""
    n = len(P); out = np.zeros(n)
    for e in range(n):
        px, py, pz, qx, qy, qz = P[e, 0], P[e, 1], P[e, 2], Q[e, 0], Q[e, 1], Q[e, 2]; l = math.sqrt((px - qx) ** 2 + (py - qy) ** 2 + (pz - qz) ** 2)
        if l < 2.2 * eps: continue
        mx, my, mz = (px + qx) / 2, (py + qy) / 2, (pz + qz) / 2
        for k in range(len(K)):
            c = K[k]
            if c[22] < .5: continue
            dx, dy, dz = mx - c[0], my - c[1], mz - c[2]; R = max(c[9], c[10]) + l / 2
            if dx * dx + dy * dy + dz * dz > R * R or abs(dx * c[14] + dy * c[15] + dz * c[16]) > .5: continue
            s0 = (px - c[0]) * c[3] + (py - c[1]) * c[4] + (pz - c[2]) * c[5]; s1 = (qx - c[0]) * c[3] + (qy - c[1]) * c[4] + (qz - c[2]) * c[5]; d0 = (px - c[0]) * c[6] + (py - c[1]) * c[7] + (pz - c[2]) * c[8] - c[18] * s0 * s0; d1 = (qx - c[0]) * c[6] + (qy - c[1]) * c[7] + (qz - c[2]) * c[8] - c[18] * s1 * s1; f = 0.
            for m in range(3 if c[23] > .5 else 1):
                a0, a1 = d0, d1
                if m > 0: wd = c[12] if m == 1 else -c[11]; a0 = d0 - wd * (1 + c[17] * s0 / (c[10] if s0 > 0 else c[9])); a1 = d1 - wd * (1 + c[17] * s1 / (c[10] if s1 > 0 else c[9]))
                if a0 * a1 >= 0: continue
                f = a0 / (a0 - a1); t = s0 + (s1 - s0) * f; lim = .96 if m == 0 else .8
                if f <= eps / l or f >= 1 - eps / l or t > lim * c[10] or t < -lim * c[9]: f = 0.; continue
                break
            if f > 0: out[e] = f; break
    return out


def _on(P, Q, K, tol):
    """does an edge run along a sharp crest?"""
    out = np.zeros(len(P), np.bool_)
    for e in range(len(P)):
        for k in range(len(K)):
            c = K[k]
            if c[22] < .5: continue
            ok = False
            for m in range(3 if c[23] > .5 else 1):
                ok = True
                for f in (0., .5, 1.):
                    x, y, z = P[e, 0] + (Q[e, 0] - P[e, 0]) * f - c[0], P[e, 1] + (Q[e, 1] - P[e, 1]) * f - c[1], P[e, 2] + (Q[e, 2] - P[e, 2]) * f - c[2]; s = x * c[3] + y * c[4] + z * c[5]; w = 1 + c[17] * s / (c[10] if s > 0 else c[9]); d = x * c[6] + y * c[7] + z * c[8] - c[18] * s * s - (0. if m == 0 else c[12] * w if m == 1 else -c[11] * w)
                    if not (-c[9] < s < c[10] and abs(d) < tol and abs(x * c[14] + y * c[15] + z * c[16]) < .5): ok = False; break
                if ok: break
            if ok: out[e] = True; break
    return out


def _fine(X, K, most, least):
    """how long an edge may be here: short where narrow folds have to be drawn"""
    o = np.full(len(X), most)
    for i in range(len(X)):
        for k in range(len(K)):
            c = K[k]; w = min(c[11], c[12]) if c[22] > .5 else (c[11] + c[12]) / 3
            if w / 1.8 >= o[i]: continue
            dx, dy, dz = X[i, 0] - c[0], X[i, 1] - c[1], X[i, 2] - c[2]; s = dx * c[3] + dy * c[4] + dz * c[5]
            if s > c[10] or s < -c[9]: continue
            d = dx * c[6] + dy * c[7] + dz * c[8] - c[18] * s * s
            if -1.1 * c[11] < d < 1.1 * c[12] and abs(dx * c[14] + dy * c[15] + dz * c[16]) < .5: o[i] = max(w / 1.8, least)
    return o


def halve(F, n, r):
    """triangles F with new points n on their edges (-1 = none), r: which edge first"""
    k3 = (n >= 0).sum(1); out = [F[k3 == 0]]; g = F[k3 > 0]; r = np.where(n >= 0, r, -1)[k3 > 0]; n = n[k3 > 0]; s0 = r.argmax(1); ro = np.stack([s0, (s0 + 1) % 3, (s0 + 2) % 3], 1); T = np.take_along_axis(g, ro, 1); n = np.take_along_axis(n, ro, 1); A_, B_, C_ = T.T; p, q1, r1 = n.T
    for first, (x, y, zc, e) in ((True, (A_, p, C_, r1)), (False, (p, B_, C_, q1))):
        no = e < 0; out.append(np.stack([x, y, zc], 1)[no]); w = ~no
        out += [np.stack([x, y, e], 1)[w], np.stack([e, y, zc], 1)[w]] if first else [np.stack([x, y, e], 1)[w], np.stack([x, e, zc], 1)[w]]
    return np.concatenate(out)


def edges(F, n):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E.sort(1); _, first, inv, cnt = np.unique(E[:, 0].astype(np.int64) * n + E[:, 1], return_index=True, return_inverse=True, return_counts=True); return E[first], inv.reshape(3, -1).T, cnt


def split(sh, i, j, F, rim, X, where, rounds=80):
    """splits edges at where(a, b) (0 = not) until nothing is left to split; X: places in space, panels stay taut"""
    done = []
    for _ in range(rounds):
        E, I, cnt = edges(F, len(i)); A, B = E.T; f = where(X[A], X[B]); k = np.nonzero(f > 0)[0]
        if not len(k): break
        new = np.full(len(A), -1); new[k] = len(i) + np.arange(len(k)); fk = f[k]; ii, jj = i[A[k]] * (1 - fk) + i[B[k]] * fk, j[A[k]] * (1 - fk) + j[B[k]] * fk; i, j = np.r_[i, ii], np.r_[j, jj]; X = np.concatenate([X, X[A[k]] * (1 - fk[:, None]) + X[B[k]] * fk[:, None]]); rim = np.r_[rim, (cnt[k] == 1) & rim[A[k]] & rim[B[k]]]
        n = new[I]; need = (n >= 0).any(1); done.append(F[~need]); L = np.linalg.norm(X[A] - X[B], axis=1); F = halve(F[need], n[need], L[I][need])
    done.append(F); return i, j, np.concatenate(done), rim, X


SPARSE = dict(toe=(.75, .22, .12), hood3=(.8, .5, .5), peak5=(.7, .35, .3), low6=(.8, .5, .5), out8=(.8, .5, .4), dark7=(.9, .7, .6))          # how many middle, little and tiny folds a sheet has beside the others


def folds(sh, look, X, F, seed, name, joints):
    """the folds of one sheet. Each has one sharp, slightly curved crest and flanks that bend and run out softly; broad soft bends give the panels between them their running reflection"""
    rg = np.random.default_rng(seed); a, b, c = X[F[:, 0]], X[F[:, 1]], X[F[:, 2]]; cr = np.cross(b - a, c - a); ar = np.linalg.norm(cr, axis=1) / 2; O = []; ring = name == "ring"; tape = name.startswith("tape"); mid_, little_, tiny_ = SPARSE.get(name, (1., 1., 1.)); cen = (a + b + c) / 3
    U = lambda q, r=.35: (lambda e: (e.min() < r, cr[e.argmin()] / (2 * ar[e.argmin()] + 1e-12)))(np.linalg.norm(cen - q, axis=1))
    def add(c, nn, t, L, W, sl, skew=(.25, 1.), low=0., sharp=1., tau=None, ends=None, p=None, one=None, bow=.09):
        c, nn, t = (np.atleast_2d(q) for q in (c, nn, t)); k = len(c); L, W, sl = (np.broadcast_to(q, k).astype(float) for q in (L, W, sl)); t = t - nn * (t * nn).sum(1)[:, None]; t = t / (np.linalg.norm(t, axis=1)[:, None] + 1e-9); d = np.cross(nn, t); u = rg.uniform(*skew, k); g = rg.random(k) < .5; W1, W2 = np.where(g, W * u, W * (2 - u)), np.where(g, W * (2 - u), W * u); v = rg.uniform(.5, 1.5, k); foot = (rg.random(k) < TUNE["feet"]) * float(sharp); p = np.where(foot > .5, 1.03, rg.uniform(1.15, 1.8, k)) if p is None else np.full(k, p)
        if ends is None: ends = (rg.random((k, 2)) < .62).astype(float)
        hi = np.minimum(sl * W * (2 - u) / p * 1.35, .85 * W * u / p) if sharp else sl * W * .75; sg = np.where(rg.random(k) < .5 + .42 * np.asarray(low), 1., -1.) if one is None else one; tau = rg.uniform(-.6, .6, k) if tau is None else np.full(k, tau); L1, L2 = (L * v, L * (2 - v)) if one is None else (L, L)
        O.append(np.column_stack([c, t, d, L1, L2, W1, W2, hi * sg, nn, tau, rg.normal(0, bow, k) / np.maximum(L1, L2) / 1., p, np.broadcast_to(ends, (k, 2)), np.full(k, sharp), foot]))
    def spots(n): f = rg.choice(len(F), n, p=ar / ar.sum()); u, v = rg.random(n), rg.random(n); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]; return a[f] + (b - a)[f] * u[:, None] + (c - a)[f] * v[:, None], cr[f] / (2 * ar[f][:, None] + 1e-12)
    A = ar.sum()
    if tape: return np.zeros((0, 24))
    # broad soft bends: every panel is a sheet bent in one direction
    n = int(TUNE["bend"] * 1.5 * A / (2 * .75 * .75 / 5.)) + 1; C_, nn = spots(n); _, t, long, calm, _ = look(C_); st = (long - 1.25) / 6; z = rg.normal(size=(n, 3)); z /= np.linalg.norm(z, axis=1)[:, None]; L = rg.uniform(.45, 1.15, n); add(C_, nn, t * st[:, None] + z * (1.05 - st)[:, None] * .5, L, L / rg.uniform(3.5, 6.5, n), TUNE["slope"] * rg.uniform(.3, .8, n) * (1 - .35 * calm), sharp=0., bow=.05)
    E, I_, cnt = edges(F, len(X)); of = np.zeros((len(E), 3)); np.add.at(of, I_.ravel(), np.repeat(cr, 3, 0)); l = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1); m = (X[E[:, 0]] + X[E[:, 1]]) / 2; g = np.nonzero((cnt == 2) & (l > .22) & (rg.random(len(E)) < TUNE["seam"] * (1 - .4 * look(m)[3])))[0]
    if len(g): k = len(g); add(m[g], of[g] / np.linalg.norm(of[g], axis=1)[:, None], X[E[g, 1]] - X[E[g, 0]], l[g] / 2 * rg.uniform(.9, 1.05, k), l[g] * rg.uniform(.12, .38, k), TUNE["slope"] * rg.uniform(.7, 1.9, k), (.3, 1.), one=rg.choice([-1., 1.], k), tau=0., bow=.05)          # creases along the seams of the taut panels: they meet in its tension points
    if not ring:
        for p_, q_ in look.lines:                                                              # the long pulled folds of the photograph
            m = (p_ + q_) / 2; ok, fn = U(m, .45)
            if not ok: continue
            l = np.linalg.norm(q_ - p_); n = max(1, int(round(3 * TUNE["long"]))); u = rg.uniform(.3, .7, n); t = (q_ - p_) / l; w = np.cross(fn, t); add(p_ + (q_ - p_) * u[:, None] + w * rg.normal(0, TUNE["spread"], n)[:, None], np.repeat(fn[None], n, 0), t + rg.normal(0, .05, n)[:, None] * w, l * rg.uniform(.35, .65, n), rg.uniform(.07, .17, n) * TUNE["thin"], rg.uniform(.28, .5, n) * TUNE["steep"], (.25, .8), bow=.03)
        for h_, r, w_ in look.fans:                                                            # creases meet in a point and run out from it
            ok, fn = U(h_)
            if not ok: continue
            n = int(round((6 + 6 * w_) * TUNE["fan"])); e1 = np.cross(fn, [0, 0, 1.]); e1 /= np.linalg.norm(e1) + 1e-9; e2 = np.cross(fn, e1); an = (np.arange(n) + rg.uniform(-.32, .32, n)) / n * 2 * math.pi; t = np.cos(an)[:, None] * e1 + np.sin(an)[:, None] * e2; L = r * rg.uniform(.35, .75, n); add(h_ + t * L[:, None], np.repeat(fn[None], n, 0), t, L, L * .95 * math.pi / n * rg.uniform(.7, 1.2, n), rg.uniform(.22, .42, n), (.45, 1.), tau=.86, ends=(1., 0.), p=1.15, one=1., bow=.05)
        for p_, q_ in joints:                                                                  # the doubled hem along a straight joint
            l = np.linalg.norm(q_ - p_); ok, fn = U((p_ + q_) / 2, .5)
            if ok: add((p_ + q_) / 2, fn, q_ - p_, l / 2, .045, .22, (.4, .5), one=1., tau=0., ends=(1., 1.), p=1.1, bow=.003)
    for lo, hi, cover, asp, sl in ((.30, .85, .22 * TUNE["mid"] * mid_, (2.6, 5.), 1.35), (.12, .30, .28 * TUNE["little"] * little_, (2., 4.), 1.5), (.05, .12, .13 * TUNE["tiny"] * tiny_, (1.6, 3.2), 1.6)):
        if ring and lo < .2: break
        n = int(cover * 4 * A / (2 * (lo * hi) / np.mean(asp))) + 1; C_, nn = spots(n); _, t, long, calm, crush = look(C_); low = (1 - ss(.05, .17, C_[:, 2] - sh.ground(C_[:, 0], C_[:, 1]))) * (not ring); crush = np.maximum(crush, TUNE["hem"] * low); calm = calm * (1 - low); st = (long - 1.25) / 6; dens = value_noise(C_, .55, 5) ** 2 * 3. if lo < .2 else np.ones(n)
        dens = dens * (1 - calm * (.80 if lo > .2 else .97)); dens = np.maximum(dens, crush * TUNE["crush"] * (0. if lo > .2 else 1.2 if lo > .1 else 2.2)); keep = rg.random(n) < dens / 4; C_, nn, t, st, low = C_[keep], nn[keep], t[keep], st[keep], low[keep]; k = len(C_)
        if not k: continue
        z = rg.normal(size=(k, 3)); z /= np.linalg.norm(z, axis=1)[:, None]; t = t * st[:, None] + z * (1.02 - st)[:, None] * .6; L = np.exp(rg.uniform(math.log(lo), math.log(hi), k)); W = L / rg.uniform(*asp, k) / (1 + .8 * st); L = L * (1 + .5 * st); n0 = len(O); add(C_, nn, t, L, W, TUNE["slope"] * sl * np.exp(rg.normal(0, .4, k)) * (1 + .6 * low), low=low)
        q = O[n0]                                                                              # two thirds start where another one ends
        for m in range(1, k):
            if rg.random() < .62:
                g = q[rg.integers(max(0, m - 40), m)]; e = g[0:3] + g[3:6] * (g[10] if rg.random() < .5 else -g[9])
                if np.linalg.norm(e - q[m, 0:3]) < 4 * lo + .35: q[m, 0:3] = e + q[m, 3:6] * q[m, 9]; q[m, 20] = 1.
    O = np.concatenate(O); return O[np.argsort(-(O[:, 9] + O[:, 10]))]


def smax(a, b, r): return (a + b + np.sqrt((a - b) ** 2 + r * r)) / 2


def sheet(sh, to, look, name, poly, seed, idx):
    """one sheet of foil -> column, row, height of its points, triangles, points on its edge, edges that stay sharp"""
    global _cross, _lift, _on, _fine
    if not hasattr(_cross, "py_func"): _cross, _lift, _on, _fine = jit(_cross), jit(_lift), jit(_on), jit(_fine)
    from scipy.ndimage import maximum_filter as mf, gaussian_filter as gf; from scipy.spatial import cKDTree
    ring, tape = name == "ring", name.startswith("tape"); ij, F, rim, joints = cut(sh, to, name, poly, seed, look, idx); i, j = ij.T.copy(); rg = np.random.default_rng(seed + 7)
    keep = sh.floor; sh.floor = env = gf(mf(keep, 9 if ring else 5), 3. if ring else 1.6); most = .085 if ring else .022 if tape else TUNE["mesh"]; far = gf(mf(keep, 31), 5); pin = bil(sh.pin, i, j)
    # tension points: between them the foil is taut
    X = sh.at(i, j, bil(sh.h0, i, j)); calm = look(X)[3]; hc = np.maximum(bil(sh.h0, i, j) + rg.choice([-1., 1.], len(i)) * rg.uniform(.012, .06, len(i)) * TUNE["big"] * (1 - .6 * calm) * (1 - pin), np.where(pin > .4, sh.low(i, j), bil(far, i * sh.k, j * sh.k)) + .008); hc = np.where(tape, sh.low(i, j) + .005, hc); X = sh.at(i, j, hc); K = folds(sh, look, X, F, seed + 50, name, joints)
    def big(a, b):
        L = np.linalg.norm(b - a, axis=1); m = (a + b) / 2; az = np.degrees(np.arctan2(m[:, 0], m[:, 1])) % 360; lim = _fine(m, K, most, .015) if len(K) and not ring else np.full(len(m), most); lim = np.where((az < 96) | (az > 256), np.maximum(lim, .085), lim); return np.where(L > lim, .5, 0.)
    i, j, F, rim, X = split(sh, i, j, F, rim, X, big, 24)
    if len(K): i, j, F, rim, X = split(sh, i, j, F, rim, X, lambda a, b: _cross(a, b, K, .003))
    base = ((X - sh.at(i, j)) * bil(sh.N, i, j)).sum(1)
    if not tape:
        from scipy.sparse import coo_matrix; e_ = edges(F, len(i))[0]; M_ = coo_matrix((np.ones(2 * len(e_)), (np.r_[e_[:, 0], e_[:, 1]], np.r_[e_[:, 1], e_[:, 0]])), (len(i), len(i))).tocsr(); dg = np.maximum(np.asarray(M_.sum(1)).ravel(), 1)
        Xs = X
        for _ in range(int(TUNE["round"])): Xs = .4 * Xs + .6 * (M_ @ Xs) / dg[:, None]
        base = ((Xs - sh.at(i, j)) * bil(sh.N, i, j)).sum(1)          # the seams of the taut panels are rounded a little
    pin = bil(sh.pin, i, j); lo = sh.low(i, j)
    if tape: h = lo + .005
    else: h = smax(base, lo + .010, .012); h = smax(h + (_lift(X, K) if len(K) else 0.) * (1 - .7 * pin), lo + .004, .010)
    if not ring and not tape:                                                                  # free edges rest on the sheet below
        R = X[rim]; above = X[:, 2] - sh.ground(X[:, 0], X[:, 1]); d, _ = cKDTree(R).query(X, distance_upper_bound=.14); w = 1 - ss(.0, .13, np.where(np.isfinite(d), d, 9.)); lip = .004 + TUNE["lip"] * value_noise(X, .22, seed) ** 2; w = w * ss(.10, .30, above) * (h - lo < .40); h = h * (1 - w) + (lo + lip) * w
    sh.floor = keep; E, I, cnt = edges(F, len(i)); on = _on(X[E[:, 0]], X[E[:, 1]], K, .0036) if len(K) else np.zeros(len(E), bool); return i, j, h, F, rim, E[on & (cnt == 2)], len(K)


def cut(sh, to, name, poly, seed, look, layer):
    """a sheet from its outline: points on the cut edge and a few inside, joined to large triangles"""
    from scipy.spatial import Delaunay; import cv2
    rg = np.random.default_rng(seed); C = to(poly) if name != "ring" else np.array(poly, float); Q = []; J = []; plain = name == "ring" or name.startswith("tape")
    loc = lambda c: np.stack([np.interp(c[:, 0], np.arange(sh.cols), sh.S), bil(sh.V, c[:, 0], c[:, 1])], 1); hi_ = lambda q: (lambda x: x[:, 2] - sh.ground(x[:, 0], x[:, 1]))(sh.at(q[:, 0], q[:, 1]))
    K = loc(C); n = len(C)
    for a in range(n):
        b = (a + 1) % n; L = np.hypot(*(K[b] - K[a])); m = max(1, int(round(L / .42))); f = np.sort(np.r_[0, (np.arange(1, m) + rg.uniform(-.3, .3, m - 1)) / m]); q = C[a] * (1 - f[:, None]) + C[b] * f[:, None]; nrm = C[b] - C[a]; q[1:] += np.array([-nrm[1], nrm[0]]) / (np.hypot(*nrm) + 1e-9) * rg.normal(0, .10, m - 1)[:, None]
        if not plain: g = 1 - ss(.10, .30, hi_(q)); q[:, 1] = np.clip(q[:, 1] + g * rg.normal(0, 1.5 * TUNE["ragged"], len(q)), 0, sh.rows - 1.01)          # the lower edge is ragged
        if not plain and L > .5 and hi_(np.stack([C[a], C[b]])).min() > .25 and bil(sh.pin, *((C[a] + C[b]) / 2)[:, None]).max() < .5:
            o = C.mean(0) - (C[a] + C[b]) / 2; o = o / np.hypot(*o) * 1.6; e = np.stack([C[a] + o, C[b] + o]); x = sh.at(e[:, 0], e[:, 1], bil(sh.h0, e[:, 0], e[:, 1])); J.append((x[0], x[1]))
        Q.append(q)
    R = np.concatenate(Q); ol = loc(R).astype(np.float32); depth = lambda p: cv2.pointPolygonTest(ol, (float(p[0]), float(p[1])), True); lo, hi = loc(R).min(0), loc(R).max(0); inn = []
    for _ in range(int(60 * np.prod(hi - lo) / .16) + 200):                                    # a few points inside
        p = rg.uniform(lo, hi)
        if depth(p) > .12 and all((p[0] - o[0]) ** 2 + (p[1] - o[1]) ** 2 > TUNE["panel"] ** 2 for o in inn): inn.append(p)
    inn = np.array(inn).reshape(-1, 2); ii = np.interp(inn[:, 0], sh.S, np.arange(sh.cols)); jj = np.array([np.interp(v, (lambda c: sh.V[:, c])(int(round(a))), np.arange(sh.rows)) for a, v in zip(ii, inn[:, 1])]) if len(inn) else np.zeros(0)
    ij = np.concatenate([R, np.stack([ii, jj], 1)]); k = loc(ij); F = Delaunay(k).simplices; F = F[[depth(p) > 0 for p in k[F].mean(1)]]; a, b, c = (k[F[:, x]] for x in range(3)); ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); F = F[np.abs(ar) > 1e-4]; ar = ar[np.abs(ar) > 1e-4]; F = np.where((ar < 0)[:, None], F[:, [0, 2, 1]], F)
    rim = np.arange(len(ij)) < len(R); u = np.unique(F); mp = np.full(len(ij), -1); mp[u] = np.arange(len(u)); return ij[u], mp[F], rim[u], J


def hands(D):
    """places the foil has to meet: palms, tip of the pole, tip of the red rod (metres in space)"""
    P = []
    g = lambda n: D[n]; near = lambda v, k: v[np.argsort(np.hypot(v[:, 0], v[:, 1]))[:k]]
    for k, n in ((3, "gloves"), (4, "gloves"), (5, "skin")):
        v = g(f"o{k}_folk21_{k}_{n}")
        if k == 5: r = np.hypot(v[:, 0], v[:, 1]); v = v[(v[:, 2] < g("o5_folk21_5_hat")[:, 2].min() - .12) | (v[:, 2] > g("o5_folk21_5_hat")[:, 2].max() + .02) | (r < np.quantile(r, .25))]
        from scipy.cluster.vq import kmeans2
        c, l = kmeans2(v[:, :3].astype(float), 2, seed=1, minit="++")
        for m in range(2): P.append((f"{k}{'ab'[m]}", near(v[l == m], 60).mean(0)))
    P.append(("pole", near(g("o1_folk21_1_pole_end"), 10).mean(0))); P.append(("rod", near(g("o4_folk21_4_pole_end"), 10).mean(0))); return P


def locate(sh, X):
    """column, row and height along the normal of a point in space"""
    J, I = np.mgrid[0:sh.rows, 0:sh.cols]; o = []
    for x in np.atleast_2d(X):
        a = math.degrees(math.atan2(x[0], x[1])) % 360; r = math.hypot(x[0], x[1]); d = np.abs(sh.az - a); w = np.hypot(sh.P[..., 0], sh.P[..., 1]); q = ((sh.P - x) ** 2).sum(-1); n = (np.cross(sh.P - x, sh.N) ** 2).sum(-1); q = np.where(np.abs(q - n) < 1.2 ** 2, n, 1e9); k = np.unravel_index(q.argmin(), q.shape); i, j = float(k[1]), float(k[0])
        for _ in range(12):                                                                  # Newton on the two directions along the sheet
            f = lambda i, j: x - sh.at(np.array([i]), np.array([j]))[0]; nn = bil(sh.N, np.array([i]), np.array([j]))[0]; e = f(i, j); e = e - nn * (e @ nn); du = (f(i, j) - f(i + .5, j)) * 2; dv = (f(i, j) - f(i, j + .5)) * 2; s = np.linalg.lstsq(np.stack([du, dv], 1), e, rcond=None)[0]; i = float(np.clip(i + np.clip(s[0], -3, 3), 0, sh.cols - 1.01)); j = float(np.clip(j + np.clip(s[1], -3, 3), 0, sh.rows - 1.01))
        nn = bil(sh.N, np.array([i]), np.array([j]))[0]; o.append((i, j, float((x - sh.at(np.array([i]), np.array([j]))[0]) @ nn)))
    return np.array(o)


def room(D, clear=.028, slope=.75):
    """how far out the foil may stand so that nobody is in it: metres from the axis over compass (.2 degrees) and height (2 cm); it gives way softly round hands and boots"""
    from scipy.ndimage import grey_erosion
    M = np.full((230, 900), 60.)                                                               # compass 80 to 260
    for q in D.files:
        if q[0] == "o" and q[1].isdigit(): x = D[q].astype(float); i = ((np.degrees(np.arctan2(x[:, 0], x[:, 1])) % 360 - 80) / .2).astype(int); j = ((x[:, 2] + 1.2) / .02).astype(int); g = (i >= 0) & (i < 900) & (j >= 0) & (j < 230); np.minimum.at(M, (j[g], i[g]), np.hypot(x[g, 0], x[g, 1]))
    n = 24; y, x = np.mgrid[-n:n + 1, -n:n + 1]; e = np.hypot(y * .02, x * .0175); near = grey_erosion(M, structure=-slope * np.maximum(e - .025, 0), mode="nearest"); import cv2
    c = np.minimum.reduceat(np.minimum.reduceat(M, np.arange(0, 230, 4), 0), np.arange(0, 900, 4), 1); e = np.hypot(y * .08, x * .07); far = grey_erosion(c, structure=-1. * np.maximum(e - .06, 0), mode="nearest"); far = cv2.resize(far, (900, 232), interpolation=cv2.INTER_LINEAR)[:230]; o = np.where(near < 50, np.minimum(near, far + .05), far) - clear
    for j in range(86, 230): o[j] = np.minimum(o[j], o[j - 1] - .15 * .02)                       # nowhere farther out than below: no overhang
    return o          # close by exactly, farther out (to 1.7 m) coarsely


def make(grid, crew, out, seed=1, plan="", say=True):
    import trunk_foilcam as C
    t0 = time.time(); G = np.load(grid); D = np.load(crew, allow_pickle=True); sh = Sheet(G); c, E = C.fit(crew, say); to = pixel_map(Sheet(np.load(plan)) if plan else sh, c, E); look = Look(sh, to); print("sheet", sh.rows, sh.cols, round(time.time() - t0, 1), "s")
    # man 5 stands far from the tree: there the sheet rises from between his boots, almost upright, to his palms and then leans back to the bark. The smooth sheet itself is moved, straight away from the axis
    sh.P = calm(sh.P); P0 = sh.P.copy(); R = np.hypot(P0[..., 0], P0[..., 1]); rad = P0[..., :2] / R[..., None]; gz = P0[sh.rows - sh.nup, :, 2]; hz = P0[..., 2] - gz[None]; pr = np.interp(hz, [0, .6, 1.2, 1.8, 2.2, 3.1] if plan else [0, .6, 1.2, 1.8, 2.15, 2.6], [5.43, 5.32, 5.205, 5.13, 4.70 if plan else 4.75, 3.7]); da = (sh.az - 140.8 + 180) % 360 - 180; k5 = np.where(np.abs(da) < 5, 1, np.exp(-((np.abs(da) - 5) / np.where(da > 0, 14. if plan else 8., 6.5)) ** 2)); sh.P = P0.copy(); sh.P[..., :2] += rad * (np.maximum(pr - R, 0) * k5[None])[..., None]; sh.N = normals(sh.P); f_ = grid[:-4] + "_floor6.npy"
    if os.path.exists(f_) and np.load(f_).shape == sh.floor.shape: sh.floor = np.load(f_).astype(float)
    else: sh.floor = sh.solid(); np.save(f_, sh.floor.astype(np.float32))
    # the sheet stands out to where the hands are
    H = hands(D); X = np.array([p for _, p in H]); q = locate(sh, X); K = np.stack([np.interp(q[:, 0], np.arange(sh.cols), sh.S), bil(sh.V, q[:, 0], q[:, 1])], 1); want = q[:, 2] - .024 * np.array([0 if n in ("pole", "rod") else 1 for n, _ in H])
    if say: [print("  hand", n, "compass", round(math.degrees(math.atan2(x[0], x[1])) % 360, 1), "z", round(float(x[2]), 2), "is", round(float(a[2]), 3), "m outside the smooth sheet") for (n, x), a in zip(H, q)]
    want = want.copy(); sg = np.array([.38, .40]); ker = lambda A, B: np.exp(-(((A[:, None] - B[None]) / sg) ** 2).sum(-1)); w = np.linalg.solve(ker(K, K) + .08 * np.eye(len(K)), want); kk = np.stack([np.broadcast_to(sh.S, sh.V.shape).ravel(), sh.V.ravel()], 1); sh.h0 = sh.h0 + np.clip((ker(kk, K) @ w).reshape(sh.V.shape), -.35, .40) * np.clip(sh.V / .25, 0, 1)
    # it hangs from its outermost places and runs outwards to the soil: no overhang
    X_ = sh.P + sh.N * sh.h0[..., None]; r_ = np.hypot(X_[..., 0], X_[..., 1]); z_ = X_[..., 2]; q_ = r_.copy()
    for a in range(sh.rows - 2, -1, -1): q_[a] = np.where((z_[a] - gz > -.05) & (z_[a + 1] - gz < (2.4 if plan else 2.0)), np.maximum(r_[a], q_[a + 1] + TUNE["lean"] * np.clip(z_[a + 1] - z_[a], 0, .1)), r_[a])
    from scipy.ndimage import gaussian_filter as gf_; add_ = np.maximum(q_ - r_, 0) / np.clip((sh.N[..., :2] * rad).sum(-1), .35, 1); say and print("  leaned out by up to", round(float(add_.max()), 2), "m"); sh.h0 = sh.h0 + np.minimum(gf_(add_, 2), .6) * (1 - ss(166, 178, sh.az))[None]
    # on the long left slope it lies close on roots and trunk
    from scipy.ndimage import maximum_filter as mf_; e_ = gf_(mf_(sh.floor, 21), 9); J_, I_ = np.mgrid[0:sh.rows, 0:sh.cols]; e_ = bil(e_, I_ * sh.k, J_ * sh.k) + .03; sh.h0 = sh.h0 - TUNE["hug"] * (.45 * ss(166, 182, sh.az) + .55 * ss(184, 196, sh.az))[None] * np.maximum(gf_(sh.h0 - e_, 1.5), 0)
    # close to the bark along the upper edge
    tl = to(TOPLINE); ts = np.interp(tl[:, 0], np.arange(sh.cols), sh.S); o = np.argsort(ts); tv = np.interp(sh.S, ts[o], bil(sh.V, tl[:, 0], tl[:, 1])[o]); inn = (sh.S > ts.min() - .3) & (sh.S < ts.max() + .3); below = tv[None] - sh.V; sh.pin = np.where(inn[None], np.exp(-(np.maximum(below, 0) / .20) ** 2), 0.); J_, I_ = np.mgrid[0:sh.rows, 0:sh.cols]; sh.h0 = sh.h0 * (1 - sh.pin) + (sh.low(I_, J_) + .012) * sh.pin
    # behind the crew it is pulled taut: a straight line from the height of the hands to the staples, no belly
    if plan:
        X_ = sh.P + sh.N * sh.h0[..., None]; r_ = np.hypot(X_[..., 0], X_[..., 1]); z_ = X_[..., 2] - gz[None]; w5 = ss(128, 134, sh.az) * (1 - ss(188, 197, sh.az)); d_ = np.zeros(r_.shape)
        for c_ in np.nonzero(w5 > 0)[0]:
            a_ = np.nonzero(z_[:, c_] > 1.80)[0]; t_ = np.nonzero(sh.V[:, c_] >= tv[c_])[0]
            if not len(a_) or not len(t_) or t_[0] - a_[0] < 4: continue
            a_, t_ = a_[0], t_[0]; q = np.arange(a_, t_ + 1); l_ = r_[a_, c_] + (r_[t_, c_] - r_[a_, c_]) * np.clip((z_[q, c_] - z_[a_, c_]) / (z_[t_, c_] - z_[a_, c_] + 1e-6), 0, 1); d_[q, c_] = np.minimum(l_ - r_[q, c_], 0) * w5[c_]
        cs_ = np.clip((sh.N[..., :2] * rad).sum(-1), .35, 1); say and print("  belly taken in by up to", round(float(-d_.min()), 2), "m"); sh.h0 = np.maximum(sh.h0 + TUNE["taut"] * gf_(d_, 1.2) / cs_, sh.low(I_, J_) + .012)
    parts = []; r0, c0 = sh.nup, sh.cols; top = sh.rows - 1
    seen = lambda x: ss(100, 112, sh.az[int(x)]) * (1 - ss(248, 262, sh.az[int(x)])); ring = [(x, 1.) for x in np.linspace(2, sh.cols - 3, 60)] + [(x, top - 14 - 10 * math.sin(x * .05) ** 2 - 32 * seen(x)) for x in np.linspace(sh.cols - 3, 2, 60)]
    todo = [("ring", ring)] + SHEETS; idx = 0
    for n, poly in todo:
        i, j, h, F, rim, sharp, nk = sheet(sh, to, look, n, poly, seed * 100 + idx, idx); got = sh.press(i, j, h, F, .003 if n.startswith("tape") else .010); parts.append([i, j, h, F, rim, n, sharp, got]); idx += 1; print("  ", n, nk, "folds", len(F), "triangles", round(time.time() - t0, 1), "s", flush=True)
    # what lies well inside under an upper sheet is never seen: away with it
    from scipy.ndimage import binary_erosion, binary_closing
    over = np.zeros(sh.floor.shape, bool)
    for p_ in parts[::-1]:
        i, j, h, F, rim, n, sharp, got = p_; hid = bil(binary_erosion(over, iterations=9).astype(float), i * sh.k, j * sh.k) > .99; F = F[~hid[F].all(1)]; u = np.unique(F); mp = np.full(len(i), -1); mp[u] = np.arange(len(u)); q = mp[sharp]; p_[:7] = [i[u], j[u], h[u], mp[F], rim[u], n, q[(q >= 0).all(1)]]
        if not n.startswith("tape"): over |= binary_closing(got, iterations=2)
    # exactly to the palms
    o = 0; I = np.concatenate([p[0] for p in parts]); J = np.concatenate([p[1] for p in parts]); h = np.concatenate([p[2] for p in parts]); FF = []; part = []
    SH = []
    for k, p in enumerate(parts): FF.append(p[3] + o); SH.append(p[6] + o); o += len(p[0]); part.append(np.full(len(p[3]), k, np.int16))
    F = np.concatenate(FF); lay = np.concatenate([np.full(len(p[0]), k) for k, p in enumerate(parts)]); from trunk_foil2check import rmap; ph = np.array([p for _, p in H]); rh = np.hypot(ph[:, 0], ph[:, 1]) - np.array([0. if n in ("pole", "rod") else .008 for n, _ in H]); kv = np.stack([np.interp(I, np.arange(sh.cols), sh.S), bil(sh.V, I, J)], 1); sg = np.array([.20, .20]); from scipy.ndimage import maximum_filter as mf, gaussian_filter as gf; hard = gf(mf(np.load(f_).astype(float), 5), 2.5); under = bil(hard, I * sh.k, J * sh.k) + .004
    for _ in range(3):                                                                           # the sheet moves to the palms
        have = rmap(sh.at(I, J, h), F)(ph); w = np.linalg.solve(ker(K, K) + .05 * np.eye(len(K)), np.clip(rh - have, -.3, .3)); near = kv[:, 0] > 0; h = np.maximum(h + (ker(kv, K) @ w), under)
    near_ = lambda A, B: np.exp(-(((A[:, None] - B[None]) / .15) ** 2).sum(-1)); M = room(D); from scipy.ndimage import maximum_filter as mf, gaussian_filter as gf
    for turn in range(5):                                                                        # and gives way where somebody stands: softly and as a whole, so that its folds stay; at last point by point
        X = sh.at(I, J, h); a = (np.degrees(np.arctan2(X[:, 0], X[:, 1])) % 360 - 80) / .2; b = (X[:, 2] + 1.2) / .02; g = (a >= 0) & (a < 899) & (b >= 0) & (b < 229); lim = np.full(len(h), 99.); lim[g] = bil(M, a[g], b[g]); over = np.maximum(np.hypot(X[:, 0], X[:, 1]) - (lim - .004 * (lay.max() - lay)), 0); nn = bil(sh.N, I, J); cs = np.clip((nn[:, :2] * X[:, :2]).sum(1) / np.hypot(X[:, 0], X[:, 1]), .4, 1); over = over / cs
        if turn < 4: q = np.zeros(sh.floor.shape); np.maximum.at(q, (np.rint(J * sh.k).astype(int).clip(0, q.shape[0] - 1), np.rint(I * sh.k).astype(int).clip(0, q.shape[1] - 1)), over); over = bil(gf(mf(q, 9), 7), I * sh.k, J * sh.k)
        h = np.where(over > 1e-5, np.maximum(h - over, under), h)
        if turn in (1, 2, 3): have = rmap(sh.at(I, J, h), F)(ph); w = np.linalg.solve(near_(K, K) + .05 * np.eye(len(K)), np.clip(rh - have, 0, .25)); h = np.maximum(h + (near_(kv, K) @ w), under)          # back to the palms
    X = sh.at(I, J, h); r = np.hypot(X[:, 0], X[:, 1]); a = (np.degrees(np.arctan2(X[:, 0], X[:, 1])) % 360 - 80) / .2; b = (X[:, 2] + 1.2) / .02; g = (a >= 0) & (a < 899) & (b >= 0) & (b < 229); lim = np.full(len(h), 99.); lim[g] = bil(M, a[g], b[g]) - .001 * (lay.max() - lay[g]); gd = sh.ground(X[:, 0], X[:, 1]); mv = np.nonzero((r > lim) & (X[:, 2] < gd + .30))[0]          # what lies on the soil slides back from the boots
    if len(mv): up_ = np.maximum(X[mv, 2] - gd[mv], .004); X[mv, :2] *= (lim[mv] / r[mv])[:, None]; X[mv, 2] = sh.ground(X[mv, 0], X[mv, 1]) + up_ + .5 * np.maximum(r[mv] - lim[mv], 0) * .3
    # the lower edge lies on the soil, here and there a corner stands up; nothing is buried
    from scipy.spatial import cKDTree
    rm = np.concatenate([p[4] for p in parts]); ab = X[:, 2] - sh.ground(X[:, 0], X[:, 1]); r = np.nonzero(rm & (ab < .12))[0]; d, k = cKDTree(X[r]).query(X, distance_upper_bound=.12); ok = np.isfinite(d); up_ = ss(.62, .80, value_noise(X[r], .20, 77)) * .035; dz = np.zeros(len(X)); dz[ok] = (up_ + .003 - ab[r])[k[ok]] * (1 - ss(0, .12, d[ok])); X[:, 2] += np.where(dz + ab > .003, dz, .003 - ab)
    S_ = np.concatenate(SH); n_ = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-15; E, I_e, cnt = edges(F, len(X)); of = np.full((len(E), 2), -1); q = I_e.ravel(); t_ = np.repeat(np.arange(len(F)), 3); od = np.argsort(q, kind="stable"); q, t_ = q[od], t_[od]; fi = np.r_[True, q[1:] != q[:-1]]; of[q[fi], 0] = t_[fi]; of[q[~fi], 1] = t_[~fi]; two = cnt == 2; an = np.zeros(len(E)); an[two] = np.degrees(np.arccos(np.clip((n_[of[two, 0]] * n_[of[two, 1]]).sum(1), -1, 1))); key = E[:, 0].astype(np.int64) * len(X) + E[:, 1]; crest = np.isin(key, S_[:, 0].astype(np.int64) * len(X) + S_[:, 1]); sharp = E[(crest & (an > 2.5)) | (an > 48)]; print("edges", len(E), "sharp", len(sharp), "of them crests", int((crest & (an > 2.5)).sum()), "bend from triangle to triangle elsewhere, middle and 95 %:", np.percentile(an[~crest & two], [50, 95]).round(1), "degrees")
    q_ = lambda x, n: (np.round(x * n) / n).astype(np.float32)                                    # rounded to a tenth of a millimetre: half the file
    np.savez_compressed(out, i=q_(I, 512), j=q_(J, 512), h=q_(h, 8192), f=F.astype(np.int32), part=np.concatenate(part), names=[p[5] for p in parts], sharp=sharp.astype(np.int32), tape=np.concatenate([np.full(len(p[0]), float(p[5].startswith("tape")), np.float32) for p in parts]), pos=q_(X, 8192), dust=np.clip(1 - (X[:, 2] - sh.ground(X[:, 0], X[:, 1])) / .22, 0, 1).astype(np.float32), eye=E, cam=np.array(c), base=q_(P0, 8192), bulge=q_(sh.P - P0, 8192)); print("foil", len(F), "triangles", round(time.time() - t0, 1), "s ->", out); return sh


# --- Blender ---------------------------------------------------------------------------------------------------------------------------------
MAT = dict(rough=.13, vary=.03, wave=.25, tint=(.85, .80, .715), warm=(.74, .62, .50), dull=.04, veil=.025, dust=.75, drop=.22, facet=.8)          # tint: aluminium in the yellow light of the smoke, never above .85; warm: where it mirrors the forest and the soil instead of the sky, dull: how much rougher it is there; veil: fine dust all over; drop: it mirrors as if it hung more upright. The men stand 1.5 m in front of the bark, so the sheet leans back behind them and showed nothing but sky; on the photograph half of its panels mirror forest and soil. facet: fine crinkle of small flat facets, only in places and near the ground


def material(**o):
    """bare aluminium: one even polish, very slight waves, dust from the raked soil at the lower edge, duller tape"""
    import bpy, trunk
    Q = dict(MAT, **o); m = bpy.data.materials.get("trunk_foil_flat")
    if m: bpy.data.materials.remove(m)
    n = trunk.N("trunk_foil_flat"); x = n("TexCoord").outputs["Object"]; d = n("Attribute", attribute_name="dust").outputs["Fac"]; tp = n("Attribute", attribute_name="tape").outputs["Fac"]; a = n("TexNoise", {"Vector": x, "Scale": 2.2, "Detail": 2.}).outputs[0]; f = n("TexNoise", {"Vector": x, "Scale": 26., "Detail": 5.}).outputs[0]
    ge = {k: v for k, v in n("NewGeometry").outputs.items()}; N_ = n("VectorMath", {0: ge["Normal"], 1: (0., 0., -Q["drop"])}, operation="ADD").outputs[0]
    pl = n("MapRange", {0: n("TexNoise", {"Vector": x, "Scale": 1.5, "Detail": 1.5}).outputs[0], 1: .47, 2: .58, 3: .12, 4: 1.}, clamp=True).outputs[0]; pl = n.math("MAXIMUM", pl, n.math("MULTIPLY", d, .8))          # where it is crinkled; the panels between stay calm
    for sc, ti in ((5., .20), (12., .15), (26., .085)): v_ = n("VectorMath", {0: n("TexVoronoi", {"Vector": n("Mapping", {"Vector": x, "Rotation": (.4 * sc, .7, .3 * sc), "Scale": (1., .55, 1.)}).outputs[0], "Scale": sc}, feature="F1").outputs["Color"], 1: (.5, .5, .5)}, operation="SUBTRACT").outputs[0]; v_ = n("VectorMath", {0: v_, "Scale": n.math("MULTIPLY", pl, 2. * ti * Q["facet"])}, operation="SCALE").outputs[0]; N_ = n("VectorMath", {0: N_, 1: v_}, operation="ADD").outputs[0]          # small flat facets with straight edges
    ge["Normal"] = n("VectorMath", {0: N_}, operation="NORMALIZE").outputs[0]; dot = n("VectorMath", {0: ge["Normal"], 1: ge["Incoming"]}, operation="DOT_PRODUCT").outputs["Value"]; nz = n("SeparateXYZ", {0: ge["Normal"]}).outputs[2]; iz = n("SeparateXYZ", {0: ge["Incoming"]}).outputs[2]; rz = n.math("SUBTRACT", n.math("MULTIPLY", n.math("MULTIPLY", dot, 2.), nz), iz); w_ = n.math("MULTIPLY_ADD", rz, -2.2, 1.12, True)          # 1 = looks at the forest or the soil, 0 = at the sky
    k = n.math("MULTIPLY", n.math("MULTIPLY", d, n.math("MULTIPLY_ADD", f, 2.4, -.65, True)), Q["dust"]); r = n.math("ADD", n.math("ADD", n.math("MULTIPLY_ADD", a, 2 * Q["vary"], Q["rough"] - Q["vary"]), n.math("MULTIPLY", k, .45)), n.math("ADD", n.math("MULTIPLY", w_, Q["dull"]), n.math("MULTIPLY", tp, .20))); c = n.mix(k, n.mix(w_, (*Q["tint"], 1), (*Q["warm"], 1)), (.24, .125, .075, 1))
    w = n("TexNoise", {"Vector": x, "Scale": 7., "Detail": 2., "Roughness": .45}).outputs[0]; v = n("TexNoise", {"Vector": x, "Scale": 38., "Detail": 2.}).outputs[0]; h = n.math("ADD", n.math("MULTIPLY", w, .0030 * Q["wave"]), n.math("MULTIPLY", v, .00025 * Q["wave"])); b = n("Bump", {"Height": h, "Distance": 1., "Strength": 1., "Normal": ge["Normal"]}).outputs[0]
    p = n("BsdfPrincipled", {"Base Color": c, "Metallic": n.math("SUBTRACT", 1. - Q["veil"], n.math("MULTIPLY", k, 1. - Q["veil"])), "Roughness": r, "Normal": b}); n("OutputMaterial", {0: p.outputs[0]}); return n.m


FILM = os.environ.get("FOIL2021_FILE", "/root/work/holdstill/share/foil_2021.npz")


def same_columns(P, n):
    """the way around the trunk is a little longer or shorter since the hollow was turned to the camera: the net of the moving sheet gets the number of columns of the finished one again"""
    if P.shape[1] == n: return P
    x = np.linspace(0, P.shape[1] - 1.0001, n); i = x.astype(int); u = (x - i)[None, :, None]; return P[:, i] * (1 - u) + P[:, i + 1] * u


def points(D, up, spread):
    """places of all points when the sheets are pulled up only part of the way (up 0..1) or not yet laid out on the ground (spread 0..1)"""
    if up > .9999 and spread > .9999: return D["pos"]
    import trunk_foilgrid as T, ground; P, UV, nup = T.base(.03, up, spread, np.load(H_ + "/trunk_foil_top.npy")); P1 = D["base"].astype(float); P = same_columns(P, P1.shape[1]); bu = D["bulge"].astype(float) if "bulge" in D.files else 0.; P1 = P1 + bu; i, j, h = (D[k].astype(float) for k in "ijh"); k = .30 + .70 * up; P = (calm(P) if "bulge" in D.files else P.astype(float)) + bu * up; X = bil(P, i, j) + bil(normals(P), i, j) * (h * k)[:, None] + (D["pos"] - (bil(P1, i, j) + bil(normals(P1), i, j) * h[:, None])) * up; X[:, 2] = np.maximum(X[:, 2], ground.height(X[:, 0], X[:, 1]) + .004); return X


def film(up=1., spread=1.):
    """for trunk_foil.build in the moving film"""
    return build(FILM, up, spread=spread)


def clear():
    """takes every old foil out of the scene (still_base.py loads it twice: with the trunk and once more by itself)"""
    import bpy; O = [o for o in bpy.data.objects if o.name.startswith("trunk_foil")]; M = {o.data for o in O if o.data}; n = len(O); bpy.data.batch_remove(O); bpy.data.batch_remove([m for m in M if m.users == 0]); print("old foil taken out:", n, "objects", flush=True)


def soil_behind(eye, yaw, half, year=2021.72):
    """still 4 has soil only in front of the camera; the foil mirrored a white void behind it. The rest of the round, coarser"""
    import land; r = lambda x, y: np.hypot(x, y); o = land.near("duff", eye=tuple(eye[:2]), step=.02, r0=.4, r1=900., look=yaw + 180., half=180. - half + 1., path="raked", pmask=lambda x, y: 1 - ss(16.5, 21., r(x, y))); o.name = "trunk_soil_behind"; return o


def build(path, up=1., name="trunk_foil", spread=1., **mat):
    """the foil as an object with flat faces. up=1 as in the photograph"""
    import bpy, trunk
    D = np.load(path); X, F = points(D, up, spread).astype(np.float32), D["f"]; o = bpy.data.objects.get(name)
    if o: q = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(q)
    m = bpy.data.meshes.new(name); m.vertices.add(len(X)); m.vertices.foreach_set("co", X.ravel()); m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); m.polygons.foreach_set("use_smooth", np.full(len(F), "sharp" in D.files)); m.update(calc_edges=True)
    if "sharp" in D.files: e = np.empty(len(m.edges) * 2, np.int32); m.edges.foreach_get("vertices", e); e = np.sort(e.reshape(-1, 2), 1).astype(np.int64); q = D["sharp"].astype(np.int64); m.attributes.new("sharp_edge", "BOOLEAN", "EDGE").data.foreach_set("value", np.isin(e[:, 0] * len(X) + e[:, 1], q[:, 0] * len(X) + q[:, 1])); m.attributes.new("tape", "FLOAT", "POINT").data.foreach_set("value", D["tape"])
    m.update(); m.attributes.new("dust", "FLOAT", "POINT").data.foreach_set("value", D["dust"].astype(np.float32)); m.materials.append(material(**mat)); o = bpy.data.objects.new(name, m); c = bpy.data.collections.get("trunk_foil")
    if c is None: c = bpy.data.collections.new("trunk_foil"); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); c.hide_render = c.hide_viewport = False; print("foil", len(F), "triangles", flush=True); return o


if __name__ == "__main__":
    K = dict(grid="out/foilgrid.npz", crew="out/crew.npz", out="out/foil_new.npz", seed=1, plan="")
    for a in sys.argv[1:]: n, v = a.split("=", 1); (TUNE.__setitem__(n, float(v)) if n in TUNE else K.__setitem__(n, type(K[n])(v)))
    make(**K)
