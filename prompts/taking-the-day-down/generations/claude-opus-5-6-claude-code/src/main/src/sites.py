"""Fine land for the places the camera comes close to: the lake basin, the summit, the village.
python sites.py lake peak village      writes data/<level>.npy and data/<level>_bare.npy (where rock shows)"""
import os, sys, time
import numpy as np, numba as nb, warp as wp
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from layout import *
from land import land, heights
from noise import fbm, gnoise
from terrain import split, weather, settle, ramp, rock, tower, lake_dist, positions


def base(lev, x, y, skip): return heights(land(skip=skip), x, y).reshape(x.shape).astype(np.float32)


def cracked(z, x, y, d, sizes, seed, depth=1.):
    """Reads the land at the middle of cracked blocks, large to small, so slopes break into slabs, steps and pillars."""
    wx = x + sizes[0] * .24 * fbm(x, y, sizes[0] * 2.8, 4, seed) + sizes[-1] * .3 * fbm(x, y, sizes[-1] * 2.2, 3, seed + 2); wy = y + sizes[0] * .24 * fbm(x, y, sizes[0] * 2.8, 4, seed + 1) + sizes[-1] * .3 * fbm(x, y, sizes[-1] * 2.2, 3, seed + 3)
    px, py, add = wx, wy, np.zeros_like(z); ny, nx = z.shape; x0, y0 = x[0, 0], y[0, 0]
    for k, s in enumerate(sizes):
        qx, qy, e, r = split(px, py, s, seed + 11 + 4 * k, (.34, .42, .5)[min(k, 2)], (.95, 1.25, .6)[k % 3], (1.7, 1.5, 1.4)[min(k, 2)]); add += (r - .5) * s * .17 - s * .075 * np.exp(-e / (s * .055)); keep = (.45, .3, .3)[min(k, 2)]
        px, py = qx + (wx - qx) * keep, qy + (wy - qy) * keep
    snapped = map_coordinates(z, [(y + qy - wy - y0) / d, (x + qx - wx - x0) / d], order=1, mode='nearest'); return np.clip(snapped - z, -sizes[0] * .5, sizes[0] * .5) + add * depth


def slope(z, d, s): gy, gx = np.gradient(gaussian_filter(z, s / d), d); return np.hypot(gx, gy)


def snowy(z, x, y, d, k=1.):
    """Wind-packed snow: long low drifts and small ripples, only where it lies."""
    flat = 1 - ramp(slope(z, d, 1.6), .30, .85); return z + k * flat * (.42 * fbm(x * .8 + y * .5, (y * .8 - x * .5) * 2.2, 26, 4, 221) + .15 * fbm(x * .5 + y * .9, (y * .3 - x * .2) * 2., 6, 3, 222))


def make_peak():
    x, y, d = positions('peak'); z = base('peak', x, y, FINE); tx, ty, tz = SUMMIT; r = np.hypot(x - tx, y - ty); rng = np.random.default_rng(41)
    # the faces: smooth away the coarse pillars, then break them finer
    z = z + (gaussian_filter(z, 6 / d) - z) * .75
    # the summit: a narrow horn with broken shoulders along its crest, tall enough to catch cloth
    top = np.full(z.shape, -1e4, np.float32); a0 = np.radians(24.); ca, sa = np.cos(a0), np.sin(a0); a = (x - tx) * ca + (y - ty) * sa; b = -(x - tx) * sa + (y - ty) * ca; wa = a + 1.6 * fbm(x, y, 14, 3, 611); wb = b + 1.6 * fbm(x, y, 14, 3, 612)
    for oa, ob, h, ln, foot in ((0, 0, 27, 27, 1084), (-24, 3, 17, 22, 1076), (23, -4, 15, 24, 1073), (-47, 9, 13, 24, 1060), (50, -10, 16, 26, 1050), (8, 13, 10, 16, 1079), (-12, -15, 9, 17, 1075)):
        top = np.maximum(top, foot + tower(wa - oa, wb - ob, h, ln, rng) - 2.6 * np.maximum(np.abs(wa - oa) - 1.05 * ln, 0) - 1.2 * np.maximum(np.abs(wb - ob) - .8 * ln, 0))
    z = np.maximum(z, top)
    # knife edges running down from it
    for az, drop, n in ((203, .62, 9), (255, .95, 5), (118, .80, 8), (330, .75, 8), (52, .70, 8)):
        q = np.radians(az); u = (x - tx) * np.sin(q) + (y - ty) * np.cos(q); v = (x - tx) * np.cos(q) - (y - ty) * np.sin(q) + 11 * fbm(x, y, 95, 3, 620 + n); k = (u > 12) & (u < 330)
        crest = tz - 10 - drop * u + 9 * fbm(u, 0 * u, 42, 4, 630 + az, ridged=True) + 5 * fbm(u, 0 * u, 15, 3, 640 + az); z = np.where(k, np.maximum(z, crest - 1.35 * np.abs(v) - 14 * ramp(u, 200, 330)), z)
    s = slope(z, d, 3.); steep = ramp(s + .14 * fbm(x, y, 60, 4, 605), .66, 1.02); z = z + steep * cracked(z, x, y, d, (26., 10.5, 4.), 650)
    z = weather(z.astype(np.float32), d, 1.8, 5, life=140, r=2, hard=(1 - .93 * steep) * (.5 + .5 * fbm(x, y, 60, 3, 57)), rest=np.clip(.92 + 5 * steep, .7, 6).astype(np.float32), log='peak'); z = snowy(z, x, y, d)
    # the last spike, thin and leaning into the wind: this is what the cloth catches on
    j, i = np.unravel_index((z - 3 * np.hypot(x - 694, y - 4773)).argmax(), z.shape); sx, sy = x[j, i], y[j, i]; base_ = z[j, i]; wob = 1 + .22 * fbm(x, y, 7, 3, 671)
    for ox, oy, up, wide, ax in ((0, 0, 14.5, 5.2, .74), (3.6, -3.2, 6.5, 3.6, .9), (-4.6, 2.0, 4.8, 3.8, .85), (8.4, -1.5, 2.8, 4.2, 1.)):
        q = np.hypot((x - sx - ox) * ax, (y - sy - oy) / ax) / wide * wob; z = np.maximum(z, base_ - 3 + (up + 3) * (1 - q**.86) + .5 * fbm(x, y, 2.6, 2, 672) - 5 * np.maximum(np.hypot(x - sx, y - sy) - 9, 0))
    rr_ = np.hypot(x - sx, y - sy); z = z + ramp(rr_, 42, 26) * ramp(rr_, 1.5, 5) * ramp(slope(z, d, 1.), .8, 1.4) * np.clip(cracked(z, x, y, d, (9., 4.2, 2.), 690), -4, 1.6)      # its walls are cracked rock too
    np.save(f'{DATA}/peak.npy', z.astype(np.float32)); np.save(f'{DATA}/peak_bare.npy', ramp(slope(z, d, 1.2), .80, 1.15).astype(np.float32)); j, i = np.unravel_index(z.argmax(), z.shape); print(f'summit now at {x[j, i]:.1f} {y[j, i]:.1f} {z.max():.1f}', flush=True)


