"""x04: the driver of the front cab (6K37), from the bones to the coat (wallc). Same workshop as special.py, but in the space of the CAR: +Y ahead, +X right, Z up from the road, as city/cab.py builds it.
    ./W -p -m 1 -t 4 src/crowd2/cabman.py bones            joints, contacts with seat and wheel, quick look out/crowd2/sb_x04.jpg
    ./W -p -m 2 -t 8 src/crowd2/cabman.py finish           cache/crowd2/A/x04.npz: 113 pictures, 10 a second, the first one = film second -3
The film sees him from his right side from -1.0 to 1.5 s (the cab passes with 8.5 m/s): there he looks ahead, lifts two fingers, leans and looks round the car in front."""
import os
import sys
import time

ROOT = os.environ.get("POSE_ROOT", "/root/worlds")
if ROOT == "/root/worlds":
    sys.path.insert(0, "/root/worlds/cache/people/dev")
    sys.path.insert(1, "/root/worlds/src")
    from woman import env  # noqa: F401
import numpy as np

from crowd2 import form, special
from crowd2.special import B, C, MID, P, STANCE, body, hand, joined, limb, split  # noqa: F401
from people import anim, person
from people.mocap import J, JN, mix, take

ID = "x04"
SEAT = dict(x=-.37, y=-.105, z=.43, lean=19)                              # city/cab.py details(): foot of the back rest, its slant
BACK = [((-.235, -.105, -.06), (.235, .0, .60)), ((-.255, -.07, .06), (-.165, .035, .52)), ((.165, -.07, .06), (.255, .035, .52)), ((-.125, -.075, .665), (.125, .015, .835))]        # rest, sides, head rest, in its own axes
CUSH = ((-.62, -.13, .30), (-.12, .40, .455))
WHEEL, RIM, TUBE = np.array([-.37, .405, .915]), .182, .0105
UP = np.array([0, .333, .943]) / np.hypot(.333, .943)                      # in the plane of the wheel, to its top
TO = np.array([0, -.943, .333]) / np.hypot(.333, .943)                     # its axis, to the driver
GREY = (.40, .385, .36)

P[ID] = B(H=1.75, sex=0, w=.85, age=55, seed=206, head="m08", face="calm", gaze=(0, 1, -.02), hair="short", hairc=GREY, beard=.80, melanin=.34, top="field jacket open", under="sweater", sweater_shown=True, bottom="straight jeans", shoes="walking boot", hat="cap", scarf=None,
          hands=("x04rim", "x04rim"), load=ID, colour=(.062, .042, .025), cut=dict(length=.67, flaps="chest", long=.046, wrist=.085, sleeve=.105, bend=5e-5, fine=1.4e-5, more=(1.03, 1.065), fine_h=.0084), cols=dict(top=(.062, .042, .025), under=(.27, .22, .155), bottom=(.030, .034, .046), hat=(.066, .080, .105)))
C[ID] = dict(clip=("13_04", 33.3), head=(0, 0))
MID[ID] = 240                                                              # film second 0
special.OTHER[ID] = ID
special.FROM[ID] = (0, -.40, -.101)
special.SITS.add(ID)
special.GREY[ID] = (.36, .33, .30)
rx = lambda a: np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
rz = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))

HOLD = dict(root=(0, .004, .555), back=dict(Hips=22, LowerBack=20, Spine=15, Spine1=7, Neck=-13, Neck1=-13, Head=-4), at=(158, 21), foot=(.10, .80, .36), out=.0, up=.38, arm=((-.70, -.05, -1.0), (.60, -.05, -1.0)), head=.36, trunk=.45)
T0, FPS = 4.0, 60                                                         # frame = (film second + 4) * 60


def seconds(F):
    return np.arange(F) / FPS - T0


def recorded(F):
    """how trunk and head of somebody who really sits move (13_04, looks left, ahead, then leans and looks to the right): turns against the moment when that person looks ahead, (F, 23, 3, 3); there and back again outside"""
    a, b, zero = 33.35, 37.75, 35.60
    R, _, _ = take("13_04", int(a * 60), int((b - a) * 60))
    n = len(R) - 1
    u = (zero - a) * 60 + seconds(F) * 60                                    # film second 0: looks ahead
    u = np.abs((u + n * 2) % (2 * n) - 0)
    u = np.where(u > n, 2 * n - u, u)
    k, w = np.minimum(u.astype(int), n - 1), None
    w = u - k
    q = np.stack([mix(R[k, j], R[k + 1, j], w) for j in range(R.shape[1])], 1)
    z = int((zero - a) * 60)
    return q @ np.swapaxes(R[z], -1, -2)[None]


