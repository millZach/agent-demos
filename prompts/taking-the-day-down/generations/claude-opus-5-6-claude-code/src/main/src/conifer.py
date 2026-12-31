"""My own conifers: trunk, whorls of drooping branches with side twigs. Height 1, foot at the origin."""
import numpy as np


def conifer(seed, whorls=27, slim=1., close=False):
    """Returns points, triangles, and per point: how far out on the branch (0 at the trunk). close: for trees that stand right before us."""
    if close: return fir(seed, slim)
    r = np.random.default_rng(seed); V, F, O = [], [], []; n = 0

    def add(p, f, o):
        nonlocal n; V.append(np.asarray(p, np.float32)); F.append(np.asarray(f, np.int32) + n); O.append(np.asarray(o, np.float32)); n += len(p)

    k = 6; a = np.arange(k) * 2 * np.pi / k; zs = np.array([-.04, .25, .6, .97]); rs = np.array([.0125, .0095, .0055, .001]); bend = r.normal(0, .012, 2); add([(q * np.cos(t) + bend[0] * z * z, q * np.sin(t) + bend[1] * z * z, z) for z, q in zip(zs, rs) for t in a], [f for i in range(3) for j in range(k) for f in ((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k), (i * k + j, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))], np.zeros(4 * k))
    gap = r.uniform(0, 2 * np.pi)
    for w in range(whorls):
        t = .07 + .915 * (w + r.uniform(-.3, .3)) / whorls; t = min(max(t, .05), .985); L0 = .5 * slim * (.36 * (1 - t)**.82 + .018) * (.72 if w < 2 else 1); m = int(round(8 - 3.4 * t)); turn = r.uniform(0, 2 * np.pi)
        for b in range(m):
            th = turn + b * 2 * np.pi / m + r.normal(0, .16); L = L0 * r.uniform(.66, 1.22) * (1 - .22 * max(0, np.cos(th - gap)))
            if r.random() < .05: continue
            d = np.array([np.cos(th), np.sin(th), 0.]); s = np.array([-d[1], d[0], 0.]); up = np.array([0, 0, 1.]); el = np.interp(t, [0, .5, .85, 1], [-.50, -.30, .10, .9]) + r.normal(0, .09); base = np.array([bend[0] * t * t, bend[1] * t * t, t]); q = np.array([0, .35, .7, 1.])
            P = base + (d * np.cos(el) + up * np.sin(el)) * (q * L)[:, None] + up * (.16 * L * q**2.4 - .05 * L * np.sin(np.pi * q))[:, None]; wd = L * np.array([.05, .13, .10, .0]) + .0012
            for tilt in (r.uniform(.15, .5), -r.uniform(.5, .95)):                       # two blades, so a branch has body from every side
                e = s * np.cos(tilt) + up * np.sin(tilt); add(np.vstack([P - e * wd[:, None], P + e * wd[:, None]]), [f for i in range(3) for f in ((i, i + 1, i + 5), (i, i + 5, i + 4))], np.r_[q, q])
            for side in (-1, 1):
                for u in (.30, .52, .74):
                    c = np.array([np.interp(u, q, P[:, j]) for j in range(3)]); l = L * (.46 - .34 * u) * r.uniform(.7, 1.3); g = d * .62 * l + s * side * .80 * l - up * l * r.uniform(.10, .42); h = d * .10 * L; add([c - h * .8, c + h * .8, c + g], [(0, 1, 2)], [u, u, 1.])
                    add([c - up * .035 * L, c + up * .045 * L, c + g * .9 - up * .1 * l], [(0, 1, 2)], [u, u, 1.])
    return np.vstack(V), np.vstack(F), np.concatenate(O)


