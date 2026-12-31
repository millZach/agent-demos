"""Treetops under the moving silk: they lean the way it is pulled as long as it slides over them, and when it has gone they spring back and swing out, big trees slower than small ones."""
import numpy as np
from noise import gnoise

P_ = (.150, .989)          # the way the silk is pulled (PULL in silk.py)


def sway(over, T, fps, sub=4):
    """over: pictures x trees, how high the silk hangs above the foot of each tree (large: no silk); T: trees as in trees.npz (x, y, z, height, width, turn, kind, lean x, lean y). Returns the lean to add, pictures x trees x 2, in the tree's own axes."""
    n, m = over.shape; h = T[:, 3]; r = np.random.default_rng(77); most = np.radians(7. + 6. * r.random(m)) * np.clip(14. / np.maximum(h, 5.), .7, 1.25); w = 2 * np.pi * np.clip(1.25 * np.sqrt(12. / np.maximum(h, 4.)), .8, 1.9); z = .13 + .06 * r.random(m); ph = 100 * r.random(m).astype(np.float32); dt = 1. / fps / sub
    gap = over - h[None]; touch = np.clip((8.5 - gap) / 4., 0, 1); touch = touch * touch * (3 - 2 * touch); a, v = touch[0] * most, np.zeros(m); s = np.zeros((n, m), np.float32)
    for k in range(n):
        shake = 1 + .45 * gnoise(np.full(m, k / fps * 2.6, np.float32) + ph, ph * 3, 78)          # the cloth does not slide evenly
        for _ in range(sub if k else 0): v = v + dt * (w * w * (touch[k] * most * shake - a) - 2 * z * w * v * (1 + 2.5 * touch[k])); a = a + dt * v
        s[k] = a
    wx, wy = -P_[1] * s, P_[0] * s; c, q = np.cos(T[:, 5]), np.sin(T[:, 5]); return np.stack([c * wx + q * wy, -q * wx + c * wy], -1).astype(np.float32)          # leaning towards the pull, seen from the turned tree
