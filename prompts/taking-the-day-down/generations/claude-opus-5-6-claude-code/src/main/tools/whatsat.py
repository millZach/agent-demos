"""Which points of the cloth lie at a spot of a picture.   SHOT=ridge FLY=whole python tools/whatsat.py g4 216 155,490 1425,380 ..."""
import sys, os, numpy as np
sys.path.insert(0, 'src'); from layout import *; import packed
film, k = sys.argv[1], int(sys.argv[2]); B = f'{DATA}/film_{film}'; S = np.load(f'{B}/film.npz'); X = packed.load(str(S['files'][k - 1])); c = dict(pos=S['pos'][k - 1], yaw=float(S['yaw'][k - 1]), pitch=float(S['pitch'][k - 1])); r, u, f = cam_axes(c); tx = 18 / float(np.ravel(S['lens'])[min(k - 1, np.size(S['lens']) - 1)]); ty = tx * 9 / 16
v = X - np.array(c['pos']); z = v @ f; px, py = ((v @ r) / z / tx + 1) * 960, (1 - (v @ u) / z / ty) * 540; back, side, along = (np.load(f'{B}/silk_{n}.npy').reshape(X.shape[:2]) for n in ('back', 'side', 'along')); fade = np.load(f'{B}/silk_fade.npy').reshape(X.shape[:2]); T = float(S['times'][k - 1]); print(f'film second {T:.2f}, net {X.shape[:2]}')
import land; H = {}
def ground(x, y):
    for n in ('hero', 'peak', 'village', 'lake', 'near', 'mid', 'far'):
        x0, y0, d, nx, ny = grid(n); i, j = int((x - x0) / d), int((y - y0) / d)
        if 2 < i < nx - 3 and 2 < j < ny - 3: H.setdefault(n, np.load(f'{DATA}/{n}.npy', mmap_mode='r')); return float(H[n][j, i])
for a in sys.argv[3:]:
    x, y = (float(q) for q in a.split(',')); near = (z > 5) & (np.hypot(px - x, py - y) < 9); j, i = np.nonzero(near); o = np.argsort(z[j, i]); print(f'pixel {a}: {len(j)} points')
    last = -99
    for q in o:
        if z[j[q], i[q]] < last + 25: continue
        last = z[j[q], i[q]]; p = X[j[q], i[q]]; print(f'   row {j[q]:4d} column {i[q]:4d}   {last:6.0f} m away   at {p[0]:6.0f} {p[1]:6.0f} {p[2]:5.0f}, ground {ground(p[0], p[1]):5.0f}   back {back[j[q], i[q]]:5.0f} side {side[j[q], i[q]]:5.0f}   fade {fade[j[q], i[q]]:.2f}')
