"""Her, her room, the opening and the end. UNIT = centimetres, view space, the target on her cheek is the origin. See NOTES.md."""
import math, os
import bpy, mathutils
import numpy as np
import look, zoom, ictface, pose, light
UNIT = .01
SPP = 144                                                      # the final needs more here than elsewhere: with 48 the noise filter smears her hair to paint, with 200 every strand stands alone (look/person/k3)
OUT = f"{ictface.HERE}/out"
D2 = mathutils.Matrix


# ---------------------------------------------------------------- small helpers
class Nodes:
    """short way to write shaders: n = Nodes(tree); n("TexNoise", Scale=3)["Fac"]"""
    def __init__(s, t): s.t = t
    def __call__(s, kind, *links, **v):
        n = s.t.nodes.new(("GeometryNode" if kind.startswith("!") else "ShaderNode") + kind.lstrip("!")) if not kind.startswith("=") else s.t.nodes.new(kind[1:])
        for k, x in v.items():
            if k.startswith("_"):
                setattr(n, k[1:], x)
        for k, x in list(enumerate(links)) + [(k.replace("__", " "), x) for k, x in v.items() if not k.startswith("_")]:
            i = n.inputs[k]
            if isinstance(x, bpy.types.NodeSocket): s.t.links.new(x, i)
            elif x is not None: i.default_value = x
        return n
    def math(s, op, a, b=None, c=None):
        return s("Math", a, b, c, _operation=op).outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; n.clamp_factor = True
        for i, x in ((0, f), (6, a), (7, b)):
            if isinstance(x, bpy.types.NodeSocket): s.t.links.new(x, n.inputs[i])
            else: n.inputs[i].default_value = x if i == 0 or len(x) == 4 else (*x, 1)
        return n.outputs[2]
    def ramp(s, f, *stops, ease=True):
        n = s("ValToRGB", f); r = n.color_ramp; r.interpolation = "EASE" if ease else "LINEAR"; stops = [(p, c if isinstance(c, (tuple, list)) else (c, c, c)) for p, c in stops]
        r.elements[0].position, r.elements[0].color = stops[0][0], (*stops[0][1], 1); r.elements[1].position, r.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p, c in stops[1:-1]: r.elements.new(p).color = (*c, 1)
        return n.outputs[0]


def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); n = Nodes(m.node_tree); n.out = m.node_tree.nodes.new("ShaderNodeOutputMaterial"); return m, n


def end(n, bsdf):
    n.t.links.new(bsdf, n.out.inputs[0])


def image(path, data=False, inter="Linear"):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i


def put(o, col=None):
    bpy.context.scene.collection.objects.link(o); return o


def attr(d, name, x, kind="FLOAT", dom="POINT"):
    a = d.attributes.new(name, kind, dom); a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(x, np.float32).ravel())


# ---------------------------------------------------------------- her movement: one shared node group on everything of hers
CTL = ["turnx", "turny", "turnz", "open", "breath", "pulse", "pivot"]


def follow():
    """moves points: offsets d_open, d_breath, d_pulse times their controls, then the head's turn weighted by hd. The controls are Value nodes, keyed on the node tree."""
    if "Follow" in bpy.data.node_groups:
        return bpy.data.node_groups["Follow"]
    t = bpy.data.node_groups.new("Follow", "GeometryNodeTree"); t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); n = Nodes(t); gi, go = n("=NodeGroupInput"), n("=NodeGroupOutput"); val = {}
    for c in CTL:
        v = n("Value"); v.name = c; val[c] = v.outputs[0]
    pos = n("!InputPosition").outputs[0]
    for c in ("open", "breath", "pulse"):
        a = n("!InputNamedAttribute", "d_" + c, _data_type="FLOAT_VECTOR").outputs[0]; pos = n("VectorMath", pos, n("VectorMath", a, Scale=val[c], _operation="SCALE").outputs[0]).outputs[0]
    p = pose.pivot(); piv = n("VectorMath", tuple(p), Scale=val["pivot"], _operation="SCALE").outputs[0]; rot = n("CombineXYZ", val["turnx"], val["turny"], val["turnz"]).outputs[0]; r = n("VectorRotate", Vector=pos, Center=piv, Rotation=rot, _rotation_type="EULER_XYZ").outputs[0]
    hd = n("!InputNamedAttribute", "hd", _data_type="FLOAT").outputs[0]; q = n("Mix", _data_type="VECTOR"); t.links.new(hd, q.inputs[0]); t.links.new(pos, q.inputs[4]); t.links.new(r, q.inputs[5]); sp = n("!SetPosition", gi.outputs[0], Position=q.outputs[1]); t.links.new(sp.outputs[0], go.inputs[0]); return t


def hers(o, first=False):
    m = o.modifiers.new("Follow", "NODES"); m.node_group = follow()
    if first and len(o.modifiers) > 1: o.modifiers.move(len(o.modifiers) - 1, 0)
    return o


def breath_offset(p, hd):
    """trunk rises and comes forward with the breath (view space, for a full breath)"""
    return ((1 - hd)[:, None] * (pose.UP * .42 + np.array([0, .02, .16]))).astype(np.float32)


# ---------------------------------------------------------------- skin
def skin(name, tex):
    m, n = material("Skin " + name); uv = n("UVMap").outputs[0]; T = lambda k, data: n("TexImage", uv, _image=image(f"{OUT}/tex/{tex}_{k}.png", data)).outputs[0]
    col = T("colour", False); g = n("SeparateColor", T("gloss", True)); rough, wet, lip = g.outputs[0], g.outputs[1], g.outputs[2]; h = T("height", True); pos = n("NewGeometry").outputs["Position"]
    ed_ = n("Value"); ed_.name = "edge"; edge = n.math("MAXIMUM", ed_.outputs[0], n("MapRange", n("LayerWeight", Blend=.5).outputs["Facing"], .93, .60, _interpolation_type="SMOOTHSTEP").outputs[0])                     # seen edge-on, relief and wet film fade: they drew a grey line under the jaw. Facing us, 72 percent of the light goes through the skin and the rest stays at the surface: with all of it inside, pores, lip lines and folds were washed out and she looked painted
    b1 = n("Bump", Height=h, Strength=n.math("MULTIPLY", edge, .85), Distance=.16).outputs[0]; film = n("Bump", Height=h, Strength=n.math("MULTIPLY", edge, .16), Distance=.1).outputs[0]
    p = n("BsdfPrincipled", _subsurface_method="RANDOM_WALK_SKIN", Normal=b1); p.inputs["Base Color"].default_value = (.5, .3, .2, 1); L = n.t.links
    L.new(col, p.inputs["Base Color"]); L.new(n.math("ADD", .2, n.math("MULTIPLY", edge, .52)), p.inputs["Subsurface Weight"]); p.inputs["Subsurface Radius"].default_value = (.155, .052, .026); p.inputs["Subsurface Scale"].default_value = 1.0; p.inputs["Subsurface Anisotropy"].default_value = .8; p.inputs["Subsurface IOR"].default_value = 1.4; p.inputs["IOR"].default_value = 1.42
    L.new(n.math("SUBTRACT", rough, n.math("MULTIPLY", wet, .10)), p.inputs["Roughness"]); L.new(n.math("MULTIPLY", n.math("MULTIPLY", wet, .75), n.math("ADD", .25, n.math("MULTIPLY", edge, .75))), p.inputs["Coat Weight"]); p.inputs["Coat Roughness"].default_value = .13; p.inputs["Coat IOR"].default_value = 1.40; L.new(film, p.inputs["Coat Normal"]); end(n, p.outputs[0]); return m


