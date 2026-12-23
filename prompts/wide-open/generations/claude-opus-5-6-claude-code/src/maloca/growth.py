"""The brew vine on the front right post, orchids and moss on both front posts."""
import math
import numpy as np
from geo import Geo, rng, hashnoise, spline, unit, rot, shift, frames
from frame import INNER, R_IN, ZB_IN, spot

RIGHT, LEFT = spot(INNER[1], R_IN), spot(INNER[2], R_IN)            # (1.684, 4.065) and (-1.684, 4.065)


def stem(g, P, R, sides, seed, lobes=3, deep=.20, twist=7.0, flakes=0):
    """Ropy, lobed, twisted stem with swellings and flaking bark."""
    L = len(P); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = np.arange(sides) / sides * 6.2832; A = w[None] + twist * d[:, None] + .6 * hashnoise(d * 1.3, 80 + seed)[:, None]; l = np.abs(np.cos(A * lobes / 2)) ** .75
    F = 1 - deep + deep * 1.35 * l + .07 * hashnoise(d[:, None] * 9 + 3 * np.sin(w), 81 + seed) + .045 * hashnoise(d[:, None] * 31 + 7 * np.cos(w + 1), 82 + seed) + .10 * np.exp(-((d[:, None] % .43 - .2) / .03)**2) * (l > .4)
    r = rng(70, seed); mk = np.stack([np.zeros_like(F), np.clip(1 - l * 2.2, 0, 1), 0 * F], -1); g.tube(P, R * (1 + .10 * hashnoise(d * 1.7, 83 + seed)), sides, st_id=r.random(), mk=mk[None], mat=0, bump=F[None])
    if flakes:                                          # loose curls of bark
        a, b, t = [x[0] for x in frames(P[None])]; i = r.integers(4, L - 5, flakes); q = r.uniform(0, 6.2832, flakes); ln, wd, up = r.uniform(.012, .055, flakes), r.uniform(.006, .020, flakes), r.uniform(.2, 1.1, flakes); v, x = np.linspace(0, 1, 5), np.linspace(-1, 1, 3)
        Rl = (np.asarray(R) * np.ones(L))[i]; fi = F[i, (q / 6.2832 * sides).astype(int) % sides]; n = a[i] * np.cos(q)[:, None] + b[i] * np.sin(q)[:, None]; s = np.cross(t[i], n); sg = np.where(r.random(flakes) < .5, 1, -1)
        V = (P[i] + n * (Rl * fi)[:, None])[:, None, None] + (t[i] * (sg * ln)[:, None])[:, None, None] * v[None, :, None, None] + n[:, None, None] * (.0008 + (up * ln)[:, None] * v**2.2)[:, :, None, None] + s[:, None, None] * ((wd[:, None] * (1 - .5 * v))[:, :, None] * x)[..., None] - n[:, None, None] * ((wd[:, None, None] * x**2) * .35 * np.ones((1, 5, 1)))[..., None]; sh = V.shape[:3]
        g.grid(V, np.stack([np.broadcast_to(x * .1, sh), np.broadcast_to((d[i][:, None] + v * ln[:, None])[..., None], sh), np.broadcast_to(r.random((flakes, 1, 1)), sh)], -1), np.stack([np.ones(sh), np.zeros(sh), np.zeros(sh)], -1), 0)
    return d


