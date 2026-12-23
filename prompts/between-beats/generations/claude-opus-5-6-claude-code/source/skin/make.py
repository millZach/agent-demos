"""Bakes the cheek: relief, colour, wetness, beads and down. Processor only, 4 threads:  py/bin/python skin/make.py [--keep-relief]   (--keep-relief: only colour, wetness and beads change)
Everything lies on ONE log-polar sheet round the axis (u = angle, v = ring), so that the grain is equally fine in the picture at every step of the zoom.
Ring radius: rho(v) = A * (exp(K v) - 1). Lengths in millimetres, view space. Writes skin/out/."""
import os
for _n in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_n, "4")                               # our share of the machine
import json, math, os, sys, time
import numpy as np, cv2
from numba import njit, prange
from scipy.spatial import Delaunay, cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + "/out"; os.makedirs(OUT, exist_ok=True)
NT, A, RMAX, DEC = 6144, .05, 62.0, 4
K = 2 * math.pi / NT; NR = int(math.log(RMAX / A + 1) / K) // DEC * DEC
rho = A * np.expm1(K * np.arange(NR)); T0 = time.time()
KEEP = 24.0                                                       # relief is whole up to here and gone at 31


def say(*a):
    print(f"{time.time() - T0:6.1f} s", *a, flush=True)


# ------------------------------------------------------------------ noise
@njit(cache=True, inline="always")
def h2(i, j, s):
    n = (i * 374761393 + j * 668265263 + s * 1274126177) & 0xFFFFFFFF; n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF; n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF; return n ^ (n >> 15)


@njit(cache=True, inline="always")
def rnd(i, j, s):
    return h2(i, j, s) / 4294967296.0


@njit(cache=True)
def noise(x, y, s):
    i = math.floor(x); j = math.floor(y); u = x - i; v = y - j; i = int(i); j = int(j); fu = u * u * u * (u * (u * 6 - 15) + 10); fv = v * v * v * (v * (v * 6 - 15) + 10); o = 0.0
    for a in range(2):
        for b in range(2):
            t = rnd(i + a, j + b, s) * 6.2831853; o += (math.cos(t) * (u - a) + math.sin(t) * (v - b)) * (fu if a else 1 - fu) * (fv if b else 1 - fv)
    return o * 1.5


@njit(cache=True)
def fbm(x, y, s, n):
    o = 0.0; a = 1.0
    for k in range(n):
        o += a * noise(x, y, s + k * 17); x, y = 1.62 * x + 1.18 * y + 3.1, -1.18 * x + 1.62 * y + 7.7; a *= .5
    return o


@njit(cache=True)
def cells(x, y, s):
    """Distance to the nearest edge between cells, the cell's random number, and the offset from its middle."""
    i = int(math.floor(x)); j = int(math.floor(y)); b1 = 9.0; b2 = 9.0; id_ = 0; mx = my = 0.0; m2x = m2y = 0.0
    for a in range(-2, 3):
        for b in range(-2, 3):
            px = i + a + .12 + .76 * rnd(i + a, j + b, s) - x; py = j + b + .12 + .76 * rnd(i + a, j + b, s + 5) - y; d = px * px + py * py
            if d < b1:
                b2 = b1; m2x, m2y = mx, my; b1 = d; id_ = h2(i + a, j + b, s + 9); mx, my = px, py
            elif d < b2:
                b2 = d; m2x, m2y = px, py
    l = math.sqrt((m2x - mx) ** 2 + (m2y - my) ** 2) + 1e-9; return (b2 - b1) / (2 * l), id_ / 4294967296.0, mx, my


# ------------------------------------------------------------------ points, nets
@njit(cache=True)
def darts(R, gap, n, seed, fixed):
    """Points at least `gap` apart in a disc, `fixed` first."""
    np.random.seed(seed); g = gap / 1.4142; N = int(2 * R / g) + 5; grid = -np.ones((N, N), np.int64); out = np.empty((n + len(fixed), 2)); m = 0
    for k in range(n + len(fixed)):
        if k < len(fixed):
            x, y = fixed[k]
        else:
            r = R * math.sqrt(np.random.random()); t = 6.2831853 * np.random.random(); x, y = r * math.cos(t), r * math.sin(t)
        i = int((x + R) / g) + 1; j = int((y + R) / g) + 1; ok = 0 < i < N and 0 < j < N
        if ok and k >= len(fixed):
            for a in range(max(i - 2, 0), min(i + 3, N)):
                for b in range(max(j - 2, 0), min(j + 3, N)):
                    q = grid[a, b]
                    if q >= 0 and (out[q, 0] - x) ** 2 + (out[q, 1] - y) ** 2 < gap * gap:
                        ok = False
        if ok:
            out[m, 0] = x; out[m, 1] = y; grid[i, j] = m; m += 1
    return out[:m]