def driving(s=None, pick=None):
    from crowd2 import hands
    s = dict(HOLD, **(s or {}))
    p, m = P[ID], MID[ID]
    S = body.skeleton(p)
    F = 738
    D, t = recorded(F), seconds(F)
    d = np.radians
    T = np.repeat(np.eye(3)[None, None], F, 0).repeat(len(JN), 1)
    for b, a in s["back"].items():
        T[:, J[b]] = rx(d(a))
    I = np.repeat(np.eye(3)[None], F, 0)
    for b, k in dict(Hips=.10, LowerBack=.5, Spine=.8, Spine1=1.0).items():     # the back lies against the seat: only a part of the recording
        T[:, J[b]] = mix(I, D[:, J["Spine1"]], np.full(F, k * s["trunk"])) @ T[:, J[b]]
    for b, k in (("Neck", .35), ("Neck1", .65), ("Head", 1.0)):
        T[:, J[b]] = mix(I, D[:, J["Head"]], np.full(F, k * s["head"])) @ T[:, J[b]]
    br = np.sin(2 * np.pi * t / 3.7 + 1.0)                                        # breath
    T[:, J["Spine1"]] = anim.axis((1, 0, 0), .7 * br) @ T[:, J["Spine1"]]
    for n, q in (("Left", -1), ("Right", 1)):
        T[:, J[n + "Shoulder"]] = anim.axis((0, 1, 0), -q * 1.2 * br) @ (rz(d(q * 10)) @ T[:, J["Spine1"]])      # shoulders forward with the arms, rise with the breath
    root = np.array(s["root"], float) + (WHEEL[0], 0, 0)
    root = root + rx(d(s["back"]["Hips"])) @ (S[0] - (S[J["LeftUpLeg"]] + S[J["RightUpLeg"]]) / 2)
    Q = anim.fk(S, T, np.repeat(root[None], F, 0))
    if pick is not None:
        T, Q, m, F = T[pick], Q[pick], list(pick).index(m), len(pick)
    miss = {}
    rim_kind()
    hp = hands.hold(p, "x04rim")[0]
    for q, n, a in ((-1, "Left", s["at"][0]), (1, "Right", s["at"][1])):
        a = d(a)
        r, tg = np.cos(a) * np.array([1.0, 0, 0]) + np.sin(a) * UP, -np.sin(a) * np.array([1.0, 0, 0]) + np.cos(a) * UP
        tg = tg * -1 if q < 0 else tg                                            # towards the top on both sides
        bk = np.cross(-TO + s["out"] * r, tg) * q                               # palms to the middle, the rim lies a little slanting in the hand
        f = -TO + s["out"] * r + s["up"] * tg
        T, Q, miss["rim", q] = hand(S, T, Q, q, f, bk, WHEEL + RIM * r, s["arm"][q > 0], hp)
    for q, n in ((-1, "Left"), (1, "Right")):
        h, kn, fo, to = (J[n + x] for x in ("UpLeg", "Leg", "Foot", "ToeBase"))
        g = np.array(s["foot"]) * (q, 1, 1) + (WHEEL[0], 0, 0)
        T, Q = limb(S, T, Q, h, kn, fo, g, np.array([q * .16, .3, 1.0]))
        miss["foot", q] = float(np.linalg.norm(Q[:, fo] - g, axis=1).max())
        T[:, fo] = T[:, to] = rx(d(28))
        Q[:, to] = Q[:, fo] + (S[to] - S[fo]) @ rx(d(28)).T
    M = joined(T, Q, S)
    if pick is not None:
        return M, miss
    special._m[ID] = M
    print("hands and feet miss their place by at most (mm):", {k: round(v * 1000, 1) for k, v in miss.items()}, flush=True)


special.MAKE[ID] = driving


def seat_axes():
    return rx(np.radians(SEAT["lean"])), np.array([SEAT["x"], SEAT["y"], SEAT["z"]])


def seat_gap(X):
    """distance of points to the seat (m, below 0 = inside): back rest with sides and head rest, cushion"""
    R, o = seat_axes()
    Y = (X - o) @ R
    def box(Y, lo, hi, r=.03):
        c, h = (np.array(lo) + hi) / 2, (np.array(hi, float) - lo) / 2 - r
        q = np.abs(Y - c) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return np.stack([box(Y, *BACK[0]), np.minimum(box(Y, *BACK[1]), box(Y, *BACK[2])), box(Y, *BACK[3]), box(X, *CUSH)], 1)


