"""The four skies: heavy ragged cloud decks with rain curtains, computed once as pictures (numba, processor only).

    venv/bin/python land_sky.py OUT_DIR sun,gust,storm,after [width] [t]

A cloud is a density field made of noise. For every direction the ray walks through the deck; at each step the light that
reaches that point is worked out: the sun (through the cloud above it, several times scattered), the open sky, the bright gap
in the west and the dark land below. Rain hangs under the deck in columns drawn out by the wind.
Picture: u = whole turn from +X towards +Y, v = sqrt(elevation / 90 degrees). Linear RGB, half float.
"""
import math
import os
import sys
import time

import numpy as np
from numba import njit, prange, set_num_threads

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from land_shape import SUN

set_num_threads(int(os.environ.get('THREADS', 96)))
FM = dict(cache=True, fastmath=True, error_model='numpy')


@njit(**FM)
def h3(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 16)) * 2246822519) & 0xffffffff
    return n ^ (n >> 13)


@njit(**FM)
def g3(i, j, k, x, y, z):
    h = h3(i, j, k) & 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if h == 12 or h == 14 else z)
    return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)


@njit(**FM)
def noise(x, y, z):
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    x, y, z = x - i, y - j, z - k
    i, j, k = int(i), int(j), int(k)
    u, v, w = x * x * x * (x * (x * 6 - 15) + 10), y * y * y * (y * (y * 6 - 15) + 10), z * z * z * (z * (z * 6 - 15) + 10)
    a = g3(i, j, k, x, y, z); a += u * (g3(i + 1, j, k, x - 1, y, z) - a)
    b = g3(i, j + 1, k, x, y - 1, z); b += u * (g3(i + 1, j + 1, k, x - 1, y - 1, z) - b)
    c = g3(i, j, k + 1, x, y, z - 1); c += u * (g3(i + 1, j, k + 1, x - 1, y, z - 1) - c)
    d = g3(i, j + 1, k + 1, x, y - 1, z - 1); d += u * (g3(i + 1, j + 1, k + 1, x - 1, y - 1, z - 1) - d)
    a += v * (b - a); c += v * (d - c)
    return a + w * (c - a)


@njit(**FM)
def fbm(x, y, z, o, gain):
    r, a, t = 0., 1., 0.
    for _ in range(o):
        r += a * noise(x, y, z); t += a
        x, y, z = x * 2.03 + 11.7, y * 2.03 - 5.3, z * 2.03 + 3.1
        a *= gain
    return r / t


@njit(**FM)
def billow(x, y, z, o, gain):
    """Round, bulging shapes: folded noise."""
    r, a, t = 0., 1., 0.
    for _ in range(o):
        r += a * (1. - 2.2 * abs(noise(x, y, z))); t += a
        x, y, z = x * 2.11 + 3.7, y * 2.11 + 9.3, z * 2.11 - 7.9
        a *= gain
    return r / t


@njit(**FM)
def sstep(x, a, b):
    t = min(max((x - a) / (b - a), 0.), 1.)
    return t * t * (3 - 2 * t)


@njit(**FM)
def cover(x, y, C):
    """How much cloud stands over a place, 0..1, and how thick it is. C: edge, softness, nx, ny, holes, seed"""
    q = x * C[2] + y * C[3]
    q += 900. * fbm(x / 2600., y / 2600., C[5], 4, .5)
    c = sstep(q, C[0], C[0] + C[1])
    far = x * C[6] + y * C[7] + 1300. * fbm(x / 3000. + 5., y / 3000., C[5] + 2., 3, .5)
    c *= 1. - sstep(far, C[8], C[8] + C[9])
    n = fbm(x / 1500. + 7.1, y / 1500., C[5] + 4.4, 4, .55)
    c *= 1. - C[4] * sstep(n, .02, .30)
    if C[10] > 0. and q < C[0] + C[1]:                                      # fair weather clouds in the clear half, none before the sun
        f = sstep(fbm(x / 1500. - 3.3, y / 1500. + 1.7, C[5] + 13., 4, .5), .16 - C[10], .30 - C[10]) * .55
        f *= 1. - sstep(-x + .3 * abs(y), 1200., 2600.)
        f *= 1. - .9 * sstep(math.sqrt(x * x + y * y), 6000., 16000.)
        c = max(c, f * (1. - sstep(q, C[0], C[0] + C[1])))
    return c


