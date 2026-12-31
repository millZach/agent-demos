"""Tailored coats: back, fronts, two-piece sleeves, lapels, collar. Pattern in metres from the body measures of form.py."""
import math
import sys

sys.path.insert(0, "/root/worlds/src")
import numpy as np

from crowd2 import form, sew
from crowd2.sew import Cut, bez, curve, even, length, line, split, ss
from people import body as B0
from people.mocap import J


def trunk(p, wrap, y0=None):
    """places of the trunk: wrap(name) -> (side, front?). half circle by the length of the arc of an ellipse; above the armhole the pieces go flat towards the shoulder line"""


def ellipse(a, b, n=400):
    t = np.linspace(0, math.pi, n)
    q = np.stack([a * np.sin(t), b * np.cos(t)], 1)                       # from the front (0, b) round the right side to the back (0, -b)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return s, q


def room(p, a, b, cy, gap=.012):
    """the ellipse a garment hangs on at the start has to be wider than the body (belly, seat)"""
    V, _, W = form.mesh(p, .03)
    t = W[:, [J[n] for n in ("Hips", "LowerBack", "Spine", "Spine1", "LeftUpLeg", "RightUpLeg") if n in J]].sum(1) > .8
    z = V[:, 2] / p["H"]
    q = V[t & (z > .47) & (z < .76)]
    lo, hi = q.min(0), q.max(0)
    return max(a, hi[0] + gap, -lo[0] + gap), max(b, (hi[1] - lo[1]) / 2 + gap), cy if (hi[1] - lo[1]) / 2 + gap < b and max(hi[1] - cy, cy - lo[1]) + gap < b else (hi[1] + lo[1]) / 2


def body_place(p, m, side, front, half, a, b, cy, zn, sc_y, tip_y, seam, at, shift=0.0, shoulder_y=-.018):
    """x = distance from the middle (front or back), y = height against the nape. side +1 = right (x > 0)
    seam = line of the side seam (points), at = where it lies on the half circle, counted from the front"""
    sy, sx = seam[np.argsort(seam[:, 1])].T[::-1]
    s, q = ellipse(a, b)
    q = q.copy()

    def f(P):
        x, y = P.T
        w_ = np.where(y < sc_y, np.interp(y, sy, sx), np.interp(sc_y, sy, sx))
        u = shift + x / w_ * (at - shift) if front else half - x / w_ * (half - at)
        u = u * s[-1] / half
        X = np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
        over = np.where(u < 0, u, np.where(u > s[-1], u - s[-1], 0))
        X[:, 0] += over if front else -over
        nx = np.stack([X[:, 0] / a ** 2, X[:, 1] / b ** 2], 1)
        nx /= np.linalg.norm(nx, axis=1)[:, None] + 1e-9
        k = ss(y, sc_y + .015, tip_y + .02)
        fl = np.stack([x + shift * .5 * (1 - k), np.full(len(x), 0.) + np.where(front, 1, -1) * (.115 * (1 - k) + .012)], 1)
        w = ss(y, sc_y - .01, sc_y + .10)
        Y = X * (1 - w[:, None]) + (fl + [0, 0]) * w[:, None]
        yc = cy * (1 - k) + (shoulder_y) * k
        out = np.stack([side * Y[:, 0], Y[:, 1] + yc, zn + y + .022], 1)
        n = np.stack([side * nx[:, 0] * (1 - w), nx[:, 1] * (1 - w) + (1 if front else -1) * w, .4 * k], 1)
        return out, n
    return f


def sleeve_place(p, side, circ_top, circ_bot, L, drop, wide, start):
    """tube round the arm; across: number runs from the front seam over the outside to the back seam. wide = arc (degrees from, to)"""
    S = B0.skeleton(p)
    n = "Right" if side > 0 else "Left"
    a, e, h = S[J[n + "Arm"]], S[J[n + "ForeArm"]], S[J[n + "Hand"]]
    d = (e - a) / np.linalg.norm(e - a)
    o = np.array([side * math.sin(B0.ARM), 0, math.cos(B0.ARM)])
    f = np.array([0, 1.0, 0])

    def g(P, ang):
        y = P[:, 1]                                                        # 0 at the top of the cap, down negative
        t = -y - start
        r = np.interp(-y, [0, drop, L], [circ_top / 6.6, circ_top / 6.283, circ_bot / 6.283])
        c = a + d * t[:, None]
        v = np.cos(ang)[:, None] * o + np.sin(ang)[:, None] * f
        return c + v * r[:, None], v
    return g


STYLE = {  # length and button for 1.81 m; open = half the gap in front, closed = the fronts lie over each other; edge = how far a front reaches over the middle; lapel = width, (where the collar begins, length of its point), how far it points up
    "overcoat open": dict(length=.99, ease=.20, open=.065, button=-.42, buttons=3, pocket="welt", cuff=3, breast=True),
    "overcoat closed": dict(length=1.02, ease=.17, closed=True, button=-.33, buttons=3, pocket="flap", cuff=3, breast=True),
    "wool coat closed": dict(length=.93, ease=.19, closed=True, button=-.215, buttons=4, pocket="flap", cuff=0, flare=.035, lapel=dict(wide=.075, notch=(.52, .046), fall=.060), step=.135),
    "wrap coat": dict(length=.985, ease=.22, closed=True, edge=.105, button=-.40, buttons=0, belt=True, pocket="patch", cuff=0, flare=.03, lapel=dict(wide=.118, notch=(.62, .050), fall=.062), pad=.003),
    "double-breasted coat": dict(length=.985, ease=.16, closed=True, edge=.085, button=-.36, buttons=3, double=.060, pocket="flap", cuff=3, lapel=dict(wide=.112, notch=(.66, .034), peak=.026), step=.115),
    "suit jacket": dict(length=.765, ease=.115, open=.020, button=-.43, buttons=2, pocket="flap", cuff=4, breast=True, rho=.34, bend=2.6e-5, lapel=dict(wide=.082, notch=(.60, .036), fall=.042, stand_=.030), step=.105, wrist=.275, pad=.008, round=.05),
}


FREE = (129, 143)                                                           # n29, n43


def style(p, **o):
    s = dict(edge=.030, open=.0, closed=False, double=0, belt=False, flare=0., cuff=0, breast=False, rho=.55, bend=4e-5, lapel={}, step=.125, wrist=.305, pad=.010, round=0)
    s.update(STYLE.get(p.get("top"), STYLE["overcoat open"])); s.update(p.get("coat") or {}); s.update(o)
    if p.get("seed") == 101 and "hook" not in s:                              # P1 was accepted as he fell the first time
        s["hook"] = True
    if p.get("seed") == 116:                                                 # turns and bends a lot: the slit at the back would fold over
        s.setdefault("whole", True)
    s["over"] = "R" if p.get("sex", 0) > .5 else "L"                        # which front lies on top
    return s


