"""How steady is the light on the wax? For every pair of neighbouring frames, the median change in brightness of the picture where nothing was cut (the median ignores blades and curls), and that change over a tenth of a second. python tools/light.py out/v1 [first] [last]"""
import sys, os, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
d = sys.argv[1]; a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1439); F = [f"{d}/f{n:04d}.png" for n in range(a, b + 1)]
def one(f): return cv2.resize(cv2.imread(f, cv2.IMREAD_REDUCED_COLOR_4), (90, 160), interpolation=cv2.INTER_AREA)[30:135, 8:82].mean(2).astype("f4")
with ThreadPoolExecutor(6) as ex: P = np.stack(list(ex.map(one, F)))
def gain(x, y): m = (x > 25) & (y > 25); return float(np.median(y[m] / x[m])) if m.sum() > 200 else 1.
g = np.array([gain(P[i], P[i + 1]) for i in range(len(P) - 1)]); s = 100 * (g - 1)
print("largest change of the light from one frame to the next: %.1f %%; middle %.2f %%" % (np.abs(s).max(), np.median(np.abs(s)))); L = np.cumsum(np.log(g)); 
for lo in range(a, b, 150):
    q = s[lo - a:lo - a + 150]; w = L[lo - a:lo - a + 150]; r = [100 * (np.exp(w[i:i + 12].max() - w[i:i + 12].min()) - 1) for i in range(0, max(len(w) - 12, 1), 6)]; print(f"frames {lo:4d}-{lo + 149:4d}: step at most {np.abs(q).max():4.1f} %, swing inside a fifth of a second {np.median(r):4.1f} % (at most {max(r):4.1f} %)")
k = 1240 - a
if 0 <= k < len(s) - 40: print("steps from 1240: " + " ".join(f"{x:.1f}" for x in s[k:k + 40]))