@njit(**FM)
def dens(x, y, z, D, C, det):
    """Cloud density per metre at a point. D: base, thickness, sag of the belly, raggedness, density"""
    if z < D[0] - D[2] * 1.7 or z > D[0] + D[1] * 1.25:
        return 0.
    c = cover(x, y, C)
    if c < .02:
        return 0.
    s = C[5]
    w = 260. * noise(x / 900., y / 900., s + z / 1100.)                     # the wind shears everything a little
    x2, y2 = x + w, y - .7 * w
    fa = 1. / (1. + (x * x + y * y) / 1.5e8)                                # far away the teeth of the belly melt together
    b = .72 * billow(x2 / 2100., y2 / 1300., s + 1.3, 3, .5) + .28 * (.3 + 1.6 * fbm(x2 / 3800., y2 / 2300., s + 2.9, 3, .5))
    base = D[0] - D[2] * (b - .30) * (.5 + .6 * c) * (.25 + .75 * fa)
    base += (1. - c) * D[1] * .40
    top = D[0] + D[1] * (c ** .6) * (.50 + 1.0 * fbm(x2 / 1500., y2 / 1500., s + 8., 3, .5))
    if z > top + 160. or z < base - 330.:
        return 0.
    v = min((z - base) / 150., (top - z) / 220.)
    if det > 0:
        o = 6 if det > 1 else 3
        n = billow(x2 / 420., y2 / 380., z / 300. + s, o, .55)
        if det > 1:
            n = n * .80 + .34 * fbm(x2 / 85., y2 / 85., z / 60., 3, .55)
        v += D[3] * (n - .38) * (.35 + .65 * fa)
    return D[4] * min(max(v, 0.) * 1.6, 1.) * (.25 + .75 * c)


@njit(**FM)
def rain(x, y, z, D, C, Rn):
    """Rain under the deck: columns with a drawn-out lower end. Rn: strength, slant x, slant y, from q, size"""
    if z > D[0] + 120.:
        return 0.
    q = x * C[2] + y * C[3]
    if q < Rn[3]:
        return 0.
    near = sstep(math.sqrt(x * x + y * y), 900., 3200.)                     # close by it falls as real drops
    if near <= 0.:
        return 0.
    h = (D[0] - z)
    lag = h / D[0]
    x2, y2 = x + Rn[1] * h * (.6 + .8 * lag), y + Rn[2] * h * (.6 + .8 * lag)
    s = C[5]
    a = fbm(x2 / Rn[4], y2 / Rn[4], s + 21., 3, .5)
    cell = sstep(a, -.12, .24)
    if cell <= 0:
        return 0.
    st = .78 + 1.1 * fbm(x2 / 620., y2 / 620., s + 31. + z / 9000., 2, .45)
    fade = 1. - .55 * lag * (1 - cell)
    return Rn[0] * near * cell * max(st, .35) * fade * cover(x, y, C) * sstep(q, Rn[3], Rn[3] + 900.)


@njit(**FM)
def hg(c, g):
    return (1 - g * g) / (4 * math.pi * max(1 + g * g - 2 * g * c, 1e-5) ** 1.5)


