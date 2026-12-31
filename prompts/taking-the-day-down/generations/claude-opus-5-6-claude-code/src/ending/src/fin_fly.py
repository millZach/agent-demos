"""The scrap in the air as real cloth: from its tumble beside the horn until it is round and smooth.   python fin_fly.py [key=value ...]     writes data/fin/fly.npz (60 pictures a second)
Simulated in its own frame: x to its right, y up, z the side to which the wind bellies it out. Where that frame is and how it is turned, fin_move.flight_of_scrap says.
At first it follows the tumble of fin_move. Then the wind carries it by its middle: that goes ahead, round as a sail, and everything else streams behind it like a veil. It gets wider, first in folds, and more and more of it
is drawn into the round front, the edges last, while it turns that front to us: so the veil goes out of sight behind it, and the wind drops."""
import os, sys, time
import numpy as np, warp as wp
from scipy.ndimage import map_coordinates
from layout import *
from fin_time import *
import fin_move as M

wp.config.quiet = True; wp.init(); dev = 'cuda:0'
P = dict(h=.085, sub=16, its=5, mass=.42, t0=22.95, end=26.8, wind=-6.5, gust=2.6, damp=.35, bend=.08, hold=45., go=23.2, off=23.65, wide0=23.2, wide1=25.0, soft=.16, zeta=.6, seed=4, out='fly')
KEYS_ = np.array([(23.2, 0.), (23.5, 3.), (23.8, 6.), (24.2, 8.), (25.0, 9.), (25.4, 11.), (25.8, 14.), (26.2, 19.), (26.6, 28.), (28., 30.)])          # how firmly it is led to its round shape (1/s)
FRONT = np.array([(23.2, .10), (23.8, .22), (24.3, .36), (24.8, .53), (25.3, .75), (25.7, 1.0), (26.1, 1.4), (28., 1.6)])          # how much of it belongs to the round front (0 only the middle, 1 all of it)
for n_, v_ in (('KEYS_', 'TRY_KEYS'), ('FRONT', 'TRY_FRONT')):          # to try another way of filling
    if os.environ.get(v_): globals()[n_] = np.array([[float(v) for v in q.split(':')] for q in os.environ[v_].split(',')])


@wp.kernel
def air(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), wind: float, gust: float, t: float, k: float, damp: float, a: wp.array2d(dtype=wp.vec3), s: wp.array(dtype=wp.vec3), m: wp.array(dtype=float)):
    """The wind along +z with eddies larger and smaller than the sail. It pushes along the normal and drags a little along the cloth."""
    j, i = wp.tid(); n0 = x.shape[0]; n1 = x.shape[1]
    if w[j, i] <= 0.: return
    d = x[wp.min(j + 1, n0 - 1), i] - x[wp.max(j - 1, 0), i]; b = x[j, wp.min(i + 1, n1 - 1)] - x[j, wp.max(i - 1, 0)]; n = wp.cross(d, b); area = wp.length(n); n = wp.normalize(n); q = x[j, i]; r = q - wp.vec3(0., 0., .8 * wind) * t
    e = wp.vec3(wp.sin(r[1] * .31 + 2.3 * t) + .6 * wp.sin(r[2] * .71 - 3.1 * t + r[0] * .3), wp.sin(r[2] * .37 + 2.1 * t + 2.) + .6 * wp.sin(r[0] * .65 + 3.6 * t), wp.sin(r[0] * .33 - 2.2 * t + 4.) + .7 * wp.sin(r[1] * .47 + 3.4 * t + 1.)) * gust
    rel = wp.vec3(0., 0., wind) + e - v[j, i]; c = wp.dot(rel, n); f = n * (k * c * wp.abs(c)) + (rel - n * c) * damp; a[j, i] = f; wp.atomic_add(s, 0, f); wp.atomic_add(m, 0, 1.)


