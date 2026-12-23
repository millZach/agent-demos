"""Things made of numpy: feathers, seeds, grass, lanterns, houses. Each returns (points, faces, uv, attributes) or makes the object."""
import math
import numpy as np
from kit import rng, ss, unit, tube, lathe, grid_faces, join, fbm


def feather(seed=0, L=1.0, W=.5, nb=64, rows=5, droop=.12, side=.03, camber=.10, loose=0.0, base=.10, point=.75, angle=(62, 24), curl=0.0, quill=.012, splits=3, bare=0.0):
    """A feather built barb by barb. Lies along +y from its quill at 0, upper side = +z, tip bends down.
    loose 0..1 = barbs stand apart like a plume. uv = place in the feather (0..1 across, 0..1 along). attrs: t = along the barb, r = random per barb, shaft."""
    r = rng(seed); parts = []

    def spine(s):
        return np.stack([side * L * s ** 2, L * (s - .10 * droop * s ** 3), -droop * L * s ** 2 + .03 * L * np.sin(s * 3)], -1)
    s = base + (1 - base) * (np.arange(nb) + .5) / nb; hw = W / 2 * np.clip(np.sin(math.pi * np.clip((s - base) / (1 - base), 0, 1) ** point), 0, 1) ** .55 + .02 * W
    hw = np.where(s > .9, hw * (1 - .25 * ((s - .9) / .1) ** 2), hw)
    if bare:
        hw = np.where(s < bare, W / 2 * (.35 + .25 * r.random(nb)), hw)
    t = np.linspace(0, 1, rows); step = L * (1 - base) / nb
    for sg in (-1, 1):
        cut = np.zeros(nb)
        for c in r.choice(np.arange(int(nb * .15), int(nb * .92)), splits, replace=False):
            cut += np.where(np.arange(nb) >= c, 1, 0) * r.uniform(-7, 3) * np.exp(-np.maximum(np.arange(nb) - c, 0) / (nb * .10))
        a = np.radians(np.interp(s, [base, 1], angle) + cut + r.normal(0, 1.2 + 9 * loose, nb)); le = hw / np.sin(np.maximum(a, .2)) * (1 + r.normal(0, .025 + .22 * loose, nb))
        tan = unit(spine(s + .01) - spine(s - .01)); out = unit(np.cross(tan, np.broadcast_to([0, 0, 1.0], tan.shape))) * sg; up = unit(np.cross(out * sg, tan))
        ang = a[:, None] * (1 - .30 * t[None] ** 1.5)                       # barbs sweep towards the tip
        d = np.cumsum(np.concatenate([np.zeros((nb, 1)), np.diff(np.broadcast_to(t, (nb, rows)), axis=1)], 1)[..., None] * (tan[:, None] * np.cos(ang)[..., None] + out[:, None] * np.sin(ang)[..., None]), axis=1) * le[:, None, None]
        z = camber * W * (np.sin(t * math.pi * .55) * .8)[None] - camber * W * 1.1 * t[None] ** 2 + r.normal(0, .004 + .05 * loose, nb)[:, None] * W * t[None] + curl * le[:, None] * t[None] ** 2.2
        c = spine(s)[:, None] + d + up[:, None] * z[..., None]
        wid = step * np.sin(np.maximum(a, .25)) * (1.18 - .75 * loose) * (1 - .55 * ss(.7, 1.02, t))[:, None] / 2; roll = r.normal(0, .10 + .5 * loose, nb)
        wd = tan[:, None] * np.sin(ang)[..., None] - out[:, None] * np.cos(ang)[..., None]; wd = wd * np.cos(roll)[:, None, None] + up[:, None] * np.sin(roll)[:, None, None]; w2 = wid.T[..., None]
        v = np.stack([c - wd * w2, c + wd * w2], 2).reshape(-1, 3)          # nb, rows, 2
        k = (np.arange(nb)[:, None] * rows + np.arange(rows - 1)[None]).ravel() * 2; f = np.stack([k, k + 1, k + 3, k + 2], 1) if sg > 0 else np.stack([k, k + 2, k + 3, k + 1], 1)
        flat = np.repeat(np.stack([d[..., 0] / W + .5 + 0 * d[..., 0], (spine(s)[:, None, 1] + d[..., 1]) / L], -1), 2, axis=1).reshape(-1, 2)
        parts.append((v, f, flat, dict(t=np.repeat(np.broadcast_to(t, (nb, rows)).ravel(), 2), r=np.repeat(r.random(nb), rows * 2), shaft=np.zeros(nb * rows * 2))))
    q = np.linspace(-.02, .985, 14); v, f, u = tube(spine(q) + [0, 0, quill * L * .25], quill * L * (1 - q.clip(0) * .85), 5)
    parts.append((v, f, np.c_[np.full(len(v), .5), np.repeat(q, 5)], dict(t=np.zeros(len(v)), r=np.full(len(v), .5), shaft=np.ones(len(v))))); return join(parts)


