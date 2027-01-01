"""wt30_make.py: the water of the film, calculated. Sheets thrown up by tyres and paws are surfaces that fly with gravity and drag: every point of a sheet belongs to a moment and a launch angle; its thickness follows from how far the sheet is stretched; holes open, the water gathers in rims and threads, threads break into drops. Drops start where a thread or rim breaks.
  flock /root/shared/card.lock ../cache/venv/bin/python wt30_make.py "690,765" | 600-800        writes cache/wt30/NNNN.npz
Every source has its own fixed random numbers and the drops start 75 pictures before the piece, so a picture is the same from any start."""
import os, sys, time, math, zlib; os.environ["FPS"] = "120"; sys.path.insert(0, "/root/collie/work"); import numpy as np, torch, course10 as C
OUTD = os.environ.get("WTD", "/root/collie/cache/wt30"); os.makedirs(OUTD, exist_ok=True); W, H = 2560, 1440; dev = os.environ.get("DEV", "cuda"); g9 = 9.81; G = torch.Generator(dev); LIB = "/root/collie/lib/"; Z30 = np.load(LIB + "trail30.npz"); LIFT = float(Z30["LIFT"])
def T(a): return torch.as_tensor(np.asarray(a), dtype=torch.float32, device=dev)
def seed(*k): G.manual_seed(zlib.crc32(repr(k).encode()))
def rnd(*n): return torch.rand(n, generator=G, device=dev)
def nrm(*n): return torch.randn(n, generator=G, device=dev)
def sst(x): x = x.clamp(0, 1); return x * x * (3 - 2 * x)
class Tab:
    def __init__(s, x, y): s.x, s.y = T(x), T(y)
    def __call__(s, q):
        i = torch.searchsorted(s.x, q.contiguous()).clamp(1, len(s.x) - 1); a = (q - s.x[i - 1]) / (s.x[i] - s.x[i - 1]).clamp_min(1e-9)
        if s.y.ndim > 1: a = a[..., None]
        return s.y[i - 1] * (1 - a) + s.y[i] * a
tg = np.arange(0, C._c[-1], .002); ORG = C.at(np.array([112.0]), np.array([0.0]))[0]; XY = Tab(C.S, np.stack([C.X - ORG[0], C.Y - ORG[1], C.Z - ORG[2]], -1)); HD = Tab(C.S, C.theta)
PZ = float(C.at(C.S_PUD1)[2] - .012 + LIFT - ORG[2]); P0, P1 = C.S_PUD0 - .10, C.S_PUD1 + .12
def big(s): return (s > P0 - .8) & (s < P1 + .8)
def place(s, l, z):
    p = XY(s).clone(); h = HD(s); p[..., 0] += l * torch.cos(h); p[..., 1] += l * torch.sin(h); p[..., 2] = torch.where(big(s), torch.full_like(s, PZ), p[..., 2] + LIFT) + z; return p
def axes(s): h = HD(s); o = torch.zeros_like(h); return torch.stack([-torch.sin(h), torch.cos(h), o], -1), torch.stack([torch.cos(h), torch.sin(h), o], -1)
WHO = {"man": (C.s_r1, C.l_r1), "woman": (C.s_r2, C.l_r2), "dog": (C.s_dog, C.l_dog)}
class Path:
    def __init__(s, k): s.name = k; s.sf, s.lf = WHO[k]; sv = s.sf(tg); s.s, s.l, s.v, s._sv = Tab(tg, sv), Tab(tg, s.lf(tg)), Tab(tg, np.gradient(sv, tg)), sv; s._w = {}
    def when(s, off):
        if off not in s._w: s._w[off] = Tab(np.maximum.accumulate(s._sv + off) + 1e-7 * np.arange(len(tg)), tg)
        return s._w[off]
MAN, WOMAN, DOG = Path("man"), Path("woman"), Path("dog")
# ---------------------------------------------------------------- noise and the net of threads
seed("tex"); _tex = torch.nn.functional.pad(rnd(16, 1, 256, 256) * 2 - 1, (4, 4, 4, 4), mode="circular"); _jit = rnd(512, 512, 2) * .74 + .13; _cel = rnd(512, 512, 3)
def noise(k, u, w):
    x = torch.stack([((u % 256) + 4) / 132 - 1, ((w % 256) + 4) / 132 - 1], -1)[None]; x = x if x.ndim == 4 else x[None]; return torch.nn.functional.grid_sample(_tex[k:k + 1], x, mode="bicubic", padding_mode="reflection", align_corners=False)[0, 0].reshape(u.shape) * 1.7
def web(u, w):
    """cells of a net: e distance to the nearest thread and n its direction, d1 distance to the middle of the cell and m its direction (all in cells), c three random numbers of the cell"""
    iu, iw = torch.floor(u).long(), torch.floor(w).long(); b1 = torch.full_like(u, 99.); b2 = b1.clone(); p1 = torch.zeros((*u.shape, 2), device=dev); p2 = p1.clone(); c1 = torch.zeros((*u.shape, 3), device=dev)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            ja, jb = (iu + a) % 512, (iw + b) % 512; j = _jit[ja, jb]; q = torch.stack([iu + a + j[..., 0] - u, iw + b + j[..., 1] - w], -1); d = (q * q).sum(-1); n1 = d < b1; n2 = (~n1) & (d < b2)
            p2 = torch.where(n1[..., None], p1, torch.where(n2[..., None], q, p2)); b2 = torch.where(n1, b1, torch.where(n2, d, b2)); p1 = torch.where(n1[..., None], q, p1); c1 = torch.where(n1[..., None], _cel[ja, jb], c1); b1 = torch.where(n1, d, b1)
    n = p2 - p1; n = n / torch.linalg.norm(n, dim=-1, keepdim=True).clamp_min(1e-4); e = (((p1 + p2) * .5) * n).sum(-1).clamp_min(0); d1 = torch.sqrt(b1); return e, n, d1, p1 / d1.clamp_min(1e-4)[..., None], c1
KD = .10
def fly(p0, v0, a):
    """where a piece of a sheet is a seconds after it left: gravity and a little drag"""
    a = a.clamp_min(0)[..., None]; sp = torch.linalg.norm(v0, dim=-1, keepdim=True).clamp_min(.1); k = KD * sp; x = p0 + v0 * torch.log1p(k * a) / k; x = x - torch.tensor([0, 0, .5 * g9], device=dev) * a * a * (1 - .10 * a); v = v0 / (1 + k * a) - torch.tensor([0, 0, g9], device=dev) * a * (1 - .15 * a); return x, v
