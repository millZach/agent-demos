"""Looks for tears in the skin over the whole stride: places where the eye would see the inside of the skin or through it.   python runner/tears.py [n=104] [out=look/runner/tears.jpg]     (farm, system Python, about a minute)
Counts open edges once, then draws the skin at n moments from three sides and counts the pixels (2 mm each) whose nearest surface shows its inside. Saves close pictures of the worst moments."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "24")
import pathlib, sys, time
import numpy as np, cv2
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); import api, gait, quick
api.LAND = False; a = dict(n="104", out="look/runner/tears.jpg", worst="4"); a.update(q.split("=", 1) for q in sys.argv[1:] if "=" in q); n = int(a["n"]); t0 = time.time()
z = np.load(HERE / "cache/wrap.npz"); parts = {str(k): tuple(v) for k, v in zip(z["part_names"], z["parts"])}; ns = parts["skin"][1]; F = z["F"]; Fs = F[(F < ns).all(1)]; bones = [str(b) for b in z["bones"]]; J = z["J"][:, 0]; nh = len(z["R"]); T = quick._tris(F); kinds = list(parts); kind = np.searchsorted([p[1] for p in parts.values()], T[:, 0], side="right")
e = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 3]], Fs[:, [3, 0]]]), 1); _, c = np.unique(e[:, 0].astype(np.int64) * 10 ** 7 + e[:, 1], return_counts=True); print("edges with only one face:", int((c == 1).sum()), " with more than two:", int((c > 2).sum()), " of", len(c))
VIEW = dict(film=(-1, 0, -.385), front=(-.72, -.66, -.25), rear=(-.72, .66, -.30)); found = []; ts = np.arange(n) * gait.T / n; te = api.SPLIT - api.PHASE + ts
for i in range(n):
    P = api.points(te[i])[:nh].astype(float)
    for v, d in VIEW.items():
        cam = quick.ortho((0, .25, .95), d, 3.7, 1850, 1000); X = quick._project(cam, P); _, ID, _ = quick._raster(X, T, 1850, 1000, True); A = (X[T[:, 1], 0] - X[T[:, 0], 0]) * (X[T[:, 2], 1] - X[T[:, 0], 1]) - (X[T[:, 2], 0] - X[T[:, 0], 0]) * (X[T[:, 1], 1] - X[T[:, 0], 1]); on = ID >= 0; k_ = ID[on]; s = np.sign(np.bincount(kind[k_], A[k_], len(kinds))); bad = np.zeros(ID.shape, np.uint8); bad[on] = np.sign(A[k_]) != s[kind[k_]]; m, lab, st, ce = cv2.connectedComponentsWithStats(bad)
        for k in range(1, m):
            if st[k, 4] >= 4: y, x = np.argwhere(lab == k)[0]; found.append((int(st[k, 4]), i, v, float(ce[k][0]), float(ce[k][1]), bones[J[T[ID[y, x], 0]]] if kind[ID[y, x]] == 0 else kinds[kind[ID[y, x]]]))
print(f"{time.time() - t0:.0f} s; patches of inside showing (4 pixels or more): {len(found)} over {n} moments and {len(VIEW)} sides; largest {max([f[0] for f in found] or [0])} pixels of 2 x 2 mm")
by = {}; [by.setdefault(f[5], []).append(f[0]) for f in found]; print("by bone (patches, pixels):", {k: (len(v), sum(v)) for k, v in sorted(by.items(), key=lambda q: -sum(q[1]))}); per = np.zeros(n, int); [per.__setitem__(f[1], per[f[1]] + f[0]) for f in found]; print("pixels by moment of the stride:", {round(float(ts[i]), 3): int(per[i]) for i in np.argsort(-per)[:12]})
ims, used = [], []
for f in sorted(found, reverse=True):
    if len(ims) >= int(a["worst"]): break
    if any(f[2] == g[2] and abs(f[1] - g[1]) < 8 and abs(f[3] - g[3]) + abs(f[4] - g[4]) < 120 for g in used): continue
    used.append(f); P = api.points(te[f[1]]).astype(float); cam = quick.ortho((0, .25, .95), VIEW[f[2]], 3.7, 1850, 1000); R = cam["R"]; c = np.array([0, .25, .95]) + R[0] * (f[3] - 925) / cam["s"] - R[1] * (f[4] - 500) / cam["s"]; im = quick.picture([(P, F)], quick.ortho(tuple(c), VIEW[f[2]], .42, 760, 520), sun=(.785, -.366, .5)); ims.append(quick.label(im, f"{f[0]} px, {f[5]}, t={ts[f[1]]:.3f}, {f[2]}"))
ims and quick.save(ROOT / a["out"], quick.sheet(ims, 2))
