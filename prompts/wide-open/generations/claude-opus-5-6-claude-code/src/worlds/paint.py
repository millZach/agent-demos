"""Paints the petal's veins (py/bin/python worlds/paint.py). u across = x, v along the petal = y from the bottom. R = veins, G = fine net, B = soft blotches."""
import math, numpy as np, cv2, os
S = 2048; r = np.random.default_rng(4); big = np.zeros((S, S), np.float32); fine = np.zeros((S, S), np.float32)


def draw(img, u, v, w0, w1, val=1.0):
    p = np.stack([(u * .5 + .5) * S, (1 - v) * S], 1)
    for i in range(len(p) - 1):
        k = i / len(p); cv2.line(img, tuple(int(x * 16) for x in p[i]), tuple(int(x * 16) for x in p[i + 1]), val, max(1, int(round(w0 + (w1 - w0) * k))), cv2.LINE_AA, 4)


# Veins as in a real petal: a few enter at the foot, run side by side, fork again and again and never cross; thin rungs join neighbours.
ends = []


def vein(a, b, v0, c0, depth):
    """The vein that feeds the strip a..b (across the petal) from height v0; it comes from c0."""
    c = (a + b) / 2 + r.normal(0, .06) * (b - a); stop = 1.0 if depth == 4 else min(1.0, v0 + (.10, .20, .20, .18)[depth] * r.uniform(.6, 1.45) + (.05 if depth == 0 else 0)); n = 40; v = np.linspace(v0, stop, n); s = np.clip((v - v0) / .16, 0, 1); s = s * s * (3 - 2 * s)
    u = c0 + (c - c0) * s + (b - a) * .10 * np.sin(v * r.uniform(9, 17) + r.uniform(0, 6)) * s; w = (8, 6, 4.4, 3.0, 2.0)[depth]; draw(big if depth < 3 else fine, u, v, w, w * .75, 1.0 if depth < 3 else .85); ends.append((u, v))
    if stop < 1:
        m = a + (b - a) * r.uniform(.40, .60); vein(a, m, stop, u[-1], depth + 1); vein(m, b, stop, u[-1], depth + 1)


for k in range(7):
    a = -1 + 2 * k / 7; vein(a, a + 2 / 7, 0.0, a + 1 / 7, 0)
# the fine net: walls between evenly scattered cells, longer than wide, smaller towards the edge of the petal
g = 92; gy = 60; q = np.stack(np.meshgrid(np.arange(-2, g + 2), np.arange(-2, gy + 2), indexing="ij"), -1).reshape(-1, 2).astype(float); q[:, 0] += .5 * (q[:, 1] % 2); q += r.uniform(-.36, .36, q.shape); q = q / [g, gy]
from scipy.spatial import cKDTree
yy, xx = np.mgrid[0:1024, 0:1024] / 1024.0; A = np.array([1.0, gy / g * 1.0]); wx = xx + .006 * np.sin(yy * 60 + 5 * np.sin(xx * 23)); d, ix = cKDTree(q * A).query(np.stack([wx.ravel(), yy.ravel()], 1) * A, k=2)
a1, a2 = q[ix[:, 0]] * A, q[ix[:, 1]] * A; wall = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(a2 - a1, axis=1) + 1e-9); net = np.exp(-(wall / .00115) ** 2).reshape(1024, 1024).astype(np.float32)
net = cv2.resize(net, (S, S), interpolation=cv2.INTER_CUBIC); fine = np.clip(np.maximum(fine, .75 * net), 0, 1)
blot = sum(cv2.resize(r.uniform(0, 1, (4 * 2 ** k, 4 * 2 ** k)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC) / 1.7 ** k for k in range(6)); blot = (blot - blot.min()) / np.ptp(blot)
out = np.stack([blot, np.clip(cv2.GaussianBlur(fine, (0, 0), 1.2), 0, 1), np.clip(cv2.GaussianBlur(big, (0, 0), 1.4), 0, 1)], 2)
os.makedirs("tex/worlds", exist_ok=True); cv2.imwrite("tex/worlds/petal.png", (out * 255).astype(np.uint8)); print("ok")
