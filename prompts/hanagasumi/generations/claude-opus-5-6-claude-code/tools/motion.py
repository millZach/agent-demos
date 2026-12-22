"""Checks finished frames in motion. python tools/motion.py DIR first last -> frames that jump, flicker spots, and a sheet of 12 frames (DIR/../check_first.jpg)."""
import sys, os, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
D, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = list(range(a, b + 1))
def load(f): im = Image.open(f'{D}/f{f:04d}.png').convert('RGB'); return np.asarray(im.convert('L').resize((320, 180), Image.BOX), 'f4'), im.resize((640, 360), Image.LANCZOS) if f in S else None, im.size
S = {F[round(i * (len(F) - 1) / 11)] for i in range(12)}
with ThreadPoolExecutor(6) as ex: R = list(ex.map(load, F))
G = np.stack([r[0] for r in R]); print(f'{len(F)} frames, sizes {set(r[2] for r in R)}, mean brightness {G.mean((1, 2)).min():.0f}-{G.mean((1, 2)).max():.0f}')
d = np.abs(np.diff(G, axis=0)).mean((1, 2)); m = np.median(d); print('change per frame: median %.2f, max %.2f at %d' % (m, d.max(), F[int(d.argmax()) + 1]), '| jumps:', [F[i + 1] for i in range(1, len(d) - 1) if d[i] > 1.8 * max(d[i - 1], d[i + 1]) and d[i] > 1])
p = np.abs(G[1:-1] - (G[:-2] + G[2:]) / 2); s = p.mean((1, 2)); k = np.argsort(-s)[:4]; print('least smooth frames:', [(F[int(i) + 1], round(float(s[i]), 2)) for i in k], 'median', round(float(np.median(s)), 2))
w = Image.new('RGB', (1920, 1440)); [w.paste(r[1], ((i % 3) * 640, (i // 3) * 360)) for i, r in enumerate([r for r in R if r[1]])]; w.save(os.path.join(os.path.dirname(os.path.abspath(D)), f'check_{a:04d}.jpg'), quality=90)
