"""Plain numpy sums, no Blender: used by the scripts that run in py/bin/python."""
import numpy as np


def noise(p, seed=0):
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); u = p - i; u = u * u * u * (u * (u * 6 - 15) + 10); out = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); out += w * ((h & 0xFFFFFF) / 0x7FFFFF - 1)
    return out


def fbm(p, seed=0, octaves=4, gain=.5, lac=2.03):
    p = np.asarray(p, float); a, out, tot = 1.0, 0, 0
    for k in range(octaves):
        out = out + a * noise(p * lac ** k + k * 17.3, seed + k); tot += a; a *= gain
    return out / tot


def ss(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)
