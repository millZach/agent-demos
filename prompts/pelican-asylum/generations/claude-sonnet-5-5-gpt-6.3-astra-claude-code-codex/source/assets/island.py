"""Null Island at night: the rock, the black sea, the cobbled forecourt, the iron gate and its sign,
the front of St. Pelagia's with its barred windows and front door, and the lighthouse.

    root = build_island(detail='full')      ('low' for CPU framing checks)
    set_gate(root, u)                       0 shut .. 1 swung inward
    set_front_door(root, u)                 0 shut .. 1 swung into the corridor
    set_beam(root, angle, volume=True)      lighthouse, radians about Z; 0 points one beam along +X
    set_haze(root, on)                      the courtyard's wet air (costly with the camera inside it)
    set_sea(root, t)                        swell, foam and spray
    set_rainfall(root, t)                   rings in the puddles
    set_lamps(root, t)                      window and lamp flicker
    set_splash(root, since, pos)            water thrown up by a crash `since` seconds after it lands
    set_visible(root, on)                   hide the whole exterior for indoor shots

Places are those of shots.py: paving tops at GROUND (what shots.ground() returns outside), the gate
at GATE_Y, the front door at y = 0, the crash at shots.WRECK, the sea at SEA_Z. The wet cobbles run from
the cliff head (y = -15) past the gate to the front wall, with flagstones from gate to door. Behind the
front wall nothing of this module stands below the roof, and the rock stays under the room floors.
Light the scene with assets/sky.py as well. Import with the draft folder on sys.path (for shots).
"""

import math

import bpy
import numpy as np
from mathutils import Vector

import shots

from . import geo, mats, sky
from .geo import Builder, V, norm
from .props import light

GY = shots.GATE_Y
SEA_Z = sky.SEA_Z
GROUND = -0.025                                    # top of the paving, outside
WATER = GROUND - 0.0085                           # low courses flood, high faces still clear the water
GATE_POOL = (0.12, GY - 0.56, 0.0)
POOL_SCALE = (0.60, 1.0, 0.0)
POOL_RISE = 0.006                                  # shallow runoff over the higher gate apron
CENTRE = np.array((0.0, 8.0))                      # of the rock
LIGHTHOUSE = (-17.0, 6.0)
BEAM_Z = 11.1
BUILDING = (-12.3, 12.3, -0.3, 26.3)               # footprint
EAVE = 6.8

_parts = {}


# ===================================================================== materials

def _pos(t):
    return t.n('NewGeometry').outputs['Position']


@mats.cached
def isle_masonry(name):
    """Fixed, metre-scale weathering. A single damp pattern crosses the joints.
    Keep the porous pointing rough even when the fired faces pick up the sky.
    """
    dry, wet, scale, relief = {
        'brick':  (0.64, 0.31, 50.0, 0.0028),
        'mortar': (0.83, 0.58, 74.0, 0.0025),
        'stone':  (0.57, 0.24, 38.0, 0.0032),
        'cobble': (0.59, 0.29, 56.0, 0.0046),
    }[name]
    t = mats.Tree('is_' + name)
    pos = _pos(t)
    col = t.attr('col').outputs['Color']
    patch = t.noise(pos, 1.35, 5.0, 0.62)
    grain = t.noise(pos, scale, 2.0, 0.56)
    base = t.vmath('MULTIPLY', col, t.ramp(patch, 0.33, 0.67, 0.72, 1.30))
    base = t.vmath('MULTIPLY', base, t.ramp(grain, 0.30, 0.70, 0.79, 1.20))
    if name == 'cobble':
        # Fractured, worn grain across the crowns. Under a pool it is the
        # air/water boundary that should reflect the lamps, not every stone.
        z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
        xy = t.vmath('MULTIPLY', t.vmath('SUBTRACT', pos, GATE_POOL), POOL_SCALE)
        radius = t.n('VectorMath', {'operation': 'LENGTH'}, Vector=xy).outputs['Value']
        level = t.ramp(radius, 0.77, 1.69, WATER + POOL_RISE, WATER)
        exposed = t.ramp(t.math('SUBTRACT', z, level), -0.001, 0.0015)
        damp = t.ramp(t.noise(pos, 2.4, 4.0, 0.60), 0.33, 0.63, 0.14, 1.0)
        damp = t.math('MULTIPLY', damp, exposed)
        base = t.vmath('MULTIPLY', base, (1.19, 1.17, 1.14))
    else:
        z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
        # Wind-driven wash, narrower drips, then the ragged tide line above the paving.
        wash = t.noise(t.vmath('MULTIPLY', pos, (2.6, 2.6, 0.48)), 1.0, 4.0, 0.59)
        drip = t.noise(t.vmath('MULTIPLY', pos, (22.0, 22.0, 1.8)), 1.0, 3.0, 0.55)
        rain = t.math('ADD', wash, t.math('MULTIPLY', t.math('SUBTRACT', drip, 0.50), 0.52))
        foot = t.math('SUBTRACT', z, t.math('MULTIPLY', t.math('SUBTRACT', patch, 0.50), 1.45))
        low = t.ramp(foot, 0.02, 0.86, 1.0, 0.0)
        damp = t.math('MAXIMUM', low, t.ramp(rain, 0.38, 0.69, 0.05, 1.0))
        growth = t.math('MULTIPLY', low, t.ramp(wash, 0.40, 0.64, 0.0, 0.73))
        base = t.mix(growth, base, (0.024, 0.032, 0.014))
        # Pale mineral fringes break at the wettest part of each run.
        salt = t.math('MULTIPLY', t.ramp(patch, 0.56, 0.68), t.ramp(drip, 0.53, 0.66, 0.0, 0.23))
        base = t.mix(t.math('MULTIPLY', salt, t.math('SUBTRACT', 1.0, damp)), base, (0.24, 0.22, 0.17))
    base = t.vmath('MULTIPLY', base, t.ramp(damp, 0.0, 1.0, 1.05, 0.69))
    rough = t.ramp(damp, 0.0, 1.0, dry, wet, False)
    # Broad worn areas and fine grit, no displacement or animated noise.
    relief_map = t.math('ADD', grain, t.math('MULTIPLY', t.noise(pos, 9.0, 3.0, 0.58), 1.7))
    p = t.principled(Base_Color=base, Roughness=rough, Normal=t.bump(relief_map, relief, 0.78))
    if name == 'cobble':
        t.set(p, 'Specular_IOR_Level', t.math('MULTIPLY', exposed, 0.39))
    # Existing flash-aware aerial perspective, starting within the gate-to-door walk.
    # The optional haze_court volume and its switch remain independent.
    t.surface(sky.fogged(t, p, start=2.5))
    return t.m


@mats.cached
def isle_surf(name, rough, bump_scale, bump_dist, metal=0.0, streak=0.0, moss=0.0, mottle=0.35, spec=0.5):
    """Weathered matter coloured by the 'col' attribute: blotches, rain streaks, moss, haze."""
    t = mats.Tree('is_' + name)
    col = t.attr('col').outputs['Color']
    pos = _pos(t)
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 1.9, 7.0, 0.66), 0.32, 0.68, 1.0 - mottle, 1.0 + mottle))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 26.0, 4.0, 0.6), 0.3, 0.7, 0.82, 1.18))
    if streak:
        s = t.noise(t.vmath('MULTIPLY', pos, (7.0, 7.0, 0.38)), 1.0, 5.0, 0.62)
        base = t.mix(t.math('MULTIPLY', t.ramp(s, 0.50, 0.66), streak), base, t.vmath('MULTIPLY', base, (0.28, 0.30, 0.30)))
        run = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (11.0, 11.0, 0.6)), 1.0, 4.0, 0.6), 0.62, 0.72)
        base = t.mix(t.math('MULTIPLY', run, streak * 0.45), base, (0.16, 0.17, 0.15))     # salt bloom
    if moss:
        z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
        low = t.ramp(z, 0.0, 2.2, 1.0, 0.08)
        m = t.math('MULTIPLY', t.ramp(t.noise(pos, 1.6, 9.0, 0.74), 0.50, 0.61), low)
        base = t.mix(t.math('MULTIPLY', m, moss), base, (0.016, 0.028, 0.008))
    rr = t.ramp(t.noise(pos, 2.4, 5.0), 0.36, 0.64, rough * 0.55, min(rough * 1.35, 1.0))
    h = t.math('ADD', t.noise(pos, bump_scale, 5.0, 0.65), t.math('MULTIPLY', t.noise(pos, bump_scale * 0.22, 3.0), 1.6))
    p = t.principled(Base_Color=base, Roughness=rr, Metallic=metal, Normal=t.bump(h, bump_dist, 0.85),
                     Specular_IOR_Level=spec)
    t.surface(sky.fogged(t, p))
    return t.m


@mats.cached
def isle_rock_mat():
    t = mats.Tree('is_rock')
    geom = t.n('NewGeometry')
    pos = geom.outputs['Position']
    nz = t.n('SeparateXYZ', None, Vector=geom.outputs['Normal']).outputs['Z']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    base = t.mix(t.ramp(t.noise(pos, 0.55, 8.0, 0.7), 0.36, 0.66), (0.024, 0.023, 0.023), (0.085, 0.068, 0.050))
    band = t.noise(t.vmath('MULTIPLY', pos, (0.12, 0.12, 3.4)), 1.0, 5.0, 0.6)
    base = t.mix(t.ramp(band, 0.47, 0.60), base, t.vmath('MULTIPLY', base, (1.75, 1.55, 1.35)))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 11.0, 6.0, 0.7), 0.3, 0.7, 0.6, 1.4))
    seep = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (1.6, 1.6, 0.30)), 1.0, 5.0, 0.65), 0.60, 0.70)
    base = t.mix(t.math('MULTIPLY', seep, 0.7), base, (0.075, 0.030, 0.010))
    lichen = t.math('MULTIPLY', t.ramp(t.noise(pos, 2.1, 11.0, 0.76), 0.55, 0.61),
                    t.math('MULTIPLY', t.ramp(nz, 0.35, 0.80), t.ramp(z, -2.0, -0.9)))
    base = t.mix(lichen, base, (0.085, 0.098, 0.060))
    tide = t.ramp(z, SEA_Z + 0.35, SEA_Z + 1.05, 1.0, 0.0)
    base = t.mix(tide, base, (0.005, 0.008, 0.005))
    barn = t.math('MULTIPLY', t.ramp(t.voronoi(pos, 34.0), 0.12, 0.34, 1.0, 0.0),
                  t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', z, SEA_Z + 0.95)), 0.15, 0.6, 1.0, 0.0))
    barn = t.math('MULTIPLY', barn, t.ramp(t.noise(pos, 3.0), 0.46, 0.58))
    base = t.mix(barn, base, (0.15, 0.14, 0.11))
    wet = t.ramp(t.noise(pos, 3.1, 5.0), 0.40, 0.62, 0.16, 0.52)
    wet = t.math('MINIMUM', wet, t.ramp(z, SEA_Z + 0.5, SEA_Z + 1.4, 0.09, 1.0))
    pool = t.math('MULTIPLY', t.ramp(nz, 0.955, 0.99), t.ramp(t.noise(pos, 1.5, 3.0), 0.52, 0.56))
    wet = t.math('MULTIPLY', wet, t.math('SUBTRACT', 1.0, t.math('MULTIPLY', pool, 0.9)))
    cracks = t.voronoi(t.vmath('ADD', t.vmath('MULTIPLY', pos, (1.0, 1.0, 2.2)),
                               t.vmath('MULTIPLY', t.noise(pos, 2.5), (0.6, 0.6, 0.6))), 2.6, 'DISTANCE_TO_EDGE')
    n1 = t.bump(t.ramp(cracks, 0.0, 0.10), 0.06, 0.8)
    n2 = t.bump(t.noise(pos, 7.0, 6.0, 0.68), 0.075, 0.9, n1)
    n3 = t.bump(t.noise(pos, 55.0, 3.0, 0.6), 0.006, 0.8, n2)
    p = t.principled(Base_Color=base, Roughness=wet, Normal=n3, Specular_IOR_Level=0.5)
    t.surface(sky.fogged(t, p))
    return t.m


SEA_GLINT = 0.2       # share of its reflection of the back moon the sea keeps (1.0: a white field, like snow)
SEA_FOAM = 0.42       # brightness of the foam: any brighter or any thicker and from high up it is snow


@mats.cached
def isle_sea_mat():
    t = mats.Tree('is_sea')
    pos = _pos(t)
    foam_a = t.attr('foam').outputs['Fac']
    clock = t.n('Value')
    clock.name = 'TIME'
    drift = t.n('CombineXYZ', None, X=t.math('MULTIPLY', clock.outputs[0], 0.35),
                Y=t.math('MULTIPLY', clock.outputs[0], 0.18), Z=t.math('MULTIPLY', clock.outputs[0], 0.22)).outputs[0]
    moving = t.vmath('ADD', pos, drift)
    n1 = t.bump(t.noise(moving, 1.35, 5.0, 0.62, 0.5), 0.13, 0.9)
    n2 = t.bump(t.noise(moving, 6.5, 3.0, 0.6), 0.022, 0.8, n1)
    water = t.principled(Base_Color=(0.0022, 0.0052, 0.0068, 1), Roughness=0.075, IOR=1.333, Normal=n2,
                         Specular_IOR_Level=0.5)
    # Trim the sea's mirror image of the back moon and nothing else: where the view ray bounces off the surface
    # toward that moon, the shine gives way to the dark of the water itself
    deep = t.n('BsdfDiffuse', None, Color=(0.0022, 0.0052, 0.0068, 1), Normal=n2)
    view = t.n('NewGeometry').outputs['Incoming']
    bounce = t.vmath('REFLECT', t.vmath('MULTIPLY', view, (-1.0, -1.0, -1.0)), n2)
    toward = t.n('VectorMath', {'operation': 'DOT_PRODUCT'})
    t.set(toward, '0', bounce)
    t.set(toward, '1', tuple(-norm(V(*sky.MOON_RIM_TRAVEL))))
    path = t.ramp(toward.outputs['Value'], math.cos(math.radians(32.0)), math.cos(math.radians(12.0)),
                  0.0, 1.0 - SEA_GLINT)
    shine = t.n('MixShader')
    t.set(shine, '0', path)
    t.set(shine, '1', water.outputs[0])
    t.set(shine, '2', deep.outputs[0])
    churn = t.noise(moving, 1.9, 10.0, 0.76)
    warp = t.vmath('ADD', moving, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=moving, Scale=1.1,
                                                          Detail=3.0).outputs['Color'], (1.1, 1.1, 0.4)))
    lace = t.ramp(t.voronoi(warp, 2.6, 'DISTANCE_TO_EDGE'), 0.0, 0.30, 1.0, 0.08)
    amount = t.math('ADD', foam_a, t.math('MULTIPLY', t.math('SUBTRACT', churn, 0.52), 1.9))
    mask = t.math('MULTIPLY', t.ramp(amount, 0.44, 1.05), lace)
    white = t.principled(Base_Color=(0.22 * SEA_FOAM, 0.27 * SEA_FOAM, 0.31 * SEA_FOAM, 1), Roughness=0.8,
                         Normal=t.bump(churn, 0.08, 0.9))
    mix = t.n('MixShader')
    t.set(mix, '0', mask)
    t.set(mix, '1', shine.outputs[0])
    t.set(mix, '2', white.outputs[0])
    t.surface(sky.fogged(t, mix, 0.0062, 14.0))
    return t.m


