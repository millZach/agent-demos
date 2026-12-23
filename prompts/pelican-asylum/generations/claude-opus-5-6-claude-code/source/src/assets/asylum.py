"""St. Pelagia's from outside, version 3: a Victorian county asylum on a rock, abandoned to the weather.

    parts = build(root, detail)      everything but the gate, the paving and the front door leaves

A clock tower stands over the front door, between two gabled blocks; long wings run out to gabled end
pavilions with round turrets. 104 m from end to end, 46 m to the top of the spire. Every brick, slate and pane
on the front is its own piece. Nothing is quite straight: warp() leans, bows and settles the whole of it.
The front door is where it always was (y = 0), and nothing here stands inside the corridor or the day room.
"""
import math

import bpy
import numpy as np

import shots

from . import geo, mats, site, sky, wet
from .geo import Builder, V, norm
from .island import (_Bricks, _Face, _block, _slab, _split, block, isle_glass_mat, isle_masonry, isle_surf, lantern,
                     revolve, rod, serif, sweep, _glow)
from .props import light

STONE = V(0.115, 0.106, 0.088)
MORTAR = (0.050, 0.045, 0.038)
IRON = (0.012, 0.011, 0.011)


# ------------------------------------------------------------------ settling

def warp(v):
    """Where a point of the drawing board ended up after 130 winters."""
    v = np.array(v, float)
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    near = np.maximum(np.abs(x) - 1.6, z - 3.6)                      # the doorway itself has not moved
    k = geo.smoothstep(0.0, 3.0, near)
    p = np.stack([x, z], axis=1)
    bow = (geo.fbm(p, 0.085, 3, 501) - 0.5) * 0.42 + (geo.fbm(p, 0.45, 2, 502) - 0.5) * 0.050
    sink = (geo.fbm(np.stack([x, y], axis=1), 0.060, 3, 503) - 0.5) * 0.62 * geo.smoothstep(2.0, 13.0, z)
    lean = np.where(np.abs(x) < 4.7, np.maximum(z - 14.0, 0) * 0.017, 0.0)
    v[:, 0] = x + lean * k + (geo.fbm(p, 0.11, 2, 504) - 0.5) * 0.16 * k
    v[:, 1] = y + bow * k
    v[:, 2] = z + sink * k
    return v


def put(B, name, mat, root, smooth=False):
    v, c, f4, f3 = B.arrays()
    if len(v):
        return geo.mesh_obj(name, warp(v), f4, f3, color=c, mat=mat, parent=root, smooth=smooth, rest=False)


class Round:
    """The outside of a round tower, used like _Face: u runs round it, d inward, v up."""

    def __init__(self, centre, radius):
        self.c, self.r = centre, radius

    def p(self, u, d, v):
        u, d, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(d, float), np.asarray(v, float))
        a = u / self.r
        r = self.r - d
        return np.stack([self.c[0] + r * np.sin(a), self.c[1] - r * np.cos(a), v], axis=-1)


# ------------------------------------------------------------------ materials

@mats.cached
def brick():
    """Soot-black brick with the red showing where weather has scoured it. Colour per brick from the mesh."""
    t = mats.Tree('brick3')
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    big = t.noise(pos, 0.22, 6.0, 0.62)
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 38.0, 4.0, 0.62), 0.28, 0.72, 0.62, 1.32))
    # soot, thickest up high and in the lee of anything that sticks out
    soot = t.math('ADD', t.ramp(z, 4.0, 24.0, 0.0, 0.34), t.ramp(big, 0.40, 0.66, 0.0, 0.62))
    base = t.mix(soot, base, (0.0125, 0.0115, 0.0110))
    # rain-washed tracks, black below and pale beside
    run = t.noise(t.vmath('MULTIPLY', pos, (2.3, 2.3, 0.075)), 1.0, 6.0, 0.60)
    base = t.mix(t.math('MULTIPLY', t.ramp(run, 0.53, 0.66), 0.82), base, (0.010, 0.0105, 0.0095))
    salt = t.math('MULTIPLY', t.ramp(run, 0.44, 0.36), t.ramp(t.noise(pos, 0.55, 6.0, 0.68), 0.52, 0.64))
    base = t.mix(t.math('MULTIPLY', salt, 0.50), base, (0.21, 0.19, 0.155))
    level = t.math('SUBTRACT', z, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 0.6, 5.0), 0.40), 4.6))
    foot = t.ramp(level, 0.0, 2.6, 1.0, 0.0)
    moss = t.math('MULTIPLY', foot, t.ramp(t.noise(pos, 2.4, 8.0, 0.74), 0.44, 0.58))
    base = t.mix(t.math('MULTIPLY', moss, 0.85), base, (0.020, 0.028, 0.010))
    base = t.vmath('MULTIPLY', base, t.ramp(foot, 0.0, 1.0, 1.0, 0.60))
    soaked = t.math('MAXIMUM', foot, t.ramp(run, 0.47, 0.62))
    rough = t.ramp(soaked, 0.0, 1.0, 0.70, 0.27, False)
    h = t.math('ADD', t.noise(pos, 30.0, 5.0, 0.66), t.math('MULTIPLY', t.noise(pos, 7.0, 3.0), 1.4))
    rough, h = wet.wetted(t, pos, t.ramp(run, 0.46, 0.58), rough, h)
    p = t.principled(Base_Color=base, Roughness=rough, Normal=t.bump(h, 0.0065, 0.85), Specular_IOR_Level=0.42)
    t.surface(sky.fogged(t, p, 0.0046, 18.0))
    return t.m


@mats.cached
def stonework():
    t = mats.Tree('stone3')
    pos = t.n('NewGeometry').outputs['Position']
    nz = t.n('SeparateXYZ', None, Vector=t.n('NewGeometry').outputs['Normal']).outputs['Z']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    col = t.attr('col').outputs['Color']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 5.0, 8.0, 0.72), 0.28, 0.72, 0.55, 1.42))
    # black crust under ledges, scoured pale on edges and tops
    crust = t.math('MULTIPLY', t.ramp(t.noise(pos, 0.85, 7.0, 0.68), 0.40, 0.58), t.ramp(nz, 0.35, -0.20))
    base = t.mix(t.math('MULTIPLY', crust, 0.90), base, (0.0105, 0.0100, 0.0095))
    run = t.noise(t.vmath('MULTIPLY', pos, (3.4, 3.4, 0.11)), 1.0, 6.0, 0.62)
    base = t.mix(t.math('MULTIPLY', t.ramp(run, 0.52, 0.64), 0.80), base, (0.013, 0.0135, 0.0115))
    lich = t.ramp(t.noise(pos, 6.5, 11.0, 0.78), 0.57, 0.63)
    base = t.mix(t.math('MULTIPLY', lich, 0.45), base, (0.105, 0.112, 0.070))
    top = t.math('MULTIPLY', t.ramp(nz, 0.5, 0.9), t.ramp(t.noise(pos, 3.0, 8.0, 0.72), 0.42, 0.56))
    base = t.mix(t.math('MULTIPLY', top, 0.8), base, (0.022, 0.030, 0.011))
    rough = t.ramp(run, 0.44, 0.62, 0.74, 0.30)
    pits = t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=9.0).outputs['Color'], (0.06, 0.06, 0.06))), 21.0)
    h = t.math('ADD', t.math('MULTIPLY', t.ramp(pits, 0.05, 0.42), t.ramp(t.noise(pos, 2.3, 3.0, 0.6), 0.42, 0.66, 0.06, 0.55)), t.math('MULTIPLY', t.noise(pos, 8.0, 7.0, 0.70), 2.2))
    rough, h = wet.wetted(t, pos, t.ramp(nz, 0.75, 0.35), t.math('MULTIPLY', rough, 0.80), h, 19.0)
    p = t.principled(Base_Color=base, Roughness=rough, Normal=t.bump(h, 0.016, 0.9), Specular_IOR_Level=0.42)
    t.surface(sky.fogged(t, p, 0.0046, 18.0))
    return t.m


@mats.cached
def slate():
    t = mats.Tree('slate3')
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 14.0, 6.0, 0.7), 0.3, 0.7, 0.62, 1.35))
    big = t.noise(pos, 0.33, 7.0, 0.66)
    base = t.mix(t.math('MULTIPLY', t.ramp(big, 0.50, 0.62), 0.7), base, (0.016, 0.021, 0.009))
    lich = t.ramp(t.noise(pos, 4.2, 11.0, 0.78), 0.585, 0.63)
    base = t.mix(t.math('MULTIPLY', lich, 0.35), base, (0.085, 0.088, 0.062))
    rough = t.ramp(t.noise(pos, 0.8, 5.0), 0.36, 0.64, 0.25, 0.58)
    p = t.principled(Base_Color=base, Roughness=rough, Normal=t.bump(t.noise(pos, 22.0, 5.0, 0.68), 0.006, 0.8),
                     Specular_IOR_Level=0.40)
    t.surface(sky.fogged(t, p, 0.0046, 18.0))
    return t.m


