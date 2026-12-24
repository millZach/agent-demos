"""One foam for the first and the last picture. py/bin/python lead/foamgeo.py [name] [grid mm] [seed] [tiny ones]  -> out/foam_<name>.npz
Bubbles of many sizes -> who owns which point (power distance) -> walls between owners -> the walls pull tight under constant volumes, as soap does.
Result: walls (quads per pair of bubbles), seams (three walls meet), corners (four seams meet), all in metres in the cabin frame, front of the foam at y = 0, seen from -y."""
import sys, time, numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
name = sys.argv[1] if len(sys.argv) > 1 else "a"; h = float(sys.argv[2]) if len(sys.argv) > 2 else .30; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 3
tiny = int(sys.argv[4]) if len(sys.argv) > 4 else 0; t0 = time.time(); rng = np.random.default_rng(seed); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True)
# millimetres here. a clump of suds: x -30..30, z -19..19, y 0 (front) .. 13. pea size down to pinheads
lo, hi = np.array([-30., 0., -19.]), np.array([30., 13., 19.])
big = [5.4, 4.8, 4.2, 3.9, 4.4, 3.6]; first = np.array([(-4.6, 6.0, .6), (5.6, 5.5, 3.6), (4.6, 5.3, -5.6), (-3.4, 5.4, -9.2), (-13.6, 6., -3.4), (13.4, 5.2, -3.6)])
sizes = np.concatenate([big, np.sort(rng.lognormal(np.log(2.75), .28, 420))[::-1].clip(1.7, 3.9), np.sort(rng.uniform(.5, 1.6, 260))[::-1], np.sort(rng.uniform(.24, .52, tiny))[::-1]])
CAP = name.startswith("cap")                                              # a clump on a ball of water (radius 42 mm, middle at y = +42 + 4): a flat heap, round on all sides
if CAP: lo, hi = np.array([-25., -13., -22.]), np.array([25., 14., 22.]); big = [5.2, 4.6, 4.2, 3.7, 4.0, 3.3]; first = np.array([(-3.5, -3.6, 1.), (6.0, -3.0, 4.2), (4.4, -2.6, -6.2), (-7.6, -1.6, -7.4), (-11.8, -1.2, 2.4), (13.6, -.2, -2.)]); sizes = np.concatenate([big, np.sort(rng.lognormal(np.log(2.4), .33, 420))[::-1].clip(1.2, 3.8), np.sort(rng.uniform(.5, 1.5, 420))[::-1]])
FAR = name.startswith("b")                                                # the larger foam far behind, only used for the web of galaxies
if FAR: lo, hi = np.array([-46., 0., -29.]), np.array([46., 34., 29.]); big = [9.2, 8.0, 7.4, 6.6]; first = np.array([(-13.5, 10.5, -3.5), (12., 9.5, 8.5), (17.5, 9., -11.5), (-29., 9., 13.)]); sizes = np.concatenate([big, np.sort(rng.lognormal(np.log(3.7), .30, 420))[::-1].clip(2., 6.4), np.sort(rng.uniform(.75, 1.9, 900))[::-1]])
def inside_cap(p, r): d = np.linalg.norm(p - [0, 46., 0], axis=1); e = np.sqrt((p[:, 0] / 22.) ** 2 + (p[:, 2] / 18.) ** 2); top = 46. - 42 + 0 - 15.5 * np.sqrt(np.clip(1 - e ** 2, 0, 1)); return (d > 42 + .55 * r) & (e < 1) & (p[:, 1] - r > top - .4)
@njit(parallel=True, fastmath=True)
def tight(p, r, C, R, n):
    """for every candidate: distance to the nearest neighbour's skin (negative = inside)"""
    s = np.empty(len(p))
    for i in prange(len(p)):
        b = 1e9
        for k in range(n):
            d = ((p[i, 0] - C[k, 0]) ** 2 + (p[i, 1] - C[k, 1]) ** 2 + (p[i, 2] - C[k, 2]) ** 2) ** .5 - .83 * (R[k] + r)
            if d < b: b = d
        s[i] = b
    return s