def head():
    d = ictface.data(); I = pose.ids(); V0 = ictface.mix(I, {}).astype(float); rest = pose.she(); up0 = pose.she(); up = pose.she(pose_open()); st = np.concatenate([[0], np.cumsum(d["count"])]); nose = pose.she({**pose.REST, "noseSneer": .10, "cheekPuff": .02}) - rest; up = up - up0; hd = pose.weight(V0)
    dt = np.linalg.norm(rest, axis=1); still = lambda a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((dt - a) / (b - a), 0, 1))[:, None]; nose = nose * still(2.7, 3.9); up = up * still(1.0, 2.6)              # round the target nothing lifts the skin: the camera is 0.02 mm away there
    tuck = np.clip((np.hypot(V0[:, 0] / 7.4, (V0[:, 2] + 2.6) / 7.4) - .96) / .22, 0, 1) * np.clip((-9.0 - V0[:, 1]) / 1.5, 0, 1) * ~((V0[:, 2] > 1) & (np.abs(V0[:, 0]) < 4.6)); rest = rest - (pose.normals(rest, pose.tri(0, 11144)) * tuck[:, None] * 3.4)      # under the shirt she is a little slimmer, so nothing pokes through
    rest = rest - pose.normals(rest, pose.tri(0, 11144)) * (np.clip((3.7 - np.linalg.norm(rest, axis=1)) / .5, 0, 1) * .03)[:, None]      # lies a hair's breadth under the skin builder's sheet
    lo, hi = 0, 11144; loops = d["loops"][:st[hi]]; nv = 11248; me = bpy.data.meshes.new("Her"); me.from_pydata(rest[:nv].tolist(), [], ictface.faces(0, 11144)); u = me.uv_layers.new(name="UVMap"); uv = d["uv"][d["uvloops"][:st[hi]]].copy(); uv[st[9230]:, 0] -= 1.0; u.data.foreach_set("uv", uv.ravel())
    me.materials.append(skin("face", "face")); me.materials.append(skin("back", "back")); mi = np.zeros(11144, np.int32); mi[9230:] = 1; me.polygons.foreach_set("material_index", mi); me.shade_smooth(); attr(me, "hd", hd[:nv]); attr(me, "d_open", (up)[:nv], "FLOAT_VECTOR"); attr(me, "d_breath", breath_offset(rest, hd)[:nv] + nose[:nv] * .6, "FLOAT_VECTOR")
    c = V0[:nv] - np.array([-3.4, -9.6, 4.6]); r = np.abs(c @ np.array([.75, .35, .55])); e = np.exp(-(r / .55) ** 2) * np.exp(-((c ** 2).sum(1)) / 5.0); k = pose.normals(rest, pose.tri(0, 11144))[:nv]; attr(me, "d_pulse", k * e[:, None] * .075, "FLOAT_VECTOR")
    o = hers(put(bpy.data.objects.new("Her", me))); s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 2; s.uv_smooth = "PRESERVE_BOUNDARIES"
    # inside of the mouth, eye sockets and the wet corner of the eye
    m, n = material("Flesh"); p = n("BsdfPrincipled", Roughness=.25); p.inputs["Base Color"].default_value = (.30, .085, .07, 1); end(n, p.outputs[0])
    for nm, a, b, va, vb in (("Inside", 11144, 14034, 11248, 14062),):
        f = [[i - va for i in q] for q in ictface.faces(a, b) if min(q) >= va and max(q) < vb]; k = bpy.data.meshes.new(nm); k.from_pydata(rest[va:vb].tolist(), [], f); k.materials.append(m); k.shade_smooth(); attr(k, "hd", hd[va:vb]); attr(k, "d_open", (up)[va:vb], "FLOAT_VECTOR"); hers(put(bpy.data.objects.new(nm, k)))
    m, n = material("Tear"); g = n("BsdfGlass", Roughness=.02, IOR=1.33); mx = n("MixShader", n("LightPath").outputs["Is Shadow Ray"], g.outputs[0], n("BsdfTransparent").outputs[0]); end(n, mx.outputs[0])
    va, vb = 24591, 24999; f = [[i - va for i in q] for q in ictface.faces(24692, 25018) if min(q) >= va and max(q) < vb]; k = bpy.data.meshes.new("Tear"); k.from_pydata(rest[va:vb].tolist(), [], f); k.materials.append(m); k.shade_smooth(); attr(k, "hd", hd[va:vb]); attr(k, "d_open", (up)[va:vb], "FLOAT_VECTOR"); hers(put(bpy.data.objects.new("Tear", k)))
    return o


def pose_open():
    import hair_open; return hair_open.OPEN


def only(name, dv, far, size, k):
    """four panes of light that only the things in the returned collection see, only as mirror image or through water"""
    col = bpy.data.collections.new(name); dv = np.array(dv, float); dv /= np.linalg.norm(dv); ax = mathutils.Vector((-dv).tolist()).to_track_quat("-Z", "Y")
    for i in (-1, 1):
        for j in (-1, 1):
            l = bpy.data.lights.new("Glint", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = 1.8 * 8 * math.pi * l.size * l.size_y * k; l.color = (.90, .96, 1.0); a = put(bpy.data.objects.new("Glint", l)); a.rotation_mode = "QUATERNION"; a.rotation_quaternion = ax; a.location = mathutils.Vector((dv * far).tolist()) + ax @ mathutils.Vector((i * size[0] * .59, j * size[1] * .57, 0)); a.light_linking.receiver_collection = col; a.visible_diffuse = False; a.visible_camera = False
    return col


# ---------------------------------------------------------------- eyes
EYE = np.array([2.90, 3.43, 7.96])


def eyes():
    """eyeball with a true cornea over a sunken iris; looks along its own +z; parented to an empty that turns with the head"""
    R, RC, RL = 1.385, .80, .62; h0 = math.sqrt(R * R - RL * RL); cc = h0 - math.sqrt(RC * RC - RL * RL); m, n = material("Eye"); g = n("NewGeometry"); tc = n("TexCoord").outputs["Object"]; mp = n("Mapping", tc, Location=(.5, .5, 0), Scale=(1 / 2.8, 1 / 2.8, 0)).outputs[0]; img = n("TexImage", mp, _image=image(f"{OUT}/eye.png"), _extension="EXTEND").outputs[0]
    rad = n("VectorMath", n("VectorMath", tc, (1, 1, 0), _operation="MULTIPLY").outputs[0], _operation="LENGTH").outputs["Value"]; edge = n.ramp(rad, (.575, 0.), (.655, 1.), ease=True)
    s = n("BsdfPrincipled", _subsurface_method="RANDOM_WALK", Roughness=.09, IOR=1.38); n.t.links.new(n.mix(1., img, (.86, .83, .80), "MULTIPLY"), s.inputs["Base Color"]); s.inputs["Subsurface Weight"].default_value = .7; s.inputs["Subsurface Radius"].default_value = (.12, .05, .03); s.inputs["Subsurface Scale"].default_value = .8
    n.t.links.new(n("Bump", Height=n("TexNoise", tc, Scale=5, Detail=3).outputs[0], Strength=.10, Distance=.05).outputs[0], s.inputs["Normal"])
    c = n("BsdfGlass", Roughness=.0, IOR=1.376); lp = n("LightPath"); cs = n("MixShader", n.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), c.outputs[0], n("BsdfTransparent").outputs[0]); end(n, n("MixShader", edge, cs.outputs[0], s.outputs[0]).outputs[0])
    mi, k = material("Iris"); tc = k("TexCoord").outputs["Object"]; mp = k("Mapping", tc, Location=(.5, .5, 0), Scale=(1 / 2.8, 1 / 2.8, 0)).outputs[0]; q = k("BsdfPrincipled", Roughness=.55); k.t.links.new(k.mix(1., k("TexImage", mp, _image=image(f"{OUT}/eye.png"), _extension="EXTEND").outputs[0], (.62, .62, .60), "MULTIPLY"), q.inputs["Base Color"]); k.t.links.new(k("Bump", Height=k("TexImage", mp, _image=image(f"{OUT}/eye_h.png", True), _extension="EXTEND").outputs[0], Strength=.8, Distance=.05).outputs[0], q.inputs["Normal"]); end(k, q.outputs[0]); E = []
    na, V, F = 96, [], []; prof = []
    for th in np.linspace(0, math.asin(RL / RC), 14): prof.append((RC * math.sin(th), cc + RC * math.cos(th)))
    a0 = math.asin(RL / R)
    for th in np.linspace(a0, math.pi - .02, 46)[1:]: prof.append((R * math.sin(th), R * math.cos(th)))
    prof = np.array(prof); prof[10:19] = (np.vstack([prof[9:18], ]) + prof[10:19] + prof[11:20]) / 3

    def lathe(name, prof, mat):
        V = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in np.arange(na) / na * 2 * math.pi]; F = [(j * na + i, (j + 1) * na + i, (j + 1) * na + (i + 1) % na, j * na + (i + 1) % na) for j in range(len(prof) - 1) for i in range(na)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); me.shade_smooth(); return me
    prof[0, 0] = .0005; ball = lathe("Eyeball", prof, m); iris = lathe("Iris", [(.0005, h0 - .15), (.16, h0 - .13), (.3, h0 - .115), (.5, h0 - .10), (.645, h0 - .055)], mi)
    lit = only("Eyes lit", (-.42, .20, .88), 90, (17, 21), 2.6)            # the lids hide the window's own mirror image, so a lower twin of it shines on the eyes alone
    c = pose.place(np.array([EYE * [-1, 1, 1], EYE])); root = put(bpy.data.objects.new("HeadTurn", None)); root.rotation_mode = "XYZ"
    for i in (0, 1):
        e = put(bpy.data.objects.new(f"Eye{i}", None)); e.parent = root; e.location = c[i]; e.rotation_mode = "QUATERNION"; E.append(e)
        for me in (ball, iris):
            o = put(bpy.data.objects.new(me.name, me)); o.parent = e
            if me is ball: lit.objects.link(o)
    return root, E, c


