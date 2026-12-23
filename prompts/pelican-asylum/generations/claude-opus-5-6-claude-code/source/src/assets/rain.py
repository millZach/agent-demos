"""Rain, and everything it does when it lands: streaks near and far, splashes on the paving, drips off every ledge,
water out of the gargoyles' bills.

    r = Rain(parent)      r.update(t, camera, target, amount, camera_velocity)

All of it is one kind of thing, a thin quad turned to the lens, as long as the drop's path across the frame while the
shutter is open. Every drop's place is a function of t alone: it falls through a box that travels with the camera and
wraps, but its place in the world does not depend on where the box is.
"""
import math

import numpy as np

import shots

from . import geo, mats, site, sky
from .geo import norm

FALL = 9.0                                           # metres a second
BLOW = np.array((*(site.WINDV * 4.6), 0.0))          # and how hard the gale carries it, onto the front of the rock
SHUTTER = 1 / 84.0                                   # seconds: a little over half of a 60th's two frames
GRAIN = 0.00040                                      # radians: no streak is drawn thinner than this
INDOORS = ((-3.6, 3.6, -0.3, 6.9, 31.0), (-17.0, 17.0, 0.9, 24.0, 19.0), (-40.0, 40.0, 4.2, 18.0, 16.0),   # x0, x1, y0, y1, roof:
           (-52.0, -40.0, 0.4, 21.0, 18.0), (40.0, 52.0, 0.4, 21.0, 18.0), (-2.5, 2.5, -1.0, 0.0, 4.6))    # no rain in here
GROUND = site.GROUND
G = 9.81


@mats.cached
def water_streak():
    """A falling drop smeared by the shutter: it shows by the light it bends toward the lens, so most when lit from behind."""
    t = mats.Tree('rain3')
    a = t.attr('a').outputs['Fac']
    clear = t.n('BsdfTransparent', None, Color=(1, 1, 1, 1))
    through = t.n('BsdfTranslucent', None, Color=(0.82, 0.88, 0.96, 1))
    back = t.n('BsdfDiffuse', None, Color=(0.60, 0.66, 0.74, 1))
    both = t.n('MixShader')
    t.set(both, '0', 0.36)
    t.set(both, '1', through.outputs[0])
    t.set(both, '2', back.outputs[0])
    glow = t.n('Emission', None, Color=(0.52, 0.64, 0.88, 1), Strength=sky._value(t, 0.040, 2.2))    # the sky, through the drop
    add = t.n('AddShader')
    t.set(add, '0', both.outputs[0])
    t.set(add, '1', glow.outputs[0])
    mix = t.n('MixShader')
    t.set(mix, '0', t.math('MULTIPLY', a, sky._value(t, 1.0, -0.45)))          # thinner under the hard flash suns
    t.set(mix, '1', clear.outputs[0])
    t.set(mix, '2', add.outputs[0])
    t.surface(mix)
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


class Quads:
    """n streaks, each head, middle and tail across: 6 points, 2 faces, faint at both ends."""

    def __init__(self, name, n, parent):
        i = np.arange(n)[:, None] * 6
        f = np.concatenate([i + np.array((0, 1, 3, 2)), i + np.array((2, 3, 5, 4))])
        self.n = n
        self.ob = geo.mesh_obj(name, np.zeros((n * 6, 3)), f, mat=water_streak(), parent=parent, smooth=False, rest=False,
                               attrs={'a': (np.zeros(n * 6), 'FLOAT')})
        self.ob.visible_shadow = self.ob.visible_diffuse = self.ob.visible_glossy = self.ob.visible_volume_scatter = False

    def show(self, on):
        sky.put_away(self.ob, not on)

    def set(self, head, way, width, alpha, eye):
        """head: (n, 3); way: what it moves by while the shutter is open; width in metres; alpha 0 leaves one out."""
        to = eye - head
        dist = np.linalg.norm(to, axis=1)
        thin = GRAIN * dist
        alpha = np.clip(alpha * np.minimum(1.0, (width / np.maximum(thin, 1e-9)) ** 0.8), 0.0, 1.0)
        w = np.maximum(width, thin)
        L = np.linalg.norm(way, axis=1)
        way = np.where((L < w)[:, None], way * (w / np.maximum(L, 1e-9))[:, None], way)
        c = np.cross(way, to)
        side = c / np.maximum(np.linalg.norm(c, axis=1), 1e-9)[:, None] * (w / 2)[:, None]
        mid, tail = head - way * 0.5, head - way
        v = np.stack([head - side * 0.35, head + side * 0.35, mid - side, mid + side, tail - side * 0.35, tail + side * 0.35], axis=1)
        v = np.where((alpha > 0.004)[:, None, None], v, head[:, None])
        a = np.repeat(alpha[:, None], 6, axis=1) * (0.25, 0.25, 1.0, 1.0, 0.25, 0.25)
        self.ob.data.attributes['a'].data.foreach_set('value', a.astype(np.float32).ravel())
        geo.set_verts(self.ob, v.reshape(-1, 3))


