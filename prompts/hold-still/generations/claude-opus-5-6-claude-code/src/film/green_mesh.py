"""Hold Still, green: building bricks. Everything is numpy: cords (curved twigs), needles, scale leaves, sprays, boughs.
A 'soup' is dict(v=(n,3), f=(m,3) triangles, c=(n,4) colour data): c = (random per twig, woodiness 0..1, along the twig 0..1, dead/brown 0..1)."""
import numpy as np

GA = np.pi * (3 - 5 ** .5)


def nrm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def frame(d):
    """two unit vectors square to d"""
    d = nrm(d); up = np.where(np.abs(d[..., 2:3]) < .95, np.array([0., 0, 1]), np.array([1., 0, 0])); a = nrm(np.cross(up, d)); return a, np.cross(d, a)


def turn(d, ang, az):
    """direction that leaves d by angle ang, towards azimuth az around d"""
    a, b = frame(d); ang = np.asarray(ang)[..., None]; az = np.asarray(az)[..., None]
    return nrm(d) * np.cos(ang) + (a * np.cos(az) + b * np.sin(az)) * np.sin(ang)


class Cords:
    """N curved twigs: p(s) = p0 + d*L*s + b*L*s^2 (b = bend vector, in parts of the length)"""
    def __init__(s, p0, d, L, b, r0, r1, rnd, wood0=0., wood1=0., dead=0.):
        n = len(p0); f = lambda x: np.broadcast_to(np.asarray(x, float), (n,)).copy()
        s.p0, s.d, s.b, s.L, s.r0, s.r1, s.rnd, s.w0, s.w1, s.dead = np.asarray(p0, float), nrm(np.asarray(d, float)), np.broadcast_to(np.asarray(b, float), (n, 3)).copy(), f(L), f(r0), f(r1), f(rnd), f(wood0), f(wood1), f(dead)

    def __len__(s): return len(s.p0)

    def at(s, i, t):
        t = np.asarray(t, float)[..., None]; L = s.L[i][..., None]
        return s.p0[i] + (s.d[i] * t + s.b[i] * t * t) * L, nrm(s.d[i] + 2 * s.b[i] * t)

    def take(s, m):
        c = Cords.__new__(Cords)
        for k, v in s.__dict__.items(): setattr(c, k, v[m])
        return c

    def tubes(s, seg=3, sides=3, wob=0., rng=None, prof=None):
        n = len(s); i = np.arange(n)[:, None]; t = np.linspace(0, 1, seg + 1)[None]; p, g = s.at(np.broadcast_to(i, (n, seg + 1)), np.broadcast_to(t, (n, seg + 1)))
        a, b = frame(g); r = s.r0[:, None] * (1 - t) + s.r1[:, None] * t
        if prof is not None: r = s.r0[:, None] * np.asarray(prof)[None]
        if wob: r = r * (1 + wob * rng.uniform(-1, 1, r.shape))
        ph = np.arange(sides) * 2 * np.pi / sides
        v = p[:, :, None] + (a[:, :, None] * np.cos(ph)[None, None, :, None] + b[:, :, None] * np.sin(ph)[None, None, :, None]) * r[:, :, None, None]
        w = s.w0[:, None] * (1 - t) + s.w1[:, None] * t
        c = np.stack([np.broadcast_to(s.rnd[:, None, None], v.shape[:3]), np.broadcast_to(w[:, :, None], v.shape[:3]), np.broadcast_to(t[:, :, None], v.shape[:3]), np.broadcast_to(s.dead[:, None, None], v.shape[:3])], -1)
        o = (np.arange(n)[:, None, None] * (seg + 1) * sides + np.arange(seg)[None, :, None] * sides); k = np.arange(sides)[None, None]; k2 = (np.arange(sides) + 1) % sides
        q = np.stack([o + k, o + k2, o + k2 + sides, o + k + sides], -1).reshape(-1, 4)
        return soup(v.reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), c.reshape(-1, 4))


def soup(v, f, c): return dict(v=np.asarray(v, np.float32), f=np.asarray(f, np.int32), c=np.asarray(c, np.float32))