def fir(seed, slim=1., whorls=50):
    """The same tree with every twig on it."""
    r = np.random.default_rng(seed); k = 10; a = np.arange(k) * 2 * np.pi / k; zs = np.array([-.04, .1, .3, .55, .8, .985]); rs = np.array([.0135, .0115, .0090, .0062, .0033, .0006]); bend = r.normal(0, .010, 2); up = np.array([0, 0, 1.])
    V = [np.array([(q * np.cos(t) + bend[0] * z * z, q * np.sin(t) + bend[1] * z * z, z) for z, q in zip(zs, rs) for t in a], np.float32)]; F = [np.array([f for i in range(len(zs) - 1) for j in range(k) for f in ((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k), (i * k + j, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))], np.int32)]; O = [np.zeros(len(V[0]), np.float32)]; n = len(V[0]); gap = r.uniform(0, 2 * np.pi)

    def leaf(c, g, w, o):          # many slender twigs at once: base, two sides, tip
        nonlocal n; m = len(c); l = np.linalg.norm(g, axis=1, keepdims=True); e = np.cross(g, up + r.normal(0, .45, (m, 3))); e /= np.linalg.norm(e, axis=1, keepdims=True); mid = c + g * .45 - up * .05 * l; V.append(np.stack([c, mid - e * w[:, None], c + g - up * .10 * l, mid + e * w[:, None]], 1).reshape(-1, 3).astype(np.float32)); i = np.arange(m)[:, None] * 4 + n; F.append(np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]).astype(np.int32)); O.append(np.stack([o, np.minimum(o + .25, 1), np.ones(m), np.minimum(o + .25, 1)], 1).ravel().astype(np.float32)); n += 4 * m

    for w in range(whorls):
        t = min(max(.055 + .935 * (w + r.uniform(-.35, .35)) / whorls, .045), .988); L0 = .5 * slim * (.375 * (1 - t)**.80 + .014) * (.70 if w < 3 else 1); m = int(round(9 - 4 * t))
        for b in range(m):
            if r.random() < .06: continue
            th = r.uniform(0, 2 * np.pi) if r.random() < .25 else (b + .5 * (w % 2) + r.normal(0, .12)) * 2 * np.pi / m + w * .7; L = L0 * r.uniform(.60, 1.20) * (1 - .20 * max(0, np.cos(th - gap))); d = np.array([np.cos(th), np.sin(th), 0.]); s = np.array([-d[1], d[0], 0.]); el = np.interp(t, [0, .5, .85, 1], [-.52, -.30, .12, .95]) + r.normal(0, .10); base = np.array([bend[0] * t * t, bend[1] * t * t, t])
            axis = lambda q: base + (d * np.cos(el) + up * np.sin(el)) * (q * L)[:, None] + up * (.20 * L * q**2.4 - .07 * L * np.sin(np.pi * q))[:, None]; q = np.linspace(0, .86, 7); P = axis(q); leaf(P[:-1], (P[1:] - P[:-1]) * 1.5, np.full(6, .018 * L + .0004), q[:-1])
            u = np.repeat(np.linspace(.12, .97, 13), 2) + r.uniform(-.03, .03, 26); side = np.tile([-1., 1.], 13); l = L * (.40 * (1 - u)**.75 + .075) * r.uniform(.7, 1.3, 26); c = axis(u); g = (d * .62 + s * side[:, None] * .78) * l[:, None] - up * (l * r.uniform(.12, .55, 26))[:, None]; leaf(c, g, l * .105, u)
            for f_, k_ in ((.42, 1.), (.70, .7)): leaf(c + g * f_, (d * .85 - s * side[:, None] * .30) * (l * .46 * k_)[:, None] - up * (l * .22)[:, None], l * .062, np.minimum(u + .2, 1)); leaf(c + g * f_, (d * .10 + s * side[:, None] * .95) * (l * .36 * k_)[:, None] - up * (l * .28)[:, None], l * .055, np.minimum(u + .2, 1))
            u = np.linspace(.2, .92, 9) + r.uniform(-.03, .03, 9); l = L * (.26 * (1 - u) + .06) * r.uniform(.6, 1.3, 9); leaf(axis(u), d * (l * .35)[:, None] + s * (l * r.normal(0, .3, 9))[:, None] - up * (l * .95)[:, None], l * .13, u * .8)          # they hang down in curtains
    return np.vstack(V), np.vstack(F), np.concatenate(O)


KINDS = [dict(seed=11), dict(seed=12, slim=.86), dict(seed=13, whorls=31), dict(seed=14, slim=1.16, whorls=24), dict(seed=15, slim=.72, whorls=29), dict(seed=16), dict(seed=17, slim=1.02, whorls=22), dict(seed=18, slim=1.05, close=True)]
