"""The bicycle off the drawing, made real: svg/final/src/bike.js in metres, aged, wet and bendable.

Bike space: +X forward, +Y left (so the drive side faces -Y), +Z up, tyres on z = 0, origin midway
between the axles. `px(x, y, side)` takes the drawing's own bicycle coordinates.

    root = build_bike()
    set_bike(root, theta=..., roll=..., bend=0..1)   crank angle, extra wheel turn, fall damage
    anchor(root, 'grip_L'|'grip_R'|'saddle')         where a hand holds it, in world space
    rider_pose(theta)                                Pelican pose that sits on it

Every state is computed from the rest shape, so any frame renders alone.
"""
from assets.hide import hide as _hide
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import geo, mats
from .geo import TAU, Builder, V, catmull, norm, smoothstep

R = 0.270                       # wheel radius
S = R / 222.0                   # metres per drawing pixel


def px(x, y, side=0.0):
    return V((x - 974.0) * S, side, (994.0 - y) * S)


REAR, FRONT, BB = px(610, 772), px(1338, 772), px(908, 818)
CRANK = 92 * S
THETA0 = math.radians(35)       # crank angle of the drawing's held frame
GEARING = 3.0
CHAIN_Y = -0.046

TEAL = V(0.0075, 0.092, 0.094)
GOLD = V(0.60, 0.40, 0.13)
BLACK = V(0.010, 0.010, 0.012)
TAN = V(0.235, 0.150, 0.078)
BROWN = V(0.090, 0.030, 0.008)
SADDLE = V(0.088, 0.034, 0.0140)


# ---------------------------------------------------------------- materials
#
# Every painted or plated part carries four fields worked out from where it is on the bicycle (see _fields):
#   joint  near a lug, a brazing or a clip, where water stands and rust starts      wear  where knees, shoes, chain rub
#   bleed  under a joint, where the rust has run                                    mud   what the wheels have thrown up

RUST_DARK, RUST_MID, RUST_NEW = (0.0170, 0.0078, 0.0050), (0.085, 0.031, 0.012), (0.215, 0.080, 0.021)
MUD = (0.050, 0.038, 0.026)


def _rust(t, pos, fresh):
    """Colour of rust: nearly black crust, brown, and orange where it is new."""
    c = t.mix(t.ramp(t.noise(pos, 62.0, 6, 0.70), 0.34, 0.64), RUST_DARK, RUST_MID)
    c = t.mix(t.math('MULTIPLY', fresh, 0.75), c, RUST_NEW)
    return t.vmath('MULTIPLY', c, t.ramp(t.noise(pos, 700.0, 4, 0.7), 0.28, 0.72, 0.48, 1.45))


def _splash(t, pos, mud):
    """Dried and wet mud: a film, thick where it is thick, and flung spots of every size. Returns (amount, height)."""
    film = t.ramp(t.math('ADD', t.noise(pos, 34.0, 7, 0.72), t.math('MULTIPLY', mud, 0.30)), 0.60, 0.74)
    spots = None
    for scale, r in ((95.0, 0.30), (240.0, 0.26)):
        warped = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=scale * 2.0).outputs['Color'], (0.003, 0.003, 0.003)))
        d = t.voronoi(warped, scale)
        size = t.ramp(t.noise(pos, scale * 0.33, 2), 0.40, 0.72, 0.0, r)
        s = t.ramp(t.math('SUBTRACT', size, d), -0.02, 0.05)
        spots = s if spots is None else t.math('MAXIMUM', spots, s)
    k = t.math('MAXIMUM', film, t.math('MULTIPLY', spots, t.ramp(mud, 0.02, 0.22)))
    k = t.math('MULTIPLY', k, t.ramp(mud, 0.0, 0.10))
    return k, t.math('MULTIPLY', k, t.math('ADD', 0.5, t.noise(pos, 160.0, 5, 0.7)))


def _rain(t, pos):
    """Height of the water standing on it: beads of several sizes, and runs."""
    b1 = t.math('MULTIPLY', t.ramp(t.voronoi(pos, 260.0), 0.08, 0.36, 1.0, 0.0), t.ramp(t.noise(pos, 45.0, 3), 0.44, 0.58))
    b2 = t.math('MULTIPLY', t.ramp(t.voronoi(pos, 120.0), 0.06, 0.24, 1.0, 0.0), t.ramp(t.noise(pos, 20.0, 3), 0.50, 0.60))
    runs = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (150.0, 150.0, 9.0)), 1.0, 3, 0.55), 0.60, 0.72)
    return t.math('MAXIMUM', t.math('MAXIMUM', b1, b2), t.math('MULTIPLY', runs, 0.45))


@mats.cached
def bike_paint():
    """Stove enamel of the thirties, ninety winters by the sea: chalked on top, worn through red lead to steel at the rubs, lifted in
    blisters by the rust that blooms from every lug and runs down from it."""
    t = mats.Tree('bike_paint')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    joint, wear = t.attr('joint').outputs['Fac'], t.attr('wear').outputs['Fac']
    bleed, mud = t.attr('bleed').outputs['Fac'], t.attr('mud').outputs['Fac']
    n1, n2, n3 = t.noise(pos, 10.0, 7, 0.70), t.noise(pos, 62.0, 6, 0.68), t.noise(pos, 260.0, 4, 0.70)
    part = lambda n, k: t.math('MULTIPLY', t.math('SUBTRACT', n, 0.5), k)
    m = t.math('ADD', t.math('ADD', part(n1, 0.62), part(n2, 0.55)), t.math('ADD', part(n3, 0.16), -0.178))
    m = t.math('ADD', m, t.math('ADD', t.math('MULTIPLY', joint, 0.155), t.math('MULTIPLY', wear, 0.29)))
    # nicks from stones and gateposts, bright or already brown
    nick = t.math('MULTIPLY', t.ramp(t.noise(pos, 190.0, 3, 0.6), 0.655, 0.672), t.ramp(t.noise(pos, 24.0, 4), 0.46, 0.58))
    scr = None
    for vec, at in (((900.0, 900.0, 26.0), 0.690), ((40.0, 900.0, 900.0), 0.700)):
        q = t.math('MULTIPLY', t.ramp(t.noise(t.vmath('MULTIPLY', pos, vec), 1.0, 2), at, at + 0.02), t.ramp(t.noise(pos, 17.0, 3), 0.50, 0.60))
        scr = q if scr is None else t.math('MAXIMUM', scr, q)
    gone = t.math('MAXIMUM', t.ramp(m, -0.002, 0.004), nick)
    bare = t.math('MAXIMUM', t.ramp(m, 0.020, 0.027), t.math('MULTIPLY', nick, t.ramp(n2, 0.45, 0.55)))
    lead = t.vmath('MULTIPLY', (0.150, 0.046, 0.028), t.ramp(n3, 0.3, 0.7, 0.6, 1.2))
    steel = t.vmath('MULTIPLY', (0.185, 0.178, 0.168), t.ramp(t.noise(pos, 420.0, 3), 0.3, 0.7, 0.7, 1.2))
    shiny = t.math('MULTIPLY', t.ramp(wear, 0.30, 0.62), t.ramp(n2, 0.40, 0.62, 1.0, 0.0))
    rust = _rust(t, pos, t.ramp(m, 0.02, 0.075, 1.0, 0.0))
    under = t.mix(shiny, rust, steel)
    # the paint: chalky where the sky sees it, crazed, bruised, stained by what runs over it
    up = t.ramp(t.n('SeparateXYZ', None, Vector=t.n('NewGeometry').outputs['Normal']).outputs['Z'], 0.0, 0.9)
    tone = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 15.0, 7, 0.68), 0.28, 0.72, 0.50, 1.30))
    chalk = t.math('MULTIPLY', t.ramp(t.noise(pos, 21.0, 7, 0.70), 0.42, 0.66), 0.42)
    tone = t.mix(chalk, tone, (0.066, 0.122, 0.116))
    net = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 90.0, 3), (0.008, 0.008, 0.008))), 190.0, 'DISTANCE_TO_EDGE'), 0.0, 0.045, 1.0, 0.0)
    net = t.math('MULTIPLY', net, t.ramp(t.noise(pos, 13.0, 4), 0.50, 0.62))
    tone = t.mix(t.math('MULTIPLY', net, 0.65), tone, (0.012, 0.014, 0.012))
    down = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (170.0, 170.0, 12.0)), 1.0, 4, 0.62), 0.38, 0.66)
    stain = t.math('MULTIPLY', bleed, t.math('ADD', 0.25, t.math('MULTIPLY', down, 0.75)), True)
    tone = t.mix(t.math('MULTIPLY', stain, 0.80), tone, (0.078, 0.034, 0.014))
    tone = t.mix(t.math('MULTIPLY', t.ramp(joint, 0.30, 0.95), 0.62), tone, (0.012, 0.012, 0.010))
    tone = t.mix(t.math('MULTIPLY', scr, 0.55), tone, (0.16, 0.17, 0.16))
    lip = t.math('MULTIPLY', t.ramp(m, -0.022, -0.002), t.math('SUBTRACT', 1.0, gone))
    tone = t.mix(t.math('MULTIPLY', lip, 0.35), tone, t.vmath('MULTIPLY', col, (2.4, 1.9, 1.8)))
    base = t.mix(gone, tone, t.mix(bare, lead, under))
    dirt, lump = _splash(t, pos, mud)
    base = t.mix(t.math('MULTIPLY', dirt, 0.92), base, t.vmath('MULTIPLY', MUD, t.ramp(t.noise(pos, 120.0, 5, 0.7), 0.3, 0.7, 0.6, 1.3)))
    water = _rain(t, pos)
    rough = t.math('ADD', t.ramp(t.noise(pos, 27.0, 6, 0.68), 0.30, 0.70, 0.20, 0.50), t.math('MULTIPLY', chalk, 0.25))
    rough = t.math('ADD', rough, t.math('MULTIPLY', t.math('MAXIMUM', t.math('MULTIPLY', gone, t.math('SUBTRACT', 1.0, shiny)), dirt), 0.40), True)
    rough = t.math('SUBTRACT', rough, t.math('MULTIPLY', water, 0.30), True)
    blister = t.math('MULTIPLY', t.ramp(m, -0.070, -0.010), t.math('SUBTRACT', 1.0, gone))
    blister = t.math('MULTIPLY', blister, t.ramp(t.voronoi(pos, 300.0), 0.05, 0.42, 1.0, 0.0))
    h = t.math('ADD', t.math('MULTIPLY', gone, t.math('ADD', -1.0, t.math('MULTIPLY', t.math('MULTIPLY', n3, t.math('SUBTRACT', 1.0, shiny)), 1.5))),
               t.math('ADD', t.math('MULTIPLY', blister, 1.3), t.math('SUBTRACT', t.math('MULTIPLY', lip, 0.5), t.math('MULTIPLY', net, 0.5))))
    h = t.math('ADD', h, t.math('MULTIPLY', lump, 2.2))
    normal = t.bump(h, 0.00055, 1.0, t.bump(t.noise(pos, 48.0, 3), 0.0007, 0.35))
    wet = t.bump(water, 0.0011, 0.9, normal)
    p = t.principled(Base_Color=base, Roughness=rough, Metallic=t.math('MULTIPLY', t.math('MULTIPLY', bare, shiny), 0.9),
                     Coat_Weight=t.math('ADD', 0.18, t.math('MULTIPLY', water, 0.75), True), Coat_Roughness=0.05, Coat_Normal=wet,
                     Normal=normal, Specular_IOR_Level=0.45)
    t.surface(p)
    return t.m


