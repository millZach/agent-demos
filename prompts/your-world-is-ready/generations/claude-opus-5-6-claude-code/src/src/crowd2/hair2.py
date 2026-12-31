"""Hair of the crowd as strands, grown on the distance field of the head it belongs to (headform.py), in head millimetres, given back in the rest pose of the body.
  grow(p, hat=None, level=0) -> dict(P (n,k,3) metres, r (n,k), col (n,3), W (n,k,3) share of Head, Neck, Spine1)      level 0: 6,000 strands, 1: 1,500, 2: 400
  plain Python:  ./W -p -m 1 -t 3 src/crowd2/hair2.py n01 n02    (fills cache/crowd2/hair_*.npz)"""
import hashlib, math, os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from crowd2 import heads
from people.mocap import J
DIR = "/root/worlds/cache/crowd2"
# where a hat ends, mm above the eyes: middle of the forehead, above the ear, nape. Everything above lies flat under it
HATS = {"beanie": (47, 2, -34), "beanie 2": (58, 22, -8), "beanie 3": (40, -14, -46), "bobble hat": (44, -6, -42), "cap": (50, 26, 2), "brimmed hat": (46, 18, -6), "hood up": (66, 200, 200)}
#   length on top, at the side, volume top, side, wave (mm, mm), clumps, how wild, radius mm, parting (x of the line or None), swept (back +, forward -)
SHORT = {"short parting": (48, 15, 11, 4.5, 1.6, 40, 420, .16, .19, -26, .35), "side parting": (62, 22, 13, 6, 2.0, 46, 380, .15, .19, 28, .55), "short": (26, 11, 8, 4, 1.2, 30, 520, .26, .18, None, -.35), "buzz": (6, 4, 4.5, 3, .2, 20, 900, .30, .17, None, 0.), "receding grey": (34, 20, 6, 5, 1.6, 40, 360, .20, .18, None, .8), "bald": (15, 13, 4, 4, .8, 30, 300, .24, .16, None, .2)}
#   length, volume, wave amplitude and length, clumps, ends curl in, radius, parting x, share that falls in front of the shoulder
LONG = {"long wavy": (430, 9, 8.5, 78, 210, .0, .30, 14, .40), "long": (450, 7, 2.5, 120, 190, .0, .30, -8, .40), "shoulder length": (285, 9, 4.5, 90, 200, .3, .31, 20, .5), "bob": (185, 10, 2.5, 90, 190, 1.0, .32, -22, .5), "grey bob": (170, 11, 4.0, 60, 190, .9, .31, 18, .5),
        "braids": (440, 6, 1.5, 150, 170, .0, .26, 0, .35), "locs": (230, 9, 3.0, 110, 165, .0, .28, 8, .30)}
PLAIT = {"braids": (4.3, 23.), "locs": (5.2, 36.)}                                       # thickness of one plait, length of one turn, mm
BUN = {"bun": ((0, -160, 48), 25., 3.5), "grey bun": ((0, -158, 14), 21., 3.0)}                  # where on the head, size, how far the hair stands off


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Head:
    def __init__(s, p):
        from crowd2 import headform
        d, _ = heads.load(p); s.d = d; s.S = (d["T"].astype(float), d["p"], d["ring"], d["q"]); s.at_ = headform.at; s.V = d["v"].astype(float); s.F = d["f"]; V, F = s.V, s.F; fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.stack([np.bincount(F.ravel(), np.repeat(fn[:, k], 4), len(V)) for k in range(3)], 1); s.ar = np.bincount(F.ravel(), np.repeat(np.linalg.norm(fn, axis=1) / 8, 4), len(V)); s.N = unit(N); s.m = heads.measures(p["head"])
    def at(s, P): return s.at_(np.ascontiguousarray(P.reshape(-1, 3)), *s.S).reshape(P.shape[:-1])
    def grad(s, P, e=.8): return unit(np.stack([s.at(P + np.eye(3)[i] * e) - s.at(P - np.eye(3)[i] * e) for i in range(3)], -1))
    def out(s, P, h, n=2):
        """at least h above skin"""
        for _ in range(n):
            d = s.at(P); m = d < h
            if not m.any(): break
            P = P.copy(); hh = np.broadcast_to(h, d.shape)[m]; P[m] += s.grad(P[m]) * (hh - d[m])[:, None]
        return P


def noise1(rng, n, k, knots):
    """n smooth random lines with k points"""
    q = rng.normal(0, 1, (n, knots + 1)); x = np.linspace(0, knots - 1e-6, k); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return q[:, i] * (1 - f) + q[:, i + 1] * f


def hatline(hat, P):
    """height above the edge of the hat"""
    f, e, b = HATS[hat]; th = np.degrees(np.arctan2(np.abs(P[..., 0]), P[..., 1] + 70)); return P[..., 2] - np.interp(th, [0, 35, 88, 130, 180], [f, f - 3, e, .45 * e + .55 * b, b])


def roots(H, rng, n, hl, dens=None):
    w = H.ar * np.clip(hl / 7 + .10, 0, 1) * (hl > -1.5) * (H.V[:, 2] > -92) * ((np.abs(H.V[:, 0]) < 62) | (H.d["zone"][:, 3] > .05)); w = w if dens is None else w * dens; i = rng.choice(len(w), n, p=w / w.sum()); return i, H.V[i] + rng.normal(0, 1.0, (n, 3))


