"""Everything that is cloth in the ending, as a function of film time t: the band until it tears and after, the scrap on the horn, its flight and its change into the moon, and all loose threads.
Rest coordinates of the cloth: T metres from the upper hem across, Y metres from the horn along the pull (the corner lies at Y = -6.8)."""
import os
from functools import lru_cache
import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.interpolate import PchipInterpolator
from layout import *
from noise import gnoise
from fin_time import *

N = 6.8; _a = np.radians(-21.); d = np.array([np.sin(_a), np.cos(_a)]); r = np.array([d[1], -d[0]]); r3, d3, z3 = np.r_[r, 0.], np.r_[d, 0.], np.array([0., 0., 1.])
YT, YM = 25., 29.          # it tears so many metres from the horn; how far the net of the scrap goes
C0, OMEGA, MIRROR = (4.6, 5.3), np.radians(11.7), 1.          # the middle of the scrap, how it is turned as a moon, and which of its faces we see
n1 = lambda v, k: gnoise(np.ascontiguousarray(v, np.float32), np.zeros_like(v, dtype=np.float32) + .37, k)
n2 = lambda u, v, k: gnoise(*(np.ascontiguousarray(a, np.float32) for a in np.broadcast_arrays(u, v)), k)


@lru_cache(1)
def band():
    """The finished cloth of the still, and the same without its billows."""
    Q = np.load(f'{DATA}/silk_band.npz'); X = Q['X'].astype(np.float64); s = Q['back'][:, 0].astype(float) - N; w = Q['along'][:, -1].astype(float); f = np.maximum(s, 0)
    sm = np.dstack([gaussian_filter1d(X[..., k] - (S[k] + (d3[k]) * s)[:, None], 95, axis=0, mode='nearest') + (S[k] + d3[k] * s)[:, None] for k in range(3)]); on = ss(s, 14, 70)[:, None, None]; sm = X + (sm - X) * on
    return dict(X=X, D=X - sm, sm=sm, s=s, w=w, back=Q['back'], side=Q['side'], along=Q['along'], q=np.linspace(0, 1, X.shape[1]))


def wide(Y): b = band(); return np.interp(Y, b['s'], b['w'])
def torn_at(T): T = np.asarray(T, float); return YT + .9 * (T - 4.6) / 4.6 + 1.15 * n1(T / 2.9, 31) + .34 * n1(T / .8, 32) + .16 * n1(T / .27, 33)          # where it tears: slantwise, along the weakest threads
def on_sheet(T, Y): return (T >= -1e-6) & (T <= wide(Y) + 1e-6) & (Y >= -N) & (Y <= torn_at(T))


def rows(A, s):
    """Smooth lines through the rows of the net, at any distance s from the horn. A: rows x columns x 3, s: any shape x columns."""
    b = band(); i = np.interp(s, b['s'], np.arange(len(b['s']))); over = np.maximum(s - b['s'][-1], 0); i0 = np.clip(i.astype(int), 1, len(b['s']) - 3); f = (i - i0)[..., None]; c = np.broadcast_to(np.arange(A.shape[1]), s.shape); p0, p1, p2, p3 = (A[i0 + k, c] for k in (-1, 0, 1, 2))
    y = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f**2 + (-p0 + 3 * p1 - 3 * p2 + p3) * f**3); y[..., :2] += over[..., None] * d; return y


# ---------- how the band moves while it is caught ----------
SNAPS = np.array([19.05, 19.32, 19.62, 19.86, 20.05, 20.22, 20.36, 20.47, 20.57, 20.65, 20.72, 20.78, 20.83])          # one thread after the other lets go, faster and faster
_c = np.linspace(18., 24., 2401); _v = 120 + 340 * ss(_c, 19.6, 20.9)**1.5; _run = np.r_[0, np.cumsum((_v[1:] + _v[:-1]) / 2 * np.diff(_c))]


def slack(t): return float(1.15 - .75 * ss(t, 19.2, 20.55) - .30 * ss(t, 20.45, 20.86))


