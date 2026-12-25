"""hollow.py in.glb out.glb: carves organelles out of the cell fluid of the spine, so that no two solids share the same space (the cut faces rely on that)"""
import sys, numpy as np, trimesh, manifold3d as m3
s = trimesh.load(sys.argv[1], process=False); g = {}
for n in s.graph.nodes_geometry: T, k = s.graph[n]; m = s.geometry[k].copy(); m.apply_transform(T); g[n] = m
def solid(m, col=True):
    v = np.asarray(m.vertices, 'f8'); f = np.asarray(m.faces); c = np.asarray(m.visual.vertex_colors)[:, :1] / 255. if col else np.ones((len(v), 1)); n = np.asarray(m.vertex_normals)
    _, a, b = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True); to = a[b.reshape(-1)]; w = to[f]; f = f[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]; fr = np.where(to != np.arange(len(v)))[0]
    M = m3.Manifold(m3.Mesh(vert_properties=np.c_[v, n, c].astype('f4'), tri_verts=f.astype('u4'), merge_from_vert=fr.astype('u4'), merge_to_vert=to[fr].astype('u4'))); return M
get = lambda w: next((k for k in g if k.split('.', 1)[-1].replace('spine_', '') == w or k.endswith('.' + w) or k.endswith('_' + w) and k.count(w) and w in k), None)
def safe(k):
    try: return solid(g[k])
    except Exception:
        m = trimesh.Trimesh(g[k].vertices, g[k].faces, process=True); m.merge_vertices(); trimesh.repair.fill_holes(m); print('closed by hand:', k, m.is_watertight)
        try: return solid(m, False)
        except Exception as e: print('LEFT OUT', k, e); return m3.Manifold()
A = {w: safe(get(w)) for w in ('er_membrane', 'er_lumen', 'mito_outer', 'mito_inner', 'mito_matrix', 'microtubules', 'psd', 'release_zone')}
fill = [A['er_membrane'], A['er_lumen'], A['microtubules'], A['psd'], A['release_zone'], A['mito_outer'], A['mito_inner'], A['mito_matrix']]
for o in A['mito_outer'].decompose():                                                    # the space between the two walls of a mitochondrion belongs to it
    h = o.hull(); core = (A['mito_matrix'] ^ h).hull()
    for x in (h - o).decompose():
        if (x ^ core).volume() > 0.02 * x.volume(): fill.append(x)
U = m3.Manifold.batch_boolean(fill, m3.OpType.Add); print('organelles', round(U.volume(), 2))
for w in ('neuron_cytosol', 'axon_cytosol'):
    k = get(w); a = safe(k); b = a - U; b = max(b.decompose(), key=lambda x: x.volume()) if b.num_tri() else a; print(w, round(a.volume(), 2), '->', round(b.volume(), 2), b.num_tri(), 'triangles')
    q = b.to_mesh(); p = np.array(q.vert_properties); f = np.array(q.tri_verts); n = p[:, 3:6]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    fn = np.cross(p[f[:, 1], :3] - p[f[:, 0], :3], p[f[:, 2], :3] - p[f[:, 0], :3]); s_ = (fn * n[f].mean(1)).sum(1); flip = np.zeros(len(p), bool); flip[f[s_ < 0].reshape(-1)] = True; n[flip] *= -1   # walls of the new hollows face the other way
    c = np.repeat((np.clip(p[:, 6:7], 0, 1) * 255).astype('u1'), 4, 1); c[:, 3] = 255; g[k] = trimesh.Trimesh(p[:, :3], f, vertex_normals=n, process=False); g[k].visual = trimesh.visual.ColorVisuals(g[k], vertex_colors=c)
o = trimesh.Scene()
for k, m in g.items(): m.vertex_normals; o.add_geometry(m, node_name=k, geom_name=k)
o.export(sys.argv[2]); print('ended')
