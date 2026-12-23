"""broken rails and slats at rest against the machine's whole ones: distance of every broken point from the whole surface. blender -b --factory-startup -P check_slots.py"""
import bpy, sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE, os.path.join(os.path.dirname(HERE), 'machine')]
import geo, metal, machine; from mathutils.bvhtree import BVHTree
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
O = machine.build(); dg = bpy.context.evaluated_depsgraph_get(); print('machine objects', sorted(n for n in O if 'rail' in n or 'slat' in n or 'screw' in n))
def tree(n):
    o = O[n]; e = o.evaluated_get(dg); m = e.to_mesh(); V = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3); W = np.array(o.matrix_world); return V @ W[:3, :3].T + W[:3, 3] - [0, 0, geo.Z0], [tuple(p.vertices) for p in m.polygons]
V, F = tree('M_rail'); T = BVHTree.FromPolygons([tuple(v) for v in V], F); print('M_rail points', len(V), 'z', V[:, 2].min(), V[:, 2].max())
def off(T, P): return np.array([T.find_nearest(tuple(p))[3] for p in P])
for i, (a, b) in enumerate(((89, 160), (160, 230), (230, 305), (305, 359))):
    P = (metal.r3_parts()[0] if i == 3 else metal.rail(i)).verts; ph = np.degrees((geo.THETA_GATE - np.arctan2(P[:, 1], P[:, 0])) % (2 * np.pi)); q = P[(ph > a + 6) & (ph < b - 6)]; d = off(T, q[::7]) * 1e3; print('R%d mid part mm: middle %.4f, worst %.4f' % (i, np.median(d), d.max()))
W = 0
for i in (0, 9, 25):
    V, F = tree('M_slat_%02d' % i); T = BVHTree.FromPolygons([tuple(v) for v in V], F); P = metal.slat_part(i).verts; d = off(T, P) * 1e3; print('S_%02d mm: middle %.4f worst %.4f; box' % (i, np.median(d), d.max()), np.round((P.min(0) - V.min(0)) * 1e3, 3), np.round((P.max(0) - V.max(0)) * 1e3, 3))