def short(H, rng, kind, n, K, hl):
    Lt, Ls, ht, hs, wa, wl, nc, wild, rad, part, back = SHORT[kind]; i, R = roots(H, rng, n, hl); N = H.N[i]; from scipy.spatial import cKDTree
    c = cKDTree(R[rng.choice(n, nc, replace=False)]).query(R + rng.normal(0, 1.5, R.shape))[1]; top = ss(.30, .80, N[:, 2]) * ss(40, 78, R[:, 2]); tl = np.clip(hl[i] / 20, .45, 1); L = (Ls + (Lt - Ls) * top) * tl * rng.uniform(.62, 1.10, n) * rng.uniform(.8, 1.15, nc)[c]; vol = (hs + (ht - hs) * top) * np.clip(hl[i] / 14 + .30, .3, 1); depth = rng.beta(2.2, 1.6, n); P = H.out(R, .2); X = [P]; own = rng.normal(0, wild * .55, (n, 3)) + rng.normal(0, wild, (nc, 3))[c]; crown = np.array([10., -128., 96.]); d0 = None; ph = rng.uniform(0, 6.28, nc)[c]
    for k in range(1, K):
        s = k / (K - 1); g = H.grad(P); t = ss(.30, .80, g[:, 2]); r = P - crown; r[:, 2] *= .3; r = unit(r); down = np.stack([.10 * np.sign(P[:, 0]), -.30 - .25 * back + 0 * P[:, 0], -1 + 0 * P[:, 0]], 1); front = ss(-105, -40, P[:, 1])
        if part is None: flat = r * (1 - front)[:, None] + np.stack([.25 * np.sign(P[:, 0] + 1e-6), -back + 0 * t, 0 * t], 1) * front[:, None]
        else: sg = np.where(R[:, 0] > part, 1., -1.); flat = np.stack([sg * .95, -back + 0 * t, 0 * t], 1); w = ss(-95, -122, P[:, 1])[:, None]; flat = flat * (1 - w) + r * w
        d = flat * t[:, None] + down * (1 - t)[:, None]; d = unit(d) + own * (.6 + .6 * s) + np.cross(g, unit(d)) * (wa / 10 * np.cos(ph + 6.28 * L * s / wl))[:, None]; d = d if d0 is None else .6 * unit(d) + .4 * d0; lift = vol * depth * np.sin(min(1., s * 1.25) * 1.45) ** .8 + .4 + 2.6 * wild * s * s * np.abs(own[:, 0]) * vol / 5; d -= (d * g).sum(1)[:, None] * g; d = unit(d); d0 = d; P = P + d * (L / (K - 1))[:, None]; P = P + H.grad(P) * (lift - H.at(P))[:, None]; X.append(P)
    P = np.stack(X, 1); return P, rad * (1 - .72 * np.linspace(0, 1, K) ** 1.5)[None] * rng.uniform(.75, 1.25, n)[:, None] * 1.25, c, i


def even(R, m, rng):
    """m of the points, as far from each other as possible"""
    q = [int(rng.integers(len(R)))]; d = np.linalg.norm(R - R[q[0]], axis=1)
    for _ in range(m - 1): j = int((d * (1 + .35 * ss(40, 80, R[:, 2]))).argmax()); q.append(j); d = np.minimum(d, np.linalg.norm(R - R[j], axis=1))
    return np.array(q)


def calm(Gd):
    """no loops: below the ear a lock only goes down, and its line is smooth"""
    from scipy.ndimage import gaussian_filter1d
    S = gaussian_filter1d(Gd, 1.6, axis=1, mode="nearest"); w = ss(10, -30, Gd[..., 2])[..., None]; G2 = Gd * (1 - w) + S * w; z = G2[..., 2].copy()
    for k in range(1, z.shape[1]): z[:, k] = np.where(z[:, k - 1] < 0, np.minimum(z[:, k], z[:, k - 1] - .8), z[:, k])
    G2[..., 2] = z; return G2


def ontop(P, lev, cl, gap=2.0):
    """last step for hair that lies outside: every point of every strand is outside collar, hood and cloth"""
    q = P.reshape(-1, 3); l = np.broadcast_to(lev[:, None], P.shape[:2]).ravel(); q = np.where((q[:, 2] < 25)[:, None], cl[3].outside(q, gap + .4 * l), q)
    for _ in range(2):
        b = np.flatnonzero(q[:, 2] < -50); dd, jj = cl[0].query(q[b], distance_upper_bound=30.); hit = np.isfinite(dd); b, jj = b[hit], jj[hit]
        if not len(b): break
        h = ((q[b] - cl[1][jj]) * cl[2][jj]).sum(1); q[b] += cl[2][jj] * (np.clip(gap + .4 * l[b] - h, 0, 20) * (h > -35))[:, None]
    return q.reshape(P.shape)


