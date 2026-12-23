"""Canvas padding that has been torn at for decades: rips with straw and horsehair pouring out of them, squares
gutted to the boards, split seams, patches whipped on by somebody in a hurry, writing clawed into the cloth.

A Torn wall is a cell.Wall with two extra things drawn on it by hand, both as pictures made here from strokes:
`tear` (metres inside a hole; below nothing is whole cloth) and `marks` (how deep a claw went, how much raw fibre
it raised, how much filth has bled from it). The mesh follows the first for the curled lips and the slack of the
cloth; the material reads both at 1.7 mm, and adds the last ragged millimetre itself.
"""

import math

import bpy
import numpy as np

from . import geo, mats, ruin
from .cell import Wall
from .geo import Builder, V, catmull, norm, smoothstep

STRAW = V(0.270, 0.205, 0.110)
HAIR = V(0.022, 0.016, 0.011)
SPAN = 0.045                    # metres of `tear` either side of an edge that the picture can hold


_table = np.random.default_rng(20261).random((256, 256), np.float32).ravel()


def noise(p, scale=1.0, seed=0):
    """geo.noise() from a table, five times as quick on the flat; it repeats every 256 cells."""
    p = np.asarray(p)
    if p.shape[-1] == 3:
        return geo.noise(p, scale, seed)
    x, y = (p[..., k].astype(np.float32) * np.float32(scale) for k in (0, 1))
    fx, fy = np.floor(x), np.floor(y)
    i, j = fx.astype(np.int32) + int(seed) * 73, fy.astype(np.int32) + int(seed) * 179
    x, y = x - fx, y - fy
    x, y = x * x * (3 - 2 * x), y * y * (3 - 2 * y)
    i0, i1, j0, j1 = (i & 255) << 8, ((i + 1) & 255) << 8, j & 255, (j + 1) & 255
    a = _table[i0 + j0] * (1 - y) + _table[i0 + j1] * y
    return a + (_table[i1 + j0] * (1 - y) + _table[i1 + j1] * y - a) * x


def fbm(p, scale=1.0, octaves=4, seed=0, gain=0.5):
    a, s, tot, res = 1.0, scale, 0.0, 0
    for o in range(octaves):
        res = res + a * noise(p, s, seed + o * 17)
        tot += a
        a *= gain
        s *= 2.03
    return res / tot


# ---------------------------------------------------------------- drawing with claws, on a grid of numbers