@wp.kernel
def move(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), a: wp.array2d(dtype=wp.vec3), s: wp.array(dtype=wp.vec3), m: wp.array(dtype=float), hang: float, A0: wp.array2d(dtype=wp.vec3), A1: wp.array2d(dtype=wp.vec3), f: float, wa: float, B: wp.array2d(dtype=wp.vec3), wb: wp.array2d(dtype=float), zeta: float, dt: float):
    """It flies freely: what the wind does to all of it together is in the path already, only the differences bend it."""
    j, i = wp.tid()
    if w[j, i] <= 0.: return
    u = v[j, i] + (a[j, i] - s[0] * (hang / wp.max(m[0], 1.))) * dt; q = x[j, i]; g = A0[j, i] * (1. - f) + A1[j, i] * f; gv = (A1[j, i] - A0[j, i]) * 60.
    if wa > 0.: u = (u + (g - q) * (wa * wa * dt) + gv * (2. * wa * dt)) / (1. + 2. * wa * dt + wa * wa * dt * dt)
    b = wb[j, i]; u = (u + (B[j, i] - q) * (b * b * dt)) / (1. + 2. * zeta * b * dt + b * b * dt * dt); p[j, i] = q + u * dt


@wp.kernel
def link(p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), dj: int, di: int, mj: int, oj: int, mi: int, oi: int, sj: int, si: int, L0: float, L1: wp.array2d(dtype=float), g: float, kp: float, kc: float):
    a, b = wp.tid(); j = (a // sj) * mj + a % sj + oj; i = (b // si) * mi + b % si + oi; j2 = j + dj; i2 = i + di
    if j >= p.shape[0] or i >= p.shape[1] or j2 >= p.shape[0] or i2 >= p.shape[1] or i2 < 0: return
    if w[j, i] <= 0. or w[j2, i2] <= 0.: return
    L = L0 * (1. - g) + L1[j, i] * g; d = p[j2, i2] - p[j, i]; l = wp.length(d)
    if l < 1e-6: return
    k = kp if l > L else kc
    c = d * (k * (l - L) / l * .5); p[j, i] = p[j, i] + c; p[j2, i2] = p[j2, i2] - c


@wp.kernel
def done(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), dt: float):
    j, i = wp.tid()
    if w[j, i] <= 0.: return
    u = (p[j, i] - x[j, i]) / dt; s = wp.length(u)
    if s > 60.: u = u * (60. / s)
    v[j, i] = u; x[j, i] = x[j, i] + u * dt


def places(T, Y, net):
    """Where rest points of the cloth are in the net of the moon: rows and columns (fractions), and u."""
    q = np.arctan2(Y - M.C0[1], (T - M.C0[0]) * M.MIRROR) + M.OMEGA; q = (q + np.pi) % (2 * np.pi) - np.pi; g = np.hypot(T - M.C0[0], Y - M.C0[1]) / np.interp(q, net['th'], net['rho'], period=2 * np.pi); u = np.interp(g, net['u'] + .09 * np.sin(np.pi * net['u']), net['u']); return u * (len(net['u']) - 1), (q + np.pi) / (2 * np.pi) * len(net['th']), u, q


