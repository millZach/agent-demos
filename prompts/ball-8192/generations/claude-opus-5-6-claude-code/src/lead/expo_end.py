"""expo_end.py <data set> [lift] : exposure of the end part (from 55 s) from cache/<set>/meter_03240.npy, slow and soft, blended into the curve that is there; keeps the curve before in exposure_before_end.npy"""
import sys, os, shutil, numpy as np
from scipy.ndimage import gaussian_filter1d
C = f'/root/work/ball/cache/{sys.argv[1]}/'; lift = float(sys.argv[2]) if len(sys.argv) > 2 else 0; B = C + 'exposure_before_end.npy'
if not os.path.exists(B): shutil.copyfile(C + 'exposure.npy', B)
old = np.load(B).astype(float); m = np.load(C + 'meter_03240.npy'); F = np.arange(3720); L = np.log2(m[:, 1]); e = .7 * (np.log2(.16) - L) + lift
E = gaussian_filter1d(np.interp(F, m[:, 0], e), 55, mode='nearest'); x = np.clip((F / 60 - 54.6) / 3.2, 0, 1); w = x * x * (3 - 2 * x); N = old * (1 - w) + E * w; N = np.where(F > 3240, gaussian_filter1d(N, 10, mode='nearest'), old); np.save(C + 'exposure.npy', N.astype(np.float32))
print('second: old / new'); print(' '.join(f'{s}:{old[int(s*60)]:+.2f}/{N[int(s*60)]:+.2f}' for s in np.arange(53, 62, .5))); g = np.gradient(N)[3200:] * 60; print('fastest change EV per s %.2f at %.1f s' % (np.abs(g).max(), (3200 + np.abs(g).argmax()) / 60), '| step at 3240: %.4f' % (N[3241] - N[3240])); print('brightness after:', ' '.join(f'{int(f)}:{v * 2 ** N[int(f)]:.3f}' for f, v in zip(m[:, 0], m[:, 1])))
