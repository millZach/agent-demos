"""Trunk: the aluminium foil of September 2021. Thin sheets around the foot of the tree: loose over the clefts, close to the bark at the top edge, lying out on the ground at the bottom; creases from flat facets in several sizes."""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
import trunk_field as F
from trunk_field import rn, ss, gn, vor, njit, prange, TAU
YEAR = 2021.72
KIND = os.environ.get("FOIL2021", "new")          # "new" = single stiff sheets (src/trunk_foil2.py, foil_2021.npz): on since 24 Dec; FOIL2021=old in front of the command shows the first version
# top edge read off the photograph (compass, height above the foot of the tree)
TOP = np.array([(108., 1.72), (115., 1.75), (124., 1.76), (132., 1.80), (137., 1.90), (140., 2.06), (143., 2.16), (146., 2.27), (150., 2.20), (154., 2.10), (158., 1.94), (161., 1.74), (165., 1.80), (170., 1.93), (177., 2.05), (183., 2.10), (187., 2.12), (189., 1.92), (193., 1.55), (200., 1.38), (208., 1.15), (216., 0.98), (224., 0.92), (234., 1.10)])


@njit(cache=True)
def vert(cx, cy, s): return cx + .82 * (rn(cx, cy, s) - .5), cy + .82 * (rn(cx, cy, s + 1) - .5), rn(cx, cy, s + 2)


@njit(cache=True)
def facet(x, y, s):
    """a sheet folded into flat triangles of random size and height (0..1): neighbours meet in a sharp crease"""
    ix = int(math.floor(x)); iy = int(math.floor(y))
    for k in range(9):
        cx = ix + (0, -1, 1, 0, 0, -1, 1, -1, 1)[k]; cy = iy + (0, 0, 0, -1, 1, -1, -1, 1, 1)[k]
        A = vert(cx, cy, s); B = vert(cx + 1, cy, s); C = vert(cx + 1, cy + 1, s); D = vert(cx, cy + 1, s)
        ac = (C[0] - A[0]) * (D[1] - A[1]) - (C[1] - A[1]) * (D[0] - A[0]) > 0 and (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) > 0
        bd = (B[0] - A[0]) * (D[1] - A[1]) - (B[1] - A[1]) * (D[0] - A[0]) > 0 and (C[0] - B[0]) * (D[1] - B[1]) - (C[1] - B[1]) * (D[0] - B[0]) > 0
        first = ac if not bd else (True if ac and rn(cx, cy, s + 3) < .5 else False)
        for t in range(2):
            if first: a, b, c = (A, B, C) if t == 0 else (A, C, D)
            else: a, b, c = (A, B, D) if t == 0 else (B, C, D)
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-9: continue
            u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
            if u >= -1e-7 and v >= -1e-7 and u + v <= 1.0000002: return a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
    return .5


@njit(cache=True)
def tri(x): x = x - math.floor(x); return 1. - abs(2. * x - 1.)


@njit(cache=True)
def folds(x, y, a, per, seed):
    """long pulled folds along the direction (-cos a, sin a), seen from outside: a > 0 rises to the right. They start, run a metre or two and die out"""
    t = x * math.sin(a) + y * math.cos(a); l = -x * math.cos(a) + y * math.sin(a); u = l / 34. + .5; t += .10 * per * 4 * gn(u, 26, t / .9, seed); k = t / per + .45 * gn(u, 20, t / (3. * per), seed + 1); q = k - math.floor(k); c = .34 + .32 * rn(int(math.floor(k)), 3, seed + 2)
    e = q / c if q < c else (1. - q) / (1. - c); return (e ** 1.15 - .4) * ss(-.10, .42, gn(u, 24, t / (1.6 * per), seed + 3))


