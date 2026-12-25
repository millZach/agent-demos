"""Four-legged walkers in plain numpy: skeleton, smooth weights, steps on planted feet. Used by beasts_prep2 (weights, fur) and beasts.py (every picture).
Rest pose faces -Y, x > 0 is its left side, feet on z = 0. A step cycle is given by its phase 0..1; in the frame of the body a planted foot travels backwards by exactly one stride per cycle."""
import numpy as np
B0 = dict(
    bear=dict(root=(0, .62, .88), spine=(0, .27, .93), chest=(0, -.08, .93), neck=(0, -.42, .97), head=(0, -.68, .99), nose=(0, -1.03, .84), tail=(0, .93, .80), tail2=(0, 1.03, .66),
              F=[(.27, -.33, .73), (.33, -.05, .49), (.335, -.17, .14), (.335, -.31, .02)], H=[(.22, .72, .80), (.34, .49, .49), (.35, .665, .13), (.35, .45, .02)]),
    cowa=dict(root=(0, .82, 1.12), spine=(0, .28, 1.10), chest=(0, -.22, 1.05), neck=(0, -.56, 1.06), head=(0, -.86, 1.21), nose=(0, -1.30, .98), tail=(0, 1.16, 1.33), tail2=(0, 1.28, .98), tail3=(0, 1.29, .62),
              F=[(.19, -.50, .87), (.21, -.24, .71), (.165, -.29, .38), (.165, -.31, .11), (.165, -.38, .01)], H=[(.17, .93, 1.02), (.23, .77, .72), (.17, 1.115, .53), (.17, 1.13, .12), (.17, 1.08, .01)]),
    cowb=dict(root=(0, .72, 1.10), spine=(0, .28, 1.08), chest=(0, -.12, 1.05), neck=(0, -.44, 1.05), head=(0, -.76, 1.14), nose=(0, -1.12, .85), tail=(0, 1.02, 1.22), tail2=(0, 1.04, .88), tail3=(0, 1.10, .42),
              F=[(.15, -.36, .84), (.16, -.12, .69), (.115, -.17, .34), (.115, -.17, .12), (.115, -.23, .02)], H=[(.14, .82, .98), (.20, .66, .68), (.14, .945, .52), (.145, .905, .11), (.145, .84, .01)]))
R0 = dict(bear=dict(pelvis=.40, spine=.42, chest=.42, neck=.26, head=.20, tail=.05, F=(.15, .12, .11), H=(.17, .13, .11)), cowa=dict(pelvis=.33, spine=.38, chest=.36, neck=.22, head=.16, tail=.03, F=(.12, .075, .05, .06), H=(.14, .08, .055, .06)))
R0["cowb"] = R0["cowa"]
LEGS = ("FL", "FR", "HL", "HR"); JOINTS = {}
for n_, d_ in B0.items(): JOINTS[n_] = {**{k: p for k, p in d_.items() if k not in "FH"}, **{f"{q}{i}{s}": (x * (1 if s == "L" else -1), y, z) for q in "FH" for i, (x, y, z) in enumerate(d_[q]) for s in "LR"}}
LINKS = [("root", "spine"), ("spine", "chest"), ("chest", "neck"), ("neck", "head"), ("head", "nose"), ("tail", "tail2"), ("tail2", "tail3")] + [(f"{q}{i}{s}", f"{q}{i + 1}{s}") for q in "FH" for i in range(4) for s in "LR"]
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def bones(n):
    """[(name, joint at its head, joint at its end, radius)]"""
    J = {k: np.array(p, float) for k, p in JOINTS[n].items()}; r = R0[n]; b = [("pelvis", J["root"], J["spine"], r["pelvis"]), ("spine", J["spine"], J["chest"], r["spine"]), ("chest", J["chest"], J["neck"], r["chest"]), ("neck", J["neck"], J["head"], r["neck"]), ("head", J["head"], J["nose"], r["head"]), ("tail", J["tail"], J["tail2"], r["tail"])]
    if "tail3" in J: b.append(("tail2", J["tail2"], J["tail3"], r["tail"]))
    for l in LEGS:
        for i, q in enumerate(r[l[0]]): b.append((l + str(i), J[f"{l[0]}{i}{l[1]}"], J[f"{l[0]}{i + 1}{l[1]}"], q))
    return b


def edges(F): return np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)


def islands(n, F):
    p = np.arange(n); e = edges(F)
    while True:
        a, b = p[e[:, 0]], p[e[:, 1]]; m = np.minimum(a, b); q = p.copy(); np.minimum.at(q, a, m); np.minimum.at(q, b, m); q = q[q]
        if (q == p).all(): return p
        p = q


