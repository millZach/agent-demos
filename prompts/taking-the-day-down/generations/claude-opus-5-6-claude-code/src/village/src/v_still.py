"""What the approved cloth of the still looks like in numbers."""
import numpy as np
from layout import *
Q = np.load(f'{DATA}/silk_village.npz'); X = Q['X']; print({k: Q[k].shape for k in Q.files}, 'hold', Q['hold']); q = np.load(f'{DATA}/village_lights.npz'); print('hook', q['hook'], 'vane', q['vane'], 'smoke', q['smoke'].shape, 'lights', q['lights'].shape)
H = X[0]; v = np.load(f'{DATA}/village.npy'); x0, y0, d, nx, ny = grid('village')
for x_ in (60, 100, 140, 180, 220, 245, 250.6, 260, 280, 320, 370, 420):
    i = int(np.abs(H[:, 0] - x_).argmin()); print(i, ' '.join(f'({X[j, i, 0]:.0f} {X[j, i, 1]:.0f} {X[j, i, 2]:.1f} b{Q["back"][j, i]:.0f})' for j in (0, 20, 60, 120, 200, 300, 400, 600)), 'cell', np.round(np.linalg.norm(X[0, i + 1] - X[0, i]), 2), np.round(np.linalg.norm(X[1, i] - X[0, i]), 2))
print('ground at hook', v[int((q['hook'][1] - y0) / d), int((q['hook'][0] - x0) / d)]); pads = np.load(f'{DATA}/village_pads.npy'); print(pads.round(1))
