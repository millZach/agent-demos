"""py/bin/python beasts_steps.py name -> out/s_<name>.png: eight moments of the step from the side (skin and bones), stretch of the legs and slip of planted feet"""
import numpy as np, cv2, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import beasts_rig as R; n = sys.argv[1]; d = np.load(f"tmp/b_{n}.npz"); v, F = d["v"].astype(float), d["F"]; W, isl = R.weights(n, v, F); T = []; S = 230; st = {}; lo, hi = np.array([-1.55, -.12]), np.array([1.5, 1.75]); g = R.GAIT["cow" if n[:3] == "cow" else n]
for i in range(8):
    ph = i / 8; q, _ = R.skin(R.mats(n, ph), W, v); inf = {}; R.pose(n, ph, inf); [st.__setitem__(l, max(st.get(l, 0), s)) for l, s in inf["stretch"].items()]; fn = np.cross(q[F[:, 1]] - q[F[:, 0]], q[F[:, 2]] - q[F[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-9; o = np.argsort(q[F].mean(1)[:, 0]); w, h = ((hi - lo) * S).astype(int); im = np.full((h, w, 3), 70, np.uint8); P = lambda p: np.stack([(p[..., 1] - lo[0]) * S, h - (p[..., 2] - lo[1]) * S], -1).round().astype(np.int32); sh = np.clip(fn[o] @ np.array([.35, -.2, .8]) * .45 + .5 + .25 * np.abs(fn[o][:, 0]), .08, 1.2)
    for p, s, f in zip(P(q[F[o]]), sh, fn[o]):
        if f[0] > 0: cv2.fillConvexPoly(im, p, (int(150 * s), int(170 * s), int(190 * s)))
    cv2.line(im, (0, int(h + lo[1] * S)), (w, int(h + lo[1] * S)), (60, 220, 255), 1)
    for l, js in inf["joints"].items():
        if l[1] == "L": cv2.polylines(im, [P(np.array(js))], False, (60, 60, 255), 2)
        t, down = inf["toe"][l]; cv2.circle(im, tuple(int(x) for x in P(t)), 5, (0, 255, 0) if down else (0, 90, 255), -1)
    cv2.putText(im, f"{ph:.3f}", (8, 20), 0, .6, (255, 255, 255), 1); T.append(im)
cv2.imwrite(f"out/s_{n}.png", np.vstack([np.hstack(T[k:k + 4]) for k in (0, 4)])); a, b = [R.pose(n, x, i_) and i_ for x, i_ in ((.10, {}), (.1001, {}))]; print(n, "stretch", {k: round(x, 3) for k, x in st.items()}, "planted foot against the ground, m a cycle:", {l: round(float((b["toe"][l][0] - a["toe"][l][0])[1] / .0001 - g["S"]), 4) for l in st if a["toe"][l][1]})
