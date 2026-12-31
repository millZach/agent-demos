"""Sculpts the hands with numpy and numba and writes hands/tex/<name>.npz (points, faces, skin weights, shading data). No Blender.
  py/bin/python hands/sculpt.py [R L S] [--h 0.6]
A hand is a set of lofts (one bony, fleshy tube per finger, measured station by station) melted into a palm slab with its muscle pads,
then displaced by tendons, veins, creases, knuckle folds and nail beds. All lengths here in millimetres, right hand, sculpted pose skel.REST.
R and L use different seeds, veins and creases, so that they are not copies of each other. S is the stranger's."""
import math, os, sys, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
import numba as nb
from scipy import sparse
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
import skel

OUT = "/root/worlds/cache/woman/hand"
WHO = {
    "WR": dict(seed=71, size=.945, girth=.875, vein=.26, tendon=.50, fold=.80, nail=1.0, lump=.75),        # a woman of thirty: slim, long fingers, tendons to see, veins hardly
    "WL": dict(seed=83, size=.945, girth=.865, vein=.24, tendon=.46, fold=.78, nail=1.0, lump=.75),
    "K": dict(seed=51, size=.785, girth=1.10, vein=.0, tendon=.10, fold=.60, nail=.92, lump=.55),        # hers: small, soft, no veins or tendons to see
    "R": dict(seed=11, size=1.0, girth=1.0, vein=.62, tendon=.75, fold=1.0, nail=1.0, lump=1.0),
    "L": dict(seed=23, size=1.0, girth=.985, vein=.58, tendon=.70, fold=.95, nail=1.0, lump=1.0),
    "S": dict(seed=37, size=1.065, girth=1.12, vein=1.05, tendon=.95, fold=1.5, nail=1.05, lump=1.7),
}

# finger profile. j: 0 knuckle, 1 middle joint, 2 end joint, 3 tip, -1 root of the metacarpal
FJ = [-1, -.6, -.25, 0, .25, .5, .75, 1, 1.3, 1.6, 2, 2.35, 2.65, 3]
FW = [6, 7, 8, 9.9, 9.9, 9.3, 8.75, 9.35, 8.7, 8.15, 8.3, 8.25, 7.7, 6.9]          # half width
FD = [6.5, 7, 7.6, 9.3, 8.0, 7.0, 6.9, 8.0, 6.6, 5.9, 6.2, 5.3, 4.5, 3.7]           # height of the back over the bone line
FP = [8, 8.5, 9.5, 11.5, 11.6, 11.2, 9.9, 8.3, 9.0, 8.6, 7.1, 8.4, 8.3, 7.0]        # depth of the palm side
TJ = [-1, -.65, -.3, 0, .3, .62, 1, 1.3, 1.62, 1.82, 2]                              # thumb: 1 = its middle joint, 2 = tip
TW = [9, 12, 12, 11.8, 10.3, 9.8, 10.7, 11.0, 10.6, 9.6, 8.6]
TD = [8, 9, 9, 10.3, 8.2, 7.6, 8.8, 7.0, 5.9, 5.0, 4.2]
TP = [9, 14, 13, 11.3, 10.6, 10.2, 9.4, 10.8, 10.6, 9.4, 8.0]

SY = [-460, -340, -250, -200, -140, -90, -55, -25, -8, 5, 20, 40, 60, 80, 93, 103, 109, 112]     # palm slab, measured along the hand
SW = [46, 42, 40, 42, 38, 33.5, 30, 27.6, 27.0, 27.4, 30, 34, 37, 38.0, 36.5, 31, 26, 22]
SD = [44, 40, 33, 31.5, 27, 22, 19, 17.6, 17, 16.2, 15, 13.6, 12.4, 10.8, 9.0, 4.4, .6, -2]
SP = [46, 42, 36, 33.5, 29, 24, 20, 18.6, 18, 18.6, 19, 17, 15.4, 15.4, 16, 15.6, 13.8, 11.6]
SN = [2.1, 2.1, 2.1, 2.1, 2.1, 2.2, 2.3, 2.5, 2.6, 2.7, 2.8, 2.8, 2.8, 2.8, 2.8, 2.7, 2.6, 2.5]
SC = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1.8, 1.8, 1.5, 1, 1, 1]
RND = 4.0


def noise(p, seed=0):
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); u = p - i; u = u * u * u * (u * (u * 6 - 15) + 10); out = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); out += w * ((h & 0xFFFFFF) / 0x7FFFFF - 1)
    return out