@mats.cached
def bike_metal(kind='chrome'):
    """Plating that has gone cloudy and pitted, rust coming through in freckles, blooms and rings round every fitting.
    'chain' is bare steel under black grease and grit."""
    t = mats.Tree('bike_' + kind)
    pos = t.attr('rest').outputs['Vector']
    joint, mud = t.attr('joint').outputs['Fac'], t.attr('mud').outputs['Fac']
    fine, mid, big = t.noise(pos, 520.0, 4, 0.7), t.noise(pos, 88.0, 7, 0.72), t.noise(pos, 19.0, 6, 0.70)
    if kind == 'chain':
        luck = t.n('ObjectInfo').outputs['Random']
        grease = t.ramp(t.math('ADD', mid, t.math('MULTIPLY', t.math('SUBTRACT', luck, 0.5), 0.20)), 0.40, 0.60)
        base = t.mix(t.ramp(t.noise(pos, 210.0, 5, 0.7), 0.38, 0.62), _rust(t, pos, t.ramp(mid, 0.52, 0.66)), (0.135, 0.125, 0.115))
        base = t.mix(t.math('MULTIPLY', grease, 0.93), base, t.mix(t.ramp(fine, 0.52, 0.64), (0.0065, 0.0055, 0.0050), (0.040, 0.031, 0.022)))
        p = t.principled(Base_Color=base, Metallic=t.ramp(grease, 0.0, 1.0, 0.62, 0.0, False),
                         Roughness=t.math('ADD', t.ramp(grease, 0.0, 1.0, 0.50, 0.25, False), t.math('MULTIPLY', t.ramp(fine, 0.45, 0.7), 0.35), True),
                         Normal=t.bump(t.math('ADD', fine, t.math('MULTIPLY', grease, mid)), 0.0007, 0.9), Specular_IOR_Level=0.6)
        t.surface(p)
        return t.m
    m = t.math('ADD', t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', mid, 0.5), 0.75), t.math('MULTIPLY', t.math('SUBTRACT', big, 0.5), 0.60)),
               t.math('ADD', t.math('MULTIPLY', joint, 0.17), -0.118))
    off = t.ramp(m, -0.004, 0.012)
    # freckles: hundreds of pinholes, each with its brown ring
    near = t.ramp(m, -0.150, -0.010)
    d = t.voronoi(pos, 620.0)
    size = t.math('MULTIPLY', near, t.ramp(t.noise(pos, 150.0, 2), 0.35, 0.70, 0.0, 0.42))
    pit = t.ramp(t.math('SUBTRACT', size, d), 0.0, 0.05)
    halo = t.ramp(t.math('SUBTRACT', t.math('MULTIPLY', size, 1.7), d), 0.0, 0.25)
    cloud = t.ramp(t.noise(pos, 31.0, 7, 0.72), 0.36, 0.66)
    plate = t.mix(cloud, (0.60, 0.605, 0.60), (0.37, 0.355, 0.325))
    plate = t.mix(t.math('MULTIPLY', halo, 0.70), plate, (0.150, 0.082, 0.040))
    # near the mud the plate is under a film of dried grey water: no bright flecks between the clods
    grime = t.math('MULTIPLY', t.ramp(mud, 0.015, 0.30), t.ramp(t.noise(pos, 26.0, 4, 0.55), 0.25, 0.60, 0.70, 1.0))
    plate = t.mix(t.math('MULTIPLY', grime, 0.88), plate, (0.105, 0.092, 0.074))
    rust = _rust(t, pos, t.ramp(m, 0.0, 0.060, 1.0, 0.0))
    gone = t.math('MAXIMUM', off, pit)
    base = t.mix(gone, plate, rust)
    dirt, lump = _splash(t, pos, mud)
    base = t.mix(t.ramp(dirt, 0.0, 0.70, 0.0, 0.95), base, t.vmath('MULTIPLY', MUD, t.ramp(t.noise(pos, 140.0, 5, 0.7), 0.3, 0.7, 0.45, 1.25)))
    dull = t.math('MAXIMUM', gone, dirt)
    wipe = t.noise(t.vmath('MULTIPLY', pos, (60.0, 60.0, 420.0)), 1.0, 3, 0.6)
    rough = t.math('ADD', t.ramp(cloud, 0.0, 1.0, 0.09, 0.34, False), t.math('MULTIPLY', t.math('SUBTRACT', wipe, 0.4), 0.18))
    rough = t.math('ADD', rough, t.math('ADD', t.math('MULTIPLY', halo, 0.12), t.math('MAXIMUM', t.math('MULTIPLY', dull, 0.62), t.math('MULTIPLY', grime, 0.34))), True)
    water = _rain(t, pos)
    h = t.math('ADD', t.math('MULTIPLY', off, t.math('SUBTRACT', t.math('MULTIPLY', fine, 1.8), 0.55)), t.math('SUBTRACT', t.math('MULTIPLY', lump, 1.8), t.math('MULTIPLY', pit, 0.7)))
    normal = t.bump(h, 0.00045, 1.0, t.bump(t.noise(pos, 70.0, 3), 0.0004, 0.30))
    p = t.principled(Base_Color=base, Metallic=t.ramp(dull, 0.0, 0.22, 1.0, 0.0), Roughness=rough, Normal=normal,
                     Specular_IOR_Level=0.32, Coat_Weight=t.math('MULTIPLY', water, 0.7), Coat_Roughness=0.04, Coat_Normal=t.bump(water, 0.0009, 0.8, normal))
    t.surface(p)
    return t.m


@mats.cached
def bike_rubber():
    """Pads and cable housings: rubber gone hard, grey and split."""
    t = mats.Tree('bike_rubber')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 80.0, 6, 0.68), 0.3, 0.7, 0.60, 1.5))
    split = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 120.0), (0.006, 0.006, 0.006))), 230.0, 'DISTANCE_TO_EDGE'), 0.0, 0.05, 1.0, 0.0)
    split = t.math('MULTIPLY', split, t.ramp(t.noise(pos, 26.0, 4), 0.44, 0.60))
    base = t.mix(t.math('MULTIPLY', split, 0.8), base, (0.004, 0.004, 0.004))
    grey = t.ramp(t.noise(pos, 33.0, 6, 0.72), 0.48, 0.70)
    base = t.mix(t.math('MULTIPLY', grey, 0.45), base, (0.060, 0.054, 0.046))
    p = t.principled(Base_Color=base, Roughness=t.ramp(grey, 0.0, 1.0, 0.42, 0.78, False), Specular_IOR_Level=0.42,
                     Normal=t.bump(t.math('SUBTRACT', t.noise(pos, 650.0, 3), split), 0.0005, 0.9))
    t.surface(p)
    return t.m


@mats.cached
def bike_tyre():
    """'tyr': metres round the tread, metres across it from the crown, and which tyre. Black tread, once-tan walls;
    the wall has perished: it is crazed all round and its canvas shows; mud packed in the tread."""
    t = mats.Tree('bike_tyre')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    tyr = t.attr('tyr').outputs['Vector']
    deep = t.attr('deep').outputs['Fac']                                   # 0 on a block .. 1 in a groove
    across = t.math('ABSOLUTE', t.n('SeparateXYZ', None, Vector=tyr).outputs['Y'])
    wall = t.ramp(across, 0.0150, 0.0172)
    bend = t.vmath('ADD', tyr, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=tyr, Scale=160.0).outputs['Color'], (0.006, 0.003, 0.0)))
    crack = t.ramp(t.voronoi(t.vmath('MULTIPLY', bend, (1.0, 0.42, 1.0)), 260.0, 'DISTANCE_TO_EDGE'), 0.0, 0.060, 1.0, 0.0)
    crack = t.math('MULTIPLY', crack, t.ramp(t.noise(tyr, 22.0, 5, 0.65), 0.36, 0.56))
    deepc = t.ramp(t.voronoi(t.vmath('MULTIPLY', bend, (1.0, 0.25, 1.0)), 70.0, 'DISTANCE_TO_EDGE'), 0.0, 0.028, 1.0, 0.0)
    deepc = t.math('MULTIPLY', deepc, t.ramp(t.noise(tyr, 9.0, 4, 0.6), 0.44, 0.60))
    crack = t.math('MAXIMUM', crack, deepc)
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 42.0, 7, 0.70), 0.28, 0.72, 0.55, 1.35))
    sep = t.n('SeparateXYZ', None, Vector=tyr)
    weave = t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', t.math('ADD', sep.outputs['X'], sep.outputs['Y']), 5200.0)),
                   t.math('SINE', t.math('MULTIPLY', t.math('SUBTRACT', sep.outputs['X'], sep.outputs['Y']), 5200.0)))
    worn = t.math('MULTIPLY', t.ramp(t.noise(tyr, 36.0, 6, 0.70), 0.60, 0.64), wall)
    base = t.mix(worn, base, t.mix(t.ramp(weave, -0.3, 0.5), (0.050, 0.038, 0.025), (0.185, 0.150, 0.098)))
    black = t.math('MULTIPLY', t.ramp(t.noise(pos, 13.0, 7, 0.72), 0.44, 0.66), 0.72)
    base = t.mix(black, base, (0.024, 0.020, 0.016))
    base = t.mix(t.math('MULTIPLY', crack, 0.85), base, (0.007, 0.006, 0.005))
    grey = t.math('MULTIPLY', t.ramp(t.noise(pos, 24.0, 6, 0.70), 0.44, 0.68), t.math('SUBTRACT', 1.0, wall))
    base = t.mix(t.math('MULTIPLY', grey, 0.42), base, (0.070, 0.064, 0.056))
    pack = t.math('MULTIPLY', deep, t.ramp(t.noise(pos, 18.0, 5, 0.65), 0.36, 0.52))
    dirt, lump = _splash(t, pos, t.attr('mud').outputs['Fac'])
    mud = t.math('MAXIMUM', t.math('MULTIPLY', pack, 0.9), dirt)
    base = t.mix(mud, base, t.vmath('MULTIPLY', MUD, t.ramp(t.noise(pos, 150.0, 5, 0.7), 0.3, 0.7, 0.55, 1.35)))
    water = t.math('MULTIPLY', _rain(t, pos), 0.7)
    rough = t.math('ADD', t.ramp(t.noise(pos, 50.0, 5), 0.3, 0.7, 0.46, 0.74), t.math('MULTIPLY', mud, 0.12))
    rough = t.math('SUBTRACT', rough, t.math('MULTIPLY', t.ramp(t.noise(pos, 8.0, 4), 0.46, 0.60), 0.24), True)
    h = t.math('ADD', t.math('SUBTRACT', t.math('MULTIPLY', t.noise(pos, 480.0, 5, 0.7), 0.5), t.math('MULTIPLY', crack, 1.0)),
               t.math('ADD', t.math('MULTIPLY', t.math('MULTIPLY', weave, worn), 0.25), t.math('MULTIPLY', lump, 2.0)))
    normal = t.bump(h, 0.0007, 1.0)
    p = t.principled(Base_Color=base, Roughness=rough, Normal=normal, Specular_IOR_Level=0.40, Coat_Weight=t.math('MULTIPLY', water, 0.8),
                     Coat_Roughness=0.05, Coat_Normal=t.bump(water, 0.0010, 0.8, normal))
    t.surface(p)
    return t.m


