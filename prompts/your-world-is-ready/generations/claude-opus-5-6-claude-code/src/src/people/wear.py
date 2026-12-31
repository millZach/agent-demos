"""Clothes as separate nets round the body, cut open at neck, hem and cuffs.  Made in the rest pose with room (ease), later settled by drape.py."""
import numpy as np

from people import body
from people.body import Prims, compact, dist, edges, fld, limb, nets, normals, skeleton, smax, smin, torso
from people.mocap import J, JN

# kind of top: hem height, ease of the trunk at (hem, hip, waist, chest, shoulder), ease of the sleeve (shoulder, elbow, cuff), hem size, collar height, stiffness
TOPS = {
    "shirt": dict(hem=.500, tr=(.018, .016, .022, .014, .004), sl=(.010, .016, .012), collar=.012, thick=.0015, stiff=.15),
    "sweater": dict(hem=.490, tr=(.014, .018, .028, .020, .006), sl=(.014, .020, .014), collar=.014, thick=.004, stiff=.3),
    "hoodie": dict(hem=.480, tr=(.016, .024, .040, .028, .010), sl=(.020, .026, .014), collar=.012, thick=.005, stiff=.35),
    "jacket": dict(hem=.475, tr=(.030, .032, .046, .034, .014), sl=(.024, .028, .022), collar=.040, thick=.004, stiff=.6),
    "leather": dict(hem=.505, tr=(.022, .026, .036, .028, .012), sl=(.020, .022, .018), collar=.034, thick=.004, stiff=1.2),
    "puffer": dict(hem=.480, tr=(.040, .050, .062, .052, .026), sl=(.042, .044, .030), collar=.052, thick=.02, stiff=.9, quilt=.085),
    "lightdown": dict(hem=.490, tr=(.024, .030, .040, .030, .014), sl=(.022, .026, .018), collar=.044, thick=.01, stiff=.6, quilt=.048),
    "longpuffer": dict(hem=.300, tr=(.050, .046, .056, .050, .024), sl=(.040, .042, .028), collar=.050, thick=.02, stiff=.9, quilt=.095),
    "parka": dict(hem=.390, tr=(.050, .044, .052, .046, .020), sl=(.034, .036, .028), collar=.046, thick=.008, stiff=1.0),
    "coat": dict(hem=.290, tr=(.060, .034, .034, .030, .012), sl=(.022, .026, .024), collar=.034, thick=.005, stiff=.7),
    "longcoat": dict(hem=.170, tr=(.095, .040, .032, .030, .012), sl=(.022, .026, .024), collar=.036, thick=.005, stiff=.7),
    "shortcoat": dict(hem=.400, tr=(.044, .034, .038, .030, .012), sl=(.022, .026, .024), collar=.036, thick=.005, stiff=.7),
    "raincoat": dict(hem=.330, tr=(.070, .046, .046, .040, .016), sl=(.030, .032, .034), collar=.030, thick=.002, stiff=.8),
    "chef": dict(hem=.480, tr=(.026, .026, .034, .024, .008), sl=(.020, .026, .022), collar=.022, thick=.002, stiff=.3),
    "vest": dict(hem=.480, tr=(.040, .040, .050, .044, .020), sl=None, collar=.010, thick=.002, stiff=.5),
}
BOTTOMS = {                                                            # ease of the leg (top, middle of thigh, knee, calf, hem), end height
    "jeans": dict(ease=(.010, .012, .018, .016, .026), end=.030, stiff=.8),
    "slim": dict(ease=(.006, .006, .009, .007, .012), end=.046, stiff=.6),
    "suit": dict(ease=(.012, .017, .025, .030, .040), end=.026, stiff=.35),
    "wide": dict(ease=(.016, .026, .038, .056, .074), end=.030, stiff=.3),
    "jogger": dict(ease=(.014, .020, .026, .024, .014), end=.050, stiff=.3),
    "work": dict(ease=(.018, .026, .038, .036, .040), end=.028, stiff=.7),
}


