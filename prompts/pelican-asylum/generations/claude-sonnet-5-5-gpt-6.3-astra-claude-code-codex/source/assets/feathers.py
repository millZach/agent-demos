"""Feathers as real geometry: a raised shaft with separate tapering barbs, a handful of variants
per kind, placed and bent per feather with numpy."""

import math

import numpy as np

from .geo import norm, smoothstep


def _halfwidth(kind, x, side):
    """'contour' and 'pointed' are loose, with gaps between the barbs; 'vane' and 'blade' are the same two
    outlines with the barbs closed up, for plumage that lies flat and smooth."""
    x = np.clip(x, 0, 1)
    kind = {'vane': 'contour', 'blade': 'pointed'}.get(kind, kind)
    if kind == 'contour':
        return np.sin(np.pi * np.clip(x * 0.84 + 0.12, 0, 1)) ** 0.5
    if kind == 'pointed':
        return np.sin(np.pi * np.clip(x * 0.80 + 0.14, 0, 1)) ** 0.7 * (1 - 0.55 * smoothstep(0.65, 1.0, x))
    # flight feather: narrow leading vane, broad trailing vane, rounded point
    w = np.minimum(1.0, 0.35 + x * 3.0) * (1 - 0.80 * smoothstep(0.70, 1.0, x) ** 1.5)
    return w * (0.5 if side > 0 else 1.0)


def prototype(kind, nbarbs, seed, nseg=3, split=0.10):
    """Unit feather: x 0..1 along the shaft, y in half-widths, z in half-widths."""
    rng = np.random.default_rng(seed)
    verts, quads, tpar, shaft = [], [], [], []
    closed = kind in ('vane', 'blade')
    split = 0.02 if closed else split
    sweep0 = {'contour': 0.20, 'pointed': 0.24, 'flight': 0.20, 'vane': 0.17, 'blade': 0.20}[kind]
    first, last = 0.03, 0.90
    spacing = (last - first) / nbarbs
    base = 0
    for side in (1, -1):
        xs = first + (np.arange(nbarbs) + 0.5 * (side < 0)) * spacing
        gap = 0.0
        for i, x0 in enumerate(xs):
            if rng.random() < split:
                gap = rng.uniform(-0.02, 0.03)
            gap *= 0.7
            sweep = min(sweep0 * (1.0 - 0.35 * x0) * rng.uniform(0.85, 1.18), 1.01 - x0)
            w = float(_halfwidth(kind, x0 + sweep * 0.8, side)) * rng.uniform(0.88, 1.08)
            droop = rng.uniform(0.02, 0.07) if closed else rng.uniform(0.10, 0.34)
            n = nseg + 1
            for s in range(n):
                t = s / nseg
                x = x0 + sweep * t ** 1.3 + gap * t
                y = side * w * t ** 0.9
                z = -droop * t * t + rng.normal(0, 0.025) * t
                bw = spacing * (1.65 - 0.75 * t ** 2.0 if closed else 1.22 - 0.98 * t ** 2.0)
                verts.append((x - bw / 2, y, z))
                verts.append((x + bw / 2, y, z - 0.015 * (1 - t)))
                tpar += [t, t]
                shaft += [0, 0]
            for s in range(nseg):
                a = base + 2 * s
                q = (a, a + 1, a + 3, a + 2)
                quads.append(q if side > 0 else q[::-1])
            base += 2 * n
    # tip tuft
    for k in range(4):
        y = (k - 1.5) / 1.5 * float(_halfwidth(kind, 0.93, 1)) * 0.55
        x0, x1 = 0.87, 0.97 + rng.uniform(-0.02, 0.04) - abs(y) * 0.06
        for t, bw in ((0.0, 0.10), (0.55, 0.12), (1.0, 0.02)):
            x = x0 + (x1 - x0) * t
            yy = y * (0.3 + 0.7 * t)
            verts.append((x, yy + bw, -0.08 * t * t))
            verts.append((x, yy - bw, -0.08 * t * t))
            tpar += [t, t]
            shaft += [0, 0]
        for s in range(2):
            a = base + 2 * s
            quads.append((a, a + 1, a + 3, a + 2))
        base += 6
    # shaft
    n = 7
    thick = 0.085 if kind == 'flight' else 0.06
    for s in range(n):
        x = -0.07 + 1.01 * s / (n - 1)
        wd = thick * (1 - max(x, 0)) + 0.008
        z = 0.035 * (1 - max(x, 0)) + 0.012
        verts += [(x, wd, 0.0), (x, 0.0, z * 1.7), (x, -wd, 0.0)]
        tpar += [max(x, 0)] * 3
        shaft += [1, 1, 1]
    for s in range(n - 1):
        a = base + 3 * s
        quads += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
    return (np.array(verts, float), np.array(quads, np.int64), np.array(tpar, float),
            np.array(shaft, bool))


