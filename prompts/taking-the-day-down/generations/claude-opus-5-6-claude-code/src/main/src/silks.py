"""The silk in the four later stills. Same cloth and same solver as silk.py, other moments of the pull.
SHOT=band python silks.py      writes data/silk<tag>.npz"""
import sys, time
import numpy as np, warp as wp
from scipy.ndimage import gaussian_filter, gaussian_filter1d, zoom
from layout import *
from land import *
from noise import gnoise, fbm
from silk import solve, ramp, smooth_poly, walk, folds, woods, PULL
from scipy.ndimage import maximum_filter, minimum_filter, map_coordinates
from cover import lake_dist

wp.config.quiet = True


def free(X, L, gap=.12, rounds=10, more=.13):
    """Lifts the few squares that still touch something sharp between their points."""
    for r in range(rounds):
        a, b, c, d = X[:-1, :-1], X[:-1, 1:], X[1:, :-1], X[1:, 1:]; need = np.zeros(X.shape[:2], np.float32); n = 0
        for u, v in ((.5, .5), (.5, 0), (0, .5), (.25, .25), (.75, .75), (.75, .25), (.25, .75), (1, .5), (.5, 1), (0, 0)):
            P = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v; g = P[..., 2] - heights(L, P[..., 0], P[..., 1]).reshape(P.shape[:2]); k = np.nonzero(g < gap); n += len(k[0]); q = (gap + more - g[k]).astype(np.float32)
            for dj in (0, 1):
                for di in (0, 1): np.maximum.at(need, (k[0] + dj, k[1] + di), q)
        if n == 0: break
        X = X.copy(); X[..., 2] += np.maximum(need, .6 * maximum_filter(need, 3))
    print(f'lifted the last squares off the ground, {r} rounds', flush=True); return X


def patch(B, R, T, Lf, dense, g, lag=None):
    """Plan position of every point of an n x n sheet between hem (B), right hem (R), far edge (T) and left edge (Lf).
    dense: (from, to, metres): between these two places of the hem (metres along it) the points stand this close."""
    B, R, Lf = (smooth_poly(np.c_[np.array(q, float), np.zeros(len(q))], 1.5)[:, :2] for q in (B, R, Lf)); T = np.array(T, float); B = B if lag is None else B + lag(B); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; a, b, fine = dense; dist = np.maximum(np.maximum(a - s, s - b), 0); w = 1 / (fine * (1 + dist / 26.)); c = np.r_[0, np.cumsum(.5 * (w[1:] + w[:-1]) * np.diff(s))]; print(f'hem {s[-1]:.0f} m, {c[-1]:.0f} points wanted along it', flush=True)
    def sheet(n):
        u = np.interp(np.linspace(0, c[-1], n), c, s) / s[-1]; q = np.linspace(0, 1, n); v = (np.exp(q * np.log(g)) - 1) / (g - 1); b_, t, l, r = walk(B, u), walk(T, u), walk(Lf, v), walk(R, v); U, V = u[None, :, None], v[:, None, None]; w_ = V**.85
        return (1 - w_) * b_[None] + w_ * t[None] + (1 - U) * (l[:, None] - (1 - w_) * b_[0] - w_ * t[0]) + U * (r[:, None] - (1 - w_) * b_[-1] - w_ * t[-1])
    return sheet