def overcoat(p, h=.012, st=None, seed=1):
    """returns Cut and places. x from the middle outwards, y from the nape downwards (negative)"""
    st = st or style(p)
    m = form.measures(p)
    k = p["H"] / 1.81
    length_, ease, open_, button, ed = st["length"] * k, st["ease"], st["open"], st["button"] * k, st["edge"]
    chest = max(m["chestcircumference"], m["waistcircumference"] + 2, m["buttockcircumference"] - 4) / 100 + ease
    half = chest / 2
    bk, fr = half * .485, half * .515                                      # half widths of back and front at the armhole
    nw = m["neckcircumferencebase"] / 100 / 5.0 + .004
    sl = m["shoulderlength"] / 100 + .014
    bw = m["biacromialbreadth"] / 200 + .021                               # where the sleeve is set in
    sc = -.250 * k                                                         # depth of the armhole
    a_ = math.asin(min(.5, .055 / sl))
    tipB = np.array([bw, .022 - math.sqrt(max(sl ** 2 - (bw - nw) ** 2, .0004))])
    nB = np.array([nw, .022])
    nF = np.array([nw, .020])
    tipF = np.array([bw - .008, tipB[1] - .010])
    nF = tipF + (nF - tipF) / np.linalg.norm(nF - tipF) * np.linalg.norm(nB - tipB)
    wy, hy, by = -.41 * k, -.66 * k, -length_
    C = Cut(h, seed)
    vent = -.60 * k
    # back, two halves with a seam in the middle and a slit; the left half lies over the right one there
    ahB = curve(tipB, (tipB[0] - .014, tipB[1] - .09), (tipB[0] - .004, sc + .060), (bk, sc))
    ahF = curve(tipF, (tipF[0] - .028, tipF[1] - .08), (tipF[0] - .020, sc + .070), (tipF[0] + .030, sc + .016), (fr, sc))
    fl_ = st["flare"]
    # sleeve
    Ls = (m["acromialheight"] * 0 + m["shoulderelbowlength"] + m["radialestylionlength"]) / 100 + .012
    La = length(ahB) + length(ahF)
    bic, wri = .435 * k ** .5 * (1 + .4 * (m["bicepscircumferenceflexed"] / 34 - 1)), st["wrist"] * k ** .5
    def sleeve(cap):
        wo, wu = bic * .58, bic * .42                                       # outer and under part
        fs, bs = np.array([wo * .5, -cap * .74]), np.array([-wo * .5, -cap * .50])                       # tops of the front and the back seam
        cF = bez((0, 0), (wo * .30, .000), (wo * .44, -cap * .34), fs)
        cB = bez((0, 0), (-wo * .30, .000), (-wo * .46, -cap * .18), bs)
        ufs, ubs = np.array([wu * .5, fs[1]]), np.array([-wu * .5, bs[1]])
        sco = bez(ufs, (wu * .34, -cap * 1.02), (-wu * .10, -cap * 1.13), ubs, 80)
        return wo, wu, cF, cB, sco
    lo, hi = .08, .26
    for _ in range(40):
        c = (lo + hi) / 2
        wo, wu, cF, cB, sco = sleeve(c)
        if length(cF) + length(cB) + length(sco) < La * 1.045:
            lo = c
        else:
            hi = c
    cap = c
    fB, bB = length(cF) / 1.06, length(cB) / 1.075                         # the head of the sleeve is eased in
    ahF1, ahF2 = split(ahF, fB)
    ahB1, ahB2 = split(ahB, bB)
    scF, scB = split(sco, length(sco) * length(ahF2) / (length(ahF2) + length(ahB2)))
    bend = lambda y: .030 * ss(-y, .28, Ls) + .012 * np.sin(np.clip(-y / Ls, 0, 1) * math.pi) * 0            # the sleeve swings forward from the elbow down
    def seam(x0, y0, x1, n=40):
        y = np.linspace(y0, -Ls, n)
        t = (y - y0) / (-Ls - y0)
        return np.stack([x0 + (x1 - x0) * t + bend(y) - bend(np.array([y0])), y], 1)
    so, su = wri * .56, wri * .44
    for s, q in (("R", 1), ("L", -1)):
        ext = .042 if s == "L" and not st["closed"] and not st.get("whole") else .0                 # closed coats: the seam goes down to the hem, a slit would catch on the legs
        # back
        cbs = curve((0, 0), (0, -.10), (.004, wy + .06), (.010, wy), (.004, vent))
        slit = line((.004 - 0, vent), (.004 - ext, vent - .030), 6) if ext else line((.004, vent), (.004, vent - .030), 6)
        e = dict(cb=cbs, slit=slit, slit2=line((.004 - ext, vent - .030), (.002 - ext, by), 30), hem=line((.002 - ext, by), (bk + .018 + fl_, by + .004), 30),
                 side=curve((bk + .018 + fl_, by + .004), (bk + .008 + fl_ * .35, hy), (bk - .016, wy), (bk, sc)), ah2=ahB2[::-1], ah1=ahB1[::-1], sh=line(tipB, nB, 20), neck=bez(nB, (nw - .010, .004), (nw * .5, 0), (0, 0)))
        C.piece("B" + s, e)
        # front, cut along the line where the lapel rolls
        br = np.array([-ed, button])
        go = np.array([nw * .62, -.062])
        roll = line(br, go, 40) + np.stack([.004 * np.sin(np.linspace(0, math.pi, 40)), np.zeros(40)], 1)
        e = dict(edge=curve((-ed, by - .006), (-ed - .001, (by + button) / 2), (-ed, button)) if not st["round"] else np.concatenate([bez((-ed + st["round"] * 1.3, by - .006), (-ed + st["round"] * .5, by - .004), (-ed + .004, by + st["round"] * .5), (-ed, by + st["round"] * 2.2), 24)[:-1], line((-ed, by + st["round"] * 2.2), (-ed, button), 20)]), roll=roll, neck=bez(go, (nw * .74, -.045), (nw * .96, -.02), nF), sh=line(nF, tipF, 20), ah1=ahF1, ah2=ahF2,
                 side=curve((fr, sc), (fr - .012, wy), (fr + .006 + fl_ * .35, hy), (fr + .016 + fl_, by + .004)), hem=line((fr + .016 + fl_, by + .004), (-ed + st["round"] * 1.3, by - .006), 30))
        C.piece("F" + s, e)
        C.sew("F" + s, "side", "B" + s, "side"); C.sew("F" + s, "sh", "B" + s, "sh")
        # sleeve
        fsm, bsm = seam(wo * .5, cF[-1][1], so * .5), seam(-wo * .5, cB[-1][1], -so * .5)
        C.piece("O" + s, dict(capF=cF, front=fsm, cuff=line(fsm[-1], bsm[-1], 20), back=bsm[::-1], capB=cB[::-1]))
        fu, bu = seam(wu * .5, cF[-1][1], su * .5), seam(-wu * .5, cB[-1][1], -su * .5)
        C.piece("U" + s, dict(scF=scF, scB=scB, back=bu, cuff=line(bu[-1], fu[-1], 16), front=fu[::-1]))
        C.sew("O" + s, "front", "U" + s, "front"); C.sew("O" + s, "back", "U" + s, "back")
        C.sew("F" + s, "ah1", "O" + s, "capF"); C.sew("F" + s, "ah2", "U" + s, "scF"); C.sew("B" + s, "ah1", "O" + s, "capB"); C.sew("B" + s, "ah2", "U" + s, "scB")
    C.sew("BR", "cb", "BL", "cb")
    if st["closed"] or st.get("whole"):
        C.sew("BR", "slit", "BL", "slit"); C.sew("BR", "slit2", "BL", "slit2")
    S = B0.skeleton(p)
    zn = m["cervicaleheight"] / 100
    a = half * 2 / 2 / math.pi * 1.26
    b = half * 2 / 2 / math.pi * .80
    a, b, cy0 = room(p, a, b, -.004)
    place = {}
    for s, q in (("R", 1), ("L", -1)):
        fp = body_place(p, m, q, True, half, a, b, cy0, zn, sc, tipF[1], C.P["F" + s]["E"]["side"], half - bk * .97, shift=open_)
        bp = body_place(p, m, q, False, half, a, b, cy0, zn, sc, tipB[1], C.P["B" + s]["E"]["side"], half - bk * .97)
        if st["closed"]:                                                    # the upper front starts 12 mm further out
            fp = (lambda fp, s: (lambda P: (fp(P)[0] + fp(P)[1] * ((.014 if s == st["over"] else -.002) * ss(-P[:, 0], -.10, .0) * ss(-P[:, 1], .10, .22))[:, None], fp(P)[1])))(fp, s)
        place["F" + s] = fp
        place["B" + s] = (lambda bp, s: (lambda P: (bp(P)[0] - np.outer((P[:, 1] < vent) & (P[:, 0] < .03), [0, .012 if s == "L" and not st["closed"] and not st.get("whole") else 0, 0]), bp(P)[1])))(bp, s)
        g = sleeve_place(p, q, bic, wri, Ls, cap, None, .030)
        aw = math.radians(180 * .58)
        def pl(P, over, g=g, aw=aw):
            y = P[:, 1]
            w = np.interp(-y, [0, cap, Ls], [wo * .5, wo * .5, so * .5]) if over else np.interp(-y, [0, cap, Ls], [wu * .5, wu * .5, su * .5])
            u = np.clip((P[:, 0] - bend(y)) / w, -1.1, 1.1)
            ang = u * aw if over else math.pi - u * (math.pi - aw)
            return g(P, ang)
        place["O" + s] = lambda P, pl=pl: pl(P, True)
        place["U" + s] = lambda P, pl=pl: pl(P, False)
    info = dict(half=half, bk=bk, fr=fr, nw=nw, sc=sc, wy=wy, hy=hy, by=by, button=button, vent=vent, cap=cap, Ls=Ls, bic=bic, wri=wri, zn=zn, tipF=tipF, tipB=tipB, armhole=La, sleevehead=length(cF) + length(cB) + length(sco), go=go, br=br, roll=roll, nF=nF, st=st)
    return C, place, info


