"""The reacher as meshes: standing pose, bone weights, and what the skin has to know about every point. See RIG.md.
  python giant/body.py near mid far        -> giant/cache/body_<level>.npz        (add pic=1 for a quick look: look/giant/body_<level>.jpg)"""
import math, pathlib, sys, time
import numpy as np, numba as nb
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
from sculpt import V3, unit, smooth, lerp, normals, average, weld, _eval, _nets
import reacher as rc
from reacher import Reacher, H, X, FH, UH, POLL, LEGS, EYE, NECK, LOBE, CLEFT, TAIL
OUT = HERE / "cache"; LEVEL = dict(near=(.0160, .0096), mid=(.046, .030), far=(.13, .075))                # metres between points: body, head
# ---------------------------------------------------------------- a mesh that is finer at the head
@nb.njit(parallel=True, fastmath=True, cache=True)
def _gridw(I, K, B, S, X_, Y_, Z_, M):
    nx, ny, nz = len(X_), len(Y_), len(Z_); D = np.empty((nx, ny, nz), np.float32); bx, by, bz = (nx + M - 1) // M, (ny + M - 1) // M, (nz + M - 1) // M
    for q in nb.prange(bx * by):
        i0, j0 = (q // by) * M, (q % by) * M; i1, j1 = min(i0 + M, nx), min(j0 + M, ny); xa, xb, ya, yb = X_[i0], X_[i1 - 1], Y_[j0], Y_[j1 - 1]
        for kb in range(bz):
            k0 = kb * M; k1 = min(k0 + M, nz); za, zb = Z_[k0], Z_[k1 - 1]; R = .5 * math.sqrt((xb - xa) ** 2 + (yb - ya) ** 2 + (zb - za) ** 2); d = _eval(I, K, B, S, (xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2); far = abs(d) > R * 1.8 + .08
            for i in range(i0, i1):
                for j in range(j0, j1):
                    for k in range(k0, k1): D[i, j, k] = (1.0 if d > 0 else -1.0) if far else _eval(I, K, B, S, X_[i], Y_[j], Z_[k])
    return D
def axis(lo, hi, f):
    o = [lo]
    while o[-1] < hi: o.append(o[-1] + f(o[-1]))
    return np.array(o)
def mesh(S, h, fine, relax=2, box=None):
    """Quads on the surface, h apart, `fine` apart where the head is."""
    c = S.compiled(); add = c[0][:, 0] == 0; lo, hi = c[2][add, :3].min(0) - 4 * h, c[2][add, 3:].max(0) + 4 * h; lo, hi = (lo, hi) if box is None else (np.maximum(lo, box[0]), np.minimum(hi, box[1])); go = lambda x, a, b: float(smooth((x - a) / (b - a))); q = min(h, max(fine * 1.25, h * .72))
    e = rc.eye(1)[0]; lid = lambda x, m, k: 1 - (1 - k) * (fine < .012) * go(.17 - abs(x - m), 0, .035)      # and finer still at the eyes
    A = [axis(lo[0], hi[0], lambda x: lerp(q, h, go(abs(x), .36, .60)) * (lid(abs(x), .21, .72) if box is not None else 1)), axis(lo[1], hi[1], lambda y: lerp(h, fine, go(y, 2.75, 3.2)) * lid(y, e[1], .52)), axis(lo[2], hi[2], lambda z: lerp(lerp(q, h, go(z, .30, .60)), fine, go(z, 6.9, 7.3)) * lid(z, e[2], .52))]; D = _gridw(*c, *A, 6); V, F = _nets(D, np.zeros(3), 1.0); del D
    V = np.stack([np.interp(V[:, i], np.arange(len(a)), a) for i, a in enumerate(A)], 1); V, F = weld(V, F)
    for _ in range(relax): V = average(V, F, .5); V = S.project(V, 1, fine * .3, h)
    return S.project(V, 2, fine * .25, h), F
def near(P, Q, k=4):
    """For points Q: k nearest of P and weights that fall off with distance."""
    d, i = cKDTree(P).query(Q, k=k, workers=-1); w = 1 / np.maximum(d, 1e-5) ** 2; return i, (w / w.sum(1, keepdims=True)).astype(np.float32)
# ---------------------------------------------------------------- weights
def capsules(R):
    """Where each bone holds the flesh: line and radius (a number, or one at each end)."""
    b = R.rig.b; o = {"root": ([(0, -.75, 3.45), (0, .25, 3.45)], 1.02), "loin": ([(0, -1.1, 3.55), (0, -2.05, 3.5)], .80), "chest": ([(0, .55, 3.6), (0, 1.75, 3.75)], .98), "head": ([H(0, .0, .0), H(0, .9, .0), H(0, 1.45, -.03)], .24)}
    for i, n in enumerate(R.neck): t = (i + .5) / len(R.neck); o[n] = ([b[n]["head"], b[n]["tail"]], float(np.interp(t, [0, .14, .34, .6, .85, 1], [.62, .58, .41, .31, .255, .245])))
    for sd, s in ((-1, "L"), (1, "R")):
        m = lambda *q: [(x * sd, y, z) for x, y, z in q]; o["blade" + s] = (m((.50, 1.05, 4.75), (.84, 1.72, 3.75)), .36); o["upF" + s] = (m((.88, 1.80, 3.35), (.88, 1.14, 2.70)), .36); o["loF" + s] = (m((.87, 1.18, 2.36), (.81, 1.42, 1.18)), .27); o["footF" + s] = (m((.80, 1.45, .92), (.80, 1.50, .34)), .34); o["toesF" + s] = (m((.80, 1.88, .19), (.80, 2.08, .14)), .34)
        o["upH" + s] = (m((.62, -1.72, 3.15), (.78, -1.38, 2.36)), .44); o["loH" + s] = (m((.78, -1.38, 2.02), (.76, -1.80, 1.04)), .27); o["footH" + s] = (m((.76, -1.85, .80), (.76, -1.80, .33)), .33); o["toesH" + s] = (m((.76, -1.44, .17), (.76, -1.25, .13)), .31)
        for i in range(3): o[f"lip{s}{i + 1}"] = ([b[f"lip{s}{i + 1}"]["head"] if i else H(sd * .068, 1.44, -.06), b[f"lip{s}{i + 1}"]["tail"]], .085)
    for i, r in enumerate((.38, .30, .20, .10)): o[f"tail{i + 1}"] = ([b[f"tail{i + 1}"]["head"], b[f"tail{i + 1}"]["tail"]], r)
    return o
def _line(V, Q):
    """Distance to a polyline."""
    d = np.full(len(V), 1e9); Q = np.asarray(Q, float)
    for a, b in zip(Q[:-1], Q[1:]): t = np.clip(((V - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.linalg.norm(V - a - t[:, None] * (b - a), axis=1))
    return d
def smoother(V, F):
    n = len(V); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); M = coo_matrix((np.ones(2 * len(E), np.float32), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); M.data[:] = 1; return diags((1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)).astype(np.float32)) @ M
def sides(R): return [n for n in R.names if n[-1] in "LR" and n[:-1] in ("blade", "upF", "loF", "footF", "toesF", "upH", "loH", "footH", "toesH")]
def groups(R): return ["trunk", "neck", "tail"] + sides(R)
def shares(R, V, F):
    """On the coarse mesh: how much of each point goes with the trunk, the neck, the tail and each bone of the legs. The nearest one against its own thickness, then spread along the skin. (points, groups)"""
    C = capsules(R); G = groups(R); D = np.full((len(V), len(G)), 1e9, np.float32); side = np.where(V[:, 0] < 0, "L", "R")
    for n, (Q, r) in C.items():
        g = "trunk" if n in ("root", "loin", "chest") else "neck" if n[:4] == "neck" or n in ("head",) else "tail" if n[:4] == "tail" else n
        if g not in G: continue
        d = _line(V, Q) / r
        if g == n: d[side != n[-1]] = 1e9; d[V[:, 2] > (2.9 if n[:4] in ("foot", "toes", "loFL", "loFR", "loHL", "loHR") else 9)] = 1e9
        D[:, G.index(g)] = np.minimum(D[:, G.index(g)], d)
    W = np.zeros_like(D); W[np.arange(len(V)), D.argmin(1)] = 1; M = smoother(V, F); e = float(np.median(np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1)))
    leg = smooth((2.9 - V[:, 2]) / .6); root = np.exp(-(np.linalg.norm((V - (0, 1.55, 4.35)) * (.75, 1, 1), axis=1) / 1.15) ** 4); foot = smooth((.75 - V[:, 2]) / .3); ax = np.abs(V[:, 0]); pit = np.maximum(np.exp(-(np.linalg.norm((np.stack([ax, V[:, 1], V[:, 2]], 1) - (.50, 1.10, 2.72)) / (.46, .85, .62), axis=1)) ** 4), np.exp(-(np.linalg.norm((np.stack([ax, V[:, 1], V[:, 2]], 1) - (.42, -1.20, 2.75)) / (.42, .75, .60), axis=1)) ** 4)); wide = lerp(lerp(lerp(lerp(.34, .17, leg), .62, root), .11, foot), .52, pit); need = (wide / e) ** 2 / 2 / .7
    for i in range(int(need.max()) + 1): k = np.clip(need - i, 0, 1)[:, None].astype(np.float32) * .7; W = W * (1 - k) + (M @ W) * k
    return W
def chain(t, c0, n):
    """Weights along a chain of n bones: t counts bones from its root. Column 0 is what lies before the first bone. Every point shares itself among about three neighbours."""
    B = lambda x: np.where(np.abs(x) < 1, 2 / 3 - x * x + np.abs(x) ** 3 / 2, np.clip(2 - np.abs(x), 0, None) ** 3 / 6); o = np.zeros((len(t), n + 1), np.float32)
    for k in range(-3, n + 4): o[:, int(np.clip(k + 1, 0, n))] += B(np.clip(t, -2, n + 1) - (k + .5)) if k != -99 else 0
    return o / o.sum(1, keepdims=True)
def cleft(f, u):
    """Signed distance to the line between the lips, more than 0 on the side of the lower jaw."""
    best, sg = np.full(len(f), 1e9), np.ones(len(f))
    for a, b in zip(CLEFT[:-1], CLEFT[1:]): d = b - a; t = np.clip(((f - a[0]) * d[0] + (u - a[1]) * d[1]) / (d @ d), 0, 1); x, y = f - a[0] - t * d[0], u - a[1] - t * d[1]; r = np.hypot(x, y); k = r < best; best[k] = r[k]; sg[k] = np.where(d[0] * y - d[1] * x < 0, 1, -1)[k]
    return best * sg
def headfields(R, V, h_=.0):
    """Smooth functions of place around the head: head and jaw together (h), jaw (j), the six lip bones, the two lids, distance to the line between the lips."""
    q = V - POLL; x, f, u = q[:, 0], q @ FH, q @ UH; T = unit(NECK[-1] - NECK[-2]); E = unit(FH - T * (FH @ T)); a, e = q @ T, q @ E; k = smooth((e + .05) / .38)
    h = smooth((a - lerp(-.10, -.66, k)) / lerp(.44, 1.0, k) + .5); h = np.maximum(h, smooth((f - .30) / .40) * smooth((u + .78) / .48)); h = np.where((V[:, 1] > 2.2) & (V[:, 2] > 6.0), h, 0)
    s = cleft(f, u); j = smooth(s / np.interp(f, [.2, .62, .93, 1.0], [.26, .20, .07, .012]) + .5) * smooth((f - .02) / .42) * smooth((u + .70) / .30) * h
    lip = np.zeros((len(V), 6)); J = np.array(LOBE)[:, 1:]; d1, l1 = np.full(len(V), 1e9), np.zeros(len(V))
    for i in range(3): d = J[i + 1] - J[i]; t = ((f - J[i, 0]) * d[0] + (u - J[i, 1]) * d[1]) / (d @ d); c = np.clip(t, 0 if i else -9, 1 if i < 2 else 9); r = np.hypot(f - J[i, 0] - np.clip(c, 0, 1) * d[0], u - J[i, 1] - np.clip(c, 0, 1) * d[1]); k = r < d1; d1[k] = r[k]; l1[k] = (i + c)[k]
    on = smooth((l1 + .10) / .85) * smooth((.17 - d1) / .06) * smooth((.050 - u) / .085) * (1 - np.clip(j / np.maximum(h, 1e-6), 0, 1)) * (f > 1.1) * h; hat = np.stack([smooth(1.5 - l1), smooth(l1 - .5) * smooth(2.5 - l1), smooth(l1 - 1.5)], 1); hat /= np.maximum(hat.sum(1, keepdims=True), 1e-9); r = smooth(x / max(.014, 2.2 * h_ * (h_ > .012)) + .5); lip[:, :3] = (on * (1 - r))[:, None] * hat; lip[:, 3:] = (on * r)[:, None] * hat
    lid = np.zeros((len(V), 2))
    for i, sd in enumerate((-1, 1)): c, n, w, up = rc.eye(sd); r = V - c; d = np.linalg.norm(r, axis=1); el = np.degrees(np.arctan2(r @ up, r @ n)); lid[:, i] = smooth((EYE + .085 - d) / .035) * smooth((95 - el) / 45) * smooth((el - 1) / 8) * smooth((EYE * 1.02 - np.abs(r @ w)) / .03)
    return dict(h=h, j=j, lip=lip, lid=lid, s=s, x=x, f=f, u=u)
def weights(R, V, W, L, h_=0.0):
    """(points, bones), every row adds up to 1. W: the shares of the groups at these points."""
    G = groups(R); N = R.names; ix = N.index; o = np.zeros((len(V), len(N)), np.float32); g = {n: W[:, i] for i, n in enumerate(G)}; F_ = headfields(R, V, h_); h = F_["h"]; rest = (1 - h) / np.maximum(W.sum(1), 1e-9)
    for n in sides(R): o[:, ix(n)] = g[n] * rest
    y = V[:, 1]; ch, lo = smooth((y + .35) / 1.6), smooth((.35 - y) / 1.6); tr = g["trunk"] * rest; o[:, ix("chest")] += tr * ch; o[:, ix("loin")] += tr * lo; o[:, ix("root")] += tr * (1 - ch - lo)
    T = np.linspace(-.16, 1.06, 500); P = np.array([L.at(t) for t in T]); up = np.array([L.out(t, 90) for t in T]); d, i = cKDTree(P).query(V, workers=-1); t1 = T[i]; n_ = smooth((((V - P[i]) * up[i]).sum(1) / np.maximum(d, .02) - .05) / .75)
    A = np.vstack([[(0, -.05, 4.33), (0, .50, 4.66)], R.cord]); c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]; q = np.linspace(0, 1, 600); Q = np.stack([np.interp(q * c[-1], c, A[:, a]) for a in range(3)], 1); _, i = cKDTree(Q).query(V, workers=-1); t2 = lerp(-.24, 1.0, q[i])      # on the nape, the inside of the bend, places are counted along its tendon, otherwise one short stretch of skin would have to give all the length
    k = chain(lerp(t1, t2, n_) * len(R.neck) - .35, 0, len(R.neck)); nk = g["neck"] * rest; o[:, ix("chest")] += nk * k[:, 0]
    for m, n in enumerate(R.neck): o[:, ix(n)] += nk * k[:, m + 1]
    A = np.array([(0, -1.5, 4.0), *TAIL], float); c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]; T = np.linspace(0, 1, 400); P = np.stack([np.interp(T * c[-1], c, A[:, a]) for a in range(3)], 1); d, i = cKDTree(P).query(V, workers=-1); k = chain(np.interp(T[i] * c[-1], c, np.arange(len(A)) - 1.0) - .2, 0, 4); o[:, ix("loin")] += g["tail"] * rest * k[:, 0]
    for m in range(4): o[:, ix(f"tail{m + 1}")] += g["tail"] * rest * k[:, m + 1]
    a = np.clip(1 - F_["lip"].sum(1) / np.maximum(h - F_["j"], 1e-6), 0, 1); F_["lid"] = 0 * F_["lid"]; lid = F_["lid"].max(1); o[:, ix("jaw")] = F_["j"]; o[:, ix("head")] = np.maximum(h - F_["j"] - F_["lip"].sum(1), 0) * (1 - lid); hd = np.maximum(h - F_["j"] - F_["lip"].sum(1), 0)
    for m, n in enumerate([f"lip{s}{i}" for s in "LR" for i in (1, 2, 3)]): o[:, ix(n)] = F_["lip"][:, m]
    for m, n in enumerate(("lidL", "lidR")): o[:, ix(n)] = hd * F_["lid"][:, m]
    return o / o.sum(1, keepdims=True), F_
