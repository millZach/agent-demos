"""Stars that lead/shutter.py flags: a star we pass closely hardly moves itself, a wrong pair jumps far.   blender -b --factory-startup -t 2 -P space/star_pairs.py -- 2048 [...]"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, parts
F = [int(x) for x in sys.argv[sys.argv.index("--") + 1:]]; look.empty(); look.RANGE = (min(F), max(F)); p = parts.get("space", "scene"); S = p.build("final"); s = look.setup((2560, 1440), 64, blur=True, exr=True); look.SHOTS = [float(f) for f in F]; p.animate(S, min(F), max(F))
def snap(u):
    i = math.floor(u); s.frame_set(i, subframe=u - i); dg = bpy.context.evaluated_depsgraph_get(); r = {}
    for o in s.objects:
        if not o.name.startswith("space stars"): continue
        e = o.evaluated_get(dg); G = e.evaluated_geometry(); g = getattr(G, "pointcloud", None)
        if g is None: continue
        v = np.empty(len(g.points) * 3, np.float32); g.attributes["position"].data.foreach_get("vector", v); m = np.array(e.matrix_world); r[o.name] = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    return r, np.array(s.camera.evaluated_get(dg).matrix_world)[:3, 3]
for f in F:
    (A, a), (B, b) = snap(f - .25), snap(f + .25); print(f, f"we fly {np.linalg.norm(b - a):.1f} m while the shutter is open", flush=True)
    for k in A:
        x, y = A[k], B[k]
        if len(x) != len(y): print("  ", k, "number changes", len(x), len(y)); continue
        u, v = x - a, y - b; g = np.degrees(np.arccos(np.clip((u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1), -1, 1))); w = np.linalg.norm(x - y, axis=1); h = g > 25
        if h.any(): print("  ", k, f"{h.sum()} flagged: they themselves move at most {w[h].max():.2f} m, nearest distance to us {np.minimum(np.linalg.norm(u, axis=1), np.linalg.norm(v, axis=1))[h].max():.1f} m at most; all other stars move at most {w[~h].max():.2f} m")
