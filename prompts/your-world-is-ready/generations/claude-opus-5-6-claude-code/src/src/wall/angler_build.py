"""./W -p -m 2 -t 3 src/wall/angler_build.py : female deep sea angler (black seadevil), facing +x, nose a little down, with teeth, fins, lure rod and a male on her belly. -> cache/wall/angler.npz"""
import numpy as np

from wall import sdf
from wall.bl import rot
from wall.prims import Shape, spline, unit

Y = 1.30
rng = np.random.default_rng(8)
o = np.array([-.50, Y, .03])
R = rot((0, 1, 0), 13)                                            # nose down
G = lambda P: (np.asarray(P, float) @ R.T) + o                    # own coordinates: middle of the body, +x nose
Yh = np.array([0, 1.0, 0])


def fish():
    s = Shape()
    s.line([(-.62, 0, .01), (-.46, 0, .015), (-.20, 0, .01), (.02, 0, .0)], [.075, .150, .315, .385], k=.05, flat=(.80, 1.02), name="trunk")
    s.ball((.12, 0, .055), (.330, .285, .335), k=.10, name="head")
    s.ball((.24, 0, -.19), (.27, .275, .17), k=.10, name="throat")
    # upper jaw: a bow, lower jaw: a stronger bow that stands out and up
    up = lambda q: np.array([(.05, -.262 * q, -.09), (.17, -.255 * q, .045), (.30, -.190 * q, .150), (.375, -.085 * q, .195), (.392, 0, .203)])
    lo = lambda q: np.array([(.05, -.265 * q, -.10), (.20, -.268 * q, -.165), (.375, -.215 * q, -.135), (.485, -.105 * q, -.070), (.510, 0, -.055)])
    s.ball((.455, 0, .078), (.345, .42, .105), rot((0, 1, 0), -25), k=.05, name="mouth", sign=-1)
    s.ball((.20, 0, -.02), (.23, .165, .130), rot((0, 1, 0), -20), k=.05, name="gullet", sign=-1)
    s.line(np.vstack([up(1), up(-1)[-2::-1]]), [.034, .034, .034, .035, .038, .035, .034, .034, .034], k=.045, name="upper")
    s.line(np.vstack([lo(1), lo(-1)[-2::-1]]), [.036, .056, .058, .054, .056, .054, .058, .056, .036], k=.05, name="lower")
    for q in (-1, 1):
        s.ball((.215, q * .226, .235), (.046, .028, .042), k=.03, name="brow")
        s.ball((.232, q * .250, .235), (.027, .022, .027), k=.012, name="socket", sign=-1)
        s.line([(-.02, q * .285, -.04), (-.06, q * .30, -.15), (.0, q * .27, -.26)], [.022, .034, .020], k=.05, name="gill")
        s.line([(-.13, q * .275, -.10), (-.19, q * .305, -.115)], [.050, .032], k=.03, flat=(1, .8), up=(0, q, 0), name="arm")
    s.line([(.27, 0, .285), (.31, 0, .355)], [.040, .021], k=.05, name="rodroot")
    s.line([(-.40, 0, .13), (-.52, 0, .115)], [.03, .02], k=.05, name="dorsalroot")
    s.noise(.018, 3.0, 3, 2).noise(.0035, 11, 9, 2)
    return s, up, lo


s, up, lo = fish()
V, F = s.mesh(.0068, smooth=1)
N = sdf.normals(V, F)
D = s.dist(V)
nm = np.array(s.names)
near = lambda n: D[:, nm == n].min(1)
# wrinkles: folds round the mouth, over throat and gills, warts everywhere
w = np.minimum(near("upper"), near("lower"))
jaw = np.exp(-(np.maximum(w - .01, 0) / .07) ** 2)
f1 = 1 - np.abs(sdf.fbm(V * [1.6, 1, .8] + .10 * np.sin(V[:, [2, 0, 1]] * 9), 9, 21, 2))
f2 = 1 - np.abs(sdf.fbm(V, 34, 22, 2))
th = sdf.ss(.06, -.02, near("throat"))
wart = sdf.cell(V, 46, 5)
wa = np.clip(1 - wart[:, 0] / .34, 0, 1) ** 1.5 * (wart[:, 2] > .55) * sdf.ss(.02, .10, w)
inside = np.minimum(-0 + near("mouth"), near("gullet")) < .006
d = -.0070 * sdf.ss(.80, 1.0, f1) * (.30 + .70 * np.maximum(jaw, th)) - .0016 * sdf.ss(.8, 1, f2) + .0030 * wa
V2 = V + N * np.where(inside, d * .3, d)[:, None]
hollow = np.clip(sdf.ss(.80, 1, f1) * .8 + sdf.ss(.8, 1, f2) * .4, 0, 1)
a = np.stack([inside * 1.0, hollow, np.clip(wa, 0, 1)], 1)
print("fish", V.shape)

