"""Fields of the long twig with the hero spine, ending and glia, for the film. 1 unit = 100 nm, frame G. Import only; build_long.py makes the meshes.
   Hero spine, ending and glia: the same numbers as in spine/build.py, so the same places. New: twig from -24.5 to 24.5, more bumps, free tube round the axis, fibre and glia lead on."""
import sys, os, numpy as np
sys.path[:0] = ['/root/work/insideyou/spine', '/root/work/insideyou/film']
from cellmesh import *; import path as film
WALL, WALL_ER, WALL_MITO = 0.075, 0.065, 0.065; X = 24.5; FREE_R, FREE_X = 2.7, 11.5; LEDGE = 5.6
def section(t): return 3.40 - 3.50 * film.ease(t, 5.35, 6.55)      # path.section starts at 9, where there is nothing: this one touches the ending at once and has 1.2 s for the whole way
def smooth(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
# ---------- twig and bumps ----------
dend = curve([(-24.5, 0, 0), (-22.6, 0, 0), (-21.2, 0, 0), (-19, 0, 0), (-14, .05, -.1), (-9.5, .1, -.1), (-6, -.1, .05), (-2, .15, .0), (2, -.1, .1), (6, .1, -.1), (9.5, -.1, .1), (14, .05, .05), (19, 0, 0), (21.2, 0, 0), (22.6, 0, 0), (24.5, 0, 0)],
             [4.3, 6.0, 6.3, 5.35, 5.1, 5.0, 5.15, 5.35, 5.2, 5.0, 5.3, 5.1, 5.3, 6.3, 6.0, 4.3])
def axis_at(x): return np.array([x, 0, 0.])
SPINES = [('hero', 0.1, 90, 6.5, 0.98, 2.80, -0.3, 0.5),
 ('a', -4.0, 56, 8.8, 0.80, 2.25, -0.8, -0.8), ('b', 3.7, 163, 5.4, 1.05, 2.70, 0.7, 0.5), ('c', 4.6, 12, 3.4, 1.25, 2.85, 0.5, 0.3), ('d', -3.9, 148, 7.2, 0.90, 2.45, -0.8, 0.9), ('e', 0.0, 176, 5.2, 1.00, 2.60, -0.4, -0.6),
 ('f', -1.2, 4, 6.8, 0.85, 2.50, -0.8, 0.7), ('g', 4.0, 204, 9.5, 0.72, 2.15, 1.0, 0.9), ('h', -4.2, 212, 2.2, 1.30, 2.70, -0.3, 0.2), ('i', 4.3, -27, 6.1, 0.95, 2.65, 0.3, -0.7), ('j', -4.0, -34, 5.4, 1.10, 2.80, -0.5, 0.5),
 ('k', 0.4, -62, 7.8, 0.88, 2.40, 0.7, 0.8), ('l', -1.8, 243, 4.2, 1.15, 2.85, -0.9, 0.4), ('m', 3.3, 262, 6.3, 0.95, 2.55, 0.9, -0.5), ('n', -4.3, 279, 8.0, 0.78, 2.35, -0.5, 0.8)]
def parts_of(name, x, ang, neck, rn, rh, lean, bend):
    a = np.radians(ang); d = np.array([0, np.cos(a), np.sin(a)]); s = np.array([0, -np.sin(a), np.cos(a)]); u = np.array([1., 0, 0])
    b = axis_at(x) + d * 4.7; L = neck + 0.5; mid = b + d * L * .5 + s * bend + u * lean * .3; top = b + d * L + s * bend * .5 + u * lean
    N = curve([b - d * 1.0, b + d * L * .18 + s * bend * .5, mid, top + d * .4], [rn * 1.7, rn * 1.12, rn * .93, rn * 1.15], 6); c = top + d * rh * .95; h = np.random.default_rng(sum(map(ord, name)) * 7)
    P = [c - d * rh * .28, c + d * rh * .12 + s * h.uniform(-.25, .25) * rh, c + d * rh * .22 + u * h.uniform(-.25, .25) * rh]
    if name == 'hero': P = [c - d * .75 + u * .25, c + d * .15 - s * .45, c + d * .30 + u * .42 + s * .25]
    return N, curve(P, [rh * .80, rh * .86, rh * .78], 4), (b, mid, top, c, d, s, u, rh, rn)
def balls(N, H): S = np.vstack([N[4:], H]); return np.vstack([S[:, :4], (S[:, :4] + S[:, 4:]) / 2])
def arm_file():
    import json; f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'arm.json'); return json.load(open(f)) if os.path.exists(f) else dict(stem=[(-7.0, 5.2, 9.6, 1.3), (-9.8, 6.6, 9.0, 1.35), (-14, 7.6, 12.0, 1.4), (-20, 8.6, 16, 1.45)], leaves=[])
