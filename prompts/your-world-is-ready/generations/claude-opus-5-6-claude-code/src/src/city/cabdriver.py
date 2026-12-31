"""The people at the wheel of the cabs, sewn sitting: both hands closed on the rim at ten and two, arms bent, eyes on the road.
    ./W -f -p -m 3 -t 3 src/city/cabdriver.py [d1 d2 ...]        -> cache/city/A/<id>.npz (same form as cache/people/A, one frame), loaded by city/cab.py
Axes of the car: +Y ahead, +X right, Z up from the road, made for the taxi (belt 1.00)."""
import os
import sys
import time

sys.path[:0] = ["/root/worlds/cache/people/dev", "/root/worlds/src"]
import numpy as np

from people import anim, body, person
from people.mocap import J, JN, PARENT

OUT = "/root/worlds/cache/city/A"
HIP = np.array([-.37, .055, .555])                                # between the hip joints
WHEEL = np.array([-.37, .405, .915])                              # middle of the steering wheel
R, TUBE = .182, .0105
UP = np.array([0, .333, .943]) / np.hypot(.333, .943)              # in the plane of the wheel, towards the top
TO = np.array([0, -.943, .333]) / np.hypot(.333, .943)             # its axis, towards the driver
X_ = np.array([1.0, 0, 0])
H_ = dict(grey=(.16, .155, .15), black=(.007, .006, .006), brown=(.030, .017, .010))
WHO = {   # shape, head, garment and its colour, turn of the head to the right, degrees of both hands on the rim
    "d1": dict(p=dict(H=1.73, sex=0.0, w=.55, age=52, seed=9141, head="m09", face="calm", gaze=(0, 1, 0), hair="short", hairc=H_["grey"], beard=.6, melanin=.17), col=(.135, .165, .205), turn=7, at=(148, 31)),
    "d2": dict(p=dict(H=1.70, sex=0.0, w=.25, age=38, seed=9142, head="m10", face="calm", gaze=(0, 1, 0), hair="short", hairc=H_["black"], beard=.4, melanin=.32), col=(.19, .055, .030), turn=-4, at=(140, 38)),
}
rx = lambda a: np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
rz = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def turn(ax, a):
    ax = ax / np.linalg.norm(ax)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def twist(Q, ax):
    """how far Q turns about ax"""
    v = np.array([Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1]])
    w = np.sqrt(max(1 + np.trace(Q), 1e-9)) / 2
    return 2 * np.arctan2(v @ ax / (4 * w), w)


def sits(p, c):
    """matrices (23, 3, 4) rest -> at the wheel"""
    from crowd2 import hands
    S = body.skeleton(p)
    n = len(JN)
    T = np.repeat(np.eye(3)[None], n, 0)
    d = np.radians
    for b, a in (("Hips", 21), ("LowerBack", 19), ("Spine", 16), ("Spine1", 10), ("Neck", -7), ("Neck1", -6), ("Head", -3)):      # leans back, the upper back is round, the look is level
        T[J[b]] = rx(d(a))
    for b, k in (("Neck", .25), ("Neck1", .55), ("Head", 1.0)):
        T[J[b]] = rz(d(-c["turn"] * k)) @ T[J[b]]
    for s, q in (("Left", -1), ("Right", 1)):
        T[J[s + "Shoulder"]] = rz(d(q * 9)) @ T[J["Spine1"]]                         # shoulders come forward with the arms
    fo = anim.fromto
    root = HIP + T[0] @ (S[0] - (S[J["LeftUpLeg"]] + S[J["RightUpLeg"]]) / 2)

    def fk():
        P = np.zeros((n, 3)); P[0] = root
        for j in range(1, n):
            P[j] = P[PARENT[j]] + T[PARENT[j]] @ (S[j] - S[PARENT[j]])
        return P

    def two(a, b, e, goal, hint):
        P = fk()
        l1, l2 = np.linalg.norm(S[b] - S[a]), np.linalg.norm(S[e] - S[b])
        v = goal - P[a]; D = np.linalg.norm(v); v = v / D
        D = min(D, (l1 + l2) * .998)
        h = hint - (hint @ v) * v; h /= np.linalg.norm(h)
        ca = (l1 ** 2 + D ** 2 - l2 ** 2) / (2 * l1 * D)
        m = P[a] + v * l1 * ca + h * l1 * np.sqrt(max(1 - ca ** 2, 0))
        T[a] = fo(S[b] - S[a], m - P[a])
        T[b] = fo(S[e] - S[b], goal - m)
        return D / (l1 + l2)
    for q, s, a in ((-1, "Left", c["at"][0]), (1, "Right", c["at"][1])):
        a = d(a)
        r, t = np.cos(a) * X_ + np.sin(a) * UP, -np.sin(a) * X_ * 1.0 + np.cos(a) * UP
        if q < 0:                                                             # towards the top on both sides
            t = -t
        f = -.80 * TO + .42 * r - .20 * t                                       # fingers go over the rim from outside, wrists a little lower than the knuckles
        f -= (f @ t) * t; f /= np.linalg.norm(f)
        b = np.cross(f, t) * q
        g, _ = hands.hold(p, "pole")
        wrist = WHEEL + R * r - (g[0] * f + g[1] * t + g[2] * b)
        A = body.ARM
        F0 = np.stack([np.array([q * np.cos(A), 0, -np.sin(A)]), np.array([0, 1.0, 0]), np.array([q * np.sin(A), 0, np.cos(A)])], 1)
        RH = np.stack([f, t, b], 1) @ F0.T
        ex = two(J[s + "Arm"], J[s + "ForeArm"], J[s + "Hand"], wrist, np.array([q * .50, -.05, -1.0]))
        ax = S[J[s + "Hand"]] - S[J[s + "ForeArm"]]; ax /= np.linalg.norm(ax)
        tw = twist(T[J[s + "ForeArm"]].T @ RH, ax)
        T[J[s + "Arm"]] = T[J[s + "Arm"]] @ turn(ax, tw * .12)
        T[J[s + "ForeArm"]] = T[J[s + "ForeArm"]] @ turn(ax, tw * .55)
        T[J[s + "Hand"]] = RH
        fa = T[J[s + "ForeArm"]] @ ax
        print(f"   {s}: arm {100 * ex:.0f} % stretched, twist {np.degrees(tw):.0f}, bend at the wrist {np.degrees(np.arccos(np.clip(fa @ f, -1, 1))):.0f} degrees", flush=True)
    for q, s in ((-1, "Left"), (1, "Right")):                                   # legs: knees up, feet at the pedals
        two(J[s + "UpLeg"], J[s + "Leg"], J[s + "Foot"], np.array([-.37 + q * .10, .80, .36]), np.array([q * .12, .3, 1.0]))
        T[J[s + "Foot"]] = T[J[s + "ToeBase"]] = rx(d(28))
    P = fk()
    return np.concatenate([T, (P - np.einsum("jab,jb->ja", T, S))[..., None]], -1)


