"""opens the crown of an old sequoia: ragged instead of round. Whole pockets of leaves are missing (limbs and sky show), what stays is smaller and uneven, and sprays hang out of the lower edges.
    q = airy(q, seed)      q = dict of boughs as in green_crown.foliage: pos, R (third column = direction of growth), scl, idx, tint, brown
Works on numbers only, inside and outside Blender."""
import numpy as np
from green_mesh import nrm
UP = np.array([0, 0, 1.])


def field(p, cell, seed):
    """smooth noise in space, about -1..1, pockets of about `cell` metres"""
    g = np.random.default_rng(seed); a = p / cell + g.uniform(0, 1, 3); i = np.floor(a).astype(np.int64); f = a - i; f = f * f * (3 - 2 * f); i = i - i.min(0); n = i.max(0) + 2; L = g.uniform(-1, 1, n); r = 0.
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1): r = r + L[i[:, 0] + x, i[:, 1] + y, i[:, 2] + z] * (f[:, 0] if x else 1 - f[:, 0]) * (f[:, 1] if y else 1 - f[:, 1]) * (f[:, 2] if z else 1 - f[:, 2])
    return r * 1.7


def turned(o, g, wob=.6):
    """rotation with the third column o and the upper side of the bough upwards"""
    x = UP - o * (o @ UP)[:, None]; x = np.where(np.linalg.norm(x, axis=1, keepdims=True) < .08, np.array([1., 0, 0]), x); x = nrm(x - o * (x * o).sum(1, keepdims=True)); y = np.cross(o, x); a = g.normal(0, wob, len(o)); return np.stack([x * np.cos(a)[:, None] + y * np.sin(a)[:, None], y * np.cos(a)[:, None] - x * np.sin(a)[:, None], o], -1)


def airy(q, seed=0, bare=.30, hang=.55, size=.84, cell=2.7, droop=.55, src=False):
    """bare = share of the boughs that go, hang = hanging sprays per bough that stays, size = how much smaller the boughs are"""
    g = np.random.default_rng(seed + 4400); pos, R, s = np.asarray(q['pos'], float), np.asarray(q['R'], float), np.asarray(q['scl'], float); o = R[:, :, 2]; m = pos + o * (s * .55)[:, None]; k = np.array([1, 1, .72])
    f = .62 * field(m * k, cell, seed + 1) + .42 * field(m * k, cell * .46, seed + 2) + .10 * g.normal(0, 1, len(m)); stay = f > np.quantile(f, bare); edge = np.clip((np.quantile(f, bare + .30) - f) / (np.quantile(f, bare + .30) - np.quantile(f, bare)), 0, 1)          # 1 = right at a hole
    c = np.floor(m / 2.1 + g.uniform(0, 1, 3)).astype(np.int64); _, u = np.unique(c, axis=0, return_inverse=True); u = u.ravel(); mid = np.stack([np.bincount(u, m[:, a]) for a in range(3)], 1) / np.bincount(u)[:, None]; low = np.clip((mid[u] - m)[:, 2] / .8, -1, 1); out = nrm((m - mid[u]) * [1, 1, .2] + 1e-6)          # low = under the middle of its own clump
    d = droop * g.random(len(m)) ** 1.3 * (.55 + .45 * low + .5 * edge); o2 = nrm(o * [1, 1, .85] - UP * d[:, None] * 1.3 + g.normal(0, .16, o.shape)); s2 = s * size * np.exp(g.normal(0, .20, len(m))) * (1 - .22 * edge)
    P = [pos]; O = [o2]; S = [s2]; K = [np.where(stay)[0]]; r = g.random(len(m)); h = np.where(stay & (r < np.clip(hang * (.75 + .65 * low + .7 * edge), 0, .97)))[0]                          # hanging ends: longer than wide, straight down or nearly so, at the lower side and round the holes
    base = pos[h] + o2[h] * (s2[h] * g.uniform(.45, .95, len(h)))[:, None]; dn = nrm(out[h] * g.uniform(.05, .55, (len(h), 1)) + o2[h] * [.35, .35, 0] - UP * g.uniform(.55, 1.2, (len(h), 1)) + g.normal(0, .10, (len(h), 3))); P.append(base); O.append(dn); S.append(s[h] * size * g.uniform(.48, .86, len(h)))
    i = np.concatenate([K[0], h]); P = np.concatenate([P[0][K[0]], P[1]]); O = np.concatenate([O[0][K[0]], O[1]]); S = np.concatenate([S[0][K[0]], S[1]]); n = len(i); hg = np.arange(n) >= len(K[0]); t = np.asarray(q['tint'], float)[i] + g.normal(0, .10, n) + .16 * field(m * k, 3.4, seed + 3)[i] - .06 * hg
    out_ = dict(src=i) if src else {}
    return dict(out_, pos=P, R=turned(O, g), scl=S, idx=np.where(hg, g.integers(0, 6, n), np.asarray(q['idx'])[i]), tint=t, brown=np.maximum(np.asarray(q['brown'], float)[i] * ~hg, (g.random(n) < .010) * 1.))


def crown_top(q):
    """height of the highest leaves"""
    z = np.asarray(q['pos'], float)[:, 2] + np.asarray(q['R'], float)[:, 2, 2] * np.asarray(q['scl'], float); return float(np.sort(z)[-3])


if __name__ == '__main__':
    import green_crown as K
    for n in ('today', 'made0', 'made1'): q = K.load(n)['bough']; a = airy(q, 3); print(n, len(q['pos']), '->', len(a['pos']), 'size', np.percentile(q['scl'], [5, 50, 95]).round(2), np.percentile(a['scl'], [5, 50, 95]).round(2), 'down', round(float((a['R'][:, 2, 2] < -.4).mean()), 2), {k: (v.shape, bool(np.isfinite(v).all())) for k, v in a.items()}, 'orthogonal', float(np.abs(np.einsum('nji,njk->nik', a['R'], a['R']) - np.eye(3)).max()))


def shade(q, deep=1.5, reach=7.):
    """boughs deep inside a crown get darker leaves (in the photographs a tenth of the points inside the outline is nearly black). Looks from every bough outwards and up: the more boughs lie in that way, the darker. q = boughs in the tree's own place (stem at 0, 0) -> new tints"""
    p = np.asarray(q['pos'], np.float32) + np.asarray(q['R'], np.float32)[:, :, 2] * (np.asarray(q['scl'], np.float32) * .45)[:, None]; r = np.maximum(np.hypot(p[:, 0], p[:, 1]), .3); u = np.stack([p[:, 0] / r * .62, p[:, 1] / r * .62 - .25, np.full(len(p), .62, np.float32)], 1); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.asarray(q['scl'], np.float32) * .42 + .22; n = np.zeros(len(p), np.float32); o = np.argsort(p[:, 2]); z = p[o, 2]
    for i in range(0, len(p), 400):
        j = o[i:i + 400]; k = o[np.searchsorted(z, p[j, 2].min() - .5):np.searchsorted(z, p[j, 2].max() + reach)]; d = p[k][None] - p[j][:, None]; s = np.einsum('ijk,ik->ij', d, u[j]); e = np.sqrt(np.maximum((d * d).sum(2) - s * s, 0)); n[j] = ((s > .5) & (s < reach) & (e < w[k][None])).sum(1)
    k = np.clip((n - 1.) / 5., 0, 1); k = k * k * (3 - 2 * k); print('inside the crown:', round(float((k > .5).mean()), 2), 'of', len(p), 'boughs darker', flush=True); return np.asarray(q['tint'], float) - deep * k
