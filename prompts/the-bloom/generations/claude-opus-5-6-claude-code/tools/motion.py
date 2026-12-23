"""How each frame differs from the one before, in tenths of the film. python3 tools/motion.py DIR -> jumps, loop seam, and strips of consecutive frames."""
import sys, os, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
D = sys.argv[1]; F = sorted(f for f in os.listdir(D) if f.endswith('.png'))
def load(f): return np.asarray(Image.open(f'{D}/{f}').convert('L').resize((320, 180), Image.BOX), 'f4')
with ThreadPoolExecutor(8) as ex: G = np.stack(list(ex.map(load, F)))
d = np.abs(G - np.roll(G, 1, 0)).mean((1, 2)); n = len(F); print(n, 'frames; seam last->first', round(float(d[0]), 2), 'neighbours', d[1:4].round(2), d[-3:].round(2))
print('brightness', G.mean((1, 2)).min().round(), G.mean((1, 2)).max().round())
for k in range(0, n, 30): print(f'{k / 60:5.1f}s change {d[k:k + 30].mean():5.2f} max {d[k:k + 30].max():5.2f} at {k + int(d[k:k + 30].argmax())}', end='\n' if k % 60 else '   |  ')
