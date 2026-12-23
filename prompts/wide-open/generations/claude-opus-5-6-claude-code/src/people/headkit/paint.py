"""Skin maps, painted from the 3D place of every texel (so nothing stretches). numpy + numba, no Blender.
relief (16 bit): R = pores, fine lines, lips; G = lines of a smile; B = lines of raised brows. .5 = level, 1 unit = 2 mm.
colour (8 bit sRGB), mask (8 bit): R = shine (roughness), G = wet or oily, B = blood (redness under the skin that lets light through)."""
import math
import numpy as np
from numba import njit, prange
import shape, muscles
from shape import EX, LIPZ, LIPY, W_, HU, HL


# ---------------------------------------------------------------- the flat map: round the head, with more room for the face
def uv(P):
    t = np.arctan2(P[:, 0], P[:, 1] + 60) / np.pi; u = .5 + .5 * np.sign(t) * (1.75 * np.abs(t) - .75 * t ** 2); z = P[:, 2]
    v = np.interp(z, [-210, -118, 72, 125], [0, .14, .93, 1]); return u, v


def corners(P, f):
    """uv for every corner of every quad; those that cross the back of the head go on past 1"""
    u, v = uv(P); U = u[f]; U = np.where((U.max(1) - U.min(1))[:, None] > .5, np.where(U < .5, U + 1, U), U); return np.stack([U, v[f]], -1)


@njit
def raster(UV, tri, V, A, n, out, att, zb):
    for t in range(len(tri)):
        a, b, c = tri[t]; x0, y0 = UV[t, 0]; x1, y1 = UV[t, 1]; x2, y2 = UV[t, 2]; x0 *= n; x1 *= n; x2 *= n; y0 *= n; y1 *= n; y2 *= n; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9:
            continue
        for j in range(max(0, int(math.floor(min(y0, y1, y2) - 1))), min(n - 1, int(math.ceil(max(y0, y1, y2) + 1))) + 1):
            for i in range(max(0, int(math.floor(min(x0, x1, x2) - 1))), int(math.ceil(max(x0, x1, x2) + 1)) + 1):
                px, py = i + .5, j + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d; w0 = 1 - w1 - w2
                if w0 < -.35 or w1 < -.35 or w2 < -.35:
                    continue
                k = i % n; q0 = V[a, 0] * w0 + V[b, 0] * w1 + V[c, 0] * w2; q1 = V[a, 1] * w0 + V[b, 1] * w1 + V[c, 1] * w2; q2 = V[a, 2] * w0 + V[b, 2] * w1 + V[c, 2] * w2; r = math.sqrt(q0 * q0 + (q1 + 60) ** 2) - 3.0 * max(0.0, -w0, -w1, -w2)
                if r > zb[j, k]:
                    zb[j, k] = r; out[j, k, 0] = q0; out[j, k, 1] = q1; out[j, k, 2] = q2
                    for m in range(A.shape[1]):
                        att[j, k, m] = A[a, m] * w0 + A[b, m] * w1 + A[c, m] * w2


@njit(fastmath=True)
def h3(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return ((h ^ (h >> 16)) & 0xFFFFFF) / 0x1000000


@njit(fastmath=True)
def vn(x, y, z, s):
    i, j, k = math.floor(x), math.floor(y), math.floor(z); u, v, w = x - i, y - j, z - k; i, j, k = int(i), int(j), int(k); u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); o = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                o += (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w) * h3(i + a, j + b, k + c, s)
    return o * 2 - 1


@njit(fastmath=True)
def fb(x, y, z, s, o):
    a, t = 1.0, 0.0
    for q in range(o):
        t += a * vn(x, y, z, s + q); a *= .5; x *= 2.03; y *= 2.03; z *= 2.03
    return t


@njit(fastmath=True)
def cells(x, y, z, s):
    """distance to the nearest and second nearest point of a scattered grid, and a number for the nearest"""
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); d1 = d2 = 9.0; n = 0.0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                I, J, K = i + a, j + b, k + c; dx = I + h3(I, J, K, s) - x; dy = J + h3(I, J, K, s + 1) - y; dz = K + h3(I, J, K, s + 2) - z; d = dx * dx + dy * dy + dz * dz
                if d < d1:
                    d2 = d1; d1 = d; n = h3(I, J, K, s + 3)
                elif d < d2:
                    d2 = d
    return math.sqrt(d1), math.sqrt(d2), n


