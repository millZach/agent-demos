"""Surfaces at true size: noise, wood, plywood edges, paint that chips, wheel marks, tiles for the desk. Plain numpy, no Blender.

Lengths are millimetres. Colours are sRGB 0..1 arrays (h, w, 3). Every tile repeats without a seam.
"""
import math

import cv2
import numpy as np

from stickers import rgb


def col(c):
    return np.array(rgb(c), np.float32)


def lerp(a, b, t):
    t = t[..., None] if np.ndim(t) == np.ndim(a) - 1 or (np.ndim(a) == 1 and np.ndim(t) == 2) else t
    return a * (1 - t) + b * t


def step(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- noise
_cache = {}


def field(seed, beta=1.6, n=1024, stretch=1.0, lo=1, hi=400):
    """Repeating noise, 0..1 with a flat histogram. beta: how much it favours large shapes. stretch > 1: streaks along u."""
    key = (seed, beta, n, stretch, lo, hi)
    if key not in _cache:
        r = np.random.default_rng(seed)
        f = np.fft.fft2(r.normal(size=(n, n)))
        ky, kx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing="ij")
        k = np.hypot(kx * stretch, ky)
        amp = np.where((k >= lo) & (k <= hi * max(1, stretch)), 1 / np.maximum(k, 1) ** beta, 0)
        g = np.fft.ifft2(f * amp).real
        rank = np.empty(n * n, np.float32)
        rank[np.argsort(g, axis=None)] = np.linspace(0, 1, n * n, dtype=np.float32)
        _cache[key] = rank.reshape(n, n)
    return _cache[key]


