"""The shell of the ruined day room: boards, holes, foul water, dirt, tiled and plastered walls that have come
down to the brick and the lath, windows with weather behind them, and everything that has fallen.

dayroom.py lays the room out and calls this. Rebuilt from numbers every time: no state, no unseeded chance.
Every builder here is a Kit: a geo.Builder that also carries 'fuv' (metres across, metres along, a number per
piece: the space the grain and the glaze live in) and 'mask' (three painted weights, meaning set by the material).
"""

import math

import numpy as np

import shots

from . import geo, mats, ruin
from .geo import Builder, V, catmull, norm, smoothstep

X0, X1 = shots.DAYROOM['x0'], shots.DAYROOM['x1']
Y0, Y1 = shots.DAYROOM['y0'], shots.DAYROOM['y1']
HEIGHT = shots.DAYROOM['height']
DADO = 1.214
UP = V(0, 0, 1)

# every wall as (origin, along, inward normal, from, to)
WALLS = dict(north=(V(0, Y1, 0), V(1, 0, 0), V(0, -1, 0), X0, X1),
             south=(V(0, Y0, 0), V(1, 0, 0), V(0, 1, 0), X0, X1),
             far=(V(X1, 0, 0), V(0, 1, 0), V(-1, 0, 0), Y0, Y1))
WINDOWS = (('far', 9.2, 1.1), ('far', 13.6, 1.1), ('north', 6.4, 1.0), ('north', 8.4, 1.0))
WIN_Z, WIN_H = 2.15, 1.25

BOARD, JOIST = 0.168, 0.42
WATER = -0.0100
# x, y, half width, half length, seed: where the floor has gone
HOLES = ((5.16, 11.72, 0.50, 0.78, 11), (9.20, 14.06, 0.46, 0.60, 12))
# x, y, radius x, radius y, depth, seed: where it has swollen and sunk, and the water lies
POOLS = ((5.95, 14.75, 1.15, 0.80, 0.034, 31), (7.45, 11.70, 1.00, 0.62, 0.030, 32),
         (9.15, 12.55, 0.55, 0.95, 0.030, 33), (8.05, 16.60, 1.05, 0.40, 0.026, 34), (4.0, 9.6, 1.1, 0.7, 0.026, 35))
# paint and plaster that has come away: (along the wall, height, half width, half height, strength)
FALLS = dict(far=((14.62, 1.75, 0.40, 0.62, 0.42), (12.42, 2.55, 0.62, 0.50, 0.40), (10.25, 2.35, 0.34, 0.45, 0.34),
                  (8.15, 1.90, 0.35, 0.70, 0.36), (16.95, 2.60, 0.55, 0.80, 0.40)),
             north=((5.02, 1.62, 0.62, 0.40, 0.42), (9.35, 2.05, 0.30, 0.52, 0.34), (3.2, 2.2, 0.7, 0.6, 0.36),
                    (9.75, 2.80, 0.55, 0.70, 0.40)),
             south=((4.6, 1.9, 0.7, 0.5, 0.40), (8.2, 1.7, 0.8, 0.45, 0.38)))
LATHS = dict(north=((7.42, 1.86, 0.36, 0.46, 77),), far=(), south=((5.20, 2.1, 0.45, 0.5, 78),))
# tiles that have come off: the same, measured on the dado; over 0.3 it has gone to the brick
LOST = dict(far=((12.25, 0.62, 0.62, 0.46, 0.34), (14.55, 0.80, 0.46, 0.62, 0.42), (10.05, 0.34, 0.40, 0.34, 0.24),
                 (16.72, 0.42, 0.34, 0.42, 0.30), (8.2, 0.7, 0.5, 0.5, 0.36), (15.75, 0.10, 0.65, 0.20, 0.22)),
            north=((9.12, 0.80, 0.36, 0.34, 0.26), (7.30, 0.62, 0.50, 0.46, 0.36), (4.95, 0.95, 0.60, 0.34, 0.38),
                   (3.35, 0.5, 0.5, 0.4, 0.30), (8.35, 0.10, 0.6, 0.20, 0.22)),
            south=((4.4, 0.7, 0.8, 0.5, 0.34), (7.0, 0.9, 0.6, 0.3, 0.30), (9.2, 0.5, 0.5, 0.4, 0.34)))
A = shots.ACTORS
# worn by feet, for years: (points, half width)
PATHS = (([(1.9, 12.35), (3.2, 12.30), (4.6, 12.75), (5.5, 13.6), (5.2, 14.2), (4.55, 14.45)], 0.26),
         ([(3.55, 14.10), (4.05, 13.95), (4.60, 14.10), (5.05, 14.45), (5.25, 14.95)], 0.24),
         ([(8.95, 8.9), (8.82, 10.0), (8.78, 11.2), (8.90, 12.0), (8.75, 12.8), (8.55, 13.7), (8.6, 14.8)], 0.24),
         ([(6.60 + 0.80 * math.cos(a), 12.85 + 1.02 * math.sin(a)) for a in np.linspace(0, geo.TAU, 26)], 0.20),
         ([(8.70 + 0.78 * math.cos(a), 15.70 + 0.76 * math.sin(a)) for a in np.linspace(0, geo.TAU, 22)], 0.17),
         ([(6.0 + 0.42 * math.cos(a), 10.2 + 0.42 * math.sin(a)) for a in np.linspace(0, geo.TAU, 18)], 0.16),
         ([(3.2, 12.30), (4.0, 11.2), (5.2, 10.3), (6.0, 9.7), (7.3, 9.4), (8.8, 9.6)], 0.22))


def noise(p, scale=1.0, seed=0):
    """geo.noise to the last figure, in a third of the time (flat points skip the half that is always zero)."""
    p = np.asarray(p, float) * scale
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    a, b, c, low = 374761393, 668265263, 1274126177, 0xFFFFFFFF
    base = i[..., 0] * a + i[..., 1] * b + seed * 1442695041
    if p.shape[-1] == 3:
        base = base + i[..., 2] * c

    def corner(off):
        h = (base + off) & low
        h = ((h ^ (h >> 13)) * c) & low
        return ((h ^ (h >> 16)) & 0xFFFFFF).astype(float)

    def level(off):
        g, k = corner(off), corner(off + b)
        g += (corner(off + a) - g) * f[..., 0]
        k += (corner(off + a + b) - k) * f[..., 0]
        return g + (k - g) * f[..., 1]
    out = level(0)
    if p.shape[-1] == 3:
        out = out + (level(c) - out) * f[..., 2]
    return out / 0xFFFFFF


def fbm(p, scale=1.0, octaves=4, seed=0, gain=0.5):
    a, s, tot, res = 1.0, scale, 0.0, 0
    for o in range(octaves):
        res = res + a * noise(p, s, seed + o * 17)
        tot += a
        a *= gain
        s *= 2.03
    return res / tot


