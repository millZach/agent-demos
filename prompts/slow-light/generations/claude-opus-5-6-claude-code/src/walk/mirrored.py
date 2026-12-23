"""Where on the water the eye finds our mirrored face and ears, from 22.9 to 25.0 s, so that nothing floats over them. Writes out/walk/mirrored.npz: per moment the outline as triangles (x, y in metres).
  python tools/blend.py --need-gb 2.5 --who walk walk/mirrored.py"""
import pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / q) for q in ("take", "src", "land", "walk")] + [str(ROOT)]
import bpy, plan
import film
W = plan.WATER; c = film.Copies(); us = film.Us(c, False, None, False, True); out = {}
for t in np.arange(22.9, 25.01, .1):
    t = round(float(t), 2); us.set(t); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); E = np.array(plan.eye(t)[0], float); keep = []
    for k, o in us.mirror.parts.items():
        if not any(q in k for q in ("head", "halo")): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices); co = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", co); M = np.array(o.matrix_world); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, "i4"); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
        a, b = E[2] - W, np.maximum(P[:, 2] - W, 1e-3); Q = E[:2] + (P[:, :2] - E[:2]) * (a / (a + b))[:, None]; keep.append(Q[T].astype("f4")); ev.to_mesh_clear()
    q = np.concatenate(keep); out[str(t)] = q; lo, hi = q.min((0, 1)), q.max((0, 1)); print(t, "face and ears x %.3f to %.3f, y %.3f to %.3f" % (lo[0], hi[0], lo[1], hi[1]), sorted(us.mirror.parts) if t < 22.95 else "", flush=True)
(ROOT / "out" / "walk").mkdir(parents=True, exist_ok=True); np.savez_compressed(ROOT / "out" / "walk" / "mirrored.npz", **out)