_protos = {}


def variants(kind, nbarbs, count=5, nseg=3):
    key = (kind, nbarbs, count, nseg)
    if key not in _protos:
        _protos[key] = [prototype(kind, nbarbs, 1000 + 31 * i + nbarbs, nseg) for i in range(count)]
    return _protos[key]


class FeatherSet:
    """Per-feather frames and sizes; realise() turns them into mesh data."""

    FIELDS = ('root', 'x', 'z', 'length', 'width', 'curl', 'bend', 'color', 'tip')

    def __init__(self):
        for f in self.FIELDS:
            setattr(self, f, [])

    def add(self, root, x, z, length, width, color, curl=0.0, bend=0.0, tip=0.88):
        root = np.atleast_2d(root)
        n = len(root)
        if n == 0:
            return
        x = norm(np.broadcast_to(x, (n, 3)).astype(float))
        z = np.broadcast_to(z, (n, 3)).astype(float)
        z = norm(z - x * np.sum(z * x, axis=1, keepdims=True))
        self.root.append(root)
        self.x.append(x)
        self.z.append(z)
        self.length.append(np.broadcast_to(length, (n,)).astype(float))
        self.width.append(np.broadcast_to(width, (n,)).astype(float))
        self.curl.append(np.broadcast_to(curl, (n,)).astype(float))
        self.bend.append(np.broadcast_to(bend, (n,)).astype(float))
        self.color.append(np.broadcast_to(color, (n, 3)).astype(float))
        self.tip.append(np.broadcast_to(tip, (n,)).astype(float))

    def stacked(self):
        return {f: np.concatenate(getattr(self, f)) for f in self.FIELDS}


def realise(fs, kind, nbarbs, rng, builder, count=5, nseg=3):
    """Append every feather in `fs` to `builder`. Returns, per vertex, the feather index."""
    if not fs.root:
        return np.zeros(0, np.int64)
    d = fs.stacked()
    n = len(d['root'])
    protos = variants(kind, nbarbs, count, nseg)
    which = rng.integers(0, len(protos), n)
    owner = []
    y_axis = np.cross(d['z'], d['x'])
    for i, (pv, pq, pt, ps) in enumerate(protos):
        idx = np.where(which == i)[0]
        if len(idx) == 0:
            continue
        k, m = len(idx), len(pv)
        px, py, pz = pv[:, 0], pv[:, 1], pv[:, 2]
        L = d['length'][idx][:, None]
        W = d['width'][idx][:, None] / 2
        px2 = np.clip(px, 0, 1) ** 2
        along = px[None, :] * L
        side = py[None, :] * W + d['bend'][idx][:, None] * px2[None, :] * L
        up = pz[None, :] * W + d['curl'][idx][:, None] * px2[None, :] * L
        v = (d['root'][idx][:, None, :] + d['x'][idx][:, None, :] * along[..., None]
             + y_axis[idx][:, None, :] * side[..., None] + d['z'][idx][:, None, :] * up[..., None])
        shade = 1.0 - (1.0 - d['tip'][idx][:, None]) * smoothstep(0.55, 1.0, np.maximum(px, pt))[None, :]
        col = d['color'][idx][:, None, :] * shade[..., None]
        col = np.where(ps[None, :, None], col * np.array([1.02, 0.96, 0.82]), col)
        q = (pq[None, :, :] + (np.arange(k) * m)[:, None, None]).reshape(-1, 4)
        builder.add(v.reshape(-1, 3), quads=q, color=col.reshape(-1, 3))
        owner.append(np.repeat(idx, m))
    return np.concatenate(owner)
