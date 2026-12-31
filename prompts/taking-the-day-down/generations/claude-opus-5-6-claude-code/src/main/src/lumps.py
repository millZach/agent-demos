"""Where is the silk balled up from all sides, into bubbles and small bags?   python lumps.py <movement> [every=8] [from=1] [to=301] [balled=.3]
Measured by how far the points around a spot still reach out, against flat cloth: 1 flat, .5 folded one way, near 0 a ball."""
import sys, glob, json
sys.path.insert(0, 'src')
from multiprocessing import get_context
import numpy as np, cv2
from scipy.ndimage import label
from layout import flight, DATA


def balled(X, M, s=4.):
    """The measure above for a whole picture. M: how far points are apart in flat cloth (across, along), squared and added."""
    G = lambda q: cv2.GaussianBlur(q, (0, 0), s, borderType=cv2.BORDER_REPLICATE); X = (X - X.mean((0, 1))).astype(np.float64); m = G(X); return ((G(X**2) - m**2).sum(2) / (s * s * M)).astype(np.float32)


def rest(tag): m = np.load(f'{DATA}/pull/{tag}/meta.npz'); a = np.abs(np.gradient(m['back'].astype(np.float64), axis=0)); return m['cell'].astype(np.float64)**2 + a**2


def one(job):
    k, tag, lim = job; from filmprep import cam_axes; cv2.setNumThreads(1); X = np.load(f'{DATA}/pull/{tag}/x_{k:04d}.npy').astype(np.float32); q = balled(X, rest(tag)); c = flight(k / 60); r, u, f = cam_axes(c); v = X - np.array(c['pos'], np.float32); z = v @ f; h = 18 / c['lens']; px = 1280 + 1280 * (v @ r) / (h * z); py = 720 - 1280 * (v @ u) / (h * z)
    seen = (z > 60) & (px > -20) & (px < 2580) & (py > -20) & (py < 1460) & (z < 4500); l, n = label((q < lim) & seen); out = []
    if n:
        size = np.bincount(l.ravel(), minlength=n + 1); size[0] = 0
        for i in np.argsort(size)[::-1][:14]:
            if size[i] < 10: break
            w = l == i; out.append((k + 1, int(size[i]), float(q[w].min()), int(px[w].mean()), int(py[w].mean()), int(np.ptp(px[w])), int(np.ptp(py[w])), float(z[w].mean()), int(np.nonzero(w)[0].mean()), int(np.nonzero(w)[1].mean())))
    return out


if __name__ == '__main__':
    kv = dict(a.split('=', 1) for a in sys.argv[2:]); tag = sys.argv[1]; n = len(glob.glob(f'{DATA}/pull/{tag}/x_*.npy')); ks = range(int(kv.get('from', 1)) - 1, min(n, int(kv.get('to', n))), int(kv.get('every', 8)))
    with get_context('spawn').Pool(12) as p: R = p.map(one, [(k, tag, float(kv.get('balled', .3))) for k in ks], chunksize=1)
    print('holds: ' + '; '.join(f"{h['name']:.0f} at {h['at']:.2f} off {h['off'] or 0:.2f} back {h.get('back', 0):.0f}" for h in json.loads(str(np.load(f'{DATA}/pull/{tag}/meta.npz')['hold']))))
    for q in R: print(f'{q[0][0] if q else "-"}: ' + '  '.join(f'({a[3]},{a[4]}) {a[5]}x{a[6]} n{a[1]} q{a[2]:.2f} [{a[8]},{a[9]}]' for a in q))
