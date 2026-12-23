"""Puts one person of one phase together and saves assets/people_<seat>_<phase>.blend.  tools/b light people/asset.py -- seat sit|late ..."""
import sys, os, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import bpy, mathutils
import numpy as np
import look, mats, cast, core
from body import BONES, IX
from mats import Nodes, mesh, curves
ROOT = "/root/work/wideopen"; REF = dict(sit=4.0, late=60.0); CLOTHREF = dict(sit=4.0, late=66.0)
CLOTH = {          # earth red, indigo, faded green, ochre, cream
    5: dict(blouse=dict(col=(.72, .67, .57), thin=.30), skirt=dict(tex="skirt", thin=.0, rough=.82)),
    4: dict(shirt=dict(col=(.032, .058, .120), thin=.05), trousers=dict(col=(.43, .34, .22), rough=.9)),
    6: dict(tunic=dict(col=(.50, .27, .080), thin=.18), trousers=dict(col=(.62, .56, .45)), shawl=dict(col=(.33, .080, .050), thin=.10, wool=1.)),
    3: dict(shirt=dict(col=(.66, .59, .46), thin=.28), trousers=dict(col=(.19, .27, .165))),
    7: dict(shirt=dict(col=(.25, .33, .23), thin=.15), trousers=dict(col=(.20, .16, .12)), blanket=dict(tex="blanket7", wool=1.)),
    2: dict(top=dict(col=(.40, .105, .060), thin=.10), trousers=dict(col=(.56, .43, .25)), blanket=dict(tex="blanket2", wool=1.)),
    8: dict(shirt=dict(col=(.21, .29, .37), thin=.24), trousers=dict(col=(.35, .21, .105))),
    9: dict(tunic=dict(col=(.030, .050, .105), thin=.05), trousers=dict(col=(.52, .47, .38)), blanket=dict(tex="blanket9", wool=1.)),
}


def heartglow(s, hv):
    """Light of the heart seen through chest and cloth: hv = place from the heart in the chest (metres). Returns colour and strength."""
    sep = s("ShaderNodeSeparateXYZ", _out=None, Vector=hv); x, y, z = sep.outputs; M = s.math; r2 = M("ADD", M("ADD", M("POWER", M("DIVIDE", x, .070), 2.), M("POWER", M("DIVIDE", z, .080), 2.)), 0.); front = s.ramp(y, -.03, .02); core_ = M("MULTIPLY", M("EXPONENT", M("MULTIPLY", r2, -2.4)), front); wide = M("MULTIPLY", M("EXPONENT", M("MULTIPLY", r2, -.62)), front)
    ax = M("ABSOLUTE", M("ADD", x, -.0)); rb = M("SINE", M("MULTIPLY", M("ADD", M("SUBTRACT", z, M("MULTIPLY", ax, .42)), M("MULTIPLY", M("MULTIPLY", ax, ax), 1.6)), 225.)); ribs = M("SUBTRACT", 1., M("MULTIPLY", s.ramp(rb, .10, .85), s.ramp(ax, .012, .035, .10, .62)))
    w = s.noise(hv, 26., 2.); v2 = s("ShaderNodeVectorMath", _set=dict(operation="ADD"), i0=hv, i1=s("ShaderNodeVectorMath", _set=dict(operation="SCALE"), i0=s("ShaderNodeTexNoise", _out=1, Vector=hv, Scale=22.), Scale=.035)); vn = s.noise(v2, 17., 1.); ves = M("SUBTRACT", 1., s.ramp(M("ABSOLUTE", M("SUBTRACT", vn, .5)), .0, .030)); ves = M("MULTIPLY", ves, .8)
    st = M("ADD", M("MULTIPLY", core_, 1.6), M("MULTIPLY", M("MULTIPLY", wide, ribs), M("ADD", .42, ves))); col = s.mix((1., .13, .075), (1., .43, .085), s.ramp(core_, .12, .85)); return col, st


