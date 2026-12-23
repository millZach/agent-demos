"""The props themselves. Every function returns a kit.G standing on z=0 (or centred when it floats)."""
import math
import numpy as np
from kit import *
A = {}   # name -> function returning dict(body=G, parts={name: (G, pivot, axis, note)}, floor=bool, ...)


def asset(f): A[f.__name__] = f; return f


def item(g, v): return g.setvar(v)


# ---------- pottery
def inner(r, h, t, foot=6, rf=8): return [(r - t, h - t * .9, t * .3), (r - t, foot, rf), (0, foot)]


def jar(H=190, Rb=48, Rs=54, Rn=43, Rr=47, neck=18, t=5, mat='white', inm=None, foot='biscuit', seed=0, seg=56, collar=True):
    """stoneware jar: base, shoulder, neck, rolled rim"""
    w = H - neck; sh = min(26, w * .3); body = soft([(Rb, 4), (Rb + (Rs - Rb) * .72, w * .16), (Rs - .4, w * .38), (Rs, w - sh * 1.5), (Rs - (Rs - Rn) * .22, w - sh * .62), (Rn + 1.4, w - sh * .08), (Rn, w + 4)], 36); ins = [(r - t, z) for r, z in body[::-1][2:-2]]
    p = [(0, 2), (Rb - 6, 2, 1), (Rb - 5, 0, 1), (Rb - .6, 0, 1.4)] + body + [(Rn, H - 10, 2)] + ([(Rr, H - 9, 2), (Rr, H - 1, 3)] if collar else []) + [(Rn - 1 if not collar else Rr - 3, H, 2), (Rn - t, H - 2, 2)] + ins + [(Rb - t - 4, 9, 4), (0, 8)]
    im = inm or mat; g = lathe(p, seg, lambda r, z, k: foot if z < .0016 and r < Rb * .00101 else mat); return g.warp(.0007, 14, seed)


def crock(H=260, R=108, mat='salt_grey', top=None, dip=.55, seed=0, t=9, lugs=True, seg=64):
    q = lambda r, z, k: ('biscuit' if z < .0016 else (top or mat) if z > H * dip * .001 or r < (R - t * .6) * .001 else mat); p = [(0, 2), (R - 13, 2, 1), (R - 11, 0, 2), (R - 5, 0, 3), (R, 9, 6), (R + 1, H * .5, 60), (R, H - 24, 4), (R + 4, H - 21, 2), (R + 5, H - 3, 4), (R - 2, H, 3), (R - t, H - 3, 3), (R - t, 12, 10), (0, 10)]
    if top:
        i = 6; p.insert(5, (R + .8, H * dip - .1)); p.insert(6, (R + 1.0, H * dip + .4)); p.pop(7)
    g = lathe(p, seg, q)
    if lugs:
        for s in (-1, 1): h = tube(bez((R - 3, -38, H * .70), (R + 26, -34, H * .74), (R + 26, 34, H * .74), (R - 3, 38, H * .70), n=16) * .001, .0085 * (1 + .5 * np.abs(np.linspace(-1, 1, 16)) ** 4), 10, top or mat, flat=.8); g.join(h if s > 0 else h.tf(rot=(0, 0, 180)))
    return g.warp(.0012, 9, seed)


def lip(g, H, amt=.012, ang=180, w=.42, depth=.05):
    """pull a pouring lip towards angle ang (degrees, 0 = +X)"""
    a = np.arctan2(g.V[:, 1], g.V[:, 0]) - math.radians(ang); a = (a + math.pi) % TAU - math.pi; f = np.exp(-(a / w) ** 2) * np.clip((g.V[:, 2] - H + depth) / depth, 0, 1) ** 2.2; r = np.hypot(g.V[:, 0], g.V[:, 1]) + 1e-9; side = np.exp(-((np.abs(a) - w * 1.9) / .3) ** 2) * np.clip((g.V[:, 2] - H + depth) / depth, 0, 1) ** 2 * -.22
    d = amt * (f + side); g.V[:, 0] += g.V[:, 0] / r * d; g.V[:, 1] += g.V[:, 1] / r * d; g.V[:, 2] += f * amt * .25; return g


def rad(g, z):
    """outer radius of a turned body at height z (metres)"""
    r = np.hypot(g.V[:, 0], g.V[:, 1]); zz = g.V[:, 2]; k = np.linspace(zz.min(), zz.max(), 60); e = [r[np.abs(zz - q) < .004].max() if (np.abs(zz - q) < .004).any() else np.nan for q in k]; e = np.array(e); ok = ~np.isnan(e); return float(np.interp(z, k[ok], e[ok]))


def jug(H=170, Rb=42, Rw=62, Rn=40, Rm=48, belly=.36, mat='white', art=None, seed=0, seg=64, t=4.5, hw=20, wm=None):
    m = art or mat; hb = H * belly; o = soft([(Rb, 6), (Rb + (Rw - Rb) * .62, hb * .45), (Rw, hb), (Rw - (Rw - Rn) * .42, hb + (H * .78 - hb) * .52), (Rn, H * .78), (Rn + (Rm - Rn) * .45, H * .92), (Rm, H - 2)], 34); i = [(r - t, z) for r, z in o[::-1][1:-3]]
    p = [(0, 3), (Rb - 6, 3, 1), (Rb - 5, 0, 1), (Rb + 1, 0, 1.6), (Rb + 1.4, 3.6, 1)] + o + [(Rm - 1, H, 1), (Rm - t, H - 2, 1.5)] + i + [(Rb - 8, 9, 5), (0, 8)]
    im = wm or mat; g = lathe(p, seg, lambda r, z, k: 'biscuit' if z < .001 else m, uv='unit' if art else 'metric', v0=0, v1=H * .001)
    z0, z1 = (H - 15) * .001, H * (belly + .04) * .001; a, b = rad(g, z0) - t * .0006, rad(g, z1) - t * .0006; lip(g, H * .001, .013, 180); g.join(handle((a, z0), (b, z1), .034 * H / 170, hw * .001, .009, mat)); return g.warp(.0009, 11, seed)


def plate(D=250, art='blue_a', seed=0, deep=0, back='pearl', seg=72):
    R = D / 2; h = 23 + deep; wl = R * .62; p = [(0, 4), (wl - 8, 4, 1), (wl - 7, 0, 1), (wl - 3, 0, 1), (wl - 1, 5, 3), (R * .74, h * .62, 9), (R - 1, h - 3, 3), (R, h - 1.2, 1.2), (R - 1.4, h, 1), (R * .75, h * .75, 8), (R * .64, 7.5, 9), (0, 6.5)]
    g = lathe(p, seg, lambda r, z, k: 'x' , uv='planar', v0=0, v1=R * .001)
    # top side by order: after the rim the faces look up
    N = normals(g); st = np.concatenate([[0], np.cumsum(g.S)[:-1]]); fn = N[g.L[st]][:, 2] + N[g.L[st + 1]][:, 2] + N[g.L[st + 2]][:, 2]; g.names = [art, back]; g.M = (fn < 0).astype(int); return g.warp(.0008, 9, seed)


def bowl(D=160, H=75, art=None, mat='pearl', seed=0, t=4, foot=26, seg=64, deep=.5):
    R = D / 2; F = R * .44; o = soft([(F + .4, 6.5), (F + (R - F) * .42, H * .20), (R * .86, H * .47), (R * .955, H * .74), (R, H - 1)], 30); i = [(r - t, z + (2.2 if z < H * .3 else .6)) for r, z in o[::-1][1:-2]]
    q = [(0, 4), (F - 6, 4, 1), (F - 5, 0, 1), (F - .6, 0, 1), (F, 5.5, 1)] + o + [(R - 1.2, H, 1), (R - t + .4, H - 1, 1)] + i + [(F - 6, 10, 5), (0, 9.6)]
    ro = art or mat; g = lathe(q, seg, lambda r, z, k: 'biscuit' if z < .0006 else ro, uv='unit' if art else 'metric', v0=0, v1=H * .001); return g.warp(.0008, 10, seed)


def cup(seed=0, art='strip_a', H=62, R=43, hand=True, seg=64):
    k = H / 62; o = soft([(21.5, 5.5 * k), (27, 9.5 * k), (33.6, 18 * k), (37.2, 31 * k), (39.4, 45 * k), (R, H - .8)], 30); i = [(r - 2.1, z + (1.2 if z < 24 else 0)) for r, z in o[::-1][1:-2]]
    p = [(0, 5), (17, 5, 1), (18, 0, 1), (20.6, 0, 1), (20.8, 4.6 * k, 1)] + o + [(R - .5, H, .5), (R - 1.7, H - .6, .7)] + i + [(16, 8.4, 6), (0, 8)]
    g = lathe(p, seg, lambda r, z, k: 'pearl' if z < .0056 or (r < .0195 and z < .012) else art, uv='unit', v0=.004, v1=H * .001, n=5)
    if hand: z0, z1 = .050 * k, .0215 * k; g.join(handle((rad(g, z0) - .0010, z0), (rad(g, z1) - .0015, z1), .0205, .0062, .0040, 'pearl', 30, 12, .36, .75))
    return g.warp(.0004, 16, seed)


@asset
def saucer():
    g = plate(142, 'blue_a', 3, 0, seg=96); g.V[:, 2] *= .9; return dict(body=g)


@asset
def teacup(): return dict(body=cup(1, seg=96))


@asset
def marmalade():
    R = 41.0; H = 105.0
    out = [(37.5, 0, .4), (39.3, .5, 1.0), (40.5, 3.2, 3.2), (41.0, 8, 3), (41.15, 45, 60), (40.9, 85, 20), (40.7, 88.6, 1.6), (39.0, 90.2, 1.3), (39.0, 92.2, 1.3), (40.4, 93.6, 1.4), (40.7, 98, 8), (40.3, 102.5, 3.5), (38.6, 105, 2.6), (36.2, 104.9, 2.4)]
    inn = [(34.9, 102.3, 2.5), (34.6, 85, 10), (34.5, 40, 20), (34.4, 16, 6), (32.5, 9.5, 7), (24, 7.2, 5), (0, 6.8)]
    base = [(0, 2.6), (28, 2.4, 6), (33.6, 2.3, 1), (34.6, .3, .6), (37.5, 0, .4)]
    seg = 256; a = lathe(out, seg, 'marm', uv='arc', v0=0, v1=.129, n=6, step=.00095); b = lathe([out[-1]] + inn, seg, 'marm_in', n=6, step=.0016); c = lathe(base, seg, 'biscuit', n=4, step=.002)
    g = G().join(a, b, c); V = g.V; r = np.hypot(V[:, 0], V[:, 1]); th = np.arctan2(V[:, 0], -V[:, 1])
    f = 1 + .0045 * np.sin(2 * th + .7) + .002 * np.sin(3 * th + 2) + .0016 * np.sin(V[:, 2] * 210 + 1.3 * np.sin(th)) + .0007 * np.sin(V[:, 2] * 700 + th); V[:, 0] *= f; V[:, 1] *= f; V[:, 2] += .0005 * np.sin(th * 2 + 1) * V[:, 2] / .105 + .0002 * np.sin(5 * th)
    # chips: cut a noisy shallow shell out of the rim and the foot
    rn = rng(8); W = rn.normal(0, 1, (14, 3)) * 900; ph = rn.uniform(0, 6, 14); noise = np.sin(V @ W.T + ph).mean(1)
    for ang, rad, z, s, dep in ((.62, .0402, .1046, (.0068, .0036, .0044), .0021), (-1.05, .0398, .1050, (.0030, .0022, .0024), .0011), (.36, .0385, .1050, (.0014, .0012, .0014), .0006), (-.42, .0392, .0008, (.0052, .0030, .0036), .0016), (2.4, .0398, .1048, (.0090, .0030, .0036), .0017)):
        c = np.array([math.sin(ang) * rad, -math.cos(ang) * rad, z]); t = np.array([math.cos(ang), math.sin(ang), 0]); n = np.array([math.sin(ang), -math.cos(ang), 0]); d = V - c; q = np.sqrt((d @ t / s[0]) ** 2 + (d @ n / s[1]) ** 2 + (d[:, 2] / s[2]) ** 2) + noise * .35; k = np.clip((1.05 - q) / .35, 0, 1); g.chip = np.maximum(g.chip, np.clip((1.12 - q) / .16, 0, 1)); inw = -n * .55 + np.array([0, 0, -1 if z > .05 else 1]) * .83; V += (k * dep * (1 + .5 * noise))[:, None] * inw
    # shreds of peel left at the bottom
    for i in range(7):
        a0 = rn.uniform(0, 6.28); q = rn.uniform(.010, .030); L = rn.uniform(.005, .012); cv = rn.uniform(-.004, .004); a1 = rn.uniform(0, 6.28); z = .0078 if q < .024 else .0095; P = np.array([(q * math.cos(a0) + math.cos(a1) * (u - .5) * L - math.sin(a1) * cv * 4 * u * (1 - u), q * math.sin(a0) + math.sin(a1) * (u - .5) * L + math.cos(a1) * cv * 4 * u * (1 - u), z + .0012 * math.sin(u * 3)) for u in np.linspace(0, 1, 9)]); g.join(tube(P, .0009, 8, 'peel', up=(0, 0, 1), flat=.5, round_ends=True).setvar(i / 7))
    return dict(body=g, floor=False, reach=.03, note='HERO: empty; words face -Y; inside has a dried amber trace; chip on the rim right of front')


