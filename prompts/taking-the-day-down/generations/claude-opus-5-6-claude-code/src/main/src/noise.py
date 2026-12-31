"""Noise used everywhere: smooth random hills at any size."""
import math
import numpy as np
from numba import njit, prange


@njit(cache=True)
def _h(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 16777215.0


@njit(parallel=True, cache=True)
def gnoise(x, y, seed):
    """Gradient noise, about -1..1, on arrays of positions already divided by the wavelength."""
    out = np.empty(x.shape, np.float32); xf = x.ravel(); yf = y.ravel(); o = out.ravel()
    for k in prange(xf.size):
        X = xf[k]; Y = yf[k]; ix = int(math.floor(X)); iy = int(math.floor(Y)); fx = X - ix; fy = Y - iy
        u = fx * fx * fx * (fx * (fx * 6 - 15) + 10); v = fy * fy * fy * (fy * (fy * 6 - 15) + 10); s = 0.
        for a in (0, 1):
            for b in (0, 1):
                t = 6.2831853 * _h(ix + a, iy + b, seed)
                g = math.cos(t) * (fx - a) + math.sin(t) * (fy - b)
                s += g * (u if a else 1 - u) * (v if b else 1 - v)
        o[k] = 1.5 * s
    return out


def fbm(x, y, wave, octaves=5, seed=0, gain=.5, ridged=False, turn=True):
    """Layers of noise. ridged: sharp crests, finer layers only where the coarse one is high."""
    s = np.zeros(x.shape, np.float32); a = 1.; tot = 0.; w = 1.
    for o in range(octaves):
        t = 2.4 * o if turn else 0.; c, q = math.cos(t), math.sin(t)
        n = gnoise(((x * c - y * q) / wave + 37.7 * o).astype(np.float32), ((x * q + y * c) / wave - 11.3 * o).astype(np.float32), seed + 101 * o)
        if ridged: n = (1 - np.abs(n) * 1.25); n = np.clip(n, 0, 1)**2 * w; w = np.clip(n * 1.6, 0, 1); n = 2 * n - 1 if o == 0 else n
        s += a * n; tot += a; a *= gain; wave *= .5
    return s / tot