@mats.cached
def bike_leather():
    """The saddle and the grips: hide that has been soaked and dried for years. Polished black where it was sat on, split
    along its creases to the pale raw leather, curling and mouldy at the hem ('hem' 1 at the edge)."""
    t = mats.Tree('bike_leather')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    hem = t.attr('hem').outputs['Fac']
    warp = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=55.0).outputs['Color'], (0.016, 0.016, 0.016)))
    along = t.vmath('MULTIPLY', warp, (0.55, 1.25, 1.0))
    net = t.voronoi(along, 62.0, 'DISTANCE_TO_EDGE')
    here = t.ramp(t.math('ADD', t.noise(pos, 17.0, 5, 0.65), t.math('MULTIPLY', hem, 0.14)), 0.42, 0.62)
    split = t.math('MULTIPLY', t.ramp(net, 0.0, 0.060, 1.0, 0.0), here)
    open_ = t.math('MULTIPLY', t.ramp(net, 0.0, 0.022, 1.0, 0.0), t.ramp(here, 0.35, 0.8))
    craze = t.math('MULTIPLY', t.ramp(t.voronoi(warp, 290.0, 'DISTANCE_TO_EDGE'), 0.0, 0.10, 1.0, 0.0), t.ramp(t.noise(pos, 30.0, 4), 0.34, 0.60))
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 42.0, 7, 0.70), 0.28, 0.72, 0.45, 1.45))
    base = t.mix(t.math('MULTIPLY', t.ramp(t.noise(pos, 9.0, 5, 0.6), 0.42, 0.62), 0.70), base, (0.016, 0.0095, 0.0065))
    scuff = t.math('MULTIPLY', t.ramp(t.noise(pos, 130.0, 6, 0.72), 0.52, 0.66), t.ramp(t.math('ADD', t.noise(pos, 21.0, 4), t.math('MULTIPLY', hem, 0.20)), 0.50, 0.66))
    base = t.mix(t.math('MULTIPLY', scuff, 0.75), base, (0.165, 0.098, 0.052))
    base = t.mix(t.math('MULTIPLY', craze, 0.55), base, (0.010, 0.007, 0.005))
    base = t.mix(t.math('MULTIPLY', split, 0.80), base, (0.135, 0.082, 0.045))
    base = t.mix(open_, base, (0.006, 0.004, 0.003))
    mould = t.math('MULTIPLY', t.ramp(t.noise(pos, 75.0, 6, 0.72), 0.56, 0.68), t.ramp(t.noise(pos, 11.0, 3), 0.50, 0.62))
    base = t.mix(t.math('MULTIPLY', mould, 0.50), base, (0.105, 0.112, 0.090))
    water = _rain(t, pos)
    rough = t.math('ADD', t.ramp(t.noise(pos, 19.0, 5), 0.34, 0.66, 0.25, 0.52), t.math('MULTIPLY', t.math('MAXIMUM', scuff, split), 0.30), True)
    h = t.math('SUBTRACT', t.math('ADD', t.math('MULTIPLY', t.noise(pos, 520.0, 3), 0.18), t.math('MULTIPLY', t.ramp(net, 0.02, 0.20), t.math('MULTIPLY', here, 0.9))),
               t.math('ADD', t.math('MULTIPLY', craze, 0.30), t.math('MULTIPLY', open_, 0.8)))
    normal = t.bump(h, 0.0019, 1.0)
    p = t.principled(Base_Color=base, Roughness=rough, Normal=normal, Specular_IOR_Level=0.45,
                     Coat_Weight=t.math('ADD', 0.10, t.math('MULTIPLY', water, 0.8)), Coat_Roughness=0.06, Coat_Normal=t.bump(water, 0.0012, 0.8, normal))
    t.surface(p)
    return t.m


@mats.cached
def bike_brass():
    """Bell, badge, nipples and rivets: brass gone brown and black, green in the corners, yellow only where a thumb goes."""
    t = mats.Tree('bike_brass')
    pos = t.attr('rest').outputs['Vector']
    joint = t.attr('joint').outputs['Fac']
    tarn = t.ramp(t.math('ADD', t.noise(pos, 80.0, 7, 0.72), t.math('MULTIPLY', joint, 0.08)), 0.34, 0.62)
    base = t.mix(tarn, (0.43, 0.285, 0.105), (0.060, 0.040, 0.021))
    green = t.math('MULTIPLY', t.ramp(t.noise(pos, 170.0, 5, 0.68), 0.53, 0.64), t.ramp(t.noise(pos, 38.0, 4), 0.42, 0.58))
    base = t.mix(t.math('MULTIPLY', green, 0.85), base, (0.060, 0.135, 0.100))
    water = _rain(t, pos)
    normal = t.bump(t.math('ADD', t.noise(pos, 420.0, 4, 0.7), green), 0.0004, 0.8)
    p = t.principled(Base_Color=base, Metallic=t.ramp(green, 0.0, 0.4, 1.0, 0.1), Roughness=t.math('ADD', t.ramp(tarn, 0.0, 1.0, 0.24, 0.52, False), t.math('MULTIPLY', green, 0.3), True),
                     Normal=normal, Coat_Weight=t.math('MULTIPLY', water, 0.7), Coat_Roughness=0.05, Coat_Normal=t.bump(water, 0.0009, 0.8, normal))
    t.surface(p)
    return t.m


@mats.cached
def bike_gilt():
    """Gold size: most of the line has worn off the high side of the tube."""
    t = mats.Tree('bike_gilt')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    lost = t.ramp(t.math('ADD', t.noise(pos, 95.0, 6, 0.72), t.math('MULTIPLY', t.attr('joint').outputs['Fac'], 0.06)), 0.50, 0.55)
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 40.0, 5), 0.3, 0.7, 0.30, 0.72))
    p = t.principled(Base_Color=base, Metallic=0.35, Roughness=0.42, Specular_IOR_Level=0.4)
    m = t.n('MixShader')
    t.set(m, '0', lost)
    t.set(m, '1', p)
    t.set(m, '2', t.n('BsdfTransparent').outputs[0])
    t.surface(m)
    return t.m


# ---------------------------------------------------------------- shapes

def revolve(profile, n=64):
    """Surface of revolution about +Y from (radius, y) pairs. Angle 0 is up, positive toward +X."""
    pr = np.asarray(profile, float)
    th = np.linspace(0, TAU, n, endpoint=False)
    r, y = pr[:, :1], pr[:, 1:]
    v = np.stack([r * np.sin(th), np.repeat(y, n, 1), r * np.cos(th)], axis=-1)
    return v.reshape(-1, 3), geo.grid_faces(len(pr), n, True)


def rod(B, a, b, r0, r1=None, sides=20, color=(0.5, 0.5, 0.5), steps=8):
    path = a + (b - a) * np.linspace(0, 1, steps)[:, None]
    v, q, t = geo.tube(path, np.linspace(r0, r0 if r1 is None else r1, steps), sides)
    B.add(v, q, t, color=color)


def wire(B, pts, radius, n=40, sides=10, color=(0.5, 0.5, 0.5)):
    v, q, t = geo.tube(catmull(pts, n), radius, sides)
    B.add(v, q, t, color=color)


def blob(B, centre, radii, color=(0.5, 0.5, 0.5), rot=None, nu=12, nv=16):
    v, q = geo.ellipsoid(centre, radii, rot=rot, nu=nu, nv=nv)
    B.add(v, q, color=color)


def ring_plate(B, outer, inner, y, half, color):
    """A flat ring in the XZ plane between two loops of equal length."""
    n = len(outer)
    rows = [(outer, -half), (inner, -half), (inner, half), (outer, half), (outer, -half)]
    v = np.concatenate([np.stack([xz[:, 0], np.full(n, y + d), xz[:, 1]], axis=1) for xz, d in rows])
    B.add(v, geo.grid_faces(len(rows), n, True), color=color)


def flat_plate(B, loop, y, half, color):
    """A solid plate in the XZ plane from an outline that is visible from its centre."""
    n = len(loop)
    c = loop.mean(0)
    pts = np.vstack([loop, c])
    v = np.concatenate([np.stack([pts[:, 0], np.full(n + 1, y + d), pts[:, 1]], axis=1) for d in (-half, half)])
    quads = [(k, (k + 1) % n, (k + 1) % n + n + 1, k + n + 1) for k in range(n)]
    tris = [(n, (k + 1) % n, k) for k in range(n)] + [(2 * n + 1, n + 1 + k, n + 1 + (k + 1) % n) for k in range(n)]
    B.add(v, quads, tris, color=color)


def toothed(radius, teeth, phase):
    """Sprocket outline in the XZ plane; angles run as in the drawing (clockwise seen from the drive side)."""
    step = TAU / teeth
    a = phase + np.arange(teeth)[:, None] * step + np.array((-0.17, 0.17, 0.37, 0.63)) * step
    r = radius + np.array((-3.4, -3.4, 4.4, 4.4)) * S
    return np.stack([r * np.cos(a), -r * np.sin(a)], axis=-1).reshape(-1, 2)


def around(radius, angles):
    return np.stack([radius * np.cos(angles), -radius * np.sin(angles)], axis=1)


# ---------------------------------------------------------------- chain (same closed loop as the drawing)

def _chain():
    rear, bb = np.array((610.0, 772.0)), np.array((908.0, 818.0))

    def polar(c, r, a):
        return c + r * np.array((math.cos(a), math.sin(a)))

    def solve(p):
        r1, r2 = 48 * p / TAU, 16 * p / TAU
        v = bb - rear
        d, phi = float(np.linalg.norm(v)), math.atan2(v[1], v[0])
        beta = math.acos((r2 - r1) / d)
        nt, nb = phi + beta, phi - beta
        if math.sin(nt) > math.sin(nb):
            nt, nb = nb, nt
        t1, t2, b1, b2 = polar(rear, r2, nt), polar(bb, r1, nt), polar(bb, r1, nb), polar(rear, r2, nb)
        sw1, sw2 = (nb - nt) % TAU, (nt - nb) % TAU
        c = dict(p=p, r1=r1, r2=r2, nt=nt, nb=nb, t1=t1, t2=t2, b1=b1, b2=b2,
                 L1=float(np.linalg.norm(t2 - t1)), A1=r1 * sw1, L2=float(np.linalg.norm(b2 - b1)), A2=r2 * sw2)
        c['L'] = c['L1'] + c['A1'] + c['L2'] + c['A2']
        return c

    p, c = 10.8, solve(10.8)
    for _ in range(30):
        p = c['L'] / 88
        c = solve(p)

    def at(s):
        s %= c['L']
        if s < c['L1']:
            return c['t1'] + (c['t2'] - c['t1']) * (s / c['L1']), 0.0
        s -= c['L1']
        if s < c['A1']:
            return polar(bb, c['r1'], c['nt'] + s / c['r1']), 0.0
        s -= c['A1']
        if s < c['L2']:
            return c['b1'] + (c['b2'] - c['b1']) * (s / c['L2']), math.sin(math.pi * s / c['L2'])
        s -= c['L2']
        return polar(rear, c['r2'], c['nb'] + s / c['r2']), 0.0

    return c, at


