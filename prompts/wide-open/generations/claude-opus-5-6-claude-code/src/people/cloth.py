"""Clothes: cut as loose shapes round the standing body, then hung on it with a small cloth solver while the body moves into its pose.
A garment set is one particle system (all layers of one person feel each other)."""
import math, time
import numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation, Slerp
import core
from core import part, ball, rod
from body import IX, BONES, PARENT, pose_parts

X_, Y_, Z_ = np.eye(3)


# ------------------------------------------------------------------ solver
@njit(cache=True, fastmath=True)
def solve_edges(X, w, E, L, C, lam, dt2):
    for e in range(len(E)):
        i, j = E[e, 0], E[e, 1]; wi, wj = w[i], w[j]; s = wi + wj
        if s == 0:
            continue
        dx, dy, dz = X[i, 0] - X[j, 0], X[i, 1] - X[j, 1], X[i, 2] - X[j, 2]; d = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12; c = d - L[e]; a = C[e]
        if a < 0:                                              # only resists stretching
            if c < 0:
                continue
            a = -a
        a = a / dt2; dl = (-c - a * lam[e]) / (s + a); lam[e] += dl; k = dl / d
        X[i, 0] += wi * k * dx; X[i, 1] += wi * k * dy; X[i, 2] += wi * k * dz; X[j, 0] -= wj * k * dx; X[j, 1] -= wj * k * dy; X[j, 2] -= wj * k * dz


@njit(cache=True, parallel=True, fastmath=True)
def body_hit(X, Xo, P, G, near, nn, thick, mu, floor):
    e = .003
    for i in prange(len(X)):
        n = nn[i]
        if n > 0:
            x, y, z = X[i]; d = field_near(P, G, near[i], n, x, y, z)
            if d < thick[i]:
                a = field_near(P, G, near[i], n, x + e, y - e, z - e); b = field_near(P, G, near[i], n, x - e, y - e, z + e); c = field_near(P, G, near[i], n, x - e, y + e, z - e); f = field_near(P, G, near[i], n, x + e, y + e, z + e); gx, gy, gz = a - b - c + f, -a - b + c + f, -a + b - c + f; l = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-12
                gx /= l; gy /= l; gz /= l; q = min(.012, thick[i] - d); X[i, 0] += gx * q; X[i, 1] += gy * q; X[i, 2] += gz * q
                mx, my, mz = X[i, 0] - Xo[i, 0], X[i, 1] - Xo[i, 1], X[i, 2] - Xo[i, 2]; mn = mx * gx + my * gy + mz * gz; mx -= mn * gx; my -= mn * gy; mz -= mn * gz; m = math.sqrt(mx * mx + my * my + mz * mz) + 1e-12; k = min(1.0, mu * q / m + .02); X[i, 0] -= mx * k; X[i, 1] -= my * k; X[i, 2] -= mz * k
        if X[i, 2] < floor + thick[i]:
            X[i, 2] = floor + thick[i]; X[i, 0] = Xo[i, 0] + .35 * (X[i, 0] - Xo[i, 0]); X[i, 1] = Xo[i, 1] + .35 * (X[i, 1] - Xo[i, 1])


@njit(cache=True, fastmath=True)
def field_near(P, G, idx, n, x, y, z):
    d = 1e3
    for m in range(n):
        q = P[idx[m]]; d = core.smin(d, core.one(q, x, y, z), min(q[18], .02)) if d < 900 else core.one(q, x, y, z)
    return d


@njit(cache=True, parallel=True, fastmath=True)
def nearest_parts(P, X, reach, most):
    near = np.zeros((len(X), most), np.int64); nn = np.zeros(len(X), np.int64); dist = np.empty(len(X))
    for i in prange(len(X)):
        n = 0; dm = 1e3
        for q in range(len(P)):
            d = core.one(P[q], X[i, 0], X[i, 1], X[i, 2]); dm = min(dm, d)
            if d < reach and n < most:
                near[i, n] = q; n += 1
        nn[i] = n; dist[i] = dm
    return near, nn, dist