@mats.cached
def render_coat():
    """What is left of the lime render: grey, blown, stained."""
    t = mats.Tree('render3')
    pos = t.n('NewGeometry').outputs['Position']
    e = t.attr('edge').outputs['Fac']                              # 1 at a broken edge
    base = t.mix(t.ramp(t.noise(pos, 0.5, 8.0, 0.68), 0.34, 0.66), (0.050, 0.047, 0.040), (0.145, 0.134, 0.108))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 9.0, 7.0, 0.72), 0.3, 0.7, 0.70, 1.22))
    run = t.noise(t.vmath('MULTIPLY', pos, (2.3, 2.3, 0.075)), 1.0, 6.0, 0.60)
    base = t.mix(t.math('MULTIPLY', t.ramp(run, 0.50, 0.64), 0.85), base, (0.014, 0.0145, 0.012))
    base = t.mix(t.math('MULTIPLY', e, 0.55), base, (0.21, 0.195, 0.155))
    warp_ = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=1.9, Detail=4.0).outputs['Color'], (0.7, 0.7, 0.7)))
    crack = t.ramp(t.voronoi(warp_, 1.15, 'DISTANCE_TO_EDGE'), 0.0, 0.014, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', crack, 0.85), base, (0.006, 0.006, 0.005))
    h = t.math('SUBTRACT', t.noise(pos, 13.0, 7.0, 0.70), t.math('MULTIPLY', crack, 1.6))
    rough, h = wet.wetted(t, pos, t.ramp(run, 0.42, 0.56), t.ramp(run, 0.44, 0.62, 0.70, 0.28), h)
    p = t.principled(Base_Color=base, Roughness=rough, Normal=t.bump(h, 0.010, 0.85),
                     Specular_IOR_Level=0.4)
    t.surface(sky.fogged(t, p, 0.0046, 18.0))
    return t.m


@mats.cached
def pane():
    """Old dirty glass: a real reflection, filth in the corners, a view through."""
    t = mats.Tree('pane3')
    pos = t.n('NewGeometry').outputs['Position']
    normal = t.bump(t.noise(pos, 4.0, 3.0, 0.5, 0.6), 0.010, 0.6)
    fres = t.n('Fresnel', None, IOR=1.52, Normal=normal)
    gloss = t.principled(Base_Color=(0.8, 0.84, 0.88, 1), Metallic=1.0, Roughness=0.05, Normal=normal)
    filth = t.ramp(t.noise(pos, 2.6, 8.0, 0.70), 0.36, 0.66)
    clear = t.n('BsdfTransparent', None, Color=t.vmath('MULTIPLY', (0.80, 0.80, 0.72), t.ramp(filth, 0.0, 1.0, 1.0, 0.42)))
    dust = t.principled(Base_Color=(0.050, 0.047, 0.036, 1), Roughness=0.8)
    a = t.n('MixShader')
    t.set(a, '0', t.math('MULTIPLY', filth, 0.55))
    t.set(a, '1', clear.outputs[0])
    t.set(a, '2', dust.outputs[0])
    b = t.n('MixShader')
    t.set(b, '0', t.ramp(fres.outputs[0], 0.0, 1.0, 0.035, 1.0, False))
    t.set(b, '1', a.outputs[0])
    t.set(b, '2', gloss.outputs[0])
    t.surface(b)
    return t.m


@mats.cached
def room_wall():
    t = mats.Tree('room3')
    pos = t.n('NewGeometry').outputs['Position']
    base = t.mix(t.ramp(t.noise(pos, 1.1, 8.0, 0.7), 0.35, 0.65), (0.055, 0.052, 0.036), (0.20, 0.185, 0.125))
    run = t.noise(t.vmath('MULTIPLY', pos, (3.0, 3.0, 0.3)), 1.0, 5.0, 0.6)
    base = t.mix(t.ramp(run, 0.54, 0.66), base, (0.030, 0.024, 0.014))
    t.surface(t.principled(Base_Color=base, Roughness=0.85))
    return t.m


@mats.cached
def cloth():
    t = mats.Tree('rag3')
    pos = t.n('NewGeometry').outputs['Position']
    base = t.mix(t.noise(pos, 3.0, 7.0, 0.7), (0.040, 0.036, 0.026), (0.155, 0.140, 0.105))
    a = t.principled(Base_Color=base, Roughness=0.95)
    b = t.n('BsdfTranslucent', None, Color=base)
    m = t.n('MixShader')
    t.set(m, '0', 0.35)
    t.set(m, '1', a.outputs[0])
    t.set(m, '2', b.outputs[0])
    t.surface(m)
    return t.m


# ------------------------------------------------------------------ walls

class Kit:
    def __init__(self, root, parts, detail):
        self.root, self.parts, self.big = root, parts, detail == 'full'
        self.rng = np.random.default_rng(1894)
        self.bricks = _Bricks(17)
        self.bricks.PALETTE = np.array(((0.128, 0.050, 0.030), (0.098, 0.040, 0.027), (0.060, 0.031, 0.024),
                                        (0.034, 0.025, 0.023), (0.145, 0.085, 0.050)))
        self.mortar, self.stone, self.wood, self.iron = Builder(), Builder(), Builder(), Builder()
        self.glass, self.rooms, self.rags, self.shapes, self.slates = Builder(), Builder(), Builder(), Builder(), Builder()
        self.lead = Builder()

    def tone(self, k=0.24):
        return STONE * self.rng.uniform(1 - k, 1 + k)

    def wall(self, face, u0, u1, v0, v1, wins=(), extra=(), span=None, thick=0.42, real=True):
        """A brick wall with windows: wins are (u, sill, width, height, state)."""
        holes = [(u - w / 2 - 0.05, u + w / 2 + 0.05, s - 0.13, s + h + 0.20) for u, s, w, h, _ in wins] + list(extra)
        cores = [(u - w / 2 - 0.012, u + w / 2 + 0.012, s, s + h + 0.03) for u, s, w, h, _ in wins] + list(extra)
        if real and self.big:
            self.bricks.wall(face, u0, u1, v0, v1, holes, span)
        d = 0.008 if real and self.big else -0.012
        if span is None:
            _slab(self.mortar, face, u0, u1, v0, v1, cores, d, thick, MORTAR if real and self.big else (0.062, 0.030, 0.022))
        else:
            z = v0
            while z < v1:                                               # a gable, in steps
                a, b = span(z + 0.12)
                if b - a > 0.05:
                    _slab(self.mortar, face, a + 0.02, b - 0.02, z, min(z + 0.2, v1), cores, d, thick,
                          MORTAR if real and self.big else (0.062, 0.030, 0.022))
                z += 0.2
        for w in wins:
            self.window(face, *w)

    def course(self, face, u0, u1, v, proud, tall, c=0.03, back=0.12):
        """A run of dressed stones."""
        x = u0
        while x < u1 - 0.01:
            w = min(self.rng.uniform(0.7, 1.5), u1 - x)
            if u1 - x - w < 0.25:
                w = u1 - x
            j = self.rng.normal(0, 0.007)
            _block(self.stone, face, x + w / 2, back / 2 - proud / 2 + j, v + self.rng.normal(0, 0.005),
                   (w - self.rng.uniform(0.006, 0.02), proud + back, tall), self.tone(), c=c * self.rng.uniform(0.7, 1.5),
                   roll=self.rng.normal(0, 0.004))
            x += w

    def quoins(self, face, u, v0, v1, turn, long=0.62, short=0.38, proud=0.05):
        z, j = v0, 0
        while z < v1 - 0.1:
            h = min(0.40, v1 - z)
            w = (long if j % 2 else short) * self.rng.uniform(0.93, 1.05)
            if self.rng.random() > 0.025:                              # now and then one has fallen out
                _block(self.stone, face, u + turn * (w / 2 - 0.03), 0.06 - proud / 2 + self.rng.normal(0, 0.008), z + h / 2,
                       (w, proud + 0.14, h - self.rng.uniform(0.008, 0.02)), self.tone(), c=0.022 * self.rng.uniform(0.6, 1.8),
                       roll=self.rng.normal(0, 0.006))
            z += 0.40
            j += 1

    def corbels(self, face, u0, u1, v, step=0.62):
        for u in np.arange(u0 + step / 2, u1, step):
            if self.rng.random() < 0.05:
                continue
            _block(self.stone, face, u, -0.09, v, (0.20, 0.30, 0.17), self.tone(), c=0.03)
            _block(self.stone, face, u, -0.03, v - 0.15, (0.17, 0.18, 0.15), self.tone(), c=0.045)

    def buttress(self, face, u, v1, w=0.85, d=0.95):
        """A stepped stone-capped buttress."""
        z = 0.0                                                         # its own stone foot
        while z < 0.86:
            h = min(0.44, 0.88 - z)
            for q in (-0.25, 0.25):
                _block(self.stone, face, u + q * (w + 0.2), -d / 2 - 0.05, z + h / 2, ((w + 0.2) / 2 - 0.012, d + 0.24, h - 0.012), self.tone() * 0.85, c=0.035)
            z += 0.44
        steps = ((0.0, v1 * 0.42, 1.0), (v1 * 0.42, v1 * 0.76, 0.66), (v1 * 0.76, v1, 0.36))
        for a, b, k in steps:
            out = d * k
            for side in (-1, 1):                                        # its flanks and front, in brick
                f = _Face(face.p(u + side * w / 2, 0, 0), face.R @ np.array((0, -side, 0)), face.R @ np.array((-side, 0, 0)))
                lo, hi = (0.0, out) if side < 0 else (-out, 0.0)
                f2 = _Face(face.p(u + side * w / 2, 0, 0), face.R @ np.array((0, 1.0, 0)) * (1 if side > 0 else -1),
                           face.R @ np.array((-side, 0, 0)))
                if self.big:
                    self.bricks.wall(f2, *((-out, 0.0) if side > 0 else (0.0, out)), a, b)
            f = _Face(face.p(0, -out, 0), face.R[:, 0], face.R[:, 1])
            if self.big:
                self.bricks.wall(f, u - w / 2, u + w / 2, a, b)
            _slab(self.mortar, face, u - w / 2 + 0.012, u + w / 2 - 0.012, a, b, (), -out + 0.012, 0.1, MORTAR)
            rise = 0.55
            n = 4
            for q in range(n):                                          # weathered set-offs
                o0 = out - (out - d * (0.66 if k == 1.0 else 0.36 if k == 0.66 else 0.0)) * q / n
                _block(self.stone, face, u, -o0 / 2, b + rise * (q + 0.5) / n, (w + 0.08, o0 + 0.07, rise / n + 0.02), self.tone(), c=0.03)

    # ---------------------------------------------------------------- windows

    def window(self, face, u, s, w, h, state):
        """state: 'dark', 'lit', 'dim', 'boarded', 'bricked', 'gone', 'watch' (lit, with somebody in it)."""
        rng = self.rng
        tilt = rng.normal(0, 0.006)
        _block(self.stone, face, u, 0.05, s - 0.075, (w + 0.42, 0.40, 0.15), self.tone(), c=0.03, roll=tilt)
        n = 9
        step = (w + 0.34) / n
        for k in range(n):
            q = (k - 4) / 4.0
            key = k == 4
            if not key and rng.random() < 0.03:
                continue
            _block(self.stone, face, u + (k - 4) * step, 0.075, s + h + 0.12 + 0.10 * (1 - q * q) + (0.03 if key else 0),
                   (step - rng.uniform(0.006, 0.014), 0.24 + (0.05 if key else 0), 0.29 + (0.08 if key else 0)), self.tone(),
                   c=0.018, roll=q * 0.22)
        for side in (-1, 1):                                            # stone jambs, long and short, running back into the wall
            z, j = s, 0
            while z < s + h - 0.02:
                t = min(0.30, s + h - z)
                a = 0.20 if j % 2 else 0.11
                _block(self.stone, face, u + side * (w / 2 + a / 2 - 0.012), 0.17, z + t / 2, (a, 0.37, t - 0.010), self.tone(), c=0.012)
                z += 0.30
                j += 1
        lit = {'lit': 1.0, 'watch': 1.0, 'dim': 0.35}.get(state, 0.0)
        depth, wide, high = 2.3, w + 1.1, h + 0.9
        if state == 'bricked':
            f = _Face(face.p(0, 0.17, 0), face.R[:, 0], face.R[:, 1])
            if self.big:
                self.bricks.wall(f, u - w / 2, u + w / 2, s, s + h)
            _slab(self.mortar, face, u - w / 2, u + w / 2, s, s + h, (), 0.185, 0.40, (0.085, 0.078, 0.064))
            return
        # the room behind: five sides of a box
        lo, hi = 0.42, 0.42 + depth
        q = face.p(np.array((-1, 1, 1, -1, -1, 1, 1, -1)) * wide / 2 + u, np.array((lo, lo, lo, lo, hi, hi, hi, hi)),
                   np.array((-0.45, -0.45, 1, 1, -0.45, -0.45, 1, 1)) * 1.0 * np.array((1, 1, high, high, 1, 1, high, high)) + s)
        self.rooms.add(q, quads=[(4, 5, 6, 7), (0, 4, 7, 3), (5, 1, 2, 6), (0, 1, 5, 4), (3, 7, 6, 2)])
        if lit:
            sick = rng.random()
            col = (1.0, 0.56 + 0.20 * sick, 0.20 + 0.22 * sick)
            at = warp(face.p(np.array([u + rng.uniform(-0.3, 0.3)]), 0.42 + depth * 0.62, np.array([s + h * 0.80])))[0]
            power = 70.0 * lit * w * h / 2.4
            lamp = light('room_light', 'POINT', tuple(at), power, col, self.root, size=0.10)
            lamp.visible_camera = False
            self.parts['rooms'].append((lamp, power))
        if state == 'watch':
            self.watcher(face, u + rng.uniform(-0.1, 0.1) * w, s, rng.choice((-1, 1)), 0.75)
        if state != 'gone':
            self.sash(face, u, s, w, h, state)
        # rags of curtain
        if state in ('lit', 'dim', 'watch', 'dark') and rng.random() < (0.8 if lit else 0.4):
            for side in (-1, 1) if state != 'watch' else (rng.choice((-1, 1)),):
                self.rag(face, u, s, w, h, side)
        if state == 'boarded':
            z = s + 0.10
            while z < s + h - 0.05:
                b = rng.uniform(0.14, 0.24)
                if rng.random() > 0.14:
                    _block(self.wood, face, u + rng.normal(0, 0.05), 0.105 + rng.uniform(0, 0.03), z + b / 2,
                           (w * rng.uniform(0.98, 1.12), 0.028, b - 0.012), V(0.060, 0.050, 0.038) * rng.uniform(0.5, 1.4), c=0.005,
                           roll=rng.normal(0, 0.045))
                z += b
        elif s < 13.0 and state != 'gone':                               # bars, bolted outside
            m = max(3, int(round(w / 0.17)))
            for k in range(m):
                x = u - w / 2 + (k + 0.5) * w / m
                bend = rng.normal(0, 0.05) if rng.random() < 0.10 else 0.0
                path = geo.catmull([face.p(x, 0.035, s - 0.02), face.p(x + bend, 0.035 + abs(bend) * 0.4, s + h * 0.5),
                                    face.p(x, 0.035, s + h + 0.05)], 7)
                sweep(self.iron, path, 0.014, IRON if rng.random() < 0.6 else (0.050, 0.020, 0.009), 7)
            for f in (0.14, 0.50, 0.86):
                _block(self.iron, face, u, 0.035, s + h * f, (w + 0.10, 0.022, 0.050), (0.030, 0.015, 0.008), c=0.004)

    def sash(self, face, u, s, w, h, state):
        rng = self.rng
        paint = V(0.082, 0.080, 0.068) * rng.uniform(0.6, 1.1)
        D = 0.27
        for side in (-1, 1):
            _block(self.wood, face, u + side * (w / 2 - 0.035), D, s + h / 2, (0.07, 0.09, h), paint, c=0.008)
        for z, tall in ((s + 0.045, 0.09), (s + h - 0.035, 0.07), (s + h * 0.5, 0.06)):
            _block(self.wood, face, u, D, z, (w, 0.09, tall), paint, c=0.008)
        cols, rows = 3 if w > 0.9 else 2, 6 if h > 1.9 else 4
        for k in range(1, cols):
            _block(self.wood, face, u - w / 2 + k * w / cols, D + 0.005, s + h / 2, (0.024, 0.05, h), paint, c=0.004)
        for k in range(1, rows):
            if k * 2 != rows:
                _block(self.wood, face, u, D + 0.005, s + h * k / rows, (w, 0.05, 0.022), paint, c=0.004)
        rot = 0.30 if state == 'dark' else 0.10 if state in ('lit', 'dim') else 0.05 if state == 'watch' else 0.45
        for a in range(cols):
            for b in range(rows):
                x0, x1 = u - w / 2 + a * w / cols, u - w / 2 + (a + 1) * w / cols
                z0, z1 = s + b * h / rows, s + (b + 1) * h / rows
                tx, tz = rng.normal(0, 0.012), rng.normal(0, 0.012)
                off = lambda x, z: D + 0.01 + (x - (x0 + x1) / 2) * tx + (z - (z0 + z1) / 2) * tz
                if rng.random() < rot:
                    if rng.random() < 0.55:                              # shards left in the frame
                        cx, cz = rng.uniform(x0, x1), rng.uniform(z0, z1)
                        rim = [(x0, z0), ((x0 + x1) / 2, z0), (x1, z0), (x1, (z0 + z1) / 2), (x1, z1), ((x0 + x1) / 2, z1),
                               (x0, z1), (x0, (z0 + z1) / 2)]
                        for i in range(8):
                            if rng.random() < 0.6:
                                p, q = np.array(rim[i]), np.array(rim[(i + 1) % 8])
                                tip = (p + q) / 2 + (np.array((cx, cz)) - (p + q) / 2) * rng.uniform(0.25, 0.8)
                                tri = np.array([p, q, tip])
                                self.glass.add(face.p(tri[:, 0], off(tri[:, 0], tri[:, 1]), tri[:, 1]), tris=[(0, 1, 2)])
                    continue
                xs, zs = np.array((x0, x1, x1, x0)), np.array((z0, z0, z1, z1))
                self.glass.add(face.p(xs, off(xs, zs), zs), quads=[(0, 1, 2, 3)])

    def rag(self, face, u, s, w, h, side):
        rng = self.rng
        n, m = 26, 9
        wide = w * rng.uniform(0.22, 0.48)
        fall = h * rng.uniform(0.45, 1.0)
        a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij')
        ph = rng.uniform(0, 6.3)
        pinch = 1 - 0.45 * np.sin(a * math.pi) * rng.uniform(0.3, 1.0)
        x = u + side * (w / 2 + 0.03 - b * wide * pinch)
        d = 0.40 + 0.035 * np.sin(b * 19 + ph + a * 1.6) + 0.05 * a
        z = s + h + 0.05 - a * fall * (1 - 0.22 * b * rng.uniform(0.2, 1.4)) - 0.10 * np.sin(b * 7 + ph) * a
        q = geo.grid_faces(n, m)
        q = q[self.rng.random(len(q)) > 0.05 + 0.25 * (np.repeat(np.linspace(0, 1, n - 1), m - 1) ** 4)]
        self.rags.add(face.p(x, d, z).reshape(-1, 3), quads=q)

    def watcher(self, face, u, s, turn, k):
        """A pelican standing in the room, looking out. Only ever seen against the light."""
        d = 0.42 + 0.55
        P = lambda x, dd, z: face.p(u + turn * x * k, d + dd * k, s - 0.45 + z * k * 1.75)
        v, q = geo.ellipsoid((0, 0, 0), (0.36, 0.27, 0.30), nu=14, nv=20)
        self.shapes.add(P(v[:, 0] - 0.12, v[:, 1], v[:, 2] + 0.60), quads=q, color=(0.02, 0.02, 0.02))
        neck = geo.catmull([(0.10, 0, 0.72), (0.27, 0, 0.93), (0.13, 0, 1.13), (0.19, 0, 1.33)], 20)
        T, N, S = geo.frames(neck, (0, 1, 0))
        v, q, tr, _, _ = geo.loft(neck, N, S, np.linspace(0.13, 0.062, 20), np.linspace(0.13, 0.062, 20), np.linspace(0.13, 0.062, 20), 14)
        self.shapes.add(P(v[:, 0], v[:, 1], v[:, 2]), quads=q, tris=tr, color=(0.02, 0.02, 0.02))
        v, q = geo.ellipsoid((0.21, 0, 1.36), (0.105, 0.075, 0.075), nu=12, nv=16)
        self.shapes.add(P(v[:, 0], v[:, 1], v[:, 2]), quads=q, color=(0.02, 0.02, 0.02))
        bill = np.array([(0.27, 0, 1.36), (0.46, 0, 1.25), (0.66, 0, 1.12), (0.72, 0, 1.07)])
        T, N, S = geo.frames(bill)
        v, q, tr, _, _ = geo.loft(bill, N, S, (0.05, 0.036, 0.030, 0.008), (0.032, 0.02, 0.016, 0.008), (0.045, 0.085, 0.030, 0.008), 12)
        self.shapes.add(P(v[:, 0], v[:, 1], v[:, 2]), quads=q, tris=tr, color=(0.02, 0.02, 0.02))

    # ---------------------------------------------------------------- roofs

    def roof(self, a, b, A, Bp, hole=None, moss=0.0):
        """Slates over the quadrilateral eave a-b, ridge A-Bp. hole(points) is True where they have gone."""
        a, b, A, Bp = (np.asarray(p, float) for p in (a, b, A, Bp))
        rng = np.random.default_rng(np.abs(np.round((np.r_[a, A] + 200) * 100)).astype(int).tolist())
        slope = np.linalg.norm((A + Bp) / 2 - (a + b) / 2)
        lap = 0.20
        rows = max(2, int(slope / lap))
        n = norm(np.cross(b - a, (A + Bp) / 2 - (a + b) / 2))
        if n[2] < 0:
            n = -n
        cen, ups, sds, wid, tone = [], [], [], [], []
        for i in range(rows):
            f = i / rows
            L, R = a + (A - a) * f, b + (Bp - b) * f
            W = np.linalg.norm(R - L)
            if W < 0.1:
                continue
            al = (R - L) / W
            up = np.cross(n, al)
            up = up if up[2] > 0 else -up
            x = np.arange(-(i % 2) * 0.15, W, 0.305)
            s0, s1 = np.maximum(x, 0), np.minimum(x + 0.298, W)
            ok = s1 - s0 > 0.05
            s0, s1 = s0[ok], s1[ok]
            cen.append(L + al * ((s0 + s1) / 2)[:, None] + up * 0.16)
            wid.append(s1 - s0)
            ups.append(np.tile(up, (len(s0), 1)))
            sds.append(np.tile(al, (len(s0), 1)))
        cen, wid, ups, sds = np.concatenate(cen), np.concatenate(wid), np.concatenate(ups), np.concatenate(sds)
        m = len(cen)
        patch = geo.fbm(cen, 0.8, 3, 511)
        gone = rng.random(m) < 0.012 + 0.45 * geo.smoothstep(0.66, 0.74, patch)
        if hole is not None:
            gone |= hole(cen + (rng.normal(0, 0.16, (m, 3))))
        slip = (rng.random(m) < 0.02) * rng.uniform(0.04, 0.22, m)
        cen = cen + ups * (rng.normal(0, 0.008, m) - slip)[:, None] + n * (rng.uniform(0.012, 0.030, m) + (rng.random(m) < 0.03) * 0.03)[:, None]
        ry, rz = rng.normal(0, 0.030, m), rng.normal(0, 0.022, m) + (slip > 0) * rng.normal(0, 0.2, m)
        side = norm(sds + ups * rz[:, None] + n * ry[:, None])
        nn = norm(np.tile(n, (m, 1)) - ups * (0.06 + rng.normal(0, 0.02, m))[:, None] * -1.0)
        nn = norm(nn - side * np.sum(nn * side, axis=1, keepdims=True))
        up2 = np.cross(nn, side)
        up2 = np.where((up2 * ups).sum(1, keepdims=True) < 0, -up2, up2)
        hw, hl, ht = wid / 2 - 0.003, 0.185, 0.006
        corner = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], float)
        v = cen[:, None] + side[:, None] * (corner[None, :, :1] * hw[:, None, None]) + up2[:, None] * (corner[None, :, 1:2] * hl) \
            + nn[:, None] * (corner[None, :, 2:] * ht)
        keep = ~gone
        v = v[keep]
        t = np.array((0.034, 0.037, 0.044)) * rng.uniform(0.55, 1.45, (m, 1)) * np.where(rng.random((m, 1)) < 0.06, (1.5, 1.35, 1.2), 1.0)
        t = t[keep]
        q = np.array([(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)])
        if np.linalg.det(np.stack([side[0], up2[0], nn[0]])) < 0:
            q = q[:, ::-1]
        qq = (q[None] + np.arange(len(v))[:, None, None] * 8).reshape(-1, 4)
        self.slates.add(v.reshape(-1, 3), quads=qq, color=np.repeat(t, 8, axis=0))
        # boarding underneath, open where the hole is, and the rafters that show through
        nu, nv = max(2, int(np.linalg.norm(b - a) / 0.45)), max(2, int(slope / 0.45))
        g, h = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij')
        grid = (a + (b - a) * g[..., None]) * (1 - h[..., None]) + (A + (Bp - A) * g[..., None]) * h[..., None] - n * 0.02
        cells = geo.grid_faces(nu + 1, nv + 1)
        if hole is not None:
            flat = grid.reshape(-1, 3)
            cells = cells[~hole(flat[cells].mean(1))]
            for i in range(nu + 1):
                p0, p1 = grid[i, 0] - n * 0.10, grid[i, -1] - n * 0.10
                if np.linalg.norm(p1 - p0) > 0.3 and rng.random() > 0.12:
                    rod(self.wood, p0, p1, 0.055, V(0.030, 0.024, 0.017), 5)
        self.slates.add(grid.reshape(-1, 3), quads=cells, color=(0.007, 0.007, 0.008))

    def ridge(self, a, b, iron=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        rng = self.rng
        x = 0.0
        while x < L:
            if rng.random() > 0.03:
                c = a + d * (x + 0.22)
                rot = np.stack([d, np.cross((0, 0, 1), d), (0, 0, 1)], axis=1) if abs(d[2]) < 0.05 else None
                if rot is not None:
                    block(self.slates, c + (0, 0, 0.05), (0.43, 0.26, 0.13), V(0.050, 0.030, 0.024) * rng.uniform(0.5, 1.2), rot=rot, c=0.05)
            x += 0.45
        if iron:
            x = 0.3
            while x < L - 0.2:
                if rng.random() > 0.22:
                    c = a + d * x + (0, 0, 0.10)
                    tip = c + (rng.normal(0, 0.03), rng.normal(0, 0.03), rng.uniform(0.38, 0.50))
                    rod(self.iron, c, tip, 0.011, IRON, 5)
                    v, q = geo.ellipsoid(c + (0, 0, 0.27), (0.045, 0.045, 0.045), nu=6, nv=8)
                    self.iron.add(v, q, color=IRON)
                x += 0.24

    def chimney(self, x, y, base, top, w=1.5, d=0.95, pots=4):
        if self.big:
            self.bricks.wall(_Face((0, y, 0), (1, 0, 0), (0, 1, 0)), x - w / 2, x + w / 2, base, top)
            self.bricks.wall(_Face((x + w / 2, 0, 0), (0, 1, 0), (-1, 0, 0)), y, y + d, base, top)
            self.bricks.wall(_Face((x - w / 2, 0, 0), (0, -1, 0), (1, 0, 0)), -y - d, -y, base, top)
        v, q = geo.box((x, y + d / 2, (base + top) / 2), (w - 0.03, d - 0.03, top - base))
        self.mortar.add(v, q, color=(0.045, 0.028, 0.022))
        for z, o, tall in ((top - 0.55, 0.10, 0.12), (top - 0.08, 0.14, 0.12), (top + 0.05, 0.24, 0.14)):
            block(self.stone, (x, y + d / 2, z), (w + o * 2, d + o * 2, tall), self.tone(), c=0.03)
        for k in range(pots):
            if self.rng.random() < 0.2:
                continue
            h = self.rng.uniform(0.55, 1.15)
            r = 0.14
            px = x + (k - (pots - 1) / 2) * w / pots
            z = top + 0.10
            revolve(self.stone, ((z, r), (z + h, r * 0.80), (z + h + 0.05, r * 1.1), (z + h + 0.10, r * 0.8), (z + h + 0.02, r * 0.55)),
                    (px, y + d / 2), V(0.095, 0.048, 0.030) * self.rng.uniform(0.6, 1.2), 14)

    def gable(self, face, um, half, v0, rise, wins=(), extra=(), depth=9.0, back=1.0):
        """A steep gable on the wall below, its coping, and the roof running back behind it."""
        self.wall(face, um - half, um + half, v0, v0 + rise, wins, extra,
                  span=lambda v: (um - half * (1 - (v - v0) / rise), um + half * (1 - (v - v0) / rise)))
        for side in (-1, 1):
            n = int(math.hypot(half, rise) / 0.8)
            for k in range(n):                                         # coping stones up the slope
                f = (k + 0.5) / n
                ang = math.atan2(rise, half)
                _block(self.stone, face, um + side * half * (1 - f) + side * 0.05, 0.02, v0 + rise * f + 0.10,
                       (0.82, 0.62, 0.17), self.tone(), c=0.03, roll=side * ang)
            _block(self.stone, face, um + side * (half + 0.10), -0.02, v0 + 0.05, (0.75, 0.66, 0.55), self.tone(), c=0.05)
        top = face.p(um, 0.05, v0 + rise)
        revolve(self.stone, ((top[2] - 0.1, 0.24), (top[2] + 0.35, 0.17), (top[2] + 0.45, 0.30), (top[2] + 0.62, 0.30), (top[2] + 0.72, 0.13),
                             (top[2] + 1.5, 0.07), (top[2] + 1.62, 0.16), (top[2] + 1.78, 0.15), (top[2] + 2.15, 0.01)), top[:2], self.tone(), 14)


def gargoyle(K, at, out):
    """A stone pelican leaning off a corner, bill open, rain running out of it."""
    at, out = np.asarray(at, float), norm(np.asarray(out, float))
    side = np.cross((0, 0, 1.0), out)
    M = np.stack([out, side, (0, 0, 1.0)], axis=1)
    P = lambda v: at + (np.asarray(v) * 1.9) @ M.T
    c = K.tone(0.1) * 0.8
    v, q = geo.ellipsoid((0.05, 0, 0), (0.42, 0.20, 0.21), geo.rot_y(-0.25), 14, 18)
    K.stone.add(P(v), quads=q, color=c)
    neck = geo.catmull([(0.30, 0, 0.10), (0.52, 0, 0.22), (0.60, 0, 0.42), (0.74, 0, 0.47)], 16)
    v, q, t = geo.tube(neck, np.linspace(0.13, 0.075, 16), 12)
    K.stone.add(P(v), q, t, color=c)
    v, q = geo.ellipsoid((0.80, 0, 0.47), (0.12, 0.09, 0.09), nu=10, nv=14)
    K.stone.add(P(v), quads=q, color=c)
    for a, r in (((1.38, 0, 0.50), (0.030, 0.045)), ((1.28, 0, 0.17), (0.035, 0.040))):
        v, q, t = geo.tube(geo.catmull([(0.84, 0, 0.45), tuple((np.array((0.84, 0, 0.45)) + a) / 2 + (0, 0, 0.01)), a], 10),
                           np.linspace(0.062, 0.018, 10), 10)
        K.stone.add(P(v), q, t, color=c)
    for s in (-1, 1):                                                   # folded wings
        v, q = geo.ellipsoid((-0.08, s * 0.17, 0.05), (0.42, 0.055, 0.17), geo.rot_y(-0.25), 10, 14)
        K.stone.add(P(v), quads=q, color=c)


def coat(K, face, u0, u1, v0, v1, holes, seed, level=0.50, res=0.055):
    """Lime render over the brick, most of it blown off. A thin skin that feathers out at its broken edges."""
    if not K.big:
        return
    us, vs = np.arange(u0, u1, res), np.arange(v0, v1, res)
    U, W = np.meshgrid(us, vs, indexing='ij')
    p = np.stack([U.ravel(), W.ravel()], axis=1)
    m = geo.fbm(p, 0.20, 6, seed, 0.60) + (geo.fbm(p, 2.6, 3, seed + 9) - 0.5) * 0.10
    m = m - 0.10 * geo.smoothstep(v0 + 0.5, v0 + 3.0, p[:, 1]) * 0 - level
    for a, b, c, d in holes:                                            # it has gone first round the openings
        dx = np.maximum(np.maximum(a - 0.10 - p[:, 0], p[:, 0] - b - 0.10), 0)
        dz = np.maximum(np.maximum(c - 0.10 - p[:, 1], p[:, 1] - d - 0.25), 0)
        m = np.minimum(m, np.hypot(dx, dz) * 0.35 - 0.015)
    thick = 0.030 * geo.smoothstep(0.0, 0.020, m) - 0.004
    pts = face.p(p[:, 0], -thick - (geo.fbm(p, 1.4, 3, seed + 3) - 0.5) * 0.014, p[:, 1])
    q = geo.grid_faces(len(us), len(vs))
    q = q[(m[q] > -0.004).all(1)]
    used = np.unique(q)
    back = np.full(len(p), -1)
    back[used] = np.arange(len(used))
    geo.mesh_obj('render', warp(pts[used]), back[q], mat=render_coat(), parent=K.root, rest=False,
                 attrs={'edge': (1 - geo.smoothstep(0.004, 0.030, m[used]), 'FLOAT')})


def build(root, detail='full'):
    parts = dict(rooms=[], lamps=[])
    K = Kit(root, parts, detail)
    X, Y = (1, 0, 0), (0, 1, 0)

    # ================================================================ the tower
    T = _Face((0, -0.3, 0), X, Y)
    th = 3.6
    tw = [(-1.25, 5.7, 0.95, 2.7, 'dark'), (1.25, 5.7, 0.95, 2.7, 'watch'), (-1.25, 10.3, 0.95, 2.5, 'dim'),
          (1.25, 10.3, 0.95, 2.5, 'dark'), (0.0, 15.0, 1.05, 2.6, 'dark')]
    bell = [(u - 0.52, u + 0.52, 25.2, 29.0) for u in (-1.9, 0.0, 1.9)]
    K.wall(T, -th, th, 0.0, 30.4, tw, [(-1.15, 1.15, -0.1, 3.05), *bell], thick=0.285)
    for sx in (-1, 1):
        f = _Face((sx * th, 0, 0), (0, sx, 0), (-sx, 0, 0))
        lo, hi = (-0.3, 6.9) if sx > 0 else (-6.9, 0.3)
        b2 = [(sx * y - 0.52, sx * y + 0.52, 25.2, 29.0) for y in (1.4, 3.3, 5.2)]
        K.wall(f, lo, hi, 0.0, 30.4, (), b2)
        for a, b, c, d in b2:
            louvre(K, f, (a + b) / 2, c, b - a, d - c)
    K.wall(_Face((0, 6.9, 0), (-1, 0, 0), (0, -1, 0)), -th, th, 14.0, 30.4, real=False)
    for a, b, c, d in bell:
        louvre(K, T, (a + b) / 2, c, b - a, d - c)
    for sx in (-1, 1):                                                  # stepped corner buttresses either side of the door
        K.buttress(T, sx * (th - 0.40), 13.6, 0.95, 1.15)
        K.quoins(T, sx * th, 14.6, 30.0, -sx)
        fs = _Face((sx * th, 0, 0), (0, sx, 0), (-sx, 0, 0))
        K.quoins(fs, sx * -0.3, 14.6, 30.0, sx)
        K.quoins(fs, sx * 6.9, 14.6, 30.0, -sx)
    for v, o, tall in ((4.55, 0.13, 0.20), (9.2, 0.11, 0.18), (14.2, 0.13, 0.22), (18.7, 0.15, 0.24), (24.2, 0.15, 0.24), (30.3, 0.24, 0.30), (30.62, 0.42, 0.24)):
        cut = 1.9 if v < 5 else 0
        for a, b in ((-th - o, th + o),):
            K.course(T, a, b, v, o, tall)
        for sx in (-1, 1):
            fs = _Face((sx * th, 0, 0), (0, sx, 0), (-sx, 0, 0))
            lo, hi = (-0.3 - o, 6.9 + o) if sx > 0 else (-6.9 - o, 0.3 + o)
            K.course(fs, lo, hi, v, o, tall)
    K.corbels(T, -th, th, 30.02)
    # parapet, pinnacles, gargoyles, spire
    ex, ey, cy = th + 0.35, 3.95, 3.3
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * (th + 0.05), cy + sy * 3.65
            block(K.stone, (px, py, 31.6), (0.95, 0.95, 1.9), K.tone(), c=0.04)
            for q in range(7):                                          # crocketed spirelet
                k = 1 - q / 7
                block(K.stone, (px, py, 32.6 + q * 0.42), (0.84 * k + 0.08, 0.84 * k + 0.08, 0.43), K.tone(), c=0.05)
                for a in range(4):
                    d = V(math.cos(a * math.pi / 2 + math.pi / 4), math.sin(a * math.pi / 2 + math.pi / 4), 0)
                    v, qd = geo.ellipsoid(V(px, py, 32.75 + q * 0.42) + d * (0.62 * k + 0.08), (0.10, 0.10, 0.12), nu=6, nv=8)
                    K.stone.add(v, qd, color=K.tone())
            gargoyle(K, (px + sx * 0.35, py + sy * 0.35, 30.3), (sx, sy, -0.12))
    base, apex = 31.0, (0.0, cy, 46.0)
    c = [(-ex + 0.5, cy - ey + 0.5, base), (ex - 0.5, cy - ey + 0.5, base), (ex - 0.5, cy + ey - 0.5, base), (-ex + 0.5, cy + ey - 0.5, base)]
    bite = lambda p: (np.linalg.norm((p - V(1.5, 0.9, 37.0)) / V(1.5, 1.6, 2.1), axis=1) < 1.0 + 0.25 * np.sin(p[:, 2] * 5))
    for i in range(4):
        K.roof(c[i], c[(i + 1) % 4], apex, apex, hole=bite if i in (0, 1) else None)
        sweep(K.lead, [c[i], apex], 0.075, (0.020, 0.022, 0.027), 6)
    revolve(K.iron, ((45.7, 0.20), (46.1, 0.10), (46.3, 0.25), (46.5, 0.06), (49.4, 0.02)), (0.0, cy), IRON, 14)
    rod(K.iron, (-0.8, cy, 48.0), (0.8, cy, 48.0), 0.025, IRON)
    rod(K.iron, (0, cy - 0.8, 47.7), (0, cy + 0.8, 47.7), 0.025, IRON)
    clock(K, T, 21.4, 1.65)

    # ================================================================ gabled blocks, wings, pavilions
    states = np.random.default_rng(31)

    def st(force=None):
        return force or states.choice(('dark', 'dark', 'dark', 'boarded', 'bricked', 'gone'), p=(0.30, 0.25, 0.17, 0.13, 0.07, 0.08))

    for sx in (-1, 1):
        # ---- the block beside the tower
        C = _Face((0, 0.9, 0), X, Y)
        lo, hi = (3.6, 17.0) if sx > 0 else (-17.0, -3.6)
        force = {(-1, 1, 0): 'dim', (1, 0, 1): 'dark', (1, 2, 1): 'lit', (-1, 0, 2): 'dark', (-1, 2, 1): 'watch', (1, 0, 0): 'boarded'}
        wins = [(sx * u, s, 1.15, h, st(force.get((sx, i, j)))) for i, u in enumerate((6.0, 10.3, 14.6))
                for j, (s, h) in enumerate(((1.15, 2.35), (5.6, 2.5), (10.0, 2.2)))]
        K.wall(C, lo, hi, 0.0, 14.6, wins)
        coat(K, C, lo + 0.7, hi - 0.7, 0.9, 13.9, [(u - w / 2, u + w / 2, s, s + h) for u, s, w, h, _ in wins], 521 + sx, 0.50)
        um = sx * 10.3
        K.gable(C, um, 6.9, 14.6, 10.2, [(um, 16.4, 1.1, 2.2, 'dim' if sx < 0 else 'gone')])
        e0, e1 = um - 7.1, um + 7.1
        for e in (e0, e1):
            K.roof((e, 1.0, 14.5), (e, 24.0, 14.5), (um, 1.0, 24.8), (um, 24.0, 24.8),
                   hole=None if sx < 0 or e == e0 else (lambda p: np.linalg.norm((p - V(15.6, 7.0, 17.0)) / V(3.0, 2.6, 2.4), axis=1) < 1.0 + 0.2 * np.sin(p[:, 1] * 4)))
        K.ridge((um, 1.6, 24.8), (um, 24.0, 24.8))
        ret = _Face((sx * 17.0, 0, 0), (0, sx, 0), (-sx, 0, 0))
        K.wall(ret, *((0.9, 4.2) if sx > 0 else (-4.2, -0.9)), 0.0, 14.6)
        K.wall(ret, *((4.2, 24.0) if sx > 0 else (-24.0, -4.2)), 9.0, 14.6, real=False)
        K.quoins(C, sx * 17.0, 1.1, 14.2, -sx)
        for v, o, tall in ((0.95, 0.09, 0.16), (4.75, 0.10, 0.18), (9.2, 0.10, 0.18), (14.3, 0.18, 0.24)):
            K.course(C, lo, hi + (0.1 if sx > 0 else 0), v, o, tall)
        K.corbels(C, lo + 0.2, hi - 0.2, 14.02)
        plinth(K, C, lo, hi, 0.88)
        for u in (8.15, 12.45):
            K.buttress(C, sx * u, 9.0, 0.62, 0.70)

        # ---- the wing
        W = _Face((0, 4.2, 0), X, Y)
        lo, hi = (17.0, 40.0) if sx > 0 else (-40.0, -17.0)
        force = {(1, 3, 1): 'lit', (-1, 1, 2): 'dim', (-1, 4, 0): 'watch', (1, 5, 0): 'dim'}
        wins = [(sx * (19.2 + 3.72 * i), s, 1.1, h, st(force.get((sx, i, j)))) for i in range(6)
                for j, (s, h) in enumerate(((1.15, 2.2), (5.2, 2.2), (9.2, 1.9)))]
        K.wall(W, lo, hi, 0.0, 12.2, wins)
        coat(K, W, lo + 0.2, hi - 0.2, 0.9, 11.6, [(u - w / 2, u + w / 2, s, s + h) for u, s, w, h, _ in wins], 541 + sx, 0.535, 0.075)
        for v, o, tall in ((0.95, 0.08, 0.15), (4.5, 0.09, 0.16), (8.5, 0.09, 0.16), (12.0, 0.17, 0.22)):
            K.course(W, lo, hi, v, o, tall)
        K.corbels(W, lo + 0.2, hi - 0.2, 11.74)
        plinth(K, W, lo, hi, 0.88)
        fallen = (lambda p: np.linalg.norm((p - V(29.5, 7.6, 16.0)) / V(4.2, 3.0, 3.4), axis=1) < 1.0 + 0.16 * np.sin(p[:, 0] * 3.1) + 0.1 * np.sin(p[:, 2] * 7)) if sx > 0 else None
        K.roof((lo, 4.0, 12.1), (hi, 4.0, 12.1), (lo, 11.0, 21.4), (hi, 11.0, 21.4), hole=fallen)
        K.roof((hi, 18.0, 12.1), (lo, 18.0, 12.1), (hi, 11.0, 21.4), (lo, 11.0, 21.4))
        K.ridge((lo, 11.0, 21.4), (hi, 11.0, 21.4))
        K.wall(_Face((0, 18.0, 0), (-1, 0, 0), (0, -1, 0)), -hi, -lo, 0.0, 12.2, real=False)
        for i in (0, 2, 4):                                              # dormers
            if sx > 0 and i == 2:
                continue
            u = sx * (21.06 + 3.72 * i)
            D = _Face((0, 5.0, 0), X, Y)
            K.wall(D, u - 0.95, u + 0.95, 13.0, 15.4, [(u, 13.35, 0.85, 1.5, 'gone' if i == 4 else 'dark')])
            for q in (-1, 1):
                K.roof((u + q * 1.12, 4.85, 15.3), (u + q * 1.12, 8.6, 15.3), (u, 4.85, 17.0), (u, 8.6, 17.0))
                v, qd = geo.box((u + q * 0.93, 6.6, 14.2), (0.06, 3.2, 2.4))
                K.lead.add(v, qd, color=(0.022, 0.024, 0.028))
            K.mortar.add(np.array([(u - 1.0, 4.96, 15.35), (u + 1.0, 4.96, 15.35), (u, 4.96, 16.95)]), tris=[(0, 1, 2)], color=(0.05, 0.028, 0.02))
            for q in (-1, 1):
                sweep(K.wood, [(u + q * 1.18, 4.80, 15.25), (u, 4.80, 17.08)], 0.07, V(0.05, 0.047, 0.040), 6)

        # ---- the end pavilion
        P = _Face((0, 0.4, 0), X, Y)
        lo, hi = (40.0, 52.0) if sx > 0 else (-52.0, -40.0)
        force = {(-1, 1, 1): 'lit', (1, 0, 2): 'dim'}
        wins = [(sx * u, s, 1.15, h, st(force.get((sx, i, j)))) for i, u in enumerate((42.7, 46.0, 49.3))
                for j, (s, h) in enumerate(((1.15, 2.35), (5.6, 2.5), (10.0, 2.2)))]
        K.wall(P, lo, hi, 0.0, 14.6, wins)
        coat(K, P, lo + 0.6, hi - 0.6, 0.9, 13.9, [(u - w / 2, u + w / 2, s, s + h) for u, s, w, h, _ in wins], 561 + sx, 0.53, 0.075)
        um = sx * 46.0
        K.gable(P, um, 6.2, 14.6, 9.6, [(um, 16.4, 1.1, 2.0, 'gone')])
        for e in (um - 6.4, um + 6.4):
            K.roof((e, 0.5, 14.5), (e, 21.0, 14.5), (um, 0.5, 24.2), (um, 21.0, 24.2))
        K.ridge((um, 1.1, 24.2), (um, 21.0, 24.2))
        for side, real in ((sx * 40.0, True), (sx * 52.0, True)):
            out = 1 if side > um else -1
            f = _Face((side, 0, 0), (0, out, 0), (-out, 0, 0))
            y1 = 4.2 if abs(side) < 45 else 21.0
            w2 = [] if y1 < 5 else [(out * y, s, 1.1, h, st()) for y in (4.0, 8.0, 12.0, 16.0) for s, h in ((1.15, 2.35), (5.6, 2.5), (10.0, 2.2))]
            K.wall(f, *((0.4, y1) if out > 0 else (-y1, -0.4)), 0.0, 14.6, w2)
            if y1 > 5:
                for v, o, tall in ((0.95, 0.09, 0.16), (4.75, 0.10, 0.18), (9.2, 0.10, 0.18), (14.3, 0.18, 0.24)):
                    K.course(f, *((0.4, y1) if out > 0 else (-y1, -0.4)), v, o, tall)
        K.wall(_Face((0, 21.0, 0), (-1, 0, 0), (0, -1, 0)), -hi, -lo, 0.0, 14.6, real=False)
        for v, o, tall in ((0.95, 0.09, 0.16), (4.75, 0.10, 0.18), (9.2, 0.10, 0.18), (14.3, 0.18, 0.24)):
            K.course(P, lo, hi, v, o, tall)
        K.corbels(P, lo + 0.2, hi - 0.2, 14.02)
        plinth(K, P, lo, hi, 0.88)
        K.quoins(P, sx * 40.0, 1.1, 14.2, sx)
        # its turret
        tc, tr = (sx * 52.0, 0.4), 2.1
        R = Round(tc, tr)
        full = tr * math.pi
        slit = [(tr * a, s, 0.42, 1.7, 'dark') for a in (-0.75, 0.75) for s in (3.0, 7.6, 12.2, 16.0)]
        cut = [(u - w / 2, u + w / 2, s, s + h) for u, s, w, h, _ in slit]
        if K.big:
            K.bricks.wall(R, -full, full, 0.0, 18.6, cut)
        revolve(K.mortar, ((0.0, tr - 0.015), (18.6, tr - 0.015)), tc, MORTAR, 60)
        for u, s, w, h, _ in slit:
            q = R.p(np.array((-1, 1, 1, -1)) * w / 2 + u, -0.004, np.array((s, s, s + h, s + h)))
            K.shapes.add(q, quads=[(0, 1, 2, 3)], color=(0.002, 0.002, 0.002))
            for k in range(3):
                x = u + (k - 1) * 0.12
                rod(K.iron, R.p(x, -0.03, s), R.p(x, -0.03, s + h), 0.012, IRON, 6)
        for v, o, tall in ((0.45, 0.10, 0.9), (4.75, 0.10, 0.18), (9.2, 0.10, 0.18), (14.3, 0.16, 0.24), (18.5, 0.26, 0.30)):
            for k in range(14):
                a = geo.TAU * k / 14
                block(K.stone, (tc[0] + (tr + o / 2 - 0.05) * math.cos(a), tc[1] + (tr + o / 2 - 0.05) * math.sin(a), v),
                      (o + 0.14, geo.TAU * tr / 14 + 0.02, tall), K.tone(), rot=geo.rot_z(a), c=0.03)
        for k in range(16):
            a0, a1 = geo.TAU * k / 16, geo.TAU * (k + 1) / 16
            p = lambda a: (tc[0] + (tr + 0.35) * math.cos(a), tc[1] + (tr + 0.35) * math.sin(a), 18.55)
            K.roof(p(a0), p(a1), (*tc, 27.2), (*tc, 27.2))
        revolve(K.iron, ((26.9, 0.16), (27.3, 0.10), (27.5, 0.20), (27.7, 0.05), (29.6, 0.015)), tc, IRON, 12)

        # ---- stacks
        for x, y, top, w in ((5.4, 12.0, 27.5, 1.9), (15.2, 14.0, 26.5, 1.7), (22.5, 11.6, 25.6, 1.8), (32.6, 11.6, 26.0, 2.2), (39.2, 8.0, 27.0, 1.8), (50.2, 10.0, 26.8, 1.7)):
            K.chimney(sx * x, y, 14.0, top + states.uniform(-0.6, 0.6), w)
        # ---- gutters and downpipes, some hanging
        for u, y, top in ((17.35, 0.9, 14.0), (3.95, 0.9, 14.0), (28.35, 4.2, 11.7), (39.6, 4.2, 11.7), (40.4, 0.4, 14.0)):
            x = sx * u
            pts = [(x, y - 0.13, 0.1), (x, y - 0.13, top * 0.5), (x, y - 0.13, top)]
            if states.random() < 0.35:
                pts = [(x, y - 0.13, top), (x + 0.03, y - 0.15, top * 0.72), (x + states.uniform(-0.6, 0.6), y - 0.45, top * 0.42)]
            sweep(K.iron, geo.catmull(pts, 14), 0.062, (0.020, 0.018, 0.016), 10)
            block(K.iron, (x, y - 0.18, top + 0.08), (0.34, 0.28, 0.30), (0.022, 0.018, 0.015), c=0.05)

    porch(K, T, parts)
    creeper(K)
    # ================================================================ emit
    b = K.bricks
    if b.verts:
        v, c = np.concatenate(b.verts), np.concatenate(b.cols)
        n = len(v)
        # bricks that have spalled or fallen out, in patches
        cen = v.mean(1)
        bad = geo.fbm(cen, 0.9, 4, 531)
        out = (bad > 0.665) & (np.random.default_rng(5).random(n) < 0.5) & ~((np.abs(cen[:, 0]) < 1.7) & (cen[:, 2] < 4))
        c = c * (0.55 + 0.9 * geo.fbm(cen, 0.35, 4, 532))[:, None, None]
        v, c = v[~out], c[~out]
        n = len(v)
        one = [(8, 9, 10, 11)]
        for lo in (0, 4):
            one += [(lo + k, lo + (k + 1) % 4, lo + 4 + (k + 1) % 4, lo + 4 + k) for k in range(4)]
        quads = (np.array(one)[None] + np.arange(n)[:, None, None] * 12).reshape(-1, 4)
        geo.mesh_obj('bricks', warp(v.reshape(-1, 3)), quads, color=c.reshape(-1, 3), mat=brick(), parent=root, smooth=False, rest=False)
        print('bricks %d' % n, flush=True)
    put(K.mortar, 'mortar', brick() if not K.big else isle_masonry('mortar'), root)
    put(K.stone, 'stonework', stonework(), root)
    put(K.slates, 'slates', slate(), root)
    put(K.wood, 'joinery', isle_surf('wood3', 0.62, 55.0, 0.004, streak=0.6, mottle=0.6), root)
    put(K.iron, 'ironwork', isle_surf('wrought3', 0.46, 70.0, 0.0030, metal=0.5, streak=0.3, mottle=0.6), root)
    put(K.lead, 'lead', isle_surf('lead3', 0.42, 20.0, 0.004, metal=0.4, streak=0.4, mottle=0.5), root)
    put(K.rooms, 'rooms', room_wall(), root)
    put(K.rags, 'rags', cloth(), root, True)
    put(K.shapes, 'shapes', mats.vcol('shape3', 0.9, 60.0, 0.002), root, True)
    g = put(K.glass, 'panes', pane(), root)
    g.visible_shadow = False
    return parts


def creeper(K):
    """The ivy died years ago. Its stems are still on the wall."""
    if not K.big:
        return
    B, Lf = Builder(), Builder()
    rng = np.random.default_rng(909)
    faces = {'c': _Face((0, 0.9, 0), (1, 0, 0), (0, 1, 0)), 'w': _Face((0, 4.2, 0), (1, 0, 0), (0, 1, 0)), 'p': _Face((0, 0.4, 0), (1, 0, 0), (0, 1, 0))}

    def climb(face, u, v, ang, r, left, lo, hi, top, level):
        pts = [(u, v)]
        curl = 0.0
        while left > 0 and r > 0.0018:
            curl = curl * 0.82 + rng.normal(0, 0.16)
            ang += curl * 0.35 - (ang - math.pi / 2) * 0.05
            u, v = u + math.cos(ang) * 0.13, v + math.sin(ang) * 0.13
            left -= 0.13
            if not (lo < u < hi and 0.05 < v < top):
                break
            pts.append((u, v))
            if rng.random() < (0.16 if level < 3 else 0.09) and level < 5:
                climb(face, u, v, ang + rng.choice((-1, 1)) * rng.uniform(0.5, 1.2), r * rng.uniform(0.40, 0.66), left * rng.uniform(0.25, 0.65), lo, hi, top, level + 1)
            r *= 0.988
        if len(pts) < 3:
            return
        p = np.array(pts)
        off = 0.045 + 0.5 * r + 0.018 * (geo.noise(p, 2.0, 33) - 0.3)
        P = face.p(p[:, 0], -off, p[:, 1])
        v_, q, t = geo.tube(P, np.linspace(r * 1.25, r * 0.6, len(P)), 8 if r > 0.012 else 5 if r > 0.005 else 3)
        B.add(v_, q, t, color=V(0.040, 0.034, 0.026) * rng.uniform(0.6, 1.4))
        if level > 1:                                                    # a few leaves never fell
            for i in np.flatnonzero(rng.random(len(p)) < 0.20):
                c = P[i] + face.R @ V(rng.normal(0, 0.05), -rng.uniform(0.0, 0.05), -0.03)
                R = geo.rot_z(rng.normal(0, 0.6)) @ geo.rot_x(rng.normal(-0.2, 0.4)) @ geo.rot_y(rng.normal(0, 0.8))
                s_ = rng.uniform(0.025, 0.060)
                leaf = np.array([(0, 0, 0), (-0.8, -0.25, -0.7), (0, 0.05, -1.9), (0.8, -0.25, -0.7), (0, 0.12, -0.8)]) * s_
                Lf.add(c + leaf @ R.T @ face.R.T, tris=[(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color=V(0.034, 0.018, 0.009) * rng.uniform(0.4, 1.5))

    for key, u, lo, hi, top, n, big in (('c', -14.8, -16.9, -3.9, 23.0, 5, 0.055), ('c', -6.3, -16.9, -3.9, 15.0, 3, 0.036), ('c', 16.2, 3.9, 16.9, 13.0, 3, 0.040),
                                        ('w', -24.0, -39.8, -17.2, 12.0, 4, 0.045), ('w', 33.5, 17.2, 39.8, 12.0, 4, 0.045), ('p', 43.6, 40.1, 49.8, 15.0, 3, 0.040)):
        for k in range(n):
            climb(faces[key], u + rng.normal(0, 0.35), 0.02, math.pi / 2 + rng.normal(0, 0.4), big * rng.uniform(0.6, 1.1), top * rng.uniform(0.8, 1.5), lo, hi, top, 0)
    put(B, 'creeper', isle_surf('stem3', 0.62, 60.0, 0.004, streak=0.3, mottle=0.6), K.root, True)
    put(Lf, 'dead_leaves', isle_surf('deadleaf', 0.70, 50.0, 0.003, mottle=0.7), K.root)


def plinth(K, face, u0, u1, top):
    z = 0.0
    while z < top - 0.05:
        h = min(0.44, top - z)
        x = u0
        while x < u1 - 0.01:
            w = min(K.rng.uniform(0.6, 1.3), u1 - x)
            if u1 - x - w < 0.25:
                w = u1 - x
            _block(K.stone, face, x + w / 2, 0.02 + K.rng.normal(0, 0.010), z + h / 2, (w - 0.014, 0.26, h - 0.012), K.tone() * 0.85,
                   c=0.03 * K.rng.uniform(0.6, 1.6))
            x += w
        z += h


def louvre(K, face, u, s, w, h):
    """A belfry opening: slanting slates in a stone frame, a few of them gone."""
    q = face.p(np.array((-1, 1, 1, -1)) * w / 2 + u, 0.40, np.array((s, s, s + h, s + h)))
    K.shapes.add(q, quads=[(0, 1, 2, 3)], color=(0.002, 0.002, 0.002))
    for side in (-1, 1):
        _block(K.stone, face, u + side * (w / 2 + 0.07), 0.03, s + h / 2, (0.18, 0.32, h), K.tone(), c=0.03)
        for k in range(5):                                              # a pointed head
            f = k / 5
            _block(K.stone, face, u + side * (w / 2 + 0.05) * (1 - f) ** 0.7, 0.02, s + h - 0.35 + 0.95 * f, (0.30, 0.34, 0.26), K.tone(), c=0.04,
                   roll=side * (0.5 + 0.4 * f))
    z = s + 0.12
    while z < s + h - 0.1:
        if K.rng.random() > 0.16:
            a = K.rng.normal(0, 0.05)
            v, qd = geo.box((0, 0, 0), (w, 0.30, 0.022), geo.rot_x(0.75))
            v = v @ geo.rot_y(a).T
            K.wood.add(face.p(v[:, 0] + u, v[:, 1] + 0.18, v[:, 2] + z), qd, color=V(0.040, 0.040, 0.040) * K.rng.uniform(0.6, 1.3))
        z += 0.235


def clock(K, face, v, r):
    o = face.p(0, 0, v)
    y = o[1] - 0.05
    n = 64
    _block(K.stone, face, 0, 0.0, v, (r * 2.5, 0.10, r * 2.5), K.tone(0.05), c=0.03)
    a = np.linspace(0, geo.TAU, n, endpoint=False)
    disc = np.stack([r * np.cos(a), np.full(n, y - 0.02), v + r * np.sin(a)], axis=1)
    disc = np.vstack([disc, (0, y - 0.02, v)])
    geo.mesh_obj('clockface', warp(disc), f3=[(i, (i + 1) % n, n) for i in range(n)], mat=dial(), parent=K.root, rest=False)
    B = Builder()
    for q, thick in ((r * 1.07, 0.13), (r * 0.70, 0.020), (r * 0.95, 0.018)):
        ring = [(q * math.cos(b), y - 0.035, v + q * math.sin(b)) for b in np.linspace(0, geo.TAU, 73)]
        sweep(K.stone if q > r else B, ring, thick, K.tone() if q > r else (0.008, 0.008, 0.008), 8)
    for i, num in enumerate(('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        b = geo.TAU * i / 12
        up, right = (math.sin(b), 0.0, math.cos(b)), (math.cos(b), 0.0, -math.sin(b))
        if i != 4:                                                      # the IIII has fallen off
            serif(B, num, r * 0.20, (r * 0.82 * up[0], y - 0.03, v + r * 0.82 * up[2]), (0.006, 0.005, 0.004), right=right, up=up,
                  depth=0.02, max_width=r * 0.30)
    for b, length, width in ((3.52, 0.88, 0.05), (0.30, 0.55, 0.07)):
        d, s = np.array((math.sin(b), 0, math.cos(b))), np.array((math.cos(b), 0, -math.sin(b)))
        c = np.array((0, y - 0.10, v))
        B.add(np.array([c - d * 0.3 - s * width, c - d * 0.3 + s * width, c + d * length * r]), tris=[(0, 1, 2)], color=(0.004, 0.004, 0.004))
    put(B, 'clock_iron', isle_surf('wrought3', 0.46, 70.0, 0.0030, metal=0.5, streak=0.3, mottle=0.6), K.root)


@mats.cached
def dial():
    t = mats.Tree('dial3')
    pos = t.n('NewGeometry').outputs['Position']
    blot = t.ramp(t.noise(pos, 1.3, 7.0, 0.7), 0.34, 0.66, 0.10, 1.0)
    crack = t.ramp(t.voronoi(pos, 0.75, 'DISTANCE_TO_EDGE'), 0.0, 0.012, 0.0, 1.0)
    glass = t.principled(Base_Color=(0.18, 0.17, 0.13, 1), Roughness=0.35)
    e = t.n('Emission', None, Color=(0.88, 0.80, 0.44, 1), Strength=t.math('MULTIPLY', t.math('MULTIPLY', blot, crack), 0.32))
    a = t.n('AddShader')
    t.set(a, '0', glass.outputs[0])
    t.set(a, '1', e.outputs[0])
    t.surface(a)
    return t.m


def porch(K, face, parts):
    """Round the front door: moulded piers, a steep stone gable, and the pelican in her piety carved over it."""
    S = K.stone
    for sx in (-1, 1):
        for k, (off, proud, wide) in enumerate(((1.55, 0.18, 0.36), (1.88, 0.34, 0.34), (2.24, 0.56, 0.46))):
            z = 0.0
            while z < 3.55:
                h = min(0.42, 3.6 - z)
                _block(S, face, sx * off, -proud / 2, z + h / 2, (wide, proud + 0.05, h - 0.012), K.tone(), c=0.05 if k < 2 else 0.03)
                z += 0.42
            _block(S, face, sx * off, -proud / 2 - 0.02, 3.70, (wide + 0.10, proud + 0.14, 0.20), K.tone(), c=0.06)
        # the gable's slopes, in stepped stones
        n = 9
        for q in range(n):
            f = (q + 0.5) / n
            _block(S, face, sx * 2.45 * (1 - f), -0.24, 3.85 + 3.3 * f, (0.52, 0.56, 0.24), K.tone(), c=0.05, roll=sx * math.atan2(3.3, 2.45))
            if q % 2:
                v, qd = geo.ellipsoid(face.p(sx * (2.45 * (1 - f) + 0.18), -0.24, 4.02 + 3.3 * f), (0.10, 0.12, 0.12), nu=8, nv=10)
                S.add(v, qd, color=K.tone())
    for z in np.arange(3.80, 7.0, 0.36):                                # the panel behind
        half = 2.35 * (1 - (z - 3.8) / 3.3)
        if half > 0.1:
            _block(S, face, 0, -0.07, z + 0.18, (half * 2, 0.10, 0.355), K.tone(0.12), c=0.01)
    top = face.p(0, -0.24, 7.2)
    revolve(S, ((7.0, 0.20), (7.35, 0.14), (7.45, 0.26), (7.6, 0.24), (7.7, 0.08), (8.2, 0.03)), top[:2], K.tone(), 12)
    # relief: a pelican with its bill to its own breast, over a nest of three
    c = STONE * 1.05
    P = lambda v: face.p(v[:, 0], -0.12 + np.asarray(v[:, 1]) * 0.6, v[:, 2])
    for cen, rad, rot in (((0, 0, 5.0), (0.40, 0.18, 0.46), 0.1), ((-0.62, 0.02, 5.18), (0.44, 0.09, 0.22), -0.6), ((0.62, 0.02, 5.18), (0.44, 0.09, 0.22), 0.6)):
        v, q = geo.ellipsoid(cen, rad, geo.rot_y(rot), 16, 22)
        S.add(P(v), quads=q, color=c)
    neck = geo.catmull([(0.05, -0.02, 5.36), (0.24, -0.08, 5.68), (0.06, -0.12, 5.92), (-0.12, -0.16, 5.80)], 18)
    v, q, t = geo.tube(neck, np.linspace(0.13, 0.075, 18), 12)
    S.add(P(v), q, t, color=c)
    v, q = geo.ellipsoid((-0.14, -0.17, 5.78), (0.11, 0.09, 0.09), nu=10, nv=14)
    S.add(P(v), quads=q, color=c)
    v, q, t = geo.tube([(-0.18, -0.20, 5.74), (-0.13, -0.27, 5.45), (0.0, -0.24, 5.14)], (0.06, 0.05, 0.015), 10)
    S.add(P(v), q, t, color=c)
    for x in (-0.42, 0.0, 0.42):
        v, q = geo.ellipsoid((x, -0.08, 4.48), (0.13, 0.10, 0.15), nu=10, nv=12)
        S.add(P(v), quads=q, color=c)
        v, q, t = geo.tube([(x, -0.12, 4.58), (x + 0.03, -0.14, 4.80)], (0.045, 0.010), 8)
        S.add(P(v), q, t, color=c)
    _block(S, face, 0, -0.16, 4.28, (1.5, 0.24, 0.16), K.tone(), c=0.06)
