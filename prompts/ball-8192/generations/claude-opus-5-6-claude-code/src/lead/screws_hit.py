"""screws_hit.py <run>: which balls touch the 18 screws that stay in the base ring, picture by picture (the simulation does not know them)"""
import sys, os, numpy as np
from multiprocessing import Pool
R = '/root/work/ball/'; sys.path.insert(0, R); import geo
run = sys.argv[1]; C = R + f'cache/{run}/balls/'; GO = (22.5, 67.5, 112.5, 172.5, 232.5, 292.5); DEG = [d for d in np.arange(7.5, 360, 15) if d not in GO]; T = geo.THETA_GATE - np.radians(DEG); PX = np.stack([geo.BOLT_CIRCLE * np.cos(T), geo.BOLT_CIRCLE * np.sin(T)], 1); ZT = geo.Z0 + .0073; ZB = geo.Z0 - .012
def one(f):
    a = np.load(f'{C}{f:05d}.npy'); a = a[..., :3] if a.ndim == 2 else a.reshape(len(a), -1)[:, :3]; o = []
    s = (a[:, 2] > ZB - .006) & (a[:, 2] < ZT + .006) & (np.abs(np.hypot(a[:, 0], a[:, 1]) - geo.BOLT_CIRCLE) < .012)
    for i in np.flatnonzero(s):
        d = np.hypot(*(PX - a[i, :2]).T); k = int(d.argmin()); z = np.clip(a[i, 2], ZB, ZT); gap = np.hypot(max(d[k] - .0024, 0), a[i, 2] - z) - geo.BALL_R
        if gap < -.0003: o.append((f, k, int(i), gap))
    return o
if __name__ == '__main__':
    a = np.load(C + '03000.npy'); print('file shape', a.shape, a.dtype, a.reshape(len(a), -1)[1, :8]); F = list(range(2407, 3720, 3))
    with Pool(24) as p: H = [h for r in p.map(one, F, 8) for h in r]
    H = np.array(H) if H else np.zeros((0, 4)); print('pictures looked at', len(F), 'touches', len(H)); 
    for k in range(18):
        h = H[H[:, 1] == k] if len(H) else H
        if len(h): b, n = np.unique(h[:, 2], return_counts=True); print('screw %5.1f deg: %3d touches, frames %d..%d, deepest %.1f mm, longest ball %d (%d pictures)' % (DEG[k], len(h), h[:, 0].min(), h[:, 0].max(), -h[:, 3].min() * 1e3, b[n.argmax()], n.max() * 3))
