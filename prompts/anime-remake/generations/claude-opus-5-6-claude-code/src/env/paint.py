"""paint.py <cloud picture> ... : light picture (brushed) -> painted RGBA png in cl/<name>_p.png"""
import sys, json, time
import numpy as np, torch
from PIL import Image
sys.path.insert(0, '/root/work/anime/env')
from paintlib import *
T = '/root/work/anime/tmp/env/cl'
DEV = 'cuda' if torch.cuda.is_available() and '--gpu' in sys.argv else 'cpu'
UP = ['#1b3f5c', '#275a72', '#3b7688', '#5b969d', '#8cb9b0']            # shade under open sky
LOW = ['#443c6e', '#584f84', '#736596', '#957ba2', '#c096a6']           # shade over the lake
HAZE = ['#a8587c', '#c56a7c', '#dd8078', '#ee9a78', '#f8b684']          # far away, low
SUN_A = ['#d8735f', '#f3a35f', '#fbd07c', '#fdeaae', '#fff7da']         # toward the sun
IN = ['#7d4a82', '#9a5783', '#b86984', '#d28184', '#e89c8a']            # hollows inside sunlit cloud
SUN_B = ['#96507f', '#c5667d', '#e98878', '#f8b085', '#ffdfb0']         # away from it


def paint(name, far=0.0):
    t0 = time.time()
    k = torch.from_numpy(np.load(f'{T}/{name}_k.npy').astype(np.float32)); J = json.load(open(f'{T}/{name}.json'))
    k = torch.nan_to_num(k)
    k = k.to(DEV); H, W = k.shape[1:3]; u = W / 1600 * .8
    al = k[0, ..., 3]
    rgb0 = k[0, ..., :3] / al.clamp(min=.05)[..., None]; hf = rgb0; rgb1 = k[1, ..., :3] / k[1, ..., 3].clamp(min=.05)[..., None]
    S = rgb0[..., 0] * .75 + rgb1[..., 0] * .25
    TT = rgb0[..., 1] * .75 + rgb1[..., 1] * .25; B = rgb0[..., 2] * .5 + rgb1[..., 2] * .5
    if far:                                  # far ones are simpler: fewer, larger forms
        q = (.9 + 5.5 * ss(torch.tensor(abs(J['az']) / 1.0), 50, 130).item()) * u; S, TT, B = blur(S, q), blur(TT, q), blur(B, q)
    full = al > .9
    v = TT + .22 * B
    lo, hi = torch.quantile(v[full][::7][:4000000], torch.tensor([.04, .97], device=DEV))
    v = ((v - lo) / (hi - lo)).clamp(0, 1.2)
    # every billow gets its own light top and dark foot
    def loc(x, r):
        mk = (al > .5).float(); b = blur(x * mk, r) / blur(mk, r).clamp(min=.05); return x - b
    v = v * .80 + .08 + loc(v, 40 * u) * .55 + loc(v, 9 * u) * .55
    # brush: large slow changes of pressure, hair along the forms
    n1 = noise2(H, W, 60 * u, 5, dev=DEV) * .6 + noise2(H, W, 26 * u, 6, dev=DEV) * .4 - .5
    h1 = hair(v, 22, 3, 3 * u, 1.3 * u); h2 = hair(v, 36, 4, 6 * u, 2.6 * u)
    v = v + n1 * .10 + h1 * .016 + h2 * .020
    yy = torch.linspace(1, 0, H, device=DEV)[:, None].expand(H, W)
    low = (B / (TT * 1.3 + B + 1e-4)); low = ss(low + n1 * .12, .40, .78)
    w = min(1, abs(J['az']) / 150)
    up = ramp(v, UP, .22, .55); lw = ramp(v, LOW, .22, .55)
    c = up * (1 - low[..., None]) + lw * low[..., None]
    c = c * (1 - .25 * w) + lw * .25 * w
    if far:
        hz = far * (1 - .45 * ss(yy, .2, .9))[..., None]
        c = c * (1 - hz) + ramp(v, HAZE) * hz
    # sun, on top of the shade
    sn = S * 1.0 + n1 * .10 * (S > .02) + (h1 * .012 + h2 * .010) * (S > .1)
    sn = sn + loc(S, 14 * u) * .5 * (1 - .8 * w * (far > 0))
    s99 = torch.quantile(S[full][::7][:4000000], .995).clamp(min=.5)
    lit = (S > .12 * s99) & full
    md = (sn[lit].median() / (s99 * .92)).clamp(.12, .85) if lit.any() else torch.tensor(.4)
    x = (sn / (s99 * .92)).clamp(0, 1) ** (torch.log(torch.tensor(.50 - .10 * w)) / torch.log(md.cpu())).item()
    x = (x * (.62 + .50 * v.clamp(0, 1)) + loc(S / s99, 22 * u) * .35 * (1 - .7 * w * (far > 0))).clamp(0, 1) * (S > .01)
    sc = ramp(x, SUN_A, .2, .6) * (1 - w) + ramp(x, SUN_B, .2, .6) * w
    e = .13
    m = ss(x, e, e + .05)
    glow = ss(x, .02, e + .05) * .45
    warm = (hx('#c9657a') * (1 - w) + hx('#a4508a') * w).to(DEV)
    nb = (ss(blur(m, 34 * u) / blur(al, 34 * u).clamp(min=.05), .16, .52) * (.35 + .62 * w))[..., None]; c = c * (1 - nb) + ramp(v, IN, .22, .55) * nb
    c = c * (1 - glow[..., None]) + warm * glow[..., None]
    c = c * (1 - m[..., None]) + sc * m[..., None]
    # hot thin edge: where the sun shines through
    c = (c * (1 + h1[..., None] * .012)).clamp(0, 1)
    crisp = ss(al, .38, .62); soft = ss(al, .05, .95)
    base = ss(low, .6, .95) * ss(-yy, -.30, -.10)
    a = crisp * (1 - base) + ss(al, .32, .8) * base
    im = torch.cat([c, a[..., None]], -1).cpu()
    Image.fromarray((im.numpy() * 255 + .5).clip(0, 255).astype(np.uint8), 'RGBA').save(f'{T}/{name}_p.png', compress_level=1)
    print('PAINT', name, (W, H), f'{time.time() - t0:.1f}s', flush=True)
    return im


if __name__ == '__main__':
    for a in [x for x in sys.argv[1:] if x != '--gpu']:
        n, *r = a.split(':'); im = paint(n, float(r[0]) if r else 0)
        bg = ramp(torch.linspace(1, 0, im.shape[0]), ['#f08c62', '#d86a78', '#7a6a94', '#2f6f86', '#1f5a74'], flat=0)[:, None]
        o = im[..., :3] * im[..., 3:] + bg * (1 - im[..., 3:])
        Image.fromarray((o.numpy() * 255).astype(np.uint8)).save(f'/root/work/anime/tmp/env/{n}_p.jpg', quality=92)
