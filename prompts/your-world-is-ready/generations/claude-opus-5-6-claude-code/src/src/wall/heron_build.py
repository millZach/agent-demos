"""./W -p -m 3 -t 4 src/wall/heron_build.py : the grey heron, facing -x, on one leg, neck in an S, bill tip at TIP. -> cache/wall/heron.npz"""
import numpy as np

from wall import sdf
from wall.plume import along, feathers, strands
from wall.prims import Shape, sample, spline, thin, unit

Y0 = 1.10
TIP = np.array([-.82, Y0, -.365])
S = 1.10                                                          # everything grows round the tip of the bill
rng = np.random.default_rng(4)
p3 = lambda L: np.array([(x, Y0, z) for x, z in L])

HEAD = np.array([-.690, Y0, -.205])
B = unit(TIP - HEAD)                                              # bill
UPH = np.array([B[2], 0, -B[0]])                                  # top of the head
if UPH[0] > 0:
    UPH = -UPH
neck = p3([(-.17, -.02), (-.275, -.030), (-.345, .035), (-.375, .135), (-.435, .215), (-.530, .215), (-.600, .130), (-.640, .010), (-.668, -.110), (-.684, -.185)])
nrad = np.array([.098, .070, .052, .043, .039, .036, .033, .030, .0275, .026])
body = p3([(-.21, -.045), (-.10, .005), (.05, .020), (.20, -.020), (.32, -.075), (.40, -.110)])
brad = np.array([.100, .140, .150, .122, .075, .035])

sh = Shape()
sh.line(body, brad, flat=(.86, 1.0), name="body")
sh.line(neck, nrad, k=.07, flat=(.92, 1.05), name="neck")
sh.ball(HEAD + B * .008, (.052, .0295, .032), np.stack([B, (0, 1, 0), np.cross(B, (0, 1, 0))], 1), k=.03, name="head")
sh.line([HEAD + B * .03, HEAD + B * .062], [.022, .0125], k=.02, name="lores")
for s in (-1, 1):
    a = np.radians(13)
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    sh.ball((.085, Y0 + s * .100, .015), (.285, .050, .128), R, k=.035, name="wing")
    sh.line([(-.01, Y0 + s * .045, -.09), (.055, Y0 + s * .045, -.20), (.085, Y0 + s * .04, -.27)], [.070, .042, .020], k=.05, name="thigh")
V, F = sh.mesh(.0065)
N = sdf.normals(V, F)
D = sh.dist(V)
names = np.array(sh.names)
print("skin", V.shape, F.shape)


def group(P):
    d = sh.dist(P)
    q = {n: d[:, names == n].min(1) for n in set(names)}
    return q


line = np.vstack([p3([(TIP[0], TIP[2])]), neck[::-1], body[1:]])
line = spline(line, 90)


def flow(P, n):
    s, t, v = along(P, line)
    t = t - n * (t * n).sum(1, keepdims=True)
    return s, unit(t), v


GREY, PALE, SLATE, BLACK, WHITE = map(np.array, ((.235, .260, .295), (.40, .42, .45), (.040, .046, .056), (.012, .013, .016), (.62, .61, .58)))
mixc = lambda a, b, f: np.asarray(a) * (1 - np.asarray(f)[:, None]) + np.asarray(b) * np.asarray(f)[:, None]

# ---- body feathers
VV, FF, UU, CC, n0 = [], [], [], [], 0


def put(r):
    global n0
    v, f, u, c = r
    VV.append(v); FF.append(f + n0); UU.append(u); CC.append(c)
    n0 += len(v)