def wing(seed=0, span=1.0, n=11, nb=18):
    """A bird's right wing of single feathers, spread along +x from the shoulder at 0, front edge = +y."""
    r = rng(seed); parts = []
    for row, (cnt, ln, wd, y0, zz) in enumerate(((n, .62, .13, .0, 0), (n + 2, .34, .12, .03, .012), (n + 4, .19, .10, .05, .024))):
        for i in range(cnt):
            k = (i + .5) / cnt; v, f, u, a = feather(seed * 50 + row * 20 + i, 1, .28 if row == 0 else .42, nb, 3, .10, .05 * (k - .4), .1, 0, .06, splits=1, quill=.014)
            l = span * ln * (.72 + .55 * math.sin(k * 2.4)) * r.uniform(.95, 1.05); ang = math.radians(180 + 8 - 98 * k ** 1.5); d = np.array([-math.sin(ang), math.cos(ang), 0]); x = np.array([-d[1], d[0], 0]) * -1
            o = np.array([span * (.05 + .62 * k), span * (.02 + .14 * math.sin(k * 2.9) - row * -.02), zz * span + .012 * span * math.sin(k * 3) + i * .0012 * span])
            parts.append((o + (v[:, :1] * x + v[:, 1:2] * d) * l + np.array([0, 0, 1.0]) * v[:, 2:] * l, f, u, a))
    return join(parts)


def blob(n=20, m=28):
    """Unit ball, long axis y."""
    th = np.linspace(.001, math.pi - .001, n); ph = np.arange(m) * 2 * math.pi / m
    v = np.stack([np.sin(th)[:, None] * np.cos(ph), np.broadcast_to(np.cos(th)[:, None], (n, m)), np.sin(th)[:, None] * np.sin(ph)], -1).reshape(-1, 3); return v, grid_faces(n, m, True)


def umbrella(seed=0, hairs=54, rows=6, thick=.0032, stalk=1.0, side=3):
    """The flying part of a dandelion seed, 1 m across: seed at the bottom (z = -stalk), stalk, a dish of fine hairs on top at z = 0."""
    r = rng(seed); parts = []; w = (np.arange(hairs) + r.uniform(-.4, .4, hairs)) * 2 * math.pi / hairs * 1.0; lift = r.normal(.34, .10, hairs); ln = .5 * r.normal(1, .06, hairs)
    for i in range(hairs):
        s = np.linspace(0, 1, rows); e = lift[i] * (1 - .55 * s); d = np.array([math.cos(w[i]), math.sin(w[i])]); p = np.stack([d[0] * s * ln[i], d[1] * s * ln[i], ln[i] * s * e + r.normal(0, .01) * s], 1)
        v, f, u = tube(p, thick * (1 - .6 * s), 3); parts.append((v, f, np.c_[np.repeat(s, 3), np.full(len(v), .8)], dict(t=np.repeat(s, 3))))
        for j in range(side):
            a = r.uniform(.35, .95); b = np.array([np.interp(a, s, p[:, k]) for k in range(3)]); q = w[i] + r.choice([-1, 1]) * r.uniform(.35, .7); e2 = b + np.array([math.cos(q), math.sin(q), r.uniform(0, .5)]) * .10
            v, f, u = tube(np.stack([b, (b + e2) / 2 + [0, 0, .004], e2]), thick * .55, 3); parts.append((v, f, np.c_[np.full(len(v), .9), np.full(len(v), .8)], dict(t=np.full(len(v), .9))))
    z = np.linspace(0, -stalk, 7); v, f, u = tube(np.stack([.012 * np.sin(z * 4), .01 * np.cos(z * 3), z], 1), np.linspace(.0045, .006, 7), 5); parts.append((v, f, np.c_[np.zeros(len(v)), np.full(len(v), .4)], dict(t=np.zeros(len(v)))))
    v, f, u = lathe([(.001, -stalk - .19), (.012, -stalk - .16), (.024, -stalk - .09), (.022, -stalk - .03), (.006, -stalk + .005)], 8); v[:, 0] *= 1 + .12 * np.sin(v[:, 2] * 90); parts.append((v, f, np.c_[np.zeros(len(v)), np.zeros(len(v))], dict(t=np.zeros(len(v)))))
    return join(parts)


