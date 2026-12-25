"""holes.py: open edges and turned triangles in every fusion file, away from the outer border of the patch"""
import glob, numpy as np
for f in sorted(glob.glob('fuse/f_*.npz')):
    D = np.load(f)
    if f == sorted(glob.glob('fuse/f_*.npz'))[0]: print({k: D[k].shape for k in D.files})
    for l in ('ending',):
        v, t = D['v'], D['t']; w = np.unique(np.round(v, 6), axis=0, return_inverse=True)[1].ravel()[t]; w = w[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
        e = np.sort(np.vstack([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1); u, n = np.unique(e, axis=0, return_counts=True); u = u[n == 1]
        P = np.zeros((w.max() + 1, 3)); P[np.unique(np.round(v, 6), axis=0, return_inverse=True)[1].ravel()] = v; m = P[u].mean(1); lo, hi = P.min(0), P.max(0); inn = ((m[:, 1:] > lo[1:] + .03) & (m[:, 1:] < hi[1:] - .03)).all(1) & (m[:, 0] > lo[0] + .03)
        c = P[w]; nn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); a = np.linalg.norm(nn, axis=1); on = np.abs(c[:, :, 0] - hi[0]).max(1) < 1e-4; bad = on & (nn[:, 0] < 0) & (a > 1e-7)
        if inn.sum() or bad.sum(): print(f[7:-4], l, 'open', inn.sum(), np.round(m[inn][:3], 3).tolist(), 'turned', bad.sum(), np.round(c[bad].mean(1)[:2], 3).tolist())
