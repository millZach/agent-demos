"""The nucleus as a cluster of soap bubbles: every bubble is a ball cut off by the flat walls it shares with its neighbours (where two balls overlap, the wall lies in the plane their surfaces cross in, exactly like in a real cluster).
frame(S, t, w, first) -> caps and walls (one skin each), the seams where walls meet, three beads on cords in every bubble, a halo of light round each trio. numpy + numba, no Blender."""
import math
import numpy as np, numba as nb
from sim import *
_r = np.random.default_rng(404); _A = screen(8.4)[2]
def _one(i):
    n = nrm(_A * _r.choice([-1, 1]) * 1.15 + _r.standard_normal(3) * .75); e = nrm(np.cross(n, _r.standard_normal(3))); return dict(n=n, e=e, g=np.cross(n, e), ax=nrm(_r.standard_normal(3)), w=_r.uniform(2.5, 4.4) * _r.choice([-1, 1]), p=_r.uniform(0, 6.283, 14), f=_r.uniform(1.3, 2.5, 8), r=_r.uniform(.172, .222, 3))
TRIO = [_one(i) for i in range(N)]; TILT = nrm(_r.standard_normal((N, 3))) * _r.uniform(.05, .42, (N, 1)); TILT[0] = 0; GLINT = np.array([1., 1., .5, 1., .15, .8, .4, 1., .3, .9, .2, .7, 1., .5, .15, .8])                      # which way the glint of a bubble is turned, how strong it is
_t = np.random.default_rng(77); TURN = [(lambda a, b, w: (a, nrm(b - a * (a @ b)), w))(nrm(_t.standard_normal(3)), _t.standard_normal(3), _t.uniform(.25, .7) * _t.choice([-1, 1])) for _ in range(N)]
def rot(v, ax, a): return v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * (ax @ v) * (1 - math.cos(a))

_o = np.argsort(np.linalg.norm(REST, axis=1)); FIRST = np.empty(N); FIRST[_o] = 5.98 + .66 * np.arange(N) / N; FROM1 = np.linalg.norm(REST - REST[1], axis=1)
def wake(i, t):
    """how much of its light a bubble has: the neighbours come up out of the dark one after the other from 6.2 s on, then the pair arrives in bubble 1 and its light runs through the whole cluster"""
    if i == 0: return 1.
    b = .50 * float(sm(t, FIRST[i], FIRST[i] + .95)) + .50 * float(sm(t, SWALLOW + .06 + .11 * FROM1[i], SWALLOW + .42 + .13 * FROM1[i])); return b + (.26 * math.exp(-((t - SWALLOW - .28) / .15) ** 2) if i == 1 else .16 * math.exp(-((t - SWALLOW - .30 - .12 * FROM1[i]) / .13) ** 2))

def planes(C, R, i):
    """the walls of bubble i: direction, distance from its middle, neighbour"""
    v = C - C[i]; l = np.linalg.norm(v, axis=1); j = np.flatnonzero((l < R[i] + R) & (l > 1e-6)); l = l[j]; return v[j] / l[:, None], (l * l + R[i] ** 2 - R[j] ** 2) / (2 * l), j
def inside(P, r, n, d, room=.035):
    """keeps beads off the walls: pushed back softly before they touch"""
    for _ in range(2):
        for a, b in zip(n, d): e = P @ a + r + room - b; P = P - np.log1p(np.exp(np.clip(e / .02, -40, 40)))[:, None] * .02 * a
    return P
def beads_of(i, t, C, R):
    """the three beads of bubble i at time t, in the world, and the knot"""
    q = TRIO[i]; far = float(sm(t, 8.35, 9.15)); a = .5 * math.sin(.8 * t + q["p"][0]); e, g, n = (rot(q[k], q["ax"], a) for k in "egn"); P = np.zeros((3, 3))
    for k in range(3): u = q["w"] * t + 2.0944 * k + q["p"][1] + .26 * math.sin(q["f"][k] * t + q["p"][2 + k]); P[k] = (math.cos(u) * e + math.sin(u) * g) * (.425 + .065 * math.sin(q["f"][3 + k] * t * 1.5 + q["p"][5 + k])) + n * .11 * math.sin(q["f"][k] * 1.4 * t + q["p"][8 + k])
    P *= R[i] * (1 - .62 * far); n_, d, _ = planes(C, R, i); P = inside(P, q["r"] * R[i], n_, d); return P + C[i], P.mean(0) * .4 + C[i], q["r"] * R[i]