def tuft(seed=0, blades=26, h=1.0, spread=.35, rows=5, width=.022, bend=.5):
    """Grass: narrow folded blades. attrs: t = height along the blade."""
    r = rng(seed); parts = []
    for i in range(blades):
        a = r.uniform(0, 6.283); o = np.array([math.cos(a), math.sin(a)]) * spread * math.sqrt(r.random()); q = a + r.normal(0, .8); l = h * r.uniform(.55, 1.05); b = bend * r.uniform(.3, 1.3); s = np.linspace(0, 1, rows)
        d = np.array([math.cos(q), math.sin(q)]); x = np.stack([o[0] + d[0] * b * l * s ** 2, o[1] + d[1] * b * l * s ** 2, l * (s - .28 * b * s ** 3)], 1); n = np.array([-d[1], d[0], 0]); w = width * (1 - s ** 2.2) * r.uniform(.7, 1.2) + .0008
        v = np.stack([x - n * w[:, None], x + np.array([0, 0, -1.0]) * w[:, None] * .5, x + n * w[:, None]], 1).reshape(-1, 3); parts.append((v, grid_faces(rows, 3), np.c_[np.tile([0, .5, 1], rows), np.repeat(s, 3)], dict(t=np.repeat(s, 3), r=np.full(rows * 3, r.random()))))
    return join(parts)


def peacock(seed=0, nb=250):
    """A feather of the train, 1 long: thin stem with loose single barbs, closed vane with the eye at the end."""
    r = rng(seed); lo = feather(seed, 1, .30, int(nb * .8), 7, .30, .05 * r.choice([-1, 1]), .10, .55, .03, .9, (58, 34), -.10, .0042, 6); ey = feather(seed + 1, 1, .125, int(nb * .62), 5, .30, 0, .10, .0, .74, .92, (58, 20), 0, .0042, 2)
    v, f, u, a = lo; sp = lambda y: .30 * y ** 2                             # keep the loose barbs short near the eye
    k = 1 - .62 * ss(.60, .92, u[:, 1]); v = v.copy(); v[:, 0] *= k; u = u.copy(); u[:, 0] = .5 + v[:, 0] / .125; w, f2, u2, a2 = ey; side = .05 * w[:, 1] ** 2
    a["eye"] = np.zeros(len(v)); a2["eye"] = np.ones(len(w)); return join([(v, f, u, a), (w + [0, 0, .004], f2, u2, a2)])


# ---------------------------------------------------------------- terraces
_E = [[], [(0, 3)], [(1, 0)], [(1, 3)], [(2, 1)], [(0, 3), (2, 1)], [(2, 0)], [(2, 3)], [(3, 2)], [(0, 2)], [(1, 0), (3, 2)], [(1, 2)], [(3, 1)], [(0, 1)], [(3, 0)], []]