@njit(parallel=True, **FM)
def render(W, H, S, D, C, Rn, L, sky, out, trans):
    """L rows: sun colour, sky colour (from above), gap colour, gap direction, ground colour, haze colour, far"""
    sx, sy, sz = S
    gx, gy, gz = L[3]
    for j in prange(H):
        el = ((j + .5) / H) ** 2 * math.pi / 2
        ce, se = math.cos(el), math.sin(el)
        for i in range(W):
            az = (i + .5) / W * 2 * math.pi
            dx, dy, dz = ce * math.cos(az), ce * math.sin(az), se
            # round earth: low rays climb out of the deck far away
            R = 6.371e6
            T, r, g, b = 1., 0., 0., 0.
            tmax = min(L[6, 0], (D[0] + D[1] * 1.25) / max(se, 1e-4))
            t = 250.
            jit = (h3(i, j, 77) & 1023) / 1023.
            mu = dx * sx + dy * sy + dz * sz
            mg = dx * gx + dy * gy + dz * gz
            t0 = max((D[0] - D[2] * 1.7 - 200.) / max(se, 1e-4), 250.)
            first = True
            nst = 0
            while t < tmax and T > .008:
                nst += 1
                fine = t > t0 or (dz * t + t * t / (2 * R) > D[0] - D[2] * 1.7 - 200.)
                dt = (12. + t * .0065) if fine else (60. + t * .05)
                if first:
                    t += dt * jit; first = False
                x, y, z = dx * t, dy * t, dz * t + t * t * ce * ce / (2 * R)
                if z > D[0] + D[1] * 1.3:
                    break
                k = dens(x, y, z, D, C, 2 if t < 9000. else 1) if fine else 0.
                q = rain(x, y, z, D, C, Rn)
                e = k + q
                if e > 1e-7 and k <= 1e-7:                                  # rain only: soft light from above, from the gap, from below
                    dt = 34. + .03 * t
                    al = 1. - math.exp(-e * dt)
                    tu = dens(x, y, D[0] + .25 * D[1], D, C, 0) * .4 * D[1] + dens(x, y, D[0] + .6 * D[1], D, C, 0) * .4 * D[1]
                    a = min((D[0] - z) / max(gz, .05), 6000.) + 500.
                    tg = dens(x + gx * a, y + gy * a, z + gz * a, D, C, 0) * 700. + dens(x + gx * a * 1.4, y + gy * a * 1.4, z + gz * a * 1.4, D, C, 0) * 700.
                    up = (1. / (1. + .11 * tu)) * (.35 + .65 / (1. + .11 * tu)) * 1.25
                    pg = .11 / (1. + .10 * tg) + .10 * hg(mg, .6) / (1. + .3 * tg)
                    hz = math.exp(-t * L[6, 1])
                    w = T * al
                    r += w * ((up * L[1, 0] + pg * L[2, 0] + .5 * L[4, 0]) * hz + L[5, 0] * (1 - hz))
                    g += w * ((up * L[1, 1] + pg * L[2, 1] + .5 * L[4, 1]) * hz + L[5, 1] * (1 - hz))
                    b += w * ((up * L[1, 2] + pg * L[2, 2] + .5 * L[4, 2]) * hz + L[5, 2] * (1 - hz))
                    T *= 1. - al
                    t += dt
                    continue
                if e > 1e-7:
                    # light from the sun, through the cloud
                    ts, a, st = 0., 0., 16.
                    for m in range(7):
                        rn = .2 + .6 * (h3(i, j * 7 + m, nst) & 1023) / 1023.; a += st * rn
                        ts += dens(x + sx * a, y + sy * a, z + sz * a, D, C, 1 if m < 4 else 0) * st
                        a += st * (1. - rn); st *= 1.9
                    for m in range(2):                                      # the long way under the deck to its edge
                        a += 1100.
                        ts += dens(x + sx * a, y + sy * a, z + sz * a, D, C, 0) * 1100.
                    tu, a, st = 0., 0., 30.
                    for m in range(6):
                        rn = .2 + .6 * (h3(i, j * 7 + m, nst) & 1023) / 1023.; a += st * rn
                        tu += dens(x, y, z + a, D, C, 1 if m < 2 else 0) * st
                        a += st * (1. - rn); st *= 1.9
                    tg, a, st, tn = 0., 0., 16., 0.
                    for m in range(7):
                        rn = .2 + .6 * (h3(i, j * 7 + m, nst) & 1023) / 1023.; a += st * rn
                        tg += dens(x + gx * a, y + gy * a, z + gz * a, D, C, 1 if m < 4 else 0) * st
                        a += st * (1. - rn); st *= 2.1
                        if m == 3:
                            tn = tg
                    td, a, st = 0., 0., 16.
                    for m in range(4):
                        rn = .2 + .6 * (h3(i, j * 7 + m, nst) & 1023) / 1023.; a += st * rn
                        td += dens(x + .3 * a, y - .2 * a, z - a, D, C, 1) * st
                        a += st * (1. - rn); st *= 2.
                    # near the light: single scattering; deep inside: light seeps through like through milk, 1 / (1 + k tau)
                    ph = .8 * math.exp(-ts) * (.8 * hg(mu, .6) + .2 * hg(mu, -.2)) + .16 * math.exp(-.22 * ts) * (.6 + .4 * mu) / (1. + .10 * ts)
                    pg = .5 * math.exp(-tg) * (.8 * hg(mg, .5) + .2 * hg(mg, -.2)) + .10 * math.exp(-.12 * tg) / (1. + .10 * tg) + .030 * math.exp(-.55 * tn)
                    up = (1. / (1. + .11 * tu)) * (.35 + .65 / (1. + .11 * tu))
                    dn = math.exp(-.75 * td)
                    al = 1. - math.exp(-e * dt)
                    lr = ph * L[0, 0] + up * L[1, 0] + pg * L[2, 0] + dn * L[4, 0]
                    lg = ph * L[0, 1] + up * L[1, 1] + pg * L[2, 1] + dn * L[4, 1]
                    lb = ph * L[0, 2] + up * L[1, 2] + pg * L[2, 2] + dn * L[4, 2]
                    # far away the air itself lies over the cloud
                    hz = math.exp(-t * L[6, 1])
                    w = T * al
                    r += w * (lr * hz + L[5, 0] * (1 - hz)); g += w * (lg * hz + L[5, 1] * (1 - hz)); b += w * (lb * hz + L[5, 2] * (1 - hz))
                    T *= 1. - al
                t += dt
            out[j, i, 0] = r + T * sky[j, i, 0]
            out[j, i, 1] = g + T * sky[j, i, 1]
            out[j, i, 2] = b + T * sky[j, i, 2]
            trans[j, i] = T


