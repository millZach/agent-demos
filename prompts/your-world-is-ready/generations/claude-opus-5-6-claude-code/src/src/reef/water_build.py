"""Waves over the reef and the net of light they throw. ./W -m 4 -t 4 -p src/reef/water_build.py 16.7 18.2 -> cache/reef/net_<frame>.png shaft_<frame>.png
Photons fall through a periodic wave surface; where they gather, the net is bright. Mean of the picture is 1 (= 1/GAIN)."""
import sys

import numpy as np

from lib import CACHE, J, nb

TILE = 9.0
GAIN = 12.0


@nb.njit(parallel=False, **J)
def splat(img, dx, dy, n, m, k):
    for i in range(n):
        for j in range(n):
            x = (i * m / n + dx[i, j]) % m
            y = (j * m / n + dy[i, j]) % m
            a, b = int(x), int(y)
            u, v = x - a, y - b
            a %= m; b %= m
            c, d = (a + 1) % m, (b + 1) % m
            img[a, b] += (1-u)*(1-v)*k; img[c, b] += u*(1-v)*k; img[a, d] += (1-u)*v*k; img[c, d] += u*v*k


def waves(t, n, seed=3):
    """slopes of the surface on n x n points"""
    rng = np.random.default_rng(seed)
    S = np.zeros((n, n), complex)                 # spectrum of the height
    for _ in range(200):
        lam = np.exp(rng.uniform(np.log(.15), np.log(2.6)))
        a = np.radians(rng.normal(35, 42))
        kx, ky = np.round(TILE / lam * np.cos(a)), np.round(TILE / lam * np.sin(a))
        k = 2 * np.pi * np.hypot(kx, ky) / TILE
        if k == 0:
            continue
        amp = .0052 * (2 * np.pi / k)**1.25 * rng.uniform(.4, 1.3)
        S[int(kx) % n, int(ky) % n] += amp * np.exp(1j * (rng.uniform(0, 6.283) - np.sqrt(9.81 * k) * t)) * n * n
    f = np.fft.fftfreq(n, TILE / n) * 2 * np.pi
    return np.real(np.fft.ifft2(1j * f[:, None] * S)), np.real(np.fft.ifft2(1j * f[None] * S))


def net(t, m=4096, depth=2.3):
    n = m
    sx, sy = waves(t, n)
    dx, dy = -sx * depth * .25 * m / TILE, -sy * depth * .25 * m / TILE
    img = np.zeros((m, m))
    for a in (0, .5):
        for b in (0, .5):
            if a or b:
                f = np.fft.fftfreq(n)
                sh = lambda q: np.real(np.fft.ifft2(np.fft.fft2(q) * np.exp(2j * np.pi * (f[:, None] * a + f[None] * b))))
                splat(img, sh(dx) + a, sh(dy) + b, n, m, .25)
            else:
                splat(img, dx, dy, n, m, .25)
    f = np.fft.fftfreq(m, TILE / m) * 2 * np.pi
    g = lambda s: np.exp(-(f[:, None]**2 + f[None]**2) * s * s / 2)
    q = np.fft.fft2(img)
    return np.real(np.fft.ifft2(q * (.72 * g(.0050) + .28 * g(.020)))), np.real(np.fft.ifft2(q * (.6 * g(.07) + .4 * g(.22))))


if __name__ == "__main__":
    from PIL import Image
    for a in sys.argv[1:]:
        t = float(a)
        im, sh = net(t)
        fr = int(round(t * 60))
        print(t, "mean", im.mean(), "p1 p50 p99 max", np.percentile(im, (1, 50, 99)), im.max(), flush=True)
        Image.fromarray(np.clip(im.T[::-1] / GAIN * 65535, 0, 65535).astype(np.uint16)).save(f"{CACHE}/net_{fr:05d}.png")
        s = sh.reshape(512, 8, 512, 8).mean((1, 3))
        print("   shafts", s.min(), s.max())
        Image.fromarray(np.clip((s.T[::-1] - .3) / 1.7 * 65535, 0, 65535).astype(np.uint16)).save(f"{CACHE}/shaft_{fr:05d}.png")
