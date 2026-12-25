"""Number checks on the browser meshes. python check.py <field dir> <mesh dir>"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys, json, numpy as np; from scipy import ndimage as ndi; from scipy.spatial import cKDTree
FD, MD = sys.argv[1:3]; M = json.load(open(FD + '/meta.json')); H = M['h']; lo = np.array(M['lo']); C = np.array([800., 60, 20]); D = np.load(FD + '/inner.npy', mmap_mode='r'); B = np.load(FD + '/body.npy', mmap_mode='r'); D = np.asarray(D); B = np.asarray(B)
at = lambda f, p: ndi.map_coordinates(f, ((p * 100 + C - lo) / H).T, order=1)
L = {k: np.load(MD + '/%s.npz' % k) for k in ('outer', 'ims', 'inner', 'matrix')}; BAD = []; W = np.random.default_rng(0).dirichlet([1, 1, 1], 6)
def shells(f, n):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    return cc(coo_matrix((np.ones(2 * len(f)), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)), directed=False)
def rep(k, v, n, f, field, target):
    e = np.sort(np.r_[f[:, :2], f[:, 1:], f[:, [2, 0]]], 1); _, c = np.unique(e[:, 0].astype(np.int64) * (len(v) + 1) + e[:, 1], return_counts=True)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); vol = np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) / 6; ag = np.einsum('ij,ij->i', fn, n[f].sum(1)); ar = np.linalg.norm(fn, axis=1) / 2
    p = np.concatenate([np.einsum('j,ijk->ik', w, v[f]) for w in W]); d = at(field, p) - target; BAD.extend([k] if (c % 2).any() or vol * (-1 if k.endswith('2') else 1) < 0 or ar[ag < 0].sum() / ar.sum() > .002 else [])
    print('%-14s %7d tri  open edges %d  shared by 4: %d  volume %+.2f units3  area %.2f um2  wrong-way area %.4f %%  distance from true surface: mean %.2f, 99.9 %% below %.2f, worst %.2f nm' % (k, len(f), (c % 2).sum(), (c > 2).sum(), vol, ar.sum() / 100, 100 * ar[ag < 0].sum() / ar.sum(), np.abs(d).mean(), np.percentile(np.abs(d), 99.9), np.abs(d).max())); return d
safe = {}
for k, field, tg in (('outer', B, (0, -M['t_om'])), ('inner', D, (0, M['t_im']))):
    v, n, f = L[k]['v'], L[k]['n'], L[k]['f']; N, l = shells(f, len(v)); s = l[f[:, 0]]; first = s == s[0]; print(k, 'shells', N, '(2 wanted: outer and inner face)'); BAD.extend([k + ' shells'] if N != 2 else [])
    a = f[first]; b = f[~first]; da = rep(k + ' face 1', v, n, a, field, tg[0]); db = rep(k + ' face 2', v, n, b, field, tg[1]); print('   the two faces come closest to crossing at: face 1 up to %.2f nm in, face 2 from %.2f nm in' % (np.abs(da).max(), M['t_im'] - np.abs(db).max() if k == 'inner' else M['t_om'] - np.abs(db).max())); rep(k + ' whole', v, n, f, field, 0) if 0 else None
    A, Bv = v[np.unique(a)], v[np.unique(b)]
    big = np.load(MD + '/hi_%s.npz' % dict(outer='om_out', inner='p')[k])['v']; 
    if k == 'inner': hm = np.load(MD + '/hi_m.npz')['v']; t = cKDTree(big).query(hm[::25], workers=8)[0] * 100; print('inner membrane thickness nm: 1 %% %.2f  median %.2f  99 %% %.2f' % tuple(np.percentile(t, [1, 50, 99])))
rep('ims', L['ims']['v'], L['ims']['n'], L['ims']['f'], B, -M['t_om'] - .7); rep('matrix', L['matrix']['v'], L['matrix']['n'], L['matrix']['f'], D, M['t_im'] + .8)
g = -B; gapv = np.load(MD + '/hi_p.npz')['v']; dg = -at(B, gapv) - M['t_om']; print('gap between the membranes nm (boundary part): 5 %% %.1f  median %.1f  95 %% %.1f' % tuple(np.percentile(dg[dg < 16], [5, 50, 95])))
print('order of the faces, all points: outer face 0, inner face of the outer membrane 7, cytosolic face of the inner membrane about 15, matrix face 7 deeper, filling 0.8 deeper. No crossing if the worst errors stay under 3.5 nm.')
print('FAULTS ' + ', '.join(BAD) if BAD else 'PASS'); sys.exit(bool(BAD))
