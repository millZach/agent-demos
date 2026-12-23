"""Where does one petal go through another, as our eyes see it? Laptop, no Blender: python worlds/pierce.py [first last step]. For every pair of petals: how many points of a 320 wide picture show the first in front and how many the second; both at once = they stand in each other (the smaller number is printed).
islands.py finds only small spots; this finds long cuts too."""
import math, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/src", H + "/worlds", H + "/time"]
import cuts; cuts.stub()
import numpy as np, bloom as B, flower as F, drawcam
W, HH = 320, 180; U, V = np.meshgrid(np.linspace(-1, 1, 101), np.linspace(.005, 1, 190)); su, sv = U.ravel(), V.ravel()


def depth(p, t, g, s):
    q = F.sheet(su, sv, max(F.shape_age(p["ring"], t, p["i"]), 0) * F.LATE[p["var"]], 4 * p["ring"] + p["var"], p["lay"]); M = np.asarray(F.petal_matrix(p, t)); X = q @ M[:3, :3].T + M[:3, 3]; X = (np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1) - g[:3, 3]) @ g[:3, :3]
    z = X[:, 1]; ok = z > .02; x = np.round(W / 2 + s * X[:, 0] / np.maximum(z, .02)).astype(int); y = np.round(HH / 2 - s * X[:, 2] / np.maximum(z, .02)).astype(int); ok &= (x >= 0) & (x < W) & (y >= 0) & (y < HH); D = np.full(HH * W, np.inf); np.minimum.at(D, (y * W + x)[ok], z[ok]); return D


def pairs(f, rings=5, only=None, eps=.004):
    """{(a, b): (points where a is in front of b, points where b is in front of a)}, counted only where nothing else stands before both."""
    t = f / 60; g, hf = drawcam.cam(t); s = W / 2 / math.tan(math.radians(hf) / 2); PL = [p for p in F.petal_list() if p["ring"] < rings and F.age(p["ring"], t) > -.3 and F.reach(F.age(p["ring"], t)) < 9 and (only is None or (p["ring"], p["i"]) in only)]
    D = np.stack([depth(p, t, g, s) for p in PL]); o = np.argsort(D, 0)[:2]; d0, d1 = np.take_along_axis(D, o, 0); ok = np.isfinite(d1) & (d1 - d0 > eps); k, n = np.unique(o[:, ok].T, axis=0, return_counts=True); C = {(a, b): m for (a, b), m in zip(k.tolist(), n.tolist())}; nm = lambda i: (PL[i]["ring"], PL[i]["i"])
    return f, {(nm(a), nm(b)): (m, C[b, a]) for (a, b), m in C.items() if a < b and (b, a) in C and min(m, C[b, a]) >= 12}


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    A = [int(x) for x in sys.argv[1:]] or [2440, 2508, 2]; T = {}
    with ProcessPoolExecutor(4) as ex:
        for f, R in ex.map(pairs, range(*A)):
            for k, v in R.items(): T.setdefault(k, []).append((f, min(v)))
    for k, v in sorted(T.items(), key=lambda q: -sum(m for _, m in q[1])): print(k, "sum", sum(m for _, m in v), " ".join(f"{f}:{m}" for f, m in v))
