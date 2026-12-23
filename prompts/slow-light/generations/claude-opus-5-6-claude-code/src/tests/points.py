"""Which things carry the points of the film scene at one moment? Every point costs about 0.6 kB of memory in a render, so this is where the memory goes.
  python tools/blend.py tests/points.py -- --t 2.7 [--top 40] """
import argparse, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take")]
import bpy, film
a = argparse.ArgumentParser(); a.add_argument("--t", type=float, default=2.7); a.add_argument("--top", type=int, default=40); a.add_argument("--only", nargs="*"); a.add_argument("--no", nargs="*", default=[]); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
F = film.Film(1920, 4, [q for q in (a.only or film.PARTS) if q not in a.no], span=(a.t, a.t + .2)); F.set_time(a.t); D = {}; hid = 0
for o in bpy.data.objects:
    if o.type not in ("MESH", "CURVES", "POINTCLOUD") or o.data is None: continue
    n = len(o.data.vertices) if o.type == "MESH" else len(o.data.points); s = len(o.data.polygons) if o.type == "MESH" else 0
    if o.hide_render: hid += n; continue
    q = D.setdefault(o.data.name, [n, s, 0, o.name, o.type, set()]); q[2] += 1; q[5].add("late" if o.name.endswith("shadow") else "")
al = sum(q[0] for q in D.values()); print(f"POINTS t={a.t}: {al / 1e6:.1f} M points in {len(D)} meshes, {hid / 1e6:.1f} M more in hidden things, {film.gb():.1f} GB")
for k, q in sorted(D.items(), key=lambda x: -x[1][0])[:a.top]: print(f"POINTS {q[0] / 1e6:7.2f} M  {q[1] / 1e6:6.2f} M faces  used {q[2]:4d} x  {q[4]:10s} {q[3]}  [{', '.join(x.name for x in (bpy.data.meshes.get(k).attributes if bpy.data.meshes.get(k) else []) if not x.name.startswith('.'))[:120]}]")