def strings(i, t, at, pair=None):
    """three cords from the knot to the beads (slots 1, 2, 3); they have weight, so the middle lags behind. pair = (bead 0, bead 4, their cord) while they are on their way into this bubble"""
    n = 11 if pair is None else pair[2].shape[0]; u = np.linspace(0, 1, n); Q = np.zeros((4, n, 4)); Q[3] = (60, 60, 60, 1e-4); now = beads_of(i, t, *at(t)); lag = .16 * (1 - u) * np.sin(math.pi * np.minimum(u + .15, 1.)); k_ = np.linspace(0, n - 1, 11).astype(int); s = np.array([beads_of(i, t - lag[k], *at(t))[0] for k in k_]); s = np.stack([[np.interp(u, u[k_], s[:, a, b]) for b in range(3)] for a in range(3)]).transpose(2, 0, 1); r = .029 * (1 + .95 * np.exp(-(u / .19) ** 2) + .85 * np.exp(-((1 - u) / .19) ** 2))
    for k in range(3): Q[k, :, :3] = now[1] + (s[:, k] - now[1]) * u[:, None]; Q[k, :, 3] = r * (1 + .14 * np.sin(6.283 * (1.3 * u - 1.4 * t + .37 * k + .2 * i))) * TRIO[i]["r"][k] / .2
    B = np.zeros((5, 4)); B[:, 3] = .01; B[1:4, :3] = now[0]; B[1:4, 3] = now[2]; kn = np.r_[now[1], .052 * now[2].mean() / .2, 1.]
    if i == 1: B[1 + TAKE, 3] *= 1 + .20 * math.exp(-((t - SWALLOW - .50) / .17) ** 2)                          # it has just taken the pair in, swells and calms down
    if pair is not None:                                         # both beads run into the nearest bead of the trio: three drops become one
        g = float(sm(t, SWALLOW + .02, SWALLOW + .44)); e = float(sm(t, SWALLOW + .20, SWALLOW + .56)); m = B[1 + TAKE, :3].copy(); c = pair[2].copy(); c[:, :3] += (m - c[:, :3]) * g; c[:, 3] *= 1 - .9 * e; Q[3] = c
        for j, x in ((0, pair[0]), (4, pair[1])): B[j, :3] = x[:3] + (m - x[:3]) * g; B[j, 3] = max(x[3] * (1 - .95 * e), .0102)
    return Q, B, kn
SHINE = np.random.default_rng(12).uniform(.60, 1.06, (N, 5)); SHINE[0] = 1.; _b = np.random.default_rng(13).uniform(0, 6.283, (N, 5)); _w = np.random.default_rng(14).uniform(1.6, 3.6, (N, 5))
def breath(i, t):
    """how bright each of the five beads of a bubble is: no two alike, and each breathes in its own time (ours stays as it was until 7.4 s)"""
    k = float(sm(t, 7.4, 8.2)) if i == 0 else 1.; f = SHINE[i] * (1 + .16 * np.sin(_w[i] * t + _b[i])); f[[0, 4]] = 1.; return 1 + (f - 1) * k
TAKE = 1                                                         # which of the three beads takes the pair in

# ---------------------------------------------------------------- caps and walls
def grid(nu, nv, axis):
    w = nrm(np.asarray(axis, float)); e = nrm(np.cross(w, [.3, .2, .9])); g = np.cross(w, e); th = np.linspace(.002, math.pi - .002, nv + 1)[:, None, None]; ph = (2 * np.pi * np.arange(nu) / nu)[None, :, None]; D = np.sin(th) * (np.cos(ph) * e + np.sin(ph) * g) + np.cos(th) * w
    i, j = np.meshgrid(np.arange(nv), np.arange(nu), indexing="ij"); return D.reshape(-1, 3), np.stack([i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu], -1).reshape(-1, 4).astype(np.int32)
def cut(C, R, i, D, wob=0.):
    """how far bubble i reaches in the directions D, which wall ends it there (-1 = its own round skin), and how near the next one is"""
    n, d, j = planes(C, R, i); H = np.full((len(D), len(j) + 1), 99.); H[:, 0] = R[i] * (1 + wob)
    if len(j): c = D @ n.T; H[:, 1:] = np.where(c > 1e-4, d / np.maximum(c, 1e-4), 99.)
    k = H.argmin(1); r = H[np.arange(len(D)), k]; H[np.arange(len(D)), k] = 98.; return r, np.r_[-1, j][k], H.min(1) - r
WAVE = [(nrm(v) * k, nrm(e), w, p) for v, e, k, w, p in zip(_r.standard_normal((6, 3)), _r.standard_normal((6, 3)), (1.3, 1.7, 2.2, 1.5, 2.6, 3.1), (5.2, 6.7, 8.8, 4.1, 10.3, 12.), _r.uniform(0, 6.28, 6))]
def warp(X, t):
    """the whole cluster trembles as one: walls, seams and skins move by the same soft field, so they always stay joined"""
    a = .020 * float(sm(t, 8.1, 8.8)); return X + sum(np.sin(X @ k + w * t + p)[:, None] * e * a for k, e, w, p in WAVE) if a > 0 else X
