"""The utopia: an endless green valley in the first sun, with water worlds in the sky. Each world is a window into a real place that stands elsewhere in the scene (ray portals).
blender -b --factory-startup -P utopia.py -- --t 10 --res 960x540 --spp 48 --out a.jpg          (several times: --t 2,10,14 --out dir/)
a run of pictures: --frames 0-120 --fps 60 --blur .5 --out dir/ (picture n shows t = n / fps, pictures that exist are skipped)
cam_at(t) = the flight, update(t) = everything that lives; t = 0 .. 16.6 s; --fisheye 230 = the same place and direction through a round lens"""
import bpy, sys, os, math, time, argparse, numpy as np
from mathutils import Vector, Matrix, Quaternion
ROOT = os.path.dirname(os.path.abspath(__file__)) + "/"; PH = ROOT + "ph/"; HD = PH + "hdri/"; sys.path.insert(0, ROOT); import land_make as LM
A = argparse.ArgumentParser(); [A.add_argument("--" + k, default=v) for k, v in dict(t="10", res="960x540", out="a.jpg", cam="", off="", place="").items()]; A.add_argument("--spp", type=int, default=48); A.add_argument("--frames", default=""); A.add_argument("--fps", type=float, default=60.); A.add_argument("--blur", type=float, default=0.); A.add_argument("--fisheye", type=float, default=0.); A.add_argument("--exp", type=float, default=0.); A.add_argument("--lod", type=float, default=1.); a = A.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
T0 = time.time(); say = lambda *x: print(f"[{time.time() - T0:6.1f} s]", *x, flush=True); R = np.random.default_rng(7); OFF = a.off.split(",")
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; LIB = bpy.data.collections.new("lib"); S.collection.children.link(LIB); LIB.hide_render = True
SUNAZ, SUNEL = math.radians(102.5), math.radians(13.)                          # the sun stands a little left of the end of the valley
SUN = Vector((math.cos(SUNAZ) * math.cos(SUNEL), math.sin(SUNAZ) * math.cos(SUNEL), math.sin(SUNEL)))
smooth = LM.smooth
# ---------------------------------------------------------------- node helpers
class G:
    def __init__(s, t): s.t = t; s.L = t.links.new
    def n(s, kind, **k):
        q = s.t.nodes.new(kind); inp = k.pop("i", {}); [setattr(q, x, y) for x, y in k.items()]
        for x, y in inp.items():
            p = q.inputs[x]
            if isinstance(y, bpy.types.NodeSocket): s.L(y, p)
            else: p.default_value = y
        return q
    def m(s, op, *v): return s.n("ShaderNodeMath", operation=op, i=dict(enumerate(v))).outputs[0]
    def v(s, op, *v): q = s.n("ShaderNodeVectorMath", operation=op); [(s.L(y, q.inputs[x]) if isinstance(y, bpy.types.NodeSocket) else setattr(q.inputs[x], "default_value", y)) for x, y in enumerate(v)]; return q.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]
    def sc(s, v, f): q = s.n("ShaderNodeVectorMath", operation="SCALE", i={0: v}); (s.L(f, q.inputs["Scale"]) if isinstance(f, bpy.types.NodeSocket) else setattr(q.inputs["Scale"], "default_value", f)); return q.outputs["Vector"]
    def mix(s, f, x, y, mode="MIX"):
        q = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for p, y_ in ((q.inputs[0], f), (q.inputs[6], x), (q.inputs[7], y)):
            if isinstance(y_, bpy.types.NodeSocket): s.L(y_, p)
            else: p.default_value = y_ if not hasattr(y_, "__len__") or len(y_) == 4 else (*y_, 1.)
        return q.outputs[2]
    def ramp(s, x, lo, hi, to0=0., to1=1., soft=True): return s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if soft else "LINEAR", i={0: x, 1: lo, 2: hi, 3: to0, 4: to1}).outputs[0]
    def noise(s, vec, scale, det=4., rough=.55): return s.n("ShaderNodeTexNoise", i={"Vector": vec, "Scale": scale, "Detail": det, "Roughness": rough}).outputs[0]
    def attr(s, name, kind="GEOMETRY", out="Fac"): return s.n("ShaderNodeAttribute", attribute_name=name, attribute_type=kind).outputs[out]
    def box(s, path, scale, vec, col=True, blend=.35): q = s.n("ShaderNodeTexImage", projection="BOX", projection_blend=blend, i={0: s.sc(vec, scale)}); q.image = image(path, col); return q.outputs[0]
    def xyz(s, v): return s.n("ShaderNodeSeparateXYZ", i={0: v}).outputs
    def vec(s, x, y, z): return s.n("ShaderNodeCombineXYZ", i={0: x, 1: y, 2: z}).outputs[0]
