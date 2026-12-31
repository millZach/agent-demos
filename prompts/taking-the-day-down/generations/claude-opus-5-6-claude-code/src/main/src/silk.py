"""The silk. A sheet of cloth several miles long, laid over the land, caught on the rock towers and pulled towards the horizon.
Solved from coarse to fine on the card, so big billows settle first and small creases come last.
python silk.py [size=2048] [tag=]   writes data/silk<tag>.npz"""
import os, sys, time
import numpy as np, warp as wp
from scipy.ndimage import gaussian_filter, zoom, map_coordinates, minimum_filter, maximum_filter
from layout import *
from land import *
from noise import gnoise, fbm
from cover import lake_dist, look, inside

wp.config.quiet = True; dev = 'cuda:0'


# ---------- the sheet, flat, seen from above ----------
def walk(p, s):
    """Points at arc lengths s (0..1) along a polyline."""
    p = np.asarray(p, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return np.column_stack([np.interp(s * L[-1], L, p[:, k]) for k in range(p.shape[1])])


CORNER = np.array([566., 1004.])


def outline():
    """Hem along the ridge (B), hem running off to the horizon (R), far edge (T) and left edge (L), all in plan."""
    B = smooth_poly([(-760, 78, 0), (-560, 206, 0), (-425, 304, 0), (-300, 398, 0), (-198, 462, 0), (-62, 556, 0), (50, 632, 0), (132, 676, 0), (268, 767, 0), (380, 850, 0), (478, 900, 0), (*CORNER, 0)], 2.)[:, :2]
    R = smooth_poly([(*CORNER, 0), (556, 1100, 0), (530, 1300, 0), (540, 1570, 0), (590, 1880, 0), (612, 2250, 0), (690, 2680, 0), (762, 3150, 0), (838, 3620, 0), (930, 4120, 0), (985, 4600, 0), (1060, 5150, 0), (1160, 5900, 0)], 4.)[:, :2]
    L = smooth_poly([(-760, 78, 0), (-1000, 700, 0), (-1700, 2000, 0), (-2900, 3900, 0), (-4150, 5900, 0)], 4.)[:, :2]
    T = np.array([(-4150, 5900), (1160, 5900)], float); return B, R, L, T


def sheet(n):
    """Plan position of every point of an n x n sheet: fine at the ridge, coarser with distance."""
    B, R, L, T = outline(); u = np.linspace(0, 1, n); q = np.linspace(0, 1, n); g = 9.0; v = (np.exp(q * np.log(g)) - 1) / (g - 1)
    b, t, l, r = walk(B, u), walk(T, u), walk(L, v), walk(R, v); U = u[None, :, None]; V = v[:, None, None]; w = V**.85
    P = (1 - w) * b[None] + w * t[None] + (1 - U) * (l[:, None] - (1 - w) * b[0] - w * t[0]) + U * (r[:, None] - (1 - w) * b[-1] - w * t[-1]); return P


# ---------- solver ----------
@wp.kernel
def push(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), g: wp.array2d(dtype=float), dt: float, keep: float, vmax: float):
    j, i = wp.tid()
    if w[j, i] == 0.: p[j, i] = x[j, i]; return
    q = v[j, i] * keep + wp.vec3(0., 0., -g[j, i]) * dt; s = wp.length(q)
    if s > vmax: q = q * (vmax / s)
    p[j, i] = x[j, i] + q * dt


