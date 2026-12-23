"""Small helpers for the space part: meshes from arrays, point clouds, instancers, and a short way to write shaders."""
import math, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/space"]
import bpy
import numpy as np


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c


def put(o, c):
    (c or bpy.context.scene.collection).objects.link(o); return o


def attr(d, name, a, dom="POINT"):
    a = np.asarray(a, np.float32); k = {1: "FLOAT", 3: "FLOAT_VECTOR", 4: "FLOAT_COLOR"}[1 if a.ndim == 1 else a.shape[1]]
    x = d.attributes.new(name, k, dom); x.data.foreach_set({"FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT_COLOR": "color"}[k], a.ravel())


def mesh(name, v, f=None, mat=None, smooth=True, c=None, link=True, **at):
    """f: (n, 3) or (n, 4) array, or a list of such arrays."""
    m = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); m.vertices.add(len(v)); m.vertices.foreach_set("co", v.ravel())
    if f is not None and len(f):
        fs = f if isinstance(f, list) else [f]; idx = np.concatenate([np.asarray(q, np.int32).ravel() for q in fs]); n = np.concatenate([np.full(len(q), np.asarray(q).shape[1], np.int32) for q in fs])
        m.loops.add(len(idx)); m.loops.foreach_set("vertex_index", idx); m.polygons.add(len(n)); m.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype(np.int32))
    m.update(calc_edges=True)
    if smooth and f is not None: m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool))
    for k, a in at.items(): attr(m, k, a)
    o = bpy.data.objects.new(name, m)
    for q in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []): m.materials.append(q)
    if link: put(o, c)
    return o


def grid(nu, nv, wrap=False):
    """Quads of a nu x nv grid of points (nv runs fastest)."""
    i = np.arange(nu * nv).reshape(nu, nv)
    if wrap: i = np.c_[i, i[:, :1]]
    return np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


def points(name, p, r, mat, c=None, **at):
    d = bpy.data.pointclouds.new(name); d.resize(len(p)); d.attributes["position"].data.foreach_set("vector", np.asarray(p, np.float32).ravel())
    if "radius" not in d.attributes: d.attributes.new("radius", "FLOAT", "POINT")
    d.attributes["radius"].data.foreach_set("value", np.broadcast_to(np.asarray(r, np.float32), len(p)).ravel().copy())
    for k, a in at.items(): attr(d, k, a)
    o = bpy.data.objects.new(name, d); d.materials.append(mat); return put(o, c)


# ------------------------------------------------------------------ nodes
class N:
    """Shader or geometry nodes in one line:  n = N(tree); a = n("ShaderNodeMath", 1.0, other, operation="ADD")"""
    def __init__(s, tree): s.t = tree; s.x = 0

    def __call__(s, kind, *inp, out=0, **kw):
        q = s.t.nodes.new(kind); s.x += 40; q.location = (s.x, -s.x % 700); named = {}
        for k, v in kw.items():
            if hasattr(q, k) and k not in ("color", "name"): setattr(q, k, v)
            else: named[k] = v
        for i, v in enumerate(inp):
            if v is not None: s.set(q.inputs[i], v)
        for k, v in named.items(): s.set(q.inputs[k.replace("__", " ")], v)
        q_out = [o for o in q.outputs if o.enabled]; r = q.outputs[out] if isinstance(out, (int, str)) else out
        return q if out is None else r

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        else:
            if sock.type == "RGBA" and isinstance(v, (int, float)): v = (v, v, v, 1)
            if sock.type == "RGBA" and isinstance(v, (tuple, list)) and len(v) == 3: v = (*v, 1)
            sock.default_value = v

    def math(s, op, *a, clamp=False): return s("ShaderNodeMath", *a, operation=op, use_clamp=clamp)
    def add(s, *a): return s.math("ADD", *a)
    def sub(s, *a): return s.math("SUBTRACT", *a)
    def mul(s, a, *b):
        for q in b: a = s.math("MULTIPLY", a, q)
        return a
    def div(s, *a): return s.math("DIVIDE", *a)
    def pow(s, *a): return s.math("POWER", *a)
    def sin(s, a): return s.math("SINE", a)
    def max(s, *a): return s.math("MAXIMUM", *a)
    def min(s, *a): return s.math("MINIMUM", *a)
    def inv(s, a): return s.math("SUBTRACT", 1.0, a)
    def ramp(s, x, a, b, lo=0.0, hi=1.0, ease="SMOOTHSTEP"): return s("ShaderNodeMapRange", x, a, b, lo, hi, interpolation_type=ease)
    def vec(s, op, *a, out=0): return s("ShaderNodeVectorMath", *a, operation=op, out=out)
    def vscale(s, v, k):
        q = s.t.nodes.new("ShaderNodeVectorMath"); q.operation = "SCALE"; s.set(q.inputs[0], v); s.set(q.inputs["Scale"], k); return q.outputs[0]
    def dot(s, a, b): return s.vec("DOT_PRODUCT", a, b, out="Value")
    def length(s, a): return s.vec("LENGTH", a, out="Value")
    def xyz(s, v): q = s("ShaderNodeSeparateXYZ", v, out=None); return q.outputs[0], q.outputs[1], q.outputs[2]
    def join(s, x, y, z=0.0): return s("ShaderNodeCombineXYZ", x, y, z)
    def attr(s, name, out="Fac"): q = s.t.nodes.new("ShaderNodeAttribute"); q.attribute_name = name; return q.outputs[out]
    def noise(s, v, scale=1.0, detail=4.0, rough=.55, dist=0.0, out="Fac", dims="3D", lac=2.0, **kw):
        q = s.t.nodes.new("ShaderNodeTexNoise"); q.noise_dimensions = dims
        for k, x in kw.items(): setattr(q, k, x)
        if v is not None: s.set(q.inputs["Vector"], v)
        for k, x in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Lacunarity", lac), ("Distortion", dist)): s.set(q.inputs[k], x)
        return q.outputs[out]
    def mix(s, k, a, b, mode="MIX"):
        q = s.t.nodes.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = mode; s.set(q.inputs[0], k); s.set(q.inputs[6], a); s.set(q.inputs[7], b); return q.outputs[2]
    def cramp(s, x, stops, mode="LINEAR"):
        q = s.t.nodes.new("ShaderNodeValToRGB"); s.set(q.inputs[0], x); e = q.color_ramp; e.interpolation = mode
        while len(e.elements) < len(stops): e.elements.new(.5)
        for el, (p, c) in zip(e.elements, stops): el.position = p; el.color = (*c, 1) if len(c) == 3 else c
        return q.outputs[0]
    def value(s, name, v=0.0): q = s.t.nodes.new("ShaderNodeValue"); q.name = q.label = name; q.outputs[0].default_value = v; return q.outputs[0]
    def bump(s, h, strength=.3, dist=.1, normal=None):
        q = s.t.nodes.new("ShaderNodeBump"); s.set(q.inputs["Height"], h); s.set(q.inputs["Strength"], strength); s.set(q.inputs["Distance"], dist)
        if normal: s.set(q.inputs["Normal"], normal)
        return q.outputs[0]
    def bsdf(s, **kw):
        q = s.t.nodes.new("ShaderNodeBsdfPrincipled")
        for k, v in kw.items(): s.set(q.inputs[k.replace("__", " ")], v)
        return q.outputs[0]
    def shmix(s, k, a, b): return s("ShaderNodeMixShader", k, a, b)
    def shadd(s, a, b): return s("ShaderNodeAddShader", a, b)
    def emit(s, col, strength=1.0): return s("ShaderNodeEmission", col, strength)
    def clear(s, col=(1, 1, 1)): return s("ShaderNodeBsdfTransparent", col)


