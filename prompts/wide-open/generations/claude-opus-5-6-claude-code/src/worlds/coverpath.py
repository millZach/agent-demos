"""Where the edge of the first closed petal stands in the picture, numbers only (laptop): python worlds/coverpath.py"""
import math, os, sys, types
from unittest.mock import MagicMock
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/src", H + "/worlds"]
for k in ("bpy", "mathutils", "bmesh"):
    sys.modules.setdefault(k, MagicMock())
import numpy as np, clock, flower
from clock import smooth, smoother

SC = 2.7; Q0 = flower.sheet(np.array([0.0]), np.array([.60]), 3.0, 77, True)[0] * SC
U, V = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 61)); S_ = [flower.sheet(U.ravel(), V.ravel(), a, 77, True) for a in flower.STAGES]


def shape(a):
    a = min(max(a, flower.STAGES[0]), flower.STAGES[-1]); w = [np.interp(a, flower.STAGES, np.eye(len(flower.STAGES))[s]) for s in range(len(flower.STAGES))]; return sum(x * s for x, s in zip(w, S_))


def points(a, k):
    """petal in scene axes (x right, y ahead, z up) for shape age a and tilt k"""
    p = shape(a) * SC; r = -.75 * k; c, s = math.cos(r), math.sin(r); z = -math.pi / 2; p = np.stack([math.cos(z) * p[:, 0] - math.sin(z) * p[:, 1], math.sin(z) * p[:, 0] + math.cos(z) * p[:, 1], p[:, 2]], 1) if False else p
    X = np.stack([p[:, 0], c * p[:, 1] - s * p[:, 2], s * p[:, 1] + c * p[:, 2]], 1); X = np.stack([math.cos(z) * X[:, 0] - math.sin(z) * X[:, 1], math.sin(z) * X[:, 0] + math.cos(z) * X[:, 1], X[:, 2]], 1)      # Euler XYZ: x first, then z
    X = X + [0, Q0[0] - 1.3 * k, 1.16 - Q0[2] - .3 * k]; return np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1)


def screen(P, d, hf=74):
    y = P[:, 1] + d; f = 1 / math.tan(math.radians(hf / 2)); return P[:, 0] / y * f, P[:, 2] / y * f, y      # x -1..1, z -.5625..5625


if __name__ == "__main__":
    for t in (42.0, 42.033, 42.067, 42.1, 42.133, 42.167, 42.2, 42.25, 42.3, 42.4):
        a = 3.0 + 1.8 * smoother(42.03, 42.50, t); k = smoother(42.02, 42.46, t); d = 1.62 + .95 * smoother(42, 42.75, t); x, z, y = screen(points(a, k), d); m = (np.abs(x) < .15) & (y > .02); print(f"{t:.3f} f{t * 60:.0f} a {a:.2f} k {k:.2f} top edge near middle {z[m].max() / .5625 if m.any() else float('nan'):.2f} lowest {z[m].min() / .5625 if m.any() else 0:.2f} nearest {y.min():.2f} (1 = top of the picture)")
