"""Small tools for `silicon`: meshes from numpy, node trees written as formulas, tubes, lofts, boxes, pictures.
Numbers that change with the second: `T = clock(t)`; for a still that is just t, for the film (common/move.py) an `F` that can be calculated with like a number
and goes into any socket. The same formulas make the still and the film."""
import math
import operator

import bpy
import numpy as np

from common import film as _film
from common import move


AOV = False
BUMP = 1.0                         # heights of bumps are metres of the scene: an object made smaller needs them smaller too


# ------------------------------------------------------------------ numbers that depend on the second
class F:
    __array_ufunc__ = None                                           # numpy leaves the calculating to us

    def __init__(self, f):
        self.f, self.t, self.v = f, None, None

    def __call__(self, t):
        if t != self.t:
            self.v, self.t = self.f(t), t
        return self.v


def lift(g):
    """g for plain numbers -> g that also takes F"""
    def h(*a):
        if any(isinstance(x, S) for x in a):
            return NotImplemented
        if any(isinstance(x, F) for x in a):
            return F(lambda t: g(*[x(t) if isinstance(x, F) else x for x in a]))
        return g(*a)
    return h


for _k in ("add", "sub", "mul", "truediv", "pow"):
    _g = lift(getattr(operator, _k))
    _n = lambda x: np.asarray(x, float) if isinstance(x, (tuple, list)) else x
    setattr(F, f"__{_k}__", lambda a, b, g=_g: g(a, _n(b)))
    setattr(F, f"__r{_k}__", lambda a, b, g=_g: g(_n(b), a))
F.__neg__ = lambda a: F(lambda t: -a(t))


def moving():
    return bool(move.FILM[0])


def clock(t):
    return F(lambda s: s) if moving() else t


