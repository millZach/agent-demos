"""Our own lap, seen past the cup: crossed legs in loose linen trousers and the hem of the shirt.  py/bin/python hands/lap.py  ->  tex/lap.npz
World place (we sit at the origin on the mat, top of the weave z = .008). Metres."""
import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from skimage import measure
from dress import noise, sst

HERE = os.path.dirname(os.path.abspath(__file__))
# a limb: points along it with radii (across). Loose cloth hangs a little below the bone.
LEGS = {"thighR": [(.090, -.105, .130, .098), (.215, .045, .130, .086), (.355, .190, .112, .066)], "thighL": [(-.090, -.105, .130, .098), (-.220, .040, .128, .086), (-.362, .178, .108, .066)],
        "shinR": [(.355, .190, .112, .064), (.180, .165, .076, .056), (.020, .118, .060, .048), (-.050, .090, .054, .042)], "shinL": [(-.362, .178, .108, .063), (-.200, .120, .066, .055), (-.030, .060, .052, .046), (.060, .030, .050, .040)]}
# folds that run along a limb: limb, angle round it at the start (degrees, 90 = on top), drift (degrees per metre), from, to (m), height, width (m)
FOLDS = [("thighR", 62, 75, .07, .43, .013, .013), ("thighR", 118, -40, .02, .33, .009, .010), ("thighR", 20, 60, .16, .43, .008, .009), ("thighL", 116, -60, .06, .42, .012, .013), ("thighL", 70, 55, .10, .36, .009, .011), ("thighL", 158, -40, .18, .43, .007, .009), ("thighR", 88, 34, .17, .43, .010, .009), ("thighL", 93, -20, .17, .43, .010, .009),
         ("shinR", 70, 110, .03, .24, .009, .010), ("shinR", 128, -80, .07, .34, .007, .008), ("shinL", 104, -110, .03, .26, .009, .010), ("shinL", 60, 60, .08, .33, .007, .008)]
SEAM = {"thighR": 38, "thighL": 142, "shinR": 142, "shinL": 38}            # where the outer seam runs


def limb(p, pts):
    """Distance, place along (m), angle round it."""
    pts = np.array(pts, float); best = np.full(len(p), 1e9); S, A = np.zeros(len(p)), np.zeros(len(p)); at = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b[:3] - a[:3]; L = np.linalg.norm(ab); t = np.clip(((p - a[:3]) @ ab) / L ** 2, 0, 1); q = p - a[:3] - t[:, None] * ab; k = t * t * (3 - 2 * t); d = np.linalg.norm(q, axis=1) - (a[3] + (b[3] - a[3]) * k); y = ab / L; x = np.cross(y, (0, 0, 1.0)); x /= np.linalg.norm(x); z = np.cross(x, y); m = d < best; best = np.where(m, d, best); S = np.where(m, at + t * L, S); A = np.where(m, np.arctan2(q @ z, q @ x), A); at += L
    return best, S, A


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k; return np.minimum(a, b) - h ** 3 * k / 6


def trousers(p):
    d = None
    for n in LEGS:
        q = limb(p, LEGS[n])[0]; d = q if d is None else smin(d, q, .030)
    hip = np.linalg.norm((p - [0, -.130, .125]) / [.175, .120, .115], axis=1) * .115 - .115; d = smin(d, hip, .05); web = np.maximum(np.abs(p[:, 2] - (.105 - .10 * np.clip(p[:, 1], 0, .3))) - .012, np.hypot(p[:, 0] / .80, p[:, 1] + .015) - .125); d = smin(d, web, .055); return np.maximum(d, .004 - p[:, 2])      # cloth spans the gap between the thighs


def hem(p):
    """The shirt lying over the hips and the top of the thighs."""
    d = trousers(p) - .009; edge = p[:, 1] - (.045 + .018 * np.sin(p[:, 0] * 9 + .8) - .9 * np.maximum(0, np.abs(p[:, 0]) - .13)); body = np.linalg.norm((p - [0, -.105, .34]) / [.170, .118, .32], axis=1) * .118 - .118; s = np.maximum(d, edge); return np.maximum(smin(s, np.maximum(body, p[:, 2] - .47), .05), -(trousers(p) - .003))


