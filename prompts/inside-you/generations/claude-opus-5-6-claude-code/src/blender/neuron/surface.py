"""Skeleton -> surface with soft joints (signed distance, marching cubes in blocks), plus spine positions. Units: micrometres.
   python surface.py skeleton.npz surface.npz [voxel]"""
import sys, time, numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
src, out = sys.argv[1:3]; V = float(sys.argv[3]) if len(sys.argv) > 3 else 0.34; B = 56; t0 = time.time()
d = np.load(src); pos, par, r, ax, ar, ad = (d[k].astype('f8') for k in ('pos', 'par', 'r', 'axon', 'axon_r', 'axon_d')); par = par.astype(int)
a = np.concatenate([pos[par[1:]], ax[:-1]]); b = np.concatenate([pos[1:], ax[1:]])
ra = np.concatenate([r[par[1:]], ar[:-1]]); rb = np.concatenate([r[1:], ar[1:]])
SC, SR = np.array([0.6, 0, -12.5]), np.array([14.6, 12.6, 17.0])           # cell body, about 30 um
reach = np.where(np.linalg.norm((a + b) / 2 - SC, axis=1) < 45, 4.4, 2.4)[:, None]    # near the cell body the soft joint reaches further
lo = np.minimum(a, b) - np.maximum(ra, rb)[:, None] - reach; hi = np.maximum(a, b) + np.maximum(ra, rb)[:, None] + reach
S = B * V; ORG = np.minimum(lo.min(0), SC - SR - 4) - 1

def noise(p, f, seed):                                                    # cheap smooth unevenness
    q = p * f; k = np.random.default_rng(seed).normal(0, 1, (5, 3)); k /= np.linalg.norm(k, axis=1)[:, None]
    return sum(np.sin(q @ (k[i] * (1 + 0.37 * i)) + 1.7 * i + 1.3 * np.sin(q @ np.roll(k[i], 1) * 0.6)) for i in range(5)) / 5

def field(p, ids):
    e = np.zeros(len(p)); K = 0.22
    for i in ids:
        ba = b[i] - a[i]; h = np.clip((p - a[i]) @ ba / (ba @ ba + 1e-12), 0, 1)
        dist = np.linalg.norm(p - a[i] - h[:, None] * ba, axis=1) - (ra[i] + (rb[i] - ra[i]) * h)
        e += np.exp(np.clip(-dist / K, -60, 60))
    f = -K * np.log(e + 1e-26)
    q = (p - SC) / SR; m = np.linalg.norm(q, axis=1); body = (m - 1) * SR.min() * 0.98
    if body.min() < 8:
        body = body - 0.45 * noise(p, 0.30, 3) - 0.12 * noise(p, 1.1, 4); k = 3.2; h = np.clip(0.5 + 0.5 * (body - f) / k, 0, 1)
        f = body * (1 - h) + f * h - k * h * (1 - h)
    return f - 0.045 * noise(p, 2.1, 1) - 0.02 * noise(p, 6.0, 2)

def block(job):
    c, ids = job; g = np.arange(B + 1) * V; o = ORG + np.array(c) * S
    p = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3) + o
    f = np.full(len(p), 9.0); near = np.ones(len(p), bool)
    if len(ids):                                                            # only samples close to something
        mid = (a[ids] + b[ids]) / 2; rad = np.linalg.norm(b[ids] - a[ids], axis=1) / 2 + np.maximum(ra[ids], rb[ids])
        dd, _ = cKDTree(mid).query(p, distance_upper_bound=rad.max() + (3.6 if np.linalg.norm(o + S / 2 - SC) < 60 else 1.3)); near = np.isfinite(dd)
    near |= np.linalg.norm((p - SC) / SR, axis=1) < 1.45
    if not near.any(): return None
    f[near] = field(p[near], ids); f = f.reshape(B + 1, B + 1, B + 1)
    if f.min() >= 0 or f.max() <= 0: return None
    v, t, _, _ = marching_cubes(f, 0, spacing=(V, V, V)); edge = ((v < 1e-6) | (v > S - 1e-6)).any(1); return v + o, t.astype('i4'), edge