REACH = .70                                                      # the amber swallows light: a skin shines near a bead and is dark further away
@nb.njit(fastmath=True, parallel=True, cache=True)
def lamps(P, B):
    """light that reaches the points P from all beads B (x y z strength)"""
    out = np.empty(len(P), np.float32)
    for i in nb.prange(len(P)):
        s = 0.
        for k in range(len(B)): r2 = (P[i, 0] - B[k, 0]) ** 2 + (P[i, 1] - B[k, 1]) ** 2 + (P[i, 2] - B[k, 2]) ** 2; s += B[k, 3] / (r2 + .045) * math.exp(-math.sqrt(r2) / REACH)
        out[i] = s
    return out

# ---------------------------------------------------------------- seams
def runs(P, C, R, skip):
    """pieces of a closed line that lie outside all other bubbles"""
    o = np.array([k for k in range(len(R)) if k not in skip]); f = ((P[:, None] - C[o][None]) ** 2).sum(2) - R[o] ** 2; f = f.min(1); m = len(P)
    if (f > 0).all(): return [np.r_[P, P[:1]]]
    if (f <= 0).all(): return []
    s = int(np.flatnonzero(f <= 0)[0]); P, f = np.roll(P, -s, 0), np.roll(f, -s); P, f = np.r_[P, P[:1]], np.r_[f, f[:1]]; out = []; a = None
    for i in range(m):
        if f[i] <= 0 < f[i + 1]: a = [P[i] + (P[i + 1] - P[i]) * (f[i] / (f[i] - f[i + 1]))]
        elif f[i] > 0 >= f[i + 1]: a += [P[i], P[i] + (P[i + 1] - P[i]) * (f[i] / (f[i] - f[i + 1]))]; out.append(np.array(a)); a = None
        elif f[i] > 0 and a is not None: a.append(P[i])
    return out
def seams(C, R):
    """all lines where skins meet: rings where two bubbles touch (their outer edge), straight lines where three walls meet"""
    n = len(R); L = np.linalg.norm(C[:, None] - C[None], axis=2); on = (L < R[:, None] + R[None]) & (L > 1e-6); out = []; ph = np.linspace(0, 2 * np.pi, 168, endpoint=False)[:, None]
    for i in range(n):
        for j in range(i + 1, n):
            if not on[i, j]: continue
            v = (C[j] - C[i]) / L[i, j]; d = (L[i, j] ** 2 + R[i] ** 2 - R[j] ** 2) / (2 * L[i, j]); q = R[i] ** 2 - d * d
            if q < 4e-4: continue
            e = nrm(np.cross(v, [.31, .22, .93])); g = np.cross(v, e); p0 = C[i] + v * d; out += [(p, (i, j), min(1., math.sqrt(q) / .30)) for p in runs(p0 + math.sqrt(q) * (np.cos(ph) * e + np.sin(ph) * g), C, R, (i, j))]
            for k in range(j + 1, n):
                if not (on[i, k] and on[j, k]): continue
                b = (C[k] - C[i]) / L[i, k]; h = (L[i, k] ** 2 + R[i] ** 2 - R[k] ** 2) / (2 * L[i, k]); u = np.cross(v, b); l = np.linalg.norm(u)
                if l < 1e-4: continue
                u /= l; x = C[i] + np.linalg.lstsq(np.array([v, b, u]), np.array([d, h, 0.]), rcond=None)[0]; m = (x - C[i]) @ u; D = m * m - ((x - C[i]) @ (x - C[i]) - R[i] ** 2)
                if D <= 0: continue
                s0, s1 = -m - math.sqrt(D), -m + math.sqrt(D)
                for o in range(n):
                    if o in (i, j, k): continue
                    A = ((x - C[o]) @ (x - C[o]) - R[o] ** 2) - ((x - C[i]) @ (x - C[i]) - R[i] ** 2); K = 2 * u @ (C[i] - C[o])                       # power of o minus power of i along the line: must stay above 0
                    if abs(K) < 1e-9: s1 = s1 if A > 0 else s0 - 1
                    elif K > 0: s0 = max(s0, -A / K)
                    else: s1 = min(s1, -A / K)
                if s1 - s0 > .004: out.append((x + u * np.linspace(s0, s1, max(int((s1 - s0) / .06), 2) + 1)[:, None], (i, j, k), .8))
    return out