class Sheet:
    """base: two numbers (u, w) name a piece of water; launch(u, w) -> t0, place, speed, water (cubic metres per du dw)"""
    cu, cw = .10, .10; a0, a1 = .09, .22; b0 = .0021; rate = 9.; amax = .47; ao = .110; rate = 11.; du = dw = .004; per = False; ku = kw = 0.; hold = .03; edge = 1.; late = 1.; dk = None
    def lay(s, u, w): e, n, d1, m, c = web(u / s.cu + s.ku + .35 * noise(5, u / s.cu * .7 + s.ku, w / s.cw * .7 + s.kw), w / s.cw + s.kw + .35 * noise(6, u / s.cu * .7 + s.ku, w / s.cw * .7 + s.kw)); return e, n, d1, m, c
    def ages(s, u, w, c):
        """age at which the hole of this cell opens, age at which the thread here breaks"""
        x, y = u / s.cu + s.ku, w / s.cw + s.kw; o = s.a0 * (.35 + 1.15 * c[..., 0]) * (1 + .75 * noise(7, x * .23, y * .30)) * s.thin(w); k = s.a1 * (1 + .40 * noise(8, x * .31, y * .4) + .22 * noise(9, x * 1.7, y * 1.7) + .16 * noise(10, x * 6, y * 6)); o = o.clamp(.012, s.ao); return o, torch.maximum(k, o + s.hold).clamp(max=.88 * s.amax)
    def thin(s, w): return 1.32 - .80 * w
    def reach(s, u, w, D): return torch.full_like(u, 9.)
    def mesh(s, t):
        """the sheet at time t: places, speeds, half thickness, triangles, rim"""
        r = s.window(t)
        if r is None: return None
        u, w = r; U, V_ = torch.meshgrid(u, w, indexing="ij"); t0, p0, v0, vol = s.launch(U, V_); a = t - t0; X, V = fly(p0, v0, a); Xu, Xw = torch.gradient(X, dim=0)[0] / s.du, torch.gradient(X, dim=1)[0] / s.dw; gu, gw = torch.linalg.norm(Xu, dim=-1).clamp_min(1e-3), torch.linalg.norm(Xw, dim=-1).clamp_min(1e-3); J = torch.linalg.norm(torch.linalg.cross(Xu, Xw), dim=-1).clamp_min(.12 * gu * gw + 1e-6); h = (vol / J).clamp(0, .0055)
        e, n, d1, m, c = s.lay(U, V_); lu, lw = s.cu * gu, s.cw * gw; met = lambda q: 1 / torch.sqrt((q[..., 0] / lu) ** 2 + (q[..., 1] / lw) ** 2).clamp_min(1e-3)
        ao, ab = s.ages(U, V_, c); em, x, y = e * met(n), U / s.cu + s.ku, V_ / s.cw + s.kw; wob = noise(11, x * 7.3, y * 7.3) + .5 * noise(12, x * 15, y * 15); late = sst((a - ao) / (ab - ao)); b = s.b0 * (.55 + .95 * noise(13, x * .9, y * .9).abs() + .45 * c[..., 1]) * (1 + (.18 + .75 * late) * wob).clamp(.0, 2.4) * ((ab - a) / .022).clamp(-1, 1)
        R = s.rate * (a - ao); fs = (d1 * (1 + .16 * noise(14, x * 3.1, y * 3.1)) - R.clamp_min(-.02)) * met(m); ft = b - em; f = torch.logaddexp(ft / .0011, fs / .0011) * .0011; f = torch.where((a - ab) > .02, ft, f); ro = torch.minimum(s.rim(U, V_, a, gu, gw), s.reach(U, V_, X - p0)); out_ = ro < f + .002; f = torch.minimum(f, ro); f = torch.minimum(f, (X[..., 2] - s.floor(X)) * 1.5 + .001); f = torch.minimum(f, (a - .0005) * 4.)
        br = b.clamp(.0009, .0045); br = torch.where(out_, (s.edge * .0030 * (1 + .55 * noise(15, x * 4.1, y * .6) + .45 * noise(12, x * 9.5, y * .8)) * sst(a / .035)).clamp(.0009, .0062), br); q = (br - f.clamp(0, 1)); rimh = torch.sqrt((br * br - q * q).clamp_min(0)) * (f < 2 * br); rip = 1 + .42 * noise(2, x * 5.1, y * 5.1) + .34 * noise(3, x * 11, y * 11); hh = torch.maximum(rimh, .5 * h * rip.clamp_min(.2) * sst(f / (1.5 * br))); hh = torch.minimum(hh, torch.full_like(hh, .0045 if s.edge <= 1 else .0062)); return s.cut(X, V, hh, f)
    def cut(s, X, V, hh, f):
        """triangles of the part with f > 0, cut exactly at f = 0"""
        nu, nw = f.shape; f = torch.where(f.abs() < 2e-5, torch.full_like(f, -2e-5), f); I = torch.arange(nu * nw, device=dev).reshape(nu, nw); a, b, c, d = I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]; tri = torch.cat([torch.stack([a, b, c], -1).reshape(-1, 3), torch.stack([a, c, d], -1).reshape(-1, 3)]); F = f.reshape(-1); inn = F[tri] > 0; k = inn.sum(1); full = tri[k == 3]; out = []
        N = nu * nw; key = lambda p, q: torch.minimum(p, q) * N + torch.maximum(p, q)
        one = tri[k == 1]; io = inn[k == 1].long().argmax(1); ro = torch.stack([(io + j) % 3 for j in range(3)], 1); one = one.gather(1, ro); two = tri[k == 2]; it = (~inn[k == 2]).long().argmax(1); rt = torch.stack([(it + j) % 3 for j in range(3)], 1); two = two.gather(1, rt)          # one: first corner inside; two: first corner outside
        E = torch.cat([key(one[:, 0], one[:, 1]), key(one[:, 0], one[:, 2]), key(two[:, 0], two[:, 1]), key(two[:, 0], two[:, 2])]); ek, inv = torch.unique(E, return_inverse=True); n1, n2 = len(one), len(two); e01, e02, g01, g02 = inv[:n1], inv[n1:2 * n1], inv[2 * n1:2 * n1 + n2], inv[2 * n1 + n2:]
        tr = torch.cat([full, torch.stack([one[:, 0], N + e01, N + e02], 1), torch.stack([N + g01, two[:, 1], two[:, 2]], 1), torch.stack([N + g01, two[:, 2], N + g02], 1)])
        if not len(tr): return None
        p, q = ek // N, ek % N; al = (F[p] / (F[p] - F[q]))[:, None]; mixv = lambda A: torch.cat([A.reshape(N, -1), A.reshape(N, -1)[p] * (1 - al) + A.reshape(N, -1)[q] * al]); X_, V_, h_ = mixv(X), mixv(V), mixv(hh[..., None]); h_[N:] = 0; rim = torch.zeros(len(X_), dtype=torch.bool, device=dev); rim[N:] = True; us, iv = torch.unique(tr, return_inverse=True); return X_[us], V_[us], h_[us, 0], iv.reshape(-1, 3), rim[us]
    def drops(s, n, kind):
        """drops that leave the sheet: kind "thread" where threads break, "rim" where holes open, "edge" from the torn outer rim, "mist" at the source"""
        u, w = s.some(n); e, nn, d1, m, c = s.lay(u, w); k = 1. if kind == "thread" else (.75 + .5 * rnd(n)); u2, w2 = u + nn[:, 0] * e * s.cu * k, w + nn[:, 1] * e * s.cw * k
        if kind == "mist": u2, w2 = u, w
        if kind == "edge": w2 = s.outer(u, n)
        ok = s.inside(u2, w2); u2, w2 = u2[ok], w2[ok]; n = len(u2); _, _, _, _, c = s.lay(u2, w2); ao, ab = s.ages(u2, w2, c); a = {"thread": ab * (.86 + .16 * rnd(n)), "rim": ao + (.02 + .05 * rnd(n)) * s.late, "edge": .004 + (.011 + .16 * rnd(n)) * s.late, "mist": .004 + .03 * rnd(n)}[kind]; t0, p0, v0, vol = s.launch(u2, w2); X, V = fly(p0, v0, a); return t0 + a, X, V, u2, w2