def touch(m=None):
    M = special.bones(ID)[MID[ID] if m is None else m]
    V, Q, W = form.mesh(P[ID], .016)
    X = form.pose(M, V, W)
    g = seat_gap(X) * 1000
    b = W.argmax(1)
    arm = np.isin(b, [J[a + c] for a in ("Left", "Right") for c in ("Arm", "ForeArm", "Hand")])
    leg = np.isin(b, [J[a + c] for a in ("Left", "Right") for c in ("UpLeg", "Leg", "Foot", "ToeBase")])
    o = dict(back=g[~arm & ~leg, 0].min(), sides=g[~arm & ~leg, 1].min(), cushion=g[~arm, 3].min(), arms=g[arm].min())
    r = np.hypot((X - WHEEL)[:, 0], (X - WHEEL) @ UP)
    o["wheel to belly or thigh"] = 1000 * (np.hypot(r - RIM, (X - WHEEL) @ TO) - TUBE)[~arm].min()
    from crowd2 import heads
    q = heads.head_mesh(P[ID])
    q = q if isinstance(q, dict) else q[0]
    H = form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float)[:, :23])
    o["head to head rest"] = 1000 * seat_gap(H)[:, 2].min()
    o["top of the head z"] = 1000 * H[:, 2].max()
    return {k: round(float(v)) for k, v in o.items()}


def rim_kind():
    """a grip of its own: fingers closed round the bent rim that lies slanting in the hand (in mm, axes of the hand: x away from the thumb, y to the tips, z back)"""
    from crowd2 import hands
    if "x04rim" in hands.KIND:
        return
    k = body_scale()
    h, u = np.array([0, GRIP[0], GRIP[1]]), np.array([1.0, -HOLD["up"], 0]) / np.hypot(1, HOLD["up"])
    n, c = np.array([-u[1], u[0], 0]), h - (0, 0, RIM * 1000 / k)

    def solid(X):
        Y = np.asarray(X, float) - c
        return np.hypot(np.hypot(Y @ u, Y[..., 2]) - RIM * 1000 / k, Y @ n) - TUBE * 1000 / k
    hands.KIND["x04rim"] = dict(solid=solid, limit=(82, 96, 55), thumb=hands.th(14, -14, -26, 26, 30), hold=((h[1] / 1000, 0, h[2] / 1000), (HOLD["up"], 1, 0)))
    hands.HOLD["x04rim"] = tuple(np.array(x, float) for x in hands.KIND["x04rim"]["hold"])


GRIP = (80., -29.6)                                                        # where the rim crosses the palm


def body_scale():
    from crowd2 import hands
    return hands.scale(P[ID])


def seat_solid():
    """the seat for the cloth: rows of body.Prims in the space of the car (the names of the bones choose which cloth touches it)"""
    R, o = seat_axes()
    X, w = np.array([1.0, 0, 0]), lambda v: R @ np.asarray(v, float) + o
    t = [("Hips", w((0, -.034, .02)), w((0, -.034, .56)), X, .235, .030, .235, .030)]
    for q in (-1, 1):
        t.append(("Hips", w((q * .212, -.012, .0)), w((q * .212, -.012, .46)), X, .036, .040, .036, .040))
    y0, y1, z = CUSH[0][1], CUSH[1][1], CUSH[1][2] - .030                      # he sinks 30 mm into it
    t.append(("Hips", np.array([SEAT["x"], y0 + .02, z - .035]), np.array([SEAT["x"], y1 - .02, z - .035]), X, .25, .030, .25, .030))
    return [(J[b], np.asarray(a, float), np.asarray(c, float), u, *q, 5) for b, a, c, u, *q in t]


special.SOLID[ID] = seat_solid


