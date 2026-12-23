"""Builds one world and keys it without a picture, on the processor: does everything run, do gates and greeters move? blender -b -t 4 -P worlds2/dry.py -- 4      (writes worlds2/_data/dry<n>.npz: the creatures' poses)"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import time
import bpy, look
from kit import *
import api
n = int(look.args()[0]); t0 = time.time(); look.empty(); H = api.build(n, "final"); W = H["W"]; t1 = time.time(); api.animate(H, n, 2500, 2540); api.animate(H, n, int(way.ENTER[n]) - 80, int(way.ENTER[n + 1]) + 2); s = bpy.context.scene; out = {}
print(f"DRY {n}: built {t1 - t0:.1f} s, keyed {time.time() - t1:.1f} s, {points(W.c)} points, {look.memory():.1f} GB", flush=True)
for g in W.greet:
    o = g["o"] if isinstance(g, dict) else g[1]; me = g["o"] if isinstance(g, dict) else g[0][0]
    if o.type == "EMPTY" and isinstance(g, dict): continue
    for d in (-40, -20, -5, 10, 25, 40):
        s.frame_set(int(way.ENTER[n] + .5) + d); K = me.data.shape_keys.key_blocks; b = sorted(((k.value, k.name) for k in K if k.name != "Basis"), reverse=True)[:3]; print("DRY", o.name, f"{d:+d}", "turn %.0f" % (math.degrees(o.rotation_euler[2]) % 360), "at", [round(v, 2) for v in o.location], "sum %.3f" % sum(k.value for k in K if k.name != "Basis"), [(a, round(v, 2)) for v, a in b], flush=True)
if n in (4, 6):
    for me in W.greet[0][0]:
        V = np.empty(len(me.data.vertices) * 3, np.float32); F = np.empty(len(me.data.loops), np.int32); me.data.loops.foreach_get("vertex_index", F); out[me.name.split("_")[-1] + "_n"] = np.array([len(p.vertices) for p in me.data.polygons][:1]); out[me.name.split("_")[-1] + "_f"] = F
        for k in ("rest", "p0", "p3", "p9"):
            me.data.shape_keys.key_blocks[k].data.foreach_get("co", V); out[me.name.split("_")[-1] + "_" + k] = V.reshape(-1, 3).copy()
    np.savez_compressed(f"{HERE}/worlds2/_data/dry{n}.npz", **out)
print("DRY ok", n)