@mats.cached
def isle_puddle_mat():
    """Standing water: a mirror at grazing angles, with rain rings and a wind shiver."""
    t = mats.Tree('is_puddle')
    pos = _pos(t)
    clock = t.n('Value')
    clock.name = 'TIME'
    # A slow wind across elongated ripples, with a single absolute film clock.
    drift = t.n('CombineXYZ', None, X=t.math('MULTIPLY', clock.outputs[0], 0.16),
                Y=t.math('MULTIPLY', clock.outputs[0], 0.052)).outputs[0]
    wind = t.vmath('MULTIPLY', t.vmath('SUBTRACT', pos, drift), (1.65, 0.72, 1.0))
    total = t.math('MULTIPLY', t.noise(wind, 7.0, 3.0, 0.5, 0.32), 0.91)
    for scale, rate, offset in ((3.1, 1.13, 0.0), (4.6, 1.51, 0.41), (6.3, 1.76, 0.77)):
        cells = t.n('TexVoronoi', {'voronoi_dimensions': '2D'},
                    Vector=t.vmath('ADD', pos, (offset, offset * 1.7, 0.0)), Scale=scale)
        seed = t.n('SeparateColor', None, Color=cells.outputs['Color']).outputs[0]
        phase = t.math('FRACT', t.math('ADD', t.math('MULTIPLY', clock.outputs[0], rate), t.math('MULTIPLY', seed, 7.3)))
        x = t.math('SUBTRACT', cells.outputs['Distance'], t.math('MULTIPLY', phase, 0.56))
        envelope = t.math('EXPONENT', t.math('MULTIPLY', t.math('MULTIPLY', x, x), -165.0))
        ring = t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', x, 44.0)), envelope)
        life = t.math('MULTIPLY', t.ramp(phase, 0.0, 0.13), t.ramp(phase, 0.14, 0.98, 1.0, 0.0))
        total = t.math('ADD', total, t.math('MULTIPLY', ring, life))
    normal = t.bump(total, 0.00155, 0.82)
    fres = t.n('Fresnel', None, IOR=1.333, Normal=normal)
    amount = t.ramp(fres.outputs[0], 0.0, 1.0, 0.085, 1.0, False)
    gloss = t.principled(Base_Color=(0.90, 0.93, 0.95, 1), Metallic=1.0, Roughness=0.052, Normal=normal)
    clear = t.n('BsdfTransparent', None, Color=(0.70, 0.72, 0.66, 1))
    mix = t.n('MixShader')
    t.set(mix, '0', amount)
    t.set(mix, '1', clear.outputs[0])
    t.set(mix, '2', gloss.outputs[0])
    t.surface(mix)
    return t.m


@mats.cached
def isle_glass_mat():
    t = mats.Tree('is_glass')
    pos = _pos(t)
    normal = t.bump(t.noise(pos, 5.0, 2.0), 0.012, 0.5)
    fres = t.n('Fresnel', None, IOR=1.5, Normal=normal)
    amount = t.ramp(fres.outputs[0], 0.0, 1.0, 0.05, 1.0, False)
    gloss = t.principled(Base_Color=(0.75, 0.80, 0.86, 1), Metallic=1.0, Roughness=0.03, Normal=normal)
    dirt = t.ramp(t.noise(pos, 4.0, 7.0, 0.7), 0.42, 0.68, 0.86, 0.45)
    clear = t.n('BsdfTransparent', None, Color=t.vmath('MULTIPLY', (1.0, 0.97, 0.90), dirt))
    mix = t.n('MixShader')
    t.set(mix, '0', amount)
    t.set(mix, '1', clear.outputs[0])
    t.set(mix, '2', gloss.outputs[0])
    t.surface(mix)
    return t.m


ROOM_GAIN = 0.22  # keeps a window's average light as it was when the picture read (0, 0) everywhere


@mats.cached
def isle_room_mat():
    """What is behind a window. Object colour: r = brightness, g = seed. Coordinates in 'pane' 0..1
    (not 'uv': Cycles takes that name to mean a UV map, which these meshes lack)."""
    t = mats.Tree('is_room')
    uv = t.attr('pane').outputs['Vector']
    sep = t.n('SeparateXYZ', None, Vector=uv)
    u, v = sep.outputs['X'], sep.outputs['Y']
    info = t.n('SeparateColor', None, Color=t.n('ObjectInfo').outputs['Color'])
    power, seed = info.outputs[0], info.outputs[1]
    shifted = t.vmath('ADD', uv, t.n('CombineXYZ', None, X=t.math('MULTIPLY', seed, 13.0),
                                     Y=t.math('MULTIPLY', seed, 29.0), Z=0.0).outputs[0])
    grad = t.ramp(v, 0.0, 1.0, 0.22, 1.20, False)
    fold = t.math('SINE', t.math('ADD', t.math('MULTIPLY', u, 46.0), t.math('MULTIPLY', t.noise(shifted, 5.0), 9.0)))
    side = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', u, 0.5)), 0.20, 0.34)
    curtain = t.math('SUBTRACT', 1.0, t.math('MULTIPLY', side, t.math('ADD', 0.62, t.math('MULTIPLY', fold, 0.22))))
    blot = t.ramp(t.noise(shifted, 2.4, 6.0, 0.7), 0.3, 0.7, 0.55, 1.35)
    k = t.math('MULTIPLY', power, t.math('MULTIPLY', grad, t.math('MULTIPLY', curtain, blot)))
    e = t.n('Emission', None, Color=(1.0, 0.47, 0.14, 1), Strength=t.math('MULTIPLY', k, ROOM_GAIN))
    t.surface(e)
    return t.m


@mats.cached
def isle_haze_mat():
    """Wet air. It thins as a strike lands: thick haze under a hard sun is a white-out."""
    t = mats.Tree('is_haze')
    t.volume(t.n('VolumePrincipled', None, Color=(0.75, 0.8, 0.82, 1), Density=sky._value(t, 0.011, -0.75),
                 Anisotropy=0.35))
    return t.m


@mats.cached
def isle_beam_mat():
    t = mats.Tree('is_beam')
    pos = t.n('TexCoord').outputs['Object']
    sep = t.n('SeparateXYZ', None, Vector=pos)
    x = t.math('ABSOLUTE', sep.outputs['X'])
    radius = t.math('ADD', 0.32, t.math('MULTIPLY', x, 2.28 / 40.0))
    drop = t.math('ADD', sep.outputs['Z'], t.math('MULTIPLY', x, 1.2 / 40.0))
    r2 = t.math('ADD', t.math('MULTIPLY', sep.outputs['Y'], sep.outputs['Y']), t.math('MULTIPLY', drop, drop))
    r = t.math('DIVIDE', t.math('SQRT', r2), radius)
    core = t.math('MAXIMUM', t.math('SUBTRACT', 1.0, t.math('MULTIPLY', r, r)), 0.0)
    fall = t.math('EXPONENT', t.math('MULTIPLY', x, -1.0 / 17.0))
    rain = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (0.35, 1.6, 1.6)), 1.0, 4.0, 0.62), 0.30, 0.72, 0.45, 1.5)
    k = t.math('MULTIPLY', t.math('MULTIPLY', t.math('MULTIPLY', core, core), fall), t.math('MULTIPLY', rain, 0.11))
    k = t.math('DIVIDE', k, t.math('ADD', 1.0, t.math('MULTIPLY', x, 0.05)))
    e = t.n('Emission', None, Color=(0.78, 0.86, 1.0, 1), Strength=k)
    t.volume(e)
    return t.m


def _glow(name, color, strength):
    return mats.emission('is_' + name, color[0], color[1], color[2], strength)


# ===================================================================== small geometry helpers

def _chamfer_template():
    index, faces = {}, []
    signs = (-1, 1)
    for sx in signs:
        for sy in signs:
            for sz in signs:
                for a in range(3):
                    index[(sx, sy, sz, a)] = len(index)
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in signs:                                   # six faces
            quad = []
            for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                key = [0, 0, 0]
                key[a], key[b], key[c] = s, sb, sc
                quad.append(index[(*key, a)])
            faces.append(quad)
        for sb in signs:                                  # twelve edges, those running along a
            for sc in signs:
                lo, hi = [0, 0, 0], [0, 0, 0]
                lo[a], lo[b], lo[c] = -1, sb, sc
                hi[a], hi[b], hi[c] = 1, sb, sc
                faces.append([index[(*lo, b)], index[(*hi, b)], index[(*hi, c)], index[(*lo, c)]])
    tris = [[index[(sx, sy, sz, a)] for a in range(3)] for sx in signs for sy in signs for sz in signs]
    keys = list(index)
    pts = np.array([[k[i] * (1.0 if i == k[3] else 0.7) for i in range(3)] for k in keys], float)

    def outward(f):
        p = pts[f]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        return f if np.dot(n, p.mean(0)) > 0 else f[::-1]

    return (np.array(keys), np.array([outward(f) for f in faces], np.int64),
            np.array([outward(f) for f in tris], np.int64))


_CK, _CQ, _CT = _chamfer_template()


def block(B, centre, size, color, rot=None, c=0.012):
    """A box with chamfered edges, so that every stone and plank catches a line of light."""
    h = np.asarray(size, float) / 2
    c = min(c, float(h.min()) * 0.6)
    s = _CK[:, :3].astype(float)
    own = np.eye(3)[_CK[:, 3]]
    v = s * (h - c * (1.0 - own))
    if rot is not None:
        v = v @ np.asarray(rot).T
    B.add(v + np.asarray(centre, float), _CQ, _CT, color=color)


def rod(B, a, b, radius, color, sides=8):
    path = np.array([a, b], float)
    d = path[1] - path[0]
    up = (1.0, 0.0, 0.0) if abs(d[2]) > 0.9 * np.linalg.norm(d) else (0.0, 0.0, 1.0)
    v, q, tri = geo.tube(path, radius, sides, up=up)
    B.add(v, q, tri, color=color)


def sweep(B, path, radius, color, sides=8):
    v, q, tri = geo.tube(np.asarray(path, float), radius, sides, up=(0.31, 0.52, 0.8))
    B.add(v, q, tri, color=color)


def revolve(B, profile, centre, color, sides=48, wobble=0.0, seed=0):
    """profile: (z, radius) pairs, turned about the vertical through `centre` (x, y)."""
    prof = np.asarray(profile, float)
    th = np.linspace(0, geo.TAU, sides, endpoint=False)
    v = np.stack([centre[0] + prof[:, 1:2] * np.cos(th), centre[1] + prof[:, 1:2] * np.sin(th),
                  np.repeat(prof[:, :1], sides, axis=1)], axis=-1)
    if wobble:
        v[..., :2] += ((geo.noise(v, 3.0, seed) - 0.5) * wobble)[..., None]
    col = color(v) if callable(color) else color
    if callable(color):
        col = col.reshape(-1, 3)
    B.add(v.reshape(-1, 3), quads=geo.grid_faces(len(prof), sides, wrap_v=True), color=col)


def quad(name, pts, mat, parent, uv=None, color=None):
    attrs = {'pane': (np.asarray(uv, float), 'FLOAT_VECTOR')} if uv is not None else None
    return geo.mesh_obj(name, np.asarray(pts, float), np.arange(4)[None, :], color=color, mat=mat, parent=parent,
                        smooth=False, attrs=attrs)


# ===================================================================== lettering
# A Victorian serif drawn by hand: thick verticals, thin horizontals, slab feet. Cap height 1.

_TK, _TN = 0.165, 0.062


def _v(x, y0, y1, w):
    return [[(x - w / 2, y0), (x + w / 2, y0), (x + w / 2, y1), (x - w / 2, y1)]]


def _h(x0, x1, y, w=_TN):
    return [[(x0, y - w / 2), (x1, y - w / 2), (x1, y + w / 2), (x0, y + w / 2)]]


def _d(p0, p1, w):
    return [[(p0[0] - w / 2, p0[1]), (p0[0] + w / 2, p0[1]), (p1[0] + w / 2, p1[1]), (p1[0] - w / 2, p1[1])]]


def _foot(x, half=0.15):
    return _h(x - half, x + half, _TN / 2)


def _head(x, half=0.15):
    return _h(x - half, x + half, 1.0 - _TN / 2)


def _ribbon(points, widths):
    p = np.array(points, float)
    d = np.gradient(p, axis=0)
    n = norm(np.stack([-d[:, 1], d[:, 0]], axis=1))
    w = np.broadcast_to(widths, (len(p),))[:, None] / 2
    a, b = p + n * w, p - n * w
    return [[tuple(b[i]), tuple(b[i + 1]), tuple(a[i + 1]), tuple(a[i])] for i in range(len(p) - 1)]


def _arc(cx, cy, rx, ry, a0, a1, thin=_TN, thick=_TK, steps=22):
    a = np.radians(np.linspace(a0, a1, steps))
    pts = np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], axis=1)
    return _ribbon(pts, thin + (thick - thin) * np.cos(a) ** 2)


def _glyph(ch):
    t, n = _TK, _TN
    mid = 0.5 - n / 2
    if ch == ' ':
        return 0.34, []
    if ch == 'I':
        return 0.34, _v(0.17, 0, 1, t) + _foot(0.17) + _head(0.17)
    if ch == 'T':
        return 0.76, _h(0.02, 0.74, 1 - n / 2) + _v(0.38, 0, 1, t) + _foot(0.38) + _v(0.05, 0.74, 1, n) + _v(0.71, 0.74, 1, n)
    if ch == 'L':
        return 0.68, _v(0.18, 0, 1, t) + _head(0.18) + _h(0.02, 0.66, n / 2) + _v(0.63, 0, 0.27, n)
    if ch == 'E':
        return 0.70, (_v(0.18, 0, 1, t) + _h(0.02, 0.64, 1 - n / 2) + _h(0.18, 0.49, 0.52) + _h(0.02, 0.66, n / 2)
                      + _v(0.61, 0.76, 1, n) + _v(0.47, 0.39, 0.65, n) + _v(0.63, 0, 0.25, n))
    if ch == 'P':
        top = 1 - n / 2
        return 0.70, (_v(0.18, 0, 1, t) + _foot(0.18) + _h(0.02, 0.38, top) + _h(0.18, 0.38, 0.47)
                      + _arc(0.37, (top + 0.47) / 2, 0.26, (top - 0.47) / 2, -90, 90, n, t * 0.95))
    if ch == 'D':
        return 0.82, (_v(0.18, 0, 1, t) + _h(0.02, 0.37, 1 - n / 2) + _h(0.02, 0.37, n / 2)
                      + _arc(0.36, 0.5, 0.36, 0.5 - n / 2, -90, 90))
    if ch == 'A':
        return 0.82, (_d((0.11, 0), (0.39, 1), n * 1.2) + _d((0.69, 0), (0.43, 1), t) + _h(0.24, 0.57, 0.31)
                      + _foot(0.11, 0.11) + _foot(0.69, 0.15) + _h(0.34, 0.47, 1 - n / 2))
    if ch == 'N':
        return 0.84, (_v(0.13, 0, 1, n) + _v(0.71, 0, 1, n) + _d((0.69, 0), (0.17, 1), t)
                      + _head(0.12, 0.12) + _foot(0.13, 0.12) + _head(0.71, 0.12))
    if ch == 'M':
        return 1.00, (_v(0.13, 0, 1, n) + _d((0.49, 0), (0.18, 1), t) + _d((0.49, 0), (0.80, 1), n)
                      + _v(0.83, 0, 1, t) + _foot(0.13, 0.12) + _foot(0.83, 0.16) + _head(0.14, 0.12) + _head(0.84, 0.12))
    if ch == 'U':
        pts = np.radians(np.linspace(180, 360, 22))
        bowl = np.stack([0.41 + 0.255 * np.cos(pts), 0.29 + (0.29 - n / 2) * np.sin(pts)], axis=1)
        widths = n + (t - n) * np.maximum(-np.cos(pts), 0) ** 1.5
        return 0.82, (_v(0.155, 0.29, 1, t) + _v(0.665, 0.29, 1, n) + _ribbon(bowl, widths)
                      + _head(0.155) + _head(0.665, 0.12))
    if ch == 'Y':
        return 0.78, (_d((0.39, 0.47), (0.13, 1), t) + _d((0.39, 0.47), (0.66, 1), n) + _v(0.39, 0, 0.50, t * 0.92)
                      + _head(0.13, 0.13) + _head(0.66, 0.11) + _foot(0.39))
    if ch == 'S':
        pts = geo.catmull([(0.50, 0.84), (0.43, 0.955), (0.29, 0.975), (0.14, 0.91), (0.10, 0.77), (0.18, 0.62),
                           (0.33, 0.53), (0.47, 0.44), (0.54, 0.28), (0.48, 0.11), (0.32, 0.028), (0.16, 0.05),
                           (0.08, 0.18)], 34)
        s = np.linspace(0, 1, 34)
        widths = n + (t * 0.96 - n) * np.exp(-((s - 0.5) / 0.19) ** 2)
        return 0.64, _ribbon(pts, widths) + _v(0.505, 0.74, 0.975, n) + _v(0.075, 0.02, 0.27, n)
    if ch == 'G':
        return 0.82, (_arc(0.42, 0.5, 0.35, 0.5 - n / 2, 42, 318) + _v(0.70, 0.08, 0.40, t * 0.9)
                      + _h(0.54, 0.86, 0.40) + _v(0.68, 0.74, 0.97, n))
    if ch == '0':
        return 0.66, _arc(0.33, 0.5, 0.25, 0.5 - n / 2, 0, 360, steps=40)
    if ch == '°':
        return 0.36, _arc(0.18, 0.84, 0.11, 0.13, 0, 360, n * 0.85, n * 0.85)
    if ch == '.':
        return 0.26, _v(0.12, 0.0, 0.14, 0.13)
    if ch == "'":
        return 0.22, [[(0.07, 0.70), (0.095, 0.70), (0.17, 1.0), (0.04, 1.0)]]
    if ch == 'V':
        return 0.78, (_d((0.39, 0), (0.13, 1), t) + _d((0.39, 0), (0.66, 1), n) + _head(0.13, 0.13) + _head(0.66, 0.11))
    if ch == 'X':
        return 0.76, (_d((0.63, 0), (0.13, 1), t) + _d((0.13, 0), (0.63, 1), n) + _head(0.13, 0.13) + _head(0.63, 0.11)
                      + _foot(0.13, 0.11) + _foot(0.63, 0.13))
    raise KeyError('no glyph for %r' % ch)


