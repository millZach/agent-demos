"""./W -p -m 2 -t 3 src/wall/beetles_build.py : the shape of a typist (facing +x) and where every beetle sits. -> cache/wall/beetles.npz"""
import numpy as np

from wall import sdf
from wall.prims import Shape, sample, spline, thin, unit

rng = np.random.default_rng(12)
Y = 1.22
sh = Shape()
# seat -.70, desk top -.445, keys at x about .62
hip, neck0 = (-.42, Y, -.56), (.02, Y, .13)
sh.line([hip, (-.50, Y, -.36), (-.44, Y, -.12), (-.24, Y, .08), (-.02, Y, .13)], [.185, .175, .180, .165, .10], flat=(1.22, .92), up=(1, 0, 0), name="back")
sh.line([(-.10, Y, .12), (.05, Y, .13), (.15, Y, .125)], [.095, .075, .070], k=.05, name="neck")
sh.ball((.215, Y, .135), (.150, .108, .125), np.array([[np.cos(.5), 0, np.sin(.5)], [0, 1, 0], [-np.sin(.5), 0, np.cos(.5)]]), k=.05, name="head")
sh.ball((.285, Y, .055), (.075, .070, .062), k=.05, name="jaw")
for s in (-1, 1):
    sh.line([(-.13, Y + s * .15, .085), (-.10, Y + s * .235, .05), (.02, Y + s * .275, -.16), (.12, Y + s * .285, -.315)], [.095, .098, .072, .058], k=.05, name="upper")
    sh.line([(.12, Y + s * .285, -.315), (.30, Y + s * .22, -.355), (.475, Y + s * .135, -.385)], [.060, .052, .036], k=.03, name="lower")
    sh.line([(.475, Y + s * .135, -.385), (.565, Y + s * .115, -.375)], [.045, .032], k=.02, name="hand")
    for f in range(4):
        a = (f - 1.5) * .024
        sh.line([(.555, Y + s * .115 + a, -.370), (.605, Y + s * .110 + a * 1.35, -.352), (.640, Y + s * .108 + a * 1.4, -.392)], [.014, .012, .010], k=.008, name="finger")
    sh.line([(-.40, Y + s * .10, -.585), (-.15, Y + s * .14, -.565), (.07, Y + s * .155, -.585)], [.125, .098, .080], k=.05, name="thigh")
    sh.line([(.07, Y + s * .155, -.585), (.10, Y + s * .16, -.80), (.03, Y + s * .16, -1.10)], [.082, .068, .052], k=.04, name="shin")
    sh.line([(.02, Y + s * .16, -1.135), (.19, Y + s * .175, -1.150)], [.052, .036], k=.03, flat=(1.3, .8), name="foot")
sh.noise(.022, 7, 5, 3)
V, F = sh.mesh(.010)
N = sdf.normals(V, F)
sdf.save("beetles_core", V=V - N * .024, F=F)

# beetles in layers: size (length) by chance, 2.2 to 5.5 cm
PP, NN, LL = [], [], []
for k, (off, n, dens) in enumerate(((-.012, 60000, .50), (.004, 60000, .52), (.016, 5200, .9), (.028, 1100, 1.0))):
    P, Nn, _, _ = sample(V, F, n, rng)
    L = np.clip(rng.lognormal(np.log(.034), .26, n), .020, .062)
    fing = sh.dist(P)[:, [i for i, a in enumerate(sh.names) if a in ("finger", "hand")]].min(1) < .012
    L = np.where(fing, L * .62, L)
    o = np.argsort(-L + rng.normal(0, .006, n))
    keep = thin(P, L * dens, o)
    keep = keep[: {2: 700, 3: 170}.get(k, len(keep))] if k > 1 else keep
    PP.append(P[keep] + Nn[keep] * off); NN.append(Nn[keep]); LL.append(L[keep])
P, Nn, L = np.concatenate(PP), np.concatenate(NN), np.concatenate(LL)
n = len(P)
up = np.array([0, 0, 1.0])
t = unit(rng.normal(0, 1, (n, 3)) + up * .5)                      # they like to climb
z = unit(Nn + rng.normal(0, .22, (n, 3)))
x = unit(t - z * (t * z).sum(1, keepdims=True))
R = np.stack([x, np.cross(z, x), z], 2)

# those that are not part of the heap: on the desk, on the floor, on the chair, in the air
EP, EX, EZ, EL = [], [], [], []


def lay(xy, h, k, spread, on=(0, 0, 1)):
    for _ in range(k):
        q = np.array(xy) + rng.normal(0, 1, 2) * spread
        l = np.clip(rng.lognormal(np.log(.033), .25), .02, .055)
        EP.append((q[0], q[1], h + l * .17)); EL.append(l)
        a = rng.uniform(0, 6.28)
        on_ = unit(np.array(on, float) + rng.normal(0, .08, 3))
        if rng.random() < .06:
            on_ = -on_                                             # on its back
        EX.append((np.cos(a), np.sin(a), 0)); EZ.append(on_)


lay((.10, 1.22), -1.193, 85, (.33, .30)); lay((-.4, 1.2), -1.193, 60, (.35, .35)); lay((.9, .7), -1.193, 24, (.6, .35))
desk = lambda q: (.42 < q[0] < 1.85) and (.80 < q[1] < 1.72)
m0 = len(EP)
lay((.62, 1.02), -.445, 26, (.12, .10)); lay((.60, 1.42), -.445, 16, (.13, .13)); lay((1.25, .95), -.445, 14, (.30, .12)); lay((1.4, 1.5), -.445, 10, (.25, .14))
bad = [i for i in range(m0, len(EP)) if not desk(EP[i])]
for i in range(26):                                                # falling: below arms, chin and elbows
    q = np.array([(.03, .95, -.45), (.20, 1.22, -.12), (.03, 1.49, -.45), (-.1, .97, -.2), (.33, 1.2, -.2)][i % 5]) + rng.normal(0, (.05, .05, .13), 3)
    EP.append(tuple(q)); EL.append(np.clip(rng.lognormal(np.log(.033), .22), .02, .05))
    EX.append(rng.normal(0, 1, 3)); EZ.append(unit(rng.normal(0, 1, 3)))
keep = np.array([i for i in range(len(EP)) if i not in bad])
EP, EX, EZ, EL = (np.array(a, float)[keep] for a in (EP, EX, EZ, EL))
z = unit(EZ); x = unit(EX - z * (EX * z).sum(1, keepdims=True))
R2 = np.stack([x, np.cross(z, x), z], 2)
from wall.bl import quats
P, R, L = np.concatenate([P, EP]), np.concatenate([R, R2]), np.concatenate([L, EL])
kind = np.where(L > .046, 1, rng.choice([0, 0, 0, 2, 2, 3, 4, 5], len(P)))
kind = np.where(L > .046, rng.choice([1, 4], len(P)), kind)
sdf.save("beetles", P=P, q=quats(R), s=L, k=kind.astype(np.int32), tone=rng.random(len(P)))
print("beetles", len(P))
