"""The black hole of the forest film, only numpy. Zach's idea (24 Dec 21:45): each droplet is a world, they spin and spin until they make a black hole that eats the scene and opens into a utopia.
1. geodesics(q): how light runs through the ball of space around the hole (Schwarzschild, w'' + w = 1.5 q w^2, w = R/r, q = horizon / R): tables for the material in shot_hole.py
2. Orbits: how the 16,000 drops circle, flatten into a disc and go in
3. the clock of the second half"""
import numpy as np, math
def sm(a, b, t): u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def sm5(a, b, t): u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return u ** 3 * (10 - 15 * u + 6 * u * u)
T0, HOLE, EAT, BLACK = 22.4, 28.7, 32.6, 39.4          # they begin to circle | the middle goes dark | it starts to eat the forest | nothing is left
Z0 = 0.2635140459970724
B = np.array([0., -3.2, Z0 + 1.62]); AX = np.array([.13, .37, .92]); AX /= np.linalg.norm(AX); E1 = np.cross(AX, [0, 1., 0]); E1 /= np.linalg.norm(E1); E2 = np.cross(AX, E1)
RD = 1.50                                              # the radius of the lens at its great moment
def lens_r(t, dist): r = RD * (.05 + .95 * float(sm5(HOLE - .3, 32.1, t))) * (1 + .06 * float(sm(32., 34.5, t)) + .966 * float(sm(34., 42.375, t)) ** .888); return min(r, .95 * dist)
def ratio(t): return .004 + .128 * float(sm5(HOLE, 32.1, t)) + .030 * float(sm(32., 34.5, t)) + .476 * float(sm(34., 42.025, t)) ** 3.086      # horizon / lens radius: from .62 on the shadow covers the whole ball
def swallow(t): return 0. if t < EAT - .4 else 7.2 * float(np.clip((t - EAT + .4) / (BLACK - EAT + .4), 0, 1)) ** 1.35              # everything that stood within this radius has gone in
def twist(t): return .55 * float(sm(EAT - .4, EAT + 2.5, t))
def daylight(t): return 1 - .20 * float(sm(26.5, 31.5, t)) - .36 * float(sm(34.5, 38.4, t)) - .44 * float(sm(37.2, 39.3, t))
def omega(t): return .60 * float(sm(T0, T0 + 2.4, t)) + 7.0 * float(sm(T0 + .5, 33.2, t)) ** 2.2                                                                       # radians a second at the radius RD
_t = np.linspace(20, 45, 5001); _om = np.array([omega(x) * float(x > T0) * float(sm(T0, T0 + 1.5, x)) for x in _t]); _TH = np.r_[0, np.cumsum((_om[1:] + _om[:-1]) / 2 * np.diff(_t))]
def turned(t): return float(np.interp(t, _t, _TH))
def geodesics(q, nu=1024, nv=768, vmax=3 * math.pi):
    """rows = swept angle 0..vmax, columns = sine of the angle against the inward radius. The pull starts softly behind the border of the ball, so that no edge shows. Gives r/R along the ray (0 = gone out or gone in) and the angle at which it leaves (-1 = never)"""
    s = np.clip((np.arange(nu) + .5) / nu, 1e-3, 1 - 1e-6); w = np.ones(nu); d = np.sqrt(1 - s * s) / s; h = vmax / (nv - 1); T = np.zeros((nv, nu), "f4"); T[0] = 1; out = np.full(nu, -1.); live = np.ones(nu, bool); f = lambda w: 1.5 * q * w * w * sm(1., 1.75, w) - w; sub = 3; k = h / sub; W = 1 / max(q, 1e-6)
    for i in range(1, nv):
        for j in range(sub):
            w0, d0 = w.copy(), d.copy(); a1, b1 = d, f(w); a2, b2 = d + k / 2 * b1, f(w + k / 2 * a1); a3, b3 = d + k / 2 * b2, f(w + k / 2 * a2); a4, b4 = d + k * b3, f(w + k * a3); w = np.where(live, w + k / 6 * (a1 + 2 * a2 + 2 * a3 + a4), w); d = np.where(live, d + k / 6 * (b1 + 2 * b2 + 2 * b3 + b4), d); w = np.clip(w, .5, 1e5); d = np.clip(d, -1e6, 1e6)
            o = live & (w <= 1) & (d < 0); x = np.where(o, (w0 - 1) / np.maximum(w0 - w, 1e-9), 0); out = np.where(o, (i - 1) * h + (j + np.clip(x, 0, 1)) * k, out); live &= ~o; live &= ~(w >= W)
        T[i] = np.where(live, 1 / w, np.where(out >= 0, 2., 0.))
    return T, out.astype("f4")
