"""Eyes, tear line, teeth, gums, tongue. Points in the symmetric space (mm), faces as quads or triangles. No Blender in here."""
import numpy as np
from shape import EX, EYE_R, LIPZ, W_
import muscles


def grid(n, m, wrap=False):
    """quads of an n by m grid of points, closed round in m if wrap"""
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij"); k = (j + 1) % m; return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


# ---------------------------------------------------------------- the eyeball, looking along +y, middle at 0
LIMB, CORNEA = 5.9, 7.7                              # radius of the iris, and of the bulge over it. The stranger has 6.5 and 8.4 (make.py)
ARC = .0030                                         # how much the row of upper teeth rises to the sides (mm per mm squared). The stranger .0065: it follows his smile


def ball(rings=90, seg=128):
    """white and clear cornea in one skin"""
    a = np.concatenate([np.linspace(0, .62, 44), np.linspace(.62, np.pi, rings - 43)[1:]]); y0 = np.sqrt(EYE_R ** 2 - LIMB ** 2) - np.sqrt(CORNEA ** 2 - LIMB ** 2) + .12
    s = np.sin(a); c = np.cos(a); rc = y0 * c + np.sqrt(np.maximum(CORNEA ** 2 - (y0 * s) ** 2, 0)); rc = np.where(y0 * s < CORNEA, rc, 0); rc = np.where(a < 1.2, rc, 0); k = .35; h = np.maximum(k - np.abs(rc - EYE_R), 0) / k; r = np.maximum(rc, EYE_R) + h * h * k * .25
    t = np.arange(seg) * 2 * np.pi / seg; P = np.stack([np.outer(r * s, np.cos(t)), np.outer(r * c, np.ones(seg)), np.outer(r * s, np.sin(t))], -1).reshape(-1, 3); f = grid(len(a), seg, True); return P, f[:, ::-1]


def iris(pupil=2.0, n=56, seg=384, seed=3):
    """bowl of the iris with fibres, pits and the wavy ring; returns points, faces, colour value 0 to 1 (light), distance from the middle"""
    r = np.random.default_rng(seed); u = np.linspace(0, 1, n); t = np.arange(seg) * 2 * np.pi / seg; U, T = np.meshgrid(u, t, indexing="ij")
    ph = r.uniform(0, 6.28, 40); fr = r.integers(20, 110, 40); wob = sum(np.sin(fr[i] * T + ph[i] + U * r.uniform(-3, 3)) * r.uniform(.4, 1) for i in range(40)) / 5.0
    low = sum(np.sin(k * T + ph[k]) / k for k in range(2, 8)); ring = .30 + .035 * low + .02 * np.sin(23 * T + ph[9])                          # the wavy ring between inner and outer part
    fib = np.clip(wob, -1.6, 1.6); d = U - ring; bump = .16 * np.exp(-(d / .05) ** 2) + .055 * fib * (.4 + .6 * U) * np.clip(U / .06, 0, 1) * np.clip((1 - U) / .06, 0, 1)
    pits = np.zeros_like(U)
    for k in range(34):
        a, b, w, l = r.uniform(0, 6.283), r.uniform(.33, .62), r.uniform(.03, .075), r.uniform(.05, .11); q = (T - a + np.pi) % (2 * np.pi) - np.pi; pits += np.exp(-(q / w) ** 2 - ((U - b) / l) ** 2)
    pits = np.clip(pits, 0, 1); furrow = sum(np.exp(-((U - c - .012 * np.sin(3 * T + i)) / .012) ** 2) for i, c in enumerate((.72, .81, .89)))
    R = pupil * (1 + .012 * np.sin(3 * T + 1) + .006 * np.sin(29 * T)) * (1 - U) + 6.15 * LIMB / 5.9 * U; Y = 9.95 - .55 * U + .12 * np.sin(np.pi * U) + bump - .14 * pits - .05 * furrow - .5 * np.exp(-(U / .02) ** 2)
    P = np.stack([R * np.cos(T), Y, R * np.sin(T)], -1).reshape(-1, 3); v = np.clip(.42 + .20 * fib + .30 * np.exp(-((d - .03) / .10) ** 2) - .32 * pits - .18 * furrow, 0, 1) * (1 - .75 * np.clip((U - .80) / .2, 0, 1) ** 1.5); v *= np.clip(U / .035, .05, 1)
    return P, grid(n, seg, True)[:, ::-1], v.ravel(), U.ravel()


def backing():
    """a dark cup behind the iris"""
    a = np.linspace(.01, 1.0, 10); t = np.arange(48) * 2 * np.pi / 48; R = 6.1 * LIMB / 5.9 * a; P = np.stack([np.outer(R, np.cos(t)), np.outer(9.0 - 0 * a - 1.8 * (1 - a), np.ones(48)), np.outer(R, np.sin(t))], -1).reshape(-1, 3); return P, grid(10, 48, True)[:, ::-1]


