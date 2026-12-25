"""Protein surfaces from the Protein Data Bank. python proteins.py <out dir>
   Every mesh: units of 100 nm, z up. Membrane proteins: origin on the face of the membrane they are placed from, +z along its normal."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/pylib')
import numpy as np, gemmi, json, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from concurrent.futures import ProcessPoolExecutor
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out/prot'; os.makedirs(OUT, exist_ok=True)
MASS = dict(C=12, N=14, O=16, S=32, P=31)
def load(i, assembly=False):
    s = gemmi.read_structure(HERE + '/pdb/%s.cif.gz' % i); s.setup_entities(); m = s[0]
    if assembly and len(s.assemblies): m = gemmi.make_assembly(s.assemblies[0], m, gemmi.HowToNameCopiedChain.AddNumber)
    names = {}
    for e in s.entities:
        for sub in e.subchains: names[sub] = e.name
    desc = {}
    b = gemmi.cif.read(HERE + '/pdb/%s.cif.gz' % i).sole_block()
    for r in b.find('_entity.', ['id', 'pdbx_description']): desc[r[0]] = gemmi.cif.as_string(r[1])
    P, C, K = [], [], []
    for ch in m:
        for r in ch:
            if r.name in ('HOH', 'WAT'): continue
            d = desc.get(names.get(r.subchain, names.get(r.subchain.split(':')[0], '')), '') if r.subchain else ''
            for a in r:
                if a.element.name == 'H': continue
                P.append([a.pos.x, a.pos.y, a.pos.z]); C.append(d); K.append(ch.name)
    return np.array(P) / 10, np.array(C), np.array(K)                         # nm
def surf(p, tris, sig=0.42, lev=None):
    import meshoptimizer as mo
    h = min(0.35, sig * .75); h = max(h, (np.ptp(p, axis=0).max() + 4) / 150); sig = max(sig, 1.1 * h); lo = p.min(0) - 5 * sig; n = np.ceil((np.ptp(p, axis=0) + 10 * sig) / h).astype(int)
    g = np.zeros(n, np.float32); np.add.at(g, tuple(np.round((p - lo) / h).astype(int).T), 1); g = ndi.gaussian_filter(g, sig / h) / h ** 3       # atoms per nm3, solid protein is about 55
    f0 = ndi.binary_fill_holes(g > 14); g = np.where(f0 & (g < 14), 30, g); g = ndi.gaussian_filter(g, .6)
    v, f, _, _ = marching_cubes(g, 14); v = v * h + lo
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    _, l = cc(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(v), len(v))), directed=False); c = np.bincount(l[f[:, 0]]); f = f[c[l[f[:, 0]]] > .06 * c.max()]
    v = v.astype(np.float32); idx = np.ascontiguousarray(f, np.uint32).ravel(); d = np.zeros_like(idx)
    k = mo.simplify(d, idx, v, target_index_count=tris * 3, target_error=1.0, options=mo.SIMPLIFY_ERROR_ABSOLUTE); f = d[:k].reshape(-1, 3); u, inv = np.unique(f, return_inverse=True); v, f = v[u], inv.reshape(-1, 3)
    if np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) < 0: f = f[:, ::-1]
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr = np.zeros_like(v)
    for i in range(3): np.add.at(nr, f[:, i], fn)
    q = np.argwhere(g > 14)[:: 1] * h + lo
    return v, nr / (np.linalg.norm(nr, axis=1)[:, None] + 1e-9), f, q
def far(v, f, tris):
    import meshoptimizer as mo
    v = np.ascontiguousarray(v, np.float32); idx = np.ascontiguousarray(f, np.uint32).ravel(); d = np.zeros_like(idx); k = mo.simplify(d, idx, v, target_index_count=tris * 3, target_error=9.0, options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE)
    f = d[:k].reshape(-1, 3); u, inv = np.unique(f, return_inverse=True); v, f = v[u], inv.reshape(-1, 3); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = np.zeros_like(v); [np.add.at(n, f[:, i], fn) for i in range(3)]; return v, n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9), f
def turn(z, x=None):
    z = z / np.linalg.norm(z); x = np.array([1., 0, 0]) if x is None else x; x = x - x @ z * z; x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z])
def save(name, p, tris, src, note='', **kw):
    v, n, f, q = surf(p, tris, **kw); step = 2.0; vox = np.unique(np.round(q / step).astype(int), axis=0) * step
    np.savez(OUT + '/%s.npz' % name, v=(v / 100).astype(np.float32), n=n.astype(np.float32), f=f.astype(np.int32), vox=vox.astype(np.float32), vol=len(q) and float(np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) / 6))
    a, b, c = far(v, f, max(36, tris // 10)); np.savez(OUT + '/%s_far.npz' % name, v=(a / 100).astype(np.float32), n=b.astype(np.float32), f=c.astype(np.int32)); note += 'far version %d triangles' % len(c)
    return '%-12s %5d triangles  %4.1f x %4.1f x %4.1f nm  z %5.1f..%5.1f  volume %6.0f nm3  %d atoms  %s %s' % (name, len(f), *np.ptp(v, axis=0), v[:, 2].min(), v[:, 2].max(), float(np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) / 6), len(p), src, note)
has = lambda c, *w: np.array([any(x in s.lower() for x in w) for s in c])
def atp():
    p, c, k = load('8H9S'); low = np.char.lower(c.astype(str))
    ring = has(c, 'f(0) complex subunit c', 'subunit c1', 'subunit c,', 'proteolipid') | np.isin(low, ['atp synthase f(0) complex subunit c1, mitochondrial'])
    al = has(c, 'subunit alpha', 'subunit beta'); ax = p[al].mean(0) - p[ring].mean(0)
    ro = ring | has(c, 'subunit gamma', 'subunit delta', 'subunit epsilon')
    R = turn(ax); q = (p - p[ring].mean(0)) @ R.T; per = has(c, 'subunit b', 'peripheral') & ~al
    a = q[per][:, :2].mean(0); a /= np.linalg.norm(a); T = np.array([[a[0], a[1], 0], [-a[1], a[0], 0], [0, 0, 1]]); q = q @ T.T    # peripheral stalk points along +x, away from the partner
    q = q - [0, 0, 3.5]                                                           # ring centre in the middle of the 7 nm membrane
    r = [str(sorted(set(c))), 'ring atoms %d rotor atoms %d of %d' % (ring.sum(), ro.sum(), len(p))]
    r.append(save('atp_stator', q[~ro], 1700, '8H9S')); r.append(save('atp_rotor', q[ro], 900, '8H9S', sig=0.36)); return r
def respirasome():
    p, c, k = load('5XTH'); low = [s.lower() for s in c]; core = [has(c, w) for w in ('oxidoreductase chain 1', 'oxidoreductase chain 2', 'oxidoreductase chain 4', 'oxidoreductase chain 5', 'cytochrome c oxidase subunit 1', 'cytochrome b')]
    ce = []
    for m in core:
        for x in sorted(set(k[m])):
            if (m & (k == x)).sum() > 1500: ce.append(p[m & (k == x)].mean(0))
    ce = np.array(ce); o = ce.mean(0); n = np.linalg.svd(ce - o)[2][2]; arm = p[has(c, 'flavoprotein 1', 'flavoprotein 2', 'iron-sulfur protein 1', 'subunit s1', '75 kda')]
    if arm.size and (arm.mean(0) - o) @ n < 0: n = -n
    q = (p - o) @ turn(n).T - [0, 0, 3.5]; return ['%d plane points, arm atoms %d' % (len(ce), len(arm)), save('respirasome', q, 3600, '5XTH', sig=.55)]
def cii():
    p, c, k = load('8GS8'); m = has(c, 'cytochrome b560', 'cytochrome b small'); s = has(c, 'flavoprotein'); a = p[s].mean(0) - p[m].mean(0)
    return [str(sorted(set(c)))[:300], save('complex2', (p - p[m].mean(0)) @ turn(a).T - [0, 0, 3.5], 700, '8GS8')]
def barrel(i, name, tris, key=None):
    p, c, k = load(i); m = has(c, key) if key else np.ones(len(p), bool); one = m & (k == k[m][0]); q = p[one] - p[one].mean(0); w, V = np.linalg.eigh(q.T @ q); a = V[:, 0] if w[1] - w[0] > w[2] - w[1] else V[:, 2]
    q = (p - p[m].mean(0)) @ turn(a).T; q[:, 2] += (.9 - q[:, 2].max()) if name == 'vdac' else -3.5       # the barrel is shorter than the membrane is thick, so its rim is set 0.9 nm above the face
    return [str(sorted(set(c)))[:240], save(name, q, tris, i)]
def plain(i, name, tris, asm, kw={}):
    p, c, k = load(i, asm); return [save(name, p - p.mean(0), tris, i, **kw)]
if __name__ == '__main__':
    t = time.time(); J = [(atp, ()), (respirasome, ()), (cii, ()), (barrel, ('2JK4', 'vdac', 420)), (barrel, ('7CK6', 'tom', 900, 'tom40')),
        (plain, ('3J9M', 'ribosome', 2600, False, dict(sig=.6))), (plain, ('4PJ1', 'hsp60', 1500, True, dict(sig=.6))), (plain, ('1L1F', 'gdh', 420, True)), (plain, ('2DFD', 'mdh', 260, True)), (plain, ('5UZR', 'citsyn', 300, True)),
        (plain, ('5UPP', 'fumarase', 380, True)), (plain, ('1B0J', 'aconitase', 220, True)), (plain, ('6CT0', 'pdc', 2200, True, dict(sig=.6))), (plain, ('1HRC', 'cytc', 120, True))]
    with ProcessPoolExecutor(8) as ex:
        for f in [ex.submit(a, *b) for a, b in J]:
            try: print('\n'.join(f.result()))
            except Exception as e: print('FAIL', repr(e))
    print('%.0f s' % (time.time() - t))