def pads(p, t=.010):
    """shoulder pads: firm layer on the shoulder that ends 1 cm outside the bone"""
    m, S = form.measures(p), B0.skeleton(p)
    bi, z = m["biacromialbreadth"] / 200, S[J["LeftArm"]][2] + .0125 * p["H"]
    y = S[J["LeftArm"]][1]
    r = []
    for q in (-1, 1):
        r.append(("Spine1", (q * (bi - .085), y - .004, z + .004), (q * (bi + .004), y - .004, z - .016), (.052, .014 + t), (.050, .010 + t), dict(u=(0, 1, 0), g=0)))
    return r


def along(S, X, keys):
    """points of sewn edges in one row (keys in order, turned so that they join)"""
    r = []
    for k in keys:
        e = S["edge"][k]
        if r:
            if np.linalg.norm(X[e[-1]] - X[r[-1]]) < np.linalg.norm(X[e[0]] - X[r[-1]]):
                e = e[::-1]
            e = e[1:]
        elif len(keys) > 1:
            f = S["edge"][keys[1]]
            if min(np.linalg.norm(X[e[0]] - X[f[0]]), np.linalg.norm(X[e[0]] - X[f[-1]])) < min(np.linalg.norm(X[e[-1]] - X[f[0]]), np.linalg.norm(X[e[-1]] - X[f[-1]])):
                e = e[::-1]
        r = list(r) + list(e)
    return np.array(r)


