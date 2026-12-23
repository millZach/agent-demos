"""Where every small thing is, as a function of its own time. Plain numpy, no Blender. Metres, seconds.
Paths are tables: 60 places a second from T0 to T1, made once from fixed seeds, read with a smooth curve. Same time, same place, always.
A path can be written down as it should be SEEN (film second, place in the 1920x1080 picture, distance): own() turns that into where and when the thing really was."""
import math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
for q in (str(ROOT / "src"), str(ROOT)):
    if q not in sys.path: sys.path.insert(0, q)
import world, plan
C, FS, T0, T1 = world.C, 60.0, -14.0, 27.0
TT = np.arange(int(round((T1 - T0) * FS)) + 1) / FS + T0
F = 960.0                                              # pixels per unit of slope: 1920 wide, 18 mm lens on 36 mm
WIND = np.array([.16, -1.25, .0])                      # light air from the mountains into our face
def eye_at(t):
    """Eye position, yaw, tilt at film time t, from the plan (which reads take/path.py)."""
    e = plan.eye(t); return np.asarray(e[0], float), float(e[1]), float(e[2])
_ref = []
def ref_at(t):
    """The same without glances, steps and breathing: what the SEEN paths are written against, so that no flyer copies our head."""
    if not _ref:
        T = np.arange(-6, 27.01, .1); A = np.array([np.r_[eye_at(x)[0], eye_at(x)[1:]] for x in T]); w = np.exp(-(np.arange(-20, 21) * .1 / .55) ** 2 / 2); w /= w.sum(); _ref.extend([T, np.stack([np.convolve(np.pad(a, 20, mode="edge"), w, "valid") for a in A.T], 1)])
    q = np.array([np.interp(t, _ref[0], _ref[1][:, i]) for i in range(5)]); return q[:3], q[3], q[4]
def axes(yaw, tilt):
    """Right, up and forward of the view."""
    y, t = math.radians(yaw), math.radians(tilt); f = np.array([math.sin(y) * math.cos(t), math.cos(y) * math.cos(t), -math.sin(t)]); r = np.array([math.cos(y), -math.sin(y), 0]); return r, np.cross(r, f), f
def ray(t, sx, sy, still=False):
    e, y, k = (np.array(world.EYE, float), 0.0, 10.5) if still else ref_at(t); r, u, f = axes(y, k); d = f + r * (sx - 960) / F + u * (540 - sy) / F; return e, d / np.linalg.norm(d)
def screen(P, t):
    """Where points (n,3) land in the picture at film time t: x, y in pixels, depth."""
    e, y, k = eye_at(t); r, u, f = axes(y, k); D = np.asarray(P, float) - e; z = D @ f; return 960 + F * (D @ r) / z, 540 - F * (D @ u) / z, z
def own(seen):
    """Seen knots (film second, x px, y px, distance) to own knots (own second, x, y, z). A fifth entry "still" means: as placed in the opening still's fixed view."""
    o = []
    for t, sx, sy, d, *q in seen: e, r = ray(t, sx, sy, bool(q)); o.append((t - d / C, *(e + r * d)))
    return np.array(o)
def path_of(knots):
    """Mixed knots to own knots (own second, x, y, z), in order of their own time:
      ("d", film second, degrees to the right, degrees up, metres)   seen from our eye in that direction, whatever we look at
      ("w", own second, x, y, z)                                     a place in the world"""
    o = []
    for k in knots:
        if k[0] == "w": o.append(k[1:]); continue
        _, t, yaw, up, d = k; e = ref_at(t)[0]; o.append((t - d / C, *(e + axes(yaw, -up)[2] * d)))
    return np.array(sorted(o), float)
def spline(tk, Pk, t):
    """Smooth curve through knots, straight on beyond the ends."""
    tk, Pk = np.asarray(tk, float), np.asarray(Pk, float); n = len(tk)
    if n == 1: return np.repeat(Pk, len(t), 0)
    h = np.diff(tk); s = np.diff(Pk, axis=0) / h[:, None]; A = np.zeros((n, n)); b = np.zeros((n, Pk.shape[1])); A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1): A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; b[i] = 6 * (s[i] - s[i - 1])
    m = np.linalg.solve(A, b); i = np.clip(np.searchsorted(tk, t) - 1, 0, n - 2); u = np.clip(t, tk[0], tk[-1]); a, c = (tk[i + 1] - u) / h[i], (u - tk[i]) / h[i]; a, c, hh = a[:, None], c[:, None], h[i][:, None]
    P = a * Pk[i] + c * Pk[i + 1] + ((a ** 3 - a) * m[i] + (c ** 3 - c) * m[i + 1]) * hh ** 2 / 6; v0 = s[0] - h[0] * (2 * m[0] + m[1]) / 6; v1 = s[-1] + h[-1] * (m[-2] + 2 * m[-1]) / 6
    return P + np.where(t < tk[0], t - tk[0], 0)[:, None] * v0 + np.where(t > tk[-1], t - tk[-1], 0)[:, None] * v1
