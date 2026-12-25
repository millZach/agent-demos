"""Hold Still, green: low plants. Every function returns a soup with its foot at the origin; colour data as in green_mesh."""
import numpy as np
import green_mesh as G
from green_mesh import nrm, turn, Cords, GA
UP = np.array([0, 0, 1.])


def leaflets(p, d, n, L, W, g, rnd, dead=0., cup=.25):
    """small pointed oval leaves: 6 triangles each, a little folded along the middle"""
    N = len(p); d = nrm(d); s = nrm(np.cross(d, n)); n = np.cross(s, d); L = np.broadcast_to(L, N)[:, None]; W = np.broadcast_to(W, N)[:, None]; f = n * W * cup
    v = np.stack([p, p + d * L * .35 + s * W + f, p + d * L * .35, p + d * L * .35 - s * W + f, p + d * L * .72 + s * W * .7 + f * .7, p + d * L * .72 - s * W * .7 + f * .7, p + d * L - n * W * .3], 1); F = np.array([[0, 1, 2], [0, 2, 3], [2, 1, 4], [2, 4, 6], [2, 6, 5], [2, 5, 3]]); c = np.zeros((N, 7, 4)); c[..., 0] = np.broadcast_to(rnd, N)[:, None]; c[..., 2] = np.linspace(0, 1, 7)[None]; c[..., 3] = np.broadcast_to(dead, N)[:, None]
    return G.soup(v.reshape(-1, 3), (F[None] + np.arange(N)[:, None, None] * 7).reshape(-1, 3), c.reshape(-1, 4))


def fern(seed, H=.85, dead=0.):
    """bracken: 4 to 7 arching fronds, three times divided: long narrow side fronds with air between them, each with small blunt leaflets"""
    g = np.random.default_rng(seed); n = g.integers(4, 8); a = np.arange(n) * GA + g.normal(0, .4, n); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); h = H * g.uniform(.55, 1.12, n)
    S = Cords(f * g.uniform(.02, .20, n)[:, None], UP + f * .25, h * g.uniform(.45, .62, n), f * .20, .0042, .003, g.random(n), .55, .35); e, d = S.at(np.arange(n), np.ones(n)); A = Cords(e, nrm(d * .75 + f * .55 + UP * .25), h * g.uniform(.75, 1.05, n), f * .25 - UP * g.uniform(.30, .62, n)[:, None], .003, .0008, S.rnd, .3, 0.); out = [S.tubes(5, 4), A.tubes(8, 3)]; up = nrm(np.cross(np.cross(A.d, UP), A.d))
    for k in range(n):
        m = 11; t = np.repeat(1 - (1 - (np.arange(m) + .5) / (m + .3)) ** .85, 2); s = np.tile([1., -1.], m); p, d = A.at(np.full(2 * m, k), np.clip(t + g.normal(0, .008, 2 * m), 0, .99)); u = nrm(np.cross(np.cross(d, UP), d)); side = nrm(np.cross(d, u)); L = A.L[k] * .56 * (1 - t) ** .9 * g.uniform(.8, 1.12, 2 * m) + .012; tw = g.normal(0, .16, 2 * m) + .12
        q = nrm(side * s[:, None] + d * (.28 + .5 * t[:, None]) + u * tw[:, None]); b = Cords(p, q, L, d * .14 - UP * g.uniform(.10, .30, 2 * m)[:, None], .0013, .0005, np.clip(A.rnd[k] + g.normal(0, .13, 2 * m), 0, 1), .1, 0.); un = nrm(u + side * (s * g.normal(0, .25, 2 * m))[:, None])
        out.append(b.tubes(3, 3)); r = np.maximum((b.L / .0165).astype(int), 3); i = np.repeat(np.arange(len(b)), 2 * r); j = np.concatenate([np.arange(2 * q) for q in r]); t2 = (j // 2 + .5) / r[i]; p, d2 = b.at(i, np.minimum(t2, .985)); sd = nrm(np.cross(d2, un[i])); s2 = np.where(j % 2, 1., -1.)[:, None]; ll = np.clip(b.L[i] * .155 * (1 - t2) ** .6, .004, .030) * g.uniform(.75, 1.15, len(i)); out.append(leaflets(p, nrm(sd * s2 + d2 * .45), un[i] + g.normal(0, .22, (len(p), 3)), ll, .19 * ll + .0008, g, np.clip(b.rnd[i] + g.normal(0, .10, len(p)), 0, 1), dead, cup=.35))
    return G.join(out)


def lupine(seed, H=.42):
    """hands of 7 to 9 leaflets; flower spikes. Flowers are marked with colour data (r > 1.5): 2 = violet"""
    g = np.random.default_rng(seed); n = 34; a = g.uniform(0, 6.283, n); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); S = Cords(f * g.uniform(0, .10, n)[:, None], UP + f * g.uniform(.2, 1.0, n)[:, None], H * g.uniform(.35, .75, n), UP * .12, .0022, .0014, g.random(n), .25, .1); e, d = S.at(np.arange(n), np.ones(n)); out = [S.tubes(4, 3)]; m = 8; i = np.repeat(np.arange(n), m); az = np.tile(np.arange(m) * 2 * np.pi / m, n) + i; ax = nrm(d[i] * .5 + UP * .8); q = turn(ax, np.full(len(i), 1.22), az); out.append(leaflets(e[i], q, ax, g.uniform(.034, .060, len(i)), .0078, g, np.clip(S.rnd[i] + g.normal(0, .1, len(i)), 0, 1)))
    k = g.integers(2, 6); a = g.uniform(0, 6.283, k); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); T = Cords(f * .02, UP + f * .22, H * g.uniform(.85, 1.25, k), UP * .05, .003, .0015, g.random(k), .2, .1); out.append(T.tubes(5, 4)); w = 70; i = np.repeat(np.arange(k), w); t = np.tile(.50 + .5 * np.arange(w) / w, k); p, d = T.at(i, t); r = turn(d, np.full(len(i), 1.15), np.tile(np.arange(w), k) * GA); s = leaflets(p + r * .004, nrm(r + UP * .35), d, .015 * (1.15 - .7 * (t - .5) * 2), .0048, g, 2., cup=.6); out.append(s); return G.join(out)


