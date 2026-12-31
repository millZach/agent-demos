"""How far the lake has crept up into the cloth from its hem: a soft, uneven line, farther where the hem drags.
SHOT=lake python soak.py      reads the finished cloth, writes data/build_lake/silk_soak.npy"""
import numpy as np
from layout import *
from noise import gnoise
from cover import lake_dist, ramp
from silks import HEAVY


def soak(Y, back, along):
    """Y: points of the cloth. back: metres from the hem. along: metres along it."""
    n = lambda w, l, sd: gnoise((along / w).astype(np.float32), (back / l).astype(np.float32), sd); r = np.min([np.hypot(Y[..., 0] - p[0], Y[..., 1] - p[1]) for p in HEAVY[:-1]], 0); corner = ramp(np.hypot(Y[..., 0] - HEAVY[-1][0], Y[..., 1] - HEAVY[-1][1]), 4, 70)
    W = (12. + 5. * n(17., 90, 981) + 2.2 * n(6.5, 60, 982) + .5 * n(2.4, 30, 983) + 8 * np.exp(-(r / 22)**2)) * (.35 + .65 * corner)
    return (ramp(-lake_dist(Y[..., 0], Y[..., 1]), -.5, 2) * (.66 * (1 - ramp(back / W, .35, 1.05)) + .34 * (1 - ramp(back / W, .7, 4.6)))).astype(np.float32)


if __name__ == '__main__':
    Q = np.load(f'{DATA}/silk{TAG}.npz'); X = Q['X']; al = np.broadcast_to(Q['along'][None] if Q['along'].ndim == 1 else Q['along'], X.shape[:2]).astype(np.float32); s = soak(X, Q['back'].astype(np.float32), al); np.save(f'{DATA}/build{TAG}/silk_soak.npy', s.ravel()); print('soaked cloth', s.shape, round(float(s.mean()), 4))
