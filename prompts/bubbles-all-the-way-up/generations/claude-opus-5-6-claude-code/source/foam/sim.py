"""The foam in motion. Soap physics in slow motion: every wall pulls with the same force, every bubble keeps its air, films have weight, so they swing.
It runs on a net of its own (0.3 mm, only the piece round still 1); film and water are carried along by it (foam/move.py).
PYTHONPATH=lib:foam py/bin/python foam/sim.py rest                   out/foam/net0.npz -> out/foam/net.npz (all walls at rest) and out/foam/sim.npz (the net that moves, its pressures, and the small forces left over in still 1: they are taken off, so still 1 is a place of rest)
PYTHONPATH=lib:foam py/bin/python foam/sim.py run <from> <to> [fps=30] [fine=1: twice as many round the bursts] [to=moves] [settle=1.] [go=<saved state>]      -> out/foam/moves/<milliseconds>.npy
Millimetres, seconds. The growth of the whole foam (plan.grown) is not in here: move.py puts it on."""
import sys, time, os, numpy as np
from numba import njit, prange, set_num_threads
from plan import *
t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True)
C_ = 62.; KV = 26.; DAMP = 6.5; VISC = .04; GHOST = .03; SPRING = .2; PUSH = .25; RATE = 720; NT = int(os.environ.get("NUMBA_NUM_THREADS", 10)); set_num_threads(NT); byname = {e["name"]: e for e in POPS}
def corners(Q, n):
    """for every point: in which corners of which faces it sits"""
    f = Q.ravel(); o = np.argsort(f, kind="stable"); return np.searchsorted(f[o], np.arange(n + 1)), o
@njit(inline="always", fastmath=True)
def tri(ax, ay, az, bx, by, bz, f):
    """pull on the two outer corners of the triangle (middle, a, b)"""
    hx, hy, hz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx; l = f / ((hx * hx + hy * hy + hz * hz) ** .5 + 1e-7); hx *= l; hy *= l; hz *= l
    return by * hz - bz * hy, bz * hx - bx * hz, bx * hy - by * hx, hy * az - hz * ay, hz * ax - hx * az, hx * ay - hy * ax
@njit(parallel=True, fastmath=True, cache=True)
def pullfaces(X, Q, s, dp, Fq):
    for k in prange(len(Q)):
        a, b, c, d = Q[k, 0], Q[k, 1], Q[k, 2], Q[k, 3]; x0, y0, z0, x1, y1, z1, x2, y2, z2, x3, y3, z3 = X[a, 0], X[a, 1], X[a, 2], X[b, 0], X[b, 1], X[b, 2], X[c, 0], X[c, 1], X[c, 2], X[d, 0], X[d, 1], X[d, 2]; mx, my, mz = (x0 + x1 + x2 + x3) * .25, (y0 + y1 + y2 + y3) * .25, (z0 + z1 + z2 + z3) * .25
        ux, uy, uz, vx, vy, vz = x2 - x0, y2 - y0, z2 - z0, x3 - x1, y3 - y1, z3 - z1; e = dp[k] * .125; ex, ey, ez = e * (uy * vz - uz * vy), e * (uz * vx - ux * vz), e * (ux * vy - uy * vx)
        if s[k] <= 0:
            for i in range(4): Fq[k, i, 0] = ex; Fq[k, i, 1] = ey; Fq[k, i, 2] = ez
            continue
        f = -.5 * s[k]; x0 -= mx; x1 -= mx; x2 -= mx; x3 -= mx; y0 -= my; y1 -= my; y2 -= my; y3 -= my; z0 -= mz; z1 -= mz; z2 -= mz; z3 -= mz
        a0, a1, a2, b0, b1, b2 = tri(x0, y0, z0, x1, y1, z1, f); c0, c1, c2, d0, d1, d2 = tri(x1, y1, z1, x2, y2, z2, f); e0, e1, e2, f0, f1, f2 = tri(x2, y2, z2, x3, y3, z3, f); g0, g1, g2, h0, h1, h2 = tri(x3, y3, z3, x0, y0, z0, f)
        ex -= .25 * (a0 + b0 + c0 + d0 + e0 + f0 + g0 + h0); ey -= .25 * (a1 + b1 + c1 + d1 + e1 + f1 + g1 + h1); ez -= .25 * (a2 + b2 + c2 + d2 + e2 + f2 + g2 + h2)
        Fq[k, 0, 0] = ex + a0 + h0; Fq[k, 0, 1] = ey + a1 + h1; Fq[k, 0, 2] = ez + a2 + h2; Fq[k, 1, 0] = ex + b0 + c0; Fq[k, 1, 1] = ey + b1 + c1; Fq[k, 1, 2] = ez + b2 + c2; Fq[k, 2, 0] = ex + d0 + e0; Fq[k, 2, 1] = ey + d1 + e1; Fq[k, 2, 2] = ez + d2 + e2; Fq[k, 3, 0] = ex + f0 + g0; Fq[k, 3, 1] = ey + f1 + g1; Fq[k, 3, 2] = ez + f2 + g2
