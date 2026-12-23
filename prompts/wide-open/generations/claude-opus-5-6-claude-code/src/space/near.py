"""Which single petals pass us so near that lead/shutter.py takes them for a wrong pair?   python space/near.py FRAME [...]"""
import sys, numpy as np
sys.path[:0] = ["src", "space"]
import spwake as W
for f in map(int, sys.argv[1:]):
    for k, q in W.numbers().items():
        a, b = W.rel(q, (f - .25) / 60), W.rel(q, (f + .25) / 60); d = np.minimum(np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)); g = np.degrees(np.arccos(np.clip((a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1), -1, 1)))
        i = np.argsort(-g)[:2]; x, y, _ = W.picture(a[i], (f - .25) / 60); print(f, k, [f"turns {g[j]:.0f} deg, {d[j]:.2f} m away, moves {np.linalg.norm(a[j] - b[j]):.2f} m, " + ("behind us" if u == 9 else f"x {u:.2f} y {v:.2f}") + ("" if f / 60 > q["on"][j] else ", not born yet") for j, u, v in zip(i, x, y)])
