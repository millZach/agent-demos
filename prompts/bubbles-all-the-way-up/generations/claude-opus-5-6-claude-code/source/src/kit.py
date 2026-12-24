"""Small helpers for shader graphs. No scene knowledge in here."""
import bpy, math

class G:
    """g = G(material); g.add(type, **props), g.m(op, a, b, c) maths, g.v(op, a, b) vectors, g.noise, g.ramp, g.put(socket, value or output)"""
    def __init__(s, tree): s.t = getattr(tree, "node_tree", tree); s.n = s.t.nodes; s.l = s.t.links
    def add(s, typ, **kw):
        x = s.n.new(typ)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def put(s, sock, v):
        if hasattr(v, "is_output"): s.l.new(v, sock)
        elif v is not None: sock.default_value = v
    def m(s, op, a, b=0., c=0., clamp=False):
        x = s.add("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.put(x.inputs[i], v)
        return x.outputs[0]
    def v(s, op, a, b=(0, 0, 0), scale=1.):
        x = s.add("ShaderNodeVectorMath", operation=op); s.put(x.inputs[0], a)
        if op == "SCALE": s.put(x.inputs["Scale"], scale)
        elif op != "LENGTH": s.put(x.inputs[1], b)
        return x.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else x.outputs["Vector"]
    def noise(s, vec, scale, detail=5., rough=.55, dist=0., lac=2.):
        x = s.add("ShaderNodeTexNoise"); s.put(x.inputs["Vector"], vec); s.put(x.inputs["Scale"], scale)
        for k, v in (("Detail", detail), ("Roughness", rough), ("Distortion", dist), ("Lacunarity", lac)): x.inputs[k].default_value = v
        return x.outputs[0], x.outputs[1]
    def ramp(s, fac, stops, mode="LINEAR"):
        x = s.add("ShaderNodeValToRGB"); s.put(x.inputs[0], fac); cr = x.color_ramp; cr.interpolation = mode
        while len(cr.elements) > 1: cr.elements.remove(cr.elements[-1])
        f = lambda c: (*c, 1) if hasattr(c, "__len__") else (c, c, c, 1)
        cr.elements[0].position = stops[0][0]; cr.elements[0].color = f(stops[0][1])
        for p, c in stops[1:]: cr.elements.new(p).color = f(c)
        return x.outputs[0]
    def mix(s, fac, a, b, blend="MIX"):
        x = s.add("ShaderNodeMix", data_type="RGBA", blend_type=blend); s.put(x.inputs[0], fac)
        for i, v in ((6, a), (7, b)): s.put(x.inputs[i], (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v)
        return x.outputs[2]
    def sep(s, vec): x = s.add("ShaderNodeSeparateXYZ"); s.put(x.inputs[0], vec); return x.outputs[0], x.outputs[1], x.outputs[2]
    def xyz(s, a, b, c):
        x = s.add("ShaderNodeCombineXYZ")
        for i, v in enumerate((a, b, c)): s.put(x.inputs[i], v)
        return x.outputs[0]
    def coord(s, which="Object"): return s.add("ShaderNodeTexCoord").outputs[which]
    def attr(s, name, out="Fac"): x = s.add("ShaderNodeAttribute"); x.attribute_name = name; return x.outputs[out]
    def shader(s, typ, **inp):
        x = s.add(typ)
        for k, v in inp.items():
            k = k.replace("_", " "); s.put(x.inputs[k], (*v, 1) if isinstance(v, tuple) and len(v) == 3 and x.inputs[k].type == "RGBA" else v)
        return x.outputs[0]
    def out(s, surf=None, vol=None, disp=None):
        o = s.add("ShaderNodeOutputMaterial")
        for i, v in enumerate((surf, vol, disp)):
            if v is not None: s.l.new(v, o.inputs[i])

def material(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); return m, G(m)

def spin(g, p, centre, radius, angle):
    """turn the points near `centre` round it, most in the middle: a storm. p on a sphere round the origin"""
    d = g.v("DISTANCE", p, centre); a = g.m("MULTIPLY", g.m("EXPONENT", g.m("MULTIPLY", g.m("POWER", g.m("DIVIDE", d, radius), 2.), -1.)), angle)
    x = g.add("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); g.put(x.inputs["Vector"], p); g.put(x.inputs["Axis"], centre); g.put(x.inputs["Angle"], a); return x.outputs[0]

def eddies(g, p, scale, turn, rand=1., flat=1.):
    """a whole field of small storms: every Voronoi cell turns round its own middle"""
    q = g.v("MULTIPLY", p, (1, 1, flat)); x = g.add("ShaderNodeTexVoronoi", feature="F1"); g.put(x.inputs["Vector"], q); x.inputs["Scale"].default_value = scale; x.inputs["Randomness"].default_value = rand
    c = g.v("MULTIPLY", x.outputs["Position"], (1, 1, 1 / flat)); sgn = g.m("SUBTRACT", g.sep(x.outputs["Color"])[0], .42)
    a = g.m("MULTIPLY", g.m("EXPONENT", g.m("MULTIPLY", g.m("POWER", x.outputs["Distance"], 2.), -9.)), g.m("MULTIPLY", sgn, turn))
    y = g.add("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); g.put(y.inputs["Vector"], p); g.put(y.inputs["Center"], c); g.put(y.inputs["Axis"], c); g.put(y.inputs["Angle"], a); return y.outputs[0]
