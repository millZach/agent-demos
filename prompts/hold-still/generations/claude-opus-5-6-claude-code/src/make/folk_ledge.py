"""where people can stand on our trunk: folk_ledge.py -- <second> out/name [file=trunk_1913] [top=9] : casts one ray per 4 pixels of the film's picture at that second on the lower trunk and the ground -> name.npz (P world points, N normals, hit) and name.jpg (shaded, compass and height as tint)"""
import bpy, sys, os, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, film, ground; from mathutils import Vector; from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; kw = dict(x.split("=") for x in a if "=" in x); a = [x for x in a if "=" not in x]; bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time(); fn = kw.get("file", "trunk_1913"); lo, top = float(kw.get("low", -3)), float(kw.get("top", 9)); at, yaw, pitch, lens = film.camera(float(a[0]))
with bpy.data.libraries.load(f"/root/work/holdstill/share/{fn}.blend") as (x, y): y.collections = [c for c in x.collections if c == fn]
C = y.collections[0]; bpy.context.scene.collection.children.link(C); V, F, o_ = [], [], 0
for o in C.all_objects:
    if o.type != "MESH": continue
    me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation); me.calc_loop_triangles(); f = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", f); f = f.reshape(-1, 3); z = v[f[:, 0], 2]; f = f[(z > lo) & (z < top)]; print(o.name, len(v), len(f), v.min(0).round(1), v.max(0).round(1), [m.type for m in o.modifiers])
    if len(f): u, f = np.unique(f, return_inverse=True); V.append(v[u]); F.append(f.reshape(-1, 3) + o_); o_ += len(u)
V, F = np.concatenate(V), np.concatenate(F); T = BVHTree.FromPolygons(V.tolist(), F.tolist()); print("tree", len(F), round(time.time() - t0, 1), "s", flush=True)
np.savez_compressed(a[1] + "_mesh.npz", V=V.astype(np.float32), F=F.astype(np.int32))
W, H = 640, 360; f = lens / 36 * W; ya, p = math.radians(yaw), math.radians(pitch); d = np.array([math.sin(ya) * math.cos(p), math.cos(ya) * math.cos(p), math.sin(p)]); r = np.array([math.cos(ya), -math.sin(ya), 0]); u = np.cross(r, d); P = np.full((H, W, 3), np.nan, np.float32); N = np.zeros((H, W, 3), np.float32); hit = np.zeros((H, W), np.uint8)
for i in range(H):
    for j in range(W):
        q = d * f + r * (j + .5 - W / 2) - u * (i + .5 - H / 2); q = q / np.linalg.norm(q); c, n, k, e = T.ray_cast(Vector(at), Vector(q), 60)
        s = np.arange(4, 40, .5); X = at + q * s[:, None]; g = X[:, 2] - ground.height(X[:, 0], X[:, 1]); m = np.flatnonzero(g < 0); eg = 99
        if len(m) and m[0]: b = m[0]; eg = s[b - 1] + .5 * g[b - 1] / (g[b - 1] - g[b])
        if c is not None and e < eg: P[i, j], N[i, j], hit[i, j] = c, n, 1
        elif eg < 90: P[i, j], N[i, j], hit[i, j] = at + q * eg, (0, 0, 1), 2
np.savez_compressed(a[1] + ".npz", P=P, N=N, hit=hit, cam=np.array([*at, yaw, pitch, lens])); print("done", round(time.time() - t0, 1), "s")
