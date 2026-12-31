"""HOLMWARD: somebody in a long camel coat from behind, wide hat, red scarf in the wind. ./W -m 5 -t 5 src/signs/p_coat.py [fast]
Units: metres. The skirt of the coat is a cloth simulation (pinned at the half belt), everything has a nap of real short hairs."""
import bpy
import numpy as np

from signs import bl
from signs.fx import fbm, ss
from signs.moth_kit import hair

r = np.random.default_rng(6)
sc = bl.start((1, .955, .88), 1.0)
K = .35 if bl.FAST else 1.0

# ------------------------------------------------------------ stuffs
def wool(name, a, b, bump=.0011):
    m, g = bl.mat(name)
    p = g.obco
    tw = (p.x * 700 + p.z * 700).sin() * .5 + .5                                  # fine twill
    n = g.noise(p, 26, 5, .6)
    c = g.mix(a, b, n.ss(.32, .68))
    g.out(g.principled(color=c, rough=.92, spec=.12, sheen=.35, normal=g.bump(tw * .5 + g.noise(p, 420, 3) * .9, bump, .8)), haze=False)
    return m


CAMEL = ((.40, .215, .088), (.355, .187, .074))
coat = wool("camel", *CAMEL)
scarf = wool("scarf", (.46, .018, .012), (.30, .010, .008), .002)
felt = wool("felt", (.050, .028, .018), (.034, .019, .013))
trs = wool("trousers", (.022, .021, .023), (.014, .013, .015))
band, g = bl.mat("band")
g.out(g.principled(color=(.012, .008, .007), rough=.38, spec=.4), haze=False)
horn, g = bl.mat("horn")
g.out(g.principled(color=(.060, .022, .009), rough=.22, coat=.3), haze=False)
lea, g = bl.mat("leather")
g.out(g.principled(color=(.016, .010, .008), rough=.34, coat=.2, normal=g.bump(g.noise(g.obco, 60, 4), .0012)), haze=False)
skin, g = bl.mat("skin")
g.out(g.principled(color=(.42, .22, .14), rough=.5, sss=.3), haze=False)
fur, g = bl.mat("nap")
n = g.n("ShaderNodeBsdfPrincipled")
g.put(n.inputs["Base Color"], g.attr("tip"))
n.inputs["Roughness"].default_value = .7
n.inputs["Specular IOR Level"].default_value = .15
n.inputs["Sheen Weight"].default_value = .2
g.out(bl.S(g, n.outputs[0]), haze=False)