CHAIN, chain_at = _chain()


# ---------------------------------------------------------------- damage

FLAT, FLAT_AT, FLAT_WIDE = 0.135, 2.35, 0.36       # the flat spot: how deep (of the radius), where, how wide
BACK = 0.055                                        # how far the fork folds back at the axle
KINK = px(1150, 459)                                # the frame folds here, just behind the head


def _wheel_bend(v, bend):
    """Potato-chip buckle and a flat spot with a sharp kink in it, in wheel space (axle at the origin)."""
    rho = np.hypot(v[:, 0], v[:, 2])
    th = np.arctan2(v[:, 0], v[:, 2])
    w = smoothstep(0.03, 0.22, rho)
    out = v.copy()
    d = np.angle(np.exp(1j * (th - FLAT_AT)))
    out[:, 1] += bend * w * (0.038 * np.sin(2 * th + 0.7) + 0.009 * np.sin(3 * th) + 0.020 * np.exp(-np.abs(d) / 0.16))
    k = 1 - bend * w * FLAT * np.exp(-(d / FLAT_WIDE) ** 2)
    out[:, 0] *= k
    out[:, 2] *= k
    return out


def _tyre_bend(v, bend):
    """The tyre goes with the rim but has come off its bead beside the flat, and hangs in a loop."""
    out = _wheel_bend(v, bend)
    th = np.arctan2(v[:, 0], v[:, 2])
    off = np.exp(-(np.angle(np.exp(1j * (th - FLAT_AT + 0.62))) / 0.34) ** 2)
    out[:, 1] -= bend * off * 0.026
    k = 1 + bend * off * 0.055
    out[:, 0] *= k
    out[:, 2] *= k
    return out


def _fork_bend(v, bend):
    top, bottom = px(1255, 550)[2], FRONT[2]
    t = np.clip((top - v[:, 2]) / (top - bottom), 0, 1.15)
    out = v.copy()
    out[:, 0] -= BACK * bend * t ** 2
    out[:, 1] += 0.012 * bend * np.sin(t * 2.6) * np.sign(v[:, 1] + 1e-9)
    return out


def _fold(bend):
    """The head and all it carries, tipped back by the blow."""
    return _about(KINK, (0, 1, 0), 0.125 * bend)


def _frame_bend(v, bend):
    """Top and down tubes buckled behind the head lugs; the rest of the frame stays true."""
    if not bend:
        return v
    m = np.array(_fold(bend))
    w = smoothstep(px(1090, 0)[0], px(1205, 0)[0], v[:, 0])[:, None]
    out = v + (v @ m[:3, :3].T + m[:3, 3] - v) * w
    crease = 4 * w[:, 0] * (1 - w[:, 0])
    out[:, 2] -= bend * 0.013 * crease ** 3
    out[:, 1] += bend * 0.006 * crease ** 2
    return out


def _about(pivot, axis, angle):
    p = Vector(tuple(pivot))
    return Matrix.Translation(p) @ Matrix.Rotation(angle, 4, Vector(tuple(axis)).normalized()) @ Matrix.Translation(-p)


JOINTS = [(px(1222, 438), 0.020), (px(1252, 540), 0.024), (px(1228, 453), 0.022), (px(808, 484), 0.022), (px(806, 474), 0.018),
          (px(1245, 524), 0.026), (BB, 0.036), (REAR + V(0, 0.06, 0), 0.022), (REAR - V(0, 0.06, 0), 0.022), (px(746, 577), 0.016),
          (px(1255, 550), 0.024), (px(1282, 632, 0.050), 0.008), (px(1308, 710, 0.053), 0.012), (px(1308, 710, -0.053), 0.012),
          (FRONT + V(0, 0.056, 0), 0.018), (FRONT - V(0, 0.056, 0), 0.018), (px(900, 477), 0.011), (px(1060, 465), 0.011),
          (px(1170, 457), 0.011), (px(1250, 404), 0.018), (px(1212, 400), 0.016), (px(1194, 399, 0.19), 0.014),
          (px(1194, 399, -0.19), 0.014), (px(797, 443), 0.014), (px(1130, 414, 0.208), 0.012), (px(1130, 414, -0.208), 0.012)]
RUBS = [(px(960, 473), px(1110, 462), 0.012, 0.52), (px(840, 803, -0.026), px(690, 783, -0.048), 0.014, 0.85),
        (px(1236, 480, -0.018), px(1248, 512, -0.018), 0.011, 0.95), (px(890, 752, -0.014), px(870, 690, -0.014), 0.020, 0.62),
        (px(1286, 640, -0.052), px(1300, 690, -0.055), 0.014, 0.62), (px(1120, 640, -0.016), px(1060, 690, -0.016), 0.015, 0.72),
        (px(790, 530, -0.024), px(770, 580, -0.028), 0.012, 0.60), (px(925, 800, -0.014), px(960, 770, -0.014), 0.014, 0.55),
        (px(1250, 470, 0.0), px(1256, 520, 0.0), 0.010, 0.45)]


def _fields(p, nor, group, tag):
    """joint, wear, bleed, mud for points p (bike space; for wheels, about their own axle)."""
    n = len(p)
    joint, wear, bleed = np.zeros(n), np.zeros(n), np.zeros(n)
    if group in ('rear', 'front'):
        rho, th = np.hypot(p[:, 0], p[:, 2]), np.arctan2(p[:, 0], p[:, 2])
        gap = np.abs((th / TAU * 36 + 0.5) % 1 - 0.5) / 36 * TAU * rho                      # to the nearest nipple
        joint = np.where(rho > 0.21, np.exp(-(gap / 0.0055) ** 2) * smoothstep(0.236, 0.228, rho), 0.9 * np.exp(-rho / 0.03))
        base = {'tyre': 0.62, 'rim': 0.36, 'hub': 0.55, 'spokes': 0.10}.get(tag, 0.12)
        mud = base * (0.35 + 1.3 * geo.noise(np.stack([np.sin(th), np.cos(th), 0 * th], 1), 1.9, 31 + (group == 'front')))
        return joint, wear, bleed, mud
    if group in ('crank', 'cog') or group.startswith('pedal'):
        rho = np.hypot(p[:, 0], p[:, 2])
        return 0.8 * np.exp(-rho / 0.02), wear, bleed, np.full(n, 0.42) + 0.25 * (geo.noise(p, 20.0, 33) - 0.5)
    for c, r in JOINTS:
        d = p - c
        joint = np.maximum(joint, np.exp(-(np.linalg.norm(d, axis=1) / (r * 1.25)) ** 2))
        bleed = np.maximum(bleed, np.exp(-(np.hypot(d[:, 0], d[:, 1] * 0.5) / 0.030) ** 2) * smoothstep(0.012, -0.004, d[:, 2])
                           * np.exp(np.minimum(d[:, 2], 0) / 0.060))
    for a, b, r, k in RUBS:
        ab = b - a
        u = np.clip((p - a) @ ab / (ab @ ab), 0, 1)[:, None]
        wear = np.maximum(wear, k * np.exp(-(np.linalg.norm(p - a - ab * u, axis=1) / (r * 1.3)) ** 2))
    mud = 0.42 * smoothstep(0.46, 0.06, p[:, 2])
    for axle in (REAR, FRONT):                              # thrown off the tyre, so on whatever faces it
        d = p - (axle * V(1, 0, 1))
        far = np.linalg.norm(d, axis=1)
        facing = np.clip(-np.sum(nor * d, axis=1) / np.maximum(far, 1e-6), 0, 1)
        mud = np.maximum(mud, 0.95 * facing * smoothstep(0.44, 0.27, far) * (np.abs(p[:, 1]) < 0.05))
    return joint, wear, bleed, mud


def dent(v, centre, push, wide):
    """Knock v in at `centre` by the vector `push`."""
    k = np.exp(-(np.linalg.norm(v - centre, axis=1) / wide) ** 2)
    return v + np.asarray(push)[None] * k[:, None]


