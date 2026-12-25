"""Molecules in the finished browser files against the exact fields. python check_mol.py <field dir> <export dir> <prot dir>"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys, json, numpy as np; from scipy import ndimage as ndi; from scipy.spatial.transform import Rotation as Ro
FD, ED, PD = sys.argv[1:4]; M = json.load(open(FD + '/meta.json')); H = M['h']; lo = np.array(M['lo']); C = np.array([800., 60, 20]); D = np.load(FD + '/inner.npy', mmap_mode='r'); B = np.load(FD + '/body.npy', mmap_mode='r'); D = np.asarray(D); B = np.asarray(B); J = json.load(open(ED + '/mito.json')); TI, TO = M['t_im'], M['t_om']
at = lambda f, p: ndi.map_coordinates(f, ((p * 100 + C - lo) / H).T, order=1, mode='nearest')
back = lambda v: np.c_[v[:, 0], -v[:, 2], v[:, 1]]                                              # browser y up to field z up
def grad(f, p): g = np.stack([at(f, p + e) - at(f, p - e) for e in np.eye(3) * .03], 1); return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9)
rng = np.random.default_rng(0)
for i in J['instances']:
    a = np.fromfile(ED + '/' + i['file'], '<f4').reshape(-1, 8).astype(float); s = a[rng.permutation(len(a))[:600]]; p = back(s[:, :3]); R = Ro.from_quat(s[:, 3:7]); z = back(R.apply([0, 0, 1.])); m = dict(np.load(PD + '/%s.npz' % i['name'])); v = m['v'][rng.permutation(len(m['v']))[:80]].astype(float); q = (back(np.concatenate([r.apply(v) for r in R])).reshape(len(s), len(v), 3) + p[:, None]).reshape(-1, 3); d, b = at(D, q), at(B, q)
    mem = ((d > 1) & (d < TI - 1) & (b < -TO)).reshape(len(s), -1); out = f"{i['name']:<12} {len(a):6d}  "
    if i['name'] in ('atp_stator', 'atp_rotor', 'respirasome', 'complex2'): out += 'axis against the normal %.3f, origin off the matrix face %.2f nm' % (np.einsum('ij,ij->i', z, grad(D, p)).mean(), np.abs(at(D, p) - TI).mean())
    elif i['name'] in ('vdac', 'tom'): out += 'axis against the normal %.3f, origin off the outer face %.2f nm' % (np.einsum('ij,ij->i', z, grad(B, p)).mean(), np.abs(at(B, p)).mean())
    elif i['name'] == 'cytc': out += 'points inside a membrane %.2f %%, in the matrix %.2f %%' % (100 * mem.mean(), 100 * (d > TI + 1).mean())
    else: out += 'points deeper than 1 nm in a membrane %.2f %%, outside the matrix %.2f %%, worst %.1f nm' % (100 * mem.mean(), 100 * (d < TI).mean(), max(0, TI - d.min()))
    print(out)