def top4(W, k=6): i = np.argpartition(-W, k, 1)[:, :k]; w = np.take_along_axis(W, i, 1); o = np.argsort(-w, 1); i, w = np.take_along_axis(i, o, 1), np.take_along_axis(w, o, 1); return i.astype(np.uint8), (w / w.sum(1, keepdims=True)).astype(np.float32)
# ---------------------------------------------------------------- what each point is
MASK = ("body", "neck", "head", "bare", "lips", "lid", "nail", "sole", "ear", "eye", "foot", "belly", "tail")
def spots(S, V, N, W, names, R, F_, h_):
    """mask: (points, 13) soft shares of the parts, 0..1, no hard line anywhere; part: the strongest of them; loose, bony, along, bare, slit."""
    x, f, u, s = F_["x"], F_["f"], F_["u"], F_["s"]; g = lambda *n: sum(W[:, names.index(i)] for i in n); M = np.zeros((len(V), 13), np.float32); foot = g(*[a + b + c for a in ("foot", "toes") for b in "FH" for c in "LR"]); trunk = g("root", "loin", "chest"); head = F_["h"]
    M[:, 1] = g(*R.neck); M[:, 2] = head; M[:, 10] = foot; M[:, 12] = g("tail1", "tail2", "tail3", "tail4"); M[:, 0] = np.clip(1 - M[:, [1, 2, 10, 12]].sum(1), 0, 1); M[:, 11] = trunk * smooth((-N[:, 2] - .10) / .55) * smooth((3.4 - V[:, 2]) / .7); M[:, 7] = smooth((-N[:, 2] - .30) / .45) * smooth((.15 - V[:, 2]) / .09)
    e = max(.10, 1.5 * h_)
    for c, r in S.nails: M[:, 6] = np.maximum(M[:, 6], smooth((1.16 - np.linalg.norm((V - c) / r, axis=1)) / e))
    top = np.interp(f, [.2, .5, 1.0, 1.45, 1.6], [.24, .235, .155, .08, .0]); edge = np.interp(f, [.25, .5, 1.0, 1.5], [.035, .062, .058, .080]) + .008 * np.sin(f * 23 + 2 * np.sign(x)) + .005 * np.sin(f * 61); M[:, 3] = np.clip((edge - np.abs(x)) / .024 + .5, 0, 1) * smooth((f - .24) / .06) * smooth((1.64 - f) / .05) * smooth((u - top + .10) / .04) * smooth((head - .5) / .3)
    nost = np.min([np.linalg.norm(V - H(sd * .078, 1.545, .040), axis=1) for sd in (-1, 1)], 0); edge = np.exp(-(s / .045) ** 2) * smooth((f - .74) / .25) * head; M[:, 4] = np.clip(np.maximum.reduce([F_["lip"].sum(1) * 1.3, smooth((.075 - nost) / .04), edge]), 0, 1)
    for c, n in R.eyes: d = np.linalg.norm(V - c, axis=1); M[:, 5] = np.maximum(M[:, 5], smooth((EYE + .070 - d) / .035) * smooth(((V - c) @ n + .05) / .06))
    order = (6, 3, 5, 4, 7); part = np.argmax(M[:, [0, 1, 2, 10, 12]], 1); part = np.array([0, 1, 2, 10, 12], np.uint8)[part]; part[(part == 0) & (M[:, 11] > .5)] = 11
    for k in (7, 4, 5, 3, 6): part[M[:, k] > .5] = k
    slit = np.exp(-(s / max(.014, .5 * h_)) ** 2) * smooth((f - .74) / .22) * smooth((head - .5) / .3)
    near_ = lambda P, r: np.exp(-(np.min(np.linalg.norm(V[:, None] - np.asarray(P, float)[None], axis=2), 1) / r) ** 2) if len(P) else np.zeros(len(V)); both = lambda *P: [(x_ * s_, y, z) for x_, y, z in P for s_ in (-1, 1)]
    T = np.linspace(-.02, .98, 50); L = R.L; front = np.array([L.at(t, -90, float(np.interp(t, *rc.DEP)) + .06) for t in T]); d, i = cKDTree(front).query(V); root = np.array([L.at(t, a, float(np.interp(t, *rc.LAT))) for t in (.06, .14) for a in range(-70, 251, 20)])
    loose = np.maximum.reduce([near_(both((.80, 1.52, 2.42), (.78, -1.62, 2.02)), .20), near_(both((.80, 1.70, 1.08), (.80, 1.72, .68), (.76, -1.62, .94), (.76, -1.60, .60)), .13), near_(both((.62, -.95, 2.75), (.55, 1.05, 2.70), (.46, -1.15, 2.70)), .32), .8 * M[:, 11], np.exp(-(d / .24) ** 2) * np.interp(T[i], [0, .1, .6, .85, .98], [.7, 1, .8, .55, .2]), .55 * near_(root, .22)])
    bony = np.maximum.reduce([near_(both((.62, -1.28, 4.13), (.33, -2.30, 3.48), (.80, -1.08, 2.26), (.76, -2.14, .94), (.88, .84, 2.64), (.90, 2.05, 3.55), (.80, 1.16, 1.05)), .17), near_([(0, y, float(np.interp(-y, -rc.TRUNK[:, 0], rc.TRUNK[:, 1])) + .1) for y in np.arange(1.45, -1.9, -.12)], .15), near_(both(*[(lerp(.46, .98, t), lerp(1.02, 1.74, t), lerp(4.92, 3.80, t)) for t in np.linspace(0, 1, 13)]), .12), .8 * head * smooth((N @ UH + .2) / .5) * smooth((1.3 - f) / .3) * smooth((head - .6) / .3)])
    C = np.array([unit(R.rig.b[n]["tail"] - R.rig.b[n]["head"]) for n in names]); C[names.index("root")] = C[names.index("loin")] = C[names.index("chest")] = (0, 1, 0)
    for n in names:
        if C[names.index(n)] @ V3(0, 1, .2) < 0: C[names.index(n)] *= -1
    return dict(mask=np.round(np.clip(M, 0, 1) * 255).astype(np.uint8), part=part.astype(np.uint8), loose=np.clip(loose, 0, 1).astype(np.float32), bony=np.clip(bony, 0, 1).astype(np.float32), along=unit(W @ C).astype(np.float32), bare=M[:, 3].astype(np.float32), slit=slit.astype(np.float32))
