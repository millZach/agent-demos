"""A small language for shader graphs: G = Graph("maloca_x"); a = G.attr("st"); G.out(color=..., rough=..., height=...)"""
import bpy


class S:
    __slots__ = ("g", "s")

    def __init__(self, g, s):
        self.g, self.s = g, s

    def m(self, op, *o):
        return self.g.math(op, self, *o)
    def __add__(a, b): return a.m("ADD", b)
    def __radd__(a, b): return a.m("ADD", b)
    def __sub__(a, b): return a.m("SUBTRACT", b)
    def __rsub__(a, b): return a.g.math("SUBTRACT", b, a)
    def __mul__(a, b): return a.m("MULTIPLY", b)
    def __rmul__(a, b): return a.m("MULTIPLY", b)
    def __truediv__(a, b): return a.m("DIVIDE", b)
    def __rtruediv__(a, b): return a.g.math("DIVIDE", b, a)
    def __neg__(a): return a.m("MULTIPLY", -1.0)
    def __pow__(a, b): return a.m("POWER", b)
    def abs(a): return a.m("ABSOLUTE")
    def sin(a): return a.m("SINE")
    def cos(a): return a.m("COSINE")
    def frac(a): return a.m("FRACT")
    def floor(a): return a.m("FLOOR")
    def exp(a): return a.m("EXPONENT")
    def sqrt(a): return a.m("SQRT")
    def min(a, b): return a.m("MINIMUM", b)
    def max(a, b): return a.m("MAXIMUM", b)
    def clamp(a): return a.g.step(a, 0, 1, 0, 1, "LINEAR")
    def smooth(a, lo, hi, x=0.0, y=1.0): return a.g.step(a, lo, hi, x, y, "SMOOTHSTEP")
    def lin(a, lo, hi, x=0.0, y=1.0): return a.g.step(a, lo, hi, x, y, "LINEAR")


class Graph:
    def __init__(s, name):
        old = bpy.data.materials.get(name)
        if old:
            bpy.data.materials.remove(old)
        s.mat = bpy.data.materials.new(name)
        try:
            s.mat.use_nodes = True
        except Exception:
            pass
        s.nt = s.mat.node_tree; s.bsdf = [n for n in s.nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"][0]; s.x = 0; s._sep = {}; s._attr = {}

    def node(s, kind, **p):
        n = s.nt.nodes.new("ShaderNode" + kind); s.x += 1; n.location = (-200 * (s.x % 12) - 300, -160 * (s.x // 12))
        for k, v in p.items():
            setattr(n, k, v)
        return n

    def put(s, sock, v):
        if isinstance(v, S):
            s.nt.links.new(v.s, sock)
        elif v is not None:
            if sock.type == "RGBA" and not isinstance(v, (int, float)):
                v = tuple(v) + ((1.0,) if len(v) == 3 else ())
            elif sock.type == "RGBA":
                v = (v, v, v, 1)
            sock.default_value = v

    def math(s, op, *a):
        n = s.node("Math", operation=op)
        for i, v in enumerate(a):
            s.put(n.inputs[i], v)
        return S(s, n.outputs[0])

    def step(s, v, a, b, c, d, kind):
        n = s.node("MapRange", interpolation_type=kind, clamp=True) if kind == "LINEAR" else s.node("MapRange", interpolation_type=kind)
        for i, x in enumerate((v, a, b, c, d)):
            s.put(n.inputs[i], x)
        return S(s, n.outputs[0])

    def attr(s, name):
        if name not in s._attr:
            n = s.node("Attribute", attribute_name=name); s._attr[name] = S(s, n.outputs["Vector"])
        return s._attr[name]

    def xyz(s, v):
        k = v.s.node.name + v.s.identifier
        if k not in s._sep:
            n = s.node("SeparateXYZ"); s.put(n.inputs[0], v); s._sep[k] = [S(s, o) for o in n.outputs]
        return s._sep[k]

    def vec(s, x, y, z):
        n = s.node("CombineXYZ")
        for i, v in enumerate((x, y, z)):
            s.put(n.inputs[i], v)
        return S(s, n.outputs[0])

    def pos(s, kind="Object"):
        n = s.node("TexCoord"); return S(s, n.outputs[kind])

    def info(s, what="Random"):
        n = s.node("ObjectInfo"); return S(s, n.outputs[what])

    def noise(s, v, scale=1.0, detail=2.0, rough=.5, distort=0.0):
        """0 to 1, middle .5"""
        n = s.node("TexNoise"); s.put(n.inputs["Vector"], v); s.put(n.inputs["Scale"], scale); s.put(n.inputs["Detail"], detail); s.put(n.inputs["Roughness"], rough); s.put(n.inputs["Distortion"], distort); return S(s, n.outputs[0])

    def cells(s, v, scale=1.0, out="Distance", feature="F1", rand=1.0):
        n = s.node("TexVoronoi", feature=feature); s.put(n.inputs["Vector"], v); s.put(n.inputs["Scale"], scale); s.put(n.inputs["Randomness"], rand); return S(s, n.outputs[out])

    def white(s, w):
        n = s.node("TexWhiteNoise", noise_dimensions="1D"); s.put(n.inputs["W"], w); return S(s, n.outputs["Value"])

    def ramp(s, f, *stops):
        n = s.node("ValToRGB"); e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for i, (p, c) in enumerate(stops):
            e[i].position = p; e[i].color = tuple(c) + (1,) if not isinstance(c, (int, float)) else (c, c, c, 1)
        s.put(n.inputs[0], f); return S(s, n.outputs[0])

    def mix(s, a, b, f, kind="MIX"):
        n = s.node("Mix", data_type="RGBA", blend_type=kind, clamp_factor=True); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return S(s, n.outputs[2])

    def mul(s, a, b, f=1.0):
        return s.mix(a, b, f, "MULTIPLY")

    def grey(s, v):
        return s.mix((0, 0, 0), (1, 1, 1), v)

    def bump(s, h, dist=.001, strength=1.0, normal=None):
        n = s.node("Bump"); s.put(n.inputs["Height"], h); n.inputs["Distance"].default_value = dist; s.put(n.inputs["Strength"], strength)
        if normal is not None:
            s.put(n.inputs["Normal"], normal)
        return S(s, n.outputs[0])

    def out(s, color, rough=.7, height=None, dist=.001, normal=None, **more):
        b = s.bsdf; s.put(b.inputs["Base Color"], color); s.put(b.inputs["Roughness"], rough)
        if height is not None:
            normal = s.bump(height, dist, normal=normal)
        if normal is not None:
            s.put(b.inputs["Normal"], normal)
        for k, v in more.items():
            s.put(b.inputs[k.replace("_", " ")], v)
        return s.mat