def far_glia(): return [tuple(p[:3]) for p in arm_file()['stem'][1:]]          # way of the glial arm behind the twig, worked out by arm_path.py
def _hinder():
    """what new bumps must keep away from: real bumps of the neuron that stand on this piece, the glial arm, the camera and what it looks at"""
    d = np.load('/root/work/insideyou/neuron/surface2.npz'); at = film.g(d['spine_at']); m = (np.linalg.norm(at, axis=1) < 45) & (np.abs(at[:, 0]) > 21); c, s = np.cos(film.TURN), np.sin(film.TURN); v = d['spine_dir'][m]; v = np.stack([c * v[:, 0] + s * v[:, 1], -s * v[:, 0] + c * v[:, 1], v[:, 2]], 1); at = at[m]; z = d['spine_scale'][m]
    A = [np.c_[at + v * (k * z)[:, None], np.full(len(at), 1.0 if k < 7 else 3.0)] for k in (1, 3, 5, 7, 9, 11, 13)]; g = curve(far_glia(), 1.6, 12); A.append(np.c_[g[:, :3], g[:, 3]]); return np.vstack(A)
def _more(X0, first, seed, limit=8.6):
    r = np.random.default_rng(seed); out = []; B = [balls(*parts_of(*s)[:2]) for s in SPINES]; H = _hinder(); cam = []; ray = []
    for t in np.arange(2.8, 7.6, .1):
        q = film.camera(t); cam.append(q['pos'])
        for z in (6.5, 9, 13, 17, 21): e = np.array([0, 0, z]) if t < 5.6 else q['target']; ray.append(q['pos'] + (e - q['pos']) * np.linspace(0, .97, 60)[:, None])
    for t in np.arange(14.4, 19, .1): cam.append(film.camera(t)['pos'])
    cam, ray = np.array(cam), np.vstack(ray); a0 = 200.0
    for i, x in enumerate(X0):
        for k in range(400):
            a0 += 137.5 if k == 0 else r.uniform(20, 90); s = ('n%02d' % (i + first), x + r.uniform(-.25, .25), a0 % 360, r.uniform(2.4, 8.6), 0, 0, r.uniform(-1, 1), r.uniform(-.9, .9)); rh = r.uniform(2.1, 2.9); s = (*s[:4], np.clip(1.95 - .38 * rh + r.uniform(-.1, .1), .7, 1.3), rh, *s[6:]); b = balls(*parts_of(*s)[:2]); far = b[np.hypot(b[:, 1], b[:, 2]) > 6.6]
            if ((far[:, 0] + far[:, 3] > -1) & (far[:, 2] + far[:, 3] > 5.8) & (np.abs(far[:, 1]) - far[:, 3] < 7.2)).any(): continue
            gap = lambda Q: (np.linalg.norm(far[:, None, :3] - Q[None, :, :3], axis=2) - far[:, None, 3] - (Q[None, :, 3] if Q.shape[1] > 3 else 0)).min()
            if gap(cam) < 4.5 or gap(ray) < .5 or gap(H[np.hypot(H[:, 1], H[:, 2]) > 6]) < .5: continue
            if min(gap(q[np.hypot(q[:, 1], q[:, 2]) > 6.6]) for q in B) < .45: continue
            B.append(b); out.append(tuple(float(v) if not isinstance(v, str) else v for v in s)); break
        else: print('no place for a bump at', x)
    return out
def _cached(name, *a):
    import json; f = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    if not os.path.exists(f): json.dump(_more(*a), open(f, 'w'))
    return [tuple(x) for x in json.load(open(f))]
