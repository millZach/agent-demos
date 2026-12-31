"""Water and mud thrown up by the two bikes and the dog, with real drop sizes (0.2 to 6 mm), real gravity and air drag.
Every drop is a small ball of water; it is drawn as the streak it makes while the shutter is open, seen by the camera of course10.py.
  python3 splash9.py --frames 255-330 --out /root/collie/raw/spray            writes one .npz per picture (frame numbers count from 0)
Channels: tau (how much is covered), clear, brown, dark (light carried by clean drops, muddy water, mud)."""
import numpy as np, torch, argparse, os, sys, time, math
sys.path.insert(0, "/root/collie/work"); os.environ["FPS"] = "48"; import course10 as C
ap = argparse.ArgumentParser(); ap.add_argument("--frames", default="255-330"); ap.add_argument("--out", default="/root/collie/raw/spray"); ap.add_argument("--size", default="1280x704")
ap.add_argument("--step", type=float, default=1.0); ap.add_argument("--base", type=int, default=0); ap.add_argument("--shutter", type=float, default=.0062, help="seconds the shutter is open"); ap.add_argument("--depth", default="/root/collie/raw/depth"); ap.add_argument("--many", type=float, default=1.0, help="number of drops, times")
ap.add_argument("--sources", default="wheels,tail,paws,mudtail"); ap.add_argument("--seed", type=int, default=4); ap.add_argument("--fan", type=float, default=7.0, help="litres from a front wheel"); ap.add_argument("--tail", type=float, default=1.3); ap.add_argument("--paw", type=float, default=1.6)
A = ap.parse_args(); W, H = map(int, A.size.split("x")); dev = "cuda"; G = torch.Generator(dev).manual_seed(A.seed); g9 = 9.81
f0, f1 = map(int, A.frames.split("-")); os.makedirs(A.out, exist_ok=True)
def T(a): return torch.as_tensor(np.asarray(a), dtype=torch.float32, device=dev)
def rnd(n): return torch.rand(n, generator=G, device=dev)
def nrm(n): return torch.randn(n, generator=G, device=dev)
class Tab:
    """fast table: y(x), linear between the points"""
    def __init__(s, x, y): s.x, s.y = T(x), T(y)
    def __call__(s, q):
        i = torch.searchsorted(s.x, q.contiguous()).clamp(1, len(s.x) - 1); a = (q - s.x[i - 1]) / (s.x[i] - s.x[i - 1]).clamp_min(1e-9)
        if s.y.ndim > 1: a = a[:, None]
        return s.y[i - 1] * (1 - a) + s.y[i] * a
# ---------------------------------------------------------------- the trail and who is where
tg = np.arange(0, C._c[-1], .002); ORG = C.at(np.array([112.0]), np.array([0.0]))[0]
XY = Tab(C.S, np.stack([C.X - ORG[0], C.Y - ORG[1], C.Z - ORG[2]], -1)); HD = Tab(C.S, C.theta); SL = Tab(C.S, np.gradient(C.Z, C.S))
def place(s, l, z):
    p = XY(s).clone(); h = HD(s); p[:, 0] += l * torch.cos(h); p[:, 1] += l * torch.sin(h); p[:, 2] += z; return p
def axes(s):
    h = HD(s); o = torch.zeros_like(h); return torch.stack([-torch.sin(h), torch.cos(h), o], -1), torch.stack([torch.cos(h), torch.sin(h), o], -1)
WHO = {"man": (C.s_r1, C.l_r1), "woman": (C.s_r2, C.l_r2), "dog": (C.s_dog, C.l_dog)}
class Path:
    def __init__(s, k): s.sf, s.lf = WHO[k]; sv = s.sf(tg); s.s = Tab(tg, sv); s.l = Tab(tg, s.lf(tg)); s.v = Tab(tg, np.gradient(sv, tg)); s._sv = sv
    def when(s, off): return Tab(np.maximum.accumulate(s._sv + off) + 1e-7 * np.arange(len(tg)), tg)      # time at which the point off metres ahead of the middle passes a place