def noise(u, v, size, seed=0, beta=1.6, stretch=1.0, lo=1, hi=400):
    """Look up a noise field that repeats every `size` mm."""
    t = field(seed, beta, 1024, stretch, lo, hi)
    k = 1024 / size
    return cv2.remap(t, np.mod(u * k, 1024).astype(np.float32), np.mod(v * k, 1024).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def normal_from(height_mm, px_per_mm, strength=1.0, wrap=False):
    """Height in mm to a tangent space normal, x along u and y along v (v down, as glTF stores it)."""
    h = height_mm.astype(np.float32)
    if wrap:
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    else:
        dy, dx = np.gradient(h)
    n = np.stack([-dx * px_per_mm * strength, -dy * px_per_mm * strength, np.ones_like(h)], 2)
    return n / np.linalg.norm(n, axis=2, keepdims=True)


# ---------------------------------------------------------------- woods
def birch(u, v, tone, seed=0):
    """Pale plywood face. u runs along the grain. Returns colour, roughness, height in mm."""
    broad = noise(u, v, 240, seed + 1, 1.8, stretch=6)
    fine = noise(u, v, 60, seed + 2, 0.9, stretch=22)
    fleck = noise(u, v, 34, seed + 3, 0.5, stretch=16)
    c = col(tone)[None, None] * (0.86 + 0.17 * broad + 0.07 * (fine - 0.5))[..., None]
    c = c * (1 - 0.20 * step(0.93, 0.985, fleck)[..., None] * np.array([0.8, 1.0, 1.2], np.float32))
    return np.clip(c, 0, 1), 0.52 + 0.10 * fine, 0.012 * fine - 0.02 * step(0.93, 0.985, fleck)


def ply_layers(depth, tone, layer=1.0, count=3):
    """Colour of a plywood edge by how far below the surface it is (mm): light and dark sheets, dark glue between."""
    k = np.floor(depth / layer)
    in_layer = depth / layer - k
    dark = np.mod(k, 2)
    c = col(tone)
    out = np.where(dark[..., None] > 0.5, c * np.array([0.70, 0.60, 0.50], np.float32), c * 1.02)
    glue = step(0.80, 1.0, in_layer)[..., None]
    return np.clip(out * (1 - 0.35 * glue), 0, 1), depth < layer * count


def plank_tile(n, size, light, dark, pore, seed, staves=6, contrast=1.0):
    """A wooden desk top, grain along u: glued staves, growth rings, open pores. Returns colour, normal+roughness."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (size / n)
    r = np.random.default_rng(seed)
    stave = np.floor(y / size * staves).astype(int) % staves
    shift = r.uniform(0, size, staves)[stave].astype(np.float32)
    tone = r.uniform(-1, 1, staves)[stave].astype(np.float32)
    u = x + shift
    warp = 9.0 * (noise(u, y, size, seed + 1, 2.2, stretch=5) - 0.5)
    ring = noise(u * 0.0 + 1.0, y * 1.0 + warp + shift * 3.1, size, seed + 2, 0.9, lo=3, hi=220)
    ring2 = noise(u, y + warp * 0.6, size, seed + 3, 1.1, stretch=26, lo=4)
    pores = noise(u, y + warp * 0.8, size, seed + 4, 0.35, stretch=34, lo=20, hi=512)
    open_ = step(0.86, 0.97, pores * (0.72 + 0.36 * ring))
    t = np.clip(0.5 + contrast * (0.55 * (ring - 0.5) + 0.35 * (ring2 - 0.5) + 0.10 * tone), 0, 1)
    c = lerp(col(dark)[None, None] * np.ones((n, n, 1), np.float32), col(light)[None, None] * np.ones((n, n, 1), np.float32), t)
    c = lerp(c, col(pore)[None, None] * np.ones((n, n, 1), np.float32), open_ * 0.85)
    seam = np.abs(((y / size * staves) % 1.0) - 0.5)
    joint = step(0.5 - 0.35 * staves / size, 0.5, seam)
    c = c * (1 - 0.30 * joint[..., None])
    h = -0.030 * open_ - 0.03 * joint + 0.006 * ring2
    nrm = normal_from(h, n / size, 1.8, wrap=True)
    rough = np.clip(0.34 + 0.30 * open_ + 0.10 * (noise(x, y, size, seed + 5, 1.4) - 0.5), 0.05, 1)
    return np.clip(c, 0, 1), pack_nr(nrm, rough)


def board_tile(n, size, tone, seed):
    """Grey worktop that has had years of use: fine speckle, hairline scratches every way, ghosts of stains."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (size / n)
    speck = noise(x, y, size / 4, seed + 1, 0.15, lo=60, hi=512)
    cloud = noise(x, y, size, seed + 2, 1.7)
    mid = noise(x, y, size / 2, seed + 3, 1.0, lo=6)
    c = col(tone)[None, None] * (0.86 + 0.13 * cloud + 0.10 * mid + 0.07 * (speck - 0.5))[..., None]
    c = c * (1 + (cloud[..., None] - 0.5) * np.array([0.05, 0.0, -0.06], np.float32))
    c = np.where((speck > 0.992)[..., None], c * 0.72, c)
    scr = hairlines(n, size, 420, seed + 4, (12, 120), 0.16)
    c = np.clip(c + 0.10 * scr[..., None], 0, 1)
    nrm = normal_from(-0.010 * scr + 0.004 * speck + 0.006 * mid, n / size, 1.0, wrap=True)
    rough = np.clip(0.48 + 0.16 * (mid - 0.5) - 0.12 * step(0.6, 0.9, cloud) + 0.18 * scr, 0.05, 1)
    return c, pack_nr(nrm, rough)


def hairlines(n, size, count, seed, length, width):
    """Thin scratches that wrap round the tile."""
    r = np.random.default_rng(seed)
    k = n / size
    out = np.zeros((n, n), np.float32)
    for _ in range(count):
        a, L = r.uniform(0, math.pi), r.uniform(*length)
        x, y = r.uniform(0, size, 2)
        bend = r.normal(0, 0.12)
        t = np.linspace(0, 1, 12)
        px, py = x + L * t * np.cos(a + bend * t), y + L * t * np.sin(a + bend * t)
        v = float(r.uniform(0.25, 1.0))
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                q = np.stack([(px + ox) * k, (py + oy) * k], 1)
                if q[:, 0].max() < 0 or q[:, 1].max() < 0 or q[:, 0].min() > n or q[:, 1].min() > n:
                    continue
                cv2.polylines(out, [np.round(q * 16).astype(np.int32)], False, v, max(1, int(round(width * k))), cv2.LINE_AA, 4)
    return out


def mat_tile(n, size, base, line, seed):
    """A cutting mat: one printed square of 100 mm with 10 mm and 50 mm lines and a ruler tick every 5 mm."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (size / n)
    tone = noise(x, y, size, seed + 1, 1.2)
    grit = noise(x, y, size / 3, seed + 2, 0.2, lo=40, hi=512)
    c = col(base)[None, None] * (0.93 + 0.10 * tone + 0.10 * (grit - 0.5))[..., None]
    aa = 0.6 * size / n

    def lines(v, gap, width):
        d = np.abs((v + gap / 2) % gap - gap / 2)
        return 1 - step(width / 2 - aa, width / 2 + aa, d)

    fine = np.maximum(lines(x, 10, 0.22), lines(y, 10, 0.22)) * 0.42
    tick = np.maximum(lines(x, 5, 0.18) * (np.abs((y + 5) % 10 - 5) < 0.9), lines(y, 5, 0.18) * (np.abs((x + 5) % 10 - 5) < 0.9)) * 0.42
    bold = np.maximum(lines(x, 50, 0.42), lines(y, 50, 0.42)) * 0.85
    ink = np.clip(np.maximum(np.maximum(fine, tick), bold) * (0.72 + 0.35 * noise(x, y, size / 2, seed + 3, 0.7)), 0, 1)
    c = lerp(c, col(line)[None, None] * np.ones((n, n, 1), np.float32), ink)
    h = 0.016 * noise(x, y, size / 4, seed + 4, 0.5, lo=24, hi=200)
    return np.clip(c, 0, 1), pack_nr(normal_from(h, n / size, 1.0, wrap=True), np.clip(0.50 + 0.12 * (grit - 0.5) - 0.08 * ink, 0.05, 1))


def pack_nr(nrm, rough):
    """Normal x and y in red and green, roughness in blue: one picture instead of two."""
    return np.stack([nrm[..., 0] * 0.5 + 0.5, nrm[..., 1] * 0.5 + 0.5, rough], 2).astype(np.float32)


def detail_tile(n, size, seed=3):
    """What is too small for the atlas: the stipple a paint roller leaves and the dust in it. Blue: colour, 0.5 is none."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) * (size / n)
    roll = noise(x, y, size, seed, 0.2, lo=14, hi=46)
    hair = noise(x, y, size, seed + 1, 0.3, stretch=10, lo=8, hi=160)
    nrm = normal_from(0.020 * roll + 0.004 * hair, n / size, 1.0, wrap=True)
    grain = noise(x, y, size, seed + 2, 0.1, lo=60, hi=256)
    return np.stack([nrm[..., 0] * 0.5 + 0.5, nrm[..., 1] * 0.5 + 0.5, np.clip(0.5 + 0.22 * (grain - 0.5) + 0.10 * (hair - 0.5), 0, 1)], 2).astype(np.float32)


def grid(n, size):
    return np.mgrid[0:n, 0:n].astype(np.float32)[::-1] * (size / n)  # x, y in mm


def chips(n, size, seed, count, lo, hi):
    """Stone chips thrown on a tile that repeats: for every pixel the distance to the edge of its chip (mm, inside is positive) and which chip it is."""
    r = np.random.default_rng(seed)
    k = n / size
    lab, deep = np.zeros((n, n), np.int32), np.zeros((n, n), np.float32)
    for i in range(count):
        rad = lo + (hi - lo) * r.random() ** 3.2
        x, y = r.uniform(0, size, 2)
        m = int(r.integers(5, 9))
        a = np.sort(r.uniform(0, 2 * math.pi, m))
        q = np.stack([np.cos(a), np.sin(a) * r.uniform(0.55, 1.0)], 1) * rad * r.uniform(0.6, 1.0, (m, 1))
        t = r.uniform(0, math.pi)
        q = q @ np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
        pad = int(rad * k) + 3
        side = 2 * pad + 1
        mask = np.zeros((side, side), np.uint8)
        cv2.fillPoly(mask, [np.round((q * k + pad) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
        ix, iy = (np.arange(side) + int(x * k) - pad) % n, (np.arange(side) + int(y * k) - pad) % n
        at = np.ix_(iy, ix)
        if (lab[at][mask > 0] > 0).mean() > 0.02 if mask.any() else True:
            continue
        d = cv2.distanceTransform(mask, cv2.DIST_L2, 3) / k
        lab[at] = np.where(mask > 0, i + 1, lab[at])
        deep[at] = np.where(mask > 0, d, deep[at])
    return lab, deep


def terrazzo_tile(n, size, base, colours, seed):
    """Polished cement with stone chips in it. Smooth enough to shine."""
    x, y = grid(n, size)
    lab, deep = chips(n, size, seed, 2600, 0.9, 11.0)
    r = np.random.default_rng(seed + 1)
    table = np.array([col(colours[int(i)]) for i in r.choice(len(colours), 2601, p=np.array([0.30, 0.22, 0.14, 0.12, 0.12, 0.10][:len(colours)]) / sum([0.30, 0.22, 0.14, 0.12, 0.12, 0.10][:len(colours)]))], np.float32)
    table *= r.uniform(0.86, 1.10, (2601, 1)).astype(np.float32)
    fine = noise(x, y, size / 3, seed + 2, 0.2, lo=40, hi=512)
    cloud = noise(x, y, size, seed + 3, 1.5)
    c = np.ones((n, n, 3), np.float32) * col(base) * (0.93 + 0.08 * cloud + 0.10 * (fine - 0.5))[..., None]
    inside = step(0.0, 0.22, deep)
    vein = noise(x, y, size / 2, seed + 4, 0.9, stretch=3)
    c = lerp(c, table[lab] * (0.88 + 0.22 * vein)[..., None], inside)
    c = c * (1 - 0.16 * ((lab > 0) * (1 - inside))[..., None])
    nrm = normal_from(0.004 * inside + 0.003 * fine, n / size, 1.0, wrap=True)
    rough = np.clip(0.30 + 0.10 * (cloud - 0.5) + 0.08 * (1 - inside) + 0.05 * (fine - 0.5), 0.05, 1)
    return np.clip(c, 0, 1), pack_nr(nrm, rough)


def slate_tile(n, size, tone, seed):
    """Dark stone, honed: pale veins and glints, some of it shining as if it rained in."""
    x, y = grid(n, size)
    a = noise(x, y, size, seed + 1, 1.6)
    b = noise(x + 40 * a, y + 30 * a, size, seed + 2, 1.2, stretch=3)
    fine = noise(x, y, size / 4, seed + 3, 0.2, lo=50, hi=512)
    c = np.ones((n, n, 3), np.float32) * col(tone) * (0.72 + 0.34 * a + 0.22 * (b - 0.5) + 0.10 * (fine - 0.5))[..., None]
    w = noise(x + 26 * a, y + 26 * b, size, seed + 4, 1.5)
    vein = np.exp(-np.abs(w - 0.5) / 0.0035) * step(0.35, 0.7, noise(x, y, size, seed + 5, 1.7)) + 0.6 * np.exp(-np.abs(w - 0.23) / 0.0025) * step(0.5, 0.8, b)
    c = lerp(c, np.ones_like(c) * np.array([0.62, 0.64, 0.66], np.float32), np.clip(vein, 0, 1) * 0.55)
    c = np.where((fine > 0.996)[..., None], c + 0.18, c)
    wet = step(0.52, 0.72, noise(x, y, size, seed + 6, 1.9))
    nrm = normal_from((0.016 * b + 0.006 * fine) * (1 - 0.8 * wet), n / size, 1.2, wrap=True)
    return np.clip(c * (1 - 0.12 * wet[..., None]), 0, 1), pack_nr(nrm, np.clip(0.42 - 0.26 * wet + 0.10 * (fine - 0.5), 0.07, 1))


def concrete_tile(n, size, tone, seed):
    """Cast concrete: air holes, darker patches where water sat, a trowel's long strokes."""
    x, y = grid(n, size)
    a, b = noise(x, y, size, seed + 1, 1.7), noise(x, y, size / 2, seed + 2, 1.0, lo=4)
    sand = noise(x, y, size / 4, seed + 3, 0.1, lo=60, hi=512)
    stroke = noise(x + 60 * a, y, size, seed + 4, 1.0, stretch=5)
    pore = step(0.982, 0.994, noise(x, y, size / 3, seed + 5, 0.6, lo=14))
    c = np.ones((n, n, 3), np.float32) * col(tone) * (0.80 + 0.22 * a + 0.12 * (b - 0.5) + 0.10 * (sand - 0.5) + 0.07 * (stroke - 0.5))[..., None]
    c = c * (1 - 0.5 * pore[..., None])
    c = c * (1 + (a[..., None] - 0.5) * np.array([0.05, 0.01, -0.06], np.float32))
    nrm = normal_from(0.018 * sand + 0.010 * b - 0.16 * pore, n / size, 1.0, wrap=True)
    return np.clip(c, 0, 1), pack_nr(nrm, np.clip(0.74 + 0.16 * (sand - 0.5) - 0.18 * step(0.6, 0.9, stroke), 0.05, 1))


def strip_tile(n, size, tones, rows, seed, joint=0.35, gloss=0.22, contrast=0.5):
    """A floor of narrow boards laid end to end, as in a sports hall: each board its own shade, lacquered. Boards run along x."""
    x, y = grid(n, size)
    r = np.random.default_rng(seed)
    wide = size / rows
    row = np.floor(y / wide).astype(int) % rows
    per = 2
    off = r.uniform(0, size, rows).astype(np.float32)
    u = np.mod(x + off[row], size)
    which = np.floor(u / (size / per)).astype(int) % per
    ident = row * per + which
    shade = r.uniform(0, 1, rows * per).astype(np.float32)
    t = shade[ident]
    shift = (r.uniform(0, size, rows * per).astype(np.float32))[ident]
    warp = 5 * (noise(x + shift, y, size, seed + 1, 2.0, stretch=6) - 0.5)
    ring = noise(x * 0.06 + shift, y * 2.2 + warp + shift * 1.7, size, seed + 2, 0.8, lo=4, hi=260)
    fleck = noise(x + shift, y, size / 2, seed + 3, 0.4, stretch=24, lo=10)
    c0, c1 = col(tones[0]), col(tones[1])
    k = np.clip(0.5 + (t - 0.5) * 0.75 + contrast * (ring - 0.5) * 0.6, 0, 1)
    c = lerp(np.ones((n, n, 3), np.float32) * c1, np.ones((n, n, 3), np.float32) * c0, k)
    c = c * (1 - 0.10 * step(0.90, 0.98, fleck)[..., None])
    dy = np.abs(np.mod(y, wide) - wide / 2)
    dx = np.abs(np.mod(u, size / per) - size / per / 2)
    gap = np.maximum(step(wide / 2 - joint, wide / 2 - joint * 0.3, dy), step(size / per / 2 - joint, size / per / 2 - joint * 0.3, dx))
    c = c * (1 - 0.55 * gap[..., None])
    nrm = normal_from(-0.05 * gap + 0.004 * ring, n / size, 1.3, wrap=True)
    return np.clip(c, 0, 1), pack_nr(nrm, np.clip(gloss + 0.12 * (noise(x, y, size, seed + 5, 1.4) - 0.5) + 0.30 * gap + 0.06 * (fleck - 0.5), 0.05, 1))


def osb_tile(n, size, tone, seed, coat=None):
    """Board pressed from big wood flakes. coat: a thin wash of paint over it."""
    r = np.random.default_rng(seed)
    k = n / size
    c = np.ones((n, n, 3), np.float32) * col(tone) * 0.62
    h = np.zeros((n, n), np.float32)
    x, y = grid(n, size)
    grain = noise(x, y, size, seed + 1, 0.6, stretch=14, lo=8)
    grain2 = noise(y, x, size, seed + 2, 0.6, stretch=14, lo=8)
    for i in range(1500):
        L, W = r.uniform(14, 62), r.uniform(5, 20)
        a = r.normal(0, 0.75) + (math.pi / 2 if r.random() < 0.35 else 0)
        cx, cy = r.uniform(0, size, 2)
        m = 10
        t = np.linspace(-1, 1, m)
        top = np.stack([t * L / 2, W / 2 * (1 - 0.25 * t ** 4) + r.normal(0, 0.8, m)], 1)
        low = np.stack([t[::-1] * L / 2, -W / 2 * (1 - 0.25 * t ** 4) + r.normal(0, 0.8, m)], 1)
        q = np.concatenate([top, low]) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        pad = int(np.abs(q).max() * k) + 3
        side = 2 * pad + 1
        mask = np.zeros((side, side), np.uint8)
        cv2.fillPoly(mask, [np.round((q * k + pad) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        ma = mask.astype(np.float32)[..., None] / 255
        ix, iy = (np.arange(side) + int(cx * k) - pad) % n, (np.arange(side) + int(cy * k) - pad) % n
        at = np.ix_(iy, ix)
        g = (grain if abs(math.cos(a)) > 0.7 else grain2)[at]
        shade = col(tone) * (np.array([1, 1, 1]) + r.normal(0, 0.11) * np.array([0.8, 1.0, 1.3])) * r.uniform(0.80, 1.16)
        rim = cv2.GaussianBlur(ma[..., 0], (0, 0), 1.5)[..., None]
        flake = np.clip(shade[None, None] * (0.86 + 0.26 * g[..., None]) * (0.62 + 0.38 * np.clip(rim * 1.6 - 0.5, 0, 1)), 0, 1)
        c[at] = c[at] * (1 - ma) + flake * ma
        h[at] = h[at] * (1 - ma[..., 0]) + ma[..., 0] * r.uniform(0, 1)
    if coat:
        lay = np.clip(0.95 - 0.9 * step(0.55, 0.95, noise(x, y, size, seed + 4, 1.2)) * 0.5 - 0.5 * (h > 0.85), 0, 1) * 0.72
        c = lerp(c, np.ones_like(c) * col(coat) * (0.9 + 0.14 * h[..., None]), lay)
    nrm = normal_from(0.10 * h + 0.02 * grain, k, 1.0, wrap=True)
    return np.clip(c, 0, 1).astype(np.float32), pack_nr(nrm, np.clip(0.58 + 0.16 * (h - 0.5) + 0.06 * (grain - 0.5), 0.05, 1))


def glass_tile(n, size, kind, seed=5):
    """What sticks to the window: rain in drops and runs, or finger marks and dust. Colour says nothing, alpha says how much is there.
    Returns RGBA, rgb holding a normal's x and y and how bright it is."""
    r = np.random.default_rng(seed)
    x, y = grid(n, size)
    k = n / size
    h = np.zeros((n, n), np.float32)

    def drop(cx, cy, ra, rb):
        pad = int(max(ra, rb) * k) + 3
        yy, xx = np.mgrid[-pad:pad + 1, -pad:pad + 1].astype(np.float32) / k
        d = np.hypot(xx / ra, yy / rb)
        v = np.sqrt(np.clip(1 - d * d, 0, 1)) * min(ra, rb) * 0.6
        at = np.ix_((np.arange(2 * pad + 1) + int(cy * k) - pad) % n, (np.arange(2 * pad + 1) + int(cx * k) - pad) % n)
        h[at] = np.maximum(h[at], v)

    if kind == "rain":
        for _ in range(900):
            a = 0.5 + 2.4 * r.random() ** 3
            drop(*r.uniform(0, size, 2), a, a * r.uniform(1.0, 1.25))
        for _ in range(26):  # runs: a fat drop with a trail of small ones above it
            cx, cy, L = *r.uniform(0, size, 2), r.uniform(30, 150)
            drop(cx, cy, 2.6, 4.2)
            for t in np.arange(4, L, 1.4):
                w = 1.5 * (1 - t / L) + 0.35
                drop(cx + 1.6 * math.sin(t * 0.11 + cx), cy - t, w * r.uniform(0.7, 1.2), w * 1.3)
        a = step(0.02, 0.10, h)
        nrm = normal_from(h, k, 0.9, wrap=True)
        return np.dstack([nrm[..., 0] * 0.5 + 0.5, nrm[..., 1] * 0.5 + 0.5, np.clip(h / 1.6, 0, 1), a]).astype(np.float32)
    wipe = noise(x + 40 * noise(x, y, size, seed + 1, 1.8), y, size, seed + 2, 1.0, stretch=7)
    film = 0.22 * step(0.45, 1.0, wipe) + 0.10 * noise(x, y, size, seed + 3, 1.5)
    dust = (noise(x, y, size / 2, seed + 4, 0.1, lo=80, hi=512) > 0.992) * 0.5
    marks = np.zeros((n, n), np.float32)
    for _ in range(16):
        cx, cy, t = *r.uniform(0, size, 2), r.uniform(0, 3.14)
        dx, dy = (x - cx) * math.cos(t) + (y - cy) * math.sin(t), -(x - cx) * math.sin(t) + (y - cy) * math.cos(t)
        d = np.hypot(dx / 6.5, dy / 8.5)
        ridge = 0.5 + 0.5 * np.sin(np.hypot(dx, dy * 0.8 + 3) * 7.5)
        marks = np.maximum(marks, (1 - step(0.75, 1.0, d)) * ridge * 0.42)
    v = np.clip(film + dust + marks, 0, 1)
    return np.dstack([np.full((n, n), 0.5), np.full((n, n), 0.5), v, v]).astype(np.float32)


# ---------------------------------------------------------------- where the boards have been
class Traffic:
    """Wheel marks, slides and scratches seen from above, drawn from the list of park pieces, so a new layout wears by itself.

    One picture for all three tops: the desk and the sill as they lie, the table moved up against them (see "wear" in park_charts.json)."""

    def __init__(self, plan, marks, seed=7, px=3.0):
        self.px, self.marks = px, marks
        self.gap, self.shift = plan["wear"]["gap"], plan["wear"]["shift"]
        self.x0, self.z0 = -1.15, -0.84
        self.w, self.h = int(3436 * px), int(1380 * px)
        self.rub = np.zeros((self.h, self.w), np.float32)
        self.scr = np.zeros((self.h, self.w), np.float32)
        self.use = np.zeros((self.h // 8, self.w // 8), np.float32)
        self.r = np.random.default_rng(seed)
        for path, weight in self.paths([(k, a) for k, a in plan["pieces"]], plan["rails"], plan["surfaces"]):
            self.ride(path, weight)
        self.use = cv2.GaussianBlur(self.use, (0, 0), 4)
        self.use = np.clip(self.use / max(1e-6, float(np.percentile(self.use, 99.2))), 0, 1)

    def squash(self, x):
        """World x to x in the picture, metres."""
        return np.where(x > self.gap + self.shift, x - self.shift, np.minimum(x, self.gap)) - self.x0

    def paths(self, pieces, rails, surfaces):
        r, out = self.r, []

        def put(a, u, w, weight):
            """A path in the frame of a piece."""
            t = math.radians(a["turn"])
            c, s = math.cos(t), math.sin(t)
            u, w = np.broadcast_arrays(np.asarray(u, np.float64), np.asarray(w, np.float64))
            out.append((np.stack([a["at"][0] + u * c + w * s, a["at"][1] - u * s + w * c], 1), weight))

        sway = lambda w, n, amp: w + amp * np.sin(np.linspace(0, r.uniform(1, 4), n) + r.uniform(0, 6))  # noqa: E731
        for kind, a in pieces:
            half = a.get("width", 0.1) / 2
            if kind == "quarter":
                for _ in range(int(60 * half * 2 / 0.4)):
                    w = r.uniform(-half + 0.03, half - 0.03)
                    put(a, np.linspace(-r.uniform(0.10, 0.45), r.uniform(0.05, 0.135), 40), sway(w, 40, r.uniform(0.001, 0.018)), 1.0)
                for _ in range(10):  # carves across the transition
                    w0, w1 = r.uniform(-half + 0.02, half - 0.02, 2)
                    t = np.linspace(0, math.pi, 40)
                    put(a, -0.12 + r.uniform(0.15, 0.2) * np.sin(t), w0 + (w1 - w0) * (1 - np.cos(t)) / 2, 0.8)
                for _ in range(12):  # turns on the deck behind the coping
                    w = r.uniform(-half + 0.03, half - 0.03)
                    put(a, np.linspace(0.104, 0.104 + r.uniform(0.02, 0.06), 12), sway(w, 12, 0.006), 0.7)
            elif kind in ("prism", "stairs"):
                run = max(p[0] for p in a["profile"]) if kind == "prism" else a["steps"] * a["run"]
                for _ in range(int(14 + 130 * half)):
                    w = r.uniform(-half + 0.016, half - 0.016)
                    e0, e1 = r.uniform(0.02, 0.18, 2)
                    put(a, np.linspace(-e0, run + e1, 40), sway(w, 40, r.uniform(0, 0.008)), 0.8)
            elif kind == "slab":
                b = {"at": a["at"], "turn": 0}
                lu, lw = a["low"]
                for _ in range(18):
                    put(b, np.linspace(-lu - 0.12, lu + 0.12, 40), sway(r.uniform(-lw + 0.03, lw - 0.03), 40, r.uniform(0, 0.03)), 0.8)
                for _ in range(12):
                    put(b, sway(r.uniform(-lu + 0.04, lu - 0.04), 40, 0.02), np.linspace(-lw - 0.08, lw + 0.08, 40), 0.6)
            elif kind == "bridge":
                (xa, z), (xb, _z) = a["a"], a["b"]
                for _ in range(26):
                    w = z + r.uniform(-half + 0.02, half - 0.02)
                    out.append((np.stack([np.linspace(xa - 0.16, 1.152, 20), np.full(20, w)], 1), 0.8))
                    out.append((np.stack([np.linspace(1.23, xb + 0.22, 30), sway(w, 30, 0.01)], 1), 0.8))
        for rl in rails:  # run up beside it, slide along it, land past the end
            if rl["kind"] == "coping":
                continue
            a, b = np.array(rl["a"]), np.array(rl["b"])
            d = (b - a) / np.linalg.norm(b - a)
            side = np.array([-d[1], d[0]])
            for _ in range(14):
                s = r.choice([-1, 1])
                off = side * s * r.uniform(0.0, 0.030)
                back = a - d * r.uniform(0.08, 0.30) + side * s * r.uniform(0.0, 0.06)
                out.append((np.stack([np.linspace(back[k], a[k] + off[k], 30) for k in (0, 1)], 1), 0.7))
                past = b + d * r.uniform(0.05, 0.22) + side * r.normal(0, 0.02)
                out.append((np.stack([np.linspace(b[k] + d[k] * 0.01, past[k], 20) for k in (0, 1)], 1), 0.9))
        # the lanes, and the long way round: gentle curves over each top
        for name, number in (("desk", 130), ("sill", 46), ("table", 90)):
            x0, x1, z0, z1, _y = surfaces[name]
            for _ in range(number):
                x, z = r.uniform(x0 + 0.1, x1 - 0.1), r.uniform(z0 + 0.04, z1 - 0.04)
                if name == "desk" and r.random() < 0.6:  # most of it happens in the three lanes
                    z = r.choice([0.20, 0.20, 0.45, -0.175]) + r.normal(0, 0.045)
                hd, bend = r.choice([0, math.pi]) + r.normal(0, 0.10 if name == "sill" else 0.28), r.normal(0, 0.5 if name == "sill" else 1.5)
                if name == "table" and r.random() < 0.4:
                    hd += math.pi / 2
                pts = []
                for _k in range(int(r.integers(30, 90))):
                    if not (x0 + 0.015 < x < x1 - 0.015 and z0 + 0.015 < z < z1 - 0.015):
                        break
                    pts.append((x, z))
                    hd += bend * 0.008
                    x, z = x + 0.008 * math.cos(hd), z + 0.008 * math.sin(hd)
                if len(pts) > 6:
                    out.append((np.array(pts), 0.45))
        return out

    def ride(self, path, weight):
        """Four wheels on two lines, each pressing unevenly; now and then the board slides and leaves real rubber."""
        r = self.r
        p = np.stack([self.squash(path[:, 0]) * 1000, (path[:, 1] - self.z0) * 1000], 1) * self.px
        d = np.gradient(p, axis=0)
        n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-6, np.linalg.norm(d, axis=1, keepdims=True))
        # the lane itself, as a low number of wide strokes
        x0, y0 = np.maximum(0, np.floor(p.min(0) / 8).astype(int) - 12)
        x1, y1 = np.ceil(p.max(0) / 8).astype(int) + 12
        part = self.use[y0:y1, x0:x1]
        if part.size:
            lay = np.zeros_like(part)
            cv2.polylines(lay, [np.round((p / 8 - (x0, y0)) * 16).astype(np.int32)], False, weight, 3, cv2.LINE_AA, 4)
            part += lay
        slide = r.random() < 0.16 * self.marks
        for s in (-1, 1):
            q = p + n * s * 10.5 * self.px
            x0, y0 = np.floor(q.min(0)).astype(int) - 24
            x1, y1 = np.ceil(q.max(0)).astype(int) + 24
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
            if x1 - x0 < 8 or y1 - y0 < 8:
                continue
            lay = np.zeros((y1 - y0, x1 - x0), np.float32)
            width = r.uniform(1.4, 3.6) * self.px
            strength = weight * r.uniform(0.03, 0.15) * self.marks
            pieces = 10
            for k in range(pieces):  # pressure comes and goes along the line
                i0, i1 = int(k * (len(q) - 1) / pieces), int((k + 1) * (len(q) - 1) / pieces) + 1
                a = strength * r.uniform(0.2, 1.3)
                cv2.polylines(lay, [np.round((q[i0:i1] - (x0, y0)) * 16).astype(np.int32)], False, float(a), max(1, int(width)), cv2.LINE_AA, 4)
            if slide:
                i0 = int(r.integers(0, max(1, len(q) - 14)))
                n_s, dark = int(r.integers(6, 14)), float(r.uniform(0.25, 0.6))
                for j in range(n_s - 1):  # grips, then lets go
                    fade = math.sin(math.pi * (j + 0.6) / n_s) ** 0.7
                    cv2.polylines(lay, [np.round((q[i0 + j:i0 + j + 2] - (x0, y0)) * 16).astype(np.int32)], False, dark * fade, max(1, int(r.uniform(2.6, 3.4) * fade * self.px)), cv2.LINE_AA, 4)
            lay = cv2.GaussianBlur(lay, (0, 0), 1.6 * self.px / 4)
            hit = np.nonzero(lay > 0.002)
            if not len(hit[0]):
                continue
            yy, xx = (hit[0] + y0).astype(np.float32), (hit[1] + x0).astype(np.float32)
            hd = math.atan2(p[-1, 1] - p[0, 1], p[-1, 0] - p[0, 0])
            along, across = xx * math.cos(hd) + yy * math.sin(hd), -xx * math.sin(hd) + yy * math.cos(hd)
            t, k = field(41, 0.5, 1024, 14, 8, 400), 1024 / 90 / self.px
            grain = t[np.mod(across * k, 1024).astype(np.int32) % 1024, np.mod(along * k, 1024).astype(np.int32) % 1024]
            v = self.rub[y0:y1, x0:x1]
            v[hit] = 1 - (1 - v[hit]) * (1 - np.clip(lay[hit] * (0.15 + 1.25 * grain ** 1.5), 0, 0.95))
        if r.random() < 0.8:  # grit under a wheel
            for _ in range(int(1 + 3 * self.marks)):
                i0 = int(r.integers(0, max(1, len(p) - 6)))
                q = p[i0:i0 + int(r.integers(4, 16))] + n[i0:i0 + 1] * r.uniform(-14, 14) * self.px
                cv2.polylines(self.scr, [np.round(q * 16).astype(np.int32)], False, float(r.uniform(0.15, 0.6)), 1, cv2.LINE_AA, 4)

    def at(self, layer, x, z):
        """Look a layer up at world positions (metres)."""
        k = layer.shape[1] / 3.436
        return cv2.remap(layer, (self.squash(x) * k - 0.5).astype(np.float32), ((z - self.z0) * k - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
