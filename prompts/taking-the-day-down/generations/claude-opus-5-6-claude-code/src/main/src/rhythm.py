"""Do pictures from different runs differ in a rhythm (every 2nd, 4th, 8th)?   python rhythm.py <dir> <from> <to>
Two calm pieces of the picture are followed: how much each picture differs from its two neighbours, and its brightness against them, sorted by its place in the rhythm."""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); cv2.setNumThreads(1); BOX = {'night mountains': (1900, 330, 600, 240), 'silk on the slope': (200, 560, 700, 200), 'sky': (300, 60, 800, 180)}
def cut(k): p = cv2.imread(f'{d}/p_{k:04d}.png').astype(np.float32).mean(2); return {n: cv2.GaussianBlur(p[y:y + h, x:x + w], (0, 0), 1.5) for n, (x, y, w, h) in BOX.items()}
with ThreadPoolExecutor(12) as io: P = dict(zip(range(a, b + 1), io.map(cut, range(a, b + 1))))
for n in BOX:
    r = {k: P[k][n] - (P[k - 1][n] + P[k + 1][n]) / 2 for k in range(a + 1, b)}; rms = {k: float(np.sqrt((v**2).mean())) for k, v in r.items()}; lum = {k: float(v.mean()) for k, v in r.items()}; print(f'{n}: ' + '; '.join(f'every {m}: ' + ' '.join(f'{np.mean([rms[k] for k in rms if k % m == q]):.3f}' for q in range(m)) for m in (2, 4, 8))); print('    brightness against neighbours ' + ' '.join(f'{np.mean([lum[k] for k in lum if k % 8 == q]):+.4f}' for q in range(8)))
