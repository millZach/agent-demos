"""The tooth of rock on the very summit that the last corner of the silk is caught on. It stands through a small tear in the cloth.
build() writes data/rocks_horn.npz. A broken tooth: big flat faces, cracked into blocks as large as those of the summit under it (rocks.py), always inwards. Its top is what is left where two slabs
have broken away (BROKEN): a stump cut off at a slant, with a lower ledge beside it. Nowhere wider than the room the hanging cloth leaves, so the cloth around it stays clear."""
from functools import lru_cache
import numpy as np
from layout import *
from noise import gnoise

# Its outline in metres from the place where the cloth is held: height, then how far it reaches to the two sides across the pull, with the pull and against it. It leans back a little against the pull, that is why the cloth stays on it.
SHAPE = np.array([(-23, 4.2, 5.0, 4.6, 4.2), (-19, 5.2, 6.4, 5.8, 4.8), (-16, 5.9, 6.2, 6.2, 4.7), (-14, 5.7, 5.6, 6.0, 4.3), (-12, 4.8, 4.8, 5.5, 3.6), (-9, 3.8, 3.7, 4.7, 2.9), (-5, 3.1, 3.0, 3.6, 2.35), (-1, 2.55, 2.60, 2.7, 1.80), (1.3, 2.00, 2.10, 1.9, 1.25), (2.5, 1.50, 1.60, 1.3, .98), (3.2, 1.15, 1.05, .9, .82), (3.9, .85, .55, .6, .66), (5.2, .60, .25, .3, .45), (9.2, 1.00, -.56, .10, .28)], float); FOOT, TOP = SHAPE[0, 0], SHAPE[-1, 0]

# The two pieces that are left standing on top: flat faces, each (direction in degrees: 0 to the right across the pull, 90 with it, 180 left, 270 towards the camera; reach at the height of the cloth, 4.8 m; how much less for every metre higher)
# and the broken surfaces that end them above: (height over the middle of the tooth, slope to the right, slope with the pull)
BROKEN = [dict(sides=((4, 1.05, .05), (-46, 1.04, .10), (-92, .80, .08), (-146, .84, .10), (170, .68, .02), (124, .70, .07), (62, .84, .06)), ends=((7.70, 1.35, .10), (9.55, -.80, -.25), (8.30, .30, -.30), (9.4, .1, 1.6))),
          dict(sides=((8, .99, .10), (-60, .94, .16), (-104, .76, .12), (-158, .60, .14), (176, .56, .10), (128, .60, .14), (58, .78, .12)), ends=((6.55, .30, .50), (7.05, -.55, -.40)))]


@lru_cache(1)
def place():
    from silks import summit, BAND
    az = np.radians(BAND['az']); return summit(), np.array([np.sin(az), np.cos(az)])


def middle(h): a, b, c, e = (np.interp(h, SHAPE[:, 0], SHAPE[:, k]) for k in (1, 2, 3, 4)); return (a - b) / 2, (c - e) / 2, (a + b) / 2, (c + e) / 2


@lru_cache(1)
def room():
    """How far the hanging cloth is from the middle, by height (every metre) and direction (every 15 degrees). Only below the tear."""
    S, d = place(); P = np.load(f'{DATA}/silk_band.npz')['X'][:320].reshape(-1, 3).astype(np.float64) - S; u, v, h = P[:, 0] * d[1] - P[:, 1] * d[0], P[:, 0] * d[0] + P[:, 1] * d[1], P[:, 2]; mu, mv, _, _ = middle(h); k = (h > FOOT - 1) & (h < -4.5) & (np.hypot(u - mu, v - mv) < 16); o = np.full((26, 24), 40.); i = np.floor(h[k] - FOOT + 1).astype(int); j = np.floor((np.arctan2(v - mv, u - mu)[k] + np.pi) / (np.pi / 12)).astype(int) % 24; np.minimum.at(o, (np.clip(i, 0, 25), j), np.hypot(u - mu, v - mv)[k])
    o = np.minimum.reduce([o, np.roll(o, 1, 1), np.roll(o, -1, 1)]); return np.minimum(o, np.minimum(np.vstack([o[1:], o[-1:]]), np.vstack([o[:1], o[:-1]])))