@njit(cache=True, fastmath=True)
def pairs_apart(X, w, A, r):
    for e in range(len(A)):
        i, j = A[e, 0], A[e, 1]; dx, dy, dz = X[i, 0] - X[j, 0], X[i, 1] - X[j, 1], X[i, 2] - X[j, 2]; d2 = dx * dx + dy * dy + dz * dz
        if d2 < r * r:
            s = w[i] + w[j]
            if s == 0:
                continue
            d = math.sqrt(d2) + 1e-12; k = .5 * (r - d) / d / s; X[i, 0] += w[i] * k * dx; X[i, 1] += w[i] * k * dy; X[i, 2] += w[i] * k * dz; X[j, 0] -= w[j] * k * dx; X[j, 1] -= w[j] * k * dy; X[j, 2] -= w[j] * k * dz


class Cloth:
    """Several garments together. add(V, F, ...) then step()."""
    def __init__(s):
        s.X = np.zeros((0, 3)); s.E, s.L, s.C, s.F, s.parts, s.rest, s.th, s.pin = [], [], [], [], [], [], [], []; s.n = 0; s.sleeve = None

    def add(s, V, F, rest=None, bend=3e-5, shear=2e-6, thick=.004, name="", shrink=1.0, stretch=1e-8, hold=None):
        R = (V if rest is None else rest) * shrink; e = core.edges(F); d = np.concatenate([F[:, [0, 2]], F[:, [1, 3]]]); st, l = core.near(F, len(V)); b = opposite(R, st, l); L = lambda q: np.linalg.norm(R[q[:, 0]] - R[q[:, 1]], axis=1)
        for q, c in ((e, stretch), (d, shear), (b, bend)):
            s.E.append(q + s.n); s.L.append(L(q)); s.C.append(np.full(len(q), c))
        s.parts.append((name, s.n, s.n + len(V), F)); s.X = np.concatenate([s.X, V]); s.rest.append(R); s.th.append(np.full(len(V), thick)); s.pin.append(np.zeros(len(V), bool) if hold is None else hold); s.n += len(V); return s.n - len(V)

    def add_rope(s, V, closed=True, thick=.004, name="", hold=None, bend=1e-6):
        """A string of beads: points in a row."""
        n = len(V); i = np.arange(n if closed else n - 1); e = np.stack([i, (i + 1) % n], 1); b = np.stack([i, (i + 2) % n], 1) if closed else np.stack([i[:-1], i[:-1] + 2], 1); step = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1).mean()
        for q, c, L in ((e, 1e-9, step), (b, -bend, step * 1.6)):
            s.E.append(q + s.n); s.L.append(np.full(len(q), L)); s.C.append(np.full(len(q), c))
        s.parts.append((name, s.n, s.n + n, np.zeros((0, 4), np.int64))); s.X = np.concatenate([s.X, V]); s.rest.append(np.stack([np.arange(n) * step, 0 * i[:1].repeat(n), 0 * i[:1].repeat(n)], 1).astype(float)); s.th.append(np.full(n, thick)); s.pin.append(np.zeros(n, bool) if hold is None else hold); s.n += n

    def finish(s, spacing):
        s.E, s.L, s.C = np.concatenate(s.E), np.concatenate(s.L), np.concatenate(s.C); s.th = np.concatenate(s.th); r = np.random.default_rng(1).permutation(len(s.E)); s.E, s.L, s.C = s.E[r].astype(np.int64), s.L[r], s.C[r]
        s.V = np.zeros_like(s.X); s.pin = np.concatenate(s.pin); s.w = np.where(s.pin, 0., 1.); s.R = np.concatenate([q + 50. * i for i, q in enumerate(s.rest)]); s.r = spacing; s.pair = np.zeros((0, 2), np.int64)

    def look(s, P, G, W):
        """Nearest body parts and carrying bones, once per frame or so."""
        s.near, s.nn, s.dist = nearest_parts(P, s.X, .05, 24); q = cKDTree(s.X).query_pairs(s.r * 1.6, output_type="ndarray")
        if len(q):
            far = np.linalg.norm(s.R[q[:, 0]] - s.R[q[:, 1]], axis=1) > s.r * 2.1; s.pair = q[far].astype(np.int64)

    def carry(s, W0, W1, bw, amount):
        D = np.einsum("bij,bjk->bik", W1, np.linalg.inv(W0)); M = np.einsum("nb,bij->nij", bw, D); Y = np.einsum("nij,nj->ni", M[:, :3, :3], s.X) + M[:, :3, 3]; s.X += (Y - s.X) * amount[:, None]

    def step(s, P, G, dt=1 / 60, sub=8, gravity=9.8, drag=1.5, mu=.45, floor=0., pins=None):
        h = dt / sub; k = math.exp(-drag * h)
        for _ in range(sub):
            Xo = s.X.copy(); s.V[:, 2] -= gravity * h; s.V *= k; sp = np.linalg.norm(s.V, axis=1); s.V *= np.minimum(1, 6 / np.maximum(sp, 1e-9))[:, None]; s.X = s.X + s.V * h * (s.w > 0)[:, None]
            if pins is not None:
                s.X[pins[0]] += (pins[1] - s.X[pins[0]]) * pins[2]
            lam = np.zeros(len(s.E)); solve_edges(s.X, s.w, s.E, s.L, s.C, lam, h * h); solve_edges(s.X, s.w, s.E, s.L, s.C, lam, h * h); pairs_apart(s.X, s.w, s.pair, s.r * .95); body_hit(s.X, Xo, P, G, s.near, s.nn, s.th, mu, floor); s.V = (s.X - Xo) / h


