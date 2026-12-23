"""Do the people's assets still stand in the pose that people/api.py takes as their reference? No card: blender -b --factory-startup -t 4 -P lead/refcheck.py
For every seat and scene: the largest distance (mm) between a bone's resting place in the asset and the same joint in cast.ref(seat, REF). More than 2 mm = skin and eyes come apart."""
import os, sys; sys.path[:0] = [os.path.abspath("src"), os.path.abspath("people")]
import numpy as np, bpy
import look, cast; from body import BONES, IX
src = open("people/api.py").read(); REF = eval(src.split("REF = ", 1)[1].split(";", 1)[0]); CL = eval(src.split("CLOTHREF = ", 1)[1].split(";", 1)[0]); bad = 0
for ph in ("sit", "late"):
    for k in cast.SEATS:
        f = f"/root/work/wideopen/assets/people_{k}_{ph}.blend"
        if not os.path.exists(f): print(k, ph, "no asset"); continue
        c = look.append(f, f"people_{k}_{ph}")
        for x in c.objects:
            if x.type != "ARMATURE": continue
            n = x.name.split(f"people_{k}_{ph}_")[-1]; ref = (cast.ref if hasattr(cast, "ref") else cast.world)(k, (CL if n.startswith("cloth") else REF)[ph]); p = cast.person(k); d = []
            for b in BONES:
                j = ref[IX[b]][:3, :3] @ p.J[b] + ref[IX[b]][:3, 3]; q = x.data.bones.get(b)
                if q: d.append((float(np.linalg.norm(np.array(x.matrix_world @ q.head_local) - j)) * 1e3, b))
            d.sort(reverse=True); bad += d[0][0] > 2; print(f"REFCHECK seat {k} {ph:4s} {n:9s} largest {d[0][0]:6.1f} mm ({d[0][1]}), head {dict((b, a) for a, b in d).get('head', -1):6.1f} mm", "WRONG" if d[0][0] > 2 else "ok", flush=True)
print("REFCHECK DONE, wrong:", bad)
