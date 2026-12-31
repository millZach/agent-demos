"""Numbers about a movement: where the hem is at certain moments and how high it hangs.   python src/v_look.py <movement> 13.2 13.6 ..."""
import sys, json, numpy as np
from layout import *
from scipy.ndimage import map_coordinates
tag = sys.argv[1]; Q = np.load(f'{DATA}/pull/{tag}/meta.npz'); print({k: Q[k].shape for k in Q.files}); par = json.loads(str(Q['par'])); print({k: par[k] for k in ('way', 'drop', 'letgo', 'catch', 'keep_', 'over', 'longer', 'wider', 'v1') if k in par})
for h in json.loads(str(Q['hold'])): print({k: (np.round(v, 2).tolist() if isinstance(v, list) else v) for k, v in h.items()})
z = np.load(f'{DATA}/village.npy'); x0, y0, d, nx, ny = grid('village'); zn = np.load(f'{DATA}/near.npy'); a0, b0, e, mx, my = grid('near')
gr = lambda x, y: map_coordinates(zn, [[(y - b0) / e - .5], [(x - a0) / e - .5]], order=1, mode='nearest')[0]
for t in sys.argv[2:]:
    X = np.load(f'{DATA}/pull/{tag}/x_{int(round(float(t) * 30)) * 2:04d}.npy'); H = X[0]; c = flight(float(t)); print(f'{t}: camera {np.round(c["pos"], 0)}')
    for x_ in (-300, -100, 0, 60, 120, 180, 220, 250, 300, 360, 430, 500, 560):
        i = int(np.abs(H[:, 0] - x_).argmin())
        if abs(H[i, 0] - x_) > 30: continue
        s = [f'({X[j, i, 0]:.0f} {X[j, i, 1]:.0f} +{X[j, i, 2] - gr(X[j, i, 0], X[j, i, 1]):.0f})' for j in (0, 4, 10, 20, 35, 50, 80)]; print(f'   i {i}: ' + ' '.join(s))