class Bike:
    HEAD_TOP, HEAD_BOT = px(1222, 438), px(1252, 540)

    def __init__(self, name='bike', parent=None, seed=4):
        self.name = name
        self.rng = np.random.default_rng(seed)
        self.root = geo.empty(name, parent)
        self.g = {}
        for key, up in (('lurch', None), ('frame', 'lurch'), ('steer', 'lurch'), ('fork', 'steer'), ('bars', 'steer'),
                        ('front', 'steer'), ('saddle', 'lurch'), ('rear', 'lurch'), ('crank', 'lurch'),
                        ('cog', 'lurch'), ('pedal_l', 'lurch'), ('pedal_r', 'lurch'), ('chain', 'lurch')):
            self.g[key] = geo.empty('%s_%s' % (name, key), self.g[up] if up else self.root)
        self.g['rear'].location = tuple(REAR)
        self.g['front'].location = tuple(FRONT)
        self.g['cog'].location = tuple(REAR)
        self.g['crank'].location = tuple(BB)
        self.bent = self.cable_bend = None
        self.bendable = []          # (object, rest vertices, function)
        self.tubes = []             # (a, b, radius) of painted tubes, for rain beads
        self._frame()
        self._fork()
        self._saddle()
        self._cockpit()
        self._brakes()
        for key in ('rear', 'front'):
            self._wheel(key)
        self._drive()
        self._cables()
        self._beads()
        self.set()

    # ------------------------------------------------------------ helpers

    def emit(self, B, group, mat, tag, smooth=True):
        if not B.n:
            return None
        ob = B.object('%s_%s_%s' % (self.name, group, tag), mat, self.g[group], smooth=smooth)
        if mat.name.startswith('bike_'):
            nor = np.empty(B.n * 3, np.float32)
            ob.data.vertex_normals.foreach_get('vector', nor)
            for key, data in zip(('joint', 'wear', 'bleed', 'mud'), _fields(B.arrays()[0], nor.reshape(-1, 3).astype(float), group, tag)):
                geo.set_attr(ob.data, key, data, 'FLOAT')
        if group == 'frame' and tag[:5] != 'cable':
            self.bendable.append((ob, B.arrays()[0], _frame_bend))
        return ob

    # ------------------------------------------------------------ frame

    def _lug(self, B, G, joint, toward, radius, length):
        t = norm(toward - joint)
        up = norm(np.cross(t, V(0, 1, 0)))
        if up[2] < 0 or (abs(up[2]) < 1e-3 and up[0] < 0):
            up = -up
        side = np.cross(t, up)
        psi = np.linspace(0, TAU, 49)[:-1]
        reach = length * (0.46 + 0.54 * np.abs(np.cos(psi)) ** 7)
        r = radius + 0.0017
        ring = up[None, :] * np.cos(psi)[:, None] + side[None, :] * np.sin(psi)[:, None]
        u = np.linspace(0, 1, 7)[:, None]
        v = joint[None, None, :] + t[None, None, :] * (-0.004 + u * (reach[None, :] + 0.004))[..., None] \
            + ring[None, :, :] * r
        B.add(v.reshape(-1, 3), geo.grid_faces(7, len(psi), True), color=TEAL * 0.62)
        edge = joint + t * reach[:, None] + ring * (r + 0.0002)
        v, q, tr = geo.tube(np.vstack([edge, edge[:2]]), 0.00085, 6, caps=False)
        G.add(v, q, tr, color=GOLD)

    def _frame(self):
        B, G, C = Builder(), Builder(), Builder()
        bb, st = BB, px(806, 474)
        ht, hb = self.HEAD_TOP, self.HEAD_BOT
        head = norm(hb - ht)
        tubes = [(ht - head * 4 * S, hb + head * 4 * S, 0.0188), (px(808, 484), px(1228, 453), 0.0122),
                 (px(1245, 524), bb, 0.0155), (bb, st, 0.0143)]
        for a, b, r in tubes:
            T = Builder()
            rod(T, a, b, r, color=TEAL, sides=30, steps=max(12, int(np.linalg.norm(b - a) / 0.0055)))
            v, _, f4, f3 = T.arrays()
            for c, push, wide in ((px(1040, 467, -0.006), (0.0, 0.0016, -0.0030), 0.016), (px(1096, 660, -0.014), (0.0016, 0.0030, 0.0016), 0.020),
                                  (px(872, 700, -0.012), (0.0, 0.0022, 0.0), 0.013)):
                v = dent(v, c, push, wide)
            B.add(v, f4, f3, color=TEAL)
            self.tubes.append((a, b, r))
        for s in (1, -1):
            rod(B, bb + V(0, 0.028 * s, 0), REAR + V(0, 0.060 * s, 0), 0.0088, 0.0060, color=TEAL, steps=50)
            rod(B, px(809, 486, 0.015 * s), REAR + V(0, 0.060 * s, 0), 0.0068, 0.0055, color=TEAL, steps=60)
            blob(B, REAR + V(0.008, 0.061 * s, 0), (0.019, 0.003, 0.012), TEAL * 0.6)
            self.tubes.append((bb + V(0, 0.028 * s, 0), REAR + V(0, 0.060 * s, 0), 0.0075))
        rod(B, px(746, 577, -0.036), px(746, 577, 0.036), 0.005, color=TEAL)        # brake bridge
        v, q = revolve([(0.001, -0.037), (0.027, -0.036), (0.025, -0.031), (0.025, 0.031), (0.027, 0.036),
                        (0.001, 0.037)], 36)
        B.add(v + bb, q, color=TEAL)
        top_a, top_b = px(808, 484), px(1228, 453)
        for joint, toward, r, ln in ((ht, hb, 0.0188, 0.030), (hb, ht, 0.0188, 0.030), (top_b, top_a, 0.0122, 0.044),
                                     (top_a, top_b, 0.0122, 0.042), (st, bb, 0.0143, 0.038),
                                     (px(1244, 525), bb, 0.0155, 0.049), (bb, px(1245, 524), 0.0160, 0.052),
                                     (bb, st, 0.0148, 0.048)):
            self._lug(B, G, joint, toward, r, ln)
        for a, b in ((px(880, 482.6), px(1170, 461.2)),):                           # pinstripe, both sides
            for s in (1, -1):
                rod(G, a + V(0, 0.0123 * s, 0), b + V(0, 0.0123 * s, 0), 0.0006, color=GOLD, sides=5)
        # bands and the maker's name on the down tube
        dv = px(1245, 524) - bb
        along = norm(dv)
        for k, half in ((0.27, 0.0014), (0.31, 0.0036), (0.79, 0.0036), (0.83, 0.0014)):
            c = bb + dv * k
            rod(G, c - along * half, c + along * half, 0.0160, color=GOLD if half < 0.002 else V(0.72, 0.64, 0.42),
                sides=32, steps=2)
        up = norm(np.cross(along, V(0, 1, 0)))
        up = up if up[2] > 0 else -up
        v, tri = geo.text_mesh('PELAGIA', 0.0235, max_edge=0.003)
        for s in (-1, 1):                                                           # -1: drive side
            reading = along if s < 0 else -along
            psi = v[:, 1] / 0.0158
            pts = (bb + dv * 0.55 + reading * v[:, 0:1] + 0.01575 * (np.cos(psi)[:, None] * V(0, s, 0)
                                                                   + np.sin(psi)[:, None] * up))
            G.add(pts, tris=tri, color=V(0.90, 0.66, 0.22))
        # head badge, drive side
        bc = ht + (hb - ht) * 0.5
        face = norm(V(0.45, -1.0, 0.0) - head * np.dot(V(0.45, -1.0, 0.0), head))
        side = norm(np.cross(head, face))
        outline = np.array([(0, -21), (7, -16), (10, -6), (10, 2), (7, 12), (0, 22), (-7, 12), (-10, 2), (-10, -6),
                            (-7, -16)], float) * S * 0.9
        badge = Builder()
        n = len(outline)
        pts = np.vstack([outline, (0, 0)])
        rad = 0.0206 - (pts[:, 0] ** 2) / (2 * 0.0206)
        w = bc + head * pts[:, 1:2] + side * pts[:, 0:1] + face * rad[:, None]
        badge.add(w, tris=[(n, k, (k + 1) % n) for k in range(n)])
        wire(badge, np.vstack([w[:n], w[:2]]), 0.0011, 60, 8)
        wire(badge, [w[n] + head * 0.009 + face * 0.001, w[n] - side * 0.003 + face * 0.0015,
                     w[n] + side * 0.003 - head * 0.004 + face * 0.0015, w[n] - head * 0.011 + face * 0.001], 0.0016, 24)
        self.emit(badge, 'frame', bike_brass(), 'badge')
        # seat post and cable clips
        rod(C, px(805, 472), px(788, 414), 0.0098, color=V(0.5, 0.5, 0.5))
        rod(C, px(806.5, 477), px(803, 466), 0.0158, color=V(0.5, 0.5, 0.5))
        for x in (900, 1060, 1170):
            y = 484 - (x - 808) * 0.074
            rod(C, px(x - 3, y, -0.002), px(x + 3, y - 0.45, -0.002), 0.0135, color=V(0.5, 0.5, 0.5), steps=2)
        self.emit(B, 'frame', bike_paint(), 'tubes')
        self.wet_frame = B
        self.emit(G, 'frame', bike_gilt(), 'gilt')
        self.emit(C, 'frame', bike_metal('chrome'), 'post')

    def _fork(self):
        B, C, G = Builder(), Builder(), Builder()
        for s in (1, -1):
            pts = [px(x, y, d * s) for x, y, d in ((1255, 550, 0.043), (1282, 632, 0.050), (1308, 710, 0.053),
                                                   (1324, 749, 0.055), (1340, 773, 0.056))]
            path = catmull(pts, 48)
            rad = np.linspace(0.0118, 0.0066, 48)
            v, q, t = geo.tube(path, rad, 20)
            B.add(v, q, t, color=TEAL)
            v, q, t = geo.tube(path[29:], rad[29:] + 0.0007, 20)
            C.add(v, q, t)
            rod(G, path[28], path[29], rad[28] + 0.0013, color=GOLD, steps=2)
            blob(C, FRONT + V(0, 0.057 * s, 0), (0.010, 0.004, 0.010))
        blob(C, px(1252.5, 548), (0.022, 0.054, 0.012), rot=geo.rot_y(0.28), nv=24)
        rod(C, self.HEAD_BOT, px(1257, 560), 0.017)
        up = norm(self.HEAD_TOP - self.HEAD_BOT)
        for k in (0.006, 0.014):                                                    # headset races
            rod(C, self.HEAD_BOT - up * (k - 0.004), self.HEAD_BOT - up * k, 0.0212, steps=2, sides=32)
            rod(C, self.HEAD_TOP + up * (k - 0.004), self.HEAD_TOP + up * k, 0.0206, steps=2, sides=32)
        for B_, mat, tag in ((B, bike_paint(), 'blades'), (C, bike_metal('chrome'), 'socks'),
                             (G, bike_gilt(), 'band')):
            ob = self.emit(B_, 'fork', mat, tag)
            self.bendable.append((ob, B_.arrays()[0], _fork_bend))

    # ------------------------------------------------------------ saddle

    def _saddle(self):
        table = np.array([(710, 405, 419, 0.022), (716, 398, 427, 0.050), (734, 395, 429, 0.064),
                          (768, 398, 421, 0.050), (800, 402, 420, 0.028), (830, 401, 417, 0.019),
                          (860, 399, 413, 0.016), (878, 402, 412, 0.012), (887, 406, 409, 0.004)], float)
        xs = np.linspace(710, 887, 64)
        top, bot, half = geo.profile(table, xs)
        cen = np.stack([px(x, (a + b) / 2) for x, a, b in zip(xs, top, bot)])
        n = len(xs)
        h = (bot - top) / 2 * S
        v, q, t, si, th = geo.loft(cen, np.tile(V(0, 0, 1), (n, 1)), np.tile(V(0, 1, 0), (n, 1)), half, h, h * 0.8,
                                   72, power=0.8)
        si, th = np.r_[si, 0, n - 1], np.r_[th, math.pi / 2, math.pi / 2]
        u = si / (n - 1.0)
        over = np.clip(np.sin(th), 0, 1)
        # sat hollow, ridged along the middle, puckered at the hem, and one skirt torn and curling away
        v[:, 2] -= 0.0085 * over * np.exp(-((u - 0.34) / 0.22) ** 2) * np.exp(-(v[:, 1] / 0.055) ** 2)
        v[:, 2] += 0.0030 * over * np.exp(-(np.abs(v[:, 1]) - 0.030) ** 2 / 0.00012) * np.exp(-((u - 0.30) / 0.2) ** 2)
        hem = np.exp(-((np.sin(th) + 0.25) / 0.42) ** 2)
        wave = geo.noise(v, 75.0, 61) - 0.5
        v[:, 1] += np.sign(v[:, 1]) * hem * wave * 0.0065
        v[:, 2] += hem * (geo.noise(v, 48.0, 62) - 0.5) * 0.0090 + (geo.noise(v, 130.0, 63) - 0.5) * 0.0011
        torn = hem * np.exp(-((u - 0.40) / 0.045) ** 2) * (v[:, 1] < 0)
        v[:, 1] -= 0.011 * torn
        v[:, 2] += 0.010 * torn
        L = Builder().add(v, q, t, color=SADDLE)
        leather_ob = self.emit(L, 'saddle', bike_leather(), 'leather')
        geo.set_attr(leather_ob.data, 'hem', np.clip(hem + 0.8 * torn, 0, 1.5), 'FLOAT')
        self.wet_on = [('saddle', L)]
        B = Builder()
        for x, y, side in ((716, 410, 0.047), (727, 418, 0.056), (740, 420, 0.058), (868, 407, 0.0145)):
            for s in (1, -1):
                blob(B, px(x, y, side * s), (0.0042, 0.0026, 0.0042), nu=8, nv=12)
        self.emit(B, 'saddle', bike_brass(), 'rivets')
        C = Builder()
        for s in (1, -1):
            wire(C, [px(866, 410, 0.008 * s), px(836, 428, 0.022 * s), px(790, 434, 0.026 * s),
                     px(752, 432, 0.032 * s), px(730, 446, 0.036 * s)], 0.0030)
            wire(C, [px(752, 432, 0.032 * s), px(726, 422, 0.034 * s)], 0.0028, 8)
            a = np.linspace(0, 5 * TAU, 160)
            u = a / (5 * TAU)
            coil = px(733, 420, 0.034 * s) + np.stack([np.cos(a) * 15 * S, np.sin(a) * 15 * S, -u * 36 * S], axis=1)
            v, q, t = geo.tube(coil, 0.0024, 8)
            C.add(v, q, t)
        rod(C, px(785, 430, -0.03), px(785, 430, 0.03), 0.006)
        self.emit(C, 'saddle', bike_metal('chrome'), 'rails')

    # ------------------------------------------------------------ stem, bars, levers, bell

    def _cockpit(self):
        C, L = Builder(), Builder()
        rod(C, px(1224, 442), px(1212, 400), 0.0102)
        wire(C, [px(1212, 408), px(1214, 402), px(1228, 404), px(1250, 404)], 0.0108)
        rod(C, px(1250, 404, -0.024), px(1250, 404, 0.024), 0.0132)
        rod(C, px(1212, 398), px(1211, 392), 0.0060)
        self.emit(C, 'steer', bike_metal('chrome'), 'stem')
        C = Builder()
        for s in (1, -1):
            pts = [px(x, y, d * s) for x, y, d in ((1250, 404, 0.0), (1261, 389, 0.055), (1264, 379, 0.115),
                                                   (1242, 381, 0.172), (1205, 391, 0.200), (1172, 402, 0.207),
                                                   (1124, 415, 0.208))]
            wire(C, pts, 0.0090, 60, 16)
            # leather grip, wound
            path = catmull([px(1183, 399.5, 0.2062 * s), px(1154, 406, 0.2078 * s), px(1124, 415, 0.208 * s)], 60)
            rad = 0.0128 * (1 + 0.07 * np.abs(np.sin(np.arange(60) * 0.9)))
            v, q, t = geo.tube(path, rad, 20)
            L.add(v, q, t, color=SADDLE * 0.8)
            blob(C, px(1122, 416, 0.208 * s), (0.008, 0.014, 0.014))
            # brake lever
            lv = [px(x, y, d * s) for x, y, d in ((1190, 399, 0.188), (1205, 406, 0.184), (1205, 424, 0.184),
                                                  (1190, 437, 0.186), (1164, 441, 0.188), (1147, 436, 0.19))]
            wire(C, lv, 0.0048, 40, 10)
            blob(C, px(1194, 399, 0.19 * s), (0.016, 0.011, 0.012))
        self.emit(C, 'bars', bike_metal('chrome'), 'bar')
        grips = self.emit(L, 'bars', bike_leather(), 'grips')
        geo.set_attr(grips.data, 'hem', np.full(L.n, 0.45), 'FLOAT')
        self.wet_on += [('bars', L), ('bars', C)]
        # bell, drive side
        base = px(1252, 378, -0.062)
        B = Builder()
        prof = geo.catmull([(0.024, 0.0), (0.0235, 0.006), (0.021, 0.0125), (0.016, 0.018), (0.009, 0.0215), (0.0015, 0.023)], 22)
        a = np.linspace(0, TAU, 49)[:-1]
        v = np.stack([np.stack([r * np.cos(a), r * np.sin(a), np.full(48, z)], axis=1) for r, z in prof])
        v = dent(v.reshape(-1, 3), V(0.006, -0.020, 0.012), (-0.0010, 0.0085, -0.0040), 0.0085)
        v = dent(v, V(-0.013, 0.004, 0.019), (0.0014, 0.0, -0.0040), 0.0060)
        B.add(v + base, geo.grid_faces(len(prof), 48, True))
        wire(B, np.stack([base + V(0.0242 * math.cos(k), 0.0242 * math.sin(k), 0.0008)
                          for k in np.linspace(0, TAU * 1.05, 30)]), 0.0017, 60, 8)
        blob(B, base + V(0, 0, 0.0255), (0.0042, 0.0042, 0.0035))
        rod(B, base + V(0, 0, -0.012), base + V(0, 0, 0.002), 0.008)
        wire(B, [base + V(-0.004, 0, -0.004), base + V(-0.030, -0.004, -0.002), base + V(-0.034, -0.008, 0.006)],
             0.0026, 16)
        self.emit(B, 'bars', bike_brass(), 'bell')

    # ------------------------------------------------------------ brakes

    def _brakes(self):
        for group, pivot, axle in (('steer', px(1257, 556), FRONT), ('frame', px(746, 577), REAR)):
            C, P = Builder(), Builder()
            to = norm(pivot - axle)
            tang = V(-to[2], 0, to[0])
            pad = axle + to * 0.2345
            fore = V(0.017, 0, 0) if group == 'steer' else V(-0.012, 0, 0.004)
            for s in (1, -1):
                wire(C, [pivot + fore + V(0, 0.004 * s, 0) + to * 0.012, pivot + fore + V(0, 0.027 * s, 0),
                         (pivot + pad) / 2 + V(0, 0.034 * s, 0) + fore * 0.6, pad + to * 0.006 + V(0, 0.024 * s, 0)],
                     np.linspace(0.0062, 0.0042, 24), 24, 10)
                rot = np.stack([tang, V(0, 1, 0), to], axis=1)
                v, q = geo.box(pad + V(0, 0.0135 * s, 0), (0.030, 0.007, 0.010), rot)
                P.add(v, q, color=V(0.030, 0.018, 0.014))
                rod(C, pad + V(0, 0.016 * s, 0), pad + V(0, 0.027 * s, 0), 0.0036, steps=2)
            rod(C, pivot, pivot + fore * 1.35, 0.0062)
            blob(C, pivot + fore * 1.4, (0.007, 0.007, 0.007))
            arms = self.emit(C, group, bike_metal('chrome'), 'caliper')
            pads = self.emit(P, group, bike_rubber(), 'pads', smooth=False)
            if group == 'steer':                    # the arms follow the rim when the fork folds back
                for ob, B_ in ((arms, C), (pads, P)):
                    def follow(v, bend, hi=pivot[2], lo=pad[2]):
                        out = v.copy()
                        out[:, 0] -= (BACK - 0.002) * bend * np.clip((hi - v[:, 2]) / (hi - lo), 0, 1)
                        return out
                    self.bendable.append((ob, B_.arrays()[0], follow))

    # ------------------------------------------------------------ wheels

    def _wheel(self, key):
        Rm, a, b = R - 0.0136, 0.0136, 0.0128
        nth, nph = 1296, 46
        th = np.linspace(0, TAU, nth, endpoint=False)
        ph = np.linspace(-math.pi, math.pi, nph, endpoint=False)
        ph = ph - 0.30 * np.sin(ph)                                         # finer where the tread is
        T, F = np.meshgrid(th, ph, indexing='ij')
        u, run = F * a, T * Rm                                              # metres across the crown, and round it
        au = np.abs(u)
        # tread: a zigzag rib, two rows of staggered blocks, worn away along the crown in places
        step = TAU * Rm / 144
        saw = np.abs(((run / step) % 1) * 2 - 1)
        rib = au < 0.0021 + 0.0011 * saw
        cell = (run / step + 0.5 * (au > 0.0088) + 0.35 * au / 0.004 + 0.25 * (u > 0)) % 1
        block = (cell < 0.76) & (((au > 0.0046) & (au < 0.0082)) | ((au > 0.0094) & (au < 0.0140)))
        plain_ = au > 0.0152
        groove = ~(rib | block | plain_)
        seed_w = 91 + (key == 'front')
        worn = smoothstep(0.42, 0.70, geo.noise(np.stack([np.sin(T) * 1.6, np.cos(T) * 1.6, 0 * T], -1), 1.0, seed_w)) * np.exp(-(au / 0.008) ** 2)
        chunk = geo.noise(np.stack([run, u, 0 * u], -1), 190.0, seed_w + 3) > 0.80             # lumps torn out
        deep = np.where(groove, 1.0 - 0.75 * worn, 0.0) + (chunk & block) * 0.7
        swell = 0.0011 * (geo.noise(np.stack([np.sin(T) * 7, np.cos(T) * 7, u * 90], -1), 1.0, seed_w + 7) - 0.5)
        rad = a + swell - 0.00175 * np.minimum(deep, 1.0)
        v = np.stack([(Rm + rad * np.cos(F)) * np.sin(T), (b + rad - a) * np.sin(F), (Rm + rad * np.cos(F)) * np.cos(T)], axis=-1).reshape(-1, 3)
        wall = smoothstep(0.0150, 0.0170, au)[..., None]
        col = BLACK * 1.7 * (1 - wall) + TAN * (0.70 + 0.6 * geo.noise(np.stack([T * 9, F * 3, T * 0], axis=-1), 1.0, seed_w))[..., None] * wall
        col = np.where((np.cos(F) < -0.55)[..., None], BLACK * 2.0, col)
        col = np.where((np.abs(np.cos(F) + 0.36) < 0.05)[..., None], BLACK * 2.2, col)
        quads = geo.grid_faces(nth + 1, nph, True)
        quads = quads % (nth * nph)
        tyre = Builder().add(v, quads, color=col.reshape(-1, 3))
        tyr = np.stack([run, u, np.full(u.shape, float(key == 'front'))], -1).reshape(-1, 3)
        deep = deep.reshape(-1)
        # lettering on both sidewalls
        for text, start in (('NULL ISLAND', -math.pi / 2), ('PELAGIA', math.pi / 2)):
            tv, tri = geo.text_mesh(text, 0.0135, max_edge=0.0028)
            for s in (-1, 1):
                r = Rm - 0.0014 + tv[:, 1]
                ang = start + (-s) * tv[:, 0] / (Rm - 0.0014)
                y = s * (b * np.sqrt(np.clip(1 - ((r - Rm) / a) ** 2, 0.05, 1)) + 0.0005)
                tyre.add(np.stack([r * np.sin(ang), y, r * np.cos(ang)], axis=1), tris=tri, color=BROWN * 0.35)
                tyr = np.vstack([tyr, np.stack([ang * Rm, np.full(len(ang), s * a * math.pi / 2), 0 * ang + (key == 'front')], 1)])
        deep = np.concatenate([deep, np.zeros(tyre.n - len(deep))])
        parts = [(tyre, bike_tyre(), 'tyre')]
        rim = Builder()
        v, q = revolve([(0.2262, -0.006), (0.2292, -0.0098), (0.2424, -0.0104), (0.2442, -0.0078), (0.2418, -0.0030),
                        (0.2418, 0.0030), (0.2442, 0.0078), (0.2424, 0.0104), (0.2292, 0.0098), (0.2262, 0.006),
                        (0.2262, -0.006)], 240)
        rim.add(v, q)
        parts.append((rim, bike_metal('chrome'), 'rim'))
        pin = Builder()
        for s in (1, -1):
            v, q = revolve([(0.2332 + 0.0008 * math.cos(k), 0.0103 * s + 0.0006 * math.sin(k))
                            for k in np.linspace(0, TAU, 9)], 200)
            pin.add(v, q, color=GOLD)
        parts.append((pin, bike_gilt(), 'pinline'))
        hub = Builder()
        v, q = revolve([(0.001, -0.066), (0.0055, -0.065), (0.0095, -0.060), (0.0095, -0.037), (0.0272, -0.033),
                        (0.0272, -0.027), (0.0125, -0.022), (0.0108, 0.0), (0.0125, 0.022), (0.0272, 0.027),
                        (0.0272, 0.033), (0.0095, 0.037), (0.0095, 0.060), (0.0055, 0.065), (0.001, 0.066)], 48)
        hub.add(v, q)
        for s in (1, -1):
            v, q = revolve([(0.001, s * 0.058), (0.0125, s * 0.059), (0.0125, s * 0.066), (0.001, s * 0.067)], 6)
            hub.add(v, q)
            for i in range(9):
                an = i / 9 * TAU
                blob(hub, V(0.0178 * math.sin(an), 0.0328 * s, 0.0178 * math.cos(an)), (0.0034, 0.0006, 0.0034),
                     nu=6, nv=10)
        parts.append((hub, bike_metal('chrome'), 'hub'))
        spokes, nips, whole, broken = Builder(), Builder(), Builder(), Builder()
        gone = (4, 5, 13, 14, 22) if key == 'front' else ()
        bowed = {3: 0.007, 11: -0.005, 20: 0.010, 29: 0.006} if key == 'front' else {6: 0.008, 17: 0.011, 18: -0.007, 31: 0.006}
        rng = np.random.default_rng(7 + (key == 'front'))
        for i in range(36):
            an = i / 36 * TAU
            s = 1 if i % 2 else -1
            hubang = an + (1.12 if i % 4 < 2 else -1.12)
            p0 = V(0.0225 * math.sin(hubang), 0.030 * s, 0.0225 * math.cos(hubang))
            p1 = V(0.2268 * math.sin(an), 0.0028 * s, 0.2268 * math.cos(an))
            along = np.linspace(0, 1, 12)[:, None]
            path = p0 + (p1 - p0) * along
            path = path + np.sin(along * math.pi) * (V(0, 1, 0) * (bowed.get(i, 0.0) + rng.normal(0, 0.0007)) + V(math.cos(an), 0, -math.sin(an)) * bowed.get(i, 0.0) * 0.6)
            vv, qq, tt = geo.tube(path, 0.00115, 6)
            (whole if i in gone else spokes).add(vv, qq, tt)
            inward = norm(p0 - p1)
            rod(nips, p1 - inward * 0.001, p1 + inward * 0.011, 0.0024, sides=6, steps=3)
            if i in gone:
                side = V(0, s, 0)
                d = p1 - p0
                wire(broken, [p0, p0 + d * 0.28 + side * 0.012, p0 + d * 0.46 + side * 0.045 + V(0.01, 0, -0.02),
                              p0 + d * 0.50 + side * 0.075 + V(0.02, 0, -0.045)], 0.00115, 30, 6)
                wire(broken, [p1, p1 - d * 0.18 + side * 0.006, p1 - d * 0.30 + side * 0.02 + V(0, 0, -0.012)],
                     0.00115, 20, 6)
        v_valve = V(math.sin(2.72), 0, math.cos(2.72))
        rod(nips, v_valve * 0.227, v_valve * 0.196, 0.0034, sides=10, steps=3)
        parts += [(spokes, bike_metal('chrome'), 'spokes'), (nips, bike_brass(), 'nipples')]
        if whole.n:
            parts += [(whole, bike_metal('chrome'), 'whole'), (broken, bike_metal('chrome'), 'broken')]
        for B, mat, tag in parts:
            ob = self.emit(B, key, mat, tag)
            if tag == 'tyre':
                geo.set_attr(ob.data, 'tyr', tyr, 'FLOAT_VECTOR')
                geo.set_attr(ob.data, 'deep', deep, 'FLOAT')
            if key == 'front':
                self.bendable.append((ob, B.arrays()[0], _tyre_bend if tag == 'tyre' else _wheel_bend))
            if tag == 'whole':
                self.whole = ob
            if tag == 'broken':
                self.broken = ob

    # ------------------------------------------------------------ drive train

    def _drive(self):
        ch = CHAIN
        p = ch['p']
        first = math.ceil(ch['L1'] / p) * p
        ring_phase = ch['nt'] + (first - ch['L1']) / ch['r1']
        start = ch['L1'] + ch['A1'] + ch['L2']
        cog_phase = ch['nb'] + (math.ceil(start / p) * p - start) / ch['r2']
        steel = V(0.5, 0.5, 0.5)
        # 48 teeth on a five-arm spider
        r1 = ch['r1'] * S
        C = Builder()
        outer = toothed(r1, 48, ring_phase)
        inner = around(r1 - 14 * S, np.arctan2(-outer[:, 1], outer[:, 0]))
        ring_plate(C, outer, inner, CHAIN_Y, 0.0015, steel)
        angles = np.linspace(0, TAU, 73)[:-1]
        ring_plate(C, around(r1 - 11 * S, angles), around(r1 - 15 * S, angles), CHAIN_Y - 0.002, 0.0014, steel)
        for k in range(5):
            a = k / 5 * TAU + 0.2
            d = V(math.cos(a), 0, -math.sin(a))
            path = d * np.linspace(0.018, r1 - 13 * S, 12)[:, None] + V(0, CHAIN_Y - 0.003, 0)
            width = np.interp(np.linspace(0, 1, 12), [0, 0.45, 0.85, 1], [0.014, 0.0058, 0.0075, 0.014])
            side = np.tile(V(0, 1, 0), (12, 1))
            v, q, t, _, _ = geo.loft(path, np.cross(d, V(0, 1, 0))[None, :] * np.ones((12, 1)), side, 0.0024, width,
                                     width, 16)
            C.add(v, q, t)
            blob(C, d * (r1 - 20 * S) + V(0, CHAIN_Y - 0.006, 0), (0.0045, 0.0028, 0.0045))
        flat_plate(C, around(0.027, angles), CHAIN_Y - 0.003, 0.0035, steel)
        # cranks
        for side, way in ((-1, 1.0), (1, -1.0)):
            y = 0.064 * side
            path = np.stack([V(way * CRANK * u, y, 0) for u in np.linspace(0, 1, 16)])
            w = np.linspace(0.0155, 0.0095, 16)
            v, q, t, _, _ = geo.loft(path, np.tile(V(0, 0, 1), (16, 1)), np.tile(V(0, way, 0), (16, 1)), 0.0055, w, w,
                                     20, power=0.8)
            C.add(v, q, t)
            blob(C, V(0, y + 0.006 * side, 0), (0.017, 0.008, 0.017))
            blob(C, V(way * CRANK, y + 0.006 * side, 0), (0.010, 0.006, 0.010))
        rod(C, V(0, -0.07, 0), V(0, 0.07, 0), 0.0095)
        self.emit(C, 'crank', bike_metal('chrome'), 'chainset', smooth=False)
        # rear cog
        C = Builder()
        outer = toothed(ch['r2'] * S, 16, cog_phase)
        ring_plate(C, outer, around(0.013, np.arctan2(-outer[:, 1], outer[:, 0])), CHAIN_Y, 0.0017, steel)
        self.emit(C, 'cog', bike_metal('chain'), 'sprocket', smooth=False)
        # pedals, built round their own spindles
        for key, side in (('pedal_r', -1), ('pedal_l', 1)):
            C, P, A = Builder(), Builder(), Builder()
            mid = 0.071 * side
            rod(C, V(0, 0, 0), V(0, mid + 0.040 * side, 0), 0.0052)
            for dy in (-0.040, 0.040):
                v, q = geo.box((0, mid + dy, -0.001), (0.104, 0.005, 0.019))
                C.add(v, q)
            for x in (-0.043, 0.043):
                v, q = geo.box((x, mid, 0.002), (0.012, 0.084, 0.013))
                C.add(v, q)
                for k in range(9):
                    blob(C, V(x, mid - 0.036 + 0.009 * k, 0.010), (0.0038, 0.0028, 0.0042), nu=5, nv=6)
            rod(C, V(0, mid - 0.04, 0), V(0, mid + 0.04, 0), 0.0095)
            for x in (-0.050, 0.050):
                v, q = geo.box((x, mid, -0.003), (0.004, 0.060, 0.009))
                A.add(v, q, color=V(0.55, 0.20, 0.01))
            self.emit(C, key, bike_metal('chrome'), 'cage', smooth=False)
            self.emit(A, key, mats.vcol('reflector', 0.18, 300.0, 0.0006, coat=0.8), 'reflector', smooth=False)
        # chain: two link meshes, 88 objects
        pm = p * S
        meshes = []
        for outer_link in (False, True):
            half = 0.0037 if outer_link else 0.0023
            k = np.linspace(math.pi / 2, 3 * math.pi / 2, 9)
            lobe = 0.0048
            loop = np.vstack([np.stack([lobe * np.cos(k), lobe * np.sin(k)], axis=1),
                              [(pm / 2, -0.0031)],
                              np.stack([pm - lobe * np.cos(k), -lobe * np.sin(k)], axis=1),
                              [(pm / 2, 0.0031)]])
            C = Builder()
            for s in (1, -1):
                flat_plate(C, loop, half * s, 0.00055, steel)
            rod(C, V(0, -half - 0.001, 0), V(0, half + 0.001, 0), 0.0019, sides=8, steps=2)
            if not outer_link:
                rod(C, V(0, -0.0021, 0), V(0, 0.0021, 0), 0.0039, sides=12, steps=2)
                rod(C, V(pm, -0.0021, 0), V(pm, 0.0021, 0), 0.0039, sides=12, steps=2)
            ob = self.emit(C, 'chain', bike_metal('chain'), 'link%d' % outer_link, smooth=False)
            meshes.append(ob.data)
            bpy.data.objects.remove(ob)
        self.links = []
        for i in range(88):
            ob = geo.link(bpy.data.objects.new('%s_chain_%02d' % (self.name, i), meshes[i % 2]),
                          parent=self.g['chain'])
            self.links.append(ob)

    # ------------------------------------------------------------ cables and rain

    def _cable_paths(self, bars):
        """Housing control points; the lever ends follow the (possibly twisted) bars."""
        def moved(p):
            return np.array(bars @ Vector(tuple(p)))

        front = [moved(px(1205, 399, -0.19)), moved(px(1240, 364, -0.165)), px(1290, 372, -0.095),
                 px(1308, 428, -0.045), px(1298, 500, -0.020), px(1271, 546, -0.004)]
        rear = [moved(px(1201, 396, 0.19)), moved(px(1228, 366, 0.155)), px(1262, 380, 0.075), px(1250, 428, 0.0),
                px(1204, 449, -0.014), px(1060, 459, -0.013), px(930, 468, -0.013), px(830, 474, -0.017),
                px(794, 504, -0.030), px(764, 540, -0.024), px(734, 570, -0.006)]
        return front, rear

    def _cable(self, pts, i):
        """Housing, split where it bends so the coiled wire under it shows, and the inner's strands sprung out at the lever."""
        B = Builder()
        path = catmull(pts, 150)
        s = np.linspace(0, 1, 150)
        cut = (0.30, 0.46) if i == 0 else (0.115, 0.20)
        bare = (s > cut[0]) & (s < cut[1])
        ragged = 0.0002 * np.sin(np.arange(150) * 2.1)
        v, q, t = geo.tube(path, np.where(bare, 0.0019 + 0.0003 * (np.arange(150) % 2), 0.0029 + ragged), 10)
        col = np.where(np.repeat(bare, 10)[:, None], V(0.085, 0.045, 0.024), BLACK * 1.6)
        B.add(v, q, t, color=np.vstack([col, BLACK, BLACK]))
        rng = np.random.default_rng(31 + i)
        for at, way in ((0, 1.0), (149, -1.0)):
            root = path[at]
            d = norm(path[at] - path[at + int(way) * 4])
            for _ in range(9):
                go = norm(d + rng.normal(0, 0.55, 3)) * rng.uniform(0.010, 0.030)
                wire(B, [root, root + go * 0.5, root + go + rng.normal(0, 0.004, 3) - V(0, 0, 0.003)], 0.00042, 8, 4, color=V(0.16, 0.13, 0.10))
        return B

    def _cables(self):
        self.cable_obs = []
        front, rear = self._cable_paths(Matrix())
        for i, pts in enumerate((front, rear)):
            B = self._cable(pts, i)
            ob = self.emit(B, 'frame', bike_rubber(), 'cable%d' % i)
            self.cable_obs.append(ob)

    def _beads(self):
        """Drops standing on what faces up, and hanging where the water collects underneath."""
        rng = self.rng
        self.wet_on.append(('frame', self.wet_frame))
        for group, src in self.wet_on:
            v, _, f4, f3 = src.arrays()
            tri = np.vstack([f4[:, :3], f4[:, (0, 2, 3)], f3])
            a, b, c = (v[tri[:, k]] for k in range(3))
            n = np.cross(b - a, c - a)
            area = np.linalg.norm(n, axis=1) / 2
            n = n / np.maximum(area[:, None] * 2, 1e-12)
            keep = area > 0
            weight = area * keep * (0.10 + np.clip(n[:, 2], 0, 1) ** 1.5 + 0.9 * np.clip(-n[:, 2] - 0.80, 0, 1))
            count = int(min(760, 9000 * weight.sum()))
            if count < 5:
                continue
            i = rng.choice(len(tri), count, p=weight / weight.sum())
            w = rng.dirichlet((1, 1, 1), count)
            at = a[i] * w[:, :1] + b[i] * w[:, 1:2] + c[i] * w[:, 2:]
            size = 0.0005 + 0.0021 * rng.random(count) ** 3.2
            B = Builder()
            for p, d, r in zip(at, n[i], size):
                if d[2] < -0.75:                            # about to fall
                    r = 0.0012 + r * 0.8
                    blob(B, p - V(0, 0, r * 0.8), (r, r, r * 1.5), nu=7, nv=9)
                    continue
                x = norm(np.cross(d, (0.3, 0.9, 0.2)))
                blob(B, p + d * r * 0.18, (r, r * rng.uniform(0.75, 1.1), r * 0.62), rot=np.stack([x, np.cross(d, x), d], axis=1), nu=6, nv=9)
            self.emit(B, group, mats.droplet(), 'rain')

    # ------------------------------------------------------------ state

    def set(self, theta=THETA0, roll=0.0, bend=0.0):
        """theta: crank angle (rad, pedalling forward is +). roll: extra wheel angle from being wheeled
        (distance / R). bend: 0 as drawn .. 1 after the fall."""
        g = self.g
        wheel = GEARING * (theta - THETA0) + roll
        g['rear'].rotation_euler = (0, wheel, 0)
        g['front'].rotation_euler = (0, wheel, 0)
        g['front'].location = tuple(FRONT - V(BACK * bend, 0, 0))
        g['cog'].rotation_euler = (0, GEARING * (theta - THETA0), 0)
        head = norm(self.HEAD_TOP - self.HEAD_BOT)
        g['steer'].matrix_basis = _fold(bend) @ _about(self.HEAD_BOT, head, 0.13 * bend)
        # the front stands on whatever is lowest of the wheel as it has rolled; the frame pivots about the rear axle
        rim = np.linspace(0, TAU, 360, endpoint=False)
        r = R * (1 - bend * FLAT * np.exp(-(np.angle(np.exp(1j * (rim - FLAT_AT))) / FLAT_WIDE) ** 2))
        low = float(np.max(-r * np.cos(rim + wheel)))
        axle = g['steer'].matrix_basis @ g['front'].location
        g['lurch'].matrix_basis = _about(REAR, (0, 1, 0), math.atan2(axle.z - low, axle.x - REAR[0]) if bend else 0.0)
        g['crank'].rotation_euler = (0, theta, 0)
        for key, a, tilt_at, lean in (('pedal_r', theta, theta, 0.45 * bend),
                                      ('pedal_l', theta + math.pi, theta + math.pi, 0.0)):
            s = -1 if key == 'pedal_r' else 1
            g[key].location = tuple(BB + V(CRANK * math.cos(a), 0.066 * s, -CRANK * math.sin(a)))
            g[key].rotation_euler = (lean, 0.13 * math.sin(tilt_at + 2.4) + 0.03 + 0.2 * lean, 0)
        bars = _about(px(1250, 404), (0, 0, 1), 0.34 * bend) @ _about(px(1250, 404), (1, 0, 0), 0.19 * bend)
        g['bars'].matrix_basis = bars
        g['saddle'].matrix_basis = _about(px(797, 445), px(788, 416) - px(805, 472), 0.30 * bend)
        if bend != self.bent:
            self.bent = bend
            for ob, rest, fn in self.bendable:
                geo.set_verts(ob, fn(rest, bend))
        broke = bend > 0.35
        _hide(self.whole, broke)
        _hide(self.broken, not broke)
        p = CHAIN['p']
        off = (theta * CHAIN['r1']) % (2 * p)
        for i, ob in enumerate(self.links):
            a, sag_a = chain_at(i * p + off)
            b, sag_b = chain_at(i * p + off + p)
            wa = px(a[0], a[1]) + V(0, CHAIN_Y - 0.010 * bend * sag_a, -0.062 * bend * sag_a)
            wb = px(b[0], b[1]) + V(0, CHAIN_Y - 0.010 * bend * sag_b, -0.062 * bend * sag_b)
            d = wb - wa
            ob.location = tuple(wa)
            ob.rotation_euler = (0, math.atan2(-d[2], d[0]), math.atan2(d[1], math.hypot(d[0], d[2])))
        steer_bars = g['steer'].matrix_basis @ bars
        if bend != self.cable_bend:
            self.cable_bend = bend
            for i, (ob, pts) in enumerate(zip(self.cable_obs, self._cable_paths(steer_bars))):
                held = [tuple(_frame_bend(np.array([p]), bend)[0]) if k > 1 else p for k, p in enumerate(pts)]
                geo.set_verts(ob, self._cable(held, i).arrays()[0])

    def anchor(self, name):
        bpy.context.view_layer.update()
        group, point = {'grip_L': ('bars', px(1152, 408, 0.208)), 'grip_R': ('bars', px(1152, 408, -0.208)),
                        'saddle': ('saddle', px(780, 400)), 'axle_front': ('steer', FRONT),
                        'axle_rear': ('frame', REAR)}[name]
        return np.array(self.g[group].matrix_world @ Vector(tuple(point)))


