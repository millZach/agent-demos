"""hd30_ponycol.py (Blender): the woman's real jacket at every 60th step, in the frame of her chest -> cache/hd30_jacket.npz ; run before hd30_pony.py when the jacket has changed"""
import sys, bpy, numpy as np, time; sys.path.insert(0, "/root/collie/work"); import rd30, ride
t0 = time.time(); col = bpy.data.collections.new("w"); bpy.context.scene.collection.children.link(col); r = rd30.Rider("woman", col); bpy.context.scene.frame_set(1); J = [o for o in col.objects if o.name.endswith("_jacket")][0]; sp = r.B.ix["spine01"]; ks = list(range(0, ride.N, 60)) + [ride.N - 1]; V, Nn = [], []
for o in col.objects: o.hide_viewport = o is not J and o.type == "MESH"
for m in J.modifiers:
    if m.type == "SUBSURF": m.show_viewport = False
for k in ks:
    r.pose(1, k); a = ride.args("woman", k); P = r.B.solve(a); M = a["M"]; C = np.eye(4); C[:3, :3] = M[:3, :3] @ P["R"][sp]; C[:3, 3] = (M @ P["N"])[:3, 3]; bpy.context.view_layer.update(); e = J.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); n = np.empty_like(v); me.vertices.foreach_get("normal", n); W = np.array(e.matrix_world); v = v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]; n = n.reshape(-1, 3) @ W[:3, :3].T; V.append(((v - C[:3, 3]) @ C[:3, :3]).astype(np.float32)); Nn.append((n @ C[:3, :3]).astype(np.float32)); e.to_mesh_clear()
np.savez("/root/collie/cache/hd30_jacket.npz", ks=np.array(ks), v=np.stack(V), n=np.stack(Nn)); print("JACKET", len(ks), V[0].shape, "%.0f s" % (time.time() - t0)); v = V[0]; q = (np.abs(v[:, 0]) < .03) & (v[:, 1] < 0); print("JACKET back of the collar, highest point in the chest frame", v[q][v[q][:, 2].argmax()].round(3))