SPINES += _cached('bumps.json', list(np.arange(5.9, 20.4, .92)) + list(np.arange(-5.8, -13.2, -.98)), 0, 29); SPINES += _cached('bumps_left.json', list(np.arange(-13.75, -20.8, -.88)), 24, 31)      # the left ones stand where the real neuron had its own: spine_film.whole takes those away
paths, cores = [dend], {}
for s_ in SPINES: a_, b_, c_ = parts_of(*s_); paths += [a_, b_]; cores[s_[0]] = c_
b, mid, top, c, d, s, u, rh, rn = cores['d']                                 # the branched one
paths.append(curve([mid, mid + d * 1.4 + u * 1.9 + s * .5, mid + d * 2.3 + u * 3.0 + s * .6], [.75, .68, .8], 5)); paths.append(curve([mid + d * 2.7 + u * 3.4 + s * .6, mid + d * 3.4 + u * 3.7 + s * .7], [1.35, 1.2], 4))
N0 = Tubes(paths, 0.42); hc = cores['hero'][3]; TOP = np.array([hc[0], hc[1], hc[2] - 4.6]); RT = 6.75; z0 = TOP[2] + RT
NH = Tubes([dend] + [p for k in ('hero', 'a', 'd', 'e', 'f') for p in parts_of(*next(s for s in SPINES if s[0] == k))[:2]], .42)      # same field near the hero, much quicker
def neuron(P, N=None):
    f = (N or N0)(P) + rough(P, .34, 2.6, 1) + rough(P, .13, 0.95, 2) + rough(P, .045, .42, 3); near = (P[:, 2] > 10.0) & (np.hypot(P[:, 0] - TOP[0], P[:, 1] - TOP[1]) < 4.0)
    if near.any(): q = P[near]; f[near] = smax(f[near], np.linalg.norm(q - TOP, axis=1) - RT, .55)
    return f
def hero(P): return neuron(P, NH)
# ---------- parallel fibre with its ending ----------
bc = np.array([hc[0] - .1, hc[1] + .3, z0 + 1.7])
LEFT = [bc + (-.3, -5.6, .55), bc + (-1.0, -9, .5), bc + (-1.5, -14.5, .9), bc + (-2.0, -22, 1.6), bc + (-3.5, -34, 1.0), bc + (-4.4, -41, .6), bc + (-5.0, -45, .8), bc + (-5.6, -49, 1.2), bc + (-7.5, -62, 3.0), bc + (-9, -84, 2.0), bc + (-9.6, -91, 1.6), bc + (-10, -95, 1.5), bc + (-10.4, -99, 1.6), bc + (-12, -125, 4), bc + (-14, -165, 3)]
RIGHT = [bc + (.1, 5.9, .75), bc + (-1.3, 9.5, .5), bc + (-2.7, 14.5, .9), bc + (-3.8, 22, 1.8), bc + (-4.6, 33, 1.2), bc + (-5.0, 44, .3), bc + (-5.2, 50, .2), bc + (-5.4, 54, .3), bc + (-5.8, 58, .6), bc + (-7.5, 78, 2.2), bc + (-8.6, 98, 1.0), bc + (-9, 104, 1.0), bc + (-9.4, 109, 1.2), bc + (-10, 135, 3), bc + (-12, 170, 2)]
RL, RR = [1.02, .98, .95, .90, .95, 1.7, 2.35, 1.6, .92, .95, 1.8, 2.5, 1.6, .9, .85], [1.05, .95, 1.0, .92, .90, 1.05, 2.0, 2.45, 1.3, .92, 1.1, 2.3, 1.5, .9, .9]
fib = [curve([*LEFT[::-1][:-1], LEFT[0], bc + (0, -3.2, .5)], [*RL[::-1], 1.7], 8), curve([bc + (0, 3.2, .45), *RIGHT], [1.7, *RR], 8),
       curve([bc + (.1, -2.7, .45), bc + (0, -.6, .55), bc + (-.1, 1.2, .5), bc + (.05, 2.9, .4)], [2.35, 3.05, 3.1, 2.3], 5), curve([bc + (.9, -1.4, -.2), bc + (1.0, .9, -.3)], [2.25, 2.35], 3), curve([bc + (-1.0, -1.0, -.4), bc + (-1.0, 1.3, -.2)], [2.3, 2.25], 3)]
F0 = Tubes(fib, 0.38); nt = true(hero); CLEFT = .24
def fibre_raw(P): return F0(P) + rough(P, .28, 2.2, 21) + rough(P, .10, .85, 22) + rough(P, .04, .4, 23)
def fibre(P):
    f = fibre_raw(P); m = (f < 1.2) & (np.abs(P[:, 1]) < 9)
    if m.any(): f[m] = smax(f[m], CLEFT - nt(P[m]), .10)
    return f