def image(path, col=True): im = bpy.data.images.load(path, check_existing=True); (im.colorspace_settings.name == ("sRGB" if col else "Non-Color")) or path.endswith("hdr") or setattr(im.colorspace_settings, "name", "sRGB" if col else "Non-Color"); return im
def mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; g = G(m.node_tree); return m, g, g.n("ShaderNodeOutputMaterial")
def mesh(name, V, F, mats=(), attrs=None, mi=None, smooth=True, col=None, uv=None):
    d = bpy.data.meshes.new(name); V = np.asarray(V, "f4"); F = np.asarray(F, "i4"); k = F.shape[1]; d.vertices.add(len(V)); d.vertices.foreach_set("co", V.ravel()); d.loops.add(F.size); d.loops.foreach_set("vertex_index", F.ravel()); d.polygons.add(len(F)); d.polygons.foreach_set("loop_start", np.arange(len(F), dtype="i4") * k); [d.materials.append(m) for m in mats]
    if mi is not None: d.polygons.foreach_set("material_index", np.asarray(mi, "i4"))
    d.polygons.foreach_set("use_smooth", np.full(len(F), smooth))
    for nm, v in (attrs or {}).items(): v = np.asarray(v, "f4"); d.attributes.new(nm, "FLOAT" if v.ndim == 1 else "FLOAT_VECTOR", "POINT").data.foreach_set("value" if v.ndim == 1 else "vector", v.ravel())
    if uv is not None: d.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, "f4").ravel())
    d.update(calc_edges=True); o = bpy.data.objects.new(name, d); (col or S.collection).objects.link(o); return o