def contour(X, Y, H, L):
    """The line H = L on a grid (Y rows, X columns). -> points (m, 2), segments (k, 2) with the high side on their left."""
    b = H >= L; h = b[:, :-1] != b[:, 1:]; v = b[:-1] != b[1:]; ih = np.full(h.shape, -1); ih[h] = np.arange(h.sum()); iv = np.full(v.shape, -1); iv[v] = np.arange(v.sum()) + h.sum()
    j, i = np.nonzero(h); t = (L - H[j, i]) / (H[j, i + 1] - H[j, i]); p = [np.stack([X[i] + t * (X[i + 1] - X[i]), Y[j]], 1)]; j, i = np.nonzero(v); t = (L - H[j, i]) / (H[j + 1, i] - H[j, i]); p.append(np.stack([X[i], Y[j] + t * (Y[j + 1] - Y[j])], 1))
    case = b[:-1, :-1] + 2 * b[:-1, 1:] + 4 * b[1:, 1:] + 8 * b[1:, :-1]; ed = [ih[:-1], iv[:, 1:], ih[1:], iv[:, :-1]]; s = []
    for c in range(1, 15):
        for q, r in _E[c]:
            k = case == c; s.append(np.stack([ed[q][k], ed[r][k]], 1))
    return np.concatenate(p), np.concatenate(s) if s else np.zeros((0, 2), int)


def flats(X, Y, H, L, top):
    """The flat floor {H >= L}, cut off exactly at the line, only where some of the cell lies below `top`. -> points (n, 2), triangles"""
    b = H >= L; ny, nx = H.shape; c = [b[:-1, :-1], b[:-1, 1:], b[1:, 1:], b[1:, :-1]]; lo = np.minimum.reduce([H[:-1, :-1], H[:-1, 1:], H[1:, 1:], H[1:, :-1]]); use = (c[0] | c[1] | c[2] | c[3]) & (lo < top); j, i = np.nonzero(use)
    if not len(j):
        return np.zeros((0, 2)), np.zeros((0, 3), int)
    q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; P, M = [], []
    for a in range(4):
        (j0, i0), (j1, i1) = q[a], q[(a + 1) % 4]; h0, h1 = H[j0, i0], H[j1, i1]; P.append(np.stack([X[i0], Y[j0]], 1)); M.append(h0 >= L); d = np.where(np.abs(h1 - h0) < 1e-9, 1e-9, h1 - h0); t = np.clip((L - h0) / d, 0, 1); P.append(np.stack([X[i0] + t * (X[i1] - X[i0]), Y[j0] + t * (Y[j1] - Y[j0])], 1)); M.append((h0 >= L) != (h1 >= L))
    P, M = np.stack(P, 1), np.stack(M, 1); o = np.argsort(~M, axis=1, kind="stable"); P = np.take_along_axis(P, o[..., None], 1); n = M.sum(1); T = []
    base = np.arange(len(j)) * 8
    for k in range(1, 7):
        w = n > k + 1; T.append(np.stack([base[w], base[w] + k, base[w] + k + 1], 1))
    return P.reshape(-1, 2), np.concatenate(T)


def pick(v, f):
    """Throws out points no face uses and joins equal ones."""
    u, inv = np.unique(np.round(v[f.ravel()], 4), axis=0, return_inverse=True); f = inv.reshape(f.shape); return u, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]


def box(c, s, turn=0.0):
    """A beam: middle c, full size s, turned round z."""
    v = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * s; a, b = math.cos(turn), math.sin(turn); v = np.stack([v[:, 0] * a - v[:, 1] * b, v[:, 0] * b + v[:, 1] * a, v[:, 2]], 1) + c
    return v, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]), None, {}


