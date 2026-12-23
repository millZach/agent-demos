"""Cold air and wet feathers: the breath of the walkers, the water that drops off ours, and the feathers that the fall
tears out of it (they stream off the rider and burst from the wreck, then lie on the stones).

    air = breath.Air(parent)
    air.set(t, states, camera_position)        # states from crew.states(t) / motion.party(t); any t, on its own

Each breath is a few soft cards that leave the bill, slow down, swell, rise and thin away; each drop falls from where that
part of the bird was when it let go. Breath and drops cast no shadow. About 0.02 s a frame."""

import math

import numpy as np

from . import mats, motion
from . import quick as geo
from .feathers import FeatherSet, realise
from .geo import V, norm, smoothstep
from .mats import Tree, cached
from .pelican import STAND, body_matrix, head_matrix


@cached
def vapour():
    """'puff' is (across, up, seed) on the card, 'a' how much of it is left."""
    t = Tree('vapour')
    uv = t.attr('puff').outputs['Vector']
    a = t.attr('thin').outputs['Fac']
    sep = t.n('SeparateXYZ', None, Vector=uv)
    r = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', sep.outputs['X'], sep.outputs['X']), t.math('MULTIPLY', sep.outputs['Y'], sep.outputs['Y'])))
    wisp = t.noise(t.vmath('MULTIPLY', uv, (1.5, 1.5, 7.0)), 1.0, 6, 0.62, 0.9)
    edge = t.math('ADD', r, t.math('MULTIPLY', t.math('SUBTRACT', wisp, 0.5), 1.1))
    body = t.math('MULTIPLY', t.ramp(edge, 0.15, 0.95, 1.0, 0.0), t.ramp(r, 0.55, 0.98, 1.0, 0.0))
    alpha = t.math('MULTIPLY', t.math('MULTIPLY', body, t.ramp(wisp, 0.32, 0.68, 0.25, 1.0)), a)
    # lit from any side alike, as fog is
    both = t.n('MixShader')
    t.set(both, '0', 0.5)
    t.set(both, '1', t.n('BsdfDiffuse', None, Color=(0.86, 0.89, 0.93, 1)))
    t.set(both, '2', t.n('BsdfTranslucent', None, Color=(0.86, 0.89, 0.93, 1)))
    cut = t.n('MixShader')
    t.set(cut, '0', alpha)
    t.set(cut, '1', t.n('BsdfTransparent').outputs[0])
    t.set(cut, '2', both)
    t.surface(cut)
    return t.m


# who: seconds between breaths, how long the air comes out, how far it carries, how thick, how large
LUNGS = dict(ours=(0.74, 0.34, 0.16, 0.16, 0.72), inmate=(0.80, 0.34, 0.16, 0.16, 0.72), orderly_a=(3.1, 1.25, 0.30, 0.26, 1.15),
             orderly_b=(3.7, 1.10, 0.28, 0.23, 1.05))
CARDS, LIFE = 14, 1.7
DROPS = 46
# where water leaves a soaked bird: (part, point, seconds between drops)
SPOUTS = (('head', (0.468, 0.0, -0.040), 0.62), ('head', (0.20, 0.0, -0.062), 0.95), ('body', (0.02, 0.05, -0.165), 0.41), ('body', (0.05, -0.04, -0.168), 0.53),
          ('body', (-0.10, 0.10, -0.120), 0.71), ('body', (-0.36, 0.02, -0.050), 0.57), ('body', (-0.28, 0.12, -0.030), 0.83), ('body', (-0.28, -0.12, -0.030), 0.77),
          ('body', (0.16, 0.10, -0.110), 1.10))


STREAM, BURST = 46, 44                    # feathers lost on the way down, and at the crash


def _rand(*k):
    x = math.sin(sum((i + 1.7) * q * 12.9898 for i, q in enumerate(k)) + 0.31) * 43758.5453
    return x - math.floor(x)


