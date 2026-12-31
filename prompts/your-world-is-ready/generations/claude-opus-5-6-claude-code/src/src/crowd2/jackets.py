"""Second tailor (wallc): down jackets, hoodie, parka, vest, field and denim jacket, leather jacket, raincoat, child's coat.
    make(p, under=()) -> pieces of INTERFACE.md;   hoodie(p, under=()) -> pieces
    ./W -p -m 2 -t 6 src/crowd2/jackets.py n02 [h=1.0] [new]     cuts, sews, settles, quick look out/crowd2/jk_<name>.jpg
How a quilted jacket is made: (1) the jacket is cut and sewn coarsely and settled round the body: this is what the cloth run moves (show=False).
(2) the outer shell is cut again finely with more cloth than the first one needs, stitched to it along the quilting lines, filled, and settled: chambers, puckers and the crush at the elbow come from that.
4th number of col = distance to the next stitching or edge, 0..1 = 0..40 mm (as in clothes.py)."""
import hashlib
import json
import math
import os
import sys
import time

sys.path.insert(0, "/root/worlds/src")
import numpy as np

from crowd2 import form
try:
    from crowd2 import sew
    from crowd2.sew import Cut, bez, curve, length, line, ss
    from people import body as B0
    from people.mocap import J, JN
except ModuleNotFoundError as e_:                                          # inside Blender (no numba there) only MATS is wanted
    if "crowd2" in str(e_):
        raise

DIR = "/root/worlds/cache/crowd2/clothes"
VER = "b9"

# colours by name: p["colour"] = one of these (or three numbers) puts the same jacket on somebody else
COLOURS = dict(black=(.012, .012, .014), navy=(.012, .020, .050), mustard=(.300, .165, .022), darkred=(.150, .020, .018), brick=(.165, .034, .026), olive=(.055, .060, .032), sand=(.260, .205, .140), petrol=(.014, .062, .070),
               grey=(.110, .112, .118), white=(.52, .50, .46), yellow=(.620, .390, .020), forest=(.018, .050, .030), rust=(.210, .070, .022), plum=(.060, .018, .040), denim=(.065, .095, .165), blue=(.030, .075, .190))
WEAR = {   # top, hoodie or sweater
    "n02": ("brick",), "n04": ("black", "grey"), "n32": ("navy", "mustard"), "n11": ("mustard",), "n38": ("black",), "n10": ("black",), "n37": ("black",), "n18": ("denim", "grey"), "n20": ("navy", "sand"), "n15": ("rust", "black"),
    "n35": ("olive",), "n14": ("forest", "darkred"), "n08": ("sand", "navy"), "n07": ("olive", "darkred"), "n36": ("sand",), "n05": ("plum",), "n19": ("yellow",), "n12": ("yellow",)}
# ease = more than the chest, length from the nape (m at 1.81), sp = distance of the quilting, loft = height of a chamber, more = surplus of cloth (across: share of what the height asks for at this girth, along)
_down = dict(mat="jackets_nylon", ease=.135, length=.665, sp=.056, loft=.0165, more=(.62, 1.20), collar=.068, gap=.011, hem=.90, cuff=.62, sleeve=.080, pocket=(.74, .60, .080, .235), zip=True)
_flat = dict(mat="jackets_cotton", ease=.18, length=.90, collar=0, gap=.008, sleeve=.115, wrist=.095, pocket=None, rho=.42, bend=7e-5, fine=2.4e-5, more=(1.012, 1.02), waist=.0, bind=.022, strip=.0, th=.0035)
STYLE = {
    "down jacket": _down,
    "long down coat": dict(_down, length=1.06, sp=.078, loft=.022, ease=.18, hipease=.17, hem=None, waist=.004, pocket=(.66, .56, .40, .56), fine_h=.0126, coarse_h=.0195),
    "quilted vest": dict(_down, sleeves=False, ease=.17, drop=-.012, scye=.272, cuff=None, sp=.060, loft=.017, collar=.060),
    "child coat": dict(_down, length=.86, sp=.060, loft=.0095, ease=.13, hipease=.10, sleeve=.075, wrist=.060, drop=.020, scye=.285, gap=.008, strip=.010, bind=.012, hem=None, collar=.050, front=.80, neck=.010, long=.055, mat="jackets_matte", pocket=(.72, .60, .16, .28)),
    "parka": dict(_flat, hood="up?", fur=True, placket=True, flaps="hip", cinch=.93, length=.93),
    "field jacket open": dict(_flat, length=.76, closed=False, collar=.062, fold=.026, flaps="four", cinch=.94, ease=.17),
    "denim jacket open": dict(_flat, mat="clothes_denim", length=.635, closed=False, collar=.070, fold=.028, flaps="chest", ease=.15, sleeve=.105, wrist=.075, hem=.93, marks="denim", bend=9e-5, fine=2.6e-5, more=(1.02, 1.035), bind=.036),
    "leather jacket": dict(_flat, mat="jackets_leather", length=.655, collar=.056, front=.80, ease=.125, sleeve=.085, wrist=.060, zip=True, marks="leather", pocket=(.70, .50, .115, .225), bend=1.6e-4, fine=4.5e-5, more=(1.015, 1.045), rho=.60, th=.004),
    "yellow raincoat": dict(_flat, mat="jackets_rubber", length=.94, hood="up?", placket=True, flaps="hip", ease=.22, hipease=.16, bend=1.1e-4, fine=3.4e-5),
}
KNIT = {
    "hoodie": dict(mat="jackets_jersey", ease=.15, length=.69, collar=0, gap=.005, sleeve=.105, wrist=.09, pocket=None, rho=.40, bend=2.4e-5, fine=9e-6, more=(1.015, 1.02), waist=0., hem=.84, cuff=.60, bind=.055, strip=0., th=.003, neckdrop=.016, scye=.255),
    "sweater": dict(mat="clothes_knit", ease=.09, length=.665, collar=.022, front=1., gap=.006, sleeve=.105, wrist=.08, pocket=None, rho=.42, bend=2.0e-5, fine=9e-6, more=(1.012, 1.02), waist=0., hem=.84, cuff=.62, bind=.050, strip=0., th=.003, neckdrop=.010),
}
OWN = {   # what is different for single people
    "n04": dict(sp=.088, loft=.026, ease=.18, length=.70, collar=.074, sleeve=.095), "n32": dict(sp=.068, loft=.021, ease=.16, length=.69), "n11": dict(sp=.044, loft=.0135, mat="jackets_matte"),
    "n38": dict(sp=.040, loft=.0105, ease=.15, length=.71, collar=.058, mat="jackets_matte"), "n20": dict(sp=.048, loft=.0135), "n15": dict(sp=.076, loft=.022, mat="jackets_matte"), "n35": dict(hood="down"), "n14": dict(hood="up", length=.88), "n08": dict(hood="down", fur=False),
    "n19": dict(hood="up"), "n12": dict(hood=""),
    "n37": dict(sleeve=.110, wrist=.075, bend=.9e-4, fine=2.8e-5)}                       # front left at 5.0 s: the sleeve of the leather jacket was too tight and stiff


# ------------------------------------------------------------------ first places round the body (as in coat.py, kept here so that nothing changes under my hands)
def ellipse(a, b, n=400):
    t = np.linspace(0, math.pi, n)
    q = np.stack([a * np.sin(t), b * np.cos(t)], 1)
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))], q


def trunk_place(side, front, half, a, b, cy, zn, sc, tip, seam, shift=0.0, sy=-.018):
    """x = distance from the middle, y = height against the nape; side +1 = right"""
    yy, xx = seam[np.argsort(seam[:, 1])].T[::-1]
    s, q = ellipse(a, b)
    at = half / 2

    def f(P):
        x, y = P.T
        w_ = np.where(y < sc, np.interp(y, yy, xx), np.interp(sc, yy, xx))
        u = shift + x / w_ * (at - shift) if front else half - x / w_ * (half - at)
        u = u * s[-1] / half
        X = np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
        n = np.stack([X[:, 0] / a ** 2, X[:, 1] / b ** 2], 1)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        k = ss(y, sc + .015, tip + .02)
        fl = np.stack([x, np.where(front, 1, -1) * (.115 * (1 - k) + .012)], 1)
        w = ss(y, sc - .01, sc + .10)
        Y = X * (1 - w[:, None]) + fl * w[:, None]
        return np.stack([side * Y[:, 0], Y[:, 1] + cy * (1 - k) + sy * k, zn + y + .022], 1), np.stack([side * n[:, 0] * (1 - w), n[:, 1] * (1 - w) + (1 if front else -1) * w, .4 * k], 1)
    return f


def sleeve_place(p, side, bic, wri, cap, L, start=.030):
    S = B0.skeleton(p)
    n = "Right" if side > 0 else "Left"
    a, e = S[J[n + "Arm"]], S[J[n + "ForeArm"]]
    d = (e - a) / np.linalg.norm(e - a)
    o = np.array([side * math.sin(B0.ARM), 0, math.cos(B0.ARM)])
    f = np.array([0, 1.0, 0])

    def g(P):
        y = P[:, 1]
        w = np.interp(-y, [0, cap, L], [bic / 2, bic / 2, wri / 2])
        ang = np.clip(P[:, 0] / w, -1.05, 1.05) * math.pi
        r = np.interp(-y, [0, cap, L], [bic / 6.6, bic / 6.283, wri / 6.283])
        v = np.cos(ang)[:, None] * o + np.sin(ang)[:, None] * f
        return a + d * (-y - start)[:, None] + v * r[:, None], v
    return g