def join(ss):
    ss = [s for s in ss if s is not None and len(s['v'])]; o = np.cumsum([0] + [len(s['v']) for s in ss[:-1]])
    return dict(v=np.concatenate([s['v'] for s in ss]), f=np.concatenate([s['f'] + k for s, k in zip(ss, o)]), c=np.concatenate([s['c'] for s in ss]))


def place(s, pos, rot, scl):
    """copies of soup s at pos (n,3), rot (n,3,3), scl (n,)"""
    n = len(pos); v = np.einsum('nij,vj->nvi', rot, s['v']) * np.asarray(scl)[:, None, None] + pos[:, None]; k = len(s['v'])
    return soup(v.reshape(-1, 3), (s['f'][None] + np.arange(n)[:, None, None] * k).reshape(-1, 3), np.tile(s['c'], (n, 1)))


def leaves(c, per_m, length, width, out, rng, kind='awl', skip=0., tint=.12):
    """leaves along cords c. per_m = leaves on a metre of twig, out = angle away from the twig; 'awl': little 3-sided spikes pressed forward, 'needle': flat blade of 2 triangles, 'thin': 1 triangle"""
    n = np.maximum((c.L * per_m).astype(int), 1); i = np.repeat(np.arange(len(c)), n); k = np.concatenate([np.arange(m) for m in n]); t = skip + (1 - skip) * (k + rng.uniform(0, 1, len(k))) / n[i]
    p, g = c.at(i, t); az = k * GA + c.rnd[i] * 50 + rng.normal(0, .25, len(k)); N = len(p)
    o = np.asarray(out); o = (o[0] + (o[1] - o[0]) * t if o.shape else np.full(N, float(o))) + rng.normal(0, .12, N)
    L = (np.broadcast_to(np.asarray(length, float), (len(c),))[i]) * rng.uniform(.75, 1.2, N) * np.where(t > .93, .75, 1.)
    r = (c.r0[i] * (1 - t) + c.r1[i] * t)[:, None]; e = turn(g, np.full(N, np.pi / 2), az); d = nrm(g * np.cos(o)[:, None] + e * np.sin(o)[:, None]); sd = np.cross(g, e); W = (width * rng.uniform(.8, 1.15, N))[:, None]
    q = p + e * r * .6; wd = c.w0[i] * (1 - t) + c.w1[i] * t; col = np.stack([np.clip(c.rnd[i] + rng.normal(0, tint, N), 0, 1), wd, t, c.dead[i]], -1); L = L[:, None]
    if kind == 'awl':
        v = np.stack([q + sd * W, q - sd * W, q + e * W * .9 + d * L * .12, q + d * L + e * L * .10], 1); f = np.array([[0, 2, 3], [2, 1, 3], [1, 0, 3]])
    elif kind == 'needle':
        v = np.stack([q + sd * W * .6, q - sd * W * .6, q + d * L * .55 + sd * W, q + d * L * .55 - sd * W, q + d * L + e * L * .05], 1); f = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]])
    else:
        v = np.stack([q + sd * W, q - sd * W, q + d * L], 1); f = np.array([[0, 1, 2]])
    m = v.shape[1]; return soup(v.reshape(-1, 3), (f[None] + np.arange(N)[:, None, None] * m).reshape(-1, 3), np.repeat(col, m, 0))


