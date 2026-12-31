"""Heads of the crowd as distance fields: the face space of src/woman/head.py, opened up with about 35 measures per person (table WHO in heads.py).
Canonical space: millimetres, x to the right, y where the face looks, z up, origin in the middle between the eyeballs. Plain Python with numba, not for Blender.
  ./W -p -m 2 -t 3 src/crowd2/headform.py m01 w01 [calm,smile,word,up] [mid,down,high]     -> cache/crowd2/head_<id>_<face>_<lid>.npz"""
import math, os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from numba import njit, prange
from scipy.interpolate import CubicSpline
from woman import head as W, nets
from woman.head import ss, base, ear, ell, seg, cone, g1, s1, jawed, table
from woman.nets import smin, smax
from crowd2 import heads
DIR = "/root/worlds/cache/crowd2"; EX = 31.0


def bump(p, cx, cy, cz, r): return np.exp(-(((np.abs(p[:, 0]) - cx) / r) ** 2 + ((p[:, 1] - cy) / r) ** 2 + ((p[:, 2] - cz) / r) ** 2))


def landmarks(m, jaw, smile):
    """the 170 landmarks of the woman moved to this person's bones and fat"""
    p = W.landmarks(0.); x, y, z = p.T.copy(); sg = np.sign(x); front = ss(-70, -20, y); low = ss(-20, -80, z)
    p[:, 0] *= 1 + m["jawW"] * ss(-38, -78, z) * ss(-95, -60, y) + m["chinW"] * ss(-70, -92, z) * front - m["taper"] * low * front
    q = bump(p, 47, -46, -84, 26); p[:, 0] += sg * m["gonion"] * q; p[:, 2] -= .7 * m["gonion"] * q
    q = bump(p, 0, 10, -98, 30); p[:, 1] += m["chinF"] * q; p[:, 2] -= m["chinD"] * ss(-62, -100, z) * ss(-60, -20, y)
    q = bump(p, 44, 8, -18, 21); p[:, 0] += sg * .75 * m["malar"] * q; p[:, 1] += .55 * m["malar"] * q
    p[:, 0] += sg * m["zygo"] * bump(p, 60, -30, -14, 24)
    q = bump(p, 40, 2, -50, 24); p[:, 0] += sg * .75 * m["fat"] * q; p[:, 1] += .75 * m["fat"] * q
    q = bump(p, 40, -20, -82, 24); p[:, 0] += sg * .6 * m["jowl"] * q; p[:, 2] -= .9 * m["jowl"] * q
    p[:, 0] -= sg * m["temple"] * bump(p, 60, -16, 40, 24)
    p[:, 1] += .55 * m["brow"] * np.exp(-((z - 20) / 11) ** 2) * front
    p[:, 1] -= m["slope"] * ss(28, 88, z) * ss(-60, -10, y)
    p[:, 1] += m["frontal"] * np.exp(-((z - 56) / 20) ** 2) * front
    p[:, 2] += m["vault"] * ss(25, 112, z); p[:, 1] -= m["occ"] * np.exp(-((y + 158) / 42) ** 2 - ((z - 42) / 44) ** 2)
    p[:, 2] += -m["mid"] * ss(-4, -44, z) * ss(-90, -40, y) - m["lower"] * ss(-52, -96, z) * ss(-90, -40, y)
    p[:, 1] += m["prog"] * np.exp(-((z + 66) / 20) ** 2) * ss(-20, 8, y)
    if smile: q = bump(p, 41, 7, -32, 19); p[:, 0] += sg * 2.2 * smile * q; p[:, 1] += 2.8 * smile * q; p[:, 2] += 1.5 * smile * q
    x, y, z = p.T; w = ss(-60, -84, z + .40 * (y + 10) * (y < -10)) * ss(-62, -30, y); return jawed(p, jaw, w)


