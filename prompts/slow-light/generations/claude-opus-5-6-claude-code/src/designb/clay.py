"""Clay pictures of the giants: the ground, the light, and the giants builder's body (giant/cache/body_<level>.npz) on a pose (Body) or on a baked movement (Baked). Used by film.py and see.py; runs on the rented machine."""
import math, pathlib, sys
import numpy as np
SOFT = True                                                    # the wider joints of the feet (footskin.py), until the body file has them itself
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "designb"), str(ROOT / "giant"), str(ROOT)]
hills = lambda x, y: .10 * np.sin(x * .55 + 1) + .09 * np.sin(y * .43) + .05 * np.sin(x * 1.3 + y * 1.1)
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def rough(x, y, seed=0):
    """Uneven tone, so that one sees at once whether a foot slides."""
    r = np.random.default_rng(seed); o = 0 * x
    for f in (.7, 1.3, 2.4, 4.4, 7.9, 13.0): a, b = r.uniform(0, 6.28, 2); c, s = math.cos(a), math.sin(a); u, v = x * c + y * s, y * c - x * s; o = o + np.sin(u * f + 1.7 * np.sin(v * f * .7 + b)) * np.sin(v * f * 1.1 + 1.3 * np.sin(u * f * .6 + a)) / (1 + .12 * f)
    return o
def land(cx, cy, h):
    """The ground, fine near the animal, coarse far away."""
    q = [0.0]
    while q[-1] < 260: q.append(q[-1] + max(.13, .13 + .06 * (q[-1] - 14)))
    q = np.array(q); q = np.r_[-q[:0:-1], q]; x, y = np.meshgrid(cx + q, cy + q); n, m = x.shape; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); k = (i * m + j).ravel(); far = np.exp(-(np.hypot(x - cx, y - cy) / 45) ** 2); V = np.stack([x, y, h(x, y) * far], -1).reshape(-1, 3); c = np.clip(.150 + far * (.035 * rough(x, y) + .045 * (rough(x * 2.2, y * 2.2, 5) > 1.05)), .05, .3).ravel(); return V, np.stack([k, k + 1, k + m + 1, k + m], 1), c