def nap(o, n, L, col, lie=(0, 0, -1), rad=.00006, lift=.55, name="nap"):
    """short hairs over a finished surface"""
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", V)
    T = np.empty(len(me.loop_triangles) * 3, "i4")
    me.loop_triangles.foreach_get("vertices", T)
    M = np.array(o.matrix_world)
    V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    T = T.reshape(-1, 3)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    N = np.cross(b - a, c - a)
    ar = np.linalg.norm(N, axis=1)
    N /= ar[:, None] + 1e-12
    ok = N[:, 1] < .35                                                        # only what the camera can see
    p = ar * ok
    n = int(n * K)
    t = r.choice(len(T), n, p=p / p.sum())
    u, v = r.random(n), r.random(n)
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    P = a[t] + (b - a)[t] * u[:, None] + (c - a)[t] * v[:, None]
    N = N[t]
    lie = np.asarray(lie, float)
    d = N * lift + lie + r.normal(0, .45, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    l = L * r.uniform(.4, 1.3, n)[:, None]
    C = np.stack([P - N * L * .1, P + (d * .5 + N * .25) * l, P + d * l + r.normal(0, .15, (n, 3)) * l], 1)
    c = np.asarray(col)[None] * r.uniform(.75, 1.35, (n, 1))
    e.to_mesh_clear()
    hair(name, C.astype("f4"), np.array([1, .8, .25]) * rad / (K ** .5), fur, dict(base=c, tip=c))


# ------------------------------------------------------------ the coat: upper part
ZS = [.99, 1.05, 1.12, 1.19, 1.27, 1.36, 1.43, 1.475, 1.505, 1.53, 1.555]
AX = [.232, .226, .222, .226, .238, .246, .238, .214, .172, .120, .086]
BY = [.182, .172, .164, .166, .172, .172, .158, .140, .118, .096, .084]
YO = [.0, .0, .0, -.004, -.012, -.018, -.016, -.010, .0, .006, .010]                    # the back is round


def up(z, a, wr=1.0):
    """point of the upper part; a: angle, 0 = right (+x), -90 = back (towards us)"""
    e = 2.45
    c, s = np.cos(a), np.sin(a)
    f = np.sign(c) * np.abs(c) ** (2 / e), np.sign(s) * np.abs(s) ** (2 / e)
    x, y = np.interp(z, ZS, AX) * f[0], np.interp(z, ZS, BY) * f[1] + np.interp(z, ZS, YO)
    back = np.clip(-s, 0, 1)
    d = 0
    for (z0, a0, sl, w, h) in ((1.33, -1.0, .45, .016, .007), (1.24, -2.2, -.38, .015, .007), (1.20, -.85, .40, .014, .006), (1.39, -2.35, -.5, .016, .006), (1.165, -1.9, -.18, .012, .006), (1.155, -1.2, .2, .012, .006), (1.08, -1.0, -.3, .016, .005), (1.075, -2.2, .35, .015, .005)):
        q = z - z0 - sl * (a - a0) * .22
        d = d + h * np.exp(-(q / w) ** 2) * np.exp(-((a - a0) / .42) ** 2) - h * .6 * np.exp(-((q - w * 1.7) / w) ** 2) * np.exp(-((a - a0) / .42) ** 2)
    d = d - .0035 * np.exp(-((a + np.pi / 2) / .012) ** 2) * (z < 1.50)                     # seam in the middle of the back
    d = d - .0030 * np.exp(-((z - 1.385 - .012 * np.cos(a * 2)) / .0035) ** 2) * back         # yoke
    return x * (1 + d * wr / .2), y * (1 + d * wr / .17), z


nu, nv = 260, 520
Z, A = np.meshgrid(np.linspace(.99, 1.555, nu), np.linspace(-np.pi, np.pi, nv, endpoint=False), indexing="ij")
x, y, z = up(Z, A)
top = bl.mesh(sc, "upper", np.stack([x, y, z], -1).reshape(-1, 3), bl.grid(nu, nv, wrap_v=True)[:, ::-1], coat)

# ------------------------------------------------------------ skirt: hangs from the half belt in deep folds, the wind from the right pushes it over
nu, nv = 420, 1400
top_z, hem = 1.108, .345
S_, A = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-np.pi, np.pi, nv, endpoint=False), indexing="ij")
Z = top_z + (hem - top_z) * S_
x0, y0, _ = up(np.full_like(A, top_z), A, 0)
wid = 1.012 + .10 * np.sin(np.pi * np.clip(S_ / .5, 0, 1) * .5) + S_ ** 1.3 * .30


def flute(q, k):
    """a fold: wide round back, narrow valley"""
    c = np.cos(q)
    return np.sign(c) * np.abs(c) ** k * .5 + .5 * c - .35 * np.exp(-((((q + np.pi) % (2 * np.pi)) - np.pi) ** 2 - 9.4) ** 2 / 6)


