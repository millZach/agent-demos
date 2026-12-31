"""How fast does the silk really move, in metres a second and in points of the picture?   python speed.py <movement> [from=150] [to=260] [every=4]
Asked for the near part of the sheet (up to 900 m in from the hem) that is in the picture."""
import sys, glob
sys.path.insert(0, 'src')
from multiprocessing import get_context
import numpy as np
from layout import flight, DATA, cam_axes
from silk import PULL


def shown(X, k):
    c = flight((k - 1) / 60); r, u, f = cam_axes(c); v = X - np.array(c['pos'], np.float32); z = v @ f; h = 18 / c['lens']; return 1280 + 1280 * (v @ r) / (h * z), 720 - 1280 * (v @ u) / (h * z), z


def one(job):
    tag, k = job; L = lambda q: np.load(f'{DATA}/pull/{tag}/x_{q - 1:04d}.npy').astype(np.float32); near = np.load(f'{DATA}/pull/{tag}/meta.npz')['back'] < 900; a, b, c = L(k - 1), L(k), L(k + 1); v = (c - a) * 30; acc = (a + c - 2 * b) * 3600; s = np.linalg.norm(v, axis=2); px, py, z = shown(b, k); qx, qy, _ = shown(c, k + 1); see = near & (z > 60) & (px > 0) & (px < 2560) & (py > 0) & (py < 1440); go = np.hypot(qx - px, qy - py)
    along = v[..., 0] * PULL[0] + v[..., 1] * PULL[1]; i = np.argmax(np.where(see, s, 0)); return k, *np.percentile(s[see], [50, 95, 99.5]), s[see].max(), np.median(along[see]), np.percentile(np.abs(v[..., 2][see]), 99), np.percentile(np.linalg.norm(acc, axis=2)[see], [95, 99.5]), np.percentile(go[see], [50, 95, 99.5]), int(px.ravel()[i]), int(py.ravel()[i])


if __name__ == '__main__':
    kv = dict(q.split('=', 1) for q in sys.argv[2:]); tag = sys.argv[1]; n = len(glob.glob(f'{DATA}/pull/{tag}/x_*.npy'))
    with get_context('spawn').Pool(12) as p: R = p.map(one, [(tag, k) for k in range(max(2, int(kv.get('from', 150))), min(n - 1, int(kv.get('to', 260))), int(kv.get('every', 4)))], chunksize=1)
    print('time | metres a second: middle, 95 %, 99.5 %, most | with the pull | up or down 99 % | acceleration 95 %, 99.5 % | points a picture: middle, 95 %, 99.5 % | fastest at')
    for r in R: print(f'{(r[0]-1)/60:4.2f} | {r[1]:4.0f} {r[2]:4.0f} {r[3]:4.0f} {r[4]:4.0f} | {r[5]:4.0f} | {r[6]:4.0f} | {r[7][0]:5.0f} {r[7][1]:5.0f} | {r[8][0]:4.1f} {r[8][1]:4.1f} {r[8][2]:4.1f} | ({r[9]}, {r[10]})')