def kids(par, per_m, lo, hi, L, ang, rng, bend, r0, r1, flat=0., az=None, jit=.25, rnd=None, alternate=None):
    """child twigs on every parent. L(parent length, s) gives the length; ang = (angle at the base, at the tip); bend = how far they bend towards the parent's direction; flat pulls the azimuth into the plane of frame(d)"""
    n = np.maximum((par.L * per_m * (hi - lo)).astype(int), 1); i = np.repeat(np.arange(len(par)), n); k = np.concatenate([np.arange(m) for m in n]) if len(n) else np.zeros(0, int)
    t = lo + (hi - lo) * (k + .5 + rng.uniform(-.4, .4, len(k))) / n[i]; p, g = par.at(i, t); ln = L(par.L[i], t) * rng.uniform(1 - jit, 1 + jit, len(k))
    if alternate is not None: a = np.where(k % 2 == 0, 0., np.pi) + alternate + rng.normal(0, .22, len(k))
    else: a = k * GA + par.rnd[i] * 40 + rng.normal(0, .3, len(k))
    if flat: a = np.arctan2(np.sin(a) * (1 - flat), np.cos(a))
    th = ang[0] + (ang[1] - ang[0]) * t + rng.normal(0, .1, len(k)); d = turn(g, th, a); m = ln > .004
    rr = np.clip(par.rnd[i] + rng.normal(0, .16, len(k)), 0, 1) if rnd is None else rng.uniform(0, 1, len(k))
    c = Cords(p[m], d[m], ln[m], (g * bend)[m] + rng.normal(0, .05, (m.sum(), 3)), 1., 1., rr[m]); c.r0[:] = r0; c.r1[:] = r1; c.dead = par.dead[i][m].copy(); return c


# ---------------------------------------------------------------- giant sequoia: cord foliage
def sequoia_spray(seed, L=.36, detail=2):
    """one spray of cords, base at the origin, growing along +Z, about .36 m long. detail 2: every scale leaf; 1: bristly cords; 0: few flat strips"""
    g = np.random.default_rng(seed); z = np.array([[0., 0, 0]]); lean = turn(np.array([[0., 0, 1]]), .12, g.uniform(0, 6.28, 1))
    A = Cords(z, lean, L, g.normal(0, .10, (1, 3)) + [[0, 0, .05]], .0030, .0014, .5, .95, .05)
    B = kids(A, 96, .06, .985, lambda l, s: .50 * l * (1 - s) ** .72 * np.minimum(1, .45 + 2.6 * s) + .012, (.95, .55), g, .34, .0017, .0011, jit=.30); B.w0[:] = .35
    C = kids(B, 95 if detail else 60, .10, .97, lambda l, s: .40 * l * (1 - s) ** .7 + .007, (.85, .55), g, .30, .0013, .0010, jit=.35)
    D = kids(C.take(C.L > .028), 95, .15, .95, lambda l, s: .38 * l * (1 - s) ** .6 + .005, (.85, .6), g, .25, .0012, .0009)
    dead = g.random(len(B)) < .035; B.dead[dead] = 1.
    if detail == .5:                                                  # from about 8 m away: the same spray with a third of the triangles
        for c, k in ((A, 1.0), (B, 1.7), (C, 2.3)): c.r0 *= k; c.r1 *= k * .8
        return join([A.tubes(3, 3), B.tubes(2, 3), blades(C, 1, g, 1.5), leaves(B, 60, .018, .0036, .42, g, 'thin'), leaves(C, 60, .015, .0034, .45, g, 'thin')])
    if detail < 0:
        B.r0[:] = .0085; B.r1[:] = .005; return join([A.tubes(1, 3), blades(B, 1, g, 1.5), blades(A, 1, g, 3.)])
    if detail == 2:
        parts = [A.tubes(10, 5), B.tubes(4, 4), C.tubes(3, 3), D.tubes(2, 3)]
        parts += [leaves(A, 420, .0085, .0011, (.28, .45), g, skip=.35), leaves(B, 760, .0062, .0010, (.32, .42), g, skip=.08), leaves(C, 820, .0050, .0009, .40, g), leaves(D, 840, .0045, .0009, .40, g)]
    elif detail == 1:
        for c, k in ((A, 1.0), (B, 1.35), (C, 1.7), (D, 1.7)): c.r0 *= k; c.r1 *= k * .8
        parts = [A.tubes(4, 3), B.tubes(3, 3), C.tubes(1, 3), D.tubes(1, 3), leaves(B, 90, .014, .0028, .42, g, 'thin'), leaves(C, 100, .012, .0026, .45, g, 'thin')]
    else:
        A.r0 *= 1.2; B.r0[:] = .0045; B.r1[:] = .0030; C = C.take(g.random(len(C)) < .42); C.r0[:] = .0050; C.r1[:] = .0032
        parts = [A.tubes(1, 3), blades(B, 1, g, 1.5), blades(C, 1, g, 1.4)]
    return join(parts)