def net(P, longest):
    tri = Delaunay(P).simplices; e = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); e.sort(axis=1); e = np.unique(e, axis=0); l = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1); return e[l < longest]


@njit(cache=True)
def hash_segments(S, reach, R, g):
    """Which segments lie near each square of a grid: start, list."""
    N = int(2 * R / g) + 2; cnt = np.zeros(N * N + 1, np.int64)
    for pas in range(2):
        if pas:
            start = np.zeros(N * N + 1, np.int64); start[1:] = np.cumsum(cnt[:-1]); lst = np.empty(start[-1] + 1, np.int64); cnt[:] = 0
        for k in range(len(S)):
            x0, y0, x1, y1 = S[k, 0], S[k, 1], S[k, 2], S[k, 3]
            for i in range(max(int((min(x0, x1) - reach + R) / g), 0), min(int((max(x0, x1) + reach + R) / g) + 1, N)):
                for j in range(max(int((min(y0, y1) - reach + R) / g), 0), min(int((max(y0, y1) + reach + R) / g) + 1, N)):
                    cx = (i + .5) * g - R; cy = (j + .5) * g - R; dx, dy = x1 - x0, y1 - y0; u = min(max(((cx - x0) * dx + (cy - y0) * dy) / (dx * dx + dy * dy + 1e-12), 0), 1); d = math.hypot(x0 + u * dx - cx, y0 + u * dy - cy)
                    if d < reach + g * .71:
                        c = i * N + j
                        if pas:
                            lst[start[c] + cnt[c]] = k
                        cnt[c] += 1
    return start, lst, N


@njit(cache=True)
def groove(x, y, S, start, lst, N, R, g, cap):
    """Depth of the net at a point. S: x0 y0 x1 y1 depth width. Overlapping grooves join softly."""
    i = int((x + R) / g); j = int((y + R) / g)
    if i < 0 or j < 0 or i >= N or j >= N:
        return 0.0
    c = i * N + j; o = 0.0
    for m in range(start[c], start[c + 1]):
        k = lst[m]; x0, y0 = S[k, 0], S[k, 1]; dx = S[k, 2] - x0; dy = S[k, 3] - y0; u = min(max(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-12), 0), 1); d2 = (x0 + u * dx - x) ** 2 + (y0 + u * dy - y) ** 2; w = S[k, 5]
        q = math.sqrt(d2 / (w * w) + .09) - .3; v = S[k, 4] * (.72 * math.exp(-q * 1.5) + .28 * math.exp(-q * .42)) * (1 - .35 * math.sin(u * 3.14159)); o += v ** 3
    return cap * math.tanh(o ** (1 / 3) / cap)