MAN, WOMAN, DOG = Path("man"), Path("woman"), Path("dog"); P0, P1 = C.S_PUD0 + .3, C.S_PUD1 - .3
# ---------------------------------------------------------------- noise
_tex = torch.rand((6, 1, 256, 256), generator=G, device=dev) * 2 - 1
def noise(k, u, w):
    """smooth random field, about -1..1, repeats after 256"""
    x = torch.stack([(u % 256) / 128 - 1, (w % 256) / 128 - 1], -1)[None, None]
    return torch.nn.functional.grid_sample(_tex[k:k + 1], x, mode="bilinear", padding_mode="reflection", align_corners=False)[0, 0, 0] * 1.7
_jit = torch.rand((512, 512, 2), generator=G, device=dev)
def torn(u, w, much):
    """a sheet of water tears: holes open and the water gathers in the threads between them. u, w in cells; much 0..1"""
    iu, iw = torch.floor(u).long(), torch.floor(w).long(); b1 = torch.full_like(u, 9.); b2 = b1.clone(); p1 = torch.zeros((len(u), 2), device=dev); p2 = p1.clone()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            j = _jit[(iu + a) % 512, (iw + b) % 512]; q = torch.stack([iu + a + j[:, 0] - u, iw + b + j[:, 1] - w], -1); d = (q * q).sum(-1); n1 = d < b1; n2 = (~n1) & (d < b2)
            p2 = torch.where(n1[:, None], p1, torch.where(n2[:, None], q, p2)); b2 = torch.where(n1, b1, torch.where(n2, d, b2)); p1 = torch.where(n1[:, None], q, p1); b1 = torch.where(n1, d, b1)
    n = p2 - p1; L = torch.linalg.norm(n, dim=-1).clamp_min(1e-4); n = n / L[:, None]; m = (((p1 + p2) * .5) * n).sum(-1) * much
    return n[:, 0] * m, n[:, 1] * m
def C_smooth(x): x = x.clamp(0, 1); return x * x * (3 - 2 * x)
def sizes(n, med, sig, lo, hi): return (med * torch.exp(sig * nrm(n))).clamp(lo, hi)
def count(litres, med, sig, hi):
    """how many drops of these sizes hold so many litres"""
    x = np.clip(med * np.exp(sig * np.random.default_rng(1).normal(size=200000)), 0, hi); return int(litres * 1e-3 / (math.pi / 6 * (x ** 3).mean()))
# ---------------------------------------------------------------- sources: each gives birth time, place, speed, diameter, share of mud, brightness, kind, sheet time
OUT = []
def give(t0, p, v, d, brown, kind=0, sheet=.05):
    n = len(t0); z_ = (d / .0015).clamp(.3, 2.2) ** .5; br = torch.exp(.72 * z_ * nrm(n) - .26 * z_ ** 2).clamp(0, 7); OUT.append([t0, p, v, d, brown.clamp(0, 1), br, torch.full((n,), float(kind), device=dev), torch.full((n,), float(sheet), device=dev) if not torch.is_tensor(sheet) else sheet])
