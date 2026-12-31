"""Free CMU recordings -> our own clips.  ./W -p -m 3 -t 2 src/people/mocap.py
Axes here: +Z up, a person looks along +Y, left is -X.  Every joint keeps its global rotation against the rest pose of the recording.
cache/people/clips/<name>.npz : R (F,J,3,3), root (F,3) in metres for a leg of 1 m, off (rest directions), fps 60, loop, v (m/s for a leg of 1 m)
"""
import glob
import os
import re
import sys

import numpy as np

ROOT = "/root/worlds"
OUT = ROOT + "/cache/people/clips"
JN = ["Hips", "LowerBack", "Spine", "Spine1", "Neck", "Neck1", "Head",
      "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand",
      "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase"]
J = {n: i for i, n in enumerate(JN)}
PARENT = [-1, 0, 1, 2, 3, 4, 5, 3, 7, 8, 9, 3, 11, 12, 13, 0, 15, 16, 17, 0, 19, 20, 21]
B = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)          # BVH (x left, y up, z ahead) -> ours


def path(name):
    for p in (f"{ROOT}/dl/people/bvh/{name}.bvh", f"{ROOT}/src/older/mocap/{name}.bvh"):
        if os.path.exists(p):
            return p


def read(name):
    s = open(path(name)).read()
    head, mot = s.split("MOTION")
    names, par, off, stack, end = [], [], [], [], False
    ends = {}
    for l in head.splitlines():
        w = l.split()
        if not w:
            continue
        if w[0] in ("ROOT", "JOINT"):
            names.append(w[1]); par.append(stack[-1] if stack else -1); off.append(None); cur = len(names) - 1; end = False
        elif w[0] == "End":
            end = True
        elif w[0] == "{":
            stack.append(-9 if end else cur)
        elif w[0] == "}":
            stack.pop()
        elif w[0] == "OFFSET":
            v = np.array([float(x) for x in w[1:4]])
            if end:
                ends[names[cur]] = v
            else:
                off[cur] = v
    lines = mot.strip().splitlines()
    ft = float(lines[1].split()[-1])
    D = np.array([l.split() for l in lines[2:] if l.strip()], float)
    root = D[:, :3] * .0254 / .45
    ang = np.radians(D[:, 3:].reshape(len(D), -1, 3))
    c, s_ = np.cos(ang), np.sin(ang)
    z, y, x = 0, 1, 2
    F = len(D)
    G = {}
    o = np.zeros
    for k, n in enumerate(names):
        cz, sz, cy, sy, cx, sx = c[:, k, z], s_[:, k, z], c[:, k, y], s_[:, k, y], c[:, k, x], s_[:, k, x]
        R = np.empty((F, 3, 3))
        R[:, 0, 0], R[:, 0, 1], R[:, 0, 2] = cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx
        R[:, 1, 0], R[:, 1, 1], R[:, 1, 2] = sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx
        R[:, 2, 0], R[:, 2, 1], R[:, 2, 2] = -sy, cy * sx, cy * cx
        G[n] = R if par[k] < 0 else G[names[par[k]]] @ R
    Rg = np.stack([B @ G[n] @ B.T for n in JN], 1)
    offs = {n: B @ off[k] for k, n in enumerate(names)}
    leg = np.linalg.norm(offs["LeftLeg"]) + np.linalg.norm(offs["LeftFoot"])
    leg *= .0254 / .45
    return Rg, root @ B.T / leg, offs, ft


