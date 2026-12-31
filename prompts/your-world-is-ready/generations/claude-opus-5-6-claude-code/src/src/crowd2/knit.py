"""Sweater (without sleeves where a coat hides them) and scarves."""
import math
import sys

sys.path.insert(0, "/root/worlds/src")
import numpy as np

from crowd2 import form, sew
from crowd2.coat import body_place, room
from crowd2.sew import Cut, bez, curve, line, ss
from people import body as B0
from people.mocap import J


def sweater(p, h=.013, ease=.09, length_=.665, neck=(.030, .020), seed=2, rib=.024, drop=.078):
    m = form.measures(p)
    k = p["H"] / 1.81
    half = (max(m["chestcircumference"], m["waistcircumference"]) / 100 + ease) / 2
    w = half / 2
    nw = m["neckcircumferencebase"] / 100 / 5.4 + neck[0] * .3
    bw = m["biacromialbreadth"] / 200 + .006
    sc = -.225 * k
    by = -length_ * k
    C = Cut(h, seed)
    tip, nk = np.array([bw, -.034]), np.array([nw, .012])
    nd = {"F": drop, "B": .012}
    for a in "FB":
        ah = curve(tip, (tip[0] - .018, tip[1] - .08), (tip[0] - .008, sc + .05), (w, sc))
        nec = bez(nk, nk + (-.010, -.8 * nd[a]), (nw * .55, .012 - nd[a]), (0, .012 - nd[a]), 24)
        nec = np.concatenate([nec, (nec[::-1] * [-1, 1])[1:]])
        C.piece(a, dict(hem=line((-w + .012, by), (w - .012, by), 40), sideR=curve((w - .012, by), (w - .010, by + .20), (w, sc)), ahR=ah[::-1], shR=line(tip, nk, 14), neck=nec, shL=line(nk * [-1, 1], tip * [-1, 1], 14), ahL=ah * [-1, 1],
                        sideL=curve((w - .012, by), (w - .010, by + .20), (w, sc))[::-1] * [-1, 1]))
    for s in "RL":
        C.sew("F", "side" + s, "B", "side" + s); C.sew("F", "sh" + s, "B", "sh" + s)
    lf, lb = [sew.length(C.P[a]["E"]["neck"]) for a in "FB"]
    t = lf + lb
    C.piece("N", dict(f=line((0, 0), (lf, 0), 30), b=line((lf, 0), (t, 0), 30), e1=line((t, 0), (t, rib), 3), top=line((t, rib), (0, rib), 60), e2=line((0, rib), (0, 0), 3)), h=h * .8)
    C.sew("N", "f", "F", "neck"); C.sew("N", "b", "B", "neck"); C.sew("N", "e1", "N", "e2")
    H = .055
    C.piece("H", dict(f=line((0, 0), (2 * w - .024, 0), 30), b=line((2 * w - .024, 0), (4 * w - .048, 0), 30), e1=line((4 * w - .048, 0), (4 * w - .048, -H), 5), low=line((4 * w - .048, -H), (0, -H), 60), e2=line((0, -H), (0, 0), 5)))
    C.sew("H", "f", "F", "hem"); C.sew("H", "b", "B", "hem"); C.sew("H", "e1", "H", "e2")
    zn = m["cervicaleheight"] / 100
    a_, b_, cy_ = room(p, half / math.pi * 1.24, half / math.pi * .82, 0.)
    pl = {}
    for a in "FB":
        fs = {q: body_place(p, m, q, a == "F", half, a_, b_, cy_, zn, sc, tip[1], C.P[a]["E"]["sideR"], half / 2) for q in (1, -1)}
        def f(P, fs=fs):
            r, l = fs[1](np.abs(P)[:, :1] * [1, 0] + P * [0, 1]), fs[-1](np.abs(P)[:, :1] * [1, 0] + P * [0, 1])
            s_ = (P[:, 0] >= 0)[:, None]
            return np.where(s_, r[0], l[0]), np.where(s_, r[1], l[1])
        pl[a] = f
    def ring(P, l1, l2, r0, up):
        # f runs along the front from her left (-x) to the right, b back again behind
        u = P[:, 0]
        ang = np.where(u < l1, -math.pi / 2 + math.pi * u / l1, math.pi / 2 + math.pi * (u - l1) / l2)
        return ang
    def pn(P):
        ang = ring(P, lf, lb, 0, 0)
        ho = np.stack([np.sin(ang), np.cos(ang), 0 * ang], 1)
        c = np.array([0, .005, zn - .012])
        X = c + ho * [nw * 1.05, nw * .95, 0]
        X[:, 2] += P[:, 1] - .030 * (np.cos(ang) * .5 + .5) * 1.6
        return X, ho
    def ph(P):
        ang = ring(P, 2 * w - .024, 2 * w - .024, 0, 0)
        ho = np.stack([np.sin(ang), np.cos(ang), 0 * ang], 1)
        X = ho * [a_, b_, 0] + [0, cy_, zn + by + .022]
        X[:, 2] += P[:, 1]
        return X, ho
    pl["N"], pl["H"] = pn, ph
    return C, pl, dict(half=half, w=w, nw=nw, by=by, rib=rib, H=H, lf=lf, zn=zn, fy=.012 - nd['F'])