@njit(parallel=True, cache=True)
def creases(S, V, H, AZ, out, edge):
    """S metres around, V metres up the sheet, H length of the sheet above the ground here, AZ compass degrees -> displacement in metres. Wide lengths of 1.2 m with large calm faces, long sharp creases, fine crinkle only in places"""
    nr, nc = S.shape
    for j in prange(nr):
        for i in range(nc):
            x = S[j, i]; y = V[j, i]; u = x / 34.; top = H[j, i] - y; az = AZ[i]
            # sheets of about 2.4 x 1.2 metres laid over each other, their edges lean like the long folds
            yl = y - .22 * x
            e, cid, qx, qy = vor(u + .0010 * gn(u, 30, y / .8, 507), 13, yl / 1.25 + .35 + .015 * gn(u, 50, y / .4, 509), 501); pan = cid & 1023; band = (cid >> 10) & 1023; sd = 700 + (cid >> 20); r1 = rn(int(pan), int(band), 505)
            held = .40 + .60 * ss(0., .055, e); calm = ss(.25, .60, r1) * ss(-.45, .05, gn(u, 20, y / .9, 563) + .25)
            wx = x + .030 * gn(u, 60, y / .5, 502); wy = y + .030 * gn(u, 50, y / .5, 503)
            an = -.35 + .7 * rn(int(pan), int(band), 504); ca = math.cos(an); sa = math.sin(an); px = wx * ca + wy * sa; py = -wx * sa + wy * ca
            cr = ss(.05, .55, gn(u, 19, y / .8, 560) + .45 * gn(u, 50, y / .35, 561)) * (1. - .75 * calm)                       # crushed only in places
            mid = (.62 + .38 * ss(-.25, .35, gn(u, 24, y / .8, 562))) * (1. - .55 * calm)
            h = .060 * gn(u, 18, y / 1.1, 505) * held + .235 * held * (facet(px / .47, py / .70, sd) - .5) + .135 * mid * held * (facet(px / .19 + 5., py / .27, sd + 30) - .5)
            h += .0200 * (.14 + .86 * cr) * (facet(wx / .075, wy / .092, sd + 60) - .5) + .0050 * (.14 + .86 * cr) * (facet(wx / .029 + 9., wy / .033, sd + 90) - .5)
            # long folds, as on the photograph: over the root on the left and in the middle they rise to the right, on the right side they run down to the right
            wl = ss(182., 192., az); wr = ss(150., 141., az); wm = max(0., 1. - wl - wr); f = 0.; g = 0.
            if wl > 0.: f += wl * folds(x, y, .62, .30, 540); g += wl * folds(x, y, .55, .085, 550)
            if wm > 0.: f += wm * folds(x, y, .30, .27, 541); g += wm * folds(x, y, .36, .080, 551)
            if wr > 0.: f += wr * folds(x, y, -.75, .29, 542); g += wr * folds(x, y, -.68, .085, 552)
            lg = ss(.0, .45, gn(u, 15, y / 1.0, 564)); h += held * (.034 * f * lg + .0075 * g * lg * (1. - .45 * calm))
            # it is stapled along the top edge: short pleats run down from there
            h = h * (.45 + .55 * ss(0., .45, top)) + .026 * (tri(x / .37 + .55 * gn(u, 40, 0., 570)) - .4) * math.exp(-max(top, 0.) / .20)
            h += .026 * (rn(int(pan), int(band), 506) - .5)          # the sheets lap over each other
            h += (.050 * (facet(wx / .13 + 3., wy / .19, 801) - .5) + .020 * (facet(wx / .052, wy / .075, 811) - .5)) * math.exp(-abs(y) / .17)      # crushed where it was trodden down at the ground
            out[j, i] = h; edge[j, i] = math.exp(-(e / .022) ** 2)


@njit(cache=True)
def tent(env, zc, g, top, foot):
    """per column: straight lines from the top edge to the foot, held off by whatever sticks out"""
    nz, nc = env.shape; out = env.copy()
    for i in range(nc):
        zs = [g[i]]; rs = [foot[i]]
        for j in range(nz):
            if zc[j] > g[i] + .05 and zc[j] < top[i]:
                while len(zs) > 1 and (rs[-1] - rs[-2]) * (zc[j] - zs[-2]) <= (env[j, i] - rs[-2]) * (zs[-1] - zs[-2]): zs.pop(); rs.pop()
                zs.append(zc[j]); rs.append(env[j, i])
        k = 0
        for j in range(nz):
            if zc[j] <= g[i]: out[j, i] = foot[i]; continue
            if zc[j] >= zs[-1]: continue
            while zs[k + 1] < zc[j]: k += 1
            t = rs[k] + (rs[k + 1] - rs[k]) * (zc[j] - zs[k]) / (zs[k + 1] - zs[k]); out[j, i] = env[j, i] + .80 * max(t - env[j, i], 0.)
    return out