def make(f, lo, hi, h):
    g = [np.arange(a, b, h) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*g, indexing="ij"), -1); D = np.concatenate([f(G[i].reshape(-1, 3)) for i in range(len(g[0]))]).reshape(G.shape[:3]); v, t, n, _ = measure.marching_cubes(D, 0, spacing=(h,) * 3); v = v + lo; e = 1e-3; n = np.stack([f(v + np.eye(3)[k] * e) - f(v - np.eye(3)[k] * e) for k in range(3)], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; return v, t[:, ::-1], n


ridge = lambda v, w=2.4: np.clip(1 - np.abs(v) * w, -.5, 1)
v, t, n = make(trousers, np.array([-.50, -.27, -.01]), np.array([.50, .34, .27]), .0062); names = list(LEGS); q = [limb(v, LEGS[k]) for k in names]; D = np.stack([a[0] for a in q]); i = D.argmin(0); s = np.choose(i, [a[1] for a in q]); a = np.choose(i, [a[2] for a in q]); share = np.exp(-(D - D.min(0)) / .008); share /= share.sum(0)
# loose linen over a bent leg: two or three long soft folds along each limb, a few short ones pressed in at the knee, otherwise quiet cloth
fold = .0040 * noise(v * 7.0, 3); crisp = np.zeros(len(v))
for name, a0, drift, s0, s1, hgt, wid in FOLDS:
    k = names.index(name); S, A = q[k][1], q[k][2]; mid = np.radians(a0) + np.radians(drift) * (S - s0) + .10 * np.sin(S * 17 + a0) + .05 * np.sin(S * 41 + a0); d = np.angle(np.exp(1j * (A - mid))) * .085; w = wid * (1 + .6 * (S - s0) / (s1 - s0)); w = np.where(d > 0, w * .62, w * 1.55); f = np.exp(-(d / w) ** 2) - .42 * np.exp(-((d - np.sign(d) * w * 1.7) / w) ** 2); on = sst(s0, s0 + .07, S) * (1 - sst(s1 - .09, s1, S)); fold += 1.45 * hgt * f * on * share[k]; crisp += np.exp(-(d / w) ** 2) * on * share[k]
for kn, sg in ((np.array([.355, .190, .08]), 1), (np.array([-.362, .178, .08]), -1)):
    d = v - kn; h = np.arctan2(d[:, 1], -sg * d[:, 0]); r = np.linalg.norm(d, axis=1)
    for h0, L in ((-.75, .085), (-.30, .11), (.15, .10), (.55, .075)):
        e = np.angle(np.exp(1j * (h - h0 - .8 * (r - .08)))) * r; g_ = np.exp(-(e / .0065) ** 2) * sst(.035, .065, r) * (1 - sst(L, L + .035, r)); fold += .0055 * g_; crisp += .8 * g_
fold += .0004 * noise(v * 38, 8); v2 = v + n * (fold * sst(.006, .03, v[:, 2]))[:, None]; v2[:, 2] = np.maximum(v2[:, 2], .0085); # one pattern for the whole garment: threads along and across the thigh, seen from above, mirrored at the middle seam. Taking it from the nearest limb tore the weave where thigh and shin meet
ax = np.sqrt(v2[:, 0] ** 2 + 1e-6); cloth = np.stack([.74 * ax - .67 * v2[:, 1] - .55 * v2[:, 2], .67 * ax + .74 * v2[:, 1] - .30 * v2[:, 2], np.clip(crisp, 0, 1) * .001], 1)
seam = np.full(len(v), 99.0); seamon = np.zeros(len(v))                    # only the thighs show one; it fades out before the cloth becomes another limb
for j, k in enumerate(names):
    if "thigh" in k:
        w_ = i == j; seam[w_] = (np.angle(np.exp(1j * (a - math.radians(SEAM[k])))) * .078 * 1e3)[w_]; gap = np.delete(D, j, 0).min(0) - D[j]; seamon[w_] = (sst(.010, .024, gap) * (np.abs(np.angle(np.exp(1j * (a - math.radians(SEAM[k]))))) < 1.2))[w_]
u, w, m = make(hem, np.array([-.30, -.24, .08]), np.array([.30, .20, .49]), .0060); fo = .0080 * ridge(noise(np.stack([u[:, 0] * 22 + noise(u * 7, 11) * .9, u[:, 1] * 3.5, u[:, 2] * 4], 1), 12)) + .0050 * ridge(noise(np.stack([u[:, 0] * 11 + u[:, 2] * 9, u[:, 1] * 9, u[:, 2] * 7], 1), 13)) + .0014 * noise(u * 55, 14); u2 = u + m * (fo + .003)[:, None]
os.makedirs(f"{HERE}/tex", exist_ok=True); np.savez(f"{HERE}/tex/lap.npz", v=v2.astype(np.float32), f=t.astype(np.int32), cloth=cloth.astype(np.float32), seam=seam.astype(np.float32), seamon=seamon.astype(np.float32), hv=u2.astype(np.float32), hf=w.astype(np.int32), hcloth=np.stack([u[:, 0], u[:, 1] - u[:, 2], np.clip(np.abs(fo) / .010, 0, 1) * .001], 1).astype(np.float32)); print("lap", len(v2), "hem", len(u2))