def _ss(x, a, b):
    x = min(max((x - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


ss, log2, view, low, high = lift(_ss), lift(math.log2), lift(_film.view), lift(min), lift(max)


def num(holder, name, v):
    """a number of a lamp, a socket ... : fixed, or from now on a matter of the second"""
    if isinstance(v, F):
        move.num(holder, name, v)
    else:
        setattr(holder, name, v)


def stand(ob, f, t):
    """f(second) -> 4x4. Fixed for a still, moved for the film"""
    if moving():
        move.obj(ob, f)
    else:
        from mathutils import Matrix
        ob.matrix_world = Matrix([[float(c) for c in r] for r in f(t)])
    return ob


def aimed(pos, at=(0, 0, 0), up=(0, 0, 1), size=1.0):
    """4x4 of a thing at pos whose -Z looks at `at` (the same as common.look.aim)"""
    pos, at = np.asarray(pos, float), np.asarray(at, float)
    z = (pos - at) / np.linalg.norm(pos - at)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x * size, np.cross(z, x) * size, z * size, pos
    return m


# ------------------------------------------------------------------ node trees as formulas
class S:
    """a socket you can calculate with"""
    def __init__(self, t, s):
        self.t, self.s = t, s

    def _m(self, op, *a, clamp=False):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate(a):
            put(self.t, n.inputs[i], v)
        return S(self.t, n.outputs[0])

    def __add__(self, o): return self._m("ADD", self, o)
    def __radd__(self, o): return self._m("ADD", o, self)
    def __sub__(self, o): return self._m("SUBTRACT", self, o)
    def __rsub__(self, o): return self._m("SUBTRACT", o, self)
    def __mul__(self, o): return self._m("MULTIPLY", self, o)
    def __rmul__(self, o): return self._m("MULTIPLY", o, self)
    def __truediv__(self, o): return self._m("DIVIDE", self, o)
    def __rtruediv__(self, o): return self._m("DIVIDE", o, self)
    def __pow__(self, o): return self._m("POWER", self, o)
    def __neg__(self): return self._m("MULTIPLY", self, -1.0)
    def abs(self): return self._m("ABSOLUTE", self)
    def fract(self): return self._m("FRACT", self)
    def floor(self): return self._m("FLOOR", self)
    def sin(self): return self._m("SINE", self)
    def cos(self): return self._m("COSINE", self)
    def sqrt(self): return self._m("SQRT", self)
    def exp(self): return self._m("EXPONENT", self)
    def clamp(self): return self._m("ADD", self, 0.0, clamp=True)
    def gt(self, o): return self._m("GREATER_THAN", self, o)
    def lt(self, o): return self._m("LESS_THAN", self, o)
    def min(self, o): return self._m("MINIMUM", self, o)
    def max(self, o): return self._m("MAXIMUM", self, o)

    def step(self, a, b, lo=0.0, hi=1.0, kind="SMOOTHSTEP"):
        n = self.t.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = kind
        for k, v in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (self, a, b, lo, hi)):
            put(self.t, n.inputs[k], v)
        return S(self.t, n.outputs[0])


def fit(sock, v):
    """a number or a few of them in the shape the socket wants"""
    d = sock.default_value
    if hasattr(v, "__len__"):
        v = tuple(float(x) for x in v)
        return (*v, 1.0) if hasattr(d, "__len__") and len(d) == 4 and len(v) == 3 else v
    return (float(v),) * len(d) if hasattr(d, "__len__") else float(v)


def put(t, sock, v):
    if isinstance(v, np.ndarray):
        v = tuple(float(x) for x in v)
    if isinstance(v, (tuple, list)) and any(isinstance(x, F) for x in v):
        v = F(lambda s, v=tuple(v): [x(s) if isinstance(x, F) else x for x in v])
    if isinstance(v, S):
        t.links.new(v.s, sock)
    elif isinstance(v, F):
        move.num(sock, "default_value", lambda s: fit(sock, v(s)))
    elif v is not None:
        if hasattr(sock.default_value, "__len__") and not hasattr(v, "__len__"):
            v = [v] * len(sock.default_value)
        if hasattr(v, "__len__") and hasattr(sock.default_value, "__len__") and len(sock.default_value) == 4 and len(v) == 3:
            v = (*v, 1)
        sock.default_value = v


class T:
    """a node tree with short names"""
    def __init__(self, tree):
        self.t = tree

    def node(self, kind, out=0, _set=None, **inp):
        n = self.t.nodes.new(kind)
        for k, v in (_set or {}).items():
            setattr(n, k, v)
        for k, v in inp.items():
            put(self.t, n.inputs[k.replace("_", " ")], v)
        return S(self.t, n.outputs[out])

    def raw(self, kind, _set=None, _in=None):
        n = self.t.nodes.new(kind)
        for k, v in (_set or {}).items():
            setattr(n, k, v)
        for k, v in (_in or {}).items():
            put(self.t, n.inputs[k], v)
        return n

    def out(self, n, k):
        return S(self.t, n.outputs[k])

    def val(self, v):
        n = self.t.nodes.new("ShaderNodeValue")
        put(self.t, n.outputs[0], v)
        return S(self.t, n.outputs[0])

    def obj(self):
        return self.node("ShaderNodeTexCoord", "Object")

    def pos(self):
        return self.node("ShaderNodeNewGeometry", "Position")

    def geo(self, k):
        return self.node("ShaderNodeNewGeometry", k)

    def attr(self, name, k="Fac"):
        return self.node("ShaderNodeAttribute", k, dict(attribute_name=name, attribute_type="GEOMETRY"))

    def xyz(self, v):
        n = self.raw("ShaderNodeSeparateXYZ", None, {0: v})
        return tuple(S(self.t, n.outputs[i]) for i in range(3))

    def vec(self, x=0.0, y=0.0, z=0.0):
        return self.node("ShaderNodeCombineXYZ", 0, None, X=x, Y=y, Z=z)

    def vm(self, op, a, b=None, scale=None, k=0):
        n = self.raw("ShaderNodeVectorMath", dict(operation=op))
        put(self.t, n.inputs[0], a)
        if b is not None:
            put(self.t, n.inputs[1], b)
        if scale is not None:
            put(self.t, n.inputs["Scale"], scale)
        return S(self.t, n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else 0])

    def noise(self, v, scale, detail=2.0, rough=.5, dist=0.0, dim="3D", w=0.0, k="Fac", kind="FBM"):
        n = self.raw("ShaderNodeTexNoise", dict(noise_dimensions=dim, noise_type=kind), {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist})
        if dim == "4D":
            put(self.t, n.inputs["W"], w)
        return S(self.t, n.outputs[k])

    def voronoi(self, v, scale, k="Distance", feature="F1", dim="3D", rand=1.0, metric="EUCLIDEAN"):
        n = self.raw("ShaderNodeTexVoronoi", dict(feature=feature, voronoi_dimensions=dim), {"Vector": v, "Scale": scale, "Randomness": rand})
        if feature != "DISTANCE_TO_EDGE":
            n.distance = metric
        return S(self.t, n.outputs[k])

    def white(self, v):
        return self.node("ShaderNodeTexWhiteNoise", "Value", dict(noise_dimensions="3D"), Vector=v)

    def mix(self, f, a, b, mode="MIX", clamp=False):
        n = self.raw("ShaderNodeMix", dict(data_type="RGBA", blend_type=mode, clamp_result=clamp))
        put(self.t, n.inputs[0], f)
        put(self.t, n.inputs[6], a)
        put(self.t, n.inputs[7], b)
        return S(self.t, n.outputs[2])

    def mixf(self, f, a, b):
        n = self.raw("ShaderNodeMix", dict(data_type="FLOAT"))
        put(self.t, n.inputs[0], f)
        put(self.t, n.inputs[2], a)
        put(self.t, n.inputs[3], b)
        return S(self.t, n.outputs[0])

    def scale(self, c, f):
        return self.vm("SCALE", c, scale=f)

    def ramp(self, f, stops, kind="LINEAR"):
        n = self.raw("ShaderNodeValToRGB", None, {"Fac": f})
        e = n.color_ramp.elements
        n.color_ramp.interpolation = kind
        while len(e) < len(stops):
            e.new(.5)
        for q, (p, c) in zip(e, stops):
            q.position = p
            q.color = (*c, 1) if len(c) == 3 else c
        return S(self.t, n.outputs[0])

    def img(self, image, v, interp="Linear", ext="EXTEND", k="Color"):
        n = self.raw("ShaderNodeTexImage", dict(image=image, interpolation=interp, extension=ext), {"Vector": v})
        return S(self.t, n.outputs[k])

    def rgb(self, c):
        n = self.raw("ShaderNodeSeparateColor", None, {0: c})
        return tuple(S(self.t, n.outputs[i]) for i in range(3))

    def hsv(self, c, h=.5, s=1.0, v=1.0):
        return self.node("ShaderNodeHueSaturation", 0, None, Hue=h, Saturation=s, Value=v, Color=c)

    def bump(self, h, strength=1.0, dist=1.0, normal=None):
        return self.node("ShaderNodeBump", 0, None, Height=h, Strength=strength, Distance=dist * BUMP, Normal=normal)

    def add(self, a, b):
        n = self.raw("ShaderNodeAddShader", None, {0: a, 1: b})
        return S(self.t, n.outputs[0])

    def mixs(self, f, a, b):
        n = self.raw("ShaderNodeMixShader", None, {0: f, 1: a, 2: b})
        return S(self.t, n.outputs[0])

    def pbr(self, **k):
        n = self.t.nodes.new("ShaderNodeBsdfPrincipled")
        for a, v in k.items():
            put(self.t, n.inputs[a.replace("_", " ")], v)
        if AOV:                                                      # for the picture from straight above: colour, metal and roughness as they are
            o = self.t.nodes.new("ShaderNodeOutputAOV")
            o.aov_name = "COL"
            put(self.t, o.inputs["Color"], k.get("Base_Color", (.8, .8, .8)))
            o = self.t.nodes.new("ShaderNodeOutputAOV")
            o.aov_name = "MR"
            put(self.t, o.inputs["Color"], self.vec(k.get("Metallic", 0.0), k.get("Roughness", .5), 0.0))
        return S(self.t, n.outputs[0])

    def finish(self, surf=None, vol=None, disp=None):
        n = self.raw("ShaderNodeOutputMaterial")
        for k, v in (("Surface", surf), ("Volume", vol), ("Displacement", disp)):
            if v is not None:
                self.t.links.new(v.s, n.inputs[k])


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    m.cycles.emission_sampling = "NONE"
    return m, T(m.node_tree)


# ------------------------------------------------------------------ meshes
class Pile:
    """collects vertices, quads, material numbers, one random number and a smooth flag per face, then becomes one mesh"""
    def __init__(self):
        self.v, self.q, self.m, self.r, self.s, self.n = [], [], [], [], [], 0

    def add(self, v, q, mat=0, rnd=0.0, smooth=False):
        v, q = np.asarray(v, np.float32).reshape(-1, 3), np.asarray(q, np.int64).reshape(-1, 4)
        self.v.append(v)
        self.q.append(q + self.n)
        self.n += len(v)
        k = len(q)
        self.m.append(np.broadcast_to(np.asarray(mat, np.int32), k))
        self.r.append(np.broadcast_to(np.asarray(rnd, np.float32), k))
        self.s.append(np.broadcast_to(np.asarray(smooth, bool), k))

    def arrays(self):
        return (np.concatenate(self.v), np.concatenate(self.q).astype(np.int32), np.concatenate(self.m), np.concatenate(self.r), np.concatenate(self.s))

    def mesh(self, name, mats, sc=None, loc=(0, 0, 0), scale=1.0):
        return make(name, *self.arrays(), mats, sc, loc, scale)


def make(name, v, q, m, r, s, mats, sc=None, loc=(0, 0, 0), scale=1.0):
    """quads whose last two corners are the same become triangles"""
    me = bpy.data.meshes.new(name)
    tri = q[:, 2] == q[:, 3]
    cnt = np.where(tri, 3, 4).astype(np.int32)
    start = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32)
    if tri.any():
        keep = np.ones(q.shape, bool)
        keep[tri, 3] = False
        loops = q[keep]
    else:
        loops = q.ravel()
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.ascontiguousarray(v, np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(loops, np.int32))
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", start)
    me.polygons.foreach_set("material_index", np.ascontiguousarray(m, np.int32))
    a = me.attributes.new("rnd", "FLOAT", "FACE")
    a.data.foreach_set("value", np.ascontiguousarray(r, np.float32))
    if not s.all():
        a = me.attributes.get("sharp_face") or me.attributes.new("sharp_face", "BOOLEAN", "FACE")
        a.data.foreach_set("value", np.ascontiguousarray(~s))
    me.update(calc_edges=True)
    for x in mats:
        me.materials.append(x)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.scale = (scale,) * 3 if np.isscalar(scale) else scale
    (sc or bpy.context.scene).collection.objects.link(ob)
    return ob


