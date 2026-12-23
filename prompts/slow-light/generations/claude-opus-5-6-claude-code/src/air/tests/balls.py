"""Head, neck and trunk of a giant as a few balls that ride on its bones: enough to know whether its breath stands in its own shade.  python air/tests/balls.py -> air/cache/giant_balls.json   (on the farm, again when the body changes)"""
import json, pathlib
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; z = np.load(R.parent / "giant" / "cache" / "body_far.npz", allow_pickle=True); V, W, w, B = z["V"].astype(float), z["W"].astype(int), z["w"].astype(float), [str(q) for q in z["bones"]]; top = np.array(B)[W[np.arange(len(V)), w.argmax(1)]]; o = []
groups = [("loin",), ("root",), ("chest", "bladeL", "bladeR"), *[(f"neck{i}",) for i in range(1, 9)], ("head", "jaw", "lipL1", "lipL2", "lipL3", "lipR1", "lipR2", "lipR3", "lidL", "lidR", "eyeL", "eyeR")]
for g in groups:
    i = np.flatnonzero(np.isin(top, g)); P = V[i]
    if len(P) < 8: print("few points", g, len(P)); continue
    a = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][0] if g[0] in ("head", "loin", "root", "chest") else np.array([0, .55, .83]); u = (P - P.mean(0)) @ a; n = max(1, int(round((u.max() - u.min()) / .40)))
    for k in range(n):
        m = (u >= u.min() + (u.max() - u.min()) * k / n) & (u <= u.min() + (u.max() - u.min()) * (k + 1) / n)
        if m.sum() < 5: continue
        q = P[m]; c = (q.min(0) + q.max(0)) / 2; r = float(np.median(np.linalg.norm((q - c) - np.outer((q - c) @ a, a), axis=1))); s = {}
        for j in i[m]:
            for b, v in zip(W[j], w[j]): s[B[b]] = s.get(B[b], 0) + float(v)
        s = dict(sorted(s.items(), key=lambda x: -x[1])[:4]); t = sum(s.values()); o.append(dict(at=[round(float(x), 3) for x in c], r=round(r, 3), bones={b: round(v / t, 3) for b, v in s.items()}))
(R / "cache" / "giant_balls.json").write_text(json.dumps(o)); print(len(o), "balls"); [print(b["at"], b["r"], b["bones"]) for b in o]
