"""./W -p -m 3 -t 6 src/wallc/mushrooms_build.py : colony of pale mushrooms in the shape of a typist, facing -x, over an old armchair -> cache/wallc/mush*.npz"""
import sys
import time

import numpy as np

from wallc import sdf
from wallc.prims import Shape, sample, spline, thin, unit
from wallc.sdf import J, fbm1, nb, smax, smin, sst

T0 = time.time()
DESK = -.42
Y = 1.20
rng = np.random.default_rng(11)
HANDS = {-1: np.array([-.18, .99, -.372]), 1: np.array([-.20, 1.30, -.372])}


def typist():
    s = Shape()
    p = lambda L, y=Y: np.array([(x, y, z) for x, z in L])
    s.line(p([(.98, -.70), (1.10, -.45), (1.10, -.12), (.98, .16), (.76, .33), (.55, .36)]), [.27, .27, .27, .26, .22, .15], k=.1, flat=(1.18, 1.0), name="back")
    s.line(p([(.60, .36), (.42, .33), (.26, .25)]), [.13, .105, .10], k=.10, name="neck")
    s.ball((.13, Y - .02, .20), (.205, .175, .20), np.stack([unit(np.array([-.8, 0, -.6])), (0, 1, 0), unit(np.array([-.6, 0, .8]))], 1), k=.05, name="head")
    s.line(p([(.02, .12), (-.055, .06)], Y - .02), [.115, .075], k=.06, name="face")
    for sd in (-1, 1):
        s.ball((.70, Y + sd * .30, .28), (.17, .15, .15), k=.10, name="shoulder")
        h = HANDS[sd]
        s.line([(.70, Y + sd * .33, .22), (.62, Y + sd * .40, -.08), (.44, Y + sd * .37, -.31), (.18, (Y + sd * .22 + h[1]) / 2, -.335), (h[0] + .06, h[1], -.345)], [.115, .100, .085, .062, .050], k=.06, name="arm")
        s.line([(.92, Y + sd * .16, -.70), (.50, Y + sd * .19, -.62), (.28, Y + sd * .19, -.66), (.24, Y + sd * .19, -1.05)], [.19, .15, .125, .085], k=.08, name="leg")
    s.noise(.016, 6, 3, 3)
    return s


@nb.njit(inline="always", **J)
def rb(x, y, z, cx, cy, cz, a, b, c, r):
    qx, qy, qz = abs(x - cx) - a + r, abs(y - cy) - b + r, abs(z - cz) - c + r
    o = np.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2)
    return o + min(max(qx, max(qy, qz)), 0) - r


@nb.njit(parallel=True, **J)
def chair(P, out):
    """heavy club chair, looks to -x"""
    Y = 1.20
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        lean = (z + .8) * .16
        d = rb(x - lean, y, z, 1.40, Y, -.42, .15, .52, .66, .13)                    # back
        puff = .018 * np.cos((y - Y) * 17) * np.cos((z + .1) * 17)
        d -= puff * sst(.1, -.02, x - lean - 1.28)
        d = smin(d, rb(x, y, z, .96, Y, -.93, .50, .56, .16, .06), .02)              # frame
        d = smin(d, rb(x, y, z + .04 * (1 - ((y - Y) / .42) ** 2) * -1, .90, Y, -.76, .44, .38, .12, .10), .012)   # cushion
        for s in (-1, 1):
            d = smin(d, rb(x, y, z, .96, Y + s * .49, -.78, .47, .125, .30, .12), .02)
            d = smin(d, np.sqrt((y - Y - s * .49) ** 2 + (z + .52) ** 2 + max(abs(x - .96) - .42, 0) ** 2) - .15, .03)
        d += .010 * fbm1(x * 3, y * 3, z * 3, 5, 3, .5) + .0035 * fbm1(x * 14, y * 14, z * 14, 6, 2, .5)
        out[i] = d