# ---------------------------------------------------------------- hair, beads, shirt
def hair_mat(name, melanin, rough=.22, red=.45, coat=.0, tint=None):
    m, n = material(name); b = n("BsdfHairPrincipled", _model="CHIANG", _parametrization="MELANIN" if tint is None else "COLOR"); rnd = n("Attribute", _attribute_name="rnd").outputs["Fac"]
    if tint is None:
        n.t.links.new(n.math("ADD", n.math("MULTIPLY", rnd, .12), melanin - .06), b.inputs["Melanin"]); b.inputs["Melanin Redness"].default_value = red
    else: b.inputs["Color"].default_value = (*tint, 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Radial Roughness"].default_value = .3; b.inputs["Coat"].default_value = coat; b.inputs["IOR"].default_value = 1.5; end(n, b.outputs[0]); return m


def curves(name, mat, keep=None):
    z = dict(np.load(f"{OUT}/hair_{name}.npz")); c = bpy.data.hair_curves.new(name); n = z["n"]
    if keep:                                                   # nothing of mine within this distance of the target
        k0 = n[0]; q = z["p"].reshape(-1, k0, 3)[:, 0]; ok = (np.hypot(q[:, 0], q[:, 1]) > keep) | (q[:, 2] < -3); i = np.repeat(ok, k0); z = {k: v[i] if len(v) == len(i) else v[ok] for k, v in z.items()}; n = z["n"]
    c.add_curves(n.tolist()); c.points.foreach_set("position", z["p"].ravel()); c.points.foreach_set("radius", z["r"]); attr(c, "hd", z["hd"]); attr(c, "rnd", z["rnd"]); hd = z["hd"]
    if "d_open" in z: attr(c, "d_open", z["d_open"], "FLOAT_VECTOR")
    attr(c, "d_breath", breath_offset(z["p"], hd), "FLOAT_VECTOR"); c.materials.append(mat); return hers(put(bpy.data.objects.new(name, c)))


def water_mat(name="Water", rough=.0):
    m, n = material(name); g = n("BsdfGlass", Roughness=rough, IOR=1.333); n.t.links.new(n("MixShader", n("LightPath").outputs["Is Shadow Ray"], g.outputs[0], n("BsdfTransparent", Color=(.92, .94, .95, 1)).outputs[0]).outputs[0], n.out.inputs[0]); return m


PEEL = 2.6                                                      # cm round the target where the skin builder's own down replaces mine


def patch(S):
    """the skin builder's cheek (real pores, drops, down), laid over mine, in every picture from the first to the last. It used to fade in between 2.9 and 3.3 s, and its drops came out of nowhere (Zach saw it). Only its edge fades, 24 to 30 mm from the target and at the lids; the drops never do"""
    if os.environ.get("NOPATCH"): return None
    import parts
    P = parts.get("skin", "patch"); Q = P.load("final", unit=UNIT); Q["code"] = P; g = bpy.data.node_groups.new("Edge", "ShaderNodeTree"); g.interface.new_socket("a", in_out="OUTPUT", socket_type="NodeSocketFloat"); n = Nodes(g); sx = n("SeparateXYZ", n("TexCoord").outputs["Object"]); rr = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", sx.outputs[0], sx.outputs[0]), n.math("MULTIPLY", sx.outputs[1], sx.outputs[1])))
    al = n.math("MULTIPLY", n("MapRange", rr, 30., 24., _interpolation_type="SMOOTHSTEP").outputs[0], n("MapRange", n("Attribute", _attribute_name="lid").outputs["Fac"], .4 * LID, LID, 1., 0., _interpolation_type="SMOOTHSTEP").outputs[0]); f = n("Mix", n("LightPath").outputs["Is Shadow Ray"], _data_type="FLOAT"); g.links.new(al, f.inputs[2]); g.links.new(n.math("GREATER_THAN", al, .985), f.inputs[3]); e = n("=NodeGroupOutput"); g.links.new(f.outputs[0], e.inputs[0]); done = {m.name for o in Q["water"] for m in o.data.materials}
    for o in Q["collection"].all_objects:
        o.parent = S["root"]
        for m in o.data.materials:
            if m is None or m.name in done: continue
            done.add(m.name); t = m.node_tree; out = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; k = t.nodes.new("ShaderNodeGroup"); k.node_tree = g; x = t.nodes.new("ShaderNodeMixShader"); t.links.new(k.outputs[0], x.inputs[0]); t.links.new(t.nodes.new("ShaderNodeBsdfTransparent").outputs[0], x.inputs[1]); t.links.new(old, x.inputs[2]); t.links.new(x.outputs[0], out.inputs[0])
    t = Q["water"][0].data.materials[0].node_tree; n = Nodes(t); out = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; v = n("Value"); v.name = "near"; v.outputs[0].default_value = 0.; t.links.new(n("MixShader", v.outputs[0], calm(n, .02, .8, True), old).outputs[0], out.inputs[0]); Q["near"] = t          # drops a few points wide: true glass drew another pattern inside them in every picture (light bent by water is noisy), the face glittered
    along(Q["water"][0]); along(Q["water"][2]); flex([o for o in Q["collection"].all_objects if o not in Q["water"]], Q); return Q


def on_her(p):
    """for places p (cm, view space): what her skin does there, read from the very face of her head they lie on. dict: hd, d_open, d_breath"""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    me = bpy.data.objects["Her"].data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); f = [tuple(q.vertices) for q in me.polygons]; tree = BVHTree.FromPolygons(v.tolist(), f); at, out = {}, {}
    for k, w in (("hd", 1), ("d_open", 3), ("d_breath", 3)):
        a = np.empty(n * w, np.float32); me.attributes[k].data.foreach_get("value" if w == 1 else "vector", a); at[k] = a.reshape(n, w); out[k] = np.empty((len(p), w), np.float32)
    for i, q in enumerate(p):
        c, _, k, _ = tree.find_nearest(mathutils.Vector([float(x) for x in q])); w = np.array(poly_3d_calc([mathutils.Vector(v[a].tolist()) for a in f[k]], c), np.float32)
        for a in at: out[a][i] = w @ at[a][list(f[k])]
    return out


LID = .10                                                      # cm: where her skin moves further than this when her eyes open, it is a lid. No drops there


def flex(things, Q):
    """the sheet and what grows on it: marks the lids (its edge fades there) and, at the end, moves it with her cheek when her eyes open"""
    k = 2.; G = np.arange(-32, 32.1, 1 / k * 2); x, y = np.meshgrid(G, G, indexing="ij"); z = Q["code"].base(Q["sheet"], x, y); d = on_her(np.stack([x, y, z], -1).reshape(-1, 3) * .1)["d_open"].reshape(len(G), len(G), 3)
    for o in things:
        me = o.data; c = me.attributes["position"].data; n = len(c); p = np.empty(n * 3, np.float32); c.foreach_get("vector", p); p = p.reshape(-1, 3); u = np.clip((p[:, :2] - G[0]) / (G[1] - G[0]), 0, len(G) - 1.001); i = u.astype(int); f = (u - i).astype(np.float32); a, b = f[:, :1], f[:, 1:]; w = (d[i[:, 0], i[:, 1]] * (1 - a) + d[i[:, 0] + 1, i[:, 1]] * a) * (1 - b) + (d[i[:, 0], i[:, 1] + 1] * (1 - a) + d[i[:, 0] + 1, i[:, 1] + 1] * a) * b
        attr(me, "lid", np.linalg.norm(w, axis=1))
        if look.RANGE[1] > 2700: attr(me, "hd", np.zeros(n)); attr(me, "d_open", w * 10, "FLOAT_VECTOR"); hers(o)