def lipring(m, jaw, smile):
    """middle line of the lips as a closed line and its half thickness"""
    k = jaw / 27.; dz = -m["mid"] * .8 - m["lower"] * .15; f = m["prog"]; t = m["lipU"], m["lipL"]
    U = np.array([0, 19.4 + f - 2.5 * k - .8 * smile, -60.6 + dz + 1.5 * k]); L = jawed([[0, 17.9 + f - .8 * smile, -70.0 + dz - 2.4 * (t[1] - 1)]], jaw)[0]; c = jawed([[0, 7.6 + .5 * f - 2.2 * smile, -65.0 + dz + 2.6 * smile + m["corner"]]], jaw * .5)[0]
    wx = (24.5 * m["mouthW"] - 3.0 * k) + 3.4 * smile; um = np.array([wx * .60, U[1] * .80 + c[1] * .20, U[2] * .86 + c[2] * .14 - .6]); lm = np.array([wx * .60, L[1] * .78 + c[1] * .22, L[2] * .86 + c[2] * .14]); M = np.array([-1, 1, 1]); C = np.array([wx, c[1], c[2]]); ub = U + [0, -.8, .4]; up = np.array([5.5, U[1] + .3, U[2] + 1.1])
    P = np.array([C, um, up, ub, up * M, um * M, C * M, lm * M, L, lm]); R = np.array([1.9, 4.2 * t[0], 4.6 * t[0], 4.3 * t[0], 4.6 * t[0], 4.2 * t[0], 1.9, 5.0 * t[1], 5.7 * t[1], 5.0 * t[1]]) * (1 - .12 * smile)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]; return CubicSpline(s, np.c_[np.r_[P, P[:1]], np.r_[R, R[:1]]], bc_type="periodic")(np.linspace(0, s[-1], 73)[:-1])