class Fan(Sheet):
    """the sheet to one side of a tyre: u = place on the trail where the water left (metres), w = 0 low .. 1 high"""
    def __init__(s, path, off, side, a, b, flux, power, messy=0., grid=.004, cell=1., drop=1.):
        s.path, s.off, s.side, s.a, s.b, s.flux, s.pw, s.messy, s.drop = path, off, side, a, b, flux, power, messy, drop; s.when = path.when(off); s.du = grid; s.dw = grid / .62; s.cu, s.cw = .125 * cell, .082 * cell; s.a0, s.a1 = .074 * (1 - .30 * messy), .200 * (1 - .20 * messy); s.key = (path.name, off, side, round(float(a), 2)); s.fm = (.27, .60, .11); small = cell < .7; s.fine = (.045, .012, .003); s.rag = (.05, .05, .02); s.edge = 1.35
        if not small: s.a0, s.a1, s.ao, s.hold, s.rate, s.amax, s.cu, s.cw = .067 * (1 - .22 * messy), .104 * (1 - .18 * messy), .096, .016, 15., .185, .150 * cell, .105 * cell
        if small: s.a0, s.a1, s.ao, s.hold, s.rate, s.amax, s.edge, s.fm = .066 * (1 - .22 * messy), .098 * (1 - .18 * messy), .088, .016, 15., .165, 1.1, (.30, .60, .14)          # the splashes in the small puddles were liked as they are
        r = np.random.default_rng(zlib.crc32(repr(s.key).encode())); s.ku, s.kw = float(r.uniform(20, 200)), float(r.uniform(20, 200)); s.b0 = (.0021 if small else .0017) * (1 - .2 * messy); t = s.when(T([a, b])).cpu().numpy(); s.t0, s.t1 = float(t[0]), float(t[1])
    def deep(s, u): x = ((u - s.a) / (s.b - s.a)).clamp(0, 1); L = s.b - s.a; e = min(.5, .22 / L); return sst(x / e) ** .6 * sst((1 - x) / e) ** .6
    def launch(s, u, w):
        sh, x, k = u.shape, u.reshape(-1), w.reshape(-1); t0 = s.when(x); v = s.path.v(t0); m = s.messy; dp = s.deep(x); ku = s.ku; q = v * s.pw * (.33 + s.fm[0] * torch.exp(-((k - s.fm[1]) / .30) ** 2)) * (1 + (s.fm[2] + s.rag[0] * m) * noise(0, x / .33 + ku, k * 2.1 + ku) + (s.fine[0] + s.rag[1] * m) * noise(1, x / .115 + ku, k * 5.2 + ku) + (s.fine[1] + s.rag[2] * m) * noise(2, x / .042 + ku, k * 15 + ku) + s.fine[2] * noise(3, x / .018 + ku, k * 34 + ku)) * (.45 + .55 * dp)
        el = torch.deg2rad(7 + 62 * k + 8 * noise(4, x / .24 + ku, k * 2.6 + ku) + 2.4 * noise(5, x / .07 + ku, k * 8 + ku)); fw = v * s.pw * (.05 + .17 * (1 - k)) * (1 + .35 * noise(6, x / .16 + ku, k * 4 + ku)); f, r = axes(x); vel = f * fw[:, None] + r * (s.side * q * torch.cos(el))[:, None]; vel[:, 2] += q * torch.sin(el)
        p = place(x + .06, s.path.l(t0) + s.side * (.024 + .010 * noise(7, x / .05 + ku, k * 3)), .002 + .016 * k); rho = 1.35 - .7 * k; return t0.reshape(sh), p.reshape(*sh, 3), vel.reshape(*sh, 3), (s.flux * dp * rho).reshape(sh)
    def window(s, t):
        if t < s.t0 or t > s.t1 + s.amax: return None
        now, old = float(T(s.path._sv[[0]])) if False else float(np.interp(t, tg, s.path._sv)) + s.off, float(np.interp(t - s.amax, tg, s.path._sv)) + s.off; lo, hi = max(old, s.a), min(now, s.b); i0, i1 = int(math.floor(lo / s.du)), int(math.ceil(hi / s.du))
        if i1 - i0 < 3: return None
        return torch.arange(i0, i1 + 1, device=dev).double().mul(s.du).float(), torch.arange(0, int(round(1 / s.dw)) + 1, device=dev) * s.dw
    def top(s, u):
        if s.edge <= 1: return .86 + .17 * noise(8, u / .10 + s.ku, 0 * u + 3.3) + .10 * noise(9, u / .033 + s.ku, 0 * u + 9.1) + .04 * noise(10, u / .014 + s.ku, 0 * u + 5.5)
        return .74 + .13 * noise(8, u / .16 + s.ku, 0 * u + 3.3) + .24 * noise(9, u / .040 + s.ku, 0 * u + 9.1).clamp_min(0) ** 1.6 + .025 * noise(10, u / .017 + s.ku, 0 * u + 5.5)          # long fingers with calm bays between them
    def outer(s, u, n): return (s.top(u) - .02 * rnd(n).abs()).clamp(0, 1)
    def rim(s, u, w, a, gu, gw): return torch.minimum((s.top(u) - w).clamp(max=.2) * gw * .6, (w + .01) * gw)
    def floor(s, X): return XYZF(X, s)
    def reach(s, u, w, D): return ((.50 if s.edge > 1.2 else .40) + .10 * noise(8, u / .085 + s.ku, w * 3 + s.kw) + .03 * noise(9, u / .025 + s.ku, w * 9) - torch.linalg.norm(D[..., :2], dim=-1)) * 1.1          # beyond half a metre there are only drops
    def some(s, n): u = s.a + (s.b - s.a) * rnd(n); return u, rnd(n) ** .85
    def inside(s, u, w): return (u > s.a) & (u < s.b) & (w >= 0) & (w <= s.top(u) + .01) & (rnd(len(u)) < s.deep(u))
def XYZF(X, s):
    if s.a > P0 - 1 and s.b < P1 + 1: return PZ
    if not hasattr(s, "_fl"): q = place(T([(s.a + s.b) / 2]), T([0.]), T([0.])); s._fl = float(q[0, 2])
    return s._fl
