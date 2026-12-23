"""Our way through the worlds. Only numpy. along() = pose on a world's path, x right, y ahead, z up."""
import math
import numpy as np


def turn(yaw, pitch, roll=0):
    a, b, c = map(math.radians, (yaw, pitch, roll)); Z = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]); X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]); Y = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]]); return Z @ X @ Y


_lines = {}


def line(path, exit):
    """Smooth line: starts towards +y, ends in the exit direction. Returns s (0..1 by length), points, directions, length."""
    k = (tuple(map(tuple, path)), tuple(exit))
    if k not in _lines:
        p = np.asarray(path, float); d1 = turn(*exit) @ np.array([0, 1, 0]); L = np.linalg.norm(np.diff(p, axis=0), axis=1); m = np.zeros_like(p); m[0] = [0, 1, 0]; m[-1] = d1
        for i in range(1, len(p) - 1):
            v = (p[i + 1] - p[i]) / L[i] * L[i - 1] + (p[i] - p[i - 1]) / L[i - 1] * L[i]; m[i] = v / np.linalg.norm(v)
        P = []
        for i in range(len(L)):
            u = np.linspace(0, 1, 60, endpoint=i == len(L) - 1)[:, None]; P.append((2 * u**3 - 3 * u**2 + 1) * p[i] + (u**3 - 2 * u**2 + u) * m[i] * L[i] + (3 * u**2 - 2 * u**3) * p[i + 1] + (u**3 - u**2) * m[i + 1] * L[i])
        P = np.concatenate(P); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); D = np.gradient(P, s, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); D[0], D[-1] = m[0], m[-1]; _lines[k] = (s / s[-1], P, D, s[-1])
    return _lines[k]


def along(path, exit, k, calm=False):
    """calm: the eyes do not follow every bend of the way, they turn once, slowly, from straight ahead to the direction we leave in (worlds 1 to 3)."""
    s, P, D, L = line(path, exit); roll = exit[2] * k * k * (3 - 2 * k); at = [np.interp(k, s, P[:, i]) for i in range(3)]; d = [np.interp(k, s, D[:, i]) for i in range(3)]
    if k < 0:
        at = P[0] + D[0] * k * L
    if k > 1:
        at = P[-1] + D[-1] * (k - 1) * L
    if calm:
        u = min(1, max(0, k)); u = u * u * u * (u * (6 * u - 15) + 10); m = np.eye(4); m[:3, :3] = turn(*[u * v for v in exit]); m[:3, 3] = at; return m
    m = np.eye(4); m[:3, :3] = turn(math.degrees(math.atan2(d[0], d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), roll); m[:3, 3] = at; return m