def width(h, a):
    """Reach at height h in direction a (0: across the pull, a quarter turn: with it)."""
    _, _, ru, rv = middle(h); r = ((np.abs(np.cos(a)) / ru)**2.6 + (np.abs(np.sin(a)) / rv)**2.6)**(-1 / 2.6); i = np.clip(h - FOOT + .5, 0, 24.99); j = (a + np.pi) / (np.pi / 12) - .5; i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int); f, g, R = i - i0, j - j0, room(); q = (R[i0, j0 % 24] * (1 - g) + R[i0, (j0 + 1) % 24] * g) * (1 - f) + (R[i0 + 1, j0 % 24] * (1 - g) + R[i0 + 1, (j0 + 1) % 24] * g) * f; return np.where(h < -5, np.minimum(r, q - .4 + 40 * np.clip((h + 6.5) / 1.5, 0, 1)), r)


def stump(h, a):
    """Reach of the pieces left standing on top, from the same middle as width()."""
    mu, mv, _, _ = middle(h); best = np.zeros_like(h)
    for p in BROKEN:
        r = np.full_like(h, 9.)
        for deg, reach, less in p['sides']: t = np.radians(deg); c = np.cos(a - t); q = reach - less * (h - 4.8) - (mu * np.cos(t) + mv * np.sin(t)); r = np.where(c > 1e-3, np.minimum(r, np.maximum(q, 0) / np.maximum(c, 1e-3)), np.where(q < 0, 0, r))
        for top, su, sv in p['ends']: k = -(su * np.cos(a) + sv * np.sin(a)); q = top + su * mu + sv * mv - h; r = np.where(k > 1e-3, np.minimum(r, np.maximum(q, 0) / np.maximum(k, 1e-3)), np.where(q < 0, 0, r))
        best = np.maximum(best, r)
    return best


def tear(P, extra=0.):
    """0 where the cloth has torn around the rock, 1 where it is whole; also the direction seen from the rock and how far the cloth is from it."""
    S, d = place(); x, y, h = P[..., 0] - S[0], P[..., 1] - S[1], P[..., 2] - S[2]; mu, mv, _, _ = middle(h); u, v = x * d[1] - y * d[0] - mu, x * d[0] + y * d[1] - mv; a = np.arctan2(v, u); q = np.hypot(u, v) - np.maximum(width(h, a), stump(h, a) * ((h > .5) & (h < TOP))) - .05 - .75 * np.clip(np.sin(a), 0, 1)**8 * (h < 7) - .14 * gnoise((a * 2.1).astype(np.float32), (0 * a + .4).astype(np.float32), 611) - extra; east = np.arctan2(u * -d[0] + v * d[1], u * d[1] + v * d[0]); return np.where((h < FOOT) | (h > TOP), 1., np.clip(q / .16 + .5, 0, 1)), east, q


def blocks(P, cell, tall, seed):
    """Distance to the nearest crack and the number of the block a point belongs to."""
    u = P / (cell * np.array([1, 1, tall])); b = np.floor(u); one, two, num = np.full(len(P), 1e9), np.full(len(P), 1e9), np.zeros(len(P)); rnd = lambda c, s: np.modf(np.abs(np.sin(c @ np.array([127.1, 311.7, 74.7]) + 53.3 * s + seed) * 43758.5453))[0]
    for i in range(-1, 2):
        for j in range(-1, 2):
            for k in range(-1, 2): c = b + [i, j, k]; l = np.linalg.norm(c + .1 + .8 * np.stack([rnd(c, 1), rnd(c, 2), rnd(c, 3)], 1) - u, axis=1); new = l < one; two = np.where(new, one, np.minimum(two, l)); num = np.where(new, rnd(c, 4), num); one = np.where(new, l, one)
    return (two - one) * cell, num


