"""Short way to write shader nodes: sockets that can be added, multiplied, mixed.

    m, g = mat("asphalt")
    n = g.noise(g.pos, 3, 6)
    g.out(g.principled(color=(.03, .03, .03), rough=n * .2 + .3, normal=g.bump(n, .003)))
All plain materials fade into the evening haze with distance (cheap, no volume, no noise). emission_sampling is NONE unless light=True.
"""
import bpy

HAZE = (.072, .084, .115)
HAZE_LEN = 780.0
GLOW = (.275, .168, .112)                # haze low over the street, lit from below by shops, lamps and cars


class S:
    def __init__(s, g, k):
        s.g, s.k = g, k

    def _m(a, op, b=None, c=None, r=False):
        x, y = (b, a) if r else (a, b)
        vec = any(isinstance(q, S) and q.k.type in ("VECTOR", "RGBA") for q in (a, b)) or isinstance(b, tuple)
        if vec and op in ("ADD", "SUBTRACT", "MULTIPLY", "DIVIDE"):
            n = a.g.n("ShaderNodeVectorMath", operation=op)
            for i, q in enumerate((x, y)):
                a.g.put(n.inputs[i], q)
            return S(a.g, n.outputs[0])
        n = a.g.n("ShaderNodeMath", operation=op)
        for i, q in enumerate((x, y, c)):
            if q is not None:
                a.g.put(n.inputs[i], q)
        return S(a.g, n.outputs[0])

    def __add__(a, b): return a._m("ADD", b)
    def __radd__(a, b): return a._m("ADD", b, r=True)
    def __sub__(a, b): return a._m("SUBTRACT", b)
    def __rsub__(a, b): return a._m("SUBTRACT", b, r=True)
    def __mul__(a, b): return a._m("MULTIPLY", b)
    def __rmul__(a, b): return a._m("MULTIPLY", b, r=True)
    def __truediv__(a, b): return a._m("DIVIDE", b)
    def __rtruediv__(a, b): return a._m("DIVIDE", b, r=True)
    def __pow__(a, b): return a._m("POWER", b)
    def __gt__(a, b): return a._m("GREATER_THAN", b)
    def __lt__(a, b): return a._m("LESS_THAN", b)
    def __neg__(a): return a._m("MULTIPLY", -1.0)
    def min(a, b): return a._m("MINIMUM", b)
    def max(a, b): return a._m("MAXIMUM", b)
    def abs(a): return a._m("ABSOLUTE")
    def floor(a): return a._m("FLOOR")
    def frac(a): return a._m("FRACT")
    def sin(a): return a._m("SINE")
    def exp(a): return a._m("EXPONENT")
    def mod(a, b): return a._m("FLOORED_MODULO", b)
    def sat(a): return a.max(0.0).min(1.0)

    def map(a, x0, x1, y0=0.0, y1=1.0, smooth=False):
        n = a.g.n("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
        for k, v in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (a, x0, x1, y0, y1)):
            a.g.put(n.inputs[k], v)
        return S(a.g, n.outputs["Result"])

    def ss(a, x0, x1): return a.map(x0, x1, smooth=True)

    def _xyz(a):
        if not hasattr(a, "_s"):
            n = a.g.n("ShaderNodeSeparateXYZ")
            a.g.put(n.inputs[0], a)
            a._s = [S(a.g, o) for o in n.outputs]
        return a._s

    @property
    def x(a): return a._xyz()[0]
    @property
    def y(a): return a._xyz()[1]
    @property
    def z(a): return a._xyz()[2]


def back(t):
    """the take is one piece: 37.5 s of the film = -3"""
    return t if t < 20 else t - 40.5