def cloth_mat(name, k, garment, col=(.6, .6, .6), tex=None, thin=0., rough=.86, wool=0.):
    s = Nodes(name); c = s.attr("cloth", "Vector"); r = s.attr("rest", "Vector"); big = s.noise(c, 9., 3.); mid = s.noise(c, 70., 3., .6); fine = s.noise(c, 420. if not wool else 260., 2., .7)
    if tex:
        n = s.t.nodes.new("ShaderNodeTexImage"); im = bpy.data.images.get(tex + ".png") or bpy.data.images.load(f"{ROOT}/people/tex/{tex}.png"); im.pack(); n.image = im; size = (1.70, .85) if tex == "skirt" else (1.6, .4); s.t.links.new(s("ShaderNodeMapping", Vector=c, Scale=(1 / size[0], 1 / size[1], 1.)), n.inputs[0]); base = n.outputs[0]
    else:
        base = s.mix(col, tuple(q * .90 for q in col), fine)
    base = s.mix(base, tuple(q * .72 for q in (.9, .85, .75)), s.ramp(big, .52, .75, 0., .16), "MULTIPLY"); base = s.mix(base, (.55, .50, .44), s.ramp(mid, .55, .8, 0., .12), "MULTIPLY")
    h = s.math("ADD", s.math("MULTIPLY", mid, .55), s.math("MULTIPLY", fine, .30 if not wool else .9)); b = s("ShaderNodeBump", Strength=.45 if not wool else .8, Distance=.0016 if not wool else .0030, Height=h); crease = s.noise(s("ShaderNodeVectorMath", _set=dict(operation="ADD"), i0=c, i1=s("ShaderNodeVectorMath", _set=dict(operation="SCALE"), i0=s("ShaderNodeTexNoise", _out=1, Vector=c, Scale=11.), Scale=.05)), 17., 3., .55); crease = s.math("ABSOLUTE", s.math("SUBTRACT", crease, .5)); b2 = s("ShaderNodeBump", Strength={3: .24, 5: .28, 2: .16, 6: .24, 7: .24}.get(k, .32) if not wool else .30, Distance=.010, Height=s.ramp(crease, 0., .16)); s.t.links.new(b2, b.node.inputs["Normal"]); hc, hs = heartglow(s, s.attr("heart", "Vector")); v = s.t.nodes.new("ShaderNodeValue"); v.name = v.label = "Heart"; v.outputs[0].default_value = 0.
    p = s("ShaderNodeBsdfPrincipled", _out=None, Base_Color=base, Roughness=rough, Normal=b, Sheen_Weight=.25 if not wool else .6, Sheen_Roughness=.5, Specular_IOR_Level=.25, Transmission_Weight=thin, IOR=1.25, Emission_Color=hc, Emission_Strength=s.math("MULTIPLY", hs, v.outputs[0])); p.name = "Principled BSDF"; m = s.end(p.outputs[0]); m.cycles.emission_sampling = "NONE"; return m


def skin_mat(name, k):
    return lit(mats.skin(name, sss=.15, wet=-.06 if k in (4, 2) else -.02))


def lit(m):
    """adds the glow of the heart to a skin"""
    s = Nodes.__new__(Nodes); s.m, s.t = m, m.node_tree; hc, hs = heartglow(s, s.attr("heart", "Vector")); v = s.t.nodes.new("ShaderNodeValue"); v.name = v.label = "Heart"; v.outputs[0].default_value = 0.; p = s.t.nodes["Principled BSDF"]; s.t.links.new(hc, p.inputs["Emission Color"]); s.t.links.new(s.math("MULTIPLY", hs, v.outputs[0]), p.inputs["Emission Strength"]); m.cycles.emission_sampling = "NONE"; return m