def long(H, rng, kind, n, K, hl, hat, collar, cl=None):
    """guides run over the skull and then hang; every strand belongs to one, ends close up to locks. collar: mm that the clothes stand off the body below the neck"""
    L0, vol, wa, wl, nc, inn, rad, part, front = LONG[kind]; from scipy.spatial import cKDTree
    i, R = roots(H, rng, n, hl); gi = rng.choice(n, nc, replace=False) if kind not in PLAIT else even(R, nc, rng); C = R[gi].copy(); c = cKDTree(C).query(R + rng.normal(0, 3., R.shape))[1]; G = np.array([0, 0, -1.]); gr = np.random.default_rng(int(abs(C[:, 0].sum()) * 10) % 9999); L = L0 * gr.uniform(.80, 1.06, nc); K2 = 40; P = H.out(C, 1.0); X = [P]; side = np.where(C[:, 0] > part, 1., -1.); fwd = (gr.uniform(0, 1, nc) < front * 1.5) if cl is None else (gr.uniform(0, 1, nc) < front * 1.2); fwd = fwd & (C[:, 1] > -95); d0 = None; lev = vol * gr.uniform(.25, 1.0, nc)
    for k in range(1, K2):
        s = k / (K2 - 1); st = L / (K2 - 1); g = H.grad(P); di = H.at(P); on = ss(.02, .25, g[:, 2]) * (P[:, 2] > -5); cw = ss(-84, -118, P[:, 1]); d = np.stack([side * (1 - cw) + cw * np.clip(P[:, 0] / 75, -.8, .8), np.where(P[:, 1] > -60, -.62, -.30) * (1 - cw) - .9 * cw, -.35 + 0 * s * side], 1); d = unit(d) * on[:, None] + G * (1 - on)[:, None]
        if inn: d = d + np.stack([-np.sign(P[:, 0]) * .6 * inn * ss(.72, 1., s), 0 * side, 0 * side], 1)
        d[:, 1] += np.where(fwd, .10, -.22) * ss(-20, -70, P[:, 2]) * ss(-240, -150, P[:, 2]); hang = P[:, 2] < -40; d = d + gr.normal(0, .05, d.shape); hmin = lev * (.6 + .4 * s) + np.where(P[:, 2] < H.S[1][8] + 34, collar, 0) * 1.0 + 1.0
        if hat: hmin = np.where(hatline(hat, P) > -4, 1.2 + .25 * lev, hmin)
        d = d if d0 is None else .55 * unit(d) + .45 * d0; tch = np.clip(1 - (di - hmin) / 5, 0, 1) * ((d * g).sum(1) < 0); d = unit(d - (tch * (d * g).sum(1))[:, None] * g); d0 = d; P = P + d * st[:, None]; di = H.at(P); g = H.grad(P); pull = np.where(on > .3, 1., np.where(di < hmin, 1., 0.)); P = P + g * ((hmin - di) * pull)[:, None]
        if cl is not None:                                                                                # lies on the clothes, layer by layer
            if cl[4]: P = cl[3].inside(P, 7.); P = H.out(P, .8, 1)                                      # hood up or scarf: under it
            else:
                P = np.where((P[:, 2] < 25)[:, None], cl[3].outside(P, 3.5 + .5 * lev), P)
                for _ in range(3):                                                                        # and on the shoulders it lies on the cloth, layer by layer
                    b = np.flatnonzero(P[:, 2] < -60); dd, jj = cl[0].query(P[b], distance_upper_bound=40.); hit = np.isfinite(dd); b, jj = b[hit], jj[hit]
                    if not len(b): break
                    h_ = ((P[b] - cl[1][jj]) * cl[2][jj]).sum(1); P[b] += cl[2][jj] * (np.clip(3.5 + .5 * lev[b] - h_, 0, 25) * (h_ > -40))[:, None]
        X.append(P)
    Gd = calm(np.stack(X, 1)); u = np.linspace(0, 1, K2); v = np.linspace(0, 1, K) ** 1.0; Gd = np.stack([[np.interp(v, u, Gd[j, :, a]) for a in range(3)] for j in range(nc)]).transpose(0, 2, 1); ln = rng.uniform(.80, 1.0, n); s = v[None] * ln[:, None]; q = s * (K - 1); a = np.minimum(q.astype(int), K - 2); f = (q - a)[..., None]; A = Gd[c]; P = np.take_along_axis(A, a[..., None], 1) * (1 - f) + np.take_along_axis(A, a[..., None] + 1, 1) * f
    if kind in PLAIT:
        a0, turn = PLAIT[kind]; t = unit(np.gradient(P, axis=1)); e1 = unit(np.cross(t, [0.3, 1., .2])); e2 = np.cross(t, e1); arc = s * L[c][:, None] / turn * 6.283 + gr.uniform(0, 6.28, nc)[c][:, None]; thick = a0 * gr.uniform(.8, 1.2, nc)[c][:, None] * (1 - .35 * ss(.7, 1., s))
        if kind == "braids": j = rng.integers(0, 3, n)[:, None] * 2.094; o1, o2 = np.sin(arc + j), .55 * np.sin(2 * (arc + j)); q = rng.normal(0, .26, (n, 2)); o1, o2 = o1 + q[:, :1], o2 + q[:, 1:]
        else: w = np.sqrt(rng.uniform(.25, 1, n))[:, None]; j = rng.uniform(0, 6.283, n)[:, None]; o1, o2 = w * np.cos(arc + j), w * np.sin(arc + j); lump = 1 + .16 * noise1(gr, nc, K, 12)[c]; o1, o2 = o1 * lump, o2 * lump
        sw = ss(0, 26. / L0, s); P = P + (R - C[c])[:, None] * (1 - sw)[..., None] + (e1 * (o1 * thick)[..., None] + e2 * (o2 * thick)[..., None]) * sw[..., None]; P = P + rng.normal(0, .20, P.shape); q = H.at(P); sk = q < 30; P[sk] += H.grad(P[sk]) * (np.maximum(.35 - q[sk], 0) - np.maximum(q[sk] - .8, 0) * (1 - sw[sk]))[:, None]; P = P if cl is None or cl[4] else ontop(P, 0 * lev[c] + thick[:, 0], cl); return P, np.full((n, K), rad) * rng.uniform(.8, 1.3, n)[:, None], c, i
    off = R - C[c]; close = 1 - .55 * ss(.15, 1., s); P = P + off[:, None] * close[..., None]; t = unit(np.gradient(P, axis=1)); e1 = unit(np.cross(t, [0.3, 1., .2])); e2 = np.cross(t, e1); ph = gr.uniform(0, 6.28, (nc, 2))[c]; w = wl * gr.uniform(.8, 1.25, nc)[c]; am = wa * gr.uniform(.5, 1.3, nc)[c][:, None] * ss(.10, .55, s); arc = s * L[c][:, None]; P = P + e1 * (am * np.sin(arc / w[:, None] * 6.283 + ph[:, :1] + rng.normal(0, .35, n)[:, None]))[..., None] + e2 * (.7 * am * np.cos(arc / w[:, None] * 6.283 + ph[:, 1:]))[..., None]
    P = P + e1 * (noise1(rng, n, K, 6) * 2.2 * ss(0, .4, s))[..., None] + e2 * (noise1(rng, n, K, 6) * 2.2 * ss(0, .4, s))[..., None]; m = rng.random(n) < .07; P[m] += (e1[m] * noise1(rng, m.sum(), K, 4)[..., None] + e2[m] * noise1(rng, m.sum(), K, 4)[..., None]) * 6 * ss(.0, .5, s[m])[..., None]           # some that fly
    h = .8 + .5 * lev[c][:, None] * rng.uniform(.2, 1.3, n)[:, None] + np.where(P[..., 2] < H.S[1][8] + 30, collar, 0)
    if hat: h = np.where(hatline(hat, P) > -4, 1.0, h)
    P = H.out(P, h, 3); P = P if cl is None or cl[4] else ontop(P, lev[c] * rng.uniform(.2, 1.2, n), cl); r = rad * (1 - .80 * v ** 2.2)[None] * rng.uniform(.7, 1.3, n)[:, None] * np.where(m, .62, 1.)[:, None] * 1.3; return P, np.repeat(r, 1, 0), c, i


