"""How much room the camera has: over the treetops, over the silk straight below, to the nearest silk, and whether silk hangs above it.
SHOT=ridge FLY=whole python room.py <movement> [from=0] [to=20] [each=.2]     needs no card"""
import os, sys, glob
os.environ.setdefault('FLY', 'whole'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from layout import *

tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); g = lambda k, d: type(d)(kv.get(k, d)); files = {int(p[-8:-4]) / 60: p for p in glob.glob(f'{DATA}/pull/{tag}/x_*.npy')}; T = np.array(sorted(files)); last = -9.; low = []
TOP = [(n, np.load(f'{DATA}/canopy_{n}.npy', mmap_mode='r')) for n in ('hero', 'lake', 'village', 'peak', 'near', 'mid') if os.path.exists(f'{DATA}/canopy_{n}.npy')]


def crown(x, y):
    for n, a in TOP:
        x0, y0, d, nx, ny = grid(n); i, j = int((x - x0) / d), int((y - y0) / d)
        if 12 < i < nx - 12 and 12 < j < ny - 12: r = max(2, int(6 / d)); return float(a[j - r:j + r + 1, i - r:i + r + 1].max())
    return np.nan


for t in T:
    if t < g('from', 0.) or t > g('to', 99.) or t - last < g('each', .2) - 1e-6: continue
    last = t; p = np.array(flight(t)['pos']); X = np.load(files[t]); q = X.reshape(-1, 3); d = np.linalg.norm(q - p, axis=1); h = np.hypot(q[:, 0] - p[0], q[:, 1] - p[1]); k = h < 12; over = q[k, 2] - p[2] if k.any() else np.array([np.nan]); c = p[2] - crown(p[0], p[1]); low.append((c, t)); b = np.array(flight(t + .05)['pos']) - np.array(flight(t - .05)['pos'])
    print(f"{t:5.2f} s at {p[0]:5.0f} {p[1]:5.0f} {p[2]:4.0f}, {np.linalg.norm(b)*10:4.0f} m/s: {c:5.0f} m over the treetops, silk {'%5.0f m below' % -over.max() if k.any() and over.max() < 0 else 'ABOVE' if k.any() else ' not here'}, nearest silk {d.min():4.0f} m")
print('least room over the treetops: %.0f m at %.2f s' % min(low))
