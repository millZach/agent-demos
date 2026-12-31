"""Puff of ink and puff of sand as density grids: particles carried by a swirling field. ./W -m 2 -t 4 -p src/reef/ink_build.py 18.2 -> cache/reef/ink.npz puff.npz"""
import sys

import numpy as np

from lib import J, fbm, fbm1, nb, save, ss

sys.path.insert(0, "/root/worlds/src")
from reef import place as pl
from reef.animal import Pose


@nb.njit(parallel=True, **J)
def swirl(P, dt, scale, seed, amp):
    e = .01/scale
    for i in nb.prange(len(P)):
        x, y, z = P[i]*scale
        h = .02
        def_ = 0
        ax = (fbm1(x, y+h, z, seed+2, 2, .5) - fbm1(x, y-h, z, seed+2, 2, .5) - fbm1(x, y, z+h, seed+1, 2, .5) + fbm1(x, y, z-h, seed+1, 2, .5))/(2*h)
        ay = (fbm1(x, y, z+h, seed, 2, .5) - fbm1(x, y, z-h, seed, 2, .5) - fbm1(x+h, y, z, seed+2, 2, .5) + fbm1(x-h, y, z, seed+2, 2, .5))/(2*h)
        az = (fbm1(x+h, y, z, seed+1, 2, .5) - fbm1(x-h, y, z, seed+1, 2, .5) - fbm1(x, y+h, z, seed, 2, .5) + fbm1(x, y-h, z, seed, 2, .5))/(2*h)
        P[i, 0] += amp*ax*dt; P[i, 1] += amp*ay*dt; P[i, 2] += amp*az*dt


def grid(P, w, n, blur=1.0):
    lo, hi = np.percentile(P, .2, axis=0), np.percentile(P, 99.8, axis=0)
    c, size = (lo + hi)/2, float((hi - lo).max()*1.18)
    q = (P - c)/size*n + n/2
    i = np.floor(q).astype(int); f = q - i
    g = np.zeros(n**3)
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1):
                j = i + [a, b, d]
                ok = ((j >= 0) & (j < n)).all(1)
                k = np.abs(1 - a - f[:, 0])*np.abs(1 - b - f[:, 1])*np.abs(1 - d - f[:, 2])*w
                g += np.bincount(j[ok] @ [n*n, n, 1], k[ok], n**3)
    from scipy.ndimage import gaussian_filter
    g = gaussian_filter(g.reshape(n, n, n), blur)
    return g/np.percentile(g[g > g.max()*.02], 95), c, size


if __name__ == "__main__":
    t = float(sys.argv[1]) if len(sys.argv) > 1 else 18.2
    rng = np.random.default_rng(3)
    p = Pose(t)
    # the ink: a small rolling cloud, round billows with a soft edge, hanging over the bright sand; a thin tail points back to the funnel
    o = p.world(np.array([[.095, -.015, -.124]]))[0]
    c = np.array([.655, -.70, -.292])
    n, size = 176, .42
    g1 = (np.arange(n) + .5)/n*size - size/2
    G = np.stack(np.meshgrid(g1, g1, g1, indexing="ij"), -1)
    Q = G + .016*np.stack([fbm(G, 7, 21 + i, 3) for i in range(3)], -1)                        # the whole cloud is stirred a little
    d = np.full((n, n, n), 9.0)
    for i in range(15):                                                                        # billows, larger in front, smaller behind
        u = rng.uniform(-1, 1)
        q = np.array([.075*u + .012, rng.normal(0, .026), rng.normal(0, .024) - .012*u])
        r = (.034 + .016*u)*rng.uniform(.85, 1.2)
        e = np.linalg.norm(Q - q, axis=-1) - r
        h = np.maximum(.018 - np.abs(d - e), 0)/.018
        d = np.minimum(d, e) - h*h*.018*.25
    t0 = (o - c)/np.linalg.norm(o - c)
    s1 = np.clip(Q @ t0, .03, .20)
    tail = np.linalg.norm(Q - s1[..., None]*t0, axis=-1) - .024*(1 - (s1 - .03)/.18)**1.3
    d = np.minimum(d, tail + .004)
    d += .011*fbm(Q, 26, 31, 3) - .008*np.abs(fbm(Q, 48, 33, 3)) + .0035*fbm(Q, 110, 35, 2)   # cauliflower
    g = ss(.007, -.024, d)*(.80 + .5*fbm(Q, 30, 37, 3)).clip(.3, 1.3)*np.where(tail < d + .02, .75, 1)
    from scipy.ndimage import gaussian_filter
    save("ink", g=gaussian_filter(g, .7).astype(np.float32), loc=c, size=np.array(size))
    # sand blown out under the edge of the shell
    n = 500000
    x = rng.uniform(-1, 1, n)
    u = np.sin(x*np.pi/2)*.32
    m = .212 + .236*np.sqrt(np.clip(1 - (u/.324)**2, 0, 1))
    age = max(t - 17.25, .02)
    dist = rng.gamma(2.2, .030, n)*(1 - np.exp(-3*age))*1.6
    nx, ny = u/.322**2, (m - .212)/.236**2
    l = np.hypot(nx, ny)
    P = pl.shell(u + nx/l*dist, m + ny/l*dist, 0)
    P[:, 2] = pl.DESK + .006 + np.abs(rng.normal(0, 1, n))*(.012 + .30*dist)
    for k, (sc, am) in enumerate(((9, .012), (22, .006), (50, .002))):
        for _ in range(4):
            swirl(P, 1.0, sc, 300 + 9*k, am/4*1.5)
    P[:, 2] = np.maximum(P[:, 2], pl.DESK - .01)
    g, c, size = grid(P, np.ones(n), 160, 1.0)
    save("puff", g=g.astype(np.float32), loc=c, size=np.array(size))