def ears(R, P, step):
    """The two fans as grids: rows from root to edge, columns along the arc, first the front sheet, then the rear one."""
    o = {}
    for sd, n in ((-1, "L"), (1, "R")): V, F, rib, place, grid = rc.ear(P, sd, seed=3, back=30, step=step, full=True); w = smooth(place / .10).astype(np.float32); W = np.zeros((len(V), 4), np.uint8); W[:, 0], W[:, 1] = R.names.index("ear" + n), R.names.index("head"); ww = np.zeros((len(V), 4), np.float32); ww[:, 0], ww[:, 1] = w, 1 - w; o.update({f"ear{n}_V": V.astype(np.float32), f"ear{n}_F": F.astype(np.int32), f"ear{n}_rib": rib.astype(np.float32), f"ear{n}_place": place.astype(np.float32), f"ear{n}_grid": np.array(grid), f"ear{n}_W": W, f"ear{n}_w": ww})
    return o
def _calm(V, F, k, n):
    """Takes bumps out where k is 1, without losing the shape."""
    for _ in range(n): V = average(V, F, .55 * k); V = average(V, F, -.575 * k)
    return V
def open_mouth(V, F, calm):
    """The lower lip gets a round end (it was cut off by the slot) and comes up to the upper one, all but a fine gap."""
    f, u = (V - POLL) @ FH, (V - POLL) @ UH; s = cleft(f, u); here = (np.abs(V[:, 0]) < .3) & (V[:, 2] > 6.4) & (V[:, 1] > 4.2); k = (s > 0) * here * smooth((f - 1.36) / .07) * smooth((.16 - s) / .05)
    for _ in range(26): V = average(V, F, .5 * k)
    f, u = (V - POLL) @ FH, (V - POLL) @ UH; s2 = cleft(f, u); k = smooth((.10 - s2) / .08) * (s > 0) * smooth((f - .97) / .10) * smooth((u + .30) / .08) * here; return V + UH * (.0085 * k)[:, None] + FH * (.004 * k * smooth((f - 1.42) / .08))[:, None]
