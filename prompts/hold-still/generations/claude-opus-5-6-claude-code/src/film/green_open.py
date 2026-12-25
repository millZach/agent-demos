"""opens the crown of today where the photographs show it open: the dead spike stands free between the domes, and bare limbs and sky show between 50 and 68 m on the south side"""
import numpy as np, film
from green_mesh import nrm
FOOT, TIP, LEAN = 78.6, 84.6, (.10, -.05)          # the spike: from, to (m), how far its tip leans (m, east and north)


def axis(z):
    """middle line of the spike"""
    k = np.clip((np.asarray(z, float) - FOOT) / (TIP - FOOT), 0, 1.2); return np.stack([LEAN[0] * k ** 3, LEAN[1] * k ** 3, np.asarray(z, float)], -1)


def pixel(p, eye, yaw, pit, lens, w=2560, h=1440):
    a, b = np.radians(yaw), np.radians(pit); f = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)]); r = np.array([np.cos(a), -np.sin(a), 0]); u = np.cross(r, f); d = np.asarray(p, float) - eye; s = lens / 36 * w; z = d @ f; return np.stack([w / 2 + d @ r / z * s, h / 2 - d @ u / z * s], -1), z


def keep(q, seed=4, thin=False):
    """mask of the boughs that stay"""
    p = np.asarray(q['pos'], float) + np.asarray(q['R'], float)[:, :, 2] * (np.asarray(q['scl'], float) * .45)[:, None]; size = np.asarray(q['scl'], float); ok = np.ones(len(p), bool); near = np.hypot(p[:, 0] - .3, p[:, 1] - .05) < 2.3; az = np.degrees(np.arctan2(p[:, 0], p[:, 1])) % 360; front = np.abs((az - 181 + 180) % 360 - 180) < 62; hi = p[:, 2] > TIP - 4.6; ok &= ~(near & hi)
    for t in (42.6, 43.2, 43.9):                                          # what covers the free part of the spike in the last seconds, in front of it or behind
        e, yaw, pit, lens = film.camera(t); S = axis(np.linspace(TIP - 4.0, TIP + 3.5, 40)); a, za = pixel(S, e, yaw, pit, lens); b, zb = pixel(p, e, yaw, pit, lens); m = zb / (lens / 36 * 2560); d = np.linalg.norm(b[:, None] - a[None], axis=2).min(1) * m; d = np.minimum(d, np.linalg.norm(b[:, None] - pixel(axis(np.linspace(TIP + .8, TIP + 4., 12)), e, yaw, pit, lens)[0][None], axis=2).min(1) * m - 1.1); cut = d < .50 * size + np.where(zb < za.mean(), .75, .55); ok &= ~cut
    g = np.random.default_rng(seed); K = g.normal(0, 1, (9, 3)); K = nrm(K) * g.uniform(.55, 1.5, 9)[:, None]; n = sum(np.sin(p @ k + f) for k, f in zip(K, g.uniform(0, 6.283, 9))) / 9 ** .5; w = np.interp(p[:, 2], [46, 50, 53, 64, 68, 71], [0, .7, 1, 1, .7, 0]) * np.interp(np.abs((az - 181 + 180) % 360 - 180), [0, 45, 80], [1, 1, 0]); r = np.hypot(p[:, 0], p[:, 1]); w = w * np.interp(r, [7.5, 9.5], [1, 0]); ok &= ~(n > 1.25 - 1.10 * w) if thin else True          # whole clumps go, not single leaves; the outer ends of the limbs keep theirs, a long limb without leaves looks like a hoop
    return ok


def free_wood(s):
    """thin live wood around the spike and in the line of sight to its free part goes with the leaves"""
    v, f = np.asarray(s['v'], float), s['f']; bad = (np.hypot(v[:, 0], v[:, 1]) < 2.4) & (v[:, 2] > TIP - 4.6); q = np.where((v[:, 2] > 55) & ~bad)[0]
    for t in (42.6, 43.2, 43.9):
        e, yaw, pit, lens = film.camera(t); a, _ = pixel(axis(np.linspace(TIP - 4.0, TIP + 3.5, 40)), e, yaw, pit, lens); b, zb = pixel(v[q], e, yaw, pit, lens); d = np.linalg.norm(b[:, None] - a[None], axis=2).min(1) * zb / (lens / 36 * 2560); bad[q[d < .8]] = True
    k = ~bad[f].any(1); return dict(v=s['v'], f=f[k], c=s['c'])


