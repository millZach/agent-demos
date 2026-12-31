"""Rock, coral shelves, sand. ./W -m 4 -t 4 -p src/reef/ground_build.py [desk] [left] [right] [back] [sand]  -> cache/reef/rock_*.npz sand*.npz
Rocks are sums of soft bodies with real erosion: lumps, ledges, bored holes, small cups. World metres."""
import sys

import numpy as np

from lib import CACHE, J, cell, cell1, fbm, fbm1, grid_faces, mesh_sdf, nb, noise1, normals, parts, save, smax, smin, smooth, ss, sst

sys.path.insert(0, "/root/worlds/src")
from reef import place as pl


@nb.njit(parallel=True, **J)
def rock(P, out, Q, seed, rough, flat):
    """Q rows: x y z rx ry rz yaw lean kind(0 lump, 1 plate). flat: x y z r of a level place"""
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        w = .055 * rough
        wx = x + w * fbm1(x*3.1, y*3.1, z*3.1, seed, 3, .5); wy = y + w * fbm1(x*3.1+7, y*3.1, z*3.1, seed+5, 3, .5); wz = z + .7 * w * fbm1(x*3.1, y*3.1+5, z*3.1, seed+9, 3, .5)
        d = 9.0
        pl_ = 9.0
        for k in range(len(Q)):
            q = Q[k]
            dx, dy, dz = wx - q[0], wy - q[1], wz - q[2]
            c, s = np.cos(q[6]), np.sin(q[6])
            a, b = dx*c + dy*s, -dx*s + dy*c
            c, s = np.cos(q[7]), np.sin(q[7])
            a, g = a*c + dz*s, -a*s + dz*c
            if q[8] < .5:
                # box-like lump
                qa, qb, qg = abs(a)/q[3], abs(b)/q[4], abs(g)/q[5]
                n = (qa**3 + qb**3 + qg**3)**(1/3)
                m = min(q[3], q[4], q[5])
                e = (n - 1) * (m if n < 1 else max(m, np.sqrt(a*a+b*b+g*g)/max(n, 1e-6)*.8))
                d = smin(d, e, .09)
            else:
                th = np.arctan2(b, a)
                R = 1 + .16*noise1(np.cos(th)*2.2+k, np.sin(th)*2.2, k*3.3, seed+20) + .06*noise1(np.cos(th)*6+k, np.sin(th)*6, k*1.3, seed+21) + .022*noise1(np.cos(th)*19+k, np.sin(th)*19, k*1.3, seed+22)
                rr = np.sqrt((a/q[3])**2 + (b/q[4])**2) / R
                rad = rr * min(q[3], q[4])
                lift = .16 * q[3] * rr**2.2 + .010 * np.sin(th*7 + 5*rr + k) * rr*rr
                t = q[5] * (1.25 - .75*min(rr, 1.0)) + .10*q[3]*max(.35-rr, 0.0)
                e = smax(rad - min(q[3], q[4]), abs(g - lift) - t, .012)
                pl_ = smin(pl_, e, .02)
        near = min(d, pl_)
        if near < .16:
            # erosion of the rock
            o = 1.0 if rough < 1.5 else .9/rough          # large far rocks: larger forms, not more of them
            big = fbm1(wx*6.5*o, wy*6.5*o, wz*8.5*o, seed+30, 4, .55) * .040 * rough
            f1, f2, r1 = cell1(wx*17*o, wy*17*o, wz*17*o, seed+31)
            hole = sst(.46, .16, f1) * (.022 if r1 > .62 else .004) * min(rough, 1.5)
            g1, g2, r2 = cell1(x*52, y*52, z*52, seed+33)
            cup = (sst(.42, .22, g1) * .0042 - sst(.55, .40, g1) * .0022) * (1 if r2 > .4 else .2)
            fine = fbm1(x*46, y*46, z*46, seed+35, 3, .6) * .0042
            r3 = abs(fbm1(x*21*o, y*21*o, z*21*o, seed+36, 3, .55)) * .009 * rough
            d = d + big*.9 + hole + r3 + fine + cup - .006
            pl_ = pl_ + fine * .55 + cup * .4 + .0022 * np.sin(np.sqrt(x*x+y*y)*160 + 6*noise1(x*4, y*4, 0.0, seed)) * .4
            d = smin(d, pl_, .035)
            # level place for the shell
            for k in range(len(flat)):
                fx, fy, fz, fr = flat[k]
                h = np.sqrt((x-fx)**2 + (y-fy)**2)
                m = 1 - sst(fr*.75, fr*1.2, h)
                if m > 0:
                    d = d*(1-m) + m*max(d, z - fz - fine*.7 - cup*.5) if z > fz - .06 else d
                    d = d*(1-m) + m*(z - fz - fine*.7 - cup*.5) if abs(z - fz) < .035 else d
        else:
            d = near
        out[i] = d


