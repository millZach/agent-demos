"""Small helper to write shader maths as Python. X wraps a socket (or a number); + - * / work, and the functions below give new X."""
import bpy


class G:
    """One node tree being written. g.val(x) for floats, vectors are tuples or vector sockets."""
    def __init__(s, tree):
        s.t = tree; s.n = 0

    def node(s, kind, **kw):
        n = s.t.nodes.new(kind); s.n += 1; n.location = ((s.n % 12) * 190, -(s.n // 12) * 210)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(s, sock, v):
        if isinstance(v, X):
            v = v.s
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif v is not None:
            if hasattr(sock.default_value, "__len__"):
                if not hasattr(v, "__len__"):
                    v = (v,) * len(sock.default_value)
                v = tuple(v); k = len(sock.default_value); sock.default_value = v[:k] if len(v) >= k else v + (1.0,) * (k - len(v))
            else:
                sock.default_value = v

    def math(s, op, *a, clamp=False):
        n = s.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate(a):
            s.put(n.inputs[i], v)
        return X(s, n.outputs[0])

    def vmath(s, op, *a, scale=None):
        n = s.node("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate(a):
            s.put(n.inputs[i], v)
        if scale is not None:
            s.put(n.inputs["Scale"], scale)
        return X(s, n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"], op not in ("DOT_PRODUCT", "LENGTH", "DISTANCE"))

    def xyz(s, x=0, y=0, z=0):
        n = s.node("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            s.put(n.inputs[i], v)
        return X(s, n.outputs[0], True)

    def sep(s, v):
        n = s.node("ShaderNodeSeparateXYZ"); s.put(n.inputs[0], v); return [X(s, o) for o in n.outputs]

    def mix(s, f, a, b, kind="MIX", clamp=False):
        n = s.node("ShaderNodeMix", data_type="RGBA", blend_type=kind, clamp_result=clamp, clamp_factor=True)
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return X(s, n.outputs[2], True)

    def lerp(s, f, a, b):
        n = s.node("ShaderNodeMix", data_type="FLOAT", clamp_factor=True); s.put(n.inputs[0], f); s.put(n.inputs[2], a); s.put(n.inputs[3], b); return X(s, n.outputs[0])

    def step(s, a, b, v, lo=0.0, hi=1.0):
        """smoothstep from a to b"""
        n = s.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for i, q in enumerate((v, a, b, lo, hi)):
            s.put(n.inputs[i], q)
        return X(s, n.outputs[0])

    def noise(s, v, scale=1, detail=2, rough=.5, w=None, dist=0, lac=2.0, color=False, kind="FBM"):
        n = s.node("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D", noise_type=kind); s.put(n.inputs["Vector"], v)
        for k, q in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", dist), ("Lacunarity", lac)):
            s.put(n.inputs[k], q)
        if w is not None:
            s.put(n.inputs["W"], w)
        return X(s, n.outputs[1 if color else 0], color)

    def voronoi(s, v, scale=1, feature="F1", out="Distance", rand=1, w=None):
        n = s.node("ShaderNodeTexVoronoi", feature=feature, voronoi_dimensions="4D" if w is not None else "3D"); s.put(n.inputs["Vector"], v); s.put(n.inputs["Scale"], scale); s.put(n.inputs["Randomness"], rand)
        if w is not None:
            s.put(n.inputs["W"], w)
        return X(s, n.outputs[out], out in ("Color", "Position")) if isinstance(out, str) else [X(s, n.outputs[o], o in ("Color", "Position")) for o in out]

    def ramp(s, f, stops, ease="EASE"):
        n = s.node("ShaderNodeValToRGB"); r = n.color_ramp; r.interpolation = ease
        while len(r.elements) < len(stops):
            r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p; e.color = tuple(c) + (1,) if len(c) == 3 else c
        s.put(n.inputs[0], f); return X(s, n.outputs[0], True)

    def light(s, name):
        return X(s, s.node("ShaderNodeLightPath").outputs[name])

    def geo(s, name):
        return X(s, s.node("ShaderNodeNewGeometry").outputs[name], name in ("Position", "Normal", "Incoming", "True Normal", "Tangent"))

    def coord(s, name):
        return X(s, s.node("ShaderNodeTexCoord").outputs[name], True)

    def attr(s, name, vec=False, kind="GEOMETRY"):
        n = s.node("ShaderNodeAttribute", attribute_name=name, attribute_type=kind); return X(s, n.outputs["Color" if vec else "Fac"], vec)

    def rand(s, name="Random"):
        return X(s, s.node("ShaderNodeObjectInfo").outputs[name], name in ("Location", "Color"))

    def group(s, tree, **kw):
        n = s.node("ShaderNodeGroup"); n.node_tree = tree
        for k, v in kw.items():
            s.put(n.inputs[k], v)
        return {o.name: X(s, o, o.type != "VALUE") for o in n.outputs}

    def bump(s, h, strength=1, dist=1, normal=None):
        n = s.node("ShaderNodeBump"); s.put(n.inputs["Height"], h); s.put(n.inputs["Strength"], strength); s.put(n.inputs["Distance"], dist)
        if normal is not None:
            s.put(n.inputs["Normal"], normal)
        return X(s, n.outputs[0], True)


class X:
    def __init__(s, g, sock, vec=False):
        s.g, s.s, s.v = g, sock, vec

    def _op(s, op, o, swap=False):
        vec = s.v or getattr(o, "v", False) or isinstance(o, tuple); a, b = (o, s) if swap else (s, o)
        if vec and op == "MULTIPLY" and (not (isinstance(o, tuple) or getattr(o, "v", False)) or not s.v):      # vector times number
            v, k = (s, o) if s.v else (o, s)
            return s.g.vmath("SCALE", v, scale=k)
        return s.g.vmath(op, a, b) if vec else s.g.math(op, a, b)

    def __add__(s, o): return s._op("ADD", o)
    __radd__ = __add__
    def __mul__(s, o): return s._op("MULTIPLY", o)
    __rmul__ = __mul__
    def __sub__(s, o): return s._op("SUBTRACT", o)
    def __rsub__(s, o): return s._op("SUBTRACT", o, True)
    def __truediv__(s, o): return s * (1 / o) if isinstance(o, (int, float)) else s._op("DIVIDE", o)
    def __rtruediv__(s, o): return s._op("DIVIDE", o, True)
    def __pow__(s, o): return s.g.math("POWER", s, o)
    def __neg__(s): return s * -1.0
    def max(s, o): return s.g.math("MAXIMUM", s, o)
    def min(s, o): return s.g.math("MINIMUM", s, o)
    def clip(s): return s.g.math("ADD", s, 0, clamp=True)
    def exp(s): return s.g.math("EXPONENT", s)
    def abs(s): return s.g.math("ABSOLUTE", s)
    def sin(s): return s.g.math("SINE", s)
    def sqrt(s): return s.g.math("SQRT", s)
    def norm(s): return s.g.vmath("NORMALIZE", s)
    def dot(s, o): return s.g.vmath("DOT_PRODUCT", s, o)
    def len(s): return s.g.vmath("LENGTH", s)


def tree(name, ins=(), outs=()):
    """New node group. ins, outs: (name, 'Float' | 'Vector' | 'Color', default). Returns (tree, G, {input: X}, put(name, X))."""
    t = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for io, items in (("INPUT", ins), ("OUTPUT", outs)):
        for it in items:
            k = t.interface.new_socket(it[0], in_out=io, socket_type="NodeSocket" + it[1])
            if len(it) > 2:
                k.default_value = it[2]
    g = G(t); i = g.node("NodeGroupInput"); o = g.node("NodeGroupOutput")
    return t, g, {it[0]: X(g, i.outputs[it[0]], it[1] != "Float") for it in ins}, lambda n, x: g.put(o.inputs[n], x)