def opposite(V, st, l):
    """For every point the pairs of neighbours that lie across from each other: resists folding."""
    out = []
    for i in range(len(st) - 1):
        n = l[st[i]:st[i + 1]]
        if len(n) < 3:
            continue
        d = V[n] - V[i]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; c = d @ d.T
        for a in range(len(n)):
            b = int(np.argmin(c[a]))
            if c[a, b] < -.55:
                out.append((min(n[a], n[b]), max(n[a], n[b])))
    return np.unique(np.array(out, np.int64), axis=0)


# ------------------------------------------------------------------ cutting
def trim(V, F, g, P, G, h):
    """Cuts a mesh where g(V) < 0 and pulls the new edge onto g = 0, on the surface of the parts."""
    v = g(V); V, F, u = core.keep(V, F, v > 0); rim = np.flatnonzero(core.border(F, len(V))); rim = rim[g(V[rim]) < h * 1.5]
    for _ in range(4):
        x = V[rim]; e = h * .2; d = g(x); gr = np.stack([(g(x + a * e) - g(x - a * e)) / (2 * e) for a in np.eye(3)], 1); n = core.grad(P, G, x, h * .4); t = gr - n[:, :3] * (gr * n[:, :3]).sum(1)[:, None]; t2 = (t * t).sum(1)[:, None] + 1e-6; x = x - t * np.clip(d[:, None] / t2, -h * 1.5, h * 1.5); n = core.grad(P, G, x, h * .4); V[rim] = x - n[:, :3] * np.clip(n[:, 3:], -h, h)
    return V, F