def make_sweater(p, under=(), h=.013, T=(.7, .8, .7), rib=(.80, .84), **o):
    C, pl, info = sweater(p, h, **o)
    S = C.make(pl)
    B = sew.build(S, rho=.42, bend=1.2e-5, stretch=6e-4, shear=3, per={"N": dict(bend=4e-5, rho=.6), "H": dict(bend=4e-5, rho=.6)}, shrink={"N": (rib[1], 1.), "H": (rib[0], 1.)})
    fig = sew.Figure(p)
    R = sew.settle(S, B, fig, under=under, T=T, name="sweater", gap=.0085)
    N = sew.normals(R["X"], S["tri"])
    f = sew.shell(S, R, split=[{"F", "B"}, {"N"}, {"H"}])
    parts = [dict(f, kind="knit"), dict(sew.border(R["X"], S["tri"], N, R["W"], th=.004, width=.014, uv=None), kind="knit")]
    return parts, S, R, fig


def outer(X, N, r=.022, up=.004):
    """only the points of folded cloth that lie on top"""
    t = sew.cKDTree(X)
    ok = np.ones(len(X), bool)
    for i, nb in enumerate(t.query_ball_point(X, r)):
        d = X[nb] - X[i]
        z = d @ N[i]
        ok[i] = not ((z > up) & (np.linalg.norm(d - np.outer(z, N[i]), axis=1) < .010)).any()
    return ok


def surface(parts, M=None, least=350):
    """what lies outside (bits with X, or pieces with V and W) as ground for the next layer: points, triangles, weights, as the person stands"""
    X, T, W, m = [], [], [], 0
    for q in parts:
        n = len(q["W"])
        if n < least:
            continue
        x = q["X"] if "X" in q else form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float))
        Q = np.asarray(q["Q"], int)
        t = Q if Q.shape[1] == 3 else np.concatenate([Q[:, :3], Q[:, [0, 2, 3]]])
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        X.append(x); T.append(t + m); W.append(np.asarray(q["W"], float)[:, :23]); m += n
    return dict(X=np.concatenate(X), T=np.concatenate(T), W=np.concatenate(W))


SCARF = {
    "hanging": dict(width=.172, folds=3, tight=.52, th=.0065, long_=(.70, .60)),
    "twice": dict(width=.205, folds=2, tight=.54, th=.0075, long_=(.36, .30), turns=2),
    "blanket": dict(width=.30, folds=4, tight=.46, th=.0085, long_=(.42, .36), turns=2, out=.018),
}


