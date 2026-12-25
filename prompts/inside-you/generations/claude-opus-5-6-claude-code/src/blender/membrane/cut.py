"""Cut the patch for a picture: cut.py <x in nm>. Proteins are cut open and capped; whole lipids stay whole."""
import sys, os, numpy as np; X = float(sys.argv[1]); sys.path.insert(0, '/root/work/insideyou/spine'); A = sys.argv; sys.argv = ['x', 'web', 'none']
from cellmesh import *; import manifold3d as m3
from scipy.spatial.transform import Rotation as Ro
T = '/root/work/insideyou/membrane/tmp'; O = f'{T}/cut'; os.makedirs(O, exist_ok=True); n = np.array([1., 0, 0]); x0 = X / 100
def trim(v, t, nn):
    R = m3.Manifold(m3.Mesh(vert_properties=np.c_[v * 100, nn].astype(np.float32), tri_verts=t.astype(np.uint32))).trim_by_plane((-1, 0, 0), -X).to_mesh(); V = np.array(R.vert_properties, float); F = np.array(R.tri_verts).astype(np.int64); x, nn = V[:, :3], V[:, 3:6]; cap = (np.abs(x[F][:, :, 0] - X) < 1e-3).all(1); u, i = np.unique(F[cap], return_inverse=True)
    return np.vstack([x, x[u]]) / 100, np.vstack([F[~cap], i.reshape(-1, 3) + len(x)]), np.vstack([nn, np.tile(n, (len(u), 1))])
SOLID = ('pmca', 'cytosol_large', 'cytosol_small', 'bk_open', 'cav21', 'nav16', 'pump_na', 'pump_k', 'ampar_open', 'eaat', 'gabaa', 'mglur1', 'spectrin', 'actin')
for f in os.listdir(f'{T}/inst'):
    k = f[:-4]
    if k.startswith('_'): continue
    q = np.load(f'{T}/inst/{f}'); g = np.load(f'{T}/mol/{k}_fine.npz')
    if k not in SOLID: np.save(f'{O}/{f}', q[q[:, 0] < x0 - (.0015 if 'glycan' not in k else .008)]); continue
    V, F, N, c, keep = [], [], [], 0, []
    for a in q:
        Q = Ro.from_quat(a[3:7]); v = Q.apply(g['v']) * a[7] + a[:3]; lo, hi = v[:, 0].min(), v[:, 0].max()
        if hi <= x0: keep.append(a)
        elif lo < x0: y = trim(v, g['t'], Q.apply(g['n'])); V.append(y[0]); F.append(y[1] + c); N.append(y[2]); c += len(y[0])
    np.save(f'{O}/{f}', np.array(keep, np.float32).reshape(-1, 8)); p = f'{O}/{k}_cut.npz'
    if V: np.savez(p, v=np.vstack(V).astype(np.float32), t=np.vstack(F).astype(np.int32), n=np.vstack(N).astype(np.float32)); print('cut', k, len(V))
    elif os.path.exists(p): os.remove(p)
