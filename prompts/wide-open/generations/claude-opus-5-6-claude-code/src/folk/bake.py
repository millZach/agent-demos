"""One person in one movement: flesh, laughing head, clothes that fly and hair that swings, worked out once and kept as 16 phases.
  bash folk/py bake.py who kind [by]        -> folk/cache/<who>_<kind>.npz  (by = who lifts the child)   + a picture look/folk/b_<who>_<kind>.jpg
Everything in metres in the person's space: faces +y, floor z = 0. Phase k of 16 is loop time k/16 of two beats."""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/folk"]
import numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
import fcore as core, fcloth as cloth, fskin, fhair, crew
from fbody import IX, BONES, pose_parts
from fcloth import part, rod
from looks import FACE, WEAR, HAIR

NP, FR, SUB = 16, 54, 8                                      # phases kept, frames of one loop in the cloth, steps in a frame
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); T0 = time.time()
say = lambda *a: print(f"  {time.time() - T0:5.1f} s", *a, flush=True)


# ---------------------------------------------------------------- movement
class Move:
    def __init__(s, who, kind, by=None, n=108):
        s.kind = kind; s.p = crew.person(who); M = lambda ph: (crew.childplace(by, ph)[None] @ crew.bones(who, kind, ph)) if by else crew.bones(who, kind, ph); s.W = np.stack([M(i / n) for i in range(n)]); s.n = n; s.P, s.G = s.p.parts(head=True, fine=False, hands="simple"); s.P = cloth.simplify_body(s.P); s.floor = -9. if kind in ("hang", "held") or who in crew.US else 0.

    def at(s, ph):
        x = ph % 1. * s.n; i = int(x); f = x - i; return s.W[i] * (1 - f) + s.W[(i + 1) % s.n] * f


def skin(W, w, X):
    M = np.einsum("nb,bij->nij", w, W[:, :3]); return np.einsum("nij,nj->ni", M[:, :, :3], X) + M[:, :, 3]


def carried(Q, X, soft, allowed=None, F=None, it=2):
    d = core.bonedist(Q, X, len(BONES))
    if allowed is not None:
        no = np.ones(len(BONES), bool); no[[IX[a] for a in allowed]] = False; d[:, no] = 9
    m = d.min(1, keepdims=True); w = np.exp(-(d - m) / (soft + .2 * np.maximum(0, m))); w[d > 8] = 0; k = np.sort(w, 1)[:, -4][:, None]; w[w < k] = 0; w /= w.sum(1, keepdims=True); return cloth.smooth_weights(w, F, len(X), it) if F is not None else w


def unpose(X, w, W):
    I = np.linalg.inv(W); return np.einsum("nb,bij,nj->ni", w, I[:, :3, :3], X) + w @ I[:, :3, 3]