def tube(P, r, ns=8):
    T = np.gradient(P, axis=0); T = nrm(T); o = nrm(np.cross(T[0], [.2, .9, .3])); O = []
    for a in T: o = nrm(o - a * (a @ o)); O.append(o)
    O = np.array(O); U = np.cross(T, O); a = np.linspace(0, 2 * np.pi, ns, endpoint=False); V = (P[:, None] + (O[:, None] * np.cos(a)[None, :, None] + U[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]).reshape(-1, 3); m = len(P); i, j = np.meshgrid(np.arange(m - 1), np.arange(ns), indexing="ij")
    return V, np.stack([i * ns + j, i * ns + (j + 1) % ns, (i + 1) * ns + (j + 1) % ns, (i + 1) * ns + j], -1).reshape(-1, 4).astype(np.int32)

def join(parts):
    n = np.cumsum([0] + [len(p[0]) for p in parts]); return [np.concatenate([p[0] for p in parts]), np.concatenate([p[1] + b for p, b in zip(parts, n)]).astype(np.int32)] + [np.concatenate([p[k] for p in parts]) for k in range(2, len(parts[0]))]

def beads(B, t):
    """all beads as lamps: x y z strength"""
    k = np.array([wake(i, t) for i in range(len(B))]); x = np.c_[B.reshape(-1, 4)[:, :3], (.085 * (B[:, :, 3] / .21) ** 2 * k[:, None] * np.array([breath(i, t) for i in range(len(B))])).ravel()]; return x[B.reshape(-1, 4)[:, 3] > .0101] if (B[:, :, 3] > .0101).any() else np.zeros((1, 4))
def rest(i, D, t): e1, e2, wr = TURN[i]; an = wr * t; k = np.cross(e1, e2); return np.c_[D @ e1 * math.cos(an) + D @ e2 * math.sin(an), -(D @ e1) * math.sin(an) + D @ e2 * math.cos(an), D @ k] * RAD[i] + 7. * i          # where a point sits on the slowly turning ball: textures hang on it

def frame(at, t, w, who, B, back, wob=lambda i, D, t: 0., extra=()):
    """at(t) -> middles and radii of all bubbles. who = bubbles whose skins are drawn here. B = all beads (bubbles, 5, 4). back = direction away from the lens. wob = trembling of a skin. extra = skins made elsewhere"""
    d = 1 / 480; C, R = at(t); C0, R0 = at(t - d); C1, R1 = at(t + d); nu, nv = (112, 72) if t < 7. else (176, 116) if w < 16 else (120, 80) if w < 40 else (72, 48); D, Q = grid(nu, nv, -back); r = {}; parts = []; lamp = beads(B, t)
    for i in who:
        a, k, e = cut(C, R, i, D, wob(i, D, t)); V = C[i] + D * a[:, None]; V0 = warp(C0[i] + D * cut(C0, R0, i, D, wob(i, D, t - d))[0][:, None], t - d); V1 = warp(C1[i] + D * cut(C1, R1, i, D, wob(i, D, t + d))[0][:, None], t + d); mine = ~((k[Q] >= 0) & (k[Q] < i)).all(1)                      # a shared wall is drawn once, by the one with the lower number
        used = np.unique(Q[mine]); new = np.full(len(D), -1); new[used] = np.arange(len(used))
        L = lamps(V[used], lamp); parts.append((warp(V[used], t), new[Q[mine]], (V1 - V0)[used] / (2 * d), np.c_[L, (k[used] >= 0).astype(float), np.exp(-(e[used] / .045) ** 2)], rest(i, D[used], t), np.repeat(TILT[i][None], len(used), 0) * 1., np.full(len(used), GLINT[i])))
    parts += list(extra)
    if parts: r["fv"], r["fq"], r["fvel"], r["flight"], r["frest"], r["ftilt"], r["fglint"] = join(parts)
    # ---- seams
    parts = []; px = w / 1920; M = (C1 - C0) / (2 * d)
    for P, who_, k in seams(C, R):
        n = len(P); fat = 1 + .28 * np.sin(P @ [5.1, 3.2, 2.2] + 2.3 * t) * np.sin(P @ [-2.4, 4.6, 3.9] - 3.1 * t); V, q = tube(P, np.maximum(.0150 * fat * (k if len(who_) == 2 else .85), .95 * px * min(k * 1.5, 1)), 8); W0, W1 = warp(V, t - d), warp(V, t + d); parts.append((warp(V, t), q, (W1 - W0) / (2 * d) + M[list(who_)].mean(0), lamps(V, lamp)))
    if parts: r["ev"], r["eq"], r["evel"], r["elight"] = join(parts)
    # ---- halo: a ball inside every bubble, never through a wall
    D, Q = grid(40, 24, -back); parts = []
    for i in range(len(R)):
        n, dd, _ = planes(C, R, i); b = min(.93 * R[i], (dd.min() - .02) if len(dd) else 9.); parts.append((C[i] + D * b, Q, np.repeat(M[i][None], len(D), 0), np.full(len(D), i, np.int8)))
    r["gv"], r["gq"], r["gvel"], r["gball"] = join(parts); r["gwake"] = np.array([wake(i, t) for i in range(len(R))], np.float32)[r["gball"]]; return r