class Kit(Builder):
    """A Builder whose vertices also carry 'mask'."""

    def __init__(self):
        super().__init__()
        self.k = []

    def add(self, verts, quads=None, tris=None, color=(0.5, 0.5, 0.5), fuv=None, mask=None):
        at = self.n
        super().add(verts, quads, tris, color, None if fuv is None else np.broadcast_to(fuv, (np.size(verts) // 3, 3)))
        if mask is not None:
            self.k.append((at, np.broadcast_to(np.asarray(mask, np.float32), (self.n - at, 3))))
        return self

    def object(self, name, mat=None, parent=None, smooth=True, coll=None):
        v, c, f4, f3 = self.arrays()
        mask = np.zeros((self.n, 3), np.float32)
        for at, m in self.k:
            mask[at:at + len(m)] = m
        return geo.mesh_obj(name, v, f4, f3, color=c, mat=mat, parent=parent, smooth=smooth, coll=coll, rest=False,
                            attrs={'fuv': (self.fuv(), 'FLOAT_VECTOR'), 'mask': (mask, 'FLOAT_VECTOR')})


class Field:
    """A slow function of (x, y) over the floor, tabulated once and read back anywhere."""

    def __init__(self, fn=None, step=0.02, a=None):
        self.step = step
        self.nx, self.ny = int((X1 - X0) / step) + 2, int((Y1 - Y0) / step) + 2
        X, Y = np.meshgrid(X0 + np.arange(self.nx) * step, Y0 + np.arange(self.ny) * step, indexing='ij')
        self.a = fn(X, Y) if a is None else a

    def __call__(self, x, y):
        fx = np.clip((np.asarray(x, float) - X0) / self.step, 0, self.nx - 1.001)
        fy = np.clip((np.asarray(y, float) - Y0) / self.step, 0, self.ny - 1.001)
        i, j = fx.astype(int), fy.astype(int)
        u, v = fx - i, fy - j
        a = self.a
        return ((a[i, j] * (1 - v) + a[i, j + 1] * v) * (1 - u) + (a[i + 1, j] * (1 - v) + a[i + 1, j + 1] * v) * u)


def _pair(x, y):
    return np.stack([np.asarray(x, float), np.asarray(y, float)], axis=-1)


# ---------------------------------------------------------------- what the floor is like, as fields

def hole(x, y, grow=1.0):
    """True where the boards are gone."""
    p = _pair(x, y)
    out = np.zeros(p.shape[:-1], bool)
    for cx, cy, rx, ry, seed in HOLES:
        r = np.hypot((p[..., 0] - cx) / rx, (p[..., 1] - cy) / ry)
        out |= r + (fbm(p, 2.6, 3, seed) - 0.5) * 0.8 < grow
    return out


def pool(x, y):
    """1 in the middle of the standing water, 0 at its edge."""
    p = _pair(x, y)
    out = np.zeros(p.shape[:-1])
    for cx, cy, rx, ry, depth, seed in POOLS:
        r = np.hypot((p[..., 0] - cx) / rx, (p[..., 1] - cy) / ry)
        out = np.maximum(out, np.clip(1.08 - r + (fbm(p, 1.7, 4, seed) - 0.5) * 1.1, 0, 1))
    return out


def _sag(x, y, q=None):
    p = _pair(x, y)
    z = -0.0035 + (fbm(p, 0.9, 3, 5) - 0.5) * 0.008
    deep = pool(x, y) if q is None else q
    z = z - 0.028 * smoothstep(0.0, 0.62, deep)
    for cx, cy, rx, ry, seed in HOLES:
        r = np.hypot((p[..., 0] - cx) / rx, (p[..., 1] - cy) / ry)
        z = z - 0.018 * smoothstep(1.9, 0.9, r)
    return z


def _wear(x, y):
    p = _pair(x, y)
    out = np.zeros(p.shape[:-1])
    for pts, half in PATHS:
        q = np.asarray(pts, float)
        best = np.full(out.shape, 9.0)
        for a, b in zip(q[:-1], q[1:]):
            d = b - a
            k = np.clip(((p - a) @ d) / max(d @ d, 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(p[..., 0] - a[0] - k * d[0], p[..., 1] - a[1] - k * d[1]))
        out = np.maximum(out, smoothstep(half * 1.7, half * 0.35, best + (fbm(p, 4.0, 3, 41) - 0.5) * 0.26))
    return out


def _wall_distance(x, y):
    return np.minimum(np.minimum(np.asarray(X1 - x), y - Y0), np.minimum(Y1 - y, np.asarray(x - X0) + 0.25))


def _drift(x, y, q=None, wear=None):
    """How deep the dirt lies, in metres above the boards; under zero there is none."""
    p = _pair(x, y)
    d = _wall_distance(x, y)
    far, north = X1 - np.asarray(x), Y1 - np.asarray(y)
    h = 0.034 * np.exp(-d / 0.085) + 0.012 * np.exp(-d / 0.30)
    h = h + 0.030 * np.exp(-(far + north) / 0.30)
    for wall, c, z, ru, rv, s in [(w, *f) for w, fs in LOST.items() for f in fs]:
        u, depth = (y, far) if wall == 'far' else (x, north if wall == 'north' else y - Y0)
        h = h + 0.045 * s / 0.35 * np.exp(-((u - c) / (ru * 0.9)) ** 2 - np.abs(depth) / 0.16)
    h = h * (0.30 + 1.45 * fbm(p, 4.2, 5, 61, 0.6)) + (fbm(p, 13.0, 4, 62) - 0.5) * 0.010
    h = h + 0.010 * smoothstep(0.60, 0.72, fbm(p, 1.25, 5, 63)) - 0.0065
    q, wear = pool(x, y) if q is None else q, _wear(x, y) if wear is None else wear
    return h - 0.020 * smoothstep(0.05, 0.5, q) - 0.012 * wear


def _filth(x, y, wear=None):
    p = _pair(x, y)
    d = _wall_distance(x, y)
    f = 0.80 * np.exp(-d / 0.45) + 0.95 * (fbm(p, 1.1, 5, 71) - 0.36)
    for cx, cy, rx, ry, seed in HOLES:
        f = f + 0.35 * np.exp(-(np.hypot((p[..., 0] - cx) / rx, (p[..., 1] - cy) / ry) - 1) ** 2 / 0.3)
    return np.clip(f - 0.75 * (_wear(x, y) if wear is None else wear), 0, 1)


def _damp(x, y, q=None):
    p = _pair(x, y)
    q = pool(x, y) if q is None else q
    n = fbm(p, 1.5, 4, 81)
    d = np.minimum(X1 - np.asarray(x), Y1 - np.asarray(y))
    return np.clip(smoothstep(-0.02, 0.30, q) + 0.70 * smoothstep(0.50, 0.74, n + 0.22 * np.exp(-d / 0.5)), 0, 1)


class Ground:
    """The floor as the rest of the room needs it: its fields, and how high it stands anywhere."""

    def __init__(self):
        self.pool, self.wear = Field(pool), Field(Field(_wear, 0.045))       # wear is smooth: tabulated coarsely first
        q, w = self.pool.a, self.wear.a
        self.sag, self.damp = Field(lambda x, y: _sag(x, y, q)), Field(lambda x, y: _damp(x, y, q))
        self.filth, self.drift = Field(lambda x, y: _filth(x, y, w)), Field(lambda x, y: _drift(x, y, q, w))
        self.top = None

    def height(self, x, y):
        """The highest thing underfoot: boards, dirt or water."""
        z = self.top(x, y)
        return np.where(self.pool(x, y) > 0.05, np.maximum(z, WATER), z)

    def settle(self, v):
        """From the boards' vertices: a map of their tops, the gaps filled from beside."""
        step = 0.014
        nx, ny = int((X1 - X0) / step) + 2, int((Y1 - Y0) / step) + 2
        a = np.full((nx, ny), -9.0)
        i = np.clip(np.round((v[:, 0] - X0) / step).astype(int), 0, nx - 1)
        j = np.clip(np.round((v[:, 1] - Y0) / step).astype(int), 0, ny - 1)
        np.maximum.at(a, (i, j), v[:, 2])
        for _ in range(3):
            b = a.copy()
            for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
                b = np.maximum(b, np.where(a < -8, np.roll(a, s, ax), -9.0))
            a = np.where(a < -8, b, a)
        self.top = Field(step=step, a=np.where(a < -8, -0.60, a))


# ---------------------------------------------------------------- materials

def _parts(t, name):
    s = t.n('SeparateXYZ', None, Vector=t.attr(name).outputs['Vector'])
    return s.outputs['X'], s.outputs['Y'], s.outputs['Z']


def _combine(t, x, y, z):
    n = t.n('CombineXYZ')
    for k, val in zip('XYZ', (x, y, z)):
        t.set(n, k, val)
    return n.outputs[0]


def _grain(t, across, along, chance, ring=0.0060):
    """Plain-sawn grain in the space of one board: (late wood 0..1, fibre 0..1, the space itself). Rings are crowded
    in lean years and wide in fat ones, each pales in slowly and ends sharp, and some hardly show."""
    m, a = t.math, lambda *k: t.math('ADD', *k)
    z = m('MULTIPLY', chance, 53.0)
    slow = t.noise(_combine(t, m('MULTIPLY', across, 7.0), m('MULTIPLY', along, 0.85), z), 1.0, 2, 0.5)
    mid = t.noise(_combine(t, m('MULTIPLY', across, 30.0), m('MULTIPLY', along, 3.0), z), 1.0, 3, 0.6)
    q = a(across, a(m('MULTIPLY', slow, 0.150), m('MULTIPLY', mid, 0.014)))
    years = t.noise(_combine(t, m('MULTIPLY', q, 34.0), z, 0.0), 1.0, 3, 0.55)
    fibre = t.noise(_combine(t, m('MULTIPLY', across, 420.0), m('MULTIPLY', along, 7.0), z), 1.0, 5, 0.68)
    phase = a(a(m('DIVIDE', q, ring), m('MULTIPLY', years, 5.5)), m('MULTIPLY', fibre, 0.45))
    part = m('FRACT', phase)
    year = t.n('TexWhiteNoise', {'noise_dimensions': '1D'}, W=a(m('FLOOR', phase), z)).outputs['Value']
    w = m('MULTIPLY', t.ramp(part, 0.22, 0.88), t.ramp(part, 0.90, 1.0, 1.0, 0.0))
    faint = t.ramp(t.noise(_combine(t, m('MULTIPLY', across, 11.0), m('MULTIPLY', along, 2.1), z), 1.0, 4, 0.6), 0.34, 0.62, 0.35, 1.0)
    return m('MULTIPLY', w, m('MULTIPLY', t.ramp(year, 0.0, 1.0, 0.22, 1.0, False), faint)), fibre, _combine(t, across, along, z)


@mats.cached
def boards():
    """The floor. 'mask' is (worn by feet, dirt, wet)."""
    t = mats.Tree('ward_boards')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    across, along, chance = _parts(t, 'fuv')
    wear, filth, wet = _parts(t, 'mask')
    ring, fibre, own = _grain(t, across, along, chance)
    f = t.noise(pos, 26.0, 6, 0.66)
    # bare wood, gone grey: dark late wood standing proud, pale and furry between
    raw = t.mix(ring, (0.150, 0.124, 0.094), (0.052, 0.040, 0.029))
    raw = t.vmath('MULTIPLY', raw, t.ramp(fibre, 0.28, 0.72, 0.50, 1.35))
    raw = t.mix(0.40, raw, t.vmath('MULTIPLY', raw, t.vmath('MULTIPLY', col, (14.0, 14.0, 14.0))))
    # what is left of the brown floor paint
    keep = m('ADD', t.noise(pos, 1.9, 9, 0.70), m('MULTIPLY', m('SUBTRACT', fibre, 0.5), 0.16))
    keep = m('SUBTRACT', m('ADD', keep, 0.02), m('MULTIPLY', wear, 0.30))
    kept = t.ramp(keep, 0.520, 0.532)
    coat = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 6.0, 6, 0.68), 0.3, 0.7, 0.55, 1.3))
    lip = m('MULTIPLY', t.ramp(keep, 0.532, 0.552, 1.0, 0.0), kept)
    coat = t.mix(m('MULTIPLY', lip, 0.35), coat, t.vmath('MULTIPLY', col, (2.1, 2.0, 1.8)))
    base = t.mix(kept, raw, coat)
    # polish from feet: pale, smooth, dirt pressed into the grain
    base = t.mix(m('MULTIPLY', wear, 0.42), base, t.vmath('MULTIPLY', t.mix(ring, (0.185, 0.152, 0.112), (0.070, 0.052, 0.035)),
                                                         t.ramp(fibre, 0.3, 0.7, 0.62, 1.2)))
    check = m('MULTIPLY', t.ramp(t.noise(_combine(t, m('MULTIPLY', across, 95.0), m('MULTIPLY', along, 1.9), m('MULTIPLY', chance, 53.0)),
                                         1.0, 3, 0.5, 0.4), 0.315, 0.345, 1.0, 0.0), t.ramp(t.noise(pos, 2.6, 3), 0.40, 0.55))
    base = t.mix(m('MULTIPLY', check, 0.93), base, (0.004, 0.003, 0.002))
    # rust from the nails, drawn out along the grain (the nails stand on this lattice: floor())
    sep = t.n('SeparateXYZ', None, Vector=pos)
    fx = m('FRACT', m('DIVIDE', m('SUBTRACT', sep.outputs['X'], X0), BOARD))
    dx = m('MULTIPLY', m('SUBTRACT', m('ABSOLUTE', m('SUBTRACT', fx, 0.5)), 0.33), BOARD)
    dy = m('MULTIPLY', m('SUBTRACT', m('FRACT', m('ADD', m('DIVIDE', m('SUBTRACT', sep.outputs['Y'], Y0), JOIST), 0.5)), 0.5), JOIST)
    stain = m('ADD', m('POWER', m('DIVIDE', dx, 0.011), 2.0), m('POWER', m('DIVIDE', dy, 0.050), 2.0))
    stain = m('MULTIPLY', t.ramp(m('ADD', stain, m('MULTIPLY', m('SUBTRACT', f, 0.5), 1.4)), 0.1, 1.0, 1.0, 0.0), 0.72)
    base = t.mix(stain, base, (0.030, 0.014, 0.007))
    # dirt: trodden film, thicker toward the walls, in the lee of every edge
    d = m('ADD', m('ADD', m('MULTIPLY', filth, 0.62), m('MULTIPLY', m('SUBTRACT', t.noise(pos, 3.1, 10, 0.72), 0.5), 1.25)),
          m('MULTIPLY', m('SUBTRACT', fibre, 0.5), -0.25))
    film = t.ramp(d, 0.16, 0.62)
    grit = t.noise(pos, 135.0, 6, 0.74)
    silt = t.vmath('MULTIPLY', t.mix(t.ramp(t.noise(pos, 0.9, 6), 0.42, 0.62), (0.038, 0.030, 0.019), (0.112, 0.100, 0.078)),
                   t.ramp(grit, 0.28, 0.72, 0.32, 1.42))
    base = t.mix(m('MULTIPLY', film, 0.86), base, silt)
    # water: tide lines standing back from it, black inside
    drawn = t.noise(_combine(t, m('MULTIPLY', across, 24.0), m('MULTIPLY', along, 3.2), m('MULTIPLY', chance, 53.0)), 1.0, 6, 0.66)
    tide = m('ADD', wet, m('ADD', m('MULTIPLY', m('SUBTRACT', drawn, 0.5), 0.95), m('MULTIPLY', m('SUBTRACT', chance, 0.5), 0.34)))
    soaked = t.ramp(tide, 0.24, 0.66)
    edge = t.ramp(m('ABSOLUTE', m('SUBTRACT', tide, 0.27)), 0.0, 0.040, 1.0, 0.0)
    base = t.mix(m('MULTIPLY', edge, 0.22), base, (0.150, 0.134, 0.104))
    base = t.vmath('MULTIPLY', base, t.mix(soaked, (1, 1, 1), (0.44, 0.39, 0.32)))
    slime = m('MULTIPLY', t.ramp(t.noise(pos, 7.0, 8, 0.74), 0.50, 0.62), soaked)
    base = t.mix(m('MULTIPLY', slime, 0.55), base, (0.0150, 0.0160, 0.0085))
    rough = m('ADD', t.ramp(kept, 0.0, 1.0, 0.86, 0.46, False), m('MULTIPLY', wear, -0.24))
    rough = m('ADD', rough, m('MULTIPLY', film, 0.30))
    rough = m('MAXIMUM', m('SUBTRACT', rough, m('MULTIPLY', soaked, m('ADD', 0.52, m('MULTIPLY', f, 0.35)))), 0.09)
    h = m('ADD', m('MULTIPLY', ring, 0.55), m('MULTIPLY', fibre, 0.75))
    h = m('ADD', m('MULTIPLY', h, m('SUBTRACT', 1.0, m('MULTIPLY', kept, 0.6))), m('MULTIPLY', kept, 0.42))
    h = m('ADD', h, m('ADD', m('MULTIPLY', check, -2.4), m('MULTIPLY', lip, 0.35)))
    h = m('ADD', h, m('MULTIPLY', m('MULTIPLY', film, grit), 1.6))
    n1 = t.bump(t.noise(pos, 11.0, 4), 0.0035, 0.4)
    t.surface(t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.45, Normal=t.bump(h, 0.0011, 1.0, n1)))
    return t.m


@mats.cached
def scabbed(name='scabbed', keep=0.0):
    """Painted or varnished furniture: the coat in 'col' scabbing off old wood, corners rubbed bare.
    'mask' is (how sharp the corner is, dirt, grease from hands and feathers). keep > 0 leaves more coat."""
    t = mats.Tree('ward_' + name)
    m = t.math
    col = t.attr('col').outputs['Color']
    across, along, chance = _parts(t, 'fuv')
    corner, filth, grease = _parts(t, 'mask')
    ring, fibre, own = _grain(t, across, along, chance, 0.0043)
    f, big = t.noise(own, 48.0, 6, 0.66), t.noise(own, 7.0, 6, 0.66)
    raw = t.mix(ring, (0.118, 0.090, 0.061), (0.040, 0.028, 0.018))
    raw = t.vmath('MULTIPLY', raw, t.ramp(fibre, 0.28, 0.72, 0.50, 1.30))
    keepit = m('ADD', m('ADD', big, m('MULTIPLY', m('SUBTRACT', f, 0.5), 0.34)), m('MULTIPLY', m('SUBTRACT', fibre, 0.5), 0.16))
    keepit = m('SUBTRACT', m('ADD', keepit, 0.055 + keep), m('ADD', m('MULTIPLY', corner, 0.17), m('MULTIPLY', grease, 0.10)))
    kept = t.ramp(keepit, 0.515, 0.523)
    lip = m('MULTIPLY', t.ramp(keepit, 0.523, 0.545, 1.0, 0.0), kept)
    coat = t.vmath('MULTIPLY', col, t.ramp(t.noise(own, 19.0, 6, 0.68), 0.3, 0.7, 0.58, 1.22))
    warped = t.vmath('ADD', own, t.vmath('MULTIPLY', t.noise(own, 40.0, 3), (0.02, 0.02, 0.02)))
    alligator = t.ramp(t.voronoi(t.vmath('MULTIPLY', warped, (1.0, 0.45, 1.0)), 105.0, 'DISTANCE_TO_EDGE'), 0.0, 0.050, 1.0, 0.0)
    alligator = m('MULTIPLY', alligator, m('MULTIPLY', kept, t.ramp(big, 0.44, 0.60)))
    coat = t.mix(m('MULTIPLY', alligator, 0.8), coat, (0.010, 0.007, 0.005))
    coat = t.mix(m('MULTIPLY', lip, 0.4), coat, t.vmath('MULTIPLY', col, (1.9, 1.8, 1.7)))
    base = t.mix(kept, raw, coat)
    check = m('MULTIPLY', t.ramp(t.noise(_combine(t, m('MULTIPLY', across, 130.0), m('MULTIPLY', along, 3.4), m('MULTIPLY', chance, 53.0)),
                                         1.0, 3, 0.5, 0.4), 0.310, 0.340, 1.0, 0.0), t.ramp(t.noise(own, 6.0, 3), 0.42, 0.56))
    base = t.mix(m('MULTIPLY', check, 0.94), base, (0.004, 0.003, 0.002))
    film = t.ramp(m('ADD', m('MULTIPLY', filth, 0.70), m('MULTIPLY', m('SUBTRACT', t.noise(own, 12.0, 8, 0.72), 0.5), 1.1)), 0.10, 0.62)
    base = t.mix(m('MULTIPLY', film, 0.72), base, t.vmath('MULTIPLY', (0.030, 0.023, 0.014), t.ramp(t.noise(own, 260.0, 4), 0.3, 0.7, 0.5, 1.4)))
    base = t.mix(m('MULTIPLY', grease, 0.62), base, (0.020, 0.013, 0.008))
    rough = m('ADD', t.ramp(kept, 0.0, 1.0, 0.82, 0.42, False), m('MULTIPLY', film, 0.26))
    rough = m('SUBTRACT', rough, m('MULTIPLY', grease, 0.34))
    h = m('ADD', m('MULTIPLY', m('ADD', m('MULTIPLY', ring, 0.5), m('MULTIPLY', fibre, 0.7)), t.ramp(kept, 0.0, 1.0, 1.0, 0.35, False)),
          m('MULTIPLY', kept, 0.75))
    h = m('ADD', h, m('ADD', m('MULTIPLY', lip, 0.45), m('ADD', m('MULTIPLY', check, -2.2), m('MULTIPLY', alligator, -0.6))))
    n1 = t.bump(t.noise(own, 26.0, 4), 0.0022, 0.4)
    t.surface(t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.45, Normal=t.bump(h, 0.0009, 1.0, n1)))
    return t.m