@njit(parallel=True, cache=True)
def relief(rho, NT, KEEP, nets, pores, pstart, plst, pN, R, pg):
    NR = len(rho); H = np.zeros((NR, NT), np.float32); C = np.zeros((NR, NT), np.float32); D = np.zeros((NR, NT), np.float32); (n1, n2, n3) = nets
    for a in prange(NR):
        r = rho[a]; fade = min(max((31 - r) / (31 - KEEP), 0), 1); fade = fade * fade * (3 - 2 * fade)
        if fade <= 0:
            continue
        px = max(r, .02) * 6.2831853 / NT; near = 1 / (1 + (px / .008) ** 4)                    # how well this ring can hold the finest grain
        for b in range(NT):
            t = 6.2831853 * b / NT; x, y = r * math.cos(t), r * math.sin(t); k = min(r / .6, 1); k = k * k
            wx = .11 * noise(x * .9, y * .9, 1) + .045 * noise(x * 3.1, y * 3.1, 2) + .012 * noise(x * 11, y * 11, 3); wy = .11 * noise(x * .9, y * .9, 4) + .045 * noise(x * 3.1, y * 3.1, 5) + .012 * noise(x * 11, y * 11, 6); X = x + wx * k; Y = y + wy * k
            soft = .75 + .5 * noise(x * .23, y * .23, 7); g1 = groove(X, Y, *n1, .15) * soft; g2 = groove(X, Y, *n2, .05) * (1.0 + .5 * noise(x * .5, y * .5, 8)); g3 = groove(X, Y, *n3, .017) if near > .02 else 0.0
            h = -g1 - g2 * (1 - .6 * min(g1 / .05, 1)) - g3 * near; cell = g1
            # pores: soft funnels with a slightly raised, uneven lip
            i = int((X + R) / pg); j = int((Y + R) / pg); inp = 0.0
            if 0 <= i < pN and 0 <= j < pN:
                for m in range(pstart[i * pN + j], pstart[i * pN + j + 1]):
                    q = plst[m]; dx = X - pores[q, 0]; dy = Y - pores[q, 1]; an = pores[q, 4]; ca, sa = math.cos(an), math.sin(an); ex = (ca * dx + sa * dy) / pores[q, 5]; ey = (-sa * dx + ca * dy) * pores[q, 5]; d = math.hypot(ex, ey) / pores[q, 2]
                    if d < 5:
                        d *= 1 + .22 * noise(dx / pores[q, 2] * .9 + q, dy / pores[q, 2] * .9, 11); f = 1 / (1 + (d / .95) ** 3.2); h += pores[q, 3] * (-f + .13 * math.exp(-((d - 1.9) / .75) ** 2)); inp = max(inp, f)
            # scales of the horny layer: thin plates, each a little higher or tilted, with loose edges on the ridges
            e, id_, mx, my = cells(X * 6.4 + .9 * noise(X * 5, Y * 5, 21), Y * 8.2 + .9 * noise(X * 5, Y * 5, 22), 31); dry = min(max(.45 + .9 * noise(x * .33, y * .33, 23) + .4 * noise(x * 1.3, y * 1.3, 24), 0), 1); ridge = 1 / (1 + (g1 / .018) ** 2)
            fl = (id_ - .3) * .0065 + (id_ * 7 % 1 - .5) * .009 * mx + (id_ * 13 % 1 - .5) * .009 * my; h += fl * min(e / .05, 1) * (.3 + .7 * dry) * ridge * (1 - inp)
            # single horny cells, about 38 micrometres
            if near > .02:
                e, id2, mx, my = cells(X * 26, Y * 26, 41); h += near * (1 - inp * .6) * (.0011 * (id2 - .5) - .0016 * math.exp(-e / .06) + .0012 * (id2 * 5 % 1 - .5) * mx)
                h += near * .0006 * fbm(X * 70, Y * 70, 51, 2); cl = math.exp(-(r / 1.7) ** 2)
                h += cl * (.0030 * (id2 * 11 % 1 - .5) + .0060 * (id2 * 5 % 1 - .5) * mx + .0060 * (id2 * 3 % 1 - .5) * my + .0022 * math.exp(-((e - .13) / .07) ** 2) - .0030 * math.exp(-(e / .045) ** 2) + .0007 * fbm(X * 210, Y * 150, 53, 3))
            if r < .24:
                ct, st = math.cos(t), math.sin(t); q = 1 - min(max((r - .13) / .11, 0), 1); q = q * q * (3 - 2 * q); rr = r + .012 * fbm(ct * 3, st * 3 + r * 9, 101, 3); h = h * (1 - .7 * q) + q * (.0030 * fbm(ct * 6 + r * 9, st * 6 - r * 5, 103, 5) + .0016 * fbm(rr * 60, 3.2 * ct + 4 * st, 105, 3) + .0014 * fbm(ct * 22 + r * 20, st * 22 + r * 50, 107, 4))
            h += .0045 * fbm(x * 4.3, y * 4.3, 61, 4) + .018 * noise(x * .8, y * .8, 62) + .03 * noise(x * .27, y * .27, 63)
            H[a, b] = h * fade; C[a, b] = (g1 / .05 + inp) * fade; D[a, b] = dry * ridge * fade
    return H, C, D