def wobble(r, amp, lo=.3, hi=3.5, n=9, fall=1.15, t=TT):
    """Smooth unrest that never repeats inside the film: (len(t), 3)."""
    f = np.geomspace(lo, hi, n) * r.uniform(.85, 1.15, (3, n)); a = (lo / f) ** fall * r.uniform(.6, 1.3, (3, n)); a /= np.sqrt((a ** 2).sum(1, keepdims=True) / 2); p = r.uniform(0, 6.283, (3, n)); return np.stack([(a[k, :, None] * np.sin(6.283 * f[k, :, None] * t + p[k, :, None])).sum(0) for k in range(3)], 1) * np.asarray(amp) / 1.0
def smooth(x, a=0.0, b=1.0): x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def blur(P, sec):
    """Running mean of a table along time."""
    k = max(1, int(sec * FS)); w = np.hanning(k + 2)[1:-1]; w /= w.sum(); q = np.concatenate([np.repeat(P[:1], k, 0), P, np.repeat(P[-1:], k, 0)]); return np.stack([np.convolve(q[:, i], w, "same") for i in range(P.shape[1])], 1)[k:-k]
class Table:
    """n paths of the same length. at(own times) reads each path at its own time."""
    def __init__(s, P): s.P = np.asarray(P, "f4"); s.n = len(s.P)
    def at(s, tau, who=None):
        who = np.arange(s.n) if who is None else who; x = np.clip((np.asarray(tau, float) - T0) * FS, 1, s.P.shape[1] - 3.001); i = x.astype(int); f = (x - i)[..., None]; p0, p1, p2, p3 = (s.P[who, i + k].astype(float) for k in (-1, 0, 1, 2)); return p1 + .5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)))
def seen(pos, t, eye, n, steps=9):
    """Own time at which light left each thing to be here now. pos(tau) -> (n, 3)."""
    eye = np.asarray(eye, float); tau = np.full(n, float(t)); tau -= np.linalg.norm(pos(tau) - eye, axis=1) / C
    for _ in range(steps):
        d = np.linalg.norm(pos(tau) - eye, axis=1); d2 = np.linalg.norm(pos(tau + 1e-2) - eye, axis=1); g = np.clip(1 + (d2 - d) / (1e-2 * C), .15, 4); tau -= np.clip((tau + d / C - t) / g, -1, 1)
    return tau
SUN = world.sun_travel(world.SUN_NOW)
def shade_time(pos, ground, t, eye, n, steps=9):
    """Own time at which a thing must be posed to cast the shadow seen now. ground(x, y) -> height below it. Also gives the shadow's place."""
    eye = np.asarray(eye, float); tau = np.full(n, float(t))
    for _ in range(steps):
        P = pos(tau); G = P.copy()
        for _ in range(3): k = np.maximum(P[:, 2] - ground(G[:, 0], G[:, 1]), 0) / -SUN[2]; G = P + SUN * k[:, None]
        tau = .35 * tau + .65 * (t - (np.linalg.norm(G - eye, axis=1) + k) / C)
    return tau, G
def upright(P, lean=2.2, wind=None, most=.8, soft=.18):
    """For each path (m,3) table: which way is up for something that hangs from its own lift. Leans with every push and into the air it moves through."""
    v = blur(np.gradient(P, 1 / FS, axis=0), soft); a = blur(np.gradient(v, 1 / FS, axis=0), soft); w = v - (WIND if wind is None else wind); u = a + lean * w; h = np.linalg.norm(u[:, :2], axis=1, keepdims=True); u[:, :2] *= np.minimum(1, most * 9.8 / np.maximum(h, 1e-6)); u[:, 2] = 9.8 + .5 * a[:, 2]; return u / np.linalg.norm(u, axis=1, keepdims=True), v
