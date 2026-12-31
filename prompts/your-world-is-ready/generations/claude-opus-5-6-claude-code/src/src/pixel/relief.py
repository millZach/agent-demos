"""Heights of the land from running water: chains, valleys that join like trees, basins without outlet.   ./W -p -m 3 -t 4 src/pixel/relief.py  -> cache/pixel/relief.npz

Starts from the envelope of the mountains (maps.py `high`, km), lifts it for some millions of years and lets rivers cut (dz/dt = lift - k * area^m * slope).
Every point sends its water to the lowest of its eight neighbours. Sums along the rivers and the cutting itself are worked out by jumping along them in doubling steps, so no loop over points.
Windows in longitude and latitude, 1/30 degree (3.7 km): the picture of the sign has 5 km per point. Some seconds on the card (second place), PIXEL_DEV=cpu: about 4 minutes."""
import os
import sys
import time

import numpy as np
import torch

sys.path.insert(0, "/root/worlds/src")
from common.card import card
from pixel.noise import fbm

DIR = "/root/worlds/cache/pixel/"
D = os.environ.get("PIXEL_DEV", "cuda")
torch.set_num_threads(4)
PER = 30
WINDOWS = {"north": (-136, -52, 6, 74), "south": (-84, -33, -27, 14), "africa": (-20, 40, -2, 58)}


def grid(m, lon, lat):
    x, y = (lon + 180) / 360 * 2 - 1, (90 - lat) / 150 * 2 - 1
    return torch.nn.functional.grid_sample(m[None, None], torch.stack([x, y], -1)[None], mode="bicubic", padding_mode="border", align_corners=False)[0, 0]


def down(z, sea, kx, ky):
    """where the water of every point goes (number of the lowest neighbour, itself = none), and how steep"""
    H, W = z.shape
    n = torch.arange(H * W, device=z.device).view(H, W)
    best, to = torch.zeros_like(z), n.clone()
    P = torch.nn.functional.pad(z[None, None], (1, 1, 1, 1), mode="replicate")[0, 0]
    N = torch.nn.functional.pad(n[None, None].float().double(), (1, 1, 1, 1), mode="replicate")[0, 0].long()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                L = torch.sqrt((dx * kx) ** 2 + (dy * ky) ** 2)
                s = (z - P[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx]) / L
                m = s > best
                best = torch.where(m, s, best)
                to = torch.where(m, N[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx], to)
    to = torch.where(sea, n, to)
    return to.view(-1), best


def area(to, a, rounds=13):
    """how much land drains through every point (km^2)"""
    own = torch.arange(len(to), device=to.device)
    end = to == own
    s, p = a.clone(), to.clone()
    for _ in range(rounds):
        go = p != own if _ == 0 else live
        add = torch.zeros_like(s)
        add.index_add_(0, p[go], s[go])
        s = s + add
        live = go & ~end[p]                                                  # who has reached an end has handed over everything
        p = torch.where(live, p[p], p)
        if not live.any():
            break
    return s


def cut(z, to, F, rounds=13):
    """z' = (z + F z'(below)) / (1 + F), all the way up from the sea at once"""
    own = torch.arange(len(to), device=to.device)
    end = to == own
    b = torch.where(end, torch.zeros_like(z), F / (1 + F))
    a = torch.where(end, z, z / (1 + F))
    p = to.clone()
    for _ in range(rounds):
        a, b, p = a + b * a[p], b * b[p], p[p]
        if float(b.abs().max()) < 1e-5:
            break
    return a


