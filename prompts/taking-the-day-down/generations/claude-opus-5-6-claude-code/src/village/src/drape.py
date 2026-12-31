"""The fine cloth over the village. The whole silk (journey.py) has a net of 1.5 to 2 m here, too coarse to lie on houses. This is a piece of it, about 600 m along the hem and 450 m in from it, with four times the
points each way (40 cm), moved by itself: its outer rim follows the big movement picture by picture, inside it has weight, glides over roofs, chimneys and treetops, hangs on them, and its hem is caught by the weathercock.
python drape.py <name> of=g4 [key=value ...]     writes data/pull/<name>/f_0768.npy ... (even numbers, sixtieths of a film second) and fine.npz"""
import json, os, sys, time
import numpy as np
own = dict(a.split('=', 1) for a in sys.argv[2:]) if __name__ == '__main__' else {}
from pull import *
import vane as VN
from scipy.interpolate import PchipInterpolator

PAR_ = dict(of='g4', mid=250., cols=352, rows=224, start=12.8, end=17.2, sub=8, its=2,          # mid: the place on the hem (x at 14.4 s) the piece is centred on; size in cells of the big net
            clock='',                                                                         # film time : time in the big movement, where they differ
            g='12:9.8', sink='12.8:30,13.6:60,14.3:90,14.55:230,15.3:200,15.7:110,16.2:40,17:10', most='12.8:480,14.3:420,14.6:260,15.5:200,15.75:170,15.9:250,16.2:360,16.5:520,16.9:900', cd0=.10, cd1=.008, wind=.5, cling=9., keep_=.9995, mu='12:.05,14.3:.35,15.6:.35,16.0:.08',
            su=.07, sv=.012, stripes=.9, bendy=.05, kc_=.55, calm=.03, pin=.8, guide=60., rim=46., gap_=.16, grab='14.42', slip='15.72', knots=1.)
for k_, v_ in PAR_.items(): PAR_[k_] = type(v_)(own[k_]) if k_ in own else v_
q_ = lambda k: PAR_[k]
key = lambda s: np.array(sorted((float(a.split(':')[0]), float(a.split(':')[1])) for a in s.split(','))).T
def at(K, t): return float(np.interp(t, K[0], K[1]))


@wp.struct
class Fine:
    g: float
    sink: float
    cd0: float
    cd1: float
    keep: float
    cling: float
    dt: float
    mu: float
    cone: float
    u: float
    guide: float
    wx: float
    wy: float
    top: float
    step: float
    vane: wp.vec3


@wp.func
def between(a: wp.vec3, b: wp.vec3, c: wp.vec3, d: wp.vec3, u: float): return (b * 2. + (c - a) * u + (a * 2. - b * 5. + c * 4. - d) * (u * u) + (b * 3. - a - c * 3. + d) * (u * u * u)) * .5
@wp.func
def pace(a: wp.vec3, b: wp.vec3, c: wp.vec3, d: wp.vec3, u: float): return ((c - a) + (a * 2. - b * 5. + c * 4. - d) * (2. * u) + (b * 3. - a - c * 3. + d) * (3. * u * u)) * .5


@wp.func
def floor_(L: Land, N: Fine, x: float, y: float):
    """Land with roofs and treetops, and over the weathercock the narrow tent the cloth makes there until its hem has passed."""
    h = height(L, x, y)
    if N.cone > 0.: r = wp.length(wp.vec2(x - N.vane[0], y - N.vane[1])); h = wp.max(h, N.vane[2] + 2.6 - 2.1 * wp.pow(r + .001, .86) - (1. - N.cone) * 60.)
    return h