def pull(sheet, pre, hold, spare, size=2048, dilate=None, gaps=(.22, .35, 1.3), start=14., taut=.004, sizes=(256, 512, 1024, 2048), tune=None, tents=(), shape=None, slack=None, held=None, last=460):
    """Lays the sheet over the land from coarse to fine. hold: (x, y, z, metres behind the hem, half width) of every place where it is caught. spare(back, side, P): extra cloth across and along the pull."""
    t0 = time.time(); L = land(dilate=dilate, pre=pre); bare = land(); X = None
    for n in [k for k in sizes if k <= size]:
        P = sheet(n); back = np.linalg.norm(P - P[:1], axis=2); side = np.linalg.norm(P - P[:, -1:], axis=2); cell = np.linalg.norm(np.diff(P, axis=1, append=P[:, -2:-1]), axis=2); H = heights(L, P[..., 0], P[..., 1]).reshape(n, n); H0 = heights(bare, P[..., 0], P[..., 1]).reshape(n, n); dl = lake_dist(P[..., 0], P[..., 1])
        near = 1 - ramp(back, 60, 900); air = folds(P, back, cell) * ramp(back, 140, 620) * (1 - ramp(-dl, -40, 15)); al = np.cumsum(np.r_[0, np.linalg.norm(np.diff(P[0], axis=0), axis=1)])[None] * np.ones((n, 1)); lift = shape(P, back, side, al, dl, cell) if shape else 0.; Rst = np.dstack([P, gaussian_filter(H0, n / 160, mode='nearest') + air + lift]); part = {256: .3, 512: .65}.get(n, 1.); SU, SV = spare(back, side, P); G1 = lambda w, l, seed: gnoise((al / w).astype(np.float32), (back / l).astype(np.float32), seed)
        SU = SU * (part + (1 - part) * (back < 60)) * np.clip(1 + .9 * G1(7., 150, 61) + .7 * G1(24, 420, 62), .15, 2.6); SU = SU * (1 - .92 * ramp(woods(P[..., 0], P[..., 1]), .06, .40)) + .004; SV = SV + .003
        if slack: SU, SV = slack(dl, SU, SV)
        G = np.full((n, n), 9.8) * (1 - .25 * near); GAP = np.clip(gaps[0] * cell, gaps[1], gaps[2]) + air; W = np.ones((n, n)); W[-1] = 0; W[:, 0] = 0; Hv = gaussian_filter(H, n / 60, mode='nearest'); steep = np.hypot(np.gradient(Hv, axis=1) / np.maximum(cell, .1), np.gradient(Hv, axis=0) / np.maximum(np.gradient(back, axis=0), .1)); ROOF = 2.5 + 4.5 * ramp(dl, 0, 60) + 400 * np.maximum(1 - ramp(back, 330, 800), ramp(steep, .14, .34))
        if tune: G, GAP, ROOF, W = tune(P, back, side, dl, cell, G, GAP, ROOF, W)
        GAP = GAP + lift
        if X is None: env = np.maximum(gaussian_filter(H, 5, mode='nearest') + start, H + 2); X = np.dstack([P, env * near + (H + 3 + air) * (1 - near)]); [np.maximum(X[..., 2], z - k * np.hypot(P[..., 0] - x, P[..., 1] - y)**p, out=X[..., 2]) for x, y, z, k, p in tents]
        else: X = np.dstack([zoom(X[..., k], n / X.shape[0], order=3, mode='nearest', grid_mode=False) for k in range(3)])
        for q in hold:
            i = int(np.argmin(np.hypot(P[0, :, 0] - q[0], P[0, :, 1] - q[1]))); j = int(np.argmin(np.abs(back[:, i] - q[3]))); r = max(0, int(round(q[4] / cell[0, i]))); dj = max(1, int(round(.5 * q[4] / max(back[1, i], .02)))) if n > 512 else 1; W[j:j + dj, i - r:i + r + 1] = 0; t = P[0, min(i + 4, n - 1)] - P[0, i - 4]; t /= np.linalg.norm(t)
            for a in range(-r, r + 1): X[j:j + dj, i + a] = np.array(q[:3]) + np.r_[t * a * cell[0, i] * .5, -.05 * abs(a) * cell[0, i]]
        if held: q = held(dl); X[q] = np.dstack([P, H + GAP])[q]; W[q] = 0
        X[-1, :, 2] = H[-1] + GAP[-1]; X[:, 0] = np.c_[P[:, 0], H[:, 0] + GAP[:, 0]]; steps, dt = {256: (1500, .05), 512: (700, .03), 1024: (500, .02), 2048: (last, .013)}[n]
        X, sp = solve(X, W, Rst, SU, SV, G, GAP, ROOF, L, steps, dt, its=3 if n < 1024 else 2, bend={256: .10, 512: .12, 1024: .12, 2048: .10}[n], mu=.5); print(f'{n} x {n}: still moving {sp:.2f} m/s, {time.time()-t0:.1f} s', flush=True)
    if held:          # no step where the cloth that lies still meets the cloth that hangs
        from scipy.ndimage import distance_transform_edt as off; q = held(dl); w = np.exp(-(np.minimum(off(q), off(~q)) / 9.)**2) * (dl < 6); X = X.astype(np.float64); X[..., 2] += w * (gaussian_filter(X[..., 2], 5., mode='nearest') - X[..., 2])
    X = free(X.astype(np.float64), land(pre=pre), more=.02 if held else .13); save(X, back, side, al, hold or [(0, 0, 0, 0)], t0); return X


# ---------- the lake: the hem drags over the water, soaked and heavy ----------
# Where the hem is heaviest it hangs back towards us and ploughs the water (x, y). Between two such points: metres it runs ahead, metres the wind lifts it, how hard it drags.
HEAVY = [(-1600, 1130), (-1000, 1232), (-600, 1305), (-395, 1338), (-215, 1361), (-78, 1406), (14, 1470), (110, 1538), (203, 1586), (284, 1618), (338, 1668)]
AHEAD = [30, 24, 18, 14, 11, 15, 9, 8, 6, 4]
LIFT = [0, 0, 0, 0, 0, 8.5, 0, 4.2, 0, 0]
DRAG = [0, 0, .5, .6, .9, 1.15, 1.25, .95, .8, .5, .2]