# ---------------------------------------------------------------- flesh
def flesh(mv, wear, D):
    p = mv.p; u = p.u; W = cloth.between(p, mv.at(.22), mv.at(.75), .5) if wear["mid"] else mv.at(0.); out = []; phases = [mv.at(k / NP) for k in range(NP)]; k0 = D["k"]; zmm = lambda R: (R[:, 2] - D["off"][2]) / D["sc"]
    def put(name, P, G, sel, h, keep, soft, allowed=None, relief=True, it=2, crop=None):
        Q, H = pose_parts(P, G, W); q = Q[sel]; lo, hi = core.bounds(q if crop is None else Q[crop], .012); V, F = core.mesh(q, H, lo, hi, h, 2); w = carried(q, V, soft, allowed); R = unpose(V, w, W); V, F, m = core.keep(V, F, keep(R)); w = cloth.smooth_weights(w[m], F, len(V), it); R = unpose(V, w, W); N = core.normals(V, F); dep = fskin.relief(R, N, p) if relief else np.zeros(len(V)); X = np.empty((NP, len(V), 3), np.float32); st_, l_ = core.near(F, len(V))
        for i, Wk in enumerate(phases):
            Y = skin(Wk, w, R); Qk, Hk = pose_parts(P[sel], G, Wk)
            for _ in range(3):
                g = core.grad(Qk, Hk, Y, .0015); Y -= g[:, :3] * np.clip(g[:, 3:], -.010, .010) * .9
            if name == "body":                                # no rings where two parts of a limb meet
                Y = Y.copy(); edge = core.border(F, len(Y))
                for c in (.6, -.52) * int(os.environ.get("EVEN", 20)):
                    Y += np.where(edge, 0, 1)[:, None] * (core.average(Y, st_, l_) - Y) * c
            X[i] = Y + core.normals(Y, F) * dep[:, None]
        cd = fskin.limb(R, p); out.append(dict(name=name, v=X, f=F, rest=R, cd=cd)); say(name, len(V), "points")
    P, G = p.parts(head=False, fine=False, hands="simple"); Pf, Gf = p.parts(head=False, fine=False, hands="full"); gr = P[:, 19].astype(int); al = {S: (lambda R, S=S: ((R - p.J["arm" + S]) @ (p.J["hand" + S] - p.J["arm" + S])) / np.linalg.norm(p.J["hand" + S] - p.J["arm" + S]) ** 2) for S in "RL"}; far = lambda R: np.max([np.where(np.sign(R[:, 0]) == np.sign(p.J["arm" + S][0]), al[S](R), -9) for S in "RL"], 0); zf = p.J["footR"][2]
    body = (gr <= 4); hem = wear["bare_leg"]; neck = p.J["neck"]; sl = wear["sleeve"]; bot = -157 * k0
    def keep(R):
        a = far(R); arm = (a > -.6) & (a < 1.003) & (np.abs(R[:, 0]) > .08 * u); leg = (R[:, 2] < p.J["shankR"][2] + (1 - hem) * (p.J["thighR"][2] - p.J["shankR"][2]) + .12 * u) & (R[:, 2] > zf + .10 * u); bust = (R[:, 2] > p.Z(.93)) & (np.abs(R[:, 0]) < .24 * u); return (arm | leg & (np.abs(R[:, 0]) < .3) | bust) & (zmm(R) < bot)
    put("body", P, G, body, .0074 * max(.8, u), keep, .018 * u, relief=False, it=4); q = out[-1]; z = zmm(q["rest"]); b = ss(-290 * k0, -180 * k0, z)[:, None]; q["cd"] = q["cd"] * (1 - b) + D["neck"] * b
    bf = Pf[:, 21].astype(int); gf = Pf[:, 19].astype(int); isin = lambda b, *n: np.isin(b, [IX[x] for x in n])
    for S, gi, f0 in (("R", 1, 5), ("L", 2, 10)):
        sel = ((gf == gi) & isin(bf, "twist" + S, "hand" + S, "fore" + S)) | ((gf >= f0) & (gf < f0 + 5)); put("hand" + S, Pf, Gf, sel, .0036 * p.hand, lambda R, S=S: al[S](R) > .985, .0055, ["fore" + S, "twist" + S, "hand" + S] + [f"f{i}{j}{S}" for i in range(5) for j in "abc"], it=1, crop=sel & ~isin(bf, "fore" + S)); g = 3 if S == "R" else 4; sf = isin(bf, "foot" + S, "toe" + S, "shank" + S) & (gf == g); put("foot" + S, Pf, Gf, sf, .0050 * max(.8, u), lambda R: R[:, 2] < zf + .108 * u, .012, ["shank" + S, "foot" + S, "toe" + S])
    return out


# ---------------------------------------------------------------- head
def head(mv, who):
    p = mv.p; Z = np.load(f"{HERE}/folk/cache/head_{who}.npz"); F = np.load(f"{HERE}/folk/cache/headform_{who}.npz"); D = {k: Z[k] for k in Z.files}; D["sc"], D["off"] = float(F["sc"]), F["off"]; k = D["k"] = 1 - .21 * FACE[who].get("kid", 0); z = (D["v"][:, 2] - D["off"][2]) / D["sc"]; zs = D["sym"][:, 2]; P, G = p.parts(head=False, fine=False, hands="simple"); w = carried(P, D["v"], .03, ["neck", "chest", "clavR", "clavL", "spine2"], D["f"], 6); a = ss(-150 * k, -88 * k, np.minimum(z, zs + 14))[:, None]; a = np.maximum(a, (D["sym"][:, 1] > 8)[:, None] * ss(-150, -118, z)[:, None]); w = cloth.smooth_weights(w * (1 - a), D["f"], len(w), 0); w[:, IX["head"]] += a[:, 0]; w /= w.sum(1, keepdims=True); on = ss(-118 * k, -165 * k, zs); X = []; hb = np.zeros((1, len(BONES))); hb[0, IX["head"]] = 1
    for i in range(NP):
        W = mv.at(i / NP); Y = skin(W, w, D["v"]); Q, H = pose_parts(P, G, W); j = on > 0; y = Y[j].copy()
        for _ in range(4):
            g = core.grad(Q, H, y, .002); y -= g[:, :3] * np.clip(g[:, 3:], -.02, .02)
        Y[j] += (y - Y[j]) * on[j, None]; X.append(Y - core.normals(Y, D["f"]) * (.0055 * ss(-157 * k, -173 * k, zs))[:, None])
    D["x"] = np.stack(X).astype(np.float32); D["bone"] = np.stack([mv.at(i / NP)[IX["head"]] for i in range(NP)]); import cv2; im = cv2.imread(f"{HERE}/folk/tex/{who}_colour.png")[..., ::-1] / 255.; n = im.shape[0]; fu = np.zeros((len(D["v"]), 2)); fu[D["f"].ravel()] = D["uv"].reshape(-1, 2); D["col"] = im[np.clip(((1 - fu[:, 1]) * n).astype(int), 0, n - 1), (fu[:, 0] % 1 * n).astype(int) % n] ** 2.2; j = (zs < -150 * k); D["neck"] = np.median(D["col"][j], 0); say("head", len(D["v"]), "points"); return D


