"""Our shoulders and cream linen shirt, for the view from the cup: the head is bent down, so seen from the head the chest comes forward under the chin.
Points in the head's space (mm). No Blender in here."""
import math
import numpy as np
from numba import njit, prange
import shape
from shape import smin, smax, ell, seg, cone, g1, ss
from paint import vn, fb

from shape import N0, D, F, body


@njit(fastmath=True)
def cloth(x, y, z):
    r, ax, d, f = body(x, y, z); sg = 1.0 if x > 0 else -1.0
    # folds: long ones that hang from the shoulder points and run towards the armpits, short crumples of linen
    u = ax - .55 * d; v = d + .55 * ax; w = fb(x * .008 + 3, d * .008, f * .008, 201, 2); q = fb(u * .020 + 1.4 * w, v * .0052 + 4 * sg, f * .010, 211, 3); q2 = fb(x * .034 + w, d * .030, f * .034, 221, 3); s = 1 - abs(q) * 1.5; s2 = 1 - abs(q2) * 1.4
    o = r - 5.5 - 5.2 * max(0.0, s) ** 2 * ss(-20, 60, d) - 1.9 * max(0.0, s2) ** 2 - 1.2 * w
    # the seam where the sleeve is sewn on, and the yoke
    o += 1.5 * g1(ax - 136 - .10 * d, 2.2) * ss(170, 120, d); o += .8 * g1(d - 62 + .05 * ax, 1.6) * ss(20, 45, ax) * (1.0 if f > 0 else .4)
    # the neck hole: a soft stand-up band, open in front
    hx, hd, hf = x, d + 26 - .20 * (f + 20), f + 14; rh = math.sqrt((hx / 1.06) ** 2 + (hf / 1.12) ** 2); hole = max(rh - 57.0, d - 34 + .26 * abs(f))
    band = max(abs(rh - 60.5 - .10 * (-d) - 1.6 * w) - 1.5, abs(d + 12 - .30 * (f + 14) - 1.5 * q2) - 17.0); slit = max(abs(x - .4 - .030 * d) - (2.0 + .16 * max(0.0, 62 - d)), max(d - 92 + 2 * w, -f))
    o = max(o, -(rh - 58.0) if d < 40 else -1e3); shell = max(o, -(r - 1.5)); shell = smin(shell, band, 5.0); shell = smax(shell, -slit, 2.0)
    pk = max(abs(abs(x - .4 - .03 * d) - 13.0) - .8, max(d - 128, -d + 12)); 
    if f > 0:
        shell -= .9 * g1(pk, 1.4)                                                                 # stitching of the placket
    return max(shell, d - 330)


@njit(parallel=True)
def fill(X, Y, Z):
    G = np.empty((len(X), len(Y), len(Z)), np.float32)
    for i in prange(len(X)):
        for j in range(len(Y)):
            for k in range(len(Z)):
                G[i, j, k] = cloth(X[i], Y[j], Z[k])
    return G


def mesh(step=3.0):
    X, Y, Z = np.arange(-262, 262, step), np.arange(-215, 260, step), np.arange(-440, -92, step); P, f = shape.nets(fill(X, Y, Z), X, Y, Z); P, f = shape.biggest(P, f); W = shape.neighbours(len(P), f); w = np.asarray(W.sum(1)).ravel()[:, None]
    for _ in range(2):
        P = P + .5 * (W @ P / w - P)
    q = P - N0; d, o = q @ D, q @ F; return P, f, np.stack([P[:, 0], d, o], 1)


@njit(parallel=True)
def skin(P):
    """distance to the bare body (joins the neck)"""
    o = np.empty(len(P))
    for i in prange(len(P)):
        o[i] = body(P[i, 0], P[i, 1], P[i, 2])[0]
    return o