CC = np.zeros((len(sizes), 3)); RR = np.zeros(len(sizes)); m = 0
for k, r in enumerate(sizes):
    if k < len(big): CC[m], RR[m] = first[k], r; m += 1; continue
    p = rng.uniform(lo, hi, (20000, 3)); p[:, 1] = p[:, 1] if CAP else np.maximum(p[:, 1], r * .93 + (rng.random(len(p)) ** 3) * .9); s = tight(p, r, CC, RR, m); s = np.where(s > 0, s + (.03 * np.linalg.norm(p, axis=1) if CAP else .08 * p[:, 1]), 1e9)
    if CAP: s = np.where(inside_cap(p, r), s, 1e9)
    i = int(np.argmin(s))                                                 # as tight as possible, front first
    if s[i] < 1e8: CC[m], RR[m] = p[i], r; m += 1
C, R = CC[:m], RR[:m]
say("bubbles", len(C), "smallest", R.min())
air = 2.6 if FAR else 2.2; o0 = lo - [0, air, 0]; dims = np.ceil((hi - o0) / h).astype(int) + 1
@njit(parallel=True, fastmath=True)
def own(dims, o, h, C, R, lists, cnt):
    L = np.zeros((dims[0], dims[1], dims[2]), np.int32); F = np.zeros((dims[0], dims[1], dims[2]), np.bool_)
    for i in prange(dims[0]):
        x = o[0] + i * h; near = lists[i]
        for j in range(dims[1]):
            y = o[1] + j * h
            for l in range(dims[2]):
                z = o[2] + l * h; b = 1e9; w = 0; g = 1e9
                for q in range(cnt[i]):
                    k = near[q]
                    d2 = (C[k, 0] - x) ** 2 + (C[k, 1] - y) ** 2 + (C[k, 2] - z) ** 2; p = d2 - R[k] ** 2
                    if p < b: b = p; w = k + 1
                    e = d2 ** .5 - 1.14 * R[k] - .10
                    if e < g: g = e
                L[i, j, l] = w; F[i, j, l] = g > 0
    return L, F
lists = np.zeros((dims[0], len(C)), np.int64); cnt = np.zeros(dims[0], np.int64)
for i in range(dims[0]): w = np.where(np.abs(C[:, 0] - (o0[0] + i * h)) < R + (9.5 if FAR else 6.))[0]; lists[i, :len(w)] = w; cnt[i] = len(w)
L, far = own(dims, o0, h, C, R, lists, cnt); say("owners", dims)
from scipy import ndimage
lab, _ = ndimage.label(far); outside = lab == lab[dims[0] // 2, 0, dims[2] // 2]; L[outside] = 0
n = dims - 1; vid = lambda I: (I[:, 0].astype(np.int64) * n[1] + I[:, 1]) * n[2] + I[:, 2]; Q, A, B = [], [], []
for a in range(3):
    b, c = (a + 1) % 3, (a + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None); la, lb = L[tuple(s0)], L[tuple(s1)]
    I = np.stack(np.nonzero(la != lb), 1); I = I[(I[:, b] > 0) & (I[:, c] > 0) & (I[:, b] < n[b]) & (I[:, c] < n[c])]; q = []
    for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)): J = I.copy(); J[:, b] -= db; J[:, c] -= dc; q.append(vid(J))
    q = np.stack(q, 1); x, y = la[tuple(I.T)], lb[tuple(I.T)]; f = x > y; q[f] = q[f][:, ::-1]; Q.append(q); A.append(np.minimum(x, y)); B.append(np.maximum(x, y))         # normal points from owner A to owner B