@njit(inline="always")
def g1(a, s):
    return math.exp(-(a / s) ** 2)


@njit(inline="always")
def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


@njit(inline="always")
def valley(d, w):
    """a skin line: narrow bottom, soft raised shoulders"""
    return -math.exp(-(d / w) ** 2) + .45 * math.exp(-((abs(d) - 2.3 * w) / (1.5 * w)) ** 2)


@njit(parallel=True)
def paint(P, B, a, k, freck, relief, colour, mask):
    """P: places (symmetric space, but x keeps its sign), B: hairline and brow values, k: numbers for this person"""
    H = P.shape[0]; W = P.shape[1]; L = a[LIPZ]; old, sun, tone0, tone1, tone2, frk, chap, lip0, lip1, lip2, pink, shave, spots = k
    for j in prange(H):
        for i in range(W):
            x, y, z = P[j, i]
            if y < -900:
                continue
            ax = abs(x); sg = 1.0 if x > 0 else -1.0; zc, gu, gl, ub, lb, yl = shape.mouth(ax, a); zu, zl, u = shape.lids(ax, a); q = min(1.0, ax / a[W_])
            scalp, brow = B[j, i, 0], B[j, i, 1]; w1 = fb(x * .05, y * .05, z * .05, 11, 3); w2 = fb(x * .22, y * .22, z * .22, 21, 3); w3 = fb(x * .9, y * .9, z * .9, 31, 3)
            # ---- where are we
            on = 1.0 if y > -6 else 0.0; edge = w2 * .35 + w3 * .25
            lipm = 0.0
            if ax < a[W_] + 1.5 and y > yl - 11 and z < ub + 3 and z > lb - 3:
                lipm = ss(-.55, .55, ub + edge - z) * ss(-.7, .7, z - lb - edge) * ss(a[W_] + 1.0, a[W_] - 1.5, ax)
            inner = lipm * ss(yl - 1.5, yl - 5.5, y) if lipm > 0 else 0.0; yb = yl - 8.2 - .9 * max(0.0, ax - a[W_]) - .9 * max(0.0, L - 6 - z) - .35 * max(0.0, z - L - 7); deep = ss(yb + 2.6, yb + .6, y) if (ax < 30 and abs(z - L) < 17 and y > yl - 60) else 0.0          # not on the nape
            nose = g1(x, 15.0) * ss(-56, -46, z) * ss(6, -8, z) * ss(18, 27, y); tip = math.exp(-((x / 13) ** 2 + ((y - 34) / 13) ** 2 + ((z + 40) / 10) ** 2)); wing = math.exp(-(((ax - 15.5) / 5) ** 2 + ((y - 19) / 8) ** 2 + ((z + 42) / 8) ** 2))
            cheek = math.exp(-(((ax - 36) / 17) ** 2 + ((z + 27) / 15) ** 2)) * on; fore = ss(20, 34, z) * ss(-25, 5, y); chin = math.exp(-((x / 17) ** 2 + ((z + 97) / 12) ** 2)) * on
            under = math.exp(-(((ax - 27) / 13) ** 2 + ((z + 11.5) / 5.5) ** 2)) * on; r = math.sqrt((ax - EX) ** 2 + y * y + z * z); lid = ss(16.5, 14.4, r) * on; margin = 0.0
            if r < 16 and y > -3:
                e = min(abs(z - zu), abs(z - zl)); margin = ss(1.5, .3, e) * ss(14.6, 13.6, r); margin = max(margin, ss(13.45, 12.9, r))
            inc = math.exp(-(((ax - 17.6) / 3.0) ** 2 + ((z + 1.7) / 2.6) ** 2)) * on * ss(11.5, 8.5, y); ear = ss(66, 69, ax) * ss(-60, -66, y) * ss(-112, -104, y) * ss(-48, -40, z) * ss(32, 26, z)
            nost = 0.0
            if z < -40 and z > -60 and ax < 14 and y > 12:
                nost = ss(-46.5, -43.5, z + a[shape.NL]) * math.exp(-(((ax - 7.2) / 4.0) ** 2 + ((y - 24) / 7.5) ** 2))
            under_jaw = ss(-98, -112, z)
            # ---- relief, in mm
            s = 1 / .62 / (1 + .35 * (cheek + fore)); d1, d2, n = cells(x * s + .25 * w3, y * s, z * s * .82, 41); net = min(1.0, (d2 - d1) * 1.6); h = .020 * (net - .7) * (1 - .8 * lipm)
            s *= .42; e1, e2, n2 = cells(x * s + .2 * w2, y * s, z * s * .8, 45); h += .022 * (min(1.0, (e2 - e1) * 2.0) - .8) * (1 - lipm) * (.6 + .7 * old)
            pore = .35 * cheek * ss(48, 22, ax) + .95 * max(tip, wing) + .85 * nose + .42 * fore * ss(50, 15, ax) + .55 * chin; pore = min(1.0, pore) * (1 - lipm) * (1 - lid) * (1 - under)
            s = 1 / (1.25 - .30 * max(tip, nose)); c1, c2, n = cells(x * s, y * s, z * s * (.80 if cheek > .3 else 1.0), 51); rad = .12 + .17 * n; hole = math.exp(-(c1 / rad) ** 2) * (1.0 if n > .22 else 0.0); h -= .17 * pore * hole * (.7 + .5 * old)
            h += .030 * w3 * (1 - .5 * lipm) + .05 * w2 * (.4 + .5 * old)
            c1, c2, n = cells(x * .33, y * .33, z * .33, 61); h += .05 * math.exp(-(c1 / .16) ** 2) * (1 if n > .62 else 0) * (1 - lipm) * (cheek + fore + chin)                           # tiny bumps
            # lids and the skin under the eye: fine lines that run along the eye
            c = z + 4.0 + .020 * (ax - EX) ** 2 * (1 if z < 0 else -1) + .12 * (ax - EX) * (1 if z < 0 else 0); l = fb(ax * .10 + 5 * sg, c * 1.35 + .5 * w2, 0.0, 71, 3); h -= (.035 + .055 * old) * max(under, .8 * lid * (1 - margin)) * ss(.05, .75, abs(l) * -1.0 + .8)
            # lips: upright furrows, dry flakes
            if lipm > .01:
                v = ax * (1 + .10 * abs(z - zc) / 8) * 1.0; f1 = fb(v * .95 + .35 * w3, (z - zc) * .10 * (1 if z > zc else -1) + 3 * sg, 5.0, 81, 2); f2 = fb(v * 2.3 + .3 * w3, (z - zc) * .22 + 9 * sg, 2.0, 85, 2); fur = -.115 * (1 - ss(0.0, .30, abs(f1))) - .05 * (1 - ss(0.0, .35, abs(f2)))
                c1, c2, n = cells(x * 1.1 + .4 * w3, y * 1.1, z * .8, 91); fl = chap * (n - .5) * .055 * ss(.03, .22, c2 - c1) + chap * -.045 * ss(.12, .0, c2 - c1) * (1 if n > .35 else 0); h += lipm * (1 - inner) * (fur + fl)
            # lines that are always there
            old2 = old
            wa = fb(ax * .06 + 7 * sg, z * .02, 1.0, 95, 2)
            for m in range(4):
                zf = 33.0 + 10.5 * m + 2.2 * math.cos(ax * .075) * (1 if m % 2 else .5) + 2.6 * wa * (1 + .3 * m); st = ss(44, 26, ax) * on * (.8 + .3 * h3(m, 3, 5, 7)) * (.55 + .45 * ss(-.5, .4, fb(ax * .07 + 11 * m, sg * 3.0, 0.0, 97, 2))); vv = valley(z - zf, .75) * st
                h += .055 * old2 * vv; relief[j, i, 2] += .34 * vv
            X, Z = ax - 42.5, z + .5; ph = math.atan2(Z, X); rr = math.sqrt(X * X + Z * Z)
            if ax > 41 and y > -32 and rr < 40:
                st = ss(3.5, 9.0, rr) * ss(29 + 6 * old, 13, rr)
                for m in range(5):
                    an = (.72, .30, -.10, -.50, -.92)[m] + .06 * h3(m, 1, int(sg) + 2, 3) - .010 * (rr - 8) * (1 if m > 1 else -.6) + .05 * math.sin(rr * .35 + m); vv = valley((ph - an) * max(rr, 4.0), .52 + .012 * rr) * st * (1.0, .9, 1.0, .85, .6)[m]
                    h += .06 * old2 * vv; relief[j, i, 1] += .40 * vv
            for m in range(3):                                                                                                                                       # under the eye, bunched by the cheek
                c = z + 11.2 + 2.9 * m - .0125 * (ax - 33) ** 2 * (1 - .15 * m) - .05 * (ax - 33); st = ss(18, 26, ax) * ss(52, 44, ax) * on; vv = valley(c + .5 * w2, .55) * st; relief[j, i, 1] += (.30, .24, .15)[m] * vv; h += .045 * old2 * vv
            for m in range(2):                                                                                                                                       # sides of the nose
                c = (z + 6 + 5 * m) - .9 * (ax - 9) * 1.0; vv = valley(c, .6) * math.exp(-(((ax - 10.5) / 4) ** 2 + ((z + 5) / 9) ** 2)) * on; relief[j, i, 1] += .20 * vv
            deepo = ss(.75, 1.25, old)
            if deepo > 0 and on > 0:                                                                                                                                 # a long life of laughing: arcs across the cheek, short lines round the lips, hanging folds beside the chin
                X2, Z2 = ax - (a[W_] - 4), z - L - 2; r2 = math.sqrt(X2 * X2 + Z2 * Z2); an2 = math.atan2(Z2, X2)
                for m in range(4):
                    c = r2 - (13.5 + 6.2 * m + 1.4 * m * math.sin(an2 * 2 + m) + .8 * w2); st = ss(-1.15, -.45, an2) * ss(1.35, .55, an2) * (1.0, .9, .75, .55)[m]; vv = valley(c, .85) * st; relief[j, i, 1] += .46 * vv * deepo; h += .12 * vv * deepo
                c = ax - 27 - .22 * (z - L) * -1.0; h += .10 * deepo * valley(c + .6 * w2, 1.1) * ss(L - 2, L - 8, z) * ss(L - 34, L - 20, z)
                vv = valley(math.sin(ax * .95 + .7 * w2) * 1.6, .55) * ss(ub + 1, ub + 3, z) * ss(ub + 13, ub + 7, z) * ss(20, 14, ax) * ss(2.5, 5.0, ax); h += .10 * deepo * vv
                c = z + 14.5 + .10 * (ax - 30) - .012 * (ax - 30) ** 2; h += .34 * deepo * valley(c + .5 * w2, 1.3) * ss(17, 24, ax) * ss(48, 40, ax)                       # bag under the eye
            for m in range(4):                                                                                                                                       # neck rings
                c = z + 126 + 13.0 * m + .14 * y + 2.5 * w1; h += (.05 + .10 * old) * valley(c, .9) * ss(-112, -118, z) * ss(-75, -45, y)
            relief[j, i, 0] = h
            # ---- colour: light that comes back, linear
            lum = 1.0 + .06 * w1 + .06 * w2 + .075 * w3 + .05 * fb(x * 2.6, y * 2.6, z * 2.6, 141, 2); R, G, Bl = tone0 * lum, tone1 * lum, tone2 * lum; red = 0.0
            red += .50 * tip + .42 * wing + .40 * cheek * (1 + .5 * w2) + .28 * chin * (1 + .6 * w2) + .55 * margin + .34 * lid + .60 * ear * (.6 + .4 * ss(-20, -30, z)) + .10 * nose + .30 * (w2 * w2) + .16 * max(0.0, w1) + .22 * w3 * (cheek + tip + .4); red += .22 * math.exp(-((ax - a[W_] - 1) / 4) ** 2 - ((z - L) / 4) ** 2) * on
            c1, c2, n = cells(x * .12, y * .12, z * .12, 111); red += .30 * math.exp(-(c1 / .13) ** 2) * (1 if n > .72 else 0) * (cheek + chin + .6 * fore) * (1 - lipm)                       # a blemish here and there
            red *= .8 + .25 * sun; R *= 1 - .07 * red; G *= 1 - .40 * red; Bl *= 1 - .40 * red
            yel = .22 * fore + .10 * ss(60, 45, ax) * ss(-40, -60, z); Bl *= 1 - .22 * yel
            sh = .20 * under + .22 * lid * (1 - margin) * ss(-2, 6, z) + .08 * math.exp(-(((ax - 15) / 5) ** 2 + ((z + 6) / 7) ** 2)) * on + .10 * under_jaw; R *= 1 - .42 * sh; G *= 1 - .52 * sh; Bl *= 1 - .40 * sh                    # darker round the eyes
            pg = .10 * fb(x * .03, y * .03, z * .03, 131, 2) + .10 * sun * max(0.0, w1); R *= 1 - .5 * max(0.0, pg); G *= 1 - .75 * max(0.0, pg); Bl *= 1 - .9 * max(0.0, pg)
            f = min(1.0, freck[j, i]) * frk * (1 - lipm) * (1 - .6 * lid); R *= 1 - .36 * f; G *= 1 - .55 * f; Bl *= 1 - .64 * f
            R *= 1 - .20 * pore * hole; G *= 1 - .34 * pore * hole; Bl *= 1 - .36 * pore * hole; v = .07 * (net - .75); R *= 1 + v; G *= 1 + v; Bl *= 1 + v
            f = brow * .38 + scalp * .50; R *= 1 - f * .80; G *= 1 - f * .84; Bl *= 1 - f * .82                                                                        # hair roots under the skin
            if lipm > 0:
                e = .5 + .5 * ss(3.5, .0, min(abs(z - ub), abs(z - lb))); vv = 1 + .10 * w2 + .10 * w3 + (.06 if z < zc else -.10); lr, lg, lb_ = lip0 * vv, lip1 * vv, lip2 * vv; lr = lr * (1 - .10 * e) + tone0 * .10 * e; lg = lg * (1 - .3 * e) + tone1 * .3 * e; lb_ = lb_ * (1 - .3 * e) + tone2 * .3 * e
                c1, c2, n = cells(x * 1.1 + .4 * w3, y * 1.1, z * .8, 91); pale = chap * .30 * (1 - inner) * (ss(.55, .95, n) + .5 * ss(.10, .0, c2 - c1)); lr, lg, lb_ = lr * (1 - pale) + (.2 + .8 * pink) * .62 * pale, lg * (1 - pale) + (.2 + .8 * pink) * .40 * pale, lb_ * (1 - pale) + (.2 + .8 * pink) * .33 * pale
                lr, lg, lb_ = lr * (1 - inner) + pink * .225 * inner, lg * (1 - inner) + pink * .084 * inner, lb_ * (1 - inner) + pink * .073 * inner; m = lipm * (.86 if old < .5 else .72); R = R * (1 - m) + lr * m; G = G * (1 - m) + lg * m; Bl = Bl * (1 - m) + lb_ * m
            m = max(deep, 0.0); R = R * (1 - m) + .34 * m; G = G * (1 - m) + .070 * m; Bl = Bl * (1 - m) + .065 * m
            m = max(.8 * margin, inc); R = R * (1 - m) + pink * .62 * m; G = G * (1 - m) + pink * .27 * m; Bl = Bl * (1 - m) + pink * .235 * m
            if shave > 0:
                m = shave * ss(-38, -52, z + .22 * ax) * ss(-62, -30, y) * ss(-132, -112, z) * (1 - lipm) * (.8 + .4 * w3); R *= 1 - .75 * m; G *= 1 - .62 * m; Bl *= 1 - .50 * m
            if spots > 0:
                cs1, cs2, cn = cells(x * .16 + .25 * w2, y * .16, z * .16, 161); m = spots * .30 * math.exp(-(cs1 / (.10 + .16 * cn)) ** 2) * (1 if cn > .45 else 0) * min(1.0, 1.3 * math.exp(-(((ax - 50) / 16) ** 2 + ((z - 8) / 26) ** 2)) + .8 * cheek) * (1 - lipm) * (1 - scalp); R *= 1 - .35 * m; G *= 1 - .45 * m; Bl *= 1 - .50 * m
            m = nost; R = R * (1 - m) + .16 * m; G = G * (1 - m) + .045 * m; Bl = Bl * (1 - m) + .035 * m
            colour[j, i, 0] = R; colour[j, i, 1] = G; colour[j, i, 2] = Bl
            # ---- shine
            oil = min(1.0, .75 * max(tip, nose) + .55 * wing + .45 * fore * ss(40, 5, ax) + .35 * chin + .30 * cheek * ss(-22, -12, z)); ro = .54 - .16 * oil + .08 * w2 + .09 * w3 + .12 * pore * hole; ro = ro * (1 - lipm) + lipm * (.46 + .10 * w3 + .12 * chap * w2); wet = max(max(inner, deep), max(margin, inc))
            ro = ro * (1 - wet) + .13 * wet; mask[j, i, 0] = min(1.0, max(.05, ro)); mask[j, i, 1] = max(wet, .30 * oil); mask[j, i, 2] = min(1.0, .25 + .6 * max(lipm, max(wing, tip)) + .3 * lid) * (1 - ss(64, 70, ax) * ss(-56, -64, y) * ss(-114, -106, y) * ss(-50, -42, z) * ss(36, 28, z))


