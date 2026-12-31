"""Shared time and space for the pearl, usable in Blender and the portrait renderer."""

from math import tau as TAU

import numpy as np

BEAT = 15.0 / 32


def V(*x):
    return np.asarray(x, dtype="f")


def ease(a, b, v):
    u = np.clip((v - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def blend(x, y, v):
    return x + (y - x) * np.asarray(v)[..., None]


def path_at(seconds, nails):
    """Register the top of each lobe against the actual moving index tip."""
    b = seconds / BEAT
    arc = TAU * (b - 1 - 4 * ease(16.1, 20.8, b)) / 8
    x = np.sin(arc)
    y = np.sin(2 * arc)
    # The slight change in curvature opens the space around the eyes.
    x = x * (1 + 0.26 * (1 - x * x))
    y = y * (0.67 + 0.33 * y * y)
    z = 575 - 66 * np.cos(arc)
    center = 466 + 9 * np.sin(2 * arc - 0.5)
    q = np.column_stack((center - 276 * x, 563 - 261 * y, z))
    # Hit the correct illuminated nail on each catch. Keep continuous velocity.
    for j, beat in enumerate([2, 6, 10, 14, 22, 26, 30]):
        hand = (j % 2) if beat < 17 else (j - 4) % 2
        nail = nails[:, hand, 1] + V(0, 0, 13)
        # A compact, continuous correction, with no jerk when the tip releases.
        u = np.clip(1.0 - ((b - beat) / 0.78) ** 2, 0, 1) ** 3
        q = blend(q, nail, u)
    home = nails[:, 0, 1] + V(0, 0, 13)
    q = blend(q, home, np.maximum(ease(2.0, 0.61, b), ease(30.0, 31.49, b)))
    # Draw in the loose thread before the wing reveal. The hands then carry
    # the highlights separately until the first new catch.
    focal = (nails[:, 0, 1] + nails[:, 1, 1]) * 0.5 + V(0, 4, 34)
    q = blend(q, focal, ease(14, 15.36, b) * ease(17.13, 15.52, b))
    q = blend(q, home, ease(16.25, 17.12, b) * ease(22.0, 20.62, b))
    q[-1] = q[0]
    return q


def active(b):
    return 1 - ease(15.47, 16.22, b) * ease(21.73, 20.75, b)