def leaves(g, at, out, ln, seed, mat=0, wide=.42, droop=.8, age=.15, L=9, W=7):
    """Smooth pointed leaves with a short stalk. at, out (n, 3): place and direction."""
    r = rng(71, seed); n = len(at); v = np.linspace(0, 1, L); x = np.linspace(-1, 1, W); out = unit(out); side = unit(np.cross(out, [0, 0, 1.0]) + r.normal(0, .25, (n, 3))); side = unit(side - (side * out).sum(-1, keepdims=True) * out); ln = ln * r.uniform(.6, 1.2, n)
    th = -droop * r.uniform(.4, 1.5, (n, 1)) * v; dz = np.array([0, 0, 1.0]); up = unit(np.cross(side, out)); up = up * np.sign(up[:, 2:3] + 1e-9); D = out[:, None] * np.cos(th)[..., None] + up[:, None] * np.sin(th)[..., None]; P = at[:, None] + np.concatenate([np.zeros((n, 1, 3)), np.cumsum(D[:, 1:] * (ln / (L - 1))[:, None, None], 1)], 1); N = -out[:, None] * np.sin(th)[..., None] + up[:, None] * np.cos(th)[..., None]
    w = (ln * wide * .5)[:, None] * np.interp(v, [0, .10, .2, .42, .7, .9, 1], [.05, .06, .62, 1, .74, .22, .01]); cup = r.uniform(.05, .45, (n, 1, 1)); wave = .05 * hashnoise(v[None, :, None] * 5 + x * 2 + np.arange(n)[:, None, None] * 7, 84)
    V = P[:, :, None] + side[:, None, None] * (w[..., None] * x)[..., None] + N[:, :, None] * (w[..., None] * (np.abs(x) * cup + wave * np.abs(x)))[..., None]; sh = V.shape[:3]; ag = np.where(r.random(n) < age, r.uniform(.4, 1, n), r.uniform(0, .15, n))
    g.grid(V, np.stack([np.broadcast_to(x, sh), np.broadcast_to((v * ln[:, None])[..., None], sh), np.broadcast_to(r.random((n, 1, 1)), sh)], -1), np.stack([np.broadcast_to(ag[:, None, None], sh), np.full(sh, .6), np.broadcast_to(v[:, None], sh)], -1), mat)


def vine():
    """Slots 0 bark, 1 leaf. World places."""
    g = Geo(); x, y = RIGHT; r = rng(72); a0 = math.atan2(-y, -x) + 2.5; n = 640; z = np.linspace(-.25, ZB_IN + .16, n); a = a0 + 5.7 * np.clip((z + .1) / 5.2, 0, 1) ** .92 * 1.75 + .16 * hashnoise(z * 1.1, 85); q = .163 + .022 * hashnoise(z * 1.6, 86) + .16 * np.exp(-np.maximum(z, 0) / .20)
    P = np.stack([x + q * np.cos(a), y + q * np.sin(a), z], -1); b = math.radians(INNER[1]); t = np.linspace(0, 1, 60)[1:]; e = P[-1]; ext = np.stack([(R_IN + .06 * np.sin(t * 9)) * np.cos(b + t * .75), (R_IN + .06 * np.sin(t * 9)) * np.sin(b + t * .75), ZB_IN + .13 + .05 * np.sin(t * 14)], -1); k = np.clip(t / .16, 0, 1)[:, None]; k = k * k * (3 - 2 * k)
    P = spline(np.vstack([P[::8], (e + (ext - ext[0])) * (1 - k) + ext * k]), 700); R = np.interp(np.arange(700) / 700, [0, .3, .75, 1], [.066, .058, .046, .026]); stem(g, P, R, 34, 1, 3, .24, 6.0, 520)
    m = 420; z = np.linspace(-.2, 4.7, m); a = a0 + 2.4 + 9.8 * (z / 5.0) + .3 * hashnoise(z * 1.4, 87); q = .150 + .030 * hashnoise(z * 2.2, 88) + .055 * (.5 + .5 * np.cos(a - np.interp(z, P[:640, 2], np.unwrap(np.arctan2(P[:640, 1] - y, P[:640, 0] - x)))))**3; Q = np.stack([x + q * np.cos(a), y + q * np.sin(a), z], -1); stem(g, Q, np.interp(z, [0, 4.7], [.024, .013]), 18, 2, 2, .25, 14.0, 160)
    at, out = [], []                                    # shoots with opposite leaves
    for j in range(15):
        i = int(r.integers(140, 680)); p0 = P[i]; o = unit(np.array([p0[0] - x, p0[1] - y, 0.0]) + r.normal(0, .5, 3) * .1 + 1e-6); L = r.uniform(.22, .62); u = np.linspace(0, 1, 16)[:, None]; s = np.cross(o, [0, 0, 1]) * r.uniform(-1, 1); T = p0 + o * L * .75 * u + s * L * .5 * u**2 + np.array([0, 0, 1.0]) * L * (r.uniform(.1, .5) * u - .75 * u**2.2); g.tube(T, np.linspace(.0035, .0014, 16), 6, mat=0, mk=np.zeros((1, 16, 6, 3)))
        for c in range(3, 16, 3):
            d = unit(T[min(c + 1, 15)] - T[c - 1]); w = unit(np.cross(d, [0, 0, 1.0]))
            for sg in (-1, 1): at.append(T[c]); out.append(d * .55 + w * sg + np.array([0, 0, r.uniform(-.2, .35)]))
    leaves(g, np.array(at), np.array(out), .125, 5, 1, .46); return g


