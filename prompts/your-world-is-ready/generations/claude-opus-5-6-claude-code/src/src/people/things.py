"""Carts, bike, dog: what stands or rolls and is neither person nor car. add(sc, t, q)"""
import math

import bpy
import numpy as np

from common import film, move, plan
from people import stuff
from people.body import Prims, compact, fld, nets
from people.cars import cloud, collect, letters, simple
from people.props import box, canopy, lathe, ring, tube
from people.stuff import N, mat

_c = {}


def real(t):
    return t - film.END if t > 20 else t


def obj(sc, me, loc=(0, 0, 0), yaw=0.0, scale=1.0, parent=None):
    o = bpy.data.objects.new(me.name, me)
    o.location, o.rotation_euler = loc, (0, 0, yaw)
    o.scale = (scale,) * 3
    o.parent = parent
    sc.collection.objects.link(o)
    return o


class Kit:
    """collects pieces with colour and material kind of stuff.mat"""

    def __init__(self):
        self.p = []

    def __call__(self, vq, kind, col, uv=None):
        self.p.append((np.asarray(vq[0], float), np.asarray(vq[1]), kind, col, uv))
        return self

    def mesh(self, name):
        kinds = sorted({p[2] for p in self.p})
        V, Q, M, C, U, at = [], [], [], [], [], 0
        for v, q, k, c, uv in self.p:
            c = np.asarray(c, float)
            c = np.broadcast_to(c, (len(v), 3)) if c.ndim == 1 else c
            V.append(v); Q.append(q + at); M.append(np.full(len(q), kinds.index(k))); C.append(np.concatenate([c, np.zeros((len(v), 1))], 1))
            U.append(np.zeros((len(v), 3)) if uv is None else np.concatenate([uv, np.zeros((len(v), 1))], 1)); at += len(v)
        V = np.concatenate(V)
        return stuff.mesh(name, V, np.concatenate(Q), [special(k) for k in kinds], np.concatenate(M), dict(col=("FLOAT_COLOR", np.concatenate(C)), rest=("FLOAT_VECTOR", V), uv2=("FLOAT_VECTOR", np.concatenate(U))))


def special(k):
    if k == "bulb":
        return simple("bulb", (1, .8, .5), .3, 0, (1.0, .66, .30, 9.0))
    if k == "steel":
        if "steel" not in _c:
            g = N("STEEL")
            r = g.attr("rest").outputs["Vector"]
            n = g.noise(r, 9, 5)
            f = g.noise(r, 220, 2)
            p = g.n("BsdfPrincipled", None, Base_Color=(.52, .52, .53, 1), Metallic=1.0, Roughness=g.math("ADD", .20, g.math("MULTIPLY", n, .22)), Normal=g.n("Bump", None, Strength=.5, Distance=.002, Height=g.math("ADD", n, g.math("MULTIPLY", f, .06))).outputs[0])
            _c["steel"] = g.done(p.outputs[0])
        return _c["steel"]
    if k == "pane":
        if "pane" not in _c:
            g = N("PANE")
            _c["pane"] = g.done(g.n("MixShader", None, Fac=g.math("ADD", .03, g.math("MULTIPLY", g.n("Fresnel", None, IOR=1.5).outputs[0], .9)), i1=g.n("BsdfTransparent", None, Color=(.94, .96, .95, 1)).outputs[0], i2=g.n("BsdfGlossy", None, Roughness=.03).outputs[0]).outputs[0])
        return _c["pane"]
    if k == "lit":                                                 # printed board with a lamp behind
        if "lit" not in _c:
            g = N("LIT")
            c = g.attr("col").outputs["Color"]
            m = g.done(g.n("Emission", None, Color=c, Strength=1.1).outputs[0])
            m.cycles.emission_sampling = "NONE"
            _c["lit"] = m
        return _c["lit"]
    if k == "lacquer":
        if "lacquer" not in _c:
            g = N("LACQUER")
            c = g.attr("col").outputs["Color"]
            r = g.attr("rest").outputs["Vector"]
            n = g.noise(r, 40, 4)
            _c["lacquer"] = g.done(g.n("BsdfPrincipled", None, Base_Color=c, Roughness=g.math("ADD", .16, g.math("MULTIPLY", n, .14)), Coat_Weight=.6, Coat_Roughness=.08).outputs[0])
        return _c["lacquer"]
    return mat(k)


