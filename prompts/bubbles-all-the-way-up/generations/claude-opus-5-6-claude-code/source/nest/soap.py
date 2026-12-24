"""How soap walls pull tight: every wall gets as small as it can while every bubble keeps its volume. Used by nest/big.py (shape) and nest/move.py (motion)."""
import numpy as np
from numba import njit, prange
STIFF = 20.
@njit(parallel=True, fastmath=True, cache=True)
def pull(V, P, Q, A, B, wq, grp, vol0, free, its, step, press, seam, ws, relax, cs, cq, U, keep):
    """area gets smaller, volumes stay. wq = tension of every quad (0 = wall is gone), grp = bubble -> group, ws = how much a seam edge is still a seam, free = how easily a point moves, U = speed of every point, keep = how much of it lasts to the next step"""
    m = len(V); nb = len(P); F = np.zeros((m, 3)); vol = np.zeros(nb); S = np.zeros((m, 3)); D = np.zeros(m); G = np.zeros((len(Q), 7)); R = P.copy()
    for it in range(its):
        for k in prange(len(Q)):
            q0, q1, q2, q3 = Q[k, 0], Q[k, 1], Q[k, 2], Q[k, 3]
            for j in range(3): G[k, j] = (V[q0, j] + V[q1, j] + V[q2, j] + V[q3, j]) * .25
            a0, a1, a2 = V[q2, 0] - V[q0, 0], V[q2, 1] - V[q0, 1], V[q2, 2] - V[q0, 2]; b0, b1, b2 = V[q3, 0] - V[q1, 0], V[q3, 1] - V[q1, 1], V[q3, 2] - V[q1, 2]; G[k, 3] = .5 * (a1 * b2 - a2 * b1); G[k, 4] = .5 * (a2 * b0 - a0 * b2); G[k, 5] = .5 * (a0 * b1 - a1 * b0)
        vol[:] = 0
        for k in range(len(Q)):
            a_, b_ = grp[A[k]], grp[B[k]]
            if a_ != b_ and wq[k] > 0: v = (G[k, 0] * G[k, 3] + G[k, 1] * G[k, 4] + G[k, 2] * G[k, 5]) / 3; vol[a_] += v; vol[b_] -= v
        for b in range(1, nb):
            if vol0[b] > 0: e = min(max((vol0[b] - vol[b]) / vol0[b], -.3), .3); P[b] = min(max(P[b] + press * e, -8.), 8.); R[b] = P[b] + STIFF * e
        for k in prange(len(Q)): G[k, 6] = (R[grp[A[k]]] - R[grp[B[k]]]) * .25 * wq[k]
        for i in prange(m):
            w_ = 0.; f0 = f1 = f2 = 0.
            for e in range(cs[i], cs[i + 1]):
                k, c = cq[e] >> 2, cq[e] & 3; w = wq[k]
                if w <= 0: continue
                a, b = Q[k, (c + 1) & 3], Q[k, (c + 3) & 3]; r = .33 * w; w_ += w
                f0 += (V[a, 0] + V[b, 0] + G[k, 0] - 3 * V[i, 0]) * r + G[k, 6] * G[k, 3]; f1 += (V[a, 1] + V[b, 1] + G[k, 1] - 3 * V[i, 1]) * r + G[k, 6] * G[k, 4]; f2 += (V[a, 2] + V[b, 2] + G[k, 2] - 3 * V[i, 2]) * r + G[k, 6] * G[k, 5]
            if free[i] <= 0 or w_ < .3: F[i, 0] = F[i, 1] = F[i, 2] = 0.
            else: F[i, 0], F[i, 1], F[i, 2] = f0 / w_, f1 / w_, f2 / w_
        for i in prange(m):
            for j in range(3): U[i, j] = min(max(keep * U[i, j] + step * F[i, j], -.12), .12); V[i, j] += U[i, j] * free[i]
            S[i, 0] = S[i, 1] = S[i, 2] = D[i] = 0.
        for k in range(len(seam)):
            a, b, w = seam[k, 0], seam[k, 1], ws[k]
            if w > 0:
                D[a] += w; D[b] += w
                for j in range(3): S[a, j] += w * V[b, j]; S[b, j] += w * V[a, j]
        for i in prange(m):
            if D[i] >= 1.5 and free[i] > 0:
                f = (.42 if D[i] < 2.5 else .16) * relax * free[i]
                for j in range(3): V[i, j] += f * (S[i, j] / D[i] - V[i, j])
    return vol
def corners(Q, n): f = Q.ravel(); o = np.argsort(f, kind="stable"); return np.searchsorted(f[o], np.arange(n + 1)), o
def volumes(V, Q, A, B, n): q = V[Q]; c = q.mean(1); x = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * .5; v = (c * x).sum(1) / 3; return np.bincount(A, v, n) - np.bincount(B, v, n)