def sst(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def gauss(x, s):
    return np.exp(-(x / s) ** 2 * .5)


# ---------------------------------------------------------------- the shape as a distance field

def lofts(H, who):
    """Centre lines with frames and profiles, half a millimetre apart. Arrays [5, n, ...] padded with the last sample."""
    R = H.rest(); out = []; g = who["girth"] * who["size"]
    for i in range(1, 6):
        names = ["mc1", "pp1", "dp1"] if i == 1 else [f"mc{i}", f"pp{i}", f"mp{i}", f"dp{i}"]
        L = [H.length[n] * 1e3 for n in names]; q = [skel.quat(R[n]) for n in names]; ends = np.cumsum(L); s0 = L[0]
        ds = .5; s = np.arange(0, ends[-1] + ds * .5, ds); P = np.zeros((len(s), 3)); F = np.zeros((len(s), 3, 3)); p = R[names[0]][:3, 3] * 1e3
        for k, t in enumerate(s):
            qq = q[0]
            for a in range(len(names) - 1):
                w = 7.5 if a else 9.0; x = min(1, max(0, (t - ends[a] + w) / (2 * w))); qq = skel.slerp(qq, q[a + 1], x * x * (3 - 2 * x))
            m = skel.unquat(qq); F[k] = m
            if k:
                p = p + m[:, 1] * ds
            P[k] = p
        t = s - s0                                                         # 0 at the knuckle
        if i == 1:
            j = np.interp(t, [-L[0], 0, L[1], L[1] + L[2]], [-1, 0, 1, 2]); JJ, W, D, U = TJ, TW, TD, TP; w = 1.0; top = 9.5
        else:
            j = np.interp(t, [-L[0], 0, L[1], L[1] + L[2], L[1] + L[2] + L[3]], [-1, 0, 1, 2, 3]); JJ, W, D, U = FJ, FW, FD, FP; w = skel.RAYS[i]["w"]; top = 8.0 * w + .3
        pr = [np.array(PchipInterpolator(JJ, v)(j)) * w * g for v in (W, D, U)]
        end = t[-1]; top *= who["size"]; c = np.clip((t - (end - top)) / top, 0, 1); cap = np.clip(1 - c ** 2.3, 0, 1) ** .5
        b = np.clip((-L[0] + 7 - t) / 7, 0, 1); cap = cap * np.sqrt(np.clip(1 - b * b, 0, 1)); cap = np.maximum(cap, .02)
        out.append(dict(P=P, F=F, s=t, w=pr[0] * cap, d=pr[1] * cap, p=pr[2] * cap, L=L, end=end))
    n = max(len(o["s"]) for o in out)
    pad = lambda k: np.stack([np.concatenate([o[k], np.repeat(o[k][-1:], n - len(o[k]), 0)]) for o in out])
    return out, dict(P=pad("P"), F=pad("F"), s=pad("s"), w=pad("w"), d=pad("d"), p=pad("p"), n=np.array([len(o["s"]) for o in out]))


@nb.njit(cache=True, fastmath=True)
def section(x, z, w, d, p, n):
    """Signed distance (first order) to a rounded section, back height d, palm depth p."""
    h = d if z > 0 else p; ax, az = abs(x) / w + 1e-6, abs(z) / h + 1e-6
    m = max(ax, az); ax /= m; az /= m
    a, b = ax ** (n - 1), az ** (n - 1); e = a * ax + b * az; r = e ** (1 / n); f = r * m
    k = r ** (1 - n); gx, gz = a / w * k, b / h * k
    return (f - 1) / math.sqrt(gx * gx + gz * gz)


@nb.njit(cache=True, fastmath=True)
def smin(a, b, k):
    if k <= 0:
        return min(a, b)
    h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * h * k / 6


@nb.njit(cache=True, fastmath=True)
def onloft(x, y, z, P, F, S, W, D, U, n):
    """distance, place along the finger, across, up"""
    best, at = 1e18, 0
    for i in range(0, n, 10):
        q = (x - P[i, 0]) ** 2 + (y - P[i, 1]) ** 2 + (z - P[i, 2]) ** 2
        if q < best:
            best, at = q, i
    lo, hi = max(0, at - 10), min(n, at + 11)
    for i in range(lo, hi):
        q = (x - P[i, 0]) ** 2 + (y - P[i, 1]) ** 2 + (z - P[i, 2]) ** 2
        if q < best:
            best, at = q, i
    a, b, c = x - P[at, 0], y - P[at, 1], z - P[at, 2]; f = F[at]
    t = a * f[0, 1] + b * f[1, 1] + c * f[2, 1]; u = a * f[0, 0] + b * f[1, 0] + c * f[2, 0]; v = a * f[0, 2] + b * f[1, 2] + c * f[2, 2]
    over = 0.0
    if at == n - 1 and t > 0 or at == 0 and t < 0:
        over = t; t = 0.0
    k = at + 1 if t > 0 else at - 1; k = min(max(k, 0), n - 1); m = min(1.0, abs(t) / .5)
    w, d, p = W[at] + (W[k] - W[at]) * m, D[at] + (D[k] - D[at]) * m, U[at] + (U[k] - U[at]) * m
    e = section(u, v, w, d, p, 2.2)
    if over != 0:
        e = math.sqrt(max(e, 0) ** 2 + over * over)
    return e, S[at] + t + over, u, v


@nb.njit(cache=True, fastmath=True)
def ell(x, y, z, E):
    """Ellipsoid: E = centre 3, frame 9 (rows), radii 3"""
    a, b, c = x - E[0], y - E[1], z - E[2]; u = (a * E[3] + b * E[4] + c * E[5]) / E[12]; v = (a * E[6] + b * E[7] + c * E[8]) / E[13]; w = (a * E[9] + b * E[10] + c * E[11]) / E[14]
    k0 = math.sqrt(u * u + v * v + w * w) + 1e-9; k1 = math.sqrt((u / E[12]) ** 2 + (v / E[13]) ** 2 + (w / E[14]) ** 2) + 1e-9
    return k0 * (k0 - 1) / k1


@nb.njit(cache=True, fastmath=True)
def field(x, y, z, L, slab, E, K, size, out):
    """Distance to the whole hand. out (25): per loft d, s, u, v and at the end d of the palm alone."""
    P, F, S, W, D, U, N = L; X, Y, Z = x / size, y / size, z / size
    yy = Y + .0085 * (X + 8) ** 2 * max(0.0, min(1.0, (Y - 20) / 50)); g = max(0.0, min(1.0, (Y - 78) / 20)); yy += 3.4 * g * g * (3 - 2 * g) * (math.exp(-((X + 17) / 4.6) ** 2) + math.exp(-((X - 4) / 4.6) ** 2) + math.exp(-((X - 24) / 4.6) ** 2)); q = (yy - slab[0, 0]) / (slab[0, 1] - slab[0, 0]); q = min(max(q, 0.0), slab.shape[1] - 1.001); i = int(q); m = q - i
    w, d, p, n, c = [slab[k, i] * (1 - m) + slab[k, i + 1] * m for k in (1, 2, 3, 4, 5)]
    h = max((d + p) * .5, 4.6); w = max(w, 5.0); e = section(X - c, Z - ((d - p) * .5), w - 4.0, h - 4.0, h - 4.0, n)          # (a slim hand fell under 4.5 here and got a disc of 20 mm at the end of its palm: a comb of spikes at the knuckles)
    o = yy - 108.0
    e = (math.sqrt(max(e, 0) ** 2 + o * o) if o > 0 else e) - 4.0
    e *= size
    for k in range(E.shape[0]):
        v = ell(x, y, z, E[k])
        if K[k] > 0:
            e = smin(e, v, K[k])
        else:
            e = -smin(-e, v, -K[k])
    palm = e; f = 1e9
    for k in range(5):
        a, s, u, v = onloft(x, y, z, P[k], F[k], S[k], W[k], D[k], U[k], N[k]); out[4 * k] = a; out[4 * k + 1] = s; out[4 * k + 2] = u; out[4 * k + 3] = v
    out[20] = palm
    e = smin(palm, out[0], 11.0)                                           # thumb, with the web of skin beside it
    for k in range(1, 5):
        s = out[4 * k + 1]; m = max(0.0, min(1.0, (s - 4) / 20)); m = m * m * (3 - 2 * m); e = smin(e, out[4 * k], 7.0 - 3.4 * m)
    # neighbouring fingers melt into each other only at the root
    return e


@nb.njit(cache=True, parallel=True, fastmath=True)
def coarse(gx, gy, gz, L, slab, E, K, size):
    r = np.empty((len(gx), len(gy), len(gz)), np.float32)
    for i in nb.prange(len(gx)):
        o = np.empty(21)
        for j in range(len(gy)):
            for k in range(len(gz)):
                r[i, j, k] = field(gx[i], gy[j], gz[k], L, slab, E, K, size, o)
    return r


@nb.njit(cache=True, parallel=True, fastmath=True)
def fine(gx, gy, gz, B, near, L, slab, E, K, size):
    r = np.full((len(gx), len(gy), len(gz)), np.float32(9.0))
    for i in nb.prange(len(gx)):
        o = np.empty(21)
        for j in range(len(gy)):
            for k in range(len(gz)):
                v = near[i // B, j // B, k // B]
                r[i, j, k] = field(gx[i], gy[j], gz[k], L, slab, E, K, size, o) if abs(v) < 1e8 else (9.0 if v > 0 else -9.0)
    return r


@nb.njit(cache=True)
def nets(D, gx, gy, gz):
    """Surface nets: one point per crossed cell, one square per crossed edge."""
    a, b, c = D.shape; idx = np.full((a - 1, b - 1, c - 1), -1, np.int32); V = []; n = 0
    for i in range(a - 1):
        for j in range(b - 1):
            for k in range(c - 1):
                m = 0
                for q in range(8):
                    if D[i + (q & 1), j + ((q >> 1) & 1), k + (q >> 2)] < 0:
                        m += 1
                if m == 0 or m == 8:
                    continue
                sx = sy = sz = 0.0; t = 0
                for q in range(8):
                    for ax in range(3):
                        if q & (1 << ax):
                            continue
                        r = q | (1 << ax); i0, j0, k0 = i + (q & 1), j + ((q >> 1) & 1), k + (q >> 2); i1, j1, k1 = i + (r & 1), j + ((r >> 1) & 1), k + (r >> 2)
                        u, v = D[i0, j0, k0], D[i1, j1, k1]
                        if (u < 0) != (v < 0):
                            f = u / (u - v); sx += gx[i0] + (gx[i1] - gx[i0]) * f; sy += gy[j0] + (gy[j1] - gy[j0]) * f; sz += gz[k0] + (gz[k1] - gz[k0]) * f; t += 1
                idx[i, j, k] = n; n += 1; V.append((sx / t, sy / t, sz / t))
    Q = []
    for i in range(1, a - 1):
        for j in range(1, b - 1):
            for k in range(1, c - 1):
                s = D[i, j, k] < 0
                if (D[i + 1, j, k] < 0) != s:
                    q = (idx[i, j - 1, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, j - 1, k]); Q.append(q if s else (q[3], q[2], q[1], q[0]))
                if (D[i, j + 1, k] < 0) != s:
                    q = (idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1]); Q.append(q if s else (q[3], q[2], q[1], q[0]))
                if (D[i, j, k + 1] < 0) != s:
                    q = (idx[i - 1, j - 1, k], idx[i, j - 1, k], idx[i, j, k], idx[i - 1, j, k]); Q.append(q if s else (q[3], q[2], q[1], q[0]))
    return V, Q


@nb.njit(cache=True, parallel=True, fastmath=True)
def project(V, L, slab, E, K, size, steps):
    """Back onto the surface; returns normals and the finger data."""
    n = len(V); N = np.empty((n, 3)); O = np.empty((n, 21))
    for i in nb.prange(n):
        o = np.empty(21); x, y, z = V[i]
        for _ in range(steps + 1):
            h = .12; d = field(x, y, z, L, slab, E, K, size, o)
            a = field(x + h, y, z, L, slab, E, K, size, o) - field(x - h, y, z, L, slab, E, K, size, o); b = field(x, y + h, z, L, slab, E, K, size, o) - field(x, y - h, z, L, slab, E, K, size, o); c = field(x, y, z + h, L, slab, E, K, size, o) - field(x, y, z - h, L, slab, E, K, size, o)
            g = math.sqrt(a * a + b * b + c * c) + 1e-9; a /= g; b /= g; c /= g
            if _ < steps:
                g = max(.5, g / (2 * h)); t = max(-1.0, min(1.0, d / g)); x -= a * t; y -= b * t; z -= c * t
        field(x, y, z, L, slab, E, K, size, o); V[i, 0] = x; V[i, 1] = y; V[i, 2] = z; N[i, 0] = a; N[i, 1] = b; N[i, 2] = c; O[i] = o
    return N, O


@nb.njit(cache=True, parallel=True, fastmath=True)
def thickness(V, N, L, slab, E, K, size):
    """How much flesh lies behind every point, in mm: a thin fold of skin glows when there is light behind it, a palm does not."""
    r = np.empty(len(V))
    for i in nb.prange(len(V)):
        o = np.empty(21); t = 2.0
        while t < 40:
            if field(V[i, 0] - N[i, 0] * t, V[i, 1] - N[i, 1] * t, V[i, 2] - N[i, 2] * t, L, slab, E, K, size, o) > 0:
                break
            t += 1.5
        r[i] = t
    return r


def muscles(H, who):
    """Muscle pads, knuckle heads, wrist bones: centre, long axis, radii (across, along, up), softness of the join (negative = scooped out)."""
    k = who["size"]; g = who["girth"]; out, soft = [], []

    def add(c, along, up, r, s):
        f = skel.frame(along, up); out.append([*(np.array(c, float) * k), *f[:, 0], *f[:, 1], *f[:, 2], *(np.array(r, float) * k * (g if s > 0 else 1))]); soft.append(s * k)
    tb, td = np.array(skel.THUMB["base"], float), skel.unit(skel.THUMB["dir"])
    add(tb + td * 17 + np.array([5, -1, -6]), td, (-.5, -.2, -.8), (13.5, 29, 12.5), 11)            # ball of the thumb
    add((25, 34, -10.5), (.10, 1, 0), (.4, 0, -1), (12.5, 35, 12.5), 10)                            # heel of the hand, little finger side
    add((-30, 58, -3.5), (-.10, 1, -.05), (-.3, 0, 1), (7.5, 25, 10), 9)                            # muscle between thumb and forefinger
    for x, y, z, r in ((-17, 97, -12, 7.5), (4, 100, -12.5, 7.8), (22, 93, -12.5, 7.2)):            # pads between the finger roots
        add((x, y, z), (0, 1, 0), (0, 0, -1), (r + 1.5, r + 2, r - 1), 7)
    for i, r in skel.RAYS.items():                                                                  # knuckle heads
        x, y, z = r["head"]; q = math.radians(r["roll"]); add((x + math.sin(q) * 2.6, y - 1.5, z + math.cos(q) * 2.9), (0, 1, 0), (math.sin(q), 0, 1), (7.6 * r["w"], 9.5, 7.2 * r["w"]), 5)
    add((18.4, -17, 6.6), (0, 1, 0), (.3, 0, 1), (6.4, 10, 6.4), 8)                                    # end of the ulna
    add((-22, -6, 2), (0, 1, 0), (-1, 0, .3), (8, 13, 6.5), 8)                                       # end of the radius
    add((19, 13, -11), (.1, 1, 0), (0, 0, -1), (7, 8, 7), 7)                                         # pisiform
    add((1, 60, -37), (.12, 1, .05), (0, 0, 1), (19, 30, 21), -14)                                  # hollow of the palm
    add((-27, 14, 21), (-.4, 1, 0), (-.4, 0, 1), (6, 13, 7), -7)                                     # hollow at the root of the thumb
    return np.array(out), np.array(soft)


# ---------------------------------------------------------------- what lies under and on the skin

def polydist(p, line):
    """Signed distance in the plane from points to a polyline, and the place along it 0 to 1."""
    line = np.asarray(line, float); best = np.full(len(p), 1e9); sign = np.ones(len(p)); at = np.zeros(len(p)); n = len(line) - 1
    for i in range(n):
        a, b = line[i], line[i + 1]; ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); d = p - a - t[:, None] * ab; q = np.hypot(d[:, 0], d[:, 1])
        m = q < best; best[m] = q[m]; sign[m] = np.where(ab[0] * d[m, 1] - ab[1] * d[m, 0] > 0, 1, -1); at[m] = (i + t[m]) / n
    return best, sign, at


