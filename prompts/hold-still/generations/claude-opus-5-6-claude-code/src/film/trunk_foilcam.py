"""where things of the Park Service photograph (1280 x 960) lie as seen from our camera: fits yaw, pitch and lens with the six men's helmets and feet -> project(points) gives photo pixels. Only for placing sheets, folds and the upper edge."""
import numpy as np, os
from scipy.optimize import least_squares
HAT = {2: (627, 552), 3: (672, 554), 4: (727, 568), 5: (908, 532), 6: (994, 527)}; FEET = {1: (478, 805), 2: (613, 774), 3: (669, 765), 4: (740, 752), 5: (918, 744), 6: (1026, 757)}


def cam(npz):
    D = np.load(npz, allow_pickle=True); at = D["cam"] if "cam" in D.files else None; Q, p = [], []
    for k, x in HAT.items(): v = D[f"o{k}_folk21_{k}_hat"]; i = v[:, 2] > v[:, 2].max() - .03; Q.append(v[i].mean(0)); p.append(x)
    for k, x in FEET.items(): v = D[f"o{k}_folk21_{k}_shoes"]; Q.append([*((v.min(0) + v.max(0)) / 2)[:2], v[:, 2].min() + .03]); p.append(x)
    return np.array(Q, float), np.array(p, float)


def eye():
    import film; P, yaw, pit, lens = film.camera(37.9); return np.array(P, float), yaw, pit, lens


def frame(yaw, pit):
    a, e = np.radians(yaw), np.radians(pit); f = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); r = np.array([np.cos(a), -np.sin(a), 0]); return r, np.cross(r, f), f


def project(X, c, P):
    r, u, f = frame(c[0], c[1]); d = np.asarray(X, float) - P; z = d @ f; return np.stack([c[3] + c[2] * (d @ r) / z, 480 - c[2] * (d @ u) / z], -1), z


def fit(npz="look/trunk_c/out/crew.npz", say=True):
    P, yaw, pit, lens = eye(); Q, p = cam(npz); o = least_squares(lambda c: (project(Q, (c[0], c[1], c[2], 640.), P)[0] - p).ravel(), (yaw, pit, 1000.), loss="soft_l1", f_scale=6.); c = (*o.x, 640.)
    if say: print("our camera", P.round(2), round(yaw, 1), round(pit, 1), "lens", round(lens, 1), "| photo: yaw", round(c[0], 2), "pitch", round(c[1], 2), "f", round(c[2], 1), "px =", round(c[2] * 36 / 1280, 1), "mm"); print((project(Q, c, P)[0] - p).round(0).tolist())
    return c, P


if __name__ == "__main__": fit()
