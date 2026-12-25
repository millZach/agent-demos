"""Fine molecules for the close pictures, same structures, axes and origins as mito/proteins.py. python fine.py
   out/fine/<name>.npz, and the parts of ATP synthase: atp_alpha, atp_beta, atp_top, atp_stalk, atp_base (fixed), atp_ring, atp_gamma, atp_foot (turning)"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys; M = '/root/work/insideyou/mito'; O = '/root/work/insideyou/film/branch/out/fine'; os.makedirs(O, exist_ok=True); sys.argv = ['fine.py', O]; sys.path[:0] = [M, M + '/pylib']
import numpy as np, proteins as P, meshoptimizer as mo; from scipy import ndimage as ndi; from skimage.measure import marching_cubes; from concurrent.futures import ProcessPoolExecutor
def fine(p, tris, sig=.27, h=.17, keep=.03):
    lo = p.min(0) - 5 * sig; n = np.ceil((np.ptp(p, axis=0) + 10 * sig) / h).astype(int); g = np.zeros(n, np.float32); q = (p - lo) / h; np.add.at(g, tuple(np.round(q).astype(int).T), 1); g = ndi.gaussian_filter(g, sig / h) / h ** 3; f0 = ndi.binary_closing(g > 14, iterations=2) & ~(g > 14); f0 = ndi.binary_fill_holes(g > 14); g = np.where(f0 & (g < 14), 30, g); g = ndi.gaussian_filter(g, .8)
    v, f, _, _ = marching_cubes(g, 14); v = v * h + lo
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    _, l = cc(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(v), len(v))), directed=False); c = np.bincount(l[f[:, 0]]); f = f[c[l[f[:, 0]]] > keep * c.max()]
    v = v.astype(np.float32); idx = np.ascontiguousarray(f, np.uint32).ravel(); d = np.zeros_like(idx); k = mo.simplify(d, idx, v, target_index_count=tris * 3, target_error=.05, options=mo.SIMPLIFY_ERROR_ABSOLUTE); f = d[:k].reshape(-1, 3).astype(np.int64); u, inv = np.unique(f, return_inverse=True); v, f = v[u], inv.reshape(-1, 3)
    if np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) < 0: f = f[:, ::-1]
    s = np.stack([ndi.map_coordinates(ndi.sobel(g, i), ((v - lo) / h).T, order=1) for i in range(3)], 1); s = -s / (np.linalg.norm(s, axis=1)[:, None] + 1e-9); return v, s, f
def put(name, p, tris, **k): v, n, f = fine(p, tris, **k); np.savez(O + '/%s.npz' % name, v=(v / 100).astype('f4'), n=n.astype('f4'), f=f.astype('i4')); return '%s %d triangles, z %.1f to %.1f, radius %.1f' % (name, len(f), v[:, 2].min(), v[:, 2].max(), np.hypot(v[:, 0], v[:, 1]).max())
def atp():
    p, c, k = P.load('8H9S'); low = np.array([x.lower() for x in c]); ring = np.array(['subunit c1' in x for x in low]); al = P.has(c, 'subunit alpha', 'subunit beta'); ax = p[al].mean(0) - p[ring].mean(0); R = P.turn(ax); q = (p - p[ring].mean(0)) @ R.T; per = P.has(c, 'subunit b', 'peripheral') & ~al
    a = q[per][:, :2].mean(0); a /= np.linalg.norm(a); T = np.array([[a[0], a[1], 0], [-a[1], a[0], 0], [0, 0, 1]]); q = q @ T.T - [0, 0, 3.5]; w = lambda *s: np.array([any(y in x for y in s) for x in low]); r = []
    # the inhibitor protein of this entry (chain J) is left out: with it bound the motor would stand still
    sets = dict(alpha=w('subunit alpha'), beta=w('subunit beta'), top=w('subunit o,'), stalk=w('subunit b1', 'subunit d,', 'factor 6'), base=w('subunit a', 'protein 8', 'atp5mj', 'subunit e,', 'subunit f,', 'subunit g,') & ~w('alpha'), ring=ring, gamma=w('subunit gamma'), foot=w('subunit delta', 'subunit epsilon'))
    for n, m in sets.items(): r.append('%d atoms ' % m.sum() + put('atp_' + n, q[m], 45000 if n in ('alpha', 'beta') else 22000))
    g = q[sets['gamma'] | sets['foot']]; r.append('shaft: widest reach from the axis per height nm ' + str([(z, round(float(np.hypot(*g[np.abs(g[:, 2] - z) < .5][:, :2].T).max()), 1)) for z in range(0, 16) if (np.abs(g[:, 2] - z) < .5).any()])); h = q[al]; r.append('head z %.1f to %.1f, radius %.1f' % (h[:, 2].min(), h[:, 2].max(), np.hypot(h[:, 0], h[:, 1]).max())); return r
def one(j): P.save = lambda name, p, tris, src, note='', sig=.42, **kw: put(name, p, 60000 if tris > 1000 else 26000, sig=max(.21, sig * .5), h=.14 if len(p) < 40000 else .22); return j[0](*j[1])
if __name__ == '__main__':
    J = [(atp, ()), (P.respirasome, ()), (P.cii, ()), (P.plain, ('3J9M', 'ribosome', 2600, False, dict(sig=.6))), (P.plain, ('4PJ1', 'hsp60', 1500, True, dict(sig=.6))), (P.plain, ('1L1F', 'gdh', 420, True)), (P.plain, ('2DFD', 'mdh', 260, True)), (P.plain, ('5UZR', 'citsyn', 300, True)), (P.plain, ('5UPP', 'fumarase', 380, True)), (P.plain, ('1B0J', 'aconitase', 220, True)), (P.plain, ('6CT0', 'pdc', 2200, True, dict(sig=.6))), (P.plain, ('1HRC', 'cytc', 120, True))]
    with ProcessPoolExecutor(6) as ex: [print('\n'.join(map(str, x)), flush=True) for x in ex.map(one, J)]
