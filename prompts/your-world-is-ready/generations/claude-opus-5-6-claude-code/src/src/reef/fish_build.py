"""One silver fish at rest, 1 m long, nose to +X, back to +Z. ./W -p src/reef/fish_build.py -> cache/reef/fish.npz
Body with scales as numbers for the material, forked tail, two back fins, belly and breast fins, eye."""
import numpy as np

from lib import grid_faces, join, normals, save, ss

nu, nv = 90, 40
s = np.linspace(0, 1, nu); s = .5 - .5 * np.cos(np.pi * s) * (.35 + .65) ; 
x = .5 - s * .84
H = .115 * np.interp(s, [0, .02, .06, .14, .25, .38, .52, .68, .82, .93, 1], [.02, .20, .42, .74, .96, 1.0, .93, .68, .42, .28, .30])
B = .060 * np.interp(s, [0, .02, .06, .14, .25, .38, .52, .68, .82, .93, 1], [.02, .24, .52, .86, 1.0, 1.0, .88, .60, .34, .16, .08])
zc = .010 * np.interp(s, [0, .1, .4, .8, 1], [-.6, -.1, -.5, .2, .5])
ker = np.hanning(7); ker /= ker.sum()
sm = lambda q: np.r_[q[:3], np.convolve(q, ker, "valid"), q[-3:]]
H, B, zc = sm(H), sm(B), sm(zc)
a = np.linspace(0, 2 * np.pi, nv, endpoint=False)
S, A = np.meshgrid(s, a, indexing="ij")
ca, sa = np.cos(A), np.sin(A)
Y = B[:, None] * np.sign(ca) * np.abs(ca)**1.15
Z = zc[:, None] + H[:, None] * sa
gill = .0045 * np.exp(-((S - (.205 + .018 * ca * 0 + .022 * np.cos(A - np.pi / 2))) / .010)**2) * (np.abs(sa) < .85)
Y -= np.sign(ca) * gill
mouth = .010 * np.exp(-((S - .02) / .025)**2) * np.exp(-((sa + .25) / .16)**2)
X = np.broadcast_to(x[:, None], S.shape) - mouth
V = np.stack([X, Y, Z], -1).reshape(-1, 3)
F = grid_faces(nu, nv, wrap_v=True)
if (normals(V, F) * (V - [0, 0, 0]))[:, 1].sum() < 0:
    F = F[:, ::-1]
body = (V, F, np.stack([S, sa, 0 * S, 0 * S], -1).reshape(-1, 4))


def fin(P0, P1, n=10, m=14, notch=0.0, kind=1.0, bend=0.0):
    """sheet between a root line P0 and an outer line P1"""
    P0, P1 = np.asarray(P0, float), np.asarray(P1, float)
    u = np.linspace(0, 1, m)
    r0 = np.stack([np.interp(u, np.linspace(0, 1, len(P0)), P0[:, k]) for k in range(3)], 1)
    r1 = np.stack([np.interp(u, np.linspace(0, 1, len(P1)), P1[:, k]) for k in range(3)], 1)
    w = np.linspace(0, 1, n)
    V = r0[None] * (1 - w[:, None, None]) + r1[None] * w[:, None, None]
    V[..., 1] += .003 * np.sin(u * 26)[None] * w[:, None] + bend * w[:, None]**2
    U, Wd = np.meshgrid(w, u, indexing="ij")
    return V.reshape(-1, 3), grid_faces(n, m), np.stack([U, Wd, np.full(U.shape, kind), 0 * U], -1).reshape(-1, 4)


t = x[-1]
items = [body,
         fin([(t + .02, 0, .034), (t - .005, 0, .012), (t - .005, 0, -.008), (t + .02, 0, -.028)], [(t - .185, 0, .135), (t - .125, 0, .070), (t - .060, 0, .004), (t - .120, 0, -.068), (t - .175, 0, -.130)], 16, 34),
         fin([(.10, 0, .108), (.02, 0, .105)], [(.045, 0, .178), (-.015, 0, .125)], 8, 12), fin([(-.09, 0, .085), (-.20, 0, .058)], [(-.125, 0, .142), (-.225, 0, .078)], 8, 14),
         fin([(-.06, 0, -.098), (-.20, 0, -.058)], [(-.085, 0, -.150), (-.225, 0, -.082)], 8, 16)]
for sg in (-1, 1):
    items.append(fin([(.215, sg * .052, .012), (.200, sg * .054, -.022)], [(.080, sg * .085, .020), (.105, sg * .092, -.050)], 9, 10, bend=sg * .012))
    items.append(fin([(.09, sg * .018, -.112), (.06, sg * .018, -.110)], [(.015, sg * .032, -.160), (.0, sg * .024, -.128)], 7, 8))
    b, c = np.linspace(0, np.pi * .52, 9), np.linspace(0, 2 * np.pi, 22, endpoint=False)
    Bb, Cc = np.meshgrid(b, c, indexing="ij")
    r = .0265
    E = np.stack([r * np.sin(Bb) * np.cos(Cc), sg * r * .55 * np.cos(Bb), r * np.sin(Bb) * np.sin(Cc)], -1).reshape(-1, 3) + [.405, sg * .0305, .016]
    f = grid_faces(9, 22, wrap_v=True)
    items.append((E, f if (normals(E, f)[0, 1] * sg) > 0 else f[:, ::-1], np.stack([Bb / b[-1], Cc, np.full(Bb.shape, 2.), 0 * Bb], -1).reshape(-1, 4)))
V, F, A = join(items)
save("fish", V=V, F=F, aux=A)
