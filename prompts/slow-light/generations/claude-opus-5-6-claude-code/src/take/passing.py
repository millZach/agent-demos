"""What passes close before our eyes on the way down through the gap? For every picture: how much of the view is covered by rock nearer than 1.2 m, how near it is, and how far it moves in the picture (points of 1920) from one picture to the next.
  python take/passing.py ../prev5 8.8 10.4        (one tree; system Python, some seconds)"""
import pathlib, sys
import numpy as np
R = pathlib.Path(sys.argv[1]).resolve(); sys.path[:0] = [str(R / "take"), str(R / "src")]; import path
z = np.load(R / "tex" / "walk_gap.npz"); names = [k for k in z.files if k.endswith("/co")]; P = np.concatenate([z[k].reshape(-1, 3).astype("f4") for k in names]); who = np.concatenate([np.full(len(z[k].reshape(-1, 3)), i) for i, k in enumerate(names)])
def see(t):
    M = np.asarray(path.matrix(t), float); A, e = M[:3, :3], (M[:3, 3] if M.shape[1] == 4 else path.eye(t)[0]); return A, np.asarray(e, float)
print(R.name, "pieces", [n.split("/")[0] for n in names])
for f in range(int(float(sys.argv[2]) * 30) + 1, int(float(sys.argv[3]) * 30) + 2):
    t = (f - 1) / 30; A, e = see(t); d = P - e; r = np.linalg.norm(d, axis=1); near = r < 1.2; q = d[near] @ A; front = -q[:, 2] > .02; q = q[front]; w = who[near][front]; rr = r[near][front]; u, v = q[:, 0] / -q[:, 2], q[:, 1] / -q[:, 2]; ok = (abs(u) < 1) & (abs(v) < .5625); g = np.zeros((27, 48), bool); g[((v[ok] + .5625) / 1.125 * 27).astype(int).clip(0, 26), ((u[ok] + 1) / 2 * 48).astype(int).clip(0, 47)] = True; h = g.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): h |= np.roll(np.roll(g, a, 0), b, 1)
    B, e2 = see(t + 1 / 30); q2 = (P[near][front][ok] - e2) @ B; m = -q2[:, 2] > .02; s = np.hypot(q2[m, 0] / -q2[m, 2] - u[ok][m], q2[m, 1] / -q2[m, 2] - v[ok][m]) * 960; k = rr[ok].argmin() if ok.any() else None
    print(f"{f} {t:5.2f} s: covers {100 * h.mean():3.0f} % of the view, nearest seen {rr[ok].min():.2f} m ({names[w[ok][k]].split('/')[0]}) at ({960 * (1 + u[ok][k]):.0f}, {540 - 960 * v[ok][k]:.0f}), moves {np.median(s) if len(s) else 0:.0f} points in the middle, at most {np.percentile(s, 95) if len(s) else 0:.0f}" if ok.any() else f"{f} {t:5.2f} s: nothing")