def lake_hem():
    """The hem seen from above, one point every metre, and where along it the heavy points are."""
    C = np.array(HEAVY, float); out, at, n = [], [0], 0
    for a, b, h in zip(C[:-1], C[1:], AHEAD):
        m = max(8, int(np.linalg.norm(b - a))); t = np.linspace(0, 1, m, endpoint=False)[:, None]; out.append(a + (b - a) * t + PULL * h * (4 * t * (1 - t))**.72); n += m; at.append(n)
    p = np.vstack(out + [C[-1:]]); q = np.dstack([gaussian_filter1d(p[:, k], 2.4, mode='nearest') for k in (0, 1)])[0]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; w = lambda l, k: gnoise((s / l).astype(np.float32), (0 * s + .37).astype(np.float32), k)
    q = q + PULL * (.75 * w(13., 921) + .30 * w(5., 922))[:, None]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; return q, s[np.minimum(at, len(s) - 1)]


def tented():
    """Over the spire of the church the cloth stands like a tent. It is far too tight to follow the tower down."""
    import os
    v = np.load(f'{DATA}/village_lights.npz')['vane']; z = np.load(f'{DATA}/canopy_village.npy'); x0, y0, d, nx, ny = grid('village'); x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); np.save(f'{DATA}/tent_village.npy', np.maximum(z, v[2] + 1.9 - 3.1 * np.hypot(x - v[0], y - v[1])**.72).astype(np.float32))
    for n in LEVELS:
        a, b = f'{DATA}/canopy_{n}.npy', f'{DATA}/tent_{n}.npy'
        if n != 'village' and os.path.exists(a) and not os.path.exists(b): os.symlink(os.path.abspath(a), b)
    return v


def lake(size=2048):
    v = tented()
    B, at = lake_hem(); R = [tuple(B[-1]), (376, 1775), (406, 1905), (444, 2065), (505, 2260), (592, 2500), (690, 2800), (770, 3150), (845, 3620), (932, 4120), (985, 4600), (1060, 5150), (1160, 5900)]; T = [(-4150, 5900), (1160, 5900)]; Lf = [tuple(B[0]), (-2000, 2300), (-2900, 3900), (-4150, 5900)]; g = np.random.default_rng(41)
    free_ = []; fans = [[(g.uniform(-1.05, 1.05), g.uniform(.075, .150), g.uniform(70, 230), g.uniform(.30, .95), g.uniform(0, 6)) for _ in range(5)] for _ in HEAVY]

    def spare(back, side, P): on = ramp(-lake_dist(P[..., 0], P[..., 1]), 0, 12); t = 1 - ramp(np.hypot(P[..., 0] - v[0], P[..., 1] - v[1]), 12, 44); return (1 - on) * (.10 * (1 - ramp(back, 60, 300)) + .028 * (1 - ramp(back, 900, 3000))) + .42 * t, .008 * (1 - ramp(back, 60, 300)) * (1 - on) + .42 * t

    def shape(P, back, side, al, dl, cell):
        """How the cloth stands above the water: filled by the wind between two heavy points, folded where one holds it back, flat and soaked everywhere else."""
        z = np.zeros_like(back); up = np.zeros_like(back); c, l = P[..., 0] * PULL[1] - P[..., 1] * PULL[0], P[..., 0] * PULL[0] + P[..., 1] * PULL[1]; k = lambda a, b, w, ln, sd: gnoise((a / w).astype(np.float32), (b / ln).astype(np.float32), sd)
        for i, h in enumerate(LIFT):
            if not h: continue
            w = at[i + 1] - at[i]; t = np.clip((al - at[i]) / w, 0, 1); a = np.sin(np.pi * t**.92); far = back / w * 110; f = (.80 + .20 * ramp(far, 0, 15)) * (1 - ramp(far, 18, 128)) + .085 * (1 - ramp(far, 110, 300)); z += h * a**(1.1 + far / 30) * f * (1 + .10 * k(al, back, 21., 60, 941 + i)); up = np.maximum(up, h * a**(1.1 + far / 30) * f); z += .040 * h * np.sin(2 * np.pi * (al / 12.8 + .35 * k(al, back, 30., 40, 951 + i))) * np.exp(-back / 17) * a * ramp(cell, 3.2, 1.2)
        for i, s0 in enumerate(at):
            q = (al - s0) / (back + 5.); near = np.abs(q) < 1.6
            for a0, w, reach, amp, ph in fans[i]: r = (w * (back + 5.)) / np.maximum(cell, .05); z += np.where(near, amp / np.cosh((q - a0 - .06 * np.sin(back / 38 + ph)) / w) * ramp(back, 1.5, 17) * (1 - ramp(back, .4 * reach, reach)) * ramp(r, .9, 1.8), 0)
        long_ = ((.5 + .5 * k(c + .10 * l, l, 24., 420, 961))**3 * 1.7 * ramp(cell, 5., 2.2) + (.5 + .5 * k(c - .06 * l, l, 58., 700, 962))**3 * 3.0 * ramp(cell, 12., 5.)) * ramp(back, 14, 90) * (1 - ramp(back, 330, 620)); free_.clear(); free_.append(up > .35); return (z + long_) * ramp(-dl, 1, 13)

    def tune(P, back, side, dl, cell, G, GAP, ROOF, W): on = ramp(-dl, -1, 9); return G, GAP * (1 - on) + on * .05, ROOF * (1 - on) + on * .22, W

    def slack(dl, SU, SV): on = ramp(-dl, -1, 9); return SU * (1 - on) - .004 * on, SV * (1 - on) - .003 * on          # on the water nothing is left over that could ripple

    pull(patch(B, R, T, Lf, (at[5] - 45, at[9] + 10, .30), 60.), 'tent_', [], spare, size, dilate=dict(village=1, lake=1, near=1), gaps=(.22, .35, 1.3), start=2.5, tune=tune, shape=shape, slack=slack, held=lambda dl: (dl < -3) & ~free_[0], last=200)


