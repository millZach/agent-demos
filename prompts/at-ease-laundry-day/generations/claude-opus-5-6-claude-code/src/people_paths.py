import numpy as np, os
O = os.environ.get('ATEASE', '/work/atease') + '/people'
W = {w: np.load(f'{O}/act_{w}_B.npz') for w in ('woman', 'child')}
for t in np.arange(52.5, 56.01, .25):
    o = '%.2f' % t
    for w, z in W.items():
        i = int(round((t - z['t'][0]) * 60)); P = z['P'][min(i, len(z['P']) - 1)]; N = list(z['names']); d = P[N.index('thigh_l')] - P[N.index('thigh_r')]; f = np.degrees(np.arctan2(d[1], -d[0])) ; p = P[N.index('pelvis')]; fw = np.array([d[1], -d[0]]); o += '  %s hips %.2f %.2f facing to (%.2f %.2f)' % (w, p[0], p[1], *(fw / np.linalg.norm(fw)))
    print(o)