# ------------------------------------------------------------------ the cut
def cut(p, st, h, lines=False, seed=1):
    """jacket with a front that closes in the middle, set-in sleeves in one piece, stand collar. x from the middle outwards, y from the nape down"""
    m = form.measures(p)
    k = p["H"] / 1.81
    chest, hip = m["chestcircumference"] / 100, m["buttockcircumference"] / 100
    half = (chest + st["ease"]) / 2
    w = half / 2
    nw = m["neckcircumferencebase"] / 100 / 5.4 + st.get("neck", .006)
    bi, kid = m["biacromialbreadth"] / 200, form.kid(p)
    kb = 1 + kid * (abs(B0.skeleton(p)[J["LeftArm"]][0]) * 1.10 / bi - 1)       # a child: as wide as form.py makes it
    bw = bi * kb + st.get("drop", .018)
    sl = m["shoulderlength"] / 100 * kb + st.get("drop", .018)
    sc = -st.get("scye", .246) * k
    by = -st["length"] * k
    wy = -.41 * k
    wh = max(w - .006, (hip + st.get("hipease", .075)) / 4)
    tipB = np.array([bw, .022 - math.sqrt(max(sl ** 2 - (bw - nw) ** 2, .0009))])
    tipF = np.array([bw - .006, tipB[1] - .006])
    nB = np.array([nw, .022])
    nF = tipF + (np.array([nw, .020]) - tipF) / np.linalg.norm(np.array([nw, .020]) - tipF) * np.linalg.norm(nB - tipB)
    gy = -(m["neckcircumferencebase"] / 100 / 5.6 + st.get("neckdrop", .012))
    ahB = curve((w, sc), (tipB[0] - .006, sc + .060), (tipB[0] - .014, tipB[1] - .09), tipB)
    ahF = curve((w, sc), (tipF[0] - .004, sc + .036), (tipF[0] - .024, sc + .085), (tipF[0] - .020, tipF[1] - .07), tipF)
    waist = st.get("waist", .010)
    side = curve((wh, by), ((wh + w) / 2 - waist * .7, (by + wy) / 2), (w - waist, wy), (w, sc))
    C = Cut(h, seed)
    sp = st.get("sp")
    bind = st.get("bind", .015)
    qy = by + bind + sp * np.arange(40) if sp else np.zeros(0)
    qy = qy[qy < .03]
    ql = [line((-1, y), (1, y)) for y in qy]
    strip = st.get("strip", .012)
    LB = apart(ql, h) if lines and sp else []
    po = st.get("pocket")                          # welt: share of the width below and above, height over the hem
    pk = np.array([[wh * po[0], by + po[2] * k], [wh * po[1], by + po[3] * k]]) if po else None
    LF = []
    if lines and sp:
        LF = [line((strip, by), (strip, .1))]
        if po:
            o_ = (pk[1] - pk[0]) / np.linalg.norm(pk[1] - pk[0]); o_ = np.array([o_[1], -o_[0]]) * .0065
            LF += [pk + o_, pk - o_]
        LF = apart(LF + [line((strip, y), (wh + .02, y)) for y in qy], h)
    nk = bez(nB, (nw - .010, .004), (nw * .5, 0), (0, 0), 24)
    nk = np.concatenate([nk, (nk[::-1] * [-1, 1])[1:]])
    mi = np.array([-1, 1])
    C.piece("B", dict(hem=line((-wh, by), (wh, by), 40), sideR=side, ahR=ahB, shR=line(tipB, nB, 16), neck=nk, shL=line(nB * mi, tipB * mi, 16), ahL=ahB[::-1] * mi, sideL=side[::-1] * mi), lines=LB)
    # sleeve
    arms = st.get("sleeves", True)
    Ls = (m["shoulderelbowlength"] + m["radialestylionlength"]) / 100 + st.get("long", .034)
    bic, wri = m["bicepscircumferenceflexed"] / 100 + st["sleeve"], m["wristcircumference"] / 100 + st.get("wrist", .085)
    La = length(ahB) + length(ahF)

    def caps(c):
        return bez((0, 0), (bic * .24, 0), (bic * .25, -c), (bic * .5, -c)), bez((-bic * .5, -c), (-bic * .30, -c * .94), (-bic * .26, 0), (0, 0))
    lo, hi = .04, .24
    for _ in range(40):
        c = (lo + hi) / 2
        lo, hi = (c, hi) if sum(map(length, caps(c))) < La * 1.02 else (lo, c)
    cF, cB = caps(c)
    cap = c
    sq = -Ls + bind + sp * np.arange(40) if sp else np.zeros(0)
    sq = sq[sq < 0]
    LS = [line((-1, y), (1, y)) for y in sq] if lines and sp else []
    if not arms:
        LS = []
    for s in "RL":
        C.piece("F" + s, dict(cf=line((0, by), (0, gy), 40), neck=bez((0, gy), (nw * .58, gy), (nw * .97, gy * .42), nF, 40), sh=line(nF, tipF, 16), ah=ahF[::-1], side=side[::-1], hem=line((wh, by), (0, by), 24)), lines=LF)
        C.sew("F" + s, "sh", "B", "sh" + s); C.sew("F" + s, "side", "B", "side" + s)
        if not arms:
            continue
        C.piece("S" + s, dict(capF=cF, uF=line(cF[-1], (wri / 2, -Ls), 40), cuff=line((wri / 2, -Ls), (-wri / 2, -Ls), 16), uB=line((-wri / 2, -Ls), cB[0], 40), capB=cB), lines=LS)
        C.sew("F" + s, "ah", "S" + s, "capF"); C.sew("B", "ah" + s, "S" + s, "capB"); C.sew("S" + s, "uF", "S" + s, "uB")
    if st.get("closed", True):
        C.sew("FR", "cf", "FL", "cf")
    lF, lB = length(C.P["FR"]["E"]["neck"]), length(nk)
    t, H = 2 * lF + lB, st["collar"] * k ** .5
    if H:
        Hf = H * st.get("front", .72)                                       # lower under the chin
        hk = lambda x: Hf + (H - Hf) * ss(np.minimum(x, t - x), .01, .15)
        x_ = np.linspace(t - .004, .004, 90)
        LK = apart([line((strip, 0), (strip, H)), line((t - strip, 0), (t - strip, H)), np.stack([x_, hk(x_) * .5], 1)[::-1]], h) if lines and sp else []
        C.piece("K", dict(a=line((0, 0), (lF, 0), 20), b=line((lF, 0), (lF + lB, 0), 20), c=line((lF + lB, 0), (t, 0), 20), e1=line((t, 0), (t - .004, Hf), 6), top=np.stack([x_, hk(x_)], 1), e2=line((.004, Hf), (0, 0), 6)), lines=LK)
        C.sew("K", "a", "FR", "neck"); C.sew("K", "b", "B", "neck"); C.sew("K", "c", "FL", "neck")
    # places
    zn = m["cervicaleheight"] / 100
    a, b = half / math.pi * 1.24, half / math.pi * .82
    jx = abs(B0.skeleton(p)[J["LeftArm"]][0])
    if kid and a > jx * .98:                                                # arms must begin outside the body of the jacket
        a, b = jx * .98, half / math.pi * 2 - jx * .98
    pl = {}
    for q, s in ((1, "R"), (-1, "L")):
        pl["F" + s] = trunk_place(q, True, half, a, b, 0., zn, sc, tipF[1], side)
        pl["S" + s] = sleeve_place(p, q, bic, wri, cap, Ls)
    fb = {q: trunk_place(q, False, half, a, b, 0., zn, sc, tipB[1], side) for q in (1, -1)}

    def back(P):
        r, l = fb[1](np.abs(P) * [1, 0] + P * [0, 1]), fb[-1](np.abs(P) * [1, 0] + P * [0, 1])
        q = (P[:, 0] >= 0)[:, None]
        return np.where(q, r[0], l[0]), np.where(q, r[1], l[1])
    pl["B"] = back

    def collar(P):
        ang = np.interp(P[:, 0], [0, lF, lF + lB, t], [.06, 1.45, 2 * math.pi - 1.45, 2 * math.pi - .06])
        ho = np.stack([np.sin(ang), np.cos(ang), 0 * ang], 1)
        X = np.array([0, .008, zn + .014]) + ho * [nw * 1.05, nw * 1.0, 0]
        fo = st.get("fold")
        y = P[:, 1] if not fo else np.minimum(P[:, 1], fo) - np.maximum(P[:, 1] - fo, 0) * .80
        if fo:
            X += ho * (np.maximum(P[:, 1] - fo, 0) * .60 + .005 * (P[:, 1] > fo))[:, None]
        X[:, 2] += y + gy * (.5 + .5 * np.cos(ang)) ** 1.2
        return X, ho
    pl["K"] = collar
    info = dict(m=m, arms=arms, half=half, w=w, wh=wh, pk=pk, nw=nw, sc=sc, by=by, wy=wy, gy=gy, cap=cap, Ls=Ls, bic=bic, wri=wri, qy=qy, sq=sq, H=H, t=t, lF=lF, lB=lB, strip=strip, bind=bind, zn=zn, k=k, tip=tipB, armhole=La)
    return C, pl, info


def jaw(p):
    """chin and jaw for the collar to lie against (measured on heads.head_mesh)"""
    k = B0.head_size(p) / .225
    h = B0.skeleton(p)[J["Head"]]
    r = (.021 * k, .021 * k)
    return [("Head", h + np.array([0, .069, -.001]) * k, h + np.array([q * .034, .018, .012]) * k, r, r, dict(g=5)) for q in (-1, 1)]


def apart(L, h):
    """lines cut where they come too near to one before them, so that no two points fall together"""
    out, tree = [], np.zeros((0, 2))
    for l in L:
        q = sew.even(l, max(1, int(round(length(l) / h))))
        ok = np.ones(len(q), bool) if not len(tree) else sew.cKDTree(tree).query(q)[0] > .60 * h
        i = np.flatnonzero(np.diff(np.r_[False, ok, False].astype(int)))
        for a, b in zip(i[::2], i[1::2]):
            if b - a > 1:
                out.append(q[a:b])
        tree = np.concatenate([tree, q[ok]])
    return out


def ringed(S, B, keys, f):
    """elastic: sewn edges or borders drawn together by the factor f"""
    on = np.zeros(S["n"], bool)
    for q in keys:
        on[S["edge"][q]] = True
    m = on[B["E"]].all(1)
    B["L"][m] *= f
    B["co"][m] *= .3


def edges(S, *names):
    return [k for k in S["edge"] if k[1] in names]


def wrists(S, C, info, gap, wrist=.0025):
    """how far each point keeps from the body: less at the wrist, so that the cuff can close"""
    g = np.full(len(S["p2"]), gap)
    for i, k in enumerate(S["names"]):
        if k[0] == "S":
            a = S["panel"] == i
            g[a] = wrist + (gap - wrist) * ss(S["p2"][a, 1] + info["Ls"], .012, .070)
    return weld(S, g)


def draw(S, st, info, q, f=1.0):
    """rest lengths: collar narrower at the top, ribs and elastic drawn together. q = places on the flat cloth, changed in place"""
    P2 = S["p2"]
    for i, k in enumerate(S["names"]):
        a = S["panel"] == i
        y = P2[a, 1]
        if k[0] == "K":
            q[a, 0] = info["t"] / 2 + (q[a, 0] - info["t"] / 2) * (1 - (st.get("lean", .09) if not st.get("fold") else -.10) * y / max(info["H"], .01))
        elif k[0] == "S" and st.get("cuff"):
            q[a, 0] *= st["cuff"] + (1 - st["cuff"]) * ss(y + info["Ls"], info["bind"] * .9, info["bind"] * 1.25)
        elif k[0] in "FB":
            if st.get("hem"):
                q[a, 0] *= st["hem"] + (1 - st["hem"]) * ss(y - info["by"], info["bind"] * .9, info["bind"] * 1.25)
            if st.get("cinch"):
                q[a, 0] *= 1 - (1 - st["cinch"]) * np.exp(-((y - info["wy"]) / .018) ** 2)
    return q