# ------------------------------------------------------------------ sleeves
def pushed(q, S, end=.012, lam=.043, seed=4):
    """the sleeve was sewn too long and is pushed back until its edge lies at the wrist: what it loses in length stands up as folds between elbow and cuff (a strip that gets shorter by the part e buckles with the height lam / pi * sqrt(e))"""
    V, W = np.array(q["V"], float), np.asarray(q["W"], float)
    for n, sd in (("Left", -1), ("Right", 1)):
        e, h = S[J[n + "ForeArm"]], S[J[n + "Hand"]]
        me = (W[:, J[n + "ForeArm"]] + W[:, J[n + "Hand"]] > .02) & (V[:, 0] * sd > 0)
        if not me.any():
            continue
        L = np.linalg.norm(h - e); d = (h - e) / L
        X = V[me] - e
        t = X @ d
        ro = X - np.outer(t, d)
        rr = np.linalg.norm(ro, axis=1)
        a1 = np.array([0, 1.0, 0]) - d * d[1]; a1 /= np.linalg.norm(a1); a2 = np.cross(d, a1)
        th = np.arctan2(ro @ a2, ro @ a1)
        t1 = EDGE[n]                                                         # where the edge is now
        D = t1 - (L + end)
        u = np.linspace(0, t1, 400)
        e_ = ss((u - .010) / .05) * (.75 + 1.1 * (u / t1) ** 3) * (1 - .8 * ss((u - t1 + .034) / .02))      # more towards the cuff, the cuff itself stays stiff
        e_ *= D / (e_.sum() * (u[1] - u[0]))
        sh = np.cumsum(e_) * (u[1] - u[0])
        ep = np.interp(t, u, e_, left=0)
        rg = np.random.default_rng(seed + (sd > 0))
        p = rg.uniform(0, 2 * np.pi, 8)
        ph = 2 * np.pi * t / lam + 1.5 * np.sin(th + p[0]) + .9 * np.sin(2 * th + p[1] + 9 * t) + 1.1 * np.sin(2 * np.pi * t / .11 + p[2])      # folds run slanting round the arm
        c = .5 + .5 * np.cos(ph)
        c = c ** 1.4 * (.62 + .38 * np.sin(th * 1 + p[3] + 2 * np.pi * t / .075)) * (.70 + .30 * np.sin(2 * np.pi * t / .19 - 2 * th + p[5])) + .22 * (.5 + .5 * np.cos(2 * ph / 1.7 + 2 * th + p[4]))
        A = 2 * lam / np.pi * np.sqrt(np.maximum(ep, 0)) * .80
        X = X - np.outer(np.interp(t, u, sh, left=0), d) + ro / np.maximum(rr, 1e-6)[:, None] * (A * c)[:, None]
        V[me] = X + e
    return dict(q, V=V)


EDGE = {}


def dressed():
    """clothes.dress for this person with the sleeves of the jacket pushed back, so that everybody who asks (also for the skin that has to stay) sees the same"""
    from crowd2 import clothes
    if getattr(clothes.dress, "x04", False):
        return
    old = clothes.dress

    def dress(p, *a, **k):
        L = old(p, *a, **k)
        if p.get("seed") != P[ID]["seed"] or k.get("only") or (a and a[0]):
            return L
        S = body.skeleton(p)
        J_ = [i for i, q in enumerate(L) if str(q["mat"]).startswith("jackets")]
        for n, sd in (("Left", -1), ("Right", 1)):
            e, h = S[J[n + "ForeArm"]], S[J[n + "Hand"]]
            d = (h - e) / np.linalg.norm(h - e)
            P_ = np.concatenate([np.asarray(L[i]["V"], float)[(np.asarray(L[i]["V"])[:, 0] * sd > 0) & (np.asarray(L[i]["W"])[:, [J[n + "ForeArm"], J[n + "Hand"]]].sum(1) > .5)] for i in J_]) - e
            t = P_ @ d
            ro = P_ - np.outer(t, d)
            b = ((np.arctan2(ro[:, 2], ro[:, 1]) + np.pi) / (2 * np.pi) * 24).astype(int).clip(0, 23)
            EDGE[n] = float(np.median([t[b == j].max() for j in range(24) if (b == j).sum() > 3]))      # the edge lies slanting round the hand: its middle counts
        return [pushed(q, S) if i in J_ else q for i, q in enumerate(L)]
    dress.x04 = True
    clothes.dress = dress


# ------------------------------------------------------------------ belt
ANCHOR = np.array([-.690, -.250, 1.215])                                   # at the middle pillar
SHOULDER = np.array([-.475, -.045, 1.065])                                 # the plane of the belt goes through this place on his left shoulder
BUCKLE = np.array([-.108, -.010, .470])                                    # at his right hip
WIDE, SINK = .0235, .007                                                   # half width, how deep a tight belt lies in the cloth


