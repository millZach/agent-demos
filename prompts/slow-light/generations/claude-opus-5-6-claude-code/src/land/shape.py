"""The shape of the land, as functions you can ask about any point. System Python, metres.
  python land/shape.py build   erode the raw land once (tex/land_grids.npz)
  python land/shape.py view    quick picture from the ledge in slow light (look/land/view.jpg)
E is raw height above the basin floor. T(E) turns it into beds of hard and soft rock: hard ones stand as cliffs, soft ones lie as slopes and benches."""
import math, os, pathlib, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import numpy as np, cv2
from numba import njit, prange
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "land")]
import world, cast, noise as N
try: sys.path.append(str(ROOT / "walk")); import route                       # the walk builder's part: the gap in the ledge and the ground on our way (walk/route.py)
except ImportError: route = None
fbm = N.fbm2; FLOOR = -6.0; AZ = math.radians(world.SUN_AZ)
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
# Beds from the floor up: thickness, share that is cliff, kind (0 bone, 1 ash, 2 plum-black, 3 rust, 4 pale, 5 slate, 6 ochre)
BEDS = [(4, .75, 2), (1.6, .3, 1), (9, .80, 4), (4, .32, 1), (15, .86, 5), (4.4, .3, 3), (9, .72, 0), (12, .40, 3), (3, .5, 2), (112, .90, 6), (14, .32, 1), (5, .6, 2), (34, .84, 4), (12, .4, 3), (26, .8, 0), (60, .88, 1), (18, .4, 2), (48, .84, 0), (90, .9, 4), (30, .4, 1), (120, .88, 0), (260, .8, 1)]
BED_Z = np.concatenate([[0], np.cumsum([b[0] for b in BEDS])]); TOP = float(BED_Z[-1])
def beds_table():
    """T(E) for the ground: soft beds are slopes, hard beds are a sudden jump (the jump is covered by a real wall, see cliffs.py).
    Also the make-up of the rock by height: drums of hard rock with thin soft seams between. Kinds, how far each one sticks out, hard or not."""
    E, Z = [0.0], [0.0]; walls = []
    for i, (h, c, k) in enumerate(BEDS):
        b = BED_Z[i]
        if c < .5: E += [b + h]; Z += [b + h]; continue
        lo = (1 - c) * h * .55; hi = lo + c * h; e0 = b + h * (.12 + .20 * (1 - c)); e1 = e0 + min(.02 * h, .5); E += [e0, e1, b + h]; Z += [b + lo, b + hi, b + h]; walls.append((i, e0, b + lo, b + hi))
    r = np.random.default_rng(8); RZ, RK, RU, RF = [0.0], [], [], []
    for i, (h, c, k) in enumerate(BEDS):
        top = BED_Z[i] + h; soft = c < .5; z = BED_Z[i]
        while z < top - 1e-6:
            d = r.uniform(.5, 1.6) if soft else np.clip(r.uniform(.10, .30) * min(h, 46), 1.1, 14.0); d = d if top - z - d > .7 else top - z; seam = 0 if soft else min(d * r.uniform(.07, .20), 1.7)
            if seam: RZ.append(z + seam); RK.append(2 if r.random() < .7 else 3); RU.append(-min(d * .13, 1.2) * r.uniform(.7, 1.7)); RF.append(0)
            RZ.append(z + d); RK.append(k if not soft or r.random() < .7 else r.choice([0, 1, 2, 3])); RU.append(min(d * .10, 1.1) * r.uniform(-.5, .9) if not soft else r.uniform(-.2, .1)); RF.append(0 if soft else 1); z += d
    return np.array(E), np.array(Z), walls, np.array(RZ), np.array(RK), np.array(RU), np.array(RF)
TE, TZ, WALLS, RZ, RK, RU, RF = beds_table()
def soft_table():
    """1 in the middle of every soft bed, 0 in the hard ones: where a pillar is eaten to a waist."""
    z, v = [], []
    for i, (h, c, k) in enumerate(BEDS): z += [BED_Z[i] + .12 * h, BED_Z[i] + .5 * h, BED_Z[i] + .88 * h]; v += [.4, 1, .4] if c < .5 else [.1, 0, .1]
    return np.array(z), np.array(v, float)
SOFT_Z, SOFT_V = soft_table()
def ago(x, y):
    """Distance measured in time: how far straight ahead you would have to look to see the same hour."""
    h = x * math.sin(AZ) + y * math.cos(AZ); return (np.hypot(x, y) + .95 * h) / (1 + .95 * math.cos(AZ))
