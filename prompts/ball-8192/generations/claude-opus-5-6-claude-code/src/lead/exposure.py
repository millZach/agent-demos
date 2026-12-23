"""exposure.py <run> : cache/<run>/meter_*.npy (frame, log average, mean) -> exposure.npy, one EV value per film frame, like a person turning the aperture slowly. Prints a table."""
import sys, glob, numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
run = sys.argv[1]; C = f'/root/work/ball/cache/{run}/'; M = np.concatenate([np.load(f) for f in sorted(glob.glob(C + 'meter_*.npy'))]); M = M[np.argsort(M[:, 0])]; f, y = M[:, 0], M[:, 1]
if y.min() >= 0 and y.max() > 0: L = np.log2(np.maximum(y, 1e-5)) if y.max() < 50 and y.min() > 0 else y
else: L = y / np.log(2)
GOAL = float(sys.argv[2]) if len(sys.argv) > 2 else .16; K = float(sys.argv[3]) if len(sys.argv) > 3 else .7
e = K * (np.log2(GOAL) - L); e = median_filter(e, 5, mode='nearest'); F = np.arange(3720); E = np.interp(F, f, e); t = F / 60
E = gaussian_filter1d(E, 24, mode='nearest'); E = np.clip(E, -1.2, 2.6)
np.save(C + 'exposure.npy', E.astype(np.float32)); print('metered', len(M), 'pictures; log2 brightness and exposure each 2 s:'); print(' '.join(f'{int(s)}s:{np.interp(s * 60, f, L):.1f}/{E[int(s * 60)]:+.2f}' for s in range(0, 62, 2))); print('fastest change EV per s: %.2f at %.1f s' % (np.abs(np.gradient(E) * 60).max(), np.abs(np.gradient(E)).argmax() / 60))
# from the burst on nothing was measured: neutral, eased in
w = np.clip((t - 39.2) / 1.6, 0, 1); w = w * w * (3 - 2 * w)
if f.max() < 2500: E = E * (1 - w); np.save(C + 'exposure.npy', E.astype(np.float32)); print('burst part set to 0')
# by eye, from finished pictures: (second, EV)
P = [(0, -.38), (4.0, -.38), (5.6, -.12), (7.5, 0), (52.5, 0), (54.5, -.15), (56.5, -.35), (62, -.40)]; E = E + np.interp(t, *zip(*P)); E = gaussian_filter1d(E, 20, mode='nearest'); np.save(C + 'exposure.npy', E.astype(np.float32)); print('final:', ' '.join(f'{s}s:{E[s * 60]:+.2f}' for s in range(0, 62, 4)))