def serif_width(text, height):
    return (sum(_glyph(c)[0] + 0.07 for c in text) - 0.07) * height


def serif(B, text, height, centre, color, right=(1, 0, 0), up=(0, 0, 1), depth=0.016, max_width=None):
    """Raised serif capitals centred on `centre` (the middle of the baseline), facing right x up."""
    r, u = np.array(right, float), np.array(up, float)
    face = np.cross(r, u)
    width = serif_width(text, height)
    squeeze = min(1.0, max_width / width) if max_width else 1.0
    x = -width * squeeze / 2
    c = np.asarray(centre, float)
    count = 0
    for ch in text:
        w, polys = _glyph(ch)
        for poly in polys:
            p = np.array(poly, float) * height
            pts = c + r * (x + p[:, 0:1] * squeeze) + u * p[:, 1:2]
            area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
            if area < 0:
                pts = pts[::-1]
            lift = depth + (count % 7) * 0.00035          # strokes cross: never in the same plane
            count += 1
            v = np.vstack([pts, pts + face * lift])
            quads = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            B.add(v, quads=quads, color=color)
        x += (w + 0.07) * height * squeeze


# ===================================================================== rock

def outline(theta):
    """Distance from CENTRE to the cliff edge at angle theta (radians, from +X)."""
    c, s = np.cos(theta), np.sin(theta)
    a, b = 20.5, np.where(s < 0, 23.6, 23.0)
    r = 1.0 / np.sqrt((c / a) ** 2 + (s / b) ** 2)
    p = np.stack([c * 4.0, s * 4.0], axis=-1)
    rough = (geo.fbm(p, 1.0, 4, 61) - 0.5) * 4.6
    calm = 1.0 - 0.8 * np.exp(-((np.angle(np.exp(1j * (theta + math.pi / 2)))) / 0.42) ** 2)  # the forecourt
    r = r + rough * calm
    x0, x1, y0, y1 = BUILDING
    reach_x = np.where(c > 0, x1 - CENTRE[0], CENTRE[0] - x0) / np.maximum(np.abs(c), 1e-6)
    reach_y = np.where(s > 0, y1 - CENTRE[1], CENTRE[1] - y0) / np.maximum(np.abs(s), 1e-6)
    r = np.maximum(r, np.minimum(reach_x, reach_y) + 1.5)
    tower = math.atan2(LIGHTHOUSE[1] - CENTRE[1], LIGHTHOUSE[0] - CENTRE[0])
    return np.maximum(r, 20.6 * np.exp(-(np.angle(np.exp(1j * (theta - tower))) / 0.6) ** 2))


def _inside(x, y, margin):
    dx, dy = x - CENTRE[0], y - CENTRE[1]
    return np.hypot(dx, dy) < outline(np.arctan2(dy, dx)) - margin


def _stone_mesh(seed, n, mat):
    """One fractured boulder in a unit box: a rounded cube cut by planes, then roughened."""
    rng = np.random.default_rng(seed)
    g = np.linspace(-1, 1, n)
    a, b = np.meshgrid(g, g, indexing='ij')
    a, b, one = a.ravel(), b.ravel(), np.ones(n * n)
    sides = [(one, a, b), (-one, b, a), (b, one, a), (a, -one, b), (a, b, one), (b, a, -one)]
    pts = np.vstack([np.stack(s, axis=1) for s in sides])
    faces = np.vstack([geo.grid_faces(n, n, base=k * n * n) for k in range(6)])
    keys = np.round(pts * 1e5).astype(np.int64)
    _, first, back = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    p = pts[first]
    faces = back.ravel()[faces]
    tri = np.vstack([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]])
    if np.sum(p[tri[:, 0]] * np.cross(p[tri[:, 1]], p[tri[:, 2]])) < 0:
        faces = faces[:, ::-1]
        tri = tri[:, ::-1]
    p = p * (1.0 - 0.32 + 0.32 * 1.25 / np.linalg.norm(p, axis=1, keepdims=True))
    for _ in range(17):
        d = norm(rng.normal(0, 1, 3) * (1.0, 1.0, 0.7))
        s = p @ d - rng.uniform(0.72, 1.08)
        p = p - d * np.maximum(s, 0)[:, None] * 0.96
    nor = geo.vertex_normals(p, tri)
    disp = (geo.fbm(p, 1.4, 5, seed + 3) - 0.5) * 0.46
    ridge = np.abs(geo.noise(p, 3.1, seed + 5) - 0.5)
    disp += (ridge - 0.12) * 0.17
    bed = p[:, 2] * 4.2 + geo.noise(p, 1.7, seed + 9) * 1.6
    disp -= 0.07 * geo.smoothstep(0.80, 0.98, np.abs(np.sin(bed * math.pi / 2)))
    disp += (geo.noise(p, 11.0, seed + 11) - 0.5) * 0.045
    p = p + nor * disp[:, None]
    p /= (p.max(0) - p.min(0))
    p -= (p.max(0) + p.min(0)) / 2
    ob = geo.mesh_obj('stone%d' % seed, p, faces, mat=mat, rest=False)
    me = ob.data
    me.set_sharp_from_angle(angle=math.radians(34))
    bpy.data.objects.remove(ob)
    return me


def _place(name, mesh, loc, scale, rot, parent):
    ob = geo.link(bpy.data.objects.new(name, mesh), parent=parent)
    ob.location, ob.scale, ob.rotation_euler = tuple(loc), tuple(scale), tuple(rot)
    return ob