@njit(parallel=True, cache=True)
def paint(rho, NT, KEEP, C, frk, vs, base):
    """Colour under the surface: blotches, freckles as soft brown clouds, faint red threads. Linear RGB."""
    NR = len(rho); O = np.zeros((NR, NT, 3), np.float32); F = np.zeros((NR, NT), np.float32)
    for a in prange(NR):
        r = rho[a]; fade = min(max((31 - r) / (31 - KEEP), 0), 1); fade = fade * fade * (3 - 2 * fade)
        for b in range(NT):
            t = 6.2831853 * b / NT; x, y = r * math.cos(t), r * math.sin(t); red = .55 * fbm(x * .21, y * .21, 71, 4) + .5 * fbm(x * 1.4, y * 1.4, 72, 4); lum = .5 * fbm(x * .5, y * .5, 73, 3) + .5 * fbm(x * 5, y * 5, 74, 3); yel = fbm(x * .8, y * .8, 75, 3)
            m = 0.0; wx = x + .42 * fbm(x * 1.5, y * 1.5, 76, 3); wy = y + .42 * fbm(x * 1.5, y * 1.5, 77, 3)
            if fade > 0:
                for k in range(len(frk)):
                    dx = wx - frk[k, 0]; dy = wy - frk[k, 1]; R = frk[k, 2]
                    if abs(dx) < 2.4 * R and abs(dy) < 2.4 * R:
                        ca, sa = math.cos(frk[k, 4]), math.sin(frk[k, 4]); q = math.hypot((ca * dx + sa * dy) * frk[k, 5], (-sa * dx + ca * dy) / frk[k, 5]) / R; m = m + frk[k, 3] / (1 + (q / .82) ** 5) * (1 - .5 * m)
            m *= fade * (1 + .42 * fbm(x * 3.4, y * 3.4, 78, 4)) * (1 - .22 * min(C[a, b], 1.2)); m = min(max(m, 0), 1.3)
            v = groove(x + .1 * noise(x * 2.4, y * 2.4, 79) + .05 * noise(x * 7, y * 7, 80), y + .1 * noise(x * 2.4, y * 2.4, 81) + .05 * noise(x * 7, y * 7, 82), *vs, .9) * fade * (.6 + .7 * noise(x * .6, y * .6, 83)) if fade > 0 else 0.0; v = max(v, 0)
            g = 1 + .10 * lum * fade; c = min(C[a, b], 1.3)
            O[a, b, 0] = base[0] * g * (1 + .02 * red * fade) * math.exp(-.25 * m - .05 * v - .02 * c); O[a, b, 1] = base[1] * g * (1 - .11 * red * fade) * math.exp(-.62 * m - .70 * v - .08 * c); O[a, b, 2] = base[2] * g * (1 - .11 * red * fade - .10 * yel * fade) * math.exp(-1.05 * m - .7 * v - .09 * c); F[a, b] = m
    return O, F


# ------------------------------------------------------------------ sheet <-> plane
def where(x, y):
    r = np.hypot(x, y); return np.log(r / A + 1) / K, (np.arctan2(y, x) % (2 * math.pi)) / K


def on(M, x, y, order=1):
    v, u = where(np.asarray(x, float), np.asarray(y, float)); return map_coordinates(M, [np.minimum(v, M.shape[0] - 1), u], order=order, mode="grid-wrap")


def base_shape(x, y):
    """The smooth cheek, z in millimetres: person's when it exists, else the stand-in."""
    f = os.path.dirname(HERE) + "/person/out/cheek.npz"
    if os.path.exists(f) and "--standin" not in sys.argv:
        import cheek; return cheek.surface(f, x, y)
    return .35 - x * x / 90 - y * y / 140


def drop0(P, e, keep):
    """Creases that end in the pore on the axis, but for the nearest to the given directions: no star of folds round it."""
    a = np.arctan2(P[e[:, 1], 1], P[e[:, 1], 0]) % (2 * math.pi); z = e[:, 0] == 0; hold = np.zeros(len(e), bool)
    for k in keep:
        d = np.where(z, np.abs((a - k + math.pi) % (2 * math.pi) - math.pi), 9); hold[np.argmin(d)] = True
    return z & ~hold