def tongue(V, W_jaw):
    """Fills the gap when the mouth opens a little: the floor of the mouth rises in the middle; while it is shut that part is hidden in the upper jaw. After the weights, because it stays with the lower jaw."""
    f, u = (V - POLL) @ FH, (V - POLL) @ UH; s = cleft(f, u); k = (W_jaw > .5) * (s < .020) * smooth((f - .99) / .05) * smooth((1.46 - f) / .07) * smooth((.066 - .018 * smooth((f - 1.2) / .25) - np.abs(V[:, 0])) / .022); return V + UH * (.046 * k)[:, None]
_base = {}
def base(R, P):
    """What all levels share, worked out once on a coarse mesh: how far the skin is stretched over the hollows, and which part of the body each point goes with."""
    if not _base:
        R.slot = False; S = R.sculpt(P); V, F = mesh(S, .038, .026); q = np.linalg.norm(V - H(0, .85, -.10), axis=1); U = rc.skin(V, F, smooth((q - 1.2) / .7) * (.45 + .55 * smooth((V[:, 2] - .45) / .35)), 20); _base.update(S=S, V=V, F=F, move=U - V, W=shares(R, V, F), folds=rc.folds(R, P, S), thin=R.thin, corner=rc.mouth(P, S, False), line=rc.mouth(P, S, True)); R.slot = True; _base["open"] = R.sculpt(P); R.slot = False
    return _base
