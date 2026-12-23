"""Scratch: how many petals, flowers and seeds of the burst are in the picture at the end, 65 to 72.4 s, and how large (part of the picture, percent). No card needed."""
import sys, math
sys.path[:0] = ["/root/work/wideopen/bloom", "/root/work/wideopen/src"]
import bpy, numpy as np, look, eyes
look.empty(); look.RANGE = (3900, 4344); import api
h = api.load("final", trees=(), sky=False, joy=True, mats=False, trails=False); api.animate(h, 3900, 4344); S = bpy.context.scene; R = {}
for f in (3900, 3960, 4000, 4032, 4060, 4080, 4110, 4140, 4170, 4200, 4218, 4236, 4260, 4300, 4343):
    S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); P, Z = [], []
    for i in dg.object_instances:
        if not i.is_instance or i.object.type != "MESH": continue
        n = i.object.data.name
        if n not in R: q = np.zeros(len(i.object.data.vertices) * 3, np.float32); i.object.data.vertices.foreach_get("co", q); R[n] = float(np.linalg.norm(q.reshape(-1, 3), axis=1).max())
        s = i.matrix_world.col[0].length * R[n]
        if s > .003: P.append(i.matrix_world.translation[:]); Z.append(s)
    e = eyes.eye(f / 60); q = np.c_[np.array(P), np.ones(len(P))] @ np.linalg.inv(np.array(e["m"], float)).T; Z = np.array(Z); d = np.maximum(-q[:, 2], 1e-3); g = math.tan(math.radians(e["hfov"]) / 2)
    see = (q[:, 2] < -.05) & (np.abs(q[:, 0]) < d * g) & (np.abs(q[:, 1]) < d * g * 9 / 16); big = Z > .012; a = (Z / d / g) ** 2 * .5 * 16 / 9 * 100 * .3
    print(f"END {f} {f/60:5.2f} petals in the picture {int((see & big).sum()):4d}, small {int((see & ~big).sum()):4d}, cover about {a[see].sum():5.2f} % (before anything hides them)", flush=True)
