"""Mean colour (R G B) of one place in a run of finished pictures: py/bin/python lead/patch.py A B x,y,w,h [x,y,w,h ...]   (fractions of the picture)"""
import sys, cv2, numpy as np
from multiprocessing import Pool
a, b = int(sys.argv[1]), int(sys.argv[2]); B = [tuple(float(v) for v in s.split(",")) for s in sys.argv[3:]]
def one(f):
    cv2.setNumThreads(1); g = cv2.imread(f"out/final_done/{f:04d}.png")
    if g is None: return f, None
    H, W = g.shape[:2]; return f, [g[int(y * H):int((y + h) * H), int(x * W):int((x + w) * W)].reshape(-1, 3).mean(0)[::-1] for x, y, w, h in B]
with Pool(12) as p:
    old = None
    for f, m in p.imap(one, range(a, b + 1)):
        if m is None: print(f, "-"); continue
        print(f, "  |  ".join(f"{c[0]:6.1f} {c[1]:6.1f} {c[2]:6.1f}" + ("" if old is None else "  (" + " ".join(f"{v:+.1f}" for v in c - o) + ")") for c, o in zip(m, old or m))); old = m
