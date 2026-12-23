"""Node trees written as sums. Works in geometry and shader trees.   n = N(tree);  a = n.attr("birth");  b = (n.T - a) / .4;  n.mix(p, q, b.smooth())"""
import bpy


class S:
    """One output socket with its kind: f = number, v = vector, o = anything else."""
    def __init__(s, n, sock, kind):
        s.n, s.s, s.k = n, sock, kind

    def _op(s, op, *o, kind=None):
        o = [s] + [x for x in o]; vec = any(isinstance(x, S) and x.k == "v" or isinstance(x, (tuple, list)) for x in o)
        return s.n.vmath(op, *o) if vec else s.n.math(op, *o)

    def __add__(s, o): return s._op("ADD", o)
    __radd__ = __add__
    def __sub__(s, o): return s._op("SUBTRACT", o)
    def __rsub__(s, o): return s.n.wrap(o)._op("SUBTRACT", s)
    def __mul__(s, o):
        if s.k == "v" and (isinstance(o, (int, float)) or isinstance(o, S) and o.k == "f"): return s.n.scale(s, o)
        if s.k == "f" and isinstance(o, S) and o.k == "v": return s.n.scale(o, s)
        if s.k == "f" and isinstance(o, (tuple, list)): return s.n.scale(s.n.wrap(o), s)
        return s._op("MULTIPLY", o)
    __rmul__ = __mul__
    def __truediv__(s, o):
        if s.k == "v": return s * (1 / o if not isinstance(o, S) else 1 / o)
        return s._op("DIVIDE", o)
    def __rtruediv__(s, o): return s.n.wrap(o)._op("DIVIDE", s)
    def __pow__(s, o): return s._op("POWER", o)
    def __neg__(s): return s * -1.0
    def sin(s): return s.n.math("SINE", s)
    def cos(s): return s.n.math("COSINE", s)
    def exp(s): return s.n.math("EXPONENT", s)
    def abs(s): return s.n.math("ABSOLUTE", s)
    def fract(s): return s.n.math("FRACT", s)
    def floor(s): return s.n.math("FLOOR", s)
    def sqrt(s): return s.n.math("SQRT", s)
    def min(s, o): return s.n.math("MINIMUM", s, o)
    def max(s, o): return s.n.math("MAXIMUM", s, o)
    def gt(s, o): return s.n.math("GREATER_THAN", s, o)
    def clamp(s, a=0.0, b=1.0): return s.max(a).min(b)
    def smooth(s, a=0.0, b=1.0): return s.n.ramp(s, a, b)
    def dot(s, o): return s.n.vmath("DOT_PRODUCT", s, o, out=1, kind="f")
    def cross(s, o): return s.n.vmath("CROSS_PRODUCT", s, o)
    def norm(s): return s.n.vmath("NORMALIZE", s)
    def len(s): return s.n.vmath("LENGTH", s, out=1, kind="f")
    @property
    def xyz(s):
        n = s.n.node("ShaderNodeSeparateXYZ"); s.n.link(s, n.inputs[0]); return [S(s.n, o, "f") for o in n.outputs]