def _dry(p):
    inside = np.zeros(len(p), bool)
    for x0, x1, y0, y1, roof in INDOORS:
        inside |= (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1) & (p[:, 2] < roof)
    return inside


def curtain(x, y, t):
    """How thick the rain is here and now: gusts drive it past in sheets. 0.3 .. 1.6."""
    q = np.stack([x - BLOW[0] * 2.3 * t, y - BLOW[1] * 2.3 * t], axis=1)
    return 0.30 + 1.3 * geo.smoothstep(0.30, 0.70, geo.noise(q, 0.055, 31) * 0.65 + geo.noise(q, 0.19, 32) * 0.35)


class _Fall:
    """Streaks in a box that wraps round a centre carried with the camera."""

    def __init__(self, name, count, box, ahead, width, alpha, seed, parent):
        rng = np.random.default_rng(seed)
        self.box, self.ahead = np.array(box, float), ahead
        self.base = rng.random((count, 3)) * self.box
        size = rng.random(count) ** 2.2
        self.speed = (0.80 + 0.38 * size)[:, None]
        self.width = width * (0.6 + 1.0 * size)
        self.alpha = alpha * rng.uniform(0.5, 1.2, count)
        self.keep = rng.random(count)
        self.q = Quads(name, count, parent)

    def update(self, t, eye, fwd, amount, drift):
        lo = eye + fwd * self.ahead - self.box / 2
        v = (BLOW + (0.0, 0.0, -FALL)) * self.speed
        # one gust runs through the whole shot; the drop's place and its smear use the same sway and its derivative
        phase = 2.2 * t + self.base[:, 2] * 0.38
        sway = 0.44 * np.sin(phase) + 0.21 * math.sin(0.91 * t)
        p = np.mod(self.base + t * v + sway[:, None] * (0.47, 0.88, 0.0) - lo, self.box)
        edge = np.min(np.minimum(p, self.box - p) / self.box, axis=1)            # fade at the walls, so none pops
        p += lo
        v = v + (0.968 * np.cos(phase) + 0.1911 * math.cos(0.91 * t))[:, None] * (0.47, 0.88, 0.0)
        dist = np.linalg.norm(p - eye, axis=1)
        a = self.alpha * geo.smoothstep(0.0, 0.05, edge) * geo.smoothstep(0.55, 1.6, dist) * curtain(p[:, 0], p[:, 1], t)
        a = np.where(_dry(p) | (p[:, 2] < site.SEA) | (self.keep > amount), 0.0, a)
        self.q.set(p, (v - drift) * SHUTTER, self.width, a, eye)


