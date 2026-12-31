"""./W -p -m 2 -t 3 src/wall/hare_build.py : an old hare that sits upright, facing +x, paws together. -> cache/wall/hare.npz"""
import numpy as np

from wall import sdf
from wall.bl import rot
from wall.plume import along, strands
from wall.prims import Shape, sample, spline, unit

rng = np.random.default_rng(21)
Y = 1.28
SEAT = -.80
p3 = lambda L, y=0: np.array([(x, Y + y, z) for x, z in L])
HEAD = np.array([-.262, Y, .150])
f = unit(np.array([.955, 0, -.295]))
Rh = np.stack([f, (0, 1, 0), np.cross(f, (0, 1, 0))], 1)

s = Shape()
s.line(p3([(-.555, -.625), (-.560, -.46), (-.525, -.27), (-.455, -.09), (-.395, .015)]), [.175, .185, .160, .125, .092], flat=(.92, 1), up=(1, 0, 0), name="trunk")
s.line(p3([(-.42, -.02), (-.355, .075), (-.315, .125)]), [.100, .082, .070], k=.06, name="neck")
s.ball(HEAD, (.112, .068, .078), Rh, k=.04, name="head")
s.line([HEAD + Rh @ [.06, 0, -.008], HEAD + Rh @ [.125, 0, -.018]], [.056, .036], k=.04, flat=(.88, 1), name="muzzle")
for q in (-1, 1):
    s.ball(HEAD + Rh @ [.045, q * .034, -.028], (.050, .034, .038), Rh, k=.025, name="cheek")
    s.ball(HEAD + Rh @ [.034, q * .060, .024], (.026, .012, .021), Rh, k=.02, name="brow")
    s.ball(HEAD + Rh @ [.034, q * .068, .022], (.019, .013, .016), Rh, k=.008, name="socket", sign=-1)
    s.line(p3([(-.405, -.045), (-.375, -.22), (-.345, -.31)], q * .088), [.062, .046, .036], k=.05, name="arm")
    s.line(np.array([(-.345, Y + q * .088, -.31), (-.245, Y + q * .055, -.300), (-.185, Y + q * .030, -.330)]), [.036, .026, .024], k=.02, name="wrist")
    s.line(np.array([(-.185, Y + q * .030, -.330), (-.160, Y + q * .027, -.375)]), [.025, .021], k=.015, name="paw")
    s.ball((-.435, Y + q * .125, -.615), (.185, .080, .155), rot((0, 1, 0), 20), k=.06, name="thigh")
    s.line(np.array([(-.52, Y + q * .135, SEAT + .045), (-.32, Y + q * .135, SEAT + .036), (-.150, Y + q * .128, SEAT + .030)]), [.046, .038, .032], k=.04, flat=(1.1, .85), name="foot")
s.ball((-.735, Y, -.70), (.055, .045, .070), k=.04, name="tail")
s.noise(.006, 9, 4, 3)
V, F = s.mesh(.0062)
N = sdf.normals(V, F)
nm = np.array(s.names)

# ears: leaves with an edge that is rolled in, thick at the root
EV, EF, EU, EN, b = [], [], [], [], 0
frames = []
for q in (-1, 1):
    root = HEAD + Rh @ [-.045, q * .026, .060]
    top = root + np.array([-.105 - .05 * (q > 0), q * (.050 + .03 * (q > 0)), .345 - .03 * (q > 0)])
    m1 = (root + top) / 2 + np.array([-.030, q * .012, .02])
    L = spline(np.array([root, m1, top]), 40)
    T = unit(np.gradient(L, axis=0))
    out = np.array([.45, q * .9, .0])                               # the hollow looks forwards and outwards
    A = unit(np.cross(T, np.tile(out, (40, 1))))
    B = np.cross(A, T)
    u = np.linspace(0, 1, 40)
    w = .050 * np.sin(np.pi * np.clip(u * .80 + .17, 0, 1)) ** .8 * np.clip((1 - u) / .12, 0, 1) ** .55 + .003
    a = np.linspace(-1, 1, 19)
    cup = np.interp(u, [0, .25, 1], [2.5, 1.35, .75])
    for side in (1, -1):
        th = .0040 * (1 - np.abs(a) ** 3)[None, :] * (1 - .6 * u[:, None]) + .0004
        ang = a[None] * cup[:, None]
        P = L[:, None] + A[:, None] * (np.sin(ang) / np.maximum(cup[:, None], .2) * w[:, None] * 1.25)[..., None] + B[:, None] * ((1 - np.cos(ang)) * w[:, None] * .75 / np.maximum(cup[:, None], .2) + side * th)[..., None]
        if q > 0:                                                    # an old tear in the edge
            P = P - A[:, None] * (.018 * np.exp(-((u[:, None] - .70) / .035) ** 2) * np.clip(a[None] - .3, 0, 1) * 1.4)[..., None]
        g = sdf.grid_faces(40, 19)
        n0 = sdf.normals(P.reshape(-1, 3), g)
        if (n0.reshape(40, 19, 3)[20, 9] @ (B[20] * side)) < 0:
            g, n0 = g[:, ::-1], -n0
        EV.append(P.reshape(-1, 3)); EF.append(g + b); EN.append(n0)
        EU.append(np.stack([np.repeat(u, 19), np.tile(np.abs(a), 40), np.full(760, side)], 1))
        frames.append(np.repeat(T, 19, 0))
        b += 760
EV, EF, EU, EN, ET = np.vstack(EV), np.vstack(EF), np.vstack(EU), np.vstack(EN), np.vstack(frames)