def leafroof(l, w, h, z, lift=.5, sag=.35, over=.0, nu=33, nv=25, thick=.10):
    """A roof like two leaves leaning together: the ridge sags in the middle, the eaves swing up and out into points. Long way along x. Rows of shingles are part of the shape."""
    parts = []
    for sd in (-1, 1):
        u = np.linspace(-1, 1, nu); t = np.linspace(0, 1, nv); U, V = np.meshgrid(u, t, indexing="ij"); half = l / 2 * (1 + .22 * V ** 2 + .05); x = U * half; bulge = 1 - .30 * np.abs(U) ** 3 * V; y = sd * w / 2 * V * bulge * (1 + .10 * np.cos(U * math.pi / 2))
        ridge = z + h * (1 - sag * (1 - np.abs(U) ** 2.2)); drop = h * 1.0 * (1.25 * V - .42 * V ** 2.4); Z = ridge - drop + lift * V ** 3 * np.abs(U) ** 3.0 + .05 * V; step = (V * 9) % 1.0; Z = Z + .035 * step
        top = np.stack([x, y, Z], -1); bot = top - [0, 0, thick]; f = grid_faces(nu, nv); f = f if sd < 0 else f[:, ::-1]; n = nu * nv; v = np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)]); e = np.concatenate([np.arange(nu) * nv + nv - 1]); q = np.stack([e[:-1], e[1:], e[1:] + n, e[:-1] + n], 1)
        g1 = np.arange(nv); s1 = np.stack([g1[:-1], g1[1:], g1[1:] + n, g1[:-1] + n], 1); g2 = (nu - 1) * nv + np.arange(nv); s2 = np.stack([g2[:-1], g2[1:], g2[1:] + n, g2[:-1] + n], 1); uv = np.concatenate([np.stack([x, V * w / 2 + 0 * x], -1).reshape(-1, 2)] * 2)
        parts.append((v, np.concatenate([f, f[:, ::-1] + n, q, s1, s2]), uv, {}))
    return join(parts)


# ---------------------------------------------------------------- plants of the terraces and the meadow
def tree(seed=0, kind="pads", clumps=15, leaves=95):
    """A tree about 1 high: a bent trunk and clumps of single leaves. pads = flat layers one above the other, round = one full crown.
    attrs: t = how far out in its clump, r = random, shaft = wood."""
    r = rng(seed); parts = []; s = np.linspace(0, 1, 9); bx, by = r.uniform(-.12, .12, 2); tr = np.stack([bx * np.sin(s * 3) + .03 * np.sin(s * 9), by * np.sin(s * 2.6), .86 * s], 1)
    v, f, u = tube(tr, .030 * (1 - .75 * s) + .006, 6); parts.append((v, f, u, dict(t=np.zeros(len(v)), r=np.full(len(v), .5), shaft=np.ones(len(v)))))
    for i in range(clumps):
        k = (i + .5) / clumps; a = i * 2.4 + r.uniform(-.4, .4)
        if kind == "pads":
            z = .30 + .62 * k; rad = .30 * (1 - .75 * k) * r.uniform(.6, 1.1); size = np.array([.17, .17, .055]) * r.uniform(.8, 1.25) * (1.1 - .5 * k)
        else:
            z = .42 + .46 * k; rad = .27 * math.sin(math.pi * min(1, .25 + .72 * k)) * r.uniform(.4, 1.1); size = np.array([.155, .155, .12]) * r.uniform(.8, 1.2)
        b = np.array([np.interp(z * .9, tr[:, 2], tr[:, 0]), np.interp(z * .9, tr[:, 2], tr[:, 1]), min(z, .84) - .10]); c = np.array([b[0] + math.cos(a) * rad, b[1] + math.sin(a) * rad, z]); q = np.linspace(0, 1, 5)[:, None]; v, f, u = tube(b + (c - b) * q + [0, 0, .02] * np.sin(q * math.pi), .010 * (1 - .7 * q[:, 0]) + .002, 4); parts.append((v, f, u, dict(t=np.zeros(len(v)), r=np.full(len(v), .5), shaft=np.ones(len(v)))))
        d = unit(r.normal(0, 1, (leaves, 3))); d[:, 2] = np.where(d[:, 2] < -.2, -d[:, 2], d[:, 2]); m = r.random(leaves) ** .40; p = c + d * m[:, None] * size; n = unit(d * [1, 1, 1.6] + r.normal(0, .55, (leaves, 3))); x = unit(np.cross(n, unit(r.normal(0, 1, (leaves, 3))))); y = np.cross(n, x); w, h = .013 * r.uniform(.7, 1.3, leaves)[:, None], .030 * r.uniform(.7, 1.3, leaves)[:, None]
        v = np.stack([p - y * h, p + x * w + n * .004, p + y * h, p - x * w + n * .004], 1).reshape(-1, 3); f = np.arange(leaves * 4).reshape(-1, 4); parts.append((v, f, np.tile([[.5, 0], [1, .5], [.5, 1], [0, .5]], (leaves, 1)), dict(t=np.repeat(m * (.5 + .5 * d[:, 2]), 4), r=np.repeat(r.random(leaves), 4), shaft=np.zeros(leaves * 4))))
    return join(parts)


