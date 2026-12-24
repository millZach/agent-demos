"""The counter turns with the crack: from round 5 on the wheels follow the share of balls that have really split, and stand on the new number when the last one has. usage: wheels_run.py <data set>
Reads n (living balls per picture) from rigid.npz; keeps rigid_oldwheels.npz. Rounds 1 to 4 stay as they are (that part of the finished film is used again)."""
import sys, os, shutil, numpy as np
D = '/root/work/ball/cache/%s/' % sys.argv[1]; src = D + 'rigid.npz'; keep = D + 'rigid_oldwheels.npz'; shutil.copy2(src, keep)
R = dict(np.load(keep, allow_pickle=True)); w = R['wheels'].astype(float); n = R['n'].astype(float); F = len(n); st = 2 * np.pi / 10; t = (np.arange(F)[:, None] + np.array([0, .25, .5])) / 60; tm = np.arange(F) / 60 + .25 / 60
f = 0; now = None
for k in range(5, 14):
    a, b = 2 ** (k - 1), 2 ** k; hit = np.flatnonzero(n > a); end = np.flatnonzero(n >= b)
    if not len(hit): break
    h = hit[0]; e = end[0] if len(end) else F - 1; now = w[h - 2, 1].copy() if now is None else now
    d0 = np.rint(now / st).astype(int) % 10; goal = np.array([int(c) for c in f'{b:04d}']); turn = ((goal - d0) % 10) * st; fr = np.clip((n - a) / a * (1 if k < 13 else 1.03), 0, 1); lo, hi = max(h - 6, 0), min(e + 14, F)
    g = np.exp(-.5 * (np.arange(-6, 7) / (2.0 if k < 13 else 1.0)) ** 2); g /= g.sum(); x = np.pad(fr[lo:hi], 6, mode='edge'); s = np.convolve(x, g, 'valid'); s = np.maximum.accumulate(s); s[:max(0, h - lo - 1)] = 0; q = np.interp(t[lo:, :], tm[lo:hi], s); q[hi - lo - 1:] = s[-1]; q = (q - q[0, 0]) / max(1e-9, 1 - q[0, 0]) if len(end) else q
    w[lo:] = now + turn * q[..., None]; now = now + turn
    sp = np.abs(np.diff(w[lo:hi, 1], axis=0)).max() / st; p95 = np.flatnonzero(n >= a + .95 * a)
    print(f'round {k}: {a} -> {b}, first split {h / 60:.3f} s, 95 % after {(p95[0] - h) / 60 if len(p95) else -1:.2f} s, all after {(e - h) / 60:.2f} s, fastest wheel {sp:.2f} digits a picture, digits at the end', (w[min(hi, F - 1), 1] / st % 10).round(2))
R['wheels'] = w.astype(np.float32); np.savez(D + 'rigid_new.npz', **R); os.replace(D + 'rigid_new.npz', src)