def make_lake():
    x, y, d = positions('lake'); z = base('lake', x, y, ('lake', 'village', 'peak')); dl = lake_dist(x, y); up = np.maximum(dl, 0)
    # banks: a lip of snow at the water, then meadows rising from it
    bank = .55 * (1 - np.exp(-up / 1.3)) + .070 * up + .00046 * up**2 + fbm(x, y, 74, 4, 601) * np.clip(up * .045, 0, 4.2) + .5 * fbm(x, y, 19, 3, 602) * ramp(dl, 1, 14); w = 1 - ramp(dl + 26 * fbm(x, y, 120, 3, 603), 60, 210); z = np.where(dl > 0, np.maximum(bank, .1) * w + z * (1 - w), 0)
    s = slope(z, d, 4.); steep = ramp(s + .12 * fbm(x, y, 70, 4, 606), .60, .95) * ramp(dl, 60, 160); z = z + steep * cracked(z, x, y, d, (22., 9., 3.6), 660)
    z = settle(z.astype(np.float32), d, np.where(steep > .3, 3.4, .85).astype(np.float32), 14); z = np.where(dl > 0, np.maximum(snowy(z, x, y, d, ramp(dl, 0, 12)), .05), 0)
    np.save(f'{DATA}/lake.npy', z.astype(np.float32)); np.save(f'{DATA}/lake_bare.npy', steep.astype(np.float32)); print(f'lake basin, heights {z.min():.1f} to {z.max():.1f}', flush=True)



def make_village():
    """Level ground under every house, lanes dug into the snow with banks beside them, drifts along the walls."""
    from village import PADS, rect_dist, lane_dist
    x, y, d = positions('village'); z = base('village', x, y, ('village',)); smooth = gaussian_filter(z, 4 / d); q = lane_dist(x, y); level = []
    z = smooth + .75 * (z - smooth) + .10 * fbm(x, y, 3.4, 3, 731); near = np.full(z.shape, 1e3, np.float32)
    w = 1 - ramp(q, -.35, .75); z = z * (1 - w) + (smooth - .42 + .05 * fbm(x, y, 1.5, 3, 732) - .06 * np.cos(np.clip(q + 1., -1.2, 1.2) * 4)) * w; z = z + np.exp(-((q - 1.25) / .55)**2) * (.34 + .30 * fbm(x, y, 3.2, 3, 733))
    for kind, cx, cy, f, wd, ln in PADS:
        r = rect_dist(x, y, cx, cy, f, wd, ln); a = float(smooth[r < 0].mean()); level.append(a); k = 1 - ramp(r, 1.3, 6.5); z = z * (1 - k) + (a - .02) * k; near = np.minimum(near, r)
    out = np.maximum(near, 0); z = z + (near > -.4) * (.40 * np.exp(-out / .8) * (.45 + .7 * fbm(x, y, 5, 3, 734)) + .20 * np.exp(-((out - 1.5) / .45)**2) * (.6 + .6 * fbm(x, y, 2.4, 3, 735))) * ramp(q, -.4, 1.2)       # drifts along the walls, and what slid off the roofs
    np.save(f'{DATA}/village.npy', z.astype(np.float32)); np.save(f'{DATA}/village_pads.npy', np.array(level)); print(f'village, {len(level)} level places, heights {z.min():.1f} to {z.max():.1f}', flush=True)


if __name__ == '__main__':
    nb.set_num_threads(min(int(os.environ.get('THREADS', 10)), nb.get_num_threads())); wp.config.quiet = True; wp.init()
    for w in sys.argv[1:]: t0 = time.time(); globals()['make_' + w](); print(f'{w} {time.time()-t0:.1f} s', flush=True)