def rig(name, W, p):
    a = bpy.data.armatures.new(name); o = bpy.data.objects.new(name, a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT")
    for b in BONES:
        e = a.edit_bones.new(b); j = W[IX[b]][:3, :3] @ p.J[b] + W[IX[b]][:3, 3]; e.head = j; e.tail = j + np.array([0, .05, 0]); e.roll = 0
    bpy.ops.object.mode_set(mode="OBJECT"); a.display_type = "STICK"
    for b in o.pose.bones:
        b.rotation_mode = "QUATERNION"
    return o


def bind(o, w, r):
    q = np.round(np.asarray(w) * 200).astype(int)
    for b in np.flatnonzero(q.any(0)):
        g = o.vertex_groups.new(name=BONES[b]); c = q[:, b]; order = np.argsort(c, kind="stable"); s = c[order]; cut = np.flatnonzero(np.diff(s)) + 1
        for idx in np.split(order, cut):
            v = c[idx[0]]
            if v > 0:
                g.add(idx.tolist(), v / 200, "REPLACE")
    m = o.modifiers.new("rig", "ARMATURE"); m.object = r; m.use_deform_preserve_volume = False; m.use_vertex_groups = True


def heartspace(V, w, W, p):
    """Place from the heart, in the chest's own directions."""
    c = np.array([cast.HEART[0] * p.wx, cast.HEART[1] * p.wy, p.Z(cast.HEART[2])]); m = W[IX["chest"]]; return (V - m[:3, 3]) @ m[:3, :3] - c


def clothuv(name, R):
    if name == "c_skirt":
        a = np.arctan2(R[:, 0], R[:, 1]); return np.stack([a / (2 * np.pi) * 1.70 + .85, R[:, 2] - R[:, 2].min(), 0 * a], 1)
    return np.stack([R[:, 0], R[:, 2], R[:, 1]], 1)


def follow_group(name="people_follow"):
    """Hair below the chin goes with the chest: point = mix(point, chest movement of the point, share)."""
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); I = g.interface; I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("Move", in_out="INPUT", socket_type="NodeSocketVector"); I.new_socket("Turn", in_out="INPUT", socket_type="NodeSocketVector"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = g.nodes; L = g.links; i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput"); pos = N.new("GeometryNodeInputPosition"); att = N.new("GeometryNodeInputNamedAttribute"); att.data_type = "FLOAT"; att.inputs[0].default_value = "low"; rot = N.new("ShaderNodeVectorRotate"); rot.rotation_type = "EULER_XYZ"; add = N.new("ShaderNodeVectorMath"); mix = N.new("ShaderNodeMix"); mix.data_type = "VECTOR"; sp = N.new("GeometryNodeSetPosition")
    L.new(pos.outputs[0], rot.inputs["Vector"]); L.new(i.outputs["Turn"], rot.inputs["Rotation"]); L.new(rot.outputs[0], add.inputs[0]); L.new(i.outputs["Move"], add.inputs[1]); L.new(att.outputs[0], mix.inputs[0]); L.new(pos.outputs[0], mix.inputs[4]); L.new(add.outputs[0], mix.inputs[5]); L.new(i.outputs["Geometry"], sp.inputs["Geometry"]); L.new(mix.outputs[1], sp.inputs["Position"]); L.new(sp.outputs[0], o.inputs[0]); return g


def leaves(name, seed=5):
    """A bundle of dry palm leaves in hand space (x along the fingers, y to the thumb, z back of the hand): it comes out on the thumb side."""
    r = np.random.default_rng(seed); V, F, D, U = [], [], [], []; n = 0
    for i in range(44):
        a, b = r.normal(0, .30), r.normal(0, .24); L = r.uniform(.22, .34); w = r.uniform(.0060, .0105); m = 15; t = np.linspace(0, 1, m); d0 = np.array([math.sin(a), math.cos(a) * math.cos(b), math.sin(b)]); s0 = np.cross(d0, r.normal(size=3)); s0 /= np.linalg.norm(s0); u0 = np.cross(s0, d0); curl = r.normal(0, .9); tw = r.normal(0, 1.4); base = np.array([.078 + r.normal(0, .0055), -.040, -.022 + r.normal(0, .0055)]); wid = w * np.minimum(1, .30 + t * 5) * (1 - t ** 3.2) + .0004
        mid = base + d0 * (t * (L + .07))[:, None] + u0 * (curl * .10 * np.maximum(0, t - .2) ** 2 * L * 3)[:, None] + s0 * (.003 * np.sin(t * 7 + i))[:, None]; c, s = np.cos(tw * t), np.sin(tw * t); side = s0 * c[:, None] + u0 * s[:, None]; up = np.cross(side, d0)
        for q, h in ((-1, .28), (0, 0), (1, .28)):
            V.append(mid + side * (wid * q)[:, None] + up * (wid * h)[:, None])
        for q in (0, 1):
            k = np.arange(m - 1); F.append(np.stack([n + q * m + k, n + q * m + k + 1, n + (q + 1) * m + k + 1, n + (q + 1) * m + k], 1))
        D += [np.outer(np.maximum(0, t - .15) ** 1.7 * L * r.uniform(.55, 1.1), np.array([-.95, -.18, r.normal(0, .12)]))] * 3; U += [np.stack([np.full(m, i / 44 + q * .004), t, 0 * t], 1) for q in range(3)]; n += 3 * m
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)                                       # the tie of twisted fibre
    for j in range(9):
        y = -.052 + j * .0052 * 0 + .098 + j * .0032 * 1.0; R = .0135; q = np.stack([.078 + np.cos(a) * R, np.full(14, y - .06 + .0) + .0008 * np.sin(a * 3 + j), -.022 + np.sin(a) * R], 1); q2 = q + np.array([0, .0030, 0]); V += [q, q2]; k = np.arange(14); F.append(np.stack([n + k, n + (k + 1) % 14, n + 14 + (k + 1) % 14, n + 14 + k], 1)); D += [np.zeros((28, 3))]; U += [np.stack([np.full(28, .5), np.full(28, .02), 0 * np.arange(28.)], 1)]; n += 28
    return np.concatenate(V), np.concatenate(F), np.concatenate(D), np.concatenate(U)


