"""Lays the skein of cranes over the finished pictures of the ridge.   FLY=whole SHOT=ridge python tools/birds.py <folder> <new folder> <first> <last> ["key=value, ..." of the skein] [pick=106,150] [where=1]
FPS=60 W=2560 in the environment for the final. where=1 only tells where the birds are, second by second. Pictures without birds are linked, not copied."""
import os, sys
[os.environ.setdefault(k, '1') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')]          # numpy keeps 0.8 GB less per process that way
os.environ.setdefault('SHOT', 'ridge'); os.environ.setdefault('FLY', 'whole'); ROOT = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, ROOT + '/src')
import cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
from layout import *
from wings import Skein, smooth

a = [v for v in sys.argv[1:] if '=' not in v]; kv = [v for v in sys.argv[1:] if '=' in v]; own = dict(v.split('=', 1) for v in kv if v.split('=')[0] in ('pick', 'where', 'sub', 'n')); KEYS = eval('dict(' + ', '.join(v for v in kv if v.split('=')[0] not in own) + ')'); BIRDS = Skein(flight, cam_axes, **KEYS)
SUN = np.array(sun_dir()); SUN = SUN / np.linalg.norm(SUN); FPS = float(os.environ.get('FPS', 30)); W = int(os.environ.get('W', 1920)); H = W * 9 // 16; SS, SUB = 8, int(own.get('sub', 7)); LIT, SKY, HAZE = np.array([1., .60, .27]) * 1.25, np.array([.20, .205, .26]), np.array([.70, .56, .44])


def seen(P, t):
    """Points of the world in the picture: x, y in pixels and the way to them."""
    c = flight(t); r, u, f = cam_axes(c); v = P - np.array(c['pos']); z = v @ f; k = 18 / c['lens']; return np.stack([((v @ r) / z / k + 1) * W / 2, (1 - (v @ u) / z / (k * 9 / 16)) * H / 2], -1), z


def lay(im, t):
    """The birds of the second t over a picture (BGR, 0 to 255). They are blurred by their own movement and ours, as everything else is."""
    lin = None; ts = t + ((np.arange(SUB) + .5) / SUB - .5) * .5 / FPS; X = [BIRDS.birds(q) for q in ts]; Q = [seen(x, q) for x, q in zip(X, ts)]; day = 1 - float(smooth((t - 4.2) / 1.0))
    for i in range(BIRDS.n):
        xy = np.array([q[0][i] for q in Q]); z = np.array([q[1][i] for q in Q])
        if z.min() < 4: continue
        x0, y0 = np.floor(xy.reshape(-1, 2).min(0)).astype(int) - 3; x1, y1 = np.ceil(xy.reshape(-1, 2).max(0)).astype(int) + 4; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1 - x0 < 1 or y1 - y0 < 1: continue
        acc = np.zeros(((y1 - y0), (x1 - x0), 4), np.float32)
        for s in range(SUB):
            tri = X[s][i]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); eye = np.array(flight(ts[s])['pos']); face = np.sign(np.einsum('ij,ij->i', n, eye - tri.mean(1))); n = n * face[:, None]; front = n @ SUN
            col = .15 * (np.clip(front, 0, 1)[:, None] * LIT * day + .28 * np.clip(-front, 0, 1)[:, None] * LIT * day + SKY * (.65 + .35 * n[:, 2:3])); far = float(z[s].mean()); h = 1 - np.exp(-far / 5200.); col = col * (1 - h) + HAZE * (.35 + .65 * day) * h
            tile = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS, 4), np.float32)
            for j in np.argsort(-z[s].mean(1)): cv2.fillConvexPoly(tile, np.round((xy[s, j] - (x0, y0)) * SS * 16).astype(np.int32), (*col[j].tolist(), 1.), cv2.LINE_8, 4)
            acc += cv2.resize(tile, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) / SUB
        acc = cv2.GaussianBlur(acc, (0, 0), .55 * W / 1920)
        if lin is None: lin = (im.astype(np.float32) / 255)**2.2
        p = lin[y0:y1, x0:x1]; p[:] = p * (1 - acc[..., 3:]) + acc[..., 2::-1]
    return im if lin is None else np.clip(lin**(1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8)


def one(k):
    src, dst = f'{a[0]}/p_{k:04d}.png', f'{a[1]}/p_{k:04d}.png'; im = cv2.imread(src)
    if im is None: return f'{k} is not there'
    if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    out = lay(im, (k - 1) / FPS)
    if os.path.exists(dst): os.remove(dst)
    if out is im:
        try: os.link(src, dst)
        except OSError: cv2.imwrite(dst, im)
    else: cv2.imwrite(dst, out)


if __name__ == '__main__':
    if own.get('where'):
        for t in np.arange(0, 8.01, .3): X = BIRDS.birds(t); q, z = seen(X.mean((1, 2)), t); ok = (z > 4) & (q[:, 0] > 0) & (q[:, 0] < W) & (q[:, 1] > 0) & (q[:, 1] < H); print(f'{t:4.1f} s  {ok.sum():2d} in the picture' + (f'  leader ({q[0, 0]:5.0f},{q[0, 1]:5.0f})  all {np.ptp(q[ok, 0]):4.0f} x {np.ptp(q[ok, 1]):4.0f}  {np.median(z[ok]):4.0f} m away, {2.6 / np.median(z[ok]) * flight(t)["lens"] / 18 * 960:4.1f} px wide' if ok.any() else ''))
        sys.exit()
    os.makedirs(a[1], exist_ok=True); ks = [int(v) for v in own['pick'].split(',')] if 'pick' in own else range(int(a[2]), int(a[3]) + 1)
    with ProcessPoolExecutor(int(own.get('n', 3))) as pool: bad = [r for r in pool.map(one, ks, chunksize=4) if r]
    print(f'{len(ks) - len(bad)} pictures with their birds', *bad)
