"""blender -b --factory-startup -P mech/pack.py       cache/mech_*.npz -> parts/mech.blend (no graphics card)"""
import sys, json, glob; sys.path.insert(0, '/work/crash/src')
from kit import *
fresh(); c = coll('mech'); tot = {}
for f in sorted(glob.glob(f'{ROOT}/cache/mech_*.npz')):
    d = np.load(f, allow_pickle=False); meta = json.loads(str(d['meta']))
    for n, m in meta.items():
        V, T, Q = d[n + '/V'], d[n + '/T'], d[n + '/Q']; me = bpy.data.meshes.new(n); li = np.concatenate([T.ravel(), Q.ravel()]).astype(np.int32); ls = np.concatenate([np.arange(len(T)) * 3, len(T) * 3 + np.arange(len(Q)) * 4]).astype(np.int32)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(ls)); me.polygons.foreach_set('loop_start', ls); me.polygons.foreach_set('use_smooth', np.ones(len(ls), bool)); me.update(calc_edges=True)
        part(c, n, me, m['finish'], m['kind'], m['thick'], m['mover'], m['group']); me.polygons.foreach_set('material_index', np.concatenate([d[n + '/mt'], d[n + '/mq']]).astype(np.int32)); me.set_sharp_from_angle(angle=math.radians(m['sharp'])); me.update(); k = m['group'] or 'rest'; tot[k] = tot.get(k, 0) + len(V)
print(tot); save(c, 'mech')
