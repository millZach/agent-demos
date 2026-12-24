"""The sun's family as numbers: where everything is at any moment of the film. Pure numpy, no Blender.
Unit: a tenth of the view at 37.2 s. Origin = the ship in the ring of the giant planet, before time begins to race. GM of the sun = 1 with the giant at distance 1: then one unit of planet time = one radian of the giant's path."""
import numpy as np
import path

PL = "star"
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v, axis=-1, keepdims=True)
s = unit(path.SUN); S = 1.25; SUNP = S * s                                                 # the sun
_a = unit(np.array([0, 0, 1.]) - s[2] * s); _b = np.cross(s, _a); OPEN = np.radians(40)    # the plane of the planets holds the line giant-sun; OPEN turns it about that line (40: we look at it from 27 degrees above)
N = np.cos(OPEN) * _a + np.sin(OPEN) * _b; U = -s; V = np.cross(N, U)                      # U: from the sun to the giant, V: the way it runs
RG = 10 / path.width("ring", 37.2)                                                         # radius of the giant in our units
OFF = np.array(path.GIANT) * RG                                                            # the giant does not stand in the origin: that is where the ship was, in its ring. `ring` has it at the same place
EXPO = .78                                                                                 # how long the shutter stays open, seconds: an arc is what a planet runs in this time

# ---------------------------------------------------------------- clock: how fast planet time runs (radians of the giant per second)
T0 = 36.02; TG = 36.50; _t = np.arange(30, 45, 1 / 480.); _w = np.array([path.width(PL, x) for x in _t])         # T0: planets begin to run. TG: the giant leaves the middle, not before `ring` has handed it over
def _ramp(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
_rate = np.radians(150) * (_w / 10) ** .55 * _ramp(_t, T0, T0 + .85); _sum = lambda r: np.r_[0, np.cumsum(.5 * (r[1:] + r[:-1]) / 480)]; _tau = _sum(_rate); _gtau = _sum(_rate * _ramp(_t, TG, TG + .55))
def tau(t): return np.interp(t, _t, _tau)
def gtau(t): return np.interp(t, _t, _gtau)
def rate(t): return np.interp(t, _t, _rate)
_mrate = np.radians(40) * 10 ** np.clip((_t - 34.9) * 1.0, -3, 1.45) * _ramp(_t, 34.0, 35.0); _mtau = _sum(_mrate)        # the giant's moons are quicker: they race first
def mtau(t): return np.interp(t, _t, _mtau)

# ---------------------------------------------------------------- planets: distance, eccentricity, tilt (deg), direction of the tilt, place on the path at 37.2 s (deg, 0 = where the giant was at first), radius, colour, brightness
TREF = 37.2
P = [dict(n="ember", a=.37, e=.12, i=5.0, o=60, m=200, R=.0030, c=(.72, .60, .50), k=1.0),
     dict(n="rust", a=.60, e=.04, i=-3.0, o=140, m=75, R=.0042, c=(.80, .43, .27), k=1.1),
     dict(n="giant", a=1.0, e=0., i=0., o=0, m=None, R=RG, c=(.90, .78, .60), k=1.3),
     dict(n="pale", a=1.72, e=.05, i=2.5, o=20, m=267, R=.0062, c=(.62, .74, .80), k=1.2),
     dict(n="ochre", a=2.75, e=.07, i=-4.0, o=250, m=118, R=.0070, c=(.82, .62, .36), k=1.2),
     dict(n="slate", a=4.1, e=.03, i=3.0, o=100, m=330, R=.0080, c=(.42, .55, .74), k=1.3),
     dict(n="far", a=6.0, e=.10, i=8.0, o=310, m=196, R=.0072, c=(.70, .50, .45), k=1.2),
     dict(n="ash", a=5.1, e=.18, i=-11., o=30, m=30, R=.0052, c=(.66, .62, .56), k=1.0),
     dict(n="rose", a=8.2, e=.12, i=6.0, o=200, m=262, R=.0080, c=(.74, .52, .42), k=1.2),
     dict(n="ice", a=11.0, e=.08, i=-7., o=80, m=95, R=.0086, c=(.60, .70, .76), k=1.2)]
def _kepler(M, e):
    E = M + e * np.sin(M)
    for _ in range(6): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E
def _turn(v, axis, a): a = np.asarray(a)[..., None]; return v * np.cos(a) + np.cross(axis, v) * np.sin(a) + axis * (v @ axis)[..., None] * (1 - np.cos(a))
def planet(k, t, back=0.):
    """-> places (n, 3) of planet k at the times t; back: so many radians earlier on its path"""
    p = P[k]; t = np.atleast_1d(np.asarray(t, float)); m = (gtau(t) if p["m"] is None else np.radians(p["m"]) + (tau(t) - tau(TREF)) * p["a"] ** -1.5) - back; w = np.radians(p["o"]); E = _kepler(m - w, p["e"]); x, y = p["a"] * (np.cos(E) - p["e"]), p["a"] * np.sqrt(1 - p["e"] ** 2) * np.sin(E); c, n = np.cos(w), np.sin(w); q = (x * c - y * n)[:, None] * U + (x * n + y * c)[:, None] * V
    if p["i"]: ax = np.cos(w) * U + np.sin(w) * V; q = _turn(q, ax, np.full(len(q), np.radians(p["i"])))
    return SUNP + S * q + (OFF if p["m"] is None else 0)
# ---------------------------------------------------------------- moons of the giant: distance in radii of the giant, tilt, start, radius (of the giant's), colour
_z = unit(path.POLE); _x = unit(np.cross(_z, [0, 1, 0])); _y = np.cross(_z, _x)
M = [dict(a=3.4, i=.4, m=40, R=.030, c=(.80, .78, .74)), dict(a=4.5, i=-.8, m=205, R=.042, c=(.78, .74, .68)), dict(a=6.3, i=1.1, m=310, R=.038, c=(.70, .66, .62)), dict(a=8.8, i=-.6, m=120, R=.055, c=(.74, .70, .66)), dict(a=13.5, i=1.6, m=255, R=.085, c=(.86, .64, .36)), dict(a=22., i=-7., m=15, R=.050, c=(.52, .50, .50)), dict(a=34., i=14., m=160, R=.045, c=(.46, .42, .40))]
def moon(k, t):
    p = M[k]; t = np.atleast_1d(np.asarray(t, float)); a = np.radians(p["m"]) + mtau(t) * (p["a"] / 4.5) ** -1.5; i = np.radians(p["i"]); u = _x * np.cos(i) + _z * np.sin(i); return planet(2, t) + p["a"] * RG * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * _y)