class G:
    def __init__(s, nt):
        s.nt, s.links = nt, nt.links
        nt.nodes.clear()
        s._c = {}

    def n(s, kind, **kw):
        n = s.nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(s, sock, v):
        if isinstance(v, S):
            s.links.new(v.k, sock)
        elif v is not None:
            if sock.type == "RGBA" and not isinstance(v, (int, float)) and len(v) == 3:
                v = (*v, 1)
            elif sock.type in ("RGBA", "VECTOR") and isinstance(v, (int, float)):
                v = (v, v, v, 1)[: 4 if sock.type == "RGBA" else 3]
            sock.default_value = v

    def _once(s, key, f):
        if key not in s._c:
            s._c[key] = f()
        return s._c[key]

    @property
    def pos(s): return s._once("pos", lambda: S(s, s.n("ShaderNodeNewGeometry").outputs["Position"]))
    @property
    def normal(s): return s._once("nor", lambda: S(s, s.n("ShaderNodeNewGeometry").outputs["Normal"]))
    @property
    def uv(s): return s._once("uv", lambda: S(s, s.n("ShaderNodeTexCoord").outputs["UV"]))
    @property
    def obco(s): return s._once("ob", lambda: S(s, s.n("ShaderNodeTexCoord").outputs["Object"]))
    @property
    def gen(s): return s._once("gen", lambda: S(s, s.n("ShaderNodeTexCoord").outputs["Generated"]))
    @property
    def info(s): return s._once("info", lambda: s.n("ShaderNodeObjectInfo"))
    @property
    def rnd(s): return S(s, s.info.outputs["Random"])
    @property
    def obcol(s): return S(s, s.info.outputs["Color"])
    @property
    def obalpha(s): return S(s, s.info.outputs["Alpha"])
    @property
    def oloc(s): return S(s, s.info.outputs["Location"])
    @property
    def path(s): return s._once("lp", lambda: s.n("ShaderNodeLightPath"))
    @property
    def camera(s): return S(s, s.path.outputs["Is Camera Ray"])
    @property
    def diffuse_ray(s): return S(s, s.path.outputs["Is Diffuse Ray"])
    @property
    def dist(s): return s._once("cd", lambda: S(s, s.n("ShaderNodeCameraData").outputs["View Distance"]))

    @property
    def toward(s):
        """level direction from the ground to the eye, length 1"""
        def f():
            i = S(s, s.n("ShaderNodeNewGeometry").outputs["Incoming"])
            n = s.n("ShaderNodeVectorMath", operation="NORMALIZE")
            s.put(n.inputs[0], s.vec(i.x, i.y, 0.0))
            return S(s, n.outputs[0])
        return s._once("toward", f)

    def unit(s, v):
        n = s.n("ShaderNodeVectorMath", operation="NORMALIZE")
        s.put(n.inputs[0], v)
        return S(s, n.outputs[0])

    def knob(s, name, v):
        """a number that views.py can change afterwards (KEY=value), to compare several looks out of one build"""
        n = s.n("ShaderNodeValue")
        n.label = name
        n.outputs[0].default_value = v
        return S(s, n.outputs[0])

    def second(s, f=float):
        """a number in the shader that follows the film: f(second), -3 .. 8.2. Stills get it once, film/run.py for every picture"""
        from common import move
        n = s.n("ShaderNodeValue")
        move.num(n.outputs[0], "default_value", lambda t: float(f(back(t))))
        return S(s, n.outputs[0])

    def attr(s, name, out="Color"):
        return S(s, s.n("ShaderNodeAttribute", attribute_name=name).outputs[out])

    def vec(s, x=0.0, y=0.0, z=0.0):
        n = s.n("ShaderNodeCombineXYZ")
        for i, v in zip(n.inputs, (x, y, z)):
            s.put(i, v)
        return S(s, n.outputs[0])

    def val(s, v):
        n = s.n("ShaderNodeValue")
        n.outputs[0].default_value = v
        return S(s, n.outputs[0])

    def rgb(s, c):
        n = s.n("ShaderNodeRGB")
        n.outputs[0].default_value = (*c[:3], 1)
        return S(s, n.outputs[0])

    def noise(s, v, scale=1.0, detail=4.0, rough=.5, dist=0.0, lac=2.0, color=False, w=None, kind="FBM"):
        n = s.n("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D", noise_type=kind)
        for k, q in (("Vector", v), ("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", dist), ("Lacunarity", lac)):
            s.put(n.inputs[k], q)
        if w is not None:
            s.put(n.inputs["W"], w)
        return S(s, n.outputs["Color" if color else 0])

    def white(s, v):
        n = s.n("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        s.put(n.inputs["Vector"], v)
        return S(s, n.outputs["Value"])

    def voronoi(s, v, scale=1.0, feature="F1", out="Distance", rnd=1.0, metric="EUCLIDEAN", smooth=None):
        n = s.n("ShaderNodeTexVoronoi", feature=feature)
        if feature not in ("DISTANCE_TO_EDGE", "N_SPHERE_RADIUS"):
            n.distance = metric
        for k, q in (("Vector", v), ("Scale", scale), ("Randomness", rnd), ("Smoothness", smooth)):
            if q is not None and k in n.inputs:
                s.put(n.inputs[k], q)
        return S(s, n.outputs[out])

    def ramp(s, f, stops, mode="LINEAR"):
        n = s.n("ShaderNodeValToRGB")
        r = n.color_ramp
        r.interpolation = mode
        while len(r.elements) < len(stops):
            r.elements.new(1)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p
            e.color = (c, c, c, 1) if isinstance(c, (int, float)) else (*c, 1)
        s.put(n.inputs[0], f)
        return S(s, n.outputs[0])

    def mix(s, a, b, f, mode="MIX"):
        col = any(isinstance(q, tuple) or (isinstance(q, S) and q.k.type in ("RGBA", "VECTOR")) for q in (a, b))
        n = s.n("ShaderNodeMix", data_type="RGBA" if col else "FLOAT", clamp_factor=True)
        if col:
            n.blend_type = mode
        ins = [i for i in n.inputs if i.enabled]
        for i, v in zip(ins, (f, a, b)):
            s.put(i, v)
        return S(s, [o for o in n.outputs if o.enabled][0])

    def bump(s, h, dist=.01, strength=1.0, normal=None, filt=None):
        n = s.n("ShaderNodeBump")
        s.put(n.inputs["Height"], h)
        s.put(n.inputs["Distance"], dist)
        s.put(n.inputs["Strength"], strength)
        if filt is not None and "Filter Width" in n.inputs:
            s.put(n.inputs["Filter Width"], filt)
        if normal is not None:
            s.put(n.inputs["Normal"], normal)
        return S(s, n.outputs[0])

    def image(s, path, v=None, data=False, interp="Linear", ext="REPEAT", alpha=False):
        n = s.n("ShaderNodeTexImage", interpolation=interp, extension=ext)
        n.image = bpy.data.images.load(path, check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        if v is not None:
            s.put(n.inputs[0], v)
        c = S(s, n.outputs["Color"])
        return (c, S(s, n.outputs["Alpha"])) if alpha else c

    def rot(s, v, a):
        n = s.n("ShaderNodeVectorRotate", rotation_type="Z_AXIS")
        s.put(n.inputs["Vector"], v)
        s.put(n.inputs["Angle"], a)
        return S(s, n.outputs[0])

    def fresnel(s, ior=1.5, normal=None):
        n = s.n("ShaderNodeFresnel")
        s.put(n.inputs["IOR"], ior)
        s.put(n.inputs["Normal"], normal)
        return S(s, n.outputs[0])

    # shaders
    def principled(s, color=(.5, .5, .5), rough=.5, metal=0.0, normal=None, ior=1.5, spec=.5, emit=None, power=0.0, coat=0.0, coat_rough=.03,
                   trans=0.0, alpha=1.0, sheen=0.0, sss=0.0, coat_normal=None):
        n = s.n("ShaderNodeBsdfPrincipled")
        for k, v in (("Base Color", color), ("Roughness", rough), ("Metallic", metal), ("Normal", normal), ("IOR", ior), ("Specular IOR Level", spec),
                     ("Emission Color", emit), ("Emission Strength", power), ("Coat Weight", coat), ("Coat Roughness", coat_rough),
                     ("Coat Normal", coat_normal), ("Transmission Weight", trans), ("Alpha", alpha), ("Sheen Weight", sheen), ("Subsurface Weight", sss)):
            s.put(n.inputs[k], v)
        return S(s, n.outputs[0])

    def emit(s, color, power=1.0):
        n = s.n("ShaderNodeEmission")
        s.put(n.inputs[0], color)
        s.put(n.inputs[1], power)
        return S(s, n.outputs[0])

    def glossy(s, color=(1, 1, 1), rough=.02, normal=None, aniso=None, tangent=None):
        n = s.n("ShaderNodeBsdfAnisotropic")
        s.put(n.inputs["Color"], color)
        s.put(n.inputs["Roughness"], rough)
        s.put(n.inputs["Normal"], normal)
        if aniso is not None:
            s.put(n.inputs["Anisotropy"], aniso)
            s.put(n.inputs["Tangent"], tangent)
        return S(s, n.outputs[0])

    def clear(s, color=(1, 1, 1)):
        n = s.n("ShaderNodeBsdfTransparent")
        s.put(n.inputs[0], color)
        return S(s, n.outputs[0])

    def translucent(s, color):
        n = s.n("ShaderNodeBsdfTranslucent")
        s.put(n.inputs[0], color)
        return S(s, n.outputs[0])

    def mixs(s, a, b, f):
        n = s.n("ShaderNodeMixShader")
        s.put(n.inputs[0], f)
        s.links.new(a.k, n.inputs[1])
        s.links.new(b.k, n.inputs[2])
        return S(s, n.outputs[0])

    def adds(s, a, b):
        n = s.n("ShaderNodeAddShader")
        s.links.new(a.k, n.inputs[0])
        s.links.new(b.k, n.inputs[1])
        return S(s, n.outputs[0])

    def out(s, sh, haze=True, volume=None, disp=None):
        o = s.n("ShaderNodeOutputMaterial")
        if sh is not None:
            if haze:
                f = 1.0 - (s.dist / -HAZE_LEN).exp()
                low = (s.pos.z.max(0.0) / -40.0).exp() * s.dist.map(70, 420, 0.0, 1.0, True)
                f = (f * low.map(0, 1, 1.0, 1.8)).min(.9)
                sh = s.mixs(sh, s.emit(s.mix(HAZE, GLOW, low)), f * f.map(0, .06, .3, 1.0))
            s.links.new(sh.k, o.inputs["Surface"])
        if volume is not None:
            s.links.new(volume.k, o.inputs["Volume"])


def mat(name, light=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = "FRONT_BACK" if light else "NONE"
    return m, G(m.node_tree)
