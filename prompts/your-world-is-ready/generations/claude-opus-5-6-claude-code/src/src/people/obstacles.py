"""obstacles.py: what stands on the square between knee and chest height, out of the city's own scene -> cache/people/ground.npz (cells of 5 cm, with the name of the thing)
    ./W -m 5 -t 4 src/people/obstacles.py          then check_poles.py says who walks or stands in it"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np

from common import look

t0 = time.time()
sc = look.fresh()
from city import hang, houses, mats, props, street  # noqa: E402
for m in (mats, houses, hang):
    m.reset()
props.build(sc, 0.0, "draft")
print("built", round(time.time() - t0, 1), "s", len(sc.objects), "objects", flush=True)
bpy.context.view_layer.update()
names, out = [], {}
mesh = {}
for i in bpy.context.evaluated_depsgraph_get().object_instances:
    o = i.object
    if o.type not in ("MESH", "CURVE", "FONT"):
        continue
    M = np.array(i.matrix_world)
    bb = np.array([list(b) for b in o.bound_box]) @ M[:3, :3].T + M[:3, 3]
    lo, hi = bb.min(0), bb.max(0)
    if hi[2] < .45 or lo[2] > 1.7 or hi[0] < -26 or lo[0] > 26 or hi[1] < -72 or lo[1] > 1 or (hi[0] - lo[0] > 40 and hi[1] - lo[1] > 40):
        continue
    d = o.data
    if o.type != "MESH" or not len(d.vertices):
        continue
    if d.name not in mesh:
        V = np.empty(len(d.vertices) * 3, "f4"); d.vertices.foreach_get("co", V)
        E = np.empty(len(d.edges) * 2, "i4"); d.edges.foreach_get("vertices", E)
        mesh[d.name] = V.reshape(-1, 3), E.reshape(-1, 2)
    V, E = mesh[d.name]
    V = V @ M[:3, :3].T + M[:3, 3]
    a, b = V[E[:, 0]], V[E[:, 1]]
    k = ~((np.maximum(a[:, 2], b[:, 2]) < .35) | (np.minimum(a[:, 2], b[:, 2]) > 1.6))
    a, b = a[k], b[k]
    if not len(a):
        continue
    n = np.ceil(np.linalg.norm(b - a, axis=1) / .03).astype(int) + 1
    r = np.repeat(np.arange(len(a)), n)
    w = (np.arange(len(r)) - np.repeat(np.cumsum(n) - n, n)) / np.maximum(n[r] - 1, 1)
    P = a[r] + (b[r] - a[r]) * w[:, None]
    P = P[(P[:, 2] > .35) & (P[:, 2] < 1.6)]
    names.append(o.name)
    for c in {tuple(x) for x in np.floor(P[:, :2] / .05).astype(int)}:
        out.setdefault(c, len(names) - 1)
C = np.array(list(out), int); I = np.array(list(out.values()))
np.savez("/root/worlds/cache/people/ground.npz", c=C, i=I, names=np.array(names))
from collections import Counter  # noqa: E402
print(len(C), "cells of", len(names), "things:", Counter(n.split(".")[0] for n in names).most_common(40), round(time.time() - t0, 1), "s", flush=True)
