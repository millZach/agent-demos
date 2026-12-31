"""Her body as a distance field in world millimetres, for any pose of pose.py. A loft for the trunk along the bent spine, cones and pads for the rest.
prims(J) -> arrays;  at(P, prims) distances;  mesh(J) -> points, faces.   The hoodie collides with this field, tee, leggings and socks are drawn from it."""
import math, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from numba import njit, prange
from scipy.interpolate import PchipInterpolator, CubicSpline
from woman import pose, nets
from woman.nets import smin, smax

# trunk: place along the spine (0 hip joints, 1 L5, 2 T12, 3 T6, 4 C7), half width, front depth, back depth (mm), squareness
TR = np.array([(-.62, 60, 30, 40, 2.2), (-.45, 128, 78, 84, 2.3), (-.2, 163, 102, 104, 2.35), (0, 174, 110, 108, 2.35), (.4, 171, 106, 98, 2.3), (.8, 156, 100, 82, 2.25), (1.25, 134, 96, 71, 2.2), (1.7, 124, 96, 70, 2.2), (2.0, 127, 98, 74, 2.2), (2.5, 137, 104, 82, 2.25),
               (3.0, 143, 104, 84, 2.25), (3.4, 138, 94, 76, 2.2), (3.7, 112, 78, 62, 2.1), (3.9, 76, 62, 50, 2.0), (4.05, 50, 48, 42, 2.0), (4.2, 30, 30, 28, 2.0)], float)


def trunk(J):
    P = np.array([J["hip"] + J["Rp"] @ [0, 0, -.075], J["hip"], J["L5"], J["T12"], J["T6"], J["C7"], J["C7"] + (J["C1"] - J["C7"]) * .35]) * 1e3
    P[1:6] += np.stack([J["Rp"][:, 1] * -6, J["Rp"][:, 1] * 22, J["Rc"][:, 1] * 24, J["Rc"][:, 1] * 26, J["Rc"][:, 1] * 22])        # the spine lies behind the middle of the trunk
    s = np.array([-.75, 0, 1, 2, 3, 4, 4.35]); f = CubicSpline(s, P); u = np.linspace(-.62, 4.2, 140); C = f(u); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    k = np.clip((u - .3) / 2.0, 0, 1)[:, None]; k = k * k * (3 - 2 * k); X = J["Rp"][:, 0] * (1 - k) + J["Rc"][:, 0] * k; X = X - T * (X * T).sum(1)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None]; Y = np.cross(T, X)
    pr = np.stack([PchipInterpolator(TR[:, 0], TR[:, i])(u) for i in (1, 2, 3, 4)], 1); return np.concatenate([C, X, Y, T, pr], 1)