def panicle(seed=0, h=1.0, n=34):
    """A tall grass in seed: thin bent stalk, a loose head of small husks. t: 0 stalk, 1 husk."""
    r = rng(seed); s = np.linspace(0, 1, 12); b = r.uniform(.10, .24); p = np.stack([b * h * s ** 3, .03 * np.sin(s * 4), h * (s - .06 * s ** 3)], 1); v, f, u = tube(p, .0035 * (1 - .6 * s), 4); parts = [(v, f, u, dict(t=np.zeros(len(v)), r=np.full(len(v), .5)))]
    bv, bf = blob(5, 5)
    for i in range(n):
        q = .70 + .30 * (i + r.random()) / n; c = np.array([np.interp(q, s, p[:, k]) for k in range(3)]); a = i * 2.4; o = (1 - q) / .30; d = np.array([math.cos(a), math.sin(a), .9]); e = c + unit(d) * (.012 + .055 * o ** .7) * h * r.uniform(.6, 1.2); v, f, u = tube(np.stack([c, (c + e) / 2 + [0, 0, .004], e]), .0014, 3); parts.append((v, f, u, dict(t=np.full(len(v), .4), r=np.full(len(v), .5))))
        z = unit(d * [.5, .5, 1] + [.25, 0, 0]); x = unit(np.cross(z, [.3, 1, .1])); y = np.cross(z, x); w = bv * [.0036, .017, .0036] * h ** .3; parts.append((e + w[:, :1] * x + w[:, 1:2] * z + w[:, 2:] * y, bf, None, dict(t=np.ones(len(w)), r=np.full(len(w), r.random()))))
    return join(parts)


def flower(seed=0, petals=9, rows=1, cup=.35, h=.8, size=.075, narrow=.42):
    """A meadow flower on its stalk, h high. t: 0 stalk, .5 middle, 1 petal (uv.y runs along the petal)."""
    r = rng(seed); s = np.linspace(0, 1, 9); b = r.uniform(-.10, .10, 2); p = np.stack([b[0] * s ** 2, b[1] * s ** 2, h * s], 1); v, f, u = tube(p, .0042 * (1 - .3 * s), 5); parts = [(v, f, u, dict(t=np.zeros(len(v)), r=np.full(len(v), .5)))]; top = p[-1]; ax = unit(np.array([b[0] * 2, b[1] * 2 - .45, h])); x = unit(np.cross(ax, [0, 1, .2])); y = np.cross(ax, x)
    for row in range(rows):
        for i in range(petals):
            a = 2 * math.pi * (i + .5 * row) / petals + r.normal(0, .06); l = size * (1 - .22 * row) * r.uniform(.9, 1.08); U, V = np.meshgrid(np.linspace(-1, 1, 4), np.linspace(0, 1, 6), indexing="ij"); wd = l * narrow * np.sin(np.clip(V * .86 + .10, 0, 1) * math.pi) ** .7; el = cup + .30 * row + r.normal(0, .08); rr = V * l; zz = l * (el * V + .25 * np.sin(V * 3) - .22 * V ** 2.5) + .10 * wd * U ** 2; d, e = math.cos(a) * x + math.sin(a) * y, -math.sin(a) * x + math.cos(a) * y
            v = (top + rr[..., None] * d * math.cos(el * .6) + (U * wd)[..., None] * e + zz[..., None] * ax * .6).reshape(-1, 3); parts.append((v, grid_faces(4, 6), np.stack([U * .5 + .5, V], -1).reshape(-1, 2), dict(t=np.ones(len(v)), r=np.full(len(v), r.random()))))
    bv, bf = blob(7, 10); w = bv * [.24, .16, .24] * size; parts.append((top + w[:, :1] * x + w[:, 1:2] * ax + w[:, 2:] * y + ax * size * .10, bf, None, dict(t=np.full(len(w), .5), r=np.full(len(w), .5)))); return join(parts)
