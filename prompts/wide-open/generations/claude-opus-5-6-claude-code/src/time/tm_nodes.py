"""Short way to write node graphs (materials and geometry nodes) as formulas. S wraps a socket, G a tree."""
import bpy


class S:
    def __init__(s, g, k): s.g, s.k = g, k
    def __add__(s, o): return s.g.math("ADD", s, o)
    def __radd__(s, o): return s.g.math("ADD", o, s)
    def __sub__(s, o): return s.g.math("SUBTRACT", s, o)
    def __rsub__(s, o): return s.g.math("SUBTRACT", o, s)
    def __mul__(s, o): return s.g.math("MULTIPLY", s, o)
    def __rmul__(s, o): return s.g.math("MULTIPLY", o, s)
    def __truediv__(s, o): return s.g.math("DIVIDE", s, o)
    def __rtruediv__(s, o): return s.g.math("DIVIDE", o, s)
    def __pow__(s, o): return s.g.math("POWER", s, o)
    def __neg__(s): return s.g.math("MULTIPLY", s, -1.0)


class G:
    def __init__(g, tree): g.t = tree; g.x = 0

    def put(g, sock, v):
        if isinstance(v, S): v = v.k
        if v is None: return
        if isinstance(v, bpy.types.NodeSocket): g.t.links.new(v, sock)
        else:
            if sock.type == "RGBA" and hasattr(v, "__len__") and len(v) == 3: v = (*v, 1)
            sock.default_value = v

    def node(g, kind, *ins, props=None, **named):
        """Makes a node. ins fill the visible inputs in order, named fill inputs by name (_ for space). Returns the node."""
        n = g.t.nodes.new(kind); g.x += 40; n.location = (g.x, 0)
        for a, b in (props or {}).items(): setattr(n, a, b)
        free = [i for i in n.inputs if i.enabled and not i.hide]
        for i, v in enumerate(ins): g.put(free[i], v)
        for a, v in named.items():
            hit = [i for i in n.inputs if i.name.lower() == a.replace("_", " ").lower() and i.enabled] or [i for i in n.inputs if i.name.lower() == a.replace("_", " ").lower()]
            if not hit: raise KeyError(f"{kind}: {a} not in {[i.name for i in n.inputs]}")
            g.put(hit[0], v)
        return n

    def out(g, n, name=0):
        o = [x for x in n.outputs if x.enabled]
        return S(g, o[name] if isinstance(name, int) else [x for x in o if x.name == name][0])

    def math(g, op, a, b=None, c=None, clamp=False):
        n = g.t.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)): g.put(n.inputs[i], v)
        return S(g, n.outputs[0])

    def vec(g, op, a, b=None, scale=None):
        n = g.t.nodes.new("ShaderNodeVectorMath"); n.operation = op; g.put(n.inputs[0], a); g.put(n.inputs[1], b)
        if scale is not None: g.put(n.inputs["Scale"], scale)
        return S(g, n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs[0])

    def clamp(g, x): return g.math("ADD", x, 0.0, clamp=True)
    def sin(g, x): return g.math("SINE", x)
    def cos(g, x): return g.math("COSINE", x)
    def abs(g, x): return g.math("ABSOLUTE", x)
    def min(g, a, b): return g.math("MINIMUM", a, b)
    def max(g, a, b): return g.math("MAXIMUM", a, b)
    def frac(g, a): return g.math("FRACT", a)

    def step(g, a, b, x, lo=0.0, hi=1.0, kind="SMOOTHSTEP"):
        n = g.t.nodes.new("ShaderNodeMapRange"); n.interpolation_type = kind
        for i, v in enumerate((x, a, b, lo, hi)): g.put(n.inputs[i], v)
        return S(g, n.outputs[0])

    def xyz(g, x, y, z):
        n = g.t.nodes.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)): g.put(n.inputs[i], v)
        return S(g, n.outputs[0])

    def sep(g, v):
        n = g.t.nodes.new("ShaderNodeSeparateXYZ"); g.put(n.inputs[0], v); return [S(g, o) for o in n.outputs]

    def mix(g, f, a, b, mode="MIX"):
        """Colour mix."""
        n = g.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; n.clamp_result = False
        i = [x for x in n.inputs if x.enabled]; g.put(i[0], f); g.put(i[1], a); g.put(i[2], b); return S(g, [o for o in n.outputs if o.enabled][0])

    def ramp(g, x, stops, mode="LINEAR"):
        n = g.t.nodes.new("ShaderNodeValToRGB"); g.put(n.inputs[0], x); r = n.color_ramp; r.interpolation = mode
        while len(r.elements) < len(stops): r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops): e.position = p; e.color = (*c, 1) if len(c) == 3 else c
        return S(g, n.outputs[0])

    # materials
    def attr(g, name, kind="GEOMETRY", out="Fac"):
        n = g.t.nodes.new("ShaderNodeAttribute"); n.attribute_type = kind; n.attribute_name = name; return S(g, n.outputs[out])

    def noise(g, v, scale, detail=3, rough=.5, dist=0.0, out=0):
        n = g.t.nodes.new("ShaderNodeTexNoise"); g.put(n.inputs["Vector"], v); g.put(n.inputs["Scale"], scale); g.put(n.inputs["Detail"], detail); g.put(n.inputs["Roughness"], rough); g.put(n.inputs["Distortion"], dist)
        return S(g, n.outputs[out])

    def voronoi(g, v, scale, feature="F1", out="Distance", **kw):
        n = g.t.nodes.new("ShaderNodeTexVoronoi"); n.feature = feature; g.put(n.inputs["Vector"], v); g.put(n.inputs["Scale"], scale)
        for a, b in kw.items(): g.put(n.inputs[a], b)
        return S(g, n.outputs[out])

    def bump(g, h, strength=.3, distance=.01, normal=None):
        n = g.t.nodes.new("ShaderNodeBump"); g.put(n.inputs["Height"], h); g.put(n.inputs["Strength"], strength); g.put(n.inputs["Distance"], distance); g.put(n.inputs["Normal"], normal); return S(g, n.outputs[0])

    # geometry nodes
    def named(g, name, kind="FLOAT"):
        n = g.t.nodes.new("GeometryNodeInputNamedAttribute"); n.data_type = kind; n.inputs["Name"].default_value = name; return S(g, [o for o in n.outputs if o.enabled][0])

    def store(g, geo, name, val, domain="INSTANCE", kind="FLOAT"):
        n = g.t.nodes.new("GeometryNodeStoreNamedAttribute"); n.data_type = kind; n.domain = domain; g.put(n.inputs["Geometry"], geo); n.inputs["Name"].default_value = name
        g.put([i for i in n.inputs if i.name == "Value" and i.enabled][0], val); return S(g, n.outputs[0])

    def time(g):
        n = g.t.nodes.new("GeometryNodeInputSceneTime"); return S(g, n.outputs["Frame"]) / 60.0

    def turn(g, fwd, up):
        """Rotation with +Y along fwd and +Z as close to up as it can."""
        n = g.t.nodes.new("FunctionNodeAxesToRotation"); n.primary_axis = "Y"; n.secondary_axis = "Z"; g.put(n.inputs[0], fwd); g.put(n.inputs[1], up); return S(g, n.outputs[0])

    def euler(g, x, y, z):
        n = g.t.nodes.new("FunctionNodeEulerToRotation"); g.put(n.inputs[0], g.xyz(x, y, z)); return S(g, n.outputs[0])

    def rotate(g, a, b, space="LOCAL"):
        """Rotation a followed by b in a's own axes."""
        n = g.t.nodes.new("FunctionNodeRotateRotation"); n.rotation_space = space; g.put(n.inputs[0], a); g.put(n.inputs[1], b); return S(g, n.outputs[0])


