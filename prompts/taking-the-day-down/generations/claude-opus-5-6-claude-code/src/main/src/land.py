"""The land on the card: one height function over all terrain levels, for the silk, the previews and the haze."""
import os
import numpy as np, warp as wp
from layout import *

_dev = os.environ.get('DEV', 'cuda:0')          # DEV=cpu: everything on the processor, also where the card is hidden


@wp.struct
class Lev:
    h: wp.array2d(dtype=float)
    x0: float
    y0: float
    d: float
    on: int


@wp.struct
class Land:
    a: Lev
    b: Lev
    c: Lev
    f: Lev
    l: Lev
    p: Lev
    v: Lev


def level(n, dev=_dev, arr=None, dilate=0, pre=''):
    L = Lev(); L.on = 0; L.h = wp.zeros((2, 2), dtype=float, device=dev); p = f'{DATA}/{pre}{n}.npy'; p = p if os.path.exists(p) else f'{DATA}/{n}.npy'
    if arr is None and not os.path.exists(p): return L
    z = np.load(p).astype(np.float32) if arr is None else arr; x0, y0, d, nx, ny = grid(n)
    if dilate:
        import cv2; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * dilate + 1,) * 2); z = np.maximum(z, cv2.GaussianBlur(cv2.dilate(z, k), (0, 0), dilate * .6))
    L.h = wp.array(z, dtype=float, device=dev); L.x0 = x0; L.y0 = y0; L.d = d; L.on = 1; return L


def land(dev=_dev, dilate=None, pre='', skip=()):
    """pre='canopy_': with the treetops, for whatever lies on the forest."""
    L = Land(); q = dilate or {}
    def one(n):
        if n not in skip: return level(n, dev, dilate=q.get(n, 0), pre=pre)
        e = Lev(); e.on = 0; e.h = wp.zeros((2, 2), dtype=float, device=dev); return e
    L.a, L.b, L.c, L.f, L.l, L.p, L.v = (one(n) for n in ('hero', 'near', 'mid', 'far', 'lake', 'peak', 'village')); return L


@wp.func
def bil(L: Lev, x: float, y: float):
    a = (x - L.x0) / L.d - .5; b = (y - L.y0) / L.d - .5; i = wp.clamp(int(wp.floor(a)), 0, L.h.shape[1] - 2); j = wp.clamp(int(wp.floor(b)), 0, L.h.shape[0] - 2)
    u = wp.clamp(a - float(i), 0., 1.); v = wp.clamp(b - float(j), 0., 1.)
    return (L.h[j, i] * (1. - u) + L.h[j, i + 1] * u) * (1. - v) + (L.h[j + 1, i] * (1. - u) + L.h[j + 1, i + 1] * u) * v


@wp.func
def inside(L: Lev, x: float, y: float):
    if L.on == 0: return 0.
    sx = float(L.h.shape[1]) * L.d; sy = float(L.h.shape[0]) * L.d
    e = wp.min(wp.min(x - L.x0, L.x0 + sx - x), wp.min(y - L.y0, L.y0 + sy - y)); return wp.smoothstep(0., .05 * sx, e)


@wp.func
def height(L: Land, x: float, y: float):
    wa = inside(L.a, x, y)
    if wa >= 1.: return bil(L.a, x, y)
    wb = inside(L.b, x, y); wc = inside(L.c, x, y); z = float(0.)
    if wb < 1.:
        if wc < 1.: z = bil(L.f, x, y)
        if wc > 0.: z = z * (1. - wc) + bil(L.c, x, y) * wc
    if wb > 0.: z = z * (1. - wb) + bil(L.b, x, y) * wb
    if L.l.on == 1 and wa < 1.: wl = inside(L.l, x, y); z = z * (1. - wl) + bil(L.l, x, y) * wl
    if wa > 0.: z = z * (1. - wa) + bil(L.a, x, y) * wa
    if L.p.on == 1: wp_ = inside(L.p, x, y); z = z * (1. - wp_) + bil(L.p, x, y) * wp_
    if L.v.on == 1: wv = inside(L.v, x, y); z = z * (1. - wv) + bil(L.v, x, y) * wv
    return z


@wp.kernel
def _heights(L: Land, x: wp.array(dtype=float), y: wp.array(dtype=float), o: wp.array(dtype=float)):
    i = wp.tid(); o[i] = height(L, x[i], y[i])


def heights(L, x, y, dev=_dev):
    o = wp.zeros(x.size, dtype=float, device=dev); wp.launch(_heights, x.size, [L, wp.array(np.ravel(x).astype(np.float32), dtype=float, device=dev), wp.array(np.ravel(y).astype(np.float32), dtype=float, device=dev), o], device=dev); return o.numpy().reshape(np.shape(x))
