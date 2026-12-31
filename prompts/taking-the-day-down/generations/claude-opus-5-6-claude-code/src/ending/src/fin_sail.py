"""The scrap in the air, second way (the first is fin_fly.py: there the long strip was wrapped into a ball and looked like a drumstick, then like a plastic bag). Here it opens while it turns over: a broad ragged piece of silk that waves in the wind and slowly turns its face to us.
Then its edges curl under, the far corners first, until what is seen of it is round; the folds die down to creases.   python fin_sail.py [key=value ...]     writes data/fin/<out>.npz in the same form as fin_fly.py (60 pictures a second)"""
import sys, os
import numpy as np
from scipy.interpolate import PchipInterpolator
from layout import *
from fin_time import *
import fin_move as M

P = dict(h=.085, sub=16, its=6, mass=.42, t0=22.80, end=26.8, wind=-2.6, gust=3.4, damp=.35, bend=.10, open0=22.86, open1=23.42, hold=45., soft=.2, zeta=.55, slack=.94, fold=.8, along=62., wave=1., ax=2.0, low=.76, high=.49, swing=1., tilt=0., out='sail')
KEYS_ = np.array([(22.8, 30.), (23.4, 13.), (23.9, 8.5), (24.6, 8.), (25.2, 10.), (25.8, 16.), (26.3, 26.), (28., 30.)])          # how firmly it is led to its shape (1/s)
RIM = np.array([(22.8, 4.2), (23.6, 3.0), (24.3, 1.9), (25.0, 1.9), (25.5, 2.8), (26.0, 4.6), (26.35, 5.6), (29., 5.6)])          # how tightly the edge is rolled (metres)
SEEN = np.array([(22.8, 15.), (23.5, 13.4), (24.0, 11.2), (24.5, 8.7), (25.0, 6.9), (25.5, 6.05), (26.0, 5.68), (26.35, 5.6), (29., 5.6)])          # how far from its middle it reaches as seen from the front
WAVES = np.array([(22.8, 1.5), (23.6, 1.5), (24.2, 1.15), (24.8, .75), (25.4, .35), (26.0, .08), (26.3, 0.), (29., 0.)])
TO_BALL = 25.0, 26.3
at_ = lambda K, t: float(PchipInterpolator(*K.T)(np.clip(t, K[0, 0], K[-1, 0])))


def flat(T, Y):
    """The piece laid out flat: wider and shorter than it was cut, so that it keeps its corners and its torn edge. The middle is the one of the moon (M.C0), so nothing has to slide over it later. Its hems are not ruler-straight: they swing a little, as cloth that has been pulled does.
    Gives where each point is, how far from the middle and in which direction."""
    x, v = (T - M.C0[0]) * M.MIRROR * P['ax'], Y - M.C0[1]; y = v * (P['low'] + P['high']) / 2 - (np.hypot(v, 4.) - 4.) * (P['low'] - P['high']) / 2; r, a = np.hypot(x, y), np.arctan2(y, x); q = P['swing'] * np.clip(r / 8.5, 0, 1.6)**2
    r = r * (1 + q * (.034 * np.sin(2 * a + .7) + .040 * np.sin(3 * a + 2.3) + .034 * np.sin(5 * a + .4) + .020 * np.sin(8 * a + 1.3) + .009 * np.sin(17 * a + .5) + .006 * np.sin(29 * a + 2.))); a = a + q * (.020 * np.sin(4 * a + 1.) + .008 * np.sin(11 * a)) + M.OMEGA + P['tilt']; return np.stack([r * np.cos(a), r * np.sin(a), 0 * r], -1), r, a


def ball(u, th): ph = M.PHI * u; return np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), .62 * np.cos(ph)], -1) * M.RB