class Stage:
    """Camera, sun and ground stand still: they are worked out once, then every picture only adds the animal."""
    def __init__(s, cam, ground, sun, ss=2, sky=16, sun_power=1.75, sky_power=.52, back=(.56, .58, .60)):
        import quick as Q
        s.Q, s.cam, s.ss = Q, cam, ss; s.P, s.N, s.C, s.Z, _ = s.lay([ground], None); s.d = Q.unit(cam["R"][2] + ((np.arange(cam["w"] * ss) + .5 - cam["w"] * ss / 2) / (cam["s"] * ss))[None, :, None] * cam["R"][0] + ((cam["h"] * ss / 2 - np.arange(cam["h"] * ss) - .5) / (cam["s"] * ss))[:, None, None] * cam["R"][1])[..., 2]; s.miss = s.Z <= 0
        s.back = np.array(back) * (1 - .35 * np.clip((s.d + .25) * 1.2, 0, 1)[..., None]); s.fog = np.exp(-(np.linalg.norm(s.P - cam["o"], axis=2) / 110) ** 2)[..., None]; s.fog[s.miss] = 0; sun = Q.unit(np.asarray(sun, float)); s.lights = [(sun, np.array([1.0, .93, .84]) * sun_power, 2200)] + [(d, np.array([.92, .97, 1.0]) * sky_power * 2 / sky, 420) for d in Q._dome(sky)]
    def lay(s, M, Z0):
        Q = s.Q; V, T, N, C = Q._join(M); W, H = s.cam["w"] * s.ss, s.cam["h"] * s.ss; Z, ID, BC = Q._raster(np.nan_to_num(Q._project(s.cam, V, s.ss), nan=-1e9), T, W, H, True); hit = ID >= 0 if Z0 is None else (ID >= 0) & (Z > Z0)
        P, Nn, col = (np.full((H, W, 3), -1e6), np.zeros((H, W, 3)), np.zeros((H, W, 3))) if Z0 is None else (s.P.copy(), s.N.copy(), s.C.copy()); t = T[ID[hit]]; u, v = BC[hit][:, :1], BC[hit][:, 1:]; w = 1 - u - v; mix = lambda A: A[t[:, 0]] * w + A[t[:, 1]] * u + A[t[:, 2]] * v; P[hit] = mix(V); Nn[hit] = Q.unit(mix(N)); col[hit] = mix(C); return P, Nn, col, Z, (V, T, hit)
    def shoot(s, M):
        import cv2
        Q = s.Q; P, N, C, Z, (V, T, hit) = s.lay(M, s.Z); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; rad = float(np.linalg.norm(hi - lo)) / 2; out = np.zeros_like(P)
        for d, p, sz in s.lights: c = Q.ortho(mid, -d, rad * 2.05, sz, sz); S, _, _ = Q._raster(Q._project(c, V), T, sz, sz, False); Q._light(P, N, C, d, c["R"], c["o"], c["s"], sz, S, p, 2.2 * rad * 2.05 / sz if sz < 1000 else .02, out)
        f = np.where(hit[..., None], 1.0, s.fog); out = out * f + s.back * (1 - f); x = cv2.resize(out, (s.cam["w"], s.cam["h"]), interpolation=cv2.INTER_AREA) * .95; return (np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
class Body:
    def __init__(s, level="mid"):
        z = np.load(ROOT / "giant" / "cache" / f"body_{level}.npz"); s.z = {k: z[k] for k in z.files}; s.names = [str(n) for n in s.z["bones"]]; z = s.z
        if SOFT: import footskin, reacher; z["W"], z["w"] = footskin.soft_feet(z["V"], z["W"], z["w"], s.names, reacher.Reacher())
        s.V, s.F, s.N = z["V"].astype(float), z["F"], z["N"].astype(float); g = lambda *n: sum((z["w"] * (z["W"] == s.names.index(i))).sum(1) for i in n); x, y, h = s.V.T; trunk = g("root", "loin", "chest")
        s.rib = trunk * np.exp(-((y - .3) / 1.3) ** 2) * smooth((h - 2.4) / .5) * np.abs(s.N[:, 0]); s.belly = trunk * smooth((3.7 - h) / 1.2) * np.exp(-((y + .1) / 1.25) ** 2); s.neck = np.zeros(len(x)); s.front = np.zeros(len(x))
        import reacher; R = s.R = reacher.Reacher(); J = np.array([R.rig.b[n]["head"] for n in R.neck] + [R.rig.b["head"]["head"]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))]; t = np.linspace(0, 1, 200); Q = np.stack([np.interp(t * L[-1], L, J[:, c]) for c in range(3)], 1); from scipy.spatial import cKDTree; d, i = cKDTree(Q).query(s.V); s.along = t[i]; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.cross(T, (1, 0, 0)); n = np.where((n @ (0, 1, -.3))[:, None] > 0, n, -n); s.front = g(*R.neck) * smooth(((s.V - Q[i]) * n[i]).sum(1) / np.maximum(d, .05) * 1.6 - .5)
        s.tone = np.where(z["part"] == 3, .030, np.where(z["part"] == 6, .05, .135)); s.b = R.rig.b
    def meshes(s, P):
        z = s.z; M = np.array([P.D[n][:3] for n in s.names]); so = P.soft; V = s.V + s.N * (.030 * so["breath"] * s.rib)[:, None]; gp, gh = so["gulp"]; V = V + s.N * (gh * 1.3 * np.exp(-((s.along - gp) / .035) ** 2) * s.front)[:, None]; put = lambda V, W, w: np.einsum("nkij,nj->ni", M[W] * w[..., None, None], np.c_[V, np.ones(len(V))])
        A = put(V, z["W"], z["w"]) + s.belly[:, None] * np.asarray(so["belly"]); out = [(P.world(A), s.F, s.tone)]
        import reacher as rc
        for n, sd in (("L", -1), ("R", 1)):
            E = z[f"ear{n}_V"].astype(float); b = math.radians(30); o = rc.X * sd * math.cos(b) - rc.FH * math.sin(b); u = rc.UH - rc.FH * .10; u = u / np.linalg.norm(u); q = E - rc.H(.27 * sd, .10, .055); r = q @ o, q @ u; an = np.arctan2(r[1], r[0]); l = np.hypot(*r); k = 1 - .62 * so["fan"][n]; a1 = math.radians(24) + (an - math.radians(24)) * k; E = E + ((np.cos(a1) - np.cos(an)) * l)[:, None] * o + ((np.sin(a1) - np.sin(an)) * l)[:, None] * u; out.append((P.world(put(E, z[f"ear{n}_W"], z[f"ear{n}_w"])), z[f"ear{n}_F"], .10))
        for e, n in zip(z["eyes"], "LR"):
            c, r, d = e[:3].astype(float), float(e[3]), e[4:7].astype(float); import reacher; B, F, D = reacher.ball(c, r, 60); q = D @ (d / np.linalg.norm(d)); col = np.where((q > .70)[:, None], [[.30, .13, .02]], [[.012, .010, .009]]); col = np.where((q > .955)[:, None], .004, col); m = P.D["eye" + n]; out.append((P.world(B @ m[:3, :3].T + m[:3, 3]), F, col))
        return out
def bend(V, lips_z, pull):
    """The stalk leans towards the animal: nothing at the foot, most at the lips and above; the top follows a little late. pull(late) = metres at the lips so many seconds ago."""
    z = np.clip(V[:, 2] / lips_z, 0, 1.4); late = np.linspace(0, .5, 6); p = np.interp(np.clip((V[:, 2] - lips_z) * .16, 0, .5), late, [pull(q) for q in late]); d = p * np.where(z < 1, z ** 2.1, 1 + 1.7 * (z - 1)); V = V.copy(); V[:, 1] -= d; V[:, 2] -= .5 * d ** 2 / 3.0; return V
def light(cam, left=40, up=36):
    f = cam["R"][2] * (1, 1, 0); f = f / np.linalg.norm(f); r = cam["R"][0]; l, u = math.radians(left), math.radians(up); v = (-f * math.cos(l) - r * math.sin(l)) * math.cos(u) + np.array([0, 0, math.sin(u)]); return v / np.linalg.norm(v)
