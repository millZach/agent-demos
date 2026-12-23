"""How the light of the film (4 m/s) treats moving parts. A part that comes towards us is drawn out by 1 / (1 - v/4), one that goes away is squeezed; at 4 m/s towards us it would be seen twice.
  python designb/light.py [names]       every baked giant, every film picture 0 to 24 s: the parts that are drawn out most, how fast, how far away, in the picture or not"""
import pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "designb"), str(ROOT / "giant"), str(ROOT / "take"), str(ROOT / "src"), str(ROOT)]
import path
from reacher import Reacher
b = Reacher().rig.b; C = 4.0; T = np.arange(0, 24.01, .1); EYE = np.array([path.eye(t)[0] for t in T]); CAM = np.array([np.asarray(path.matrix(t), float)[:3, :3] for t in T])
for name in [x for x in sys.argv[1:]] or ["hero", "under", "left", "bank", "calf", "over1", "over2", "west"]:
    f = np.load(ROOT / "designb" / "moves" / f"{name}.npz"); te, M = f["te"].astype(float), f["M"].astype(float); B = [str(x) for x in f["bones"]]; lab, P = [], []
    for i, n in enumerate(B):
        if n.startswith(("lid", "eye", "blade", "root")): continue
        for e in ("head", "tail"):
            if e == "head" and not n.startswith(("lo", "foot", "toes", "jaw")): continue
            lab.append(n + ("" if e == "tail" else " (root)")); P.append(np.einsum("tij,j->ti", M[:, i, :, :3], np.asarray(b[n][e], float)) + M[:, i, :, 3])
    P = np.stack(P, 1); V = np.linalg.norm(np.gradient(P, te, axis=0), axis=2); rows = []
    for t, E, A in zip(T, EYE, CAM):
        d = np.linalg.norm(P - E, axis=2); g = te[:, None] + d / C; s = np.gradient(g, te, axis=0); up = (g[:-1] <= t) & (g[1:] > t); k = up.argmax(0); ok = up.any(0); j = np.arange(P.shape[1]); q = (P[k, j] - E) @ A; see = ok & (q[:, 2] < -.3) & (np.abs(q[:, 0]) < -q[:, 2]) & (np.abs(q[:, 1]) < -.62 * q[:, 2]); twice = up.sum(0) + ((g[:-1] > t) & (g[1:] <= t)).sum(0) > 1
        rows += [(1 / max(s[k[i], i], .05), V[k[i], i], t, d[k[i], i], lab[i], bool(twice[i])) for i in j if see[i]]
    if not rows: print(f"{name}: never in the picture"); continue
    out = f"{name}: "; near = [r for r in rows if r[3] < 14] or rows
    for title, l, key in (("drawn out", near, lambda r: -r[0]), ("fastest", near, lambda r: -r[1])):
        got, seen = [], set()
        for r in sorted(l, key=key):
            if r[4].split(" ")[0] in seen: continue
            seen.add(r[4].split(" ")[0]); got.append(f"{r[4]} x{r[0]:.2f} at {r[2]:.1f} s ({r[1]:.1f} m/s, {r[3]:.1f} m away{', seen twice' if r[5] else ''})")
            if len(got) == 5: break
        out += f"\n  {title}: " + "; ".join(got)
    print(out + f"\n  seen twice: {sum(r[5] for r in rows)} of {len(rows)} points", flush=True)
