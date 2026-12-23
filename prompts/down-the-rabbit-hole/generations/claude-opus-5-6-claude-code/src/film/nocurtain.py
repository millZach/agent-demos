"""nocurtain.py : takes the low curtain and its rod off the end wall of the passage (assets/earth.blend), so the Rabbit runs against lit plaster"""
import bpy, numpy as np, os, bmesh
A = '/root/work/alice/assets/earth.blend'; bpy.ops.wm.open_mainfile(filepath=A)
o = bpy.data.objects['ERT_passage']; me = o.data; names = [m.name for m in me.materials]; ci = names.index('ERT_curtain') if 'ERT_curtain' in names else -1
n = len(me.polygons); mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi); ce = np.empty(n * 3); me.polygons.foreach_get('center', ce); ce = ce.reshape(-1, 3)
cur = mi == ci; print('CURTAIN faces', int(cur.sum()))
if cur.sum():
    lo, hi = ce[cur].min(0) - (0.22, 0.12, 0.10), ce[cur].max(0) + (0.22, 0.12, 0.14); print('BOX', lo.round(2), hi.round(2))
    near = ((ce > lo) & (ce < hi)).all(1); 
    for k in range(len(names)): print('  near', names[k], int((near & (mi == k)).sum()))
    rod = near & np.isin(mi, [names.index(x) for x in ('ERT_brass', 'ERT_iron') if x in names]); kill = np.where(cur | rod)[0]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES'); bm.to_mesh(me); bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=A + '.tmp.blend', compress=True); os.replace(A + '.tmp.blend', A); print('SAVED without', len(kill), 'faces')
