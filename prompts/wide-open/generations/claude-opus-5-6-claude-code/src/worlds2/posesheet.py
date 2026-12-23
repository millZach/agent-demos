"""Draws the poses kept by dry.py as shaded points, from the front and the side: python worlds2/posesheet.py 4"""
import os, sys, cv2, numpy as np
n = sys.argv[1]; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = np.load(f"{H}/worlds2/_data/dry{n}.npz"); parts = sorted({k.rsplit("_", 1)[0] for k in D.files}); C = {"down": (150, 170, 255), "skin": (170, 170, 255), "wings": (255, 120, 90), "hard": (40, 160, 255), "gills": (60, 60, 230)}; rows = []
for ax, sg in ((0, 1), (1, 1)):
    row = []
    for k in ("rest", "p9", "p0", "p3"):
        i = np.full((420, 460, 3), 245, np.uint8); P = [(D[f"{p}_{k}"], C.get(p, (120, 120, 120))) for p in parts]; V = np.concatenate([v for v, _ in P]); K = np.concatenate([np.tile(c, (len(v), 1)) for v, c in P]); dep = V[:, 1] if ax == 0 else V[:, 0]; o = np.argsort(dep); V, K, dep = V[o], K[o], dep[o]; sh = .55 + .45 * (dep - dep.min()) / np.ptp(dep)
        x = (230 + (-V[:, 0] if ax == 0 else V[:, 1]) * 150).astype(int); y = (390 - V[:, 2] * 165).astype(int); g = (x > 1) & (x < 458) & (y > 1) & (y < 418)
        for dx in (0, 1): i[y[g], x[g] + dx] = (K * sh[:, None])[g]
        cv2.line(i, (0, 390), (460, 390), (120, 120, 120), 1); cv2.putText(i, k, (8, 20), 0, .6, (0, 0, 0), 1); row.append(i)
    rows.append(np.hstack(row))
cv2.imwrite(f"{H}/look/worlds2/pose{n}.jpg", np.vstack(rows)); print(parts)