def material(name, build, **kw):
    """build(g) returns a shader socket (S) or (surface, displacement)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); r = build(g); o = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    g.put(o.inputs["Surface"], r); m.cycles.emission_sampling = kw.get("sampling", "NONE"); return m


def principled(g, **kw):
    n = g.t.nodes.new("ShaderNodeBsdfPrincipled")
    for a, v in kw.items(): g.put(n.inputs[a.replace("_", " ")], v)
    return S(g, n.outputs[0])


def add(g, a, b): return g.out(g.node("ShaderNodeAddShader", a, b))
def mixs(g, f, a, b): return g.out(g.node("ShaderNodeMixShader", f, a, b))
def transp(g): return g.out(g.node("ShaderNodeBsdfTransparent"))
def transl(g, c, n=None): return g.out(g.node("ShaderNodeBsdfTranslucent", c, n))
def emit(g, c, s=1.0): return g.out(g.node("ShaderNodeEmission", c, s))


def modifier(ob, name, build):
    """A geometry nodes modifier. build(g, geometry_in) returns the geometry socket."""
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    a, b = t.nodes.new("NodeGroupInput"), t.nodes.new("NodeGroupOutput"); g = G(t); r = build(g, S(g, a.outputs[0])); g.put(b.inputs[0], r)
    m = ob.modifiers.new(name, "NODES"); m.node_group = t; return m


# plain mesh helpers
import numpy as np


def mesh(name, v, faces, mat=None, attrs=None, smooth=True, uv=None):
    """v (n,3); faces: (m,4) or (m,3) array, or a list of such arrays. attrs: name -> (n,) or (n,3) per point."""
    fs = faces if isinstance(faces, (list, tuple)) else [faces]; fs = [np.asarray(f, np.int32) for f in fs if len(f)]
    me = bpy.data.meshes.new(name); loops = np.concatenate([f.ravel() for f in fs]); tot = np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in fs]); start = np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops); me.polygons.add(len(tot)); me.polygons.foreach_set("loop_start", start)
    if uv is not None:
        l = me.uv_layers.new(name="UVMap"); l.uv.foreach_set("vector", np.asarray(uv, np.float32)[loops].ravel())
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1: me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a)
        elif a.shape[1] == 3: me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
        else: me.attributes.new(k, "FLOAT_COLOR", "POINT").data.foreach_set("color", a.ravel())
    me.update(calc_edges=True); me.shade_smooth() if smooth else me.shade_flat()
    if mat: me.materials.append(mat)
    return me


def grid_faces(nu, nv, close_u=False, close_v=False, base=0):
    """Quads of a grid of nu x nv points stored as [u * nv + v]."""
    a = np.arange(nu if close_u else nu - 1); b = np.arange(nv if close_v else nv - 1); A, B = np.meshgrid(a, b, indexing="ij"); A, B = A.ravel(), B.ravel(); A2, B2 = (A + 1) % nu, (B + 1) % nv
    return np.stack([A * nv + B, A2 * nv + B, A2 * nv + B2, A * nv + B2], 1) + base


def obj(name, me, col=None):
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o


def col(name, parent=None, hidden=False):
    """hidden: the collection is only a store for instances. It is not linked to the scene, so nothing in it shows by itself."""
    c = bpy.data.collections.new(name)
    if not hidden: (parent or bpy.context.scene.collection).children.link(c)
    return c
