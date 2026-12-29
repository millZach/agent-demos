"""Natural cubic spline, numpy only."""
import numpy as np


class Curve:
    """Natural cubic spline through keys; value, speed and acceleration. Ends may have a given speed."""
    def __init__(s, t, y, v0=None, v1=None):
        s.t, s.y = np.asarray(t, float), np.asarray(y, float).reshape(len(t), -1)
        n, h = len(t), np.diff(s.t)
        A, B = np.eye(n), np.zeros_like(s.y)
        for i in range(1, n - 1):
            A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
            B[i] = 6 * ((s.y[i + 1] - s.y[i]) / h[i] - (s.y[i] - s.y[i - 1]) / h[i - 1])
        if v0 is not None:
            A[0, :2] = 2 * h[0], h[0]; B[0] = 6 * ((s.y[1] - s.y[0]) / h[0] - v0)
        if v1 is not None:
            A[-1, -2:] = h[-1], 2 * h[-1]; B[-1] = 6 * (v1 - (s.y[-1] - s.y[-2]) / h[-1])
        s.m, s.h = np.linalg.solve(A, B), h

    def __call__(s, x, d=0):
        x = np.clip(np.asarray(x, float), s.t[0], s.t[-1])
        i = np.clip(np.searchsorted(s.t, x, 'right') - 1, 0, len(s.h) - 1)
        h = s.h[i]; a, b = (s.t[i + 1] - x) / h, (x - s.t[i]) / h
        k = lambda q: np.asarray(q)[..., None]
        if d == 0:
            return k(a) * s.y[i] + k(b) * s.y[i + 1] + (k(a ** 3 - a) * s.m[i] + k(b ** 3 - b) * s.m[i + 1]) * k(h * h) / 6
        if d == 1:
            return (s.y[i + 1] - s.y[i]) / k(h) + (-k(3 * a * a - 1) * s.m[i] + k(3 * b * b - 1) * s.m[i + 1]) * k(h) / 6
        return k(a) * s.m[i] + k(b) * s.m[i + 1]