def garment(p, kind, h=.0105, ease=.022, sleeve=.45, hem=.12, neck=.068, scoop=.0, leg=.9, flare=.0):
    """Loose shape in the rest pose. sleeve: how far down the arm (0 shoulder, .53 elbow, 1 wrist). hem: metres below the hip joint. leg: 0 hip to 1 ankle."""
    P0, G0 = p.parts(head=False, fine=False, hands="simple"); u, wx, wy, J, Z = p.u, p.wx, p.wy, p.J, p.Z; Q = []; add = P0[P0[:, 20] % 2 == 0]; TOR = [IX[b] for b in ("hips", "spine", "spine2", "chest")]; hz = J["thighR"][2]; X, Y = (1, 0, 0), (0, 1, 0)
    if kind == "top":
        for q in add:
            b, g = int(q[21]), int(q[19])
            if g == 0 and b in TOR:
                r = q.copy(); r[12:18] += ease * u; r[18] = .07 * u; Q.append(r)
            elif sleeve > 0 and b in [IX[x + S] for x in ("arm", "fore", "twist") for S in "RL"]:
                r = q.copy(); r[12:18] += (ease * .85 + flare * .2) * u; r[18] = .04 * u; Q.append(r)
        low = hz - hem * p.st; wa, da = (.170 + .02 * p.fem + .02 * max(0, p.fat) + flare) * wx, (.128 + .035 * max(0, p.fat) + .012 * p.fem + flare) * wy; Q.append(part((0, -.012 * wy, Z(1.12)), (0, -.010 * wy, low - .04), X, Y, (wa * .96, da * .97), (wa * 1.03, da * 1.05), .04 * u, .07 * u, 0, 0, IX["hips"])); Q = np.array(Q); G = G0.copy(); G[1:3, 0] = .07 * u; G[1:3, 4] = .24 * u
        lo, hi = core.bounds(Q, .03); V, F = core.mesh(Q, G, lo, hi, h, 5); nc = J["neck"] + np.array([0, .012 * wy + scoop * .35, .020 * u]); nr = neck * p.hs * (.6 + .4 * wx / u)
        AR, TR = [IX[x + S] for x in ("arm", "fore", "twist", "hand") for S in "RL"], TOR + [IX[b] for b in ("thighR", "thighL")]
        def g(v):
            bd = core.bonedist(P0, v, len(IX)); onarm = bd[:, AR].min(1) < bd[:, TR].min(1)          # the sleeve's end must not cut the sides of a long shirt
            a = v[:, 2] - low - .012 * np.cos(np.arctan2(v[:, 0], v[:, 1]) * 2); q = (v - nc) * np.array([1, .92, .62]); q[:, 1] *= np.where(q[:, 1] > 0, 1 / (1 + scoop * 8), 1); d = np.minimum(a, np.where(v[:, 2] > nc[2] - .09 * u, np.linalg.norm(q, axis=1) - nr, 1.))
            for S in "RL":
                a, w = J["arm" + S], J["hand" + S]; e = (w - a) / np.linalg.norm(w - a); t = (v - a) @ e; L = np.linalg.norm(w - a); near = np.abs(v[:, 0]) > abs(a[0]) - .06 * u; cut = (max(sleeve, .001) * L - t) if sleeve > 0 else None
                if sleeve > 0:
                    d = np.where(near & (t > 0) & onarm, np.minimum(d, cut), d)
                else:
                    r = np.linalg.norm((v - a - np.array([np.sign(a[0]) * .015 * u, 0, -.018 * u])) * (1, 1, .82), axis=1); d = np.minimum(d, r - .072 * u) if True else d
            return d
        V, F = trim(V, F, g, Q, G, h)
    elif kind == "trousers":
        for q in add:
            b, g = int(q[21]), int(q[19])
            if b == IX["hips"] or (g == 0 and b == IX["spine"]):
                r = q.copy(); r[12:18] += ease * .55 * u; r[18] = .05 * u; Q.append(r)
        for S, x, gi in (("R", 1, 3), ("L", -1, 4)):
            a, k, e = J["thigh" + S], J["shank" + S], J["foot" + S]; m = lambda t, A, B: A + (B - A) * t; gg = p.g; Q.append(rod(m(.05, a, k), m(.6, a, k), ((.083 + ease) * gg, (.090 + ease) * gg), ((.066 + ease * 1.3) * gg, (.070 + ease * 1.3) * gg), k=.06 * u, g=gi, bone=IX["thigh" + S])); Q.append(rod(m(.6, a, k), m(.2, k, e), ((.066 + ease * 1.3) * gg, (.070 + ease * 1.3) * gg), ((.060 + ease * 1.25 + flare) * gg, (.062 + ease * 1.25 + flare) * gg), k=.06 * u, g=gi, bone=IX["thigh" + S], bone2=IX["shank" + S])); Q.append(rod(m(.2, k, e), m(1.1, k, e), ((.060 + ease * 1.25 + flare) * gg, (.062 + ease * 1.25 + flare) * gg), ((.050 + ease * 1.3 + flare * 1.5) * gg, (.052 + ease * 1.3 + flare * 1.5) * gg), k=.06 * u, g=gi, bone=IX["shank" + S]))
        Q = np.array(Q); G = G0.copy(); G[3:5, 0] = .05 * u; G[3:5, 4] = .30 * u; lo, hi = core.bounds(Q, .03); V, F = core.mesh(Q, G, lo, hi, h, 5); top = Z(1.045)
        def g(v):
            d = top - v[:, 2]
            for S in "RL":
                a, e = J["shank" + S], J["foot" + S]; q = (e - a) / np.linalg.norm(e - a); t = ((v - a) @ q) / np.linalg.norm(e - a); d = np.minimum(d, np.where(np.sign(v[:, 0]) == np.sign(a[0]), ((leg - .53) / .47 - t) * .4, 9))
            return d
        V, F = trim(V, F, g, Q, G, h)
    elif kind == "skirt":                                      # a wrapped cloth: a tube with a little fullness, waist to calf
        top, low = Z(1.05), J["footR"][2] + (1 - leg) * .8; n = int(1.62 * (1 + flare) * (p.H / 1.5) * (1 + .1 * p.fat) / h); m = int((top - low) / h); t = np.linspace(0, 2 * np.pi, n, endpoint=False); a = []
        for j in range(m + 1):
            q = j / m; z = top + (low - top) * q; hipk = min(1, q / .20); rx = ((.150 + .02 * p.fat) + (.045 + .012 * p.fat) * hipk + .115 * q) * wx * 1.02; ry = ((.112 + .03 * p.fat) + (.055 + .015 * p.fat) * hipk + .150 * q) * wy; wav = 1 + .035 * np.sin(t * 11 + q * 2) * q; a.append(np.stack([rx * np.sin(t) * wav, -.012 * wy + ry * np.cos(t) * wav, np.full(n, z)], 1))
        V = np.concatenate(a); i = np.arange(n); F = np.concatenate([np.stack([j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n], 1) for j in range(m)])[:, ::-1]
    return V, F