def sway(s, q, t):
    """Waves that run along the band towards the horn. The tighter it is, the faster and the lower they are. At the horn there is none."""
    k = slack(t); run = np.interp(t, _c, _run); f = np.maximum(s, 0); y, z = np.zeros_like(s), np.zeros_like(s)
    for L, a, p, turn, back_ in ((640., 6.6, .3, .7, 0), (290., 3.5, 2.1, -.4, 0), (128., 1.55, 4.0, .9, 0), (61., .62, 1.2, -.8, 0), (31., .24, 5.1, .5, 0), (210., 1.5, .9, .6, 1), (84., .55, 3.3, -.5, 1)):
        e = (1 - np.exp(-(f / (.55 * L))**1.5)) * np.exp(-f / 9000.); w = 2 * np.pi * (f / L + (-1 if back_ else 1) * run / L) + p; y += a * k * e * np.sin(w + .5 * q); z += a * k * e * .55 * np.sin(w + turn + .8 * q)
    hum = .02 + .05 * ss(t, 20.0, 20.8)          # it trembles, more with every thread that breaks
    for T_ in SNAPS: x_ = t - T_; hum += .13 * np.exp(-max(x_, 0) / .10) * (x_ >= 0)
    e = ss(f, 1.5, 30) * np.exp(-f / 500.)
    for L, w_, p, k_ in ((57., 5.3, .4, 1.9), (33., -7.1, 2.2, -2.6), (21., 9.7, 4.1, 3.1)): a = hum * L / 33. * (.55 + .9 * n1(f / (1.7 * L) + 1.3 * t, int(L))) * np.sin(2 * np.pi * (f / L + w_ * t) + p + k_ * q); y += e * a; z += e * .6 * a          # quick low waves, slantwise and nowhere the same
    pull = (1 - k) * ss(f, 2., 25.) * np.exp(-f / 700.); g = np.log1p(f / 14.); fold = .30 * n2(q * 5.5 + .7 * g, g * 1.6 + .25 * t, 65) + .13 * n2(q * 12. - 1.1 * g, g * 2.1 - .35 * t, 66); y += pull * fold; z += pull * .7 * fold; return y, z


def held(s, q, t):
    """The band at places s (metres from the horn) and q (0 upper hem, 1 lower) while it hangs between the horn and the edge of the earth. s, q: rows x columns, the columns being those of the still."""
    b = band(); k = slack(t); flat = 1.35 - .35 * ss(t, 19.2, 20.4) - .52 * ss(t, 20.50, 20.86); P = rows(b['sm'], s) + rows(b['D'], s) * flat
    y, z = sway(s, q, t); f = np.maximum(s, 0); sag = -(k - .42) * 9.0 * (f / 420) * np.exp(1 - f / 420) * (1 - np.exp(-f / 40)); return P + y[..., None] * r3 + (z + sag)[..., None] * z3


def sheet_at(T, Y, t):
    """The same for any rest points: the scrap before it is one."""
    b = band(); m = 60; q = np.linspace(0, 1, 300); shape = T.shape; s_ = np.linspace(-N, YM, 717); P = held(s_[:, None] * np.ones(300), q[None] * np.ones((len(s_), 1)), t); u = np.clip(T / np.maximum(wide(Y), .3), 0, 1) * 299; v = np.clip((Y + N) / (YM + N), 0, 1) * (len(s_) - 1)
    return np.stack([map_coordinates(P[..., k], [v.ravel(), u.ravel()], order=1, mode='nearest').reshape(shape) for k in range(3)], -1)


@lru_cache(1)
def _hole():
    from horn import tear
    s_ = np.linspace(-N, YM, 717); P = rows(band()['X'], s_[:, None] * np.ones(300)); return tear(P)[2]


def hole_at(T, Y):
    """How far every rest point is from the rock that has gone through the cloth (metres, less than nothing: there is no cloth)."""
    u = np.clip(T / np.maximum(wide(Y), .3), 0, 1) * 299; v = np.clip((Y + N) / (YM + N), 0, 1) * 716; q = map_coordinates(_hole(), [v.ravel(), u.ravel()], order=1, mode='nearest').reshape(T.shape); return np.where(np.abs(Y) < 5, q, 9.), None


