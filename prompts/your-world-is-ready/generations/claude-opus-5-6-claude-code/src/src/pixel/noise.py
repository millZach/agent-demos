"""Noise on the card (torch). Points are N x 3 or H x W x 3 float32, results have the shape without the last axis."""
import torch

_G = None


def _grad(dev):
    global _G
    if _G is None or _G.device != dev:
        g = torch.tensor([[1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0], [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1],
                          [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1], [1, 1, 0], [-1, 1, 0], [0, -1, 1], [0, -1, -1]], dtype=torch.float32, device=dev)
        _G = g
    return _G


def _hash(x, y, z, seed):
    h = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 1640531527 & 0x7fffffff)
    h = (h ^ ((h >> 13) & 0x7ffff)) * 1274126177
    h = (h ^ ((h >> 16) & 0xffff)) * 1103515245
    return h ^ ((h >> 15) & 0x1ffff)


def perlin(p, seed=0):
    """about -1..1, spread .27"""
    G = _grad(p.device)
    i = torch.floor(p)
    f = p - i
    i = i.to(torch.int32)
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for dx in (0, 1):
        wx = u[..., 0] if dx else 1 - u[..., 0]
        for dy in (0, 1):
            wy = wx * (u[..., 1] if dy else 1 - u[..., 1])
            for dz in (0, 1):
                w = wy * (u[..., 2] if dz else 1 - u[..., 2])
                g = G[(_hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed) & 15).long()]
                out = out + w * (g[..., 0] * (f[..., 0] - dx) + g[..., 1] * (f[..., 1] - dy) + g[..., 2] * (f[..., 2] - dz))
    return out


def fbm(p, freq, octaves, H=.4, seed=0, kind="plain", finest=None, lac=2.03):
    """sum of octaves, spread about 1. finest = highest frequency that may still be drawn (softly faded out above half of it).
    kind: plain, billow (round tops, sharp valleys), ridge (sharp crests)"""
    out, a, s = 0, 1.0, 0.0
    f = freq
    for k in range(octaves):
        fade = 1.0
        if finest is not None:
            fade = float(min(1, max(0, 2 - 2 * f / finest)))
            if fade == 0:
                break
        n = perlin(p * f + 17.13 * k + 3.7 * seed, seed * 31 + k)
        if kind == "billow":
            n = 1.7 * n.abs() - .37
        elif kind == "ridge":
            n = .37 - 1.7 * n.abs()
        out = out + n * a * fade
        s += a * a
        a *= lac ** -H
        f *= lac
    if s == 0:
        return torch.zeros(p.shape[:-1], device=p.device)
    return out / (.27 * s ** .5)


def worley(p, seed=0):
    """distance to the nearest and second nearest of scattered points, and a random number of the nearest"""
    i = torch.floor(p)
    f = p - i
    i = i.to(torch.int32)
    d1 = torch.full(p.shape[:-1], 9.0, device=p.device)
    d2 = d1.clone()
    r = torch.zeros_like(d1)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                h = _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
                ox = (h & 1023).float() / 1023
                oy = ((h >> 10) & 1023).float() / 1023
                oz = ((h >> 20) & 1023).float() / 1023
                d = (dx + ox - f[..., 0]) ** 2 + (dy + oy - f[..., 1]) ** 2 + (dz + oz - f[..., 2]) ** 2
                m = d < d1
                d2 = torch.where(m, d1, torch.minimum(d2, d))
                r = torch.where(m, (ox * 7.31 + oy * 3.17) % 1, r)
                d1 = torch.where(m, d, d1)
    return d1.sqrt(), d2.sqrt(), r