def cap(rad, H, R, bend, kind, r, gills=44):
    """one mushroom. root at the origin, grows along +z and is bent so that its cap looks up if the root leans by `bend` degrees towards +x.
    kind: bell, flat, button, funnel. Colour: stem -1..0, cap 0..1 (middle..rim), gills 2"""
    m = 12
    b = np.radians(bend)
    u = np.linspace(0, 1, m)
    a = b * (1 - u) ** 1.7
    d = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    P = np.vstack([[0, 0, 0], np.cumsum(d[:-1] * H / (m - 1), 0)])
    sw = 1 + .35 * np.exp(-(u / .18) ** 2) - .12 * np.sin(u * np.pi) + .10 * r.normal(0, .5, m)
    V, F = sdf.tube(P, rad * sw, 10)
    c = np.full(len(V), -1.0)
    n = 48
    ph = np.linspace(0, 2 * np.pi, n, endpoint=False)
    wav = 1 + .05 * np.sin(ph * 3 + r.uniform(0, 6)) + .035 * np.sin(ph * 5 + r.uniform(0, 6)) + .02 * np.sin(ph * 11 + r.uniform(0, 6))
    s = np.linspace(0, 1, 13)
    if kind == "bell":
        z = lambda s: .78 * (1 - s ** 2.2) + .12 * np.exp(-(s / .22) ** 2)
    elif kind == "flat":
        z = lambda s: .46 * (1 - s ** 2.3) + .05 * np.exp(-(s / .3) ** 2)
    elif kind == "funnel":
        z = lambda s: .12 + .30 * s ** 1.6 - .14 * ss(.8, 1, s)
    else:
        z = lambda s: .95 * np.sqrt(np.maximum(1 - (s * .99) ** 2, 0))
    ss = sdf.ss
    under = {"bell": .30, "flat": .10, "funnel": .16, "button": .05}[kind]
    th = R * .055
    top = np.stack([np.outer(s, np.cos(ph) * wav) * R, np.outer(s, np.sin(ph) * wav) * R, z(s)[:, None] * R + (wav[None] - 1) * s[:, None] * R * .8], -1)
    s2 = np.linspace(1, rad / R * .8, 8)
    low = np.stack([np.outer(s2, np.cos(ph) * wav) * R * .985, np.outer(s2, np.sin(ph) * wav) * R * .985, np.maximum(z(s2) * R - th * (1 + 2.5 * (1 - s2)), z(np.ones(1)) * R * .9 - .0)[:, None] * 1 + (wav[None] - 1) * s2[:, None] * R * .8 - th * .4], -1)
    if kind in ("bell", "button"):
        low[..., 2] = (z(s2) * R * .82 - th)[:, None] + (wav[None] - 1) * s2[:, None] * R * .8
    G = np.concatenate([top, low])
    gv = G.reshape(-1, 3)
    gf = sdf.grid_faces(len(G), n, wrap_v=True)[:, ::-1]
    cc = np.r_[np.repeat(s, n), np.full(len(s2) * n, 1.6)]
    # gills
    gg, ff, k = [], [], 0
    if kind != "button":
        for i in range(gills):
            q = 2 * np.pi * i / gills
            w = np.interp(q, np.r_[ph, 2 * np.pi], np.r_[wav, wav[0]])
            t = np.linspace(.96, rad / R * 1.05 if i % 2 == 0 else .45, 6)
            zz = (np.interp(t, s2[::-1], low[::-1, 0, 2]) - (wav[0] - 1) * t * R * .8) + (w - 1) * t * R * .8
            dep = under * R * np.sin(np.pi * np.clip((1.02 - t) / (1.02 - t[-1]) * .75 + .06, 0, 1)) * .55
            x = np.stack([np.cos(q) * t * w * R, np.sin(q) * t * w * R], 1)
            gg.append(np.vstack([np.c_[x, zz + th * .3], np.c_[x, zz - dep]]))
            for j in range(5):
                ff.append([k + j, k + j + 1, k + j + 7, k + j + 6])
            k += 12
    # the cap sits on the end of the stem and nods a little
    t = r.normal(0, 7)
    M = rotm((np.cos(r.uniform(0, 6)), np.sin(r.uniform(0, 6)), 0), t)
    base = z(np.array([rad / R]))[0] * R * (.80 if kind in ("bell", "button") else .9)
    at = P[-1] - np.array([0, 0, base * .9])
    items = [(V, F, c), (gv @ M.T + at, gf, cc)]
    if gg:
        items.append((np.vstack(gg) @ M.T + at, np.array(ff), np.full(k, 2.0)))
    return sdf.join(items)


def rotm(axis, deg):
    a = np.radians(deg)
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


BENDS = (0, 35, 70, 105, 135)


def protos():
    """order of numbers: kind * 15 + bend * 3 + variant"""
    out = {}
    k = 0
    for kind, rad, H, R in (("bell", .075, 1.25, .42), ("flat", .085, 1.05, .62), ("button", .15, .75, .33), ("funnel", .11, .80, .66)):
        for b in BENDS:
            for v in range(3):
                q = rng.uniform(.85, 1.18, 3)
                V, F, c = cap(rad * q[0], H * q[1], R * q[2], b, kind, rng, int(30 + 14 * R / .4))
                out[f"V{k}"], out[f"F{k}"], out[f"c{k}"] = V, F, c
                k += 1
    out["count"] = np.array(k)
    sdf.save("mush_kinds", **out)


def turned(N, r):
    """for a root direction N: number of the bend and the turn that brings +x of the prototype to the side to which N leans"""
    lean = np.degrees(np.arccos(np.clip(N[:, 2], -1, 1)))
    b = np.abs(lean[:, None] - np.array(BENDS)[None]).argmin(1)
    az = np.arctan2(N[:, 1], N[:, 0]) + np.radians(r.normal(0, 14, len(N)))
    return b, np.stack([np.cos(az / 2), 0 * az, 0 * az, np.sin(az / 2)], 1)