def blades(c, seg, rng, wide=1.):
    """each twig as one flat pointed strip: 3 triangles, broadest in the middle"""
    n = len(c); i = np.arange(n); a, b = c.at(i, np.zeros(n)), c.at(i, np.full(n, .5)); e = c.at(i, np.ones(n))[0]; s = turn(b[1], np.full(n, np.pi / 2), rng.uniform(0, 6.28, n)); r = (c.r0 * wide)[:, None]
    v = np.stack([a[0] + s * r * .5, a[0] - s * r * .5, b[0] + s * r, b[0] - s * r, e], 1); f = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]])
    col = np.stack([np.repeat(c.rnd[:, None], 5, 1), np.stack([c.w0, c.w0, (c.w0 + c.w1) / 2, (c.w0 + c.w1) / 2, c.w1], 1), np.tile([0, 0, .5, .5, 1.], (n, 1)), np.repeat(c.dead[:, None], 5, 1)], -1)
    return soup(v.reshape(-1, 3), (f[None] + np.arange(n)[:, None, None] * 5).reshape(-1, 3), col.reshape(-1, 4))


def rot_to(d, spin):
    """rotation matrices that take +Z to d, turned by spin around it"""
    d = nrm(d); a, b = frame(d); c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]; return np.stack([a * c + b * s, -a * s + b * c, d], -1)


def quat(m):
    """rotation matrices (n,3,3) -> quaternions w,x,y,z"""
    t = np.stack([m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], m[:, 1, 1] - m[:, 0, 0] - m[:, 2, 2], m[:, 2, 2] - m[:, 0, 0] - m[:, 1, 1]], 1)
    q = np.empty((len(m), 4)); k = t.argmax(1); a = m
    r = np.sqrt(np.maximum(1 + t[np.arange(len(m)), k], 1e-12)) * 2
    Q = [np.stack([.25 * r, (a[:, 2, 1] - a[:, 1, 2]) / r, (a[:, 0, 2] - a[:, 2, 0]) / r, (a[:, 1, 0] - a[:, 0, 1]) / r], 1),
         np.stack([(a[:, 2, 1] - a[:, 1, 2]) / r, .25 * r, (a[:, 0, 1] + a[:, 1, 0]) / r, (a[:, 0, 2] + a[:, 2, 0]) / r], 1),
         np.stack([(a[:, 0, 2] - a[:, 2, 0]) / r, (a[:, 0, 1] + a[:, 1, 0]) / r, .25 * r, (a[:, 1, 2] + a[:, 2, 1]) / r], 1),
         np.stack([(a[:, 1, 0] - a[:, 0, 1]) / r, (a[:, 0, 2] + a[:, 2, 0]) / r, (a[:, 1, 2] + a[:, 2, 1]) / r, .25 * r], 1)]
    for j in range(4): q[k == j] = Q[j][k == j]
    return q / np.linalg.norm(q, axis=1, keepdims=True)


def sequoia_bough(seed, sprays, L=1.15, n=84, light=False):
    """a branch end with its cloud of sprays, about 1.3 m, base at the origin along +Z, its upper side towards +X. sprays: list of soups"""
    g = np.random.default_rng(seed); A = Cords([[0., 0, 0]], [[.05, 0, 1.]], L * .8, [[.10, g.normal(0, .08), 0]], .011, .003, .5, 1, .8)
    B = kids(A, 15, .22, .97, lambda l, s: .55 * l * (1 - s) ** .55 * np.minimum(1, s * 2.4) + .10, (1.05, .6), g, .25, .0055, .0022, flat=.25); B.b += [[.16, 0, 0]]; B.w0[:] = 1; B.w1[:] = .75
    c = Cords.__new__(Cords)
    for k in A.__dict__: setattr(c, k, np.concatenate([getattr(A, k), getattr(B, k)]))
    w = c.L.copy(); w[0] *= .35; i = g.choice(len(c), n, p=w / w.sum()); t = g.uniform(.12, 1, n) ** .60; t[:len(c)] = 1.; i[:len(c)] = np.arange(len(c))[:n]
    p, d = c.at(i, t); a = g.uniform(0, 6.28, n); q = turn(d, np.where(t > .97, .12, g.uniform(.5, .95, n)), a) + [[.30, 0, 0]]; sc = g.uniform(.72, 1.15, n)
    k = g.integers(0, len(sprays), n); R = rot_to(q, g.uniform(0, 6.28, n)); out = [c.tubes(1, 3) if light else c.tubes(5, 4)]
    for j in range(len(sprays)):
        m = k == j
        if m.any(): s = place(sprays[j], p[m], R[m], sc[m]); s['c'][:, 0] = np.clip(s['c'][:, 0] + np.repeat(g.normal(0, .14, m.sum()), len(sprays[j]['v'])), 0, 1); out.append(s)
    return join(out)