dr = .5 * np.sin(S_ * 3 + 1)
f1 = flute(8 * A + 1.1 + .9 * np.sin(A * 2 + .5) + dr, .8)
f2 = flute(13 * A + .4 + 1.2 * np.sin(A * 3) - dr * 1.4, .8)
low = fbm(nu, nv, 300, 3, .5, 12) - .5
fold = .030 * ss(S_, .02, .85) ** 1.0 * f1 + .012 * ss(S_, .25, 1) * f2 + .018 * S_ * low
ve = A + np.pi / 2                                                            # vent in the middle of the back: the right side lies over the left one
fold = fold + .011 * ss(S_, .34, .40) * np.exp(-np.maximum(ve, 0) / .16) * (ve > 0) - .004 * np.exp(-(ve / .012) ** 2) * (1 - ss(S_, .30, .36))
nrm = np.stack([np.cos(A) / .25, np.sin(A) / .18], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
x, y = x0 * wid + nrm[..., 0] * fold, y0 * wid * 1.05 + nrm[..., 1] * fold
blow = S_ ** 1.8
x = x - .060 * blow - .050 * blow * np.clip(-np.cos(A), 0, 1)
y = y - .035 * blow * np.clip(-np.sin(A), 0, 1)
Z = Z + .016 * blow * np.cos(A * 2 + 2.6) + .010 * blow * f1
V = np.stack([x, y, Z], -1).reshape(-1, 3)
sk = bl.mesh(sc, "skirt", V, bl.grid(nu, nv, wrap_v=True), coat)
so = sk.modifiers.new("s", "SOLIDIFY")
so.thickness, so.offset = .006, 0
for s in (-1, 1):
    P = np.array([(s * .085, .0, 1.00), (s * .095, .0, .80), (s * .098, .012 * s, .52), (s * .10, .02 * s, .30), (s * .103, .02 * s, .06)])
    t = np.linspace(0, 1, 160)
    Q = np.stack([np.interp(t, np.linspace(0, 1, 5), P[:, i]) for i in range(3)], 1)
    o = bl.tube(sc, "leg", Q, .082 - .012 * t + .004 * np.sin(t * 44 + s) * ss(t, .6, 1) + .003 * np.sin(t * 23) * ss(t, .5, 1), trs, 60)
# vent: a slit with one side lying over the other, from the knee down
# (drawn by a strip of stuff that lies on the skirt)
# ------------------------------------------------------------ half belt with two buttons
a = np.linspace(-np.pi / 2 - .95, -np.pi / 2 + .95, 120)
bz = np.linspace(-1, 1, 9)
V = []
for t in bz:
    x, y, _ = up(np.full_like(a, 1.112), a, 0)
    k = 1.045 + .012 * (1 - t ** 4)
    V.append(np.stack([x * k, y * k, 1.112 + t * .026 + 0 * a], 1))
b = bl.mesh(sc, "belt", np.concatenate(V), bl.grid(9, 120)[:, ::-1], coat)
so = b.modifiers.new("s", "SOLIDIFY")
so.thickness, so.offset = .006, -1
for t in (-.74, .74):
    x, y, _ = up(np.array([1.112]), np.array([-np.pi / 2 + t]), 0)
    d = np.array([x[0], y[0], 0]) / np.hypot(x[0], y[0])
    o = bl.lathe(sc, "button", [(0, .0065), (.004, .0055), (.009, .006), (.0125, .0072), (.0145, .005), (.0145, 0)][::-1], horn, 40)
    o.rotation_mode = "QUATERNION"
    from mathutils import Vector
    o.rotation_quaternion = Vector(d).to_track_quat("Z", "Y")
    o.location = (x[0] * 1.062, y[0] * 1.062, 1.112)
# ------------------------------------------------------------ sleeves, hands in the pockets
from signs.moth_kit import catmull, resample
for s in (-1, 1):
    P = resample(catmull(np.array([(s * .130, .0, 1.424), (s * .192, -.008, 1.386), (s * .240, -.024, 1.285), (s * .272, -.034, 1.165), (s * .274, .010, 1.060), (s * .250, .095, .985), (s * .215, .14, .955)]), 20), 200)
    q = np.linspace(0, 1, 200)
    rad = np.interp(q, [0, .08, .25, .5, .62, .8, 1], [.040, .070, .074, .066, .068, .060, .054])
    o = bl.tube(sc, "sleeve", P, rad, coat, 72)
    n = len(o.data.vertices)
    V = np.empty(n * 3, "f4")
    o.data.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    i = np.minimum(np.arange(n) // 72, 199)
    an = (np.arange(n) % 72) / 72 * 2 * np.pi
    d = V - P[i]
    L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    d /= L
    ins = np.clip(-d[:, 0] * s, -.2, 1) * .7 + .3                                  # folds are deep on the inner side of the elbow
    w = 0
    for c0, wd_, h, ph in ((.44, .013, .010, .5), (.50, .012, .012, 1.6), (.555, .012, .012, 2.7), (.61, .013, .010, 3.9), (.30, .018, .006, 5.0), (.17, .016, .006, .9), (.73, .014, .006, 2.0)):
        t = q[i] - c0 - .028 * np.sin(an + ph)
        w = w + h * np.exp(-(t / wd_) ** 2) - .7 * h * np.exp(-((t - 1.6 * wd_) / wd_) ** 2)
    V = V + d * (w * ins)[:, None]
    o.data.vertices.foreach_set("co", V.ravel())
    o.data.update()
# collar, turned up
a = np.linspace(-np.pi - .95, .95, 200)
V = []
for t in np.linspace(0, 1, 26):
    k = .100 + .030 * t ** 1.5 - .008 * np.sin(np.pi * t)
    zz = 1.500 + .118 * t - .020 * np.cos(a + np.pi / 2) ** 2 * (1 - t) + .008 * np.sin(a * 3 + 1) * t
    V.append(np.stack([k * 1.10 * np.cos(a), .012 + k * 1.02 * np.sin(a), zz], 1))
co = bl.mesh(sc, "collar", np.concatenate(V), bl.grid(26, 200)[:, ::-1], coat)
so = co.modifiers.new("s", "SOLIDIFY")
so.thickness, so.offset = .007, 0
b_ = co.modifiers.new("b", "BEVEL")
b_.width, b_.segments, b_.limit_method = .002, 3, "ANGLE"
# neck, head, hair
bl.tube(sc, "neck", [(0, .01, 1.48), (0, .016, 1.60), (0, .025, 1.68)], .056, skin, 40)
h = bl.lathe(sc, "head", [(0.001, -.118), (.05, -.108), (.080, -.07), (.090, -.02), (.090, .03), (.075, .08), (.04, .108), (.001, .115)], skin, 60)
h.scale, h.location = (.88, 1.08, 1.0), (0, .028, 1.725)
n = int(26000 * K)
a, z = r.uniform(-np.pi, 0, n), r.uniform(-.105, .06, n)
rr = np.interp(z, [-.118, -.108, -.07, -.02, .03, .08], [.0, .05, .080, .090, .090, .075])
R0 = np.stack([rr * np.cos(a) * .88, .028 + rr * np.sin(a) * 1.08, 1.725 + z], 1)
N_ = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
ln = r.uniform(.05, .10, n)[:, None]
C = np.stack([R0, R0 + N_ * .010 + ln * np.array([0, 0, -.4]), R0 + N_ * .012 + ln * np.array([0, 0, -.8]) + r.normal(0, .004, (n, 3)), R0 + N_ * .004 + ln * np.array([-.04, 0, -1.1]) + r.normal(0, .007, (n, 3))], 1)
c = np.array([[.030, .016, .009]]) * r.uniform(.6, 1.7, (n, 1))
hm, g = bl.mat("hair")
hn = g.n("ShaderNodeBsdfHairPrincipled")
try:
    hn.parametrization = "COLOR"
except Exception:
    pass
g.put(hn.inputs["Color"], g.attr("tip"))
g.out(bl.S(g, hn.outputs[0]), haze=False)
hair("hair", C.astype("f4"), np.array([1, 1, .8, .3]) * .00006 / K ** .5, hm, dict(base=c, tip=c))
# hat: wide, soft brim
nv = 240
a = np.linspace(0, 2 * np.pi, nv, endpoint=False)
pr = [(.001, .152), (.030, .156), (.058, .158), (.074, .150), (.084, .130), (.091, .090), (.0965, .045), (.0995, .012), (.103, .003), (.115, -.001), (.145, -.004), (.175, -.006), (.196, -.004), (.199, -.001), (.196, .002), (.175, .000), (.145, .002), (.115, .005)]
pr = np.array(pr)
V = []
for rad, z in pr:
    out = np.clip((rad - .105) / .09, 0, 1) if z < .02 else 0
    crease = .030 * np.exp(-(np.cos(a) / .35) ** 2) * (z > .12) * (1 if rad < .07 else .3)
    V.append(np.stack([rad * np.cos(a) * .97, rad * np.sin(a) * 1.12, z - crease - out * (.022 * np.sin(a + .4) ** 2 * (np.sin(a) < 0) + .010 * np.sin(2 * a + 1)) + out * .012 * np.cos(2 * a)], 1))
ht = bl.mesh(sc, "hat", np.concatenate(V), bl.grid(len(pr), nv, wrap_v=True)[:, ::-1], felt)
ht.location, ht.rotation_euler = (0, .03, 1.752), (np.radians(-4), np.radians(2.5), 0)
bd = bl.lathe(sc, "band", [(.0985, .008), (.1005, .010), (.0975, .046), (.0955, .047)], band, 200)
bd.scale, bd.location, bd.rotation_euler = (.985, 1.135, 1), (0, .03, 1.753), (np.radians(-4), np.radians(2.5), 0)
# boots
for s in (-1, 1):
    bl.tube(sc, "boot", [(s * .102, .022 * s, .16), (s * .103, .020 * s, .10), (s * .106, .004 + .008 * s, .045), (s * .106, .004 + .008 * s, .015)], [.050, .050, .055, .052], lea, 40)
    b = bl.box(sc, "foot", (.088, .27, .055), lea, .024, 6, loc=(s * .108, .091 + .008 * s, .045))
    bl.box(sc, "heel", (.070, .062, .034), lea, .006, 3, loc=(s * .106, -.012 + .008 * s, .017))
# ------------------------------------------------------------ scarf: once round the neck, the long end flies to the left
a = np.linspace(-np.pi, np.pi, 160, endpoint=False)
for j, (z0, k) in enumerate(((1.585, .128), (1.545, .140))):
    V = []
    m = 30
    for t in np.linspace(0, 2 * np.pi, m, endpoint=False):
        rr = k + .026 * np.cos(t) + .006 * np.sin(a * 5 + j + t) + .004 * np.sin(a * 13 + 3 * j + 2 * t)
        V.append(np.stack([rr * np.cos(a) * 1.04, .012 + rr * np.sin(a), z0 + .034 * np.sin(t) + .012 * np.sin(a * 2 + j * 2) + .004 * np.sin(7 * a + t * 2)], 1))
    bl.mesh(sc, "wrap", np.concatenate(V), bl.grid(m, 160, wrap_u=True, wrap_v=True), scarf)
nl, nw = (300, 40) if bl.FAST else (700, 80)
u, w = np.meshgrid(np.linspace(0, 1, nl), np.linspace(-1, 1, nw), indexing="ij")
Lx = 1.55
sx = -.05 - Lx * u
sz = 1.565 + .10 * u - .42 * u ** 2 + .060 * np.sin(u * 8.5 + .4) * (.2 + u) + .018 * np.sin(u * 19 + 1)
sy = -.135 - .05 * u + .075 * np.sin(u * 7.2 + 1.1) * (.15 + u)
wide = (.055 + .060 * ss(u, 0, .35)) * (1 - .06 * np.sin(u * 23))
tw = .35 * np.sin(u * 5.0 + .5) - .15
crump = .012 * np.sin(w * 7 + u * 9) * (1 - u * .6) + .006 * np.sin(w * 13 - u * 15 + 1)
V = np.stack([sx + .03 * w * np.sin(u * 6), sy + w * wide * np.sin(tw) + crump, sz + w * wide * np.cos(tw)], -1).reshape(-1, 3)
e = bl.mesh(sc, "scarf end", V, bl.grid(nl, nw), scarf)
so = e.modifiers.new("s", "SOLIDIFY")
so.thickness, so.offset = .006, 0
n = 90
pw = np.linspace(-1, 1, n)
E0 = V.reshape(nl, nw, 3)
end = np.stack([np.interp(pw, np.linspace(-1, 1, nw), E0[-1, :, i]) for i in range(3)], 1)
d = E0[-1].mean(0) - E0[-6].mean(0)
d /= np.linalg.norm(d)
for i in range(n):
    q = np.linspace(0, 1, 8)[:, None]
    l = r.uniform(.07, .095)
    j = r.normal(0, .010, 3)
    bl.tube(sc, "fringe", end[i] + d * q * l + j * q ** 2 + np.array([0, 0, -.018]) * q ** 2, np.linspace(.0022, .0014, 8), scarf, 6)
bpy.context.view_layer.update()
# ------------------------------------------------------------ nap
C1 = np.array(CAMEL).mean(0) * 1.45
for o in list(sc.objects):
    b = o.name.split(".")[0]
    if b in ("upper", "skirt", "sleeve", "collar", "belt"):
        nap(o, dict(upper=90000, skirt=170000, sleeve=45000, collar=16000, belt=7000)[b], .0042, C1, rad=.000055, name="nap " + b)
    if b in ("wrap", "scarf end"):
        nap(o, 60000, .008, (.62, .030, .020), (-.6, 0, -.6), .00006, 1.0, "fuzz " + b)
    if b == "hat":
        nap(o, 30000, .002, (.085, .05, .034), (.4, 0, -.2), .00005, .6, "nap hat")
# ------------------------------------------------------------ white room, light from the left like a window, shadow on the ground
fl, g = bl.mat("ground")
g.out(g.principled(color=(.88, .81, .70), rough=.8), haze=False)
q = np.linspace(0, 1, 60)
yz = np.concatenate([[(-30, 0), (3.0, 0)], np.stack([3.0 + 3.5 * np.sin(q * np.pi / 2), 3.5 - 3.5 * np.cos(q * np.pi / 2)], 1)[1:], [(6.5, 30)]])      # paper sweep: no line between floor and wall
V = np.concatenate([np.c_[np.full(len(yz), s * 40.0), yz] for s in (-1, 1)])
bl.mesh(sc, "sweep", V, bl.grid(2, len(yz)), fl)
bl.area(sc, (-5.2, -3.6, 4.2), (0, 0, 1.0), 2.2, 2.8, 680, (1, .93, .84))
bl.area(sc, (4.5, 1.5, 3.0), (0, 0, 1.2), .8, 2.6, 150, (1, .95, .9))
bl.area(sc, (0, 2.2, 5.5), (0, 6.5, 1.5), 9, 1.5, 1050, (1, .95, .88))
sc.world.node_tree.nodes["Background"].inputs[1].default_value = .34
# the sign is 14 : 9. The person stands right of the middle
bl.cam(sc, (0, -11.5, 1.12), (0, 0, .985), 118, f=8, sx=-.155)
W = 2560
bl.shoot(sc, "coat", (W, int(W * 9 / 14)), 256, False, .01)