@njit(fastmath=True)
def field(x, y, z, T, p, ring, q):
    """p: places of neck and mouth as in the woman's head, q: measures in the order of heads.FIELD"""
    ax = abs(x); d = base(x, y, z, T); C = p[29:32]; k = p[27] / 27.0
    if z < 10:                                                                                                                                    # neck
        nr = q[0]; n = cone(x, y, z, p[0], p[1], p[2], 48.5 * nr, p[3], p[4], p[5], 53.0 * nr); n = max(n, z + 14)
        for i in (0, 1):
            sg = 1.0 - 2 * i; n = smin(n, cone(x, y, z, 53.0 * sg, -84, -34, 7.5 * nr, p[6] + 11 * sg, p[7], p[8], 6.5), 14.0); S = p[12:15] if i == 0 else p[15:18]
            n = smin(n, cone(x, y, z, p[9] + 13 * sg, p[10] - 12, p[11] + 6, 17.0 * nr, S[0] * .92, S[1] - 6, S[2] + 2, 18.0), 34.0); n = smin(n, cone(x, y, z, p[6] + 15 * sg, p[7] - 3, p[8] - 3, 8.5, S[0], S[1] + 12, S[2] + 2, 9.0), 14.0)
        n = smin(n, cone(x, y, z, 0, C[1] - 46, C[2] - 2 + 12 * k, 11.0 * nr, p[6], p[7] - 6, p[8] + 6, 9.0 * nr), 18.0)                            # windpipe
        if q[1] > 0: n = smin(n, ell(x, y - (C[1] - 47), z - (C[2] - 24), 9.0, 10.0 + q[1], 13.0), 9.0)                                            # larynx
        n += 4.5 * math.exp(-((x - p[6]) ** 2 + (y - p[7]) ** 2 + (z - p[8] - 2) ** 2) / 150.0); n = smin(n, ell(x - p[18], y - p[19], z - p[20], 150, 86, 106), 34.0)
        if q[2] > 0: n = smin(n, ell(x, y - (C[1] - 36), z - (C[2] + 1), 30.0, 30.0, 6.0 + q[2]), 16.0)                                            # fat under the chin
        d = smin(d, n, 15.0)
    if ax > 40 and y < -30 and y > -128 and -66 < z < 52: d = smin(d, ear(ax - q[3], y, z, .97 * q[4]) - 1.0, 3.5)
    if y > -95 and ax > 25 and -120 < z < 85:
        d += q[5] * math.exp(-((ax - 62) / 10) ** 2 - ((y + 25) / 23) ** 2 - ((z - 26) / 16) ** 2); d -= 2.6 * math.exp(-((ax - 58) / 9) ** 2 - ((y + 20) / 18) ** 2 - ((z + 10) / 8) ** 2); d += q[6] * math.exp(-((ax - 50) / 11) ** 2 - ((y + 12) / 18) ** 2 - ((z + 42) / 16) ** 2)
        d -= q[7] * math.exp(-((ax - 50) / 8) ** 2 - ((y + 52) / 12) ** 2 - ((z + 82) / 9) ** 2)
    if not (y > -62 and z < 100 and z > -150): return d
    f = s1(-20, 0, y)
    d -= .5 * math.exp(-((ax - 23) / 14) ** 2 - ((z - 57) / 14) ** 2) * f; d -= q[8] * g1(seg(ax, y, z, 12, 20.0, 17.0, 43, 9, 21.5)[0], 6.8); d += (.6 + .25 * q[8]) * math.exp(-(ax / 6.5) ** 2 - ((z - 13) / 5.5) ** 2) * s1(4, 14, y); d -= 1.3 * math.exp(-((ax - 46) / 10) ** 2 - ((z + 18) / 8) ** 2) * f
    mz = p[23] + 66.4; d += q[9] * g1(seg(ax, y, z, 17.0, 15, -41 + .4 * mz, 28.5 + q[33], 8, -62 + mz)[0], 4.2) - .5 * q[9] * g1(seg(ax, y, z, 23.5, 15, -40 + .4 * mz, 35, 6, -61 + mz)[0], 6.5)
    d += q[10] * g1(seg(ax, y, z, 26.5, 7, -70 + mz, 27, 2, -86 + mz)[0], 4.0)                                                                        # from the corner of the mouth down
    for i in range(3): d += q[11] * g1(z - 42 - 10 * i - .008 * ax * ax * (1 - .5 * i), 1.6) * (1 - s1(26, 38, ax)) * f                                # lines on the forehead
    d += q[12] * g1(seg(ax, y, z, 3.6, 21, 14, 4.2, 20, 25)[0], 1.8)
    # nose, drawn in a space that is stretched for this person
    if ax < 34 and -66 < z < 30 and y > -4:
        w = 1.0 - s1(-30, 2, z); low = 1.0 - s1(-32, 4, z); X = ax / (1 + (q[14] - 1) * w); Y = y - q[13] * low - q[15] * (1.0 - s1(2, 14, z)) * s1(-34, -14, z) - q[16] * g1(z + 9, 8.0) - q[32] * g1(z - 3, 7.0); Z = z + q[17] * (1.0 - s1(-34, -6, z)) - .35 * mz * (1.0 - s1(-34, -6, z))
        n = cone(X, Y, Z, 0, 10.8, 6, 4.0 * q[31], 0, 30.5, -31.0, 5.0 * q[18]); n = smin(n, ell(X, Y - 19.6, Z + 11.0, 5.0 * q[31], 5.2, 9.0), 6.0); n = smin(n, cone(X, Y, Z, 3.8, 6.5, -4, 4.8, 6.4, 16.5, -34.0, 6.2), 7.0); n = smin(n, ell(math.sqrt(X * X + 2.4) - 1.5, Y - 31.6, Z + 35.6, 6.6 * q[18], 7.0 * q[18], 6.0 * q[18]), 8.0)
        c, s = math.cos(.34), math.sin(.34); u, v = X - 11.0, Y - 21.0; u, v = u * c + v * s, -u * s + v * c; n = smin(n, ell(u, v, Z + 39.4 - .10 * v, 4.8, 8.6, 6.2), 5.5); n = smin(n, cone(X, Y, Z, 0, 33.0, -40.4, 2.9, 0, 19.0, -44.6, 3.3), 4.0); n = smin(n, cone(X, Y, Z, 12.4, 14.4, -43.0, 2.2, 8.2, 20.2, -44.6, 1.5), 2.5)
        d = smin(d, n, 3.6 + 6.2 * s1(-38, -16, Z)); d += .8 * g1(seg(X, Y, Z, 16.8, 16.0, -36.0, 16.8, 14.0, -43.0)[0], 2.2)
        c, s = math.cos(.42), math.sin(.42); u, v = X - 6.8, Y - 24.4; u, v = u * c + v * s, -u * s + v * c; d = smax(d, -ell(u + .10 * (Z + 44), v - 1.3, Z + 43.4, 3.0, 5.4, 4.4), 1.6)
        fi = g1(Y - 21, 8.0) * s1(-59, -54, Z) * (1 - s1(-47, -43.5, Z)); d += (.8 * g1(ax, 2.8) - .35 * g1(ax - 5.2, 2.5)) * fi
    # chin
    d -= q[19] * math.exp(-(ax / 12) ** 2 - ((z - C[2] - 8) / 9) ** 2 - ((y - C[1]) / 16) ** 2); d += q[20] * math.exp(-(ax / 19) ** 2 - ((z - C[2] - 23) / 6.0) ** 2 - ((y - C[1] - 5) / 13) ** 2)
    # lips
    if ax < 44 and y > -58 and z < -40:
        best = 1e9; r = 0.0; m = len(ring); w_ = 0
        for i in range(m):
            e = (x - ring[i, 0]) ** 2 + (y - ring[i, 1]) ** 2 + (z - ring[i, 2]) ** 2
            if e < best: best = e; w_ = i
        for i in (w_ - 1, w_):
            a, b = ring[i % m], ring[(i + 1) % m]; e, h = seg(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2]); e -= a[3] + (b[3] - a[3]) * h; r = e if i == w_ - 1 else min(r, e)
        d = smin(d, r, 5.0); c, s = math.cos(p[26]), math.sin(p[26]); u, v, t_ = x - p[21], y - p[22], z - p[23]; v, t_ = v * c - t_ * s, v * s + t_ * c; hx, hz = p[24] - 3.0, p[25] - 4.6
        if k > .08: d = smax(d, -max(ell(u, v + 6, t_, hx * .92, 30.0, max(hz, 1.2)), -v - 26), 1.6)
        else:
            t = ax / p[24]; zc = p[23] + 1.2 + (ring[0, 2] - p[23] - 1.2) * t * t - .7 * g1(ax, 4.0); d += 2.3 * g1(z - zc, 1.15) * s1(-4, 6, y) * (1 - s1(.96, 1.10, t))
    # eyes: ball under skin, fold of the upper lid, opening between the lids
    if -34 < z < 34 and 6 < ax < 66:
        X = ax - EX; ey = y + q[21]; r = math.sqrt(X * X + ey * ey + z * z); d = smin(d, r - 13.5, 4.0); mid = q[22] * X * .1 - .6; o = 1.0 - abs((X + 1.0) / 15.4) ** 2.2; o2 = 1.0 - abs((X - 1.6) / 15.4) ** 2.2; up = mid + q[23] * max(o, -.3); lo = mid - q[24] * max(o2, -.3); on = 1 - s1(15, 19, abs(X))
        fz = up + q[25] - .010 * X * X; d += q[26] * g1(z - fz, 1.7) * on - q[27] * g1(z - fz - 4.6, 3.6) * on * s1(-6, 6, ey)                              # fold, and the skin that hangs over it
        d -= q[28] * g1(z + 13.5 + .012 * X * X, 4.0) * g1(X + 1, 13.0); d += (.35 + .55 * q[28]) * g1(z + 18.0 - .010 * X * X + .1 * X, 2.4) * g1(X + 2, 14.0)         # bag under the eye
        d += q[29] * math.exp(-((ax - 14.5) / 5.5) ** 2 - ((z - 5) / 9) ** 2) * s1(0, 8, y)                                                        # hollow between eye and nose
        if q[30] > 0:
            for j in (-1.0, .2, 1.4): d += q[30] * g1(seg(ax, y, z, 48.5, -2.5, -1.0 + 2.6 * j, 61.0, -17.0, 8.0 * j)[0], 1.4)
        if ey > 3 and r < 19: a_ = max(z - up, lo - z); d = smax(d, -max(a_, 11.7 - r), .5)
    return d