def axis(h):
    from horn import middle
    mu, mv, _, _ = middle(np.array([float(h)])); return S[:2] + r * float(mu[0]) + d * float(mv[0])


def creep(t):
    """How far up the horn the hole has worked itself, in jerks."""
    return .30 * ss(t, 21.42, 21.52) + .45 * ss(t, T_SLIP, T_SLIP + .10) + .65 * ss(t, 22.20, 22.30) + 3.1 * np.clip((np.asarray(t, float) - 22.36) / (T_FREE - 22.36), 0, 1)**1.8


def fill(X, on):
    """Goes on a few points beyond the edge of the net in the same direction, so that it can be read between its points everywhere."""
    X = X.copy(); X[:, ~on] = 0; on = on.copy(); n0, n1_ = on.shape
    for _ in range(40):
        if on.all(): break
        s, w = np.zeros_like(X), np.zeros(on.shape, np.float32)
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            a = np.zeros_like(on); b_ = np.zeros_like(on); J, I = np.mgrid[:n0, :n1_]; j1, i1, j2, i2 = J + dj, I + di, J + 2 * dj, I + 2 * di; ok = (j1 >= 0) & (j1 < n0) & (i1 >= 0) & (i1 < n1_); two = ok & (j2 >= 0) & (j2 < n0) & (i2 >= 0) & (i2 < n1_); a[ok] = on[j1[ok], i1[ok]]; b_[two] = on[j2[two], i2[two]]; both = ~on & a & b_; one = ~on & a & ~b_
            s[:, both] += 2 * X[:, j1[both], i1[both]] - X[:, j2[both], i2[both]]; w[both] += 1; s[:, one] += .02 * X[:, j1[one], i1[one]]; w[one] += .02
        new = w > 0; X[:, new] = s[:, new] / w[new][None, :, None]; on |= new
    return X


# ---------- the band after the tear ----------
def slide(x): x = np.maximum(x, 0); return 70 * x + 1300 * x**2 + 900 * x**3          # metres its end has run


def loose_net(nr=1500, nc=200):
    """Net of the band beyond the tear: its first row is the torn edge."""
    e = np.expm1(np.linspace(0, 1, nr) * np.log1p(59000 / 45.)) * 45.; q = np.linspace(0, 1, nc); T = q * wide(YT); L = e[:, None] * np.ones(nc); Y = L + torn_at(T)[None] * np.exp(-L / 30.) + YT * (1 - np.exp(-L / 30.)); return Y, L, np.ones((nr, 1)) * q


def loose(t, net):
    """The band. Before the tear as it hangs. After it, it runs away over the horizon along its own line, faster and faster, and its end lashes once."""
    Y, L, q = net; b = band(); nc = q.shape[1]; pick = lambda P: P
    late = TEAR_TIME * (q * np.exp(-L / 25.) + .5 * (1 - np.exp(-L / 25.))); x = np.maximum(t - T_TEAR - late, 0); s = Y + slide(x); cols = q[0] * 299
    P = _cols(s, q, min(t, T_TEAR) if t < T_TEAR + .15 else T_TEAR, cols)
    if t > T_TEAR:          # the freed end throws itself up and then down, once: a bend that runs along the band and keeps its length
        x0 = float(max(t - T_TEAR - .03, 0)); Lr = L[:, 0]; near = np.exp(-L / (30 + 90 * x0)); bump = lambda v, a, p, b: ss(v, a, p) * (1 - ss(v, p, b)); w_ = x0 - Lr / 700.; psi = (.42 * bump(w_, .02, .13, .25) - .27 * bump(w_, .19, .37, .56) + .17 * bump(w_, .47, .66, .95) - .07 * bump(w_, .78, .95, 1.2)) * np.exp(-(Lr / (50 + 70 * x0))**1.5); be = np.radians(28 + 30 * np.sin(2.6 * x0 + .5)); up_ = np.cos(be) * z3 + np.sin(be) * r3
        c, s_ = np.cos(psi), np.sin(psi); back_ = lambda v: -np.r_[np.cumsum(((v[1:] + v[:-1]) / 2 * np.diff(Lr))[::-1])[::-1], 0.]; mid = P.mean(1, keepdims=True); rel = P - mid; go, off = back_(c - 1), back_(s_)          # from the far end, which knows nothing yet, to the free one
        roll = near * (1.25 * float(ss(x0, .03, .45)) + .5 * x0); a, b_, v = rel @ r3, rel @ z3, rel @ d3; a, b_ = a * np.cos(roll) - b_ * np.sin(roll), a * np.sin(roll) + b_ * np.cos(roll); tight = 1 - .30 * near * float(ss(x0, .02, .35)); rel = (a * tight)[..., None] * r3 + (b_ * tight)[..., None] * z3 + v[..., None] * d3
        n_, l_ = rel @ up_, rel @ d3; rest = rel - n_[..., None] * up_ - l_[..., None] * d3; rel = rest + (n_ * c[:, None] + l_ * s_[:, None])[..., None] * up_ + (l_ * c[:, None] - n_ * s_[:, None])[..., None] * d3
        P = mid + go[:, None, None] * d3 + off[:, None, None] * up_ + rel + (.55 * near * float(ss(x0, .02, .2)) * (n2(q * 4., L / 11. - 4. * x0, 71) + .5 * n2(q * 9., L / 5. - 6. * x0, 72)))[..., None] * (z3 - .5 * r3)
    return P


