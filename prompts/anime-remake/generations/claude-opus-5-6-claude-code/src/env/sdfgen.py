"""sdfgen.py moon skull vert : solid shapes as distance grids (torch) -> tmp/env/sdf/<name>.npz (grid, origin, voxel)"""
import torch, sys, math, os, time
import numpy as np
sys.path.insert(0, '/root/work/anime/env')
torch.set_num_threads(24)
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
O = '/root/work/anime/tmp/env/sdf'; os.makedirs(O, exist_ok=True)
V = lambda *a: torch.tensor(a, device=DEV, dtype=torch.float32)


def grid(lo, hi, h):
    ax = [torch.arange(a, b, h, device=DEV) for a, b in zip(lo, hi)]
    return torch.stack(torch.meshgrid(*ax, indexing='ij'), -1)


def smin(a, b, k):
    h = (.5 + .5 * (b - a) / k).clamp(0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k): return -smin(-a, -b, k)


def cone(p, a, b, ra, rb, sq=None):
    """round cone between two points; sq scales the axes (flattening)"""
    a, b = V(*a), V(*b)
    if sq is not None:
        s = V(*sq); p = p * s; a = a * s; b = b * s
    d = b - a; t = (((p - a) @ d) / (d @ d)).clamp(0, 1)
    return (p - a - d * t[..., None]).norm(dim=-1) - (ra + (rb - ra) * t)


def ell(p, c, r):
    q = (p - V(*c)) / V(*r); n = q.norm(dim=-1); return (n - 1) * min(r)


def hashn(ix, iy, iz, seed):
    n = (ix.long() * 374761393 + iy.long() * 668265263 + iz.long() * 1440662683 + seed * 144665) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xffff).float() / 65535


def noise(p, seed=0):
    i = p.floor(); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                r = r + hashn(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed) * w
    return r


def fbm(p, seed=0, o=4, g=.5):
    r, s, w = 0, 0, 1
    for i in range(o): r = r + noise(p * 2.03 ** i + 11.3 * i, seed + i) * w; s += w; w *= g
    return r / s


def cell(p, seed=0):
    """distance to the border of random cells (crack lines), and a random number per cell"""
    i = p.floor(); d1 = torch.full(p.shape[:-1], 9., device=DEV); d2 = d1.clone(); idn = d1.clone()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                q = i + V(a, b, c)
                o = torch.stack([hashn(q[..., 0], q[..., 1], q[..., 2], seed + k) for k in range(3)], -1)
                d = (q + o - p).norm(dim=-1); n = hashn(q[..., 0], q[..., 1], q[..., 2], seed + 5)
                m = d < d1; d2 = torch.where(m, d1, torch.minimum(d2, d)); idn = torch.where(m, n, idn); d1 = torch.where(m, d, d1)
    return d2 - d1, idn


def save(name, d, lo, h):
    np.savez(f'{O}/{name}.npz', d=d.half().cpu().numpy(), lo=np.array(lo, np.float32), h=h); print(name, tuple(d.shape), flush=True)