def _rock(root, detail):
    rng = np.random.default_rng(23)
    mat = isle_rock_mat()
    n = 40 if detail == 'full' else 9
    stones = [_stone_mesh(500 + i, n, mat) for i in range(9 if detail == 'full' else 4)]

    def stone(loc, scale, rz, tilt=0.10, dip=0.07):
        rot = (dip + rng.normal(0, tilt), rng.normal(0, tilt), rz)
        _place('boulder', stones[rng.integers(len(stones))], loc, scale, rot, root)

    # the core that the boulders are bedded in
    na = 300
    th = np.linspace(0, geo.TAU, na, endpoint=False)
    edge = outline(th)
    rings = ((0.0, -0.22, 0), (0.25, -0.22, 0), (0.45, -0.22, 0), (0.62, -0.22, 0), (0.76, -0.22, 0), (0.87, -0.23, 0),
             (0.935, -0.27, 0), (0.955, -0.55, 0.25), (0.968, -1.2, 0.45), (0.962, -2.2, 0.55), (0.99, -3.2, 0.6),
             (0.985, -4.3, 0.6), (1.04, -5.4, 0.7), (1.10, -6.8, 0.8))
    v = []
    for f, z, amp in rings:
        r = edge * f
        pts = np.stack([CENTRE[0] + r * np.cos(th), CENTRE[1] + r * np.sin(th), np.full(na, z)], axis=1)
        if amp:
            radial = np.stack([np.cos(th), np.sin(th), np.zeros(na)], axis=1)
            pts += radial * ((geo.fbm(pts, 0.8, 4, 71) - 0.5) * amp * 3.0)[:, None]
        v.append(pts)
    v = np.array(v)
    geo.mesh_obj('core', v.reshape(-1, 3), geo.grid_faces(len(rings), na, wrap_v=True, flip=True), mat=mat, parent=root,
                 smooth=False)

    # strata: courses of jointed blocks round the cliff, widest at the foot
    courses = ((-5.25, 1.55, 1.45), (-4.45, 1.05, 1.25), (-3.65, 0.65, 1.1), (-2.90, 0.50, 1.0),
               (-2.15, 0.15, 0.9), (-1.45, 0.05, 0.8), (-0.88, -0.20, 0.65), (-0.62, -0.55, 0.50))
    for z, out, tall in courses:
        a = rng.uniform(0, 0.1)
        while a < geo.TAU:
            r = float(outline(a))
            w = 0.8 + 3.0 * rng.uniform() ** 1.7
            off = out + rng.normal(0, 0.32) - 0.45
            top = z > -1.0
            loc = (CENTRE[0] + (r + off) * math.cos(a), CENTRE[1] + (r + off) * math.sin(a),
                   z + rng.normal(0, 0.06 if top else 0.24))
            stone(loc, (w, rng.uniform(1.3, 2.4), tall * rng.uniform(0.8, 1.35)), a + math.pi / 2 + rng.normal(0, 0.16),
                  0.025 if top else 0.10, 0.0 if top else 0.07)
            a += w * rng.uniform(0.60, 0.80) / r
    # buttresses standing the full height of the face, with gullies between, so the courses do not read as masonry
    a = rng.uniform(0, 0.2)
    while a < geo.TAU:
        r = float(outline(a)) + rng.uniform(-0.55, 0.40)
        tall = rng.uniform(3.2, 5.0)
        stone((CENTRE[0] + r * math.cos(a), CENTRE[1] + r * math.sin(a), -0.80 - tall / 2 - rng.uniform(0.0, 0.5)),
              (rng.uniform(1.4, 3.4), rng.uniform(2.2, 3.4), tall), a + math.pi / 2 + rng.normal(0, 0.30), 0.06, 0.05)
        a += rng.uniform(2.6, 6.0) / r
    # talus at the waterline and a few stacks standing off it
    for _ in range(230):
        a = rng.uniform(0, geo.TAU)
        r = float(outline(a)) + abs(rng.normal(0.9, 1.1))
        s = rng.uniform(0.25, 1.1)
        stone((CENTRE[0] + r * math.cos(a), CENTRE[1] + r * math.sin(a), SEA_Z + rng.uniform(-0.2, 0.35) * s),
              (s * rng.uniform(0.8, 1.6), s, s * rng.uniform(0.5, 1.0)), rng.uniform(0, 6.3), 0.4)
    for (x, y, h) in ((-27.0, -9.0, 3.2), (-30.5, -5.5, 1.8), (26.0, -13.0, 2.4), (29.0, -8.0, 1.2),
                      (31.0, 24.0, 5.0), (-29.0, 30.0, 3.5), (13.0, -24.0, 0.9)):
        z = SEA_Z - 0.6
        s = h * 0.9
        while z < SEA_Z + h:
            stone((x + rng.normal(0, 0.3), y + rng.normal(0, 0.3), z), (s, s * rng.uniform(0.7, 1.1), s * 0.62),
                  rng.uniform(0, 6.3), 0.18)
            z += s * 0.40
            s = max(s * rng.uniform(0.70, 0.86), 0.4)             # a floor, or a low stack never reaches its height
    # crags standing above the forecourt at the flanks and behind, so the rock has a skyline
    for (x, y, h) in ((-20.0, -4.5, 2.6), (-21.5, 2.0, 3.6), (-21.0, 13.0, 4.8), (-17.0, 22.5, 6.0), (-10.0, 29.5, 5.2),
                      (0.5, 31.0, 4.2), (9.0, 29.8, 5.0), (16.5, 24.0, 6.4), (19.0, 15.0, 4.6), (19.8, 3.5, 3.4),
                      (18.5, -5.0, 2.0), (-14.6, -9.8, 1.0), (14.8, -9.4, 1.3), (16.6, -2.0, 1.7)):
        z, s = -0.9, 1.5 + h * 0.42
        while z < h:
            for _ in range(2):
                stone((x + rng.normal(0, s * 0.22), y + rng.normal(0, s * 0.22), z + rng.normal(0, 0.12)),
                      (s * rng.uniform(0.7, 1.2), s * rng.uniform(0.6, 1.0), s * rng.uniform(0.42, 0.66)),
                      rng.uniform(0, 6.3), 0.20)
            z += s * 0.30
            s = max(s * rng.uniform(0.76, 0.88), 0.55)
    # loose rock along the cliff head, leaving the middle of the forecourt open
    for _ in range(150):
        a = rng.uniform(math.pi * 1.08, math.pi * 1.92)
        r = float(outline(a)) - rng.uniform(0.35, 1.0)
        x, y = CENTRE[0] + r * math.cos(a), CENTRE[1] + r * math.sin(a)
        if abs(x) < 6.0:
            continue
        s = rng.uniform(0.2, 1.0) ** 1.3
        stone((x, y, -0.18), (s * rng.uniform(0.8, 1.7), s, s * rng.uniform(0.4, 0.9)), rng.uniform(0, 6.3), 0.3)
    # broken ground on top, clear of the forecourt and the building
    placed = 0
    while placed < 300:
        x, y = rng.uniform(-23, 23), rng.uniform(-16, 32)
        if not _inside(x, y, 0.4) or (abs(x) < 13.4 and -15.5 < y < 27.2):
            continue
        s = rng.uniform(0.3, 1.5) ** 1.4
        stone((x, y, -0.28 + rng.uniform(-0.05, 0.12) * s), (s * rng.uniform(0.8, 1.7), s, s * rng.uniform(0.35, 0.75)),
              rng.uniform(0, 6.3), 0.22)
        placed += 1
    # the ledge the lighthouse stands on
    for k in range(26):
        a = geo.TAU * k / 13 + rng.uniform(-0.2, 0.2)
        r = 2.3 + (k // 13) * -0.9
        stone((LIGHTHOUSE[0] + r * math.cos(a), LIGHTHOUSE[1] + r * math.sin(a), -0.35 + (k // 13) * 0.22),
              (rng.uniform(1.4, 2.4), 1.3, rng.uniform(0.6, 0.9)), a + math.pi / 2, 0.12)

    # dead grass in the joints
    G = Builder()
    tufts = 0
    while tufts < (900 if detail == 'full' else 200):
        x, y = rng.uniform(-21, 21), rng.uniform(-15.5, 30)
        if not _inside(x, y, 0.7) or (abs(x) < 12.9 and -15.3 < y < 26.6):
            continue
        tufts += 1
        base = np.array((x, y, -0.22))
        tint = V(0.075, 0.060, 0.028) * rng.uniform(0.5, 1.4)
        for _ in range(16):
            a, lean = rng.uniform(0, geo.TAU), rng.uniform(0.05, 0.26)
            tip = base + (math.cos(a) * lean, math.sin(a) * lean, rng.uniform(0.12, 0.42))
            side = np.array((-math.sin(a), math.cos(a), 0)) * 0.006
            foot = base + (rng.normal(0, 0.07), rng.normal(0, 0.07), 0)
            G.add(np.array([foot - side, foot + side, tip]), tris=[(0, 1, 2)], color=tint)
    G.object('grass', isle_surf('grass', 0.55, 40.0, 0.003), root, smooth=False)


# ===================================================================== sea and spray

class _Sea:
    def __init__(self, root, detail):
        nr, na = (250, 760) if detail == 'full' else (90, 220)
        r = 14.0 * (900.0 / 14.0) ** (np.linspace(0, 1, nr) ** 1.25)
        th = np.linspace(0, geo.TAU, na, endpoint=False)
        rr, tt = np.meshgrid(r, th, indexing='ij')
        self.x = (CENTRE[0] + rr * np.cos(tt)).ravel()
        self.y = (CENTRE[1] + rr * np.sin(tt)).ravel()
        step = np.maximum(np.gradient(r), r * geo.TAU / na)
        self.step = np.repeat(step, na)
        self.shore = (rr - outline(tt)).ravel()
        rng = np.random.default_rng(9)
        self.waves = []
        for i in range(18):
            length = 1.4 * 1.19 ** i * rng.uniform(0.85, 1.15)
            ang = math.radians(250) + rng.normal(0, 0.55)       # the swell runs in toward the gate
            self.waves.append((math.cos(ang), math.sin(ang), length, 0.0125 * length ** 0.92, rng.uniform(0, 6.3)))
        v = np.stack([self.x, self.y, np.full(len(self.x), SEA_Z)], axis=1)
        self.ob = geo.mesh_obj('sea', v, geo.grid_faces(nr, na, wrap_v=True, flip=True), mat=isle_sea_mat(), parent=root,
                               rest=False, attrs={'foam': (np.zeros(len(v)), 'FLOAT')})
        self.foam_noise = geo.fbm(np.stack([self.x, self.y], axis=1), 0.45, 3, 77)

        # spray bursts round the foot of the rock
        count, each = 90, 70 if detail == 'full' else 12
        a = rng.uniform(0, geo.TAU, count)
        rad = outline(a) + rng.uniform(0.3, 1.1, count)
        self.sites = np.stack([CENTRE[0] + rad * np.cos(a), CENTRE[1] + rad * np.sin(a), np.full(count, SEA_Z)], axis=1)
        out = np.stack([np.cos(a), np.sin(a), np.zeros(count)], axis=1)
        self.period = rng.uniform(2.6, 5.5, count)
        self.phase = rng.uniform(0, 1, count) * self.period
        self.v0 = (np.stack([rng.normal(0, 0.75, (count, each)), rng.normal(0, 0.75, (count, each)),
                             rng.gamma(4.0, 0.95, (count, each))], axis=-1) - out[:, None, :] * 0.5)
        self.size = rng.uniform(0.008, 0.032, (count, each))
        self.delay = rng.uniform(0, 0.25, (count, each))
        self.octa = np.array(((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)), float)
        tris = np.array(((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)))
        total = count * each
        all_tris = (tris[None] + np.arange(total)[:, None, None] * 6).reshape(-1, 3)
        self.spray = geo.mesh_obj('spray', np.zeros((total * 6, 3)), f3=all_tris,
                                  color=np.tile((0.55, 0.62, 0.68), (total * 6, 1)),
                                  mat=isle_surf('spray', 0.5, 60.0, 0.001), parent=root, rest=False)
        self.spray.visible_shadow = False

    def update(self, t):
        z = np.zeros_like(self.x)
        dx, dy = np.zeros_like(self.x), np.zeros_like(self.x)
        for cx, cy, length, amp, phase in self.waves:
            k = geo.TAU / length
            keep = geo.smoothstep(2.0, 4.0, length / self.step)      # no aliasing far out
            ph = k * (cx * self.x + cy * self.y) - math.sqrt(9.81 * k) * t + phase
            z += keep * amp * np.cos(ph)
            s = np.sin(ph) * keep * amp * 0.7
            dx -= cx * s
            dy -= cy * s
        surge = 1.0 + 0.5 * np.exp(-np.maximum(self.shore, 0) / 3.0)
        z *= surge
        v = np.stack([self.x + dx, self.y + dy, SEA_Z + z], axis=1)
        geo.set_verts(self.ob, v)
        near = np.exp(-np.maximum(self.shore - 0.6, 0) / (1.1 + 2.4 * self.foam_noise ** 2))
        crest = geo.smoothstep(0.22, 0.52, z) * geo.smoothstep(0.50, 0.66, self.foam_noise)
        foam = np.clip(near * (0.55 + 0.9 * self.foam_noise + z * 0.5) + crest * 0.6, 0, 1)
        self.ob.data.attributes['foam'].data.foreach_set('value', foam.astype(np.float32))
        self.ob.data.update()
        isle_sea_mat().node_tree.nodes['TIME'].outputs[0].default_value = t

        age = np.mod(t + self.phase[:, None], self.period[:, None]) - self.delay
        g = np.array((0.0, 0.0, -9.81))
        p = self.sites[:, None, :] + self.v0 * age[..., None] + 0.5 * g * (age ** 2)[..., None]
        live = (age > 0) & (p[..., 2] > SEA_Z - 0.1)
        size = np.where(live, self.size * (1.0 + age * 0.8), 0.0)
        verts = p[..., None, :] + self.octa * size[..., None, None]
        geo.set_verts(self.spray, verts.reshape(-1, 3))


# ===================================================================== forecourt

def _cobbles(root, detail):
    rng = np.random.default_rng(41)
    m = 5 if detail == 'full' else 3
    g = np.linspace(-1, 1, m)
    u, w = np.meshgrid(g, g, indexing='ij')
    # Broad tread and a narrow broken arris. Keep the existing grid budget.
    edge = np.maximum(np.abs(u), np.abs(w))
    top = np.stack([u * 0.5, w * 0.5, np.zeros_like(u)], axis=-1)
    top = top.reshape(-1, 3)
    ring = ([(i, 0) for i in range(m - 1)] + [(m - 1, j) for j in range(m - 1)]
            + [(i, m - 1) for i in range(m - 1, 0, -1)] + [(0, j) for j in range(m - 1, 0, -1)])
    rim = np.array([i * m + j for i, j in ring])
    tmpl = np.vstack([top, top[rim]])
    quads = [tuple(q) for q in geo.grid_faces(m, m, flip=True)]
    base = m * m
    for k in range(len(rim)):
        j = (k + 1) % len(rim)
        quads.append((rim[k], base + k, base + j, rim[j]))
    quads = np.array(quads)

    pos, size, turn, color = [], [], [], []

    def lay(x, y, sx, sy, tint):
        pos.append((x, y))
        size.append((sx, sy))
        turn.append(rng.normal(0, 0.045))
        color.append(tint)

    def clear(x, y):
        if not _inside(x, y, 0.75):
            return False
        if 1.30 < abs(x) < 2.20 and abs(y - GY) < 0.45:
            return False
        if abs(x) >= 2.1 and abs(y - GY) < 0.22:
            return False
        return True

    FLAGS = GY + 0.30                                     # flagstones start just inside the gate
    y, row = -15.4, 0
    while y < -0.45:
        depth = rng.uniform(0.115, 0.15)
        x = -13.0 + (row % 2) * 0.09 + rng.uniform(0, 0.05)
        while x < 13.0:
            width = rng.uniform(0.13, 0.24)
            cx, cy = x + width / 2, y + depth / 2
            x += width
            if (abs(cx) < 1.22 and cy > FLAGS) or not clear(cx, cy):
                continue
            tint = V(0.052, 0.049, 0.045) * rng.uniform(0.5, 1.5)
            if rng.random() < 0.14:
                tint = V(0.075, 0.045, 0.032) * rng.uniform(0.7, 1.2)
            lay(cx, cy, width - 0.014, depth - 0.014, tint)
        y += depth
        row += 1
    # worn flagstones from the gate to the door; the crash lands on open cobbles outside
    y = FLAGS
    row = 0
    while y < -0.95:
        depth = min(rng.uniform(0.45, 0.75), -0.9 - y)
        x = -1.22
        for width in ((0.78, 0.86, 0.80) if row % 2 else (1.12, 0.58, 0.74)):
            lay(x + width / 2, y + depth / 2, width - 0.016, depth - 0.016, V(0.085, 0.078, 0.066) * rng.uniform(0.7, 1.25))
            x += width
        y += depth
        row += 1

    pos, size = np.array(pos), np.array(size)
    n = len(pos)
    # A degree of rotation that fits a sett can put the corner of a large flag
    # through its neighbour. Keep the path, elevations and footprint of each row.
    turn = np.where(size[:, 0] > 0.4, np.clip(turn, -0.009, 0.009), turn)
    c, s = np.cos(turn), np.sin(turn)
    local = tmpl[None, :, :] * np.concatenate([size, np.ones((n, 1))], axis=1)[:, None, :]
    # Cut back each corner separately in metres so the larger flags don't
    # look like enlarged cobbles. The independent stream leaves all centres,
    # the original dips, the landing and the staged foot heights alone.
    wear = np.random.default_rng(4107)
    flags = size[:, 0:1] > 0.4
    margin = 0.5 * size
    if m == 5:
        for axis, grid in enumerate((u, w)):
            inner = np.flatnonzero(np.abs(grid.ravel()) == 0.5)
            shoulder = wear.uniform(0.72, 0.84, (n, 1))
            shoulder[flags] = 0.935
            local[:, inner, axis] *= 2.0 * shoulder
            margin[:, axis] *= 1.0 - shoulder[:, 0]
    corners = np.flatnonzero((np.abs(u * w) == 1.0).ravel())
    cuts = wear.uniform(0.002, 0.008, (n, 4, 2)) * np.where(flags, 2.4, 1.0)[:, :, None]
    cuts = np.minimum(cuts, 0.32 * margin[:, None, :])
    local[:, corners, :2] -= np.sign(local[:, corners, :2]) * cuts
    jitter = np.minimum(0.0015, 0.08 * margin[:, None, :])
    local[:, rim, :2] += wear.uniform(-1.0, 1.0, (n, len(rim), 2)) * jitter
    local[:, base:, :2] = local[:, rim, :2]
    # High traffic wears the middle flat. Edge loss comes in small patches
    # with occasional deeper spalls. Give adjacent faces different pitches.
    loss = wear.uniform(0.0035, 0.008, (n, 1)) + 0.007 * wear.random((n, len(rim))) ** 5
    local[:, :base, 2] = wear.uniform(-0.0012, 0.0007, (n, base)) * edge.ravel()
    local[:, :base, 2] += wear.uniform(-0.0023, 0.0023, (n, 1)) * w.ravel()
    local[:, rim, 2] -= loss
    local[:, base:, 2] = local[:, rim, 2] - 0.055
    X = local[..., 0] * c[:, None] - local[..., 1] * s[:, None] + pos[:, 0:1]
    Y = local[..., 0] * s[:, None] + local[..., 1] * c[:, None] + pos[:, 1:2]
    dip = -0.019 * geo.smoothstep(0.50, 0.66, geo.fbm(pos, 0.55, 3, 131))     # where the water stands
    wreck = np.hypot(pos[:, 0] - shots.WRECK[0], (pos[:, 1] - shots.WRECK[1]) * 1.4)
    dip = np.minimum(dip, -0.017 * (1 - geo.smoothstep(0.7, 1.5, wreck)))      # it lands in a puddle
    Z = local[..., 2] + (dip + rng.normal(0, 0.0022, n))[:, None] + rng.normal(0, 0.016, (n, 1)) * local[..., 0] \
        + GROUND - 0.001
    v = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    f = (quads[None] + np.arange(n)[:, None, None] * len(tmpl)).reshape(-1, 4)
    col = np.repeat(np.array(color), len(tmpl), axis=0)
    stones = geo.mesh_obj('cobbles', v, f, color=col, mat=isle_masonry('cobble'), parent=root, rest=False)
    # Skirt normals used to roll the whole tread into a shiny dome. Keep the
    # uneven tops smooth but split their normals at the vertical joints.
    sharp = np.tile(np.arange(len(quads)) >= (m - 1) ** 2, n)
    mesh = stones.data
    attr = mesh.attributes.get('sharp_face') or mesh.attributes.new('sharp_face', 'BOOLEAN', 'FACE')
    attr.data.foreach_set('value', sharp)
    mesh.update()

    # the bed under them and the water over it, both cut to the cliff edge
    def sheet(name, z, mat, color=None):
        xs, ys = np.linspace(-13.2, 13.2, 89), np.linspace(-15.6, -0.32, 53)
        gx, gy_ = np.meshgrid(xs, ys, indexing='ij')
        keep = _inside((gx[:-1, :-1] + gx[1:, 1:]) / 2, (gy_[:-1, :-1] + gy_[1:, 1:]) / 2, 0.75)
        height = np.full(gx.shape, z)
        if name == 'puddles':
            radius = np.hypot((gx - GATE_POOL[0]) * POOL_SCALE[0], (gy_ - GATE_POOL[1]) * POOL_SCALE[1])
            height += POOL_RISE * (1 - geo.smoothstep(0.77, 1.69, radius))
        verts = np.stack([gx, gy_, height], axis=-1).reshape(-1, 3)
        faces = geo.grid_faces(len(xs), len(ys), flip=True)[keep.ravel()]
        col = None if color is None else np.tile(color, (len(verts), 1))
        return geo.mesh_obj(name, verts, faces, color=col, mat=mat, parent=root, smooth=name == 'puddles', rest=False)

    sheet('bed', GROUND - 0.050, isle_surf('grit', 0.6, 30.0, 0.012, moss=0.6), (0.020, 0.018, 0.013))
    water = sheet('puddles', WATER, isle_puddle_mat())
    water.visible_shadow = False


class _Splash:
    def __init__(self, root):
        rng = np.random.default_rng(88)
        n = 900
        a = rng.uniform(0, geo.TAU, n)
        out = rng.gamma(2.2, 0.75, n)
        self.v0 = np.stack([np.cos(a) * out, np.sin(a) * out, rng.gamma(2.5, 0.85, n)], axis=1)
        self.start = np.stack([np.cos(a), np.sin(a), np.zeros(n)], axis=1) * rng.uniform(0.05, 0.45, n)[:, None]
        self.size = rng.uniform(0.003, 0.013, n)
        self.octa = np.array(((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)), float)
        tris = np.array(((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)))
        all_tris = (tris[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3)
        self.ob = geo.mesh_obj('splash', np.zeros((n * 6, 3)), f3=all_tris, mat=mats.droplet(), parent=root,
                               rest=False)
        self.ob.visible_shadow = False
        self.ob.hide_render = self.ob.hide_viewport = True

    def update(self, since, pos):
        on = 0.0 <= since < 1.1
        self.ob.hide_render = self.ob.hide_viewport = not on
        if not on:
            return
        g = np.array((0.0, 0.0, -9.81))
        p = np.array(pos, float) + self.start + self.v0 * since + 0.5 * g * since * since
        v = self.v0 + g * since
        live = p[:, 2] > GROUND - 0.02
        size = np.where(live, self.size, 0.0)
        stretch = norm(v)[:, None, :] * (np.linalg.norm(v, axis=1) * 0.006)[:, None, None]
        verts = p[:, None, :] + self.octa[None] * size[:, None, None]
        verts += stretch * (self.octa[None] @ norm(v)[:, :, None]) * (size > 0)[:, None, None]
        geo.set_verts(self.ob, verts.reshape(-1, 3))


# ===================================================================== lamps

def lantern(parts, parent, name, pos, size, power, strength=26.0):
    """A glazed iron lantern with a bulb and its own point light, centred on `pos`."""
    p = np.array(pos, float)
    w, h = size * 0.5, size * 0.72
    I = Builder()
    iron = (0.010, 0.010, 0.011)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rod(I, p + (sx * w, sy * w, -h), p + (sx * w * 1.12, sy * w * 1.12, h), size * 0.035, iron, 6)
    for z, k in ((-h, 1.0), (h, 1.12)):
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            rod(I, p + (a[0] * w * k, a[1] * w * k, z), p + (b[0] * w * k, b[1] * w * k, z), size * 0.045, iron, 6)
    cap = np.array([p + (sx * w * 1.45, sy * w * 1.45, h + 0.012) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                   + [p + (0, 0, h + size * 0.55)])
    I.add(cap, tris=[(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2), (0, 2, 1)], color=iron)
    revolve(I, ((p[2] + h + size * 0.50, size * 0.03), (p[2] + h + size * 0.62, size * 0.10),
                (p[2] + h + size * 0.76, 0.002)), p[:2], iron, 10)
    block(I, p + (0, 0, -h - 0.012), (w * 2.2, w * 2.2, 0.024), iron, c=0.006)
    I.object(name + '_iron', isle_surf('iron', 0.42, 90.0, 0.0015, metal=0.7, mottle=0.5), parent, smooth=False)
    c = [p + (sx * w * k, sy * w * k, z) for z, k in ((-h, 0.96), (h, 1.08))
         for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    geo.mesh_obj(name + '_panes', np.array(c), [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
                 mat=isle_glass_mat(), parent=parent, smooth=False, rest=False)
    v, q = geo.ellipsoid(p, (size * 0.11, size * 0.11, size * 0.17), nu=12, nv=16)
    bulb = geo.mesh_obj(name + '_bulb', v, q, mat=_glow('bulb%d' % int(strength), (1.0, 0.56, 0.20), strength),
                        parent=parent, rest=False)
    # the point light inside does the lighting; the glass bulb is only there to be seen
    bulb.visible_shadow = bulb.visible_diffuse = bulb.visible_volume_scatter = False
    # The damp glass acts as a broader source. Keep inverse-square falloff,
    # cage shadows, the original power and generator dips.
    lamp = light(name + '_light', 'POINT', tuple(p), power, (1.0, 0.565, 0.225), parent, size=size * 0.29)
    parts['lamps'].append((lamp, bulb, power))


# ===================================================================== gate, fence, sign

def _spear(B, x, y, z, color, big=1.0):
    revolve(B, ((z, 0.020 * big), (z + 0.02, 0.026 * big), (z + 0.045, 0.012 * big), (z + 0.09, 0.034 * big),
                (z + 0.20 * big, 0.001)), (x, y), color, 8)


def _scroll(B, cx, cz, y, r, turns, color, flip=1.0, a0=0.0):
    a = np.linspace(0, turns * geo.TAU, 70)
    rad = r * (1.0 - 0.82 * a / a[-1])
    pts = np.stack([cx + flip * rad * np.cos(a + a0), np.full(len(a), y), cz + rad * np.sin(a + a0)], axis=1)
    sweep(B, pts, 0.009, color, 6)


def _gate(root, parts):
    rng = np.random.default_rng(19)
    stone, pointing = Builder(), Builder()
    for sx in (-1, 1):
        cx = sx * 1.75
        # Stop daylight showing through every bed joint. Stay inside both
        # the split courses and the full ones, clear of the gate hardware.
        v, q = geo.box((cx, GY, 1.88), (0.662, 0.656, 3.19))
        pointing.add(v, q, color=(0.078, 0.069, 0.053))
        block(stone, (cx, GY, 0.12), (0.69, 0.82, 0.36), V(0.12, 0.11, 0.09), c=0.016)
        z, course = 0.30, 0
        while z < 3.46:
            tone = V(0.13, 0.118, 0.095) * rng.uniform(0.7, 1.25)
            if course % 2:
                for half in (-1, 1):
                    block(stone, (cx + half * 0.172, GY, z + 0.225), (0.338, 0.68 + rng.uniform(-0.01, 0.01), 0.44),
                          tone * rng.uniform(0.85, 1.15), c=0.009)
            else:
                block(stone, (cx, GY, z + 0.225), (0.70, 0.70, 0.44), tone, c=0.012)
            z += 0.455
            course += 1
        block(stone, (cx, GY, 3.50), (0.84, 0.84, 0.10), V(0.15, 0.14, 0.115), c=0.03)
        block(stone, (cx, GY, 3.61), (0.94, 0.94, 0.13), V(0.14, 0.13, 0.11), c=0.045)
    for sx in (-1, 1):                                                   # the fence's low wall
        x = 2.1
        while x < 13.0:
            w = min(rng.uniform(0.5, 0.9), 13.0 - x)
            block(stone, (sx * (x + w / 2), GY, 0.11), (w - 0.012, 0.30, 0.30), V(0.10, 0.092, 0.076) * rng.uniform(0.7, 1.2), c=0.02)
            block(stone, (sx * (x + w / 2), GY, 0.29), (w - 0.006, 0.36, 0.07), V(0.12, 0.11, 0.09) * rng.uniform(0.8, 1.15), c=0.022)
            x += w
    pointing.object('gate_pointing', isle_masonry('mortar'), root, smooth=False)
    stone.object('gate_stone', isle_masonry('stone'), root, smooth=False)

    iron_mat = isle_surf('wrought', 0.38, 70.0, 0.0022, metal=0.65, streak=0.3, mottle=0.6)
    iron, rusty = (0.012, 0.012, 0.013), (0.055, 0.024, 0.010)
    F = Builder()
    for sx in (-1, 1):
        x, k = 2.22, 0
        while x < 12.95:
            post = k % 12 == 0
            top = 2.08 + (0.14 if post else 0.0) + rng.uniform(-0.012, 0.012)
            lean = rng.normal(0, 0.006)
            rod(F, (sx * x, GY, 0.32), (sx * x + lean, GY, top), 0.030 if post else 0.014,
                rusty if rng.random() < 0.18 else iron, 6)
            _spear(F, sx * x + lean, GY, top, iron, 1.4 if post else 0.85)
            x += 0.17
            k += 1
        for z in (0.55, 1.86):
            block(F, (sx * 7.55, GY, z), (10.9, 0.022, 0.040), iron, c=0.006)
    F.object('fence', iron_mat, root, smooth=False)

    parts['leaves'] = []
    for sx in (-1, 1):
        hinge = geo.empty('gate_hinge%d' % sx, root)
        hinge.location = (sx * 1.37, GY, 0)
        L = Builder()
        for i in range(10):
            x = -sx * (0.04 + i * 0.140)
            top = 2.66 + 0.30 * math.sin(math.pi / 2 * min(1.0, i / 9))
            rod(L, (x, 0, 0.12), (x, 0, top), 0.021 if i in (0, 9) else 0.015,
                rusty if rng.random() < 0.2 else iron)
            _spear(L, x, 0, top, iron, 1.1)
            for z in (1.04, 2.46):
                block(L, (x, 0, z), (0.050, 0.050, 0.050), iron, c=0.012)
        for z in (0.20, 0.74, 1.04, 2.46):
            block(L, (-sx * 0.67, 0, z), (1.30, 0.030, 0.050), iron, c=0.007)
        for i in range(10):                                              # dog bars
            x = -sx * (0.11 + i * 0.140)
            if i < 9:
                rod(L, (x, 0, 0.20), (x, 0, 0.74), 0.010, iron, 6)
        for cx in (0.34, 1.00):
            _scroll(L, -sx * (cx - 0.11), 2.28, 0, 0.125, 1.9, iron, -sx, math.pi / 2)
            _scroll(L, -sx * (cx + 0.11), 2.28, 0, 0.125, 1.9, iron, sx, math.pi / 2)
            _scroll(L, -sx * cx, 0.89, 0, 0.13, 2.0, iron, -sx)
        for z in (0.35, 1.04, 2.46):                                     # hinge knuckles
            revolve(L, ((z - 0.07, 0.027), (z + 0.07, 0.027)), (0.0, 0.0), iron, 12)
        block(L, (-sx * 1.27, 0, 1.30), (0.14, 0.055, 0.22), rusty, c=0.012)
        L.object('gate_leaf%d' % sx, iron_mat, hinge, smooth=False)
        parts['leaves'].append((hinge, sx))

    # the sign: a painted board on two iron standards, with a scrolled crest
    S = Builder()
    for sx in (-1, 1):
        rod(S, (sx * 1.95, GY + 0.07, 3.60), (sx * 1.95, GY + 0.07, 5.02), 0.042, iron)
        _spear(S, sx * 1.95, GY + 0.07, 5.02, iron, 1.6)
        sweep(S, geo.catmull([(sx * 1.95, GY + 0.07, 3.72), (sx * 1.55, GY + 0.07, 3.76), (sx * 1.35, GY + 0.07, 3.83)], 16),
              0.016, iron)
    for z in (3.80, 4.84):
        rod(S, (-2.36, GY - 0.045, z), (2.36, GY - 0.045, z), 0.028, iron)
    for x in (-2.34, 2.34):
        rod(S, (x, GY - 0.045, 3.80), (x, GY - 0.045, 4.84), 0.028, iron)
    for sx in (-1, 1):
        for k, (cx, r) in enumerate(((0.28, 0.16), (0.72, 0.12), (1.10, 0.09), (1.42, 0.065))):
            _scroll(S, sx * cx, 4.87 + r, GY - 0.02, r, 1.8, iron, sx * (1 if k % 2 else -1), -math.pi / 2)
    rod(S, (0, GY - 0.02, 4.86), (0, GY - 0.02, 5.34), 0.018, iron)
    _spear(S, 0, GY - 0.02, 5.34, iron, 1.3)
    for x in (-1.75, -0.6, 0.6, 1.75):                                   # rivets and stays
        for z in (3.80, 4.84):
            v, q = geo.ellipsoid((x, GY - 0.075, z), (0.024, 0.016, 0.024), nu=8, nv=10)
            S.add(v, q, color=rusty)
    S.object('sign_iron', iron_mat, root, smooth=False)
    board = Builder()
    x = -2.30
    while x < 2.299:                                                     # separate boards
        w = min(0.575, 2.30 - x)
        block(board, (x + w / 2, GY, 4.32), (w - 0.004, 0.070, 1.00), V(0.010, 0.024, 0.019) * rng.uniform(0.8, 1.25), c=0.006)
        x += w
    board.object('sign_board', isle_surf('signboard', 0.36, 45.0, 0.0022, streak=0.85, mottle=0.5), root, smooth=False)
    T = Builder()
    cream = (0.62, 0.55, 0.36)
    serif(T, "ST. PELAGIA'S ASYLUM", 0.34, (0, GY - 0.036, 4.31), cream, max_width=4.30)
    serif(T, 'NULL ISLAND   0° N   0° E', 0.19, (0, GY - 0.036, 3.96), cream, max_width=3.9)
    block(T, (0, GY - 0.040, 4.23), (3.5, 0.012, 0.014), cream, c=0.003)
    T.object('sign_letters', isle_surf('gilt', 0.34, 120.0, 0.0008, metal=0.15, streak=0.35, mottle=0.22), root, smooth=False)

    # two hooded gooseneck lamps over the board
    H = Builder()
    for x in (-1.15, 1.15):
        sweep(H, geo.catmull([(x, GY + 0.02, 4.85), (x, GY - 0.06, 5.20), (x, GY - 0.36, 5.28), (x, GY - 0.52, 5.12)], 24),
              0.018, iron)
        shade = np.array((x, GY - 0.52, 5.07))
        revolve(H, ((shade[2] + 0.07, 0.025), (shade[2] + 0.035, 0.075), (shade[2] - 0.04, 0.125)), shade[:2], iron, 20)
        v, q = geo.ellipsoid(shade + (0, 0, -0.012), (0.035, 0.035, 0.03), nu=8, nv=12)
        glow = geo.mesh_obj('sign_bulb', v, q, mat=_glow('signbulb', (1.0, 0.62, 0.28), 14.0), parent=root, rest=False)
        glow.visible_shadow = glow.visible_diffuse = glow.visible_volume_scatter = False
        light('sign_light', 'SPOT', tuple(shade + (0, 0.02, -0.05)), 32.0, (1.0, 0.66, 0.34), root,
              target=(x * 0.72, GY, 4.12), size=0.04, spot=math.radians(125), blend=0.8)
    H.object('sign_lamps', iron_mat, root, smooth=False)

    for sx in (-1, 1):
        B = Builder()
        sweep(B, geo.catmull([(sx * 1.75, GY - 0.35, 2.72), (sx * 1.75, GY - 0.56, 2.70), (sx * 1.75, GY - 0.66, 2.80)], 14),
              0.017, iron)
        _scroll(B, sx * 1.75, 2.70, GY - 0.44, 0.07, 1.6, iron)
        B.object('gate_bracket%d' % sx, iron_mat, root, smooth=False)
        lantern(parts, root, 'gate_lamp%d' % sx, (sx * 1.75, GY - 0.66, 3.02), 0.28, 28.0)


# ===================================================================== the building

class _Face:
    """A wall's outer face. Local (u along it, d inward, v up) -> world; d < 0 stands proud."""

    def __init__(self, origin, u, inward):
        self.o = np.array(origin, float)
        self.R = np.stack([np.array(u, float), np.array(inward, float), np.array((0.0, 0.0, 1.0))], axis=1)

    def p(self, u, d, v):
        u, d, v = np.broadcast_arrays(u, d, v)
        return self.o + np.stack([u, d, v], axis=-1).astype(float) @ self.R.T


def _block(B, face, u, d, v, size, color, c=0.012, roll=0.0):
    rot = face.R @ geo.rot_y(roll) if roll else face.R
    block(B, face.p(u, d, v), size, color, rot=rot, c=c)


def _split(lo, hi, cuts):
    free = [(lo, hi)]
    for a, b in cuts:
        nxt = []
        for x, y in free:
            if b <= x or a >= y:
                nxt.append((x, y))
                continue
            if a > x:
                nxt.append((x, a))
            if b < y:
                nxt.append((b, y))
        free = nxt
    return free


class _Bricks:
    """Real bricks, one chamfered face each, collected and meshed in one go."""

    PALETTE = np.array(((0.095, 0.036, 0.022), (0.072, 0.030, 0.022), (0.046, 0.026, 0.021), (0.030, 0.023, 0.022),
                        (0.105, 0.058, 0.034)))

    def __init__(self, seed=7):
        self.rng = np.random.default_rng(seed)
        self.wear = np.random.default_rng(seed + 1700)
        self.verts, self.cols = [], []

    def wall(self, face, u0, u1, v0, v1, holes=(), span=None, depth=0.0):
        rows = []
        j, z = 0, v0
        while z < v1 - 0.02:
            lo, hi = span(z + 0.032) if span else (u0, u1)
            cuts = [(a, b) for a, b, c, d in holes if c < z + 0.062 and d > z]
            for a, b in _split(lo, hi, cuts) if hi > lo else ():
                x = a - ((j % 2) * 0.1125 + 0.003)
                while x < b - 0.01:
                    s, e = max(x, a), min(x + 0.215, b)
                    if e - s > 0.025:
                        rows.append((s, e, z, min(z + 0.065, v1)))
                    x += 0.225
            z += 0.075
            j += 1
        if not rows:
            return
        r = np.array(rows)
        n = len(r)
        jit = np.clip(self.rng.normal(0, 0.0022, n), -0.005, 0.004) + depth
        loose = self.rng.random(n) < 0.012
        jit = jit - loose * 0.008
        s, e, a, b = r[:, 0], r[:, 1], r[:, 2], r[:, 3]
        # Vary each arris within the 10 mm joint. Keep all three rings registered
        # and the original flat face, topology, bond and openings.
        us = np.stack([s, e, e, s], axis=1)
        vs = np.stack([a, a, b, b], axis=1)
        # Keep cut ends at door and window reveals in place.
        us += self.wear.uniform(-0.0016, 0.0016, (n, 4)) * ((e - s) > 0.2149)[:, None]
        vs += self.wear.uniform(-0.0014, 0.0014, (n, 4))
        bevel = self.wear.uniform(0.0018, 0.0042, (n, 4))
        rings = []
        for inset, d in ((0.0, 0.030), (0.0, jit[:, None] + bevel), (bevel, jit[:, None])):
            rings.append(face.p(us + inset * np.array((1, -1, -1, 1)), d,
                                vs + inset * np.array((1, 1, -1, -1))))
        self.verts.append(np.concatenate(rings, axis=1))
        tone = self.PALETTE[self.rng.choice(len(self.PALETTE), n, p=(0.34, 0.28, 0.20, 0.10, 0.08))]
        tone = tone * self.rng.uniform(0.72, 1.28, n)[:, None]
        tone = 0.72 * tone + 0.28 * np.array((0.076, 0.035, 0.022))
        col = np.repeat(tone[:, None, :], 12, axis=1)
        # Dirty water drains from the ends of the actual sills. Bake the broad
        # stains into the existing colours, then let the shader break them up.
        for left, right, sill, _ in holes:
            if sill <= 0.0 or right - left > 1.0:
                continue
            near = (b <= sill + 0.004) & (a > sill - 0.95) & (s < right + 0.35) & (e > left - 0.35)
            x = us[near]
            dx = np.minimum(np.abs(x - left + 0.035), np.abs(x - right - 0.035))
            stain = (1 - geo.smoothstep(0.0, 0.21, dx)) * (1 - geo.smoothstep(0.02, 0.84, sill - vs[near]))
            col[near] *= np.tile(1.0 - 0.40 * stain, (1, 3))[:, :, None]
        self.cols.append(col)

    def emit(self, parent):
        v = np.concatenate(self.verts)
        c = np.concatenate(self.cols)
        n = len(v)
        one = [(8, 9, 10, 11)]
        for lo in (0, 4):
            one += [(lo + k, lo + (k + 1) % 4, lo + 4 + (k + 1) % 4, lo + 4 + k) for k in range(4)]
        quads = (np.array(one)[None] + np.arange(n)[:, None, None] * 12).reshape(-1, 4)
        geo.mesh_obj('bricks', v.reshape(-1, 3), quads, color=c.reshape(-1, 3),
                     mat=isle_masonry('brick'), parent=parent, smooth=False)


def _slab(B, face, u0, u1, v0, v1, holes, d0, d1, color):
    """The mortar core behind the bricks, cut into boxes round the openings."""
    us = sorted({u0, u1, *(np.clip(h[k], u0, u1) for h in holes for k in (0, 1))})
    for a, b in zip(us, us[1:]):
        if b - a < 1e-4:
            continue
        cuts = [(c, d) for x, y, c, d in holes if x < b - 1e-4 and y > a + 1e-4]
        for c, d in _split(v0, v1, cuts):
            v, q = geo.box((0, 0, 0), (b - a, d1 - d0, d - c))
            v = v + ((a + b) / 2, (d0 + d1) / 2, (c + d) / 2)
            B.add(face.p(v[:, 0], v[:, 1], v[:, 2]), q, color=color)


class _Joinery:
    """Builders shared by all windows, one per material."""

    def __init__(self):
        self.stone, self.wood, self.bars = Builder(), Builder(), Builder()
        self.glass = Builder()


def _window(J, face, parts, root, u, v0, w, h, glow, broken, rng, bars=True):
    stone = V(0.17, 0.155, 0.125)
    wood = (0.060, 0.066, 0.058)
    _block(J.stone, face, u, 0.025, v0 - 0.055, (w + 0.24, 0.23, 0.11), stone * rng.uniform(0.8, 1.15), c=0.02)
    for k in range(7):                                                   # a segmental arch of voussoirs
        t = (k - 3) / 3.0
        step = (w + 0.20) / 7
        _block(J.stone, face, u + (k - 3) * step, 0.045, v0 + h + 0.085 + 0.045 * (1 - t * t),
               (step - 0.008, 0.14 + (0.02 if k == 3 else 0), 0.17 + (0.04 if k == 3 else 0)),
               stone * rng.uniform(0.75, 1.15), c=0.012, roll=t * 0.16)
    for side in (-1, 1):                                                 # brick-sized reveals
        z, j = v0, 0
        while z < v0 + h - 0.02:
            long = 0.11 if j % 2 else 0.20
            _block(J.stone, face, u + side * (w / 2 + 0.014), long / 2 + 0.002, z + 0.034, (0.030, long, 0.066),
                   V(0.075, 0.036, 0.026) * rng.uniform(0.7, 1.3), c=0.005)
            z += 0.075
            j += 1
    for side in (-1, 1):
        _block(J.wood, face, u + side * (w / 2 - 0.028), 0.185, v0 + h / 2, (0.056, 0.060, h), wood, c=0.008)
    _block(J.wood, face, u, 0.185, v0 + 0.035, (w, 0.065, 0.070), wood, c=0.008)
    _block(J.wood, face, u, 0.185, v0 + h - 0.028, (w, 0.060, 0.056), wood, c=0.008)
    _block(J.wood, face, u, 0.190, v0 + h * 0.52, (w, 0.050, 0.055), wood, c=0.008)
    _block(J.wood, face, u, 0.195, v0 + h / 2, (0.032, 0.036, h), wood, c=0.006)
    for f in (0.27, 0.76):
        _block(J.wood, face, u, 0.197, v0 + h * f, (w, 0.030, 0.026), wood, c=0.005)
    if bars:
        for off in (-0.30, -0.10, 0.10, 0.30):
            x = u + off * w / 0.78
            rod(J.bars, face.p(x, 0.050, v0 - 0.01), face.p(x, 0.050, v0 + h + 0.02), 0.0125, (0.014, 0.011, 0.010))
        for z in (v0 + h * 0.22, v0 + h * 0.80):
            _block(J.bars, face, u, 0.052, z, (w + 0.05, 0.020, 0.044), (0.040, 0.018, 0.008), c=0.004)
    us = np.array((-1, 1, 1, -1)) * (w / 2) + u
    vs = np.array((v0, v0, v0 + h, v0 + h))
    pane = face.p(us, 0.205, vs)
    if broken:
        hole = np.array((u + rng.uniform(-0.12, 0.12), v0 + h * rng.uniform(0.55, 0.72)))
        outer = np.stack([us, vs], axis=1)
        ring = []
        for a, b in zip(outer, np.roll(outer, -1, axis=0)):
            ring += [a, (a + b) / 2]
        ring = np.array(ring)
        inner = []
        for k, p in enumerate(ring):
            d = p - hole
            inner.append(hole + norm(d) * rng.uniform(0.07, 0.25) * (1.0 if k % 2 else 0.55))
        pts = np.vstack([ring, inner])
        quads = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)]
        J.glass.add(face.p(pts[:, 0], 0.205, pts[:, 1]), quads=quads)
    else:
        J.glass.add(pane, quads=[(0, 1, 2, 3)])
    inner = face.p(np.array((-1, 1, 1, -1)) * (w / 2 + 0.01) + u, 0.272, vs + (-0.01, -0.01, 0.05, 0.05))
    room = quad('room', inner, isle_room_mat(), root, uv=((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)))
    room.color = (glow, rng.random(), 0.0, 1.0)
    parts['rooms'].append((room, glow))


SLATE_ROUGH = 0.85    # wet slate. At 0.27 a whole roof slope mirrored the back moon into a high lens, like paper
SLATE_TILT = 0.07     # radians a slate sits off its course (standard deviation), so a glint breaks up


def isle_slate_mat():
    # little salt bloom and a weak gloss: pale blotches and a broad sheen on every roof read as settled snow
    return isle_surf('slate', SLATE_ROUGH, 18.0, 0.006, streak=0.15, mottle=0.30, spec=0.16)


def _slates(B, a, b, apex_a, apex_b, rng, lap=0.19):
    """Slate courses over the quadrilateral a, b (eave) to apex_a, apex_b (top)."""
    a, b, apex_a, apex_b = (np.array(p, float) for p in (a, b, apex_a, apex_b))
    # the tilts have their own stream, so everything the shared rng builds afterwards is as it was
    jig = np.random.default_rng(np.round((np.r_[a, apex_a] + 100) * 100).astype(int).tolist())
    slope = np.linalg.norm(apex_a - a)
    rows = max(2, int(slope / lap))
    normal = norm(np.cross(b - a, apex_a - a))
    flip = normal[2] < 0
    if flip:
        normal = -normal
    for i in range(rows):
        f = i / rows
        left, right = a + (apex_a - a) * f, b + (apex_b - b) * f
        width = np.linalg.norm(right - left)
        if width < 0.08:
            continue
        along = (right - left) / width
        up = norm(np.cross(normal, along))
        if up[2] < 0:
            up = -up
        side = np.cross(up, normal)
        R = np.stack([side, up, normal], axis=1)
        x = -(i % 2) * 0.11
        while x < width - 0.02:
            s, e = max(x, 0.0), min(x + 0.22, width)
            x += 0.226
            if e - s < 0.03 or rng.random() < 0.006:
                continue
            lift = rng.uniform(0.012, 0.026) + (0.03 if rng.random() < 0.02 else 0)
            centre = left + along * (s + e) / 2 + up * (0.14 + rng.normal(0, 0.006)) + normal * lift
            tone = V(0.027, 0.031, 0.041) * rng.uniform(0.75, 1.20)
            tilt = geo.rot_x(-0.055 + jig.normal(0.0, SLATE_TILT)) @ geo.rot_y(jig.normal(0.0, SLATE_TILT))
            v, q = geo.box((0, 0, 0), (e - s - 0.006, 0.30, 0.011), tilt)
            B.add(v @ R.T + centre, q if np.linalg.det(R) > 0 else q[:, ::-1], color=tone)
    B.add(np.array([a, b, apex_b, apex_a]) - normal * 0.02, quads=[(0, 1, 2, 3)], color=(0.006, 0.006, 0.008))


def _building(root, parts):
    rng = np.random.default_rng(13)
    bricks = _Bricks()
    mortar = Builder()
    J = _Joinery()
    stone = Builder()
    mortar_c = (0.072, 0.066, 0.056)
    stone_c = V(0.16, 0.145, 0.115)

    def tone(k=0.2):
        return stone_c * rng.uniform(1 - k, 1 + k)

    front = _Face((0, -0.3, 0), (1, 0, 0), (0, 1, 0))
    xs = (-10.4, -8.4, -6.4, -4.6, -2.6, 2.6, 4.6, 6.4, 8.4, 10.4)
    lit = {(-10.4, 0.95): 1.5, (-6.4, 3.75): 2.2, (-4.6, 0.95): 1.1, (-2.6, 3.75): 0.7, (2.6, 0.95): 2.0,
           (4.6, 3.75): 1.6, (8.4, 0.95): 0.9, (10.4, 3.75): 2.1, (-8.4, 3.75): 0.55, (6.4, 0.95): 0.35}
    broken = {(-8.4, 0.95), (8.4, 3.75)}
    holes, cores = [(-1.15, 1.15, -0.1, 3.05)], [(-0.97, 0.97, -0.1, 2.82)]
    for x in xs:
        for v0 in (0.95, 3.75):
            holes.append((x - 0.425, x + 0.425, v0 - 0.11, v0 + 1.5 + 0.20))
            cores.append((x - 0.40, x + 0.40, v0, v0 + 1.55))
    bricks.wall(front, -12.3, 12.3, 0.0, EAVE, holes)
    # A deeply raked bed casts a black stripe across every course in moonlight.
    _slab(mortar, front, -12.3, 12.3, -0.1, EAVE, cores, 0.006, 0.30, mortar_c)
    for x in xs:
        for v0 in (0.95, 3.75):
            _window(J, front, parts, root, x, v0, 0.78, 1.5, lit.get((x, v0), 0.012), (x, v0) in broken, rng)

    # side walls and back
    for face, u0, u1 in ((_Face((12.3, 0, 0), (0, 1, 0), (-1, 0, 0)), -0.28, 26.3),
                         (_Face((-12.3, 0, 0), (0, -1, 0), (1, 0, 0)), -26.3, 0.28)):
        sh, sc = [], []
        wins = [(y, v0) for y in np.arange(2.2, 24.0, 3.1) for v0 in (0.95, 3.75)]
        flip = 1.0 if u0 > -1 else -1.0
        for y, v0 in wins:
            sh.append((flip * y - 0.425, flip * y + 0.425, v0 - 0.11, v0 + 1.7))
            sc.append((flip * y - 0.40, flip * y + 0.40, v0, v0 + 1.55))
        bricks.wall(face, u0, u1, 0.0, EAVE, sh)
        _slab(mortar, face, u0, u1, -0.1, EAVE, sc, 0.006, 0.30, mortar_c)
        for y, v0 in wins:
            _window(J, face, parts, root, flip * y, v0, 0.78, 1.5, 1.2 if rng.random() < 0.14 else 0.012, False, rng)
        for f in (0.35, 3.15, 6.72):
            _block(stone, face, (u0 + u1) / 2, -0.005, f, (u1 - u0, 0.15, 0.13), tone(), c=0.03)
    _slab(mortar, _Face((0, 26.3, 0), (-1, 0, 0), (0, -1, 0)), -12.3, 12.3, -0.1, EAVE, (), 0.0, 0.3, mortar_c)

    # plinth, string course and cornice
    for u0, u1 in ((-12.36, -1.17), (1.17, 12.36)):
        # A recessed bed behind the plinth and door jambs, clear of the swing.
        v, q = geo.box(((u0 + u1) / 2, -0.345, 0.207), (u1 - u0 - 0.042, 0.062, 0.454))
        mortar.add(v, q, color=mortar_c)
        v, q = geo.box((math.copysign(1.047, u0), -0.345, 1.39), (0.25, 0.126, 2.81))
        mortar.add(v, q, color=mortar_c)
        x = u0
        while x < u1 - 0.01:
            w = min(rng.uniform(0.55, 1.05), u1 - x)
            _block(stone, front, x + w / 2, -0.005, 0.20, (w - 0.012, 0.16, 0.48), tone(), c=0.012)
            _block(stone, front, x + w / 2, -0.03, 0.47, (w - 0.006, 0.17, 0.07), tone(), c=0.022)
            x += w
    for v, proud, tall, u0, u1 in ((3.18, 0.09, 0.13, -12.4, -1.25), (3.18, 0.09, 0.13, 1.25, 12.4),
                                   (6.66, 0.10, 0.11, -12.42, 12.42), (6.79, 0.20, 0.13, -12.5, 12.5)):
        x = u0
        while x < u1 - 0.01:
            w = min(rng.uniform(0.7, 1.2), u1 - x)
            _block(stone, front, x + w / 2, 0.06 - proud / 2, v, (w - 0.008, proud + 0.12, tall), tone(0.15), c=0.025)
            x += w
    for x in np.arange(-12.1, 12.2, 0.36):                               # dentils under the cornice
        _block(stone, front, x, -0.045, 6.56, (0.14, 0.12, 0.10), tone(0.15), c=0.012)
    for ux, turn in ((-12.3, 1), (12.3, -1), (-4.05, 0), (4.05, 0)):     # quoins and pilasters
        z, j = 0.52, 0
        while z < 6.45:
            w = 0.52 if j % 2 else 0.34
            if turn:
                _block(stone, front, ux + turn * (w / 2 - 0.04), -0.01, z + 0.15, (w, 0.14, 0.29), tone(), c=0.025)
            else:
                _block(stone, front, ux, -0.025, z + 0.15, (w * 0.8, 0.15, 0.29), tone(), c=0.025)
            z += 0.31
            j += 1

    # centre block, gable and wing gables
    mid = _Face((0, -0.45, 0), (1, 0, 0), (0, 1, 0))
    bricks.wall(mid, -4.0, 4.0, EAVE + 0.06, 8.2)
    _slab(mortar, mid, -4.0, 4.0, EAVE, 8.2, (), 0.012, 0.15, mortar_c)
    bricks.wall(mid, -4.4, 4.4, 8.2, 10.1, [(-1.5, 1.5, 8.0, 10.4)],
                span=lambda v: (-4.4 * (10.2 - v) / 2.0, 4.4 * (10.2 - v) / 2.0))
    for sx in (-1, 1):
        mortar.add(mid.p(np.array((sx * 1.5, sx * 4.4, sx * 1.5)), 0.015, np.array((8.2, 8.2, 9.52))),
                   tris=[(0, 1, 2) if sx > 0 else (0, 2, 1)], color=mortar_c)
        xm = sx * 8.35
        gable = _Face((0, -0.5, 0), (1, 0, 0), (0, 1, 0))
        half = lambda v, xm=xm: (xm - 4.15 * (8.9 - v) / 2.1, xm + 4.15 * (8.9 - v) / 2.1)
        bricks.wall(gable, xm - 4.15, xm + 4.15, EAVE + 0.06, 8.85, [(xm - 0.36, xm + 0.36, 7.22, 7.98)], span=half)
        mortar.add(gable.p(np.array((xm - 4.15, xm + 4.15, xm)), 0.016, np.array((EAVE, EAVE, 8.9))),
                   tris=[(0, 1, 2)], color=mortar_c)
        ring = [(xm + 0.36 * math.cos(a), -0.515, 7.6 + 0.36 * math.sin(a)) for a in np.linspace(0, geo.TAU, 25)]
        sweep(stone, ring, 0.06, tone(), 8)
        disc = [(xm + 0.33 * math.cos(a), -0.495, 7.6 + 0.33 * math.sin(a)) for a in np.linspace(0, geo.TAU, 20, endpoint=False)]
        geo.mesh_obj('oculus', np.array(disc + [(xm, -0.495, 7.6)]), f3=[(i, (i + 1) % 20, 20) for i in range(20)],
                     mat=_glow('oculus', (1.0, 0.45, 0.13), 0.35 if sx > 0 else 0.03), parent=root, rest=False)
        for a in (0.0, math.pi / 2):
            rod(J.bars, (xm - 0.34 * math.cos(a), -0.52, 7.6 - 0.34 * math.sin(a)),
                (xm + 0.34 * math.cos(a), -0.52, 7.6 + 0.34 * math.sin(a)), 0.016, (0.02, 0.016, 0.012))
        for side in (-1, 1):                                             # copings up the gable
            sweep(stone, [(xm + side * 4.3, -0.55, EAVE + 0.02), (xm, -0.55, 8.98)], 0.085, tone(), 8)
        revolve(stone, ((8.9, 0.14), (9.05, 0.07), (9.2, 0.13), (9.34, 0.05), (9.55, 0.002)), (xm, -0.52), tone(), 14)
    for side in (-1, 1):
        sweep(stone, [(side * 4.5, -0.52, 8.2), (0, -0.52, 10.28)], 0.10, tone(), 8)

    # the clock tower
    face_front = _Face((0, -0.55, 0), (1, 0, 0), (0, 1, 0))
    clock_hole = (-0.80, 0.80, 10.72, 12.28)
    slits = [(x - 0.27, x + 0.27, 8.95, 10.05) for x in (-0.7, 0.7)]
    bricks.wall(face_front, -1.5, 1.5, 8.2, 13.1, [clock_hole, *slits])
    _slab(mortar, face_front, -1.5, 1.5, 8.2, 13.1, slits, 0.012, 0.30, mortar_c)
    for face, u0, u1 in ((_Face((1.5, 0, 0), (0, 1, 0), (-1, 0, 0)), -0.55, 2.6),
                         (_Face((-1.5, 0, 0), (0, -1, 0), (1, 0, 0)), -2.6, 0.55)):
        bricks.wall(face, u0, u1, 8.2, 13.1)
        _slab(mortar, face, u0, u1, 8.2, 13.1, (), 0.012, 0.25, mortar_c)
    _slab(mortar, _Face((0, 2.6, 0), (-1, 0, 0), (0, -1, 0)), -1.5, 1.5, 8.2, 13.1, (), 0.0, 0.25, mortar_c)
    for x in (-0.7, 0.7):
        _window(J, face_front, parts, root, x, 9.0, 0.48, 0.9, 0.8 if x > 0 else 0.012, False, rng)
    for v, proud in ((8.28, 0.10), (10.45, 0.09), (13.12, 0.22)):
        _block(stone, face_front, 0, 0.08 - proud / 2, v, (3.0 + proud * 2, proud + 0.16, 0.15), tone(), c=0.035)
    for sx in (-1, 1):
        z, j = 8.4, 0
        while z < 12.9:
            w = 0.42 if j % 2 else 0.28
            _block(stone, face_front, sx * (1.5 - w / 2 + 0.04), -0.012, z + 0.14, (w, 0.14, 0.27), tone(), c=0.022)
            z += 0.29
            j += 1

    # clock, on a dressed stone panel
    n = 64
    cz, cy = 11.5, -0.57
    block(stone, (0, -0.545, cz), (1.64, 0.055, 1.60), tone(0.1), c=0.02)
    disc = [(0.70 * math.cos(a), cy, cz + 0.70 * math.sin(a)) for a in np.linspace(0, geo.TAU, n, endpoint=False)]
    geo.mesh_obj('clockface', np.array(disc + [(0, cy, cz)]), f3=[(i, (i + 1) % n, n) for i in range(n)],
                 mat=_glow('clock', (0.80, 0.64, 0.34), 0.55), parent=root, rest=False)
    for r, thick in ((0.76, 0.075), (0.50, 0.012), (0.67, 0.010)):
        ring = [(r * math.cos(a), cy - 0.02, cz + r * math.sin(a)) for a in np.linspace(0, geo.TAU, 73)]
        sweep(stone if r > 0.7 else J.bars, ring, thick, tone() if r > 0.7 else (0.01, 0.008, 0.006), 8)
    for i, numeral in enumerate(('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        a = geo.TAU * i / 12
        up = (math.sin(a), 0.0, math.cos(a))
        right = (math.cos(a), 0.0, -math.sin(a))
        serif(J.bars, numeral, 0.13, (0.515 * up[0], cy - 0.004, cz + 0.515 * up[2]), (0.006, 0.005, 0.004),
              right=right, up=up, depth=0.008, max_width=0.21)
    for a, length, width in ((2.2, 0.60, 0.020), (0.4, 0.40, 0.028)):
        d = np.array((math.sin(a), 0, math.cos(a)))
        s = np.array((math.cos(a), 0, -math.sin(a)))
        o = np.array((0, cy - 0.035, cz))
        J.bars.add(np.array([o - d * 0.12 - s * width, o - d * 0.12 + s * width, o + d * length, o - d * 0.0 - s * width * 2.2]),
                   tris=[(0, 1, 2), (3, 0, 2)], color=(0.004, 0.004, 0.004))

    # roofs
    slate = Builder()
    for sx in (-1, 1):
        xm = sx * 8.35
        for eave in (xm - 4.28, xm + 4.28):
            _slates(slate, (eave, -0.48, EAVE + 0.02), (eave, 12.0, EAVE + 0.02), (xm, -0.48, 8.98), (xm, 12.0, 8.98), rng)
        for y in np.arange(-0.4, 12.0, 0.42):
            _block(slate, _Face((0, 0, 0), (0, 1, 0), (-1, 0, 0)), y, -xm, 9.01, (0.40, 0.17, 0.11), (0.05, 0.022, 0.016), c=0.045)
    for eave in (-4.55, 4.55):
        _slates(slate, (eave, -0.45, 8.16), (eave, 6.0, 8.16), (0, -0.45, 10.26), (0, 6.0, 10.26), rng)
    v, q = geo.box((0, 12.9, EAVE + 0.04), (24.4, 26.2, 0.10))
    slate.add(v, q, color=(0.012, 0.013, 0.017))
    ex, ey, base_z, apex = 1.78, 1.84, 13.20, (0.0, 1.02, 16.5)
    corners = [(-ex, 1.02 - ey, base_z), (ex, 1.02 - ey, base_z), (ex, 1.02 + ey, base_z), (-ex, 1.02 + ey, base_z)]
    for i in range(4):
        _slates(slate, corners[i], corners[(i + 1) % 4], apex, apex, rng, lap=0.17)
        sweep(slate, [corners[i], apex], 0.055, (0.014, 0.015, 0.020), 6)
    slate.object('slates', isle_slate_mat(), root, smooth=False)
    revolve(J.bars, ((16.42, 0.12), (16.62, 0.05), (16.75, 0.14), (16.88, 0.03), (17.65, 0.012)), (0.0, 1.02), (0.012, 0.012, 0.012), 14)
    rod(J.bars, (-0.45, 1.02, 17.25), (0.45, 1.02, 17.25), 0.014, (0.012, 0.012, 0.012))
    J.bars.add(np.array([(0.45, 1.02, 17.34), (0.68, 1.02, 17.25), (0.45, 1.02, 17.16)]), tris=[(0, 1, 2)], color=(0.012, 0.012, 0.012))

    # chimneys
    for (x, y, base, top) in ((-6.4, 5.0, 7.2, 10.0), (6.4, 5.0, 7.2, 10.0), (-10.6, 8.5, 7.0, 9.8), (10.9, 3.0, 7.0, 9.4),
                              (-3.0, 11.0, 6.8, 9.6), (3.4, 16.0, 6.8, 9.2)):
        bricks.wall(_Face((0, y, 0), (1, 0, 0), (0, 1, 0)), x - 0.5, x + 0.5, base, top)
        bricks.wall(_Face((x + 0.5, 0, 0), (0, 1, 0), (-1, 0, 0)), y, y + 0.55, base, top)
        bricks.wall(_Face((x - 0.5, 0, 0), (0, -1, 0), (1, 0, 0)), -y - 0.55, -y, base, top)
        v, q = geo.box((x, y + 0.285, (base + top) / 2), (0.975, 0.53, top - base))
        mortar.add(v, q, color=mortar_c)
        block(stone, (x, y + 0.275, top + 0.06), (1.16, 0.72, 0.14), tone(), c=0.035)
        for dx in (-0.28, 0.05, 0.34):
            h = rng.uniform(0.3, 0.55)
            revolve(stone, ((top + 0.12, 0.11), (top + 0.12 + h, 0.085), (top + 0.16 + h, 0.11), (top + 0.19 + h, 0.07)),
                    (x + dx, y + 0.27), V(0.13, 0.055, 0.030) * rng.uniform(0.7, 1.2), 14)

    # drainpipes and gutters
    pipe = (0.020, 0.022, 0.022)
    for x in (-12.02, -3.62, 3.62, 12.02):
        rod(J.bars, (x, -0.40, 0.18), (x, -0.40, 6.45), 0.055, pipe, 12)
        sweep(J.bars, [(x, -0.40, 0.20), (x, -0.43, 0.06), (x, -0.52, 0.02)], 0.055, pipe, 12)
        block(J.bars, (x, -0.43, 6.50), (0.28, 0.22, 0.20), pipe, c=0.05)
        for z in np.arange(0.9, 6.3, 1.35):
            block(J.bars, (x, -0.36, z), (0.17, 0.14, 0.05), (0.030, 0.014, 0.008), c=0.008)

    bricks.emit(root)
    mortar.object('mortar', isle_masonry('mortar'), root, smooth=False)
    stone.object('stonework', isle_masonry('stone'), root, smooth=False)
    J.stone.object('window_stone', isle_masonry('stone'), root, smooth=False)
    J.wood.object('window_wood', isle_surf('wood', 0.5, 55.0, 0.003, streak=0.5, mottle=0.5), root, smooth=False)
    J.bars.object('iron_bits', isle_surf('wrought', 0.38, 70.0, 0.0022, metal=0.65, streak=0.3, mottle=0.6), root, smooth=False)
    glass = J.glass.object('glass', isle_glass_mat(), root, smooth=False)
    glass.visible_shadow = False

    # warm light spilling from the brightest ground floor windows
    for x in (-4.6, 2.6, -10.4):
        spill = light('spill', 'AREA', (x, -0.46, 1.65), 7.0, (1.0, 0.55, 0.22), root, target=(x, -3.0, 0.2), size=0.6)
        spill.visible_camera = spill.visible_glossy = False
    # two caged wall lamps so the wings read
    for x in (-7.4, 7.4):
        B = Builder()
        sweep(B, geo.catmull([(x, -0.32, 3.55), (x, -0.55, 3.66), (x, -0.68, 3.52)], 14), 0.018, (0.012, 0.012, 0.012))
        B.object('wall_bracket', isle_surf('iron', 0.42, 90.0, 0.0015, metal=0.7, mottle=0.5), root, smooth=False)
        lantern(parts, root, 'wall_lamp%d' % int(x), (x, -0.68, 3.28), 0.27, 38.0)


def _door_back(hinge, sx, wood_mat, iron_mat):
    """The corridor side of a leaf: ledges and braces, strap hinges, rim lock and drawbolt. Hinge coordinates, +y in."""
    rng = np.random.default_rng(31 + sx)
    wood = lambda: V(0.052, 0.030, 0.016) * rng.uniform(0.7, 1.3)
    black = (0.012, 0.011, 0.010)
    W, I = Builder(), Builder()
    # nothing proud of the planks starts nearer the hinge than 0.10, so the open leaf clears the frame
    for z in (0.30, 1.42, 2.50):
        block(W, (-sx * 0.495, 0.045, z), (0.78, 0.026, 0.17), wood(), c=0.008)
        for s in (0.17, 0.35, 0.53, 0.71, 0.86):
            v, q = geo.ellipsoid((-sx * s, 0.060, z - 0.045), (0.012, 0.008, 0.012), nu=6, nv=10)
            I.add(v, q, color=black)
    for z0, z1 in ((0.39, 1.33), (1.51, 2.41)):                           # braces rise from the hinge side
        a, b = V(-sx * 0.15, 0.044, z0), V(-sx * 0.84, 0.044, z1)
        d = norm(b - a)
        R = np.stack([d, V(0, 1, 0), np.cross(d, V(0, 1, 0))], axis=1)
        block(W, (a + b) / 2, (float(np.linalg.norm(b - a)), 0.022, 0.12), wood(), rot=R, c=0.007)
    for z in (0.30, 2.50):
        block(I, (-sx * 0.36, 0.062, z + 0.02), (0.50, 0.007, 0.055), black, c=0.002)
    block(I, (-sx * 0.805, 0.050, 1.16), (0.17, 0.034, 0.13), black, c=0.006)                   # rim lock
    v, q = geo.ellipsoid((-sx * 0.76, 0.078, 1.16), (0.028, 0.014, 0.028), nu=8, nv=12)
    I.add(v, q, color=(0.08, 0.050, 0.020))
    rod(I, (-sx * 0.68, 0.047, 1.72), (-sx * 0.895, 0.047, 1.72), 0.012, (0.030, 0.018, 0.010))  # drawbolt
    for s in (0.71, 0.85):
        block(I, (-sx * s, 0.046, 1.72), (0.030, 0.030, 0.062), black, c=0.003)
    W.object('door_planks_back%d' % sx, wood_mat, hinge, smooth=False)
    I.object('door_iron_back%d' % sx, iron_mat, hinge, smooth=False)


def _entrance(root, wood_mat):
    """The inside of the front wall at y = 0, which closes the corridor's near end. Same tile and paint as the
    corridor. It has its own backing, so it holds when the rest of the island is hidden."""
    from . import corridor

    rng = np.random.default_rng(47)
    half, high, dado_top = shots.CORRIDOR['half_width'], shots.CORRIDOR['height'], corridor.DADO
    face = 0.012                                    # tile face; the backing sits 0.8 mm proud of the mortar core
    reveal = 1.105                                  # outer edge of the door frame
    back = Builder()
    for sx in (-1, 1):
        block(back, (sx * (1.0 + half + 0.15) / 2, -0.0086, 1.625), (half + 0.15 - 1.0, 0.0188, 3.45),
              (0.075, 0.062, 0.040), c=0.001)
    block(back, (0, -0.0086, 3.09), (2.0, 0.0188, 0.52), (0.075, 0.062, 0.040), c=0.001)
    back.object('entrance_back', mats.vcol('mortar', 0.85, 150.0, 0.003), root, smooth=False)

    # u runs along -x, so that u x v faces into the corridor
    frame = (V(0, face, 0), V(-1, 0, 0), V(0, 0, 1), V(0, 1, 0))
    for i, (a, b) in enumerate(((-half, -reveal), (reveal, half))):
        B = Builder()
        corridor.dado(B, rng, frame, a, b, dado_top)
        B.object('entrance_dado%d' % i, mats.tile_glaze(), root, smooth=False)
        corridor.capping(root, 'entrance_cap%d' % i, (-a, face + 0.004, dado_top + 0.016),
                         (-b, face + 0.004, dado_top + 0.016))
    corridor.peeling(root, rng, 'entrance_upper', V(0, face, dado_top), V(-1, 0, 0), V(0, 0, 1), V(0, 1, 0),
                     (-half, half), high - dado_top, corridor.PAINT, seed=216,
                     hole=lambda U, Vv: (np.abs(U) < reveal - 0.01) & (Vv < 2.90 - dado_top), res=0.0095)

    # the frame the leaves hang in, and the stop they shut against (outside them: they swing inward)
    W = Builder()
    paint = V(0.040, 0.028, 0.018)
    for sx in (-1, 1):
        block(W, (sx * 1.045, 0.023, 1.40), (0.12, 0.044, 2.80), paint * rng.uniform(0.8, 1.2), c=0.012)
        block(W, (sx * 0.990, -0.096, 1.385), (0.14, 0.032, 2.81), paint * rng.uniform(0.8, 1.2), c=0.004)
        block(W, (sx * 1.008, -0.040, 1.40), (0.026, 0.086, 2.84), paint, c=0.002)                # reveal lining
    block(W, (0, 0.024, 2.857), (2.23, 0.046, 0.13), paint * 1.1, c=0.012)
    block(W, (0, -0.097, 2.837), (2.10, 0.032, 0.13), paint, c=0.004)                             # stops: head
    block(W, (0, -0.095, -0.001), (1.86, 0.028, 0.038), paint, c=0.002)                           # and foot
    block(W, (0, -0.040, 2.808), (2.02, 0.086, 0.026), paint, c=0.002)                            # head lining
    block(W, (0, -0.046, -0.030), (1.96, 0.092, 0.052), paint * 1.3, c=0.006)                     # sill
    W.object('entrance_frame', wood_mat, root, smooth=False)


def _front_door(root, parts):
    rng = np.random.default_rng(29)
    front = _Face((0, -0.3, 0), (1, 0, 0), (0, 1, 0))
    stone = Builder()
    tone = lambda: V(0.17, 0.153, 0.122) * rng.uniform(0.8, 1.15)
    for sx in (-1, 1):
        z, j = GROUND - 0.015, 0
        while z < 2.80:
            h = min(0.40, 2.82 - z)
            w = 0.34 if j % 2 else 0.28
            _block(stone, front, sx * (0.905 + w / 2), -0.02, z + h / 2, (w, 0.20, h - 0.012), tone(), c=0.012)
            _block(stone, front, sx * 0.968, 0.165, z + h / 2, (0.09, 0.09, h - 0.012), tone(), c=0.018)
            z += 0.40
            j += 1
        _block(stone, front, sx * 1.19, -0.10, 3.20, (0.16, 0.18, 0.22), tone(), c=0.04)   # hood stops
    for k in range(9):                                                    # flat arch and keystone
        w = 2.40 / 9
        key = k == 4
        _block(stone, front, (k - 4) * w, -0.035 if key else -0.025, 2.97 + (0.03 if key else 0),
               (w - 0.008, 0.23 if key else 0.20, 0.36 if key else 0.30), tone(), c=0.025, roll=(k - 4) * 0.035)
    _block(stone, front, 0, -0.07, 3.20, (2.55, 0.26, 0.10), tone(), c=0.03)
    block(stone, (0, -0.62, GROUND - 0.055), (2.3, 0.66, 0.11), tone(), c=0.02)   # landing, level with the paving
    block(stone, (0, -0.15, -0.058), (1.84, 0.30, 0.11), tone(), c=0.008)          # threshold, up to the floor
    stone.object('door_stone', isle_masonry('stone'), root, smooth=False)

    wood_mat = isle_surf('oak', 0.42, 38.0, 0.0045, streak=0.55, mottle=0.5)
    iron_mat = isle_surf('wrought', 0.38, 70.0, 0.0022, metal=0.65, streak=0.3, mottle=0.6)
    parts['doors'] = []
    for sx in (-1, 1):
        hinge = geo.empty('door_hinge%d' % sx, root)
        hinge.location = (sx * 0.93, -0.04, 0)
        W, I = Builder(), Builder()
        for k in range(5):                                                # planks, hinge to meeting edge
            x = -sx * (0.095 + k * 0.1855)
            block(W, (x, 0, 1.40), (0.182, 0.066, 2.77), V(0.060, 0.033, 0.017) * rng.uniform(0.65, 1.35), c=0.009)
        block(W, (-sx * 0.466, 0, 1.40), (0.924, 0.008, 2.77), (0.012, 0.007, 0.004), c=0.001)   # tongues: no daylight
        if sx > 0:                                                        # the cover strip over the meeting edges
            block(W, (-0.932, -0.0385, 1.3925), (0.034, 0.012, 2.745), (0.045, 0.025, 0.013), c=0.004)
        for z, tall in ((0.13, 0.22), (2.66, 0.18)):
            block(W, (-sx * 0.45, -0.040, z), (0.86, 0.030, tall), (0.045, 0.025, 0.013), c=0.008)
        for z in (0.52, 1.42, 2.32):
            block(I, (-sx * 0.40, -0.046, z), (0.76, 0.016, 0.075), (0.012, 0.011, 0.010), c=0.004)
            _scroll(I, -sx * 0.76, z + 0.055, -0.048, 0.055, 1.5, (0.012, 0.011, 0.010), -sx, -math.pi / 2)
            _scroll(I, -sx * 0.76, z - 0.055, -0.048, 0.055, 1.5, (0.012, 0.011, 0.010), -sx, math.pi / 2)
            for k in range(6):
                v, q = geo.ellipsoid((-sx * (0.07 + k * 0.125), -0.056, z), (0.016, 0.012, 0.016), nu=6, nv=10)
                I.add(v, q, color=(0.035, 0.020, 0.012))
        for z in (0.13, 0.98, 1.96, 2.66):
            for k in range(5):
                v, q = geo.ellipsoid((-sx * (0.095 + k * 0.1855), -0.052, z), (0.019, 0.014, 0.019), nu=6, nv=10)
                I.add(v, q, color=(0.015, 0.012, 0.010))
        ring = [(-sx * 0.80 + 0.075 * math.cos(a), -0.075, 1.18 + 0.075 * math.sin(a)) for a in np.linspace(0, geo.TAU, 30)]
        sweep(I, ring, 0.012, (0.10, 0.065, 0.025), 8)
        v, q = geo.ellipsoid((-sx * 0.80, -0.045, 1.26), (0.040, 0.025, 0.040), nu=8, nv=12)
        I.add(v, q, color=(0.08, 0.050, 0.020))
        block(I, (-sx * 0.45, -0.036, 1.74), (0.30, 0.012, 0.22), (0.003, 0.003, 0.003), c=0.003)
        for dx in (-0.09, -0.03, 0.03, 0.09):
            rod(I, (-sx * 0.45 + dx, -0.052, 1.62), (-sx * 0.45 + dx, -0.052, 1.86), 0.008, (0.02, 0.015, 0.012))
        W.object('door_planks%d' % sx, wood_mat, hinge, smooth=False)
        I.object('door_iron%d' % sx, iron_mat, hinge, smooth=False)
        _door_back(hinge, sx, wood_mat, iron_mat)
        parts['doors'].append((hinge, sx))
    _entrance(root, wood_mat)

    B = Builder()
    sweep(B, geo.catmull([(0, -0.32, 3.70), (0, -0.52, 3.80), (0, -0.66, 3.68)], 14), 0.020, (0.012, 0.012, 0.012))
    _scroll(B, 0.0, 3.66, -0.42, 0.085, 1.6, (0.012, 0.012, 0.012))
    B.object('door_bracket', iron_mat, root, smooth=False)
    lantern(parts, root, 'door_lamp', (0, -0.68, 3.43), 0.28, 40.0)


# ===================================================================== lighthouse

def _lighthouse(root, parts):
    x, y = LIGHTHOUSE
    B, I = Builder(), Builder()
    zs = np.linspace(-0.35, 10.45, 130)
    r = np.interp(zs, (-0.35, 0.2, 0.55, 10.45), (1.85, 1.78, 1.52, 0.98))
    course = np.abs(((zs / 0.42) % 1.0) - 0.5)
    r = r - 0.016 * (course > 0.45)

    def paint(v):
        z = v[..., 2]
        red = ((z > 2.6) & (z < 3.8)) | ((z > 6.2) & (z < 7.4))
        col = np.where(red[..., None], (0.17, 0.027, 0.018), (0.30, 0.285, 0.25))
        peel = geo.smoothstep(0.55, 0.62, geo.fbm(v, 1.6, 5, 83))
        return col * (1 - peel[..., None]) + np.array((0.075, 0.064, 0.050)) * peel[..., None]

    revolve(B, np.stack([zs, r], axis=1), (x, y), paint, 80, 0.014, 5)
    revolve(B, ((10.40, 0.98), (10.45, 1.50), (10.62, 1.52), (10.66, 1.38), (10.68, 0.7)), (x, y), (0.12, 0.11, 0.09), 48)
    for z, a in ((4.9, -0.55), (8.55, -0.75), (1.9, -0.35)):
        rr = float(np.interp(z, zs, r))
        d = np.array((math.cos(a), math.sin(a), 0))
        side = np.array((-math.sin(a), math.cos(a), 0))
        c = np.array((x, y, z)) + d * (rr + 0.01)
        rot = np.stack([side, -d, np.array((0.0, 0.0, 1.0))], axis=1)
        block(B, c + (0, 0, -0.42), (0.55, 0.24, 0.09), (0.15, 0.14, 0.11), rot=rot)
        block(B, c + (0, 0, 0.42), (0.52, 0.22, 0.12), (0.15, 0.14, 0.11), rot=rot)
        geo.mesh_obj('lh_window', np.array([c + side * s * 0.19 + d * 0.035 + (0, 0, h) for s, h in
                                            ((-1, -0.36), (1, -0.36), (1, 0.36), (-1, 0.36))]),
                     [(0, 1, 2, 3)], mat=_glow('lhwin', (1.0, 0.52, 0.18), 1.6 if z > 4 else 0.7), parent=root,
                     smooth=False, rest=False)
        rod(I, c + d * 0.08 + (0, 0, -0.38), c + d * 0.08 + (0, 0, 0.38), 0.016, (0.015, 0.012, 0.010), 6)
        rod(I, c + d * 0.08 - side * 0.2, c + d * 0.08 + side * 0.2, 0.014, (0.015, 0.012, 0.010), 6)
    block(B, (x + 0.55, y - 1.62, 0.75), (0.80, 0.30, 1.70), (0.035, 0.022, 0.014), rot=geo.rot_z(0.33), c=0.05)

    iron = (0.014, 0.014, 0.016)
    for k in range(28):
        a = geo.TAU * k / 28
        p = (x + 1.43 * math.cos(a), y + 1.43 * math.sin(a))
        rod(I, (*p, 10.62), (*p, 11.45), 0.022, iron, 6)
    for z, rr in ((11.45, 1.43), (11.05, 1.43)):
        sweep(I, [(x + rr * math.cos(a), y + rr * math.sin(a), z) for a in np.linspace(0, geo.TAU, 60)], 0.028, iron, 6)
    for k in range(12):
        a = geo.TAU * k / 12
        p = (x + 0.80 * math.cos(a), y + 0.80 * math.sin(a))
        rod(I, (*p, 10.66), (*p, 11.78), 0.030, iron, 6)
    for z in (10.70, 11.76):
        sweep(I, [(x + 0.80 * math.cos(a), y + 0.80 * math.sin(a), z) for a in np.linspace(0, geo.TAU, 48)], 0.045, iron, 8)
    revolve(I, ((11.76, 0.98), (11.86, 0.94), (12.12, 0.72), (12.34, 0.40), (12.45, 0.12), (12.50, 0.10), (12.62, 0.17),
                (12.74, 0.09), (13.15, 0.012)), (x, y), (0.030, 0.034, 0.036), 32)
    B.object('lighthouse', isle_surf('paint', 0.46, 30.0, 0.007, streak=0.9, moss=0.5), root, smooth=False)
    I.object('lighthouse_iron', isle_surf('wrought', 0.38, 70.0, 0.0022, metal=0.65, streak=0.3, mottle=0.6), root, smooth=False)
    glass = []
    th = np.linspace(0, geo.TAU, 12, endpoint=False)
    for z in (10.70, 11.76):
        glass += [(x + 0.79 * math.cos(a), y + 0.79 * math.sin(a), z) for a in th]
    pane = geo.mesh_obj('lantern_glass', np.array(glass), geo.grid_faces(2, 12, wrap_v=True), mat=isle_glass_mat(),
                        parent=root, smooth=False, rest=False)
    pane.visible_shadow = False
    v, q = geo.ellipsoid((x, y, BEAM_Z + 0.08), (0.24, 0.24, 0.36), nu=18, nv=24)
    lens = geo.mesh_obj('lens', v, q, mat=_glow('lens', (1.0, 0.86, 0.55), 55.0), parent=root, rest=False)
    lens.visible_shadow = lens.visible_diffuse = lens.visible_volume_scatter = False
    light('lantern_light', 'POINT', (x, y, BEAM_Z + 0.08), 220.0, (1.0, 0.84, 0.55), root, size=0.25)

    pivot = geo.empty('beams', root)
    pivot.location = (x, y, BEAM_Z)
    parts['beam'] = pivot
    for sign in (1, -1):
        path = np.stack([np.linspace(0.9, 40.0, 24) * sign, np.zeros(24), -np.linspace(0.9, 40.0, 24) * 0.030], axis=1)
        v, q, tri = geo.tube(path, np.linspace(0.37, 2.6, 24), 20)
        cone = geo.mesh_obj('beam%d' % sign, v, q, tri, mat=isle_beam_mat(), parent=pivot, smooth=False, rest=False)
        cone.visible_shadow = cone.visible_diffuse = cone.visible_volume_scatter = False
        parts.setdefault('cones', []).append(cone)
        light('beam_spot%d' % sign, 'SPOT', (sign * 0.9, 0, 0), 5200.0, (0.86, 0.90, 1.0), pivot,
              target=(sign * 40.0, 0, -1.2), size=0.2, spot=math.radians(8.5), blend=0.6)


# ===================================================================== the whole island

def build_island(parent=None, detail='full', haze=True):
    root = geo.empty('island', parent)
    parts = _parts[root.name] = dict(lamps=[], rooms=[])
    _rock(root, detail)
    parts['sea'] = _Sea(root, detail)
    _cobbles(root, detail)
    parts['splash'] = _Splash(root)
    _gate(root, parts)
    _building(root, parts)
    _front_door(root, parts)
    _lighthouse(root, parts)
    if haze:                                                             # lamp halos in the wet air
        v, q = geo.box((0, -8.2, 2.7), (17.0, 15.4, 5.8))
        box = geo.mesh_obj('haze_court', v, q, mat=isle_haze_mat(), parent=root, smooth=False, rest=False)
        box.visible_shadow = False
    set_sea(root, 0.0)
    set_beam(root, 1.0)
    return root


def set_gate(root, u):
    for hinge, sx in _parts[root.name]['leaves']:
        hinge.rotation_euler = (0, 0, -sx * math.radians(87.0) * min(max(u, 0.0), 1.0))


def set_front_door(root, u):
    for hinge, sx in _parts[root.name]['doors']:
        hinge.rotation_euler = (0, 0, -sx * math.radians(91.0) * min(max(u, 0.0), 1.0))


def set_beam(root, angle, volume=True):
    """Aim the lighthouse. volume=False keeps its two spot lights but drops the visible shafts (cheaper)."""
    parts = _parts[root.name]
    parts['beam'].rotation_euler = (0, 0, angle)
    for cone in parts['cones']:
        cone['off'] = not volume
        cone.hide_render = cone.hide_viewport = not volume


def set_haze(root, on):
    """The wet air in the courtyard that makes the lamps halo. The dearest thing in the gate and door shots."""
    for ob in root.children_recursive:
        if ob.name.startswith('haze'):
            ob['off'] = not on
            ob.hide_render = ob.hide_viewport = not on


def set_sea(root, t):
    _parts[root.name]['sea'].update(t)


def set_rainfall(root, t):
    isle_puddle_mat().node_tree.nodes['TIME'].outputs[0].default_value = t


def set_lamps(root, t):
    """Mains from a bad generator: now and then a lamp or a window dips for a couple of frames."""
    def dips(i, odds):
        x = math.sin((int(t * 12) + i * 37) * 91.7) * 4375.85
        return (x - math.floor(x)) < odds

    parts = _parts[root.name]
    for i, (lamp, bulb, power) in enumerate(parts['lamps']):
        k = 0.25 if dips(i, 0.07 if i == 2 else 0.012) else 1.0
        lamp.data.energy = power * k
        bulb.hide_render = bulb.hide_viewport = k < 1.0
    for i, (room, glow) in enumerate(parts['rooms']):
        room.color = (glow * (0.3 if i % 9 == 4 and dips(i + 11, 0.10) else 1.0), room.color[1], 0.0, 1.0)


def set_splash(root, since, pos=(shots.WRECK[0], shots.WRECK[1], GROUND)):
    _parts[root.name]['splash'].update(since, pos)


def set_visible(root, on):
    """Hide or show the island. The front door and the inside of its wall stay, so interior shots remain shut."""
    for ob in [root, *root.children_recursive]:
        if ob.name.startswith(('splash', 'entrance', 'door_planks', 'door_iron')):
            continue
        ob.hide_render = ob.hide_viewport = not on or bool(ob.get('off'))     # keep what set_haze/set_beam dropped