# ---------------------------------------------------------------- clothes
def dress(p, h, ease, hem, flare, scoop, strap=.072, sleeve=0., waist=1.11):
    """close at the chest, then wide: rest shape is a cone, the falling cloth makes its own folds"""
    P0, G0 = p.parts(head=False, fine=False, hands="simple"); u, wx, wy, J, Z = p.u, p.wx, p.wy, p.J, p.Z; Q = []; add = P0[P0[:, 20] % 2 == 0]; TOR = [IX[b] for b in ("spine", "spine2", "chest")]; hz = J["thighR"][2]
    for q in add:
        b, g = int(q[21]), int(q[19])
        if g == 0 and b in TOR or (sleeve > 0 and b in [IX["arm" + S] for S in "RL"]):
            r = q.copy(); r[12:18] += ease * u * (1.7 if g else 1); r[18] = .05 * u; Q.append(r)
    top, low = Z(waist), hz - hem * p.st; ra = (.122 + .030 * max(0, p.fat) - .010 * p.child) * wx; rb = (.094 + .035 * max(0, p.fat)) * wy; L = top - low; n = 5
    for i in range(n):
        a, b = i / n, (i + 1) / n; ro = lambda t: ((ra + flare * L * t ** .8 + .035 * wx * min(1, t * 5)), (rb + flare * L * t ** .8 + .045 * wy * min(1, t * 5))); Q.append(part((0, -.012 * wy, top - L * a), (0, -.012 * wy, top - L * b - (.05 if i == n - 1 else 0)), (1, 0, 0), (0, 1, 0), ro(a), ro(b), .012 * u, .005 * u, 0, 0, IX["hips"]))
    Q = np.array(Q); G = G0.copy(); G[1:3, 0] = .05 * u; lo, hi = core.bounds(Q, .03); V, F = core.mesh(Q, G, lo, hi, h, 5); nc = J["neck"] + np.array([0, .012 * wy + scoop * .35, .020 * u]); nr = strap * p.hs
    def g(v):
        d = v[:, 2] - low; q = (v - nc) * np.array([1, .92, .62]); q[:, 1] *= np.where(q[:, 1] > 0, 1 / (1 + scoop * 9), 1); d = np.minimum(d, np.where(v[:, 2] > nc[2] - .14 * u, np.linalg.norm(q, axis=1) - nr, 1.))
        for S in "RL":
            a, w = J["arm" + S], J["hand" + S]; e = (w - a) / np.linalg.norm(w - a); t = (v - a) @ e
            if sleeve > 0:
                near = (np.abs(v[:, 0]) > abs(a[0]) - .06 * u) & (np.sign(v[:, 0]) == np.sign(a[0])) & (np.linalg.norm(v - a - np.outer(t, e), axis=1) < .085 * u); d = np.where(near & (t > 0), np.minimum(d, sleeve * np.linalg.norm(w - a) - t), d)
            else:
                d = np.minimum(d, np.linalg.norm((v - a - np.array([np.sign(a[0]) * .018 * u, 0, -.020 * u])) * (1, 1, .80), axis=1) - .070 * u)
        return d
    return rimsmooth(*cloth.trim(V, F, g, Q, G, h))