def clean_cut(V, Q, s, h):
    """cut where s > 0: faces beyond go, the new border is pulled exactly onto s = 0. s is a function giving value and unit direction"""
    a, d = s(V)
    Q = Q[(a[Q] < h * .5).all(1)]
    V, Q = compact(V, Q)
    a, d = s(V)
    m = a > -h * .5
    # only points on the border
    E = np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), 1)
    key, cnt = np.unique(E[:, 0] * len(V) + E[:, 1], return_counts=True)
    b = np.zeros(len(V), bool)
    one = key[cnt == 1]
    b[one // len(V)] = b[one % len(V)] = True
    m &= b
    V[m] -= a[m, None] * d[m]
    return V, Q


def border(Q, n):
    E = np.sort(np.concatenate([Q[:, [i, (i + 1) % Q.shape[1]]] for i in range(Q.shape[1])]), 1)
    key, cnt = np.unique(E[:, 0] * n + E[:, 1], return_counts=True)
    b = np.zeros(n, bool)
    one = key[cnt == 1]
    b[one // n] = b[one % n] = True
    return b


def largest(V, Q):
    lab = np.arange(len(V))
    E = edges(Q)
    for _ in range(400):
        m = np.minimum(lab[E[:, 0]], lab[E[:, 1]])
        new = lab.copy()
        np.minimum.at(new, E[:, 0], m)
        np.minimum.at(new, E[:, 1], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    k = np.bincount(lab).argmax()
    return compact(V, Q[lab[Q[:, 0]] == k])


def top(p, kind, h=.015, **o):
    """returns dict(V, Q, W, uv, g, border...)"""
    k = {**TOPS[kind], **o}
    H, S = p["H"], skeleton(p)
    big = H / 1.75
    hem = k["hem"] * H
    e = [x * big * k.get("room", 1) for x in k["tr"]]
    zs = np.array([.47, .515, .60, .73, .80])
    P = body.body(p, dict(torso=(zs, np.array([e[1], e[1], e[2], e[3], e[4]])), arms=0, legs=0), parts=("torso",))
    z, T = torso(p)
    hip = [np.interp(.53 * H, z, T[:, i]) for i in range(3)]
    if k["sl"]:
        s = [x * big * k.get("room", 1) for x in k["sl"]]
        A = body.body(p, dict(arms=(np.array([0, .4, 1, 1.4, 2]), np.array([s[0], s[0], s[1], (s[1] + s[2]) / 2, s[2]])), torso=0, legs=0), parts=("arms",))
        P.rows += A.rows
        for q, n in ((-1, "Left"), (1, "Right")):                  # sleeve goes on past the wrist, is cut later
            a, b = S[J[n + "ForeArm"]], S[J[n + "Hand"]]
            d = (b - a) / np.linalg.norm(b - a)
            r = limb(p)[1]["wri"] + s[2]
            P.add(n + "ForeArm", b - d * .02, b + d * .09, tuple(r), tuple(r), u=(0, 1, 0), g=1 if q < 0 else 2)
    low = .53 * H                                                      # the part that hangs from the hips
    a0, b0 = hip[0] + e[1], hip[1] + e[1]
    if hem < .50 * H:
        f = (low - hem) / (.53 * H - .17 * H)
        a1, b1 = hip[0] + e[0] * 1.0, hip[1] + e[0] * 1.15
        d = (low - hem)
        ext = (d + .10) / d
        P.add("Hips", (0, hip[2], low), (0, hip[2] - .004, low - d * ext), (a0, b0), (a0 + (a1 - a0) * ext, b0 + (b1 - b0) * ext), g=0)
    else:
        P.add("Hips", (0, hip[2], low), (0, hip[2], low - .12), (a0, b0), (a0, b0), g=0)
    nr = (.036 - .006 * p["sex"] + .004 * p["w"]) * H
    N0, N1 = S[J["Neck"]], S[J["Neck1"]]
    P.add("Neck", N0 + (0, .002, -.02), N0 + (0, .016, .12), nr + .010 + .25 * e[4], nr + .014 + .4 * e[4], g=0)
    if kind in ("coat", "longcoat", "shortcoat", "leather", "jacket", "parka", "raincoat"):      # sewn shoulders are squarer than the body
        for q, n in ((-1, "Left"), (1, "Right")):
            a = S[J[n + "Arm"]]
            P.add("Spine1", (q * .05 * H, a[1], a[2] + .012 * H), a + (q * .004 * H, 0, .016 * H), (.026 * H + e[4], .018 * H), (.028 * H + e[4], .016 * H), u=(0, 1, 0), g=0)
    f = fld(P, .012 * big)
    lo = (-.62 * H * .8, -.32, hem - .05)
    hi = (.62 * H * .8, .32, .90 * H + .06)
    V, Q = nets(f, lo, hi, h, 5)
    # cuts
    V, Q = clean_cut(V, Q, lambda X: (hem + k.get("dip", 0) * X[:, 1] - X[:, 2], np.broadcast_to([0, 0, -1.0], X.shape)), h)
    nz = np.array([0, .34, 1.0]) if k["collar"] < .03 else np.array([0, .16, 1.0])
    nz /= np.linalg.norm(nz)
    c = np.array([0, N0[1] + .005, N0[2] + .016 * H + k["collar"] * big])
    V, Q = clean_cut(V, Q, lambda X: (np.where(np.abs(X[:, 0]) < .11 * H, (X - c) @ nz, -1), np.broadcast_to(nz, X.shape)), h)
    for n in ("Left", "Right"):
        a, b = S[J[n + "ForeArm"]], S[J[n + "Hand"]]
        d = (b - a) / np.linalg.norm(b - a)
        if k["sl"]:
            V, Q = clean_cut(V, Q, lambda X: (np.where(np.linalg.norm(X - b, axis=1) < .2, (X - b) @ d - k.get("cuff", .012), -1), np.broadcast_to(d, X.shape)), h)
        else:
            a = S[J[n + "Arm"]]
            d = np.array([-1.0 if n == "Left" else 1.0, 0, 0])
            V, Q = clean_cut(V, Q, lambda X: (np.where(X[:, 2] > .66 * H, (X - a) @ d - .02, -1), np.broadcast_to(d, X.shape)), h)
    V, Q = largest(V, Q)
    if k.get("open"):                                                 # worn open at the front
        g = k["open"]
        front = lambda X: np.where((X[:, 1] > .02) & (X[:, 2] < N0[2] - .01), g - np.abs(X[:, 0]), -1)
        V, Q = clean_cut(V, Q, lambda X: (front(X), np.stack([-np.sign(X[:, 0]), 0 * X[:, 0], 0 * X[:, 0]], 1)), h)
        V, Q = largest(V, Q)
    D = dist(P, V)
    b, p0, d, L, u, v, r, g = P.arrays()
    grp = g[D.argmin(1)]
    W = body.weights(P, V, .028 * big, None)
    # coordinates along the cloth: v = way down the trunk or along the sleeve, u = way round
    uv = np.zeros((len(V), 2))
    m = grp == 0
    uv[m] = np.stack([np.arctan2(V[m, 0], V[m, 1] - hip[2]) * .16 * big, V[m, 2]], 1)
    for q, n in ((1, "Left"), (2, "Right")):
        m = grp == q
        a, b_ = S[J[n + "Arm"]], S[J[n + "Hand"]]
        d_ = (b_ - a) / np.linalg.norm(b_ - a)
        x = V[m] - a
        t = x @ d_
        x = x - t[:, None] * d_
        uv[m] = np.stack([np.arctan2(x[:, 1], x @ np.cross(d_, [0, 1.0, 0])) * .06, 5 + t], 1)
    # where the body holds it: collar and shoulders
    pin = np.clip((V[:, 2] - (.800 * H)) / (.035 * H), 0, 1) * np.clip(1.35 - np.abs(V[:, 0]) / (.085 * H), 0, 1)
    return dict(V=V, Q=Q, W=W, uv=uv, g=grp, pin=pin, stiff=k["stiff"], thick=k["thick"], quilt=k.get("quilt", 0), P=P, kind=kind)


def bottom(p, kind, h=.0145, **o):
    k = {**BOTTOMS[kind], **o}
    H, S = p["H"], skeleton(p)
    big = H / 1.75
    e = [x * big * k.get("room", 1) for x in k["ease"]]
    P = body.body(p, dict(torso=.010 * big, legs=(np.array([-1, -.3, 0, .5, 1]), np.array([e[4], e[3], e[2], e[1], e[0]])), arms=0), parts=("torso", "legs"))
    P.rows = [r for r in P.rows if r[8] in (3, 4) or max(r[1][2], r[2][2]) < .66 * H]
    for i, r in enumerate(P.rows):                                     # room goes outwards, so that the legs do not grow together
        if r[8] in (3, 4):
            q = np.array([(-1 if r[8] == 3 else 1) * .45, 0, 0])
            a, b = r[1] + q * max(r[4] - .047 * H, 0) * 0 + q * e[2] * np.clip((.46 * H - r[1][2]) / (.12 * H), 0, 1), r[2] + q * e[2] * np.clip((.46 * H - r[2][2]) / (.12 * H), 0, 1)
            P.rows[i] = (r[0], a, b, *r[3:])
    leg = limb(p)[0]
    for n, g in (("Left", 3), ("Right", 4)):
        f = S[J[n + "Foot"]]
        P.add(n + "Leg", f, f - (0, 0, .09), leg["ank"] + e[4], leg["ank"] + e[4] + .002, g=g)
    base = fld(P, .012 * big)
    f = lambda X: base(X)
    V, Q = nets(f, (-.20 * H, -.17 * H, -.02), (.20 * H, .17 * H, .665 * H), h, 5)
    V, Q = clean_cut(V, Q, lambda X: (X[:, 2] - .595 * H, np.broadcast_to([0, 0, 1.0], X.shape)), h)
    end = k["end"] * H
    V, Q = clean_cut(V, Q, lambda X: (end - X[:, 2] + .15 * (X[:, 1] + .02), np.broadcast_to([0, 0, -1.0], X.shape)), h)
    V, Q = largest(V, Q)
    D = dist(P, V)
    g = P.arrays()[7][D.argmin(1)]
    W = body.weights(P, V, .022 * big, None)
    a = np.where(V[:, 0] < 0, -1, 1)
    c = np.where(V[:, 2] > .49 * H, 0, a * .055 * H)
    uv = np.stack([np.arctan2(V[:, 0] - c, V[:, 1]) * .075 * big, V[:, 2]], 1)
    pin = np.clip((V[:, 2] - .565 * H) / (.02 * H), 0, 1)
    return dict(V=V, Q=Q, W=W, uv=uv, g=g, pin=pin, stiff=k["stiff"], thick=.0015, quilt=0, P=P, kind=kind)


def skirt(p, hem=.27, flare=.07, h=.0145, room=1.0, waist=.60, stiff=.25):
    H, S = p["H"], skeleton(p)
    big = H / 1.75
    z, T = torso(p)
    at = lambda q: [np.interp(q * H, z, T[:, i]) for i in range(3)]
    w, hp = at(waist), at(.53)
    P = Prims()
    P.add("Hips", (0, w[2], (waist + .03) * H), (0, hp[2], .53 * H), (w[0] + .012, w[1] + .012), (hp[0] + .018 * room, hp[1] + .018 * room), g=0)
    d = (.53 - hem) * H
    x = (d + .08) / d
    P.add("Hips", (0, hp[2], .53 * H), (0, hp[2], .53 * H - d * x), (hp[0] + .018 * room, hp[1] + .018 * room), (hp[0] + .018 + (flare * room - .018) * x, hp[1] + .02 + (flare * room - .018) * x), g=0)
    f = fld(P, .010)
    V, Q = nets(f, (-.32, -.30, hem * H - .05), (.32, .30, (waist + .02) * H), h, 5)
    V, Q = clean_cut(V, Q, lambda X: (X[:, 2] - (waist - .004) * H, np.broadcast_to([0, 0, 1.0], X.shape)), h)
    V, Q = clean_cut(V, Q, lambda X: (hem * H - X[:, 2], np.broadcast_to([0, 0, -1.0], X.shape)), h)
    V, Q = largest(V, Q)
    B = body.body(p, 0, parts=("torso", "legs"))
    W = body.weights(B, V, .06, None)
    uv = np.stack([np.arctan2(V[:, 0], V[:, 1]) * .15, V[:, 2]], 1)
    pin = np.clip((V[:, 2] - (waist - .03) * H) / (.02 * H), 0, 1)
    return dict(V=V, Q=Q, W=W, uv=uv, g=np.zeros(len(V), int), pin=pin, stiff=stiff, thick=.0015, quilt=0, P=P, kind="skirt")


def tights(p, ease=.0015, h=.011, end=.06, top=.60):
    H = p["H"]
    P = body.body(p, ease, parts=("torso", "legs"))
    f = fld(P, .008)
    V, Q = nets(f, (-.16 * H, -.13 * H, end * H), (.16 * H, .13 * H, .60 * H), h, 3)
    V, Q = largest(V, Q)
    V, Q = compact(V, Q[(V[Q][..., 2] < top * H).all(1)])                # what the coat hides is not there
    uv = np.stack([V[:, 0], V[:, 2]], 1)
    return dict(V=V, Q=Q, W=body.weights(P, V, .018, None), uv=uv, g=np.zeros(len(V), int), pin=np.ones(len(V)), stiff=1, thick=.001, quilt=0, P=P, kind="tights")


# ------------------------------------------------------------------ things that sit on neck and head; they do not swing
def on_head(p):
    S = skeleton(p)
    hs = body.head_size(p) / .225
    return S[J["Head"]] + np.array([0, .020, .045]) * hs, hs


def neck_edge(p, V):
    """neckline of a top in head measures: radius and height for every direction (0 = front, towards +x)"""
    o, hs = on_head(p)
    X = (V - o) / hs
    X = X[(X[:, 2] > -.20) & (np.hypot(X[:, 0], X[:, 1] + .02) < .19)]
    a = np.arctan2(X[:, 0], X[:, 1] + .02)
    n = 24
    A = np.arange(n + 1) * 2 * np.pi / n
    r, z = np.zeros(n), np.zeros(n)
    for i in range(n):
        d = np.abs((a - A[i] + np.pi) % (2 * np.pi) - np.pi)
        m = d < np.pi / n * 1.3
        if not m.any():
            r[i], z[i] = .10, -.09
            continue
        top_ = X[m][X[m][:, 2] > X[m][:, 2].max() - .008]
        r[i], z[i] = np.hypot(top_[:, 0], top_[:, 1] + .02).mean(), top_[:, 2].max()
    k = np.array([.25, .5, .25])
    for _ in range(3):
        r, z = [k[0] * np.roll(x, 1) + k[1] * x + k[2] * np.roll(x, -1) for x in (r, z)]
    f = lambda y: (lambda q: float(np.interp(q % (2 * np.pi), A, np.append(y, y[0]))))
    return f(r), f(z)


def follow(d, t, neck=0.0):
    """a collar hangs on the points of the coat next to it"""
    T = t["V"].astype("f4")
    T0 = np.flatnonzero(T[:, 2] > d["V"][:, 2].min() - .06)              # only the upper part
    dd, i = [], []
    for a in range(0, len(d["V"]), 500):
        q = np.linalg.norm(d["V"][a:a + 500, None].astype("f4") - T[T0][None], axis=2)
        k = np.argpartition(q, 4, 1)[:, :4]
        dd.append(np.take_along_axis(q, k, 1)); i.append(T0[k])
    dd, i = np.concatenate(dd), np.concatenate(i)
    k = np.argsort(dd, 1)
    dd, i = np.take_along_axis(dd, k, 1), np.take_along_axis(i, k, 1)
    w = 1 / (dd + .004)
    W = (t["W"][i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
    if neck:
        k = np.clip(1 - dd[:, 0] / .05, 0, 1)[:, None]
        N = np.zeros_like(W); N[:, J["Neck"]] = 1
        W = W * (1 - neck * (1 - k)) + N * neck * (1 - k)
    d["W"] = W
    return d


def tails(p, d, t):
    """ends of a scarf lie on the coat and not in it"""
    o, hs = on_head(p)
    X, Y = (d["V"] - o) / hs, (t["V"] - o) / hs
    m = np.flatnonzero((X[:, 2] < -.18) & (X[:, 1] > .02))
    f = np.flatnonzero((Y[:, 1] > .0) & (np.abs(Y[:, 0]) < .16) & (Y[:, 2] > -.60))
    if not len(m) or not len(f):
        return d
    near = np.concatenate([np.argmin(((X[m[a:a + 400], None][..., [0, 2]] - Y[f][None][..., [0, 2]]) ** 2).sum(-1), 1) for a in range(0, len(m), 400)])
    mid = np.interp(X[m, 2], [-.36, -.17], [.088, .064])
    push = np.maximum(Y[f][near, 1] + .017 - mid, 0) * np.clip((-.18 - X[m, 2]) / .045, 0, 1)
    X[m, 1] += push
    d["V"] = X * hs + o
    w = np.clip((-.18 - X[m, 2]) / .045, 0, 1)[:, None]
    d["W"][m] = d["W"][m] * (1 - w) + t["W"][f[near]] * w
    return d


def turndown(p, edge, coat, seed=0):
    """collar of a coat: one strip with straight cut edges, up from the neckline, folded over and laid on the coat, open in front with two points"""
    o, hs = on_head(p)
    R, Z = edge
    rng = np.random.default_rng(seed + 11)
    n, m = 60, 13
    t = np.linspace(0, 1, n)
    prof = np.array([(0, -.004, -.014), (.18, -.002, .010), (.27, .002, .018), (.34, .008, .019), (.42, .014, .012), (1, .014, .012)])
    u = np.linspace(0, 1, m)
    V = np.zeros((n, m, 3))
    gap = np.radians(rng.uniform(15, 21))
    for i, q in enumerate(t):
        fl = np.clip((u - .42) / .58, 0, 1)
        a = gap + (2 * np.pi - 2 * gap) * q
        a = a + fl * np.radians(9) * (np.clip(1 - q / .10, 0, 1) - np.clip(1 - (1 - q) / .10, 0, 1)) * -1       # the points reach forward
        fr = np.clip(np.cos(a), 0, 1) ** 2
        D = .052 + .026 * fr
        r = np.array([R(x) for x in a]) + np.interp(u, prof[:, 0], prof[:, 1]) + fl * D * .60
        z = np.array([Z(x) for x in a]) + np.interp(u, prof[:, 0], prof[:, 2]) - fl * D * .84
        V[i] = np.stack([r * np.sin(a), -.02 + r * np.cos(a), z], 1)
    V = V.reshape(-1, 3) * hs + o
    T, N = coat
    k = np.flatnonzero(T[:, 2] > V[:, 2].min() - .05)
    T, N = T[k], N[k]
    lay = np.tile(np.clip((u - .40) / .10, 0, 1), n)
    for _ in range(3):                                                # laid on the coat, never in it
        i = np.argmin(((V[:, None] - T[None]) ** 2).sum(-1), 1)
        push = np.maximum(.0065 - ((V - T[i]) * N[i]).sum(1), 0) * lay
        g = push.reshape(n, m)
        g = np.maximum(g, .25 * (np.pad(g, 1, mode="edge")[:-2, 1:-1] + np.pad(g, 1, mode="edge")[2:, 1:-1] + np.pad(g, 1, mode="edge")[1:-1, :-2] + np.pad(g, 1, mode="edge")[1:-1, 2:]))
        V = V + N[i] * g.reshape(-1, 1)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    q = (i * m + j).ravel()
    Q = np.stack([q, q + m, q + m + 1, q + 1], 1)
    c = V[Q].mean(1) - (o + np.array([0, -.02, 0]))
    f = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    out = (j.ravel() > m * .5)
    if (f[out, :2] * c[out, :2]).sum() < 0:
        Q = Q[:, ::-1]
    X = (V - o) / hs
    W = np.zeros((len(V), len(JN)))
    W[:, J["Spine1"]] = 1
    return dict(V=V, Q=Q, W=W, uv=np.stack([np.arctan2(X[:, 0], X[:, 1]) * .1, X[:, 2]], 1), kind="turndown", X=X)


def headpiece(p, kind, h=.007, seed=0, edge=None):
    """hats, hoods, scarves round the head: net in the rest pose, fixed to the head (or neck)"""
    o, hs = on_head(p)
    rng = np.random.default_rng(seed + 11)
    P = Prims()
    A = lambda a, b, r0, r1=None, u=(1, 0, 0): P.add(6, a, b, r0, r1, u)
    lo, hi = (-.16, -.20, -.22), (.16, .22, .24)
    cut = None
    col = lambda X: np.ones((len(X), 4))
    wn = lambda X: None
    if kind in ("beanie", "bobble", "slouch"):
        k = dict(beanie=.004, bobble=.008, slouch=.010)[kind]
        A((0, -.014, .044), (0, -.022, .056), (.082 + k, .103 + k), (.076 + k, .092 + k))
        if kind == "slouch":
            A((0, -.05, .085), (0, -.085, .080), .062, .050)
        if kind == "bobble":
            A((0, -.02, .165), (0, -.02, .166), .032)
        base = fld(P, .012)

        def f(X):
            d = base(X)
            a = np.arctan2(X[:, 0], X[:, 1] + .02)
            rib = .0016 * np.sin(a * 46) * np.clip((.155 - X[:, 2]) / .04, 0, 1)
            zc = .036 - .10 * X[:, 1]                                    # turned up edge
            band = np.maximum(d - .007, np.abs(X[:, 2] - zc - .004 - .10 * 0) - .024)
            d = smax(d - rib, (zc - .018) - X[:, 2], .004)
            return smin(np.stack([d, band - rib], 1), .003)
        h = .0055
    elif kind in ("cap", "capback"):
        A((0, -.014, .050), (0, -.018, .056), (.081, .101), (.077, .096))
        s = 1 if kind == "cap" else -1
        base = fld(P, .01)

        def f(X):
            d = smax(base(X), .038 - .06 * X[:, 1] * s - X[:, 2], .003)
            y = X[:, 1] * s + (.0 if s > 0 else -.02)
            r = np.sqrt((X[:, 0] / .072) ** 2 + ((y - .085) / .078) ** 2)
            zz = .043 - .16 * (y - .085) - 5.0 * X[:, 0] ** 2 - X[:, 2]
            brim = np.maximum(np.maximum((r - 1) * .07, np.abs(zz) - .0046), .045 - y)
            return smin(np.stack([d, brim], 1), .003)
        h = .0046
    elif kind in ("turban",):
        A((0, -.020, .052), (0, -.034, .082), (.098, .118), (.090, .104))
        base = fld(P, .01)

        def f(X):
            w = X[:, 2] + .30 * np.abs(X[:, 0]) + .55 * X[:, 1] * 0
            fold = .0045 * np.abs(np.sin(w * 100 + 14 * X[:, 0] * np.sign(X[:, 1])))
            return smax(base(X) - fold, .026 - .06 * X[:, 1] + .10 * np.abs(X[:, 0]) - X[:, 2], .006)
        h = .0055
    elif kind in ("hijab", "headscarf"):
        A((0, -.014, .036), (0, -.012, .036), (.086, .107))
        A((0, .012, .02), (0, .016, -.05), (.076, .078), (.066, .070))
        A((0, -.012, -.05), (0, -.020, -.16), (.074, .078), (.092, .088))
        A((-.09, .0, -.19), (.09, .0, -.19), .058)
        A((-.06, .055, -.155), (.05, .065, -.175), .040)
        base = fld(P, .02)

        def f(X):
            fold = .004 * np.sin(X[:, 2] * 95 + 26 * X[:, 0] + 5 * np.sin(X[:, 1] * 30)) * np.clip((-.02 - X[:, 2]) / .06, 0, 1)
            r = np.sqrt((X[:, 0] / .054) ** 2 + ((X[:, 2] + .012) / .074) ** 2)
            hole = np.maximum((r - 1) * .054, .03 - X[:, 1])                # the face looks out
            return smax(base(X) - fold, -hole, .010)
        lo, hi = (-.2, -.17, -.27), (.2, .17, .17)
        h = .008
    elif kind in ("hood", "furhood"):
        A((0, -.020, .040), (0, -.030, .055), (.100, .122), (.092, .108))
        A((0, .012, .03), (0, .012, -.05), (.094, .088), (.084, .080))
        A((0, -.045, .10), (0, -.075, .085), .050, .045)
        A((0, -.030, -.05), (0, -.038, -.16), (.090, .086), (.112, .092))
        base = fld(P, .02)

        def f(X):
            fold = .004 * np.sin(X[:, 2] * 60 + 18 * np.abs(X[:, 0]) + 3 * np.sin(X[:, 1] * 40)) * np.clip((.06 - X[:, 2]) / .08, 0, 1)
            r = np.sqrt((X[:, 0] / .067) ** 2 + ((X[:, 2] - .002) / .094) ** 2)
            hole = np.maximum((r - 1) * .067, -.02 - X[:, 1])
            d = smax(base(X) - fold, -hole, .008)
            return d
        lo, hi = (-.2, -.2, -.24), (.2, .17, .2)
        h = .008
    elif kind == "hoodback":                                          # hood lying on the back
        A((-.075, -.070, -.165), (0, -.115, -.150), (.034, .034), (.050, .050))
        A((.075, -.070, -.165), (0, -.115, -.150), (.034, .034), (.050, .050))
        A((-.085, -.02, -.165), (-.075, -.075, -.165), .026, .034)
        A((.085, -.02, -.165), (.075, -.075, -.165), .026, .034)
        A((-.085, -.02, -.165), (-.05, .055, -.195), .026, .016)
        A((.085, -.02, -.165), (.05, .055, -.195), .026, .016)
        A((0, -.120, -.165), (0, -.128, -.235), (.075, .040), (.038, .022))
        base = fld(P, .014)
        f = lambda X: base(X) - .004 * np.sin(X[:, 0] * 50 + 60 * X[:, 2]) * np.sin(X[:, 1] * 40 + 1)
        lo, hi = (-.17, -.21, -.31), (.17, .12, -.05)
    elif kind in ("scarf", "bigscarf"):
        k = 1.0 if kind == "scarf" else 1.45
        n = 14
        for i in range(n):
            a, b = 2 * np.pi * i / n, 2 * np.pi * (i + 1) / n
            q = lambda a: np.array([.070 * np.sin(a), -.016 + .066 * np.cos(a), -.142 - .022 * np.cos(a)])
            r = lambda a: ((.024 + .004 * np.sin(3 * a + 1)) * k, (.034 + .005 * np.sin(2 * a)) * k)
            P.add(4, q(a), q(b), r(a), r(b), u=(0, 0, 1))
        P.add(3, (.03, .062, -.170), (.045, .085, -.30 - .12 * rng.random()), (.034 * k, .015), (.045, .012), u=(1, 0, 0))
        if rng.random() < .6:
            P.add(3, (-.02, .066, -.175), (-.045, .088, -.36), (.034 * k, .014), (.042, .011), u=(1, 0, 0))
        base = fld(P, .008)

        def f(X):
            a = np.arctan2(X[:, 0], X[:, 1] + .016)
            up = np.clip((X[:, 2] + .23) / .05, 0, 1)
            return base(X) - .0042 * np.sin(X[:, 2] * 210 + 9 * np.cos(a * 2 + 1) + 40 * (np.hypot(X[:, 0], X[:, 1] + .016) - .08)) * up - .0025 * np.sin(X[:, 0] * 260) * (1 - up)
        lo, hi = (-.17, -.17, -.47), (.17, .17, -.04)
    elif kind == "collar":                                             # shirt, sweater or hood that fills the opening of the coat: stands at the neck, runs out under the coat's edge
        R, Z = edge
        for i in range(16):
            a, b = 2 * np.pi * i / 16, 2 * np.pi * (i + 1) / 16
            m = (a + b) / 2
            q = lambda a: np.array([.060 * np.sin(a), -.030 + .062 * np.cos(a), Z(a) + .004 - .010 * np.cos(a)])
            P.add(4, q(a), q(b), (.0075, .026), u=(np.sin(m), np.cos(m), .22))
            q2 = lambda a: np.array([(.4 * .06 + .6 * R(a) - .006) * np.sin(a), -.025 + (.4 * .06 + .6 * R(a) - .006) * np.cos(a), Z(a) - .032])
            w = max(R(m) - .060, .02) * .62
            P.add(3, q2(a), q2(b), (w, .013), u=(np.sin(m), np.cos(m), -.45))
        base = fld(P, .008)
        f = lambda X: base(X) - .0014 * np.sin(X[:, 2] * 300 + 3 * np.sin(np.arctan2(X[:, 0], X[:, 1] + .02) * 3))
        lo, hi = (-.20, -.20, -.20), (.20, .17, .03)
        h = .0065
    elif kind == "phones":                                             # headphones
        for i in range(12):
            a, b = np.pi * (i / 12 - .5) * 1.02, np.pi * ((i + 1) / 12 - .5) * 1.02
            q = lambda a: np.array([.086 * np.sin(a), -.012, .002 + .136 * np.cos(a)])
            A(q(a), q(b), (.010, .0045), u=(0, 1, 0))
        for s in (-1, 1):
            A((s * .082, -.010, .000), (s * .098, -.010, .000), (.034, .037), (.030, .033), u=(0, 1, 0))
        f = fld(P, .003)
        h = .005
    else:
        raise KeyError(kind)
    V, Q = nets(f, lo, hi, h, 3)
    V, Q = largest(V, Q) if kind not in ("scarf", "bigscarf") else (V, Q)
    W = np.zeros((len(V), len(JN)))
    zz = V[:, 2]
    if kind in ("scarf", "bigscarf", "hoodback", "collar", "turndown"):
        t = np.clip((zz + .18) / .10, 0, 1) * (.6 if kind not in ("hoodback", "turndown") else .2)
        W[:, J["Neck"]], W[:, J["Spine1"]] = t, 1 - t
    elif kind in ("hijab", "headscarf", "hood", "furhood"):
        t = np.clip((zz + .17) / .11, 0, 1)
        W[:, J["Head"]], W[:, J["Spine1"]] = t, 1 - t
    else:
        W[:, J["Head"]] = 1
    uv = np.stack([np.arctan2(V[:, 0], V[:, 1]) * .1, V[:, 2]], 1)
    return dict(V=V * hs + o, Q=Q, W=W, uv=uv, kind=kind, X=V)


# ------------------------------------------------------------------ hair as a mass (strands are laid on it by hair.py)
def hairmass(p, kind, seed=0, h=.0060, hat=None):
    o, hs = on_head(p)
    rng = np.random.default_rng(seed + 31)
    P = Prims()
    A = lambda a, b, r0, r1=None, u=(1, 0, 0), bone=6: P.add(bone, a, b, r0, r1, u)
    vol = dict(short=.007, crop=.0035, side=.011, bob=.013, long=.012, wet=.004, pony=.006, bun=.006, topbun=.006, curly=.030, afro=.050, grey=.010, braid=.006, balding=.004)[kind]
    A((0, -.015, .037), (0, -.011, .038), (.0755 + vol, .0955 + vol))
    if kind in ("side", "short", "curly", "bob", "grey", "long"):
        A((-.02, .045, .098), (.03, .050, .092), .020 + vol, .018 + vol)
    lo, hi = (-.19, -.24, -.40), (.19, .19, .24)
    back = -.055                                                        # how far down at the nape
    if kind in ("bob", "grey"):
        back = -.10
        for s in (-1, 1):
            A((s * .070, -.02, .03), (s * .078, -.016, -.085), (.018, .058), (.020, .056))
        A((0, -.078, .02), (0, -.082, -.085), (.070, .028), (.076, .030))
    if kind in ("long", "wet"):
        L = -.24 - .13 * rng.random()
        back = L
        v = .7 if kind == "wet" else 1
        for s in (-1, 1):
            A((s * .070, -.02, .03), (s * .080, -.020, -.10), (.016 * v, .056), (.020 * v, .050))
            A((s * .080, -.020, -.10), (s * .075, -.070, L), (.022 * v, .050), (.026 * v, .024))
        A((0, -.080, .02), (0, -.092, -.12), (.070, .028 * v), (.080, .030 * v))
        A((0, -.092, -.12), (.01, -.112, L), (.085, .026 * v), (.070, .014 * v))
    if kind == "pony":
        A((0, -.105, .060), (0, -.150, .055), .018, .024)
        A((0, -.150, .055), (0, -.160, -.06), .026, .024)
        A((0, -.160, -.06), (.004, -.145, -.17), .023, .008)
    if kind == "braid":
        for i in range(7):
            A((.012 * (-1) ** i, -.108 - .004 * i, .0 - .034 * i), (-.012 * (-1) ** i, -.112 - .004 * i, -.034 - .034 * i), .019 - .0012 * i, .018 - .0012 * i)
        back = -.08
    if kind == "bun":
        A((0, -.118, .030), (0, -.135, .032), (.036, .034), (.030, .028))
    if kind == "topbun":
        A((0, -.050, .150), (0, -.055, .165), (.036, .036), (.028, .028))
    base = fld(P, .012 if kind not in ("braid",) else .006)
    fr = rng.normal(0, 1, 6)

    def f(X):
        d = base(X)
        x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
        a = np.arctan2(X[:, 0], y)
        if kind in ("curly", "afro"):
            d = d - .006 * np.sin(X[:, 0] * 150 + fr[0]) * np.sin(y * 140 + fr[1]) * np.sin(z * 150 + fr[2])
        else:                                                              # locks
            d = d - .0024 * np.sin(a * 17 + 4 * np.sin(z * 22 + fr[3]) + fr[4]) * np.clip((.12 - z) / .06, .15, 1)
        # hairline: over the forehead, round the ears, down to the nape
        fore = .066 + (.012 if kind == "balding" else 0)
        line = np.interp(y, [-.12, -.045, -.020, .010, .030, .062, .10], [back, back, -.018 if back > -.09 else back, -.018 if back > -.09 else back * .55, .012 if back > -.09 else -.03, fore, fore + .006])
        if kind in ("long", "wet", "bob", "grey"):
            line = np.where((y > .028) & (x > .056), np.minimum(line, back * .8), line)
        d = smax(d, line - z, .006)
        if hat:                                                            # flat under the hat
            d = np.maximum(d, z - (.030 - .10 * y if hat != "cap" else .032 - .06 * y))
        if kind == "balding":
            top_ = np.sqrt((X[:, 0] / .058) ** 2 + ((y - .01) / .088) ** 2)
            d = np.where(z > .06, np.maximum(d, (1 - top_) * .05), d)
        return d
    V, Q = nets(f, lo, hi, h, 3)
    V, Q = largest(V, Q)
    W = np.zeros((len(V), len(JN)))
    t = np.clip((V[:, 2] + .20) / .12, 0, 1)
    W[:, J["Head"]], W[:, J["Spine1"]] = t, 1 - t
    if kind in ("pony", "braid", "bun", "topbun", "short", "crop", "curly", "afro", "side", "balding"):
        W[:] = 0
        W[:, J["Head"]] = 1
    uv = np.stack([np.arctan2(V[:, 0], V[:, 1]) * .1, V[:, 2]], 1)
    return dict(V=V * hs + o, Q=Q, W=W, uv=uv, kind=kind, X=V)