class Slate:
    """Pictures over a wall, `px` metres to the pixel: tear (metres), groove, fibre, stain (0..1)."""

    def __init__(self, size, px=0.0017):
        self.px = px
        self.W, self.H = int(size[0] / px) + 1, int(size[1] / px) + 1
        self.tear = np.full((self.H, self.W), -1.0, np.float32)
        self.groove, self.fibre, self.stain = (np.zeros((self.H, self.W), np.float32) for _ in range(3))

    def _near(self, lo, hi, pad):
        a = np.clip(((np.array(lo) - pad) / self.px).astype(int), 0, (self.W, self.H))
        b = np.clip(((np.array(hi) + pad) / self.px).astype(int) + 1, 0, (self.W, self.H))
        if (b <= a).any():
            return None
        X, Y = np.meshgrid(np.arange(a[0], b[0]) * self.px, np.arange(a[1], b[1]) * self.px)
        return (slice(a[1], b[1]), slice(a[0], b[0])), X.astype(np.float32), Y.astype(np.float32)

    @staticmethod
    def _seg(X, Y, p, q):
        d = q - p
        t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1]) / max(d @ d, 1e-12), 0, 1)
        ex, ey = X - (p[0] + d[0] * t), Y - (p[1] + d[1] * t)
        return np.hypot(ex, ey), t, np.sign(ex * d[1] - ey * d[0])

    def rip(self, line, width, ragged=0.35, seed=0):
        """A tear along a line, `width` metres across at its widest, running to nothing at both ends."""
        line = np.asarray(line, float)
        s = geo.arclen(np.column_stack([line, 0 * line[:, 0]]))
        n = max(int(s[-1] / 0.012), 4)
        q = np.linspace(0, s[-1], n)
        p = np.stack([np.interp(q, s, line[:, k]) for k in (0, 1)], 1)
        p += (noise(np.column_stack([q * 26.0, 0 * q + seed]), 1.0, 11)[:, None] - 0.5) * (0.010, 0.010)
        k = q / s[-1]
        w = width / 2 * np.sin(math.pi * k ** 0.8) ** 0.7 * (1 - ragged + 2 * ragged * noise(np.column_stack([q * 45.0, 0 * q + seed]), 1.0, 12))
        for i in range(n - 1):
            got = self._near(np.minimum(p[i], p[i + 1]), np.maximum(p[i], p[i + 1]), w[i:i + 2].max() + SPAN)
            if got is None:
                continue
            at, X, Y = got
            d, t, _ = self._seg(X, Y, p[i], p[i + 1])
            np.maximum(self.tear[at], (w[i] * (1 - t) + w[i + 1] * t) - d, out=self.tear[at])

    def gut(self, centre, radii, seed, turn=0.0):
        """A whole square of cloth gone, four-cornered, its edge in rags."""
        centre = np.asarray(centre, float)
        got = self._near(centre - max(radii) * 1.3, centre + max(radii) * 1.3, SPAN)
        at, X, Y = got
        c, s = math.cos(turn), math.sin(turn)
        x, y = ((X - centre[0]) * c + (Y - centre[1]) * s) / radii[0], (-(X - centre[0]) * s + (Y - centre[1]) * c) / radii[1]
        r = (np.abs(x) ** 1.5 + np.abs(y) ** 1.5) ** (1 / 1.5)
        P = np.stack([X, Y], -1)
        few = P[::3, ::3]                                       # millimetres are the material's business
        rag = (fbm(few, 9.0, 4, seed) - 0.5) * 0.115 + (fbm(few, 42.0, 3, seed + 1) - 0.5) * 0.022
        rag = np.repeat(np.repeat(rag, 3, 0), 3, 1)[: P.shape[0], : P.shape[1]]
        rag = (rag + np.roll(rag, 1, 0) + np.roll(rag, 1, 1) + np.roll(rag, -1, 0) + np.roll(rag, -1, 1)) / 5
        d = (1 - r) * min(radii) * 0.8 + rag
        np.maximum(self.tear[at], d, out=self.tear[at])

    def claw(self, line, width, depth=1.0, raw=0.5):
        """One pull of a claw: a gouge that digs in, skips over the quilting and trails off."""
        line = np.asarray(line, float)
        s = geo.arclen(np.column_stack([line, 0 * line[:, 0]]))
        if s[-1] < 0.004:
            return
        n = max(int(s[-1] / 0.010), 3)
        q = np.linspace(0, s[-1], n)
        p = np.stack([np.interp(q, s, line[:, k]) for k in (0, 1)], 1)
        k = q / s[-1]
        press = np.minimum(1, np.minimum(k / 0.06 + 0.35, (1 - k) / 0.16 + 0.30))
        press = press * (0.62 + 0.62 * noise(p, 28.0, 13))
        w = width / 2 * (0.55 + 0.6 * press)
        for i in range(n - 1):
            got = self._near(np.minimum(p[i], p[i + 1]), np.maximum(p[i], p[i + 1]), width * 2.6)
            if got is None:
                continue
            at, X, Y = got
            d, t, side = self._seg(X, Y, p[i], p[i + 1])
            wi = w[i] * (1 - t) + w[i + 1] * t
            pi = press[i] * (1 - t) + press[i + 1] * t
            np.maximum(self.groove[at], np.clip(1.25 - d / wi, 0, 1) * depth * pi, out=self.groove[at])
            lip = np.exp(-((d / wi - 1.25) / 0.42) ** 2) * pi * raw * np.where(side > 0, 1.0, 0.35)
            np.maximum(self.fibre[at], lip, out=self.fibre[at])
            np.maximum(self.stain[at], np.exp(-(d / (wi * 1.9)) ** 2) * pi * 0.62, out=self.stain[at])

    def write(self, strokes, width, rng, goes=3, stray=0.0032, through=0.22):
        """Strokes clawed in with a whole foot at once, again and again until they can be read across the room:
        each is two or three grooves side by side, filth rubbed in between, here and there right through the cloth."""
        for st in strokes:
            st = np.asarray(st, float)
            if len(st) > 2:
                st = catmull(st, max(len(st) * 5, 8), sharp=True)
            for g in range(goes):
                off = rng.normal(0, stray * (g > 0), 2)
                over = rng.uniform(0.0, 0.014, 2) * (g > 0)
                a, b = norm(st[0] - st[1]), norm(st[-1] - st[-2])
                q = np.vstack([st[0] + a * over[0], st[1:-1], st[-1] + b * over[1]]) + off
                t = norm(np.gradient(q, axis=0))
                side = np.stack([-t[:, 1], t[:, 0]], 1)
                if g == 0:
                    for o, w, d in ((-0.46, 0.36, 1.0), (0.03, 0.46, 1.0), (0.50, 0.32, 0.9)):
                        wander = (noise(q * 60.0 + rng.uniform(0, 40), 1.0, 17)[:, None] - 0.5) * width * 0.45
                        self.claw(q + side * (o * width + wander), width * w, d, 0.9)
                    self.smear(q, width * 1.15, strength=0.42)
                else:
                    self.claw(q + side * rng.normal(0, width * 0.35) + rng.normal(0, 0.0009, q.shape), width * rng.uniform(0.18, 0.34), 0.8, 0.8)
            if len(st) > 3 and rng.random() < through or len(st) <= 3 and rng.random() < through * 0.7:
                line = st if len(st) > 3 else st[0] + (st[-1] - st[0]) * np.linspace(0, 1, 6)[:, None]
                i = rng.integers(0, max(len(line) - 4, 1))
                self.rip(line[i: i + rng.integers(3, 6)], width * rng.uniform(0.5, 0.95), 0.5, seed=int(rng.integers(0, 999)))
            if rng.random() < 0.30:                     # and it ran
                p = st[rng.integers(0, len(st))]
                n = 7
                run = p + np.stack([rng.normal(0, 0.0012, n).cumsum(), -np.linspace(0, rng.uniform(0.03, 0.12), n)], 1)
                self.smear(run, rng.uniform(0.003, 0.006), fade=True)

    def smear(self, line, width, fade=False, strength=0.85):
        """Only filth, no groove."""
        n = len(line)
        for i in range(n - 1):
            got = self._near(np.minimum(line[i], line[i + 1]), np.maximum(line[i], line[i + 1]), width * 1.8)
            if got is None:
                continue
            at, X, Y = got
            d, t, _ = self._seg(X, Y, line[i], line[i + 1])
            k = 1 - (i + t) / n if fade else 1.0
            np.maximum(self.stain[at], np.exp(-(d / (width * 0.75)) ** 4) * (strength * k), out=self.stain[at])

    def rake(self, start, end, rng, claws=4, gap=0.022, width=0.0065, through=0.0):
        """A whole foot dragged down it; where `through` (metres) the cloth has parted."""
        a, b = np.asarray(start, float), np.asarray(end, float)
        d = norm(b - a)
        side = V(-d[1], d[0])
        bow = rng.normal(0, 0.03)
        for k in range(claws):
            o = side * (k - (claws - 1) / 2) * gap * rng.uniform(0.85, 1.15)
            t = np.linspace(rng.uniform(0, 0.10), 1 - rng.uniform(0, 0.22), 9)[:, None]
            line = a + (b - a) * t + o * (1 + 0.25 * t) + side * bow * np.sin(math.pi * t) + rng.normal(0, 0.0018, (9, 2))
            self.claw(line, width * rng.uniform(0.7, 1.2), 1.0, 1.0)
            if through and rng.random() < 0.75:
                i = rng.integers(1, 4)
                self.rip(line[i:i + rng.integers(4, 6)], through * rng.uniform(0.6, 1.3), 0.4, seed=k + 31)

    def image(self, name):
        old = bpy.data.images.get(name)
        if old:
            bpy.data.images.remove(old)
        im = bpy.data.images.new(name, self.W, self.H, alpha=True, float_buffer=False, is_data=True)
        im.alpha_mode = 'CHANNEL_PACKED'
        px = np.stack([self.groove, self.fibre, self.stain, 0.5 + 0.5 * np.clip(self.tear / SPAN, -1, 1)], -1).astype(np.float32)
        im.pixels.foreach_set(np.clip(px, 0, 1).ravel())
        im.pack()
        return im

    def read(self, field, U, Vv):
        x, y = np.clip(U / self.px, 0, self.W - 1.001), np.clip(Vv / self.px, 0, self.H - 1.001)
        i, j = x.astype(int), y.astype(int)
        f, g = x - i, y - j
        a = getattr(self, field)
        return (a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * g


# ---------------------------------------------------------------- the cloth

def ticking(image, size, floor=False):
    """The canvas. Attributes: col (tint), wuv (metres along and up), filth (grease, damp, how deep in a crease)."""
    t = mats.Tree('ticking_' + image.name)
    M = t.math
    pos = t.n('NewGeometry').outputs['Position']
    wuv = t.attr('wuv').outputs['Vector']
    sep = t.n('SeparateXYZ', None, Vector=wuv)
    u, v = sep.outputs['X'], sep.outputs['Y']
    filth = t.n('SeparateXYZ', None, Vector=t.attr('filth').outputs['Vector'])
    grease, damp, sunk = (filth.outputs[k] for k in 'XYZ')
    tex = t.n('TexImage', {'extension': 'EXTEND', 'interpolation': 'Cubic'},
              Vector=t.vmath('MULTIPLY', wuv, (1.0 / size[0], 1.0 / size[1], 0.0)))
    tex.image = image
    pic = t.n('SeparateColor', None, Color=tex.outputs['Color'])
    groove, fibre, stain = (pic.outputs[k] for k in ('Red', 'Green', 'Blue'))
    tear = M('MULTIPLY', M('SUBTRACT', tex.outputs['Alpha'], 0.5), 2 * SPAN)

    # the weave, nearer than a couple of metres; slubs, crush lines
    near = t.ramp(t.n('CameraData').outputs['View Distance'], 0.8, 2.6, 1.0, 0.10)
    x, y = M('MULTIPLY', u, 1000.0), M('MULTIPLY', v, 1000.0)
    parity = M('FLOORED_MODULO', M('ADD', M('FLOOR', x), M('FLOOR', y)), 2.0)
    weave = M('ADD', M('MULTIPLY', M('ABSOLUTE', M('SINE', M('MULTIPLY', x, math.pi))), parity),
              M('MULTIPLY', M('ABSOLUTE', M('SINE', M('MULTIPLY', y, math.pi))), M('SUBTRACT', 1.0, parity)))
    slub = M('ADD', t.noise(t.vmath('MULTIPLY', wuv, (420.0, 14.0, 1.0)), 1.0, 3, 0.6),
             t.noise(t.vmath('MULTIPLY', wuv, (14.0, 420.0, 1.0)), 1.0, 3, 0.6))
    bent = t.vmath('ADD', wuv, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=wuv, Scale=9.0).outputs['Color'], (0.07, 0.07, 0.0)))
    c1 = t.ramp(M('ABSOLUTE', M('SUBTRACT', t.noise(bent, 13.0, 4, 0.55), 0.5)), 0.0, 0.040, 1.0, 0.0)
    c2 = t.ramp(M('ABSOLUTE', M('SUBTRACT', t.noise(bent, 44.0, 3, 0.55), 0.5)), 0.0, 0.050, 1.0, 0.0)
    where = t.ramp(t.noise(wuv, 4.0, 5, 0.65), 0.40, 0.62, 0.12, 1.0)
    crush = M('MULTIPLY', M('ADD', M('MULTIPLY', c1, 0.35), M('MULTIPLY', c2, 0.55)), where)

    f1 = t.noise(wuv, 30.0, 7, 0.68)
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(slub, 0.72, 1.30, 0.72, 1.20))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(wuv, 2.6, 7, 0.68), 0.30, 0.70, 0.72, 1.18))
    # whatever was thrown at it, and what ran down
    pool = t.noise(wuv, 3.3, 8, 0.64, 0.5)
    base = t.mix(M('MULTIPLY', t.ramp(pool, 0.52, 0.62), 0.60), base, t.vmath('MULTIPLY', base, (0.66, 0.51, 0.31)))
    for level, dark in ((0.545, 0.60), (0.590, 0.42)):
        shore = t.ramp(M('ABSOLUTE', M('SUBTRACT', pool, level)), 0.0, 0.0055, 1.0, 0.0)
        base = t.mix(M('MULTIPLY', M('MULTIPLY', shore, t.ramp(t.noise(wuv, 9.0, 3), 0.38, 0.55)), dark), base, (0.042, 0.025, 0.010))
    if not floor:
        run = t.noise(t.vmath('MULTIPLY', wuv, (19.0, 0.9, 1.0)), 1.0, 6, 0.66)
        run = M('MULTIPLY', t.ramp(run, 0.545, 0.66), t.ramp(t.noise(wuv, 1.1, 3), 0.40, 0.60))
        base = t.mix(M('MULTIPLY', run, 0.72), base, (0.036, 0.022, 0.010))
        # damp has risen out of the floor, time after time, and left its shores
        rise = M('ADD', v, M('MULTIPLY', M('SUBTRACT', t.noise(t.vmath('MULTIPLY', wuv, (1.0, 0.45, 1.0)), 2.3, 7, 0.62), 0.5), 0.95))
        base = t.mix(t.ramp(rise, 0.10, 0.80, 0.84, 0.0), base, (0.042, 0.031, 0.0185))
        for level, dark in ((0.80, 0.80), (0.66, 0.55), (0.47, 0.60), (0.98, 0.40)):
            shore = t.ramp(M('ABSOLUTE', M('SUBTRACT', rise, level)), 0.0, 0.013, 1.0, 0.0)
            base = t.mix(M('MULTIPLY', M('MULTIPLY', shore, t.ramp(f1, 0.30, 0.56)), dark), base, (0.030, 0.0185, 0.0080))
    # black grease where bodies have leaned
    g = M('ADD', M('MULTIPLY', grease, 0.72), M('MULTIPLY', M('SUBTRACT', t.noise(wuv, 11.0, 9, 0.70), 0.5), 1.0))
    black = t.ramp(g, 0.20, 0.62)
    base = t.mix(M('MULTIPLY', black, 0.82), base, (0.026, 0.0195, 0.0125))
    # mildew, in colonies
    spot = t.ramp(t.voronoi(t.vmath('ADD', wuv, t.vmath('MULTIPLY', t.noise(wuv, 60.0), (0.01, 0.01, 0.0))), 95.0), 0.12, 0.30, 1.0, 0.0)
    spot = M('MULTIPLY', spot, t.ramp(t.noise(wuv, 2.9, 6, 0.7), 0.53, 0.68))
    base = t.mix(M('MULTIPLY', spot, 0.72), base, (0.013, 0.0135, 0.0095))
    base = t.vmath('MULTIPLY', base, t.ramp(sunk, 0.0, 1.0, 1.0, 0.34))
    base = t.mix(M('MULTIPLY', M('MINIMUM', crush, 1.0), 0.20), base, t.vmath('MULTIPLY', base, (0.34, 0.29, 0.23)))
    wet = t.ramp(M('ADD', damp, M('MULTIPLY', M('SUBTRACT', t.noise(wuv, 6.0, 7, 0.65), 0.5), 0.9)), 0.42, 0.62)
    base = t.vmath('MULTIPLY', base, t.ramp(wet, 0.0, 1.0, 1.0, 0.34))
    # claw marks: the filth that has worked into them, the groove itself, and the threads they raised
    ragged = M('MULTIPLY', groove, t.ramp(t.noise(wuv, 210.0, 4, 0.7), 0.28, 0.60, 0.45, 1.25))
    ragged = M('MULTIPLY', ragged, t.ramp(t.noise(wuv, 58.0, 5, 0.72), 0.34, 0.50, 0.34, 1.0))      # it skips and catches
    halo = M('MULTIPLY', stain, t.ramp(t.noise(wuv, 46.0, 6, 0.70), 0.30, 0.66, 0.25, 1.0))
    base = t.mix(M('MULTIPLY', halo, 0.92), base, (0.030, 0.0160, 0.0075))
    raw = M('MULTIPLY', fibre, t.ramp(t.noise(t.vmath('MULTIPLY', wuv, (300.0, 300.0, 1.0)), 1.0, 4, 0.7), 0.42, 0.62))
    base = t.mix(M('MULTIPLY', raw, 0.70), base, (0.36, 0.31, 0.215))
    deep = t.ramp(ragged, 0.18, 0.50)
    dried = t.mix(t.ramp(t.noise(wuv, 19.0, 5, 0.68), 0.40, 0.64), (0.0085, 0.0050, 0.0030), (0.046, 0.0185, 0.0085))
    base = t.mix(M('MULTIPLY', deep, 0.94), base, dried)
    # the edge of a hole: picked-out threads, pale, then nothing
    m = M('ADD', tear, M('ADD', M('MULTIPLY', M('SUBTRACT', t.noise(t.vmath('MULTIPLY', wuv, (260.0, 60.0, 1.0)), 1.0, 5, 0.75), 0.5), 0.0100),
                         M('MULTIPLY', M('SUBTRACT', t.noise(t.vmath('MULTIPLY', wuv, (60.0, 260.0, 1.0)), 1.0, 5, 0.75), 0.5), 0.0100)))
    rag = t.ramp(m, -0.0085, -0.0010)
    base = t.mix(M('MULTIPLY', rag, 0.55), base, t.vmath('MULTIPLY', (0.27, 0.225, 0.145), t.ramp(f1, 0.3, 0.7, 0.3, 1.2)))
    base = t.mix(M('MULTIPLY', t.ramp(m, -0.030, -0.006), 0.35), base, (0.040, 0.028, 0.016))

    rough = M('SUBTRACT', 0.94, M('MULTIPLY', black, 0.42))
    rough = M('SUBTRACT', rough, M('MULTIPLY', wet, 0.55))
    rough = M('MAXIMUM', rough, 0.20)
    n1 = t.n('Bump', None, Height=M('ADD', M('MULTIPLY', weave, 0.6), M('MULTIPLY', slub, 0.6)), Distance=0.0006, Strength=near).outputs[0]
    n2 = t.bump(M('ADD', M('MULTIPLY', crush, -0.9), M('MULTIPLY', t.noise(bent, 14.0, 5, 0.56), 1.6)), 0.0050, 0.70, n1)
    n3 = t.bump(M('SUBTRACT', M('MULTIPLY', raw, 0.55), M('MULTIPLY', M('MAXIMUM', ragged, M('MULTIPLY', groove, 0.6)), 1.0)), 0.0060, 0.9, n2)
    cloth = t.principled(Base_Color=base, Roughness=rough, Normal=n3, Specular_IOR_Level=0.30, Sheen_Weight=0.06)
    t.surface(cloth)
    whole = t.m
    # the same again with holes in it, for the faces near one: elsewhere no ray need ask
    torn = whole.copy()
    torn.name = 'torn_' + image.name
    nt = torn.node_tree
    old = {n.name: n for n in nt.nodes}
    clear, both = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeMixShader')
    step = nt.nodes.new('ShaderNodeMath')
    step.operation = 'GREATER_THAN'
    step.inputs[1].default_value = 0.0
    nt.links.new(old[m.node.name].outputs[0], step.inputs[0])
    nt.links.new(step.outputs[0], both.inputs[0])
    nt.links.new(old[cloth.name].outputs[0], both.inputs[1])
    nt.links.new(clear.outputs[0], both.inputs[2])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    nt.links.new(both.outputs[0], out.inputs['Surface'])
    return whole, torn