class Orbits:
    """the drops leave their places in the air, circle round B, sink into one plane and go in. base = way.places at the same moment"""
    def __init__(s, base0, r, seed=4):
        n = len(base0); q = np.random.default_rng(seed); v = base0 - B; h = v @ AX; x, y = v @ E1, v @ E2; rho = np.hypot(x, y); s.rank = np.argsort(np.argsort(rho)) / n; s.r1 = RD * np.sqrt(q.uniform(.80, 2.6, n)) ; s.r1 = np.where(q.random(n) < .75, s.r1, RD * q.uniform(1.1, 1.55, n)); s.h1 = q.normal(0, .035, n) * s.r1; s.a = T0 + .2 + 1.6 * s.rank + q.uniform(0, .5, n); s.b = 29.2 + 2.6 * s.rank + q.uniform(-.4, .4, n); s.g0 = 30.6 + 5.4 * q.beta(1.5, 1.6, n); s.g1 = s.g0 + q.uniform(1.6, 2.8, n); s.early = q.random(n) < .32; e_ = 26.2 + 4.0 * q.random(n) ** .85; s.g0 = np.where(s.early, e_, s.g0); s.g1 = np.where(s.early, e_ + q.uniform(1.5, 2.4, n), s.g1); s.in_ = np.where(s.early, .05 + .10 * q.random(n), .30); T = np.arange(20., 41.01, .05); s.T = T; A = np.zeros((len(T), n), "f4"); acc = np.zeros(n)
        for i in range(1, len(T)): rr = np.maximum(s.rho(T[i], rho), .22); acc += omega(T[i]) * float(sm(T0, T0 + 1.5, T[i])) * (T[i] > T0) * np.clip((rr / RD) ** -1.5, .16, 5.) * .05; A[i] = acc
        s.A = A
    def rho(s, t, rho0): k = sm5(s.a, s.b, t); g = sm(s.g0, s.g1, t); return (rho0 + (s.r1 - rho0) * k) * (1 - g) + s.in_ * RD * g
    def at(s, t, base, R):
        v = base - B; h = v @ AX; x, y = v @ E1, v @ E2; rho0 = np.hypot(x, y); ph = np.arctan2(y, x); k = sm5(s.a, s.b, t); rho = s.rho(t, rho0); u = np.clip((t - 20.) / .05, 0, len(s.T) - 1.001); i = int(u); ph = ph + s.A[i] * (1 - u + i) + s.A[i + 1] * (u - i); hh = h * (1 - sm(0, 1, k * 1.05)) + s.h1 * k * (1 - .7 * sm(s.g0, s.g1, t)); P = B + (np.cos(ph) * rho)[:, None] * E1 + (np.sin(ph) * rho)[:, None] * E2 + hh[:, None] * AX; return P, R * (1 - .42 * k) * np.where(s.early, 1 - .60 * sm(s.g0 + .3, s.g1, t), 1.)      # the early ones make the first bright point, before there is a hole
if __name__ == "__main__":
    import time; t0 = time.time(); T, o = geodesics(.13); print("table", round(time.time() - t0, 2), "s; captured up to sine", (np.nonzero(o > 0)[0][0] + .5) / len(o), "theory", 2.598 * .13 * math.sqrt(1 - .13)); s = (np.arange(1024) + .5) / 1024; T0_, o0 = geodesics(1e-6); print("without gravity: largest error against pi - 2 psi", float(np.abs(o0[8:-8] - (math.pi - 2 * np.arcsin(s[8:-8]))).max())); print("turned", {t: round(turned(t), 1) for t in (24, 26, 28, 30, 32, 34, 36)}); print("lens", {t: (round(lens_r(t, 3.6), 2), round(ratio(t), 3), round(swallow(t), 2), round(daylight(t), 2)) for t in (29.6, 30.5, 31.5, 32.5, 34, 35, 36, 37, 38, 38.6)})
