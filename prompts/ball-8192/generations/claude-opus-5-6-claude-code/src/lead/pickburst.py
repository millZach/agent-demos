"""pickburst.py <burst run> ... : one line per run, straight from the solver's files (no conversion): does the red ball tap, does the spike piece stay up, how far the arm turned and bent, how close solid pieces and balls come to the film camera (camera route from route.txt), how the stool ends"""
import sys, json, math, os, numpy as np
from multiprocessing import Pool
C = '/root/work/ball/cache/'; P = json.load(open('/root/work/ball/breaking/shapes.json'))['pieces']; nb = len(P); N = [p['name'] for p in P]; S = nb * 21; RT = np.loadtxt('/root/work/ball/lead/route.txt')
def q2m(q): w, x, y, z = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def one(r):
    R = C + r + '/'; a = np.fromfile(R + 'pieces2.bin', np.float32); a = a[:len(a) // S * S].reshape(-1, 3, nb, 7)[:, 1]; g = np.fromfile(R + 'rigid2.bin', np.float32); g = g[:len(g) // 156 * 156].reshape(-1, 3, 52)[:, 1]; log = open(R + 'burst.txt').read(); tap = [l for l in log.splitlines() if l.startswith('TAP')]
    n = len(a); arm = np.degrees(g[:, 0]); i = N.index('R3'); up = q2m(a[min(n, 1380) - 1, i, 3:])[2, 2]; stool = q2m(g[-1, 39:43])[2, 2]; near = {}; bn = (9, 0)
    for f in range(2384, min(3720, 2340 + n)):
        t = (f + .25) / 60; p = np.array([np.interp(t, RT[:, 0], RT[:, k]) for k in (1, 2, 3)]); x = a[f - 2340, :, :3]; d = p - x; k = np.flatnonzero((d ** 2).sum(1) < .06)
        for b in k:
            l = q2m(a[f - 2340, b, 3:]).T @ d[b]; com = np.array(P[b]['com'])
            for pr in P[b]['prisms']:
                pl = np.array(pr['poly']) - com[:2]; nx = np.roll(pl, -1, 0) - pl; nn = np.stack([nx[:, 1], -nx[:, 0]], 1) / np.linalg.norm(nx, axis=1)[:, None]; e = ((l[:2] - pl) * nn).sum(1).max(); dz = max(pr['z0'] - com[2] - l[2], l[2] - pr['z1'] + com[2]); m = math.hypot(max(e, 0), max(dz, 0))
                if m < near.get(N[b], (9, 0))[0]: near[N[b]] = (m, f / 60)
        if f % 3 == 0: b = np.fromfile(R + f'balls/{f:05d}.bin', np.float32, offset=4).reshape(3, -1, 14)[1]; dd = np.sqrt(((b[b[:, 13] > .5, :3] - p) ** 2).sum(1).min()) - .006; bn = min(bn, (float(dd), f / 60))
    c = sorted((m, t, k) for k, (m, t) in near.items())[:4]
    return f'{r} frames {n} | {tap[0][:44] if tap else "NO TAP"} | spike up {up:.2f} | stool up {stool:.2f} | arm {arm[0]:.1f} -> {arm[-1]:.1f} (least step {np.diff(arm).min():.3f}) bend {g[-1, 35]:.2f} | nearest pieces mm ' + ', '.join(f'{k} {m*1000:.1f} at {t:.2f}' for m, t, k in c) + f' | nearest ball {bn[0]*1000:.1f} at {bn[1]:.2f}'
if __name__ == '__main__':
    with Pool(16) as p:
        for l in p.imap(one, sys.argv[1:]): print(l, flush=True)
