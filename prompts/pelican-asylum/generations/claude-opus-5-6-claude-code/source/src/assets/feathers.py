"""Feathers: a cambered vane on a raised shaft, parted into locks of barbs, a handful of variants per kind,
placed and bent per feather with numpy. mats.feather draws the single barbs, their gaps and the frayed edge."""

import math

import numpy as np

from .geo import norm, smoothstep


def _halfwidth(kind, x, side):
    """Outline of the vane, in half-widths, closing to a point at x = 1."""
    x = np.clip(np.asarray(x, float), 0, 1)
    if kind in ('contour', 'vane'):                                    # broad and round-ended
        up = np.clip(x / 0.42, 0, 1)
        return (0.30 + 0.70 * np.sin(up * math.pi / 2) ** 0.9) * np.sqrt(np.clip(1 - (np.maximum(x - 0.52, 0) / 0.48) ** 2.3, 0, 1))
    if kind in ('pointed', 'blade'):                                   # lance-shaped
        up = np.clip(x / 0.34, 0, 1)
        return (0.32 + 0.68 * np.sin(up * math.pi / 2)) * np.clip(1 - (np.maximum(x - 0.36, 0) / 0.64) ** 2.1, 0, 1) ** 0.95
    w = np.minimum(1.0, 0.35 + x * 3.0) * np.sqrt(np.clip(1 - (np.maximum(x - 0.74, 0) / 0.26) ** 2.2, 0, 1))
    return w * (0.42 if side > 0 else 1.0)


BARBS = {'contour': 58, 'vane': 92, 'pointed': 56, 'blade': 118, 'flight': 190}      # drawn by the material
SWEEP = {'contour': 0.24, 'vane': 0.22, 'pointed': 0.30, 'blade': 0.27, 'flight': 0.15}


def prototype(kind, nbarbs, seed, nseg=3, split=0.10):
    """Unit feather: x 0..1 along the shaft, y in half-widths, z in half-widths. The vane is a curved sheet, parted
    here and there where its barbs have come unhooked; the barbs themselves are the material's work (see fuv)."""
    rng = np.random.default_rng(seed)
    verts, quads, tpar, shaft, fuv = [], [], [], [], []
    loose = kind in ('contour', 'pointed')
    rows = max(5, int(nbarbs * 0.9) + 2)
    ts = np.linspace(0, 1, nseg + 1) ** 0.85
    base = 0
    camber = rng.uniform(0.10, 0.20) if not loose else rng.uniform(0.12, 0.30)
    for side in (1, -1):
        # where the vane has parted
        n = rng.poisson(2.2 if loose else 1.5 if kind != 'flight' else 1.8)
        cuts = np.unique(np.r_[0, np.sort(rng.integers(2, max(rows - 2, 3), n)), rows - 1])
        x0 = np.linspace(0.015, 1.0, rows)
        wave = rng.uniform(0, 6.28)
        for a, b in zip(cuts, cuts[1:]):
            # each lock of barbs hangs together and sits a little differently
            shift, dip, short = rng.normal(0, 0.020 if loose else 0.013), rng.normal(0, 0.09), 1 - abs(rng.normal(0, 0.05))
            r = x0[a:b + 1]
            k = len(r)
            for i, q in enumerate(r):
                sw = min(SWEEP[kind] * (1 - 0.30 * q), 1.0 - q)
                edge = min(q + sw + 0.0, 1.0)
                w = float(_halfwidth(kind, edge, side)) * short
                mid = 1 - abs(2 * i / max(k - 1, 1) - 1)              # the lock narrows toward its outer end
                for t in ts:
                    pinch = ((i / max(k - 1, 1)) - 0.5) * 0.10 * t * t * (r[-1] - r[0])
                    x = q + sw * t ** 1.25 + shift * t * t - pinch
                    y = side * w * t
                    z = -camber * t * t * w + dip * t * t * 0.55 + 0.035 * math.sin(q * 9 + wave) * t
                    verts.append((min(x, 1.015), y, z))
                    tpar.append(t)
                    shaft.append(0)
                    fuv.append((q * BARBS[kind] + (200 if side < 0 else 0), t))
            m = len(ts)
            for i in range(k - 1):
                for j in range(m - 1):
                    c = base + i * m + j
                    f = (c, c + m, c + m + 1, c + 1)
                    quads.append(f if side > 0 else f[::-1])
            base += k * m
    # shaft
    n = 7
    thick = 0.060 if kind == 'flight' else 0.036
    for s in range(n):
        x = -0.07 + 0.98 * s / (n - 1)
        wd = thick * (1 - max(x, 0)) ** 0.8 + 0.004
        z = 0.030 * (1 - max(x, 0)) + 0.006
        verts += [(x, wd, 0.0), (x, 0.0, z * 1.7), (x, -wd, 0.0)]
        tpar += [max(x, 0)] * 3
        shaft += [1, 1, 1]
        fuv += [(0.0, -1.0)] * 3
    for s in range(n - 1):
        a = base + 3 * s
        quads += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
    return (np.array(verts, float), np.array(quads, np.int64), np.array(tpar, float), np.array(shaft, bool), np.array(fuv, float))