_bikes = {}


def build_bike(parent=None, name='bike', seed=4):
    """Builds the bicycle and returns its root object."""
    b = Bike(name, parent, seed)
    _bikes[b.root.name] = b
    return b.root


def set_bike(root, theta=THETA0, roll=0.0, bend=0.0):
    _bikes[root.name].set(theta, roll, bend)


def anchor(root, name):
    return _bikes[root.name].anchor(name)


SEAT, SEAT_PITCH = (-0.14, 0.0, 0.828), 0.05     # rider's body: the belly settles over the saddle
LEG_OUT, LEG_FOLDED = 0.266, 0.23     # hip to hock: thigh and shank all but straight .. bent
TIPTOE = (-0.030, 0.0, 0.050)         # how far up and back the foot comes when it stands on its toes


def _hip(side):
    return V(*SEAT) + geo.rot_y(-SEAT_PITCH) @ V(-0.095, 0.080 * side, -0.070)


def _on_pedal(a, side):
    """Foot base and pitch on the pedal at crank angle a. Flat while the leg reaches it that way; toward
    the far side of the stroke the bird goes up on its toes, which asks less of the shin."""
    axle = BB + V(CRANK * math.cos(a), 0, -CRANK * math.sin(a))
    flat = V(axle[0] - 0.012, 0.138 * side, axle[2] + 0.027)      # toe pads resting on the pedal's teeth
    up = float(smoothstep(0.46, 0.55, np.linalg.norm(_hip(side) - flat)))
    tilt = 0.13 * math.sin(a + 2.4) + 0.03
    return flat + V(*TIPTOE) * up, tilt + (0.50 - tilt) * up


