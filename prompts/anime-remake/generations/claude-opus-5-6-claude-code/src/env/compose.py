"""compose.py [scale] [base] [far] [near] : painted clouds + open sky -> share/tex/sky_{base,far,near}.png (band -5..55 deg) and cap_*.png (zenith, 45..90 deg)"""
import sys, json, time, math, os
import numpy as np, torch
import torch.nn.functional as F
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, '/root/work/anime/env')
from paintlib import *
from skybase import sky, D, fbm, table, SUNW, AWAY, grid_noise
T = '/root/work/anime/tmp/env/cl'; O = '/root/work/anime/share/tex'; os.makedirs(O, exist_ok=True)
A = sys.argv[1:]; sc = float(A[0]) if A else 1.0; what = A[1:] or ['base', 'far', 'near']
W = int(16384 * sc); H = int(W * 60 / 360); C = int(5120 * sc); CR = 46.0
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
E0, E1 = -5.0, 55.0
rows = [l.split() for l in open('/root/work/anime/env/clouds.txt') if l.strip() and l[0] != '#']


def band(y0, y1):
    el = E1 - (torch.arange(y0, y1, device=dev).float() + .5) / H * (E1 - E0)
    az = ((torch.arange(W, device=dev).float() + .5) / W - .5) * 360
    return az[None].expand(len(el), W), el[:, None].expand(len(el), W)


def cap(y0, y1):
    y = 1 - (torch.arange(y0, y1, device=dev).float() + .5) / C * 2; x = (torch.arange(C, device=dev).float() + .5) / C * 2 - 1
    x, y = x[None].expand(len(y), C), y[:, None].expand(len(y), C)
    return torch.atan2(x, y) / D, 90 - (x * x + y * y).sqrt() * CR


def clouds(layer):
    out = []
    for r in rows:
        n = r[0]
        if layer == 'near' and n[0] not in 'NT': continue
        if layer == 'far' and n[0] not in 'FG': continue
        if not os.path.exists(f'{T}/{n}_p.png'): print('missing', n); continue
        J = json.load(open(f'{T}/{n}.json'))
        im = torch.from_numpy(np.asarray(Image.open(f'{T}/{n}_p.png')).copy()).to(dev).float().permute(2, 0, 1) / 255
        im[:3] *= im[3:]
        dz = math.radians(float(r[2]) - J['az']); up = float(r[9]) if len(r) > 9 else 0
        R = torch.tensor(J['R'], device=dev)
        c, s = math.cos(dz), math.sin(dz)
        R = torch.tensor([[c, s, 0], [-s, c, 0], [0, 0, 1.]], device=dev) @ R
        out.append((n, im, R, math.tan(J['fov'] / 2), J['w'] / J['h'], up, float(r[3]), float(r[4])))
    return sorted(out, key=lambda q: {'G': 0, 'F': 1, 'T': 0, 'N': 1}[q[0][0]])