@mats.cached
def plaster():
    """Cream gloss on green distemper on plaster. 'peel' as ruin.paintwork; 'mask' is (damp, mould, grease)."""
    t = mats.Tree('ward_plaster')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    damp, mouldy, grease = _parts(t, 'mask')
    f1, f2 = t.noise(pos, 24.0, 6, 0.64), t.noise(pos, 150.0, 4, 0.62)
    p = m('ADD', t.attr('peel').outputs['Fac'], m('ADD', m('MULTIPLY', m('SUBTRACT', f1, 0.5), 0.085),
                                                    m('MULTIPLY', m('SUBTRACT', f2, 0.5), 0.022)))
    chip = m('MULTIPLY', t.ramp(t.noise(pos, 33.0, 5, 0.66), 0.640, 0.648), t.ramp(t.noise(pos, 2.7, 4), 0.40, 0.54))
    gone = m('MAXIMUM', t.ramp(p, -0.002, 0.001), chip)
    p2 = m('ADD', p, m('MULTIPLY', m('SUBTRACT', t.noise(pos, 10.0, 5, 0.6), 0.5), 0.15))
    gone2 = m('MULTIPLY', t.ramp(p2, 0.040, 0.044), gone)
    warped = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 15.0, 3), (0.06, 0.06, 0.06)))
    net = m('MULTIPLY', t.ramp(t.voronoi(warped, 13.0, 'DISTANCE_TO_EDGE'), 0.0, 0.020, 1.0, 0.0), t.ramp(t.noise(pos, 1.9, 4), 0.42, 0.56))
    fine = m('MULTIPLY', t.ramp(t.voronoi(warped, 62.0, 'DISTANCE_TO_EDGE'), 0.0, 0.055, 1.0, 0.0), t.ramp(t.noise(pos, 2.6, 4), 0.46, 0.58))
    crack = m('MULTIPLY', m('MAXIMUM', net, m('MULTIPLY', fine, 0.7)), m('SUBTRACT', 1.0, gone))
    far = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 4.0, 6, 0.6), (0.34, 0.34, 0.34)))
    crack = m('MAXIMUM', crack, t.ramp(t.voronoi(far, 0.95, 'DISTANCE_TO_EDGE'), 0.0, 0.0046, 1.0, 0.0))
    top = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 3.4, 7, 0.66), 0.30, 0.70, 0.60, 1.18))
    top = t.mix(m('MULTIPLY', t.ramp(t.noise(pos, 0.9, 6, 0.6), 0.44, 0.64), 0.62), top, (0.092, 0.080, 0.040))
    lip = m('MULTIPLY', t.ramp(p, -0.013, -0.001), m('SUBTRACT', 1.0, gone))
    top = t.mix(m('MULTIPLY', lip, 0.42), top, t.vmath('MULTIPLY', col, (1.8, 1.75, 1.65)))
    mid = t.vmath('MULTIPLY', (0.074, 0.098, 0.080), t.ramp(t.noise(pos, 18.0, 6, 0.68), 0.28, 0.72, 0.55, 1.35))
    bare = t.vmath('MULTIPLY', (0.205, 0.180, 0.140), t.ramp(t.noise(pos, 60.0, 6, 0.7), 0.28, 0.72, 0.55, 1.28))
    bare = t.mix(t.ramp(t.noise(pos, 2.4, 7, 0.68), 0.44, 0.62), bare, (0.088, 0.062, 0.033))
    base = t.mix(gone2, t.mix(gone, top, mid), bare)
    lee = m('MULTIPLY', t.ramp(p, 0.0, 0.016, 1.0, 0.0), gone)
    base = t.vmath('MULTIPLY', base, t.ramp(lee, 0.0, 1.0, 1.0, 0.34))
    base = t.mix(m('MULTIPLY', crack, 0.92), base, (0.009, 0.007, 0.005))
    tide = m('ADD', t.noise(pos, 0.95, 7, 0.60, 0.35), m('MULTIPLY', damp, 0.17))
    inside = t.ramp(tide, 0.545, 0.575)
    rings = m('MAXIMUM', t.ramp(m('ABSOLUTE', m('SUBTRACT', tide, 0.552)), 0.0, 0.0070, 1.0, 0.0),
              m('MULTIPLY', t.ramp(m('ABSOLUTE', m('SUBTRACT', tide, 0.600)), 0.0, 0.0045, 1.0, 0.0), 0.7))
    base = t.mix(m('MULTIPLY', inside, 0.62), base, t.vmath('MULTIPLY', base, (0.42, 0.29, 0.16)))
    base = t.mix(m('MULTIPLY', rings, 0.62), base, (0.042, 0.025, 0.009))
    run = t.ramp(m('ADD', t.noise(t.vmath('MULTIPLY', pos, (19.0, 19.0, 0.62)), 1.0, 6, 0.62), m('MULTIPLY', damp, 0.055)), 0.52, 0.65)
    run = m('MULTIPLY', run, t.ramp(m('ADD', t.noise(pos, 1.3, 4), m('MULTIPLY', damp, 0.16)), 0.42, 0.62))
    base = t.mix(m('MULTIPLY', run, 0.85), base, (0.019, 0.013, 0.0060))
    colony = m('ADD', t.noise(pos, 2.1, 8, 0.72), m('MULTIPLY', mouldy, 0.36))
    dots = t.ramp(m('ADD', t.noise(pos, 58.0, 5, 0.72), m('MULTIPLY', t.ramp(colony, 0.58, 0.86), 0.26)), 0.57, 0.65)
    mould = m('MULTIPLY', dots, t.ramp(colony, 0.57, 0.67))
    base = t.mix(m('MULTIPLY', mould, 0.95), base, (0.0070, 0.0080, 0.0058))
    rub = m('MULTIPLY', grease, t.ramp(t.noise(t.vmath('MULTIPLY', pos, (9.0, 9.0, 26.0)), 1.0, 6, 0.66), 0.30, 0.62))
    base = t.mix(m('MULTIPLY', rub, 0.80), base, (0.026, 0.019, 0.011))
    wet = m('MAXIMUM', m('MULTIPLY', run, 0.8), m('MULTIPLY', damp, inside))
    rough = m('ADD', m('MULTIPLY', t.ramp(t.noise(pos, 7.0, 5), 0.32, 0.68, 0.36, 0.66), m('SUBTRACT', 1.0, gone)), m('MULTIPLY', gone, 0.92))
    rough = m('MAXIMUM', m('SUBTRACT', rough, m('ADD', m('MULTIPLY', wet, 0.40), m('MULTIPLY', rub, 0.32))), 0.16)
    h = m('ADD', m('MULTIPLY', gone, -0.42), m('MULTIPLY', gone2, -0.34))
    h = m('ADD', h, m('SUBTRACT', m('MULTIPLY', lip, 0.75), m('MULTIPLY', crack, 0.60)))
    h = m('ADD', h, m('MULTIPLY', f2, t.ramp(gone, 0.0, 1.0, 0.10, 0.60, False)))
    n1 = t.bump(t.noise(pos, 9.0, 4, 0.55), 0.0060, 0.35)
    t.surface(t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.45, Normal=t.bump(h, 0.0026, 1.0, n1)))
    return t.m


@mats.cached
def glazed():
    """Wall tile: every tile fired, crazed and dirtied on its own. 'mask' is (dirt, grease, wet); 'fuv' the tile's
    own metres from its middle and its number."""
    t = mats.Tree('ward_glazed')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    filth, grease, wet = _parts(t, 'mask')
    a, b, chance = _parts(t, 'fuv')
    own = _combine(t, a, b, m('MULTIPLY', chance, 41.0))
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(own, 16.0, 5, 0.66), 0.28, 0.72, 0.62, 1.22))
    warped = t.vmath('ADD', own, t.vmath('MULTIPLY', t.noise(own, 34.0, 3), (0.022, 0.022, 0.0)))
    craze = t.ramp(t.voronoi(warped, 96.0, 'DISTANCE_TO_EDGE'), 0.0, 0.040, 1.0, 0.0)
    craze = m('MULTIPLY', craze, t.ramp(m('FRACT', m('MULTIPLY', chance, 7.3)), 0.25, 0.75))
    base = t.mix(m('MULTIPLY', craze, 0.85), base, (0.010, 0.008, 0.005))
    split = t.ramp(m('ABSOLUTE', m('ADD', m('ADD', m('MULTIPLY', a, m('SUBTRACT', m('FRACT', m('MULTIPLY', chance, 13.1)), 0.5)),
                                            m('MULTIPLY', b, 0.8)), m('MULTIPLY', m('SUBTRACT', t.noise(own, 30.0, 4), 0.5), 0.030))),
                   0.0, 0.0011, 1.0, 0.0)
    split = m('MULTIPLY', split, m('GREATER_THAN', m('FRACT', m('MULTIPLY', chance, 29.7)), 0.80))
    base = t.mix(m('MULTIPLY', split, 0.95), base, (0.005, 0.004, 0.003))
    # shells knocked out down to the clay
    sh = t.noise(pos, 23.0, 5, 0.58)
    shell = t.ramp(sh, 0.660, 0.666)
    rim = m('MULTIPLY', t.ramp(sh, 0.645, 0.660), m('SUBTRACT', 1.0, shell))
    base = t.mix(m('MULTIPLY', rim, 0.6), base, (0.010, 0.008, 0.005))
    base = t.mix(shell, base, t.vmath('MULTIPLY', (0.185, 0.128, 0.080), t.ramp(t.noise(pos, 110.0, 5, 0.7), 0.3, 0.7, 0.35, 1.2)))
    # dirt: hugging the joints, running down from above, wiped thin where they lean
    down = t.vmath('MULTIPLY', pos, (26.0, 26.0, 0.70))
    run = m('MULTIPLY', t.ramp(t.noise(down, 1.0, 6, 0.62), 0.49, 0.62), t.ramp(t.noise(pos, 1.5, 5), 0.36, 0.58))
    d = m('ADD', m('MULTIPLY', filth, 0.70), m('MULTIPLY', m('SUBTRACT', t.noise(pos, 3.4, 10, 0.74), 0.5), 1.15))
    film = t.ramp(d, 0.08, 0.60)
    scum = t.vmath('MULTIPLY', (0.036, 0.028, 0.016), t.ramp(t.noise(pos, 130.0, 5, 0.72), 0.3, 0.7, 0.42, 1.3))
    base = t.mix(m('MULTIPLY', film, 0.88), base, scum)
    base = t.mix(m('MULTIPLY', run, 0.82), base, (0.024, 0.0135, 0.006))
    lime = m('MULTIPLY', t.ramp(t.noise(down, 1.4, 5, 0.6), 0.61, 0.70), t.ramp(t.noise(pos, 2.2, 4), 0.48, 0.62))
    base = t.mix(m('MULTIPLY', lime, 0.42), base, (0.170, 0.160, 0.125))
    smear = m('MULTIPLY', grease, t.ramp(t.noise(t.vmath('MULTIPLY', pos, (8.0, 8.0, 30.0)), 1.0, 6, 0.66), 0.26, 0.60))
    base = t.mix(m('MULTIPLY', smear, 0.84), base, (0.021, 0.015, 0.009))
    mouldy = m('MULTIPLY', t.ramp(m('ADD', t.noise(pos, 70.0, 5, 0.72), m('MULTIPLY', wet, 0.13)), 0.60, 0.68), wet)
    base = t.mix(m('MULTIPLY', mouldy, 0.9), base, (0.006, 0.007, 0.005))
    rough = t.ramp(t.noise(own, 22.0, 4, 0.6), 0.32, 0.70, 0.13, 0.36)
    rough = m('ADD', rough, m('ADD', m('MULTIPLY', film, 0.50), m('MULTIPLY', run, 0.20)))
    rough = m('ADD', m('SUBTRACT', rough, m('MULTIPLY', smear, 0.10)), m('MULTIPLY', shell, 0.6))
    h = m('ADD', m('MULTIPLY', shell, -1.6), m('ADD', m('MULTIPLY', craze, -0.18), m('MULTIPLY', split, -0.8)))
    h = m('ADD', h, m('MULTIPLY', m('MULTIPLY', film, t.noise(pos, 190.0, 4, 0.7)), 0.7))
    n1 = t.bump(t.noise(own, 27.0, 3, 0.5), 0.0013, 0.6)
    t.surface(t.principled(Base_Color=base, Roughness=rough, IOR=1.52, Normal=t.bump(h, 0.0011, 1.0, n1)))
    return t.m


@mats.cached
def masonry(name='brick', rough=0.93):
    """Brick, mortar and tile bedding: colour from the mesh, soot, salts and damp over it. 'mask' x is damp."""
    t = mats.Tree('ward_' + name)
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    damp, _, _ = _parts(t, 'mask')
    g, f = t.noise(pos, 48.0, 7, 0.72), t.noise(pos, 170.0, 4, 0.7)
    base = t.vmath('MULTIPLY', col, t.ramp(g, 0.28, 0.72, 0.38, 1.40))
    base = t.mix(m('MULTIPLY', t.ramp(t.noise(pos, 5.0, 7, 0.7), 0.44, 0.64), 0.62), base, (0.018, 0.014, 0.010))
    salts = m('MULTIPLY', t.ramp(t.noise(pos, 7.0, 8, 0.74), 0.57, 0.68), t.ramp(g, 0.35, 0.62))
    base = t.mix(m('MULTIPLY', salts, 0.40), base, (0.215, 0.200, 0.170))
    pits = t.ramp(t.noise(pos, 85.0, 3, 0.6), 0.27, 0.36, 1.0, 0.0)
    base = t.mix(m('MULTIPLY', pits, 0.8), base, (0.006, 0.005, 0.004))
    base = t.vmath('MULTIPLY', base, t.mix(damp, (1, 1, 1), (0.42, 0.38, 0.33)))
    h = m('ADD', m('MULTIPLY', g, 1.0), m('ADD', m('MULTIPLY', f, 0.55), m('MULTIPLY', pits, -0.9)))
    t.surface(t.principled(Base_Color=base, Roughness=t.ramp(damp, 0.0, 1.0, rough, rough * 0.55, False), Specular_IOR_Level=0.35,
                           Normal=t.bump(h, 0.0030, 1.0)))
    return t.m


@mats.cached
def foul_water():
    """Standing water, years of it: clear at the lip, brown further in, skinned over with dust and rot in rafts that
    drift against the edge. 'mask' x is how deep in (0 at the lip)."""
    t = mats.Tree('ward_water')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    deep, _, _ = _parts(t, 'mask')
    warp = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.vmath('SUBTRACT', t.n('TexNoise', None, Vector=pos, Scale=5.0, Detail=5.0).outputs['Color'], (0.5, 0.5, 0.5)), (0.30, 0.30, 0.0)))
    raft = m('ADD', t.noise(warp, 3.4, 9, 0.70), t.ramp(deep, 0.0, 0.40, 0.16, -0.02))
    skin = m('MULTIPLY', t.ramp(raft, 0.53, 0.60), t.ramp(t.noise(pos, 95.0, 5, 0.72), 0.30, 0.56, 0.25, 1.0))
    mud = t.mix(t.ramp(t.noise(warp, 2.2, 6), 0.36, 0.64), (0.030, 0.021, 0.011), (0.064, 0.047, 0.025))
    crust = t.mix(t.ramp(t.noise(pos, 40.0, 6, 0.7), 0.35, 0.65), (0.052, 0.046, 0.027), (0.150, 0.135, 0.098))
    under = t.n('BsdfTransparent', None, Color=(0.62, 0.53, 0.40, 1))
    body = t.n('BsdfDiffuse', None, Color=t.mix(skin, mud, crust))
    mix = t.n('MixShader')
    t.set(mix, '0', m('MAXIMUM', t.ramp(deep, 0.02, 0.55, 0.06, 0.80), m('MULTIPLY', skin, 0.90)))
    t.t.links.new(under.outputs[0], mix.inputs[1])
    t.t.links.new(body.outputs[0], mix.inputs[2])
    gloss = t.n('BsdfGlossy', None, Color=(1, 1, 1, 1), Roughness=t.ramp(skin, 0.0, 0.8, 0.015, 0.42),
                Normal=t.bump(m('ADD', t.noise(pos, 7.0, 3), m('MULTIPLY', skin, 0.8)), 0.0011, 0.5))
    face = t.n('Fresnel', None, IOR=1.33)
    out = t.n('MixShader')
    t.set(out, '0', m('MULTIPLY', face.outputs[0], t.ramp(skin, 0.0, 1.0, 1.0, 0.35)))
    t.t.links.new(mix.outputs[0], out.inputs[1])
    t.t.links.new(gloss.outputs[0], out.inputs[2])
    t.surface(out)
    return t.m