def material(name, fn, sample="NONE", shadow=True):
    """fn(n) -> shader socket (or (surface, displacement))."""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); n = N(m.node_tree); r = fn(n); o = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    r = r if isinstance(r, tuple) else (r,)
    m.node_tree.links.new(r[0], o.inputs[0])
    if len(r) > 1: m.node_tree.links.new(r[1], o.inputs[2])
    m.cycles.emission_sampling = sample; m.use_transparent_shadow = shadow; return m


def key(sock, path, vals, frames, mode="LINEAR"):
    """Keyframes on sock.path. vals: list the same length as frames."""
    for f, v in zip(frames, vals):
        setattr(sock, path, v); sock.keyframe_insert(path, frame=f)


def fast_keys(owner, path, frames, vals):
    """Keyframes for every frame in `frames` (consecutive). A thin cover for look.keys."""
    import look
    look.keys(owner, path, frames[0], vals)


def geo(o, name, build):
    """Adds a geometry nodes modifier. build(n, group input node) -> geometry socket. Numbers that change are Value nodes in the group, found by name."""
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = N(g); gi = g.nodes.new("NodeGroupInput"); go = g.nodes.new("NodeGroupOutput"); g.links.new(build(n, gi), go.inputs[0]); m = o.modifiers.new(name, "NODES"); m.node_group = g; return m


def named(n, name, kind="FLOAT"):
    q = n.t.nodes.new("GeometryNodeInputNamedAttribute"); q.data_type = kind; q.inputs[0].default_value = name; return q.outputs[0]


def scatter(name, src, p, rot, scale, which, c=None, extra=None, **at):
    """Instances: src = collection of source objects (alphabetical order), p (n,3), rot euler (n,3), scale (n,) or (n,3), which (n,) index."""
    scale = np.asarray(scale, float); scale = np.repeat(scale[:, None], 3, 1) if scale.ndim == 1 else scale
    o = mesh(name, p, c=c, rot=rot, sca=scale, idx=np.asarray(which, float), **at)

    def build(n, gi):
        ci = n.t.nodes.new("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = src; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
        q = n.t.nodes.new("GeometryNodeInstanceOnPoints"); g0 = gi.outputs[0]
        if extra: g0 = extra(n, g0)
        n.set(q.inputs["Points"], g0); n.set(q.inputs["Instance"], ci.outputs[0]); q.inputs["Pick Instance"].default_value = True
        r = n.t.nodes.new("GeometryNodeInputNamedAttribute"); r.data_type = "FLOAT_VECTOR"; r.inputs[0].default_value = "rot"
        e = n.t.nodes.new("FunctionNodeEulerToRotation"); n.set(e.inputs[0], r.outputs[0]); n.set(q.inputs["Rotation"], e.outputs[0]); n.set(q.inputs["Scale"], named(n, "sca", "FLOAT_VECTOR"))
        i = n.t.nodes.new("FunctionNodeFloatToInt"); n.set(i.inputs[0], named(n, "idx")); n.set(q.inputs["Instance Index"], i.outputs[0]); return q.outputs[0]
    geo(o, name, build); return o


def hidden(name):
    """A collection for sources of instances: exists, is not drawn itself."""
    c = bpy.data.collections.new(name); return c