P, Nn, _, _ = sample(V, F, 60000, rng)
g = group(P)
s, t, v = flow(P, Nn)
isb = (np.minimum(np.minimum(g["body"], g["wing"]), g["thigh"]) < np.minimum(g["neck"], g["head"]) - .004) | (P[:, 0] > -.10)
P, Nn, t = P[isb], Nn[isb], t[isb]
g = group(P)
wing = sdf.ss(.012, -.004, g["wing"] - .0)
thigh = sdf.ss(.02, .0, g["thigh"] - np.minimum(g["body"], g["wing"]))
rad = np.where(wing > .5, .0165, .0145)
keep = thin(P, rad)
P, Nn, t, wing, thigh = P[keep], Nn[keep], t[keep], wing[keep], thigh[keep]
low = sdf.ss(-.04, -.12, P[:, 2] + .10 * (P[:, 0] - 0))
c = mixc(GREY[None], (.36, .37, .385), low * (1 - wing) * .85)
c = mixc(c, WHITE[None], thigh * .55)
patch = np.exp(-(((P[:, 0] + .165) / .055) ** 2 + ((P[:, 2] + .005) / .050) ** 2) ** 2)
c = mixc(c, BLACK[None], np.clip(patch * 1.4, 0, 1))
c = c * rng.uniform(.82, 1.14, (len(P), 1))
dn = np.array([0, 0, -1.0])
t = unit(t + dn * (.18 + .55 * thigh[:, None]) + rng.normal(0, .07, P.shape))
t = unit(t - Nn * (t * Nn).sum(1, keepdims=True))
L = np.where(wing > .5, rng.uniform(.062, .080, len(P)), rng.uniform(.050, .066, len(P)))
put(feathers(P + Nn * .002, unit(t + Nn * .10), Nn, L, L * .52, c, mixc(c, PALE[None], np.full(len(P), .35)), bend=-.10, rng=rng))
print("contour feathers", len(P))
# ---- flight feathers: primaries below, secondaries over them, tail
for sd in (-1, 1):
    m = 11
    u = np.linspace(0, 1, m)
    r = np.stack([.02 + .17 * u, Y0 + sd * (.128 - .020 * u), -.075 + .045 * u], 1)
    tip = np.stack([.33 + .125 * u, Y0 + sd * (.040 - .02 * u), -.185 + .070 * u], 1)
    nn = np.tile([.1, sd * 1.0, .35], (m, 1)) + rng.normal(0, .05, (m, 3))
    d = tip - r
    put(feathers(r + np.stack([0 * u, sd * .004 * (1 - u), 0 * u], 1), d, nn, np.linalg.norm(d, axis=1), .036, np.tile(SLATE, (m, 1)), np.tile(SLATE * .7, (m, 1)), k=12, bend=-.03, blunt=.72))
    m = 12
    u = np.linspace(0, 1, m)
    r = np.stack([.03 + .16 * u, Y0 + sd * (.140 - .035 * u), -.015 + .075 * u], 1)
    tip = np.stack([.30 + .11 * u, Y0 + sd * (.080 - .055 * u), -.115 + .075 * u], 1)
    nn = np.tile([.1, sd * .8, .6], (m, 1)) + rng.normal(0, .06, (m, 3))
    d = tip - r
    put(feathers(r, d, nn, np.linalg.norm(d, axis=1), .044, np.tile(GREY * .72, (m, 1)), np.tile(SLATE * 1.5, (m, 1)), k=12, bend=-.03, blunt=.70))
m = 9
u = np.linspace(-1, 1, m)
r = np.stack([.33 + 0 * u, Y0 + u * .028, -.082 - .012 * u ** 2], 1)
d = np.stack([1 + 0 * u, u * .22, -.42 + 0 * u], 1)
put(feathers(r, d, np.tile([.3, 0, 1.0], (m, 1)) + np.stack([0 * u, u * .4, 0 * u], 1), .185, .040, np.tile(GREY * .8, (m, 1)), np.tile(GREY * .55, (m, 1)), k=10, blunt=.75))
fV, fF, fU, fC = np.concatenate(VV), np.concatenate(FF), np.concatenate(UU), np.concatenate(CC)