# ---------------------------------------------------------------- arcs: what a lit ball draws while the shutter is open
def weight(a): return np.clip(1 - a, 0, 1) ** 1.5                                           # the newest light counts most: bright at the head, fading behind
_A = np.linspace(0, 1, 401); _W = np.r_[0, np.cumsum(.5 * (weight(_A[1:]) + weight(_A[:-1])) / 400)]; _W /= _W[-1]
def expo(a): return EXPO * a ** .33                                                         # the outer ones are slow: they get a longer shutter, the inner ones never close their circle
def arc(k, t, R, n):
    """-> places along the line behind planet k, direction, length so far: what it has run while the shutter was open, but as soon as time races at least 16 balls long"""
    p = P[k]; c = gtau if p["m"] is None else tau; run = float(c(t) - c(t - expo(p["a"]))) * p["a"] ** -1.5; need = min(32 * R / (S * p["a"]), 1.6) * float(_ramp(t, *((T0, T0 + .9) if p["m"] is not None else (TG, TG + .7)))); D = (run ** 4 + need ** 4) ** .25
    q = planet(k, t, np.linspace(0, 1, n) * max(D, 1e-7)); g = np.diff(q, axis=0); l = np.linalg.norm(g, axis=1); return q, unit(np.r_[-g, -g[-1:]] + 1e-12 * V), np.r_[0, np.cumsum(l)]
def smear(fn, t, R, n=150, gain=7., EXPO=EXPO):
    """-> places along the arc (n, 3), direction, brightness b (1 = the resting ball), signed lengths; first the head"""
    age = np.linspace(0, 1, n) ** 1.35 * EXPO; q = fn(t - age); d = np.gradient(fn(t - np.linspace(-.01, EXPO + .01, n + 2)), axis=0)[1:-1]; f = (fn(t + .02) - fn(t - .02))[0]; g = q[:-1] - q[1:]; l = np.linalg.norm(g, axis=1); L = np.r_[0, np.cumsum(l)]
    T = np.zeros((n, 3)); T[:-1] = g; T[-1] = g[-1]; bad = np.linalg.norm(T, axis=1) < 1e-9; T[bad] = f if np.linalg.norm(f) > 1e-12 else V; T = unit(T); v = max(L[-1] / EXPO, 1e-9)
    cover = lambda x: np.interp(np.clip((R - x) / v / EXPO, 0, 1), _A, _W) - np.interp(np.clip((-R - x) / v / EXPO, 0, 1), _A, _W)      # part of the light that falls on a point x ahead of the head (behind it: x < 0)
    soft = lambda b: gain * b / (1 + (gain - 1) * b); return q, T, L, (lambda x: soft(cover(x)))

# ---------------------------------------------------------------- comets: closest distance to the sun (in distances of the giant), film second of that moment, where, strength
C = [dict(q=.945, t=37.203, p=118.2, lean=.127, tip=.183, d=1, k=1.9), dict(q=.27, t=36.93, p=-60, lean=-.2, tip=-.5, d=-1, k=.8), dict(q=.476, t=37.773, p=.2, lean=.226, tip=.869, d=-1, k=.8), dict(q=2.53, t=37.80, p=222.5, lean=.03, tip=.005, d=1, k=2.0)]          # chosen so that no two of them ever stand next to each other in the picture (pairs.py: 78 pixels of 1920 at least)
def _axes(p, lean, tip, d):
    """the comet comes closest in direction p of the picture (degrees, as we see it at 37.2 s), leaning towards us; d = 1: it runs to the left round the sun"""
    r, u, b = camera(37.2)[1].T; p = np.radians(p); x = unit(np.cos(p) * r + np.sin(p) * u + lean * b); n = b + tip * (-np.sin(p) * r + np.cos(p) * u); n = unit(n - (n @ x) * x) * d; return x, np.cross(n, x)
