"""Surface nets and small tools for distance fields (numba)."""
import math, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from numba import njit


@njit(inline="always", fastmath=True)
def smin(a, b, k):
    if k <= 0: return min(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * .25


@njit(inline="always", fastmath=True)
def smax(a, b, k):
    if k <= 0: return max(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * .25


def nets(F, X, Y, Z):
    S = F < 0; c = np.zeros(tuple(n - 1 for n in F.shape), np.int8)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): c += S[i:F.shape[0] - 1 + i, j:F.shape[1] - 1 + j, k:F.shape[2] - 1 + k]
    act = (c > 0) & (c < 8); I = np.argwhere(act); idx = -np.ones(act.shape, np.int32); idx[act] = np.arange(len(I)); P = np.zeros((len(I), 3)); W = np.zeros(len(I)); ax = [X, Y, Z]
    for d in range(3):
        o = [e for e in range(3) if e != d]
        for u in (0, 1):
            for v in (0, 1):
                A = I.copy(); A[:, o[0]] += u; A[:, o[1]] += v; B = A.copy(); B[:, d] += 1; fa, fb = F[tuple(A.T)], F[tuple(B.T)]; x = (fa < 0) != (fb < 0)
                t = np.where(x, fa / np.where(x, fa - fb, 1), 0); q = np.stack([ax[e][A[:, e]] for e in range(3)], 1).astype(float); q[:, d] += t * (ax[d][B[:, d]] - ax[d][A[:, d]]); P += q * x[:, None]; W += x
    P /= W[:, None]; quads = []
    for d in range(3):
        o = [(d + 1) % 3, (d + 2) % 3]; A = np.moveaxis(S, d, 0); e = A[:-1] != A[1:]; inside = A[:-1] & e; e = np.moveaxis(e, 0, d); inside = np.moveaxis(inside, 0, d); E = np.argwhere(e)
        E = E[(E[:, o[0]] > 0) & (E[:, o[1]] > 0) & (E[:, o[0]] < F.shape[o[0]] - 1) & (E[:, o[1]] < F.shape[o[1]] - 1)]; way = inside[tuple(E.T)]; q = []
        for u, v in ((1, 1), (0, 1), (0, 0), (1, 0)):
            K = E.copy(); K[:, o[0]] -= u; K[:, o[1]] -= v; q.append(idx[tuple(K.T)])
        q = np.stack(q, 1); q[~way] = q[~way][:, ::-1]; quads.append(q)
    q = np.concatenate(quads); return P, q[(q >= 0).all(1)]


def biggest(P, f):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]]]); n, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P), len(P))), directed=False)
    keep = l == np.bincount(l).argmax(); new = np.cumsum(keep) - 1; return P[keep], new[f[keep[f[:, 0]]]]


def neighbours(n, f):
    from scipy.sparse import coo_matrix
    e = np.concatenate([f[:, [i, (i + 1) % f.shape[1]]] for i in range(f.shape[1])]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1
    return A


def surface(fill, X, Y, Z, at, steps=3, e=.05, one=True):
    """grid -> points on the surface, evenly spread, and squares (outwards)"""
    P, f = nets(fill(), X, Y, Z); P, f = biggest(P, f) if one else (P, f); A = neighbours(len(P), f); w = np.asarray(A.sum(1)).ravel()[:, None]; cell = min(np.diff(X).min(), np.diff(Y).min(), np.diff(Z).min()); e = max(e, cell * .1)
    for it in range(steps):
        G = np.stack([(at(P + np.eye(3)[i] * e) - at(P - np.eye(3)[i] * e)) / (2 * e) for i in range(3)], 1); G2 = np.maximum((G ** 2).sum(1), .2); P = P - (np.clip(at(P) / G2, -cell, cell))[:, None] * G
        if it < steps - 1: L = A @ P / w - P; n = G / np.sqrt(G2)[:, None]; L -= (L * n).sum(1)[:, None] * n; P = P + .5 * L
    return P, f


def normals(v, f):
    n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, -1]] - v[f[:, 1]]) if f.shape[1] == 4 else np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); N = np.zeros_like(v)
    for i in range(f.shape[1]):
        for k in range(3): N[:, k] += np.bincount(f[:, i], n[:, k], len(v))
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
