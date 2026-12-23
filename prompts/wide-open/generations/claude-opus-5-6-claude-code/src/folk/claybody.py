"""Grey bodies in their poses, meshed straight from the parts (no clothes): py/bin/python folk/claybody.py out.npz who:kind:ph ..."""
import sys, time
import numpy as np
import fcore as core, crew, quick
from fbody import pose_parts
import os
YAW = float(os.environ.get("YAW", 0)); out = {}; t = time.time()
for i, a in enumerate(sys.argv[2:]):
    w, k, ph = a.split(":"); ph = float(ph); V, F = [], []; n = 0
    for who, kind, M in ([(w, k, np.eye(4))] + ([(crew.CHILD, "held", crew.childplace(w, ph))] if k == "lift" else [])):
        p = crew.person(who); P, G = p.parts(head=True, fine=False, hands="simple"); Q, H = pose_parts(P, G, crew.bones(who, kind, ph)); v, f = core.mesh(Q, H, *core.bounds(Q, .02), .0085 * max(.8, p.u), 2); V.append(v @ M[:3, :3].T + M[:3, 3]); F.append(f + n); n += len(v)
    V, F = np.concatenate(V), np.concatenate(F); out.update({f"v{i}": V, f"f{i}": F, f"k{i}": np.zeros(len(V), int)}); print(a, len(V), "%.1f..%.2f" % (V[:, 2].min(), V[:, 2].max()), "%.0f s" % (time.time() - t), flush=True)
np.savez(sys.argv[1], **out)
if len(sys.argv) > 2:
    n = len(sys.argv) - 2; quick.sheet(sys.argv[1].replace("folk/cache/clay_", "look/folk/").replace(".npz", ".jpg"), [dict(V=out[f"v{i}"], F=out[f"f{i}"], yaw=YAW, box=(-.95, -.08, .95, 2.45 if ":lift" not in sys.argv[2 + i] else 2.85)) for i in range(n)], min(8, n), 250, 340)
