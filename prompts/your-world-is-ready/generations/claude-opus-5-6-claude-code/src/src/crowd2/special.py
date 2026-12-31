"""The three special people of the near plaza, from the bones to the coat (wallc):
    x01 carries x01k on his shoulders, x02 sits in the wheelchair, x03 pushes the stroller.
    ./W -p -m 1 -t 4 src/crowd2/special.py bones x01k        bones only: joints, contacts, quick look out/crowd2/sb_<id>.jpg
    ./W -p -m 2 -t 6 src/crowd2/special.py sew x01          clothes, quick look
    special.make(c, plain)                                  what people/person.py may call for these ids: the finished file of the person, same form as join.make
Everything that touches is kept in the frame of the one who carries: hands on shins, hands on the hat, hands on the bar never slide.
Clothes come from the ordinary tailors (clothes, jackets, shoes, hats); sew.Figure is given the other body (or the chair) as something solid, so the cloth gives way."""
import os
import sys
import time

ROOT = os.environ.get("POSE_ROOT", "/root/worlds")                          # POSE_ROOT: small sums about bones on another machine
if ROOT == "/root/worlds":
    sys.path.insert(0, "/root/worlds/cache/people/dev")
    sys.path.insert(1, "/root/worlds/src")
if ROOT == "/root/worlds":
    from woman import env                                                  # numba and scipy live there  # noqa: F401
import numpy as np

from crowd2 import form
from people import anim, body, person
from people.mocap import J, JN

B = body.person
IDS = ("x01", "x02", "x03")
MID = {"x01": 360, "x01k": 360, "x02": 390, "x03": 0}                                 # frame of the take (60 a second, film second = f / 60 - 4) in which the clothes are settled: where they are largest in the film
STANCE = ROOT + "/cache/crowd2/stance_{}.npy"
BLACK, DARK, MIDH, GREYH = (.007, .006, .006), (.016, .010, .007), (.060, .033, .017), (.30, .29, .275)

P = {
    "x01": B(H=1.82, sex=0, w=.20, age=37, seed=201, head="m07", face="calm", gaze=(0, 1, .25), hair="buzz", hairc=BLACK, beard=.5, melanin=.50, top="parka", under=None, bottom="straight jeans", shoes="walking boot", hat="beanie 3", scarf=None,
             hands=("cup", "cup"), load="x01k", colour=(.105, .082, .048), cut=dict(hood="", fur=False, length=.80, collar=.034, cinch=.965, hipease=.19, bend=5e-5, fine=1.5e-5, more=(1.03, 1.055)), cols=dict(top=(.105, .082, .048), bottom=(.030, .040, .066), hat=(.045, .048, .055))),
    "x01k": B(H=1.10, sex=1, w=0, age=5, seed=202, head="k02", face="up", gaze=(0, 1, .24), hair="short", hairc=MIDH, melanin=.14, glove=((.30, .035, .030), "knit"), top="child coat", under=None, bottom="snow trousers", shoes="walking boot", hat="bobble hat", scarf=None,
             hands=("flat", "flat"), load="x01", colour=(.040, .190, .215), cut=dict(length=.78, hipease=.15, ease=.15, scye=.300, sleeve=.085), cols=dict(top=(.040, .190, .215), bottom=(.020, .034, .075), hat=(.52, .47, .36))),
    "x02": B(H=1.66, sex=1, w=.45, age=66, seed=203, head="w08", face="calm", gaze=(0, 1, .12), hair="short", hairc=GREYH, melanin=.30, top="parka", under=None, bottom="straight jeans", shoes="ankle boot", hat="beanie 2", scarf="twice",
             hands=("relaxed", "pole"), glove=((.016, .015, .017), "leather"), load="chair", colour=(.115, .030, .038), cut=dict(hood="", fur=False, length=.72, collar=.050, cinch=None, hipease=.20, ease=.20, long=.004), cols=dict(top=(.115, .030, .038), bottom=(.030, .031, .036), hat=(.38, .34, .27), scarf=(.30, .27, .22))),
    "x03": B(H=1.70, sex=1, w=0, age=34, seed=204, head="w01", face="calm", gaze=(0, 1, -.15), hair="short", hairc=DARK, melanin=.22, top="down jacket", under=None, bottom="slim jeans", shoes="sneaker 2", hat="beanie", scarf="twice",
             hands=("pole", "pole"), cloth="x03:3", colour=(.40, .30, .19), cut=dict(hood="", length=.70, long=-.004), cols=dict(scarf=(.200, .050, .022), top=(.40, .30, .19), bottom=(.020, .024, .036), hat=(.050, .075, .070))),
    "x03k": B(H=.86, sex=0, w=0, age=2, seed=205, head="k02", face="calm", gaze=(0, 1, .2), hair="short", hairc=MIDH, melanin=.2, top=None, under=None, bottom=None, shoes=None, hat="bobble hat", scarf=None, hands=("relaxed", "relaxed"), cols=dict(hat=(.42, .10, .035))),
}
C = {
    "x01": dict(clip=("40_12", 21), head=(-6, 4), quiet=(-5, 3), rest=dict(tilt=0, step=(.05, .06))),
    "x01k": dict(clip=("77_02", 1), head=(-25, 12)),
    "x02": dict(clip=("77_02", 1), head=(-15, -9)),
    "x03": dict(clip="104_19", head=(7, -8), lean=3),
}


# ------------------------------------------------------------------ bones
def split(M, S):
    return M[..., :3].copy(), np.einsum("fjab,jb->fja", M[..., :3], S) + M[..., 3]


def joined(T, Q, S):
    return np.concatenate([T, (Q - np.einsum("fjab,jb->fja", T, S))[..., None]], -1)


def limb(S, T, Q, a, b, c, goal, hint):
    """two bones reach the goal; hint = where elbow or knee points"""
    F = len(T)
    return anim.bend(S, T, Q, a, b, c, np.broadcast_to(goal, (F, 3)).astype(float), np.ones(F), np.broadcast_to(np.asarray(hint, float), (F, 3)))


def wrist(R, hold, at):
    """place of the wrist so that the point `hold` of the hand (fingers, thumb side, back) lies on `at`; R columns = those three directions"""
    return at - R @ hold


def axes3(f, b):
    """hand from the direction of the fingers and of its back: columns fingers, thumb side, back. side is found from the hand itself"""
    f = np.asarray(f, float) / np.linalg.norm(f)
    b = np.asarray(b, float) - f * (np.asarray(b, float) @ f)
    return f, b / np.linalg.norm(b)


def hand(S, T, Q, side, f, b, at, hint, hold=(0, 0, 0), G=None, o=None):
    """arm reaches with the hand: fingers point to f, back of the hand to b, the point `hold` lies on `at`. All given at the middle frame; G (F,3,3), o (F,3), o0: how the thing that is held moves"""
    n = "Left" if side < 0 else "Right"
    f, b = axes3(f, b)
    d0 = np.array([side * np.cos(body.ARM), 0, -np.sin(body.ARM)])
    rest = np.stack([d0, [0, 1.0, 0], [side * np.sin(body.ARM), 0, np.cos(body.ARM)]], 1)
    t = np.cross(b, f) * side                                               # right hand: thumb = back x fingers
    t = t * np.sign(np.linalg.det(np.stack([f, t, b], 1)) * np.linalg.det(rest))
    R = np.stack([f, t, b], 1)
    w = wrist(R, np.asarray(hold, float), np.asarray(at, float))
    F = len(T)
    G = np.repeat(np.eye(3)[None], F, 0) if G is None else G
    move = (lambda x: x[None] + 0 * Q[:, 0]) if o is None else (lambda x: o[0] + np.einsum("fab,b->fa", G, x - o[1]))
    a, e, h = J[n + "Arm"], J[n + "ForeArm"], J[n + "Hand"]
    T, Q = limb(S, T, Q, a, e, h, move(w), np.einsum("fab,b->fa", G, np.asarray(hint, float)))
    T[:, h] = np.einsum("fab,bc->fac", G, R @ rest.T)
    Q[:, h] = Q[:, e] + np.einsum("fab,b->fa", T[:, e], S[h] - S[e])
    return T, Q, float(np.linalg.norm(Q[:, h] - move(w), axis=1).max())


def carrier(M, S, m):
    """how the chest moves against the middle frame: turn (F,3,3), place (F,3), place at the middle"""
    T, Q = split(M, S)
    j = J["Spine1"]
    return T[:, j] @ T[m, j].T, Q[:, j], Q[m, j]


