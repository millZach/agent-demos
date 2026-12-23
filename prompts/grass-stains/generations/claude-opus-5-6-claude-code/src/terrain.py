"""Grass Stains: the hill. Metres, Z up. +Y is DOWNHILL (towards the valley and the sun), +X is the robot's right when it faces downhill.
The brow is at y = 0. height(x, y) is the bare soil. Grass stands on it. Pure numpy, the same everywhere: never add your own bumps to it."""
import numpy as np

HOLLOW = (0.55, 60.0, 0.62, 0.24)          # x, y, radius, depth: the hole that trips the robot
_rng = np.random.default_rng(7)
_n = 46
_W = np.concatenate([_rng.uniform(5, 14, 12), _rng.uniform(1.6, 5, 14), _rng.uniform(0.5, 1.6, 20)])   # wavelengths
_A = np.where(_W > 5, 0.0060 * _W, np.where(_W > 1.6, 0.0065 * _W, 0.0075 * _W))
_TH = _rng.uniform(0, 2 * np.pi, _n); _PH = _rng.uniform(0, 2 * np.pi, _n)
_KX, _KY = 2 * np.pi / _W * np.cos(_TH), 2 * np.pi / _W * np.sin(_TH)
# molehills: x, y, radius, height
MOLES = np.column_stack([_rng.uniform(-26, 26, 70), _rng.uniform(4, 88, 70), _rng.uniform(0.14, 0.27, 70), _rng.uniform(0.07, 0.17, 70)])
MOLES = MOLES[(np.abs(MOLES[:, 0]) > 1.5) | (MOLES[:, 1] > 72)]

_y = np.arange(-60, 400, 0.02)
def _angle(y):                                   # slope in degrees along the fall line
    a = np.interp(y, [-60, -6, -0.6, 0.5, 2.2, 76, 90, 130, 400], [1.5, 2.0, 5.0, 14.0, 25.0, 25.0, 9.0, 4.0, 2.0])
    k = np.ones(41) / 41
    return np.convolve(np.pad(a, 20, mode="edge"), k, "valid")
_z = -np.cumsum(np.tan(np.radians(_angle(_y)))) * 0.02
_z -= np.interp(0.0, _y, _z)

def height(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    z = np.interp(y, _y, _z)
    b = np.zeros_like(z)
    for i in range(_n):
        b = b + _A[i] * np.sin(_KX[i] * x + _KY[i] * y + _PH[i])
    fade = np.clip((130 - y) / 40, 0, 1)
    z = z + b * 0.42 * fade
    for mx, my, mr, mh in MOLES:
        d2 = ((x - mx) ** 2 + (y - my) ** 2) / mr ** 2
        z = z + mh * np.exp(-d2 * 1.1) * (d2 < 9)
    hx, hy, hr, hd = HOLLOW
    d2 = ((x - hx) ** 2 + ((y - hy) / 0.8) ** 2) / hr ** 2
    return z - hd * np.exp(-d2 * d2)

def normal(x, y, e=0.03):
    dx = (height(np.add(x, e), y) - height(np.subtract(x, e), y)) / (2 * e)
    dy = (height(x, np.add(y, e)) - height(x, np.subtract(y, e))) / (2 * e)
    n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)

if __name__ == "__main__":
    for y in (-3, -1, 0, 1, 2, 5, 20, 60, 80, 100): print(y, round(float(height(0, y)), 3))