def her_colour():
    """The face's painted colour, freckles and all, on every 4th point of the sheet: person/tex.py asked at the same places of her undistorted head as in the face."""
    here = os.path.dirname(HERE) + "/person"; sys.path.insert(0, here); import ictface, pose, tex; from scipy.interpolate import LinearNDInterpolator as LI, NearestNDInterpolator as NN
    v = pose.she(); T = pose.tri(); N = pose.normals(v, T); front = np.zeros(len(v), bool); front[np.unique(T[(N[T].mean(1)[:, 2] > .05)])] = True; m = front & (np.abs(v[:, 0]) < 6.5) & (np.abs(v[:, 1]) < 6.5); m[9409:] = False; neutral = ictface.mix(pose.ids(), {}).astype(float)
    i, j = np.arange(0, NR + 4, 4), np.arange(0, NT, 4); R = np.minimum(A * np.expm1(K * i), 44)[:, None]; X, Y = (R * np.cos(j * K)).ravel(), (R * np.sin(j * K)).ravel(); Q = LI(v[m, :2] * 10, neutral[m])(X, Y); bad = ~np.isfinite(Q[:, 0]); Q[bad] = NN(v[m, :2] * 10, neutral[m])(X[bad], Y[bad]); say("places on the head", int(bad.sum()), "outside")
    import hashlib; mark = hashlib.md5(b"".join(open(f"{here}/{n}.py", "rb").read() for n in ("tex", "pose", "ictface", "hair"))).hexdigest(); old = f"{OUT}/her_colour_{mark}.npy"          # a minute's work: kept until the face's own code changes
    C = np.load(old) if os.path.exists(old) else tex.paint(Q.astype(np.float32), None, neutral)[0].reshape(len(i), len(j), 3).astype(np.float32); sys.path.remove(here); np.save(old, C); C = np.concatenate([C, C[:, :1]], 1); vv, uu = np.meshgrid(np.arange(NR, dtype=np.float32) / 4, np.arange(NT, dtype=np.float32) / 4, indexing="ij"); say("her colour", C[:, :, 0].mean()); return cv2.remap(C, uu, vv, cv2.INTER_LINEAR)


