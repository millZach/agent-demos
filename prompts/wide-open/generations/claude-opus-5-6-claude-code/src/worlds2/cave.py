"""Shapes the opal cave (world 6). Runs in py/bin/python, writes worlds2/_data/cave.npz. z = 0 is the water."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from num import *
from skimage.measure import marching_cubes
H = float(sys.argv[1]) if len(sys.argv) > 1 else .22; t0 = time.time(); r = np.random.default_rng(6)
lo, hi = np.array([-19, -8, -2.2]), np.array([19, 52, 14.5]); ax = [np.arange(a, b, H) for a, b in zip(lo, hi)]; S = tuple(len(a) for a in ax)
COL = [(-5.6, 6.5, .42), (6.2, 9.5, .5), (-8.4, 13, .7), (4.9, 20.5, .55), (-4.6, 23, .5), (9.6, 17.5, .8), (-10.5, 24, .9), (10.8, 28, .9), (1.4, 33, .8), (-6.2, 36, .9), (-9.2, 3.0, .6), (9.0, 2.2, .55), (6.0, 40, 1.0)]
GATE = (0.0, 15.2, 3.0)
d = np.empty(S, np.float32); hon = np.empty(S, np.float32)
for i0 in range(0, S[0], 24):
    x, y, z = np.meshgrid(ax[0][i0:i0 + 24], ax[1], ax[2], indexing="ij"); p = np.stack([x, y, z], -1).reshape(-1, 3); x, y, z = p.T
    warp = np.stack([fbm(p / 7.0, 11, 2), fbm(p / 7.0 + 9, 12, 2), fbm(p / 7.0 + 21, 13, 2)], 1); q = p + warp * [2.2, 2.2, 1.2]

    def ell(c, s):
        return (np.linalg.norm((q - c) / np.array(s), axis=1) - 1) * min(s)
    void = smin(ell((0, 5, 2.5), (12.5, 15, 8.2)), ell((-3, 24, 3.5), (13.5, 16, 10)), 3.0); void = smin(void, ell((5, 40, 3), (11, 13, 8)), 3.0); void = smin(void, ell((3.5, 21, 12.5), (2.4, 3.0, 5.5)), 1.2)      # the last is a window to the sky
    fold = np.sin(warp[:, 0] * 9 + x * .9 + z * .15) * .22 + np.sin(warp[:, 1] * 11 + y * 1.15 - z * .2) * .22; stone = -void + fold * ss(.2, 3, z) + fbm(p / 2.6, 15, 3) * .5          # < 0 in the stone
    # floor: rounded steps of flowstone round the pools
    f0 = .55 * fbm(np.stack([x / 4.2, y / 4.2, 0 * x], 1), 17, 3) + .16 * np.maximum(np.abs(x) - 4.0, 0) ** 1.15 - .25; k = f0 / .42; fl = np.floor(k); u = k - fl; f1 = (fl + ss(.70, 1.0, u) + .10 * np.sin(np.clip(u / .7, 0, 1) * np.pi) * -1) * .42; floor = (z - f1) * .8
    s = smin(stone, floor, .5)
    # hanging folds and columns like honey that stopped running
    ch = np.full(len(p), 9.0); ceil = 8.3 + 1.4 * fbm(np.stack([x / 8, y / 8, 0 * x], 1), 19, 2) - .010 * (x ** 2) - 0 * y
    for n, (cx, cy, rad) in enumerate(COL):
        wx, wy = .30 * np.sin(z * .55 + n * 2.1), .30 * np.cos(z * .48 + n); dx, dy = x - cx - wx, y - cy - wy; w = np.arctan2(dy, dx); rr = rad * (.72 + 1.5 * np.exp(-np.maximum(z, 0) / 1.05) + 1.7 * np.exp(-np.maximum(ceil - z, 0) / 1.6) + .16 * np.sin(z * 2.3 + n) * np.exp(-np.abs(z - 3) / 3)); flute = .07 * np.sin(w * 7 + n + 1.2 * np.sin(z * .7)) + .04 * np.sin(w * 15 + z * .6)
        ch = smin(ch, (np.hypot(dx, dy) - rr * (1 + flute)) * .8, .35)
    for n in range(46):
        cx, cy = r.uniform(-11, 11), r.uniform(-3, 40); L = r.uniform(.8, 3.0) if abs(cx) < 3 or True else 3; r0 = r.uniform(.16, .4); top = 8.2 + 0 * cx; tip = top - L * (1.0 if abs(cx) > 3.2 or cy > 17 else .55); e = np.clip((z - tip) / (top - tip), 0, 1.3); ch = smin(ch, np.maximum((np.hypot(x - cx - .06 * np.sin(z * 2 + n), y - cy) - r0 * e ** .8 * 1.15) * .75, tip - z), .3)
    r = np.random.default_rng(6)
    # the curtain that holds the gate: a thick fold of opal across the way, with a round hole
    gx, gy, gz = GATE; bend = .9 * np.sin(x * .42) + .012 * x * x; rad = np.hypot(x - gx, z - gz); thick = .34 + .20 * np.exp(-((rad - 2.5) / .55) ** 2) + .10 * np.sin(x * 3.1 + 1.4 * np.sin(z * .8)); edge = np.abs(x) - (4.4 + .7 * np.sin(z * .9) + .9 * ss(5, 8, z)); cur = smax((np.abs(y - gy - .35 - bend * ss(1.5, 4.5, rad)) - thick) * .85, edge, .7); cur = smax(cur, 2.28 - rad, .35)
    s = smin(s, cur, .55); both = smin(s, ch, .55); hon.reshape(-1)[0:0] = 0
    way = np.maximum(np.hypot(x, (z - 3.0)) - 1.75, y - 16); both = smax(both, -way, .4) if True else both
    d[i0:i0 + 24] = both.reshape(-1, S[1], S[2]); hon[i0:i0 + 24] = ss(.5, -.35, ch - s * .6).reshape(-1, S[1], S[2])
    print(i0, S[0], f"{time.time() - t0:.0f} s", flush=True)
v, f, _, _ = marching_cubes(d, 0.0, spacing=(H,) * 3, allow_degenerate=False); from scipy.ndimage import gaussian_filter, map_coordinates; ho = map_coordinates(gaussian_filter(hon, .8), (v / H).T, order=1, mode='nearest'); v = v + lo
# throw out what lies outside: keep the skin that faces the inside of the cave
import trimesh
m = trimesh.Trimesh(v, f, process=False); lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(f)); big = np.argsort(np.bincount(lab))[::-1][:6]; cen = [(b, len(f[lab == b]), v[f[lab == b]].reshape(-1, 3).min(0).round(1), v[f[lab == b]].reshape(-1, 3).max(0).round(1)) for b in big]; print(cen)
keep = np.isin(lab, [b for b, n, _, _ in cen if n > 400]); f = f[keep]; use = np.unique(f); mp = np.full(len(v), -1); mp[use] = np.arange(len(use)); v, ho, f = v[use], ho[use], mp[f]
os.makedirs("worlds2/_data", exist_ok=True); np.savez("worlds2/_data/cave.npz", v=v.astype(np.float32), f=f.astype(np.int32), honey=ho.astype(np.float32)); print("CAVE", len(v), len(f), f"{time.time() - t0:.0f} s")