@wp.kernel
def link(p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), R: wp.array2d(dtype=wp.vec3), su: wp.array2d(dtype=float), sv: wp.array2d(dtype=float), dj: int, di: int, mj: int, oj: int, mi: int, oi: int, sj: int, si: int, kp: float, kc: float, fu: float, fv: float):
    """One family of threads. Points are visited so that no two threads of a turn share a point."""
    a, b = wp.tid(); j = (a // sj) * mj + a % sj + oj; i = (b // si) * mi + b % si + oi; j2 = j + dj; i2 = i + di
    if j >= p.shape[0] or i >= p.shape[1] or j2 >= p.shape[0] or i2 >= p.shape[1] or i2 < 0: return
    wa = w[j, i]; wb = w[j2, i2]; ws = wa + wb
    if ws == 0.: return
    L = wp.length(R[j, i] - R[j2, i2]) * (1. + fu * .5 * (su[j, i] + su[j2, i2]) + fv * .5 * (sv[j, i] + sv[j2, i2])); d = p[j2, i2] - p[j, i]; l = wp.length(d)
    if l < 1e-6: return
    k = kp if l > L else kc
    c = d * (k * (l - L) / l / ws); p[j, i] = p[j, i] + c * wa; p[j2, i2] = p[j2, i2] - c * wb


@wp.kernel
def touch(p: wp.array2d(dtype=wp.vec3), x: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), L: Land, gap: wp.array2d(dtype=float), roof: wp.array2d(dtype=float), mu: float):
    j, i = wp.tid()
    if w[j, i] == 0.: return
    q = p[j, i]; h = height(L, q[0], q[1]) + gap[j, i]; over = q[2] - h - roof[j, i]
    if over > 0.: p[j, i] = q - wp.vec3(0., 0., .12 * over); return
    if q[2] >= h: return
    e = .8; n = wp.normalize(wp.vec3(height(L, q[0] - e, q[1]) - height(L, q[0] + e, q[1]), height(L, q[0], q[1] - e) - height(L, q[0], q[1] + e), 2. * e))
    n = wp.normalize(wp.vec3(n[0], n[1], wp.max(n[2], .30))); dep = (h - q[2]) * n[2]; q = q + n * dep
    m = q - x[j, i]; m = m - n * wp.dot(m, n); s = wp.length(m)
    if s > 1e-7: q = q - m * wp.min(1., mu * dep / s)
    p[j, i] = q


@wp.kernel
def done(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), dt: float):
    j, i = wp.tid(); v[j, i] = (p[j, i] - x[j, i]) / dt; x[j, i] = p[j, i]


FAM = ((0, 1), (1, 0), (1, 1), (1, -1))