def _cols(s, q, t, cols):
    """held() for a net with fewer columns than the still has."""
    b = band(); k = slack(t); flat = 1.35 - .35 * ss(t, 19.2, 20.4) - .52 * ss(t, 20.50, 20.86); i0 = np.minimum(cols.astype(int), 298); f = (cols - i0)[None, :, None]; at = lambda A: rows(A[:, i0], s) * (1 - f) + rows(A[:, i0 + 1], s) * f
    P = at(b['sm']) + at(b['D']) * flat; y, z = sway(s, q, t); g = np.maximum(s, 0); sag = -(k - .42) * 9.0 * (g / 420) * np.exp(1 - g / 420) * (1 - np.exp(-g / 40)); return P + y[..., None] * r3 + (z + sag)[..., None] * z3


def loose_attrs(net):
    Y, L, q = net; W_ = wide(Y); T = q * W_; far = 1 - .30 * ss(np.log(np.maximum(Y, 1.)), np.log(1800.), np.log(46000.)); return dict(back=(Y + N).astype(np.float32), side=np.minimum(T, W_ - T).astype(np.float32), along=T.astype(np.float32), fade=far.astype(np.float32), wet=(0 * T).astype(np.float32))


# ---------- the scrap: one net from the tear to the moon ----------
PHI = np.radians(124.)


def polar(step=2):
    """The net of the moon (moon.py), every second point, and which rest point of the cloth each of its points is."""
    n1_, n2_ = 900, 1800; ph = np.radians(np.linspace(0, 124, n1_))[::step]; th = np.linspace(-np.pi, np.pi, n2_, endpoint=False)[::step]; ph[-1] = PHI
    tq = np.linspace(0, wide(YT), 260); edge = np.vstack([[(0, -N)], np.c_[wide(np.linspace(-N, YT + 3., 900)), np.linspace(-N, YT + 3., 900)][:-1], np.c_[tq, torn_at(tq)][::-1]]); edge = edge[(edge[:, 1] <= torn_at(edge[:, 0]) + 1e-6)]; P = edge - C0; Q = np.roll(P, -1, 0); rho = np.zeros(len(th))
    for i, a in enumerate(th): v = np.array([np.cos(a - OMEGA) * MIRROR, np.sin(a - OMEGA)]); den = v[0] * (Q - P)[:, 1] - v[1] * (Q - P)[:, 0]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); k = (P[:, 0] * (Q - P)[:, 1] - P[:, 1] * (Q - P)[:, 0]) / den; u = (P[:, 0] * v[1] - P[:, 1] * v[0]) / den; ok = (k > 0) & (u >= -1e-9) & (u <= 1 + 1e-9); rho[i] = k[ok].max()
    u = ph / PHI; g = u + .09 * np.sin(np.pi * u); R = g[:, None] * rho[None]; T = C0[0] + R * np.cos(th - OMEGA)[None] * MIRROR; Y = C0[1] + R * np.sin(th - OMEGA)[None]; return dict(u=u, phi=ph, th=th, rho=rho, T=T, Y=Y, lx=R * np.cos(th)[None], ly=R * np.sin(th)[None])


