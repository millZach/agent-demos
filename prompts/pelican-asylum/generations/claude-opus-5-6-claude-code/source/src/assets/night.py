"""The light outside, version 3: a low broken moon behind the building, almost nothing in front."""
import bpy
import numpy as np
from mathutils import Vector

from . import sky


def light(root, shot=''):
    for ob in root.children_recursive:
        if ob.name.startswith('moon_key'):
            ob.data.energy, ob.data.angle = 2.6, 0.09
            ob.rotation_euler = Vector((0.86, 0.34, -0.40)).normalized().to_track_quat('-Z', 'Y').to_euler()
            spare_sea(ob)
        if ob.name.startswith('moon_rim'):
            ob.data.energy, ob.data.angle = 3.2, 0.05
            ob.rotation_euler = Vector((0.55, -0.70, -0.46)).normalized().to_track_quat('-Z', 'Y').to_euler()
            spare_sea(ob)                                 # full strength would lay snow on the water; it gets a moon of its own
            low = next((q for q in root.children if q.name.startswith('sea_moon')), None) or sky._sun('sea_moon', (0.55, -0.70, -0.46), 0.75, (0.60, 0.72, 1.0), root, 0.06)
            low.light_linking.receiver_collection = only_sea()


def spare_sea(lamp):
    """The key is a cheat for the walls: on the sea it would lie as a second moon's glitter where no moon stands."""
    c = bpy.data.collections.get('sea_not_lit') or bpy.data.collections.new('sea_not_lit')
    for ob in ([] if len(c.objects) else bpy.data.objects):
        if ob.name.startswith('sea') and ob.type == 'MESH' and ob.name not in c.objects:
            c.objects.link(ob)
            c.collection_objects[-1].light_linking.link_state = 'EXCLUDE'
    if lamp.light_linking.receiver_collection != c:
        lamp.light_linking.receiver_collection = c


def only_sea():
    c = bpy.data.collections.get('sea_lit') or bpy.data.collections.new('sea_lit')
    for ob in ([] if len(c.objects) else bpy.data.objects):
        if ob.name.startswith('sea') and ob.type == 'MESH':
            c.objects.link(ob)
    return c


from . import geo, mats, site


@mats.cached
def bank():
    """Sea fog creeping over the forecourt: thick at the ground, torn above."""
    t = mats.Tree('bank3')
    pos = t.n('NewGeometry').outputs['Position']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    clock = t.n('Value')
    clock.name = 'TIME'
    go = t.n('CombineXYZ', None, X=t.math('MULTIPLY', clock.outputs[0], 0.55), Y=t.math('MULTIPLY', clock.outputs[0], 0.30)).outputs[0]
    n = t.noise(t.vmath('MULTIPLY', t.vmath('SUBTRACT', pos, go), (1.0, 1.0, 2.1)), 0.16, 5.0, 0.60)
    low = t.math('EXPONENT', t.math('MULTIPLY', t.math('MAXIMUM', z, 0.0), -0.75))
    d = t.math('MULTIPLY', t.math('ADD', t.math('MULTIPLY', t.ramp(n, 0.45, 0.66), low), 0.014), 0.062)
    t.volume(t.n('VolumeScatter', None, Color=(0.80, 0.85, 0.90, 1), Anisotropy=0.35, Density=sky_scale(t, d)))
    return t.m


def sky_scale(t, d):
    return t.math('MULTIPLY', d, sky._value(t, 1.0, -0.45))


def fog(root):
    fc = site.FORECOURT
    v, q = geo.box((0.0, (fc['y0'] - 6.0 + 4.0) / 2, 2.6), (104.0, 4.0 - fc['y0'] + 6.0, 5.8))
    ob = geo.mesh_obj('haze_bank', v, q, mat=bank(), parent=root, smooth=False, rest=False)
    ob.visible_shadow = False
    return ob


# ------------------------------------------------------------------ the same fog for a lens that stands in it: cards, not a volume