# ---------------------------------------------------------------- wooden dolls
DOLLS = [dict(scarf=(.42, .025, .02), dress=(.50, .30, .03), apron=(.62, .58, .48), hair=(.05, .025, .012)), dict(scarf=(.02, .10, .24), dress=(.36, .03, .03), apron=(.60, .56, .46), hair=(.25, .14, .05)),
         dict(scarf=(.55, .32, .02), dress=(.03, .16, .10), apron=(.62, .58, .5), hair=(.02, .012, .01)), dict(scarf=(.03, .17, .11), dress=(.44, .06, .05), apron=(.60, .5, .2), hair=(.12, .05, .02)),
         dict(scarf=(.24, .04, .12), dress=(.04, .06, .18), apron=(.62, .55, .5), hair=(.06, .03, .015)), dict(scarf=(.014, .014, .016), dress=(.45, .03, .025), apron=(.58, .42, .06), hair=(.03, .016, .01))]


def doll(k):
    """1 high; painted: scarf with a face, apron with flowers, belly seam where it opens"""
    n, m = 60, 70
    zs = np.linspace(0, 1, m)
    r = np.interp(zs, [0, .02, .08, .20, .32, .45, .56, .63, .70, .78, .86, .93, .975, 1.0], [.205, .225, .250, .285, .300, .285, .245, .215, .212, .222, .212, .165, .095, 0])
    k_ = np.array([.25, .5, .25])
    for _ in range(4):
        r[1:-1] = np.convolve(r, k_, "valid")
    V, Q = lathe(np.stack([r, zs], 1), n)
    a = np.arctan2(V[:, 0], -V[:, 1])                                 # 0 = front, which looks along -Y
    z = V[:, 2]
    x = a * np.interp(z, zs, r)
    d = DOLLS[k % len(DOLLS)]
    c = np.tile(np.array(d["scarf"]), (len(V), 1))
    c[z < .60] = d["dress"]
    face = (x / .115) ** 2 + ((z - .775) / .105) ** 2
    c[face < 1.18] = d["hair"]
    c[(face < 1.0) & ~((z > .82) & (np.abs(x) < .1) & (z - .775 > .105 - np.abs(x) * .55))] = (.60, .42, .29)
    for s in (-1, 1):
        c[((x - s * .042) / .013) ** 2 + ((z - .785) / .009) ** 2 < 1] = (.01, .01, .012)
        c[((x - s * .058) / .020) ** 2 + ((z - .745) / .016) ** 2 < 1] = (.58, .20, .15)
        c[(np.abs(x - s * .042) < .022) & (np.abs(z - .812 + 6 * (x - s * .042) ** 2) < .005)] = (.03, .018, .012)
    c[(x / .016) ** 2 + ((z - .728) / .008) ** 2 < 1] = (.45, .02, .02)
    ap = (np.abs(a) < .95 - .4 * np.clip((z - .4) / .2, 0, 1)) & (z < .56) & (z > .07)
    c[ap] = d["apron"]
    rng = np.random.default_rng(k)
    for fx, fz, fr in ((0, .33, .062), (-.12, .22, .042), (.13, .24, .044), (-.09, .43, .034), (.10, .44, .034), (.02, .15, .036)):
        q, w = np.hypot(x - fx, z - fz), np.arctan2(z - fz, x - fx)
        c[(q < fr * (.72 + .28 * np.cos(5 * w + k))) & (z < .58)] = d["scarf"] if fr > .05 else np.array(d["dress"]) * .9 + .06
        c[(q < fr * .30)] = (.60, .40, .05)
        l = (np.abs(np.hypot(x - fx - fr, z - fz + fr * .3) - fr * .5) < .008) & ap
        c[l] = (.03, .12, .04)
    c[np.abs(z - .505) < .006] *= .25
    c[z < .03] = (.05, .03, .02)
    c = c * (1 + rng.normal(0, .03, (len(V), 1)))
    return Kit()((V, Q), "lacquer", np.clip(c, 0, 1)).mesh(f"doll{k}")


