"""Every hair, in head space (units, see shape.py). No Blender in here. A set = dict(P (hairs, points, 3), r (hairs, points) radius, tone (hairs,) 0 to 1).
Weightless: no hair falls. Each lock leaves the skin along the way it was brushed, then follows a slow, swirling current of air and its own bend."""
import os
import numpy as np
from scipy.spatial import cKDTree
import shape, paint, place
from shape import EX, LZ, LY

ss = paint.ss
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def sample(v, f, w, n, r):
    a, b, c, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]], v[f[:, 3]]; A = np.linalg.norm(np.cross(c - a, d - b), axis=1) * .5 * w[f].mean(1); k = r.choice(len(f), n, p=A / A.sum()); s, t = r.random((2, n, 1)); P = (a[k] * (1 - s) + b[k] * s) * (1 - t) + (d[k] * (1 - s) + c[k] * s) * t
    q = f[k]; near = q[np.arange(n), np.argmin(np.linalg.norm(v[q] - P[:, None], axis=2), axis=1)]; return P, near


def push(P, gap):
    """nothing goes into the head"""
    T = shape.tab(); q = P.reshape(-1, 3).copy(); gap = np.broadcast_to(gap, P.shape[:-1]).ravel(); close = np.flatnonzero((np.abs(q[:, 0]) < 95) & (q[:, 1] > -180) & (q[:, 1] < 55) & (q[:, 2] > -180) & (q[:, 2] < 130)); d = shape.at(q[close], T); bad = close[d < gap[close]]; db = d[d < gap[close]]
    if len(bad):
        b = q[bad]; e = .4; g = np.stack([shape.at(b + np.eye(3)[i] * e, T) - shape.at(b - np.eye(3)[i] * e, T) for i in range(3)], 1); q[bad] = b + unit(g) * (gap[bad] - db)[:, None]
    return q.reshape(P.shape)


def spread(P, n):
    """n of these points, as far from each other as they can be"""
    keep = [0]; D = np.linalg.norm(P - P[0], axis=1)
    for _ in range(n - 1):
        k = int(D.argmax()); keep.append(k); D = np.minimum(D, np.linalg.norm(P - P[k], axis=1))
    return np.array(keep)


def current(P, waves):
    """a slow swirling flow without sources: sum of plane waves, each across its own way"""
    k, e, ph, w = waves; return np.einsum("...j,j,jc->...c", np.cos(P @ k.T + ph), w, e)


def waves(r, n, lo, hi):
    k = unit(r.normal(size=(n, 3))); e = unit(np.cross(k, r.normal(size=(n, 3)))); lam = r.uniform(lo, hi, n); return k * (2 * np.pi / lam)[:, None], e, r.uniform(0, 6.28, n), np.sqrt(lam / hi) * 1.5 / np.sqrt(n)


BUBBLE = place.back(np.array([[0, 0., 0]]))[0]; EYE = place.back(np.array([[.1306, -.3437, -.0413]]))[0]      # bubble and camera, seen from her head


def keep_clear(q, r=66.):
    """hair stays out of the bubble, and out of the space in front of her face"""
    d = q - BUBBLE; n = np.linalg.norm(d, axis=-1, keepdims=True); q = q + unit(d) * np.maximum(r - n, 0)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]; front = ss(-6, 26, y); e = np.sqrt((x / 74) ** 2 + ((z + 14) / 88) ** 2); k = front * np.clip(1.06 - e, 0, .5); d = unit(np.stack([x + .1, 0 * x, .7 * (z + 14)], -1)); q = q + d * (k * 34)[..., None] - np.stack([0 * x, 6 * k, 0 * x], -1); over = np.maximum(q[..., 1] - 36, 0); return q - np.stack([0 * x, over * .5, 0 * x], -1)


def steer(q, d, st, gap):
    """one step along d that stays out of the bubble, off her face and out of her head"""
    q2 = keep_clear(q + d * st[:, None]); q2 = push(q2[:, None], np.broadcast_to(gap, len(q))[:, None])[:, 0]; d = unit(q2 - q); return q + d * st[:, None], d