# teeth: thin, curved, of glass, long ones between short ones
T, TA = [], []


def tooth(at, dirv, inward, L, r):
    u = np.linspace(0, 1, 11)
    P = at + np.outer(u * L, dirv) + np.outer(L * .30 * u ** 2, inward)
    v, f = sdf.tube(P, r * (1 - u) ** .75 + .0004, 9, (0, 1, 0))
    T.append((v, f, np.r_[np.repeat(u, 9), 0, 1][:, None]))


for (line, n, sgn) in ((up, 19, -1), (lo, 21, 1)):
    L_ = spline(np.vstack([line(1), line(-1)[-2::-1]]), 200)
    for i in range(n):
        f = np.clip(.10 + .80 * (i + .5 + rng.normal(0, .22)) / n, 0, 1)
        k = int(f * 199)
        p = L_[k]
        c = np.array([.22, 0, .02])
        inw = unit((c - p) * [1, 1, 0])
        long_ = (i % 3 == 1) or rng.random() < .15
        L = (rng.uniform(.095, .150) if long_ else rng.uniform(.035, .070)) * (.65 + .5 * np.sin(np.pi * f))
        base = p + inw * .004 + np.array([0, 0, sgn * (.022 if sgn < 0 else .040)])
        dirv = unit(np.array([0, 0, sgn]) - inw * rng.uniform(.02, .28) + rng.normal(0, .07, 3) + np.array([-.35 * sgn * -1 * .3, 0, 0]))
        tooth(base - dirv * .012, dirv, inw, L, .0042 + .030 * L)
tV, tF, tU = sdf.join(T)

# fins: rays with thin skin between them
FV, FF, FA, base = [], [], [], 0


def fin(root0, root1, d0, d1, L, n, bend, waves=.012, split=.22):
    """fan of n rays between two roots; the skin is a sheet, rays are ridges in it"""
    global base
    m, k = n * 8 + 1, 26
    f = np.linspace(0, 1, m)
    u = np.linspace(0, 1, k)
    r = np.outer(1 - f, root0) + np.outer(f, root1)
    dv = unit(np.outer(1 - f, d0) + np.outer(f, d1))
    ph = np.abs(np.sin(np.pi * f * n))                              # 0 on a ray, 1 between two
    LL = L * (.62 + .38 * np.sin(np.pi * np.clip(f * .9 + .05, 0, 1))) * (1 - split * ph ** 1.5) * (1 + .06 * np.sin(np.floor(f * n + .5) * 5.1))
    side = unit(np.cross(d0, d1))
    P = r[:, None] + dv[:, None] * (LL[:, None] * u[None])[..., None] + side * (bend * L * u[None] ** 2 + waves * np.sin(f[:, None] * 17 + 4 * u[None]) * u[None])[..., None]
    th_ = .0042 * (1 - ph) ** 3 * (1 - u[None].T.T * .8) if False else .0045 * ((1 - ph)[:, None] ** 4) * (1 - .75 * u[None]) + .0007
    A, B = P + side * th_[..., None], P - side * th_[..., None]
    g = sdf.grid_faces(m, k)
    v = np.vstack([A.reshape(-1, 3), B.reshape(-1, 3)])
    FV.append(v); FF.append(np.vstack([g, g[:, ::-1] + m * k]) + base)
    q = np.stack([np.repeat(ph, k), np.tile(u, m), np.zeros(m * k)], 1)
    FA.append(np.vstack([q, q]))
    base += len(v)