def clear_sky(W, H, S, low, high, glow, k=1.):
    """Clear evening sky behind the clouds: blue above, pale at the horizon, warm round the sun, with thin high cirrus."""
    el = ((np.arange(H) + .5) / H) ** 2 * np.pi / 2
    az = (np.arange(W) + .5) / W * 2 * np.pi
    A, E = np.meshgrid(az, el)
    d = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], -1)
    mu = np.clip(d @ S, -1, 1)
    m = 1 / (np.sin(E) + .15 * (np.degrees(E) + 3.885) ** -1.253)
    f = 1 - np.exp(-m * .085)
    f = f[..., None]
    c = np.array(high) * (1 - f) + np.array(low) * f
    c = c * (.80 + .30 * mu[..., None] ** 2)
    a = np.degrees(np.arccos(mu))[..., None]
    c = c + np.array(glow) * (np.exp(-a / 7.) * 2.2 + np.exp(-a / 24.) * .55) * (.35 + .65 * f)
    return (c * k).astype('f4')


#        D: base, thickness, belly, raggedness, density          C: edge, soft, nx, ny, holes, seed
#        Rn: strength, slant x, y, from, cell size               L: sun, sky, gap, gapdir, ground, haze, (far, air)
def state(name, t=0.):
    n = np.array([-.35, .9367])
    gap = np.array([SUN[0], SUN[1], .14])
    warm, pale = (1.00, .78, .54), (.62, .78, 1.0)
    left = (-.95, .31, 3300., 1700., .16)
    P = dict(
        sun=dict(gamma=1.15, D=(820., 1500., 360., .85, .030), C=(500., 1500., n[0], n[1], .22, 8.4) + left, Rn=(.0016, .30, -.20, 1500., 1300.), sun=5.0, sky=.21, gapk=.9, ground=.030, haze=(.085, .108, .140), far=(60000., 1 / 34000.),
                 low=(.40, .35, .30), high=(.070, .145, .310), glow=(.85, .56, .28), sheets=[(.42, 3.2, .5, .02, .42, .55, 7., 160., 3.3, 0.), (1.1, 2.4, 1.9, .10, .30, .8, 1.2, 15., 8.8, .8)], lit=(1.05, .86, .66), dark=(.20, .225, .27)),
        gust=dict(gamma=1.2, D=(740., 1600., 360., .85, .030), C=(-1100., 1500., n[0], n[1], .20, 8.4) + left, Rn=(.0013, .32, -.24, 900., 1700.), sun=5., sky=.20, gapk=.9, ground=.030, haze=(.080, .100, .130), far=(60000., 1 / 30000.),
                  low=(.42, .36, .30), high=(.070, .145, .310), glow=(.85, .56, .28), sheets=[(.42, 3.2, .5, .02, .42, .55, 7., 160., 3.3, 0.), (1.1, 2.4, 1.9, .10, .30, .8, 1.2, 15., 8.8, .8)], lit=(1.05, .86, .66), dark=(.20, .225, .27)),
        storm=dict(gamma=1.9, pivot=1.25, D=(600., 1700., 380., .80, .030), C=(-30000., 1500., n[0], n[1], .0, 58.6, -1., -.25, 2400., 4200., 0.), Rn=(.00050, .30, -.2, -30000., 1500.), sun=2.2, sky=.60, gapk=3.4, ground=.05, haze=(.17, .20, .245), far=(40000., 1 / 16000.),
                   low=(.82, .85, .88), high=(.42, .50, .62), glow=(.55, .46, .34), sheets=[(.9, 2.2, 1.9, -.12, .30, 1., .6, 40., 5.5, 0.)], lit=(.75, .72, .66), dark=(.40, .44, .49)),
        after=dict(gamma=1.2, D=(1000., 1200., 330., .95, .028), C=(-3500., 2600., .50, .866, .42, 9.2, -1., -.16, 1250., 2300., .10), Rn=(.0009, .25, -.2, 2500., 1800.), sun=9., sky=.36, gapk=1.7, ground=.025, haze=(.125, .135, .155), far=(60000., 1 / 34000.),
                   low=(1.0, .685, .18), high=(.085, .165, .320), glow=(2.2, 1.46, .40), sheets=[(.42, 3.4, .5, .0, .42, .40, 7., 160., 3.3, 0.), (.36, 2.2, 1.9, .00, .24, 1.5, .8, 26., 9.4, .6), (.9, 2.6, 1.7, .10, .32, .8, 2., 20., 4.1, .6)], lit=(2.1, 1.60, .70), dark=(.150, .170, .215)))[name]
    L = np.zeros((7, 3))
    L[0] = np.array(warm) * P['sun']
    L[1] = np.array(pale) * P['sky']
    L[2] = np.array((1., .84, .64) if name != 'storm' else (.96, .97, 1.)) * P['gapk']
    L[3] = gap / np.linalg.norm(gap)
    L[4] = np.array((.72, .92, .78)) * P['ground']
    L[5] = P['haze']
    L[6, 0], L[6, 1] = P['far']
    return P, L