def form(seed=9, nt=480, nz=900):
    from rocks import rot
    S, d = place(); a = (np.linspace(-np.pi, np.pi, nt, endpoint=False)[None] * np.ones((nz, 1))).ravel(); h = (np.linspace(FOOT, TOP, nz)[:, None] * np.ones(nt)).ravel(); mu, mv, _, _ = middle(h); r = width(h, a); from scipy.ndimage import gaussian_filter; r = np.where(h < -4, np.minimum(r, gaussian_filter(r.reshape(nz, nt), (12, 14), mode=('nearest', 'wrap')).ravel()), r); g = np.random.default_rng(seed)
    for k in range(13):          # the big flat faces where slabs have fallen away
        a1 = -np.pi + (k + g.uniform(-.3, .3)) * 2 * np.pi * 5 / 13; h1 = g.uniform(-15, 4); nz_ = g.uniform(-.06, .34); reach = float(width(np.array([h1]), np.array([(a1 + np.pi) % (2 * np.pi) - np.pi]))[0]) * g.uniform(.74, .92); c = np.cos(a - a1); low = np.clip((h - h1 + g.uniform(4, 9) + g.uniform(-1, 1) * 2.4 * np.sin(a - a1)) / 2.6, 0, 1); r = np.where(c > .15, r + low * (np.minimum(r, np.maximum((reach - nz_ * (h - h1)) / np.maximum(c, .15), np.interp(h, (-6, -1, 3), (.50, .74, .88)) * r)) - r), r)          # each runs out below, none ends in a shelf
    top_ = stump(h, a) * np.clip((h - .5) / 1.5, 0, 1); high = np.clip((h - 1.5) / 2., 0, 1); r = np.maximum(r, top_)
    P = lambda r: np.stack([S[0] + (mu + r * np.cos(a)) * d[1] + (mv + r * np.sin(a)) * d[0], S[1] - (mu + r * np.cos(a)) * d[0] + (mv + r * np.sin(a)) * d[1], S[2] + h], 1)
    p = P(r); n = lambda w, k: gnoise((p[:, 0] / w + 3.1 * k + p[:, 2] / w * .6).astype(np.float32), (p[:, 1] / w - p[:, 2] / w * .8).astype(np.float32), 640 + k); w = (p + 7.3 * seed + np.stack([n(5., 1), n(5., 2), n(5., 3)], 1) * .8) @ (rot('x', 17) @ rot('y', -14) @ rot('z', 34)).T; cut = np.zeros(len(p))
    for cell, tall, deep, crack, wide, seed in ((6.2, 1.8, 1.5, .70, .28, 11), (2.6, 1.9, .70, .26, .14, 23), (1.05, 1.5, .14, .05, .06, 37)): e, q = blocks(w, cell, tall, seed); cut += deep * q**1.2 + crack * np.exp(-e / wide) * np.clip(.55 + 1.1 * n(3.1, 7), 0, 1)
    r = np.where(r > .02, np.maximum(r - cut * np.clip(r / 4.2, .12, .75) * (1 - .25 * high) - (.05 + .08 * high) * np.abs(n(.45, 4)) - .09 * high * np.abs(n(1.1, 6)) - .025 * np.abs(n(.17, 5)), .02), 0.); last = np.nonzero((r.reshape(nz, nt) > .05).any(1))[0].max(); V = P(r); V[(last + 1) * nt:] = V[last * nt:(last + 1) * nt].mean(0)
    i = (np.arange(nz - 1)[:, None] * nt + np.arange(nt)[None]).ravel(); j = (np.arange(nz - 1)[:, None] * nt + (np.arange(nt)[None] + 1) % nt).ravel(); F = np.vstack([np.stack([i, j, j + nt], 1), np.stack([i, j + nt, i + nt], 1)]); return V.astype(np.float32), F.astype(np.int32)


def build(seed=9): V, F = form(seed); np.savez(f'{DATA}/rocks_horn.npz', V=V, F=F); print(f'tooth on the summit: {len(V)/1e3:.0f} k points, tip {V[:, 2].max():.1f} m, {2*float(middle(.5)[2]):.1f} m wide where the cloth hangs', flush=True)

if __name__ == '__main__': build()