def souvenirs(sc, t):
    x, y = plan.MARKS["souvenirs"]
    rng = np.random.default_rng(3)
    K = Kit()
    W, D = 2.3, .95
    wood, dark = (.16, .075, .03), (.05, .024, .012)
    for i in range(4):                                                # steps, lowest in front
        z0 = .86 + i * .155
        y0 = -D / 2 + i * .20
        K(box((-W / 2, y0, z0 - .025), (W / 2, y0 + .215, z0), .006, .03), "wood", np.array((.34, .04, .035)) if i % 2 else np.array((.30, .17, .07)))
        K(box((-W / 2, y0, z0 - .16 if i else z0 - .06), (W / 2, y0 + .018, z0 - .02), .004, .03), "wood", wood)
    K(box((-W / 2, -D / 2 + .02, .34), (W / 2, D / 2, .83), .012, .045), "wood", (.10, .20, .19))
    for i in range(5):
        K(box((-W / 2 + .10 + i * .44, -D / 2 + .004, .42), (-W / 2 + .47 + i * .44, -D / 2 + .024, .76), .008, .03), "wood", (.42, .34, .20))
    for s in (-1, 1):
        K(ring((s * (W / 2 - .12), .1, .28), .26, .022), "rubber", (.016, .016, .017))
        for j in range(8):
            a = j / 8 * 2 * np.pi
            K(tube([(s * (W / 2 - .12), .1, .28), (s * (W / 2 - .12), .1 + .25 * math.cos(a), .28 + .25 * math.sin(a))], .008, 6), "wood", (.34, .04, .035))
        for yy in (-D / 2 + .05, D / 2 - .04):
            K(tube([(s * (W / 2 - .03), yy, .80), (s * (W / 2 - .03), yy, 2.18 + (.16 if yy > 0 else 0))], .018, 8), "metal", (.35, .35, .36))
    n, m = 45, 12                                                     # striped awning with a scalloped edge, sags a little
    u, v = np.meshgrid(np.linspace(-1, 1, n * 2), np.linspace(0, 1, m))
    zz = 2.36 - .22 * v ** 1.2 - .03 * np.sin(np.pi * v) * (1 - np.abs(np.sin(u * np.pi * 1.5)) * .5)
    V = np.stack([u * (W / 2 + .12), D / 2 + .05 - v * (D + .32), zz], -1)
    edge = np.stack([V[-1, :, 0], V[-1, :, 1] - .004, V[-1, :, 2] - .11 - .035 * np.abs(np.sin(u[0] * np.pi * 7))], -1)
    V = np.concatenate([V, edge[None]])
    k = n * 2
    i, j = np.arange(m)[:, None], np.arange(k - 1)[None]
    q = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], -1).reshape(-1, 4)
    st = (np.floor((np.broadcast_to(u[0], (m + 1, k)).ravel() + 1) * 7).astype(int) % 2)[:, None]
    K((V.reshape(-1, 3), q), "canopy", np.where(st, (.58, .55, .47), (.36, .022, .02)))
    for i in range(9):                                                # bulbs on a wire under the front edge
        x0 = -W / 2 + .1 + i * (W - .2) / 8
        z0 = 2.02 - .05 * math.sin(math.pi * ((i * 1.0) % 1))
        V, Q = lathe([(0, -.045), (.018, -.035), (.024, -.018), (.017, .002), (.012, .012), (.012, .03), (0, .032)], 12)
        K((V + (x0, -D / 2 - .12, z0), Q), "bulb", (1, 1, 1))
        K(tube([(x0, -D / 2 - .12, z0 + .03), (x0, -D / 2 - .12, 2.12)], .003, 4), "plastic", (.01, .01, .01))
    me = K.mesh("souvenir_cart")
    root = obj(sc, me, (x, y, plan.KERB), math.radians(4))
    for i in range(3):
        l = bpy.data.lights.new("bulbs", "POINT"); l.energy, l.color, l.shadow_soft_size = 14, (1, .70, .38), .05
        o = bpy.data.objects.new("bulbs", l); o.parent = root; o.location = (-.8 + .8 * i, -D / 2 - .14, 1.93); sc.collection.objects.link(o)
    ms = [doll(k) for k in range(6)]
    for i in range(4):
        z0, y0 = .86 + i * .155, -D / 2 + i * .20 + .11
        big = (.095, .125, .155, .205)[i]
        xx = -W / 2 + .07
        fam = 0
        while xx < W / 2 - .06:
            if fam == 0:                                              # families: from large to small
                fam, h, kind = int(rng.integers(2, 6)), big * rng.uniform(.95, 1.12), int(rng.integers(6))
            o = obj(sc, ms[kind], (xx + h * .3, y0 + rng.normal(0, .012), z0), rng.normal(0, .22), h * rng.uniform(.98, 1.02), root)
            xx += h * .62 + rng.uniform(.004, .014)
            h = max(h * .80, .05)
            fam -= 1
            if fam == 0:
                xx += .018
    return root