def flower(seed, frill=1.0):
    """One orchid, 1 unit wide, facing +y, stalk joint at the origin: three narrow sepals, two broad petals, a frilled lip and its column."""
    g = Geo(); r = rng(73, seed); v = np.linspace(0, 1, 11)
    def tepal(a, ln, wd, back, W=9, frl=0.0, lip=0, cup=.25, yaw=0.0):
        x = np.linspace(-1, 1, W); w = wd * np.interp(v, [0, .1, .35, .62, .86, .96, 1], [.10, .22, .72, 1, .74, .36, .05]); th = back * v; y = np.r_[0, np.cumsum(np.sin((th[1:] + th[:-1]) / 2) * ln / 10)]; q = np.r_[0, np.cumsum(np.cos((th[1:] + th[:-1]) / 2) * ln / 10)]; wav = frl * np.sin(x * 11 + v[:, None] * 5 + seed) * np.abs(x) ** 2 * v[:, None] + .02 * hashnoise(v[:, None] * 3 + x * 2 + a * 9, 90 + seed)
        X = w[:, None] * x; Y = -y[:, None] + cup * wd * (x**2 - .3) * np.sin(np.pi * v)[:, None] - .02 * np.exp(-(x / .12)**2) * wd * 2 + wav * wd * 1.3; Z = np.broadcast_to(q[:, None], X.shape) + frl * .10 * np.cos(x * 13) * (v[:, None] > .85) * wd; V = np.stack([X * math.cos(a) + Z * math.sin(a), Y + .02, -X * math.sin(a) + Z * math.cos(a)], -1)
        g.grid(V, np.stack([np.broadcast_to(x, X.shape), np.broadcast_to(v[:, None] * ln, X.shape), np.full(X.shape, r.random())], -1), np.stack([np.broadcast_to(v[:, None], X.shape), np.full(X.shape, float(lip)), 0 * X], -1), 0)
    j = lambda s: r.normal(0, s)
    for a in (0, 2.18, -2.18): tepal(a + j(.05), .50, .105, .35 + j(.12))
    for a in (1.12, -1.12): tepal(a + j(.05), .50, .215, .30 + j(.12), 11, .10 * frill, cup=.10)
    x = np.linspace(-1, 1, 17); ln = .46; hw = .20 * np.interp(v, [0, .15, .45, .8, 1], [.55, .62, .70, 1.12, .86]); roll = np.interp(v, [0, .35, .7, 1], [2.5, 1.9, .7, .10]); ang = x[None] * roll[:, None]; rad = hw[:, None] / np.maximum(roll[:, None], .12); X = np.where(roll[:, None] > .13, rad * np.sin(ang), hw[:, None] * x); D = rad * (1 - np.cos(ang)); fw = np.r_[0, np.cumsum(np.interp(v[1:], [0, .5, 1], [.95, .8, .15]) * ln / 10)]; dn = np.r_[0, np.cumsum(np.interp(v[1:], [0, .5, 1], [.15, .5, 1.0]) * ln / 10)]
    ruff = frill * .040 * np.sin(x * 19 + v[:, None] * 3) * np.clip(np.abs(x) * .7 + v[:, None] - .7, 0, 1); Y = fw[:, None] + ruff + .02; Z = -.05 - dn[:, None] + D * .85 + ruff * .8; g.grid(np.stack([X, Y, Z], -1), np.stack([np.broadcast_to(x, X.shape), np.broadcast_to(v[:, None] * ln, X.shape), np.full(X.shape, .5)], -1), np.stack([np.broadcast_to(v[:, None], X.shape), np.ones(X.shape), 0 * X], -1), 0)
    u = np.linspace(0, 1, 7); g.tube(np.stack([0 * u, .03 + u * .17, .015 - .03 * u + .02 * np.sin(u * 3)], -1), np.interp(u, [0, .7, 1], [.022, .030, .026]), 8, st_id=.2, mk=np.concatenate([np.full((1, 7, 8, 1), .05), np.zeros((1, 7, 8, 2))], -1), mat=0); return g


