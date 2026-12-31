"""Small crumpled spots that the silk has carried along since the first still: a few cells turned over one another, 20 m high. From near by they look like a lump or a little figure that travels with the cloth. They are cut out of the net and filled in again as smoothly as the cloth around them runs.   iron(X) with the net of 1025 x 1025 points"""
from functools import lru_cache
import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu

KNOTS = [(389, 909, 5), (357, 673, 13, 1.), (363, 600, 6, .5)]          # row, column, radius in cells, how tightly the filled place is pulled. The second is a bag of 177 cells that stands 90 m out of the cloth: the flap on the ridge at 4.8 to 8 s, the folded corner at the lake at 12.5 to 13.2 s, the flag at 17.6 s (tools/knots.py found them, tools/ironcheck.py shows before and after)


@lru_cache(None)
def _fill(r, tight=0.):
    """The smoothest surface through what is around a round hole (no bending more than needed). tight: how much it also pulls itself flat like a stretched cloth, instead of standing up in a dome where the cloth around the hole rises towards it."""
    n = 2 * r + 5; y, x = np.mgrid[:n, :n] - (r + 2); inn = np.hypot(x, y) <= r + .3; no = -np.ones((n, n), int); no[inn] = np.arange(inn.sum()); a, b = [], []
    S = {(0, 0): 20 + 4 * tight, **{q: -8 - tight for q in ((0, 1), (1, 0), (0, -1), (-1, 0))}, **{q: 2 for q in ((1, 1), (1, -1), (-1, 1), (-1, -1))}, **{q: 1 for q in ((0, 2), (2, 0), (0, -2), (-2, 0))}}
    for j, i in np.argwhere(inn):
        for (dj, di), w in S.items(): (a if inn[j + dj, i + di] else b).append((no[j, i], no[j + dj, i + di] if inn[j + dj, i + di] else (j + dj) * n + i + di, w))
    m = int(inn.sum()); A = csc_matrix((*[[q[2] for q in a]], ([q[0] for q in a], [q[1] for q in a])), (m, m)); B = csc_matrix(([q[2] for q in b], ([q[0] for q in b], [q[1] for q in b])), (m, n * n)); return n, inn, splu(A), B


def iron(X, knots=KNOTS):
    X = X.copy()
    for j, i, r, *tight in knots:
        n, inn, lu, B = _fill(r, *tight); s = slice(j - r - 2, j + r + 3), slice(i - r - 2, i + r + 3); P = X[s].astype(np.float64).copy(); P[inn] = np.stack([lu.solve(-(B @ P[..., k].ravel())) for k in range(3)], -1); X[s] = P.astype(X.dtype)
    return X


if __name__ == '__main__':
    import sys; from layout import DATA; from scipy.ndimage import gaussian_filter
    np.set_printoptions(linewidth=200); c = lambda X: np.linalg.norm(X - np.stack([gaussian_filter(X[..., k], 3., mode='nearest') for k in range(3)], -1), axis=-1)
    for p in sys.argv[1:]: X = np.load(f'{DATA}/pull/{p}').astype(np.float64); Y = iron(X); a, b = (c(q)[380:399, 900:919] for q in (X, Y)); print(p, 'before'); print(a.round(0).astype(int)); print('after: highest', b.max().round(1), 'moved by up to', np.linalg.norm(Y - X, axis=-1).max().round(1), 'm; cells there', np.linalg.norm(np.diff(Y[380:399, 900:919], axis=1), axis=-1).mean().round(1), 'm')
