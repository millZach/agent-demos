"""Creases of worn cotton, computed: a thin sheet squeezed a little in its own plane until it buckles (Foppl-von Karman equations on a seamless square).
wrinkle.py <out.npy> [seed] [mm wavelength] [squeeze %] [mm effective thickness] [steps]      height in metres, N x N, seamless, tile L = 0.32 m
"""
import sys, time, numpy as np
out = sys.argv[1]; g = lambda i, d: float(sys.argv[i]) if len(sys.argv) > i else d
seed, lam, eps, th, steps = int(g(2, 1)), g(3, 24) * 1e-3, g(4, 1.0) * 1e-2, g(5, .30) * 1e-3, int(g(6, 1500))
N, L, nu = 512, .32, .3; F = np.float32
Y = 1.0; B = Y * th ** 2 / (12 * (1 - nu ** 2)); K = B * (2 * np.pi / lam) ** 4
kx = (2 * np.pi * np.fft.rfftfreq(N, L / N)).astype(F)[None, :]; ky = (2 * np.pi * np.fft.fftfreq(N, L / N)).astype(F)[:, None]; k2 = kx * kx + ky * ky; ik4 = 1 / np.where(k2 > 0, k2 * k2, 1); ik4[0, 0] = 0
cut = (np.abs(kx) < kx.max() * .66) & (np.abs(ky) < kx.max() * .66); f, b = np.fft.rfft2, lambda a: np.fft.irfft2(a, (N, N)).astype(F)
r = np.random.RandomState(seed)


def field(scale, s):      # smooth seamless noise, mean 0, spread 1
    q = f(np.random.RandomState(s).normal(0, 1, (N, N))) * np.exp(-k2 * scale ** 2 / 2); q[0, 0] = 0; q = b(q); return q / q.std()


# how much more cloth there is than room for it: differs from place to place and by direction
sq = np.clip(.62 + 1.0 * field(.020, seed + 10), 0, 3.2); an = .75 * field(.026, seed + 11); sh = .5 * field(.026, seed + 12)
exx, eyy, exy = eps * sq * (1 + an), eps * sq * (1 - an), eps * sh
src = -(-(ky * ky)) * f(exx) - (-(kx * kx)) * f(eyy) + 0; src = (ky * ky) * f(exx) + (kx * kx) * f(eyy) - 2 * kx * ky * f(exy)          # -(d2y exx + d2x eyy - 2 dxy exy) in wave space
h = f(field(.005, seed) * 6e-5 + field(.012, seed + 5) * 2e-4); A = .10; dt = 1.2e-4; t0 = time.time()
for n in range(steps):
    hx, hy, hxx, hyy, hxy = b(1j * kx * h), b(1j * ky * h), b(-kx * kx * h), b(-ky * ky * h), b(-kx * ky * h)
    chi = Y * ik4 * (-f(hxx * hyy - hxy * hxy) + src) * cut
    Exx, Eyy, Exy = (hx * hx).mean() / 2 - exx.mean(), (hy * hy).mean() / 2 - eyy.mean(), (hx * hy).mean() / 2 - exy.mean()
    sxx = b(-ky * ky * chi) + Y / (1 - nu ** 2) * (Exx + nu * Eyy); syy = b(-kx * kx * chi) + Y / (1 - nu ** 2) * (Eyy + nu * Exx); sxy = b(kx * ky * chi) + Y / (1 + nu) * Exy
    R = f(sxx * hxx + syy * hyy + 2 * sxy * hxy) * cut
    h = (h * (1 + dt * A * k2) + dt * R) / (1 + dt * (A * k2 + B * k2 * k2 + K))
    if n % 100 == 0 or n == steps - 1:
        z = b(h); print(n, 'rms mm', round(float(z.std()) * 1e3, 3), 'range mm', round(float(np.ptp(z)) * 1e3, 2), 'slope', round(float(np.sqrt((hx ** 2 + hy ** 2).mean())), 3), round(time.time() - t0, 1), 's', flush=True)
        if not np.isfinite(z).all(): raise SystemExit('blew up')
np.save(out, z)
from PIL import Image
gx, gy = np.gradient(z, L / N); nrm = 1 / np.sqrt(1 + gx * gx + gy * gy); s = np.clip((.55 * gx + .35 * gy + .75) * nrm, 0, 1); Image.fromarray((s * 255).astype('u1')).resize((1024, 1024), 3).save(out.replace('.npy', '.png'))
