"""Puts one baked person into a .blend: one mesh with 16 phases as shape keys, hair as real curves that a small node group moves the same way.
  bash folk/bl fasset.py -- ama_jump yara_lift+lumi_held ...   -> assets/folk_<first>.blend with collection and object folk_<first>  (a + b = both in one object)"""
import sys, os, math; sys.path[:0] = ["/root/work/wideopen/folk"]
import bpy
import numpy as np
import fmats as mats
from fmats import Nodes
from looks import WEAR, HAIR
from cloths_size import SIZE
HERE = "/root/work/wideopen"; NP = 16; THIN = float(os.environ.get("THIN", .60))      # share of our own strands that go into the file (thicker instead): `time` has little memory


def image(name, data=False):
    im = bpy.data.images.get("folk_" + name) or bpy.data.images.load(f"{HERE}/folk/tex/{name}.png"); im.name = "folk_" + name; im.colorspace_settings.name = "Non-Color" if data else "sRGB"; im.pack(); return im


def tex(s, im, vec):
    n = s.t.nodes.new("ShaderNodeTexImage"); n.image = im; s.t.links.new(vec, n.inputs[0]); return n.outputs[0]


def shine(s, col, rough, normal=None, **k):
    p = s("ShaderNodeBsdfPrincipled", _out=None, Base_Color=col, Roughness=rough, **k); p.name = "Principled BSDF"
    if normal:
        s.t.links.new(normal, p.inputs["Normal"])
    return p.outputs[0]


SSS = dict(Subsurface_Weight=.45, Subsurface_Radius=(1., .36, .20), Subsurface_Scale=.0045, Specular_IOR_Level=.36, Coat_Weight=.04, Coat_Roughness=.35)


def skin_mats(who):
    s = Nodes(f"folk_{who}_skin"); r = s.attr("rest", "Vector"); b = s.noise(r, 190., 3.); c = s.noise(r, 40., 2.); a = s.end(shine(s, s.attr("Cd"), s.ramp(c, .3, .7, .46, .62), s("ShaderNodeBump", Strength=.25, Distance=.0008, Height=b), **SSS))
    s = Nodes(f"folk_{who}_face"); uv = s("ShaderNodeUVMap", _set=dict(uv_map="uv")); m = s("ShaderNodeSeparateColor", _out=None, Color=tex(s, image(who + "_mask", True), uv)); b = s.end(shine(s, tex(s, image(who + "_colour"), uv), s.math("MAXIMUM", m.outputs[0], .42), s("ShaderNodeBump", Strength=.9, Distance={"us75": .0030, "opa": .0030, "rosa": .0020}.get(who, .0012), Height=tex(s, image(who + "_relief", True), uv)), **SSS)); return a, b


def cloth_mat(who, g):
    """thin cloth: threads, and the sun shines through"""
    s = Nodes(f"folk_{who}_{g}"); uv = s("ShaderNodeUVMap", _set=dict(uv_map="uv")); r = s.attr("rest", "Vector"); col = tex(s, image(f"{who}_{g}"), uv); fine = s.noise(r, 330., 2., .7); mid = s.noise(r, 32., 3., .6); bump = s("ShaderNodeBump", Strength=.4, Distance=.0022, Height=s.math("ADD", s.math("MULTIPLY", fine, .35), mid)); p = s("ShaderNodeBsdfPrincipled", _out=None, Base_Color=col, Roughness=.82, Normal=bump, Sheen_Weight=.15, Sheen_Roughness=.4, Specular_IOR_Level=.25)
    t = s("ShaderNodeBsdfTranslucent", Color=s.mix(col, (1., .97, .90), .15), Normal=bump); m = s.t.nodes.new("ShaderNodeMixShader"); m.inputs[0].default_value = WEAR[who].get("thin", .34); s.t.links.new(p.outputs[0], m.inputs[1]); s.t.links.new(t, m.inputs[2]); return s.end(m.outputs[0])


def hair_mat(who):
    s = Nodes(f"folk_{who}_hair"); t = s.attr("tone", "Fac"); c = HAIR[who]["col"]; col = s.mix(tuple(.55 * x for x in c), tuple(min(1., 1.75 * x + .003) for x in c), s.ramp(t, -.6, .6)); b = s("ShaderNodeBsdfHairPrincipled", _out=None, _set=dict(parametrization="COLOR"), Color=col, Roughness=.42, Radial_Roughness=.6, IOR=1.45); return s.end(b.outputs[0])