RB = 5.6          # radius of the ball, in metres of the cloth


@lru_cache(1)
def sim():
    q = np.load(f'{DATA}/fin/sim.npz'); X = q['X'].astype(np.float32); T, Y = np.meshgrid(q['T'], q['Y']); on = q['on']; a = np.stack([(T - C0[0]) * MIRROR, Y - C0[1]], -1); c, s_ = np.cos(OMEGA), np.sin(OMEGA); L = np.dstack([a[..., 0] * c - a[..., 1] * s_, a[..., 0] * s_ + a[..., 1] * c, 0 * T])[on]; Lm = L.mean(0); R, C = [], []
    for x in X:          # how the cloth lies as a whole: the turn that fits best
        p = x[on].astype(float); m = p.mean(0); U, _, Vt = np.linalg.svd((L - Lm).T @ (p - m)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); q_ = Vt.T @ D @ U.T; R.append(q_); C.append(m - q_ @ Lm)
    R, C = np.array(R), np.array(C); Rs = gaussian_filter1d(R, 7., axis=0, mode='nearest'); U, _, Vt = np.linalg.svd(Rs); Rs = U @ Vt; Cs = gaussian_filter1d(C, 5., axis=0, mode='nearest'); return dict(X=X, T0=float(q['T'][0]), Y0=float(q['Y'][0]), h=float(q['T'][1] - q['T'][0]), t0=float(q['t0']), R=Rs, C=Cs)


def on_net(t, T, Y, q=None):
    """Where rest points are in the simulated cloth at time t."""
    q = q or sim(); f = np.clip((t - q['t0']) * 60, 0, len(q['X']) - 1.001); i = int(f); u = f - i; at = [((Y - q['Y0']) / q['h']).ravel(), ((T - q['T0']) / q['h']).ravel()]
    if 0 < i < len(q['X']) - 2: a, b_, c, e = q['X'][i - 1:i + 3]; X = .5 * (2 * b_ + (c - a) * u + (2 * a - 5 * b_ + 4 * c - e) * u**2 + (-a + 3 * b_ - 3 * c + e) * u**3)
    else: X = q['X'][i] * (1 - u) + q['X'][i + 1] * u
    return np.stack([map_coordinates(X[..., k], at, order=2, mode='nearest').reshape(T.shape) for k in range(3)], -1).astype(float)


def pose(t):
    q = sim(); f = np.clip((t - q['t0']) * 60, 0, len(q['X']) - 1.001); i = int(f); u = f - i; R = q['R'][i] * (1 - u) + q['R'][i + 1] * u; U, _, Vt = np.linalg.svd(R); return U @ Vt, q['C'][i] * (1 - u) + q['C'][i + 1] * u


def curl(net, w):
    """The flat scrap bends, its edges first, until it is a ball. Same points as the moon."""
    u, th, rho = net['u'], net['th'], net['rho']; k = ss(w * 1.75 - .75 * (1 - u), 0, 1); du = np.gradient(u); psi = PHI * np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(u))]; mid = lambda v: np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(u))]; x, z = mid(np.cos(psi)), -mid(np.sin(psi)); W_ = float(ss(w, .0, .9)); size = rho * (1 - W_) + PHI * RB * W_
    from scipy.ndimage import gaussian_filter1d
    smooth = gaussian_filter1d(size, len(th) * 28 / 360, mode='wrap'); far = u[:, None] * size[None] / smooth[None]; over = np.maximum(far - 1, 0); bow = lambda v: (np.interp(far, u, v) + over * (v[-1] - v[-2]) / (u[-1] - u[-2])) * smooth[None]          # it is laid over a smooth bowl; its corners stick out beyond the rim of it, they do not bend the bowl
    flat = net['lx'], net['ly']; e = float(ss(w, 0, .35)); X = bow(x) * np.cos(th)[None]; Y = bow(x) * np.sin(th)[None]; Z = bow(z) * (1 - .38 * W_) + .62 * RB * W_; return np.dstack([flat[0] * (1 - e) + X * e, flat[1] * (1 - e) + Y * e, Z])


