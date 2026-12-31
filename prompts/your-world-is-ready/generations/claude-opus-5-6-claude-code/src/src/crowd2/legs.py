"""Trousers and jeans: two front and two back pieces, crease, hem that breaks on the shoe, waistband hidden or shown."""
import math
import sys

sys.path.insert(0, "/root/worlds/src")
import numpy as np

from crowd2 import form, sew
from crowd2.sew import Cut, bez, curve, line, ss
from people import body as B0
from people.mocap import J

KIND = {  # ease at the seat, girth at the knee and at the hem (parts of the size), height of the waist, crease, weight kg/m2, bending, length over the floor, extra length
    "suit": dict(seat=.085, knee=.455, hem=.395, waist=.600, crease=True, rho=.27, bend=1.1e-5, floor=.026, extra=-.002, shear=12),
    "straight jeans": dict(seat=.050, knee=.420, hem=.395, waist=.585, crease=False, rho=.42, bend=3.2e-5, floor=.022, extra=.010, shear=7),
    "slim jeans": dict(seat=.020, knee=.375, hem=.330, waist=.585, crease=False, rho=.38, bend=2.6e-5, floor=.055, extra=.018, shear=7),
    "leggings": dict(seat=-.055, knee=.335, hem=.235, waist=.600, crease=False, rho=.22, bend=.5e-5, floor=.050, extra=.010, shear=1.5),
    "skirt tights": dict(seat=-.055, knee=.325, hem=.225, waist=.600, crease=False, rho=.16, bend=.3e-5, floor=.050, extra=.010, shear=1.2),
    "wide": dict(seat=.110, knee=.560, hem=.560, waist=.615, crease=False, rho=.25, bend=.9e-5, floor=.016, extra=-.004, shear=14),
}


def shoes(p, sole=.026, r=1.0):
    """room that the shoe takes, for the cloth to break on"""
    S, k = B0.skeleton(p), p["H"] / 1.78
    L = []
    for n in ("Left", "Right"):
        f, t = S[J[n + "Foot"]], S[J[n + "ToeBase"]]
        x = np.array([f[0], 0, 0])
        y = lambda a, z: x + np.array([0, f[1] + a * k, z * k])
        L.append((n + "Foot", y(-.004, .115), y(-.006, .070), (.042 * k * r, .048 * k * r), (.040 * k * r, .050 * k * r), dict(g=5)))
        L.append((n + "Foot", y(-.028, .062), y(-.030, .030), (.036 * k, .042 * k), (.038 * k, .044 * k), dict(g=5)))
        L.append((n + "Foot", y(.020, .078), y(.105, .046), (.038 * k, .034 * k), (.045 * k, .026 * k), dict(g=5)))
        L.append((n + "Foot", y(.105, .044), y(.185, .036), (.045 * k, .026 * k), (.036 * k, .020 * k), dict(g=5)))
    return L


