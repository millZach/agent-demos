import bpy, numpy as np, sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector
with bpy.data.libraries.load("/root/work/alice/assets/earth.blend") as (s, d): d.collections = ["ERT_passage"]
o = [o for o in d.collections[0].all_objects if o.type == "MESH"][0]; me = o.data; print("objs", [(x.name, tuple(x.location)) for x in d.collections[0].all_objects])
n = len(me.vertices); co = np.empty(n*3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
c = co[t]; k = (c[:, :, 1].max(1) > 5.6) & (c[:, :, 2].min(1) < .3); t = t[k]; print("tris", len(t))
b = BVHTree.FromPolygons(co.tolist(), t.tolist())
xs = np.arange(-1.5, 1.501, .02); ys = np.arange(5.8, 19.71, .02); H = np.zeros((len(ys), len(xs)), np.float32)
for j, y in enumerate(ys):
    for i, x in enumerate(xs):
        h = b.ray_cast(Vector((x, y, .28)), Vector((0, 0, -1))); H[j, i] = h[0].z if h[0] else -.03
np.savez("/root/work/alice/cache/rabbit/floor.npz", xs=xs, ys=ys, H=H); print("H", H.min(), H.max(), H[::60, 75])