def way(az, P, n=60):
    """a bent way from points (metres outside the bark at 40 m, height)"""
    P = np.asarray(P, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, u[-1], n); q = np.stack([np.interp(t, u, P[:, k]) for k in (0, 1)], 1); k = np.exp(-.5 * (np.arange(-8, 9) / 3.2) ** 2); k /= k.sum(); q = np.stack([np.convolve(np.pad(q[:, i], 8, mode='reflect', reflect_type='odd'), k, 'valid') for i in (0, 1)], 1); a = np.radians(az) + .035 * np.sin(t * 1.1); r = 2.32 + q[:, 0]; return np.stack([np.sin(a) * r, np.cos(a) * r, q[:, 1] + .05 * np.sin(t * 2.3)], 1)


# the two limbs one knows our tree by, seen from the south on its right side (photograph of 2013): a thick short stub in its bark at 42 m, torn off blunt, and under it a thinner pale one that goes out, bends up and ends behind leaves. Numbers = places in green_today.old_limbs
BENT = {1: way(93, [(-.9, 41.3), (.1, 41.5), (.9, 41.8), (1.7, 42.5), (2.4, 43.5), (2.95, 44.6)]), 2: way(99, [(-.7, 36.6), (.15, 36.9), (.75, 37.7), (1.2, 38.8), (1.4, 40.0), (1.35, 41.3), (1.2, 42.4)])}


def seen(q):
    """mask of the boughs that do not hide these two limbs from the last camera"""
    p = np.asarray(q['pos'], float) + np.asarray(q['R'], float)[:, :, 2] * (np.asarray(q['scl'], float) * .45)[:, None]; size = np.asarray(q['scl'], float); ok = np.ones(len(p), bool)
    for j, W in BENT.items():
        W = W[8:] if j == 1 else W[8:46]; ok &= np.linalg.norm(p[:, None] - W[None], axis=2).min(1) > .45 * size + (.75 if j == 1 else .5)
        for t in (42.2, 43.0, 43.9): e, yaw, pit, lens = film.camera(t); a, za = pixel(W, e, yaw, pit, lens); b, zb = pixel(p, e, yaw, pit, lens); m = zb / (lens / 36 * 2560); D = np.linalg.norm(b[:, None] - a[None], axis=2) * m[:, None]; ok &= ~((D < .42 * size[:, None] + (.62 if j == 1 else .40)) & (zb[:, None] < za[None] + 1.2)).any(1)
    return ok


def spike():
    """the dead top: silver, split, with a torn end and a few short side prongs. two soups as in green_today.old_limbs"""
    import green_dead as DW
    g = np.random.default_rng(275); z = np.linspace(FOOT, TIP, 60); w = axis(z); w[:, :2] += .03 * np.stack([np.sin(z * 1.9), np.cos(z * 1.4 + 1)], 1) * np.linspace(0, 1, 60)[:, None]; u = np.linspace(0, 1, 60); r = (np.interp(z, [78.6, 80, 82, 83, 84, 84.6], [.62, .53, .37, .28, .20, .13])) * (1 + .05 * np.sin(u * 23) + .04 * np.sin(u * 51)); P = [DW.log(w, r, 700, 90, .04, .10, 7., 1.3, .10, [], None, None, None, 'torn', 2.6), DW.needles_of_wood(w[-1], nrm(w[-1] - w[-4]), r[-1], g, 26, .9)]
    for k, a, e, l in ((26, 95, 35, .9), (33, 265, 20, .7), (40, 120, 48, .8), (47, 250, 42, .55), (30, 185, 28, .5)): a, e = np.radians(a), np.radians(e); d = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); r2 = r[k] * .30; P.append(DW.log(DW.crooked(w[k] + d * r[k] * .5, d, l, g, .12, 24), r2 * np.linspace(1.15, .4, 24), 710 + k, 20, .04, .1, 6., 1., .08, [], None, None, None, 'torn', 2.))
    return P


if __name__ == '__main__':
    import sys; import green_crown as K
    q = K.load('today')['bough']; k = keep(q); e, yaw, pit, lens = film.camera(43.9); print('boughs', len(k), 'stay', int(k.sum()), 'highest', np.round(np.sort(q['pos'][:, 2])[-5:], 1), 'spike pixels', pixel(axis([FOOT, TIP - 4, TIP]), e, yaw, pit, lens)[0].round(0).tolist(), 'stem top', pixel([[0, 0, 83.8]], e, yaw, pit, lens)[0].round(0).tolist(), 'radius_today', film.radius_today(np.array([76., 78, 80, 82, 83, 84])).round(2)); p = q['pos']; b, _ = pixel(p, e, yaw, pit, lens); i = np.argsort(b[:, 1])[:3]; print('highest in the picture', p[i].round(1).tolist(), b[i].round(0).tolist())