def yawed(T, roll=0.):
    """turn about the vertical that the chest has: +Y of a person who looks the same way. roll = part of the slant of the shoulders that is kept"""
    y = T[:, 1] * (1, 1, 0)
    y /= np.linalg.norm(y)
    x = np.array([y[1], -y[0], 0])
    x = x + np.array([0, 0, 1.0]) * (T[2, 0] * roll)
    x /= np.linalg.norm(x)
    return np.stack([x, y, np.cross(x, y)], 1)


_m = {}
MAKE, SOLID, SITS = {}, {}, {"x01k", "x02"}                               # a further person of another file (cabman.py) enters here


def bones(i):
    """matrices of the whole take (F, 23, 3, 4) in the space of the person who stands on the ground"""
    if i not in _m:
        (dict(x01=pair, x01k=pair, x02=rolling, x03=pushing).get(i) or MAKE[i])()
    return _m[i]


SEAT = dict(root=(-.010, -.186, .123), knee=(.195, .085, .078), ankle=(.108, .223, -.102), lean=3,      # of the child, against the root of his neck: hip joint, knees, ankles
            palm=(.50, .34, .79), fingers=(-.50, .82, -.28), elbow=(.95, .05, -.60))                     # her hands on his hat, seen from the middle of his skull


_b = {}


def standing(i):
    """the man alone, feet on the ground, before his arms go up"""
    from crowd2 import join, shoes
    if i not in _b:
        p, c = P[i], C[i]
        S = body.skeleton(p)
        clip, looped = person.motion(c)
        M, v = anim.solve(p, clip, looped, None, c.get("lean", 0), None, c["head"], rest=c.get("rest"))
        M = join.ground(S, M[:, :23], [dict(q, tint="shoes") for q in shoes.pair(p)], looped, v)[:, :23]
        _b[i] = (quiet(S, M, *c["quiet"]) if c.get("quiet") else M), v
    return _b[i]


def quiet(S, M, nod, turn, k=.7):
    """a head that carries something or has it right behind it moves less and stands straight: k = part of the recording that goes"""
    from people.mocap import mix
    T, Q = split(M, S)
    F = len(T)
    ch = T[:, J["Spine1"]]
    y = ch[:, :, 1] * (1, 1, 0)
    y /= np.linalg.norm(y, axis=1)[:, None]
    z = np.repeat([[0, 0, 1.0]], F, 0)
    U = np.stack([np.cross(y, z), y, z], 2)
    a, b = np.radians(-nod), np.radians(-turn)
    A = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    for n, q in (("Neck", .35), ("Neck1", .65), ("Head", 1.)):
        j = J[n]
        goal = mix(ch, U @ A, np.full(F, q))
        T[:, j] = mix(T[:, j], goal, np.full(F, k))
    for a_, b_ in (("Neck", "Neck1"), ("Neck1", "Head")):
        Q[:, J[b_]] = Q[:, J[a_]] + np.einsum("fab,b->fa", T[:, J[a_]], S[J[b_]] - S[J[a_]])
    return joined(T, Q, S)


def sitting(i, **sit):
    """on a chair or on shoulders: trunk from the recording, hips at (0, 0, 0)"""
    k_ = i + str(sit)
    if k_ not in _b:
        clip, _ = person.motion(C[i])
        M = anim.solve(P[i], clip, False, None, 0, None, C[i]["head"], sit=dict(root=(0, 0, 0), feet=((-.1, .2, -.3), (.1, .2, -.3)), toe=(-20, -14), open=.4, **sit))
        _b[k_] = (M[0] if isinstance(M, tuple) else M)[:, :23]
    return _b[k_]


def pair(s=None, pick=None):
    """s = other numbers for SEAT, pick = only these frames (trials)"""
    s = dict(SEAT, **(s or {}))
    p, m = P["x01"], MID["x01"]
    S = body.skeleton(p)
    M, v = standing("x01")
    Mk = sitting("x01k", lean=s["lean"])
    if pick is not None:
        M, Mk, m = M[pick], Mk[pick], list(pick).index(m)
    G, o, o0 = carrier(M, S, m)
    T, Q = split(M, S)
    Y = yawed(T[m, J["Spine1"]], 1.)
    neck = Q[m, J["Neck"]] + 0
    W = lambda x: neck + Y @ np.asarray(x, float)                            # from the frame of his shoulders to the ground, middle frame
    k = P["x01k"]                                                            # the child
    Sk = body.skeleton(k)
    Tk, Qk = split(Mk, Sk)
    own = Qk - Qk[:, :1]                                                     # the seat itself does not slide
    GY = G @ Y
    Tk = GY[:, None] @ Tk
    Qk = np.einsum("fab,fjb->fja", GY, own) + (o + np.einsum("fab,b->fa", G, W(s["root"]) - o0))[:, None]
    move = lambda x: o + np.einsum("fab,b->fa", G, W(x) - o0)
    ankles, miss = {}, {}
    for q, n in ((-1, "Left"), (1, "Right")):
        h, kn, f, t = (J[n + x] for x in ("UpLeg", "Leg", "Foot", "ToeBase"))
        goal = move(np.array(s["ankle"]) * (q, 1, 1))
        knee = move(np.array(s["knee"]) * (q, 1, 1))
        Tk, Qk = limb(Sk, Tk, Qk, h, kn, f, goal, knee - .5 * (Qk[:, h] + goal))
        a = np.radians((-24, -14)[q > 0])
        R = Y @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])      # boots hang with the toes a little down
        Tk[:, f] = Tk[:, t] = G @ R
        Qk[:, t] = Qk[:, f] + np.einsum("fab,b->fa", Tk[:, f], Sk[t] - Sk[f])
        ankles[q] = (Qk[m, kn].copy(), Qk[m, f].copy())
        miss["foot", q] = float(np.linalg.norm(Qk[:, f] - goal, axis=1).max())
    # his hands round her shins, just above the boots
    from crowd2 import hands
    hc = hands.hold(p, "cup")[0]
    for q in (-1, 1):
        a, b = ankles[q]
        ax = (a - b) / np.linalg.norm(a - b)
        at = b + ax * (.002, .030)[q > 0]
        f = Y @ np.array([-q * .80, .52, -.10]); f = f - ax * (f @ ax)       # fingers come round the shin from outside to the front
        bk = Y @ np.array([q * .55, .83, 0])
        T, Q, miss["his", q] = hand(S, T, Q, q, f, bk, at, Y @ np.array([q * (.85, .60)[q > 0], (-.30, -.12)[q > 0], -1.0]), hc + np.array([.004, 0, .010]), G, (o, o0))
    # her hands on his hat
    jh = J["Head"]
    Gh, oh = T[:, jh] @ T[m, jh].T, Q[:, jh]
    hd = Q[m, jh] + 0
    Yh = yawed(T[m, jh])
    sz = body.head_size(p) / .225
    for q in (-1, 1):
        n = np.array(s["palm"]) * (q, 1, 1)
        n /= np.linalg.norm(n)
        at = hd + Yh @ (np.array([0, .010, .088]) * sz + n * np.array([.091, .108, .128]) * sz)
        f = Yh @ (np.array(s["fingers"]) * (q, 1, 1))
        Tk, Qk, miss["her", q] = hand(Sk, Tk, Qk, q, f, Yh @ n, at, Y @ (np.array(s["elbow"]) * (q, 1, 1)), np.array([.055, 0, -.012]), Gh, (oh, oh[m]))
    R = joined(T, Q, S), joined(Tk, Qk, Sk)
    if pick is not None:
        return R, miss
    _m["x01"], _m["x01k"] = R
    print("hands and feet miss their place by at most (mm):", {k_: round(v_ * 1000, 1) for k_, v_ in miss.items()}, flush=True)


BAR = dict(y=.430, z=1.015, x=.150, r=.0125, slope=.16)                     # push bar of the stroller: how far ahead of the hips, how high, where the hands hold it


def pushing(s=None, pick=None):
    """walks (closed ring), both hands stay on the bar of the stroller"""
    from crowd2 import hands
    s = dict(BAR, **(s or {}))
    p = P["x03"]
    S = body.skeleton(p)
    M, v = standing("x03")
    T, Q = split(M, S)
    hp = hands.hold(p, "pole")[0]
    miss = {}
    for q in (-1, 1):
        at = np.array([q * s["x"], s["y"], s["z"]])
        T, Q, miss["bar", q] = hand(S, T, Q, q, (-q * .10, .86, -.50), (q * .10, .50, .86), at, (q * .62, -.45, -1.0), hp)
    _m["x03"], _m["v"] = joined(T, Q, S), v
    f = Q[:, [J["LeftFoot"], J["RightFoot"]]]
    MID["x03"] = int(np.abs(f[:, 0, 1] - f[:, 1, 1]).argmin())               # the clothes are settled where the feet pass each other
    print("hands miss the bar by at most (mm):", {k_: round(v_ * 1000, 1) for k_, v_ in miss.items()}, "speed", round(v, 3), "m/s, frames", len(M), "settled at", MID["x03"], flush=True)


