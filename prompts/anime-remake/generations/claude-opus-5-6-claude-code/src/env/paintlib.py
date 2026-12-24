"""tones, brush hair and colour ramps shared by the sky painters (torch)"""
import torch, math
import torch.nn.functional as F
torch.set_num_threads(16)


def hx(h):
    h = h.lstrip('#'); return torch.tensor([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=torch.float32)


def ss(x, a, b):
    t = ((x - a) / (b - a)).clamp(0, 1); return t * t * (3 - 2 * t)


def ramp(v, cols, soft=.16, flat=.72):
    """v 0..1 -> colour; plateaus with clean edges plus a soft gradient"""
    n = len(cols); C = torch.stack([hx(c) for c in cols]).to(v.device)
    x = v.clamp(0, 1) * (n - 1)
    i = x.floor(); f = x - i
    sharp = ss(f, .5 - soft, .5 + soft)
    x = i + f * (1 - flat) + sharp * flat
    i = x.floor().clamp(0, n - 2).long(); f = (x - i)[..., None]
    return C[i] * (1 - f) + C[i + 1] * f


def blur(x, s):
    """gaussian on (H,W)"""
    if s <= 0: return x
    if s > 6:
        k = int(s // 3)
        y = F.avg_pool2d(x[None, None], k, stride=k, ceil_mode=True, count_include_pad=False)[0, 0]
        y = blur(y, s / k)
        return F.interpolate(y[None, None], size=x.shape, mode='bilinear', align_corners=False)[0, 0]
    r = int(s * 3) + 1
    k = torch.exp(-torch.arange(-r, r + 1, device=x.device).float() ** 2 / (2 * s * s)); k = k / k.sum()
    y = F.conv2d(F.pad(x[None, None], (r, r, 0, 0), mode='replicate'), k[None, None, None])
    return F.conv2d(F.pad(y, (0, 0, r, r), mode='replicate'), k[None, None, :, None])[0, 0]


def noise2(h, w, cell, seed, ax=1.0, dev='cpu'):
    """smooth value noise 0..1, ax stretches it sideways"""
    g = torch.Generator(device='cpu'); g.manual_seed(seed)
    a = torch.rand(int(h / cell) + 3, int(w / (cell * ax)) + 3, generator=g).to(dev)
    y = torch.arange(h, device=dev).float() / cell; x = torch.arange(w, device=dev).float() / (cell * ax)
    iy, ix = y.floor().long(), x.floor().long(); fy, fx = y - iy, x - ix
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = a[iy] * (1 - fy)[:, None] + a[iy + 1] * fy[:, None]
    return a[:, ix] * (1 - fx)[None] + a[:, ix + 1] * fx[None]


def hair(v, L=26, seed=1, s=3.0, grain=1.6):
    """brush hair: fine noise smeared along the shapes of v, about -1..1"""
    H, W = v.shape
    b = blur(v, s)
    gy, gx = torch.gradient(b)
    # tensor smoothing so that strokes keep a direction
    Jxx, Jyy, Jxy = blur(gx * gx, s * 2.5), blur(gy * gy, s * 2.5), blur(gx * gy, s * 2.5)
    th = .5 * torch.atan2(2 * Jxy, Jxx - Jyy) + math.pi / 2
    dx, dy = torch.cos(th), torch.sin(th)
    g = torch.Generator(device='cpu'); g.manual_seed(seed)
    n = blur(torch.rand(H, W, generator=g).to(v.device), grain)
    yy, xx = torch.meshgrid(torch.arange(H, device=v.device).float(), torch.arange(W, device=v.device).float(), indexing='ij')
    acc = n.clone(); D = torch.stack([dx, dy, n])[None]
    for sg in (1, -1):
        px, py = xx.clone(), yy.clone(); lx, ly = dx * sg, dy * sg
        for i in range(L // 2):
            px = px + lx * 1.6; py = py + ly * 1.6
            q = F.grid_sample(D, torch.stack([px / (W - 1) * 2 - 1, py / (H - 1) * 2 - 1], -1)[None], align_corners=True, padding_mode='border')[0]
            sn = torch.sign(q[0] * lx + q[1] * ly); sn[sn == 0] = 1
            lx, ly = q[0] * sn, q[1] * sn
            acc = acc + q[2]
    acc = acc - acc.mean()
    return (acc / (acc.std() * 2 + 1e-6)).clamp(-1.5, 1.5)