def _shin():
    """One tarsus length for both legs: the shortest that reaches all round the pedal circle."""
    far = max(np.linalg.norm(_hip(s) - _on_pedal(a, s)[0]) for s in (1, -1) for a in np.linspace(0, TAU, 145))
    return float(far) - LEG_OUT


def rider_pose(theta=THETA0, reach=True):
    """Seat and legs (keys of pelican.STAND) for the rider in bike space, root at the origin.

    reach=True lengthens the tarsus just enough to keep both feet on the pedals. reach=False keeps the
    standing bird's 0.12 m tarsus and lets the feet hang. The tarsus length is fixed when the Pelican is
    built, so build with this pose; do not pose a standing bird into it. The head, neck and wings are the
    bird's own business (motion.rider); those given here are only a stand-in."""
    body, pitch = V(*SEAT), SEAT_PITCH
    rb = geo.rot_y(-pitch)
    feet, tilts, tarsi = [], [], []
    long = _shin() if reach else 0.0
    for side, a in ((1, theta + math.pi), (-1, theta)):         # left, right (the drive side)
        hip = body + rb @ V(-0.095, 0.080 * side, -0.070)
        if reach:
            foot, tilt = _on_pedal(a, side)
            away = float(np.linalg.norm(hip - foot))
            straight = (hip - foot) / away
            back = norm(V(-1, 0, 0) + straight * straight[0])     # square to the leg, toward the rear
            span = min(max(away - long + 0.022, LEG_FOLDED), LEG_OUT)
            c = max(-1.0, min(1.0, (away * away + long * long - span * span) / (2 * away * long)))
            tarsus = (straight * c + back * math.sqrt(1 - c * c)) * long
        else:
            foot = hip + V(0.07, 0.050 * side, -0.29)
            tilt, tarsus = 0.55, V(-0.045, 0.0, 0.112)
        tarsus = geo.rot_z(-0.20 * side) @ tarsus
        feet.append(tuple(float(c) for c in foot))
        tilts.append(tilt)
        tarsi.append(tuple(float(c) for c in tarsus))
    return dict(body=tuple(body), pitch=pitch, head=(0.195, 0.0, 1.076), head_yaw=0.0, head_pitch=0.28,
                head_roll=0.0, neck1=(0.200, 0.0, 0.921), neck2=(0.050, 0.0, 1.014), beak_open=0.33, pouch=1.6,
                feet=tuple(feet), foot_pitch=tuple(tilts), foot_yaw=(0.20, -0.20), tarsus=tuple(tarsi), wing=0.0)