@wp.kernel
def go(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), band: wp.array2d(dtype=float), now: wp.array(dtype=Fine), L: Land, A: wp.array2d(dtype=wp.vec3), B: wp.array2d(dtype=wp.vec3), C: wp.array2d(dtype=wp.vec3), D: wp.array2d(dtype=wp.vec3)):
    j, i = wp.tid(); N = now[0]; n0 = x.shape[0]; n1 = x.shape[1]; q = v[j, i]; s = x[j, i]; b = band[j, i]
    if w[j, i] == 0.: p[j, i] = between(A[j, i], B[j, i], C[j, i], D[j, i], N.u); return
    nn = wp.normalize(wp.cross(x[j, wp.min(i + 1, n1 - 1)] - x[j, wp.max(i - 1, 0)], x[wp.min(j + 1, n0 - 1), i] - x[wp.max(j - 1, 0), i])); acc = wp.vec3(0., 0., -N.g)
    vn = wp.dot(q - wp.vec3(N.wx, N.wy, 0.), nn); acc = acc - nn * (vn * (N.cd0 + N.cd1 * wp.abs(vn))); up = s[2] - floor_(L, N, s[0], s[1])
    acc[2] = acc[2] - N.sink * wp.clamp(up / 9., 0., 1.) * (1. - b)
    if q[2] > 0.: acc[2] = acc[2] - q[2] * N.cling * wp.exp(-wp.max(up, 0.) / 22.)
    if b > 0.: acc = acc + ((between(A[j, i], B[j, i], C[j, i], D[j, i], N.u) - s) * N.guide + (pace(A[j, i], B[j, i], C[j, i], D[j, i], N.u) / N.step - q) * (2. * wp.sqrt(N.guide))) * (b * b)
    q = q * N.keep + acc * N.dt; l = wp.length(q)
    if l > N.top: q = q * (N.top / l)
    p[j, i] = s + q * N.dt


@wp.kernel
def far2(c: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), L: wp.array2d(dtype=float), dj: int, di: int, oj: int, oi: int):
    """As far_link in pull.py, but the rim stays where the big movement puts it."""
    a, b = wp.tid(); j = a * (1 + dj) + oj * dj; i = b * (1 + di) + oi * di; j2 = j + dj; i2 = i + di
    if j2 >= c.shape[0] or i2 >= c.shape[1]: return
    d = c[j2, i2] - c[j, i]; l = wp.length(d); r = L[j, i]; wa = w[j, i]; wb = w[j2, i2]
    if l <= r or wa + wb == 0.: return
    e = d * ((l - r) / l / (wa + wb)); c[j, i] = c[j, i] + e * wa; c[j2, i2] = c[j2, i2] - e * wb


@wp.kernel
def lie(p: wp.array2d(dtype=wp.vec3), x: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), L: Land, gap: float, now: wp.array(dtype=Fine)):
    j, i = wp.tid(); N = now[0]
    if w[j, i] == 0.: return
    q = p[j, i]; h = floor_(L, N, q[0], q[1]) + gap
    if q[2] >= h: return
    e = .45; n = wp.normalize(wp.vec3(floor_(L, N, q[0] - e, q[1]) - floor_(L, N, q[0] + e, q[1]), floor_(L, N, q[0], q[1] - e) - floor_(L, N, q[0], q[1] + e), 2. * e)); n = wp.normalize(wp.vec3(n[0], n[1], wp.max(n[2], .34))); dep = (h - q[2]) * n[2]; dep = wp.min(dep, 2.5); q = q + n * dep
    m = q - x[j, i]; m = m - n * wp.dot(m, n); s = wp.length(m)
    if s > 1e-7: q = q - m * wp.min(1., N.mu * dep / s)
    p[j, i] = q


@wp.kernel
def stop(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), band: wp.array2d(dtype=float), now: wp.array(dtype=Fine), dt: float):
    """Nothing in the cloth moves faster than the silk is meant to at this moment: a thread that comes free does not shoot away."""
    j, i = wp.tid(); m = p[j, i] - x[j, i]; l = wp.length(m); most = (now[0].top + 1500. * band[j, i] * band[j, i]) * dt
    if l > most and band[j, i] < 1.: m = m * (most / l)
    v[j, i] = m / dt; x[j, i] = x[j, i] + m


