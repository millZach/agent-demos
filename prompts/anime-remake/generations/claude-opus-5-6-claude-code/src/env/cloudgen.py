"""cloudgen.py <name|all> - cumulus shapes as signed distance on a grid (torch): spheres on spheres on spheres, flat torn base.
writes tmp/env/cl/<name>.npy (density, half float, z y x order -> saved as x,y,z)"""
import torch, sys, math, os, time, json
import numpy as np
import torch.nn.functional as F
OUT = '/root/work/anime/tmp/env/cl'
os.makedirs(OUT, exist_ok=True)
D = 'cuda'

# towers: x, height of the top, radius at the base (all as part of the width), more towers = wider cloud
SH = dict(
    # huge near towers
    n1=dict(seed=11, size=(680, 420, 560), tow=[(-.22, .60, .20), (.02, .86, .22), (.24, .52, .17), (-.38, .30, .13), (.40, .28, .11)]),
    n2=dict(seed=23, size=(680, 420, 600), tow=[(-.16, .92, .21), (.12, .70, .22), (.32, .40, .16), (-.36, .36, .14)]),
    n3=dict(seed=37, size=(760, 400, 460), tow=[(-.30, .42, .17), (-.06, .66, .19), (.18, .50, .18), (.38, .26, .12)]),
    n4=dict(seed=41, size=(760, 420, 520), tow=[(-.34, .34, .15), (-.10, .58, .20), (.14, .80, .21), (.36, .42, .14)]),
    n5=dict(seed=59, size=(700, 400, 480), tow=[(-.26, .72, .19), (.04, .48, .19), (.30, .34, .16)]),
    # middle and far banks
    f1=dict(seed=61, size=(860, 320, 300), tow=[(-.40, .16, .09), (-.24, .26, .12), (-.04, .20, .12), (.16, .28, .13), (.36, .16, .10)]),
    f2=dict(seed=73, size=(860, 320, 320), tow=[(-.38, .20, .10), (-.18, .16, .11), (.02, .30, .13), (.22, .20, .12), (.40, .12, .08)]),
    f3=dict(seed=83, size=(760, 320, 340), tow=[(-.30, .22, .12), (-.06, .34, .14), (.18, .22, .13), (.38, .12, .08)]),
    f4=dict(seed=97, size=(860, 300, 260), tow=[(-.40, .10, .08), (-.22, .16, .10), (0, .14, .11), (.20, .20, .11), (.38, .12, .08)]),
    # torn small one for the top of the sky
    t1=dict(seed=103, size=(620, 380, 260), tow=[(-.28, .14, .10), (-.06, .22, .13), (.18, .16, .11), (.36, .08, .06)], torn=1),
)


def noise(shape, cell, g):
    s = [int(n / cell) + 3 for n in shape]
    a = torch.rand(1, 1, *s, generator=g, device=D)
    big = [int(round((k - 1) * cell)) + 1 for k in s]
    b = F.interpolate(a, size=[min(n + int(cell) + 1, m) for n, m in zip(shape, big)], mode='trilinear', align_corners=False) if 0 else None
    # smooth value noise
    ax = [torch.arange(n, device=D, dtype=torch.float32) / cell + .37 for n in shape]
    i = [x.floor().long() for x in ax]
    f = [(x - x.floor()) for x in ax]
    f = [t * t * t * (t * (t * 6 - 15) + 10) for t in f]
    a = a[0, 0]
    a = a[i[0]] * (1 - f[0])[:, None, None] + a[i[0] + 1] * f[0][:, None, None]
    a = a[:, i[1]] * (1 - f[1])[None, :, None] + a[:, i[1] + 1] * f[1][None, :, None]
    a = a[:, :, i[2]] * (1 - f[2])[None, None] + a[:, :, i[2] + 1] * f[2][None, None]
    return a