class Crown(Sheet):
    """a paw comes down in the water: a wall of water round it, highest ahead; u = angle (radians, 0 = ahead), w = 0 first water (top) .. 1 last (foot)"""
    per = True; torn = 0.; hold = .014; wide = 1.; fold = (.26, .16, .06, .02); rag = (.13, .10); cu, cw = .42, .42; a0, a1, amax, ao = .034, .062, .13, .060; b0 = .0014; rate = 13.
    def __init__(s, tm, side, sp, lp, vol, power, fwd, grid=1., name="paw", out=0.):
        s.tm, s.side, s.sp, s.lp, s.vol, s.pw, s.fwd = tm, side, sp, lp, vol, power, fwd; s.du, s.dw = .016 * grid, .014 * grid; s.out, s.key = out, (name, round(tm, 4)); r = np.random.default_rng(zlib.crc32(repr(s.key).encode())); s.ku, s.kw = float(r.uniform(20, 200)), float(r.uniform(20, 200)); s.a, s.b = sp - .3, sp + .3; s.t0, s.t1 = tm, tm + .05; s.drop = 1.; f, r_ = axes(T([sp])); s.f, s.r = f[0], r_[0]; s.p = place(T([sp]), T([lp]), T([0.]))[0]
    def thin(s, w): return .75 + .5 * w
    def ring(s, k, u, w, a, b):          # noise that closes round the ring
        return noise(k, a * torch.cos(u) + s.ku + b * w, a * torch.sin(u) + s.kw + .7 * b * w)
    def lay(s, u, w): x = u / s.cu + s.ku; return web(x + .3 * s.ring(5, u, w, 2.2, 2.), w / s.cw + s.kw + .3 * s.ring(6, u, w, 2.2, 2.))
    def launch(s, u, w):
        c, q = torch.cos(u), torch.sin(u); q_ = s.fold; M = 1 + q_[0] * s.ring(0, u, w, 1.5, 1.) + q_[1] * s.ring(1, u, w, 4.2, 2.) + q_[2] * s.ring(2, u, w, 11, 4.) + q_[3] * s.ring(3, u, w, 25, 8); lean = .72 + .28 * c; vr = s.pw * (2.5 - 1.5 * w) * M * (.85 + .25 * q * s.side); vz = s.pw * (2.75 - 2.2 * w) * M * lean; vf = s.fwd * (.62 + .38 * c) * (1 - .25 * w) * M; t0 = s.tm + .042 * w
        r0 = .034 + .012 * w; p = s.p + s.f * (r0 * c)[..., None] + s.r * (r0 * q)[..., None]; v = s.f * (vr * c + vf)[..., None] + s.r * (vr * q * s.wide + s.out * s.side * M)[..., None]; v = v.clone(); v[..., 2] = vz / s.wide ** .7; return t0 + 0 * u, p, v, s.vol / (2 * math.pi) * (.6 + .8 * w)
    def window(s, t):
        if t <= s.t0 or t > s.t1 + s.amax: return None
        n = int(round(2 * math.pi / s.du)); s.du = 2 * math.pi / n; return torch.arange(0, n + 1, device=dev) * s.du - math.pi, torch.arange(0, int(round(1 / s.dw)) + 1, device=dev) * s.dw
    def top(s, u):
        z = .10 + s.rag[0] * s.ring(8, u, 0 * u, 4., 0.) + s.rag[1] * s.ring(9, u, 0 * u, 11., 0.)
        if not s.torn: return z.clamp(0, .5)
        return (z + .80 * (1 - sst((torch.cos(u) * .75 + torch.sin(u) * s.side * .65 + .35 + .55 * s.ring(10, u, 0 * u, 1.3, 0.)) / .8))).clamp(0, .93)          # open behind and on the inner side: no closed ring
    def outer(s, u, n): return (s.top(u) + .02 * rnd(n)).clamp(0, 1)
    def rim(s, u, w, a, gu, gw): return torch.minimum((w - s.top(u)).clamp(max=.2) * gw * .6, torch.full_like(w, 1.))
    def floor(s, X): return float(s.p[2])
    def some(s, n): return (rnd(n) * 2 - 1) * math.pi, rnd(n)
    def inside(s, u, w): return (w >= s.top(u) - .01) & (w <= 1)
# ---------------------------------------------------------------- drops
OUT = []
def small_(d, top):
    """what flies high has broken up: nothing thicker than 3 to 4 mm above the knee"""
    return torch.where((top > .60) & (d > .0040), .0040 * (d / .0040) ** (.55 * (1 - sst((top - .60) / .40)) + .10), d)
def give(t0, p, v, d, mud, kind=0):
    n = len(t0); OUT.append([t0, p, v, d, torch.as_tensor(mud, device=dev).expand(n).float().clamp(0, 1), torch.full((n,), float(kind), device=dev), torch.randint(0, 2 ** 30, (n,), generator=G, device=dev)])
def sizes(n, med, sig, lo, hi): return (med * torch.exp(sig * nrm(n))).clamp(lo, hi) if med else (lo * rnd(n).clamp_min(1e-7) ** (-1 / sig)).clamp(max=hi)          # without a middle size: a power law, one of 8 mm to ten of 4 mm to sixty of 2 mm
MANY = float(os.environ.get("MANY", 1))
def balls(s, n, hi=.0088, up=1.45, lo=.0020):
    """the drops one sees singly: 2 to 8 mm, many small and few big, thrown off the torn rim in high arcs"""
    if n < 1: return
    seed("ball", s.key); D = [s.drops(int(n * .62) + 1, "edge"), s.drops(int(n * .38) + 1, "rim")]; t, x, v, u, w = (torch.cat(q) for q in zip(*D)); k = len(t); v = v * torch.exp(.17 * nrm(k) - .02)[:, None] + nrm(k, 3) * .32; v[:, 2] += .25 * rnd(k); top = x[:, 2] - s.floor(x) + v[:, 2].clamp_min(0) ** 2 / 2 / g9; d = sizes(k, 0, 2.15, lo, hi) * (1 - .42 * sst((top - .70) / .60)); ok = rnd(k) < (1 - .74 * sst((top - .80) / .45)) * (top < up); give(t[ok], (x + nrm(k, 3) * .003)[ok], v[ok], d[ok], (.62 + .15 * nrm(k))[ok], s.dk or 3)
def shed(s, n):
    """everything that leaves a sheet; n = drops of the threads"""
    n = int(n * MANY); seed("shed", s.key)
    for kind, m, med, sig, lo, hi, sp, up in (("thread", int(3.6 * n), 0, 2.55, .00068, .0100, .30, .05), ("rim", int(3.2 * n), 0, 3.4, .00042, .0045, .38, .04), ("edge", int(1.6 * n), 0, 2.45, .0006, .0110, .34, .10), ("mist", int(3.2 * n), .00026, .40, .00012, .0007, 1.0, .45)):
        if not m: continue
        t, x, v, u, w = s.drops(m, kind); k = len(t); d = sizes(k, med, sig, lo, hi); v = v + nrm(k, 3) * sp * (.6 + .8 * rnd(k))[:, None]; v[:, 2] += up * rnd(k) * 1.5
        if kind == "mist": v = v * (.45 + .5 * rnd(k))[:, None]
        top = x[:, 2] - s.floor(x) + v[:, 2].clamp_min(0) ** 2 / 2 / g9; ok = rnd(k) < torch.where(top < .95, torch.ones_like(d), torch.where(d < .0016, .45 * torch.ones_like(d), torch.full_like(d, .22))) * (1 - .88 * sst((top - 1.20) / .45)); mu = .5 + .2 * nrm(k); d = small_(d, top); give(t[ok], (x + nrm(k, 3) * .0015)[ok], v[ok], d[ok], mu[ok], s.dk or 0)
