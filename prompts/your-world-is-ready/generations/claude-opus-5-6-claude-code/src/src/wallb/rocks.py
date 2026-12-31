"""Stone for the builders: every form of a Body becomes a boulder with flat broken faces, then weather goes over all of it. Plain python."""
import numpy as np
from sd import *
from sd import J, body1, cell1, fbm1, noise1, ridge1, smax, smin, sst


def _around(n, rng, jitter=.25):
    """directions spread evenly over the sphere, a little disturbed"""
    i = np.arange(n) + .5
    z, a = 1 - 2 * i / n, i * 2.39996 + rng.uniform(0, 6.28)
    r = np.sqrt(1 - z * z)
    d = np.stack([r * np.cos(a), r * np.sin(a), z], 1) @ rot(rng.normal(0, 1, 3), rng.uniform(0, 360)).T
    return unit(d + rng.normal(0, jitter, (n, 3)))


_c = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)


def boulders(A, rng, planes=18, tight=.86, hewn=False):
    """for each form of table A a convex block: heads (n, 7: middle, radius, first plane, count, k) and planes (m, 4: n, h; inside n.p < h).
    hewn: blocks like broken out of a wall, six faces and bevels in the frame of the form"""
    heads, PL = [], []
    for r in A:
        a, b = r[1:4], r[4:7]
        if r[0] == 0:
            n = max(planes, int(planes * (1 + np.linalg.norm(b - a) / max(r[7], r[8], .05) * .5)))
            d = _around(n, rng)
            t = rng.uniform(-.15, 1.15, n).clip(0, 1)
            ax = unit(b - a) if np.linalg.norm(b - a) > 1e-6 else np.array([0, 0, 1.])
            flat = (rng.uniform(0, 1, n) < .65)[:, None]
            d = unit(np.where(flat, d - (d @ ax)[:, None] * ax * .85, d))
            c = a + (b - a) * t[:, None]
            rad = r[7] + (r[8] - r[7]) * t
            h = (c * d).sum(1) + rad * rng.uniform(tight - .10, tight + .12, n)
            h = np.maximum(h, np.maximum(a @ d.T + r[7] * .55, b @ d.T + r[8] * .55))     # a face may not cut away the other end
        else:
            R = r[10:19].reshape(3, 3)                                    # rows: axes of the form
            if hewn:
                k = _c[np.abs(_c).sum(1) == 1]
                e = _c[np.abs(_c).sum(1) == 2]
                e = e[rng.uniform(0, 1, len(e)) < .75]
                q = np.vstack([k, e, _c[np.abs(_c).sum(1) == 3]])
                q = unit(q / r[19:22] * r[19:22].mean()) * 1.
                q = unit(q + rng.normal(0, .10, q.shape))
                d = q @ R
                s = np.linalg.norm(q * r[19:22], axis=1)
                w = np.r_[np.full(6, .90), np.full(len(e), 1.02), np.full(8, 1.10)] * rng.uniform(.93, 1.06, len(q))
                h = (d @ a) + s * w
                n = len(q)
            else:
                n = planes
                d = _around(n, rng)
                h = (d @ a) + np.linalg.norm((d @ R.T) * r[19:22], axis=1) * rng.uniform(tight - .10, tight + .10, n)
        heads.append(np.r_[r[22:25], r[25] * 1.25, sum(map(len, PL)), n, r[9]])
        PL.append(np.column_stack([d, h]))
    return np.array(heads), np.vstack(PL)


@nb.njit(**J)
def pile1(x, y, z, A, H, Q, edge):
    d = 9.0
    for i in range(len(H)):
        far = np.sqrt((x-H[i, 0])**2 + (y-H[i, 1])**2 + (z-H[i, 2])**2) - H[i, 3]
        if far > d + H[i, 6] + .01:
            continue
        q = -9.0
        s = int(H[i, 4])
        for j in range(s, s + int(H[i, 5])):
            q = smax(q, Q[j, 0]*x + Q[j, 1]*y + Q[j, 2]*z - Q[j, 3], edge)
        d = smin(d, q, H[i, 6])
    return d


@nb.njit(**J)
def weather1(x, y, z, s, a, tilt, ledge):
    """what frost and water did to a rock face: ledges, cracks, broken corners, grain. a = strength in metres"""
    wx, wy, wz = x + .06*noise1(x*3, y*3, z*3, s), y + .06*noise1(x*3, y*3, z*3, s+1), z + .05*noise1(x*2.3, y*2.3, z*2.3, s+2)
    # layers lie tilted, each stands out by its own amount
    q = (wz + tilt*wx + .3*tilt*wy) * ledge
    i = np.floor(q)
    f = q - i
    o0, o1 = noise1(i*3.7, x*.9, y*.9, s+5), noise1((i+1)*3.7, x*.9, y*.9, s+5)
    lay = o0 + (o1 - o0)*sst(.82, 1.0, f) - .55*np.exp(-((f-.9)/.06)**2)*(o0*.5+.5)
    c1, c2, r = cell1(wx*5.5, wy*5.5, wz*7.5, s)
    crack = 1 - sst(.0, .085, c2 - c1)
    k1, k2, r2 = cell1(wx*17, wy*17, wz*24, s+9)
    chip = (r2 - .5)*.5 - .6*(1 - sst(0.0, .10, k2 - k1))
    g = fbm1(x*9, y*9, z*9, s+3, 5, .55)
    return a*(-.75*lay - (r-.5)*1.1 + 1.1*crack*sst(-.15, .35, noise1(x*2, y*2, z*2, s+4)) - .38*chip - .62*g)