def moon():
    """unit ball, seen from -Y, X right, Z up. The palm hit at P0; five long pieces fly to the upper right."""
    h = .0075; lo = (-1.08,) * 3; p = grid(lo, (1.08,) * 3, h)
    g = torch.Generator().manual_seed(4)
    r = p.norm(dim=-1); base = r - 1
    # craters: a flat floor with a raised rim
    hgt = (fbm(p * 2.2, 1, 5) - .5) * .05
    u = p / r.clamp(min=.05)[..., None]
    cs = [((-.55, -.80, .10), .19), ((-.12, -.93, -.42), .15), ((-.62, -.62, -.50), .12), ((-.34, -.86, .42), .11), ((.30, -.90, -.38), .10), ((.05, -.96, -.72), .13), ((-.80, -.55, .30), .09), ((-.25, -.97, -.10), .07), ((.52, -.80, -.52), .08), ((.62, -.80, .10), .12), ((.30, -.80, .62), .09), ((-.05, -.80, .75), .08)]
    for i in range(46):
        v = torch.randn(3, generator=g); v[1] = -abs(v[1]) - .15; cs.append((tuple((v / v.norm()).tolist()), .018 + .05 * float(torch.rand(1, generator=g)) ** 2))
    for c, R in cs:
        c = V(*c); c = c / c.norm(); d = (u - c).norm(dim=-1) / R * (1 + (fbm(p * 7, 8, 2) - .5) * .25)
        hgt = hgt - R * .17 * (1 - ((d - .62) / .3).clamp(0, 1)) + R * .10 * torch.exp(-((d - 1.02) / .16) ** 2)
    ball = base - hgt
    # the break, drawn in the picture plane
    P0 = (.12, .06)
    x, z = p[..., 0] - P0[0], p[..., 2] - P0[1]
    j = (fbm(p * 3.1, 31, 4) - .5); j2 = (fbm(p * 9, 35, 3) - .5)
    rho = (x * x + z * z).sqrt() * (1 + j * .35 + j2 * .10); th = torch.atan2(z, x) * 180 / math.pi + j * 26 + j2 * 9
    edges = [-24, 4, 27, 49, 71, 112]
    # fingers: long slabs of even width that fan out from the palm
    FN = [(-14, .100, .10), (17, .078, .02), (42, .088, -.02), (66, .086, .0), (91, .074, .05)]
    sector = []; hole = .25
    for a, wd, st in FN:
        t = a * math.pi / 180; ca, sa = math.cos(t), math.sin(t); al = x * ca + z * sa; ac = -x * sa + z * ca + j * .22 + j2 * .13 + (al - .6) ** 2 * (.25 if a > 40 else -.25)
        kn = ((al - (.66 + .03 * math.sin(a))) + ac * .5 + j * .3).abs()
        A1 = torch.maximum(.012 - kn, al - 1.02 - st * .5 - j * .4)
        B1 = ac.abs() - wd * (1.12 - .55 * ((al - .45) / .6).clamp(0, 1) ** 1.5) * ((al - .22 - st) / .16).clamp(.05, 1) ** .6
        sector.append(torch.maximum(torch.maximum(A1, B1), .24 + st + j * .3 + j2 * .16 - al))
    allf = torch.maximum(torch.maximum((edges[0] - th), (th - edges[-1])) * math.pi / 180 * rho.clamp(min=.1), torch.zeros_like(th) - 9)
    inwedge = torch.maximum(allf, -(rho - .0) * 0 - .0 + allf)
    body = torch.maximum(ball, -torch.minimum(allf, rho - hole))
    # cracks run from the palm into the body
    for a, L, wd in ((200, .62, .020), (165, .5, .014), (243, .75, .022), (285, .55, .016), (318, .42, .012)):
        t = a * math.pi / 180; ca, sa = math.cos(t), math.sin(t)
        al = x * ca + z * sa; ac = (-x * sa + z * ca) + j * .22 + j2 * .10
        w = wd * (1 - al / L).clamp(0, 1) + (al < 0) * -1 - (al > L) * 1.0
        body = torch.maximum(body, torch.minimum(w - ac.abs(), -(r - .80)))
    save('moon_0', body, lo, h)
    knuck = [.95, .62, .72, .66, 2]
    for i in range(5):
        f = torch.maximum(ball, sector[i])
        f = torch.maximum(f, .25 - r - p[..., 1] * .3)
        f = torch.maximum(f, p[..., 1] - .30 + j * .5)        # the back is gone: slabs, not wedges
        f = torch.maximum(f, .30 + j * .2 - r)
        c = p[f < 0].mean(0)
        k = (p[f < 0]); print('piece', i, [round(v, 2) for v in c.tolist()], len(k))
        save(f'moon_{i + 1}', f, lo, h)
    # rubble
    q = grid((-1.1,) * 3, (1.1,) * 3, .05)
    for i in range(6):
        d = q.norm(dim=-1) - .8
        for k in range(9):
            v = torch.randn(3, generator=g); v = (v / v.norm()).to(DEV); d = torch.maximum(d, q @ v - (.42 + .3 * float(torch.rand(1, generator=g))))
        save(f'rub_{i}', d + (fbm(q * 3, 60 + i, 3) - .5) * .12, (-1.1,) * 3, .05)