def leaf_mat():
    s = Nodes("people_drypalm"); u = s.attr("uv3", "Vector"); sep = s("ShaderNodeSeparateXYZ", _out=None, Vector=u); rn = s("ShaderNodeTexWhiteNoise", _set=dict(noise_dimensions="1D"), W=s.math("SNAP", sep.outputs[0], 1 / 44)); vein = s.noise(s("ShaderNodeMapping", Vector=u, Scale=(900., 6., 1.)), 1., 2.); c = s.mix((.50, .33, .13), (.62, .47, .24), rn); c = s.mix(c, (.26, .15, .055), s.ramp(vein, .45, .75, 0., .7)); c = s.mix(c, (.22, .12, .05), s.ramp(sep.outputs[1], .80, 1., 0., .7)); b = s("ShaderNodeBump", Strength=.5, Distance=.0006, Height=vein); p = s("ShaderNodeBsdfPrincipled", _out=None, Base_Color=c, Roughness=.52, Normal=b, Transmission_Weight=.18, IOR=1.2); p.name = "Principled BSDF"; return s.end(p.outputs[0])


def cushion(name, k, p, h, W, col):
    """A folded blanket under the seat."""
    L = []; n = 44; m = 30; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="xy"); ls = 3; V, F = [], []; tot = 0; r = np.random.default_rng(k)
    for j in range(ls):
        a = np.linspace(0, 2 * np.pi, 110, endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, 14); B, A = np.meshgrid(b, a, indexing="ij"); f = lambda x, e: np.sign(x) * np.abs(x) ** (2 / e); X = f(np.cos(A), 7) * (.21 + .004 * j) * (.90 + .10 * np.cos(B)); Y = f(np.sin(A), 7) * (.155 - .003 * j) * (.92 + .08 * np.cos(B)); Z = np.sin(B) * h / ls * .54 + h * (j + .5) / ls; q = np.stack([X, Y, Z], -1).reshape(-1, 3); q[:, :2] += np.sin(q[:, [1, 0]] * 21 + j * 2 + r.uniform(0, 6)) * .004; sit = np.exp(-(q[:, 0] / .15) ** 4 - ((q[:, 1] + .0) / .14) ** 4) * (.16 * h) * (j + 1) / ls; q[:, 2] -= sit * (q[:, 2] > .3 * h); i = np.arange(110); V.append(q); F.append(np.concatenate([np.stack([y * 110 + i, y * 110 + (i + 1) % 110, (y + 1) * 110 + (i + 1) % 110, (y + 1) * 110 + i], 1) for y in range(13)]) + tot); tot += len(q)
    V, F = np.concatenate(V), np.concatenate(F); R = V.copy(); V[:, 1] -= .035; return V, F, R