fin((-.655, 0, .062), (-.655, 0, -.050), unit(np.array([-.78, .05, .62])), unit(np.array([-.80, -.10, -.60])), .33, 9, .16)          # tail
fin((-.40, 0, .185), (-.585, 0, .110), unit(np.array([-.25, 0, 1.0])), unit(np.array([-.85, .1, .55])), .17, 14, .10, .008)        # back
fin((-.49, 0, -.120), (-.585, 0, -.075), unit(np.array([-.35, 0, -1.0])), unit(np.array([-.9, .1, -.5])), .14, 5, -.10, .008)       # belly
for q in (-1, 1):
    fin((-.175, q * .310, -.075), (-.200, q * .305, -.150), unit(np.array([-.45, q * .75, .55])), unit(np.array([-.65, q * .70, -.45])), .17, 15, .12 * q, .006)
fV, fF, fA = np.vstack(FV), np.vstack(FF), np.vstack(FA)

# rod and lure
rod = spline(np.array([(.300, 0, .33), (.340, -.02, .46), (.45, -.10, .575), (.60, -.22, .580), (.70, -.32, .465), (.735, -.36, .315)]), 50)
rV, rF = sdf.tube(rod, np.linspace(.0125, .0060, 50), 12, (0, 1, 0))
ls = Shape()
e = rod[-1] + np.array([.006, 0, -.030])
ls.ball(e, (.027, .027, .036), k=.01).line([rod[-1] + (0, 0, .01), e + (0, 0, .02)], [.008, .014], k=.02)
ls.line([e + (0, 0, -.028), e + (.004, 0, -.052)], [.012, .006], k=.012)
eV, eF = ls.mesh(.003, small=0)
fil = []
for i in range(9):
    a_ = i / 9 * 6.283
    st = e + np.array([np.cos(a_) * .017, np.sin(a_) * .017, -.022])
    P = st + np.cumsum(np.tile([np.cos(a_) * .0035, np.sin(a_) * .0035, -.0075], (12, 1)) + rng.normal(0, .0018, (12, 3)), 0)
    fil.append(sdf.tube(P, np.linspace(.0022, .0006, 12), 6, (0, 1, 0)))
lV, lF, _ = sdf.join(fil)

# the male: a small fish that hangs on her belly by its mouth
ms = Shape()
mr = rot((0, 1, 0), -52)
at = np.array([.02, -.10, -.395])
M = lambda p: np.asarray(p, float) @ mr.T + at
ms.line([M((0, 0, 0)), M((-.035, 0, 0)), (M((-.09, 0, .0))), M((-.150, 0, 0)), M((-.18, 0, 0))], [.013, .025, .029, .012, .007], flat=(.7, 1.05), up=tuple(mr @ [0, 0, 1.0]), name="m")
ms.noise(.003, 30, 2, 2)
mV, mF = ms.mesh(.003, small=0)
FV, FF, FA, base = [], [], [], 0
fin(M((-.178, 0, .008)), M((-.178, 0, -.008)), unit(mr @ np.array([-.8, 0, .5])), unit(mr @ np.array([-.8, 0, -.5])), .055, 7, .1, .002)
fin(M((-.105, 0, .026)), M((-.145, 0, .014)), unit(mr @ np.array([-.3, 0, 1.0])), unit(mr @ np.array([-.8, 0, .6])), .028, 6, .1, .001)
meye = [M((-.022, q * .0165, .010)) for q in (-1, 1)]

sdf.save("angler", V=G(V2), F=F, A=a, tV=G(tV), tF=tF, tU=tU[:, 0], fV=G(fV), fF=fF, fA=fA, rV=G(rV), rF=rF, eV=G(eV), eF=eF, lV=G(lV), lF=lF, lure=G(e), mV=G(mV), mF=mF, mfV=G(np.vstack(FV)), mfF=np.vstack(FF), mfA=np.vstack(FA),
         eyes=G(np.array([(.230, q * .238, .235) for q in (-1, 1)])), meye=G(np.array(meye)))
