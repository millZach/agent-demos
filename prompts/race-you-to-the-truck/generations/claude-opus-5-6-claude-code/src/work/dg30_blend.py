"""dg30_blend.py: puts skin, coat and parts together -> lib/dg30.blend (loaded by dg30.py)"""
import bpy, numpy as np, time, sys, math
T0 = time.time(); W_ = "/root/collie/cache/dg30_source/work/"; OUT = "/root/collie/cache/dg30_source/lib/dg30.blend"; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = bpy.data.collections.new("dg30 dog"); sc.collection.children.link(col)
S, H, P, B = [np.load(W_ + f) for f in ("dg30_skin_h.npz", "dg30_coat_h.npz", "dg30_parts_h.npz", "dg30_bones.npz")]; BN = [str(b) for b in B["bones"]]; Q0 = B["Q"][int(B["i0"])]
def obj(name, data): o = bpy.data.objects.new(name, data); col.objects.link(o); return o
root = obj("dg30 root", None); clock = obj("dg30 clock", None); clock.parent = root; eye = obj("dg30 eye", None); eye.parent = root; eye.location = (0, 0, 1000)
ad = bpy.data.armatures.new("dg30 bones"); arm = obj("dg30 bones", ad); arm.parent = root; bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
for b, q in zip(BN, Q0): e = ad.edit_bones.new(b); e.head = q; e.tail = q + np.array([0, .05, 0]); e.roll = 0
bpy.ops.object.mode_set(mode="OBJECT"); assert max(np.abs(np.array(b.matrix_local)[:3, :3] - np.eye(3)).max() for b in ad.bones) < 1e-5
for b in arm.pose.bones: b.rotation_mode = "QUATERNION"
def wind(name, curves):
    """waves that run backwards through hair, ears, tongue and cloth; the clock object carries the two phases"""
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = g.nodes.new, g.links.new; gi, go = N("NodeGroupInput"), N("NodeGroupOutput"); oi = N("GeometryNodeObjectInfo"); oi.inputs[0].default_value = clock; oi.transform_space = "RELATIVE"; sx = N("ShaderNodeSeparateXYZ"); L(oi.outputs["Location"], sx.inputs[0])
    def at(n, t): a = N("GeometryNodeInputNamedAttribute"); a.data_type = t; a.inputs["Name"].default_value = n; return a.outputs["Attribute"]
    def ma(op, a, b):
        m = N("ShaderNodeMath"); m.operation = op
        for i, q in enumerate((a, b)):
            if q is None: continue
            if isinstance(q, (int, float)): m.inputs[i].default_value = q
            else: L(q, m.inputs[i])
        return m.outputs[0]
    fac = at("fac", "FLOAT"); tot = None
    for e, p, ph, lag in (("E1", "p1", sx.outputs[0], 34.0), ("E2", "p2", sx.outputs[1], 60.0)):
        s = ma("SINE", ma("SUBTRACT", ma("ADD", ph, at(p, "FLOAT")), ma("MULTIPLY", fac, lag if curves else 0.0)), None); v = N("ShaderNodeVectorMath"); v.operation = "SCALE"; L(at(e, "FLOAT_VECTOR"), v.inputs[0]); L(ma("MULTIPLY", s, ma("MULTIPLY", fac, 1.0 if not curves else 1.25)), v.inputs["Scale"])
        if tot is None: tot = v.outputs[0]
        else: q = N("ShaderNodeVectorMath"); L(tot, q.inputs[0]); L(v.outputs[0], q.inputs[1]); tot = q.outputs[0]
    sp = N("GeometryNodeSetPosition"); L(gi.outputs[0], sp.inputs["Geometry"]); L(tot, sp.inputs["Offset"]); last = sp.outputs[0]
    if curves: d = N("GeometryNodeDeformCurvesOnSurface"); L(last, d.inputs[0]); last = d.outputs[0]
    if curves and name == "dg30 wind hair":
        oe = N("GeometryNodeObjectInfo"); oe.inputs[0].default_value = eye; oe.transform_space = "RELATIVE"; ps = N("GeometryNodeInputPosition"); dv = N("ShaderNodeVectorMath"); dv.operation = "DISTANCE"; L(ps.outputs[0], dv.inputs[0]); L(oe.outputs["Location"], dv.inputs[1]); sg_ = at("sgl", "FLOAT"); lo_, wi_ = ma("ADD", ma("MULTIPLY", sg_, .245), .015), ma("ADD", ma("MULTIPLY", sg_, .075), .015)
        q_ = N("ShaderNodeMath"); q_.operation = "DIVIDE"; q_.use_clamp = True; L(ma("SUBTRACT", dv.outputs["Value"], lo_), q_.inputs[0]); L(wi_, q_.inputs[1]); sr = N("GeometryNodeSetCurveRadius"); L(last, sr.inputs[0]); L(ma("MULTIPLY", at("radius", "FLOAT"), q_.outputs[0]), sr.inputs["Radius"]); last = sr.outputs[0]
    L(last, go.inputs[0]); return g
