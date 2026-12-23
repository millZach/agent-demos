"""How well my forearm sits on the alien's own: python hand/join.py [alien/cache/listener_fine_rest.npz]     (farm, some seconds, no Blender)
Both meshes in rest. Rings around the forearm, z in cm along it (elbow -59, wrist 0): how far my skin stands over (+) or under (-) theirs, in mm: mean, lowest, highest; where a surface is missing it says so.
  python hand/join.py <file> 22.5,23.5,24.0        the same in the film's pose at these times of the image
Their mesh ends at -46, mine begins at -52: between them both must have the same shape, better mine .3 to 1 mm outside."""
import pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "hand")]
import rim; S = rim.S
def profile(P, z, w=.35, n=36):
    """Radius of a surface around the axis at height z, in n directions."""
    q = P[abs(P[:, 2] - z) < w]; a = np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360; r = np.hypot(q[:, 0], q[:, 1]); o = np.full(n, np.nan)
    for i in range(n): m = abs((a - i * 360 / n + 180) % 360 - 180) < 180 / n; o[i] = np.median(r[m]) if m.sum() > 1 else np.nan
    return o
def to_hand(V, side):
    """Body coordinates (cm) -> hand frame of that side."""
    F = np.array([1 if side == "R" else -1, 1, 1.]); return (np.asarray(V, float) * F - S.WRIST) @ S.R_H.T if hasattr(S, "R_H") else None
def rings(M, B, at=(-51.5, -50.5, -49.5, -48.5, -47.5, -46.5), loud=True):
    worst = 0
    for h in at:
        a, b = profile(M, h), profile(B, h); d = (a - b) * 10; ok = np.isfinite(d)
        if not ok.any(): print(f"  z {h:6.1f}  nothing to compare"); continue
        i = np.nanargmax(np.abs(d)); worst = max(worst, abs(d[i]))
        if loud: print(f"  z {h:6.1f}  their radius {np.nanmin(b):4.2f} to {np.nanmax(b):4.2f} cm   mine over theirs: mean {np.nanmean(d):5.2f}  low {np.nanmin(d):5.2f}  high {np.nanmax(d):5.2f} mm  (largest at {i * 10} degrees)  directions without a pair {int((~ok).sum())}")
    return worst
def posed(z, side, M_, I):
    """Their skin and mine in one pose, both turned back into the resting forearm (hand frame, cm)."""
    F = np.array([1 if side == "R" else -1, 1, 1.]); V = z["body/v"].astype(float); q = to_hand(V, side); k = np.where((V[:, 0] * F[0] > 30) & (q[:, 2] > -70) & (q[:, 2] < -40) & (abs(q[:, 0]) < 14) & (abs(q[:, 1]) < 14))[0]; names = [str(b) for b in z["bones"]]; w, i = z["body/w"][k].astype(float), z["body/i"][k]; P = np.zeros((len(k), 3)); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    for b in np.unique(i[w > 0]):
        n = names[b]; m = M_[n]; W = np.where(i == b, w, 0).sum(1); P += W[:, None] * (V[k] @ m[:3, :3].T + m[:3, 3])
    f, _, _ = rim.flesh(side); mine = f.points(I).astype(float); mine = mine[to_hand(f.V, side)[:, 2] < -40]; back = lambda X: to_hand((X - I["E"]) @ I["Rf"] + S.ELBOW * F, side); return back(mine), back(P), sorted({names[b] for b in np.unique(i[w > .02])})
if __name__ == "__main__":
    f = R / (sys.argv[1] if len(sys.argv) > 1 else "alien/cache/listener_fine_rest.npz"); z = np.load(f); V = z["body/v"].astype(float); print(f, "body", V.shape)
    if len(sys.argv) < 3:
        for side in "RL":
            F = 1 if side == "R" else -1; B = to_hand(V[V[:, 0] * F > 40], side); B = B[(abs(B[:, 0]) < 14) & (abs(B[:, 1]) < 14) & (B[:, 2] > -64) & (B[:, 2] < -38)]; M = np.load(R / "assets" / f"hand_{side}.npz")["skin/v"].astype(float); M = M[M[:, 2] < -38]
            print(side, "rest"); rings(M, B)
    else:
        sys.path[:0] = [str(R / q) for q in ("take", "src")]; import path
        for t in [float(x) for x in sys.argv[2].split(",")]:
            C = np.array(path.matrix(t), float); b = path.body(t - (C[2, 3] + 6.5) / 2 if t > 20 else t - .26); v = {k: x for k, x in b["values"].items() if k in S.STAND}; I = {}; M_ = S.pose(I, **v)
            for side in "RL": m, B, n = posed(z, side, M_, I[side]); print(f"{t:.2f} s {side}, their skin follows {n}"); rings(m, B)