def rooster(path, n, a, b, med, sig, hi, kind=0, wide=.35, mean=13., mud=.5, slip=.80, apex=1.05, tag="", fade=0., lo=.0003):
    """what sticks to the rear tyre flies off along the tread: each knob leaves its own curved string of drops; big ones first"""
    seed("roo", path.name, round(a, 2), tag); n = int(n * MANY); when = path.when(-.60); R = .365; sc = a + (b - a) * rnd(n) if not fade else (a - fade * torch.log(rnd(n).clamp_min(.02))).clamp(max=b); kn = torch.floor(sc / .058); sk = kn * .058; j_ = (kn.long() * 7) % 512; c_ = torch.floor(rnd(n) * 5).long(); row = _jit[j_, c_]; live = _cel[j_, c_, 0] < .55; ph = torch.deg2rad(5 + mean * -torch.log(rnd(n).clamp_min(1e-4)))
    t0 = when(sk); v = path.v(t0); f, r = axes(sk); t = t0 + ph * R / v; z = R * (1 - torch.cos(ph)); sl = slip + .05 * nrm(n) - .16 * row[:, 1]; vz = v * torch.sin(ph) * sl; ok = live & (ph < 1.9) & ((t < float(C.tau[4440]) + rnd(n) * float(C.tau[4600] - C.tau[4440])) | (t > 1e8)) & ((vz * vz / 2 / g9 + z < apex * (.55 + .6 * rnd(n))) | (rnd(n) < .012)); vel = f * (v * (1 - torch.cos(ph) * sl))[:, None] + r * ((row[:, 0] - .5) * wide * 2 + .05 * nrm(n))[:, None]; vel[:, 2] += vz; d = sizes(n, med, sig, lo, hi); vel = vel + nrm(n, 3) * (.05 + .10 * (.0015 / d).clamp(.2, 2))[:, None]
    p = place(sk + R * (ph - torch.sin(ph)), path.l(t0) + (row[:, 0] - .5) * .045, z + .004); d = small_(d, z + vz.clamp_min(0) ** 2 / 2 / g9) if kind == 0 else d; give(t[ok], p[ok], vel[ok], d[ok], (mud + .25 * nrm(n))[ok], kind)
def air(x, t):
    u = torch.zeros_like(x)
    for p in (MAN, WOMAN): tt = torch.tensor([t], device=dev); s = p.s(tt); c = place(s, p.l(tt), torch.zeros_like(s))[0]; f, r = axes(s); d = x - c; back = -(d * f).sum(-1); side = (d * r).sum(-1); k = float(p.v(tt)) * .36 * torch.exp(-(side / .45) ** 2 - ((d[:, 2] - .7) / .8) ** 2) * torch.exp(-back.clamp_min(0) / 2.2) * (back > -.6); u += f * k[:, None]
    q = x * 5.1; u[:, 0] += .42 * torch.sin(q[:, 1] + 3 * t) * torch.cos(q[:, 2] * 1.3 + 1); u[:, 1] += .42 * torch.sin(q[:, 2] * 1.1 + 2 * t + 2) * torch.cos(q[:, 0]); u[:, 2] += .42 * torch.sin(q[:, 0] * .9 + 1) * torch.cos(q[:, 1] * 1.2 - 2 * t); return u
class Cloud:
    """all drops in the air: gravity, air drag by size; those that touch the water leave a crater"""
    def __init__(s, D, t): s.t0, s.p0, s.v0, s.d, s.mud, s.kind, s.uid = D; s.t = t; s.i = torch.zeros(0, dtype=torch.long, device=dev); s.x = torch.zeros((0, 3), device=dev); s.v = s.x.clone(); s.hi = int(torch.searchsorted(s.t0, torch.tensor([t], device=dev))[0]); s.hits = []
    def to(s, t1, n):
        dt = (t1 - s.t) / n
        for _ in range(n):
            t = s.t + dt; hi = int(torch.searchsorted(s.t0, torch.tensor([t], device=dev))[0])
            if hi > s.hi: new = torch.arange(s.hi, hi, device=dev); s.i = torch.cat([s.i, new]); s.x = torch.cat([s.x, s.p0[new]]); s.v = torch.cat([s.v, s.v0[new]]); s.hi = hi
            if len(s.i):
                h = (t - s.t0[s.i]).clamp(0, dt); d = s.d[s.i]; u = s.v - air(s.x, t); sp = torch.linalg.norm(u, dim=-1).clamp_min(1e-3); Re = sp * d / 1.5e-5; cd = torch.where(Re < 1000, 24 / Re.clamp_min(.01) * (1 + .15 * Re ** .687), torch.full_like(Re, .44)).clamp(.44, 60); k = .75 * cd * 1.2 / (1000 * d) * sp; a = s.v - u; v = s.v.clone(); v[:, 2] -= g9 * h; s.v = (v + (h * k)[:, None] * a) / (1 + h * k)[:, None]; s.x = s.x + s.v * h[:, None]
            s.t = t
        if len(s.i):
            gz = ground(s.x, s.p0[s.i]); low = s.x[:, 2] < gz; ok = ~low & (s.t - s.t0[s.i] < 1.4); hit = low & (s.d[s.i] > .0016)
            if s.keep: s.hits.append(torch.cat([torch.full((int(hit.sum()), 1), s.t, device=dev), s.x[hit], s.d[s.i][hit][:, None], s.v[hit][:, 2:3]], 1).cpu().numpy())
            s.i, s.x, s.v = s.i[ok], s.x[ok], s.v[ok]
    keep = False
def ground(x, p):
    """height of the ground below a drop: along the trail's line under its own starting place"""
    y = p[:, 2] - .03 + ((x - p) * GD).sum(-1) * SLP; q = big_xy(x); return torch.where(q, torch.full_like(y, PZ), y)
_h112 = float(np.interp(112., C.S, C.theta)); GD = T([-math.sin(_h112), math.cos(_h112), 0.]); SLP = -.05; _pm = C.at(np.array([(P0 + P1) / 2]))[0] - ORG
def big_xy(x): return ((x[:, :2] - T(_pm[:2])) * GD[:2]).sum(-1).abs() < 4.3
# ---------------------------------------------------------------- sources
def depth(s_, l_):
    s_, l_ = np.broadcast_arrays(np.asarray(s_, float), np.asarray(l_, float)); o = np.zeros(s_.shape)
    for k, m in (("A", s_ < 250.0), ("B", s_ >= 250.0)):
        if not m.any(): continue
        S_, D_, WR, WL = (Z30[x + k].astype(float) for x in ("S", "D", "WR", "WL")); a_, c_ = s_[m], l_[m]; w_ = np.where(c_ > 0, np.interp(a_, S_, WR), np.interp(a_, S_, WL)) + .5; n0, n1 = D_.shape; i_ = np.clip(np.round((a_ - S_[0]) / (S_[1] - S_[0])), 0, n0 - 1).astype(int); j_ = np.clip(np.round((c_ / w_ + 1) / 2 * (n1 - 1)), 0, n1 - 1).astype(int); o[m] = D_[i_, j_]
    return np.maximum(o, 0)