@mats.cached
def earth():
    """Dirt: soot, plaster dust and what feet brought in, dry on the crests and wet where it lies low."""
    t = mats.Tree('ward_earth')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    wet, _, _ = _parts(t, 'mask')
    g, f = t.noise(pos, 62.0, 7, 0.74), t.noise(pos, 210.0, 5, 0.72)
    base = t.vmath('MULTIPLY', col, t.ramp(g, 0.28, 0.72, 0.34, 1.45))
    bits = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', g, (0.01, 0.01, 0.01))), 190.0), 0.16, 0.30, 1.0, 0.0)
    bits = m('MULTIPLY', bits, t.ramp(t.noise(pos, 24.0, 4), 0.50, 0.62))
    base = t.mix(m('MULTIPLY', bits, 0.75), base, (0.175, 0.158, 0.125))
    base = t.vmath('MULTIPLY', base, t.mix(wet, (1, 1, 1), (0.50, 0.45, 0.38)))
    h = m('ADD', m('MULTIPLY', g, 1.3), m('ADD', m('MULTIPLY', f, 0.6), m('MULTIPLY', bits, 0.8)))
    t.surface(t.principled(Base_Color=base, Roughness=t.ramp(wet, 0.0, 1.0, 0.96, 0.34, False), Specular_IOR_Level=0.3,
                           Normal=t.bump(h, 0.0042, 1.0)))
    return t.m


@mats.cached
def pane():
    """Window glass nobody has cleaned: clear in streaks where the rain runs, brown film elsewhere, black in the
    corners. 'fuv' is (metres from the pane's edge, up, a number). Its node 'clock' is film time (set_glass)."""
    t = mats.Tree('ward_pane')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    edge, _, chance = _parts(t, 'fuv')
    clock = t.n('Value')
    clock.name = 'clock'
    clock.outputs[0].default_value = 0.0
    fall = t.vmath('ADD', t.vmath('MULTIPLY', pos, (34.0, 34.0, 2.6)), _combine(t, 0.0, 0.0, m('MULTIPLY', clock.outputs[0], 2.1)))
    drops = t.noise(fall, 1.0, 5, 0.62)
    runs = t.ramp(drops, 0.55, 0.64)
    grime = m('ADD', t.noise(pos, 5.5, 8, 0.72), m('ADD', t.ramp(edge, 0.0, 0.075, 0.20, 0.0), m('MULTIPLY', m('SUBTRACT', chance, 0.5), 0.12)))
    film = t.ramp(grime, 0.42, 0.72, 0.16, 0.94)
    film = m('MULTIPLY', film, m('SUBTRACT', 1.0, m('MULTIPLY', runs, 0.45)))
    n = t.bump(drops, 0.0030, 0.8, t.bump(t.noise(pos, 6.0, 2), 0.004, 0.3))
    fres = t.n('Fresnel', None, IOR=1.48, Normal=n)
    clear = t.n('MixShader')
    t.set(clear, '0', fres.outputs[0])
    t.set(clear, '1', t.n('BsdfTransparent', None, Color=(0.78, 0.84, 0.82, 1)))
    t.set(clear, '2', t.n('BsdfGlossy', None, Color=(0.9, 0.9, 0.9, 1), Roughness=0.04, Normal=n))
    speck = t.ramp(t.noise(pos, 120.0, 5, 0.7), 0.3, 0.7, 0.4, 1.4)
    dirt = t.n('MixShader')
    t.set(dirt, '0', 0.60)
    t.set(dirt, '1', t.n('BsdfDiffuse', None, Color=t.vmath('MULTIPLY', (0.050, 0.043, 0.028), speck)))
    t.set(dirt, '2', t.n('BsdfTransparent', None, Color=t.vmath('MULTIPLY', (0.26, 0.24, 0.16), speck)))
    out = t.n('MixShader')
    t.set(out, '0', film)
    t.t.links.new(clear.outputs[0], out.inputs[1])
    t.t.links.new(dirt.outputs[0], out.inputs[2])
    t.surface(out)
    return t.m


@mats.cached
def storm_sky():
    """What is outside: torn cloud with some light still in it, darker toward the sea."""
    t = mats.Tree('ward_storm')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    clock = t.n('Value')
    clock.name = 'clock'
    clock.outputs[0].default_value = 0.0
    p = t.vmath('ADD', pos, _combine(t, m('MULTIPLY', clock.outputs[0], 0.05), m('MULTIPLY', clock.outputs[0], 0.07), 0.0))
    c = t.noise(t.vmath('MULTIPLY', p, (1.0, 1.0, 1.7)), 0.95, 8, 0.60, 0.6)
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    col = t.mix(t.ramp(c, 0.36, 0.68), (0.050, 0.064, 0.082), (0.46, 0.54, 0.62))
    col = t.vmath('MULTIPLY', col, t.ramp(z, 1.0, 3.2, 0.34, 1.15))
    t.surface(t.n('Emission', None, Color=col, Strength=1.35))
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


@mats.cached
def rag():
    """Rotten cloth: stained, thin enough to glow with the window behind it."""
    t = mats.Tree('ward_rag')
    m = t.math
    a, b, chance = _parts(t, 'fuv')
    own = _combine(t, a, b, m('MULTIPLY', chance, 19.0))
    col = t.attr('col').outputs['Color']
    weave = m('MULTIPLY', m('SINE', m('MULTIPLY', a, 2700.0)), m('SINE', m('MULTIPLY', b, 2700.0)))
    slub = m('ADD', t.noise(t.vmath('MULTIPLY', own, (220.0, 16.0, 1.0)), 1.0, 3), t.noise(t.vmath('MULTIPLY', own, (16.0, 220.0, 1.0)), 1.0, 3))
    base = t.vmath('MULTIPLY', col, t.ramp(slub, 0.75, 1.3, 0.72, 1.18))
    blot = t.ramp(t.noise(own, 6.0, 8, 0.72), 0.44, 0.64)
    base = t.mix(m('MULTIPLY', blot, 0.80), base, t.vmath('MULTIPLY', base, (0.34, 0.25, 0.15)))
    ringed = t.ramp(m('ABSOLUTE', m('SUBTRACT', t.noise(own, 4.6, 5, 0.6, 0.4), 0.56)), 0.0, 0.010, 1.0, 0.0)
    base = t.mix(m('MULTIPLY', ringed, 0.6), base, (0.040, 0.022, 0.009))
    dots = m('MULTIPLY', t.ramp(t.noise(own, 85.0, 5, 0.72), 0.58, 0.66), t.ramp(t.noise(own, 5.0, 4), 0.46, 0.60))
    base = t.mix(m('MULTIPLY', dots, 0.9), base, (0.008, 0.008, 0.006))
    n1 = t.bump(m('ADD', m('MULTIPLY', weave, 0.25), slub), 0.0011, 0.8)
    n2 = t.bump(t.noise(own, 42.0, 5, 0.62, 0.7), 0.0055, 0.6, n1)
    p = t.principled(Base_Color=base, Roughness=0.92, Specular_IOR_Level=0.2, Normal=n2)
    tr = t.n('BsdfTranslucent', None, Color=t.vmath('MULTIPLY', base, (1.3, 1.1, 0.8)), Normal=n2)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.30)
    t.set(mix, '1', p)
    t.set(mix, '2', tr)
    t.surface(mix)
    return t.m


# ---------------------------------------------------------------- one piece of wood

def _section(w, h, r, mid):
    """A rounded rectangle, anticlockwise: (points, how much of a corner each is)."""
    pts, sharp = [], []
    corners = ((1, 1, 0.0), (-1, 1, 0.5), (-1, -1, 1.0), (1, -1, 1.5))
    for i, (sx, sy, a0) in enumerate(corners):
        for k, a in enumerate((0.0, 0.25, 0.5)):
            q = (a0 + a) * math.pi
            pts.append((sx * (w / 2 - r) + r * math.cos(q), sy * (h / 2 - r) + r * math.sin(q)))
            sharp.append((0.75, 1.0, 0.75)[k])
        nx, ny, _ = corners[(i + 1) % 4]
        a_, b_ = np.array(pts[-1]), np.array((nx * (w / 2 - r) + r * math.cos((a0 + 0.5) * math.pi),
                                               ny * (h / 2 - r) + r * math.sin((a0 + 0.5) * math.pi)))
        count = mid if i % 2 == 0 else 1
        for k in range(count):
            q = a_ + (b_ - a_) * (k + 1) / (count + 1)
            pts.append(tuple(q))
            sharp.append(0.0)
    return np.array(pts), np.array(sharp)


def stick(K, rng, path, w, h=None, up=(0, 0, 1), color=(0.12, 0.08, 0.05), step=0.03, radius=None, cup=0.0, mid=3,
          dirt=0.35, grease=0.0, rough=0.0014, taper=None, xf=None):
    """A piece of timber along a path: sawn (rounded corners, dents, splinters gone) or, with a large radius,
    turned. w is across, h is through (toward `up`). xf(points) places it. Returns nothing: adds to K."""
    h = w if h is None else h
    path = np.asarray(path, float)
    length = geo.arclen(path)[-1]
    n = max(4, int(length / step) + 1)
    if len(path) == 2:
        path = path[0] + (path[1] - path[0]) * np.linspace(0, 1, n)[:, None]
    else:
        path = catmull(path, n)
    T, N, S = geo.frames(path, up)
    r = min(w, h) * (0.16 if radius is None else radius)
    sec, sharp = _section(w, h, r, mid)
    scale = np.ones(n) if taper is None else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)
    a, b = sec[:, 0], sec[:, 1] + cup * ((sec[:, 0] / (w / 2)) ** 2 - 0.5)
    v = path[:, None] + S[:, None] * (a * scale[:, None])[..., None] + N[:, None] * (b * scale[:, None])[..., None]
    out = norm(S[:, None] * a[:, None] + N[:, None] * b[:, None] * (w / h))
    luck = rng.random()
    q = v + luck * 40
    dent = (noise(q, 11.0, 3) - 0.5) * rough * 2.2 + (noise(q, 47.0, 4) - 0.5) * rough
    dent = dent - sharp * np.maximum(noise(q, 30.0, 5) - 0.60, 0) * 0.018 * min(1.0, min(w, h) / 0.03)
    v = v + out * dent[..., None]
    m = len(sec)
    ring = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))])
    s = geo.arclen(path)
    fuv = np.empty((n, m, 3))
    fuv[..., 0], fuv[..., 1], fuv[..., 2] = ring + luck, s[:, None] + luck * 7, luck
    mask = np.empty((n, m, 3))
    mask[..., 0], mask[..., 1], mask[..., 2] = sharp, dirt * (0.6 + 0.8 * noise(q, 5.0, 6)), grease
    tone = np.asarray(color, float) * rng.uniform(0.82, 1.18)
    c0, c1 = path[0] - T[0] * r * 0.25, path[-1] + T[-1] * r * 0.25
    verts = np.vstack([v.reshape(-1, 3), c0, c1])
    faces = geo.grid_faces(n, m, True)[:, ::-1]
    k, last = np.arange(m), (n - 1) * m
    tris = np.vstack([np.stack([np.full(m, n * m), k, (k + 1) % m], axis=1),
                      np.stack([np.full(m, n * m + 1), last + (k + 1) % m, last + k], axis=1)])
    ends = np.array([(luck, luck * 7, luck), (luck, s[-1] + luck * 7, luck)])
    if xf is not None:
        verts = xf(verts)
    K.add(verts, faces, tris, color=np.tile(tone, (len(verts), 1)), fuv=np.vstack([fuv.reshape(-1, 3), ends]),
          mask=np.vstack([mask.reshape(-1, 3), [(0.4, dirt, grease)] * 2]))


# ---------------------------------------------------------------- the floor

def _board(K, rng, ground, xc, a, b, broken_a, broken_b, tone):
    length = b - a
    if length < 0.03:
        return
    broken = broken_a or broken_b
    w = BOARD - rng.uniform(0.0022, 0.0075)
    c = np.linspace(-1, 1, 23 if broken else 11)
    c = np.concatenate([[-1.0, -0.965], c[1:-1], [0.965, 1.0]])
    nl = max(5, int(length / 0.030))
    s = np.linspace(0, 1, nl)
    C = np.tile(c, (nl, 1))
    luck = rng.random()
    groove = np.zeros(C.shape)
    if rng.random() < 0.42 and length > 0.3:                    # split along the grain from one end
        c0 = rng.uniform(-0.65, 0.65)
        C = np.delete(C, np.argwhere(np.abs(c - c0) < 0.10).ravel(), axis=1)
        at = int(np.searchsorted(C[0], c0))
        reach = rng.uniform(0.25, 1.1)
        run = np.clip(1 - (s if rng.random() < 0.5 else 1 - s) / reach, 0, 1)
        mid = c0 + (noise(_pair(s * length * 5, np.full(nl, luck * 60)), 1.0, 9) - 0.5) * 0.10
        half = 0.004 + rng.uniform(0.015, 0.060) * run
        C = np.concatenate([C[:, :at], (mid - half)[:, None], mid[:, None], (mid + half)[:, None], C[:, at:]], axis=1)
        groove = np.zeros(C.shape)
        groove[:, at + 1] = -0.016 * smoothstep(0.0, 0.15, run)
    nc = C.shape[1]

    def jag(on):
        if not on:
            return rng.uniform(0.0, 0.003) + 0 * C[0]
        p = _pair(C[0] * 9.0 + luck * 90, 0 * C[0])
        return np.abs(noise(p, 1.0, 3) - 0.45) * 0.34 + rng.random(nc) ** 3 * 0.085 + 0.25 * np.abs(C[0] - rng.uniform(-1, 1)) * 0.10

    ja, jb = jag(broken_a), jag(broken_b)
    span = np.maximum(length - ja - jb, 0.02)
    Y = a + ja + span * s[:, None]
    skew = rng.normal(0, 0.0016)
    X = xc + C * w / 2 + skew * (s - 0.5)[:, None]
    damp = ground.damp(xc, (a + b) / 2)
    cup = rng.uniform(0.0004, 0.0032) + 0.0075 * damp * rng.random()
    z = ground.sag(X, Y) + rng.uniform(-0.0022, 0.0016) * (1 + 2.0 * damp)
    z = z + cup * (C ** 2 - 0.8) + rng.normal(0, 0.0011) * C
    for on, dist in ((rng.random() < 0.22, Y - a), (rng.random() < 0.22, b - Y)):     # an end sprung off its nails
        if on:
            z = z + rng.uniform(0.002, 0.011) * np.exp(-dist / 0.11)
    for on, dist in ((broken_a, Y - a), (broken_b, b - Y)):
        if on:
            fall = rng.uniform(0.0, 0.030) if rng.random() < 0.7 else rng.uniform(0.06, 0.16)
            z = z - fall * np.clip(1 - dist / rng.uniform(0.30, 0.55), 0, 1) ** 2
    z = z + groove - 0.0016 * (np.abs(C) > 0.99) - 0.0009 * np.maximum(noise(_pair(X, Y * 0.3), 90.0, 8) - 0.6, 0)
    P = np.stack([X, Y, z], axis=-1)
    under = P[:, [-1, 0]] - (0, 0, 0.022)
    ring = np.concatenate([P, under], axis=1)
    m = nc + 2
    flat_x = np.concatenate([X, X[:, [-1, 0]]], axis=1)
    fuv = np.stack([flat_x - xc + luck * 3.1, np.concatenate([Y, Y[:, [-1, 0]]], axis=1) + luck * 17, np.full(flat_x.shape, luck)], axis=-1)
    mask = np.stack([ground.wear(ring[..., 0], ring[..., 1]), ground.filth(ring[..., 0], ring[..., 1]),
                     ground.damp(ring[..., 0], ring[..., 1])], axis=-1)
    mask[:, nc:, 1] = 1.0
    ends = np.stack([ring[0].mean(0), ring[-1].mean(0)])
    k, last = np.arange(m), (nl - 1) * m
    tris = np.vstack([np.stack([np.full(m, nl * m), (k + 1) % m, k], axis=1),
                      np.stack([np.full(m, nl * m + 1), last + k, last + (k + 1) % m], axis=1)])
    K.add(np.vstack([ring.reshape(-1, 3), ends]), geo.grid_faces(nl, m, True), tris, color=np.tile(tone, (nl * m + 2, 1)),
          fuv=np.vstack([fuv.reshape(-1, 3), fuv[0, :1], fuv[-1, :1]]), mask=np.vstack([mask.reshape(-1, 3), mask[0, :1], mask[-1, :1]]))
    return P.reshape(-1, 3)