def curvy(line, seed, amp=1.4, step=2.0, wave=9.0):
    """A hand-drawn line made smooth, with small wanderings."""
    line = np.asarray(line, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); n = max(3, int(d[-1] / step)); s = np.linspace(0, d[-1], n)
    q = np.stack([PchipInterpolator(d, line[:, k])(s) for k in (0, 1)], 1); w = np.sin(np.linspace(0, math.pi, n)) ** .5
    for k in (0, 1):
        q[:, k] += noise(np.stack([s / wave, np.full(n, seed * 7.1 + k * 3.7), np.zeros(n)], 1), seed) * amp * w
    return q


def details(name, who, H, lf, V, N, O):
    """Everything smaller than a muscle. Returns displaced points and the shading data."""
    seed = who["seed"]; rng = np.random.default_rng(seed); k = who["size"]; n = len(V); x, y, z = (V / k).T; xy = np.stack([x, y], 1)
    dist = O[:, 0:20:4]; S, Uu, Vv = O[:, 1:20:4], O[:, 2:20:4], O[:, 3:20:4]; palm = O[:, 20]
    f = np.argmin(dist, 1); r = np.arange(n); s, u, v = S[r, f], Uu[r, f], Vv[r, f]
    isf = np.zeros(n)                                                                              # 1 on a finger, 0 on the palm
    for i in range(5):
        isf = np.where(f == i, sst(-2, 10, s - (12 if i else -4)), isf)
    back = np.zeros((n, 3))
    for i in range(5):
        m = f == i; o = lf[i]; j = np.clip(np.searchsorted(o["s"], s[m]), 0, len(o["s"]) - 1); back[m] = o["F"][j][:, :, 2]
    back = back * isf[:, None] + np.array([0, 0, 1.0]) * (1 - isf[:, None]); back /= np.linalg.norm(back, axis=1)[:, None]
    up = (N * back).sum(1); dorsal = sst(-.25, .35, up); disp = np.zeros(n); red = np.zeros(n); tint = np.zeros(n); pale = np.zeros(n)
    cr, crd = np.full(n, 9.0), np.zeros(n); wp, wa = np.zeros(n), np.zeros(n); pp, pa = np.zeros(n), np.zeros(n)

    def crease(d, sg, depth, wide=.5, soft=1.7, geo=.62):
        nonlocal disp, cr, crd, tint
        disp -= depth * (geo * gauss(d, wide) + .45 * gauss(d, soft)); m = (d < cr) & (depth > .04); cr = np.where(m, d, cr); crd = np.where(m, np.where(d < 1.0, sg * 1.0, sg) * np.minimum(depth, 1.2), crd)
        tint = np.maximum(tint, np.minimum(1, depth) * gauss(d, .8) * .8)

    # tendons fanning out over the back of the hand
    td = np.full(n, 99.0); fade = np.zeros(n)
    for i, off in ((2, 0), (3, 0), (4, 0), (5, -1.5)):
        h = np.array(skel.RAYS[i]["head"][:2]); a = np.array([(-1.5, 0, 2.5, 6)[i - 2], -6.0]); ln = curvy([a, a * .55 + h * .45 + np.array([off, 0]), h + np.array([0, 3])], seed + i, .5)
        d, _, t = polydist(xy, ln); m = d < td; td = np.where(m, d, td); fade = np.where(m, sst(0, .35, t) * (1 - .55 * sst(.88, 1, t)), fade)
    disp += who["tendon"] * gauss(td, 1.75) * fade * sst(.3, .8, up) * (1 - isf)
    i = f == 0; e = np.where(i, np.abs(u - .8), 99); disp += who["tendon"] * .7 * gauss(e, 1.5) * sst(.5, .9, up) * sst(-40, -26, s) * (1 - sst(18, 27, s)) * i         # long thumb tendon
    for cx, a in ((-7.5, .5), (0.5, .8)):                                                        # two tendons inside the wrist
        disp += who["tendon"] * a * gauss(x - cx - .02 * y, 2.3) * sst(.3, .8, -up) * sst(-95, -60, y) * (1 - sst(-10, 4, y))

    # veins. Hand and forearm are drawn on the plane, fingers on their own unrolled skin
    j = lambda a: rng.normal(0, a)
    net = [[(20, -400), (30, -250), (26 + j(2), -150), (25, -60), (22 + j(1), -20), (24, 10), (20 + j(1.5), 38), (22.5, 62), (23, 84), (22.8, 98), (22.3, 118)], [(23, 86), (27, 95), (30, 108)],
           [(20 + j(1), 38), (9 + j(1.5), 52), (4, 70), (3.8, 87), (1.6, 101), (1.4, 122)], [(3.8, 88), (7, 100), (8.6, 118)],
           [(9 + j(1), 52), (-5, 46 + j(3)), (-15, 52), (-17, 69), (-16, 87), (-20, 101), (-22.5, 119)], [(-16, 88), (-13.4, 102), (-13, 122)], [(-23, 8), (-33, 32), (-45, 50)],
           [(-15, 52), (-21, 31), (-23, 8 + j(3)), (-25, -20), (-19 + j(2), -60), (-12, -150), (-22, -250), (-26, -400)],
           [(-5, 46), (0 + j(2), 25), (6, 5), (4 + j(2), -30), (9, -70), (5, -150), (12, -210), (30, -250)],
           [(24, 10), (9, 21 + j(2)), (0, 26)], [(4, -30), (-10, -39 + j(3)), (-22, -45)], [(22, 62), (11, 66 + j(2)), (4, 72)], [(9, -70), (24, -88)],
           [(-15, 52), (-27, 60 + j(2)), (-33, 72)]]
    vd = np.full(n, 12.0); side = sst(.05, .4, up)
    for a, ln in enumerate(net):
        d, _, _ = polydist(xy, curvy(ln, seed + 40 + a, 2.6, 2.0, 13.0)); d = np.hypot(d, 3.2 * (1 - side)); vd = np.minimum(vd, d + 7 * sst(.35, .95, isf))
    deep = np.full(n, 12.0); under = sst(.0, .35, -up)
    for a, ln in enumerate([[(-17, -150), (-18, -60), (-16, -10), (-9, 22), (5, 52)], [(15, -150), (16, -20), (17, 15), (14, 40), (2, 51), (-14, 46), (-25, 36)],
                            [(16, 38), (20, 62), (23, 95), (22.3, 118)], [(23, 94), (30, 108)], [(8, 49), (7, 70), (4, 99), (1.4, 122)], [(4, 98), (8.6, 118)], [(-5, 50), (-13, 70), (-17, 97), (-22.5, 119)], [(-17, 97), (-13, 122)], [(-14, 46), (-28, 62), (-36, 84)], [(15, 30), (29, 52), (36, 80)],
                            [(-9, 22), (-22, 30), (-34, 44), (-46, 56)], [(17, 15), (27, 28), (33, 48)], [(2, 51), (0, 66), (-6, 90)], [(16, 38), (10, 60), (13, 88)]]):
        d, _, _ = polydist(xy, curvy(ln, seed + 70 + a, 2.0)); d = np.hypot(d, 3.2 * (1 - under)); deep = np.minimum(deep, d + 7 * sst(.35, .95, isf))
    for i in range(5):
        m = (f == i) & (isf > .3); L = lf[i]["L"]; end = lf[i]["end"]; ang = np.arctan2(u[m], v[m]); rad = np.hypot(u[m], v[m]); arc = ang * 8.5; q = np.stack([arc, s[m]], 1)     # arc 0 on the back, +-26 on the palm side
        pip = L[1]; ls = []
        c = rng.uniform(-1, 1, 12)
        ls += [[(-10, 8), (-7 + c[0], pip * .5), (-5 + c[1], pip - 6), (-7, pip + 5), (-5, end - 18)], [(10, 8), (8 + c[2], pip * .45), (5, pip - 8), (7.5, pip + 4), (5.5, end - 18)], [(-7 + c[0], pip * .5), (0, pip * .62 + c[3] * 3), (6, pip - 9)]]
        ls += [[(-5, end - 18), (-7.5, end - 12), (-8, end - 5)], [(5.5, end - 18), (7.5, end - 12), (8, end - 5)]]
        d = np.full(m.sum(), 12.0)
        for a, ln in enumerate(ls):
            d = np.minimum(d, polydist(q, curvy(ln, seed + 100 + 9 * i + a, .9, 1.5, 6))[0])
        vd[m] = np.minimum(vd[m], d + 7 * (1 - sst(.05, .65, isf[m]))); q2 = np.stack([(np.abs(arc) - 17) * np.sign(arc), s[m]], 1); d = np.full(m.sum(), 12.0)
        for a, ln in enumerate([[(2, 0), (0, pip), (1.5, end - 14), (4, end - 6), (8, end - 1)], [(-2, 0), (0, pip), (-1.5, end - 14), (-4, end - 6), (-8, end - 1)], [(4, end - 9), (9.5, end - 11)], [(-4, end - 9), (-9.5, end - 11)], [(1, pip * .5), (9, pip * .62)], [(-1, pip + 6), (-9, pip + 12)]]):
            d = np.minimum(d, polydist(q2, curvy(ln, seed + 200 + 9 * i + a, .8, 1.5, 6))[0])
        deep[m] = np.minimum(deep[m], d + 7 * (1 - sst(.05, .65, isf[m])))
    thick = .62 + .62 * noise(V / 17, seed + 5); disp += who["vein"] * np.clip(thick, .25, 1.3) * gauss(vd, 1.55) * sst(-.1, .5, up) * (1 - .55 * isf) * np.where(isf > .5, 1 - sst(0, 14, s - 60), 1)

    # lines of the palm
    flat = (1 - isf) * sst(.05, .45, -up); w = noise(V / 6, seed + 1) * .5
    for ln, dp in (([(-41, 70), (-27, 69), (-15, 62), (-6, 48), (-4, 30), (-9, 13)], 1.0), ([(-41, 72), (-27, 71.5), (-12, 66), (3, 58), (17, 47), (25, 38)], .85), ([(43, 63), (29, 66), (13, 74), (-3, 83), (-11, 93)], .95),
                   ([(1, 22), (3, 42), (1, 60), (3, 76)], .32), ([(-12, 66), (-4, 74), (2, 82)], .25), ([(17, 47), (24, 52), (36, 53)], .3), ([(30, 73), (37, 74)], .4), ([(-24, 58), (-17, 44), (-15, 30)], .28), ([(10, 74), (14, 82)], .25)):
        ln = curvy(np.array(ln) + rng.normal(0, 1.1, (len(ln), 2)), seed + int(dp * 100), 1.0, 1.5, 11); d, sg, t = polydist(xy, ln); crease(d, sg, dp * flat * sst(0, .06, t) * (1 - sst(.8, 1, t) * .8) * np.clip(.85 + w, .3, 1.3), .55, 2.0)
    for yy, dp in ((0, .50), (-6.5, .36), (4.2, .2)):
        d = y - yy - .010 * x ** 2 * (1 if yy >= 0 else .6) - noise(np.stack([x / 9, np.full(n, yy), z * 0], 1), seed + 2) * .9; crease(np.abs(d), np.sign(d), dp * sst(-.1, .3, -up) * (1 - isf), .5, 1.6)
    # folds across the fingers
    for i in range(5):
        m = (f == i); L = lf[i]["L"]; ang = np.abs(np.arctan2(u, -v)) * m; wob = noise(np.stack([u / 4.5, np.full(n, i * 5.3), s / 9], 1), seed + 3) * .7
        pal = (1 - sst(.75, 1.45, ang)) * m * .72
        folds = [(L[1] - 1.6, .85), (L[1] + 1.5, .7), (L[1] + 4.6, .25), (L[1] - 5.2, .22), (L[1] + L[2] - .8, .8), (L[1] + L[2] + 2.0, .3), (L[1] * .5 + 1, .8), (L[1] * .5 + 3.8, .4)] if i else [(L[1] - .8, .85), (L[1] + 2.0, .5), (L[1] - 4.0, .3), (1.5, .6), (-1.8, .4), (5, .25)]
        for a, dp in folds:
            root = i and a < L[1] * .62; sl = {1: .10, 4: -.22, 3: -.08}.get(i, 0) * u if root else 0
            d = s - a - wob - sl - .012 * u * u * (1 if a % 2 > 1 else -1); crease(np.abs(d), np.sign(d), dp * pal * (isf if root else 1), .42, 1.3)
        # loose skin over the joints on the back
        dor = sst(.15, .75, up) * m
        for a, sp, wd, am in ([(L[1], 1.95, 5.4, 1.0), (L[1] + L[2] + .5, 1.35, 2.6, .62), (0.0, 2.6, 5, .25)] if i else [(L[1] - .5, 2.1, 5.6, 1.0), (0, 2.8, 5, .4)]):
            e = s - a; bow = .030 * u * u * np.tanh(e / 3); ph = (e - bow + .8 * noise(np.stack([u / 3.4, s / 5, np.full(n, i * 3.1 + a)], 1), seed + 4)) / sp
            env = np.exp(-np.abs(e / wd) ** 2.6) * np.exp(-(u / (6.3 if i else 8)) ** 4) * dor * am; t = env > wa; wa = np.where(t, env, wa); wp = np.where(t, ph, wp)
            c = 1 - np.abs(np.sin(math.pi * ph)); disp -= who["fold"] * env * (.34 * c ** 3 - .06); disp += .28 * env * who["fold"] * gauss(e, wd * .7); red = np.maximum(red, .75 * env); pale = np.maximum(pale, env * gauss(e, wd * .62) * (.9 if a > 1 else .3))
        tip = m * sst(L[-1] * .35, L[-1] * .8, s - (lf[i]["end"] - L[-1])); red = np.maximum(red, tip * (.95 - .2 * dorsal))
        # finger prints: a whorl on every pad, loops in between
        e = s - (lf[i]["end"] - L[-1] * .52); q = np.arctan2(u, -v) * 8.0; wx = .5 * noise(np.stack([q / 7, s / 7, np.full(n, i * 9.1)], 1), seed + 6)
        whorl = np.sqrt((q * 1.05 + e * .12) ** 2 + (e * .82) ** 2 + .3) / .50 + 2.2 * wx; far = (s * .95 + .035 * q * q) / .52 + 3 * wx; mixw = sst(5, 9, np.hypot(q, e)); pp = np.where(m & (isf > .5), whorl * (1 - mixw) + far * mixw, pp); pa = np.where(m & (isf > .5), (1 - sst(-.35, .15, up)) * (.45 + .55 * tip), pa)
    m = isf <= .5; ang = noise(V / 45, seed + 8) * 1.2 + .5; pp = np.where(m, (y * .9 + x * ang * .5 + .010 * (x + 5) ** 2) / .55 + 2.5 * noise(V / 13, seed + 9), pp); pa = np.where(m, .4 * (1 - sst(-.45, 0, up)) * sst(2, 12, y), pa)
    red = np.maximum(red, .55 * (1 - isf) * sst(.4, .9, up) * gauss(np.min([np.hypot(x - r["head"][0], y - r["head"][1]) for r in skel.RAYS.values()], 0), 6.5)); red = np.maximum(red, .5 * (1 - isf) * sst(.2, .6, -up) * np.maximum(gauss(np.hypot(x - 27, y - 32), 15), gauss(np.hypot(x + 33, y - 36), 15)) * sst(3, 14, y)); red = np.maximum(red, .42 * flat * sst(76, 92, y))
    pale = np.maximum(pale, (1 - isf) * sst(.4, .9, up) * gauss(np.min([np.hypot(x - r["head"][0], y - r["head"][1]) for r in skel.RAYS.values()], 0), 4.6)); red = red - 1.35 * pale               # below 0 = stretched pale over the bone
    # unevenness of living flesh
    disp += who["lump"] * (.20 * noise(V / 11, seed + 12) + .10 * noise(V / 4.7, seed + 13) + .035 * noise(V / 1.9, seed + 14))
    if name == "S":                                                                                # a scar over the knuckle of the middle finger
        d, sg, t = polydist(xy, curvy([(-13, 86), (-7, 91), (1, 93), (6, 98)], 5, .8)); m = (1 - isf * .6) * sst(.2, .6, up); disp += (.35 * gauss(d, 1.0) - .30 * gauss(d, .35)) * m; tint = np.maximum(tint, 0)
        red = np.where(up > .2, np.maximum(red, 1.4 * gauss(d, .9) * m), red)
    # nail beds and the folds of skin round them
    W = V + N * disp[:, None]; nails = []
    R = H.rest()
    for i in range(5):
        b = "dp%d" % (i + 1); M = R[b].copy(); M[:3, 3] *= 1e3; o = lf[i]; L = o["L"][-1]; g = who["nail"] * k; nw = (6.9, 5.2, 5.4, 5.05, 4.2)[i] * g; ln = (14.0, 11.4, 12.0, 11.4, 9.3)[i] * g; rad = (9.9, 7.1, 7.4, 7.0, 5.9)[i] * g; drop = lambda a: (3.3 * a ** 2 + 1.5 * np.abs(a) ** 5) * g          # the free edge is a bow, not a straight cut
        y1 = L - (2.6 if i else 3.0) * k; y0 = y1 - ln; js = int(np.clip(np.searchsorted(o["s"], o["end"] - L + y0), 0, len(o["s"]) - 1)); z0 = o["d"][js] + .05
        # the smooth centre line leaves the bone line a little at the bend: measure the back of the finger where it really is
        c = (o["P"][js] - M[:3, 3]) @ M[:3, :3]; z0 += c[2]; x0 = c[0]
        nail = lambda X, Y: z0 - .055 * (Y - y0) - (.0085 if i else .0065) * np.clip(Y - y0, 0, 99) ** 2 / g - (rad - np.sqrt(np.clip(rad ** 2 - (X - x0) ** 2, .5, None)))
        m = (f == i) & (s > o["end"] - L - 2); q = (W[m] - M[:3, 3]) @ M[:3, :3]; X, Y, Z = q.T; nz = nail(X, Y); hw = nw * (1 - .06 * np.clip((Y - y0) / ln, 0, 1))
        ex, ey = np.abs(X - x0) - hw + 3.2 * g, (y0 + 3.2 * g) - Y; e = np.minimum(np.maximum(ex, ey), 0) + np.hypot(np.maximum(ex, 0), np.maximum(ey, 0)) - 3.2 * g      # < 0 on the nail
        yend = y1 + .1 * g - drop(np.clip((X - x0) / nw, -1.1, 1.1)); top = (Z > nz - 4.2 * g) * (1 - sst(-.7, .5, Y - yend)); on = sst(.30, -.25, e) * top if False else (1 - sst(-.25, .30, e)) * top
        lip = nz + (.66 * np.exp(-((e - 1.0) / .95) ** 2) - .05) * g; ring = np.exp(-((e - .9) / 1.35) ** 2) * (e > -.3) * top * (1 - sst(1.0, 2.6, nz - Z)) * (1 - sst(y1 - 3.5, y1 - .5, Y))
        Z1 = Z + (np.maximum(lip, Z) - Z) * ring; sink = nz - .42 - .9 * sst(y1 - 1.6, y1 + .4, Y); Z2 = Z1 * (1 - on) + sink * on; q[:, 2] = Z2; W[m] = q @ M[:3, :3].T + M[:3, 3]
        t = np.zeros(n); t[m] = ring; tint = np.maximum(tint, .55 * t); red = np.maximum(red, .9 * t); t[m] = on; wa = wa * (1 - t); vd = np.where(t > .5, np.maximum(vd, 3), vd)
        # the nail itself: a thin curved plate with a real edge
        na, nb_ = 27, 34; A, B = np.meshgrid(np.linspace(-1, 1, na), np.linspace(0, 1, nb_), indexing="ij"); hwn = nw + .35; X = x0 + A * hwn; Y = (y0 - 1.6) + B * (ln + 1.6 + (.55 if i else .75) * g) - drop(A) * B ** 2.2 + 1.8 * (np.abs(A) ** 3) * (1 - B) ** 2 * g
        zz = nail(X, Y) + .05 * noise(np.stack([X.ravel() * 1.1, Y.ravel() * .05, X.ravel() * 0 + i], 1), seed + 15).reshape(X.shape) - .25 * np.clip(np.abs(A) - .93, 0, 1) / .07 - .5 * np.clip(.1 - B, 0, 1) / .1; th = .38 * g
        P1 = np.stack([X, Y, zz], -1).reshape(-1, 3); P2 = np.stack([X, Y, zz - th], -1).reshape(-1, 3); I = np.arange(na * nb_).reshape(na, nb_); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); rim = np.concatenate([I[:, 0], I[-1, 1:], I[-2::-1, -1], I[0, -2:0:-1]]); nn = na * nb_; r2 = np.roll(rim, -1)
        fq = np.concatenate([Q, Q[:, ::-1] + nn, np.stack([rim, rim + nn, r2 + nn, r2], 1)]); pt = np.concatenate([P1, P2]) @ M[:3, :3].T + M[:3, 3]; free = (Y + drop(A) * B ** 2.2 * .86 - (y1 - 1.3 * g)) / (1.3 * g) - .12 * noise(np.stack([X.ravel(), X.ravel() * 0, X.ravel() * 0 + i], 1), seed + 16).reshape(X.shape)
        nails.append(dict(v=pt, f=fq, bone=b, lun=np.tile(((Y - y0) / ln).ravel(), 2), across=np.tile(A.ravel(), 2), free=np.tile(free.ravel(), 2)))
    flow = np.where(f == 0, np.clip(.30 + (s + 40) / 105 * .62, 0, 1) * sst(-40, 0, s) + (1 - sst(-40, 0, s)) * np.clip(y / 185, -1, 1), y / 185); base = np.array([0, 90, 93, 88, 79])[f]; flow = np.where((f > 0), (y * (1 - isf) + isf * (base + s)) / 185, flow)
    data = dict(rest=V * 1e-3, m1=np.stack([dorsal, red, tint], 1), m2=np.stack([vd, deep, flow], 1), m3=np.stack([np.clip(cr, 0, 3) * np.sign(crd + 1e-9), np.abs(crd) * (cr < 1.1), pa], 1), m4=np.stack([pp, wp, wa], 1))
    return W, data, nails, dict(f=f, s=s, u=u, v=v, isf=isf, up=up)


