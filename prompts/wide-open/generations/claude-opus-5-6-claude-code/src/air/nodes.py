"""A small way of writing node trees as sums: x = G.noise(p * 3.0) ** 2. Works for shader and geometry trees (only the shared nodes)."""
import bpy

VEC = {"VECTOR", "RGBA", "ROTATION"}


class V:
    __slots__ = ("g", "s", "k")

    def __init__(self, g, s, k=None):
        self.g, self.s = g, s; self.k = k or ("v" if s.type in VEC else "f")

    def _b(a, b, op, sw=False):
        g = a.g; x, y = (b, a) if sw else (a, b)
        return g.vmath(op, x, y) if g.kind(x) == "v" or g.kind(y) == "v" else g.math(op, x, y)
    def __add__(a, b): return a._b(b, "ADD")
    def __radd__(a, b): return a._b(b, "ADD", True)
    def __sub__(a, b): return a._b(b, "SUBTRACT")
    def __rsub__(a, b): return a._b(b, "SUBTRACT", True)
    def __mul__(a, b): return a._b(b, "MULTIPLY")
    def __rmul__(a, b): return a._b(b, "MULTIPLY", True)
    def __truediv__(a, b): return a._b(b, "DIVIDE")
    def __rtruediv__(a, b): return a._b(b, "DIVIDE", True)
    def __neg__(a): return a * -1.0
    def __pow__(a, b): return a.g.math("POWER", a, b)
    def __gt__(a, b): return a.g.math("GREATER_THAN", a, b)
    def __lt__(a, b): return a.g.math("LESS_THAN", a, b)
    @property
    def x(a): return a.g.sep(a)[0]
    @property
    def y(a): return a.g.sep(a)[1]
    @property
    def z(a): return a.g.sep(a)[2]