@njit(parallel=True, **FM)
def sheet(W, H, S, Q, lit, dark, sky):
    """A flat broken cloud layer painted in perspective. Q: size, stretch, turn, threshold from, to, strength, elevation from, to, seed, only round the sun"""
    sa = math.atan2(S[1], S[0])
    ct, st = math.cos(Q[2]), math.sin(Q[2])
    for j in prange(H):
        el = ((j + .5) / H) ** 2 * math.pi / 2
        ed = math.degrees(el)
        lo = sstep(ed, Q[6], Q[6] * 2.2 + .8) * (1. - sstep(ed, Q[7] * .6, Q[7]))
        if lo < .004:
            continue
        r = 1. / math.tan(min(el + .012, 1.55))
        o = 6 if ed > 14. else 5 if ed > 7. else 4 if ed > 3.5 else 3
        for i in range(W):
            az = (i + .5) / W * 2 * math.pi
            da = math.atan2(math.sin(az - sa), math.cos(az - sa))
            env = lo * ((1. - Q[9]) + Q[9] * math.exp(-(da / 1.15) ** 4))
            if env < .004:
                continue
            x, y = math.cos(az) * r * Q[0], math.sin(az) * r * Q[0]
            u, v = (x * ct + y * st) / Q[1], (-x * st + y * ct)
            w = .55 * noise(u * .7 + 4., v * .7, Q[8] + 2.)
            n = fbm(u + w, v - w, Q[8], o, .54)
            g = Q[0] * .10 * r ** .5
            m = fbm(u + w + (S[0] * ct + S[1] * st) * g / Q[1], v - w + (-S[0] * st + S[1] * ct) * g, Q[8], min(o, 4), .54)
            t = sstep(n, Q[3], Q[4]) * env * Q[5]
            if t < .003:
                continue
            al = 1. - math.exp(-2.6 * t)
            sep = math.degrees(math.acos(min(max(math.cos(el) * math.cos(da) * math.hypot(S[0], S[1]) + math.sin(el) * S[2], -1.), 1.)))
            near = .22 + 1.0 * math.exp(-sep / 16.) + .45 * math.exp(-sep / 50.)
            k = min(max(.5 + 3.5 * (n - m), 0.), 1.) * .6 + .75 * math.exp(-3.2 * t)
            for c in range(3):
                sky[j, i, c] = sky[j, i, c] * (1. - al) + al * (dark[c] * (.7 + .5 * near) + lit[c] * near * k)


def exr(path, a):
    import OpenEXR
    h = {'compression': OpenEXR.DWAA_COMPRESSION, 'type': OpenEXR.scanlineimage}
    with OpenEXR.File(h, {'RGB': OpenEXR.Channel(np.ascontiguousarray(a[::-1].astype(np.float16)))}) as f:   # EXR counts rows from the top
        f.write(path)