def cutline(V, E, n, d):
    """points where the edges E of a net cross the plane n x = d"""
    s = V @ n - d
    k = (s[E[:, 0]] > 0) != (s[E[:, 1]] > 0)
    a, b = E[k].T
    t = (s[a] / (s[a] - s[b]))[:, None]
    return V[a] * (1 - t) + V[b] * t


def taut(P2, a, b):
    """shortest way from a to b over the points P2 (a hull, on the side of +y of the line a-b)"""
    q = np.concatenate([P2, [a, b]])
    e = (b - a) / np.linalg.norm(b - a)
    x, y = (q - a) @ e, (q - a) @ np.array([-e[1], e[0]])
    k = (x >= -1e-9) & (x <= np.linalg.norm(b - a) + 1e-9) & (y >= -1e-9)
    p = np.stack([x[k], y[k]], 1)
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    h = []
    for c in p:
        while len(h) > 1 and (h[-1][0] - h[-2][0]) * (c[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (c[0] - h[-2][0]) >= 0:
            h.pop()
        h.append(c)
    h = np.array(h)
    return a + h[:, :1] * e + h[:, 1:] * np.array([-e[1], e[0]])


def belt(L, F, n=110, m=7):
    """the strap over the shoulder: in every picture the tightest way from the pillar over jacket and sweater to the buckle; the cloth under it is pressed in. L = pieces with X (F, points, 3); -> one more piece"""
    trunk = [J[b] for b in ("Hips", "LowerBack", "Spine", "Spine1", "LeftShoulder", "RightShoulder", "Neck")]
    on = [q for q in L if q["tag"] == "clothes" and q.get("tint") != "bottom" and "denim" not in q["mat"] and len(q["V"]) > 30]
    sel = [np.asarray(q["W"])[:, trunk].sum(1) > .62 for q in on]
    N0 = np.cross(SHOULDER - ANCHOR, BUCKLE - ANCHOR)
    N0 /= np.linalg.norm(N0)
    e = (BUCKLE - ANCHOR) / np.linalg.norm(BUCKLE - ANCHOR)
    up = np.cross(N0, e)
    up = up if up @ (SHOULDER - ANCHOR) > 0 else -up                         # to the outside, in the plane
    two = lambda X: np.stack([(X - ANCHOR) @ e, (X - ANCHOR) @ up], 1)
    ed = []
    for q, k in zip(on, sel):
        Q = q["Q"][k[q["Q"]].all(1)]
        E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)])
        E = np.unique(np.sort(E[E[:, 0] != E[:, 1]], 1), axis=0)
        ed.append(E)
    off = np.linspace(-WIDE, WIDE, m)
    way = np.zeros((F, m, n, 2))
    for f in range(F):
        for j, w in enumerate(off):
            p = [two(cutline(np.asarray(q["X"][f], float), E, N0, N0 @ ANCHOR + w)) for q, E in zip(on, ed)]
            h = taut(np.concatenate(p), np.zeros(2), np.array([np.linalg.norm(BUCKLE - ANCHOR), 0]))
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]
            way[f, j] = np.stack([np.interp(np.linspace(0, s[-1], n), s, h[:, k]) for k in (0, 1)], 1)
    k5 = np.array([1, 4, 6, 4, 1.0]) / 16
    way = np.moveaxis(np.apply_along_axis(lambda v: np.convolve(np.pad(v, 2, mode="edge"), k5, "valid"), 1, way), 1, 1)      # stiff across, smooth along and in time
    way[:, :, 1:-1] = .25 * way[:, :, :-2] + .5 * way[:, :, 1:-1] + .25 * way[:, :, 2:]
    if F > 4:
        way = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 2, mode="edge"), k5, "valid"), 0, way)
    mid = way.mean((0, 1))
    tn = np.gradient(way, axis=2)
    tn /= np.linalg.norm(tn, axis=3)[..., None] + 1e-12
    nn = np.stack([-tn[..., 1], tn[..., 0]], -1)
    free = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 12, 0, 1)
    lies = ss((mid[:, 1] - .02) / .05) * free                                # in the air it does not sink
    way = way - nn * (SINK * lies)[None, None, :, None]
    P3 = ANCHOR + way[..., :1] * e + way[..., 1:] * up + off[None, :, None, None] * N0
    out3 = nn[..., :1] * e + nn[..., 1:] * up
    deep, over = 0.0, -1.0
    for q, k in zip(on, sel):                                                # the cloth gives way
        X = q["X"] = np.array(q["X"], float)
        for f in range(F):
            i = np.flatnonzero(k & (np.abs(X[f] @ N0 - N0 @ ANCHOR) < .058))
            if not len(i):
                continue
            y = two(X[f, i])
            w = X[f, i] @ N0 - N0 @ ANCHOR
            jm = np.clip(np.rint((w + WIDE) / (2 * WIDE) * (m - 1)), 0, m - 1).astype(int)      # the line of the strap that lies over this point
            c = way[f][jm]
            j = ((y[:, None] - c) ** 2).sum(2).argmin(1)
            nj = nn[f, jm, j]
            h = ((y - c[np.arange(len(y)), j]) * nj).sum(1)
            t = np.maximum(h + .0028, 0) * (h < .030) * (1 - ss((np.abs(w) - WIDE - .006) / .030)) * (lies[j] > 0)
            X[f, i] -= t[:, None] * (out3[f, jm, j])
            u = np.abs(w) < WIDE - .001
            over = max(over, float((h - t)[u & (lies[j] > 0) & (h < .030)].max(initial=-1)))
            deep = max(deep, float(t.max()))
    print(f"belt: {n} x {m}, cloth pressed in by at most {deep * 1000:.0f} mm, highest cloth against the strap {over * 1000:.1f} mm, way {np.linalg.norm(np.diff(mid, axis=0), axis=1).sum():.2f} m", flush=True)
    th = .0012
    A, B_ = P3 + out3 * th, P3 - out3 * th * .2
    X = np.concatenate([A.reshape(F, -1, 3), B_.reshape(F, -1, 3)], 1)
    g = np.arange(m * n).reshape(m, n)
    q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    a = m * n
    rim = [np.stack([l[:-1], l[1:], l[1:] + a, l[:-1] + a], 1) for l in (g[0], g[-1][::-1], g[:, 0][::-1], g[:, -1])]
    Q = np.concatenate([q, q[:, ::-1] + a] + rim)
    c = X[0][Q].mean(1)
    nrm = np.cross(X[0][Q[:, 2]] - X[0][Q[:, 0]], X[0][Q[:, 3]] - X[0][Q[:, 1]])
    if (nrm[:len(q)] * out3[0].reshape(-1, 3)[Q[:len(q), 0]]).sum() < 0:
        Q = Q[:, ::-1]
    from people.props import WALK, part
    col = np.tile([.050, .050, .055], (len(X[0]), 1))
    edge = np.tile(np.repeat(np.isin(np.arange(m), (0, m - 1)), n), 2)
    col[edge] *= 1.5
    return dict(part(X[0], Q, WALK, "nylon", col), X=X.astype("f4"), tag="thing", pid=person.THING)