_protos = {}


def variants(kind, nbarbs, count=7, nseg=3):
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


def realise(fs, kind, nbarbs, rng, builder, count=7, nseg=3):
    """Append every feather in `fs` to `builder`. Returns, per vertex, the feather index."""
    if not fs.root:
        return np.zeros(0, np.int64)
    d = fs.stacked()
    n = len(d['root'])
    protos = variants(kind, nbarbs, count, nseg)
    which = rng.integers(0, len(protos), n)
    owner = []
    y_axis = np.cross(d['z'], d['x'])
    for i, (pv, pq, pt, ps, pf) in enumerate(protos):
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
        luck = np.random.default_rng(n * 7 + i).random(k)
        f = np.empty((k, m, 3), np.float32)
        f[..., :2] = pf[None]
        f[..., 2] = luck[:, None]
        builder.add(v.reshape(-1, 3), quads=q, color=col.reshape(-1, 3), fuv=f.reshape(-1, 3))
        owner.append(np.repeat(idx, m))
    return np.concatenate(owner)


def loose_barbs(fs, kind, seed, per, reach=(0.95, 1.42), thick=0.000062):
    """Single barbs that have come free along the edges and round the tips of the feathers in `fs`: they are what
    makes plumage look soft and not cut from card. Returns strands (m, 4, 3), radii (m, 4), colours and owners."""
    if not fs.root:
        return np.zeros((0, 4, 3)), np.zeros((0, 4)), np.zeros((0, 3)), np.zeros(0, np.int64)
    d = fs.stacked()
    rng = np.random.default_rng(seed)
    n = len(d['root'])
    own = np.repeat(np.arange(n), per)
    m = len(own)
    side = np.where(rng.random(m) < 0.5, 1.0, -1.0)
    s = rng.beta(2.2, 1.25, m) * 0.90 + 0.10
    # locks: barbs near one another lean together
    lean = (np.random.default_rng(seed + 1).normal(0, 1.0, (n, 2, 7)))[own, (side > 0).astype(int), np.minimum((s * 7).astype(int), 6)]
    end = rng.uniform(*reach, m)
    L, W = d['length'][own], d['width'][own] / 2
    y_axis = np.cross(d['z'], d['x'])[own]
    sweep = SWEEP[kind] * (1.15 + 0.25 * rng.random(m)) * (1 - 0.25 * s)
    wide = _halfwidth(kind, np.minimum(s + 0.10, 0.93), 1)
    out = []
    for q in (0.45, 0.72, 0.90, 1.0):
        t = end * q
        x = s + sweep * t ** 1.25 + 0.030 * lean * t * t - 0.07 * (t > 0.99) * rng.random(m)
        x = np.minimum(x, 1.0 + 0.16 * rng.random(m) * t)
        y = side * wide * t * (1 - 0.12 * np.abs(lean) * t * t)
        px2 = np.clip(x, 0, 1.1) ** 2
        z = -0.15 * t * t * wide * W + d['curl'][own] * px2 * L + 0.0006 + rng.normal(0, 0.0009, m) * q * q
        out.append(d['root'][own] + d['x'][own] * (x * L)[:, None] + y_axis * (y * W + d['bend'][own] * px2 * L)[:, None]
                   + d['z'][own] * z[:, None])
    pts = np.stack(out, axis=1)
    rad = np.array([1.0, 0.85, 0.60, 0.25])[None, :] * (thick * rng.uniform(0.7, 1.35, m))[:, None]
    col = d['color'][own] * rng.uniform(0.90, 1.08, m)[:, None]
    return pts, rad, col, own
