"""Small tools of the kitchen: node trees in one line, bevelled boxes, turned forms, tubes, numpy meshes, noise. Units: metres."""
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = "/root/worlds"
CACHE = ROOT + "/cache/kitchen"
TEX = CACHE + "/tex"
SC = {"sc": None, "parent": None}


def begin(sc):
    SC["sc"], SC["parent"] = sc, None


def link(ob, parent=None):
    SC["sc"].collection.objects.link(ob)
    p = parent or SC["parent"]
    if p:
        ob.parent = p
    return ob


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    link(e, parent)
    e.location, e.rotation_euler = loc, rot
    return e


# ---------------------------------------------------------------- nodes
class NT:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
        s._c = {}

    def set(s, i, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, i)
        else:
            if i.type == "RGBA" and hasattr(v, "__len__") and len(v) == 3:
                v = (*v, 1)
            elif i.type == "RGBA" and not hasattr(v, "__len__"):
                v = (v, v, v, 1)
            elif i.type == "VECTOR" and not hasattr(v, "__len__"):
                v = (v, v, v)
            i.default_value = v

    def new(s, typ, ins=None, **k):
        n = s.t.nodes.new("ShaderNode" + typ)
        for a, b in k.items():
            setattr(n, a, b)
        for a, b in (ins or {}).items():
            s.set(n.inputs[a], b)
        return n

    def obj(s):
        if "o" not in s._c:
            s._c["o"] = s.new("TexCoord").outputs["Object"]
        return s._c["o"]

    def uv(s):
        if "u" not in s._c:
            s._c["u"] = s.new("UVMap").outputs[0]
        return s._c["u"]

    def rnd(s):
        if "r" not in s._c:
            s._c["r"] = s.new("ObjectInfo").outputs["Random"]
        return s._c["r"]

    def map(s, v, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        return s.new("Mapping", {"Vector": v, "Scale": scale, "Location": loc, "Rotation": rot}).outputs[0]

    def noise(s, scale=5, detail=4, rough=.5, v=None, dist=0, color=False, stretch=None, seed=0, lac=2):
        v = v if v is not None else s.obj()
        if stretch or seed:
            v = s.map(v, stretch or (1, 1, 1), (seed * 3.17, seed * 1.31, seed * 2.23))
        n = s.new("TexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist, "Lacunarity": lac})
        return n.outputs[1 if color else 0]

    def vor(s, scale=5, v=None, feature="F1", out=0, rand=1, dim="3D"):
        n = s.new("TexVoronoi", None, feature=feature, voronoi_dimensions=dim)
        s.set(n.inputs["Vector"], v if v is not None else s.obj())
        s.set(n.inputs["Scale"], scale)
        s.set(n.inputs["Randomness"], rand)
        return n.outputs[out]

    def img(s, name, v=None, data=False, ext="REPEAT", interp="Linear", alpha=False):
        n = s.new("TexImage", None, interpolation=interp, extension=ext)
        p = name if name.startswith("/") else f"{TEX}/{name}"
        n.image = bpy.data.images.load(p, check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        s.set(n.inputs[0], v if v is not None else s.uv())
        return n.outputs[1 if alpha else 0]

    def m1(s, op, a, b=None, c=None, clamp=False):
        n = s.new("Math", None, operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            s.set(n.inputs[i], v)
        return n.outputs[0]

    def add(s, a, b): return s.m1("ADD", a, b)
    def mul(s, a, b): return s.m1("MULTIPLY", a, b)

    def rng(s, v, a, b, c=0, d=1, smooth=True):
        n = s.new("MapRange", None, interpolation_type="SMOOTHSTEP" if smooth else "LINEAR", clamp=True)
        for i, x in enumerate((v, a, b, c, d)):
            s.set(n.inputs[i], x)
        return n.outputs[0]

    def mix(s, f, a, b, blend="MIX"):
        n = s.new("Mix", None, data_type="RGBA", blend_type=blend, clamp_factor=True)
        s.set(n.inputs[0], f)
        s.set(n.inputs[6], a)
        s.set(n.inputs[7], b)
        return n.outputs[2]

    def mixf(s, f, a, b):
        n = s.new("Mix", None, data_type="FLOAT", clamp_factor=True)
        s.set(n.inputs[0], f)
        s.set(n.inputs[2], a)
        s.set(n.inputs[3], b)
        return n.outputs[0]

    def ramp(s, f, stops, interp="LINEAR"):
        n = s.new("ValToRGB", {"Fac": f})
        r = n.color_ramp
        r.interpolation = interp
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for e, (p, c) in zip(r.elements, sorted(stops, key=lambda q: q[0])):
            e.position = p
            e.color = (*c, 1) if hasattr(c, "__len__") else (c, c, c, 1)
        return n.outputs[0]

    def sep(s, v):
        n = s.new("SeparateXYZ", {0: v})
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def comb(s, x, y, z):
        return s.new("CombineXYZ", {0: x, 1: y, 2: z}).outputs[0]

    def bump(s, h, dist=.001, strength=1, normal=None):
        """h times dist = metres"""
        return s.new("Bump", {"Height": h, "Distance": dist, "Strength": strength, "Normal": normal}).outputs[0]

    def bsdf(s, **k):
        n = s.new("BsdfPrincipled")
        for a, b in k.items():
            s.set(n.inputs[a.replace("_", " ")], b)
        return n

    def sh(s, typ, **k):
        n = s.new(typ)
        for a, b in k.items():
            s.set(n.inputs[a.replace("_", " ")], b)
        return n.outputs[0]

    def mixs(s, f, a, b):
        n = s.new("MixShader")
        s.set(n.inputs[0], f)
        s.t.links.new(a, n.inputs[1])
        s.t.links.new(b, n.inputs[2])
        return n.outputs[0]

    def adds(s, a, b):
        n = s.new("AddShader")
        s.t.links.new(a, n.inputs[0])
        s.t.links.new(b, n.inputs[1])
        return n.outputs[0]

    def surf(s, x):
        s.t.links.new(x.outputs[0] if hasattr(x, "outputs") else x, s.out.inputs[0])
        return s.m


def once(name, make):
    m = bpy.data.materials.get(name)
    return m or make(name)


def emit(name, col, strength=1, sampling="NONE"):
    n = NT(name)
    n.surf(n.sh("Emission", Color=col, Strength=strength))
    n.m.cycles.emission_sampling = sampling
    return n.m


# ---------------------------------------------------------------- materials used in many places
def paint(name, col, rough=.42, dirt=.5, brush=(1, 1, 1), chips=0, under=(.16, .10, .06), peel=.00012, spots=0):
    """old oil paint, many coats: brush lines, runs, dust, greasy patches, chips down to an older coat"""
    n = NT(name)
    big, mid = n.noise(1.7, 5, .6), n.noise(11, 6, .62, seed=2)
    c = n.mix(n.rng(big, .3, .75), [x * (1 - .16 * dirt) for x in col], [min(1, x * 1.05) for x in col])
    c = n.mix(n.mul(n.rng(mid, .52, .8), .55 * dirt), c, (col[0] * .52, col[1] * .45, col[2] * .34))
    fine = n.noise(160, 3, .6, seed=5)
    c = n.mix(n.mul(n.rng(fine, .62, .8), .22 * dirt), c, (col[0] * .4, col[1] * .34, col[2] * .26))
    r = n.mixf(n.rng(n.noise(6, 6, .7, seed=7), .35, .7), rough - .1, rough + .16)
    h = n.add(n.mul(n.noise(55, 4, .55, stretch=brush, seed=3), 1.0), n.mul(n.noise(420, 2, .5, seed=4), .25))
    nor = n.bump(h, peel * 4)
    if chips:
        # paint breaks off at the edges first: where a rounded normal differs from the real one there is an edge
        bv = n.new("Bevel", {"Radius": .007}, samples=6).outputs[0]
        gn = n.new("NewGeometry").outputs["Normal"]
        edge = n.rng(n.new("VectorMath", {0: bv, 1: gn}, operation="DOT_PRODUCT").outputs["Value"], .995, .86)
        k = n.noise(34, 8, .66, seed=9, dist=.4)
        lim = n.m1("SUBTRACT", n.add(n.mul(n.noise(3.1, 3, .5, seed=12), .24), .665 - .05 * chips), n.mul(edge, .20))
        mask = n.m1("GREATER_THAN", k, lim)
        c = n.mix(n.mul(edge, .35), c, (col[0] * .5, col[1] * .42, col[2] * .32))
        c = n.mix(mask, c, n.mix(n.rng(n.noise(60, 3), .4, .6), under, [min(1, x * 2.4) for x in under]))
        soft = n.m1("SUBTRACT", k, lim)
        nor = n.bump(n.rng(soft, -.012, .012, 1, 0), .0005, 1, nor)
        r = n.mixf(mask, r, .8)
    b = n.bsdf(Base_Color=c, Roughness=r, Normal=nor)
    return n.surf(b)


def metal(name, col=(.55, .55, .56), rough=.25, dirt=.3, brushed=None, scr=.5):
    n = NT(name)
    r = n.mixf(n.rng(n.noise(9, 7, .7), .35, .72), rough * .7, min(1, rough * 1.7))
    if brushed:
        r = n.mixf(n.mul(n.noise(900, 2, .6, stretch=brushed), .5), r, min(1, rough * 2.2))
    c = n.mix(n.mul(n.rng(n.noise(23, 6, .7, seed=3), .5, .78), dirt), col, (col[0] * .35, col[1] * .30, col[2] * .24))
    h = n.noise(700, 2, .5, stretch=brushed or (1, 1, 1), seed=5)
    b = n.bsdf(Base_Color=c, Metallic=1.0, Roughness=r, Normal=n.bump(h, .00003 * scr))
    return n.surf(b)


def plastic(name, col, rough=.4, dirt=.35, grain=.00004, coat=0):
    n = NT(name)
    c = n.mix(n.mul(n.rng(n.noise(14, 6, .7), .5, .8), dirt), col, [x * .55 + .012 for x in col])
    r = n.mixf(n.rng(n.noise(17, 6, .7, seed=4), .35, .7), max(.05, rough - .13), min(1, rough + .15))
    b = n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(n.noise(1400, 2, .5), grain), Coat_Weight=coat, Coat_Roughness=.08)
    return n.surf(b)


def glaze(name, col, rough=.12, speck=0, under=None, dirt=.15, sss=0):
    """glazed clay or enamel"""
    n = NT(name)
    c = n.mix(n.rng(n.noise(8, 4, .5), .3, .7), [x * .93 for x in col], col)
    if under:
        x, y, z = n.sep(n.obj())
        c = n.mix(n.rng(n.add(z, n.mul(n.noise(60, 3), .004)), .006, .0075, 1, 0), c, under)
    if speck:
        c = n.mix(n.mul(n.rng(n.vor(260), .10, .16, 1, 0), speck), c, (.10, .06, .035))
    c = n.mix(n.mul(n.rng(n.noise(19, 7, .7, seed=3), .52, .8), dirt), c, (col[0] * .5, col[1] * .42, col[2] * .3))
    r = n.mixf(n.rng(n.noise(12, 7, .72, seed=6), .38, .7), rough * .6, rough * 2.2)
    b = n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(n.noise(38, 3, .5), .0006), Subsurface_Weight=sss, Subsurface_Radius=(.004, .003, .002), Subsurface_Scale=1.0)
    return n.surf(b)


def cloth(name, col, col2=None, thread=.0007, uvscale=None, fuzz=.25, stripes=None, rough=.85):
    """woven cloth. With uvscale the weave follows the uv map (metres = uv * uvscale)"""
    n = NT(name)
    v = n.map(n.uv(), (uvscale[0], uvscale[1], 1)) if uvscale else n.obj()
    x, y, z = n.sep(v)
    w = 2 * math.pi / thread / 2
    a, b = n.m1("SINE", n.mul(x, w)), n.m1("SINE", n.mul(y, w))
    h = n.mul(n.add(n.m1("ABSOLUTE", a), n.m1("ABSOLUTE", b)), .5)
    c = n.mix(n.rng(n.noise(7, 6, .65, v=v), .3, .72), [q * .8 for q in col], col)
    if stripes:
        per, wid, sc_, ax = stripes
        s = n.m1("FRACT", n.m1("DIVIDE", x if ax == 0 else y, per))
        c = n.mix(n.m1("LESS_THAN", s, wid), c, sc_)
    if col2:
        c = n.mix(n.rng(n.noise(900, 2, .5, v=v), .45, .6), c, col2)
    c = n.mix(n.mul(h, .35), n.mix(1, c, (.55, .55, .55), "MULTIPLY"), c)
    p = n.bsdf(Base_Color=c, Roughness=rough, Sheen_Weight=fuzz, Sheen_Roughness=.4, Normal=n.bump(h, thread * .35))
    p.inputs["Specular IOR Level"].default_value = .25
    return n.surf(p)


# ---------------------------------------------------------------- meshes
def mesh(name, V, F, mat=None, smooth=True, parent=None, uv=None, loc=None, rot=None, attrs=None):
    me = bpy.data.meshes.new(name)
    V = np.asarray(V, np.float32)
    if isinstance(F, np.ndarray) and F.ndim == 2:
        n, k = F.shape
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.ravel())
        me.loops.add(n * k)
        me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
        me.polygons.add(n)
        me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32))
        me.update(calc_edges=True)
        idx = F.ravel()
    else:
        me.from_pydata([tuple(map(float, p)) for p in V], [], [tuple(map(int, f)) for f in F])
        idx = np.array([i for f in F for i in f], int)
    if uv is not None:
        L = me.uv_layers.new(name="UVMap")
        uv = np.asarray(uv, np.float32)
        L.data.foreach_set("uv", (uv if len(uv) == len(idx) and len(uv) != len(V) else uv[idx]).ravel())
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a)
        else:
            me.attributes.new(k, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[a, np.ones(len(a))].astype(np.float32).ravel())
    if mat:
        me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.validate()
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    if loc is not None:
        ob.location = loc
    if rot is not None:
        ob.rotation_euler = rot
    return ob