def finish(as_=ID):
    """cache/crowd2/A/x04.npz, in the axes of the car. 113 pictures, 10 a second, the first one = film second -3"""
    from crowd2 import hands, join
    lifting()
    dressed()
    pick = np.arange(person.PRE, len(special.bones(ID)), 6)
    L, M = special.moved(ID, special.worn(ID), pick)
    t = pick / FPS - T0
    k = lifted(t)
    p = special.wearer(ID)
    base = [np.asarray(q["V"], float) for q in hands.hand_mesh(p, 1, "x04rim")]
    for q in L:                                                              # two fingers of the right hand leave the rim
        if q["tag"] == "hand" and np.mean(np.asarray(q["V"])[:, 0]) > 0 and len(q["V"]) > 500:
            U = np.asarray(q["V"], float)                                    # the skin inside the sleeve is gone: which points of the hand are left?
            at = np.concatenate([((U[a:a + 300, None] - base[0][None]) ** 2).sum(2).argmin(1) for a in range(0, len(U), 300)])
            print("hand:", len(U), "of", len(base[0]), "points, matched within", round(1000 * float(np.abs(U - base[0][at]).max()), 3), "mm", flush=True)
            V = np.stack([np.asarray(hands.hand_mesh(p, 1, f"x04_{int(o * 10)}")[0]["V"], float)[at] for o in OPEN])
            x = np.interp(k, OPEN, np.arange(len(OPEN)))
            a = np.minimum(x.astype(int), len(OPEN) - 2)
            for f in np.flatnonzero(k > 0):
                w = x[f] - a[f]
                q["X"][f] = anim.skin(V[a[f]] * (1 - w) + V[a[f] + 1] * w, q["W"], M[f:f + 1])[0]
            print("fingers lifted in", int((k > 0).sum()), "pictures", flush=True)
    S = body.skeleton(p)
    print("sleeves: edge was", {k_: round(1000 * (v - np.linalg.norm(S[J[k_ + "Hand"]] - S[J[k_ + "ForeArm"]]))) for k_, v in EDGE.items()}, "mm beyond the wrist, pushed back to 12", flush=True)
    L.append(belt(L, len(pick)))
    join.save(as_, P[ID], M, L, 0., False, 10)
    print(as_, "stored:", len(pick), "pictures,", len(L), "pieces,", sum(len(q["V"]) for q in L), "points", flush=True)
    return L