def fans(path, off, litres, power, med=.0016, sig=.62, hi=.0075):
    """the tire pushes the puddle apart: a curved sheet on each side, thrown outwards, up and a little forward"""
    n = int(count(litres, med, sig, hi) * A.many / 2); when = path.when(off)
    for side in (-1., 1.):
        m = int(n * 1.6); sc = P0 + (P1 - P0) * rnd(m); w = (.5 + .27 * nrm(m)).clamp(0, 1) * .85 + .15 * rnd(m); deep = torch.sin(math.pi * ((sc - P0) / (P1 - P0)).clamp(.0, 1)) ** .45
        lobes = (.55 + .45 * noise(0, sc / .31 + 40 * side, w * 2.2)).clamp(0, 1.2); keep = rnd(m) < deep * (.35 + .65 * lobes); sc, w, deep = sc[keep][:n], w[keep][:n], deep[keep][:n]; k = len(sc)
        cu, cw = sc / .055 + 100 * (side + 2), w / .11; much = (.55 + .45 * rnd(k)); du, dw = torn(cu, cw, much); sc2, w2 = sc + du * .055, w + dw * .11
        t0 = when(sc2); v = path.v(t0); el = torch.deg2rad(10 + 64 * w2); q = v * power * (.30 + .27 * torch.exp(-((w2 - .55) / .28) ** 2)) * (1 + .30 * noise(1, sc2 / .24 + 7 * side, w2 * 2.6) + .17 * noise(2, sc2 / .07, w2 * 7) + .06 * noise(3, sc2 / .02, w2 * 19)) * (.55 + .45 * deep)
        f, r = axes(sc2); fw = v * power * (.10 + .24 * (1 - w2)) * (1 + .3 * noise(4, sc2 / .15, w2 * 4))
        d = sizes(k, med, sig, .0002, hi); sp = .12 + .10 * (.0015 / d).clamp(.3, 2.5)                      # small drops are torn off with more spread
        vel = f * fw[:, None] + r * (side * q * torch.cos(el))[:, None]; vel[:, 2] += q * torch.sin(el); vel += torch.stack([nrm(k), nrm(k), nrm(k)], -1) * sp[:, None]
        p = place(sc2 + .07 + .05 * rnd(k), path.l(t0) + side * (.030 + .02 * rnd(k)), .012 + .03 * rnd(k)); give(t0 + .003 * rnd(k), p, vel, d, .55 + .25 * nrm(k) + .25 * (d > .002), 0, .035 + .03 * rnd(k))
def rooster(path, litres, a, b, med, sig=.58, hi=.0070, kind=0, wide=.35, mean=24., after=.45, brown=.5, slip=.90):
    """what sticks to the rear tire flies off along the tread: each knob leaves its own curved string of drops"""
    n = int(count(litres, med, sig, hi) * A.many); when = path.when(-.60); R = .365; sc = a + (b - a) * rnd(n) + (rnd(n) < .15) * after * -torch.log(rnd(n).clamp_min(1e-4)); kn = torch.floor(sc / .029); sk = kn * .029; ph = torch.deg2rad(torch.tensor(7., device=dev)) + torch.deg2rad(torch.tensor(mean, device=dev)) * -torch.log(rnd(n).clamp_min(1e-4)); ph = torch.where(ph > 2.1, ph * .4, ph)
    row = _jit[(kn.long() * 7) % 512, (torch.floor(rnd(n) * 4).long())]; t0 = when(sk); v = path.v(t0); f, r = axes(sk); t = t0 + ph * R / v
    s_ = sk + R * (ph - torch.sin(ph)); z = R * (1 - torch.cos(ph)); sl = slip + .07 * nrm(n) - .12 * row[:, 1]; vel = f * (v * (1 - torch.cos(ph) * sl))[:, None] + r * ((row[:, 0] - .5) * wide * 2 + .16 * nrm(n) + wide * .4 * nrm(n))[:, None]; vel[:, 2] += v * torch.sin(ph) * sl
    d = sizes(n, med, sig, .0003, hi); vel += torch.stack([nrm(n), nrm(n), nrm(n)], -1) * (.10 + .12 * (.0015 / d).clamp(.2, 2))[:, None]
    give(t, place(s_, path.l(t0) + (row[:, 0] - .5) * .05, z + .004), vel, d, brown + .3 * nrm(n), kind, .01)