@mats.cached
def wadding():
    """Matted horsehair and straw dust: what is behind a rip before you see the boards."""
    t = mats.Tree('wadding')
    pos = t.n('NewGeometry').outputs['Position']
    q = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=26.0).outputs['Color'], (0.05, 0.05, 0.05)))
    a = t.noise(t.vmath('MULTIPLY', q, (420.0, 60.0, 110.0)), 1.0, 5, 0.7)
    b = t.noise(t.vmath('MULTIPLY', q, (70.0, 110.0, 460.0)), 1.0, 5, 0.7)
    h = t.math('MAXIMUM', a, b)
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(h, 0.42, 0.74, 0.18, 1.75))
    t.surface(t.principled(Base_Color=base, Roughness=0.92, Specular_IOR_Level=0.25, Normal=t.bump(h, 0.0040, 1.0)))
    return t.m


@mats.cached
def fibres():
    t = mats.Tree('fibres')
    t.surface(t.principled(Base_Color=t.attr('col').outputs['Color'], Roughness=0.62, Specular_IOR_Level=0.35))
    return t.m


class Fibres:
    """Straw, horsehair and threads: one set of hair curves per point count."""

    def __init__(self):
        self.sets = {}

    def add(self, pts, radius, col):
        """pts (m, k, 3), radius (m,) and col (m, 3)."""
        self.sets.setdefault(pts.shape[1], []).append((pts, radius, col))

    def emit(self, name, parent):
        for k, parts in self.sets.items():
            P, R, C = (np.concatenate(a) for a in zip(*parts))
            m = len(P)
            cu = bpy.data.hair_curves.new(name)
            cu.add_curves([k] * m)
            cu.attributes['position'].data.foreach_set('vector', P.astype(np.float32).ravel())
            rad = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
            rad.data.foreach_set('value', np.repeat(R, k).astype(np.float32))
            rgba = np.ones((m, k, 4), np.float32)
            rgba[..., :3] = C[:, None]
            cu.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', rgba.ravel())
            cu.materials.append(fibres())
            geo.link(bpy.data.objects.new('%s_%d' % (name, k), cu), parent=parent)