# ---------------------------------------------------------------- weights

def weights(H, lf, V, O, faces, who):
    """How much every bone moves every point: smooth along each finger, smooth between neighbours in the palm, sharp between fingers."""
    B = skel.BONES; n = len(V); dist, S = O[:, 0:20:4].copy(), O[:, 1:20:4]; k = who["size"]; w = np.zeros((n, len(B))); y = V[:, 1] / k
    lam = np.full((n, 5), 2.6); lam[:, 0] = 5.0; a = np.zeros((n, 5))
    m = dist.min(1); near = np.maximum(dist, 0)
    for i in range(5):
        a[:, i] = np.exp(-(dist[:, i] - m) / lam[:, i])
    out = sst(8, 26, np.take_along_axis(S, np.argmin(dist, 1)[:, None], 1)[:, 0]); hard = np.zeros((n, 5)); hard[np.arange(n), np.argmin(dist, 1)] = 1; a = a * (1 - out[:, None]) + hard * out[:, None]; a /= a.sum(1)[:, None]
    for i in range(5):
        L = lf[i]["L"]; s = S[:, i]; names = ["mc1", "pp1", "dp1"] if i == 0 else [f"{q}{i + 1}" for q in ("mc", "pp", "mp", "dp")]; ends = np.cumsum([0] + L[1:-1]); half = [9.0, 5.5, 4.6] if i else [8.0, 6.0]
        cut = [sst(e - h, e + h, s) for e, h in zip(ends, half)] + [np.zeros(n)]; prev = np.ones(n)
        for q, b in enumerate(names):
            here = prev if q == 0 else cut[q - 1]; share = here * (1 - cut[q]) if q < len(names) - 1 else here
            if q == 0:
                g = sst(-L[0] - 4, -L[0] + 26, s) if i else sst(-L[0] - 6, -L[0] + 30, s) * np.exp(-np.maximum(dist[:, 0], 0) / 7); w[:, B.index("hand")] += a[:, i] * share * (1 - g); w[:, B.index(b)] += a[:, i] * share * g
            else:
                w[:, B.index(b)] += a[:, i] * share
    wrist = sst(-27, 19, y); w *= wrist[:, None]; f2 = sst(-165, -45, y) * (1 - wrist); el = 1 - sst(-skel.FORE * 1e3 - 34, -skel.FORE * 1e3 + 34, V[:, 1]); w[:, B.index("fore2")] += f2; w[:, B.index("fore")] += (1 - wrist - f2) * (1 - el); w[:, B.index("upper")] += el
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 3]], faces[:, [3, 0]]]); A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); A = ((A + A.T) > 0).astype(float); A = sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    two = np.sort(dist, 1); web = np.exp(-((two[:, 1] - two[:, 0]) / 2.6) ** 2) * (1 - sst(30, 38, np.take_along_axis(S, np.argmin(dist, 1)[:, None], 1)[:, 0]))          # between two fingers the skin belongs to both: without this it tears into spikes when they bend differently
    soft = np.maximum((1 - out) * .92 + .05, web * .96)[:, None]
    for _ in range(60):
        w = w * (1 - soft) + (A @ w) * soft
    top = np.argsort(-w, 1)[:, :5]; v = np.take_along_axis(w, top, 1); v[v < .004] = 0; v /= v.sum(1)[:, None]; return top.astype(np.int16), v.astype(np.float32)


