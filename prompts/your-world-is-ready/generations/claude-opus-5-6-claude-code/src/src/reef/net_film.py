"""The net of light for every picture of the film: the same waves as water_build.py, half as many points, compiled and in single numbers (about 1 s a picture).
./W -m 3 -t 4 -p src/reef/net_film.py 15.6 18.9 -> cache/reef/film/net_#####.png (2048), shaft_#####.png (512), number = second * 60. Skips what is there"""
import os
import sys
import time

import numpy as np

from lib import CACHE, J, nb

import scipy.fft as sf

from water_build import GAIN, TILE

DEPTH, N, M = 2.3, 4096, 2048
WORK = max(1, int(os.environ.get("OMP_NUM_THREADS", "4")))


SLOW = (.5, 15.9, 16.5)


def clock(t):
    """the second of the waves that is shown at second t of the film. From 16.5 s on it is the same. Before 15.9 s the water runs half as fast, between them it gathers way softly.
    With the real clock the strongest focus of the whole stretch (4.7 times the mean, twice as much as any other) ran over the pearl at 15.67 s, a flash right before the click;
    now it passes at 15.14 s, when only the screen is in the picture (tried on paper: local/clock.py, light on the pearl against drawn pictures: correlation .97)"""
    c, a, b = SLOW
    if t >= b:
        return t
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    done = (b - a) * (c * x + (1 - c) * (x**3 - x**4 / 2))                 # integral of the speed from a on
    return b - (b - a) * (1 + c) / 2 + done - c * max(a - t, 0.0)


def spectrum(seed=3):
    """(kx, ky, k, height with phase) of the 200 waves of water_build.waves"""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(200):
        lam = np.exp(rng.uniform(np.log(.15), np.log(2.6)))
        a = np.radians(rng.normal(35, 42))
        kx, ky = np.round(TILE / lam * np.cos(a)), np.round(TILE / lam * np.sin(a))
        k = 2 * np.pi * np.hypot(kx, ky) / TILE
        if k == 0:
            continue
        amp = .0052 * (2 * np.pi / k)**1.25 * rng.uniform(.4, 1.3)
        out.append((int(kx), int(ky), k, amp * np.exp(1j * rng.uniform(0, 6.283))))
    return out


@nb.njit(parallel=True, **J)
def splat(sx, sy, r, n, m, bands):
    """photons of a grid n x n, moved by the slopes (given on n/8 points, cubic between), gathered on m x m. Every band has its own sheet"""
    q = sx.shape[0]; f = n // q
    W = np.empty((f, 4))
    for i in range(f):
        u = i / f
        W[i, 0] = ((-.5*u + 1)*u - .5)*u; W[i, 1] = (1.5*u - 2.5)*u*u + 1; W[i, 2] = ((-1.5*u + 2)*u + .5)*u; W[i, 3] = (.5*u - .5)*u*u
    s = m / n
    img = np.zeros((bands, m, m), np.float32)
    for b in nb.prange(bands):
        for i in range(n * b // bands, n * (b + 1) // bands):
            a = i // f; wa = W[i - a * f]
            rx = np.zeros(q, np.float32); ry = np.zeros(q, np.float32)
            for e in range(4):
                p = (a - 1 + e) % q
                for j in range(q):
                    rx[j] += wa[e] * sx[p, j]; ry[j] += wa[e] * sy[p, j]
            for j in range(n):
                c = j // f; w = W[j - c * f]
                c0, c1, c2, c3 = (c - 1) % q, c, (c + 1) % q, (c + 2) % q
                x = (i + .5) * s - .5 + r * (w[0]*rx[c0] + w[1]*rx[c1] + w[2]*rx[c2] + w[3]*rx[c3])
                y = (j + .5) * s - .5 + r * (w[0]*ry[c0] + w[1]*ry[c1] + w[2]*ry[c2] + w[3]*ry[c3])
                fx, fy = np.floor(x), np.floor(y)
                u, v = x - fx, y - fy
                g, h = int(fx) % m, int(fy) % m
                g1, h1 = (g + 1) % m, (h + 1) % m
                img[b, g, h] += (1-u)*(1-v); img[b, g1, h] += u*(1-v); img[b, g, h1] += (1-u)*v; img[b, g1, h1] += u*v
    out = np.zeros((m, m), np.float32)
    for i in nb.prange(m):
        for b in range(bands):
            for j in range(m):
                out[i, j] += img[b, i, j]
    return out * np.float32(s * s)


def net(t, S=None):
    S = S or spectrum()
    q = N // 8
    A = np.zeros((q, q), complex)
    for kx, ky, k, a in S:
        A[kx % q, ky % q] += a * np.exp(-1j * np.sqrt(9.81 * k) * t) * q * q
    f = np.fft.fftfreq(q, TILE / q) * 2 * np.pi
    sx, sy = np.real(sf.ifft2(1j * f[:, None] * A, workers=WORK)), np.real(sf.ifft2(1j * f[None] * A, workers=WORK))
    img = splat(sx.astype(np.float32), sy.astype(np.float32), -DEPTH * .25 * M / TILE, N, M, WORK)
    f = (np.fft.fftfreq(M, TILE / M) * 2 * np.pi).astype(np.float32); h = f[:M // 2 + 1]
    F = sf.rfft2(img, workers=WORK)
    k2 = f[:, None]**2 + h[None]**2
    g = lambda s: np.exp(-k2 * s * s / 2)
    return sf.irfft2(F * (.72 * g(.0050) + .28 * g(.020)), s=(M, M), workers=WORK), sf.irfft2(F * (.6 * g(.07) + .4 * g(.22)), s=(M, M), workers=WORK)


if __name__ == "__main__":
    from PIL import Image
    os.makedirs(f"{CACHE}/film", exist_ok=True)
    a, b = round(float(sys.argv[1]) * 60), round(float(sys.argv[2]) * 60)
    part = [int(x) for x in sys.argv[3].split("/")] if len(sys.argv) > 3 else [1, 1]
    S, t0, done = spectrum(), time.time(), 0
    for n in range(a, b + 1):
        if n % part[1] != part[0] - 1 or os.path.exists(f"{CACHE}/film/shaft_{n:05d}.png"):
            continue
        im, sh = net(clock(n / 60), S)
        for name, q in (("net", im.T[::-1] / GAIN), ("shaft", (sh.reshape(512, 4, 512, 4).mean((1, 3)).T[::-1] - .3) / 1.7)):
            p = f"{CACHE}/film/{name}_{n:05d}.png"
            Image.fromarray(np.clip(q * 65535, 0, 65535).astype(np.uint16)).save(p + ".part", format="PNG", compress_level=1)
            os.replace(p + ".part", p)
        done += 1
        if done % 20 == 1:
            print(f"net {n} mean {im.mean():.3f} most {im.max():.1f}, {done} in {time.time() - t0:.0f} s", flush=True)
    print(f"NET {done} pictures in {time.time() - t0:.0f} s", flush=True)
