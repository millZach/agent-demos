"""Where the two hand stones are broken: flat faces along their round shoulder, and small blocks out of the edges of these, so that they read as stone also in our own shadow. System Python.
  python walk/facets.py        writes walk/facets.json (rim.hand_stone() cuts them); needs out/walk/full_stones.npz (the stones before) and out/walk/hands_on.npz (hands_at.py)
Material only goes away, never nearer than SAFE to any place a finger ever touches, never under the palm, never at the water line: so the hands and the pictures of the water stay right."""
import json, math, pathlib, sys
import numpy as np
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "walk"), str(ROOT / "src"), str(ROOT / "land")]
SAFE, LOW = .0085, -6.470          # metres from a finger; lowest place that is cut (the water is at -6.5)
def plan(side, seed):
    import route as R
    z = np.load(ROOT / "out" / "walk" / "full_stones.npz"); P = z[f"stone_hand_{side}/co"].astype(float); Q = z[f"stone_hand_{side}/face"]; f = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]]); N = np.zeros_like(P); [np.add.at(N, Q[:, j], f) for j in range(4)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    k = P[:, 2] > -6.52; P, N = P[k][::3], N[k][::3]; T = cKDTree(P); h = np.load(ROOT / "out" / "walk" / "hands_on.npz"); H = np.concatenate([h[n] for n in h.files if n.endswith("_" + side[0].upper()) and float(n.split("/")[0]) >= 23.0]); H = H[H[:, 2] < -6.30]; d = cKDTree(H[::2]).query(P, distance_upper_bound=.09)[0]; d[~np.isfinite(d)] = .09; hx, hy, _ = R.HANDS[side]; palm = np.hypot(P[:, 0] - hx, P[:, 1] - hy) < .075; s = 1 if side == "left" else -1; r = np.random.default_rng(seed)
    see = (s * (P[:, 0] - (2.70 if s > 0 else 3.68)) > 0) & (P[:, 1] > 30.10) & (N[:, 2] > .02) & (N[:, 2] < .80) & (P[:, 2] > LOW + .010); at = np.flatnonzero(see); out, mid, say = [], [], []; left = np.full(len(P), .5)          # left: how deep a place still lies in the stone
    # first the big flat breaks: for many directions the deepest cut that leaves fingers, palm and water line alone
    no = palm | (d < SAFE) | (P[:, 2] < LOW) | (P[:, 1] < 30.08); best = []
    show = np.flatnonzero(see & (s * (P[:, 0] - (2.80 if s > 0 else 3.62)) > 0) & (P[:, 1] > 30.24))          # the side towards the other stone: what we look at while we lean over them
    for _ in range(9000):
        c = P[int(r.choice(show))]; m = N[T.query_ball_point(c, .030)].mean(0); m = m / np.linalg.norm(m) + r.normal(0, .30, 3); m /= np.linalg.norm(m); q = P @ m; o = q[no].max() + .0004; cut = q > o
        if cut.sum() > 30: w = P[cut]; best.append((float(q.max() - o), int(cut.sum()), float(np.ptp(w, axis=0).max()), w.mean(0), o * m, m, float(d[cut].min())))
    best.sort(key=lambda b: -b[0] * min(b[1], 4000) ** .25)
    for deep, k, wide, c, o, m, near in best:
        if len(out) == 3: break
        if wide > .24 or deep < .006 or s * (c[0] - (2.80 if s > 0 else 3.62)) < 0 or c[1] < 30.26 or any(np.linalg.norm(c - q) < .055 for q in mid): continue
        out.append(["p", np.round(o, 5).tolist(), np.round(m, 5).tolist()]); mid.append(c); left = np.minimum(left, (o - P) @ m); say.append(("p", round(deep * 1000, 1), int(round(wide * 1000)), int(round(near * 1000)), np.round(c, 3).tolist()))
    # then small blocks out of the edges these breaks left: flat sides, no round dents
    got = 0; line = np.flatnonzero((np.abs(left) < .0022) & (P[:, 2] > LOW + .008))
    for _ in range(6000):
        if got == 11 or not len(line): break
        i = int(r.choice(line)); c = P[i]
        if any(np.linalg.norm(c - q) < .021 for q in mid[len([o for o in out if o[0] == "p"]):]): continue
        q = P[line]; q = q[np.linalg.norm(q - c, axis=1) < .025]
        if len(q) < 5: continue
        a = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][0]; m = N[T.query_ball_point(c, .015)].mean(0); m -= a * (m @ a); m /= np.linalg.norm(m); b = np.cross(m, a); g_, h_ = r.normal(0, .35), r.normal(0, .25); a, b = a * math.cos(g_) + b * math.sin(g_), b * math.cos(g_) - a * math.sin(g_); m, a = m * math.cos(h_) + a * math.sin(h_), a * math.cos(h_) - m * math.sin(h_); k = r.uniform(.6, 1.5) ** 1.6; la, lb, lc = k * r.uniform(.011, .022), k * r.uniform(.006, .012), k * r.uniform(.0035, .0062)
        F = [(a, la), (-a, la * r.uniform(.6, 1)), (b, lb), (-b, lb * r.uniform(.6, 1)), (-m, lc), (m, .05)]; F = [(f + r.normal(0, .16, 3), d_) for f, d_ in F]; F += [(e1 * a + e2 * b + r.normal(0, .2, 3), 1.05 * (la + lb)) for e1, e2 in ((1, 1), (-1, 1), (1, -1), (-1, -1)) if r.random() < .6]; F = [(f / np.linalg.norm(f), d_ / np.linalg.norm(f) if d_ > lc else d_) for f, d_ in F]
        g = np.max([(P - c) @ f - d_ for f, d_ in F], 0); cut = g < 0
        if cut.sum() < 4 or palm[cut].any() or d[cut].min() < SAFE or P[cut, 2].min() < LOW or np.ptp(P[cut], axis=0).max() > .09: continue
        out.append(["b", np.round(c, 5).tolist(), [[*np.round(f, 4).tolist(), round(float(d_), 5)] for f, d_ in F]]); mid.append(c); left = np.minimum(left, g); got += 1; say.append(("b", round(1000 * lc, 1), int(round(1000 * np.ptp(P[cut], axis=0).max())), int(round(1000 * d[cut].min()))))
    print(side, len(out), "breaks (deep, across, from a finger, mm):", *say, flush=True); return out
if __name__ == "__main__":
    (ROOT / "walk" / "facets.json").write_text(json.dumps({"left": plan("left", 5), "right": plan("right", 8)}))
