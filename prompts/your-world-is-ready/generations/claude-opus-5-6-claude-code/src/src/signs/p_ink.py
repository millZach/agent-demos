"""INK: a cuttlefish as a steel engraving. Blender only measures it: for every point of the picture the light on the body, the direction of the lines
(a number that runs round and along every part) and which part it is. art_ink.py turns that into engraved lines.
    ./W -m 3 -t 4 src/signs/p_ink.py [fast]   Units: the animal is 10 long, head to the left (-x)."""
import bpy
import numpy as np

from signs import bl
from signs.fx import fbm, ss
from signs.moth_kit import catmull, resample

r = np.random.default_rng(21)
sc = bl.start((0, 0, 0), 0)
F = bl.FAST


def ink(name, tone=1.0):
    """light as red, line number as green, part as blue"""
    m, g = bl.mat(name)
    n = g.normal
    L = g.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.put(L.inputs[0], n)
    v = np.array([-.55, -.62, .60])
    L.inputs[1].default_value = v / np.linalg.norm(v)
    d = bl.S(g, L.outputs["Value"])
    ao = g.n("ShaderNodeAmbientOcclusion", samples=16)
    ao.inputs["Distance"].default_value = 1.4
    lit = (d * .5 + .5) * (bl.S(g, ao.outputs["AO"]) ** 1.2)
    k = g.n("ShaderNodeCombineColor")
    g.put(k.inputs[0], lit * g.attr("dark", "Fac"))
    g.put(k.inputs[1], g.attr("line", "Fac"))
    g.put(k.inputs[2], g.attr("part", "Fac"))
    g.out(g.emit(bl.S(g, k.outputs[0]), 1.0), haze=False)
    return m


M = ink("ink")
np_ = [0]


def part():
    np_[0] += 1
    return .05 + (np_[0] % 17) * .055


def loft(name, C, a, b, up, n=220, m=160, lines=60, dark=None, e=2.0, skew=0.0):
    """C line in the middle, a half width, b half height. The lines run round the body and lean a little"""
    C, a, b = np.asarray(C, float), np.asarray(a, float), np.asarray(b, float)
    q = resample(catmull(np.column_stack([C, a, b]), 20), n)
    C, a, b = q[:, :3], q[:, 3], q[:, 4]
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    S_ = np.cross(T, np.asarray(up, float))
    S_ /= np.linalg.norm(S_, axis=1, keepdims=True)
    U = np.cross(S_, T)
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    co, si = np.cos(t), np.sin(t)
    f1, f2 = np.sign(co) * np.abs(co) ** (2 / e), np.sign(si) * np.abs(si) ** (2 / e)
    V = C[:, None] + (a[:, None] * f1)[..., None] * S_[:, None] + (b[:, None] * f2)[..., None] * U[:, None]
    s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(C, axis=0), axis=1)])
    ln = s[:, None] + skew * a[:, None] * f1 + .16 * b[:, None] * f2
    d = np.ones((n, m)) if dark is None else dark(np.linspace(0, 1, n)[:, None], t[None])
    p = part()
    o = bl.mesh(sc, name, V.reshape(-1, 3), bl.grid(n, m, wrap_v=True), M, attrs=dict(line=(ln * np.ones((n, m))).ravel(), part=np.full(n * m, p), dark=(d * np.ones((n, m))).ravel()))
    return o, C, a, b, S_, U


# mantle: seen a little from above and the side. Zebra marks like a male in winter dress
def zebra(s, t):
    w = np.sin(s * 34 + 1.6 * np.sin(t * 2 + s * 5) + 1.1 * np.sin(t * 3.0 - s * 9 + 1))
    back = ss(np.sin(t), -.15, .35)
    return 1 - .66 * ss(w, .05, .45) * back * ss(s, .02, .1) * (1 - ss(s, .93, 1))