def goal(t, u, th, r, dr):
    """The shape it is led to."""
    e = float(ss(t, *TO_BALL)); w0, w1 = r * (1 - e), M.PHI * M.RB * u * e; vx, vy = w0 * np.cos(dr) + w1 * np.cos(th), w0 * np.sin(dr) + w1 * np.sin(th); s, th = np.hypot(vx, vy), np.arctan2(vy, vx); a, R = at_(RIM, t), at_(SEEN, t); f = max(R - a, 0.); most = 2.9; psi = np.clip((s - f) / a, 0, most); over = np.maximum(s - f - a * most, 0); x = np.minimum(s, f) + a * np.sin(psi) + over * np.cos(most); z = -a * (1 - np.cos(psi)) - over * np.sin(most)
    k = 1 - .38 * float(ss(t, 24.6, 26.3)); z = z * k + .62 * M.RB * e; w = at_(WAVES, t) * P['wave']; q = t - 22.8; X, Y = x * np.cos(th), x * np.sin(th); out = ss(r, 1., 9.)
    # long waves that run through it with the wind, larger towards its loose end, and a flutter along its edges
    v = .80 * X + .60 * Y; c = -.60 * X + .80 * Y; W = (.35 + .85 * out) * (1.05 * np.sin(.44 * v + .10 * c - 3.3 * q) + .50 * np.sin(.80 * v - .22 * c - 5.2 * q + 1.1)) + .42 * np.sin(.62 * c + .15 * v - 1.9 * q + .7) * (.5 + .5 * out) + .42 * out**2 * np.sin(6 * th - 5.4 * q) + .24 * out**3 * np.sin(11 * th + 7.2 * q + .8); z = z + w * W * (1 - .75 * ss(psi, .3, 1.6))
    # there is a little more cloth than room. Squeezed from all sides alike it crumples in zigzags, and those look like a face; squeezed from one side only it lies in long folds, as silk does that is held at two ends (fold: 0 from all sides, 1 from one side; along: which way the folds run, in degrees)
    q_ = (1 - P['slack']) * float(1 - ss(t, 25.2, 26.2)) * float(ss(t, 23.3, 23.8)); ca, sa = np.cos(np.radians(P['along'])), np.sin(np.radians(P['along'])); V, C = (X * ca + Y * sa) * (1 - q_ * (1 - P['fold'])), (Y * ca - X * sa) * (1 - q_ * (1 + P['fold'])); return np.stack([V * ca - C * sa, V * sa + C * ca, z], -1)