def feathers(c, per_m, wide, g, light=0.):
    """the small twigs along hanging cords, one pointed strip each: from near a cord is then a bushy tail and not a smooth leaf"""
    n = np.maximum((c.L * per_m).astype(int), 4); i = np.repeat(np.arange(len(c)), n); k = np.concatenate([np.arange(m) for m in n]); t = np.clip((k + g.uniform(.1, .9, len(k))) / n[i], .03, 1); p, d = c.at(i, t); q = turn(d, g.uniform(.45, .95, len(k)) * (1 - .45 * t), k * GA + c.rnd[i] * 50 + g.normal(0, .3, len(k)))
    s = blades(Cords(p, q, wide * np.interp(t, [0, .25, .7, 1], [.65, 1, .9, .6]) * g.uniform(.6, 1.25, len(k)), d * .30, .0046, .002, np.clip(c.rnd[i] + g.normal(0, .10, len(k)), 0, 1), 0., 0., c.dead[i]), 1, g, 1.5); s['c'][:, 2] = np.clip(light + .10 + .55 * np.repeat(t, 5) + .30 * s['c'][:, 2], 0, 1); return s


CORDS = dict(n=30, gap=.26, fan=.36, hang=1.2, cords=(8, 13), r=(.013, .024), ln=(.14, .40), spread=.36, sides=3, feather=1.)          # crown of an old tree from 25 m and more
CORDS_TOP = dict(CORDS, feather=.85, core=.85, spread=.40)          # our own crown, 40 m and more away: thicker cords in their tails, so that the picture stays as crisp as the photograph
CORDS_LO = dict(n=20, gap=.30, fan=.40, hang=1.2, cords=(4, 6), r=(.024, .036), ln=(.18, .44), spread=.34, sides=0)          # the same from far away
def cord_bough(seed, L=1.15, n=44, cords=(4, 8), gap=.13, ln=(.13, .36), r=(.016, .027), hang=.95, fan=.36, spread=.24, sides=.6, strips=0, feather=0., core=.34):
    """a branch end of an old tree as it looks from 30 m and more: separate tufts of thin cords (the scale-leaved twigs, 8 to 25 cm long and 2 to 4 cm thick on the tree) that point out and hang, with gaps between them. Base at the origin along +Z, its upper side towards +X"""
    g = np.random.default_rng(seed + 700); A = Cords([[0., 0, 0]], [[.05, 0, 1.]], L * .8, [[.10, g.normal(0, .08), 0]], .011, .004, .5, 1, .9)
    B = kids(A, 13, .20, .97, lambda l, s: .62 * l * (1 - s) ** .55 * np.minimum(1, s * 2.4) + .10, (1.1, .6), g, .25, .0065, .0030, flat=.20); B.b += [[.12, 0, 0]]; B.w0[:] = 1; B.w1[:] = .8; c = Cords.__new__(Cords)
    for k in A.__dict__: setattr(c, k, np.concatenate([getattr(A, k), getattr(B, k)]))
    w = c.L.copy(); w[0] *= .3; i = g.choice(len(c), 1500, p=w / w.sum()); t = g.uniform(.10, 1, 1500) ** .5; i[:len(c)] = np.arange(len(c)); t[:len(c)] = 1.; p, d = c.at(i, t); s = []
    for j in range(len(p)):                                           # tufts keep their distance: that is where the dark gaps come from
        if len(s) < n and (not s or np.min(np.linalg.norm(p[s] - p[j], axis=1)) > gap * g.uniform(.7, 1.3)): s.append(j)
    p, d = p[s], d[s]; m = len(s); k = g.integers(cords[0], cords[1] + 1, m); j = np.repeat(np.arange(m), k); N = len(j); size = g.uniform(.72, 1.25, m); mid = np.array([0, 0, L * .45]); o = nrm(nrm(p - mid) * .55 + d * .75 + g.normal(0, .18, (m, 3)))
    q = turn(o[j], np.abs(g.normal(0, fan, N)).clip(0, 1.5), g.uniform(0, 6.28, N)); l = g.uniform(*ln, N) * size[j]; bend = np.array([[-1., 0, 0]]) * (hang * g.uniform(.4, 1.5, N))[:, None] + g.normal(0, .10, (N, 3)); at = p[j] - d[j] * (g.uniform(0, .07, N))[:, None] + g.normal(0, .012, (N, 3))
    T = Cords(at, q, l, bend, g.uniform(*r, N) * np.sqrt(size[j]), 0., np.clip(g.uniform(.0, 1., m)[j] + g.normal(0, spread, N), 0, 1), 0., 0., (g.random(m) < .035)[j] * 1.)
    if strips: return join([c.tubes(1, 3), blades(T, 1, g, strips)])          # every cord one flat strip of 3 triangles
    side = np.repeat(np.arange(N), sides) if sides >= 1 else np.where(g.random(N) < sides)[0]; M = len(side); e, h = T.at(side, g.uniform(.15, .8, M)); S = Cords(e, turn(h, g.uniform(.45, .95, M), g.uniform(0, 6.28, M)), T.L[side] * g.uniform(.28, .55, M), [[-.3, 0, 0]], T.r0[side] * g.uniform(.6, .9, M), 0., np.clip(T.rnd[side] + g.normal(.05, .12, M), 0, 1), 0., 0., T.dead[side]); x = S.tubes(2, 3, prof=(.7, 1., .2)); x['c'][:, 2] = .35 + .65 * x['c'][:, 2]
    if feather: T.r0 *= core; S.r0 *= core * 1.15; return join([c.tubes(2, 3), T.tubes(3, 3, prof=(1., 1., .8, .3)), S.tubes(1, 3, prof=(1., .3)), feathers(T, 78, .062 * feather, g, 0.), feathers(S, 84, .046 * feather, g, .25)])
    return join([c.tubes(2, 3), T.tubes(3, 3, prof=(.55, 1., .85, .18)), x])


