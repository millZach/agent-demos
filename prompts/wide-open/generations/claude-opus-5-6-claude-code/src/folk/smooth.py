"""bash folk/py smooth.py who:kind ...    is the movement itself smooth? Change of speed of hands, feet, head over 64 steps of the loop: largest against typical (3 is soft, 10 is a jolt)"""
import sys, numpy as np, crew
from fbody import IX
for a in sys.argv[1:]:
    w, k = a.split(":"); p = crew.person(w); n = 64; L = {b: [] for b in ("handR", "handL", "footR", "footL", "head", "shankR", "shankL")}
    for i in range(n):
        W = crew.bones(w, k, i / n)
        for b in L:
            L[b].append(W[IX[b]][:3, :3] @ p.J[b] + W[IX[b]][:3, 3])
    o = []
    for b, X in L.items():
        X = np.array(X); A = np.linalg.norm(np.roll(X, -1, 0) - 2 * X + np.roll(X, 1, 0), axis=1) * 1000; o.append(f"{b} {A.max() / np.median(A):4.1f} at {A.argmax() / n:.2f}")
    print(f"{a:12s}", " | ".join(o))