CH = dict(wheel=(.300, -.130, .305), R=.292, rim=.262, rx=.030, seat=(.215, -.325, .150, .490), back=(-.335, .56, .93), plate=(.315, .490, .118), pad=(.243, .705), front=.300)      # the chair: wheel (x, y, z), its radius, push rim (radius, further out by), seat (half width, back, front, top), back rest (y, from, to), foot plates, arm pads (x, top)


def rolling(s=None, pick=None):
    """sits in the wheelchair, one hand on the push rim, one in the lap, looks up"""
    from crowd2 import hands
    s = dict(dict(root=(0, -.200, .626), lean=-5, feet=(.095, .375, .199), toe=8, lap=(-.075, .140, .688)), **(s or {}))
    p, m = P["x02"], MID["x02"]
    S = body.skeleton(p)
    M = sitting("x02", lean=s["lean"])
    if pick is not None:
        M, m = M[pick], list(pick).index(m)
    T, Q = split(M, S)
    Q = Q - Q[:, :1] + (Q[:, :1] - Q[m, 0]) * .15 + np.asarray(s["root"], float)      # hips hardly move on the cushion
    miss = {}
    for q, n in ((-1, "Left"), (1, "Right")):
        h, kn, f, t = (J[n + x] for x in ("UpLeg", "Leg", "Foot", "ToeBase"))
        goal = np.array(s["feet"]) * (q, 1, 1) + (0, (.0, -.018)[q > 0], 0)
        T, Q = limb(S, T, Q, h, kn, f, goal, np.array([q * (.16, .24)[q > 0], 1.0, .9]))
        miss["foot", q] = float(np.linalg.norm(Q[:, f] - goal, axis=1).max())
        a, b = np.radians(-s["toe"]), np.radians(-q * 7)
        R = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])
        T[:, f] = T[:, t] = R
        Q[:, t] = Q[:, f] + (S[t] - S[f]) @ R.T
    a = np.radians(16)                                                      # place on the push rim, from the top to the front
    x, y, z = CH["wheel"]
    at = np.array([x + CH["rx"], y + CH["rim"] * np.sin(a), z + CH["rim"] * np.cos(a)])
    hp = hands.hold(p, "pole")
    T, Q, miss["rim", 1] = hand(S, T, Q, 1, (.10, .50, -.86), (.90, .02, .42), at, (.75, -.75, -.35), hp[0])
    T, Q, miss["lap", -1] = hand(S, T, Q, -1, (.74, .66, -.10), (-.05, .22, .97), s["lap"], (-.75, -.55, -.60), (.070, 0, -.020))
    R = joined(T, Q, S)
    if pick is not None:
        return R, miss
    _m["x02"] = R
    print("hands and feet miss their place by at most (mm):", {k_: round(v_ * 1000, 1) for k_, v_ in miss.items()}, flush=True)


def chair_solid():
    """the chair for the cloth: rows of body.Prims in the space of the film (bone names choose which cloth touches it)"""
    w, y0, y1, zt = CH["seat"]
    yb, z0, z1 = CH["back"]
    x, y, z = CH["wheel"]
    X = np.array([1.0, 0, 0])
    r = [("Hips", (0, y0 + .02, zt - .050), (0, y1 - .02, zt - .050), X, w, .030, w, .030),
         ("Hips", (0, yb - .02, z0), (0, yb - .02, z1), X, .205, .020, .205, .020)]
    for q in (-1, 1):
        px, pz = CH["pad"]
        r.append(("Hips", (q * px, -.20, pz - .014), (q * px, .10, pz - .014), X, .024, .014, .024, .014))
        r.append(("Hips", (q * (px + .004), -.24, .60), (q * (px + .004), .08, .60), X, .010, .085, .010, .085))
        r.append(("Hips", (q * x, y, z - .02), (q * x, y, z + .02), X, .018, CH["R"] - .02, .018, CH["R"] - .02))
    return [(J[b], np.array(p0, float), np.array(p1, float), u, *q, 5) for b, p0, p1, u, *q in r]


# ------------------------------------------------------------------ what one body is for the clothes of the other
def turned(p, M):
    """capsules of the body as it stands with M: rows with bone 0 in the space of M"""
    out = []
    for r in form.body(p).rows:
        R, o = M[r[0], :, :3], M[r[0], :, 3]
        out.append((r[0], R @ r[1] + o, R @ r[2] + o, R @ r[3], *r[4:]))
    return out


def near(i, j, m=None, Mi=None, Mj=None, far=.04):
    """smallest distance between the bodies of i and j at frame m, for every pair of bones that comes nearer than 4 cm (mm)"""
    m = MID[i] if m is None else m
    A, D = turned(P[i], bones(i)[m] if Mi is None else Mi), turned(P[j], bones(j)[m] if Mj is None else Mj)
    PA = body.Prims(A)
    o = {}
    for r in D:
        d = (r[2] - r[1])
        L = np.linalg.norm(d)
        e3 = d / L if L > 1e-6 else np.array([0, 0, 1.0])
        u = r[3] - e3 * (r[3] @ e3); u /= np.linalg.norm(u); v = np.cross(e3, u)
        t, a, c = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 2 * np.pi, 16, endpoint=False), (0., .6, 1.), indexing="ij")
        ra, rb = r[4] + (r[6] - r[4]) * t, r[5] + (r[7] - r[5]) * t
        X = r[1] + d * t[..., None] + (u * (np.cos(a) * ra)[..., None] + v * (np.sin(a) * rb)[..., None]) * c[..., None]
        x = body.dist(PA, X.reshape(-1, 3))
        k = x.argmin()
        q, w = divmod(k, x.shape[1])
        key = (JN[A[w][0]], JN[r[0]])
        o[key] = min(o.get(key, 9), float(x[q, w]))
    return {k: round(v * 1000) for k, v in sorted(o.items(), key=lambda z: z[1]) if v < far}


def touch(m=None):
    """x02 and the chair (mm): lowest point of seat and thighs over the cushion, back against the rest, arms and legs against pads, guards and wheels, soles over the plates"""
    M = bones("x02")[MID["x02"] if m is None else m]
    V, Q, W = form.mesh(P["x02"], .016)
    X = form.pose(M, V, W)
    w, y0, y1, zt = CH["seat"]
    yb, z0, z1 = CH["back"]
    b = W.argmax(1)
    o = {}
    k = (np.abs(X[:, 0]) < w) & (X[:, 1] > y0) & (X[:, 1] < y1) & np.isin(b, [J[n] for n in ("Hips", "LowerBack", "LeftUpLeg", "RightUpLeg")])
    o["seat"] = 1000 * (X[k, 2].min() - zt)
    k = (np.abs(X[:, 0]) < .2) & (X[:, 2] > z0) & (X[:, 2] < z1) & np.isin(b, [J[n] for n in ("Hips", "LowerBack", "Spine", "Spine1")])
    o["back"] = 1000 * (X[k, 1].min() - yb)
    P_ = body.Prims(chair_solid()[2:])
    d = body.dist(P_, X).min(1)
    for n in ("LeftUpLeg", "RightUpLeg", "LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "Hips"):
        k = b == J[n]
        if k.any():
            o[n] = 1000 * d[k].min()
    k = np.isin(b, [J["LeftUpLeg"], J["LeftLeg"]])
    lap = X[(X[:, 1] > .0) & (X[:, 1] < .2) & (np.abs(X[:, 0] + .08) < .03) & np.isin(b, [J["LeftUpLeg"]])]
    o["top of the left thigh z"] = 1000 * lap[:, 2].max() if len(lap) else -1
    from crowd2 import shoes
    z = [[], []]
    for q in shoes.pair(P["x02"]):
        x = form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float)[:, :23])
        z[int(np.asarray(q["V"])[:, 0].mean() > 0)].append(x[:, 2].min())
    o["soles"] = [round(1000 * (min(v) - CH["plate"][2])) for v in z]
    return {k: (round(v) if not isinstance(v, list) else v) for k, v in o.items()}