@mats.cached
def wisps():
    """What `bank` would put between one card and the next, worked out instead of marched through: the drifting fog, the night
    on it, and the lanterns in it. Attribute 'a': how many metres of air a card stands for."""
    t = mats.Tree('wisps')
    pos = t.n('NewGeometry').outputs['Position']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    clock = t.n('Value')
    clock.name = 'TIME'
    go = t.n('CombineXYZ', None, X=t.math('MULTIPLY', clock.outputs[0], 0.55), Y=t.math('MULTIPLY', clock.outputs[0], 0.30)).outputs[0]
    n = t.noise(t.vmath('MULTIPLY', t.vmath('SUBTRACT', pos, go), (1.0, 1.0, 2.1)), 0.16, 5.0, 0.60)
    low = t.math('EXPONENT', t.math('MULTIPLY', t.math('MAXIMUM', z, 0.0), -0.75))
    d = t.math('MULTIPLY', t.math('ADD', t.math('MULTIPLY', t.ramp(n, 0.45, 0.66), low), 0.014), 0.062)
    way = t.math('MULTIPLY', d, t.attr('a').outputs['Fac'])
    alpha = t.math('SUBTRACT', 1.0, t.math('EXPONENT', t.math('MULTIPLY', way, -1.0)))
    alpha = t.math('MULTIPLY', alpha, t.ramp(t.n('CameraData').outputs['View Distance'], 0.6, 3.2))      # none slides across the lens
    alpha = t.math('MULTIPLY', alpha, t.ramp(z, 5.7, 4.2))
    glow = t.vmath('MULTIPLY', WISP, t.n('CombineXYZ', None, **{k: sky._value(t, 1.0, 9.0) for k in 'XYZ'}).outputs[0])
    for i, (at, gain) in enumerate(HALOS):
        now = t.n('Value')
        now.name = 'HALO%d' % i
        now.outputs[0].default_value = 1.0
        far = t.n('VectorMath', {'operation': 'DISTANCE'})
        t.set(far, '0', pos)
        t.set(far, '1', at)
        k = t.math('MULTIPLY', now.outputs[0], t.math('DIVIDE', gain, t.math('ADD', 0.06, t.math('POWER', far.outputs['Value'], 2.0))))
        glow = t.vmath('ADD', glow, t.vmath('MULTIPLY', (1.0, 0.50, 0.17), t.n('CombineXYZ', None, X=k, Y=k, Z=k).outputs[0]))
    mix = t.n('MixShader')
    t.set(mix, '0', alpha)
    t.set(mix, '1', t.n('BsdfTransparent').outputs[0])
    t.set(mix, '2', t.n('Emission', None, Color=glow, Strength=1.0).outputs[0])
    t.surface(mix)
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


WISP = (0.105, 0.126, 0.170)
HALOS = (((-1.75, -7.66, 3.02), 0.16), ((1.75, -7.66, 3.02), 0.16), ((0.0, -0.80, 3.43), 0.12))    # the lanterns: where, how bright in the fog


def cards(root):
    """Upright sheets across the forecourt, a stride apart. Seen by the lens only."""
    step = 1.6
    ys = np.arange(-23.2, -1.0, step)
    v = np.array([(x, y, z) for y in ys for x, z in ((-46.0, -0.05), (46.0, -0.05), (46.0, 5.8), (-46.0, 5.8))])
    f = np.arange(len(v)).reshape(-1, 4)
    ob = geo.mesh_obj('wisps', v, f, mat=wisps(), parent=root, smooth=False, rest=False, attrs={'a': (np.full(len(v), step), 'FLOAT')})
    for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
        setattr(ob, k, False)
    return ob


def break_moon(S):
    """The cloud tears open over the asylum for the last ride: moonlight from high behind, on roofs, spray and the wet court."""
    lamp = sky._sun('break_moon', (0.34, -0.52, -0.78), 0.0, (0.66, 0.79, 1.0), S, 0.03)
    lamp.visible_volume_scatter = False
    c = bpy.data.collections.new('rain_not_lit')
    for ob in S.children_recursive:
        if ob.type == 'MESH' and ob.name.startswith('rain'):              # or it would hide the building behind white dashes
            c.objects.link(ob)
            c.collection_objects[-1].light_linking.link_state = 'EXCLUDE'
    lamp.light_linking.receiver_collection = c
    return lamp