def pretzels(sc, t):
    x, y = plan.MARKS["pretzel"]
    rng = np.random.default_rng(4)
    K = Kit()
    W, D = 1.55, .78
    K(box((-W / 2, -D / 2, .36), (W / 2, D / 2, 1.02), .015, .04), "steel", (.5, .5, .5))
    K(box((-W / 2 - .04, -D / 2 - .05, 1.02), (W / 2 + .04, D / 2 + .04, 1.05), .008, .035), "steel", (.5, .5, .5))
    for s in (-1, 1):
        K(ring((s * (W / 2 - .06), .06, .23), .205, .028), "rubber", (.016, .016, .017))
        V, Q = lathe([(0, -.02), (.17, -.02), (.19, 0), (.17, .02), (0, .02)], 26)
        K((np.stack([V[:, 2] + s * (W / 2 - .06), V[:, 0] + .06, V[:, 1] + .23], 1), Q), "metal", (.3, .3, .3))
        K(tube([(s * (W / 2 - .2), -D / 2 + .1, .36), (s * (W / 2 - .2), -D / 2 + .1, 0)], .02, 8), "metal", (.3, .3, .3))
    # glass case with pretzels on pegs
    for a, b, c, d in ((-.62, -.02, -.34, -.34), (-.62, -.02, .10, .10), (-.62, -.62, -.34, .10), (-.02, -.02, -.34, .10)):
        V = np.array([(a, c, 1.06), (b, d, 1.06), (b, d, 1.62), (a, c, 1.62)])
        K((V, np.array([[0, 1, 2, 3]])), "pane", (1, 1, 1))
    for a in (-.62, -.02):
        for c in (-.34, .10):
            K(tube([(a, c, 1.05), (a, c, 1.64)], .009, 6), "steel", (.5, .5, .5))
    K(box((-.65, -.37, 1.62), (.01, .13, 1.655), .008, .03), "steel", (.5, .5, .5))
    for i in range(5):
        for j in range(4):
            a = np.linspace(0, 2 * np.pi, 40)[:-1]
            P = np.stack([.052 * np.sin(a) * (1 + .5 * np.cos(2 * a)), .006 * np.sin(3 * a) + rng.normal(0, .004), .058 * np.cos(a) + .015 * np.cos(3 * a)], 1)
            K(tube(P + (-.55 + i * .118 + rng.normal(0, .006), -.24 + .06 * (j % 2), 1.14 + j * .125 + rng.normal(0, .006)), .0125, 7, closed=True), "bread", np.array((.26, .095, .024)) * rng.uniform(.7, 1.2))
    # hot part: hood, pans, tongs, ketchup bottles, napkins
    K(box((.10, -.30, 1.05), (.70, .22, 1.16), .015, .03), "steel", (.5, .5, .5))
    for i in range(3):
        V, Q = lathe([(0, 0), (.075, 0), (.085, .10), (.088, .105), (.080, .105), (.07, .03), (0, .03)], 22)
        K((V + (.20 + i * .19, -.06, 1.16), Q), "steel", (.5, .5, .5))
    for i, c in enumerate(((.40, .02, .015), (.55, .36, .02), (.05, .16, .05), (.40, .02, .015))):
        V, Q = lathe([(0, 0), (.026, 0), (.027, .12), (.018, .145), (.006, .165), (.004, .20), (0, .20)], 14)
        K((V + (.14 + i * .065, -.35, 1.05), Q), "plastic", c)
    # pictures of food on the front, lit
    for i, c in enumerate(((.50, .20, .06), (.55, .36, .08), (.46, .10, .05), (.20, .30, .12))):
        x0 = -W / 2 + .06 + i * .37
        V = np.array([(x0, -D / 2 - .004, .58), (x0 + .33, -D / 2 - .004, .58), (x0 + .33, -D / 2 - .004, .96), (x0, -D / 2 - .004, .96)])
        K((V, np.array([[0, 1, 2, 3]])), "lit", (.62, .58, .48))
        for q in range(3):
            a = np.linspace(0, 2 * np.pi, 26)[:-1]
            r = .055
            P = np.stack([r * np.sin(a) * (1 + .5 * np.cos(2 * a)) + x0 + .085 + .08 * q, np.full(25, -D / 2 - .008), r * np.cos(a) + .76 + .02 * (q % 2)], 1)
            K(tube(P, .012, 5, closed=True), "lit", np.array(c) * .9)
        V, Q = letters(("PRETZELS", "HOT NUTS", "SAUSAGE", "COLD DRINKS")[i], .042)
        K((np.stack([V[:, 0] + x0 + .165, np.full(len(V), -D / 2 - .007), V[:, 1] + .64], 1), Q), "lit", (.35, .03, .02))
    # umbrella of the cart: eight panels, two colours, low skirt
    V, Q, uv, tips, rise, ribs = canopy(1.18, .42, 8, 5)
    two = (np.floor(uv[:, 0]).astype(int) % 2)[:, None]
    c = np.where(two, (.60, .56, .46), (.025, .10, .26))
    K((V + (.05, -.05, 2.12), Q), "canopy", c, uv)
    m = 80
    e = V.reshape(-1, m, 3)[-1] + (.05, -.05, 2.12)
    lo = e - (0, 0, .15) + np.random.default_rng(1).normal(0, .004, (m, 3))
    q = np.stack([np.arange(m), (np.arange(m) + 1) % m, (np.arange(m) + 1) % m + m, np.arange(m) + m], 1)
    K((np.concatenate([e, lo]), q), "canopy", np.concatenate([c.reshape(-1, m, 3)[-1]] * 2))
    K(tube([(.05, -.05, 1.0), (.05, -.05, 2.56)], .018, 9), "metal", (.4, .4, .4))
    K(tube([(-.6, -.42, 1.95), (.6, -.42, 1.95)], .008, 5), "plastic", (.02, .02, .02))
    V, Q = lathe([(0, -.05), (.022, -.04), (.030, -.018), (.018, .012), (.014, .03), (0, .032)], 12)
    for i in range(4):
        K((V + (-.5 + i * .33, -.42, 1.91), Q), "bulb", (1, 1, 1))
    root = obj(sc, K.mesh("pretzel_cart"), (x, y, plan.KERB), math.radians(-6))
    for i in range(2):
        l = bpy.data.lights.new("cart", "POINT"); l.energy, l.color, l.shadow_soft_size = 16, (1, .74, .44), .06
        o = bpy.data.objects.new("cart", l); o.parent = root; o.location = (-.35 + .7 * i, -.44, 1.80); sc.collection.objects.link(o)
    steam(sc, root, (.38, -.05, 1.2), t)
    return root


