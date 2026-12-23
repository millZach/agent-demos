"""After every change of cast.py (no card, 15 s): blender -b --factory-startup -t 2 -P people/posecheck.py
Compares the pose api.py takes as reference (cast.ref) with the assets: every joint, and the head's place and turn fitted from the head's own points."""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import numpy as np, bpy, cast; from body import BONES, IX
R = "/root/work/wideopen"; bad = 0
for ph, t, tc in (("sit", 4.0, 4.0), ("late", 60.0, 66.0)):
    for k in cast.SEATS:
        with bpy.data.libraries.load(f"{R}/assets/people_{k}_{ph}.blend") as (a, b):
            b.objects = [n for n in a.objects if n.endswith(("_rig", "_clothrig", "_head"))]
        p = cast.person(k); r = {}
        for o in b.objects:
            n = o.name.split(f"people_{k}_{ph}_")[-1].split(".")[0]
            if o.type == "ARMATURE":
                W = cast.ref(k, tc if n == "clothrig" else t); r[n] = max(float(np.linalg.norm(np.array(o.data.bones[b].head_local) - W[IX[b]][:3, :3] @ p.J[b] - W[IX[b]][:3, 3])) * 1e3 for b in BONES)
            elif n == "head":
                hd = np.load(f"{R}/people/cache/fullhead{k}.npz"); i = np.flatnonzero(hd["v"][:, 2] > 0); X = hd["v"][i] * float(hd["hs"]) + hd["hc"]; Y = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", Y); Y = Y.reshape(-1, 3)[i].astype(float); W = cast.ref(k, t)[IX["head"]]; r["head points"] = float(np.abs(X @ W[:3, :3].T + W[:3, 3] - Y).max()) * 1e3
                now = cast.world(k, t)[IX["head"]]; r["(pose of today)"] = float(np.abs(X @ now[:3, :3].T + now[:3, 3] - Y).max()) * 1e3
        w = max(v for n, v in r.items() if n[0] != "("); bad += w > .5; print("POSE", k, ph, {n: round(v, 2) for n, v in r.items()}, "WRONG" if w > .5 else "ok", flush=True)
print("POSE DONE, wrong:", bad)
