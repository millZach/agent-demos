"""Every REPEATED room of the wall in its own light, so that nobody counts the same blue ice room ten times (lead, 12-30 16:59 and 17:05).
Per place (I, J), fixed for the whole film (rooms._hash): hue turned, more or less colour, brighter or darker, warmer or cooler; near the reef half as strong (NEAR). The FIRST room of each kind (scene.HOME),
the reef and the copper between the rooms stay as they are.
    mix.py   tint(a, n)      the real rooms: a = finished linear picture [h, w, 3 or 4] of film picture n
    far.py   torch_(col, p, m)      the cards: on the room's own colour, before the colours of the rule are mixed in. So it leaves with the own colours and never touches the rule, the chip or the joint at 23.3 s
far.py leaves raw/<folder>_far/lights when it drew with them, and mix.py only gives them to the real rooms when that file is there: both have them or none. WALL_TINT=0 before far.py: without"""
import os

import numpy as np

from common import film, rooms
from wall import scene

ON = os.getenv("WALL_TINT", "1") != "0"                              # getenv and not environ: run.py must not write it into the recipes of the real rooms
ASPECT = rooms.PITCH[1] / rooms.PITCH[0]
OPEN = (.4865, .476)                                                 # half of a room's opening in parts of its place, measured in the pictures of Blender
B = 8                                                                # moments in the open shutter
#            hue turned by (degrees)   colour times    warm (+) or cool (-)
RANGE = {"heron": (-35, 35, .7, 1.1, .30), "beetles": (-26, 16, .7, 1.1, .16), "angler": (-35, 35, .7, 1.1, .16), "hare": (-20, 14, .7, 1.1, .16), "giant": (-35, 35, .7, 1.1, .30),
         "sloth": (-32, 12, .55, 1.05, .14), "plant": (-35, 35, .7, 1.1, .22), "tortoise": (-22, 18, .7, 1.1, .16), "walrus": (-35, 24, .25, 1.05, .16), "pangolin": (-17, 26, .65, 1.05, .12),
         "mole": (-19, 16, .7, 1.1, .16), "mushrooms": (-35, 35, .7, 1.1, .30), "snail": (-35, 35, .7, 1.1, .30), "hermit": (-22, 14, .7, 1.1, .26), "stick": (-26, 16, .6, 1.1, .16)}
STOP, UP = 1 / 3, .70                                                # darker by at most a third of a stop, brighter by at most .23 of one: a brighter room makes a larger step when it goes out
CALM = {(-28, 1): .5}                                                # places at half strength: this one lost nearly all its blue and made the largest step when the rule brought it back (22.37 s, 7.2 -> 10.2 of 255)
NEAR = 3                                                             # the 7 x 7 places that are large enough to be looked at (all that one sees at 20.9 s): everything half as strong, colour .85 to 1.05: another time of day, not another paint
M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]], np.float32)      # OKLab: turning the hue there keeps the lightness, at any brightness
M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]], np.float32)
N1, N2 = np.linalg.inv(M1).astype(np.float32), np.linalg.inv(M2).astype(np.float32)
Y = np.array([.2126, .7152, .0722], np.float32)
WARM = np.array([1.0, .1, -1.35], np.float32)
_T = {}


def lights():
    """[places up, places across, 5]: turn (radians), log of colour, log of brightness, warmth, 1 = has its own light"""
    if "T" not in _T:
        kinds, K, _, _ = scene.plan_far()
        cy, cx = K.shape[0] // 2, K.shape[1] // 2
        I, J = np.meshgrid(np.arange(-cx, cx + 1), np.arange(-cy, cy + 1))
        R = np.array([RANGE[str(k)] for k in kinds])[np.maximum(K, 0)]
        h = [rooms._hash(I, J, 40 + k) for k in range(4)]
        s = np.stack([np.radians(R[..., 0] + (R[..., 1] - R[..., 0]) * h[0]), np.log(R[..., 2] + (R[..., 3] - R[..., 2]) * h[1]), (h[2] * 2 - 1) * STOP * np.log(2), (h[3] * 2 - 1) * R[..., 4], np.ones(K.shape)], -1)
        first = (K < 0)
        for i, j in scene.HOME:
            first[j + cy, i + cx] = True
        blue = (K == [str(k) for k in kinds].index("sloth")) & (s[..., 0] > 0)
        s[..., 1] = np.where(blue, np.minimum(s[..., 1], np.log(.8)), s[..., 1])      # leaves that turn towards blue become emerald: with less colour
        s[..., 2] = np.where(s[..., 2] > 0, s[..., 2] * UP, s[..., 2])
        s[..., 2] = np.where(K == [str(k) for k in kinds].index("stick"), -np.abs(s[..., 2]), s[..., 2])      # its twigs flicker: more light would make that stronger, so it only gets darker
        near = np.maximum(np.abs(I), np.abs(J)) <= NEAR
        s[near] *= .5
        s[near, 1] = np.log(np.clip(.85 + .2 * h[1][near], None, np.where(blue[near], .85, 1.05)))
        for (i, j), f in CALM.items():
            s[j + cy, i + cx, :4] *= f
        s[near, 4] = 1
        s[first] = 0
        _T["T"], _T["first"] = s.astype(np.float32), first
    return _T["T"], _T["first"]


