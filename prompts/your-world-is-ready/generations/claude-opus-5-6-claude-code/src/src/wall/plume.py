"""Feathers as one mesh, and strands. Plain numpy, for the builders."""
import numpy as np

from wall.prims import unit


def feathers(root, d, n, L, w, c0, c1, k=7, bend=0.0, camber=.12, tip=.25, blunt=.5, rng=None):
    """root, d (along), n (upper side) [m,3]; L, w [m]; c0, c1 colours [m,3] (body, tip). Returns V, F, uv (across -1..1, along 0..1), col"""
    m = len(root)
    L, w = np.broadcast_to(L, (m,)), np.broadcast_to(w, (m,))
    d = unit(d)
    n = unit(n - d * (n * d).sum(1, keepdims=True))
    s = np.cross(d, n)
    u = np.linspace(0, 1, k)
    wid = np.sqrt(np.minimum(u / .14, 1)) * np.clip((1 - u) / (1 - blunt), 0, 1) ** .55
    wid[0], wid[-1] = .25, .10
    a = np.array([-1.0, -.5, 0, .5, 1.0])
    bend = np.broadcast_to(bend, (m,))
    mid = root[:, None] + d[:, None] * (u[None, :, None] * L[:, None, None]) + n[:, None] * (bend[:, None] * L[:, None] * u[None] ** 2)[..., None]
    P = mid[:, :, None] + s[:, None, None] * (a[None, None, :, None] * (wid[None, :, None, None] * w[:, None, None, None] * .5)) \
        - n[:, None, None] * ((camber * a ** 2)[None, None, :, None] * wid[None, :, None, None] * w[:, None, None, None])
    if rng is not None:
        P = P + n[:, None, None] * (rng.normal(0, .02, (m, k, 1, 1)) * w[:, None, None, None])
    V = P.reshape(-1, 3)
    i, j = np.meshgrid(np.arange(k - 1), np.arange(4), indexing="ij")
    q = np.stack([i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j], -1).reshape(-1, 4)
    F = (q[None] + (np.arange(m) * k * 5)[:, None, None]).reshape(-1, 4)
    uv = np.stack(np.broadcast_arrays(a[None, None], u[None, :, None], np.zeros((m, 1, 1)))[:2], -1).reshape(-1, 2)
    f = np.clip((u - (1 - tip)) / .12, 0, 1)[None, :, None]
    c = np.asarray(c0)[:, None] * (1 - f) + np.asarray(c1)[:, None] * f
    c = np.repeat(c[:, :, None], 5, 2).reshape(-1, 3)
    return V, F.astype(np.int32), uv, c


def strands(root, d, n, L, rng, k=5, lift=.35, droop=0.0, curl=.12, gather=None):
    """hairs that leave the skin along d with some lift along n. droop: pull downwards. Returns P [m,k,3]"""
    m = len(root)
    L = np.broadcast_to(L, (m,))
    u = np.linspace(0, 1, k)
    d = unit(unit(d) + rng.normal(0, curl, (m, 3)))
    lift = np.broadcast_to(lift, (m,))
    P = root[:, None] + (d[:, None] * u[None, :, None] + n[:, None] * (lift[:, None] * (u[None] - .5 * u[None] ** 2))[..., None]) * L[:, None, None]
    P[..., 2] -= np.broadcast_to(droop, (m,))[:, None] * L[:, None] * u[None] ** 2
    return P


def along(P, line):
    """for points P: nearest place on the polyline: parameter 0..1, tangent, vector from the line"""
    a, b = line[:-1], line[1:]
    ab = b - a
    L = (ab ** 2).sum(1)
    s = np.r_[0, np.cumsum(np.sqrt(L))]
    best, bs, bt, bv = np.full(len(P), 1e9), np.zeros(len(P)), np.zeros((len(P), 3)), np.zeros((len(P), 3))
    for i in range(len(a)):
        u = np.clip(((P - a[i]) @ ab[i]) / L[i], 0, 1)
        v = P - (a[i] + u[:, None] * ab[i])
        e = (v ** 2).sum(1)
        m = e < best
        best[m], bs[m], bv[m] = e[m], (s[i] + u[m] * np.sqrt(L[i])) / s[-1], v[m]
        bt[m] = ab[i] / np.sqrt(L[i])
    return bs, bt, bv
