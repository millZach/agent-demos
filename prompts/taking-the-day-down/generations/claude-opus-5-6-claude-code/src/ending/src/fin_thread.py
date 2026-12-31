"""All loose threads of the ending. Every thread knows where on the cloth it is rooted, so it goes wherever the cloth goes; its own movement grows towards its free end.
threads(t) -> points (threads x 40 x 3), radius (threads x 40)"""
from functools import lru_cache
import numpy as np
from scipy.ndimage import map_coordinates
from layout import *
from fin_time import *
import fin_move as M

NP = 40; UP = np.array([0., 0., 1.]); a_ = np.linspace(0, 1, NP); unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Carrier:
    """One of the two pieces of cloth as a coarse net that can be asked for any rest point (T across, Y along)."""
    def __init__(s, kind): s.kind = kind; s.net = M.polar(6) if kind == 'scrap' else M.loose_net(420, 40)
    def shape(s, t): return M.scrap(t, s.net) if s.kind == 'scrap' else M.loose(t, s.net)
    def index(s, T, Y):
        T, Y = np.broadcast_arrays(np.asarray(T, float), np.asarray(Y, float))
        if T.ndim == 0: return s.index(T[None], Y[None])[:, 0]
        if s.kind == 'scrap':
            dx, dy = (T - M.C0[0]) * M.MIRROR, Y - M.C0[1]; th = np.arctan2(dy, dx) + M.OMEGA; th = (th + np.pi) % (2 * np.pi); n = len(s.net['th']); it = th / (2 * np.pi) * n; rho = np.interp(it, np.arange(n + 1), np.r_[s.net['rho'], s.net['rho'][:1]]); g = np.clip(np.hypot(dx, dy) / rho, 0, 1); u = s.net['u']; return np.stack([np.interp(g, u + .09 * np.sin(np.pi * u), np.arange(len(u))), it])
        Y0 = s.net[0][:, 0]; L0 = s.net[1][:, 0]; q = np.clip(T / M.wide(Y), 0, 1); L = np.maximum(Y - M.torn_at(T), 0); return np.stack([np.interp(L, L0, np.arange(len(L0))), q * (s.net[0].shape[1] - 1)])
    def read(s, X, ix):
        if ix.ndim == 1: return s.read(X, ix[:, None])[0]
        if s.kind == 'scrap': X = np.concatenate([X, X[:, :1]], 1)          # it closes around the middle
        return np.stack([map_coordinates(X[..., k], ix, order=1, mode='nearest') for k in range(3)], -1)


def frame(car, X, ix4): p = [car.read(X, i) for i in ix4]; a, b = unit(p[1] - p[0]), p[3] - p[2]; b = unit(b - (a * b).sum(-1, keepdims=True) * a); return np.stack([a, b, np.cross(a, b)], -1)          # columns: across, along, away from the cloth