def make(i):
    from crowd2 import form, hair2, hands, heads, jackets, join, sew
    t0 = time.time()
    c = WHO[i]
    p = dict(c["p"], under="sweater", top="sweater", bottom="straight jeans", shoes="sneaker", hat=None, scarf=None, hands=("pole", "pole"), cloth=False)
    M = sits(p, c)
    form._st[p["seed"]] = M
    S = body.skeleton(p)
    head = M[J["Head"], :, :3] @ (S[J["Head"]] + np.array([0, .09, .058 * p["H"]])) + M[J["Head"], :, 3]
    print(f"{i}: eyes at {head.round(3)}", flush=True)
    fig = sew.Figure(p, jackets.jaw(p)); fig.at(1.0)
    lay, _ = jackets.below(dict(p, top="none", under=None), i)
    V, Q, W = form.mesh(p, .016)
    L = [dict(q, tag="skin") for q in heads.head_mesh(p)]
    for s in (-1, 1):
        L += [dict(q, tag="skin") for q in hands.hand_mesh(p, s, "pole")]
    L += [dict(q, tag="hair") for q in (hair2.mass(p, None) or [])] if hasattr(hair2, "mass") else []
    out = jackets.knitted(p, "sweater", fig, lay, c["col"], "all")[3]
    L += [dict(q, tag="top") for q in out]
    low = (V[Q][:, :, 2] < .60 * p["H"]).all(1)                                  # trousers in the dark below the window
    us, k = np.unique(Q[low], return_inverse=True)
    L.append(dict(V=V[us], Q=k.reshape(-1, Q.shape[1]), W=W[us], col=(.016, .018, .024, 0), mat="clothes_denim", tag="bottom"))
    MM = person.extra(M[None], p, S)
    pid = dict(skin=person.SKIN, hair=person.HAIR, top=person.TOP, bottom=person.BOTTOM)
    for q in L:
        q["V"], q["Q"] = np.asarray(q["V"], float), np.asarray(q["Q"], int)
        if q["Q"].shape[1] == 3:
            q["Q"] = np.concatenate([q["Q"], q["Q"][:, 2:]], 1)
        w = np.asarray(q["W"], float)
        q["W"] = np.concatenate([w, np.zeros((len(w), 26 - w.shape[1]))], 1)
        col = np.asarray(q["col"], float)
        col = np.broadcast_to(col, (len(q["V"]), col.shape[-1])).copy()
        q["col"] = col if col.shape[1] == 4 else np.concatenate([col, np.zeros((len(col), 1))], 1)
        q.setdefault("uv", None)
        q["pid"] = pid[q["tag"]]
        q["X"] = anim.skin(q["V"], q["W"], MM)
        x = q["X"][0]
        print(f"   {q['tag']:6} {q['mat']:16} {len(x):6} points  {x.min(0).round(3)} .. {x.max(0).round(3)}", flush=True)
    os.makedirs(OUT, exist_ok=True)
    keep, person.DIR = person.DIR, OUT
    try:
        join.store(dict(id=i), p, S, MM, 0.0, False, L, join.strands(p), t0, 20)
    finally:
        person.DIR = keep


if __name__ == "__main__":
    for i in sys.argv[1:] or WHO:
        make(i)
