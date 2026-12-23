"""Sudden changes of the mean colour or of the four corners and the middle between neighbouring pictures (a lamp, a haze or a thing that is switched, not moved):
  nice -n 10 py/bin/python lead/flash.py out/rough2_done 0 6441 2      folder, first, last, step (2 = only every second picture is real) [ext]
How far one step stands out from the mean of the steps before and after it, for the whole picture and nine fields. Prints what stands out by more than 1.2 (whole) or 5 (one field)."""
import sys, cv2, numpy as np
from multiprocessing import Pool
d, a, b, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); ext = sys.argv[5] if len(sys.argv) > 5 else "png" if __import__("glob").glob(f"{d}/[0-9]*.png") else "jpg"
def one(f):
    cv2.setNumThreads(1); g = cv2.imread(f"{d}/{f:04d}.{ext}")
    if g is None: return np.full((10, 3), np.nan)
    g = cv2.resize(g, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32); return np.stack([g.mean((0, 1))] + [g[y * 18:y * 18 + 18, x * 32:x * 32 + 32].mean((0, 1)) for y in range(3) for x in range(3)])
F = list(range(a, b + 1, s))
with Pool(16) as p: M = np.array(p.map(one, F, chunksize=16))
D = np.diff(M, axis=0); E = np.abs(D[1:-1] - (D[:-2] + D[2:]) / 2).max(2); O = np.abs(D[1:-1]).max(2)     # step k+1: from F[k+1] to F[k+2]
E = np.minimum(E, O); r = [(E[k, 0], E[k, 1:].max(), F[k + 1], int(E[k, 1:].argmax())) for k in range(len(E))]
hit = [x for x in r if x[0] > 1.2 or x[1] > 5]; hit.sort(key=lambda x: -max(x[0] / 1.2, x[1] / 5))
print(len(hit), "places"); [print(f"{x[2]} to {x[2] + s} = {x[2] / 60:.2f} s   whole {x[0]:.1f}   one field {x[1]:.1f} (field {x[3]})") for x in hit[:45]]