def strike(tm, side, litres, deep, place_=None, med=.0021, sig=.66, hi=.012):
    """a front paw comes down fast in the puddle: a curved sheet of muddy water shoots out ahead and to both sides, tears into threads, then into drops; a lower crown stays round the paw"""
    for part, (share, md) in enumerate(((.68, med), (.32, med * .72))):
        n0 = int(count(litres * share, md, sig, hi) * A.many); n = int(n0 * 1.7); tt = torch.full((1,), float(tm), device=dev); s0 = float(DOG.s(tt)) + .60; l0 = float(DOG.l(tt)) + side * .085
        if place_: s0, l0 = place_
        th = (.46 * nrm(n) + side * .56) if part == 0 else (1.5 * nrm(n) + side * .5); th = torch.where(th.abs() > math.pi, th * .3, th); w = rnd(n) ** .8; seed = 31 * tm + 9 * side + 57 * part
        lob = C_smooth((noise(0, th * 3.1 + seed, w * 2.0 + seed) + .22) / .62); keep = rnd(n) < .10 + .90 * lob; th, w = th[keep][:n0], w[keep][:n0]; n = len(th); cu, cw = th / .10 + 300 + seed, w / .085 + 40; du, dw = torn(cu, cw, .62 + .38 * rnd(n)); th, w = th + du * .10, (w + dw * .085).clamp(0, 1.1)
        M = (1 + .26 * noise(1, th * 2.4 + seed, w * 2.1) + .15 * noise(2, th * 8 + seed, w * 6) + .06 * noise(3, th * 24, w * 17)) * (.62 + .38 * deep); c, q = torch.cos(th), torch.sin(th); e = .048 * (1 - w).clamp(0, 1)
        if part == 0: vf = (6.8 + 6.4 * w) * (.52 + .48 * c) * M; vl = (1.5 + 2.9 * w) * 1.25 * q * M; vz = (1.0 + 3.3 * w ** .6) * (.72 + .28 * c) * M
        else: vf = ((1.2 + 3.4 * w) * c + 2.4) * M; vl = (1.4 + 3.0 * w) * q * M; vz = (.8 + 2.4 * w) * M
        s_ = torch.full((n,), s0, device=dev) + 2.2 * e; f, r = axes(s_); d = sizes(n, md, sig, .0002, hi); sp = .045 + .11 * (.0015 / d).clamp(.15, 3); vel = f * vf[:, None] + r * vl[:, None]; vel[:, 2] += vz; vel += torch.stack([nrm(n), nrm(n), nrm(n)], -1) * sp[:, None]
        give(tm + e, place(s_ + .05 * c, l0 + .05 * q, .01 + .02 * rnd(n)), vel, d, .68 + .22 * nrm(n) + .15 * (d > .0025), 0, .075 + .04 * rnd(n))
src = A.sources.split(",")
if "wheels" in src:
    for p in (MAN, WOMAN): fans(p, .62, A.fan, 1.0); fans(p, -.60, .35 * A.fan, .72)
if "tail" in src:
    for p in (MAN, WOMAN): rooster(p, A.tail, P0, P1, .0015)
if "paws" in src:
    for sd, side in (("Right", 1.), ("Left", -1.)):
        ph = C.PH - C.DOWN[sd]
        for i in np.where(np.floor(ph[1:]) > np.floor(ph[:-1]))[0]:
            u = (np.floor(ph[i + 1]) - ph[i]) / (ph[i + 1] - ph[i]); tm = float(C.tau[i] + u * (C.tau[i + 1] - C.tau[i])); P = C.LEGS[sd][i + 1, 3] - C.dog[i + 1]; sd_ = float(DOG.s(T([tm]))); h = float(np.interp(sd_, C.S, C.theta)); s = sd_ + float(P[1] * math.cos(h) - P[0] * math.sin(h)); l = float(DOG.l(T([tm]))) + float(P[0] * math.cos(h) + P[1] * math.sin(h))
            if P0 - .05 < s < P1 + .12: print("paw %s lands picture %d, s %.2f, side %.2f, ahead of him %.2f" % (sd, i + 1, s, l, s - sd_)); strike(tm, side, A.paw, float(np.sin(np.pi * np.clip((s - P0) / (P1 - P0), .12, .88)) ** .4), (s, l))
if "mudtail" in src:                                          # wet dirt from the rear tires all along the chase
    for p in (MAN, WOMAN): [rooster(p, q * (b - a), a, b, md, sg, hi, kind=1, wide=.30, mean=26., after=.0, brown=1.0, slip=.86) for a, b in ((14.5, 155.4), (176, 199)) for q, md, sg, hi in ((.0045, .0019, .5, .006), (.0060, .0055, .40, .014))]