def crease(S, B, info, st):
    """collar that is folded over: no stiffness in the fold"""
    if not st.get("fold") or not info["H"]:
        return
    y = np.full(len(S["p2"]), 9.)
    a = S["panel"] == S["names"].index("K")
    y[a] = np.abs(S["p2"][a, 1] - st["fold"])
    y = weld(S, y, "min")
    B["al"][(y[B["H"][:, :2]] < S["h"] * .9).all(1)] = 1e6


def threads(S, st):
    """an open front may not fall off the shoulders: loose threads from edge to edge, shorter at the neck"""
    if st.get("closed", True):
        return None
    a, b = S["edge"][("FR", "cf")], S["edge"][("FL", "cf")]
    n = min(len(a), len(b))
    a, b = a[-n:], b[-n:]
    if S["X0"][a[0], 2] > S["X0"][a[-1], 2]:
        a = a[::-1]
    if S["X0"][b[0], 2] > S["X0"][b[-1], 2]:
        b = b[::-1]
    t = np.linspace(0, 1, n)                                               # 0 at the hem
    return np.stack([a, b], 1), -(st.get("open", .15) - .035 * t), np.full(n, 1e-4)


def astray(p, S, R, info, fig):
    """how far the forearm lies beside the middle of its sleeve (m), the worse one of both"""
    if not info["arms"]:
        return 0.
    o, B = 0., B0.skeleton(p)
    for s_, n in (("L", "Left"), ("R", "Right")):
        M = fig.M[J[n + "ForeArm"]]
        e, w = (M[:, :3] @ B[J[n + q]] + M[:, 3] for q in ("ForeArm", "Hand"))
        d = (w - e) / np.linalg.norm(w - e)
        a = np.flatnonzero(S["panel"] == S["names"].index("S" + s_))
        for y in (.010, .075):
            i = a[np.abs(S["p2"][a, 1] + info["Ls"] - y) < .012]
            c = R["X"][S["weld"][i]].mean(0) - e
            o = max(o, float(np.linalg.norm(c - d * (c @ d))))
    return o


def arms_only(p, S, info, fig):
    """a sleeve touches only its own arm and the body of the jacket no forearm, so nothing hooks while the arms move; the lower sleeve is led softly along the forearm"""
    if not info["arms"]:
        return None, None
    bone = np.array([JN[i] for i in fig.b])
    pt = np.zeros(S["n"], int)                                              # 0 body, 1 left, 2 right; the seam of the armhole belongs to the body
    for q, s_ in ((1, "L"), (2, "R")):
        pt[S["weld"][S["panel"] == S["names"].index("S" + s_)]] = q
    pt[S["weld"][~np.isin(S["panel"], [S["names"].index("SL"), S["names"].index("SR")])]] = 0
    far = np.array(["ForeArm" in b or "Hand" in b for b in bone])
    cl = [(np.flatnonzero(pt == 0), np.flatnonzero(~far))]
    for q, n in ((1, "Left"), (2, "Right")):
        cl.append((np.flatnonzero(pt == q), np.flatnonzero(np.array([b.startswith(n) and ("Arm" in b or "Hand" in b or "Shoulder" in b) for b in bone]))))
    sl = np.isin(S["panel"], [S["names"].index("SL"), S["names"].index("SR")]) & (S["p2"][:, 1] < -info["cap"] - .10)
    i = np.unique(S["weld"][sl])
    return cl, (i, .004)


def coarse(p, st, fig, under=(), h=.0165, T=(.6, .8, .6)):
    C, pl, info = cut(p, st, h)
    S = C.make(pl)
    q = draw(S, st, info, S["p2"].copy())
    B = sew.build(dict(S, p2=q), rho=st.get("rho", .36), bend=st.get("bend", 1.3e-4), stretch=1.5e-4, shear=5, per={"K": dict(bend=st.get("stand", 1.6e-3) if not st.get("fold") else 2 * st["bend"], rho=.30)} if info["H"] else None)
    crease(S, B, info, st)
    cl, ho = arms_only(p, S, info, fig)
    R = sew.settle(S, B, fig, under=under, T=T, name="jacket", gap=wrists(S, C, info, st["gap"]), mu=.3 if st.get("closed", True) else .5, ties=threads(S, st), classes=cl, hold=ho)
    print(f"   sleeve: forearm {astray(p, S, R, info, fig) * 1000:.0f} mm beside the middle", flush=True)
    return C, S, R, info


def flatfine(p, st, fig, Sc, Rc, h, under=(), seed=7, rest=.42):
    """the same garment cut again finely, begun where the coarse one lies: smaller folds"""
    on = sew.On(Sc, Rc)
    C, _, info = cut(p, st, h, lines=True, seed=seed)
    for k in C.P:                                                          # stitching gets points of its own, so that the line is clean
        C.P[k]["lines"] = apart([q for q in marks(st, info, k)], h)
    S = C.make({k: (lambda P, k=k: on.at(k, P)[:2]) for k in C.P})
    P2, pan, names = S["p2"], S["panel"], S["names"]
    W, A = np.zeros((len(P2), Rc["W"].shape[1])), np.zeros((len(P2), 3))
    for i, k in enumerate(names):
        a = pan == i
        A[a], _, W[a] = on.at(k, P2[a])[:3]
    W = weld(S, W); W /= W.sum(1, keepdims=True)
    f = weld(S, wave(P2, .13, seed + 5))
    q = P2 * st["more"]
    q = draw(S, st, info, q)
    B = sew.build(dict(S, p2=q), rho=st.get("rho", .4), bend=st.get("fine", 2e-5), stretch=1.5e-4, shear=4, per={"K": dict(bend=st.get("stand", 1.2e-3) if not st.get("fold") else 2 * st["fine"])} if info["H"] else None)
    B["L"] *= 1 + .010 * f[B["E"]].mean(1)
    crease(S, B, info, st)
    r = sew.settle(S, B, fig, under=[dict(X=form.pose(fig.M, u["V"], u["W"]), T=u["T"], gap=u.get("gap", .004)) for u in under], T=(.05, .05, rest), dt=1 / 1600., name="fine", gap=wrists(S, C, info, st["gap"]), still=dict(pin=np.zeros(0, int), at=np.zeros((0, 3))), mu=.35, block=8, ties=threads(S, st))
    r["W"], r["V"] = W, form.unpose(fig.M, r["X"], W)
    d = np.minimum(np.minimum(stitched(S, C), S["seam"]), S["free"] + .009)
    for i, k in enumerate(names):
        a = np.flatnonzero(pan == i)
        for l in marks(st, info, k):
            d[a] = np.minimum(d[a], sew.segd(l, P2[a]))
    return C, S, r, dict(info, d=weld(S, d, "min"))


def marks(st, info, k):
    """stitching and seams that are only drawn"""
    by, w, b, L = info["by"], info["w"], info["bind"], info["Ls"]
    if k[0] == "S":
        o = [line((-1, -L + b), (1, -L + b))]
        if st.get("marks"):
            o.append(line((-.32 * info["bic"], -info["cap"] * .8), (-.30 * info["wri"], -L), 12))         # second seam of the sleeve, at the back
        return o
    if k[0] == "K":
        return []
    o = [line((-1, by + b), (1, by + b))]
    m = st.get("marks")
    yk = info["tip"][1] - .055
    if m == "denim":
        if k[0] == "F":
            o += [line((0, yk - .02), (w, yk - .02)), line((.056, by + b), (.080, yk - .02), 20), line((.115, by + b), (.150, yk - .02), 20), line((.034, by), (.034, 0), 20)]
        else:
            o += [line((-w, yk), (w, yk)), line((.055, by + b), (.095, yk), 20), line((-.055, by + b), (-.095, yk), 20)]
    if m == "leather":
        if k[0] == "F":
            o += [line((0, yk), (w, yk - .012)), line((.105, by), (.120, yk), 20)]
        else:
            o += [line((-w, yk - .02), (w, yk - .02)), line((.110, by), (.115, yk - .02), 20), line((-.110, by), (-.115, yk - .02), 20), line((-w, info["wy"]), (w, info["wy"]))]
    if st.get("cinch"):
        o += [line((-1, info["wy"]), (1, info["wy"]))]
        o += [line((-w, yk - .03), (w, yk - .03))] if k == "B" else []
    return o


# ------------------------------------------------------------------ noise on the flat cloth
def wave(q, size, seed, n=5):
    """soft random field, about -1..1"""
    r = np.random.default_rng(seed)
    o = np.zeros(len(q))
    for i in range(n):
        a = r.uniform(0, 2 * np.pi)
        f = 2 * np.pi / size * r.uniform(.6, 1.5)
        o += np.sin((q @ [math.cos(a), math.sin(a)]) * f + r.uniform(0, 6.28))
    return o / math.sqrt(n / 2) / 1.6


def stitched(S, C):
    """for every flat point: distance to the next stitching inside its piece, and whether it lies on one"""
    d = np.full(len(S["p2"]), 9.)
    for i, k in enumerate(S["names"]):
        a = np.flatnonzero(S["panel"] == i)
        for l in C.P[k]["lines"]:
            d[a] = np.minimum(d[a], sew.segd(l, S["p2"][a]))
    return d


def weld(S, v, how="mean"):
    if how == "min":
        o = np.full(S["n"], np.inf); np.minimum.at(o, S["weld"], v); return o
    c = np.bincount(S["weld"], minlength=S["n"])
    if v.ndim == 1:
        return np.bincount(S["weld"], v, S["n"]) / c
    return np.stack([np.bincount(S["weld"], v[:, i], S["n"]) for i in range(v.shape[1])], 1) / c[:, None]


