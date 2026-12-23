import pathlib, numpy as np, cv2
R = pathlib.Path(__file__).resolve().parents[1]
for f in ("listener_fine_rest", "listener_low_rest", "listener_rest", "before_feet_fine_rest"):
    p = R / "alien" / "cache" / f"{f}.npz"
    if not p.exists(): print("no", f); continue
    z = np.load(p); V = z["body/v"].astype(float); print(f, p.stat().st_mtime, V.shape)
    for s, sg in (("R", 1), ("L", -1)):
        for top in (.6, 2.0, 6.0):
            v = V[(V[:, 2] < top) & (V[:, 0] * sg > 0)][:, :2] - [13.4 * sg, -12.5]; v[:, 0] *= sg
            if len(v): h = cv2.convexHull(v.astype("f4"))[:, 0]; a = cv2.approxPolyDP(h.reshape(-1, 1, 2), .8, True)[:, 0]; print(s, f"below {top} cm: x {v[:, 0].min():.1f} to {v[:, 0].max():.1f}, y {v[:, 1].min():.1f} to {v[:, 1].max():.1f}; hull", np.round(a, 1).tolist())
    break