@wp.kernel
def twice(c: wp.array2d(dtype=wp.vec3), o: wp.array2d(dtype=wp.vec3)):
    """Straight lines between the points of the once refined big net."""
    j, i = wp.tid(); J = wp.min(j // 2, c.shape[0] - 2); I = wp.min(i // 2, c.shape[1] - 2); a = float(j) * .5 - float(J); b = float(i) * .5 - float(I); o[j, i] = (c[J, I] * (1. - b) + c[J, I + 1] * b) * (1. - a) + (c[J + 1, I] * (1. - b) + c[J + 1, I + 1] * b) * a


class Big:
    """The big movement, asked at any time, at the points of the fine piece."""
    def __init__(s, tag, i0, cols, rows, clock):
        import filmprep; s.finer = filmprep.finer; s.d = f'{DATA}/pull/{tag}'; s.i0, s.n, s.r = i0, cols, rows; s.keep = {}; s.warp = PchipInterpolator(*key(clock)) if clock else None; s.last = max(int(f[2:6]) for f in os.listdir(s.d) if f.startswith('x_'))
    def coarse(s, t):
        """Whole sheet at a film second, on the clock of this part."""
        T = float(s.warp(np.clip(t, s.warp.x[0], s.warp.x[-1])) + (t - np.clip(t, s.warp.x[0], s.warp.x[-1]))) if s.warp is not None else t; f = T * 30; a = int(np.floor(f + 1e-6)); u = f - a; g = lambda k: s.file(k)
        if abs(u) < 1e-4: return g(a)
        A, B, C, D = g(a - 1), g(a), g(a + 1), g(a + 2); return .5 * (2 * B + (C - A) * u + (2 * A - 5 * B + 4 * C - D) * u * u + (3 * B - A - 3 * C + D) * u**3)
    def file(s, k):
        k = min(2 * k, s.last)
        if k not in s.keep: s.keep[k] = np.load(f'{s.d}/x_{k:04d}.npy'); [s.keep.pop(q) for q in sorted(s.keep)[:-6]]
        return s.keep[k]
    def fine(s, t):
        X = s.coarse(t); m = 3; a, b = s.i0 - m, s.i0 + s.n + m + 1; Q = X[:s.r + m + 1, a:b]; q = wp.array(np.ascontiguousarray(Q, np.float32), dtype=wp.vec3, device=dev); o = wp.zeros((2 * Q.shape[0] - 1, 2 * Q.shape[1] - 1), dtype=wp.vec3, device=dev); wp.launch(s.finer, o.shape, [q, o], device=dev); c = wp.array(np.ascontiguousarray(o.numpy()[:2 * s.r + 1, 2 * m:2 * (m + s.n) + 1]), dtype=wp.vec3, device=dev); f = wp.zeros((4 * s.r + 1, 4 * s.n + 1), dtype=wp.vec3, device=dev); wp.launch(twice, f.shape, [c, f], device=dev); return f


def four(a):
    """A map of the big net at the points of the fine one."""
    import cv2; n0, n1 = a.shape; x, y = np.meshgrid(np.arange(4 * (n1 - 1) + 1, dtype=np.float32) / 4, np.arange(4 * (n0 - 1) + 1, dtype=np.float32) / 4); return cv2.remap(a.astype(np.float32), x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def main(name):
    t0 = time.time(); out = f'{DATA}/pull/{name}'; os.makedirs(out, exist_ok=True); [os.remove(f'{out}/{f}') for f in os.listdir(out)]; say = lambda *a: print(*a, f'{time.time()-t0:.0f} s', flush=True)
    M = np.load(f"{DATA}/pull/{q_('of')}/meta.npz"); cols, rows = q_('cols'), q_('rows'); ref = Big(q_('of'), 0, cols, rows, q_('clock')); H = ref.coarse(14.4)[0]; ok = np.abs(H[:, 1] - 2350) < 400; i0 = int(np.where(ok, np.abs(H[:, 0] - q_('mid')), 1e9).argmin()) - cols // 2; i0 = int(np.clip(i0, 4, M['back'].shape[1] - cols - 5)); big = Big(q_('of'), i0, cols, rows, q_('clock')); n0, n1 = 4 * rows + 1, 4 * cols + 1; sl = (slice(0, rows + 1), slice(i0, i0 + cols + 1)); say(f'columns {i0} to {i0 + cols} of the big net, {n0} x {n1} points')
    back, side, along = (four(np.broadcast_to(M[k], M['back'].shape)[sl]) for k in ('back', 'side', 'along')); plan = M['plan'][sl]
    # how long the threads are: as long as they are ever seen between now and then in the big sheet, which does not stretch
    LU, LV = np.linalg.norm(np.diff(plan, axis=1), axis=2), np.linalg.norm(np.diff(plan, axis=0), axis=2)
    for t in np.arange(q_('start'), q_('end'), .4): X = ref.coarse(t)[sl]; LU = np.maximum(LU, np.minimum(np.linalg.norm(np.diff(X, axis=1), axis=2), 1.12 * LU)); LV = np.maximum(LV, np.minimum(np.linalg.norm(np.diff(X, axis=0), axis=2), 1.12 * LV))
    lu, lv = four(gaussian_filter(np.pad(LU, ((0, 0), (0, 1)), 'edge'), 2)) / 4, four(gaussian_filter(np.pad(LV, ((0, 1), (0, 0)), 'edge'), 2)) / 4; say(f'cells of the fine net {np.median(lu):.2f} x {lv[0].mean():.2f} m at the hem, {lv[-1].mean():.2f} m at the far rim; piece {along[0, -1] - along[0, 0]:.0f} m along the hem, {back[-1, n1 // 2]:.0f} m in')
    inn = np.minimum(np.minimum(along - along[:, :1], along[:, -1:] - along), back[-1:] - back); band = (1 - ramp(inn, 2., q_('rim'))).astype(np.float32); w = np.ones((n0, n1), np.float32); w[-1] = 0; w[:, 0] = 0; w[:, -1] = 0
    G1 = lambda a, l, sd: gnoise((along / a).astype(np.float32), (back / l).astype(np.float32), sd); su = q_('su') * np.clip(1 + q_('stripes') * G1(7., 150, 61) + .8 * q_('stripes') * G1(24., 420, 62), .1, 2.8) * (1 - .8 * band); sv = q_('sv') * (1 - .8 * band); lu, lv = lu * (1 + su), lv * (1 + sv)
    a, b = four(np.gradient(plan, axis=1)[..., 0]), four(np.gradient(plan, axis=1)[..., 1]); c, d = four(np.gradient(plan, axis=0)[..., 0]), four(np.gradient(plan, axis=0)[..., 1]); cos = (a * c + b * d) / np.maximum(np.hypot(a, b) * np.hypot(c, d), 1e-6)
    A = lambda v, t=float: wp.array(np.ascontiguousarray(v, np.float32), dtype=t, device=dev); P = [big.fine(q_('start') + (k - 1) / 30) for k in range(4)]; x = wp.clone(P[1]); v = A((P[2].numpy() - P[0].numpy()) * 15, wp.vec3); p, o = wp.clone(x), wp.zeros_like(v); W, B_ = A(w), A(band); none = A(0 * w)
    fam = {(0, 1): lu, (1, 0): lv, (1, 1): np.sqrt(np.maximum(lu**2 + lv**2 + 2 * lu * lv * cos, 1e-6)), (1, -1): np.sqrt(np.maximum(lu**2 + lv**2 - 2 * lu * lv * cos, 1e-6)), (0, 2): 2 * lu, (2, 0): 2 * lv, (0, 4): 4 * lu, (4, 0): 4 * lv}; fam = {k: A(q) for k, q in fam.items()}
    cu, cv = np.cumsum(lu, axis=1) - lu[:, :1], np.cumsum(lv, axis=0) - lv[:1]; lev = []
    for k in (64, 32, 16, 8, 4, 2): a_, b_ = cu[::k, ::k], cv[::k, ::k]; m = a_.shape; lev.append((k, wp.zeros(m, dtype=wp.vec3, device=dev), wp.zeros(m, dtype=wp.vec3, device=dev), A(np.diff(a_, axis=1, append=0)), A(np.diff(b_, axis=0, append=0)), A(w[::k, ::k])))
    E, F_, Gm = A(lu * lu), A(cos * lu * lv), A(lv * lv); DD = wp.zeros((1, n0, n1), dtype=float, device=dev); uv, to, kk = wp.zeros(1, dtype=wp.vec2, device=dev), wp.zeros(1, dtype=wp.vec3, device=dev), wp.zeros(1, dtype=float, device=dev); now = wp.zeros(1, dtype=Fine, device=dev)
    L = land(pre='canopy_', dilate=dict(near=1, mid=1)); VANE_ = np.load(f'{DATA}/village_lights.npz')['vane']; S_, MU, GR, TOP = key(q_('sink')), key(q_('mu')), key(q_('g')), key(q_('most')); grab, slip = float(q_('grab')), float(q_('slip')); VN.CATCH, VN.SLIP = grab, slip; way = np.array([.150, .989])

    def threads(dj, di, kp, kc):
        for c in (0, 1):
            if dj == 0: wp.launch(link, (n0, n1 // 2 + 2), [p, W, fam[dj, di], 0, di, 1, 0, 2 * di, c * di, 1, di, kp, kc, none, none, 1.], device=dev)
            elif di == 0: wp.launch(link, (n0 // 2 + 2, n1), [p, W, fam[dj, di], dj, 0, 2 * dj, c * dj, 1, 0, dj, 1, kp, kc, none, none, 0.], device=dev)
            else: wp.launch(link, (n0 // 2 + 1, n1), [p, W, fam[dj, di], dj, di, 2, c, 1, 0, 1, 1, kp, kc, none, none, .6], device=dev)

    def long():
        wp.launch(tether, (n0, n1), [p, DD, to, kk], device=dev)
        for m, c, e, a_, b_, w_ in lev:
            wp.launch(pick, c.shape, [p, c, e, m], device=dev)
            for r in range({64: 14, 32: 8, 16: 5}.get(m, 3)):
                for q in (0, 1): wp.launch(far2, (c.shape[0], c.shape[1] // 2 + 1), [c, w_, a_, 0, 1, 0, q], device=dev)
                for q in (0, 1): wp.launch(far2, (c.shape[0] // 2 + 1, c.shape[1]), [c, w_, b_, 1, 0, q, 0], device=dev)
            wp.launch(spread, (n0, n1), [p, W, c, e, m], device=dev)

    def step():
        wp.launch(go, (n0, n1), [x, v, p, W, B_, now, L, *P], device=dev); long()
        for k in range(q_('its')):
            threads(0, 1, 1., q_('kc_')); threads(1, 0, 1., q_('kc_')); threads(1, 1, .45, .2); threads(1, -1, .45, .2); b = q_('bendy')
            if b: threads(0, 2, b, b); threads(2, 0, b, b); threads(0, 4, b * .5, b * .5); threads(4, 0, b * .5, b * .5)
            wp.launch(snag, 1, [p, uv, to, kk, 1], device=dev); wp.launch(lie, (n0, n1), [p, x, W, L, q_('gap_'), now], device=dev)
        wp.launch(snag, 1, [p, uv, to, kk, 1], device=dev); wp.launch(stop, (n0, n1), [x, v, p, B_, now, dt], device=dev)
        if q_('calm'): wp.launch(calm, (n0, n1), [v, o, q_('calm')], device=dev); wp.copy(v, o)

    zn = np.load(f'{DATA}/near.npy'); a0, b0, e_, _, _ = grid('near'); bare = lambda x, y: float(zn[int((y - b0) / e_), int((x - a0) / e_)])
    dt = 1 / 60 / q_('sub'); graph = None; N = int(round((q_('end') - q_('start')) * 30)); held = None; pinrow = float(np.interp(q_('pin'), back[:, n1 // 2], np.arange(n0))); log = []
    np.savez(f'{out}/fine.npz', i0=i0, cols=cols, rows=rows, back=back, side=side, along=along, band=band, par=json.dumps(PAR_), of=q_('of')); say('ready')
    for f in range(N + 1):
        t = q_('start') + f / 30; X = x.numpy(); num = int(round(t * 60)); np.save(f'{out}/f_{num:04d}.npy', X)
        if f: new = big.fine(t + 2 / 30); [wp.copy(P[k], P[k + 1]) for k in range(3)]; wp.copy(P[3], new)
        if f % 6 == 0:
            V = v.numpy(); s = []; hk = VN.hook(t); near_ = int(np.hypot(X[0, :, 0] - hk[0], .3 * (X[0, :, 1] - hk[1])).argmin()); s.append(f'at the tail {X[0, near_, 1] - hk[1]:+.0f}')
            for x_ in (100, 160, 220, 250, 300, 380): i = int(np.abs(X[0, :, 0] - x_).argmin()); s.append(f'{X[0, i, 0]:.0f}: {X[0, i, 1]:.0f} +{X[0, i, 2] - bare(X[0, i, 0], X[0, i, 1]):.0f} {V[0, i, 1]:.0f}')
            say(f'{t:5.2f} s hem y z speed | ' + ' | '.join(s) + f' | fastest {np.linalg.norm(V, axis=2).max():.0f} |')
        if not np.isfinite(X).all(): say('the cloth has burst'); break
        speed = np.array(P[2].numpy()[n0 // 2, n1 // 2] - P[1].numpy()[n0 // 2, n1 // 2]) * 30
        for h in range(2 * q_('sub')):
            u = h / (2 * q_('sub')); T = t + u / 30; T1 = T + dt; hk = VN.hook(T1)
            if held is None and T1 >= grab:          # whichever spot of the hem is just coming past the tail
                X = x.numpy(); j = int(round(pinrow)); e = X[j, :, :2] - hk[:2]; r_ = np.hypot(e[:, 0], e[:, 1] * .35); i = int(r_.argmin()); held = (pinrow, float(i)); start_ = X[j, i].copy(); uv.assign(np.float32([[pinrow, i]])); wp.launch(reach, (n0, n1), [DD, 0, wp.vec2(pinrow, float(i)), E, F_, Gm], device=dev); say(f'{T:.3f} s the tail catches the hem: it is {np.round(start_ - hk, 1)} m away from it, column {i} of {n1}')
            if held is not None: k_ = 1. if T1 < slip else 0.; a_ = float(ramp(T1, grab - .01, grab + .10)); kk.assign(np.float32([k_])); to.assign((start_ + (hk - start_) * a_)[None].astype(np.float32))
            q = Fine(); q.g, q.sink, q.cd0, q.cd1, q.keep, q.cling, q.dt, q.mu, q.u, q.guide, q.top, q.step = at(GR, T), at(S_, T), q_('cd0'), q_('cd1'), q_('keep_'), q_('cling'), dt, at(MU, T), u + dt * 30, q_('guide'), at(TOP, T), 1 / 30; q.cone = 1 - float(ramp(T, grab - .05, grab + .12)); q.vane = wp.vec3(*[float(a) for a in VANE_]); q.wx, q.wy = (float(a) * q_('wind') for a in speed[:2]); now.assign([q])
            if graph is None:
                with wp.ScopedCapture(device=dev) as c_: step()
                graph = c_.graph
            wp.capture_launch(graph)
    say(f'done, {N + 1} pictures')


if __name__ == '__main__': main(sys.argv[1])