def bevel(ob, w, seg=2, angle=35):
    m = ob.modifiers.new("BEVEL", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit = w, seg, "ANGLE", math.radians(angle)
    m.harden_normals = True                                       # flat faces stay flat, only the edge is round
    return ob


BOX_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(name, a, b, mat, bev=.002, seg=2, parent=None, rot=None, wob=0, uv=False):
    """box from corner a to corner b (world or parent space); its origin is in its middle"""
    a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float)
    c, h = (a + b) / 2, (b - a) / 2
    V = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]) * h
    if wob:
        rs = np.random.RandomState(abs(hash((round(a[0], 4), round(b[1], 4), round(a[2], 4)))) % 2**31)
        V = V + rs.uniform(-wob, wob, V.shape)
    ob = mesh(name, V, BOX_F, mat, True, parent, loc=c, rot=rot)
    if bev:
        bevel(ob, min(bev, h.min() * .95), seg)
    return ob


def lathe(name, prof, mat, n=64, parent=None, loc=None, rot=None, squash=None, wob=0, close=False, uv=False):
    """prof = (radius, height) list, turned around z"""
    P = np.array(prof, float)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.stack([np.outer(P[:, 0], np.cos(a)), np.outer(P[:, 0], np.sin(a)), np.repeat(P[:, 1:2], n, 1)], -1)
    if wob:
        V[..., :2] *= (1 + wob * (np.sin(a * 2 + 1) + .6 * np.sin(a * 3 + 2.2)))[None, :, None]
    if squash is not None:
        V *= np.array(squash)
    m = len(P)
    F = []
    for i in range(m if close else m - 1):
        j0, j1 = i * n, ((i + 1) % m) * n
        for k in range(n):
            F.append((j0 + k, j0 + (k + 1) % n, j1 + (k + 1) % n, j1 + k))
    luv = None
    if uv:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s /= s[-1]
        luv = np.array([(q / n, s[i]) for i in range(m if close else m - 1) for k in range(n) for q, i2 in ((k, 0), (k + 1, 0), (k + 1, 1), (k, 1)) for i in (i + i2,)])
    return mesh(name, V.reshape(-1, 3), np.array(F), mat, True, parent, loc=loc, rot=rot, uv=luv)