def stamp(d, c, r, k=0.0):
    """d = min(d, sphere) for many spheres of about the same size"""
    nx, ny, nz = d.shape
    R = int(r.max() * 1.35) + 3
    if R > 60:
        X, Y, Z = [torch.arange(n, device=D, dtype=torch.float32) for n in d.shape]
        for q, rr in zip(c, r):
            s = ((X[:, None, None] - q[0]) ** 2 + (Y[None, :, None] - q[1]) ** 2 + (Z[None, None] - q[2]) ** 2).sqrt_() - rr
            if k:
                h = (.5 + .5 * (d - s) / k).clamp_(0, 1)
                d.copy_(d * (1 - h) + s * h - k * h * (1 - h))
            else:
                torch.minimum(d, s, out=d)
        return
    o = torch.arange(-R, R + 1, device=D)
    ox, oy, oz = torch.meshgrid(o, o, o, indexing='ij')
    O = torch.stack([ox, oy, oz], -1).reshape(-1, 3)
    O = O[(O.float().norm(dim=1) <= R)]
    B = max(1, int(6e7 // len(O)))
    fl = d.view(-1)
    for i in range(0, len(c), B):
        q, rr = c[i:i + B], r[i:i + B]
        b = q.round().long()
        p = b[:, None] + O[None]
        ok = ((p >= 0) & (p < torch.tensor([nx, ny, nz], device=D))).all(-1)
        s = (p.float() - q[:, None]).norm(dim=-1) - rr[:, None]
        idx = (p[..., 0] * ny + p[..., 1]) * nz + p[..., 2]
        fl.scatter_reduce_(0, idx[ok], s[ok], 'amin')


def at(d, c):
    p = c.round().long()
    for i, n in enumerate(d.shape):
        p[:, i].clamp_(0, n - 1)
    return d[p[:, 0], p[:, 1], p[:, 2]]


def make(name):
    t0 = time.time()
    s = SH[name]
    g = torch.Generator(device=D)
    g.manual_seed(s['seed'])
    U = lambda *n: torch.rand(*n, generator=g, device=D)
    nx, ny, nz = s['size']
    base = 36.0
    W = nx * .92; SQ = .74      # keep room at the sides, a cloud must end by itself
    d = torch.full((nx, ny, nz), 60.0, device=D)
    # big bodies: a pile per tower, getting smaller to the top
    C, R = [], []
    for x, h, r in s['tow']:
        n = max(3, int(h / r * 3.2))
        for i in range(n):
            u = i / (n - 1)
            rr = r * W * (1 - .52 * u) * (.62 + .3 * U(1).item())
            z = base + rr * .35 + u * (h * W - rr * 1.2)
            lean = (U(2) - .5) * r * W * 1.25 * (1 - .35 * u)
            C.append([nx / 2 + x * W * SQ + lean[0].item(), ny / 2 + lean[1].item() * .8, z])
            R.append(rr)
    C = torch.tensor(C, device=D); R = torch.tensor(R, device=D)
    m = (C[:, 0] - R * 1.4 > 0) & (C[:, 0] + R * 1.4 < nx)
    R = torch.where(m, R, torch.minimum(C[:, 0], nx - C[:, 0]) / 1.45)
    R = torch.minimum(R, torch.minimum(C[:, 1], ny - C[:, 1]) / 1.4)
    stamp(d, C, R, k=14.0)
    lev = [(22, .34, .62, .35), (18, .28, .58, .40), (16, .28, .55, .45), (10, .3, .5, .5)]
    P, PR = C, R
    for L, (n, a, b, out) in enumerate(lev):
        v = torch.randn(len(P), n, 3, generator=g, device=D)
        v[..., 2] = v[..., 2] * .9 + .25
        v = v / v.norm(dim=-1, keepdim=True)
        r = PR[:, None] * (a + (b - a) * U(len(P), n) ** 1.6)
        c = P[:, None] + v * (PR[:, None] * (.96 + .16 * U(len(P), n)))[..., None]
        c, r = c.reshape(-1, 3), r.reshape(-1)
        e = at(d, c)
        ok = (e > -out * r) & (e < r * .8) & (c[:, 2] > base - r * .1) & (r > 2.2)
        ok &= (c[:, 0] - r > 4) & (c[:, 0] + r < nx - 4) & (c[:, 1] - r > 4) & (c[:, 1] + r < ny - 4) & (c[:, 2] + r < nz - 4)
        c, r = c[ok], r[ok]
        for lo in (0, 3, 5, 8, 13, 21, 34, 55, 90):
            q = (r >= lo) & (r < {0: 3, 3: 5, 5: 8, 8: 13, 13: 21, 21: 34, 34: 55, 55: 90, 90: 999}[lo])
            if q.any():
                stamp(d, c[q], r[q])
        P, PR = c, r
        print(name, 'level', L, len(c), f'{time.time() - t0:.1f}s', flush=True)
    # billow noise on the surface, stronger at the bottom
    z = torch.arange(nz, device=D, dtype=torch.float32)
    low = ((base + 90 - z) / 90).clamp(0, 1)[None, None]
    for cell, amp in ((52, 7.0), (24, 5.0), (12, 3.4), (6, 1.8)):
        nn = noise(d.shape, cell, g)
        d += ((nn - .5).abs() * 2 * amp - amp * .42) * (1 + low * 1.2)
        del nn
    # flat torn base
    nb = noise((nx, ny, 1), 60, g) * 26 + noise((nx, ny, 1), 22, g) * 12
    plane = base + nb - 12 - z[None, None]
    k = 10.0
    h = (.5 + .5 * (plane - d) / k).clamp(0, 1)
    d = d * (1 - h) + plane * h + k * h * (1 - h)
    # never touch the box
    xe = torch.arange(nx, device=D).float(); xe = 22 - torch.minimum(xe, nx - 1 - xe)
    ye = torch.arange(ny, device=D).float(); ye = 16 - torch.minimum(ye, ny - 1 - ye)
    en = noise(d.shape, 30, g) * 26 + noise(d.shape, 12, g) * 10
    for q in (xe[:, None, None] + en, ye[None, :, None] + en):
        h = (.5 + .5 * (q - d) / 16).clamp(0, 1); d = d * (1 - h) + q * h + 16 * h * (1 - h)
    # inside 1, outside 0, about two voxels wide
    rho = (-d / 2.2 + .3).clamp(0, 1)
    # soft wisps that hang at the bottom and trail at the ends
    w = noise((nx, ny, nz), 34, g) * .55 + noise((nx, ny, nz), 15, g) * .3 + noise((nx, ny, nz), 7, g) * .15
    near = (1 - d.clamp(0, 40) / 40) * ((base + 50 - z).clamp(0, 70) / 70)[None, None]
    ws = ((w - .50) * 4).clamp(0, 1) * near * .10
    if s.get('torn'):
        rho = rho * ((w - .36) * 6).clamp(0, 1)
        ws *= 2.5
    rho = torch.maximum(rho, ws)
    e = 5
    rho[:e] = 0; rho[-e:] = 0; rho[:, :e] = 0; rho[:, -e:] = 0; rho[:, :, :e] = 0; rho[:, :, -e:] = 0
    np.save(f'{OUT}/{name}.npy', rho.half().cpu().numpy())
    print(name, 'done', tuple(rho.shape), f'filled {rho.mean().item():.3f}', f'{time.time() - t0:.1f}s', flush=True)


names = sys.argv[1:] or ['n1']
for n in (SH if names == ['all'] else names):
    make(n)