def skull():
    """18 m long, nose to +X, water at z=0, both sides alike apart from the damage"""
    h = .055; lo = (-8.6, -4.6, -2.2); p = grid(lo, (10.8, 4.6, 7.4), h)
    raw = p; y0 = p[..., 1]
    p = torch.stack([p[..., 0], y0.abs(), p[..., 2]], -1)
    w = (fbm(raw * .8, 3, 3) - .5)
    p = p + w[..., None] * .22
    d = ell(p, (-3.9, 0, 3.7), (3.5, 2.6, 2.2))
    d = smin(d, cone(p, (-2, 0, 3.5), (4, 0, 2.7), 2.25, 1.55, (1, 1, 1.12)), .8)
    d = smin(d, cone(p, (4, 0, 2.7), (9.0, 0, 2.15), 1.45, 1.0, (1, .95, 1.0)), .7)
    d = smin(d, cone(p, (-2.4, 0, 5.4), (8.3, 0, 3.05), .55, .32), .8)           # ridge of the nose
    d = smin(d, cone(p, (9.1, 0, 2.3), (9.6, 0, 1.6), 1.05, .55), .5)
    d = smin(d, cone(p, (2.0, 1.5, 3.7), (8.0, .85, 2.75), .42, .30), .5)         # side ridge
    d = smin(d, cone(p, (1.6, 1.75, 4.5), (-3.6, 2.7, 5.0), .55, .62), .45)       # brow
    d = smin(d, cone(p, (1.7, 1.75, 4.5), (2.5, 1.9, 5.0), .4, .1), .3)
    d = smin(d, cone(p, (1.3, 2.05, 1.75), (-5.4, 3.15, 1.75), .52, .58), .4)      # cheek
    d = smin(d, cone(p, (-5.4, 3.1, 1.6), (-6.2, 2.5, 4.2), .62, .8), .5)
    d = smin(d, cone(p, (-5.6, 3.1, 1.6), (-7.0, 3.5, .9), .5, .12), .35)
    d = smin(d, cone(p, (.6, 2.15, 2.0), (.9, 1.95, 4.2), .42, .4), .35)           # in front of the eye
    d = smin(d, cone(p, (-2.7, 2.75, 1.9), (-2.8, 2.75, 4.8), .40, .5), .35)        # behind it
    # hollows
    d = smax(d, -ell(p, (-.9, 2.65, 3.45), (1.35, 1.7, .92)), .18)
    d = smax(d, -cone(p, (-.6, 2.7, 3.55), (.75, 2.45, 3.05), .62, .30), .16)       # the socket runs to a point in front
    d = smax(d, -ell(p, (-4.3, 3.3, 3.15), (1.15, 1.9, .85)), .22)
    d = smax(d, -cone(p, (1.9, 2.3, 2.75), (4.3, 1.9, 2.55), .62, .40), .2)
    d = smax(d, -cone(p, (5.2, 1.65, 2.45), (6.4, 1.4, 2.35), .30, .20), .15)
    d = smax(d, -cone(p, (7.7, 1.15, 2.85), (8.7, .85, 2.65), .42, .22), .15)
    d = smax(d, -ell(p, (2.5, 0, .55), (8.4, 1.05, 1.15)), .25)                     # palate
    d = smax(d, -ell(p, (-7.2, 0, 2.7), (1.1, .8, .8)), .2)
    # gum line and teeth
    xs = [9.35, 8.70, 7.85, 7.0, 6.1, 5.2, 4.3, 3.45, 2.65, 1.9, 1.2, .6]
    ln = [1.5, 2.1, 2.5, 1.7, 1.3, 1.9, 1.6, 1.25, 1.45, 1.1, .9, .7]
    for i, (x, L) in enumerate(zip(xs, ln)):
        t = (9.35 - x) / 8.5; yy = .45 + .72 * min(1, t * 5) + .85 * t; z = 1.55 + .1 * math.sin(i * 2.1)
        if i == 0: yy = .33
        rr = .15 + .085 * L / 2
        d = smin(d, cone(p, (x, yy, z + .25), (x, yy + .02, z - .1), rr * 1.25, rr * 1.1), .12)
        t2 = cone(p, (x, yy, z), (x - .34, yy + .12, z - L * 1.05), rr, .02)
        if i in (5, 9): t2 = torch.where(y0 > 0, t2, cone(p, (x, yy, z), (x - .05, yy + .02, z - L * .35), rr, rr * .6))
        d = smin(d, t2, .05)
    # lower jaw, half under water
    j = smin(cone(p, (9.0, .35, -.75), (3, 1.75, -.55), .62, .72, (1, 1.2, 1)), cone(p, (3, 1.75, -.55), (-5.6, 3.05, .75), .72, .62, (1, 1.25, .9)), .4)
    j = smin(j, cone(p, (-3.2, 2.6, .5), (-4.4, 2.75, 1.9), .5, .3), .4)
    for i, x in enumerate([8.4, 7.55, 6.7, 5.9, 5.0, 4.2, 3.4, 2.6, 1.8]):
        t = (9.0 - x) / 6; yy = .35 + 1.35 * t; L = [1.5, 1.1, 1.5, 1.2, 1.0, 1.2, .9, .8, .7][i]
        j = smin(j, cone(p, (x, yy, -.25), (x + .1, yy + .12, -.1 + L), .20, .03), .08)
    d = torch.minimum(d, j)
    # weather: grooves along the nose, pits, cracks
    q = raw * V(.45, 2.6, 2.6); gr = fbm(q, 12, 3)
    d = d + ((gr - .5).abs() * -.0 + (gr - .5)) * .13 + (fbm(raw * 1.7, 17, 3) - .5) * .06
    cr, _ = cell(raw * .42 + (fbm(raw * 1.3, 40, 3) - .5)[..., None] * .9, 7)
    d = d + (.055 - cr).clamp(min=0) * 2.6
    # one hole struck into the skull
    d = torch.maximum(d, -(raw - V(-2.6, -1.3, 5.6)).norm(dim=-1) + .75 + (fbm(raw * 1.9, 77, 3) - .5) * .9)
    save('skull', d, lo, h)