def line_of(p, kind, nb, Rc, rn, long_, side, out=0.):
    loc = lambda x, y, z: nb + Rc @ np.array([x, y, z])
    if kind == "hanging":
        pts = [loc(-side * 1.02, .20, -long_[0]), loc(-side * 1.04, .19, -.40), loc(-side, .17, -.20), loc(-side * .92, .10, -.03), loc(-rn - .030, .015, .042), loc(-rn * .75, -rn - .020, .040), loc(0, -rn - .040, .040), loc(rn * .75, -rn - .020, .040), loc(rn + .030, .015, .042), loc(side * .92, .10, -.03), loc(side, .17, -.20), loc(side * 1.04, .19, -.40), loc(side * 1.02, .20, -long_[1])]
        return curve(*pts, n=400)
    # round the neck twice: one end in front on the left, up, round behind, in front, round behind, other end in front on the right
    a = np.linspace(0, 1, 40)
    ph = math.radians(-38) - a * math.radians(724)                          # 0 = in front, negative = to the left, behind, and round
    r = rn + .046 + out + .034 * a
    x, y = r * np.sin(ph) * 1.04, r * np.cos(ph) * 1.06 + .004
    z = .052 - .034 * a + .012 * np.sin(ph * .5 + 1.) - .040 * (np.cos(ph) * .5 + .5)            # lower in front
    P = [loc(-.070, .23, -long_[0]), loc(-.068, .20, -.22), loc(-.062, .165, -.095)] + [loc(*q) for q in zip(x[2:-2], y[2:-2], z[2:-2])] + [loc(-.030, .200 + out, -.10), loc(-.010, .225 + out, -.22), loc(.004, .245, -long_[1])]
    return curve(*P, n=700)


