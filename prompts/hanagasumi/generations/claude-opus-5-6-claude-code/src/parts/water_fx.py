"""Numpy half of the water part, no Blender: wind ripples, boat wakes, rings, falling-water patterns and the paths water takes downhill.
Slopes are (dz/dx, dz/dy). Everything is seeded and a plain function of time."""
import math
import numpy as np
import layout as L
G, TENS = 9.81, 7.3e-5                # gravity; surface tension over density

# ---------------------------------------------------------------- lake surface
class Ripples:
    """A square tile of real travelling waves (each wavelength moves at its own true speed). slopes(t) -> (n, n, 2), rms 1 per axis pair, repeats every `size` metres."""
    def __init__(s, n, size, seed, wind, bands, spread=2.0):
        """bands: [(wavelength in metres, share of the slope)]"""
        rg = np.random.default_rng(seed); f = 2 * np.pi * np.fft.fftfreq(n, size / n); kx, ky = np.meshgrid(f, f); k = np.hypot(kx, ky); k[0, 0] = 1
        lw = np.log([b[0] for b in bands])[::-1]; sh = np.array([b[1] for b in bands], float)[::-1]; lam = np.log(2 * np.pi / k); W = np.interp(lam, lw, sh, left=0, right=0)
        c = np.cos((np.arctan2(ky, kx) - wind) / 2) ** 2; amp = np.sqrt(W) / k ** 2 * (c ** spread + .03); amp[0, 0] = 0
        h = amp * (rg.normal(size=(n, n)) + 1j * rg.normal(size=(n, n))); s.w = np.sqrt(G * k + TENS * k ** 3).astype('f4'); s.ax, s.ay = (1j * kx * h).astype('c8'), (1j * ky * h).astype('c8'); s.gain = 1.0
        s.gain = 1 / np.sqrt((s.slopes(0) ** 2).sum(-1).mean())
    def slopes(s, t):
        p = np.exp(-1j * (s.w * np.float32(t))).astype('c8'); return np.stack([np.fft.ifft2(s.ax * p).real, np.fft.ifft2(s.ay * p).real], -1).astype('f4') * s.gain

def wake(v, length, beam, px=.05, nx=1024, ny=512, decay=.09):
    """The steady pattern behind a hull moving at v m/s, in the boat's own frame (+x = bow). Returns slopes, slick band, and the window (x0, x1, y0, y1)."""
    x = (np.arange(nx) - nx * .8) * px; y = (np.arange(ny) - ny / 2) * px; X, Y = np.meshgrid(x, y)
    half = beam / 2 * np.clip(1 - np.abs(X / (length / 2)) ** 3, 0, 1); P = 1 / (1 + np.exp((np.abs(Y) - half) / .05)) * (np.abs(X) < length / 2)
    kx, ky = np.meshgrid(2 * np.pi * np.fft.fftfreq(nx, px), 2 * np.pi * np.fft.fftfreq(ny, px)); k = np.hypot(kx, ky)
    H = -k * np.fft.fft2(P) / (G * k + TENS * k ** 3 - (v * kx + 1j * decay) ** 2 + 1e-9) * np.exp(-(k / 55) ** 2)
    sx, sy = np.fft.ifft2(1j * kx * H).real, np.fft.ifft2(1j * ky * H).real; back = -X - length / 2
    out = (np.abs(Y) > half + .02) | (np.abs(X) > length / 2); ref = np.hypot(sx, sy)[(back > 2) & (back < 6) & (np.abs(Y) < 3)]; g = .16 / max(float(np.sqrt((ref ** 2).mean())) * 1.6, 1e-9)
    w = beam * .45 * (1 + .05 * np.clip(back, 0, 60)); slick = np.exp(-(Y / w) ** 4) * L.ss(-length, 0, back) * np.exp(-np.clip(back, 0, None) / 16)
    fade = L.ss(x[0], x[0] + 14, X) * L.ss(y[0], y[0] + 5, Y) * L.ss(y[-1], y[-1] - 5, Y) * L.ss(length / 2 + 3, length / 2 + .8, X) * out; lim = lambda a: np.tanh(a * g / .3) * .3 * fade
    j = slice(int(ny * .12), int(ny * .88)); i = slice(int(nx * .1), int(nx * .87)); return np.stack([lim(sx), lim(sy), slick * fade], -1)[j, i].astype('f4'), (x[i.start], x[i.stop - 1] + px, y[j.start], y[j.stop - 1] + px)

