"""The tooth of rock on the very summit (rocks_horn.npz, made by horn.py) on the way up to it. Until the hem has passed, the silk lies over it as over the pole of a small tent; afterwards the tooth stands through the cloth, which hangs on it (catch.py). It was missing in the climb at first: the caught strip then hung in the air over the summit."""
import numpy as np
from layout import DATA

TOP = np.array([694.76, 4773.53, 1135.72])


def rock(coarser, how_level, c=.14):
    """Corners, triangles and how level it is, without the smallest pieces. The two functions are those of filmprep.py."""
    q = np.load(f'{DATA}/rocks_horn.npz'); V, F = q['V'].astype(np.float32), q['F'].astype(np.int32); return coarser(V, F, how_level(V, F, 6), c)


def higher(T):
    """From 17.2 to 17.7 s the tip looked 0.5 to 1.5 m out of the silk (one or two pixels): there the cloth stands higher over it. T: film second."""
    s = lambda v: (lambda t: t * t * (3 - 2 * t))(min(max(v, 0.), 1.)); return 1.7 * s((T - 16.9) / .3) * (1 - s((T - 17.8) / .5))


def tent(r):
    """How high the cloth stands r metres from the tooth."""
    s = np.sqrt(r * r + 1.44) - 1.2; return TOP[2] + .9 - 1.02 * s - 6. * (1 - np.exp(-s / 5.)) - .03 * np.maximum(s - 15., 0)**2


def over(X, soft=2.5, high=0.):
    """The net X (rows x columns x 3), lifted onto the tooth."""
    r = np.hypot(X[..., 0] - TOP[0], X[..., 1] - TOP[1]); m = np.nonzero(r < 60.); r = r[m]; z = X[..., 2][m].astype(np.float64); d = tent(r) + high - z; up = .5 * (d + np.sqrt(d * d + soft * soft)) * np.clip((60. - r) / 15., 0, 1); X = X.copy(); X[..., 2][m] = (z + up).astype(X.dtype); return X, float(up.max()) if len(r) else 0.
