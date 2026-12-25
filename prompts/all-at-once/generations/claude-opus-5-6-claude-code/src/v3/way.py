"""How the drops travel, only numpy: from the resting place into the air and into the one. Used by shot_film.py and by the collision check way_check.py"""
import numpy as np, math
import plan as PL
def flow(P, t, a=.022):
    """slow air: neighbours are carried the same way, so they never drift into each other"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; return a * np.stack([np.sin(.9 * y + 1.3 * z + .62 * t) + .5 * np.sin(1.7 * z - .41 * t + 2.), np.sin(.8 * x + 1.1 * z + .53 * t + 1.) + .5 * np.sin(1.5 * x + .37 * t), .9 * np.sin(.9 * x + .7 * y + .58 * t + 4.)], 1)
def around(P, k, TR, a=1.22, b=1.75):
    """what would go through a trunk flows around it: the ring from 0 to b radii is squeezed into a to b"""
    for x, y, r in TR:
        vx, vy = P[:, 0] - x, P[:, 1] - y; dd = np.hypot(vx, vy); i = np.nonzero(dd < b * r)[0]
        if len(i): e = np.maximum(dd[i], 1e-4); n = r * (a + (b - a) * (e / (b * r)) ** 1.6); n = np.maximum(n, e); g = (1 + (n / e - 1) * k[i]); P[i, 0], P[i, 1] = x + vx[i] * g, y + vy[i] * g
    return P
def places(t, W):
    """places and radii without the first drop's own story"""
    rest, r0, air, r1, ls, fs, ONE = (W[k] for k in ("rest", "r0", "air", "r1", "ls", "fs", "ONE")); u = PL.sm5(0, 1, np.clip((t - ls) / 2.6, 0, 1)); P = rest + (air - rest) * u[:, None]; P[:, 2] += .12 * np.sin(np.pi * u) * (air[:, 2] - rest[:, 2] > .2); k = u * (1 - PL.sm(0, 1, (t - fs) / .8)); P += k[:, None] * flow(air, t); R = r0 + (r1 - r0) * PL.sm(.1, .95, u)
    f = np.clip((t - fs) / 2.3, 0, 1); s = 1 - f ** 2.4; a = .95 * (1 - s) ** 2.; v = P - ONE; c, w = np.cos(a), np.sin(a); v = np.stack([c * v[:, 0] - w * v[:, 1], w * v[:, 0] + c * v[:, 1], v[:, 2]], 1); P = np.where((f > 0)[:, None], ONE + v * s[:, None], P); P = around(P, PL.sm(0, .18, u), W['TREES']); return P, R * np.where(f > 0, np.clip(s * 1.25, 0, 1) ** .55, 1.)
