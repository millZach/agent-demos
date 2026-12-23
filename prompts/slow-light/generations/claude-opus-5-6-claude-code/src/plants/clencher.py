"""Clenchers: ground-hugging clumps of thick jointed fingers that shut like a fist. Plain numpy; the poses come from clench_solve.py.
clencher(i, c, q)  clump i (0..7) shut by c (0 open .. 1 clenched) with detail q (NEAR, HALF, MID, FAR). Same points for every c.
A finger has two sides: a back like old root, dull and cracked, and a soft rust-coloured inside. Open, the insides lie to the light; shut, only the backs show.
Materials: 0 finger, 1 crown, 2 hair, 3 dead finger, 4 the clay it pushes up."""
import numpy as np, pathlib
from .geo import *
_Z = None
def data(i):
    global _Z
    if _Z is None: z = np.load(pathlib.Path(__file__).parent / "cache" / "clench.npz"); _Z = {k: z[k] for k in z.files}
    return {k: _Z[f"{i}_{k}"] for k in ("lines", "r0", "L", "dead", "whorl", "rc", "hc", "joints", "par", "node", "sink", "way", "part")} | dict(stages=_Z["stages"])
COUNT, SWELL = 8, .08
HALVES = {18: [0, .42, .85, 1.25, 1.55, 1.80, 2.01, 2.24, 2.64, np.pi], 8: [0, .95, 1.74, 2.08, np.pi]}; ROUND = {n: np.array(h + [2 * np.pi - a for a in h[-2:0:-1]]) for n, h in HALVES.items()}          # closer together where the back ends and the inside begins
NEAR, HALF, MID, FAR = dict(name="near", nu=18, rows=17, hair=True, joint=(-.045, -.028, -.014, -.004, .006, .018, .036), hub=(40, 12), clay=(6, 5), crumbs=1), dict(name="near", nu=8, rows=6, hair=False, joint=(-.026, .002, .028), hub=(18, 5), clay=(3, 3), crumbs=0), dict(name="mid"), dict(name="far")

def at_stage(d, c):
    """Finger lines at any clench value: straight between the solved stages."""
    s, X = d["stages"], d["lines"]; k = int(np.clip(np.searchsorted(s, c) - 1, 0, len(s) - 2)); f = np.clip((c - s[k]) / (s[k + 1] - s[k]), 0, 1); return X[k] * (1 - f) + X[k + 1] * f

