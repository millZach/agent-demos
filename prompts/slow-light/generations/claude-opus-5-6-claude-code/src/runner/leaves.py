"""Which plants stand in the runner's way? Measures the real shapes: every plant near its track, and how deep its points reach into the space the body and legs sweep through (own time from x0 to x1).
    python3 tools/blend.py --need-gb 1.5 --who runner runner/leaves.py -- [x0=-9 x1=12]"""
import pathlib, sys
import bpy, numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take"), str(R / "runner")]; import look, plan, api
from plants import api as P
a = dict(x0="-9", x1="12"); a.update(q.split("=", 1) for q in sys.argv[sys.argv.index("--") + 1:] if "=" in q); x0, x1 = float(a["x0"]), float(a["x1"]); look.start(); Z = P.places(); Y = plan.RUNNER["y"]
# the space it sweeps: for cells of 5 cm along x and z, the smallest and largest y any of its points ever has there
C = .05; nx, nz = int((x1 - x0) / C) + 1, 40; lo, hi = np.full((nx, nz), 9e9), np.full((nx, nz), -9e9)
for te in np.arange(api.PASS + (x0 - 2.2 - api.X0) / api.gait.V, api.PASS + (x1 + 2.2 - api.X0) / api.gait.V, 1 / 240):
    p = api.world_points(te)[::3]; i, k = ((p[:, 0] - x0) / C).astype(int), ((p[:, 2] + 6.1) / C).astype(int); ok = (i >= 0) & (i < nx) & (k >= 0) & (k < nz); np.minimum.at(lo, (i[ok], k[ok]), p[ok, 1]); np.maximum.at(hi, (i[ok], k[ok]), p[ok, 1])
hit = []; near_ = []; seen = {}
for k in [k[:-3] for k in Z if k.endswith("_at")]:
    A = np.asarray(Z[k + "_at"], float).reshape(-1, 3); w = np.flatnonzero((np.abs(A[:, 1] - Y) < 1.8) & (A[:, 0] > x0 - 1) & (A[:, 0] < x1 + 1) & (A[:, 2] > -7.5))
    if not len(w): continue
    print(f"{k}: {len(w)} within 1.8 m of the track", flush=True)
    try: O = P.live(k, w) if k in ("clencher", "knee", "tall") else P.scatter(k, max_distance=30, eye=(1, 24, -5))
    except Exception as e: print("   cannot be measured:", type(e).__name__, str(e)[:120]); continue
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); names = {o.name for o in O if o}
    for q in dg.object_instances:
        par = q.parent.original.name if q.is_instance and q.parent else q.object.original.name
        if par not in names or q.object.type != "MESH": continue
        me = q.object.data; n = len(me.vertices)
        if not n: continue
        v = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", v); M = np.array(q.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; c = v.mean(0)
        if abs(c[1] - Y) > 2.2 or not x0 - 1 < c[0] < x1 + 1: continue
        i, j = ((v[:, 0] - x0) / C).astype(int), ((v[:, 2] + 6.1) / C).astype(int); ok = (i >= 0) & (i < nx) & (j >= 0) & (j < nz); v, i, j = v[ok], i[ok], j[ok]; deep = np.minimum(v[:, 1] - lo[i, j], hi[i, j] - v[:, 1]); b = deep > 0
        seen[k] = seen.get(k, 0) + 1; near_.append((-float(deep.max()) if len(deep) else 9.0, k, M[:3, 3].round(2).tolist(), len(v)))
        if b.any(): near = int(np.linalg.norm(A[:, :2] - M[:2, 3], axis=1).argmin()); hit.append((float(deep.max()), k, near, M[:3, 3].round(2).tolist(), int(b.sum()), v[b].min(0).round(2).tolist(), v[b].max(0).round(2).tolist()))
    for o in O:
        if o and o.name in bpy.data.objects: bpy.data.objects.remove(o)
near_.sort(); print("measured", seen, "closest:", [(f"{d * 100:.0f} cm", *q) for d, *q in near_[:12]])
hit.sort(reverse=True); print(f"{len(hit)} plants reach into its way:")
for h in hit[:40]: print(f"   {h[1]} {h[2]} at {h[3]}: up to {h[0] * 100:.0f} cm deep, {h[4]} points, between {h[5]} and {h[6]}")