def solve(X, W, Rst, SU, SV, G, GAP, ROOF, L, steps, dt, its=2, keep=.985, mu=.45, bend=.25, kc=.8, vmax=60.):
    n0, n1 = X.shape[:2]; A = lambda a, t=float: wp.array(a.astype(np.float32), dtype=t, device=dev)
    x = A(X, wp.vec3); p = wp.clone(x); v = wp.zeros_like(x); w, su, sv, g, gap, roof = A(W), A(SU), A(SV), A(G), A(GAP), A(ROOF); R = A(Rst, wp.vec3)
    def fam(dj, di, kp, kc, fu, fv):
        for c in (0, 1):
            if dj == 0: wp.launch(link, (n0, n1 // 2 + 2), [p, w, R, su, sv, 0, di, 1, 0, 2 * di, c * di, 1, di, kp, kc, fu, fv], device=dev)
            elif di == 0: wp.launch(link, (n0 // 2 + 2, n1), [p, w, R, su, sv, dj, 0, 2 * dj, c * dj, 1, 0, dj, 1, kp, kc, fu, fv], device=dev)
            else: wp.launch(link, (n0 // 2 + 1, n1), [p, w, R, su, sv, dj, di, 2, c, 1, 0, 1, 1, kp, kc, fu, fv], device=dev)
    for s in range(steps):
        wp.launch(push, (n0, n1), [x, v, p, w, g, dt, keep, vmax], device=dev)
        for k in range(its):
            fam(0, 1, 1., kc, 1., 0.); fam(1, 0, 1., kc, 0., 1.); fam(1, 1, .45, .3, .5, .5); fam(1, -1, .45, .3, .5, .5)
            if bend: fam(0, 2, bend, bend, 1., 0.); fam(2, 0, bend, bend, 0., 1.); fam(0, 4, bend * .5, bend * .5, 1., 0.); fam(4, 0, bend * .5, bend * .5, 0., 1.)
            if k == its - 1: wp.launch(touch, (n0, n1), [p, x, w, L, gap, roof, mu], device=dev)
        wp.launch(done, (n0, n1), [x, v, p, dt], device=dev)
    sp = v.numpy(); return x.numpy(), float(np.sqrt((sp**2).sum(-1)).mean())


def ramp(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def tips(L):
    """The highest point of each tower."""
    out = []; h = np.load(f'{DATA}/hero.npy'); x0, y0, d, nx, ny = grid('hero')
    for tx, ty, *_ in TEETH:
        i, j = int((tx - x0) / d), int((ty - y0) / d); r = int(24 / d)
        if i < r or j < r or i >= nx - r or j >= ny - r: continue
        s = h[j - r:j + r, i - r:i + r]; b, a = np.unravel_index(s.argmax(), s.shape); out.append((x0 + (i - r + a + .5) * d, y0 + (j - r + b + .5) * d, s.max()))
    return out


CATCH = {(-560, 232), (-425, 330), (-205, 487), (-62, 583), (128, 700), (262, 792), (468, 930)}     # towers that hold the hem


SPARE = [float(v) for v in os.environ.get('SPARE', '.24,.06,.045').split(',')]     # spare cloth across the pull: at the hem, on the near slope, in the valley
PULL = np.array([.150, .989])       # the way it is being pulled: towards the far side of the highest peak


def folds(P, back, cell):
    """Air caught under the cloth: broad swells that run the way it is pulled and calm down with distance. Metres.
    The smaller folds are not drawn here, they come from cloth to spare."""
    x, y = P[..., 0].astype(np.float32), P[..., 1].astype(np.float32); bend = 80 * fbm(x, y, 1300, 2, 301)
    c = x * PULL[1] - y * PULL[0] + bend; s = x * PULL[0] + y * PULL[1]; k = lambda w, l, seed: gnoise((c / w).astype(np.float32), (s / l).astype(np.float32), seed); hold = lambda w: ramp(w / cell, 3.0, 5.0)
    a = .12 + .30 * (1 - ramp(back, 1500, 3600)) + .58 * (1 - ramp(back, 500, 1900)); return a * (6.5 * (.5 + .5 * k(230, 2300, 1)) * hold(60) + 4.0 * (.5 + .5 * k(104, 1700, 2)) * hold(26))


WOODS = {}


def woods(x, y):
    """How dense the forest is under a point. Over treetops the cloth is taut: spare cloth would buckle between them."""
    for k in ('near', 'mid'):
        if k not in WOODS: WOODS[k] = gaussian_filter(np.load(f'{DATA}/cover_{k}.npz')['forest'], 26 / grid(k)[2])
    w = inside('near', x, y); return look(WOODS['near'], 'near', x, y) * w + look(WOODS['mid'], 'mid', x, y) * (1 - w)


def free(X, rounds=8):
    """Lifts the few squares that still touch the sharp land between their points."""
    L = land()
    for r in range(rounds):
        a, b, c, d = X[:-1, :-1], X[:-1, 1:], X[1:, :-1], X[1:, 1:]; need = np.zeros(X.shape[:2], np.float32); n = 0
        for u, v in ((.5, .5), (.5, 0), (0, .5), (.25, .25), (.75, .75), (.75, .25), (.25, .75), (1, .5), (.5, 1)):
            P = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v; g = P[..., 2] - heights(L, P[..., 0], P[..., 1]); k = np.nonzero(g < .12); n += len(k[0]); q = (.25 - g[k]).astype(np.float32)
            for dj in (0, 1):
                for di in (0, 1): np.maximum.at(need, (k[0] + dj, k[1] + di), q)
        if n == 0: break
        X = X.copy(); X[..., 2] += np.maximum(need, .6 * maximum_filter(need, 3))
    print(f'lifted the last squares off the ground, {r} rounds', flush=True); return X


def main(size=2048, tag='', **kw):
    wp.init(); t0 = time.time(); L = land(dilate=dict(hero=2, near=1, mid=1), pre='canopy_')
    n = 256; X = None; rng = np.random.default_rng(4); sharp = {k: np.load(f'{DATA}/{k}.npy') for k in ('hero', 'near')}
    tip = tips(L); hold = [(*q, float(np.clip(.44 * t[2], 15, 44))) for q in tip for t in TEETH if t[:2] in CATCH and np.hypot(q[0] - t[0], q[1] - t[1]) < 26]; print('held by', [tuple(int(v) for v in q) for q in hold], flush=True)
    while n <= size:
        P = sheet(n); back = np.linalg.norm(P - P[:1], axis=2)            # metres behind the hem along each thread
        cell = np.linalg.norm(np.diff(P, axis=1, append=P[:, -2:-1]), axis=2); H = heights(L, P[..., 0], P[..., 1]); H = np.where(back > 0, H, H)
        # Length of the threads: cut for smooth ground, with a little to spare across the pull and almost none along it
        near = 1 - ramp(back, 60, 900); k = max(3, n // 16) | 1; bare = maximum_filter(minimum_filter(H, k, mode='nearest'), k, mode='nearest')     # the ground without the towers
        low = 1 - ramp(back, 150, 420); Hs = gaussian_filter(H * (1 - low) + bare * low, n / 110, mode='nearest')
        air = folds(P, back, cell) * ramp(back, 90, 520) * (1 - ramp(-lake_dist(P[..., 0], P[..., 1]), -40, 15)); Rst = np.dstack([P, Hs + air]); side = np.linalg.norm(P - P[:, -1:], axis=2)                           # metres from the hem that runs off to the horizon
        part = {256: .2, 512: .55}.get(n, 1.); dl = lake_dist(P[..., 0], P[..., 1])          # small folds must stay small: most of the spare cloth is let in late
        SU = SPARE[0] * (1 - ramp(back, 30, 150)) + part * SPARE[1] * (1 - ramp(back, 60, 700)) + part * SPARE[2] * (1 - ramp(back, 900, 3000)) * (1 - .97 * ramp(-dl, -60, 30)) + .004; al = np.cumsum(np.r_[0, np.linalg.norm(np.diff(P[0], axis=0), axis=1)])[None] * np.ones((n, 1))
        SU = SU * np.clip(1 + 1.1 * gnoise((al / 8.5).astype(np.float32), (back / 170).astype(np.float32), 61) + .8 * gnoise((al / 27).astype(np.float32), (back / 420).astype(np.float32), 62), .1, 3)
        SU = SU * (1 - .92 * ramp(woods(P[..., 0], P[..., 1]), .06, .40)); SV = .003 + .020 * (1 - ramp(side, 0, 160)) * ramp(back, 100, 500)
        G = np.full((n, n), 9.8) * (1 - .25 * near); GAP = np.clip(.22 * cell, .35, 1.3); W = np.ones((n, n)); W[-1] = 0; W[:, 0] = 0
        GAP = GAP + air; Hv = gaussian_filter(H, n / 60, mode='nearest'); steep = np.hypot(np.gradient(Hv, axis=1) / np.maximum(cell, .1), np.gradient(Hv, axis=0) / np.maximum(np.gradient(back, axis=0), .1))
        ROOF = 2.5 + 4.5 * ramp(dl, 0, 60) + 400 * np.maximum(1 - ramp(back, 330, 800), ramp(steep, .14, .34))                        # on level ground cloth cannot stand up by itself
        if X is None:
            env = np.maximum(gaussian_filter(H, 5, mode='nearest') + 14, H + 2); X = np.dstack([P, env * near + (H + 3 + air) * (1 - near)])
        else: X = np.dstack([zoom(X[..., k], n / X.shape[0], order=3, mode='nearest', grid_mode=False) for k in range(3)])
        for q in hold:                                                   # the fold of cloth that hangs on each tower
            d = np.hypot(P[:3, :, 0] - q[0], P[:3, :, 1] - q[1])[0]; i = int(d.argmin()); j = int(np.argmin(np.abs(back[:, i] - q[3])))
            r = max(0, int(1.4 / cell[0, i])); W[j:j + r + 1, i - r:i + r + 1] = 0
            for a in range(-r, r + 1): X[j:j + r + 1, i + a] = np.array([q[0], q[1], q[2] + 1.0]) + np.c_[np.full(r + 1, a * cell[0, i] * .8), np.arange(r + 1) * cell[0, i] * .8 - r * .3, np.zeros(r + 1)] * .8
        edge = X[-1, :, 2] * 0 + H[-1] + GAP[-1]; X[-1] = np.c_[P[-1], edge]; X[:, 0] = np.c_[P[:, 0], H[:, 0] + GAP[:, 0]]
        steps, dt = {256: (1500, .05), 512: (700, .03), 1024: (500, .02), 2048: (460, .013)}[n]
        X, sp = solve(X, W, Rst, SU, SV, G, GAP, ROOF, L, steps, dt, its=3 if n < 1024 else 2, bend={256: .10, 512: .12, 1024: .12, 2048: .10}[n]); print(f'{n} x {n}: still moving {sp:.2f} m/s, {time.time()-t0:.1f} s', flush=True)
        if n == size: break
        n *= 2
    X = free(X); lift = X[..., 2] - heights(land(), X[..., 0], X[..., 1]); print(f'lowest clearance {lift.min():.2f} m, highest {lift.max():.1f} m, under ground {100*(lift<0).mean():.3f} %', flush=True)
    uu = np.cumsum(np.r_[0, np.linalg.norm(np.diff(P[0], axis=0), axis=1)])
    np.savez(f'{DATA}/silk{tag}.npz', X=X.astype(np.float32), side=side.astype(np.float32), back=back.astype(np.float32), along=uu.astype(np.float32), cell=cell.astype(np.float32), hold=np.array(hold)); print(f'saved {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__':
    kv = dict(a.split('=') for a in sys.argv[1:])
    if 'fix' in kv: wp.init(); p = f"{DATA}/silk{kv.get('tag', '')}.npz"; Q = dict(np.load(p)); Q['X'] = free(Q['X']).astype(np.float32); np.savez(p, **Q); sys.exit()
    main(int(kv.get('size', 2048)), kv.get('tag', ''))