@njit(parallel=True, fastmath=True)
def at(P, T, p, ring, q):
    o = np.empty(len(P))
    for i in prange(len(P)): o[i] = field(P[i, 0], P[i, 1], P[i, 2], T, p, ring, q)
    return o


@njit(parallel=True, fastmath=True)
def grid(X, Y, Z, T, p, ring, q):
    F = np.empty((len(X), len(Y), len(Z)), np.float32)
    for i in prange(len(X)):
        for j in range(len(Y)):
            for k in range(len(Z)): F[i, j, k] = field(X[i], Y[j], Z[k], T, p, ring, q)
    return F


@njit(parallel=True, fastmath=True)
def sticks(P, T):
    """how far a point stands off the smooth head: finds the ears"""
    o = np.empty(len(P))
    for i in prange(len(P)): o[i] = base(P[i, 0], P[i, 1], P[i, 2], T)
    return o


def axis(knots):
    """[(place, step), ...] -> grid lines whose step follows the knots"""
    a, s = np.array(knots, float).T; v = [a[0]]
    while v[-1] < a[-1]: v.append(v[-1] + np.interp(v[-1], a, s))
    return np.array(v)


def setup(i, face="calm", lid="mid"):
    m = heads.measures(i); smile = {"smile": 1.0}.get(face, 0.); jaw = {"word": 3.7, "up": 1.6}.get(face, 0.) + m["jaw0"]; T = table(landmarks(m, jaw, smile)); ring = lipring(m, jaw, smile)
    J = heads.neckjoints(i, m); mid = ring[:, :3].mean(0); a = ring[18, :3] - ring[54, :3]; chin = jawed([[0, 9.0 + m["chinF"], -101.0 - m["mid"] - m["lower"] - m["chinD"]]], jaw)[0]
    p = np.array([0, -63, -50, *J["B"], *J["notch"], *J["M"], *J["acrR"], *J["acrL"], *J["chest"], *mid, np.ptp(ring[:, 0]) / 2, np.linalg.norm(a) / 2, math.atan2(a[1], a[2]), jaw, 0, *chin], float); f = dict(m)
    f["ou"] = m["ou"] + {"down": -4.4, "high": 1.0}.get(lid, 0.) - {"smile": .9, "up": .4}.get(face, 0.); f["ol"] = m["ol"] + {"down": .7, "high": -.8}.get(lid, 0.) - {"smile": 1.5, "up": 1.2}.get(face, 0.); f["crow"] = m["crow"] + {"smile": .5, "up": .45}.get(face, 0.); f["fold"] = m["fold"] + {"smile": .9}.get(face, 0.)
    f["foldX"] = 3.2 * smile + 24.5 * (m["mouthW"] - 1); f["lidf"] = m["lidf"] + {"down": 2.6}.get(lid, 0.); q = np.array([f[n] for n in heads.FIELD], float); return m, (T, p, ring, q), f