def steps():
    """every touch of a front paw: time, side, place along and across the trail"""
    o = []
    for sd, side in (("Right", 1.), ("Left", -1.)):
        ph = C.PH - C.DOWN[sd]
        for i in np.where(np.floor(ph[1:]) > np.floor(ph[:-1]))[0]:
            u = (np.floor(ph[i + 1]) - ph[i]) / (ph[i + 1] - ph[i]); tm = float(C.tau[i] + u * (C.tau[i + 1] - C.tau[i])); P = C.LEGS[sd][i + 1, 3] - C.dog[i + 1]; sd_ = float(np.interp(tm, tg, DOG._sv)); h = float(np.interp(sd_, C.S, C.theta)); o.append((tm, side, sd_ + float(P[1] * math.cos(h) - P[0] * math.sin(h)), float(C.l_dog(np.array([tm]))[0]) + float(P[0] * math.cos(h) + P[1] * math.sin(h)), float(np.interp(tm, C.tau, C.t))))
    return o
SHEETS = []
def sources(ta, tb):
    """all sources that matter between the times ta and tb"""
    on = lambda p, off, a, b: float(np.interp(b, p._sv + off, tg)) > ta and float(np.interp(a, p._sv + off, tg)) < tb
    for p, gr in ((MAN, .006), (WOMAN, .0038)):
        if on(p, .62, P0, P1):
            for sd in (-1., 1.): s = Fan(p, .62, sd, P0, P1, .00118, 1.27, 0., gr); SHEETS.append(s); shed(s, 14000); balls(s, 7600); s = Fan(p, -.60, sd, P0, P1, .00092, 1.12, 1., gr, .8); SHEETS.append(s); shed(s, 10000); balls(s, 5200)
            rooster(p, 26000, P0, P1 + .5, 0, 2.9, .0075, 0, tag="big", lo=.0008); rooster(p, 26000, P0, P1 + .5, .0006, .45, .0024, 0, tag="fine"); rooster(p, 4000, P0, P1 + .7, 0, 1.8, .0078, 3, wide=.42, tag="ball", lo=.0021, apex=1.25); rooster(p, 14000, P1, P1 + 8, 0, 2.9, .0065, 0, lo=.0007, mean=15., apex=1.15, tag="drip", fade=2.6); rooster(p, 12000, P1, P1 + 8, .0006, .45, .002, 0, mean=15., apex=1.1, tag="drip2", fade=2.2)
    for p in (MAN, WOMAN):
        sg = np.arange(14.6, float(p._sv[-1]) - .8, .02); lc = p.lf(np.interp(sg, p._sv, tg))
        for off, share in ((.62, 1.0), (-.60, .5)):
            d_ = np.max([depth(sg, lc + x) for x in (-.02, 0, .02)], 0); d_[(sg > P0 - 1.2) & (sg < P1 + .6)] = 0; d_[(sg > C.S_LIP - 5) & (sg < C.S_LIP + 9)] = 0; w_ = np.concatenate([[0], (d_ > .0025).astype(int), [0]]); a_, b_ = np.where(np.diff(w_) > 0)[0], np.where(np.diff(w_) < 0)[0]
            for i_, j_ in zip(a_, b_):
                lo, hi = sg[i_], sg[j_ - 1]; dm = float(d_[i_:j_].max())
                if hi - lo < .07 or not on(p, off, lo, hi): continue
                fd = float(np.clip((C.tau[4600] - np.interp(lo, p._sv + off, tg)) / (C.tau[4600] - C.tau[4440]), 0, 1)); z = min(1.0, dm / .035) * fd ** .5          # the riders roll to a stop: their wheels throw up less and less, nothing after step 4600
                if fd <= 0: continue
                for sd in (-1., 1.):
                    s = Fan(p, off, sd, lo - .03, hi + .03, .00030 * z * share, .42 + .40 * z, 1. if off < 0 else .4, .0040, .62)
                    if hi - lo > .22 and z > .35: SHEETS.append(s)
                    shed(s, 2300 * (hi - lo) * (.4 + z) * share ** .7); balls(s, 700 * (hi - lo) * z * share ** .7, .0070, 1.2)
                if off < 0: rooster(p, 1800 * (hi - lo + .4), lo, hi + .4, .0011, .55, .005, tag="pud")
    for tm, side, s, l, tf in steps():
        if not ta < tm < tb + .03: continue          # the crown one sees begins a little before the strike
        if P0 - .05 < s < P1 + .12:
            q = float(np.sin(np.pi * np.clip((s - P0) / (P1 - P0), .12, .88)) ** .4); h_ = ahead(s, l, side)
            if h_: c = fore(tm, side, *h_, .00011 * q, .86); shed(c, 1300); balls(c, 4200 * q, .0075, .50, .0016); slap(tm, side, *h_, 1.)
            continue
        if C.S_LIP - 4.5 < s < C.S_LIP + 9 or 40 < tf or C.S_A - .5 < s < C.S_P + .5: continue
        d_ = float(np.max(depth(s + np.array([-.03, 0, .03, 0, 0]), l + np.array([0, 0, 0, -.03, .03]))))
        if d_ > .003: z = min(1., d_ / .03); c = Crown(tm, side, s, l, .00005 * (.2 + z), .45 + .35 * z, 2.2); (SHEETS.append(c) if z > .3 and FORE else 0); shed(c, 150 * (.3 + z)); balls(c, 40 * z, .0060, .8)
        h_ = wet(s, l, side); d_ = float(np.max(depth(h_[0] + np.array([-.05, 0, .05]), np.full(3, h_[1])))) if h_ else 0.
        if d_ > .008: z = min(1., d_ / .035); c = fore(tm, side, *h_, .00011 * z, .45 + .41 * z); shed(c, 1100 * z); balls(c, 3200 * z, .0065, .45, .0016); slap(tm, side, *h_, .5 * min(1., .35 + z))
    for p in (MAN, WOMAN):          # wet dirt from the rear tyres all along the chase
        for a_, b_ in ((14.5, 155.4), (176, 199), (250.5, 286)):
            if not on(p, -.60, a_, b_): continue
            for q, (x0, x1) in enumerate([(x, min(x + 6, b_)) for x in np.arange(a_, b_, 6.)]):
                if on(p, -.60, x0, x1): L = x1 - x0; rooster(p, 260 * L, x0, x1, .0026, .55, .0095, 1, .30, 15., 1., .80, 1.15, "mud"); rooster(p, 900 * L, x0, x1, .0009, .45, .003, 1, .30, 15., .8, .82, 1.15, "wet")
    if C.T_LIP - .4 < tb and C.T_LAND + .5 > ta: coat()