def lie(S, R, info, fig, h=.0095, fall=.050, stand_=.034, wide=.098, notch=(.60, .040), peak=0.0, bend=1.6e-4, under=(), T=.9, seed=5):
    """lapels and collar: cut for themselves, hung on the line where they roll and on the neck seam, and left to settle on the coat"""
    X, N = R["X"], sew.normals(R["X"], S["tri"])
    on = sew.On(S, R)
    br, go = info["br"], info["go"]
    d = (go - br) / np.linalg.norm(go - br)
    o = np.array([d[1], -d[0]])                                              # outwards, away from the middle
    top = br + d * np.linalg.norm(go - br) * .86
    P = top + o * wide + d * .012 + np.array([0, peak])                          # point of the lapel
    Q = go + (P - go) * notch[0]                                               # where the collar begins
    tip = Q + (np.array([.93, .36]) * notch[1])                                   # point of the collar
    C = Cut(h, seed)
    place = {}
    Lb, Lr = {}, {}
    neck = {}
    st = info["st"]
    for s_, q in (("R", 1), ("L", -1)):
        rl, b0 = info["roll"], br
        if st["closed"] and s_ != st["over"]:                               # hidden under the other front down there
            rl = sew.split(info["roll"], np.linalg.norm(go - br) * .16)[1]
            b0 = rl[0]
        out = sew.bez(b0, b0 + d * .10 + o * .040, P - d * .13 + o * .006, P, 60)
        Lb[s_], Lr[s_] = out, rl
        C.piece("L" + s_, dict(roll=rl[::-1], low=out, notch=line(P, Q, 8), gorge=line(Q, go, 12)))
        def pl(p2, s_=s_):
            A, n, W, _, _ = on.at("F" + s_, p2)
            w = np.clip(sew.segd(info["roll"], p2) / .02, 0, 1)
            return A + n * (.004 + .006 * w)[:, None], n
        place["L" + s_] = pl
    # the line where the collar falls over: from the end of the lapel line on the right round the back to the left one, behind it stands .03 above the neck seam
    nk = along(S, X, [("FR", "neck"), ("BR", "neck"), ("BL", "neck"), ("FL", "neck")])
    g0 = on.at("FR", go[None])[0][0]
    ring = X[nk] if np.linalg.norm(X[nk[0]] - g0) < np.linalg.norm(X[nk[-1]] - g0) else X[nk[::-1]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
    half = s[-1] / 2
    ctr = fig.M[J["Neck"], :, :3] @ B0.skeleton(fig.p)[J["Neck"]] + fig.M[J["Neck"], :, 3]
    st = lambda a: stand_ * ss(half - np.abs(a), .0, .085)
    Rk = .17
    def flat(a, t):                                                        # collar in its own plane: a along the fold, t away from it
        r = Rk + t
        return np.stack([r * np.sin(a / Rk), r * np.cos(a / Rk) - Rk], -1)
    def back(p2):
        r = np.hypot(p2[:, 0], p2[:, 1] + Rk)
        return Rk * np.arctan2(p2[:, 0], p2[:, 1] + Rk), r - Rk
    vQ, vT = Q - go, tip - go
    qa, qt, ta, tt = half - vQ @ d, vQ @ o, half - vT @ d, vT @ o                 # end of the collar in (along, across)
    K_ = lambda a, t: a * Rk / (Rk + t)                                        # keeps the length along at the height t
    a = np.linspace(-1, 1, 160)
    low = flat(a * half, 0 * a)
    ea = K_(ta, tt)
    a2 = np.linspace(-ea, ea, 160)
    wd = fall + (tt - fall) * ss(np.abs(a2), ea * .40, ea) 
    up = flat(a2, wd)
    q_ = flat(K_(qa, qt), qt)
    C.piece("K", dict(roll=low, gR=line(low[-1], q_, 10), endR=line(q_, up[-1], 8), out=up[::-1], endL=line(up[0], q_ * [-1, 1], 8), gL=line(q_ * [-1, 1], low[0], 10)))
    ringf = lambda a, k: np.interp(half - a, s, ring[:, k])                       # the ring runs from the right (+) to the left (-)
    treeN = sew.cKDTree(X)
    def fold_line(a):
        a = np.clip(a, -half, half)
        c = np.stack([ringf(a, k) for k in range(3)], 1)
        ho = c - ctr; ho[:, 2] = 0; ho /= np.linalg.norm(ho, axis=1)[:, None]
        _, i = treeN.query(c)
        g = ss(np.abs(a), half - .075, half)[:, None]                              # 1 at the chest
        return c + np.array([0, 0, 1.0]) * st(a)[:, None] - ho * .10 * st(a)[:, None] + N[i] * .0022 * g, ho, N[i], g, c
    def plk(p2):
        a, t = back(p2)
        c, ho, n, g, _ = fold_line(a)
        c2 = fold_line(a + .003)[0] - fold_line(a - .003)[0]
        c2 /= np.linalg.norm(c2, axis=1)[:, None] + 1e-9
        dn = np.cross(n, c2); dn /= np.linalg.norm(dn, axis=1)[:, None] + 1e-9
        dn *= np.sign((dn * (c - ctr)).sum(1))[:, None]
        A1 = c + ho * (.006 * (1 - np.exp(-t / .006)) + t * .62)[:, None] - np.array([0, 0, 1.0]) * (t * .76)[:, None]
        past = np.sign(a) * np.maximum(np.abs(a) - half, 0)
        A2 = c + dn * t[:, None] + n * (.004 + .006 * np.clip(t / .02, 0, 1))[:, None] + c2 * past[:, None]
        return A1 * (1 - g) + A2 * g, ho * (1 - g) + n * g
    place["K"] = plk
    C.sew("LR", "gorge", "K", "gR"); C.sew("LL", "gorge", "K", "gL")
    Z = C.make(place)
    B = sew.build(Z, rho=.62, bend=bend, stretch=6e-4, shear=6, per={"K": dict(k=.5)})
    pin, at, k = [], [], []
    for s_ in "RL":
        e = Z["edge"][("L" + s_, "roll")]
        A, n, W, ex, ey = on.at("F" + s_, sew.even(Lr[s_][::-1], len(e) - 1))
        dd = -(ex * o[0] + ey * o[1]); dd /= np.linalg.norm(dd, axis=1)[:, None]
        pin.append(e); at.append(A + n * .0018 + dd * .0022); k.append(np.full(len(e), 1.))
        e = Z["edge"][("L" + s_, "low")]                                    # its lowest end lies flat
        q = sew.even(Lb[s_], len(e) - 1)
        if np.linalg.norm(Z["X0"][e[0]] - on.at("F" + s_, q[:1])[0][0]) > np.linalg.norm(Z["X0"][e[-1]] - on.at("F" + s_, q[:1])[0][0]):
            q = q[::-1]
        m_ = np.linalg.norm(q - Lr[s_][0], axis=1)
        w_ = (m_ > .004) & (m_ < .060)
        A, n, W, _, _ = on.at("F" + s_, q[w_])
        pin.append(e[w_]); at.append(A + n * .0052); k.append(np.full(w_.sum(), 1.))
    e = Z["edge"][("K", "roll")]
    a, t = back(sew.even(low, len(e) - 1))
    c, _, _, _, seam_ = fold_line(a)
    pin.append(e); at.append(c); k.append(np.full(len(e), 1.))
    strip = (e, seam_)
    pin, at, k = np.concatenate(pin), np.concatenate(at), np.concatenate(k)
    un = [dict(X=X, T=S["tri"], gap=.0045)] + list(under)
    r = sew.settle(Z, B, fig, under=un, T=(.05, .05, T), dt=1 / 2000., name="lapels", gap=.006, still=dict(pin=pin, at=at, k=k), mu=.10, delta=.006, wind=sew.pressed(on, 45.))
    W = on.near(r["X"], 6)
    n0 = B0.weights(fig.P, form.unpose(fig.M, r["X"], W), .02)
    r["W"] = W
    r["V"] = form.unpose(fig.M, r["X"], W)
    e, c = strip                                                            # the part that stands, seen behind the neck
    m = len(e); i = np.arange(m - 1)
    ho = c - ctr; ho[:, 2] = 0; ho /= np.linalg.norm(ho, axis=1)[:, None]
    top_ = r["X"][e] - ho * .0045 - np.array([0, 0, .002])
    X2 = np.concatenate([r["X"][e] + np.array([0, 0, .0012]) - ho * .0018, top_, c - ho * .003])
    st_ = dict(X=X2, W=np.concatenate([W[e]] * 3), uv=np.zeros((3 * m, 2)), seam=np.full(3 * m, .02), Q=np.concatenate([np.stack([i + 1, i, i + m, i + 1 + m], 1), np.stack([i + 1 + m, i + m, i + 2 * m, i + 1 + 2 * m], 1)]))
    return Z, r, dict(P=P, Q=Q, tip=tip, stand=st_)


def to_hand(p, S, info, fig, side, T):
    """a hand in the pocket holds the coat: the bag of the pocket is drawn to the hand while the coat falls, so the front hangs from there and does not go past it"""
    n = {"L": "Left", "R": "Right"}[side]
    sk = B0.skeleton(p)
    P, w = S["p2"], S["weld"]

    def hand(M):
        a, e = [M[J[n + b], :3, :3] @ sk[J[n + b]] + M[J[n + b], :3, 3] for b in ("Hand", "ForeArm")]
        d = sk[J[n + "Hand"]] - sk[J[n + "ForeArm"]]
        return a, M[J[n + "Hand"], :3, :3] @ (d / np.linalg.norm(d))
    M1 = form.stand(p, 1.0)
    geo = fig.geo(M1)
    from people.mocap import JN
    body = np.array([not any(x in JN[b] for x in ("Arm", "Hand", "Shoulder")) for b in fig.b])
    a, d = hand(M1)
    D, N, K = np.zeros(1), np.zeros((1, 3)), np.zeros(1, np.int64)
    sew.skin((a + d * .09)[None], *[g[body] for g in geo], 9., D, N, K)
    if D[0] > .13:                                                          # the hand is nowhere near the coat
        return None
    H = M1[J["Hips"], :, :3]
    fw, up = H @ np.array([0, 1., 0]), np.array([0, 0, 1.])
    nm = N[0] - (N[0] @ d) * d; nm /= np.linalg.norm(nm)
    out = np.cross(nm, d); out *= -np.sign(out @ fw + 1e-9)                 # towards the side seam
    th = np.clip(math.atan2(d @ fw, max(-(d @ up), .05)), -.5, .9)
    v = np.array([-math.sin(th), -math.cos(th)])
    o = np.array([-v[1], v[0]]); o *= np.sign(o[0])
    k = p["H"] / 1.81
    c = np.array([.200, info["hy"] + .085 * k])
    f = np.flatnonzero(S["panel"] == S["names"].index("F" + side))
    q = P[f] - c
    s_, l = q @ v, q @ o
    m = (s_ > -.005) & (s_ < .105) & (np.abs(l) < .040)
    loc = np.stack([s_[m] + .050, l[m]], 1)
    Rh = M1[J[n + "Hand"], :, :3]
    n0, o0 = Rh.T @ nm, Rh.T @ out                                          # they turn with the hand

    def at(M):
        a, d = hand(M)
        R = M[J[n + "Hand"], :3, :3]
        return a + d * loc[:, :1] + (R @ o0) * loc[:, 1:] + (R @ n0) * (.024 - 6 * loc[:, 1:] ** 2)
    return dict(pts=w[f[m]], at=at, k=.05, after=T[0] + .45 * T[1])


def in_pocket(p, S, R, info, fig, side="L", ride=.0):
    """where the hand goes into the coat: gives the mouth of the pocket in the pattern of the front, lifts the cloth beyond it over the hand and returns the piece of wrist that is seen"""
    from crowd2 import hands
    n = {"L": "Left", "R": "Right"}[side]
    sk, M = B0.skeleton(p), R["M"]
    a = M[J[n + "Hand"], :, :3] @ sk[J[n + "Hand"]] + M[J[n + "Hand"], :, 3]
    d = sk[J[n + "Hand"]] - sk[J[n + "ForeArm"]]
    d = M[J[n + "Hand"], :, :3] @ (d / np.linalg.norm(d))
    X, N = R["X"].copy(), sew.normals(R["X"], S["tri"])
    f = np.zeros(S["n"], bool)
    f[S["weld"][S["panel"] == S["names"].index("F" + side)]] = True
    F = np.flatnonzero(f)
    t = np.linspace(0, .15, 31)
    q = a + d * t[:, None]
    dd, i = sew.cKDTree(X[F]).query(q, k=4)
    n0 = N[F[i]].mean(1); n0 /= np.linalg.norm(n0, axis=1)[:, None]
    z = ((q - X[F[i]].mean(1)) * n0).sum(1)
    cuff = ((X[np.r_[S["edge"][("O" + side, "cuff")], S["edge"][("U" + side, "cuff")]]] - a) @ d)
    tm = max(cuff.max() + .012, t[np.argmax(z < .012)] if (z < .012).any() else t[z.argmin()])
    k = min(int(round(tm / .005)), 28)
    nm = n0[max(0, k - 3):k + 4].mean(0); nm -= (nm @ d) * d; nm /= np.linalg.norm(nm)
    print(f"pocket {side}: cuff ends {cuff.min():.3f}..{cuff.max():.3f} past the wrist, mouth {tm:.3f}, height of the hand over the cloth {np.round(z[::4], 3)}", flush=True)
    s_, r = (X - a) @ d, X - a - np.outer((X - a) @ d, d)
    he = r @ nm
    la = np.linalg.norm(r - np.outer(he, nm), axis=1)
    T, B = np.interp(s_, [0, .03, .08, .13, .19], [.021, .020, .023, .019, .010]), np.interp(s_, [0, .03, .08, .13, .19], [.031, .038, .047, .042, .030])
    need = (T + .005) * np.exp(-(np.maximum(la - B * .55, 0) / .034) ** 2) - .05 * ss(la, .07, .12)
    lift = np.maximum(need - he, 0) * (1 - ss(s_, .17, .25)) * (he > -.09) * f
    for _ in range(5):
        lift = np.where(f, .5 * lift + .5 * B0.lap(lift[:, None], np.unique(np.sort(np.concatenate([S["tri"][:, [0, 1]], S["tri"][:, [1, 2]], S["tri"][:, [2, 0]]]), 1), axis=0))[:, 0], 0)
    lift *= ss(s_, tm - .006, tm + .006)
    X += nm * lift[:, None]
    g = np.zeros(S["n"], bool)
    g[S["weld"][(S["panel"] == S["names"].index("O" + side)) | (S["panel"] == S["names"].index("U" + side))]] = True
    X -= r * (.34 * ss(s_, cuff.min() - .06, cuff.min() + .01) * g)[:, None]
    R = dict(R, X=X, V=form.unpose(M, X, R["W"]))
    # mouth in the pattern
    P2, w = S["p2"], S["weld"]
    pf = np.flatnonzero(S["panel"] == S["names"].index("F" + side))
    j = pf[np.linalg.norm(R["X"][w[pf]] - (a + d * tm + nm * .02), axis=1).argmin()]
    c = P2[j]
    on = sew.On(S, R)
    _, _, _, ex, ey = [v[0] for v in on.at("F" + side, c[None])]
    v = np.linalg.lstsq(np.stack([ex, ey], 1), d - (d @ nm) * nm, rcond=None)[0]
    v /= np.linalg.norm(v)
    # wrist
    h = hands.hand_mesh(p, -1 if side == "L" else 1, "relaxed")[0]
    Y = form.pose(M, h["V"], h["W"])
    u = (Y - a) @ d
    stub = dict(h, X=Y, seam=np.full(len(Y), .04), kind="wrist", uv=np.zeros((len(Y), 2)))
    return R, dict(c=c, v=v, tm=tm), stub, (u > -.030) & (u < min(tm + (.002 if info["st"].get("hook") else .032), .050 if p.get("seed") == 129 else 9.))   # it goes on inside the pocket, or it ends in the air when the arm swings


def drawn(S, R, info):
    """the fold edge of the fronts draws back under the lapels"""
    X, on = R["X"].copy(), sew.On(S, R)
    d = (info["go"] - info["br"]) / np.linalg.norm(info["go"] - info["br"])
    for s in "RL":
        e = S["edge"][("F" + s, "roll")]
        q = sew.even(info["roll"], len(e) - 1)
        a = on.at("F" + s, q[:1])[0][0]
        if np.linalg.norm(X[e[0]] - a) > np.linalg.norm(X[e[-1]] - a):
            q = q[::-1]
        A, n, _, ex, ey = on.at("F" + s, q)
        o = ex * d[1] - ey * d[0]; o /= np.linalg.norm(o, axis=1)[:, None]
        X[e] += (o * .0065 - n * .0015) * ss(np.linalg.norm(q - info["br"], axis=1), .0, .03)[:, None]
    return dict(R, X=X, V=form.unpose(R["M"], X, R["W"]))


def strip(P, N, w, W, th=.003, uv0=0.):
    """flat band along P (its face looks along N), closed all round"""
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    N = N - (N * t).sum(1, keepdims=True) * t; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    b = np.cross(t, N)
    w = np.broadcast_to(np.asarray(w, float), (len(P),))[:, None]
    prof = [(-.5, 0), (-.5, .7), (-.46, 1), (-.2, 1.1), (.2, 1.1), (.46, 1), (.5, .7), (.5, 0)]
    X = np.stack([P + b * w * a + N * th * z for a, z in prof], 1).reshape(-1, 3)
    m, k = len(P), len(prof)
    i, j = [q.ravel() for q in np.meshgrid(np.arange(m - 1), np.arange(k - 1), indexing="ij")]
    Q = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], 1)
    g = np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]])
    if (g * N[Q[:, 0] // k]).sum() < 0:
        Q = Q[:, ::-1]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return dict(X=X, V=X, W=np.repeat(W, k, 0), Q=Q, uv=np.stack([np.tile([a for a, _ in prof], m) * np.repeat(w[:, 0], k), np.repeat(s, k)], 1), seam=np.tile([.006, .006, .002, .012, .012, .002, .006, .006], m))


def belt(p, S, R, info, on, fig):
    """belt of a wrap coat with a knot and two ends"""
    y = info["wy"] - .012
    P2, w = S["p2"], S["weld"]
    bd = np.flatnonzero(np.array([n[0] in "FB" for n in S["names"]])[S["panel"]] & (np.abs(P2[:, 1] - y) < .032))
    A = R["X"][w[bd]]
    M = R["M"][J["Spine"]] if "Spine" in J else R["M"][J["Hips"]]
    up = M[:3, :3] @ np.array([0, 0, 1.]); fw = M[:3, :3] @ np.array([0, 1., 0]); sd = np.cross(fw, up)
    c = A.mean(0)
    v = A - c
    an, r, z = np.arctan2(v @ sd, v @ fw), np.hypot(v @ sd, v @ fw), v @ up
    t = np.linspace(-math.pi, math.pi, 145)
    df = np.abs((an[None] - t[:, None] + math.pi) % (2 * math.pi) - math.pi)
    rr = np.array([np.max(np.where(d < .075, r, 0)) for d in df])
    zz = np.array([np.average(z, weights=np.exp(-(d / .12) ** 2)) for d in df]) * .6
    for _ in range(5):
        rr = .5 * rr + .25 * (np.roll(rr, 1) + np.roll(rr, -1)); zz = .5 * zz + .25 * (np.roll(zz, 1) + np.roll(zz, -1))
    rr[-1], zz[-1] = rr[0], zz[0]
    ring = c + (np.sin(t) * rr)[:, None] * sd + (np.cos(t) * rr)[:, None] * fw + zz[:, None] * up
    N = np.sin(t)[:, None] * sd + np.cos(t)[:, None] * fw
    ib = np.unique(w[np.array([n[0] in "FB" for n in S["names"]])[S["panel"]]])   # it goes with fronts and back, never with a sleeve
    tb = sew.cKDTree(R["X"][ib])
    def near(x):
        d, i = tb.query(x, k=4)
        k_ = 1 / (d + 1e-4); k_ /= k_.sum(1, keepdims=True)
        return np.einsum("nk,nkc->nc", k_, R["W"][ib[i]])
    L = [strip(ring + N * .0015, N, .046, near(ring), .0035)]
    q = np.abs(t - (.10 if info["st"]["over"] == "R" else -.10)).argmin()
    k0, n0 = ring[q] + N[q] * .010, N[q]
    s0 = np.cross(up, n0)
    wk = near(k0[None])
    for a, l in ((-1, .33), (1, .27)):                                     # ends: fall from the knot
        g = np.array([0, 0, -1.])
        u = np.linspace(0, 1, 16)
        X = k0 + s0 * (a * (.012 + .035 * u ** .6))[:, None] + g * (l * u)[:, None] + n0 * (.010 * np.sin(u * 3.1) + (.006 if a > 0 else 0))[:, None]
        d, i = on.tree.query(X)
        h = ((X - on.X[i]) * on.N[i]).sum(1)
        X += on.N[i] * np.maximum(.010 + (.006 if a > 0 else 0) - h, 0)[:, None]
        for _ in range(3):
            X[1:-1] = .5 * X[1:-1] + .25 * (X[2:] + X[:-2])
        L.append(strip(X, np.repeat(n0[None], 16, 0) + s0 * a * .35 * np.sin(u * 4)[:, None], .046 * (.62 + .38 * ss(u, 0, .25)), np.repeat(wk, 16, 0), .0035))
    u = np.linspace(-1, 1, 9)
    X = k0 + up * (.027 * u)[:, None] + s0 * (.010 * u)[:, None] + n0 * (.011 * (1 - u * u))[:, None]
    L.append(strip(X, n0 + up * u[:, None] * .8, .034 - .006 * (1 - u * u), np.repeat(wk, 9, 0), .006))
    return L


def finish(p, S, R, info, fig, under=(), mouth=None):
    """all shown parts of the coat (places X as the person stands)"""
    st = info["st"]
    buttons, pocket, ed = st["buttons"], st["pocket"], st["edge"]
    on = sew.On(S, R)
    parts = []
    R0, R = R, drawn(S, R, info)
    f = sew.shell(S, R, split=[{"OR", "UR"}, {"OL", "UL"}, {"FL", "BL"}, {"FR", "BR"}], keep=~info["gone"] if "gone" in info else None)
    parts.append(dict(f, kind="cloth"))
    parts.append(dict(sew.border(R["X"], S["tri"], on.N, R["W"], th=.0045, width=.028, skip=np.concatenate([S["edge"][(a + b, c)] for a, b, c in (("F", "R", "roll"), ("F", "L", "roll"), ("F", "R", "neck"), ("F", "L", "neck"), ("B", "R", "neck"), ("B", "L", "neck"))] + ([np.flatnonzero(info["gone"])] if "gone" in info else []))), kind="cloth", tag="border"))
    R = R0
    Z, r, g = lie(S, R, info, fig, under=under, **st["lapel"])
    zo = sew.normals(r["X"], Z["tri"])
    q = sew.shell(Z, r, split=[{"LR"}, {"LL"}, {"K"}])
    parts.append(dict(q, kind="cloth"))
    tipd = np.minimum(np.linalg.norm(r["X"] - r["X"][Z["edge"][("LR", "low")][0]], axis=1), np.linalg.norm(r["X"] - r["X"][Z["edge"][("LL", "low")][0]], axis=1))
    parts.append(dict(sew.border(r["X"], Z["tri"], zo, r["W"], th=.0010 + .0040 * ss(tipd, .004, .05), width=np.clip(.16 * tipd, .0008, .020), round_=.6), kind="cloth", tag="border"))
    parts.append(dict(g["stand"], kind="cloth", tag="stand"))
    for s_ in "RL":
        if pocket == "welt":                                                # slanted welt, 18 cm
            c, d = np.array([.205, info["hy"] + .085]), np.array([.30, .95])
            d = d / np.linalg.norm(d); o = np.array([d[1], -d[0]])
            if mouth is not None:                                           # where the hand of this person goes in
                o = -mouth["v"]; d = np.array([-o[1], o[0]]); c = mouth["c"]
                if d[1] < 0:
                    d = -d
                c = c - o * .0
            po = np.array([c - d * .085, c - d * .085 - o * .034, c + d * .085 - o * .034, c + d * .085]) if mouth is not None else np.array([c - d * .09, c - d * .09 + o * .034, c + d * .09 + o * .034, c + d * .09])
            po = np.concatenate([sew.even(line(a, b), 6)[:-1] for a, b in zip(po, np.roll(po, -1, 0))])
            parts.append(dict(sew.patch(on, "F" + s_, po, .009, lambda q: np.full(len(q), .0012) + (.003 * np.clip(1 - np.abs((q - c) @ o) / .03, 0, 1) if mouth is not None and s_ in mouth["on"] else 0), .0035), kind="cloth"))
        if pocket == "flap":
            c = np.array([.185, info["hy"] + .03])
            po = np.concatenate([line(c + (-.085, .0), c + (.085, .004), 12)[:-1], sew.bez(c + (.085, .004), c + (.086, -.050), c + (.080, -.062), c + (.060, -.062), 10)[:-1], line(c + (.060, -.062), c + (-.064, -.064), 9)[:-1], sew.bez(c + (-.064, -.064), c + (-.082, -.064), c + (-.086, -.05), c + (-.085, .0), 10)[:-1]])
            parts.append(dict(sew.patch(on, "F" + s_, po, .009, lambda q: .001 + .004 * np.clip((c[1] - q[:, 1]) / .06, 0, 1), .0035), kind="cloth"))
        if pocket == "patch":
            c = np.array([.165, info["hy"] + .005])
            po = np.concatenate([line(c + (-.080, .0), c + (.080, .006), 12)[:-1], line(c + (.080, .006), c + (.082, -.150), 12)[:-1], sew.bez(c + (.082, -.150), c + (.082, -.185), c + (.07, -.19), c + (.045, -.19), 8)[:-1], line(c + (.045, -.19), c + (-.045, -.192), 7)[:-1], sew.bez(c + (-.045, -.192), c + (-.07, -.192), c + (-.082, -.187), c + (-.082, -.152), 8)[:-1], line(c + (-.082, -.152), c + (-.080, .0), 12)[:-1]])
            q = sew.patch(on, "F" + s_, po, .0125, lambda q: .0010 + .004 * np.clip(1 - (c[1] - q[:, 1]) / .06, 0, 1), .0032)
            q["seam"] = np.maximum(q["seam"] - .004, 0)
            parts.append(dict(q, kind="cloth"))
    c = np.array([.110, info["sc"] + .040])                                   # breast pocket on the left
    po = np.array([c + (-.048, -.010), c + (.046, .007), c + (.044, .031), c + (-.050, .014)])
    po = np.concatenate([sew.even(line(a, b), 5)[:-1] for a, b in zip(po, np.roll(po, -1, 0))])
    if st["breast"]:
        parts.append(dict(sew.patch(on, "FL", po, .009, lambda q: np.full(len(q), .001), .003), kind="cloth"))
    top_, low_ = st["over"], "R" if st["over"] == "L" else "L"
    rb = .0135 if pocket != "flap" or p.get("top") != "suit jacket" else .0100
    for i in range(buttons):
        y = info["button"] - .012 - i * st["step"] * p["H"] / 1.81
        if st["closed"]:
            for x in ((-st["double"], st["double"]) if st["double"] else (0.,)):
                parts.append(dict(sew.button(on, "F" + top_, (x, y), r=rb + .001, lift=.0025), kind="button"))
            continue
        parts.append(dict(sew.button(on, "F" + low_, (-ed + .022, y), r=rb), kind="button"))
        X, N, W, ex, ey = on.at("F" + top_, np.array([[-ed + .008, y], [-ed + .036, y]]))
        parts.append(dict(sew.tube(np.linspace(X[0], X[1], 6) + N[:1] * .0012, .0014, np.repeat(W[:1], 6, 0), 5), kind="hole"))
    if st["belt"]:
        parts += [dict(q, kind="cloth", tag="belt") for q in belt(p, S, R, info, on, fig)]
    for s_ in "RL":
        L = info.get("Ls" + s_, info["Ls"])
        for i in range(st["cuff"]):
            parts.append(dict(sew.button(on, "O" + s_, (-info["wri"] * .56 * .5 + .040, -L + .035 + i * (.020 if st['cuff'] < 4 else .014)), r=.0085 if st['cuff'] < 4 else .0072, th=.003), kind="button"))
    return parts


def lining(S, R, side, r=.030):
    """dark disc inside the end of a sleeve, r behind the edge"""
    e = [S["edge"][(a + side, "cuff")] for a in "OU"]
    q = np.r_[e[0], e[1][1:]] if e[0][-1] == e[1][0] else np.r_[e[0], e[1][::-1][1:]]
    P = R["X"][q]
    n = {"L": "Left", "R": "Right"}[side]
    a = R["M"][J[n + "ForeArm"], :, :3] @ np.array([1. if side == "R" else -1., 0, 0])
    t = np.linalg.svd(P - P.mean(0))[2][2]
    t *= -np.sign(t @ (P.mean(0) - R["X"][S["weld"][S["panel"] == S["names"].index("O" + side)]].mean(0)))
    c = P.mean(0)
    X = np.concatenate([P + (c - P) * .06 + t * .002, c + (P - c) * .90 + t * r, (c + t * r)[None]])
    m = len(P); i = np.arange(m); k = (i + 1) % m
    Q = np.concatenate([np.stack([i, k, m + k, m + i], 1), np.stack([m + i, m + k, np.full(m, 2 * m), np.full(m, 2 * m)], 1)])
    W = np.concatenate([R["W"][q], R["W"][q], R["W"][q].mean(0)[None]])
    return dict(X=X, V=X, W=W, Q=Q, uv=np.zeros((len(X), 2)), seam=np.full(len(X), .04), kind="lining")


def to_length(p, S, R, info, st, past=.026):
    """the tailor shortens the sleeves: where an arm hangs down they end `past` behind the wrist and not on the knuckles. Hands in a pocket keep theirs"""
    sk, M = B0.skeleton(p), R["M"]
    S, X = dict(S, p2=S["p2"].copy()), R["X"].copy()
    on = sew.On(dict(S, p2=S["p2"].copy()), R)
    bic, wri, cap, Ls = info["bic"], info["wri"], info["cap"], info["Ls"]
    bend = lambda y: .030 * ss(-y, .28, Ls)
    for s, n, h_ in zip("LR", ("Left", "Right"), p.get("hands") or ("", "")):
        if h_ == "pocket":
            continue
        e, h = [M[J[n + a], :, :3] @ sk[J[n + a]] + M[J[n + a], :, 3] for a in ("ForeArm", "Hand")]
        q = np.unique(np.concatenate([S["edge"][(o + s, "cuff")] for o in "OU"]))
        over = float(np.mean((R["X"][q] - h) @ (h - e) / np.linalg.norm(h - e)))
        d = min(over - past, .16)
        if d < .006:
            continue
        y0 = -(cap + .03)
        f = 1 - d / (Ls + y0)
        new, cnt = np.zeros_like(X), np.zeros(len(X))
        for o, a, b in (("O", bic * .58, wri * .56), ("U", bic * .42, wri * .44)):
            k = np.flatnonzero(S["panel"] == S["names"].index(o + s))
            x, y = S["p2"][k].T
            y1 = np.where(y < y0, y0 + (y - y0) * f, y)
            w = lambda y: np.interp(-y, [0, cap, Ls], [a, a, b])
            P = np.stack([bend(y1) + (x - bend(y)) * w(y1) / w(y), y1], 1)
            G = on.at(o + s, P)[0]
            i = S["weld"][k]
            m = y < y0
            np.add.at(new, i[m], G[m]); np.add.at(cnt, i[m], 1)
            S["p2"][k] = P
        m = cnt > 0
        X[m] = new[m] / cnt[m][:, None]
        info["Ls" + s] = -(y0 + (-Ls - y0) * f)
        print(f"   sleeve {s}: {d * 1000:.0f} mm shorter", flush=True)
    return S, dict(R, X=X, V=form.unpose(M, X, R["W"]))


def lapped(S, st, info, gap=.0095):
    """the strips of the two fronts that lie over each other"""
    if not st["closed"]:
        return None
    r = []
    for s in (st["over"], "R" if st["over"] == "L" else "L"):
        q = np.flatnonzero(S["panel"] == S["names"].index("F" + s))
        x, y = S["p2"][q].T
        r.append(np.unique(S["weld"][q[(x < st["edge"] + .035) & (y < info["button"] + .06)]]))
    return r[0], r[1], gap


def tied(p, S, st, info):
    """buttons or belt: threads between the two fronts"""
    if not st["closed"]:
        return None
    P2, w = S["p2"], S["weld"]
    near = lambda n, x, y: w[(q := np.flatnonzero(S["panel"] == S["names"].index(n)))[np.linalg.norm(P2[q] - (x, y), axis=1).argmin()]]
    ys = [info["button"] - .012 - i * st["step"] * p["H"] / 1.81 for i in range(st["buttons"])] if not st["belt"] else [info["wy"] - .035, info["wy"] - .012, info["wy"] + .012]
    pr = [(near("FR", x, y), near("FL", -x, y)) for y in ys for x in ((-.06, .06) if st["double"] or st["belt"] else (-.012, .012))]
    return np.array(pr), np.full(len(pr), -.0125), np.full(len(pr), 5e-5)


def touch(S, fig):
    """what touches what: fronts and back not the forearms, a sleeve only its own arm. Also the points of the neck and shoulder seams, and the letter of every point"""
    from people.mocap import JN
    w = S["weld"]
    bone = np.array([JN[b] for b in fig.b])
    pn = np.full(S["n"], "", dtype="U2")
    for i_, n_ in enumerate(S["names"]):
        q = w[S["panel"] == i_]
        pn[q] = np.where((pn[q] == "") | (n_[0] in "FB"), n_[0].replace("U", "O") + (n_[1] if n_[0] in "OU" else ""), pn[q])
    fore = np.array([("ForeArm" in b) or ("Hand" in b) for b in bone])
    classes = [(np.flatnonzero((pn == "F") | (pn == "B")), np.flatnonzero(~fore))]
    for s_, side in (("R", "Right"), ("L", "Left")):
        classes.append((np.flatnonzero(pn == "O" + s_), np.flatnonzero(np.array([b.startswith(side) and ("Arm" in b or "Hand" in b or "Shoulder" in b) for b in bone]))))
    hold = np.unique(np.concatenate([S["edge"][("B" + a, "neck")] for a in "RL"] + [S["edge"][("B" + a, "sh")] for a in "RL"]))
    return classes, hold, pn


def make(p, h=.012, look=None, under=(), kept=None, T=(.6, .8, .8), **o):
    """kept = file: the settled coat is taken from there if it exists (to work on lapels, pockets, buttons without waiting)"""
    import os
    import pickle
    st = style(p, **o)
    fig = sew.Figure(p, pads(p, st["pad"]))
    if not st.get("hook"):
        fig.span()
    if kept and os.path.exists(kept):
        S, R, info = pickle.load(open(kept, "rb"))
        fig.at(1.0)
        info["st"] = st
    else:
        C, pl, info = overcoat(p, h=h, st=st)
        S = C.make(pl)
        B = sew.build(S, rho=st["rho"], bend=st["bend"], shear=10)
        P2, w = S["p2"], S["weld"]
        ties = tied(p, S, st, info)
        if st["belt"]:                                                      # drawn in at the waist
            m = form.measures(p)
            girth = 2 * (info["bk"] + info["fr"] - .02)
            f = min(.93, (m["waistcircumference"] / 100 + .115) / girth)
            y = np.zeros(S["n"]); y[w] = P2[:, 1]
            xw = np.zeros((S["n"], 2)); xw[w] = P2
            a, b = B["E"].T
            body = np.zeros(S["n"], bool); body[w[np.array([n[0] in "FB" for n in S["names"]])[S["panel"]]]] = True
            g = np.exp(-((.5 * (y[a] + y[b]) - info["wy"] + .012) / .026) ** 4) * (body[a] & body[b])
            c2 = np.clip((np.abs(xw[a, 0] - xw[b, 0]) / np.maximum(B["L"], 1e-6)), 0, 1) ** 2
            B["L"] = B["L"] * (1 - (1 - f) * g * c2)
        classes, hold, pn = touch(S, fig)
        under = [dict(u, only=(pn == "F") | (pn == "B")) if u.get("loose") else u for u in under]
        if st.get("hook"):
            classes, hold = None, None
        draw = [] if st.get("hook") else [q for q in (to_hand(p, S, info, fig, s_, T) for s_, h_ in zip("LR", p.get("hands") or ("", "")) if h_ == "pocket") if q]
        if p.get("seed") in FREE:                                           # the hand is so far in front that it would tie the front into a knot: it goes in where it meets the cloth
            draw = [dict(q, most=.0) for q in draw]
        if st["closed"] and p.get("top") == "wool coat closed":              # short and buttoned: it hangs on its buttons, the hand does not pull it along
            draw = [dict(q, most=.06) for q in draw]
        apart = None
        if not st.get("hook"):
            low = np.zeros(S["n"], bool)
            low[w[np.array([n[0] in "OU" for n in S["names"]])[S["panel"]] & (P2[:, 1] < -(info["cap"] + .10))]] = True
            hang = low & ~np.isin(pn, ["O" + s_ for s_, h_ in zip("LR", p.get("hands") or ("", "")) if h_ == "pocket"])   # an arm that hangs does not push the front away
            apart = (low, (pn == "F") | (pn == "B"), hang)
        R = sew.settle(S, B, fig, under=under, T=T, draw=draw, apart=apart, order=None if st.get("hook") else lapped(S, st, info), name=p.get("top", "coat"), gap=.010 if st["rho"] > .4 else .0065, ties=ties, classes=classes, hold=None if hold is None else (hold, .10))
        if not st.get("hook"):
            S, R = to_length(p, S, R, info, st)
        if kept:
            pickle.dump((S, R, info), open(kept, "wb"))
    run = lambda s: np.r_[S["edge"][("F" + s, "edge")], S["edge"][("F" + s, "roll")][1:]] if S["edge"][("F" + s, "edge")][-1] == S["edge"][("F" + s, "roll")][0] else S["edge"][("F" + s, "edge")]
    R = sew.straighten(S, R, [run("R"), run("L")], 14, .022)
    if st.get("whole"):
        X = sew.iron(R["X"], np.asarray(S["tri"], np.int64))
        print(f"ironed: {int((np.linalg.norm(X - R['X'], axis=1) > .003).sum())} points moved more than 3 mm", flush=True)
        R = dict(R, X=X, V=form.unpose(R["M"], X, R["W"]))
        if kept:                                                            # the walk starts from here
            pickle.dump((S, R, info), open(kept, "wb"))
    if st["closed"]:                                                        # the edge that lies below is pressed inwards, or it shows through as a ridge
        u = "F" + ("R" if st["over"] == "L" else "L")
        q = np.flatnonzero(S["panel"] == S["names"].index(u))
        x, y = S["p2"][q].T
        k_ = np.zeros(S["n"])
        k_[S["weld"][q]] = (1 - ss(x, st["edge"] - .055, st["edge"] - .020)) * (1 - ss(y, info["button"] - .03, info["button"] + .02)) if st["edge"] > .05 else (1 - ss(x, -.012, .012)) * (1 - ss(y, info["button"] - .03, info["button"] + .02))
        R = dict(R, X=R["X"] - sew.normals(R["X"], S["tri"]) * (.0065 * k_)[:, None])
    mouth, stubs = None, []
    for s, h_ in zip("LR", p.get("hands") or ("", "")):
        if h_ == "pocket":
            R, mo, stub, keep = in_pocket(p, S, R, info, fig, s)
            mouth = mouth or dict(mo, on="")
            mouth["on"] += s
            from crowd2.clothes import cut_away
            Q = np.asarray(stub["Q"])
            stub["Q"] = Q[keep[Q].all(1)]
            stubs += [cut_away(stub, keep), lining(S, R, s)]
    parts = finish(p, S, R, info, fig, mouth=mouth) + stubs
    return parts, S, R, fig


if __name__ == "__main__":
    from crowd2 import cast2, peek
    p = cast2.CAST["n01"]
    if form.recorded(p) is None:
        form.stance("n01"); form._st.clear()
    parts, S, R, fig = make(p, h=float(sys.argv[1]) if len(sys.argv) > 1 else .013)
    V, Q, W = form.mesh(p, .016)
    C = dict(cloth=(.13, .13, .15), button=(.35, .25, .12), hole=(.02, .02, .02))
    L = [(form.pose(R["M"], V, W), Q, (.45, .4, .36))] + [(q["X"], q["Q"], C[q["kind"]]) for q in parts]
    print("points", sum(len(q["X"]) for q in parts), [len(q["X"]) for q in parts])
    peek.show("coat_1", L, yaws=(180, 135, 90, 0), px=560)
    peek.show("coat_2", L, yaws=(180, 145), px=1300, box=(-.36, .36, .92, 1.62))
