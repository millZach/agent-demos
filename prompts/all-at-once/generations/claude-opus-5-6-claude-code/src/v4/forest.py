"""A mossy forest at first light, with drops of water that hold other moments of the same place.
blender -b --factory-startup -P v4/forest.py -- --shot drop|air --res 1280x720 --spp 64 --out v3/out/a.png"""
import bpy, sys, os, math, time, argparse, numpy as np
from mathutils import Vector, Matrix, noise
FILMDIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = FILMDIR + "/v3/"; sys.path.insert(0, ROOT); import moss, bloom; sys.path.insert(0, FILMDIR + "/v4/"); import hole as H
A = argparse.ArgumentParser(); [A.add_argument("--" + k, default=v) for k, v in dict(shot="drop", res="1280x720", out="v3/out/a.png", only="", frames="").items()]; A.add_argument("--spp", type=int, default=64); A.add_argument("--fog", type=float, default=-1); A.add_argument("--exp", type=float, default=0); a = A.parse_args(sys.argv[sys.argv.index("--") + 1:])
STATE = os.environ.get("STATE", "now"); ALL = STATE in ("all", "film"); FILM = STATE == "film"; FRONTV = []; TOUCH_AT = (0., .0); T0 = time.time(); say = lambda *x: print(f"[{time.time() - T0:6.1f} s]", *x, flush=True); R = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; PH = ROOT + "ph/"
LIB = bpy.data.collections.new("lib"); S.collection.children.link(LIB); LIB.hide_render = True
BRIGHT = dict(night=.5, snow=1.15)
# the light of the film: strength of the sky, its tint, strength, colour and height of the sun, haze, brightness, how far the drops light the place, how bright their picture is
MOODS = dict(sun=dict(sky=1., tint=(1, 1, 1), sun=1., suncol=None, dir=(.42, -.80, .47), fog=1., exp=0., glow=0., see=1.),
    gold=dict(sky=3.3, tint=(.62, .94, 1.), sun=1.75, suncol=(1., .75, .45), dir=(.366, -.821, .438), fog=.19, exp=.42, glow=8., see=.84),
    blue=dict(sky=2.6, tint=(.15, .42, 1.), sun=0., suncol=None, dir=(.366, -.821, .438), fog=.80, exp=.10, glow=30., see=1.05),
    dawn=dict(sky=1.5, tint=(.36, .66, 1.), sun=1.0, suncol=(1., .72, .48), dir=(.366, -.821, .438), fog=.90, exp=.60, glow=22., see=.74))
MOOD = MOODS[os.environ.get("MOOD", "sun")];
# ---------- node helpers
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
    def v(s, op, *v): q = s.n("ShaderNodeVectorMath", operation=op); [(s.L(y, q.inputs[x]) if isinstance(y, bpy.types.NodeSocket) else setattr(q.inputs[x], "default_value", y)) for x, y in enumerate(v)]; return q.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]
    def mix(s, f, x, y, mode="MIX"):
        q = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode); 
        for p, y_ in ((q.inputs[0], f), (q.inputs[6], x), (q.inputs[7], y)): s.L(y_, p) if isinstance(y_, bpy.types.NodeSocket) else setattr(p, "default_value", y_)
        return q.outputs[2]
    def img(s, path, vec, col=True): im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = "sRGB" if col else "Non-Color"; q = s.n("ShaderNodeTexImage", i={0: vec}); q.image = im; return q.outputs[0]
RG = (1.8, .50, 1.4) if FILM or a.shot == 'pano' else (2.4, .55, 1.9)            # how wide the seasons stand: the film looks from closer to the moss
def region(g):
    """which moment rules at a place of the forest, left to right with a wandering border: 0 winter .. .35 now .. .65 autumn .. 1 blossom"""
    ps = g.n("ShaderNodeNewGeometry").outputs["Position"]; q = g.n("ShaderNodeSeparateXYZ", i={0: ps}); nz = g.n("ShaderNodeTexNoise", i={"Vector": ps, "Scale": .55, "Detail": 3.}).outputs[0]; dist = g.m("ADD", RG[0], g.m("MULTIPLY", g.m("ABSOLUTE", g.m("SUBTRACT", q.outputs[1], RG[2])), RG[1])); rv = g.m("ADD", .5, g.m("ADD", g.m("DIVIDE", g.m("MULTIPLY", q.outputs[0], -.5), dist), g.m("MULTIPLY", g.m("SUBTRACT", nz, .5), .35)))
    if not FILM: return rv
    fv = g.n("ShaderNodeValue"); fv.outputs[0].default_value = -9.; FRONTV.append(fv.outputs[0]); d = g.n("ShaderNodeVectorMath", operation="DISTANCE", i={0: ps, 1: (*TOUCH_AT, Z0)}).outputs["Value"]; ins = g.n("ShaderNodeMapRange", i={0: g.m("ADD", g.m("SUBTRACT", fv.outputs[0], d), g.m("MULTIPLY", nz, 1.2)), 1: .3, 2: 1.0}).outputs[0]; return g.m("ADD", .40, g.m("MULTIPLY", g.m("SUBTRACT", rv, .40), ins))
def region_at(x, y, z=.3): x, y = np.asarray(x, float), np.asarray(y, float); return .5 - .5 * x / (RG[0] + RG[1] * abs(y - RG[2]))
SNOWC = (.94, .90, .91, 1) if FILM else (.86, .90, .96, 1)                      # the sky under the trees is greenish: snow in the shade would look turquoise
def snow_cover(g, nz, ps):
    """how much snow lies here: closed cover deep in winter, then only on what looks up, then torn patches, then nothing"""
    n = lambda sc, d, r=.6: g.m("SUBTRACT", g.n("ShaderNodeTexNoise", i={"Vector": ps, "Scale": sc, "Detail": d, "Roughness": r}).outputs[0], .5)
    e = g.m("ADD", region(g), g.m("ADD", g.m("MULTIPLY", n(1.6, 6., .68), .26), g.m("MULTIPLY", n(9., 4.), .10))); deep = g.n("ShaderNodeMapRange", i={0: e, 1: .365, 2: .235}).outputs[0]
    lim = g.m("ADD", 1.12, g.m("MULTIPLY", deep, -2.3)); up = g.m("ADD", nz, g.m("MULTIPLY", n(38., 2.), .9)); return g.m("MULTIPLY", g.n("ShaderNodeMapRange", i={0: g.m("SUBTRACT", up, lim), 1: -.10, 2: .16}).outputs[0], g.n("ShaderNodeMapRange", i={0: deep, 1: .02, 2: .10}).outputs[0])
def season(m, g, sh, moss=False):
    """what the season lays over every surface: snow from above, frost, soot"""
    if STATE not in ("snow", "ice") and not ALL: return sh
    nz = g.n("ShaderNodeSeparateXYZ", i={0: g.n("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]; ps = g.n("ShaderNodeNewGeometry").outputs["Position"]; f = g.n("ShaderNodeMapRange", i={0: g.m("ADD", nz, g.m("MULTIPLY", g.n("ShaderNodeTexNoise", i={"Vector": ps, "Scale": 9., "Detail": 4.}).outputs[0], .5)), 1: (-1.1 if FILM else .15) if moss else .62, 2: (-.5 if FILM else .40) if moss else .80}).outputs[0]
    if FILM and moss: f = snow_cover(g, nz, ps)
    elif ALL: f = g.m("MULTIPLY", f, g.n("ShaderNodeMapRange", i={0: region(g), 1: .37, 2: .29}).outputs[0])
    return g.n("ShaderNodeMixShader", i={0: f, 1: sh, 2: g.n("ShaderNodeBsdfPrincipled", i={"Base Color": SNOWC, **({"Emission Color": (1., .72, .86, 1), "Emission Strength": .030} if FILM else {}), "Roughness": .6, "Subsurface Weight": .0}).outputs[0]}).outputs[0]
def mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); return m, g, g.n("ShaderNodeOutputMaterial")
def mesh(name, V, F, mats=(), val=None, mi=None, smooth=True, col=None):
    d = bpy.data.meshes.new(name); V = np.asarray(V, "f4"); F = np.asarray(F, "i4"); nl = np.full(len(F), F.shape[1], "i4"); L = F.ravel()
    if F.shape[1] == 4: tri = F[:, 2] == F[:, 3]; nl[tri] = 3; keep = np.ones(F.shape, bool); keep[tri, 3] = False; L = F[keep]
    d.vertices.add(len(V)); d.vertices.foreach_set("co", V.ravel()); d.loops.add(len(L)); d.loops.foreach_set("vertex_index", L.astype("i4")); d.polygons.add(len(F)); d.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(nl)[:-1]].astype("i4")); [d.materials.append(m) for m in mats]
    if mi is not None: d.polygons.foreach_set("material_index", np.asarray(mi, "i4"))
    if smooth: d.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if val is not None: d.attributes.new("val", "FLOAT", "POINT").data.foreach_set("value", np.asarray(val, "f4"))
    d.update(calc_edges=True); o = bpy.data.objects.new(name, d); (col or S.collection).objects.link(o); return o
# ---------- the ground: a blanket of moss over stones and roots
r_ = np.random.default_rng(3); BM = [(r_.uniform(-9, 9), r_.uniform(-12, 9), r_.uniform(.35, 1.3), r_.uniform(.05, .34)) for _ in range(120)]; BM = [(x, y, w, h * w) for x, y, w, h in BM] + [(0., 0., .20, .075)]
def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); z = .10 * np.sin(x * .33 + 1.) * np.cos(y * .27) + .05 * np.sin(x * .9 + y * .7) + .018 * np.sin(x * 3.1 + 2 * np.sin(y * 2.3)) + .010 * np.sin(y * 5.7 + 1.5 * np.sin(x * 4.1)) + .035 * np.clip(np.hypot(x, y) - 7, 0, None) + .055 * np.clip(np.hypot(x, y) - 13, 0, 16)
    for bx, by, w, h in BM: d = ((x - bx) ** 2 + (y - by) ** 2) / w ** 2; z = z + h * np.exp(-d * 1.6) * (d < 6)
    return z
