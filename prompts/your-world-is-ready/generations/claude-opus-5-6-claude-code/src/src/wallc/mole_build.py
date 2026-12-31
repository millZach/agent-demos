"""./W -p -m 3 -t 6 src/wallc/mole_build.py [body] [burrow] : star-nosed mole, facing +x, star on the keys; and its burrow -> cache/wallc/mole_*.npz"""
import sys
import time

import numpy as np

from wallc import sdf
from wallc.prims import Shape, sample, spline, unit
from wallc.sdf import J, cell1, fbm1, nb, smax, smin, sst

T0 = time.time()
arg = sys.argv[1:]
rng = np.random.default_rng(3)
DESK = -.42

# ---------------------------------------------------------------- body
STAR = np.array([.372, .900, -.248])                              # middle of the star, a hand's breadth over the keys
SPINE = np.array([(-1.02, 1.42, -.92), (-1.10, 1.42, -.62), (-1.10, 1.41, -.28), (-.98, 1.38, .05), (-.76, 1.33, .27), (-.50, 1.27, .345), (-.26, 1.19, .275), (-.07, 1.115, .150), (.08, 1.05, .035)])
SRAD = np.array([.34, .42, .445, .43, .39, .325, .245, .172, .118])
SNOUT = np.array([(.08, 1.05, .035), (.185, 1.000, -.060), (.275, .952, -.148), (.345, .914, -.220)])
NRAD = np.array([.112, .080, .063, .064])
AX = unit(np.array([.62, -.55, -.56]))                    # way the nose looks


def body():
    s = Shape()
    s.line(SPINE, SRAD, k=.1, flat=(1.02, 1.0), name="trunk")
    s.line(SNOUT, NRAD, k=.10, flat=(1.12, .95), name="snout")
    s.ball((-.72, 1.32, -.42), (.40, .42, .50), k=.2, name="belly")
    for sd in (-1, 1):
        y = 1.26 + sd * .30
        s.ball((-.46, y, .05), (.26, .20, .27), k=.16, name="shoulder")           # pulled up round the neck
        s.ball((-.86, 1.40 + sd * .33, -.72), (.36, .20, .28), k=.12, name="haunch")
        hy = HAND[sd][1]
        s.line([(-.42, y + sd * .06, -.06), (-.22, (y + hy) / 2 + sd * .07, -.22), (HAND[sd][0] - .14, hy, -.335)], [.20, .155, .098], k=.10, name="arm")
        s.ball((-.02, 1.09 + sd * .085, .055), (.12, .070, .09), k=.08, name="cheek")
    s.noise(.010, 5.0, 3, 3)
    return s


HAND = {-1: np.array([.075, .655, -.355]), 1: np.array([.40, 1.50, -.355])}
FOOT = {-1: np.array([-.52, 1.00, -1.02]), 1: np.array([-.50, 1.78, -1.02])}


def hand(sd, back=False):
    """a digging hand laid flat: broad palm, five stout fingers with long flat nails. Returns skin and nails"""
    c = (FOOT if back else HAND)[sd]
    s, nails = Shape(), Shape()
    q = .80 if back else 1.0
    yaw = np.radians(-14 * sd - 6)
    f, l = np.array([np.cos(yaw), np.sin(yaw), 0]), np.array([-np.sin(yaw), np.cos(yaw), 0])
    P = lambda x, y, z: c + q * (f * x + l * y + np.array([0, 0, z]))
    s.ball(P(0, 0, 0), np.array([.118, .150, .046]) * q, np.stack([f, l, (0, 0, 1)], 1), k=.02, name="palm")
    s.line([P(-.17, 0, .040), P(-.06, 0, .010)], [.078 * q, .092 * q], k=.06, flat=(1.1, .62), name="wrist")
    for i in range(5):
        a = np.radians((i - 2) * 24)
        d = np.array([np.cos(a), np.sin(a)])
        r0, r1 = .095, (.185, .222, .235, .222, .182)[i]
        lift = .012 + .010 * ((i * 7) % 3)
        s.line([P(d[0] * r0, d[1] * r0 * 1.15, .006), P(d[0] * (r0 + r1) / 2, d[1] * (r0 + r1) / 2 * 1.12, lift + .012), P(d[0] * r1, d[1] * r1 * 1.1, -.012)], np.array([.034, .0305, .0265]) * q, k=.013, name="finger")
        nl = (.130, .160, .168, .155, .120)[i]
        nails.line([P(d[0] * (r1 - .025), d[1] * (r1 - .025) * 1.1, .008), P(d[0] * (r1 + nl * .5), d[1] * (r1 + nl * .5) * 1.08, .010), P(d[0] * (r1 + nl), d[1] * (r1 + nl) * 1.05, -.052)], np.array([.0245, .0215, .0065]) * q, k=.0, flat=(1.2, .60), name="nail")
    s.noise(.0022, 34, 5, 2)
    return s, nails


