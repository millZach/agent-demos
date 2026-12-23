"""The way through a world as one smooth glide from one height to another: level at both ends, and the nod itself starts and ends at nothing. Only numpy."""
import numpy as np


def glide(y1, z0, z1, n=13):
    u = np.linspace(0, 1, n); return [(0.0, float(y1 * a), float(z0 + (z1 - z0) * b)) for a, b in zip(u, u ** 3 * (u * (6 * u - 15) + 10))]
