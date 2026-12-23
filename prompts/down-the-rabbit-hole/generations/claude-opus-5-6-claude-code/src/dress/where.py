"""which part of the hem rides high. where.py <sim>"""
import sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import common as C
n = sys.argv[1]; p = '%s/sim_%s.npy' % (C.CACHE, n); inf = json.load(open(p.replace('.npy', '.json')))['ranges']; P = np.load(p if os.path.exists(p) else p + '.part.npy', mmap_mode='r')
d = [i for i in range(0, len(P), 10) if np.any(P[i, :50])]
for i in d:
    r = []
    for k in ('skirt', 'petti'):
        a, nv, nu = inf[k]; h = np.array(P[i, a + (nv - 1) * nu:a + nv * nu]); r.append(' '.join('%.3f' % h[int(nu * q / 8), 2] for q in range(8)))
    print('f%3d skirt hem z front>left>back>right %s | petti %s' % (i, *r))