def weights(n, v, F, its=45, rigid=()):
    """smooth weights: how near a point is to each bone against that bone's thickness, legs only on their own side, then melted along the skin; loose small pieces (eyes, horns) go stiffly with one bone"""
    B = bones(n); W = np.zeros((len(v), len(B)))
    for i, (nm, a, b, r) in enumerate(B):
        t = np.clip((v - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None]; q = (v - a - (b - a) * t); d = np.linalg.norm(q, axis=1) / r; W[:, i] = 1 / (d ** 5 + .02)
        if nm[:2] in LEGS: s = 1 if nm[1] == "L" else -1; W[:, i] *= sm(-.02, .06, v[:, 0] * s)
        if nm[:4] == "tail": W[:, i] *= sm(a[1] - .07, a[1] + .03, v[:, 1]) if nm == "tail" else sm(a[1] - .05, a[1] - .01, v[:, 1])
    W /= W.sum(1, keepdims=True); W = W ** 1.5; W /= W.sum(1, keepdims=True); e = edges(F); ei, ej = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; deg = np.maximum(np.bincount(ei, minlength=len(v)), 1)[:, None]; low = [i for i, b in enumerate(B) if b[0][:2] in LEGS and b[0][2] != "0"]; k = (.55 * (1 - .55 * np.clip(W[:, low].sum(1), 0, 1)))[:, None]
    for _ in range(its): W = W + k * (np.stack([np.bincount(ei, W[ej, j], len(v)) for j in range(W.shape[1])], 1) / deg - W)
    isl = islands(len(v), F); ids, c = np.unique(isl, return_counts=True)
    for i, q in zip(ids, c):
        if q < .06 * len(v): m = isl == i; w = W[m].mean(0); W[m] = np.eye(W.shape[1])[w.argmax()] if q < .02 * len(v) else w
    W[W < .01] = 0; return (W / W.sum(1, keepdims=True)).astype(np.float32), isl


#          stride, share of the cycle on the ground, first touch of each foot, height of the lifted foot, where the foot path sits against the rest foot, bob, pitch, roll, sway in the spine
GAIT = dict(bear=dict(S=1.55, on=.52, at=dict(HL=0., FL=.20, HR=.5, FR=.70), lift=dict(F=.15, H=.12), mid=dict(F=-.05, H=-.03), bob=.018, pitch=.02, roll=.045, yaw=.07, track=-.05, drop=.05),
            cow=dict(S=2.9, on=.30, at=dict(HL=0., HR=.13, FL=.45, FR=.60), lift=dict(F=.26, H=.20), mid=dict(F=-.02, H=-.06), bob=.05, pitch=.075, roll=.02, yaw=.02, track=-.03, drop=.05))


def key(x, xs, ys):
    """soft curve through points"""
    i = int(np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)); u = (x - xs[i]) / (xs[i + 1] - xs[i]); u = u * u * (3 - 2 * u); return ys[i] + (ys[i + 1] - ys[i]) * u


