"""Leaves out points of the land that the film never sees. The camera's whole way comes from take/path.py; without it nothing is left out.
thin.grid(P, rows=...) gives the rows and columns of a grid of points that are worth keeping: all that ever stand in the picture, and every eighth of the others, which still throw shadows."""
import math, pathlib, sys
import numpy as np
from numba import njit, prange
R = pathlib.Path(__file__).resolve().parent.parent; _c = {}
def way():
    """Where the eye is and how it is turned, five times a second."""
    if "E" not in _c:
        for d in (R, R.parent.parent): sys.path.append(str(d / "take")) if (d / "take").is_dir() else None
        try: import path; M = np.array([np.asarray(path.matrix(t), float) for t in np.arange(0, 25.01, .2)]); _c["E"], _c["A"] = M[:, :3, 3].copy(), M[:, :3, :3].copy(); _c["E"] = np.concatenate([_c["E"], [[0, 0, 2.8]]]); a = np.radians(10.5); _c["A"] = np.concatenate([_c["A"], _c["A"][:1]])
        except Exception as e: print("no camera way, nothing left out:", repr(e)[:120]); _c["E"] = None
    return _c["E"], _c.get("A")
@njit(parallel=True, cache=True)
def _seen(P, E, A, wide):
    o = np.zeros(len(P), np.uint8)
    for q in prange(len(P)):
        for k in range(len(E)):
            x, y, z = P[q, 0] - E[k, 0], P[q, 1] - E[k, 1], P[q, 2] - E[k, 2]; f = -(x * A[k, 0, 2] + y * A[k, 1, 2] + z * A[k, 2, 2])
            if f > .05 and abs(x * A[k, 0, 0] + y * A[k, 1, 0] + z * A[k, 2, 0]) < (1.0 + wide) * f and abs(x * A[k, 0, 1] + y * A[k, 1, 1] + z * A[k, 2, 1]) < (.5625 + wide) * f: o[q] = 1; break
    return o
def seen(P, wide=.07):
    """Does a point ever stand in the picture (with a margin)? What hides it does not count."""
    E, A = way(); return np.ones(P.shape[:-1], bool) if E is None else _seen(P.reshape(-1, 3).astype(float), E, A, wide).reshape(P.shape[:-1]).astype(bool)
@njit(parallel=True, cache=True)
def _sharp(P, E, A, wide):
    o = np.zeros(len(P), np.float32)
    for q in prange(len(P)):
        for k in range(len(E)):
            x, y, z = P[q, 0] - E[k, 0], P[q, 1] - E[k, 1], P[q, 2] - E[k, 2]; f = -(x * A[k, 0, 2] + y * A[k, 1, 2] + z * A[k, 2, 2])
            if f > .05 and abs(x * A[k, 0, 0] + y * A[k, 1, 0] + z * A[k, 2, 0]) < (1.0 + wide) * f and abs(x * A[k, 0, 1] + y * A[k, 1, 1] + z * A[k, 2, 1]) < (.5625 + wide) * f: o[q] = max(o[q], 960 / math.sqrt(x * x + y * y + z * z))
    return o
def sharp(P, wide=.10):
    """The most picture pixels a metre ever gets at each point, 0 where the film never looks."""
    E, A = way(); Q = P.reshape(-1, 3).astype(float); return (960 / np.linalg.norm(Q - (0, 0, 2.8), axis=1) if E is None else _sharp(Q, E, A, wide)).reshape(P.shape[:-1]).astype("f4")
def facing(q, n, slack=.35):
    """Does a wall at the points q (x, y), looking out along n, ever turn its face to the eye?"""
    E, _ = way()
    if E is None: return np.ones(len(q), bool)
    o = np.zeros(len(q), bool)
    for e in E[::8]: d = e[:2] - q; o |= (d * n).sum(1) > -slack * np.hypot(*d.T)
    return o
def pick(k, few=8, grow=6):
    from scipy.ndimage import binary_dilation
    k = binary_dilation(k, iterations=grow); i = np.arange(len(k)); return np.flatnonzero(k | (i % few == 0) | (i == len(k) - 1))
def grid(P, few=8):
    v = seen(P); return pick(v.any(1), few), pick(v.any(0), few)
