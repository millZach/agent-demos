"""free models -> clean triangle meshes in metres, facing -Y, feet on z = 0, with side, front and top views on a grid to read the joints from.
blender -b -P src/beasts_prep.py -- name=bear uid=9501ebf9 high=1.28 tris=60000 [flip=1]    -> tmp/b_<name>.npz, out/b_<name>.png (needs no card)"""
import bpy, sys, os, math, numpy as np
A = dict(a.split("=") for a in sys.argv[sys.argv.index("--") + 1:]); n = A["name"]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"dl/{A['uid']}.glb"); bpy.context.view_layer.update()
skip = A.get("skip", "").split(",") if A.get("skip") else []; M = [o for o in bpy.context.scene.objects if o.type == "MESH" and "Icosphere" not in o.name and not any(s in o.name for s in skip)]
bpy.ops.object.select_all(action="DESELECT")
for o in M: o.select_set(True)
bpy.context.view_layer.objects.active = M[0]; bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if len(M) > 1: bpy.ops.object.join()
o = bpy.context.view_layer.objects.active; me = o.data; c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); c = c.reshape(-1, 3); s = float((c.max(0) - c.min(0)).max())
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=s * 2e-5); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT")
t = sum(len(p.vertices) - 2 for p in me.polygons); print(n, "points", len(me.vertices), "triangles", t)
if t > int(A["tris"]): d = o.modifiers.new("d", "DECIMATE"); d.ratio = int(A["tris"]) / t; bpy.ops.object.modifier_apply(modifier="d")
d = o.modifiers.new("t", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier="t"); me = o.data
v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(float); F = np.empty(len(me.polygons) * 3, np.int32); me.polygons.foreach_get("vertices", F); F = F.reshape(-1, 3); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi)
if int(A.get("flip", 0)): v[:, :2] *= -1
lo, hi = v.min(0), v.max(0); v -= [(np.percentile(v[:, 0], 1) + np.percentile(v[:, 0], 99)) / 2, (lo[1] + hi[1]) / 2, lo[2]]; back = np.percentile(v[np.abs(v[:, 1]) < .3 * (hi[1] - lo[1])][:, 2], 99.7); v *= float(A["high"]) / back
uv = np.zeros((len(v), 2), np.float32)
if me.uv_layers: u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", u); uv[F.ravel()] = u.reshape(-1, 2)
col = np.full((len(v), 3), .5, np.float32); im = [i for m in me.materials if m and m.use_nodes for nd in m.node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image and any(l.to_socket.name == "Base Color" for l in nd.outputs[0].links) for i in [nd.image]]
if im: w, h = im[0].size; px = np.empty(w * h * 4, np.float32); im[0].pixels.foreach_get(px); px = px.reshape(h, w, 4); col = px[(np.clip(uv[:, 1] % 1, 0, .9999) * h).astype(int), (np.clip(uv[:, 0] % 1, 0, .9999) * w).astype(int), :3]
os.makedirs("tmp", exist_ok=True); np.savez(f"tmp/b_{n}.npz", v=v.astype(np.float32), F=F, mat=mi, col=col); print("size", (v.max(0) - v.min(0)).round(3), "points", len(v), "triangles", len(F), "materials", [m.name for m in me.materials], "picture", bool(im))
