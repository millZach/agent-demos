"""DNA nucleoid and calcium phosphate granule. python extras.py <prot dir>"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/pylib')
import numpy as np, numba as nb; from scipy import ndimage as ndi; from skimage.measure import marching_cubes; import meshoptimizer as mo
OUT = sys.argv[1]; rng = np.random.default_rng(3); AX = np.array([50., 43, 41])
@nb.njit
def walk(n, step, ax, seed):
    np.random.seed(seed); P = np.zeros((n, 3)); d = np.array([1., 0, 0]); P[0] = 0
    for i in range(1, n):
        best = 1e9; bd = d
        for k in range(26):
            t = d + np.random.normal(0, .55, 3); p = P[i-1] + step * t / np.sqrt((t*t).sum()); r = np.sqrt(((p/ax)**2).sum()); c = 40 * max(r-.93, 0.) + .15*np.random.random()
            for j in range(0, i-6):
                q = ((P[j]-p)**2).sum()
                if q < 30: c += (30-q)*.02
            if c < best: best = c; bd = t/np.sqrt((t*t).sum())
        d = bd; P[i] = P[i-1] + step*d
    return P
def tube(P, ra, rb, pitch, sides):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.zeros_like(P); u = np.cross(T[0], [0, 0, 1.]); 
    for i in range(len(P)): u = u - u @ T[i] * T[i]; u /= np.linalg.norm(u); N[i] = u
    B = np.cross(T, N); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = np.arange(sides) / sides * 2 * np.pi; w = s / pitch * 2 * np.pi if pitch else 0 * s
    R = ra * np.abs(np.cos(a)) + rb * np.abs(np.sin(a)) if pitch else np.full(sides, ra); an = a[None] + w[:, None]
    v = P[:, None] + R[None, :, None] * (np.cos(an)[..., None] * N[:, None] + np.sin(an)[..., None] * B[:, None]); n = (v - P[:, None]); v = v.reshape(-1, 3); n = n.reshape(-1, 3); n /= np.linalg.norm(n, axis=1)[:, None]
    i = np.arange(len(P) - 1)[:, None] * sides; k = np.arange(sides)[None]; k2 = (k + 1) % sides; f = np.stack([np.stack([i + k, i + k2, i + sides + k2], -1), np.stack([i + k, i + sides + k2, i + sides + k], -1)], 2).reshape(-1, 3)
    c = np.array([[0, k, k + 1] for k in range(1, sides - 1)]); f = np.r_[f, c[:, ::-1], c + (len(P) - 1) * sides]; return v, n, f
def blob(sub=0):
    import trimesh; m = trimesh.creation.icosphere(subdivisions=sub); return np.array(m.vertices), np.array(m.faces)
def nucleoid(name, step, sides, pitch, nb_, sub):
    W = walk(1360, 4.0, AX, 11); W = ndi.gaussian_filter1d(W, 1.1, axis=0); s = np.arange(len(W)); t = np.arange(0, len(W) - 1, step / 4.0); P = np.stack([np.interp(t, s, W[:, k]) for k in range(3)], 1) if step >= 4 else ndi.map_coordinates(W, [np.repeat(t[:, None], 3, 1), np.repeat(np.arange(3)[None], len(t), 0)], order=3)
    v, n, f = tube(P, 1.25 if not pitch else 1.35, .8, pitch, sides); V, N, F = [v], [n], [f]; o = len(v); bv, bf = blob(sub); c = W[np.linspace(5, len(W) - 6, nb_).astype(int)] + rng.normal(0, .8, (nb_, 3))
    for x in c: q = bv * rng.uniform(1.9, 2.9, 3); V.append(q + x); N.append(q / np.linalg.norm(q, axis=1)[:, None]); F.append(bf + o); o += len(bv)
    v, n, f = np.concatenate(V), np.concatenate(N), np.concatenate(F); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); np.savez(OUT + '/%s.npz' % name, v=(v / 100).astype(np.float32), n=n.astype(np.float32), f=f.astype(np.int32), vox=np.zeros((1, 3), np.float32), vol=1.); print(name, len(f), 'triangles, DNA length %.2f um' % (L / 1000), 'size', np.ptp(v, axis=0).round())
nucleoid('nucleoid', 4.0, 4, 0, 200, 0); nucleoid('nucleoid_hi', .55, 8, 3.4, 420, 2)
g = np.stack(np.meshgrid(*[np.arange(-26, 26.1, .8)] * 3, indexing='ij')); r = np.sqrt((g[0] / 1.0) ** 2 + (g[1] / .92) ** 2 + (g[2] / .85) ** 2); nz = sum(a * ndi.gaussian_filter(rng.normal(size=r.shape), s) / ndi.gaussian_filter(rng.normal(size=r.shape), s).std() for a, s in ((2.4, 6), (1.5, 2.6), (.7, 1.3)))
for name, t in (('granule', 420), ('granule_hi', 9000)):
    v, f, _, _ = marching_cubes(r - 16.5 + nz, 0); v = v * .8 - 26; idx = np.ascontiguousarray(f, np.uint32).ravel(); d = np.zeros_like(idx); v = v.astype(np.float32); k = mo.simplify(d, idx, v, target_index_count=t * 3, target_error=3., options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE); f = d[:k].reshape(-1, 3); u, inv = np.unique(f, return_inverse=True); v, f = v[u], inv.reshape(-1, 3)
    if np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) < 0: f = f[:, ::-1]
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); [np.add.at(n, f[:, i], fn) for i in range(3)]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    np.savez(OUT + '/%s.npz' % name, v=(v / 100).astype(np.float32), n=n.astype(np.float32), f=f.astype(np.int32), vox=np.zeros((1, 3), np.float32), vol=1.); print(name, len(f), 'size nm', np.ptp(v, axis=0).round())
