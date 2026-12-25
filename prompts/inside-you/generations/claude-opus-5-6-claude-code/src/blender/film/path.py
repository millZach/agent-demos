"""path.py: the one camera move of the film and the times of everything that happens. Seconds in, film frame G out.
   G: 1 unit = 100 nm, origin on the axis of the twig, x along the twig, z up along the hero spine (same frame as the spine model).
   camera(t) -> dict(pos, target, up, d, fov, aperture). The whole neuron stands in G by p_G = 10 * Rz(-turn) * (p_um - spot)."""
import numpy as np
END = 26.25; FOV = 30.0                                     # vertical angle, 16:9, one lens for the whole film
SPOT, TURN = np.array([230.052, -14.834, 255.391]), np.radians(6.87)
def g(p):  # um in the neuron -> G
    q = np.asarray(p, float) - SPOT; c, s = np.cos(TURN), np.sin(TURN); return 10 * np.stack([c * q[..., 0] + s * q[..., 1], -s * q[..., 0] + c * q[..., 1], q[..., 2]], -1)
FAN = g((8, 0, 150))
# places in G
GAP = np.array([-0.10, -1.40, 16.60])                       # the vesicle that fuses sits above this point of the gap
RECEPTOR = np.array([-0.10, -1.05, 16.46])                  # outer face of the hero spine under the ending: here the messenger binds
HOOK = np.array([-3.85, 0.0, -0.15])                        # hooked crista on the slice (set by the mitochondrion part)
MOTOR = np.array([-3.70, 0.07, 0.21])                        # first pair of motors (set by the mitochondrion part)
#      time   target                       distance  side   height   aperture/distance
KEYS = [(-0.6, FAN + (-260, 0, -150),          9900, -144,   2, .0005),
        (0.0,  FAN + (-130, 0, -150),          9400, -129,   3, .0005),
        (1.25, FAN + (0, 0, -130),             8000,  -96,   6, .0010),
        (2.20, (0, 0, 9),                      2100,  -78,   9, .0060),
        (3.00, (0, 0, 10),                      330,  -64,  12, .0140),
        (3.75, (-.1, -.2, 11.5),                 78,  -50,  13, .0140),
        (4.60, (-.1, -.3, 14.0),                 38,  -32,  11, .0120),
        (5.50, (-.1, -.3, 16.0),                 23,  -17,   8, .0100),
        (6.60, (-.1, -.7, 17.0),                 10,  -10,   5, .0100),
        (7.60, (-.1, -1.30, 16.95),             3.6,   -8,   4, .0120),
        (8.75, (-.1, -1.38, 16.78),             2.0,   -8,   4, .0120),
        (9.70, (-.1, -1.25, 16.64),             1.35,  -9,   5, .0140),
        (10.6, (-.1, -1.05, 16.57),              .84,  -11,  6, .0160),
        (11.5, (-.1, -1.05, 16.53),              .66,  -14,  7, .0170),
        (12.7, (-.1, -.98, 16.50),               .60,  -20,  9, .0180),
        (13.6, (-.1, -.80, 16.44),               .80,  -28, 11, .0180),
        (14.4, (-.1, -.30, 15.9),               2.4,   -38, 12, .0150),
        (15.2, (-.1, -.2, 13.0),                 9.0,  -52, 12, .0120),
        (16.1, (0, 0, 6.0),                     22.0,  -70, 11, .0100),
        (17.25, (0, 0, .8),                     29.0,  -84,  8, .0080),
        (18.75, (-.2, 0, .2),                   24.0,  -89,  3, .0060),
        (19.75, (-1.2, 0, .3),                  18.0,  -90,  0, .0040),
        (21.25, HOOK,                            4.2,  -90,  0, .0060),
        (22.50, HOOK * .5 + MOTOR * .5,          1.9,  -62, 12, .0140),
        (23.75, MOTOR,                           1.15, -35, 18, .0220),
        (25.00, MOTOR + (.18, .05, .02),         1.00, -27, 17, .0240),
        (26.25, MOTOR + (.40, .10, .04),          .95, -20, 15, .0240),
        (26.90, MOTOR + (.52, .12, .05),          .94, -17, 14, .0240)]