_BQ = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 9, 8], [5, 6, 10, 9], [6, 7, 11, 10], [7, 4, 8, 11], [8, 9, 10, 11]])
_SX, _SY = np.array([-1, 1, 1, -1.]), np.array([-1, -1, 1, 1.])


def boxes(cx, cy, z0, sx, sy, h, bev, rot=None, taper=0.0):
    """chamfered boxes standing at z0 (no bottom). sx, sy full widths. Returns vertices (N*12, 3) and quads (N*9, 4)"""
    cx, cy, z0, sx, sy, h, bev = (np.broadcast_to(np.asarray(x, float), np.broadcast_shapes(np.shape(cx), np.shape(h), np.shape(sx))).ravel() for x in (cx, cy, z0, sx, sy, h, bev))
    n = len(cx)
    bev = np.minimum(bev, np.minimum(np.minimum(sx, sy) * .3, h * .6))
    lay = []
    for k, (ins, z) in enumerate(((0 * bev, 0 * h), (taper * h, h - bev), (taper * h + bev, h))):
        x = _SX[None] * (sx / 2 - ins)[:, None]
        y = _SY[None] * (sy / 2 - ins)[:, None]
        lay.append(np.stack([x, y, np.broadcast_to((z0 + z)[:, None], x.shape)], -1))
    v = np.concatenate(lay, 1)
    if rot is not None:
        c, s = np.cos(np.broadcast_to(rot, (n,)))[:, None], np.sin(np.broadcast_to(rot, (n,)))[:, None]
        v[..., 0], v[..., 1] = v[..., 0] * c - v[..., 1] * s, v[..., 0] * s + v[..., 1] * c
    v[..., 0] += cx[:, None]
    v[..., 1] += cy[:, None]
    q = _BQ[None] + (np.arange(n) * 12)[:, None, None]
    return v.reshape(-1, 3), q.reshape(-1, 4)