def sequoia_cone(seed):
    """closed cone, 6 cm long: diamond shields in spirals; stalk end at the origin, hanging along +Z"""
    g = np.random.default_rng(seed); n = 42; u = (np.arange(n) + .5) / n; th = np.arange(n) * GA; z = 1 - 2 * u; r = np.sqrt(1 - z * z); d = np.stack([r * np.cos(th), r * np.sin(th), z], -1)
    P = d * [.0205, .0205, .031]; N = nrm(d / [.0205, .0205, .031]); a, b = np.stack([-np.sin(th), np.cos(th), 0 * th], -1), None; b = np.cross(N, a); w, h = .0078, .0056
    ring = [(1, 0), (.45, .7), (-.45, .7), (-1, 0), (-.45, -.7), (.45, -.7)]; o = np.stack([P + a * w * x + b * h * y - N * .0035 for x, y in ring], 1); i = np.stack([P + a * w * x * .62 + b * h * y * .5 + N * .0022 for x, y in ring], 1); m = P[:, None] + N[:, None] * .0002
    v = np.concatenate([o, i, m], 1); f = []
    for k in range(6): q = (k + 1) % 6; f += [[k, q, 6 + q], [k, 6 + q, 6 + k], [6 + k, 6 + q, 12]]
    f = np.array(f); c = np.zeros((n, 13, 4)); c[..., 0] = g.uniform(.2, .8, n)[:, None]; c[:, 12, 1] = 1; c[:, :6, 1] = .8; s = soup(v.reshape(-1, 3) + [0, 0, .045], (f[None] + np.arange(n)[:, None, None] * 13).reshape(-1, 3), c.reshape(-1, 4))
    k = Cords([[0., 0, -.004]], [[0, 0, 1.]], .024, [[.1, 0, 0]], .0032, .0040, .5, .8, .5).tubes(3, 6); k['c'][:, 3] = .6; core = place(s, np.array([[0, 0, .045 * .12]]), np.eye(3)[None], np.array([.88])); return join([s, k, core])