up = (0, -.45, 1)
o, C, a, b, Sx, U = loft("mantle", [(-.6, 0, .10), (.2, 0, .22), (1.4, 0, .30), (2.8, 0, .25), (4.1, 0, .10), (5.0, 0, -.05), (5.35, 0, -.12)],
                         [1.05, 1.42, 1.62, 1.52, 1.08, .48, .06], [.72, .88, .95, .86, .58, .26, .04], up, 500, 320, dark=zebra, e=2.2, skew=.28)
# fin: a long skirt that ripples down both sides
for sd in (-1, 1):
    n, m = 900, 60
    i = np.linspace(8, len(C) - 6, n)
    c = np.stack([np.interp(i, np.arange(len(C)), C[:, k]) for k in range(3)], 1)
    A = np.interp(i, np.arange(len(C)), a)
    s_ = np.stack([np.interp(i, np.arange(len(C)), Sx[:, k]) for k in range(3)], 1)
    u_ = np.stack([np.interp(i, np.arange(len(C)), U[:, k]) for k in range(3)], 1)
    q = np.linspace(0, 1, n)
    v = np.linspace(0, 1, m)
    wid = .50 * np.sin(np.pi * np.clip(q * .96 + .03, 0, 1)) ** .5
    ph = q * 46 + 1.5 * np.sin(q * 7)
    P = c[:, None] + (sd * (A * .985)[:, None] + sd * wid[:, None] * v[None])[..., None] * s_[:, None] + ((.17 * np.sin(ph)[:, None] * v[None] ** 1.4 - .10 * v[None]))[..., None] * u_[:, None]
    ln = np.repeat(q[:, None] * 6.2, m, 1) + .05 * v[None]
    bl.mesh(sc, "fin", P.reshape(-1, 3), bl.grid(n, m), M, attrs=dict(line=ln.ravel(), part=np.full(n * m, part()), dark=np.full(n * m, .97)))
# head
loft("head", [(-.45, 0, .12), (-1.0, 0, .16), (-1.6, 0, .12), (-2.1, 0, .02), (-2.45, 0, -.10)], [.80, 1.00, .98, .76, .50], [.60, .70, .68, .52, .36], up, 260, 260, skew=-.2,
     dark=lambda s, t: 1 - .45 * ss(np.sin(s * 19 + 2 * np.sin(t * 2)), .2, .6) * ss(np.sin(t), .1, .5))
# eyes: lid bulge, ball, W-shaped pupil
def ball(c, R, nrm, name, dark, k=1.0, sq=1.0):
    n, m = 120, 160
    th, ph = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, m, endpoint=False), indexing="ij")
    w = np.asarray(nrm, float) / np.linalg.norm(nrm)
    x = np.cross((0, 0, 1), w)
    x /= np.linalg.norm(x)
    y = np.cross(w, x)
    X, Y, Z = np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)
    V = np.asarray(c) + R * (X[..., None] * x + sq * Y[..., None] * y + k * Z[..., None] * w)
    d = dark(X, Y, Z) if callable(dark) else np.full(X.shape, dark)
    ln = np.hypot(X, Y) * R + .02 * np.sin(ph * 3)
    bl.mesh(sc, name, V.reshape(-1, 3), bl.grid(n, m, wrap_v=True), M, attrs=dict(line=(ln * 1.0).ravel(), part=np.full(n * m, part()), dark=d.ravel()))


def pupil(X, Y, Z):
    w = Y + .10 - .20 * np.cos(X * 9.0) * (np.abs(X) < .62) + .55 * X ** 2
    p = ss(.115 - np.abs(w), -.02, .02) * (np.abs(X) < .62) * (Z > 0)
    iris = ss(np.hypot(X, Y), .80, .92)
    return np.where(p > .5, .0, 1.15 - .5 * iris)


ball((-1.62, -.80, .30), .50, (-.18, -.93, .35), "lid", 1.0, .75, .86)
ball((-1.645, -.93, .345), .385, (-.18, -.93, .35), "eye", pupil, .85, .80)
# eight arms and two long tentacles, all curling
def arm(P, r0, dark=.98, name="arm", tip=.03, n=420):
    P = np.asarray(P, float)
    k = len(P)
    q = np.linspace(0, 1, k)
    rad = r0 * (1 - q) ** .75 + tip
    o, C, a, b, S_, U = loft(name, P, rad, rad * .92, (0, -.45, 1), n, 64, dark=lambda s, t: dark - .34 * ss(np.sin(s * 40 + np.sin(t * 2)), .3, .7) * ss(np.sin(t), .0, .5), skew=.1)
    return C, a, S_, U