def blob(r, seed, amp, sub=5):
    g = ico(r, sub, 'tea'); n = g.V / np.linalg.norm(g.V, axis=1, keepdims=True); q = rng(seed); f = np.zeros(len(n))
    a = np.eye(3)[rng(seed).permutation(3)]; e = q.normal(0, 1, (6, 3)); e /= np.linalg.norm(e, axis=1, keepdims=True)
    f += amp * 1.0 * (3 * (n @ e[0]) ** 2 - 1) / 2 + amp * .55 * (5 * (n @ e[1]) ** 3 - 3 * (n @ e[1])) / 2 + amp * .35 * np.cos(4 * np.arccos(np.clip(n @ e[2], -1, 1))) + amp * .12 * np.cos(9 * np.arccos(np.clip(n @ e[3], -1, 1))); g.V = n * r * (1 + f)[:, None]; return g


def _tea(r, s, amp): return dict(body=blob(r, s, amp), floor=False, paint=False, note='real refraction, amber deepens with thickness, no volume; origin at the centre')
@asset
def tea_a(): return _tea(.028, 3, .050)
@asset
def tea_b(): return _tea(.0175, 5, .045)
@asset
def tea_c(): return _tea(.0102, 9, .035)


@asset
def crock_large(): return dict(body=crock(262, 104, 'salt_tan', 'salt_brown', .55, 1))
@asset
def crock_small(): return dict(body=crock(150, 66, 'salt_grey', None, 0, 2, 7, False))


def label(g_r, z, w, h, idx, mat='labels', t=.0004, seed=0, ang=0., flat=False):
    """paper label stuck round a cylinder of radius g_r (metres), corner a little loose"""
    n, m = 18, 8; u = np.linspace(0, 1, n); v = np.linspace(0, 1, m); a = (u - .5) * w / g_r + (0 if flat else rng(seed).normal(0, .02)) + ang; U, V = np.meshgrid(u, v); r = g_r + t + .0012 * np.clip(U - .86, 0, 1) * np.clip(V - .7, 0, 1) * 40 * (seed % 2 + .3); T = np.broadcast_to(a, U.shape)
    P = np.stack([np.sin(T) * r, -np.cos(T) * r, z + (V - .5) * h + .001 * (U - .5) * (seed % 3 - 1)], -1); c, q = idx % 4, idx // 4; UV = np.stack([(c + U * .97 + .015) / 4, 1 - (q + 1 - V * .97 - .015) / 2], -1); return grid(P, UV, mat)


@asset
def jar_tall(): g = jar(178, 46, 53, 40, 45, 16, 5, 'cream', seed=3); return dict(body=g.join(cloth(.0465, .179, .012, .041, .034, 4, 'cloth', clear=(.054, .024))))
@asset
def jar_squat(): return dict(body=jar(112, 50, 63, 48, 53, 12, 5, 'brown', seed=5))
@asset
def jar_ribbed():
    g = lathe([(0, 2), (42, 2, 1), (43, 0, 1), (46, 0, 2)] + [(48.5 if i % 2 else 46.5, 6 + i * 4, 2) for i in range(6)] + [(47, 32, 2), (47, 108, 3)] + [(48.5 if i % 2 else 46.5, 111 + i * 3.4, 1.6) for i in range(5)] + [(45, 134, 4), (45, 139, 3), (41, 141, 2), (39, 136, 3), (39, 14, 8), (0, 9)], 64, lambda r, z, k: 'biscuit' if z < .001 else 'white').warp(.0006, 12, 4)
    return dict(body=g.join(label(.0474, .070, .072, .046, 5, seed=1)))