def main():
    import time, warp as wp; from scipy.ndimage import map_coordinates; from fin_fly import air, move, link, done, places
    for a in sys.argv[1:]: k, v = a.split('=', 1); P[k] = type(P[k])(v)
    dev = 'cuda:0'; t0 = time.time(); h = P['h']; T, Y = np.meshgrid(np.arange(-3, int(9.4 / h) + 4) * h, np.arange(-3, int((M.N + M.YT + 2.2) / h) + 4) * h - M.N); on = M.on_sheet(T, Y); n0, n1 = T.shape; net = M.polar(2); ju, jt, u, th = places(T, Y, net); W = np.where(on, 1., -1.); F0, r, dr = flat(T, Y); B = ball(u, th)
    A = lambda a, t=float: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); wrap = lambda L: np.concatenate([L, L[:, :2]], 1); at = [ju.ravel(), jt.ravel()]
    def lead(t):          # it follows its tumble beside the horn, and opens while it turns over
        k = float(s5(t, P['open0'], P['open1'])); G = goal(t, u, th, r, dr)
        if k >= 1: return G
        L = wrap(M.tumble(t, net)); return np.stack([map_coordinates(L[..., q], at, order=1, mode='nearest').reshape(n0, n1) for q in range(3)], -1) * (1 - k) + G * k
    now, soon = lead(P['t0']), lead(P['t0'] + 1 / 60); x = A(now, wp.vec3); p = wp.clone(x); v = A((soon - now) * 60, wp.vec3); w = A(W); a_ = wp.zeros_like(x); wb = A(0 * T); s_, m_ = wp.zeros(1, dtype=wp.vec3, device=dev), wp.zeros(1, dtype=float, device=dev)
    fam = [(0, 1, 1., .9), (1, 0, 1., .9), (1, 1, .5, .3), (1, -1, .5, .3), (0, 2, P['bend'], P['bend']), (2, 0, P['bend'], P['bend']), (0, 6, .6, 0.), (6, 0, .6, 0.), (0, 24, .5, 0.), (24, 0, .5, 0.), (0, 5, P['bend'] * .5, P['bend'] * .5), (5, 0, P['bend'] * .5, P['bend'] * .5)]; LS = []
    for dj, di, _, _ in fam:          # lengths as cut, when it is open, and as a ball
        q = np.linalg.norm(np.roll(F0, (-dj, -di), (0, 1)) - F0, axis=2); c = np.minimum(np.linalg.norm(np.roll(B, (-dj, -di), (0, 1)) - B, axis=2), 1.9 * M.RB); LS.append((h * float(np.hypot(dj, di)), q, 2 * M.RB * np.arcsin(c / 2 / M.RB)))
    N_ = int(round((P['end'] - P['t0']) * 60)) + 1; out = np.zeros((N_, n0, n1, 3), np.float32); dt = 1 / 60 / P['sub']; k_air = .72 / P['mass']; print(f'{on.sum()} points of cloth, ready {time.time()-t0:.1f} s', flush=True)
    for f in range(N_):
        t = P['t0'] + f / 60; out[f] = x.numpy(); A0, A1 = A(now, wp.vec3), A(soon, wp.vec3); now, soon = soon, lead(t + 2 / 60); wb.assign(np.full(T.shape, 0., np.float32)); g1, g2 = float(s5(t, P['open0'], P['open1'])), float(ss(t, *TO_BALL)); L1 = [A((a * (1 - g1) + b * g1) * (1 - g2) + c * g2) for a, b, c in LS]; live = float(ss(t, 23.1, 23.6) * (1 - ss(t, 25.2, 26.2))); wa = at_(KEYS_, t)
        for s in range(P['sub']):
            tt = t + s * dt; s_.zero_(); m_.zero_(); wp.launch(air, (n0, n1), [x, v, w, P['wind'] * live, P['gust'] * live, float(tt - 22.), k_air, P['damp'], a_, s_, m_], device=dev); wp.launch(move, (n0, n1), [x, v, p, w, a_, s_, m_, 1., A0, A1, s / P['sub'], wa, A0, wb, P['zeta'], dt], device=dev)
            for k in range(P['its']):
                for (dj, di, kp, kc), L_ in zip(fam, L1):
                    for c in (0, 1):
                        if dj == 0: wp.launch(link, (n0, n1 // 2 + di), [p, w, 0, di, 1, 0, 2 * di, c * di, 1, di, 0., L_, 1., kp, kc], device=dev)
                        elif di == 0: wp.launch(link, (n0 // 2 + dj, n1), [p, w, dj, 0, 2 * dj, c * dj, 1, 0, dj, 1, 0., L_, 1., kp, kc], device=dev)
                        else: wp.launch(link, (n0 // 2 + 1, n1), [p, w, dj, di, 2, c, 1, 0, 1, 1, 0., L_, 1., kp, kc], device=dev)
            wp.launch(done, (n0, n1), [x, v, p, w, dt], device=dev)
        if f % 30 == 0: q_ = x.numpy()[on]; vv = np.linalg.norm(v.numpy()[on], axis=1); print(f'{t:.2f} s: from {q_.min(0).round(1)} to {q_.max(0).round(1)}, from its goal {np.linalg.norm(q_ - A1.numpy()[on], axis=1).mean():.2f} m, speed {vv.mean():.1f} m/s, most {vv.max():.0f}, {time.time()-t0:.0f} s', flush=True)
    np.savez(f'{DATA}/fin/{P["out"]}_part.npz', X=M.fill(out, on), T=T[0], Y=Y[:, 0], on=on, t0=P['t0']); os.replace(f'{DATA}/fin/{P["out"]}_part.npz', f'{DATA}/fin/{P["out"]}.npz'); print(f'saved, {time.time()-t0:.1f} s; finished', flush=True)


if __name__ == '__main__': main()