def splat(cl, az, el):
    acc = torch.zeros(4, *az.shape, device=dev)
    ww = ss(az.abs(), 15, 110)[..., None]; AIR = {id(az): (table(el, SUNW) * (1 - ww) + table(el, AWAY) * ww).permute(2, 0, 1)}
    for n, im, R, tf, asp, up, el0, wd in cl:
        e = el - up
        d = torch.stack([torch.sin(az * D) * torch.cos(e * D), torch.cos(az * D) * torch.cos(e * D), torch.sin(e * D)], -1) @ R
        z = -d[..., 2]; ok = z > .05; z = z.clamp(min=.05)
        g = torch.stack([d[..., 0] / z / tf, -d[..., 1] / z / tf * asp], -1)
        ok &= (g.abs() < 1.02).all(-1)
        if not ok.any(): continue
        s = F.grid_sample(im[None], g[None], mode='bicubic', align_corners=False)[0].clamp(0, 1) * ok
        if n[0] != 'T':        # the foot tears into flat strips and sinks into the light over the horizon
            h = (e - el0) / (wd * .22)
            sr = fbm(torch.sin(az * D) * 120 / wd * 3 + 9, torch.cos(az * D) * 120 / wd * 3 + el * 26 / wd * 2.2, 40 + len(n) + ord(n[-1]), 4) - .5
            k = ss(h + sr * 1.15, .04, .30) * .55 + ss(h + sr * .7, .0, .9) * .45
            sr3 = fbm(torch.sin(az * D) * 700 / wd * 3, torch.cos(az * D) * 700 / wd * 3 + el * 150 / wd * 2.2, 77, 3) - .5
            if n[0] == 'N':        # near ones first take the colour of the air behind them, then thin out
                a1 = 1 - ss(h + sr * .6, .10, 1.05); air = AIR.get(id(az)); s = torch.cat([s[:3] * (1 - a1 * .62) + air * s[3:] * a1 * .62, s[3:]])
                k = ss(h + sr * 2.0, .12, .26) * ss((e - el0 - 3.1 * wd / 45) / (wd * .085) + sr * 1.8 + sr3 * .30 - .52, 0, .42)
            s = s * k
        acc = s + acc * (1 - s[3:])
    return acc


def save(name, x):
    Image.fromarray(x).save(f'{O}/{name}_tmp.png', compress_level=1); os.replace(f'{O}/{name}_tmp.png', f'{O}/{name}.png')


t0 = time.time()
for lay in what:
    cl = clouds(lay) if lay != 'base' else None
    for kind, (h, f) in dict(sky=(H, band), cap=(C, cap)).items():
        if lay == 'far' and kind == 'cap': continue
        parts = []; st = 256
        for y in range(0, h, st):
            az, el = f(y, min(h, y + st))
            if lay == 'base':
                parts.append((sky(az, el) * 255 + .5).byte().cpu())
            else:
                a = splat(cl, az, el); rgb = a[:3] / a[3:].clamp(min=1e-3)
                if lay == 'far':        # mist on the horizon: thin flat bands
                    wv = fbm(torch.sin(az * D) * 11 + 20, torch.cos(az * D) * 11 + el * 2.2, 5, 4)
                    k = (1 - ss(el + (wv - .5) * 2.6, -.4, 2.6)) * .80
                    w = ss(az.abs(), 15, 110)[None]
                    mist = hx('#ffd486').to(dev)[:, None, None] * (1 - w) + hx('#f0a08c').to(dev)[:, None, None] * w
                    al = a[3:]; na = k[None] + al * (1 - k[None])
                    rgb = (mist * k[None] + rgb * al * (1 - k[None])) / na.clamp(min=1e-3); a = torch.cat([a[:3], na])
                parts.append((torch.cat([rgb, a[3:]]).permute(1, 2, 0) * 255 + .5).clamp(0, 255).byte().cpu())
        x = torch.cat(parts).numpy()
        if x.shape[-1] == 4:       # colour goes on under the clear parts, so that edges stay clean
            t = torch.from_numpy(x).to(dev).float().permute(2, 0, 1)[None]
            m = (t[:, 3:] > 3).float(); c = t[:, :3] * m
            for k in (4, 16, 64):
                cc = F.avg_pool2d(c, k, ceil_mode=True); mm = F.avg_pool2d(m, k, ceil_mode=True)
                fl = F.interpolate(cc / mm.clamp(min=1e-4), size=t.shape[-2:], mode='nearest') * F.interpolate((mm > 0).float(), size=t.shape[-2:], mode='nearest')
                e = (m == 0); c = torch.where(e, fl, c); m = torch.where(e & (fl.sum(1, keepdim=True) > 0), torch.ones_like(m), m)
            t[:, :3] = c; x = t[0].permute(1, 2, 0).clamp(0, 255).byte().cpu().numpy(); del t, c, m
        save(f'{kind}_{lay}', x); print(kind, lay, x.shape, f'{time.time() - t0:.1f}s', flush=True)