def strip(H, rng, n, K, hl):
    """what the opening of a hood shows: hair combed back from forehead and temples, flat, and it ends there"""
    i, R = roots(H, rng, n, hl, dens=(hl < 24) * (H.V[:, 1] > -58) * (H.V[:, 2] > 8)); nc = 160; from scipy.spatial import cKDTree
    c = cKDTree(R[rng.choice(n, nc, replace=False)]).query(R + rng.normal(0, 1.5, R.shape))[1]; P = H.out(R, .2); X = [P]; own = rng.normal(0, .10, (n, 3)) + rng.normal(0, .10, (nc, 3))[c]; L = rng.uniform(26, 40, n); dep = rng.beta(2, 1.5, n)
    for k in range(1, K): g = H.grad(P); up = ss(.2, .7, g[:, 2]); d = np.stack([.45 * np.sign(R[:, 0] - 12) * up, -1 + 0 * up, -.35 * (1 - up)], 1) + own; d -= (d * g).sum(1)[:, None] * g; st = L / (K - 1) * ss(-66, -56, P[:, 1]); P = P + unit(d) * st[:, None]; P = P + H.grad(P) * (.4 + 1.8 * dep * np.sin(min(1, 1.3 * k / (K - 1)) * 1.5) - H.at(P))[:, None]; X.append(P)
    return np.stack(X, 1), np.full((n, K), .20) * rng.uniform(.7, 1.2, (n, 1)), c, i


def afro(H, rng, n, K, hl, L=52.):
    """tight curls that stand out from the head; the outline is round, softer at the hairline"""
    i, R = roots(H, rng, n, hl); N = H.N[i]; mid = np.array([0, -78., 52.]); d = unit(.35 * N + .65 * unit(R - mid) + [0, 0, .12]); ln = L * np.clip(hl[i] / 26, .16, 1) ** .7 * (1 - .28 * ss(.2, -.6, d[:, 2])) * (1 - .55 * rng.uniform(0, 1, n) ** 3); s = np.linspace(0, 1, K)[None]; e1 = unit(np.cross(d, [.2, .9, .3])); e2 = np.cross(d, e1); ph = rng.uniform(0, 6.283, (n, 1)); turn = rng.uniform(11, 17, (n, 1)); am = rng.uniform(1.6, 3.4, (n, 1)) * ss(0, .25, s); a = ph + s * ln[:, None] / turn * 6.283
    P = R[:, None] + d[:, None] * (s * ln[:, None])[..., None] + e1[:, None] * (am * np.cos(a))[..., None] + e2[:, None] * (am * np.sin(a))[..., None] + (e1[:, None] * noise1(rng, n, K, 3)[..., None] + e2[:, None] * noise1(rng, n, K, 3)[..., None]) * 3.2 * s[..., None]; P = H.out(P.reshape(-1, 3), .3, 1).reshape(P.shape); return P, np.full((n, K), .30) * rng.uniform(.7, 1.2, (n, 1)), rng.integers(0, 300, n), i


def bun(H, rng, kind, n, K, hl, hat):
    """combed back over the skull to one place, and wound up there"""
    base, big, lift = BUN[kind]; n2 = 0 if hat else n // 4; i, R = roots(H, rng, n - n2, hl); mid = np.array([0, -78., 38.]); a = unit(R - mid); b = unit(np.array(base, float) - mid); w = np.arccos(np.clip(a @ b, -1, 1))[:, None]; s = np.linspace(0, 1, K)[None] ** 1.1; U = (np.sin((1 - s) * w)[..., None] * a[:, None] + np.sin(s * w)[..., None] * b) / np.maximum(np.sin(w), 1e-3)[..., None]; U[..., 2] += (.16 * np.exp(-((U[..., 1] + .15) / .45) ** 2) * ss(.1, .5, s) * (1 - ss(.8, 1., s)) * (np.abs(U[..., 0]) > .3)); U = unit(U); X0 = mid + U * 92.; j = np.abs(X0[..., 1] + 80).argmin(1); k = np.arange(len(R)); zc = X0[k, j, 2]; cross = (R[:, 1] > -84) & (np.abs(X0[k, j, 0]) > 45) & (np.abs(X0[k, j, 1] + 80) < 12); need = np.where(cross, np.clip(31 - zc, 0, 80), 0) / 92.; sj = s[0][j][:, None]; U[..., 2] += need[:, None] * np.where(s < sj, ss(0, 1, s / np.maximum(sj, .02)), 1 - ss(0, 1, (s - sj) / np.maximum(1 - sj, .02) * 1.25)); U = unit(U); q = np.full(U.shape[:2], 175.); lf = .5 + lift * rng.beta(2, 1.4, len(R))[:, None] * np.sin(np.clip(s * 1.6, 0, 1) * 1.57) * (1 + 3.0 * (rng.random(len(R)) < .03)[:, None])
    for _ in range(14): q -= .92 * (H.at(mid + U * q[..., None]) - lf)
    P = mid + U * q[..., None]; P[:, 0] = R; c = (np.degrees(np.arctan2(a[:, 0], a[:, 2])) / 4 + 60).astype(int); P = P + noise1(rng, len(R), K, 4)[..., None] * .5; r = np.full((len(R), K), .21)
    if n2:
        nb = unit(P[:, -1].mean(0) - mid); C = P[:, -1].mean(0) + nb * big * .55; e1 = unit(np.cross(nb, [0, 0, 1.])); e2 = np.cross(nb, e1); k = rng.integers(0, 14, n2); rk = np.random.default_rng(3); f0 = rk.uniform(0, 6.28, 14)[k][:, None] + rng.normal(0, .10, (n2, 1)); y0 = rk.uniform(0, 6.28, 14)[k][:, None] + rng.normal(0, .28, (n2, 1)); f = f0 + s * 6.0; y = y0 + 1.1 * f * rk.choice([-1, 1], 14)[k][:, None]; r2 = big * .52 * (.86 + .14 * rng.uniform(0, 1, (n2, 1))); ra = big * .50 + r2 * np.cos(y); D = C + ra[..., None] * (np.cos(f)[..., None] * e1 + np.sin(f)[..., None] * e2) + (r2 * 1.15 * np.sin(y))[..., None] * nb + noise1(rng, n2, K, 5)[..., None] * (.6 + 2.2 * (rng.random((n2, 1)) < .06))[..., None]; P = np.concatenate([P, D]); r = np.concatenate([r, np.full((n2, K), .21)]); c = np.concatenate([c, 130 + k]); i = np.concatenate([i, np.full(n2, i[0])])
    return P, r * rng.uniform(.8, 1.2, (len(P), 1)), c, i