class Baked:
    """A baked movement with the body on it. meshes(t): all of it at its own time t. meshes(t, eye): as one at `eye` sees it at film time t; light goes 4 m/s, so every point has its own time."""
    bodies = {}; ONE = True                                    # ONE: each foot is seen at one moment (feet_time.py)
    def __init__(s, name, level="mid"):
        z = np.load(ROOT / "designb" / "moves" / f"{name}.npz"); s.name, s.te, s.M, s.size, s.place, s.d = name, z["te"].astype(float), z["M"], float(z["size"]), z["place"], {str(n): v.astype(float) for n, v in zip(z["drive_names"], z["drive"].T)}
        if level not in Baked.bodies: Baked.bodies[level] = Body(level)
        s.B = Baked.bodies[level]; assert [str(n) for n in z["bones"]] == s.B.names
    def _q(s, te): q = np.clip((np.asarray(te, float) - s.te[0]) * 30, 0, len(s.te) - 1.001); i = q.astype(int); return i, q - i
    def put(s, V, W, w, te):
        i, f = s._q(te); v = np.c_[V, np.ones(len(V))]
        if np.ndim(te) == 0: M = s.M[i] * (1 - f) + s.M[i + 1] * f; return np.einsum("nkij,nk,nj->ni", M[W], w, v, optimize=True)
        go = lambda i: np.einsum("nkij,nk,nj->ni", s.M[i[:, None], W], w, v, optimize=True); return go(i) * (1 - f)[:, None] + go(i + 1) * f[:, None]
    def drive(s, n, te): return np.interp(te, s.te, s.d[n])
    def bone(s, n, p, te): i, f = s._q(te); M = s.M[i, s.B.names.index(n)] * (1 - f) + s.M[i + 1, s.B.names.index(n)] * f; return M[:, :3] @ np.asarray(p, float) + M[:, 3]
    def seen(s, V, W, w, t, eye, rounds=5):
        """Points and the own time of each."""
        if eye is None: return s.put(V, W, w, t), t
        c = s.place[s._q(t - 5)[0], :3]; te = np.full(len(V), t - np.linalg.norm(c - eye) / 4)
        for _ in range(rounds): A = s.put(V, W, w, te); te = t - np.linalg.norm(A - eye, axis=1) / 4
        return A, te
    def meshes(s, t, eye=None):
        import reacher as rc, feet_time
        B = s.B; z = B.z; dr = lambda n: s.drive(n, te); A, te = s.seen(B.V, z["W"], z["w"], t, eye); te = feet_time.as_one(te, B.V, z["W"], z["w"], B.names, B.R) if s.ONE and eye is not None else te; V = B.V + B.N * (.030 * dr("breath") * B.rib)[:, None]; V = V + B.N * (dr("gulp_height") * 1.3 * np.exp(-((B.along - (1 - dr("gulp"))) / .035) ** 2) * B.front)[:, None]; A = s.put(V, z["W"], z["w"], te); h = math.radians(float(np.interp(np.mean(te), s.te, s.place[:, 3]))); b = np.stack([np.broadcast_to(dr("belly_" + c), len(V)) for c in "xyz"], 1) * s.size * B.belly[:, None]
        A = A + np.stack([b[:, 0] * math.cos(h) + b[:, 1] * math.sin(h), b[:, 1] * math.cos(h) - b[:, 0] * math.sin(h), b[:, 2]], 1); out = [(A, B.F, B.tone)]
        for n, sd in (("L", -1), ("R", 1)):
            E, W, w = z[f"ear{n}_V"].astype(float), z[f"ear{n}_W"], z[f"ear{n}_w"]; _, te = s.seen(E, W, w, t, eye, 3); b = math.radians(30); o = rc.X * sd * math.cos(b) - rc.FH * math.sin(b); u = rc.UH - rc.FH * .10; u = u / np.linalg.norm(u); q = E - rc.H(.27 * sd, .10, .055); r = q @ o, q @ u; an = np.arctan2(r[1], r[0]); l = np.hypot(*r); k = 1 - .62 * dr("fan" + n); a1 = math.radians(24) + (an - math.radians(24)) * k; E = E + ((np.cos(a1) - np.cos(an)) * l)[:, None] * o + ((np.sin(a1) - np.sin(an)) * l)[:, None] * u; out.append((s.put(E, W, w, te), z[f"ear{n}_F"], .10))
        for e, n in zip(z["eyes"], "LR"):
            c, r, d = e[:3].astype(float), float(e[3]), e[4:7].astype(float); V, F, D = rc.ball(c, r, 40); q = D @ (d / np.linalg.norm(d)); col = np.where((q > .70)[:, None], [[.30, .13, .02]], [[.012, .010, .009]]); col = np.where((q > .955)[:, None], .004, col); W = np.full((len(V), 1), B.names.index("eye" + n)); out.append((s.seen(V, W, np.ones((len(V), 1)), t, eye, 3)[0], F, col))
        return out
