"""Smoothed surfaces of proteins from Protein Data Bank structures. molecule.py <name ...>
Out: tmp/mol/<name>_web.npz and _fine.npz, 1 unit = 100 nm (1 A = 0.001), z = out of the cell, z = 0 = middle of the membrane."""
import sys, os, json, gzip, numpy as np
sys.path.insert(0, '/root/work/insideyou/spine/pylib')
import gemmi, fast_simplification as fs, manifold3d
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage import measure
HERE = os.path.dirname(os.path.abspath(__file__)); PDB = '/root/work/insideyou/spine/pdb'; OUT = f'{HERE}/tmp/mol'; os.makedirs(OUT, exist_ok=True)
def atoms(st, chains=None, model=0):
    X, C, S, N = [], [], [], []
    for ch in st[model]:
        if chains and ch.name not in chains: continue
        for r in ch:
            if r.name in ('HOH', 'DUM', 'UNX'): continue
            for a in r:
                if a.element.name != 'H': X.append(a.pos.tolist()); C.append(ch.name); S.append(r.seqid.num); N.append(a.name)
    return np.array(X), np.array(C), np.array(S), np.array(N)
def cif(i, assembly=None):
    st = gemmi.make_structure_from_block(gemmi.cif.read_string(gzip.open(f'{PDB}/{i}.cif.gz', 'rt').read()).sole_block())
    if assembly: st.transform_to_assembly(assembly, gemmi.HowToNameCopiedChain.AddNumber)
    return st
def opm(i): return gemmi.read_structure(f'{PDB}/opm/{i}.pdb')
def fit(A, B):
    a, b = A.mean(0), B.mean(0); U, _, V = np.linalg.svd((A - a).T @ (B - b)); D = np.diag([1, 1, np.sign(np.linalg.det(U @ V))]); R = (U @ D @ V).T; return R, b - R @ a
def principal(X):
    c = X.mean(0); w, v = np.linalg.eigh(np.cov((X - c).T)); v = v[:, ::-1]; v[:, 2] = np.cross(v[:, 0], v[:, 1]); return (X - c) @ v[:, [1, 2, 0]]      # longest axis = z
def solid(v, t):
    try: return 'No' in str(manifold3d.Manifold(manifold3d.Mesh(vert_properties=v.astype(np.float32), tri_verts=t.astype(np.uint32))).status())
    except Exception: return False
def skin(X, sigma, tris, h=None):
    """Smooth surface around the atoms, holding the volume of the protein (18.5 A3 for each heavy atom)."""
    h = h or max(.85, sigma / 2.2); lo = X.min(0) - 4 * sigma - 4; n = np.ceil((X.max(0) + 4 * sigma + 4 - lo) / h).astype(int)
    V = np.zeros(n, np.float32); g = (X - lo) / h; i = np.floor(g).astype(int); f = g - i
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): np.add.at(V, (i[:, 0] + a, i[:, 1] + b, i[:, 2] + c), (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2]))
    V = gaussian_filter(V, sigma / h); want = len(X) * 18.5 / h ** 3; s = np.sort(V.ravel()); iso = s[-min(int(want), len(s) - 1)]
    v, t, _, _ = measure.marching_cubes(V, iso, spacing=(h,) * 3); v += lo; T = v[t]; vol = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum()
    if vol < 0: t = t[:, ::-1]
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.vstack([t[:, :2], t[:, 1:]]); l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v),) * 2), directed=False)[1]; big = [k for k, c in zip(*np.unique(l[t[:, 0]], return_counts=True)) if c > .03 * len(t)]; t = t[np.isin(l[t[:, 0]], big)]
    for agg, more in ((5, 1), (4, 1), (7, 1), (6, 1.05), (3, 1.1), (5, 1.2), (4, 1.3), (7, 1.35), (5, 1.5), (3, 1.6), (5, 1.8), (2, 2), (1, 2.5)):
        a, b = v, t
        for _ in range(5):
            if len(b) <= tris * more * 1.05: break
            a, b = fs.simplify(a.astype(np.float32), b.astype(np.int32), target_reduction=1 - tris * more / len(b), agg=agg); b = b[(b[:, 0] != b[:, 1]) & (b[:, 1] != b[:, 2]) & (b[:, 0] != b[:, 2])]; u, k = np.unique(b, return_inverse=True); a, b = a[u], k.reshape(-1, 3)
        if solid(a, b): break
    n = np.zeros(a.shape); T = a[b].astype(float); fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    for k in range(3): np.add.at(n, b[:, k], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); q = ((a - lo) / h).T                      # shading from the density itself, so few triangles still look smooth
    m = -np.stack([map_coordinates(V, q + np.eye(3)[k][:, None] * .8, order=1) - map_coordinates(V, q - np.eye(3)[k][:, None] * .8, order=1) for k in range(3)], 1); m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12); bad = (m * n).sum(1) < .35; m[bad] = n[bad]
    return a.astype(float), b.astype(np.int64), m