def build(level, R, P):
    t0 = time.time(); say = lambda *q: print(f"{level} {time.time() - t0:5.1f} s", *q, flush=True); b = base(R, P); h, fine = LEVEL[level]; S = b["open"] if fine < .012 else b["S"]; say("base", len(b["V"])); V, F = mesh(S, h, fine); say("mesh", len(V), "points", len(F), "quads"); sky = S.shade(V, normals(V, F)).astype(np.float32)
    calm = lambda V, k, n: _calm(V, F, k, n)
    i, w = near(b["V"], V); V = rc.flat(V + np.einsum("nk,nkc->nc", w, b["move"][i])); Mh = np.stack([X, FH, UH], 1)
    if h < .06: N = normals(V, F); x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; V = calm(V, smooth((z - 1.02) / .14) * smooth((2.42 - z) / .16) * smooth((-1.38 - y) / .10) * smooth((y + 2.55) / .10) * smooth((x - .30) / .10) * smooth((.35 - N[:, 1]) / .3), 46 if h < .03 else 6)      # the back of the hind knee and calf: no ragged edge between muscle and tendon
    if h < .06: V = rc.crease(V, F, b["folds"], depth=.021 if h < .03 else .016, w=.042 if h < .03 else .06); V = rc.crease(V, F, b["thin"], .011, .019) if h < .03 else V; V = rc.crease(V, F, b["corner"] if S is b["open"] else b["line"], .018, .020 if fine < .012 else .035, [unit(X * sd - UH * .15) for sd in (-1, 1)], 14 if fine < .012 else 0)
    V = open_mouth(V, F, calm) if S is b["open"] else V; V = rc.lids(V, fine * (.52 if fine < .012 else 1))
    W, F_ = weights(R, V, np.einsum("nk,nkc->nc", w, b["W"][i]), R.L, fine); say("weights"); N = normals(V, F); m = spots(S, V, N, W, R.names, R, F_, fine)
    if S is b["open"]: V = tongue(V, F_["j"]); N = normals(V, F)
    wi, ww = top4(W); E = np.array([np.r_[c, EYE, d] for c, d in R.eyes], np.float32); say("seventh weight at most %.3f" % float(np.sort(W, 1)[:, -7].max()))
    o = dict(V=V.astype(np.float32), F=F.astype(np.int32), N=N.astype(np.float32), W=wi, w=ww, sky=sky, eyes=E, bones=np.array(R.names), masks=np.array(MASK), size=np.float32(1), **m, **ears(R, P, dict(near=.012, mid=.035, far=.12)[level])); f = OUT / f"body_{level}.npz"; g = f.with_name("tmp_" + f.name); np.savez(g, **o); g.replace(f); say(f.name, f"{f.stat().st_size / 2**20:.0f} MB", {int(k): int(n) for k, n in zip(*np.unique(o["part"], return_counts=True))}); return o