def finger(line, r, L, joints, dead, seed, q, back=None, start=0.0, split=None, part=0):
    """One finger: straight pieces between swollen knuckles, a cracked back that ends in a lip, a soft pad under every piece. back: which way its back looks at the foot. start: where on its mother a fork begins.
    split: where it forks itself. Returns the meshes and a function that gives the direction of the back along it."""
    A = ROUND[q["nu"]]; nu = len(A); J = [j for j in joints if 0 < j < .95]; s = np.unique(np.round(np.concatenate([np.linspace(0, .95, q["rows"])] + [j + np.array(q["joint"]) for j in J] + [[.972, .989, 1.0]]), 5)); s = s[(s >= 0) & (s <= 1)]; n = len(s); C = spline(line, 90); C = resample(C, n, s)
    if back is None: b = unit(C[1] - C[0]); out = unit(np.array([line[0, 0], line[0, 1], 0]) + 1e-6); a = np.arctan2(b @ out, b[2]); back = np.cos(a) * out - np.sin(a) * np.array([0, 0, 1.0])
    T, U, V = fr = frames(C, back); z = s[:, None]; side = np.abs(np.angle(np.exp(1j * A))); vent = .5 - .5 * np.cos(A); dors = 1 - vent; rg = np.random.default_rng(seed); k = L / r
    sec = (np.abs(np.cos(A) / .88) ** 2.6 + np.abs(np.sin(A) / (1 + .20 * vent)) ** 2.6) ** (-1 / 2.6) + .10 * np.exp(-((side - 1.78) / .17) ** 2) - .14 * np.exp(-((side - 2.02) / .12) ** 2) - .10 * np.exp(-((side - np.pi) / .28) ** 2) + .09 * np.exp(-(side / .30) ** 2)          # a low keel along the back
    E = np.concatenate([[0], J, [1.0]]); e = np.clip(np.searchsorted(E, s, side="right") - 1, 0, len(E) - 2); u = (s - E[e]) / (E[e + 1] - E[e]); pad = np.sin(np.pi * np.clip(u, 0, 1)) ** .6; near = np.array([np.abs(z[:, 0] - j) for j in J]).min(0) if J else 9 * np.ones(n); knot = np.exp(-(near * k / .70) ** 2)[:, None]; fold = np.exp(-(near * k / .24) ** 2)[:, None]; size = np.interp(near, [0, 1], [1, 1])
    prof = np.interp(s, [0, .05, .35, .6, .85, .93, .965, .988, 1], [1.14, 1.04, .89, .72, .51, .42, .36, .23, .03] if start == 0 else [.92, .96, .88, .74, .55, .46, .39, .25, .03]) ** rg.uniform(.85, 1.25); prof = prof * np.interp(s, [0, .55, .93, 1], [1, .80, .62, .7]) if part == 2 else prof; prof = prof * (1 + .15 * n1(s * 3.3, seed, 2))
    if split is not None: prof = prof * (1 - .15 * ss(split - .04, split + .10, s) + .13 * np.exp(-((s - split - .03) / .05) ** 2))
    g = np.repeat(sec[None], n, 0) * (1 + knot * (.52 * dors ** .7 + .06 * vent)[None] - .17 * (pad[:, None] * dors[None]) + .13 * (pad[:, None] - .7) * vent[None] - .20 * fold * vent[None] ** 1.5 - .09 * fold * dors[None]); rough = dors ** .5
    g += .15 * around(A, z * k * .20, seed, 3, 2.6) * rough[None] + .06 * around(A, z * k * 1.2, seed + 8, 2, 4.2) * rough[None] + .035 * around(A, z * k * .5, seed + 3, 2, 1.4)
    if dead: g *= .78 + .36 * around(A, z * k * .16, seed + 5, 3, 1.6)
    R = r * prof[:, None] * np.maximum(g, .2); m = tube(C, R, nu, mat=3 if dead else 0, caps=(False, True), frame=fr, th=A, a=dict(up=start + s * (1 - start), crease=np.repeat(np.clip(.30 * knot + .75 * fold * (.55 + .45 * np.sin(seed * 1.7 + 9.1 * z)), 0, 1), nu, 1), vent=np.repeat(vent[None], n, 0), rnd=np.full(n, (seed * .61803) % 1))); hs = []
    if not dead and q["hair"]:                      # a ragged fringe where the back ends, and stubble on the back
        kk = max(4, int(L / .0060)); kb = max(4, int(L / .0042)); sh = np.concatenate([rg.uniform(.10, .97, 2 * kk), rg.uniform(.06, .93, kb)]); an = np.concatenate([np.repeat([1.0, -1.0], kk) * (1.86 + rg.normal(0, .07, 2 * kk)), rg.normal(0, .85, kb)]); N = len(sh); i = np.clip(np.searchsorted(s, sh), 1, n - 2); col = np.abs(np.angle(np.exp(1j * (A[None] - an[:, None])))).argmin(1); nr = np.cos(A[col])[:, None] * U[i] + np.sin(A[col])[:, None] * V[i]; P0 = C[i] + nr * (R[i, col] * .95)[:, None] + T[i] * ((sh - s[i]) * L)[:, None]
        dr = unit(nr + T[i] * rg.uniform(.2, 1.1, (N, 1)) + rg.normal(0, .28, (N, 3))); hl = r * np.concatenate([rg.uniform(.22, .62, 2 * kk), rg.uniform(.10, .30, kb)]) * np.interp(sh, [0, .3, 1], [.7, 1, .7]); x1 = unit(np.cross(dr, T[i] + .01)); x2 = np.cross(x1, dr); w = .00040; b0 = np.stack([P0 + (x1 * np.cos(t) + x2 * np.sin(t)) * w for t in (0, 2.094, 4.189)], 1)
        VV = np.concatenate([b0, (P0 + dr * hl[:, None])[:, None]], 1).reshape(-1, 3); f = np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3]]); hs = [M(VV, (f[None] + (np.arange(N) * 4)[:, None, None]).reshape(-1, 3), mat=2, a=dict(up=np.repeat(sh, 4)))]
    return [m] + hs, lambda x: np.array([np.interp(x, s, U[:, d]) for d in range(3)])

def stubs(d, seed):
    """Broken-off bases of old fingers round the hub, half in the clay."""
    r = np.random.default_rng(seed); out = []; rc = float(d["rc"])
    for i in range(int(r.integers(7, 13) * (rc / .05) ** .5)):
        a = r.uniform(0, 2 * np.pi); L = r.uniform(.010, .030) * (rc / .05) ** .5; t = np.linspace(0, 1, 7); dr = np.array([np.cos(a), np.sin(a), 0]); C = dr * (rc * r.uniform(.92, 1.08) + L * t)[:, None] + np.array([0, 0, 1]) * (.004 + r.uniform(-.004, .010) * t - .004 * t ** 2)[:, None]; g = 1 + .22 * around(np.arange(9) * 2 * np.pi / 9, t[:, None] * 2, seed + i, 2); w = np.interp(t, [0, .3, .85, .95, 1], [1, .95, .85, .9, .55]); out.append(tube(C, rc * r.uniform(.10, .19) * w[:, None] * g, 9, up=(0, 0, 1), mat=3, a=dict(up=0 * t)))
    return out

