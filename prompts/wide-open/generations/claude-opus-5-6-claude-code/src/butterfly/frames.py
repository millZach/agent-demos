"""Where the wings are in the picture (numpy only): python butterfly/frames.py [t ...]. x runs -1..1; the widescreen crop is -.418..+.418 high, the full picture -.5625..+.5625."""
import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")]
import numpy as np, perform, eyes, wing
W = {k: wing.Wing(k + "R") for k in "FH"}; g = np.linspace(0, 1, 30); P = {k: np.vstack([W[k].place(g, np.ones(30)), W[k].place(np.zeros(30), g)]) * .001 for k in "FH"}
for t in [float(x) for x in sys.argv[1:]] or (5.6, 5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8, 6.9, 7.0, 7.3, 7.7, 8.1, 8.4, 8.8, 9.2, 9.6, 14.2, 14.6, 23.5, 23.66, 23.8, 23.95, 24.03, 24.09, 24.2, 24.3, 24.4, 24.5, 67.7, 67.9, 68.1, 68.25, 68.33, 68.42, 68.5, 68.6, 68.7, 68.8, 68.9, 69.0, 69.1, 69.2, 69.3, 69.4, 69.5, 69.6, 69.7):
    q = perform.pose(t); e = eyes.eye(t); inv = np.linalg.inv(e["m"]); h = math.tan(math.radians(e["hfov"] / 2)); o = []
    for n, M in q["parts"].items():
        if n[:2] in ("F_", "H_"):
            w = q["root"] @ M @ np.c_[P[n[0]] * ([1, 1, 1] if n[2] == "R" else [-1, 1, 1]), np.ones(60)].T; c = (inv @ w)[:3]; ok = c[2] < -.001; o.append(np.c_[c[0][ok] / -c[2][ok] / h, c[1][ok] / -c[2][ok] / h])
    o = np.vstack(o); a, b = o.min(0), o.max(0); feet = perform.feet(t); short = 0
    if q["grip"] >= 1:
        for (k, sd), w in feet.items():
            f = q["root"] @ q["parts"][f"leg{k}_foot_{sd}"] @ np.array([0, (perform.LEN[k][2] + .35) * .001, 0, 1]); short = max(short, np.linalg.norm(f[:3] - w) * 1000)
    print(f"{t:6.2f}  x {a[0]:5.2f} {b[0]:5.2f}   y {a[1]:5.2f} {b[1]:5.2f}  worst foot off its hold {short:.2f} mm  {'OUT OF CROP' if (b[1] > .418 and t < 28) or b[1] > .5625 else ''}")

# shut wings: how far each stays from the middle (mm), and whether the hind wing stays outside the fore wing where they overlap
from scipy.spatial import cKDTree
a, b = np.meshgrid(np.linspace(0, 1, 60), np.linspace(.08, 1, 60), indexing="ij")
def side(t, k, sd):
    q = perform.pose(t); K = q["keys"][f"{k}_{sd}"]; p = W[k].place(a, b).reshape(-1, 3); aa, ss = a.ravel(), b.ravel(); hk = k == "H"
    p[:, 2] += K["bend"] * 10 * ss**2.2 * (wing.step(1.04, .66, aa) if hk else 1) + K["twist"] * 9 * (aa - .35) * ss**1.4 * (wing.step(1.02, .70, aa) if hk else 1) + K["ripple"] * 1.6 * np.sin(aa * 7 + ss * 5) * wing.step(.35, 1, ss)
    if sd == "L": p = p * [-1, 1, 1]
    return (q["parts"][f"{k}_{sd}"] @ np.c_[p * .001, np.ones(len(p))].T)[:3].T * 1000
for t in (6.87, 6.9, 13.55, 68.24):
    out = []
    for sd, m in (("R", 1), ("L", -1)):
        F, H = side(t, "F", sd), side(t, "H", sd); d, i = cKDTree(F[:, 1:]).query(H[:, 1:]); n = d < .8; gap = (H[n, 0] - F[i[n], 0]) * m; out.append(f"{sd}: fore from middle {(F[:, 0] * m).min():.2f}, hind {(H[H[:, 2] > 4, 0] * m).min():.2f}, hind outside fore by {gap.min():.2f} to {gap.max():.2f}")
    print(f"{t:6.2f} shut, mm  " + "   ".join(out))