def ribbon(p, w, z0, h, bev):
    """flat track along the points p (n, 2), width w, with mitred bends and chamfered edges"""
    p = np.asarray(p, float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-30
    nrm = np.stack([-d[:, 1], d[:, 0]], -1)
    a, b = np.vstack([nrm[:1], nrm]), np.vstack([nrm, nrm[-1:]])
    m = a + b
    m /= np.maximum((m * a).sum(1), .2)[:, None]
    k = len(p)
    off = np.array([[-.5, 0], [-.5, 1], [-.5, 2], [.5, 2], [.5, 1], [.5, 0]])
    v = np.zeros((k, 6, 3))
    for i, (s, l) in enumerate(off):
        ins = bev if l == 2 else 0
        v[:, i, :2] = p + m * (np.sign(s) * (w / 2 - ins))
        v[:, i, 2] = z0 + (0 if l == 0 else h - bev if l == 1 else h)
    q = []
    for i in range(k - 1):
        for j in range(5):
            q.append([i * 6 + j + 1, i * 6 + j, i * 6 + 6 + j, i * 6 + 7 + j])
    e = (k - 1) * 6
    q += [[0, 1, 4, 5], [1, 2, 3, 4], [e + 5, e + 4, e + 1, e], [e + 4, e + 3, e + 2, e + 1]]
    return v.reshape(-1, 3), np.array(q)[:, ::-1]


def tube(p, r, sides=10, flat=None, caps=True):
    """round tube along the points p (n, 3); r one number or one per point; flat = (n,) squash in z"""
    p = np.asarray(p, float)
    n = len(p)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-30
    side = np.cross(d, [0, 0, 1.0])
    l = np.linalg.norm(side, axis=1)
    good = l > .05
    if not good.any():
        side[:] = (1, 0, 0)
    else:
        idx = np.where(good)[0]
        for i in np.where(~good)[0]:
            side[i] = side[idx[np.argmin(abs(idx - i))]]
    side -= (side * d).sum(1)[:, None] * d
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(side, d)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * up[:, None])
    if flat is not None:
        v[..., 2] = p[:, None, 2] + (v[..., 2] - p[:, None, 2]) * np.asarray(flat)[:, None]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    j2 = (j + 1) % sides
    q = np.stack([i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j], -1).reshape(-1, 4)
    v = v.reshape(-1, 3)
    if caps:
        c = np.array([p[0], p[-1]])
        k = len(v)
        v = np.vstack([v, c])
        e = (n - 1) * sides
        j = np.arange(sides)
        j2 = (j + 1) % sides
        q = np.vstack([q, np.stack([j2, j, 0 * j + k, 0 * j + k], -1), np.stack([e + j, e + j2, 0 * j + k + 1, 0 * j + k + 1], -1)])
    return v, q


