"""The lower jaw: how it turns, and round pieces for it. Only numpy, because scene.py needs it inside Blender, where numba and scipy are missing."""
import math
import numpy as np
TMJ = np.array([0., -64., -15.])
JAW = np.array([(0, 3, -93, 17), (22, -8, -90, 14), (-22, -8, -90, 14), (42, -36, -82, 12), (-42, -36, -82, 12), (0, -20, -88, 20), (30, -60, -70, 26), (-30, -60, -70, 26)], float)


def jawed(p, jaw, w=None):
    """moves points of the lower jaw: turned round the joint before the ear and slid forward, as a jaw does"""
    p = np.array(p, float); w = 1.0 if w is None else w[:, None]; a = math.radians(jaw); c, s = math.cos(a), math.sin(a); d = p - TMJ; q = d.copy(); q[:, 1] = c * d[:, 1] + s * d[:, 2]; q[:, 2] = -s * d[:, 1] + c * d[:, 2]; q += TMJ + np.array([0, .36, -.14]) * jaw; return p + (q - p) * w


def world(P, J): return P @ J["Rh"].T * 1e-3 + J["head"]


def jaw_(J, open_):
    """round pieces for the lower jaw (mm in the world), so that the collar stays below the chin"""
    q = JAW[:, :3].copy(); q[:6] = jawed(q[:6], open_); return np.c_[world(q, J) * 1e3, np.zeros((len(q), 3)), JAW[:, 3]]


def closing(r, jaw0, J):
    """for the net with the open mouth (r: its points in head space, mm; J: the pose it was built in): how much each point goes with the lower jaw when that closes.
    By the angle round the joint, sharp between the lips, wide in the cheeks; the throat stays with the neck, the skin between it and the chin gets longer"""
    ss = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    y, z = r[:, 1] - TMJ[1], r[:, 2] - TMJ[2]; th = np.degrees(np.arctan2(-z, y)); a = math.degrees(math.atan2(60.2 + TMJ[2], 18 - TMJ[1])) + 3; b = math.degrees(math.atan2(70. + TMJ[2], 18.4 - TMJ[1])) + jaw0 - 3; k = ss(20, 36, np.abs(r[:, 0]) + .5 * np.maximum(12 - r[:, 1], 0)); w = ss(a - 12 * k, b + 12 * k, th)
    H = np.asarray(J["Rh"]); h = lambda q: H.T @ (np.asarray(q, float) - J["head"]) * 1e3; A, B = h(J["C1"]), h(J["C7"]); A = A + (A - B) * .6; u = np.clip((r - A) @ (B - A) / ((B - A) @ (B - A)), 0, 1); dn = np.linalg.norm(r - A - u[:, None] * (B - A), axis=1); return w * ss(-62, -28, r[:, 1]) * ss(NECK[0], NECK[1], dn)


NECK = [62., 92.]


def carry(r, v, J, jaw0, key):
    """who carries each point of a head net (r: head space, mm; v: world; J: the pose it was built in): head, neck, chest. A raised shoulder lies as high as the chin: it goes with the chest all the same"""
    ss = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    u = (v - J["C7"]) @ (J["C1"] - J["C7"]) / ((J["C1"] - J["C7"]) ** 2).sum(); back = lambda q: np.where(q[:, 1] < -30, -100 + (-30 - q[:, 1]) * .60, -100.); q0 = jawed(r, -jaw0, ss(-50, -20, r[:, 1])) if key == "up" else r
    wh = np.maximum(ss(-26, 12, r[:, 2] - back(r)), ss(-26, 12, q0[:, 2] - back(q0)) * (r[:, 1] > -35)); lim = np.interp(r[:, 2], [-112, -76], [48., 69.]); wh = wh * (1 - ss(-7, 8, np.abs(r[:, 0]) - lim) * ss(-58, -72, r[:, 2])); wc = (1 - wh) * ss(.42, -.12, u); return [wh, 1 - wh - wc, wc]