if __name__ == '__main__':
    from collections import defaultdict
    jobs = defaultdict(list); c0 = np.floor((lo - ORG) / S).astype(int); c1 = np.floor((hi - ORG) / S).astype(int)
    for i in range(len(a)):
        for x in range(c0[i, 0], c1[i, 0] + 1):
            for y in range(c0[i, 1], c1[i, 1] + 1):
                for z in range(c0[i, 2], c1[i, 2] + 1): jobs[(x, y, z)].append(i)
    q0 = np.floor((SC - SR * 1.4 - ORG) / S).astype(int); q1 = np.floor((SC + SR * 1.4 - ORG) / S).astype(int)
    for x in range(q0[0], q1[0] + 1):
        for y in range(q0[1], q1[1] + 1):
            for z in range(q0[2], q1[2] + 1): jobs[(x, y, z)]
    J = sorted(((c, np.array(i, int)) for c, i in jobs.items()), key=lambda j: -len(j[1]))
    with Pool(int(sys.argv[4]) if len(sys.argv) > 4 else 4) as pool: parts = [q for q in pool.imap_unordered(block, J, 4) if q]
    vs = np.concatenate([q[0] for q in parts]); off = np.cumsum([0] + [len(q[0]) for q in parts[:-1]]); fs = np.concatenate([q[1] + o for q, o in zip(parts, off)])
    rim = np.where(np.concatenate([q[2] for q in parts]))[0]; del parts          # only points on block walls have a twin
    tree = cKDTree(vs[rim]); near = tree.query(vs[rim], k=8, distance_upper_bound=V * 0.02)[1]; near = np.where(near < len(rim), near, len(rim)); own = np.minimum(near.min(1), np.arange(len(rim)))
    to = np.arange(len(vs)); to[rim] = rim[own]; used = to == np.arange(len(vs)); new = np.cumsum(used) - 1; fs = new[to[fs]].astype('i4'); vs = vs[used]
    fs = fs[(fs[:, 0] != fs[:, 1]) & (fs[:, 1] != fs[:, 2]) & (fs[:, 0] != fs[:, 2])]
    e = np.sort(np.concatenate([fs[:, [0, 1]], fs[:, [1, 2]], fs[:, [2, 0]]]), 1); _, n = np.unique(e[:, 0].astype('i8') * len(vs) + e[:, 1], return_counts=True)
    vol = np.einsum('ij,ij->i', vs[fs[:, 0]].astype('f8'), np.cross(vs[fs[:, 1]], vs[fs[:, 2]])).sum() / 6
    if vol < 0: fs = fs[:, ::-1]; vol = -vol
    # spines: 6.3 to 7.1 per um on thin branches (eLife 105013), few on thick ones
    rng = np.random.default_rng(5); i = np.arange(1, len(pos)); L = np.linalg.norm(pos[i] - pos[par[i]], axis=1)
    dens = np.where(r[i] < 0.75, 6.8, np.where(r[i] < 1.3, 3.0, 0.25)) * np.clip((np.linalg.norm(pos[i], axis=1) - 25) / 20, 0, 1)
    if 'spot' in d: dens = np.where(np.linalg.norm(pos[i] - d['spot'], axis=1) < 2.35, 0, dens)            # the film puts its detailed bump here
    k = np.repeat(i, rng.poisson(L * dens)); u = rng.random(len(k))[:, None]; c = pos[par[k]] * (1 - u) + pos[k] * u
    w = pos[k] - pos[par[k]]; w /= np.linalg.norm(w, axis=1)[:, None] + 1e-9; n_ = rng.normal(0, 1, w.shape); n_ -= (n_ * w).sum(1)[:, None] * w; n_ /= np.linalg.norm(n_, axis=1)[:, None]
    at = c + n_ * (r[k] * 0.86)[:, None]; dirn = n_ + rng.normal(0, 0.28, n_.shape); dirn /= np.linalg.norm(dirn, axis=1)[:, None]
    np.savez(out, v=vs.astype('f4'), f=fs.astype('i4'), spine_at=at.astype('f4'), spine_dir=dirn.astype('f4'), spine_scale=np.clip(rng.lognormal(0, 0.26, len(k)), 0.5, 1.9).astype('f4'))
    print(f'{len(vs)} points, {len(fs)} triangles, open or doubled edges {(n != 2).sum()}, volume {vol:.0f} um3, {len(k)} spines, {len(J)} blocks, {time.time() - t0:.0f} s')