# ---------------------------------------------------------------- the wet line along the lower lid (and a thinner one above)
def tears(a, side):
    """a thin round bead where the lid meets the ball. Same muscles as the skin, evaluated a little inside the lid edge"""
    out, fs, o = [], [], 0
    for low in (True, False):
        xs = np.linspace(17.5, 44.0, 90) if low else np.linspace(20, 43.5, 90); u = muscles._lids(xs, a); z = u[:, 1] + .12 if low else u[:, 0] - .06; X = xs - EX; rr = 12.28; y = np.sqrt(np.maximum(rr ** 2 - X ** 2 - z ** 2, .5)); C = np.stack([xs, y, z], 1)
        t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = C - [EX, 0, 0]; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(t, n); k = np.sin(np.linspace(.05, np.pi - .05, 90)) ** .5
        rad = (.34 if low else .16) * k * (1 + .18 * np.sin(xs * 1.9) * (1 if low else 0)); th = np.arange(8) * 2 * np.pi / 8; P = C[:, None] + rad[:, None, None] * (np.cos(th)[None, :, None] * n[:, None] * .8 + np.sin(th)[None, :, None] * b[:, None] * 1.25)
        out.append(P.reshape(-1, 3)); fs.append(grid(90, 8, True) + o); o += 90 * 8
    P = np.concatenate(out); P[:, 0] *= side; f = np.concatenate(fs); return P, f if side > 0 else f[:, ::-1]


# ---------------------------------------------------------------- teeth
UP = [(8.7, 10.4, 7.2), (6.9, 9.2, 6.4), (7.8, 10.2, 8.0), (7.1, 8.6, 9.0), (6.8, 8.0, 9.2), (10.0, 7.6, 10.6), (9.4, 7.0, 10.4)]              # width, height, depth from the middle outwards
LO = [(5.4, 9.0, 6.0), (6.0, 9.3, 6.3), (6.9, 10.4, 7.6), (7.1, 8.8, 7.9), (7.2, 8.4, 8.4), (10.8, 7.8, 10.2), (10.2, 7.2, 10.0)]


def tooth(w, h, d, kind, up, r):
    """one crown: y = outwards, z = from the biting edge (0) up to the neck (h). kind 0 cutting, 1 eye tooth, 2 cheek tooth"""
    n, m = 22, 36; v = np.linspace(0, 1, n) ** 1.15; t = np.arange(m) * 2 * np.pi / m; V, T = np.meshgrid(v, t, indexing="ij"); c, s = np.cos(T), np.sin(T); e = 2 / (2.9 if kind < 2 else 3.2)
    wide = np.interp(V, [0, .05, .16, .40, 1], [.80, .93, 1, .985, .74] if kind == 0 else [.30, .52, .86, 1, .76] if kind == 1 else [.62, .84, .97, 1, .82]); deep = np.interp(V, [0, .05, .3, .7, 1], [.13, .20, .46, .86, .96] if kind == 0 else [.16, .30, .62, .95, 1.0] if kind == 1 else [.55, .74, .94, 1, .92])
    x = np.sign(c) * np.abs(c) ** e * wide * w / 2; y = np.sign(s) * np.abs(s) ** (e * 1.1) * deep * d / 2; front = np.interp(V, [0, .3, .65, 1], [-.55, .10, .35, .0]); y = y + d / 2 * (1 - deep) * (.86 if kind == 0 else .6 if kind == 1 else .1) + front * .8
    y -= .5 * (np.abs(x) / (w / 2)) ** 2 * (s > 0) * (1.0 if kind < 2 else .6)                               # the face of the tooth is curved across
    y -= .10 * (np.exp(-((x - w * .17) / .6) ** 2) + np.exp(-((x + w * .17) / .6) ** 2)) * (s > 0) * np.clip(1 - V * 1.6, 0, 1) * (kind == 0)
    z = V * h; z = z + .28 * (kind == 0) * (1 - V) ** 4 * (np.abs(x) / (w / 2)) ** 3 * h * .1 + r.normal(0, .05); z = z + (kind == 2) * (1 - V) ** 3 * .9 * (np.cos(2 * np.pi * x / w) * .5 - np.abs(y) / d)
    P = np.stack([x, y, z], -1).reshape(-1, 3); f = grid(n, m, True); P = np.vstack([P, [[0, P[:m, 1].mean(), .12]]]); cap = np.array([[len(P) - 1, (j + 1) % m, j, j] for j in range(m)]); return P, np.vstack([f, cap])


def arch(up, L):
    """middle line of the row of teeth: point and outward way for a length s along it (mm, 0 = middle)"""
    A, B, y0 = (27.0, 39.0, -18.5) if up else (25.0, 36.0, -19.4); th = np.linspace(0, np.pi / 2 * 1.02, 600); p = np.stack([A * np.sin(th) ** .95, y0 + B * np.cos(th) ** .92 if False else y0 + B * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .95], 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); return lambda q: (np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], -1), np.stack([np.interp(q, s, n[:, 0]), np.interp(q, s, n[:, 1])], -1))


