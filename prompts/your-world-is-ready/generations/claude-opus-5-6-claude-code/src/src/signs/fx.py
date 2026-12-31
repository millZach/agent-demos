"""Soft noise and blur in plain numpy: works in Blender and outside."""
import numpy as np


def ss(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def _cub(n, m, o=0.0, step=None):
    """for n points spread over a row of m knots: numbers of the four neighbours and their weights (Catmull-Rom)"""
    u = np.arange(n) * step + 1 + o if step else (np.arange(n) + .5) * m / n - .5
    i = np.floor(u).astype(int)
    f = (u - i).astype(np.float32)
    w = np.stack([-.5 * f + f * f - .5 * f ** 3, 1 - 2.5 * f * f + 1.5 * f ** 3, .5 * f + 2 * f * f - 1.5 * f ** 3, -.5 * f * f + .5 * f ** 3])
    return np.clip(np.stack([i - 1, i, i + 1, i + 2]), 0, m - 1), w


def resize(g, H, W, oy=0.0, ox=0.0, sy=None, sx=None):
    i, w = _cub(H, g.shape[0], oy, sy)
    t = sum(w[k][:, None] * g[i[k]] for k in range(4))
    i, w = _cub(W, g.shape[1], ox, sx)
    return sum(w[k][None] * t[:, i[k]] for k in range(4)).astype(np.float32)


def fbm(H, W, scale, octaves=6, gain=.5, seed=0, stretch=(1, 1)):
    """cloudy noise 0..1. scale: size of the largest lumps in points; stretch: (down, across)"""
    r = np.random.default_rng(seed)
    o = np.zeros((H, W), np.float32)
    a, t = 1.0, 0.0
    for k in range(octaves):
        sy, sx = scale * stretch[0] / 2 ** k, scale * stretch[1] / 2 ** k
        if min(sy, sx) < 1:
            break
        g = r.random((int(H / sy) + 5, int(W / sx) + 5)).astype(np.float32)
        oy, ox = r.random(2)
        o += a * resize(g, H, W, oy, ox, 1 / sy, 1 / sx)
        t += a
        a *= gain
    o /= max(t, 1e-6)
    return np.clip((o - .5) * 1.6 + .5, 0, 1)


def blur(a, r):
    """soft round blur, r = sigma in points; edges are held"""
    if r <= 0:
        return a
    one = a.ndim == 2
    a = a[..., None] if one else a
    p = int(min(3 * r + 2, min(a.shape[:2]) - 1))
    k = 1
    while r / k > 6:                                                         # large ones on a smaller picture
        k *= 2
    q = np.pad(a, ((p, p + (-(a.shape[0] + 2 * p)) % k), (p, p + (-(a.shape[1] + 2 * p)) % k), (0, 0)), "edge")
    if k > 1:
        q = q.reshape(q.shape[0] // k, k, q.shape[1] // k, k, -1).mean((1, 3))
    s = r / k
    n = int(3 * s + 1)
    g = np.exp(-.5 * (np.arange(-n, n + 1) / s) ** 2)
    g = (g / g.sum()).astype(np.float32)
    q = q.astype(np.float32)
    for ax in (0, 1):
        z = np.pad(q, [(n, n) if i == ax else (0, 0) for i in range(3)], "edge")
        o = np.zeros_like(q)
        for i, w in enumerate(g):
            sl = [slice(None)] * 3
            sl[ax] = slice(i, i + q.shape[ax])
            o += w * z[tuple(sl)]
        q = o
    if k > 1:
        q = np.stack([resize(q[..., i], q.shape[0] * k, q.shape[1] * k) for i in range(q.shape[2])], -1)
    q = q[p:p + a.shape[0], p:p + a.shape[1]]
    return q[..., 0] if one else q