def _inpic(t0, x, y, depth): c, A = camera(t0); h = 18 / path.lens(t0) * depth; return c - A[:, 2] * depth + A[:, 0] * x * h + A[:, 1] * y * h * 9 / 16
def _herald(at=(-.566, -.491, .588), t0=35.8, q=.377, phi=76.3, run=.332, part=.458):
    """the comet that comes in under the giant and leads the eye to the sun (found with herald.py). It is on its way before time races, so it has a clock of its own"""
    c = _sum(run * _ramp(_t, 35.1, 35.5) * (1 - _ramp(_t, 36.6, 37.1)) + _rate * (part + (1 - part) * _ramp(_t, 36.95, 37.35))); p = (_inpic(t0, *at) - SUNP) / S; r = np.linalg.norm(p); D = -np.sqrt(r / q - 1); e = unit(p); w = np.array([0, -1., 0]); n0 = unit(w - (w @ e) * e); n = np.cos(np.radians(phi)) * n0 + np.sin(np.radians(phi)) * np.cross(e, n0); nu = 2 * np.arctan(D); x = e * np.cos(nu) - np.cross(n, e) * np.sin(nu)
    return dict(q=q, k=1.5, w=lambda t: .62 - .44 * float(_ramp(t, 36.45, 37.0)), x=x, y=np.cross(n, x), c=c, T=float(np.interp(t0, _t, c)) - np.sqrt(2 * q ** 3) * (D + D ** 3 / 3))
def ctau(k, t): return np.interp(t, _t, C[k]["c"]) if "c" in C[k] else tau(t)               # the clock of comet k
def comet(k, T):
    """-> place, velocity (relative to the sun) at planet times T; a parabola"""
    c = C[k]; T = np.asarray(T, float); q = c["q"]; A = 1.5 * np.sqrt(1 / (2 * q ** 3)) * (T - (c["T"] if "T" in c else tau(c["t"]))); B = np.cbrt(A + np.sqrt(A * A + 1)); u = B - 1 / B; r = q * (1 + u * u); h = np.sqrt(2 * q); co, si = (1 - u * u) / (1 + u * u), 2 * u / (1 + u * u)
    return (r * co)[..., None] * c["x"] + (r * si)[..., None] * c["y"], (-si / h)[..., None] * c["x"] + ((1 + co) / h)[..., None] * c["y"], r
def tail(k, t, ages, betas, steps=48):
    """dust that left the comet `ages` ago (planet time) and is pushed by light with strength beta -> places (na, nb, 3) relative to the sun, distance to the sun at release"""
    T = ctau(k, t); a, b = np.meshgrid(ages, betas, indexing="ij"); p, v, r = comet(k, T - a); h = (a / steps)[..., None]; mu = (1 - b)[..., None]
    acc = lambda p: -mu * p / np.maximum(np.linalg.norm(p, axis=-1, keepdims=True), .03) ** 3
    for _ in range(steps): v = v + .5 * h * acc(p); p = p + h * v; v = v + .5 * h * acc(p)
    return p, r

# ---------------------------------------------------------------- the film's camera, as in stage.camera_matrix, for numbers only
def _rot(a, x):
    a = np.radians(a); c, n = np.cos(a), np.sin(a); m = np.eye(3); i, j = {"X": (1, 2), "Y": (2, 0), "Z": (0, 1)}[x]; m[i, i] = m[j, j] = c; m[i, j] = -n; m[j, i] = n; return m
def camera(t):
    """-> where it stands, its axes as columns (right, up, back)"""
    y, p = path.drift(t); A = _rot(path.TURN.get(PL, 0.), "Y") @ _rot(y, "Z") @ _rot(-p, "X"); return A @ np.array([0, -path.distance(PL, t), 0]), A @ _rot(90, "X") @ _rot(path.roll(t), "Z")
def project(X, t, W=960, H=540):
    """-> pixel x, y, depth, pixels per unit"""
    c, A = camera(t); q = (np.asarray(X) - c) @ A; d = -q[..., 2]; f = path.lens(t) / 36 * W; z = np.where(d > 1e-9, d, np.nan); return W / 2 + q[..., 0] * f / z, H / 2 - q[..., 1] * f / z, d, f / z
C[1] = _herald(); C[2].update(w=lambda t: .52 - .32 * float(_ramp(t, 37.26, 37.71)), g=.45)          # g: strength of the gas tail
for c in C:
    if "p" in c: c["x"], c["y"] = _axes(c["p"], c["lean"], c["tip"], c["d"])
