"""screws in the broken rails and the wall strip against the machine's: position, closed, turned the right way, and whether they follow the strip. No card."""
import bpy, sys, os, math, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE, os.path.join(os.path.dirname(HERE), 'machine')]
import geo, metal, broken, machine
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
O = machine.build(); W = broken.wall_data(); n0 = int(W['faces'].max()) + 1; V = metal.wall_vertices(metal.rest_state(), W['base']); T = W['tris']; print('wall points', n0, '+ screws', len(V) - n0, 'triangles', len(T))
def edges(T): e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); u, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); return int((c != 2).sum())
o = O['M_wall_screws']; m = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', m); m = m.reshape(-1, 3); ang = lambda P: np.degrees((geo.THETA_GATE - np.arctan2(P[:, 1], P[:, 0])) % (2 * np.pi)); am = ang(m)
aT = ang(V[T].mean(1))
for h in broken.WALL_SCREWS:
    t = T[abs((aT - h + 180) % 360 - 180) < 3]; P = V[np.unique(t)]; M = m[abs((am - h + 180) % 360 - 180) < 3]; hd = P[P[:, 2] > M[:, 2].min() - .001]; print('%.1f deg: closed %s, volume mm3 %.1f, head top mm %.2f (machine %.2f), middle off mm %.2f, lowest mm %.2f' % (h, edges(t) == 0, metal.volume(V, [t]) * 1e9, P[:, 2].max() * 1e3, M[:, 2].max() * 1e3, np.linalg.norm(hd.mean(0)[:2] - M.mean(0)[:2]) * 1e3, P[:, 2].min() * 1e3))
o = O['M_rail_screws']; m = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', m); m = m.reshape(-1, 3); am = ang(m)
for i in range(3):
    S = metal.rail_stubs(i); a = ang(S.verts); print('R%d' % i, 'stubs at', [round(q, 1) for q in metal.RAIL_SCREWS if abs(a - q).min() < .3], 'machine has', sorted({round(float(np.median(am[abs(am - q) < 1])), 1) for q in metal.RAIL_SCREWS if abs(a - q).min() < .3}), 'volume mm3 %.1f' % (metal.volume(S.verts, S.F) * 1e9), 'lowest mm %.2f' % (S.verts[:, 2].min() * 1e3), 'radius mm %.2f' % (np.hypot(S.verts[:, 0], S.verts[:, 1]).mean() * 1e3))
col = bpy.data.collections.new('x'); bpy.context.scene.collection.children.link(col); M = broken.materials(); w = broken.build_wall(col, [M['brass'], M['tear'], M['steel']]); s = metal.rest_state(); s2 = s.copy(); s2[:, 0] += .02; s2[:, 3] += .4; t = time.time(); broken.set_wall(w, s2, s, s2, 100); print('set_wall %.2f s, materials' % (time.time() - t), [x.name for x in w.data.materials], 'points per material', np.bincount(np.array([p.material_index for p in w.data.polygons])))