def prims(J, legs=True, arms=True, neck=True):
    """rows: kind (0 cone, 1 ellipsoid), softness, a 3, b 3 / axes, radii"""
    R = []; mm = lambda q: np.asarray(q, float) * 1e3
    def cone(a, b, ra, rb, k): R.append([0, k, *mm(a), *mm(b), ra, rb] + [0] * 8)
    def ell(c, F, r, k): R.append([1, k, *mm(c), *F[:, 0], *F[:, 1], *F[:, 2], *r, 0])
    Rc, Rp = J["Rc"], J["Rp"]; up = J["head"] - J["C1"]
    if neck:
        cone(J["C1"] + J["Rh"] @ [0, .012, .0], J["C7"] + Rc @ [0, .026, -.012], 50, 55, 26)
    for s, k in (("R", 1), ("L", -1)):
        sh, el, wr = J["sh" + s], J["el" + s], J["wr" + s]; ax = (el - sh) / np.linalg.norm(el - sh); fo = (wr - el) / np.linalg.norm(wr - el)
        lift = float(np.clip((sh - J["T12"]) @ Rc[:, 2] - .232, 0, .06)); raised = float(np.clip(ax @ Rc[:, 2] * .5 + .5, 0, 1))                 # 0 hanging, 1 straight up
        cone(J["C7"] + (J["C1"] - J["C7"]) * .55 + Rc @ [k * .020, -.012, 0], J["acr" + s], 24, 22, 40); cone(J["T12"] + Rc @ [k * .040, -.040, .225], J["acr" + s] + Rc @ [k * -.010, -.018, -.016], 26, 26, 44)                                       # trapezius
        cone(J["notch"] + Rc @ [k * .016, -.004, -.004], J["acr" + s] + Rc @ [0, .012, -.004], 10, 11, 16)                                        # collar bone
        blade = J["T12"] + Rc @ [k * (.074 + .055 * raised), -.050, .165 + .35 * lift]; F = Rc @ rot2(k * (8 + 42 * raised)); ell(blade, F, (50, 19, 66), 34)            # shoulder blade: turns outwards when the arm goes up
        ell(J["T12"] + Rc @ [k * .064, .088, .115 + .012 * raised], Rc, (50, 40 - 5 * raised, 50 + 4 * raised), 26)                                                      # breast
        if arms:
            cone(sh, sh + (el - sh) * .42, 47, 42, 30); cone(sh + (el - sh) * .42, el, 42, 35, 14); cone(el, el + (wr - el) * .28, 35, 37.5, 10); cone(el + (wr - el) * .28, wr, 37.5, 25, 14)
            ell(sh + ax * .035 + Rc @ [k * .008, 0, .006 * (1 - raised)], np.stack([np.cross(ax, Rc[:, 1]), Rc[:, 1] - ax * (Rc[:, 1] @ ax), ax], 1), (47, 45, 66), 20)      # deltoid
            ell(sh * .96 + el * .04 + Rc @ [k * -.040, -.014, -.070], Rc, (26, 36, 58), 40)                                                       # the back wall of the armpit (latissimus)
        if legs:
            kn, an, to = J["knee" + s], J["ank" + s], J["toe" + s]; th = J["thigh" + s]; cone(th + Rp @ [k * .004, .02, -.004], kn, 88, 59, 30); q = kn + (an - kn) * .3; back = np.array([0, -.012, 0]) if s == "R" else np.array([-.008, -.006, 0])
            cone(kn, q + back, 57, 54, 14); cone(q + back, an, 54, 36, 14); cone(an, to, 37, 27, 14); cone(an, an + (an - to) * .22 + (np.array([0, 0, -.03]) if s == "R" else np.array([-.01, 0, 0])), 36, 30, 12)
    ell(J["hip"] + Rp @ [.085, -.055, -.030], Rp, (86, 82, 76), 40); ell(J["hip"] + Rp @ [-.085, -.055, -.030], Rp, (86, 82, 76), 40)             # seat
    return trunk(J), np.array(R, float)