def smoothpath(P, n=8, closed=False):
    """Catmull-Rom through the points"""
    P = np.asarray(P, float)
    if len(P) < 3:
        return P
    Q = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (-a + 3 * b - 3 * c + d) * t ** 3))
    out = np.vstack(out)
    return out if closed else np.vstack([out, P[-1]])


def sweep(P, r, n=10, cap=True, flat=None):
    """vertices and faces of a tube. r one number or one per point. flat=(sx, sy) squeezes the section"""
    P = np.asarray(P, float)
    m = len(P)
    r = np.atleast_1d(np.asarray(r, float))
    r = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(r)), r)   # radii may be fewer than points
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    N = np.zeros_like(P)
    u = np.array([0, 0, 1.0]) if abs(T[0, 2]) < .9 else np.array([1.0, 0, 0])
    u = u - T[0] * (u @ T[0])
    N[0] = u / np.linalg.norm(u)
    for i in range(1, m):
        u = N[i - 1] - T[i] * (N[i - 1] @ T[i])
        N[i] = u / max(np.linalg.norm(u), 1e-12)
    B = np.cross(T, N)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    sx, sy = flat or (1, 1)
    V = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] * sx + np.sin(a)[None, :, None] * B[:, None] * sy)
    V = V.reshape(-1, 3)
    i, k = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    F = np.stack([i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k], -1).reshape(-1, 4)
    F = [tuple(f) for f in F]
    if cap:
        F += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return V, F


