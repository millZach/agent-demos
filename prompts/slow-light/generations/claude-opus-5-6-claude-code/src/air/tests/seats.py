"""Finds real points of the finished hide for the seats in herd.py: place with its relief, normal, bones and weights, and how much hair or crust is near.  python air/tests/seats.py   (on the farm)"""
import pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R.parent / "src"), str(R.parent)]
C = R.parent / "giant" / "cache"; z = np.load(C / "body_near.npz", allow_pickle=True); b = np.load(C / "bind_near.npz", allow_pickle=True); V, N, W, w = z["V"].astype(float), z["N"].astype(float), z["W"].astype(int), z["w"].astype(float); names = [str(q) for q in z["bones"]]
print("near body", V.shape, "hide files", sorted(p.name for p in C.glob("hide_near*")))
for look in ("hero", "under"):
    q = np.load(C / f"hide_near{'' if look == 'near' else '_' + look}.npz", allow_pickle=True)
    if look == "hero": print({k: q[k].shape for k in q.files})
    P = V + N * q["h"][:, None]; hair = []
    for k in ("fringe", "mane"):
        if k in q.files: r = q[k]; hair.append((k, r))
    def root(r):          # roots are given as numbers of points or as places
        r = np.asarray(r); return P[r.astype(int)] if r.ndim == 1 else (P[r[:, 0].astype(int)] if r.shape[1] < 3 or np.allclose(r[:, 0], np.round(r[:, 0])) and r[:, 0].max() > 50 else r[:, :3].astype(float))
    roots = {k: root(r) for k, r in hair}; print(look, {k: (len(v), v.min(0).round(2), v.max(0).round(2)) for k, v in roots.items()})
    for n, x, y in ((("withers", .06, .45), ("back", .10, .10), ("rump", .21, -1.25), ("loin", .16, -.75)) if look == "hero" else (("withers", -.05, .45), ("back", -.10, .10), ("rump", -.20, -1.25), ("loin", -.16, -.75))):
        near = np.flatnonzero((np.hypot(P[:, 0] - x, P[:, 1] - y) < .03) & (N[:, 2] > .3)); i = near[np.argmax(P[near, 2])]; d = {k: (int((np.linalg.norm(v - P[i], axis=1) < .10).sum()), round(float(np.linalg.norm(v - P[i], axis=1).min()), 2)) for k, v in roots.items()}; around = np.flatnonzero(np.linalg.norm(P - P[i], axis=1) < .05); off = (P[around] - P[i]) @ N[i]
        print(f"SEAT {look} {n}", (tuple(P[i].round(4).tolist()), tuple(N[i].round(3).tolist()), {names[a]: round(float(c), 3) for a, c in zip(W[i], w[i]) if c > .004}))
        print(f"  {look} {n:13s} p {P[i].round(3).tolist()} n {N[i].round(2).tolist()} bones {({names[a]: round(float(c), 2) for a, c in zip(W[i], w[i]) if c > .02})} rib {float(b['rib'][i]):.2f} relief {q['h'][i]:.3f} rough within 5 cm {off.min():.3f}..{off.max():.3f} hair (number within 10 cm, nearest) {d}")