def jaw(up, a, seed=5):
    """teeth and gum of one jaw. Returns [(name, points, faces, value)] ; value: teeth 0 at the edge to 1 at the neck, gum 0 at the rim to 1 deep"""
    r = np.random.default_rng(seed + up); L = a[LIPZ]; at = arch(up, L); T, F, val, o, own = [], [], [], 0, []; edge = L - 2.6 if up else L - 1.4; sgn = 1 if up else -1; marks = []
    for side in (1, -1):
        s = 0.0
        for i, (w, h, d) in enumerate(UP if up else LO):
            kind = 0 if i < 2 else 1 if i == 2 else 2; P, f = tooth(w * r.uniform(.978, 1.0), h, d, kind, up, r); q = s + w / 2; s += w; c, n = at(np.array(q)); turn = r.normal(0, .075) + (.10 if i == 1 and up else 0); tilt = r.normal(0, .035) + (.16 if up else .13) * (kind < 2)
            y, z = P[:, 1] * np.cos(tilt) - P[:, 2] * np.sin(tilt), P[:, 2] * np.cos(tilt) + P[:, 1] * np.sin(tilt); x = P[:, 0] * np.cos(turn) - y * np.sin(turn); y = y * np.cos(turn) + P[:, 0] * np.sin(turn); y -= d / 2 * .82
            t = np.array([n[1], -n[0]]); lift = (.7 if i == 1 else .1 if i == 2 else 0) if up else (.5 if i > 2 else 0); lift += (ARC * q * q if up else 0) + r.normal(0, .22); own.append(np.full(len(P), r.random(), 'f4')); push_ = r.normal(0, .28); c = c + n * push_
            W = np.stack([c[0] + x * t[0] + y * n[0], c[1] + x * t[1] + y * n[1], edge + sgn * (z + lift)], 1); W[:, 0] *= side; f = f if (side > 0) != up else f[:, ::-1]
            T.append(W); F.append(f + o); o += len(W); vv = np.clip(P[:, 2] / h, 0, 1); val.append(vv); marks.append((side * q, w, h + lift, d))
    out = [("teeth", np.concatenate(T), np.concatenate(F), np.floor(np.concatenate(own) * 64) + np.clip(np.concatenate(val), 0, .98))]
    # gum: a band whose rim runs in arcs round the necks, with points between the teeth
    S = np.linspace(-49, 49, 700); K = np.linspace(0, 1, 26); M = np.array(sorted(marks)); i = np.abs(S[:, None] - M[:, 0]).argmin(1); q = np.clip((S - M[i, 0]) / (M[i, 1] / 2), -1, 1); rim = M[i, 2] - .4 - 3.4 * np.abs(q) ** 2.6; rim = np.convolve(np.pad(rim, 3, mode="edge"), np.ones(7) / 7, "valid")
    c, n = at(np.abs(S)); G = []
    for front in (1, -1):
        for k in K:
            deepz = 13.0 if up else 5.2; z = rim + (k * deepz); out_ = (.10 + 1.25 * np.clip(k * 7, 0, 1) ** .5 - 1.0 * np.abs(q) ** 2 * np.exp(-k * 5) + .55 * (1 - q ** 2) * np.exp(-((k - .35) / .3) ** 2) - (2.5 if up else 9.5) * k ** 2) if front > 0 else (-M[i, 3] * .9 - .4 - 2 * k)
            lean = -(rim + k * deepz) * (.14 if up else .02); x = c[:, 0] + n[:, 0] * (out_ + lean); y = c[:, 1] + n[:, 1] * (out_ + lean); G.append(np.stack([x * np.sign(S + 1e-9), y, edge + sgn * z], 1))
    n1 = len(K); f = grid(n1, len(S)); P1, P2 = np.concatenate(G[:n1]), np.concatenate(G[n1:]); fl = lambda f, b: f[:, ::-1] if b else f; bridge = grid(2, len(S)); bridge = np.where(bridge >= len(S), bridge - len(S) + len(P1), bridge)
    P = np.vstack([P1, P2]); f = np.vstack([fl(f, not up), fl(f + len(P1), up), fl(bridge, up)]); v = np.concatenate([np.repeat(K, len(S))] * 2); out.append(("gum", P, f, v)); return out


def tongue(a):
    n, m = 40, 48; u = np.linspace(0, 1, n); t = np.arange(m) * 2 * np.pi / m; U, T = np.meshgrid(u, t, indexing="ij"); r = np.sin(np.pi * np.clip(U * .93 + .07, 0, 1) ** .62) ** .55; x = 19.5 * r * np.cos(T); z = 8.5 * r * np.sin(T); z = z - 1.7 * np.exp(-(x / 2.6) ** 2) * (np.sin(T) > 0)
    y = 11.5 - 50 * U; z = a[LIPZ] - 11.5 + z + 6.5 * np.sin(np.pi * U) ; return np.stack([x, y, z], -1).reshape(-1, 3), grid(n, m, True)