def crown(d, seed, nu=48, rows=16):
    """The low woody hub the fingers grow from, with the pits of lost ones."""
    rc, hc = float(d["rc"]) * 1.08, float(d["hc"]); u, t = np.arange(nu) * 2 * np.pi / nu, np.linspace(0, 1, rows); rad = rc * (1.12 - 1.12 * t ** 1.4 + .004); h = hc * np.sqrt(np.clip(1 - (1 - t) ** 2.4, 0, 1)) - .012 * (1 - t) ** 3; C = np.stack([0 * t, 0 * t, h], -1); T = np.repeat([[0, 0, 1.0]], rows, 0); fr = (T, np.repeat([[1.0, 0, 0]], rows, 0), np.repeat([[0, 1.0, 0]], rows, 0)); R = rad[:, None] * (1 + .10 * around(u, t[:, None] * 2.2, seed, 4, 2.4)); return tube(C, R, nu, mat=1, frame=fr, caps=(False, True), a=dict(up=0 * t))

_ICO = None
def crumb():
    global _ICO
    if _ICO is None:
        p = (1 + 5 ** .5) / 2; v = unit(np.array([(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)], float)); _ICO = v, np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    return _ICO
def slab(a0, a1, r0, r1, lift, tip, seed, na, nr, mid, far):
    """One piece of crust between two angles and two distances from the middle: its inner edge stands up by lift, its outer edge still sits in the ground."""
    a, p = np.linspace(a0, a1, na + 1), np.linspace(0, 1, nr + 1); g, a_ = np.meshgrid(p, a, indexing="ij"); x = (a_ - a0) / (a1 - a0) - .5; on = np.stack([np.cos(a_) * 3, np.sin(a_) * 3, g * 1.5 + seed], -1); rad = r0 + (r1 - r0) * g + far * .16 * fbm(on, seed, 3); a_ = a_ + .16 * (a1 - a0) * noise(on * 1.7 + 5, seed + 2); z = lift[0] * (1 - g) + lift[1] * g + tip * x * (lift[0] + lift[1]) + far * .040 * noise(on * 1.8, seed + 1); P = np.stack([mid[0] + rad * np.cos(a_), mid[1] + rad * np.sin(a_), z + .0015], -1); m, k = P.shape[:2]
    ring = np.concatenate([np.arange(k), np.arange(1, m) * k + k - 1, (m - 1) * k + np.arange(k - 2, -1, -1), np.arange(m - 2, 0, -1) * k]); V = P.reshape(-1, 3); b, q = len(V), len(ring); low = V[ring].copy(); low[:, :2] += (V.mean(0)[:2] - low[:, :2]) * .12; low[:, 2] = np.minimum(low[:, 2] - .012 * (far / .07), -.004) if na < 4 else low[:, 2] - .013 * (far / .07); j = np.arange(q); nx = (j + 1) % q; t = grid_tris(m, k)[:, ::-1]; e = np.concatenate([np.stack([b + j, b + q + j, b + nx], 1), np.stack([b + nx, b + q + j, b + q + nx], 1)])
    return M(np.concatenate([V, V[ring], low]), np.concatenate([t, e]), None, 4, dict(up=np.concatenate([np.ones(b), np.full(q, .45), np.zeros(q)])))