def _where(name, t):
    """A walker's state at another moment."""
    if name in ('ours', 'inmate'):
        return motion.ours(t)
    return motion.party(t)[name]


class Air:
    def __init__(self, parent=None, names=tuple(LUNGS)):
        self.names = names
        m = CARDS * len(names)
        quad = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
        self.quad = quad
        uv = np.concatenate([np.tile(quad, (m, 1)), np.repeat(np.arange(m) * 0.37, 4)[:, None]], axis=1)
        self.cards = geo.mesh_obj('breath', np.zeros((m * 4, 3)), np.arange(m * 4).reshape(-1, 4), mat=vapour(), parent=parent, smooth=False, rest=False,
                                  attrs={'puff': (uv, 'FLOAT_VECTOR'), 'thin': (np.zeros(m * 4), 'FLOAT')})
        v, q = geo.ellipsoid((0, 0, 0), (1, 1, 1), nu=7, nv=10)
        self.bead, k = v, len(v)
        self.drops = geo.mesh_obj('drips', np.zeros((DROPS * k, 3)), (q[None] + np.arange(DROPS)[:, None, None] * k).reshape(-1, 4), mat=mats.droplet(),
                                  parent=parent, rest=False)
        for ob in (self.cards, self.drops):
            ob.visible_shadow = False
        self.cards.visible_glossy = self.cards.visible_diffuse = False
        self._torn(parent)

    def set(self, t, states, eye):
        self._breathe(t, states, np.asarray(eye, float))
        self._drip(t, states)
        self._shed(t)

    def _torn(self, parent):
        rng = np.random.default_rng(77)
        n = STREAM + BURST
        fs = FeatherSet()
        size = rng.uniform(0.030, 0.085, n) * np.where(rng.random(n) < 0.18, 1.7, 1.0)
        dark = rng.random(n) < 0.12
        tone = np.where(dark[:, None], V(0.045, 0.040, 0.040), V(0.74, 0.70, 0.62) * rng.uniform(0.62, 1.05, n)[:, None])
        fs.add(np.stack([-0.45 * size, 0 * size, 0 * size], axis=1), V(1, 0, 0), V(0, 0, 1), size, size * rng.uniform(0.22, 0.34, n), tone,
               curl=rng.uniform(-0.22, 0.05, n), bend=rng.normal(0, 0.10, n), tip=0.9)
        B = geo.Builder()
        self.torn_of = realise(fs, 'contour', 16, rng, B, nseg=3)
        self.torn_v = B.arrays()[0]
        self.torn = B.object('torn_feathers', mats.feather(), parent)
        # the bird's own places they come from
        self.torn_from = np.stack([rng.uniform(-0.30, 0.16, n), rng.uniform(-0.16, 0.16, n), rng.uniform(0.62, 0.86, n)], axis=1)
        self.torn_way = norm(rng.normal(0, 1, (n, 3)))
        self.torn_luck = rng.random((n, 6))
        self.torn_on = None

    def _shed(self, t):
        import ride
        on = ride.TURN0 + 0.3 < t < 16.0
        if not on and self.torn_on is False:
            return
        self.torn_on = on
        c, turn = np.zeros((STREAM + BURST, 3)), np.zeros((STREAM + BURST, 3, 3))
        g = 2 * ride.ROAD_Z / ride.FALL_T ** 2
        for i in range(STREAM + BURST if on else 0):
            k, way = self.torn_luck[i], self.torn_way[i]
            if i < STREAM:
                born = ride.TURN0 + 0.45 + (ride.CRASH - ride.TURN0 - 0.5) * ((i + k[0]) / STREAM) ** 0.72
                age, tau = t - born, 0.10 + 0.10 * k[1]
                if not 0 < age < 1.6:
                    continue
                r = ride.pair(born)
                h, p, o = (math.radians(r[q]) for q in ('heading', 'pitch', 'roll'))
                x = self.torn_from[i] * r['scale']
                x = V(x[0], x[1] * math.cos(o) - x[2] * math.sin(o), x[1] * math.sin(o) + x[2] * math.cos(o))
                x = V(x[0] * math.cos(p) + x[2] * math.sin(p), x[1], -x[0] * math.sin(p) + x[2] * math.cos(p))
                x = V(x[0] * math.cos(h) - x[1] * math.sin(h), x[0] * math.sin(h) + x[1] * math.cos(h), x[2])
                at = V(*r['pos']) + x
                v0 = V(0, ride.LAUNCH, -g * (born - ride.EDGE)) + way * 1.6
            else:
                age, tau = t - ride.CRASH - 0.03 * k[0], 0.20 + 0.22 * k[1]
                if age <= 0:
                    continue
                at = V(0.0, ride.CRASH_Y, 0.42) + self.torn_from[i] * V(1.2, 1.6, 0.25)
                v0 = V(way[0] * 3.4, way[1] * 3.4 + 1.2, 1.6 + 5.2 * k[2])
            fall = 0.75 + 0.60 * k[3]
            sway = 0.09 * (1 - math.exp(-1.5 * age))
            # the storm blows from the sea, up the drive
            c[i] = (at + v0 * tau * (1 - math.exp(-age / tau)) + V(0.35, 0.75, -fall) * (age - tau * (1 - math.exp(-age / tau)))
                    + V(sway * math.sin(5.1 * age + 6 * k[4]), sway * math.cos(4.3 * age + 6 * k[5]), 0))
            low, spin, tilt = 0.012 + 0.006 * k[0], 4.5 + 7 * k[4], 0.9
            if c[i, 2] < low:
                # it settles where it first touched
                a, b = 0.0, age
                for _ in range(18):
                    m = 0.5 * (a + b)
                    z = at[2] + v0[2] * tau * (1 - math.exp(-m / tau)) - fall * (m - tau * (1 - math.exp(-m / tau)))
                    up = m < tau * math.log(1 + v0[2] / fall) if v0[2] > 0 else False
                    a, b = (m, b) if z > low or up else (a, m)
                f = 1 - math.exp(-b / tau)
                sway = 0.09 * (1 - math.exp(-1.5 * b))
                c[i] = (at + v0 * tau * f + V(0.35, 0.75, 0) * (b - tau * f)
                        + V(sway * math.sin(5.1 * b + 6 * k[4]), sway * math.cos(4.3 * b + 6 * k[5]), 0))
                c[i, 2] = low
                tilt = 0.9 * math.exp(-(age - b) * 14)
                age = b
            a0, a1 = 6.28 * k[5] + 0.7 * spin * age, tilt * math.sin(spin * age + 6 * k[1])
            a2 = tilt * 1.4 * math.cos(0.83 * spin * age + 6 * k[2])
            ca, sa, cb, sb, cc, sc = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2)
            turn[i] = np.array(((ca, -sa, 0), (sa, ca, 0), (0, 0, 1))) @ np.array(((cb, 0, sb), (0, 1, 0), (-sb, 0, cb))) @ np.array(
                ((1, 0, 0), (0, cc, -sc), (0, sc, cc)))
        who = self.torn_of
        geo.set_verts(self.torn, np.einsum('nij,nj->ni', turn[who], self.torn_v) + c[who])

    def _breathe(self, t, states, eye):
        v, thin, at = np.zeros((CARDS * len(self.names) * 4, 3)), np.zeros(CARDS * len(self.names) * 4), 0
        for w, name in enumerate(self.names):
            every, out, carry, thick, size = LUNGS[name]
            on = states.get(name)
            muffled = 1.0
            if on is not None and name == 'inmate':
                muffled = 1.0 - 0.7 * on['pose'].get('muzzle', 0.0)
            n = 0
            if on is not None and on['pose'].get('splay', 0.0) < 0.6:
                step = max(out / 4, every / 5)                              # puffs let go along each breath
                for i in range(int((t - LIFE) / step), int(t / step) + 1):
                    born = i * step
                    age, phase = t - born, (born / every) % 1.0 * every
                    if not 0 <= age < LIFE or phase > out or n >= CARDS or born < 6.0:
                        continue
                    st = _where(name, born)
                    p = dict(STAND, **st['pose'])
                    h = head_matrix(p)
                    tip = np.array(p['head']) + h @ V(0.150 + 0.05 * _rand(i, w), 0.022 * (1 if _rand(i, w, 3) > 0.5 else -1), -0.012)
                    way = norm(h @ V(1.0, 0.0, -0.30))
                    a = math.radians(st['heading'])
                    way = V(math.cos(a) * way[0] - math.sin(a) * way[1], math.sin(a) * way[0] + math.cos(a) * way[1], way[2])
                    u = age / LIFE
                    go = carry * (1 - math.exp(-3.2 * age)) * 1.5
                    c = motion.to_world(st, tip) + way * go + V(0, 0, 0.10 * age * age + 0.03 * age)
                    c = c + V(math.sin(i * 2.1 + age), math.cos(i * 1.7 + age * 1.3), 0.0) * 0.03 * u
                    r = size * (0.028 + 0.150 * (1 - math.exp(-2.1 * age))) * (0.8 + 0.4 * _rand(i, w, 1))
                    d = norm(eye - c)
                    x = norm(np.cross(V(0, 0, 1), d))
                    y = np.cross(d, x)
                    turn = _rand(i, w, 2) * 6.28 + 0.5 * age
                    x, y = x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
                    k = (at + n) * 4
                    v[k:k + 4] = c + (self.quad[:, :1] * x + self.quad[:, 1:] * y) * r
                    near = smoothstep(0.35, 0.9, float(np.linalg.norm(eye - c)))
                    thin[k:k + 4] = thick * muffled * near * smoothstep(0.0, 0.08, age) * (1 - u) ** 1.7 * math.sin(math.pi * (0.12 + 0.88 * phase / out)) ** 0.5
                    n += 1
            at += CARDS
        geo.set_verts(self.cards, v)
        self.cards.data.attributes['thin'].data.foreach_set('value', thin.astype(np.float32))
        self.cards.data.update_tag()

    def _drip(self, t, states):
        k = len(self.bead)
        v, n = np.zeros((DROPS * k, 3)), 0
        name = 'ours' if 'ours' in states else 'inmate' if 'inmate' in states else None
        if name and t > 6.6 and states[name]['pose'].get('wet', 0.0) > 0.05:
            wet = states[name]['pose']['wet']
            floor = states[name].get('z', 0.0)
            for w, (part, point, every) in enumerate(SPOUTS):
                every = every / (0.35 + 0.65 * wet)
                for i in range(int((t - 0.62) / every) - 1, int(t / every) + 1):
                    born = (i + 0.8 * _rand(i, w)) * every
                    age = t - born
                    if not 0 <= age < 0.62 or n >= DROPS or _rand(i, w, 9) > 0.25 + 0.75 * wet:
                        continue
                    st = motion.ours(born)
                    p = dict(STAND, **st['pose'])
                    R, c = (head_matrix(p), p['head']) if part == 'head' else (body_matrix(p), p['body'])
                    q = V(*point) + V(0.03 * (_rand(i, w, 4) - 0.5), 0.03 * (_rand(i, w, 5) - 0.5), 0) * (part == 'body')
                    x = motion.to_world(st, np.array(c) + R @ q)
                    z = x[2] - 4.9 * age * age
                    if z < floor + 0.004:
                        continue
                    r = 0.0017 + 0.0011 * _rand(i, w, 6)
                    long = 1.0 + 0.25 * age / 0.3
                    v[n * k:(n + 1) * k] = self.bead * V(r, r, r * long) + V(x[0], x[1], z)
                    n += 1
        geo.set_verts(self.drops, v)