ft = true(fibre)
# ---------- Bergmann glia ----------
def soft(P):
    def a(Q):
        f = NH(Q) + rough(Q, .34, 2.6, 1); near = (Q[:, 2] > 10.0) & (np.hypot(Q[:, 0] - TOP[0], Q[:, 1] - TOP[1]) < 4.0)
        if near.any(): f[near] = smax(f[near], np.linalg.norm(Q[near] - TOP, axis=1) - RT, .55)
        return smin(f, F0(Q) + rough(Q, .28, 2.2, 21), .35)
    return a(P)
OPEN = np.radians(6.0); od = np.array([np.cos(OPEN), np.sin(OPEN)]); G = far_glia()
ARM = arm_file(); GR = [p[3] for p in ARM['stem'][1:]]; STEM = curve([*G[::-1], (-7.0, 5.2, 9.6), (-4.6, 3.8, 10.4), (-3.2, 2.6, 11.4)], [*GR[::-1], 1.3, 1.1, .8], 8)
trunk = Tubes([STEM[STEM[:, 0] > -26],  curve([(-7.0, 5.2, 9.6), (-6.4, 4.6, 12.6), (-4.6, 3.4, 15.4)], [1.0, .8, .6], 8)], .7)
stem = Tubes([STEM] + [curve([x[:3] for x in l], [x[3] for x in l], 6) for l in ARM['leaves']], 1.1)
def arm(P): return trunk(P) + rough(P, .35, 2.0, 36)
def arm_far(P): w = smooth((-P[:, 0] - 13) / 16); return stem(P) + rough(P, .35, 2.0, 36) + w * (rough(P, 1.1, 7.0, 44) + rough(P, .5, 3.4, 45))
def glia(P):
    z = P[:, 2]; f = np.full(len(P), 5.0); m = (z > 5.5) & (z < 24.5) & (np.abs(P[:, 1]) < 9.5) & (P[:, 0] > -11.9) & (P[:, 0] < 7.5)
    if not m.any(): return f
    p = P[m]; us = soft(p); u = np.full(len(p), 9.); c = us < 1.0; u[c] = np.minimum(nt(p[c]), ft(p[c])); g = .20; th = np.maximum(.60 + rough(p, .55, 2.4, 31) + rough(p, .16, .9, 37), .36)
    sheet = np.abs(us - g - th / 2) - th / 2; r = p[:, :2] - hc[:2]; open_ = r @ od - (1.75 + rough(p, 2.6, 6.0, 38) + rough(p, .7, 1.7, 32)); height = np.maximum(7.2 + rough(p, 2.4, 3.4, 33) - p[:, 2], p[:, 2] - (z0 + 3.9 + rough(p, 2.6, 4.6, 34) + rough(p, .7, 1.6, 39)))
    side = np.maximum(np.abs(p[:, 1]) - 5.9 - rough(p, 2.0, 4.0, 35), np.abs(p[:, 0] - hc[0]) - 5.4); mask = smax(smax(open_, height, .6), side, .6); s = smax(sheet, mask * .8, .40); s = smin(s, arm(p), .8); f[m] = smax(s, g - u, .16); return f
# ---------- mitochondrion of the ending ----------
Mb = Tubes([curve([bc + (-.55, 1.5, 1.05), bc + (-.2, 2.6, .95), bc + (.1, 4.0, .72)], [1.02, 1.0, .72], 6)], .3)
def mito(P): return Mb(P) + rough(P, .10, 1.1, 41)
mt_ = true(mito)
def mito_in(P):
    f = mt_(P) + WALL_MITO + .10; x = P[:, 1] + rough(P, .55, 1.3, 42); per = .78; k = np.floor(x / per); c = np.abs(x - (k + .5) * per); side = np.where(k.astype(int) % 2 == 0, 1, -1) * (P[:, 0] - bc[0]) * .6 + .55 * np.sin(k * 2.4) * (P[:, 2] - bc[2] - 1); return smax(f, -smax(c - .115, -(side + .75), .15), .10)
