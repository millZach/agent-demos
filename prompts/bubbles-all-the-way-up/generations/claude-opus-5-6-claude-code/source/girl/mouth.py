"""What stands behind her lips when she grins: the teeth of a nine-year-old, gums, the dark of the mouth, the tongue. numpy only, head units, symmetric space of shape.py (x > 0 is her right).
She has large new front teeth with a small gap and still slightly wavy edges, beside them on her right a smaller new one, on her left one that is only half out of the gum, then milk teeth, short and round. Nothing stands quite straight.
  parts() -> name -> (points, quads, value per point 0 neck .. 1 edge, number of the tooth)      upper: fixed to the skull; lower: goes with the jaw"""
import numpy as np

Y0, XM, DEEP = 10.4, 27.0, 34.0                       # front of the front teeth, half width and depth of the row
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# kind, width, how far it is out, neck (height), turned (degrees), leaning, how far out of the row
UP = dict(R=[("new", 7.75, 8.5, -48.1, 3., .6, .10), ("side", 6.0, 6.9, -48.9, -6., -1.6, -.45), ("dog", 6.3, 6.1, -49.9, 3., 0., .35), ("molar", 7.0, 5.4, -50.1, 0., 0., 0.), ("molar", 8.4, 5.2, -50.0, 0., 0., 0.)],
          L=[("new", 7.85, 8.8, -48.2, -2.5, -.9, 0.), ("grows", 6.2, 4.4, -48.8, 8., 2.6, -.8), ("dog", 6.2, 5.7, -50.0, -4., 0., .3), ("molar", 7.0, 5.3, -50.1, 0., 0., 0.), ("molar", 8.4, 5.2, -50.0, 0., 0., 0.)])
LOW = dict(R=[("side", 5.4, 7.2, -66.0, -5., 0., .2), ("side", 5.7, 7.0, -66.0, 4., 0., -.3), ("dog", 5.6, 6.2, -65.4, 0., 0., .2), ("molar", 7.2, 5.4, -65.0, 0., 0., 0.), ("molar", 8.6, 5.2, -65.0, 0., 0., 0.)],
           L=[("side", 5.4, 7.0, -66.0, 6., 0., -.2), ("side", 5.7, 7.2, -66.0, -3., 0., .3), ("dog", 5.6, 6.0, -65.4, 0., 0., .1), ("molar", 7.2, 5.4, -65.0, 0., 0., 0.), ("molar", 8.6, 5.2, -65.0, 0., 0., 0.)])
GAP = dict(up=(.34, .22, .55, .30, .3), low=(.25, .3, .5, .3, .3))


def arch(s, back=0., wide=0.):
    """place on the row s units from the middle (along the curve), direction along it and outwards"""
    x = np.linspace(0, XM - wide - .05, 1200); y = Y0 - back - DEEP * (1 - np.sqrt(1 - (x / (XM - wide)) ** 2)); L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; a = np.abs(np.asarray(s, float)); g = np.where(np.asarray(s) < 0, -1., 1.); px, py = np.interp(a, L, x), np.interp(a, L, y)
    tx, ty = np.interp(a, L, np.gradient(x, L)), np.interp(a, L, np.gradient(y, L)); return np.stack([px * g, py], -1), np.stack([tx, ty * g], -1), np.stack([-ty * g, tx], -1)


def cap(P, F, V, n, m):
    """closes the last ring"""
    k = len(P); c = P[-m:].mean(0); j = np.arange(m); a = (n - 1) * m + j; b = (n - 1) * m + (j + 1) % m; return np.r_[P, c[None]], np.r_[F, np.stack([a, b, 0 * j + k, 0 * j + k], 1)], np.r_[V, V[-1]]