def straws(rng, root, way, length, spread=0.6, sag=0.35, floor=None):
    """Broken straw and torn threads, (m, 5, 3): from root along way, drooping."""
    m = len(root)
    d = norm(way + rng.normal(0, spread, (m, 3)))
    pts = [root]
    for k in range(1, 5):
        d = norm(d + V(0, 0, -sag * 0.25 * k) + rng.normal(0, 0.05, (m, 3)))
        pts.append(pts[-1] + d * (length / 4)[:, None])
    P = np.stack(pts, 1)
    if floor is not None:
        P[..., 2] = np.maximum(P[..., 2], floor + 0.001)
    return P


def curled(rng, root, way, length, k=9, curl=0.9, sag=0.5):
    """Horsehair: springy, crimped, hanging in hanks. (m, k, 3)"""
    m = len(root)
    d = norm(way + rng.normal(0, 0.55, (m, 3)))
    a = norm(np.cross(d, rng.normal(size=(m, 3))))
    b = np.cross(d, a)
    ph, tw = rng.uniform(0, geo.TAU, m), rng.uniform(1.2, 2.6, m)
    pts = [root]
    step = (length / (k - 1))[:, None]
    for i in range(1, k):
        ang = (ph + tw * i)[:, None]
        go = d + (a * np.cos(ang) + b * np.sin(ang)) * curl + V(0, 0, -sag * i / k)
        pts.append(pts[-1] + norm(go) * step)
    return np.stack(pts, 1)