def coll(name): c = bpy.data.collections.new(name); LIB.children.link(c); return c
def scatter(name, P, spin, size, idx, col, tint=None, snow=None, tilt=None, hz=(0, 0, 0), hd=0.):
    """instances of the objects of a collection on points; colour and snow travel with each one"""
    n = len(P); d = bpy.data.meshes.new(name); d.vertices.add(n); d.vertices.foreach_set("co", np.asarray(P, "f4").ravel()); rot = np.zeros((n, 3), "f4"); rot[:, 2] = spin
    if tilt is not None: rot[:, :2] = tilt
    tint = np.ones((n, 3), "f4") if tint is None else tint; snow = np.zeros(n, "f4") if snow is None else np.broadcast_to(snow, n)
    for k, ty, v in (("rot", "FLOAT_VECTOR", rot), ("size", "FLOAT", size), ("idx", "INT", idx), ("tint", "FLOAT_VECTOR", tint), ("snow", "FLOAT", snow), ("hz", "FLOAT_VECTOR", np.tile(np.asarray(hz, "f4"), (n, 1))), ("hd", "FLOAT", np.full(n, hd, "f4"))): d.attributes.new(k, ty, "POINT").data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", np.asarray(v, "i4" if ty == "INT" else "f4").ravel())
    o = bpy.data.objects.new(name, d); S.collection.objects.link(o); t = bpy.data.node_groups.new(name, "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g = G(t); gi, go = g.n("NodeGroupInput"), g.n("NodeGroupOutput"); at = lambda k, ty: g.n("GeometryNodeInputNamedAttribute", data_type=ty, i={"Name": k}).outputs[0]
    ci = g.n("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = col; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True; pt = g.n("GeometryNodeMeshToPoints", i={0: gi.outputs[0]}); ip = g.n("GeometryNodeInstanceOnPoints", i={"Points": pt.outputs[0], "Instance": ci.outputs[0], "Pick Instance": True, "Instance Index": at("idx", "INT")}); g.L(at("size", "FLOAT"), ip.inputs["Scale"]); g.L(g.n("FunctionNodeEulerToRotation", i={0: at("rot", "FLOAT_VECTOR")}).outputs[0], ip.inputs["Rotation"]); g.L(ip.outputs[0], go.inputs[0]); md = o.modifiers.new("i", "NODES"); md.node_group = t; return o
CLOCK = []                                                                 # every node that shows the time in seconds
import hashlib
def kept(name, f, src):
    """numbers that take long to work out are kept on the disk; made again when the code or the land they come from changes"""
    k = hashlib.md5((src + str(a.lod) + str(os.path.getmtime(ROOT + "land.npz"))).encode()).hexdigest()[:10]; p = f"{ROOT}kept_{name}_{k}.npz"
    if not os.path.exists(p): q = f(); np.savez(p + ".part.npz", **{str(i): v for i, v in enumerate(q)}); os.replace(p + ".part.npz", p)
    d = np.load(p); return [d[str(i)] for i in range(len(d.files))]
# ---------------------------------------------------------------- skies: real panoramas, and a small soft copy of each that gives the haze its colour
def pixels(path):
    im = image(path); w, h = im.size; q = np.empty(w * h * 4, "f4"); im.pixels.foreach_get(q); return q.reshape(h, w, 4)[:, :, :3]
SOFT = {}
def soft(name):
    if name not in SOFT:
        c = f"{ROOT}soft_{name}.npy"
        if not os.path.exists(c):
            q = np.minimum(pixels(HD + name), 14.); h, w = q.shape[:2]; k = h // 64; q = q[:64 * k, :128 * k].reshape(64, k, 128, k, 3).mean((1, 3)); b = q.copy()
            for _ in range(26): b = (np.roll(b, 1, 1) + np.roll(b, -1, 1) + b * 2) / 4; p = np.pad(b, ((1, 1), (0, 0), (0, 0)), "edge"); b = (p[:-2] + p[2:] + p[1:-1] * 2) / 4
            np.save(c, b)
        b = np.load(c); im = bpy.data.images.new("soft_" + name, 128, 64, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(np.concatenate([b, np.ones((64, 128, 1))], 2).astype("f4").ravel()); im.pack(); SOFT[name] = im
    return SOFT[name]
def sun_of(name):
    """where the sun stands in a panorama: angle round z and height"""
    c = f"{ROOT}sun_{name}.npy"
    if not os.path.exists(c): q = pixels(HD + name).sum(2); q = q * (q > q.max() * .7); h, w = q.shape; y, x = np.nonzero(q); k = q[y, x]; np.save(c, [(.5 - (x * k).sum() / k.sum() / w) * 2 * math.pi, ((y * k).sum() / k.sum() / h - .5) * math.pi])
    return np.load(c)
def turn(g, d, sky):
    """direction in the scene -> direction in the panorama (its sun turned to where ours stands, and lifted a little)"""
    d = g.n("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE", i={"Vector": d, "Axis": (math.sin(sky["az"]), -math.cos(sky["az"]), 0), "Angle": -sky["lift"]}).outputs[0] if abs(sky["lift"]) > 1e-3 else d; return g.n("ShaderNodeVectorRotate", rotation_type="Z_AXIS", i={"Vector": d, "Angle": sky["rot"]}).outputs[0]
def sky_of(name, az, el=None, gain=1., tint=(1, 1, 1), lift=None):
    s = sun_of(name); return dict(name=name, az=az, rot=s[0] - az, lift=(0. if el is None else el - s[1]) if lift is None else lift, el=s[1] if el is None else el, gain=gain, tint=tint)
HOME = dict(sky=sky_of(os.environ.get("SKYN", "kloppenheim_06") + "_puresky_8k.hdr", SUNAZ, SUNEL, float(os.environ.get("SKYG", 1.12)), (1.10, 1., .90)), z0=0., haze=(1 / 17500., 1100.), low=(1 / 7000., 42.), sunny=(1.18, .80, .47), gold=1.30, sat=1.22, mild=(1.06, 1.10, 1.02))
# ---------------------------------------------------------------- air: every surface is seen through the haze between it and the eye (exact for a layer that thins with height)
def haze_of(g, p):
    """how much haze lies on the way, and its colour. p = the valley, a place inside a world, or None: read from the instance (trees stand in both)"""
    lp = g.n("ShaderNodeLightPath"); ge = g.n("ShaderNodeNewGeometry"); L = lp.outputs["Ray Length"]; I = ge.outputs["Incoming"]; see = g.m("SUBTRACT", 1., g.m("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))
    def inside():
        hz, hd = (p["hz"], p["hd"]) if p else (g.attr("hz", "INSTANCER", "Vector"), g.attr("hd", "INSTANCER")); mu = g.m("MAXIMUM", g.v("DOT_PRODUCT", g.sc(I, -1.), tuple(SUN)), 0.); return g.m("SUBTRACT", 1., g.m("EXPONENT", g.m("MULTIPLY", g.m("MULTIPLY", L, hd), -1.))), g.sc(hz, g.m("ADD", .92, g.m("MULTIPLY", g.m("POWER", mu, 7.), 1.1)))
    if p and "hz" in p: f, c = inside(); return g.m("MULTIPLY", f, see), c
    q = p or HOME; z1 = g.m("SUBTRACT", g.xyz(ge.outputs["Position"])[2], q["z0"]); z0 = g.m("ADD", z1, g.m("MULTIPLY", g.xyz(I)[2], L)); tau = None; dz = g.m("SUBTRACT", z1, z0); dz = g.m("ADD", dz, g.m("MULTIPLY", g.m("LESS_THAN", g.m("ABSOLUTE", dz), .05), .1))
    for dens, H in (q["haze"], q["low"]):
        e0 = g.m("EXPONENT", g.m("DIVIDE", g.m("MAXIMUM", z0, -H), -H)); e1 = g.m("EXPONENT", g.m("DIVIDE", g.m("MAXIMUM", z1, -H), -H)); x = g.m("MULTIPLY", g.m("MULTIPLY", g.m("ABSOLUTE", g.m("DIVIDE", g.m("SUBTRACT", e0, e1), dz)), H * dens), L); x = g.m("MULTIPLY", x, g.ramp(g.noise(g.v("ADD", ge.outputs["Position"], (0., 900., 0.)), 1 / 520., 3.), .40, .68, .35, 2.6)) if H < 100 else x; tau = x if tau is None else g.m("ADD", tau, x)
    if "mist" not in OFF: tau = g.m("ADD", tau, mist(g, ge.outputs["Position"], I, L, q))
    f = g.m("SUBTRACT", 1., g.m("EXPONENT", g.m("MULTIPLY", tau, -1.))); c = hazecol(g, g.sc(I, -1.), q)
    if p is None: f2, c2 = inside(); isin = g.m("LESS_THAN", g.xyz(ge.outputs["Position"])[1], -46000.); f = g.m("ADD", g.m("MULTIPLY", f, g.m("SUBTRACT", 1., isin)), g.m("MULTIPLY", f2, isin)); c = g.mix(isin, c, c2)
    return g.m("MULTIPLY", f, see), c
MIST = dict(top=62., H=15., dens=1 / 95., cell=330., n=8)
def mist(g, P, I, L, p):
    """banks of mist on the low ground: the piece of the way that lies in the lowest air is walked in a few steps through a slow noise"""
    key = "mist"; t = bpy.data.node_groups.get(key)
    if not t:
        t = bpy.data.node_groups.new(key, "ShaderNodeTree"); [t.interface.new_socket(n, in_out="INPUT", socket_type=k) for n, k in (("P", "NodeSocketVector"), ("I", "NodeSocketVector"), ("L", "NodeSocketFloat"))]; t.interface.new_socket("tau", in_out="OUTPUT", socket_type="NodeSocketFloat"); h = G(t); gi, go = h.n("NodeGroupInput"), h.n("NodeGroupOutput"); P_, I_, L_ = gi.outputs[0], gi.outputs[1], gi.outputs[2]; tv = h.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); M = MIST
        x = h.xyz(P_); ix = h.xyz(I_); z1 = h.m("SUBTRACT", x[2], h.m("MULTIPLY", h.m("MAXIMUM", x[1], 0.), .0012)); up = h.m("MAXIMUM", h.m("ADD", ix[2], .0012), .004); way = h.m("MINIMUM", L_, h.m("DIVIDE", h.m("MAXIMUM", h.m("SUBTRACT", M["top"], z1), 0.), up)); step = h.m("DIVIDE", way, float(M["n"])); drift = h.vec(h.m("MULTIPLY", tv.outputs[0], -2.4), h.m("MULTIPLY", tv.outputs[0], 1.1), h.m("MULTIPLY", tv.outputs[0], -.35)); s = None
        for k in range(M["n"]):
            u = h.m("MULTIPLY", step, k + .5); q = h.v("ADD", P_, h.sc(I_, u)); z = h.m("ADD", z1, h.m("MULTIPLY", up, u)); n = h.n("ShaderNodeTexNoise", i={"Vector": h.v("MULTIPLY", h.v("ADD", q, drift), (1., .75, 2.2)), "Scale": 1. / M["cell"], "Detail": 4., "Roughness": .56}).outputs[0]
            e = h.m("MULTIPLY", h.m("EXPONENT", h.m("DIVIDE", h.m("MAXIMUM", z, 0.), -M["H"])), h.ramp(z, M["top"], M["top"] * .5)); near = h.ramp(h.xyz(q)[1], 620., 1500.); e = h.m("MULTIPLY", e, h.m("MULTIPLY", h.ramp(n, .47, .74), near)); s = e if s is None else h.m("ADD", s, e)
        h.L(h.m("MULTIPLY", h.m("MULTIPLY", h.m("MULTIPLY", s, step), M["dens"]), h.ramp(tv.outputs[0], 7., 17.5, 1., .34)), go.inputs[0])      # towards the end the morning mist lifts
    q = g.n("ShaderNodeGroup"); q.node_tree = t; g.L(P, q.inputs[0]); g.L(I, q.inputs[1]); g.L(L, q.inputs[2]); return q.outputs[0]
BOUNCE = 4.6
def bounce(g, sh, c):
    """light that the sunny meadow throws back on the dark side of the rock we pass. Only on that rock, and only from t = 9 on, so that the opening stays as it is"""
    ge = g.n("ShaderNodeNewGeometry"); x = g.xyz(ge.outputs["Position"]); n = g.xyz(ge.outputs["Normal"]); tv = g.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); lp = g.n("ShaderNodeLightPath"); M = lambda *q: g.m("MULTIPLY", *q)
    where = M(M(g.ramp(x[0], 60., 260.), g.ramp(x[0], 2600., 1700.)), M(g.ramp(x[1], 900., 1300.), g.ramp(x[1], 4200., 3200.))); up = g.ramp(x[2], 8., 60.); face = g.m("ADD", .42, g.m("ADD", M(n[0], -.42), g.m("ADD", M(n[1], -.20), M(n[2], -.10)))); k = M(M(where, up), M(g.ramp(tv.outputs[0], 9., 12.), M(g.m("MAXIMUM", face, .10), M(BOUNCE / math.pi, lp.outputs["Is Camera Ray"]))))
    return g.n("ShaderNodeAddShader", i={0: sh, 1: g.n("ShaderNodeEmission", i={0: g.mix(1., c, (1., .80, .52), "MULTIPLY"), 1: k}).outputs[0]}).outputs[0]
def air(g, sh, p, out, al=None):
    if "air" not in OFF:
        f, c = haze_of(g, p)
        if p is None or p is HOME:                                         # in the second half we fly close along the shady side of the rock: a little lit air lifts its darkness. Nothing before t = 9
            tv = g.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); lp = g.n("ShaderNodeLightPath"); e = g.m("MULTIPLY", g.ramp(tv.outputs[0], 9., 12.6, 0., .04), g.m("SUBTRACT", 1., g.m("EXPONENT", g.m("DIVIDE", lp.outputs["Ray Length"], -320.)))); e = g.m("MULTIPLY", e, g.m("SUBTRACT", 1., g.m("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))); e = g.m("MULTIPLY", e, g.m("GREATER_THAN", g.xyz(g.n("ShaderNodeNewGeometry").outputs["Position"])[1], -46000.)); f = g.m("SUBTRACT", 1., g.m("MULTIPLY", g.m("SUBTRACT", 1., f), g.m("SUBTRACT", 1., e)))
        sh = g.n("ShaderNodeMixShader", i={0: f, 1: sh, 2: g.n("ShaderNodeEmission", i={0: c}).outputs[0]}).outputs[0]
    if al is not None: sh = g.n("ShaderNodeMixShader", i={0: al, 1: g.n("ShaderNodeBsdfTransparent").outputs[0], 2: sh}).outputs[0]
    g.L(sh, out.inputs[0])
def hazecol(g, d, p):
    s = p["sky"]; x = g.xyz(d); flat = g.vec(x[0], x[1], g.m("MAXIMUM", x[2], .035)); e = g.n("ShaderNodeTexEnvironment", i={0: turn(g, flat, s)}); e.image = soft(s["name"]); c = g.mix(1., e.outputs[0], tuple(q * s["gain"] * w for q, w in zip(s["tint"], p.get("mild", (1, 1, 1)))), "MULTIPLY"); c = g.n("ShaderNodeHueSaturation", i={"Color": c, "Saturation": s.get("sat", p.get("sat", 1.))}).outputs[0]
    sd = (math.cos(s["az"]) * math.cos(s["el"]), math.sin(s["az"]) * math.cos(s["el"]), math.sin(s["el"])); mu = g.m("MAXIMUM", g.v("DOT_PRODUCT", d, sd), 0.); return g.v("ADD", c, g.sc(p["sunny"], g.m("MULTIPLY", g.m("ADD", g.m("MULTIPLY", g.m("POWER", mu, 6.), .42), g.m("ADD", g.m("MULTIPLY", g.m("POWER", mu, 40.), .55), g.m("MULTIPLY", g.m("POWER", mu, 420.), 1.6))), p["gold"])))
def sparkle(g, sh, normal, most, tight=420.):
    """the sun on moving water: many small lights, never a burnt patch (the lamp itself does not mirror)"""
    ge = g.n("ShaderNodeNewGeometry"); r = g.v("REFLECT", g.sc(ge.outputs["Incoming"], -1.), normal); mu = g.m("MAXIMUM", g.v("DOT_PRODUCT", r, tuple(SUN)), 0.); x = g.m("ADD", g.m("MULTIPLY", g.m("POWER", mu, tight), 1.), g.m("MULTIPLY", g.m("POWER", mu, 60.), .025)); return g.n("ShaderNodeAddShader", i={0: sh, 1: g.n("ShaderNodeEmission", i={0: (1., .80, .55, 1), 1: g.m("MULTIPLY", x, most)}).outputs[0]}).outputs[0]
def skycol(g, d, p, most):
    s = p["sky"]; e = g.n("ShaderNodeTexEnvironment", i={0: turn(g, d, s)}); e.image = image(HD + s["name"]); c = g.v("MINIMUM", e.outputs[0], (most,) * 3); c = g.mix(1., c, tuple(q * s["gain"] for q in s["tint"]), "MULTIPLY")
    c = g.n("ShaderNodeHueSaturation", i={"Color": c, "Saturation": p.get("sat", 1.)}).outputs[0]; x = g.xyz(d)[2]; c = g.mix(1., c, g.mix(g.ramp(x, .10, .52), (1.04, 1., .96), (.62, .84, 1.12)), "MULTIPLY"); mu = g.m("MAXIMUM", g.v("DOT_PRODUCT", d, tuple(SUN)), 0.); glow = g.m("ADD", g.m("MULTIPLY", g.m("POWER", mu, 22.), .50), g.m("ADD", g.m("MULTIPLY", g.m("POWER", mu, 260.), 1.7), g.m("MULTIPLY", g.m("POWER", mu, 7000.), 22.))); c = g.v("ADD", c, g.sc(p["sunny"], g.m("MULTIPLY", glow, p["gold"])))       # the sun burns through the cloud
    return g.mix(g.m("EXPONENT", g.m("MULTIPLY", g.m("MAXIMUM", x, 0.), -16.)), c, hazecol(g, d, p))        # the lowest sky is haze
exec(open(ROOT + "u_land.py").read()); exec(open(ROOT + "u_trees.py").read()); exec(open(ROOT + "u_places.py").read()); exec(open(ROOT + "u_worlds.py").read()); exec(open(ROOT + "u_air.py").read()); exec(open(ROOT + "u_life.py").read()); exec(open(ROOT + "u_draw.py").read())