def floor(root, rng):
    """Boards, what is under them, water, nails. Returns the Ground everything else stands on."""
    ground = Ground()
    K, tops = Kit(), []
    for i in range(int(math.ceil((X1 - X0) / BOARD))):
        xc = X0 + (i + 0.5) * BOARD
        if xc > X1 + 0.02:
            break
        y = Y0 - rng.uniform(0.0, 1.6)
        while y < Y1:
            end = Y0 + round((y + rng.uniform(1.3, 3.2) - Y0) / JOIST) * JOIST
            a, b = max(y, Y0), min(end, Y1)
            y = end
            if b - a < 0.05:
                continue
            tone = V(0.050, 0.029, 0.017) * rng.uniform(0.6, 1.5) * (1, rng.uniform(0.92, 1.08), rng.uniform(0.85, 1.15))
            ys = np.arange(a, b, 0.012)
            open_ = hole(np.full(len(ys), xc), ys)
            if not open_.any():
                tops.append(_board(K, rng, ground, xc, a, b, False, False, tone))
                continue
            first, last = ys[open_][0], ys[open_][-1]
            pieces = [(a, first + rng.uniform(-0.16, 0.05), False, True), (last + rng.uniform(-0.05, 0.16), b, True, False)]
            for p0, p1, ba, bb in pieces:
                if p1 - p0 > 0.10:
                    tops.append(_board(K, rng, ground, xc, max(p0, a), min(p1, b), ba, bb, tone))
    K.object('dayroom_boards', boards(), root)
    ground.settle(np.vstack([p for p in tops if p is not None]))
    _under(root, rng, ground)
    _nails(root, rng, ground)
    # the water: only where the boards have sunk under it
    step = 0.03
    x, y = np.arange(X0 + 0.02, X1 - 0.01, step), np.arange(Y0 + 0.02, Y1 - 0.01, step)
    X, Y = np.meshgrid(x, y, indexing='ij')
    keep = (ground.pool(X, Y) > 0.02) & ~hole(X, Y, 1.35)
    cell = keep[:-1, :-1] & keep[1:, 1:] & keep[1:, :-1] & keep[:-1, 1:]
    P = np.stack([X, Y, np.full(X.shape, WATER)], axis=-1).reshape(-1, 3)
    faces = geo.grid_faces(len(x), len(y))[cell.ravel()]
    used, inverse = np.unique(faces, return_inverse=True)
    faces = inverse.reshape(-1, 4)[:, ::-1]
    deep = ground.pool(X, Y).reshape(-1)
    geo.mesh_obj('dayroom_water', P[used], faces, mat=foul_water(), parent=root,
                 attrs={'mask': (np.stack([deep, 0 * deep, 0 * deep], axis=1)[used], 'FLOAT_VECTOR')})
    return ground


def _under(root, rng, ground):
    """What shows through the holes: joists, one of them rotted through, and the dark with rubble in it."""
    W, K = Kit(), Builder()
    v, q = geo.box(((X0 + X1) / 2, (Y0 + Y1) / 2, -0.66), (X1 - X0 + 0.1, Y1 - Y0 + 0.1, 0.02))
    K.add(v, q, color=(0.020, 0.016, 0.011))
    K.object('dayroom_void', ruin.rubbish('void', 0.95), root, smooth=False)
    R = Builder()
    grey = [(0.150, 0.132, 0.100), (0.095, 0.080, 0.056), (0.060, 0.030, 0.020), (0.040, 0.031, 0.021)]
    for k, (cx, cy, rx, ry, seed) in enumerate(HOLES):
        j0, j1 = int((cy - ry * 1.7 - Y0) / JOIST), int((cy + ry * 1.7 - Y0) / JOIST) + 1
        for j in range(j0, j1 + 1):
            y = Y0 + j * JOIST
            tone = V(0.085, 0.062, 0.040) * rng.uniform(0.7, 1.2)
            a, b = max(cx - 1.35, X0), min(cx + 1.35, X1)
            if abs(y - cy) < ry * 0.75 and rng.random() < 0.55:
                snap = cx + rng.uniform(-0.2, 0.2)
                for x0, x1, s in ((a, snap - 0.03, 1), (b, snap + 0.05, -1)):
                    stick(W, rng, [(x0, y, -0.122), ((x0 + x1) / 2, y, -0.126), (x1, y, -0.122 - rng.uniform(0.02, 0.16))], 0.052, 0.155,
                          color=tone, dirt=0.7, rough=0.006, taper=(1, 1, 1, 0.82, 0.35))
            else:
                stick(W, rng, [(a, y, -0.125), (b, y, -0.125)], 0.052, 0.155, color=tone, dirt=0.7, rough=0.004)
        for _ in range(7):                                       # what went through
            x, y = cx + rng.normal(0, rx * 0.4), cy + rng.normal(0, ry * 0.4)
            ang, tip = rng.uniform(0, geo.TAU), rng.uniform(0.05, 0.55)
            d = V(math.cos(ang) * math.cos(tip), math.sin(ang) * math.cos(tip), math.sin(tip)) * rng.uniform(0.16, 0.45)
            p = V(x, y, -0.60 + abs(d[2]) * 0.6)
            stick(W, rng, [p - d, p + d], rng.uniform(0.05, 0.16), 0.021, color=(0.07, 0.045, 0.028), dirt=0.8, rough=0.003)
        ruin.heap(R, rng, (cx, cy), 0.42, 420, grey, big=0.07, ground=-0.65)
    W.object('dayroom_joists', scabbed('joist', -0.2), root)
    R.object('dayroom_void_rubble', ruin.rubbish(), root, smooth=False)


def _nails(root, rng, ground):
    i = np.arange(int((X1 - X0) / BOARD) + 1)
    j = np.arange(1, int((Y1 - Y0) / JOIST) + 1)
    I, J, side = (k.ravel() for k in np.meshgrid(i, j, (0.17, 0.83), indexing='ij'))
    x = X0 + (I + side) * BOARD + rng.normal(0, 0.002, I.size)
    y = Y0 + J * JOIST + rng.normal(0, 0.006, I.size)
    ok = (x < X1 - 0.01) & (y < Y1 - 0.01) & ~hole(x, y, 1.2) & (rng.random(I.size) < 0.90)
    x, y = x[ok], y[ok]
    k = len(x)
    proud = np.where(rng.random(k) < 0.10, rng.uniform(0.002, 0.007, k), rng.uniform(-0.0006, 0.0006, k))
    z = ground.top(x, y) + proud
    th = np.arange(7) * geo.TAU / 7
    r = rng.uniform(0.0030, 0.0044, k)
    ring = np.stack([x[:, None] + r[:, None] * np.cos(th), y[:, None] + r[:, None] * np.sin(th), np.tile(z[:, None], (1, 7))], axis=-1)
    low = ring * 1.0
    low[..., 2] -= 0.010
    P = np.concatenate([ring, low], axis=1)
    base = np.arange(k)[:, None, None] * 14
    a = np.arange(7)
    quads = np.stack([7 + a, 7 + (a + 1) % 7, (a + 1) % 7, a], axis=1)
    tris = np.array([(0, m, m + 1) for m in range(1, 6)])
    geo.mesh_obj('dayroom_nails', P.reshape(-1, 3), (quads[None] + base).reshape(-1, 4), (tris[None] + base).reshape(-1, 3),
                 color=np.tile((0.030, 0.017, 0.011), (k * 14, 1)), mat=mats.iron(), parent=root, smooth=False)


def dirt(root, rng, ground):
    """Dirt lying on the boards in drifts, thick along the walls."""
    step = 0.015
    x, y = np.arange(X0 + 0.004, X1 - 0.002, step), np.arange(Y0 + 0.004, Y1 - 0.002, step)
    X, Y = np.meshgrid(x, y, indexing='ij')
    h = ground.drift(X, Y) + (noise(_pair(X, Y), 38.0, 65) - 0.5) * 0.0055
    Z = ground.sag(X, Y) + np.where(h > 0, h, h * 1.5) - 0.0005
    keep = (h > -0.004) & ~hole(X, Y, 1.25)
    cell = keep[:-1, :-1] | keep[1:, 1:]
    cell &= ~hole((X[:-1, :-1] + step / 2), (Y[:-1, :-1] + step / 2), 1.2)
    P = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    faces = geo.grid_faces(len(x), len(y))[cell.ravel()][:, ::-1]
    pale = smoothstep(0.42, 0.62, fbm(_pair(X, Y), 1.8, 4, 66) + 0.25 * np.exp(-_wall_distance(X, Y) / 0.4))[..., None]
    col = (V(0.040, 0.031, 0.020) * (1 - pale) + V(0.118, 0.103, 0.077) * pale) * (0.7 + 0.6 * noise(_pair(X, Y), 9.0, 67))[..., None]
    wet = ground.damp(X, Y)
    used, inverse = np.unique(faces, return_inverse=True)
    mask = np.stack([wet, 0 * wet, 0 * wet], axis=-1).reshape(-1, 3)
    geo.mesh_obj('dayroom_dirt', P[used], inverse.reshape(-1, 4), color=col.reshape(-1, 3)[used], mat=earth(), parent=root,
                 rest=False, attrs={'mask': (mask[used], 'FLOAT_VECTOR')})
    a = ground.top.a
    X, Y = np.meshgrid(X0 + np.arange(a.shape[0]) * ground.top.step, Y0 + np.arange(a.shape[1]) * ground.top.step, indexing='ij')
    lay = ground.sag(X, Y) + ground.drift(X, Y)
    ground.top.a = np.where(a > -0.3, np.maximum(a, lay), a)


# ---------------------------------------------------------------- the walls

def _plateau(U, Z, falls, seed):
    """Where something has come away on purpose: rough-edged patches, their strengths added."""
    p = _pair(U, Z)
    ragged = (fbm(p, 3.4, 4, seed) - 0.5) * 0.95
    out = np.zeros(p.shape[:-1])
    for f in falls:
        r = np.hypot((p[..., 0] - f[0]) / f[2], (p[..., 1] - f[1]) / f[3])
        out = np.maximum(out, f[4] * smoothstep(1.35, 0.62, r + ragged))
    return out


def _near_window(wall, U, Z, margin=0.0):
    out = np.zeros(np.shape(U), bool)
    for w, c, width in WINDOWS:
        if w == wall:
            out |= (np.abs(U - c) < width / 2 + margin) & (np.abs(Z - WIN_Z) < WIN_H / 2 + margin)
    return out


def _damp_wall(wall, U, Z):
    """Water: down from the ceiling, up from the floor, and out from under every window."""
    p = _pair(U, Z)
    d = 0.95 * smoothstep(HEIGHT - 0.6, HEIGHT, Z) + 0.7 * smoothstep(0.30, 0.0, Z) + 1.5 * (fbm(p, 0.75, 4, 17) - 0.54)
    for w, c, width in WINDOWS:
        if w == wall:
            under = np.exp(-(np.maximum(np.abs(U - c) - width * 0.42, 0) / 0.13) ** 2) * smoothstep(WIN_Z - WIN_H / 2 + 0.05, WIN_Z - WIN_H / 2 - 0.05, Z)
            d = np.maximum(d, under * (0.55 + 0.7 * noise(p, 5.0, 18)))
    return np.clip(d, 0, 1)


def _corner(wall, U):
    a, b = WALLS[wall][3:]
    ends = [np.exp(-np.abs(b - U) / 0.42)]
    ends.append(np.exp(-np.abs(U - a) / 0.42))
    return np.maximum(*ends)


def _grease(wall, U, Z):
    """Where birds have leant, sidled and rocked against the wall."""
    p = _pair(U, Z)
    g = np.zeros(p.shape[:-1])
    spots = dict(far=((11.35, 1.02, 1.05, 0.20), (15.75, 0.80, 0.62, 0.26), (9.3, 1.0, 0.5, 0.2)),
                 north=((8.75, 0.74, 0.66, 0.28), (4.4, 1.05, 0.5, 0.2)), south=((6.0, 1.0, 1.4, 0.22),))[wall]
    for u, z, ru, rz in spots:
        r = np.hypot((p[..., 0] - u) / ru, (p[..., 1] - z) / rz)
        g = np.maximum(g, smoothstep(1.25, 0.35, r + (fbm(p, 3.0, 4, 19) - 0.5) * 0.7))
    return g


def _place(o, u, n, U, Z, off):
    return o + u * U[..., None] + UP * Z[..., None] + n * off[..., None]