def whole(V, F, hold):
    """the largest piece only: no crumbs from the cutting"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = core.edges(F); _, c = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V), len(V))), directed=False); V, F, m = core.keep(V, F, c == np.bincount(c).argmax()); return V, F, hold[m]


def rimrows(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); s = np.sort(e, 1); key = s[:, 0] * n + s[:, 1]; _, idx, c = np.unique(key, return_index=True, return_counts=True); b = e[idx[c == 1]]; k = np.bincount(b.ravel(), minlength=n); return b, k == 2


def rimrun(V, rows, it=10):
    """an edge runs smoothly along itself"""
    b, on = rows; V = V.copy()
    for i in range(it):
        m = np.zeros_like(V); np.add.at(m, b[:, 0], V[b[:, 1]]); np.add.at(m, b[:, 1], V[b[:, 0]]); V[on] += (m[on] / 2 - V[on]) * (.6 if i % 2 == 0 else -.48)
    return V


def rimsmooth(V, F, it=30):
    """cut edges run smoothly along themselves"""
    n = len(V); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); s = np.sort(e, 1); key = s[:, 0] * n + s[:, 1]; _, idx, c = np.unique(key, return_index=True, return_counts=True); b = e[idx[c == 1]]; m = np.zeros((n, 3)); k = np.bincount(b.ravel(), minlength=n)
    for i in range(it):
        m[:] = 0; np.add.at(m, b[:, 0], V[b[:, 1]]); np.add.at(m, b[:, 1], V[b[:, 0]]); on = k == 2; V = V.copy(); V[on] += (m[on] / 2 - V[on]) * (.55 if i % 2 == 0 else -.50)
        if i % 5 == 4:
            st, l = core.near(F, n); a = core.average(V, st, l); r1 = np.zeros(n, bool); r1[F[(k[F] > 0).any(1)].ravel()] = True; r1 &= k == 0; V[r1] += (a[r1] - V[r1]) * .5
    return V, F


@njit(cache=True, fastmath=True)
def air(X, V, F, k, kt, out):
    """light cloth: the air holds it across its face and lets it slip along"""
    N = np.zeros_like(X)
    for q in range(len(F)):
        a, b, c, d = F[q]; ux, uy, uz = X[c, 0] - X[a, 0], X[c, 1] - X[a, 1], X[c, 2] - X[a, 2]; vx, vy, vz = X[d, 0] - X[b, 0], X[d, 1] - X[b, 1], X[d, 2] - X[b, 2]; n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        for i in (a, b, c, d):
            for e in range(3):
                N[i, e] += n[e]
    for i in range(len(X)):
        l = N[i, 0] ** 2 + N[i, 1] ** 2 + N[i, 2] ** 2; s = (V[i, 0] * N[i, 0] + V[i, 1] * N[i, 1] + V[i, 2] * N[i, 2]) / l if l > 1e-16 else 0.
        for e in range(3):
            out[i, e] = (V[i, e] - s * N[i, e]) * kt + s * N[i, e] * k


def clothes(mv, who, wear):
    p = mv.p; C = cloth.Cloth(); h = wear["h"]; names = []; f_ = f"{HERE}/folk/cache/cl_{who}_{mv.kind}.npz"
    if os.environ.get("REUSE") and os.path.exists(f_):
        Z = np.load(f_, allow_pickle=True); say("clothes as before"); return list(Z["o"])
    for a in wear["set"]:
        a = dict(a); kind, name = a.pop("kind"), a.pop("name"); th = a.pop("thick", .0045); bend = a.pop("bend", 8e-5)
        if kind == "dress":
            V, F = dress(p, h, **a); hold = np.abs(V[:, 2] - p.Z(a.get("waist", 1.11))) < .012
        elif kind == "sash":
            V, F, hold = sash(p, h, **a)
        else:
            V, F = cloth.garment(p, kind, h=h, **a); V, F = rimsmooth(V, F) if kind != "skirt" else (V, F); hold = V[:, 2] > V[:, 2].max() - .024 if kind != "top" else np.zeros(len(V), bool)
        if kind != "sash":
            V, F, hold = whole(V, F, hold)
        C.add(V, F, bend=bend, shear=6e-6, thick=th, name=name, hold=hold); names.append(name)
    C.finish(h); P, G = mv.P, mv.G; firm = np.concatenate([np.full(b - a, (.07 if mv.kind == "jump" else .03) if n_ == "top" else .02 if n_ == "trousers" and who in crew.US else 0.) for n_, a, b, _ in C.parts]); F = np.concatenate([f + a for _, a, b, f in C.parts]); say("cut", C.n, "points of cloth"); W1 = cloth.between(p, None, mv.W[0], 0.) if False else np.repeat(np.eye(4)[None], len(BONES), 0); hold = C.pin; C.w[:] = 1; settle = 34; warm = int(FR * 1.4); rec = np.zeros((2 * FR, C.n, 3), np.float32); hs = LOOPT / FR / SUB; kn, kt = np.exp(-wear.get("air", 20.) * hs), np.exp(-.9 * hs); own = None
    if hold.any():                                            # waistbands belong to the hips
        own = np.zeros((C.n, len(BONES))); own[hold, IX["hips"]] = .7; own[hold, IX["spine"]] = .3
    for fr in range(settle + warm + 2 * FR):
        go = fr >= settle
        for s in range(SUB):
            q = (fr + (s + 1) / SUB)
            Wn = mv.at((q - settle) / FR) if go else cloth.between(p, None, mv.W[0], (lambda t: t * t * (3 - 2 * t))(min(1, q / settle))) if (s % 4 == 3) else None
            if Wn is None:
                continue
            n = 1 if go else 4; dt = hs * n
            Q, H = pose_parts(P, G, Wn)
            if fr % 3 == 0 and s <= 3:
                Qo, _ = pose_parts(P, G, W1); bw = cloth.weights(Qo, C.X, .03)
                if own is not None:
                    bw[hold] = own[hold]
            if s in (0, 3, 4):
                C.near, C.nn, C.dist = cloth.nearest_parts(Q, C.X, .05, 24)
                if s != 4 and fr % 2 == 0:
                    pr = cKDTree(C.X).query_pairs(C.r * 1.5, output_type="ndarray"); C.pair = pr[np.linalg.norm(C.R[pr[:, 0]] - C.R[pr[:, 1]], axis=1) > C.r * 2.1].astype(np.int64) if len(pr) else np.zeros((0, 2), np.int64)
            D = np.einsum("bij,bjk->bik", Wn, np.linalg.inv(W1)); Y = skin(D, bw, C.X); a = np.maximum(wear.get("grip", .55) * np.exp(-(np.maximum(C.dist, 0) / .010) ** 2), firm); a[hold] = 1.
            if not go:
                a = np.maximum(a, .92)
            X0 = C.X; V = C.V.copy(); V[:, 2] -= 9.81 * wear.get("fall", .7) * dt; o = np.empty_like(V); air(X0, V, F, kn if go else .9, kt if go else .9, o); sp = np.linalg.norm(o, axis=1); o *= np.minimum(1, 7 / np.maximum(sp, 1e-9))[:, None]; X = X0 + o * dt; X += (Y - X) * a[:, None]; lam = np.zeros(len(C.E))
            for _ in range(2):
                cloth.solve_edges(X, C.w, C.E, C.L, C.C, lam, dt * dt)
            cloth.pairs_apart(X, C.w, C.pair, C.r * .95); X[hold] = Y[hold] if go or fr > 6 else X[hold]; cloth.body_hit(X, Y, Q, H, C.near, C.nn, C.th, wear.get("mu", .25), mv.floor); C.V = (X - X0) / dt; C.X = X; W1 = Wn
            if not go:
                C.V *= .5
        if fr >= settle + warm:
            rec[fr - settle - warm] = C.X
    say("flown; stretch %.3f" % np.percentile(np.linalg.norm(C.X[C.E[:, 0]] - C.X[C.E[:, 1]], axis=1)[C.C < 1e-7] / C.L[C.C < 1e-7], 98)); t = np.arange(FR) / FR; s0 = (warm - 0) % FR; w = (t * t * (3 - 2 * t))[:, None, None]; L = rec[:FR] * w + rec[FR:] * (1 - w); say("loop gap %.1f mm" % (1000 * np.abs(rec[FR - 1] - rec[-1]).max())); L = L.astype(float)      # frame i of L is phase (warm + i + 1) / FR
    out = []
    for name, a, b, f in C.parts:
        X = []; st, l = core.near(f, b - a); rim, inn, F2 = hem(C.rest[names.index(name)], f); rows = rimrows(f, b - a)
        for k in range(NP):
            x = (k / NP * FR - warm - 1) % FR; i = int(x); v = L[i, a:b] * (1 - x + i) + L[(i + 1) % FR, a:b] * (x - i); Q, H = pose_parts(P, G, mv.at(k / NP))
            for _ in range(2):
                m = core.average(v, st, l); v = v + (m - v) * .35
            g = core.grad(Q, H, v, .002); v = v + g[:, :3] * np.clip(.0060 - g[:, 3:], 0, .020); X.append(hemmed(rimrun(v, rows), f, rim, inn))
        ex = np.concatenate([np.arange(b - a), rim, rim]); out.append(dict(name=name, v=np.stack(X).astype(np.float32), f=F2, rest=C.rest[names.index(name)][ex]))
    o = np.empty(len(out), object); o[:] = out; np.savez(f_, o=o); return out


def sash(p, h, wide=.11, long=.62, side=1, seed=0):
    """a long cloth tied at the hip: two ends that fly"""
    u = p.u; c = p.J["hips"] + np.array([side * .205 * p.wx, .060 * p.wy, .050 * u]); nx, ny = max(4, int(wide / h)), int(long * 2 / h); a, b = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(-1, 1, ny), indexing="xy"); a, b = a.ravel(), b.ravel(); s = np.abs(b) * long; pinch = np.minimum(1, .28 + s / .12); V = np.stack([c[0] + side * (.022 + .12 * np.abs(b) + .015 * np.cos(a * 9)), c[1] + np.sign(b) * np.minimum(.045, s) + a * wide * pinch, c[2] - s * .97], 1); i = np.arange(nx - 1); F = np.concatenate([np.stack([j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i], 1) for j in range(ny - 1)]); return V, F, np.abs(b) * long < h * 1.6


def hem(V, F):
    n = len(V); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); s = np.sort(e, 1); key = s[:, 0] * n + s[:, 1]; u, idx, c = np.unique(key, return_index=True, return_counts=True); b = e[idx[c == 1]]; rim = np.unique(b); new = -np.ones(n, int); new[rim] = np.arange(len(rim)); st, l = core.near(F, n); isr = np.zeros(n, bool); isr[rim] = True; inn = np.array([next((q for q in l[st[i]:st[i + 1]] if not isr[q]), l[st[i]]) for i in rim]); F2 = np.stack([b[:, 1], b[:, 0], new[b[:, 0]] + n, new[b[:, 1]] + n], 1); m = len(rim); F3 = np.stack([new[b[:, 1]] + n, new[b[:, 0]] + n, new[b[:, 0]] + n + m, new[b[:, 1]] + n + m], 1); return rim, inn, np.concatenate([F, F2, F3])


def hemmed(V, F, rim, inn, deep=.009, thick=.0016):
    N = core.normals(V, F); d = V[inn] - V[rim]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; a = V[rim] - N[rim] * thick; return np.concatenate([V, a, a + d * deep - N[rim] * thick * .3])


# ---------------------------------------------------------------- hair
@njit(cache=True, fastmath=True, parallel=True)
def strands(X, V, D, seg, al, h, g, k):
    """X (n, m, 3) moves; D (n, m, 3) = the wanted step from the point before; first two points are set outside. Both neighbours share every pull (else the hair folds up); the last pass, which only
    makes the lengths exact, gives no speed."""
    n, m, _ = X.shape
    for i in prange(n):
        P = np.empty((m, 3))
        for j in range(m):
            for e in range(3):
                P[j, e] = X[i, j, e]
        for j in range(2, m):
            for e in range(3):
                V[i, j, e] *= k
            V[i, j, 2] -= g * h
            for e in range(3):
                X[i, j, e] += V[i, j, e] * h
        for j in range(2, m):
            for e in range(3):
                X[i, j, e] += al[j] * (X[i, j - 1, e] + D[i, j, e] - X[i, j, e])
        for it in range(6):
            for q in range(2, m):
                j = q if it % 2 == 0 else m + 1 - q; d = 1e-14
                for e in range(3):
                    d += (X[i, j, e] - X[i, j - 1, e]) ** 2
                f = (seg[i, j] / d ** .5 - 1) * (1. if j == 2 else .5)
                for e in range(3):
                    c = (X[i, j, e] - X[i, j - 1, e]) * f; X[i, j, e] += c
                    if j > 2:
                        X[i, j - 1, e] -= c
        for j in range(2, m):
            s = 1e-14
            for e in range(3):
                V[i, j, e] = (X[i, j, e] - P[j, e]) / h; s += V[i, j, e] ** 2
            s = min(1., 7. / s ** .5); d = 1e-14
            for e in range(3):
                V[i, j, e] *= s; d += (X[i, j, e] - X[i, j - 1, e]) ** 2
            f = seg[i, j] / d ** .5
            for e in range(3):
                X[i, j, e] = X[i, j - 1, e] + (X[i, j, e] - X[i, j - 1, e]) * f


def feeler(p, D, tree, N):
    """distance and direction to skull and shoulders"""
    Pb, Gb = p.parts(head=False, fine=False, hands="simple"); Pb = Pb[Pb[:, 19] <= 2]; low = p.hc[2] - .125 * p.hs
    def feel(x):
        i = tree.query(x)[1]; n = N[i]; e = x - D["v"][i]; l = np.linalg.norm(e, axis=1); h = (e * n).sum(1); d = np.where(h > 0, l, np.where(l < .03, h, l)); n = np.where((l > .004)[:, None], e / (l[:, None] + 1e-9) * np.sign(h)[:, None], n); g = core.grad(Pb, Gb, x, .0015); near = (g[:, 3] < d) | (x[:, 2] < low); return np.where(near[:, None], g, np.concatenate([n, d[:, None]], 1))
    return feel


def hair(mv, who, D):
    p = mv.p; st = HAIR[who]; tree = cKDTree(D["v"]); N = core.normals(D["v"], D["f"]);
    feel = feeler(p, D, tree, N)
    fhair.HEAD[id(p)] = dict(v=D["v"], n=N, f=D["f"], scalp=D["scalp"], feel=feel); G = fhair.grow(p, st["style"]); out = []; say("hair grown", {k: v[0].shape for k, v in G.items()})
    for name, (S, R, T) in G.items():
        S = S * 1.; n, m = S.shape[:2]; mid = S.copy()        # the smooth middle line of every lock moves, the curls ride on it
        for _ in range(6):
            mid[:, 1:-1] = .5 * mid[:, 1:-1] + .25 * (mid[:, 2:] + mid[:, :-2])
        r = np.random.default_rng(3); g = r.choice(n, min(n, 520), replace=False); M = mid[g]; near, idx = cKDTree(M[:, 0]).query(S[:, 0], k=4); near = np.maximum(near[0], near); wt = 1 / (near + .002) ** 2; wt /= wt.sum(1, keepdims=True); hb = IX["head"]; pl = lambda W, X: X @ W[hb][:3, :3].T + W[hb][:3, 3]; W = mv.at(0.); X = pl(W, M); V = np.zeros_like(X); seg = np.zeros(M.shape[:2]); seg[:, 1:] = np.linalg.norm(np.diff(M, axis=1), axis=2); hs = LOOPT / FR / SUB; s = np.linspace(0, 1, m); al = st["stiff"] * (1 - s) ** 2 + st.get("tip", .002); warm = int(FR * 1.4); Q0 = p.parts(head=True, fine=False, hands="simple"); PH = cloth.simplify_body(Q0[0]); rec = np.zeros((2 * FR, len(g), m, 3)); th = np.tile(np.where(np.arange(m) > 3, .015, .006), len(g))
        for fr in range(warm + 2 * FR):
            for q in range(SUB):
                ph = (fr + (q + 1) / SUB) / FR; W = mv.at(ph); DD = np.zeros_like(M); DD[:, 1:] = np.diff(M, axis=1) @ W[hb][:3, :3].T; X[:, :2] = pl(W, M[:, :2]); strands(X, V, DD, seg, al, hs, 9.81 * st.get("fall", 1.), np.exp(-st.get("air", 5.) * hs))
                if q % 2 == 1:
                    Q, H = pose_parts(PH, mv.G, W); Z = X.reshape(-1, 3)
                    if q == 1:
                        near_, nn, dist = cloth.nearest_parts(Q, Z, .05, 24)
                    Z = Z.copy(); Z0 = Z.copy(); cloth.body_hit(Z, Z0, Q, H, near_, nn, th, .0, -9.); Z = Z.reshape(X.shape); V[:, 2:] += np.clip((Z[:, 2:] - X[:, 2:]) / (2 * hs), -2, 2); X[:, 2:] = Z[:, 2:]
            if fr >= warm:
                rec[fr - warm] = (X - W[hb][:3, 3]) @ W[hb][:3, :3] - M      # how far the lock is from its place, in the head's own space
        w = ss(0, 1, np.arange(FR) / FR)[:, None, None, None]; L = rec[:FR] * w + rec[FR:] * (1 - w); Y = np.empty((NP, n, m, 3), np.float32)
        near_g = cKDTree(M[:, 0]).query(M[:, 0], k=9)[1]; L = .3 * L + .7 * L[:, near_g].mean(2)      # neighbours swing together
        for k in range(NP):
            x = (k / NP * FR - warm - 1) % FR; i = int(x); d = L[i] * (1 - x + i) + L[(i + 1) % FR] * (x - i); d = (d[idx] * wt[..., None, None]).sum(1); Y[k] = pl(mv.at(k / NP), (S + d).reshape(-1, 3)).reshape(n, m, 3)
        out.append(dict(name=name, v=Y, r=R * st.get("thick", 1.4), t=T)); say(name, "swung", "most %.0f mm" % (1000 * np.linalg.norm(L, axis=3).max()))
    return out


LOOPT = crew.LOOP


def colours(wear, q):
    """the pattern of a cloth in plain colours, for the quick picture"""
    return np.tile(np.array(wear["cols"].get(q["name"], (.6, .5, .4))), (len(q["rest"]), 1))


def main(who, kind, by=None):
    fskin.TONE[crew.person(who).seed] = FACE[who]["tone"]; mv = Move(who, kind, by); wear = WEAR[who]; wear = {**wear, "mid": kind == "jump"}; say("movement"); D = head(mv, who); B = flesh(mv, wear, D); C = clothes(mv, who, wear); H = hair(mv, who, D); s = 1.66 / crew.person(CHILDOF.get(who, who) if by is None else by).H; out = dict(scale=s, H=mv.p.H, head_v=D["x"] * s, head_f=D["f"], head_uv=D["uv"], iris=D["iris"]); hb = D["bone"]; place = lambda X: np.einsum("kij,nj->kni", hb[:, :3, :3], X) + hb[:, None, :3, 3]
    out.update(eye_v=place(D["ball_v"]) * s, eye_f=D["ball_f"], eye_o=D["ball_o"]); tv, tf, tk, tt, n = [], [], [], [], 0
    for i in range(int(D["n"][0])):
        v = D[f"p{i}_v"]; tv.append(v); tf.append(D[f"p{i}_f"] + n); nm = str(D[f"p{i}_n"]); tk.append(np.full(len(v), 0. if nm == "teeth" else 1.)); tt.append(np.asarray(D[f"p{i}_t"], float).ravel()[:len(v)] if np.size(D[f"p{i}_t"]) >= len(v) else np.zeros(len(v))); n += len(v)
    out.update(teeth_v=place(np.concatenate(tv)) * s, teeth_f=np.concatenate(tf), teeth_k=np.concatenate(tk), teeth_t=np.concatenate(tt)); o = 0; bv, bf, bc = [], [], []
    for q in B:
        bv.append(q["v"]); bf.append(q["f"] + o); bc.append(q["cd"]); o += q["v"].shape[1]
    out.update(skin_v=np.concatenate(bv, 1) * s, skin_f=np.concatenate(bf), skin_c=np.concatenate(bc).astype(np.float32), skin_rest=np.concatenate([q["rest"] for q in B]).astype(np.float32), cloths=np.array([q["name"] for q in C]))
    for q in C:
        out.update({f"c_{q['name']}_v": q["v"] * s, f"c_{q['name']}_f": q["f"], f"c_{q['name']}_rest": q["rest"].astype(np.float32)})
    hn = []
    for n_ in ("brows", "lashes", "beard"):
        if f"h_{n_}_p" in D:
            S = D[f"h_{n_}_p"]; H.append(dict(name=n_, v=place(S.reshape(-1, 3)).reshape(NP, *S.shape).astype(np.float32), r=D[f"h_{n_}_r"] * dict(brows=4.2, lashes=3., beard=5.)[n_], t=np.random.default_rng(4).normal(0, .2, len(S))[:, None] * np.ones(S.shape[1])))
    for q in H:
        hn.append(q["name"]); out.update({f"h_{q['name']}_v": (q["v"] * s).astype(np.float32), f"h_{q['name']}_r": (q["r"] * s).astype(np.float32), f"h_{q['name']}_t": np.asarray(q["t"], np.float32)})
    if who in crew.US:
        out["hands"] = crew.hands(who, kind)
    import tuck; say("tucked in", tuck.tuck(out)); out["hairs"] = np.array(hn); f = f"{HERE}/folk/cache/{who}_{kind}.npz"; np.savez(f + ".tmp.npz", **out); os.replace(f + ".tmp.npz", f); pts = sum(out[k].shape[1] for k in out if k.endswith("_v") and not k.startswith("h_")); hp = sum(out[k].shape[1] * out[k].shape[2] for k in out if k.startswith("h_") and k.endswith("_v")); say("SAVED", f, pts, "points,", hp, "hair points,", "%.0f MB" % (os.path.getsize(f) / 1e6)); return out


CHILDOF = {}


def picture(who, kind, O, phases=(1, 4, 7, 10, 13), yaws=(20, -25, 25, -20, 15), w=400, h=600, name=None):
    import quick, cv2
    im = cv2.imread(f"{HERE}/folk/tex/{who}_colour.png")[..., ::-1] / 255.; n = im.shape[0]; fu = np.zeros((O["head_v"].shape[1], 2)); fu[O["head_f"].ravel()] = O["head_uv"].reshape(-1, 2); hc = im[np.clip(((1 - fu[:, 1]) * n).astype(int), 0, n - 1), (fu[:, 0] % 1 * n).astype(int) % n] ** 2.2; eo = O["eye_o"]; rad = np.hypot(eo[:, 0], eo[:, 2]); ec = np.where((rad[:, None] < 2.6) & (eo[:, 1:2] > 0), .004, np.where((rad[:, None] < 6.0) & (eo[:, 1:2] > 0), O["iris"], (.62, .58, .54))); tc = np.where(O["teeth_k"][:, None] < .5, (.72, .68, .60), (.40, .13, .12)); its = []; allv = O["skin_v"].reshape(-1, 3); lo, hi = allv.min(0), allv.max(0); m = .08; cx, cz = (lo[0] + hi[0]) / 2, (min(0, lo[2]) + hi[2]) / 2; hh = max((hi[2] - min(0, lo[2])) / 2 + m, ((hi[0] - lo[0]) / 2 + m) * h / w)
    for k, y in zip(phases, yaws):
        V = [O["skin_v"][k], O["head_v"][k], O["eye_v"][k], O["teeth_v"][k]]; F = [O["skin_f"], O["head_f"], O["eye_f"], O["teeth_f"]]; C = [O["skin_c"], hc, ec, tc]
        for c in O["cloths"]:
            V.append(O[f"c_{c}_v"][k]); F.append(O[f"c_{c}_f"]); C.append(np.tile(np.array(WEAR[who]["cols"].get(str(c), (.6, .5, .4)), float), (len(V[-1]), 1)))
        o = np.cumsum([0] + [len(v) for v in V]); hr = [(O[f"h_{q}_v"][k], HAIR[who]["col"] if q != "lashes" else (.015, .01, .008)) for q in O["hairs"]]; its.append(dict(V=np.concatenate(V), F=np.concatenate([f + a for f, a in zip(F, o)]), C=np.concatenate(C), hair=hr, yaw=y, box=(cx - hh * w / h, cz - hh, cx + hh * w / h, cz + hh)))
    quick.sheet(name or f"{HERE}/look/folk/b_{who}_{kind}.jpg", its, len(its), w, h)


if __name__ == "__main__":
    O = main(*sys.argv[1:4]); picture(sys.argv[1], sys.argv[2], O)
