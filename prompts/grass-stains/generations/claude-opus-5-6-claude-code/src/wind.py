"""Grass Stains: one wind for grass, coat, ears, seeds and sound. It blows UP the hill (towards -Y) for the whole film.
wind(x, y, t) -> (..., 2) velocity in m/s across the ground at grass height. Pure numpy."""
import numpy as np
from timeline import T
_rng = np.random.default_rng(21)
_n = 28
_L = _rng.uniform(1.8, 16, _n); _TH = _rng.normal(np.pi / 2, 0.75, _n)
_KX, _KY = 2 * np.pi / _L * np.cos(_TH), 2 * np.pi / _L * np.sin(_TH)
_P = _rng.uniform(0, 2 * np.pi, _n); _A = _L ** 0.5; _A /= np.sqrt((_A ** 2).sum() / 2)
GUST_V = 7.5                                      # speed of the gust front, m/s towards -Y

def gust_front_y(t, t_hit=T["gust_hits"], y_hit=0.6):   # where the front is at time t
    return y_hit + GUST_V * (t_hit - t)

def _gust(x, y, t, t_hit, strength, length, y_hit=0.6):
    fy = gust_front_y(t, t_hit, y_hit) + 0.9 * np.sin(x * 0.31 + 0.6) + 0.35 * np.sin(x * 0.93 + 2.0)   # uneven front
    s = (y - fy)                                  # > 0: the front has passed (it moves to -y)
    rise = np.clip(s / 1.3 + 0.5, 0, 1); rise = rise * rise * (3 - 2 * rise)
    return strength * rise * np.exp(-np.clip(s, 0, None) / length)

def speed(x, y, t):
    x, y, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(t, float))
    turb = np.zeros_like(x)
    for i in range(_n):                           # turbulence carried up the hill by the mean wind
        turb = turb + _A[i] * np.sin(_KX[i] * x + _KY[i] * (y + 3.6 * t) + _P[i] + 0.35 * t * (i % 3))
    u = 2.3 * np.clip(1 + 0.34 * turb, 0.15, None)
    u = u + _gust(x, y, t, T["gust_hits"], 7.0, 14.0)          # the one we see at the start
    u = u + _gust(x, y, t, 24.6, 3.0, 12.0, y_hit=68.0)        # stirs the seed cloud
    u = u + _gust(x, y, t, 42.2, 4.0, 22.0, y_hit=68.0)        # carries the seeds up after the robot
    return u

def wind(x, y, t):
    u = speed(x, y, t)
    x, y, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(t, float))
    side = 0.22 * np.sin(0.23 * x + 0.17 * (y + 3.6 * t) + 1.1) + 0.12 * np.sin(0.9 * x - 0.6 * (y + 3.6 * t))
    return np.stack([u * side, -u * np.sqrt(np.clip(1 - side ** 2, 0, 1))], -1)
