"""height of the leaf heap on a 4 cm grid -> cache/heap.npy (rows y, columns x, from -1.7 to 1.7)"""
import bpy, numpy as np, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load('/root/work/alice/assets/earth.blend', link=True) as (s, d): d.collections = ['ERT_heap']
c = d.collections[0]; e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; bpy.context.scene.collection.objects.link(e)
dg = bpy.context.evaluated_depsgraph_get(); n = 86; g = np.linspace(-1.7, 1.7, n); H = np.full((n, n), np.nan)
for i, y in enumerate(g):
    for j, x in enumerate(g):
        ok, loc, *_ = bpy.context.scene.ray_cast(dg, (x, y, 3), (0, 0, -1))
        if ok: H[i, j] = loc.z
np.save('/root/work/alice/cache/heap.npy', H)
print('HEAP every 24 cm, first row y=-1.7, first column x=-1.7'); print(np.array2string(np.round(H[::6, ::6], 2), max_line_width=200))