def brush(seed, W=1.3, H=.55, bare=False):
    """mountain whitethorn: a low cushion of pale stiff twigs with small grey-green leaves"""
    g = np.random.default_rng(seed); n = 26; a = g.uniform(0, 6.283, n); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); lo = g.random(n); A = Cords(f * .04, f * (.35 + lo)[:, None] + UP * (1.1 - .75 * lo)[:, None], (H + (W * .5 - H * .6) * lo) * g.uniform(.75, 1.1, n), UP * .22 * lo[:, None], .007, .003, g.random(n), 1., 1.)
    B = G.kids(A, 16, .2, 1., lambda l, s: .34 * l * (1.2 - s) + .04, (.95, .7), g, .15, .003, .0018); B.w0[:] = B.w1[:] = 1; B.b += UP * .15; C = G.kids(B, 30, .2, 1., lambda l, s: .30 * l * (1.1 - s) + .025, (.9, .7), g, .1, .0018, .0010); C.w0[:] = C.w1[:] = .9; out = [A.tubes(3, 4), B.tubes(2, 3), C.tubes(1, 3)]
    if bare: return G.join(out)
    for c, k in ((B, 90), (C, 150)): m = np.maximum((c.L * k).astype(int), 1); i = np.repeat(np.arange(len(c)), m); t = g.uniform(.15, 1, len(i)); p, d = c.at(i, t); q = turn(d, g.uniform(.6, 1.2, len(i)), g.uniform(0, 6.283, len(i))); out.append(leaflets(p, nrm(q + UP * .3), UP + g.normal(0, .5, (len(i), 3)), g.uniform(.012, .022, len(i)), .0055, g, np.clip(c.rnd[i] + g.normal(0, .15, len(i)), 0, 1), (g.random(len(i)) < .03) * 1.))
    return G.join(out)


def grass(seed, H=.32, n=80, dry=.35):
    g = np.random.default_rng(seed); a = g.uniform(0, 6.283, n); f = np.stack([np.cos(a), np.sin(a), 0 * a], 1); L = H * g.uniform(.45, 1.2, n); C = Cords(f * g.uniform(0, .06, n)[:, None], UP + f * g.uniform(.05, .55, n)[:, None], L, f * g.uniform(.1, .5, n)[:, None] - UP * .22, .0016, .0004, g.random(n), 0., 0., (g.random(n) < dry) * 1.); return ribbons(C, 5, g)


def ribbons(c, seg, g):
    n = len(c); t = np.linspace(0, 1, seg + 1); i = np.arange(n); s = turn(c.d, np.full(n, np.pi / 2), g.uniform(0, 6.283, n)); v = []
    for k, x in enumerate(t): p, d = c.at(i, np.full(n, x)); w = (c.r0 * (1 - x ** 2) + c.r1 * x)[:, None]; v += [p + s * w, p - s * w]
    v = np.stack(v, 1); m = v.shape[1]; F = np.array([[2 * k, 2 * k + 1, 2 * k + 3] for k in range(seg)] + [[2 * k, 2 * k + 3, 2 * k + 2] for k in range(seg)]); col = np.zeros((n, m, 4)); col[..., 0] = c.rnd[:, None]; col[..., 2] = np.repeat(t, 2)[None]; col[..., 3] = c.dead[:, None]; return G.soup(v.reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3), col.reshape(-1, 4))