# fur
line = spline(np.vstack([[HEAD + Rh @ [.16, 0, -.015]], [HEAD + Rh @ [.02, 0, .03]], p3([(-.40, .03), (-.47, -.12), (-.56, -.33), (-.60, -.55), (-.66, -.70)])]), 80)
P, Nn, _, _ = sample(V, F, 170000, rng)
D = s.dist(P)
near = lambda *k: np.min([D[:, nm == n].min(1) for n in k], 0)
sst, t, v = along(P, line)
hd = sdf.ss(.02, -.005, near("head", "muzzle", "cheek", "brow") - .0)
ft = sdf.ss(.012, -.003, near("foot"))
pw = sdf.ss(.012, -.003, near("paw", "wrist"))
ar = sdf.ss(.02, -.003, near("arm"))
down = np.array([0, 0, -1.0])
t = unit(t + down * .35 * (1 - hd)[:, None])
t = np.where((ft > .5)[:, None], [1.0, 0, -.1], t)
t = np.where((np.maximum(pw, ar) > .5)[:, None], unit(np.array([.35, 0, -1.0])), t)
t = unit(t - Nn * (t * Nn).sum(1, keepdims=True))
xl = (P - HEAD) @ Rh
eye = np.minimum(np.linalg.norm(xl - [.034, .066, .022], axis=1), np.linalg.norm(xl - [.034, -.066, .022], axis=1))
keep = (eye > .0185) & ~((xl[:, 0] > .150) & (np.abs(xl[:, 1]) < .016))
belly = sdf.ss(.15, .75, (unit(v) * unit(np.array([.9, 0, -.15]))).sum(1)) * (1 - hd)
mixc = lambda a, b, f: np.asarray(a) * (1 - np.asarray(f)[:, None]) + np.asarray(b) * np.asarray(f)[:, None]
n = len(P)
big = sdf.fbm(P, 9, 3, 4)
tan, dark, rust, white, grey = map(np.array, ((.265, .165, .085), (.050, .034, .022), (.27, .130, .055), (.60, .56, .50), (.36, .33, .29)))
c = mixc(tan[None], dark[None], np.clip(rng.random(n) * 1.1 - .45 + .35 * big, 0, 1))
c = mixc(c, rust[None], np.clip(near("neck") * -12 + .4, 0, .8) * .8)
c = mixc(c, white[None], np.clip(belly * 1.1, 0, .95))
c = mixc(c, tan[None] * 1.15, np.maximum(ft, pw) * .8)
c = mixc(c, grey[None], sdf.ss(.05, .13, xl[:, 0]) * hd * .85)          # an old muzzle
c = mixc(c, white[None] * .8, np.exp(-((eye - .026) / .007) ** 2) * .75)
c = mixc(c, white[None], sdf.ss(.02, -.01, near("tail")))
c = c * rng.uniform(.72, 1.18, (n, 1))
L = (.034 + .010 * big) * (1 - hd) + .0115 * hd
L = np.where(np.maximum(ft, pw) > .5, .016, L) * rng.uniform(.6, 1.25, n)
H = strands(P, t, Nn, L, rng, 5, np.where(hd > .5, .30, .42), .12, .17)
P1, C1, R1 = H[keep], c[keep], np.where(hd > .5, .00055, .0009)[keep]
# hair on the ears
EF3 = np.vstack([EF[:, :3], EF[:, [0, 2, 3]]])
Pe, Ne, tr, bc = sample(EV, EF3, 26000, rng)
ue = (EU[EF3][tr] * bc[..., None]).sum(1)
te = (ET[EF3][tr] * bc[..., None]).sum(1)
ce = mixc(tan[None] * .9, dark[None] * .5, sdf.ss(.80, .90, ue[:, 0]))
ce = np.where((ue[:, 2] < 0)[:, None], ce, mixc((.33, .25, .19), dark[None] * .5, sdf.ss(.80, .90, ue[:, 0])))
ce = ce * rng.uniform(.7, 1.15, (len(ce), 1))
Le = np.where(ue[:, 2] > 0, .006, .009) * rng.uniform(.6, 1.2, len(ce))
P2 = strands(Pe, te, Ne, Le, rng, 5, .35, 0, .2)
P1, C1, R1 = np.concatenate([P1, P2]), np.concatenate([C1, ce]), np.concatenate([R1, np.full(len(P2), .0005)])
# whiskers
W = []
for q in (-1, 1):
    for i in range(16):
        a = HEAD + Rh @ [.105 + rng.uniform(0, .03), q * .034, -.018 + rng.uniform(-.012, .012)]
        d = unit(Rh @ np.array([rng.uniform(-.1, .7), q * 1.0, rng.uniform(-.6, .35)]))
        u = np.linspace(0, 1, 9)[:, None]
        W.append(a + d * u * rng.uniform(.07, .15) + np.array([0, 0, -.045]) * u ** 2)
sk = mixc((.10, .065, .045), (.30, .22, .18), np.zeros(len(V)))
xv = (V - HEAD) @ Rh
sk = np.where(((xv[:, 0] > .148) & (np.abs(xv[:, 1]) < .02))[:, None], (.075, .035, .030), sk)
sdf.save("hare", V=V, F=F, C=sk, EV=EV, EF=EF, EU=EU, hP=P1, hR=R1, hC=C1, W=np.array(W), eyes=np.array([HEAD + Rh @ [.034, q * .0585, .022] for q in (-1, 1)]), f=f)
print("hair", len(P1))