# ---------------------------------------------------------------- firs, pines, cedar
def fir_bough(seed, detail=2, L=1.0, kind='white', flat=.35, full=1.):
    """flat branch end of a fir, 1 m, along +Z, upper side +X, needles bent upwards"""
    g = np.random.default_rng(seed); A = Cords([[0., 0, 0]], [[0, 0, 1.]], L, [[.04, g.normal(0, .04), 0]], .0065, .0025, .5, 1, .5)
    B = kids(A, 19, .10, .985, lambda l, s: .56 * l * (1 - s) ** .85 * np.minimum(1, .5 + 1.8 * s) + .045, (1.05, .75), g, .16, .0036, .0016, alternate=np.pi / 2, jit=.18); B.w0[:] = .9; B.w1[:] = .3
    C = kids(B, 24, .12, .97, lambda l, s: .50 * l * (1 - s) ** .8 + .03, (.95, .75), g, .12, .0024, .0014, alternate=np.pi / 2, jit=.25); C.w0[:] = .5
    for c in (B, C): c.b += [[.05, 0, 0]]; m = g.random(len(c)) < .03; c.dead[m] = 1
    # frame(d) of the twigs: side vector lies flat because 'up' is Z; keep the fan flat by squeezing X
    for c in (B, C): c.d[:, 0] *= flat; c.d = nrm(c.d)
    if flat < .3: B.b[:, 0] = .02 + .25 * (B.b[:, 0] - .02); C.b[:, 0] = .02 + .25 * (C.b[:, 0] - .02)          # a young fir holds its twigs in one plane
    if kind == 'white': nl, wd, dens = .030, .0014, 1.
    else: nl, wd, dens = .022, .0014, 1.25
    if detail == 2: parts = [A.tubes(8, 5), B.tubes(3, 4), C.tubes(2, 3), leaves(A, 420 * dens, nl, wd, .95, g, 'thin', .3), leaves(B, 520 * dens, nl, wd, .95, g, 'thin'), leaves(C, 560 * dens, nl * .92, wd, .92, g, 'thin')]
    elif detail == 1: parts = [A.tubes(3, 3), B.tubes(1, 3), leaves(A, 170 * full, nl * 1.05, wd * 2.4, .85, g, 'thin', .1), leaves(B, 185 * full, nl * 1.05, wd * 2.5, .85, g, 'thin'), leaves(C, 215 * full, nl, wd * 2.5, .85, g, 'thin')]
    else: parts = [A.tubes(1, 3), combs(B, .013, .034, 2), combs(C, .012, .03, 1)]
    s = join(parts); return s


