"""Folds, hems and seams of the stranger's shirt, worked out when it is loaded (no simulation).
  e, s = rims(rest, F)                 metres to the nearest hem or neckline, metres to the seam of the sleeve
  X = shirt(X, F, rest, T, up, tall)   late scene: a fan of folds from each armpit of a raised arm, bunches on the shoulders, long folds down to the hem.
                                       up = (k, 2) how high right and left arm are, 0 to 1; tall = (k) 1 on his feet, 0 seated"""
import numpy as np

ss = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))


def rims(R, F):
    F = np.asarray(F, np.int64); n = len(R); E = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); E = E[E[:, 0] != E[:, 1]]; u, c = np.unique(E[:, 0] * n + E[:, 1], return_counts=True); u = u[c == 1]; b = np.unique(np.r_[u // n, u % n]); P = R[b]; hem = (P[:, 2] < .95) | ((np.abs(P[:, 0]) < .12) & (P[:, 2] > 1.38)) | (np.abs(P[:, 0]) > .30); near = lambda Q: np.full(n, 9.) if not len(Q) else np.concatenate([np.sqrt(((R[i:i + 2000, None] - Q[None]) ** 2).sum(2).min(1)) for i in range(0, n, 2000)])
    return near(P[hem]).astype("f4"), near(P[~hem]).astype("f4")


def normals(X, F):
    a = X[F[:, 2]] - X[F[:, 0]]; b = X[F[:, 3]] - X[F[:, 1]]; c = np.cross(a, b); N = np.stack([np.bincount(F.ravel(), np.repeat(c[:, k], 4), minlength=len(X)) for k in range(3)], 1); return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def fields(R):
    """the parts of the relief, from the place in the pattern alone"""
    x, y, z = R.T; th = np.arctan2(y + .02, x); wob = lambda a, b, c: np.sin(a * th + b * z + c); ridge = lambda p, k: np.exp(k * (np.cos(p) - 1)); out = {}
    def fall(shift):
        p = 11 * th + .9 * wob(2, 1.1, .6) + .7 * wob(3, -4., 2.1) + shift; q = 7 * th + 1.1 * wob(2, 2.3, 1.9) - .7 * shift; return ridge(p, 1.5) * (.55 + .45 * wob(3, 2., .4)) + .75 * ridge(q, 2.4) * (.5 + .5 * wob(2, -3., 2.8))
    out["fall"] = fall; out["fall_w"] = ss(1.32, .96, z) * .0105 + ss(1.42, 1.22, z) * .0042
    for S, sg in (("R", 1), ("L", -1)):
        u, v = .187 - sg * x, 1.335 - z; rho = np.hypot(u, v); ph = np.arctan2(u, v); seed = (0., 1.7)[S == "L"] + np.where(y > -.02, 0, 2.6); w = 1.15 * np.sin(1.7 * ph + seed) + 6. * rho * np.sin(2.3 * ph + 1.3 * seed); p = 8.6 * ph + w + seed
        fan = ridge(p, 2.2) * (.62 + .38 * np.sin(3.1 * ph + 2 * seed)) * ss(.012, .075, rho) * np.exp(-(rho / .235) ** 1.7) * ss(-.02, .03, u + .3 * np.maximum(v, 0)) * .0190
        top = ridge(2 * np.pi * (sg * x - .10) / .027 + 1.1 * np.sin(38 * y + seed), 1.2) * ss(.085, .115, sg * x) * ss(.192, .172, sg * x) * ss(1.44, 1.48, z) * .0060
        out[S] = fan + top
    out["soft"] = (np.sin(31 * x + 17 * z + 2 * np.sin(23 * y + 9 * z)) * np.sin(19 * z - 13 * x + 1.1)) * .0016 * ss(1.56, 1.50, z); return out


def shirt(X, F, R, T, up, tall, seam=None):
    """seam: metres to the sleeve; there the cloth stays where the sleeve is sewn on"""
    f = fields(R.astype(float)); out = np.empty_like(X); F = np.asarray(F, np.int64); hold = 1. if seam is None else ss(.0, .028, np.asarray(seam))
    for i, x in enumerate(X):
        sway = .30 * np.sin(2 * np.pi * .52 * T[i] + .4) + .16 * np.sin(2 * np.pi * 1.13 * T[i]); d = f["fall"](sway) * f["fall_w"] * (.18 + .82 * tall[i]) + f["R"] * up[i, 0] + f["L"] * up[i, 1] + f["soft"] * (.4 + .6 * tall[i]) - .0012; out[i] = x + normals(x, F) * (d * hold)[:, None]
    return out


def poses(file, idx):
    """up and tall for these rows of man_late.npz"""
    up = []
    for S in "RL":
        P = file[f"sleeve{S}_x"][idx].astype("f4") * 1e-4; P = P.reshape(len(idx), -1, 112, 3); d = P[:, 29].mean(1) - P[:, 0].mean(1); up.append(ss(-.1, .75, d[:, 2] / np.linalg.norm(d, axis=1)))
    T6, z = file["T6"], file["chest"][:, 2, 3]; return np.stack(up, 1), ss(1.05, 1.5, np.interp(file["T"][idx], T6, z))


def finer(X, F):
    """one step of smooth subdivision (Catmull and Clark) for a row of shapes (k, n, 3) with the same quads"""
    F = np.asarray(F, np.int64); n, m = X.shape[1], len(F); four = F[:, 2] != F[:, 3]; e = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2); own = np.repeat(np.arange(m), 4); key = np.sort(e, 1); good = key[:, 0] != key[:, 1]; code = key[:, 0] * n + key[:, 1]; u, inv, cnt = np.unique(code, return_inverse=True, return_counts=True); E = np.stack([u // n, u % n], 1); real = E[:, 0] != E[:, 1]; ne = len(u); out = []
    rim = real & (cnt == 1); val = np.bincount(E[real].ravel(), minlength=n).astype("f4"); edge = np.zeros(n, bool); edge[E[rim].ravel()] = True; fcount = np.bincount(F.ravel(), minlength=n).astype("f4")
    def add(i, v, size):
        return np.stack([np.bincount(i, v[:, c], minlength=size) for c in range(3)], 1).astype("f4")
    for x in X:
        c = x[F].mean(1); mid = .5 * (x[E[:, 0]] + x[E[:, 1]]); fs = add(inv, c[own], ne); ed = np.where((cnt == 2)[:, None], .5 * mid + .25 * fs, mid); Q = add(F.ravel(), np.repeat(c, 4, 0), n) / np.maximum(fcount, 1)[:, None]; er = E[real]; R = (add(er[:, 0], mid[real], n) + add(er[:, 1], mid[real], n)) / np.maximum(val, 1)[:, None]; k = np.maximum(val, 3)[:, None]; v = (Q + 2 * R + (k - 3) * x) / k
        rr = E[rim]; b = (add(rr[:, 0], mid[rim], n) + add(rr[:, 1], mid[rim], n)); bc = np.bincount(rr.ravel(), minlength=n)[:, None]; v = np.where(edge[:, None], .5 * x + .5 * b / np.maximum(bc, 1), v); v = np.where((fcount == 0)[:, None], x, v); out.append(np.concatenate([v, ed, c]))
    i = inv.reshape(m, 4) + n; ce = np.arange(m) + n + ne; G = np.stack([np.stack([F[:, j], i[:, j], ce, i[:, j - 1]], 1) for j in range(4)], 1).reshape(-1, 4); return np.stack(out).astype("f4"), G
