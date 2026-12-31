"""Shader networks written like formulas.
    g = G(material.node_tree); d = g.length(g.attr("wp")); g.emit((d < .5) * 3)"""
import bpy

from common import move


class X:
    """one number (or vector) in a network"""

    def __init__(self, g, s):
        self.g, self.s = g, s

    def _m(self, op, *a, clamp=False):
        return self.g.math(op, self, *a, clamp=clamp)

    def __add__(self, o): return self._m("ADD", o)
    __radd__ = __add__
    def __sub__(self, o): return self._m("SUBTRACT", o)
    def __rsub__(self, o): return self.g.math("SUBTRACT", o, self)
    def __mul__(self, o): return self._m("MULTIPLY", o)
    __rmul__ = __mul__
    def __truediv__(self, o): return self._m("DIVIDE", o)
    def __rtruediv__(self, o): return self.g.math("DIVIDE", o, self)
    def __pow__(self, o): return self._m("POWER", o)
    def __neg__(self): return self._m("MULTIPLY", -1.0)
    def __lt__(self, o): return self._m("LESS_THAN", o)
    def __gt__(self, o): return self._m("GREATER_THAN", o)
    def abs(self): return self._m("ABSOLUTE")
    def floor(self): return self._m("FLOOR")
    def fract(self): return self._m("FRACT")
    def sqrt(self): return self._m("SQRT")
    def exp(self): return self._m("EXPONENT")
    def sin(self): return self._m("SINE")
    def cos(self): return self._m("COSINE")
    def min(self, o): return self._m("MINIMUM", o)
    def max(self, o): return self._m("MAXIMUM", o)
    def clamp(self): return self._m("ADD", 0.0, clamp=True)


class G:
    def __init__(self, tree, empty=True):
        self.t, self.n = tree, tree.nodes
        if empty:
            self.n.clear()

    def new(self, kind, **kw):
        n = self.n.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, X):
            self.t.links.new(v.s, sock)
        elif v is not None:
            if hasattr(sock.default_value, "__len__"):
                n = len(sock.default_value)
                v = tuple(v) if hasattr(v, "__len__") else (v,) * 3
                sock.default_value = (v + (1.0,) * n)[:n]
            else:
                sock.default_value = v

    def num(self, v):
        """a number that follows the film if it is given as a function of the second (common/move.py), else the number itself"""
        if not callable(v):
            return v
        n = self.new("ShaderNodeValue")
        move.num(n.outputs[0], "default_value", v)
        return X(self, n.outputs[0])

    def math(self, op, *a, clamp=False):
        n = self.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(n.inputs, a):
            self.put(s, v)
        return X(self, n.outputs[0])

    def vec(self, op, *a, scale=None):
        n = self.new("ShaderNodeVectorMath", operation=op)
        for s, v in zip(n.inputs, a):
            self.put(s, v)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return X(self, n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"])

    def dot(self, a, b): return self.vec("DOT_PRODUCT", a, b)
    def vadd(self, a, b): return self.vec("ADD", a, b)
    def vmul(self, a, b): return self.vec("MULTIPLY", a, b)
    def scale(self, a, f): return self.vec("SCALE", a, scale=f)

    def sep(self, v):
        n = self.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return [X(self, o) for o in n.outputs]

    def comb(self, x=0.0, y=0.0, z=0.0):
        n = self.new("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self.put(s, v)
        return X(self, n.outputs[0])

    def attr(self, name, kind="Vector"):
        k = "a_" + name
        n = self.n.get(k)
        if n is None:
            n = self.new("ShaderNodeAttribute", attribute_name=name)
            n.name = k
        return X(self, n.outputs[kind])

    def step(self, a, b, x, smooth=True):
        n = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR", clamp=True)
        for s, v in zip(n.inputs, (x, a, b, 0.0, 1.0)):
            self.put(s, v)
        return X(self, n.outputs[0])

    def mix(self, f, a, b):
        """numbers"""
        return a + (b - a) * f if isinstance(a, X) or isinstance(b, X) else f * (b - a) + a

    def mixc(self, f, a, b, how="MIX"):
        n = self.new("ShaderNodeMix", data_type="RGBA", blend_type=how, clamp_factor=True)
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return X(self, n.outputs[2])

    def image(self, im, uv, interp="Linear", ext="REPEAT"):
        n = self.new("ShaderNodeTexImage", interpolation=interp, extension=ext)
        n.image = im
        self.put(n.inputs[0], uv)
        return X(self, n.outputs[0]), X(self, n.outputs[1])

    def rgb(self, c):
        """colour -> three numbers"""
        n = self.new("ShaderNodeSeparateColor")
        self.put(n.inputs[0], c)
        return [X(self, o) for o in n.outputs]

    def white(self, v, w=None):
        n = self.new("ShaderNodeTexWhiteNoise", noise_dimensions="4D" if w is not None else "3D")
        self.put(n.inputs["Vector"], v)
        if w is not None:
            self.put(n.inputs["W"], w)
        return X(self, n.outputs["Value"]), X(self, n.outputs["Color"])

    def noise(self, v, scale=5.0, detail=2.0, rough=.5, w=None, col=False):
        n = self.new("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D")
        self.put(n.inputs["Vector"], v)
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
        if w is not None:
            self.put(n.inputs["W"], w)
        return X(self, n.outputs["Color" if col else 0])

    def wave(self, nm):
        n = self.new("ShaderNodeWavelength")
        self.put(n.inputs[0], nm)
        return X(self, n.outputs[0])

    def geo(self, what):
        n = self.n.get("GEO") or self.new("ShaderNodeNewGeometry")
        n.name = "GEO"
        return X(self, n.outputs[what])

    def path(self, what):
        n = self.n.get("LP") or self.new("ShaderNodeLightPath")
        n.name = "LP"
        return X(self, n.outputs[what])

    def bsdf(self, kind="ShaderNodeBsdfPrincipled", **kw):
        n = self.new(kind)
        for k, v in kw.items():
            self.put(n.inputs[k.replace("_", " ")], v)
        return X(self, n.outputs[0])

    def emission(self, col, power=1.0):
        return self.bsdf("ShaderNodeEmission", Color=col, Strength=power)

    def clear(self, col=(1, 1, 1)):
        return self.bsdf("ShaderNodeBsdfTransparent", Color=col)

    def add(self, a, b):
        n = self.new("ShaderNodeAddShader")
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return X(self, n.outputs[0])

    def blend(self, f, a, b):
        n = self.new("ShaderNodeMixShader")
        self.put(n.inputs[0], f)
        self.put(n.inputs[1], a)
        self.put(n.inputs[2], b)
        return X(self, n.outputs[0])

    def out(self, s, where="Surface"):
        n = self.n.get("OUT") or self.new("ShaderNodeOutputMaterial")
        n.name = "OUT"
        self.t.links.new(s.s, n.inputs[where])


class Num(float):
    """a number for stills that is also a function of the second for the film (opening and focus of the lens)"""
    def __new__(cls, f):
        o = float.__new__(cls, f(move.NOW[0]))
        o.f = f
        return o

    def __call__(self, t):
        return self.f(t)


def material(name, light=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if not light:
        m.cycles.emission_sampling = "NONE"
    return m, G(m.node_tree)


def picture(path, name=None, data=True):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "Linear Rec.709"
    im.alpha_mode = "CHANNEL_PACKED"
    return im
