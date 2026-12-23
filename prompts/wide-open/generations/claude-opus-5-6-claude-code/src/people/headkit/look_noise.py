"""Smooth noise for lists of points, the same in every run."""
import numpy as np
from numba import njit, prange
from paint import vn


@njit(parallel=True)
def _n(P, s):
    o = np.empty(len(P))
    for i in prange(len(P)):
        o[i] = vn(P[i, 0], P[i, 1], P[i, 2], s)
    return o


def noise(P, seed):
    return _n(np.asarray(P, float), int(seed))
