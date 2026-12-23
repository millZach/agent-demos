"""Looks for jumps and frozen people in the plain functions of cast.py. python people/motion.py t0 t1   (runs on the laptop, a few seconds)"""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "src"), os.path.dirname(__file__)]
import numpy as np, cast
from body import IX
a, b = float(sys.argv[1]), float(sys.argv[2]); T = np.arange(a, b, 1 / 30)
for k in cast.SEATS:
    p = cast.person(k); r = []; W = np.array([cast.world(k, t) for t in T])
    for n in ("head", "chest", "handR", "handL", "footR", "hips"):
        M = W[:, IX[n]]; P = M[:, :3, :3] @ p.J[n] + M[:, :3, 3]; v = np.linalg.norm(np.diff(P, axis=0), axis=1) * 30; acc = np.linalg.norm(np.diff(P, 2, axis=0), axis=1) * 900; r.append(f"{n} {v.mean():.2f}/{v.max():.1f} m/s, {acc.max():.0f} m/s2 at {T[acc.argmax() + 1]:.2f}")
    print(k, " | ".join(r), flush=True)
