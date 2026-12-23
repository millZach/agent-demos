"""Makes assets/runner.blend and assets/runner_motion.npz out of runner/cache/wrap.npz and dress.npz.   python tools/blend.py --who runner runner/build.py"""
import bpy, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); import gait, mats
bpy.ops.wm.read_factory_settings(use_empty=True)
z, q0 = np.load(HERE / "cache/wrap.npz"), np.load(HERE / "cache/dress.npz"); R, F, J, W, D = q0["R"], z["F"], z["J"], z["W"], z["D"]; parts = {str(n): tuple(int(v) for v in p) for n, p in zip(z["part_names"], z["parts"])}
from mathutils.kdtree import KDTree
n = len(R); ns = parts["skin"][1]; nf = parts["fanL"][1]; A, mean = q0["A"], q0["mean"]; KEEP, LOW = .46, .10
def fewer(ratio, end, thin=0):
    """The points up to `end` with a part of their faces, and the thin parts from `end` to `thin` whole: which of the real points it uses, and its triangles."""
    kd = KDTree(end); [kd.insert(p, i) for i, p in enumerate(R[:end].tolist())]; kd.balance(); only = F[(F < end).all(1)]; tm = bpy.data.meshes.new("tmp"); tm.from_pydata(R[:end].tolist(), [], only.tolist()); to = bpy.data.objects.new("tmp", tm); bpy.context.scene.collection.objects.link(to); dm = to.modifiers.new("fewer", "DECIMATE"); dm.ratio = ratio; ev = to.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles(); T = np.empty(len(ev.loop_triangles) * 3, np.int32); ev.loop_triangles.foreach_get("vertices", T); V = np.empty(len(ev.vertices) * 3, np.float32); ev.vertices.foreach_get("co", V); near = np.array([kd.find(p)[1] for p in V.reshape(-1, 3).tolist()]); bpy.data.objects.remove(to)
    use, back = np.unique(near, return_inverse=True); T = back.ravel()[T.reshape(-1, 3)]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
    if thin <= end: return use.astype(np.int32), T.astype(np.int32)
    q = F[(F >= end).all(1) & (F < thin).all(1)] - end + len(use); T2 = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); return np.concatenate([use, np.arange(end, thin)]).astype(np.int32), np.concatenate([T, T2]).astype(np.int32)
def mesh(name, at, T):
    me = bpy.data.meshes.new(name); me.vertices.add(len(at)); me.vertices.foreach_set("co", R[at].ravel()); me.loops.add(T.size); me.loops.foreach_set("vertex_index", T.ravel()); me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(T), bool)); return me
skin_at, T = fewer(KEEP, ns, n); me = mesh("runner_skin", skin_at, T)
me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", R[skin_at].ravel()); uv = z["uv"][:, [0, 1, 3]].copy(); ends = {}
for k in ("eyeR", "eyeL"): a, b = parts[k]; o = gait.standing()["M"]["head"]; q = 1 if k == "eyeR" else -1; ahead = gait.unit(gait.X * q * .90 + gait.FW * .36 + gait.UPW * .10); up = gait.unit(gait.UPW - (gait.UPW @ ahead) * ahead); d = gait.unit(R[a:b] - R[a:b].mean(0)); uv[a:b] = np.stack([d @ np.cross(ahead, up), d @ up, d @ ahead], 1)
me.attributes.new("place", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(uv[skin_at], np.float32).ravel()); mask = {k: q_ for k, q_ in ((k, q0[k]) for k in "tone limb horn low ao cav dust stripe lid lip scar callus wet".split())}; mask.update(seen=np.ones(len(R), np.float32))
for k, v in mask.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.ascontiguousarray(v[skin_at], np.float32))
slot = np.zeros(len(T), np.int32); f0 = skin_at[T[:, 0]]
for k, (a, b) in parts.items(): slot[(f0 >= a) & (f0 < b)] = 0 if k == "skin" else 1 if k.startswith("fan") else 2 if k.startswith("eye") else 3
for m in (mats.hide(), mats.fan(), mats.eye(), mats.whisker()): me.materials.append(m)
me.polygons.foreach_set("material_index", slot); o = bpy.data.objects.new("runner_skin", me); bpy.context.scene.collection.objects.link(o)
low_at, T3 = fewer(LOW, nf); lm = mesh("runner_low", low_at, T3); lm.attributes.new("seen", "FLOAT", "POINT").data.foreach_set("value", np.ones(len(low_at), np.float32)); lm.materials.append(mats.dark()); bpy.context.scene.collection.objects.link(bpy.data.objects.new("runner_low", lm)); print("shadow copy:", len(low_at), "points,", len(T3), "triangles")          # only throws shadows
c = bpy.data.hair_curves.new("runner_coat"); c.materials.append(mats.coat()); bpy.context.scene.collection.objects.link(bpy.data.objects.new("runner_coat", c))          # empty: the loader fills it from assets/runner_coat.npz
out = ROOT / "assets"; out.mkdir(exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; step = float(np.abs(D).max()) / 32000; np.savez(out / "runner_motion.npz", bones=z["bones"], R=R, J=J.astype(np.int16), W=W.astype(np.float32), D=np.round(D / step).astype(np.int16), step=step, mean=mean, A=A, legs=q0["legs"].astype(np.float16), low_at=low_at, skin_at=skin_at, body=n); bpy.ops.wm.save_as_mainfile(filepath=str(out / "runner.blend"), compress=True); print("saved", {f.name: f"{f.stat().st_size / 1e6:.1f} MB" for f in out.glob("runner*")}, len(R), "points", len(skin_at), "of them in the skin", len(T), "triangles")
