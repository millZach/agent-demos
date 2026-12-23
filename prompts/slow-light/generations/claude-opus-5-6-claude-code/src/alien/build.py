"""Make assets/alien.blend from the exported sculpt:  python tools/blend.py --who alien alien/build.py"""
import bpy, json, math, pathlib, sys, time
import numpy as np
from mathutils import Matrix, Vector
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); import pose as P
CM = .01; t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.system = "METRIC"
import skin; MAT = skin.make()
def coat(name, z, k, arm, col, bones):
    """Hair as curves of three points at rest. Every hair hangs on two bones: hang = (first bone, second bone, share of the second); alien/api.py moves them (Listener.comb)."""
    V, I, W = (z[f"{k}/{a}"] for a in "viw"); V, I, W = V * np.float32(CM), I[::3], np.round(W[::3].astype(float) * 1000); W[W <= 1] = 0; n = len(I); I = np.pad(I, ((0, 0), (0, max(0, 2 - I.shape[1]))))[:, :2]; W = np.pad(W, ((0, 0), (0, max(0, 2 - W.shape[1]))))[:, :2]
    h = bpy.data.hair_curves.new(name); h.add_curves([3] * n); h.attributes["position"].data.foreach_set("vector", V.ravel().astype("f4")); r = {a: z[f"{k}/at_{a}"].ravel().astype("f4") for a in ("radius", "look")}
    for a, x in r.items(): (h.attributes.get(a) or h.attributes.new(a, "FLOAT", "POINT")).data.foreach_set("value", x)
    h.attributes.new("hang", "FLOAT_VECTOR", "CURVE").data.foreach_set("vector", np.stack([I[:, 0], I[:, 1], W[:, 1] / W.sum(1)], 1).astype("f4").ravel()); h.materials.append(MAT[skin.kind(k)]); o = bpy.data.objects.new(name, h); col.objects.link(o); o.parent = arm; o["bones"] = ",".join(bones); print(f"{name}: {n:,} hairs, {time.time() - t0:.0f} s", flush=True)
    if k == "fur_body":          # hand/sleeve.py goes on with our coat from the elbow down and reads the last hairs of the arms from here; never a picture
        m = np.repeat((np.abs(V[::3, 0]) > 36 * CM) & (V[::3, 2] > 100 * CM), 3); me = bpy.data.meshes.new(name + "_lines"); me.vertices.add(int(m.sum())); me.vertices.foreach_set("co", V[m].ravel().astype("f4")); [me.attributes.new(a, "FLOAT", "POINT").data.foreach_set("value", x[m]) for a, x in r.items()]; me.update(); l = bpy.data.objects.new(name + "_lines", me); col.objects.link(l); l.parent = arm; l.hide_render = True; q = l.modifiers.new("rig", "ARMATURE"); q.object = arm; q.show_viewport = q.show_render = False
    return o
def rig():
    ad = bpy.data.armatures.new("listener_rig"); o = bpy.data.objects.new("listener_rig", ad); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT")
    for n, (par, h, t) in P.B.items(): b = ad.edit_bones.new(n); b.head, b.tail, b.roll = Vector(h * CM), Vector(t * CM), 0; b.use_connect = False; b.parent = ad.edit_bones[par] if par else None
    bpy.ops.object.mode_set(mode="OBJECT"); ad.display_type = "STICK"; o.show_in_front = True
    for b in o.pose.bones: b.rotation_mode = "QUATERNION"
    return o
def obj(name, z, k, arm, col, bones):
    if f"{k}/q" not in z: return coat(name, z, k, arm, col, bones)
    V, I, W = (z[f"{k}/{a}"] for a in "viw"); own = k == "muzzle_view"; V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1) if own else V; me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * CM).ravel().astype("f4"))
    Q = z[f"{k}/q"]; tri = Q[:, 2] == Q[:, 3]; n = np.where(tri, 3, 4); loops = Q[np.stack([np.ones(len(Q), bool)] * 3 + [~tri], 1)]; me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype("i4")); me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype("i4")); me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool)); claw = f"{k}/at_claw" in z.files
    if claw: me.polygons.foreach_set("material_index", (z[f"{k}/at_claw"][Q[:, 0]] > .5).astype("i4"))          # our toe nails: horn, second slot
    me.update(calc_edges=True); bad = me.validate()
    for a in [q.split("/at_")[1] for q in z.files if q.startswith(f"{k}/at_") and not q.endswith("/at_claw")]:
        x = z[f"{k}/at_{a}"]; y = me.attributes.new(a, "FLOAT" if x.ndim == 1 else "FLOAT_VECTOR", "POINT"); y.data.foreach_set("value" if x.ndim == 1 else "vector", x.ravel().astype("f4"))
    me.materials.append(MAT[skin.kind(k)]); o = bpy.data.objects.new(name, me); col.objects.link(o)
    if claw: me.materials.append(MAT["claw"])
    if own: o.parent = bpy.data.objects["eye_point"]; o["top"] = float(z[f"{k}/at_top"][0]); o["nose_light"] = 1.0; return o
    v = np.repeat(np.arange(len(V)), I.shape[1]); b = I.ravel(); w = np.round(W.ravel() * 1000).astype(int); m = w > 1; v, b, w = v[m], b[m], w[m]; s = np.lexsort((v, w, b)); v, b, w = v[s], b[s], w[s]; cut = np.r_[0, np.where((np.diff(b) != 0) | (np.diff(w) != 0))[0] + 1, len(v)]; vg = {}
    for i, j in zip(cut[:-1], cut[1:]):
        nm = bones[b[i]]
        if nm not in vg: vg[nm] = o.vertex_groups.new(name=nm)
        vg[nm].add(v[i:j].tolist(), float(w[i]) / 1000, "REPLACE")
    o.parent = arm; md = o.modifiers.new("rig", "ARMATURE"); md.object = arm; md.use_deform_preserve_volume = False
    print(f"{name}: {len(V):,} points{' REPAIRED' if bad else ''}, {time.time() - t0:.0f} s", flush=True); return o
arm = rig(); sc = bpy.context.scene
e = bpy.data.objects.new("eye_point", None); sc.collection.objects.link(e); e.empty_display_type = "ARROWS"; e.empty_display_size = .05; hb = arm.data.bones["head"]; e.parent = arm; e.parent_type = "BONE"; e.parent_bone = "head"; e.matrix_parent_inverse = (hb.matrix_local @ Matrix.Translation((0, hb.length, 0))).inverted(); e.matrix_basis = Matrix.Translation(Vector(P.EYES * CM)) @ Matrix.Rotation(math.radians(90), 4, "X")          # -Z looks where the creature looks, +Y is up, like a camera
for detail in ("fine", "low"):
    col = bpy.data.collections.new("listener_" + detail); sc.collection.children.link(col); files = [np.load(HERE / "cache" / f"listener_{detail}_{w}.npz") for w in ("head", "rest")]; bones = P.NAMES; assert all([str(b) for b in z["bones"]] == bones for z in files)
    for z, k in [(z, k) for z in files for k in z["names"]]: o = obj(f"{'low_' if detail == 'low' else ''}{k}", z, str(k), arm, col, bones); o["part"] = str(k)
mv = bpy.data.objects.get("muzzle_view")
if mv:
    for a in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_volume_scatter"): setattr(mv, a, False)
sc.render.engine = "CYCLES"; out = ROOT / "assets" / "alien_new.blend"; out.parent.mkdir(exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True); print(f"saved {out}, {out.stat().st_size / 1e6:.0f} MB, {len(arm.data.bones)} bones, {time.time() - t0:.0f} s")