# ---------- glass
def bottle(H=290, R=37, Rn=13, sh=.60, neck=.74, mat='glass_green', fill=.45, liq='ink', cork=True, seed=0, seg=48, lipk='string', shrd=26, punt=18, square=False):
    s = H * sh; k = H * neck; Rt = Rn - 1.5; p = [(0, punt), (R * .5, punt * .5, 8), (R - 6, .6, 2), (R - 3, 0, 2), (R, 5, 4), (R + .6, s * .5, 60), (R + .2, s - (k - s) * .30, 0)] + soft([(R, s - (k - s) * .16), (R - (R - Rn) * .07, s + (k - s) * .06), (Rn + (R - Rn) * .60, s + (k - s) * .40), (Rn + (R - Rn) * .17, s + (k - s) * .78), (Rn, k + (H - k) * .15)], 26) + [(Rt, H - 16, 6)]
    p += [(Rt, H - 13, 1), (Rt + 3.4, H - 12, 1.4), (Rt + 3.4, H - 8, 1.4), (Rt + .6, H - 7, 1), (Rt + .6, H - .8, 1), (Rt - .8, H, .8), (Rt - 3, H - 1.6, 1), (Rt - 3, H - 30)] if lipk == 'string' else [(Rt, H - 9, 2), (Rt + 4.5, H - 7, 2), (Rt + 4.5, H - 2, 2), (Rt + 1, H, 1.5), (Rt - 2.6, H - 1.5, 1), (Rt - 2.6, H - 24)]
    sh_ = (lambda th: 1 / np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th))) ** .82) if square else None
    g = lathe(p, seg, mat, shape=sh_)
    if square: r = np.hypot(g.V[:, 0], g.V[:, 1]); w = np.clip((s * .001 + .004 - g.V[:, 2]) / .012, 0, 1); a = np.arctan2(g.V[:, 0], g.V[:, 1]); q = sh_(a); f = (1 + (q - 1) * w) / q; g.V[:, 0] *= f; g.V[:, 1] *= f
    if fill:
        f = H * fill; ins = [(0, punt + 2.5), (R * .5, punt * .5 + 3, 8), (R - 6, 3.6, 3), (R - 2.6, 8, 4), (R - 2.2, min(f, s - 4), 6)]
        if f > s: ins += [(R - 6, s + 6, 8), (Rn - 2.5, min(f, k), 10), (Rn - 3, f)]
        ins += [(0, f)]; q = lathe(ins, max(24, seg // 2), liq, shape=sh_ if f <= s else None); g.join(q)
    g.warp(.0009, 12, seed)
    if cork: c = Rt - 2.2; g.join(lathe([(0, H - 22), (c - .8, H - 22, 1), (c + .2, H + 1, 1), (c + .8, H + 7, 1.6), (c - .6, H + 9, 1.4), (0, H + 8.6)], 20, 'cork').warp(.0006, 60, seed + 3))
    return g


def preserve(H=145, R=42, mat='glass_clear', fill=.86, cont='jam_red', cl='gingham', seed=0, lab=None, Rn=None, bits=None, seg=48):
    Rn = Rn or R * .82; g = lathe([(0, 6), (R - 9, 4, 3), (R - 5, 0, 2), (R - 2, .4, 2), (R, 6, 4), (R + .5, H * .5, 60), (R, H - 27, 13), (Rn, H - 15, 6), (Rn, H - 7, 2), (Rn + 3, H - 5.5, 1.5), (Rn + 3, H - 1.5, 1.5), (Rn, H, 1.5), (Rn - 3, H - 2, 1.5), (Rn - 3, H - 14)], seg, mat).warp(.0007, 13, seed); f = (H - 26) * fill
    if cont: g.join(lathe([(0, 8), (R - 8, 6, 5), (R - 3.2, 11, 5), (R - 3.0, f, 2), (R - 5, f - 1.5, 2), (0, f - 3 + (seed % 3))], 32, cont).warp(.0012, 40, seed + 1))
    if bits:
        q = rng(seed); lay = 0; z = .014
        while z < f * .001:
            n = 7
            for i in range(n): a = i / n * TAU + lay * .45 + q.normal(0, .1); rr = (R - 13) * .001; g.join(sphere(bits[1] * q.uniform(.85, 1.1), bits[0], (rr * math.cos(a), rr * math.sin(a), z + q.normal(0, .002)), 22, (1, 1, q.uniform(.85, 1.1))).setvar(q.random()))
            z += bits[1] * 1.7; lay += 1
    if cl: g.join(cloth(Rn * .001 + .0036, H * .001 + .0012, .011, Rn * .001 + .0012, R * .00075, seed + 2, cl, 13, clear=((R + .8) * .001, .013)))
    if lab is not None: g.join(label((R + 1.6) * .001, H * .00042, R * .00150, R * .00100, lab, seed=seed))
    return g


@asset
def preserve_a(): return dict(body=preserve(148, 41, seed=1, lab=1))
@asset
def preserve_b(): return dict(body=preserve(182, 47, 'glass_aqua', .9, 'jam_amber', 'cloth', 3, 0, bits=('plum', .0135)))
@asset
def preserve_c(): return dict(body=preserve(130, 39, 'glass_clear', .5, 'jam_amber', None, 5, 3))
@asset
def bottle_green(): return dict(body=bottle(283, 38, 14, .58, .76, seed=1))
@asset
def bottle_brown(): return dict(body=bottle(232, 35, 14, .60, .82, 'glass_brown', .5, 'ink', seed=2, lipk='flat', punt=8, shrd=20))
@asset
def bottle_clear(): return dict(body=bottle(203, 32, 12, .60, .74, 'glass_clear', .42, 'oil', seed=3, lipk='flat', punt=8, shrd=18))
@asset
def bottle_squat(): return dict(body=bottle(162, 54, 15, .48, .74, 'glass_aqua', 0, seed=4, lipk='flat', punt=16, shrd=40).lean(.025, .01))
@asset
def bottle_small(): return dict(body=bottle(95, 22, 9, .62, .78, 'glass_brown', .5, 'ink', seed=5, lipk='flat', punt=4, shrd=9))


# ---------- plates, jugs, tea things
@asset
def plate_a(): return dict(body=plate(250, 'blue_a', 1, seg=96))
@asset
def plate_b(): return dict(body=plate(230, 'blue_b', 2, seg=96))
@asset
def plate_stand():
    g = plate(250, 'blue_a', 5, seg=96).tf(rot=(76, 0, 0)).rest(); g.V[:, 1] -= (g.V[:, 1].min() + g.V[:, 1].max()) / 2; return dict(body=g, note='leans back 14 degrees: put a wall or rail behind it')
@asset
def bowl_blue(): return dict(body=bowl(160, 75, 'strip_b', seed=2))
@asset
def jug_blue(): return dict(body=jug(170, 40, 60, 40, 47, .36, 'pearl', 'strip_a', 1))
@asset
def jug_cream(): return dict(body=jug(200, 48, 64, 45, 50, .34, 'cream', None, 2))
@asset
def jug_brown(): return dict(body=jug(210, 50, 70, 36, 42, .40, 'salt_brown', None, 3, hw=24))


def _teapot(mat='brown', seed=1):
    g = lathe([(0, 4), (34, 4, 1), (35, 0, 1), (39, 0, 2)] + soft([(40, 5), (62, 22), (72, 54), (63, 90), (42, 113)], 28) + [(38, 116, 3), (36, 121, 1), (33, 121, 1), (32, 114, 4), (58, 98, 30), (67, 50, 44), (38, 10, 10), (0, 9)], 64, lambda r, z, k: 'biscuit' if z < .001 else mat)
    sp = spline([(-.058, 0, .038), (-.088, 0, .050), (-.103, 0, .080), (-.118, 0, .108), (-.134, 0, .121)], 26); rr = np.interp(np.linspace(0, 1, 26), [0, .15, .5, .85, 1], [.022, .0165, .0115, .0085, .0095]); g.join(tube(sp, rr, 18, mat, up=(0, 1, 0), caps=False)); g.join(tube(sp[::-1][:8], rr[::-1][:8] * .72, 18, 'dark', up=(0, 1, 0), caps=True)); e = ring(.0083, .0014, mat, 18, 6); T = sp[-1] - sp[-2]; g.join(e.tf(rot=(0, -math.degrees(math.atan2(T[0], T[2])) * -1, 0)).tf(sp[-1]))
    g.join(handle((.055, .099), (.061, .036), .044, .016, .010, mat, 26, 14, .36)); g.warp(.0008, 11, seed)
    l = lathe([(0, -6), (30, -6, 1), (31, 0, .6), (37, .4, 1), (37.4, 2.6, 1), (22, 11, 14), (6, 14, 3), (5, 17, 2), (9.5, 22, 4), (6, 28, 4), (0, 29)], 48, mat).warp(.0005, 20, seed + 1); return g, l
@asset
def teapot():
    g, l = _teapot(); return dict(body=g, parts={'lid': (l, (0, 0, .121), 'Z', 'lifts straight up')})


# ---------- copper, tin, iron
def rivets(pts, r, mat): return G().join(*[sphere(r, mat, p, 8, (1, 1, .6)) for p in pts])


def saucepan(D=170, H=95, mat='copper', seed=0, L=.185, lid=False):
    R = D / 2; g = lathe([(0, 0), (R - 6, 0, 5), (R, 7, 6), (R + .5, H * .5, 40), (R, H - 3, 1), (R + 2.2, H - 2, 1), (R + 1.6, H, 1), (R - 1.6, H, .8), (R - 2.4, H - 4, 1), (R - 2.4, 6, 6), (0, 2.6)], 72, lambda r, z, k: 'tinning' if (r < (R - .9) * .001 and z > .0022) else mat).warp(.0012, 14, seed)
    P = spline([(R * .001 - .001, 0, H * .00072), (R * .001 + .03, 0, H * .00078), (R * .001 + L * .55, 0, H * .00100), (R * .001 + L, 0, H * .00112)], 20); w = np.interp(np.linspace(0, 1, 20), [0, .12, .3, .75, 1], [.019, .012, .0085, .011, .013]); g.join(tube(P, w, 12, 'iron', up=(0, 1, 0), flat=.28, round_ends=True)); e = P[-1]; g.join(ring(.0095, .0026, 'iron', 20, 6).tf(rot=(0, -10, 0)).tf(e + [.0105, 0, .0005]))
    g.join(rivets([(R * .001 + .0015, y, H * .00072 + z) for y, z in ((-.010, 0), (.010, 0), (0, .006))], .0034, mat)); return g


@asset
def pan_copper(): return dict(body=saucepan(172, 98, seed=1))


def mould(seed=0, mat='copper', R=72, H=96):
    n = 12; sh = lambda th: 1 + .075 * np.abs(np.sin(th * n / 2)) ** .7; g = lathe([(0, H - 13), (15, H - 13, 3), (20, H - 2, 3), (28, H, 4), (39, H - 8, 6), (43, H * .55, 8), (54, H * .5, 5), (58, 12, 8), (60, 5, 2), (R - 2, 4, 2), (R, 3, 1), (R, 1, .8), (R - 2, 0, 1), (57, 1.2, 2)][::-1], 120, mat, shape=sh); r = np.hypot(g.V[:, 0], g.V[:, 1]); a = np.arctan2(-g.V[:, 0], g.V[:, 1]); w = np.clip((.063 - r) / .004, 0, 1); f = (1 + (sh(a) - 1) * w) / sh(a); g.V[:, 0] *= f; g.V[:, 1] *= f; return g.warp(.0008, 14, seed)
@asset
def mould_copper(): return dict(body=mould(2))


def kettle(seed=0, mat='copper_old'):
    g = lathe([(0, 1), (84, 0, 6), (92, 9, 3)] + soft([(93, 20), (90, 62), (76, 98), (50, 122)], 24) + [(47, 126, 3), (47, 131, 2), (43, 131, 1), (42, 122, 3), (0, 110)], 72, mat); g.join(lathe([(0, 128), (46, 129, 1), (49, 132, 1), (44, 136, 3), (18, 145, 12), (6, 148, 3), (5, 152, 2), (10, 158, 5), (6, 165, 4), (0, 166)], 48, mat))
    sp = spline([(-.080, 0, .036), (-.112, 0, .052), (-.122, 0, .092), (-.140, 0, .124), (-.158, 0, .132)], 24); rr = np.interp(np.linspace(0, 1, 24), [0, .2, .6, 1], [.023, .017, .0115, .0092]); g.join(tube(sp, rr, 16, mat, up=(0, 1, 0), caps=False)); g.join(tube(sp[::-1][:6], rr[::-1][:6] * .8, 16, 'dark', up=(0, 1, 0)))
    H = spline([(-.062, 0, .118), (-.070, 0, .165), (-.046, 0, .226), (0, 0, .242), (.046, 0, .226), (.070, 0, .165), (.062, 0, .118)], 40); g.join(tube(H, .0085, 10, mat, up=(0, 1, 0), flat=.35)); g.join(tube(H[13:27], .0115, 12, 'ash', up=(0, 1, 0), round_ends=True)); return g.join(rivets([(s * .064, y, .128) for s in (-1, 1) for y in (-.004, .004)], .003, mat)).warp(.0013, 12, seed)
@asset
def kettle_copper(): return dict(body=kettle(1))


@asset
def mortar(): return dict(body=_mortar())
def _mortar(mat='white', seed=2, pest=True):
    g = lathe([(0, 3), (38, 3, 1), (40, 0, 2), (47, 0, 3), (46, 9, 6), (43, 16, 6), (62, 62, 40), (69, 92, 8), (70, 101, 4), (64, 104, 4), (59, 98, 6), (50, 52, 30), (24, 26, 18), (0, 21)], 64, mat); lip(g, .104, .009, 180, .44, .045); g.warp(.0008, 14, seed)
    if pest: p = lathe([(0, 0), (13, 1, 6), (19, 12, 9), (13, 34, 12), (10, 46, 3)], 28, mat).join(lathe([(0, 44), (11, 44, 1), (11.5, 52, 3), (9, 90, 30), (12, 128, 14), (8, 140, 6), (0, 142)], 24, 'ash')); g.join(p.tf(rot=(0, 27, 20)).tf((-.012, .004, .026)))
    return g


def tin(w=110, d=110, H=150, mat='japan', lid=True, seed=0, r=8, knob=True, art=True, trim=None):
    ol = outline(w * .001, d * .001, r * .001); U = dict(uv='unit', v0=.004, v1=H * .00086) if art else {}; g = loft(ol, [(1e9, 1), (2, 1, .5), (.2, 0, .8), (0, 2, .8), (.3, H * .4, 0), (0, H * .86, .6), (2, H * .865, .5), (2, H * .88)], mat, **U)
    l = mat if not art else 'japan_plain'; g.join(loft(ol, [(1.5, H * .85), (-1, H * .852, .5), (-1.2, H * .975, 1.5), (4, H, 3), (9, H + 1, 2), (1e9, H + 3)], trim or l))
    if knob: g.join(lathe([(0, H + 1), (5, H + 2, 1), (3, H + 6, 1), (8, H + 11, 3), (5, H + 16, 3), (0, H + 17)], 20, 'brass'))
    return g.warp(.0009, 16, seed)
def tin_r(R=60, H=115, mat='tinplate', seed=0, seam=True, rings=True, handle_=False):
    p = [(0, 1), (R - 3, 1, 1), (R - 2, 0, .6), (R, 1, .8), (R - .4, 4, 1)] + ([(R - .4, H * .3, 1), (R + 1.2, H * .32, 1), (R - .4, H * .34, 1), (R - .4, H * .64, 1), (R + 1.2, H * .66, 1), (R - .4, H * .68, 1)] if rings else []) + [(R - .4, H * .80, 1), (R + 1.4, H * .805, .6), (R + 1.6, H * .97, 1.5), (R - 2, H, 2), (R - 7, H - 1, 1), (R - 9, H + 1, 1.5), (0, H + 2.5)]
    g = lathe(p, 56, mat);
    if handle_: g.join(tube(spline([(-.022, 0, H * .001 + .002), (-.020, 0, H * .001 + .014), (0, 0, H * .001 + .019), (.020, 0, H * .001 + .014), (.022, 0, H * .001 + .002)], 20), .0022, 7, mat))
    return g.warp(.0010, 16, seed)


@asset
def tin_tea(): return dict(body=tin(108, 108, 152, 'japan', seed=1))
@asset
def tin_green(): return dict(body=tin(118, 86, 146, 'tin_green', seed=2, knob=False, art=False).join(label(4., .068, .078, .050, 4, seed=3, flat=True).tf((0, 3.9552, 0))))
@asset
def tin_round(): return dict(body=tin_r(62, 112, handle_=False, seed=3))


# ---------- wood, willow, string
def candle(L=.2, r=.011, seed=0, wick=True):
    g = lathe([(0, 0), (r * 1000 - 1, 0, 1), (r * 1000, 3, 2), (r * 900, L * 1000 - 9, 6), (r * 300, L * 1000, 3), (0, L * 1000 + 1)], 16, 'wax').warp(.0006, 15, seed)
    if wick: g.join(tube([(0, 0, L), (.001, 0, L + .008), (.004, .001, L + .015)], .0011, 5, 'string'))
    return g


@asset
def candle_box():
    g = G(); w, d, h, t = .30, .095, .10, .009; g.join(box((w, d, t), .0012, 'pine', (0, 0, t / 2)), box((w, t, h), .0015, 'pine', (0, d / 2 - t / 2, h / 2 + .0005), sub=2), box((w, t, h), .0015, 'pine', (0, -d / 2 + t / 2, h / 2 + .0005), sub=2), box((t, d - 2 * t, h - .002), .0012, 'pine', (-w / 2 + t / 2, 0, h / 2), grain=1), box((t, d - 2 * t, h - .014), .0012, 'pine', (w / 2 - t / 2, 0, h / 2 - .007), grain=1))
    g.join(box((w * .97, d - 2 * t + .005, .006), .001, 'pine', (.135, 0, h - .008), (0, 0, .4), sub=2).setvar(.4)); g.join(tube([(.262, -.012, h - .005), (.262, .012, h - .005)], .003, 8, 'dark')); r = rng(1)
    for i in range(12): g.join(candle(.20 + r.uniform(-.01, .01), .0105, i, True).tf(rot=(0, -90, r.normal(0, 1.4))).tf((.108 + r.normal(0, .004), -.026 + (i % 3) * .026 + (i // 3 % 2) * .003, .0205 + (i // 3) * .0198)).setvar(r.random()))
    for x in (-.14, .14):
        for z in (.02, .05, .08): g.join(sphere(.0017, 'iron', (x, -d / 2, z), 6, (1, .4, 1)))
    return dict(body=g.warp(.0008, 8, 2))


def spoon(L=.29, w=.030, seed=0, mat='ash', kind=0):
    r = rng(seed); n = 52; u = np.concatenate([[0, .002, .006, .012, .02], np.linspace(.03, .985, n - 8), [.993, .998, 1.]]); bl = .24; W = np.where(u < bl, w * np.sin(np.pi * np.clip(u / bl * .86 + .10, 0, 1)) ** .7, 0); hw = .0062 + .0018 * np.sin(u * 9 + seed) + .0025 * np.clip((u - .9) / .1, 0, 1); W = np.maximum(W, np.where(u > bl * .8, hw, 0)); W[:5] = w * np.array([.10, .32, .52, .68, .79]) * .92; W[-3:] = W[-4] * np.array([.93, .72, .35]); T = np.where(u < bl, .0065, .0056) * np.interp(u, [0, .006, .02, .98, 1], [.3, .7, 1, 1, .4]); path = np.stack([0 * u, .012 * np.sin(u * 2.6 + r.uniform(0, 1)) + .012 * np.exp(-((u - .1) / .1) ** 2) * (1 if kind == 0 else 0), u * L], -1)
    P, Tn, N_, B = frames(path, (1, 0, 0)); seg = 14; th = np.arange(seg) / seg * TAU; X = P[:, None] + (np.sin(th)[None] * W[:, None])[:, :, None] * B[:, None] + (np.cos(th)[None] * T[:, None])[:, :, None] * N_[:, None]
    if kind == 0: dish = np.exp(-((u - .12) / .075) ** 2)[:, None] * np.clip(np.cos(th), 0, 1)[None] ** 1.0 * .0095 * (1 - np.abs(np.sin(th))[None] ** 4); X -= dish[:, :, None] * N_[:, None]
    UV = np.stack(np.broadcast_arrays(np.arange(seg + 1)[None] / seg * .05, (u * L)[:, None]), -1); g = grid(X, UV, mat, True); e = G().add(X[0], [np.arange(seg)[::-1]], np.zeros((1, seg, 2)), mat); f = G().add(X[-1], [np.arange(seg)], np.zeros((1, seg, 2)), mat); return g.join(e, f).setvar(r.random())


def _spoons(mat='salt_brown', seed=1, n=7, H=135, R=62):
    g = lathe([(0, 2), (R - 9, 2, 1), (R - 8, 0, 1), (R - 3, 0, 2), (R, 6, 4), (R + 1, H * .5, 40), (R - 3, H - 8, 4), (R + 1, H - 5, 2), (R, H, 3), (R - 7, H - 2, 2), (R - 7, 10, 8), (0, 9)], 56, mat).warp(.0009, 10, seed); r = rng(seed)
    for i in range(n): a = i / n * TAU + r.uniform(-.3, .3); s = spoon(r.uniform(.25, .31), r.uniform(.022, .031), i + seed * 10, ('ash', 'olive', 'cherry', 'ash')[i % 4], 0 if i % 3 else 1); s.V[:, 2] = s.V[:, 2].max() - s.V[:, 2]; s.V[:, 0] *= -1; q = r.uniform(7, 12); ba = .022; g.join(s.tf(rot=(0, 0, r.uniform(0, 360))).tf(rot=(-q * math.sin(a), q * math.cos(a), 0)).tf((-ba * math.cos(a) * .6, -ba * math.sin(a) * .6, .012)))
    return g
@asset
def spoons(): return dict(body=_spoons())


def _basket(a=.145, b=.105, H=.13, mat='willow', seed=0, hand=True, st=26, flare=.16):
    sd = 6; g = G(); r = rng(seed); n = st * 2 + 1; m = int(H / .0068); prof = lambda z: 1 - flare * (1 - np.clip(z / H, 0, 1)) ** 1.6
    for i in range(st):  # stakes
        t = i / st * TAU; z = np.linspace(.002, H + .004, 8); f = prof(z); g.join(tube(np.stack([a * f * math.cos(t), b * f * math.sin(t), z], -1), .0021, 5, mat).setvar(r.random()))
    for k in range(m):
        z = .005 + (k + .5) * (H - .006) / m; q = st * (4 if hand else 3 + st % 2); t = np.arange(q) / q * TAU; f = prof(z) + .0030 / a * np.cos(t * st / 2 + math.pi * (k % 2)) * 1.0; P = np.stack([a * f * np.cos(t), b * f * np.sin(t), z + .0009 * np.sin(t * st / 2 + k) + r.normal(0, .0004)], -1); g.join(tube(P, .0031 * r.uniform(.85, 1.1), sd, mat, closed=True, up=(0, 0, 1)).setvar(r.random()))
    def rope(P, R, w, s, turns):  # two or three rods twisted
        o = G(); p, T, N_, B = frames(P)
        for j in range(3): ph = np.linspace(0, turns * TAU, len(P)) + j * TAU / 3; o.join(tube(p + R * (np.cos(ph)[:, None] * N_ + np.sin(ph)[:, None] * B), w, sd, mat).setvar(r.random()))
        return o
    t = np.linspace(0, TAU, 150); g.join(rope(np.stack([a * np.cos(t), b * np.sin(t), 0 * t + H + .003], -1), .0034, .0034, 0, 19)); f = prof(0); g.join(rope(np.stack([a * f * np.cos(t), b * f * np.sin(t), 0 * t + .0055], -1), .0028, .0027, 0, 17))
    for k in range(9): s = (k - 4) / 4.6; L = a * f * math.sqrt(1 - s * s); g.join(tube([(-L, s * b * f, .006), (0, s * b * f, .007), (L, s * b * f, .006)], .0031, 6, mat).setvar(r.random()))
    for k in range(17): s = (k - 8) / 8.8; L = b * f * math.sqrt(1 - s * s); g.join(tube([(s * a * f, -L, .0085), (s * a * f, 0, .008), (s * a * f, L, .0085)], .0028, 5, mat).setvar(r.random()))
    if hand: u = np.linspace(0, math.pi, 60); g.join(rope(np.stack([a * .97 * np.cos(u) * (1 + .05 * np.sin(u)), 0 * u, H - .03 + (.105 + H * .1) * np.sin(u) ** .8], -1), .0040, .0042, 0, 8))
    return g
@asset
def basket(): return dict(body=_basket(seed=1).warp(.003, 6, 2))


def egg(seed, mat='egg_w'):
    r = rng(seed); a = np.linspace(-math.pi / 2, math.pi / 2, 15); L, w = r.uniform(27, 30), r.uniform(20.5, 22.5); g = lathe([(w * math.cos(t) * (1 - .13 * math.sin(t)) if abs(t) < 1.57 else 0, L * math.sin(t)) for t in a], 22, mat, n=1); return g.setvar(r.random())
@asset
def eggs():
    g = bowl(188, 80, 'strip_c', seed=4); r = rng(2); P = [(0, 0, .036)] + [(.036 * math.cos(a), .036 * math.sin(a), .042) for a in np.arange(5) * 1.256] + [(.040 * math.cos(a), .040 * math.sin(a), .072) for a in np.arange(4) * 1.57 + .5] + [(.004, .002, .083)]
    for i, p in enumerate(P): g.join(egg(i, 'egg_b' if i % 3 else 'egg_w').tf(rot=(90 + r.normal(0, 16), 0, r.uniform(0, 360))).tf(p))
    return dict(body=g)


def _twine(R=.038, seed=0, m=28, sd=4):
    r = rng(seed); g = sphere(R * .93, 'string', seg=20)
    for k in range(26):
        n = r.normal(0, 1, 3); n /= np.linalg.norm(n); a = np.cross(n, [.3, .5, .8]); a /= np.linalg.norm(a); b = np.cross(n, a); t = np.linspace(0, TAU, m)
        for j in range(3): o = (j - 1) * .0024 + r.normal(0, .003); q = math.sqrt(max(R * R - o * o, 1e-6)) * r.uniform(.975, 1.02); g.join(tube(n * o + q * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b), .00125, sd, 'string', caps=False))
    g.V[:, 2] *= .93; g.rest(); g.join(tube(spline([(.03, -.01, .05), (.041, -.016, .03), (.046, -.022, .004), (.060, -.030, .0015), (.072, -.018, .0015), (.066, -.006, .0015)], 30), .00125, 5, 'string')); return g
@asset
def twine(): return dict(body=_twine(m=40, sd=5))


def _balance():
    g = lathe([(0, 0), (52, 0, 2), (54, 4, 2), (50, 9, 3), (30, 13, 6), (12, 20, 8), (8, 34, 5), (11, 40, 3), (6, 46, 4), (5, 150, 40), (6, 205, 10), (10, 212, 3), (6, 219, 3), (5, 262, 5), (9, 268, 3), (4, 276, 3), (6, 286, 4), (0, 293)], 40, 'brass')
    b = tube(spline([(-.120, 0, .247), (-.095, 0, .257), (-.04, 0, .253), (0, 0, .262), (.04, 0, .253), (.095, 0, .257), (.120, 0, .247)], 44), np.interp(np.linspace(0, 1, 44), [0, .1, .45, .5, .55, .9, 1], [.0022, .003, .0055, .009, .0055, .003, .0022]), 10, 'brass', up=(0, 1, 0), flat=1.); b.join(plate_poly([(-.0016, .262), (.0016, .262), (.0004, .205), (-.0004, .205)], .001, .0002, 'steel').tf((0, -.0085, 0)))
    for s, z in ((-1, .078), (1, .090)):
        x = s * .118; b.join(ring(.0035, .0008, 'brass', 14, 5).tf(rot=(90, 0, 0)).tf((x, 0, .243))); b.join(lathe([(0, 0), (24, 1.5, 8), (38, 9, 6), (40.5, 10.5, .8), (39.5, 11.5, .5), (37, 10, 5), (23, 3, 8), (0, 1.6)], 40, 'brass').tf((x, 0, z)))
        for k in range(3): a = k * TAU / 3 + .5; e = np.array([x + .039 * math.cos(a), .039 * math.sin(a), z + .011]); t = np.linspace(0, 1, 46); P = np.array([x, 0, .240]) * (1 - t[:, None]) + e * t[:, None]; w = np.sin(t * math.pi * 45) * .0006; P[:, 0] += w; b.join(tube(P, .00075, 4, 'brass'))
    for i, (r, h) in enumerate(((9, 15), (7, 11), (5, 8))): b.join(lathe([(0, 0), (r, 0, .6), (r, h, 1), (r * .4, h + 1, 1), (r * .35, h + 3, .6), (r * .55, h + 6, 1.5), (0, h + 7)], 20, 'brass').tf((-.118 + (i - 1) * .016, (i % 2) * .012 - .004, .0805)));
    b.V[:, 2] -= .262; return g, b
@asset
def balance():
    g, b = _balance(); return dict(body=g, parts={'beam': (b, (0, 0, .262), 'Y', 'rocks a few degrees; pans hang from it')})


def flipf(g): cut = np.cumsum(g.S)[:-1]; g.L = np.concatenate([q[::-1] for q in np.split(g.L, cut)]); g.UV = np.concatenate([q[::-1] for q in np.split(g.UV, cut)]); return g
def _trap():
    g = box((.115, .052, .030), .002, 'pine', (0, 0, .015), sub=2); g.names.append('~'); fc = np.array([g.V[q][:, 1].max() < -.0259 for q in np.split(g.L, np.cumsum(g.S)[:-1])]); g.M[fc] = len(g.names) - 1; g = g.split(lambda n: n == '~')[0]
    for x, x0, x1 in ((-.036, -.0555, -.018), (0, -.018, .018), (.036, .018, .0555)):  # front face with a bored hole
        zc = .0145; R = .0106; an = np.unique(np.round(np.concatenate([np.arange(32) / 32 * TAU, [math.atan2(b - zc, a - x) % TAU for a in (x0, x1) for b in (.002, .028)]]), 6)); co, si = np.cos(an), np.sin(an)
        k = np.minimum(np.where(co > 0, x1 - x, x - x0) / np.maximum(np.abs(co), 1e-9), np.where(si > 0, .028 - zc, zc - .002) / np.maximum(np.abs(si), 1e-9)); rows = [(k, -.026), (R + .0006 + 0 * k, -.026), (R + 0 * k, -.0254), (R + 0 * k, -.012), (R + 0 * k, .008), (0 * k + .0004, .010)]
        P = np.stack([np.stack([x + q * co, 0 * co + y, zc + q * si], -1) for q, y in rows]); U = np.stack([np.stack([P[i][:, 2] + rows[i][1] * .3, P[i][:, 0] + .3], -1) for i in range(len(rows))]); f = grid(P, np.concatenate([U, U[:, :1]], 1), 'pine', True); n = normals(f); g.join(f if n[:len(an), 1].mean() < 0 else flipf(f))
    for x in (-.036, 0, .036):
        g.join(ring(.0118, .0016, 'pine', 24, 6).tf(rot=(90, 0, 0)).tf((x, -.0258, .0145)))
        g.join(tube(spline([(x - .010, .018, .030), (x - .011, .005, .044), (x - .010, -.012, .041), (x - .009, -.016, .029)], 18), .0009, 6, 'iron'), tube(spline([(x + .010, .018, .030), (x + .011, .005, .044), (x + .010, -.012, .041), (x + .009, -.016, .029)], 18), .0009, 6, 'iron')); t = np.linspace(0, TAU * 4, 50); g.join(tube(np.stack([x - .010 + t / t[-1] * .020, .018 + .0036 * np.cos(t), .0335 + .0036 * np.sin(t)], -1), .0008, 5, 'iron')); g.join(tube(spline([(x, -.010, .043), (x + .002, -.014, .037), (x, -.020, .0305)], 10), .0006, 5, 'string'))
        g.join(tube([(x - .0105, -.012, .0405), (x + .0105, -.012, .0405)], .0009, 6, 'iron'))
    return g
@asset
def mousetrap(): return dict(body=_trap())


# ---------- library
def leg(H, r, mat='mahogany', seg=28):
    """turned leg, height H and greatest radius r in mm"""
    k = r; f = lambda a, b: (k * a, H * b)
    return lathe([(0, 0), (k * .5, 0, 1)] + soft([f(.55, .004), f(.72, .025), f(.5, .055), f(.42, .075)], 12) + [(k * .62, H * .08, 1), (k * .62, H * .092, 1)] + soft([f(.48, .097), f(.62, .13), f(.86, .185), f(.72, .235), f(.46, .27)], 18) + [(k * .86, H * .278, 1.5), (k * .86, H * .302, 1.5)] + soft([f(.5, .31), f(.44, .36), f(.56, .48), f(.80, .62), f(.93, .70), f(.78, .755), f(.5, .785)], 26) + [(k * .94, H * .795, 2), (k * .94, H * .81, 2), (k * .8, H * .82, 1), (k, H * .835, 2), (k, H, 1), (0, H)], seg, mat)


def _globe(sphere_mat, R, scale, cz, hr, name, woodm='mahogany', nleg=4):
    """R sphere radius, cz centre height, hr outer radius of the horizon ring"""
    g = G(); s = lathe([(R * 1000 * math.cos(math.radians(a)) if abs(a) < 90 else 0, R * 1000 * math.sin(math.radians(a))) for a in np.linspace(-90, 90, 49)], 96, sphere_mat, uv='unit', v0=0, v1=1, n=1); lat = np.arcsin(np.clip(s.V[:, 2] / R, -1, 1)); s.UV[:, 1] = .5 + lat[s.L] / math.pi
    k = scale; g.join(lathe([(hr * 1000 - 48 * k, cz * 1000 - 7 * k), (hr * 1000 - 5 * k, cz * 1000 - 7 * k, 3 * k), (hr * 1000, cz * 1000 - 3 * k, 2 * k), (hr * 1000 - 1 * k, cz * 1000 + 4 * k, 2 * k), (hr * 1000 - 5 * k, cz * 1000 + 6 * k, 1.5 * k), (hr * 1000 - 47 * k, cz * 1000 + 6 * k, 1), (hr * 1000 - 48 * k, cz * 1000 - 7 * k)], 96, lambda r, z, kk: 'paper' if z > cz + .0058 * k and r < hr - .006 * k else woodm))
    L = hr - .024 * k
    for i in range(nleg): a = (i + .5) * TAU / nleg; g.join(leg((cz * 1000 - 5 * k), 17 * k, woodm).tf((L * math.cos(a), L * math.sin(a), 0)).setvar(0)); g.join(box((L, .020 * k, .016 * k), .002 * k, woodm, (0, 0, 0), sub=2).tf((L / 2, 0, cz * .10)).tf(rot=(0, 0, math.degrees(a))))
    g.join(lathe([(0, cz * 60), (22 * k, cz * 60, 3), (26 * k, cz * 100, 4), (14 * k, cz * 150, 5), (10 * k, cz * 200, 5), (15 * k, cz * 1000 - (R + .016 * k) * 1000 - 8 * k, 4), (15 * k, cz * 1000 - (R + .012 * k) * 1000, 1), (0, cz * 1000 - (R + .012 * k) * 1000)], 28, woodm)); mr = R + .011 * k; g.join(ring(mr, .0072 * k, 'brass', 96, 10, flat=1., ry=None).tf(sc=(1, 1, 1)).tf(rot=(90, 0, 0)).tf((0, 0, cz)))
    ax = 23.5 if name == 'globe' else 40; d = np.array([math.sin(math.radians(ax)), 0, math.cos(math.radians(ax))])
    for q in (-1, 1): g.join(tube([d * q * (R - .001) + [0, 0, cz], d * q * (mr + .012 * k) + [0, 0, cz]], .0032 * k, 10, 'brass', round_ends=True))
    g.join(lathe([(0, 0), (16 * k, 0, 1), (16 * k, 1.4 * k, .5), (0, 1.6 * k)], 28, 'brass').tf((0, 0, R + .002 * k)).tf(rot=(0, ax, 0)).tf((0, 0, cz)))
    return g, s, ax
@asset
def globe():
    g, s, ax = _globe('globe', .170, 1.0, .395, .225, 'globe'); return dict(body=g, parts={'sphere': (s.tf(rot=(0, 0, 200)), (0, 0, .395), 'local Z', 'spins on its own Z, tilted 23.5 degrees', (0, ax, 0))})
@asset
def globe_celestial():
    g, s, ax = _globe('celestial', .076, .5, .176, .102, 'cel', 'ebony', 3); return dict(body=g, parts={'sphere': (s, (0, 0, .176), 'local Z', 'spins on its own Z', (0, ax, 0))})


def _hourglass(H=188, R=43, mat='mahogany', s=1.):
    g = G()
    for z, f in ((0, 0), (H, 1)): q = lathe([(0, 0), (R - 3, 0, 2), (R, 3, 2), (R - 1, 6, 1), (R - 3, 7, 1), (R - 3, 9, 1), (R - 8, 11, 3), (0, 11)], 48, mat); g.join(q.tf(rot=(180 if f else 0, 0, 0)).tf((0, 0, z * .001)))
    for i in range(4): a = (i + .5) * math.pi / 2; p = lathe([(0, 10), (4.4, 10, .6), (4.4, 13, .6)] + soft([(2.6, 14), (4.6, 20), (3.0, 28), (2.9, 40), (4.2, H * .40), (4.3, H * .46)], 16) + [(5.4, H * .485, .8), (5.4, H * .515, .8)] + soft([(4.3, H * .54), (4.2, H * .60), (2.9, H - 40), (3.0, H - 28), (4.6, H - 20), (2.6, H - 14)], 16) + [(4.4, H - 13, .6), (4.4, H - 10, .6), (0, H - 10)], 16, mat); g.join(p.tf(((R - 8) * .001 * math.cos(a), (R - 8) * .001 * math.sin(a), 0)))
    c = H / 2; b = 27; half = soft([(9, 11), (19, 13), (b - 1, 26), (b, 40), (b - 5, 59), (13, c - 17), (4.4, c - 5.5), (2.4, c)], 34); pr = half + [(r, H - z) for r, z in half[::-1][1:]]; g.join(lathe(pr, 48, 'glass_thin', n=8).warp(.0004, 30, 2)); g.join(ring(.0042, .0022, 'string', 20, 6, z=c * .001))
    g.join(lathe([(0, 13), (17, 13.4, 3)] + soft([(20.5, 15), (b - 1.6, 26), (b - .7, 36), (b - .9, 41)], 12) + soft([(b - 3, 43), (17, 48), (8, 54.5), (3, 57.6), (0, 58)], 12), 40, 'sand')); g.join(lathe([(0, c + 1), (1.7, c + 1)] + soft([(3.6, c + 5.8), (11.6, c + 17), (18, c + 26)], 12) + soft([(17.4, c + 26.4), (9, c + 23), (0, c + 18)], 8), 32, 'sand')); g.join(tube([(0, 0, .055), (0, 0, c * .001 + .002)], .0004, 5, 'sand')); return g
@asset
def hourglass(): return dict(body=_hourglass())


@asset
def telescope():
    p = [(0, -249), (17, -249, .5), (19.5, -248, 1), (20.5, -245, 1), (20.5, -236, 1), (19, -234, 1), (19, -86, 0), (20, -85, .8), (20, -78, .8), (17, -76, 1), (15.4, -75, .5), (15.4, 30, 0), (16.4, 31, .8), (16.4, 38, .8), (13.4, 40, 1), (12.4, 41, .5), (12.4, 130, 0), (13.4, 131, .8), (13.4, 138, .8), (10.4, 140, 1), (9.8, 141, .5), (9.8, 222, 0), (12, 224, 1), (15, 240, 5), (15.5, 248, 1.5), (12, 250, 1.5), (4, 246, 1), (3.5, 243), (0, 243)]
    g = lathe(p, 48, lambda r, z, k: 'leather' if -.2335 < z < -.0865 else ('dark' if (z > .2425 and r < .0036) else 'brass')); g.join(lathe([(0, 0), (15.5, 1, 1), (16.5, 0)], 32, 'glass_lens').tf(rot=(180, 0, 0)).tf((0, 0, -.2492))); return dict(body=g.tf(rot=(0, 90, 0)).rest())


@asset
def magnifier():
    R = .044; g = ring(R, .0042, 'brass', 72, 12, flat=1.15).tf((0, 0, .006)); n = [(R * 1000 * .985, 0)]; a = np.linspace(1, 0, 9); g.join(lathe([(0, 2.2)] + [(R * 975 * q, 6 - 3.8 * (1 - q * q)) for q in a[::-1][1:]] + [(R * 975 * q, 6 + 3.8 * (1 - q * q)) for q in a[1:-1]] + [(0, 9.8)], 56, 'glass_lens', n=1))
    h = lathe([(0, 0), (4, 0, 1), (5, 6, 1), (4, 16, 1), (6.4, 18, 1), (6.4, 24, 1), (5, 26, 1), (6, 44, 14), (8.4, 88, 24), (7, 122, 8), (0, 127)], 24, lambda r, z, k: 'brass' if z < .0252 else 'ebony'); g.join(h.tf(rot=(90, 0, 0)).tf((0, -R - .002, .0072))); return dict(body=g.tf((0, .056, 0)).rest())


def key(L=.09, bow=.013, mat='iron', seed=0, fancy=0):
    """hangs from the top of its bow at the origin, lies in the XZ plane"""
    r = rng(seed); t = bow * .19; g = G(); c = -bow
    if fancy == 0: g.join(ring(bow * .95, t, mat, 30, 8, ry=bow * .8).tf(rot=(90, 0, 0)).tf((0, 0, c)))
    elif fancy == 1:
        for a in (90, 210, 330): g.join(ring(bow * .46, t * .85, mat, 22, 7).tf(rot=(90, 0, 0)).tf((bow * .52 * math.cos(math.radians(a)), 0, c + bow * .52 * math.sin(math.radians(a)))))
    else:
        g.join(ring(bow * .95, t, mat, 30, 8).tf(rot=(90, 0, 0)).tf((0, 0, c)))
        for s in (-1, 1): g.join(tube(spline([(0, 0, c - bow * .85), (s * bow * .5, 0, c - bow * .3), (s * bow * .35, 0, c + bow * .35), (0, 0, c + bow * .05)], 16), t * .6, 6, mat))
    z0 = -2 * bow + t; s = bow * .24; q = s * 1000; e = -(L - 0) * 1000; b = z0 * 1000
    g.join(lathe([(0, e), (q * .8, e, .3), (q, e + 1, .4), (q, b - 10 * bow / .013, 0), (q * 1.7, b - 8.5 * bow / .013, .4), (q * 1.7, b - 6.5 * bow / .013, .4), (q * 1.05, b - 5 * bow / .013, .4), (q * 1.5, b - 3, .5), (q * .8, b, .4), (0, b + .5)], 14, mat)); bw, bh = L * .16, L * .19; zb = -L + L * .035
    P = [(s * .5, zb), (s + bw, zb), (s + bw, zb + bh * .30), (s + bw * .62, zb + bh * .30), (s + bw * .62, zb + bh * .42), (s + bw, zb + bh * .42), (s + bw, zb + bh * .72), (s + bw * .45, zb + bh * .72), (s + bw * .45, zb + bh * .84), (s + bw, zb + bh * .84), (s + bw, zb + bh), (s * .5, zb + bh)]; g.join(plate_poly(P, s * .9, s * .12, mat)); return g.setvar(r.random())


def _keys(seed=1):
    r = rng(seed); g = G(); th = np.linspace(0, TAU, 60); R = .026; g.join(tube(np.stack([R * np.cos(th), .0008 * np.sin(th / 2), R * np.sin(th) - R], -1), .0014, 7, 'iron', closed=False)); sp = [(-34, .115, .014, 'iron', 0), (-17, .088, .012, 'steel', 1), (-6, .150, .0165, 'iron', 2), (6, .072, .010, 'brass', 0), (18, .105, .013, 'iron', 1), (31, .080, .012, 'steel', 0)]
    for i, (a, L, b, m, f) in enumerate(sp): q = math.radians(a) * .75; p = np.array([R * math.sin(q), 0, -R - R * math.cos(q)]); k = key(L, b, m, i, f).tf((0, 0, b * .28)); g.join(k.tf(rot=(r.normal(0, 3), a * .30, r.uniform(-40, 40))).tf(p + [0, (i - 2.5) * .0032, 0]))
    return g
@asset
def keys(): return dict(body=_keys(), floor=False)
@asset
def key_gold(): g = key(.042, .0066, 'gold', 1, 2); g.V[:, 2] += .021; return dict(body=g, floor=False, reach=.004)


@asset
def birdcage():
    g = G(); R = .142; n = 40; H1 = .27; m = 'brass'
    g.join(lathe([(0, 6), (R * 1000 - 6, 6, 1), (R * 1000 - 4, 0, 2), (R * 1000 + 4, 0, 2), (R * 1000 + 6, 6, 3), (R * 1000 + 3, 12, 2), (R * 1000 + 3, 34, 1), (R * 1000 + 5, 36, 1), (R * 1000 + 3, 39, 1), (R * 1000 - 1, 38, 1), (R * 1000 - 2, 12, 2), (0, 10)], 72, 'tin_green'))
    prof = spline([(R, .036), (R * .995, .14), (R * .99, H1), (R * .86, H1 + .075), (R * .52, H1 + .125), (.012, H1 + .143)], 26)
    for i in range(n):
        a = i / n * TAU; k = 14 if 8 <= (i + 4) % n < 0 else 0; g.join(tube(np.stack([prof[:, 0] * math.cos(a), prof[:, 0] * math.sin(a), prof[:, 1]], -1), .0008, 5, m, caps=False))
    for z, rr, w in ((.085, .0, .0012), (.15, 0, .0012), (.21, 0, .0012), (H1, 0, .0018), (H1 + .075, 0, .0014), (H1 + .118, 0, .0012)): q = float(np.interp(z, prof[:, 1], prof[:, 0])); g.join(ring(q + .0008, w, m, 72, 6, z=z))
    g.join(lathe([(0, H1 * 1000 + 138), (15, H1 * 1000 + 139, 1), (15, H1 * 1000 + 145, 2), (6, H1 * 1000 + 152, 3), (4, H1 * 1000 + 160, 2), (6, H1 * 1000 + 164, 2), (0, H1 * 1000 + 167)], 24, m)); g.join(ring(.013, .0018, m, 28, 7).tf(rot=(90, 0, 0)).tf((0, 0, H1 + .178)))
    g.join(tube([(-R * .98, 0, .15), (R * .98, 0, .15)], .0045, 9, 'ash')); g.join(tube(spline([(-.03, 0, .40), (-.03, 0, .27), (0, 0, .262), (.03, 0, .27), (.03, 0, .40)], 24), .0008, 5, m)); g.join(tube([(-.033, 0, .264), (.033, 0, .264)], .004, 8, 'ash'))
    a = [math.radians(-90 + d) for d in np.linspace(-20, 20, 9)]; fr = [(R + .004) * np.array([math.cos(q), math.sin(q), 0]) for q in a]; lo = [p + [0, 0, .06] for p in fr]; hi = [p + [0, 0, .165] for p in fr]; g.join(tube(np.array(lo + hi[::-1] + lo[:1]), .0014, 6, m)); [g.join(tube([l, h], .0008, 5, m)) for l, h in zip(lo, hi)]; g.join(tube([(-.004, -R - .009, .11), (.012, -R - .009, .112)], .0014, 6, m)); g.join(bowl(46, 24, None, 'pearl', 3, 2.5, seg=24).tf((.07, .05, .012)))
    return dict(body=g.warp(.0015, 8, 3))


@asset
def snuffbox():
    ol = outline(.080, .052, .02, 8, p=3.2); g = loft(ol, [(1e9, 0), (3, 0, 1), (0, 3, 3), (0, 14.4, .4), (.8, 14.8, .3), (.8, 15.2, .3), (-.3, 15.6, .4), (-.3, 21, 3), (6, 24, 4), (1e9, 25)], lambda i, z, k: 'silver' if 14.0 < z < 16.2 else 'lacquer', n=5); g.join(sphere(.0018, 'silver', (0, -.0265, .0165), 8, (2.2, 1, 1))); o2 = outline(.034, .020, .008, 8, p=2.); g.join(loft(o2, [(0, 24.4), (0, 24.9, .3), (1e9, 25.6)], 'bone')); return dict(body=g)


def card(i, back=7, bend=.0008, seed=0):
    """card lying face up, centred; i = cell in the sheet"""
    w, h, t = .0635, .0889, .00034; n, m = (7, 9) if bend < .002 else (9, 13); r = rng(seed + 50); x = np.linspace(-.5, .5, n); y = np.linspace(-.5, .5, m); X, Y = np.meshgrid(x, y); Z = bend * ((X * 2) ** 2 * r.uniform(-.4, 1) + (Y * 2) ** 2 * r.uniform(.3, 1) + X * Y * r.uniform(-2, 2)); g = G(); rc = .0005
    PX, PY = X * w, Y * h; cx, cy = np.abs(X) == .5, np.abs(Y) == .5; PX = np.where(cx & cy, np.sign(X) * (w / 2 - rc * .5), PX); PY = np.where(cx & cy, np.sign(Y) * (h / 2 - rc * .5), PY)
    for s, c in ((1, i), (-1, back)): q, k = c % 4, c // 4; U = X + .5 if s > 0 else .5 - X; UV = np.stack([(q + U * .985 + .0075) / 4, 1 - (k + 1 - (Y + .5) * .985 - .0075) / 2], -1); P = np.stack([PX, PY, Z + s * t / 2], -1); g.join(grid(P if s > 0 else P[:, ::-1], UV if s > 0 else UV[:, ::-1], 'cards'))
    ed = [(0, j) for j in range(n)] + [(j, n - 1) for j in range(1, m)] + [(m - 1, j) for j in range(n - 2, -1, -1)] + [(j, 0) for j in range(m - 2, 0, -1)]; lo = np.array([(PX[a], PY[a], Z[a] - t / 2) for a in ed]); hi = lo + [0, 0, t]; g.join(grid(np.stack([lo, hi]), np.zeros((2, len(ed) + 1, 2)) + [.02, .98], 'paper', True)); return g.setvar(0)
@asset
def cards():
    g = G(); r = rng(3)
    for k in range(20): g.join(card([4, 5, 6, 3][k % 4], bend=.0002, seed=k).tf(rot=(0, 0, r.normal(0, 1.6))).tf((-.020 + r.normal(0, .0008), .02 + r.normal(0, .0008), .0006 + k * .00042)))
    for j, (i, x, y, a) in enumerate(((6, .012, -.018, -16), (5, .026, -.012, -34), (4, .002, -.030, 6), (0, -.022, .018, 9))): g.join(card(i, bend=.0012, seed=j + 30).tf(rot=(0, 0, a)).tf((x, y, .0100 + j * .0011)))
    return dict(body=g.rest(), reach=.02)
def _card(i): return lambda: dict(body=card(i, bend=.0046, seed=i).tf(rot=(90, 0, 0)), floor=False, note='upright, face to -Y, origin at the centre')
for n_, i_ in (('card_queen', 0), ('card_king', 1), ('card_knave', 2), ('card_seven', 3)): A[n_] = _card(i_)


def letter(i, w=.176, h=.220, A=.5, B=.5, folds=(.35, -.25), skew=.25, wave=.0025, seed=0):
    """a sheet of writing paper, face up, centred: rolls along its length (no stretching), two old folds; i = cell of the letters sheet"""
    n, m, t = 19, 41, .00016; r = rng(seed + 70); u = np.linspace(-.5, .5, n); fine = np.linspace(-.8, .8, 1601); S = lambda q: 1 / (1 + np.exp(-np.clip(q, -60, 60)))
    th = A * fine * 2 + B * (fine * 2) ** 3 + folds[0] * S((fine + 1 / 6) * 260) + folds[1] * S((fine - 1 / 6) * 260); th -= th[800]; ds = (fine[1] - fine[0]) * h; cy = np.cumsum(np.cos(th)) * ds; cz = np.cumsum(np.sin(th)) * ds; cy -= cy[800]; cz -= cz[800]
    v = np.unique(np.concatenate([np.linspace(-.5, .5, m), [-1 / 6 - .004, -1 / 6 + .004, 1 / 6 - .004, 1 / 6 + .004]])); U, V = np.meshgrid(u, v); fl = np.clip((np.abs(V) - 1 / 6) / .1, 0, 1); q = V + skew * U * fl * .35; dy = np.interp(q, fine, cy) - (q - V) * h; X = U * w; Y = dy; Z = np.interp(q, fine, cz) + wave * np.sin(U * 5 + 2 * V + r.uniform(0, 6)) + wave * 1.6 * (U * 2) ** 2
    P = np.stack([X, Y, Z], -1); a = np.gradient(P, axis=1); b = np.gradient(P, axis=0); N_ = np.cross(a, b); N_ /= np.linalg.norm(N_, axis=-1, keepdims=True); g = G()
    for s, c in ((1, i), (-1, 3)): kx, ky = c % 2, c // 2; uu = U + .5 if s > 0 else .5 - U; UV = np.stack([(kx + .004 + uu * .992) / 2, 1 - (ky + 1 - (V + .5) * .992 - .004) / 2], -1); Q = P + N_ * s * t / 2; g.join(grid(Q if s > 0 else Q[:, ::-1], UV if s > 0 else UV[:, ::-1], 'letters'))
    M, K = U.shape; ed = [(0, j) for j in range(K)] + [(j, K - 1) for j in range(1, M)] + [(M - 1, j) for j in range(K - 2, -1, -1)] + [(j, 0) for j in range(M - 2, 0, -1)]; g.join(grid(np.stack([np.array([(P - N_ * t / 2)[e] for e in ed]), np.array([(P + N_ * t / 2)[e] for e in ed])]), np.zeros((2, len(ed) + 1, 2)) + [.02, .98], 'letters', True)); g.V -= (g.V.max(0) + g.V.min(0)) / 2; return g.setvar(0)
def _letter(*a, **k): return lambda: dict(body=letter(*a, **k).tf(rot=(90, 0, 0)), floor=False, note='written side to -Y, top up, curled, origin at the centre')
A['letter_a'] = _letter(0, A=.35, B=.42, folds=(.30, .22), seed=1); A['letter_b'] = _letter(1, w=.150, h=.1875, A=-.30, B=-.55, folds=(-.35, -.15), skew=-.5, seed=2); A['letter_c'] = _letter(2, w=.160, h=.200, A=.75, B=.10, folds=(.12, .30), skew=.7, seed=3)


def _tart(seed=0, lattice=False):
    """jam tart, 72 mm: pastry pressed in a fluted tin, jam set in it"""
    r = rng(seed + 9); g = lathe([(0, 0), (23, 0, 2), (26, 2, 3), (32.5, 13, 4), (35.5, 15.2, 1.6), (35.2, 17.4, 1.6), (32.0, 17.2, 2), (28.6, 13.2, 3), (24, 9.5, 5), (0, 9)], 112, 'pastry', n=5); th = np.arctan2(g.V[:, 1], g.V[:, 0]); R = np.hypot(g.V[:, 0], g.V[:, 1]); k = np.clip((R - .025) / .008, 0, 1); f = 1 + k * (.030 * np.sin(th * 18) + .010 * np.sin(th * 3 + seed) + .008 * np.sin(th * 7 + 2)); g.V[:, 0] *= f; g.V[:, 1] *= f; g.V[:, 2] += k * (.0009 * np.sin(th * 18 + .8) + .0011 * np.sin(th * 2 + seed) + .0007 * np.sin(th * 5)); g.warp(.0007, 60, seed)
    j = lathe([(0, 9.6), (27.0, 9.6), (29.4, 12.6, 1), (27.6, 13.4, 2), (17, 14.2, 8), (0, 14.6)], 64, 'jam_tart', n=6, step=.0022).warp(.0016, 110, seed + 1).warp(.0009, 260, seed + 5); g.join(j); top = j.V[j.V[:, 2] > .0122]
    for i in range(38): p = top[r.integers(len(top))]; g.join(sphere(.00062, 'peel', p + [r.normal(0, .0006), r.normal(0, .0006), -.00022], 7, (1.5, 1, .8)).setvar(r.random()))
    if lattice:
        for a in (0, 90):
            for x in (-.0155, 0, .0155):
                L = math.sqrt(.0315 ** 2 - x * x); t = np.linspace(-1, 1, 22); lift = .0010 * np.cos(t * math.pi * 2 + (a > 0) * math.pi); g.join(tube(np.stack([t * L, x + .0006 * np.sin(t * 4 + x * 200), .0150 + lift + .0010 * np.abs(t) ** 6], -1), .0013, 10, 'pastry', up=(0, 0, 1), flat=2.5, round_ends=True).tf(rot=(0, 0, a + 12)))
    g.V[:, 2] -= .0085; return dict(body=g.setvar(r.random()), floor=False, reach=.012, note='jam side up (+Z), origin at the centre')
A['tart_a'] = lambda: _tart(1); A['tart_b'] = lambda: _tart(4, True)


def _king(mat='bone', seed=0):
    g = lathe([(0, 0), (16, 0, 1), (17, 3, 1.5), (15.5, 7, 2), (12, 9, 1), (13, 11, 1), (8, 16, 4), (5.4, 30, 14), (6.2, 47, 6), (9.5, 49, 1), (10, 51, 1), (6, 54, 1.5), (8, 57, 1.2), (6.6, 59, 1), (9.5, 71, 6), (10.4, 73, 1), (8, 76, 2), (3, 80, 2), (2, 82, 1), (0, 82)], 40, mat); s = plate_poly([(-.0014, .080), (.0014, .080), (.0012, .0845), (.0042, .0838), (.0042, .0875), (.0012, .0868), (.0016, .091), (-.0016, .091), (-.0012, .0868), (-.0042, .0875), (-.0042, .0838), (-.0012, .0845)], .0026, .0004, mat); return g.join(s).setvar(seed)
@asset
def chess_king(): return dict(body=_king())
def _knight(mat='bone_red'):
    g = lathe([(0, 0), (14, 0, 1), (15, 3, 1.5), (13.5, 7, 2), (10.5, 9, 1), (11.5, 11, 1), (8, 14, 2), (0, 14.5)], 36, mat); P = spline([(-.0095, .0135), (-.0100, .024), (-.0078, .035), (-.0062, .043), (-.0030, .051), (.0012, .0565), (.0020, .0605), (.0040, .0565), (.0085, .0525), (.0140, .0440), (.0165, .0405), (.0150, .0370), (.0115, .0375), (.0075, .0385), (.0060, .0365), (.0085, .0300), (.0098, .022), (.0090, .0135)], 54); h = plate_poly([tuple(p) for p in P], .0118, .0030, mat, 4)
    z = h.V[:, 2]; x = h.V[:, 0]; k = np.interp(z, [.014, .030, .044, .060], [1.15, .95, .80, .32]) * np.interp(x, [-.01, .004, .016], [.85, 1, .55]); h.V[:, 1] *= k; g.join(h)
    for s in (-1, 1): g.join(sphere(.0012, mat, (.0062, s * .0043, .0490), 8), tube(spline([(.0040, s * .0036, .0535), (.0010, s * .0032, .0585), (.0018, s * .0022, .0610)], 8), .0011, 6, mat, round_ends=True))
    for i in range(7): u = i / 6; g.join(tube(spline([(-.0062 - .0032 * (1 - u) + .002 * u, -.0046 + .0014 * u, .022 + u * .030), (-.0088 - .0016 * (1 - u) + .003 * u, 0, .0235 + u * .031), (-.0062 - .0032 * (1 - u) + .002 * u, .0046 - .0014 * u, .022 + u * .030)], 9), .0011, 6, mat))
    return g
@asset
def chess_knight(): return dict(body=_knight())


@asset
def thimble():
    g = lathe([(8.6, 0, .3), (9.2, .4, .5), (9.0, 1.4, .4), (8.4, 1.8, .3), (8.2, 6, 3), (6.9, 18, 4), (4.6, 22.2, 3), (0, 23), ], 72, 'silver', step=.0005); r = np.hypot(g.V[:, 0], g.V[:, 1]); th = np.arctan2(g.V[:, 0], g.V[:, 1]); z = g.V[:, 2]; d = (np.sin(th * 18 + np.round(z / .0011) * math.pi) * np.sin(z / .0011 * math.pi) > .35) * (z > .0070) * .00018; g.V[:, 0] *= 1 - d / (r + 1e-5) * (r > .001); g.V[:, 1] *= 1 - d / (r + 1e-5) * (r > .001); g.join(lathe([(0, 22), (4, 21.2, 3), (6.2, 17.4, 4), (7.5, 6, 3), (7.8, .3, .3), (8.6, 0)][::1], 40, 'silver'));
    i = g; return dict(body=i)


@asset
def compass():
    g = lathe([(0, 0), (28, 0, 1), (30.5, 2, 2), (31, 7, 2), (30.5, 13, 1), (31.2, 14, .7), (31, 17, 1), (28.5, 17.6, .8), (27.6, 16, .6), (27.4, 6, .5), (26.8, 5.4)], 72, 'brass', n=5); g.join(lathe([(26.9, 5.4), (0, 5.5)], 48, 'dial', uv='planar', v0=0, v1=.0280)); g.join(lathe([(0, 5), (2.2, 5.4, .4), (1.1, 8, .5), (0, 9.4)], 14, 'brass')); g.join(lathe([(27.8, 15.2), (18, 16.0, 30), (0, 16.3)], 48, 'glass_lens')); g.join(ring(.0075, .0013, 'brass', 24, 7).tf(rot=(0, 0, 0)).tf((0, .0385, .008))); g.join(tube([(0, .030, .008), (0, .0335, .008)], .003, 10, 'brass'))
    n = plate_poly([(0, .0225), (.0024, 0), (0, -.0225), (-.0024, 0)], .0007, .0002, 'steel').tf(rot=(-90, 0, 0)); n.join(lathe([(0, .3), (3, .3, .3), (3, 1.0, .4), (0, 1.8)], 16, 'brass')); return dict(body=g, parts={'needle': (n.tf(rot=(0, 0, 0)), (0, 0, .0090), 'Z', 'swings', (0, 0, 14))})


@asset
def medicine_bottle():
    return dict(body=_med())
def _med(seed=1, mat='glass_aqua', tag=True):
    ol = outline(.049, .030, .0065, 6); g = loft(ol, [(1e9, 5), (6, 3, 2), (1.6, 0, 1), (0, 2, 1.5), (.2, 40, 0), (0, 70, 3), (5, 80, 6)], mat); g.join(loft(ol, [(5, 80), (5.0, 80.1)], mat));
    n = lathe([(9.6, 79.6), (8.6, 82, 3), (8.0, 97, 2), (12.0, 99, 1.4), (12.0, 102, 1.4), (7.4, 103.6, 1), (6, 101, 1), (6, 90)], 36, mat); r = np.clip((.082 - n.V[:, 2]) / .0026, 0, 1); n.V[:, 0] *= 1 + r * .85; g.join(n); g.join(loft(ol, [(1e9, 6), (6, 5, 2), (2.4, 5, 2), (2.2, 46, 0), (1e9, 46.6)], 'physic'))
    g.join(lathe([(0, 90), (5.2, 90, .5), (6.0, 103, .6), (8.6, 104.5, 1.6), (9.4, 111, 4), (5.5, 117.5, 4), (0, 118.5)], 28, 'glass_clear')); g.warp(.0004, 25, seed)
    if tag:
        t = np.arange(30) / 30 * TAU; g.join(tube(np.stack([.0092 * np.cos(t), .0092 * np.sin(t), .0885 + .0006 * np.sin(3 * t)], -1), .0006, 5, 'string', closed=True)); P = spline([(.004, -.0085, .088), (.013, -.017, .083), (.019, -.0185, .072)], 14); g.join(tube(P, .0006, 5, 'string'))
        n_, m_ = 7, 6; u, v = np.meshgrid(np.linspace(0, 1, n_), np.linspace(0, 1, m_)); w = .021 * (1 - .45 * np.clip(v - .82, 0, 1) * 5); X = np.stack([.0195 + (u - .5) * w + .001 * v, -.0205 + .0035 * np.sin(u * 2.6) * (1 - v) - .001 * v, .032 + .042 * v], -1); q = grid(X, np.stack([u * .02, v * .04], -1), 'paper'); b = grid(X[:, ::-1] + [0, .0003, 0], np.stack([u * .02, v * .04], -1), 'paper'); g.join(q, b)
    return g


@asset
def spectacles():
    g = G(); m = 'steel'
    for s in (-1, 1): g.join(ring(.0205, .0011, m, 48, 7, ry=.0165).tf(rot=(80, 0, 0)).tf((s * .030, -.045, .0170))); g.join(lathe([(0, -.4), (12, -.3, 4), (20, 0, .2), (12, .5, 4), (0, .7)], 32, 'glass_lens').tf(sc=(1, .8, 1)).tf(rot=(80, 0, 0)).tf((s * .030, -.045, .0170)))
    g.join(tube(spline([(-.0105, -.0455, .021), (-.006, -.049, .0275), (0, -.0505, .0295), (.006, -.049, .0275), (.0105, -.0455, .021)], 20), .0011, 7, m))
    for s in (-1, 1): g.join(box((.003, .004, .006), .0006, m, (s * .0515, -.0445, .0175))); g.join(tube(spline([(s * .0515, -.043, .0175), (s * .055, .000, .012), (s * .050, .035, .006), (s * .046, .052, .0012)], 26), .0010, 7, m)); g.join(ring(.0042, .0010, m, 20, 6).tf((s * .0455, .0565, .0012)))
    return dict(body=g.rest())


def quill(L=.25, seed=1):
    g = G(); r = rng(seed); c = spline([(0, 0, 0), (.004, 0, .08), (.022, 0, .17), (.062, .004, .25)], 60) * [1, 1, L / .25]; g.join(tube(c, np.interp(np.linspace(0, 1, 60), [0, .02, .3, 1], [.0005, .0019, .0017, .0004]), 7, 'bone')); P, T, N_, B = frames(c, (0, 1, 0)); n = 150
    for s in (-1, 1):
        k = 0
        for i in range(n):
            u = .30 + .69 * i / n; j = u * 59; a = int(j); f = j - a; p = P[a] * (1 - f) + P[min(a + 1, 59)] * f; t = T[a]; q = N_[a] * s; w = (.017 if s > 0 else .0095) * min(1, ((u - .28) / .10)) ** .7 * min(1, (1.03 - u) / .16) ** .5 * r.uniform(.92, 1.05)
            if r.random() < .03: k = 4
            if k: k -= 1; w *= .72
            v = np.linspace(0, 1, 5); C = p + (q[None] * v[:, None] + t[None] * (v ** 1.4 * .95)[:, None]) * w + np.array([0, 1, 0]) * (.0025 * v ** 2)[:, None]; h = T[a] * .00092 * (1.12 - v ** 3 * .5)[:, None]; X = np.stack([C - h, C + h], 0); g.join(grid(X if s < 0 else X[::-1], np.zeros((2, 5, 2)), 'feather'))
    return g
@asset
def quill_inkwell():
    g = bottle(52, 24, 13, .62, .72, 'glass_clear', .45, 'ink', False, 2, 48, 'flat', 7, 3, True); g.join(lathe([(0, 0), (43, 0, 1), (45, 4, 2), (42, 8, 1), (38, 8.6, 1), (36, 6, 2), (0, 6)], 56, 'pearl').tf((0, 0, 0)));
    q = g; ink = q; g2 = bottle(52, 24, 13, .62, .72, 'glass_clear', .45, 'ink', False, 2, 48, 'flat', 7, 3, True).tf((0, 0, .0061)); base = lathe([(0, 1), (40, 1, 1), (41, 0, 1), (44, 0, 1), (45, 4, 2), (43, 9, 1), (39, 9.4, 1), (37, 6, 2), (0, 6)], 56, 'pearl').warp(.0005, 15, 3); return dict(body=base.join(g2, quill(.235).tf(rot=(0, 13, 25)).tf((-.004, -.002, .0125))))


@asset
def mirror():
    w, h = .5, .7; pr = np.array(fillet([(0, 0), (0, .016, .002), (.006, .020, .003), (.010, .0145, .002), (.018, .030, .010), (.032, .033, .006), (.042, .018, .006), (.046, .021, .002), (.050, .021, .002), (.052, .013, .001), (.056, .010, .001), (.056, .004)], 4)); cor = [(-w / 2, -h, 1, 1), (w / 2, -h, -1, 1), (w / 2, 0, -1, -1), (-w / 2, 0, 1, -1)]; g = G(); mt = lambda i: 'gilt'
    for k in range(4):
        a, b = cor[k], cor[(k + 1) % 4]; n = 12; R = []; L = math.hypot(b[0] - a[0], b[1] - a[1])
        for i, (ins, dep) in enumerate(pr): A_ = np.array([a[0] + a[2] * ins, -dep, a[1] + a[3] * ins]); B_ = np.array([b[0] + b[2] * ins, -dep, b[1] + b[3] * ins]); R.append(A_ + (B_ - A_) * np.linspace(0, 1, n)[:, None])
        R = np.array(R); UV = np.stack(np.broadcast_arrays(np.arange(len(pr))[:, None] * .004 + k * .2, np.linspace(0, L, n)[None]), -1); lab = ['mahogany' if .0105 < (pr[i][0] + pr[i + 1][0]) / 2 < .0415 else 'gold_old' for i in range(len(pr) - 1)]; g.join(grid(R, UV, lab))
    iw, ih = w - .11, h - .11; X, Z = np.meshgrid(np.linspace(-iw / 2, iw / 2, 9), np.linspace(-h / 2 - ih / 2, -h / 2 + ih / 2, 11)); U = np.stack([X / iw + .5, (Z + h / 2) / ih + .5], -1); g.join(grid(np.stack([X, 0 * X - .0075, Z], -1), U, 'mirror')); g.join(box((w - .012, .003, h - .012), .001, 'pine', (0, -.0025, -h / 2), grain=2)); g.warp(.0006, 5, 2); g.V[:, 1] = np.minimum(g.V[:, 1], 0)
    return dict(body=g, floor=False)


# ---------- rows
def put(g, *p, rot=0, tilt=(0, 0), v=None, r=None):
    """stand g at x, y turned by rot; v = item number for its colour"""
    g.V[:, 2] -= g.V[:, 2].min(); g.tf(rot=(tilt[0], tilt[1], 0)); g.rest(); g.tf(rot=(0, 0, rot)).tf((p[0], p[1], p[2] if len(p) > 2 else 0))
    if v is not None: g.var = (g.var * .5 + v) % 1
    return g


def lie(g, x, y, rot=0, v=.3, roll=0): g.tf(rot=(0, 0, roll)).tf(rot=(0, 90, 0)); c = (g.V[:, 0].min() + g.V[:, 0].max()) / 2; g.V[:, 0] -= c; return put(g, x, y, rot=rot, v=v)


def stack(items):
    """[(G, step)] piled from z=0"""
    o = G(); z = 0
    for g, s in items: o.join(g.tf((0, 0, z))); z += s
    return o


def plates(n, D, art, seed): r = rng(seed); return stack([(plate(D * r.uniform(.99, 1.01), art if i == n - 1 or i % 3 else 'blue_c', i + seed, seg=48).tf((r.normal(0, .002), r.normal(0, .002), 0), (0, 0, r.uniform(0, 360))).setvar(r.random()), .0068) for i in range(n)])
def R_(f, seed): A[f] = seed


@asset
def row_01():
    return dict(body=G().join(put(jug(178, 42, 62, 41, 48, .36, 'pearl', 'strip_a', 1, 48), -.31, .01, rot=-24, v=.1), put(plates(6, 215, 'blue_a', 2), -.10, .00, v=.3), put(bowl(150, 70, 'strip_b', seed=3, seg=48), -.10, .002, .052, v=.4), put(cup(3, 'strip_a', seg=40), .045, -.055, rot=-150, v=.5), put(stack([(bowl(150 - i * 4, 70, ('strip_c', 'strip_b', None)[i], seed=i, seg=48).setvar(i * .3), .024) for i in range(3)]), .165, .02, v=.2), put(jug(132, 34, 46, 32, 37, .35, 'cream', None, 5, 48, hw=15), .315, -.01, rot=160, v=.8), lie(cup(6, 'strip_d', hand=True, seg=40), .238, -.108, 215, .35, 90)))


def edge(D, art, x, y, seed, lean=13, rz=0): return put(plate(D, art, seed, seg=60).tf(rot=(90 - lean, 0, 0)), x, y, rot=rz, v=(seed * .37) % 1)
@asset
def row_02():
    g = G();
    for i, (D, a, x, y, l, rz) in enumerate(((250, 'blue_a', -.340, .030, 12, 0), (246, 'blue_b', -.072, .031, 12, 0), (254, 'brown_d', .200, .030, 12, 0), (205, 'blue_c', -.205, -.008, 13, 0), (180, 'blue_c', .060, -.010, 14, 0), (228, 'pearl', .345, -.006, 12.5, 0), (150, 'blue_a', .425, -.046, 15, 3))): g.join(edge(D, a, x, y, i + 1, l, rz))
    return dict(body=g, note='plates lean back: put it against a back board')


@asset
def row_03():
    return dict(body=G().join(put(jar(205, 50, 58, 44, 49, 18, 5, 'white', seed=1, seg=48).join(cloth(.0505, .206, .012, .045, .036, 1, 'cloth', clear=(.059, .024))), -.305, .015, v=.1), put(jar(150, 42, 47, 38, 42, 14, 5, 'cream', seed=2, seg=48).join(label(.0476, .062, .062, .042, 6, seed=1)), -.195, -.02, rot=8, v=.5), put(jar(118, 50, 61, 47, 52, 12, 5, 'brown', seed=3, seg=48), -.075, .012, v=.7), lie(jar(135, 38, 43, 34, 38, 14, 5, 'white', seed=4, seg=48), .075, -.030, 24, .9), put(crock(172, 63, 'salt_tan', 'salt_brown', .6, 5, 7, False, 48), .095, .062, v=.3), put(jar(188, 46, 53, 40, 45, 16, 5, 'salt_grey', seed=6, seg=48).join(cloth(.0465, .189, .012, .041, .032, 6, 'sacking', clear=(.054, .024))), .225, .008, v=.2), put(jar(98, 36, 40, 33, 37, 10, 4, 'cream', seed=7, seg=40), .330, -.012, v=.65)))


@asset
def row_04():
    B = [(bottle(285, 37, 14, .58, .76, seed=11, seg=40), -.255, .02, .1), (bottle(238, 35, 14, .6, .82, 'glass_brown', .5, 'ink', seed=12, lipk='flat', punt=8, seg=40), -.165, -.012, .3), (bottle(170, 30, 12, .6, .74, 'glass_clear', .4, 'oil', seed=13, lipk='flat', punt=8, seg=40), -.085, .03, .5), (bottle(268, 40, 14, .56, .74, seed=14, seg=40, cork=False, fill=.2), -.005, .035, .8), (bottle(120, 26, 10, .62, .78, 'glass_blue', 0, seed=15, lipk='flat', punt=4, seg=32), .055, -.045, .2), (bottle(215, 34, 13, .6, .76, 'glass_aqua', .3, 'oil', seed=16, lipk='flat', punt=10, seg=40), .100, .028, .6)]; g = G()
    for b, x, y, v in B: g.join(put(b.lean(rng(int(v * 100)).normal(0, .012)), x, y, v=v))
    return dict(body=g.join(lie(bottle(245, 34, 13, .58, .78, 'glass_green', .0, seed=17, seg=40), .205, -.052, 160, .4), put(bottle(150, 40, 13, .5, .74, 'glass_aqua', 0, seed=18, lipk='flat', punt=14, seg=40, shrd=30), .235, .04, v=.9)))


@asset
def row_05():
    return dict(body=G().join(put(tin(100, 100, 165, 'japan', seed=1), -.205, .015, rot=5, v=.1), put(tin_r(47, 128, 'tin_green', 2, handle_=True), -.098, .02, v=.4), put(tin(84, 62, 88, 'tin_red', seed=3, knob=False, art=False), -.02, -.028, rot=-9, v=.6), put(tin(120, 80, 150, 'tin_cream', seed=4, knob=False, art=False).join(label(4., .068, .080, .050, 7, seed=3, flat=True).tf((0, 3.9582, 0))), .075, .035, rot=3, v=.3), lie(tin_r(33, 92, 'tinplate', 5, rings=False), .130, -.05, 70, .7), put(tin_r(56, 104, 'tinplate', 6), .212, .012, v=.8), put(tin_r(40, 46, 'japan_plain', 7, rings=False), .212, .012, .1075, v=.2)))


@asset
def row_06():
    pan = saucepan(178, 92, 'copper', 1, .165); return dict(body=G().join(put(kettle(2, 'copper'), -.26, .01, rot=-28, v=.2), put(pan, -.02, .02, rot=-22, v=.5), put(saucepan(140, 72, 'copper_old', 2, .15), -.03, .024, .094, rot=-34, v=.8), put(mould(3), .185, .035, v=.4), put(mould(4, 'copper_old', 72, 70).tf(sc=(.72, .72, .8)), .155, -.062, v=.7), put(saucepan(196, 60, 'copper_old', 5, .02).tf(rot=(80, 0, 0)), .335, .045, rot=-6, v=.3), lie(mould(6, 'copper', 72, 80).tf(sc=.7), .320, -.045, 215, .6)))


def folded(w, d, n, mat, seed):
    """a pile of folded cloths: soft slabs with their folds showing at the front"""
    g = G(); r = rng(seed); z = 0
    for i in range(n):
        k = 2; t = r.uniform(5.2, 6.6); pr = [(1e9, 0), (3.4, 0, 1.2)]
        for j in range(k): q = r.uniform(0, 2.2); pr += [(1.1 + q, j * t + t * .16, .8), (.1 + q, j * t + t * .5, 1.6), (1.1 + q, j * t + t * .84, .8), (3.8 + q * .5, (j + 1) * t - .08, .2)]
        ww, dd = w * r.uniform(.94, 1), d * r.uniform(.94, 1); c = loft(outline(ww, dd, .015, 7), pr[:-1] + [(4.5, k * t + .1, 1.5), (16, k * t + .7, 5), (1e9, k * t + 1.0)], mat, n=4); top = c.V[:, 2] > k * t * .001 - .0004; c.V[:, 2] -= .0035 * (np.clip(np.abs(c.V[:, 0]) / ww * 2, 0, 1) ** 6 + np.clip(np.abs(c.V[:, 1]) / dd * 2, 0, 1) ** 6) * (1 if i else .15) * np.clip(c.V[:, 2] / .004, 0, 1); c.warp(.0036, 15, seed * 7 + i)
        me = np.repeat(np.arange(len(c.S)), c.S); c.UV[:, 0] += r.uniform(0, 1); lv = c.V[c.L]; up = np.abs(normals(c)[c.L][:, 2]) > .8; c.UV[up] = lv[up][:, :2] + r.uniform(0, 1, 2); g.join(c.tf(rot=(0, 0, r.normal(0, 2.0))).tf((r.normal(0, .003), r.normal(0, .003), z))); z += k * t * .001 + .0004
    return g
@asset
def row_07():
    b = _basket(.125, .092, .105, 'willow', 3, False, 24); r = rng(4)
    for i in range(9): b.join(egg(i, 'egg_b' if i % 4 else 'egg_w').tf(rot=(90, 0, r.uniform(0, 360))).tf((r.uniform(-.075, .075), r.uniform(-.045, .045), .072 + .018 * (i % 2))))
    f1 = folded(.17, .15, 3, 'gingham', 2); h1 = np.ptp(f1.V[:, 2]) - .0025; f2 = folded(.155, .135, 2, 'cloth', 3); h2 = h1 + np.ptp(f2.V[:, 2]) - .0025
    return dict(body=G().join(put(_basket(.095, .080, .165, 'willow_old', 5, False, 20, .08).warp(.004, 7, 1), -.245, .01, v=.3), put(b, .005, .005, rot=6, v=.1), put(f1, .225, .015, rot=-7, v=.5), put(f2, .222, .012, h1, rot=5, v=.8), put(_twine(.030, 5), .215, .0, h2, v=.4)))


@asset
def row_08():
    return dict(body=G().join(put(_mortar('white', 5), -.215, .015, rot=30, v=.2), put(bottle(112, 24, 9, .62, .78, 'glass_brown', .5, 'ink', seed=3, lipk='flat', punt=4, shrd=9, seg=36), -.115, .03, v=.3), put(bottle(86, 21, 9, .62, .78, 'glass_blue', 0, seed=4, lipk='flat', punt=4, shrd=9, seg=36), -.085, -.03, v=.6), put(A['snuffbox']()['body'], .000, -.045, rot=20, v=.1), put(jar(112, 38, 43, 34, 38, 10, 4, 'pearl', seed=4, seg=48).join(label(.0436, .048, .058, .038, 7, seed=1)), .005, .035, v=.5), put(jar(104, 38, 43, 34, 38, 10, 4, 'pearl', seed=5, seg=48).join(label(.0436, .045, .058, .038, 5, seed=2)), .100, .030, rot=-14, v=.7), put(tin_r(30, 58, 'brass', 3, rings=False), .085, -.045, v=.2), put(_med(2), .185, -.005, rot=-10, v=.4), put(bottle(160, 27, 10, .6, .74, 'glass_clear', .55, 'physic', seed=8, lipk='flat', punt=5, shrd=12, seg=36), .245, .03, v=.8), lie(bottle(90, 20, 8, .62, .78, 'glass_aqua', 0, seed=9, lipk='flat', punt=4, shrd=9, seg=36), .235, -.052, 15, .5)))


@asset
def row_09():
    L = [(preserve(146, 41, 'glass_clear', .88, 'jam_red', 'gingham', 11, 1, seg=40), -.200, .012, .1, 4), (preserve(130, 38, 'glass_clear', .9, 'plum', 'cloth', 12, 0, seg=40), -.112, -.012, .4, -9), (preserve(158, 43, 'glass_aqua', .85, 'jam_amber', 'gingham_red', 13, 3, seg=40), -.018, .018, .6, 6), (preserve(112, 36, 'glass_clear', .55, 'jam_red', None, 14, None, seg=40), .062, -.030, .2, 0), (preserve(150, 41, 'glass_clear', .9, 'jam_amber', 'cloth', 15, 6, bits=('pickle', .012), seg=40), .110, .040, .8, 12), (preserve(136, 39, 'glass_clear', .8, 'plum', 'gingham', 16, 0, seg=40), .200, .000, .3, -5)]; g = G()
    for p, x, y, v, a in L: g.join(put(p, x, y, rot=a, v=v))
    return dict(body=g)


@asset
def row_10():
    t, l = _teapot('slip', 3); t.join(l.tf((0, 0, .121))); return dict(body=G().join(edge(240, 'blue_b', -.365, .055, 3, 12), put(jug(150, 38, 52, 36, 42, .36, 'cream', None, 7, 48, hw=17), -.385, -.035, rot=-30, v=.4), put(t, -.12, .0, rot=18, v=.2), edge(235, 'brown_d', .06, .062, 4, 11), put(cup(8, 'strip_d', seg=40), .075, -.040, .018, rot=-30, v=.3), put(plate(140, 'blue_c', 6, seg=48), .075, -.040, v=.35), put(jug(208, 48, 66, 40, 47, .38, 'pearl', 'strip_d', 8, 48), .225, .01, rot=200, v=.6), put(plates(5, 200, 'blue_b', 9), .395, .005, v=.7), put(bowl(120, 60, 'strip_c', seed=8, seg=48), .395, .005, .046, v=.1)))


@asset
def row_11():
    g = G()
    for i, (x, y, a) in enumerate(((-.145, .03, 20), (-.052, .035, -35), (.150, .025, 160))): g.join(put(stack([(plate(142, ('blue_a', 'blue_c', 'brown_d')[i], 3 + i, seg=48).tf(sc=(1, 1, .85)), .012), (cup(i, ('strip_a', 'strip_b', 'strip_d')[i], seg=40), 0)]), x, y, rot=a, v=i * .3))
    g.join(put(stack([(cup(i + 5, 'strip_b', seg=40).tf(rot=(0, 0, 60 * i)), .034) for i in range(3)]), .052, .030, v=.5)); c = cup(9, 'strip_a', seg=40); c.V[:, 2] *= -1; c.L = np.concatenate([q[::-1] for q in np.split(c.L, np.cumsum(c.S)[:-1])]); c.UV = np.concatenate([q[::-1] for q in np.split(c.UV, np.cumsum(c.S)[:-1])]); g.join(put(c, .035, -.062, rot=-60, v=.8)); g.join(lie(cup(10, 'strip_a', seg=40), -.105, -.066, 30, .1, 90)); return dict(body=g)


@asset
def row_12():
    return dict(body=G().join(put(crock(268, 92, 'salt_tan', 'salt_brown', .56, 11, 8, True, 56), -.35, .0, v=.2), put(bottle(280, 37, 14, .58, .76, seed=21, seg=40), -.195, .035, v=.3), put(jug(236, 54, 74, 34, 39, .40, 'salt_brown', None, 6, 56, hw=24), -.075, .0, rot=40, v=.6), put(jar(140, 44, 50, 39, 43, 14, 5, 'cream', seed=9, seg=48), .055, -.042, v=.4), put(jar(232, 52, 60, 45, 50, 18, 5, 'white', seed=8, seg=48).join(cloth(.0515, .233, .013, .046, .038, 8, 'cloth', clear=(.061, .026))), .085, .055, v=.7), put(bottle(250, 36, 14, .6, .8, 'glass_brown', .4, 'ink', seed=22, lipk='flat', punt=8, seg=40), .190, -.01, v=.1), put(crock(196, 72, 'salt_grey', None, 0, 12, 7, False, 56), .315, .012, v=.5), lie(bottle(190, 29, 12, .6, .76, 'glass_aqua', 0, seed=23, lipk='flat', punt=8, seg=40), .335, -.085, 174, .8)))


@asset
def row_13(): return dict(body=G().join(put(jar(165, 42, 48, 37, 41, 14, 5, 'white', seed=13, seg=48).join(label(.0486, .072, .066, .044, 2, seed=1), cloth(.0425, .166, .011, .038, .030, 13, 'sacking', clear=(.049, .022))), -.095, .015, rot=6, v=.2), put(jar(122, 38, 44, 35, 39, 12, 4, 'green_glaze', seed=14, seg=48), .005, .025, v=.5), put(jar(148, 40, 45, 36, 40, 13, 5, 'slip', seed=15, seg=48), .100, .012, v=.8), put(_twine(.027, 8), .035, -.045, v=.3)))


@asset
def row_14(): return dict(body=G().join(put(stack([(bowl(230 - i * 26, 98 - i * 9, None, ('cream', 'white', 'slip', 'cream')[i], i + 2, 5, seg=56).setvar(i * .27), .017) for i in range(4)]), -.195, .01, v=.3), put(_spoons('white', 3, 6, 118, 50).tf(sc=.80), .005, .035, v=.6), put(_mortar('biscuit', 6).tf(sc=.85), .135, .01, rot=-40, v=.1), put(bowl(110, 54, 'strip_c', seed=9, seg=48), .255, -.012, v=.5), lie(spoon(.24, .026, 44, 'olive'), .02, -.075, 9, .4)))


@asset
def row_15():
    cb = A['candle_box']()['body']; g = G().join(put(cb, -.235, .01, rot=2, v=.2), put(_trap(), .000, -.040, rot=-14, v=.6), put(tin_r(44, 82, 'tinplate', 11), .010, .045, v=.3), put(tin(92, 66, 60, 'tin_green', seed=12, knob=False, art=False), .125, .02, rot=7, v=.5), put(tin(82, 58, 42, 'tin_red', seed=13, knob=False, art=False), .125, .022, .062, rot=-6, v=.8), put(_twine(.031, 12), .215, -.03, v=.1)); r = rng(3)
    for i in range(7): g.join(candle(.150 + r.uniform(-.004, .004), .0095, i).tf(rot=(0, 90, r.normal(0, 3))).tf((.262, .03 + (i % 4) * .0195 - .03 + (.0097 if i > 3 else 0), .0097 + (.0168 if i > 3 else 0))).setvar(r.random()))
    return dict(body=g)


@asset
def row_16():
    b = G()
    k = _keys(5).tf(rot=(90, 0, 0)); k.V[:, 2] *= .55; q = A['quill_inkwell']()['body'].tf(sc=.85)
    return dict(body=G().join(put(_hourglass(172, 40), -.205, .01, rot=20, v=.2), put(A['snuffbox']()['body'], -.105, -.04, rot=-18, v=.6), put(_med(3, 'glass_blue', True), -.105, .035, rot=8, v=.3), put(q, .0, .015, rot=-60, v=.5), put(A['thimble']()['body'], .045, -.060, v=.4), put(_king('bone', .3), .070, .028, v=.1), put(_king('bone_red', .6).tf(sc=.92), .108, -.012, v=.7), put(bottle(128, 25, 10, .62, .78, 'glass_green', 0, seed=31, lipk='flat', punt=5, shrd=9, seg=36), .155, .035, v=.8), put(k, .195, .03, rot=-24, v=.2)))


def dome():
    pass