def turn(R, k):
    """A part k of a rotation."""
    from scipy.spatial.transform import Rotation as Ro
    return Ro.from_rotvec(Ro.from_matrix(R).as_rotvec() * k).as_matrix()


A0, A1 = None, np.tan(np.radians(MOON['size'] / 2)) / RB; BUMP = float(os.environ.get('TRY_BUMP', '.18'))          # so much larger it is on the way, when it passes us
CEND = np.array(SHOTS['moon']['pos']); FIXED = CEND + way(MOON['az'], MOON['elev']) * MOON['far']


# how it turns while it fills: first we see the full sail from the side, then it turns its round face to us (seconds; degrees to the right, down, against the clock)
TURN_ = np.array([(23.3, 29., -17.7, -33.), (23.7, 36., -26., -36.), (24.1, 48., -34., -33.), (24.5, 54., -36., -26.), (24.9, 48., -31., -18.), (25.3, 32., -20., -11.), (25.7, 15., -9., -6.), (26.1, 4., -2.5, -2.), (26.5, 0., 0., 0.), (29., 0., 0., 0.)])
SAIL = os.environ.get('SAIL', '1') not in ('', '0')          # the way through the air that is used (fin_sail.py): open like a sail, its face turned to us slowly. SAIL=0: the first one (fin_fly.py), wrapped up like a bag
if SAIL: TURN_ = np.array([(22.9, 50., -20., -35.), (23.3, 46., -22., -36.), (23.7, 38., -22., -34.), (24.1, 27., -18., -28.), (24.5, 16., -12., -20.), (24.9, 8., -6., -12.), (25.3, 3., -2.5, -7.), (25.7, .8, -.6, -3.), (26.1, 0., 0., -1.), (26.5, 0., 0., 0.), (29., 0., 0., 0.)])
if os.environ.get('TRY_TURN'): TURN_ = np.array([[float(v) for v in q.split(':')] for q in os.environ['TRY_TURN'].split(',')])          # to try another turn


NEAR = np.array([(22.6, 1.), (24.2, 1.), (24.5, .98), (24.75, .93), (25.0, .90), (25.2, .90), (25.5, .94), (25.8, .985), (26.1, 1.), (29., 1.)])          # it must not swell before it is the moon: so much smaller it is drawn meanwhile
if os.environ.get('TRY_NEAR'): NEAR = np.array([[float(v) for v in q.split(':')] for q in os.environ['TRY_NEAR'].split(',')])


def own_turn(t, lean):
    old = np.array([lean * (34 * np.cos(1.35 * (t - 22.9))), -19 * lean * np.sin(1.2 * (t - 22.3)), -38 * lean * ss(t, 22.6, 23.6)], float); k = float(ss(t, *((22.9, 23.4) if SAIL else (23.1, 23.5)))) if fly() else 0.
    if k == 0: return old
    q = t + np.linspace(-.24, .24, 25); g = np.exp(-.5 * (np.linspace(-.24, .24, 25) / .1)**2); new = PchipInterpolator(TURN_[:, 0], TURN_[:, 1:])(np.clip(q, *TURN_[[0, -1], 0])); return old * (1 - k) + (new * g[:, None]).sum(0) / g.sum() * k