def save(name, X, web, fine, sweb=4.5, sfine=2.4):
    z = X[:, 2]
    for k, (s, n) in dict(web=(sweb, web), fine=(sfine, fine)).items():
        if os.environ.get('LEVEL', k) != k: continue
        v, t, nn = skin(X, s, n); np.savez_compressed(f'{OUT}/{name}_{k}.npz', v=(v * .001).astype(np.float32), t=t.astype(np.int32), n=nn.astype(np.float32)); ok = solid(v, t); print(name, k, 'triangles', len(t), 'closed', ok, end=' | ')
    print('atoms', len(X), 'size nm', np.round(np.ptp(X, axis=0) / 10, 1), 'z nm', round(z.min() / 10, 1), round(z.max() / 10, 1), 'mean z', round(z.mean() / 10, 1), flush=True)
def bilayer(i): return atoms(opm(i))[0]
def onto(new, ref, cn, cr):
    """Move a structure onto a related one that is placed in the membrane, by residues of one chain."""
    X, C, S, N = atoms(cif(new)); Y, D, Q, M = atoms(opm(ref)); a = (C == cn) & (N == 'CA'); b = (D == cr) & (M == 'CA')
    import difflib
    st, so = cif(new), opm(ref); g = lambda s, c: [(gemmi.find_tabulated_residue(r.name).one_letter_code.upper(), [x for x in r if x.name == 'CA'][0].pos.tolist()) for ch in s[0] if ch.name == c for r in ch if any(x.name == 'CA' for x in r)]
    p, q = g(st, cn), g(so, cr); m = difflib.SequenceMatcher(None, ''.join(x[0] for x in p), ''.join(x[0] for x in q), False); A, B = [], []
    for k in m.get_matching_blocks():
        if k.size >= 5: A += [x[1] for x in p[k.a:k.a + k.size]]; B += [x[1] for x in q[k.b:k.b + k.size]]
    A, B = np.array(A), np.array(B)
    for _ in range(6): R, t = fit(A, B); d = np.linalg.norm(A @ R.T + t - B, axis=1); keep = d < max(3, np.percentile(d, 85)); A, B = A[keep], B[keep]
    print(new, 'on', ref, 'residues', len(A), 'mean distance A', round(d[keep].mean(), 2)); return X @ R.T + t
def actin():
    st = cif('6BNO'); ch = [c.name for c in st[0]]; X, C, S, N = atoms(st); ids = [c for c in dict.fromkeys(ch) if ((C == c) & (N == 'CA')).sum() > 300]; ca = {c: X[(C == c) & (N == 'CA')] for c in ids}
    a = ca[ids[0]]; D_ = sorted((np.linalg.norm(ca[c].mean(0) - a.mean(0)), c) for c in ids[1:]); print(D_[:4]); best = D_[0][1]
    n = min(len(a), len(ca[best])); R, t = fit(a[:n], ca[best][:n]); one = X[C == ids[0]]; P = [one]
    for _ in range(12): P.append(P[-1] @ R.T + t)
    print('turn', np.degrees(np.arccos((np.trace(R) - 1) / 2)), 'step', t); P = np.vstack(P); w, v = np.linalg.eig(R); ax = np.real(v[:, np.argmin(abs(w - 1))]); c = P.mean(0); u = np.cross(ax, [1, 0, 0]); u /= np.linalg.norm(u); return (P - c) @ np.c_[u, np.cross(ax, u), ax]
def glud2():
    X = principal(atoms(cif('6LU9'))[0]); w = lambda k: np.ptp(X[(X[:, 2] * k > np.percentile(X[:, 2] * k, 90))][:, :2], axis=0).prod()
    if w(1) < w(-1): X = X * (1, -1, -1)                                  # the wide end is the outer domain
    X[:, 2] -= X[:, 2].min() + 25; top = X[:, 2].max(); Y = principal(atoms(cif('5KC5', '1'))[0]); r = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return np.vstack([X, Y @ r(.4).T + (24, 0, top + 20), Y @ r(1.5).T + (-26, 3, top + 23)])
MAKE = dict(
 ampar=lambda: (bilayer('5weo'), 2500, 9000), glud2=lambda: (glud2(), 2500, 7000), cav21=lambda: (onto('8X90', '7vfs', 'A', 'A'), 2500, 9000), eaat=lambda: (bilayer('8ctc'), 110, 3500),
 aldolase=lambda: (principal(atoms(cif('1XFB', '1'))[0]), 110, 1800), calbindin=lambda: (principal(atoms(cif('2G9B'))[0]), 50, 700), camkii=lambda: (principal(atoms(cif('5U6Y', '1'))[0]), 420, 4000),
 ribosome=lambda: (atoms(cif('4UG0'))[0], 700, 14000), actin=lambda: (actin(), 280, 4000))
SM = dict(ampar=3.4, glud2=3.2, cav21=3.6, aldolase=8.0, calbindin=6.5, eaat=7.0, camkii=9.0, actin=8.0)                    # smoother for the ones that come in thousands
if __name__ == '__main__':
    for n in sys.argv[1:] or MAKE:
        X, a, b = MAKE[n](); c = n in ('ribosome',); X = X - X.mean(0) if c else X; big = n == 'ribosome'; save(n, X, a, b, 9 if big else SM.get(n, 5.0), 5 if big else 2.4)
