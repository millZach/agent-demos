"""measures how far the first thing is on the ray through the moth's point of light, in the real scene. Needs no card.
    ./W -m 5 -t 4 src/kitchen/sparkfit.py rays 1/2       -> cache/kitchen/spark_rays_1.npz : seconds, distance for the ray itself and for rays beside it, what was hit
    ./W -m 5 -t 4 src/kitchen/sparkfit.py free 1/2       how near is the lamp of spark.py to anything (every second picture)"""
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

from common import look, move
from kitchen import scene, spark

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
what, (i, k) = a[0], [int(x) for x in a[1].split("/")]
T = np.round(np.concatenate([np.arange(8.6333, 11.05, 1 / 60), [11.5, 12.0, 12.8]]), 4)
if what == "free":
    T = T[::2]
T = T[len(T) * (i - 1) // k:len(T) * i // k]
s0 = time.time()
sc = look.fresh()
move.begin(T[0], True)
scene.load(sc, float(T[0]), "move")
print("SPARK built in", round(time.time() - s0), "s", flush=True)
OFF = [(0, 0)] + [(r * np.cos(w), r * np.sin(w)) for r in (.015, .04, .07) for w in np.linspace(0, 2 * np.pi, 9)[:-1]]
D, N = [], []
for t in T:
    t = float(t)
    move.step(t, 0, 60)
    for ob, f in move.OBJ:
        ob.matrix_world = move._m(f(t))
    for ob, f in move.LOC:
        ob.location = [float(x) for x in f(t)]
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    o, d, r, u = spark.ray(t)
    if what == "rays":
        row, nm = [], []
        for x, y in OFF:
            ok, p, _, _, ob, _ = sc.ray_cast(dg, Vector(o + r * x + u * y), Vector(d), distance=30)
            row.append((np.array(p) - o - r * x - u * y) @ d if ok else 30.0)
            nm.append(ob.name if ok else "-")
        D.append(row), N.append(nm[0])
        print(f"SPARK {t:.3f} {row[0]:.3f} {nm[0]:16s} beside {min(row[1:9]):.3f} {min(row[9:17]):.3f} {min(row[17:]):.3f} {nm[1 + int(np.argmin(row[1:]))]}", flush=True)
    else:
        P, near = Vector(spark.at(t)), []
        for ob in sc.objects:
            if ob.type != "MESH" or ob.hide_render:
                continue
            e = ob.evaluated_get(dg)
            M = e.matrix_world
            q = M.inverted_safe() @ P
            lo, hi = np.array(e.bound_box).min(0), np.array(e.bound_box).max(0)
            if np.linalg.norm(np.array(M.to_3x3() @ (Vector(np.clip(q, lo, hi)) - q))) > .12:
                continue
            ok, c, _, _ = e.closest_point_on_mesh(q)
            if ok:
                near.append(((M @ c - P).length, ob.name))
        near.sort()
        print(f"FREE {t:.3f} " + "  ".join(f"{1000 * a:.0f} mm {b}" for a, b in near[:3]), flush=True)
if what == "rays":
    np.savez(f"/root/worlds/cache/kitchen/spark_rays_{i}.npz", T=T, D=np.array(D), N=np.array(N))
print("SPARK done", round(time.time() - s0), "s", flush=True)