class _Splashes:
    """Drops bursting on the paving, the pier caps and the low walls. Each spot goes again and again, elsewhere every time."""
    PERIOD, EACH = 0.40, 7
    TOPS = ((-1.75, shots.GATE_Y, 0.46, 0.46, 3.675), (1.75, shots.GATE_Y, 0.46, 0.46, 3.675),              # pier caps
            (-7.5, shots.GATE_Y, 5.4, 0.18, 0.325), (7.5, shots.GATE_Y, 5.4, 0.18, 0.325),                    # coping under the railings
            (0.0, shots.GATE_Y - 0.0, 2.3, 0.035, 4.83))                                                      # the top of the sign

    def __init__(self, parent, count=7500):
        rng = np.random.default_rng(61)
        self.n = count
        self.phase = rng.random(count)
        self.top = np.where(rng.random(count) < 0.13, rng.integers(0, len(self.TOPS), count), -1)
        self.idx = np.arange(count)
        self.q = Quads('rain_splash', count * self.EACH, parent)

    def update(self, t, eye, fwd, amount):
        flat = norm(np.array((fwd[0], fwd[1], 0.0)) + (0.0, 1e-6, 0.0))
        box = np.array((17.0, 17.0))
        lo = (eye + flat * 6.5)[:2] - box / 2
        clock = t / self.PERIOD + self.phase
        c = np.floor(clock).astype(np.int64)
        age = (clock - c) * self.PERIOD
        h = lambda k: geo._hash(self.idx, c, self.idx * 0 + k, 907)
        x, y = [lo[k] + np.mod(h(k) * box[k] - lo[k], box[k]) for k in (0, 1)]
        z = np.full(self.n, GROUND - 0.004)
        fc = site.FORECOURT
        ok = (np.abs(x) < fc['x'] - 0.3) & (y > fc['y0'] + 0.4) & (y < -0.5) & ~((np.abs(x) < 2.5) & (y > -1.1))
        T = np.array(self.TOPS)[np.maximum(self.top, 0)]
        up = self.top >= 0
        x = np.where(up, T[:, 0] + (h(0) * 2 - 1) * T[:, 2], x)
        y = np.where(up, T[:, 1] + (h(1) * 2 - 1) * T[:, 3], y)
        z = np.where(up, T[:, 4], z)
        ok = (ok | up) & (h(5) < np.clip(curtain(x, y, t), 0, 1.2) * amount)
        at = np.stack([x, y, z], axis=1)
        big = 0.45 + 0.9 * h(6) ** 2
        P, W, S, A = [], [], [], []
        for j in range(self.EACH):
            r = lambda k: geo._hash(self.idx, c, self.idx * 0 + 40 + j * 7 + k, 911)
            if j == 0:                                                       # the burst itself: a tick of white, gone at once
                rise = np.stack([0.15 * (r(0) - 0.5), 0.15 * (r(1) - 0.5), np.ones(self.n)], axis=1)
                tall = 0.030 * big * np.minimum(age / 0.012, 1.0)
                P.append(at + rise * tall[:, None])
                W.append(rise * tall[:, None])
                S.append(0.013 * big * (1 + age / 0.05))
                A.append(0.55 * np.clip(1 - age / 0.070, 0, 1))
                continue
            ang = r(0) * geo.TAU
            out = (0.18 + 0.75 * r(1)) * big
            v = np.stack([np.cos(ang) * out + BLOW[0] * 0.10, np.sin(ang) * out + BLOW[1] * 0.10, (0.55 + 1.35 * r(2)) * big], axis=1)
            p = at + v * age[:, None]
            p[:, 2] -= 0.5 * G * age * age
            now = v.copy()
            now[:, 2] -= G * age
            P.append(p)
            W.append(now * SHUTTER)
            S.append(0.0015 + 0.0022 * r(3))
            A.append(np.where(p[:, 2] > z - 0.001, 0.75, 0.0))
        a = np.concatenate(A) * np.tile(ok, self.EACH)
        self.q.set(np.concatenate(P), np.concatenate(W), np.concatenate(S), a, eye)


def _ledges():
    """(from, to, drops in the air, floor) for every edge near the film's path that water falls off."""
    y = shots.GATE_Y
    out = [((-2.3, y - 0.05, 3.80), (2.3, y - 0.05, 3.80), 26, GROUND), ((-2.3, y - 0.045, 4.82), (2.3, y - 0.045, 4.82), 14, GROUND),
           ((-1.26, y, 2.44), (1.26, y, 2.44), 10, GROUND), ((-1.3, -0.62, 3.14), (1.3, -0.62, 3.14), 16, GROUND),
           ((-2.75, -0.86, 3.62), (-1.35, -0.86, 3.62), 8, GROUND), ((1.35, -0.86, 3.62), (2.75, -0.86, 3.62), 8, GROUND),
           ((-2.6, -0.86, 3.95), (0.0, -0.86, 7.1), 10, GROUND), ((2.6, -0.86, 3.95), (0.0, -0.86, 7.1), 10, GROUND)]
    for sx in (-1, 1):
        for a, b in (((-0.47, -0.47), (0.47, -0.47)), ((-0.47, -0.47), (-0.47, 0.47)), ((0.47, -0.47), (0.47, 0.47))):
            out.append(((sx * 1.75 + a[0], y + a[1], 3.545), (sx * 1.75 + b[0], y + b[1], 3.545), 9, GROUND))
        out.append(((sx * 1.75 - 0.14, y - 0.66, 2.80), (sx * 1.75 + 0.14, y - 0.66, 2.80), 3, GROUND))
        out.append(((sx * 1.15, y - 0.62, 5.04), (sx * 1.16, y - 0.62, 5.04), 2, GROUND))
        for z in (4.4, 9.1, 14.1):                                           # string courses of the tower and the front blocks
            out.append(((sx * 0.2, -0.47, z), (sx * 3.7, -0.47, z), 14, GROUND))
            out.append(((sx * 4.0, 0.72, z - 0.1), (sx * 17.2, 0.72, z - 0.1), 34, GROUND))
        out.append(((sx * 4.0, 0.55, 14.0), (sx * 17.2, 0.55, 14.0), 40, GROUND))
    return out


