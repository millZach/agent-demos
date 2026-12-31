"""The creases of cloth that hangs from one point and is pulled hard: they all run to the point that holds it, sharp and close together there, wider and softer farther out, and they stand only as long as it holds.
The net of the movement is too coarse for them, so filmprep.py lifts them out of the refined cloth. Everything is counted in the cloth itself (metres from the hold, and how far between the left and the right hem: fan.npz of taut.py), so they move with it."""
import numpy as np, warp as wp
from layout import *
from silk import ramp

FOLDS = 17          # how many lines, over a fan of WIDE degrees to each side of the pull
WIDE = 78.


def fan(seed=7):
    """Direction (rad), strength and width of every line: none like its neighbour."""
    g = np.random.default_rng(seed); u = (np.arange(FOLDS) + .5) / FOLDS * 2 - 1; a = np.radians(WIDE) * (u + g.uniform(-.30, .30, FOLDS) / FOLDS * 2); return np.stack([a, g.uniform(.45, 1., FOLDS), g.uniform(.75, 1.35, FOLDS)], 1).astype(np.float32)


@wp.func
def hs(i: int): n = i * 374761393 + 668265263; n = (n ^ (n >> 13)) * 1274126177; return float((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1.


@wp.func
def wob(x: float, k: int): i = int(wp.floor(x)); f = x - float(i); u = f * f * (3. - 2. * f); return hs(i + 977 * k) * (1. - u) + hs(i + 1 + 977 * k) * u


@wp.kernel
def raise_(x: wp.array2d(dtype=wp.vec3), o: wp.array2d(dtype=wp.vec3), rr: wp.array2d(dtype=float), ph: wp.array2d(dtype=float), bk: wp.array2d(dtype=float), F: wp.array(dtype=wp.vec3), tight: float, tall: float, near: float, far: float):
    """tight: 0 to 1, how hard the cloth is drawn at this moment."""
    j, i = wp.tid(); o[j, i] = x[j, i]; n0 = x.shape[0]; n1 = x.shape[1]; r = rr[j, i]
    if r < 6. or r > far or tight <= 0.: return
    p = (ph[j, i] * 2. - 1.) * 1.3614; step = 2. * 1.3614 / float(F.shape[0]); s = float(0.)
    for k in range(F.shape[0]):
        f = F[k]; c = f[0] + .055 * wob(r / 55. + 13.7 * float(k), k) * wp.smoothstep(10., 90., r); d = (p - c) / (step * f[2]); w = wp.lerp(.26, .42, wp.smoothstep(20., 260., r)); q = wp.abs(d) / w
        run = far * (.55 + .45 * f[1]) * (1. + .25 * hs(k + 51)); s = s + f[1] * wp.exp(-1.15 * wp.pow(q, 1.35)) * (1. - wp.smoothstep(.45 * run, run, r)) * (1. + .35 * wob(r / 34. + 5.1 * float(k), k + 40))
    wide = r * step; h = tall * wide * wp.smoothstep(6., near, r) * wp.smoothstep(0., 9., bk[j, i]); h = h / (1. + h / 3.4)
    ja = wp.max(j - 2, 0); jb = wp.min(j + 2, n0 - 1); ia = wp.max(i - 2, 0); ib = wp.min(i + 2, n1 - 1); nn = wp.normalize(wp.cross(x[j, ib] - x[j, ia], x[jb, i] - x[ja, i]))
    if nn[2] < 0.: nn = -nn
    o[j, i] = x[j, i] + nn * (h * s * tight)


def pull_at(h, T):
    """How hard the cloth is drawn at film second T, from the entry of one hold: in with a jerk, then harder and harder, gone in a third of a second."""
    a, b = h['film'], h.get('film_off') or 1e9; return float(ramp(T, a - .02, a + .22) * (.55 + .45 * ramp(T, a + .2, min(b, a + 3.) - .1)) * (1 - ramp(T, b, b + .34)))