# ---- hair-like feathers of neck and head, breast plumes, shoulder plumes, crest
H, HR, HC = [], [], []
P, Nn, _, _ = sample(V, F, 150000, rng, sdf.ss(.05, -.02, D[:, names == "neck"].min(1) - .0) + sdf.ss(.02, -.005, D[:, names == "head"].min(1)) + 1e-4)
g = group(P)
s, t, v = flow(P, Nn)
bill = (P - HEAD) @ B
nk = (np.minimum(g["neck"], g["head"]) < np.minimum(g["body"], g["wing"]) + .035) & (bill < .040)
P, Nn, t, bill = P[nk], Nn[nk], t[nk], bill[nk]
g = group(P)
# belly side of the neck: seen from the line, turned by 90 degrees in the plane of the bird
s, tt, v = along(P, line)
ven = np.stack([tt[:, 2], 0 * s, -tt[:, 0]], 1)                    # line runs head -> body
ven = np.where((np.array([[0, 0, -1.0]]) * ven).sum(1, keepdims=True) * np.where(s > .62, 1, 0)[:, None] < 0, -ven, ven)
q = (unit(v) * ven).sum(1)                                        # 1 = throat side, -1 = nape
side = unit(v)[:, 1]
hd = sdf.ss(.012, .0, g["head"] - g["neck"])
lat = (P - HEAD) @ UPH
c = mixc((.40, .385, .375), (.60, .585, .555), sdf.ss(-.1, .75, q))
dash = np.sin(s * 170 + 5 * sdf.fbm(P, 30, 3, 2)) + .5 * sdf.fbm(P, 70, 5, 2)
row = np.exp(-((np.abs(side) - .34) / .20) ** 2) * sdf.ss(.35, .7, q)
c = mixc(c, BLACK[None], np.clip(row * sdf.ss(.1, .5, dash) * 1.2, 0, 1) * (1 - hd))
c = mixc(c, (.66, .65, .62), hd)
eyeb = np.exp(-((lat - .0135) / .0065) ** 4) * sdf.ss(.018, -.004, bill) * hd
c = mixc(c, BLACK[None], np.clip(eyeb * 1.5, 0, 1))
c = c * rng.uniform(.80, 1.12, (len(P), 1))
L = np.where(hd > .5, .011, .030 + .014 * s) * rng.uniform(.7, 1.2, len(P))
H.append(strands(P, t, Nn, L, rng, 5, .30, .1, .16)); HR.append(np.where(hd > .5, .0006, .0009)); HC.append(c)


def plumes(n, r0, r1, d, L, rad, col, droop, spread=.12, k=9, wave=.02):
    f = rng.random(n)[:, None]
    r = np.asarray(r0) * (1 - f) + np.asarray(r1) * f + rng.normal(0, .010, (n, 3))
    dd = unit(np.asarray(d, float) + rng.normal(0, spread, (n, 3)))
    u = np.linspace(0, 1, k)
    LL = rng.uniform(*L, n)
    Q = r[:, None] + dd[:, None] * (u[None, :, None] * LL[:, None, None])
    Q[..., 2] -= droop * LL[:, None] * u[None] ** 2
    Q += np.cumsum(rng.normal(0, wave, (n, k, 3)), 1) * LL[:, None, None] * u[None, :, None]
    # five hairs per plume, close together
    Q = (Q[:, None] + rng.normal(0, .0016, (n, 5, 1, 3)) * np.array([1, 1, 1])).reshape(-1, k, 3)
    cc = np.repeat(np.asarray(col)[None] * rng.uniform(.75, 1.15, (n, 1)), 5, 0)
    return Q, np.full(len(Q), rad), cc


PL = []
PL.append(plumes(90, (-.30, Y0 - .03, -.075), (-.20, Y0 + .03, -.115), (.42, 0, -1), (.10, .21), .0009, (.62, .61, .58), .1))      # breast
for sd in (-1, 1):
    PL.append(plumes(46, (-.03, Y0 + sd * .105, .085), (.10, Y0 + sd * .09, .095), (1.0, sd * .05, -.30), (.14, .27), .0008, (.34, .37, .41), .10, .14, 9, .05))   # shoulder
nape = HEAD - B * .036 + UPH * .012
PL.append(plumes(9, nape, nape + UPH * .003, (.80, 0, .10), (.12, .20), .0011, (.012, .013, .016), .75, .05))
fV2 = S
hP, hR, hC = np.concatenate(H), np.concatenate(HR), np.concatenate(HC)
pP, pR, pC = (np.concatenate([a[i] for a in PL]) for i in range(3))
print("strands", hP.shape, "plumes", pP.shape)

