"""Makes land_far.npz: mountains carved by rivers (stream power law, implicit, Braun & Willett 2013).
Run with a Python that has numba:  /work/share/venv/bin/python land_erode.py"""
import os
import sys
import time

import numpy as np
from numba import njit, prange, set_num_threads

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from land_shape import HALF, RIVER, SIDE, along, fbm, step

set_num_threads(24)


@njit(cache=True, parallel=True)
def talus(H, fixed, T, dx, D, passes):
    """Loose slopes slide (limit T per cell), everything rounds a little (D)."""
    n0, n1 = H.shape
    for _ in range(passes):
        O = H.copy()
        for i in prange(1, n0 - 1):
            for j in range(1, n1 - 1):
                if fixed[i, j]:
                    continue
                c, move, lap = O[i, j], 0., 0.
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        if a == 0 and b == 0:
                            continue
                        w = .7071 if a and b else 1.
                        d = O[i + a, j + b] - c
                        lap += d * w * w
                        L = dx * (1.41421356 if a and b else 1.) * .5 * (T[i, j] + T[i + a, j + b])
                        if d > L:
                            move += (d - L) * w
                        elif d < -L:
                            move += (d + L) * w
                H[i, j] = c + .12 * move + D * lap / 6.
    return H


@njit(cache=True)
def erode(h, U, fixed, dx, dt, K, m, n_it, T, D, passes, seed):
    np.random.seed(seed)
    n0, n1 = h.shape
    N = n0 * n1
    H = h.copy().ravel()
    u, fx = U.ravel(), fixed.ravel()
    rec, dist = np.empty(N, np.int64), np.empty(N)
    cnt, off, stack, A = np.empty(N + 1, np.int64), np.empty(N, np.int64), np.empty(N, np.int64), np.empty(N)
    nb = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    for it in range(n_it):
        for p in range(N):
            if not fx[p]:
                H[p] += u[p] * dt
        for i in range(n0):
            for j in range(n1):
                p = i * n1 + j
                rec[p], dist[p] = p, dx
                if fx[p]:
                    continue
                best, low = 0., 1e9
                for a, b in nb:
                    i2, j2 = i + a, j + b
                    if 0 <= i2 < n0 and 0 <= j2 < n1:
                        q = i2 * n1 + j2
                        L = dx * (1.41421356 if a and b else 1.)
                        s = (H[p] - H[q]) / L * (.75 + .5 * np.random.random())
                        low = min(low, H[q])
                        if s > best:
                            best, rec[p], dist[p] = s, q, L
                if best == 0.:                      # a hollow fills up
                    H[p] = low + .02
        # order: receivers before donors
        cnt[:] = 0
        for p in range(N):
            if rec[p] != p:
                cnt[rec[p] + 1] += 1
        for p in range(N):
            cnt[p + 1] += cnt[p]
        fill = cnt[:-1].copy()
        for p in range(N):
            if rec[p] != p:
                off[fill[rec[p]]] = p
                fill[rec[p]] += 1
        k = 0
        for p in range(N):
            if rec[p] == p:
                stack[k] = p
                k += 1
        t = 0
        while t < k:
            p = stack[t]
            t += 1
            for c in range(cnt[p], cnt[p + 1]):
                stack[k] = off[c]
                k += 1
        A[:] = dx * dx
        for t in range(N - 1, -1, -1):
            p = stack[t]
            if rec[p] != p:
                A[rec[p]] += A[p]
        for t in range(N):
            p = stack[t]
            q = rec[p]
            if q != p and not fx[p]:
                F = K * dt * A[p] ** m / dist[p]
                H[p] = (H[p] + F * H[q]) / (1 + F)
        G = talus(H.reshape(n0, n1).copy(), fixed, T, dx, D, passes)
        H = G.ravel()
    return H.reshape(n0, n1), A.reshape(n0, n1)


def zoom(a, n):
    m = a.shape[0]
    t = np.linspace(0, m - 1.0001, n)
    i, f = t.astype(int), (t % 1)
    b = a[i] * (1 - f)[:, None] + a[i + 1] * f[:, None]
    return b[:, i] * (1 - f)[None] + b[:, i + 1] * f[None]