def star():
    """22 rays round two nostrils. Returns skin; every ray is bent by its own amount, as if it felt the keys"""
    s = Shape()
    u = unit(np.cross(AX, (0, 1, 0)))
    if u[2] < 0:
        u = -u
    v = np.cross(AX, u)
    s.line([STAR - AX * .035, STAR + AX * .004], [.078, .078], k=.0, flat=(1.1, .95), name="pad")
    for sd in (-1, 1):
        s.ball(STAR + AX * .014 + v * sd * .028, (.030, .030, .022), k=.012, name="nostril")
    R = []
    for sd in (-1, 1):
        for i in range(11):
            a = np.radians(8 + 164 * i / 10 + rng.normal(0, 2.0))  # from the top down one side
            d = u * np.cos(a) + v * sd * np.sin(a)
            L = (.150, .172, .185, .190, .188, .180, .170, .158, .142, .120, .092)[i] * rng.uniform(.93, 1.07)
            out = rng.uniform(-.02, .12) + (.10 if i % 3 == 1 else 0)
            wv = rng.normal(0, .07, 3)
            f = np.array([0, .30, .62, .86, 1.0])[:, None]
            pts = STAR + d * (.058 + L * f) + AX * L * (.05 + out * f ** 2 * 1.3 - .10 * f ** 3) + wv * L * f ** 2 * .7
            low = np.maximum(pts[:, 2], DESK + .058)              # tips lie on the keys and bend there
            pts = pts + d * np.array([1, 1, 0]) * np.maximum(low - pts[:, 2], 0)[:, None] * .6
            pts[:, 2] = low
            s.line(pts, np.array([.0140, .0142, .0130, .0112, .0085]) * rng.uniform(.93, 1.07), k=.006, name="ray", n=18)
            R.append(pts)
    s.noise(.0016, 60, 8, 2)
    return s, np.array(R)


def cavity(V, F, n=12):
    """-1 (hollow) .. 1 (ridge)"""
    a = sdf.smooth(V, F, n)
    N = sdf.normals(V, F)
    return ((V - a) * N).sum(1)


def tail():
    p = spline([(-1.20, 1.40, -.90), (-1.42, 1.25, -1.03), (-1.52, .98, -1.10), (-1.40, .70, -1.115), (-1.12, .52, -1.12), (-.85, .47, -1.12)], 90)
    u = np.linspace(0, 1, 90)
    r = .058 * (1 - u) ** .6 * (1 + .25 * np.sin(np.pi * u)) + .010
    r = r * (1 + .05 * np.abs(np.sin(u * 150)))
    return sdf.tube(p, r, 18)