D = [torch.cat(x) for x in zip(*OUT)]; o = torch.argsort(D[0]); D = [x[o] for x in D]; t0, p0, v0, dia, brown, bright, kind, sheet = D; del OUT
vol = float((math.pi / 6 * dia ** 3).sum()) * 1000; print("drops %.2f million, %.1f litres, median %.2f mm, card %.1f GB" % (len(t0) / 1e6, vol, float(dia.median()) * 1000, torch.cuda.memory_allocated() / 1e9), flush=True)
f_, _ = axes(torch.tensor([112.0], device=dev)); gdir = f_[0]
# ---------------------------------------------------------------- flight: gravity and air drag by size; air is dragged along behind the bikes and swirls
def air(x, t):
    u = torch.zeros_like(x)
    for p in (MAN, WOMAN):
        tt = torch.tensor([t], device=dev); s = p.s(tt); c = place(s, p.l(tt), torch.zeros_like(s))[0]; f, r = axes(s); d = x - c; back = -(d * f).sum(-1); side = (d * r).sum(-1); k = float(p.v(tt)) * .36 * torch.exp(-(side / .45) ** 2 - ((d[:, 2] - .7) / .8) ** 2) * torch.exp(-back.clamp_min(0) / 2.2) * (back > -.6); u += f * k[:, None]
    q = x * 5.1; u[:, 0] += .42 * torch.sin(q[:, 1] + 3 * t) * torch.cos(q[:, 2] * 1.3 + 1); u[:, 1] += .42 * torch.sin(q[:, 2] * 1.1 + 2 * t + 2) * torch.cos(q[:, 0]); u[:, 2] += .42 * torch.sin(q[:, 0] * .9 + 1) * torch.cos(q[:, 1] * 1.2 - 2 * t); return u
class Cloud:
    def __init__(s, t): s.t = t; s.i = torch.zeros(0, dtype=torch.long, device=dev); s.x = torch.zeros((0, 3), device=dev); s.v = s.x.clone(); s.hi = int(torch.searchsorted(t0, torch.tensor([t], device=dev))[0])
    def to(s, t1, dtm=.0013):
        n = max(1, int(math.ceil((t1 - s.t) / dtm - 1e-6))); dt = (t1 - s.t) / n
        for _ in range(n):
            t = s.t + dt; hi = int(torch.searchsorted(t0, torch.tensor([t], device=dev))[0])
            if hi > s.hi: new = torch.arange(s.hi, hi, device=dev); s.i = torch.cat([s.i, new]); s.x = torch.cat([s.x, p0[new]]); s.v = torch.cat([s.v, v0[new]]); s.hi = hi
            if len(s.i):
                h = (t - t0[s.i]).clamp(0, dt); d = dia[s.i]; u = s.v - air(s.x, t); sp = torch.linalg.norm(u, dim=-1).clamp_min(1e-3); Re = sp * d / 1.5e-5; cd = torch.where(Re < 1000, 24 / Re.clamp_min(.01) * (1 + .15 * Re ** .687), torch.full_like(Re, .44)).clamp(.44, 60)
                k = .75 * cd * 1.2 / (1000 * d) * sp; age = t - t0[s.i]; k = k * (.12 + .88 * C_smooth(age / sheet[s.i] - .5)); a = s.v - u; v = s.v.clone(); v[:, 2] -= g9 * h; s.v = (v + (h * k)[:, None] * a) / (1 + h * k)[:, None]; s.x = s.x + s.v * h[:, None]
            s.t = t
    def clean(s):
        """falls back to the ground or is too old"""
        if not len(s.i): return
        P = p0[s.i]; gz = P[:, 2] + ((s.x - P) * gdir).sum(-1) * SLOPE(P); ok = (s.x[:, 2] > gz - .03) & (s.t - t0[s.i] < 1.3); s.i, s.x, s.v = s.i[ok], s.x[ok], s.v[ok]
def SLOPE(P): return -.004 if True else 0
# ---------------------------------------------------------------- camera
cp, cr, le = T(C.cam_pos - ORG), T(C.cam_rot), T(C.lens); TAU = C.tau
def camera(q):
    """q in pictures"""
    i = int(np.clip(math.floor(q), 0, C.N - 2)); a = q - i; R = cr[i] * (1 - a) + cr[i + 1] * a; R = torch.linalg.qr(R)[0] * torch.sign(torch.diagonal(torch.linalg.qr(R)[1]))[None]; return cp[i] * (1 - a) + cp[i + 1] * a, R, float(le[i] * (1 - a) + le[i + 1] * a) / 36 * W