_g = {}
AXIS = np.array([0., -75.])                                                              # middle of the neck, head mm


class Round:
    """how far the clothes reach round the neck: for every direction and height the inner and the outer radius"""
    def __init__(s, V):
        from scipy.ndimage import maximum_filter, minimum_filter
        q = V[:, :2] - AXIS; r = np.hypot(*q.T); a = ((np.degrees(np.arctan2(q[:, 0], -q[:, 1])) + 180) / 7.5).astype(int) % 48; k = np.clip(((V[:, 2] + 340) / 6).astype(int), 0, 83); s.o = np.zeros((48, 84)); s.i = np.full((48, 84), 999.); np.maximum.at(s.o, (a, k), r); np.minimum.at(s.i, (a, k), r); s.o = maximum_filter(s.o, (5, 3), mode=("wrap", "nearest")); s.i = minimum_filter(s.i, (3, 3), mode=("wrap", "nearest"))
        b = np.abs((np.arange(48) + .5) * 7.5 - 180)[:, None]; s.o = np.where(s.o < np.interp(b, [48, 90], [235., 112.]), s.o, 0.)                                       # shoulders are no collar
    def polar(s, P): q = P[..., :2] - AXIS; r = np.hypot(q[..., 0], q[..., 1]); return q, r, ((np.degrees(np.arctan2(q[..., 0], -q[..., 1])) + 180) / 7.5).astype(int) % 48
    def at(s, T, a, z): return T[a, np.clip(((z + 340) / 6).astype(int), 0, 83)] * (1. if T is s.i else (z > -340) & (z < 160)) + (0 if T is s.o else 999. * ((z < -340) | (z > 160)))
    def outside(s, P, gap):
        """swings over the edge of a collar in time and falls down outside"""
        q, r, a = s.polar(P); w = np.zeros(r.shape)
        for dz in (0, 6, 12, 18, 24, 30, 36, 44, 52, 62, 72, 84, 96, 110): o = s.at(s.o, a, P[..., 2] - dz); w = np.maximum(w, np.where(o > 0, o + gap - .42 * dz - .0022 * dz * dz, 0))
        P = P.copy(); P[..., :2] = AXIS + q * (np.maximum(r, w) / np.maximum(r, 1e-6))[..., None]; return P
    def inside(s, P, gap, ahead=True):
        """under a hood or a thick scarf"""
        q, r, a = s.polar(P); w = np.full(r.shape, 999.)
        for dz in ((0, 6, 12, 18, 24, 30) if ahead else (0,)): w = np.minimum(w, s.at(s.i, a, P[..., 2] - dz) - gap + .8 * dz)
        P = P.copy(); P[..., :2] = AXIS + q * (np.minimum(r, np.maximum(w, 20)) / np.maximum(r, 1e-6))[..., None]; return P


def wound(p):
    """scarf round the neck over everything (clothes.py winds a hanging one too as soon as it lies over a jacket)"""
    return bool(p.get("scarf")) and (p["scarf"] in ("twice", "blanket") or p.get("top") != "overcoat open")


def garment(p):
    """what lies on neck, shoulders, chest and back of this person: points and outward normals in the rest pose, metres, and a mark that changes when the clothes change. None while there are no clothes"""
    if p.get("cloth") is False or p.get("hair") not in LONG: return None, ""
    k = repr([p.get(a) for a in ("head", "H", "seed", "top", "under", "scarf")]); note = f"{DIR}/hair_on_{hashlib.md5(k.encode()).hexdigest()[:10]}.txt"
    if "bpy" in sys.modules: return None, open(note).read() if os.path.exists(note) else ""                            # Blender only reads what plain Python has made
    if k not in _g:
        try:
            from crowd2 import clothes
            from people import body
            S = body.skeleton(p); zn = S[J["Neck"]][2]; A, B = [], []
            for q in clothes.dress(p):
                if q.get("show") is False or q.get("tint") in ("shoes", "bottom", "hat"): continue
                V, Q = np.asarray(q["V"], float), np.asarray(q["Q"], int)
                if V[:, 2].max() < zn - .30 or len(V) < 60: continue
                N = body.normals(V, Q); c = np.stack([.75 * V[:, 0], 0 * V[:, 0] - .02, np.minimum(V[:, 2], zn - .10)], 1); N = np.where((((V - c) * N).sum(1) < 0)[:, None], -N, N); m = (V[:, 2] > zn - .42) & (np.abs(V[:, 0]) < .27); A.append(V[m]); B.append(N[m])
            A, B = np.concatenate(A), np.concatenate(B); _g[k] = ((A, B), hashlib.md5((A[::37] * 1e3).round(1).tobytes()).hexdigest()[:8]) if len(A) > 300 else (None, "")
            open(note, "w").write(_g[k][1])
        except Exception as e: print("hair without clothes:", type(e).__name__, str(e)[:80]); _g[k] = (None, "")
    return _g[k]


