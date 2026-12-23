"""The smooth cheek from person/out/cheek.npz (z and colour on a .5 mm grid), as a surface without corners. numpy only: runs in Blender too."""
import numpy as np
_got = {}


def _blur(a, s):
    k = np.exp(-np.arange(-3 * s, 3 * s + 1) ** 2 / (2 * s * s)); k /= k.sum(); n = 3 * s
    for ax in (0, 1):
        b = np.moveaxis(a, ax, 0); p = np.concatenate([2 * b[:1] - b[n:0:-1], b, 2 * b[-1:] - b[-2:-n - 2:-1]]); a = np.moveaxis(sum(w * p[i:i + len(b)] for i, w in enumerate(k)), 0, ax)
    return a


def _data(f):
    if f not in _got:
        P = np.load(f); z = _blur(P["z"].astype(float), 3); c = _blur(P["albedo"].astype(float), 6); _got[f] = (float(P["x"][0]), float(P["x"][1] - P["x"][0]), z, c); n = len(P["x"]) // 2; print("cheek: z at the target", z[n, n], "colour", c[n, n])
    return _got[f]


def _spline(a, u, v):
    """Cubic B-spline at column u, row v."""
    n, m = a.shape[:2]; i = np.clip(np.floor(v).astype(int), 0, n - 1); j = np.clip(np.floor(u).astype(int), 0, m - 1); fv, fu = v - i, u - j; W = lambda f: ((1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6); wv, wu = W(fv), W(fu); o = 0
    for p in range(4):
        r = 0; ii = np.clip(i + p - 1, 0, n - 1)
        for q in range(4):
            t = a[ii, np.clip(j + q - 1, 0, m - 1)]; r = r + t * (wu[q][..., None] if a.ndim == 3 else wu[q])
        o = o + r * (wv[p][..., None] if a.ndim == 3 else wv[p])
    return o


def surface(f, x, y):
    x0, h, z, _ = _data(f); lim = -x0 - h; x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); at = lambda x, y: _spline(z, (np.clip(x, -lim, lim) - x0) / h, (np.clip(y, -lim, lim) - x0) / h); return at(x, y) + .35 - at(np.zeros(1), np.zeros(1))[0]


def colour_map(f, x, y):
    x0, h, _, c = _data(f); lim = -x0 - h; return _spline(c, (np.clip(x, -lim, lim) - x0) / h, (np.clip(y, -lim, lim) - x0) / h)


def colour(f):
    return colour_map(f, np.zeros(1), np.zeros(1))[0]
