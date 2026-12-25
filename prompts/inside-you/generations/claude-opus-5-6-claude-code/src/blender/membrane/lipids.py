"""Lipid molecules as smooth bodies, a head and two tails apart. 1 unit = 100 nm; z = 0 is the phosphate, the tails point down.
Writes tmp/mol/<name>_web.npz and _fine.npz"""
import sys, os, numpy as np
sys.path.insert(0, '/root/work/insideyou/spine'); sys.argv0 = sys.argv; sys.argv = ['x', 'web', 'none']
from cellmesh import *
O = '/root/work/insideyou/membrane/tmp/mol'; os.makedirs(O, exist_ok=True)
def beads(B, k):                                                             # B rows: x y z r in nm
    B = np.array(B, float)
    def f(P):
        d = np.linalg.norm(P[:, None] - B[None, :, :3], axis=2) - B[None, :, 3]; m = d.min(1); return m - k * np.log(np.exp(-(d - m[:, None]) / k).sum(1))
    return f, B[:, :3].min(0) - .55, B[:, :3].max(0) + .55
def write(name, B, web, fine, k=.055):
    if ONLY and not name.startswith(tuple(ONLY)): return
    f, lo, hi = beads(B, k)
    for q, (h, n) in dict(web=(.17, web), fine=(.045, fine)).items():
        v, t = surface(f, lo, hi, h, n); np.savez(f'{O}/{name}_{q}.npz', v=(v * .01).astype(np.float32), t=t.astype(np.int32), n=unit(grad(f, v)).astype(np.float32)); r = report(name + '_' + q, v, t); print(r['name'], r['triangles'], r['manifold'], 'volume nm3', r['volume'], flush=True)
r = np.random.default_rng(21); ONLY = sys.argv0[1:]
def chain(x, y, length, bend, kink=None, n=9):
    """One fatty tail: a wobbling thread of beads; kink = where a double bond bends it."""
    P = [np.array([x, y, -.42])]; d = np.array([0, 0, -1.])
    for i in range(n - 1):
        d = d + np.r_[r.normal(0, bend, 2), 0]
        if kink == i: d = d + np.r_[unit(r.normal(0, 1, (1, 2)))[0] * .75, 0]
        d[:2] -= .22 * (P[-1][:2] - (x, y)) / .3; d /= np.linalg.norm(d); P.append(P[-1] + d * length / (n - 1))
    return [(*p, .185 if i < n - 1 else .20) for i, p in enumerate(P)]
W, F = 150, 1000
for i, (a, b, bend, k1, k2) in enumerate([(1.62, 1.55, .10, None, 4), (1.60, 1.70, .13, None, 3), (1.45, 1.62, .20, 5, 3), (1.70, 1.50, .16, None, 5), (1.38, 1.55, .26, 3, 4)]):
    A = chain(-.20, .02, a, bend, k1); B = chain(.21, -.03, b, bend, k2); write(f'tail_{i + 1}', [(-.10, 0, -.34, .17), (.12, 0, -.34, .17)] + A + B, W, F, .04)
g = [(0, 0, 0, .235), (.05, .04, -.22, .20)]                                  # phosphate and glycerol
write('head_pc', g + [(.16, .10, .22, .17), (.30, .16, .38, .255)], 44, 500); write('head_pe', g + [(-.14, .12, .20, .165), (-.22, .22, .33, .185)], 40, 460)
write('head_ps', g + [(.12, -.14, .22, .18), (.24, -.22, .36, .19), (.05, -.30, .32, .165)], 44, 500); write('head_sm', g + [(-.15, -.12, .22, .17), (-.28, -.20, .37, .255), (.18, .10, -.12, .16)], 44, 520)
S = lambda x, y, z: [(x, y, z, .27), (x + .16, y + .05, z + .10, .17), (x - .14, y + .08, z - .08, .16)]
write('head_pip', g + S(.10, .05, .38) + [(.34, .18, .55, .17), (-.14, .02, .62, .17)], 70, 800)
write('head_gm1', [(0, 0, 0, .19), (.05, .04, -.22, .20)] + S(.03, 0, .32) + S(.12, .10, .78) + S(-.05, .22, 1.22) + S(.18, .12, 1.66) + S(.52, .32, .95) + [(.80, .42, 1.12, .20)], 130, 1600)
write('cholesterol', [(0, 0, -.05, .15), (.02, 0, -.24, .20), (.03, .04, -.44, .21), (-.02, .02, -.66, .21), (.03, -.02, -.87, .205), (.10, 0, -1.05, .19), (.02, .14, -.56, .14), (.02, .15, -.90, .13), (.14, .04, -1.24, .16), (.08, 0, -1.42, .155), (.16, .06, -1.58, .155), (.08, .10, -1.74, .19)], 90, 800)
def tree(kind):
    """A sugar chain: a stem of two, a fork, two or three arms of sugars, about 3 nm long."""
    q = np.random.default_rng(kind + 40); B = []; p = np.array([0, 0, .1])
    def sugar(p):                                                            # a ring of six with its side groups, turned at random
        u = unit(q.normal(0, 1, (1, 3)))[0]; e = unit(np.cross(u, [.3, .5, .8])[None])[0]; g = np.cross(u, e); R_ = [p + (e * np.cos(w) + g * np.sin(w)) * .145 + u * .03 * (-1) ** i for i, w in enumerate(np.arange(6) * 1.047)]
        return [(*x, .125) for x in R_] + [(*(p + (x - p) * 1.0 + unit((x - p + u * q.uniform(-.1, .1))[None])[0] * .15), .10) for x in R_[::2]] + ([(*(p + (R_[1] - p) * 2.3 + u * .08), .125)] if q.random() < .6 else [])
    for i in range(3): B += sugar(p); p = p + np.array([*q.normal(0, .10, 2), .46])
    for a in range(2 + kind % 2):
        w = 6.28 * a / (2 + kind % 2) + q.uniform(0, 1); d = np.array([np.cos(w) * .8, np.sin(w) * .8, .62]); s = p.copy()
        for i in range(3 + (q.random() < .5)): s = s + unit((d + q.normal(0, .30, 3))[None])[0] * .47; d = d + (0, 0, .12); B += sugar(s)
    return B
for k in range(3): write(f'glycan_{k + 1}', tree(k), 620, 9000, .035)
