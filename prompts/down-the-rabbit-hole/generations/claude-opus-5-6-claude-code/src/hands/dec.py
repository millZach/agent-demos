"""hi.npz -> low.npz: decimated skin with UVs, all fields carried over from the nearest high resolution points."""
import bpy, sys, numpy as np
W = '/root/work/alice/cache/hands/'
argv = sys.argv[sys.argv.index('--') + 1:]; target = int(argv[0]) if argv else 90000
a = np.load(W + 'hi.npz'); v = a['v']; f = a['f']
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
m = bpy.data.meshes.new('h'); m.from_pydata((v * .001).tolist(), [], f.tolist()); m.update()
o = bpy.data.objects.new('h', m); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
fa = np.where(v[:, 1] < -30)[0]; g = o.vertex_groups.new(name='arm'); g.add(fa.tolist(), 1., 'REPLACE'); na = (v[f][:, :, 1].max(1) < -30).sum()     # the arm under the sleeve needs few faces
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 1 - max(na - 2500, 0) / len(f); d.vertex_group = 'arm'; bpy.ops.object.modifier_apply(modifier='d'); m = o.data; print('low: arm', na, 'faces now', len(m.polygons))
co = np.empty(3 * len(m.vertices), np.float32); m.vertices.foreach_get('co', co); from mathutils.kdtree import KDTree
g = o.vertex_groups.new(name='k'); src = np.where((a['bed'] > .02) | (a['fold'] > .12))[0]; S = {tuple(x) for x in np.round(v[src] * 200).astype(int)}; keep = np.array([i for i, x in enumerate(np.round(co.reshape(-1, 3) * 1000 * 200).astype(int)) if tuple(x) in S]); g.add(keep.tolist(), 1., 'REPLACE'); print('low: kept round the nails', len(keep))     # full detail round the nails
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = target / len(m.polygons); d.vertex_group = 'k'; d.invert_vertex_group = True;
bpy.ops.object.modifier_apply(modifier='d'); m = o.data
# even triangles: flip long edges, slide the points along the true surface, flip again (slivers show as specks in raking light)
import bmesh
from mathutils.bvhtree import BVHTree
tree = BVHTree.FromPolygons((v * .001).tolist(), f.tolist()); fixed = {tuple(x) for x in np.round(v[src] * 200).astype(int)}


def flip():
    b = bmesh.new(); b.from_mesh(m); bmesh.ops.dissolve_degenerate(b, dist=2e-5, edges=b.edges[:]); bmesh.ops.triangulate(b, faces=[x for x in b.faces if len(x.verts) > 3]); bmesh.ops.beautify_fill(b, faces=b.faces[:], edges=[e for e in b.edges if not e.is_boundary], use_restrict_tag=False, method='ANGLE'); b.to_mesh(m); b.free(); m.update()


def relax(it):
    n = len(m.vertices); p = np.empty(3 * n, np.float32); m.vertices.foreach_get('co', p); p = p.reshape(-1, 3).astype(float); q = np.empty(3 * len(m.polygons), np.int32); m.loops.foreach_get('vertex_index', q); q = q.reshape(-1, 3)
    e = np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]); k, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); e = np.vstack([k, k[:, ::-1]]); deg = np.bincount(e[:, 0], minlength=n)
    mv = np.array([tuple(x) not in fixed for x in np.round(p * 1000 * 200).astype(int)]); mv[k[c == 1].ravel()] = False
    for _ in range(it):
        s = np.column_stack([np.bincount(e[:, 0], p[e[:, 1], j], n) for j in range(3)]) / deg[:, None]; p[mv] += .5 * (s - p)[mv]
        for i in np.where(mv)[0]: p[i] = tree.find_nearest(p[i])[0]
    m.vertices.foreach_set('co', p.astype(np.float32).ravel()); m.update(); print('low: points slid', mv.sum())


flip(); relax(4); flip(); relax(3); flip(); bpy.context.view_layer.update()
print('low', len(m.vertices), len(m.polygons))
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.004, area_weight=.3)
bpy.ops.object.mode_set(mode='OBJECT')
lv = np.empty(3 * len(m.vertices), np.float32); m.vertices.foreach_get('co', lv); lv = lv.reshape(-1, 3) * 1000
lf = np.empty(3 * len(m.polygons), np.int32); m.loops.foreach_get('vertex_index', lf); lf = lf.reshape(-1, 3)
uv = np.empty(2 * len(m.loops), np.float32); m.uv_layers.active.data.foreach_get('uv', uv)
np.savez(W + 'low_raw.npz', v=lv, f=lf, uv=uv.reshape(-1, 2))
