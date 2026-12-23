"""Does Blender move the skin the way pose.py says?  python tools/blend.py --who alien alien/test_rig.py"""
import bpy, pathlib, sys, time, math
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import api, pose as P
bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); a = api.load("t", detail="low"); z = {k: v for w in ("head", "rest") for k, v in np.load(HERE / "cache" / f"listener_low_{w}.npz").items()}; print(f"load {time.time() - t:.1f} s", sorted(a.parts))
for name in ("stand", "raise_hand", "lean_pool", "drink"):
    t = time.time(); a.pose(name, halo_L=-.4 if name == "drink" else 0, blink=.5); M = P.pose(**{**P.POSES[name], "halo_L": -.4 if name == "drink" else 0, "blink": .5}); T = np.stack([M[n] for n in P.NAMES]); dg = bpy.context.evaluated_depsgraph_get(); err = {}
    for k, o in a.parts.items():
        V, I, W = z[k + "/v"], z[k + "/i"], z[k + "/w"]; W = np.round(W * 1000) * (W > .0015); W = W / W.sum(1, keepdims=True); want = sum(W[:, j:j + 1] * (np.einsum("nij,nj->ni", T[I[:, j], :3, :3], V) + T[I[:, j], :3, 3]) for j in range(I.shape[1])); e = o.evaluated_get(dg).to_mesh(); got = np.empty(len(V) * 3, "f4"); e.vertices.foreach_get("co", got); err[k] = float(np.abs(got.reshape(-1, 3) * 100 - want).max())
    e, d, u = P.eye_point(M); m = a.eye.matrix_world; print(f"{name}: largest difference in cm", {k: round(v, 4) for k, v in err.items()}, "| eye", np.round(np.array(m.translation) * 100 - e, 4), "looks", np.round(np.array(m.to_3x3() @ __import__('mathutils').Vector((0, 0, -1))) - d, 5), "up", np.round(np.array(m.to_3x3() @ __import__('mathutils').Vector((0, 1, 0))) - u, 5), f"{time.time() - t:.2f} s")