def round_rect(hx, hy, r, seg=6):
    """outline of a rectangle with round corners, counter-clockwise"""
    r = max(min(r, hx, hy), 1e-7)
    o = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        a = np.radians(np.linspace(a0, a0 + 90, seg + 1))
        o.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], -1))
    return np.concatenate(o)


def loft(prof, seg=6, cap_top=True, cap_bottom=False, flat=.012):
    """prof: list of (hx, hy, corner radius, z), from the outside bottom upwards. Returns v, q.
    Steps longer than `flat` get edges of their own, so that a flat face stays flat between two round edges"""
    prof = [tuple(float(x) for x in p) for p in prof]
    big = [math.hypot(a[0] - b[0], a[3] - b[3]) > flat for a, b in zip(prof, prof[1:])]
    rows, use = [prof[0]], []
    for i, p in enumerate(prof[1:]):
        if big[i] and i > 0 and not big[i - 1]:
            rows.append(prof[i])
        use.append((len(rows) - 1, len(rows)))
        rows.append(p)
        if big[i] and i + 2 < len(prof):
            rows.append(p)
    rings = [np.c_[round_rect(a, b, r, seg), np.full(4 * seg + 4, z)] for a, b, r, z in rows]
    n = len(rings[0])
    j = np.arange(n)
    j2 = (j + 1) % n
    q = [np.stack([a * n + j, a * n + j2, b * n + j2, b * n + j], -1) for a, b in use]
    for on, ring, flip in ((cap_top, len(rings) - 1, False), (cap_bottom, 0, True)):
        if on:
            k = len(rings) * n
            rings.append(rings[ring])                                    # points of its own: the lid is flat
            rings.append(np.repeat([[0, 0, rows[ring][3]]], n, 0))
            q.append(np.stack([k + j2, k + j, k + n + j, k + n + j] if flip else [k + j, k + j2, k + n + j, k + n + j], -1))
    return np.concatenate(rings), np.concatenate(q)