def project(x, q):
    c, R, f = camera(q); y = (x - c) @ R; z = -y[:, 2]; zz = z.clamp_min(1e-3); return torch.stack([W / 2 + f * y[:, 0] / zz, H / 2 - f * y[:, 1] / zz], -1), z, f
NL = 7; NC = 5
_o = torch.arange(-7, 8, device=dev); _oy, _ox = [x.reshape(-1) for x in torch.meshgrid(_o, _o, indexing="ij")]
def rounds(lay, uv, z, r, area, col, dmap):
    """big near drops as real round balls of water: they show the world upside down, so they are brighter below, with a dark rim"""
    if not len(r): return
    L = torch.linalg.norm(uv[:, 1] - uv[:, 0], dim=-1) + torch.linalg.norm(uv[:, 2] - uv[:, 1], dim=-1); k_ = torch.floor(torch.log2(r / 2.6)).clamp(0, NL - 1).long(); n = torch.ceil(L / (.5 * r)).clamp(1, 260).long(); cum = torch.cumsum(n, 0); i0 = 0; lim = 160_000
    while i0 < len(n):
        base = int(cum[i0 - 1]) if i0 else 0; i1 = max(int(torch.searchsorted(cum, torch.tensor([base + lim], device=dev))[0]), i0 + 1); m = n[i0:i1]; ix = torch.repeat_interleave(torch.arange(i0, i1, device=dev), m); st = torch.cumsum(m, 0) - m; j = torch.arange(len(ix), device=dev) - st[ix - i0]; a = (j + .5) / n[ix]
        w0, w1, w2 = (1 - a) * (1 - 2 * a), 4 * a * (1 - a), a * (2 * a - 1); p = uv[ix, 0] * w0[:, None] + uv[ix, 1] * w1[:, None] + uv[ix, 2] * w2[:, None]; zz = z[ix, 0] * w0 + z[ix, 1] * w1 + z[ix, 2] * w2; ok = (p[:, 0] > -60) & (p[:, 0] < W + 60) & (p[:, 1] > -60) & (p[:, 1] < H + 60)
        if dmap is not None: ok &= zz < dmap[p[:, 1].long().clamp(0, H - 1), p[:, 0].long().clamp(0, W - 1)] + .12
        ix, p = ix[ok], p[ok]
        for k in range(NL):
            s = k_[ix] == k
            if not bool(s.any()): continue
            q = p[s] / 2 ** k + .5; rr = r[ix[s]] / 2 ** k; h_, w_ = lay[k].shape[1:]; cx, cy = torch.floor(q[:, 0]).long(), torch.floor(q[:, 1]).long(); X = cx[:, None] + _ox[None]; Y = cy[:, None] + _oy[None]; dx, dy = X - q[:, 0:1], Y - q[:, 1:2]; dd = torch.sqrt(dx * dx + dy * dy) / rr[:, None]; edge = ((1 - dd) * rr[:, None] + .5).clamp(0, 1); tot = edge.sum(1, keepdim=True).clamp_min(1e-3)
            wg = edge / tot * (area[ix[s]] / n[ix[s]] / 4 ** k)[:, None]; look = (1.0 + .75 * (dy / rr[:, None]).clamp(-1, 1) - .55 * (dd.clamp(0, 1)) ** 4).clamp_min(.05); inside = (X >= 0) & (X < w_) & (Y >= 0) & (Y < h_); at_ = (Y * w_ + X)[inside]; fl = lay[k].view(NC, -1)
            for c_ in range(NC): fl[c_].index_add_(0, at_, (col[ix[s], c_][:, None] * wg * (look if c_ else 1))[inside])
        i0 = i1
