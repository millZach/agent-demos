"""The tunnel of pop_4: a bubble in the front has burst, and a wet tube of film still joins its two neighbours across the gap. It thins, its water runs to the waist, it becomes a thread with a bead,
breaks (`pinch`), both ends snap back into the walls and the bead flies off as a drop (foam/place.py, drops). One closed skin of water, the same points all the time; its shape is a formula of the time and of where the two walls are now.
PYTHONPATH=lib:foam py/bin/python foam/tunnel.py      prints its size over time"""
import numpy as np
from plan import *
RINGS, ROUND = 150, 56; BEAD = .38                           # mm: radius of the bead
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

class Tunnel:
    def __init__(s, f):
        s.f = f; e = s.e = next(e for e in POPS if e["kind"] == "tunnel"); s.t0, s.t1 = e["t"], e["pinch"]; s.feet = []
        for q in (e["a"], e["b"]):
            F = f.Q[f.key == min(e["of"], q) * 100000 + max(e["of"], q)]; ids = np.unique(F); V = f.V0[ids]; c, N, _ = s._plane(V); d = V - c; d -= (d @ N)[:, None] * N; s.feet.append((f.bind(V * 1e-3), np.linalg.norm(d[f.deg[ids] >= 2], axis=1).min()))
        s.F = [min(max(r - .12, .58), .95) for _, r in s.feet]                              # radius of both feet; the wet seams hide what goes over the edge of the smaller wall
        i = np.arange(RINGS - 1)[:, None] * ROUND + np.arange(ROUND)[None]; j = np.arange(RINGS - 1)[:, None] * ROUND + (np.arange(ROUND) + 1)[None] % ROUND; o = np.stack([i, j, j + ROUND, i + ROUND], -1).reshape(-1, 4); s.Q = np.vstack([o, o[:, ::-1] + RINGS * ROUND]).astype(np.int32)       # outside, then inside turned round
    def _plane(s, V): c = V.mean(0); return c, np.linalg.svd(V - c, full_matrices=False)[2][2], V - c
    def alive(s, t): return s.t0 <= t < s.t1 + .22
    def axis(s, t):
        """the middle line as a function of 0 to 1, and the shape of both walls"""
        g = grown(t); X = [s.f.carry(b, t) * 1e3 for b, _ in s.feet]; (ca, na, da), (cb, nb, db) = [s._plane(x) for x in X]; na = na * np.sign(na @ (cb - ca)); nb = nb * np.sign(nb @ (ca - cb)); L = np.linalg.norm(cb - ca); P = np.array([ca, ca + na * L * .36, cb + nb * L * .36, cb])
        return P, (na, nb), (da, db), L, g
    def radii(s, x, t, L):
        """outside and inside radius (mm) at x (0 to 1 along the tube)"""
        F = s.F[0] + (s.F[1] - s.F[0]) * sm(x); W0 = .92 * min(s.F); u = t - s.t0; tau = np.clip((s.t1 - .012 - t) / (s.t1 - .012 - s.t0), 0, 1); w = W0 * (.80 * tau ** .66 + .20 * np.exp(-u / .05) + .07 * np.exp(-u / .13) * np.sin(44 * u)); far = np.abs(2 * x - 1); thick = .045 + .10 * (1 - tau) ** 1.5 * np.exp(-((x - .5) / .2) ** 2)
        if t < s.t1:
            R = w + (F - w) * (1 - np.sqrt(np.clip(1 - far ** 2.6, 0, 1))); k = float(sm((t - s.t1 + .11) / .11)); z = (x - .5) * L / BEAD; out = np.hypot(R, thick * (1 - .55 * k)) if k else R + thick / 2; bead = k * BEAD * np.sqrt(np.clip(1 - z * z, 0, 1)); out = np.maximum(out, bead) if k else out; inn = R - thick * (.5 + 1.5 * k * np.exp(-((x - .5) / .25) ** 2))
        else:
            v = t - s.t1; tip = .5 * (1 - 2 * BEAD / L) * np.exp(-v / .028) + .02 * np.exp(-v / .07) * np.cos(75 * v) + .004; q = np.clip(np.minimum(x, 1 - x) / max(tip, 1e-3), 0, 1.); R = F * (1 - np.sqrt(np.clip(1 - (1 - q) ** 2.2, 0, 1))) + .07 * np.sqrt(np.clip(1 - q ** 8, 0, 1)); out = np.where(np.minimum(x, 1 - x) < tip, R, 0.); inn = out - .05 - .1 * q
        edge = sm(np.minimum(x, 1 - x) / .05); mid = (out + np.maximum(inn, 0)) / 2; out = mid + (out - mid) * edge; inn = mid + (inn - mid) * edge; return np.maximum(out, 1e-4), np.clip(inn, 5e-5, None)
    def points(s, t):
        """all points in metres, frame of still 1"""
        P, ns, ds, L, g = s.axis(t); x = np.linspace(0, 1, 1601); o, i = s.radii(x, t, L); l = np.r_[0, np.cumsum(np.hypot(np.diff(o), np.diff(x) * L * (.12 + .88 * (o[1:] > 1e-3))))]; x = np.interp(np.linspace(0, l[-1], RINGS), l, x); x[0], x[-1] = 0, 1; o, i = s.radii(x, t, L)
        b = lambda x: np.stack([(1 - x) ** 3, 3 * x * (1 - x) ** 2, 3 * x * x * (1 - x), x ** 3], 1); A = b(x) @ P; T = unit(np.stack([-3 * (1 - x) ** 2, 3 * (1 - x) ** 2 - 6 * x * (1 - x), 6 * x * (1 - x) - 3 * x * x, 3 * x * x], 1) @ P); e1 = unit(np.cross(T, (0, 1., 0))); e2 = np.cross(T, e1); a = np.linspace(0, 2 * np.pi, ROUND, endpoint=False); C, S_ = np.cos(a), np.sin(a); r = []
        lift = []
        for n, d, k in ((ns[0], ds[0], 0), (ns[1], ds[1], -1)):                       # how the wall is curved: a smooth quadratic through its points
            u, v, h = d @ e1[k], d @ e2[k], d @ n; q = lambda u, v: np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1); w = np.exp(-(u * u + v * v) / (1.3 * s.F[k]) ** 2)[:, None]; c = np.linalg.lstsq(q(u, v) * w, h * w[:, 0], rcond=None)[0]; lift.append((n, c, q))
        for R in (o, i):
            u, v = R[:, None] * C, R[:, None] * S_; X = A[:, None] + u[..., None] * e1[:, None] + v[..., None] * e2[:, None]
            for (n, c, q), k in zip(lift, (np.clip(1 - 2 * x, 0, 1), np.clip(2 * x - 1, 0, 1))): X = X + ((q(u, v) @ c) * k[:, None] ** 5)[..., None] * n
            r.append(X.reshape(-1, 3))
        return (np.vstack(r) * 1e-3).astype(np.float32)
    def bead(s): P, *_ = s.axis(s.t1); return np.array([.125, .375, .375, .125]) @ P                   # mm: where the drop starts
if __name__ == "__main__":
    from move import Foam
    at, fw, sx, u, lens = still_camera(); px = lambda P: np.round([1280 + ((P - at) @ sx) / ((P - at) @ fw) * lens / 36 * 2560, 720 - ((P - at) @ u) / ((P - at) @ fw) * lens / 36 * 2560])
    s = Tunnel(Foam()); print("foot radius", np.round(s.F, 2), "of", [round(float(r), 2) for _, r in s.feet], "bead", s.bead().round(2))
    for t in (58.2, 58.25, 58.35, 58.5, 58.6, 58.7, 58.74, 58.78, 58.79, 58.8, 58.82, 58.85, 58.9, 58.98):
        P, n, d, L, g = s.axis(t); X = s.points(t); o, i = s.radii(np.array([0, .1, .3, .5]), t, L); print(f"{t:.2f} long {L:.2f} from px {px(P[0])} depth {P[0][1]:.2f} to {px(P[3])} depth {P[3][1]:.2f}  normals {n[0].round(2)} {n[1].round(2)}  outside {o.round(3)} inside {i.round(3)}  sound {bool(np.isfinite(X).all())}")
