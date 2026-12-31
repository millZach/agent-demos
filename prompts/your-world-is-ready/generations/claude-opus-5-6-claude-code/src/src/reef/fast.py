"""The heavy sums of the living things, compiled (numba): so that the place can be moved from picture to picture in about a second.
In Blender numba lies in cache/reef/pylib313 (pip install --target, for Blender's own Python 3.13); outside any numba will do."""
import math
import os
import sys

import numpy as np

sys.path.append(os.environ.get("REEF_CACHE", "/root/worlds/cache/reef") + "/pylib313")      # behind Blender's own numpy
import numba as nb

nb.set_num_threads(max(1, min(int(os.environ.get("OMP_NUM_THREADS", "4")), nb.get_num_threads())))
J = dict(fastmath=True, cache=True)


@nb.njit(inline="always", **J)
def st(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ arms
@nb.njit(**J)
def shove(Y, r, rr, free):
    """arms push each other away, one round (Y [8, m, 3])"""
    K, m = Y.shape[:2]
    D = np.zeros_like(Y)
    for i in range(K):
        for j in range(i + 1, K):
            for a in range(m):
                for b in range(m):
                    dx, dy, dz = Y[i, a, 0] - Y[j, b, 0], Y[i, a, 1] - Y[j, b, 1], Y[i, a, 2] - Y[j, b, 2]
                    q = (r[i, a] + r[j, b]) * rr
                    l2 = dx * dx + dy * dy + dz * dz
                    if l2 < q * q:
                        l = math.sqrt(l2) + 1e-6
                        p = (q - l) / l
                        D[i, a, 0] += p * dx; D[i, a, 1] += p * dy; D[i, a, 2] += p * dz
                        D[j, b, 0] -= p * dx; D[j, b, 1] -= p * dy; D[j, b, 2] -= p * dz
    for i in range(K):
        for a in range(m):
            for c in range(3):
                d = D[i, a, c]
                d = -.01 if d < -.01 else .01 if d > .01 else d
                Y[i, a, c] += .35 * free[a] * d


@nb.njit(**J)
def loosen(Y, r, hold, keep, tightest, n):
    """no arm bends tighter than its thickness allows. keep [8, m]: how much of this counts at every place"""
    K, m = Y.shape[:2]
    c2 = np.zeros((m, 3)); w = np.zeros(m); v = np.zeros(m)
    for k in range(K):
        for _ in range(n):
            h = 0.0
            for i in range(m - 1):
                h += math.sqrt((Y[k, i+1, 0] - Y[k, i, 0])**2 + (Y[k, i+1, 1] - Y[k, i, 1])**2 + (Y[k, i+1, 2] - Y[k, i, 2])**2)
            h /= m - 1
            most = 0.0
            for i in range(1, m - 1):
                s = 0.0
                for c in range(3):
                    c2[i, c] = Y[k, i-1, c] - 2 * Y[k, i, c] + Y[k, i+1, c]
                    s += c2[i, c]**2
                q = math.sqrt(s) / (h * h) * r[k, i] * tightest - 1
                w[i] = 0.0 if q < 0 else 1.0 if q > 1 else q
                most = max(most, w[i])
            if most <= 1e-4:
                break
            for _ in range(3):
                v[:] = w
                for i in range(1, m - 1):
                    w[i] = max(v[i], (v[i-1] + v[i+1]) * .48)
            for i in range(1, m - 1):
                f = .46 * w[i] * hold[i] * keep[k, i]
                for c in range(3):
                    Y[k, i, c] += f * c2[i, c]


@nb.njit(**J)
def carry(C, N):
    """directions of the lines C [8, NS, 3] and the side N carried along them without twist"""
    T, O = np.empty_like(C), np.empty_like(C)
    K, n = C.shape[:2]
    for k in range(K):
        v0, v1, v2 = N[k, 0], N[k, 1], N[k, 2]
        for i in range(n):
            a, b = max(i - 1, 0), min(i + 1, n - 1)
            x, y, z = C[k, b, 0] - C[k, a, 0], C[k, b, 1] - C[k, a, 1], C[k, b, 2] - C[k, a, 2]
            l = math.sqrt(x*x + y*y + z*z); x /= l; y /= l; z /= l
            d = v0*x + v1*y + v2*z
            v0 -= d*x; v1 -= d*y; v2 -= d*z
            l = math.sqrt(v0*v0 + v1*v1 + v2*v2); v0 /= l; v1 /= l; v2 /= l
            T[k, i, 0] = x; T[k, i, 1] = y; T[k, i, 2] = z
            O[k, i, 0] = v0; O[k, i, 1] = v1; O[k, i, 2] = v2
    return T, O


@nb.njit(inline="always", **J)
def _taper(t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return (1 - t)**.92 * .95 * (1 + .10 * math.sin(math.pi * t)) + .05


@nb.njit(parallel=True, **J)
def head(V, W, pap, f0, f1, ring, B, D, N, L, R, C, T, A, O, LAG, bx0, bx1, bz0, tb, tX, tZ, H, h, out):
    """the skin of head and arms: every point hangs on up to eight arms (see animal.Pose.arm_map). C, T, A, O [8, NS, 3]: middle line and its frame"""
    NS = C.shape[1]
    nt = len(tb)
    dg = (bx1 - bx0) / (nt - 1)
    for i in nb.prange(len(V)):
        k0 = f0 * (1 + f1 * st(ring, ring + .08, V[i, 0]))
        x, y, z = V[i, 0] + pap[i, 0] * k0, V[i, 1] + pap[i, 1] * k0, V[i, 2] + pap[i, 2] * k0
        ox = oy = oz = 0.0
        for k in range(8):
            wt = W[i, k]
            if wt <= 0:
                continue
            qx, qy, qz = x - B[k, 0], y - B[k, 1], z - B[k, 2]
            e0, e1, e2 = D[k, 1] * N[k, 2] - D[k, 2] * N[k, 1], D[k, 2] * N[k, 0] - D[k, 0] * N[k, 2], D[k, 0] * N[k, 1] - D[k, 1] * N[k, 0]
            s = qx * D[k, 0] + qy * D[k, 1] + qz * D[k, 2]
            b = qx * N[k, 0] + qy * N[k, 1] + qz * N[k, 2]
            a = qx * e0 + qy * e1 + qz * e2
            root = st(.03, -.01, s)
            px = py = pz = 0.0
            if root < 1:
                u = s / L[k]
                u = 0.0 if u < 0 else 1.0 if u > 1 else u
                g = u * (NS - 1)
                j = min(int(g), NS - 2)
                g -= j
                lag = LAG[k, j] * (1 - g) + LAG[k, j+1] * g
                r = R[k] * _taper(u)
                w = lag * st(.05, .22, u)
                thin = 1 - .55 * w * st(.45, .95, u)
                ridge = .62 * r * math.exp(-(abs(a) / (.20 * r))**1.4) * st(.0, -.40, b / r) * (1 - .6 * st(.85, 1, u)) * (1 + .22 * math.sin(s * 47 + k * 1.3)) if w > 0 else 0.0
                edge = st(.80, 1.25, abs(a) / r) * r * (.26 * math.sin(s * 52 + 2.1 * k + (1.0 if a > 0 else -1.0 if a < 0 else 0.0)) + .10 * math.sin(s * 121 + k)) if w > 0 else 0.0
                a_ = a * thin * (1 + .12 * w)
                b_ = (b * (1 - .34 * w) - w * ridge + w * edge) * thin
                over = s if s < 0 else max(s - L[k], 0.0)
                t0, t1, t2 = [T[k, j, c] * (1 - g) + T[k, j+1, c] * g for c in range(3)]
                o0, o1, o2 = [O[k, j, c] * (1 - g) + O[k, j+1, c] * g for c in range(3)]
                n0, n1, n2 = t1 * o2 - t2 * o1, t2 * o0 - t0 * o2, t0 * o1 - t1 * o0
                px = C[k, j, 0] * (1 - g) + C[k, j+1, 0] * g + t0 * over + n0 * a_ + o0 * b_
                py = C[k, j, 1] * (1 - g) + C[k, j+1, 1] * g + t1 * over + n1 * a_ + o1 * b_
                pz = C[k, j, 2] * (1 - g) + C[k, j+1, 2] * g + t2 * over + n2 * a_ + o2 * b_
            if root > 0:                                              # as at rest, only bent down with the crown
                rx, ry, rz = x, y, z                                  # B + D s + E a + N b is the point itself
                if nt > 1 and rx >= bx0:
                    q = min(max((rx - bx0) / dg, 0.0), nt - 1.0001)
                    j = int(q); q -= j
                    bb = tb[j] * (1 - q) + tb[j+1] * q
                    ov = max(rx - bx1, 0.0)
                    cx = tX[j] * (1 - q) + tX[j+1] * q + ov * math.cos(tb[nt-1])
                    cz = tZ[j] * (1 - q) + tZ[j+1] * q - ov * math.sin(tb[nt-1])
                    hh = rz - bz0
                    rx, rz = cx + hh * math.sin(bb), cz + hh * math.cos(bb)
                px = px * (1 - root) + rx * root; py = py * (1 - root) + ry * root; pz = pz * (1 - root) + rz * root
            ox += wt * px; oy += wt * py; oz += wt * pz
        for c in range(3):
            out[i, c] = ox * H[c, 0] + oy * H[c, 1] + oz * H[c, 2] + h[c]


@nb.njit(parallel=True, **J)
def arm_points(K, S, L, R, C, T, O, LAG, H, h, out):
    """suckers: S [n, 3] = length along the arm, sideways, towards the suckers"""
    NS = C.shape[1]
    for i in nb.prange(len(S)):
        k, s, a, b = K[i], S[i, 0], S[i, 1], S[i, 2]
        u = min(max(s / L[k], 0.0), 1.0)
        g = u * (NS - 1); j = min(int(g), NS - 2); g -= j
        lag = LAG[k, j] * (1 - g) + LAG[k, j+1] * g
        r = R[k] * _taper(u)
        w = lag * st(.05, .22, u)
        thin = 1 - .55 * w * st(.45, .95, u)
        ridge = .62 * r * math.exp(-(abs(a) / (.20 * r))**1.4) * st(.0, -.40, b / r) * (1 - .6 * st(.85, 1, u)) * (1 + .22 * math.sin(s * 47 + k * 1.3)) if w > 0 else 0.0
        edge = st(.80, 1.25, abs(a) / r) * r * (.26 * math.sin(s * 52 + 2.1 * k + (1.0 if a > 0 else -1.0 if a < 0 else 0.0)) + .10 * math.sin(s * 121 + k)) if w > 0 else 0.0
        a_ = a * thin * (1 + .12 * w); b_ = (b * (1 - .34 * w) - w * ridge + w * edge) * thin
        over = s if s < 0 else max(s - L[k], 0.0)
        t0, t1, t2 = [T[k, j, c] * (1 - g) + T[k, j+1, c] * g for c in range(3)]
        o0, o1, o2 = [O[k, j, c] * (1 - g) + O[k, j+1, c] * g for c in range(3)]
        n0, n1, n2 = t1 * o2 - t2 * o1, t2 * o0 - t0 * o2, t0 * o1 - t1 * o0
        px = C[k, j, 0] * (1 - g) + C[k, j+1, 0] * g + t0 * over + n0 * a_ + o0 * b_
        py = C[k, j, 1] * (1 - g) + C[k, j+1, 1] * g + t1 * over + n1 * a_ + o1 * b_
        pz = C[k, j, 2] * (1 - g) + C[k, j+1, 2] * g + t2 * over + n2 * a_ + o2 * b_
        for c in range(3):
            out[i, c] = px * H[c, 0] + py * H[c, 1] + pz * H[c, 2] + h[c]


# ------------------------------------------------------------------------------------------------ the measure of the skin (animal.stretched)
class Measure:
    """what of animal.stretched() does not change: the triangles at rest, and which of them meet at every point"""

    def __init__(self, V, F):
        T = F if F.shape[1] == 3 else np.concatenate([F[:, :3], F[:, [0, 2, 3]]])
        self.T = T.astype(np.int32)
        V = np.asarray(V, float)
        a, b, c = T.T
        e1, e2 = V[b] - V[a], V[c] - V[a]
        l = np.maximum(np.linalg.norm(e1, axis=1), 1e-9); t1 = e1 / l[:, None]
        n = np.cross(e1, e2); A = np.linalg.norm(n, axis=1); ok = A > 1e-12
        n = n / np.maximum(A, 1e-12)[:, None]
        t2 = np.cross(n, t1)
        u, v = np.einsum("ij,ij->i", e2, t1), np.maximum(np.einsum("ij,ij->i", e2, t2), 1e-9)
        self.G = np.c_[t1, t2, n, 1 / l, u, 1 / v, np.where(ok, A, 0)].astype(np.float32)
        o = np.argsort(T.ravel(), kind="stable")
        self.adj = (o // 3).astype(np.int32)
        self.start = np.r_[0, np.cumsum(np.bincount(T.ravel(), minlength=len(V)))].astype(np.int64)
        self.m = np.empty((len(T), 7), np.float32)

    def __call__(self, X, step=1):
        a, b = np.empty((len(self.start) - 1, 4), np.float32), np.empty((len(self.start) - 1, 4), np.float32)
        _measure(self.T, self.G, np.asarray(X, np.float32), self.m, self.adj, self.start, a, b)
        return a, b


@nb.njit(parallel=True, **J)
def _measure(T, G, X, M, adj, start, out0, out1):
    for i in nb.prange(len(T)):
        a, b, c = T[i, 0], T[i, 1], T[i, 2]
        il, u, iv = G[i, 9], G[i, 10], G[i, 11]
        p = q = r = 0.0
        for k in range(3):
            j1 = (X[b, k] - X[a, k]) * il
            j2 = (X[c, k] - X[a, k] - j1 * u) * iv
            p += j1 * j1; q += j1 * j2; r += j2 * j2
        ar = math.sqrt(max(p * r - q * q, 0.0))
        M[i, 3] = min(max(ar, .1), 8.0)
        z = 0
        for (g, h) in ((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)):
            m = p * G[i, g] * G[i, h] + q * (G[i, g] * G[i, 3+h] + G[i, 3+g] * G[i, h]) + r * G[i, 3+g] * G[i, 3+h] + G[i, 6+g] * G[i, 6+h]
            M[i, z if z < 3 else z + 1] = min(max(m, -16.0), 16.0)
            z += 1
    for i in nb.prange(len(out0)):
        w = 0.0; s0 = s1 = s2 = s3 = s4 = s5 = s6 = 0.0
        for e in range(start[i], start[i+1]):
            t = adj[e]; A = G[t, 12]
            w += A
            s0 += A * M[t, 0]; s1 += A * M[t, 1]; s2 += A * M[t, 2]; s3 += A * M[t, 3]; s4 += A * M[t, 4]; s5 += A * M[t, 5]; s6 += A * M[t, 6]
        if w <= 1e-15:
            s0 = s1 = s2 = s3 = 1.0; s4 = s5 = s6 = 0.0; w = 1.0
        out0[i, 0] = s0 / w; out0[i, 1] = s1 / w; out0[i, 2] = s2 / w; out0[i, 3] = s3 / w
        out1[i, 0] = s4 / w; out1[i, 1] = s5 / w; out1[i, 2] = s6 / w; out1[i, 3] = 1.0


# ------------------------------------------------------------------------------------------------ mantle with its fin (animal.Pose.mantle)
@nb.njit(parallel=True, **J)
def mantle(V, aux, pap, raise_, t, stretch, breath, ph0, sx, sP, sd, sZ, ML, H, h, out):
    n = len(sx)
    for i in nb.prange(len(V)):
        q, w = aux[i, 0], aux[i, 2]
        sg = 1.0 if V[i, 1] > 0 else -1.0 if V[i, 1] < 0 else 0.0
        x, y, z = V[i, 0] + pap[i, 0] * raise_, V[i, 1] + pap[i, 1] * raise_, V[i, 2] + pap[i, 2] * raise_
        br = 1 + breath * math.sin(min(max(q, 0.0), 1.0) * math.pi)
        y *= br; z *= br
        ph = 2 * math.pi * x / .335 - ph0 + (.9 if sg > 0 else 0.0)
        amp = (.0340 + .0025 * math.sin(q * 11 + sg * 1.3)) * st(-.01, .13, q) * (1 - .30 * st(.90, 1, q)) * (1 + .15 * stretch)
        a = max(w, 0.0)**1.25 * amp
        z += a * (math.sin(ph) + .12 * math.sin(2.3 * ph + 1.1)) + .004 * w * w + .004 * w * math.sin(x / .031 + 3 * math.sin(x * 14)) * w
        x0 = x
        x += a * .35 * math.cos(ph)
        y -= sg * w * .010 * (1 - math.cos(2 * ph)) * .5
        g = min(max(x / sx[1], 0.0), n - 1.001)
        j = int(g); g -= j
        ov = x - min(max(x, 0.0), ML)
        d0, d1, d2 = [sd[j, c] * (1 - g) + sd[j+1, c] * g for c in range(3)]
        z0, z1, z2 = [sZ[j, c] * (1 - g) + sZ[j+1, c] * g for c in range(3)]
        y0, y1, y2 = d1 * z2 - d2 * z1, d2 * z0 - d0 * z2, d0 * z1 - d1 * z0
        px = sP[j, 0] * (1 - g) + sP[j+1, 0] * g + d0 * ov + y0 * y + z0 * z
        py = sP[j, 1] * (1 - g) + sP[j+1, 1] * g + d1 * ov + y1 * y + z1 * z
        pz = sP[j, 2] * (1 - g) + sP[j+1, 2] * g + d2 * ov + y2 * y + z2 * z
        for c in range(3):
            out[i, c] = px * H[c, 0] + py * H[c, 1] + pz * H[c, 2] + h[c]


# ------------------------------------------------------------------------------------------------ patterns of the skin (skin.patterns + skin.finish)
@nb.njit(parallel=True, **J)
def paint(x, y, xi, nz, dark_, white_, fin_, t, clip, PAL, order, edges, front, s_shut, out):
    """out [n, 5]: brown, orange, yellow, white, violet"""
    h, wd = clip.shape[:2]
    last = len(order) - 1
    for i in nb.prange(len(x)):
        X, Y = x[i], y[i]
        n0, n1, n2, spot, net, n5, n6 = nz[i, 0], nz[i, 1], nz[i, 2], nz[i, 3], nz[i, 4], nz[i, 5], nz[i, 6]
        # 1. the picture it looks at
        wx = .05 * math.sin(Y * 9 + .7 * t) + .05 * n0
        wy = .05 * math.sin(X * 7 - .5 * t) + .05 * n1
        u, v = .60 - X * .80 + wx + .035 * t, .64 - Y * 1.25 + wy
        u = (1 - abs(u % 2 - 1)) * (wd - 1.001); v = (1 - abs(v % 2 - 1)) * (h - 1.001)
        a, b = int(u), int(v); f, g = u - a, v - b
        c0, c1, c2 = [clip[b, a, c]*(1-f)*(1-g) + clip[b, a+1, c]*f*(1-g) + clip[b+1, a, c]*(1-f)*g + clip[b+1, a+1, c]*f*g for c in range(3)]
        lum = .25 * c0 + .6 * c1 + .15 * c2
        l = lum / (lum + .075) + .10 * n2 + .07 * n1
        sat = 1 - min(c0, c1, c2) / max(c0, c1, c2, 1e-5)
        l += .16 * math.sin(X * 11 + 1.1 * t + 2 * math.sin(Y * 9 - .6 * t)) * math.sin(Y * 14 + .5 * t + 1.7 * n0)
        dark = 1 - st(.26, .54, l); lamp = st(.60, .80, l); mid = st(.26, .48, l) * (1 - lamp)
        A0, A1, A2, A3, A4 = .05 + .72 * dark, .07 + .20 * dark + .46 * mid * (.4 + .6 * sat), .34 + .42 * mid + .06 * lamp, .52 * lamp + .16 * mid, 0.0
        # 2. sand with pale stripes
        zebra = math.sin(X * 2 * math.pi / .115 + 2.6 * n0 + 1.6 * math.sin(Y * 13))
        pale = st(.25, .8, zebra + .5 * n1); mott = st(-.35, .55, n1 + .6 * n2)
        B0, B1, B2, B3, B4 = .10 + .30 * mott * (1 - pale), .12 + .20 * (1 - pale) * mott, .30 + .16 * n2, .10 + .62 * pale, 0.0
        # 3. bands of every colour
        p = (front - xi[i] + .045 * n0 + .018 * math.sin(Y * 21) + .022 * n1 + .020 * n2) / .165
        K0, K1, K2, K3, K4 = B0, B1, B2, B3, B4
        if p > 0 and p < edges[len(edges)-1]:
            k = 0
            while k < last and p >= edges[k+1]:
                k += 1
            fr = (p - edges[k]) / (edges[k+1] - edges[k])
            e = st(.72, 1.0, fr); q = order[k]; ld = st(0, .22, p)
            un = .22 * (mott * (1 - pale) - .45)
            if k < last:
                z = order[k+1]; Q0, Q1, Q2, Q3, Q4 = PAL[z, 0], PAL[z, 1], PAL[z, 2], PAL[z, 3], PAL[z, 4]
            else:
                Q0, Q1, Q2, Q3, Q4 = B0, B1, B2, B3, B4
            K0 = B0 * (1 - ld) + ld * (PAL[q, 0] * (1 - e) + Q0 * e + un)
            K1 = B1 * (1 - ld) + ld * (PAL[q, 1] * (1 - e) + Q1 * e + .5 * un)
            K2 = B2 * (1 - ld) + ld * (PAL[q, 2] * (1 - e) + Q2 * e)
            K3 = B3 * (1 - ld) + ld * (PAL[q, 3] * (1 - e) + Q3 * e - .8 * un)
            K4 = B4 * (1 - ld) + ld * (PAL[q, 4] * (1 - e) + Q4 * e)
        s = s_shut
        R0, R1, R2, R3, R4 = A0 * (1 - s) + K0 * s, A1 * (1 - s) + K1 * s, A2 * (1 - s) + K2 * s, A3 * (1 - s) + K3 * s, A4 * (1 - s) + K4 * s
        out[i, 4] = R4
        # finish: life of its own
        ex = white_[i]; dk = dark_[i] - (.15 * fin_[i] if R0 > .3 else 0.0)
        ps = st(.30, .14, spot) * st(.35, .75, n6)
        R0 = R0 * (1 - .75 * ps) + .16 * st(.10, .02, net) * (1 - ps) + .10 * n2 + .07 * n5 + dk
        R1 = R1 * (1 - .5 * ps) + .10 * n1 + .05 * n5
        R2 = R2 + .10 * n1
        R3 = R3 + .35 * ps + ex
        z = 1 - min(max(ex, 0.0), .9)
        out[i, 0] = min(max(R0 * z, 0.0), 1.0); out[i, 1] = min(max(R1 * z, 0.0), 1.0); out[i, 2] = min(max(R2 * z, 0.0), 1.0)
        out[i, 3] = min(max(R3, -1.0), 1.0)


# ------------------------------------------------------------------------------------------------ blades of the kelp (things.kelp)
@nb.njit(parallel=True, **J)
def blades(foot, d, L, W, droop, ph, twist, t, nl, nw, out):
    """every blade: a line from its float, bent by its weight, with a slow wave that runs outwards; a ruffled strip along it. out [n * nl * nw, 3]"""
    for b in nb.prange(len(foot)):
        ln = np.empty((nl, 3))
        for i in range(nl):
            q = i / (nl - 1)
            a = 2 * math.pi * t / 3.1
            for c in range(3):
                ln[i, c] = foot[b, c] + d[b, c] * .044 + L[b] * (q * d[b, c] + q * q * droop[b, c] * .55)
            ln[i, 1] += math.sin(q * 5.5 - a + ph[b]) * .030 * q
            ln[i, 2] += math.cos(q * 4.4 - a + ph[b]) * .030 * q
        for i in range(nl):
            q = i / (nl - 1)
            u, v = max(i - 1, 0), min(i + 1, nl - 1)
            x, y, z = ln[v, 0] - ln[u, 0], ln[v, 1] - ln[u, 1], ln[v, 2] - ln[u, 2]
            l = math.sqrt(x*x + y*y + z*z); x /= l; y /= l; z /= l
            ax, ay = y, -x                                            # square to the line and level
            l = max(math.sqrt(ax*ax + ay*ay), 1e-6); ax /= l; ay /= l
            nx, ny, nz = ay * z, -ax * z, ax * y - ay * x             # a x T
            tw = ph[b] + 1.6 * q * twist[b]
            co, si = math.cos(tw), math.sin(tw)
            Ax, Ay, Az = ax * co + nx * si, ay * co + ny * si, nz * si
            Bx, By, Bz = Ay * z - Az * y, Az * x - Ax * z, Ax * y - Ay * x
            w = W[b] * min(q * 9, 1.0)**.7 * max(1 - q**2.6, 0.0)**.8 * (1 + .12 * math.sin(q * 37 + ph[b])) + .0015
            for j in range(nw):
                v_ = -1 + 2 * j / (nw - 1)
                sg = 1.0 if v_ > 1e-9 else -1.0 if v_ < -1e-9 else 0.0
                r = (.20 * W[b] + .004) * math.sin(q * L[b] / .021 + ph[b] + 1.3 * sg) * abs(v_)**2.2 + .10 * W[b] * v_ * v_ + .0011 * math.sin(q * L[b] / .0065 + v_ * 2) * (1 - v_ * v_)
                k = (b * nl + i) * nw + j
                out[k, 0] = ln[i, 0] + Ax * w * v_ + Bx * r
                out[k, 1] = ln[i, 1] + Ay * w * v_ + By * r
                out[k, 2] = ln[i, 2] + Az * w * v_ + Bz * r


# ------------------------------------------------------------------------------------------------ the school (fish.points)
@nb.njit(parallel=True, **J)
def school(V, p, f, y, z, L, high, am, beat, curve, out):
    m = len(V)
    for i in nb.prange(len(p)):
        for k in range(m):
            x = V[k, 0]
            bk = max(.02 - x, 0.0) / .52                              # the front half is stiff, the swing grows behind the back fin
            fr = max(.15 - x, 0.0)
            w = V[k, 1] + am[i] * bk * bk * math.sin(beat[i] - x * 3.2) + curve[i] * fr * fr
            h = V[k, 2] * high[i]
            for c in range(3):
                out[i * m + k, c] = p[i, c] + L[i] * (x * f[i, c] + w * y[i, c] + h * z[i, c])


@nb.njit(parallel=True, **J)
def crowd(P, F, keep, near, out):
    """for every sample of time and every fish: how it is pushed by the fish that are nearer than near (along the body the distance counts less). returns the largest overlap"""
    n, m = P.shape[:2]
    top = np.zeros(n)
    for t in nb.prange(n):
        for i in range(m):
            sx = sy = sz = 0.0
            if keep[i]:
                for j in range(m):
                    if j == i or not keep[j]:
                        continue
                    dx, dy, dz = P[t, i, 0] - P[t, j, 0], P[t, i, 1] - P[t, j, 1], P[t, i, 2] - P[t, j, 2]
                    if dx*dx + dy*dy + dz*dz > near * near * 5:
                        continue
                    a = (dx * F[t, i, 0] + dy * F[t, i, 1] + dz * F[t, i, 2]) * (1 - 5/11)
                    dx -= a * F[t, i, 0]; dy -= a * F[t, i, 1]; dz -= a * F[t, i, 2]
                    l = math.sqrt(dx*dx + dy*dy + dz*dz) + 1e-6
                    if l < near:
                        q = (near - l) / l
                        top[t] = max(top[t], near - l)
                        sx += q * dx; sy += q * dy; sz += 1.5 * q * dz
            out[t, i, 0] = min(max(sx, -.03), .03) * .6; out[t, i, 1] = min(max(sy, -.03), .03) * .6; out[t, i, 2] = min(max(sz, -.03), .03) * .6
    return top.max()
