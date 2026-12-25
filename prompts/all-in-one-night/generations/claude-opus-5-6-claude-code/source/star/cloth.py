"""real cloth: blender -b ... -P cloth.py -- --what pyjamas   -> cloth_<what>.npy (keys, points, 3)"""
import sys; sys.path[:0] = ["/root/work/christmas/common", "/root/work/christmas/star"]; from people import *; import time
a = args(what="pyjamas", quality="6", test="0", a="27.0", self="1", cq="3"); s = clean(); c = coll("SIM"); Q.c = c; wt = a["what"]; V, F, W, N0, ad, ch, C, PO, hd, isarm, sarm = cast(); t0 = time.time(); s.gravity = (0, 0, -9.81)
def moving(name, X, F_):
    o = quads(name, X[0], F_, c); o.shape_key_add(name="b"); k = o.data.shape_keys; k.use_relative = False
    for i, x in enumerate(X[1:]): b = o.shape_key_add(name=f"{i}"); b.data.foreach_set("co", x.astype(np.float32).ravel())
    fr = [b.frame for b in k.key_blocks]
    for b in k.key_blocks: b.interpolation = "KEY_CATMULL_ROM"
    k.eval_time = fr[0]; k.keyframe_insert("eval_time", frame=TT[0] * FPS); k.eval_time = fr[-1]; k.keyframe_insert("eval_time", frame=TT[-1] * FPS)
    for fc in curves_of(k):
        for q in fc.keyframe_points: q.interpolation = "LINEAR"
    return o
def collider(o, th=.0025, fr=8): o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = th; o.collision.thickness_inner = .01; o.collision.cloth_friction = fr; o.collision.damping = .5; o.collision.use_culling = False
kid = wt == "pyjamas"; fig, H, R = (ch, 2, 3) if kid else (ad, 0, 1); v, f, w = C[wt]
body = [fig.skin(V, W, p[H], p[R]) for p in PO]; tuck = 0 if not kid else .0; collider(moving("body", [x for x in body], F))
if kid:                                                                    # the hands press into the cloth
    hk = W[:, [BN.index("hand.L"), BN.index("hand.R")]].sum(1) + W[:, len(BN):len(BN) + 30].sum(1) > .5; hv, hf, hw, _ = cut(V, F, W, hk); collider(moving("hands", [ad.skin(hv, hw, p[0], p[1]) for p in PO], hf), .002, 20)
X = [fig.skin(v, w, p[H], p[R]) for p in PO]; o = moving("cloth", X, f); em = edge_mask(f, len(v)); near = smooth((1 - em)[:, None].repeat(3, 1), f, 6)[:, 0]; z = v[:, 2]; arm = G(w, "uarm", "farm") > .5
if wt == "jumper": pin = np.where((z > 1.36) & ~arm, np.clip((z - 1.36) / .05, 0, 1), 0) + np.where(arm & (np.abs(v[:, 0]) > .34), np.clip((np.abs(v[:, 0]) - .34) / .02, 0, 1), 0); weak = .015
elif wt == "trousers": pin = np.clip((z - .93) / .04, 0, 1) + np.clip((.115 - z) / .02, 0, 1); weak = .015
else: pin = np.clip((z - 1.385) / .03, 0, 1) + np.where(arm & (np.abs(v[:, 0]) > .33), np.clip((np.abs(v[:, 0]) - .33) / .02, 0, 1), 0) + np.clip((.10 - z) / .03, 0, 1); weak = .02
pin = np.clip(np.maximum(pin, weak), 0, 1); g = o.vertex_groups.new(name="pin"); lv = np.round(pin, 2); [g.add(np.where(lv == q)[0].tolist(), float(q), "REPLACE") for q in np.unique(lv)]
m = o.modifiers.new("cloth", "CLOTH"); q = m.settings; q.quality = int(a["quality"]); q.vertex_group_mass = "pin"; q.pin_stiffness = 1.0; q.mass = dict(jumper=.45, trousers=.4, pyjamas=.25)[wt]; q.air_damping = 1.5
q.tension_stiffness = q.compression_stiffness = dict(jumper=14, trousers=22, pyjamas=16)[wt]; q.shear_stiffness = dict(jumper=4, trousers=9, pyjamas=6)[wt]; q.bending_stiffness = dict(jumper=.9, trousers=.55, pyjamas=.25)[wt]; q.tension_damping = q.compression_damping = 12; q.shear_damping = 12; q.bending_damping = 2.0
q.shrink_min = dict(jumper=-.055, trousers=-.05, pyjamas=-.065)[wt]; k = m.collision_settings; k.collision_quality = int(a["cq"]); k.distance_min = .003; k.use_self_collision = a["self"] == "1"; k.self_distance_min = .003; k.self_friction = 5
f0, f1 = int(round(float(a["a"]) * FPS)), int(round(TT[-1] * FPS)); K0 = int(round((float(a["a"]) - TT[0]) * 10)); m.point_cache.frame_start = f0; m.point_cache.frame_end = f1; s.frame_start, s.frame_end = f0, f1; out = []; n = len(v); buf = np.empty(n * 3, np.float32)
for fr_ in range(f0, (f0 + 60 if a["test"] == "1" else f1) + 1):
    s.frame_set(fr_)
    if (fr_ - f0) % 6 == 0: ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); ev.data.vertices.foreach_get("co", buf); out.append(buf.reshape(-1, 3).copy())
    if (fr_ - f0) % 60 == 0: d = np.linalg.norm(out[-1] - X[K0 + (fr_ - f0) // 6], axis=1); print("SIM", wt, fr_, "s", round(time.time() - t0, 1), "away mean/max", d.mean().round(4), d.max().round(4), flush=True)
out = np.array(out); out = np.concatenate([np.array(X[:K0]) + (out[10] - X[K0 + 10]), out]) if K0 > 0 else out; np.save(f"{R0}tmp_{wt}.npy", out); np.save(f"{R0}bones_{wt}.npy", np.array(X))
if a["test"] != "1": os.replace(f"{R0}tmp_{wt}.npy", f"{R0}cloth_{wt}.npy")
print("SAVED", out.shape, round(time.time() - t0, 1), "s; fastest point m/s", (np.linalg.norm(np.diff(out, axis=0), axis=2) * 10).max().round(2))