def brows(H, rng, n):
    """both brows, short hairs that lie flat, outwards and up"""
    V, z = H.V, H.d["zone"][:, 4]; w = H.ar * z ** 1.5; i = rng.choice(len(V), n, p=w / w.sum()); P = V[i] + rng.normal(0, .7, (n, 3)); sg = np.sign(P[:, 0]); X = np.clip((np.abs(P[:, 0]) - 14) / 34, 0, 1); d = unit(np.stack([sg * (.45 + .8 * X), .15 + 0 * X, .85 - 1.15 * X], 1) + rng.normal(0, .18, (n, 3))); t = np.linspace(0, 1, 5); L = rng.uniform(5, 9, n); Q = P[:, None] + d[:, None] * (L[:, None] * t)[..., None]; g = H.grad(Q[:, 2]); Q += g[:, None] * (.3 + .8 * t)[None, :, None]; return H.out(Q, .35, 1), np.tile(.13 * (1 - .7 * t), (n, 1)), i


def beard(H, rng, n, ln, much):
    z = H.d["zone"][:, 5]; w = H.ar * np.clip(z, 0, 1) ** 1.2; i = rng.choice(len(w), n, p=w / w.sum()); P = H.V[i] + rng.normal(0, .8, (n, 3)); g = H.N[i]; d = unit(g * .55 + np.stack([0 * z[i], .15 + 0 * z[i], -1 + 0 * z[i]], 1) + rng.normal(0, .35, (n, 3))); t = np.linspace(0, 1, 6); L = ln * rng.uniform(.5, 1.25, n) * np.clip(z[i] * 1.4, .3, 1); Q = P[:, None] + d[:, None] * (L[:, None] * t)[..., None] + np.array([0, 0, -1.]) * (.25 * L[:, None] * t ** 2)[..., None]; return H.out(Q, .3 + .28 * L[:, None] * t * rng.uniform(.4, 1.5, n)[:, None], 2), np.tile(.15 * (1 - .7 * t), (n, 1)), i


def shades(p, rng, c, i, H, n):
    """colour per strand: locks lighter or darker, grey at the temples from 42 on"""
    h = np.array(p.get("hairc", (.03, .017, .01)), float); nc = c.max() + 1; k = rng.uniform(.72, 1.40, nc)[c] * rng.uniform(.80, 1.25, n); q = h * k[:, None]; age = p.get("age", 30)
    if age > 41 and h.max() < .14: x = np.abs(H.V[i, 0]); w = np.clip((age - 38) / 45, 0, .8) * (.35 + 1.1 * ss(35, 62, x) * ss(-110, -60, H.V[i, 1])); g = rng.random(n) < w; q[g] = np.array([.30, .29, .275]) * rng.uniform(.7, 1.2, g.sum())[:, None]
    return np.clip(q, .003, .8)