Q, A, B = map(np.concatenate, (Q, A, B)); u, inv = np.unique(Q, return_inverse=True); Q = inv.reshape(Q.shape).astype(np.int64); V = np.stack(np.unravel_index(u, n), 1) * h + o0 + h / 2
key = A.astype(np.int64) * 100000 + B; e = np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), 1); ek = np.tile(key, 4); ue, ei = np.unique(e[:, 0] * len(V) + e[:, 1], return_inverse=True); E = np.stack([ue // len(V), ue % len(V)], 1)
o = np.lexsort((ek, ei)); same = ei[o][1:] == ei[o][:-1]; dif = same & (ek[o][1:] != ek[o][:-1]); nk = np.ones(len(E), int); np.add.at(nk, ei[o][1:][dif], 1); seam = E[nk >= 3]; deg = np.bincount(seam.ravel(), minlength=len(V)); say("quads", len(Q), "seam edges", len(seam), "points", len(V))
edge_of_world = (V[:, 0] < lo[0] + 1.2) | (V[:, 0] > hi[0] - 1.2) | (V[:, 2] < lo[2] + 1.2) | (V[:, 2] > hi[2] - 1.2) | (V[:, 1] > hi[1] - 1.2)
NB = len(C) + 1
@njit(fastmath=True)
def pull(V, Q, A, B, vol0, fixed, its, step, press, nb, seam, deg):
    """area gets smaller, volumes stay: each wall pulls its points in, each bubble pushes back with its pressure"""
    m = len(V); P = np.zeros(nb)
    for it in range(its):
        F = np.zeros((m, 3)); W = np.zeros(m); vol = np.zeros(nb)
        for k in range(len(Q)):
            q = Q[k]; c = (V[q[0]] + V[q[1]] + V[q[2]] + V[q[3]]) * .25; d1 = V[q[2]] - V[q[0]]; d2 = V[q[3]] - V[q[1]]
            nx = .5 * (d1[1] * d2[2] - d1[2] * d2[1]); ny = .5 * (d1[2] * d2[0] - d1[0] * d2[2]); nz = .5 * (d1[0] * d2[1] - d1[1] * d2[0]); ar = (nx * nx + ny * ny + nz * nz) ** .5 + 1e-12
            v = (c[0] * nx + c[1] * ny + c[2] * nz) / 3; vol[A[k]] += v; vol[B[k]] -= v; dp = (P[A[k]] - P[B[k]]) * .25
            for i in range(4):
                a = V[q[(i + 1) & 3]]; b = V[q[(i + 3) & 3]]; p = V[q[i]]
                for j in range(3): F[q[i], j] += (a[j] + b[j] + c[j] - 3 * p[j]) * .33
                F[q[i], 0] += dp * nx; F[q[i], 1] += dp * ny; F[q[i], 2] += dp * nz; W[q[i]] += 1.
        for i in range(m):
            if not fixed[i] and W[i] > 0:
                for j in range(3): V[i, j] += step * F[i, j] / W[i]
        S = np.zeros((m, 3))                                                    # the seams stay smooth curves: each point moves towards the middle of its two neighbours on the seam
        for k in range(len(seam)):
            a, b = seam[k, 0], seam[k, 1]
            for j in range(3): S[a, j] += V[b, j]; S[b, j] += V[a, j]
        for i in range(m):
            if deg[i] >= 2 and not fixed[i]:
                f = .42 if deg[i] == 2 else .16
                for j in range(3): V[i, j] += f * (S[i, j] / deg[i] - V[i, j])
        for b in range(1, nb):
            if vol0[b] > 0: P[b] += press * (vol0[b] - vol[b]) / vol0[b]; P[b] = min(max(P[b], -8.), 8.)
        P[0] = 0.
    return V, P, vol
@njit
def volumes(V, Q, A, B, nb):
    vol = np.zeros(nb)
    for k in range(len(Q)):
        q = Q[k]; c = (V[q[0]] + V[q[1]] + V[q[2]] + V[q[3]]) * .25; x = np.cross(V[q[2]] - V[q[0]], V[q[3]] - V[q[1]]) * .5; v = (c * x).sum() / 3; vol[A[k]] += v; vol[B[k]] -= v
    return vol
vol0 = volumes(V, Q, A, B, NB); cut = np.zeros(NB, bool); w = np.unique(Q[edge_of_world[Q].any(1)]); hit = edge_of_world[Q].any(1); cut[A[hit]] = True; cut[B[hit]] = True; cut[0] = True; vv = np.where(cut, 0, np.abs(vol0)); sgn = np.sign(vol0[~cut]).mean(); say("sign of volumes", sgn)
if sgn < 0: Q = Q[:, ::-1].copy(); vol0 = -vol0
V, P, vol = pull(V.astype(np.float64), Q, A.astype(np.int64), B.astype(np.int64), np.where(cut, 0, np.maximum(vol0, 0)), edge_of_world, 110, .55, 1.2, NB, seam.astype(np.int64), deg.astype(np.int64)); ok = ~cut & (vol0 > 0)
say("pulled tight. volume kept to", np.percentile(np.abs(vol[ok] / vol0[ok] - 1), [50, 90, 99]).round(3), "moved", np.linalg.norm(V - (np.stack(np.unravel_index(u, n), 1) * h + o0 + h / 2), axis=1).max().round(2), "mm")
np.savez(f"out/foam_{name}.npz", V=(V * 1e-3).astype(np.float32), Q=Q.astype(np.int32), A=A.astype(np.int32), B=B.astype(np.int32), seam=seam.astype(np.int32), deg=deg.astype(np.int16), C=C * 1e-3, R=R * 1e-3); say("saved", f"out/foam_{name}.npz")