def cut(p, kind="suit", h=.012, seed=3):
    m, S, K = form.measures(p), B0.skeleton(p), dict(KIND[kind])
    k = p["H"] / 1.78
    hip = m["buttockcircumference"] / 100
    zw, zc = K["waist"] * p["H"], m["crotchheight"] / 100 - .004
    rise = zw - zc
    w0 = (m["waistcircumference"] / 100 * 1.0 + (hip - m["waistcircumference"] / 100) * np.interp(K["waist"], [.55, .61], [.55, 0])) + .02
    g = hip + K["seat"]
    qf, qb = g / 4 - .008, g / 4 + .008
    ef, eb = hip / 21, hip / 9.6                                              # how far the pieces reach between the legs
    zk = S[J["LeftLeg"]][2]
    gk = (hip / 1.0) ** .5 * K["knee"] * k ** .3
    gh = (hip / 1.0) ** .4 * K["hem"] * k ** .3
    yk, yh = zk - zw, K["floor"] - zw - K["extra"]
    C = Cut(h, seed)
    tf, tb = qf + ef, qb + eb
    F = dict(cf=-tf / 2 + ef, cr=-tf / 2, hip=tf / 2, knee=gk / 4 - .008, hem=gh / 4 - .008)
    Bk = dict(cb=-tb / 2 + eb - .012, cr=-tb / 2 - .004, hip=tb / 2 - .006, knee=gk / 4 + .008, hem=gh / 4 + .008)
    wf, wb = w0 / 4 - .004, w0 / 4 + .004
    hy = -rise * .74                                                         # height of the widest place
    for s in "RL":
        cf = np.array([F["cf"] + .010, 0.])
        side = np.array([cf[0] + wf, .004])
        e = dict(waist=line(cf, side, 16), out=np.concatenate([bez(side, side + (.012, -.05), (F["hip"], hy + .05), (F["hip"], hy), 24)[:-1], bez((F["hip"], hy), (F["hip"] - .001, hy - .12), (F["knee"] + .012, yk + .13), (F["knee"], yk), 40)[:-1], line((F["knee"], yk), (F["hem"], yh), 24)]),
                 hem=line((F["hem"], yh), (-F["hem"], yh), 16),
                 ins=np.concatenate([line((-F["hem"], yh), (-F["knee"], yk), 24)[:-1], bez((-F["knee"], yk), (-F["knee"] - .010, yk + .12), (F["cr"] + .018, -rise - .07), (F["cr"], -rise), 40)]),
                 fork=np.concatenate([bez((F["cr"], -rise), (F["cf"] - .012, -rise + .002), (F["cf"], -rise + .030), (F["cf"], -rise + .075), 20)[:-1], line((F["cf"], -rise + .075), cf, 14)]))
        ln = [line((0, yh), (0, -rise * .55), 60)] if K["crease"] else []
        C.piece("F" + s, e, lines=ln)
        cb = np.array([Bk["cb"] + .045, .030])
        sb = np.array([cb[0] + math.sqrt(max(wb ** 2 - .030 ** 2, .01)), .004])
        e = dict(waist=line(cb, sb, 16), out=np.concatenate([bez(sb, sb + (.010, -.05), (Bk["hip"], hy + .05), (Bk["hip"], hy), 24)[:-1], bez((Bk["hip"], hy), (Bk["hip"] - .002, hy - .12), (Bk["knee"] + .014, yk + .13), (Bk["knee"], yk), 40)[:-1], line((Bk["knee"], yk), (Bk["hem"], yh), 24)]),
                 hem=line((Bk["hem"], yh), (-Bk["hem"], yh), 16),
                 ins=np.concatenate([line((-Bk["hem"], yh), (-Bk["knee"], yk), 24)[:-1], bez((-Bk["knee"], yk), (-Bk["knee"] - .016, yk + .12), (Bk["cr"] + .030, -rise - .08), (Bk["cr"], -rise - .010), 40)]),
                 fork=np.concatenate([bez((Bk["cr"], -rise - .010), (Bk["cb"] - .040, -rise - .006), (Bk["cb"] - .004, -rise + .020), (Bk["cb"] + .006, -rise + .080), 24)[:-1], line((Bk["cb"] + .006, -rise + .080), cb, 14)]))
        ln = [line((0, yh), (0, -rise * .80), 60)] if K["crease"] else []
        C.piece("B" + s, e, lines=ln)
        C.sew("F" + s, "out", "B" + s, "out"); C.sew("F" + s, "ins", "B" + s, "ins")
    C.sew("FR", "fork", "FL", "fork"); C.sew("BR", "fork", "BL", "fork")
    # places
    T, kk = form._fit(form.key(p))
    place = {}
    for s, q in (("R", 1), ("L", -1)):
        n = "Right" if q > 0 else "Left"
        for a in "FB":
            E = C.P[a + s]["E"]
            o_, i_ = E["out"], np.concatenate([E["ins"], E["fork"][1:]])
            oo, ii = o_[np.argsort(o_[:, 1])], i_[np.argsort(i_[:, 1])]
            def pl(P, a=a, q=q, n=n, oo=oo, ii=ii):
                x, y = P.T
                z = zw + y
                z = np.where(z < .035, .035 + (z - .035) * .3, z)
                hi, lo = np.interp(y, oo[:, 1], oo[:, 0]), np.interp(y, ii[:, 1], ii[:, 0])
                u = np.clip((x - lo) / (hi - lo), -.05, 1.05)                    # 0 at the inside, 1 at the side
                ax = np.stack([np.interp(z, [0, S[J[n + "Foot"]][2], S[J[n + "Leg"]][2], S[J[n + "UpLeg"]][2]], [S[J[n + b]][i] for b in ("Foot", "Foot", "Leg", "UpLeg")]) for i in (0, 1)], 1)
                r = np.interp(z, [0, zk, zc, zc + .1], [gh / 6.283 * 1.02, gk / 6.283 * 1.02, (tf + tb) / 6.283 * .98, (tf + tb) / 6.283])
                ph = (u * 2 - 1) * math.pi / 2                                    # -90 inside .. +90 outside
                sg = 1 if a == "F" else -1
                L = np.stack([ax[:, 0] + q * r * np.sin(ph), ax[:, 1] + .012 * ss(-z, -.1, 0) + sg * r * np.cos(ph) * 1.02, z], 1)
                nl = np.stack([q * np.sin(ph), sg * np.cos(ph), 0 * z], 1)
                ps = u * math.pi / 2
                A = g / 6.283 * 1.15; D = g / 6.283 * .85
                kz = np.interp(z, [zc, zw], [1, .5 * (1 + w0 / g)])
                U = np.stack([q * A * np.sin(ps) * kz, -.012 + sg * D * np.cos(ps) * kz, z], 1)
                nu = np.stack([q * np.sin(ps), sg * np.cos(ps), 0 * z], 1)
                w = ss(z, zc - .01, zc + .09)[:, None]
                return L * (1 - w) + U * w, nl * (1 - w) + nu * w
            place[a + s] = pl
    return C, place, dict(zw=zw, zc=zc, rise=rise, g=g, gk=gk, gh=gh, yk=yk, yh=yh, F=F, B=Bk, hy=hy, K=K)