def make(p, hat=None, level=0):
    t0 = time.time(); H = Head(p); rng = np.random.default_rng(int(p.get("seed", 1)) * 7 + level); n = (6000, 1500, 400)[level]; fat = (1., 1.9, 3.4)[level]; kind = p.get("hair"); m = dict(H.m); hl = heads.hairline(H.V, m); out = []; sc = H.d["zone"][:, 3]; hl = np.where((sc < .02) & (np.abs(H.V[:, 0]) > 60), -9., hl)
    if hat and hat != "hood up": under = hatline(hat, H.V) > 3
    else: under = np.zeros(len(H.V), bool)
    if hat == "hood up" and kind not in (None, "bald", "buzz"):
        P, r, c, i = strip(H, rng, n // 3, 14 if level == 0 else 8, hl); out.append((P, r * fat, shades(p, rng, c, i, H, len(P))))
    elif kind in SHORT:
        P, r, c, i = short(H, rng, kind, n, (12, 9, 6)[level], hl)
        if hat: v = (hatline(hat, P) < 0); keep = v.mean(1) > .35; P, r, c, i = P[keep], r[keep], c[keep], i[keep]
        out.append((P, r * fat, shades(p, rng, c, i, H, len(P))))
    elif kind in LONG:
        on, _ = garment(p); o_, k_ = heads.place(p, m)
        if on is not None: from scipy.spatial import cKDTree; V_ = (on[0] - o_) / k_; on = (cKDTree(V_), V_, unit(on[1] / k_), Round(V_), hat == "hood up" or wound(p))
        P, r, c, i = long(H, rng, kind, n, (26, 18, 12)[level], hl, hat, float(p.get("collar", 20.)), on)
        out.append((P, r * fat, shades(p, rng, c, i, H, len(P))))
    elif kind == "afro" or kind in BUN:
        K = (30 if kind == "afro" else 22, 16, 10)[level]; P, r, c, i = afro(H, rng, n, K, hl) if kind == "afro" else bun(H, rng, kind, n, K, hl, hat)
        if hat: v = hatline(hat, P) < 0; keep = v.mean(1) > .15; P, r, c, i = P[keep], r[keep], c[keep], i[keep]
        out.append((P, r * fat, shades(p, rng, c, i, H, len(P))))
    if out and hat != "hood up" and hat: P, r, c = out[0]; z_ = hatline(hat, P); d_ = H.at(P); m_ = (z_ > 2) & (d_ > 1.2); P = P.copy(); P[m_] -= H.grad(P[m_]) * (d_[m_] - 1.2)[:, None]; out[0] = (P, r, c)
    if out and hat != "hood up" and kind in LONG and on is not None and on[4]: P, r, c = out[0]; P = on[3].inside(P, 3.0, False); q = P[..., 2] < -175; kk = np.where(q.any(1), np.maximum(q.argmax(1), 1), P.shape[1]) - 1; P = np.take_along_axis(P, np.minimum(np.arange(P.shape[1])[None], kk[:, None])[..., None], 1); out[0] = (P + np.linspace(0, .02, P.shape[1])[None, :, None], r, c)
    if level < 2:
        P, r, i = brows(H, rng, (360, 120)[level]); out.append((P, r * fat * (.8 + .3 * m["brows"]), np.clip(np.array(p.get("hairc", (.03, .017, .01))) * .75 * rng.uniform(.7, 1.3, len(P))[:, None], .003, .12)))
        b = p.get("beard", 0) if m["sex"] < .3 else 0
        if b >= .3: P, r, i = beard(H, rng, int((3200, 900)[level] * min(1, b + .2)), 3. + 13 * max(0, b - .35), b); c = np.zeros(len(P), int); out.append((P, r * fat, shades(p, rng, c, i, H, len(P))))
    o, k = heads.place(p, m); K = max(q[0].shape[1] for q in out); Ps, rs, cs = [], [], []; from numpy import interp
    for P, r, c in out:
        if P.shape[1] < K: a = np.linspace(0, P.shape[1] - 1, K); j = np.minimum(a.astype(int), P.shape[1] - 2); f = (a - j)[None, :, None]; P = P[:, j] * (1 - f) + P[:, j + 1] * f; r = r[:, j] * (1 - f[..., 0]) + r[:, j + 1] * f[..., 0]
        Ps.append(P); rs.append(r); cs.append(c)
    P, r, c = np.concatenate(Ps), np.concatenate(rs), np.concatenate(cs); z = P[..., 2] + .10 * (P[..., 1] + 70); w = np.stack([np.interp(z, [-210, -165, -105], a) for a in ((0, 0, 1), (0, 1, 0), (1, 0, 0))], -1); ok = np.isfinite(P).all((1, 2)); print("hair", p["head"], kind, hat, "level", level, P.shape, "bad", int((~ok).sum()), f"{time.time() - t0:.1f} s", flush=True)
    part = np.repeat(np.arange(len(out)), [len(q[0]) for q in out]); part = part if kind else part + 1
    return dict(part=part[ok].astype("i1"), P=(P[ok] * k + o).astype("f4"), r=(r[ok] * k[1]).astype("f4"), col=c[ok].astype("f4"), W=w[ok].astype("f4"))


def grow(p, hat=None, level=0, fresh=False):
    k = repr([p.get(a) for a in ("head", "H", "sex", "seed", "hair", "hairc", "beard", "age", "face", "gaze", "collar")] + [hat, level, 10, garment(p)[1]]); f = f"{DIR}/hair_{p['head']}_{hashlib.md5(k.encode()).hexdigest()[:10]}.npz"
    if os.path.exists(f) and not fresh: d = np.load(f); return {q: d[q] for q in d.files}
    d = make(p, hat, level); env.save(f, **d); return d


def nets(F, t):
    """surface of F > t: one point per cell that is cut, one square per edge that is cut"""
    S = F > t; c = np.zeros(np.array(F.shape) - 1, int); X = np.zeros(c.shape + (3,)); n = np.zeros(c.shape); I = np.stack(np.meshgrid(*[np.arange(m) for m in F.shape], indexing="ij"), -1).astype(float); cut = []
    for a in range(3):
        lo, hi = [slice(None)] * 3, [slice(None)] * 3; lo[a], hi[a] = slice(0, -1), slice(1, None); lo, hi = tuple(lo), tuple(hi); m = S[lo] != S[hi]; f = np.where(m, (t - F[lo]) / np.where(m, F[hi] - F[lo], 1), 0); p = I[lo].copy(); p[..., a] += f; b, d = [q for q in range(3) if q != a]; cut.append((a, b, d, m, S[lo]))
        for i in (0, 1):
            for j in (0, 1): s = [slice(None)] * 3; s[b], s[d] = slice(i, F.shape[b] - 1 + i), slice(j, F.shape[d] - 1 + j); s = tuple(s); X += p[s] * m[s][..., None]; n += m[s]
    ok = n > 0; ix = -np.ones(c.shape, int); ix[ok] = np.arange(ok.sum()); Q = []
    for a, b, d, m, inside in cut:
        i = np.argwhere(m); i = i[(i[:, b] > 0) & (i[:, d] > 0) & (i[:, b] < F.shape[b] - 1) & (i[:, d] < F.shape[d] - 1)]; e = np.eye(3, dtype=int); q = np.stack([ix[tuple((i - x).T)] for x in (e[b] + e[d], e[d], 0 * e[0], e[b])], 1); turn = inside[tuple(i.T)] ^ (a == 1); q[~turn] = q[~turn][:, ::-1]; Q.append(q)
    return X[ok] / n[ok][:, None], np.concatenate(Q)


def mass(p, hat=None):
    """the hair as one soft body inside the strands: alone from 22 m on, and under the strands nearer (fills the gaps)"""
    kind = p.get("hair")
    if kind in (None, "buzz", "bald") or hat == "hood up": return []                    # under a hood the strip of strands is all there is
    k = repr([p.get(a) for a in ("head", "H", "sex", "seed", "hair", "hairc", "beard", "age", "face", "gaze", "collar")] + [hat, "mass", 15, garment(p)[1]]); f = f"{DIR}/hair_{p['head']}_{hashlib.md5(k.encode()).hexdigest()[:10]}.npz"
    if not os.path.exists(f):
        from scipy.ndimage import gaussian_filter; from scipy.spatial import cKDTree
        d = grow(p, hat, 0); o, sc = heads.place(p, heads.measures(p["head"])); m = d["part"] == 0; P = d["P"][m].astype(float); col = d["col"][m]; X = ((P - o) / sc).reshape(-1, 3); H = Head(p); own = np.repeat(np.arange(len(P)), P.shape[1]); ww = d["W"][m].reshape(-1, 3); T = cKDTree(X)
        if kind in SHORT or kind in BUN or kind in PLAIT:                                                                      # a shell on the scalp, half as high as the hair
            hl = heads.hairline(H.V, H.m); z = H.d["zone"][:, 3]; hl = np.where((z < .02) & (np.abs(H.V[:, 0]) > 60), -9., hl); j = T.query(H.V + H.N * 3, k=16)[1]; up = np.clip(H.at(X)[j].mean(1), 0, 14); V = H.V + H.N * (.50 * up * ss(3, 16, hl) - .9 * (1 - ss(3, 9, hl)))[:, None]; Q = H.F[(hl[H.F] > 3.5).all(1)]
            if hat: Q = Q[(hatline(hat, H.V)[Q] < 4).any(1)]
            if kind in BUN and not hat: th, ph = np.meshgrid(np.linspace(0, np.pi, 9), np.arange(16) / 16 * 2 * np.pi, indexing="ij"); D = X[(P.shape[1] * int(len(P) * .78)):]; D = D[np.linalg.norm(D - np.median(D, 0), axis=1) < 60]; ce = D.mean(0); ax = D.std(0) * 1.15; b_ = ce + np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3) * ax; q_ = np.array([(r * 16 + k, r * 16 + (k + 1) % 16, r * 16 + 16 + (k + 1) % 16, r * 16 + 16 + k) for r in range(8) for k in range(16)]) + len(V); V = np.concatenate([V, b_]); Q = np.concatenate([Q, q_])
        else:
            ok = H.at(X) > .8; ok = ok if not hat or hat == "hood up" else ok & (hatline(hat, X) < 2); Y = X[ok]; h = 7.6; lo = Y.min(0) - 4 * h; n = np.ceil((Y.max(0) - lo) / h).astype(int) + 5; F = np.histogramdd((Y - lo) / h, bins=n, range=[(0, a) for a in n])[0]; F = gaussian_filter(F, .9); at = tuple(((Y - lo) / h).astype(int).T); V, Q = nets(F, np.quantile(F[at], .60)); V = (V + .5) * h + lo; q = H.at(V); near = (q < 16) & (q > -4); fn = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]); nv = unit(np.stack([np.bincount(Q.ravel(), np.repeat(fn[:, a], 4), len(V)) for a in range(3)], 1)); V = np.where(near[:, None], V - H.grad(V) * np.clip(q * .5, 0, 7)[:, None], V - nv * 3.0); Q = Q[(q[Q] > -2).any(1)]
        j = T.query(V, k=12)[1]; C = col[own[j]].mean(1) * (.8 if kind in SHORT or kind in BUN else 1.05); W3 = ww[j].mean(1); u, inv = np.unique(Q, return_inverse=True); env.save(f, V=(V[u] * sc + o).astype("f4"), Q=inv.reshape(-1, 4).astype("i4"), col=C[u].astype("f4"), W3=W3[u].astype("f4")); print("mass", p["head"], kind, hat, len(u), "points", flush=True)
    d = np.load(f); from people.mocap import JN; W = np.zeros((len(d["V"]), len(JN)))
    for a, b in enumerate(("Head", "Neck", "Spine1")): W[:, J[b]] = d["W3"][:, a]
    return [dict(V=d["V"].astype(float), Q=d["Q"], mat="hair2_mass", col=np.c_[d["col"], np.zeros(len(d["V"]))], W=W, tint="hair")]


