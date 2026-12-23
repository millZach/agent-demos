"""Folds of the skin as a height function of (adult-space point, normal, bone weights): coarse part for the mesh, fine part for the 4K map."""
import numpy as np
DIG = ['thumb', 'index', 'middle', 'ring', 'little']


def sm(x, lo=0., hi=1.):
    x = np.clip((x - lo) / (hi - lo), 0, 1); return x * x * (3 - 2 * x)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def smooth_line(pts):
    p = np.array(pts, float)
    for _ in range(3):
        r = [p[0]]
        for s, t in zip(p[:-1], p[1:]): r += [.75 * s + .25 * t, .25 * s + .75 * t]
        p = np.array(r + [p[-1]])
    return p


def poly(pts, q, far=6.):
    p = smooth_line(pts); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; best = np.full(len(q), 1e3); at = np.zeros(len(q))
    lo = p.min(0) - far; hi = p.max(0) + far; ix = np.where(((q > lo) & (q < hi)).all(1))[0]; Q = q[ix]; b = best[ix]; aa = at[ix]
    for k in range(len(p) - 1):
        t = p[k + 1] - p[k]; u = np.clip((Q - p[k]) @ t / (t @ t), 0, 1); d = np.linalg.norm(Q - p[k] - u[:, None] * t, axis=1); m = d < b
        b[m] = d[m]; aa[m] = (s[k] + u * (s[k + 1] - s[k]))[m] / s[-1]
    best[ix] = b; at[ix] = aa; return best, at


PALM_LINES = [([(47, 69), (36, 73), (21, 79), (6, 85), (-6, 93), (-13, 103)], .62), ([(-42, 77), (-29, 76), (-12, 71), (5, 64), (20, 55), (29, 46)], .58),
              ([(-42, 75), (-29, 69), (-17, 57), (-8, 42), (-4, 26), (-8, 9)], .70), ([(12, 18), (10, 34), (6, 50)], .16), ([(26, 60), (19, 66), (12, 75)], .16),
              ([(-20, 74), (-9, 62), (2, 55)], .14), ([(-26, 1), (-10, -3), (8, -3), (25, 1)], .40), ([(-24, -8), (0, -12), (22, -8)], .20)]


