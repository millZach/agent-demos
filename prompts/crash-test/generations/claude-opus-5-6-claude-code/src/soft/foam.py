"""gpu py/bin/python soft/foam.py     makes the rubber tail one moulded piece: a soft foam core in the hollow trunk and rubber in the shut lines (SOFT/foam.npz, only simulated, never drawn)"""
import numpy as np, os, sys, warp as wp
from scipy.spatial import cKDTree
from scipy.ndimage import binary_dilation
sys.path.insert(0, '/work/crash/src'); from clock import ZONE
RAW = os.environ.get('SOFT', '/work/crash/cache/soft_raw'); XR = ZONE['butter'][2]; m = np.load(f'{RAW}/rubber_mesh.npz'); z = np.load(f'{RAW}/part.npz'); sp = float(z['sp']); v, f, part, names = m['rest'], m['tris'], m['part'], [str(k) for k in m['parts']]; FS = sp * 1.6
wp.init(); wp.config.quiet = True
@wp.kernel
def inside(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), out: wp.array(dtype=wp.int32)):
    i = wp.tid(); n = 0
    for k in range(5):
        d = wp.vec3(0.0, 1.0, 0.0)
        if k == 1: d = wp.vec3(0.0, -1.0, 0.0)
        if k == 2: d = wp.vec3(0.0, 0.0, 1.0)
        if k == 3: d = wp.vec3(0.0, 0.0, -1.0)
        if k == 4: d = wp.vec3(1.0, 0.0, 0.0)
        if wp.mesh_query_ray(mesh, p[i], d, 2.5).result: n += 1
    if n == 5: out[i] = 1
mesh = wp.Mesh(wp.array(v, dtype=wp.vec3), wp.array(f.ravel(), dtype=wp.int32)); g = np.stack(np.meshgrid(np.arange(XR + FS / 2, 5.6, FS), np.arange(-1.0, 1.0, FS), np.arange(.25, 1.1, FS), indexing='ij'), -1).reshape(-1, 3).astype(np.float32)
o = wp.zeros(len(g), dtype=wp.int32); wp.launch(inside, len(g), [mesh.id, wp.array(g, dtype=wp.vec3), o]); g = g[o.numpy() == 1]
lo = np.array([XR - .02, -1.06, .1]); dim = (270, 530, 260); r = z['x0'][z['kind'] == 1]; occ = np.zeros(dim, bool); i = np.floor((r - lo) / sp).astype(int); ok = ((i >= 0) & (i < dim)).all(1); occ[tuple(i[ok].T)] = True; occ = binary_dilation(occ, iterations=1)
i = np.floor((g - lo) / sp).astype(int); g = g[~occ[tuple(i.T)]]
G = []; use = np.unique(np.stack([f.ravel(), np.repeat(part, 3)], 1), axis=0); vp = np.zeros(len(v), int); vp[use[:, 0]] = use[:, 1]; ids = [k for k, n in enumerate(names) if not n.startswith(('rail', 'fuel', 'spare', 'jack', 'tail_pipe', 'body_mounts', 'crossmember'))]
for a in ids:
    A = v[vp == a]; B = v[(vp != a) & np.isin(vp, ids)]; d, j = cKDTree(B).query(A, distance_upper_bound=.012); k = np.isfinite(d) & (d > .002)
    for s in (.15, .38, .62, .85): G.append(A[k] * (1 - s) + B[j[k]] * s)
G = np.concatenate(G); q = np.unique(np.floor((G - lo) / (sp * .9)).astype(int), axis=0, return_index=True)[1]; G = G[q]
G = G + np.random.default_rng(3).uniform(-.1, .1, G.shape) * sp; g = g + np.random.default_rng(2).uniform(-.12, .12, g.shape) * FS
np.savez(f'{RAW}/foam.npz', x0=np.concatenate([G, g]).astype(np.float32), kind=np.r_[np.full(len(G), 1), np.full(len(g), 2)].astype(np.int32), vol=(FS / sp) ** 3); print('seam', len(G), 'foam', len(g), g.min(0), g.max(0))