def draw(uv, z, r, area, osc, col, dmap, big=None):
    """uv, z at shutter open, middle, shut (N x 3 ...); everything is added up in layers of coarser and coarser points for big, near drops"""
    lay = [torch.zeros((NC, (H >> k) + 2, (W >> k) + 2), device=dev) for k in range(NL)]
    L = torch.linalg.norm(uv[:, 1] - uv[:, 0], dim=-1) + torch.linalg.norm(uv[:, 2] - uv[:, 1], dim=-1); lev = torch.floor(torch.log2(r.clamp_min(1e-4) / .6) + 1).clamp(0, NL - 1).long(); n = torch.ceil(L / (.6 * 2. ** lev)).clamp(1, 700).long()
    cum = torch.cumsum(n, 0); tot = int(cum[-1]) if len(cum) else 0; start = 0; lim = 24_000_000; i0 = 0
    while i0 < len(n):
        base = int(cum[i0 - 1]) if i0 else 0; i1 = int(torch.searchsorted(cum, torch.tensor([base + lim], device=dev))[0]); i1 = max(i1, i0 + 1); m = n[i0:i1]; ix = torch.repeat_interleave(torch.arange(i0, i1, device=dev), m); st = torch.cumsum(m, 0) - m; j = torch.arange(len(ix), device=dev) - st[ix - i0]; a = (j + .5) / n[ix]
        w0, w1, w2 = (1 - a) * (1 - 2 * a), 4 * a * (1 - a), a * (2 * a - 1); p = uv[ix, 0] * w0[:, None] + uv[ix, 1] * w1[:, None] + uv[ix, 2] * w2[:, None]; zz = z[ix, 0] * w0 + z[ix, 1] * w1 + z[ix, 2] * w2
        ok = (p[:, 0] > -40) & (p[:, 0] < W + 40) & (p[:, 1] > -40) & (p[:, 1] < H + 40)
        if dmap is not None: px = p[:, 0].long().clamp(0, W - 1); py = p[:, 1].long().clamp(0, H - 1); ok &= zz < dmap[py, px] + .12
        ix, p, a = ix[ok], p[ok], a[ok]; wg = area[ix] / n[ix] * (1 + .55 * torch.sin(osc[ix, 0] * a + osc[ix, 1]) * (osc[ix, 0] > 0)); lv = lev[ix]
        for k in range(NL):
            s = lv == k
            if not bool(s.any()): continue
            q = (p[s] / 2 ** k + .5).clamp_min(0); h_, w_ = lay[k].shape[1:]; x, y = q[:, 0].clamp(0, w_ - 1.01), q[:, 1].clamp(0, h_ - 1.01); xi, yi = x.long(), y.long(); fx, fy = x - xi, y - yi; val = (col[ix[s]] * wg[s][:, None]).T / 4 ** k; fl = lay[k].view(NC, -1)
            for ax, ay, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)): fl.index_add_(1, (yi + ay) * w_ + xi + ax, val * ww)
        i0 = i1
    if big is not None: rounds(lay, *big, dmap)
    out = torch.zeros((NC, H, W), device=dev)
    for k in range(NL):
        if k == 0: out += lay[0][:, 1:H + 1, 1:W + 1]      # points are kept with half a point of margin
        else:
            yy = (torch.arange(H, device=dev) + .5) / 2 ** k + .5 - .0; xx = (torch.arange(W, device=dev) + .5) / 2 ** k + .5; h_, w_ = lay[k].shape[1:]; gy, gx = torch.meshgrid(yy, xx, indexing="ij"); grid = torch.stack([gx / (w_ - 1) * 2 - 1, gy / (h_ - 1) * 2 - 1], -1)[None]; out += torch.nn.functional.grid_sample(lay[k][None], grid, mode="bilinear", align_corners=True, padding_mode="zeros")[0]
    return out, tot