def make(p, kind="suit", h=.012, sole=.026, T=(.7, .8, .9)):
    C, pl, info = cut(p, kind, h)
    S = C.make(pl)
    K = info["K"]
    skin_ = kind in ("leggings", "skirt tights")                              # goes into the shoe
    fig = sew.Figure(p, () if skin_ else shoes(p))
    B = sew.build(S, rho=K["rho"], bend=K["bend"], shear=K["shear"])
    ties = None
    if K["crease"]:                                                          # pressed crease: no stiffness across the line, the two sides are drawn together
        P2 = S["p2"]
        pn = S["panel"]
        on = (np.abs(P2[:, 0]) < 1e-6) & (P2[:, 1] < -info["rise"] * .5)
        inv = np.zeros(S["n"], bool)
        inv[S["weld"][on]] = True
        c = inv[B["H"][:, 0]] & inv[B["H"][:, 1]]
        a, b = B["H"][c, 2], B["H"][c, 3]
        up = np.zeros(S["n"]); up[S["weld"]] = P2[:, 1]
        w2 = np.zeros((S["n"], 2)); w2[S["weld"]] = P2
        d = np.linalg.norm(w2[a] - w2[b], axis=1)
        fade = np.clip((-info["rise"] * .5 - up[a]) / .12, 0, 1)
        TI, TL, TC = [np.stack([a, b], 1)], [d * (1 - .13 * fade)], [np.full(len(a), 3e-4)]
        for i in range(4):                                                  # the edge itself runs straight
            q = np.flatnonzero(on & (pn == i))
            q = q[np.argsort(P2[q, 1])]
            for j in (2, 3):
                TI.append(np.stack([S["weld"][q[:-j]], S["weld"][q[j:]]], 1)); TL.append(P2[q[j:], 1] - P2[q[:-j], 1]); TC.append(np.full(len(q) - j, 1e-4))
        ties = (np.concatenate(TI), np.concatenate(TL), np.concatenate(TC))
        B["al"][c] *= 60
    waist = np.unique(np.concatenate([S["edge"][(a + s, "waist")] for a in "FB" for s in "RL"]))
    un = []
    try:                                                                    # the finished shoe is a body too: the hem lies on it, 4 mm away
        from crowd2 import knit, shoes as shop
        for q in (() if skin_ else shop.pair(p)):
            if len(q["V"]) > 150:
                s_ = knit.surface([dict(q, X=np.asarray(q["V"], float))], least=0)
                un.append(dict(V=s_["X"], T=s_["T"], W=s_["W"], gap=.0045))
    except Exception as e:
        print("no shoe to lie on:", type(e).__name__, e, flush=True)
    R = sew.settle(S, B, fig, under=un, T=T, name=kind, gap=.0035, pins=[(waist, .25)], ties=ties, mu=.30)
    if K["crease"]:
        ln = []
        for i in range(4):
            q = np.flatnonzero(on & (pn == i))
            ln.append(S["weld"][q[np.argsort(P2[q, 1])]])
        R = sew.straighten(S, R, ln, 16, .020)
    return S, R, fig, info


