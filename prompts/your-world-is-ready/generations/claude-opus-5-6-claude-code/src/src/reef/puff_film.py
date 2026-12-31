"""The sand that the clap blows out from under the lid, for every picture of the film. The same half million grains as in ink_build.py: each has its way, only the time runs.
1. ./W -m 2 -t 4 -p src/reef/puff_film.py            -> cache/reef/puff_parts.npz (needs numba)
2. ./W -m 3 -t 4 src/reef/puff_film.py               -> cache/reef/film/puff_#####.vdb (needs Blender's openvdb), number = second * 60"""
import os
import sys
import time

import numpy as np

CACHE = os.environ.get("REEF_CACHE", "/root/worlds/cache/reef")
T0, T1 = 17.25, 18.95


def parts():
    sys.path.insert(0, "/root/worlds/src")
    from ink_build import swirl
    from reef import place as pl
    rng = np.random.default_rng(3)
    n = 500000
    x = rng.uniform(-1, 1, n)
    u = np.sin(x*np.pi/2)*.32
    m = .212 + .236*np.sqrt(np.clip(1 - (u/.324)**2, 0, 1))
    reach = rng.gamma(2.2, .030, n)*1.6
    nx, ny = u/.322**2, (m - .212)/.236**2
    l = np.hypot(nx, ny)
    up = np.abs(rng.normal(0, 1, n))
    d = reach*(1 - np.exp(-3*.95))                                    # where it is at 18.2
    P = pl.shell(u + nx/l*d, m + ny/l*d, 0)
    P[:, 2] = pl.DESK + .006 + up*(.012 + .30*d)
    Q = P.copy()
    for k, (sc, am) in enumerate(((9, .012), (22, .006), (50, .002))):
        for _ in range(4):
            swirl(Q, 1.0, sc, 300 + 9*k, am/4*1.5)
    np.savez(f"{CACHE}/puff_parts.npz", rim=pl.shell(u, m, 0).astype(np.float32), out=(pl.U*(nx/l)[:, None] + pl.NH*(ny/l)[:, None]).astype(np.float32),
             reach=reach.astype(np.float32), up=up.astype(np.float32), swirl=(Q - P).astype(np.float32), late=rng.uniform(0, .05, n).astype(np.float32))
    print("PARTS", n, flush=True)


def at(d, t, desk):
    """the grains at second t: blown out fast, held by the water after a hand's breadth, whirled, slowly sinking"""
    a = np.maximum(t - T0 - d["late"], 0)
    g = 1 - np.exp(-3*a)
    r = d["reach"]*g
    P = d["rim"] + d["out"]*r[:, None]
    P[:, 2] = desk + .006 + d["up"]*(.012*np.minimum(a/.08, 1) + .30*r)
    P += d["swirl"]*((1 - np.exp(-2.2*a))/(1 - np.exp(-2.2*.93)))[:, None]
    P[:, 2] = np.maximum(P[:, 2] - .010*np.maximum(a - .5, 0), desk - .01)
    return P


def grid(P, c, size, n):
    q = (P - c)/size*n + n/2
    i = np.floor(q).astype(int); f = q - i
    g = np.zeros(n**3)
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1):
                j = i + [a, b, e]
                ok = ((j >= 0) & (j < n)).all(1)
                w = np.abs(1 - a - f[:, 0])*np.abs(1 - b - f[:, 1])*np.abs(1 - e - f[:, 2])
                g += np.bincount(j[ok] @ [n*n, n, 1], w[ok], n**3)
    g = g.reshape(n, n, n)
    for ax in range(3):
        g = sum(w*np.roll(g, s, ax) for s, w in ((-3, .0044), (-2, .054), (-1, .242), (0, .3992), (1, .242), (2, .054), (3, .0044)))
    return g


def vdbs():
    import openvdb as vdb
    from reef import place as pl
    d = {k: v for k, v in np.load(f"{CACHE}/puff_parts.npz").items()}
    os.makedirs(f"{CACHE}/film", exist_ok=True)
    n = 160
    E = at(d, T1, pl.DESK)
    lo, hi = np.percentile(E, .2, axis=0), np.percentile(E, 99.8, axis=0)
    c, size = (lo + hi)/2, float((hi - lo).max()*1.12)
    ref = grid(at(d, 18.2, pl.DESK), c, size, n)
    unit = np.percentile(ref[ref > ref.max()*.02], 95)
    t0 = time.time()
    for f in range(round(T0*60) + 1, round(T1*60) + 1):
        G = np.minimum(grid(at(d, f/60, pl.DESK), c, size, n)/unit, 6).astype(np.float32)
        g = vdb.FloatGrid()
        g.copyFromArray(G, tolerance=2e-3)
        g.name = "density"
        s = size/n
        g.transform = vdb.createLinearTransform([[s, 0, 0, 0], [0, s, 0, 0], [0, 0, s, 0], [c[0] - size/2, c[1] - size/2, c[2] - size/2, 1]])
        g.saveFloatAsHalf = True
        vdb.write(f"{CACHE}/film/puff_{f:05d}.vdb", grids=[g])
    np.savez(f"{CACHE}/film/puff.npz", loc=c, size=np.array(size), first=round(T0*60) + 1, last=round(T1*60))
    print(f"PUFFS to {f} in {time.time() - t0:.0f} s, box {size:.2f} m", flush=True)


if __name__ == "__main__":
    try:
        import bpy
        vdbs()
    except ImportError:
        parts()