# ---------- the village: off one roof after another, and the hem caught in the tail of the weathercock ----------
def village(size=2048):
    hook = np.load(f'{DATA}/village_lights.npz')['hook']; hx, hy = hook[:2]
    B = [*VHEM[:10], (hx, hy), *VHEM[11:]]
    R = [B[-1], (520, 2720), (650, 2960), (740, 3260), (806, 3540), (860, 3760), (930, 4120), (985, 4600), (1060, 5150), (1160, 5900)]; T = [(-4150, 5900), (1160, 5900)]; Lf = [B[0], (-1400, 2900), (-2300, 3900), (-4150, 5900)]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(smooth_poly(np.c_[np.array(B, float), np.zeros(len(B))], 1.5)[:, :2], axis=0), axis=1))]; p = smooth_poly(np.c_[np.array(B, float), np.zeros(len(B))], 1.5)[:, :2]; at = lambda x, y: s[np.argmin(np.hypot(p[:, 0] - x, p[:, 1] - y))]

    def homes(P):          # on the open meadow spare cloth would only roll up into hoses
        from village import PADS, rect_dist
        x, y = P[..., 0], P[..., 1]; k = (x > 0) & (x < 500) & (y > 2140) & (y < 2660); o = np.full(x.shape, 1e3); o[k] = np.min([rect_dist(x[k], y[k], *p[1:]) for p in PADS], 0); return 1 - ramp(o, 5, 24)

    def spare(back, side, P): d = np.hypot(P[..., 0] - hx, P[..., 1] - hy); h = homes(P); edge = 1 - ramp(back, 14, 40); q = np.maximum(h, .55 * edge); return (.17 * (1 - ramp(back, 60, 200)) * (.10 + .90 * q) + .035 * (1 - ramp(back, 220, 900)) * (.25 + .75 * h) + .02 * (1 - ramp(back, 900, 3000)) * (.4 + .6 * h)) * (.12 + .88 * ramp(d, 22, 62)), (.040 * (1 - ramp(back, 180, 420)) + .010 * (1 - ramp(back, 500, 900))) * ramp(d, 20, 70) * (.15 + .85 * h)

    def tune(P, back, side, dl, cell, G, GAP, ROOF, W): d = np.hypot(P[..., 0] - hx, P[..., 1] - hy); return G * (1 - .80 * (1 - ramp(d, 14, 80))), GAP, ROOF, W

    pull(patch(B, R, T, Lf, (at(96, 2384), at(324, 2489), .205), 60.), 'canopy_', [(*hook, 0., .32)], spare, size, dilate=dict(village=1, lake=1, near=1), gaps=(.22, .30, 1.3), start=8., tune=tune, tents=[(*hook, 2.35, .74)])


