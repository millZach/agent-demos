"""Small helpers for the `eye` part: meshes, hairs and points from numpy, and a short way to write shader nodes."""
import math
import bpy
import numpy as np

TAU = 2 * math.pi


# ------------------------------------------------------------------ geometry
def link(o, col=None):
    (col or bpy.context.scene.collection).objects.link(o); return o


def collection(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def _attr(data, name, v, domain="POINT"):
    v = np.asarray(v, np.float32)
    if v.ndim == 1:
        a = data.attributes.new(name, "FLOAT", domain); a.data.foreach_set("value", v)
    else:
        a = data.attributes.new(name, "FLOAT_VECTOR", domain); a.data.foreach_set("vector", v[:, :3].ravel())


def mesh(name, v, f, mat=None, smooth=True, attrs=None, col=None, loc=(0, 0, 0), data=False):
    """v (n,3), f (m,3 or 4) index array or a list of such arrays."""
    fs = f if isinstance(f, (list, tuple)) else [f]
    fs = [np.asarray(x, np.int32) for x in fs if len(x)]
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    loops = np.concatenate([x.ravel() for x in fs]); sizes = np.concatenate([np.full(len(x), x.shape[1], np.int32) for x in fs])
    me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops); me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(sizes), bool))
    else:
        me.shade_flat()
    for k, a in (attrs or {}).items():
        _attr(me, k, a)
    me.update(calc_edges=True); me.validate()
    if mat:
        me.materials.append(mat)
    if data:
        return me
    o = bpy.data.objects.new(name, me); o.location = loc; return link(o, col)


def grid_faces(nu, nv, wrap_u=False, wrap_v=False, flip=False):
    """Quads of a grid stored as index = i * nv + j."""
    i = np.arange(nu if wrap_u else nu - 1); j = np.arange(nv if wrap_v else nv - 1); i, j = [x.ravel() for x in np.meshgrid(i, j, indexing="ij")]
    a, b = (i + 1) % nu, (j + 1) % nv; q = np.stack([i * nv + j, a * nv + j, a * nv + b, i * nv + b], 1)
    return q[:, ::-1] if flip else q


def hairs(name, P, rad, mat=None, attrs=None, col=None, loc=(0, 0, 0)):
    """P (n, k, 3) points of n hairs, rad (n, k) or (k,), attrs {name: (n,k), (n,k,3) or (n,) / (n,3)}."""
    n, k = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n)
    c.position_data.foreach_set("vector", np.asarray(P, np.float32).ravel())
    a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    a.data.foreach_set("value", np.broadcast_to(np.asarray(rad, np.float32), (n, k)).ravel().copy())
    along = np.broadcast_to(np.linspace(0, 1, k, dtype=np.float32), (n, k)); _attr(c, "along", along.ravel())
    for key, v in (attrs or {}).items():
        v = np.asarray(v, np.float32)
        if v.shape[:2] == (n, k):
            v = v.reshape(n * k, -1)
        else:
            v = np.repeat(v.reshape(n, -1), k, 0)
        _attr(c, key, v[:, 0] if v.shape[1] == 1 else v)
    if mat:
        c.materials.append(mat)
    o = bpy.data.objects.new(name, c); o.location = loc; return link(o, col)


def points(name, P, rad, mat=None, attrs=None, col=None, loc=(0, 0, 0)):
    p = bpy.data.pointclouds.new(name); p.resize(len(P)); a = p.attributes.get("position") or p.attributes.new("position", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.asarray(P, np.float32).ravel()); r = p.attributes.get("radius") or p.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.broadcast_to(np.asarray(rad, np.float32), (len(P),)).copy())
    for key, v in (attrs or {}).items():
        _attr(p, key, v)
    if mat:
        p.materials.append(mat)
    o = bpy.data.objects.new(name, p); o.location = loc; return link(o, col)