def table(shape):
    """for far.py: [places up, places across, 6]: light for red, green, blue, colour turned (cos, sin) times its strength, 1 = has its own light. shape = that of the cards' plan, which starts again from the other side further out"""
    p, _ = lights()
    t = np.concatenate([np.exp(p[..., 2:3] + p[..., 3:4] * WARM), np.exp(p[..., 1:2]) * np.cos(p[..., :1]), np.exp(p[..., 1:2]) * np.sin(p[..., :1]), p[..., 4:]], -1)
    a, b = ((n - m) // 2 for n, m in zip(shape, t.shape))
    return np.pad(t, ((a, a), (b, b), (0, 0)), "wrap").astype(np.float32)


def inside(x, z, per):
    """how far inside the opening a point is, 0..1, one point soft. x, z = place in the room from its middle, in parts of the room; per = points for one room. Numpy or torch"""
    return ((OPEN[0] - abs(x)) * per + .5).clip(0, 1) * ((OPEN[1] - abs(z)) * per * ASPECT + .5).clip(0, 1)


def where(t, W, H):
    """for every point of the picture: number of its place in lights(), and how far inside the opening it is"""
    T, _ = lights()
    cy, cx = T.shape[0] // 2, T.shape[1] // 2
    d, a = film.view("room", t) / 2 / film.HALF, np.radians(film.tilt(t))
    sn, cs = np.sin(a), np.cos(a)
    py = ((1 - (np.arange(H) + .5) / H * 2) * film.HALF * H / W)[:, None]
    s = cs * d / (cs - py * sn)
    x = (((np.arange(W) + .5) / W * 2 - 1) * film.HALF)[None] * s
    z = np.broadcast_to((-sn * d + (sn + py * cs) * s) / ASPECT, x.shape)
    i, j = np.floor(x + .5), np.floor(z + .5)
    return (np.clip(j + cy, 0, 2 * cy) * (2 * cx + 1) + np.clip(i + cx, 0, 2 * cx)).astype(np.int32), inside(x - i, z - j, W / film.view("room", t)).astype(np.float32)


def tint(a, n):
    t = n / film.FPS
    H, W = a.shape[:2]
    P = lights()[0].reshape(-1, 5)
    p = 0
    for b in range(B):
        q, m = where(t + ((b + .5) / B - .5) * .5 / film.FPS, W, H)
        p = p + P[q] * m[..., None]
    p = p / B
    on = p[..., 4] > 1e-4
    if not on.any():
        return a
    c, p = np.maximum(a[..., :3][on], 0), p[on]
    c = c * np.exp(p[:, 2:3] + p[:, 3:4] * WARM)                       # brightness, warmer or cooler
    l = np.cbrt(c @ M1.T) @ M2.T
    co, si, k = np.cos(p[:, 0]), np.sin(p[:, 0]), np.exp(p[:, 1])
    l[:, 1], l[:, 2] = (l[:, 1] * co - l[:, 2] * si) * k, (l[:, 1] * si + l[:, 2] * co) * k
    c = (l @ N2.T) ** 3 @ N1.T
    y, lo = np.maximum(c @ Y, 0)[:, None], c.min(1, keepdims=True)     # a colour that no screen can show goes towards gray and not to the edge: no neon
    c = np.maximum(y + (c - y) * np.where(lo < 0, y / np.maximum(y - lo, 1e-9), 1), 0)
    out = a.copy()
    out[..., :3][on] = c
    return out


def torch_(col, p, m):
    """the same for torch: col [..., 3], p = table() at the place [..., 6], m = inside()"""
    import torch
    if col.device not in _T:
        _T[col.device] = [torch.tensor(np.ascontiguousarray(a), device=col.device) for a in (M1.T, M2.T, N2.T, N1.T, Y)]
    A, B_, C, D, y_ = _T[col.device]
    l = ((col.clamp(min=0) * (1 + (p[..., :3] - 1) * m[..., None])) @ A).pow_(1 / 3) @ B_
    a, b = 1 + (p[..., 3] - 1) * m, p[..., 4] * m
    l = torch.stack([l[..., 0], l[..., 1] * a - l[..., 2] * b, l[..., 1] * b + l[..., 2] * a], -1) @ C
    c = (l * l * l) @ D
    y, lo = (c @ y_).clamp_(min=0)[..., None], c.amin(-1, keepdim=True)
    c = (y + (c - y) * torch.where(lo < 0, y / (y - lo).clamp_(min=1e-9), 1.0)).clamp_(min=0)
    return torch.where((p[..., 5] * m > 0)[..., None], c, col)         # first rooms, reef and copper: to the number as they were
