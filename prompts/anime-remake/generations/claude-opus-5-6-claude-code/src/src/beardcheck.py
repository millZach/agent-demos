"""beardcheck.py : when does the beard leave his chest? Takes seconds. Reads the raw chains of the last bake"""
import numpy as np
SH = '/root/work/anime/share/'
z = np.load(SH + 'pts_master.npz'); X = z['pts'].astype(float); C = [str(c) for c in z['chains']]
b = np.load(SH + 'body_master.npz'); n = [str(q) for q in b['names']]; P, W = b['P'].astype(float), b['W'].astype(float)
i = C.index('dyn_beard_00'); B = X[:, i]
c, h = P[:, n.index('spine_03')], P[:, n.index('head')]
R = W[:, n.index('spine_03')]
loc = np.einsum('fji,fkj->fki', R, B - c[:, None])                # in the frame of his chest
rest = loc[60]
up = loc[:, -4:, 2].max(1) - loc[:, 0, 2]                          # end of the braid above the chin?
v = np.linalg.norm(np.diff(loc[:, -1], axis=0), axis=1) * 24
bad = np.where(up > -.15)[0]
for g in np.split(bad, np.where(np.diff(bad) > 2)[0] + 1):
    if len(g): print('end of the braid high: %.2f to %.2f, highest %.2f m over the chin at %.2f' % (g[0] / 24, g[-1] / 24, up[g].max(), g[np.argmax(up[g])] / 24))
f = np.where(v > 7)[0]
for g in np.split(f, np.where(np.diff(f) > 3)[0] + 1):
    if len(g): print('fast: %.2f to %.2f, %.0f m/s against his chest' % (g[0] / 24, g[-1] / 24, v[g].max()))
