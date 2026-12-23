"""Lived-in things. Nothing stands within .5 m in front of us. Every group is one object, so it can be moved or hidden by its name."""
import math
import numpy as np
from geo import Geo, rng, hashnoise, spline, rot, shift, unit


def lathe_wall(prof, thick):
    """Outside profile from the foot up, then back down inside."""
    p = np.asarray(prof, float); d = np.gradient(p, axis=0); n = unit(np.stack([-d[:, 1], d[:, 0]], -1)); q = p + n * thick; q[:, 0] = np.maximum(q[:, 0], .001); q[0, 1] = max(q[0, 1], p[0, 1] + thick); return np.vstack([[[.0005, p[0, 1]]], p, (p[-1] + q[-1])[None] / 2 + [0, thick * .4], q[::-1], [[.0005, q[0, 1]]]])


def curve(pts, n=28):
    p = np.asarray(pts, float); return spline(np.c_[p, np.zeros(len(p))], n)[:, :2]


def basket(R, H, seed, lid=False, flare=1.15, n=36):
    """Coiled uprights and woven rounds: real strands."""
    g = Geo(); r = rng(50, seed); rows = int(H / .0085); a = np.linspace(0, 2 * np.pi, n * 2 + 1); prof = lambda v: R * (.80 + (flare - .80) * np.sin(v * 1.9) ** .8 / np.sin(1.9) ** .8 if False else 1) * (.78 + .34 * np.sin(np.clip(v, 0, 1) * 2.0))
    v = (np.arange(rows) + .5) / rows; dy = (np.floor(v * 7) % 3 == 1); P = np.empty((rows, len(a), 3)); up = np.where((np.arange(len(a))[None] // 1 + np.arange(rows)[:, None] * 1) % 2 == 0, 1, -1)
    rr = prof(v)[:, None] + up * .0024 + .003 * hashnoise(a[None] * 1.5 + v[:, None] * 2, 51 + seed); P[..., 0], P[..., 1], P[..., 2] = rr * np.cos(a), rr * np.sin(a), v[:, None] * H + .003 * hashnoise(a * 1.1, 52)
    mk = np.zeros((rows, len(a), 5, 3)); pat = ((np.arange(len(a))[None] // 4 + np.arange(rows)[:, None] // 3) % 3 == 0) & dy[:, None]; mk[..., 0] = pat[..., None]; g.tube(P, .0046, 5, st_id=r.random(rows), mk=mk, caps=False)
    u = np.linspace(0, 1, 9)[None]; b = (np.arange(n) / n * 2 * np.pi)[:, None]; q = prof(u); g.tube(np.stack([q * np.cos(b), q * np.sin(b), np.broadcast_to(u * H, (n, 9))], -1), .0034, 4, caps=False)
    a2 = np.linspace(0, 2 * np.pi, 49)[None]; ph = np.array([0, 2.1, 4.2])[:, None]; t = a2 * 14 + ph; q = prof(np.ones(1)) + .005 * np.cos(t); g.tube(np.stack([q * np.cos(a2), q * np.sin(a2), H + .004 + .005 * np.sin(t)], -1), .0046, 5, caps=False)
    g.lathe([(.001, .006), (R * .4, .006), (R * .79, .004)], sides=32); return g


def blanket(w, l, layers, seed, bands):
    """A folded stack: soft edges, the folds at the front, every layer a little out of line."""
    g = Geo(); r = rng(52, seed); H = .017
    for k in range(layers):
        L, W = 46, 40; u = np.linspace(-1, 1, W); v = np.linspace(0, 2 * np.pi, L); hw, hl = w / 2 * r.uniform(.95, 1.02), l / 2 * r.uniform(.94, 1.02); sag = .004 * hashnoise(u * 2.2 + k * 7, 53)
        y = hl * np.sign(np.cos(v)) * np.abs(np.cos(v)) ** .35; z = H * .56 * np.sign(np.sin(v)) * np.abs(np.sin(v)) ** .55; X = np.broadcast_to(u * hw, (L, W)); ox, oy = r.normal(0, .006, 2); bulge = 1 + .22 * np.exp(-((np.cos(v) - 1) / .25)**2)
        Z = k * H * 1.04 + H * .55 + (z * bulge)[:, None] * (1 - .5 * np.abs(u) ** 8) + sag * (k + 1) * .5 + .0025 * hashnoise(X * 11 + y[:, None] * 7 + k * 5, 54); st = np.stack([X, np.broadcast_to((np.cumsum(np.r_[0, np.hypot(np.diff(y), np.diff(z))]))[:, None] + k * .3, (L, W)), np.full((L, W), r.random())], -1)
        band = np.broadcast_to(bands(u), (L, W)); dirt = np.broadcast_to(np.exp(-np.abs(np.sin(v)) * 5)[:, None] * .5, (L, W)); g.grid(np.stack([X + ox + .004 * hashnoise(y[:, None] * 9 + k, 55), y[:, None] + oy + .005 * hashnoise(X * 8 + k * 3, 56), Z], -1), st, np.stack([band, dirt, 0 * band], -1), 0)
    return g


def drape(w, h, seed, folds, bands, W=70, H=46):
    """A cloth lying on the floor with a few soft creases."""
    g = Geo(); x = np.linspace(-w / 2, w / 2, W); y = np.linspace(-h / 2, h / 2, H); X, Y = np.meshgrid(x, y); r = rng(54, seed); Z = .0035 + 0 * X
    for _ in range(folds):
        a = r.uniform(0, np.pi); d = X * np.cos(a) + Y * np.sin(a) - r.uniform(-.2, .2) * w + .02 * hashnoise((X * np.sin(a) - Y * np.cos(a)) * 6, 57 + _); Z += r.uniform(.003, .008) * np.exp(-(d / r.uniform(.008, .02))**2) * np.clip(.5 + hashnoise((X * np.sin(a) - Y * np.cos(a)) * 4 + _, 58), 0, 1)
    e = np.minimum(w / 2 - np.abs(X), h / 2 - np.abs(Y)); Z += .004 * np.exp(-e / .01) * np.clip(hashnoise(X * 7 + Y * 9, 59), 0, 1); st = np.stack([X, Y, 0 * X + .4], -1); g.grid(np.stack([X + .004 * hashnoise(Y * 8, 60), Y + .004 * hashnoise(X * 8, 61), Z], -1), st, np.stack([bands(X / w * 2, Y / h * 2), 0 * X, 0 * X], -1), 0)
    n = 90; q = np.linspace(-w / 2, w / 2, n); u = np.linspace(0, 1, 6)[None]
    for s in (-1, 1):                                   # tassels
        ln = r.uniform(.025, .04, (n, 1)); P = np.stack([q[:, None] + .006 * hashnoise(u * 2 + np.arange(n)[:, None] * 3, 62), s * (h / 2 + u * ln), .003 + 0 * u * ln], -1); mk = np.zeros((n, 6, 4, 3)); mk[..., 0] = .5; g.tube(P, .0011, 4, mk=mk, caps=False)
    return g


def candle(H, seed):
    """Slots: 0 wax, 1 brass, 2 wick. Middle of the foot at the origin."""
    g = Geo(); r = rng(55, seed); g.lathe(curve([(.001, 0), (.044, 0), (.046, .004), (.040, .008), (.014, .012), (.010, .030), (.016, .040), (.012, .050), (.030, .056), (.032, .060), (.028, .061), (.0145, .060), (.0135, .075), (.0115, .075)], 60), sides=40, mat=1)
    z0 = .058; w = np.arange(40) / 40 * 6.2832; z = np.linspace(z0, z0 + H, 34); F = np.ones((34, 40)); Z = np.broadcast_to(z[:, None], F.shape)
    for _ in range(9):                                  # runs of wax with a bead at the end
        a0, ln, wd = r.uniform(0, 6.28), r.uniform(.2, .95) * H, r.uniform(.16, .30); da = np.angle(np.exp(1j * (w[None] - a0 - .12 * hashnoise(Z * 30, 63 + _)))); b = z0 + H - ln; F = F + .20 * np.exp(-(da / wd)**2) * (1 / (1 + np.exp(-(Z - b) / .002))) + .22 * np.exp(-(da / wd / 1.3)**2 - ((Z - b - .003) / .005)**2)
    R = .0112 * F; top = np.array([[.97, .0008], [.80, -.0005], [.45, -.0045], [.02, -.005]]); V = np.stack([R * np.cos(w), R * np.sin(w), Z], -1); V = np.concatenate([V] + [np.stack([R[-1] * k * np.cos(w), R[-1] * k * np.sin(w), np.full(40, z[-1] + d)], -1)[None] for k, d in top]); g.grid(V, mat=0, closed=True)
    m = np.array([[.034, .061], [.024, .0625], [.012, .064]]); q = m[:, :1] * (1 + .25 * hashnoise(w[None] * 1.4 + seed, 64)); g.grid(np.stack([q * np.cos(w), q * np.sin(w), m[:, 1:] * np.ones(40)], -1), mat=0, closed=True)
    g.tube(spline([(0, 0, z[-1] - .005), (0, 0, z[-1] + .004), (.0016, .0004, z[-1] + .011)], 8), .0011, 6, mat=2); return g, z[-1] + .004


def flame():
    """Height 1, foot at the origin: scaled by the scene."""
    g = Geo(); v = np.linspace(0, 1, 26); r = .20 * np.sin(np.pi * v ** .62) ** .9 * (1 - v) ** .28 + .012; r[-1] = .001; mk = np.zeros((26, 24, 3)); mk[..., 0] = v[:, None]; return g.lathe(np.c_[r, v], sides=24, mk=mk)


def petals(n, R, seed, h=.02, mats=3, lay=True):
    g = Geo(); r = rng(56, seed); u, x = np.linspace(0, 1, 6), np.linspace(-1, 1, 5)
    for i in range(n):
        ln = r.uniform(.022, .045); w = ln * r.uniform(.28, .42) * np.sin(np.pi * np.clip(u * .82 + .13, 0, 1)); c = r.uniform(-.7, .9); V = np.stack([w[:, None] * x, np.broadcast_to((u[:, None] - .5) * ln, (6, 5)), ln * c * ((u[:, None] - .5)**2 * 1.1 + (x[None]**2) * .16) + .001 * hashnoise(u[:, None] * 5 + x * 3 + i * 9, 65)], -1)
        q = R * math.sqrt(r.random()); a = r.uniform(0, 6.28); M = shift(q * math.cos(a), q * math.sin(a), r.uniform(0, h) * (1.15 - q / R) + .002) @ rot("z", r.uniform(0, 6.28)) @ rot("x", r.normal(0, .5)) @ rot("y", r.normal(0, .5)); V = V @ M[:3, :3].T + M[:3, 3]
        g.grid(V, np.stack([np.broadcast_to(x, (6, 5)), np.broadcast_to(u[:, None] * ln, (6, 5)), np.full((6, 5), r.random())], -1), np.stack([np.broadcast_to(u[:, None], (6, 5)), np.zeros((6, 5)), np.zeros((6, 5))], -1), int(r.integers(0, mats)))
    return g


def sandal(seed, mirror=1):
    """Slots: 0 leather, 1 sole."""
    g = Geo(); r = rng(57, seed); v = np.linspace(0, 1, 30); hw = .040 * np.interp(v, [0, .06, .2, .45, .72, .9, 1], [.35, .72, .84, .74, 1.08, .86, .25]); cx = mirror * np.interp(v, [0, .4, .75, 1], [0, .004, -.004, .008]); x = np.array([-1, -1, -.92, 0, .92, 1, 1.0]); lift = .012 * np.clip((v - .75) / .25, 0, 1)**2
    def slab(z0, z1, k, mat):
        V = np.stack([cx[:, None] + hw[:, None] * k * x, np.broadcast_to(v[:, None] * .265 - .13, (30, 7)), lift[:, None] + np.array([z0, z1 - .002, z1, z1 - .0015 - .002, z1, z1 - .002, z0])], -1); g.grid(V, mat=mat)
    slab(.0, .012, 1.0, 1); slab(.012, .018, .97, 0)
    for y0, y1, h, wd in ((.050, .056, .062, .026), (-.012, -.006, .066, .011), (-.078, -.074, .050, .008)):
        t = np.linspace(0, np.pi, 18); y = np.linspace(y0, y1, 18); w = np.interp(y / .265 + .49, v, hw); P = np.stack([-np.cos(t) * (w + .002) + np.interp(y / .265 + .49, v, cx), y, .012 + np.sin(t) ** .8 * h * .72 + .002 * hashnoise(t * 2, 66 + seed)], -1); q = np.linspace(-1, 1, 5)
        V = P[:, None] + np.stack([0 * q, q * wd, -.001 * q**2], -1)[None]; g.grid(np.concatenate([V, V[:, ::-1] * 1 - np.array([0, 0, .0022])], 1), mat=0, closed=True)
    return g


def drum(R=.135, H=.085):
    """Hand drum on its side: 0 skin, 1 hoop wood, 2 cord, 3 painted ring."""
    g = Geo(); p = curve([(R, 0), (R * 1.03, .015), (R * 1.035, H / 2), (R * 1.03, H - .015), (R, H)], 14); g.lathe(p, sides=64, mat=1, mk=np.full((14, 64, 3), [9, 0, .5])); g.lathe([(R * .985, H * .98), (R * .97, 0), ], sides=64, mat=1)
    rad = np.r_[np.linspace(.001, R * .62, 9), np.linspace(R * .64, R * .72, 3), np.linspace(R * .74, R, 6)]; w = np.arange(64) / 64 * 6.2832; Z = H + .004 - .0015 * np.cos(rad / R * 3) ; V = np.stack([rad[:, None] * np.cos(w), rad[:, None] * np.sin(w), np.broadcast_to(Z[:, None], (18, 64))], -1); g.grid(V[:10], closed=True, mat=0); g.grid(V[9:12], closed=True, mat=3); g.grid(V[11:], closed=True, mat=0)
    e = [(R, H + .004), (R * 1.035, H + .001), (R * 1.05, H - .012), (R * 1.052, H - .024 )]; lip = Geo().lathe(curve(e, 8), sides=64, mat=0, wob=lambda a, z: 1 + (.010 * np.sin(a * 16) * (z < H - .015))); g.add(lip)
    n = 32; a = (np.arange(n) + .5) / n * 6.2832; b = a + .10 * np.where(np.arange(n) % 2, 1, -1); z = np.linspace(0, 1, 5)[None]; an = a[:, None] * (1 - z) + b[:, None] * z; g.tube(np.stack([R * 1.055 * np.cos(an), R * 1.055 * np.sin(an), np.broadcast_to(H - .020 - z * (H - .026), an.shape)], -1), .0017, 5, mat=2, mk=np.full((n, 5, 5, 3), [9.0, 0, 0]))
    return g


def bottle(R, H, seed, steel):
    """Slots: 0 body, 1 cap, 2 water."""
    g = Geo(); k = [] if steel else [(R * (1 - .035 * (j % 2)), H * (.22 + .07 * j)) for j in range(6)]
    g.lathe(curve([(.001, .002), (R * .8, .001), (R, .008), (R, H * .18)] + k + [(R, H * .70), (R * .86, H * .80), (R * .48, H * .89), (R * .44, H * .93)], 60), sides=40, mat=0)
    if not steel: g.lathe([(.001, .004), (R * .93, .009), (R * .93, H * .52), (.001, H * .52)], sides=32, mat=2)
    g.lathe([(R * .52, H * .90), (R * .55, H * .905), (R * .55, H * .985), (R * .50, H), (.001, H)], sides=40, mat=1, wob=lambda a, z: 1 + .02 * np.sign(np.sin(a * 24))); return g


def bundle(seed, L=.75, n=85):
    """Dried leaves tied and hung by a cord. Hangs from the origin. 0 leaf, 1 cord."""
    g = Geo(); r = rng(58, seed); u = np.linspace(0, 1, 9)[None]; a = r.uniform(0, 6.28, (n, 1)); sp = r.uniform(.02, .17, (n, 1)); ln = r.uniform(.55, 1, (n, 1)) * L; q = .012 + sp * np.sin(u * 1.75) ** 1.3 + .02 * hashnoise(u * 3 + np.arange(n)[:, None] * 5, 67); an = a + .5 * hashnoise(u * 1.5 + np.arange(n)[:, None] * 7, 68)
    P = np.stack([q * np.cos(an), q * np.sin(an), -.16 - u * ln * (1 - .10 * sp / .2)], -1); d = unit(np.gradient(P, axis=1)); side = unit(np.cross(d, np.stack([np.cos(an), np.sin(an), 0 * an], -1))); nor = np.cross(side, d); w = r.uniform(.012, .034, (n, 1)) * np.sin(np.pi * np.clip(u * .93 + .05, 0, 1)) ** .7; x = np.array([-1, 0, 1.0]); f = r.uniform(.1, .9, (n, 1, 1))
    tw = (r.uniform(-1, 1, (n, 1)) * u * 1.6)[..., None]; s2 = side * np.cos(tw) + nor * np.sin(tw); n2 = np.cross(s2, d); V = P[:, :, None] + s2[:, :, None] * (w[..., None] * x)[..., None] + n2[:, :, None] * (np.abs(x) * w[..., None] * f)[..., None]; sh = V.shape[:3]
    g.grid(V, np.stack([np.broadcast_to(x, sh), np.broadcast_to((u * ln)[..., None], sh), np.broadcast_to(r.random((n, 1, 1)), sh)], -1), np.stack([np.full(sh, 6.0), np.ones(sh), np.broadcast_to(u[..., None], sh)], -1), 0)
    th = np.linspace(0, 6.2832 * 6, 90); g.tube(np.stack([.019 * np.cos(th), .019 * np.sin(th), -.155 - th / 6.2832 * .0055], -1), .003, 5, mat=1, mk=np.full((1, 90, 5, 3), [6.0, 0, 0])); g.tube(np.array([[0, 0, 0], [.002, 0, -.08], [0, .001, -.16]]), .0028, 5, mat=1, mk=np.full((1, 3, 5, 3), [6.0, 0, 0])); return g


def hammock(A, B2, sag, w, seed):
    """Between two points. 0 cloth, 1 cord."""
    g = Geo(); A, B2 = np.array(A, float), np.array(B2, float); L, W = 70, 34; t = np.linspace(.16, .84, L); u = np.linspace(-1, 1, W); axis = B2 - A; ln = np.linalg.norm(axis); side = unit(np.cross(axis, [0, 0, 1.0])); f = lambda t: A + axis * t[:, None] - np.array([0, 0, 1.0]) * (sag * 4 * t * (1 - t))[:, None]
    open_ = np.sin(np.clip((t - .135) / .73, 0, 1) * np.pi) ** .7; C = f(t); hang = (.10 * u**2 + .035 * hashnoise(u * 3 + t[:, None] * 5, 69) * (1 - open_[:, None] * .6) + .02 * np.sin(u * 21 + 2 * hashnoise(t[:, None] * 3, 70)) * (1.15 - open_[:, None])) * 1.6; V = C[:, None] + side * (u[None] * w / 2 * open_[:, None])[..., None] * .42 + np.array([0, 0, 1.0]) * (hang * (.35 + open_[:, None]) - .16 * open_[:, None])[..., None]
    st = np.stack([np.broadcast_to(u * w / 2, (L, W)), np.broadcast_to(t[:, None] * ln, (L, W)), np.full((L, W), .3)], -1); band = np.broadcast_to((u * 3.4) % 1, (L, W)); g.grid(V, st, np.stack([band, np.zeros((L, W)), np.zeros((L, W))], -1), 0)
    for e, i in ((A, 0), (B2, -1)):
        q = V[i, ::2]; s = np.linspace(0, 1, 7)[None, :, None]; P = e[None, None] * (1 - s) + q[:, None] * s; P[..., 2] -= .03 * np.sin(np.pi * s[..., 0]); g.tube(P, .0024, 4, mat=1, mk=np.full((len(q), 7, 4, 3), [6.0, 0, 0]), caps=False)
    return g


def build(m, coll, frame_spots, fine=1.0):
    r = rng(59); at = {}

    def put(g, name, mats, x, y, z=0.0, a=0.0, tilt=None):
        o = g.obj("maloca_" + name, [m[k] for k in mats], coll); o.location = (x, y, z); o.rotation_euler = tilt or (0, 0, a); at[o.name] = [round(x, 2), round(y, 2)]; return o
    # the healer's cloth, between her mat and the middle of the circle
    def band(x, y):
        d = np.hypot((x * 5) % 1 - .5, ((y * 3) % 1 - .5) * .8); return np.where(np.maximum(np.abs(x) * 1.0, np.abs(y)) > .86, .5, np.where(np.abs(d - .30) < .05, .5, np.where(d < .10, .9, 0)))
    put(drape(.86, .44, 1, 5, band), "cloth", ["cloth_low"], .02, 2.86, .001, .04)
    jug = Geo(); prof = curve([(.030, .002), (.058, .003), (.068, .020), (.074, .070), (.066, .120), (.040, .165), (.034, .195), (.040, .222)], 44); jug.lathe(lathe_wall(prof, .0032), sides=56, mat=0); k = prof[prof[:, 1] < .138]; jug.lathe(np.vstack([[.0005, .0075], np.c_[np.maximum(k[:, 0] - .0036, .001), np.maximum(k[:, 1], .0075)], [.0005, k[-1, 1]]]), sides=56, mat=1)
    jug.tube(spline([(.066, 0, .120), (.100, 0, .135), (.108, 0, .170), (.085, 0, .205), (.037, 0, .206)], 26), np.interp(np.linspace(0, 1, 26), [0, .5, 1], [.0085, .0068, .0080]), 12, mat=0); th = np.linspace(0, 6.2832 * 3, 70); jug.tube(np.stack([.0375 * np.cos(th), .0375 * np.sin(th), .180 + th * .0009], -1), .0016, 5, mat=2, mk=np.full((1, 70, 5, 3), [9.0, 0, 0])); put(jug, "jug", ["glass", "brew", "cord"], -.02, 2.90, .006, 2.3)
    for i, (x, y, H) in enumerate(((-.27, 2.84, .115), (.31, 2.90, .082))):
        g, z = candle(H, i); put(g, f"candle_{i}", ["wax", "brass", "wick"], x, y, .006, i * 2.0); o = put(flame(), f"flame_{i}", ["flame"], x, y, .006 + z); o.scale = (.030, .030, .030 + .004 * i)
        import bpy
        l = bpy.data.lights.new(f"maloca_candle_light_{i}", "POINT"); l.energy = .9; l.color = (1, .55, .22); l.shadow_soft_size = .009; q = bpy.data.objects.new(l.name, l); coll.objects.link(q); q.location = (x, y, .006 + z + .022)
    b = Geo(); b.lathe(lathe_wall(curve([(.036, 0), (.050, .004), (.082, .030), (.096, .052)], 22), .0055), sides=48, mat=3, wob=lambda a, z: 1 + .015 * np.sin(a * 2 + 1)); p = petals(int(90 * fine), .074, 3, .030); p.move(shift(0, 0, .022)); b.add(p); put(b, "petal_bowl", ["petal_rose", "petal_gold", "petal_white", "bowl"], .165, 2.79, .005); put(petals(16, .20, 4, .001), "petals_loose", ["petal_rose", "petal_gold", "petal_white"], .16, 2.70, .005)
    s = Geo(); s.lathe(lathe_wall(curve([(.020, 0), (.028, .003), (.040, .022), (.043, .040)], 16), .004), sides=36, mat=0); s.lathe([(.001, .026), (.0355, .026)], sides=30, mat=1); put(s, "small_cup", ["bowl", "brew"], -.135, 2.77, .005)
    # clay pot, baskets, drum, blankets, bottles near the healer and round the circle
    pot = Geo(); pr = curve([(.050, 0), (.090, .006), (.150, .075), (.158, .135), (.118, .200), (.088, .222), (.096, .250), (.112, .268)], 52); w = lathe_wall(pr, .009); mk = np.zeros((len(w), 72, 3)); mk[..., 0] = np.clip(1.15 - w[:, 1, None] / .16, 0, 1) * .95; pot.lathe(w, sides=72, mk=mk, wob=lambda a, z: 1 + .008 * np.sin(2 * a + z * 9) + .006 * np.sin(3 * a)); put(pot, "clay_pot", ["clay"], .64, 4.30, .0, .4)
    W = ["wicker"]; put(basket(.145, .20, 0), "basket_0", W, -.66, 4.34, .0, .3); put(basket(.115, .13, 1), "basket_1", W, 1.00, 4.50, 0, 1.1); put(basket(.17, .24, 2), "basket_2", W, -3.35, 3.05, 0, .7); put(basket(.15, .17, 3), "basket_3", W, 3.05, 1.35, 0, .2)
    put(drum(), "drum", ["skin", "rafter", "cord", "earthpaint"], -.62, 2.90, .012, .5, (.10, .03, .5)); st = Geo(); st.tube([(-.12, 0, .010), (.05, .004, .011), (.13, 0, .012)], [.0055, .0065, .009], 10, mat=0, mk=np.full((1, 3, 10, 3), [9.0, 0, .5])); put(st, "drum_stick", ["rafter"], -.50, 2.68, 0, .8)
    st1 = lambda u: np.select([np.abs(u) > .86, np.abs(np.abs(u) - .62) < .09, np.abs(u) < .12], [.9, .5, .9], 0.0); st2 = lambda u: np.where((u * 4.5) % 1 < .3, .5, np.where((u * 4.5 + .4) % 1 < .12, .9, 0.0))
    put(blanket(.46, .34, 5, 0, st1), "blanket_0", ["blanket_a"], -2.62, 1.30, 0, 1.45); put(blanket(.42, .32, 4, 1, st2), "blanket_1", ["blanket_b"], 2.55, 2.45, 0, -1.2); put(blanket(.44, .30, 3, 2, st1), "blanket_2", ["blanket_c"], -1.05, 4.15, 0, .5)
    B = ["bottle_steel", "cap", "water"]; C = ["bottle_blue", "cap", "water"]; put(bottle(.036, .25, 0, True), "bottle_0", B, 1.70, .62, 0); put(bottle(.031, .22, 1, False), "bottle_1", C, -1.72, .72, 0, .5); put(bottle(.033, .24, 2, False), "bottle_2", C, 2.48, 1.72, 0, .9); put(bottle(.036, .25, 3, True), "bottle_3", B, -2.42, 2.72, 0, .9); put(bottle(.031, .22, 4, False), "bottle_4", C, .74, 2.60, 0)
    S2 = ["leather", "sole"]; feet = ((-.62, 6.55, .15), (-.10, 6.72, -.1), (.70, 6.50, .3), (3.55, 5.60, -.6), (4.10, 5.12, -.9), (-3.70, 5.30, .5), (5.55, 3.3, -1.3))
    for i, (x, y, a) in enumerate(feet):
        g = Geo(); p = r.uniform(-.02, .05); g.add(sandal(i, 1), shift(-.055, 0, 0) @ rot("z", r.normal(0, .15))); g.add(sandal(i, -1), shift(.055, p, 0) @ rot("z", r.normal(0, .25))); put(g, f"sandals_{i}", S2, x, y, .001, a)
    # hammock and hanging bundles further back, left; one bundle by each front post
    a, b = [frame_spots[f"maloca_post_out_{k:02d}"] for k in (1, 2)]; hm = hammock((a[0] * .985, a[1] * .985, 1.75), (b[0] * .985, b[1] * .985, 1.70), .62, 1.5, 0); hm.obj("maloca_hammock", [m["hammock"], m["cord"]], coll); from frame import ZB_IN, ZB_OUT, R_IN, spot
    for i, (ang, rr, z, L) in enumerate(((140, R_IN, ZB_IN, .80), (146, R_IN, ZB_IN, .62), (38, R_IN, ZB_IN, .85), (33, R_IN, ZB_IN, .6), (103, 6.8, ZB_OUT, .55), (72, 6.8, ZB_OUT, .48), (57, 6.8, ZB_OUT, .60), (128, 6.8, ZB_OUT, .52), (24, 6.8, ZB_OUT, .5))):
        x, y = spot(ang, rr); put(bundle(i, L), f"bundle_{i}", ["leaf", "cord"], x, y, z - .07, i * 1.3)
    return at