def court_moon(S, root):
    """A cold edge from behind and above on whoever stands on the forecourt, and the same light in the rain. The building
    neither takes its light nor its shadow; everything that is not part of the outside does both."""
    travel = (-0.34, -0.78, -0.53)
    beside = (-0.62, -0.58, -0.53)                                       # 47 degrees off the lens: a crescent a sixth as wide as a body, not a hairline
    lamp, rain = sky._sun('court_moon', beside, 0.0, (0.60, 0.73, 1.0), S, 0.035), sky._sun('rain_moon', travel, 0.0, (0.60, 0.73, 1.0), S, 0.035)
    c, only = bpy.data.collections.new('outside_not_lit'), bpy.data.collections.new('rain_lit')
    for ob in root.children_recursive:
        if ob.type in ('MESH', 'CURVES', 'VOLUME') and not ob.name.startswith('crash'):
            c.objects.link(ob)
    for ob in S.children_recursive:
        if ob.type == 'MESH' and ob.name.startswith('rain'):
            c.objects.link(ob)
            only.objects.link(ob)
    for ob in root.children_recursive:                                   # what the crash throws up is water too
        if ob.name.startswith('crash_drops'):
            c.objects.link(ob)
            only.objects.link(ob)
    for link in c.collection_objects:
        link.light_linking.link_state = 'EXCLUDE'
    for ob, receive in ((lamp, c), (rain, only)):
        ob.visible_volume_scatter = False
        ob.light_linking.receiver_collection, ob.light_linking.blocker_collection = receive, c
    return lamp, rain


# ------------------------------------------------------------------ rain smashed to mist on the roofs, and torn off downwind

RIDGES = [((sx * 10.5, 1.6, 24.9), (sx * 10.5, 24.0, 24.9), 0.30) for sx in (-1, 1)] \
    + [((sx * 17.5, 11.0, 21.6), (sx * 39.8, 11.0, 21.6), 1.3) for sx in (-1, 1)] \
    + [((sx * 46.2, 1.0, 24.3), (sx * 46.2, 21.0, 24.3), 0.35) for sx in (-1, 1)] \
    + [((sx * 17.0, 0.7, 14.6), (sx * 10.5, 0.7, 24.6), 0.5) for sx in (-1, 1)] + [((sx * 4.0, 0.7, 14.6), (sx * 10.5, 0.7, 24.6), 0.5) for sx in (-1, 1)] \
    + [((-3.9, -0.6, 31.6), (3.9, -0.6, 31.6), 0.5), ((3.0, 0.0, 32.0), (0.0, 3.3, 46.0), 0.6), ((-3.0, 0.0, 32.0), (0.0, 3.3, 46.0), 0.6)]


class RoofMist:
    """A thin volume along the ridges. Pure function of t."""
    VOX, LO, N = 0.65, (-62.0, -8.0, 13.0), (204, 84, 62)

    def __init__(self, parent, n=42000):
        import numpy as np
        from . import ocean
        rng = np.random.default_rng(2207)
        w = np.array([k * np.linalg.norm(np.subtract(b, a)) for a, b, k in RIDGES])
        i = rng.choice(len(RIDGES), n, p=w / w.sum())
        A, B = np.array([r[0] for r in RIDGES])[i], np.array([r[1] for r in RIDGES])[i]
        self.p = A + (B - A) * rng.random((n, 1))
        self.life = 2.4
        self.phase, self.pace = rng.random(n), rng.uniform(0.45, 1.05, n)
        self.wild, self.r = rng.normal(0, 1, (n, 3)), rng.random((n, 3))
        vol = bpy.data.volumes.new('roof_mist')
        vol.render.step_size = 1.3                                       # metres, twice its own grain: half the marching
        vol.materials.append(ocean.mist())
        self.ob = geo.link(bpy.data.objects.new('roof_mist', vol), parent=parent)
        self.ob.visible_shadow = False

    def update(self, t):
        import numpy as np
        from . import ocean
        age = np.mod(t / self.life + self.phase, 1.0) * self.life
        born = t - age
        # it comes off in gusts that run along the roofs
        q = np.stack([self.p[:, 0] * 0.11 - born * 1.5, self.p[:, 1] * 0.11 + self.p[:, 2] * 0.05 - born * 0.9], axis=1)
        gust = geo.smoothstep(0.36, 0.78, geo.noise(q, 1.0, 71))
        go = 9.5 * self.pace * age
        p = self.p.copy()
        p[:, 0] += site.WINDV[0] * go * 1.5 + self.wild[:, 0] * (0.12 + 0.55 * age) + 0.5 * np.sin(born * 2.1 + self.p[:, 1]) * age
        p[:, 1] += site.WINDV[1] * go * 0.8 + self.wild[:, 1] * (0.12 + 0.55 * age)
        p[:, 2] += 0.2 + 1.5 * age - 0.75 * age * age + self.wild[:, 2] * (0.08 + 0.35 * age)
        w = gust * np.exp(-age / 0.85) * geo.smoothstep(0.0, 0.10, age) * geo.smoothstep(self.life, self.life - 0.5, age)
        ocean.mist_grid(self.ob, p, w, t, self.LO, self.N, self.VOX, 0.042, 'roof')
