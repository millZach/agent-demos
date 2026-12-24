"""python render.py A [part ...]   plays the parts of a piece, one file each: in/stems/A_cellos.npy (48 kHz, stereo, the whole circle of 57.6 s)"""
import sys, time, numpy as np
from player import *
from scores import ALL
S = H / 'in/stems'
def wink(small, big):
    """the planet wobbles, and the strings with it: a short sag at 19.35 s, then one shaking slide from 19.8 s"""
    def f(t):
        t = np.asarray(t, float); u = np.clip(t - 19.8, 0, None); return -small * np.exp(-((t - 19.40) / .11) ** 2) - big * np.sin(2 * np.pi * 2.9 * u) * np.exp(-u / .42) * (t > 19.8)
    return f
def play(k, only=()):
    P, info = ALL[k]()
    for n, p in P.items():
        if only and n not in only: continue
        t = time.time(); bus = np.zeros((N, 2), 'f4'); b = wink(*info['wink']) if p.k.get('bend') else None
        if p.inst in ('gl', 'hp'): pluck(bus, p.inst, p, p.dyn, seed=len(n), bend=b, scale=info['scale'], bright=p.k.get('bright', 1.), spread=p.k.get('spread', .35))
        else: strings(bus, p.inst, p, p.dyn, seed=len(n), bend=b, desks=p.k.get('desks'))
        np.save(S / f"{k}_{n.replace(' ', '_')}.npy", bus); r = np.sqrt((bus.astype(float) ** 2).mean(1).reshape(96, -1).mean(1)); on = r > r.max() * .02
        print(f"{k} {n:18s} {len(p):3d} notes {time.time() - t:5.1f} s   loudest beat {20 * np.log10(r.max() + 1e-9):6.1f} dB at {r.argmax()}   peak {20 * np.log10(np.abs(bus).max() + 1e-9):6.1f}   sounds in {on.sum()} beats   bad {int((~np.isfinite(bus)).sum())}", flush=True)
if __name__ == '__main__': play(sys.argv[1], [a.replace('_', ' ') for a in sys.argv[2:]])
