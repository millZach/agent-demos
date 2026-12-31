"""spark_limits.txt (measured in the scene with sparkfit.py) -> spark_way.npy, the smooth way of the moth's point of light through the kitchen.
Plain python3 with numpy and scipy:  python3 lampfit.py spark_limits.txt spark_way.npy
As near to the limit as it goes and as smooth as it must be: |limit - way|^2 + 16 |change of speed|^2, never beyond the limit."""
import sys

import numpy as np
from scipy.optimize import lsq_linear

L = np.loadtxt(sys.argv[1])
T, D, last = L[:-1, 0], L[:-1, 1].copy(), L[-1, 1]
near = L[:-1, 2] - .075                                  # seven and a half centimetres in front of the woman
D = np.where(near < D - .004, near, D)                   # nan compares as False: nothing measured, nothing changed
E = np.r_[[D[0]] * 12, D, [last] * 12]
n = len(E)
Q = np.diff(np.eye(n), 2, axis=0) * 4
r = lsq_linear(np.vstack([np.eye(n), -Q]), np.r_[np.zeros(n), -Q @ E], bounds=(0, np.inf), tol=1e-12)
S = (E - r.x)[12:-12]
np.save(sys.argv[2], np.array([np.r_[0, T, 60], np.r_[S[0], S, last]]))