ss_ = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def shape(step=.006, look_az=161., year=YEAR, threads=8, up=1., out_=1.):
    """points of the foil: rows from the outer edge on the ground up to the top edge"""
    import ground
    t = time.time(); G = F.ground_ring(year)
    zc = np.arange(-1.4, 3.6, .04); Tc = np.radians(np.arange(0, 360, .4)); P, *_ = F.surface(year, Tc, zc, .03, G, threads); r = np.hypot(P[:, 0], P[:, 1]).reshape(len(zc), len(Tc))
    def widen(a, m):
        o = a.copy()
        for s in range(1, m + 1): lift = .10 * (s / m) ** 2; o = np.maximum(o, np.maximum(np.roll(a, s, 1), np.roll(a, -s, 1)) - lift)
        return o

    def soft(a, n, m):
        kx = np.exp(-np.linspace(-2, 2, 2 * n + 1) ** 2); kx /= kx.sum(); b = np.pad(a, ((0, 0), (n, n)), "wrap"); b = np.apply_along_axis(lambda q: np.convolve(q, kx, "valid"), 1, b); ky = np.exp(-np.linspace(-2, 2, 2 * m + 1) ** 2); ky /= ky.sum(); b = np.pad(b, ((m, m), (0, 0)), "edge"); return np.apply_along_axis(lambda q: np.convolve(q, ky, "valid"), 0, b)
    env = soft(widen(r, 14), 7, 4); near = soft(widen(r, 5), 3, 2)
    for j in range(len(zc) - 2, -1, -1): env[j] = np.maximum(env[j], env[j + 1] + .0055)                # it hangs: never tucked in under a toe
    gc = np.interp(np.degrees(Tc), np.arange(361), np.r_[G, G[:1]]); ref = np.mean([env[np.clip(((gc + d + 1.4) / .04).astype(int), 0, len(zc) - 1), np.arange(len(Tc))] for d in (.15, .4, .7, 1.1)], 0); a_ = np.r_[Tc, TAU]; r_ = np.r_[ref, ref[:1]]
    ds = np.hypot((r_[1:] + r_[:-1]) / 2 * np.diff(a_), np.diff(r_)); d_ = np.abs((np.degrees(Tc) - look_az + 180) % 360 - 180); w_ = np.where(d_ < 102, 1., .13); c_ = np.r_[0, np.cumsum(ds * w_)]; nc = int(c_[-1] / step); T = np.interp(np.arange(nc) / nc * c_[-1], c_, a_); SL = np.interp(T, a_, np.r_[0, np.cumsum(ds)]); az = np.degrees(T) % 360
    g = np.interp(az, np.arange(361), np.r_[G, G[:1]])
    rg = np.random.default_rng(3); k = lambda n, s: np.sum([np.sin(T * f + rg.uniform(0, 6.28)) / f ** .5 for f in rg.integers(5, 60, n)], 0) * s
    top = g + 2.25 + k(9, .16); w = np.clip(np.minimum(az - 108, 234 - az) / 6, 0, 1); top = top * (1 - w) + np.interp(az, TOP[:, 0], TOP[:, 1]) * w; fine = np.interp(np.degrees(T), np.linspace(0, 360, 1500), np.repeat(rg.normal(0, .016, 300), 5) * .5 + np.interp(np.arange(1500), np.arange(0, 1500, 7), rg.normal(0, .014, 215))); top = top + fine; top = g + .06 + (top - g - .06) * up
    # the trunk under it, measured on a coarse net, then widened to a sheet that spans the gaps
    def pick(a, zz):
        j = np.clip((zz - zc[0]) / .04, 0, len(zc) - 1.001); i = np.broadcast_to((T / TAU % 1) * len(Tc), zz.shape); j0 = j.astype(int); i0 = i.astype(int) % len(Tc); fj, fi = j - j0, i - np.floor(i); i1 = (i0 + 1) % len(Tc)
        return (a[j0, i0] * (1 - fi) + a[j0, i1] * fi) * (1 - fj) + (a[j0 + 1, i0] * (1 - fi) + a[j0 + 1, i1] * fi) * fj
    # the sheet is pulled tight from its top edge over the roots to the ground: outer hull of the profile under it
    topc = np.interp(np.degrees(Tc) + 360 * (np.degrees(Tc) < np.degrees(T[0])), np.r_[np.degrees(T), np.degrees(T[0]) + 360], np.r_[top, top[:1]]); rise = np.linspace(.04, 1.1, 28); gc_ = gc.copy()
    crew = ss_(136., 147., np.degrees(Tc)) * (1 - ss_(181., 191., np.degrees(Tc)))                                         # here it stands almost upright, as on the photograph
    for _ in range(4):                                                                               # where it touches the ground: further out the slope lies lower
        footc = .10 + np.array([np.max(np.interp(gc_[i] + rise, zc, env[:, i]) + .62 * rise) for i in range(len(Tc))]); ft2 = .09 + np.array([np.max(np.interp(gc_[i] + rise[:14], zc, env[:, i])) for i in range(len(Tc))]); footc = footc * (1 - crew) + ft2 * crew; footc = soft(np.stack([footc] * 3), 6, 1)[1]; rg_ = np.array([np.interp(gc_[i] + .1, zc, env[:, i]) for i in range(len(Tc))]) - .30; footc = rg_ + (footc - rg_) * min(1., out_ + 1e-3); gc_ = ground.height(np.sin(Tc) * footc, np.cos(Tc) * footc)
    g = np.interp(az, np.r_[np.degrees(Tc), 360.], np.r_[gc_, gc_[:1]])
    hull = tent(env, zc, gc_, topc, footc)
    for i in np.nonzero(crew > 0)[0]:                                                                  # metres behind its own foot at heights above the ground; from 1.9 m on it leans back to the bark
        hh = zc - gc_[i]; tb = topc[i] - gc_[i]; back = max(footc[i] - float(np.interp(topc[i], zc, near[:, i])), .72); off = np.interp(hh, [0, .3, 1.0, 1.5, min(1.9, tb - .30), tb], [0, .08, .33, .54, .76, back]) * (1 + .13 * np.sin(np.radians(i * .4) * 23.) + .10 * np.sin(np.radians(i * .4) * 41. + 2.)); hull[:, i] = np.where(hh > 0, np.maximum(hull[:, i], hull[:, i] * (1 - crew[i]) + (footc[i] - off) * crew[i]), hull[:, i])
    h2 = soft(hull, 6, 6); hull = soft(hull, 6, 2); hull = hull + (h2 - hull) * crew[None] * np.clip((zc[:, None] - gc_[None] - .5) / .5, 0, 1)
    # path of the sheet: q = metres along it from the foot, negative = lying on the ground
    re = np.random.default_rng(31); kn = np.cumsum(re.exponential(.34, 400) + .07); kn = kn[kn < SL[-1] - .2]; kind = re.random(len(kn)); far = np.where(kind < .42, re.uniform(.03, .07, len(kn)), np.where(kind < .80, re.uniform(.09, .20, len(kn)), re.uniform(.24, .46, len(kn)))); ext = np.interp(SL, kn, far) + .012 * np.interp(SL, np.arange(0, SL[-1] + .1, .045), re.normal(0, 1, len(np.arange(0, SL[-1] + .1, .045)))); ext = np.clip(ext, .02, .6) * max(out_, .02)
    under = np.interp(SL, kn, np.where(kind < .62, 1., 0.) * re.uniform(.5, 1., len(kn))); double = np.interp(SL, kn, (np.roll(kind, 3) > .62) * re.uniform(.5, 1., len(kn))); nup = int(3.1 / step); nout = int(.55 / (step * 1.6)); rows = nup + nout
    q = np.concatenate([np.linspace(-1, 0, nout, endpoint=False), np.linspace(0, 1, nup)])[:, None]; H = top - g
    zz = np.where(q < 0, g, g + .02 + np.maximum(q, 0) * (H - .02)); near_top = np.clip((q - .84) / .16, 0, 1) ** 1.5
    base = pick(hull, zz) * (1 - near_top) + pick(near, zz) * near_top + .055 * (1 - near_top) + .018 * near_top
    rv = base + .06 * np.clip(1 - np.maximum(zz - g, 0) / .30, 0, 1) ** 2 * (q >= 0); base = base + .022 * np.clip(1 - np.maximum(zz - g, 0) / .30, 0, 1) ** 2 * (q >= 0)
    flare = np.interp(SL, kn, .10 + .15 * np.roll(kind, 9)); foot = pick(hull, np.broadcast_to(g + .02, (1, nc)))[0] + .055 + .022 + flare; ext = np.maximum(ext - .5 * flare, .03 * max(out_, .02))
    rr = np.where(q < 0, foot + (-q) * ext, base)
    # round the bend at the ground
    b = np.clip(1 - np.maximum(zz - g, 0) / (.16 + .9 * flare), 0, 1) ** 2.1; rr = np.where(q >= 0, rr * (1 - b) + np.maximum(rr, foot) * b, rr)      # it runs out in a slope, not in an upright rim
    zb = np.where(q < 0, g, zz); dr, dz = np.gradient(rr, axis=0), np.gradient(zb, axis=0); dl = np.hypot(dr, dz) + 1e-9
    fv = foot - flare + .078; bv = np.clip(1 - np.maximum(q, 0) / .10, 0, 1); rv = np.where(q < 0, fv + (-q) * ext, rv * (1 - bv ** 2) + np.maximum(rv, fv) * bv ** 2); V = np.cumsum(np.hypot(np.gradient(rv, axis=0), dz) + 1e-9, 0); V = V - V[nout]     # the creases keep the places they had at 19:04: the crew's hands lie on them
    S = np.broadcast_to(SL, V.shape).copy(); out = np.empty(V.shape); edge = np.empty(V.shape); creases(S, V, np.broadcast_to(V[-1:], V.shape).copy(), az, out, edge)
    def blur(a, n):                                                                                  # a crease in foil is a few millimetres wide, not a step of the net
        for _ in range(n):
            for ax in (0, 1): a = np.swapaxes(a, 0, ax); b = a.copy(); b[1:-1] = .25 * a[:-2] + .5 * a[1:-1] + .25 * a[2:]; a = np.swapaxes(b, 0, ax)
        return a
    out = blur(out, 1); soft_ = blur(out, max(1, int(5 * (.006 / step) ** 2))); m_ = np.clip(blur(edge, 3) * 1.6, 0, 1); out = out + (soft_ - out) * m_
    k9 = np.hanning(2 * int(.10 / step) + 3); k9 /= k9.sum(); m9 = len(k9) // 2; sm = lambda a: np.apply_along_axis(lambda v: np.convolve(np.pad(v, m9, "edge"), k9, "valid"), 0, a); nr_, nz_ = sm(dz / dl), sm(-dr / dl)
    onground = np.clip(-q, 0, 1) ** .3 * (q < 0); x, y = np.sin(T) * rr, np.cos(T) * rr; gz = ground.height(x, y)
    rr = rr + out * nr_ * (1 - .45 * onground)
    # never through the bark: measure the real bark where the sheet is
    up = rows - nup; Z2 = zz[up:]; Pn, *_ = F.surface(year, np.radians(np.arange(0, 360, .16)), np.arange(-1.4, 3.6, .02), .013, G, threads); rn_ = np.hypot(Pn[:, 0], Pn[:, 1]).reshape(-1, 2250)
    m = np.maximum.reduce([rn_, np.roll(rn_, 1, 1), np.roll(rn_, -1, 1)]); m[1:-1] = np.maximum.reduce([m[1:-1], m[2:], m[:-2]])
    m = blur(m, 2); j = np.clip((Z2 + 1.4) / .02, 0, m.shape[0] - 1.001); i = np.broadcast_to((T / TAU % 1) * 2250, Z2.shape); j0 = j.astype(int); i0 = i.astype(int) % 2250; i1 = (i0 + 1) % 2250; fj, fi = j - j0, i - np.floor(i); bark = (m[j0, i0] * (1 - fi) + m[j0, i1] * fi) * (1 - fj) + (m[j0 + 1, i0] * (1 - fi) + m[j0 + 1, i1] * fi) * fj + .012
    a = rr[up:]; d = a - bark; rr[up:] = bark + np.where(d > .02, d, .02 * np.exp(np.clip((d - .02) / .02, -6, 0)))                    # soft limit
    lift = np.clip(ext / .22, .10, 1.); low_ = .075 * lift * np.exp(-np.maximum(zz - np.where(q < 0, zz, gz), 0) / .13)                                # near the ground it lies on its own folds
    zf = np.where(q < 0, gz + .008 + lift * (np.maximum(out * 1.6 + .040, 0.) * np.clip((1 + q) / .45, .10, 1) + .05 * np.clip(1 + q, 0, 1) ** 3), zz + out * nz_ * (1 - near_top) + low_); lo = ground.height(np.sin(T) * rr, np.cos(T) * rr) + .006; oq = np.clip(-q, 0, 1); zf = zf + (q < 0) * double * (.045 * np.exp(-((oq - .62) / .22) ** 2) + .012 * (oq > .7)); zf = np.maximum(zf, lo); zf = zf - (q < 0) * under * (.115 * oq ** 1.1)
    P = np.stack([np.sin(T) * rr, np.cos(T) * rr, zf], -1).reshape(-1, 3).astype(np.float32); dirt = np.clip(1 - np.maximum(V, 0) / .30, 0, 1) + 1.1 * np.clip(-q, 0, 1) ** .7 * np.ones_like(V); UV = np.stack([S, V, dirt], -1).reshape(-1, 3).astype(np.float32)
    print(f"foil {rows} x {nc} = {rows * nc * 2 / 1e6:.2f} M triangles, {time.time() - t:.1f} s", flush=True); return rows, nc, P, UV