def tubes(P, R, m=8, cap=True):
    """Round tubes along paths. P (n, k, 3), R (n, k). Gives v, f, and per vertex (tube index, along 0..1, around 0..1)."""
    n, k = P.shape[:2]; T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-12
    ref = np.where(np.abs(T[:, :1, 2:3]) > .9, [[[1., 0, 0]]], [[[0, 0, 1.]]]); U = np.empty_like(P)
    u = np.cross(ref[:, 0], T[:, 0]); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-12
    for j in range(k):
        u = u - T[:, j] * (u * T[:, j]).sum(1, keepdims=True); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-12; U[:, j] = u
    V = np.cross(T, U); a = np.arange(m) * TAU / m
    v = P[:, :, None] + R[:, :, None, None] * (U[:, :, None] * np.cos(a)[None, None, :, None] + V[:, :, None] * np.sin(a)[None, None, :, None])
    base = grid_faces(k, m, wrap_v=True); f = (base[None] + (np.arange(n) * k * m)[:, None, None]).reshape(-1, 4)
    idx = np.repeat(np.arange(n), k * m); al = np.tile(np.repeat(np.linspace(0, 1, k), m), n); ar = np.tile(np.arange(m) / m, n * k)
    return v.reshape(-1, 3), f, idx, al, ar


def scatter(v, f, M, t):
    """Real copies of one small mesh: M (n,3,3) matrices, t (n,3) places. Gives v, f, copy index."""
    n = len(t); V = np.einsum("nij,kj->nki", M, v) + t[:, None]; F = (np.asarray(f)[None] + (np.arange(n) * len(v))[:, None, None]).reshape(-1, np.asarray(f).shape[1])
    return V.reshape(-1, 3), F, np.repeat(np.arange(n), len(v))


def ico(sub=2):
    import bmesh
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); v = np.array([x.co[:] for x in b.verts]); f = np.array([[x.index for x in q.verts] for q in b.faces]); b.free()
    return v, f


def rot(axis, ang):
    """(n,3) axes, (n,) angles -> (n,3,3)"""
    axis = np.broadcast_to(np.asarray(axis, float), (len(ang), 3)); axis = axis / np.linalg.norm(axis, axis=1, keepdims=True); c, s = np.cos(ang), np.sin(ang); x, y, z = axis.T; C = 1 - c
    return np.stack([np.stack([c + x * x * C, x * y * C - z * s, x * z * C + y * s], 1), np.stack([y * x * C + z * s, c + y * y * C, y * z * C - x * s], 1), np.stack([z * x * C - y * s, z * y * C + x * s, c + z * z * C], 1)], 1)