def grid(n, m): i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); k = (j + 1) % m; return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def tooth(kind, w, h, far, seed):
    """one crown in its own measures: a along the row (far = +1 or -1: the side that is turned away from the middle), b outwards, c from the neck (0) to the edge (h)"""
    r = np.random.default_rng(seed); n, m = 44, 56; q = np.linspace(0, 1, n); full = {"grows": 8.6}.get(kind, h); v = -.30 + 1.30 * q if kind != "grows" else 1 - h / full - .25 + (h / full + .25) * q; ph = np.arange(m) * 2 * np.pi / m; V, F = np.meshgrid(v, ph, indexing="ij"); c, s = np.cos(F), np.sin(F); p = 2 / 2.7
    th = dict(new=6.6, side=5.6, grows=5.6, dog=6.0, molar=7.6)[kind]; neck = dict(new=.76, side=.72, grows=.72, dog=.78, molar=.80)[kind]; W = w / 2 * (neck + (1 - neck) * ss(-.15, .70, V)); T = th / 2 * (1 - dict(new=.74, side=.74, grows=.74, dog=.62, molar=.30)[kind] * ss(.10, 1.02, V)); end = np.sqrt(np.clip(1 - ((V - .90) / .10).clip(0) ** 2, 0, 1)); T = T * (.10 + .90 * end); W = W * (.955 + .045 * end)
    a = W * np.sign(c) * np.abs(c) ** p; b = T * np.sign(s) * np.abs(s) ** p; front = .75 * np.sin(np.pi * np.clip(V, 0, 1) ** .85) - .85 * np.clip(V, 0, 1) ** 2; u = a / (w / 2); d = u * far                                                                    # d: +1 = away from the middle
    if kind in ("new", "side", "grows"): cut = .115 * np.clip((d - .30) / .70, 0, 1) ** 2.2 + .035 * np.clip((-d - .55) / .45, 0, 1) ** 2; wave = .013 * np.cos(np.pi * 3 * (u + .06) + .4) * (1.4 if kind == "grows" else 1.)
    elif kind == "dog": cut = .30 * np.abs(d + .08) ** 1.25; wave = 0 * u
    else: cut = .10 * np.abs(d) ** 2 + .05 * np.cos(np.pi * 2.2 * u); wave = 0 * u
    top = ss(.35, 1., V); z = V - cut * top + wave * ss(.8, 1., V); ridge = .16 * np.cos(np.pi * 2.0 * u) * ss(.2, .6, V) * (s > 0); b = b - T + front + ridge - .5 * u ** 2 * (s > 0)
    P = np.stack([a, b, z * full - (full - h)], -1).reshape(-1, 3); return cap(P, grid(n, m), np.clip(V, 0, 1).ravel(), n, m)


def row(which, seed=4):
    out, F, val, num, o, seats = [], [], [], [], 0, []; low = which == "low"; back, wide = (3.0, 2.2) if low else (0., 0.); r = np.random.default_rng(seed)
    for k, g in (("R", 1), ("L", -1)):
        s = GAP[which][0] / 2
        for i, (kind, w, h, z0, turn, lean, off) in enumerate((LOW if low else UP)[k]):
            P, f, v = tooth(kind, w, h, g, seed + i + (10 if g < 0 else 0)); q, t, n = arch(g * (s + w / 2), back, wide); seats.append((g * s, g * (s + w), z0, kind)); s += w + GAP[which][min(i + 1, 4)]
            a = np.radians(turn); A, B = P[:, 0] * np.cos(a) - P[:, 1] * np.sin(a), P[:, 0] * np.sin(a) + P[:, 1] * np.cos(a) + off; l = np.radians(lean); A, C = A * np.cos(l) + P[:, 2] * np.sin(l), P[:, 2] * np.cos(l) - A * np.sin(l); X = q + A[:, None] * t + B[:, None] * n
            out.append(np.c_[X, z0 + C if low else z0 - C]); F.append((f if not low else f[:, ::-1]) + o); o += len(P); val.append(v); num.append(np.full(len(P), r.random()))
    return np.concatenate(out), np.concatenate(F), np.concatenate(val), np.concatenate(num), seats


