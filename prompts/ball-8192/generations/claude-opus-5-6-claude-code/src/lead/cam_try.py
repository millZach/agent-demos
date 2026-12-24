"""cam_try.py <burst run> ... : how smooth the last camera part (52 to 62 s) would be with each burst, because the camera follows the red ball there. No conversion needed."""
import sys, os, numpy as np
sys.path.insert(0, '/root/work/ball'); sys.path.insert(0, '/root/work/ball/lead'); import geo, campath as c
from scipy.ndimage import gaussian_filter1d
from multiprocessing import Pool
C = '/root/work/ball/cache/'
def one(r):
    D = C + f'try_{r}/'; os.makedirs(D, exist_ok=True); fn = D + 'red.npy'
    if not os.path.exists(fn):
        o = np.zeros((3720, 3), np.float32); d0 = np.load(C + 't5/red.npy'); o[:2340] = d0[:2340]
        for f in range(2340, 3720): o[f] = np.fromfile(C + f'{r}/balls/{f:05d}.bin', np.float32, offset=4, count=8193 * 28).reshape(2, -1, 14)[1, 0, :3] + [0, 0, geo.Z0]
        np.save(fn, o)
    g = np.fromfile(C + f'{r}/rigid2.bin', np.float32); g = g[:len(g) // 156 * 156].reshape(-1, 3, 52)[:, 1, 0]; a = np.load(C + 't5/rigid.npz')['arm'][:, 1].astype(float).copy(); a[2340:2340 + len(g)] = g[:1380]; arm = np.concatenate([np.linspace(a[0] - (a[1] - a[0]) * 60, a[0] - (a[1] - a[0]), 60), a, np.full(60, a[-1])])
    P, d, U, lens, fst, foc = c.path(arm, f'try_{r}'); Q = c.look_at(d, U); v = np.gradient(P, 1 / 60, axis=0); ac = np.linalg.norm(np.gradient(v, 1 / 60, axis=0), axis=1); sp = np.linalg.norm(v, axis=1); tr = np.r_[0, np.degrees(2 * np.arccos(np.clip(np.abs((Q[1:] * Q[:-1]).sum(1)), 0, 1))) * 60]; ta = np.abs(np.gradient(gaussian_filter1d(tr, 2), 1 / 60)); s = slice(60 + 52 * 60, 60 + 3719); t = np.arange(52 * 60, 3719) / 60
    k = lambda x: f'{x[s].max():.1f} at {t[x[s].argmax()]:.2f}'; red = np.load(fn); dz = [(round(f / 60, 1), [round(float(x), 2) for x in red[f]]) for f in (3180, 3300, 3360, 3420, 3480, 3660)]
    return f'{r}: push m/s2 {k(ac)} | speed {k(sp)} | turning {k(tr)} | jerky {k(ta)} | red ball ' + ' '.join(f'{a}s{b}' for a, b in dz)
if __name__ == '__main__':
    with Pool(12) as p:
        for l in p.imap(one, sys.argv[1:]): print(l, flush=True)