def shellfine(p, st, fig, Sc, Rc, info, h=.0102, under=(), seed=7):
    """the outer cloth, stitched to the settled jacket and filled"""
    on = sew.On(Sc, Rc)
    C, _, info = cut(p, st, h, lines=True, seed=seed)
    pl = {k: (lambda P, k=k: (lambda r: (r[0] + r[1] * .004, r[1]))(on.at(k, P))) for k in C.P}
    S = C.make(pl)
    dq = stitched(S, C)
    P2, pan, names = S["p2"], S["panel"], S["names"]
    A, N, W = np.zeros((len(P2), 3)), np.zeros((len(P2), 3)), np.zeros((len(P2), Rc["W"].shape[1]))
    for i, k in enumerate(names):
        a = pan == i
        A[a], N[a], W[a] = on.at(k, P2[a])[:3]
    A, N, W = weld(S, A), weld(S, N), weld(S, W)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    W /= W.sum(1, keepdims=True)
    all_ = np.minimum(np.minimum(dq, S["seam"]), S["free"])
    d = weld(S, all_, "min")
    # height of the filling
    c = st["sp"] / 2
    u = np.clip(all_ / c, 0, 1)
    lo = st["loft"] * np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1))
    flat = np.zeros(len(P2), bool)
    for i, k in enumerate(names):
        a = pan == i
        row = np.floor((P2[a, 1] - info["by"] - info["bind"]) / st["sp"] + (0 if k[0] != "S" else .37)).astype(int)
        r = np.random.default_rng(seed + i).uniform(-.16, .16, 200)
        lo[a] *= 1 + .6 * r[row % 200] + .13 * wave(P2[a] * [1, .45], .15, seed + 31 * i)
        if k[0] == "K":
            lo[a] *= .8
        if k[0] == "S":
            lo[a] *= .25 + .75 * ss(P2[a, 1] + info["Ls"], info["bind"] * .9, info["bind"] * 1.3)
        if k[0] == "F":
            lo[a] *= np.where(P2[a, 0] < info["strip"], 0, 1)
            if info["pk"] is not None:
                dp = sew.segd(info["pk"], P2[a])
                lo[a] *= ss(dp, .0066, .022)
                flat[a] = dp < .0068
    lo = np.maximum(weld(S, lo), 0)
    q = P2.copy()                                                            # how large the outer cloth is really cut
    for i, k in enumerate(names):
        a = pan == i
        r_ = np.interp(-q[a, 1], [0, info["cap"], info["Ls"]], [info["bic"], info["bic"], info["wri"]]) / 6.283 if k[0] == "S" else info["nw"] if k[0] == "K" else np.full(a.sum(), info["half"] / math.pi)
        g = 1 + st["more"][0] * st["loft"] / r_
        x0 = info["t"] / 2 if k[0] == "K" else 0
        q[a, 0] = x0 + (q[a, 0] - x0) * g
        q[a, 1] *= 1.12 if k[0] == "K" else st["more"][1]
    if info["H"]:
        draw(S, dict(lean=.0), info, q)
    B = sew.build(dict(S, p2=q), rho=.11, bend=st.get("nylon", 6e-6), stretch=2.0e-4, shear=3)
    f = weld(S, wave(P2, .11, seed + 5))
    B["L"] *= 1 + .012 * f[B["E"]].mean(1)
    # stitches: every second point of a line is held, those between may pucker
    st_ = d < 1e-4
    rg = np.random.default_rng(seed)
    idx = np.flatnonzero(st_)
    held = np.zeros(S["n"], bool)
    e_ = np.sort(B["E"][st_[B["E"]].all(1)], 1)
    nb = {}
    for x, y in e_:
        nb.setdefault(x, []).append(y); nb.setdefault(y, []).append(x)
    for i in idx[rg.permutation(len(idx))]:
        if not any(held[j] for j in nb.get(i, ())):
            held[i] = True
    fl = weld(S, ((np.char.startswith(np.array(names)[pan], "F")) & (P2[:, 0] < info["strip"] + 1e-4)).astype(float), "mean") > .5
    held |= fl | (weld(S, flat.astype(float)) > .5)
    for k in S["edge"]:
        if k[1] in ("hem", "cuff", "e1", "e2", "top", "cf") or not info["arms"] and k[1][:2] == "ah":
            held[S["edge"][k]] = True
    pin = np.flatnonzero(held)
    at = A[pin] + N[pin] * .0026
    acc = st.get("fill", 40.0) / .11

    def fill(t, X):
        z = ((X - A) * N).sum(1)
        return N * (acc * min(1., t / .10) * np.clip((lo - z) / np.maximum(lo, .003), -.6, 1.0) * (lo > 0))[:, None]
    un = [dict(X=Rc["X"], T=Sc["tri"], gap=.0015)]
    r = sew.settle(S, B, fig, under=un, T=(.05, .05, st.get("rest", .34)), dt=1 / 1800., name="shell", gap=.004, still=dict(pin=pin, at=at, k=1.), mu=.15, delta=.0072, wind=fill, visc=(.5, .05), block=8)
    r["W"] = W
    r["V"] = form.unpose(fig.M, r["X"], W)
    d = weld(S, np.minimum(np.minimum(dq, S["seam"]), S["free"] + .007), "min")   # for the colour: an edge is no stitching
    return C, S, r, dict(info, d=d, lo=lo, A=A, N=N)


# ------------------------------------------------------------------ pieces
def piece(q, col, mat, tint, **k):
    n = len(q["V"])
    a = np.clip(np.asarray(q["seam"], float) / .04, 0, 1)
    c = np.broadcast_to(np.asarray(col, float), (n, 3))
    return dict(V=np.asarray(q["V"], "f4"), Q=sew.tri4(q["Q"]).astype("i4"), W=np.asarray(q["W"], "f4"), uv=np.asarray(q["uv"], "f4"), col=np.concatenate([c, a[:, None]], 1).astype("f4"), mat=mat, tint=tint, **k)


def back(q, M):
    return dict(q, V=form.unpose(M, q["X"], q["W"]))