OPEN = (0, .2, .4, .6, .8, 1.0)                                            # steps of the two fingers that leave the rim


def lifting():
    """registers the hand that holds the rim with index and middle finger more and more open"""
    from crowd2 import hands
    rim_kind()
    base = hands.grip("x04rim")[0]
    for k in OPEN:
        q = {n: list(v) for n, v in base.items()}
        for i, w in ((2, 1.0), (3, .86)):
            for n, rest in (("pp", 6), ("mp", 16), ("dp", 8)):
                q[f"{n}{i}"][0] += (rest - q[f"{n}{i}"][0]) * k * w
        hands.KIND[f"x04_{int(k * 10)}"] = dict(pose={n: tuple(v) for n, v in q.items()}, hold=hands.KIND["x04rim"]["hold"])
        hands._c["g", f"x04_{int(k * 10)}"] = hands.KIND[f"x04_{int(k * 10)}"]["pose"], {}


def lifted(t):
    """0 = closed, 1 = the two fingers are off the rim; film seconds"""
    a = lambda b, c, d, e: ss((t - b) / (c - b)) * (1 - ss((t - d) / (e - d)))
    return np.maximum(a(.22, .44, .74, 1.02), .8 * a(4.1, 4.35, 4.6, 4.9))


def wheel_gap(X):
    """distance to rim and spokes (m)"""
    Y = X - WHEEL
    x, y, z = Y[:, 0], Y @ UP, Y @ TO
    g = [np.hypot(np.hypot(x, y) - RIM, z) - TUBE]
    for b, wd in ((8, .017), (172, .017), (270, .020)):                        # as in city/cab.py
        e = np.cos(np.radians(b)) * np.array([1.0, 0, 0]) + np.sin(np.radians(b)) * UP
        p0, p1 = e * .06 - TO * .012, e * .178
        u = np.clip((Y - p0) @ (p1 - p0) / ((p1 - p0) @ (p1 - p0)), 0, 1)
        g.append(np.linalg.norm(Y - p0 - u[:, None] * (p1 - p0), axis=1) - wd * (1 - .38 * u))
    return np.stack(g, 1)


def holds(m, kind="x04rim"):
    """how the fingers lie on the rim: per hand deepest point in the rim, in the spokes (mm), points nearer than 3 mm"""
    from crowd2 import hands
    M, o = special.bones(ID)[m], {}
    for q in (-1, 1):
        h = hands.hand_mesh(P[ID], q, kind)[0]
        X = form.pose(M, np.asarray(h["V"], float), np.asarray(h["W"], float)[:, :23])
        g = wheel_gap(X) * 1000
        o["left" if q < 0 else "right"] = (round(g[:, 0].min(), 1), round(g[:, 1:].min(), 1), int((g[:, 0] < 3).sum()), len(X))
        if "deep" in sys.argv:                                              # which part is in the rim
            i = np.argsort(g[:, 0])[:1]
            V = np.asarray(h["V"], float)[i] - body.skeleton(P[ID])[J[("Left", "Right")[q > 0] + "Hand"]]
            print("   deepest at (along the fingers, thumb side, back) mm", np.round(1000 * np.array([V @ np.array([q * np.cos(body.ARM), 0, -np.sin(body.ARM)]), V[:, 1], V @ np.array([q * np.sin(body.ARM), 0, np.cos(body.ARM)])]).ravel(), 0), hands.grip(kind)[1], flush=True)
    return o


def moving():
    """head and trunk over the seconds he is seen: turn to the right, look down, lean to the right (degrees)"""
    S = body.skeleton(P[ID])
    T, Q = split(special.bones(ID), S)
    for t in np.arange(-1.2, 2.01, .4):
        f = int(round((t + T0) * FPS))
        h, c = T[f, J["Head"]], T[f, J["Spine1"]]
        print(f"   {t:5.1f} s  head turned right {np.degrees(np.arctan2(h[0, 1], h[1, 1])):5.1f}  up {np.degrees(np.arcsin(h[2, 1])):5.1f}  tilt {np.degrees(np.arcsin(h[0, 2])):5.1f}   chest tilt {np.degrees(np.arcsin(c[0, 2])):5.1f}  eyes at {np.round(Q[f, J['Head']] + h @ np.array([0, .09, .10]), 3)}", flush=True)