def flight_of_scrap(t):
    """Middle, turn and size of the scrap after it has left the horn. Its direction seen from the camera and its width in the picture are what is given, for in an empty sky nothing else can be seen."""
    c = cam(t); R, C = pose(t); v = C - c['pos']; far0 = np.linalg.norm(v); az0, el0 = aim(v); az0 = (az0 - c['yaw'] + 180) % 360 - 180 + c['yaw']; k = float(s5(t, 22.7, 24.5)); end = float(s5(t, 24.6, T_MOON)); off = 10.5 * (1 - end) + (MOON['az'] - c['yaw']) * end; el1 = 12.8 + 4.2 * float(1 - ss(t, 23.7, 26.5))
    az, el = az0 + (c['yaw'] + off - az0) * k, el0 + (el1 - el0) * k; go = float(s5(t, 22.7, 25.6)); far = np.exp(np.log(far0) * (1 - go) + np.log(MOON['far']) * go); grow = float(s5(t, 22.6, 26.1)); A = np.exp(np.log(1 / far0) * (1 - grow) + np.log(A1) * grow); A = A * (1 + (BUMP * float(s5(t, 22.9, 24.0) * (1 - s5(t, 24.5, 26.0))) if SAIL else 0.)); A = A * (float(PchipInterpolator(NEAR[:, 0], NEAR[:, 1])(np.clip(t, NEAR[0, 0], NEAR[-1, 0]))) if SAIL else 1.); at = c['pos'] + way(az, el) * far; fix = float(ss(t, T_MOON - .5, T_MOON + .3)); at = at * (1 - fix) + FIXED * fix; size = A * far * (1 - fix) + A1 * MOON['far'] * fix
    a_, e_ = np.radians(az), np.radians(el); MD = way(az, el); mr = np.array([np.cos(a_), -np.sin(a_), 0.]); face = np.stack([mr, np.cross(mr, MD), -MD], 1); w = float(s5(t, 22.6, 24.4)); lean = (1 - ss(t, 24.0, 26.5)); from scipy.spatial.transform import Rotation as Ro; own = Ro.from_euler('yxz', own_turn(t, lean), degrees=True).as_matrix(); goal = face @ own
    return at, R @ turn(R.T @ goal, w), size, (az, el), far


@lru_cache(4)
def moon(step=2): q = np.load(f'{DATA}/moon.npz', allow_pickle=True); return q['v'].reshape(900, 1800, 3)[::step, ::step].astype(float)


FLY_ON = (22.84, 22.94) if SAIL else (23.0, 23.2)          # from here to there the simulated flight (fin_fly.py) takes over from the tumble, which it has followed until then


@lru_cache(1)
def fly():
    p = f'{DATA}/fin/{os.environ.get("FLYSIM", "sail" if SAIL else "fly")}.npz'
    if not os.path.exists(p): return None
    q = np.load(p); return dict(X=q['X'].astype(np.float32), T0=float(q['T'][0]), Y0=float(q['Y'][0]), h=float(q['T'][1] - q['T'][0]), t0=float(q['t0']))