class G:
    def __init__(self, tree):
        self.t, self.n, self.l, self._sep, self.count = tree, tree.nodes, tree.links, {}, 0

    def kind(self, x):
        return x.k if isinstance(x, V) else ("v" if isinstance(x, (tuple, list)) else "f")

    def new(self, kind, **p):
        n = self.n.new(kind); self.count += 1; n.location = (170 * (self.count % 40), -190 * (self.count // 40)); n.hide = True
        for k, v in p.items():
            setattr(n, k, v)
        return n

    def put(self, sock, x):
        if isinstance(x, V):
            self.l.new(x.s, sock)
        elif isinstance(x, bpy.types.NodeSocket):
            self.l.new(x, sock)
        elif x is not None:
            if sock.type in VEC and not isinstance(x, (tuple, list)):
                x = (x, x, x)
            if sock.type == "RGBA" and len(x) == 3:
                x = (*x, 1)
            sock.default_value = x

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, x in zip(n.inputs, (a, b, c)):
            self.put(s, x)
        return V(self, n.outputs[0], "f")

    def vmath(self, op, a, b=None, c=None, scale=None):
        if op == "MULTIPLY" and (self.kind(a) == "f" or self.kind(b) == "f"):
            v, f = (a, b) if self.kind(a) == "v" else (b, a); n = self.new("ShaderNodeVectorMath", operation="SCALE"); self.put(n.inputs[0], v); self.put(n.inputs["Scale"], f); return V(self, n.outputs[0], "v")
        n = self.new("ShaderNodeVectorMath", operation=op)
        for s, x in zip(n.inputs, (a, b, c)):
            self.put(s, x)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return V(self, n.outputs["Value"] if op in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else n.outputs[0])

    def sep(self, v):
        k = v.s.as_pointer()
        if k not in self._sep:
            n = self.new("ShaderNodeSeparateXYZ"); self.put(n.inputs[0], v); self._sep[k] = [V(self, o, "f") for o in n.outputs]
        return self._sep[k]

    def vec(self, x=0.0, y=0.0, z=0.0):
        n = self.new("ShaderNodeCombineXYZ")
        for s, q in zip(n.inputs, (x, y, z)):
            self.put(s, q)
        return V(self, n.outputs[0], "v")

    def val(self, name, x=0.0):
        """A named number that can be keyed: tree.nodes[name].outputs[0]."""
        n = self.new("ShaderNodeValue", name=name, label=name); n.outputs[0].default_value = x; return V(self, n.outputs[0], "f")

    sin = lambda s, a: s.math("SINE", a)
    cos = lambda s, a: s.math("COSINE", a)
    abs = lambda s, a: s.math("ABSOLUTE", a)
    floor = lambda s, a: s.vmath("FLOOR", a) if s.kind(a) == "v" else s.math("FLOOR", a)
    fract = lambda s, a: s.vmath("FRACTION", a) if s.kind(a) == "v" else s.math("FRACT", a)
    sqrt = lambda s, a: s.math("SQRT", a)
    exp = lambda s, a: s.math("EXPONENT", a)
    atan2 = lambda s, a, b: s.math("ARCTAN2", a, b)
    pingpong = lambda s, a, b: s.math("PINGPONG", a, b)
    min = lambda s, a, b: s.math("MINIMUM", a, b)
    max = lambda s, a, b: s.math("MAXIMUM", a, b)
    clamp = lambda s, a: s.math("ADD", a, 0.0, clamp=True)
    dot = lambda s, a, b: s.vmath("DOT_PRODUCT", a, b)
    cross = lambda s, a, b: s.vmath("CROSS_PRODUCT", a, b)
    unit = lambda s, a: s.vmath("NORMALIZE", a)
    length = lambda s, a: s.vmath("LENGTH", a)
    dist = lambda s, a, b: s.vmath("DISTANCE", a, b)

    def step(self, a, b, x, kind="SMOOTHSTEP"):
        """0 at a, 1 at b, eased. b may be lower than a."""
        n = self.new("ShaderNodeMapRange", interpolation_type=kind, clamp=True) if kind == "LINEAR" else self.new("ShaderNodeMapRange", interpolation_type=kind)
        for i, q in zip((0, 1, 2, 3, 4), (x, a, b, 0.0, 1.0)):
            self.put(n.inputs[i], q)
        return V(self, n.outputs[0], "f")

    def mix(self, a, b, k):
        v = self.kind(a) == "v" or self.kind(b) == "v"; n = self.new("ShaderNodeMix", data_type="VECTOR" if v else "FLOAT", clamp_factor=True)
        ins = [s for s in n.inputs if s.enabled]; self.put(ins[0], k); self.put(ins[1], a); self.put(ins[2], b)
        return V(self, [o for o in n.outputs if o.enabled][0], "v" if v else "f")

    def noise(self, p, scale=1.0, detail=0.0, rough=.5, w=None, color=False, dims=None, dist=0.0):
        n = self.new("ShaderNodeTexNoise", noise_dimensions=dims or ("4D" if w is not None else "3D"), normalize=True)
        self.put(n.inputs["Vector"], p); self.put(n.inputs["Scale"], scale); self.put(n.inputs["Detail"], detail); self.put(n.inputs["Roughness"], rough); self.put(n.inputs["Distortion"], dist)
        if w is not None:
            self.put(n.inputs["W"], w)
        return V(self, n.outputs["Color" if color else 0], "v" if color else "f")

    def voro(self, p, scale=1.0, feature="F1", rand=1.0, w=None, smooth=None, dims=None):
        n = self.new("ShaderNodeTexVoronoi", voronoi_dimensions=dims or ("4D" if w is not None else "3D"), feature=feature)
        self.put(n.inputs["Vector"], p); self.put(n.inputs["Scale"], scale); self.put(n.inputs["Randomness"], rand)
        if w is not None:
            self.put(n.inputs["W"], w)
        if smooth is not None:
            self.put(n.inputs["Smoothness"], smooth)
        o = n.outputs
        if feature == "DISTANCE_TO_EDGE":
            return V(self, o["Distance"], "f")
        return V(self, o["Distance"], "f"), V(self, o["Color"], "v"), V(self, o["Position"], "v")

    def white(self, p, w=None, color=False):
        n = self.new("ShaderNodeTexWhiteNoise", noise_dimensions="4D" if w is not None else "3D"); self.put(n.inputs["Vector"], p)
        if w is not None:
            self.put(n.inputs["W"], w)
        return V(self, n.outputs["Color" if color else "Value"], "v" if color else "f")

    def ray(self, p, d, length):
        n = self.new("ShaderNodeRaycast"); self.put(n.inputs[0], p); self.put(n.inputs[1], d); self.put(n.inputs[2], length)
        return V(self, n.outputs["Is Hit"], "f"), V(self, n.outputs["Hit Distance"], "f"), n

    def ramp(self, x, stops, kind="LINEAR"):
        n = self.new("ShaderNodeValToRGB"); r = n.color_ramp; r.interpolation = kind
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p; e.color = (*c, 1) if len(c) == 3 else c
        self.put(n.inputs[0], x); return V(self, n.outputs[0], "v")

    def bump(self, h, dist=1.0, strength=1.0, normal=None):
        n = self.new("ShaderNodeBump"); self.put(n.inputs["Height"], h); self.put(n.inputs["Distance"], dist); self.put(n.inputs["Strength"], strength)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        return V(self, n.outputs[0], "v")

    def geo(self, name):
        if not hasattr(self, "_geo"):
            self._geo = self.new("ShaderNodeNewGeometry")
        return V(self, self._geo.outputs[name])

    def attr(self, name, out="Vector", kind="GEOMETRY"):
        n = self.new("ShaderNodeAttribute", attribute_name=name, attribute_type=kind); return V(self, n.outputs[out])

    def surface(self, name, **ins):
        n = self.new(name)
        for k, v in ins.items():
            self.put(n.inputs[k.replace("_", " ")], v)
        return n.outputs[0]

    def add(self, a, b):
        n = self.new("ShaderNodeAddShader"); self.l.new(a, n.inputs[0]); self.l.new(b, n.inputs[1]); return n.outputs[0]

    def blend(self, a, b, k):
        n = self.new("ShaderNodeMixShader"); self.put(n.inputs[0], k); self.l.new(a, n.inputs[1]); self.l.new(b, n.inputs[2]); return n.outputs[0]


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); return m, g


def finish(g, surface, displacement=None):
    o = g.new("ShaderNodeOutputMaterial"); g.l.new(surface, o.inputs[0])
    if displacement is not None:
        g.put(o.inputs[2], displacement)
    return o


def group(name, inputs, outputs):
    """inputs/outputs: [(name, 'Float'|'Vector'|'Color'|'Shader', default)]. Returns tree, G, dict of inputs, the output node."""
    t = bpy.data.node_groups.get(name)
    if t:
        bpy.data.node_groups.remove(t)
    t = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for way, items in (("INPUT", inputs), ("OUTPUT", outputs)):
        for n, k, d in items:
            s = t.interface.new_socket(n, in_out=way, socket_type="NodeSocket" + k)
            if d is not None and way == "INPUT":
                s.default_value = (*d, 1) if k == "Color" and len(d) == 3 else d
    g = G(t); i = g.new("NodeGroupInput"); o = g.new("NodeGroupOutput")
    return t, g, {s.name: V(g, s) for s in i.outputs if s.name}, o
