"""Through the real loader: does the skin of the head stand where eyes, teeth and hair stand? No card, 30 s.   blender -b --factory-startup -t 2 -P people/headcheck.py -- frame ..."""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import numpy as np, bpy, cast, api, look; from body import IX
fr = [int(x) for x in sys.argv[sys.argv.index("--") + 1:]]; look.RANGE = (min(fr), max(fr)); q = type("Q", (), dict(preview=True, name="preview"))(); bad = 0
try:
    h = api.load(q, seats=(2, 3, 4, 5, 6, 7, 8, 9))
except Exception:
    h = api.load("preview", seats=(2, 3, 4, 5, 6, 7, 8, 9))
api.animate(h, min(fr), max(fr))
for f in fr:
    bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); r = {}
    for (k, ph), o in h["sets"].items():
        if (ph == "late") != (f / 60 > api.SPLIT): continue
        p = cast.person(k); hd = np.load(f"{api.ROOT}/people/cache/fullhead{k}.npz"); i = np.flatnonzero((hd["v"][:, 2] > .07)); X = hd["v"][i] * float(hd["hs"]) + hd["hc"]; m = o["head"].evaluated_get(dg); Y = np.empty(len(m.data.vertices) * 3, np.float32); m.data.vertices.foreach_get("co", Y); Y = Y.reshape(-1, 3)[i].astype(float); Mw = np.array(m.matrix_world); Y = Y @ Mw[:3, :3].T + Mw[:3, 3]
        T = np.array(o["teeth"].evaluated_get(dg).matrix_world); Z = (X - p.hc) @ T[:3, :3].T + T[:3, 3]; r[k] = round(float(np.median(np.linalg.norm(Y - Z, axis=1))) * 1e3, 1)
    bad += max(r.values()) > 3; print("HEAD frame", f, "skin of the skull to the teeth's own frame, mm:", r, flush=True)
print("HEAD DONE, wrong frames:", bad)
