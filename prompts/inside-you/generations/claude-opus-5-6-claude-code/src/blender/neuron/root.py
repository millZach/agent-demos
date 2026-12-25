"""root.py surface2.npz out.npz: the body and the roots of its branches, cut out of the real surface as one closed solid with few triangles"""
import sys, numpy as np, manifold3d as m3, time
d = np.load(sys.argv[1]); v, f = d['v'], d['f']; mid = np.array([0.6, 0, -12.5]); t0 = time.time(); R = 62.0
M = m3.Manifold(m3.Mesh(vert_properties=v.astype(np.float32), tri_verts=f.astype(np.uint32))); print(M.status(), M.num_tri(), round(time.time() - t0, 1), 's')
B = M ^ m3.Manifold.sphere(R, 256).translate(mid.tolist()); P = B.decompose(); P = max(P, key=lambda x: x.volume()); print('cut out', P.num_tri())
for tol in (0.03, 0.05, 0.08): Q = P.simplify(tol); print(tol, Q.num_tri())
m = Q.to_mesh(); np.savez(sys.argv[2], v=np.array(m.vert_properties)[:, :3], f=np.array(m.tri_verts)); print(Q.volume(), round(time.time() - t0, 1), 's')