def field(n):
    c = np.linspace(-HALF, HALF, n)
    X, Y = np.meshgrid(c, c, indexing='ij')
    wx, wy = 160 * fbm(X / 900, Y / 900, 61, 3), 160 * fbm(X / 900, Y / 900, 71, 3)
    d1, z1, w1 = along(X + wx * step(np.hypot(X, Y), 500, 1500), Y + wy * step(np.hypot(X, Y), 500, 1500), RIVER)
    d2, z2, w2 = along(X + wx, Y + wy * .5, SIDE)
    e1, e2 = np.maximum(d1 - w1, 0), np.maximum(d2 - w2, 0)
    floor = np.where(z1 + .10 * e1 < z2 + .10 * e2, z1, z2)
    e = np.minimum(e1, e2)
    fixed = e <= 0
    # how high the land wants to be: low towards the sun, higher layers behind
    az = np.degrees(np.arctan2(Y, X)) % 360
    r = np.hypot(X, Y)
    side = np.interp(az, [0, 40, 75, 95, 120, 150, 180, 200, 222, 240, 270, 310, 360], [1.1, 1.15, 1.2, 1.0, 1.05, 1.0, .75, .50, .42, .55, .9, 1.1, 1.1])
    big = np.interp(r, [0, 900, 2500, 4500, 7000, 9000], [.75, .95, 1.05, 1.3, 1.7, 1.8])
    U = side * big * (1 + .75 * fbm(X / 2300, Y / 2300, 81, 3) + .35 * fbm(X / 1200, Y / 1200, 83, 2, .5, True)) * step(e, 0, 500)
    return X, Y, floor, e, fixed, U


if __name__ == '__main__':
    t0 = time.time()
    H = None
    for n, its in ((256, 400), (512, 200), (1024, 90), (2048, 16))[:int(os.environ.get('LEV', 4))]:
        X, Y, floor, e, fixed, U = field(n)
        dx = 2 * HALF / (n - 1)
        if H is None:
            H = floor + .12 * e + 60 * fbm(X / 1500, Y / 1500, 91, 5)
        else:
            H = zoom(H, n) + dx * .25 * fbm(X / dx / 14, Y / dx / 14, 95, 2, .5) * step(e, 0, 200)
        H = np.where(fixed, floor, H)
        T = .52 + .30 * fbm(X / 1100, Y / 1100, 97, 4)               # soft old hills, steeper far away
        T = np.clip(T + .35 * step(np.hypot(X, Y), 5000, 8000), .34, 1.1)
        kap = float(os.environ.get('KAP', 150.)) / dx ** 2            # rounding, square metres per step
        ps = max(2, int(np.ceil(kap / .11)))
        H, A = erode(H, U * float(os.environ.get('UP', .19)), fixed, dx, 2.5, 5.0e-3, .45, its, T, kap / ps, ps, n)
        print(n, round(time.time() - t0, 1), 's  max', H.max().round(), flush=True)
    # bend everything a little: rivers on a grid like to run straight
    q = step(e, 0, 700)
    a, b = X + q * (210 * fbm(X / 1000, Y / 1000, 111, 3) + 60 * fbm(X / 260, Y / 260, 113, 2)), Y + q * (210 * fbm(X / 1000, Y / 1000, 121, 3) + 60 * fbm(X / 260, Y / 260, 123, 2))
    u, v = np.clip((a + HALF) / dx, 0, n - 1.01), np.clip((b + HALF) / dx, 0, n - 1.01)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    H, A = [(G[i, j] * (1 - u) + G[i + 1, j] * u) * (1 - v) + (G[i, j + 1] * (1 - u) + G[i + 1, j + 1] * u) * v for G in (H, A)]
    # soft valley floor sides and a little rock structure
    H = H + step(e, 0, 300) * np.clip(H - floor, 0, 400) / 400 * 9 * fbm(X / 190, Y / 190, 101, 4)
    np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'land_far.npz'), z=H.astype('f4'), a=np.log10(A).astype('f2'), e=e.astype('f4'))
    # a quick look: elevation angle seen from the village, and a hill-shaded map
    from PIL import Image
    gx, gy = np.gradient(H, dx)
    from land_shape import SUN
    s = (-gx * SUN[0] - gy * SUN[1] + SUN[2]) / np.sqrt(1 + gx ** 2 + gy ** 2)
    im = np.clip(s, 0, 1) ** .5
    Image.fromarray((np.flipud(im.T) * 255).astype('u1')).resize((1024, 1024)).save(sys.argv[1] if len(sys.argv) > 1 else 'far.png')
    r, az = np.hypot(X, Y), np.degrees(np.arctan2(Y, X)) % 360
    el = np.degrees(np.arctan2(H - 22, r))
    print('skyline (az: degrees):', {a: round(float(el[(np.abs(az - a) < 1.5) & (r > 700)].max()), 1) for a in range(0, 360, 15)})
