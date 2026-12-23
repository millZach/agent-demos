"""How far up the forearm the direct view ever looks: python hand/_zseen.py [step]     For every moment the lowest z of the arm (cm from the wrist, elbow -59) that stands in the picture, with 40 pixels to spare."""
import sys, math, numpy as np
sys.path[:0] = ["hand"]; import rim; S = rim.S; sys.path[:0] = ["take", "src"]; import path, sections
dt = float(sys.argv[1]) if len(sys.argv) > 1 else .1; T = np.arange(0, 24.95, dt); zz = np.arange(-59, 1, 1.); an = np.linspace(0, 2 * np.pi, 10, endpoint=False); best = {n: np.full(len(T), np.nan) for n in "RL"}
for i, t in enumerate(T):
    C = np.array(path.matrix(t), float); b = path.body(t - .13); I = {}; S.pose(I, **{k: x for k, x in b["values"].items() if k in S.STAND}); h = math.radians(b["heading"]); W = np.array([[math.cos(h), math.sin(h), 0], [-math.sin(h), math.cos(h), 0], [0, 0, 1]])
    for n in "RL":
        q = I[n]; F = np.array([1 if n == "R" else -1, 1, 1.]); r = np.interp(zz, [-59, -45, -20, 0], [6.5, 6.0, 5.0, 4.0]); P = np.stack([r[:, None] * np.cos(an), r[:, None] * np.sin(an), np.repeat(zz[:, None], len(an), 1)], 2) @ S.R_H * F + S.WRIST * F; X = (P - S.ELBOW * F) @ q["Rf"].T + q["E"]; X = X @ W.T * .01 + np.array(b["at"]); c = (X - C[:3, 3]) @ C[:3, :3]; d = -c[..., 2]; ok = (d > .03) & (np.abs(c[..., 0]) < d * 1000 / 960) & (np.abs(c[..., 1]) < d * 580 / 960); a = ok.any(1)
        if a.any(): best[n][i] = zz[a.argmax()]
for s, (a, b) in sections.SECTIONS.items():
    m = (T >= (a - 1) / 30 - .05) & (T <= (b - 1) / 30 + .05); print(s, f"{(a - 1) / 30:.1f} to {(b - 1) / 30:.1f} s", {n: ("never in the picture" if np.isnan(best[n][m]).all() else f"from z {np.nanmin(best[n][m]):.0f} (at {T[m][np.nanargmin(best[n][m])]:.1f} s), in the picture {np.isfinite(best[n][m]).mean() * 100:.0f} percent of the time") for n in "RL"})