def locks(v, f, N, dens, pts=42, seed=3, F=38, sub=15):
    """Long hair without weight. F big locks leave her head, each on its own large soft arc; in each of them about a dozen thin ones swim together, part of them drift off; single hairs keep more or less to their lock."""
    from scipy.ndimage import gaussian_filter1d as gf
    r = np.random.default_rng(seed); LN = lambda q: q[:, 2] - np.interp(paint.angle(q), *paint.LINE); C = np.array([0, -60., 14.]); rimv = LN(v) + 6.0 * paint.noise(v * .13, 61, 2); dens = dens * (.05 * ss(-10, -2, rimv) + .30 * ss(-5, 3, rimv) + .65 * ss(-1, 8, rimv)) + 1e-9; S0, si = sample(v, f, dens, 9000, r)

    def comb(G, Ng):                                                                                   # the way it was brushed: parted on her left, back from the face, down at the nape
        x, y, z = G.T; side = np.tanh((x + 15 + .10 * (y + 20)) / 9.); top = ss(18, 74, z) * ss(-120, -30, y); low = ss(24, -34, z); fore = ss(-34, 6, y); sg = np.sign(x); c = np.stack([side * (.35 + .95 * top) + .35 * sg * (1 - top), -(.95 - .55 * top * fore), .10 * top - .62 * low], 1); c -= (c * Ng).sum(1)[:, None] * Ng; return unit(c + r.normal(0, .10, c.shape))
    # the big locks: most of them fan out beside and above her, across our view, where they catch the planet's light
    k = spread(S0, F); c = S0[k]
    for _ in range(8): a = cKDTree(c).query(S0)[1]; c = np.array([S0[a == i].mean(0) if (a == i).any() else c[i] for i in range(F)])
    k = cKDTree(S0).query(c)[1]; FG, fN = S0[k], N[si[k]]; L = r.uniform(170, 340, F); st = L / (pts - 1); own = unit(r.normal(size=(F, 3))) * .55; own[:, 1] *= .4; ax_ = r.normal(0, .55, (F, 3)); ax_[:, 1] += np.where(r.random(F) < .5, -1, 1) * 1.15; axis = unit(ax_); R0, wl, ph = r.uniform(38, 74, F), r.uniform(240, 400, F), r.uniform(0, 6.28, F); W1 = waves(r, 9, 240, 440); fc = comb(FG, fN); d = unit(fc * .8 + fN * .5); FP = np.zeros((F, pts, 3)); FP[:, 0] = q = FG
    for i in range(1, pts):
        run = st * i; far = np.linalg.norm(q - C, axis=1); rad = unit((q - C) * [1, .5, 1]); hold = np.exp(-run / 18.)[:, None]; w = np.interp(far, [80, 125, 180, 235], [1.0, .75, .05, -.9])[:, None]; want = unit(rad * w + own * (1 - .6 * hold) + fc * .8 * hold + current(q, W1) * .25 * (1 - hold)); relax = np.interp(run, [0, 40, 110, 170], [26, 36, 80, 130]); a = (1 - np.exp(-st / relax))[:, None]; d = unit(d * (1 - a) + want * a); d = unit(d + np.cross(axis, d) * (st * np.sin(6.283 * run / wl + ph) / R0 * ss(12, 60, run))[:, None]); q, d = steer(q, d, st, np.minimum(4 + .2 * run, 18.)); FP[:, i] = q
    FP[:, 1:] = gf(FP, 1.6, axis=1, mode="nearest")[:, 1:]; FT = unit(np.gradient(FP, axis=1)); e = np.zeros_like(FP); u = unit(np.cross(FT[:, 0], r.normal(size=(F, 3))))
    for i in range(pts): u = unit(u - FT[:, i] * (u * FT[:, i]).sum(1)[:, None]); e[:, i] = u
    e2 = np.cross(FT, e)
    # the thin locks
    K = F * sub; k = spread(S0, K); G, Ng = S0[k], N[si[k]]; fi = cKDTree(FG).query(G + r.normal(0, 3.5, G.shape))[1]; ln = r.uniform(.80, 1.06, K); short = r.random(K) < .10; ln[short] *= r.uniform(.4, .7, short.sum()); stray = r.random(K) < .34; wF = r.uniform(6.0, 14, F)[fi] * np.where(stray, 2.6, 1.); an, rd = r.uniform(0, 6.28, K), np.sqrt(r.random(K)); tw = r.uniform(-2.2, 2.2, F)[fi]; b1, b2 = r.uniform(-1, 1, (2, K)); q1, q2 = r.uniform(0, 6.28, (2, K)); sF = st[fi] * ln; flat = r.uniform(.50, 1.0, F)[fi]
    d = unit(comb(G, Ng) * .95 + Ng * r.uniform(.18, .40, K)[:, None]); P = np.zeros((K, pts, 3)); P[:, 0] = q = G.copy()
    for i in range(1, pts):
        s = i / (pts - 1); run = sF * i; j = np.minimum(i * ln, pts - 1); j0 = np.minimum(j.astype(int), pts - 2); m = (j - j0)[:, None]; at_ = lambda A: A[fi, j0] * (1 - m) + A[fi, j0 + 1] * m; w = wF * np.interp(s, [0, .3, .7, 1], [1.3, 1.0, .85, 1.0]) * np.where(stray, .4 + 1.6 * s, 1.); o1 = w * rd * np.cos(an + tw * s) + (4 + 21 * s) * b1 * np.sin(5.0 * s + q1) * np.where(stray, 2.2, .8); o2 = (w * rd * np.sin(an + tw * s) + (4 + 21 * s) * b2 * np.sin(5.6 * s + q2) * np.where(stray, 2.2, .8)) * flat
        goal = at_(FP) + at_(e) * o1[:, None] + at_(e2) * o2[:, None]; want = unit(at_(FT) + (goal - q) / 44.); relax = np.interp(run, [0, 25, 70], [30, 22, 18]); a = (1 - np.exp(-sF / relax))[:, None]; d = unit(d * (1 - a) + want * a); q, d = steer(q, d, sF, np.minimum(2.0 + .17 * run, 12.0)); P[:, i] = q
    P[:, 1:] = gf(P, 1.3, axis=1, mode="nearest")[:, 1:]; la = sF * (pts - 1)
    return P, fi, la