def angles(i):
    """bend of elbows and knees, turn of the wrist against the forearm (degrees), least and most over the take"""
    S = body.skeleton(P[i])
    T, Q = split(bones(i), S)
    r = {}
    for n in ("Left", "Right"):
        for a, b, c in (("Arm", "ForeArm", "Hand"), ("UpLeg", "Leg", "Foot")):
            u, v = Q[:, J[n + b]] - Q[:, J[n + a]], Q[:, J[n + c]] - Q[:, J[n + b]]
            w = np.degrees(np.arccos(np.clip((u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1), -1, 1)))
            r[n[0] + b] = (int(w.min()), int(w.max()))
        R = np.einsum("fba,fbc->fac", T[:, J[n + "ForeArm"]], T[:, J[n + "Hand"]])
        d0 = np.array([(-1 if n == "Left" else 1) * np.cos(body.ARM), 0, -np.sin(body.ARM)])
        r[n[0] + "wrist"] = int(np.degrees(np.arccos(np.clip(R @ d0 @ d0, -1, 1))).max())
    return r


# ------------------------------------------------------------------ clothes that know the other body
OTHER = {"x01": "x01k", "x01k": "x01", "x02": "chair"}
SAFE = {"x01": dict(LeftUpLeg=.004, RightUpLeg=.004, LeftLeg=.004, RightLeg=.004, Hips=.004, LowerBack=.004),                     # on the man lie: these parts of the child, so much thicker (cloth between)
        "x01k": dict(Neck=.010, Neck1=.010, Head=.014, Spine1=.010, LeftShoulder=.010, RightShoulder=.010, LeftArm=.010, RightArm=.010)}
FROM = {"x01": (0, -.30, .50), "x01k": (0, .45, -.45), "x02": (0, -.50, -.30)}                       # where the other one comes from while the cloth is being settled


def shifted(i):
    """from where somebody is in the film to where the cloth is settled: hips where they are in the rest pose (the child), only over the origin (who stands)"""
    M, S = bones(i)[MID[i]], body.skeleton(P[i])
    q = M[0, :, :3] @ S[0] + M[0, :, 3]
    return S[0] - q if i in SITS else -q * (1, 1, 0)


def stances(who):
    """stance files for the tailors (my own seeds), written only when the bones have changed; the pair always together"""
    out = {}
    for i in (("x01", "x01k") if who[:3] == "x01" else (who,)):
        M = bones(i)[MID[i]].copy()
        M[:, :, 3] += shifted(i)
        f = STANCE.format(P[i]["seed"])
        if not os.path.exists(f) or np.abs(np.load(f) - M).max() > 2e-4:
            np.save(f, M)
            print("stance of", i, "is new", flush=True)
        form._st.pop(P[i]["seed"], None)
        out[i] = M
    return out


def solid(i):
    """capsules of the other one (or of the chair) round i, where i settles the cloth: rows of body.Prims"""
    o = OTHER[i]
    d = shifted(i)
    if o == "chair" or o in SOLID:
        return [(r[0], r[1] + d, r[2] + d, *r[3:]) for r in (chair_solid if o == "chair" else SOLID[o])()]
    out = []
    for r in turned(P[o], bones(o)[MID[o]]):
        n = JN[r[0]]
        g = SAFE[i].get(n)
        if g is None:
            continue
        side = "Left" if n.startswith("Left") else "Right" if n.startswith("Right") else None
        for b in ([side + "Shoulder"] if side else ["Hips", "LeftShoulder", "RightShoulder"] if n == "Head" else ["Hips"]):         # which cloth touches it is chosen by the name of the bone (jackets.arms_only)
            out.append((J[b], r[1] + d, r[2] + d, r[3], *(q + g for q in r[4:8]), r[8]))
    return out


SNOW = dict(seat=.150, knee=.530, hem=.370, waist=.640, crease=False, rho=.30, bend=5.0e-5, floor=.020, extra=.060, shear=12)
_plain = None


_mine = None


def fitted(on=True):
    """sew.Figure with the other body in it, for everybody who has p["load"]; only inside this program"""
    global _plain, _mine
    from crowd2 import legs, sew
    legs.KIND.setdefault("snow trousers", SNOW)
    if _plain is not None:
        sew.Figure = _mine if on else _plain                                 # who has nobody beside keeps the plain one (its garments are read again for the walk)
        return
    _plain = sew.Figure

    class Figure(_plain):
        def __init__(s, p, extra=(), feet=True):
            super().__init__(p, extra, feet)
            s.n0 = len(s.b)
            s.own = (s.b, s.p0, s.d, s.L, s.u, s.v, s.r)
            s.off = None
            if p.get("load"):
                i = p["load"].split(":")[0]
                E = body.Prims(solid(i))
                b, p0, d, L, u, v, r, g = E.arrays()
                s.more = (p0, d, L, u, v, r)
                s.off = np.array(FROM[i], float)
                s.b, s.g = np.concatenate([s.b, b]), np.concatenate([s.g, g])
                s.p0, s.d, s.L, s.u, s.v, s.r = [np.concatenate([x, y]) for x, y in zip(s.own[1:], s.more)]

        def __reduce__(s):                                                   # the tailors keep their steps in files; nobody needs this from there
            return dict, ()

        def at(s, t):
            if s.off is None:
                return super().at(t)
            M = form.stand(s.p, t)
            b, p0, d, L, u, v, r = s.own
            R, o = M[b, :, :3], M[b, :, 3]
            f = lambda x: np.einsum("kab,kb->ka", R, x)
            s.M = M
            k = np.clip((t - .55) / .45, 0, 1)
            k = s.off * (1 - k * k * (3 - 2 * k))
            q = s.more
            return np.concatenate([f(p0) + o, q[0] + k]), np.concatenate([f(d), q[1]]), np.concatenate([L, q[2]]), np.concatenate([f(u), q[3]]), np.concatenate([f(v), q[4]]), np.concatenate([r, q[5]])
    _mine = Figure
    sew.Figure = _mine if on else _plain


def tag(i):
    """what the cloth of i depends on besides i"""
    import hashlib
    return i + ":" + hashlib.md5(b"".join(np.round(np.array([np.r_[r[1], r[2], r[4:8]] for r in solid(i)]), 3).tobytes() for _ in "1") + (str(FROM[i]) + (str(SNOW) if P[i]["bottom"] == "snow trousers" else "")).encode()).hexdigest()[:8]


def wearer(i):
    """the person for the tailors: known to them by its id; the other body is part of the key of every garment"""
    from crowd2 import cast2
    p = dict(P[i])
    if i in OTHER:
        t = tag(i)
        p.update(load=t, cloth=t, cut=dict(p.get("cut") or {}, load=t))
    cast2.CAST[i] = p
    return p


def plaid(p2, w):
    """woven squares: bottle green and navy with a cream and a rust line, one width of cloth is 24 cm"""
    base = np.array([.020, .050, .040])
    c = np.tile(base, (len(p2), 1))
    for k in (0, 1):
        u = np.mod(p2[:, k] - (w / 2 if k == 0 else 0), .24)
        t = lambda a, b: (np.clip((u - a) / .008, 0, 1) * np.clip((b - u) / .008, 0, 1))[:, None]
        for (a, b), col in (((.02, .10), (.012, .016, .040)), ((.135, .160), (.34, .29, .20)), ((.195, .215), (.16, .034, .016))):
            c = c * (1 - .5 * t(a, b)) + np.array(col) * .5 * t(a, b)
    return c