def normal(x, y, e=.02): n = np.stack([-(height(x + e, y) - height(x - e, y)) / (2 * e), -(height(x, y + e) - height(x, y - e)) / (2 * e), np.ones_like(np.asarray(x, float))], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
Z0 = float(height(0., 0.))
def m_ground():
    m, g, o = mat("soil"); co = g.n("ShaderNodeNewGeometry").outputs["Position"]; c = g.img(PH + "tex/forest_ground_04_diffuse.jpg", g.v("MULTIPLY", co, (.7, .7, .7))); c = g.mix(1., c, (.30, .26, .16, 1), "MULTIPLY"); c = g.mix(.35, c, (.018, .026, .006, 1)); nf = g.n("ShaderNodeTexNoise", i={"Vector": co, "Scale": .8, "Detail": 8., "Roughness": .7}).outputs[0]; c = g.mix(g.n("ShaderNodeMapRange", i={0: g.m("ADD", g.v("LENGTH", co), g.m("MULTIPLY", nf, 6.)), 1: 9., 2: 17., 4: .92}).outputs[0], c, g.mix(nf, (.030, .055, .008, 1), (.115, .165, .022, 1))); b = g.n("ShaderNodeBsdfPrincipled", i={"Base Color": c, "Roughness": .9}); g.L(season(m, g, b.outputs[0], True), o.inputs[0]); return m
# ---------- moss
def m_moss(kind):
    m, g, o = mat("moss_" + kind); v = g.n("ShaderNodeAttribute", attribute_name="val").outputs["Fac"]; rn = g.n("ShaderNodeObjectInfo").outputs["Random"]; ps = g.n("ShaderNodeNewGeometry").outputs["Position"]; nz = g.n("ShaderNodeTexNoise", i={"Vector": ps, "Scale": 1.7, "Detail": 3.}).outputs[0]; rp = g.n("ShaderNodeValToRGB", i={0: v}); e = rp.color_ramp; e.elements[0].position = 0; e.elements[1].position = 1; C = dict(hair=[(0, (.055, .030, .010)), (.28, (.050, .060, .010)), (.62, (.060, .135, .016)), (1, (.190, .300, .040))], frond=[(0, (.075, .045, .012)), (.3, (.095, .105, .014)), (.65, (.165, .215, .022)), (1, (.330, .390, .055))])[kind]
    for k, (p, c) in enumerate(C): q = e.elements[k if k == 0 else -1] if k in (0, 3) else e.elements.new(p); q.color = (*c, 1)
    h = g.n("ShaderNodeHueSaturation", i={"Color": rp.outputs[0], "Hue": g.m("ADD", .482, g.m("MULTIPLY", nz, .036)), "Saturation": g.m("ADD", .82, g.m("MULTIPLY", rn, .25)), "Value": g.m("ADD", .85, g.m("ADD", g.m("MULTIPLY", rn, .35), g.m("MULTIPLY", nz, .45)))}).outputs[0]
    b = g.n("ShaderNodeBsdfPrincipled", i={"Base Color": h, "Roughness": .58, "Specular IOR Level": .22}); tr = g.n("ShaderNodeBsdfTranslucent", i={"Color": g.mix(1., h, (1.35, 1.25, .55, 1), "MULTIPLY")}); mx = g.n("ShaderNodeMixShader", i={0: .42, 1: b.outputs[0], 2: tr.outputs[0]}); g.L(season(m, g, mx.outputs[0], True), o.inputs[0]); return m
def m_water():
    m, g, o = mat("water"); b = g.n("ShaderNodeBsdfGlass", i={"IOR": 1.333, "Roughness": 0.}); lp = g.n("ShaderNodeLightPath"); t = g.n("ShaderNodeBsdfTransparent", i={0: (.93, .95, .95, 1)}); g.L(g.n("ShaderNodeMixShader", i={0: lp.outputs["Is Shadow Ray"], 1: b.outputs[0], 2: t.outputs[0]}).outputs[0], o.inputs[0]); return m
def m_stalk():
    m, g, o = mat("stalk"); v = g.n("ShaderNodeAttribute", attribute_name="val").outputs["Fac"]; c = g.mix(g.n("ShaderNodeMapRange", i={0: v, 1: 2., 2: 3.}).outputs[0], (.13, .022, .008, 1), (.20, .075, .014, 1)); b = g.n("ShaderNodeBsdfPrincipled", i={"Base Color": c, "Roughness": .35, "Subsurface Weight": .3, "Subsurface Radius": (.002, .0008, .0003), "Subsurface Scale": 1.}); g.L(b.outputs[0], o.inputs[0]); return m
WATER = m_water(); MH, MF, MS = m_moss("hair"), m_moss("frond"), m_stalk(); SOIL = m_ground()
def coll(name): c = bpy.data.collections.new(name); LIB.children.link(c); return c
TUFT = coll("tuft"); NV = (5, 5)
for k in range(sum(NV)): kind = "hair" if k < NV[0] else "frond"; V, F, C, M = moss.tuft(k + 1, kind, n=300 if kind == "hair" else 120, dew=.10 if kind == "hair" else .05); mesh(f"tuft_{k:02d}", V, F, (MH if kind == "hair" else MF, WATER), C, M, col=TUFT)
say("moss cushions")
def euler(n, spin):                                                       # turns z to the normal, after a turn round itself
    n = np.asarray(n, float); th = np.arctan2(n[:, 1], n[:, 0]); ph = np.arccos(np.clip(n[:, 2], -1, 1)); return np.stack([np.zeros_like(ph), ph, th], 1), spin - th
PULL = {}
def pull_group():
    """every point of the forest runs towards the hole like water to a drain: r -> cube root of (r^3 - S^3), and turns with it"""
    if "g" in PULL: return PULL["g"]
    t = bpy.data.node_groups.new("pull", "GeometryNodeTree"); t.interface.new_socket("Position", in_out="INPUT", socket_type="NodeSocketVector"); t.interface.new_socket("Early", in_out="INPUT", socket_type="NodeSocketFloat"); t.interface.new_socket("Wide", in_out="INPUT", socket_type="NodeSocketFloat"); t.interface.new_socket("Flat", in_out="INPUT", socket_type="NodeSocketFloat"); t.interface.new_socket("Position", in_out="OUTPUT", socket_type="NodeSocketVector"); g = G(t); gi, go = g.n("NodeGroupInput"), g.n("NodeGroupOutput"); S_ = g.n("ShaderNodeValue"); TW = g.n("ShaderNodeValue"); S_.outputs[0].default_value = TW.outputs[0].default_value = 0.; PULL.update(g=t, S=S_.outputs[0], TW=TW.outputs[0])
    d = g.v("SUBTRACT", gi.outputs[0], tuple(H.B)); r_ = g.m("MAXIMUM", g.v("LENGTH", d), .001); s_ = g.m("MULTIPLY", S_.outputs[0], g.m("ADD", 1., gi.outputs[1])); q = g.m("POWER", g.m("MAXIMUM", g.m("SUBTRACT", g.m("POWER", r_, 3.), g.m("POWER", s_, 3.)), 0.), 1 / 3.); an = g.m("MULTIPLY", TW.outputs[0], g.m("MINIMUM", g.m("POWER", g.m("DIVIDE", g.m("ADD", s_, .5), r_), 2.), 4.)); ro = g.n("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE", i={"Vector": d, "Center": (0, 0, 0), "Axis": tuple(H.AX), "Angle": an}).outputs[0]; sc = g.n("ShaderNodeVectorMath", operation="SCALE", i={0: ro}); g.L(g.m("DIVIDE", q, r_), sc.inputs["Scale"]); g.L(g.v("ADD", part(g, sc.outputs["Vector"], g.m("SUBTRACT", r_, q), gi), tuple(H.B)), go.inputs[0]); return t
def part(g, v, moved, gi):
    """what flies to the hole from behind parts round the camera, like water round a stone: nothing crosses the lens"""
    C = g.n("ShaderNodeCombineXYZ"); PULL["CAM"] = C.inputs; [setattr(q, "default_value", x) for q, x in zip(C.inputs, (0., 3.5, 0.))]; Lc = g.v("LENGTH", C.outputs[0]); u = g.v("NORMALIZE", C.outputs[0]); s = g.v("DOT_PRODUCT", v, u); al = g.n("ShaderNodeVectorMath", operation="SCALE", i={0: u}); g.L(s, al.inputs["Scale"]); p = g.v("SUBTRACT", v, al.outputs["Vector"]); fl = g.n("ShaderNodeCombineXYZ", i={0: 1., 1: 1.}); g.L(g.m("SUBTRACT", 1., gi.outputs[3]), fl.inputs[2]); p = g.v("MULTIPLY", p, fl.outputs[0]); d = g.m("MAXIMUM", g.v("LENGTH", p), .02)
    st = lambda x, lo, hi: g.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", i={0: x, 1: lo, 2: hi}).outputs[0]
    w = g.m("MULTIPLY", gi.outputs[2], g.m("MULTIPLY", st(moved, .1, 1.6), st(g.m("SUBTRACT", s, Lc), -2.2, -.6))); k = g.m("SUBTRACT", g.m("DIVIDE", g.m("SQRT", g.m("ADD", g.m("MULTIPLY", d, d), g.m("MULTIPLY", w, w))), d), 1.); ad = g.n("ShaderNodeVectorMath", operation="SCALE", i={0: p}); g.L(k, ad.inputs["Scale"]); return g.v("ADD", v, ad.outputs["Vector"])
def pulled(g, geo, early=0., wide=.45, flat=0.):
    """a set-position step for geometry nodes"""
    p = g.n("GeometryNodeGroup"); p.node_tree = pull_group(); g.L(g.n("GeometryNodeInputPosition").outputs[0], p.inputs[0]); g.L(early, p.inputs[1]) if isinstance(early, bpy.types.NodeSocket) else setattr(p.inputs[1], "default_value", early); p.inputs[2].default_value = wide; p.inputs[3].default_value = flat; q = g.n("GeometryNodeSetPosition"); g.L(geo, q.inputs[0]); g.L(p.outputs[0], q.inputs["Position"]); return q.outputs[0]
def pull_mesh(o):
    t = bpy.data.node_groups.get("pull_mesh")
    if not t: t = bpy.data.node_groups.new("pull_mesh", "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g = G(t); gi, go = g.n("NodeGroupInput"), g.n("NodeGroupOutput"); g.L(pulled(g, gi.outputs[0]), go.inputs[0])
    md = o.modifiers.new("pull", "NODES"); md.node_group = t
LOOSE = dict(moss_floor=.55, ferns=.60, sorrel=.70, sticks=.75, moss_trunks=.40, branches=.35, undergrowth=.45)
WIDE = dict(undergrowth=(1.7, 1.), branches=(1.7, 1.), ferns=(.8, .3))                # how far round the camera, and whether only sideways
def scatter(name, P, N, spin, scale, idx, col, front=False):
    """instances of the objects of one collection on points"""
    d = bpy.data.meshes.new(name); d.vertices.add(len(P)); d.vertices.foreach_set("co", np.asarray(P, "f4").ravel()); E, sp = euler(N, spin)
    for k, ty, v in (("rot", "FLOAT_VECTOR", E), ("spin", "FLOAT", sp), ("size", "FLOAT", scale), ("idx", "INT", idx)): d.attributes.new(k, ty, "POINT").data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", np.asarray(v, "i4" if ty == "INT" else "f4").ravel())
    o = bpy.data.objects.new(name, d); S.collection.objects.link(o); t = bpy.data.node_groups.new(name, "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g = G(t); gi, go = g.n("NodeGroupInput"), g.n("NodeGroupOutput"); at = lambda k, ty: g.n("GeometryNodeInputNamedAttribute", data_type=ty, i={"Name": k}).outputs[0]
    ci = g.n("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = col; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True; pt = g.n("GeometryNodeMeshToPoints", i={0: gi.outputs[0]}); rv_ = g.n("FunctionNodeRandomValue", data_type="FLOAT", i={"Seed": len(name)}); ip = g.n("GeometryNodeInstanceOnPoints", i={"Points": pulled(g, pt.outputs[0], g.m("MULTIPLY", g.m("SUBTRACT", next(o_ for o_ in rv_.outputs if o_.enabled), .5), 2 * LOOSE.get(name, .12)), *WIDE.get(name, (.45, 0.))) if FILM else pt.outputs[0], "Instance": ci.outputs[0], "Pick Instance": True, "Instance Index": at("idx", "INT")}); sz = at("size", "FLOAT")
    if front and FILM: fv = g.n("ShaderNodeValue"); fv.outputs[0].default_value = -9.; FRONTV.append(fv.outputs[0]); d = g.n("ShaderNodeVectorMath", operation="DISTANCE", i={0: g.n("GeometryNodeInputPosition").outputs[0], 1: (*TOUCH_AT, Z0)}).outputs["Value"]; sz = g.m("MULTIPLY", sz, g.n("ShaderNodeMapRange", i={0: g.m("SUBTRACT", fv.outputs[0], d), 1: 0., 2: .6}).outputs[0])
    if FILM and name in WIDE:                                            # big things get small on the way in: with its root in the hole a branch would still reach back to the camera
        dB = g.n("ShaderNodeVectorMath", operation="DISTANCE", i={0: g.n("GeometryNodeInputPosition").outputs[0], 1: tuple(H.B)}).outputs["Value"]; sz = g.m("MULTIPLY", sz, g.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", i={0: dB, 1: .5, 2: 3.3, 3: .02, 4: 1.}).outputs[0])
    g.L(sz, ip.inputs["Scale"]); e2r = g.n("FunctionNodeEulerToRotation", i={0: at("rot", "FLOAT_VECTOR")}); g.L(e2r.outputs[0], ip.inputs["Rotation"]); ri = g.n("GeometryNodeRotateInstances", i={0: ip.outputs[0]}); cx = g.n("ShaderNodeCombineXYZ", i={2: at("spin", "FLOAT")}); e3 = g.n("FunctionNodeEulerToRotation", i={0: cx.outputs[0]}); g.L(e3.outputs[0], ri.inputs["Rotation"]); g.L(ri.outputs[0], go.inputs[0]); md = o.modifiers.new("i", "NODES"); md.node_group = t; return o
# ---------- where things stand
TREES = [(-1.9, -4.6, .46), (1.22, -5.7, .55), (-4.6, -7.4, .62), (4.6, -4.2, .42), (.25, -9.5, .60), (2.75, -9.9, .5), (-2.6, -12.5, .55), (-7.6, -5.2, .5), (7.4, -8.6, .6), (-6.4, -13., .6), (4.9, -14.6, .55), (1.3, -15.8, .5), (-9.5, -10.5, .6), (10.5, -4.5, .5), (-4.3, 2.8, .5), (5.2, 3.6, .55), (-.9, -19.5, .55), (3.9, -20.5, .6), (-4.8, -19., .5), (9.6, -15., .6), (-9.8, -17., .5), (-13., -7., .6), (13.5, -10., .55)]
LANE = lambda x, y: abs((x - .45) * .913 + (y + .5) * .407)          # an alley without trunks leads from the middle of the picture to the sun
_q = np.random.default_rng(77)                                             # many more trees far behind, they close the view
while len(TREES) < 84:
    _a, _r = _q.uniform(0, 6.283), _q.uniform(13., 33.); _x, _y = _r * math.cos(_a), _r * math.sin(_a) - 2.
    if min(math.hypot(_x - q[0], _y - q[1]) for q in TREES) > 2.1 and (_y > 1 or LANE(_x, _y) > 1.75): TREES.append((_x, _y, _q.uniform(.24, .58)))
SUN = MOOD["dir"]
if a.shot == "pano": SUN = dict(snow=(.80, -.50, .40), autumn=(.30, -.85, .50), night=(-.5, -.7, .6), blossom=(-.62, -.62, .58), dusk=(.46, -.84, .24)).get(STATE, SUN)
def windows(most=15):
    """places on the moss that the sun reaches: lines to the sun that miss every trunk. Branches and young firs in their way are left out, the roof has a hole there"""
    q = np.random.default_rng(41); d = np.array(Vector(SUN).normalized()); T = np.array(TREES); h2 = d[0] ** 2 + d[1] ** 2; out = [(np.array([x, y, float(height(x, y))]), w) for x, y, w in ((.32, -.30, .34), (-.20, .25, .17), (1.15, -1.75, .27), (1.85, -2.5, .20), (2.05, -4.0, .36), (3.3, -6.6, .5))] if a.shot != 'pano' else []
    n = 5000; r_ = np.r_[np.sort(q.uniform(0, 1.6, 700)), 13. * q.random(n - 700) ** .75]; t_ = q.uniform(0, 6.283, n); X, Y = r_ * np.cos(t_), r_ * np.sin(t_) - .4; W_ = np.where(np.arange(n) < 700, .80, q.uniform(.30, .95, n))
    for x, y, w in zip(X, Y, W_):
        if y > 2.6 or any(math.hypot(x - p[0], y - p[1]) < w + u + .45 for p, u in out): continue
        z = float(height(x, y)); s_ = ((T[:, 0] - x) * d[0] + (T[:, 1] - y) * d[1]) / h2; gap = np.hypot(x + s_ * d[0] - T[:, 0], y + s_ * d[1] - T[:, 1]); up_ = z + s_ * d[2]
        if np.any((gap < T[:, 2] * 1.25 + w * .85) & (s_ > -.8) & (up_ < 30)): continue
        out.append((np.array([x, y, z]), w))
        if len(out) >= most: break
    return out
WIN = windows(); say("sun windows", [(round(float(p[0]), 1), round(float(p[1]), 1), round(float(w), 2)) for p, w in WIN])
def in_window(P, more=.12):
    """which points stand in the way of the sun to one of the places"""
    d = np.array(Vector(SUN).normalized()); P = np.asarray(P, float); b = np.zeros(len(P), bool)
    for p, w in WIN: v = P - p; s_ = v @ d; b |= (np.linalg.norm(v - s_[:, None] * d, axis=1) < w + more) & (s_ > .3)
    return b
def scat_ground():
    P = []; 
    for r0, r1, st, sc in ((0, .42, .030, .62), (.42, 3.2, .050, 1.), (3.2, 9., .085, 1.65), (9., 24., .20, 3.4)):
        n = int(2 * r1 / st) + 1; X, Y = np.meshgrid(np.arange(n) * st - r1, np.arange(n) * st - r1); X = X + (np.arange(n) % 2)[:, None] * st / 2; X = (X + R.uniform(-.35, .35, X.shape) * st).ravel(); Y = (Y + R.uniform(-.35, .35, Y.shape) * st).ravel(); q = np.hypot(X, Y + (0 if r1 < 4 else 0)); k = (q >= r0) & (q < r1) & (Y < 5); P.append(np.stack([X[k], Y[k], np.full(k.sum(), sc)], 1))
    P = np.concatenate(P); dt = np.min([np.hypot(P[:, 0] - x, P[:, 1] - y) - r * 1.02 for x, y, r in TREES], 0); P = P[dt > 0]; f = np.array([noise.noise(Vector((x * 1.3, y * 1.3, 4.))) + .35 * noise.noise(Vector((x * 5, y * 5, 9.))) for x, y, _ in P]); near = np.hypot(P[:, 0], P[:, 1]) < .16; hair = (f > .03) | near; bare = (f < -.60) & ~near; idx = np.where(hair, R.integers(0, NV[0], len(P)), NV[0] + R.integers(0, NV[1], len(P))); P, idx, f = P[~bare], idx[~bare], f[~bare]; z = height(P[:, 0], P[:, 1]); N = normal(P[:, 0], P[:, 1]); N = N + R.normal(0, .06, N.shape); N /= np.linalg.norm(N, axis=1, keepdims=True); scatter("moss_floor", np.c_[P[:, :2], z - .004], N, R.uniform(0, 6.28, len(P)), P[:, 2] * R.uniform(.8, 1.25, len(P)) * (1 + .25 * np.clip(f, 0, 1)), idx, TUFT); say("moss on the ground", len(P))
def ground():
    for n_, R1, st in (("near", 6., .03), ("far", 60., .35)):
        n = int(2 * R1 / st) + 1; x = np.linspace(-R1, R1, n); X, Y = np.meshgrid(x, x); Z = height(X, Y) - (.0 if n_ == "near" else .03); i = np.arange(n - 1)[:, None] * n + np.arange(n - 1); F = np.stack([i, i + 1, i + n + 1, i + n], -1).reshape(-1, 4); mesh("soil_" + n_, np.stack([X, Y, Z], -1).reshape(-1, 3), F, (SOIL,))
# ---------- trunks
def m_bark():
    m, g, o = mat("bark"); uv = g.n("ShaderNodeUVMap").outputs[0]; c = g.img(PH + "tex/pine_bark_diffuse.jpg", uv); dp = g.img(PH + "tex/pine_bark_displacement.jpg" if os.path.exists(PH + "tex/pine_bark_displacement.jpg") else PH + "tex/pine_bark_displacement.png", uv, False); ps = g.n("ShaderNodeNewGeometry"); nz = g.n("ShaderNodeTexNoise", i={"Vector": ps.outputs["Position"], "Scale": 3.5, "Detail": 6.}).outputs[0]; z = g.n("ShaderNodeSeparateXYZ", i={0: ps.outputs["Position"]}).outputs[2]; f = g.n("ShaderNodeMapRange", i={0: g.m("ADD", g.m("MULTIPLY", z, -.16), g.m("ADD", g.m("MULTIPLY", nz, 1.5), g.m("MULTIPLY", dp, -.35))), 1: .28, 2: .62}).outputs[0]; c = g.mix(.35, c, (.10, .075, .05, 1)); c = g.mix(g.m("MULTIPLY", f, .85), c, (.075, .105, .016, 1)); bp = g.n("ShaderNodeBump", i={"Height": g.m("ADD", dp, g.m("MULTIPLY", g.n("ShaderNodeTexNoise", i={"Vector": ps.outputs["Position"], "Scale": 160., "Detail": 3.}).outputs[0], g.m("MULTIPLY", f, .5))), "Distance": .012, "Strength": .8}); b = g.n("ShaderNodeBsdfPrincipled", i={"Base Color": c, "Roughness": .85, "Normal": bp.outputs[0]}); g.L(season(m, g, b.outputs[0]), o.inputs[0]); return m
BARK = m_bark(); _d = bpy.data.images.load([PH + "tex/" + f for f in os.listdir(PH + "tex") if f.startswith("pine_bark_displacement")][0]); _w, _h = _d.size; DISP = np.empty(_w * _h * 4, "f4"); _d.pixels.foreach_get(DISP); DISP = DISP.reshape(_h, _w, 4)[::4, ::4, 0].copy()
def trunk(k, x, y, r, tufts):
    r = r * dict(young=.16, blossom=.55).get(STATE, 1.)
    q = np.random.default_rng(k + 50); near = math.hypot(x, y) < 11; nu, nv = (420, 900) if near else (120, 160); H = 31. if STATE != "young" else 9.; u = np.linspace(0, 1, nu + 1); v = np.linspace(0, 1, nv) ** (2.15 if near else 1.7); U, W = np.meshgrid(u, v); th = U * 2 * np.pi; z = W * H - .35; lob = sum(q.uniform(.2, 1.) * np.cos(n * th + q.uniform(0, 6.28)) for n in (3, 4, 5, 7)) / 2.2; fl = np.exp(-np.clip(z, -.3, None) / .33); rad = r * np.clip(1 - z / (H + .6), .01, None) ** .8 * (1 + .05 * np.sin(2 * th + z * .4 + k) + fl * (.55 + .55 * lob)); reps = max(2, round(2 * np.pi * r / 1.0)); vs = z / 1.0; di = DISP[(np.mod(vs, 1) * (DISP.shape[0] - 1)).astype(int), (np.mod(U * reps, 1) * (DISP.shape[1] - 1)).astype(int)]; rad = rad + (di - .5) * .055 * (1 - .5 * fl); lx, ly = q.uniform(-.03, .03, 2); z0 = float(height(x, y)); P = np.stack([x + rad * np.cos(th) + lx * z + .05 * np.sin(z * .5 + k), y + rad * np.sin(th) + ly * z, z0 + z], -1); i = np.arange(nv - 1)[:, None] * (nu + 1) + np.arange(nu); F = np.stack([i, i + 1, i + nu + 2, i + nu + 1], -1).reshape(-1, 4); o = mesh(f"trunk_{k}", P.reshape(-1, 3), F, (BARK,)); uv = o.data.uv_layers.new(name="UVMap"); q_ = np.stack([U * reps, vs], -1).reshape(-1, 2)[F.ravel()]; uv.data.foreach_set("uv", q_.astype("f4").ravel())
    if near:                                                              # living moss climbs up the foot and the shaded side
        n = 5200; a_ = q.uniform(0, nu, n).astype(int); b_ = np.minimum((q.beta(1., 3.2, n) * nv * .62).astype(int), nv - 2); p = P[b_, a_]; t1 = P[b_, (a_ + 1) % nu] - p; t2 = P[b_ + 1, a_] - p; N = np.cross(t1, t2); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; keep = q.random(n) < np.clip(1.25 - (p[:, 2] - z0) / 1.6 + .55 * np.sin(a_ / nu * 6.283 + k) + .4 * lob[b_, a_], .04, 1); p, N = p[keep], N[keep]; N = N + [0, 0, .35]; N /= np.linalg.norm(N, axis=1, keepdims=True); tufts.append((p - N * .012, N, q.uniform(.55, 1.15, len(p)), np.where(q.random(len(p)) < .25, q.integers(0, NV[0], len(p)), NV[0] + q.integers(0, NV[1], len(p)))))
# ---------- free models from Poly Haven
def bring(asset, names, col):
    f = f"{PH}{asset}/{asset}.blend"
    with bpy.data.libraries.load(f, link=False) as (s_, d_): d_.objects = [n for n in s_.objects if n in names]
    out = []
    for o in d_.objects: o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.parent = None; col.objects.link(o); out.append(o)
    for o in out:
        for m in o.data.materials:
            for n in (m.node_tree.nodes if m and m.node_tree else []):
                if n.type == "TEX_IMAGE" and n.image: n.image.filepath = f"{PH}{asset}/textures/" + os.path.basename(n.image.filepath.replace("\\", "/"))
    return out
def leafy(o, k=.45, tint=(1.25, 1.2, .55, 1)):                            # leaves let the light through
    for m in o.data.materials:
        if m.get("leafy"): continue
        m["leafy"] = 1; g = G(m.node_tree); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); ou = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); c = b.inputs["Base Color"].links[0].from_socket; al = b.inputs["Alpha"].links[0].from_socket if b.inputs["Alpha"].links else None; tr = g.n("ShaderNodeBsdfTranslucent", i={0: g.mix(1., c, tint, "MULTIPLY")}); mx = g.n("ShaderNodeMixShader", i={0: k, 1: b.outputs[0], 2: tr.outputs[0]}).outputs[0]
        if al: g.L(b.inputs["Alpha"].links[0].from_socket, b.inputs["Alpha"]); mx = g.n("ShaderNodeMixShader", i={0: al, 1: g.n("ShaderNodeBsdfTransparent").outputs[0], 2: mx}).outputs[0]
        g.L(mx, ou.inputs[0])
FERN = ([-1.05, 1.25, -1.7, 1.9, -.75, .95], [.35, .15, -1.3, -1.2, -2.6, -3.4])
def mossy(o, n, sc, seed=0):                                              # a living coat on a stump or a log
    q = np.random.default_rng(seed); d = o.data; M = np.array(o.matrix_basis); k = len(d.polygons); c = np.empty(k * 3, "f4"); d.polygons.foreach_get("center", c); nn = np.empty(k * 3, "f4"); d.polygons.foreach_get("normal", nn); ar = np.empty(k, "f4"); d.polygons.foreach_get("area", ar); c = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; nn = nn.reshape(-1, 3) @ M[:3, :3].T; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; w = ar * np.clip(nn[:, 2] - .05, 0, 1); i = q.choice(k, n, p=w / w.sum()); N = nn[i] + [0, 0, .5]; N /= np.linalg.norm(N, axis=1, keepdims=True); f = np.array([noise.noise(Vector(v * 3.)) for v in c[i]]); g_ = f > -.12; i, N = i[g_], N[g_]; scatter("coat_" + o.name, c[i] - N * .014, N, q.uniform(0, 6.28, len(i)), q.uniform(.6, 1.15, len(i)) * sc, NV[0] + q.integers(0, NV[1], len(i)), TUFT)
def plants():
    c = coll("fern"); L = bring("fern_02", ["fern_02_a", "fern_02_b", "fern_02_c", "fern_02_d"], c); [tinted(o, TINT) for o in L]; [leafy(o) for o in L]; n = 1500; x, y = R.uniform(-15, 15, n), R.uniform(-22, 3, n); f = np.array([noise.noise(Vector((u * .35, v * .35, 2.))) for u, v in zip(x, y)]); d = np.hypot(x, y); k = (f > -.02) & (d > .95) & ~((np.abs(x) < .55) & (y < 0) & (y > -3.5)); k &= np.min([np.hypot(x - a_, y - b_) - q * 1.2 for a_, b_, q in TREES], 0) > 0; x, y = np.r_[x[k], FERN[0]], np.r_[y[k], FERN[1]]; scatter("ferns", np.c_[x, y, height(x, y) - .01], normal(x, y, .2), R.uniform(0, 6.28, len(x)), R.uniform(.45, 1.05, len(x)), R.integers(0, 4, len(x)), c)
    c = coll("sorrel"); f_ = f"{PH}shrub_sorrel_01/shrub_sorrel_01.blend"
    with bpy.data.libraries.load(f_) as (s_, _): nm = [q for q in s_.objects]
    nm = [q for q in nm if "LOD0" in q or "LOD" not in q]; L = [o for o in bring("shrub_sorrel_01", nm, c) if o.type == "MESH"]
    for o in list(c.objects):
        if o.type != "MESH" or not any(m.modifiers is not None for m in [o]) or len(o.modifiers): c.objects.unlink(o)
    L = list(c.objects); [leafy(o) for o in L]; n = 900; x, y = R.uniform(-5, 5, n), R.uniform(-8, 2, n); f = np.array([noise.noise(Vector((u * .8, v * .8, 7.))) for u, v in zip(x, y)]); k = (f > .16) & (np.hypot(x, y) > .33); x, y = x[k], y[k]; L and scatter("sorrel", np.c_[x, y, height(x, y) + .005], normal(x, y, .1), R.uniform(0, 6.28, len(x)), R.uniform(.6, 1.1, len(x)), R.integers(0, len(L), len(x)), c)
    say("ferns", len(L), "sorrel", [o.name for o in L], [tuple(round(q, 2) for q in o.dimensions) for o in L])
    for asset, nm, p, rz, s in (("tree_stump_01", "tree_stump_01", (1.15, -2.7), .6, 1.), ("dead_tree_trunk_02", "dead_tree_trunk_02_LOD1", (-2.6, -3.0), .5, .9)):
        q = [o for o in bring(asset, [nm], S.collection)]
        for o in q: o.location = (*p, float(height(*p)) + (.0 if "stump" in asset else .06)); o.rotation_euler = (0, 0, rz); o.scale = (s,) * 3; mossy(o, 1500 if "stump" in asset else 5200, .9)
        q or print("missing", asset, flush=True)
    c = coll("sticks"); bring("dry_branches_medium_01", [f"dry_branches_medium_01_{q}" for q in "abc"], c); bring("bark_debris_01", [f"bark_debris_01_{q}_LOD2" for q in "abcd"], c); n = 70; x, y = R.uniform(-7, 7, n), R.uniform(-11, 1.5, n); k = np.hypot(x, y) > .8; x, y = x[k], y[k]; scatter("sticks", np.c_[x, y, height(x, y) + .03], normal(x, y, .3), R.uniform(0, 6.28, len(x)), R.uniform(.5, 1., len(x)), R.integers(0, 7, len(x)), c)
def tinted(o, tint):                                                      # needles and leaves in the colour of the season, snow on top
    for m in o.data.materials:
        if m.get("tinted"): continue
        m["tinted"] = 1; g = G(m.node_tree); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); p = b.inputs["Base Color"]; c = p.links[0].from_socket if p.links else None
        if c and ALL: rn = g.n("ShaderNodeObjectInfo").outputs["Random"]; rg = region(g); au = g.mix(rn, (.55, .16, .015, 1), (.62, .34, .03, 1)); bl = g.mix(rn, (.85, .52, .60, 1), (.92, .74, .78, 1)); c = g.mix(g.n("ShaderNodeMapRange", i={0: rg, 1: .50, 2: .60, 4: .85}).outputs[0], c, au); nz = g.n("ShaderNodeSeparateXYZ", i={0: g.n("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]; c = g.mix(g.m("MULTIPLY", g.n("ShaderNodeMapRange", i={0: nz, 1: -.1, 2: .5}).outputs[0], g.n("ShaderNodeMapRange", i={0: rg, 1: .37, 2: .29}).outputs[0]), c, SNOWC)
        if c and tint: rn = g.n("ShaderNodeObjectInfo").outputs["Random"]; c = g.mix(.82, c, g.mix(rn, (*tint[0], 1), (*tint[1], 1)))
        if c and STATE in ("snow", "ice"): nz = g.n("ShaderNodeSeparateXYZ", i={0: g.n("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]; c = g.mix(g.n("ShaderNodeMapRange", i={0: nz, 1: -.1, 2: .5}).outputs[0], c, (.85, .89, .95, 1))
        c and g.L(c, p)
TINT = dict(autumn=((.55, .16, .015), (.62, .34, .03)), blossom=((.13, .30, .045), (.22, .40, .06)), young=((.16, .34, .05), (.24, .42, .06)), dusk=None).get(STATE)
def m_bloom():
    """flowers and bark of a cherry; in the forest of all seasons only where spring rules"""
    m, g, o = mat("blossom"); v = g.n("ShaderNodeAttribute", attribute_name="val").outputs["Fac"]; rn = g.n("ShaderNodeObjectInfo").outputs["Random"]; c = g.mix(g.n("ShaderNodeMapRange", i={0: g.m("ADD", v, g.m("MULTIPLY", rn, .3)), 1: 1., 2: 2.2}).outputs[0], (.93, .50, .60, 1), (.97, .84, .88, 1)); fl = g.n("ShaderNodeMixShader", i={0: .5, 1: g.n("ShaderNodeBsdfPrincipled", i={"Base Color": c, "Roughness": .55, "Specular IOR Level": .25}).outputs[0], 2: g.n("ShaderNodeBsdfTranslucent", i={0: c}).outputs[0]}).outputs[0]; ba = g.n("ShaderNodeBsdfPrincipled", i={"Base Color": (.045, .028, .022, 1), "Roughness": .8}).outputs[0]; sh = g.n("ShaderNodeMixShader", i={0: g.m("GREATER_THAN", v, .5), 1: ba, 2: fl}).outputs[0]
    if ALL: sh = g.n("ShaderNodeMixShader", i={0: g.m("GREATER_THAN", region(g), .745), 1: g.n("ShaderNodeBsdfTransparent").outputs[0], 2: sh}).outputs[0]
    g.L(sh, o.inputs[0]); return m
def not_in_spring(o):
    """firs step back where the blossoming trees stand"""
    for m in o.data.materials:
        if m.get("spring"): continue
        m["spring"] = 1; g = G(m.node_tree); ou = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); g.L(g.n("ShaderNodeMixShader", i={0: g.m("GREATER_THAN", region(g), .745), 1: ou.inputs[0].links[0].from_socket, 2: g.n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], ou.inputs[0])
def both(P, ix, q):
    """which branch stands where: fir, blossom, or (near the border of spring, which moves in the film) both. Returns rows and kinds"""
    if STATE == "blossom": return np.arange(len(P)), q.integers(3, 6, len(P))
    if not ALL: return np.arange(len(P)), ix
    k = np.nonzero(region_at(P[:, 0], P[:, 1]) > .52)[0]; return np.r_[np.arange(len(P)), k], np.r_[ix, q.integers(3, 6, len(k))]
def crowns():
    """branches high up: they close the roof, throw the shafts of light and stand in every drop"""
    c = coll("branch"); L = bring("fir_sapling", ["fir_sapling_a", "fir_sapling_b", "fir_sapling_c"], c); [tinted(o, TINT if STATE != 'blossom' else None) for o in L]; [leafy(o, .35) for o in L]; ALL and [not_in_spring(o) for o in L]; global FIRH; FIRH = float(np.mean([o.dimensions.z for o in L]))
    if ALL or STATE == 'blossom':
        mb = m_bloom()
        for k in range(3): V, F, C, M = bloom.twig(k); mesh(f'z_blossom_{k}', V, F, (mb,), C, col=c, smooth=False)
    q = np.random.default_rng(11); P, N, s_ = [], [], []
    for x, y, r in TREES:
        for j in range(58 if STATE != "young" else 30): z = 5.2 + 24.5 * q.random() ** 1.15 if STATE != "young" else q.uniform(1., 8.4); th = q.uniform(0, 6.283); P.append((x + r * .7 * math.cos(th), y + r * .7 * math.sin(th), float(height(x, y)) + z)); N.append((math.cos(th), math.sin(th), q.uniform(-.25, .25))); s_.append((4.4 - .115 * z if STATE != "young" else 1.7 - .16 * z) * q.uniform(.7, 1.25))
    N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True); P, s_ = np.array(P), np.array(s_); ix = q.integers(0, 3, len(P)); sp = q.uniform(0, 6.28, len(P)); cut = np.zeros(len(P), bool)
    for e_ in (.15, .4, .65, .9): cut |= in_window(P + N * (s_ * e_)[:, None], .30)
    k = ~cut; say("branches", len(P), "left out for the sun", int(cut.sum())); P, N, sp, s_, ix = P[k], N[k], sp[k], s_[k], ix[k]; k, ix = both(P, ix, q); scatter("branches", P[k], N[k], sp[k], s_[k], ix, c)
def undergrowth():
    """young firs between the trunks and thick behind them: light shines through their needles, no empty gap is left"""
    q = np.random.default_rng(23); P = []
    while len(P) < (420 if STATE != "young" else 150):
        far = len(P) > 90; r_, t_ = (q.uniform(13., 34.) if far else q.uniform(5.5, 14.)), q.uniform(0, 6.283); x, y = r_ * math.cos(t_), r_ * math.sin(t_) - 1.
        if min(math.hypot(x - a_, y - b_) - w for a_, b_, w in TREES) < .35 or (abs(x) < 1.0 and -7.5 < y < 3) or min([math.hypot(x - u[0], y - u[1]) for u in P[-60:]] + [9.]) < .7: continue
        P.append((x, y, q.uniform(1.6, 4.4) if far else q.uniform(.7, 2.4)))
    while STATE != "young" and len(P) < 640:                             # a taller wall of firs behind everything, no bare horizon
        r_, t_ = q.uniform(24., 36.), q.uniform(0, 6.283); x, y = r_ * math.cos(t_), r_ * math.sin(t_) - 1.
        if min(math.hypot(x - a_, y - b_) - w for a_, b_, w in TREES) > .3: P.append((x, y, q.uniform(4.5, 8.5)))
    P = np.array(P); cut = np.zeros(len(P), bool)
    for e_ in (.2, .5, .85): cut |= in_window(np.c_[P[:, :2], height(P[:, 0], P[:, 1]) + P[:, 2] * e_], .25)
    P = P[~cut]; n = len(P); N = np.c_[q.normal(0, .05, (n, 2)), np.ones(n)]; N /= np.linalg.norm(N, axis=1, keepdims=True); sp = q.uniform(0, 6.28, n); k, ix = both(P, q.integers(0, 3, n), q); scatter("undergrowth", np.c_[P[:, :2], height(P[:, 0], P[:, 1]) - .05][k], N[k], sp[k], P[k, 2] / FIRH, ix, bpy.data.collections["branch"]); say("young firs", n, "native height", round(FIRH, 2))
AIR = []; FLOOR = []
def after_front(g, sh):
    """film: things of another season are only there where the ring from the touched place has passed"""
    if not FILM: return sh
    fv = g.n("ShaderNodeValue"); fv.outputs[0].default_value = -9.; FRONTV.append(fv.outputs[0]); ps = g.n("ShaderNodeNewGeometry").outputs["Position"]; d = g.n("ShaderNodeVectorMath", operation="DISTANCE", i={0: ps, 1: (*TOUCH_AT, Z0)}).outputs["Value"]; f = g.n("ShaderNodeMapRange", i={0: g.m("SUBTRACT", fv.outputs[0], d), 1: .2, 2: .9}).outputs[0]; return g.n("ShaderNodeMixShader", i={0: f, 1: g.n("ShaderNodeBsdfTransparent").outputs[0], 2: sh}).outputs[0]
def weather(st, lo=-9., hi=9.):
    """what falls: snow, leaves, petals"""
    c = coll("fall"); q = np.random.default_rng(5)
    if st == "snow": m, g, o = mat("flake"); g.L(after_front(g, g.n("ShaderNodeBsdfDiffuse", i={0: (.92, .94, .97, 1)}).outputs[0]), o.inputs[0]); V, F = moss.ball(1., 10, 6); mesh("flake", V, F, (m,), col=c); n, s0, floor_ = 60000, .0046, 0
    else:
        col = (((.42, .055, .008), (.72, .36, .022)) if st == "autumn" else ((.88, .58, .66), (.96, .86, .89))); m, g, o = mat("leaf"); uv = g.n("ShaderNodeSeparateXYZ", i={0: g.n("ShaderNodeUVMap").outputs[0]}); u_, k_ = uv.outputs[0], g.m("ABSOLUTE", uv.outputs[1]); rn = g.n("ShaderNodeObjectInfo").outputs["Random"]; sp_ = g.n("ShaderNodeTexNoise", i={"Vector": g.v("ADD", g.n("ShaderNodeTexCoord").outputs["Object"], g.n("ShaderNodeCombineXYZ", i={0: g.m("MULTIPLY", rn, 90.)}).outputs[0]), "Scale": 2.6, "Detail": 7., "Roughness": .72}).outputs[0]
        cc = g.mix(rn, (*col[0], 1), (*col[1], 1))
        if st == "autumn":
            ve = g.m("ABSOLUTE", g.m("SUBTRACT", g.m("FRACT", g.m("SUBTRACT", g.m("MULTIPLY", u_, 7.5), g.m("MULTIPLY", k_, 1.35))), .5)); side = g.n("ShaderNodeMapRange", i={0: ve, 1: .40, 2: .49}).outputs[0]; mid = g.n("ShaderNodeMapRange", i={0: k_, 1: .075, 2: .03}).outputs[0]; vein = g.m("MAXIMUM", mid, g.m("MULTIPLY", side, .7)); cc = g.mix(g.n("ShaderNodeMapRange", i={0: g.m("ADD", sp_, g.m("MULTIPLY", k_, .16)), 1: .52, 2: .74, 4: .85}).outputs[0], cc, (.11, .035, .010, 1)); cc = g.mix(g.n("ShaderNodeMapRange", i={0: sp_, 1: .46, 2: .30, 4: .55}).outputs[0], cc, (.70, .44, .05, 1)); cc = g.mix(g.m("MULTIPLY", vein, .55), cc, (.62, .34, .085, 1)); bu = g.n("ShaderNodeBump", i={"Height": g.m("SUBTRACT", g.m("MULTIPLY", sp_, .5), vein), "Distance": .0016, "Strength": .8}).outputs[0]
        else: cc = g.mix(g.n("ShaderNodeMapRange", i={0: u_, 1: .30, 2: .0, 4: .6}).outputs[0], cc, (.80, .30, .42, 1)); bu = g.n("ShaderNodeBump", i={"Height": sp_, "Distance": .0004, "Strength": .4}).outputs[0]
        g.L(after_front(g, g.n("ShaderNodeMixShader", i={0: .46, 1: g.n("ShaderNodeBsdfPrincipled", i={"Base Color": cc, "Roughness": .46, "Specular IOR Level": .35, "Normal": bu}).outputs[0], 2: g.n("ShaderNodeBsdfTranslucent", i={0: g.mix(1., cc, (1.35, 1.2, .8, 1), "MULTIPLY"), "Normal": bu}).outputs[0]}).outputs[0]), o.inputs[0])
        for k in range(6): V, F, T = bloom.leaf(k + 3, "leaf" if st == "autumn" else "petal"); o_ = mesh(f"leaf_{k}", V, F, (m,), col=c); o_.data.uv_layers.new(name="UVMap").data.foreach_set("uv", T[F.ravel()].astype("f4").ravel())
        n, s0, floor_ = 900, .021 if st == "autumn" else .0095, 26000
    if FILM: n = int(n * (.8 if st == "snow" else 2.4))
    x, y = q.uniform(-6, 6, n), q.uniform(-9, 4 if not FILM else 1.2, n); z = height(x, y) + q.uniform(.05, 5. if not FILM else 10.5, n); N = q.normal(0, 1, (n, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); P = np.c_[x, y, z]; s_ = s0 * np.exp(q.normal(0, .3, n)); up_ = np.ones(n, bool)
    if floor_: x, y = q.normal(0, 4.5, floor_), q.normal(-2, 5.5, floor_); N2 = normal(x, y) + q.normal(0, .35, (floor_, 3)); N2 /= np.linalg.norm(N2, axis=1, keepdims=True); P = np.r_[P, np.c_[x, y, height(x, y) + .035 + q.uniform(0, .02, floor_)]]; N = np.r_[N, N2]; s_ = np.r_[s_, s0 * np.exp(q.normal(0, .3, floor_))]; up_ = np.r_[up_, np.zeros(floor_, bool)]
    ok_ = np.linalg.norm(P - [0., -.9, Z0 + .75], axis=1) > .8; ok_ &= (np.hypot(P[:, 0], P[:, 1]) > .10) | (P[:, 2] > Z0 + (1.2 if FILM else 0.)); P, N, s_ = P[ok_], N[ok_], s_[ok_]
    nk_ = len(c.objects); k = (region_at(P[:, 0], P[:, 1]) + q.normal(0, .06, len(P)) > lo) & (region_at(P[:, 0], P[:, 1]) < hi); P, N, s_, up_ = P[k], N[k], s_[k], up_[ok_][k]
    if FILM:                                                              # what is in the air comes down in five loose groups, what lies on the moss stays
        gr = q.integers(0, 5, len(P))
        for j in range(5): i = up_ & (gr == j); AIR.append((scatter(f"air_{st}_{j}", P[i], N[i], q.uniform(0, 6.28, i.sum()), s_[i], q.integers(0, nk_, i.sum()), c), st, j))
        i = ~up_; i.any() and FLOOR.append(scatter(f"lying_{st}", P[i], N[i], q.uniform(0, 6.28, i.sum()), s_[i], q.integers(0, nk_, i.sum()), c)); return
    scatter("falling", P, N, q.uniform(0, 6.28, len(P)), s_, q.integers(0, nk_, len(P)), c, True)
# ---------- drops that hold another moment
OWN = ["snow", "autumn", "night", "blossom", "young", "dusk"]; HAVE = a.shot != "pano" and all(os.path.exists(ROOT + f"pano/{q}.exr") for q in OWN); MOM = OWN + (["all"] if os.path.exists(ROOT + "pano/all.exr") else []) if HAVE else ["snowy_forest_path_01", "autumn_forest_04", "rogland_clear_night", "crystal_falls", "sunset_forest", "misty_pines"]; MP = lambda q: ROOT + f"pano/{q}.exr" if HAVE else PH + f"hdri/{q}.hdr"; GAIN = {}
def lum(p):
    im = bpy.data.images.load(p, check_existing=True); q = np.empty(im.size[0] * im.size[1] * 4, "f4"); im.pixels.foreach_get(q); q = q.reshape(-1, 4)[::37, :3] @ [.2126, .7152, .0722]; return float(np.exp(np.log(q + 1e-4).mean())), float(np.percentile(q, 90))
def mean_rgb(p): im = bpy.data.images.load(p, check_existing=True); q = np.empty(im.size[0] * im.size[1] * 4, "f4"); im.pixels.foreach_get(q); return np.clip(q.reshape(-1, 4)[::37, :3], 0, 12).mean(0)
AVG = {}; GLOWING = []; SEE = []; IOR = 1.72                                         # the picture in the drop is bent a little more than water would: more of the forest fits in
TIMEV = []
def falling(g, d, which, col):
    """the day inside a drop goes on: snow, leaves or petals fall there, in layers near and far"""
    tv = g.n("ShaderNodeValue"); tv.outputs[0].default_value = 0.; TIMEV.append(tv.outputs[0]); q = g.n("ShaderNodeSeparateXYZ", i={0: d}).outputs; hl = g.m("MAXIMUM", g.m("SQRT", g.m("ADD", g.m("MULTIPLY", q[0], q[0]), g.m("MULTIPLY", q[1], q[1]))), .20); az = g.m("ARCTAN2", q[1], q[0]); el = g.m("DIVIDE", q[2], hl)
    for k, cells, speed, size, share, c in ((0, 40, 15., .085, .26, (1.7, 1.75, 1.8, 1)), (0, 76, 8., .10, .34, (1.4, 1.45, 1.5, 1)), (0, 140, 4.5, .13, .42, (1.1, 1.15, 1.2, 1)), (1, 30, 10., .14, .20, (1.5, .55, .07, 1)), (1, 60, 6., .15, .25, (1.1, .38, .05, 1)), (3, 34, 9., .10, .28, (1.7, 1.25, 1.35, 1)), (3, 72, 5., .12, .34, (1.4, 1.0, 1.1, 1))):
        n_ = cells / 6.28318; V_ = g.m("ADD", g.m("MULTIPLY", el, n_), g.m("MULTIPLY", tv.outputs[0], speed * cells / 360.)); U_ = g.m("ADD", g.m("MULTIPLY", az, n_), g.m("ADD", g.m("MULTIPLY", V_, .16), g.m("MULTIPLY", g.m("SINE", g.m("ADD", g.m("MULTIPLY", V_, .9), float(cells))), .22 if k == 0 else .6)))
        co = g.n("ShaderNodeCombineXYZ", i={0: U_, 1: V_, 2: 0.}).outputs[0]; vo = g.n("ShaderNodeTexVoronoi", voronoi_dimensions="2D", i={"Vector": co, "Scale": 1., "Randomness": .9}); sc_ = g.n("ShaderNodeSeparateColor", i={0: vo.outputs["Color"]}); on = g.m("LESS_THAN", sc_.outputs[0], share); ds = vo.outputs["Distance"]
        if k:                                                              # leaves and petals are long, each lies differently and turns while it falls
            of = g.n("ShaderNodeSeparateXYZ", i={0: g.v("SUBTRACT", co, vo.outputs["Position"])}).outputs; an = g.m("ADD", g.m("MULTIPLY", sc_.outputs[1], 6.283), g.m("MULTIPLY", tv.outputs[0], g.m("SUBTRACT", g.m("MULTIPLY", sc_.outputs[2], 3.), 1.5))); cs, sn = g.m("COSINE", an), g.m("SINE", an); lx = g.m("ADD", g.m("MULTIPLY", of[0], cs), g.m("MULTIPLY", of[1], sn)); ly = g.m("SUBTRACT", g.m("MULTIPLY", of[1], cs), g.m("MULTIPLY", of[0], sn)); wd = 2.9 if k == 1 else 1.7; ds = g.m("MULTIPLY", g.m("ADD", g.m("ABSOLUTE", g.m("MULTIPLY", ly, wd)), g.m("SQRT", g.m("ADD", g.m("MULTIPLY", lx, lx), g.m("MULTIPLY", g.m("MULTIPLY", ly, wd), g.m("MULTIPLY", ly, wd))))), .5 if k == 1 else .62)
        f = g.m("MULTIPLY", g.m("MULTIPLY", g.n("ShaderNodeMapRange", i={0: ds, 1: size, 2: size * (.80 if k else .45)}).outputs[0], on), g.m("COMPARE", which, float(k), .4)); col = g.mix(g.m("MULTIPLY", f, .92), col, c)
    return col
def m_drop():
    """real ball lens: the ray is bent at the front, crosses the drop, is bent again at the back; what it meets is another panorama. Object colour: r = which moment, g = turn, b = share of the moment (0 = plain water)"""
    m, g, o = mat("drop"); ge = g.n("ShaderNodeNewGeometry"); N = ge.outputs["Normal"]; I = g.v("SCALE", ge.outputs["Incoming"], (0, 0, 0)); I.node.inputs["Scale"].default_value = -1.; rf = lambda x, n, i: (lambda q: (g.L(x, q.inputs[0]), g.L(n, q.inputs[1]), setattr(q.inputs["Scale"], "default_value", i), q.outputs["Vector"])[-1])(g.n("ShaderNodeVectorMath", operation="REFRACT"))
    def scale(v, f): q = g.n("ShaderNodeVectorMath", operation="SCALE", i={0: v}); (g.L(f, q.inputs["Scale"]) if isinstance(f, bpy.types.NodeSocket) else setattr(q.inputs["Scale"], "default_value", f)); return q.outputs["Vector"]
    t1 = rf(I, N, 1 / IOR); c = g.m("MULTIPLY", g.v("DOT_PRODUCT", t1, N), -2.); n2 = g.v("ADD", N, scale(t1, c)); t2 = rf(t1, scale(n2, -1.), IOR); oi = g.n("ShaderNodeObjectInfo"); sp = g.n("ShaderNodeSeparateColor", i={0: oi.outputs["Color"]}); which = g.m("ROUND", g.m("MULTIPLY", sp.outputs[0], 100.)); vr = g.n("ShaderNodeVectorRotate", rotation_type="Z_AXIS", i={"Vector": t2, "Angle": g.m("MULTIPLY", sp.outputs[1], 6.28318)}).outputs[0]; col = None
    for k, nm in enumerate(MOM):
        p = MP(nm); im = bpy.data.images.load(p, check_existing=True); e = g.n("ShaderNodeTexEnvironment", i={0: vr}); e.image = im; l, h = lum(p); GAIN[nm] = .42 / max(l, .25 * h); GAIN[nm] *= BRIGHT.get(nm, 1.); AVG[k] = mean_rgb(p) * GAIN[nm]; w = g.m("COMPARE", which, float(k), .4); q = scale(e.outputs[0], g.m("MULTIPLY", w, GAIN[nm])); col = q if col is None else g.v("ADD", col, q)
    col = falling(g, vr, which, col)
    sv = g.n("ShaderNodeValue"); sv.outputs[0].default_value = MOOD["see"]; SEE.append(sv.outputs[0]); em = g.n("ShaderNodeEmission", i={0: col, 1: sv.outputs[0]}); real = g.n("ShaderNodeBsdfRefraction", i={"IOR": 1.333, "Roughness": 0.}); inn = g.n("ShaderNodeMixShader", i={0: sp.outputs[2], 1: real.outputs[0], 2: em.outputs[0]}); fr = g.n("ShaderNodeFresnel", i={"IOR": 1.333}); gl = g.n("ShaderNodeBsdfGlossy", i={"Roughness": 0.}); body = g.n("ShaderNodeMixShader", i={0: fr.outputs[0], 1: inn.outputs[0], 2: gl.outputs[0]}); lp = g.n("ShaderNodeLightPath"); tr = g.n("ShaderNodeBsdfTransparent", i={0: (.9, .92, .92, 1)}); g.L(g.n("ShaderNodeMixShader", i={0: lp.outputs["Is Shadow Ray"], 1: body.outputs[0], 2: tr.outputs[0]}).outputs[0], o.inputs[0]); return m
DROP = m_drop(); DROP.cycles.emission_sampling = "NONE"                 # the lamps inside carry the light; with the drops as lamps too the light tree forgot the real ones
say("moments", {k: round(v, 2) for k, v in GAIN.items()}); bv, bf = moss.ball(1., 96, 64); bd = mesh("drop_mesh", bv, bf, (DROP,), col=LIB).data; bv, bf = moss.ball(1., 32, 20); bs = mesh("drop_small", bv, bf, (DROP,), col=LIB).data
def drop(p, r, k, turn, share=1., sq=(1, 1, 1), fine=True):
    k = k % 6; turn = (.06 * (turn - .5)) % 1. if HAVE else turn; o = bpy.data.objects.new("drop", bd if fine else bs); o.location = p; o.scale = [r * q for q in sq]; o.color = (k / 100., turn, share, 1.); S.collection.objects.link(o); share > .5 and GLOWING.append((r, tuple(p), k)); return o
def glow(most=700, least=.0008):
    """every drop shines with the light of its own day: a small lamp inside, as strong and as coloured as what it shows"""
    for r, p, k in sorted(GLOWING, reverse=True)[:most]:
        if r < least: break
        c = AVG[k]; m_ = float(c.max()); l = bpy.data.lights.new("day", "POINT"); l.color = tuple(c / m_); l.shadow_soft_size = r * .9; l.energy = 4 * math.pi ** 2 * (min(r, .026) * .9) ** 2 * m_ * MOOD["glow"]; o = bpy.data.objects.new("day", l); o.location = p; S.collection.objects.link(o); o.visible_camera = o.visible_glossy = o.visible_transmission = False
# ---------- light, haze, camera
LH = {}
def light(fog):
    fog = fog * MOOD["fog"]; MOOD["glow"] and glow()
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; g = G(w.node_tree); w.node_tree.nodes.clear(); e = g.n("ShaderNodeTexEnvironment", i={0: g.n("ShaderNodeMapping", i={0: g.n("ShaderNodeTexCoord").outputs["Generated"], "Rotation": (0, 0, WROT)}).outputs[0]}); tn = g.n("ShaderNodeCombineXYZ"); tn.inputs[0].default_value, tn.inputs[1].default_value, tn.inputs[2].default_value = MOOD["tint"]; LH["tint"] = tn; f = PH + "hdri/mossy_forest.hdr"; e.image = bpy.data.images.load(PH + f"hdri/{SEA[0]}.hdr"); LH["bgs"] = b = g.n("ShaderNodeBackground", i={0: g.mix(1., g.mix(1., e.outputs[0], (*SEA[1], 1), "MULTIPLY"), tn.outputs[0], "MULTIPLY"), 1: WORLD * SEA[2] * MOOD["sky"]}); g.L(b.outputs[0], g.n("ShaderNodeOutputWorld").inputs[0]); w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 1024
    s = bpy.data.lights.new("sun", "SUN"); s.energy = SUNP; s.angle = math.radians(.6); LH["sun"] = s; s.color = MOOD["suncol"] or SEA[3]; s.energy *= SEA[4] * MOOD["sun"]; o = bpy.data.objects.new("sun", s); S.collection.objects.link(o); d = Vector(SUN).normalized(); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); LH["suno"] = o
    m, g, ou = mat("leaves_above"); uv = g.n("ShaderNodeTexCoord").outputs["Object"]; n1 = g.n("ShaderNodeTexNoise", i={"Vector": uv, "Scale": .55, "Detail": 5., "Roughness": .62}).outputs[0]; hn = g.n("ShaderNodeTexNoise", i={"Vector": uv, "Scale": 1.6, "Detail": 3.}).outputs[0]; dv = np.array(d); hole = None
    for p_, w_ in WIN: c_ = p_ + dv * (26 - p_ @ dv); q_ = g.n("ShaderNodeMapRange", i={0: g.m("ADD", g.v("LENGTH", g.v("SUBTRACT", uv, tuple(c_))), g.m("MULTIPLY", g.m("SUBTRACT", hn, .5), 1.1)), 1: w_ + .05, 2: w_ - .10}).outputs[0]; hole = q_ if hole is None else g.m("MAXIMUM", hole, q_)
    h = g.m("MAXIMUM", g.n("ShaderNodeMapRange", i={0: n1, 1: .57, 2: .60}).outputs[0], hole); g.L(g.n("ShaderNodeMixShader", i={0: h, 1: g.n("ShaderNodeBsdfDiffuse", i={0: (.02, .03, .01, 1)}).outputs[0], 2: g.n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], ou.inputs[0]); c = d * 26; x = d.to_track_quat("Z", "Y").to_matrix(); q = [c + x @ Vector((sx * 32, sy * 24, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; o = mesh("leaves_above", [tuple(v) for v in q], [(0, 1, 2, 3)], (m,), smooth=False); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False
    if fog > 0:
        m, g, ou = mat("haze"); ps = g.n("ShaderNodeNewGeometry").outputs["Position"]; z = g.n("ShaderNodeSeparateXYZ", i={0: ps}).outputs[2]; fn = g.n("ShaderNodeValue"); fn.outputs[0].default_value = fog; LH["fog"] = fn.outputs[0]; dn = g.m("MULTIPLY", fn.outputs[0], g.m("ADD", .35, g.m("EXPONENT", g.m("MULTIPLY", z, -.45)))); v = g.n("ShaderNodeVolumePrincipled", i={"Color": (*SEA[5], 1), "Density": dn, "Anisotropy": .62}); g.L(v.outputs[0], ou.inputs[1]); V = [(x, y, z) for z in (-1.2, 13.) for x, y in ((-26, -34), (26, -34), (26, 9), (-26, 9))]; mesh("haze", V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], (m,), smooth=False)
def camera(p, l, f, focus, stop):
    c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); S.collection.objects.link(o); S.camera = o; o.location = p; o.rotation_euler = (Vector(l) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); c.lens = f; c.clip_start = .002; c.clip_end = 500; c.dof.use_dof = True; c.dof.focus_distance = focus; c.dof.aperture_fstop = stop; return o
FPS = float(os.environ.get('FPS', 30)); WROT = 0.; SUNP = 24.; WORLD = .16
# the panorama far behind, its tint and strength, colour and strength of the sun, colour of the haze
SEA = dict(film=("mossy_forest", (.80, 1., .74), 1., (1., .80, .53), 1., (.90, .97, .92)), all=("rogland_clear_night", (.70, .90, 1.30), 12., (1., .74, .46), 1.15, (.92, .95, 1.)), now=("mossy_forest", (.80, 1., .74), 1., (1., .80, .53), 1., (.90, .97, .92)), snow=("snowy_forest", (.62, .84, 1.25), 7., (1., .80, .54), 2.2, (.92, .96, 1.)), autumn=("autumn_forest_04", (1.1, .85, .55), 7., (1., .66, .32), 1.1, (1., .90, .76)), night=("rogland_clear_night", (.62, .85, 1.35), 16., (.55, .70, 1.), .10, (.8, .9, 1.)), young=("birchwood", (.9, 1.05, .8), 5., (1., .93, .80), 1.3, (.95, 1., 1.)), blossom=("forest_grove", (1.05, .92, 1.), 5., (1., .82, .74), 1.1, (1., .94, .96)), dusk=("sunset_forest", (1.2, .7, .55), 6., (1., .38, .14), 1.2, (1., .82, .72)), rain=("misty_pines", (.7, .85, 1.), 1.6, (.7, .8, .9), .06, (.8, .9, 1.)))[STATE]
ground(); scat_ground(); TT = []; [trunk(k, *t, TT) for k, t in enumerate(TREES)]; scatter("moss_trunks", np.concatenate([t[0] for t in TT]), np.concatenate([t[1] for t in TT]), R.uniform(0, 6.28, sum(len(t[0]) for t in TT)), np.concatenate([t[2] for t in TT]), np.concatenate([t[3] for t in TT]), TUFT); say("trunks"); plants(); crowns(); undergrowth(); [weather(*q) for q in (((STATE,),) if STATE in ("snow", "autumn", "blossom") else (("snow", -9., .35), ("autumn", .50, .78), ("blossom", .70, 9.)) if ALL else ())]; say("plants, crowns")
for o in LIB.all_objects: o.location = (0, 0, -60)                        # the masters must not stand where the measuring rays look
[pull_mesh(o) for o in S.collection.objects if FILM and o.type == "MESH" and o.name.startswith(("soil_", "trunk", "tree_stump", "dead_tree"))]; print("pulled meshes", [o.name for o in S.collection.objects if "pull" in o.modifiers][:40], flush=True)
bpy.context.view_layer.update(); exec(open((ROOT if not a.shot.startswith("hole") else FILMDIR + "/v4/") + f"shot_{a.shot}.py").read()); say("lamps", len(bpy.data.lights))
r = S.render; y = S.cycles; r.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(q, "use", q.type == "OPTIX") for q in pr.devices]; y.device = "GPU"; y.samples = a.spp; y.use_adaptive_sampling = True; y.adaptive_threshold = .02; y.use_denoising = True; y.denoiser = "OPENIMAGEDENOISE"; y.denoising_use_gpu = True; y.max_bounces = 12; y.diffuse_bounces = 3; y.glossy_bounces = 4; y.transmission_bounces = 10; y.transparent_max_bounces = 24; y.volume_bounces = 1; y.caustics_reflective = y.caustics_refractive = False; y.sample_clamp_indirect = 25; y.volume_step_rate = 1.
r.resolution_x, r.resolution_y = map(int, a.res.split("x")); S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = EXPO + a.exp + MOOD["exp"]; r.image_settings.file_format = "PNG" if a.out.endswith("png") else "OPEN_EXR"; r.filepath = os.path.join(FILMDIR, a.out); say("ready")
def lens_bloom(k=.10):
    """light spills a little round the brightest places, as in every real lens"""
    t = bpy.data.node_groups.new("lens", "CompositorNodeTree"); S.compositing_node_group = t; r.use_compositing = True; t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); L_ = t.nodes.new("CompositorNodeRLayers"); L_.scene = S; q = t.nodes.new("CompositorNodeGlare"); o = t.nodes.new("NodeGroupOutput"); print("glare", [(i.name, getattr(i, "default_value", None)) for i in q.inputs], flush=True)
    for n_, v_ in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.2), ("Smoothness", .6), ("Strength", k), ("Size", .7), ("Saturation", .9)):
        try: q.inputs[n_].default_value = v_
        except Exception as e_: print("glare:", n_, e_, flush=True)
    t.links.new(L_.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], o.inputs[0])
if a.shot != "pano": lens_bloom()
if a.frames:
    if os.environ.get("BLUR"): r.use_motion_blur = True; r.motion_blur_shutter = float(os.environ.get("SHUT", ".5")); r.motion_blur_position = "CENTER"; bpy.app.handlers.frame_change_pre.append(on_frame)
    r.use_persistent_data = os.environ.get("KEEP", "1") == "1"; y.use_animated_seed = True; r.image_settings.file_format = "JPEG"; r.image_settings.quality = int(os.environ.get('QUAL', 92)); os.makedirs(os.path.join(FILMDIR, a.out), exist_ok=True)
    for i in map(int, a.frames.split(",")):
        f = os.path.join(FILMDIR, a.out, f"{i:04d}.jpg"); c_ = f + ".mine"
        try: os.close(os.open(c_, os.O_CREAT | os.O_EXCL))
        except FileExistsError: continue
        t1 = time.time(); y.seed = i * 7 + 1; S.frame_set(i); update(i / FPS); r.filepath = f; t2 = time.time(); bpy.ops.render.render(write_still=True); say("picture", i, "set", round(t2 - t1, 2), "drawn", round(time.time() - t2, 2))
else: bpy.ops.render.render(write_still=True); say("drawn")