FINE = float(os.environ.get("FINE", 1.6))
X_ = [(-150, 9), (-92, 4.5), (-82, 1.8), (-58, 1.9), (-48, 2.2), (0, 2.0), (48, 2.2), (58, 1.9), (82, 1.8), (92, 4.5), (150, 9)]
Y_ = [(-215, 6), (-130, 5), (-106, 2.3), (-62, 2.3), (-52, 3.0), (-20, 2.4), (0, 1.8), (50, 1.8)]
Z_ = [(-262, 7), (-190, 5), (-118, 3.6), (-100, 2.6), (-78, 1.35), (-52, 1.35), (-44, 2.0), (-20, 2.0), (-14, 1.05), (14, 1.05), (24, 2.4), (45, 3.6), (140, 4.5)]


def build(i, face="calm", lid="mid", fine=FINE):
    m, S, f = setup(i, face, lid); X, Y, Z = (axis([(a, s * fine) for a, s in k]) for k in (X_, Y_, Z_))
    def fill():
        F = grid(X, Y, Z, *S); F[:, :, :2] = 5.; F[:2] = 5.; F[-2:] = 5.; F[:, :2] = 5.; return F
    P, Q = nets.surface(fill, X, Y, Z, lambda P: at(P, *S), 5); p = S[1]; c = P[Q].mean(1); rr = np.hypot(c[:, 0], (c[:, 1] - p[4]) * .92); keep = (c[:, 2] > p[8] - 38) & ((rr < 116) | (c[:, 2] > -120)); u, k = np.unique(Q[keep], return_inverse=True); return P[u], k.reshape(-1, 4), S, m, f


def save(i, face, lid):
    t0 = time.time(); P, Q, S, m, f = build(i, face, lid); T, p, ring, q = S; col, zone = heads.paint(i, P, p, ring, f, face, sticks(P, T)); env.save(f"{DIR}/head_{i}_{face}_{lid}.npz", v=P.astype("f4"), f=Q.astype("i4"), col=col.astype("f4"), zone=zone.astype("f4"), p=p, ring=ring, q=q, T=T.astype("f4"))
    print(i, face, lid, len(P), "points", len(Q), "faces", "bad", int((~np.isfinite(P).all(1)).sum()), f"{time.time() - t0:.1f} s", flush=True)


if __name__ == "__main__":
    if "cast" in sys.argv:                                                   # exactly the faces and lids that the cast needs
        from crowd2 import cast2
        need = sorted({(p["head"], {"talk": "word"}.get(p["face"], p["face"]), heads.lid_of(p, heads.look_dir(p))) for p in cast2.CAST.values()} | {(i, "calm", "mid") for i in heads.WHO}); only = [a for a in sys.argv[1:] if a in heads.WHO]; need = [q for q in need if not only or q[0] in only]; [save(*q) for q in need]; heads.table_of(sorted({q[0] for q in need})); sys.exit()
    ids = [a for a in sys.argv[1:] if a in heads.WHO]; rest = [x for a in sys.argv[1:] if a not in heads.WHO for x in a.split(",")]; faces = [x for x in rest if x in heads.FACES] or list(heads.FACES); lids = [x for x in rest if x in heads.LIDS] or list(heads.LIDS)
    for i in ids or heads.WHO:
        for a in faces:
            for b in lids: save(i, a, b)
    heads.table_of(ids or list(heads.WHO))