def blanket(p, L, width=.62, long_=.64, h=.0125, th=.006):
    """lies over the knees: a square of wool that falls from the belly over the thighs, down the shins and between leg and wheel"""
    import hashlib
    from crowd2 import clothes, knit, sew
    from crowd2.sew import Cut, line
    M = stances("x02")["x02"]
    low = knit.surface([dict(V=q["V"], W=np.asarray(q["W"], float)[:, :23], Q=q["Q"]) for q in L if q["tag"] == "clothes" and (q.get("tint") == "bottom" or q["mat"].startswith("jackets_")) and len(q["V"]) > 350], M)
    f = "special_blanket_" + hashlib.md5(np.round(low["X"], 4).tobytes() + repr((width, long_, h, th, "v3")).encode()).hexdigest()[:8]
    if os.path.exists(f"{clothes.DIR}/{f}.npz"):
        return clothes.load(f)
    fig = sew.Figure(p)
    geo = fig.at(1.0)
    # its place at the beginning: a sheet over the lap, one hand above the highest point; the hand that will lie on it is not there yet
    X = low["X"]
    hip = (M[0, :, :3] @ body.skeleton(p)[0] + M[0, :, 3])
    leg = np.concatenate([form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float)[:, :23]) for q in L if q["tag"] == "clothes" and q.get("tint") == "bottom"])
    y0 = hip[1] + .262
    lap = leg[(np.abs(leg[:, 0] - hip[0]) < .2) & (leg[:, 1] > y0) & (leg[:, 1] < hip[1] + .5)]
    z0 = np.percentile(lap[:, 2], 99.5) + .020
    C = Cut(h, 11)
    C.piece("S", dict(a=line((0, 0), (width, 0), 60), r=line((width, 0), (width, long_), 60), e=line((width, long_), (0, long_), 60), l=line((0, long_), (0, 0), 60)))
    rg = np.random.default_rng(3)
    f1, f2 = rg.uniform(0, 6, 2)

    def pl(q):
        u, v = q[:, 0] - width / 2, q[:, 1]
        return np.stack([hip[0] + .015 + u * .97 + .05 * v, y0 + v * .985, z0 + .006 * np.sin(u * 14 + f1) + .005 * np.sin(v * 11 + f2 + u * 3)], 1), np.tile([0, 0, 1.0], (len(q), 1))
    S = C.make({"S": pl})
    B_ = sew.build(S, rho=.46, bend=2.2e-5, stretch=2.5e-4, shear=4)
    ed = np.unique(S["edge"][("S", "a")])
    ed = ed[np.abs(S["X0"][ed, 0] - hip[0]) < .16]                          # held softly at the belly
    bone = np.array([JN[b] for b in fig.b])
    legs_ = np.flatnonzero(~np.array(["Arm" in b or "Hand" in b for b in bone]))
    R = sew.settle(S, B_, fig, under=[dict(X=X, T=low["T"], gap=.005)], T=(.05, .05, 2.2), dt=1 / 1500., name="blanket", gap=.006, still=dict(pin=ed, at=S["X0"][ed] - (0, 0, .012), k=.004), mu=.7, classes=[(np.arange(S["n"]), legs_)])
    d_, k = sew.cKDTree(X).query(R["X"], k=6)
    W = low["W"][k].mean(1)
    for n in ("Left", "Right"):
        for b in ("Arm", "ForeArm", "Hand", "Shoulder"):
            W[:, J["Hips"]] += W[:, J[n + b]]
            W[:, J[n + b]] = 0
    for _ in range(20):
        W = .5 * W + .5 * body.lap(W, B_["E"])
    R["W"] = W / W.sum(1, keepdims=True)
    N = sew.normals(R["X"], S["tri"])
    R["X"] = R["X"] + N * th * .5
    R["V"] = form.unpose(M, R["X"], R["W"])
    fr = []
    for e in "ae":                                                          # fringe
        ed = S["edge"][("S", e)]
        x_ = R["X"][ed] - N[ed] * th * .5
        for a in np.linspace(0, len(ed) - 1, int(width / .0085)):
            i = min(int(a), len(ed) - 2)
            x = x_[i] * (1 - a + i) + x_[i + 1] * (a - i)
            out = np.array([0, .35, -.94]) if e == "e" else np.array([0, -.75, -.1])
            y = x + out * (np.linspace(0, 1, 4) * rg.uniform(.040, .052))[:, None] + np.cumsum(np.r_[np.zeros((1, 3)), rg.normal(0, .004, (3, 3))], 0) * .5
            if e == "a":
                continue                                                    # this end is tucked in at the belly
            fr.append(sew.tube(y, np.array([.0018, .0026, .0022, .0009]), np.repeat(R["W"][ed[i]][None], 4, 0), 4))
    sh = sew.shell(S, R)
    fringe = sew.join_pieces([dict(q, V=q["X"]) for q in fr])
    fringe["seam"] = np.full(len(fringe["X"]), .04)
    parts = [sh, sew.border(R["X"], S["tri"], N, R["W"], th=th, width=.028, round_=.75), fringe]
    P2 = np.zeros((S["n"], 2)); P2[S["weld"]] = S["p2"]
    tr = sew.cKDTree(R["X"])
    out = []
    for q in parts:
        q = clothes.rest(q if "V" in q else dict(q, V=q["X"]), M)
        p2 = P2[tr.query(q["X"])[1]]
        o = clothes.piece(q, (.1, .1, .1), "clothes_scarf", None)
        o["col"][:, :3] = plaid(p2, width)
        out.append(o)
    clothes.save(f, out)
    return clothes.load(f)


def worn(i):
    """everything i is and wears, in the rest pose, with weights for 26 bones and colours: list of pieces"""
    from crowd2 import join
    fitted(i in OTHER)
    stances(i)
    p = wearer(i)
    from crowd2 import clothes
    L = join.pieces(p, dict(id=i, clip=("x", 0)))
    n = 0
    for k, q in enumerate(L):
        if q["tag"] == "clothes":
            q["k"], n = n, n + 1                                            # its number in clothes.dress(p)
        elif q["tag"] in ("head", "hand") and q.get("tint") == "skin":
            L[k] = dict(clothes.hide(p, q), tag=q["tag"])                   # nothing of the skin stays inside the clothes
    B_ = form.body(p)
    for q in L:
        q["V"], q["Q"] = np.asarray(q["V"], float), np.asarray(q["Q"], int)
        if q["Q"].shape[1] == 3:
            q["Q"] = np.concatenate([q["Q"], q["Q"][:, 2:]], 1)
        if q.get("W") is None:
            q["W"] = body.weights(B_, q["V"])
        W = np.asarray(q["W"], float)
        q["W"] = np.concatenate([W, np.zeros((len(W), 26 - W.shape[1]))], 1) if W.shape[1] < 26 else W
        col = np.asarray(q["col"], float)
        col = np.broadcast_to(col, (len(q["V"]), col.shape[-1])).copy()
        q["col"] = col if col.shape[1] == 4 else np.concatenate([col, np.zeros((len(col), 1))], 1)
        q.setdefault("uv", None)
        q["pid"] = join.PID.get(q.get("tint"), join.FIX)
    join.dyed(L, p)
    for q in L:
        if p["bottom"] == "snow trousers" and q.get("tint") == "bottom":
            q["mat"] = "jackets_matte"
        q["who"] = i
    if i == "x02":
        for q in blanket(p, L):
            q.update(tag="clothes", pid=join.FIX, who=i)
            W = np.asarray(q["W"], float)
            q["W"] = np.concatenate([W, np.zeros((len(W), 26 - W.shape[1]))], 1)
            L.append(q)
    return [q for q in L if q.get("show", True) is not False]


def moved(i, L, pick):
    """places of all pieces at these frames of the take: (frames, points, 3)"""
    S = body.skeleton(P[i])
    Z = np.concatenate([stances(i)[i], np.tile(np.eye(3, 4), (3, 1, 1))])
    M = person.extra(bones(i)[pick], P[i], S)
    four = lambda A: np.concatenate([A, np.broadcast_to([0, 0, 0, 1.0], A.shape[:-2] + (1, 4))], -2)
    MZ = (four(M) @ np.linalg.inv(four(Z)))[:, :, :3]
    Y = None
    if i == "x03":                                                          # who walks: coat and trousers swing (workshop of clothes)
        from crowd2 import clothes
        fitted(False)
        Y = clothes.walk(wearer(i), bones(i), _m["v"], True, None)
    for q in L:
        if q["tag"] == "clothes" and Y is not None and Y[q["k"]] is not None:
            q["X"] = np.asarray(Y[q["k"]], "f4")[pick]
        elif q["tag"] == "clothes":
            q["X"] = anim.skin(anim.skin(q["V"], q["W"], Z[None])[0], q["W"], MZ)
        else:
            q["X"] = anim.skin(q["V"], q["W"], M)
    return L, M


def finish(i):
    """the finished file cache/crowd2/A/<i>.npz: join.save, the form people/ asked for. 113 pictures, 10 a second, the first one = film second -3"""
    from crowd2 import join
    pick = np.arange(person.PRE, len(bones(i)), 6) if i != "x03" else np.arange(len(bones(i)))
    L, M = moved(i, worn(i), pick)
    hair = None
    if i == "x01":                                                         # both in one file; the single hairs are those of the child, his are cropped under the hat
        L2, M2 = moved("x01k", worn("x01k"), pick)
        L += L2
        M = M.copy()
        M[:, join.HB] = M2[:, join.HB]
        hair = join.strands(wearer("x01k"))
    if i == "x02":
        for q in chair():
            L.append(dict(q, X=np.repeat(q["V"][None].astype("f4"), len(pick), 0), tag="thing"))
    if i == "x03":
        for q in stroller(len(pick), _m["v"]) + rider():
            L.append(dict(q, X=rolled(q, len(pick)), tag="thing"))
    walks = i == "x03"
    join.save(i, P[i], M, L, _m["v"] if walks else 0., walks, 60 if walks else 10, hair=hair)
    print(i, "stored:", len(pick), "pictures,", len(L), "pieces,", sum(len(q["V"]) for q in L), "points", flush=True)