# ---------------------------------------------------------------- the wall

class Torn(Wall):
    """A cell.Wall whose cloth has given way. Draw on .slate, list .patches and .lost buttons, then build()."""

    def __init__(self, *a, **kw):
        self.slack = kw.pop('slack', 1.0)
        self.dip = kw.pop('dip', None)              # (u, v, radius, depth): sunken there
        super().__init__(*a, **kw)
        self.slate = Slate(self.size)
        self.patches, self.gutted = [], []
        self.calm = []                              # (u0, v0, u1, v1, share): clawed so often that the stuffing has gone from under it

    def quilt(self, U, Vv):
        """Wall.height(), with the quicker noise."""
        sx, sy = self.cell
        P = np.stack([U, Vv], axis=-1)
        wob = (noise(P, 3.1, self.seed + 1) - 0.5) * 0.045
        p, q = (U + wob) / sx + Vv / sy, (U + wob) / sx - Vv / sy
        a, b = np.abs(np.sin(math.pi * p)), np.abs(np.sin(math.pi * q))
        amp = 0.72 + 0.56 * noise(np.stack([np.floor(p), np.floor(q)], axis=-1) + 0.5, 1.0, self.seed + 2)
        h = self.depth * ((a + 0.05) * (b + 0.05) / 1.1025) ** 0.34 * amp
        pr, qr = np.round(p), np.round(q)
        du, dv = U + wob - (pr + qr) / 2 * sx, Vv - (pr - qr) / 2 * sy
        r, ang = np.hypot(du, dv), np.arctan2(dv, du)
        h = h + 0.0085 * (np.abs(np.sin(ang * 5 + noise(P, 9.0, self.seed + 3) * 5 + pr * 2.1)) ** 0.5 - 0.6) * np.exp(-r / 0.095) \
            * smoothstep(0.012, 0.045, r)
        if self.seams:
            d = np.abs((U + self.seams / 2) % self.seams - self.seams / 2)
            h = h * (0.25 + 0.75 * smoothstep(0.012, 0.085, d))
        return np.maximum(h * (0.35 + 0.65 * smoothstep(0.0, 0.09, Vv)), 0.004)

    def cloth(self, U, Vv):
        """How far the canvas stands off the wall: Wall's quilting after forty years."""
        P = np.stack([U, Vv], -1)
        # the filling has settled: every square hangs lower than it was sewn, and some have none left
        drop = 0.030 * self.slack * (0.4 + 1.2 * noise(P, 1.7, self.seed + 21))
        h = self.quilt(U, Vv + drop * 0.6)
        flat = smoothstep(0.66, 0.44, fbm(P, 1.5, 3, self.seed + 22))
        h = h * (0.62 + 0.38 * flat)
        q = P * (1.0, 0.72)
        for scale, amp, s in ((5.5, 0.017, 23), (12.0, 0.0085, 24), (27.0, 0.0026, 25)):
            w = noise(q * scale + (noise(P, scale * 0.5, self.seed + s + 9)[..., None] - 0.5) * 1.6, 1.0, self.seed + s)
            h = h + amp * self.slack * (0.55 - np.abs(w - 0.5) * 4) * (0.35 + 0.9 * noise(P, 2.1, self.seed + s + 4)) * smoothstep(0.0, 0.03, h)
        for u0, v0, u1, v1, share in self.calm:
            du, dv = np.maximum(np.maximum(u0 - U, U - u1), 0.0), np.maximum(np.maximum(v0 - Vv, Vv - v1), 0.0)
            h = h * (share + (1 - share) * smoothstep(0.0, 0.13, np.hypot(du, dv)))
        return np.maximum(h, 0.004)

    def height(self, U, Vv):
        U, Vv = np.asarray(U, float), np.asarray(Vv, float)
        h = self.cloth(U, Vv)
        T = self.slate.read('tear', U, Vv)
        # near a tear the cloth has lost its stuffing, and its lip curls out and hangs
        P = np.stack([U, Vv], -1)
        slack = smoothstep(-0.10, -0.004, T)
        lip = smoothstep(-0.034, 0.002, T)
        curl = fbm(P, 15.0, 3, self.seed + 31)
        h = h * (1 - 0.30 * slack) + lip * (0.006 + 0.044 * smoothstep(0.42, 0.70, curl)) - 0.010 * lip * smoothstep(0.45, 0.30, curl)
        if self.dip:
            u, v, r, d = self.dip
            h = h - d * np.exp(-((U - u) ** 2 + (Vv - v) ** 2) / r ** 2)
        return np.maximum(h, 0.002) if not self.dip else h

    def build(self, res, parent, tint, floor=False, grease=None, damp=None):
        W, H = self.size
        nu, nv = int(W / res) + 1, int(H / res) + 1
        U, Vv = np.meshgrid(np.linspace(0, W, nu), np.linspace(0, H, nv), indexing='ij')
        P2 = np.stack([U, Vv], -1)
        h = self.height(U, Vv)
        P = self.o + self.u * U[..., None] + self.v * Vv[..., None] + self.n * h[..., None]
        lap = (np.pad(h, 4, mode='edge')[8:, 4:-4] + np.pad(h, 4, mode='edge')[:-8, 4:-4] + np.pad(h, 4, mode='edge')[4:-4, 8:]
               + np.pad(h, 4, mode='edge')[4:-4, :-8]) / 4 - h
        sunk = np.maximum(smoothstep(0.62, 0.05, h / self.depth) * 0.75, smoothstep(0.0008, 0.0075, lap))
        panel = noise(np.stack([np.floor(U / (self.seams or 1.1)), 0 * U], -1) + 0.5, 1.0, self.seed + 5)
        col = np.asarray(tint) * (0.80 + 0.36 * panel)[..., None] * (0.86 + 0.30 * fbm(P2, 3.0, 3, self.seed + 6))[..., None]
        G = np.zeros_like(h) + 0.10 if grease is None else grease(U, Vv)
        D = np.zeros_like(h) if damp is None else damp(U, Vv)
        T = self.slate.read('tear', U, Vv)
        mid = lambda a: (a[:-1, :-1] + a[1:, 1:] + a[1:, :-1] + a[:-1, 1:]) / 4
        cu, cv, ct = mid(U), mid(Vv), mid(T)
        keep = ct < 0.012
        for u0, u1, v0, v1 in self.holes:
            keep &= ~((cu > u0) & (cu < u1) & (cv > v0) & (cv < v1))
        near = (ct > -0.018)
        faces = geo.grid_faces(nu, nv)
        order = np.r_[np.flatnonzero((keep & ~near).ravel()), np.flatnonzero((keep & near).ravel())]
        whole, torn = ticking(self.slate.image('slate_' + self.name), (self.slate.W * self.slate.px, self.slate.H * self.slate.px), floor)
        attrs = {'wuv': (np.stack([U, Vv, 0 * U], -1).reshape(-1, 3), 'FLOAT_VECTOR'),
                 'filth': (np.stack([G, D, sunk], -1).reshape(-1, 3), 'FLOAT_VECTOR')}
        ob = geo.mesh_obj('cell_' + self.name, P.reshape(-1, 3), faces[order], color=col.reshape(-1, 3), mat=whole, parent=parent,
                          attrs=attrs, rest=False)
        ob.data.materials.append(torn)
        slot = np.zeros(len(order), np.int32)
        slot[int((keep & ~near).sum()):] = 1
        ob.data.polygons.foreach_set('material_index', slot)
        ob.data.update()
        self._U, self._V = (0, W), (0, H)
        return ob

    # -------------------------------------------------------- what is behind it

    def _contour(self, rng, count, level=-0.002, box=None):
        """Random points on the edges of the holes: (m, 2), and the way into the hole."""
        T = self.slate.tear
        near = np.argwhere(np.abs(T - level) < self.slate.px * 0.8)
        if not len(near):
            return np.zeros((0, 2)), np.zeros((0, 2))
        pick = near[rng.integers(0, len(near), count)]
        j, i = np.clip(pick[:, 0], 2, self.slate.H - 3), np.clip(pick[:, 1], 2, self.slate.W - 3)
        g = np.stack([T[j, i + 2] - T[j, i - 2], T[j + 2, i] - T[j - 2, i]], 1)
        return np.stack([i, j], 1) * self.slate.px + rng.uniform(-0.5, 0.5, (count, 2)) * self.slate.px, norm(g + 1e-9)

    def _inside(self, rng, count, level=0.004):
        T = self.slate.tear
        near = np.argwhere(T > level)
        if not len(near):
            return np.zeros((0, 2))
        return near[rng.integers(0, len(near), count)][:, ::-1] * self.slate.px + rng.uniform(-0.5, 0.5, (count, 2)) * self.slate.px

    def _world(self, uv, off):
        return self.o + self.u * uv[:, :1] + self.v * uv[:, 1:2] + self.n * np.asarray(off, float).reshape(-1, 1)

    def filling(self, parent, rng, fib, dens=1.0, res=0.011, down=None):
        """Wadding behind every hole, straw and hair out of it, threads round its edge. fib: a Fibres."""
        T = self.slate.tear
        step = max(int(res / self.slate.px), 1)
        # a lumpy bed of matted hair, only where it can be seen; thin or gone in the gutted squares
        k = 5
        t = T[::step, ::step]
        nv, nu = t.shape
        U, Vv = np.meshgrid(np.arange(nu) * step * self.slate.px, np.arange(nv) * step * self.slate.px)
        see = t > -0.05
        for _ in range(3):
            see = see | np.roll(see, 1, 0) | np.roll(see, -1, 0) | np.roll(see, 1, 1) | np.roll(see, -1, 1)
        P2 = np.stack([U, Vv], -1)
        lump = fbm(P2, 8.0, 4, self.seed + 41)
        h = self.cloth(U, Vv) * 0.62 - 0.006 + (lump - 0.5) * 0.050 + (fbm(P2, 40.0, 3, self.seed + 42) - 0.5) * 0.014
        bare = np.zeros_like(h)
        for (cu, cv), (ru, rv), seed in self.gutted:
            r = np.hypot((U - cu) / ru, (Vv - cv - 0.10 * rv) / rv)
            bare = np.maximum(bare, smoothstep(1.00, 0.72, r + (fbm(P2, 7.0, 3, seed + 3) - 0.5) * 0.8))
        h = h * (1 - bare) - 0.012 * bare
        edge = smoothstep(-0.055, -0.020, t)
        h = np.minimum(h, self.cloth(U, Vv) - 0.007) * edge + (-0.004) * (1 - edge)
        keep = (see[:-1, :-1] & see[1:, 1:] & see[1:, :-1] & see[:-1, 1:]) & ((bare[:-1, :-1] + bare[1:, 1:]) / 2 < 0.80)
        for u0, u1, v0, v1 in self.holes:
            cu, cv = (U[:-1, :-1] + U[1:, 1:]) / 2, (Vv[:-1, :-1] + Vv[1:, 1:]) / 2
            keep &= ~((cu > u0 - 0.02) & (cu < u1 + 0.02) & (cv > v0) & (cv < v1 + 0.02))
        v = self.o + self.u * U[..., None] + self.v * Vv[..., None] + self.n * h[..., None]
        mixc = smoothstep(0.42, 0.62, fbm(P2, 5.0, 3, self.seed + 43))[..., None]
        col = (HAIR * 1.3) * (1 - mixc) + STRAW * 0.24 * mixc
        if keep.any():
            f = geo.grid_faces(nv, nu)[keep.ravel()][:, ::-1]
            used = np.unique(f)
            back = np.zeros(nv * nu, int)
            back[used] = np.arange(len(used))
            geo.mesh_obj('cell_wadding_' + self.name, v.reshape(-1, 3)[used], back[f], color=col.reshape(-1, 3)[used], mat=wadding(),
                         parent=parent, rest=False)
        area = float((T > 0.004).sum()) * self.slate.px ** 2
        rim = float((np.abs(T) < self.slate.px).sum()) * self.slate.px / 2
        if area < 1e-4:
            return
        n_ = self.n
        lowest = 0.03 if down is None else down

        def clear(uv):                              # none hung across the doorway
            ok = np.ones(len(uv), bool)
            for u0, u1, v0, v1 in self.holes:
                ok &= ~((uv[:, 0] > u0 - 0.04) & (uv[:, 0] < u1 + 0.04) & (uv[:, 1] > v0) & (uv[:, 1] < v1 + 0.04))
            return ok

        # straw: jammed in every direction, much of it hanging out of the bottom of the hole
        m = int((area * 15000 + rim * 420) * dens)
        uv = np.vstack([self._inside(rng, m // 2), self._contour(rng, m - m // 2, 0.003)[0]])
        uv = uv[clear(uv)]
        uv = uv[rng.random(len(uv)) < smoothstep(0.42, 0.60, fbm(uv, 9.0, 3, self.seed + 44)) + 0.06]
        uv = uv[self._kept(uv)]
        b_ = np.zeros(len(uv))
        for (cu, cv), (ru, rv), seed in self.gutted:
            b_ = np.maximum(b_, (np.hypot((uv[:, 0] - cu) / ru, (uv[:, 1] - cv - 0.10 * rv) / rv) < 0.75) * 1.0)
        uv = uv[rng.random(len(uv)) > b_ * 0.86]
        m = len(uv)
        off = self.cloth(uv[:, 0], uv[:, 1]) * rng.uniform(0.15, 0.95, m)
        root = self._world(uv, off)
        plane = self.u * rng.normal(0, 1, (m, 1)) + self.v * rng.normal(-0.35, 0.8, (m, 1))
        way = norm(plane + n_ * rng.uniform(-0.05, 0.75, (m, 1)))
        L = rng.uniform(0.02, 0.10, m) * np.where(rng.random(m) < 0.10, 1.7, 1.0)
        fib.add(straws(rng, root, way, L, 0.30, 0.55, lowest), rng.uniform(0.00035, 0.00085, m),
                STRAW * rng.uniform(0.18, 1.15, (m, 1)) * (1 - 0.35 * rng.random((m, 3)) * (0.2, 0.5, 1.0)))
        # horsehair, in hanks
        m = int((area * 90000 + rim * 1500) * dens)
        uv = np.vstack([self._inside(rng, m // 2), self._contour(rng, m - m // 2, 0.002)[0]])
        uv = uv[clear(uv)]
        uv = uv[rng.random(len(uv)) < smoothstep(0.44, 0.60, fbm(uv, 13.0, 3, self.seed + 45)) * 1.1 + 0.05]
        uv = uv[self._kept(uv)]
        b_ = np.zeros(len(uv))
        for (cu, cv), (ru, rv), seed in self.gutted:
            b_ = np.maximum(b_, (np.hypot((uv[:, 0] - cu) / ru, (uv[:, 1] - cv - 0.10 * rv) / rv) < 0.75) * 1.0)
        uv = uv[rng.random(len(uv)) > b_ * 0.80]
        m = len(uv)
        root = self._world(uv, self.cloth(uv[:, 0], uv[:, 1]) * rng.uniform(0.2, 0.9, m))
        hank = noise(uv, 24.0, self.seed + 46)[:, None] - 0.5
        way = norm(n_ * (0.35 + 0.5 * rng.random((m, 1))) + self.v * -0.55 + self.u * hank * 2.4)
        P = curled(rng, root, way, rng.uniform(0.025, 0.120, m), 8, 0.85, 0.9)
        P[..., 2] = np.maximum(P[..., 2], lowest)
        fib.add(P, rng.uniform(0.00012, 0.00021, m), HAIR * rng.uniform(0.4, 2.6, (m, 1)))
        # threads round the edge, and long ones hanging
        m = int(rim * 1500 * dens)
        uv, into = self._contour(rng, m, -0.002)
        ok = clear(uv)
        uv, into = uv[ok], into[ok]
        m = len(uv)
        root = self._world(uv, self.height(uv[:, 0], uv[:, 1]) + 0.0005)
        way = norm(self.u * into[:, :1] + self.v * into[:, 1:] + n_ * rng.uniform(0, 0.7, (m, 1)))
        L = rng.uniform(0.004, 0.022, m) * np.where(rng.random(m) < 0.07, 4.5, 1.0)
        fib.add(straws(rng, root, way, L, 0.45, 1.1, lowest), rng.uniform(0.00012, 0.00027, m), V(0.23, 0.19, 0.12) * rng.uniform(0.25, 1.2, (m, 1)))

    def _kept(self, uv):
        """Not round the drain: whatever was there has gone down it."""
        return np.hypot(uv[:, 0] - self.dip[0], uv[:, 1] - self.dip[1]) > 0.19 if self.dip else np.ones(len(uv), bool)

    def boards(self, parent, B, wires):
        """Lath boards and rusted netting behind the gutted squares."""
        for (cu, cv), (ru, rv), seed in self.gutted:
            rng = np.random.default_rng(seed)
            y = cv - rv * 1.35
            while y < cv + rv * 1.35:
                w = rng.uniform(0.075, 0.115)
                c = self.o + self.u * cu + self.v * (y + w / 2) + self.n * rng.uniform(-0.020, -0.013)
                size = np.abs(self.u) * ru * 2.9 + np.abs(self.v) * (w - rng.uniform(0.003, 0.010)) + np.abs(self.n) * 0.014
                v, q = geo.box(c, size, )
                B.add(v, q, color=V(0.100, 0.082, 0.060) * rng.uniform(0.45, 1.15))
                y += w
            # hexagonal netting, sagging, some of it cut
            pitch = 0.034
            for r in np.arange(-rv * 1.15, rv * 1.15, pitch):
                for s in (-1, 1):
                    x = np.arange(-ru * 1.15, ru * 1.15, pitch / 2)
                    zig = r + s * pitch * 0.25 * np.where((np.arange(len(x)) // 2 + (s > 0)) % 2, 1, -1)
                    uv = np.stack([cu + x, cv + zig], 1)
                    lift = 0.004 + 0.016 * noise(uv, 7.0, seed + 5)
                    if rng.random() < 0.22:
                        a = rng.integers(0, len(x) // 2)
                        uv, lift = uv[a:a + rng.integers(4, len(x))], lift[a:a + rng.integers(4, len(x))]
                        k = min(len(uv), len(lift))
                        uv, lift = uv[:k], lift[:k]
                    if len(uv) > 3:
                        v, q, t = geo.tube(self._world(uv, lift), 0.00075, 5)
                        wires.add(v, q, t, color=(0.060, 0.030, 0.016))

    # -------------------------------------------------------- mending and buttons

    def tufts(self, B, rng, fib, lost=0.30):
        """Buttons, and where a button was: a small torn eye with threads in it. Call before build(): it tears."""
        sx, sy = self.cell
        W, H = self.size
        self._tufts = []
        for p in range(-14, 22):
            for q in range(-20, 22):
                u, v = (p + q) / 2 * sx, (p - q) / 2 * sy
                if not (0.07 < u < W - 0.07 and 0.07 < v < H - 0.07):
                    continue
                if any(a - 0.05 < u < b + 0.05 and c - 0.05 < v < d + 0.05 for a, b, c, d in self.holes):
                    continue
                if self.seams and abs((u + self.seams / 2) % self.seams - self.seams / 2) < 0.03:
                    continue
                u = u - float((noise(np.array([[u, v]]), 3.1, self.seed + 1)[0] - 0.5) * 0.045)
                v = v - 0.018 * self.slack
                if self.slate.read('tear', np.array([u]), np.array([v]))[0] > -0.02:
                    continue
                gone = rng.random() < lost
                if gone:
                    a = rng.uniform(0, math.pi)
                    d = V(math.cos(a), math.sin(a)) * rng.uniform(0.008, 0.030)
                    self.slate.rip([V(u, v) - d, V(u, v), V(u, v) + d], rng.uniform(0.008, 0.018), 0.5, seed=p * 7 + q)
                self._tufts.append((u, v, gone))
        self._tuft_rng = rng

    def sew(self, B, fib):
        """Put the buttons on (after tufts())."""
        rng = self._tuft_rng
        if not self._tufts:
            return
        at, nor = self.surface(np.array([q[:2] for q in self._tufts]))
        for (u, v, gone), p0, n in zip(self._tufts, at, nor):
            m = 14 if gone else 5
            root = p0 + rng.normal(0, 0.003, (m, 3))
            L = rng.uniform(0.008, 0.035, m) * (1 if gone else 0.6)
            fib.add(straws(rng, root, np.tile(n * 0.8, (m, 1)), L, 0.6, 1.2), np.full(m, 0.00035), V(0.14, 0.105, 0.060) * rng.uniform(0.3, 1.1, (m, 1)))
            if gone:
                continue
            a = norm(np.cross(n, (0.2, 0.9, 0.4)))
            lean = norm(n + rng.normal(0, 0.16, 3))
            a = norm(a - lean * np.dot(a, lean))
            rot = np.stack([a, np.cross(lean, a), lean], 1)
            r = rng.uniform(0.0135, 0.0165)
            vv, qq = geo.ellipsoid(p0 + n * 0.0035, (r, r, 0.0062), rot=rot, nu=12, nv=20)
            vv = vv + n * ((noise(vv, 130.0, 9) - 0.5) * 0.0022)[:, None]
            B.add(vv, qq, color=V(0.060, 0.043, 0.024) * rng.uniform(0.5, 1.4) * (0.6 + 0.8 * noise(vv, 90.0, 10))[:, None])

    def patch(self, parent, hw, fib, rng, centre, size, turn, tone, seed, loose=0.0):
        """A square of other cloth whipped over an old rip; `loose` of it hangs away again."""
        nu, nv = 44, 44
        a, b = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
        w = np.stack([a, b], -1)
        x = a * size[0] / 2 * (1 + (noise(w, 2.7, seed) - 0.5) * 0.18)
        y = b * size[1] / 2 * (1 + (noise(w, 2.3, seed + 1) - 0.5) * 0.18)
        c, s = math.cos(turn), math.sin(turn)
        uv = np.stack([centre[0] + x * c - y * s, centre[1] + x * s + y * c], -1)
        p, n = self.surface(uv.reshape(-1, 2))
        p, n = p.reshape(nu, nv, 3), n.reshape(nu, nv, 3)
        rim = np.minimum(1 - np.abs(a), 1 - np.abs(b))
        h = 0.0022 + 0.0060 * smoothstep(0, 0.4, rim) * noise(uv, 14.0, seed + 2) \
            + 0.0022 * np.sin((a * size[0] + b * size[1]) * 150 + 6 * noise(uv, 17.0, seed + 3)) * smoothstep(0.45, 0.05, rim)
        fall = loose * smoothstep(0.15, 1.0, (a - b) / 2 + 0.25)
        P = p + n * (h + fall * 0.09)[..., None] - V(0, 0, 1) * (fall ** 2 * 0.07)[..., None]
        slate = Slate((0.02, 0.02), 0.01)
        name = 'slate_blank'
        if not bpy.data.images.get(name):
            slate.tear[:] = -1
            Torn._blank = ticking(slate.image(name), (1.0, 1.0))[0]
        G = 0.35 + 0.5 * smoothstep(0.2, 0.0, rim) + 0.3 * (fbm(uv, 9.0, 3, seed + 4) - 0.5)
        attrs = {'wuv': (np.stack([x + seed * 1.37, y + 1.9 + seed * 0.21, 0 * x], -1).reshape(-1, 3), 'FLOAT_VECTOR'),
                 'filth': (np.stack([G, 0 * G, 0.4 * smoothstep(0.10, 0.0, rim)], -1).reshape(-1, 3), 'FLOAT_VECTOR')}
        under = P - n * 0.0016
        v = np.vstack([P.reshape(-1, 3), under.reshape(-1, 3)])
        f = np.vstack([geo.grid_faces(nu, nv), geo.grid_faces(nu, nv, base=nu * nv, flip=True)])
        attrs = {k: (np.vstack([d, d]), kind) for k, (d, kind) in attrs.items()}
        geo.mesh_obj('cell_patch', v, f, color=np.tile(tone, (len(v), 1)), mat=Torn._blank, parent=parent, attrs=attrs, rest=False)
        edge = np.array([(0, j) for j in range(nv)] + [(i, nv - 1) for i in range(1, nu)] + [(nu - 1, j) for j in range(nv - 1)[::-1]]
                        + [(i, 0) for i in range(1, nu - 1)[::-1]])
        E, EN, F_ = P[edge[:, 0], edge[:, 1]], n[edge[:, 0], edge[:, 1]], fall[edge[:, 0], edge[:, 1]]
        arc = geo.arclen(E)
        at = np.arange(0.006, arc[-1], 0.0165)
        at = at + rng.normal(0, 0.0030, len(at))
        mid = P[nu // 2, nv // 2]
        for q in at:
            get = lambda A, k: np.array([np.interp(k, arc, A[:, i]) for i in range(A.shape[1])])
            if np.interp(q, arc, F_) > 0.10:
                continue
            e, en = get(E, q), norm(get(EN, q))
            t = norm(get(E, q + 0.004) - get(E, q - 0.004))
            into = np.cross(en, t)
            into = into * (1.0 if np.dot(into, mid - e) > 0 else -1.0)
            lean = t * rng.normal(0.0045, 0.0022)
            p0, p1 = e - into * rng.uniform(0.005, 0.010) - lean, e + into * rng.uniform(0.007, 0.013) + lean
            arch = catmull([p0 - en * 0.001, p0 * 0.7 + p1 * 0.3 + en * 0.0032, p0 * 0.25 + p1 * 0.75 + en * 0.0036, p1 + en * 0.0006], 9)
            v, f, tr = geo.tube(arch, 0.0009, 6)
            hw.thread.add(v, f, tr, color=V(0.050, 0.037, 0.024) * rng.uniform(0.4, 1.6))
        m = 260
        i = rng.integers(0, len(E) - 1, m)
        out = norm(E[i] - mid) + EN[i] * 0.3
        fib.add(straws(rng, E[i] + rng.normal(0, 0.001, (m, 3)), out, rng.uniform(0.003, 0.014, m), 0.5, 1.0),
                rng.uniform(0.00012, 0.00022, m), np.asarray(tone) * rng.uniform(0.3, 1.1, (m, 1)))