def scarf(p, fig, low, kind="hanging", h=.0125, T=1.0, seed=4, side=.092, rho=.34, **o):
    """one thick layer with a round edge, gathered at the neck. low = list of dict(X, T, W): what it lies on, as the person stands"""
    o_calm = o.pop("calm", 0.)
    st = dict(SCARF[kind], **o)
    width, folds, tight, th, long_ = [st[a] for a in ("width", "folds", "tight", "th", "long_")]
    M = fig.M if fig.M is not None else form.stand(p)
    sk = B0.skeleton(p)
    Rc = M[J["Spine1"], :, :3]
    nb = M[J["Neck"], :, :3] @ sk[J["Neck"]] + M[J["Neck"], :, 3]
    m = form.measures(p)
    rn = m["neckcircumference"] / 200 / math.pi
    loop = kind != "hanging"
    if loop:                                                                # smaller people, smaller scarf
        k_ = min(1.05, p["H"] / 1.74) ** 1.5
        width, long_ = width * k_, tuple(a * k_ for a in long_)
    elif p.get("seed") != 101:                                              # narrow shoulders: it must end well before the armhole, the coat hangs on it otherwise
        k_ = min(1., max(.62, m["biacromialbreadth"] / 41.5) ** 1.6)
        width, side = width * k_, side * k_
    P = line_of(p, kind, nb, Rc, rn, long_, side, st.get("out", 0.))
    geo = fig.at(1.0)
    D, N, K = np.zeros(len(P)), np.zeros((len(P), 3)), np.zeros(len(P), np.int64)
    if not loop:
        for _ in range(8):                                                  # down to 2 cm over the body
            sew.skin(P, *geo, 9., D, N, K)
            P = P - N * (np.clip(D - .026, -.02, .05) * .8)[:, None]
            P = np.concatenate([P[:1], (P[:-2] + 2 * P[1:-1] + P[2:]) / 4, P[-1:]])
    else:                                                                   # and out of what is worn below
        XX = np.concatenate([q["X"] for q in low]); NN = np.concatenate([sew.normals(q["X"], q["T"]) for q in low]); tr = sew.cKDTree(XX)
        for _ in range(10):
            _, i = tr.query(P, k=6)
            z = np.einsum("nkc,nkc->nk", P[:, None] - XX[i], NN[i]).mean(1)
            P = P + NN[i].mean(1) * np.clip(.022 - z, 0, .02)[:, None]
            P = np.concatenate([P[:1], (P[:-2] + 2 * P[1:-1] + P[2:]) / 4, P[-1:]])
    sew.skin(P, *geo, 9., D, N, K)
    for _ in range(40):
        N = np.concatenate([N[:1], (N[:-2] + N[1:-1] + N[2:]) / 3, N[-1:]])
    N /= np.linalg.norm(N, axis=1)[:, None]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    L = s[-1]
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    b = np.cross(t, N); b /= np.linalg.norm(b, axis=1)[:, None]
    b *= np.sign((b[len(b) // 2] * [0, 0, 1]).sum())                         # at the nape: upwards
    C = Cut(h, seed)
    C.piece("S", dict(a=line((0, 0), (width, 0), 12), r=line((width, 0), (width, L), 60), e=line((width, L), (0, L), 12), l=line((0, L), (0, 0), 60)))
    rg = np.random.default_rng(seed)
    f1, f2 = rg.uniform(0, 6, 2)
    mid = L * (long_[0] / (long_[0] + long_[1]))
    gather = (lambda v: np.exp(-(np.abs(v - mid) / .24) ** 2.5)) if not loop else (lambda v: ss(v, long_[0] * .35, long_[0] * .95) * ss(L - v, long_[1] * .35, long_[1] * .95))
    def pl(q):
        u, v = q[:, 0], q[:, 1]
        i = lambda A: np.stack([np.interp(v, s, A[:, c]) for c in range(3)], 1)
        g = gather(v)
        k_ = 1 - (1 - tight) * g - .06
        lam = width / folds
        A = lam * k_ / math.pi * np.sqrt(np.maximum(1 / k_ ** 2 - 1, 0)) * (.80 if not loop else .55)
        ph = 2 * math.pi * u / lam + f1 + 1.1 * np.sin(v * 5 + f2)
        return i(P) + i(b) * ((u - width / 2) * k_ + .004 * np.sin(v * 9 + f2))[:, None] + i(N) * (A * np.sin(ph) + A * (.6 if not loop else 0))[:, None], i(N)
    S = C.make({"S": pl})
    B = sew.build(S, rho=rho, bend=3.0e-5 if not loop else 7e-5, stretch=2.5e-4, shear=5)
    v = np.arange(mid - .20, mid + .201, .02) if not loop else np.arange(long_[0] * .5, L - long_[1] * .5, .024)
    sidx = {}
    for e in "lr":
        q = np.unique(S["edge"][("S", e)])
        sidx[e] = (q, S["p2"][np.array([np.flatnonzero(S["weld"] == a)[0] for a in q]), 1])
    TI = np.array([[sidx[e][0][np.abs(sidx[e][1] - x).argmin()] for e in "lr"] for x in v])
    TL = -width * (1 - (1 - tight) * gather(v)) * 1.03                      # threads across keep the gathers together
    for calm in ((o_calm,) if loop else (0.,)):
        R = sew.settle(S, B, fig, under=[dict(X=q["X"], T=q["T"], gap=q.get("gap", .005)) for q in low], T=(.05, .05, T * (1.35 if loop else 1)), dt=1 / 1500., name="scarf " + kind, gap=.006, still=dict(pin=np.zeros(0, int), at=np.zeros((0, 3))), mu=.75, ties=(TI, TL, np.full(len(TL), 2e-4)), calm=calm)
        l_ = np.percentile(np.linalg.norm(R["X"][B["E"][:, 0]] - R["X"][B["E"][:, 1]], axis=1) / B["L"], [1, 99])
        tangled = bool(loop and (l_[0] < .55 or l_[1] > 1.6))
    XX, WW = np.concatenate([q["X"] for q in low]), np.concatenate([q["W"] for q in low])
    dd, i = sew.cKDTree(XX).query(R["X"], k=4)
    W = WW[i].mean(1)
    for a in ("Left", "Right"):                                             # does not go with the arms
        for n_ in ("Arm", "ForeArm", "Hand"):
            W[:, J["Spine1"]] += W[:, J[a + n_]]; W[:, J[a + n_]] = 0
    if loop:
        g = np.zeros(S["n"]); g[S["weld"]] = gather(S["p2"][:, 1])
        W = W * (1 - .7 * g[:, None]); W[:, J["Neck"]] += .7 * g
    for _ in range(14):
        W = .5 * W + .5 * B0.lap(W, B["E"])
    R["W"] = W / W.sum(1, keepdims=True)
    N = sew.normals(R["X"], S["tri"])
    R["X"] = R["X"] + N * th * .5
    R["V"] = form.unpose(fig.M, R["X"], R["W"])
    fr = []                                                                 # fringe at both ends
    for e in "ae":
        ed = S["edge"][("S", e)]
        X = R["X"][ed] - N[ed] * th * .5
        for a in np.linspace(0, len(ed) - 1, int(width / .0060)):
            i = min(int(a), len(ed) - 2); w = a - i
            x = X[i] * (1 - w) + X[i + 1] * w
            l = rg.uniform(.050, .068)
            j = rg.normal(0, .006, (4, 3)); j[0] = 0
            y = x + np.array([0, 0, -1.0]) * (np.linspace(0, 1, 4) * l)[:, None] + np.cumsum(j, 0) * .5
            fr.append(sew.tube(y, np.array([.0015, .0021, .0018, .0008]), np.repeat(R["W"][ed[i]][None], 4, 0), 4))
    sh = sew.shell(S, R)
    fringe = sew.join_pieces([dict(q, V=q["X"]) for q in fr]); fringe["seam"] = np.full(len(fringe["X"]), .04)
    parts = [dict(sh, kind="scarf"), dict(sew.border(R["X"], S["tri"], N, R["W"], th=th, width=.030, round_=.75), kind="scarf"), dict(fringe, kind="scarf")]
    D, Nb, K = np.zeros(S["n"]), np.zeros((S["n"], 3)), np.zeros(S["n"], np.int64)
    sew.skin(R["X"], *geo, 9., D, Nb, K)
    ok = outer(R["X"], Nb)                                                  # what the coat has to lie on
    return parts, S, R, dict(X=R["X"][ok], V=R["V"][ok], W=R["W"][ok], N=Nb[ok], M=fig.M, tangled=tangled)


def make_shirt(p, under=(), tie=False, h=.0145, T=(.6, .7, .6)):
    """what is seen of a shirt in an open coat: front and back, stand, collar, button strip, tie with knot"""
    C, pl, info = sweater(p, h, ease=.11, length_=.72, neck=(-.004, .0), rib=.026, drop=.052)
    S = C.make(pl)
    B = sew.build(S, rho=.16, bend=.7e-5, stretch=1.5e-4, shear=8, per={"N": dict(bend=9e-5, rho=.3)}, shrink={"N": (.97, 1.)})
    fig = sew.Figure(p)
    R = sew.settle(S, B, fig, under=under, T=T, name="shirt", gap=.0065)
    parts = [dict(sew.shell(S, R, split=[{"F", "B"}, {"N"}, {"H"}]), kind="shirt")]
    on = sew.On(S, R)
    # collar: leaf that falls from the upper edge of the stand
    e = S["edge"][("N", "top")]
    q = S["p2"][[np.flatnonzero((S["weld"] == a) & (S["panel"] == S["names"].index("N")))[0] for a in e], 0]
    o = np.argsort(q); e, q = e[o], q[o]
    lf, tot = info["lf"], q[-1]
    ring = R["X"][e]
    u = (q - lf / 2) % tot                                                   # 0 in front in the middle, runs to the right, round the back
    o = np.argsort(u); ring, u = ring[o], u[o]
    keep = np.r_[True, np.diff(u) > 1e-5]; ring, u = ring[keep], u[keep]
    n = 72
    a = np.linspace(.004, tot - .004, n)
    U = np.r_[u - tot, u, u + tot]; Rg = np.concatenate([ring] * 3)
    P = np.stack([np.interp(a, U, Rg[:, c]) for c in range(3)], 1)
    for _ in range(3):
        P[1:-1] = .5 * P[1:-1] + .25 * (P[2:] + P[:-2])
    ctr = P.mean(0)
    up = R["M"][J["Neck"], :, :3] @ np.array([0, -.10, 1.]); up /= np.linalg.norm(up)
    ho = P - ctr; ho -= (ho @ up)[:, None] * up; ho /= np.linalg.norm(ho, axis=1)[:, None]
    fw = R["M"][J["Spine1"], :, :3] @ np.array([0, 1., 0])
    d = np.minimum(a, tot - a)
    fl = .040 + .036 * (1 - ss(d, .0, .085))
    tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    tg *= np.where(a < tot / 2, 1, -1)[:, None]
    t = np.linspace(0, 1, 8)
    X = []
    XX, NN = R["X"], on.N
    for t_ in t:
        x = P + up * .0025 + ho * (.0022 + .0040 * ss(t_, 0, .2))[..., None] + (ho * .34 - up * .94) * (fl * t_)[:, None] + tg * ((.020 * (1 - ss(d, 0, .06))) * t_)[:, None]
        _, i = on.tree.query(x)
        z = ((x - XX[i]) * NN[i]).sum(1)
        x = x + NN[i] * np.maximum(.0055 - z, 0)[:, None] * (t_ > .1)
        X.append(x)
    X = np.array(X)
    for _ in range(2):
        X[1:-1, 1:-1] = .5 * X[1:-1, 1:-1] + .125 * (X[2:, 1:-1] + X[:-2, 1:-1] + X[1:-1, 2:] + X[1:-1, :-2])
    X = X.reshape(-1, 3)
    i, j = [q_.ravel() for q_ in np.meshgrid(np.arange(7), np.arange(n - 1), indexing="ij")]
    Q = np.stack([i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j], 1)
    Tq = np.concatenate([Q[:, :3], Q[:, [0, 2, 3]]])
    Nn = sew.normals(X, Tq)
    if (Nn * np.tile(ho, (8, 1))).sum() < 0:
        Tq = Tq[:, ::-1]; Nn = -Nn
    W = on.near(X, 6)
    dd = np.minimum(np.tile(t[:, None], (1, n)) * 0 + (1 - t)[:, None] * fl[None], np.tile(a, (8, 1)))
    parts.append(dict(X=X, V=X, W=W, Q=Tq, uv=np.stack([np.tile(a, 8), np.repeat(t, n) * .05], 1), seam=np.abs(np.minimum(dd, np.tile(tot - a, (8, 1))).ravel() - .005) + .0006, kind="shirt"))
    parts.append(dict(sew.border(X, Tq, Nn, W, th=.0022, width=.012), kind="shirt"))
    f0 = info["fy"]
    if not tie:                                                             # button strip and buttons
        y = np.linspace(f0 - .004, f0 - .40, 40)
        A, Na, Wa, ex, ey = on.at("F", np.stack([0 * y, y], 1))
        from crowd2.coat import strip
        parts.append(dict(strip(A + Na * .0006, Na, .032, Wa, .0014), kind="shirt"))
        for y in np.arange(f0 - .055, f0 - .38, -.085):
            parts.append(dict(sew.button(on, "F", (0, y), r=.0056, th=.002, lift=.0022), kind="shirtbutton"))
    else:
        from crowd2.coat import strip
        y = np.linspace(f0 - .012, f0 - .50, 46)
        A, Na, Wa, ex, ey = on.at("F", np.stack([.004 * np.sin((f0 - y) * 7), y], 1))
        for _ in range(6):
            A[1:-1] = .5 * A[1:-1] + .25 * (A[2:] + A[:-2]); Na[1:-1] = .5 * Na[1:-1] + .25 * (Na[2:] + Na[:-2])
        A = A + Na * (.007 + .008 * (1 - ss(f0 - y, 0, .06)))[:, None]
        w = np.interp(f0 - y, [0, .03, .12, .42, .47, .5], [.030, .034, .046, .085, .060, .006])
        parts.append(dict(strip(A, Na, w, Wa, .0042), kind="tie"))
        k0 = P[[0, -1]].mean(0) - up * .004 + ho[[0, -1]].mean(0) * .010       # knot
        s_ = np.linspace(-1, 1, 11)
        dn = A[4] - k0; dn /= np.linalg.norm(dn)
        X = k0 + dn * (.017 + .019 * s_)[:, None] + fw * (.010 * np.sqrt(np.maximum(1 - (s_ * .96) ** 2, 0)) - .002)[:, None]
        parts.append(dict(strip(X, np.repeat(fw[None], 11, 0) - dn * s_[:, None] * .6, .037 - .013 * ss(s_, -1, 1), np.repeat(on.near(k0[None]), 11, 0), .010), kind="tie"))
    return parts, S, R, fig


if __name__ == "__main__":
    from crowd2 import cast2, legs, peek
    p = cast2.CAST["n01"]
    P, S, R, fig = make_sweater(p)
    q, S2, R2, top = scarf(p, fig, [dict(X=R["X"], T=S["tri"], W=R["W"])])
    V, Q, W = form.mesh(p, .016)
    C = dict(knit=(.16, .10, .07), scarf=(.32, .30, .26))
    L = [(form.pose(R["M"], V, W), Q, (.45, .4, .36))] + [(x["X"], x["Q"], C[x["kind"]]) for x in P + q]
    print("points", [len(x["X"]) for x in P + q], "on top", len(top["X"]))
    peek.show("knit", L, yaws=(180, 135, 0), px=900, box=(-.36, .36, .74, 1.62))
