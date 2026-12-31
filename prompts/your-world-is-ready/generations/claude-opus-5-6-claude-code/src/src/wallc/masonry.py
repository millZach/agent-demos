"""Rubble walls and flagstones as fine height fields (plain python): stones with chipped edges, mortar between them."""
import numpy as np

from wallc import sdf


def masonry(rng, w, h, step=.009, course=(.12, .25), ratio=(.8, 2.6), gap=.014, deep=.030, rough=.010, warp=.035, tilt=.03, hole=None, edge=.020, seed=0, sand=.004):
    """grid over 0..w, 0..h. Returns V [u, v, out], faces, tone (one number per stone), mortar 0..1, wet hint"""
    nu, nv = int(w / step) + 1, int(h / step) + 1
    U, W = np.meshgrid(np.linspace(0, w, nu), np.linspace(0, h, nv), indexing="ij")
    P = np.stack([U, W, 0 * U + seed * 3.7], -1).reshape(-1, 3)
    a = P[:, 0] + warp * sdf.fbm(P, 1.9, 3 + seed, 3) + .010 * sdf.fbm(P, 9, 8 + seed, 2)
    b = P[:, 1] + warp * sdf.fbm(P, 1.7, 13 + seed, 3) + .010 * sdf.fbm(P, 9, 18 + seed, 2)
    zs = [-.3]
    while zs[-1] < h + .3:
        zs.append(zs[-1] + rng.uniform(*course))
    zs = np.array(zs)
    j = np.clip(np.searchsorted(zs, b, side="right") - 1, 0, len(zs) - 2)
    lo, hi = np.empty(len(P)), np.empty(len(P))
    tone, dep, tx, tz = (np.empty(len(P)) for _ in range(4))
    for k in range(len(zs) - 1):
        m = j == k
        if not m.any():
            continue
        c = zs[k + 1] - zs[k]
        xs = [-.4 - rng.uniform(0, .3)]
        while xs[-1] < w + .4:
            xs.append(xs[-1] + c * rng.uniform(*ratio))
        xs = np.array(xs)
        i = np.clip(np.searchsorted(xs, a[m], side="right") - 1, 0, len(xs) - 2)
        lo[m], hi[m] = xs[i], xs[i + 1]
        n = len(xs)
        tone[m] = rng.random(n)[i]
        dep[m] = rng.normal(0, .010, n)[i]
        tx[m], tz[m] = rng.normal(0, tilt, n)[i], rng.normal(0, tilt, n)[i]
    cx, cz = (lo + hi) / 2, (zs[j] + zs[j + 1]) / 2
    ax, az = (hi - lo) / 2 - gap / 2, (zs[j + 1] - zs[j]) / 2 - gap / 2
    r = np.minimum(.035, np.minimum(ax, az) * .8)
    qx, qz = np.abs(a - cx) - ax + r, np.abs(b - cz) - az + r
    d = -(np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r)        # > 0 inside the stone
    d = d + .007 * sdf.fbm(P, 22, 5 + seed, 3)
    k = sdf.ss(0, edge, d) ** .7
    face = dep + tx * (a - cx) + tz * (b - cz) + rough * sdf.fbm(P + tone[:, None] * 9, 5.5, 21 + seed, 5, .55) + rough * .25 * sdf.fbm(P, 60, 25 + seed, 2)
    chip = np.clip(sdf.fbm(P + tone[:, None] * 5, 9, 31 + seed, 3) - .32, 0, 1) * .05
    face = face - chip
    mort = -deep + sand * 2 * sdf.fbm(P, 12, 41 + seed, 3) + sand * sdf.fbm(P, 70, 44 + seed, 2)
    z = mort * (1 - k) + np.maximum(face, mort + .003) * k
    V = np.c_[P[:, :2], z]
    F = sdf.grid_faces(nu, nv)
    if hole is not None:
        x0, x1, z0, z1 = hole
        c = V[F].mean(1)
        F = F[~((c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > z0) & (c[:, 1] < z1))]
    return V, F, tone, 1 - k