def look(o, level):
    """A quick grey picture, coloured by part, and one by weights."""
    import quick
    G = np.array([(.12, .12, .12), (.10, .13, .10), (.13, .11, .09), (.02, .02, .02), (.20, .05, .04), (.05, .10, .22), (.22, .20, .10), (.04, .04, .10), (.1, .1, .1), (.1, .1, .1), (.13, .10, .13), (.09, .12, .14), (.14, .12, .08)]); r = np.random.default_rng(3); B = r.uniform(.02, .24, (len(o["bones"]), 3)); c = np.einsum("nk,nkc->nc", o["w"], B[o["W"]]); E = [(o[f"ear{s}_V"], o[f"ear{s}_F"], .09) for s in "LR"] + [rc.ball(q[:3], q[3])[:2] + (.02,) for q in o["eyes"]]; ims = []
    for col, (e, t, mm) in ((G[o["part"]], ((-9.5, 12.5, 6.5), (0, .9, 4.4), 40)), (c, ((-9.5, 12.5, 6.5), (0, .9, 4.4), 40)), (G[o["part"]] * .4 + .6 * np.stack([o["loose"], o["bony"], o["sky"]], 1) * .22, ((-9.5, 12.5, 6.5), (0, .9, 4.4), 40)), (G[o["part"]], ((-3.0, 7.4, 8.1), (0, 4.0, 7.75), 50))): ims.append(quick.picture([(o["V"], o["F"], col)] + E, quick.camera(e, t, mm, 1000, 760), sky=24, ss=1, size=5000, floor=.12))
    quick.save(HERE.parent / "look" / "giant" / f"body_{level}.jpg", quick.sheet(ims, 2, ["parts", "weights", "loose bony sky", "head"]))
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if "=" not in q] or ["near", "mid", "far"]; R = Reacher(); P = R.stand(); P.rest()
    for l in a: o = build(l, R, P); look(o, l) if "pic=1" in sys.argv else None
