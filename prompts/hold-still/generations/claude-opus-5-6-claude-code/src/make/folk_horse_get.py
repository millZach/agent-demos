"""bd71883b 'Horse Rig' by CreativeMachine (CC-BY) -> out/horse.npz: rest points, faces, weights, bones, normalised to a horse of 1.57 m at the withers, facing -Y, x>0 = its left"""
import bpy, numpy as np, mathutils, os
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath="dl/obj/horse/bd71883b.glb")
A = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for a in list(bpy.data.actions): print("ACT", a.name, a.frame_range[:])
A.data.pose_position = "REST"; bpy.context.view_layer.update()
bones = [b for b in A.data.bones]; bn = [b.name for b in bones]; W = A.matrix_world
H = np.array([(W @ b.head_local)[:] for b in bones]); T = np.array([(W @ b.tail_local)[:] for b in bones]); par = [bn.index(b.parent.name) if b.parent else -1 for b in bones]
print(A.matrix_world)
V, F, S, WT, MI = [], [], [], [], []; o0 = 0
for o in bpy.data.objects:
    if o.type != "MESH" or not o.vertex_groups: print("skip", o.name, o.type); continue
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).data; v = np.array([(o.matrix_world @ x.co)[:] for x in me.vertices]); f = np.array([list(p.vertices) for p in me.polygons]); print(o.name, len(v), len(f), v.min(0), v.max(0), [m.name for m in o.data.materials], [u.name for u in o.data.uv_layers])
    w = np.zeros((len(v), len(bn)), np.float32); gi = {g.index: bn.index(g.name) for g in o.vertex_groups if g.name in bn}
    for x in o.data.vertices:
        for g in x.groups:
            if g.group in gi: w[x.index, gi[g.group]] += g.weight
    V.append(v); F.append(f + o0); WT.append(w); S.append(np.full(len(f), len(V) - 1)); mi = np.zeros(len(f), int); o.data.polygons.foreach_get("material_index", mi); MI.append(mi); o0 += len(v)
V, F, WT, S = np.concatenate(V), np.concatenate(F), np.concatenate(WT), np.concatenate(S); print("ALL", V.min(0), V.max(0), "weights 0:", (WT.sum(1) < .01).sum())
for i, b in enumerate(bn): print("BONE", i, b.encode("ascii", "replace").decode(), par[i], H[i].round(3), T[i].round(3), "w", round(float(WT[:, i].sum()), 1))
os.makedirs("out", exist_ok=True); np.savez("out/horse_raw.npz", v=V, f=F, w=WT, s=S, m=np.concatenate(MI), h=H, t=T, par=par, names=np.array([b.encode("ascii", "replace").decode() for b in bn]))
