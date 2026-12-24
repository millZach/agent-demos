"""Real two-dimensional weather for the soap film: jets shear, roll up into storms and stir the thickness, as in a true film (and on a gas giant).
PYTHONPATH=lib py/bin/python lead/storm.py name nx bands time seed [fine] [beta]  -> out/storm_<name>.npy (0..1, equal areas; `fine` times finer than the wind), small colour picture in look/lead. Repeats in x and y, twice as wide as high.
The wind is carried along itself with big safe steps (semi-Lagrangian, cubic), so nothing can blow up. beta > 0 = the planet's spin, which keeps the belts belts."""
import sys, time, cv2, numpy as np, scipy.fft as F
from numba import njit, prange
name, nx, bands, T, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); fine = int(sys.argv[6]) if len(sys.argv) > 6 else 2; beta = float(sys.argv[7]) if len(sys.argv) > 7 else 0.; ny = nx // 2; W = 24; t0 = time.time(); rng = np.random.default_rng(seed); f4 = np.float32; dx = 2 * np.pi / nx
kx = np.fft.rfftfreq(nx, 1 / nx).astype(f4)[None]; ky = 2 * np.fft.fftfreq(ny, 1 / ny).astype(f4)[:, None]; k2 = kx ** 2 + ky ** 2; ik2 = np.where(k2 > 0, 1 / np.maximum(k2, 1e-9), 0).astype(f4)
x = np.arange(nx) * dx; y = np.arange(ny) * dx; H = np.pi
def field(k0, width, s): z = F.rfft2(np.random.default_rng(s).standard_normal((ny, nx)).astype(f4), workers=W) * np.exp(-((np.sqrt(k2) - k0) / width) ** 2); a = F.irfft2(z, s=(ny, nx), workers=W); return (a / a.std()).astype(f4)
@njit(inline="always")
def cub(t):
    return -.5 * t + t * t - .5 * t ** 3, 1 - 2.5 * t * t + 1.5 * t ** 3, .5 * t + 2 * t * t - 1.5 * t ** 3, -.5 * t * t + .5 * t ** 3
@njit(inline="always")
def cubic(a, X, Y, ny, nx):
    i = int(np.floor(X)); j = int(np.floor(Y)); p = cub(X - i); q = cub(Y - j); s = 0.; lo = 1e9; hi = -1e9
    for m in range(4):
        r = a[(j - 1 + m) % ny]; s += q[m] * (p[0] * r[(i - 1) % nx] + p[1] * r[i % nx] + p[2] * r[(i + 1) % nx] + p[3] * r[(i + 2) % nx])
        if m == 1 or m == 2:
            for v in (r[i % nx], r[(i + 1) % nx]): lo = min(lo, v); hi = max(hi, v)
    return s, lo, hi
@njit(inline="always")
def lin(a, X, Y, ny, nx):
    i = int(np.floor(X)); j = int(np.floor(Y)); f = X - i; g = Y - j; i0 = i % nx; i1 = (i + 1) % nx; r = a[j % ny]; s = a[(j + 1) % ny]; return (r[i0] * (1 - f) + r[i1] * f) * (1 - g) + (s[i0] * (1 - f) + s[i1] * f) * g
@njit(parallel=True, fastmath=True)
def carry(a, u, v, c, k, limit):
    """moves field a (k times finer than the wind) along u, v. c = time step / grid width of the wind"""
    ny, nx = a.shape; my, mx = u.shape; b = np.empty_like(a)
    for j in prange(ny):
        Y = (j + .5) / k - .5
        for i in range(nx):
            X = (i + .5) / k - .5; p, q = lin(u, X, Y, my, mx), lin(v, X, Y, my, mx); X1, Y1 = X - .5 * c * p, Y - .5 * c * q; p, q = lin(u, X1, Y1, my, mx), lin(v, X1, Y1, my, mx)
            s, lo, hi = cubic(a, (X - c * p + .5) * k - .5, (Y - c * q + .5) * k - .5, ny, nx); b[j, i] = min(max(s, lo), hi) if limit else s
    return b
