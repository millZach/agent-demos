"""Try out how wide the hole round a knot in the net has to be (src/iron.py) and look at it before and after, as the camera sees it. No card, 6 threads at most.
SHOT=race FLY=whole python tools/ironcheck.py table 357,673 6,7,8,9,10,12 g6:360 g4s:760 ../tdd-village/data/pull/g4v:900 race7:1056
SHOT=race FLY=whole python tools/ironcheck.py look out/iron.jpg 357,673,9 g6:360 g4s:760 race7:1056 [w=560] [span=30]"""
import os, sys
[os.environ.setdefault(k, '1') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')]; os.environ.setdefault('SHOT', 'race'); os.environ.setdefault('FLY', 'whole'); os.environ['CUDA_VISIBLE_DEVICES'] = ''; ROOT = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, ROOT + '/src')
import numpy as np, cv2
from scipy.ndimage import gaussian_filter, zoom
from layout import *
from land import land, heights
from iron import iron
do = sys.argv[1]; rest = sys.argv[2:]; kv = {k: v for k, v in (q.split('=') for q in rest if '=' in q)}; rest = [q for q in rest if '=' not in q]
def net(q): n, k = q.rsplit(':', 1); return np.load((n if '/' in n else f'{DATA}/pull/{n}') + f'/x_{int(k):04d}.npy').astype(np.float64), int(k) / 60


def rough(X):          # how far a point lies out of the cloth around it, and how sharply the net is folded there (degrees between neighbouring cells)
    d = np.linalg.norm(X - np.stack([gaussian_filter(X[..., k], 3., mode='nearest') for k in range(3)], -1), axis=-1); N = np.cross(X[1:, :-1] - X[:-1, :-1], X[:-1, 1:] - X[:-1, :-1]); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    a = np.zeros(X.shape[:2]); a[:-1, :-2] = np.degrees(np.arccos(np.clip((N[:, 1:] * N[:, :-1]).sum(-1), -1, 1))); b = np.zeros(X.shape[:2]); b[:-2, :-1] = np.degrees(np.arccos(np.clip((N[1:] * N[:-1]).sum(-1), -1, 1))); return d, np.maximum(a, b)


if do == 'table':
    j, i = (int(v) for v in rest[0].split(',')); radii = [int(v) for v in rest[1].split(',')]; L = land('cpu'); W = 40; s = slice(max(j - W, 0), j + W + 1), slice(max(i - W, 0), i + W + 1); jj, ii = np.mgrid[s]; far = np.hypot(jj - j, ii - i)
    for q in rest[2:]:
        X, t = net(q); d0, a0 = rough(X[s]); ring = [(r, d0[(far > r - .5) & (far <= r + .5)].max().round(0).astype(int), a0[(far > r - .5) & (far <= r + .5)].max().round(0).astype(int)) for r in range(0, 21, 2)]; print(f'{q}  {t:.2f} s: as it is, by distance (cells: m out, degrees):', ' '.join(f'{r}:{d},{a}' for r, d, a in ring)); h = lambda Y: Y[..., 2] - heights(L, Y[..., 0].ravel(), Y[..., 1].ravel(), 'cpu').reshape(Y.shape[:2]); h0 = h(X[s])
        for r in radii:
            Y = iron(X, [(j, i, r)])[s]; d, a = rough(Y); m = far <= r + 3; hh = h(Y); inn = far <= r + .3; e = np.linalg.norm(np.diff(Y, axis=1), axis=-1)[inn[:, 1:]]; print(f'   radius {r}: {d[m].max():.1f} m out, {a[m].max():.0f} degrees; moved by up to {np.linalg.norm(Y - X[s], axis=-1).max():.0f} m; cells {e.min():.1f} to {e.max():.1f} m; above the land {hh[inn].min():.1f} (before {h0[inn].min():.1f}, {(hh[inn] < 0).sum()} of {inn.sum()} points under it)', flush=True)

if do == 'look':
    out = rest[0]; knots = [tuple(float(v) if '.' in v else int(v) for v in q.split(',')) for q in rest[1].split('+')]; w, S = int(kv.get('w', 560)), int(kv.get('span', 30)); rows = []
    def draw(X, t, c, z4, mid, scale):
        cam = flight(t); r, u, f = cam_axes(cam); tx = 18 / cam['lens']; P = np.stack([zoom(X[..., k], z4, order=3) for k in range(3)], -1); v = P - np.array(cam['pos']); z = v @ f; x = ((v @ r) / z / tx + 1) / 2 * 1920; y = (1 - (v @ u) / z / (tx * 9 / 16)) / 2 * 1080; img = np.full((w, w, 3), 40, np.uint8); p = np.stack([(x - mid[0]) * scale + w / 2, (y - mid[1]) * scale + w / 2], -1); N = np.cross(P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1]); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; s = np.array([.75, .1, .65]); s /= np.linalg.norm(s); g = .25 + .75 * np.abs(N @ s); side = (N * v[:-1, :-1]).sum(-1) > 0; order = np.argsort(-z[:-1, :-1], axis=None)
        for q in order:
            a, b = divmod(q, z.shape[1] - 1); quad = p[[a, a, a + 1, a + 1], [b, b + 1, b + 1, b]]
            if quad[:, 0].max() < 0 or quad[:, 0].min() > w or quad[:, 1].max() < 0 or quad[:, 1].min() > w: continue
            cv2.fillConvexPoly(img, np.round(quad * 16).astype(np.int32), tuple(float(v_) for v_ in (np.array([90, 190, 250]) if side[a, b] else np.array([150, 170, 190])) * g[a, b]), cv2.LINE_8, 4)
        return img
    for q in rest[2:]:
        X, t = net(q); Y = iron(X, knots); j, i = knots[0][:2]; s = slice(max(j - S, 0), j + S + 1), slice(max(i - S, 0), i + S + 1); cam = flight(t); r, u, f = cam_axes(cam); tx = 18 / cam['lens']; v = X[s].reshape(-1, 3) - np.array(cam['pos']); z = v @ f; x = ((v @ r) / z / tx + 1) / 2 * 1920; y = (1 - (v @ u) / z / (tx * 9 / 16)) / 2 * 1080; mid = (np.median(x), np.median(y)); scale = w / max(np.ptp(x), np.ptp(y), 1) * 1.0; pics = [draw(k[s], t, None, 4, mid, scale) for k in (X, Y)]
        for im, name in zip(pics, ('before', 'after')): cv2.putText(im, f'{t:.2f} s {name}  1:{scale:.1f}', (10, 26), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2)
        rows.append(np.hstack(pics)); print(q, 'seen around', np.round(mid), 'scale', round(scale, 2), flush=True)
    n = int(kv.get('cols', 2)); rows += [np.zeros_like(rows[0])] * (-len(rows) % n); cv2.imwrite(out, np.vstack([np.hstack(rows[k:k + n]) for k in range(0, len(rows), n)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
