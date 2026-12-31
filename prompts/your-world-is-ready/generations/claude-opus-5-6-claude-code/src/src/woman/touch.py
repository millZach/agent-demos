"""What her hands touch, as distances in metres (numpy only). The same numbers as in orders/kitchen.md"""
import numpy as np
from woman import pose
from woman.pose import S_, N_, HINGE, LIDLEN, LIDTH
LIDF = np.stack([[1, 0, 0], S_, N_], 1); LIDC = HINGE + S_ * LIDLEN / 2 - N_ * LIDTH / 2


def boxd(P, c, F, h):
    q = np.abs((P - c) @ F) - h; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)


OPEN = np.radians(108)


SHUT79 = (.62 * .5625 ** 2 * (3 - 2 * .5625) + .38 * .5625 ** 5, (.62 * 6 * .5625 * (1 - .5625) + 1.9 * .5625 ** 4) / .8, .85)          # part, speed at 7.9 s, speed at the end


def shut(t):
    """0 open, 1 shut. The same line as shut() in kitchen/laptop.py (that file needs Blender); scene.py compares the two"""
    if t >= 8.25: return 1.0
    x = np.clip((t - 7.45) / (8.25 - 7.45), 0, 1)
    if t <= 7.9: return float(.62 * x * x * (3 - 2 * x) + .38 * x ** 5)
    u = (t - 7.9) / .35; p, v, e = SHUT79; return float((2 * u ** 3 - 3 * u * u + 1) * p + (u ** 3 - 2 * u * u + u) * .35 * v + (-2 * u ** 3 + 3 * u * u) + (u ** 3 - u * u) * .35 * e)          # from 7.9 on the hand brakes the lid: it lands with .4 m/s instead of 1.1


def lidframe(k=0.):
    """directions of the lid when it is shut by the part k: along it to the upper edge, and out of the screen"""
    a = pose.LID_A - OPEN * k; return np.array([0, np.sin(a), np.cos(a)]), np.array([0, -np.cos(a), np.sin(a)])


def lidpoint(x, down, behind=0., k=0.): S, N = lidframe(k); return HINGE + S * (LIDLEN - down) - N * behind + np.array([x, 0, 0])


def lid(P, k=0.):
    S, N = lidframe(k); return boxd(P, HINGE + S * LIDLEN / 2 - N * LIDTH / 2, np.stack([[1, 0, 0], S, N], 1), np.array([.178, LIDLEN / 2, LIDTH / 2]))
def deck(P): return P[:, 2] - np.where((P[:, 1] > -.1565) & (P[:, 1] < -.0505) & (abs(P[:, 0]) < .1378), .7606, .7601)          # tops of the keys, touchpad (measured in kitchen/laptop.py)
def mug(P): r = np.hypot(P[:, 0] - pose.MUG[0], P[:, 1] - pose.MUG[1]) - .040; return np.maximum(r, np.abs(P[:, 2] - .785) - .045)
def table(P): return P[:, 2] - .740
