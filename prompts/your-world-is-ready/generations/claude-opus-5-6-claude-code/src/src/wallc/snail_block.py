"""squared stones, numpy only"""
import numpy as np

from wallc.bl import vnoise


def block(size, seed, n=9, power=6, rough=.05):
    """squared stone: a cube blown up to a round box, uneven"""
    g = np.linspace(-1, 1, n)
    A, B = np.meshgrid(g, g, indexing="ij")
    VV, FF, b = [], [], 0
    I, K = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")
    q = np.stack([I * n + K, (I + 1) * n + K, (I + 1) * n + K + 1, I * n + K + 1], -1).reshape(-1, 4)
    for ax in range(3):
        for sg in (-1, 1):
            P = np.zeros((n, n, 3))
            P[..., ax], P[..., (ax + 1) % 3], P[..., (ax + 2) % 3] = sg, A, B
            VV.append(P.reshape(-1, 3))
            FF.append((q if sg > 0 else q[:, ::-1]) + b)
            b += n * n
    P = np.concatenate(VV)
    P = P / (np.abs(P) ** power).sum(1, keepdims=True) ** (1 / power)
    P = P * (1 + rough * vnoise(P, 1.5, seed, 2)[:, None] - rough * 1.6 * np.maximum(vnoise(P, 4.5, seed + 9, 3) - .25, 0)[:, None])
    return P * np.asarray(size) / 2, np.concatenate(FF)


