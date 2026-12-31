"""Where the silk is drawn together into a long bundle it stood 20 to 45 m high over the land; over the lake we look exactly along that bundle and it seemed a pillar, or a ghost. Here it lies down: the higher a point, the more it sinks, so all layers keep their order. No card.
python gather.py <movement> <new name> [cap=9] [lo=2.2] [hi=4.5] [in0=10.4] [in1=11.1] [out0=13.15] [out1=13.55] [since=9.6] [until=13.8]     writes data/pull/<new name>: only the pictures of these seconds, those that do not change as links"""
import glob, os, shutil, sys, time
os.environ['CUDA_VISIBLE_DEVICES'] = ''
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, warp as wp
from layout import DATA
from land import land, heights

a, b = sys.argv[1:3]; kv = dict(cap=9., lo=2.2, hi=4.5, in0=10.4, in1=11.1, out0=13.15, out1=13.55, since=9.6, until=13.8); kv.update({k: float(v) for k, v in (q.split('=') for q in sys.argv[3:])}); P, Q = f'{DATA}/pull/{a}', f'{DATA}/pull/{b}'; wp.config.quiet = True; wp.init(); L = land('cpu'); t0 = time.time(); CELL = 12.
ramp = lambda v, p, q: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v, float) - p) / (q - p), 0, 1)); shutil.rmtree(Q, ignore_errors=True); os.makedirs(Q)
files = [p for p in sorted(glob.glob(f'{P}/x_*.npy')) if kv['since'] - 1e-6 <= int(os.path.basename(p)[2:-4]) / 60 <= kv['until'] + 1e-6]; F = np.load(sorted(glob.glob(f'{P}/x_*.npy'))[0]); area = np.median(np.linalg.norm(F[1:, :-1] - F[:-1, :-1], axis=2) * np.linalg.norm(F[:-1, 1:] - F[:-1, :-1], axis=2)); print(f'{len(files)} pictures, one cell of the net is {area**.5:.1f} m wide', flush=True)


def one(p):
    T = int(os.path.basename(p)[2:-4]) / 60; k = float(ramp(T, kv['in0'], kv['in1']) * (1 - ramp(T, kv['out0'], kv['out1']))); dst = f'{Q}/{os.path.basename(p)}'
    if k < 1e-3: os.link(p, dst); return T, 0., 0.
    X = np.load(p); x0, y0 = X[..., 0].min() - 3 * CELL, X[..., 1].min() - 3 * CELL; u, v = (X[..., 0] - x0) / CELL, (X[..., 1] - y0) / CELL; n, _, _ = np.histogram2d(v.ravel(), u.ravel(), bins=(int(v.max()) + 4, int(u.max()) + 4), range=((0, int(v.max()) + 4), (0, int(u.max()) + 4)))          # how many layers of cloth lie over each piece of land
    n = cv2.GaussianBlur((n * area / CELL**2).astype(np.float32), (0, 0), 1.6); w = cv2.remap(n, (u - .5).astype(np.float32), (v - .5).astype(np.float32), cv2.INTER_LINEAR); w = cv2.GaussianBlur(ramp(w, kv['lo'], kv['hi']).astype(np.float32), (0, 0), 5.)
    g = np.maximum(heights(L, X[..., 0].ravel(), X[..., 1].ravel(), 'cpu').reshape(X.shape[:2]), 0); h = np.maximum(X[..., 2] - g, 0); low = kv['cap'] * (1 - np.exp(-h / kv['cap'])); d = (h - low) * w * k; X[..., 2] -= d; np.save(dst, X.astype(np.float32)); return T, float(d.max()), float((w > .5).mean())


for p in files[:1]: one(p)
with ThreadPoolExecutor(int(os.environ.get('MANY', 5))) as io: R = [r for r in io.map(one, files[1:])]
[shutil.copyfile(f'{P}/{f}', f'{Q}/{f}') for f in ('meta.npz', 'fan.npz') if os.path.exists(f'{P}/{f}')]; print('film second: sinks by up to (m), share of the cloth that is gathered: ' + ', '.join(f'{r[0]:.2f}: {r[1]:.0f}, {r[2]:.2f}' for r in R[::12])); print(f'finished, {time.time()-t0:.0f} s')
