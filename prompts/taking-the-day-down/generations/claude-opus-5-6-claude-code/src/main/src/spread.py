"""On the slope beyond the lake the pull had drawn 170 m of silk together into a strip 20 m wide, while the silk beside it was stretched. From the lake that strip looked like a figure standing on the slope. Here the silk is spread again: along every
row of the net it is shared out evenly over the width it has, and what is left of the folds lies low.   spread(X, along, heights, t)
python spread.py <movement> <new name> [since=9.9] [until=13.7] [step=6] [key=value]     writes a movement for a quick film (roll.py)"""
import sys, os, glob, json, shutil
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from layout import DATA

KEYS = dict(begin=[9.9, 10.7], cols=[95, 150, 430, 500], rows=[-20, -10, 640, 760], wide=62., hem=[20., 15., 90.], down=14., smooth=5., again=2, fine=[2., 3.5], high=[34., 70.])          # high: waves that stand higher than this above the treetops stay as they are
soft = lambda x: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip(x, 0, 1))
edge = lambda n, k: soft((np.arange(n) - k[0]) / (k[1] - k[0])) * (1 - soft((np.arange(n) - k[2]) / (k[3] - k[2])))


class Spread:
    def __init__(s, along, keys=None):
        s.k = {**KEYS, **(keys or {})}; n0, n1 = along.shape; s.w = edge(n0, s.k['rows'])[:, None] * edge(n1, s.k['cols'])[None]; s.a = along.astype(np.float64)
        # evenly spaced places along every row (2 m of cloth), to smooth in metres and not in columns
        s.lo, s.hi = max(s.k['cols'][0] - 80, 0), min(s.k['cols'][3] + 130, n1); s.rows = np.nonzero(s.w.max(1) > 0)[0]; s.m = 900; q = s.k['hem']; s.wide = q[0] + (s.k['wide'] - q[0]) * soft((np.arange(n0) - q[1]) / (q[2] - q[1]))          # at the hem less, or it comes out straight as a ruler

    def share(s, t): b = s.k['begin']; return float(soft((t - b[0]) / (b[1] - b[0]))) if b[1] > b[0] else 1.

    def at(s, X, ground, t):
        """ground(x, y): how high the land with its treetops is, without its small bumps."""
        f = s.share(t)
        if f <= 0: return X
        lo, hi = s.lo, s.hi; Y = X.astype(np.float64).copy(); h = X[..., 2] - ground(X[..., 0], X[..., 1]); P = Y[..., :2].copy(); up = gaussian_filter(h, (6., 14.), mode='nearest'); w = s.w * (1 - soft((up - s.k['high'][0]) / (s.k['high'][1] - s.k['high'][0]))); W = w[..., None]
        for _ in range(int(s.k['again'])):
            Q = P.copy()
            for j in s.rows:
                a = s.a[j, lo:hi]; o = 1. if a[-1] >= a[0] else -1.; u = np.linspace(a[0], a[-1], s.m); d = abs(u[1] - u[0]); L = _line(np.stack([np.interp(o * u, o * a, P[j, lo:hi, k]) for k in range(2)], 1), s.wide[j] / d); Q[j, lo:hi] = np.stack([np.interp(o * a, o * u, L[:, k]) for k in range(2)], 1)
            P = P + (Q - P) * W
        if s.k['smooth'] > 0: S = np.stack([gaussian_filter(P[..., k], (s.k['smooth'], 1.), mode='nearest') for k in range(2)], -1); P = P + (S - P) * W * soft((np.arange(len(P)) - 4.) / 30.)[:, None, None]
        P = Y[..., :2] + (P - Y[..., :2]) * f; q = s.k['down']; low = np.where(h > 0, q * np.log1p(np.maximum(h, 0) / q) * .8, h); low = gaussian_filter(low, s.k['fine'], mode='nearest'); w = w * f; Y[..., :2] = P; Y[..., 2] = ground(P[..., 0], P[..., 1]) + h * (1 - w) + low * w; return Y.astype(X.dtype)


def tops(area=(-1700., 1500., 500., 5200.), c=5., wide=9.):
    """The slope with its forest as the silk lies on it: from treetop to treetop."""
    import cv2; from land import land, heights; from scipy.ndimage import map_coordinates
    L = land('cpu', pre='canopy_'); x0, y0, x1, y1 = area; nx, ny = int((x1 - x0) / c), int((y1 - y0) / c); x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * c, y0 + (np.arange(ny) + .5) * c); z = heights(L, x.ravel().astype(np.float32), y.ravel().astype(np.float32), 'cpu').reshape(ny, nx).astype(np.float32); z = cv2.GaussianBlur(cv2.dilate(z, np.ones((3, 3), np.uint8)), (0, 0), wide / c, borderType=cv2.BORDER_REPLICATE)
    return lambda x, y: map_coordinates(z, [(y - y0) / c - .5, (x - x0) / c - .5], order=1, mode='nearest').astype(np.float64)


def _line(L, s):
    """Smoothed, with both ends running on straight."""
    n = int(4 * s); a = L[:1] - (L[n:0:-1] - L[:1]); b = L[-1:] - (L[-2:-n - 2:-1] - L[-1:]); return gaussian_filter1d(np.concatenate([a, L, b]), s, axis=0)[n:n + len(L)]


if __name__ == '__main__':
    import warp as wp; wp.config.quiet = True; wp.init()
    a, b = sys.argv[1:3]; kv = dict(q.split('=', 1) for q in sys.argv[3:]); since, until, step = float(kv.pop('since', 9.9)), float(kv.pop('until', 13.7)), int(kv.pop('step', 6)); H = tops()
    o = f'{DATA}/pull/{b}'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o); Q = dict(np.load(f'{DATA}/pull/{a}/meta.npz')); S = Spread(np.broadcast_to(Q['along'], (1025, 1025)), {k: json.loads(v) for k, v in kv.items()}); f = [p for p in sorted(glob.glob(f'{DATA}/pull/{a}/x_*.npy')) if since - 1e-6 <= int(p[-8:-4]) / 60 <= until + 1e-6]
    from concurrent.futures import ThreadPoolExecutor
    def one(p): X = np.load(p); Y = S.at(X, H, int(p[-8:-4]) / 60); np.save(f'{o}/{os.path.basename(p)}', Y); return np.abs(Y - X).max()
    with ThreadPoolExecutor(6) as io: r = list(io.map(one, f[::step]))
    [shutil.copyfile(f'{DATA}/pull/{a}/{q}', f'{o}/{q}') for q in ('meta.npz', 'fan.npz') if os.path.exists(f'{DATA}/pull/{a}/{q}')]; print(len(r), 'pictures, moved by up to', round(max(r)), 'm', flush=True)