RATE = 480; _T = np.arange(KEYS[0][0], KEYS[-1][0], 1 / RATE); _k = None
def _table():
    """d, angles: smooth curve through the keys. Target: moves in step with the zoom, so that the place we fly to stays put on screen."""
    global _k
    from numpy import array as A
    t = A([k[0] for k in KEYS]); P = A([np.asarray(k[1], float) for k in KEYS]); d = np.log(A([k[2] for k in KEYS], float)); a = A([k[3:6] for k in KEYS], float); a[:, 2] = np.log(a[:, 2])
    def hermite(y):                                          # monotone cubic: no overshoot between keys
        h = np.diff(t); s = np.diff(y) / h; m = np.zeros_like(y); m[0], m[-1] = s[0], s[-1]
        for i in range(1, len(y) - 1): m[i] = 0 if s[i - 1] * s[i] <= 0 else (h[i - 1] + h[i]) * 3 / ((2 * h[i] + h[i - 1]) / s[i - 1] + (h[i] + 2 * h[i - 1]) / s[i])
        i = np.clip(np.searchsorted(t, _T, 'right') - 1, 0, len(h) - 1); u = (_T - t[i]) / h[i]; return y[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)
    def soft(y, s):                                          # rounds the corners of the speed, in time
        n = int(4 * s * RATE); w = np.exp(-.5 * (np.arange(-n, n + 1) / (s * RATE)) ** 2); w /= w.sum(); return np.convolve(np.pad(y, n, mode='reflect', reflect_type='odd'), w, 'valid')
    D = np.exp(soft(hermite(d), .16)); ang = [soft(hermite(a[:, j]), .18) for j in range(3)]; w = np.zeros((len(_T), 3)); hd = np.exp(hermite(d))
    i = np.clip(np.searchsorted(t, _T, 'right') - 1, 0, len(t) - 2); u = (_T - t[i]) / np.diff(t)[i]; r = np.exp(d[i + 1] - d[i]); lin = u; e = np.exp(d)
    z = np.where(np.abs(np.log(r)) > .25, (hd - e[i]) / np.where(np.abs(e[i + 1] - e[i]) > 1e-9, e[i + 1] - e[i], 1), lin); X = P[i] * (1 - z[:, None]) + P[i + 1] * z[:, None]
    X = np.stack([soft(X[:, j], .16) for j in range(3)], 1); _k = (X, D, *ang)
def camera(t):
    if _k is None: _table()
    X, D, az, el, ap = _k; f = (np.clip(t, _T[0], _T[-2]) - _T[0]) * RATE; i = int(f); f -= i; m = lambda y: y[i] * (1 - f) + y[i + 1] * f
    T, d, a, e = m(X), float(np.exp(m(np.log(D)))), np.radians(m(az)), np.radians(m(el)); v = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)]); return dict(pos=T + v * d, target=T, up=(0, 0, 1), d=d, fov=FOV, aperture=float(np.exp(m(ap))))
def ease(t, a, b): u = np.clip((t - a) / (b - a), 0, 1); return u * u * u * (u * (6 * u - 15) + 10)
# ---- what happens when (seconds) ----
def section(t): """Plane x = value: hero spine, ending and glia in front of it (larger x) are gone."""; return 9.0 + (-0.10 - 9.0) * ease(t, 5.35, 6.55)
def wall(t): """The near wall of the branch: everything of the twig (membrane, cytosol) with y < value is gone."""; return -6.5 + (0.0 + 6.5) * ease(t, 15.60, 17.90)
def slice_(t): """Plane y = value through the mitochondrion, from its near flank to its long axis."""; return -3.2 + (0.0 + 3.2) * ease(t, 18.55, 19.75)
def grey(t): """1 while the slice is a grey micrograph."""; return ease(t, 19.45, 19.95) * (1 - ease(t, 21.05, 21.95))
FUSION, GATE = 8.75, 11.50
MESSENGER, ION = (.97, .90, .50), (.45, .78, .95)            # colours of the small things that two scenes share
# which scene draws which seconds; where two overlap, the picture dissolves
SCENES = dict(fan=(0.0, 4.60), spine=(4.20, 10.70), membrane=(10.20, 14.60), branch=(14.10, 26.25))
def weight(name, t):
    o = list(SCENES); i = o.index(name); a, b = SCENES[name]; w = 1.0
    if i: w *= ease(t, a, SCENES[o[i - 1]][1])
    if i < len(o) - 1: w = min(w, 1.0) if t < SCENES[o[i + 1]][0] else w * (1 - ease(t, SCENES[o[i + 1]][0], b))
    return float(w)
if __name__ == '__main__':
    for t in np.arange(0, 26.3, .5):
        c, q = camera(t), camera(t + .05); rate = np.log(q['d'] / c['d']) / .05; a = c['pos'] - c['target']; b = q['pos'] - q['target']; turn = np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))) / .05
        pan = np.linalg.norm(q['target'] - c['target'] ) / .05 / c['d']; print(f"{t:5.2f} d {c['d']:9.2f} frame height {c['d'] * .536:8.2f} zoom {rate:6.2f}/s turn {turn:5.1f} deg/s pan {pan:5.2f} d/s target {c['target'].round(2)}")
