"""flash.py [step=2] (farm, in lead/): looks for things that are there in one picture only: every finished picture of the final against the middle of its two neighbours, in small tiles"""
import cv2, os, sys, glob, numpy as np
from multiprocessing.pool import ThreadPool as T
st = int(sys.argv[1]) if len(sys.argv) > 1 else 2; N = sorted(int(os.path.basename(p)[:6]) for p in glob.glob("out/fnf/[0-9]*.jpg")); N = [n for n in N if n % st == 0]
I = dict(zip(N, T(16).map(lambda n: cv2.resize(cv2.imread(f"out/fnf/{n:06d}.jpg", cv2.IMREAD_REDUCED_COLOR_4), (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32), N))); R = {}
for n in N:
    if n - st in I and n + st in I:
        a, b, c = I[n - st], I[n], I[n + st]; d = np.minimum(np.abs(b - a), np.abs(b - c)).mean(2) * (np.sign((b - a).mean(2)) == np.sign((b - c).mean(2))); R[n] = float(np.sort(cv2.blur(d, (9, 9)).ravel())[-60:].mean())
K = sorted(R); out = []
for i, n in enumerate(K):
    near = [R[k] for k in K[max(0, i - 6):i + 7] if k != n]; m = float(np.median(near))
    if R[n] > 3 and R[n] > 1.8 * m: out.append((n, round(n / 60, 2), round(R[n], 1), round(m, 1)))
print(len(N), "pictures,", len(R), "compared; flashes (picture, second, strength, usual around it):"); print(*out, sep="\n")