def freckles(P, seed, n, size, spread):
    """soft brown spots: thick over nose and cheeks, a few elsewhere. Returns strength per texel"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); ok = P[..., 1] > -30; idx = np.argwhere(ok); pick = idx[r.integers(0, len(idx), 60000)]; Q = P[pick[:, 0], pick[:, 1]]; ax = np.abs(Q[:, 0]); w = np.exp(-((ax - 20) / 26) ** 2 - ((Q[:, 2] + 20) / 17) ** 2) + spread * (np.exp(-((Q[:, 2] - 40) / 25) ** 2) + .6 * np.exp(-((Q[:, 2] + 60) / 35) ** 2)) * (ax < 60)
    w *= (.4 + r.random(len(Q))); Q = Q[r.random(len(Q)) < w / w.max()][:n]; n = len(Q); R = size * r.lognormal(0, .42, n); S = r.uniform(.12, .9, n) ** 1.3; T = cKDTree(Q); out = np.zeros(P.shape[:2], np.float32); q = P[ok]
    for a in range(0, len(q), 2000000):
        d, i = T.query(q[a:a + 2000000], k=2, distance_upper_bound=4.0, workers=4); s = np.zeros(len(d))
        for c in range(2):
            m = np.isfinite(d[:, c]); wob = 1 + .13 * np.sin(q[a:a + 2000000][m, 0] * 5.1 + i[m, c]) * np.sin(q[a:a + 2000000][m, 2] * 4.3 + 2 * i[m, c]); s[m] += S[i[m, c]] * np.exp(-(1.25 * d[m, c] * wob / R[i[m, c]]) ** 2.6)
        out[tuple(idx[a:a + 2000000].T)] = s
    return out


def maps(who, h, V, sym, f, hairline, brow, n=4096):
    """returns relief (n, n, 3) uint16, colour and mask uint8, all with row 0 at the TOP"""
    import cv2, time
    t0 = time.time(); q = corners(sym, f); tri = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); UV = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); P = np.full((n, n, 3), -999., np.float32); B = np.zeros((n, n, 2), np.float32); zb = np.zeros((n, n), np.float32)
    raster(UV, tri, sym.astype("f4"), np.stack([hairline, brow], 1).astype("f4"), n, P, B, zb); t1 = time.time()
    old = who == "stranger"; F = freckles(P, 5 if not old else 6, 640 if not old else 1500, .58 if not old else .8, .16 if not old else .6); t2 = time.time()
    k = (.12, .15, .475, .245, .142, .85, .75) if not old else (1.0, 1.0, .520, .275, .172, .75, .6)
    R, C, M = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 3), np.float32), np.zeros((n, n, 3), np.float32); paint(P.astype("f8"), B, h.a, k, F, R, C, M); hole = zb <= 0; C[hole] = k[2:5]; M[hole] = (.5, 0, .3)
    C = np.clip(C, 0, 1); C = np.where(C < .0031308, C * 12.92, 1.055 * C ** (1 / 2.4) - .055); print(f"maps {who}: place {t1 - t0:.0f} s, freckles {t2 - t1:.0f} s, paint {time.time() - t2:.0f} s", flush=True)
    return (np.clip(R / 2 + .5, 0, 1) * 65535 + .5).astype(np.uint16)[::-1], (C * 255 + .5).astype(np.uint8)[::-1], (M * 255 + .5).astype(np.uint8)[::-1]