_S = np.array((-1.0, -0.90, 0.0, 0.90, 1.0))
_PUV = np.stack(np.meshgrid(_S, _S, indexing='ij'), axis=-1).reshape(-1, 2)
_CROWN = np.minimum.outer(np.array((0.0, 0.86, 1.0, 0.86, 0.0)), np.array((0.0, 0.86, 1.0, 0.86, 0.0))).ravel()
_G = np.arange(25).reshape(5, 5)
_RIM = np.r_[_G[0, :-1], _G[:-1, -1], _G[-1, :0:-1], _G[:0:-1, 0]]


def _pillows(K, frame, mid, half, off, tilt, spin, depth, rise, color, mask):
    """Many pressed or moulded blocks at once (tiles, bricks) on the wall frame (o, u, n)."""
    o, u, n = frame
    k = len(mid)
    local = _PUV[None] * half[:, None]
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    a, b = local[..., 0] * c - local[..., 1] * s, local[..., 0] * s + local[..., 1] * c
    z = off[:, None] + a * tilt[:, :1] + b * tilt[:, 1:] + rise * (_CROWN - 1.0)
    U = np.concatenate([a, a[:, _RIM]], axis=1) + mid[:, :1]
    Z = np.concatenate([b, b[:, _RIM]], axis=1) + mid[:, 1:]
    D = np.concatenate([z, np.broadcast_to((off - depth)[:, None], (k, 16))], axis=1)
    P = _place(o, u, n, U, Z, D)
    back = 25 + np.arange(16)
    faces = np.vstack([geo.grid_faces(5, 5), np.column_stack([_RIM, back, np.roll(back, -1), np.roll(_RIM, -1)])])
    if np.dot(np.cross(u, UP), n) < 0:
        faces = faces[:, ::-1]
    faces = (faces[None] + np.arange(k)[:, None, None] * 41).reshape(-1, 4)
    luck = np.modf(mid[:, 0] * 91.7 + mid[:, 1] * 317.1)[0]
    fuv = np.stack([np.concatenate([a, a[:, _RIM]], 1), np.concatenate([b, b[:, _RIM]], 1), np.tile(luck[:, None], (1, 41))], axis=-1)
    shade = np.concatenate([0.80 + 0.20 * _CROWN, np.full(16, 0.45)])
    K.add(P.reshape(-1, 3), faces, color=(color[:, None] * shade[None, :, None]).reshape(-1, 3), fuv=fuv.reshape(-1, 3),
          mask=np.repeat(mask, 41, axis=0))


def _clip(poly, p, nrm):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        da, db = np.dot(a - p, nrm), np.dot(b - p, nrm)
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            out.append(a + (b - a) * (da / (da - db)))
    return out


def _shard(K, frame, poly, centre, off, tilt, color, mask, thick=0.010, bevel=0.0011, clay=(0.150, 0.105, 0.068)):
    """One broken piece of tile still on the wall (or lying, given a floor frame): glazed face, clay edges."""
    o, u, w, n = frame
    poly = np.asarray(poly)
    m = len(poly)
    c = poly.mean(0)
    inset = poly + norm(c - poly) * bevel * 1.4
    lift = lambda p: off + (p - c) @ tilt
    ring = lambda p, d: o + u * p[:, :1] + w * p[:, 1:] + n * (lift(p) + d)[:, None]
    verts = np.vstack([ring(poly, -thick), ring(poly, -bevel), ring(poly, -bevel), ring(inset, 0.0)])
    k = np.arange(m)
    j = (k + 1) % m
    quads = np.vstack([np.stack([k, j, m + j, m + k], 1), np.stack([2 * m + k, 2 * m + j, 3 * m + j, 3 * m + k], 1)])
    tris = np.array([(3 * m, 3 * m + i, 3 * m + i + 1) for i in range(1, m - 1)])
    if np.dot(np.cross(u, w), n) < 0:
        quads, tris = quads[:, ::-1], tris[:, ::-1]
    luck = float(np.modf(abs(c[0]) * 57.3 + abs(c[1]) * 131.0)[0])
    flat = np.vstack([poly, poly, poly, inset]) - centre
    col = np.vstack([np.tile(clay, (2 * m, 1)), np.tile(color, (2 * m, 1))])
    K.add(verts, quads, tris, color=col, fuv=np.column_stack([flat, np.full(4 * m, luck)]), mask=mask)


TILE = V(0.066, 0.104, 0.082)
TILE_W, TILE_H = 0.152, 0.0762


def _lost(wall, U, Z):
    p = _pair(U, Z)
    k = _plateau(U, Z, LOST[wall], 300 + len(wall)) + (fbm(p, 1.9, 4, 310 + len(wall)) - 0.62) * 0.45
    return k + 0.05 * smoothstep(0.16, 0.0, Z)


def dado(root, rng, wall, coarse=False):
    """Glazed tile to DADO: laid by hand, sunk, blown off its bed, lost in sheets, mended with odd ones."""
    o, u, n, a, b = WALLS[wall]
    frame = (o, u, n)
    whole, pieces = Kit(), Kit()
    mid, half, dark = [], [], []
    nr = int((DADO - 0.152 - 0.050) / TILE_H)
    rows = [(0.0, 0.150, 0.300)] + [(0.152 + r * TILE_H, TILE_H - 0.0045, TILE_W) for r in range(nr)] + [(DADO - 0.050, 0.047, TILE_W)]
    for r, (z, h, w) in enumerate(rows):
        shift = rng.uniform(-0.006, 0.006) + (w / 2 if r % 2 else 0)
        us = np.arange(a - w + shift, b + w, w)
        lo, hi = np.maximum(us + 0.0024, a + 0.001), np.minimum(us + w - 0.0024, b - 0.001)
        ok = hi - lo > 0.018
        lo, hi = lo[ok], hi[ok]
        mid.append(np.stack([(lo + hi) / 2, np.full(len(lo), z + h / 2)], 1))
        half.append(np.stack([(hi - lo) / 2, np.full(len(lo), h / 2)], 1))
        dark.append(np.full(len(lo), r))
    mid, half, row = np.vstack(mid), np.vstack(half), np.concatenate(dark)
    k = len(mid)
    # rows that wander, and patches that have come loose from the bed and bellied out
    mid[:, 1] += (noise(_pair(mid[:, 0] * 0.8, row * 3.7), 1.0, 320) - 0.5) * 0.0060
    mid += rng.normal(0, 0.0007, (k, 2))
    lost = _lost(wall, mid[:, 0], mid[:, 1])
    belly = 0.013 * smoothstep(-0.13, -0.02, lost) * noise(mid, 4.0, 321)
    col = TILE * rng.uniform(0.70, 1.22, (k, 1)) * (0.75 + 0.5 * noise(mid, 1.3, 322))[:, None]
    col = col * np.stack([rng.uniform(0.9, 1.12, k), np.ones(k), rng.uniform(0.88, 1.10, k)], 1)
    odd = rng.random(k) < 0.022 + 0.10 * (noise(mid, 1.1, 323) > 0.80)
    col[odd] = V(0.250, 0.230, 0.165) * rng.uniform(0.6, 1.1, (int(odd.sum()), 1))
    col[row == 0] = V(0.030, 0.021, 0.015) * rng.uniform(0.7, 1.4, (int((row == 0).sum()), 1))
    col[row == len(rows) - 1] = V(0.026, 0.040, 0.032) * rng.uniform(0.7, 1.4, (int((row == len(rows) - 1).sum()), 1))
    filth = np.clip(0.95 * np.exp(-mid[:, 1] / 0.26) + 0.42 * _corner(wall, mid[:, 0]) + 0.9 * (fbm(mid, 1.4, 4, 324) - 0.40) + 0.25 * smoothstep(-0.12, 0.0, lost), 0, 1)
    mask = np.stack([filth, _grease(wall, mid[:, 0], mid[:, 1]), _damp_wall(wall, mid[:, 0], mid[:, 1])], 1)
    gone = lost > 0
    single = rng.random(k) < 0.012
    edge = (lost > -0.045) & ~gone & (rng.random(k) < 0.62)
    cracked = ~gone & ~single & (edge | (rng.random(k) < 0.055))
    keep = ~gone & ~single & ~cracked
    off = 0.0022 + belly + rng.normal(0, 0.0009, k)
    tilt = rng.normal(0, 0.007, (k, 2)) + 0.05 * belly[:, None] / 0.013 * rng.normal(0, 0.5, (k, 2))
    _pillows(whole, frame, mid[keep], half[keep], off[keep], tilt[keep], rng.normal(0, 0.006, int(keep.sum())), 0.012, 0.0024, col[keep], mask[keep])
    wall_frame = (o, u, UP, n)
    for i in np.flatnonzero(cracked):
        c, hw = mid[i], half[i]
        poly = [c + (-hw[0], -hw[1]), c + (hw[0], -hw[1]), c + (hw[0], hw[1]), c + (-hw[0], hw[1])]
        parts = [poly]
        for _ in range(1 + (rng.random() < 0.5)):
            p, ang = c + rng.uniform(-0.45, 0.45, 2) * hw * 2, rng.uniform(0, math.pi)
            nrm = V(math.cos(ang), math.sin(ang))
            parts = [h for q in parts for s in (1, -1) for h in [_clip(q, p + nrm * s * 0.0008, nrm * s)] if len(h) >= 3]
        for q in parts:
            if edge[i] and len(parts) > 1 and rng.random() < 0.45:
                continue                                          # that piece is on the floor
            if np.ptp(np.asarray(q), axis=0).min() < 0.004:
                continue
            _shard(pieces, wall_frame, q, c, off[i] + rng.normal(0, 0.0012), rng.normal(0, 0.020, 2), col[i], mask[i])
    whole.object('dayroom_tiles_%s' % wall, glazed(), root)
    pieces.object('dayroom_tiles_%s_broken' % wall, glazed(), root, smooth=False)
    # the bed they were stuck to: black joints between, the print of each tile where one has gone, brick below
    res = 0.016 if coarse else 0.0085
    x, z = np.linspace(a, b, int((b - a) / res)), np.linspace(0, DADO + 0.004, int(DADO / res))
    U, Z = np.meshgrid(x, z, indexing='ij')
    L = _lost(wall, U, Z) + (fbm(_pair(U, Z), 17.0, 3, 325) - 0.5) * 0.10
    gu, gz = np.gradient(L, x[1] - x[0], z[1] - z[0])
    deep = smoothstep(0.0, 0.010, (L - 0.165) / np.maximum(np.hypot(gu, gz), 0.4))
    joint = np.minimum(np.abs((Z - 0.152) / TILE_H - np.round((Z - 0.152) / TILE_H)) * TILE_H, 0.02)
    comb = 0.5 + 0.5 * np.sin((U * 0.9 + Z * 1.1 + 0.02 * noise(_pair(U, Z), 6.0, 326)) * 560)
    off = -0.0092 + 0.0045 * smoothstep(0.005, 0.001, joint) + 0.0022 * comb * (noise(_pair(U, Z), 3.0, 327) > 0.45) + (fbm(_pair(U, Z), 30.0, 3, 328) - 0.5) * 0.005
    off = np.where(L < -0.02, -0.0040, off) - 0.050 * deep
    col = V(0.115, 0.098, 0.070) * (0.55 + 0.9 * fbm(_pair(U, Z), 6.0, 4, 329))[..., None]
    col = np.where((L < -0.02)[..., None], V(0.012, 0.010, 0.007), col)
    B = Kit()
    faces = geo.grid_faces(len(x), len(z))
    if np.dot(np.cross(u, UP), n) < 0:
        faces = faces[:, ::-1]
    wet = _damp_wall(wall, U, Z)
    B.add(_place(o, u, n, U, Z, off).reshape(-1, 3), faces, color=col.reshape(-1, 3), mask=np.stack([wet, 0 * wet, 0 * wet], -1).reshape(-1, 3))
    B.object('dayroom_bed_%s' % wall, masonry('bedding'), root)


