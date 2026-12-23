"""Shared tools of worlds 4 to 7: meshes from numpy, shaders written as sums, instancing with movement, sky dome, sun, haze.
Everything moves by the scene's own frame number (t = frame / 60), so any frame can be rendered alone."""
import math, os, sys
sys.path[:0] = [p for p in ("/root/work/wideopen/src", "/root/work/wideopen/worlds2", "/root/work/wideopen/worlds") if p not in sys.path]
import bpy, mathutils
import numpy as np
import look, clock, wkit, way

HERE = look.HERE
DOME = 418.0        # the ball of sky (wkit.SKY = 420 is the most)


# ---------------------------------------------------------------- numbers
def rng(seed):
    return np.random.default_rng(seed)


def ss(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def fbm(p, seed=0, octaves=4, gain=.5, lac=2.03):
    p = np.asarray(p, float); a, out, tot = 1.0, 0, 0
    for k in range(octaves):
        out = out + a * look.noise(p * lac ** k + k * 17.3, seed + k); tot += a; a *= gain
    return out / tot


def fbm2(x, y, scale, seed=0, octaves=4, gain=.5):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return fbm(np.stack([x.ravel() / scale, y.ravel() / scale, np.full(x.size, .37)], 1), seed, octaves, gain).reshape(x.shape)


def unit(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def quat_from_axes(x, y, z):
    """Rows x, y, z = where the thing's own axes point. (n, 3) each -> (n, 4) quaternions w, x, y, z."""
    m = np.stack([x, y, z], -1); t = m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]; q = np.empty((len(m), 4))
    c = np.stack([1 + t, 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2]], 1)
    k = c.argmax(1); s = 2 * np.sqrt(np.maximum(c[np.arange(len(m)), k], 1e-12)); a, b, d = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]
    e, f, h = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    full = np.stack([np.stack([s / 4, a / s, b / s, d / s], 1), np.stack([a / s, s / 4, e / s, f / s], 1), np.stack([b / s, e / s, s / 4, h / s], 1), np.stack([d / s, f / s, h / s, s / 4], 1)], 1)
    q = full[np.arange(len(m)), k]; return unit(q)


def frame(up, ahead):
    """Quaternions that point a thing's +y along `ahead` (made square to up) and its +z along `up`."""
    z = unit(up); y = unit(ahead - z * (ahead * z).sum(-1, keepdims=True)); x = np.cross(y, z); return quat_from_axes(x, y, z)


def qmul(a, b):
    w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0)
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)


def qaxis(axis, ang):
    ang = np.asarray(ang, float); a = unit(np.broadcast_to(axis, ang.shape + (3,))); return np.concatenate([np.cos(ang / 2)[..., None], a * np.sin(ang / 2)[..., None]], -1)


# ---------------------------------------------------------------- objects
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c


def mesh(name, v, f, mat=None, uv=None, attrs=None, into=None, smooth=True, mi=None, fuv=None):
    """v (n, 3); f = one array of quads or triangles, or a list of such arrays. uv per vertex (n, 2). attrs: name -> per vertex values (n,), (n, 3) or (n, 4)."""
    v = np.asarray(v, np.float32); fs = [np.asarray(x, np.int32) for x in (f if isinstance(f, (list, tuple)) else [f])]; fs = [x for x in fs if len(x)]
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    if fs:
        loops = np.concatenate([x.ravel() for x in fs]); sizes = np.concatenate([np.full(len(x), x.shape[1], np.int32) for x in fs]); starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
        me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops); me.polygons.add(len(sizes)); me.polygons.foreach_set("loop_start", starts)
        me.polygons.foreach_set("use_smooth", np.full(len(sizes), bool(smooth)))
        if mi is not None:
            me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
        if uv is not None:
            l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uv, np.float32)[loops].ravel())
        if fuv is not None:
            l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(fuv, np.float32).ravel())
    for k, a in (attrs or {}).items():
        a = np.asarray(a)
        if a.ndim == 1:
            t, key = ("INT", "value") if a.dtype.kind in "iu" else ("FLOAT", "value")
        elif a.shape[1] == 3:
            t, key = "FLOAT_VECTOR", "vector"
        else:
            t, key = ("QUATERNION", "value") if k == "rot" else ("FLOAT_COLOR", "color")
        at = me.attributes.new(k, t, "POINT"); at.data.foreach_set(key, a.astype(np.int32 if t == "INT" else np.float32).ravel())
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m is not None:
            me.materials.append(m)
    me.update(); me.validate(); o = bpy.data.objects.new(name, me)
    if into is not None:
        into.objects.link(o)
    return o