def make(name, h):
    t0 = time.time(); who = WHO[name]; H = skel.Hand(who["size"], who["girth"]); lf, L = lofts(H, who); tup = (L["P"], L["F"], L["s"], L["w"], L["d"], L["p"], L["n"])
    sy = np.arange(-460, 112.5, .5); slab = np.stack([sy] + [np.array(PchipInterpolator(SY, q)(sy)) * (who["girth"] if q in (SW, SD, SP) else 1) for q in (SW, SD, SP, SN, SC)]); E, K = muscles(H, who); k = who["size"]
    pts = L["P"].reshape(-1, 3); lo = np.minimum(pts.min(0), [-44 * k, 0, -34 * k]) - 13 * who["girth"]; hi = np.maximum(pts.max(0), [46 * k, 0, 26 * k]) + 13 * who["girth"]; hi[2] += 11 if name == "S" else 0      # his elbow is deeper than his hand
    gx, gz = np.arange(lo[0], hi[0], h), np.arange(lo[2], hi[2], h); gy = [hi[1]]
    while gy[-1] > (-400 if name == "S" else -262 if name[0] == "W" else -152 * k):
        gy.append(gy[-1] - h * (1 + 1.1 * float(sst(8, 60, -gy[-1])) + 1.2 * float(sst(100, 200, -gy[-1]))))
    gy = np.array(gy[::-1]); B = 8; mid = lambda g: np.array([g[min(len(g) - 1, i + B // 2)] for i in range(0, len(g), B)]); size = who["size"]
    c = coarse(mid(gx), mid(gy), mid(gz), tup, slab, E, K, size); reach = B * h * 1.35 + 2.0; c = np.where(np.abs(c) < reach * 1.6, 0, np.sign(c) * 1e9).astype(np.float32); D = fine(gx, gy, gz, B, c, tup, slab, E, K, size)
    print(name, "field", D.shape, f"{time.time() - t0:.1f} s", flush=True); V, Q = nets(D, gx, gy, gz); V, Q = np.array(V), np.array(Q, np.int64); del D
    # biggest connected piece only
    e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]]]); lab = sparse.csgraph.connected_components(sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),) * 2), directed=False)[1]; big = np.argmax(np.bincount(lab)); keep = lab == big; new = np.cumsum(keep) - 1; Q = new[Q[keep[Q[:, 0]]]]; V = V[keep]
    # even out the squares, stay on the surface
    e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),) * 2).tocsr(); A = ((A + A.T) > 0).astype(float); edge = V[:, 1] < gy[2]; A = sparse.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    for _ in range(4):
        for _ in range(3):
            M = A @ V; M[edge] = V[edge]; V = V + (M - V) * .6
        V = np.ascontiguousarray(V); N, O = project(V, tup, slab, E, K, size, 1)
    N, O = project(V, tup, slab, E, K, size, 2); print(name, "surface", len(V), f"{time.time() - t0:.1f} s", flush=True)
    # the finger lofts pinch the skin where they leave the edge of the palm: smooth those two places, skin and direction
    w = np.max([np.exp(-(np.linalg.norm(V - np.array(q) * k, axis=1) / 4.2) ** 4) for q in ((-37.5, 105, -7.5), (40, 93, -6.5))], 0)[:, None]; near = np.flatnonzero(w[:, 0] > .003); A_ = A[near]
    for _ in range(90):
        V[near] += (A_ @ V - V[near]) * w[near] * .7; N[near] += (A_ @ N - N[near]) * w[near] * .7
    N /= np.linalg.norm(N, axis=1)[:, None]
    wi, wv = weights(H, lf, V, O, Q, who); W, data, nails, info = details(name, who, H, lf, V, N, O); os.makedirs(OUT, exist_ok=True); thin = thickness(V, N, tup, slab, E, K, size)
    save = dict(thin=thin.astype(np.float32), v=(W * 1e-3).astype(np.float32), f=Q.astype(np.int32), n=N.astype(np.float32), wi=wi, wv=wv, finger=info["f"].astype(np.int8), s=info["s"].astype(np.float32), up=info["up"].astype(np.float32), isf=info["isf"].astype(np.float32), **{a: b.astype(np.float32) for a, b in data.items()})
    for i, q in enumerate(nails):
        save.update({f"nail{i}_v": (q["v"] * 1e-3).astype(np.float32), f"nail{i}_f": q["f"].astype(np.int32), f"nail{i}_m": np.stack([q["lun"], q["across"], q["free"]], 1).astype(np.float32)})
    np.savez(f"{OUT}/{name}.npz", **save); print(name, "done", len(W), "points", f"{time.time() - t0:.1f} s", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]; h = float(a[a.index("--h") + 1]) if "--h" in a else .58
    for q in [x for x in a if x in WHO] or list(WHO):
        make(q, h * (1.2 if q == "S" else 1))
