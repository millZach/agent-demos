"""Does the far wall stay quiet at full size? Compares far.py's picture (3 x 3 rays per point) with one of 6 x 6 rays, and two following frames laid over each other.
    ./W -m 3 -t 4 -p src/wall/quiet.py 21.5 22.3 23.0 23.4
All numbers in steps of an 8 bit picture as the film shows it (after the look of the film; in scene light a few bulbs would decide everything):
fine    difference point by point (edges that a finer picture draws softer)
beat    the same after a blur of 12 points: only moire and false patterns survive that. Below 1 step nobody can see it
frames  one frame further (1/60 s), laid back onto the first and blurred alike: what changes from frame to frame. "finer" = the same for 6 x 6 rays: whatever is above it is shimmer"""
import sys

import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, "/root/worlds/src")
from common import film                                              # noqa: E402
from common.card import card                                        # noqa: E402
from wall import far                                                # noqa: E402

S = (2560, 1440)


def low(a, s=12.0):
    p = a.mean(-1)[None, None]
    r = int(3 * s)
    k = torch.exp(-.5 * (torch.arange(-r, r + 1, device=a.device) / s) ** 2)
    k = k / k.sum()
    p = F.conv2d(F.pad(p, (r, r, 0, 0), mode="reflect"), k.view(1, 1, 1, -1))
    return F.conv2d(F.pad(p, (0, 0, r, r), mode="reflect"), k.view(1, 1, -1, 1))[0, 0]


def back(a, t, u):
    """frame of second u drawn onto the frame of second t: through the wall plane"""
    h, w = a.shape[:2]
    x = ((torch.arange(w, device=a.device) + .5) / w * 2 - 1) * film.HALF
    y = (1 - (torch.arange(h, device=a.device) + .5) / h * 2) * film.HALF * h / w
    px, py = torch.meshgrid(x, y, indexing="xy")
    d, s, c = far.camera(t)
    k = -c * d / (-c + py * s)
    X, Z = px * k, -s * d + (s + py * c) * k
    d, s, c = far.camera(u)
    # point (X, Z, 0) seen by the second camera at (0, -s d, c d)
    vx, vz, vn = X, Z + s * d, -c * d * torch.ones_like(X)
    f, up = vz * s - vn * c, vz * c + vn * s
    g = torch.stack([vx / f / film.HALF, -up / f / (film.HALF * h / w)], -1)[None]
    return F.grid_sample(a.permute(2, 0, 1)[None], g, mode="bicubic", padding_mode="border", align_corners=False)[0].permute(1, 2, 0)


with card(small=True):
    C = far.Cards(torch.device("cuda"))
    rms = lambda x: float((x ** 2).mean() ** .5)
    for t in (float(v) for v in sys.argv[1:]):
        r = {}
        for ss in (3, 6):
            a, b = (far.tone(far.picture(C, u, S, ss)).clamp(0, 1) * 255 for u in (t, t + 1 / film.FPS))
            e = (slice(40, -40), slice(70, -70))
            r[ss] = a, low(a), rms((low(back(b, t, t + 1 / film.FPS)) - low(a))[e])
        worst = lambda x: float(x.abs().flatten()[::7].quantile(.999))
        print(f"QUIET {t}: rooms {film.view('room', t):.0f} across, {2560 / film.view('room', t):.1f} points each | mean {float(r[6][0].mean()):.0f} | fine {rms(r[3][0] - r[6][0]):.2f} | beat {rms(r[3][1] - r[6][1]):.3f}, worst {worst(r[3][1] - r[6][1]):.2f} | frames {r[3][2]:.2f}, finer {r[6][2]:.2f}", flush=True)