def ribbon(P, N, side, W, prof, uv0=0.0):
    """strip along P with the cross section prof = [(across, up), ...]"""
    m, n = len(P), len(prof)
    prof = np.asarray(prof, float)
    X = P[:, None] + side[:, None] * prof[None, :, :1] + N[:, None] * prof[None, :, 1:]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] + uv0
    i, k = [q.ravel() for q in np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")]
    Q = np.stack([i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k], 1)
    X = X.reshape(-1, 3)
    g = np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]])
    if (g * N[Q[:, 0] // n]).sum() < 0:
        Q = Q[:, ::-1]
    uv = np.stack([np.tile(prof[:, 0], m), np.repeat(s, n)], 1)
    return dict(X=X, W=np.repeat(W, n, 0), Q=Q, uv=uv, seam=np.full(len(X), .02))


def zipper(on, info, top=None, n=70):
    """closed zip in the middle: tape, two rows of teeth (the shader cuts them), slider with its tab"""
    y = np.linspace(info["by"] + .004, info["gy"] - .001 if top is None else top, n)
    X, N, W, ex, ey = on.at("FR", np.stack([np.full(n, .0002), y], 1))
    X2, N2, W2, ex2, ey2 = on.at("FL", np.stack([np.full(n, .0002), y], 1))
    P, N, W = (X + X2) / 2, N + N2, (W + W2) / 2
    N /= np.linalg.norm(N, axis=1)[:, None]
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    s = np.cross(t, N); s /= np.linalg.norm(s, axis=1)[:, None]
    tape = ribbon(P, N, s, W, [(-.0068, .0004), (-.0060, .0016), (.0060, .0016), (.0068, .0004)])
    teeth = ribbon(P, N, s, W, [(-.0031, .0014), (-.0026, .0031), (0, .0036), (.0026, .0031), (.0031, .0014)])
    i = n - 2                                                              # slider
    c, a, b, u = P[i], N[i], s[i], t[i]
    def box(o, sx, sy, sz):
        g = np.array([[x, y_, z] for z in (0, 1) for y_ in (-1, 1) for x in (-1, 1)], float)
        v = o + g[:, :1] * sx / 2 * b + g[:, 1:2] * sy / 2 * u + g[:, 2:] * sz * a
        q = np.array([[4, 5, 7, 6], [0, 2, 3, 1], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]])
        return dict(X=v, V=v, W=np.repeat(W[i:i + 1], 8, 0), Q=q, uv=np.zeros((8, 2)), seam=np.full(8, .02))
    sl = sew.join_pieces([box(c + a * .002, .0095, .011, .0045), box(c + a * .0052 - u * .017 + b * .001, .0055, .026, .0016)])
    sl["seam"] = np.full(len(sl["X"]), .02)
    return tape, teeth, sl


def pockets(on, info, M, col, mat):
    """welt pockets: lip of the outer cloth, dark slit behind it"""
    out = []
    for s_ in "RL":
        if info["pk"] is None:
            continue
        q = sew.even(info["pk"], 26)
        X, N_, W_, ex, ey = on.at("F" + s_, q)
        t = np.gradient(X, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        sd = np.cross(t, N_); sd /= np.linalg.norm(sd, axis=1)[:, None]
        sd *= np.sign((sd * ex).sum(1).mean())                              # towards the side seam
        w_ = np.sin(np.linspace(0, math.pi, 27)) ** .25
        lip = ribbon(X, N_ * w_[:, None], sd, W_, [(-.0070, -.0005), (-.0068, .0022), (-.0050, .0040), (.0010, .0044), (.0026, .0034), (.0030, .0004)])
        lip["seam"] = np.tile([.0005, .001, .006, .006, .003, .0002], 27)
        slit = ribbon(X, N_, sd, W_, [(.0026, .0006), (.0052, .0010), (.0060, .0004)])
        out += [piece(back(lip, M), col["top"], mat, "top", name="lip" + s_), piece(back(slit, M), (.004, .004, .004), "jackets_tape", None, name="slit" + s_)]
    return out


def only(S, R, N, f):
    """part of the sewn cloth: triangles for which f(names of their pieces) holds"""
    T = S["tri"][f]
    us = np.unique(T); m = np.full(S["n"], -1); m[us] = np.arange(len(us))
    return R["X"][us], m[T], N[us], R["W"][us], m


def stub(S, R, info, fig, p, col, mat):
    """a hand in the pocket: the sleeve is closed by a dark end a little inside, so that nobody looks into an empty pipe"""
    L = []
    for s_, k in zip("LR", p.get("hands", ("", ""))):
        if k != "pocket" or not info["arms"]:
            continue
        e = S["edge"][("S" + s_, "cuff")]
        e = e[:-1] if e[0] == e[-1] else e
        X = R["X"][e]
        c = X.mean(0)
        n = fig.M[J[("Left" if s_ == "L" else "Right") + "ForeArm"], :, :3] @ B0.skeleton(p)[J[("Left" if s_ == "L" else "Right") + "Hand"]] + fig.M[J[("Left" if s_ == "L" else "Right") + "ForeArm"], :, 3] - c
        n = c - R["X"][np.argsort(np.linalg.norm(R["X"] - c, axis=1))[:260]].mean(0); n /= np.linalg.norm(n) + 1e-9
        V = np.concatenate([X - n * .006, (c - n * .004)[None]])
        i = np.arange(len(e)); j = (i + 1) % len(e); q = np.stack([i, j, np.full(len(e), len(e))], 1)
        g = np.cross(V[q[:, 1]] - V[q[:, 0]], V[q[:, 2]] - V[q[:, 0]])
        q = q if (g @ n).sum() > 0 else q[:, ::-1]
        L.append(dict(X=V, W=np.concatenate([R["W"][e], R["W"][e].mean(0)[None]]), Q=q, uv=np.zeros((len(V), 2)), seam=np.full(len(V), .02)))
    return [piece(back(q, fig.M), np.array(col["top"]) * .35, mat, "top", name="stub") for q in L]


def finish(p, st, S, R, info, fig, col):
    """all shown parts of a jacket"""
    M, mat = fig.M, st["mat"]
    on = sew.On(S, R)
    N, T = on.N, S["tri"]
    arms, H = info["arms"], info["H"]
    grp = [{"FR"}, {"FL"}] + ([{"SR"}, {"SL"}] if arms else []) + ([{"K"}] if H else [])
    o = sew.shell(S, R, split=grp)
    o["seam"] = info["d"][o["src"]]
    o = centred(o)
    out = [piece(o, col["top"], mat, "top", name="shell")]
    down_ = bool(st.get("sp"))
    up = np.concatenate([S["edge"][k] for k in edges(S, "e1", "e2", "top")]) if H else np.zeros(0, int)
    b = sew.border(R["X"], T, N, R["W"], th=.007 if down_ else st.get("th", .0035), width=.022, skip=up, round_=.6)
    out.append(piece(back(b, M), col["top"], mat, "top", name="hem"))
    if H:
        X, Tk, Nk, Wk, m = only(S, R, N, S["panel"][S["tri2"][:, 0]] == S["names"].index("K"))
        low = m[np.concatenate([S["edge"][("K", e)] for e in "abc"])]
        b = sew.border(X, Tk, Nk, Wk, th=.013 if down_ else st.get("th", .0035) * 1.3, width=.75 * H if not st.get("fold") else .02, round_=.7, skip=low)
        out.append(piece(back(b, M), col["top"], mat, "top", name="collar"))
    out += pockets(on, info, M, col, mat) if st.get("pocket") else []
    out += stub(S, R, info, fig, p, col, mat)
    lin = col.get("lining", np.array(col["top"]) * .35)
    met = col.get("zip", (.50, .48, .44))
    if st.get("zip"):
        tape, teeth, sl = zipper(on, info)
        out += [piece(back(tape, M), lin, "jackets_tape", None, name="tape"), piece(back(teeth, M), met, "jackets_zip", None, name="teeth"), piece(back(sl, M), met, "jackets_metal", None, name="slider")]
    # sewn-on parts of the plain jackets
    by, gy, w, k = info["by"], info["gy"], info["w"], info["k"]
    def rect(c, a, b, cut_=.0):
        """flap or pocket: middle of the upper edge, width, height"""
        x, y = c
        q = [(x - a / 2, y), (x + a / 2, y), (x + a / 2, y - b + cut_), (x + a / 2 - cut_, y - b), (x - a / 2 + cut_, y - b), (x - a / 2, y - b + cut_)] if cut_ else [(x - a / 2, y), (x + a / 2, y), (x + a / 2, y - b), (x - a / 2, y - b)]
        q = np.array(q)
        return np.concatenate([sew.even(line(u, v), max(1, int(round(np.linalg.norm(u - v) / .010))))[:-1] for u, v in zip(q, np.roll(q, -1, 0))])
    def sewn(piece_, po, lift, th, name_):
        out.append(piece(back(sew.patch(on, piece_, po, .0105, lift, th), M), col["top"], mat, "top", name=name_))
    knobs = []
    f = st.get("flaps")
    if f:
        P_ = []
        if f in ("hip", "four"):
            P_.append((np.array([.60 * w, info["wy"] - .115 * k]), .165, .185, .062))
        if f in ("chest", "four"):
            P_.append((np.array([.095, info["tip"][1] - .055 - .035]) if f == "chest" else np.array([.105, info["tip"][1] - .095]), .115, .130, .048))
        for c, a, h_, fl in P_:
            for s_ in "RL":
                sewn("F" + s_, rect(c - [0, .008], a, h_, .012), lambda q: np.full(len(q), .0012), .0030, "bag" + s_)
                sewn("F" + s_, rect(c, a + .008, fl, .014), lambda q, c=c, fl=fl: .0050 + .0045 * np.clip((c[1] - q[:, 1]) / fl, 0, 1), .0032, "flap" + s_)
                knobs.append(("F" + s_, (c[0], c[1] - fl + .013), .0125))
    if st.get("placket"):
        y0, y1 = by + .004, gy - .004
        po = np.array([(.0008, y0), (.052, y0), (.052, y1), (.0008, y1)])
        po = np.concatenate([sew.even(line(u, v), max(1, int(round(np.linalg.norm(u - v) / .012))))[:-1] for u, v in zip(po, np.roll(po, -1, 0))])
        sewn("FL", po, lambda q: .0010 + .0025 * np.clip((.052 - q[:, 0]) / .05, 0, 1), .0036, "placket")
        knobs += [("FL", (.026, y), .0065) for y in np.arange(y1 - .03, y0 + .03, -.125)]
    if st.get("closed") is False and not st.get("zip"):
        knobs += [("FL", (.014, y), .004) for y in np.arange(gy - .035, by + .02, -.095)]
    if knobs:
        B_ = sew.join_pieces([sew.button(on, a, q, r=.0078 if st["mat"] != "clothes_denim" else .0085, th=.0028, lift=l, holes=0, n=12) for a, q, l in knobs])
        B_["seam"] = np.full(len(B_["X"]), .02)
        out.append(piece(back(B_, M), col.get("knob", (.30, .27, .22) if mat != "jackets_rubber" else np.array(col["top"]) * .8), "jackets_metal" if mat != "jackets_rubber" else "jackets_knob", None, name="knobs"))
    return out


# ------------------------------------------------------------------ hood
def ringed_neck(S, R, info, fig, top=False):
    """line round the neck where a hood begins: from the front on the right round the back to the front on the left"""
    X = R["X"]
    if top:                                                                # out of a stand collar: along its upper edge, inside
        e = S["edge"][("K", "top")]
        P = X[e]
        n = sew.normals(X, S["tri"])[e]
        P = P - n * .011 - np.array([0, 0, .006])
        W = R["W"][e]
    else:
        r = []
        for k in (("FR", "neck"), ("B", "neck"), ("FL", "neck")):
            e = S["edge"][k]
            if r and np.linalg.norm(X[e[-1]] - X[r[-1]]) < np.linalg.norm(X[e[0]] - X[r[-1]]):
                e = e[::-1]
            elif not r and np.linalg.norm(X[e[0]] - X[S["edge"][("B", "neck")]].mean(0)) < np.linalg.norm(X[e[-1]] - X[S["edge"][("B", "neck")]].mean(0)):
                e = e[::-1]
            r += list(e if not r else e[1:])
        r = np.array(r)
        P, W = X[r], R["W"][r]
    x = (P - P.mean(0)) @ fig.M[J["Spine1"], :, :3]
    if x[0, 0] < x[-1, 0]:
        P, W = P[::-1], W[::-1]
    return P, W


def hood(p, fig, ring, Wr, up, under, col, mat, tint, h=.0115, size=1.0, rho=.55, bend=4e-5, th=.0045, seed=11, quilt=None, o=None):
    """two halves with a seam in the middle, sewn to the ring. up: on the head; else it falls down the back. -> pieces, X, tri, N, line of the front edge"""
    k = (B0.head_size(p) / .225) * size
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
    half = s[-1] / 2
    o_ = dict(lay=150., rim=4., time=1.1, wide=.6, long=.36, heavy=1.6)
    o_.update({q: v for q, v in (o or {}).items() if q in o_})
    HH, HD = (o_["long"] if not up else .342) * k, .245 * k
    bot = half
    C = Cut(h, seed)
    bk = curve((bot, 0), (max(HD, bot * .9) + .006, .10 * k), (HD + .004, .210 * k), (HD * .84, HH - .034), (HD * .44, HH + .010), (0, HH), n=90)
    for q in "RL":
        C.piece("O" + q, dict(bot=line((0, 0), (bot, 0), 40), back=bk, open=curve((0, HH), (.006 if not up else .022, HH * .55), (0, 0))), lines=[curve((.024, HH - .004), (.030 if not up else .046, HH * .55), (.024, .02))])
    C.sew("OR", "back", "OL", "back")
    A = fig.M[J["Head" if up else "Spine1"], :, :3]
    A = A if not up else .5 * (A + fig.M[J["Spine1"], :, :3])
    A = np.linalg.svd(A)[0] @ np.linalg.svd(A)[2]
    c = np.stack([np.interp(half, s, ring[:, i]) for i in range(3)])        # nape
    hj = fig.M[J["Head"], :, :3] @ B0.skeleton(p)[J["Head"]] + fig.M[J["Head"], :, 3]
    loc = lambda X: (X - c) @ A
    hl = loc(hj[None])[0] if up else np.array([0, .035, .03])

    def place(sg):
        def f(P):
            x, y = P.T
            a = np.clip(x / bot, 0, 1) * half
            a = a if sg > 0 else s[-1] - a
            b = loc(np.stack([np.interp(a, s, ring[:, i]) for i in range(3)], 1))
            u = np.clip(x / HD, 0, 1)
            wide = .100 * k * np.sqrt(np.clip(1 - u ** 3, 0, 1)) * (1 - .35 * ss(y, HH * .75, HH * 1.05))
            wide = wide * (1 + (o_["wide"] * (1 - u) if not up else 0))
            U = np.stack([sg * wide, hl[1] + (.108 if not up else .078) * k - x * .98, y * 1.0 + b[:, 2] * 0 + .01], 1)
            U[:, 0] += hl[0]
            w = ss(y, 0, .11)[:, None]
            Q = b * (1 - w) + U * w
            if not up:                                                    # laid back over the nape
                t = math.radians(o_["lay"]) * ss(y, 0, .10)
                pv = np.array([0, -.012, .016])
                d = Q - pv
                Q = pv + np.stack([d[:, 0], d[:, 1] * np.cos(t) - d[:, 2] * np.sin(t), d[:, 1] * np.sin(t) + d[:, 2] * np.cos(t)], 1)
            return Q @ A.T + c, np.repeat((sg * A[:, 0])[None], len(P), 0)
        return f
    S = C.make({"OR": place(1), "OL": place(-1)})
    B = sew.build(S, rho=rho, bend=bend, stretch=1.5e-4, shear=4)
    if not up:                                                              # the rim is a double hem: it rolls outwards in one round line and does not fold into corners
        dr = np.full(len(S["p2"]), 9.)
        for i_, k_ in enumerate(S["names"]):
            a_ = S["panel"] == i_
            dr[a_] = sew.segd(C.P[k_]["E"]["open"], S["p2"][a_])
        dr = weld(S, dr, "min")
        B["al"][dr[B["H"]].min(1) < .020] /= o_["rim"]
        B["mass"][dr < .020] *= o_["heavy"]
        sk = skull(p, .032)                                                 # room for hair between the rim and the head
        under = list(under) + (posed(fig, [sk]) if sk else [])
    pin, at = [], []
    for q, sg in (("R", 1), ("L", -1)):
        e = S["edge"][("O" + q, "bot")]
        a = np.linspace(0, half, len(e))
        P = np.stack([np.interp(a if sg > 0 else s[-1] - a, s, ring[:, i]) for i in range(3)], 1)
        f = np.linalg.norm(S["X0"][e[0]] - P[0]) > np.linalg.norm(S["X0"][e[-1]] - P[0])
        pin.append(e); at.append(P[::-1] if f else P)
    pin, at = np.concatenate(pin), np.concatenate(at)
    R = sew.settle(S, B, fig, under=list(under), T=(.05, .05, o_["time"] if not up else .5), dt=1 / 1500., name="hood " + ("up" if up else "down"), gap=.006, still=dict(pin=pin, at=at, k=1.), mu=.45 if up else .25, block=6)
    X = R["X"]
    tr = sew.cKDTree(ring)
    d, i = tr.query(X)
    if up:
        w = ss(d, .0, .10)[:, None]
        He = np.zeros(Wr.shape[1]); He[J["Head"]] = 1
        W = Wr[i] * (1 - w) + He * w
    else:
        W = Wr[i]
        for u in under[:1]:
            d2, i2 = sew.cKDTree(u["X"]).query(X)
            w = ss(d, .0, .12)[:, None]
            W = W * (1 - w) + (u["W"][i2] if u.get("W0") is None else u["W0"][i2]) * w
        for _ in range(10):
            W = .5 * W + .5 * B0.lap(W, B["E"])
        W /= W.sum(1, keepdims=True)
    R["W"] = W
    N = sew.normals(X, S["tri"])
    o = sew.shell(S, dict(R, V=X))
    o["seam"] = np.minimum(np.minimum(S["seam"], S["free"]), 9.)[np.unique(S["weld"], return_index=True)[1]][o["src"]]
    o["seam"] = np.minimum(o["seam"], np.minimum(weld(S, stitched(S, C), "min"), .04)[o["src"]])
    o["seam"] = np.where(np.isin(o["src"], np.concatenate([S["edge"][("OR", "open")], S["edge"][("OL", "open")]])), .012, o["seam"])
    b = sew.border(X, S["tri"], N, W, th=th, width=.030, skip=pin, round_=.7)
    # inside of the hood, seen from the front: the same cloth turned over, darker, 3 mm inside
    inn = dict(X=X - N * .0035, W=W, Q=S["tri"][:, ::-1], uv=np.zeros((len(X), 2)), seam=np.full(len(X), .02))
    out = [piece(back(o, fig.M), col, mat, tint, name="hood"), piece(back(b, fig.M), col, mat, tint, name="hoodedge"), piece(back(inn, fig.M), np.array(col) * .55, mat, tint, name="hoodin")]
    a, b = S["edge"][("OR", "open")], S["edge"][("OL", "open")]
    a = a if np.linalg.norm(X[a[0]] - ring[0]) < np.linalg.norm(X[a[-1]] - ring[0]) else a[::-1]
    b = b if np.linalg.norm(X[b[0]] - X[a[-1]]) < np.linalg.norm(X[b[-1]] - X[a[-1]]) else b[::-1]
    e = np.concatenate([a, b[1:]])
    return out, dict(X=X, T=S["tri"], N=N, W=W, edge=e)


def fur(h, fig, col, n=1200, long_=.036, seed=3):
    """fur along the front edge of a hood: small pointed tufts, denser at the root"""
    rg = np.random.default_rng(seed)
    e = h["edge"]
    P, N, W = h["X"][e], h["N"][e], h["W"][e]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    o = np.cross(t, N)
    d0 = P - h["X"][h["T"]].mean(1).mean(0)
    o *= np.sign((o * d0).sum(1).mean()); o /= np.linalg.norm(o, axis=1)[:, None] + 1e-9
    a = rg.uniform(0, s[-1], n)
    ip = lambda A: np.stack([np.interp(a, s, A[:, i]) for i in range(A.shape[1])], 1)
    p_, n_, o_, t_, w_ = ip(P), ip(N), ip(o), ip(t), ip(W)
    u = rg.uniform(0, 1, n)
    root = p_ - o_ * (u * .022)[:, None] + n_ * .002
    ang = (1 - u) * .95 + rg.normal(0, .30, n)                             # at the edge forwards, farther in upwards
    d = o_ * np.sin(ang)[:, None] + n_ * np.cos(ang)[:, None] + t_ * rg.normal(0, .35, n)[:, None]
    d /= np.linalg.norm(d, axis=1)[:, None]
    l = long_ * rg.uniform(.55, 1.15, n)
    sd = np.cross(d, rg.normal(0, 1, (n, 3))); sd /= np.linalg.norm(sd, axis=1)[:, None]
    g = np.array([0, 0, -1.0])
    b_ = l[:, None]
    wd = rg.uniform(.0024, .0042, n)[:, None]
    m1, m2 = root + d * b_ * .5 + g * b_ * .06, root + d * b_ + g * b_ * .28 + rg.normal(0, .003, (n, 3))
    X = np.stack([root - sd * wd, root + sd * wd, m1 - sd * wd * .7, m1 + sd * wd * .7, m2], 1).reshape(-1, 3)
    i = np.arange(n) * 5
    Q = np.concatenate([np.stack([i, i + 1, i + 3, i + 2], 1), np.stack([i + 2, i + 3, i + 4, i + 4], 1)])
    c = np.array(col) * rg.uniform(.55, 1.5, n)[:, None]
    c = np.repeat(c, 5, 0) * np.tile([.45, .45, .9, .9, 1.35], n)[:, None]
    q = piece(back(dict(X=X, W=np.repeat(w_, 5, 0), Q=Q, uv=np.zeros((5 * n, 2)), seam=np.zeros(5 * n)), fig.M), (1, 1, 1), "jackets_fur", None, name="fur")
    q["col"][:, :3] = c
    return q


def name(p):
    from crowd2 import cast2
    for i, q in cast2.CAST.items():
        if q is p or q.get("seed") == p.get("seed"):
            return i
    return "x" + hashlib.md5(json.dumps({k: str(v) for k, v in p.items()}, sort_keys=True).encode()).hexdigest()[:8]


def below(p, i):
    """trousers, sweater (signs) and the neck of the head (woman) as layers to lie on; colour of the sweater"""
    L, c = [], None
    try:
        from crowd2 import clothes
        for q in clothes.dress(p, only=True):
            if (q.get("tint") == "bottom" or q["mat"] == "clothes_knit") and len(q["V"]) > 1500:
                L.append(dict(V=np.asarray(q["V"], float), T=np.asarray(q["Q"])[:, :3].astype(np.int64), W=np.asarray(q["W"], float), gap=.004))
                c = np.asarray(q["col"])[:, :3].mean(0) if q["mat"] == "clothes_knit" else c
    except Exception as e:
        print("jackets: no clothes below,", type(e).__name__, e, flush=True)
    n = skull(p)
    if n is not None:
        z = B0.skeleton(p)[J["Head"]][2]
        T = n["T"][(n["V"][n["T"]][:, :, 2] < z - .012).all(1)]
        us = np.unique(T); m = np.zeros(len(n["V"]), int); m[us] = np.arange(len(us))
        L.append(dict(V=n["V"][us], T=m[T], W=n["W"][us], gap=.004))
    return L, c


def skull(p, gap=.010):
    try:
        from crowd2 import heads
        q = heads.head_mesh(p)[0]
        V, Q = np.asarray(q["V"], float), np.asarray(q["Q"], np.int64)
        T = Q[:, :3] if Q.shape[1] == 3 else np.concatenate([Q[:, :3], Q[Q[:, 2] != Q[:, 3]][:, [0, 2, 3]]])
        return dict(V=V, T=T, W=np.asarray(q["W"], float)[:, :len(B0.JN) if hasattr(B0, "JN") else 23], gap=gap)
    except Exception as e:
        print("jackets: no head,", type(e).__name__, e, flush=True)


def centred(o):
    """triangles whose three corners all lie on stitching get a point in the middle, else they are dark all over"""
    T, X, d = o["Q"], o["X"] if "X" in o else o["V"], np.asarray(o["seam"], float)
    a, b, c = (X[T[:, i]] for i in range(3))
    l = [np.linalg.norm(q, axis=1) for q in (b - c, c - a, a - b)]
    r = np.linalg.norm(np.cross(b - a, c - a), axis=1) / (sum(l) + 1e-12)
    f = np.flatnonzero((d[T].max(1) < .0012) & (r > .0010))
    if not len(f):
        return o
    n, t = len(X), T[f]
    new = {k: np.concatenate([v, v[t].mean(1).astype(v.dtype)]) for k, v in o.items() if k != "Q" and isinstance(v, np.ndarray) and len(v) == n}
    new["seam"][n:] = r[f]
    m = np.arange(n, n + len(f))
    return dict(o, **new, Q=np.concatenate([np.delete(T, f, 0)] + [np.stack([t[:, i], t[:, (i + 1) % 3], m], 1) for i in range(3)]))


def posed(fig, L):
    return [dict(X=form.pose(fig.M, u["V"], u["W"]), T=u["T"], W=u["W"], gap=u.get("gap", .004)) for u in L]


def parted(q, f):
    """piece cut into the faces with f and those without"""
    r = []
    for g in (f, ~f):
        T = q["Q"][g]
        if not len(T):
            r.append(None); continue
        us = np.unique(T); m = np.zeros(len(q["X"]), int); m[us] = np.arange(len(us))
        r.append({k: (m[T] if k == "Q" else v[us]) for k, v in q.items()})
    return r


def knitted(p, kind, fig, under, col, show, h=1.0):
    """hoodie or sweater below something else. show = "front" (open jacket over it), "arms" (vest over it), "all" """
    st = dict(KNIT[kind])
    Cc, Sc, Rc, info = coarse(p, st, fig, under, h=.0175, T=(.6, .8, .5))
    _, S, R, info = flatfine(p, st, fig, Sc, Rc, .0132 * h, under)
    names, pan, P2 = S["names"], S["panel"], S["p2"]
    N = sew.normals(R["X"], S["tri"])
    k0 = np.array([k[0] for k in names])[pan]
    if show == "front":
        keep = (k0 == "F") | (k0 == "K") | ((k0 == "B") & (P2[:, 1] > -.05)) | ((k0 == "S") & (P2[:, 1] < -info["Ls"] + .05))
    elif show == "arms":
        keep = (k0 == "S") | (k0 == "K") | (((k0 == "F") | (k0 == "B")) & ((P2[:, 1] < info["by"] + .10) | (P2[:, 1] > info["sc"] - .10) & (np.abs(P2[:, 0]) > info["tip"][0] - .125)))
    else:
        keep = np.ones(len(P2), bool)
    kw = weld(S, keep.astype(float)) > .4
    band = ((k0 == "S") & (P2[:, 1] < -info["Ls"] + info["bind"] * 1.02)) | (((k0 == "F") | (k0 == "B")) & (P2[:, 1] < info["by"] + info["bind"] * 1.02)) | (k0 == "K")
    o = sew.shell(S, R, split=[{"FR", "FL"}, {"SR"}, {"SL"}] + ([{"K"}] if info["H"] else []), keep=kw)
    f = kw[S["weld"][S["tri2"]]].any(1)
    o["seam"] = info["d"][o["src"]]
    # the front has no seam in the middle: the zip line of the cut does not exist here
    cf = weld(S, np.where((k0 == "F") & (P2[:, 0] < .03), 1., 0.), "mean") > .5
    o["seam"] = np.where(cf[o["src"]], .02, o["seam"])
    rib, body_ = parted(o, band[S["tri2"][f]].all(1))
    mat = st["mat"]
    out = [piece(q, col, m_, None, name=n_) for q, m_, n_ in ((body_, mat, kind), (rib, "jackets_rib" if kind == "hoodie" else mat, kind + "rib")) if q is not None]
    Tk = S["tri"][f]
    us = np.unique(Tk); m = np.zeros(S["n"], int); m[us] = np.arange(len(us))
    b = sew.border(R["X"][us], m[Tk], N[us], R["W"][us], th=.0035, width=.016, use=lambda q: True)
    out.append(piece(back(b, fig.M), col, "jackets_rib" if kind == "hoodie" else mat, None, name=kind + "edge"))
    out += stub(S, R, info, fig, p, dict(top=col), mat)[:0]
    if show == "front":
        on = sew.On(S, R)
        L = []
        for s_, q in (("R", 1), ("L", -1)):                                # cords of the hood
            y = np.linspace(info["gy"] - .012, info["gy"] - (.215 if q > 0 else .19), 26)
            x = .026 + .006 * np.sin(np.linspace(0, 5, 26) + q)
            X, Nn, W_, _, _ = on.at("F" + s_, np.stack([x, y], 1))
            L.append(sew.tube(X + Nn * .0042, np.r_[np.full(23, .0024), .0032, .0032, .0030], W_, 6))
        t = sew.join_pieces([dict(q, V=q["X"]) for q in L]); t["seam"] = np.full(len(t["X"]), .02)
        out.append(piece(back(t, fig.M), (.42, .40, .36), "jackets_cord", None, name="cords"))
    return S, R, info, out


def colours(p, i):
    w = WEAR.get(i, ("black", "grey"))
    c = p.get("colour") or w[0]
    c = COLOURS[c] if isinstance(c, str) else tuple(c)
    u = p.get("colour2") or (w[1] if len(w) > 1 else "grey")
    u = COLOURS[u] if isinstance(u, str) else tuple(u)
    return dict(top=tuple(min(float(x), .75) for x in c)), tuple(min(float(x), .75) for x in u)


def net(Sc, Rc):
    free = weld(Sc, np.where(np.array([k[0] for k in Sc["names"]])[Sc["panel"]] == "K", 0., 1.), "min")
    e = np.unique(np.sort(np.concatenate([Sc["tri"][:, [0, 1]], Sc["tri"][:, [1, 2]], Sc["tri"][:, [2, 0]]]), 1), axis=0)
    return dict(V=Rc["V"].astype("f4"), Q=sew.tri4(Sc["tri"]).astype("i4"), W=Rc["W"].astype("f4"), uv=np.zeros((Sc["n"], 2), "f4"), col=np.full((Sc["n"], 4), .1, "f4"), mat="jackets_nylon", tint="top", cloth=True, show=False, stiff=.9, free=free.astype("f4"), name="net")


def jacket(p, i, under=None, h=1.0):
    top = p["top"]
    st = dict(STYLE[top], **OWN.get(i, {}))
    st.update(p.get("cut") or {})
    if p.get("hat") == "hood up" and st.get("hood"):
        st["hood"] = "up"
    if st.get("hood") == "up?":
        st["hood"] = "down"
    fig = sew.Figure(p, jaw(p))
    fig.at(1.0)
    lay, cs = below(p, i)
    lay = list(under or []) + lay
    col, cu = colours(p, i)
    vest, open_ = st.get("sleeves", True) is False, st.get("closed", True) is False
    kind = p.get("under")
    extra, kn = [], None
    if kind == "hoodie" and (vest or open_) or kind == "sweater" and vest:
        kn = knitted(p, kind, fig, lay, cs if kind == "sweater" and cs is not None else cu, "arms" if vest else "front", h)
        extra += kn[3]
        lay = [dict(V=kn[1]["V"], T=kn[0]["tri"], W=kn[1]["W"], gap=.0045)] + lay
        if open_:
            st["collar"] = 0
    Cc, Sc, Rc, info = coarse(p, st, fig, lay, h=st.get("coarse_h", .0165 if st.get("sp") else .0180))
    if st.get("sp"):
        _, S, R, info = shellfine(p, st, fig, Sc, Rc, info, h=st.get("fine_h", .0102) * h)
    else:
        _, S, R, info = flatfine(p, st, fig, Sc, Rc, st.get("fine_h", .0126) * h, lay)
    out = finish(p, st, S, R, info, fig, col)
    me = dict(X=R["X"], T=S["tri"], W=R["W"], gap=.006)
    own = st.get("hood")
    if own or kind == "hoodie" and own is None:
        up = own == "up"
        inner = not own
        ring, Wr = ringed_neck(kn[0], kn[1], kn[2], fig) if inner and open_ else ringed_neck(S, R, info, fig, top=bool(info["H"]))
        un = [me] + ([dict(X=kn[1]["X"], T=kn[0]["tri"], W=kn[1]["W"], gap=.004)] if kn else [])
        if up:
            un = posed(fig, [skull(p, .022)]) + un                          # hair under it
        P, H_ = hood(p, fig, ring, Wr, up, un, cu if inner else col["top"], "jackets_jersey" if inner else st["mat"], None if inner else "top", h=.0125, size=(1.0 if inner else 1.06) * (.88 if p["H"] < 1.3 else 1.0), bend=st.get("hbend", 1.4e-5 if inner else 2.4e-5) if not up else 6e-5, o=st)
        out += P
        if st.get("fur") and not inner:
            out.append(fur(H_, fig, (.30, .24, .17)))
    return [net(Sc, Rc)] + [dict(q, on=0) for q in out + extra]


# ------------------------------------------------------------------ materials (made inside Blender)
def _nylon(name, rough=.53, crinkle=.55, pucker=.75, drops=.32, seam=.42, spec=.42, sheen=.10):
    """thin woven cloth over filling. col from the points, 4th number = distance to the stitching; uv2 = place on the flat cloth"""
    def f():
        from people import stuff
        g = stuff.N(name)
        c = g.attr("col")
        col, al = c.outputs["Color"], c.outputs["Alpha"]
        rest_ = g.attr("rest").outputs["Vector"]
        uv = g.attr("uv2").outputs["Vector"]
        nz = g.n("SeparateXYZ", None, Vector=g.n("NewGeometry").outputs["Normal"]).outputs[2]
        d = g.math("MULTIPLY", al, .04)
        def sc(v, x, y, z=1.0):
            return g.n("VectorMath", dict(operation="MULTIPLY"), i0=v, i1=(x, y, z)).outputs[0]
        # small folds that run away from the stitching and end after a few centimetres
        n1 = g.noise(sc(uv, 150, 22), 1.0, 2, .5)
        n2 = g.noise(sc(uv, 75, 16), 1.0, 2, .5)
        near = g.ramp(d, .021, .001)
        pk = g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", n1, .5), n2), near)
        cr = g.math("ADD", g.noise(sc(rest_, 1, 1, 1.6), 38, 4, .55), g.math("MULTIPLY", g.noise(rest_, 120, 3), .22))
        v = g.n("VectorMath", dict(operation="SCALE"), i0=col, Scale=g.math("ADD", .86, g.math("MULTIPLY", g.noise(rest_, 9, 3), .28))).outputs[0]
        v = g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=g.ramp(d, .0002, .0022, seam, 1.0)).outputs[0]
        soak = g.math("MULTIPLY", g.ramp(nz, .35, .9), g.ramp(g.noise(rest_, 13, 4, .65), .46, .62), clamp=True)
        v = g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=g.math("SUBTRACT", 1.0, g.math("MULTIPLY", soak, .30))).outputs[0]
        r = g.math("SUBTRACT", g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", g.noise(rest_, 55, 3), .5), .16)), g.math("MULTIPLY", soak, .14), clamp=True)
        b1 = g.n("Bump", None, Strength=1, Distance=.0030 * pucker, Height=pk)
        b2 = g.n("Bump", None, Strength=1, Distance=.0022 * crinkle, Height=cr, Normal=b1.outputs[0])
        p = g.n("BsdfPrincipled", None, Base_Color=v, Roughness=r, IOR=1.48, Normal=b2.outputs[0])
        p.inputs["Specular IOR Level"].default_value = spec
        p.inputs["Sheen Weight"].default_value, p.inputs["Sheen Roughness"].default_value = sheen, .4
        if drops:                                                         # rain stands on it in beads, more on the shoulders
            vo = g.n("TexVoronoi", None, Vector=rest_, Scale=165)
            vo.inputs["Randomness"].default_value = 1.0
            size = g.math("ADD", .10, g.math("MULTIPLY", g.n("SeparateColor", None, Color=vo.outputs["Color"]).outputs[0], .26))
            up = g.math("MULTIPLY", g.ramp(nz, -.05, .65), g.ramp(g.noise(rest_, 24, 3), .40, .60))
            dr = g.math("MULTIPLY", g.math("LESS_THAN", vo.outputs[0], size), g.math("GREATER_THAN", up, g.n("SeparateColor", None, Color=vo.outputs["Color"]).outputs[1]))
            h = g.math("SQRT", g.math("MAXIMUM", g.math("SUBTRACT", 1.0, g.math("POWER", g.math("DIVIDE", vo.outputs[0], size), 2.0)), 0.0))
            bc = g.n("Bump", None, Strength=1, Distance=.0011, Height=h)
            p.inputs["Coat Roughness"].default_value = .03
            g.t.links.new(g.math("MULTIPLY", dr, drops), p.inputs["Coat Weight"])
            g.t.links.new(bc.outputs[0], p.inputs["Coat Normal"])
        return g.done(p.outputs[0])
    return f


def _tape():
    from people import stuff
    g = stuff.N("jackets_tape")
    uv = g.n("SeparateXYZ", None, Vector=g.attr("uv2").outputs["Vector"])
    return g.done(g.n("BsdfPrincipled", None, Base_Color=g.n("VectorMath", dict(operation="SCALE"), i0=g.attr("col").outputs["Color"], Scale=g.ramp(g.math("SINE", g.math("MULTIPLY", uv.outputs[1], 5200)), -1, 1, .7, 1.1)).outputs[0], Roughness=.8).outputs[0])


def _zip():
    from people import stuff
    g = stuff.N("jackets_zip")
    uv = g.n("SeparateXYZ", None, Vector=g.attr("uv2").outputs["Vector"])
    side = g.math("GREATER_THAN", uv.outputs[0], 0.0)
    w = g.math("SINE", g.math("ADD", g.math("MULTIPLY", uv.outputs[1], 2 * math.pi / .0030), g.math("MULTIPLY", side, math.pi)))
    k = g.ramp(w, -.5, .3)
    c = g.n("VectorMath", dict(operation="SCALE"), i0=g.attr("col").outputs["Color"], Scale=g.ramp(w, -.5, .3, .10, 1.0)).outputs[0]
    b = g.n("Bump", None, Strength=1, Distance=.0012, Height=k)
    return g.done(g.n("BsdfPrincipled", None, Base_Color=c, Metallic=k, Roughness=.30, Normal=b.outputs[0]).outputs[0])


def _metal():
    from people import stuff
    g = stuff.N("jackets_metal")
    return g.done(g.n("BsdfPrincipled", None, Base_Color=g.attr("col").outputs["Color"], Metallic=1.0, Roughness=.28).outputs[0])


def _from(name, *a, **k):
    """the way clothes.py makes cloth, with other numbers"""
    def f():
        from crowd2 import clothes
        g, p, *_ = clothes._base(name, *a, **k)
        return g.done(p.outputs[0])
    return f


def _rib():
    from crowd2 import clothes
    g, p, d, rest_, v, b = clothes._base("jackets_rib", .95, .18, .16, (500, .0005), .3, seam=(.0016, .0010, .6), drops=0)
    uv = g.n("SeparateXYZ", None, Vector=g.attr("uv2").outputs["Vector"])
    w = g.math("SINE", g.math("MULTIPLY", uv.outputs[0], 2 * math.pi / .0052))
    bu = g.n("Bump", None, Strength=1, Distance=.0022, Height=w, Normal=b.outputs[0])
    g.t.links.new(bu.outputs[0], p.inputs["Normal"])
    g.t.links.new(g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=g.ramp(w, -1., .3, .55, 1.05)).outputs[0], p.inputs["Base Color"])
    return g.done(p.outputs[0])