def spline(P, k=20):
    P = np.asarray(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(P) - 2):
        for t in np.arange(k) / k: o.append(.5 * (2 * P[i] + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
    return np.array(o + [P[-2]])
RIVER = spline([(262, 2300), (225, 1750), (196, 1400), (181, 1235), (160, 1120), (118, 1000), (112, 900), (92, 790), (60, 700), (50, 640), (56, 570), (68, 510), (62, 455), (50, 400), (32, 345), (22, 296), (20, 262), (27, 230), (28, 200), (12, 168), (-20, 140), (-43, 118), (-42, 94), (-18, 77), (18, 68), (52, 69), (90, 66), (140, 72), (230, 66)])       # from the mountains, down the steps, across the floor
LIP = spline([(-90, -46), (-40, -17), (-20, -4.5), (-9, 2.2), (-3, 5.7), (0, 7.3), (4, 9.4), (8.4, 11.2), (12.5, 12.2), (15.5, 15.5), (16.4, 22), (18.6, 30), (22, 38), (29, 44), (40, 45.5), (56, 43), (74, 45), (100, 36), (150, 30)])   # edge of the ledge we stand on
if hasattr(route, "LIP"): LIP = spline(route.LIP)
@njit(parallel=True, cache=True)
def _near(x, y, P):
    """Nearest point of a polyline: distance, how far along (point number), and side (+1 left of it)."""
    o = np.empty((x.size, 3), np.float32); n = len(P)
    for q in prange(x.size):
        b = 1e18; w = 0.0; sd = 1.0
        for i in range(n - 1):
            ax, ay = P[i]; dx, dy = P[i + 1, 0] - ax, P[i + 1, 1] - ay; rx, ry = x[q] - ax, y[q] - ay; t = min(1.0, max(0.0, (rx * dx + ry * dy) / (dx * dx + dy * dy))); d = (rx - t * dx) ** 2 + (ry - t * dy) ** 2
            if d < b: b = d; w = i + t; sd = 1.0 if dx * ry - dy * rx > 0 else -1.0
        o[q, 0] = math.sqrt(b); o[q, 1] = w; o[q, 2] = sd
    return o
def near(x, y, P): return _near(np.ravel(x).astype(float), np.ravel(y).astype(float), P).reshape(np.shape(x) + (3,))
PROFILE = np.array([(0, -20), (150, -3), (176, 0), (250, 6.5), (262, 8), (340, 14.6), (428, 20.4), (446, 21.8), (560, 34), (640, 39.4), (662, 41), (780, 48), (930, 55), (1050, 63), (1090, 77), (1130, 92), (1260, 150), (1400, 180), (1800, 216), (2300, 260), (3000, 314), (4200, 354)], float)
# Noses and bays: every step has its own, so no two run side by side. from, full from, full to, to (all in `ago`), metres in and out, size, seed
BAYS = [(150, 185, 200, 226, 12, 60, 141), (205, 236, 310, 360, 52, 125, 142), (330, 390, 530, 600, 88, 190, 143), (560, 620, 720, 820, 80, 250, 144), (900, 1010, 1500, 1900, 140, 390, 145)]
NOTCH = np.array([(150, 0, 12), (184, 10, 13), (255, 30, 24), (440, 44, 36), (640, 46, 42), (900, 40, 50), (1090, 74, 92), (1500, 90, 100)], float)      # the river has eaten its way back into each step: ago, how far, how wide
def bump(x, y, cx, cy, a, b, turn, p=2.0):
    """A rounded hill, 1 in the middle, 0 at the edge ellipse (a, b)."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); u, v = ((x - cx) * c + (y - cy) * s) / a, (-(x - cx) * s + (y - cy) * c) / b; return np.clip(1 - (u * u + v * v) ** (p / 2), -1, 1)
# Tables of rock left standing: x, y, half length, half width, turn, raw height
BUTTES = [(-150, 178, 80, 40, -34, 35), (-104, 118, 44, 17, -30, 15.5), (168, 172, 64, 32, 20, 35), (112, 122, 34, 14, 28, 15), (-300, 420, 78, 40, 10, 47), (-150, 560, 66, 40, 35, 47), (300, 470, 66, 36, -30, 47),
          (-250, 1195, 80, 46, 20, 214), (70, 1200, 62, 40, -25, 228), (352, 1090, 90, 40, -30, 219), (-560, 1330, 120, 60, 10, 236), (560, 930, 80, 44, -40, 226)]      # the last ones stand on the great wall and break its skyline
# Pillars: x, y, top above the floor, radius, seed. Same beds as the cliffs, the soft ones eaten to a waist.
PILLARS = [(-134, 556, 117, 15, 1), (-94, 892, 141, 17, 2), (212, 688, 106, 13, 3), (-292, 424, 88, 17, 4), (318, 486, 78, 13, 5), (-74, 332, 45, 8, 6), (-214, 1120, 172, 19, 7), (232, 1090, 166, 21, 8), (352, 1040, 150, 15, 9), (-330, 1290, 188, 22, 10), (128, 318, 38, 5.5, 11), (141, 330, 47, 6.5, 12), (152, 316, 31, 5, 13), (134, 342, 40, 6, 14), (-560, 1180, 170, 20, 15), (560, 1000, 158, 18, 16), (24, 1010, 96, 9, 17)]
def bays(x, y, a):
    """How far the land is pushed towards us (+) or lies back (-), in metres: sharp noses, round bays."""
    o = 0 * a
    for a0, a1, a2, a3, amp, L, sd in BAYS: w = smooth((a - a0) / (a1 - a0)) * (1 - smooth((a - a2) / (a3 - a2))); o = o + w * amp * (2.3 * (fbm(x, y, L, 3, sd, .5, 2.03, True) - .52) + 1.1 * fbm(x, y, 2.4 * L, 3, sd + 7))
    return o
def raw(x, y):
    far = np.clip(np.hypot(x, y) / 700, .28, 1.5); wx, wy = far * 150 * fbm(x, y, 760., 6, 11), far * 150 * fbm(x, y, 760., 6, 21); u, v = x + wx, y + wy
    a = ago(u, v); a = a + bays(x, y, a); q = near(x, y, RIVER)[..., 0]; n1, n2 = np.interp(a, NOTCH[:, 0], NOTCH[:, 1]), np.interp(a, NOTCH[:, 0], NOTCH[:, 2]); a = np.where(a > 150, np.maximum(a - n1 * np.exp(-(q / (n2 * (1 + .5 * fbm(x, y, 1.6 * 60, 3, 149)))) ** 2), 150), a); e = np.interp(a, PROFILE[:, 0], PROFILE[:, 1]); px, py = 15 * fbm(x, y, 62., 4, 147), 15 * fbm(x, y, 62., 4, 148)
    for cx, cy, a, b, t, h in BUTTES: k = bump(x + .35 * wx + px, y + .35 * wy + py, cx, cy, a, b, t); e = np.maximum(e, np.where(k > 0, h * (1 - (1 - np.clip(k, 0, 1)) ** 2.2), -99))
    return e
NG = (-420, -60, 840, 800, .6)                       # the fine grid: left, near edge, width, depth, cell
def fine(x, y, soft=30.): return np.clip(np.minimum(np.minimum(NG[0] + NG[2] - 10 - np.abs(x), NG[1] + NG[3] - 10 - y) / soft, (y + 50) / 20), 0, 1)
def build():
    t = time.time(); dx = 3.0; y, x = np.meshgrid(np.arange(-300, 3300, dx), np.arange(-2700, 2700, dx), indexing="ij"); e = raw(x, y); e = e + 6 * fbm(x, y, 150., 6, 31) * smooth((e + 3) / 12) * np.clip(np.hypot(x, y) / 500, .35, 1.6)
    e2, A = N.erode(e, dx, 9, K=.010, m=.45, talus=.85, fixed=e < .5, slump=1, A0=2500.); print(f"far eroded, {time.time() - t:.0f} s", flush=True)
    dn = NG[4]; yn, xn = np.meshgrid(np.arange(NG[1], NG[1] + NG[3], dn), np.arange(NG[0], NG[0] + NG[2], dn), indexing="ij"); en = _pick(e2, xn, yn, -2700, -300, dx).astype(float); k = smooth((en + 1) / 6); en = en + k * (1.5 * fbm(xn, yn, 34., 5, 41) + 1.2 * (fbm(xn, yn, 48., 4, 42, .5, 2.03, True) - .55))
    en2, An = N.erode(en, dn, 7, K=.02, m=.4, talus=.95, fixed=en < .3, slump=2, A0=90.); np.savez(ROOT / "tex" / "land_grids.npz", far=e2.astype("f4"), near=en2.astype("f4"), farA=np.log1p(A).astype("f4"), nearA=np.log1p(An).astype("f4")); print(f"near eroded, {time.time() - t:.0f} s")
@njit(cache=True)
def _cones(S, V, dx, slope, Z, T, R):
    """Heaps of fallen rock: every source height S spreads outwards and downwards at a steady slope and takes its own number V along.
    It never lies thicker than T on the ground Z, so it drops over the next cliff instead of bridging it. R makes the slope uneven."""
    H, W = S.shape; a, b = slope * dx, slope * dx * 1.41421356
    for r in range(3):
        for j in range(1, H):
            for i in range(1, W - 1):
                for dj, di, c in ((-1, 0, a), (0, -1, a), (-1, -1, b), (-1, 1, b)):
                    q = min(S[j + dj, i + di] - c * R[j, i], Z[j, i] + T[j, i])
                    if q > S[j, i]: S[j, i] = q; V[j, i] = V[j + dj, i + di]
        for j in range(H - 2, -1, -1):
            for i in range(W - 2, 0, -1):
                for dj, di, c in ((1, 0, a), (0, 1, a), (1, 1, b), (1, -1, b)):
                    q = min(S[j + dj, i + di] - c * R[j, i], Z[j, i] + T[j, i])
                    if q > S[j, i]: S[j, i] = q; V[j, i] = V[j + dj, i + di]
    return S, V
def scree():
    """Fills tex/land_scree.npz with the height of loose rock on both grids."""
    t = time.time(); o = {}; foot, wall = [], []
    for i, (h, c, k) in enumerate(BEDS): foot.append(BED_Z[i] + (1 - c) * h * .5); wall.append(c * h if c > .5 else 0)
    foot, wall = np.array(foot), np.array(wall)
    for n, (x0, y0, w, h, dx) in dict(far=(-2700, -300, 5400, 3600, 3.0), near=NG).items():
        y, x = np.meshgrid(np.arange(y0, y0 + h, dx), np.arange(x0, x0 + w, dx), indexing="ij"); z, d = height(x, y, True, False); lz = np.interp(d["k"], TE, TZ); bed = np.clip(np.searchsorted(BED_Z, d["k"]) - 1, 0, len(BEDS) - 1)
        gy, gx = np.gradient(z, dx); steep = np.hypot(gx, gy) > 1.6; f = np.clip(.12 + .34 * fbm(x, y, 46., 4, 91) + .16 * fbm(x, y, 11., 3, 92), .0, .5) + 1.25 * smooth((fbm(x, y, 120., 3, 99) - .17) / .16); f = f + np.where(wall[bed] < 14, .62 * smooth((fbm(x, y, 95., 3, 101) + .04) / .16) * smooth((fbm(x, y, 210., 2, 102) + .10) / .25) + .9 * smooth((fbm(x, y, 64., 3, 103) - .24) / .10), 0); f = np.where(wall[bed] > 30, np.clip(.05 + .20 * fbm(x, y, 90., 4, 97), .0, .16) + .55 * smooth((fbm(x, y, 260., 3, 100) - .26) / .12), f); s = np.where(steep & (wall[bed] > 2.5) & (d["e"] > 0), z - lz + foot[bed] + f * wall[bed], -1e4)
        s = np.where(s < z + 2.0 * dx, s, z)
        for px, py, top, R, sd in PILLARS:
            if n == "near" and (abs(px) > 400 or py > 720): continue
            m = np.hypot(x - px, y - py) < R * .9; base = z[np.unravel_index(np.argmin((x - px) ** 2 + (y - py) ** 2), z.shape)]; s = np.where(m, np.maximum(s, base + (top + FLOOR - base) * np.clip(.02 + .07 * fbm(x, y, 24., 3, 95 + sd), .0, .06)), s)
        v0 = .5 + .9 * fbm(x, y, 9 * dx, 3, 98) + np.random.default_rng(5).uniform(-.22, .22, x.shape); r = np.hypot(x, y); thick = np.interp(r, [150, 260, 460, 800, 1100, 2000], [3.6, 4.6, 7.5, 8, 17, 24]) * np.clip(.55 + 1.5 * fbm(x, y, 70., 3, 88) + 1.6 * smooth((fbm(x, y, 120., 3, 99) - .17) / .16), .12, 2.6); un = np.clip(1 + .8 * fbm(x, y, 9 * dx, 3, 89) + np.random.default_rng(6).uniform(-.25, .25, x.shape), .45, 2); s = np.minimum(s, z + thick); low, vl = _cones(np.where(s > z + .5, z + (s - z) * .3, s), v0.copy(), dx, .46, z, thick, un); hi, vh = _cones(s, v0.copy(), dx, .70, z, thick, un); o[n] = np.maximum(hi, low).astype("f4"); o[n + "v"] = np.where(hi > low, vh, vl).astype("f4")
    np.savez(ROOT / "tex" / "land_scree.npz", **o); _s.update(o); print(f"scree {time.time() - t:.0f} s")
_g, _s = {}, {}
def scree_at(x, y):
    if not _s: z = np.load(ROOT / "tex" / "land_scree.npz"); _s.update({k: z[k] for k in z.files})
    a = _pick(_s["far"], x, y, -2700, -300, 3.0, cv2.INTER_LINEAR); b = _pick(_s["near"], x, y, NG[0], NG[1], NG[4], cv2.INTER_LINEAR); w = fine(x, y); return a * (1 - w) + b * w
def streak_at(x, y):
    """Which chute the loose rock at a point came down, as a number around 0..1 that stays the same from top to foot of the heap."""
    scree_at(np.zeros(1), np.zeros(1)); a = _pick(_s["farv"], x, y, -2700, -300, 3.0, cv2.INTER_LINEAR); b = _pick(_s["nearv"], x, y, NG[0], NG[1], NG[4], cv2.INTER_LINEAR); w = fine(x, y); return a * (1 - w) + b * w
def grids():
    if not _g: z = np.load(ROOT / "tex" / "land_grids.npz"); _g.update({k: z[k] for k in z.files})
    return _g
def _pick(img, x, y, x0, y0, dx, mode=cv2.INTER_CUBIC):
    s = np.shape(x); k = np.size(x); w = min(k, 30000); h = -(-k // w); a = np.zeros(w * h, "f4"); b = a.copy(); a[:k] = (np.ravel(x) - x0) / dx; b[:k] = (np.ravel(y) - y0) / dx; return np.concatenate([cv2.remap(img.astype("f4"), a.reshape(h, w)[i:i + 8000], b.reshape(h, w)[i:i + 8000], mode, borderMode=cv2.BORDER_REPLICATE) for i in range(0, h, 8000)]).ravel()[:k].reshape(s)
def smooth_E(x, y):
    g = grids(); a = _pick(g["far"], x, y, -2700, -300, 3.0); b = _pick(g["near"], x, y, NG[0], NG[1], NG[4]); w = fine(x, y, 60.); return a * (1 - w) + b * w
def E_at(x, y):
    e = smooth_E(x, y); return e + smooth((e + 1) / 5) * (2.0 * fbm(x, y, 60., 6, 43) * np.clip(np.hypot(x, y) / 260, .5, 1.6))
def pool_r(x, y): a = np.arctan2(y - 35, x - 4); c, s = 3 * np.cos(a), 3 * np.sin(a); return 4.7 + .34 * np.sin(2 * a + .6) + .20 * np.sin(3 * a + 2) + .55 * fbm(c + 40, s, 3.1, 5, 181, .55)
def floor_z(x, y):
    """The basin floor: swells, low banks, the river bed, the sunken ring that holds the pool."""
    z = FLOOR + .55 * fbm(x, y, 60., 3, 51) + .16 * fbm(x, y, 13., 3, 52); pd = np.hypot(x - 4, y - 35); z = z * smooth((pd - 6) / 14) + (FLOOR + .05) * (1 - smooth((pd - 6) / 14))
    q = near(x, y, RIVER); d = q[..., 0]; f = fbm(x, y, 85., 6, 53) - .08; cutb = lambda v: np.interp(v, [0, .012, .022, .20], [0, .30, 1.0, 1.0]); fade = smooth((np.hypot(x, y - 6) - 22) / 10) * smooth((pd - 9) / 9) * smooth((d - 15) / 12); bank = (1.5 * cutb(f) + 1.3 * cutb(f - .20)) * fade; z = z + bank
    w = 8.5 + 2.2 * np.sin(q[..., 1] * .09) + 3.4 * fbm(x, y, 30., 4, 54); bed = FLOOR - .80 + .50 * fbm(x, y, 17., 4, 55); z = bed + (z - bed) * smooth((d - w) / 7)
    r = pd - pool_r(x, y); cl = N.blocks2(x, y, .85, 182, .95, .3); c3 = N.blocks2(x, y, .32, 183, .95, .8); rr = r + .34 * (cl[..., 2] - .5) + .13 * (c3[..., 2] - .5); drop = .13 * smooth((1.9 + .7 * fbm(x, y, 5., 3, 184) - rr) / .10) + .17 * smooth((.85 - rr) / .09) + .16 * smooth((.30 - rr) / .08) + .50 * smooth((.02 - rr) / .10) + .5 * smooth(-(r + .5) / 2.8); crackd = .035 * np.exp(-(cl[..., 3] / .02) ** 2) * smooth((2.4 - r) / .6); tilt = .10 * (cl[..., 2] - .5) * smooth((1.8 - rr) / .3); z = np.where(r < 3.2, z - drop - crackd + tilt, z)
    if np.size(x) and np.min(y) < 160: t = trail(x, y) * smooth((r - .8) / 1.2) * smooth((d - w - 1) / 3); p = prints(x, y)[..., 0] * smooth((r - .6) / .8) * smooth((d - w + 2) / 3); z = z - t * (.10 + .035 * np.abs(fbm(x, y, .55, 3, 188)) - .03) + p
    return z, d, w
WATER_POOL, WATER_RIVER = FLOOR - .5, FLOOR - .46
# Ways worn by feet, all of them to the pool
TRAILS = [spline(p) for p in ([(1.2, 9.6), (1.6, 17), (2.0, 23), (3.0, 30.2)], [(-95, 60), (-60, 45), (-30, 40.5), (-12, 37), (-.9, 35.4)], [(20, 65), (12, 56), (9, 48), (6.0, 39.6)], [(46, 58), (26, 52), (15, 44), (8.6, 37.4)], [(-60, 26), (-34, 23.5), (-16, 28), (-.8, 32.8)], [(-75, 84), (-40, 66), (-14, 50), (1.7, 39.6)])]
TRACKS = cast.tracks()
@njit(cache=True)
def _bins(T, x0, y0, cell, W, H):
    n = np.zeros(W * H + 1, np.int64); c = np.empty(len(T), np.int64)
    for i in range(len(T)): c[i] = min(max(int((T[i, 1] - y0) / cell), 0), H - 1) * W + min(max(int((T[i, 0] - x0) / cell), 0), W - 1); n[c[i] + 1] += 1
    n = np.cumsum(n); at = n.copy(); o = np.empty(len(T), np.int64)
    for i in range(len(T)): o[at[c[i]]] = i; at[c[i]] += 1
    return n, o
@njit(parallel=True, cache=True)
def _prints(x, y, T, n, o, x0, y0, cell, W, H):
    r = np.zeros((x.size, 2), np.float32)
    for q in prange(x.size):
        a, b = int(math.floor((x[q] - x0) / cell)), int(math.floor((y[q] - y0) / cell)); z = 0.0; dark = 0.0
        if a < 0 or b < 0 or a >= W or b >= H: continue
        for j in range(max(b - 1, 0), min(b + 2, H)):
            for i in range(max(a - 1, 0), min(a + 2, W)):
                for p in range(n[j * W + i], n[j * W + i + 1]):
                    X, Y, R, dep, dk, hd, toes = T[o[p]]; u, v = x[q] - X, y[q] - Y; d = math.sqrt(u * u + v * v) / R
                    if d > 1.6: continue
                    g = math.atan2(v, u) + hd; t = g * toes / 6.283185307; f = t - math.floor(t) - .5; e = d / (1.0 + .10 * (1 - 6.5 * f * f) - .03 * math.sin(3 * g + 9 * X)); pit = min(1.0, max(0.0, (1.04 - e) / .15)); pit = pit * pit * (3 - 2 * pit); web = math.exp(-((abs(f) - .5) / .085) ** 2) * min(1.0, max(0.0, (e - .52) / .12)); pad = 1 - .55 * web - .20 * math.exp(-((e - .55) / .10) ** 2); z = z * (1 - pit) - dep * pit * pad + .34 * dep * math.exp(-((e - 1.13) / .11) ** 2); dark = max(dark * (1 - .6 * pit), dk * pit * (1 - .5 * web))
        r[q, 0], r[q, 1] = z, dark
    return r
_t = {}
def prints(x, y):
    """Footprints of the herd: how deep, and how dark the wet clay inside still is."""
    if not _t: _t["b"] = _bins(TRACKS, -160.0, 0.0, 2.0, 160, 80)
    n, o = _t["b"]; return _prints(np.ravel(x).astype(float), np.ravel(y).astype(float), TRACKS, n, o, -160.0, 0.0, 2.0, 160, 80).reshape(np.shape(x) + (2,))
def trail(x, y):
    """How much of a worn way a point lies on (0..1)."""
    o = np.zeros(np.shape(x))
    for i, P in enumerate(TRAILS): q = near(x, y, P); w = (1.15 + .35 * (i % 3)) * (1 + .45 * fbm(x, y, 7., 3, 190 + i)); end = smooth(q[..., 1] / 22) if i else 1.0; o = np.maximum(o, smooth((w - q[..., 0]) / .8) * end)
    return o
def ledge(x, y):
    """How far onto our ledge a point is (metres in from the edge, negative beyond it)."""
    q = near(x, y, LIP); return -q[..., 0] * q[..., 2]
def lip_rock(x, y, s, more=False):
    """Along the edge the clay has washed off a thin black bed. How bare it is (0..1) and how high its broken slabs stand: three sizes of break, every slab tipped its own way, some gone."""
    c, c2, c3 = N.blocks2(x, y, .95, 171, .95, .5, .75), N.blocks2(x + 9, y, .36, 172, .95, .1, .8), N.blocks2(x, y + 5, .13, 174, .95, .9, .85); c4 = N.blocks2(x, y, .052, 177, .95, .2, .7); w = .95 + .75 * fbm(x, y, 3.4, 4, 173) + .35 * (c[..., 2] - .5); bare = smooth((w - s) / .22)
    tip = lambda b, k, ox=0, oy=0: k * (((b[..., 2] * 7.13) % 1 - .5) * (x + ox - b[..., 0]) + ((b[..., 2] * 13.7) % 1 - .5) * (y + oy - b[..., 1])); gone = (c2[..., 2] > .80) * 1.0
    stairs = lambda t, n: np.clip(t, 0, 1) - np.sin(2 * np.pi * n * np.clip(t, 0, 1)) / (2 * np.pi * n) * .92; ragged = 1 + .8 * fbm(x, y, .16, 4, 176); e1, e2 = stairs(c[..., 3] / (.085 * ragged), 3), stairs(c2[..., 3] / (.034 * ragged), 2)       # edges break down to the crack in thin beds
    up = -.055 + e1 * (.081 + .080 * (c[..., 2] - .35) + tip(c, .16)) + e2 * (.020 + .030 * (c2[..., 2] - .5) + tip(c2, .16, 9) - .030 * gone) - .012 + .014 * (c3[..., 2] - .5) + tip(c3, .34, 0, 5) + tip(c4, .42) + .004 * (c4[..., 2] - .5) - .007 * np.exp(-(c3[..., 3] / .006) ** 2) + .0035 * fbm(x, y, .09, 4, 175)
    return (bare, up, np.exp(-(np.minimum(c[..., 3], c2[..., 3] * 1.6) / .022) ** 2), gone) if more else (bare, up)
def plates(x, y):
    """The clay on our ledge has shrunk into plates two or three metres wide with deep cracks between them."""
    q = .5 * fbm(x, y, 1.7, 4, 192), .5 * fbm(x + 40, y, 1.7, 4, 193); return N.blocks2(x + q[0], y + q[1], 2.7, 191, .95, .25, .9)
def clay(x, y):
    """Dried clay in plates within plates, cut as real shape. Returns height, how deep in a crack (0..1), and a tone per plate.
    Plates are 2.7 m, 0.5 m and, in patches, 0.15 m; each sits a little crooked with its rim curled up; blown silt has filled some of it in."""
    P = plates(x, y); a = N.blocks2(x + .10 * fbm(x, y, .55, 4, 195), y + .10 * fbm(x + 7, y, .55, 4, 196), .50, 194, .95, .4, .85); b = N.blocks2(x + .030 * fbm(x, y, .13, 3, 198), y + .030 * fbm(x, y + 3, .13, 3, 201), .15, 197, .95, .1, .9)
    silt = smooth((fbm(x, y, 3.1, 5, 203) - .02) / .30); wear = fbm(x, y, 1.2, 3, 199); wP, wa, wb = .020 + .022 * smooth((wear + .4) / .8), .0045 + .0105 * smooth((wear + .25) / .6), .0034 * smooth((fbm(x, y, 1.1, 4, 200) - .02) / .25)
    cut = lambda d, w: smooth((w - d) / (.55 * w + 1e-4)); cP, ca, cb = cut(P[..., 3], wP), cut(a[..., 3], wa) * (1 - silt), cut(b[..., 3], wb) * (1 - silt) * (wb > 3e-4)
    tip = lambda q, k: k * (((q[..., 2] * 7.13) % 1 - .5) * (x - q[..., 0]) + ((q[..., 2] * 13.7) % 1 - .5) * (y - q[..., 1])); curl = .0085 * np.exp(-a[..., 3] / .035) * (1 - .8 * silt) + .0022 * np.exp(-b[..., 3] / .014) * (wb > 3e-4) * (1 - silt)
    z = (tip(a, .055) + .010 * (a[..., 2] - .5)) * (1 - .8 * silt) + curl + .010 * np.exp(-P[..., 3] / .10) - .085 * cP - .034 * ca - .011 * cb + .0045 * fbm(x, y, .22, 4, 204) + .006 * silt * fbm(x, y, .7, 3, 205); return z, np.maximum(np.maximum(cP, ca), .75 * cb), (P[..., 2] - .5) * .5 + (a[..., 2] - .5), silt, np.exp(-a[..., 3] / .03) * (1 - silt)
def ledge_top(x, y, s): b, up = lip_rock(x, y, s); return .10 * fbm(x, y, 8., 4, 65) + .035 * fbm(x, y, 1.9, 3, 69) + .02 * np.clip(s, 0, 40) + b * up + (1 - b) * clay(x, y)[0]
# Faults: the land has slipped along these lines. x, y of a point on it, direction (degrees right of straight ahead), how much lower its right side lies, how far along the line it reaches
FAULTS = [(-62, 232, -14, -3.0, 120), (86, 236, 22, 2.8, 120), (-128, 250, 9, 2.6, 110), (34, 330, -20, 3.4, 90), (178, 300, 14, -3.2, 120), (-30, 455, 16, 4.6, 190), (150, 430, 30, -4.2, 170), (-330, 1060, 4, -15, 420), (20, 1130, -9, 12, 420), (300, 1040, 21, -17, 420)]
def dip_at(x, y):
    """How much the beds lean, sag and are broken from place to place."""
    o = .010 * x - .004 * y + 6 * fbm(x, y, 1100., 2, 61) + 2.4 * fbm(x, y, 330., 2, 62)
    for fx, fy, d, th, L in FAULTS: c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); u, v = (x - fx) * c - (y - fy) * s, (x - fx) * s + (y - fy) * c; o = o + th * smooth((u + .5) / 1.0 + .5) * np.exp(-(v / L) ** 4) * np.exp(-np.maximum(u, 0) / (1.6 * L))
    return o * smooth((np.hypot(x, y) - 156) / 84)
def K_at(x, y):
    """Which height in the pile of beds comes to the surface here. The cliffs break off along its level lines; the floor has none."""
    e = E_at(x, y); return np.where(e > .25, np.clip(e, 0, TOP - 1) + dip_at(x, y), np.minimum(np.clip(e, 0, TOP - 1) + dip_at(x, y), .3))
def joint(H): return H if H < 16 else 16 * (H / 16) ** .5                                            # spacing of the main joints of a wall H metres high
def behind(H): return 2.2 + .26 * joint(H) + .13 * H                                               # how far behind its edge such a wall may reach
def backmap():
    """tex/land_back.npz: for every place close behind a cliff edge, the height of the foot of that cliff. There the ground mesh steps down, out of the way of the wall that stands there.
    Also how high loose rock may lie: close behind the edge as high as right in front of it (or it would hang over the rock like a blanket), further in it rises from the top of the wall like any slope of rubble."""
    from scipy.ndimage import distance_transform_edt as edt
    t = time.time(); o = {}; scree_at(np.zeros(1), np.zeros(1))
    for n, (x0, y0, w, h, dx) in dict(far=(-2700, -300, 5400, 3600, 3.0), near=NG).items():
        y, x = np.meshgrid(np.arange(y0, y0 + h, dx), np.arange(x0, x0 + w, dx), indexing="ij"); k = K_at(x, y); m = np.full(k.shape, 1e4, "f4"); a = m.copy(); L = m.copy(); dz = dip_at(x, y).astype("f4")
        for i, e0, lo, hi in WALLS:
            q = k >= e0
            if q.all() or not q.any(): continue
            bh = behind(hi - lo); d, (J, I) = edt(q, return_indices=True); d = (d * dx).astype("f4"); far_in = q & (d >= bh)
            if FLOOR + hi > 22: far_in &= edt(edt(far_in) * dx < .7 * bh) * dx < .7 * bh + dx          # what is left of a narrow butte would stand on its walls like a fin
            own = np.minimum(_s[n], L); front = own[J, I]; top = FLOOR + hi - dz; under = smooth((front - top + 2) / 2)                         # under: the heap in front has buried the wall, so it runs on over the edge
            on = q & ~far_in & (e0 - 1e-3 < m); m[on] = e0 - 1e-3; a[on] = (front + under * REST * d)[on]; rim_ = ~q & (edt(~q) < 2.6) & (e0 - 1e-3 < m); m[rim_] = e0 - 1e-3; a[rim_] = own[rim_] + .3       # also just before the edge: the map is coarser than the edge itself, and a strip left standing there would hide the wall
            L = np.where(q, np.minimum(L, np.maximum(top, front + under * REST * bh) + REST * np.maximum(d - bh, 0)), L).astype("f4")
        o[n], o[n + "h"], o[n + "l"] = m, a, L
    np.savez(ROOT / "tex" / "land_back.npz", **o); _b.clear(); print(f"behind the edges {time.time() - t:.0f} s")
REST = .78                                                                 # how steeply loose rock lies
_b = {}
def draw_back(x, y, k):
    """Lower the ground close behind a cliff edge to the foot of that cliff."""
    if not _b: z = np.load(ROOT / "tex" / "land_back.npz"); _b.update({n: z[n] for n in z.files})
    a = _pick(_b["far"], x, y, -2700, -300, 3.0, cv2.INTER_NEAREST); b = _pick(_b["near"], x, y, NG[0], NG[1], NG[4], cv2.INTER_NEAREST); return np.minimum(k, np.where(fine(x, y) > .5, b, a))
def apron(x, y, inner=False):
    """How high loose rock may lie behind a cliff edge. inner: only the limit further in, not the one right behind the edge, where a wall's own top lies."""
    draw_back(np.zeros(1), np.zeros(1), np.zeros(1)); f = fine(x, y) > .5; one = lambda c: np.where(f, _pick(_b["near" + c], x, y, NG[0], NG[1], NG[4], cv2.INTER_LINEAR), _pick(_b["far" + c], x, y, -2700, -300, 3.0, cv2.INTER_LINEAR)); return one("l") if inner else np.minimum(one("h"), one("l"))
_rim = {}
def rim(x, y):
    """The high ground behind us that the sun clears late: its height is chosen so that, where the great wall stands, first light reaches only the upper part."""
    c, s = math.cos(AZ), math.sin(AZ)
    if not _rim:
        u = np.arange(-1500, 1500, 10.0); t = np.linspace(500, 1700, 1201); A = ago(u[:, None] * c + t * s, -u[:, None] * s + t * c); w = np.array([np.interp(1062, a, t) for a in A]); P = np.stack([u * c + w * s, -u * s + w * c, 0 * u + 100], 1); th = world.seen_sun(P); _rim["u"], _rim["h"] = u, 108 + (w + 1000) * np.tan(np.radians(np.maximum(th, 0)))
    u = x * c - y * s; back = -(x * s + y * c); h = np.interp(u, _rim["u"], _rim["h"]) - 52 * np.exp(-((u + 334) / 52) ** 2) + 17 * fbm(u, 0 * u, 260., 3, 251) + 9 * fbm(u, 0 * u, 60., 4, 252); return h * np.exp(-((back - 1000) / 230) ** 2)
def height(x, y, detail=False, loose=True, back=None):
    """Height of the ground. back=1.0: as the ground mesh has it, drawn down behind the cliff edges. back="top": not drawn down, but with the loose rock behind the edges as the mesh has it."""
    x, y = np.asarray(x, float), np.asarray(y, float); e = E_at(x, y); ee = np.clip(e, 0, TOP - 1); dip = dip_at(x, y); k = np.clip(ee + dip, 0, TOP - 1); k0 = k; k = k if back is None or back == "top" else draw_back(x, y, k)
    z = np.interp(k, TE, TZ) - dip; fz, rd, rw = floor_z(x, y); w = smooth(e / 2.2); h = fz * (1 - w) + w * (FLOOR + z)
    onland = np.hypot(x, y) > 178; cut = smooth((11 - rd) / 5) * onland * w; h = h - cut * (1.6 + .8 * fbm(x, y, 30., 2, 66))
    if loose: b1, b2 = N.blocks2(x, y, 2.3, 104, .95, .6, .8), N.blocks2(x + 5, y, .95, 105, .95, .6, .8); fx, fy = .25 * x + .9 * fbm(x, y, 40., 2, 94) * 8, .25 * y; tl = (scree_at(x, y) if back is None else np.minimum(scree_at(x, y), apron(x, y, back == "top"))) + (.8 * fbm(x, y, 16., 5, 93) + .9 * (fbm(x, y, 13., 5, 95, .55, 2.1, True) - .55) + .5 * fbm(x, y, 2.6, 4, 96, .6) + .75 * (b1[..., 2] - .5) * smooth(b1[..., 3] / .22) + .42 * (b2[..., 2] - .5) * smooth(b2[..., 3] / .10) + 1.5 * (np.clip(streak_at(x, y), 0, 1) - .5)) * np.clip(np.hypot(x, y) / 200, .4, 1.8) - .5; heap = np.where(tl > h, tl, h); pile = heap - h; h = h + (heap - h) * (1 - (1 - smooth((rd - 7) / 34)) * onland)
    else: pile = 0 * h
    s = ledge(x, y); near_l = s > -14
    if near_l.any():
        pile2 = 1.5 * np.clip(1 + s / (2.4 + 1.2 * fbm(x, y, 9., 3, 67)), 0, 1) ** 1.6 + .25 * np.abs(fbm(x, y, 3., 4, 68)) * np.clip(1 + s / 4, 0, 1); h = np.where(s >= (.25 if back is None else 1.0), ledge_top(x, y, s), np.where(near_l, h + pile2, h))
    if hasattr(route, "cut"): h = route.cut(x, y, h, s)
    if detail: return h, dict(e=e, k=k, drawn=k0 - k, dip=dip, river=rd, riverw=rw, ledge=s, scree=pile)
    return h
@njit(parallel=True, fastmath=True, cache=True)
def march(Z, x0, y0, dx, Zf, fx0, fy0, fdx, ex, ey, ez, D, tmax):
    H, W = Z.shape; HF, WF = Zf.shape; o = np.empty(len(D), np.float32)
    def at(x, y):
        i, j = (x - x0) / dx, (y - y0) / dx
        if 1 < i < W - 2 and 1 < j < H - 2: a, b = int(i), int(j); u, v = i - a, j - b; return (Z[b, a] * (1 - u) + Z[b, a + 1] * u) * (1 - v) + (Z[b + 1, a] * (1 - u) + Z[b + 1, a + 1] * u) * v
        i, j = (x - fx0) / fdx, (y - fy0) / fdx; i, j = min(max(i, 0.0), WF - 1.01), min(max(j, 0.0), HF - 1.01); a, b = int(i), int(j); u, v = i - a, j - b; return (Zf[b, a] * (1 - u) + Zf[b, a + 1] * u) * (1 - v) + (Zf[b + 1, a] * (1 - u) + Zf[b + 1, a + 1] * u) * v
    for q in prange(len(D)):
        x, y, z = D[q]; t = 1.0; p = 1.0; hit = False
        while t < tmax:
            if ez + t * z < at(ex + t * x, ey + t * y): hit = True; break
            p = t; t += max(.05, .0025 * t)
        if hit:
            a, b = p, t
            for _ in range(10):
                m = (a + b) / 2
                if ez + m * z < at(ex + m * x, ey + m * y): b = m
                else: a = m
            o[q] = b
        else: o[q] = -1
    return o
@njit(parallel=True, fastmath=True, cache=True)
def shade(Z, x0, y0, dx, Zf, fx0, fy0, fdx, P, S):
    H, W = Z.shape; HF, WF = Zf.shape; o = np.empty(len(P), np.float32)
    def at(x, y):
        i, j = (x - x0) / dx, (y - y0) / dx
        if 1 < i < W - 2 and 1 < j < H - 2: a, b = int(i), int(j); u, v = i - a, j - b; return (Z[b, a] * (1 - u) + Z[b, a + 1] * u) * (1 - v) + (Z[b + 1, a] * (1 - u) + Z[b + 1, a + 1] * u) * v
        i, j = (x - fx0) / fdx, (y - fy0) / fdx; i, j = min(max(i, 0.0), WF - 1.01), min(max(j, 0.0), HF - 1.01); a, b = int(i), int(j); u, v = i - a, j - b; return (Zf[b, a] * (1 - u) + Zf[b, a + 1] * u) * (1 - v) + (Zf[b + 1, a] * (1 - u) + Zf[b + 1, a + 1] * u) * v
    for q in prange(len(P)):
        x, y, z = P[q]; t = .6 if x * x + y * y < 5e4 else 5.0; v = 1.0
        while t < 1500 and z + t * S[q, 2] < 500:
            if z + .25 + t * S[q, 2] < at(x + t * S[q, 0], y + t * S[q, 1]): v = 0.0; break
            t *= 1.07
        o[q] = v
    return o
COL = np.array([(.50, .42, .33), (.40, .36, .32), (.085, .070, .075), (.36, .20, .13), (.58, .52, .44), (.20, .172, .168), (.43, .30, .19)])
def view(name="look/land/view.jpg", w=1920, h=1080, tilt=10.5, eye=(0, 0, 2.8), yaw=0.0, dn=.3):
    t0 = time.time(); y, x = np.meshgrid(np.arange(-20, 330, dn), np.arange(-230, 230, dn), indexing="ij"); Z = height(x, y).astype("f4"); yf, xf = np.meshgrid(np.arange(-300, 3300, 3.), np.arange(-2700, 2700, 3.), indexing="ij"); Zf = height(xf, yf).astype("f4"); print(f"heights {time.time() - t0:.0f} s", flush=True)
    f = w / 2; px, py = np.meshgrid(np.arange(w) + .5 - w / 2, h / 2 - np.arange(h) - .5); T = math.radians(tilt); D = np.stack([px / f, np.full_like(px, 1.0), py / f], -1); D /= np.linalg.norm(D, axis=-1, keepdims=True); c, s = math.cos(T), math.sin(T); D = np.stack([D[..., 0], D[..., 1] * c + D[..., 2] * s, -D[..., 1] * s + D[..., 2] * c], -1).reshape(-1, 3)
    if yaw: a = math.radians(yaw); D = np.stack([D[:, 0] * math.cos(a) + D[:, 1] * math.sin(a), -D[:, 0] * math.sin(a) + D[:, 1] * math.cos(a), D[:, 2]], -1)
    t = march(Z, -230, -20, dn, Zf, -2700, -300, 3., *eye, D, 3600.0); hit = t > 0; P = np.array(eye) + D * t[:, None]; X, Y = P[:, 0], P[:, 1]; e = np.where(t < 300, dn, 3.0)
    hh = lambda a, b: np.where((np.abs(a) < 225) & (b > -18) & (b < 325), _pick(Z, a, b, -230, -20, dn, cv2.INTER_LINEAR), _pick(Zf, a, b, -2700, -300, 3., cv2.INTER_LINEAR)); nx, ny = (hh(X - e, Y) - hh(X + e, Y)) / (2 * e), (hh(X, Y - e) - hh(X, Y + e)) / (2 * e); n = np.stack([nx, ny, np.ones_like(nx)], -1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    th = world.seen_sun(P); L = np.load(ROOT / "tex" / "light.npz"); sun = np.stack([np.interp(th, L["theta"], L["sun"][:, k]) for k in range(3)], -1); amb = np.stack([np.interp(th, L["theta"], L["amb"][:, k]) for k in range(3)], -1); S = world.to_sun(th); vis = shade(Z, -230, -20, dn, Zf, -2700, -300, 3., P, S) * np.clip((n * S).sum(1), 0, 1)
    zz = np.clip(P[:, 2] - FLOOR, 0, TOP - 1); col = COL[RK[np.clip(np.searchsorted(RZ, zz) - 1, 0, len(RK) - 1)]]; steep = np.clip((.85 - n[:, 2]) / .25, 0, 1)[:, None]; col = col * steep + (1 - steep) * np.array([.50, .42, .33]); frost = np.clip((4 - th) / 6, 0, 1)[:, None] * (1 - steep * .75); col = col * (1 - frost) + frost * .8
    q = near(X, Y, RIVER); water = (q[..., 0] < 5.5) & (P[:, 2] < WATER_RIVER + .2) | (np.hypot(X - 4, Y - 35) < 5) & (P[:, 2] < WATER_POOL + .05); star = np.array([.35, .5, 1.0]) * .05; bounce = sun * np.sin(np.radians(np.clip(th, 0, 90)))[:, None] * .45 * (.5 - .4 * n[:, 2:3])
    rgb = col / np.pi * (sun * vis[:, None] + amb * (.5 + .5 * n[:, 2:3]) + bounce * .6 + star * (.4 + .6 * n[:, 2:3])); rgb[water] = np.array([.012, .02, .03]); d = np.clip(t, 10, 12000); ph = np.degrees(np.arctan2(D[:, 0], D[:, 1])) - world.SUN_AZ
    from scipy.ndimage import map_coordinates
    c2 = [np.interp(np.log(d), np.log(L["dist"]), np.arange(96)), (ph + 180) / 5]; haze = np.stack([map_coordinates(L["haze"][..., k], c2, order=1, mode="nearest") for k in range(3)], -1); tr = np.stack([np.interp(d, L["dist"], L["trans"][:, k]) for k in range(3)], -1); rgb = rgb * tr + haze
    sky = np.load(ROOT / "tex" / "sky_front.npy"); az, el = np.arctan2(D[:, 0], D[:, 1]), np.arcsin(D[:, 2]); si = sky[np.clip(((np.pi / 2 - el) / np.pi * 512).astype(int), 0, 511), ((az + np.pi) / (2 * np.pi) * 1024).astype(int) % 1024]; rgb = np.where(hit[:, None], rgb, si); img = rgb.reshape(h, w, 3) * 1.4
    img = np.clip(img * (2.51 * img + .03) / (img * (2.43 * img + .59) + .14), 0, 1) ** (1 / 2.2); cv2.imwrite(str(ROOT / name), (img[..., ::-1] * 255).astype("u1"), [cv2.IMWRITE_JPEG_QUALITY, 92]); print(f"{name} {time.time() - t0:.0f} s")
if __name__ == "__main__":
    if "build" in sys.argv: build(); scree(); backmap()
    if "back" in sys.argv: backmap()
    if "scree" in sys.argv: scree()
    if "view" in sys.argv: view()