def path(W, k):
    """Pose between the rest (0) and W (1): every joint turns the short way."""
    R = np.empty((len(BONES), 3, 3)); T = np.empty((len(BONES), 3))
    return R, T


def between(p, W0, W1, q):
    """Pose between two, joint by joint. W0 None = rest."""
    n = len(BONES); W0 = np.repeat(np.eye(4)[None], n, 0) if W0 is None else W0; out = np.empty((n, 4, 4))
    for b in BONES:
        i = IX[b]; par = PARENT[b]
        if par is None:
            A, B = W0[i], W1[i]; R = Slerp([0, 1], Rotation.from_matrix([A[:3, :3], B[:3, :3]]))(q).as_matrix(); j = p.J[b]; x = (A[:3, :3] @ j + A[:3, 3]) * (1 - q) + (B[:3, :3] @ j + B[:3, 3]) * q; m = np.eye(4); m[:3, :3] = R; m[:3, 3] = x - R @ j
        else:
            k = IX[par]; A, B = W0[k][:3, :3].T @ W0[i][:3, :3], W1[k][:3, :3].T @ W1[i][:3, :3]; R = out[k][:3, :3] @ Slerp([0, 1], Rotation.from_matrix([A, B]))(q).as_matrix(); j = p.J[b]; x = out[k][:3, :3] @ j + out[k][:3, 3]; m = np.eye(4); m[:3, :3] = R; m[:3, 3] = x - R @ j
        out[i] = m
    return out


def weights(P, X, soft=.022, top=4):
    """How much every bone carries every point (from the distance to its flesh)."""
    d = core.bonedist(P, X, len(BONES)); m = d.min(1, keepdims=True); s = soft + .25 * np.maximum(0, m); w = np.exp(-(d - m) / s); k = np.sort(w, 1)[:, -top][:, None]; w[w < k] = 0; return w / w.sum(1, keepdims=True)


def smooth_weights(w, F, n, it=4):
    s, l = core.near(F, n)
    for _ in range(it):
        w = .5 * w + .5 * core.average(w, s, l)
    return w


def sheet(nx, ny, f):
    """A cloth of nx by ny points placed by f(u, v), u and v 0 to 1."""
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny), indexing="xy"); V = f(u.ravel(), v.ravel()); i = np.arange(nx - 1); F = np.concatenate([np.stack([j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i], 1) for j in range(ny - 1)]); return V, F


def simplify_body(P):
    """The body as the cloth feels it: no fingers and toes, no cuts."""
    b = P[:, 21].astype(int); skip = [IX[f"f{i}{j}{S}"] for i in range(5) for j in "abc" for S in "RL"] + [IX["toeR"], IX["toeL"], IX["jaw"]]; k = (P[:, 20] % 2 == 0) & ~np.isin(b, skip) & (P[:, 12:16].min(1) > .012); return P[k]


def waist(C, bw):
    """The waistband belongs to the hips."""
    if C.pin.any():
        bw = bw.copy(); bw[C.pin] = 0; bw[C.pin, IX["hips"]] = .75; bw[C.pin, IX["spine"]] = .25
    return bw