@njit(parallel=True, fastmath=True, cache=True)
def airof(X, Q, A, B, T, cuts):
    """volume of every bubble, one row for each thread"""
    for w in prange(T.shape[0]):
        for i in range(T.shape[1]): T[w, i] = 0.
        for k in range(cuts[w], cuts[w + 1]):
            a, b, c, d = Q[k, 0], Q[k, 1], Q[k, 2], Q[k, 3]; ux, uy, uz = X[c, 0] - X[a, 0], X[c, 1] - X[a, 1], X[c, 2] - X[a, 2]; vx, vy, vz = X[d, 0] - X[b, 0], X[d, 1] - X[b, 1], X[d, 2] - X[b, 2]
            v = ((X[a, 0] + X[b, 0] + X[c, 0] + X[d, 0]) * (uy * vz - uz * vy) + (X[a, 1] + X[b, 1] + X[c, 1] + X[d, 1]) * (uz * vx - ux * vz) + (X[a, 2] + X[b, 2] + X[c, 2] + X[d, 2]) * (ux * vy - uy * vx)) / 24.; T[w, A[k]] += v; T[w, B[k]] -= v
def airs(X, Q, A, B, nb): T = np.empty((NT, nb)); airof(X, Q, A, B, T, np.linspace(0, len(A), NT + 1).astype(np.int64)); return T.sum(0)
@njit(parallel=True, fastmath=True, cache=True)
def gather(Fq, st, co, n):
    F = np.zeros((n, 3))
    for i in prange(n):
        x = y = z = 0.
        for q in range(st[i], st[i + 1]): c = co[q]; k, j = c >> 2, c & 3; x += Fq[k, j, 0]; y += Fq[k, j, 1]; z += Fq[k, j, 2]
        F[i, 0] = x; F[i, 1] = y; F[i, 2] = z
    return F
@njit(parallel=True, fastmath=True, cache=True)
def masses(X, Q, s, st, co, c2, least, dt):
    """weight of the film at every point; where faces are squeezed it is made heavier, so that the steps stay stable"""
    n = len(st) - 1; M = np.empty(n)
    for i in prange(n):
        m = 0.; e = 0.
        for q in range(st[i], st[i + 1]):
            k = co[q] >> 2; a, b, c, d = Q[k, 0], Q[k, 1], Q[k, 2], Q[k, 3]; ux, uy, uz = X[c, 0] - X[a, 0], X[c, 1] - X[a, 1], X[c, 2] - X[a, 2]; vx, vy, vz = X[d, 0] - X[b, 0], X[d, 1] - X[b, 1], X[d, 2] - X[b, 2]; x, y, z = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx; g = .5 * (x * x + y * y + z * z) ** .5; m += s[k] * .25 * g; e += s[k] * min((ux * ux + uy * uy + uz * uz + vx * vx + vy * vy + vz * vz) / (4 * g + 1e-9), 12.)
        M[i] = max(max(m, least) / c2, 1.6 * e * dt * dt)
    return M
@njit(parallel=True, fastmath=True, cache=True)
def push(P, A, B, dp, outer, blow, s):
    """air pushes only on films that are still there"""
    for k in prange(len(A)): dp[k] = (P[A[k]] - P[B[k]]) if s[k] >= 1. else 0.
    for k in prange(len(outer)):
        if s[outer[k]] >= 1.: dp[outer[k]] += blow[k]