def material():
    import trunk
    n = trunk.N("trunk_foil"); uv = n("Attribute", attribute_name="trunk_foil_uv").outputs["Vector"]; sx = n("SeparateXYZ", {0: uv}).outputs
    f = n("TexNoise", {"Vector": uv, "Scale": 6., "Detail": 6.}).outputs[0]; g = n("TexNoise", {"Vector": n("Mapping", {"Vector": uv, "Scale": (2, 900, 0)}).outputs[0], "Scale": 1., "Detail": 2.}).outputs[0]; v = n("TexVoronoi", {"Vector": uv, "Scale": 210., "Randomness": 1.}, feature="F1").outputs["Distance"]
    dirt = n.math("MULTIPLY", n.math("MULTIPLY_ADD", f, 2.6, -.75, True), sx[2]); big = n("TexNoise", {"Vector": uv, "Scale": 1.7, "Detail": 2.}).outputs[0]; r = n.math("ADD", n("MapRange", {0: big, 1: .455, 2: .485, 3: .075, 4: .27}, clamp=True).outputs[0], n.math("MULTIPLY", f, .07)); r = n.math("ADD", r, n.math("MULTIPLY", dirt, .4)); c = n.mix(n.math("MULTIPLY", dirt, .8, None, True), (.90, .895, .885, 1), (.21, .125, .082, 1)); met = n.math("SUBTRACT", 1., n.math("MULTIPLY", dirt, .7), None, True)
    b = n("Bump", {"Height": n.math("ADD", n.math("MULTIPLY", v, .55), n.math("MULTIPLY", g, .10)), "Distance": .0012, "Strength": .5}).outputs[0]
    p = n("BsdfPrincipled", {"Base Color": c, "Metallic": met, "Roughness": r, "Normal": b}); n("OutputMaterial", {0: p.outputs[0]}); return n.m


def build(step=.006, look_az=161., up=1., spread=1.):
    """up = how far the sheets have been pulled up, 0 = lying on the ground, 1 = as in the photograph; spread = how far they have been laid out on the ground, 0..1"""
    if KIND == "new": import trunk_foil2; return trunk_foil2.film(up, spread)
    import trunk
    rows, nc, P, UV = shape(step, look_az, up=up, out_=spread); return trunk.grid("trunk_foil", rows, nc, P, {"trunk_foil_uv": ("FLOAT_VECTOR", "vector", UV)}, True, material(), "trunk_foil")


if __name__ == "__main__": shape(.03)