# ---------- microtubules: round the free tube; four lie in the cut face y = 0 ----------
def ring(x): return 1 - .42 * smooth((np.abs(x) - 12.0) / 6.0)
def microtubules():
    r = np.random.default_rng(5); P = [(.13, 3.15), (.14, 4.05), (.13, -3.2), (.14, -4.1)]
    for tries in range(6000):
        y, z = r.uniform(-4.3, 4.3, 2); q = np.hypot(y, z)
        if q > 4.25 or q < 3.05 or abs(y) < .55: continue
        if all((y - a) ** 2 + (z - b) ** 2 > .95 ** 2 for a, b in P): P.append((y, z))
        if len(P) == 26: break
    out = []; k = np.linspace(-X + 1.2, X - 1.2, 28)
    for i, (y, z) in enumerate(P):
        q = np.random.default_rng(100 + i); w = np.cumsum(q.normal(0, .035, (28, 2)), 0); w -= np.linspace(0, 1, 28)[:, None] * w[-1]; w *= 1.6
        if i < 4: w[:, 0] *= .12
        e = np.c_[y + w[:, 0], z + w[:, 1]]; h = np.hypot(*e.T); e *= (np.clip(h, 2.98, 4.35) / h)[:, None]; e *= ring(k)[:, None]; out.append((np.c_[k, e], q.uniform(0, 6.28)))
    return out
MT = microtubules(); mts = Tubes([curve(p, .125, 4) for p, _ in MT], .02)
def mt_far(P): return tubes(P, mts.S, mts.start, 1e-3)
# ---------- smooth ER ----------
def outward(q, lo=3.35, hi=4.15): q = np.array(q, float); r = np.hypot(q[..., 1], q[..., 2]) + 1e-9; k = np.clip(r, lo, hi) / r; q[..., 1] *= k; q[..., 2] *= k; return q
def er_paths():
    r = np.random.default_rng(8); P = []; cols = []; n = 28
    for a in (147, 97, 33, 208, 271, 335):
        k = np.linspace(-X + 1.6, X - 1.6, n); w = np.cumsum(r.normal(0, .20, n)); t = np.radians(a) + (w - np.linspace(0, 1, n) * w[-1]) * .30; h = 3.75 + .32 * np.sin(k * .8 + a); q = np.c_[k, h * np.cos(t), h * np.sin(t)]; q[:, 1:] *= ring(k)[:, None]
        cols.append(q); P.append(curve(q, r.uniform(.24, .40, n), 5))
        if r.random() < .6: P.append(curve(q + (0, .30 * np.cos(np.radians(a)), .30 * np.sin(np.radians(a))), r.uniform(.2, .32, n), 5))
    for i in range(44):
        a = r.integers(0, 6); b = (a + 1) % 6; j = r.integers(4, n - 5); p, q = cols[a][j], cols[b][j + r.integers(-1, 2)]
        if np.linalg.norm(p - q) < 6: m = (p + q) / 2 + r.normal(0, .3, 3); P.append(curve([p, outward(p * .6 + m * .4), outward(m), outward(q * .6 + m * .4), q], [.27, .24, .23, .24, .27], 5))
    for i in range(40):
        a = r.uniform(0, 6.28); x = r.uniform(-19, 18); q = []; w = r.uniform(1, 3)
        for t in np.linspace(0, 1, 5): q.append((x + t * w, 4.50 * np.cos(a + t * .5), 4.50 * np.sin(a + t * .5)))
        for o in (-.28, 0, .28): P.append(curve(np.array(q) + (o, 0, 0), .23, 4))
        c = min(cols, key=lambda k: np.min(np.linalg.norm(k - q[2], axis=1))); P.append(curve([q[2], c[np.argmin(np.linalg.norm(c - q[2], axis=1))]], .22, 4))
    for name, (b, mid, top, c, d, s, u, rh, rn) in cores.items():
        g = b - d * .7; col = min(cols, key=lambda k: np.min(np.linalg.norm(k - g, axis=1))); st = col[np.argmin(np.linalg.norm(col - g, axis=1))]
        P.append(curve([st, outward((st + g) / 2), g, b + d * .8 + s * (cores[name][1] - b) @ s * .3, mid, top, c - d * rh * .35], [.3, .3, .32, .30, .30, .31, .36], 6)); q = np.random.default_rng(sum(map(ord, name)) + 3); e = c - d * rh * .35; ends = []
        for j in range(5 if name != 'hero' else 7):
            v = q.normal(0, 1, 3); v -= (v @ d) * d; v = v / np.linalg.norm(v); hgt = q.uniform(-.35, .42); p = c + v * rh * q.uniform(.42, .62) + d * rh * hgt; ends.append(p); rad = q.uniform(.24, .34); P.append(curve([e, (e + p) / 2 + v * rh * .12, p], [.31, rad, rad], 5))
            if j: P.append(curve([ends[-2], (ends[-2] + p) / 2 + q.normal(0, .25, 3), p], [rad, rad * .9, rad], 5))
    return P
