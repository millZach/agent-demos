"""What of ours is still in the picture at the end of the room? Processor only. blender ... -P air/leftover.py -- 29.0,29.4,29.6,29.8"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, numpy as np, look, eyes, api
look.empty(); ts = [float(x) for x in look.args()[0].split(",")]; look.RANGE = (int(min(ts) * 60), int(max(ts) * 60)); cam = look.camera(); h = api.load()
for t in ts:
    e = eyes.eye(t); look.aim(cam, e); api.set_time(h, t); bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get(); M = np.linalg.inv(np.array(e["m"])); tx = math.tan(math.radians(e["hfov"] / 2)); inside = lambda w: (lambda v: (v[:, 2] < -.02) & (np.abs(v[:, 0]) < -v[:, 2] * tx * 1.05) & (np.abs(v[:, 1]) < -v[:, 2] * tx * 9 / 16 * 1.05))(w @ M[:3, :3].T + M[:3, 3]); o = h["thin"].evaluated_get(d); m = o.to_mesh(); n = len(m.vertices); c = np.zeros(n * 3, "f"); m.vertices.foreach_get("co", c); c = c.reshape(-1, 3); k = np.zeros(n, "f"); m.attributes["kind"].data.foreach_get("value", k); a = np.zeros(n, "f"); m.attributes["alpha"].data.foreach_get("value", a); s = inside(c); o.to_mesh_clear(); r = {}
    for i in d.object_instances:
        if i.is_instance and i.parent and i.parent.name.startswith("air") and abs(i.matrix_world.to_scale()[0]) > 1e-5: r.setdefault(i.parent.name, []).append(list(i.matrix_world.translation))
    print("LEFT", t, "our height", round(float(e["m"][2][3] if not hasattr(e["m"], "shape") else e["m"][2, 3]), 2), "in the picture: dust points", int((s & (k == 1)).sum()), "visible column points", int((s & (k == 4) & (a > .001)).sum()), {q: int(inside(np.array(v)).sum()) for q, v in r.items()}, "haze", api.values(t)["haze"], "smoke", api.values(t)["smoke"], flush=True)