def sleeves(p, garments, P, k=.055):
    """The outer side of every sleeve holds to the upper arm, so a raised arm keeps its sleeve. Returns points, rest places, weights, strength."""
    I, V, S = [], [], []; n = 0; AR = [IX[b + s] for b in ("arm", "fore", "twist", "hand") for s in "RL"]; TR = [IX[b] for b in ("hips", "spine", "spine2", "chest", "thighR", "thighL")]
    for g in garments:
        v = g["V"]
        if g["name"] in ("shirt", "tunic", "blouse"):
            d = core.bonedist(P, v, len(BONES)); on = d[:, AR].min(1) < d[:, TR].min(1); st = np.zeros(len(v))
            for s in "RL":
                a, e, w = p.J["arm" + s], p.J["fore" + s], p.J["hand" + s]; L = np.linalg.norm(w - a); x = (w - a) / L; out = np.array([np.sign(a[0]), 0, 0]); out = out - x * (out @ x); out /= np.linalg.norm(out); r = v - a; t = r @ x / L; q = r - np.outer(r @ x, x); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9; side = np.sign(v[:, 0]) == np.sign(a[0]); st = np.maximum(st, side * on * np.clip((q @ out + .35) / .9, 0, 1) * np.clip((t + .02) / .06, 0, 1) * np.clip((.52 - t) / .16, 0, 1))
            i = np.flatnonzero(st > .02); I.append(i + n); V.append(v[i]); S.append(st[i] * k)
        n += len(v)
    if not I:
        return None
    V = np.concatenate(V); d = core.bonedist(P, V, len(BONES)); no = np.ones(len(BONES), bool); no[[IX[b + s] for b in ("clav", "arm", "fore") for s in "RL"]] = False; d[:, no] = 9; w = np.exp(-(d - d.min(1, keepdims=True)) / .03); w[:, no] = 0; w /= w.sum(1, keepdims=True); return np.concatenate(I), V, w, np.concatenate(S)[:, None]


def held(C, W):
    """where the sleeves want to be now"""
    if C.sleeve is None:
        return None
    i, V, w, k = C.sleeve; M = np.einsum("nb,bij->nij", w, W); return i, np.einsum("nij,nj->ni", M[:, :3, :3], V) + M[:, :3, 3], k


def hang(p, W, garments, spacing, extra=None, still=None, log=None, frames=70, settle=70, floor=0., hold=False):
    """garments: list of dict(V, F, name, thick ...). W: bones of the pose in the person's own space. Returns the Cloth."""
    P, G = p.parts(head=False, fine=False, hands="simple"); P = simplify_body(P); C = Cloth()
    for g in garments:
        C.add(**g)
    C.finish(spacing); Wp = between(p, None, W, 0.); t0 = time.time(); C.sleeve = sleeves(p, garments, P) if hold else None
    for f in range(frames + settle):
        q = min(1, (f + 1) / frames); q = q * q * (3 - 2 * q); Wn = between(p, None, W, q) if f < frames else W; Q, H = pose_parts(P, G, Wn)
        if f % 6 == 0:
            Qo, _ = pose_parts(P, G, Wp); bw = weights(Qo, C.X, .03) if f else weights(Qo, C.X, .03); bw = waist(C, bw)
        if f < frames:
            C.carry(Wp, Wn, bw, np.ones(C.n))
        C.look(Q, H, Wn); C.step(Q, H, sub=6, drag=6 if f < frames else 3.0 if f < frames + settle * .6 else 9, floor=floor, pins=held(C, Wn)); Wp = Wn
    if log:
        print(log, C.n, "points hung in %.1f s" % (time.time() - t0), "deepest %.4f" % (C.dist.min()), "stretch %.3f" % np.percentile(np.linalg.norm(C.X[C.E[:, 0]] - C.X[C.E[:, 1]], axis=1)[C.C < 1e-7] / C.L[C.C < 1e-7], 99), flush=True)
    return C, P, G


def again(C, more, ropes, spacing):
    """The same clothes where they hang now, plus more things on top."""
    D = Cloth(); D.E, D.L, D.C = [C.E], [C.L], [C.C]; D.X = C.X.copy(); D.parts = list(C.parts); D.rest = list(C.rest); D.th = [C.th]; D.pin = [C.pin]; D.n = C.n; D.sleeve = getattr(C, "sleeve", None)
    for g in more:
        D.add(**g)
    for g in ropes:
        D.add_rope(**g)
    D.finish(spacing); return D