def ss(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def bump(x, c, w):
    return np.exp(-((np.asarray(x) - c) / w) ** 2)


# ------------------------------------------------------------------ shader nodes
class S:
    """A socket with arithmetic. Vectors are marked so that the right node is used."""
    def __init__(s, g, sock, vec=False):
        s.g, s.k, s.vec = g, sock, vec

    def _b(a, op, b, swap=False):
        if swap:
            return a.g.math(op, b, a)
        return a.g.math(op, a, b)

    def __add__(a, b): return a._b("ADD", b)
    def __radd__(a, b): return a._b("ADD", b, True)
    def __sub__(a, b): return a._b("SUBTRACT", b)
    def __rsub__(a, b): return a._b("SUBTRACT", b, True)
    def __mul__(a, b): return a._b("MULTIPLY", b)
    def __rmul__(a, b): return a._b("MULTIPLY", b, True)
    def __truediv__(a, b): return a._b("DIVIDE", b)
    def __rtruediv__(a, b): return a._b("DIVIDE", b, True)
    def __pow__(a, b): return a._b("POWER", b)
    def __neg__(a): return a * -1

    @property
    def x(s): return s.g.split(s)[0]
    @property
    def y(s): return s.g.split(s)[1]
    @property
    def z(s): return s.g.split(s)[2]


class G:
    """Builds one material (or world). g = G("name"); ...; g.out(shader)"""
    def __init__(s, name, tree=None):
        if tree is None:
            s.mat = bpy.data.materials.new(name); tree = s.mat.node_tree
        s.t = tree; tree.nodes.clear(); s._sp = {}

    def node(s, kind, _out=0, _vec=False, **kw):
        n = s.t.nodes.new("ShaderNode" + kind); ins = {}
        for k, v in kw.items():
            if hasattr(n, k) and k not in ("color",):
                setattr(n, k, v)
            else:
                ins[k.replace("_", " ")] = v
        for k, v in ins.items():
            s.set(n, k, v)
        n._k = None if False else None
        return n

    def set(s, n, name, v):
        i = n.inputs[name] if not isinstance(name, int) else n.inputs[name]
        if v is None:
            return
        if isinstance(v, S):
            s.t.links.new(v.k, i)
        elif isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, i)
        elif i.type == "RGBA":
            i.default_value = (*tuple(v)[:3], 1) if hasattr(v, "__len__") else (v, v, v, 1)
        elif i.type == "VECTOR":
            i.default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v)
        else:
            i.default_value = v

    def math(s, op, a, b=None, c=None, clamp=False):
        vec = any((isinstance(q, S) and q.vec) or (hasattr(q, "__len__") and not isinstance(q, S)) for q in (a, b, c) if q is not None)
        if vec:
            n = s.t.nodes.new("ShaderNodeVectorMath")
            if op == "POWER":
                n.operation = "POWER"
            else:
                n.operation = op
            for i, q in enumerate((a, b, c)):
                if q is not None:
                    if op == "SCALE" and i == 1:
                        s.set(n, "Scale", q)
                    else:
                        s.set(n, i, q)
            fl = op in ("LENGTH", "DISTANCE", "DOT_PRODUCT"); return S(s, n.outputs[1 if fl else 0], not fl)
        n = s.t.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b, c)):
            if q is not None:
                s.set(n, i, q)
        return S(s, n.outputs[0])

    def sin(s, a): return s.math("SINE", a)
    def cos(s, a): return s.math("COSINE", a)
    def abs(s, a): return s.math("ABSOLUTE", a)
    def min(s, a, b): return s.math("MINIMUM", a, b)
    def max(s, a, b): return s.math("MAXIMUM", a, b)
    def frac(s, a): return s.math("FRACT", a)
    def clamp(s, a): return s.math("ADD", a, 0.0, clamp=True)
    def length(s, a): return s.math("LENGTH", a)
    def dot(s, a, b): return s.math("DOT_PRODUCT", a, b)

    def split(s, v):
        key = v.k.as_pointer()
        if key not in s._sp:
            n = s.t.nodes.new("ShaderNodeSeparateXYZ"); s.t.links.new(v.k, n.inputs[0]); s._sp[key] = [S(s, o) for o in n.outputs]
        return s._sp[key]

    def xyz(s, x=0., y=0., z=0.):
        n = s.t.nodes.new("ShaderNodeCombineXYZ"); s.set(n, 0, x); s.set(n, 1, y); s.set(n, 2, z); return S(s, n.outputs[0], True)

    def value(s, name, v=0.0):
        """A number that can be keyed: material.node_tree.nodes[name].outputs[0].default_value"""
        n = s.t.nodes.new("ShaderNodeValue"); n.name = n.label = name; n.outputs[0].default_value = v; return S(s, n.outputs[0])

    def attr(s, name, vec=False):
        n = s.t.nodes.new("ShaderNodeAttribute"); n.attribute_name = name; return S(s, n.outputs["Vector" if vec else "Fac"], vec)

    def pos(s): return S(s, s.t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], True)
    def geo(s, what): return S(s, s.t.nodes.new("ShaderNodeNewGeometry").outputs[what], what in ("Position", "Normal", "True Normal", "Incoming", "Tangent"))
    def obj(s): return S(s, s.t.nodes.new("ShaderNodeTexCoord").outputs["Object"], True)
    def path(s, what): return S(s, s.t.nodes.new("ShaderNodeLightPath").outputs[what])
    def depth(s): return S(s, s.t.nodes.new("ShaderNodeCameraData").outputs["View Distance"])
    def rand(s): return S(s, s.t.nodes.new("ShaderNodeObjectInfo").outputs["Random"])

    def facing(s, blend=.5, normal=None):
        n = s.t.nodes.new("ShaderNodeLayerWeight"); s.set(n, "Blend", blend); s.set(n, "Normal", normal); return S(s, n.outputs["Facing"])

    def fresnel(s, ior=1.4, normal=None):
        n = s.t.nodes.new("ShaderNodeFresnel"); s.set(n, "IOR", ior); s.set(n, "Normal", normal); return S(s, n.outputs[0])

    def noise(s, v, scale=1., detail=3., rough=.5, dist=0., w=None, color=False):
        n = s.t.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D" if w is not None else "3D"
        s.set(n, "Vector", v); s.set(n, "Scale", scale); s.set(n, "Detail", detail); s.set(n, "Roughness", rough); s.set(n, "Distortion", dist)
        if w is not None:
            s.set(n, "W", w)
        return S(s, n.outputs["Color" if color else 0], color)

    def voronoi(s, v, scale=1., feature="F1", rnd=1., out="Distance", w=None):
        n = s.t.nodes.new("ShaderNodeTexVoronoi"); n.feature = feature; n.voronoi_dimensions = "4D" if w is not None else "3D"
        s.set(n, "Vector", v); s.set(n, "Scale", scale); s.set(n, "Randomness", rnd)
        if w is not None:
            s.set(n, "W", w)
        return S(s, n.outputs[out], out in ("Color", "Position"))

    def ramp(s, fac, stops, interp="EASE"):
        """stops [(place, (r,g,b) or number), ...]"""
        n = s.t.nodes.new("ShaderNodeValToRGB"); r = n.color_ramp; r.interpolation = interp; s.set(n, "Fac", fac)
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for e, (p, c) in zip(sorted(r.elements, key=lambda e: e.position), stops):
            pass
        for i, (p, c) in enumerate(stops):
            e = r.elements[i]; e.position = p; e.color = (*c, 1) if hasattr(c, "__len__") else (c, c, c, 1)
        num = not hasattr(stops[0][1], "__len__"); return S(s, n.outputs[0], not num)

    def map(s, v, a, b, c=0., d=1., smooth=True):
        n = s.t.nodes.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
        for k, q in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (v, a, b, c, d)):
            s.set(n, k, q)
        return S(s, n.outputs[0])

    def mixc(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; n.clamp_factor = True
        s.set(n, 0, f); s.set(n, 6, a); s.set(n, 7, b); return S(s, n.outputs[2], True)

    def hsv(s, c, h=.5, sat=1., v=1.):
        n = s.t.nodes.new("ShaderNodeHueSaturation"); s.set(n, "Color", c); s.set(n, "Hue", h); s.set(n, "Saturation", sat); s.set(n, "Value", v); return S(s, n.outputs[0], True)

    def bump(s, h, dist=.01, strength=1., normal=None):
        n = s.t.nodes.new("ShaderNodeBump"); s.set(n, "Height", h); s.set(n, "Distance", dist); s.set(n, "Strength", strength); s.set(n, "Normal", normal); return S(s, n.outputs[0], True)

    # shaders
    def bsdf(s, color=(.8, .8, .8), rough=.5, **kw):
        n = s.t.nodes.new("ShaderNodeBsdfPrincipled"); s.set(n, "Base Color", color); s.set(n, "Roughness", rough)
        names = dict(metal="Metallic", ior="IOR", alpha="Alpha", normal="Normal", sss="Subsurface Weight", sss_r="Subsurface Radius", sss_s="Subsurface Scale", spec="Specular IOR Level", trans="Transmission Weight",
                     coat="Coat Weight", coat_r="Coat Roughness", coat_ior="Coat IOR", coat_t="Coat Tint", sheen="Sheen Weight", sheen_r="Sheen Roughness", sheen_t="Sheen Tint", emit="Emission Color", emit_s="Emission Strength", film="Thin Film Thickness", film_ior="Thin Film IOR", aniso="Anisotropic")
        for k, v in kw.items():
            s.set(n, names[k], v)
        return n.outputs[0]

    def emission(s, color, strength=1.):
        n = s.t.nodes.new("ShaderNodeEmission"); s.set(n, 0, color); s.set(n, 1, strength); return n.outputs[0]

    def transparent(s, color=(1, 1, 1)):
        n = s.t.nodes.new("ShaderNodeBsdfTransparent"); s.set(n, 0, color); return n.outputs[0]

    def glossy(s, color=(1, 1, 1), rough=.05, normal=None):
        n = s.t.nodes.new("ShaderNodeBsdfAnisotropic"); s.set(n, "Color", color); s.set(n, "Roughness", rough); s.set(n, "Normal", normal); return n.outputs[0]

    def glass(s, color=(1, 1, 1), rough=0., ior=1.33, normal=None):
        n = s.t.nodes.new("ShaderNodeBsdfGlass"); s.set(n, "Color", color); s.set(n, "Roughness", rough); s.set(n, "IOR", ior); s.set(n, "Normal", normal); return n.outputs[0]

    def refraction(s, color=(1, 1, 1), rough=0., ior=1.33, normal=None):
        n = s.t.nodes.new("ShaderNodeBsdfRefraction"); s.set(n, "Color", color); s.set(n, "Roughness", rough); s.set(n, "IOR", ior); s.set(n, "Normal", normal); return n.outputs[0]

    def translucent(s, color=(1, 1, 1), normal=None):
        n = s.t.nodes.new("ShaderNodeBsdfTranslucent"); s.set(n, "Color", color); s.set(n, "Normal", normal); return n.outputs[0]

    def mix(s, f, a, b):
        n = s.t.nodes.new("ShaderNodeMixShader"); s.set(n, 0, f); s.t.links.new(a, n.inputs[1]); s.t.links.new(b, n.inputs[2]); return n.outputs[0]

    def add(s, a, b):
        n = s.t.nodes.new("ShaderNodeAddShader"); s.t.links.new(a, n.inputs[0]); s.t.links.new(b, n.inputs[1]); return n.outputs[0]

    def out(s, shader, disp=None, show_only=False):
        n = s.t.nodes.new("ShaderNodeOutputMaterial"); s.t.links.new(shader, n.inputs[0])
        if show_only:
            s.mat.cycles.emission_sampling = "NONE"
        return s.mat


def key(owner, path, frame, value=None, interp="LINEAR", index=-1):
    if value is not None:
        if index >= 0:
            getattr(owner, path)[index] = value
        else:
            setattr(owner, path, value)
    owner.keyframe_insert(path, frame=frame, index=index)


def key_value(mat, name, fn, f0, f1, step=1):
    """Keys a G.value node: fn(t) for film frames f0 to f1."""
    s = mat.node_tree.nodes[name].outputs[0]
    for f in range(f0 - 1, f1 + 2, step):
        s.default_value = fn(f / 60); s.keyframe_insert("default_value", frame=f)


def linear(idblock):
    """All keys of a datablock in straight lines (keys sit on every frame anyway)."""
    ad = idblock.animation_data
    if not ad or not ad.action:
        return
    for fc in curves_of(ad.action):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def curves_of(action):
    try:
        return list(action.fcurves)
    except AttributeError:
        r = []
        for l in action.layers:
            for st in l.strips:
                for b in st.channelbags:
                    r += list(b.fcurves)
        return r


def area(name, loc, to, size, power, color=(1, 1, 1), col=None, shape="DISK", size_y=None, spread=None):
    import mathutils
    d = bpy.data.lights.new(name, "AREA"); d.shape = shape; d.size = size; d.energy = power; d.color = color
    if size_y:
        d.size_y = size_y
    if spread:
        d.spread = spread
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (mathutils.Vector(to) - mathutils.Vector(loc)).to_track_quat("-Z", "Y"); return link(o, col)


def loose(what):
    """Call inside an except: without LOOSE=1 in the environment the error stops the run, so that no stand-in can get into the film unnoticed."""
    import os, traceback
    if os.environ.get("LOOSE") != "1":
        raise
    print(f"{what}: stand-in", traceback.format_exc()[-500:], flush=True)
