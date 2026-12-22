"""raw grids -> .vdb files: d (density) in full cells, s and a (sunlight and skylight, both smooth) in cells twice as large, which halves the memory.
tovdb.py <prefix> <out.vdb> x0 y0 z0 nx ny nz cell [seen.npy] [+ next one ...]. With seen.npy (from seen.py) only the cells a film camera can see are kept."""
import sys, os, time, numpy as np, openvdb as vdb
def grid(k, a, on, h, o):
    g = vdb.FloatGrid(); g.copyFromArray(np.where(on, np.maximum(a, 1e-4), 0).astype('f4'), tolerance=0.0); g.name = k; g.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*o, 1]]); g.saveFloatAsHalf = True; g.gridClass = vdb.GridClass.FOG_VOLUME; g.pruneInactive(); return g
def half(a): n = [(k + 1) // 2 for k in a.shape]; b = np.zeros([2 * k for k in n], 'f4'); b[tuple(slice(k) for k in a.shape)] = a; return b.reshape(n[0], 2, n[1], 2, n[2], 2).sum((1, 3, 5))
def spread(a):      # sum over the six neighbours
    b = np.zeros_like(a)
    for k in range(3): p = [slice(None)] * 3; q = [slice(None)] * 3; p[k], q[k] = slice(1, None), slice(None, -1); b[tuple(p)] += a[tuple(q)]; b[tuple(q)] += a[tuple(p)]
    return b
for job in ' '.join(sys.argv[1:]).split(' + '):
    q = job.split(); p, out = q[:2]; o = np.array(q[2:5], float); n = tuple(map(int, q[5:8])); h = float(q[8]); t0 = time.time()
    r = lambda s: np.fromfile(f'{p}_{s}.raw', 'f4').reshape(n); d = r('d'); d[d < .006] = 0
    if len(q) > 9: M = np.load(q[9]); I, J = (np.clip(((o[k] + np.arange(n[k]) * h + 7000) / 40).astype(int), 0, len(M) - 1) for k in (0, 1)); d[~M[np.ix_(I, J)]] = 0
    d *= np.clip((n[2] - 1 - np.arange(n[2])) / 4, 0, 1).astype('f4'); d[d < .006] = 0; pad = lambda a: np.pad(half(a), 2); w = pad(d);      # no flat cut at the roof; two spare cells all round for the light
    G = [grid('d', d, d > 0, h, o)]
    for k in 'sa':
        v = pad(d * r(k)); u = w.copy(); on = u > 0; v[on] /= u[on]; f = on.astype('f4')
        for _ in range(2): c = spread(f); e = spread(v * f); new = (f == 0) & (c > 0); v[new] = e[new] / c[new]; f[new] = 1      # carry the light a little past the edge, so edges do not darken
        G.append(grid(k, v, f > 0, 2 * h, o + h / 2 - 4 * h))
    vdb.write(out + '.tmp', grids=G); os.replace(out + '.tmp', out); print('wrote', out, ' '.join(f'{g.name} {g.activeVoxelCount() / 1e6:.2f} M' for g in G), f'{time.time() - t0:.1f}s', flush=True)
