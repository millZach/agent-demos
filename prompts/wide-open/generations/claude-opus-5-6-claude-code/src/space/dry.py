"""Builds and keys the scene without a picture (processor only, 4 threads): finds mistakes without waiting for a card.
  blender -b --factory-startup -t 4 --python-exit-code 3 -P space/dry.py -- 1885 2130"""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts
a, b = map(int, look.args()[:2]); t = time.time(); look.empty(); look.RANGE = (a, b); p = parts.get("space", "scene"); S = p.build("final" if "final" in look.args() else "rough"); print(f"built {time.time() - t:.1f} s"); t = time.time(); look.setup((960, 540), 16); p.animate(S, a, b); print(f"keyed {time.time() - t:.1f} s")
t = time.time(); bpy.context.scene.frame_set((a + b) // 2); d = bpy.context.evaluated_depsgraph_get(); n = sum(1 for _ in d.object_instances); u = {}
for o in d.objects:
    k = len(getattr(o.data, "vertices", None) or getattr(o.data, "points", None) or []) if o.data else 0; u[o.name] = k
print(f"frame {time.time() - t:.1f} s, instances {n}, points {sum(u.values())}, memory {look.memory():.1f} GB"); print(sorted(u.items(), key=lambda x: -x[1])[:12]); print("morpho", type(S.get("morpho")).__name__, "hand", type(S.get("hand")).__name__, "house", type(S.get("house")).__name__)
if "profile" in look.args():
    import cProfile, pstats, io
    look.empty(); pr = cProfile.Profile(); pr.enable(); S = p.build("rough"); pr.disable(); f = io.StringIO(); pstats.Stats(pr, stream=f).sort_stats("cumtime").print_stats(28); print("\n".join(l[:150] for l in f.getvalue().splitlines()[4:]))