def join(parts):
    """[(v, f, uv or None, dict attrs)] with equal face size -> one."""
    vs, fs, us, at, n = [], [], [], {}, 0
    for v, f, u, a in parts:
        vs.append(v); fs.append(np.asarray(f) + n); us.append(u if u is not None else np.zeros((len(v), 2))); n += len(v)
        for k, x in (a or {}).items():
            at.setdefault(k, []).append(x)
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(us), {k: np.concatenate(x) for k, x in at.items()}


def grid_faces(nu, nv, closed=False):
    """Quads of a sheet of nu rows of nv points; closed joins the last point of a row to its first."""
    i = np.arange(nu - 1)[:, None]; j = np.arange(nv if closed else nv - 1)[None, :]; k = (j + 1) % nv
    return np.stack(np.broadcast_arrays(i * nv + j, i * nv + k, (i + 1) * nv + k, (i + 1) * nv + j), -1).reshape(-1, 4)


def tube(p, r, n=8, up=(0, 0, 1), cap=False):
    """A round rod along the points p with radius r (number or per point)."""
    p = np.asarray(p, float); r = np.broadcast_to(np.asarray(r, float), (len(p),)); t = unit(np.gradient(p, axis=0)); u = np.array(up, float)
    if abs(np.dot(t[0], u)) > .95:
        u = np.array([1.0, 0, 0])
    a = np.empty_like(p); u = unit(u - t[0] * np.dot(u, t[0]))
    for i in range(len(p)):
        u = unit(u - t[i] * np.dot(u, t[i])); a[i] = u
    b = np.cross(t, a); w = np.arange(n) * 2 * math.pi / n
    v = p[:, None] + r[:, None, None] * (a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    uv = np.stack(np.broadcast_arrays(w[None, :] / (2 * math.pi), L[:, None]), -1); return v.reshape(-1, 3), grid_faces(len(p), n, True), uv.reshape(-1, 2)


def lathe(prof, n=24):
    """prof: (k, 2) radius and height."""
    prof = np.asarray(prof, float); w = np.arange(n) * 2 * math.pi / n
    v = np.stack([prof[:, :1] * np.cos(w), prof[:, :1] * np.sin(w), np.broadcast_to(prof[:, 1:], (len(prof), n))], -1)
    uv = np.stack(np.broadcast_arrays(w[None] / (2 * math.pi), np.linspace(0, 1, len(prof))[:, None]), -1); return v.reshape(-1, 3), grid_faces(len(prof), n, True), uv.reshape(-1, 2)


def disc(R, rings=10, n=144, y=0.0):
    """A round upright sheet facing -y, middle at 0."""
    q = np.linspace(0, 1, rings) * R; q[0] = 1e-4; w = np.arange(n) * 2 * math.pi / n; v = np.stack([q[:, None] * np.cos(w), np.full((rings, n), y), q[:, None] * np.sin(w)], -1); uv = np.stack(np.broadcast_arrays(w[None] / (2 * math.pi), (q / R)[:, None]), -1)
    return v.reshape(-1, 3), grid_faces(rings, n, True), uv.reshape(-1, 2)


def empty(name, into, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.empty_display_size = .5; o.location = loc; into.objects.link(o); o.parent = parent; return o


# ---------------------------------------------------------------- shaders and geometry nodes as arithmetic
class X:
    def __init__(s, g, k):
        s.g, s.k = g, k

    @property
    def vec(s):
        return s.k.type in ("VECTOR", "RGBA", "ROTATION")

    def _2(a, op, b, swap=False):
        v = a.vec or (isinstance(b, X) and b.vec) or isinstance(b, (tuple, list, np.ndarray)); p, q = (b, a) if swap else (a, b)
        return a.g.vm(op, p, q) if v else a.g.m(op, p, q)

    def __add__(a, b): return a._2("ADD", b)
    def __radd__(a, b): return a._2("ADD", b, True)
    def __sub__(a, b): return a._2("SUBTRACT", b)
    def __rsub__(a, b): return a._2("SUBTRACT", b, True)
    def __mul__(a, b):
        if a.vec and not isinstance(b, (tuple, list, np.ndarray)) and not (isinstance(b, X) and b.vec):
            return a.g.scale(a, b)
        if not a.vec and isinstance(b, X) and b.vec:
            return a.g.scale(b, a)
        return a._2("MULTIPLY", b)
    __rmul__ = __mul__
    def __truediv__(a, b): return a._2("DIVIDE", b)
    def __rtruediv__(a, b): return a._2("DIVIDE", b, True)
    def __pow__(a, b): return a.g.m("POWER", a, b)
    def __neg__(a): return a * -1.0
    @property
    def x(s): return s.g.n("ShaderNodeSeparateXYZ", {0: s})[0]
    @property
    def y(s): return s.g.n("ShaderNodeSeparateXYZ", {0: s})[1]
    @property
    def z(s): return s.g.n("ShaderNodeSeparateXYZ", {0: s})[2]


class N:
    def __init__(s, g, n):
        s.g, s.n = g, n

    def __getitem__(s, k):
        return X(s.g, s.n.outputs[k])


class G:
    """A node tree you write as sums. g.n(type, {input name or number: value or X}, property=value)[output]"""
    def __init__(s, tree):
        s.t = tree; s.count = 0; s.shift = 0                # frames to add to the clock of this tree (time())

    def n(s, kind, ins=None, **props):
        n = s.t.nodes.new(kind); s.count += 1; n.location = (s.count % 30 * 180, -(s.count // 30) * 300)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (ins or {}).items():
            if v is None:
                continue
            i = n.inputs[k]
            if isinstance(v, N):
                v = v[0]
            if isinstance(v, X):
                s.t.links.new(v.k, i)
            elif isinstance(v, (tuple, list, np.ndarray)):
                v = [float(a) for a in v]; i.default_value = v + [1.0] if i.type == "RGBA" and len(v) == 3 else v
            elif i.type in ("VECTOR", "RGBA") and isinstance(v, (int, float)):
                i.default_value = [v] * 3 + ([1.0] if i.type == "RGBA" else [])
            else:
                i.default_value = v
        return N(s, n)

    def m(s, op, a, b=None, c=None, clamp=False):
        return s.n("ShaderNodeMath", {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp)[0]

    def vm(s, op, a, b=None):
        return s.n("ShaderNodeVectorMath", {0: a, 1: b}, operation=op)[1 if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else 0]

    def scale(s, v, f):
        n = s.n("ShaderNodeVectorMath", {0: v}, operation="SCALE")
        if isinstance(f, X):
            s.t.links.new(f.k, n.n.inputs["Scale"])
        else:
            n.n.inputs["Scale"].default_value = f
        return n[0]

    def dot(s, a, b): return s.vm("DOT_PRODUCT", a, b)
    def unit(s, a): return s.vm("NORMALIZE", a)
    def length(s, a): return s.vm("LENGTH", a)
    def sin(s, a): return s.m("SINE", a)
    def cos(s, a): return s.m("COSINE", a)
    def abs(s, a): return s.m("ABSOLUTE", a)
    def fract(s, a): return s.m("FRACT", a)
    def max(s, a, b): return s.m("MAXIMUM", a, b)
    def min(s, a, b): return s.m("MINIMUM", a, b)
    def clamp(s, a): return s.m("ADD", a, 0.0, clamp=True)
    def exp(s, a): return s.m("EXPONENT", a)
    def xyz(s, x=0.0, y=0.0, z=0.0): return s.n("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z})[0]

    def step(s, a, b, x, lo=0.0, hi=1.0):
        """Soft step: lo below a, hi above b."""
        return s.n("ShaderNodeMapRange", {"Value": x, "From Min": a, "From Max": b, "To Min": lo, "To Max": hi}, interpolation_type="SMOOTHSTEP")[0]

    def lin(s, a, b, x, lo=0.0, hi=1.0):
        return s.n("ShaderNodeMapRange", {"Value": x, "From Min": a, "From Max": b, "To Min": lo, "To Max": hi})[0]

    def mix(s, a, b, f, how="MIX"):
        """Colours."""
        return s.n("ShaderNodeMix", {0: f, 6: a, 7: b}, data_type="RGBA", blend_type=how, clamp_factor=True)[2]

    def mixf(s, a, b, f):
        return s.n("ShaderNodeMix", {0: f, 2: a, 3: b}, data_type="FLOAT")[0]

    def ramp(s, f, stops, how="EASE"):
        n = s.n("ShaderNodeValToRGB", {0: f}); r = n.n.color_ramp; r.interpolation = how
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p
        for e, (p, c) in zip(r.elements, stops):
            e.color = (*c, 1) if len(c) == 3 else c
        return n[0]

    def noise(s, p, scale=1.0, detail=4.0, rough=.5, distort=0.0, dims="3D", w=None):
        n = s.n("ShaderNodeTexNoise", {"Vector": p, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": distort}, noise_dimensions=dims)
        if w is not None:
            s.t.links.new(w.k, n.n.inputs["W"]) if isinstance(w, X) else setattr(n.n.inputs["W"], "default_value", w)
        return n[0]

    def noise3(s, p, scale=1.0, detail=4.0, rough=.5):
        """Three noises as a vector, -.5 to .5."""
        return s.n("ShaderNodeTexNoise", {"Vector": p, "Scale": scale, "Detail": detail, "Roughness": rough})[1] - (.5, .5, .5)

    def vor(s, p, scale=1.0, rand=1.0, **k):
        return s.n("ShaderNodeTexVoronoi", {"Vector": p, "Scale": scale, "Randomness": rand}, **k)

    def white(s, p):
        return s.n("ShaderNodeTexWhiteNoise", {"Vector": p}, noise_dimensions="3D")

    def attr(s, name, what=2, instancer=False):
        """what: 0 colour, 1 vector, 2 number."""
        return s.n("ShaderNodeAttribute", attribute_name=name, attribute_type="INSTANCER" if instancer else "GEOMETRY")[what]

    # shaders only
    def geo(s, k): return s.n("ShaderNodeNewGeometry")[k]
    def here(s): return s.n("ShaderNodeNewGeometry")["Position"]
    def view(s): return s.n("ShaderNodeNewGeometry")["Incoming"]
    def normal(s): return s.n("ShaderNodeNewGeometry")["Normal"]
    def uv(s): return s.n("ShaderNodeTexCoord")["UV"]
    def own(s): return s.n("ShaderNodeTexCoord")["Object"]
    def rand(s): return s.n("ShaderNodeObjectInfo")["Random"]
    def path(s, k): return s.n("ShaderNodeLightPath")[k]
    def time(s):
        """Film seconds in a shader: follows the frame number."""
        v = s.n("ShaderNodeValue"); f = v.n.outputs[0].driver_add("default_value"); f.driver.expression = f"(frame+{s.shift:g})/60" if s.shift else "frame/60"; return v[0]

    def bump(s, h, strength=.5, dist=.02, normal=None):
        return s.n("ShaderNodeBump", {"Height": h, "Strength": strength, "Distance": dist, "Normal": normal})[0]

    def pbr(s, base=(.5, .5, .5), rough=.5, normal=None, **k):
        """Principled. Extra inputs by name with _ for a blank: Metallic, Subsurface_Weight ..."""
        i = {"Base Color": base, "Roughness": rough, "Normal": normal}; i.update({a.replace("_", " "): b for a, b in k.items()}); return s.n("ShaderNodeBsdfPrincipled", i)[0]

    def glow(s, c, e=1.0): return s.n("ShaderNodeEmission", {0: c, 1: e})[0]
    def through(s, c, normal=None): return s.n("ShaderNodeBsdfTranslucent", {"Color": c, "Normal": normal})[0]
    def clear(s, c=(1, 1, 1)): return s.n("ShaderNodeBsdfTransparent", {0: c})[0]
    def gloss(s, c=(1, 1, 1), rough=.05, normal=None): return s.n("ShaderNodeBsdfAnisotropic", {"Color": c, "Roughness": rough, "Normal": normal})[0]
    def blend(s, a, b, f): return s.n("ShaderNodeMixShader", {0: f, 1: a, 2: b})[0]
    def plus(s, a, b): return s.n("ShaderNodeAddShader", {0: a, 1: b})[0]
    def fres(s, ior=1.33, normal=None): return s.n("ShaderNodeFresnel", {"IOR": ior, "Normal": normal})[0]


def gust(g):
    """0..1 in a shader of scattered plants: how far the wave of wind has bent this one (same swing as `sway`)."""
    return g.sin((g.attr("sw_f", 2, True) * g.time() + g.attr("sw_p", 2, True)) * (2 * math.pi)) * .5 + .5


def golden(g, d):
    """Liquid light, all round us: a white-hot heart straight ahead (+y, about 9), warm yellow round it, deep amber, red-brown at the edges of the picture.
    Fine bright lines and a few hundred sparks turn slowly and stream outward past us. d = the direction we look in. No blue in it: our AgX look turns gold with blue into beige."""
    T = g.time(); th = g.m("ARCCOSINE", g.min(g.max(d.y, -1.0), 1.0)); r = g.max(th, .012); lg = g.m("LOGARITHM", r, math.e); k = 1.0 / g.max(g.length(g.xyz(d.x, 0.0, d.z)), .0005); a = g.m("ARCTAN2", d.z, d.x) + lg * .45 + T * .22
    # a tunnel in the logarithm of the distance from the middle: things keep their shape while they grow and run outward
    P = g.xyz(g.cos(a), g.sin(a), lg * .62 - T * .62); w = g.noise3(P * 1.5 + g.xyz(0.0, 0.0, T * .10), 1.0, 3); q = P + w * 1.1; n = g.noise(q, 1.7, 5, .56)
    l1 = (1.0 - g.abs(g.noise(q * 1.0, 2.3, 3, .5) * 2.0 - 1.0)) ** 22.0; l2 = (1.0 - g.abs(g.noise(q + (3.1, 1.7, .4), 4.6, 3, .5) * 2.0 - 1.0)) ** 18.0; web = g.exp(g.vor(P + w * .55, 3.4, feature="DISTANCE_TO_EDGE")[0] * -26.0) * g.step(.40, .66, g.noise(P, 1.3, 2)); line = l1 * 1.0 + l2 * .55 + web * .55
    v = g.vor(P, 17.0); tw = g.fract(v[1].x * 7.0 + T * (.9 + .8 * v[1].y)); spark = g.step(.085, .02, v[0]) * g.step(.0, .25, tw) * g.step(1.0, .45, tw) * g.step(.03, .10, r)
    base = .085 * r ** -1.5 * (1.0 - .82 * g.step(.22, .95, r)) + .012; base = base / (1.0 + base * .055); beat = 1.0 + .10 * g.sin(lg * 3.0 - T * (2 * math.pi / (2 * clock.MUSIC)))
    e = g.min(base * (.30 + 1.5 * n ** 1.4 * 1.15) * beat + line * (.035 + .95 * base) + spark * 9.0, 12.0)
    tone = g.ramp((g.m("LOGARITHM", e, 2.0) + 6.0) / 9.6, [(0, (1.0, .10, 0.0)), (.28, (1.0, .17, 0.0)), (.45, (1.0, .28, 0.0)), (.60, (1.0, .42, 0.0)), (.73, (1.0, .59, .01)), (.86, (1.0, .74, .10)), (1, (1.0, .88, .48))], "LINEAR"); return g.scale(tone, e)


def hsv(h, s=1.0, v=1.0):
    h, s, v = np.broadcast_arrays(np.asarray(h, float) % 1, s, v); k = (np.stack([h * 6 + 5, h * 6 + 3, h * 6 + 1], -1)) % 6
    return v[..., None] - (v * s)[..., None] * np.clip(np.minimum(k, 4 - k), 0, 1)


def lin(c):
    """'#rrggbb' or 0..1 screen colour -> linear light."""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = np.asarray(c, float); return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).tolist())


class World:
    """One world round its own origin. sun: direction towards the sun (azimuth right of ahead, height, in degrees)."""
    def __init__(s, n, name, sun, haze, haze_sun, density, start=0.0, reach=8.0, most=1.0, eye=4.0):
        """eye: how high the way in lies above z = 0 of the numbers used in the builder. The root is lowered by it, so that we enter at (0, 0, 0)."""
        s.n, s.id = n, f"worlds2_{n}"; s.name = name; s.c = coll(s.id); s.kit = coll(s.id + "_parts"); s.kit.hide_render = s.kit.hide_viewport = False
        a, h = map(math.radians, sun); s.sun = np.array([math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)])
        s.eye = eye; s.root = empty(s.id + "_origin", s.c, (0, 0, -eye)); s.gates = []; s.root["sun"] = s.sun.tolist(); s.lights = []
        s.air = dict(col=haze, sun=haze_sun, dens=density, start=start, reach=reach, most=most); s.air_group = s._air()

    def _air(s):
        """Haze without a volume: whatever is far away takes on the colour of the air, warmer towards the sun. Works through mirrors and through the petals (it counts from the last surface that sent the ray on)."""
        t = bpy.data.node_groups.new(s.id + "_air", "ShaderNodeTree"); t.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader"); t.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
        g = G(t); i = g.n("NodeGroupInput"); o = g.n("NodeGroupOutput"); a = s.air; lp = g.n("ShaderNodeLightPath")
        far = g.max(lp["Ray Length"] - a["start"], 0.0) * a["dens"]
        k = (1.0 - g.exp(far * -1.0)) * a["most"] * (1.0 - lp["Is Diffuse Ray"]) * (1.0 - lp["Is Shadow Ray"])
        glow = g.max(g.dot(g.view(), (-s.sun).tolist()), 0.0) ** a["reach"]
        t.links.new(g.blend(i[0], g.glow(g.mix(a["col"], a["sun"], glow), 1.0), k).k, o.n.inputs[0]); return t

    def mat(s, name, air=True):
        """-> (material, graph, finish(shader))"""
        m = bpy.data.materials.new(f"{s.id}_{name}"); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); m.cycles.emission_sampling = "NONE"

        def finish(sh, disp=None):
            if air:
                n = g.n("ShaderNodeGroup", node_tree=s.air_group); g.t.links.new(sh.k, n.n.inputs[0]); sh = n[0]
            g.n("ShaderNodeOutputMaterial", {"Surface": sh, "Displacement": disp}); return m
        return m, g, finish

    def key(s, strength, colour, size=6.0, dist=385.0, name="sun", way=None):
        """The key light: a small ball inside the dome, far away, so that no other world is lit by it. strength = like a sun lamp (watts per square metre)."""
        d = bpy.data.lights.new(f"{s.id}_{name}", "POINT"); d.shadow_soft_size = size; d.color = colour; d.energy = strength * 4 * math.pi * dist ** 2 * LAMP
        o = bpy.data.objects.new(d.name, d); w = s.sun if way is None else unit(way); o.location = w * dist; o.parent = s.root; s.c.objects.link(o); o.visible_camera = False; s.lights.append(o); return o

    def portal(s, g):
        """The hole into the next world, as a shader."""
        return X(g, wkit.portal(g.t))

    def out(s, path, exit_=(0, 0, 0), views=()):
        """What the flower needs (worlds/NOTES.md). path and views in the builder's numbers (z = 0 is the ground)."""
        dn = lambda p: (float(p[0]), float(p[1]), float(p[2]) - s.eye)
        for o in s.gates:                                      # water and polished stone do not mirror the opening: at that angle it would show a blown-out piece of the next world
            o.visible_glossy = s.n == 6                            # (in the cave a bright patch would stand in the pool without it)
        return dict(col=s.c, path=[dn(p) for p in path], exit=exit_, gates=s.gates, views=[wkit.pose(dn(p), *r) for p, r in views], W=s)

    def lamp(s, name, loc, watts, colour, size=.5, kind="POINT"):
        d = bpy.data.lights.new(f"{s.id}_{name}", kind); d.color = colour; d.energy = watts
        if kind == "AREA":
            d.shape = "DISK"; d.size = size
        else:
            d.shadow_soft_size = size
        if name == "face":                                      # fills the faces of those who greet us; throws no shadow of its own on the wall behind
            d.use_shadow = False
        o = bpy.data.objects.new(d.name, d); o.location = loc; o.parent = s.root; s.c.objects.link(o); o.visible_camera = False; s.lights.append(o); return o

    def dome(s, paint, segs=64, fill=1.0):
        """paint(g, d) -> colour X; d = the direction we look in. fill: how much of the sky's light falls on dull things (below 1 = deeper shade)."""
        th = np.linspace(0, math.pi, 33); ph = np.arange(segs) * 2 * math.pi / segs
        v = DOME * np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.broadcast_to(np.cos(th)[:, None], (33, segs))], -1)
        m, g, fin = s.mat("sky", air=False); d = g.view() * -1.0; fin(g.glow(paint(g, d), 1.0 - g.path("Is Diffuse Ray") * (1.0 - fill)))
        o = mesh(s.id + "_sky", v.reshape(-1, 3), grid_faces(33, segs, True), m); s.c.objects.link(o); o.parent = s.root; o.visible_shadow = False; return o

    def add(s, o):
        if o.name not in s.c.objects:
            s.c.objects.link(o)
        if o.parent is None:
            o.parent = s.root
        return o

    def part(s, o, group):
        """Puts a thing into a set of things to be instanced (not itself in the picture)."""
        c = bpy.data.collections.get(f"{s.id}_{group}") or bpy.data.collections.new(f"{s.id}_{group}"); c.objects.link(o); return c

    def scatter(s, name, what, p, rot, scl, idx=None, col=None, sway=None, bob=None, vel=None, extra=None):
        """Instances of the objects of collection `what` (in order of their names) at p. rot quaternions, scl (n,) or (n, 3).
        sway = (axis (3,) or (n, 3) in the thing's own frame, amp in radians, beats per swing, phase 0..1 per point)
        bob = (vector (n, 3), beats per swing, phase); vel = (n, 3) metres a second, counted from about 2.5 s before we fly by (before 46.5 s, for the petals of the flower, from 45 s)."""
        p = np.asarray(p, float); n = len(p); scl = np.asarray(scl, float); scl = np.repeat(scl[:, None], 3, 1) if scl.ndim == 1 else scl
        A = dict(rot=np.asarray(rot, float).reshape(n, 4), scl=scl, idx=(np.zeros(n) if idx is None else np.asarray(idx)).astype(np.int32), col=np.ones((n, 4)) if col is None else (np.c_[col, np.ones(n)] if np.shape(col)[1] == 3 else col))
        if sway is not None:
            ax, amp, beats, ph = sway; A.update(sw_axis=np.broadcast_to(np.asarray(ax, float), (n, 3)).copy(), sw_amp=np.broadcast_to(np.asarray(amp, float), (n,)).copy(), sw_f=np.broadcast_to(1 / (np.asarray(beats, float) * clock.MUSIC), (n,)).copy(), sw_p=np.broadcast_to(np.asarray(ph, float), (n,)).copy())
        if bob is not None:
            ve, beats, ph = bob; A.update(bo_v=np.broadcast_to(np.asarray(ve, float), (n, 3)).copy(), bo_f=np.broadcast_to(1 / (np.asarray(beats, float) * clock.MUSIC), (n,)).copy(), bo_p=np.broadcast_to(np.asarray(ph, float), (n,)).copy())
        if vel is not None:
            A.update(vel=np.broadcast_to(np.asarray(vel, float), (n, 3)).copy())
        A.update(extra or {}); o = mesh(f"{s.id}_{name}", p, [], attrs=A); s.add(o); m = o.modifiers.new("scatter", "NODES"); m.node_group = _scatter_tree(f"{s.id}_{name}", what, sway is not None, bob is not None, vel is not None, LATE[s.n]); return o


def shafts(W, name, tops, down, length, width, colour, strength, seed=0, look_dir=(0, 1, 0)):
    """Beams of light in the air, without a volume: thin sheets that only add light, soft at the sides, uneven inside like real haze."""
    r = rng(seed); dn = unit(np.asarray(down, float)); side = unit(np.cross(dn, look_dir)); tops = np.asarray(tops, float); n = len(tops); L, Wd = np.broadcast_to(length, (n,)), np.broadcast_to(width, (n,)); st = np.broadcast_to(strength, (n,)); nu, nv = 9, 14
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing="ij"); P, F, U, S_ = [], [], [], []
    for i in range(n):
        P.append((tops[i] + dn * L[i] * v[..., None] + side * Wd[i] * u[..., None] * (.55 + .45 * v[..., None])).reshape(-1, 3)); F.append(grid_faces(nu, nv) + i * nu * nv); U.append(np.stack([u * .5 + .5, v], -1).reshape(-1, 2)); S_.append(np.full(nu * nv, st[i] * r.uniform(.6, 1.2)))
    m, g, _ = W.mat(name, air=False); q = g.uv(); x = (q.x - .5) * 2.0; soft = g.step(1.0, .0, g.abs(x)) ** 1.5 * g.step(0, .18, q.y) * g.step(1.0, .45, q.y); st_ = g.noise(g.xyz(q.x * 7.0 + g.attr("st") * 31.0, q.y * .7, 0.0), 1.0, 4, .6); T = g.time(); mo = g.noise(g.here() * .55 + g.xyz(0.0, T * .15, T * -.1), 1.0, 4, .55)
    cam = g.path("Is Camera Ray"); k = soft * g.step(.30, .75, st_) * g.lin(.25, .75, mo, .35, 1.25) * g.attr("st") * cam; g.n("ShaderNodeOutputMaterial", {"Surface": g.plus(g.clear(), g.glow(colour, k))}); o = W.add(mesh(f"{W.id}_{name}", np.concatenate(P), np.concatenate(F), m, np.concatenate(U), dict(st=np.concatenate(S_)))); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o


def key_turn(objs, quat, ks, f0):
    """Keys the turning of many things at once. quat(o, k) -> quaternion; ks = one k per film frame from f0 on."""
    for o in objs:
        q = np.array([quat(o, float(k)) for k in ks]); s = np.sign((q[1:] * q[:-1]).sum(1)); q[1:] *= np.cumprod(np.where(s == 0, 1, s))[:, None]; look.keys(o, "rotation_quaternion", f0, q)


LAMP = 1.0      # set by calibrate(): what a point lamp needs to match a sun lamp


LATE = {n: (way.ENTER[n] + way.ENTER[n + 1]) / 120 - t for n, t in ((4, 47.517), (5, 47.958), (6, 48.392), (7, 48.825))}; LATE[8] = 0.0      # how much later than first planned we fly through: what drifts starts later by that much and is where it was meant to be


def _scatter_tree(name, what, sway, bob, vel, late=0.0):
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); t.is_modifier = True; t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    g = G(t); i = g.n("NodeGroupInput"); o = g.n("NodeGroupOutput")

    def at(k, kind="FLOAT"):
        return g.n("GeometryNodeInputNamedAttribute", {"Name": k}, data_type=kind)[0]
    T = g.n("GeometryNodeInputSceneTime")["Frame"] / 60.0 if sway or bob or vel else None; geo = i[0]; rot = at("rot", "QUATERNION")
    if sway:
        a = at("sw_amp") * g.sin((at("sw_f") * T + at("sw_p")) * (2 * math.pi)); q = g.n("FunctionNodeAxisAngleToRotation", {"Axis": at("sw_axis", "FLOAT_VECTOR"), "Angle": a})[0]
        rot = g.n("FunctionNodeRotateRotation", {"Rotation": rot, "Rotate By": q}, rotation_space="LOCAL")[0]
    off = None
    if bob:
        off = at("bo_v", "FLOAT_VECTOR") * g.sin((at("bo_f") * T + at("bo_p")) * (2 * math.pi))
    if vel:
        d = at("vel", "FLOAT_VECTOR") * (T - 45.0 - g.m("GREATER_THAN", T, 46.5) * late); off = d if off is None else off + d
    if off is not None:
        geo = g.n("GeometryNodeSetPosition", {"Geometry": geo, "Offset": off})[0]
    c = g.n("GeometryNodeCollectionInfo", {"Collection": what, "Separate Children": True, "Reset Children": True}, transform_space="ORIGINAL")
    ins = g.n("GeometryNodeInstanceOnPoints", {"Points": geo, "Instance": c[0], "Pick Instance": True, "Instance Index": at("idx", "INT"), "Rotation": rot, "Scale": at("scl", "FLOAT_VECTOR")})
    t.links.new(ins[0].k, o.n.inputs[0]); return t


# ---------------------------------------------------------------- pictures
def look_from(pos, to, hfov=70, focus=None, fstop=8):
    pos, to = np.asarray(pos, float), np.asarray(to, float); f = unit(to - pos); r = unit(np.cross(f, [0, 0, 1.0])); u = np.cross(r, f); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, pos
    return dict(m=m, hfov=hfov, focus=focus, fstop=fstop)


def points(c):
    n = 0
    for o in c.all_objects:
        if o.type == "MESH":
            n += len(o.data.vertices)
    return n
