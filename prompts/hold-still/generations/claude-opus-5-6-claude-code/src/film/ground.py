"""Hold Still: the ground from the 2022 laser scan. Changed only by the lead.
    import ground
    ground.height(x, y)      # metres above or below the level of the tree's foot, for numbers or arrays, good to 1300 m
    ground.normal(x, y)      # upward direction of the ground"""
import numpy as np, os
_p = os.environ.get("HS_GROUND", "/root/work/holdstill/share/ground.npz"); _d = np.load(_p); Z, R = _d["near"], int(_d["R"]); Z0 = float(_d["z0"])


def grade(x, y):
    """the wagon road of 1903 in front of the photographers' side (compass 78, 5 to 18 m out) was dug level: the riders of 1913 climb only 0.3 m from left to right, today's ground 0.7 m. This takes the difference out."""
    s, q = -.2079 * x + .9781 * y, .9781 * x + .2079 * y; w = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); return -.048 * s * np.exp(-(s / 8.) ** 4) * w(4.6, 6.0, q) * (1 - w(15.5, 19.5, q))


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); r = _scan(x, y) + grade(x, y)
    return float(r) if np.ndim(r) == 0 else r


def _scan(x, y):
    u = np.clip(x + R, 0, 2 * R - 1.001); v = np.clip(y + R, 0, 2 * R - 1.001); i, j = u.astype(int), v.astype(int); s, t = u - i, v - j; s, t = s * s * (3 - 2 * s) * .35 + s * .65, t * t * (3 - 2 * t) * .35 + t * .65
    return (Z[j, i] * (1 - s) + Z[j, i + 1] * s) * (1 - t) + (Z[j + 1, i] * (1 - s) + Z[j + 1, i + 1] * s) * t


def normal(x, y, e=.8):
    a = np.stack([height(np.asarray(x) - e, y) - height(np.asarray(x) + e, y), height(x, np.asarray(y) - e) - height(x, np.asarray(y) + e), np.full(np.shape(x), 2 * e)], -1); return a / np.linalg.norm(a, axis=-1, keepdims=True)