DO = __file__[:-7] + "hairdo.npz"


def floating(*a, **k):
    """every hair of the big mass, along the thin locks that lie fixed in hairdo.npz (the hairdo of the approved still): hair_mass.py. Returns the hairs and the locks they follow"""
    import hair_mass
    return hair_mass.floating(*a, **k)


def wisps(*a, **k):
    """the strands before her face: hair_mass.py, along the ways below. by_hand is their first version; the single hairs still come from it"""
    import hair_mass
    return hair_mass.wisps(*a, **k)


STRANDS = [([(-50, -18, 68), (-66, 8, 54), (-64, 30, 26), (-50, 40, -4), (-45, 44, -28), (-55, 44, -50), (-73, 37, -64), (-85, 30, -86), (-77, 26, -108), (-62, 28, -120)], 84, 1.15), ([(-54, -24, 56), (-78, 6, 38), (-84, 24, 6), (-69, 37, -18), (-60, 41, -42), (-71, 36, -68), (-98, 24, -80), (-116, 10, -70)], 40, 1.0),
           ([(-20, -12, 86), (-25, 14, 84), (-35, 34, 66), (-37, 42, 46), (-28, 45, 30), (-21, 46, 19), (-26, 46, 9)], 46, .9), ([(32, -14, 82), (42, 14, 80), (47, 33, 62), (57, 38, 44), (61, 35, 24), (55, 38, 4), (61, 37, -14), (80, 27, -30), (96, 20, -28)], 26, .9),
           ([(57, -22, 50), (75, 4, 38), (80, 20, 12), (67, 33, -12), (60, 38, -36), (69, 33, -60), (92, 20, -76), (110, 8, -70)], 34, 1.0), ([(5, -10, 88), (10, 16, 88), (17, 37, 72), (11, 46, 55), (0, 49, 43), (-3, 49, 32), (4, 49, 24)], 14, .7), ([(42, -18, 78), (60, 10, 82), (82, 26, 64), (92, 30, 38), (86, 30, 14), (99, 27, -10), (122, 16, -20)], 46, 1.2),
           ([(-34, -16, 82), (-44, 12, 84), (-58, 30, 68), (-58, 38, 50), (-49, 41, 38), (-53, 38, 22), (-70, 28, 14)], 18, .8)]