ARMS = [
    [(-2.2, -.30, .16), (-3.1, -.42, .55), (-4.0, -.50, 1.05), (-4.75, -.55, 1.62), (-5.0, -.60, 2.20), (-4.62, -.65, 2.52), (-4.25, -.68, 2.30), (-4.38, -.70, 2.02)],
    [(-2.25, .20, .20), (-3.2, .30, .80), (-3.9, .35, 1.55), (-4.05, .40, 2.35), (-3.60, .42, 2.85), (-3.15, .42, 2.62), (-3.30, .42, 2.28)],
    [(-2.3, -.42, .02), (-3.4, -.62, .15), (-4.5, -.75, .30), (-5.5, -.85, .18), (-6.05, -.9, -.32), (-5.72, -.95, -.75), (-5.30, -.95, -.55), (-5.45, -.95, -.28)],
    [(-2.3, -.45, -.12), (-3.3, -.70, -.28), (-4.3, -.90, -.62), (-5.0, -1.0, -1.25), (-4.95, -1.1, -1.92), (-4.42, -1.1, -2.12), (-4.12, -1.1, -1.78), (-4.38, -1.1, -1.55)],
    [(-2.2, -.38, -.22), (-2.95, -.72, -.62), (-3.5, -.95, -1.20), (-3.62, -1.1, -1.95), (-3.15, -1.15, -2.42), (-2.70, -1.15, -2.18), (-2.88, -1.15, -1.86)],
    [(-2.2, .30, -.10), (-3.4, .60, -.05), (-4.6, .8, .52), (-5.6, .85, 1.02), (-6.25, .85, 1.00), (-6.32, .85, .60), (-5.95, .85, .55)]]
for i, P in enumerate(ARMS):
    C_, a_, S__, U_ = arm(P, .30 - .015 * i)
    if i in (0, 2, 3, 4):                                                    # suckers on the inner side
        for j in range(26):
            k = int(40 + j * 13.5)
            if k >= len(C_) - 6:
                break
            c = C_[k] - U_[k] * a_[k] * .86 - np.array([0, 1, 0]) * a_[k] * .42
            ball(c, a_[k] * .30, (0, -.75, -.6), "sucker", lambda X, Y, Z: np.where(np.hypot(X, Y) < .45, .35, 1.1), .5)
arm([(-2.3, -.5, -.05), (-3.6, -.95, -.80), (-4.6, -1.2, -2.05), (-6.0, -1.3, -2.60), (-7.2, -1.3, -2.10), (-7.75, -1.3, -1.30)], .115, name="tentacle", tip=.05)
arm([(-7.68, -1.3, -1.45), (-7.90, -1.3, -1.02), (-7.86, -1.3, -.55), (-7.60, -1.3, -.22)], .21, name="club", tip=.05, n=160)
arm([(-2.3, .3, .1), (-3.5, .5, 1.2), (-5.0, .6, 2.2), (-6.4, .6, 2.45), (-7.3, .6, 1.95)], .105, name="tentacle", tip=.05)
arm([(-7.2, .6, 2.05), (-7.55, .6, 1.68), (-7.62, .6, 1.20), (-7.42, .6, .85)], .20, name="club", tip=.05, n=160)
sc.view_settings.view_transform = "Raw"
c = bl.cam(sc, (-1.15, -30, 6.5), (-1.15, 0, .05), 60)
c.data.type, c.data.ortho_scale = "ORTHO", 14.6
sc.cycles.pixel_filter_type = "BOX"
sc.cycles.filter_width = .5
# no softening between the parts: line numbers must not be mixed, so one sample group and no denoiser, drawn at double size
bl.shoot(sc, "ink", (3400, 1700), 16, True, 0.0, denoise=False)