# ------------------------------------------------------------------ things
def chair():
    """a wheelchair with cushion, side guards, spokes, brakes: everything stands in the space of the film"""
    from people.props import WALK, box, part, ring, tube
    out = []
    A = lambda vq, mat, col: out.append(part(vq[0], vq[1], WALK, mat, col))
    FR, ST, BK = (.030, .032, .037), (.50, .50, .51), (.013, .013, .014)
    x0, y, z = CH["wheel"]
    w, y0, y1, zt = CH["seat"]
    yb, z0, z1 = CH["back"]
    fz = CH["plate"]
    for s in (-1, 1):
        x = s * x0
        A(ring((x, y, z), CH["R"], .013, n=56, k=9), "rubber", (.016, .016, .017))
        A(ring((x, y, z), CH["R"] - .017, .0085, n=56, k=7), "metal", (.20, .20, .21))
        A(ring((x + s * CH["rx"], y, z), CH["rim"], .0095, n=56, k=8), "metal", ST)
        for i in range(6):
            a = (i + .25) / 6 * 2 * np.pi
            A(tube([(x + s * .008, y + (CH["rim"] + .004) * np.cos(a), z + (CH["rim"] + .004) * np.sin(a)), (x + s * CH["rx"], y + CH["rim"] * np.cos(a), z + CH["rim"] * np.sin(a))], .0045, 6), "metal", (.3, .3, .31))
        for i in range(28):                                                 # spokes cross
            a = i / 28 * 2 * np.pi
            b = a + (.42 if i % 2 else -.42)
            e = s * (.022 if i % 4 < 2 else -.016)
            A(tube([(x + e, y + .026 * np.cos(b), z + .026 * np.sin(b)), (x, y + (CH["R"] - .02) * np.cos(a), z + (CH["R"] - .02) * np.sin(a))], .0012, 4), "metal", (.42, .42, .43))
        A(tube([(x - s * .030, y, z), (x + s * .026, y, z)], .026, 14), "metal", (.24, .24, .25))
        A(tube([(x + s * .026, y, z), (x + s * .034, y, z)], .012, 10), "metal", (.5, .5, .5))
        k = s * (w + .024)                                                    # frame: back tube with handle, seat tube down to the foot plate, lower tube
        A(tube([(k, yb - .012, .20), (k, yb - .012, .52), (k, yb - .016, z1 - .03), (k, yb - .030, z1 + .025), (k, yb - .062, z1 + .044), (k, yb - .10, z1 + .046)], .0125, 10), "metal", FR)
        A(tube([(k, yb - .058, z1 + .043), (k, yb - .085, z1 + .046), (k, yb - .165, z1 + .046), (k, yb - .172, z1 + .046)], [.0165, .0175, .0175, .013], 12), "rubber", BK)
        A(tube([(k, yb - .012, zt - .062), (k, .0, zt - .060), (k, y1 + .02, zt - .062), (k, y1 + .085, zt - .10), (k * .97, y1 + .15, .30), (k * .93, fz[0] - .015, .17), (k * .90, fz[0] + .02, fz[2] - .016)], .0125, 10), "metal", FR)
        A(tube([(k, yb - .012, .215), (k, .10, .205), (k, CH["front"], .205), (k, y1 + .12, .34)], .0115, 8), "metal", FR)
        A(tube([(k, y, .21), (k, y, zt - .06)], .011, 8), "metal", FR)
        A(tube([(k, y, z), (x - s * .02, y, z)], .012, 8), "metal", (.3, .3, .3))
        cx = s * .236                                                        # small wheel in its fork
        A(ring((cx, CH["front"] - .035, .066), .052, .0145, n=30, k=8), "rubber", (.022, .022, .023))
        A(tube([(cx - .012, CH["front"] - .035, .066), (cx + .012, CH["front"] - .035, .066)], .040, 16), "plastic", (.10, .10, .105))
        for e in (-.021, .021):
            A(tube([(cx + e, CH["front"] - .035, .066), (cx + e * .9, CH["front"] - .012, .13), (cx + e * .5, CH["front"], .155)], .006, 6), "metal", (.3, .3, .31))
        A(tube([(cx, CH["front"], .148), (cx, CH["front"], .222)], .015, 10), "metal", FR)
        A(box((k - .003, -.27, zt - .055), (k + .003, .10, .655), .003, .012), "plastic", (.020, .021, .024))                       # guard that keeps the coat off the wheel
        px, pz = CH["pad"]
        A(tube([(k, -.24, zt - .06), (k, -.24, pz - .035), (s * px, -.21, pz - .022), (s * px, .07, pz - .022), (k, .105, pz - .035), (k, .105, zt - .06)], .010, 8), "metal", FR)
        A(box((s * px - .023, -.215, pz - .024), (s * px + .023, .095, pz), .009, .010, soft=.001), "plastic", BK)
        A(box((s * .115 - .078, fz[0], fz[2] - .014), (s * .115 + .078, fz[1], fz[2]), .006, .012), "plastic", (.022, .022, .024))
        A(tube([(k, y1 + .01, zt - .075), (s * (x0 - .012), y1 + .012, zt - .045), (s * (x0 + .004), y1 + .030, zt + .025)], .006, 6), "metal", (.3, .3, .31))     # brake
        A(tube([(s * (x0 + .004), y1 + .024, zt + .010), (s * (x0 + .006), y1 + .040, zt + .062)], .011, 8), "plastic", (.09, .010, .010))
    A(tube([(-w - .024, .02, .21), (w + .024, -.02, zt - .065)], .010, 8), "metal", FR)                                              # cross under the seat
    A(tube([(w + .024, .02, .21), (-w - .024, -.02, zt - .065)], .010, 8), "metal", FR)
    A(box((-w - .015, y0, zt - .064), (w + .015, y1 + .01, zt - .054), .004, .012), "nylon", (.012, .012, .014))
    A(box((-w, y0 + .005, zt - .052), (w, y1, zt - .004), .018, .015, soft=.002, puff=.004), "nylon", (.016, .017, .022))             # cushion
    n, k = 25, 19                                                           # back of cloth, hangs a little through between the tubes
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, k), indexing="ij")
    X = U * (w + .022)
    sag = (1 - U ** 2) * (.030 + .012 * np.sin(np.pi * V)) + .0022 * np.sin(V * 40 + U * 3) * (1 - U ** 2)
    F = np.stack([X, yb - .004 - sag, z0 - .02 + V * (z1 - z0 - .01)], -1)
    G = F + np.array([0, .012, 0]) * np.clip((1 - U ** 2) * 6, .1, 1)[..., None]
    q = np.arange(n * k).reshape(n, k)
    q = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
    A((np.concatenate([F.reshape(-1, 3), G.reshape(-1, 3)]), np.concatenate([q, q[:, ::-1] + n * k])), "nylon", (.016, .017, .022))
    for v in (.05, .95):                                                     # seams of the back
        j = int(v * (k - 1))
        A(tube(F[:, j] - (0, .002, 0), .0026, 5), "nylon", (.028, .029, .034))
    for q in out:
        q.setdefault("pid", person.THING)
    return out


WH = dict(back=(.560, .135, .285), front=(1.150, .098, .205))               # wheels of the stroller: y of the axle, radius, x


