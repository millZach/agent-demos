"""Where do the two membranes cross? python where.py <field dir> <mesh dir>. Prints the places and the exact fields there."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from cross import *; import json; from scipy import ndimage as ndi; from scipy.cluster.hierarchy import fcluster, linkage
FD, MD = sys.argv[1:3]; M = json.load(open(FD + '/meta.json')); lo = np.array(M['lo']); C = np.array([800., 60, 20]); B = np.load(FD + '/body.npy', mmap_mode='r'); D = np.load(FD + '/inner.npy', mmap_mode='r')
o, i = [np.load(MD + '/%s.npz' % k) for k in ('outer', 'inner')]; e, t = hits(o['v'], o['f'], i['v'], i['f']); e2, t2 = hits(i['v'], i['f'], o['v'], o['f'])
p = np.r_[o['v'][e], i['v'][t], i['v'][e2], o['v'][t2]].astype(float) * 100 + C; l = fcluster(linkage(p, 'single'), 40, 'distance')
for k in range(1, l.max() + 1):
    q = p[l == k].mean(0); x = np.round((q - lo) / M['h']).astype(int); s = tuple(slice(a - 16, a + 17) for a in x); b, d = np.array(B[s]), np.array(D[s])
    print('place', k, 'points', (l == k).sum(), 'nm', q.round(), 'unit', ((q - C) / 100).round(2), '| highest body value on the inner membrane face %.1f nm (about -15 wanted, crossing above -7)' % b[np.abs(d) < 1.5].max(), '| steepness of the body field %.2f to %.2f' % tuple(np.percentile(np.sqrt(sum(g * g for g in np.gradient(b, M['h']))), [1, 99])), '| nearest tube end %.0f nm' % np.linalg.norm(np.array(M['junctions']) - q, axis=1).min())