def keyed(o, X, names, D):
    """one shape key per muscle that does anything here"""
    for n, d in zip(names, D):
        q = o.shape_key_add(name=n, from_mix=False); q.data.foreach_set("co", (X + d).astype(np.float32).ravel()); q.value = 0; q.slider_min, q.slider_max = -2, 2


def build(k, phase):
    look.empty(); C = bpy.data.collections.new(f"people_{k}_{phase}"); bpy.context.scene.collection.children.link(C); p = cast.person(k); W = cast.ref(k, REF[phase]); Wc = cast.ref(k, CLOTHREF[phase]); d = np.load(f"{ROOT}/people/cache/body_{k}_{phase}.npz"); hd = np.load(f"{ROOT}/people/cache/fullhead{k}.npz"); hairs = np.load(f"{ROOT}/people/cache/hair{k}.npz"); T = f"people_{k}_{phase}_"
    r = rig(T + "rig", W, p); bpy.context.scene.collection.objects.unlink(r); C.objects.link(r); rc = r
    if phase == "late":
        rc = rig(T + "clothrig", Wc, p); bpy.context.scene.collection.objects.unlink(rc); C.objects.link(rc)
    sk = skin_mat(f"people_skin{k}", k); add = lambda o: (C.objects.link(o), o)[1]
    for n in d["names"]:
        w = d[n + "_w"]; o = add(mesh(T + n, d[n + "_v"], d[n + "_f"], dict(Cd=d[n + "_cd"], rest=d[n + "_rest"], lip=np.zeros(len(w)), heart=np.where((w[:, [IX[b + S] for b in ("arm", "fore", "twist", "hand") for S in "RL"]].sum(1) < .5)[:, None], heartspace(d[n + "_v"], w, W, p), 9.) if n == "bust" else np.full((len(w), 3), 9.)), [sk])); bind(o, w, r)
    # head, posed to the reference
    hs, hc = float(hd["hs"]), hd["hc"]; w = d["head_w"]; q = np.clip((-.156 - hd["v"][:, 2]) / .022, 0, 1); X = (hd["v"] - core.normals(hd["v"], hd["f"]) * (.015 * q * q * (3 - 2 * q))[:, None]) * hs + hc; M = np.einsum("nb,bij->nij", w, W[:, :3, :3]); V = np.einsum("nij,nj->ni", M, X) + w @ W[:, :3, 3]; keys = [str(x) for x in hd["keys"]]; o = add(mesh(T + "head", V, hd["f"], dict(rest=hd["rest"], heart=heartspace(V, w, W, p)), [lit(mats.face(f"people_face{k}", k))], uv=hd["uv"])); o.shape_key_add(name="Basis"); keyed(o, V, keys, [np.einsum("nij,nj->ni", M, D * hs) for D in hd["k"]])
    bind(o, w, r); em = mats.eye(f"people_eye{k}", mats.IRIS[k], phase)
    for j in (0, 1):
        o = add(mesh(T + f"eye{j}", (hd["ev"][j] - hd["ec"][j]) * hs, hd["ef"], dict(ang=hd["ea"], rest=hd["ev"][j]), [em])); o["at"] = [float(x) for x in hd["ec"][j] * hs]
    o = add(mesh(T + "teeth", hd["tv"] * hs, hd["tf"], None, [mats.tooth(f"people_tooth{k}", {5: (.34, .27, .185), 7: (.46, .39, .29), 9: (.34, .27, .185), 2: (.30, .255, .20), 4: (.36, .31, .245)}.get(k, (.43, .375, .30)), *{5: (.30, .07), 9: (.30, .07), 2: (.30, .06), 4: (.40, .09), 7: (.45, .12)}.get(k, (.55, .14))), mats.plain("people_gum", (.34, .085, .070), .3, .25, .4), mats.plain("people_tongue", (.34, .10, .085), .38, .25, .3)], hd["tk"][hd["tf"][:, 0]])); o.shape_key_add(name="Basis"); q = o.shape_key_add(name="jaw"); q.data.foreach_set("co", ((hd["tv"] + hd["dt"]) * hs).astype(np.float32).ravel()); q.slider_max = 2
    for n in ("brows", "lashes", "beard"):
        if f"b_{n}_v" in hd.files:
            X = hd[f"b_{n}_v"] * hs; o = add(mesh(T + "b_" + n, X, hd[f"b_{n}_f"], dict(own=hd[f"b_{n}_o"]), [mats.tubehair(f"people_{n}{k}", mats.BROW[k] if n != "lashes" else ((.008, .005, .004), (.02, .012, .008)))])); o.shape_key_add(name="Basis"); keyed(o, X, keys, hd[f"b_{n}_k"] * hs)
    if k in (6, 9, 2):                                                       # ear rings, through the lobe (73.7, -76.7, -34) mm of the kit's head
        r0, tb, sq = {6: (9.5, .75, 1.), 9: (4.2, 2.4, 1.5), 2: (6.0, .8, 1.)}[k]; u, v = np.meshgrid(np.arange(40) * 2 * np.pi / 40, np.arange(8) * 2 * np.pi / 8, indexing="ij"); ring = np.stack([tb * np.sin(v), (r0 + tb * np.cos(v)) * np.cos(u), (r0 + tb * np.cos(v)) * np.sin(u) * sq], -1).reshape(-1, 3); ij = np.arange(40)[:, None] * 8 + np.arange(8)[None]; nx = np.roll(ij, -1, 0); fr = np.stack([ij, np.roll(ij, -1, 1), np.roll(nx, -1, 1), nx], -1).reshape(-1, 4); at_ = lambda s: (ring + (s * 74.6, -76.7, -33.5 - r0 * sq)) / 1000 + (0, .0692, .0175); V_ = np.concatenate([at_(1), at_(-1)]) * hs; add(mesh(T + "j_rings", V_, np.concatenate([fr, fr + len(ring)]), None, [mats.plain("people_gold", (.80, .52, .20), .25, 0, .2) if k != 9 else mats.plain("people_seed_red", (.36, .022, .012), .20, 0, .7)]))
        gold = bpy.data.materials.get("people_gold")
        if gold:
            gold.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.
    hm = mats.hairmat(f"people_hair{k}", **mats.HAIR[k])
    tf = f"{ROOT}/people/cache/trim_{k}_{phase}.npz"; trim = np.load(tf) if os.path.exists(tf) else {}             # trim.py: strands end where they go under the shirt
    for j in range(sum(q.startswith("s") for q in hairs.files)):
        n = str(hairs[f"n{j}"]); S = (trim[f"s{j}"] if f"s{j}" in trim else hairs[f"s{j}"]) * hs; o = add(curves(T + "h_" + n.replace(" ", ""), S, hairs[f"r{j}"] * hs, hairs[f"c{j}"], hm)); low = np.clip((-S[..., 2] / hs - .085) / .10, 0, 1); low = low * low * (3 - 2 * low); a = o.data.attributes.new("low", "FLOAT", "POINT"); a.data.foreach_set("value", low.astype(np.float32).ravel())
        if low.max() > .02 and n not in ("beard", "brows", "moustache"):
            m = o.modifiers.new("follow", "NODES"); m.node_group = follow_group()
    for n in d["clothes"]:
        n = str(n); V, F, w, R = d[n + "_v"], d[n + "_f"], d[n + "_w"], d[n + "_rest"]; W_ = Wc if phase == "late" else W; r_ = rc if phase == "late" else r
        if n.startswith("c_beads"):
            i = np.arange(len(V)); a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 8, endpoint=False), np.linspace(-1.35, 1.35, 6), indexing="xy"); s = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1).reshape(-1, 3); rn = np.random.default_rng(k + len(V)); st = np.linalg.norm(np.roll(V, -1, 0) - V, axis=1).mean(); size = st * .52 * rn.uniform(.86, 1.08, len(V)); t = np.roll(V, -1, 0) - np.roll(V, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; u = np.cross(t, rn.normal(size=(len(V), 3))); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(t, u); L = (s[None, :, :1] * u[:, None] * .92 + s[None, :, 1:2] * v[:, None] * .92 + s[None, :, 2:] * t[:, None]) * size[:, None, None]; Y = (V[:, None] + L).reshape(-1, 3); ii = np.arange(8); f1 = np.concatenate([np.stack([q * 8 + ii, q * 8 + (ii + 1) % 8, (q + 1) * 8 + (ii + 1) % 8, (q + 1) * 8 + ii], 1) for q in range(5)]); F = (f1[None] + (i * 48)[:, None, None]).reshape(-1, 4); ty = rn.choice(3, len(V), p=[.55, .30, .15]) if n.endswith("1") else rn.choice(3, len(V), p=[.12, .78, .10]) if n.endswith("0") else rn.choice(3, len(V), p=[.80, .05, .15])
            ms = [mats.plain("people_seed_dark", (.030, .014, .009), .22, 0, .6), mats.plain("people_seed_red", (.36, .022, .012), .20, 0, .7), mats.plain("people_seed_grey", (.40, .36, .29), .35, 0, .3)]; o = add(mesh(T + n, Y, F, dict(heart=np.zeros((len(Y), 3)) + 9, bead=np.repeat(i, 48).astype(float)), ms, np.repeat(ty, 40))); bind(o, np.repeat(w, 48, 0), r_); continue
        Vh, Wh = V, W_
        if phase == "late":                                                       # the glow belongs to the place the cloth has while the hearts shine
            tm = np.load(f"{ROOT}/assets/people_move/{k}_T.npy"); i = int(np.argmin(np.abs(tm - 60.6))); Vh, Wh = np.load(f"{ROOT}/assets/people_move/{k}_{n}.npy", mmap_mode="r")[i].astype(float), cast.world(k, float(tm[i]))
        g = n[2:]; m = cloth_mat(f"people_{g}{k}", k, g, **CLOTH[k][g]); o = add(mesh(T + n, V, F, dict(rest=R, cloth=clothuv(n, R), heart=heartspace(Vh, w, Wh, p)), [m])); bind(o, w, r_); sb = o.modifiers.new("smooth", "SUBSURF"); sb.levels = 0; sb.render_levels = 1 if k in (2, 8, 9, 7) and phase == "sit" else 0; sb.use_limit_surface = False
    if k == 5:
        V, F, D, U = leaves("leaves"); q = p.hand; o = add(mesh(T + "leaves", V * q, F, dict(uv3=U), [leaf_mat()])); o.shape_key_add(name="Basis"); s = o.shape_key_add(name="swish"); s.data.foreach_set("co", ((V + D) * q).astype(np.float32).ravel()); s.slider_min, s.slider_max = -2, 2
    h = {5: .055, 6: .04, 7: .07}.get(k, 0)
    if h:
        V, F, R = cushion("cushion", k, p, h, W, None); M = cast.place(k, 4.0 if phase == "sit" else 67.0); V = V @ M[:3, :3].T + M[:3, 3]; o = add(mesh(T + "cushion", V, F, dict(rest=R, cloth=np.stack([R[:, 0], R[:, 1] + R[:, 2], 0 * R[:, 0]], 1), heart=np.zeros((len(V), 3)) + 9), [cloth_mat(f"people_cushion{k}", k, "cushion", col={5: (.30, .10, .07), 6: (.24, .28, .30), 7: (.40, .33, .22)}[k], wool=1.)]))
    L = bpy.data.lights.new(T + "heartlamp", "POINT"); L.color = (1., .45, .18); L.energy = 0.; L.shadow_soft_size = .05; add(bpy.data.objects.new(T + "heartlamp", L)); n = sum(len(o.data.vertices) for o in C.objects if o.type == "MESH"); nh = sum(len(o.data.points) for o in C.objects if o.type == "CURVES"); f = f"{ROOT}/assets/.people_{k}_{phase}.blend"; bpy.data.libraries.write(f, {C}, compress=True); os.replace(f, f"{ROOT}/assets/people_{k}_{phase}.blend"); print("SAVED", k, phase, "points", n, "hair", nh, "%.1f MB" % (os.path.getsize(f"{ROOT}/assets/people_{k}_{phase}.blend") / 1e6), "memory %.1f" % look.memory(), flush=True)


if __name__ == "__main__":
    a = look.args()
    for i in range(0, len(a), 2):
        build(int(a[i]), a[i + 1])