def steam(sc, root, at, t):
    """hot steam: rises, leans with the air, breaks up"""
    V, Q = box((-.75, -.55, -.02), (1.15, .75, 2.1), .02, .25)
    me = stuff.mesh("steam", V, Q, [], np.zeros(len(Q)), {})
    g = N("STEAM")
    ob = g.n("TexCoord").outputs["Object"]
    s = g.n("SeparateXYZ", None, Vector=ob)
    z = s.outputs[2]
    lean = g.math("MULTIPLY", g.math("MULTIPLY", z, z), .13)
    off = g.n("CombineXYZ", None, X=g.math("MULTIPLY", lean, -1.0), Y=g.math("MULTIPLY", lean, -.35), Z=0.0)
    p0 = g.n("VectorMath", dict(operation="ADD"), i0=ob, i1=off.outputs[0]).outputs[0]
    sp = g.n("SeparateXYZ", None, Vector=p0)
    mv = g.n("CombineXYZ", None, X=0.0, Y=0.0, Z=-.75 * (t + 3))
    move.num(mv.inputs["Z"], "default_value", lambda t_: -.75 * (real(t_) + 3))
    nv = g.n("VectorMath", dict(operation="ADD"), i0=p0, i1=mv.outputs[0]).outputs[0]
    n0 = g.n("TexNoise", dict(noise_dimensions="4D"), Vector=nv, W=.12 * t, Scale=2.9, Detail=5, Roughness=.62, Distortion=.9)
    move.num(n0.inputs["W"], "default_value", lambda t_: .12 * real(t_))        # W is multiplied by Scale: more would boil
    n1 = n0.outputs[0]
    r = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", sp.outputs[0], sp.outputs[0]), g.math("MULTIPLY", sp.outputs[1], sp.outputs[1])))
    w = g.math("ADD", .10, g.math("MULTIPLY", z, .23))
    shape = g.ramp(g.math("DIVIDE", r, w), 1.5, .1)
    fade = g.math("MULTIPLY", g.ramp(z, 2.0, .45), g.ramp(z, -.02, .10))
    den = g.math("MULTIPLY", g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ADD", n1, g.math("MULTIPLY", g.math("SUBTRACT", shape, .7), .25)), .46, .72), shape), fade), 5.0)
    v = g.n("VolumePrincipled", None, Color=(.95, .96, 1, 1), Density=den, Anisotropy=.35)
    g.t.links.new(v.outputs[0], g.out.inputs[1])
    me.materials.append(g.m)
    o = obj(sc, me, at, 0, 1, root)
    return o


# ---------------------------------------------------------------- the delivery bike
def crank(t):
    return 2 * math.pi * ((t + 3) * 60 % 72) / 72


def pedal(s, t):
    a = crank(t) + (0 if s < 0 else math.pi)
    return s * .115, -.02 + .165 * math.cos(a), .29 - .165 * math.sin(a)


def bike(sc, x, y, z, head, t, v):
    K = Kit()
    blk, frame_ = (.012, .012, .013), (.02, .021, .024)
    R = .345
    for yy in (.60, -.55):
        pass
    A = lambda pts, r, c=frame_, m="metal", n=9: K(tube(pts, r, n), m, c)
    A([(0, -.24, .80), (0, -.02, .29)], .021); A([(0, -.02, .29), (0, .43, .70)], .027); A([(0, -.20, .70), (0, .42, .80)], .020); A([(0, .40, .86), (0, .455, .66)], .024)
    K(box((-.045, .06, .40), (.045, .20, .70), .02, .016), "plastic", blk)
    for s in (-1, 1):
        A([(s * .05, .46, .66), (s * .055, .60, R)], .016); A([(s * .012, -.02, .29), (s * .06, -.55, R)], .012); A([(s * .015, -.20, .70), (s * .06, -.55, R)], .010)
        A([(0, .39, .93), (s * .14, .40, .99), (s * .29, .32, 1.0)], .013, blk); K(tube([(s * .20, .355, .998), (s * .31, .31, 1.0)], .018, 9), "rubber", (.02, .02, .02))
        A([(s * .22, .36, 1.0), (s * .28, .42, .985)], .006, (.3, .3, .3))
        A([(s * .09, -.20, .76), (s * .10, -.62, .77), (s * .06, -.55, R)], .008, blk)
    A([(0, .39, .93), (0, .40, .84)], .018)
    K(box((-.075, -.33, .905), (.075, -.10, .955), .028, .014), "leather", blk); A([(0, -.24, .80), (0, -.245, .91)], .014, (.3, .3, .3))
    K(ring((.03, -.02, .29), .085, .006, n=30), "metal", (.25, .25, .25))
    for yy in (.60, -.55):                                              # mudguards
        a = np.linspace(.3, 2.5, 12) if yy < 0 else np.linspace(.6, 2.6, 12)
        P = np.stack([0 * a, yy + (R + .035) * np.cos(a), R + (R + .035) * np.sin(a)], 1)
        K(tube(P, .024, 7), "plastic", blk)
    # square bag on the carrier, silver strip, wet
    V, Q = box((-.23, -.86, .79), (.23, -.40, 1.25), .03, .022, soft=.004, seed=5, puff=.018)
    c = np.tile(np.array((.012, .16, .13)), (len(V), 1))
    c[np.abs(V[:, 2] - 1.16) < .015] = (.55, .56, .57)
    c[(np.abs(V[:, 2] - 1.22) < .008)] = (.004, .05, .04)
    K((V, Q), "nylon", c)
    for s, w in ((1, "NIGHT NOODLES"), (-1, "NIGHT NOODLES")):
        V, Q = letters(w, .062)
        K((np.stack([np.full(len(V), s * .2535), V[:, 0] * s - .63, V[:, 1] + 1.02], 1), Q), "plastic", (.60, .58, .50))
    V, Q = lathe([(0, 0), (.028, .002), (.034, .02), (.03, .05), (0, .055)], 14)
    K((np.stack([V[:, 0], .50 - V[:, 2] + .05, V[:, 1] + .87], 1), Q), "bulb", (1, 1, 1))
    root = obj(sc, K.mesh("bike"), (x, y, z), head - math.pi / 2)
    if "bw" not in _c:
        W = Kit()
        W(ring((0, 0, 0), R - .022, .022, n=52, k=9), "rubber", (.014, .014, .015)); W(ring((0, 0, 0), R - .050, .013, n=52), "metal", (.05, .05, .055))
        for i in range(18):
            a = i / 18 * 2 * np.pi
            W(tube([(.02 * (-1) ** i, .03 * math.cos(a), .03 * math.sin(a)), (0, (R - .05) * math.cos(a + .15), (R - .05) * math.sin(a + .15))], .0012, 4), "metal", (.4, .4, .4))
        W(tube([(-.05, 0, 0), (.05, 0, 0)], .045, 12), "metal", (.05, .05, .05))
        _c["bw"] = W.mesh("bikewheel")
    for yy in (.60, -.55):
        o = obj(sc, _c["bw"], (0, yy, R), 0, 1, root)
        o.rotation_euler = (-v * t / R, 0, 0)
    C_ = Kit()                                                          # the two cranks turn, the pedals stay level
    for s in (-1, 1):
        C_(tube([(s * .06, 0, 0), (s * .07, -s * .165, 0)], .011, 9), "metal", (.3, .3, .3))
    obj(sc, C_.mesh("crank"), (0, -.02, .29), 0, 1, root).rotation_euler = (-crank(t), 0, 0)
    for s in (-1, 1):
        D_ = Kit()
        D_(box((-.045, -.035, -.012), (.045, .035, .012), .006, .012), "plastic", blk)
        obj(sc, D_.mesh(f"pedal{s:+d}"), pedal(s, t), 0, 1, root)
    from people.cars import spot
    spot(sc, root, (0, .60, .86), 45, tilt=-9, ang=50, size=.02)
    red = simple("bikered", (.3, .01, .01), .2, 0, (1, .02, .01, 3.0))
    V, Q = box((-.03, -.885, .82), (.03, -.862, .85), .006, .006)
    obj(sc, stuff.mesh("bikered", V, Q, [red], np.zeros(len(Q)), {}), (0, 0, 0), 0, 1, root)
    return root


# ---------------------------------------------------------------- a dog
def dog(col=(.16, .085, .035), seed=0):
    """middle-sized dog, sits and looks up; coat as bumps and short tufts"""
    P = Prims()
    A = lambda a, b, r0, r1=None: P.add(0, a, b, r0, r1)
    A((0, -.13, .15), (0, .06, .38), (.105, .115), (.085, .100)); A((0, .06, .38), (0, .11, .52), (.070, .075), (.052, .056))
    A((0, .12, .55), (0, .145, .575), (.056, .060)); A((0, .17, .555), (0, .255, .545), (.034, .034), (.024, .024)); A((0, .262, .556), (0, .270, .556), .012)
    for s in (-1, 1):
        A((s * .045, .10, .30), (s * .050, .125, .02), (.038, .040), (.022, .022)); A((s * .050, .125, .02), (s * .050, .165, .016), .024)
        A((s * .085, -.13, .13), (s * .105, .02, .075), (.060, .070), (.036, .036)); A((s * .105, .02, .075), (s * .10, .08, .018), (.028, .024), .022)
        A((s * .052, .105, .600), (s * .078, .11, .535), (.012, .028), (.009, .022))
    A((0, -.22, .06), (.10, -.36, .035), .030, .016)
    f0 = fld(P, .018)
    rng = np.random.default_rng(seed)

    def f(X):
        return f0(X) - .005 * np.sin(X[:, 0] * 130 + 2 * np.sin(X[:, 2] * 70)) * np.sin(X[:, 1] * 120 + 1) * np.sin(X[:, 2] * 110) * np.clip((X[:, 2] - .04) / .05, 0, 1)
    V, Q = nets(f, (-.2, -.42, -.01), (.2, .32, .68), .0085, 2)
    c = np.tile(np.array(col), (len(V), 1)) * (1 + .4 * np.sin(V[:, 1:2] * 30 + V[:, 2:3] * 22) * .3)
    c[(V[:, 1] > .10) & (V[:, 2] < .42) & (np.abs(V[:, 0]) < .05)] = np.array(col) * 2.2
    c[V[:, 1] > .270] = (.01, .01, .01)
    for s in (-1, 1):
        c[np.linalg.norm(V - (s * .028, .188, .588), axis=1) < .0095] = (.008, .006, .005)
    K = Kit()
    K((V, Q), "fur", np.clip(c, 0, .8))
    a = np.linspace(0, 2 * np.pi, 21)[:-1]
    K(tube(np.stack([.066 * np.cos(a), .085 + .070 * np.sin(a), .455 + .02 * np.sin(a)], 1), .009, 6, closed=True), "leather", (.30, .02, .02))
    return K


ASIDE = .30                                                             # the rider keeps this much further from the people at the kerb than the lane says
SLOW = (3.25, 5.75, 1.2 / 6.5)                                          # and brakes softly for the two who cross the street at x = 23.5: from, to, what is left of the speed


def own(t):
    """the rider's own clock: place, wheels, cranks and legs all go by it, so that they slow down together"""
    a, b, k = SLOW
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return t + (k - 1) * ((b - a) * (u ** 3 - u ** 4 / 2) + max(t - b, 0.0))


def pace(t):
    a, b, k = SLOW
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return 1 + (k - 1) * (3 * u * u - 2 * u ** 3)


def lane_of(r, t):
    x, y, h = plan.lane(r["lane"], r["x_at_0"] + r["speed"] * own(t))
    return x, y + ASIDE, h


def ride(sc, r, x, y, h, t):
    """bicycle and rider from picture to picture"""
    from mathutils import Matrix
    from people import moving, person
    b = bike(sc, x, y, 0, h, own(t), r["speed"])
    R = .345

    def root(t_):
        x_, y_, h_ = lane_of(r, real(t_))
        return Matrix.Translation((x_, y_, 0)) @ Matrix.Rotation(h_ - math.pi / 2, 4, "Z")
    for o in list(b.children):
        L = o.matrix_basis.copy()
        at = Matrix.Translation(o.location)
        if o.name.startswith("bikewheel"):
            f = lambda t_, at=at: root(t_) @ at @ Matrix.Rotation(-r["speed"] * own(real(t_)) / R, 4, "X")
        elif o.name.startswith("crank"):
            f = lambda t_, at=at: root(t_) @ at @ Matrix.Rotation(-crank(own(real(t_))), 4, "X")
        elif o.name.startswith("pedal"):
            f = lambda t_, s=-1 if o.name[5] == "-" else 1: root(t_) @ Matrix.Translation(pedal(s, own(real(t_))))
        else:
            f = lambda t_, L=L: root(t_) @ L
        move.obj(o, f)
    move.obj(b, root)
    try:
        A = person.load("b01")
    except FileNotFoundError:
        return
    p = dict(id="b01", kind="walk", rate=1.0, v=r["speed"])

    def place(t_):
        x_, y_, h_ = lane_of(r, t_)
        return x_, y_, 0, math.degrees(h_) - 90
    frame = lambda t_: (own(t_) + 3) * 60
    stuff.HAIR[:] = [None]
    ob = stuff.put(sc, A, frame(t) % A["frames"], (x, y, 0), math.degrees(h) - 90)
    one = moving.One(p, A, ob, None, 0, frame, place)
    go, rate, at = one.go.copy(), one.rate, one.at

    def slower(t_):                                                     # the blur knows about the braking
        one.go, one.rate = go * pace(t_), rate * pace(t_)
        return at(t_)
    one.at = slower
    moving.add([one])


def add(sc, t, q="draft"):
    if t > 20:
        t -= film.END
    for k in list(_c):
        try:
            _c[k].name
        except ReferenceError:
            _c.clear()
            break
    souvenirs(sc, t)
    pretzels(sc, t)
    r = plan.MARKS["rider"]
    x, y, h = lane_of(r, t)
    if move.FILM[0]:
        ride(sc, r, x, y, h, t)
    elif x < 40:
        b = bike(sc, x, y, 0, h, own(t), r["speed"])
        e = 1 / 60
        q = [lane_of(r, k) for k in (t - e, t + e)]
        stuff.keys(b, *[((a[0], a[1], 0), (0, 0, a[2] - math.pi / 2)) for a in q])
        for o in b.children:
            if o.name.startswith("bikewheel"):
                stuff.keys(o, (None, (-r["speed"] * own(t - e) / .345, 0, 0)), (None, (-r["speed"] * own(t + e) / .345, 0, 0)))
        from people import person
        try:
            A = person.load("b01")
            stuff.put(sc, A, int(round((own(t) + 3) * 60)) % A["frames"], (x, y, 0), math.degrees(h) - 90, step=60 * pace(t), walk=r["speed"] * pace(t))
        except FileNotFoundError:
            pass
    # dog beside the man with the folded umbrella, lead up to his hand
    from people import crowd
    for p in crowd.PEOPLE:
        if p["id"] == "s12":
            K = dog()
            hx, hy = p["x"] + .55, p["y"] - .05
            K(tube([(0, .08, .50), (-.20, .06, .52), (-.36, .05, .68), (-.40, .04, .74)], .004, 5), "leather", (.05, .01, .01))
            obj(sc, K.mesh("dog"), (hx, hy, plan.KERB), math.radians(p["h"] + 15))
            break
