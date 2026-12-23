"""Every hair: curls or short hair, brows, lashes, down on the skin, beard. Points in the symmetric space (mm). No Blender in here.
A set is dict(P = (hairs, points, 3), r = (hairs, points) radius in mm, tone = (hairs,) 0 to 1, root = (hairs, 3))."""
import numpy as np
from scipy.spatial import cKDTree
import shape, muscles
from shape import EX, C0, W_, LIPZ, HU, HL

ss = muscles.ss
LINE = {"us": ([0, 14, 30, 42, 52, 60, 67, 74, 80, 87, 95, 104, 114, 126, 150, 180], [63, 64, 61, 54, 42, 29, 11, -8, -16, 20, 30, 24, 4, -30, -48, -52]),
        "stranger": ([0, 12, 24, 34, 46, 58, 67, 74, 80, 87, 95, 104, 114, 126, 150, 180], [60, 60, 59, 55, 44, 27, 8, -8, -26, 20, 30, 24, 4, -26, -40, -44])}


def hairline(P, who):
    """0 bare skin to 1 full growth, with a soft edge"""
    import look_noise as ln
    t = np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 1] + 60)); m = who == "stranger"; h = np.interp(t, *LINE[who]) + (5.0 if m else 3.5) * ln.noise(P * .11, 3) + (2.6 if m else 1.5) * ln.noise(P * .4, 4); return ss(*((-4.0, 9.0) if m else (-2.5, 3.0)), P[:, 2] - h) * (P[:, 2] > -70)


def browmask(P, who):
    import look_noise as ln
    ax = np.abs(P[:, 0]); m = who == "stranger"; u = (ax - 10.5) / (54 - 10.5) + .012 * ln.noise(P * .9, 41); mid = np.interp(u, [0, .25, .62, .85, 1.0], [16.6, 19.0, 22.2, 21.4, 18.6] if not m else [15.6, 17.1, 19.6, 18.6, 15.8]); half = np.interp(u, [-.02, .05, .3, .62, .9, 1.02], [3.0, 3.9, 3.7, 2.8, 1.4, .7] if not m else [2.6, 3.6, 4.2, 3.4, 1.75, .9])
    e = (P[:, 2] - mid) / half; thin = np.interp(u, [-.12, -.02, .10, .30, .78, 1.0], [.03, .14, .40, 1, .85, .30] if m else [.06, .24, .62, 1, .95, .42]); return np.exp(-np.abs(e) ** 2.4) * thin * ss(-.13, -.02, u) * ss(1.08, .92, u) * (P[:, 1] > -14), u, e


def sample(v, f, w, n, r):
    """n random points on the skin, chosen by weight per corner point. Returns places, nearest point numbers"""
    a, b, c, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]], v[f[:, 3]]; A = np.linalg.norm(np.cross(c - a, d - b), axis=1) * .5 * w[f].mean(1); k = r.choice(len(f), n, p=A / A.sum()); s, t = r.random((2, n, 1)); P = (a[k] * (1 - s) + b[k] * s) * (1 - t) + (d[k] * (1 - s) + c[k] * s) * t
    q = f[k]; near = q[np.arange(n), np.argmin(np.linalg.norm(v[q] - P[:, None], axis=2), axis=1)]; return P, near


