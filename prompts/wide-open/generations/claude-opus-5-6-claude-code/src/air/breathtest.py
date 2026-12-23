"""Does the floor really breathe? Builds the room with maloca and air only, keys it as the film does and measures heights. Processor only.
ONLY=maloca,air LOOSE=1 blender -b --factory-startup -t 4 -P air/breathtest.py"""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, parts
look.empty(); look.RANGE = (500, 1300); r = parts.get("room", "scene"); S = r.build("rough"); r.animate(S, 500, 1300); obs = [o for o in bpy.data.objects if o.name.startswith("maloca") and o.type == "MESH"]; pick = [o for o in obs if any(w in o.name for w in ("floor", "plank", "nail"))][:2] + [o for o in obs if "mat" in o.name][:2] + [o for o in obs if "post" in o.name][:2] + [o for o in obs if any(w in o.name for w in ("candle", "drum", "pot"))][:3]; ref = {}
for f in (520, 600, 640, 660, 680, 700, 720, 900, 1200, 1290):
    bpy.context.scene.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); row = []
    for o in pick:
        e = o.evaluated_get(d); m = e.to_mesh(); n = len(m.vertices); c = np.zeros(n * 3, "f"); m.vertices.foreach_get("co", c); c = c.reshape(-1, 3); M = np.array(e.matrix_world); w = c @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); b = ref.setdefault(o.name, w); row.append(f"{o.name[7:19]} {1000 * float(np.abs(w - b).max()) if len(w) == len(b) else -1:.1f}")
    print("BREATH", f, "largest move in mm:", ", ".join(row), flush=True)
from mathutils.kdtree import KDTree
def world(o, d):
    e = o.evaluated_get(d); m = e.to_mesh(); c = np.zeros(len(m.vertices) * 3, "f"); m.vertices.foreach_get("co", c); M = np.array(e.matrix_world); e.to_mesh_clear(); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
fl = [o for o in obs if o.name.startswith("maloca_floor")][0]; things = [o for o in obs if o.get("air_breathes") or any(w in o.name for w in ("mat_", "candle", "drum", "pot", "cloth", "basket", "bowl"))]; bpy.context.scene.frame_set(520); d = bpy.context.evaluated_depsgraph_get(); F0 = world(fl, d); T0 = {o.name: world(o, d) for o in things}; k = KDTree(len(F0)); [k.insert((p[0], p[1], 0), i) for i, p in enumerate(F0)]; k.balance(); near = {n: np.array([k.find((p[0], p[1], 0))[1] for p in w[::max(1, len(w) // 1500)]]) for n, w in T0.items()}
for f in (720, 900, 1200):
    bpy.context.scene.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); dF = (world(fl, d) - F0)[:, 2]; bad = []
    for o in things:
        w0 = T0[o.name]; s = max(1, len(w0) // 1500); lift = (world(o, d) - w0)[::s, 2] - dF[near[o.name]]; bad.append((float(lift.min()) * 1000, o.name[7:]))
    print("SINK", f, "floor rises more than the thing on it, mm, worst five:", [(round(a, 1), n) for a, n in sorted(bad)[:5]], flush=True)
