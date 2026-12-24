"""numbers of a finished cache: verify.py <run>  (seam to the glass zone, wall, jerky points, size)"""
import numpy as np, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../src'); import clock as ck
D = os.path.dirname(os.path.abspath(__file__)) + f'/../cache_final/steel_{sys.argv[1]}/'; d = np.load(D + 'mesh.npz'); P = np.load(D + 'pos.npy', mmap_mode='r'); T = np.load(D + 't.npy'); n = len(d['rest']); pt = np.zeros(n, int); pt[d['tris'].ravel()] = np.repeat(d['part'], 3); nm = np.array([str(k) for k in d['parts']])
print(sys.argv[1], P.shape, 't', T[0], T[-2:], 'last frame equal', bool((P[-1] == P[-2]).all()))
s = (d['rest'][:, 0] > ck.ZONE['steel'][2] - .002) & np.isin(nm[pt], ['hood', 'fender_L', 'fender_R'])
for t in (3, 6, 7.5, 7.9): i = np.searchsorted(T, t); print('seam %.2f s: %.2f mm' % (T[i], np.abs(np.asarray(P[i])[s] - d['rest'][s] - [float(ck.D(T[i])), 0, 0]).max() * 1000), end=' | ')
print(); C = collections.defaultdict(list)
for i in range(3, 285, 6):
    a = np.linalg.norm(np.asarray(P[i + 1]) - 2 * np.asarray(P[i]) + np.asarray(P[i - 1]), axis=1) * 1000; c = nm[pt[a > 5]]; C[int(T[i])].append((len(c), collections.Counter(c).most_common(2)))
for k, v in C.items(): m = max(v, key=lambda z: z[0]); print(k, 's points jerking > 5 mm: mean', int(np.mean([z[0] for z in v])), 'worst', m)
x = np.asarray(P[-1]); print('min X over all %.4f' % min(float(np.asarray(P[i])[:, 0].min()) for i in range(0, len(T), 10)), 'end: X p99 %.3f max %.3f' % (np.percentile(x[:, 0], 99), x[:, 0].max()))