er0 = Tubes(er_paths(), .16); ntw = true(neuron)
def er(P):
    f = er0(P) + rough(P, .10, .7, 51); m = f < .8
    if m.any():
        p = P[m]; u = np.clip((p[:, 2] - z0 + 2.2) * 2, 0, 1) * (np.abs(p[:, 0]) < 4); u[u > 0] *= np.clip(1 - (disc(p[u > 0]) - .1) / .5, 0, 1); g = smax(f[m], ntw(p) + WALL + .13 + .30 * u, .12); d = np.hypot(p[:, 1], p[:, 2]) < 6.2
        if d.any(): e = p[d]; g[d] = smax(smax(g[d], .17 - mt_far(e), .08), free(e) + .12, .10)
        f[m] = g
    return f
def free(P): q = np.maximum(np.abs(P[:, 0]) - (FREE_X - FREE_R), 0); return FREE_R - np.sqrt(q * q + P[:, 1] ** 2 + P[:, 2] ** 2)    # > 0 inside the free tube
# ---------- densities ----------
RP = 2.17
def disc(P): q = P[:, :2] - hc[:2]; return np.hypot(q[:, 0] * 1.04, q[:, 1] * .96) - RP + rough(np.c_[q, np.zeros(len(q))], .55, 1.5, 61)
def grains(P, s, l): return rough(P, 1, l, s) + .5 * rough(P, 1, l * .5, s + 1)
FINE = 1
def psd(P):
    f = np.full(len(P), 1.0); m = (P[:, 2] > z0 - 3.3) & (P[:, 2] < z0 + .6) & (np.hypot(P[:, 0] - hc[0], P[:, 1] - hc[1]) < 3.3)
    if m.any():
        p = P[m]; a = nt(p) + WALL; c = -a - .160; body = smax(smax(np.abs(c) - .145, disc(p), .12), z0 - 1.15 - p[:, 2], .15)
        f[m] = smax(body, .055 * (-.14 - grains(p, 62, .17) - FINE * .42 * rough(p, 1, .048, 68) + 2.6 * np.clip(c - .02, 0, .2) + .35 * rough(p, 1, .8, 64)), .03); f[m] = smax(f[m], a + .012, .02)
    return f
ZN = [(np.cos(a) * r + hc[0], np.sin(a) * r + hc[1]) for a, r in [(4.71, .22), (0.95, 1.30), (2.25, 1.30), (3.2, 1.05), (4.05, 1.30), (5.35, 1.25), (.05, 1.05)]]
def zone(P):
    f = np.full(len(P), 1.0); m = (np.abs(P[:, 2] - z0 - .5) < 1.2) & (np.hypot(P[:, 0] - hc[0], P[:, 1] - hc[1]) < 2.6)
    if m.any():
        p = P[m]; a = -(ft(p) + WALL); s = np.full(len(p), 9.)
        for x, y in ZN: s = np.minimum(s, np.hypot(p[:, 0] - x, p[:, 1] - y) - .30 + a * .30)
        f[m] = smax(smax(smax(s, a - .42, .1), .012 - a, .02), .05 * (-.15 - 1.1 * grains(p, 71, .15) - FINE * .30 * rough(p, 1, .06, 78)), .05)
    return f
# ---------- quick marching: only blocks near the surface are worked out ----------
def sparse(f, lo, hi, h, B=20, reach=1.0):
    lo = np.array(lo, float); n = np.ceil((np.array(hi) - lo) / h / B).astype(int); V = np.empty(n * B, np.float32); w = B * h; I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3); c = f(lo + (I + .5) * w - h / 2); near = np.abs(c) < w * .87 + reach
    for i, v in zip(I[~near], c[~near]): V[i[0] * B:(i[0] + 1) * B, i[1] * B:(i[1] + 1) * B, i[2] * B:(i[2] + 1) * B] = v
    g = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3) * h; J = I[near]
    for k in range(0, len(J), 100):
        P = (lo + J[k:k + 100, None] * w + g[None]).reshape(-1, 3); q = f(P).reshape(-1, B, B, B)
        for i, v in zip(J[k:k + 100], q): V[i[0] * B:(i[0] + 1) * B, i[1] * B:(i[1] + 1) * B, i[2] * B:(i[2] + 1) * B] = v
    return V, lo