W_END = 115.80          # here the water of the big puddle ends
def wet(s, l, side):
    """the nearest place in front of a paw where a small puddle still has a centimetre of water; None where all is dry"""
    g, q = np.meshgrid(np.arange(.70, 1.25, .05), np.arange(-.10, .42, .04), indexing="ij"); d = depth(s + g, l + q * side); c = np.where(d > .010, np.hypot(g - 1.0, (q - .13) * 1.3), 9.); i = np.unravel_index(int(np.argmin(c)), c.shape); return (float(s + g[i]), float(l + q[i] * side)) if c[i] < 9 else None
def slap(tm, side, s, l, z, key=""):
    """what a striking paw throws up, big enough to be seen at full speed: some twenty fingers of water, torn into round drops of 2 to 9 mm and short threads, outwards and up; z = 1 in the big puddle, .5 in small ones"""
    seed("slap", round(tm, 4)); n, J = int(8000 * z), 32; f, r = axes(T([s])); p = place(T([s]), T([l]), T([.004]))[0]; pw = .72 + .28 * min(1., z)
    ja = torch.where(rnd(J) < .70, 78 + 30 * nrm(J), 360 * rnd(J) - 180); je = 36 + 42 * rnd(J); js = pw * (2.7 + 4.0 * rnd(J) ** 1.15); jt = .034 * rnd(J) ** 1.5; jn = .25 + rnd(J) ** 2; pick = torch.searchsorted(torch.cumsum(jn, 0) / jn.sum(), rnd(n).clamp(max=.99999)).clamp(max=J - 1); own = rnd(n) < .34
    a = torch.where(own, 70 + 55 * nrm(n), ja[pick] + 5.5 * nrm(n)); e = torch.where(own, 30 + 50 * rnd(n), je[pick] + 4.5 * nrm(n)); v = torch.where(own, pw * (1.9 + 4.0 * rnd(n) ** 1.3), js[pick] * (.42 + .62 * rnd(n) ** .8)); t = tm - .032 + torch.where(own, .040 * rnd(n), jt[pick] + .010 * rnd(n)); d = sizes(n, 0, 1.85, .0013, .0092) * (.85 + .15 * z)
    def go(a, e, v): a, e = torch.deg2rad(a), torch.deg2rad(e.clamp(8, 84)); h = v * torch.cos(e); q = f * (h * torch.cos(a) + .5 + 1.1 * torch.cos(a).clamp_min(0))[:, None] + r * (h * torch.sin(a) * side)[:, None]; q[:, 2] += v * torch.sin(e); return q, f * (.05 * torch.cos(a))[:, None] + r * (.05 * torch.sin(a) * side)[:, None]
    V, o = go(a, e, v); V = V + nrm(n, 3) * .10; X = p + o + nrm(n, 3) * .007; X[:, 2] = p[2] + .004; mu = .28 + .24 * nrm(n); give(t, X, V, d, mu, 5)
    m, b = int(260 * z), 7; i = torch.randint(0, n, (m,), generator=G, device=dev); dt = (.0016 + .0018 * rnd(m))[:, None] * (1 - .55 * torch.linspace(-1, 1, b, device=dev).abs() ** 1.5)[None] * (.85 + .3 * rnd(m * b).reshape(m, b)); w = V[i] + nrm(m, 3) * 1.1; w = w / torch.linalg.norm(w, dim=-1, keepdim=True); g = (torch.arange(b, device=dev) - b / 2)[None, :, None] * (.0023 + .0016 * rnd(m))[:, None, None] * w[:, None]          # a short torn thread: seven drops that still touch
    give(t[i][:, None].expand(m, b).reshape(-1), (X[i][:, None] + g).reshape(-1, 3), (V[i][:, None] + g * 9.).reshape(-1, 3), dt.reshape(-1), mu[i][:, None].expand(m, b).reshape(-1), 5)
FORE = int(os.environ.get("FORE", 0))
def fore(tm, side, s, l, vol, power):
    """his paws strike below the lens and are behind it a moment later: the crown one sees rises where he reaches to, left and right of the muzzle, left and right of the muzzle: a low wall 6 to 15 cm high and 20 to 30 cm wide for three or four pictures, its rim breaks into drops at once.  It stands nearly still in the world, so the running lens smears it like the ground"""
    c = Crown(tm - .017, side, s, l, vol, power, 2.0, .35, "fore", .35); c.fold, c.rag = (.20, .12, .025, 0.), (.22, .16); c.torn = 1.; c.cu = c.cw = .30; c.edge = .55; c.a0, c.a1, c.ao, c.amax, c.hold, c.rate, c.late, c.dk = .017, .032, .030, .062, .008, 24., .24, 4; (SHEETS.append(c) if FORE else 0); return c
def ahead(s, l, side):
    """the place of that crown, None where no water is left ahead of him"""
    go = min(1.0, W_END - .18 - s) if P0 - .8 < s < P1 + .8 else 1.0; return None if go < .60 else (s + go, l + .13 * side)
def coat():
    seed("coat"); k0 = int(np.argmin(np.abs(C.tau - C.T_LIP))); n = 2600; te = C.T_LIP - .10 + .34 * rnd(n) ** 1.6; te = torch.where(rnd(n) < .25, C.T_LIP + .55 * rnd(n), te); ii = np.clip(np.searchsorted(C.tau, te.cpu().numpy()), 0, len(C.tau) - 2); uq = np.unique(ii); Wm = np.stack([np.array(C.leap_frame(int(q)))[:4, :4] for q in uq])[np.searchsorted(uq, ii)]; low = rnd(n).cpu().numpy() < .62; rn = lambda s_: nrm(n).cpu().numpy() * s_
    loc = np.stack([np.where(low, np.sign(rn(1)) * .07 + rn(.03), rn(.09)), np.where(low, np.where(rn(1) > 0, .22, -.30) + rn(.08), -.05 + rn(.24)), np.where(low, .10 + np.abs(rn(.10)), .30 + rn(.07))], 1); w0 = (Wm[:, :3, :3] @ loc[..., None])[..., 0] + Wm[:, :3, 3]; ve = np.stack([np.interp(te.cpu().numpy(), C.tau, np.gradient(C.dog[:, a_], C.tau)) for a_ in range(3)], 1); ve = ve * np.where(low, .86, .97)[:, None] + np.stack([rn(.42), rn(.42), rn(.40) + .10], 1); give(te, T(w0 - ORG), T(ve), sizes(n, .0012, .60, .0003, .0062), .22 + .2 * nrm(n), 2)