def window(name, m, steps=70):
    lo0, lo1, la0, la1 = WINDOWS[name]
    W, H = (lo1 - lo0) * PER, (la1 - la0) * PER
    t0 = time.time()
    lat = la1 - (torch.arange(H, device=D) + .5) / PER
    lon = lo0 + (torch.arange(W, device=D) + .5) / PER
    LA, LO = torch.meshgrid(lat, lon, indexing="ij")
    c = torch.deg2rad(LA)
    p = torch.stack([torch.cos(c) * torch.cos(torch.deg2rad(LO)), torch.cos(c) * torch.sin(torch.deg2rad(LO)), torch.sin(c)], -1)
    warp = .012 * torch.stack([fbm(p, 22, 5, .6, 300 + i) for i in range(2)], -1)
    env = grid(m["high"], LO + 40 * warp[..., 0], LA + 40 * warp[..., 1]).clamp_min(0)      # outlines of the chains are never straight
    dist = grid(m["dist"], LO, LA)
    sea = grid(m["water"], LO, LA) > .5
    known = torch.nn.functional.avg_pool2d(grid(m["river"], LO, LA)[None, None], 5, 1, 2)[0, 0].clamp(0, 1)     # the great rivers lie where they lie
    ky = torch.tensor(6371 * np.pi / 180 / PER, device=D)
    kx = (ky * torch.cos(c)).clamp_min(.5)
    n1, n2 = fbm(p, 40, 8, .55, 310), fbm(p, 14, 6, .8, 311)
    ridge = fbm(p, 60, 6, .5, 312, "ridge")
    plain = .10 + .22 * (dist.clamp_min(0) / 900).clamp(0, 1.4)                  # the land rises slowly from the coast
    goal = plain * (1 + .35 * n2) + env * (1 + .30 * n2 + .22 * ridge)
    goal = goal * (1 - .55 * known)
    lift = (goal.clamp_min(.02) * .030)                                         # km per step
    z = (goal * .55 + .05 * n1).clamp_min(.01)
    z = torch.where(sea, torch.zeros_like(z), z)
    rim = torch.ones_like(sea)
    rim[1:-1, 1:-1] = False                                                    # at the edge of the window the water leaves, at the height the land has there
    base, sea0 = z.clone(), sea
    sea = sea | rim
    base = torch.where(sea0, torch.zeros_like(z), goal * .5)
    cell = (kx * ky).reshape(-1)
    hard = torch.exp(.55 * fbm(p, 30, 5, .5, 313)).view(-1)                      # soft and hard rock
    for i in range(steps):
        to, s = down(z, sea, kx, ky)
        pit = (to.view(H, W) == torch.arange(H * W, device=D).view(H, W)) & ~sea
        if i < steps - 1 and pit.any():                                         # small hollows fill up; what is still one at the end is a basin with a salt lake
            low = -torch.nn.functional.max_pool2d(-torch.where(pit, torch.full_like(z, 99.), z)[None, None], 3, 1, 1)[0, 0]
            z = torch.where(pit & (low < 90), torch.maximum(z, low + .002), z)
            to, s = down(z, sea, kx, ky)
        A = area(to, cell)
        L = torch.sqrt(cell)
        F = .0105 * hard * A.clamp_max(6e5) ** .45 / L
        z = cut(torch.where(sea, base, z + lift).view(-1), to, F).view(H, W)
        q = torch.nn.functional.avg_pool2d(z[None, None], 3, 1, 1, count_include_pad=False)[0, 0]
        z = torch.where(sea, base, z + .06 * (q - z))
        if i % 20 == 0 or i == steps - 1:
            print(f"{name} {W}x{H} step {i}: {time.time() - t0:.0f} s, highest {float(z.max()):.2f} km, mean of the land {float(z[~sea].mean()):.2f}, hollows {int(pit.sum())}, longest river drains {float(A.max()):.0f} km2", flush=True)
    to, s = down(z, sea, kx, ky)
    A = area(to, cell)
    end = to.clone()
    for _ in range(13):
        end = end[end]
    inner = ~sea.view(-1)[end]                                                  # its water never reaches the sea
    big = ((A[end] - 900) / 5000).clamp(0, 1)
    over = z.view(-1) - z.view(-1)[end]
    salt = (inner * big * (1 - over / (.012 + .010 * big)).clamp(0, 1)).view(H, W)
    print(f"{name}: basins with a salt lake {int((inner & (to == torch.arange(H * W, device=D)) & (big > .2)).sum())}, {time.time() - t0:.0f} s", flush=True)
    return (z * .46).cpu().numpy().astype(np.float16), A.view(H, W).cpu().numpy().astype(np.float32), sea0.cpu().numpy(), salt.sqrt().cpu().numpy().astype(np.float16)


if __name__ == "__main__":
    M = np.load(DIR + "world.npz")
    raw = {"high": M["high"], "dist": M["dist"], "water": M["water"][::3, ::3] / np.float32(255), "river": M["river"] / np.float32(255)}
    names = [w for w in sys.argv[1:] if w in WINDOWS] or list(WINDOWS)
    steps = int(next((w[6:] for w in sys.argv[1:] if w.startswith("steps=")), 70))
    from PIL import Image
    got = {}
    with (card(small=True) if D == "cuda" else open(os.devnull)):
        m = {k: torch.as_tensor(np.asarray(v, np.float32), device=D) for k, v in raw.items()}
        for n in names:
            got[n] = window(n, m, steps)
    for n, (z, a, sea, salt) in got.items():
        np.savez(DIR + f"relief_{n}.npz", z=z, area=a, salt=salt, box=np.array(WINDOWS[n]))
        g = np.gradient(z.astype(np.float32))
        im = np.clip(.5 + 3.4 * (g[1] * .9 + g[0] * .5), 0, 1) * .8 + .2 * np.clip(np.log10(np.maximum(a, 1)) / 6, 0, 1)
        im = np.maximum(im, salt)
        im[sea] = 0
        Image.fromarray((im * 255).astype(np.uint8)).save(f"/root/worlds/out/pixel/relief_{n}.jpg", quality=92)
