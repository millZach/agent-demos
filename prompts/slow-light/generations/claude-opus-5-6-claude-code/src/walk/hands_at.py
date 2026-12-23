"""Where our hands lie on the two stones at the pool, so that nothing is broken off under a finger. Writes out/walk/hands_on.npz: points of the skin in metres, per moment.
  python tools/blend.py --need-gb 2.5 --who walk walk/hands_at.py"""
import pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / q) for q in ("take", "src", "land", "walk")] + [str(ROOT)]
import bpy, film
c = film.Copies(); us = film.Us(c, False, None, False, True); H = film.load_api("hand"); us.hands = H.follow(us.seen, detail="bare"); out = {}
for t in (21.4, 21.7, 22.0, 22.25, 22.5, 22.75, 23.0, 23.15, 23.3, 23.4, 23.5, 23.6, 23.7, 23.8, 23.9, 24.0, 24.2):
    us.set(t); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for n, o in us.hands.parts.items():
        if "skin" not in n and "nail" not in n: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co); M = np.array(o.matrix_world); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear(); P = P[P[:, 2] < -6.25]; out[f"{t}/{n}"] = P.astype("f4"); print(t, n, len(P), np.round(P.min(0), 3) if len(P) else "", np.round(P.max(0), 3) if len(P) else "", flush=True)
(ROOT / "out" / "walk").mkdir(parents=True, exist_ok=True); np.savez(ROOT / "out" / "walk" / "hands_on.npz", **out)