def extra(V, F, seed):
    N = normals(V, F)
    from scipy.sparse import coo_matrix
    c = cell(V, 7, seed + 50)
    n = np.stack([fbm(V, 4, seed + 41, 4), fbm(V, 14, seed + 42, 4), fbm(V, 40, seed + 43, 3), c[:, 1] - c[:, 0]], 1)
    S = smooth(V, F, 14, .6)                       # hollow or raised, against the smoothed form
    cav = np.einsum("ij,ij->i", V - S, N)
    return n, cav


def build(name, Q, lo, hi, h, seed, rough=1.0, flat=((0, 0, -99, .1),)):
    Q = np.array(Q, float)
    V, F = mesh_sdf(rock, lo, hi, h, 32, args=(Q, seed, rough, np.array(flat, float)), margin=.10 + .87 * 32 * h)
    V, F = parts(V, F, .01)
    n, cav = extra(V, F, seed)
    save("rock_" + name, V=V, F=F, n=n, cav=cav)


def sand_height(x, y):
    P = np.stack([x, y, 0 * x], -1)
    w = fbm(P, .8, 61, 3) * .30 + fbm(P, 3.2, 62, 2) * .035
    lam = .115
    ph = (y * .93 + x * .22 + w) / lam
    f = ph - np.floor(ph)
    crest = np.where(f < .62, ss(0, .62, f), ss(1, .62, f))           # steeper on the lee side
    amp = .017 * ss(-.55, .35, fbm(P, 1.1, 63, 3) + .15)
    h = crest * amp + fbm(P, 1.6, 64, 3) * .030 + fbm(P, .35, 65, 2) * .05 + fbm(P, 24, 66, 3) * .0022
    pit = cell(P, 2.6, 68)
    h -= .020 * np.exp(-(pit[..., 0] / .11)**2) * (pit[..., 2] > .55) - .008 * np.exp(-((pit[..., 0] - .20) / .07)**2) * (pit[..., 2] > .55)
    return pl.SAND + h


BASES = [(.10, -.02, .62), (-1.75, 1.10, .80), (1.75, 1.10, .80)]


def sand():
    x, y = np.linspace(-3.4, 3.4, 1230), np.linspace(-2.6, 5.2, 1400)
    X, Y = np.meshgrid(x, y, indexing="ij")
    def full(X, Y):
        Z = sand_height(X, Y)
        for bx, by, br in BASES:                    # washed out in front of the rocks, heaped behind
            r = np.hypot(X - bx, Y - by)
            a = np.arctan2(Y - by, X - bx)
            Z += (-.045 * np.exp(-((r - br) / .16)**2) + .030 * np.exp(-((r - br - .28) / .17)**2)) * (1 - .4 * np.sin(a))
        return Z
    Z = full(X, Y)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    F = grid_faces(1230, 1400)
    n = np.stack([fbm(V, 5, 71, 3), fbm(V, 30, 72, 3)], 1)
    save("sand", V=V, F=F, n=n)
    # far: rings that get coarser, a little lower under the near piece
    r = np.geomspace(2.0, 70, 420); a = np.linspace(0, 2 * np.pi, 900, endpoint=False)
    R, A = np.meshgrid(r, a, indexing="ij")
    X, Y = R * np.cos(A), 1.3 + R * np.sin(A)
    Z = sand_height(X, Y)
    fade = ss(18, 6, R)
    Z = pl.SAND + (Z - pl.SAND) * (.25 + .75 * fade) + ss(6, 60, R) * .6 * fbm(np.stack([X, Y, 0 * X], -1), .06, 5, 2)
    inside = (np.abs(X) < 3.36) & (Y < 5.16) & (Y > -2.6)
    Z = np.where(inside, np.minimum(Z, pl.SAND - .09), Z)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    save("sand_far", V=V, F=grid_faces(420, 900, wrap_v=True), n=np.stack([fbm(V, 5, 71, 3), fbm(V, 30, 72, 3)], 1))


def at(x, m, z):
    p = pl.shell(x, m)
    return p[0], p[1], z