def by_hand(v, f, N, seed=12, singles=70):
    """a few thin strands that drift before her forehead, brow and cheeks, drawn by hand in head space, and single hairs that go their own way"""
    from scipy.interpolate import CubicSpline
    r = np.random.default_rng(seed); H, R, Tn = [], [], []; t = np.linspace(0, 1, 40)
    for q, n, wd in STRANDS:
        q = np.array(q, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; c = CubicSpline(s, q)
        for k in range(n):
            e = r.uniform(.50, 1.0) if k > 3 else 1.; p = c(t * e * s[-1]); o = unit(r.normal(size=3)); o2 = unit(r.normal(size=3)); a = r.random() ** .8 * wd * (4.2 if r.random() < .13 else 1.); f_ = r.uniform(2, 6.5); g_ = r.random() * 6; p = p + o * (a * (.55 + .9 * np.sin(r.uniform(1.6, 4.4) * t * e + r.uniform(0, 6.3)) + 1.3 * t ** 2))[:, None] + o2 * ((np.sin(t * f_ + g_) - np.sin(g_)) * ss(0, .5, t) * r.uniform(.8, 3.8))[:, None]; H.append(p); R.append(.040 * r.uniform(.8, 1.2) * (1 - .7 * ss(.6, 1, t))); Tn.append(np.clip(.45 + .15 * r.normal(), 0, 1))
    h = v[:, 2] - np.interp(paint.angle(v), *paint.LINE); ok = np.flatnonzero((h > 0) & (h < 26) & (v[:, 1] > -52) & (v[:, 2] > -10)); i = r.choice(ok, singles); q = v[i]; sg = np.sign(q[:, 0] + r.normal(0, 14, singles)); d = unit(N[i] * .6 + np.stack([sg * r.uniform(.1, .9, singles), r.uniform(-.2, .8, singles), r.uniform(-.3, .8, singles)], 1)); ax = unit(r.normal(size=(singles, 3)) + [0, 1.0, 0] * np.where(r.random((singles, 1)) < .5, -1, 1)); L = r.uniform(70, 190, singles); k0, wl, ph = 1 / r.uniform(26, 70, singles), r.uniform(80, 220, singles), r.uniform(0, 6.28, singles); st = L / 39; P1 = np.zeros((singles, 40, 3)); P1[:, 0] = q
    for j in range(1, 40): run = st * j; d = unit(d + np.cross(ax, d) * (st * k0 * np.sin(6.283 * run / wl + ph))[:, None] + r.normal(0, .015, (singles, 3))); q2 = push((q + d * st[:, None])[:, None], np.minimum(1 + .2 * run, 7)[:, None])[:, 0]; e = q2 - BUBBLE; m = np.linalg.norm(e, axis=1, keepdims=True); q2 = q2 + unit(e) * np.maximum(62 - m, 0); d = unit(q2 - q); q = q + d * st[:, None]; P1[:, j] = q
    P = np.concatenate([np.array(H), P1]); R = np.concatenate([np.array(R), .036 * r.uniform(.8, 1.2, singles)[:, None] * (1 - .7 * ss(.6, 1, t))[None]]); Tn = np.r_[Tn, np.clip(.5 + .2 * r.normal(size=singles), 0, 1)]
    root = cKDTree(v).query(P[:, 0])[1]; k = (1 - ss(0, .16, t))[None, :, None]; P = P + (v[root] - N[root] * .6 - P[:, 0])[:, None] * k; P[:, 1:] = push(P[:, 1:], .8); return dict(P=P, r=R, tone=Tn)


def baby(v, f, N, seed=14, n=5000):
    """short soft hairs at the hairline. None grows more than 4 units below it: on the open forehead each of them reads as a scratch. The further down, the shorter, thinner and paler, with tips that fade out"""
    import hair_mass
    r = np.random.default_rng(seed); h = v[:, 2] - np.interp(paint.angle(v), *paint.LINE) + 1.6 * paint.noise(v * .2, 71, 2); w = np.exp(-((h - 2.5) / 3.8) ** 2) * ss(-4.0, -1.0, h) * (1 + 1.2 * ss(44, 60, np.abs(v[:, 0]))) * ss(-40, -14, v[:, 2]) * (np.abs(v[:, 0]) < 71) * (v[:, 1] > -62); R, ri = sample(v, f, w, n, r); Nn = N[ri]; pts = 9; h = h[ri]; below = np.clip(-h / 4, 0, 1)
    back = np.stack([.5 * np.tanh((R[:, 0] + 15) / 12), -.50 + 0 * R[:, 0], .62 + 0 * R[:, 0]], 1) + r.normal(0, .15, (n, 3)) + .45 * np.stack([paint.noise(R * .05, s, 2) for s in (51, 52, 53)], 1); back -= (back * Nn).sum(1)[:, None] * Nn; d = unit(unit(back) + Nn * r.uniform(.06, .30, n)[:, None]); L = np.minimum(r.gamma(2.6, 8.5, n) + 5, (10 + 5 * np.maximum(h, 0)) * r.uniform(.55, 1.0, n)) * (1 - .45 * below); b = r.normal(0, .035, (n, 3)) + .05 * np.stack([paint.noise(R * .07, s) for s in (54, 55, 56)], 1); P = np.zeros((n, pts, 3)); q = R - Nn * .4; P[:, 0] = q
    for i in range(1, pts): d = unit(d + b); q = q + d * (L / (pts - 1))[:, None]; P[:, i] = q
    P[:, 1:] = push(P[:, 1:], .4); keep = ~hair_mass.crosses(P, v, near=2.); return dict(P=P[keep], r=(.017 * (r.uniform(.6, 1.35, n) * (1 - .5 * below))[:, None] * (1 - .95 * np.linspace(0, 1, pts) ** 1.3)[None])[keep], tone=np.clip(.42 + .16 * r.normal(size=n) + .30 * np.exp(-np.maximum(h, 0) / 3.) + .45 * below, 0, 1)[keep])


def temple(v, f, N, scalp, seed=15, n=11000):
    """short combed hair at the temples and over the ears. It lies close to the head: without it a strip of bare scalp showed between her face and the floating locks, one straight bright line from temple to ear. It begins where her
    hair begins, never below. Its height comes from the smooth form (shape.at): laid on the nearest mesh point, many hairs bent at the same places and drew a small lattice"""
    import hair_mass
    r = np.random.default_rng(seed); a = paint.angle(v); h = v[:, 2] - np.interp(a, *paint.LINE) + 1.6 * paint.noise(v * .2, 71, 2); w = ss(.5, 7.0, h) * ss(42, 58, a) * ss(130, 104, a) * ss(66, 46, v[:, 2]) * (scalp > .02); R, ri = sample(v, f, w, n, r); T = shape.tab(); pts = 14

    def out(q):
        """how far these places are from her skin, and which way is out"""
        e = .5; g = np.stack([shape.at(q + np.eye(3)[i] * e, T) - shape.at(q - np.eye(3)[i] * e, T) for i in range(3)], 1); return shape.at(q, T), unit(g)
    want = np.stack([0 * R[:, 0], -1 + 0 * R[:, 0], .30 + .014 * (R[:, 2] - 8)], 1) + .55 * np.stack([paint.noise(R * .05, k, 2) for k in (74, 75, 76)], 1) + r.normal(0, .13, (n, 3)); L = r.uniform(15, 46, n); top = r.uniform(.8, 4.2, n) * np.where(r.random(n) < .12, 2.6, 1.); P = np.zeros((n, pts, 3)); q = R - N[ri] * .5; P[:, 0] = q; m = out(q)[1]
    for i in range(1, pts): s = i / (pts - 1); t = unit(want - (want * m).sum(1)[:, None] * m); q = q + t * (L / (pts - 1))[:, None]; d, m = out(q); q = q + m * (.25 + top * s ** 1.4 - d)[:, None]; P[:, i] = q
    P[:, 2:-1] = .5 * P[:, 2:-1] + .25 * (P[:, 1:-2] + P[:, 3:]); keep = ~hair_mass.crosses(P, v, near=2.); return dict(P=P[keep], r=(.036 * r.uniform(.7, 1.2, n)[:, None] * (1 - .75 * np.linspace(0, 1, pts) ** 3)[None])[keep], tone=np.clip(.40 + .15 * r.normal(size=n), 0, 1)[keep])


def relief(Q):
    """how far the uneven skin stands out from the smooth form at these places"""
    return paint.relief(shape.to_sym(np.ascontiguousarray(Q.reshape(-1, 3)))).reshape(Q.shape[:-1])


def brows(v, f, N, seed=5, n=1500):
    """single fine hairs that lie on the skin: upright at the inner end, then swept outwards; the upper rows lean down, the lower ones up, so that they meet along the ridge. A few stand apart."""
    r = np.random.default_rng(seed); w, u, e = paint.browmask(v); R, ri = sample(v, f, np.where(w > .02, w, 0), n, r); _, u, e = paint.browmask(R); sg = np.sign(R[:, 0]); Nn = N[ri]; pts = 8; t = np.linspace(0, 1, pts); stray = r.random(n) < .06
    up = np.interp(u, [-.10, .03, .12, .25, .45, .75, 1], [2.6, 1.7, 1.0, .52, .20, -.16, -.40]) - .40 * e * ss(.05, .4, u) + r.normal(0, .09, n) + stray * r.normal(0, .55, n); a = np.arctan(up); d = np.stack([sg * np.cos(a), -.10 * np.ones(n), np.sin(a)], 1); d -= (d * Nn).sum(1)[:, None] * Nn; d = unit(unit(d) + Nn * (r.uniform(.05, .20, n) + .25 * stray)[:, None])
    L = np.interp(u, [-.05, .1, .3, .75, 1], [3.6, 4.8, 6.4, 5.6, 3.8]) * r.uniform(.45, 1.08, n); P = np.zeros((n, pts, 3)); q = R - Nn * (.3 + relief(R))[:, None]; P[:, 0] = q; turn = r.normal(.045, .03, n)
    for i in range(1, pts): d = unit(d - Nn * .035 + np.stack([sg * turn, 0 * sg, -np.sign(up) * turn * 1.3], 1)); q = q + d * (L / (pts - 1))[:, None]; P[:, i] = q
    P[:, 1:] = push(P[:, 1:], .10); P = P + Nn[:, None] * relief(P)[..., None]; return dict(P=P, r=.033 * (r.uniform(.55, 1.15, n) * np.interp(u, [-.1, .15, .75, 1], [.62, 1, .95, .65]))[:, None] * (1 - .93 * t ** 1.35)[None], tone=np.clip(.42 + .22 * r.normal(size=n), 0, 1))


def lashes(seed=6):
    """single hairs from the front edge of the lid: first forwards and a little down, then in a curl upwards. They stand in tufts of two to five whose tips lean together, some more than others, with gaps between them: evenly spaced they look like a comb. In the middle they point at us and are short to the eye, towards the outer corner they fan out and can be seen one by one"""
    r = np.random.default_rng(seed); out, rad, ton = [], [], []; pts = 11; t = np.linspace(0, 1, pts); V = lambda k, d: float(shape.V_.get(k, d))
    for side in (1, -1):
        for upper, n, L0, G_ in ((True, int(V("LN", 275)), V("LL", 8.6), 31), (False, 66, 4.5, 15)):
            u = np.clip(np.linspace(.04, .985, n) + r.normal(0, .010, n), .035, .992); c = np.round(u * G_ + r.normal(0, .22, n)).astype(int); q = np.clip(c, 0, G_ + 1); mid = (np.arange(G_ + 2) + r.normal(0, .30, G_ + 2)) / G_; stick = r.uniform(.15, 1.15, G_ + 2)[q]; long_ = r.uniform(.72, 1.10, G_ + 2)[q]; lift = r.normal(0, .13, G_ + 2)[q]
            x = EX + shape.XI + (shape.XO - shape.XI) * u; z = paint._lids(x)[:, 0 if upper else 1]; X = x - EX; row = r.random(n); rr = shape.LID_R - .40 + .50 * row if upper else 13.25 + .22 * row; z0 = z + (.05 + .48 * row if upper else -shape.RIM * (rr - 12.12) - .02 - .20 * row); y = np.sqrt(np.maximum(rr ** 2 - X ** 2 - (z if upper else z0) ** 2, .2)); R = np.stack([x, y, z0], 1); end = ss(.60, .95, u)
            fan = np.clip((u - .40) * (1.05 + .45 * end if upper else 1.0) + (mid[q] - u) * (13. if upper else 8.) * stick + r.normal(0, .07 + .05 * end, n), -.9, 1.25); h = unit(unit(np.stack([X, y, 0 * X], 1)) + np.stack([fan * .85, .3 + 0 * u, 0 * u], 1)); L = L0 * np.interp(u, [0, .10, .30, .62, .90, 1], [.34, .50, .80, 1.0, 1.02, .78]) * long_ * np.where(r.random(n) < .22, r.uniform(.45, .75, n), r.uniform(.86, 1.06, n))
            a0, a1 = (r.normal(-.34, .10, n) + .10 * end, r.normal(.80, .13, n) + .22 * end + lift) if upper else (r.normal(-.35, .15, n), r.normal(-.85, .20, n)); P = np.zeros((n, pts, 3)); P[:, 0] = R
            for i in range(1, pts): s = (i - .5) / (pts - 1); k = a0 + (a1 - a0) * (s ** 1.15 if upper else np.sin(2.4 * s)); P[:, i] = P[:, i - 1] + (L / (pts - 1))[:, None] * (np.cos(k)[:, None] * h + np.sin(k)[:, None] * np.array([0, 0, 1.]))
            P = shape.grow(P); P[:, :, 0] *= side; out.append(P); rad.append((V("LR", .058) if upper else .035) * r.uniform(.72, 1.15, n)[:, None] * (1 - .93 * t ** (1.15 if upper else 1.6))[None]); ton.append(np.clip(.35 + .25 * r.normal(size=n), 0, 1))
    return dict(P=shape.to_world(np.concatenate(out).reshape(-1, 3)).reshape(-1, pts, 3), r=np.concatenate(rad), tone=np.concatenate(ton))


def down(v, f, N, bare, n=80000, seed=7):
    """the pale down on her skin: a soft haze, longest before the ears, on the jaw and the neck; light that comes past the edge of the face catches in it"""
    r = np.random.default_rng(seed); ax, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; rr = np.sqrt((ax - EX) ** 2 + y ** 2 + z ** 2) / shape.KE; w = bare * (z > -118) * (y > -76) * (np.hypot(ax, (z - LZ) * 1.15) > 14.0) * (rr > 14.6) * (.42 + 1.0 * ss(34, 54, ax) + .5 * ss(-66, -84, z) + .5 * np.exp(-(ax / 14) ** 2 - ((z + 42) / 4) ** 2)) * (1 - .75 * np.exp(-(ax / 9) ** 2 - ((z + 24) / 9) ** 2) * (y > 14)); R, ri = sample(v, f, w, n, r); Nn = N[ri]; sg = np.sign(R[:, 0]); ax, z = np.abs(R[:, 0]), R[:, 2]; hi = ss(12, 34, z)
    d = np.stack([sg * (.35 + .5 * hi), -.55 + .2 * hi, -.75 + .45 * hi], 1) + .45 * np.stack([paint.noise(R * .06, k, 2) for k in (56, 57, 58)], 1) + r.normal(0, .17, (n, 3)); d -= (d * Nn).sum(1)[:, None] * Nn; d = unit(unit(d) + Nn * r.uniform(.25, .75, n)[:, None]); L = r.uniform(.9, 2.3, n) * (1 + 1.2 * ss(38, 58, ax) * ss(30, -6, z) + .6 * ss(-70, -86, z)); P = np.zeros((n, 5, 3)); q = R - Nn * .1; P[:, 0] = q
    for i in range(1, 5): d = unit(d - Nn * .11); q = q + d * (L / 4)[:, None]; P[:, i] = q
    return dict(P=P, r=(.0078 + .0032 * ss(40, 56, ax))[:, None] * r.uniform(.7, 1.3, n)[:, None] * np.array([1, .95, .8, .55, .12])[None], tone=np.clip(.6 + .2 * r.normal(size=n), 0, 1))
