"""The jagged ridge as real rock: the land is cut into cracked blocks of three sizes, always inwards, so whatever lies on it stays clear.
python rocks.py [cell=.5] [lev=hero|peak]     writes data/rocks[_peak].npz (points, triangles) and data/<lev>_dip.npy (how far the snow surface steps back where rock shows)"""
import sys, time
import numpy as np, warp as wp
from scipy.ndimage import gaussian_filter, maximum_filter
from layout import *
from land import Lev, bil

import os
wp.config.quiet = True; wp.init(); dev = os.environ.get('DEV', 'cuda:0')


@wp.func
def rnd(i: int, j: int, k: int, s: int):
    n = i * 374761393 + j * 668265263 + k * 1440662683 + s * 1274126177; n = (n ^ (n >> 13)) * 1274126177; n = (n ^ (n >> 15)) * 1103515245; return float((n ^ (n >> 16)) & 0xffff) / 65535.


@wp.func
def block(p: wp.vec3, cell: float, tall: float, s: int):
    """Middle of the block this point belongs to, distance to its nearest crack, and the block's own number."""
    u = wp.vec3(p[0] / cell, p[1] / cell, p[2] / (cell * tall)); i = int(wp.floor(u[0])); j = int(wp.floor(u[1])); k = int(wp.floor(u[2])); b1 = float(1e9); b2 = float(1e9); c = wp.vec3(0., 0., 0.); q = float(0.)
    for a in range(-1, 2):
        for b in range(-1, 2):
            for d in range(-1, 2):
                x = i + a; y = j + b; z = k + d; m = wp.vec3(float(x) + .1 + .8 * rnd(x, y, z, s), float(y) + .1 + .8 * rnd(x, y, z, s + 1), float(z) + .15 + .7 * rnd(x, y, z, s + 2)); l = wp.length(m - u)
                if l < b1: b2 = b1; b1 = l; c = m; q = rnd(x, y, z, s + 3)
                elif l < b2: b2 = l
    return wp.vec3(c[0] * cell, c[1] * cell, c[2] * cell * tall), wp.vec2((b2 - b1) * cell, q)


@wp.func
def soft(p: wp.vec3, s: int):
    i = int(wp.floor(p[0])); j = int(wp.floor(p[1])); k = int(wp.floor(p[2])); f = wp.vec3(p[0] - float(i), p[1] - float(j), p[2] - float(k)); u = wp.vec3(f[0] * f[0] * (3. - 2. * f[0]), f[1] * f[1] * (3. - 2. * f[1]), f[2] * f[2] * (3. - 2. * f[2])); r = float(0.)
    for q in range(8):
        x = q & 1; y = (q >> 1) & 1; z = q >> 2; r = r + rnd(i + x, j + y, k + z, s) * (u[0] if x == 1 else 1. - u[0]) * (u[1] if y == 1 else 1. - u[1]) * (u[2] if z == 1 else 1. - u[2])
    return r * 2. - 1.


@wp.func
def out(h: Lev, nz: Lev, p: wp.vec3): return (p[2] - bil(h, p[0], p[1])) * bil(nz, p[0], p[1])


@wp.kernel
def carve(f: wp.array3d(dtype=float), h: Lev, nz: Lev, o: wp.vec3, d: float, M: wp.mat33, Mi: wp.mat33):
    i, j, k = wp.tid(); p = o + wp.vec3(float(i), float(j), float(k)) * d; S = out(h, nz, p)
    if S > 3. or S < -16.: f[i, j, k] = wp.clamp(S + .6, -3., 3.); return
    w = M * (p + wp.vec3(soft(p / 19., 71), soft(p / 19., 72), soft(p / 19., 73)) * 2.2 + wp.vec3(soft(p / 5., 74), soft(p / 5., 75), soft(p / 5., 76)) * .45)
    c1, e1 = block(w, 15., 1.9, 11); a = c1 + (w - c1) * .30; m = a + (w - a) * .52; c2, e2 = block(m, 6.2, 1.7, 23); b = c2 + (m - c2) * .34; m2 = b + (w - b) * .30; c3, e3 = block(m2, 2.5, 1.35, 37); g = c3 + (m2 - c3) * .42
    V = out(h, nz, p + Mi * (g - w)); V = V + (e1[1] - .5) * 3.0 + (e2[1] - .5) * 1.9 + (e3[1] - .5) * .7 + 1.7 * wp.exp(-e1[0] / .55) + .9 * wp.exp(-e2[0] / .35) + .16 * soft(p / 1.6, 79) + .08 * soft(p / .8, 80)
    f[i, j, k] = wp.clamp(wp.max(S + .6, V + 1.5), -3., 3.)


def rot(ax, deg): t = np.radians(deg); c, s = np.cos(t), np.sin(t); return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax]


