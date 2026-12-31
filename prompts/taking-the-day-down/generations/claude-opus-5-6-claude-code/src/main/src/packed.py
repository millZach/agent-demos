"""The refined cloth takes 50 MB a picture. It is kept in half-size numbers instead: how far every point lies from the straight lines of the net that was moved, which is on the disk anyway (base.npy says where)."""
import os
from functools import lru_cache
import numpy as np


def between(X):
    """Twice as many points each way, on straight lines between the old ones."""
    n = X.shape[0]; o = np.empty((2 * n - 1, 2 * n - 1, 3), np.float32); o[::2, ::2] = X; o[::2, 1::2] = .5 * (X[:, :-1] + X[:, 1:]); o[1::2] = .5 * (o[:-2:2] + o[2::2]); return o


@lru_cache(16)
def base(folder): return [str(p) for p in np.load(folder + '/base.npy')]


def save(path, X, src): np.save(path, (X - between(np.load(src))).astype(np.float16))


def load(path):
    path = str(path); a = np.load(path); return a if a.dtype != np.float16 else a.astype(np.float32) + between(np.load(base(os.path.dirname(path))[int(os.path.basename(path)[2:6]) - 1]))