def save(X, back, side, along, hold, t0):
    lift = X[..., 2] - heights(land(), X[..., 0], X[..., 1]).reshape(X.shape[:2]); print(f'lowest clearance {lift.min():.2f} m, under ground {100*(lift<0).mean():.3f} %', flush=True)
    cell = np.linalg.norm(np.diff(X, axis=1, append=X[:, -2:-1]), axis=2); np.savez(f'{DATA}/silk{TAG}.npz', X=X.astype(np.float32), back=back.astype(np.float32), side=side.astype(np.float32), along=along.astype(np.float32), cell=cell.astype(np.float32), hold=np.array(hold)); print(f'saved {TAG} {time.time()-t0:.1f} s', flush=True)


def summit(): z = np.load(f'{DATA}/peak.npy'); x0, y0, d, nx, ny = grid('peak'); j, i = np.unravel_index(z.argmax(), z.shape); return np.array([x0 + (i + .5) * d, y0 + (j + .5) * d, z.max()])


# ---------- the last band: its corner speared on the summit, both hems stretched tight to the horizon ----------
# az: where it is pulled. nose: metres from the thorn to the very corner. wide: metres from hem to hem. grow: how much wider it gets with every metre far out. up: how high on the thorn it hangs
BAND = dict(az=-21., nose=6.8, wide=12.5, grow=.0008, end=60000., up=4.8)


@wp.kernel
def blow(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), air: wp.array2d(dtype=wp.vec3), g: float, dt: float, keep: float, vmax: float):
    """Weight and wind. The wind only pushes where it meets the cloth, so every fold catches it differently."""
    j, i = wp.tid(); n0 = x.shape[0]; n1 = x.shape[1]
    if w[j, i] == 0.: p[j, i] = x[j, i]; return
    n = wp.normalize(wp.cross(x[wp.min(j + 1, n0 - 1), i] - x[wp.max(j - 1, 0), i], x[j, wp.min(i + 1, n1 - 1)] - x[j, wp.max(i - 1, 0)]))
    q = v[j, i] * keep + (wp.vec3(0., 0., -g) + n * wp.dot(n, air[j, i])) * dt; s = wp.length(q)
    if s > vmax: q = q * (vmax / s)
    p[j, i] = x[j, i] + q * dt


