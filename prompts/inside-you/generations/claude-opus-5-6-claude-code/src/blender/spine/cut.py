"""Cut the spine by a plane for a picture. cut.py <level> <dir> <px py pz nx ny nz> : keeps the side away from n. Membranes and organelles end at the plane, the cytosol a little behind it."""
import sys, os, numpy as np; from multiprocessing.pool import ThreadPool
a = sys.argv; level, out = a[1:3]; pl = np.array([float(x) for x in a[3:9]]); sys.argv = ['x', 'web', 'none']
from cellmesh import *; import manifold3d as m3
from scipy.spatial.transform import Rotation as Ro
S = '/root/work/insideyou/spine/tmp'; O = f'{S}/{out}'; os.makedirs(O, exist_ok=True); p, n = pl[:3], pl[3:] / np.linalg.norm(pl[3:])
BACK = dict(neuron_cytosol=.20, axon_cytosol=.20, glia_cytosol=.12, er_lumen=.07, mito_matrix=.06)
def trim(v, t, nn, off, specks=False):
    _, a, b = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True); to = a[b.reshape(-1)]; fr = np.where(to != np.arange(len(v)))[0]
    w = to[t]; t = t[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
    M = m3.Manifold(m3.Mesh(vert_properties=np.c_[v, nn].astype(np.float32), tri_verts=t.astype(np.uint32), merge_from_vert=fr.astype(np.uint32), merge_to_vert=to[fr].astype(np.uint32))); R = M.trim_by_plane((-n).tolist(), float(-(p @ n) + off))
    if specks:                                                              # the plane leaves small loose slivers of a wall that grazes it
        q = R.decompose(); w = [abs(x.volume()) for x in q]; big = [x for x, y in zip(q, w) if y > .06]; print('pieces', len(q), 'loose slivers left out', len(q) - len(big), flush=True); R = big[0] if len(big) == 1 else m3.Manifold.batch_boolean(big, m3.OpType.Add) if big and len(big) < len(q) else R
    R = R.to_mesh(); V = np.array(R.vert_properties, float); T = np.array(R.tri_verts).astype(np.int64)
    if len(T) == 0: return None
    x, nn = V[:, :3], V[:, 3:6]; d = x @ n - p @ n + off; cap = (np.abs(d[T]) < 2e-4).all(1); face = np.cross(x[T[:, 1]] - x[T[:, 0]], x[T[:, 2]] - x[T[:, 0]]); cap &= (face @ n) >= 0
    c = T[cap]; u, i = np.unique(c, return_inverse=True); return np.vstack([x, x[u]]), np.vstack([T[~cap], i.reshape(-1, 3) + len(x)]), np.vstack([nn, np.tile(n, (len(u), 1))])
def layer(l):
    f = f'{S}/fine/{l}.npz'; d = np.load(f if level == 'mix' and os.path.exists(f) else f'{S}/web/{l}.npz')
    try: r = trim(d['v'].astype(float), d['t'], d['n'].astype(float), BACK.get(l, 0), l.split('_')[0] in ('axon', 'neuron', 'glia'))
    except Exception as e: return l, str(e)
    f = f'{O}/{l}.npz'
    if r: np.savez(f, v=r[0].astype(np.float32), t=r[1].astype(np.int32), n=r[2].astype(np.float32)); return l, len(r[1])
    return l, 0
L = [f[:-4] for f in os.listdir(f'{S}/web') if f.endswith('.npz')]
print(ThreadPool(6).map(layer, L))
R = dict(vesicles=.21, ribosomes=.15, transporters=.0, ampa_receptors=.0, bridges=.0, calcium_channels=.0, actin=.1, aldolase=.03, calbindin=.02, camkii=.08)
for f, r in R.items():
    q = np.load(f'{S}/inst/{f}.npy'); d = (q[:, :3] - p) @ n; np.save(f'{O}/{f}.npy', q[d < -r])
    if f in ('vesicles', 'ribosomes'):
        for m, off in ((('vesicle', 0), ('vesicle_lumen', .03)) if f == 'vesicles' else (('ribosome', 0),)):
            g = np.load(f'{S}/mol/{m}_fine.npz'); V, T, N, c = [], [], [], 0
            for x in q[(d >= -r) & (d < r)]:
                Q = Ro.from_quat(x[3:7]); y = trim(Q.apply(g['v']) * x[7] + x[:3], g['t'], Q.apply(g['n']), off)
                if y: V.append(y[0]); T.append(y[1] + c); N.append(y[2]); c += len(y[0])
            np.savez(f'{O}/{m}_cut.npz', v=np.vstack(V).astype(np.float32), t=np.vstack(T).astype(np.int32), n=np.vstack(N).astype(np.float32)); print(m, len(V))
