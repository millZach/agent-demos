"""inside.py <data set> : before the burst every living ball has to be inside the drum (r below 184 mm, between floor and lid); and how deep balls sit in each other (mm), every 6th picture"""
import sys, numpy as np; sys.path.insert(0, '/root/work/ball'); import geo
from scipy.spatial import cKDTree
from multiprocessing import Pool
C = '/root/work/ball/cache/%s/balls/' % sys.argv[1]
def one(f):
    d = np.load(C + f'{f:05d}.npy'); a = d[:, 29] > .5; p = d[a, 8:11] - [0, 0, geo.Z0]; u = d[a, 15]; r = np.hypot(p[:, 0], p[:, 1]); pr = cKDTree(p).query_pairs(.0112, output_type='ndarray'); ov = 0
    if len(pr): full = (u[pr] > .98).all(1); q = pr[full]; ov = (.012 - np.linalg.norm(p[q[:, 0]] - p[q[:, 1]], axis=1)).max() * 1000 if len(q) else 0
    return f, r.max() * 1000, p[:, 2].min() * 1000, p[:, 2].max() * 1000, ov
if __name__ == '__main__':
    with Pool(8) as p: R = np.array(p.map(one, range(840, 2382, 6), 8))
    print('widest r %.1f mm at %.2f s | lowest %.1f | highest %.1f mm (floor to lid 6 to %.0f) | deepest pair %.2f mm at %.2f s, pictures with a pair deeper than 1 mm: %d of %d' % (R[:, 1].max(), R[R[:, 1].argmax(), 0] / 60, R[:, 2].min(), R[:, 3].max(), geo.DEPTH * 1000 - 6, R[:, 4].max(), R[R[:, 4].argmax(), 0] / 60, (R[:, 4] > 1).sum(), len(R)))