class N:
    def __init__(s, tree):
        s.t = tree; s.i = 0

    def node(s, kind, **p):
        x = s.t.nodes.new(kind); x.location = (180 * (s.i // 12), -60 * (s.i % 12)); s.i += 1; x.hide = True
        for k, v in p.items():
            setattr(x, k, v)
        return x

    def link(s, a, sock):
        if isinstance(a, S): s.t.links.new(a.s, sock)
        elif isinstance(a, bpy.types.NodeSocket): s.t.links.new(a, sock)
        elif a is not None: sock.default_value = a

    def wrap(s, v):
        if isinstance(v, S): return v
        if isinstance(v, (tuple, list)):
            x = s.node("ShaderNodeCombineXYZ")
            for a, b in zip(v, x.inputs): s.link(a, b)
            return S(s, x.outputs[0], "v")
        x = s.node("ShaderNodeValue"); x.outputs[0].default_value = v; return S(s, x.outputs[0], "f")
    vec = lambda s, x, y, z: s.wrap((x, y, z))

    def math(s, op, *a, clamp=False):
        x = s.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for v, i in zip(a, x.inputs): s.link(v, i)
        return S(s, x.outputs[0], "f")

    def vmath(s, op, *a, out=0, kind="v"):
        x = s.node("ShaderNodeVectorMath", operation=op)
        for v, i in zip(a, x.inputs): s.link((v, v, v) if isinstance(v, (int, float)) else s.wrap(v) if isinstance(v, (tuple, list)) else v, i)
        return S(s, x.outputs[out], kind)

    def scale(s, v, f):
        x = s.node("ShaderNodeVectorMath", operation="SCALE"); s.link(v, x.inputs[0]); s.link(f, x.inputs[3]); return S(s, x.outputs[0], "v")

    def ramp(s, x, a, b, lo=0.0, hi=1.0, how="SMOOTHSTEP"):
        m = s.node("ShaderNodeMapRange", interpolation_type=how)
        for v, i in zip((x, a, b, lo, hi), m.inputs): s.link(v, i)
        return S(s, m.outputs[0], "f")

    def mix(s, a, b, k):
        """a + (b - a) k, k may leave 0 to 1."""
        a, b = s.wrap(a), s.wrap(b); return a + (b - a) * k

    def attr(s, name, kind="f"):
        if s.t.bl_idname == "GeometryNodeTree":
            x = s.node("GeometryNodeInputNamedAttribute", data_type={"f": "FLOAT", "v": "FLOAT_VECTOR", "i": "INT", "c": "FLOAT_COLOR"}[kind]); x.inputs[0].default_value = name
            return S(s, x.outputs[0], {"i": "f", "c": "v"}.get(kind, kind))
        x = s.node("ShaderNodeAttribute", attribute_name=name); return S(s, x.outputs[{"f": 2, "v": 1, "c": 0}[kind]], {"c": "v"}.get(kind, kind))

    def noise(s, p, scale=5.0, detail=2.0, rough=.5, w=None, out=0, distortion=0.0):
        x = s.node("ShaderNodeTexNoise", noise_dimensions="3D" if w is None else "4D"); s.link(p, x.inputs["Vector"]); s.link(scale, x.inputs["Scale"]); s.link(detail, x.inputs["Detail"]); s.link(rough, x.inputs["Roughness"]); s.link(distortion, x.inputs["Distortion"])
        if w is not None: s.link(w, x.inputs["W"])
        return S(s, x.outputs[out], "f" if out == 0 else "v")

    # shader trees only
    def image(s, img, uv, space="sRGB", ext="REPEAT"):
        x = s.node("ShaderNodeTexImage"); x.image = img; x.extension = ext; img.colorspace_settings.name = space; s.link(uv, x.inputs[0]); return S(s, x.outputs[0], "v"), S(s, x.outputs[1], "f")

    def bump(s, h, strength=.4, dist=.002, normal=None):
        x = s.node("ShaderNodeBump"); s.link(h, x.inputs["Height"]); s.link(strength, x.inputs["Strength"]); s.link(dist, x.inputs["Distance"])
        if normal is not None: s.link(normal, x.inputs["Normal"])
        return S(s, x.outputs[0], "v")

    def hsv(s, c, h=.5, sat=1.0, val=1.0):
        x = s.node("ShaderNodeHueSaturation"); s.link(c, x.inputs["Color"]); s.link(h, x.inputs["Hue"]); s.link(sat, x.inputs["Saturation"]); s.link(val, x.inputs["Value"]); return S(s, x.outputs[0], "v")


def material(name, **principled):
    """An empty material with a Principled BSDF as its last shader. Returns (material, N, set) where set(Socket_name=value) feeds the shader."""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    t = m.node_tree; t.nodes.clear(); n = N(t); o = t.nodes.new("ShaderNodeOutputMaterial"); b = t.nodes.new("ShaderNodeBsdfPrincipled"); t.links.new(b.outputs[0], o.inputs[0])

    def put(**kw):
        for k, v in kw.items():
            sock = b.inputs[k.replace("_", " ")]
            if isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA" and not any(isinstance(x, S) for x in v): v = (*v, 1)
            n.link(v, sock)
    put(**principled); m.cycles.emission_sampling = "NONE"; return m, n, put


def geometry(name, floats=(), vectors=()):
    """An empty geometry node group. Returns (group, N, dict of inputs, geometry in, function that connects the result)."""
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); it = g.interface
    it.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); it.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    for f in floats: it.new_socket(f, in_out="INPUT", socket_type="NodeSocketFloat")
    for f in vectors: it.new_socket(f, in_out="INPUT", socket_type="NodeSocketVector")
    n = N(g); a = g.nodes.new("NodeGroupInput"); z = g.nodes.new("NodeGroupOutput"); d = {x.name: S(n, x, "f" if x.name in floats else "v" if x.name in vectors else "o") for x in a.outputs if x.name}
    return g, n, d, d["Geometry"], lambda x: n.link(x, z.inputs[0])


def ids(group):
    return {i.name: i.identifier for i in group.interface.items_tree if getattr(i, "in_out", "") == "INPUT"}


def give(ob, group, **values):
    """Adds the group to an object as a modifier called Bloom and sets inputs."""
    m = ob.modifiers.new("Bloom", "NODES"); m.node_group = group; k = ids(group)
    for a, v in values.items(): getattr(m.properties.inputs, k[a]).value = v
    return m


def key(ob, name, value, frame):
    """Keys an input of the Bloom modifier."""
    for m in ob.modifiers:
        if m.type == "NODES" and m.name.startswith("Bloom"):
            k = ids(m.node_group)
            if name in k:
                p = getattr(m.properties.inputs, k[name]); p.value = value; p.keyframe_insert("value", frame=frame)
