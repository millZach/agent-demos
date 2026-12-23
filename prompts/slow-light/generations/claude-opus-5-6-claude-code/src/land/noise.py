"""Fast noise and erosion on arrays (numba)."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "10")
import math
import numpy as np
from numba import njit, prange
@njit(inline="always")
def h2(i, j, s):
    n = (i * 374761393 + j * 668265263 + s * 1274126177) & 0xFFFFFFFF; n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF; return (n ^ (n >> 16)) & 0xFFFFFFFF
@njit(inline="always")
def g2(i, j, s, x, y):
    a = h2(i, j, s) * 1.4629180792671596e-09; return math.cos(a) * x + math.sin(a) * y
@njit(inline="always")
def fade(t): return t * t * t * (t * (t * 6 - 15) + 10)
@njit(inline="always")
def p2(x, y, s):
    i, j = math.floor(x), math.floor(y); u, v = x - i, y - j; i, j = int(i), int(j); a, b = fade(u), fade(v)
    n0 = g2(i, j, s, u, v) * (1 - a) + g2(i + 1, j, s, u - 1, v) * a; n1 = g2(i, j + 1, s, u, v - 1) * (1 - a) + g2(i + 1, j + 1, s, u - 1, v - 1) * a
    return (n0 * (1 - b) + n1 * b) * 1.5
@njit(inline="always")
def g3(i, j, k, s, x, y, z):
    n = h2(i, h2(j, k, s + 7) & 0xFFFF, s); t = (n & 0xFFFF) / 65536.0 * 2 - 1; a = (n >> 16) / 65536.0 * 6.283185307; r = math.sqrt(1 - t * t); return r * math.cos(a) * x + r * math.sin(a) * y + t * z
@njit(inline="always")
def p3(x, y, z, s):
    i, j, k = math.floor(x), math.floor(y), math.floor(z); u, v, w = x - i, y - j, z - k; i, j, k = int(i), int(j), int(k); a, b, c = fade(u), fade(v), fade(w); r = 0.0
    for dk in (0, 1):
        n0 = g3(i, j, k + dk, s, u, v, w - dk) * (1 - a) + g3(i + 1, j, k + dk, s, u - 1, v, w - dk) * a; n1 = g3(i, j + 1, k + dk, s, u, v - 1, w - dk) * (1 - a) + g3(i + 1, j + 1, k + dk, s, u - 1, v - 1, w - dk) * a
        r += (n0 * (1 - b) + n1 * b) * (c if dk else 1 - c)
    return r * 1.6
@njit(parallel=True, cache=True)
def _fbm2(X, Y, L, octaves=5, seed=0, gain=0.5, lac=2.03, ridged=False):
    """Noise of base wavelength L. Plain: about -1..1. Ridged: 0..1 with sharp crests."""
    x, y = X.ravel(), Y.ravel(); o = np.empty(x.size, np.float32)
    for q in prange(x.size):
        f, a, t, n = 1.0 / L, 1.0, 0.0, 0.0; w = 1.0
        for k in range(octaves):
            ca, sa = math.cos(.7 + 1.9 * k), math.sin(.7 + 1.9 * k); v = p2((x[q] * ca - y[q] * sa) * f + 17.3 * k, (x[q] * sa + y[q] * ca) * f - 9.1 * k, seed + k)
            if ridged: v = 1 - abs(v); v = v * v * w; w = min(1.0, max(0.0, v * 1.8))
            t += v * a; n += a; f *= lac; a *= gain
        o[q] = t / n
    return o.reshape(X.shape)
@njit(parallel=True, cache=True)
def fbm3(P, L, octaves=4, seed=0, gain=0.5, sz=1.0):
    """P (n,3). sz below 1 stretches the pattern upwards."""
    o = np.empty(len(P), np.float32)
    for q in prange(len(P)):
        f, a, t, n = 1.0 / L, 1.0, 0.0, 0.0
        for k in range(octaves): t += p3(P[q, 0] * f + 3.7 * k, P[q, 1] * f, P[q, 2] * f * sz, seed + k) * a; n += a; f *= 2.03; a *= gain
        o[q] = t / n
    return o
@njit(parallel=True, cache=True)
def _worley2(X, Y, L, seed=0, jitter=0.9):
    """Distance to nearest and second-nearest point, in cells of size L, and a random number per cell."""
    x, y = X.ravel(), Y.ravel(); o = np.empty((x.size, 3), np.float32)
    for q in prange(x.size):
        px, py = x[q] / L, y[q] / L; ci, cj = int(math.floor(px)), int(math.floor(py)); a = b = 9.0; idn = 0.0
        for i in range(ci - 1, ci + 2):
            for j in range(cj - 1, cj + 2):
                n = h2(i, j, seed); dx, dy = i + .5 + ((n & 0xFFFF) / 65536.0 - .5) * jitter - px, j + .5 + ((n >> 16) / 65536.0 - .5) * jitter - py; d = math.sqrt(dx * dx + dy * dy)
                if d < a: b = a; a = d; idn = (h2(i, j, seed + 5) & 0xFFFF) / 65536.0
                elif d < b: b = d
        o[q, 0], o[q, 1], o[q, 2] = a * L, b * L, idn
    return o.reshape(X.shape + (3,))
@njit(parallel=True, cache=True)
def _blocks2(X, Y, L, seed=0, jitter=0.9, turn=0.4, sx=1.0):
    """Jointed rock: the middle of the block each point belongs to (x, y), a random number per block, and the distance to its nearest crack."""
    x, y = X.ravel(), Y.ravel(); o = np.empty((x.size, 4), np.float32); c, s = math.cos(turn), math.sin(turn)
    for q in prange(x.size):
        px, py = (x[q] * c + y[q] * s) / L * sx, (-x[q] * s + y[q] * c) / L; ci, cj = int(math.floor(px)), int(math.floor(py)); a = b = 9.0; idn = 0.0; mx = my = nx = ny = 0.0
        for i in range(ci - 1, ci + 2):
            for j in range(cj - 1, cj + 2):
                n = h2(i, j, seed); u, v = i + .5 + ((n & 0xFFFF) / 65536.0 - .5) * jitter, j + .5 + ((n >> 16) / 65536.0 - .5) * jitter; d = (u - px) ** 2 + (v - py) ** 2
                if d < a: b = a; nx, ny = mx, my; a = d; mx, my = u, v; idn = (h2(i, j, seed + 5) & 0xFFFF) / 65536.0
                elif d < b: b = d; nx, ny = u, v
        e = math.sqrt((nx - mx) ** 2 + (ny - my) ** 2) + 1e-6; crack = (b - a) / (2 * e) * L; mx *= L / sx; my *= L
        o[q, 0], o[q, 1], o[q, 2], o[q, 3] = mx * c - my * s, mx * s + my * c, idn, crack
    return o.reshape(X.shape + (4,))
@njit(cache=True)
def _flood_order(z, dx, seed):
    """Fill pits and return, for each cell, where its water goes, and the cells from the outlets upwards."""
    H, W = z.shape; n = H * W; f = z.copy().ravel(); rec = np.arange(n); done = np.zeros(n, np.bool_); order = np.empty(n, np.int64); heap = np.empty(n + 5, np.int64); m = 0; c = 0
    def_push = 0
    for j in range(H):
        for i in range(W):
            if j == 0 or i == 0 or i == W - 1 or j == H - 1 or seed[j * W + i]:
                k = j * W + i; done[k] = True; heap[m] = k; q = m; m += 1
                while q > 0 and f[heap[(q - 1) // 2]] > f[heap[q]]: heap[(q - 1) // 2], heap[q] = heap[q], heap[(q - 1) // 2]; q = (q - 1) // 2
    while m > 0:
        k = heap[0]; m -= 1; heap[0] = heap[m]; q = 0
        while True:
            l = 2 * q + 1
            if l >= m: break
            if l + 1 < m and f[heap[l + 1]] < f[heap[l]]: l += 1
            if f[heap[l]] >= f[heap[q]]: break
            heap[l], heap[q] = heap[q], heap[l]; q = l
        order[c] = k; c += 1; j, i = k // W, k % W
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                jj, ii = j + dj, i + di
                if (dj or di) and 0 <= jj < H and 0 <= ii < W:
                    kk = jj * W + ii
                    if not done[kk]:
                        done[kk] = True; rec[kk] = k
                        if f[kk] <= f[k]: f[kk] = f[k] + 1e-4 * dx
                        heap[m] = kk; q = m; m += 1
                        while q > 0 and f[heap[(q - 1) // 2]] > f[heap[q]]: heap[(q - 1) // 2], heap[q] = heap[q], heap[(q - 1) // 2]; q = (q - 1) // 2
    return f, rec, order
@njit(cache=True)
def _cut(f, rec, order, dx, W, K, m, fixed, A0):
    n = f.size; A = np.full(n, dx * dx)
    for q in range(n - 1, -1, -1):
        k = order[q]
        if rec[k] != k: A[rec[k]] += A[k]
    for q in range(n):
        k = order[q]; r = rec[k]
        if r == k or fixed[k]: continue
        d = dx * (1.41421356 if (abs(k - r) != 1 and abs(k - r) != W) else 1.0); F = K[k] * max(0.0, A[k] ** m - A0 ** m) / d; f[k] = (f[k] + F * f[r]) / (1 + F)
    return A
@njit(parallel=True, cache=True)
def _slump(z, dx, lim, rate):
    """Loose material slides until no slope is steeper than lim (rise over run, per cell)."""
    H, W = z.shape; o = z.copy()
    for j in prange(1, H - 1):
        for i in range(1, W - 1):
            t = 0.0
            for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                s = (z[j + dj, i + di] - z[j, i]) / dx; L = max(lim[j, i], lim[j + dj, i + di])
                if s > L: t += (s - L) * dx
                elif s < -L: t += (s + L) * dx
            o[j, i] = z[j, i] + rate * t
    return o
def erode(z, dx, steps=30, K=2e-3, m=0.45, hard=None, talus=0.75, fixed=None, slump=3, A0=0.0):
    """Rivers cut down, loose slopes slide. Cells marked fixed are where water leaves (the basin floor). Hollows are only filled to find
    the way the water goes, the land itself is never raised, so no flat false lakes appear."""
    z = z.astype(np.float64).copy(); H, W = z.shape; hard = np.ones_like(z) if hard is None else hard; fixed = np.zeros(z.size, np.bool_) if fixed is None else fixed.ravel(); lim = np.full_like(z, talus) if np.isscalar(talus) else talus
    for s in range(steps):
        f, rec, order = _flood_order(z, dx, fixed); A = _cut(f, rec, order, dx, W, (K * hard).ravel(), m, fixed, A0); z = np.minimum(z, f.reshape(H, W))
        for _ in range(slump): z = _slump(z, dx, lim, .2)
    return z, A.reshape(H, W)
def _same(X, Y): return np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))      # the fast code reads both lists side by side, so they must match
def fbm2(X, Y, L, octaves=5, seed=0, gain=0.5, lac=2.03, ridged=False): X, Y = _same(X, Y); return _fbm2(X, Y, float(L), octaves, seed, gain, lac, ridged)
def worley2(X, Y, L, seed=0, jitter=0.9): X, Y = _same(X, Y); return _worley2(X, Y, float(L), seed, jitter)
def blocks2(X, Y, L, seed=0, jitter=0.9, turn=0.4, sx=1.0): X, Y = _same(X, Y); return _blocks2(X, Y, float(L), seed, jitter, turn, sx)