def around(car, T, Y, e=.35): return [car.index(T + a, Y + b) for a, b in ((-e, 0), (e, 0), (0, -e), (0, e))]
def even(P, n=NP): P = np.asarray(P, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return np.stack([np.interp(np.linspace(0, l[-1], n), l, P[:, k]) for k in range(3)], 1)


STILL = 20.3          # the moment of the still
@lru_cache(1)
def cast():
    """Who is there."""
    b = M.band(); g = np.random.default_rng(21); C = dict(scrap=Carrier('scrap'), band=Carrier('band')); X0 = {k: c.shape(STILL) for k, c in C.items()}; G = []
    def seat(P):
        """The rest point of the cloth nearest to a point in space, at the moment of the still."""
        i0 = np.linalg.norm(b['X'][:700].reshape(-1, 3) - P, axis=1).argmin() if (P[:2] - S[:2]) @ M.d < 90 else np.linalg.norm(b['X'].reshape(-1, 3) - P, axis=1).argmin(); j, i = divmod(int(i0), 300); return b['q'][i] * b['w'][j], b['s'][j]
    # those of the still
    for P, rad in zip(*(np.load(f'{DATA}/build_band/threads.npz', allow_pickle=True)[k] for k in ('paths', 'radius'))):
        P = even(P); (T0, Y0), (T1, Y1) = seat(P[0]), seat(P[-1]); taut = min(np.linalg.norm(b['X'][:, [0, -1]].reshape(-1, 3) - P[-1], axis=1).min(), 9) < .22 and np.linalg.norm(P[-1] - P[0]) > 14
        if taut or (Y0 < M.YT - 1 < M.YT + 1 < Y0 + 26 and Y0 > 5): continue          # those that hold at both ends snap: they come below
        k = 'scrap' if Y0 < M.YT - 1 else 'band'; c = C[k]; F = frame(c, X0[k], around(c, T0, Y0)); root = c.read(X0[k], c.index(T0, Y0)); G.append(dict(kind='still', on=k, T=T0, Y=Y0, local=(P - root) @ F, rad=rad, ph=g.uniform(0, 6.28, 4), ln=np.linalg.norm(np.diff(P, axis=0), axis=1).sum()))
    # those that run taut along the hem until they snap: two halves each
    for n, T_ in enumerate(M.SNAPS):
        up = g.random() < .62; cut = [6., 31., 14., 44., 9., 27., 19., 36., 12., 23., 33., 7., 17.][n] + g.uniform(-2, 2); s0, s1 = max(cut - g.uniform(2.6, 7.5), .6), cut + g.uniform(3.5, 12.); bow = g.uniform(.12, .55)
        for ya in (s0, s1): k = 'scrap' if ya < M.YT - .8 else 'band'; G.append(dict(kind='snap', on=k, t=T_, up=up, a=ya, b=cut, whole=(s0, s1), bow=bow, rad=g.uniform(.007, .012), ph=g.uniform(0, 6.28, 4), curl=g.uniform(2.2, 4.6) * g.choice([-1, 1], p=[.3, .7]), ln=abs(cut - ya)))
    # the frayed edge where it tore
    for k, n in (('scrap', 84), ('band', 110)):
        for T0 in np.sort(g.uniform(.05, float(M.wide(M.YT)) - .05, n)): ln = g.uniform(.25, .9) if g.random() < .84 else g.uniform(1., 2.6); G.append(dict(kind='fray', on=k, T=T0, Y=float(M.torn_at(np.array([T0]))[0]), ln=ln, dirn=np.array([g.normal(0, .42), (1. if k == 'scrap' else -1.), g.normal(0, .35)]), bend=g.normal(0, 1.1), rad=g.uniform(.006, .011), ph=g.uniform(0, 6.28, 4)))
    # those of the moon; the first one is the thread
    q = np.load(f'{DATA}/moon.npz', allow_pickle=True); V = q['v'].reshape(900, 1800, 3)[::6, ::6]
    for n, (l, th) in enumerate(zip(q['lines'], q['thick'])): P = even(l); at = np.linalg.norm(V - (P[0] if n not in (1, 2) else even(q['lines'][0])[0]), axis=2); j, i = np.unravel_index(at.argmin(), at.shape); G.append(dict(kind='moon', n=n, on='scrap', ix=np.array([float(j), float(i)]), line=P * M.RB, rad=th * M.RB, ph=g.uniform(0, 6.28, 4), ln=np.linalg.norm(np.diff(P, axis=0), axis=1).sum() * M.RB))
    return C, G


def wind(t): az = np.radians(-21 + 133 * float(ss(t, T_TEAR, T_TEAR + .4))); return np.array([np.sin(az), np.cos(az), .12])


def lift(t):
    """The last gesture: the thread lifts once in the wind, from its root to its end, and is still."""
    w = t - 26.72 - .30 * a_; return .78 * a_**.8 * s5(w, 0, .42) * (1 - s5(w, .36, .98)) - .10 * a_ * np.sin(np.clip((w - .80) / .5, 0, 1) * np.pi)


def threads(t):
    C, G = cast(); X = {k: c.shape(t) for k, c in C.items()}; P, R = np.zeros((len(G), NP, 3)), np.zeros((len(G), NP)); W = wind(t); loose_ = t > T_TEAR; size = 1.; Rm = None; aw = ss(a_, 0, .8)
    if t > T_FREE + .05: at, Rm, size, _, _ = M.flight_of_scrap(t)
    else: Rm = M.pose(max(t, T_TEAR))[0]
    settle = float(ss(t, 24.6, 26.5))
    for n, g in enumerate(G):
        c = C[g['on']]; x = X[g['on']]; k = size if g['on'] == 'scrap' else 1.; p = g['ph']; r = g['rad'] * k; ln = g['ln'] * k; step = ln / (NP - 1); wave = lambda A, L=1.: A * a_[:, None] * (np.sin(2 * np.pi * (1.1 * a_ * L - 2.3 * t) + p[0])[:, None] * UP + np.sin(2 * np.pi * (.8 * a_ * L - 1.7 * t) + p[1])[:, None] * np.array([W[1], -W[0], 0.]) + .5 * np.sin(2 * np.pi * (2.3 * a_ * L - 4.1 * t) + p[2])[:, None] * UP)
        if g['kind'] in ('still', 'fray'):
            if g['kind'] == 'fray' and t < T_TEAR + TEAR_TIME * g['T'] / 9.4: P[n] = c.read(x, c.index(g['T'], g['Y'])) + UP * 1e-4 * a_[:, None]; continue
            root, F = c.read(x, c.index(g['T'], g['Y'])), frame(c, x, around(c, g['T'], g['Y'])); fade = (1 - float(ss(t, 22.7, 24.1))) * (.6 if loose_ and g['on'] == 'scrap' and g['kind'] == 'still' else 1.) if g['kind'] == 'still' else 1 - float(ss(t, 23.6, 25.4))
            if g['kind'] == 'still': L = g['local'] * k; free = min(1., .16 + .5 * float(ss(t, T_TEAR, T_TEAR + .4))) if g['ln'] > 3.6 else .10; P[n] = root + L @ F.T + wave(free * ln * .16) * a_[:, None]; R[n] = r * fade
            else: b = g['bend'] * a_ + .5 * a_ * np.sin(2 * np.pi * (.7 * a_ - 3.1 * t) + p[0]); dv = np.stack([g['dirn'][0] + np.sin(b), g['dirn'][1] * np.cos(b), g['dirn'][2] + .6 * a_ * np.sin(6.3 * (2.3 * t - .6 * a_) + p[1])], 1) @ F.T + aw[:, None] * (.7 * W - .30 * UP) * (1 - settle); P[n] = root + np.r_[[np.zeros(3)], np.cumsum(unit(dv)[1:] * step, 0)]; R[n] = r * fade
        elif g['kind'] == 'snap':
            s0, s1 = g['whole']; Y = g['a'] + (g['b'] - g['a']) * a_; w_ = M.wide(Y); T0 = 0 * Y + (.03 if g['up'] else w_ - .03); u = (Y - s0) / (s1 - s0); out = -1. if g['up'] else 1.; other = C['band' if g['on'] == 'scrap' else 'scrap']; mine = Y < M.YT if g['on'] == 'scrap' else Y >= M.YT; Z = np.where(mine[:, None], c.read(x, c.index(T0, Y)), other.read(X['band' if g['on'] == 'scrap' else 'scrap'], other.index(T0, Y))) if not loose_ else c.read(x, c.index(T0, np.minimum(Y, M.YT - .3) if g['on'] == 'scrap' else np.maximum(Y, M.YT + .6)))
            F = frame(c, x, around(c, T0[0], g['a'] if g['on'] == 'scrap' else max(g['a'], M.YT + 1))); off = g['bow'] * np.sin(np.pi * np.clip(u, 0, 1))**.7; quiver = .05 * np.sin(np.pi * np.clip(u, 0, 1)) * np.sin(2 * np.pi * 9 * t + p[0]) * float(ss(t, g['t'] - .8, g['t'])); taut = Z + (off + quiver)[:, None] * (F[:, 0] * out + .35 * UP); xs = t - g['t']
            if xs <= 0: P[n] = taut; R[n] = r; continue
            d0 = unit(np.gradient(taut, axis=0)); go = ss(xs * 3.4 - .9 * (1 - a_), 0, 1.)[:, None]; over = g['curl'] * np.exp(-xs / .42) * float(ss(xs, 0, .10)) * a_**1.6 + .8 * a_ * np.sin(1.4 * a_ * 4 + p[1]) * float(ss(xs, .1, .7)); d1 = unit(.55 * out * F[:, 0] + .75 * W * (1 if loose_ else .6) + UP * (.18 if g['up'] else -.35)) * np.ones((NP, 1)); d = unit(d0 * (1 - go) + d1 * go + 1e-6); side = unit(np.cross(d, unit(out * F[:, 0] + .4 * UP))); d = d * np.cos(over)[:, None] + np.cross(side, d) * np.sin(over)[:, None]; d = unit(d + wave(.5 * float(ss(xs, .05, .5)), 1.6)); root = c.read(x, c.index(T0[:1], np.array([g['a']])))[0] if g['on'] == 'scrap' else c.read(x, c.index(T0[:1], np.array([max(g['a'], M.YT + .6)])))[0]
            P[n] = root + (F[:, 0] * out + .35 * UP) * off[0] + np.r_[[np.zeros(3)], np.cumsum(d[1:] * step, 0)]; R[n] = r * (1 - float(ss(t, 22.6, 23.8)))
        else:
            here = c.read(x, g['ix']); d2 = unit(np.gradient(g['line'], axis=0)); D = d2 @ Rm.T; m = float(ss(t, 24.0, 26.45)) if g['n'] < 3 else 1.; show = 1. if g['n'] < 3 else float(ss(t, 25.2, 26.5))
            if g['n'] in (1, 2): continue
            if g['n'] == 0:
                w1 = unit(.55 * W + np.array([0, 0, -.75])) if t < T_FREE else unit(.55 * W * (1 - m) + np.array([0, 0, -.75])); D = unit(D * m + (1 - m) * w1 + wave(.62 * (1 - float(ss(t, 24.8, 26.55))), 1.3)); q = lift(t); V = Rm[:, 2]; D = D * np.cos(q)[:, None] + np.cross(V, D) * np.sin(q)[:, None]
            Q = here + np.r_[[np.zeros(3)], np.cumsum(D[1:] * step, 0)]
            if m > .999 or g['n'] >= 3: Q = Q + (at + (g['line'][0] * size) @ Rm.T - here) * float(ss(t, 26., 26.6)) if t > T_FREE + .05 else Q
            else: Q = Q + (at + (g['line'][0] * size) @ Rm.T - here) * float(ss(t, 26., 26.6)) if t > T_FREE + .05 else Q
            P[n] = Q; R[n] = r * show * (float(ss(t, T_TEAR + .02, T_TEAR + .10)) if g['n'] == 0 else 1)
            if g['n'] == 0: end = n
    for n, g in enumerate(G):          # its end has come apart into two hairs, they go wherever it goes
        if g['kind'] == 'moon' and g['n'] in (1, 2): t0 = even(G[end]['line']); L = g['line'] - g['line'][0]; old = unit(t0[-1] - t0[-4]); new = unit(P[end][-1] - P[end][-4]) @ Rm; ang = np.arctan2(new[1], new[0]) - np.arctan2(old[1], old[0]); c_, s_ = np.cos(ang), np.sin(ang); L = L @ np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1.]]); P[n] = P[end][-1] + (L * size) @ Rm.T; R[n] = g['rad'] * size * float(ss(t, T_TEAR + .02, T_TEAR + .10))
    return P, R


def tubes(P, R, sides=5):
    """Round threads: positions of all points of their skin. Same number and order at every time."""
    t = unit(np.gradient(P, axis=1)); a = unit(np.cross(t, np.array([.13, .07, 1.]))); b = np.cross(t, a); w = np.linspace(0, 2 * np.pi, sides, endpoint=False); n = P.shape[1]; thin = np.minimum(1, np.minimum(np.arange(n) + 1, np.arange(n)[::-1] + 1) / 4); return (P[:, :, None] + (a[:, :, None] * np.cos(w)[:, None] + b[:, :, None] * np.sin(w)[:, None]) * (R * thin)[:, :, None, None]).reshape(-1, 3)


def tube_faces(count, n=NP, sides=5): i = (np.arange(n - 1)[:, None] * sides + np.arange(sides)[None]).ravel(); j = (np.arange(n - 1)[:, None] * sides + (np.arange(sides)[None] + 1) % sides).ravel(); f = np.stack([i, j, j + sides, i + sides], 1); return (f[None] + np.arange(count)[:, None, None] * n * sides).reshape(-1, 4).astype(np.int32)
