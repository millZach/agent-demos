"""python way_check.py [old]: how many drops touch, or go through a trunk, as the camera sees it"""
import numpy as np, sys, math, plan as PL, way
from scipy.spatial import cKDTree
CK = [(23., (.01, .95, .32), (0., -.60, .10), 28), (26., (.0, 1.75, None), (0., -2.6, None), 26)]
def cam(t, d):
    HT, Z0 = float(d["HT"]), float(d["Z0"]); K = [(15, (.01, .19, HT + .045), (0, -.01, HT + .004), 44), (19.5, (.02, .42, HT + .15), (0., -.12, HT + .01), 34), (23., (.01, .95, HT + .32), (0., -.60, HT + .10), 28), (26., (.0, 1.75, Z0 + .52), (0., -2.6, Z0 + .78), 26), (29.5, (.0, 1.72, Z0 + .53), (0., -3.6, Z0 + 1.05), 26), (34., (.0, 1.35, Z0 + .54), (0., -3.0, Z0 + .92), 27), (38.6, (.0, .66, HT + .22), (0., -.20, HT + .195), 32), (41.2, (.003, .30, HT + .040), (.003, 0., HT + .014), 38)]
    T = [k[0] for k in K]; A = np.array([(*k[1], *k[2], k[3]) for k in K]); v = np.array([np.interp(t, T, A[:, i]) for i in range(7)]); return v[:3], v[3:6], v[6]
def see(P, R, t, d):
    e, g, F = cam(t, d); n = g - e; n /= np.linalg.norm(n); r = np.cross(n, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, n); v = P - e; z = v @ n; s = F / 36 * 2560 / np.maximum(z, .02); return (z > .05) & (np.abs(v @ r * s) < 1400) & (np.abs(v @ u * s) < 800), R * s
def pairs(P, R):
    i_ = np.nonzero(R > 1e-5)[0]; big = R[i_] > .016; a = i_[~big]; T = cKDTree(P[a]); q = T.query_pairs(.032, output_type="ndarray"); q = a[q]; out = [q]; T2 = cKDTree(P[i_])
    for b in i_[big]: j = i_[T2.query_ball_point(P[b], R[b] + R.max())]; j = j[j != b]; out.append(np.stack([np.full(len(j), b), j], 1))
    q = np.concatenate(out); q = np.unique(np.sort(q, 1), axis=0); gap = np.linalg.norm(P[q[:, 0]] - P[q[:, 1]], axis=1) - R[q[:, 0]] - R[q[:, 1]]; return q, gap
if __name__ == "__main__":
    d = dict(np.load("dump.npz")); d["ONE"] = d["C0"] + [0, 0, .20]
    if "new" in sys.argv: d.update(np.load("ways_v1.npz"))
    for t in (20, 25.5, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 38.6):
        P, R = way.places(t, d); q, gap = pairs(P, R); ok, px = see(P, R, t, d); m = (gap < 0) & ok[q[:, 0]] & ok[q[:, 1]] & (np.minimum(px[q[:, 0]], px[q[:, 1]]) > 2); tr = np.zeros(len(P), bool)
        for x, y, r in d["TREES"]: tr |= np.hypot(P[:, 0] - x, P[:, 1] - y) < r
        print(t, "in view", int((ok & (px > 2)).sum()), "touching pairs", int(m.sum()), "in trunks", int((tr & ok & (px > 2)).sum()), "under the moss", int(((P[:, 2] < d["hz"].min() - .05) & ok).sum()))
