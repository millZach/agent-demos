"""the foil and trunk of 2021 near the crew as plain triangles -> tmp/foil.npz (only for placing hands and feet)"""
import bpy, numpy as np, sys
with bpy.data.libraries.load("/root/work/holdstill/share/trunk_2021.blend") as (a, b): print(a.collections, len(a.objects)); b.collections = [c for c in a.collections if c in ("trunk_foil", "trunk_2021")]
for c in b.collections: bpy.context.scene.collection.children.link(c)
dg = bpy.context.evaluated_depsgraph_get(); V, F, n = [], [], 0
for o in bpy.context.scene.objects:
    if o.type != "MESH": print(o.name, o.type); continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]; t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3); az = np.degrees(np.arctan2(v[:, 0], v[:, 1])) % 360; ok = (az > 105) & (az < 225) & (v[:, 2] < 4.5) & (np.hypot(v[:, 0], v[:, 1]) < 14); k = ok[t].all(1); t = t[k]; print(o.name, len(v), "tri", k.sum(), "users", [c.name for c in o.users_collection], v[ok].min(0) if ok.any() else "", v[ok].max(0) if ok.any() else "")
    if "foil" not in o.name.lower() or not len(t): continue
    u, i = np.unique(t, return_inverse=True); V.append(v[u]); F.append(i.reshape(-1, 3) + n); n += len(u)
np.savez("tmp/foil.npz", v=np.concatenate(V), f=np.concatenate(F)); print("FOIL", n)
