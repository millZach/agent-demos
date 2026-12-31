"""Looks at the finished pictures as a film: which picture does not lie between its neighbours, where does something flicker, where does nothing move?
python vfilm.py <folder> [first=1] [last=112] [sheet=out.jpg]    (no card needed)
For every picture k: the middle of its two neighbours is taken along the movement (optical flow, both ways) and compared with it, square by square (60 x 60 of 960 x 540).  A jump or a flicker is what is left over."""
import os, sys, time
from multiprocessing import Pool
import numpy as np, cv2
d = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); t0 = time.time(); a, b = int(kv.get('first', 1)), int(kv.get('last', 112)); name = lambda k: f'{d}/p_{k:04d}.png'; W, H, S = 960, 540, 60
off = int(kv.get('off', 0)); sec = lambda k: (k + off - 1) / 30 + (13.2 if not off else 0)


def load(k): return cv2.resize(cv2.imread(name(k)), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
def blocks(e): return e.reshape(H // S, S, W // S, S).mean((1, 3))


def one(k):
    cv2.setNumThreads(1); A, M, B = (load(q) for q in (k - 1, k, k + 1)); g = [cv2.cvtColor(np.uint8(np.clip(q, 0, 255)), cv2.COLOR_BGR2GRAY) for q in (A, M, B)]; f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); y, x = np.mgrid[0:H, 0:W].astype(np.float32); w = []
    for o, src in ((g[0], A), (g[2], B)): v = f.calc(g[1], o, None); w.append(cv2.remap(src, x + v[..., 0], y + v[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    left = np.abs(np.minimum(np.abs(M - w[0]), np.abs(M - w[1])).mean(2)); mid = (w[0] + w[1]) / 2; tone = np.abs(cv2.GaussianBlur(M, (0, 0), 12) - cv2.GaussianBlur(mid, (0, 0), 12)).mean(2); v = f.calc(g[0], g[1], None)
    return k, blocks(left), blocks(tone), float(np.median(np.hypot(v[..., 0], v[..., 1]))), M.mean((0, 1)), float(np.abs(M - A).mean())


if __name__ == '__main__':
    ks = [k for k in range(a + 1, b) if all(os.path.exists(name(q)) for q in (k - 1, k, k + 1))]
    with Pool(int(kv.get('cpu', 12))) as p: R = p.map(one, ks, chunksize=2)
    L, T = np.stack([r[1] for r in R]), np.stack([r[2] for r in R]); mv = np.array([r[3] for r in R]); mean = np.stack([r[4] for r in R]); ch = np.array([r[5] for r in R]); print(f'{len(ks)} pictures looked at, {time.time() - t0:.0f} s')
    for what, Q in (('left over after the movement', L), ('step of light', T)):
        med = np.stack([np.median(Q[max(i - 4, 0):i + 5], 0) for i in range(len(Q))]); e = Q - med; o = np.argsort(-e.max((1, 2)))[:10]; print(f'{what}: usual {np.median(Q):.2f}, highest {Q.max():.2f}; standing out most:'); [print(f'   picture {ks[i]} ({sec(ks[i]):.2f} s) square x {np.unravel_index(e[i].argmax(), e[i].shape)[1] * S * 2 + S} y {np.unravel_index(e[i].argmax(), e[i].shape)[0] * S * 2 + S} of 1920x1080: {Q[i].flat[e[i].argmax()]:.2f}, around it {med[i].flat[e[i].argmax()]:.2f}') for i in o]
    d2 = np.abs(mean[1:-1] * 2 - mean[:-2] - mean[2:]).max(1); o = np.argsort(-d2)[:5]; print('whole picture, step of brightness (0..255): ' + ', '.join(f'{ks[i + 1]}: {d2[i]:.2f}' for i in o)); print('movement, pixels of 960 per picture, median: ' + ' '.join(f'{sec(k):.1f}s:{m:.1f}' for k, m in list(zip(ks, mv))[::6])); print(f'stillest: picture {ks[ch.argmin()]} changes by {ch.min():.2f}, usual {np.median(ch):.2f}')
