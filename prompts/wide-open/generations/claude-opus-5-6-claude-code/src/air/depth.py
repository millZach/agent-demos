"""How many of our thin layers lie behind one another in each picture point? Also the invisible ones, they use up transparent bounces (32 in the scene, black beyond). Processor only, no queue.
blender -b --factory-startup -t 4 -P air/depth.py -- 11,14.6,15.5"""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, math, numpy as np, look, eyes, api
from mathutils import Vector
from mathutils.bvhtree import BVHTree
look.empty(); cam = look.camera(); h = api.load(jewels=False); o = h["thin"]; W, H = 128, 72
for t in [float(x) for x in look.args()[0].split(",")]:
    e = eyes.eye(t); look.aim(cam, e); api.set_time(h, t); bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get(); m = o.evaluated_get(d).to_mesh(); n = len(m.vertices); co = np.zeros(n * 3, "f"); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3); f = np.zeros(len(m.loops), "i"); m.loops.foreach_get("vertex_index", f); f = f.reshape(-1, 4); kind = np.zeros(n, "f"); m.attributes["kind"].data.foreach_get("value", kind)
    q = co[f]; area = np.linalg.norm(np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]), axis=1); f = f[area > 1e-10]; fk = kind[f[:, 0]].astype(int); tree = BVHTree.FromPolygons(co.tolist(), f.tolist()); M = np.array(e["m"]); tx = math.tan(math.radians(e["hfov"] / 2)); cnt = np.zeros((H, W, 5), int); W_ = {}
    for y in range(H):
        for x in range(W):
            v = Vector(M[:3, :3] @ np.array(((2 * (x + .5) / W - 1) * tx, (1 - 2 * (y + .5) / H) * tx * 9 / 16, -1.0))).normalized(); p = Vector(M[:3, 3])
            for k in range(90):
                hit = tree.ray_cast(p, v, 14.0)
                if hit[0] is None: break
                cnt[y, x, fk[hit[2]]] += 1; W_.setdefault((y, x), []).append(hit[2]); p = hit[0] + v * 2e-4
    s = cnt.sum(2); b = np.unravel_index(s.argmax(), s.shape); print("DEPTH", t, "most", int(s.max()), "over 16:", int((s > 16).sum()), "over 30:", int((s > 30).sum()), "of", W * H, "| worst point holds pane, dust, lace, pot, column:", cnt[b].tolist(), "| most of each:", cnt.reshape(-1, 5).max(0).tolist(), flush=True)
    mid = np.zeros(n * 3, "f"); m.attributes["mid"].data.foreach_get("vector", mid); mid = mid.reshape(-1, 3); who = {}
    for (y, x), L in W_.items():
        if len(L) > 16:
            for i in L:
                if fk[i] == 2: key = tuple(np.round(mid[f[i, 0]], 2).tolist()); who[key] = who.get(key, 0) + 1
    print("   crowded by flower centres:", sorted(who.items(), key=lambda q: -q[1])[:5], flush=True); o.evaluated_get(d).to_mesh_clear()
