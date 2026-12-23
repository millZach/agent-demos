"""Does anything of the burst cover a face, 58.5 to 64.4 s? Numbers, no picture, needs no card (10 s):
  python tools/farm.py --who bloom -- bash -c "CUDA_VISIBLE_DEVICES= nice blender -b --factory-startup -t 4 -P bloom/faces.py"          BLOOM_TRY=_try in front of blender: the trial build"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/bloom", "/root/work/wideopen/src"]
import bpy, numpy as np, look, eyes, flight
look.empty(); look.RANGE = (3506, 3866); import api
h = api.load("final", trees=(), sky=False, joy=True, mats=False, trails=False); api.animate(h, 3506, 3866); S = bpy.context.scene; R = {}; NAME = [2, 3, 4, 5, 6, 7, 8, 9, "man"]; total = 0
for f in range(3510, 3865, 6):
    S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); P, Z = [], []
    for i in dg.object_instances:
        if not i.is_instance or i.object.type != "MESH": continue
        n = i.object.data.name
        if n not in R: q = np.zeros(len(i.object.data.vertices) * 3, np.float32); i.object.data.vertices.foreach_get("co", q); R[n] = float(np.linalg.norm(q.reshape(-1, 3), axis=1).max())
        m = i.matrix_world; s = m.col[0].length * R[n]
        if s > .003: P.append(m.translation[:]); Z.append(s)
    e = eyes.eye(f / 60); m = np.array(e["m"], float); E = m[:3, 3]; P, Z = np.array(P), np.array(Z); v = P - E; d = np.linalg.norm(v, axis=1); out = []
    for k, H in zip(NAME, flight.heads(f / 60)):
        w = H - E; D = np.linalg.norm(w); q = np.linalg.inv(m) @ np.array([*H, 1.]); g = math.tan(math.radians(e["hfov"]) / 2)
        if q[2] > -.05 or abs(q[0] / -q[2]) > g or abs(q[1] / -q[2]) > g * 9 / 16: continue
        hit = (d < D) & (np.arccos(np.clip(v @ w / (d * D), -1, 1)) < math.atan2(.085, D) + .7 * Z / d); n = int((hit & (Z > .012)).sum()); total += n
        if hit.any(): out.append(f"{k}: {n} petals or leaves, {int(hit.sum()) - n} small")
    if out: print(f"FACE {f} {f/60:5.2f}", " | ".join(out), flush=True)
print("FACE petals or leaves on faces, all checked frames together:", total)
