"""Scratch: the climb in numbers, no picture. For every 2nd frame: how many pieces are in the picture, the largest (degrees), who is still ahead late.
CUDA_VISIBLE_DEVICES= BLOOM_TRY=_try nice blender -b --factory-startup -t 4 -P bloom/probe.py"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/bloom", "/root/work/wideopen/src"]
import bpy, numpy as np, look, eyes
look.empty(); look.RANGE = (1650, 1790); import api
h = api.load("final", trees=(), sky=True, joy=False, mats=False, trails=False); api.animate(h, 1650, 1790); S = bpy.context.scene; R = {}; last = {}
for f in range(1650, 1791, 4 if "coarse" in sys.argv else 2):
    S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); P, Z = [], []
    for i in dg.object_instances:
        if not i.is_instance or i.object.type != "MESH": continue
        n = i.object.data.name
        if n not in R: q = np.zeros(len(i.object.data.vertices) * 3, np.float32); i.object.data.vertices.foreach_get("co", q); R[n] = float(np.linalg.norm(q.reshape(-1, 3), axis=1).max())
        m = i.matrix_world; s = m.col[0].length * R[n]
        if s > 1e-4: P.append(m.translation[:]); Z.append(s)
    e = eyes.eye(f / 60); m = np.array(e["m"], float); q = (np.c_[np.array(P), np.ones(len(P))] @ np.linalg.inv(m).T)[:, :3]; Z = np.array(Z); d = -q[:, 2]; g = math.tan(math.radians(e["hfov"]) / 2); dd = np.maximum(d, 1e-3)
    see = (d > .02) & (np.abs(q[:, 0]) < dd * g + Z) & (np.abs(q[:, 1]) < dd * g * 9 / 16 + Z); a = np.degrees(2 * np.arctan(Z / np.maximum(np.linalg.norm(q, axis=1), .01))) * see; big = Z > .008
    print(f"CLIMB {f} {f/60:5.2f} eye {m[2,3]:5.2f} m | in picture: petals {int((see & big).sum()):4d} dust {int((see & ~big).sum()):5d} | largest {np.sort(a)[-3:].round(1)} deg | nearest petal {np.linalg.norm(q[see & big], axis=1).min() if (see & big).any() else 99:.2f} m | highest {np.array(P)[:, 2].max():.1f} m", flush=True)