def _fur():
    from people import stuff
    g = stuff.N("jackets_fur")
    p = g.n("BsdfPrincipled", None, Base_Color=g.attr("col").outputs["Color"], Roughness=.65)
    p.inputs["Sheen Weight"].default_value, p.inputs["Specular IOR Level"].default_value = .25, .3
    return g.done(p.outputs[0])


def _knob():
    from people import stuff
    g = stuff.N("jackets_knob")
    return g.done(g.n("BsdfPrincipled", None, Base_Color=g.attr("col").outputs["Color"], Roughness=.35).outputs[0])


MATS = {"jackets_nylon": _nylon("jackets_nylon"), "jackets_matte": _nylon("jackets_matte", rough=.74, crinkle=.45, pucker=.8, drops=.2, spec=.30, sheen=.16),
        "jackets_leather": _nylon("jackets_leather", rough=.43, crinkle=.30, pucker=.25, drops=.8, spec=.5, sheen=.0, seam=.35), "jackets_rubber": _nylon("jackets_rubber", rough=.24, crinkle=.22, pucker=.2, drops=1., spec=.5, sheen=.0, seam=.6),
        "jackets_jersey": _from("jackets_jersey", .94, .20, .20, (560, .0006), .5, seam=(.0016, .0013, .6), drops=.3), "jackets_cotton": _from("jackets_cotton", .82, .08, .15, (780, .0003), .5, seam=(.0014, .0012, .5)),
        "jackets_rib": _rib, "jackets_fur": _fur, "jackets_knob": _knob, "jackets_cord": _from("jackets_cord", .9, .1, .1, (900, .0004), .2, drops=0), "jackets_tape": _tape, "jackets_zip": _zip, "jackets_metal": _metal}


