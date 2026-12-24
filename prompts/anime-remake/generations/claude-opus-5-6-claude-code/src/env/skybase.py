"""skybase.py [scale] : the painted open sky (torch). function sky(az, el) -> rgb for any grid of directions, so band and zenith match."""
import torch, math, sys
sys.path.insert(0, '/root/work/anime/env')
from paintlib import *
SUN_EL = 2.7
D = math.pi / 180


def grid_noise(x, y, seed):
    """smooth lattice noise at free positions, 0..1 (hash, no table)"""
    ix, iy = x.floor(), y.floor(); fx, fy = x - ix, y - iy
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    def h(a, b):
        a = a.long(); b = b.long()
        n = (a * 374761393 + b * 668265263 + seed * 144665) & 0x7fffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
        n = (n ^ (n >> 16)) & 0xffff
        return n.float() / 65535
    return (h(ix, iy) * (1 - fx) + h(ix + 1, iy) * fx) * (1 - fy) + (h(ix, iy + 1) * (1 - fx) + h(ix + 1, iy + 1) * fx) * fy


def fbm(x, y, seed, o=4, g=.5, l=2.03):
    a, s, w = 0, 0, 1
    for i in range(o):
        a = a + grid_noise(x * l ** i + 17.3 * i, y * l ** i - 9.1 * i, seed + i) * w; s += w; w *= g
    return a / s


def table(v, pts):
    C = torch.stack([hx(c) for _, c in pts]).to(v.device); X = torch.tensor([p for p, _ in pts], device=v.device, dtype=torch.float32)
    i = torch.searchsorted(X, v.contiguous()).clamp(1, len(pts) - 1)
    f = ((v - X[i - 1]) / (X[i] - X[i - 1])).clamp(0, 1)[..., None]
    f = f * f * (3 - 2 * f) * .4 + f * .6
    return C[i - 1] * (1 - f) + C[i] * f


SUNW = [(-6, '#ffc866'), (0, '#ffca68'), (2.5, '#fdb45c'), (5.5, '#f7955a'), (8.5, '#ea7566'), (12, '#cf627c'), (15.5, '#a4648c'), (19, '#69789a'), (23.5, '#377a90'), (33, '#1f647c'), (60, '#184a6a'), (75, '#163560'), (90, '#172a56')]
AWAY = [(-6, '#ef9a84'), (0, '#ee957f'), (3, '#e57c80'), (7, '#cc6587'), (13, '#a55b92'), (20, '#775799'), (29, '#4d5a96'), (40, '#2f5788'), (56, '#1f4876'), (75, '#183564'), (90, '#172a56')]