def hang(X, W, Rst, SU, SV, GAP, AIR, L, steps, dt, g=4., its=4, keep=.97, bend=.22, stiff=.36, near_rows=1000, kc=.7, vmax=20.):
    """The same cloth as in silk.py, hanging free in the wind."""
    from silk import link, touch, done, dev
    n0, n1 = X.shape[:2]; A = lambda a, t=float: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); x = A(X, wp.vec3); p = wp.clone(x); v = wp.zeros_like(x); w, su, sv, gap, roof = A(W), A(SU), A(SV), A(GAP), A(GAP * 0 + 1e5); R, air = A(Rst, wp.vec3), A(AIR, wp.vec3)

    def fam(dj, di, kp, kc, fu, fv):
        for c in (0, 1):
            if dj == 0: wp.launch(link, (n0, n1 // 2 + 2), [p, w, R, su, sv, 0, di, 1, 0, 2 * di, c * di, 1, di, kp, kc, fu, fv], device=dev)
            elif di == 0: wp.launch(link, (n0 // 2 + 2, n1), [p, w, R, su, sv, dj, 0, 2 * dj, c * dj, 1, 0, dj, 1, kp, kc, fu, fv], device=dev)
            else: wp.launch(link, (n0 // 2 + 1, n1), [p, w, R, su, sv, dj, di, 2, c, 1, 0, 1, 1, kp, kc, fu, fv], device=dev)
    for s in range(steps):
        wp.launch(blow, (n0, n1), [x, v, p, w, air, g, dt, keep, vmax], device=dev)
        for k in range(its):
            fam(0, 1, 1., kc, 1., 0.); fam(1, 0, 1., kc, 0., 1.); fam(1, 1, .35, .25, .5, .5); fam(1, -1, .35, .25, .5, .5)
            for m in (2, 4, 8): fam(0, m, bend / (m / 2)**.5, bend / (m / 2)**.5, 1., 0.)
            for m in (2, 4): fam(m, 0, bend, bend, 0., 1.)
            for m in (4, 8, 16, 28):          # near the rock stiffer along the pull: it falls into long waves there, not into crumples
                for c in (0, 1): wp.launch(link, (near_rows // 2 + 2, n1), [p, w, R, su, sv, m, 0, 2 * m, c * m, 1, 0, m, 1, stiff, stiff, 0., 1.], device=dev)
            for m in (128, 32, 8, 2, 1, 1):          # the two hems carry the pull like ropes: they never stretch
                for col in (0, n1 - 1):
                    for c in (0, 1): wp.launch(link, (n0 // 2 + 2, 1), [p, w, R, su, sv, m, 0, 2 * m, c * m, 1, col, m, 1, 1., 0., 0., 0.], device=dev)
            if k == its - 1: wp.launch(touch, (n0, n1), [p, x, w, L, gap, roof, .5], device=dev)
        wp.launch(done, (n0, n1), [x, v, p, dt], device=dev)
    sp = v.numpy(); return x.numpy(), float(np.sqrt((sp**2).sum(-1)).mean())


def band(n0=2400, n1=300, steps=650):
    import os
    from scipy.interpolate import PchipInterpolator
    t0 = time.time(); S = summit(); az = np.radians(BAND['az']); d = np.array([np.sin(az), np.cos(az)]); r = np.array([d[1], -d[0]]); N, UP_, GROW = BAND['nose'], BAND['up'], BAND['grow']; steps = int(os.environ.get('STEPS', steps)); c = np.linspace(0, 1, n1)
    a = np.linspace(3000, BAND['end'], 1200)[:, None] * np.ones(9); b = np.linspace(-1, 1, 9)[None] * (30 + .0025 * a); g = heights(land(), S[0] + d[0] * a + r[0] * b, S[1] + d[1] * a + r[1] * b); need = (g + 6 + .70 * (BAND['wide'] + GROW * a) - S[2] - UP_) / a; pass_ = max(.001, need.max()); eye = np.array(CAM['pos']); sight = (g.max(1) - eye[2]) / a[:, 0]; near_ = a[:, 0] < 52000; k_ = int(np.argmax(np.where(near_, sight, -9))); RIDGE, brow = a[k_, 0], sight[k_]; print(f'caught at {S.round(1)}, clears the far ranges with a rise of {pass_*1000:.1f} m per km, goes out of sight behind the ridge at {RIDGE/1000:.1f} km', flush=True)
    LEAN0, MID = 48., .32          # how steep it lies over the rock, and which of its threads the rock has gone through (0: upper hem, 1: lower hem)

    def shape(s):
        """The cloth as the pull alone would hold it. Rows: s metres from the thorn, less than nothing on the side of the corner. Points across: 0 the upper hem, 1 the lower one."""
        curve = lambda pts: PchipInterpolator(*np.array(pts, float).T)(np.clip(s, pts[0][0], pts[-1][0])); q = c[None] * np.ones((len(s), 1)); ls = np.log1p(np.maximum(s, 0) / 60.)[:, None] * np.ones(n1); m = np.maximum(-s, 0)[:, None] * np.ones(n1); k = lambda u, v, seed: gnoise(*(np.ascontiguousarray(np.broadcast_to(a, q.shape), np.float32) for a in (u, v)), seed)
        wide = curve([(0, 8.2), (7, 8.5), (36, 10.0), (84, 11.8), (150, BAND['wide']), (400, BAND['wide'])]) + GROW * np.maximum(s - 1500, 0)
        G = curve([(-N, .90), (-.7 * N, .84), (-.35 * N, .70), (-.6, .60), (.8, .60), (7, .67), (18, .79), (42, .935), (90, 1.)])          # where it is caught the cloth is drawn together to three fifths of its width, the rest of it stands in folds
        wide = np.where(s < 0, (.06 + 4.86 * (1 + np.minimum(s, 0) / N)) / G, wide); t = wide[:, None] * q          # the corner: two straight hems that meet
        lean = np.radians(curve([(-N, 82), (-2.6, 80), (-1.2, 66), (.3, LEAN0), (8, 42), (20, 33), (40, 24), (75, 16), (130, 10), (200, 7), (420, 9), (900, 8), (2000, 14), (60000, 17)]) + sum(p * np.exp(-((ls[:, 0] - c_) / w_)**2) for c_, w_, p in TURNS))[:, None]
        folds = 4.3; bent = q + .042 * np.sin(2 * np.pi * 1.35 * q + 1.) + .017 * np.sin(2 * np.pi * 2.7 * q + 4.) + .012 * k(ls * 3, q * 3, 79); pitch_ = wide * G / folds; deep = pitch_ / np.pi * np.sqrt(np.maximum(1 / G - 1, 0)); h = deep[:, None] * np.sin(2 * np.pi * folds * bent + .7) * (.95 + .5 * k(q * 4.4, 0 * q + .3, 80))
        out = np.maximum(s, 0)[:, None]; free_ = ramp(q, .04, 1.)**1.15; turn = 2 * np.pi * (ls / .46 + .22 * q + .16 * k(ls * .9, q * .8, 71)); wave = np.sin(turn + .6) + .35 * np.sin(1.83 * turn + 2. + 1.1 * k(ls * 1.3, q * 1.2, 72)); wave *= .72 + .75 * k(ls * 1.15, q * .5, 73)
        g_ = np.random.default_rng(8); fold = np.zeros_like(q)
        for c0 in (.13, .30, .47, .66, .85): c1 = c0 + .035 * np.sin(ls * g_.uniform(1.5, 3.) + g_.uniform(0, 6)) * np.minimum(ls * 2, 1); w0 = g_.uniform(.045, .075) * (1 + .5 * ls); fold += g_.uniform(.55, 1.) * (1 if g_.random() < .7 else -.8) / np.cosh((q - c1) / w0) * (1 - ramp(ls, g_.uniform(.45, 1.), g_.uniform(1.3, 2.4)))          # tension folds: all of them come from the point where the cloth is caught
        h = h + (.050 - .010 * ramp(ls, 1.0, 2.2)) * wide[:, None] * free_ * wave * ramp(out, 8, 60) + .042 * wide[:, None] * fold * ramp(out, 3, 22) + .26 * np.exp(-(s[:, None] / 1.4)**2 - ((q - MID) / .15)**2)          # the last: it is lifted a little where the rock comes through
        off = ramp(out, 36, 130); fine_ = 4.6 - 2.3 * ramp(ls, 1.0, 3.2); h = h + off * wide[:, None] * (.105 * (.30 + .70 * free_) * np.sin(2 * np.pi * (ls / .43 + .34 * q + .26 * k(ls * 1.1, q * .8, 91))) * (.75 + .9 * k(ls * 1.6, q * .6, 92)) + .072 * k(q * fine_ + 1.1 * ls + .5 * k(ls * 2.2, q * 2, 93), ls * 1.7, 94))          # farther out: slow billows, and long folds that run slantwise from hem to hem
        across = (q - MID) * (wide * G)[:, None]; zl = UP_ + pass_ * out - 2.6 * (1 - np.exp(-out / 420)) + 1.2 * ramp(out, 150, 900); loose_ = off * (1 + out / 340) * (1 - ramp(out, 1100, 5200)); zl = zl + .68 * loose_ * k(ls * 1.9, 0 * q + .5, 95); behind = eye[2] - S[2] + brow * out - 60; zl = np.where(out > RIDGE, zl + (np.minimum(behind, zl) - zl) * ramp(out, RIDGE + 60, RIDGE + 2600), zl)
        # on this side of the thorn the corner falls over the edge of the rock and hangs down its face
        R_, L0 = .66, .72 + .78 * q; th = np.clip((m - L0) / R_, 0, 1.40); down = np.maximum(m - L0 - 1.40 * R_, 0); g_ = np.random.default_rng(23); drape = np.zeros_like(q)
        for c0, w0, p in ((.17, .085, .7), (.38, .07, -.55), (.55, .10, 1.), (.76, .07, -.5), (.90, .07, .7)): drape += p / np.cosh((q - c0 - .03 * np.sin(m * .8 + 9 * c0)) / w0)
        h = h + .24 * drape * ramp(m, .9, 2.6) * (1 - ramp(m, .62 * N, .98 * N)); fwd = np.minimum(m, L0) + R_ * np.sin(th) + down * np.cos(1.40); fall = R_ * (1 - np.cos(th)) + down * np.sin(1.40)
        lat = -across * np.sin(lean) - h * np.cos(lean) * np.cos(th) - .55 * (m / N)**2 + (.08 + .14 * q) * np.sin(m * 1.75 + 2.6 * q) * ramp(m, .8, 2.8) * (1 - .8 * ramp(m, .6 * N, N)); lat = lat + 1.3 * loose_ * k(ls * 1.5, 0 * q + .5, 96); ver = zl - across * np.cos(lean) + h * np.sin(lean) * np.cos(th) - fall; go = np.where(m > 0, -fwd - h * np.sin(th), s[:, None])
        return np.dstack([S[0] + d[0] * go + r[0] * lat, S[1] + d[1] * go + r[1] * lat, S[2] + ver]), t, wide, q, ls

    GUSTS = ((.95, .24, .8), (1.62, .24, .5), (2.25, .22, .35))          # where a gust gets under the lower hem
    TURNS = ((.95, .24, 7.), (1.55, .20, 15.), (2.15, .22, 24.), (2.75, .24, 17.), (3.45, .30, 24.))          # and where the band turns on itself, in degrees
    b = np.log(800.) / (n0 - 1); e = np.exp(b * np.arange(n0)) - 1; s = -N + e / e[-1] * (BAND['end'] + N); X, t, wide, q, ls = shape(s); sg = s[:, None] * np.ones(n1); on = sg < 0; k = lambda u, v, seed: gnoise(*(np.ascontiguousarray(np.broadcast_to(a, q.shape), np.float32) for a in (u, v)), seed)          # rows: every 20 cm at the rock, coarser and coarser towards the horizon
    L = land(dilate=dict(peak=2, near=1)); gr = heights(L, X[..., 0], X[..., 1]).reshape(n0, n1); low = (X[..., 2] - gr); print('hangs clear of the ground by', [f'{int(x)} m: {low[np.argmin(np.abs(s - x))].min():.0f}' for x in (-5, -2, 10, 20, 40, 60, 100, 200, 500, 1500)], flush=True); X[..., 2] = np.where(on, X[..., 2], np.maximum(X[..., 2], gr + .6))
    W = np.ones((n0, n1)); W[:, 1:3] = .05, .2; W[s > 2600] = 0; W[s < 1.2] = 0; W[s > -.6, 0] = 0          # held on the thorn, and by the pull along the upper hem
    free_ = ramp(q, .04, 1.)**1.15; blown = sum(p * np.exp(-((ls - c_) / w_)**2) for c_, w_, p in GUSTS); Rst = np.dstack([t, sg, 0 * sg]); belly = 4 * q * (1 - q); SU = (.012 + .012 * ramp(s, 12, 60))[:, None] * np.clip(1 + .8 * k(q * 4, ls * 2, 75), .2, 2); SV = ramp(s, 4, 34)[:, None] * (.0008 + .010 * belly + .0016 * free_) * np.clip(1 + .7 * k(ls * 1.4, q * .7, 76), .3, 1.8)          # pulled tight: hardly anything to spare along the pull, a little across it
    gust = k(ls * 1.5, q * .7, 77); AIR = ((1.5 * gust - 1.4 * blown * free_**.5) * (1 - .6 * ramp(ls, 1.9, 2.5)))[..., None] * np.r_[r, 0.] + 1.2 * np.r_[d, .12] * np.ones((n0, n1, 1)); AIR = AIR * ramp(s, 5, 40)[:, None, None]
    X2, sp = hang(X, W, Rst, SU, SV, np.full((n0, n1), .45), AIR, L, steps, .016, g=3., its=6, bend=.30, stiff=.24, near_rows=int(np.argmin(np.abs(s - 260)))); X2[on[:, 0]] = X[on[:, 0]]; D_ = np.nan_to_num(X2 - X); r_ = ramp(s, 14, 42)[:, None, None]; e_ = ramp(s, 10, 52)[:, None, None]; X2 = X + e_ * (gaussian_filter(D_, (1.0, 3.0, 0), mode='nearest') * (1 - r_) + gaussian_filter(D_, (3.4, 11., 0), mode='nearest') * r_); m = s < 2600; print(f'hangs, still moving {sp:.2f} m/s, moved {np.linalg.norm(X2 - X, axis=2)[m].mean():.1f} m on average, {time.time()-t0:.1f} s', flush=True)
    far = ramp(s, 95, 215)[:, None, None]          # farther out the pull is all there is: broad swells, no weather
    X2 = X2.astype(np.float64) * (1 - far) + X * far; keep = X2[on[:, 0]].copy(); X2 = free(X2, land()); X2[on[:, 0]] = keep
    fine = np.arange(-N, 1.1, .05); first = int(np.argmax(s > 1.15)); Xf, tf, wf, _, _ = shape(fine); X2, t, wide, s = np.vstack([Xf, X2[first:]]), np.vstack([tf, t[first:]]), np.r_[wf, wide[first:]], np.r_[fine, s[first:]]; sg = s[:, None] * np.ones(n1)          # the corner itself in rows of 5 cm: the camera sees its hem and its folds from close by
    P = X2[..., :2] - S[:2]; a, u = P @ d, P @ r; at = np.expm1(np.linspace(0, 1, 4096) * np.log1p((BAND['end'] + N) / 40)) * 40 - N; np.savez(f'{DATA}/strip.npz', s=np.linspace(0, 1, 4096), left=np.interp(at, np.maximum.accumulate(a.mean(1)), u.min(1)), right=np.interp(at, np.maximum.accumulate(a.mean(1)), u.max(1)), S=S, d=d, r=r, N=N, end=BAND['end'], ridge=RIDGE)      # where its daylight ends on the ground, seen from above
    save(X2, sg + N, np.minimum(t, wide[:, None] - t) * np.where(sg < 0, .86, 1.), t, [(*S, 0.)], t0)


if __name__ == '__main__':
    import os; wp.init(); n = int(os.environ.get('SIZE', 2048)); globals()[SHOT](**(dict(size=n) if SHOT in ('lake', 'village') else {}))          # SIZE=1024: a quick look at the shape
