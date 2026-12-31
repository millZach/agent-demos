"""What grows and lies on the land: snow, forest, lake, and every single tree.
python cover.py            writes data/cover_<level>.npz (snow, forest, lake), data/trees.npz and data/canopy_<level>.npy (land with treetops, for the silk)"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, numba as nb
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from layout import *
from noise import fbm, gnoise


def ramp(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lake_dist(x, y):
    cx, cy = LAKE['c']; rx, ry = LAKE['r']; a = np.arctan2((y - cy) / ry, (x - cx) / rx); r = 1 + .10 * np.sin(2 * a + .7) + .07 * np.sin(3 * a + 2.1) + .045 * np.sin(5 * a + .4) + .02 * np.sin(9 * a)
    return ((np.hypot((x - cx) / rx, (y - cy) / ry) - r) * (rx + ry) / 2).astype(np.float32)


def crest_dist(x, y):
    """Distance from the jagged ridge, negative on the night side (towards the camera)."""
    p = smooth_poly(RIDGE, 40.); D = np.full(x.shape, 1e9, np.float32); S = np.ones(x.shape, np.float32)
    for a, b in zip(p[:-1], p[1:]):
        v = b[:2] - a[:2]; t = np.clip(((x - a[0]) * v[0] + (y - a[1]) * v[1]) / (v @ v), 0, 1); d = np.hypot(x - a[0] - t * v[0], y - a[1] - t * v[1]); w = d < D
        D = np.where(w, d, D); S = np.where(w, np.sign(v[0] * (y - a[1]) - v[1] * (x - a[0])), S)
    return D * S


def coarse(f, x, y, k=12):
    """A smooth map, worked out at every 12th point only."""
    import cv2; a = f(x[::k, ::k], y[::k, ::k]).astype(np.float32); m = np.float32([[1 / k, 0, 0], [0, 1 / k, 0]]); return cv2.warpAffine(a, m, x.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def places(lev):
    x0, y0, d, nx, ny = grid(lev); return *np.meshgrid((x0 + (np.arange(nx) + .5) * d).astype(np.float32), (y0 + (np.arange(ny) + .5) * d).astype(np.float32)), d


def cover(lev):
    """Maps of snow, forest and water at the detail of one terrain level."""
    x, y, d = places(lev); z = np.load(f'{DATA}/{lev}.npy').astype(np.float32); zs = gaussian_filter(z, max(.7, 1.3 / d)); gy, gx = np.gradient(zs, d); nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
    hollow = np.clip(gaussian_filter(z, max(1.5, 5 / d)) - zs, -4, 4) / max(1., d / 3)
    lie = nz + .035 * hollow + .10 * fbm(x, y, max(16, 5 * d), 4, 401) + .07 * fbm(x, y, max(90, 14 * d), 3, 402); snow = ramp(lie, *{'far': (.86, .935), 'mid': (.655, .745), 'near': (.625, .705), 'peak': (.66, .76)}.get(lev, (.60, .70)))
    dl = lake_dist(x, y); lake = ramp(dl, .5, -.4) if d < 1 and lev != 'hero' else (ramp(dl, .5, -1.5) if d < 5 else ramp(dl, 3, -6))
    snow = np.maximum(snow, ramp(dl, 190, 90) * ramp(dl, -2, 3))          # snow drifts cover the banks all round the lake
    G = gaussian_filter(z, max(1., 18 / d)); gy, gx = np.gradient(G, d); n2 = 1 / np.sqrt(1 + gx * gx + gy * gy)
    line = 255 + 70 * fbm(x, y, 900, 3, 411) + 330 * ramp(y, 5350, 6300); patch = fbm(x, y, 640, 5, 412) + .35 * fbm(x, y, 150, 3, 413)
    f = (1 - ramp(z, line - 70, line + 60)) * ramp(n2, .72, .84) * ramp(dl, 8, 26) * ramp(patch + .20 * ramp(n2, .985, .93) - .16 * ramp(dl, 260, 30) + .17 * np.exp(-((x + 330) / 420)**2 - ((y - 1010) / 330)**2), .00, .22); q = coarse(crest_dist, x, y); f *= ramp(q, 70, 170) + ramp(-q, 60, 150)
    f *= np.where(q < 0, .10 + .75 * ramp(fbm(x, y, 260, 4, 415) + .30 * ramp(-q, 80, 420), .02, .36), 1.); f *= ramp(np.hypot(x - VILLAGE[0], y - VILLAGE[1]), 120, 210) * ramp(np.hypot((x - 140) / 330, (y - 2620) / 470) + .10 * fbm(x, y, 120, 3, 418), .86, 1.12)          # meadows round the village
    f = np.maximum(f, .20 * ramp(-q, 42, 95) * ramp(420 + q, 0, 200) * ramp(n2, .62, .78) * ramp(fbm(x, y, 95, 3, 416) + .5 * fbm(x, y, 34, 2, 417), -.02, .38) * (q < 0))          # single trees below the crest
    if lev == 'village': snow = np.full_like(snow, 1.25); f = f * 0
    np.savez(f'{DATA}/cover_{lev}.npz', snow=snow.astype(np.float32), forest=f.astype(np.float32), lake=lake.astype(np.float32)); return f


def look(a, lev, x, y, order=1): x0, y0, d, nx, ny = grid(lev); return map_coordinates(a, [(y - y0) / d - .5, (x - x0) / d - .5], order=order, mode='nearest')


def inside(lev, x, y): x0, y0, sx, sy, d = LEVELS[lev]; e = np.minimum(np.minimum(x - x0, x0 + sx - x), np.minimum(y - y0, y0 + sy - y)); return ramp(e, 0, .05 * sx)


def ground(x, y):
    import warp as wp; from land import land, heights
    wp.config.quiet = True; wp.init(); return heights(land(), x, y).reshape(x.shape).astype(np.float32)


@nb.njit(cache=True)
def tops(z, x0, y0, d, x, y, g, h, w):
    """Raises the land to the treetops: a cone around every tree."""
    for k in range(x.size):
        r = max(w[k], d * .75); a = (x[k] - x0) / d - .5; b = (y[k] - y0) / d - .5; n = int(r / d) + 1
        for j in range(int(b) - n, int(b) + n + 2):
            for i in range(int(a) - n, int(a) + n + 2):
                if 0 <= i < z.shape[1] and 0 <= j < z.shape[0]:
                    q = np.hypot(i - a, j - b) * d / r
                    if q < 1: z[j, i] = max(z[j, i], g[k] + h[k] * (1 - .55 * q * q) + .4)


def main():
    t0 = time.time(); 
    with ThreadPoolExecutor(3) as ex: have = [k for k in LEVELS if os.path.exists(f'{DATA}/{k}.npy')]; F = dict(zip(have, ex.map(cover, have)))
    print(f'maps {time.time()-t0:.1f} s', flush=True); r = np.random.default_rng(77); out = []
    for y0, y1, s in ((380, 1500, 4.6), (1500, 3000, 5.4), (3000, 5200, 6.6), (5200, 7200, 7.6), (7200, 10500, 11.)):
        X, Y = np.meshgrid(np.arange(-3600, 3300, s), np.arange(y0, y1, s)); X = X + r.uniform(-.48, .48, X.shape) * s; Y = Y + r.uniform(-.48, .48, X.shape) * s; b = np.degrees(np.arctan2(X, Y + 20)); k = (b > -41) & (b < 36); X, Y = X[k].astype(np.float32), Y[k].astype(np.float32)
        f = look(F['near'], 'near', X, Y) * inside('near', X, Y) + look(F['mid'], 'mid', X, Y) * (1 - inside('near', X, Y)); k = r.random(X.size) < f**1.3 * .86; X, Y, f = X[k], Y[k], f[k]
        edge_ = .30 + .70 * ramp(np.hypot((X - 140) / 330, (Y - 2620) / 470), 1.0, 1.75); h = np.clip((7.5 + 11 * f) * edge_ * np.exp(r.normal(0, .27, X.size)) * (1 + .15 * fbm(X, Y, 120, 2, 420)), 2.6, 27); out.append(np.stack([X, Y, ground(X, Y), h, h * r.uniform(.17, .235, X.size), r.uniform(0, 2 * np.pi, X.size), r.integers(0, 7, X.size), r.normal(0, .025, X.size), r.normal(0, .025, X.size)], 1))
    from village import PADS, rect_dist, lane_dist             # and some between the houses
    x0, y0, sx, sy, _ = LEVELS['village']; X, Y = np.meshgrid(np.arange(x0 + 12, x0 + sx - 8, 9.5), np.arange(y0 + 12, y0 + sy - 8, 9.5)); X = (X + r.uniform(-4, 4, X.shape)).ravel().astype(np.float32); Y = (Y + r.uniform(-4, 4, Y.shape)).ravel().astype(np.float32); room = np.min([rect_dist(X, Y, *p[1:]) for p in PADS], 0); h_ = np.array(VHEM, float); k = (room > 4.6) & ((Y < np.interp(X, h_[:, 0], h_[:, 1]) - 8) | (X > np.interp(Y, h_[10:, 1], h_[10:, 0]) + 7) & (Y > 2390)) & (lane_dist(X, Y) > 2.4) & (fbm(X, Y, 60, 3, 431) + r.uniform(-.25, .25, X.size) > .10); k &= np.hypot(X - 209, Y - 2313) > 72; X, Y = X[k], Y[k]; h = np.clip(r.normal(10.5, 3., X.size), 5, 17); h = np.minimum(h, 5 + 1.6 * room[k]); X, Y, h = (np.r_[v, w].astype(np.float32) for v, w in ((X, (204.6, 227.2, 176.5)), (Y, (2368.5, 2369.5, 2378.5)), (h, (10.8, 12.4, 9.0))))          # the last three stand where the picture wants them
    out.append(np.stack([X, Y, ground(X, Y), h, h * r.uniform(.17, .22, X.size), r.uniform(0, 2 * np.pi, X.size), r.integers(0, 7, X.size), r.normal(0, .02, X.size), r.normal(0, .02, X.size)], 1)); print(f'{X.size} trees between the houses', flush=True)
    T = np.vstack(out).astype(np.float32); T[-3:, 6] = 7; np.savez(f'{DATA}/trees.npz', T=T); print(f'{len(T)} trees, {T[:,3].min():.0f} to {T[:,3].max():.0f} m', flush=True)
    for lev in [k for k in LEVELS if k != 'far' and os.path.exists(f'{DATA}/{k}.npy')]: z = np.load(f'{DATA}/{lev}.npy').astype(np.float32); x0, y0, d, *_ = grid(lev); bare = z.copy(); tops(z, x0, y0, d, *(T[:, k] for k in (0, 1, 2, 3, 4))); roofs = f'{DATA}/roofs_village.npy'; up = z - bare; n = max(1, int(round(11 / d))); roof = gaussian_filter(maximum_filter(up, 2 * n + 1), n * .8); z = bare + np.maximum(up, .93 * roof); np.save(f'{DATA}/canopy_{lev}.npy', np.maximum(z, np.load(roofs)) if lev == 'village' and os.path.exists(roofs) else z)      # cloth spans from treetop to treetop
    print(f'done {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': nb.set_num_threads(min(10, nb.get_num_threads())); main()