def massmat():
    import bpy
    sys.path.insert(0, "/root/worlds/src/woman/handkit")
    from kitmats import G
    g = G("hair2_mass"); c = g.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]; mm = g.v("SCALE", g.node("ShaderNodeAttribute", attribute_name="rest").outputs["Vector"], scale=1000.0); q = g.node("ShaderNodeMapping"); g.put(q.inputs["Vector"], mm); q.inputs["Scale"].default_value = (1, 1, .12); n = g.noise(q.outputs[0], .45, 3); return g.done(g.principled(Base_Color=g.mix(n, g.v("SCALE", c, scale=.45), g.v("SCALE", c, scale=1.25)), Roughness=.8, Specular_IOR_Level=.12, Normal=g.bump(g.mul(n, .002), strength=.7)).outputs[0])


def material():
    import bpy
    sys.path.insert(0, "/root/worlds/src/woman/handkit")
    from kitmats import G
    g = G("hair2_strand"); c = g.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]; I = g.node("ShaderNodeHairInfo"); c = g.v("SCALE", c, scale=g.add(.75, g.mul(I.outputs["Random"], .5))); b = g.node("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="COLOR"); g.put(b.inputs["Color"], c); b.inputs["Roughness"].default_value = .30; b.inputs["Radial Roughness"].default_value = .45; b.inputs["Random Roughness"].default_value = .3; b.inputs["Offset"].default_value = math.radians(2.5); return g.done(b.outputs[0])


MATS = {"hair2_strand": material, "hair2_mass": massmat}


def show(sc, p, M, loc, yaw, mats, level=0):
    """for headshow.py: poses the strands and makes the curves"""
    import bpy
    d = grow(p, p.get("hat"), level); P = d["P"].astype(float); n, k = P.shape[:2]; X = sum(d["W"][..., a, None] * (P @ M[J[b]][0].T + M[J[b]][1]) for a, b in enumerate(("Head", "Neck", "Spine1"))); hc = bpy.data.hair_curves.new("hair"); hc.add_curves([k] * n); hc.attributes["position"].data.foreach_set("vector", X.astype("f4").ravel()); r = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); r.data.foreach_set("value", d["r"].ravel()); c = hc.attributes.new("col", "FLOAT_COLOR", "CURVE"); c.data.foreach_set("color", np.c_[d["col"], np.ones(n)].astype("f4").ravel())
    from crowd2 import headshow, show as sh
    for q in mass(p, p.get("hat")): mats.setdefault(q["mat"], None); mats[q["mat"]] = mats[q["mat"]] or MATS[q["mat"]](); sh.add(sc, "mass", headshow.pose(M, q["V"], q["W"]), q["Q"], mats[q["mat"]], q["col"], q["V"], None, loc, yaw)
    if level > 1: return
    if "hair2_strand" not in mats: mats["hair2_strand"] = material()
    hc.materials.append(mats["hair2_strand"]); o = bpy.data.objects.new("hair", hc); o.location, o.rotation_euler = loc, (0, 0, math.radians(yaw)); sc.collection.objects.link(o); return o


if __name__ == "__main__":
    bare = "nohat" in sys.argv; loose = bare or "nocloth" in sys.argv; sys.argv = [a for a in sys.argv if a not in ("nohat", "nocloth")]
    from crowd2 import cast2
    want = "want" in sys.argv; sys.argv = [a for a in sys.argv if a != "want"]
    for w in (sys.argv[1:] if sys.argv[1:] != ["cast"] else list(cast2.CAST)): q = dict(cast2.CAST[w]); q.update(q.get('want', {}) if want else {}); q.update(dict(cloth=False) if loose else {}); h = None if bare else q.get("hat"); [grow(q, h, l) for l in ((0,) if bare else (0, 1))]; mass(q, h)
