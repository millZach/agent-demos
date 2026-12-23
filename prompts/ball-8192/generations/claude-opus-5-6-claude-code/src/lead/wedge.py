"""wedge.py <data set> : F_045, a piece of the drum's floor, stays wedged in the machine after the burst. In the simulation it pops out at 60.6 s, outside the picture, right through the last doubling.
It keeps the pose it has had since 60.3 s. Everything else is as simulated."""
import sys, os, numpy as np
C = f'/root/work/ball/cache/{sys.argv[1]}/'; f = C + 'pieces.npz'; Z = dict(np.load(f)); i = [str(a) for a in Z['names']].index('F_045'); k = 3618 - int(Z['first_frame'])
for a in ('x', 'q'): Z[a][k:, i] = Z[a][k, i]
for a in ('x3', 'q3'): Z[a][k:, :, i] = Z[a][k, 1, i]
np.savez(C + 'pieces_new.npz', **Z); os.replace(C + 'pieces_new.npz', f); X = np.load(f)['x']; print('F_045 stays at', X[k:, i].min(0).round(4), X[k:, i].max(0).round(4))