def group():
    """place = sum over the 16 phases of (weight k * attribute p<k>)"""
    name = "folk_swing"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); I = g.interface; I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for k in range(NP):
        q = I.new_socket(f"w{k}", in_out="INPUT", socket_type="NodeSocketFloat"); q.default_value = 1. if k == 0 else 0.
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N, L = g.nodes, g.links; i, o, sp = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("GeometryNodeSetPosition"); last = None
    for k in range(NP):
        a = N.new("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT_VECTOR"; a.inputs["Name"].default_value = f"p{k}"; m = N.new("ShaderNodeVectorMath"); m.operation = "MULTIPLY_ADD"; L.new(a.outputs[0], m.inputs[0]); L.new(i.outputs[f"w{k}"], m.inputs[1])
        if last:
            L.new(last, m.inputs[2])
        last = m.outputs[0]
    L.new(i.outputs["Geometry"], sp.inputs["Geometry"]); L.new(last, sp.inputs["Position"]); L.new(sp.outputs[0], o.inputs[0]); return g


def build(names):
    first = "folk_" + names.split("+")[0]; V, F, K, UV, CD, RE, AN, M, S, R, T, SZ, HM, n = [], [], [], [], [], [], [], [], [], [], [], [], [], 0; hairs = []; scale = None
    for nm in names.split("+"):
        who = nm.split("_")[0]; D = np.load(f"{HERE}/folk/cache/{nm}.npz"); base = len(M); a, b = skin_mats(who); M += [a, b, mats.eye(f"folk_{who}_eye", tuple(D["iris"])), mats.plain(f"folk_{who}_teeth", (.66, .60, .50), .25, .1, .3), mats.plain(f"folk_{who}_mouth", (.36, .10, .085), .3, .2, .4)] + [cloth_mat(who, str(g)) for g in D["cloths"]]

        def put(v, f, m, uv=None, cd=None, rest=None, ang=None):
            nonlocal n
            f = np.asarray(f); k = v.shape[1]; V.append(v); F.append(f + n); K.append(np.zeros(len(f), int) + m + base); UV.append(np.zeros((len(f), 4, 2), np.float32) if uv is None else uv); CD.append(np.full((k, 3), .5, np.float32) if cd is None else cd); RE.append(np.zeros((k, 3), np.float32) if rest is None else rest); AN.append(np.zeros(k, np.float32) if ang is None else ang); n += k
        put(D["skin_v"], D["skin_f"], 0, cd=D["skin_c"], rest=D["skin_rest"]); put(D["head_v"], D["head_f"], 1, uv=D["head_uv"]); e = D["eye_o"]; put(D["eye_v"], D["eye_f"], 2, rest=e / 1000, ang=np.degrees(np.arctan2(np.hypot(e[:, 0], e[:, 2]), e[:, 1]))); tk = D["teeth_k"][D["teeth_f"][:, 0]]; put(D["teeth_v"], D["teeth_f"], 3 + (tk > .5))
        for i, g in enumerate(D["cloths"]):
            g = str(g); f = D[f"c_{g}_f"]; r = D[f"c_{g}_rest"]; W, H = SIZE[g]; z = r[:, 2] - r[:, 2].min(); kid = {"beni": 1.5, "mila": 1.25, "lumi": 1.6, "us6": 1.4, "us14": 1.05}.get(who, 1.)
            if g in ("dress", "skirt"):
                q = (np.arctan2(r[:, 0], r[:, 1]) / (2 * np.pi) + .5)[f]; q = np.where(q - q[:, :1] > .5, q - 1, np.where(q - q[:, :1] < -.5, q + 1, q)); up = r[:, 2] > r[:, 2].min() + .62 * z.max() if g == "dress" else z < -1; uu = q
            elif g == "sash":
                uu = (r[:, 1][f] / W); z = np.abs(z - z.max())
            else:
                uu = (r[:, 0][f] / W + .5) * kid
            put(D[f"c_{g}_v"], f, 5 + i, uv=np.stack([uu, np.minimum(z[f] / H * kid, .985)], -1).astype(np.float32), rest=r)
        keep = lambda q: slice(0, int(D[f"h_{q}_r"].shape[0] * (THIN if who.startswith("us") and q == "hair" else 1))); hairs.append((who, [(D[f"h_{q}_v"][:, keep(q)], D[f"h_{q}_r"][keep(q)] * (THIN ** -.5 if who.startswith("us") and q == "hair" else 1), D[f"h_{q}_t"][keep(q)]) for q in D["hairs"]]))
    V, F, K, UV, CD, RE, AN = np.concatenate(V, 1), np.concatenate(F), np.concatenate(K), np.concatenate(UV), np.concatenate(CD), np.concatenate(RE), np.concatenate(AN); C = bpy.data.collections.new(first); bpy.context.scene.collection.children.link(C)
    o = mats.mesh(first, V[0], F, dict(rest=RE, Cd=CD, ang=AN), M, K); l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", UV.astype(np.float32).ravel()); C.objects.link(o); o.shape_key_add(name="Basis"); o["folk"] = 1
    for k in range(NP):
        s = o.shape_key_add(name=f"p{k}"); s.slider_min, s.slider_max = -1, 2; s.data.foreach_set("co", V[k].astype(np.float32).ravel()); s.value = 1. if k == 0 else 0.
    nh = 0
    for who, H in hairs:
        c = bpy.data.hair_curves.new(f"{first}_hair_{who}"); size = np.concatenate([[v.shape[2]] * v.shape[1] for v, _, _ in H]).astype(int); c.add_curves(size.tolist()); fl = lambda k: np.concatenate([v[k].reshape(-1, 3) for v, _, _ in H]).astype(np.float32); c.attributes["position"].data.foreach_set("vector", fl(0).ravel()); nh += int(size.sum())
        for nm, a in (("radius", np.concatenate([r.ravel() for _, r, _ in H])), ("tone", np.concatenate([t.ravel() for _, _, t in H]))):
            q = c.attributes.get(nm) or c.attributes.new(nm, "FLOAT", "POINT"); q.data.foreach_set("value", a.astype(np.float32))
        for k in range(NP):
            c.attributes.new(f"p{k}", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", fl(k).ravel())
        c.materials.append(hair_mat(who)); h = bpy.data.objects.new(c.name, c); C.objects.link(h); h.parent = o; md = h.modifiers.new("swing", "NODES"); md.node_group = group()

    if "hands" in D:                                        # where silk can be tied: palms and finger tips, right and left, 16 phases
        o["hands"] = [float(x) for x in D["hands"].ravel()]
    f = f"{HERE}/assets/.{first}.blend"; bpy.data.libraries.write(f, {C}, compress=False, fake_user=False); os.replace(f, f"{HERE}/assets/{first}.blend"); print("SAVED", first, len(V[0]), "points,", nh, "hair points, %.0f MB" % (os.path.getsize(f"{HERE}/assets/{first}.blend") / 1e6), flush=True); bpy.context.scene.collection.children.unlink(C)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for a in sys.argv[sys.argv.index("--") + 1:]:
        build(a)
