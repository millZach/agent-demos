"""Checks the finished movement with numbers: feet that slide or sink, points that jump, skin that folds over itself.  python runner/check.py [n=130]        (farm, system Python, about 30 s)"""
import os; os.environ.setdefault("OMP_NUM_THREADS", "8")
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import api, gait; api.LAND = False          # flat floor: over real ground the two ends of the stride lie at different heights
n = int(dict(q.split("=") for q in sys.argv[1:]).get("n", 130)); Z = api._motion(); bones = [str(b) for b in Z["bones"]]; J, W = Z["J"], Z["W"]; z = np.load(HERE / "cache/wrap.npz"); parts = {str(a): tuple(b) for a, b in zip(z["part_names"], z["parts"])}; ns = parts["skin"][1]; F = z["F"]; F = F[(F < ns).all(1)]
t0 = api.SPLIT - api.PHASE; ts = t0 + np.arange(n) * gait.T / n; dt = gait.T / n; P = np.stack([api.world_points(t)[:ns] for t in ts]); P2 = np.concatenate([P, P[:2] + [gait.V * gait.T, 0, 0]])
for k, g in gait.LEGS.items():
    sole = np.flatnonzero((np.isin(J[:ns], [bones.index("to" + k), bones.index("tp" + k)]) * W[:ns]).sum(1) > .95); u = (ts - t0 - g["on"]) % gait.T; st = np.flatnonzero((u > .10 * g["dur"]) & (u < .90 * g["dur"])); low = P[:, sole, 2].min(1) - api.FLOOR; i = sole[P[st][:, sole, 2].argmin(1)]; v = np.linalg.norm((P2[st + 1, i] - P2[st, i])[:, :2], axis=1) / dt; air = np.setdiff1d(np.arange(n), np.flatnonzero(u < g["dur"] * 1.02)); print(f"foot {k}: on the ground lowest {low[st].min() * 100:.1f} to {low[st].max() * 100:.1f} cm, contact slides at most {v.max():.2f} m/s (typical {np.median(v):.2f}); in the air never lower than {low[air].min() * 100:.1f} cm")
A = np.linalg.norm(P2[2:] - 2 * P2[1:-1] + P2[:-2], axis=2) / dt ** 2; print("acceleration m/s2: typical %.0f, 99.9%% %.0f, largest %.0f" % (np.median(A), np.percentile(A[::4], 99.9), A.max())); q = np.argsort(-A.max(0))[:3000]; w = A.max(1); print("worst moments of the stride", [(round(float(i) * dt, 3), int(w[i])) for i in np.argsort(-w)[:5]], "jumpiest bones", {bones[b]: int(c) for b, c in zip(*np.unique(J[q, 0], return_counts=True))})
bad = []
for i in range(0, n, 5):
    p = P[i]; a, b, c, d = (p[F[:, j]] for j in range(4)); m = np.cross(c - a, d - b); ar = np.linalg.norm(m, axis=1); m /= np.maximum(ar, 1e-12)[:, None]; N = np.zeros((ns, 3)); [np.add.at(N, F[:, j], m) for j in range(4)]; N = N[F].sum(1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); bad.append(((m * N).sum(1) < 0).sum())
print("quads folded over, by moment", dict(zip((np.arange(0, n, 5) * dt).round(2).tolist(), [int(b) for b in bad])))