def waistbelt(S, R, w=.033):
    """belt round the waist of the trousers, with buckle and end: list of bits, and the height of its upper edge as a function of the place"""
    from crowd2.coat import strip
    q = np.unique(np.concatenate([S["edge"][(a + s, "waist")] for a in "FB" for s in "RL"]))
    X, M = R["X"][q], R["M"]
    H = M[J["Hips"], :, :3]
    up, fw, sd = H @ np.array([0, 0, 1.]), H @ np.array([0, 1., 0]), H @ np.array([1., 0, 0])
    c = X.mean(0)
    v = X - c
    an, r, z = np.arctan2(v @ sd, v @ fw), np.hypot(v @ sd, v @ fw), v @ up
    t = np.linspace(-math.pi, math.pi, 121)
    df = np.abs((an[None] - t[:, None] + math.pi) % (2 * math.pi) - math.pi)
    k = np.exp(-(df / .10) ** 2) + 1e-9
    rr, zz = (k * r).sum(1) / k.sum(1), (k * z).sum(1) / k.sum(1)
    for _ in range(8):
        for y in (rr, zz):
            y[:] = .5 * y + .25 * (np.r_[y[-2], y[:-1]] + np.r_[y[1:], y[1]])
    N = np.sin(t)[:, None] * sd + np.cos(t)[:, None] * fw
    P = c + N * (rr + .0085)[:, None] + up * (zz - w * .55)[:, None]
    W = np.repeat(R["W"][q].mean(0)[None], len(P), 0)
    v_ = np.abs(t) < .85                                                   # only what an open coat can show
    L = [dict(strip(P[v_], N[v_], w, W[v_], .0032), kind="belt")]
    f = np.abs(t).argmin()
    a = P[f] + N[f] * .0042                                                  # buckle: frame and tongue
    bw, bh = .020, .021
    for p0, p1 in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, 0), (1, 0))):
        A = np.stack([a + sd * bw * (p0[0] + (p1[0] - p0[0]) * u) + up * bh * (p0[1] + (p1[1] - p0[1]) * u) for u in np.linspace(0, 1, 5)])
        L.append(dict(sew.tube(A, .0019, W[:5], 6), kind="buckle"))
    out = lambda x: np.stack([(x - c) @ sd, (x - c) @ fw], 1)
    def tuck(X):                                                            # the shirt goes in behind the belt
        h, o = top(X), out(X)
        r = np.linalg.norm(o, axis=1) + 1e-9
        lim = np.interp(np.arctan2(o[:, 0], o[:, 1]), t, rr) + .0050 + 1.3 * np.maximum(h - .010, 0)
        o /= r[:, None]
        return X - (o[:, :1] * sd + o[:, 1:] * fw) * np.maximum(r - lim, 0)[:, None]
    top = lambda x: ((x - c) @ up) - np.interp(np.arctan2((x - c) @ sd, (x - c) @ fw), t, zz - w * .55)
    return L, top, tuck


def finish(S, R, info):
    N = sew.normals(R["X"], S["tri"])
    f = sew.shell(S, R, split=[{"FR", "BR"}, {"FL", "BL"}])
    skip = np.unique(np.concatenate([S["edge"][(a + s, "waist")] for a in "FB" for s in "RL"]))
    return [dict(f, kind="cloth"), dict(sew.border(R["X"], S["tri"], N, R["W"], th=.0028, width=.025, skip=skip), kind="cloth")]


if __name__ == "__main__":
    from crowd2 import cast2, peek
    a = sys.argv[1:] or ["n01"]
    p = cast2.CAST[a[0]]
    if form.recorded(p) is None and form.stance(a[0]) is not None:
        form._st.clear()
    S, R, fig, info = make(p, p["bottom"], h=float(a[1]) if len(a) > 1 else .012)
    parts = finish(S, R, info)
    V, Q, W = form.mesh(p, .016)
    L = [(form.pose(R["M"], V, W), Q, (.45, .4, .36))] + [(q["X"], q["Q"], (.12, .13, .17)) for q in parts]
    print({k: np.round(v, 3) for k, v in info.items() if not isinstance(v, dict)}, "points", sum(len(q["X"]) for q in parts))
    peek.show("legs_" + a[0], L, yaws=(180, 135, 90, 0), px=700, box=(-.40, .40, -.04, 1.16))
