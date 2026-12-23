"""Scratch: the golden heart of the climb, old against trial: light of the gold (area seen) within 3, 6, 12, 25 degrees of the middle."""
import sys, math
sys.path[:0] = ["/root/work/wideopen/bloom", "/root/work/wideopen/src"]
import bpy, numpy as np, look, eyes
look.empty(); look.RANGE = (1650, 1790); import api
h = api.load("final", trees=(), sky=True, joy=False, mats=False, trails=False); api.animate(h, 1650, 1790); S = bpy.context.scene
for f in (1668, 1680, 1686, 1692, 1698, 1704, 1710, 1716, 1722, 1728, 1734, 1740, 1746, 1752, 1758):
    S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); P, Z = [], []
    for i in dg.object_instances:
        if i.is_instance and i.object.type == "MESH":
            s = i.matrix_world.col[0].length
            if 1e-5 < s < .009: P.append(i.matrix_world.translation[:]); Z.append(s)
    e = eyes.eye(f / 60); q = np.c_[np.array(P), np.ones(len(P))] @ np.linalg.inv(np.array(e["m"], float)).T; Z = np.array(Z); d = np.linalg.norm(q[:, :3], axis=1); a = np.degrees(np.arccos(np.clip(-q[:, 2] / d, -1, 1))); L = (Z / d) ** 2 * 1e6
    print("GOLD", f, " ".join(f"<{x}: {L[a < x].sum():6.1f}" for x in (3, 6, 12, 25)), f"| grains in 40 deg {int((a < 40).sum())}", flush=True)