def rot2(d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


@njit(fastmath=True)
def loft(x, y, z, L):
    best = 1e18; at = 0; n = len(L)
    for i in range(0, n, 6):
        q = (x - L[i, 0]) ** 2 + (y - L[i, 1]) ** 2 + (z - L[i, 2]) ** 2
        if q < best: best = q; at = i
    lo, hi = max(0, at - 6), min(n, at + 7)
    for i in range(lo, hi):
        q = (x - L[i, 0]) ** 2 + (y - L[i, 1]) ** 2 + (z - L[i, 2]) ** 2
        if q < best: best = q; at = i
    a, b, c = x - L[at, 0], y - L[at, 1], z - L[at, 2]; t = a * L[at, 9] + b * L[at, 10] + c * L[at, 11]; over = 0.0
    k = at + 1 if t > 0 else at - 1
    if k < 0 or k >= n: over = t; k = at
    step = math.sqrt((L[k, 0] - L[at, 0]) ** 2 + (L[k, 1] - L[at, 1]) ** 2 + (L[k, 2] - L[at, 2]) ** 2) + 1e-9; m = min(1.0, abs(t) / step) if over == 0 else 0.0
    u = 0.0; v = 0.0; w = 0.0; d = 0.0; p = 0.0; e = 0.0
    for j, g in ((at, 1 - m), (k, m)):
        a, b, c = x - L[j, 0], y - L[j, 1], z - L[j, 2]; u += g * (a * L[j, 3] + b * L[j, 4] + c * L[j, 5]); v += g * (a * L[j, 6] + b * L[j, 7] + c * L[j, 8]); w += g * L[j, 12]; d += g * L[j, 13]; p += g * L[j, 14]; e += g * L[j, 15]
    h = d + (p - d) * (.5 - .5 * math.tanh(v / 22)); ax, az = abs(u) / w + 1e-6, abs(v) / h + 1e-6; mx = max(ax, az); ax /= mx; az /= mx; A, B = ax ** (e - 1), az ** (e - 1); q = A * ax + B * az; r = q ** (1 / e); f = r * mx; kk = r ** (1 - e); gx, gz = A / w * kk, B / h * kk
    o = (f - 1) / math.sqrt(gx * gx + gz * gz)
    if over != 0: o = math.sqrt(max(o, 0) ** 2 + over * over)
    furrow = 5.0 * math.exp(-(u / 11) ** 2) * (.5 - .5 * math.tanh((v + 40) / 12)) * math.exp(-((at / n - .55) / .28) ** 2)
    return o + furrow


@njit(fastmath=True)
def field(x, y, z, L, R):
    d = loft(x, y, z, L)
    for i in range(len(R)):
        r = R[i]
        if r[0] == 0:
            ux, uy, uz = r[5] - r[2], r[6] - r[3], r[7] - r[4]; px, py, pz = x - r[2], y - r[3], z - r[4]; h = (px * ux + py * uy + pz * uz) / (ux * ux + uy * uy + uz * uz + 1e-9); h = min(1.0, max(0.0, h))
            e = math.sqrt((px - ux * h) ** 2 + (py - uy * h) ** 2 + (pz - uz * h) ** 2) - (r[8] + (r[9] - r[8]) * h)
        else:
            a, b, c = x - r[2], y - r[3], z - r[4]; u = (a * r[5] + b * r[6] + c * r[7]) / r[14]; v = (a * r[8] + b * r[9] + c * r[10]) / r[15]; w = (a * r[11] + b * r[12] + c * r[13]) / r[16]
            k0 = math.sqrt(u * u + v * v + w * w) + 1e-9; k1 = math.sqrt((u / r[14]) ** 2 + (v / r[15]) ** 2 + (w / r[16]) ** 2) + 1e-9; e = k0 * (k0 - 1) / k1
        d = smin(d, e, r[1])
    return d


@njit(parallel=True, fastmath=True)
def at(P, L, R):
    o = np.empty(len(P))
    for i in prange(len(P)): o[i] = field(P[i, 0], P[i, 1], P[i, 2], L, R)
    return o


@njit(parallel=True, fastmath=True)
def grid(X, Y, Z, L, R):
    F = np.empty((len(X), len(Y), len(Z)), np.float32); B = 6; nb = (len(X) + B - 1) // B
    for bi in prange(nb):
        i0, i1 = bi * B, min(len(X), bi * B + B)
        for j0 in range(0, len(Y), B):
            j1 = min(len(Y), j0 + B)
            for k0 in range(0, len(Z), B):
                k1 = min(len(Z), k0 + B); h = .5 * math.sqrt((X[i1 - 1] - X[i0]) ** 2 + (Y[j1 - 1] - Y[j0]) ** 2 + (Z[k1 - 1] - Z[k0]) ** 2); d = field(.5 * (X[i0] + X[i1 - 1]), .5 * (Y[j0] + Y[j1 - 1]), .5 * (Z[k0] + Z[k1 - 1]), L, R)
                if abs(d) > 1.6 * h + 12: F[i0:i1, j0:j1, k0:k1] = d; continue
                for i in range(i0, i1):
                    for j in range(j0, j1):
                        for k in range(k0, k1): F[i, j, k] = field(X[i], Y[j], Z[k], L, R)
    return F


def mesh(J, h=5., **kw):
    L, R = prims(J, **kw); pts = np.concatenate([L[:, :3]] + [R[:, 2:5]] + [R[R[:, 0] == 0][:, 5:8]]); lo, hi = pts.min(0) - 130, pts.max(0) + 130; lo[2] = max(lo[2], 0)
    X, Y, Z = (np.arange(a, b, h) for a, b in zip(lo, hi)); return nets.surface(lambda: grid(X, Y, Z, L, R), X, Y, Z, lambda P: at(P, L, R), 3)


def save(k):
    J = pose.at(float(k.split("_")[1]) if "_" in k else k); P, f = mesh(J, 4., arms=False, neck=False); c = P[f].mean(1) * 1e-3; up = (c - J["L5"]) @ J["Rp"][:, 2]; foot = np.minimum(np.linalg.norm(c - J["ankR"], axis=1), np.linalg.norm(c - J["toeR"], axis=1)) < .09; a, b = J["ankL"], J["toeL"]; tt = np.clip(((c - a) @ (b - a)) / ((b - a) @ (b - a)), -.5, 1.2); foot |= np.linalg.norm(c - a - tt[:, None] * (b - a), axis=1) < .052; part = np.where(foot, 2, np.where((up > .02) & (c[:, 2] > .60), 0, 1)); env.save(f"{env.CACHE}/body_{k}.npz", v=(P * 1e-3).astype("f4"), f=f.astype("i4"), part=part.astype("i1"))


if __name__ == "__main__":
    for k in sys.argv[1:] or ("type", "push", "up"): save(k); print("body", k)
