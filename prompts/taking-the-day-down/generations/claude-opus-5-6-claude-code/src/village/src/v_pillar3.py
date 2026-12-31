import sys, numpy as np, warp as wp
from layout import *
from land import *
wp.config.quiet = True; wp.init(); L = land('cpu'); d, j0, i0 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
for t in map(float, sys.argv[4].split(',')):
    X = np.load(f'{d}/x_{round(t * 30) * 2:04d}.npy'); s = X[j0 - 60:j0 + 61, i0 - 60:i0 + 61]; g = heights(L, s[..., 0].ravel().astype(np.float32), s[..., 1].ravel().astype(np.float32)).reshape(s.shape[:2]); a = s[..., 2] - g
    print(f'{t} at {X[j0, i0].round()} height along the row, every 4th:', a[60, ::4].round().astype(int).tolist()); print('     along the column:', a[::4, 60].round().astype(int).tolist()); print('     x along the row:', s[60, ::4, 0].round().astype(int).tolist())
