"""Which skin comes through the danced clothes, how far (mm) and at what height (head space). py/bin/python people/poke.py [t ...]"""
import sys, numpy as np, cast, core
from scipy.spatial import cKDTree
ts = [float(x) for x in sys.argv[1:]] or [58.6, 60.6, 63.4, 65.5]
for k in (4, 3, 6, 7, 8, 5):
    hd = np.load(f'people/cache/fullhead{k}.npz'); v = hd['v']; d = np.load(f'people/cache/body_{k}_late.npz'); T = np.load(f'assets/people_move/{k}_T.npy'); n = [str(x) for x in d['clothes'] if str(x) in ('c_shirt', 'c_tunic', 'c_blouse')][0]; X = np.load(f'assets/people_move/{k}_{n}.npy', mmap_mode='r'); F = d[f'{n}_f']; HV = v * hd['hs'] + hd['hc']; print(k, 'head z min %.3f' % v[:, 2].min()); W0 = cast.world(k, 60.0); M0 = np.einsum('nb,bij->nij', d['bust_w'], W0); B = np.einsum('nij,nj->ni', np.linalg.inv(M0[:, :3, :3]), d['bust_v'].astype(float) - M0[:, :3, 3])
    for t in ts:
        i = np.argmin(abs(T - t)); C = np.array(X[i]).astype(float); N = core.normals(C, F); tree = cKDTree(C); Wt = cast.world(k, float(T[i])); r = []
        for nm, R, w in (('head', HV, d['head_w']), ('bust', B, d['bust_w'])):
            Y = np.einsum('nb,bij,nj->ni', w, Wt[:, :3, :3], R) + w @ Wt[:, :3, 3]; dd, j = tree.query(Y); s = ((Y - C[j]) * N[j]).sum(1); m = (s > 0) & (dd < .03) & (np.sqrt(np.maximum(0, dd ** 2 - s ** 2)) < .006); z = (R[m][:, 2] - hd['hc'][2]) / hd['hs']; r.append(f"{nm}: {int(m.sum())} points, up to {1000 * s[m].max() if m.any() else 0:.1f} mm, z {z.min() if m.any() else 0:.3f} to {z.max() if m.any() else 0:.3f}")
        print('   ', t, r)