def main():
    s = typist()
    V, F = s.mesh(.012, smooth=2)
    cV, cF = sdf.mesh_sdf(chair, (.30, .50, -1.19), (1.90, 1.90, .42), .013, 32)
    cV, cF = sdf.parts(cV, cF, .05)
    sdf.save("mush_body", V=V, F=F, cV=cV, cF=cF)
    print("body", V.shape, "chair", cV.shape, round(time.time() - T0), flush=True)
    protos()
    # ---- where they stand
    P, N, _, _ = sample(V, F, 110000, rng)
    D, names = s.dist(P), np.array(s.names)
    part = names[D.argmin(1)]
    size = np.select([part == "head", part == "face", part == "arm", part == "leg", part == "shoulder", part == "neck"], [.078, .062, .056, .066, .088, .070], .084)
    size = size * (1 + .55 * sdf.fbm(P, 2.6, 4, 3)) * rng.lognormal(0, .20, len(P))
    size = np.clip(size, .026, .20)
    ok = ~((P[:, 2] < -1.08) | ((N[:, 2] < -.80)))
    P, N, size, part = P[ok], N[ok], size[ok], part[ok]
    order = np.argsort(-size)
    keep = thin(P, size * .44, order)
    P, N, size, part = P[keep], N[keep], size[keep], part[keep]
    kind = np.where(size > .115, rng.choice([1, 3], len(P), p=[.8, .2]), rng.choice([0, 1, 2, 3], len(P), p=[.44, .34, .18, .04]))
    # fingers: thin long ones, the caps on the keys
    fp, fd, fs = [], [], []
    for sd in (-1, 1):
        for i in range(9):
            h = HANDS[sd]
            fp.append(h + (.03 + rng.uniform(-.02, .03), (i - 4) * .021, .004 + rng.uniform(-.01, .01)))
            fd.append(unit(np.array([-1.0, (i - 4) * .10, .12])))
            fs.append(rng.uniform(.085, .13))
    N2 = unit(N * .85 + rng.normal(0, .18, N.shape) + (0, 0, .12))
    b, q = turned(N2, rng)
    idx = kind * 15 + b * 3 + rng.integers(0, 3, len(P))
    # second colony: chair, floor, desk edge, few and small
    P3, N3, _, _ = sample(cV, cF, 6000, rng)
    d3 = np.empty(len(P3))
    d3 = s.field(P3)
    w = np.exp(-np.maximum(d3, 0) / .16)
    ok = (rng.random(len(P3)) < w * .55) & (N3[:, 2] > -.6) & (d3 > -.01)
    P3, N3 = P3[ok], N3[ok]
    s3 = rng.uniform(.030, .095, len(P3)) * (.5 + .7 * w[ok])
    k = thin(P3, s3 * .7)
    P3, N3, s3 = P3[k], N3[k], s3[k]
    b3, q3 = turned(unit(N3 + rng.normal(0, .15, N3.shape)), rng)
    i3 = rng.choice([0, 0, 1, 2], len(P3)) * 15 + b3 * 3 + rng.integers(0, 3, len(P3))
    # floor and desk: in groups
    P4, s4 = [], []
    for cx, cy, z, n, sp in ((.35, .55, -1.19, 26, .16), (-.1, .9, -1.19, 14, .13), (1.75, .42, -1.19, 22, .12), (.20, 1.62, DESK, 12, .07), (-1.5, .9, -1.19, 12, .1), (-.75, 2.0, -1.19, 20, .16)):
        for _ in range(n):
            P4.append((cx + rng.normal(0, sp), cy + rng.normal(0, sp), z))
            s4.append(rng.uniform(.03, .10))
    P4, s4 = np.array(P4), np.array(s4)
    b4, q4 = turned(unit(np.array([0, 0, 1.0]) + rng.normal(0, .35, (len(P4), 3))), rng)
    i4 = rng.choice([0, 0, 1, 2], len(P4)) * 15 + b4 * 3 + rng.integers(0, 3, len(P4))
    print("mushrooms", len(P), len(P3), len(P4), flush=True)
    # fuzz of threads on the body
    Pz, Nz, _, _ = sample(V, F, 36000, rng)
    u = np.linspace(0, 1, 5)[None, :, None]
    dz = unit(Nz + rng.normal(0, .55, Nz.shape))
    fz = Pz[:, None] + dz[:, None] * u * rng.uniform(.006, .022, (len(Pz), 1, 1)) + np.array([0, 0, -.006]) * u ** 2 + rng.normal(0, .0015, (len(Pz), 5, 3)) * u
    sdf.save("mush_places", P=np.vstack([P, P3, P4]), q=np.vstack([q, q3, q4]), s=np.r_[size, s3, s4], k=np.r_[idx, i3, i4], fp=np.array(fp), fd=np.array(fd), fs=np.array(fs), fz=fz)
    print("done", round(time.time() - T0), flush=True)


if __name__ == "__main__":
    main()