def main(cell=.5, lev='hero'):
    t0 = time.time(); x0, y0, d, nx, ny = grid(lev); z = np.load(f'{DATA}/{lev}.npy').astype(np.float32); bare = np.load(f'{DATA}/{lev}_bare.npy'); snow = np.load(f'{DATA}/cover_{lev}.npz')['snow']; name = 'rocks' if lev == 'hero' else f'rocks_{lev}'
    if lev == 'peak': X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); bare = bare * np.clip((300 - np.hypot(X - SUMMIT[0], (Y - SUMMIT[1]) * .9)) / 30, 0, 1)
    zs = gaussian_filter(z, 2.4); gy, gx = np.gradient(zs, d); nz = (1 / np.sqrt(1 + gx * gx + gy * gy)).astype(np.float32); rocky = np.clip(gaussian_filter((np.maximum(bare, 1 - snow) > .5).astype(np.float32), 1.2), 0, 1); near = gaussian_filter(maximum_filter((bare > .25).astype(np.float32), 25), 9)
    dip = (4.8 * np.clip((rocky - .25) / .5, 0, 1) * np.clip(near * 1.6 - .3, 0, 1)).astype(np.float32); by_ = np.minimum(np.minimum(np.arange(nx)[None], nx - 1 - np.arange(nx)[None]), np.minimum(np.arange(ny)[:, None], ny - 1 - np.arange(ny)[:, None])) * d; dip *= np.clip((by_ - .05 * nx * d - 2) / 6, 0, 1).astype(np.float32); np.save(f'{DATA}/{lev}_dip.npy', dip)

    def pack(a): L = Lev(); L.h = wp.array(a, dtype=float, device=dev); L.x0, L.y0, L.d, L.on = x0, y0, d, 1; return L

    h, n_ = pack(z), pack(nz); M = rot('x', 13) @ rot('y', -9) @ rot('z', 34); V, F, count = [], [], 0; T = 48.; m = int(T / cell) + 1; s = int(T / d)
    for by in range(0, ny - s + 1, s):
        for bx in range(0, nx - s + 1, s):
            tile = dip[by:by + s + 2, bx:bx + s + 2]
            if tile.max() < .5: continue
            zz = z[by:by + s + 2, bx:bx + s + 2]; lo = np.floor(zz.min()) - 9; k = int((zz.max() + 2 - lo) / cell) + 2; o = np.array([x0 + bx * d, y0 + by * d, lo]); f = wp.zeros((m, m, k), dtype=float, device=dev)
            wp.launch(carve, (m, m, k), [f, h, n_, wp.vec3(*o), cell, wp.mat33(*M.ravel()), wp.mat33(*M.T.ravel())], device=dev); v, t = wp.MarchingCubes.extract_surface_marching_cubes(f, threshold=0.); v = v.numpy(); t = t.numpy().reshape(-1, 3)
            if len(t) == 0: continue
            v = v * cell + o; V.append(v.astype(np.float32)); F.append(t.astype(np.int64) + count); count += len(v)
    V = np.vstack(V); F = np.vstack(F)
    # weld the tiles together
    key = np.round(V / .004).astype(np.int64); key = (key[:, 0] - key[:, 0].min()) * 4_000_003 * 1_000_003 + (key[:, 1] - key[:, 1].min()) * 1_000_003 + key[:, 2] - key[:, 2].min(); _, first, inv = np.unique(key, return_index=True, return_inverse=True); V = V[first]; F = inv.ravel()[F].astype(np.int32); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    # nothing that stays buried under the snow
    i = np.clip(((V[:, 0] - x0) / d - .5).round().astype(int), 0, nx - 1); j = np.clip(((V[:, 1] - y0) / d - .5).round().astype(int), 0, ny - 1); deep = V[:, 2] < z[j, i] - dip[j, i] - 1.5; F = F[~deep[F].all(1)]; edge = (V[:, 0] < x0 + .05 * nx * d + 4) | (V[:, 0] > x0 + .95 * nx * d - 4) | (V[:, 1] < y0 + .05 * nx * d + 4) | (V[:, 1] > y0 + ny * d - .05 * nx * d - 4); F = F[~edge[F].any(1)]; used = np.zeros(len(V), bool); used[F] = True; new = np.cumsum(used) - 1; V, F = V[used], new[F].astype(np.int32)
    lift = V[:, 2] - z[j, i][used]; np.savez(f'{DATA}/{name}.npz', V=V, F=F); print(f'rock: {len(V)/1e6:.2f} M points, {len(F)/1e6:.2f} M triangles, highest above the old surface {np.percentile(lift, 99.9):.2f} m, {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': kv = dict(a.split('=') for a in sys.argv[1:]); main(float(kv.get('cell', .5)), kv.get('lev', 'hero'))