def normals(v, f):
    n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); N = np.zeros_like(v)
    for i in range(4):
        np.add.at(N, f[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]


unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def push(P, h, gap):
    """nothing goes into the head"""
    gap = np.broadcast_to(np.asarray(gap, float).reshape(-1, 1) if np.ndim(gap) else gap, P.shape[:2]).ravel(); q = P.reshape(-1, 3); d = shape.dist(q, h.table, h.a); bad = d < gap
    if bad.any():
        b = q[bad]; e = .4; g = np.stack([shape.dist(b + np.eye(3)[i] * e, h.table, h.a) - shape.dist(b - np.eye(3)[i] * e, h.table, h.a) for i in range(3)], 1); q[bad] = b + unit(g) * (gap[bad] - d[bad])[:, None]
    return q.reshape(P.shape)


def curls(h, v, f, N, dens, n=24000, pts=26, seed=2, locks=430, down=(0, .97, -.25)):
    """loose curls to the jaw. down: where the ground is, seen from the head (it is bent over the cup). Hair is parted a little to the left"""
    r = np.random.default_rng(seed); down = unit(np.array(down, float)); G, gi = sample(v, f, dens ** 1.0, locks * 6, r)
    keep = [0]                                                                              # spread the locks evenly
    D = np.linalg.norm(G - G[0], axis=1)
    for _ in range(locks - 1):
        k = int(D.argmax()); keep.append(k); D = np.minimum(D, np.linalg.norm(G - G[k], axis=1))
    G, gi = G[keep], gi[keep]; an = lambda q: np.degrees(np.arctan2(np.abs(q[:, 0]), q[:, 1] + 60)); q = an(v); edge = dens * ss(1.02, .5, dens) + .25 * dens * (np.interp(q, *LINE["us"]) + 13 > v[:, 2])   # more locks right at the hairline: temples, over the ears, a few on the forehead
    for lo, hi, m in ((44, 72, 34), (72, 100, 26), (0, 44, 12)):
        E, ei = sample(v, f, np.where((q > lo) & (q < hi) & (v[:, 2] > -24), edge, 0), m * 5, r); kk = [0]; D = np.linalg.norm(E - E[0], axis=1)
        for _ in range(m - 1):
            k = int(D.argmax()); kk.append(k); D = np.minimum(D, np.linalg.norm(E - E[k], axis=1))
        G, gi = np.vstack([G, E[kk]]), np.r_[gi, ei[kk]]
    late = np.arange(len(G)) >= locks; ang = an(G); tempsel = late & (ang >= 44); earsel = late & (ang >= 72); Ng = N[gi]; t = np.linspace(0, 1, pts); K = len(G)
    part = G[:, 0] + 14                                                                     # parting line at x = -14
    side = np.tanh(part / 22); front = ss(-40, 30, G[:, 1]) * ss(40, 80, G[:, 2]); top = ss(55, 105, G[:, 2]); temple = ss(-60, -20, G[:, 1]) * ss(80, 55, G[:, 2]); u0 = r.random(K)
    L = r.uniform(112, 170, K) * (1 - .42 * front * (u0 < .45)) * (1 - .30 * temple * (r.random(K) < .4)) * (1 - .25 * ss(-110, -150, G[:, 1])); flat = np.clip(.62 * temple + .35 * front, 0, 1)[:, None]
    out = unit(Ng * (1 - .72 * flat) + down * (.75 * flat) + np.stack([side * (.8 * top * (1 - front) + .28 * front), 0 * top, .30 * top], 1) + r.normal(0, .17, (K, 3)))
    P = np.zeros((K, pts, 3)); P[:, 0] = G; step = (L / (pts - 1))[:, None]; dirn = out.copy(); stiff = r.uniform(.13, .22, K)[:, None]; wander = r.normal(0, 1, (K, 3)); bold = r.random(K) < .34; clear = np.where(bold, r.uniform(24, 42, K), r.uniform(44, 57, K))
    stick = ((front > .55) & (r.random(K) < .30) & (np.abs(G[:, 0]) < 52)) | late; L = np.where(stick, r.uniform(48, 92, K), L); L = np.where(tempsel, r.uniform(55, 125, K), L); step = (L / (pts - 1))[:, None]; sway_ = r.normal(0, .5, K) + np.sign(G[:, 0] + 8) * .55; fall = np.where(stick[:, None], unit(np.stack([sway_, .34 + 0 * sway_, -1 + 0 * sway_], 1)), down[None]); sg = np.sign(G[:, 0]); lay = unit(np.stack([sg * (.06 + .5 * earsel) + r.normal(0, .12, K), r.uniform(.75, 1.0, K), -r.uniform(.05, .65, K)], 1)); fall = np.where(tempsel[:, None], lay, fall); clear = np.where(stick, 8, clear); clear = np.where(tempsel, r.uniform(40, 56, K), clear); out = np.where(stick[:, None], unit(Ng * .5 + fall), out); dirn = out.copy()
    for i in range(1, pts):
        s = t[i]; dirn = unit(dirn + (fall + .20 * wander * np.sin(3 * s + 2 * wander[:, :1])) * stiff * (1.4 - .4 * s)); q = P[:, i - 1] + dirn * step; lift = np.where(stick, np.where(tempsel, 4.2 + 5 * s * (1 + 2 * earsel), 5.5), (3.5 + 9 * min(1, s * 4) * (1 - .35 * s)) * (1 - .45 * flat[:, 0])); q = push(q[:, None], h, lift)[:, 0]
        e = np.sqrt((q[:, 0] / clear) ** 2 + ((q[:, 2] + 22) / (clear + 30)) ** 2); facey = ss(-18, 14, q[:, 1]) * np.clip(1.0 - e, 0, .4); d = unit(np.stack([q[:, 0] + .1, 0 * e, .55 * (q[:, 2] + 22)], 1)); q += d * (facey * 13)[:, None]; dirn = unit(q - P[:, i - 1]); P[:, i] = P[:, i - 1] + dirn * step
    # every lock is a soft screw that opens towards its end
    T = unit(np.gradient(P, axis=1)); ref = np.tile(unit(np.cross(T[:, 0], [.3, .2, .93])), (1, 1)); U = np.zeros_like(P); u = ref
    for i in range(pts):
        u = unit(u - (u * T[:, i]).sum(1)[:, None] * T[:, i]); U[:, i] = u
    W = np.cross(T, U); amp = r.uniform(3.4, 7.2, K); turns = L / r.uniform(22, 40, K); hand = np.where(r.random(K) < .5, 1, -1); ph0 = r.uniform(0, 6.28, K)
    R, ri = sample(v, f, dens * (1 + 1.6 * (np.interp(an(v), *LINE["us"]) + 16 > v[:, 2]) * (an(v) < 100)), n, r); tree = cKDTree(G); dd, ii = tree.query(R, k=3); pick = (r.random(n) * 1.25).astype(int); lk = ii[np.arange(n), np.minimum(pick, 2)]; loose = r.random(n) < .10
    a = r.uniform(0, 6.28, n); rad = np.sqrt(r.random(n)) * r.uniform(1.3, 3.0, K)[lk]; ph = ph0[lk] + r.normal(0, .24, n) + np.where(loose, r.normal(0, 1.2, n), 0); am = amp[lk] * r.normal(1, .10, n) * np.where(loose, r.uniform(1.0, 1.7, n), 1); cut = r.uniform(.80, 1.0, n) * np.where(loose, r.uniform(.6, 1, n), 1)
    out = np.zeros((n, pts, 3)); own = R - G[lk]; drift = r.normal(0, 1, (n, 3)) * np.where(loose, 9, 2.0)[:, None]; am = am * np.where(stick[lk], .8, 1)
    for i in range(pts):
        s = t[i] * cut; j = s * (pts - 1); j0 = np.minimum(j.astype(int), pts - 2); fr = (j - j0)[:, None]; c = P[lk, j0] * (1 - fr) + P[lk, j0 + 1] * fr; uu = unit(U[lk, j0] * (1 - fr) + U[lk, j0 + 1] * fr); ww = unit(W[lk, j0] * (1 - fr) + W[lk, j0 + 1] * fr)
        w = 6.283 * turns[lk] * (s + .12 * s ** 2) * hand[lk] + ph; e = am * ss(.02, .38, s) * (1 + .15 * np.sin(4 * s + a)); close = ss(0, .30, s); sp = rad * (1.25 - .75 * s)
        out[:, i] = c + own * (1 - close)[:, None] + uu * (np.cos(w) * e + np.cos(a + w * .3) * sp * close)[:, None] + ww * (np.sin(w) * e + np.sin(a + w * .3) * sp * close)[:, None] + drift * (s ** 1.6)[:, None]
    out = push(out, h, 1.2); out[:, 0] = R - N[ri] * .6; tone = np.clip(.45 + .16 * r.normal(size=n) + .14 * r.normal(size=K)[lk], 0, 1); rr = .036 * r.uniform(.8, 1.2, n)[:, None] * (1 - .75 * ss(.80, 1.0, t))[None]
    return dict(P=out, r=rr, tone=tone, root=R)


def short(h, v, f, N, dens, n=33000, pts=9, seed=4):
    """a man's short, slept-on hair in tufts: 12 to 30 mm on top, down to 3 mm at the temples, where it fades into the beard"""
    import look_noise as ln
    r = np.random.default_rng(seed); an = np.degrees(np.arctan2(np.abs(v[:, 0]), v[:, 1] + 60)); rim = np.interp(an, *LINE["stranger"]); thick = (.42 + .58 * ss(-25, 45, v[:, 2])) * (1 + 1.7 * ss(25, 60, v[:, 2]) * ss(-75, -20, v[:, 1]) + .55 * np.exp(-((v[:, 2] - rim - 7) / 7.) ** 2) * (an < 60))
    thick *= 1 - ss(56, 62, np.abs(v[:, 0])) * ss(-12, -22, v[:, 2])                          # none behind the lobe of the ear: there they shone like a ring in it
    R, ri = sample(v, f, ss(.04, .85, dens) * thick, n, r); Nn = N[ri]; top = ss(35, 95, R[:, 2]); fr = ss(-24, 8, R[:, 1]) * ss(30, 56, R[:, 2]); side = ss(48, 0, R[:, 2])
    # a tuft every 8 mm: its hairs lean together, each tuft has its own length and way
    G = R[r.permutation(n)[:900]]; own = cKDTree(G).query(R + 1.6 * np.stack([ln.noise(R * .3, 31), ln.noise(R * .3, 32), ln.noise(R * .3, 33)], 1))[1]; tl, tw = r.uniform(.62, 1.22, 900)[own], r.normal(0, 1, (900, 3))[own]; loose = r.random(n) < .05
    L = (7.5 + 19 * top + 6 * fr) * (1 - .62 * side) * tl * r.uniform(.70, 1.10, n) * np.where(loose, r.uniform(1.1, 1.45, n), 1)
    flow = np.stack([R[:, 0] * .012 + .5, .50 + 0 * R[:, 0], -.75 + .55 * top], 1); flow += .50 * np.stack([ln.noise(R * .035 + 5, 7), ln.noise(R * .035 + 9, 8), ln.noise(R * .035 + 2, 9)], 1) + .30 * tw; flow += fr[:, None] * np.array([.55, .05, .80]); flow -= (flow * Nn).sum(1)[:, None] * Nn; flow = unit(flow)
    d = unit(Nn * (.24 + .30 * top + .16 * fr + .30 * loose)[:, None] + flow + r.normal(0, .13, (n, 3)) + r.normal(0, .32, (n, 3)) * loose[:, None]); P = np.zeros((n, pts, 3)); P[:, 0] = R - Nn * .6; q = P[:, 0]; bend = r.normal(0, .08, (n, 3)) + .06 * tw
    for i in range(1, pts):
        d = unit(d + flow * .10 + np.array([0, 0, -.12]) + bend * .6); q = q + d * (L / (pts - 1))[:, None]; P[:, i] = q
    m = np.zeros((900, pts, 3)); k = np.maximum(np.bincount(own, minlength=900), 1)
    for i in range(3):
        for j in range(pts):
            m[:, j, i] = np.bincount(own, P[:, j, i], minlength=900) / k
    w = (np.linspace(0, 1, pts) ** 1.2 * .72)[None, :, None] * np.where(loose, .08, 1)[:, None, None] * (1 - .7 * side)[:, None, None]; P = P * (1 - w) + m[own] * w; P = push(P, h, .5); P[:, 0] = R - Nn * .6
    grey = np.clip(.24 + .30 * ss(45, -5, R[:, 2]) + .13 * r.normal(size=900)[own] + .15 * r.normal(size=n), 0, 1); return dict(P=P, r=.043 * r.uniform(.8, 1.2, n)[:, None] * (1 - .7 * np.linspace(0, 1, pts) ** 3)[None] * (1 - .22 * side)[:, None], tone=grey, root=R)


def brows(h, who, v, f, N, seed=5):
    r = np.random.default_rng(seed); m = who == "stranger"; w, u, e = browmask(v, who); n = 1750 if not m else 1450; R, ri = sample(v, f, np.where(w > .04, w, 0) ** 1.1, n, r); _, u, e = browmask(R, who); sg = np.sign(R[:, 0]); Nn = N[ri]; pts = 6
    up = np.interp(u, [0, .18, .5, 1], [1.5, .85, .22, -.22]) - .55 * e * np.clip(u * 3, 0, 1) + r.normal(0, .20, n); d = np.stack([sg * np.interp(u, [0, .15, 1], [.25, .9, 1]), -.25 * np.ones(n), up], 1); d -= (d * Nn).sum(1)[:, None] * Nn; d = unit(unit(d) + Nn * r.uniform(.18, .42, n)[:, None])
    L = np.interp(u, [0, .3, .8, 1], [6.5, 9, 8, 5]) * r.uniform(.6, 1.15, n) * (1.15 if m else 1); P = np.zeros((n, pts, 3)); q = R - Nn * .3; P[:, 0] = q
    for i in range(1, pts):
        d = unit(d - Nn * .10 + np.stack([.10 * sg, 0 * sg, -.05 + 0 * sg], 1)); q = q + d * (L / (pts - 1))[:, None]; P[:, i] = q
    P[:, 1:] = push(P[:, 1:].copy(), h, .12); return dict(P=P, r=(.031 if m else .037) * (r.uniform(.7, 1.25, n) * np.interp(u, [-.1, .2, .8, 1], [.75, 1, 1, .75]))[:, None] * (1 - .85 * np.linspace(0, 1, pts) ** 1.6)[None], tone=np.clip((.47 if m else .22) + .2 * r.normal(size=n), 0, 1), root=R)


def lashes(h, who, seed=6):
    """grouped in twos and threes, upper ones long and turned up, lower ones short"""
    r = np.random.default_rng(seed); m = who == "stranger"; out, rad, ton, roots = [], [], [], []; pts = 8; t = np.linspace(0, 1, pts)
    for side in (1, -1):
        for upper, n, L0 in ((True, 124 if not m else 105, 9.4 if not m else 6.2), (False, 70 if not m else 50, 4.6 if not m else 3.6)):
            for row in range(2 if upper else 1):
                k = n // (2 if upper else 1); u = np.sort(np.clip(np.linspace(.07, .985, k) + r.normal(0, .006, k), .05, .99)); c = np.round(u * 38) / 38; x = 16.1 + 28.8 * u; z = muscles._lids(x, h.a)[:, 0 if upper else 1]; X = x - EX; rr = 13.35 + .25 * row
                y = np.sqrt(np.maximum(rr ** 2 - X ** 2 - z ** 2, 0)); R = np.stack([x, y, z + (.12 if upper else -.12)], 1); o = unit(np.stack([X, y * .9, 0 * X], 1)); fan = (u - .42) * 1.15 + (c - u) * 9.0 + r.normal(0, .07, k); fan = np.clip(fan, -.9, .95); d = unit(o + np.stack([fan * .75, 0 * u, 0 * u], 1) + [0, .25, 0]); L = L0 * np.interp(u, [0, .3, .75, 1], [.55, .9, 1.08, .8]) * r.uniform(.75, 1.1, k)
                b = r.uniform(.8, 1.15, k)[:, None] * (1 if upper else -1); P = np.zeros((k, pts, 3))
                for i, s in enumerate(t):
                    P[:, i] = R + d * (L * (s - .16 * s ** 2))[:, None] + np.array([0, 0, 1]) * (L[:, None] * ((-.20 * s + .62 * s ** 2) * b if upper else (.32 * s - .02 * s ** 2) * b))
                P[:, :, 0] *= side; R[:, 0] *= side; out.append(P); rad.append(((.064 if upper else .034) if m else .088 if upper else .054) * r.uniform(.8, 1.15, k)[:, None] * (1 - .88 * t ** 1.8)[None]); ton.append(np.full(k, .1)); roots.append(R)
    return dict(P=np.concatenate(out), r=np.concatenate(rad), tone=np.concatenate(ton), root=np.concatenate(roots))


def down(h, who, v, f, N, bare, n=26000, seed=7):
    """the fine pale hairs all over a face; they catch the light from behind"""
    r = np.random.default_rng(seed); ax, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; zc, gu, gl, ub, lb, yl = muscles._mouth(ax, h.a).T; lip = (ax < h.a[W_] + 1) & (z < ub + .5) & (z > lb - .5); rr = np.sqrt((ax - EX) ** 2 + y ** 2 + z ** 2)
    w = bare * (z > -118) * (y > -72) * ~lip * (rr > 14.6) * ~((z < -45) & (z > -58) & (ax < 13) & (y < 30)) * (.5 + .8 * ss(45, 60, ax) * (z < 10) + .5 * ((z < -50) & (z > -62))); w *= np.where((y > yl - 9) | (ax > 30) | (z > -50) | (z < -84), 1, 0)
    R, ri = sample(v, f, w, n, r); Nn = N[ri]; sg = np.sign(R[:, 0]); d = np.stack([sg * .5, -.4 + 0 * sg, -.8 * np.ones(n)], 1) + r.normal(0, .25, (n, 3)); d -= (d * Nn).sum(1)[:, None] * Nn; d = unit(unit(d) + Nn * r.uniform(.25, .7, n)[:, None]); L = r.uniform(1.0, 3.2, n) * (1 + .15 * ss(48, 62, np.abs(R[:, 0]))); P = np.zeros((n, 4, 3)); q = R - Nn * .1; P[:, 0] = q
    for i in range(1, 4):
        d = unit(d - Nn * .12); q = q + d * (L / 3)[:, None]; P[:, i] = q
    if who == "us":                                     # longer along the jaw and before the ears, where it shows against the light
        k = ss(40, 56, np.abs(R[:, 0]))[:, None, None]; P = P[:, :1] + (P - P[:, :1]) * (1 + .55 * k)
    return dict(P=P, r=(.0085 if who != "us" else .0125) * r.uniform(.7, 1.3, n)[:, None] * np.array([1, .9, .7, .2])[None], tone=np.clip(.8 + .1 * r.normal(size=n), 0, 1), root=R)


def beardmask(P, h):
    import look_noise as ln
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; L = h.a[LIPZ]; zc, gu, gl, ub, lb, yl = muscles._mouth(ax, h.a).T; n = ln.noise(P * .14, 23) * 2.5 + ln.noise(P * .5, 24)
    top = np.interp(ax, [0, 14, 26, 36, 48, 58, 64, 70], [-53, -52.5, -60, -62, -50, -34, -14, 6]); m = ss(-2, 17, top + 5 - z + 1.7 * n) * ss(-128, -112, z + n * 2) * ss(-76, -60, y + n)
    lip = (ax < h.a[W_] + 2.5) & (z < ub + 1.2) & (z > lb - 1.0) & (y > 4); m = np.where(lip, 0, m); m *= 1 - .35 * np.exp(-((ax - 27) / 5) ** 2 - ((z - L - 1) / 6) ** 2) * (y > 0); m *= 1 - .55 * np.exp(-((ax - 12) / 5) ** 2 - ((z - L + 13) / 4) ** 2) * (y > 0)
    m *= 1 - np.maximum(ss(60, 64, ax) * ss(-52, -58, y), ss(68.5, 70, ax)) * ss(-48, -42, z)                                                  # none on the lobe of the ear
    m *= np.where((z > -60) & (ax < 13) & (z > -52.5), 0, 1); m *= ~((ax < 31) & (np.abs(z - L) < 20) & (y > -46) & (y < yl - 4.5 - 1.7 * np.maximum(0, L - 5 - z) - .35 * np.maximum(0, z - L - 7))); return m                      # none inside the mouth


def beard(h, v, f, N, n=16500, seed=8):
    r = np.random.default_rng(seed); w = beardmask(v, h); a_ = np.abs(v[:, 0]); stray = (v[:, 2] < np.interp(a_, [30, 44, 58, 70], [-46, -34, -14, 18])) * (v[:, 2] > -110) * (a_ > 30) * (v[:, 1] > -46); R, ri = sample(v, f, (w ** .9 + .035 * stray) * (.8 + 1.0 * ss(26, 14, a_) * ss(-66, -76, v[:, 2]) * ss(-116, -104, v[:, 2]) * (v[:, 1] > -20) + .5 * (v[:, 2] < -80) + 1.8 * (v[:, 2] > h.a[LIPZ] + 1) * (np.abs(v[:, 0]) < 27)), n, r); Nn = N[ri]; sg = np.sign(R[:, 0]); ax = np.abs(R[:, 0]); mus = (R[:, 2] > h.a[LIPZ] + 1) & (ax < 30); L = r.uniform(3.5, 8.5, n) * (1 + .25 * (R[:, 2] < -88)) * np.where(mus, .62, 1); pts = 6
    d = np.stack([sg * np.where(mus, .75, .12), .10 + 0 * sg, -np.ones(n)], 1) + r.normal(0, .30, (n, 3)); d -= (d * Nn).sum(1)[:, None] * Nn; d = unit(unit(d) + Nn * r.uniform(.30, .65, n)[:, None]); P = np.zeros((n, pts, 3)); q = R - Nn * .3; P[:, 0] = q; bend = r.normal(0, .16, (n, 3))
    for i in range(1, pts):
        d = unit(d - Nn * .07 + bend + [0, 0, -.06]); q = q + d * (L / (pts - 1))[:, None]; P[:, i] = q
    grey = np.clip(.28 + .5 * np.exp(-(R[:, 0] / 17) ** 2) * (R[:, 2] < -84) + .22 * ss(40, 60, ax) + .30 * (r.random(n) < .30) + .10 * r.normal(size=n), 0, 1); return dict(P=P, r=.056 * r.uniform(.8, 1.25, n)[:, None] * (1 - .6 * np.linspace(0, 1, pts) ** 2)[None], tone=grey, root=R)