def blur(a, W=512, H=128):
    """Small soft copy for the haze: each direction mixed with its neighbours."""
    h, w = a.shape[:2]
    b = a[:h // H * H, :w // W * W].reshape(H, h // H, W, w // W, 3).mean((1, 3))
    for _ in range(10):
        b = (np.roll(b, 1, 1) + 2 * b + np.roll(b, -1, 1)) / 4
    for _ in range(6):
        q = np.concatenate([b[:1], b, b[-1:]])
        b = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    return b


def clean(a, W):
    """Take out the grain that the random first step leaves on the cloud edges: middle value of 5 x 5, then a light blur."""
    from concurrent.futures import ThreadPoolExecutor
    from scipy.ndimage import median_filter
    n, k = 5 if W > 5000 else 3, 16
    p = np.concatenate([a[:, -4:], a, a[:, :4]], 1)
    H = len(p)
    out = np.empty_like(p)

    def part(q):
        i, c = q
        y0, y1 = i * H // k, (i + 1) * H // k
        u, v = max(y0 - 4, 0), min(y1 + 4, H)
        out[y0:y1, :, c] = median_filter(p[u:v, :, c], n)[y0 - u:y1 - u]
    with ThreadPoolExecutor(48) as ex:
        list(ex.map(part, [(i, c) for i in range(k) for c in range(3)]))
    for ax in (0, 1):
        for _ in range(max(1, W // 2730)):
            e = np.concatenate([out[:1], out, out[-1:]]) if ax == 0 else np.concatenate([out[:, :1], out, out[:, -1:]], 1)
            out = (e[:-2] + 2 * e[1:-1] + e[2:]) / 4 if ax == 0 else (e[:, :-2] + 2 * e[:, 1:-1] + e[:, 2:]) / 4
    return out[:, 4:-4]


def show(a, expo=1.):
    """Quick picture for the eye: the wide camera's part of the sky, flat mapping."""
    H, W = a.shape[:2]
    x, y = np.meshgrid(np.linspace(-1, 1, 1280), np.linspace(.62, -.06, 435))
    d = np.stack([x, np.ones_like(x), y], -1)
    az = np.radians(109) - np.arctan(d[..., 0])
    el = np.arctan(d[..., 2] / np.hypot(d[..., 0], 1))
    u = ((az / (2 * np.pi)) % 1 * W).astype(int) % W
    v = (np.sqrt(np.clip(el, 0, None) / (np.pi / 2)) * H).astype(int).clip(0, H - 1)
    c = a[v, u] * expo
    c = c * 1.6 / (1 + c * 1.15)                                        # soft shoulder
    return (np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype('u1')


if __name__ == '__main__':
    from PIL import Image
    out, names = sys.argv[1], sys.argv[2].split(',')
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 8192
    H = W // 4
    for name in names:
        t0 = time.time()
        P, L = state(name)
        sky = clear_sky(W, H, SUN, P['low'], P['high'], P['glow'])
        for Q in P['sheets']:
            sheet(W, H, tuple(SUN), np.array(Q, 'f8'), np.array(P['lit']), np.array(P['dark']), sky)
        a, T = np.zeros((H, W, 3), 'f4'), np.zeros((H, W), 'f4')
        render(W, H, tuple(SUN), np.array(P['D']), np.array(P['C']), np.array(P['Rn']), L, sky, a, T)
        g = P.get('gamma', 1.)
        if g != 1.:                                                         # deeper bellies: contrast round the middle tone of the deck
            m = np.median(a.mean(-1)[H // 4:]) * P.get('pivot', 1.)
            q = np.maximum(a.mean(-1, keepdims=True), 1e-4) / m
            el = np.degrees(((np.arange(H) + .5) / H) ** 2 * np.pi / 2)[:, None, None]
            f = np.where(q < 1., q ** g, q)
            if name == 'storm':                                             # no white holes high up in the storm
                hi = np.where(q > 1.35, 1.35 + (q - 1.35) * .22, q)
                k = np.clip((el - 14.) / 12., 0, 1)
                f = np.where(q < 1., f, q + (hi - q) * k)
            a = a * f / q
        a = clean(a, W)
        exr(f'{out}/dome_{name}.exr', a)
        exr(f'{out}/dome_{name}_low.exr', blur(a))
        Image.fromarray(show(a, 2.2)).save(f'{out}/look_{name}.png')
        el = np.degrees(((np.arange(H) + .5) / H) ** 2 * np.pi / 2)
        g = a.mean(-1)
        print(name, f'{time.time() - t0:.1f}s', 'mean', a.mean().round(3), 'deck az 100 el 20:', g[np.argmin(abs(el - 20)), int(100 / 360 * W)].round(3), 'el 60 behind:', g[np.argmin(abs(el - 60)), int(280 / 360 * W)].round(3), flush=True)