def scrap(t, net):
    """The scrap at time t, in the world."""
    if t <= T_TEAR: return sheet_at(net['T'], net['Y'], t)
    if t <= T_FREE + .05: return on_net(t, net['T'], net['Y'])
    q = fly(); at, R, size, _, _ = flight_of_scrap(t); k = float(ss(t, *FLY_ON)) if q else 0.; L = tumble(t, net) if k < 1 else 0
    if k > 0: L = L * (1 - k) + on_net(t, net['T'], net['Y'], q) * k
    m = float(ss(t, 25.3, 26.7)); L = L * (1 - m) + moon(900 // len(net['u'])) * RB * m; return at + (L * size) @ R.T


def tumble(t, net):
    """Its shape in its own frame, in metres of the cloth, without the simulated flight: how it comes off the horn and turns over."""
    P = on_net(t, net['T'], net['Y']); Rs, C = pose(t); L = (P - C) @ Rs; b = float(s5(t, 22.66, 24.0)); w = .30 * float(ss(t, 22.8, 24.2)) + .70 * float(ss(t, 24.0, 26.75))**1.35; G = curl(net, w); W_ = float(ss(w, .0, .9)); grown = (1 - W_ + PHI * RB * W_ / net['rho'])[None]; lx, ly = net['lx'] * grown, net['ly'] * grown;          # places on the piece as it is now, not as it was cut: its corners must not squeeze the folds
    still = 1 - float(ss(t, 24.5, 26.4)); x = t - 22.6; e = ss(np.hypot(lx, ly), .3, 6)          # the wind goes on working in it: long folds along it, waves that run to its end, a tremble at the hems
    wd = 1 + .7 * W_; fold = .85 * n2(lx / (3.1 * wd) + .12 * ly / wd + .35 * x, ly / (17. * wd) - .22 * x, 81) + .33 * (1 - .5 * W_) * n2(lx / (1.35 * wd) - .1 * ly / wd, ly / (8. * wd) - .5 * x, 82); G[..., 2] += still * (1.15 * np.sin(.36 * ly + .22 * lx - 2.9 * x) * e + .42 * np.sin(.83 * ly - .4 * lx - 4.6 * x + 1.) * e + .13 * np.sin(1.9 * ly + 1.1 * lx - 8.5 * x) * e + fold); G[..., 0] += still * .35 * np.sin(.30 * ly - 2.2 * x + 2.) * e
    # its edges flutter, so the outline is never smooth, and where they curl under there is too much cloth: it gathers in pleats, which settle into the creases of the moon
    U, th = net['u'][:, None], net['th'][None]; live = float(ss(t, 22.9, 23.8) * (1 - ss(t, 25.25, 26.45))); own = .55 + .45 * np.sin(2 * th + 1.3 * x + .7); f1 = (.50 * U**2.4 * np.sin(5 * th - 4.1 * x) + .36 * U**4 * np.sin(8 * th + 5.3 * x + 1.) + .28 * U**6 * np.sin(13 * th - 7.9 * x + 2.2)) * own; f2 = (.50 * U**2.4 * np.sin(5 * th - 4.1 * x + 1.3) + .36 * U**4 * np.sin(8 * th + 5.3 * x + 2.4) + .22 * U**6 * np.sin(13 * th - 7.9 * x + 3.5)) * own
    G[..., 2] += live * 1.7 * f1; G[..., :2] *= (1 + live * .10 * f2)[..., None]; gather = float(ss(t, 23.5, 24.9) * (1 - ss(t, 25.6, 26.6))); q1, q2 = np.sin(15 * th + 3.6 * np.sin(2 * th + .6 + 1.6 * U) + 1.9 * np.sin(5 * th + 2.) + .5 * x), np.sin(26 * th + 3.1 * np.sin(3 * th - 1.3 * U) + 1.4 * np.sin(7 * th) - .4 * x); some = np.clip(.5 + .62 * np.sin(3 * th + 1.1 * np.sin(2 * th + 1.7) + .35 * x), 0, 1)**1.4; G[..., 2] += gather * U**5 * (.42 * (1 - 2 * np.abs(q1)**1.3) * some + .13 * q2 * (1 - some))
    L = L * (1 - b) + G * b; roll = float(ss(t, 22.85, 23.25) * (1 - ss(t, 23.5, 24.15))); fx, fy = net['lx'], net['ly']; L[..., 2] += roll * (2.2 * np.sin(.30 * fy - 3.4 * x + 1.) + .8 * np.sin(.42 * fx + .22 * fy + 2.6 * x) + 1.5 * n2(fx / 2.6 + .16 * fy + .4 * x, fy / 12. - .5 * x, 81) + .55 * n2(fx / 1.2 - .2 * fy, fy / 5. - .8 * x, 82)); tw = roll * (1.15 * np.sin(.17 * fy - 1.6 * x + 1.5) + .35 * np.sin(.41 * fy + 2.3 * x)); L[..., 0], L[..., 2] = L[..., 0] * np.cos(tw) - L[..., 2] * np.sin(tw), L[..., 0] * np.sin(tw) + L[..., 2] * np.cos(tw)          # as it tumbles its length points at us for a moment: it twists, a long wave and folds run through it, else it is a flat square
    return L


def hole_closes(t): return 2.2 * float(ss(t, T_FREE + .05, T_FREE + .9))          # once the rock is out of it the tear falls shut


def scrap_attrs(net):
    T, Y = net['T'], net['Y']; W_ = wide(Y); h, _ = hole_at(T, Y); net['h'] = h; return dict(back=(Y + N).astype(np.float32), side=(np.minimum(T, W_ - T) * np.where(Y < 0, .86, 1.)).astype(np.float32), along=T.astype(np.float32), fade=np.clip(h / .16 + .5, 0, 1).astype(np.float32), wet=(0 * T).astype(np.float32))
