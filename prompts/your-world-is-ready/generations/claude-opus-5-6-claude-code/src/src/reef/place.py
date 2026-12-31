"""Where things are in the reef (world metres), pure numpy."""
import math

import numpy as np

from common import film

SEEN_FROM = "reef"                                  # the camera that draws; the one at the side only for checks
W = film.LAPTOP["reef"]
C = np.array(W["C"], float)
Nn = film._dir(W["turn"], W["tilt"])                 # out of the screen
U = np.cross([0, 0, 1], Nn); U /= np.linalg.norm(U)  # right on the screen
V = np.cross(Nn, U)                                  # up on the screen
NH = np.array([Nn[0], Nn[1], 0]); NH /= np.linalg.norm(NH)      # level, from the shell to the animal
Z = np.array([0, 0, 1.0])
DOWN = .165
HINGE = C - V * DOWN - Nn * .0
OPEN = np.degrees(np.arccos(V @ NH))                 # the lid turns by this much
DESK = -.47
SAND = -1.10
GLASS = -2.6
SUN = np.array([-.30, .36, .885]); SUN /= np.linalg.norm(SUN)   # towards the sun (under water)


def shell(x, m, h=0.0):
    """x to the right, m from the hinge towards the animal, h up"""
    x, m, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(m, float), np.asarray(h, float))
    return HINGE + x[..., None] * U + m[..., None] * NH + h[..., None] * Z


def to_shell(P):
    q = np.asarray(P) - HINGE
    return np.stack([q @ U, q @ NH, q @ Z], -1)


def screen(u, v, n=0.0):
    return C + U * u + V * v + Nn * n


PUSHED = 16.74                                      # when the two arms begin to pull at the lid


def lid_angle(t):
    """degrees, 0 open, OPEN shut. It is pulled down by two arms, gets going in the first third and then falls evenly (the water holds it) until it claps"""
    x, u = float(np.clip((t - PUSHED) / (17.25 - PUSHED), 0, 1)), .36
    y = min(x / u, 1)
    f = (u * (y**3 - y**4 / 2) + max(x - u, 0)) / (1 - u / 2)
    a = max(t - 17.25, 0)
    bounce = 1.6 * math.exp(-a / .05) * abs(math.sin(a * 38))
    return (OPEN - .4) * f - bounce
