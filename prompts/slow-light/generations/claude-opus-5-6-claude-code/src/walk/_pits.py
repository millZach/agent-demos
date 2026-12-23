"""Holes in the middle of a clay plate at the pool: places where the lid is missing though it goes on all round.   python walk/_pits.py [dx]
Prints for each hole its middle, size, how deep, and which cells were taken out; writes out/walk/pits.npz (grid of the state)."""
import pathlib, sys
R_ = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R_ / q) for q in ("walk", "src", "land")]
import numpy as np, cv2, route as R
dx = float(sys.argv[1]) if len(sys.argv) > 1 else .008; X, Y = np.meshgrid(np.arange(-3.6, 11.6, dx), np.arange(27.4, 42.6, dx)); R.FINE = True
z, w = R.bank(X, Y, True); r = w["r"]; lid = w["clay"] | (w["ramp"] > .5); inside = (r < 3.3) & (r > -1.5)
free = (~lid & inside).astype("u1"); n, L, st, mid = cv2.connectedComponentsWithStats(free, connectivity=4); water = np.bincount(L[(r < -.4) & (free > 0)], minlength=n) > 0          # reaches the open water
K = R.blocks(X, Y, .155, 619, .6, .85, .03, .2); M = R.blocks(X, Y, .34, 616, .2, .85, .07, .30); rows = []; hull = []
for i in range(1, n):
    if water[i] or st[i, 4] * dx * dx < 4e-4: continue
    x0, y0, a, b = st[i, :4]; s = (slice(y0, y0 + b), slice(x0, x0 + a)); m = L[s] == i; ring = cv2.dilate(m.astype("u1"), np.ones((3, 3), "u1"), iterations=2) > 0; top = np.median(z[s][ring & ~m]) if (ring & ~m).any() else np.nan; k = np.unique(np.round(K[s][m][:, :2], 2), axis=0); q = np.unique(np.round(M[s][m][:, :2], 2), axis=0)
    rows.append((st[i, 4] * dx * dx * 1e4, X[0, 0] + mid[i, 0] * dx, Y[0, 0] + mid[i, 1] * dx, a * dx, b * dx, top - np.median(z[s][m]), float(np.median(r[s][m])), len(k), len(q)))
    if st[i, 4] * dx * dx > (6e-4 if np.hypot(rows[-1][1] - 3.2, rows[-1][2] - 30) < 3.2 else 12e-4) and min(st[i, 2], st[i, 3]) * dx > .021:
        c = cv2.convexHull(np.argwhere(m)[:, ::-1].astype("f4"))[:, 0]; g = c.mean(0); u = c - g; c = g + u * (1 + .012 / dx / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1)); c = cv2.approxPolyDP(c[:, None].astype("f4"), .5, True)[:, 0]; hull.append([[round(float(X[0, 0] + (x0 + q[0]) * dx), 3), round(float(Y[0, 0] + (y0 + q[1]) * dx), 3)] for q in c])
rows.sort(reverse=True); print(f"{len(rows)} holes inside plates, all round the pool")
for v in rows: print(f"  {v[0]:6.0f} cm2 at ({v[1]:.2f}, {v[2]:.2f}), {v[3] * 100:.0f} x {v[4] * 100:.0f} cm, {v[5] * 100:.0f} cm deep, {v[6]:.2f} m from the water's edge, cells {v[7]} small {v[8]} middle")
import json
if "--write" in sys.argv: (R_ / "walk" / "closed.json").write_text(json.dumps(hull)); print(len(hull), "outlines in walk/closed.json")