@njit(parallel=True, fastmath=True, cache=True)
def move(X, V, W, Fq, st, co, Q, M, rest, fixed, dt, damp, visc, top, REF, s, spring):
    """speed from force; neighbours drag each other a little, so nothing ripples from point to point. spring: a film has nothing that holds its points in place sideways, so a weak net of springs does"""
    n = len(X)
    for i in prange(n):
        x = y = z = 0.; a = b = c = 0.; m = 0; ws = 0.; dx, dy, dz = X[i, 0] - REF[i, 0], X[i, 1] - REF[i, 1], X[i, 2] - REF[i, 2]
        for q in range(st[i], st[i + 1]):
            e = co[q]; k, j = e >> 2, e & 3; x += Fq[k, j, 0]; y += Fq[k, j, 1]; z += Fq[k, j, 2]; w = .5 * spring * s[k]; ws += s[k]
            for g in (1, 3): p = Q[k, (j + g) & 3]; a += V[p, 0]; b += V[p, 1]; c += V[p, 2]; m += 1; x += w * (X[p, 0] - REF[p, 0] - dx); y += w * (X[p, 1] - REF[p, 1] - dy); z += w * (X[p, 2] - REF[p, 2] - dz)
        if m == 0 or fixed[i]: W[i, 0] = W[i, 1] = W[i, 2] = 0.; continue
        r = ws * 2. / m; h = dt / M[i]; m = 1. / m; vx = V[i, 0] + visc * (a * m - V[i, 0]) + h * (x - r * rest[i, 0]); vy = V[i, 1] + visc * (b * m - V[i, 1]) + h * (y - r * rest[i, 1]); vz = V[i, 2] + visc * (c * m - V[i, 2]) + h * (z - r * rest[i, 2]); vx *= damp; vy *= damp; vz *= damp; l = (vx * vx + vy * vy + vz * vz) ** .5
        if l > top: l = top / l; vx *= l; vy *= l; vz *= l
        W[i, 0] = vx; W[i, 1] = vy; W[i, 2] = vz
    for i in prange(n):
        for j in range(3): X[i, j] += dt * W[i, j]
@njit(parallel=True, fastmath=True, cache=True)
def _settle(X, Q, st, co, fixed, its):
    Y = X.copy()
    for it in range(its):
        for i in prange(len(X)):
            if fixed[i]: Y[i] = X[i]; continue
            a = b = c = 0.; m = 0
            for q in range(st[i], st[i + 1]):
                e = co[q]; k, j = e >> 2, e & 3
                for g in (1, 2, 3): p = Q[k, (j + g) & 3]; w = 1. if g != 2 else .5; a += w * (X[p, 0] - X[i, 0]); b += w * (X[p, 1] - X[i, 1]); c += w * (X[p, 2] - X[i, 2]); m += 1
            if m: h = .7 / m; Y[i, 0] = X[i, 0] + h * a; Y[i, 1] = X[i, 1] + h * b; Y[i, 2] = X[i, 2] + h * c
        X, Y = Y, X
    return X
def alias(NEW, NB):
    """who is one bubble with whom in still 1"""
    g = np.arange(NB)
    for k, v in NEW.items(): g[v] = byname[k].get("of", 0)
    return g
