"""how bright the film is, every quarter second: py/bin/python lead/bright.py out/<folder> <fps>. mean = average of 0..255, p95 = the bright parts, dark = share of the picture under 12"""
import cv2, numpy as np, os, sys
from concurrent.futures import ThreadPoolExecutor
d, fps = sys.argv[1], int(sys.argv[2]); cv2.setNumThreads(1); step = max(1, round(fps / 4)); F = [f for f in range(0, 60 * fps, step) if os.path.exists(f'{d}/{f:05d}.jpg')]
def one(f): x = cv2.imread(f'{d}/{f:05d}.jpg', cv2.IMREAD_REDUCED_COLOR_4).astype(np.float32); y = x @ np.array([.114, .587, .299], np.float32); return f / fps, y.mean(), np.percentile(y, 95), (y < 12).mean() * 100
with ThreadPoolExecutor(4) as p: R = list(p.map(one, F))
for i in range(0, len(R), 8): print('  '.join(f'{t:5.2f}s {m:3.0f}/{b:3.0f} {k:2.0f}%' + ('<' if m < 18 and k > 45 else ' ') for t, m, b, k in R[i:i + 8]))
print('dark places (mean under 18 and more than 45 % nearly black):', ' '.join(f'{t:.2f}' for t, m, b, k in R if m < 18 and k > 45) or 'none')