class _Drips:
    def __init__(self, parent):
        rng = np.random.default_rng(77)
        P, F = [], []
        for a, b, n, floor in _ledges():
            f = np.round(rng.random((n, 1)) * 40) / 40                       # the same few places over and over
            P.append(np.array(a) + (np.array(b) - np.array(a)) * f)
            F.append(np.full(n, floor))
        self.p, self.floor = np.concatenate(P), np.concatenate(F)
        n = len(self.p)
        self.fall = np.sqrt(2 * (self.p[:, 2] - self.floor) / G)
        self.period = self.fall + rng.uniform(0.05, 0.9, n)
        self.phase = rng.random(n)
        self.size = rng.uniform(0.0026, 0.0048, n)
        self.q = Quads('rain_drips', n, parent)

    def update(self, t, eye, amount):
        age = np.mod(t / self.period + self.phase, 1.0) * self.period
        p = self.p.copy()
        p[:, :2] += BLOW[:2] * 0.05 * (age * age)[:, None]
        p[:, 2] -= 0.5 * G * age * age
        way = np.zeros_like(p)
        way[:, 2] = -G * age * SHUTTER
        self.q.set(p, way, self.size, np.where((age < self.fall) & (amount > 0), 0.9, 0.0), eye)


# where water runs off in a stream: (from, the way it leaves, drops in it, how far it spreads)
SPOUTS = [((sx * 5.80, -2.45, 31.0), (sx * 1.7, -1.7, 0.2), 1500, 0.40) for sx in (-1, 1)] \
    + [((sx * 17.38, 0.66, 13.9), (sx * 0.1, -0.8, -0.4), 700, 0.16) for sx in (-1, 1)] \
    + [((-28.3, 3.9, 11.4), (0.0, -0.6, -0.3), 500, 0.14), ((39.6, 3.9, 11.4), (0.1, -0.7, -0.3), 500, 0.14)]


class _Spouts:
    """The gutters overflow and the stone pelicans on the tower are sick with rain. The stream breaks up as it falls."""

    def __init__(self, parent):
        rng = np.random.default_rng(78)
        A, V, S, L = [], [], [], []
        for at, v, n, wide in SPOUTS:
            A.append(np.tile(at, (n, 1)) + rng.normal(0, 0.022, (n, 3)))
            V.append(np.tile(v, (n, 1)) + rng.normal(0, 1, (n, 3)) * wide * (1.0, 1.0, 0.5))
            S.append(0.004 + 0.014 * rng.random(n) ** 3)
            L.append(np.full(n, math.sqrt(2 * (at[2] - GROUND) / G) * 1.02))
        self.a, self.v, self.size, self.life = (np.concatenate(q) for q in (A, V, S, L))
        self.phase = rng.random(len(self.a))
        self.q = Quads('rain_spouts', len(self.a), parent)

    def update(self, t, eye, amount):
        age = np.mod(t / self.life + self.phase, 1.0) * self.life
        # what leaves together pulses together
        born = t - age
        pulse = 1.0 + 0.25 * np.sin(born * 9.0 + self.a[:, 0]) + 0.15 * np.sin(born * 23.0)
        v0 = self.v * pulse[:, None]
        p = self.a + v0 * age[:, None]
        p[:, 2] -= 0.5 * G * age * age
        p[:, :2] += BLOW[:2] * 0.075 * (age * age)[:, None]
        now = v0.copy()
        now[:, 2] -= G * age
        a = np.where((p[:, 2] > GROUND) & (amount > 0), 0.62 * (1 - 0.6 * age / self.life), 0.0)
        self.q.set(p, now * SHUTTER, self.size * (1 + 0.6 * age), a, eye)


class Rain:
    def __init__(self, parent):
        self.layers = [_Fall('rain_near', 16000, (11.0, 11.0, 8.5), 5.0, 0.0018, 0.34, 5, parent),
                       _Fall('rain_mid', 60000, (46.0, 46.0, 28.0), 19.0, 0.0026, 0.56, 6, parent),
                       _Fall('rain_far', 120000, (170.0, 170.0, 80.0), 70.0, 0.0060, 0.62, 7, parent)]
        self.splash, self.drips, self.spouts = _Splashes(parent), _Drips(parent), _Spouts(parent)
        self.all = [*(k.q for k in self.layers), self.splash.q, self.drips.q, self.spouts.q]

    def update(self, t, cam, target=None, amount=1.0, camera_velocity=(0., 0., 0.)):
        for q in self.all:
            q.show(amount > 0)
        if amount <= 0:
            return
        eye = np.array(cam, float)
        fwd = norm(np.array(target, float) - eye) if target is not None else np.array((0.0, 1.0, 0.0))
        drift = np.asarray(camera_velocity, float)
        for k in self.layers:
            k.update(t, eye, fwd, amount, drift)
        near = eye[2] < 12.0 and abs(eye[0]) < 40 and eye[1] < 1.0               # low enough to see it land
        self.splash.q.show(near)
        if near:
            self.splash.update(t, eye, fwd, amount)
        self.drips.q.show(near)
        if near:
            self.drips.update(t, eye, amount)
        self.spouts.update(t, eye, amount)