full = lambda a, b: np.minimum(a, b).astype(np.int64) * 100000 + np.maximum(a, b)
if sys.argv[1] == "rest":
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    z = np.load("out/foam/net0.npz"); X0, Q, known, back = z["V"], z["Q"].astype(np.int64), z["known"], z["back"]; st, co = corners(Q, len(X0)); X = _settle(X0.copy(), Q, st, co, known | back, 44); say("all walls at rest"); keep = {k: z[k] for k in z.files if k not in ("V", "Q", "back", "Lf", "cell", "core")}; np.savez("out/foam/net.npz", V=X.astype(np.float32), Q=Q.astype(np.int32), **keep); say("saved out/foam/net.npz")
    # the net that moves: every second node of the fine one; each of its points = middle of the fine points in its cell
    L = z["Lf"]; nf = np.array(L.shape) - 1; n = nf // 2; L = L[: 2 * n[0] + 1: 2, : 2 * n[1] + 1: 2, : 2 * n[2] + 1: 2]; u = z["cell"]; fine = z["fine"]; J = np.stack(np.unravel_index(u[fine], nf), 1) // 2; ok = (J < n).all(1); g = (J[:, 0].astype(np.int64) * n[1] + J[:, 1]) * n[2] + J[:, 2]; Qs, As, Bs = [], [], []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None); la, lb = L[tuple(s0)], L[tuple(s1)]; I = np.stack(np.nonzero(la != lb), 1); I = I[(I[:, b] > 0) & (I[:, c] > 0) & (I[:, b] < n[b]) & (I[:, c] < n[c])]; q = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)): j = I.copy(); j[:, b] -= db; j[:, c] -= dc; q.append((j[:, 0].astype(np.int64) * n[1] + j[:, 1]) * n[2] + j[:, 2])
        q = np.stack(q, 1); x, y = la[tuple(I.T)], lb[tuple(I.T)]; f = x > y; q[f] = q[f][:, ::-1]; Qs.append(q); As.append(np.minimum(x, y)); Bs.append(np.maximum(x, y))
    Q, A, B = map(np.concatenate, (Qs, As, Bs)); A, B = A.astype(np.int64), B.astype(np.int64); o = np.argsort(Q.min(1), kind="stable"); Q, A, B = Q[o], A[o], B[o]; uu, inv = np.unique(Q, return_inverse=True); Q = inv.reshape(Q.shape).astype(np.int64); nV = len(uu); k = ok & np.isin(g, uu); i = np.searchsorted(uu, g[k]); num = np.bincount(i, minlength=nV); Xf = X[fine][k]; Xc = np.stack([np.bincount(i, Xf[:, d], nV) for d in range(3)], 1) / np.maximum(num, 1)[:, None]; core = np.bincount(i, z["core"][fine][k], nV) / np.maximum(num, 1); say("moving net", len(Q), "faces", nV, "points; without a fine point:", int((num == 0).sum()))
    st, co = corners(Q, nV); bad = num == 0; bad.any() and Xc.__setitem__(slice(None), _settle(Xc, Q, st, co, ~bad, 60)); NEW = dict(zip(z["names"].tolist(), z["new"].tolist())); NB = max(A.max(), B.max(), len(z["R"]) + len(NEW)) + 1; gs = alias(NEW, NB); on = gs[A] != gs[B]; o0 = np.array([-30., -2.2, -19.]); e = np.minimum.reduce([Xc[:, 0] + 29.0, 29.0 - Xc[:, 0], Xc[:, 2] + 18.3, 18.3 - Xc[:, 2]]); fixed = (e < .9) | (Xc[:, 1] > 11.8); say("the tightest", np.percentile(np.linalg.norm(Xc[Q[:, 0]] - Xc[Q[:, 1]], axis=1), [0, 1, 50]).round(3))
    X = Xc; s = on.astype(float); Fq = np.zeros((len(Q), 4, 3)); pullfaces(X, Q, s, np.zeros(len(Q)), Fq); F = gather(Fq, st, co, nV); q = X[Q]; nr = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) / 2; N = np.zeros((nV, 3)); KEY = full(gs[A], gs[B]); uk, kk = np.unique(KEY[on], return_inverse=True); qq = Q[on]; nw = np.full(nV, -1); many = np.zeros(nV, bool)
    for i in range(4): np.add.at(N, qq[:, i], nr[on] / 4); nw[qq[:, i]] = kk
    for i in range(4): many[qq[:, i]] |= nw[qq[:, i]] != kk
    sg = np.where(gs[A] < gs[B], 1., -1.); assert (sg[on] > 0).mean() > .5
    k = (nw >= 0) & ~many & ~fixed; num = np.bincount(nw[k], -(F[k] * N[k]).sum(1), len(uk)); den = np.bincount(nw[k], (N[k] ** 2).sum(1), len(uk)); w = np.sqrt(np.bincount(nw[k], np.linalg.norm(N[k], axis=1), len(uk))); good = den > 0; r = np.arange(good.sum()); M = sp.csr_matrix((np.r_[w[good], -w[good]], (np.r_[r, r], np.r_[uk[good] // 100000, uk[good] % 100000])), shape=(len(r), NB)); P = np.r_[0, sl.lsqr(M[:, 1:], w[good] * num[good] / den[good], damp=1e-3, iter_lim=800)[0]]; say("pressures", np.percentile(P[1:521], [1, 25, 50, 75, 99]).round(2))
    P = P[gs]; vol = airs(X, Q, A, B, NB); P1 = P.copy()
    for k_, v in NEW.items(): P1[v] = P[v] + (2.4 / byname[k_]["r"] if byname[k_]["kind"] == "front" else .12)
    pullfaces(X, Q, s, np.where(on, P[A] - P[B], 0.), Fq); F = gather(Fq, st, co, nV); say("forces left over in still 1 (share of a wall's pull):", (np.percentile(np.linalg.norm(F[(core > .9) & ~fixed], axis=1), [50, 90, 99, 100]) / .3).round(3))
    np.savez("out/foam/sim.npz", X=X, Q=Q.astype(np.int32), A=A.astype(np.int32), B=B.astype(np.int32), P=P1, vol=vol, rest=F * core[:, None], core=core, fixed=fixed, R=np.r_[0, z["R"], [byname[k]['r'] if 'r' in byname[k] else 2.5 for k in NEW]], names=z["names"], new=z["new"]); say("saved out/foam/sim.npz"); sys.exit()
# ---------------------------------------------------------------- run
a, b = float(sys.argv[2]), float(sys.argv[3]); kw = dict(x.split("=") for x in sys.argv[4:]); fps = float(kw.get("fps", 30)); r = np.load("out/foam/sim.npz"); X, P0, V0, rest, core, fixed = [r[k] for k in ("X", "P", "vol", "rest", "core", "fixed")]; Q, A, B = [r[k].astype(np.int64) for k in "QAB"]; REF = X.copy(); NEW = dict(zip(r["names"].tolist(), r["new"].tolist())); NB = len(P0); nV, nF = len(X), len(Q); dt = 1 / RATE; to = f"out/foam/{kw.get('to', 'moves')}"; os.makedirs(to, exist_ok=True); st, co = corners(Q, nV); KEY = full(A, B); cen = X[Q].mean(1); s = np.ones(nF)
rng = np.random.default_rng(12); grow = np.clip(rng.normal(0, .013, NB), -.022, .03); grow[NB - len(NEW):] = 0; grow[[154, 285, 262, 164]] = (.006, 0, .004, .004)
wall = {}                                                                    # the walls that go: name -> faces, distance of each from where the hole begins
def add(name, m, t, off=(0, 0, 0)): i = np.nonzero(m)[0]; c = cen[i].mean(0) + off; c = cen[i[np.argmin(np.linalg.norm(cen[i] - c, axis=1))]]; d = np.linalg.norm(cen[i] - c, axis=1); wall[name] = (i, d, d.max(), t, c)
for e in POPS:
    n, o = NEW.get(e["name"]), e.get("of")
    if e["kind"] == "split": add(e["name"], KEY == full(o, n), e["t"], (0, -.9, .3))
    if e["kind"] == "front": add(e["name"], KEY == n, e["t"], (.3, 0, .3))
    if e["kind"] == "burst": add(e["name"], KEY == o, e["t"], (.8, 0, .6))
    if e["kind"] == "tunnel": add(e["name"], KEY == o, e["t"], (.5, 0, .5))
say("walls that go:", {k: (len(v[0]), float(v[2].round(2)), v[3]) for k, v in wall.items()})
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); VN = {}
for e in POPS:
    n = NEW.get(e["name"])
    if e["kind"] == "front": VN[e["name"]] = 4 / 3 * np.pi * e["r"] ** 3 * .62
    if e["kind"] == "split": VN[e["name"]] = V0[n] / (V0[n] + V0[e["of"]])
def tension(t):
    """1 = film, a little = only a memory of a film (it keeps its points in order)"""
    for i, d, R, tp, _ in wall.values(): s[i] = np.where(d < R * 1.02 * (t - tp) / HOLE, GHOST, 1.) if t > tp else 1.
def air(t, vol):
    """pressure of every bubble now. Bubbles that are cut by the edge of the piece: only the change of their air counts"""
    T = V0 + SIZE * (np.exp(3 * grow * (t - STILL)) - 1); S = SIZE + 0.
    for e in POPS:
        n, o = NEW.get(e["name"]), e.get("of")
        if e["kind"] == "front": T[n] = S[n] = VN[e["name"]]
        if e["kind"] == "tunnel" and t > e["t"]: T[o] *= 1 + PUSH * min((t - e["t"]) / (e["pinch"] - e["t"]), 1.)            # its gap stays open, and opens a little more, until the tunnel in it has broken
        if e["kind"] == "split": both = (V0[n] + V0[o]) * np.exp(3 * grow[o] * (t - STILL)); T[n] = S[n] = VN[e["name"]] * both; T[o] = S[o] = both - T[n]
    P = P0 + np.clip(KV * (T - vol) / S, -9, 9)
    for e in POPS:
        n, o = NEW.get(e["name"]), e.get("of"); k = float(sm((t - e["t"]) / .02))
        if e["kind"] == "split" and k > 0: both = P0[o] + np.clip(KV * (T[o] + T[n] - vol[o] - vol[n]) / (S[o] + S[n]), -9, 9); P[o] += k * (both - P[o]); P[n] += k * (both - P[n])
        if e["kind"] == "front" and k > 0: P[n] *= 1 - k
        if e["kind"] == "burst" and k > 0: P[o] *= 1 - k
        if e["kind"] == "tunnel" and k > 0: P[o] *= 1 - float(sm((t - e["pinch"] - .05) / .4))
    P[0] = 0.; return P
cut = np.zeros(NB, bool); f_ = fixed[Q].any(1); cut[A[f_]] = True; cut[B[f_]] = True; cut[0] = False; SIZE = np.where(cut | (V0 < .02), 4.2 * np.maximum(r["R"], .3) ** 3, V0); grow[cut] = 0                 # bubbles at the edge of the piece
outer = np.nonzero(A == 0)[0]; ph = rng.uniform(0, 6.3, 6); kk = rng.normal(0, .16, (6, 2)); fr = np.array([1.1, 1.5, 2.0, 2.7, 3.4, 1.8]) * 6.283; co_ = cen[outer]
def gust(t): return (.012 + .055 * float(breath(t))) * sum(np.sin(fr[i] * t + ph[i] + co_[:, 0] * kk[i, 0] + co_[:, 2] * kk[i, 1]) for i in range(6)) / 6
def look(t, w, vol, P):
    """the bubbles that move most"""
    m = np.zeros(NB); np.maximum.at(m, A, w[Q].max(1)); np.maximum.at(m, B, w[Q].max(1)); m[0] = 0
    for j in np.argsort(-m)[:8]: k = (A == j) | (B == j); print(f"    bubble {j} fastest {m[j]:.1f}  air {vol[j]:.3f} at rest {V0[j]:.3f} size {SIZE[j]:.3f}  pressure {P[j]:.2f} at rest {P0[j]:.2f}  cut {cut[j]}  faces {k.sum()}  at {cen[k].mean(0).round(1)}  neighbours {sorted(set(A[k]) | set(B[k]))[:9]}")
V, W = np.zeros_like(X), np.zeros_like(X); go = kw.get("go")
if go: g = np.load(f"out/foam/state_{go}.npz"); X, V = g["X"], g["V"]
n0 = int(round((a - float(kw.get("settle", 0 if go else 1.))) * RATE)); n1 = int(round(b * RATE)); every = int(round(RATE / fps)); Fq = np.zeros((nF, 4, 3)); dp = np.zeros(nF); vol = airs(X, Q, A, B, NB); M = None; say("begin", nF, "faces"); clock = time.time(); fine = [e["t"] for e in POPS] + [e["pinch"] for e in POPS if "pinch" in e] if int(kw.get("fine", 0)) else []          # round the bursts twice as many pictures
for i in range(n0, n1 + 1):
    t = max(i / RATE, a)
    if i % 3 == 0 or M is None: tension(t)
    if i % 12 == 0 or M is None: M = masses(X, Q, s, st, co, C_ ** 2, .3 * .09, dt); blow = gust(t)
    old = vol; vol = airs(X, Q, A, B, NB); P = air(t, vol) - np.clip(.012 * (vol - old) / dt / np.maximum(SIZE, .3), -4, 4); P[0] = 0.; push(P, A, B, dp, outer, blow, s)
    if i >= a * RATE and (i % every == 0 or fine and i % (every // 2) == 0 and any(-.05 < t - q < .62 for q in fine)):
        d = X - REF; np.save(f"{to}/{round(t * 1000):05d}.npy", np.round(np.clip(d / 8., -1, 1) * 32767).astype(np.int16))
        if i % (every * 12) == 0: l = np.linalg.norm(d, axis=1); w = np.linalg.norm(V, axis=1); j = int(w.argmax()); say(f"t {t:.2f}  {(time.time() - clock) / max(i - n0, 1) * 1e3:.1f} ms a step  speed half {np.median(w[core > .9]):.2f} most {w[j]:.1f} at {REF[j].round(1)}  away from still 1 {np.percentile(l, [50, 99, 100]).round(3)} most at {REF[l.argmax()].round(1)}"); "look" in kw and look(t, w, vol, P)
    if i == n0 + 8: clock = time.time() - 8 * .0
    pullfaces(X, Q, s, dp, Fq); move(X, V, W, Fq, st, co, Q, M, rest, fixed, dt, np.exp(-DAMP * dt * (3 if i < a * RATE else 1)), VISC, 120., REF, s, SPRING); V, W = W, V
"keep" in kw and np.savez(f"out/foam/state_{round(b * 1000):05d}.npz", X=X, V=V); say("done")
