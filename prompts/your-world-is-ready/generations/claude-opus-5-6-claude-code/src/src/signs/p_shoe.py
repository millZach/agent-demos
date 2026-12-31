"""CLOMP: one running shoe, side view a little from above. ./W -m 4 -t 4 src/signs/p_shoe.py [fast]   Units: centimetres, toe to the left (-x)."""
import bpy
import numpy as np

from signs import bl
from signs.fx import fbm, ss

r = np.random.default_rng(4)
sc = bl.start((1, 1, 1), .35)
F = bl.FAST
# along the shoe: t 0 = heel .. 1 = toe. Length 30
T_ = np.array([0, .03, .10, .20, .32, .45, .58, .70, .82, .92, .97, 1.0])
WL = np.array([1.4, 2.4, 3.05, 3.2, 3.0, 2.9, 3.4, 3.95, 3.75, 2.85, 1.9, .9])          # half width at the sole
TOP = np.array([7.9, 8.5, 8.2, 7.2, 6.9, 7.9, 7.0, 5.4, 4.4, 3.9, 3.2, 2.3])          # height of the upper over the sole
OFF = np.array([0, 0, 0, .05, .25, .5, .45, .15, -.05, -.1, -.1, -.1])               # the foot bends inwards
SOLE = np.array([3.6, 3.7, 3.7, 3.5, 3.3, 3.1, 2.9, 2.6, 2.4, 2.5, 2.8, 3.2])         # upper edge of the midsole
UND = np.array([.9, .45, .05, .0, .0, .0, .0, .0, .25, .95, 1.6, 2.2])               # lower edge: heel and toe rise


def cr(t, y, T_=T_):
    """smooth curve through the points"""
    T_, y = np.asarray(T_, float), np.asarray(y, float)
    t = np.clip(t, T_[0], T_[-1])
    m = np.gradient(y, T_)
    i = np.clip(np.searchsorted(T_, t, side="right") - 1, 0, len(T_) - 2)
    h = T_[i + 1] - T_[i]
    u = (t - T_[i]) / h
    return (2 * u ** 3 - 3 * u * u + 1) * y[i] + (u ** 3 - 2 * u * u + u) * h * m[i] + (-2 * u ** 3 + 3 * u * u) * y[i + 1] + (u ** 3 - u * u) * h * m[i + 1]


nu, nv = (420, 260) if F else (1100, 640)
t, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")       # v: from the outer side of the sole over the top to the inner side
w, h, o, z0 = cr(t, WL), cr(t, TOP), cr(t, OFF), cr(t, SOLE)
a = np.pi * v
e = 2.35
x = 15 - 30 * t
yy = -np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / e) * w * (1.06 - .06 * np.sin(a)) 
zz = np.sin(a) ** (2 / e) * h
lean = np.clip(zz / h, 0, 1)
top_n = ss(t, .10, .0) * 0
yy = yy * (1 - .36 * lean ** 1.3 * ss(t, .02, .10) * (1 - ss(t, .62, .85))) + o
# opening for the foot: everything above the collar line is cut away
col_h = cr(t, [8.3, 8.45, 7.7, 6.2, 5.75, 6.1, 7.0, 7.9], [0, .04, .10, .18, .25, .32, .38, .405])
open_ = (t < .405) & (zz > col_h)
# tongue gap
throat = (t > .385) & (t < .70)
gap = np.interp(t, [.385, .45, .60, .70], [1.35, 1.25, .95, .35])
mid = np.abs(yy - o)
cutt = throat & (zz > h * .6) & (mid < gap)
P = np.stack([x, yy, zz + z0 - .3], -1)
# panels: height and colour as pictures over t and v
s_ = np.minimum(v, 1 - v) * 2                                                   # 0 at the sole, 1 on top
hgt = np.zeros_like(t)
base, acc, dark, wh = np.array([.72, .065, .010]), np.array([.93, .90, .84]), np.array([.030, .034, .045]), np.array([.88, .87, .84])
C = np.zeros(t.shape + (3,)) + base
mesh_ = np.ones_like(t)
knit = .5 + .25 * np.sin(t * 1500) * np.sin(v * 900)


def panel(d, col, th=.09, stitch=True):
    """d > 0 inside (in centimetres about)"""
    global hgt, C, mesh_
    k = ss(d, -.02, .05)
    hgt = np.maximum(hgt, k * th)
    hgt = hgt - .035 * np.exp(-((d + .03) / .03) ** 2)
    C = C * (1 - k[..., None]) + np.array(col) * k[..., None]
    mesh_ = mesh_ * (1 - k)
    if stitch:
        st = np.exp(-((d - .22) / .035) ** 2) * (np.sin(t * 30 * 14 + v * 20 * 9) > -.5)
        hgt = hgt - .03 * np.exp(-((d - .22) / .06) ** 2) + .03 * st
        C = C * (1 - .55 * st[..., None]) + acc * .55 * st[..., None]