def blob(c, r, seg=24, rings=12, seed=0, rough=.12, flat=1.0):
    """an uneven drop or crumb round c, r = (x, y, z) half sizes"""
    rng = np.random.default_rng(seed)
    u = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    w = np.linspace(0, np.pi, rings + 1)
    U, W = np.meshgrid(u, w)
    d = np.stack([np.sin(W) * np.cos(U), np.sin(W) * np.sin(U), np.cos(W)], -1)
    k = np.ones(U.shape)
    for f in (1.3, 2.6, 5.1):
        a = rng.normal(size=(3, 3)) * f
        ph = rng.uniform(0, 6.28, 3)
        k += rough / f * 1.3 * np.sin(d @ a.T + ph).sum(-1)
    v = np.asarray(c) + d * k[..., None] * np.asarray(r) * (1, 1, flat)
    i, j = np.meshgrid(np.arange(rings), np.arange(seg), indexing="ij")
    j2 = (j + 1) % seg
    q = np.stack([i * seg + j, (i + 1) * seg + j, (i + 1) * seg + j2, i * seg + j2], -1).reshape(-1, 4)
    return v.reshape(-1, 3), q


# ------------------------------------------------------------------ pictures
def picture(name, a, data=True, half=True):
    """numpy (h, w, 3 or 4), row 0 at the bottom, linear -> Blender image kept in memory"""
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4, float_buffer=True, is_data=data)
    b = np.ones((h, w, 4), np.float32)
    b[..., :a.shape[2]] = a
    im.pixels.foreach_set(b.ravel())
    im.use_half_precision = half
    im.update()
    im.pack()
    return im


def load(path, data=True):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return im


def lamp(sc, name, pos, at, size, watt, colour=(1, 1, 1), size_y=None, spread=180, kind="AREA"):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = watt, colour
    if kind == "AREA":
        d.shape, d.size, d.size_y, d.spread = "RECTANGLE", size, size_y or size, math.radians(spread)
    elif kind == "SUN":
        d.angle = size
    ob = bpy.data.objects.new(name, d)
    sc.collection.objects.link(ob)
    from common.look import aim
    aim(ob, pos, at, (0, 0, 1) if abs(pos[0] - at[0]) + abs(pos[1] - at[1]) > 1e-6 else (0, 1, 0))
    return ob