# ---- bill: two halves, legs, eye
k = 26
u = np.linspace(0, 1, k)
LB = np.linalg.norm(TIP - HEAD) - .030
b0 = HEAD + B * .030
half = lambda up: None
bV, bF, bC, b_ = [], [], [], 0
side = np.array([0, 1.0, 0])
BU = np.cross(side, B)
BU = BU if (BU @ UPH) > 0 else -BU
for up in (1, -1):
    w = .0145 * (1 - u) ** .85 + .0016
    h = (.0165 if up > 0 else .0125) * (1 - u) ** .9 + .0014
    a = np.linspace(0, np.pi, 12)
    ring = np.stack([np.cos(a), np.sin(a) ** .8], 1)
    P_ = b0 + B * (u[:, None, None] * LB) + side * (ring[None, :, 0, None] * w[:, None, None]) + BU * (up * (ring[None, :, 1, None] * h[:, None, None] + .0006 + .004 * u[:, None, None] * (1 - u[:, None, None])))
    P_ = P_ + BU * (.002 - .004 * (u ** 2))[:, None, None]
    m = ring.shape[0]
    f = sdf.grid_faces(k, m)
    bF.append((f if up < 0 else f[:, ::-1]) + b_)
    bV.append(P_.reshape(-1, 3))
    cu = mixc((.42, .27, .07), (.17, .13, .075), sdf.ss(.35, 1.0, np.repeat(u, m)))
    cu = mixc(cu, (.05, .043, .032), sdf.ss(.55, .95, np.tile(np.sin(a), k)) * (.75 if up > 0 else .2))
    bC.append(cu)
    b_ += k * m
E = [HEAD + B * .020 + UPH * .0065 + side * (sd * .0268) for sd in (-1, 1)]
leg = spline(np.array([(.075, Y0 - .040, -.245), (.098, Y0 - .040, -.375), (.105, Y0 - .040, -.400), (.085, Y0 - .040, -.52), (.055, Y0 - .040, -.75), (.03, Y0 - .040, -1.02)]), 60)
sz = np.linspace(0, 1, 60)
lr = .0105 + .0065 * np.exp(-((sz - .195) / .040) ** 2) - .001 * sz
leg2 = spline(np.array([(.080, Y0 + .040, -.250), (.120, Y0 + .040, -.270), (.095, Y0 + .038, -.262), (-.02, Y0 + .034, -.235), (-.09, Y0 + .032, -.228)]), 60)
lr2 = .0085 + .0045 * np.exp(-((sz - .20) / .05) ** 2)
T = [sdf.tube(leg, lr, 14, (0, 1, 0)), sdf.tube(leg2, lr2, 12, (0, 1, 0))]
for a in (-.5, 0, .5, 2.8):
    q = np.array([-.09, Y0 + .032, -.228])
    e = np.array([-np.cos(a), np.sin(a), 0])
    T.append(sdf.tube(spline(np.array([q, q + e * .035 + (0, 0, -.012), q + e * .055 + (0, 0, -.045), q + e * .048 + (0, 0, -.075)]), 14), np.linspace(.0062, .0030, 14), 9, (0, 1, 0)))
lV, lF, _ = sdf.join(T)

G = lambda P: TIP + (P - TIP) * S
q = np.minimum(D[:, names == "neck"].min(1), D[:, names == "head"].min(1)) < D[:, names == "body"].min(1)
skc = np.where(q[:, None], (.30, .29, .28), (.13, .14, .155))
bl_ = (V - HEAD) @ B
skc = np.where((bl_ > .024)[:, None] & q[:, None], (.36, .30, .08), skc)
sdf.save("heron", V=G(V), F=F, C=skc, fV=G(fV), fF=fF, fU=fU, fC=fC, hP=G(hP), hR=hR * S, hC=hC, pP=G(pP), pR=pR * S, pC=pC, bV=G(np.concatenate(bV)), bF=np.concatenate(bF), bC=np.concatenate(bC),
         eye=np.array([G(e) for e in E]), eye_r=.0085 * S, eye_f=B, lV=G(lV), lF=lF, foot=G(leg[-1]))
