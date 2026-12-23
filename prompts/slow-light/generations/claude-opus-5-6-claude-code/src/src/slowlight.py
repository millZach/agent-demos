"""Shader pieces for slow light. Inside Blender.
Everything further than about 100 m is lit here instead of by the sun lamp: for each point the shader works out how high the sun stood when the light
that reaches us now left that point, and sends one ray towards that sun. So every distance shows its own hour."""
import bpy, math, os, pathlib
import world
ROOT = pathlib.Path(__file__).resolve().parent.parent
try: from look import FILL                                       # how much stronger the sky counts as light in the shade than as a thing to look at
except ImportError: FILL = 1.7
DATA = ROOT / "tex" / os.environ.get("SL_SNAP", "")      # a frozen copy of the land, see tools/snap.py
class Nodes:
    """Short way to write node trees: sockets in, socket out."""
    def __init__(s, nt): s.nt = nt; s.x = 0
    def new(s, t, **k):
        n = s.nt.nodes.new(t); s.x += 40; n.location = (s.x, -(s.x // 40 % 12) * 60)
        for a, v in k.items(): setattr(n, a, v)
        return n
    def put(s, sock, v):
        if v is None: return
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        elif hasattr(sock, "default_value"):
            try: sock.default_value = v
            except (TypeError, ValueError): n = len(sock.default_value); v = tuple(v) if hasattr(v, "__len__") else (v,) * n; sock.default_value = (v + (1.0,))[:n]
    def m(s, op, a, b=None, c=None, clamp=False):
        n = s.new("ShaderNodeMath", operation=op, use_clamp=clamp); [s.put(n.inputs[i], v) for i, v in enumerate((a, b, c))]; return n.outputs[0]
    def v(s, op, a, b=None, scale=None):
        n = s.new("ShaderNodeVectorMath", operation=op); s.put(n.inputs[0], a); s.put(n.inputs[1], b); s.put(n.inputs["Scale"], scale) if scale is not None else None; return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs[0]
    def xyz(s, x=0., y=0., z=0.): n = s.new("ShaderNodeCombineXYZ"); [s.put(n.inputs[i], q) for i, q in enumerate((x, y, z))]; return n.outputs[0]
    def sep(s, a): n = s.new("ShaderNodeSeparateXYZ"); s.put(n.inputs[0], a); return n.outputs
    def mix(s, t, a, b, kind="MIX"):
        n = s.new("ShaderNodeMix", data_type="RGBA", blend_type=kind, clamp_factor=True); s.put(n.inputs[0], t); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def step(s, a, lo, hi, x=0., y=1., smooth=True):
        n = s.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR", clamp=True); [s.put(n.inputs[i], q) for i, q in enumerate((a, lo, hi, x, y))]; return n.outputs[0]
    def noise(s, vec, scale, detail=4., rough=.55, dist=0.): n = s.new("ShaderNodeTexNoise"); s.put(n.inputs["Vector"], vec); s.put(n.inputs["Scale"], scale); s.put(n.inputs["Detail"], detail); s.put(n.inputs["Roughness"], rough); s.put(n.inputs["Distortion"], dist); return n.outputs[0]
    def attr(s, name, kind="Color", where="GEOMETRY"): return s.new("ShaderNodeAttribute", attribute_name=name, attribute_type=where).outputs[kind]
    def image(s, path, vec, space="Non-Color", ext="EXTEND", interp="Linear", proj=None):
        f = ROOT / path; im = bpy.data.images.get(f.name) or bpy.data.images.load(str(f)); im.colorspace_settings.name = space; n = s.new("ShaderNodeTexImage", image=im, extension=ext, interpolation=interp); s.put(n.inputs[0], vec); return n.outputs[0]
def group():
    """Node group SlowLight. In: Albedo, Normal, Night (how bright the starlight is), Bounce. Out: Emission shader, Sun (height in degrees), Lit."""
    if "SlowLight" in bpy.data.node_groups: return bpy.data.node_groups["SlowLight"]
    g = bpy.data.node_groups.new("SlowLight", "ShaderNodeTree"); I = g.interface
    for n, t, d in (("Albedo", "NodeSocketColor", (.4, .4, .4, 1)), ("Normal", "NodeSocketVector", (0, 0, 1)), ("Night", "NodeSocketFloat", .05), ("Bounce", "NodeSocketFloat", .5), ("Shade", "NodeSocketFloat", 1.0), ("Time", "NodeSocketFloat", 0.0), ("Eye", "NodeSocketVector", tuple(world.EYE))): I.new_socket(n, in_out="INPUT", socket_type=t).default_value = d
    for n, t in (("Emission", "NodeSocketShader"), ("Sun", "NodeSocketFloat"), ("Lit", "NodeSocketFloat")): I.new_socket(n, in_out="OUTPUT", socket_type=t)
    k = Nodes(g); a, o = k.new("NodeGroupInput"), k.new("NodeGroupOutput"); i = a.outputs; P = k.new("ShaderNodeNewGeometry").outputs["Position"]; m, v = k.m, k.v; z = math.radians(world.SUN_AZ); D2R = math.pi / 180
    R = v("SUBTRACT", P, i["Eye"]); d = v("LENGTH", R); h = v("DOT_PRODUCT", R, (math.sin(z), math.cos(z), 0)); up = k.sep(R)[2]; now = m("MULTIPLY_ADD", i["Time"], world.RATE, world.SUN_NOW); th = now
    for _ in range(4): r = m("MULTIPLY", th, D2R); th = m("SUBTRACT", now, m("MULTIPLY", world.RATE / world.C, m("ADD", d, m("SUBTRACT", m("MULTIPLY", h, m("COSINE", r)), m("MULTIPLY", up, m("SINE", r))))))
    r = m("MULTIPLY", th, D2R); c = m("COSINE", r); S = k.xyz(m("MULTIPLY", c, -math.sin(z)), m("MULTIPLY", c, -math.cos(z)), m("SINE", r))
    wn = k.new("ShaderNodeTexWhiteNoise", noise_dimensions="3D"); k.put(wn.inputs["Vector"], v("SCALE", P, scale=917.3)); S2 = v("ADD", S, v("SCALE", v("SUBTRACT", wn.outputs["Color"], (.5, .5, .5)), scale=.0095))
    n = i["Normal"]; rc = k.new("ShaderNodeRaycast"); k.put(rc.inputs["Position"], v("ADD", P, v("SCALE", n, scale=m("MULTIPLY", d, .00025)))); k.put(rc.inputs["Direction"], S2); rc.inputs["Length"].default_value = 6000; lit = m("SUBTRACT", 1.0, rc.outputs[0])
    nl = m("MULTIPLY", m("MAXIMUM", v("DOT_PRODUCT", n, S), 0.0), lit); u = m("DIVIDE", m("ADD", th, 6.0), 42.0); sun = k.image("tex/sl_sun.exr", k.xyz(u, .2)); sky = v("SCALE", k.image("tex/sl_sun.exr", k.xyz(u, .8)), scale=FILL); nz = k.sep(n)[2]
    # Ground the sun has not reached yet today keeps its frost, and stays dark and wet for a while after. Our sun climbs straight up, so whatever hides it lower down hid it earlier.
    w1, w2, w3 = k.sep(wn.outputs["Color"]); wz = k.new("ShaderNodeTexWhiteNoise", noise_dimensions="3D"); k.put(wz.inputs["Vector"], v("SCALE", P, scale=533.7)); side = m("MULTIPLY", m("SUBTRACT", wz.outputs[0], .5), .035); at = v("ADD", P, v("SCALE", n, scale=m("MULTIPLY", d, .0004)))
    def early(back):
        q = m("MULTIPLY", m("MAXIMUM", m("SUBTRACT", th, back), .15), D2R); cq = m("COSINE", q); az = m("ADD", side, z); D = k.xyz(m("MULTIPLY", cq, m("MULTIPLY", m("SINE", az), -1.0)), m("MULTIPLY", cq, m("MULTIPLY", m("COSINE", az), -1.0)), m("SINE", q)); c2 = k.new("ShaderNodeRaycast"); k.put(c2.inputs["Position"], at); k.put(c2.inputs["Direction"], D); c2.inputs["Length"].default_value = 1500; return c2.outputs[0]
    lies = k.step(m("ADD", nz, m("MULTIPLY", m("SUBTRACT", k.noise(P, .55, 5, .65), .5), .55)), .12, .62, .10, .94); near_ = k.step(d, 70, 130); ice = m("MULTIPLY", m("MULTIPLY", early(m("MULTIPLY", w1, 5.0)), lies), m("MULTIPLY", i["Shade"], near_)); wet = m("MULTIPLY", early(m("MULTIPLY_ADD", w2, 11.0, 4.0)), m("MULTIPLY", i["Shade"], near_))
    alb = k.mix(ice, k.mix(m("MULTIPLY", wet, .42), i["Albedo"], v("MULTIPLY", i["Albedo"], (.40, .37, .35))), (.76, .83, .92, 1))
    ao = k.new("ShaderNodeAmbientOcclusion", samples=2); k.put(ao.inputs["Distance"], m("MULTIPLY", d, .07)); k.put(ao.inputs["Normal"], n); open_ = ao.outputs["AO"]
    E = v("SCALE", sun, scale=nl); face = m("MULTIPLY_ADD", v("DOT_PRODUCT", n, (-math.sin(z) * .6, -math.cos(z) * .6, .8)), .5, .5); E = v("ADD", E, v("SCALE", sky, scale=m("MULTIPLY", face, open_)))
    ground = v("ADD", v("SCALE", sun, scale=m("MAXIMUM", m("SINE", r), 0.0)), sky); share = m("ADD", m("MULTIPLY", m("SUBTRACT", 1.0, nz), .5), m("MULTIPLY", m("SUBTRACT", 1.0, open_), .35)); E = v("ADD", E, v("MULTIPLY", v("SCALE", ground, scale=m("MULTIPLY", share, i["Bounce"])), (.47, .385, .295)))
    E = v("ADD", E, v("SCALE", k.xyz(.42 * FILL, .58 * FILL, 1.0 * FILL), scale=m("MULTIPLY", i["Night"], m("MULTIPLY", open_, m("MULTIPLY_ADD", m("POWER", m("MULTIPLY_ADD", v("DOT_PRODUCT", n, (-.60, -.42, .68)), .5, .5), 1.7), .95, .22)))))
    L = v("SCALE", v("MULTIPLY", E, alb), scale=1 / math.pi); lu = m("DIVIDE", m("LOGARITHM", m("DIVIDE", d, 10.0), math.e), math.log(1200.0)); s = k.sep(R); az = m("DIVIDE", m("ARCTAN2", s[0], s[1]), 2 * math.pi); w = m("FRACT", m("ADD", m("SUBTRACT", az, world.SUN_AZ / 360), .5))
    L = v("ADD", v("MULTIPLY", L, k.image("tex/sl_trans.exr", k.xyz(lu, .5))), k.image("tex/sl_haze.exr", k.xyz(lu, w))); e = k.new("ShaderNodeEmission"); k.put(e.inputs[0], L); k.put(o.inputs["Emission"], e.outputs[0]); k.put(o.inputs["Sun"], th); k.put(o.inputs["Lit"], nl); return g
def use(k, albedo, normal=None, night=.05, bounce=.5, shade=0.0):
    n = k.new("ShaderNodeGroup"); n.node_tree = group(); k.put(n.inputs["Albedo"], albedo); k.put(n.inputs["Normal"], normal if normal is not None else k.new("ShaderNodeNewGeometry").outputs["Normal"]); n.inputs["Night"].default_value = night; n.inputs["Bounce"].default_value = bounce; n.inputs["Shade"].default_value = shade; return n.outputs
def material(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; k = Nodes(m.node_tree); return m, k, k.new("ShaderNodeOutputMaterial")
