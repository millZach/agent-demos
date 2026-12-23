"""The sleeve pattern, the arm inside it, the cuff and the button. numpy only. Everything is in right-hand terms (left = mirror in X).
Angle T runs round the arm: x = sin T (little finger side), z = cos T (back of the hand). s = metres up the arm from the wrist crease."""
import numpy as np
NU = 160; LU, LF = .245, .205; PB, PT = 3, 2
T0 = np.radians(152)                         # seam: underside, little finger side
TH = T0 + 2 * np.pi * np.arange(NU) / NU
S0 = .0272; CX = .0015                       # first cloth row (hidden under the cuff); the wrist is not centred on the bone
RXC, RZC = .0263, .0211                      # inside of the cuff
SHOUL = {'d': np.array([-.124, .087, -.197]), 'in': np.array([-.080, .094, -.206])}   # where the dress has its armhole


def sm(x, a=0., b=1.): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def unit(x): x = np.asarray(x, float); return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def frame(y, z): y = unit(y); x = unit(np.cross(y, z)); return np.column_stack([x, y, np.cross(x, y)])


def rowpos(total, ease):
    """rows along the arm: arm position s and the length of cloth between rows"""
    s = np.linspace(0, total - S0, 4000); den = 1 / (.0034 + .0008 * sm(s, .25, .36) - .0012 * np.exp(-(s / .03) ** 2) - .0008 * np.exp(-((s + S0 - LF) / .06) ** 2) - .0014 * np.exp(-((total - S0 - s) / .015) ** 2))
    c = np.r_[0, np.cumsum(.5 * (den[1:] + den[:-1]) * np.diff(s))]; n = min(int(round(c[-1])), 149); q = np.interp(np.linspace(0, c[-1], n + 1), c, s)
    e = 1 + ease * sm(q, .02, .06) * (1 - sm(q, q[-1] - .03, q[-1] - .006)); e = .5 * (e[1:] + e[:-1]); return q + S0, np.diff(q) * e


def circ(s): return np.interp(s, [0, .04, .10, .20, .30, .40, .53], [.245, .262, .282, .292, .315, .325, .312])


def pleat(k, r, amp):
    """gathering: a wandering zigzag round the ring"""
    t = np.arange(NU) / NU * 2 * np.pi; ph = k * t + .9 * np.sin(2 * t + r.uniform(0, 6)) + .7 * np.sin(5 * t + r.uniform(0, 6)); return amp * np.cos(ph) * (1 + .35 * np.sin(3 * t + r.uniform(0, 6))), ph


# ---- the arm inside, stations from the hand to the armhole: s, half width, half thickness, x shift, z shift
ARM = np.array([(-.012, .0215, .0190, .0015, 0), (.0045, .0291, .0239, .0015, 0), (.0252, .0305, .0253, .0015, 0), (.0300, .0264, .0214, .0015, 0), (.0345, .0258, .0217, .0018, -.0005), (.060, .0240, .0212, .0022, -.0006), (.100, .0272, .0256, .0020, -.0016),
                (.135, .0315, .0315, .0022, 0), (.185, .0340, .0335, .0030, 0), (LF, .0335, .0335, 0, 0), (LF + .05, .0280, .0285, 0, 0), (LF + .13, .0290, .0295, 0, 0), (LF + LU - .03, .0320, .0325, 0, 0), (LF + LU + .003, .0350, .0355, 0, 0), (LF + LU + .030, .0320, .0320, 0, 0)])