def orchid_clump(x, y, z0, a, seed, R=.108):
    """Swollen bulbs, strap leaves, white roots gripping the wood, arching flower stems. Returns the Geo (0 green, 1 bark root) and flower places."""
    g = Geo(); r = rng(74, seed); spots = []; o = np.array([math.cos(a), math.sin(a), 0.0]); s = np.array([-math.sin(a), math.cos(a), 0.0]); up = np.array([0, 0, 1.0]); c = np.array([x, y, z0]) + o * R
    for j in range(8):
        q = a + r.uniform(-.75, .75); oo = np.array([math.cos(q), math.sin(q), 0]); b = np.array([x, y, z0]) + oo * (R + .006) + up * r.uniform(-.05, .05); d = unit(oo * r.uniform(.45, 1) + up * r.uniform(.7, 1.3) + s * r.normal(0, .35)); H = r.uniform(.06, .12); u = np.linspace(0, 1, 10); g.tube(b + d * (u * H)[:, None], .0135 * np.interp(u, [0, .15, .45, .8, 1], [.45, .85, 1.15, .72, .32]) * r.uniform(.8, 1.2), 10, mat=0, mk=np.concatenate([np.full((1, 10, 10, 1), r.uniform(0, .5)), np.full((1, 10, 10, 1), .3), np.full((1, 10, 10, 1), .5)], -1), bump=(1 + .06 * np.cos(np.arange(10) / 10 * 6.2832 * 5))[None, None] * np.ones((1, 10, 1)))
        for _ in range(int(r.integers(1, 3))): leaves(g, (b + d * H)[None], (d + s * r.normal(0, .5) + oo * r.uniform(0, .6))[None], .21, seed * 40 + j * 3 + _, 0, .19, 1.0, .10, 12, 5)
    for j in range(16):                                 # roots
        q = a + r.uniform(-1.0, 1.0); L = r.uniform(.08, .32); u = np.linspace(0, 1, 22); qq = q + r.normal(0, .9) * u + .25 * hashnoise(u * 4 + j * 5, 91); g.tube(np.stack([x + (R + .0045) * np.cos(qq), y + (R + .0045) * np.sin(qq), z0 + r.uniform(-.03, .03) - u * L * r.uniform(.5, 1) + .01 * hashnoise(u * 5 + j, 92)], -1), .0026 * (1 - .4 * u), 6, mat=1, mk=np.tile([[[[.8, 0, 0]]]], (1, 22, 6, 1)))
    for j in range(int(r.integers(2, 4))):              # flower stems
        L = r.uniform(.24, .42); u = np.linspace(0, 1, 24)[:, None]; sw = r.uniform(-.8, .8); T = c + up * .05 + o * L * (.55 * u + .35 * u**2) + s * L * sw * u + up * L * (1.15 * u - .95 * u**2.3); g.tube(T, np.linspace(.0030, .0016, 24), 6, mat=0, mk=np.full((1, 24, 6, 3), .2)); m = int(r.integers(3, 6))
        for k in range(m):
            i = 23 - k * int(r.integers(3, 5)); t = unit(T[min(23, i + 1)] - T[i - 1]); d = unit(o * r.uniform(.6, 1.1) + s * (r.normal(0, .35) + (.55 if k % 2 else -.55)) + up * r.uniform(-.25, .25) + np.array([0, -.55, 0])); f0 = T[i] + d * .028; g.tube(np.stack([T[i], T[i] + d * .016 + up * .004, f0]), .0011, 5, mat=0, mk=np.full((1, 3, 5, 3), .2)); spots.append((f0, d, r.uniform(.062, .092), r.normal(0, .22)))
    return g, spots


