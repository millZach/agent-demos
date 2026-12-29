"""Do the two boards and the spring of the broken pin miss the sock and the rope? blender -b -t 1 -P sock_halves.py -- <a.npz> [search]
Nearest distance in mm between the wood and the wool, picture by picture; `search` tries other throws for each part."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import itertools, math
import numpy as np, line_move as line
from flight import rot, u_
d = np.load(sys.argv[sys.argv.index("--") + 1]); T = d['T']; i0 = int(round((15. - T[0]) * 60)); n = 60
P = d['P'][i0:i0 + n].astype(float); M = d['pin'][i0 - 1]; tt = T[i0:i0 + n] - 15.
def board(s):
    z = np.linspace(0, .085, 9); x = np.interp(z, [0, .03, .052, .085], [.0035, .0045, .0058, .0125]) * s; a = math.radians(1.45 * 7.5) * s
    q = np.concatenate([np.stack([x * math.cos(a) - (z - .034) * math.sin(a), np.full(9, y), x * math.sin(a) + (z - .034) * math.cos(a) + .034], 1) for y in (-.005, 0, .005)]); return q
B = {'old_L': board(-1), 'old_R': board(1), 'old_spring': np.array([[0, y, .034] for y in (-.004, 0, .004)])}
C = {'old_L': (-.006, 0, .045), 'old_R': (.006, 0, .045), 'old_spring': (0, 0, .034)}
def fly(c, v, w, g=(-.35, -.45, -4.6)):
    c = np.array(c); c0 = M[:3, :3] @ c + M[:3, 3]; o = []
    for t in tt: e = (1 - math.exp(-t * .35)) / .35; o.append((c0 + np.array(v) * e + np.array(g) * t * t, rot(u_(w), np.linalg.norm(w) * t) @ M[:3, :3]))
    return c, o
def gaps(name, v, w, every=1):
    c, o = fly(C[name], v, w); r = []
    for k in range(0, n, every):
        p, R = o[k]; q = (B[name] - c) @ R.T + p
        a = np.sqrt(((q[:, None] - P[k][None]) ** 2).sum(2)).min()
        y, z = line.strand(q[:, 0], -.6, 15 + tt[k]); r.append((a, np.hypot(q[:, 1] - y, q[:, 2] - z).min()))
    return np.array(r) * 1000
import sock_bake_halves as H
for name, v, w, c in H.HALVES:
    g = gaps(name, v, w); print(name, v, 'to the wool, mm, every 1/60 s:', g[:12, 0].round().astype(int).tolist(), 'later at least', g[12:, 0].min().round(), '| to the rope', g[:12, 1].round().astype(int).tolist())
    if 'search' in sys.argv:
        o = []
        for a in itertools.product((-.3, .3, .8, 1.3), {'old_L': (-1.8, -1.2, -.6, -.2), 'old_R': (.3, .7, 1.2)}.get(name, (-.7, 0, .7)), (.1, .6, 1.1, 1.7)):                 # each board leaves on its own side of the wool
            g = gaps(name, a, w, 1)[1:40]; o.append((g[1:, 0].min() + .5 * min(g[:, 0].min(), 8) + min(g[2:, 1].min(), 15) * .5, a, g[0, 0].round(1), g[1:, 0].min().round(1), g[2:, 1].min().round(1)))
        for r in sorted(o, reverse=True)[:6]: print('   ', *r[1:])