def settle(C, P, G, W, frames, floor=0., drag=2.5, sub=6):
    Q, H = pose_parts(P, G, W)
    for f in range(frames):
        C.look(Q, H, W); C.step(Q, H, sub=sub, drag=drag if f < frames * .6 else 9, floor=floor, pins=held(C, W))
    return C


def joints(p, W, *names):
    return [W[IX[n]][:3, :3] @ p.J[n] + W[IX[n]][:3, 3] for n in names]


def shoulders_sheet(p, W, h, wide=1.55, long=.80, open_=52, seed=0):
    """A blanket put round the shoulders, open in front. Held along its top edge near the neck."""
    n, a, b = joints(p, W, "neck", "armR", "armL"); u = p.u; ch = W[IX["chest"]][:3, :3]; side = (a - b) / np.linalg.norm(a - b); up = ch[:, 2] * .55 + np.array([0, 0, .45]); up -= side * (up @ side); up /= np.linalg.norm(up); back = np.cross(side, up) * -1; back = back if back @ ch[:, 1] < 0 else -back; r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 3); f_ = 1 + .10 * max(0, p.fat); sh = np.linalg.norm(a - b) / 2
    def f(q, v):
        t = np.radians((q - .5) * 2 * (180 - open_)); s = v * long; k = np.minimum(1, s / (.17 * u)); wob = 1 + .10 * k * np.sin(t * 8 + ph[0]) + .05 * k * np.sin(t * 13 + ph[1]); rx = (.088 * u + (sh + .055 * u * f_ - .088 * u) * k + .05 * np.maximum(0, s - .17)) * wob; ry = (.082 * u + (.125 * u * f_) * k + .06 * np.maximum(0, s - .17)) * wob; z = .055 * u - .030 * u * k - np.maximum(0, s - .15 * u) * .97 + .0 * t
        fr = np.cos(t) < 0; z = z - .03 * u * np.where(fr, -np.cos(t), 0); return n + side * (np.sin(t) * rx)[:, None] + back * (np.cos(t) * ry + .012 * u)[:, None] + up * np.maximum(z, -9)[:, None]
    nx, ny = int(wide / h), int(long / h); V, F = sheet(nx, ny, f); V[:, 2] = np.maximum(V[:, 2], .02 + .004 * r.random(len(V))); g = np.stack(np.meshgrid(np.linspace(0, wide, nx), np.linspace(0, -long, ny), indexing="xy"), -1).reshape(-1, 2); R = np.stack([g[:, 0], 0 * g[:, 0], g[:, 1]], 1); return V, F, R, np.arange(len(V)) < nx


def lap_sheet(p, W, h, wide=.95, long=.72):
    a, b, c = joints(p, W, "shankR", "shankL", "hips"); m = (a + b) / 2; top = max(a[2], b[2]) + .13
    def f(q, v):
        return np.stack([(q - .5) * wide + (m[0] + c[0]) / 2, c[1] + .13 + v * long * .95, np.full(len(q), top + .02) + .01 * np.sin(q * 9) + .08 * (1 - v)], 1)
    nx, ny = int(wide / h), int(long / h); V, F = sheet(nx, ny, f); g = np.stack(np.meshgrid(np.linspace(0, wide, nx), np.linspace(0, long, ny), indexing="xy"), -1).reshape(-1, 2); return V, F, np.stack([g[:, 0], 0 * g[:, 0], g[:, 1]], 1)


def loop(p, W, drop, n, seed=0):
    """A necklace before it falls: a slanted ring in front of the chest."""
    N = joints(p, W, "neck")[0]; R = W[IX["chest"]][:3, :3]; a = np.linspace(0, 2 * np.pi, n, endpoint=False); y = np.cos(a); q = np.stack([np.sin(a) * (.066 + .10 * drop) * p.u, np.where(y > 0, .085 + .035 * y, .085 + .150 * y) * p.u + .025, (.040 - np.maximum(0, y) ** 1.3 * drop * .92 - .03 * (1 + y)) * p.u], 1); return N + q @ R.T