def stroller(F, v):
    """push chair for one small child: frame, four turning wheels, seat, hood, foot muff, basket; clear rain cover over it. The turning wheels have q["spin"] = (axle, angle for every picture)"""
    from people.props import WALK, box, part, ring, tube
    out = []
    A = lambda vq, mat, col, **k: out.append(dict(part(vq[0], vq[1], WALK, mat, col), pid=person.THING, **k))
    FR, CL, CL2 = (.045, .046, .050), (.050, .062, .066), (.018, .021, .024)
    by, bz, br = BAR["y"], BAR["z"], BAR["r"]
    (wy, wr, wx), (fy, fr, fx) = WH["back"], WH["front"]
    hinge = (by + .33, .60)
    for s in (-1, 1):
        x = s * .245
        A(tube([(s * .19, by, bz), (s * .225, by + .006, bz - .004), (x, by + .035, bz - .030), (x, by + .10, bz - .11), (x, hinge[0], hinge[1]), (x, fy - .16, .27), (s * .20, fy - .02, .215)], .0125, 10), "metal", FR)
        A(tube([(x, hinge[0] - .02, hinge[1] + .02), (x + s * .004, wy + .10, .36), (s * (wx - .030), wy, wr)], .0125, 10), "metal", FR)
        A(tube([(x + s * .003, wy + .055, .27), (x, fy - .22, .315)], .010, 8), "metal", FR)
        A(tube([(x - s * .012, hinge[0], hinge[1]), (x + s * .018, hinge[0], hinge[1])], .030, 16), "plastic", (.016, .016, .017))
        d = v / 60 * F                                                       # way of one ring; the wheel turns by a whole number of its spokes, so the ring closes
        for (y, r, xx), n in ((WH["back"], 5), (WH["front"], 5)):
            for e in ((0,) if y == wy else (-.026, .026)):
                k = max(1, round(d / r / (2 * np.pi / n)))
                spin = dict(spin=((y, r), -k * (2 * np.pi / n) * np.arange(F) / F))
                X = s * xx + e
                w = .019 if y == wy else .013
                A(ring((X, y, r), r - w, w, n=40, k=9), "rubber", (.020, .020, .021), **spin)
                A(ring((X, y, r), r - 2 * w - .004, .007, n=32, k=7), "plastic", (.18, .18, .185), **spin)
                A(tube([(X - .018, y, r), (X + .018, y, r)], .022, 14), "plastic", (.10, .10, .105), **spin)
                for i in range(n):
                    a = 2 * np.pi * i / n + .3
                    A(tube([(X, y + .018 * np.cos(a), r + .018 * np.sin(a)), (X, y + (r - 2 * w) * np.cos(a), r + (r - 2 * w) * np.sin(a))], [.0095, .0065], 7), "plastic", (.18, .18, .185), **spin)
        A(tube([(s * .20, fy - .02, .222), (s * fx, fy - .004, .225), (s * fx, fy, .200)], .013, 10), "metal", FR)
        A(tube([(s * fx, fy, .200), (s * fx, fy, fr)], .010, 8), "metal", FR)
    A(tube([(-wx + .02, wy, wr), (wx - .02, wy, wr)], .010, 8), "metal", FR)
    A(tube([(-.19, fy - .02, .215), (.19, fy - .02, .215)], .011, 8), "metal", FR)
    n = 13                                                                   # bar with a sleeve of foam
    A(tube([(q, by, bz) for q in np.linspace(-.20, .20, n)], br, 12), "rubber", (.014, .014, .015))
    # seat: a trough of cloth, back leaning, sides up; everything along one line in the middle
    m = np.array([(by + .245, .905), (by + .275, .80), (by + .325, .66), (by + .385, .520), (by + .44, .470), (by + .54, .478), (by + .640, .490), (by + .685, .440), (by + .715, .330), (by + .760, .285)])
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]
    t = np.linspace(0, s_[-1], 44)
    from scipy.interpolate import PchipInterpolator
    L_ = np.stack([PchipInterpolator(s_, m[:, k])(t) for k in (0, 1)], 1)
    d = np.gradient(L_, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    nn = np.stack([-d[:, 1], d[:, 0]], 1) * np.sign((np.stack([-d[:, 1], d[:, 0]], 1) @ np.array([.7, .7])).sum())
    u = np.linspace(-1, 1, 25)
    up = np.interp(t / s_[-1], [0, .1, .35, .6, .75, 1], [.06, .12, .16, .17, .10, .05])[:, None] * np.clip((np.abs(u) - .62) / .38, 0, 1)[None] ** 1.6
    wv = .0025 * np.sin(t * 60)[:, None] * (1 - u ** 2)[None]
    X = np.stack([np.tile(u * .215, (44, 1)) * (1 + .03 * up / .16), L_[:, :1] + nn[:, :1] * (up + wv), L_[:, 1:] + nn[:, 1:] * (up + wv)], -1)
    i = np.arange(44 * 25).reshape(44, 25)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    X2 = X - np.concatenate([np.zeros((44, 25, 1)), np.repeat(nn[:, None], 25, 1)], -1) * .012
    A((np.concatenate([X.reshape(-1, 3), X2.reshape(-1, 3)]), np.concatenate([q, q[:, ::-1] + 44 * 25])), "nylon", CL2)
    # hood: ribs of cloth from the hinge at the back
    a = np.linspace(-.30, 1.62, 30)
    X_ = np.linspace(-1, 1, 21)
    c = np.array([by + .335, .800])
    rib = .010 * np.abs(np.sin(np.linspace(0, 1, 30) * np.pi * 3))[:, None]
    g = (1 - np.abs(X_) ** 3.2) ** .36
    r = (.300 - .010 * np.abs(np.sin(np.linspace(0, 1, 30) * np.pi * 3)))[:, None] * (.42 + .58 * g[None])
    H = np.stack([np.tile(X_ * .232, (30, 1)), c[0] - r * np.cos(a)[:, None] * .98, c[1] + r * np.sin(a)[:, None] * .98 + .012], -1)
    i = np.arange(30 * 21).reshape(30, 21)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    H2 = c[None, None] * 0 if False else H * 1.0
    H2[..., 1:] = c + (H[..., 1:] - c) * .975
    A((np.concatenate([H.reshape(-1, 3), H2.reshape(-1, 3)]), np.concatenate([q, q[:, ::-1] + 30 * 21])), "nylon", CL)
    A(tube(H[-1], .0055, 6), "nylon", CL2)
    # foot muff: quilted bag from the chest of the child down to the feet
    P_ = body.Prims()
    P_.add(0, (0, by + .485, .640), (0, by + .625, .585), (.165, .080), (.165, .070)); P_.add(0, (0, by + .615, .580), (0, by + .725, .425), (.165, .066), (.140, .046))
    f = lambda Y: body.fld(P_, .03)(Y) - .006 * np.abs(np.sin((Y[:, 1] - Y[:, 2]) * np.pi / .095)) ** .6
    V, Q = body.nets(f, (-.22, by + .30, .26), (.22, by + .88, .76), .013, 2)
    A((V, Q), "nylon", (.16, .045, .030))
    # basket with a shopping bag's worth of things
    A(box((-.195, wy + .02, .200), (.195, fy - .19, .300), .03, .018, soft=.006, puff=.008), "nylon", CL2)
    A(box((-.13, wy + .06, .270), (.10, wy + .30, .355), .035, .016, soft=.010, puff=.012), "nylon", (.20, .17, .12))
    # rain cover: thin clear foil from the edge of the hood over the feet, a little loose
    e = np.array([(by + .02, .885), (by + .08, 1.03), (by + .20, 1.118), (by + .335, 1.130), (by + .50, 1.075), (by + .640, .935), (by + .745, .745), (by + .815, .560), (by + .845, .400), (by + .815, .270)])
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
    t = np.linspace(0, s_[-1], 60)
    E_ = np.stack([PchipInterpolator(s_, e[:, k])(t) for k in (0, 1)], 1)
    o = np.array([by + .42, .56])
    X_ = np.linspace(-1, 1, 41)
    K = np.sign(X_) * np.minimum(np.abs(X_) / .62, 1)                          # over the top flat, then down the sides
    dn = np.clip((np.abs(X_) - .62) / .38, 0, 1)
    rg = np.random.default_rng(5)
    ph = rg.uniform(0, 6, 6)
    F_ = E_[:, None] + (o - E_)[:, None] * (.62 * dn ** 1.15)[None, :, None]
    cr = .0055 * np.sin(t[:, None] * 31 + X_[None] * 7 + ph[0]) * np.sin(X_[None] * 9 + t[:, None] * 6 + ph[1]) + .003 * np.sin(t[:, None] * 63 - X_[None] * 15 + ph[2])
    wdt = .245 - .030 * np.clip((t / s_[-1] - .55) / .45, 0, 1)
    R_ = np.stack([K[None] * wdt[:, None] * (1 - .10 * (1 - np.abs(K[None])) * 0) + cr * np.sign(X_)[None] * dn[None] + .012 * dn[None] * np.sign(X_)[None], F_[..., 0] + cr * (1 - dn[None]) * .7, F_[..., 1] + cr * (1 - dn[None])], -1)
    R_[..., 2] -= .030 * np.abs(K[None]) ** 4 * (1 - dn[None])
    i = np.arange(60 * 41).reshape(60, 41)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    A((R_.reshape(-1, 3), q), "clear", (.8, .82, .84))
    for j in (0, 40):                                                        # its hem
        A(tube(R_[:, j], .0035, 5), "plastic", (.03, .03, .032))
    A(tube(R_[-1], .0035, 5), "plastic", (.03, .03, .032))
    return out


def rider():
    """the small child in the stroller: head with hat, hair, shoulders in a jacket; the rest is in the foot muff"""
    from crowd2 import cast2, hats, heads
    from people.props import WALK, part
    p = dict(P["x03k"])
    cast2.CAST["x03k"] = p
    S = body.skeleton(p)
    h = S[J["Head"]]
    a, b, c = np.radians(14), np.radians(-16), np.radians(6)                 # leans back, looks to the side, head a little on one shoulder
    R = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]]) @ np.array([[np.cos(c), 0, np.sin(c)], [0, 1, 0], [-np.sin(c), 0, np.cos(c)]]) @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    to = np.array([-.012, BAR["y"] + .375, .770])
    L = [dict(q, k_="skin") for q in heads.head_mesh(p)]
    r = hats.piece(p)
    L += [r] if isinstance(r, dict) else list(r)
    out = []
    for q in L:
        V = (np.asarray(q["V"], float) - h) @ R.T + to
        if q.get("k_") and len(V) > 2000:                                   # neck and collar bone stay in the jacket
            Q = np.asarray(q["Q"], int)
            keep = V[:, 2] > to[2] - .045
            Q = Q[keep[Q].all(1)]
        else:
            Q = q["Q"]
        col = np.asarray(q["col"], float)
        col = np.broadcast_to(col, (len(V), col.shape[-1]))
        if q.get("tint") == "hat" and p["cols"].get("hat"):
            m = np.median(col[:, :3], 0)
            col = np.c_[np.clip(col[:, :3] * (np.array(p["cols"]["hat"]) / np.maximum(m, .003)), .002, .75), col[:, 3:] if col.shape[1] > 3 else np.zeros((len(V), 1))]
        o = part(V, Q, WALK, q["mat"], (0, 0, 0))
        o["col"] = col if col.shape[1] == 4 else np.c_[col, np.zeros(len(V))]
        if q.get("uv") is not None:
            o["uv"] = np.asarray(q["uv"])
        out.append(dict(o, V0=q["V"], pid=9))
    P_ = body.Prims()
    y = BAR["y"]
    P_.add(0, (-.085, y + .385, .672), (.085, y + .385, .672), .058); P_.add(0, (0, y + .405, .69), (0, y + .480, .605), (.105, .070), (.11, .070)); P_.add(0, (0, y + .380, .715), (0, y + .378, .735), .050)
    for s_ in (-1, 1):
        P_.add(0, (s_ * .100, y + .400, .670), (s_ * .122, y + .465, .612), .038); P_.add(0, (s_ * .122, y + .465, .612), (s_ * .070, y + .545, .640), .033)
    V, Q = body.nets(body.fld(P_, .016), (-.24, y + .25, .44), (.24, y + .64, .82), .011, 2)
    out.append(dict(part(V, Q, WALK, "nylon", (.030, .085, .110)), pid=person.THING))
    return out