def bricks(root, rng, wall):
    """Real brick behind everything that has come off, laid in lime that is falling out."""
    o, u, n, a, b = WALLS[wall]
    L, H = 0.228, 0.0765
    j, i = np.meshgrid(np.arange(int(HEIGHT / H) + 1), np.arange(-1, int((b - a) / L) + 2), indexing='ij')
    j, i = j.ravel(), i.ravel()
    mid = np.stack([a + (i + 0.5 * (j % 2)) * L + rng.normal(0, 0.003, len(i)), (j + 0.5) * H + rng.normal(0, 0.0014, len(i))], 1)
    open_ = np.zeros(len(mid), bool)
    for du in (-0.09, 0, 0.09):
        for dz in (-0.03, 0.03):
            U, Z = mid[:, 0] + du, mid[:, 1] + dz
            open_ |= np.where(Z < DADO + 0.03, _lost(wall, U, Z) > 0.10, _peel(wall, U, Z) > 0.10)
    open_ &= ~_near_window(wall, mid[:, 0], mid[:, 1], -0.02) & (mid[:, 0] > a - 0.1) & (mid[:, 0] < b + 0.1)
    for cu, cz, ru, rz, _ in LATHS[wall]:
        open_ &= ~(np.hypot((mid[:, 0] - cu) / ru, (mid[:, 1] - cz) / rz) < 1.75)
    keep = open_ & (rng.random(len(mid)) > 0.035)
    mid = mid[keep]
    k = len(mid)
    half = np.tile((L / 2 - 0.0055, H / 2 - 0.0050), (k, 1)) - rng.uniform(0, 0.0025, (k, 2))
    col = V(0.150, 0.052, 0.030) * rng.uniform(0.45, 1.30, (k, 1)) * np.stack([np.ones(k), rng.uniform(0.85, 1.35, k), rng.uniform(0.8, 1.4, k)], 1)
    wet = _damp_wall(wall, mid[:, 0], mid[:, 1])
    K = Kit()
    off = -0.0195 + rng.normal(0, 0.0032, k) - (rng.random(k) < 0.10) * rng.uniform(0.004, 0.016, k)
    _pillows(K, (o, u, n), mid, half, off, rng.normal(0, 0.020, (k, 2)), rng.normal(0, 0.010, k), 0.05, 0.0062, col, np.stack([wet, 0 * wet, 0 * wet], 1))
    K.object('dayroom_brick_%s' % wall, masonry(), root)
    x, z = np.linspace(a, b, int((b - a) / 0.022)), np.linspace(0, HEIGHT, int(HEIGHT / 0.022))
    U, Z = np.meshgrid(x, z, indexing='ij')
    off = -0.0300 + (fbm(_pair(U, Z), 28.0, 3, 340) - 0.5) * 0.012
    M = Kit()
    cu, cz = (U[:-1, :-1] + U[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
    cut = _near_window(wall, cu, cz)
    for x0, z0, ru, rz, seed in LATHS[wall]:
        cut |= np.hypot((cu - x0) / ru, (cz - z0) / rz) < 1.5
    faces = geo.grid_faces(len(x), len(z))[~cut.ravel()]
    if np.dot(np.cross(u, UP), n) < 0:
        faces = faces[:, ::-1]
    M.add(_place(o, u, n, U, Z, off).reshape(-1, 3), faces, color=np.tile((0.105, 0.092, 0.070), (U.size, 1)))
    M.object('dayroom_mortar_%s' % wall, masonry('mortar'), root)
    # nothing gets in from behind
    B = Builder()
    outer = 0.085
    spans = [(a - 0.2, b + 0.2, -0.7, WIN_Z - WIN_H / 2 - 0.02), (a - 0.2, b + 0.2, WIN_Z + WIN_H / 2 + 0.02, HEIGHT + 0.1)]
    edges = [a - 0.2] + [e for w, c, width in sorted(WINDOWS, key=lambda q: q[1]) if w == wall for e in (c - width / 2 - 0.02, c + width / 2 + 0.02)] + [b + 0.2]
    spans += [(p, q, WIN_Z - WIN_H / 2 - 0.02, WIN_Z + WIN_H / 2 + 0.02) for p, q in zip(edges[::2], edges[1::2])]
    for p, q, z0, z1 in spans:
        lo, hi = o + u * p + UP * z0 - n * 0.36, o + u * q + UP * z1 - n * outer
        vv, qq = geo.box((lo + hi) / 2, np.abs(hi - lo))
        B.add(vv, qq, color=(0.02, 0.018, 0.015))
    B.object('dayroom_core_%s' % wall, ruin.rubbish('void', 0.95), root, smooth=False)


def _peel(wall, U, Z):
    p = _pair(U, Z)
    seed = 230 + len(wall)
    m = fbm(p, 1.7, 5, seed, 0.58) + (noise(p, 11.0, seed + 1) - 0.5) * 0.12
    m = m + 0.105 * smoothstep(HEIGHT - 0.55, HEIGHT, Z) + 0.07 * smoothstep(DADO + 0.25, DADO, Z)
    m = m + 0.05 * _damp_wall(wall, U, Z) - 0.565
    lath = [(c, z, ru, rz, 0.50) for c, z, ru, rz, _ in LATHS[wall]]
    return np.maximum(m, -0.12) + _plateau(U, Z, FALLS[wall] + tuple(lath), 240 + len(wall))


def upper(root, rng, wall, paint, res=0.0105):
    """Everything above the tiles: paint, distemper and plaster with real thickness, and the paint hanging off it."""
    o, u, n, a, b = WALLS[wall]
    x, z = np.linspace(a, b, int((b - a) / res)), np.linspace(DADO, HEIGHT, int((HEIGHT - DADO) / res))
    U, Z = np.meshgrid(x, z, indexing='ij')
    p2 = _pair(U, Z)
    peel = _peel(wall, U, Z)
    gu, gz = np.gradient(peel, x[1] - x[0], z[1] - z[0])
    steep = np.hypot(gu, gz)
    crumb = peel + (fbm(p2, 22.0, 3, 251) - 0.5) * 0.030
    metres = (crumb - 0.137) / np.maximum(steep, 0.5)
    lost = smoothstep(0.0, 0.009, metres)
    blown = np.exp(-((peel - 0.075) / 0.045) ** 2) * smoothstep(0.35, 0.65, noise(p2, 2.6, 252))
    off = 0.0018 * smoothstep(0.004, -0.004, peel) + 0.0090 * blown + (fbm(p2, 16.0, 3, 253) - 0.5) * 0.0032 + (noise(p2, 1.6, 254) - 0.5) * 0.0070
    off = off - 0.056 * lost
    P = _place(o, u, n, U, Z, off)
    faces = geo.grid_faces(len(x), len(z))
    if np.dot(np.cross(u, UP), n) < 0:
        faces = faces[:, ::-1]
    cu, cz = (U[:-1, :-1] + U[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
    cut = _near_window(wall, cu, cz)
    for x0, z0, ru, rz, seed in LATHS[wall]:
        near = np.hypot((cu - x0) / ru, (cz - z0) / rz) < 1.9
        cut |= near & (lost[:-1, :-1] > 0.9) & (lost[1:, 1:] > 0.9)
    damp = _damp_wall(wall, U, Z)
    mouldy = np.clip(0.95 * _corner(wall, U) + 0.55 * damp + 0.8 * smoothstep(HEIGHT - 0.5, HEIGHT, Z) - 0.15, 0, 1)
    mask = np.stack([damp, mouldy, _grease(wall, U, Z)], -1)
    geo.mesh_obj('dayroom_upper_%s' % wall, P.reshape(-1, 3), faces[~cut.ravel()], color=np.tile(paint, (U.size, 1)), mat=plaster(),
                 parent=root, rest=False, attrs={'peel': (np.minimum(peel, 0.110).ravel(), 'FLOAT'), 'mask': (mask.reshape(-1, 3), 'FLOAT_VECTOR')})
    # curls at every edge, and here and there a whole sheet letting go
    near = np.argwhere((peel > -0.016) & (peel < 0.002) & (steep > 0.12) & ~_near_window(wall, U, Z, 0.02))
    F = Builder()
    count = min(int(120 * (b - a) * (HEIGHT - DADO)), len(near))
    i, j = near[rng.choice(len(near), count, replace=False)].T
    ruin.curls(F, rng, P[i, j], u, UP, n, gu[i, j], gz[i, j], np.asarray(paint, float))
    pick = near[rng.choice(len(near), min(150, len(near)), replace=False)]
    for i, j in pick[gz[pick[:, 0], pick[:, 1]] < -0.10][:46]:       # paint above, bare wall below: it hangs down and out
        sheet(F, rng, o, u, n, U[i, j], Z[i, j], rng.uniform(0.05, 0.22), rng.uniform(0.05, 0.26), paint, 0.004)
    F.object('dayroom_flakes_%s' % wall, ruin.flake(), root)
    for k, (c, z0, ru, rz, seed) in enumerate(LATHS[wall]):
        ruin.lath(root, rng, 'dayroom_lath_%s%d' % (wall, k), o, u, UP, n, (c, z0), (ru, rz), ruin.ragged((c, z0), (ru, rz), seed), wires=2)


def carve(cols, faces, f):
    """Cut a grid along f = 0 and keep f < 0, so that a tear has a torn edge and not the grid's. cols: per-vertex
    arrays (n, k). Returns them with the new vertices added, and triangles."""
    tris = np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]])
    f = np.asarray(f, float).ravel()
    inside = f[tris] < 0
    count = inside.sum(1)
    out, more, at = [tris[count == 3]], [], len(f)

    def between(a, b):
        nonlocal at
        k = (f[a] / (f[a] - f[b]))[:, None]
        more.append((a, b, k))
        at += len(a)
        return np.arange(at - len(a), at)

    def turned_to(pick, which):
        t, k = tris[pick], which(inside[pick], axis=1)
        return [t[np.arange(len(t)), (k + j) % 3] for j in range(3)]
    if (count == 1).any():
        a, b, c = turned_to(count == 1, np.argmax)
        out.append(np.stack([a, between(a, b), between(a, c)], 1))
    if (count == 2).any():
        a, b, c = turned_to(count == 2, np.argmin)
        ba, ca = between(b, a), between(c, a)
        out += [np.stack([b, c, ca], 1), np.stack([b, ca, ba], 1)]
    cols = [np.concatenate([c] + [c[a] * (1 - k) + c[b] * k for a, b, k in more]) for c in cols]
    return cols, np.concatenate(out)


def sheet(F, rng, o, u, n, at_u, at_z, width, length, paint, off=0.004, curl=None, lean=0.0):
    """A skin of paint still held along its top edge, the rest hanging away from the wall and rolling up."""
    ns, nw = max(8, int(length / 0.008)), max(6, int(width / 0.008))
    s, w = np.linspace(0, 1, ns), np.linspace(-0.5, 0.5, nw)
    curl = rng.uniform(1.2, 4.2) if curl is None else curl
    seed = int(rng.integers(1e6))
    S, W = np.meshgrid(s, w, indexing='ij')
    ang = 0.10 + curl * S ** 2.2 + (noise(_pair(W * width * 9, S * length * 5), 1.0, seed % 997) - 0.5) * 0.7 * S
    ds = length / (ns - 1)
    down = np.vstack([np.zeros((1, nw)), np.cumsum(np.cos(ang[:-1]) * ds, axis=0)])
    out = np.vstack([np.zeros((1, nw)), np.cumsum(np.sin(ang[:-1]) * ds, axis=0)])
    edge = 1 - 0.45 * S ** 1.5 * noise(_pair(S * 3.0, 0 * S), 1.0, seed % 991)
    side = W * width * edge + (noise(_pair(S * length * 26, np.sign(W) * 9.0), 1.0, seed % 983) - 0.5) * 0.030 * np.abs(W) * 2 + lean * S * length
    out = out + 0.018 * (noise(_pair(W * width * 14, S * length * 3), 1.0, seed % 977) - 0.5) * S
    P = o + u * (at_u + side)[..., None] + UP * (at_z + 0.006 - down)[..., None] + n * (off + out)[..., None]
    faces = geo.grid_faces(ns, nw)
    q = _pair(W * width, S * length)
    nib = fbm(q, 26.0, 4, seed % 967) - 0.5
    tears = np.maximum(fbm(q, 6.5, 4, seed % 971) + 0.13 * S + 0.25 * nib - 0.70,                    # holes
                       np.maximum(np.abs(W) - 0.47 + 0.16 * S * noise(q, 5.0, seed % 953) + 0.10 * nib,  # edges
                                  S - 0.97 + 0.22 * noise(q * (1, 0), 9.0, seed % 947) + 0.10 * nib))
    if np.dot(np.cross(-UP, u), n) < 0:
        faces = faces[:, ::-1]
    tone = np.asarray(paint) * rng.uniform(0.6, 1.05) * (0.7 + 0.6 * noise(P, 14.0, 5))[..., None]
    (P, tone), tris = carve([P.reshape(-1, 3), tone.reshape(-1, 3)], faces, tears)
    F.add(P, tris=tris, color=tone)


# ---------------------------------------------------------------- windows

def _cloth(K, rng, top, width, drop, along, n, color, folds=6, seed=0, thin=0.0):
    """A rag of curtain hung from `top` (a point), falling `drop`, torn from below."""
    nu, nv = max(10, int(width / 0.010)), max(12, int(drop / 0.013))
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, nu), np.linspace(0, 1, nv), indexing='ij')
    gather = 1 - 0.28 * v * thin + 0.55 * thin * (noise(_pair(0 * u, v * 2.2), 1.0, seed + 8) - 0.5) * v
    fold = np.sin(u * math.pi * folds + 2.0 * noise(_pair(u * 3, v * 1.5), 1.0, seed) + seed) * (0.020 + 0.016 * v)
    fold = fold + (fbm(_pair(u * width * 7, v * drop * 3), 1.0, 3, seed + 1) - 0.5) * 0.05
    sway = (noise(_pair(u * 2, v * 2), 1.0, seed + 2) - 0.5) * 0.10 * v
    P = np.asarray(top) + along * (u * width * gather + sway)[..., None] - UP * (v * drop + 0.012 * np.abs(np.sin(u * math.pi * 5)) * (1 - v))[..., None] + n * fold[..., None]
    q = _pair(u * width, v * drop)
    fray = fbm(q * (3.0, 1.0), 14.0, 4, seed + 6) - 0.5
    rot = fbm(q * (5.0, 1.5), 1.0, 5, seed + 3) + 0.10 * v - 0.62 + 0.10 * fray
    hem = v - 0.35 - 0.95 * fbm(q * (9.0, 0), 1.0, 4, seed + 4) + 0.30 * fray
    side = np.abs(u) - 0.5 + (0.02 + 0.62 * v * thin) * fbm(_pair(np.sign(u) * 3.0, v * drop * 4.5), 1.0, 4, seed + 7) + 0.10 * fray
    gone = np.maximum(rot, np.maximum(hem, side))
    fuv = np.stack([u * width, v * drop, np.full(u.shape, (seed * 0.137) % 1)], -1)
    tone = np.asarray(color) * (0.55 + 0.8 * fbm(P, 3.0, 4, seed + 5))[..., None]
    (P, tone, fuv), tris = carve([a.reshape(-1, 3) for a in (P, tone, fuv)], geo.grid_faces(nu, nv), gone)
    K.add(P, tris=tris, color=tone, fuv=fuv)


