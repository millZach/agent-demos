"""Looks for jumps: how much every picture differs from the next one, compared with its neighbours. python tools/jumps.py out/v1 [step]"""
import re, sys, os, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
d = sys.argv[1]; st = int(sys.argv[2]) if len(sys.argv) > 2 else 1; F = [f'{d}/f{n:04d}.png' for n in range(0, int(re.search(r'^DUR = (\d+)', open('src/movie.py').read(), re.M)[1]) * 60, st)]; F = [f for f in F if os.path.exists(f)]
def one(f): return cv2.resize(cv2.imread(f), (270, 480), interpolation=cv2.INTER_AREA).astype('f4')
with ThreadPoolExecutor(4) as ex: P = np.stack(list(ex.map(one, F)))
n = len(P); D = np.array([np.abs(P[(i + 1) % n] - P[i]).mean() for i in range(n)]); m = P.mean((1, 2, 3)); med = np.array([np.median(np.take(D, range(i - 8, i + 9), mode='wrap')) for i in range(n)]); r = D / np.maximum(med, .2)
print(f'{n} pictures; change between neighbours {D.min():.2f} to {D.max():.2f}, middle {np.median(D):.2f}; brightness {m.min():.0f} to {m.max():.0f}'); k = np.argsort(-r)[:14]; print('largest compared with their neighbours: ' + '  '.join(f'{F[i][-8:-4]} ({int(F[i][-8:-4]) / 60:.2f} s) x{r[i]:.2f}' for i in sorted(k)))
b = np.abs(np.diff(np.concatenate([m, m[:1]]))); print('largest steps in brightness: ' + '  '.join(f'{F[i][-8:-4]} {b[i]:.2f}' for i in np.argsort(-b)[:8]))