def quat(R):
    """matrices -> quaternions (w,x,y,z), stable"""
    m = R
    t = np.stack([1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2],
                  1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2]], -1)
    k = t.argmax(-1)
    a, b, c_ = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    d, e, f = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    Q = np.stack([np.stack([t[..., 0], a, b, c_], -1), np.stack([a, t[..., 1], d, e], -1), np.stack([b, d, t[..., 2], f], -1), np.stack([c_, e, f, t[..., 3]], -1)], -2)
    q = np.take_along_axis(Q, k[..., None, None].repeat(4, -1), -2)[..., 0, :]
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def mat(q):
    w, x, y, z = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def mix(Ra, Rb, w):
    qa, qb = quat(Ra), quat(Rb)
    s = np.sign(np.sum(qa * qb, -1, keepdims=True))
    s[s == 0] = 1
    w = np.asarray(w)
    while w.ndim < qa.ndim:
        w = w[..., None]
    return mat(qa * (1 - w) + s * qb * w)


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def smooth(x, w):
    k = np.hanning(w + 2)[1:-1]
    k /= k.sum()
    p = np.pad(x, [(w // 2, w - 1 - w // 2)] + [(0, 0)] * (x.ndim - 1), mode="edge")
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, p)


def half(R, root, ft):
    """to 60 frames a second"""
    step = int(round(1 / 60 / ft))
    return R[::step], root[::step]


def loop(name):
    """one clean double step out of a walk, closed to a ring, travelling along +Y"""
    R, p, off, ft = read(name)
    R, p = half(R, p, ft)
    F = len(R)
    sp = np.linalg.norm(np.gradient(smooth(p[:, :2], 25), axis=0), axis=1) * 60
    q = quat(R)
    best = None
    for T in range(46, 100):
        a = np.arange(6, F - T - 1)
        if len(a) < 1:
            continue
        head = np.arctan2(p[a + T, 0] - p[a, 0], p[a + T, 1] - p[a, 1])
        d = 1 - np.abs(np.sum(q[a][:, :] * q[a + T], -1))          # global rotation must be the same, so only straight walks are taken
        d2 = 1 - np.abs(np.sum(q[a - 5][:, :] * q[a + T - 5], -1))
        e = d.sum(1) + d2.sum(1)
        v = np.linalg.norm(p[a + T, :2] - p[a, :2], axis=1) / T * 60
        e = e + 10. * (v < .35) + .00015 * np.abs(a + T / 2 - F / 2)
        k = e.argmin()
        if best is None or e[k] < best[0]:
            best = (e[k], a[k], T)
    e, a, T = best
    w = min(14, a)
    k = np.arange(T)
    u = np.clip((k - (T - w)) / max(w, 1), 0, 1)
    u = u * u * (3 - 2 * u)
    RR = mix(R[a + k], R[np.maximum(a + k - T, 0)], u)
    d = p[a + T] - p[a]
    ang = np.arctan2(d[0], d[1])                                   # turn so that the way is +Y
    rot = rz(ang)
    lin = np.outer(np.arange(-a, F - a) / T, d)
    pp = p - lin
    P = pp[a + k] * (1 - u[:, None]) + pp[np.maximum(a + k - T, 0)] * u[:, None]
    P[:, :2] -= P[:, :2].mean(0)
    P = P @ rot.T
    RR = rot @ RR
    v = np.linalg.norm(d[:2]) / T * 60
    return RR, P, off, v, e, T


def take(name, a=0, n=None):
    """a longer piece for people who stay in one place; it starts at the origin, looking along +Y on average"""
    R, p, off, ft = read(name)
    R, p = half(R, p, ft)
    R, p = R[a:], p[a:]
    if n:
        R, p = R[:n], p[:n]
    f = R[:, J["Hips"], :, 1].mean(0)
    rot = rz(np.arctan2(f[0], f[1]))
    p = (p - np.array([*p[:, :2].mean(0), 0])) @ rot.T
    return rot @ R, p, off


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    names = sorted({os.path.basename(p)[:-4] for p in glob.glob(ROOT + "/dl/people/bvh/*.bvh") + glob.glob(ROOT + "/src/older/mocap/*.bvh")})
    only = sys.argv[1:]
    for n in only or names:
        try:
            R, p, off, ft = read(n)
            F = len(R) * ft
            way = np.linalg.norm(np.diff(p[::12, :2], axis=0), axis=1).sum()
            RR, P, off, v, e, T = loop(n)
            keep = {k: off[k] for k in ("LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightLeg", "RightFoot", "RightToeBase", "LeftForeArm", "RightForeArm")}
            np.savez_compressed(f"{OUT}/loop_{n}.npz", R=RR.astype("f4"), root=P.astype("f4"), v=v, err=e, **keep)
            arm = [np.degrees(np.arccos(np.clip(-(RR[:, J[s + "Arm"]] @ (off[s + "ForeArm"] / np.linalg.norm(off[s + "ForeArm"])))[:, 2].mean(), -1, 1))) for s in ("Left", "Right")]
            lean = np.degrees(np.arcsin(np.clip(RR[:, J["Spine1"], 1, 2].mean(), -1, 1)))
            print(f"{n} {F:5.1f} s way {way:5.1f}  loop {T / 60:.2f} s v {v:.2f} err {e:.3f}  arms from down {arm[0]:.0f} {arm[1]:.0f} lean {lean:.0f}")
        except Exception as ex:
            print(n, "failed", repr(ex)[:100])