def attr(me, n, t, dom, a): x = me.attributes.new(n, t, dom); x.data.foreach_set({"FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT2": "vector", "FLOAT_COLOR": "color"}[t], np.ascontiguousarray(a, np.float32).ravel())
rgba = lambda c: np.c_[c, np.ones(len(c), np.float32)]
def mesh(name, v, f, w, mats, extra):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.update(calc_edges=True)
    for m in mats: me.materials.append(m)
    attr(me, "rest_position", "FLOAT_VECTOR", "POINT", v)
    for n, (t, a) in extra.items(): attr(me, n, t, "POINT", a)
    o = obj(name, me); o.parent = root; w = np.where(w < .012, 0, w); w = w / w.sum(1, keepdims=True); q = np.round(w * 50).astype(int)
    for i, b in enumerate(BN):
        if q[:, i].max() == 0: continue
        g = o.vertex_groups.new(name=b)
        for lv in np.unique(q[:, i]):
            if lv: g.add(np.where(q[:, i] == lv)[0].tolist(), float(lv / 50), "REPLACE")
    return o
def rig(o, g):
    m = o.modifiers.new("wind", "NODES"); m.node_group = g; a = o.modifiers.new("bones", "ARMATURE"); a.object = arm; a.use_deform_preserve_volume = False
