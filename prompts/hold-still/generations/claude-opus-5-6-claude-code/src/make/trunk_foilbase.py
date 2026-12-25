"""still 4 (2021) once built and saved without its foil, for quick looks at new foil. No card.
blender -b -P src/trunk_foilbase.py -- what=2021 pct=100 spp=400 noise=.006 save_=out/base2021.blend   (all options of still_base.py)
Also writes out/crew.npz: triangles of the six men, one array per man."""
import sys, os, bpy, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sv = ""; rest = []
for a in sys.argv[sys.argv.index("--") + 1:]:
    if a.startswith("save_="): sv = a[6:]
    else: rest.append(a)
sys.argv = sys.argv[:sys.argv.index("--") + 1] + rest; s = open(H + "/still_base.py").read(); cut = s.rindex("look.render("); exec(compile(s[:cut], H + "/still_base.py", "exec"))
D = {}; dg = bpy.context.evaluated_depsgraph_get()
for k in range(1, 7):
    c = bpy.data.collections.get(f"folk_2021_{k}"); V = []; F = []; N = []; n = 0
    for o in c.all_objects:
        if o.type != "MESH": continue
        e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); w = np.array(o.matrix_world); v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get("vertices", t); V.append(v); F.append(t.reshape(-1, 3) + n); n += len(v); N += [o.name] * 1; D[f"n{k}_{o.name}"] = v
    D[f"v{k}"] = np.concatenate(V); D[f"f{k}"] = np.concatenate(F)
c = S.camera; D["cam"] = np.array(c.matrix_world); D["lens"] = c.data.lens; os.makedirs("out", exist_ok=True); np.savez_compressed("out/crew.npz", **D); print("crew written", [k for k in D if k[0] == "n"][:60])
f = bpy.data.collections.get("trunk_foil")
for o in list(f.objects): m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
for i in range(3): bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True) if i == 0 else None
m = bpy.data.materials.get("trunk_foil"); print("foil material left:", bool(m)); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sv), compress=False); print("saved", round(os.path.getsize(sv) / 1e9, 2), "GB")