L = t * 30
Sz = zz
panel(2.3 - Sz + .9 * np.sin(np.clip((L - 21) / 9, 0, 1) * np.pi) * 1.4 - 1.5 * ss(L, 20, 23) * 0 - 9 * (1 - ss(L, 20.0, 22.0)), dark, .10)               # toe guard
panel(4.6 - L + 1.2 * np.sin(Sz * .5) + .15 * Sz, dark, .12)                                                          # heel counter
eye = 1.25 - np.abs(mid - gap - .75) * 1.6
panel(np.where(throat, np.minimum(eye, Sz - h * .52), -1), dark, .10)                                                    # lace stay
# the mark: two footprints of a line, a bent bar and a short one behind it
u_ = (L - 11.5) * .86 + (Sz - 2.6) * .50
q_ = -(L - 11.5) * .50 + (Sz - 2.6) * .86
panel(np.minimum(.62 - np.abs(q_ + .10 * (u_ - 1.5) ** 2 * .25), 3.3 - np.abs(u_ - .6)), acc, .11)
panel(np.minimum(.50 - np.abs(q_ + 1.75 + .02 * u_ ** 2), 2.1 - np.abs(u_ + .4)), acc, .11)
rim = np.where(t < .41, .42 - np.abs(zz - col_h + .42), -1)
panel(rim, dark, .16, False)
n1 = fbm(nu, nv, nu * .3, 5, .5, 3) - .5
hgt = hgt + n1 * .05 + mesh_ * (knit - .5) * .045
du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
N = np.cross(du, dv)
N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
if (N[nu // 2, 5] * np.array([0, -1, 0])).sum() < 0:
    N = -N
P2 = P + N * hgt[..., None]
G_ = bl.grid(nu, nv)
hole = (open_ | cutt).ravel()
G_ = G_[~hole[G_].any(1)]
up, g = bl.mat("upper")
fab = g.attr("fab", "Fac")
g.out(g.principled(color=g.attr("col"), rough=g.mix(.42, .85, fab), spec=.35, sheen=fab * .3, normal=g.bump(g.noise(g.obco, 9, 4) * .4 + g.noise(g.obco, 60, 2) * .15, .03)), haze=False)
o1 = bl.mesh(sc, "upper", P2.reshape(-1, 3), G_, up, attrs=dict(col=C.reshape(-1, 3), fab=mesh_.ravel()))
so = o1.modifiers.new("s", "SOLIDIFY")
so.thickness, so.offset = .28, -1
# lining: the same form a little smaller, dark
ln, g = bl.mat("lining")
g.out(g.principled(color=(.028, .030, .036), rough=.95, sheen=.4), haze=False)
P3 = P - N * .5
P3[..., 2] = np.minimum(P3[..., 2], (np.where(t < .405, col_h, 99) + z0 - .75))
bl.mesh(sc, "lining", P3.reshape(-1, 3), bl.grid(nu, nv)[:, ::-1][~(t.ravel()[bl.grid(nu, nv)] < .40).all(1) | ~open_.ravel()[bl.grid(nu, nv)].any(1)], ln)
# tongue
tt, vv = np.meshgrid(np.linspace(0, 1, 120), np.linspace(-1, 1, 50), indexing="ij")
tl = .70 - .345 * tt
X = 15 - 30 * tl
Zt = cr(tl, TOP) + cr(tl, SOLE) - .3 + .12 + 1.7 * ss(tt, .75, 1.0) - .12 * vv ** 2 * 3
Yt = vv * (1.5 + .5 * tt) + cr(tl, OFF)
tg, g = bl.mat("tongue")
g.out(g.principled(color=(.78, .12, .04), rough=.8, sheen=.3, normal=g.bump(g.voronoi(g.obco, 7), .05)), haze=False)
o = bl.mesh(sc, "tongue", np.stack([X + .5 * ss(tt, .8, 1), Yt, Zt], -1).reshape(-1, 3), bl.grid(120, 50), tg)
so = o.modifiers.new("s", "SOLIDIFY")
so.thickness = .45
# laces: seven bars and a bow
lc, g = bl.mat("lace")
g.out(g.principled(color=(.88, .86, .80), rough=.8, normal=g.bump(g.noise(g.obco, 30, 2), .03)), haze=False)
for i in range(7):
    tl = .42 + i * .043
    X = 15 - 30 * tl
    zt = float(cr(np.array([tl]), TOP)[0] + cr(np.array([tl]), SOLE)[0]) - .3
    g_ = float(np.interp(tl, [.385, .45, .60, .70], [1.35, 1.25, .95, .35])) + .75
    y0 = float(cr(np.array([tl]), OFF)[0])
    q = np.linspace(-1, 1, 40)
    sl = .35 * (1 if i % 2 else -1)
    Z = zt + .28 - .42 * np.abs(q) ** 2.6 * (g_ / 1.9) + .05
    for d in (0, .16):
        bl.tube(sc, "lace", np.stack([X + sl * q + d + .05 * np.sin(q * 5 + i), y0 + q * g_, Z + .03 * d], 1), np.full(40, .17), lc, 10).scale = (1, 1, 1)
for s in (-1, 1):
    q = np.linspace(0, 1, 80)
    X0, Z0 = 15 - 30 * .425, 10.9
    a_ = q * 2 * np.pi
    bl.tube(sc, "bow", np.stack([X0 + 1.0 * np.sin(a_) * .9 - .4 * (1 - np.cos(a_)) * .6, .4 + s * 1.35 * (1 - np.cos(a_)), Z0 + .35 * np.sin(q * np.pi) - .9 * (1 - np.cos(a_)) * .5], 1), .15, lc, 10)
    bl.tube(sc, "end", np.stack([X0 + 1.6 * q + .3 * np.sin(q * 5), .4 + s * (2.7 * q ** .8), Z0 - 2.9 * q ** 1.7 + .5 * q], 1), .14, lc, 10)
# midsole: outline pushed out, layers, sculpted grooves; outsole with lugs
nt, nz = (700, 90) if F else (1800, 200)
side = np.linspace(0, 2 * np.pi, nt, endpoint=False)
ts = .5 - .5 * np.cos(side)
sg = np.where(side < np.pi, -1.0, 1.0)
wd = cr(ts, WL) + .40
yo = sg * wd * np.where((ts < .012) | (ts > .988), np.sqrt(np.clip(np.minimum(ts, 1 - ts) / .012, 0, 1)), 1) + cr(ts, OFF)
xo = 15.35 - 30.7 * ts
zq = np.linspace(0, 1, nz)
Vv, H_ = [], []
zt, zb = cr(ts, SOLE) + .35 + .35 * np.exp(-((ts - .0) / .05) ** 2), cr(ts, UND)
nx = np.gradient(np.concatenate([yo[-1:], yo, yo[:1]]))[1:-1]
ny = -np.gradient(np.concatenate([xo[-1:], xo, xo[:1]]))[1:-1]
nl = np.hypot(nx, ny) + 1e-9
nx, ny = nx / nl, ny / nl
if (nx[nt // 4] * 0 + ny[nt // 4] * sg[nt // 4]) < 0:
    nx, ny = -nx, -ny
colr = []
for q in zq:
    z = zb + (zt - zb) * q
    b = .38 * np.sin(np.pi * np.clip(q, 0, 1)) ** .5 - .25 * (q > .97)
    b = b - .10 * np.exp(-((q - .27) / .012) ** 2) - .08 * np.exp(-((q - .86) / .010) ** 2)
    wave = .55 + .16 * np.sin(ts * 9 - .5)
    b = b - .22 * np.exp(-((q - wave) / .055) ** 2) * ss(ts, .02, .10) * (1 - ss(ts, .60, .80))
    b = b + .05 * np.sin(ts * 30 * 7.5) * (q < .22)
    Vv.append(np.stack([xo + nx * b, yo + ny * b, z], 1))
    c = np.where((q < .25), .0, 1.0)
    band_ = np.exp(-((q - wave) / .05) ** 4) * ss(ts, .02, .10) * (1 - ss(ts, .60, .80))
    colr.append(np.stack([np.where(c > 0, .86 - .06 * band_, .03), np.where(c > 0, .85 - .72 * band_, .032), np.where(c > 0, .81 - .76 * band_, .038)], 1) * np.ones((nt, 1)))
V = np.concatenate(Vv + [np.array([[0, 0, 2.8], [0, 0, .5]])])
Fm = bl.grid(nz, nt, wrap_v=True)
Fm = np.concatenate([Fm[:, [0, 1, 2]], Fm[:, [0, 2, 3]]])
k = np.arange(nt)
Lz = (nz - 1) * nt
Fm = np.concatenate([Fm, np.stack([np.full(nt, len(V) - 2), Lz + k, Lz + (k + 1) % nt], 1), np.stack([np.full(nt, len(V) - 1), (k + 1) % nt, k], 1)])
ms, g = bl.mat("midsole")
g.out(g.principled(color=g.attr("col"), rough=.55, spec=.35, sss=.15, normal=g.bump(g.noise(g.obco, 45, 2), .012)), haze=False)
bl.mesh(sc, "sole", V, Fm, ms, attrs=dict(col=np.concatenate(colr + [np.array([[.8, .8, .8], [.03, .03, .03]])])))
fl, g = bl.mat("floor")
g.out(g.principled(color=(.90, .90, .89), rough=.35, spec=.4), haze=False)
flo = bl.box(sc, "floor", (300, 300, .2), fl, 0, loc=(0, 60, -.11))
flo.is_shadow_catcher = True
bl.area(sc, (-26, -26, 42), (0, 0, 5), 16, 16, 21000, (1, .98, .95))
bl.area(sc, (40, -30, 18), (0, 0, 5), 12, 26, 6500, (.95, .97, 1))
bl.area(sc, (5, 45, 34), (0, 0, 6), 30, 10, 17000, (1, 1, 1))
bl.cam(sc, (-26, -105, 27), (0, 0, 5.2), 118, f=16)
bl.shoot(sc, "shoe", (2000, 1125), 160)