def clay(d, seed, c, na, nr, crumbs):
    """The crust round the foot: broken into uneven pieces that tip up as the fist pulls itself into the ground, and crumbs."""
    r = np.random.default_rng(seed); X = d["lines"][-1][d["part"] < 2]; mid = np.median(X[:, 2:, :2].reshape(-1, 2), 0) * .8; far = np.percentile(np.hypot(X[:, :, 0] - mid[0], X[:, :, 1] - mid[1]), 88); n = int(r.integers(7, 12)); gap = .4 + r.gamma(1.4, .55, n); az = r.uniform(0, 6.283) + np.concatenate([[0], np.cumsum(gap) / gap.sum() * 2 * np.pi]); up = float(ss(.25, 1, c)); out = []; rough = r.uniform(.35, 1.25, n) * (1 + .5 * np.cos(az[:n] - float(d["way"])))
    for i in range(n):
        q = r.random(12); w = az[i + 1] - az[i]
        if q[0] < .16: continue             # a piece is missing
        a0, a1 = az[i] + (.02 + .07 * q[1]) * w, az[i + 1] - (.02 + .07 * q[2]) * w; r0, r1 = far * (.80 + .18 * q[3]), far * (1.16 + .58 * q[4] ** 1.4); high = far * .25 * rough[i] * (.14 + .86 * up); tip = 1.6 * (q[5] - .5)
        if q[6] < .55 and w > .45: rm = r0 + (r1 - r0) * (.42 + .25 * q[7]); out += [slab(a0, a1, r0, rm * .985, (high, high * (.2 + .5 * q[8])), tip, seed + 7 * i, na, max(nr - 2, 2), mid, far), slab(a0 + (q[9] - .5) * .3 * w, a1 + (q[9] - .5) * .3 * w, rm * 1.02, r1 * 1.05, (high * .42 * q[10], -.0025), -tip, seed + 7 * i + 3, na, max(nr - 2, 2), mid, far)]
        else: out.append(slab(a0, a1, r0, r1, (high, -.0025), tip, seed + 7 * i, na, nr, mid, far))
    if crumbs:
        v, f = crumb(); k = int(r.integers(16, 30)); a, q, z = r.uniform(0, 6.283, k), far * (.95 + 1.25 * r.random(k) ** 1.4), np.clip(np.exp(r.normal(-5.55, .5, k)), .0017, .011) * (far / .07) ** .5
        for i in range(k): W = v @ rot(r.normal(0, 1, 3), r.uniform(0, 3)).T * r.uniform(.6, 1.15, 3) * (1 + .22 * r.normal(0, 1, (12, 1))); out.append(M(W * z[i] + [mid[0] + q[i] * np.cos(a[i]), mid[1] + q[i] * np.sin(a[i]), z[i] * .35], f, mat=4, a=dict(up=np.full(12, .8))))
    return out

def clencher(i, c=0.0, q=NEAR):
    d = data(i); X = at_stage(d, c); nf = len(d["L"]); sink = float(d["sink"]) * c; fat = np.where(d["dead"], 1, 1 + SWELL * c ** 1.5); par, node = d["par"], d["node"]; ns = X.shape[1]
    if q["name"] == "near":
        hub = [crown(d, 300 + i, *q["hub"])] + (stubs(d, 700 + i) if q["hair"] else []); out = [h.at(T=(0, 0, -1.6 * sink)) for h in hub]; back = {}
        for f in range(nf):
            fork = par[f] >= 0; own = [int(node[g]) / (ns - 1) for g in range(nf) if par[g] == f]; ms, back[f] = finger(X[f], d["r0"][f] * fat[f], d["L"][f], d["joints"][f], bool(d["dead"][f]), i * 100 + f, q, back[int(par[f])](node[f] / (ns - 1)) if fork else None, node[f] / (ns - 1) if fork else 0.0, own[0] if own else None, int(d["part"][f])); out += ms
        return join(out + clay(d, 900 + i, c, *q["clay"], q["crumbs"]))
    if q["name"] == "mid":                     # the longest fingers, three-sided, three pieces each: a flat inside and a roof-shaped back
        k = np.argsort(-d["L"] * (1 - .5 * d["dead"]))[:15]; out = []
        for f in k:
            s = np.array([0, 5, 10, 14]); L = X[f][s]; r = d["r0"][f] * fat[f] * np.array([1.25, 1.15, 1.0, .55]) * 1.15; b = unit(L[1] - L[0]); o = unit(np.array([L[0, 0], L[0, 1], 0]) + 1e-6); a = np.arctan2(b @ o, b[2]); out.append(tube(L, r, 3, up=np.cos(a) * o - np.sin(a) * np.array([0, 0, 1.0]), mat=3 if d["dead"][f] else 0, caps=(False, False), a=dict(up=np.linspace(0, 1, 4), rnd=np.full(4, (f * .618) % 1), vent=np.repeat([[0, 1.0, 1.0]], 4, 0))))
        return join(out)
    P = X.reshape(-1, 3); r = np.percentile(np.hypot(P[:, 0], P[:, 1]), 88); h = np.percentile(P[:, 2], 90) * 1.1; a = np.arange(5) * 2 * np.pi / 5 + i; e = np.stack([np.cos(a) * r * (1 - .18 * np.cos(3 * a)), np.sin(a) * r, 0 * a], -1); return M(np.concatenate([e, [[0, 0, h]]]), [[j, (j + 1) % 5, 5] for j in range(5)], mat=0, a=dict(up=np.array([.8] * 5 + [.4]), vent=np.full(6, .72 * (1 - c) + .2 * c)))
