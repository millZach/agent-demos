"""scanned leaves as thin curled shapes -> lib/leaf30.blend: ../blender/blender -b -P leaf30.py"""
import bpy, numpy as np, math
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
bpy.ops.wm.read_factory_settings(use_empty=True); z = np.load("/root/collie/cache/leafcut30.npz"); IM = {}
def mat(st):
    if st in IM: return IM[st]
    m = bpy.data.materials.new("leaf30_" + st); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes["Principled BSDF"]; D = "/root/collie/dl/leaf/LeafSet%s/LeafSet%s_2K-JPG_%s.jpg"
    c = N("ShaderNodeTexImage"); c.image = bpy.data.images.load(D % (st, st, "Color")); oi = N("ShaderNodeObjectInfo"); fr = N("ShaderNodeMath"); fr.operation = "MULTIPLY"; fr.inputs[1].default_value = 9.7; L(oi.outputs["Random"], fr.inputs[0]); f2 = N("ShaderNodeMath"); f2.operation = "FRACT"; L(fr.outputs[0], f2.inputs[0])
    hs = N("ShaderNodeHueSaturation"); L(c.outputs["Color"], hs.inputs["Color"]); mr = N("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = .45; mr.inputs["To Max"].default_value = .92; L(oi.outputs["Random"], mr.inputs["Value"]); L(mr.outputs[0], hs.inputs["Saturation"]); mv = N("ShaderNodeMapRange"); mv.inputs["To Min"].default_value = .13 if st != "011" else .08; mv.inputs["To Max"].default_value = .46 if st != "011" else .27; L(f2.outputs[0], mv.inputs["Value"]); L(mv.outputs[0], hs.inputs["Value"])          # wet and lying for weeks: darker, browner, each a little different
    br = N("ShaderNodeMix"); br.data_type = "RGBA"; br.blend_type = "MULTIPLY"; w = N("ShaderNodeMapRange"); w.inputs["From Min"].default_value = .25; w.inputs["To Max"].default_value = .95; L(f2.outputs[0], w.inputs["Value"]); L(w.outputs[0], br.inputs["Factor"]); L(hs.outputs[0], br.inputs[6]); br.inputs[7].default_value = (.80, .56, .42, 1); L(br.outputs[2], b.inputs["Base Color"])
    n = N("ShaderNodeTexImage"); n.image = bpy.data.images.load(D % (st, st, "NormalGL")); n.image.colorspace_settings.name = "Non-Color"; nm = N("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.3; L(n.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"]); b.inputs["Roughness"].default_value = .30; b.inputs["Specular IOR Level"].default_value = .5; IM[st] = m; return m
tot = 0
for k in range(int(z["n"])):
    st = str(z["t%d" % k]); c, cu, p, pu, sv = (z[a + str(k)] for a in ("c", "cu", "p", "pu", "s")); nc = len(c); pts = [Vector(q) for q in np.concatenate([c, p])]; v, e, f, ov, oe, of = delaunay_2d_cdt(pts, [(i, (i + 1) % nc) for i in range(nc)], [list(range(nc))], 1, 1e-6); uv0 = np.concatenate([cu, pu]); X = np.array([list(q) for q in v]); src = [o[0] if o else -1 for o in ov]; bad = [i for i, s in enumerate(src) if s < 0]; UV = np.array([uv0[s] if s >= 0 else [0, 0] for s in src])
    for i in bad: j = np.argmin(((np.concatenate([c, p]) - X[i]) ** 2).sum(1)); UV[i] = uv0[j]
    size = float(np.ptp(c, 0).max())
    for var in range(2):
        r = np.random.default_rng(100 * k + var); u = X @ sv; w = X @ np.array([-sv[1], sv[0]]); q = np.hypot(u, w) / size; a = r.uniform(-.25, .55); b_ = r.uniform(-.2, .9); Z = size * (a * (u / size) ** 2 + b_ * (w / size) ** 2 * (1 + .8 * u / size) + .035 * np.sin(u / size * r.uniform(8, 14) + r.uniform(0, 6)) * (w / size) * 2 + .03 * np.sin(w / size * r.uniform(9, 15) + r.uniform(0, 6)) * q); Z -= Z[q < .5].min() if (q < .5).any() else 0
        me = bpy.data.meshes.new("leaf30_%s_%02d%s" % (st, k, "ab"[var])); me.from_pydata(np.c_[X, Z].tolist(), [], f); l = me.uv_layers.new(name="UVMap"); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); l.data.foreach_set("uv", UV[li].astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.materials.append(mat(st)); me.use_fake_user = True; me.update(); tot += len(me.polygons)
print("leaves", len(bpy.data.meshes), "triangles", tot); bpy.ops.wm.save_as_mainfile(filepath="/root/collie/lib/leaf30.blend", compress=True)