def window(root, rng, index, wall, centre, width):
    """Barred sash in a deep reveal: rotten wood, filthy panes, some cracked and some gone, weather outside."""
    o, u, n, _, _ = WALLS[wall]
    u0, u1, z0, z1 = centre - width / 2, centre + width / 2, WIN_Z - WIN_H / 2, WIN_Z + WIN_H / 2
    P = lambda a, z, d: o + u * a - n * d + UP * z                  # d > 0 goes into the wall
    R = Kit()
    # the reveal: four plastered cheeks and a stone sill worn hollow
    res = 0.016
    for (a0, zz0, a1, zz1, face) in ((u0, z0, u0, z1, u), (u1, z1, u1, z0, -u), (u0, z1, u1, z1, -UP), (u1, z0, u0, z0, UP)):
        k = max(6, int(math.hypot(a1 - a0, zz1 - zz0) / res))
        s, d = np.meshgrid(np.linspace(0, 1, k), np.linspace(-0.004, 0.27, 18), indexing='ij')
        Q = P(0, 0, 0) + u * (a0 + (a1 - a0) * s)[..., None] + UP * (zz0 + (zz1 - zz0) * s)[..., None] - n * d[..., None]
        Q = Q + face * ((fbm(Q, 9.0, 4, 401 + index) - 0.62) * 0.022)[..., None]
        fc = geo.grid_faces(k, 18)
        q = Q.reshape(-1, 3)
        if np.dot(np.cross(q[fc[0, 1]] - q[fc[0, 0]], q[fc[0, 3]] - q[fc[0, 0]]), face) < 0:
            fc = fc[:, ::-1]
        R.add(q, fc, color=V(0.170, 0.150, 0.108) * (0.45 + 0.9 * fbm(q, 5.0, 4, 402))[:, None], mask=(0.55, 0, 0))
    R.object('dayroom_window%d_reveal' % index, masonry('reveal'), root)
    S = Kit()
    stick(S, rng, [P(u0 - 0.10, z0 - 0.026, 0.045), P(u1 + 0.10, z0 - 0.026, 0.045)], 0.215, 0.055, color=(0.13, 0.12, 0.095), radius=0.22, dirt=0.75, rough=0.004, mid=7)
    S.object('dayroom_window%d_sill' % index, masonry('sill'), root)
    W, G = Kit(), Kit()
    paint = V(0.200, 0.190, 0.140)
    up = -n
    cols, bars_z = (u0 + 0.022, centre, u1 - 0.022), [z0 + 0.03, z0 + WIN_H / 3, z0 + 2 * WIN_H / 3, z1 - 0.03]
    for a, w in zip(cols, (0.046, 0.034, 0.046)):
        stick(W, rng, [P(a, z0, 0.165), P(a, z1, 0.165)], w, 0.038, up=up, color=paint, dirt=0.6)
    for z, w in zip(bars_z, (0.056, 0.026, 0.026, 0.050)):
        stick(W, rng, [P(u0, z, 0.165), P(u1, z, 0.165)], w, 0.036, up=up, color=paint, dirt=0.7)
    W.object('dayroom_window%d_sash' % index, scabbed(), root)
    glass_frame = (o - n * 0.166, u, UP, n)
    for c, (pa, pb) in enumerate(((u0 + 0.045, centre - 0.017), (centre + 0.017, u1 - 0.045))):
        for r in range(3):
            za, zb = bars_z[r] + 0.014, bars_z[r + 1] - 0.012
            rect = [V(pa, za), V(pb, za), V(pb, zb), V(pa, zb)]
            mid = V((pa + pb) / 2, (za + zb) / 2)
            parts, luck = [rect], rng.random()
            fate = rng.random()
            if fate < 0.62:                                       # cracked from where something hit it
                hit = mid + rng.uniform(-0.3, 0.3, 2) * (pb - pa, zb - za)
                for ang in np.sort(rng.uniform(0, math.pi, rng.integers(2, 5))):
                    nrm = V(math.cos(ang), math.sin(ang))
                    parts = [h for q in parts for s in (1, -1) for h in [_clip(q, hit + nrm * s * 0.0009, nrm * s)] if len(h) >= 3]
            for q in parts:
                q = np.asarray(q)
                if fate < 0.40 and rng.random() < 0.45:           # knocked out: the weather comes in here
                    continue
                tilt = rng.normal(0, 0.006, 2) if len(parts) > 1 else (0, 0)
                m = len(q)
                off = (q - mid) @ np.asarray(tilt)
                # a fan about the middle, so the distance from the pane's edge can be written on it
                pts = np.vstack([q, q.mean(0)])
                d = np.minimum(np.minimum(pts[:, 0] - pa, pb - pts[:, 0]), np.minimum(pts[:, 1] - za, zb - pts[:, 1]))
                world = glass_frame[0] + u * pts[:, :1] + UP * pts[:, 1:] + n * np.append(off, off.mean())[:, None]
                G.add(world, tris=[(m, i, (i + 1) % m) for i in range(m)], fuv=np.column_stack([d, pts[:, 1], np.full(m + 1, luck)]))
    G.object('dayroom_window%d_glass' % index, pane(), root, smooth=False)
    # the bars: thick with rust, one of them worked loose and bent by somebody
    I = Builder()
    bars = np.linspace(u0 + 0.07, u1 - 0.07, 6)
    for k, a in enumerate(bars):
        bend = 0.075 if k == (2 + index) % 6 and index % 2 else rng.normal(0, 0.006)
        path = catmull([P(a, z0 - 0.02, 0.040), P(a + bend, WIN_Z - 0.1, 0.035 - abs(bend) * 0.4), P(a, z1 + 0.02, 0.040)], 46)
        r = 0.0115 + 0.0035 * (noise(path, 38.0, 7) - 0.4)
        v, q, t = geo.tube(path, r, 14, up=(0, 1, 0) if wall == 'far' else (1, 0, 0))
        I.add(v, q, t, color=(0.030, 0.028, 0.023))
    for z in (z0 + 0.20, z1 - 0.20):
        a, b = P(u0 - 0.03, z, 0.052), P(u1 + 0.03, z, 0.052)
        v, q = geo.box((a + b) / 2, np.abs(b - a) + np.abs(n) * 0.010 + UP * 0.034)
        I.add(v, q, color=(0.030, 0.028, 0.023))
    I.object('dayroom_window%d_bars' % index, mats.rust(), root)
    # outside
    B = Builder()
    half, d = 2.6, 1.15
    c = [P(centre - half, WIN_Z - 1.7, d), P(centre + half, WIN_Z - 1.7, d), P(centre + half, WIN_Z + 1.9, d), P(centre - half, WIN_Z + 1.9, d)]
    B.add(np.array(c), [(0, 1, 2, 3)])
    sky = B.object('dayroom_window%d_storm' % index, storm_sky(), root, smooth=False)
    sky.visible_shadow = sky.visible_diffuse = False
    # what is left of the curtains
    C, H = Kit(), Builder()
    rail = catmull([P(u0 - 0.12, z1 + 0.10, -0.085), P(centre - 0.1, z1 + 0.10 - 0.02 * (index % 2), -0.085), P(u1 + 0.12, z1 + (0.10 if index % 2 else -0.16), -0.085)], 40)
    v, q, t = geo.tube(rail, 0.0075, 10)
    H.add(v, q, t, color=(0.05, 0.045, 0.035))
    H.object('dayroom_window%d_rail' % index, mats.rust(), root)
    rags = ((0.05, 0.30, 1.72), (0.93, 0.22, 1.25)) if index % 2 == 0 else ((0.04, 0.20, 1.15), (0.82, 0.36, 1.90))
    for k, (at, w, drop) in enumerate(rags):
        top = rail[int(at * 39)] + n * 0.004
        _cloth(C, rng, top, w, drop, u, n, (0.170, 0.150, 0.098), folds=int(w * 26), seed=430 + index * 7 + k, thin=1.0)
    C.object('dayroom_window%d_rags' % index, rag(), root)


def branches(root, rng, index, wall, centre):
    """A dead tree against a window: it moves (set_ward) and so do its shadows."""
    o, u, n, _, _ = WALLS[wall]
    base = o + u * (centre + 0.95) - n * 0.75 + UP * 0.2
    pivot = geo.empty('dayroom_tree%d' % index, root)
    pivot.location, pivot['kind'], pivot['index'] = tuple(base), 'tree', index
    B = Builder()

    def grow(p, d, length, r, depth):
        pts, q = [p], p
        for _ in range(5):
            d = norm(d + rng.normal(0, 0.17, 3) * (np.abs(u) + UP + 0.25 * np.abs(n)))
            q = q + d * length / 5
            pts.append(q)
        path = catmull(pts, 14)
        v, f, t = geo.tube(path, np.linspace(r, r * 0.55, 14), 6)
        B.add(v, f, t, color=(0.012, 0.010, 0.008))
        if depth:
            for _ in range(rng.integers(2, 5)):
                k = rng.integers(4, 14)
                turn = norm(d + rng.normal(0, 0.75, 3) * (np.abs(u) + UP + 0.2 * np.abs(n)))
                grow(path[k], turn, length * rng.uniform(0.45, 0.75), r * 0.5 * rng.uniform(0.7, 1.1), depth - 1)

    grow(V(0, 0, 0), norm(UP * 1.0 - u * 0.42), 2.2, 0.030, 3)
    B.object('dayroom_tree%d_wood' % index, ruin.rubbish('bark', 0.8), pivot)


# ---------------------------------------------------------------- what has fallen

def flat_shards(K, rng, at, size, color, thick=0.010, tilt=0.16, clay=(0.150, 0.105, 0.068), mask=(0.55, 0, 0)):
    """Broken tile lying about: glaze one side, clay the other, no two the same."""
    for p, s in zip(at, size):
        m = rng.integers(4, 7)
        ang = np.sort((np.arange(m) + rng.uniform(-0.32, 0.32, m)) * geo.TAU / m)
        poly = np.stack([np.cos(ang), np.sin(ang)], 1) * (s * rng.uniform(0.55, 1.15, m))[:, None] * (1.0, rng.uniform(0.55, 1.0))
        a = rng.uniform(0, geo.TAU)
        u, w = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        flip = rng.random() < 0.33
        tone = np.asarray(clay) * rng.uniform(0.7, 1.3) if flip else color[rng.integers(len(color))] * rng.uniform(0.7, 1.25)
        _shard(K, (np.asarray(p, float), u, w, UP), poly, V(0, 0), thick * 0.9, rng.normal(0, tilt, 2), tone, mask, thick=thick)


def fallen(root, rng, ground):
    """Under every place where the wall has let go: brick, plaster, tile, lath and dust; paint and grit all over."""
    R, T, W, S = Builder(), Kit(), Kit(), Builder()
    plaster_ = [(0.200, 0.180, 0.140), (0.150, 0.130, 0.098), (0.105, 0.088, 0.062), (0.215, 0.205, 0.160)]
    brick = [(0.125, 0.045, 0.027), (0.085, 0.032, 0.021), (0.150, 0.130, 0.098)]
    glazes = [TILE * 0.9, TILE * 1.2, TILE * 0.7, V(0.020, 0.030, 0.024)]

    def foot(wall, c, depth):
        if wall == 'far':
            return X1 - depth, c
        return c, (Y1 - depth if wall == 'north' else Y0 + depth)

    for wall, falls in LOST.items():
        for c, z, ru, rz, s in falls:
            cx, cy = foot(wall, c, 0.20)
            deep = s > 0.3
            k = int(300 * ru * rz / 0.25)
            squash = 0.42 if wall != 'far' else 2.4
            spread = 0.24 * (1.6 if wall != 'far' else 0.7)
            base = float(ground.sag(cx, cy)) - 0.001
            ruin.heap(R, rng, (cx, cy), spread, k, plaster_ + (brick if deep else []), big=0.034, ground=base, squash=squash)
            along = rng.normal(0, ru * 0.75, int(70 * ru)) + c
            depth = np.abs(rng.normal(0, 0.20, len(along))) + 0.03
            x, y = foot(wall, along, depth)
            ok = (np.asarray(x) > X0) & (np.asarray(x) < X1 - 0.02) & (np.asarray(y) > Y0 + 0.02) & (np.asarray(y) < Y1 - 0.02) & ~hole(x, y, 1.1)
            x, y = np.asarray(x)[ok], np.asarray(y)[ok]
            size = np.where(rng.random(len(x)) < 0.45, rng.uniform(0.034, 0.066, len(x)), rng.uniform(0.010, 0.030, len(x)))
            flat_shards(T, rng, np.stack([x, y, ground.height(x, y) + rng.uniform(0, 0.012, len(x))], 1), size, glazes)
    for wall, falls in FALLS.items():
        for c, z, ru, rz, s in falls:
            cx, cy = foot(wall, c, 0.26)
            ruin.heap(R, rng, (cx, cy), 0.30, int(420 * ru), plaster_, big=0.040, ground=float(ground.sag(cx, cy)), squash=1.0 if wall != 'far' else 1.6)
    # whole and half bricks, and laths, where the wall is open
    for cx, cy, count in ((9.42, 14.75, 7), (9.45, 12.2, 5), (4.95, 16.62, 5), (7.2, 16.7, 4), (8.6, 8.1, 5)):
        for _ in range(count):
            x, y = cx + rng.normal(0, 0.17), cy + rng.normal(0, 0.19)
            x, y = min(x, X1 - 0.12), min(y, Y1 - 0.12)
            if hole(np.array(x), np.array(y), 1.15):
                continue
            a, tip = rng.uniform(0, geo.TAU), rng.normal(0, 0.16)
            d = V(math.cos(a) * math.cos(tip), math.sin(a) * math.cos(tip), math.sin(tip)) * (0.110 if rng.random() < 0.55 else rng.uniform(0.04, 0.08))
            p = V(x, y, float(ground.height(x, y)) + 0.030 + abs(d[2]))
            stick(W, rng, [p - d, p + d], 0.105, 0.066, up=(rng.normal(0, 0.12), 0, 1), color=V(0.135, 0.048, 0.029) * rng.uniform(0.6, 1.25), radius=0.12,
                  rough=0.005, mid=4, step=0.02)
    W.object('dayroom_fallen_bricks', masonry(), root)
    L = Kit()
    for cx, cy, count in ((7.4, 16.55, 14), (9.35, 14.6, 6), (5.0, 16.55, 6)):
        for _ in range(count):
            x, y = cx + rng.normal(0, 0.24), min(cy + rng.normal(0, 0.18), Y1 - 0.06)
            a = rng.uniform(0, geo.TAU)
            d = V(math.cos(a), math.sin(a), 0) * rng.uniform(0.06, 0.24)
            z = float(ground.height(min(x, X1 - 0.05), y))
            stick(L, rng, [V(x, y, z + rng.uniform(0.006, 0.02)) - d, V(x, y, z + rng.uniform(0.006, 0.06)) + d], 0.026, 0.006,
                  color=(0.10, 0.072, 0.045), dirt=0.6, step=0.04, rough=0.0008)
    L.object('dayroom_fallen_lath', scabbed('lath', -0.25), root)
    # grit and curls of paint everywhere, thickest by the walls
    k = 5200
    x, y = rng.uniform(X0 + 0.05, X1 - 0.02, k), rng.uniform(Y0 + 0.02, Y1 - 0.02, k)
    want = np.clip(1.1 * np.exp(-_wall_distance(x, y) / 0.55) + 0.30, 0, 1) * (1 - 0.72 * ground.wear(x, y))
    ok = (rng.random(k) < want) & ~hole(x, y, 1.1)
    x, y = x[ok], y[ok]
    size = np.clip(0.0030 * (1 + rng.pareto(2.4, len(x))), 0.002, 0.020)
    ruin.shards(R, rng, np.stack([x, y, ground.height(x, y) - 0.0004], 1), size, np.asarray(plaster_ + [(0.03, 0.024, 0.017)] * 2)[rng.integers(0, 6, len(x))],
                rng.uniform(0.2, 0.7, len(x)))
    R.object('dayroom_rubble', ruin.rubbish(), root, smooth=False)
    T.object('dayroom_fallen_tiles', glazed(), root, smooth=False)
    k = 3000
    x, y = rng.uniform(X0 + 0.05, X1 - 0.03, k), rng.uniform(Y0 + 0.03, Y1 - 0.03, k)
    want = np.clip(1.25 * np.exp(-_wall_distance(x, y) / 0.42) + 0.13, 0, 1) * (1 - 0.7 * ground.wear(x, y))
    ok = (rng.random(k) < want) & ~hole(x, y, 1.05)
    x, y = x[ok], y[ok]
    paints = np.where(rng.random((len(x), 1)) < 0.72, V(0.215, 0.212, 0.150), V(0.085, 0.108, 0.088))
    ruin.scraps(S, rng, np.stack([x, y, ground.height(x, y) + 0.0006], 1), paints, (0.010, 0.060))
    S.object('dayroom_paint_scraps', ruin.flake(), root)


def set_ward(root, t):
    """What moves with film time: rain on the glass, cloud behind it, the trees."""
    import bpy
    for name in ('ward_pane', 'ward_storm'):
        m = bpy.data.materials.get(name)
        if m:
            m.node_tree.nodes['clock'].outputs[0].default_value = t
    for ob in root.children_recursive:
        if ob.get('kind') == 'tree':
            k = ob['index'] * 1.7
            ob.rotation_euler = (0.030 * math.sin(1.9 * t + k) + 0.018 * math.sin(4.3 * t + 2 * k), 0.026 * math.sin(1.6 * t + 1.3 + k)
                                 + 0.014 * math.sin(5.1 * t + k), 0.0)