def pose(n, ph, info=None):
    """phase -> (R, p, h) of all bones: a point of the skin goes to R (v - h) + p"""
    g = GAIT[n[:3] if n[:3] == "cow" else n]; B = bones(n); J = {k: np.array(q, float) for k, q in JOINTS[n].items()}; ix = {b[0]: i for i, b in enumerate(B)}; R = [np.eye(3)] * len(B); P = [b[1].copy() for b in B]; w = 2 * np.pi; c = lambda f, s=0.: np.cos(w * (f * ph - s)); run = n[:3] == "cow"
    #   body
    R[0] = rz(g["yaw"] * c(1, .02)) @ ry(g["roll"] * c(1, .30)) @ rx((g["pitch"] * c(1, .32) + .02) if run else g["pitch"] * c(2, .1)); P[0] = J["root"] + [.012 * c(1, .3), 0, -g["drop"] + g["bob"] * (c(1, .05) if run else c(2, .05))]
    def child(i, par, turn): R[i] = R[par] @ turn; P[i] = P[par] + R[par] @ (B[i][1] - B[par][1])
    fl = g["pitch"] * c(1, .1) if run else 0; child(1, 0, rz(-g["yaw"] * .8 * c(1, .02)) @ rx(.8 * fl)); child(2, 1, rz(-g["yaw"] * .8 * c(1, .02)) @ ry(-g["roll"] * 1.3 * c(1, .30)) @ rx(.8 * fl)); up = -(R[2][2, 1])                                                        # how far the chest looks up or down
    child(3, 2, rz(g["yaw"] * .5 * c(1, .05)) @ rx((.10 - .10 * c(1, .52)) if run else .10 + .03 * c(2, .2))); child(4, 3, rz(g["yaw"] * .4 * c(1, .1)) @ rx((-.10 + .06 * c(1, .60)) if run else -.02 - .03 * c(2, .3)))
    for q, m in (("tail", 1.), ("tail2", .6)):
        if q in ix: i = ix[q]; child(i, 0 if q == "tail" else ix["tail"], rx((.75 + .2 * c(1, .2)) * m if run else .05 * c(2)) @ ry(.12 * c(1, .4)))
    #   legs
    for l in LEGS:
        q, s = l[0], 1 if l[1] == "L" else -1; i0 = ix[l + "0"]; ids = [i0 + k for k in range(len(B0[n][q]) - 1)]; h = [J[f"{q}{k}{l[1]}"] for k in range(len(ids) + 1)]; par = 2 if q == "F" else 0; on, S = g["on"], g["S"]; f = (ph - g["at"][l]) % 1.; a = on * S / 2; mid = g["mid"][q]
        if f < on: d, z, u = -a + S * f, 0., f / on; tip = key(u, [0, .55, 1.], [0, 0, .62 if q == "F" else .75])
        else:
            u = (f - on) / (1 - on); m = S * (1 - on); d = (2 * u ** 3 - 3 * u * u + 1) * a + (u ** 3 - 2 * u * u + u) * m - (-2 * u ** 3 + 3 * u * u) * a + (u ** 3 - u * u) * m; z = g["lift"][q] * np.sin(np.pi * u ** .85) ** 1.3; tip = key(u, [0, .28, .72, 1.], [.62, 1.25, .1, 0] if q == "F" else [.75, 1.0, .05, 0]); u += 1
        toe = h[-1] + [s * g["track"], d + mid, z]; p0 = P[par] + R[par] @ (h[0] - B[par][1]); load = np.sin(np.pi * u) if u < 1 else -.6 * np.sin(np.pi * (u - 1)); p0 = p0 + ([0, .10 * (d / (a + .1)) , .022 * load] if q == "F" else [0, .03 * (d / (a + .1)), .008 * load])
        Rt = rx(tip); joints = [None] * len(h); joints[-1] = toe; k = len(h) - 2; joints[k] = toe + Rt @ (h[k] - h[k + 1]); R[ids[k]] = Rt
        if len(h) == 5:                                                                                                                        # hoofed animals stand on their toes: the long bone above the hoof has its own swing
            lean = np.arctan2(joints[3][1] - p0[1], p0[2] - joints[3][2]) - np.arctan2(h[3][1] - h[0][1], h[0][2] - h[3][2]); fold = (1.35 if q == "F" else .85) * np.sin(np.pi * np.clip(u - 1, 0, 1) ** .8) ** 1.2 if u > 1 else 0.; b = lean * (.95 if q == "F" else .75) + fold; R[ids[2]] = rx(b); joints[2] = joints[3] + R[ids[2]] @ (h[2] - h[3])
        v1, v2 = (h[1] - h[0])[1:], (h[2] - h[1])[1:]; l1, l2 = np.hypot(*v1), np.hypot(*v2); D = (joints[2] - p0)[1:]; dd = np.hypot(*D); st = max(1., dd / (.992 * (l1 + l2))); l1, l2 = l1 * st, l2 * st; side = np.sign(v1[0] * v2[1] - v1[1] * v2[0]); A = np.arccos(np.clip((l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd + 1e-9), -1, 1)); t0 = np.arctan2(D[1], D[0]) - side * A; e = np.array([np.cos(t0), np.sin(t0)]) * l1; joints[0] = p0; joints[1] = np.array([0, *(p0[1:] + e)]); z0, z1 = h[0][2], h[-1][2]
        for j in range(len(h) - 1): joints[j] = np.array([h[j][0] + (p0[0] - h[0][0]) + ((toe[0] - h[-1][0]) - (p0[0] - h[0][0])) * (z0 - h[j][2]) / (z0 - z1), joints[j][1], joints[j][2]])
        ang = lambda w1, w0: np.arctan2(w1[1], w1[0]) - np.arctan2(w0[1], w0[0]); R[ids[0]] = rx(ang((joints[1] - joints[0])[1:], v1)); R[ids[1]] = rx(ang((joints[2] - joints[1])[1:], v2))
        for j, i in enumerate(ids): P[i] = joints[j]
        if info is not None: info.setdefault("stretch", {})[l] = st; info.setdefault("toe", {})[l] = (toe, f < on); info.setdefault("joints", {})[l] = joints
    return np.stack(R), np.stack(P), np.stack([b[1] for b in B])


def mats(n, ph): R, P, h = pose(n, ph); return np.concatenate([R, (P - np.einsum("bij,bj->bi", R, h))[:, :, None]], 2).astype(np.float32)          # 3 x 4 for every bone
def skin(M, W, v): Q = (W @ M.reshape(len(M), 12)).reshape(-1, 3, 4); return np.einsum("nij,nj->ni", Q[:, :, :3], v) + Q[:, :, 3], Q