if __name__ == "__main__":
    a = sys.argv[1:] or ["desk", "left", "right", "back", "sand"]
    T = np.radians(-38)
    if "desk" in a:
        Q = [(*at(.02, .10, -.565), .56, .36, .085, T, .0, 0), (*at(-.05, .02, -.76), .34, .25, .24, T, .05, 0), (*at(.10, -.04, -1.02), .50, .38, .16, T, -.04, 0),
             (*at(.44, -.06, -.56), .22, .20, .085, T + .5, .06, 0), (*at(-.42, -.06, -.60), .20, .24, .10, T - .3, -.05, 0), (*at(-.36, .10, -1.03), .22, .20, .12, .3, 0, 0),
             (*at(.05, -.26, -.60), .34, .14, .10, T, .0, 0)]
        c = pl.shell(0, .22)
        build("desk", Q, (-.72, -.95, -1.32), (.98, .78, -.38), .0030, 3, 1.0, [(c[0], c[1], pl.DESK - .028, .335), (*at(.40, .06, pl.DESK + .004)[:2], pl.DESK + .004, .16)])
    for name, sg, seed in (("left", -1, 11), ("right", 1, 23)):
        if name not in a:
            continue
        rng = np.random.default_rng(seed)
        # a slope of lumps that rises towards the edge of the picture, no towers
        Q = [(sg*2.55, 1.75, -.55, .85, .75, .72, sg*.2, 0, 0), (sg*1.75, 1.05, -.88, .48, .46, .36, -sg*.4, .05, 0), (sg*2.75, 2.0, .20, .55, .55, .60, .3, sg*.12, 0), (sg*1.30, .80, -1.05, .34, .28, .17, .5*sg, 0, 0)]
        for _ in range(9):
            u = rng.uniform(0, 1)
            x = 1.25 + 1.5*u + rng.normal(0, .10); y = .75 + 1.05*u + rng.normal(0, .22)
            Q.append((sg*x, y, -1.02 + (1.15*u**1.4)*rng.uniform(.75, 1.25), rng.uniform(.16, .36), rng.uniform(.15, .32), rng.uniform(.13, .30), rng.uniform(-1, 1), rng.uniform(-.25, .25), 0))
        # plate corals: every one its own size, height and lean, turned outwards from the slope
        P = [(1.42, .70, -.50, .40), (1.78, .98, -.12, .33), (2.12, 1.22, .22, .42), (1.18, .72, -.80, .22), (1.95, .92, -.42, .24), (2.45, 1.45, .62, .30), (1.55, 1.05, -.34, .20), (2.30, 1.10, -.10, .27)] if sg < 0 else \
            [(1.50, .74, -.60, .30), (1.66, .92, -.24, .46), (2.25, 1.35, .10, .30), (1.15, .66, -.86, .24), (2.05, 1.02, -.02, .22), (2.55, 1.50, .46, .44), (1.36, .98, -.44, .19), (2.45, 1.15, -.35, .30)]
        for x, y, z, r in P:
            Q.append((sg*x, y, z, r*rng.uniform(.9, 1.15), r*rng.uniform(.65, .95), rng.uniform(.011, .017), rng.uniform(-3, 3), rng.uniform(-.16, .16), 1))
        lo, hi = (-3.6, .10, -1.35), (-.80, 2.9, 1.10)
        if sg > 0:
            lo, hi = (.80, .10, -1.35), (3.6, 2.9, 1.10)
        Q = [q for q in Q]
        build(name, Q, lo, hi, .0062, seed, 1.25)
    if "back" in a:
        rng = np.random.default_rng(8)
        Q = [(-3.6, 5.2, -1.0, 1.1, .8, .55, .3, 0, 0), (-3.1, 5.9, -.3, .7, .6, .7, .2, .1, 0), (3.9, 4.6, -1.0, 1.0, .9, .55, -.3, 0, 0), (4.3, 5.4, -.2, .75, .6, .85, 0, -.1, 0), (.9, 8.6, -1.1, 1.6, .9, .55, .1, 0, 0), (1.9, 9.2, -.6, .7, .7, .6, 0, 0, 0),
             (-3.3, 4.75, -.2, .75, .6, .03, .1, .04, 1), (3.75, 4.3, -.15, .75, .6, .03, 3.0, .05, 1), (4.15, 4.8, .5, .6, .5, .028, 2.7, .06, 1), (-1.35, 11.6, -1.0, 1.2, .8, .7, 0, 0, 0), (-6.5, 9.5, -.9, 1.8, 1.4, 1.5, .4, 0, 0), (7.2, 10.5, -.9, 2.0, 1.3, 1.7, .1, 0, 0),
             (.55, 6.6, -.9, .70, .60, .75, .3, 0, 0), (.50, 6.7, -.1, .46, .42, .45, .3, .06, 0), (-.95, 10.4, -.3, .85, .7, 1.10, .1, 0, 0), (2.75, 11.6, -.2, 1.0, .8, 1.30, -.2, 0, 0)]
        build("back", Q, (-8.8, 3.3, -1.5), (9.6, 12.8, 1.5), .021, 31, 2.2)
    if "sand" in a:
        sand()
