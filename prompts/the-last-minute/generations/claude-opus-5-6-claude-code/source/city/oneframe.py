"""finds things that change for exactly one picture: a picture is compared with the ones before and after it, in 96 x 54 fields. [FPS=60] python oneframe.py folder [from to]"""
import cv2, numpy as np, os, sys
from concurrent.futures import ThreadPoolExecutor
fps = float(os.environ.get('FPS', 30)); d = sys.argv[1]; a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 99999); cv2.setNumThreads(1); f = sorted(int(x[:-4]) for x in os.listdir(d) if x.endswith('.jpg') and x[:-4].isdigit()); f = [i for i in f if a <= i <= b]
def rd(i): x = cv2.imread(f'{d}/{i:05d}.jpg', cv2.IMREAD_REDUCED_GRAYSCALE_4); return None if x is None else cv2.resize(x, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)
with ThreadPoolExecutor(3) as p: S = dict(zip(f, p.map(rd, f)))
R = []
for i in f:
    if any(S.get(k) is None for k in (i - 1, i, i + 1)): continue
    p, q, n = S[i - 1], S[i], S[i + 1]; lo, hi = np.minimum(p, n), np.maximum(p, n); out = np.maximum(lo - q, 0) - np.maximum(q - hi, 0); R.append((float(np.sort(np.abs(out).ravel())[-260:].mean()), i, float(out.sum() / 5184), float((np.abs(out) > 14).mean() * 100)))
m = np.median([r[0] for r in R]) if R else 0; print(len(R), 'pictures compared, usual value', round(float(m), 1))
for v, i, s, c in sorted(R, reverse=True)[:14]: print(f'{i:05d}  {i / fps:.3f} s  {v:6.1f}  {"darker" if s > 0 else "brighter"} {abs(s):.2f}  {c:.1f} % of the picture')