def key(p, i):
    """changes when the cut, the stance or this file's version changes"""
    M = form.recorded(p)
    t = json.dumps([VER, p.get("top"), p.get("under"), p.get("hat") == "hood up", p.get("cut"), STYLE.get(p.get("top")), OWN.get(i), KNIT.get(p.get("under"))], sort_keys=True, default=str)
    return hashlib.md5(t.encode() + (b"" if M is None else np.asarray(M, "f4").round(4).tobytes())).hexdigest()[:8]


def make(p, under=(), new=False, h=1.0):
    """-> pieces. colours: p["colour"] (name in COLOURS or three numbers), p["colour2"] for the hoodie"""
    i = name(p)
    top = p.get("top")
    if top not in STYLE:
        raise AttributeError(f"jackets: '{top}' is not sewn here")
    from crowd2 import clothes
    f = f"jk_{i}_{key(p, i)}"
    if new or not os.path.exists(f"{DIR}/{f}.npz"):
        t0 = time.time()
        L = jacket(dict(p, colour=None, colour2=None), i, list(under), h)          # always in the colours of WEAR, dyed below
        clothes.save(f, L)
        print(f"jackets {i} {top}: {len(L)} pieces, points net {len(L[0]['V'])}, shown {sum(len(q['V']) for q in L[1:])} ({', '.join(q['name'] + ' ' + str(len(q['V'])) for q in L[1:])}), {time.time() - t0:.0f} s", flush=True)
    L = clothes.load(f)
    plain, mine = colours(dict(p, colour=None, colour2=None), i), colours(p, i)   # sewn once, worn in many colours
    for q in L:
        n = str(q.get("name"))
        k = 0 if q.get("tint") == "top" and n != "net" else 1 if n.startswith("hood") else None
        if k is not None:
            c, ref = (np.array(x["top"] if k == 0 else x, float) for x in (mine[k], plain[k]))
            q["col"][:, :3] *= (c / ref).astype("f4")
        q["col"][:, :3] = np.clip(q["col"][:, :3], 0, .75)                  # no cloth gives back more light than that
    return L