def cuffmesh(seed, pl):
    """quads in cuff coordinates (x, y towards the fingers, z), uv in metres, material 0 blue 1 white; pl = the gathering wave of this sleeve"""
    r = np.random.default_rng(seed); t = TH
    pr = [(.0290, .0002, 0), (.0230, 0., 0), (.0160, 0., 0), (.0105, 0., 0), (.0086, -.0002, 1), (.0066, -.0002, 1), (.0054, .0003, 1), (.0048, .0011, 1), (.0052, .0021, 1), (.0062, .0028, 1), (.0074, .0030, 1), (.0084, .0028, 1), (.0089, .0021, 1),
          (.0091, .0018, 0), (.0100, .0020, 0), (.0118, .00215, 0), (.0145, .0022, 0), (.0175, .0022, 0), (.0205, .0022, 0), (.0235, .0022, 0), (.0262, .0022, 0), (.0282, .0021, 0), (.0296, .0017, 0), (.0302, .0009, 0), (.0296, .0002, 0)]
    b0 = np.radians(66); a = ((t - b0) / (2 * np.pi)) % 1; lap = .0011 * (1 - sm(a, .0, .16)) - .0002              # the band overlaps itself at the button
    low = sum(.00028 * r.uniform(.5, 1) * np.cos(k * t + r.uniform(0, 6)) for k in (2, 3, 4, 7)); puck = pl / np.abs(pl).max(); fine = sum(.00010 * np.cos(k * t + r.uniform(0, 6)) for k in (19, 26, 33, 41))
    V = []; U = []; mat = []
    for i, (s, d, m) in enumerate(pr):
        out = sm(d, .0006, .0018); rad = d + .0011 * sm(s, .010, .028) + low + out * (lap + .00034 * puck * np.exp(-((s - .0300) / .0055) ** 2) + fine * (np.exp(-((s - .0095) / .003) ** 2) + .35)) + out * .0004 * np.sin((s - .009) / .021 * np.pi) * (m == 0)
        ss = s + .0005 * np.sin(2 * t + 1 + seed) + .0003 * np.sin(5 * t + seed); V.append(np.stack([CX + (RXC + rad) * np.sin(t), -ss, (RZC + rad) * np.cos(t)], -1)); U.append(np.stack([np.arange(NU) / NU * .157, np.full(NU, s + (0 if i > 6 else .05))], -1)); mat.append(m)
    n = len(pr); g = np.arange(n * NU).reshape(n, NU); j = np.roll(g, -1, 1); F = np.stack([g[:-1], g[1:], j[1:], j[:-1]], -1).reshape(-1, 4); mi = np.repeat([max(mat[i], mat[i + 1]) if i not in (12, ) else 0 for i in range(n - 1)], NU)
    u = np.array(U); u2 = np.concatenate([u, u[:, :1] + [.157, 0]], 1); fu = np.stack([u2[:-1, :-1], u2[1:, :-1], u2[1:, 1:], u2[:-1, 1:]], 2).reshape(-1, 4, 2)
    return np.array(V).reshape(-1, 3), F, fu, mi


def button():
    """covered button 9.5 mm, on the overlap; quads, last ring closes on a small cap"""
    pr = [(.0006, .0031), (.0016, .00305), (.0028, .0027), (.0038, .0021), (.0045, .0013), (.0048, .0005), (.0045, -.0003), (.0034, -.0009)]; m = 28; a = np.arange(m) / m * 2 * np.pi
    V = np.array([[(r + .00008 * np.cos(9 * q) * (r > .004)) * np.cos(q), (r + .00008 * np.cos(9 * q) * (r > .004)) * np.sin(q), h] for r, h in pr for q in a]); g = np.arange(len(pr) * m).reshape(-1, m); j = np.roll(g, -1, 1)
    F = [list(q) for q in np.stack([g[:-1], g[1:], j[1:], j[:-1]], -1).reshape(-1, 4)] + [list(g[0][[i, i + 1, m - 2 - i, m - 1 - i]]) for i in range(m // 2 - 1)]; F = np.array(F)
    tb = np.radians(76); nr = unit([np.sin(tb) * RZC, 0, np.cos(tb) * RXC]); y = np.array([0, 1., 0]); x = np.cross(y, nr); c = np.array([CX + (RXC + .0040) * np.sin(tb), -.0195, (RZC + .0040) * np.cos(tb)])
    w = c + V[:, :1] * x + V[:, 1:2] * y + V[:, 2:] * nr; return w, F, V[F][..., :2] + .3


def grid_faces(nv, base=0):
    g = np.arange(nv * NU).reshape(nv, NU) + base; j = np.roll(g, -1, 1); return np.stack([g[:-1], g[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