half = A.shutter * C.FPS / 2; cl = Cloud(float(np.interp(max(f0 - 26, 0), np.arange(C.N), TAU))); ts = time.time()
for i in np.arange(f0, f1 + .01, A.step):
    qs = (max(i - half, 0), float(i), i + half); X = []; I = []
    for q in qs:
        cl.to(float(np.interp(q, np.arange(C.N), TAU))); X.append(cl.x.clone()); I.append(cl.i.clone())
    k = len(I[0]); n = len(I[2]); x = torch.zeros((n, 3, 3), device=dev); a1 = len(I[1]); x[:, 2] = X[2]; x[:, 1] = torch.cat([X[1], p0[I[2][a1:]]]); x[:, 0] = torch.cat([X[0], p0[I[2][k:]]]); idx = I[2]; to, tc = float(np.interp(qs[0], np.arange(C.N), TAU)), float(np.interp(qs[2], np.arange(C.N), TAU))
    live = ((tc - t0[idx]) / max(tc - to, 1e-6)).clamp(0, 1); uv = []; zz = []
    for j, q in enumerate(qs): u, z, f = project(x[:, j], q); uv.append(u); zz.append(z)
    uv = torch.stack(uv, 1); zz = torch.stack(zz, 1); lo = uv.min(1)[0]; up = uv.max(1)[0]; see = (zz.min(1)[0] > .10) & (up[:, 0] > -30) & (lo[:, 0] < W + 30) & (up[:, 1] > -30) & (lo[:, 1] < H + 30); idx, uv, zz, live = idx[see], uv[see], zz[see], live[see]; d = dia[idx]; z1 = zz[:, 1]
    r = f * d / 2 / z1; area = math.pi * r * r * live; coc = .5 * f * .0011 * (1 / z1 - 1 / 1.2).clamp_min(0); re = torch.sqrt(r * r + coc * coc); rad = d / 2; om = torch.sqrt(8 * .072 / (1000 * rad ** 3)) * (tc - to); osc = torch.stack([torch.where((d > .0011) & (om < 40), om, torch.zeros_like(om)), bright[idx] * 50], -1)
    b, m, kd = bright[idx], brown[idx], kind[idx]; near = C_smooth((re - .75) / 1.3) * (kd == 0); gl = near * .62; o1 = torch.ones_like(b)
    body = torch.stack([o1 * (1 - .42 * near), b * (1 - m) * (kd == 0) * (1 - near) + .10 * near * b, b * m * (kd == 0) * (1 - near) + b * m * near * .20, b * (kd == 1), b.clamp(.5, 1.5) * gl * .55], -1)
    hs = near > .02; hb = (.35 + .65 * bright[idx][hs].clamp(0, 2.5)) * near[hs]; rh = re[hs]; huv = uv[hs].clone(); huv[..., 0] -= .22 * rh[:, None]; huv[..., 1] += .42 * rh[:, None]; hcol = torch.stack([torch.ones_like(hb), 1.25 * hb, torch.zeros_like(hb), torch.zeros_like(hb), torch.zeros_like(hb)], -1)      # the glint of the sky, low in each drop
    hr = (.30 * rh).clamp_min(.45); har = .085 * area[hs] * near[hs]; hosc = osc[hs]
    dm = None; fn = "%s/%04d.npy" % (A.depth, int(i))
    if os.path.exists(fn):
        dm = T(np.load(fn));
        if dm.shape != (H, W): dm = torch.nn.functional.interpolate(dm[None, None], (H, W), mode="nearest")[0, 0]
    bg = re > 2.6; im, tot = draw(torch.cat([uv[~bg], huv]), torch.cat([zz[~bg], zz[hs]]), torch.cat([re[~bg], hr]), torch.cat([area[~bg], har]), torch.cat([osc[~bg], hosc]), torch.cat([body[~bg], hcol]), dm, (uv[bg], zz[bg], re[bg], area[bg], body[bg])); np.savez(A.out + "/%04d.npz" % int(round((i - A.base) / A.step)), s=im.half().cpu().numpy()); cl.clean()
    if i % 8 == 0 or i == f1: print("picture %d: %.2f M in the air, %.2f M seen, %.0f M points, most %.2f, %.1f s, card %.1f GB" % (i, len(cl.i) / 1e6, len(idx) / 1e6, tot / 1e6, float(im[0].max()), time.time() - ts, torch.cuda.max_memory_allocated() / 1e9), flush=True)
