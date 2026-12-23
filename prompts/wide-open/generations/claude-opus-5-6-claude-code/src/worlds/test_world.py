"""tools/b light worlds/test_world.py -- 1 way:0.1,0.5,0.9 960x540 32 tag     pictures along the way (fractions), or views:0,1,2"""
import sys, math, importlib, time; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, clock, way, wkit, flight, numpy as np
from mathutils import Matrix, Vector
A = look.args(); n = int(A[0]); kind, _, what = A[1].partition(":"); res = tuple(int(x) for x in (A[2] if len(A) > 2 else "960x540").split("x")); spp = int(A[3]) if len(A) > 3 else 32; tag = A[4] if len(A) > 4 else f"w{n}"
look.empty(); bpy.context.scene.world = bpy.data.worlds.new("w"); bpy.context.scene.world.color = (0, 0, 0); t0 = time.time(); W = importlib.import_module(f"world{n}"); H = W.build("final"); wkit.put(n, H["col"]); print(f"BUILT {time.time() - t0:.1f} s, points", sum(len(o.data.vertices) for o in H["col"].all_objects if o.type == "MESH"))
o = bpy.data.collections.new("x"); nx = n + 1; col = wkit.collection("next"); wkit.sky(nx, col, [(-1, (.9, .4, .35)), (0, (1, .8, .6)), (1, (.5, .85, .8))]); wkit.put(nx, col)
X = wkit.jump(wkit.at(n, wkit.pose(H["path"][-1], *H["exit"])), wkit.at(nx, wkit.pose((0, 0, 0))))
for g in H["gates"]:
    wkit.aim_window(g, X, wkit.at(n, wkit.pose(H["path"][-1])).to_translation())
s = look.setup(res, spp); cam = look.camera()
for w in what.split(","):
    if kind == "views":
        f = round((way.ENTER[n] + 30)); m = wkit.at(n, H["views"][int(w)]); hf = 60
    else:
        f = round(way.ENTER[n] + float(w) * (way.ENTER[n + 1] - way.ENTER[n])); m = wkit.at(n, Matrix(flight.along(H["path"], H["exit"], way.gone(n, f) / way.length(n), n < 4).tolist())); hf = 78
    W.animate(H, f, f); m = m @ Matrix.Rotation(math.pi / 2, 4, "X"); cam.location = m.to_translation(); cam.rotation_quaternion = m.to_quaternion(); cam.data.lens = 18 / math.tan(math.radians(hf) / 2); look.shoot(f"look/worlds/{tag}/{kind}_{w}.jpg", f)
