"""The wet corner of the silk that leaves the lake last. In the movement it ends in a broad round tongue, like the toe of a sock. A corner that is pulled away is drawn out to a point, and creases run into it. Space itself is bent for that:
every layer at one place moves together, so nothing can go through anything. Used by filmprep.py in the lake part (TAIL=0 switches it off).
T = Tail(<folder of the movement>); T.at(X, second, creases=True)"""
import glob, os
import numpy as np
from noise import gnoise

TIP, UP = (0, 507), (40, 500)          # row and column of the outermost point of the hem there, and of a point in the middle of the tongue farther up the cloth
WHEN = (12.45, 13.05)          # it is drawn out while the sheet goes ashore
LONGER, THIN, ASIDE = 9., .23, 14.          # by how many metres the point trails farther behind; how wide the end is, as a share of what it was; how far to the left the point lies (the corner came from there, and so the right side sweeps down to it in one line)
ss = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))


class Tail:
    def __init__(s, folder, ground=None):
        s.ground = ground; q = [(int(os.path.basename(p)[2:-4]) / 60, p) for p in sorted(glob.glob(f'{folder}/x_*.npy'))]; q = [(t, np.load(p, mmap_mode='r')) for t, p in q if WHEN[0] - .15 < t < 14.05]
        s.t = np.array([t for t, _ in q]); s.p = np.array([np.r_[X[TIP][:2], X[UP][:2] - X[TIP][:2]] for _, X in q], np.float64) if q else None

    def frame(s, t):
        """Where the point is and which way the tongue runs, smoothed over a tenth of a second each way."""
        w = np.exp(-.5 * ((s.t - t) / .05) ** 2); A = np.stack([np.ones_like(s.t), s.t - t, (s.t - t) ** 2], 1); c = np.linalg.solve(A.T @ (A * w[:, None]) + 1e-9 * np.eye(3), A.T @ (s.p * w[:, None]))[0]; return c[:2], c[2:] / np.linalg.norm(c[2:])

    def at(s, X, t, creases=True):
        k = float(ss(t, *WHEN))
        if k <= 0 or s.p is None: return X
        o, a = s.frame(t); n = np.array([a[1], -a[0]]); q = X[..., :2].astype(np.float64) - o; u, l = q @ a, q @ n; m = (u > -30) & (u < 110) & (np.abs(l) < 80)
        if not m.any(): return X
        u, l = u[m], l[m]; near = 1 - ss(np.abs(l), 45, 78); side = ss(l, -7, 7)          # left of the tongue the hem turns away sooner than right of it
        w = (THIN + (1 - THIN) * ss(u, 16, 64)) * (1 - side) + (THIN + (1 - THIN) * ss(u, 7, 62)) * side; w = 1 + (np.maximum(w, 1e-3) ** k - 1) * near
        u2, l2 = u - k * LONGER * np.clip(1 - u / 42, 0, 1.4) ** 3 * near, l * w - k * ASIDE * np.clip(1 - u / 56, 0, 1.3) ** 1.5 * near; Y = np.array(X, np.float64); xy = o + u2[:, None] * a + l2[:, None] * n; z = Y[m][:, 2]
        old = Y[m]; g0, g1 = (s.ground(old[:, 0], old[:, 1]), s.ground(xy[:, 0], xy[:, 1])) if s.ground is not None else (0., 0.); h = z - g0; z = g1 + np.where(h > 0, h * (1 - .6 * (1 - w)), h)          # what is drawn thin also lies lower
        if creases:          # a fan of uneven creases, the closer to the point the finer
            f = l / (9 + .22 * np.maximum(u, 0)); f = f + .10 * gnoise(f * 1.3 + 3, u / 45, 911); r = .5 + .5 * np.cos(2 * np.pi * 2.6 * f + .8); r2 = .5 + .5 * np.cos(2 * np.pi * 4.7 * f + 2.1); e = np.clip(.65 + .7 * gnoise(f * 1.9, u / 60 + 5, 912), .15, 1.2)
            z = z + k * near * (.25 + 1.05 * ss(u, 2, 38)) * (1 - ss(u, 46, 92)) * e * (r ** 1.5 + .4 * r2)
        Y[m] = np.c_[xy, z]; return Y.astype(X.dtype)