def standing_rings(src, box, px, lam=.46):
    """Small rings that keep running out from fixed things. src: rows (x, y, radius, strength, reach). One picture holds the cosine part (x, y slope) and the sine part, so the shader only needs cos(wt) and sin(wt)."""
    x0, x1, y0, y1 = box; x = np.arange(x0, x1, px) + px / 2; y = np.arange(y0, y1, px) + px / 2; out = np.zeros((len(y), len(x), 4), 'f4'); k = 2 * np.pi / lam
    for n, (cx, cy, rad, a, reach) in enumerate(src):
        R = rad + reach * 4; i0, i1 = np.searchsorted(x, (cx - R, cx + R)); j0, j1 = np.searchsorted(y, (cy - R, cy + R))
        if i1 <= i0 or j1 <= j0: continue
        X, Y = np.meshgrid(x[i0:i1] - cx, y[j0:j1] - cy); r = np.hypot(X, Y) + 1e-6; d = np.clip(r - rad, 0, None); w = a * np.exp(-d / reach) / np.sqrt(1 + d / .6) * L.ss(-.05, .12, r - rad) * L.ss(R, R * .7, r)
        w = w * (1 + .45 * np.sin(np.arctan2(Y, X) * 2 + n)); ph = k * r * (1 + .03 * np.sin(n * 2.1)) + n * 1.9; c, s = np.cos(ph) * w, np.sin(ph) * w
        out[j0:j1, i0:i1] += np.stack([c * X / r, c * Y / r, s * X / r, s * Y / r], -1)
    return out, math.sqrt(G * k + TENS * k ** 3)

# ---------------------------------------------------------------- patterns carried along by moving water: rows = time (repeats), columns = across
def pnoise(shape, cell, seed, octaves=4, gain=.55):
    """Smooth noise that repeats in both directions, about -1..1 (rms 1/3). cell = size of the largest lumps in rows, columns."""
    rg = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(shape[0])[:, None], np.fft.fftfreq(shape[1])[None]; out = np.zeros(shape)
    for o in range(octaves): c = 2.0 ** o; q = np.exp(-((fy * cell[0] / c) ** 2 + (fx * cell[1] / c) ** 2) * 6.0); a = np.fft.ifft2(np.fft.fft2(rg.normal(size=shape)) * q).real; out += a / (a.std() + 1e-9) * gain ** o
    return (out / out.std() / 3).astype('f4')
def comets(shape, dt, du, seed, rate, width, tail):
    """Bursts of water: each starts sharply and thins out behind. rate = bursts per second and metre. Returns density with mean 1."""
    rg = np.random.default_rng(seed); nt, nu = shape; n = max(int(rate * nt * dt * nu * du), 3); imp = np.zeros(shape); np.add.at(imp, (rg.integers(0, nt, n), rg.integers(0, nu, n)), rg.lognormal(0, .6, n))
    t = np.arange(nt) * dt; u = (np.arange(nu) - nu // 2) * du; head = L.ss(0, tail * .12, t)[:, None]; K = head * np.exp(-t / tail)[:, None] * np.exp(-(u[None] / (width * (.55 + .9 * (1 - np.exp(-t / tail))))[:, None]) ** 2); K = np.roll(K, -(nu // 2), 1)
    a = np.fft.ifft2(np.fft.fft2(imp) * np.fft.fft2(K)).real; return (a / a.mean()).astype('f4')
def rows(P, at):
    """Rows of a repeating pattern at fractional positions."""
    n = len(P); f = np.floor(at); w = (at - f).astype('f4')[:, None]; i = f.astype(int) % n; return P[i] * (1 - w) + P[(i + 1) % n] * w

# ---------------------------------------------------------------- where water goes
def descend(ground, v0, gap, dt=.004, slow=.22, stop=None, tmax=16, vmax=60.0):
    """Follow a lump of water along a vertical slice. ground(s) = height of the rock at distance s. It slides on the rock (with rubbing) and flies off where the rock falls away.
    Returns arrays every dt: distance s, height z, speed, and 1 where it is in the air."""
    s = 0.0; z = float(ground(0.0)) + gap; vs, vz = v0, 0.0; out = []
    for _ in range(int(tmax / dt)):
        sp = math.hypot(vs, vz); vz -= G * dt * (1 - min(sp / vmax, 1) ** 2); s += vs * dt; z += vz * dt; g = float(ground(s)) + gap; air = z > g + .02
        if not air:
            m = (float(ground(s + .15)) - float(ground(s - .15))) / .3; m = min(max(m, -4), .15); z = max(g, z); n = math.hypot(1, m); along = (vs + vz * m) / n; along = max(along - slow * along * dt - .012 * along * abs(along) * dt, 1.4); vs, vz = along / n, along * m / n
        out.append((s, z, math.hypot(vs, vz), float(air)))
        if stop is not None and z < stop: break
    return np.array(out).T
def along(P, s):
    """Point and direction at distance s along a polyline."""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.asarray(s, float); e = P[-1] - P[-2]; e = e / np.hypot(*e); over = np.clip(s - d[-1], 0, None)[..., None]
    p = np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], -1) + e * over; q = np.stack([np.interp(s + .5, d, P[:, 0]) - np.interp(s - .5, d, P[:, 0]), np.interp(s + .5, d, P[:, 1]) - np.interp(s - .5, d, P[:, 1])], -1)
    q = np.where(np.hypot(q[..., :1], q[..., 1:]) < 1e-6, e, q); return p, q / np.hypot(q[..., :1], q[..., 1:])