def gum(seats, low):
    """a wet pink wall that ends at the necks in a row of bows, with a small point between two teeth"""
    seats = sorted(seats); s = np.linspace(seats[0][0], seats[-1][1], 640); neck, bow = np.zeros(len(s)), np.zeros(len(s)); g = 1 if low else -1; mid = np.array([.5 * (a + b) for a, b, *_ in seats]); neck = np.interp(s, mid, [z for *_, z, _ in seats]); edge = np.array([seats[0][0]] + [.5 * (seats[i][1] + seats[i + 1][0]) for i in range(len(seats) - 1)] + [seats[-1][1]])
    i = np.clip(np.searchsorted(edge, s) - 1, 0, len(mid) - 1); u = np.where(s < mid[i], (mid[i] - s) / (mid[i] - edge[i]), (s - mid[i]) / (edge[i + 1] - mid[i])); tip = np.abs(u) ** 2.6; half = np.array([1.35 if k == "grows" else 1. for *_, k in seats])[i]; zg = neck + g * (2.7 * tip * half - .25) + .12 * np.sin(s * 1.3)
    prof = [(-2.6, .2, 0), (-1.0, .05, 0), (.10, 0., .0), (.50, .28, .2), (.86, 1.0, .5), (1.05, 2.2, .7), (1.0, 4.2, .9), (.7, 7.0, 1.), (.0, 10., 1.), (-2., 13., 1.)]; q, t, n = arch(s, 3.0 if low else 0., 2.2 if low else 0.); rows = []
    for off, up, k in prof: rows.append(np.c_[q + (off - .95 * tip * (1 - .6 * k) + .22 * np.cos(np.pi * u) * k)[:, None] * n, zg - g * up * (1 if up < 3 else 1) + g * 0 - (0 if up < 3 else (zg - neck) * .8)])
    P = np.stack(rows, 1); m = len(prof); i, j = np.meshgrid(np.arange(len(s) - 1), np.arange(m - 1), indexing="ij"); f = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4); return P.reshape(-1, 3), f if low else f[:, ::-1], np.tile([p[1] / 10 for p in prof], len(s))


def bag(n=26, m=90):
    """the dark behind the teeth: a wall that follows the row close behind it and closes above and below"""
    s = np.linspace(-46, 46, m); q, t, k = arch(s, 7.4, 5.0); a = np.linspace(-1, 1, n); A, S = np.meshgrid(a, np.arange(m), indexing="ij"); back = 5.0 * (1 - np.abs(A) ** 2.5); X = q[S] - back[..., None] * k[S]; return np.stack([X[..., 0], X[..., 1], -54.0 + 15.0 * A], -1).reshape(-1, 3), grid2(n, m)


def grid2(n, m): i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); return np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)


def tongue(n=30, m=48):
    th = np.linspace(.03, np.pi - .03, n); ph = np.arange(m) * 2 * np.pi / m; T, F = np.meshgrid(th, ph, indexing="ij"); D = np.stack([np.sin(T) * np.cos(F), np.sin(T) * np.sin(F), np.cos(T)], -1); k = (np.abs(D) ** 2.3).sum(-1) ** (-1 / 2.3); P = D * k[..., None] * [13.5, 17., 4.6]; P[..., 2] -= .9 * np.exp(-(P[..., 0] / 2.6) ** 2) * (P[..., 2] > 0); return (P + [0, -13.5, -63.0]).reshape(-1, 3), grid(n, m)[:, ::-1]


def parts():
    P, f, v, k, seats = row("up"); Q, g, w, l, low = row("low"); G, fg, vg = gum(seats, False); H, fh, vh = gum(low, True); B, fb = bag(); T, ft = tongue()
    return dict(teeth_up=(P, f, v, k), teeth_low=(Q, g, w, l), gum_up=(G, fg, vg, 0 * vg), gum_low=(H, fh, vh, 0 * vh), mouth=(B, fb, np.zeros(len(B)), np.zeros(len(B))), tongue2=(T, ft, np.zeros(len(T)), np.zeros(len(T))))


COLOUR = dict(teeth_up=(.74, .69, .58), teeth_low=(.70, .65, .54), gum_up=(.52, .20, .18), gum_low=(.50, .19, .17), mouth=(.07, .018, .016), tongue2=(.38, .12, .11))
