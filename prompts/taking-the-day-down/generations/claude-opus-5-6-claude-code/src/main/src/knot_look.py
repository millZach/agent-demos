"""Where in the net a crumpled spot sits that shows at a place of a picture.   SHOT=race FLY=whole python knot_look.py <movement> <film second> <px> <py> [r=12]     px, py in a picture 1920 wide. Prints the rows and columns of the net whose points fall within r pixels, how crumpled they are, and the same spot in the pictures around it."""
import sys, os, numpy as np
from scipy.ndimage import gaussian_filter
from layout import DATA, flight, cam_axes
m, t, px, py = sys.argv[1], *map(float, sys.argv[2:5]); kv = dict(q.split('=') for q in sys.argv[5:]); R = float(kv.get('r', 12))
def load(t): return np.load(f'{DATA}/pull/{m}/x_{round(t * 60):04d}.npy').astype(np.float64)
def px_of(X, t): c = flight(t); r, u, f = cam_axes(c); e = X - np.array(c['pos']); z = e @ f; k = c['lens'] / 36 * 1920 / np.maximum(z, 1); return 960 + (e @ r) * k, 540 - (e @ u) * k, z
def crumple(X, s=3.): return np.linalg.norm(X - np.stack([gaussian_filter(X[..., k], s, mode='nearest') for k in range(3)], -1), axis=-1)
X = load(t); u, v, z = px_of(X, t); near = (np.hypot(u - px, v - py) < R) & (z > 10); c = crumple(X); j, i = np.nonzero(near); print('net', X.shape, 'points there:', len(j))
if len(j):
    o = np.argsort(-c[j, i])[:12]; [print(f'  row {j[q]:4d} column {i[q]:4d}  crumpled {c[j[q], i[q]]:5.1f} m  at {X[j[q], i[q]].round(0)}  {z[j[q], i[q]]:.0f} m away') for q in o]; J, I = j[o[0]], i[o[0]]; w = slice(max(J - 40, 0), J + 41), slice(max(I - 40, 0), I + 41); cc = c[w]; print('around it: middle', np.median(cc).round(2), 'highest', cc.max().round(1)); big = np.argwhere(cc > .5 * cc.max()) + [w[0].start, w[1].start]; print('rows', big[:, 0].min(), big[:, 0].max(), 'columns', big[:, 1].min(), big[:, 1].max())
    for d in np.arange(-.9, .91, .15):
        try: Y = load(t + d)
        except FileNotFoundError: continue
        q = Y[J, I]; a = px_of(q[None], t + d); print(f'  {t + d:6.2f} s: pixel {a[0][0]:6.0f} {a[1][0]:6.0f}  {a[2][0]:5.0f} m away, crumpled up to {crumple(Y)[w].max():.1f} m')