def car_bits():
    """seat, wheel as simple bodies for the quick look"""
    from people.props import box, ring, tube  # noqa: F401
    R, o = seat_axes()
    L = []
    for lo, hi in BACK:
        v, q = box(lo, hi, .04, .03)
        L.append((v @ R.T + o, q, (.10, .10, .12)))
    v, q = box(*CUSH, .05, .03)
    L.append((v, q, (.10, .10, .12)))
    a = np.linspace(0, 2 * np.pi, 49)[:-1]
    v, q = tube(np.concatenate([WHEEL + RIM * (np.cos(a)[:, None] * np.array([1.0, 0, 0]) + np.sin(a)[:, None] * UP)] * 1 + [(WHEEL + RIM * np.array([1.0, 0, 0]))[None]]), TUBE, 8)
    L.append((v, q, (.05, .05, .05)))
    for g in (8, 172, 270):
        e = np.cos(np.radians(g)) * np.array([1.0, 0, 0]) + np.sin(np.radians(g)) * UP
        v, q = tube([WHEEL + e * .06, WHEEL + e * .178], [.017, .0105], 8)
        L.append((v, q, (.05, .05, .05)))
    return L


if __name__ == "__main__":
    a = sys.argv[1:]
    if ROOT == "/root/worlds":
        from crowd2 import peek
    else:
        import look as peek
    if a[0] == "grip":                                                      # trials of the grip: wrists and elbows at three moments
        pick = [200, 240, 290]
        S = body.skeleton(P[ID])
        for out in (.0, .15, .3):
            for up in (.15, .3, .45):
                for e in (.7, 1.2):
                    M, _ = driving(dict(out=out, up=up, arm=((-e, -.05, -1.0), (e, -.05, -1.0))), pick)
                    T, Q = split(M, S)
                    o = []
                    for n, q in (("Left", -1), ("Right", 1)):
                        d0 = np.array([q * np.cos(body.ARM), 0, -np.sin(body.ARM)])
                        w = np.einsum("fba,fbc->fac", T[:, J[n + "ForeArm"]], T[:, J[n + "Hand"]]) @ d0 @ d0
                        u, v = Q[:, J[n + "ForeArm"]] - Q[:, J[n + "Arm"]], Q[:, J[n + "Hand"]] - Q[:, J[n + "ForeArm"]]
                        el = (u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1)
                        o += [int(np.degrees(np.arccos(w)).max()), int(np.degrees(np.arccos(el)).max()), np.round(Q[1, J[n + "ForeArm"]], 2).tolist()]
                    print(out, up, e, o, flush=True)
    if a[0] == "finish":
        v = a[1] if len(a) > 1 else ""                                       # finish try: file x04try, to compare
        L = finish(ID + v)
        f = 30                                                               # film second 0
        c = np.array([-.37, .12, 0])
        peek.show("sl_x04" + v, [(q["X"][f] - c, q["Q"], np.clip(np.median(q["col"][:, :3], 0) * 2.2 + .05, 0, .8)) for q in L] + [(v - c, q, k) for v, q, k in car_bits()[4:]], yaws=(90, 50, 180, 270), px=900, box=(-.50, .50, .40, 1.45))
    if a[0] == "hands":
        lifting()
        driving()
        print("hands on the wheel (deepest in rim, in spokes mm, points that touch, of):", holds(240), "two fingers lifted:", holds(240, "x04_10"), flush=True)
    if a[0] == "bones":
        print("angles", special.angles(ID), flush=True)
        lifting()
        print("hands on the wheel (deepest in rim, in spokes mm, points that touch, of):", holds(240), "two fingers lifted:", holds(240, "x04_10"), flush=True)
        for m in (180, 240, 300):
            print(m, "against seat and wheel (mm):", touch(m), flush=True)
        moving()
        if "nopic" in a:
            sys.exit()
        L = special.bodies(ID, MID[ID]) + car_bits()
        c = np.array([-.37, .15, 0])
        peek.show("sb_x04", [(v - c, q, k) for v, q, k in L], yaws=(90, 40, 0, 180), px=700, box=(-.55, .55, .30, 1.55))