def combs(c, wide, step, seg):
    """twigs as flat strips with a saw edge, lying in the plane of the fan (normal about X)"""
    n = len(c); k = seg * 2; i = np.arange(n); out = []
    t = np.linspace(0, 1, k + 1); P = []
    for a in t: p, d = c.at(i, np.full(n, a)); P.append((p, nrm(np.cross(d, [1., 0, .0]))))
    v = []; w = [.55, 1.25, .8, 1.25, .8, 1.2, .7, 1, .6]
    for j, a in enumerate(t): r = wide * (w[j] if j < k else .12); v += [P[j][0] + P[j][1] * r, P[j][0] - P[j][1] * r]
    v = np.stack(v, 1); f = []
    for j in range(k): f += [[2 * j, 2 * j + 1, 2 * j + 3], [2 * j, 2 * j + 3, 2 * j + 2]]
    m = v.shape[1]; col = np.stack([np.repeat(c.rnd[:, None], m, 1), np.zeros((n, m)), np.repeat(np.repeat(t, 2)[None], n, 0), np.repeat(c.dead[:, None], m, 1)], -1)
    return soup(v.reshape(-1, 3), (np.array(f)[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3), col.reshape(-1, 4))


def pine_bough(seed, detail=2, L=1.0, needle=.09, tufts=1.):
    """branch end of a pine along +Z, upper side +X: needles in brushes at the twig ends"""
    g = np.random.default_rng(seed); A = Cords([[0., 0, 0]], [[0, 0, 1.]], L, [[.10, g.normal(0, .07), 0]], .010, .0045, .5, 1, .9)
    B = kids(A, 11 * tufts, .15, .97, lambda l, s: .50 * l * (1 - s) ** .7 + .10, (.95, .6), g, .22, .0055, .0034, flat=.45); B.w0[:] = 1; B.w1[:] = .8; B.b += [[.14, 0, 0]]
    C = kids(B.take(B.L > .16), 9 * tufts, .3, .95, lambda l, s: .45 * l * (1 - s) ** .6 + .05, (.9, .6), g, .25, .0040, .0030); C.w0[:] = .9; C.w1[:] = .8; C.b += [[.12, 0, 0]]
    parts = [A.tubes(6 if detail else 2, 5 if detail == 2 else 3), B.tubes(3 if detail else 1, 3), C.tubes(2 if detail else 1, 3)]
    for c in (A, B, C):
        b = c.take(c.L > 0); e = np.minimum(.24 / np.maximum(b.L, .01), .85); p, d = b.at(np.arange(len(b)), 1 - e); q, d1 = b.at(np.arange(len(b)), np.ones(len(b))); T = Cords(p, q - p, np.linalg.norm(q - p, axis=1), 0., .003, .002, b.rnd, .1, 0.); T.dead = (g.random(len(b)) < .04).astype(float)
        if detail == 2: parts.append(leaves(T, 1100, needle, .0009, (.95, .40), g, 'thin'))
        elif detail == 1: parts.append(leaves(T, 330, needle, .0018, (.95, .40), g, 'thin'))
        else: parts.append(leaves(T, 85, needle, .0050, (.95, .40), g, 'thin'))
    return join(parts)


def cedar_bough(seed, detail=2, L=.9):
    """incense cedar: flat hanging fans of scale cords, yellow-green, along +Z, upper side +X"""
    g = np.random.default_rng(seed); A = Cords([[0., 0, 0]], [[0, 0, 1.]], L, [[.02, g.normal(0, .05), 0]], .0055, .002, .5, 1, .5)
    B = kids(A, 24, .12, .98, lambda l, s: .50 * l * (1 - s) ** .7 + .05, (.85, .55), g, .22, .0022, .0014, alternate=np.pi / 2, jit=.3); B.w0[:] = .6
    B.b += np.stack([-g.uniform(.0, .35, len(B)), 0 * B.L, 0 * B.L], -1)
    C = kids(B, 46, .06, .98, lambda l, s: .40 * l * (1 - s) ** .6 + .018, (.8, .55), g, .2, .0016, .0011, alternate=np.pi / 2, jit=.3); D = kids(C.take(C.L > .035), 60, .1, .96, lambda l, s: .40 * l * (1 - s) ** .5 + .010, (.75, .55), g, .2, .0013, .001, alternate=np.pi / 2, jit=.3)
    if detail == 2: parts = [A.tubes(6, 4), B.tubes(3, 3), C.tubes(2, 3), D.tubes(1, 3), leaves(C, 260, .008, .0011, .30, g, 'thin'), leaves(D, 280, .007, .0011, .30, g, 'thin')]
    elif detail == 1: parts = [A.tubes(3, 3), B.tubes(2, 3), blades(C, 1, g, 2.6), blades(D, 1, g, 2.8)]
    else: parts = [A.tubes(1, 3), blades(B, 1, g, 6.), blades(C.take(g.random(len(C)) < .6), 1, g, 6.5)]
    return join(parts)