def hoodie(p, under=()):
    """a hoodie worn on its own"""
    i = name(p)
    fig = sew.Figure(p, jaw(p)); fig.at(1.0)
    lay, _ = below(p, i)
    c = colours(p, i)[1]
    S, R, info, out = knitted(p, "hoodie", fig, list(under) + lay, c, "all")
    ring, Wr = ringed_neck(S, R, info, fig)
    P, _ = hood(p, fig, ring, Wr, p.get("hat") == "hood up", (posed(fig, [skull(p, .022)]) if p.get("hat") == "hood up" else []) + [dict(X=R["X"], T=S["tri"], W=R["W"], gap=.005)], c, "jackets_jersey", None, h=.0125, bend=2.4e-5 if p.get("hat") == "hood up" else 1.4e-5)
    return out + P


def whole(p, i, L):
    """head, hands, trousers of the others round my jacket, for the photo stand (jackshow.py) -> clothes/<id>-jk.npz"""
    from crowd2 import clothes
    from people import body
    out = [q for q in clothes.dress(p, only=True) if q.get("tint") == "bottom" or q["mat"] == "clothes_knit"]
    def take(f):
        try:
            r = f()
            for q in ([r] if isinstance(r, dict) else r or []):
                q = {k: v for k, v in q.items() if k in ("V", "Q", "W", "col", "uv", "mat", "tint")}
                q["Q"] = sew.tri4(q["Q"])
                if q.get("W") is None:
                    q["W"] = body.weights(form.body(p), np.asarray(q["V"], float))
                out.append(q)
        except Exception as e:
            print("   not there:", type(e).__name__, e, flush=True)
    from crowd2 import hair2, hands, heads
    take(lambda: heads.head_mesh(p))
    take(lambda: hair2.mass(p, p.get("hat")))
    for s_, k in zip((-1, 1), p["hands"]):
        if k != "pocket":
            take(lambda: hands.hand_mesh(p, s_, k, p.get("glove")))
    import importlib
    for m, f in (("shoes", "pair"), ("hats", "piece")):
        if os.path.exists(f"/root/worlds/src/crowd2/{m}.py"):
            take(lambda: getattr(importlib.import_module("crowd2." + m), f)(p))
    clothes.save(f"{i}-jk", out + [{k: v for k, v in q.items() if k != "on"} for q in L if q.get("show", True)])


if __name__ == "__main__":
    from crowd2 import cast2, clothes, peek
    a = [x for x in sys.argv[1:] if "=" not in x and x != "new"]
    o = dict(x.split("=") for x in sys.argv[1:] if "=" in x)
    for i in a:
        if i not in cast2.CAST:
            continue
        p = cast2.CAST[i]
        if "want" in a:
            p = dict(p, **p.get("want", {}))
        if o.get("cut"):                                                    # cut=drop:.02,scye:.27  for trying
            p = dict(p, cut={k: float(v) for k, v in (x.split(":") for x in o["cut"].split(","))})
        L = make(p, new=True, h=float(o.get("h", 1)))
        M = form.stand(p)
        whole(p, i, L)
        V, Q, W = form.mesh(p, .016)
        base = (form.pose(M, V, W), Q, (.45, .4, .36))
        z = p["H"] / 1.68
        T = {"jackets_tape": (.12, .12, .12), **{m: (.42, .40, .38) for m in ("jackets_nylon", "jackets_matte", "jackets_cotton", "jackets_leather", "jackets_rubber", "clothes_denim")}, **{m: (.25, .33, .45) for m in ("jackets_jersey", "jackets_rib", "clothes_knit")}, "jackets_fur": (.35, .27, .18)}
        def tone(q):
            c = np.array(T.get(q["mat"], (.8, .75, .6)))[None] * np.ones((len(q["V"]), 1))
            return c * np.clip(.35 + q["col"][:, 3:] * 40 / 5, .35, 1) if q["mat"] in T and "seams" in a else c
        D = [base] + [(form.pose(M, q["V"].astype(float), q["W"].astype(float)), q["Q"], tone(q)) for q in L if q.get("show", True)]
        lo_ = 1.44 * z - STYLE[p["top"]].get("length", .7) * p["H"] / 1.81 - .10
        ne = [(form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float)), q["Q"], (.5, .33, .25)) for q in clothes.load(f"{i}-jk") if q["mat"] in ("heads_skin",)]
        peek.show("jk_" + i + o.get("tag", ""), D + ne, yaws=(180, 90, 35, 0), px=float(o.get("px", 620)), box=(-.38 * z, .38 * z, lo_, 1.72 * z))
        if "neck" in a:
            nz = 1.44 * z
            peek.show("jc_" + i, D + [(form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float)), q["Q"], (.5, .33, .25)) for q in clothes.load(f"{i}-jk") if q["mat"] in ("heads_skin",)], yaws=(180, 110, 0), px=2200, box=(-.2 * z, .2 * z, nz - .17, nz + .16))
        if "net" in a:
            q = L[0]
            peek.show("jn_" + i, [base, (form.pose(M, q["V"].astype(float), q["W"].astype(float)), q["Q"], (.42, .40, .38))], yaws=(180, 90, 35, 0), px=900, box=(-.34 * z, .34 * z, .72 * z, 1.56 * z))