# ---------------------------------------------------------------- pictures
cp, cr, le, TAU = T(C.cam_pos - ORG), T(C.cam_rot), T(C.lens), C.tau
def write(n, cl):
    k = 2 * n; t = float(TAU[k]); st = float(TAU[min(k + 1, len(TAU) - 1)] - TAU[max(k - 1, 0)]) / 2; o = cp[k]; R = cr[k]; f = float(le[k]) / 36 * W; P_, V_, H_, F_, B_ = [], [], [], [], []; nv = 0
    def seen(X, m): y = (X - o) @ R; z = -y[:, 2]; zz = z.clamp_min(.02); return (z > .03) & ((f * y[:, 0] / zz).abs() < W / 2 + m) & ((f * y[:, 1] / zz).abs() < H / 2 + m), z
    for s in SHEETS:
        if not (s.t0 < t < s.t1 + s.amax): continue
        m = s.mesh(t)
        if m is None: continue
        X, V, h, tr, rim = m; ok, _ = seen(X, 260); ok &= torch.linalg.norm(X - o, dim=-1) > .74; ft = ok[tr].all(1) | (ok[tr].any(1) & (torch.linalg.norm(X[tr[:, 0]] - o, dim=-1) > .8)); us, iv = torch.unique(tr[ft], return_inverse=True)
        if not len(us): continue
        P_.append(X[us] - o); V_.append(V[us]); H_.append(h[us]); B_.append(rim[us]); F_.append(iv.reshape(-1, 3) + nv); nv += len(us)
    X, d = cl.x, cl.d[cl.i]; ok, z = seen(X, 160); ok &= ~((cl.kind[cl.i] == 4) & (torch.linalg.norm((X - cl.p0[cl.i])[:, :2], dim=-1) > .20 + .08 * torch.frac(cl.uid[cl.i].double() * .3819660113).float())); ok |= (torch.linalg.norm(X - o, dim=-1) < .5) & (z > -.1) & (cl.kind[cl.i] != 4); ix = torch.where(ok)[0]; X, V, d, z, i = X[ix], cl.v[ix], d[ix], z[ix], cl.i[ix]; r = f * d / 2 / z.clamp_min(.03); lim = float(os.environ.get("LIM", .22)); keep = torch.frac(cl.uid[i].double() * .6180339887498949).float() < (r / lim).clamp(max=1) ** 2; X, V, d, r, i = X[keep], V[keep], d[keep], r[keep], i[keep]; d = d * (lim / r).clamp(min=1)
    q = torch.linalg.norm(X - o, dim=-1); vc = (cp[min(k + 1, len(cp) - 1)] - cp[max(k - 1, 0)]) / (2 * st); rel = V - vc; per = X - o; per = per / q[:, None].clamp_min(.02); smear = torch.linalg.norm(rel - (rel * per).sum(-1, keepdim=True) * per, dim=-1) * .0053 / q.clamp_min(.05); keep = torch.frac(cl.uid[i].double() * .7548776662).float() < (.04 + .96 * sst((q - .22) / .95)) * (q > .13) * torch.where((d > .0018) & (q < 1.1), (.028 / smear.clamp_min(1e-4)).clamp(max=1) ** 2.4, 1.); k5 = cl.kind[i] == 5; keep = torch.where(k5, (torch.frac(cl.uid[i].double() * .7548776662).float() < (.05 + .95 * sst((q - .26) / .34))) & (q > .15), keep); up_ = X[:, 2] - o[2]; keep &= (torch.frac(cl.uid[i].double() * .5698402910).float() < torch.where(q < 2.95, .07 + .93 * sst((q - 2.0) / .95), 1.)) | (up_ < -.18) | (d < .0009) | (k5 & (up_ < .16))          # nothing hangs in front of the trees close to the lens
    X, V, d, i, q = X[keep], V[keep], d[keep], i[keep], q[keep]; b_ = (cl.kind[i] == 3)[:, None]; V = torch.where(b_, vc + (V - vc) * (1 - .55 * sst((q - 1.6) / .8))[:, None], V); d = torch.where(b_[:, 0], d * (1 + .50 * sst((q - 1.3) / 1.2)), d)          # single drops at the wheel: a little larger and with a shorter smear, or they vanish between the pixels
    D = dict(o=C.cam_pos[k].astype(np.float64), p=(X - o).cpu().numpy().astype(np.float32), v=(V * st).cpu().numpy().astype(np.float16), r=(d / 2).cpu().numpy().astype(np.float32), m=(cl.mud[i] * 255).byte().cpu().numpy(), kd=cl.kind[i].byte().cpu().numpy(), i=cl.uid[i].cpu().numpy().astype(np.int32), t=t, px=(f * d / 2 / torch.linalg.norm(X - o, dim=-1).clamp_min(.03)).cpu().numpy().astype(np.float16))
    if nv: D.update(sp=torch.cat(P_).cpu().numpy().astype(np.float32), sv=(torch.cat(V_) * st).cpu().numpy().astype(np.float16), sh=torch.cat(H_).cpu().numpy().astype(np.float16), sf=torch.cat(F_).cpu().numpy().astype(np.int32), sb=torch.cat(B_).cpu().numpy())
    np.savez(OUTD + "/%04d.tmp.npz" % n, **D); os.replace(OUTD + "/%04d.tmp.npz" % n, OUTD + "/%04d.npz" % n); return len(X), nv
def pieces(q):
    o = []
    for x in q.split(","): a, _, b = x.partition("-"); o += list(range(int(a), int(b or a) + 1))
    return sorted(set(o))
if __name__ == "__main__":
    if dev == "cpu": torch.set_num_threads(int(os.environ.get("TH", 8)))
    L = pieces(sys.argv[1]); ts = time.time(); runs = []
    for n in L:          # pictures that lie close together share one flight
        if runs and n - runs[-1][-1] < 75: runs[-1].append(n)
        else: runs.append([n])
    for q in runs:
        OUT.clear(); SHEETS.clear(); b = q[-1]; a = int(np.searchsorted(TAU[::2], TAU[2 * q[0]] - 1.45)) if TAU[2 * q[0]] > 1.45 + TAU[0] else 0;          # drops fly up to 1.4 s; counted in time because of the slow motion
        sources(float(TAU[2 * a]) - .02, float(TAU[2 * b]) + .001)
        if not OUT: give(T([1e9]), T([[0., 0, 0]]), T([[0., 0, 0]]), T([.001]), .5)
        D = [torch.cat(x) for x in zip(*OUT)]; o = torch.argsort(D[0]); D = [x[o] for x in D]; cl = Cloud(D, float(TAU[2 * a])); cl.keep = "HITS" in os.environ; print("%d-%d: %.2f million drops, %d sheets, %.1f s" % (q[0], b, len(o) / 1e6, len(SHEETS), time.time() - ts), flush=True); w = set(q)
        for n in range(a, b + 1):
            if n > a: dt = float(TAU[2 * n] - TAU[2 * n - 2]); cl.to(float(TAU[2 * n]), max(1, int(math.ceil(dt / .0021 - 1e-6))))
            if n in w and not cl.keep:
                r = write(n, cl)
                if len(q) < 20 or n % 30 == 0: print("picture %d: %.0f k drops, sheets %.0f k points, %.1f s, card %.1f GB" % (n, r[0] / 1e3, r[1] / 1e3, time.time() - ts, (torch.cuda.max_memory_allocated() if dev == "cuda" else 0) / 1e9), flush=True)
        if cl.keep: np.save("/root/collie/cache/wt30_hits_%d.npy" % q[0], np.concatenate(cl.hits))
    print("DONE %d pictures, %.0f s" % (len(L), time.time() - ts))
