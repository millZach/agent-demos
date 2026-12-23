"""Where everything outside stands, version 3. Metres, Z up; the front door is still at y = 0, the gate at
shots.GATE_Y and the paving at GROUND, so the walk from the gate to the day room is unchanged.

The rock is 130 m long and stands 26 m out of the sea. The road comes in from the south, 31 m above the
forecourt, and stops in mid-air at ROAD_END.
"""
import math

import numpy as np

from . import geo

SEA = -26.0
GROUND = -0.025
CENTRE = np.array((0.0, 15.0))
FORECOURT = dict(x=17.0, y0=-24.0)          # paved, half width and front edge
LIGHTHOUSE = (-96.0, -8.0)
ROAD_Z, ROAD_END = 31.0, -58.0
WIND = math.radians(62.0)                   # the way the seas run: from the south-west, onto the front of the rock
WINDV = np.array((math.cos(WIND), math.sin(WIND)))


def _wrap(a):
    return np.angle(np.exp(1j * a))


def outline(theta):
    """Distance from CENTRE to the cliff head at angle theta."""
    theta = np.asarray(theta, float)
    c, s = np.cos(theta), np.sin(theta)
    a, b, n = 66.0, np.where(s < 0, 43.0, 45.0), 2.7
    r = (np.abs(c / a) ** n + np.abs(s / b) ** n) ** (-1.0 / n)
    p = np.stack([c * 9.0, s * 9.0], axis=-1)
    rough = (geo.fbm(p, 0.55, 3, 61, 0.55) - 0.5) * 22.0
    front = np.exp(-(_wrap(theta + math.pi / 2) / 0.40) ** 2)
    west = np.exp(-(_wrap(theta - math.radians(196)) / 0.16) ** 2)          # a spur toward the lighthouse
    return r + rough * (1.0 - 0.82 * front) + 8.0 * west


def polar(x, y):
    dx, dy = np.asarray(x) - CENTRE[0], np.asarray(y) - CENTRE[1]
    return np.hypot(dx, dy), np.arctan2(dy, dx)


_TH = np.linspace(-math.pi, math.pi, 7201)
_RO = outline(_TH)


def edge(theta):
    """outline(), from a table: cheap for millions of points."""
    return np.interp(_wrap(theta), _TH, _RO)


def shore(x, y):
    """Metres outside the cliff head, measured along the ray from CENTRE (negative on the rock)."""
    r, th = polar(x, y)
    return r - edge(th)
