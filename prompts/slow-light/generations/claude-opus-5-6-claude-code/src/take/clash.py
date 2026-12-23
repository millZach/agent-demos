"""Do the animals pass through each other, through the ground or too near to our eye? All at the same true moment, every 0.1 s, with the light bodies (8324 points each). System Python, on the farm:   nice taskset -c 234-281 python take/clash.py"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take")]
import cast, path, plan
def part(T):
    from scipy.spatial import cKDTree
    from giant import api as G
    B = {n: G.load(n, light=True, make=False) for n in cast.GIANTS}; o = []
    for t in T:
        S = {n: np.concatenate([g.shape(float(t)), g.ear("L", G.Times(float(t))), g.ear("R", G.Times(float(t)))]) for n, g in B.items()}; E = np.asarray(path.eye(t)[0], float); K = {n: cKDTree(v) for n, v in S.items()}; N = list(S)
        if B["hero"].leaf:
            for q, v in zip(("its plant", "strip in its lips"), B["hero"].leaf.seen(B["hero"].lips(G.Times(float(t))) if hasattr(B["hero"], "lips") else G.Times(float(t)))): d, k = cKDTree(v).query(E); o.append(("eye", q, float(d), t, v[k]))
        for i, a in enumerate(N):
            d, k = K[a].query(E); o.append(("eye", a, float(d), t, S[a][k])); o.append(("low", a, float(S[a][:, 2].min()), t, S[a][S[a][:, 2].argmin()]))
            for b in N[i + 1:]:
                if np.linalg.norm(S[a].mean(0) - S[b].mean(0)) < 14: d, k = K[b].query(S[a]); j = d.argmin(); o.append((a, b, float(d[j]), t, S[a][j]))
    return o
if __name__ == "__main__":
    T = np.arange(-4, 25.01, .1)
    with ProcessPoolExecutor(24) as ex: r = [q for p in ex.map(part, np.array_split(T, 48)) for q in p]
    for key in sorted({q[:2] for q in r}):
        w = [q for q in r if q[:2] == key]; m = min(w, key=lambda q: q[2])
        if key[0] == "low": print(f"{key[1]:6s} lowest point {m[2]:.2f} m at {m[3]:.1f} s, place {np.round(m[4], 1)}")
        elif key[0] == "eye": print(f"{key[1]:6s} nearest to our eye {m[2]:.2f} m at {m[3]:.1f} s, place {np.round(m[4], 1)}")
        else: print(f"{key[0]} and {key[1]}: nearest {m[2]:.2f} m at {m[3]:.1f} s, place {np.round(m[4], 1)}")