def moss(x, y, R, seed, patches):
    """Cushions of moss on the wood: a lumpy bed with thousands of tiny leaves standing in it. patches: (angle, height, half width in radians, half height, leaves)."""
    g = Geo(); r = rng(75, seed)
    def thick(aa, hh, q):
        lump = 1 + .55 * hashnoise(aa * 14 + 7 * hashnoise(hh * 19, 93), 94) + .35 * hashnoise(hh * 60 + 5 * np.sin(aa * 30), 96); return .017 * np.clip(1 - q, 0, 1) ** .6 * lump
    for a, h, wa, wh, n in patches:
        ph = r.uniform(0, 9); rim = lambda t: 1 + .38 * hashnoise(np.cos(t) * 1.9 + ph, 97) + .30 * hashnoise(np.sin(t) * 2.3 + ph, 98) + .16 * np.sin(5 * t + ph)
        u, t = np.linspace(0, 1, 8)[:, None], np.linspace(0, 6.2832, 29)[None]; q = u * rim(t); aa, hh = a + q * np.cos(t) * wa, h + q * np.sin(t) * wh; k = thick(aa, hh, u) - .002; V = np.stack([x + (R + k) * np.cos(aa), y + (R + k) * np.sin(aa), hh], -1); g.grid(V, np.stack([0 * aa, 0 * aa, .3 + .2 * hashnoise(aa * 9 + hh * 12, 95)], -1), np.stack([0 * aa + .25, 0 * aa, 0 * aa], -1), 0)
        u, t = np.sqrt(r.random(n)) * 1.03, r.uniform(0, 6.2832, n); q = u * rim(t); aa, hh = a + q * np.cos(t) * wa, h + q * np.sin(t) * wh; o = np.stack([np.cos(aa), np.sin(aa), 0 * aa], -1); b = np.stack([x + R * np.cos(aa), y + R * np.sin(aa), hh], -1) + o * (thick(aa, hh, u) - .001)[:, None]
        d = unit(o * 1.2 + r.normal(0, .55, (n, 3)) + np.array([0, 0, .25])); s = unit(np.cross(d, r.normal(0, 1, (n, 3)))); ln = r.uniform(.0045, .0125, n)[:, None]; w = ln * .22
        V = np.stack([np.stack([b - s * w, b + s * w], 1), np.stack([b + d * ln * .55 - s * w * .9, b + d * ln * .55 + s * w * .9], 1), np.stack([b + d * ln - s * w * .1 - np.array([0, 0, .001]), b + d * ln + s * w * .1 - np.array([0, 0, .001])], 1)], 1); i = np.clip(r.normal(.5, .2, n) + .25 * hashnoise(aa * 9 + hh * 12, 95), 0, 1)
        g.grid(V, np.stack([np.broadcast_to(np.array([-1, 1.0]), (n, 3, 2)), np.zeros((n, 3, 2)), np.broadcast_to(i[:, None, None], (n, 3, 2))], -1), np.stack([np.broadcast_to(np.array([.15, .7, 1])[:, None], (n, 3, 2)), np.zeros((n, 3, 2)), np.zeros((n, 3, 2))], -1), 0)
    return g


def build(m, coll, fine=1.0):
    import bpy, mathutils
    vine().obj("maloca_vine", [m["bark"], m["green"]], coll); kinds = [[flower(k * 3 + j, 1.0 if k != 1 else .6).mesh(f"maloca_orchid_mesh_{k}{j}", [m[p]]) for j in range(2)] for k, p in enumerate(("petal_rose", "petal_gold", "petal_white"))]; n = 0; toward = lambda p: math.atan2(-p[1], -p[0])
    plan = [(LEFT, 1.02, .30, 0), (LEFT, 1.63, -.45, 2), (LEFT, 2.28, .5, 1), (LEFT, 2.95, -.2, 0), (RIGHT, 1.32, .85, 1), (RIGHT, 1.95, -.75, 0), (RIGHT, 2.62, .35, 2), (RIGHT, 3.3, -.5, 0)]
    for c, (p, z, da, k) in enumerate(plan):
        g, spots = orchid_clump(p[0], p[1], z, toward(p) + da, c); g.obj(f"maloca_orchid_{c}", [m["green"], m["bark"]], coll)
        for f0, d, size, roll in spots:
            o = bpy.data.objects.new(f"maloca_flower_{n:02d}", kinds[k][n % 2]); coll.objects.link(o); o.location = f0; q = mathutils.Vector(d).to_track_quat("Y", "Z") @ mathutils.Quaternion((0, 1, 0), roll); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q; o.scale = (size,) * 3; n += 1
    for i, (p, s) in enumerate(((LEFT, 1), (RIGHT, 2))):
        r = rng(76, i); T = toward(p); pt = [(T + da + r.normal(0, .2), z - .05, .80, .11, int(900 * fine)) for q, z, da, k in plan if q == p] + [(T + r.uniform(-1.4, 1.4), z, r.uniform(.25, .6), r.uniform(.03, .11), int(280 * fine)) for z in r.uniform(.10, 4.2, 12)]; moss(p[0], p[1], .104, s, pt).obj(f"maloca_moss_{i}", [m["moss"]], coll)
    return n