def rolled(q, F):
    """places of a piece of the stroller in every picture"""
    V = np.asarray(q["V"], "f4")
    if "spin" not in q:
        return np.repeat(V[None], F, 0)
    (y, z), a = q["spin"]
    c, s_ = np.cos(a)[:, None], np.sin(a)[:, None]
    u, w = V[None, :, 1] - y, V[None, :, 2] - z
    return np.stack([np.repeat(V[None, :, 0], F, 0), y + u * c - w * s_, z + u * s_ + w * c], -1).astype("f4")


GREY = dict(x03k=(.5, .4, .3), x01=(.36, .33, .30), x01k=(.55, .30, .24), x02=(.36, .33, .30), x03=(.36, .33, .30))


def bodies(i, m):
    from crowd2 import hands, heads
    p, M = P[i], bones(i)[m]
    V, Q, W = form.mesh(p, .014)
    L = [(form.pose(M, V, W), Q, GREY[i])]
    f = lambda x: [x] if isinstance(x, dict) else list(x or [])
    for q in f(heads.head_mesh(p))[:1] + [z for s, k in zip((-1, 1), p["hands"]) for z in f(hands.hand_mesh(p, s, k, p.get("glove")))]:
        L.append((form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float)), q["Q"], (.62, .42, .32)))
    return L


if __name__ == "__main__":
    if ROOT == "/root/worlds":
        from crowd2 import peek
    else:
        import look as peek
    a = sys.argv[1:]
    if a[0] == "bones":
        i = a[1]
        L = []
        for x in (("x01", "x01k") if i in ("x01", "x01k") else (i,)):
            print(x, "angles", angles(x), flush=True)
            L += bodies(x, MID[x])
        if i in ("x01", "x01k"):
            for m in (240, 360, 480, 600):
                print(m, "his body against hers (mm):", near("x01", "x01k", m), flush=True)
        if i == "x03":
            print("speed", _m["v"], flush=True)
            L += [(q["V"], q["Q"], (.10, .12, .16)) for q in stroller(len(bones("x03")), _m["v"]) if q["mat"] != "clear"]
        if i == "x02":
            for m in (240, 390, 540):
                print(m, "against the chair (mm):", touch(m), flush=True)
            L += [(q["V"], q["Q"], (.10, .12, .16)) for q in chair()]
        c = L[0][0].mean(0) * (1, 1, 0)
        peek.show("sb_" + i, [(v - c, q, k) for v, q, k in L], yaws=(180, 90, 30, 0), px=430, box=(-.52, .52, .85, 2.25) if i[:3] == "x01" else (-.62, .62, -.03, 1.75))
    if a[0] == "sew":                                                       # sew x01 : clothes of these, one look at them where they are largest in the film
        t0 = time.time()
        for i in a[1:]:
            L = worn(i)
            print(i, len(L), "pieces", sum(len(q["V"]) for q in L), "points", round(time.time() - t0), "s", flush=True)
    if a[0] == "finish":
        for i in a[1:]:
            finish(i)
    if a[0] == "look":
        L = []
        for i in a[1].split(","):
            L += moved(i, worn(i), [MID[i]])[0]
            L += [dict(q, X=q["V"][None]) for q in (chair() if i == "x02" else stroller(len(bones(i)), _m["v"]) + rider() if i == "x03" else [])]
        c = np.concatenate([q["X"][0] for q in L]).mean(0) * (1, 1, 0)
        box = [float(v) for v in a[3].split(",")] if len(a) > 3 else (-.62, .62, -.05, 2.35)
        peek.show("sl_" + a[1].split(",")[0], [(q["X"][0] - c, q["Q"], np.clip(np.median(q["col"][:, :3], 0) * 2.2 + .05, 0, .8)) for q in L], yaws=(180, 90, 20, 0), px=int(a[2]) if len(a) > 2 else 430, box=box)
    if a[0] == "seat":                                                      # looks for a seat where cloth has room between the two bodies
        from scipy.optimize import minimize
        pick = [240, 360, 480, 600]
        n0 = dict(leg=.010, head=.016)

        def cost(x, say=False):
            t = dict(root=(x[7], x[0], x[1]), knee=(x[2], .085, x[3]), ankle=(x[4], x[5], x[6]))
            (A, B_), miss = pair(t, pick)
            e, w, lie = 0, {}, {}
            for f in range(0, len(pick), 1 if say else 2):
                for (u, v), d in near("x01", "x01k", None, A[f], B_[f], .15).items():
                    if u in ("LeftForeArm", "RightForeArm", "LeftHand", "RightHand") or "Hand" in v or "Arm" in v:
                        continue
                    g = n0["head" if u == "Head" else "leg"] * 1000
                    e += max(g - d, 0) ** 2
                    w[u, v] = min(w.get((u, v), 199), d)
                    if u in ("Spine1", "Neck") and v in ("LeftUpLeg", "RightUpLeg", "Hips"):
                        c_ = (u if v == "Hips" else "", v)
                        lie[c_] = min(lie.get(c_, 199), d)
            e += sum(max(d - (12 if v_ != "Hips" else 14), 0) ** 2 for (_, v_), d in lie.items())      # it sits: thighs and seat touch
            w = {k_: d for k_, d in w.items() if d < 45}
            e += (1000 * max(miss["foot", -1], miss["foot", 1])) ** 2 * 3
            e += .02 * (1000 * (np.array(x) - x0)) ** 2 @ np.array([.3, .5, .1, .1, .3, .3, .2, .5])
            if say:
                print(np.round(x, 3), round(e), w, {k_: round(1000 * v_) for k_, v_ in miss.items()}, flush=True)
            return e
        x0 = np.array([-.185, .125, .190, .075, .116, .205, -.105, .0])
        cost(x0, True)
        r = minimize(cost, x0, method="Nelder-Mead", options=dict(maxfev=260, initial_simplex=np.vstack([x0] + [x0 + np.eye(8)[k_] * .02 for k_ in range(8)])))
        cost(r.x, True)