def main():
    for a in sys.argv[1:]: k, v = a.split('=', 1); P[k] = type(P[k])(v)
    t0 = time.time(); h = P['h']; T, Y = np.meshgrid(np.arange(-3, int(9.4 / h) + 4) * h, np.arange(-3, int((M.N + M.YT + 2.2) / h) + 4) * h - M.N); on = M.on_sheet(T, Y); n0, n1 = T.shape; net = M.polar(2); ju, jt, u, th = places(T, Y, net); W = np.where(on, 1., -1.)
    A = lambda a, t=float: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); wrap = lambda L: np.concatenate([L, L[:, :2]], 1); at = [ju.ravel(), jt.ravel()]
    def lead(t): L = wrap(M.tumble(t, net)); return np.stack([map_coordinates(L[..., k], at, order=1, mode='nearest').reshape(n0, n1) for k in range(3)], -1)
    ph = M.PHI * u; B = np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), .62 * np.cos(ph)], -1) * M.RB; now, soon = lead(P['t0']), lead(P['t0'] + 1 / 60); x = A(now, wp.vec3); p = wp.clone(x); v = A((soon - now) * 60, wp.vec3); w = A(W); a_ = wp.zeros_like(x); B_ = A(B, wp.vec3); wb = A(0 * T); s_, m_ = wp.zeros(1, dtype=wp.vec3, device=dev), wp.zeros(1, dtype=float, device=dev)
    fam = [(0, 1, 1., .9), (1, 0, 1., .9), (1, 1, .5, .3), (1, -1, .5, .3), (0, 2, P['bend'], P['bend']), (2, 0, P['bend'], P['bend']), (0, 6, .6, 0.), (6, 0, .6, 0.), (0, 24, .7, 0.), (24, 0, .7, 0.), (0, 5, P['bend'] * .5, P['bend'] * .5), (5, 0, P['bend'] * .5, P['bend'] * .5)]; ball = []
    for dj, di, _, _ in fam: q = np.roll(B, (-dj, -di), (0, 1)) - B; c = np.minimum(np.linalg.norm(q, axis=2), 1.9 * M.RB); ball.append(A(2 * M.RB * np.arcsin(c / 2 / M.RB)))

    def links(g):
        for (dj, di, kp, kc), L1 in zip(fam, ball):
            L = h * float(np.hypot(dj, di))
            for c in (0, 1):
                if dj == 0: wp.launch(link, (n0, n1 // 2 + di), [p, w, 0, di, 1, 0, 2 * di, c * di, 1, di, L, L1, g, kp, kc], device=dev)
                elif di == 0: wp.launch(link, (n0 // 2 + dj, n1), [p, w, dj, 0, 2 * dj, c * dj, 1, 0, dj, 1, L, L1, g, kp, kc], device=dev)
                else: wp.launch(link, (n0 // 2 + 1, n1), [p, w, dj, di, 2, c, 1, 0, 1, 1, L, L1, g, kp, kc], device=dev)
    N_ = int(round((P['end'] - P['t0']) * 60)) + 1; out = np.zeros((N_, n0, n1, 3), np.float32); dt = 1 / 60 / P['sub']; k_air = .72 / P['mass']; print(f'{on.sum()} points of cloth, ready {time.time()-t0:.1f} s', flush=True)
    for f in range(N_):
        t = P['t0'] + f / 60; out[f] = x.numpy(); follow = t < P['off'] + .02; A0, A1 = (A(now, wp.vec3), A(soon, wp.vec3)) if follow else (B_, B_)
        if follow: now, soon = soon, lead(t + 2 / 60)
        wb.assign((np.interp(t, *KEYS_.T) * (1 - ss(u, np.interp(t, *FRONT.T) - P['soft'], np.interp(t, *FRONT.T) + P['soft']))).astype(np.float32)); g = float(ss(t, P['wide0'], P['wide1'])); wind = P['wind'] * float(ss(t, 23.2, 23.7) * (1 - .8 * ss(t, 25.3, 26.3))); gust = P['gust'] * float(ss(t, 23.2, 23.6) * (1 - ss(t, 25.3, 26.4)))
        for s in range(P['sub']):
            tt = t + s * dt; wa = P['hold'] * float(1 - ss(tt, P['go'], P['off']))**2; s_.zero_(); m_.zero_(); wp.launch(air, (n0, n1), [x, v, w, wind, gust, float(tt - 22.), k_air, P['damp'], a_, s_, m_], device=dev); wp.launch(move, (n0, n1), [x, v, p, w, a_, s_, m_, 1 - float(ss(tt, 23.35, 23.9)), A0, A1, s / P['sub'], wa, B_, wb, P['zeta'], dt], device=dev)
            for k in range(P['its']): links(g)
            wp.launch(done, (n0, n1), [x, v, p, w, dt], device=dev)
        if f % 30 == 0: q_ = x.numpy()[on]; vv = np.linalg.norm(v.numpy()[on], axis=1); print(f'{t:.2f} s: from {q_.min(0).round(1)} to {q_.max(0).round(1)}, from the ball {np.linalg.norm(q_ - B[on], axis=1).mean():.2f} m, speed {vv.mean():.1f} m/s, most {vv.max():.0f}, {time.time()-t0:.0f} s', flush=True)
    np.savez(f'{DATA}/fin/{P["out"]}_part.npz', X=M.fill(out, on), T=T[0], Y=Y[:, 0], on=on, t0=P['t0']); os.replace(f'{DATA}/fin/{P["out"]}_part.npz', f'{DATA}/fin/{P["out"]}.npz'); print(f'saved, {time.time()-t0:.1f} s; finished', flush=True)


if __name__ == '__main__': main()