n2 = bands * 2; edges = np.sort((np.arange(n2) + rng.uniform(-.25, .25, n2)) / n2) * H; prof = np.zeros(ny); amp = rng.uniform(.6, 1.3, n2) * np.tile([1, -1], bands)
for e, a in zip(edges, amp): d = (y - e + H / 2) % H - H / 2; prof += a * np.exp(-(d / (.36 * H / n2)) ** 2)                      # east and west winds in turn
prof -= prof.mean(); om = (-np.gradient(prof, dx))[:, None] * np.ones((1, nx)); s0 = np.abs(om).max(); om += .13 * s0 * field(10, 5, seed + 1) + .06 * s0 * field(36, 14, seed + 2)
for i in range(11):                                                                    # storms that are already there
    cx, cy, r, s = rng.uniform(0, 2 * np.pi), rng.uniform(0, H), rng.uniform(.03, .10), rng.choice([-1, 1]) * rng.uniform(.9, 1.7) * s0; ddx = (x[None] - cx + np.pi) % (2 * np.pi) - np.pi; ddy = (y[:, None] - cy + H / 2) % H - H / 2; om += s * np.exp(-(ddx ** 2 + (ddy * 1.35) ** 2) / r ** 2)
om = (om - om.mean()).astype(f4); g = np.random.default_rng(seed + 5); order = np.linspace(0, 1, n2); order = np.concatenate([[a, b] for a, b in zip(order[:bands], order[bands:])]); order = np.roll(order, seed % n2)          # light and dark belts in turn
Y = np.arange(ny * fine) / fine * dx; c = np.zeros(ny * fine); w = np.zeros(ny * fine)
for e, a in zip((edges + np.roll(edges, -1) + np.where(np.arange(n2) == n2 - 1, H, 0)) / 2, order): d = (Y - e + H / 2) % H - H / 2; k = np.exp(-(np.abs(d) / (.52 * H / n2)) ** 6) + 1e-6; c += a * k; w += k
big = lambda a: cv2.resize(np.tile(a, (3, 3))[ny - 8:2 * ny + 8, nx - 8:2 * nx + 8], None, fx=fine, fy=fine, interpolation=cv2.INTER_CUBIC)[8 * fine:-8 * fine, 8 * fine:-8 * fine]
th = ((c / w)[:, None] + big(.05 * field(12, 8, seed + 3) + .035 * field(60, 30, seed + 4) + .02 * field(200, 80, seed + 6))).astype(f4); t, n = 0., 0; print(f"start {time.time() - t0:.1f} s", flush=True)
top = 3.; ro = (1j * beta * kx * ik2).astype(np.complex64)
while t < T and time.time() - t0 < 280:
    dt = min(3.2 * dx / top, T - t + 1e-9); z = F.rfft2(om, workers=W)
    if beta: z = z * np.exp(ro * dt); om = F.irfft2(z, s=(ny, nx), workers=W).astype(f4)                    # Rossby waves, exact
    z = z * ik2; u = F.irfft2(1j * ky * z, s=(ny, nx), workers=W).astype(f4); v = F.irfft2(-1j * kx * z, s=(ny, nx), workers=W).astype(f4); top = max(np.abs(u).max(), np.abs(v).max()); om = carry(om, u, v, dt / dx, 1, False); th = carry(th, u, v, dt / dx, fine, True); t += dt; n += 1
q = np.quantile(th.ravel()[::11], np.linspace(0, 1, 2049)); eq = np.interp(th, q, np.linspace(0, 1, 2049)).astype(f4); np.save(f"out/storm_{name}.npy", eq); print(f"{n} steps, time {t:.2f}, {time.time() - t0:.0f} s, {eq.shape}", flush=True)
cv2.imwrite(f"out/storm_{name}.png", (np.clip(eq, 0, 1) * 65535 + .5).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 1]); pal = [(0, (.80, .79, .76)), (.30, (.93, .88, .74)), (.55, (.90, .72, .42)), (.75, (.74, .40, .16)), (.86, (.45, .14, .30)), (.95, (.20, .26, .48)), (1, (.36, .52, .62))]; e = cv2.resize(eq, (1600, 800), interpolation=cv2.INTER_AREA); cv2.imwrite(f"look/lead/storm_{name}.jpg", (np.stack([np.interp(e, [p[0] for p in pal], [p[1][k] for p in pal]) for k in (2, 1, 0)], -1) * 255).astype(np.uint8))