def main():
    rng = np.random.default_rng(5); R = 33.0
    # points: pores first, then the crossings between them, then the finer nets
    pore = darts(R, .92, 9000, 3, np.zeros((1, 2))); n = len(pore); size = np.exp(rng.normal(math.log(.072), .32, n)).clip(.035, .15); size[0] = .085
    pores = np.column_stack([pore, size, size * rng.uniform(.55, 1.05, n), rng.uniform(0, 6.28, n), rng.uniform(.78, 1.0, n)]); pores[0, 3] = 0       # the pore on the axis is built in geometry (scene side)
    say(n, "pores"); P1 = darts(R, .55, 40000, 4, pore); e = net(P1, 1.6); e = e[(rng.random(len(e)) > .30) | (e[:, 0] < n) & (rng.random(len(e)) > .12)]
    e = e[~drop0(P1, e, (2.0, 5.7))]; dirn = P1[e[:, 1]] - P1[e[:, 0]]; ang = np.arctan2(dirn[:, 1], dirn[:, 0]); lead = .5 + .5 * np.cos(2 * (ang - 2.35)); dep = rng.lognormal(math.log(.046), .42, len(e)) * (.62 + .7 * lead); wid = rng.uniform(.035, .062, len(e)) * (.8 + .5 * lead); S1 = np.column_stack([P1[e[:, 0]], P1[e[:, 1]], dep, wid]); say(len(S1), "main creases")
    P2 = darts(R, .235, 200000, 6, P1); e = net(P2, .6); e = e[(rng.random(len(e)) > .28) & (e[:, 0] > 0)]; S2 = np.column_stack([P2[e[:, 0]], P2[e[:, 1]], rng.lognormal(math.log(.0135), .45, len(e)), rng.uniform(.016, .030, len(e))]); say(len(S2), "second creases")
    P3 = darts(11.0, .085, 200000, 7, P2[np.hypot(*P2.T) < 10.9]); e = net(P3, .22); e = e[(rng.random(len(e)) > .3) & (e[:, 0] > 0)]; S3 = np.column_stack([P3[e[:, 0]], P3[e[:, 1]], rng.lognormal(math.log(.0045), .45, len(e)), rng.uniform(.006, .011, len(e))]); say(len(S3), "third creases")
    pack = lambda S, reach, g, R: (S, *hash_segments(S, reach, R, g), R, g); nets = (pack(S1, .34, .12, R), pack(S2, .14, .06, R), pack(S3, .05, .03, 11.2)); ps = np.column_stack([pores[:, :2], pores[:, :2] + 1e-6]); pst, pls, pN = hash_segments(ps, .6, R, .2)
    old = f"{OUT}/relief.npz"; H, C, D = (np.load(old)[k] for k in "HCD") if "--keep-relief" in sys.argv and os.path.exists(old) else relief(rho, NT, KEEP, nets, pores, pst, pls, pN, R, .2); say("relief", float(H.min()), float(H.max()))
    if "--keep-relief" not in sys.argv:
        np.savez(old, H=H, C=C, D=D)
    # freckles in clusters, of every size; none exactly on the axis
    fr = []; cl = rng.normal(0, 13, (9, 2))
    for k in range(330):
        c = cl[rng.integers(len(cl))] + rng.normal(0, 4.5, 2) if rng.random() < .6 else rng.uniform(-30, 30, 2); s = float(np.clip(np.exp(rng.normal(math.log(.46), .55)), .14, 1.9)); fr.append([*c, s, rng.uniform(.22, .95) * (1 if s > .35 else .7), rng.uniform(0, 6.28), rng.uniform(.75, 1.0)])
    fr += [[-3.1, 1.5, 1.15, .85, .4, .85], [2.9, -1.9, .85, .8, 1.4, .9], [5.8, 2.4, 1.4, .75, 2.2, .8], [-6.2, -2.6, 1.0, .85, .1, .9], [.9, 3.6, .6, .6, .1, .9], [-1.5, -1.1, .35, .5, .1, .8]]; fr = np.array(fr); fr = fr[np.hypot(fr[:, 0], fr[:, 1]) - fr[:, 2] > .15]
    # threads of tiny vessels: wandering, branching
    vs = []

    def thread(p, a, w, l):
        for _ in range(int(l / .22)):
            a += rng.normal(0, .33); q = p + .22 * np.array([math.cos(a), math.sin(a)]); vs.append([*p, *q, .75 * w / .05, w]); p = q; w *= .992
            if rng.random() < .05 and w > .022:
                thread(p, a + rng.choice([-1, 1]) * rng.uniform(.5, 1.0), w * .75, l * .45)
    for _ in range(46):
        thread(rng.uniform(-28, 28, 2), rng.uniform(0, 6.28), rng.uniform(.03, .065), rng.uniform(4, 11))
    for p in ([-4.5, 2.2], [3.6, .9], [-2.0, -2.4]):
        thread(np.array(p), rng.uniform(0, 6.28), .05, 7)
    vs = np.array(vs); say(len(fr), "freckles", len(vs), "bits of vessel"); base = np.array([.60, .36, .27]); f = os.path.dirname(HERE) + "/person/out/cheek.npz"
    face = her_colour() if os.path.exists(f) and "--standin" not in sys.argv else None
    if face is not None:                                          # her own colour and freckles, the very same function that paints the face
        base = np.ones(3); fr = np.array([[99., 99., .1, 0, 0, 1]])
    O, F = paint(rho, NT, KEEP, C, fr, pack(vs, .30, .15, R), base); say("colour")
    if face is not None:
        O *= face; say("face colour")
    # ---- water: beads. Most in loose groups, sizes from .1 to 1.25 mm radius
    beads = [[-2.05, .95, .62], [1.55, -1.0, .40], [2.35, 1.15, .74], [-1.05, -1.25, .28], [.55, 1.02, .21], [-.92, .38, .13], [.98, .18, .10], [.30, -.78, .115], [-4.9, -1.5, 1.05], [5.6, -.7, 1.2], [-.35, 2.75, .52], [4.0, 3.6, .8], [-6.9, 2.7, 1.2], [.6, -3.35, .72], [7.7, -3.3, .95], [-3.4, -3.9, .6]]; fixed = len(beads)
    groups = rng.uniform(-25, 25, (26, 2))
    for k in range(60000):
        if len(beads) >= 1900:
            break
        big = len(beads) < 62; r = float(.32 + .95 * rng.random() ** 2.2 if big else np.clip(np.exp(rng.normal(math.log(.095), .62)), .03, .45)); c = groups[rng.integers(len(groups))] + rng.normal(0, 3.2, 2) if rng.random() < .55 else rng.uniform(-28, 28, 2)
        d = math.hypot(*c)
        if d > 29 or d < r + .62:
            continue
        B = np.array(beads)
        if (np.hypot(B[:, 0] - c[0], B[:, 1] - c[1]) > (B[:, 2] + r) * 1.16 + .03).all() and math.hypot(c[0] + 1.55, c[1] - .2) > r + .0:
            beads.append([*c, r])
    beads = np.array(beads); say(len(beads), "beads")
    np.savez(f"{OUT}/plan.npz", beads=beads, pores=pores, NT=NT, NR=NR, A=A, K=K, DEC=DEC, P1=P1)
    # wet film: patches between the beads; fills the creases, so its shine has a calmer surface
    X = rho[:, None] * np.cos(np.arange(NT) * K)[None]; Y = rho[:, None] * np.sin(np.arange(NT) * K)[None]
    # ---- split the relief: what the mesh carries, what the shader adds on top
    lowH = cv2.GaussianBlur(np.pad(H, ((0, 0), (16, 16)), mode="wrap"), (0, 0), 1.9)[:, 16:-16]; mesh = lowH[::DEC, ::DEC]; up = cv2.resize(np.pad(mesh, ((0, 1), (1, 2)), mode="edge"), None, fx=DEC, fy=DEC, interpolation=cv2.INTER_LINEAR)
    mm = np.pad(mesh, ((0, 1), (0, 1)), mode="wrap"); mm[-1] = mm[-2]; vv, uu = np.meshgrid(np.arange(NR) / DEC, np.arange(NT) / DEC, indexing="ij"); up = cv2.remap(mm.astype(np.float32), uu.astype(np.float32), vv.astype(np.float32), cv2.INTER_LINEAR); del uu, vv
    rest = H - up; lo, hi = np.percentile(rest, [.001, 99.999]); lo, hi = float(min(lo, -.004)), float(max(hi, .004)); np.save(f"{OUT}/mesh_h.npy", mesh)
    # sheets are written with ring 0 at the bottom row (v = 0)
    import threading; jobs = []

    def write(n, im):
        jobs.append(threading.Thread(target=cv2.imwrite, args=(f"{OUT}/{n}.png", im[::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1]))); jobs[-1].start()
    write("rest", np.clip((rest - lo) / (hi - lo) * 65535, 0, 65535).astype(np.uint16)); say("rest", lo, hi)
    srgb = lambda c: np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); write("colour", np.clip(srgb(O[..., ::-1]) * 255 + .5, 0, 255).astype(np.uint8))
    calm = cv2.GaussianBlur(np.pad(H, ((0, 0), (64, 64)), mode="wrap"), (0, 0), 9)[:, 64:-64]; hollow = np.clip((calm - H) / .02, 0, 1)
    wet = wetness(X.astype(np.float32), Y.astype(np.float32)); wet = np.clip(wet * (.55 + .6 * hollow) + .25 * hollow, 0, 1); under = np.zeros((NR, NT), np.float32)
    write("mask", np.dstack([np.clip(D, 0, 1), np.clip(C / 1.3, 0, 1), wet]).astype(np.float32).__mul__(255).astype(np.uint8))     # R wet, G crease, B dry ridge
    [j.join() for j in jobs]; json.dump(dict(lo=lo, hi=hi, base=np.ones(3).tolist()), open(f"{OUT}/plan.json", "w")); say("done")


@njit(parallel=True, cache=True)
def wetness(X, Y):
    O = np.zeros(X.shape, np.float32)
    for a in prange(X.shape[0]):
        for b in range(X.shape[1]):
            x, y = X[a, b], Y[a, b]; v = .42 + 1.25 * fbm(x * .36 + 4, y * .30, 91, 4) + .25 * noise(x * 2.7, y * 2.7, 95); v = min(max((v - .25) / .5, 0), 1); O[a, b] = v * v * (3 - 2 * v)
    return O


if __name__ == "__main__":
    main()