def mat(name): m = bpy.data.materials.new("dg30 " + name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes["Principled BSDF"], nt.nodes.new, nt.links.new
def attn(N, n): a = N("ShaderNodeAttribute"); a.attribute_name = n; return a
def bump(nt, b, scale, dist, kind="ShaderNodeTexNoise", strength=1.0): N, L = nt.nodes.new, nt.links.new; c = attn(N, "rest_position"); t = N(kind); t.inputs["Scale"].default_value = scale; L(c.outputs["Vector"], t.inputs["Vector"]); q = N("ShaderNodeBump"); q.inputs["Distance"].default_value = dist; q.inputs["Strength"].default_value = strength; L(t.outputs[0], q.inputs["Height"]); L(q.outputs[0], b.inputs["Normal"]); return t
# ---- materials
mskin, nt, b, N, L = mat("skin"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); mr = N("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = .85; mr.inputs["To Max"].default_value = .20; L(attn(N, "wet").outputs["Fac"], mr.inputs["Value"]); L(mr.outputs[0], b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = .16; bump(nt, b, 900, .0004)
mhair = bpy.data.materials.new("dg30 hair"); mhair.use_nodes = True; nt = mhair.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; h = N("ShaderNodeBsdfHairPrincipled"); h.model = "CHIANG"; h.parametrization = "COLOR"; L(attn(N, "col").outputs["Color"], h.inputs["Color"]); L(attn(N, "rgh").outputs["Fac"], h.inputs["Roughness"]); h.inputs["Radial Roughness"].default_value = .24; h.inputs["Coat"].default_value = 0.0; h.inputs["Random Roughness"].default_value = .35; L(attn(N, "ior").outputs["Fac"], h.inputs["IOR"]); h.inputs["Offset"].default_value = math.radians(2.5); o_ = N("ShaderNodeOutputMaterial"); L(h.outputs[0], o_.inputs[0])
meye, nt, b, N, L = mat("eye"); u = attn(N, "u").outputs["Fac"]; r = N("ShaderNodeValToRGB"); ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 26; ns.inputs["Detail"].default_value = 3; cx = N("ShaderNodeCombineXYZ"); sp = N("ShaderNodeSeparateColor"); L(attn(N, "col").outputs["Color"], sp.inputs[0]); L(sp.outputs[0], cx.inputs[0]); mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .12; L(u, mu.inputs[0]); L(mu.outputs[0], cx.inputs[1]); L(cx.outputs[0], ns.inputs["Vector"]); ad_ = N("ShaderNodeMath"); ad_.operation = "MULTIPLY_ADD"; ad_.inputs[1].default_value = 1 / 1.2; ad_.inputs[2].default_value = 0; L(u, ad_.inputs[0]); L(ad_.outputs[0], r.inputs[0]); cr = r.color_ramp; cr.interpolation = "LINEAR"
for i, (p, c) in enumerate(((0, (.002, .002, .002)), (.300, (.002, .002, .002)), (.330, (.016, .008, .004)), (.45, (.040, .019, .0075)), (.52, (.024, .012, .005)), (.575, (.006, .004, .003)), (.68, (.011, .009, .008)), (1, (.02, .014, .014)))): e = cr.elements[i] if i < 2 else cr.elements.new(p); e.position = p; e.color = (*c, 1)
mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = .7; L(r.outputs[0], mx.inputs[6]); gr = N("ShaderNodeValToRGB"); gr.color_ramp.elements[0].position = .35; gr.color_ramp.elements[0].color = (.35, .30, .25, 1); gr.color_ramp.elements[1].position = .65; gr.color_ramp.elements[1].color = (1.3, 1.25, 1.1, 1); L(ns.outputs[0], gr.inputs[0]); L(gr.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .5; b.inputs["Specular IOR Level"].default_value = 0; b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .008; b.inputs["Coat IOR"].default_value = 1.42
def tex(kind, sc_, **k):
    t = N(kind); t.inputs["Scale"].default_value = sc_; L(rp, t.inputs["Vector"])
    for a_, v_ in k.items(): t.inputs[a_].default_value = v_
    return t.outputs[0]
def rng_(x, a0, a1, b0, b1): m = N("ShaderNodeMapRange"); L(x, m.inputs["Value"]); [m.inputs[n_].default_value.__class__ and setattr(m.inputs[n_], "default_value", v_) for n_, v_ in (("From Min", a0), ("From Max", a1), ("To Min", b0), ("To Max", b1))]; return m.outputs[0]
mnose, nt, b, N, L = mat("nose"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = .15; rp = attn(N, "rest_position").outputs["Vector"]; r0 = rng_(tex("ShaderNodeTexNoise", 260, Detail=3), .35, .65, .46, .60); mm = N("ShaderNodeMix"); L(attn(N, "u").outputs["Fac"], mm.inputs[0]); L(r0, mm.inputs[2]); mm.inputs[3].default_value = .26; L(mm.outputs[0], b.inputs["Roughness"])
ve = N("ShaderNodeTexVoronoi"); ve.feature = "DISTANCE_TO_EDGE"; ve.inputs["Scale"].default_value = 1180; L(rp, ve.inputs["Vector"]); hh = rng_(ve.outputs[0], 0, .30, 0, 1); b1 = N("ShaderNodeBump"); b1.inputs["Distance"].default_value = .00030; b1.inputs["Strength"].default_value = 1; L(hh, b1.inputs["Height"]); b2 = N("ShaderNodeBump"); b2.inputs["Distance"].default_value = .0004; b2.inputs["Strength"].default_value = .5; L(tex("ShaderNodeTexNoise", 2600, Detail=3), b2.inputs["Height"]); L(b1.outputs[0], b2.inputs["Normal"]); L(b2.outputs[0], b.inputs["Normal"])
mton, nt, b, N, L = mat("tongue"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); b.inputs["Subsurface Weight"].default_value = .45; b.inputs["Subsurface Radius"].default_value = (.0032, .0014, .0012); b.inputs["Subsurface Scale"].default_value = 1; b.inputs["Specular IOR Level"].default_value = .55; rp = attn(N, "rest_position").outputs["Vector"]
L(rng_(tex("ShaderNodeTexNoise", 330, Detail=3), .36, .64, .20, .42), b.inputs["Roughness"]); pp = N("ShaderNodeMath"); pp.operation = "MULTIPLY"; L(tex("ShaderNodeTexVoronoi", 2300), pp.inputs[0]); L(attn(N, "u").outputs["Fac"], pp.inputs[1]); b1 = N("ShaderNodeBump"); b1.inputs["Distance"].default_value = .00016; L(pp.outputs[0], b1.inputs["Height"]); b2 = N("ShaderNodeBump"); b2.inputs["Distance"].default_value = .0009; b2.inputs["Strength"].default_value = .6; L(tex("ShaderNodeTexNoise", 420, Detail=4), b2.inputs["Height"]); L(b1.outputs[0], b2.inputs["Normal"]); L(b2.outputs[0], b.inputs["Normal"])
mth, nt, b, N, L = mat("tooth"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); b.inputs["Subsurface Weight"].default_value = .25; b.inputs["Subsurface Radius"].default_value = (.0016, .0012, .0008); b.inputs["Subsurface Scale"].default_value = 1; rp = attn(N, "rest_position").outputs["Vector"]; L(rng_(tex("ShaderNodeTexNoise", 500, Detail=2), .35, .65, .15, .27), b.inputs["Roughness"]); bump(nt, b, 700, .00010)
mgum, nt, b, N, L = mat("gum"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); b.inputs["Subsurface Weight"].default_value = .25; b.inputs["Subsurface Radius"].default_value = (.0024, .0009, .0007); b.inputs["Subsurface Scale"].default_value = 1; rp = attn(N, "rest_position").outputs["Vector"]; L(rng_(tex("ShaderNodeTexNoise", 420, Detail=3), .35, .65, .14, .34), b.inputs["Roughness"]); bump(nt, b, 520, .0004)
mlip, nt, b, N, L = mat("lip"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); rp = attn(N, "rest_position").outputs["Vector"]; L(rng_(tex("ShaderNodeTexNoise", 300, Detail=3), .35, .65, .24, .46), b.inputs["Roughness"]); bump(nt, b, 800, .0005)
mcl, nt, b, N, L = mat("claw"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .42; bump(nt, b, 500, .0002)
mclo, nt, b, N, L = mat("cloth"); L(attn(N, "col").outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .82; b.inputs["Specular IOR Level"].default_value = .25; b.inputs["Sheen Weight"].default_value = .25; b.inputs["Sheen Roughness"].default_value = .5; bump(nt, b, 260, .0012)
# ---- skin
gm, gc = wind("dg30 wind mesh", False), wind("dg30 wind hair", True); V, F = S["V"], S["F"]; skin = mesh("dg30 skin", V, F, S["W"], [mskin], dict(fac=("FLOAT", H["vfac"]), E1=("FLOAT_VECTOR", H["vE1"]), E2=("FLOAT_VECTOR", H["vE2"]), p1=("FLOAT", H["vp1"]), p2=("FLOAT", H["vp2"]), wet=("FLOAT", H["vwet"]), col=("FLOAT_COLOR", rgba(H["vcol"])))); n = len(F); g = int(math.ceil(math.sqrt(n))); I = np.arange(n); c0 = np.stack([I % g, I // g], 1) / g; tri = np.array([[.12, .12], [.88, .12], [.12, .88]]) / g; uv = (c0[:, None] + tri[None]).astype(np.float32); lay = skin.data.uv_layers.new(name="uv"); lay.data.foreach_set("uv", uv.ravel()); rig(skin, gm)
parts = mesh("dg30 parts", P["V"], P["F"], P["W"], [meye, mnose, mton, mth, mcl, mclo, mgum, mlip], dict(fac=("FLOAT", P["fac"]), E1=("FLOAT_VECTOR", P["E1"]), E2=("FLOAT_VECTOR", P["E2"]), p1=("FLOAT", P["p1"]), p2=("FLOAT", P["p2"]), u=("FLOAT", P["u"]), col=("FLOAT_COLOR", rgba(P["col"])))); parts.data.polygons.foreach_set("material_index", P["M"].astype(np.int32)); rig(parts, gm)
# ---- hair
cu = bpy.data.hair_curves.new("dg30 hair"); cu.add_curves(H["cnt"].tolist()); cu.attributes["position"].data.foreach_set("vector", H["pts"].ravel()); cnt = H["cnt"]; t = np.concatenate([np.tile(np.linspace(0, 1, c), (cnt == c).sum()) for c in (4, 6, 9)]); rad = np.repeat(H["rad"], cnt) * (1 - .78 * t ** 2.2); attr(cu, "radius", "FLOAT", "POINT", rad) if "radius" not in cu.attributes else cu.attributes["radius"].data.foreach_set("value", rad.astype(np.float32))
attr(cu, "fac", "FLOAT", "POINT", H["fac"]); attr(cu, "E1", "FLOAT_VECTOR", "CURVE", H["E1"]); attr(cu, "E2", "FLOAT_VECTOR", "CURVE", H["E2"]); attr(cu, "p1", "FLOAT", "CURVE", H["p1"]); attr(cu, "p2", "FLOAT", "CURVE", H["p2"]); attr(cu, "col", "FLOAT_COLOR", "CURVE", rgba(H["col"])); attr(cu, "rgh", "FLOAT", "CURVE", H["rgh"]); attr(cu, "ior", "FLOAT", "CURVE", H["ior"]); attr(cu, "sgl", "FLOAT", "CURVE", H["sgl"]); attr(cu, "surface_uv_coordinate", "FLOAT2", "CURVE", np.einsum("nk,nki->ni", (H["bc"] + .003) / (H["bc"] + .003).sum(1, keepdims=True), uv[H["tri"]])); cu.materials.append(mhair); hair = obj("dg30 hair", cu); hair.parent = root; cu.surface = skin; cu.surface_uv_map = "uv"; m = hair.modifiers.new("wind", "NODES"); m.node_group = gc
for o in (skin, parts, hair): o["dg30"] = 1
import os; bpy.data.libraries.write(OUT + ".new", {col}, fake_user=False, compress=True); os.replace(OUT + ".new", OUT); print("BLEND %.0f MB, %.0f s" % (os.path.getsize(OUT) / 1e6, time.time() - T0), flush=True)