def tube(name, P, r, mat, n=10, parent=None, smooth=0, cap=True, closed=False, loc=None, rot=None, flat=None):
    if smooth:
        P = smoothpath(P, smooth, closed)
        if closed:
            P = np.vstack([P, P[:1]])
    V, F = sweep(P, r, n, cap, flat)
    return mesh(name, V, F, mat, True, parent, loc=loc, rot=rot)


def join(parts):
    """[(V, F), ...] -> one V, F"""
    V, F, k = [], [], 0
    for v, f in parts:
        V.append(np.asarray(v, float))
        F += [tuple(int(i) + k for i in q) for q in f]
        k += len(v)
    return np.vstack(V), F


def plate(name, pts, th, mat, parent=None, bev=.0004, axis=2, loc=None, rot=None, seg=2):
    """flat outline (x, y) with thickness th along +z"""
    n = len(pts)
    V = [(p[0], p[1], 0) for p in pts] + [(p[0], p[1], th) for p in pts]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh(name, V, F, mat, True, parent, loc=loc, rot=rot)
    if bev:
        bevel(ob, bev, seg, 40)
    return ob


def rrect(w, h, r, n=8, cx=0, cy=0):
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)):
            pts.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return pts


def sheet(name, w, h, mat, nx=20, ny=20, f=None, parent=None, loc=None, rot=None, thick=0):
    """paper or cloth: a grid of w x h in xy with height f(x, y), uv 0..1"""
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, nx + 1), np.linspace(-h / 2, h / 2, ny + 1))
    z = f(x, y) if f else np.zeros_like(x)
    V = np.stack([x, y, z], -1).reshape(-1, 3) if not isinstance(z, tuple) else np.stack(z, -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij")
    k = (i * (nx + 1) + j).ravel()
    F = np.stack([k, k + 1, k + nx + 2, k + nx + 1], -1)
    uv = np.stack([x / w + .5, y / h + .5], -1).reshape(-1, 2)
    ob = mesh(name, V, F, mat, True, parent, uv=uv, loc=loc, rot=rot)
    if thick:
        s = ob.modifiers.new("THICK", "SOLIDIFY")
        s.thickness, s.offset = thick, 0
    return ob


def text(name, s, size, mat, font="Inter-Medium", ext=0, parent=None, loc=None, rot=None, align="CENTER"):
    c = bpy.data.curves.new(name, "FONT")
    c.body, c.size, c.align_x, c.align_y = s, size, align, "CENTER"
    c.font = bpy.data.fonts.load(f"{ROOT}/src/common/fonts/{font}.ttf", check_existing=True)
    c.extrude, c.resolution_u = ext, 4
    c.materials.append(mat)
    ob = bpy.data.objects.new(name, c)
    link(ob, parent)
    if loc is not None:
        ob.location = loc
    if rot is not None:
        ob.rotation_euler = rot
    return ob


# ---------------------------------------------------------------- noise in numpy
def vnoise(P, seed=0):
    """smooth value noise at points (n, 3), about -1..1"""
    P = np.asarray(P, float) + seed * 17.13
    i = np.floor(P).astype(np.int64)
    f = P - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 1440662683 + seed * 974711
                h = (h ^ (h >> 13)) * 1274126177
                h = ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF * 2 - 1
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * h
    return out


def fbm(P, oct=4, seed=0, gain=.5):
    s, a = 0, 1
    P = np.asarray(P, float)
    for o in range(oct):
        s = s + a * vnoise(P * 2 ** o, seed + o)
        a *= gain
    return s


def rough_up(ob, amp, scale, oct=3, seed=0):
    """moves the points of a mesh by noise"""
    me = ob.data
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    D = np.stack([fbm(V * scale, oct, seed + k * 7) for k in range(3)], -1)
    me.vertices.foreach_set("co", (V + D * amp).astype(np.float32).ravel())
    me.update()
    return ob