def vert():
    """one back bone, 1 = length of the body; X along the spine (to the head), Z up. three kinds: chest, neck, tail"""
    for k, (sp, tr, lean) in enumerate(((2.5, 1.15, -.55), (1.25, .8, -.35), (.9, .55, -.3))):
        h = .028; lo = (-1.6, -1.45, -.85); p = grid(lo, (1.0, 1.45, 3.3 if k == 0 else 2.1), h); raw = p
        p = torch.stack([p[..., 0], p[..., 1].abs(), p[..., 2]], -1) + ((fbm(raw * 1.7, 5 + k, 3) - .5) * .10)[..., None]
        rr = (p[..., 1] ** 2 + p[..., 2] ** 2).sqrt(); sp_r = .40 + .16 * (p[..., 0].abs() / .45).clamp(0, 1) ** 2.2
        d = torch.maximum(rr - sp_r, p[..., 0].abs() - .45) - .035
        d = smin(d, cone(p, (-.05, 0, .42), (-.12, 0, .85), .34, .22), .14)
        q = p.clone(); q[..., 0] = q[..., 0] + .22 * ((q[..., 2] - .7) / sp).clamp(0, 1) ** 2 * sp * .5
        bl = cone(q, (-.10, 0, .7), (lean * .5, 0, sp * (1.0 + .10 * k)), .34, .07, (1, 2.4, 1)) * .5 + (fbm(raw * V(1.5, 1, 3), 50 + k, 3) - .5) * .10
        d = smin(d, bl, .12)
        d = smin(d, cone(p, (-.02, .3, .42), (-.22, tr, .62), .20, .13, (1, 1, 1.3)), .12)
        d = smin(d, cone(p, (-.22, tr - .05, .62), (-.28, tr + .10, .60), .17, .12), .10)
        d = smin(d, cone(p, (.15, .2, .55), (.62, .30, .68), .15, .09), .10)
        d = smin(d, cone(p, (-.2, .2, .55), (-.62, .22, .50), .14, .08), .10)
        d = smax(d, -cone(p, (-.9, 0, .56), (.9, 0, .56), .13, .13), .05)
        d = d + (fbm(raw * V(2, 6, 3), 20 + k, 3) - .5) * .06
        save(f'vert_{k}', d, lo, h)


for n in sys.argv[1:] or ['moon', 'skull', 'vert']:
    t = time.time(); globals()[n](); print(n, f'{time.time() - t:.1f}s')