def relief(v, N, WT, S, fine):
    """S: dict(head, tail, axes, chains). fine False: soft wide forms (millimetres). fine True: narrow lines."""
    n = len(v); amp = np.zeros(n, np.float32); cre = np.zeros(n, np.float32); knuck = np.zeros(n, np.float32); rng = np.random.default_rng(8); head, tail, AX, chains = S['head'], S['tail'], S['axes'], S['chains']
    palmside = sm(-N[:, 2], .05, .5); fing = 1 - WT[:, [1, 2, 3, 6, 10, 14, 18]].sum(1); PALM = palmside * (1 - sm(fing, .55, .95)); st = [amp, cre, knuck]

    def g(d, wd, am, mask):                                       # wd: fine line half width; the coarse form is wider and shallower
        if fine: h = np.exp(-(d / (wd * .62)) ** 2) * .72 + .28 * np.exp(-np.abs(d) / (wd * .9)); st[0] -= (am * .62 * h * mask).astype(np.float32)
        else: h = np.exp(-(d / (wd * 2.1)) ** 2); st[0] -= am * .55 * h * mask; st[0] += .20 * am * np.exp(-((np.abs(d) - 4.4 * wd) / (2.4 * wd)) ** 2) * mask
        st[1] = np.maximum(st[1], np.exp(-(d / (1.25 * wd)) ** 2) * mask * np.minimum(1, am / .55)).astype(np.float32)
    wob = .35 * np.sin(v[:, 0] * .31 + 2) + .3 * np.sin(v[:, 1] * .53 + 1) + .16 * np.sin(v[:, 0] * 1.3 + v[:, 1] * .9)
    for pts, am in PALM_LINES:
        d, t = poly(pts, v[:, :2]); brk = .62 + .24 * np.sin(t * 17 + am * 90) + .14 * np.sin(t * 41 + am * 50)
        g(np.abs(d) + wob * .5 * (d < 1e2), .85, am * brk, PALM * sm(t, 0, .10) * sm(1 - t, 0, .16))
    if fine:                                                      # many faint lines across the palm
        for k in range(90):
            c = np.array([rng.uniform(-36, 36), rng.uniform(6, 92)]); a = rng.normal(.5 if c[0] < 0 else -.45, .55); L = rng.uniform(5, 17); dr = np.array([np.cos(a), np.sin(a)]); mid = c + rng.normal(0, 1.2, 2)
            d, t = poly([c - dr * L / 2, mid, c + dr * L / 2], v[:, :2], 2.5); g(d, rng.uniform(.30, .6), rng.uniform(.09, .24), PALM * sm(t, 0, .3) * sm(1 - t, 0, .3))
    for d in DIG:
        ch = chains[d]; r0 = {'little': .82, 'thumb': 1.1}.get(d, 1.)
        for j, b in enumerate(ch[1:], 1):
            p = head[b]; axis = unit(unit(tail[b] - head[b]) + unit(tail[b - 1] - head[b - 1])); q = v - p; s = q @ axis; q = q - np.outer(s, axis); rad = np.linalg.norm(q, axis=1)
            c = (q @ AX[b][:, 2]) / np.maximum(rad, 1e-6); lat = (q @ AX[b][:, 0]) / np.maximum(rad, 1e-6); ph = rng.uniform(0, 6)
            own = ((WT[:, b] + WT[:, b - 1]) > .6) & (np.abs(s) < 30); w1 = .45 * np.sin(lat * 3 + ph) + .22 * np.sin(lat * 9 + 2 * ph)
            if j >= 2:
                m = own * sm(-c, .12, .62); last = j == len(ch) - 1
                for off, am in ([(-.6, .52)] if last else [(-1.7, .52), (1.5, .38)]): g(s - off * r0 - w1 * .9 + 1.4 * lat ** 2 + .35 * np.sin(lat * 13 + off), .62, am * (.75 + .3 * np.sin(lat * 5 + ph + off)), m)
                if fine:
                    for k in range(5): g(s - rng.uniform(-6, 6) - w1 * rng.uniform(.4, 1.4) + rng.uniform(.4, 1.8) * lat ** 2, .40, rng.uniform(.07, .16), m * sm(rng.uniform(.4, .8) - np.abs(lat - rng.uniform(-.5, .5)), 0, .4))
                m = own * sm(c, .30, .75); knuck = np.maximum(knuck, own * sm(c, .1, .8) * np.exp(-(s / 6.5) ** 2))
                if fine:                                          # the oval of small wrinkles over the joint
                    for k, off in enumerate(np.linspace(-5.4, 5.2, 9) if not last else np.linspace(-2.6, 2.4, 5)):
                        a = (.62 if not last else .40) * np.exp(-(off / (4.2 if not last else 2.2)) ** 2) * rng.uniform(.7, 1.2); bow = .55 * off * lat ** 2 * 1.5
                        z = s - off * r0 + bow + .55 * np.sin(lat * 4.2 + ph + k * 2.1) + .25 * np.sin(lat * 11 + k * 3.3); cx = rng.uniform(-.22, .22)
                        g(z, .40, a, m * sm(rng.uniform(.55, .95) - np.abs(lat - cx), 0., .35) * (.55 + .45 * np.sin(lat * 7 + k * 1.7 + ph)))
                    for k in range(8):                            # short lengthwise crossings
                        x0 = rng.uniform(-.6, .6); g((lat - x0) * rad - .25 * s * np.sign(x0) + .3 * np.sin(s + k), .30, rng.uniform(.10, .22), m * sm(5.5 - np.abs(s + rng.uniform(-1.5, 1.5)), 0, 3) * (not last))
                else: st[0] += .30 * np.exp(-((np.abs(s) - 4.5) / 2.6) ** 2) * m * (not last)
            elif d != 'thumb':
                dd = np.sqrt(s ** 2 + (lat * rad) ** 2); dm = sm(N[:, 2], .3, .8); knuck = np.maximum(knuck, dm * np.exp(-(dd / 11) ** 2))
                if not fine:
                    st[0] -= 1.05 * r0 * np.exp(-(dd / 4.6) ** 2) * dm; st[0] += .75 * np.exp(-((s - 16) / 10) ** 2) * own * sm(c, -.2, .6); st[0] += .7 * np.exp(-((s + 24) / 16) ** 2) * dm * own
                m = own * sm(-c, .10, .58); sb = {'index': 21, 'middle': 22, 'ring': 27, 'little': 25}[d]
                g(s - sb - w1 + 1.7 * lat ** 2, .8, .46, m)
                if d in ('middle', 'ring'): g(s - sb - 3.5 + w1, .7, .26, m)
                if fine:
                    for k in range(5): g(s - rng.uniform(-7, 7) - 1.2 * np.sin(lat * 3 + k), .35, .05, own * dm * sm(.7 - np.abs(lat - rng.uniform(-.3, .3)), 0, .4))
            else:
                g(s + 1 - w1 + 1.5 * lat ** 2, .8, .34, own * sm(-c, .1, .55)); knuck = np.maximum(knuck, own * sm(c, .1, .8) * np.exp(-(s / 9) ** 2))
    return st[0], st[1], knuck, PALM, palmside, fing


def ridges(v, N, WT, S):
    """dermal ridges: (phase in mm, strength)"""
    n = len(v); palmside = sm(-N[:, 2], .0, .4); ph = v[:, 1] * .75 + v[:, 0] * .55 + 5 * np.sin(v[:, 0] * .06 + 1) + 4 * np.sin(v[:, 1] * .07); am = palmside.copy()
    for d in DIG:
        ch = S['chains'][d]; b = ch[-1]; A = S['axes'][b]; q = v - S['head'][b]; L = np.linalg.norm(S['tail'][b] - S['head'][b]); loc = q @ A; m = sm(WT[:, ch[1:]].sum(1), .6, .95); side = sm(-loc[:, 2] / np.maximum(np.hypot(loc[:, 0], loc[:, 2]), 1e-6), -.25, .25)
        tr = loc[:, 1] + .12 * loc[:, 0] ** 2 / 4; core = np.hypot(loc[:, 0] * 1.15, (loc[:, 1] - .62 * L) * np.where(loc[:, 1] > .62 * L, .8, .45)); k = sm(loc[:, 1], .1 * L, .42 * L)
        ph = np.where(m > .5, tr * (1 - k) - core * k, ph); am = am * (1 - m) + m * side
    return ph, am