def along(o):
    """the drops of the close-up go with her cheek when it lifts; those that would lie on a lid are left out. The turn of the head comes from the parent"""
    me = o.data; n = len(me.vertices); c = np.empty(n * 3, np.float32); me.attributes["at"].data.foreach_get("vector", c); c, back = np.unique(c.reshape(-1, 3), axis=0, return_inverse=True); back = back.ravel(); m = on_her(c * .1); d = m["d_open"]; lid = np.linalg.norm(d, axis=1) > LID; d = np.where(lid[:, None], 0, d); print(f"{o.name}: {len(c)} drops, {lid.sum()} left out on the lid, the others move up to {np.linalg.norm(d, axis=1).max() * 10:.2f} mm with her cheek")
    attr(me, "hd", np.zeros(n)); attr(me, "d_open", d[back] * 10, "FLOAT_VECTOR")
    if lid.any():
        import bmesh
        b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[int(i)] for i in np.nonzero(lid[back])[0]], context="VERTS"); b.to_mesh(me); b.free()
    hers(o)


def spray(S):
    """the same water on the rest of her face, thinner: drops of the same shape and glass as on her cheek (places and sizes: things.py spray)"""
    from mathutils.bvhtree import BVHTree
    f = f"{OUT}/spray.npz"
    if os.environ.get("NOSPRAY") or not S["patch"] or not os.path.exists(f): return None
    Q = S["patch"]; g = np.random.default_rng(77); t = follow()
    for c in CTL: t.nodes[c].outputs[0].default_value = 0.
    bpy.context.view_layer.update(); tree = BVHTree.FromObject(S["head"], bpy.context.evaluated_depsgraph_get())
    z = np.load(f); V, F, base, rr, sd = [], [], 0, [], []; at = on_her(z["c"]); ok = np.linalg.norm(at["d_open"], axis=1) < LID; at = {k: v[ok] for k, v in at.items()}; own = {k: [] for k in at}
    for q, (c, R) in enumerate(zip(z["c"][ok].astype(float), z["R"][ok].astype(float))):
        b = dict(R=1., wob={m: (min(1, .55 + 10 * R) * a * g.uniform(.3, 1.3), g.uniform(0, 6.28)) for m, a in ((2, .095), (3, .05), (4, .022), (5, .011), (6, .006))}, phi=math.radians(g.uniform(66, 86)), sag=g.uniform(.05, .28) * min(R / .06, 1)); nr, nt = (24, 56) if R > .03 else (16, 28)
        p, m = (np.array(u) for u in tree.find_nearest(mathutils.Vector(c.tolist()))[:2]); x, y, h = Q["code"].cap(b, nr, nt); up = pose.UP - m * (pose.UP @ m); up /= np.linalg.norm(up); e = np.cross(up, m); edge = nr - 5; ring = [np.array(tree.find_nearest(mathutils.Vector((p + (e * x[edge, j] + up * y[edge, j]) * R).tolist()))[0]) for j in range(0, nt, 4)]
        A = np.array(ring) - p; m = np.linalg.svd(A - A.mean(0))[2][2] * 1.; m *= np.sign(m @ np.array(p * 0 + [0, 0, 1.])); p = p + A.mean(0) - m * 0; up = pose.UP - m * (pose.UP @ m); up /= np.linalg.norm(up); e = np.cross(up, m)          # the plane through the foot of the drop
        w = p + (e * x[..., None] + up * y[..., None] + m * h[..., None]) * R + m * .0004; V.append(w.reshape(-1, 3)); w = Q["code"].place(w, m, edge); rr.append(w[0].ravel()); sd.append(w[1].ravel()); i, j = np.meshgrid(np.arange(nr - 1), np.arange(nt), indexing="ij"); jn = (j + 1) % nt; F.append((np.stack([i * nt + j, (i + 1) * nt + j, (i + 1) * nt + jn, i * nt + jn], -1) + base).reshape(-1, 4)); base += nr * nt
        for k in at: own[k].append(np.repeat(at[k][q][None], nr * nt, 0))
    V, F = np.concatenate(V), np.concatenate(F); me = bpy.data.meshes.new("Spray"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.update(); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(Q["water"][0].data.materials[0])
    Q["code"].looks(me, np.concatenate(rr), np.concatenate(sd))
    for k in at: attr(me, k, np.concatenate(own[k]), "FLOAT" if at[k].shape[1] == 1 else "FLOAT_VECTOR")
    o = bpy.data.objects.new("Spray", me); Q["collection"].objects.link(o); print(f"drops on the rest of her face: {ok.sum()} of {len(ok)}"); return hers(o)


def bead_shape(p):
    """for every point of every drop: rr = 0 in the middle, 1 at the rim; side = 1 at the rim towards the window, -1 on the far side"""
    q = p.reshape(-1, 19, 48, 3).astype(float); c = q[:, -1].mean(1)[:, None, None]; z = q[:, 0].mean(1)[:, None, None] - c; z /= np.linalg.norm(z, axis=3, keepdims=True); o = q - c; o = o - z * (o * z).sum(3, keepdims=True); r = np.linalg.norm(o, axis=3); w = light.axes()[0]; w = w / np.linalg.norm(w); lt = w - z * (z @ w)[..., None]; lt /= np.linalg.norm(lt, axis=3, keepdims=True)
    return (r / r[:, -1:]).ravel(), ((o * lt).sum(3) / np.maximum(r, 1e-6) * np.clip(r / r[:, -1:] * 2, 0, 1)).ravel()


def beads(near, runner=False):
    z = np.load(f"{OUT}/beads.npz"); far = z["far"]; f = [q for q in z["quads"].tolist() if far[q[0]] > near] + [q for q in z["caps"].tolist() if far[q[0]] > near]; k = 19 * 48; f = [q for q in f if (q[0] // k == int(z["runner"])) == runner]; name = "BeadsRun" if runner else "Beads"; me = bpy.data.meshes.new(name); me.from_pydata(z["p"].tolist(), [], f); import parts; me.materials.append(bpy.data.materials.get("BeadWater") or clear_water("BeadWater", .02, .8, True)); me.shade_smooth(); rr, sd = bead_shape(z["p"]); attr(me, "rr", rr); attr(me, "side", sd); attr(me, "hd", z["hd"]); attr(me, "d_breath", breath_offset(z["p"], z["hd"]), "FLOAT_VECTOR"); return hers(put(bpy.data.objects.new(name, me)))


def shirt():
    z = np.load(f"{OUT}/shirt.npz") if os.path.exists(f"{OUT}/shirt.npz") else None
    if z is None: return
    me = bpy.data.meshes.new("Shirt"); V = np.vstack([z["v"], z["cv"]]); p = pose.trunk(V.astype(float)); me.from_pydata(p.tolist(), [], z["f"].tolist() + (z["cf"] + len(z["v"])).tolist()); me.shade_smooth(); attr(me, "hd", np.zeros(len(p))); attr(me, "d_breath", breath_offset(p, np.zeros(len(p))), "FLOAT_VECTOR"); attr(me, "hem", np.concatenate([z["near"], np.full(len(z["cv"]), 9.)])); attr(me, "seam", np.abs(np.abs(V[:, 0]) - (16.4 + .16 * (V[:, 1] + 18)))); attr(me, "damp", np.exp(-(np.hypot(V[:, 0], V[:, 2] + 1) / 12.) ** 4))
    m, n = material("Linen"); tc = n("TexCoord").outputs["Object"]; d = n("Attribute", _attribute_name="damp").outputs["Fac"]; ns = n("TexNoise", tc, Scale=.6, Detail=4).outputs[0]; damp = n.ramp(n.math("ADD", n.math("MULTIPLY", d, .8), n.math("MULTIPLY", ns, .5)), (.62, 0.), (.78, 1.)); wv = [n("TexWave", tc, Scale=6.5, Distortion=1.5, Detail=2, Detail__Scale=2., _bands_direction=k).outputs[1] for k in "XY"]; weave = n.math("ADD", n.math("ADD", *wv), n.math("MULTIPLY", n.ramp(n("Attribute", _attribute_name="hem").outputs["Fac"], (.50, 1.), (.62, 0.)), 2.2)); weave = n.math("ADD", weave, n.math("MULTIPLY", n.ramp(n("Attribute", _attribute_name="seam").outputs["Fac"], (.04, 0.), (.16, 1.)), 2.0))
    col = n.mix(damp, n.mix(n("TexNoise", tc, Scale=2.5, Detail=5).outputs[0], (.775, .69, .59), (.90, .81, .70)), (.47, .425, .36)); b = n("BsdfPrincipled", Roughness=.85, Normal=n("Bump", Height=weave, Strength=.25, Distance=.03).outputs[0]); n.t.links.new(col, b.inputs["Base Color"]); b.inputs["Sheen Weight"].default_value = .25; b.inputs["Sheen Roughness"].default_value = .4
    tr = n("BsdfTranslucent"); n.t.links.new(col, tr.inputs[0]); end(n, n("MixShader", .22, b.outputs[0], tr.outputs[0]).outputs[0]); me.materials.append(m); o = hers(put(bpy.data.objects.new("Shirt", me))); s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = .06; return o


# ---------------------------------------------------------------- the room, the basin, the water
def world_frame():
    """matrix whose y is her world's up, x to the picture's right, z towards us (level)"""
    u = pose.UP; x = np.array([1., 0, 0]); z = np.cross(x, u); return np.stack([x, u, z], 1)


def room():
    W = world_frame(); B = pose.chin(); hit = B - pose.UP * pose.DROP; M = mathutils.Matrix(np.vstack([np.hstack([W, hit[:, None]]), [0, 0, 0, 1]]).tolist()); out = dict(M=M, hit=hit, chin=B)                 # origin where the drop lands
    m, n = material("Plaster"); tc = n("TexCoord").outputs["Object"]; a = n("TexNoise", tc, Scale=.012, Detail=7, Roughness=.62).outputs[0]; b = n("TexNoise", tc, Scale=.09, Detail=8, Roughness=.7).outputs[0]; f = n.math("ADD", n.math("MULTIPLY", a, .7), n.math("MULTIPLY", b, .3)); p = n("BsdfPrincipled", Roughness=.9, Normal=n("Bump", Height=b, Strength=.5, Distance=1.).outputs[0]); wc = n.ramp(f, (.32, (.31, .275, .24)), (.68, (.52, .470, .415))); n.t.links.new(wc, p.inputs["Base Color"])
    sx = n("SeparateXYZ", tc); xs = n.math("ADD", sx.outputs[0], n.math("MULTIPLY", sx.outputs[1], .30)); band = lambda v, a, b, w: n.math("MULTIPLY", n("MapRange", v, a - w, a + w, _interpolation_type="SMOOTHSTEP").outputs[0], n("MapRange", v, b + w, b - w, _interpolation_type="SMOOTHSTEP").outputs[0])      # daylight from the window, very soft, on the wall to the left (wall coordinates, cm)
    cols = n.math("ADD", band(xs, -127, -103, 4.5), band(xs, -97, -73, 4.5)); rows = n.math("ADD", band(sx.outputs[1], -172, -126, 5), band(sx.outputs[1], -119, -73, 5)); pane = n.math("MULTIPLY", cols, rows); far = n("MapRange", sx.outputs[0], 60., -140.).outputs[0]
    n.t.links.new(wc, p.inputs["Emission Color"]); n.t.links.new(n.math("ADD", n.math("MULTIPLY", pane, .16), n.math("MULTIPLY", far, .05)), p.inputs["Emission Strength"]); end(n, p.outputs[0])

    def box(name, c, s, mat, bev=0.):
        x, y, z = np.array(s) / 2; me = bpy.data.meshes.new(name); me.from_pydata([(i * x, j * y, k * z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(mat); o = put(bpy.data.objects.new(name, me)); o.matrix_world = M @ mathutils.Matrix.Translation(c)
        if bev: q = o.modifiers.new("b", "BEVEL"); q.width = bev; q.segments = 3
        return o

    def plain(name, col, rough=.6, metal=0.):
        m, n = material(name); p = n("BsdfPrincipled", Roughness=rough, Metallic=metal); t = n("TexCoord").outputs["Object"]; n.t.links.new(n.mix(n("TexNoise", t, Scale=.15, Detail=6).outputs[0], [c * .7 for c in col], [min(c * 1.3, 1) for c in col]), p.inputs["Base Color"]); end(n, p.outputs[0]); return m
    box("Wall", (0, 60, -235), (900, 420, 10), m); box("SideWall", (260, 60, 0), (10, 420, 500), m); box("Floor", (0, -95, 0), (900, 6, 700), plain("Floor", (.055, .045, .038), .5))
    dark, wood, tow, glass = plain("Door", (.022, .020, .019), .5), plain("Oak", (.10, .058, .032), .55), plain("Towel", (.33, .32, .29), .95), plain("Jar", (.10, .13, .11), .15)
    box("Doorway", (105, 20, -229), (74, 230, 4), dark); box("Frame", (64, 20, -227), (9, 236, 8), plain("Trim", (.20, .19, .175), .6)); box("Shelf", (-88, 33, -217), (92, 3.5, 24), wood, .4)
    for x, y, w, h, q in ((-118, 45, 11, 20, glass), (-103, 41, 13, 12, tow), (-80, 42, 24, 14, tow), (-58, 47, 7, 24, glass)): box("Thing", (x, y, -216), (w, h, w), q, 1.5)
    box("HangTowel", (-20, 24, -224), (34, 62, 4), tow, 1.5)
    # the basin: a wide, hand-cut bowl of dark stone, a little oval
    g = np.random.default_rng(8); na = 220; prof = [(0, -9), (12, -8.6), (20, -7), (25, -4), (27.4, -1), (28.1, 1.0), (28.5, 2.1), (29.0, 2.55), (30.0, 2.7), (31.2, 2.55), (31.9, 2.0), (32.1, .8), (31.6, -3), (29.5, -9), (24, -16), (16, -21), (0, -22)]; cen = (2.0, 0, 19.0); V = []
    an = np.arange(na) / na * 2 * math.pi
    for r, y in prof:
        w = 1 + .010 * np.sin(3 * an + 1) + .007 * np.sin(5 * an + 2) + .004 * np.sin(11 * an); V += [(cen[0] + r * 1.22 * math.cos(a) * k, y + .10 * math.sin(7 * a + r) * (r > 25), cen[2] + r * math.sin(a) * k) for a, k in zip(an, w)]
    F = [(j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i) for j in range(len(prof) - 1) for i in range(na)]; me = bpy.data.meshes.new("Basin"); me.from_pydata(V, [], F); me.shade_smooth(); m, n = material("Stone"); tc = n("TexCoord").outputs["Object"]; a = n("TexNoise", tc, Scale=.35, Detail=9, Roughness=.65).outputs[0]; v = n("TexNoise", tc, Scale=6, Detail=6, Roughness=.7).outputs[0]
    wet = n.ramp(n("TexNoise", tc, Scale=.32, Detail=7, Roughness=.65).outputs[0], (.44, 0.), (.60, 1.)); p = n("BsdfPrincipled", Normal=n("Bump", Height=n.math("ADD", n.math("MULTIPLY", a, .8), n.math("MULTIPLY", v, .25)), Strength=.55, Distance=.25).outputs[0], IOR=1.5); L = n.t.links; L.new(n.mix(wet, n.ramp(a, (.3, (.030, .030, .031)), (.7, (.075, .073, .070))), (.016, .016, .017)), p.inputs["Base Color"]); L.new(n.mix(wet, (.62,) * 3, (.20,) * 3), p.inputs["Roughness"]); L.new(wet, p.inputs["Coat Weight"]); p.inputs["Coat Roughness"].default_value = .06; end(n, p.outputs[0]); me.materials.append(m)
    o = put(bpy.data.objects.new("Basin", me)); o.matrix_world = M; s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
    # the water: height read from a table of real ripples (radius, time since the drop)
    me = bpy.data.meshes.new("Pool"); me.from_pydata([(cen[0] + 29.0 * 1.22 * math.cos(a), 0, cen[2] + 29.0 * math.sin(a)) for a in an], [], [tuple(range(na))[::-1]]); m, n = material("Pool"); tc = n("TexCoord").outputs["Object"]; t = n("Value"); t.name = "since"; L = n.t.links; rr = n("VectorMath", tc, _operation="LENGTH").outputs["Value"]; wob = n("TexNoise", tc, Scale=.10, Detail=1.5).outputs[0]
    uv = n("CombineXYZ", n.math("DIVIDE", rr, 40.), n.math("DIVIDE", t.outputs[0], 4.), 0).outputs[0]; hh = n.math("MULTIPLY", n.math("SUBTRACT", n("TexImage", uv, _image=image(f"{OUT}/rings.png", True), _extension="EXTEND", _interpolation="Cubic").outputs[0], .5), .8); calm = n("TexNoise", tc, Scale=.13, Detail=2, W=0., _noise_dimensions="4D"); calm.name = "calm"
    b = n("Bump", Height=n.math("ADD", hh, n.math("MULTIPLY", calm.outputs[0], .035)), Strength=1.0, Distance=1.0); p = n("BsdfPrincipled", Roughness=.0, IOR=1.333, Normal=b.outputs[0]); p.inputs["Base Color"].default_value = (.010, .012, .012, 1); end(n, p.outputs[0]); me.materials.append(m); o = put(bpy.data.objects.new("Pool", me)); o.matrix_world = M; out["pool"] = m; return out


# ---------------------------------------------------------------- the drop
def clear_water(name, *a):
    m, n = material(name); end(n, calm(n, *a)); return m


def calm(n, rough=0., rim=.25, body=False):
    """water for the eye of the camera; the light on its way to and from the skin goes straight through. Light bent by the drops (caustics) flickered: grey, orange, grey"""
    lp = n("LightPath").outputs; geo = n("NewGeometry").outputs["Backfacing"]; col = {}
    if body:                                                   # what a drop does to the skin under it, painted from its own shape (bead_shape): a little darker, a dark rim, a bright crescent on the side away from the window. As strong as in true glass drawn with 2048 samples: weaker, and the noise filter wipes the small drops out of the first pictures
        rr, sd = (n("Attribute", _attribute_name=k).outputs["Fac"] for k in ("rr", "side")); ss = lambda v, a, b: n("MapRange", v, a, b, _interpolation_type="SMOOTHSTEP").outputs[0]; mu = lambda a, b: n.math("MULTIPLY", a, b)
        col = dict(Color=n.math("ADD", n.math("SUBTRACT", .86, mu(ss(rr, .74, 1.), .42)), mu(mu(ss(rr, .40, .78), ss(rr, .97, .86)), mu(ss(sd, .05, -.85), 1.6))))
    fr = n("Fresnel", 1.8 if body else 1.62).outputs[0]; a = n("MixShader", n.math("MULTIPLY", fr, n.math("SUBTRACT", 1., geo)), n("BsdfGlass", Roughness=0., IOR=1.333, **col).outputs[0], n("BsdfAnisotropic", Roughness=rough).outputs[0]); fa = n("LayerWeight", Blend=.5).outputs["Facing"]; tr = n.math("SUBTRACT", .96, n.math("MULTIPLY", n.math("MULTIPLY", fa, fa), n.math("MULTIPLY", lp["Is Shadow Ray"], rim)))              # the rim of a drop throws a soft shadow
    return n("MixShader", n.math("MAXIMUM", n.math("MAXIMUM", lp["Is Shadow Ray"], lp["Is Diffuse Ray"]), n.math("GREATER_THAN", lp["Transmission Depth"], 4.5)), a.outputs[0], n("BsdfTransparent", Color=tr).outputs[0]).outputs[0]


# the hanging drop by film frame: half width on the skin, half width of the neck, depth of the neck, radius of the belly, whole length, form of the upper part (cm)
HANG = [(-60, 0.23, 0.215, 0.08, 0.215, 0.34, 1.0), (40, 0.28, 0.235, 0.12, 0.25, 0.52, 1.1), (90, 0.3, 0.225, 0.16, 0.27, 0.7, 1.3), (130, 0.315, 0.205, 0.21, 0.288, 0.88, 1.6), (150, 0.315, 0.172, 0.25, 0.296, 0.98, 1.9), (165, 0.31, 0.137, 0.29, 0.302, 1.07, 2.1), (174, 0.3, 0.087, 0.33, 0.305, 1.15, 2.2), (178, 0.29, 0.046, 0.35, 0.306, 1.21, 2.3), (180, 0.285, 0.008, 0.37, 0.307, 1.26, 2.4)]
REST = [(182, .285, .28, 1.7), (185, .28, .17, 1.1), (189, .275, .07, .5), (194, .27, .135, .6), (200, .27, .09, .5), (207, .27, .11, .5)]            # what stays on the chin jumps back: half width, depth, form
FREE = [(181, .20, .92), (184, .15, .7), (188, .07, .35), (192, -.02, 0.), (198, .02, 0.), (205, -.01, 0.), (214, .005, 0.), (226, 0., 0.)]         # the free drop: how far its tip still stands out (cm), how much of a pear
RB, YC = .31, -.95


def drop(R):
    """a drop that hangs under the chin, gets a neck, lets go. Two sheets that share the ring of the neck: the part that stays on the skin and the part that falls. Their own +y is up, the origin lies on the skin"""
    na = 56; an = np.arange(na) / na * 2 * math.pi

    def upper(c, w, d, form, k=18):
        t = np.linspace(0, 1, k); y = np.concatenate([np.linspace(.32, .0, 4)[:-1], -d * t]); r = np.concatenate([c * np.array([1.55, 1.32, 1.12]), w + (c - w) * (1 - t) ** form]); r[-1] = w; return np.stack([r, y], 1)

    def lower(w, d, b, l, pear=1., k=20):
        yc = -(l - b); u = np.linspace(0, 1, k); th = u * math.pi / 2; e = np.stack([w + (b - w) * np.sin(th), yc + (-d - yc) * np.cos(th)], 1); v = u * u * (3 - 2 * u); p = np.stack([w + (b - w) * (.65 * v + .35 * np.sin(th) ** 1.6), -d + (yc + d) * u], 1); lo = np.linspace(0, math.pi / 2, 18)[1:]; lo = np.stack([b * np.cos(lo), yc - b * np.sin(lo)], 1); lo[-1, 0] = .0004; return np.vstack([e + (p - e) * pear, lo])
    mk = lambda q: np.array([(a * math.cos(w), y, a * math.sin(w)) for a, y in q for w in an]); W = mathutils.Matrix(world_frame().tolist()); m = clear_water("DropWater"); out = []
    pairs = ("Rest", [(f, upper(c, w, d, fo)) for f, c, w, d, b, l, fo in HANG] + [(f, upper(c, .0004, d, fo)) for f, c, d, fo in REST]), ("Drop", [(f, lower(w, d, b, l)) for f, c, w, d, b, l, fo in HANG] + [(f, lower(.0004, -(YC + RB + tip), RB - max(tip, 0) * .02, RB - YC, fo)) for f, tip, fo in FREE])
    for name, sh in pairs:
        k = len(sh[0][1]); F = [(j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i) for j in range(k - 1) for i in range(na)]; me = bpy.data.meshes.new(name); me.from_pydata(mk(sh[0][1]).tolist(), [], F); me.materials.append(m); me.shade_smooth(); o = put(bpy.data.objects.new(name, me)); o.shape_key_add(name="Basis")
        for n, (f, q) in enumerate(sh[1:], 1):
            s = o.shape_key_add(name=str(n)); s.data.foreach_set("co", mk(q).ravel())
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = W.to_quaternion(); o.location = R["chin"]; out.append((o, [f for f, q in sh]))
    return out


SPLASH = [(0., "flat"), (.012, "c1"), (.030, "c2"), (.060, "c3"), (.090, "j1"), (.120, "j2"), (.165, "j3"), (.215, "flat")]


def splash(R):
    """the small crown and the jet after it, as shapes of one round sheet; and droplets that fly"""
    na, k = 72, 40; s = np.linspace(0, 1, k); an = np.arange(na) / na * 2 * math.pi; g = np.random.default_rng(12); p = g.random(6) * 6.28; bump = lambda r, c, w: np.exp(-((r - c) / w) ** 2)

    def ring(rad, hgt, lean, wall, dip, teeth):
        """sheet: from the middle (a dip) up a thin wall to a torn rim and down outside"""
        V = np.empty((k, na, 3)); tooth = 1 + teeth * (.55 * np.cos(9 * an + p[0]) + .35 * np.cos(14 * an + p[1]) + .25 * np.cos(5 * an + p[2]))
        for i, q in enumerate(s):
            if q < .4: r, y, m = rad * q / .4, -dip * (1 - (q / .4) ** 2), 0
            elif q < .62: m = (q - .4) / .22; r, y = rad + lean * m ** 1.4, hgt * m
            elif q < .84: m = 1 - (q - .62) / .22; r, y = rad + wall + lean * m ** 1.4, hgt * m
            else: m = 0; r, y = rad + wall + (q - .84) / .16 * 1.2, 0
            V[i] = np.stack([r * np.cos(an) * (1 + .04 * np.cos(3 * an + p[3])), y * (1 + (tooth - 1) * m * m) + .01, r * np.sin(an)], 1)
        return V

    def jet(h, w, foot, bead):
        z = np.empty((k, na, 3))
        for i, q in enumerate(s):
            y = h * (1 - q / .8) if q < .8 else 0; t = min(q / .8, 1); r = (w * (.75 + bead * 1.5 * math.exp(-((t - .10) / .09) ** 2)) * math.sqrt(min(1, t / .05)) + foot * t ** 5) if q < .8 else w * .75 + foot + (q - .8) / .2 * 1.4; z[i] = np.stack([r * np.cos(an), np.full(na, y + .01), r * np.sin(an)], 1)
        return z
    flat = np.stack([np.outer(s * 2.6, np.cos(an)), np.full((k, na), -.06), np.outer(s * 2.6, np.sin(an))], -1); shapes = dict(flat=flat, c1=ring(.42, .42, .22, .06, .22, .12), c2=ring(.80, .78, .34, .05, .42, .26), c3=ring(1.20, .30, .30, .09, .30, .30), j1=jet(.65, .22, .9, 0.), j2=jet(1.75, .13, .55, .5), j3=jet(1.05, .13, .7, .9))
    F = [(j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i) for j in range(k - 1) for i in range(na)]; me = bpy.data.meshes.new("Splash"); me.from_pydata(flat.reshape(-1, 3).tolist(), [], F); m = water_mat("SplashWater"); me.materials.append(m); me.shade_smooth(); o = put(bpy.data.objects.new("Splash", me)); o.matrix_world = R["M"]; o.shape_key_add(name="flat")
    for n, v in shapes.items():
        if n != "flat": o.shape_key_add(name=n).data.foreach_set("co", v.ravel())
    D = []
    for i in range(16):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1); q = bpy.context.object; q.name = f"Fly{i}"; bpy.ops.object.shade_smooth(); q.data.materials.append(m); q.parent = o; a = g.random() * 6.28; v = g.uniform(14, 42); D.append((q, np.array([math.cos(a) * v, g.uniform(45, 105), math.sin(a) * v]), g.uniform(.022, .06), .010 + g.random() * .02))
    return o, D


# ---------------------------------------------------------------- build and move
def build(q):
    S = {}; light.rig(UNIT, 1.8, .42); S["head"] = head(); S["root"], S["eyes"], S["eyec"] = eyes(); S["patch"] = patch(S); wet = hair_mat("Hair", .85, .19, .42, .12); S["hair"] = [curves("head", wet), curves("line", hair_mat("Fine", .84, .3)), curves("side", hair_mat("Side", .84, .3)), curves("tails", wet), curves("strand", hair_mat("Strand", .74, .22, .42, .12)), curves("fly", hair_mat("Fly", .8, .3)), curves("brows", hair_mat("Brow", .80, .32, .55)), curves("lashes", hair_mat("Lash", .95, .25, .2, .1)), curves("down", hair_mat("Down", 0, .35, 0, 0, (.80, .70, .58)), PEEL if S["patch"] else None)]
    S["spray"] = spray(S); S["beads"] = None if S["spray"] else beads(0.); S["shirt"] = shirt(); S["room"] = room(); S["drop"] = drop(S["room"]); S["splash"] = splash(S["room"])
    # light that the water and the linen throw back up: fills the dark rim under the jaw (skin only, the shirt does not block it)
    sk = bpy.data.collections.new("Skin lit"); sk.objects.link(S["head"]); [sk.objects.link(o) for o in (S["patch"]["collection"].all_objects if S["patch"] else [])]; dv = np.array([-.62, -.74, .16]); dv /= np.linalg.norm(dv); l = bpy.data.lights.new("Bounce", "AREA"); l.shape = "DISK"; l.size = 70; l.energy = 1.8 * 8 * math.pi * math.pi * 35 ** 2 * .11; l.color = (1.0, .93, .85); a = put(bpy.data.objects.new("Bounce", l)); a.rotation_mode = "QUATERNION"; a.rotation_quaternion = mathutils.Vector((-dv).tolist()).to_track_quat("-Z", "Y"); a.location = (dv * 72).tolist(); a.light_linking.receiver_collection = sk; a.light_linking.blocker_collection = sk; a.visible_camera = a.visible_glossy = False
    dl = only("Drop lit", (-.62, .30, .72), 90, (20, 25), 3.4); [dl.objects.link(q[0]) for q in S["drop"]]                       # the window in the hanging drop, on the side of the light
    nl = only("Neck lit", (-.80, .10, .42), 90, (5, 62), 2.6); [nl.objects.link(q[0]) for q in S["drop"]]                       # a tall narrow light: draws a line along the neck and the shoulder of the drop
    wl = only("Water lit", (-.62, .42, -.66), 120, (26, 34), .9)              # daylight from behind the water, so that the drop and the splash stand out as in a photograph
    for o in [q[0] for q in S["drop"]] + [S["splash"][0]] + [q[0] for q in S["splash"][1]]: wl.objects.link(o)
    only("Run lit", (-.60, .35, .70), 90, (17, 21), 2.2).objects.link(beads(0., True))            # the drop at the end of the trail looks away from the window
    for me in bpy.data.meshes:
        if me.validate(): print("REPAIRED", me.name)
    return S


def sm(a, b, x):
    return zoom.smooth(a, b, x)


def wander(b, seed, f):
    """slow small wandering, the same in every run"""
    p = np.random.default_rng(seed).random(4) * 6.283; return .5 * math.sin(b * f * 2.1 + p[0]) + .32 * math.sin(b * f * 3.7 + p[1]) + .18 * math.sin(b * f * 7.3 + p[2])


B0 = 2.70
BEATS = sorted(zoom.BEATS + [zoom.B_LUB] + [zoom.B_DUB + .6 + .9 * i for i in range(5)])


def acting(t):
    """all controls at film time t"""
    b = zoom.body(t); a = b - B0; late = a - (zoom.B_DUB - B0); env = lambda x: 1 - math.exp(-(x / .8) ** 2); w = lambda s, f: (wander(b, s, f) - wander(B0, s, f)) * env(a); lift = sm(1.05, 2.15, late)                                       # the head comes up a little after the eyes
    c = dict(turnx=math.radians(.55 * w(1, .8) - 4.5 * lift), turny=math.radians(.6 * w(2, .7) - 7.5 * lift), turnz=math.radians(.35 * w(3, .6) + 1.2 * lift), pivot=1.0 if t > 40 else 0.0)
    br = .5 - .5 * math.cos((b + .55) / 3.9 * 2 * math.pi) if late < 0 else None; b1 = .5 - .5 * math.cos((zoom.B_DUB + .55) / 3.9 * 2 * math.pi)
    if br is None: br = b1 + .50 * sm(.15, 1.5, late) - .55 * sm(1.9, 3.8, late)          # a small breath in as the ring spreads, then she lets it go
    c["breath"] = br; c["pulse"] = sum(math.exp(-((b - x - .10) / .055) ** 2) + .45 * math.exp(-((b - x - .34) / .07) ** 2) for x in BEATS); g = sm(1.0, 1.42, late); c["open"] = max(sm(1.0, 1.5, late), 0) + .05 * w(5, 1.1) * (1 - g); return c, b, g


def gaze(t, S):
    """rotation of each eye (quaternion, before the head's turn): down at the water with small jumps, then to the lens"""
    c, b, g = acting(t); k = [(-9, 0, 0), (.62, 1.1, -.5), (1.28, -.9, .35), (1.83, .5, 1.0), (2.45, -.2, .2), (zoom.B_DUB + .22, .1, -1.6), (3.62, -.4, -.8)]; x = y = 0.
    for i, (t0, gx, gy) in enumerate(k):
        s = sm(t0, t0 + .045, b); x += (gx - x) * s; y += (gy - y) * s
    R = pose.frame()["R"]; dn = R @ pose.rot(math.degrees(0) + 1.5 + x, 27.0 + y * 1.3) @ np.array([0, 0, 1.]); far = dn * 38; mid = S["eyec"].mean(0); turn = mathutils.Euler((c["turnx"], c["turny"], c["turnz"])).to_matrix(); piv = mathutils.Vector(pose.pivot().tolist()) * c["pivot"]; cam = mathutils.Vector((0, 0, zoom.distance(t) * 100)); cam = turn.inverted() @ (cam - piv) + piv; q = []
    for e in S["eyec"]:
        a = mathutils.Vector((mid + far - e).tolist()).normalized(); z = (cam - mathutils.Vector(e.tolist())).normalized(); d = a.lerp(z, g).normalized() if 0 < g < 1 else (z if g >= 1 else a); u = mathutils.Vector((R @ np.array([0, 1., 0])).tolist()); r = u.cross(d).normalized(); u = d.cross(r); q.append(mathutils.Matrix((r, u, d)).transposed().to_quaternion())
    return q


def animate(S, f0, f1):
    F = list(range(f0 - 1, f1 + 2)); T = [max(f, 0) / 60 for f in F]; A = [acting(t) for t in T]; tr = follow(); K = look.keys
    for c in CTL: K(tr, f'nodes["{c}"].outputs[0].default_value', F[0], [a[0][c] for a in A])
    r = S["root"]; K(r, "rotation_euler", F[0], [[a[0][k] for k in ("turnx", "turny", "turnz")] for a in A]); P = mathutils.Vector(pose.pivot().tolist()); loc = []
    for a in A:
        p = P * a[0]["pivot"]; loc.append(p - mathutils.Euler([a[0][k] for k in ("turnx", "turny", "turnz")]).to_matrix() @ p)
    K(r, "location", F[0], [list(x) for x in loc]); G = [gaze(t, S) for t in T]
    for i, e in enumerate(S["eyes"]):
        rows = []
        for g in G:
            q = g[i]
            if rows and mathutils.Quaternion(rows[-1]).dot(q) < 0: q = -q
            rows.append(list(q))
        K(e, "rotation_quaternion", F[0], rows)
    cheek_patch(S, F, T)
    # drop and water
    R = S["room"]; up = pose.UP; pos, stay, since = [], [], []; hw = float(pose.weight(np.array([[0, -7.3, 7.5]]))[0]); h0 = pose.hold(); at = h0 - R["chin"]; lift = at @ up; at = at - up * lift
    v0 = pose.she()[:9409]; slack = (pose.she(pose_open())[:9409] - v0)[np.argmin(np.linalg.norm(v0 - h0, axis=1))]            # her chin sinks a little when her face opens
    wob, sway = [], []                                         # the hanging drop trembles, more with every heartbeat and the heavier it gets
    for t in T:
        b = zoom.body(t); x = b - zoom.B_LUB; h = sum((0. if b < q else math.exp(-(b - q) / .28) * min((b - q) / .03, 1)) for q in BEATS if q < zoom.B_LUB); e = (.35 + .65 * sm(-1.8, -.2, x)) * (1. if x < 0 else math.exp(-x / .006)); wob.append(e * (.020 * math.sin(b * 6.283 * 6.1) * (.3 + h) + .008 * math.sin(b * 6.283 * 3.3 + 1))); sway.append(e * (.030 * math.sin(b * 6.283 * 4.7 + 2) * (.3 + h) + .012 * math.sin(b * 6.283 * 2.1)))

    def turned(t, p, w):
        """a point on her skin after the turn of her head, round the same pivot as the head itself"""
        a = acting(t)[0]; c = np.array(pose.pivot(), float) * a["pivot"]; return p * (1 - w) + w * (np.array(mathutils.Euler([a[q] for q in ("turnx", "turny", "turnz")]).to_matrix() @ mathutils.Vector((p - c).tolist())) + c)
    for t in T:
        b = zoom.body(t); x = b - zoom.B_LUB; early = t < 40; stay.append(turned(t, h0 + slack * acting(t)[0]["open"], hw).tolist())          # what hangs, and later the film that stays, moves with the skin
        if x < 0: pos.append(stay[-1])
        else:
            u = sm(0, .15, x); fall = .5 * 981 * x * x + 62 * x * math.exp(-(x / .06) ** 2); go = turned(3., h0, hw) - h0 if early else 0.; pos.append((go + R["chin"] + at * (1 - u) + up * (lift * (1 - u) - fall) if b < zoom.B_DUB else R["hit"] - up * 3).tolist())
        since.append(max(0., b - zoom.B_DUB) if b >= zoom.B_DUB else 3.9)
    q0 = mathutils.Matrix(world_frame().tolist()).to_quaternion(); rot = [list(q0 @ mathutils.Euler((.9 * w, 0, 1.3 * v)).to_quaternion()) for w, v in zip(wob, sway)]; big = [[1 - .5 * w, 1 + w, 1 - .5 * w] for w in wob]
    for (o, at_), where in zip(S["drop"], (stay, pos)):
        K(o, "location", F[0], where); K(o, "scale", F[0], big); K(o, "rotation_quaternion", F[0], rot); kb = o.data.shape_keys; fr = [t * 60 if t < 40 else 999. for t in T]
        for n in range(1, len(at_)): K(kb, f'key_blocks["{n}"].value', F[0], [float(np.interp(f, at_, np.eye(len(at_))[n])) for f in fr])
    o, D = S["splash"]; kb = o.data.shape_keys; late = [zoom.body(t) - zoom.B_DUB for t in T]
    for n in ("c1", "c2", "c3", "j1", "j2", "j3"):
        w = []
        for a in late:
            v = 0.
            for (t0, n0), (t1, n1) in zip(SPLASH, SPLASH[1:]):
                if t0 <= a < t1: u = (a - t0) / (t1 - t0); v = u if n1 == n else 1 - u if n0 == n else 0.
            w.append(v)
        K(kb, f'key_blocks["{n}"].value', F[0], w)
    for q, v, r, t0 in D:
        pp, zz = [], []
        for a in late:
            x = a - t0; h = v[1] * x - 490 * x * x; on = x > 0 and h > -.1; pp.append([v[0] * x, h, v[2] * x] if on else [0, -4, 0]); zz.append([r if on else .001] * 3)
        K(q, "location", F[0], pp); K(q, "scale", F[0], zz)
    pm = R["pool"].node_tree; K(pm, 'nodes["since"].outputs[0].default_value', F[0], since); K(pm, 'nodes["calm"].inputs[1].default_value', F[0], [zoom.body(t) * .35 for t in T])


def near(t):
    """0: the calm water of the wide pictures, 1: the true glass of the close-up. Changes between 0.80 and 0.21 m, pictures 217 to 250"""
    return sm(.80, .21, zoom.distance(t))


def cheek_patch(S, F, T):
    """the patch as in skin/scene.py, so that both pictures of the soft change are equal"""
    Q = S["patch"]; s = bpy.context.scene; c = s.cycles
    c.caustics_refractive = True; c.blur_glossy = .05; c.sample_clamp_indirect = 12                                    # always: without light through them the drops on the skin turn black
    if not Q: return
    K = look.keys; K(Q["depth"], 'nodes["Tone"].outputs[0].default_value', F[0], [Q["code"].tone(t) for t in T]); K(Q["ripple"], 'nodes["Time"].outputs[0].default_value', F[0], [t * .55 for t in T]); W = np.array([Q["code"].slide_weights(t) for t in T]); kb = Q["pair"].data.shape_keys
    for i in range(W.shape[1]): K(kb, f'key_blocks["{i + 1}"].value', F[0], W[:, i])
    K(Q["near"], 'nodes["near"].outputs[0].default_value', F[0], [near(t) for t in T])
    for k, v in zip(Q["clocks"], (.22, .5)): K(k.id_data, 'nodes["Clock"].outputs[0].default_value', F[0], [t * v for t in T])


def exposure(t):
    return 1.0