def strands(V, F, n, L, W, line, k=5, seed=0, lift=.5, clump=90, curl=.12, sink=.004):
    """short dense fur; flow = from the nose to the rump along `line`"""
    r = np.random.default_rng(seed)
    P, Nn, t, bc = sample(V, F, n, r, W)
    from scipy.spatial import cKDTree
    _, i = cKDTree(line).query(P)
    T = unit(np.gradient(line, axis=0))[i]
    T = unit(T - Nn * (T * Nn).sum(1, keepdims=True))
    g = sdf.fbm(P, 5.5, 5, 3)[:, None]
    side = np.cross(Nn, T)
    T = unit(T + side * g * .9)
    l = L * r.uniform(.7, 1.15, n) * (1 + .25 * sdf.fbm(P, 3, 8, 2))
    c = P[r.integers(0, n, n // clump)]
    _, j = cKDTree(c).query(P)
    pull = c[j] - P
    pull -= Nn * (pull * Nn).sum(1, keepdims=True)
    s = np.linspace(0, 1, k)[None, :, None]
    d0 = unit(Nn * lift + T * (1 - lift) + r.normal(0, .10, P.shape))
    d1 = unit(Nn * lift * .35 + T + r.normal(0, curl, P.shape))
    Q = P[:, None] - Nn[:, None] * sink + l[:, None, None] * (d0[:, None] * (s - .5 * s ** 2) + d1[:, None] * .5 * s ** 2) + pull[:, None] * .45 * s ** 1.5
    return Q.astype("f4"), P, Nn


if not arg or "body" in arg:
    B = body()
    V, F = B.mesh(.011, smooth=2)
    D, names = B.dist(V), np.array(B.names)
    print("body", V.shape, V.min(0).round(2), V.max(0).round(2), round(time.time() - T0), flush=True)
    HS, HN = [], []
    for back in (False, True):
        for sd in (-1, 1):
            a, b = hand(sd, back)
            HS.append(a.mesh(.0045, smooth=1, small=.05))
            HN.append(b.mesh(.0035, smooth=1, small=0))
    hV, hF, _ = sdf.join(HS)
    nV, nF, _ = sdf.join(HN)
    S, rays = star()
    sV, sF = S.mesh(.0026, smooth=1)
    tV, tF = tail()
    # fur everywhere but the last bit of the nose and the wrists
    nose = np.linalg.norm(V - STAR, axis=1)
    wrist = np.min([np.linalg.norm(V - h - (-.02, 0, 0), axis=1) for h in HAND.values()], 0)
    low = V[:, 2] < -1.10
    face = np.exp(-(nose / .55) ** 2)
    W = np.where((nose < .080) | (wrist < .115) | low, 0, 1.0) * (1 + 1.6 * face)
    line = spline(np.vstack([[STAR], SNOUT[::-1], SPINE[-2::-1]]), 140)
    Q, P, Nn = strands(V, F, 340000, .046, W, line, 5, 1, lift=.50, clump=60)
    d = np.linalg.norm(P - STAR, axis=1)
    s = sdf.ss(.06, .50, d)                                       # shorter towards the nose
    wr = sdf.ss(.09, .24, np.min([np.linalg.norm(P - h, axis=1) for h in HAND.values()], 0))
    Q = Q[:, :1] + (Q - Q[:, :1]) * (.16 + .84 * np.minimum(s, wr))[:, None, None]
    tone = rng.uniform(.75, 1.25, len(P)) * (1 + .35 * sdf.fbm(P, 2.2, 4, 3))
    col = np.array((.015, .0112, .0092))[None] * tone[:, None]
    belly = sdf.ss(.2, -.5, Nn[:, 2]) * sdf.ss(-.2, -.6, P[:, 2])
    col = col * (1 - belly[:, None]) + np.array((.034, .025, .019)) * tone[:, None] * belly[:, None]
    # whiskers of the snout
    m = rng.choice(np.where((d > .10) & (d < .30))[0], 70)
    wd = unit(Nn[m] * 1.0 + AX * .5 + rng.normal(0, .25, (70, 3)))
    u = np.linspace(0, 1, 8)[None, :, None]
    wh = P[m][:, None] + wd[:, None] * u * rng.uniform(.09, .19, (70, 1, 1)) + np.array([0, 0, -.045]) * u ** 2
    sdf.save("mole_body", V=V, F=F, hV=hV, hF=hF, hc=cavity(hV, hF, 14), nV=nV, nF=nF, sV=sV, sF=sF, tV=tV, tF=tF, Q=Q, col=col, wh=wh, eye=np.array([.10, .985, .055]), rays=rays, sc=cavity(sV, sF, 8))
    print("mole", round(time.time() - T0), flush=True)


# ---------------------------------------------------------------- burrow: soil with a hollow in it
@nb.njit(parallel=True, **J)
def earth(P, out):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        k = sst(.0, 2.4, y)
        ax, az = 2.20 - .66 * k, 1.235 - .20 * k
        cx, cz = -.10 * k, -.02 * k
        # flat bottom, vaulted top
        zz = z - cz
        q = (abs((x - cx) / ax) ** 5.0 + abs(zz / az) ** 5.0) ** (1 / 5.0)
        d = (1 - q) * .95                                          # > 0 in the hollow: distance to the earth
        d = min(d, 2.75 - y + .25 * (x * x * .3 + z * z * .5) * -1)
        # a tunnel that goes on to the left behind
        t = .40 - np.sqrt((x + 1.05 + .25 * (y - 2.4)) ** 2 + ((z + .28) * 1.05) ** 2)
        if y > 1.7:
            d = smax(d, t, .12)
        sh = .27 + .05 * np.sin(z * 9) - np.sqrt((x + 1.52 + .10 * (z - .8)) ** 2 + (y - 1.80 - .25 * (z - .8)) ** 2)
        if z > .2:
            d = smax(d, sh, .10)
        fl = z + 1.135 - .02 * np.sin(x * 2.1) - .05 * sst(1.2, 2.1, abs(x))
        d = smin(d, fl, .22)
        n = .085 * fbm1(x * 1.6, y * 1.6, z * 1.6, 3, 3, .5) + .030 * fbm1(x * 6, y * 6, z * 6, 9, 3, .55)
        c1, c2, idn = cell1(x * 7.5, y * 7.5, z * 7.5, 4)          # clods
        n += .020 * (.5 - c1) * (1 if fl > .05 else .5)
        c1, c2, idn = cell1(x * 17, y * 17, z * 17, 14)
        n += .010 * (.5 - c1)
        flat = sst(.0, .12, fl)
        # the hollow never reaches the copper: at least 1.2 cm of earth stay in front of it
        out[i] = min(d + n * (.35 + .65 * flat), 2.106 - abs(x), 1.180 - abs(z))


if not arg or "burrow" in arg:
    V, F = sdf.mesh_sdf(earth, (-2.119, .012, -1.191), (2.119, 3.05, 1.191), .0165, 32)
    V, F = sdf.parts(V, F, .05)
    F = F[:, ::-1]                                                 # we look at it from inside the hollow
    N = sdf.normals(V, F)
    P, Nn, _, _ = sample(V, F, 110000, rng)
    ok = P[:, 1] < 2.6
    sdf.save("mole_burrow", V=V, F=F, P=P[ok], N=Nn[ok])
    print("burrow", V.shape, F.shape, round(time.time() - T0), flush=True)