def sky(az, el):
    """degrees, tensors of one shape -> (H,W,3)"""
    sa, ca = torch.sin(az * D), torch.cos(az * D); ce, se = torch.cos(el * D), torch.sin(el * D)
    X, Y, Z = sa * ce, ca * ce, se
    ds = torch.acos((Y * math.cos(SUN_EL * D) + Z * math.sin(SUN_EL * D)).clamp(-1, 1)) / D        # degrees from the sun
    w = ss(ds, 20, 120)
    # brush dabs: long flat strokes on a sphere seen from inside -> noise in (X,Y) ring and height
    bx, by = X * 9, Y * 9
    dab = fbm(torch.atan2(X, Y) * 7 * 3 * 1.0, el * .55, 3, 3) - .5 if False else fbm(bx + by * .35, el * .45 + (bx - by) * .15, 3, 4) - .5
    dab2 = fbm(bx * 2.6 + 5, el * 1.9 + by * .5, 9, 3) - .5
    e = el + (dab * 3.4 + dab2 * 1.1) * ss(el, -1, 8)
    # half flat tones
    st = 2.6; q = e / st; f = q - q.floor(); q = (q.floor() + ss(f, .30, .70)) * st
    e = e * .55 + q * .45
    c = table(e, SUNW) * (1 - w[..., None]) + table(e, AWAY) * w[..., None]
    # glow round the sun, three soft steps
    r = ds * (1 + dab * .05)
    g = torch.exp(-r / 9.0) * .85
    for R, a in ((4.0, .09), (8.5, .10), (14.5, .08)):
        g = g + a * (1 - ss(r, R * .90, R * 1.10))
    c = c + (hx('#ffe98a').to(c) - c) * g.clamp(0, .95)[..., None]
    # rays, faint
    an = torch.atan2(Z - math.sin(SUN_EL * D), X)
    ray = fbm(an * 7, torch.zeros_like(an) + 3.3, 21, 3); ray = ss(ray, .50, .72) * torch.exp(-ds / 26) * ss(ds, 3, 12) * ss(Y, 0, .3)
    c = c + (hx('#ffd79a').to(c) - c) * (ray * .22)[..., None]
    # ---- streaks: long thin clouds lying round the horizon, lit from below by the low sun
    v = 1 / (Z.clamp(min=0) + .075); u = az / 360
    fade = ss(el, 1.2, 4.0)
    def pf(u, v, nx, seed, o=4, g=.5):
        """noise that closes round the circle: nx cells per turn"""
        a, w, t = 0, 1, 0
        for i in range(o):
            p = nx * 2 ** i; x = u * p; ix = x.floor(); fx = x - ix; fx = fx * fx * (3 - 2 * fx)
            q = lambda k: grid_noise((k % p) * 1.0, v * 2.0 ** i + 7.7 * i, seed + i)
            a = a + (q(ix) * (1 - fx) + q(ix + 1) * fx) * w; t += w; w *= g
        return a / t
    for seed, nx, fy, th, lo, hi, op in ((31, 26, 2.1, .60, 2.5, 30, .92), (47, 64, 4.6, .60, 4.0, 30, .85), (55, 20, 2.4, .61, 6.0, 30, .55), (91, 34, 5.5, .63, 11.0, 46, .5)):
        wx = pf(u, v * .7, nx // 2, seed + 3, 3) - .5
        big = pf(u, v * .8, max(5, nx // 7), seed + 9, 2)
        def den(vv):
            return pf(u + wx * .22 / nx, vv * fy + wx * 1.1, nx, seed, 5, .52) + (big - .5) * .42
        n = den(v); below = den(v + .16 / fy)       # a little nearer to the horizon
        t = th + (1 - ss(el, lo, lo + 4) * (1 - ss(el, hi * .5, hi))) * .30
        m = (el < 47).float() * ss(n, t, t + .03) * .8 + (el < 47).float() * ss(n, t - .03, t + .06) * .2
        l = ss(n - below, -.004, .020) * .8 + (1 - ss(n, t + .01, t + .05)) * .35
        l = l.clamp(0, 1)
        lit = table(el, [(-5, '#ffe290'), (6, '#ffdc8c'), (14, '#fdc78e'), (24, '#fbd6a4'), (50, '#e6d8bc')]) * (1 - w[..., None]) + table(el, [(-5, '#f9b08c'), (8, '#f49a8c'), (18, '#e69aa4'), (30, '#cbabc4'), (50, '#a3b5c8')]) * w[..., None]
        sh = table(el, [(-5, '#f0985e'), (6, '#e5815f'), (14, '#cc6c74'), (24, '#94708f'), (50, '#4f7d92')]) * (1 - w[..., None]) + table(el, [(-5, '#cf6f80'), (8, '#b0608a'), (18, '#85609e'), (30, '#5a66a2'), (50, '#3d6496')]) * w[..., None]
        col = sh * (1 - l[..., None]) + lit * l[..., None]
        a = (m * fade * op)[..., None]
        c = c * (1 - a) + col * a
    # stars
    s = ss(el, 34, 62)
    for sc, seed, amt, siz in ((58, 71, .93, .085), (24, 83, .965, .048)):
        k = 1 / (1 + Z.clamp(min=0)); sx, sy = X * k * sc * 2, Y * k * sc * 2
        ix, iy = sx.floor(), sy.floor()
        rnd = grid_noise(ix, iy, seed); ox = grid_noise(ix, iy, seed + 1) * .5 + .25; oy = grid_noise(ix, iy, seed + 2) * .5 + .25
        dd = ((sx - ix - ox) ** 2 + (sy - iy - oy) ** 2).sqrt()
        b = (1 - ss(dd, siz * .5, siz)) * (rnd > amt).float() * ss(rnd, amt - .01, 1.0)
        c = c + (hx('#dff3ea').to(c) - c) * (b * s * .85)[..., None]
    return c.clamp(0, 1)
