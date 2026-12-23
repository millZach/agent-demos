"""The road as it really is: a storm-beaten causeway on piers in the sea, 57 m from its deck to the water, that stops in
mid-air at ride.ROAD_END.

    root = build_viaduct(parent=None)          static; nothing to set per frame except
    set_viaduct(root, t)                       the drips that fall from the torn end

Deck of reinforced concrete laid on an older stone arcade. Everything seen outdoors goes through sky.fogged().
"""
import math

import bpy
import numpy as np

import ride

from . import geo, mats, site, sky
from .geo import TAU, Builder, V, norm, smoothstep
from .island import block, rod, sweep

Z, HALF, END, START = ride.ROAD_Z, ride.ROAD_HALF, ride.ROAD_END, ride.ROAD_START
SEA = site.SEA
OUT = 3.10                                       # half the deck, out to the face of the parapet
DECK = 0.62                                      # how thick the slab is
SPAN = 17.0                                      # metres from pier to pier
FIRST = END - 7.4                                # the last pier that still stands, back from the torn end
CONCRETE, STONE = V(0.150, 0.143, 0.128), V(0.118, 0.108, 0.092)
RUST = V(0.100, 0.038, 0.015)
_p = {}


# ================================================================ materials

def _pos(t):
    return t.n('NewGeometry').outputs['Position']


def _runs(t, pos, scale=1.0):
    """What water leaves behind it down a face."""
    return t.noise(t.vmath('MULTIPLY', pos, (2.6 * scale, 2.6 * scale, 0.11 * scale)), 1.0, 6, 0.62)


def _cached(fn):
    """mats.cached goes by the function's name alone, and other modules have a tarmac and a water of their own."""
    fn.__name__ = 'via_' + fn.__name__
    return mats.cached(fn)


@_cached
def concrete():
    """Board-marked concrete a century in salt wind: spalled to its stones, black with algae, rust from the steel in it, lime
    where the water has come through. Attribute 'torn' is 1 on a fresh break."""
    t = mats.Tree('via_concrete')
    pos = _pos(t)
    nz = t.n('SeparateXYZ', None, Vector=t.n('NewGeometry').outputs['Normal']).outputs['Z']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    col = t.attr('col').outputs['Color']
    torn = t.attr('torn').outputs['Fac']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 0.8, 8, 0.68), 0.30, 0.70, 0.55, 1.35))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 21.0, 5, 0.7), 0.28, 0.72, 0.74, 1.24))
    # the stones in it, where the skin is off
    spall = t.ramp(t.noise(pos, 1.7, 7, 0.66), 0.590, 0.602)
    spall = t.math('MAXIMUM', spall, torn)
    cell = t.voronoi(pos, 34.0)
    gravel = t.vmath('MULTIPLY', t.n('TexVoronoi', None, Vector=pos, Scale=34.0).outputs['Color'], (0.10, 0.09, 0.075))
    gravel = t.vmath('ADD', gravel, (0.075, 0.068, 0.056))
    gravel = t.mix(t.ramp(cell, 0.30, 0.55), gravel, (0.040, 0.036, 0.030))
    base = t.mix(t.math('MULTIPLY', spall, 0.90), base, gravel)
    run = _runs(t, pos)
    algae = t.math('MULTIPLY', t.ramp(run, 0.47, 0.62), t.ramp(t.noise(pos, 0.45, 5), 0.36, 0.60))
    base = t.mix(t.math('MULTIPLY', algae, 0.86), base, (0.0125, 0.0135, 0.0105))
    bleed = t.math('MULTIPLY', t.ramp(_runs(t, pos, 1.9), 0.585, 0.655), t.ramp(t.noise(pos, 0.63, 4), 0.50, 0.62))
    base = t.mix(t.math('MULTIPLY', bleed, 0.82), base, (0.098, 0.036, 0.012))
    lime = t.math('MULTIPLY', t.ramp(_runs(t, pos, 1.4), 0.36, 0.30), t.ramp(t.noise(pos, 0.52, 4), 0.55, 0.64))
    base = t.mix(t.math('MULTIPLY', lime, 0.62), base, (0.300, 0.290, 0.255))
    crack = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=2.1, Detail=4.0).outputs['Color'], (0.9, 0.9, 0.9))), 0.62, 'DISTANCE_TO_EDGE'), 0.0, 0.0085, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', crack, 0.92), base, (0.006, 0.006, 0.005))
    level = t.math('ADD', z, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 0.5, 5), 0.5), 5.0))
    weed = t.ramp(level, SEA + 3.0, SEA + 6.0, 1.0, 0.0)                   # the tide's reach
    base = t.mix(weed, base, t.mix(t.noise(pos, 3.0, 6, 0.7), (0.004, 0.006, 0.003), (0.026, 0.028, 0.010)))
    wet = t.ramp(t.noise(pos, 1.1, 6, 0.62), 0.38, 0.60, 0.16, 0.58)
    wet = t.math('ADD', wet, t.math('MULTIPLY', spall, 0.22), True)
    puddled = t.ramp(nz, 0.80, 0.97)
    wet = t.math('MULTIPLY', wet, t.ramp(puddled, 0.0, 1.0, 1.0, 0.55, False))
    boards = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.math('FRACT', t.math('MULTIPLY', z, 5.4)), 0.5)), 0.44, 0.49)
    h = t.math('ADD', t.math('MULTIPLY', t.noise(pos, 26.0, 6, 0.7), 0.35), t.math('MULTIPLY', boards, 0.14))
    h = t.math('SUBTRACT', h, t.math('MULTIPLY', spall, t.math('ADD', 0.75, t.math('MULTIPLY', cell, 0.9))))
    h = t.math('SUBTRACT', h, t.math('MULTIPLY', crack, 0.8))
    n1 = t.bump(t.noise(pos, 2.4, 6, 0.6), 0.055, 0.55)
    p = t.principled(Base_Color=base, Roughness=wet, Normal=t.bump(h, 0.020, 1.0, n1), Specular_IOR_Level=0.5)
    t.surface(sky.fogged(t, p, 0.0042, 24.0))
    return t.m


@_cached
def tarmac():
    """Wet asphalt that nobody has mended: crazed like old skin, patched, holed, a ghost of the line down the middle, and
    rain standing on it. Attribute 'pool' is the depth of water over the surface in metres."""
    t = mats.Tree('via_tarmac')
    pos = _pos(t)
    sep = t.n('SeparateXYZ', None, Vector=pos)
    x, y = sep.outputs['X'], sep.outputs['Y']
    torn = t.attr('torn').outputs['Fac']
    pool = t.attr('pool').outputs['Fac']
    stone = t.voronoi(pos, 88.0)
    base = t.mix(t.ramp(t.noise(pos, 0.55, 7, 0.66), 0.34, 0.66), (0.0165, 0.0165, 0.0175), (0.046, 0.043, 0.040))
    chips = t.vmath('MULTIPLY', t.n('TexVoronoi', None, Vector=pos, Scale=88.0).outputs['Color'], (0.085, 0.082, 0.078))
    worn = t.ramp(t.math('ADD', t.noise(pos, 1.3, 6, 0.66), t.math('MULTIPLY', t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.math('ABSOLUTE', x), 1.15)), 0.0, 0.75, 1.0, 0.0), 0.10)), 0.42, 0.64)
    base = t.mix(t.math('MULTIPLY', t.math('MULTIPLY', worn, t.ramp(stone, 0.15, 0.42, 1.0, 0.0)), 0.75), base, chips)
    # mends, darker and smoother, with a proud lip
    patch = t.ramp(t.n('TexVoronoi', {'distance': 'CHEBYCHEV'}, Vector=t.vmath('MULTIPLY', pos, (0.34, 0.19, 0.0)), Scale=1.0, Randomness=0.85).outputs['Distance'], 0.205, 0.212, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', patch, 0.72), base, (0.0105, 0.0105, 0.0115))
    # alligator cracking, long cracks, and grit washed into them
    warp = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=3.4, Detail=4.0).outputs['Color'], (0.24, 0.24, 0.0)))
    net = t.ramp(t.voronoi(warp, 8.5, 'DISTANCE_TO_EDGE'), 0.0, 0.034, 1.0, 0.0)
    net = t.math('MULTIPLY', net, t.ramp(t.noise(pos, 0.62, 5), 0.50, 0.60))
    far = t.vmath('ADD', t.vmath('MULTIPLY', pos, (1.0, 0.62, 1.0)), t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=0.9, Detail=6.0).outputs['Color'], (1.1, 1.1, 0.0)))
    long = t.ramp(t.voronoi(far, 0.55, 'DISTANCE_TO_EDGE'), 0.0, 0.0125, 1.0, 0.0)
    crack = t.math('MAXIMUM', net, long)
    # paint: what tyres and salt have left
    wob = t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 2.0, 5), 0.5), 0.09)
    ax = t.math('ADD', t.math('ABSOLUTE', x), wob)
    edge = t.math('MULTIPLY', t.ramp(ax, HALF - 0.36, HALF - 0.345), t.ramp(ax, HALF - 0.235, HALF - 0.22, 1.0, 0.0))
    f = t.math('FRACT', t.math('ADD', t.math('MULTIPLY', y, 1 / 2.6), t.math('MULTIPLY', wob, 0.4)))
    dash = t.math('MULTIPLY', t.ramp(ax, 0.070, 0.084, 1.0, 0.0), t.math('MULTIPLY', t.ramp(f, 0.02, 0.03), t.ramp(f, 0.55, 0.56, 1.0, 0.0)))
    kept = t.math('MULTIPLY', t.ramp(t.noise(pos, 17.0, 7, 0.74), 0.41, 0.52), t.ramp(t.noise(pos, 0.9, 4), 0.28, 0.46, 0.25, 1.0))
    line = t.math('MULTIPLY', t.math('MULTIPLY', t.math('MAXIMUM', edge, dash), kept), t.math('SUBTRACT', 1.0, crack))
    base = t.mix(t.math('MULTIPLY', line, 0.86), base, (0.430, 0.410, 0.340))
    silt = t.math('MULTIPLY', t.ramp(ax, 1.75, 2.55), t.ramp(t.noise(pos, 2.1, 8, 0.7), 0.40, 0.62))
    base = t.mix(t.math('MULTIPLY', silt, 0.80), base, (0.034, 0.029, 0.021))
    base = t.mix(t.math('MULTIPLY', crack, 0.90), base, (0.0045, 0.0045, 0.0045))
    base = t.mix(torn, base, (0.020, 0.018, 0.016))
    fine = t.noise(pos, 130.0, 4, 0.7)
    h = t.math('ADD', t.math('MULTIPLY', t.ramp(stone, 0.05, 0.5, 1.0, 0.0), 0.85), t.math('MULTIPLY', fine, 0.55))
    h = t.math('ADD', h, t.math('MULTIPLY', patch, 1.0))
    h = t.math('SUBTRACT', h, t.math('MULTIPLY', crack, 2.6))
    rough = t.math('ADD', t.ramp(t.noise(pos, 1.6, 6, 0.6), 0.36, 0.64, 0.27, 0.56), t.math('MULTIPLY', silt, 0.18))
    # water: millimetres show as a shine in the hollows, centimetres as a mirror pocked by rain
    level = t.math('ADD', pool, t.math('MULTIPLY', t.math('SUBTRACT', t.math('ADD', t.math('MULTIPLY', fine, 0.3), t.noise(pos, 3.2, 5, 0.6)), 0.65), 0.012))
    water = t.ramp(level, 0.0, 0.0035)
    damp = t.ramp(level, -0.012, 0.001)
    base = t.vmath('MULTIPLY', base, t.ramp(damp, 0.0, 1.0, 1.0, 0.50, False))
    base = t.mix(water, base, (0.0060, 0.0062, 0.0060))
    rough = t.math('MULTIPLY', rough, t.ramp(damp, 0.0, 1.0, 1.0, 0.55, False))
    rough = t.math('ADD', t.math('MULTIPLY', rough, t.math('SUBTRACT', 1.0, water)), t.math('MULTIPLY', water, 0.022))
    clock = t.n('Value')                                                    # set_viaduct turns it
    clock.name = 'TIME'
    ripple = 0.0
    for scale, rate, off in ((5.2, 2.3, 0.0), (8.1, 2.9, 3.7), (12.0, 3.4, 8.1)):   # the rings the rain makes
        cell = t.n('TexVoronoi', None, Vector=t.vmath('ADD', pos, (off, off * 0.7, 0.0)), Scale=scale, Randomness=0.8)
        ph = t.n('SeparateXYZ', None, Vector=cell.outputs['Color']).outputs['X']
        age = t.math('FRACT', t.math('ADD', t.math('MULTIPLY', clock.outputs[0], rate), t.math('MULTIPLY', ph, 7.0)))
        q = t.math('MULTIPLY', t.math('SUBTRACT', cell.outputs['Distance'], t.math('MULTIPLY', age, 0.42)), 13.0)
        wave = t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', q, 3.2)), t.math('EXPONENT', t.math('MULTIPLY', t.math('MULTIPLY', q, q), -1.0)))
        ripple = t.math('ADD', ripple, t.math('MULTIPLY', wave, t.math('SUBTRACT', 1.0, age)))
    dry = t.bump(h, 0.0095, 1.0, t.bump(t.noise(pos, 7.5, 6, 0.62), 0.040, 0.75))
    wetn = t.bump(t.math('ADD', ripple, t.math('MULTIPLY', t.noise(pos, 9.0, 3), 0.8)), 0.0042, 0.85)
    shine = t.math('MULTIPLY', t.ramp(t.noise(pos, 2.7, 7, 0.68), 0.36, 0.66, 0.10, 0.44), t.math('SUBTRACT', 1.0, t.math('MULTIPLY', crack, 0.8)))   # wet skin comes in patches
    a = t.principled(Base_Color=base, Roughness=rough, Normal=dry, Specular_IOR_Level=shine)
    b = t.principled(Base_Color=base, Roughness=0.022, Normal=wetn, Specular_IOR_Level=0.5, IOR=1.33)
    mix = t.n('MixShader')
    t.set(mix, '0', water)
    t.set(mix, '1', a)
    t.set(mix, '2', b)
    t.surface(sky.fogged(t, mix, 0.0042, 24.0))
    return t.m


@_cached
def masonry():
    """The older arcade: big weathered blocks, coloured in the mesh, dirt and lichen over them."""
    t = mats.Tree('via_masonry')
    pos = _pos(t)
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(pos, 2.6, 8, 0.70), 0.28, 0.72, 0.52, 1.42))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 33.0, 5, 0.7), 0.28, 0.72, 0.72, 1.25))
    algae = t.math('MULTIPLY', t.ramp(_runs(t, pos), 0.44, 0.62), t.ramp(t.noise(pos, 0.33, 5), 0.34, 0.60))
    base = t.mix(t.math('MULTIPLY', algae, 0.85), base, (0.011, 0.012, 0.009))
    lime = t.math('MULTIPLY', t.ramp(_runs(t, pos, 1.5), 0.37, 0.31), t.ramp(t.noise(pos, 0.44, 4), 0.52, 0.62))
    base = t.mix(t.math('MULTIPLY', lime, 0.58), base, (0.280, 0.270, 0.235))
    lichen = t.ramp(t.noise(pos, 1.5, 11, 0.78), 0.56, 0.61)
    base = t.mix(t.math('MULTIPLY', lichen, 0.65), base, (0.090, 0.094, 0.052))
    level = t.math('ADD', z, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 0.5, 5), 0.5), 5.0))
    weed = t.ramp(level, SEA + 3.2, SEA + 6.4, 1.0, 0.0)
    base = t.mix(weed, base, t.mix(t.noise(pos, 3.0, 6, 0.7), (0.004, 0.006, 0.003), (0.026, 0.028, 0.010)))
    rough = t.math('MULTIPLY', t.ramp(t.noise(pos, 1.2, 6), 0.36, 0.62, 0.22, 0.66), t.ramp(level, SEA + 5.0, SEA + 15.0, 0.42, 1.0))
    h = t.math('ADD', t.noise(pos, 11.0, 7, 0.72), t.math('MULTIPLY', t.ramp(t.noise(pos, 7.0, 5, 0.6), 0.60, 0.64), -0.7))
    p = t.principled(Base_Color=base, Roughness=rough, Normal=t.bump(h, 0.035, 0.9), Specular_IOR_Level=0.5)
    t.surface(sky.fogged(t, p, 0.0042, 24.0))
    return t.m


@_cached
def iron():
    """Rails, lamp posts, reinforcement: rust in scabs and flakes, a little old paint, wet."""
    t = mats.Tree('via_iron')
    pos = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    m = t.math('ADD', t.noise(pos, 5.0, 8, 0.70), t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 48.0, 5, 0.7), 0.5), 0.25))
    off = t.ramp(m, 0.455, 0.470)
    rc = t.mix(t.ramp(t.noise(pos, 13.0, 7, 0.7), 0.36, 0.62), (0.0140, 0.0070, 0.0048), (0.092, 0.034, 0.013))
    rc = t.vmath('MULTIPLY', rc, t.ramp(t.noise(pos, 170.0, 4, 0.7), 0.28, 0.72, 0.5, 1.45))
    paint = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 9.0, 6, 0.68), 0.3, 0.7, 0.55, 1.25))
    base = t.mix(off, paint, rc)
    h = t.math('ADD', t.math('MULTIPLY', off, t.math('SUBTRACT', t.math('MULTIPLY', t.noise(pos, 95.0, 5, 0.72), 1.4), 0.9)), t.noise(pos, 22.0, 4))
    p = t.principled(Base_Color=base, Roughness=t.math('ADD', 0.24, t.math('MULTIPLY', off, 0.30)), Metallic=t.ramp(off, 0.0, 1.0, 0.0, 0.25, False),
                     Normal=t.bump(h, 0.0035, 1.0), Specular_IOR_Level=0.55)
    t.surface(sky.fogged(t, p, 0.0042, 24.0))
    return t.m


@_cached
def board():
    """The barrier's planks: red and white once."""
    t = mats.Tree('via_board')
    pos = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    grain = t.noise(t.vmath('MULTIPLY', pos, (3.0, 60.0, 60.0)), 1.0, 6, 0.66)
    raw = t.mix(t.ramp(grain, 0.3, 0.7), (0.030, 0.025, 0.019), (0.120, 0.104, 0.080))
    kept = t.math('MULTIPLY', t.ramp(t.math('ADD', t.noise(pos, 6.0, 8, 0.72), t.math('MULTIPLY', t.math('SUBTRACT', grain, 0.5), 0.3)), 0.44, 0.47), 1.0)
    paint = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 11.0, 6, 0.7), 0.3, 0.7, 0.45, 1.1))
    base = t.mix(kept, raw, paint)
    base = t.mix(t.math('MULTIPLY', t.ramp(t.noise(pos, 3.0, 7, 0.7), 0.46, 0.66), 0.6), base, (0.014, 0.012, 0.009))
    p = t.principled(Base_Color=base, Roughness=t.ramp(kept, 0.0, 1.0, 0.45, 0.24, False), Normal=t.bump(t.math('ADD', grain, t.math('MULTIPLY', kept, 0.5)), 0.0022, 0.9))
    t.surface(sky.fogged(t, p, 0.0042, 24.0))
    return t.m


@_cached
def drop():
    t = mats.Tree('via_drop')
    p = t.principled(Base_Color=(0.75, 0.80, 0.86, 1), Roughness=0.05, Specular_IOR_Level=0.9)
    tr = t.n('BsdfTransparent', None, Color=(0.92, 0.95, 1.0, 1))
    mix = t.n('MixShader')
    t.set(mix, '0', 0.42)
    t.set(mix, '1', tr)
    t.set(mix, '2', p)
    t.surface(mix)
    return t.m


# ================================================================ where it breaks

def tear(x, seed=0, size=1.0):
    """Where the deck ends at x: metres short of (negative) or past END. Ragged like broken concrete, not like a wave."""
    x = np.asarray(x, float)
    p = np.stack([x, np.full_like(x, seed * 3.7)], -1)
    big = (geo.fbm(p, 0.55, 2, 400 + seed) - 0.5) * 2.3
    mid = (geo.noise(p, 2.1, 410 + seed) - 0.5) * 0.75
    k = np.floor(x * 3.4 + 0.6 * geo.noise(p, 5.0, 420 + seed))
    step = (geo._hash(k.astype(np.int64), k.astype(np.int64) * 0 + seed, k.astype(np.int64) * 0, 430) - 0.5) * 0.42
    out = (big + mid + step) * size
    keep = np.exp(-(x / 0.55) ** 2)                                        # the wheels must still have road under them at END
    return out * (1 - 0.85 * keep) + 0.10 * keep


def _surface_z(x, y):
    """The road's own unevenness, metres about ROAD_Z: dished between the kerbs, sagging toward the break, potholes. Flat
    enough along x = 0 for the wheels."""
    p = np.stack([x, y], -1)
    lane = np.exp(-(x / 0.42) ** 2)
    h = (geo.fbm(p, 0.42, 4, 441) - 0.5) * 0.085 - 0.018 * (np.abs(x) / HALF) ** 2
    hole = smoothstep(0.635, 0.700, geo.fbm(p, 0.75, 3, 442)) * 0.060
    heave = (geo.noise(p, 1.9, 443) - 0.5) * 0.020
    return (h + heave - hole) * (1 - 0.80 * lane)


def _road(root):
    # fine where it is seen, coarse far back
    ys = np.concatenate([np.linspace(START, -100, 220, endpoint=False), np.linspace(-100, END - 3.4, 900, endpoint=False)])
    xs = np.linspace(-HALF, HALF, 150)
    x0, y0 = np.meshgrid(xs, ys, indexing='ij')
    s = np.linspace(0, 1, 110) ** 0.8
    brink = END + tear(xs, 1) - 0.10
    ye = (END - 3.4) + (brink - (END - 3.4))[:, None] * s[None, :]
    x = np.concatenate([x0, np.repeat(xs[:, None], 110, 1)], 1)
    y = np.concatenate([y0, ye], 1)
    z = _surface_z(x, y)
    lip = np.zeros_like(x)
    lip[:, -110:] = smoothstep(0.35, 0.0, (brink[:, None] - ye))
    z = z - 0.10 * lip * (0.3 + geo.noise(np.stack([x, y], -1), 3.0, 445))
    pool = np.maximum(0.0, -0.021 - _surface_z(x, y)) - 0.005 - 0.05 * lip
    n = x.shape[1]
    # the broken face of the asphalt, 9 cm of it, turned down over the concrete
    rows_v, rows_t = [np.stack([x, y, Z + z], -1)], [lip * 0.0]
    edge = np.stack([x[:, -1], y[:, -1], Z + z[:, -1]], -1)
    for k, (d, b) in enumerate(((0.02, 0.012), (0.06, 0.0), (0.10, -0.03))):
        e = edge + np.stack([0 * xs, b + (geo.noise(np.stack([xs * 9, xs * 0 + k], -1), 1.0, 446) - 0.5) * 0.05, np.full(len(xs), -d)], -1)
        rows_v.append(e[:, None])
        rows_t.append(np.ones((len(xs), 1)))
    v = np.concatenate(rows_v, 1)
    torn = np.concatenate(rows_t, 1)
    pl = np.concatenate([pool, np.full((len(xs), 3), -0.05)], 1)
    geo.mesh_obj('via_road', v.reshape(-1, 3), geo.grid_faces(len(xs), n + 3, flip=True), mat=tarmac(), parent=root, rest=False,
                 attrs={'pool': (pl.ravel(), 'FLOAT'), 'torn': (torn.ravel(), 'FLOAT')})


def _slab(root):
    """The deck: one skin round its section, along the road, closed by a broken face at the end."""
    # the section, from the near bottom round under it: (x, z below the road)
    sec = np.array(((HALF - 0.02, -0.11), (HALF + 0.02, 0.10), (OUT, 0.13), (OUT + 0.05, 0.10), (OUT + 0.06, -0.16), (OUT - 0.02, -0.20), (OUT - 0.04, -DECK),
                    (OUT - 0.55, -DECK - 0.02), (OUT - 0.62, -DECK - 0.55), (OUT - 1.10, -DECK - 0.56), (OUT - 1.18, -DECK - 0.04), (0.45, -DECK - 0.02), (0.40, -DECK - 0.55), (0.0, -DECK - 0.56)))
    left = sec[::-1] * (-1, 1)
    loop = np.concatenate([sec, left[1:]])
    d = geo.arclen(loop)
    m = 170
    u = np.linspace(0, d[-1], m)
    px, pz = np.interp(u, d, loop[:, 0]), np.interp(u, d, loop[:, 1])
    ys = np.concatenate([np.linspace(START, -100, 90, endpoint=False), np.linspace(-100, END - 4.0, 420, endpoint=False)])
    s = np.linspace(0, 1, 90)
    deep = np.clip(-pz / 1.2, 0, 1)
    brink = END + tear(px, 2) - 0.42 * deep + (geo.fbm(np.stack([px * 2, pz * 6], -1), 1.0, 3, 451) - 0.5) * 0.9 - 0.18
    y = np.concatenate([np.repeat(ys[None], m, 0), (END - 4.0) + (brink - (END - 4.0))[:, None] * s[None]], 1)
    x, z = np.repeat(px[:, None], y.shape[1], 1), np.repeat(pz[:, None], y.shape[1], 1)
    q = np.stack([x, y, z * 2.0], -1)
    chew = (geo.fbm(q, 1.4, 4, 452) - 0.5) * 0.10
    bite = smoothstep(0.60, 0.72, geo.fbm(q, 0.75, 3, 453)) * 0.14        # whole corners gone
    c = np.array((0.0, -0.4))
    r = np.stack([x - c[0], (z - c[1]) * 1.0], -1)
    nr = norm(r * (0.35, 1.0))
    top = z > -0.05
    amt = (chew - bite) * np.where(top, 0.45, 1.0) * np.where(np.abs(x) < HALF, np.where(z > -0.14, 0.0, 1.0), 1.0)
    v = np.stack([x + nr[..., 0] * amt, y, Z + z + nr[..., 1] * amt], -1)
    fall = np.zeros(y.shape)
    fall[:, -90:] = smoothstep(0.8, 0.0, brink[:, None] - y[:, -90:])
    n = y.shape[1]
    # the broken end: rings that shrink to the middle of the section, pushed in and out like snapped concrete
    rings, tn = [v], [fall * 0.6]
    e = v[:, -1]
    mid = np.array((0.0, 0, Z - 0.42))
    for k, f in enumerate((0.985, 0.93, 0.84, 0.70, 0.52, 0.30, 0.02)):
        w = e.copy()
        w[:, 0] = e[:, 0] * (0.25 + 0.75 * f)
        w[:, 2] = np.minimum(mid[2] + (e[:, 2] - mid[2]) * f, Z - 0.13)
        g = geo.fbm(np.stack([w[:, 0] * 2.2, w[:, 2] * 5.0], -1), 1.0, 4, 455)
        w[:, 1] = END + tear(w[:, 0], 2) - 0.45 + (g - 0.5) * 1.15 + 0.16 * (1 - f)
        rings.append(w[:, None])
        tn.append(np.ones((m, 1)))
    v = np.concatenate(rings, 1)
    torn = np.concatenate(tn, 1)
    p = v.reshape(-1, 3)
    col = CONCRETE * (0.78 + 0.5 * geo.fbm(p, 0.35, 4, 456))[:, None]
    geo.mesh_obj('via_deck', p, geo.grid_faces(m, n + 7), color=col, mat=concrete(), parent=root, rest=False, attrs={'torn': (torn.ravel(), 'FLOAT')})


def _lump(B, T, c, size, rng, color=CONCRETE, rot=None, torn=0.5):
    """A broken piece of concrete: a cut and roughened block."""
    n = 9
    g = np.linspace(-1, 1, n)
    a, b = (q.ravel() for q in np.meshgrid(g, g, indexing='ij'))
    one = np.ones(n * n)
    p = np.vstack([np.stack(s, 1) for s in ((one, a, b), (-one, b, a), (b, one, a), (a, -one, b), (a, b, one), (b, a, -one))])
    q = np.vstack([geo.grid_faces(n, n, base=k * n * n, flip=True) for k in range(6)])
    for _ in range(9):
        d = norm(rng.normal(0, 1, 3))
        p = p - d * np.maximum(p @ d - rng.uniform(0.62, 1.15), 0)[:, None]
    off = rng.uniform(0, 90, 3)
    p = p * (1 + 0.16 * (geo.fbm(p + off, 2.4, 3, 7) - 0.5))[:, None]
    p = p * (np.asarray(size, float) / 2)
    if rot is not None:
        p = p @ np.asarray(rot).T
    B.add(p + np.asarray(c, float), q, color=np.asarray(color) * rng.uniform(0.8, 1.2))
    T.append(np.full(len(p), torn))


def _bar(I, pts, r, rng, n=None):
    """A length of ribbed reinforcing bar."""
    pts = np.asarray(pts, float)
    L = geo.arclen(pts)[-1]
    n = n or max(8, int(L / 0.022))
    path = geo.catmull(pts, n)
    rad = r * (1 + 0.16 * (np.arange(n) % 2))
    v, q, tr = geo.tube(path, rad, 7, up=(0.31, 0.52, 0.8))
    I.add(v, q, tr, color=(0.05, 0.03, 0.02))
    return path


def _end(root):
    """What hangs out of the break: bars, mesh, slabs swinging by them, a pipe, rags of asphalt."""
    rng = np.random.default_rng(58)
    I, B, T = Builder(), Builder(), []
    tips = []
    for z, count, r in ((-0.17, 25, 0.011), (-0.52, 25, 0.0135)):
        for k in range(count):
            x = -OUT + 0.18 + (2 * OUT - 0.36) * k / (count - 1) + rng.normal(0, 0.02)
            y = END + float(tear(x, 2)) - 0.9
            L = rng.uniform(0.35, 2.3) * (1.0 if abs(x) > 0.5 else 0.7)
            droop = rng.uniform(0.05, 0.75) * L
            side = rng.normal(0, 0.22) * L
            p = [(x, y - 0.4, Z + z), (x, y + 0.75, Z + z - 0.01), (x + side * 0.25, y + 0.9 + 0.35 * L, Z + z - 0.18 * droop),
                 (x + side * 0.65, y + 0.9 + 0.68 * L, Z + z - 0.55 * droop), (x + side, y + 0.9 + 0.86 * L - 0.15 * droop, Z + z - droop - rng.uniform(0, 0.2))]
            if rng.random() < 0.16:                                       # some were wrenched upward
                p = [(a, b, c if i < 2 else Z + z + (Z + z - c) * (0.30 if abs(x) > 0.6 else -0.6)) for i, (a, b, c) in enumerate(p)]
            path = _bar(I, p, r, rng)
            tips.append(path[np.argmin(path[:, 2])])
    for z in (-0.18, -0.53):                                              # cross bars, tied, coming adrift
        for j in range(4):
            y = END - 0.25 + 0.26 * j + rng.normal(0, 0.03)
            a, b = sorted(rng.uniform(-OUT + 0.2, OUT - 0.2, 2))
            if b - a < 1.0:
                b = min(OUT - 0.2, a + 1.6)
            xs = np.linspace(a, b, 7)
            _bar(I, np.stack([xs, y + rng.normal(0, 0.05, 7), Z + z - 0.03 - 0.10 * j * rng.random(7) - 0.02], 1), 0.008, rng)
    # slabs hanging by their bars
    for x, drop_, size, tilt, yaw in ((-1.95, 1.75, (1.55, 1.15, 0.36), 1.15, 0.2), (1.85, 1.25, (1.25, 0.95, 0.34), 0.85, -0.35), (0.75, 2.75, (0.80, 0.62, 0.30), 1.40, 0.6),
                                      (-0.55, 3.55, (0.46, 0.40, 0.26), 0.6, 1.1), (2.75, 2.35, (0.62, 0.50, 0.28), 1.2, 0.9)):
        y = END + float(tear(x, 2)) + 0.16
        c = V(x, y, Z - 0.45 - drop_)
        R = geo.rot_z(yaw) @ geo.rot_x(-tilt)
        _lump(B, T, c, size, rng, CONCRETE * 0.95, R, 0.45)
        for k in range(4):
            q = c + R @ (V(rng.uniform(-0.4, 0.4), 0.42, rng.uniform(-0.3, 0.3)) * size)
            top = V(x + rng.uniform(-0.3, 0.3) * size[0], y - 0.55, Z - 0.52 + rng.uniform(-0.05, 0.30))
            bow_ = V(rng.normal(0, 0.16), rng.uniform(0.05, 0.34), 0)
            _bar(I, [top, top + V(0, 0.45, -0.05), (top + q) / 2 + bow_, q + V(0, 0, 0.10), q - V(0, 0, 0.08)], 0.012, rng)
        for k in range(3):
            a = c + R @ (V(rng.uniform(-0.45, 0.45), -0.45, rng.uniform(-0.3, 0.3)) * size)
            _bar(I, [a, a + V(rng.normal(0, 0.10), rng.normal(0, 0.1), -0.25), a + V(rng.normal(0, 0.3), rng.normal(0, 0.3), -0.62)], 0.011, rng)
        tips.append(c - V(0, 0, 0.35 * size[1] + 0.35))
    for k in range(60):                                                   # crumbs clinging along the break
        x = rng.uniform(-OUT, OUT)
        s = rng.uniform(0.05, 0.22)
        _lump(B, T, (x, END + float(tear(x, 2)) - 0.30 + rng.uniform(-0.25, 0.10), Z - rng.uniform(0.18, 0.66)), (s * 1.5, s, s), rng, CONCRETE, geo.rot_z(rng.uniform(0, 3)) @ geo.rot_x(rng.uniform(0, 3)), 0.8)
    for k in range(46):                                                   # and lying on the road
        x = rng.choice((-1, 1)) * rng.uniform(0.75, HALF - 0.1)
        y = END - rng.gamma(1.5, 1.5) - 0.1
        if y > END + float(tear(x, 1)) - 0.15:
            continue
        s = rng.uniform(0.02, 0.11)
        _lump(B, T, (x, y, Z + float(_surface_z(np.array(x), np.array(y))) + s * 0.25), (s * 1.4, s, s * 0.8), rng, CONCRETE * 0.8, geo.rot_z(rng.uniform(0, 3)), 0.6)
    # a snapped water main under the kerb, still running
    y = END + float(tear(-2.72, 2)) + 0.35
    p = [(-2.72, END - 9.0, Z - 0.84), (-2.72, y - 1.2, Z - 0.84), (-2.70, y - 0.5, Z - 0.86), (-2.66, y + 0.25, Z - 0.97)]
    a = geo.catmull(p, 90)
    v, q, tr = geo.tube(a, 0.115, 20, caps=False)
    I.add(v, q, tr, color=(0.05, 0.055, 0.055))
    v, q, tr = geo.tube(a, 0.098, 20, caps=False)
    I.add(v, q[:, ::-1], tr, color=(0.02, 0.02, 0.02))
    tips.append(a[-1] - V(0, 0, 0.09))
    o = B.object('via_broken', concrete(), root, smooth=False)
    geo.set_attr(o.data, 'torn', np.concatenate(T), 'FLOAT')
    I.object('via_bars', iron(), root)
    return tips


def _parapet(root):
    """Precast posts and beams with stone copings, mostly gone. What is left on the camera's side stays low."""
    rng = np.random.default_rng(66)
    B, T, I = Builder(), [], Builder()

    def piece(c, size, rot=None, color=CONCRETE, torn=0.0):
        n = B.n
        block(B, c, size, np.asarray(color) * rng.uniform(0.72, 1.2), rot, 0.028)
        T.append(np.full(B.n - n, torn))

    for sx in (-1, 1):
        x = sx * (OUT - 0.13)
        base = Z + 0.12
        for y in np.arange(START + 0.8, END + 0.4, 1.9):
            far = sx < 0
            near_end = smoothstep(-13.0, -1.0, y - END)
            if y > END + float(tear(x, 2)) - 0.35:
                continue
            state = rng.random() + 0.40 * near_end + (0.18 if far else 0.62)
            whole = 0.80
            lean = geo.rot_y(rng.normal(0, 0.05) + sx * 0.10 * near_end) @ geo.rot_x(rng.normal(0, 0.03))
            h = whole if state < 0.82 else rng.uniform(0.10, 0.46)
            if h < 0.13:
                continue
            c = V(x + rng.normal(0, 0.015), y, base)
            piece(c + lean @ V(0, 0, h / 2), (0.24, 0.26, h), lean)
            if h < whole:
                _lump(B, T, c + lean @ V(0, 0, h), (0.23, 0.25, 0.16), rng, CONCRETE, lean, 0.9)
                for k in range(rng.integers(2, 5)):                       # its four bars, bent over
                    p = c + lean @ V(rng.uniform(-0.08, 0.08), rng.uniform(-0.09, 0.09), h - 0.06)
                    d = V(rng.normal(0, 0.30) + sx * 0.12, rng.normal(0, 0.30), 0)
                    L = rng.uniform(0.12, 0.42)
                    _bar(I, [p, p + V(0, 0, 0.10), p + d * L * 0.5 + V(0, 0, 0.10 + 0.55 * L), p + d * L * 1.7 + V(0, 0, 0.10 + 0.60 * L)], 0.0075, rng, 14)
            if state < 0.82 and rng.random() < (0.72 if far else 0.45):    # beams to the next post
                for z, tall in ((0.24, 0.15), (0.55, 0.15)):
                    if rng.random() < 0.75:
                        droop = rng.choice((0.0, 0.0, 0.13))
                        piece(c + V(0, 0.95, z + 0.06 - 0.95 * droop), (0.13, 1.72, tall), geo.rot_x(-droop) @ geo.rot_y(rng.normal(0, 0.04)))
                if rng.random() < 0.55:
                    piece(c + V(0, 0.95, whole + 0.055), (0.36, 1.86, 0.13), geo.rot_z(rng.normal(0, 0.02)), STONE * 1.15)
        # copings and posts fallen on the deck
        for _ in range(16):
            y = rng.uniform(-100, END - 1.5)
            q = V(sx * rng.uniform(HALF - 0.55, HALF + 0.05), y, Z + 0.10)
            _lump(B, T, q, (rng.uniform(0.2, 0.42), rng.uniform(0.3, 1.1), rng.uniform(0.12, 0.24)), rng, STONE, geo.rot_z(rng.normal(0, 0.7)) @ geo.rot_x(rng.normal(0, 0.12)), 0.35)
    o = B.object('via_parapet', concrete(), root, smooth=False)
    geo.set_attr(o.data, 'torn', np.concatenate(T), 'FLOAT')
    # the iron rail bolted on afterwards, leaning out over the water
    for sx in (-1, 1):
        x = sx * (OUT + 0.02)
        ys = np.arange(-118.0, END - 0.2, 2.35)
        out = 0.06 + 0.22 * geo.noise(np.stack([ys * 0.35, ys * 0 + sx], -1), 1.0, 71) + 0.55 * smoothstep(-9.0, 0.0, ys - END) * (0.6 if sx > 0 else 1.0)
        tops = []
        for y, a in zip(ys, out):
            gone = rng.random() < (0.16 if sx < 0 else 0.50)
            h = 1.12 * (0.45 if gone and sx > 0 else 1.0)
            p0 = V(x, y, Z - 0.05)
            p1 = p0 + V(sx * a * h, rng.normal(0, 0.05), h)
            tops.append((p0, p1, gone))
            if gone and rng.random() < 0.5:
                continue
            v, q, tr = geo.tube(np.array([p0, (p0 + p1) / 2 + V(sx * -0.015, 0, 0), p1]), 0.026, 10, up=(0, 1, 0))
            I.add(v, q, tr, color=(0.060, 0.072, 0.068))
            block(I, p0 + V(sx * 0.0, 0, -0.03), (0.05, 0.16, 0.20), (0.05, 0.055, 0.05), c=0.006)
        for f in ((0.36, 0.66, 0.97) if sx < 0 else (0.36, 0.66)):
            for (a0, a1, g0), (b0, b1, g1) in zip(tops, tops[1:]):
                if g0 or g1:
                    if rng.random() < 0.55 and not g0:                    # a rail torn off at the far bolt, drooping
                        p = a0 + (a1 - a0) * f
                        L = rng.uniform(0.7, 1.7)
                        _bar(I, [p, p + V(sx * 0.03, 0.35 * L, -0.03), p + V(sx * 0.16, 0.7 * L, -0.24 * L), p + V(sx * 0.34, 0.95 * L, -0.62 * L)], 0.020, rng, 24)
                    continue
                p, q = a0 + (a1 - a0) * f, b0 + (b1 - b0) * f
                sag = rng.uniform(0.0, 0.05) + (0.16 if rng.random() < 0.12 else 0)
                v, qd, tr = geo.tube(np.array([p, (p + q) / 2 - V(-sx * sag * 0.5, 0, sag), q]), 0.020, 9)
                I.add(v, qd, tr, color=(0.060, 0.072, 0.068))
    # the last stretch by the break hangs down the face of the slab
    p = V(-OUT - 0.10, END - 1.2, Z + 0.55)
    for dz, L in ((0.0, 3.2), (-0.36, 2.5)):
        s = p + V(0, 0, dz)
        _bar(I, [s, s + V(-0.10, 0.9, -0.05), s + V(-0.18, 1.75, -0.75), s + V(-0.12, 1.95, -0.75 - L * 0.55), s + V(0.05, 1.85, -0.75 - L)], 0.020, rng, 60)
    I.object('via_rail', iron(), root)


def _lamps(root):
    """Old cast lamp posts, on the far kerb: one stands, dark; the rest snapped or bowed over the drop."""
    rng = np.random.default_rng(13)
    I = Builder()
    from .island import revolve

    def post(y, bend, cut, twist):
        x = -(OUT - 0.42)
        n = 60
        s = np.linspace(0, 5.6, n)
        lean = bend * smoothstep(0.25, 5.6, s) ** 1.6
        path = np.stack([x - np.cumsum(np.sin(lean)) * (s[1]), y + twist * lean ** 2, Z + 0.1 + np.cumsum(np.cos(lean)) * s[1]], 1)
        r = np.interp(s, (0, 0.10, 0.12, 0.55, 0.62, 0.70, 1.1, 3.6, 3.66, 3.76, 5.6), (0.19, 0.19, 0.145, 0.135, 0.15, 0.085, 0.075, 0.058, 0.080, 0.056, 0.040))
        k = np.searchsorted(s, cut) if cut else n
        v, q, tr = geo.tube(path[:k], r[:k] * (1 + 0.0), 18, up=(0, 1, 0))
        I.add(v, q, tr, color=(0.030, 0.040, 0.036))
        if cut:                                                           # a jagged top, and the wire out of it
            top = path[k - 1]
            for j in range(7):
                a = TAU * j / 7
                w = V(math.cos(a), math.sin(a), 0) * r[k - 1]
                h = rng.uniform(0.04, 0.22)
                I.add(np.array([top + w * 1.0, top + geo.rot_z(0.75) @ w, top + w * 0.9 + (0, 0, h)]), None, [(0, 1, 2), (2, 1, 0)], color=(0.05, 0.03, 0.02))
            _bar(I, [top - V(0, 0, 0.2), top + V(0.05, 0.04, 0.2), top + V(0.16, 0.16, 0.12), top + V(0.22, 0.20, -0.35)], 0.006, rng, 24)
            return
        top, d = path[-1], norm(path[-1] - path[-3])
        side = V(1.0, 0, 0) - d * d[0]
        side = norm(side)
        arm = geo.catmull([top - d * 0.5, top - d * 0.1 + side * 0.22, top + d * 0.10 + side * 0.55, top - d * 0.06 + side * 0.86], 24)
        v, q, tr = geo.tube(arm, 0.026, 10, up=(0, 1, 0))
        I.add(v, q, tr, color=(0.030, 0.040, 0.036))
        head = arm[-1] - d * 0.10
        f = np.linspace(0, 1, 9)
        for r0, r1, a0, a1 in ((0.05, 0.27, 0.05, -0.10), (0.27, 0.23, -0.10, -0.13), (0.11, 0.09, -0.12, -0.34)):
            ring = np.linspace(0, TAU, 24, endpoint=False)
            e1 = side
            e2 = np.cross(d, side)
            rr, zz = r0 + (r1 - r0) * f, a0 + (a1 - a0) * f
            v = np.stack([head + d * z_ + (e1 * np.cos(ring)[:, None] + e2 * np.sin(ring)[:, None]) * r_ for r_, z_ in zip(rr, zz)])
            I.add(v.reshape(-1, 3), geo.grid_faces(9, 24, wrap_v=True), color=(0.040, 0.046, 0.042))

    for y, bend, cut, twist in ((-152.0, 0.05, 0, 0), (-131.0, 0.2, 2.6, 0), (-110.0, 0.12, 0, 0.1), (-93.0, 0.10, 1.35, 0), (-76.5, 0.75, 0, 0.9), (-64.2, 1.35, 0, 0.6)):
        post(y, bend, cut, twist)
    # one that came down along the kerb
    y0 = -86.0
    s = np.linspace(0, 1, 40)
    p = np.stack([-2.15 + 0.35 * s, y0 + 4.2 * s, Z + 0.10 - 0.03 * np.sin(s * 3)], 1)
    v, q, tr = geo.tube(p, np.interp(s, (0, 0.55, 0.57, 0.6, 1), (0.078, 0.062, 0.085, 0.060, 0.042)), 16)
    I.add(v, q, tr, color=(0.030, 0.040, 0.036))
    I.object('via_lamps', iron(), root)


def _barrier(root):
    """ROAD CLOSED, once: trestles and planks somebody has already ridden through. The gap is where the wheels go."""
    rng = np.random.default_rng(71)
    P, I = Builder(), Builder()
    y0 = END - 5.6
    red, white = V(0.200, 0.018, 0.012), V(0.340, 0.330, 0.290)

    def plank(a, b, wide, thick, tilt, snap=False):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = norm(b - a)
        side = norm(np.cross(d, V(0, 0, 1)))
        up = np.cross(side, d)
        side, up = side * math.cos(tilt) + up * math.sin(tilt), up * math.cos(tilt) - side * math.sin(tilt)
        L = np.linalg.norm(b - a)
        n = max(8, int(L / 0.05))
        s = np.linspace(0, 1, n)
        w = np.linspace(-0.5, 0.5, 7)
        rows = []
        for off in (0.5, -0.5):
            g = np.zeros((n, 7, 3))
            for j, q in enumerate(w):
                e = s * L
                if snap:
                    e = np.minimum(e, L - rng.uniform(0.0, 0.34))
                g[:, j] = a + d * e[:, None] + up * (q * wide) + side * (off * thick)
            rows.append(g)
        band = (np.floor((s * L + 0.2) / 0.34) % 2 > 0)[:, None, None]
        c = np.where(band, red, white) * np.ones((n, 7, 1))
        f, k = rows
        P.add(f.reshape(-1, 3), geo.grid_faces(n, 7), color=c.reshape(-1, 3))
        P.add(k.reshape(-1, 3), geo.grid_faces(n, 7, flip=True), color=c.reshape(-1, 3))
        for j in (0, 6):
            e = np.stack([f[:, j], k[:, j]], 1)
            P.add(e.reshape(-1, 3), geo.grid_faces(n, 2, flip=j == 0), color=np.tile(V(0.06, 0.05, 0.04), (2 * n, 1)))
        for i in (0, n - 1):
            e = np.stack([f[i], k[i]], 0)
            P.add(e.reshape(-1, 3), geo.grid_faces(2, 7, flip=i == 0), color=np.tile(V(0.10, 0.085, 0.06), (14, 1)))

    for sx in (-1, 1):                                                     # two trestles, one of them down
        x = sx * 1.95
        if sx < 0:
            for dy in (-0.32, 0.32):
                for dx in (-0.45, 0.45):
                    plank((x + dx, y0 + dy, Z), (x + dx * 0.95, y0, Z + 1.05), 0.09, 0.045, 0.0)
            plank((x - 0.75, y0 - 0.04, Z + 0.98), (x + 1.10, y0 + 0.10, Z + 0.80), 0.20, 0.028, 0.06, True)
            plank((x - 0.75, y0 - 0.05, Z + 0.62), (x + 0.72, y0 - 0.02, Z + 0.60), 0.20, 0.028, 0.0, True)
            plank((x - 0.4, y0 + 0.4, Z + 0.05), (x + 0.95, y0 + 1.7, Z + 0.09), 0.20, 0.028, 1.45, True)
        else:
            plank((x - 0.6, y0 + 0.5, Z + 0.06), (x + 0.45, y0 + 1.0, Z + 0.12), 0.09, 0.045, 1.2)
            plank((x - 0.5, y0 + 0.9, Z + 0.08), (x + 0.42, y0 + 0.2, Z + 0.32), 0.09, 0.045, 0.5)
            plank((x - 0.95, y0 + 0.1, Z + 0.05), (x + 0.5, y0 + 1.25, Z + 0.06), 0.20, 0.028, 1.50, True)
            plank((x - 0.2, y0 - 1.1, Z + 0.05), (x + 0.6, y0 - 0.2, Z + 0.42), 0.20, 0.028, 0.9, True)
    # a round sign, buckled, on the left
    c = V(-2.05, y0 + 0.10, Z + 1.28)
    n1 = norm(V(0.10, -1.0, 0.22))
    e1 = norm(np.cross(n1, V(0, 0, 1)))
    e2 = np.cross(e1, n1)
    r, a = np.meshgrid(np.linspace(0, 0.30, 14), np.linspace(0, TAU, 60), indexing='ij')
    dent = 0.09 * np.exp(-((r * np.cos(a) - 0.15) ** 2 + (r * np.sin(a) + 0.10) ** 2) / 0.02) + 0.05 * (r * np.cos(a - 0.6) / 0.3) ** 2
    v = c + e1 * (r * np.cos(a))[..., None] + e2 * (r * np.sin(a))[..., None] - n1 * dent[..., None]
    col = np.where((r > 0.215)[..., None], red, white)
    P.add(v.reshape(-1, 3), geo.grid_faces(14, 60), color=col.reshape(-1, 3))
    rod(I, (-2.05, y0 + 0.14, Z), (-2.05, y0 + 0.13, Z + 1.5), 0.024, (0.06, 0.06, 0.055), 10)
    P.object('via_barrier', board(), root, smooth=False)
    # a chain that ran across, broken in the middle
    for a, b in (((-2.95, y0 - 0.6, Z + 0.62), (-0.75, y0 + 1.3, Z + 0.03)), ((2.95, y0 - 0.6, Z + 0.62), (1.10, y0 + 0.7, Z + 0.03))):
        a, b = V(*a), V(*b)
        s = np.linspace(0, 1, 46)[:, None]
        p = a + (b - a) * s
        p[:, 2] = np.maximum(a[2] + (b[2] - a[2]) * np.minimum(1, s[:, 0] * 1.9) ** 0.7, Z + 0.025)
        for i in range(45):
            d = norm(p[i + 1] - p[i])
            u = norm(np.cross(d, V(0.2, 0.1, 1.0)))
            w = np.cross(d, u)
            if i % 2:
                u = w
            th = np.linspace(0, TAU, 13)
            ring = (p[i] + p[i + 1]) / 2 + d * (0.036 * np.cos(th))[:, None] + u * (0.020 * np.sin(th))[:, None]
            v, q, tr = geo.tube(ring, 0.0062, 6, caps=False, up=(0.3, 0.5, 0.8))
            I.add(v, q, color=(0.05, 0.03, 0.02))
    I.object('via_barrier_iron', iron(), root)


def _pier(B, T, S, y, rng, broken=0.0):
    """One pier: a battered shaft of big stones with cutwaters, a concrete head on it."""
    top = Z - DECK - 0.55
    z = SEA - 4.0
    k = 0
    cap = top - 1.25
    while z < cap:
        h = rng.choice((0.46, 0.58, 0.66, 0.74, 0.86)) * rng.uniform(0.94, 1.06)
        h = min(h, cap - z)
        f = (z - SEA) / (cap - SEA)
        hx, hy = 2.75 - 0.55 * f + 1.1 * max(0.0, -f * 4 + 0.12), 1.45 - 0.42 * f
        # stones round the course: long faces, then the pointed ends
        ring = [(-hx, -hy), (hx, -hy), (hx + 0.95 - 0.35 * f, 0.0), (hx, hy), (-hx, hy), (-hx - 0.95 + 0.35 * f, 0.0)]
        for i in range(6):
            a, b = V(*ring[i], 0), V(*ring[(i + 1) % 6], 0)
            L = np.linalg.norm(b - a)
            d = (b - a) / L
            n = V(d[1], -d[0], 0)
            m = max(1, int(round(L / 1.20)))
            cuts = (np.arange(m + 1) + (0.5 if k % 2 else 0.0) + rng.uniform(-0.24, 0.24, m + 1)) / m
            cuts = np.unique(np.clip(np.r_[0, cuts, 1], 0, 1))
            for u0, u1 in zip(cuts, cuts[1:]):
                w = (u1 - u0) * L
                if w < 0.12 or (rng.random() < 0.02 + broken):
                    continue
                c = a + d * ((u0 + u1) / 2 * L) - n * (0.30 + rng.normal(0, 0.028)) + V(0, y, z + h / 2)
                rot = np.stack([d, -n, (0, 0, 1.0)], 1) @ geo.rot_z(rng.normal(0, 0.012))
                block(S, c, (w - 0.016, 0.62, h - 0.016), STONE * rng.uniform(0.66, 1.34) * (1 + rng.normal(0, 0.018, 3)), rot, 0.026 * rng.uniform(0.7, 2.2))
        # the mortar, a finger's depth behind the faces
        g = np.array([(a * 0.984 + (0, 0)) for a in np.array(ring) - np.sign(ring) * 0.030]) + (0, y)
        lo, hi = np.c_[g, np.full(6, z - 0.01)], np.c_[g, np.full(6, z + h + 0.01)]
        S.add(np.vstack([lo, hi]), [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], color=STONE * 0.62)
        z += h
        k += 1
    v, q = geo.box((0, y, (SEA - 4 + cap) / 2), (4.2, 1.5, cap - SEA + 4))
    S.add(v, q, color=V(0.02, 0.019, 0.017))
    for (cx, cy, cz), size in (((0, y, cap + 0.22), (6.6, 2.9, 0.44)), ((0, y, cap + 0.80), (5.9, 2.2, 0.72)), ((-1.9, y, top + 0.05), (0.7, 1.3, 0.20)), ((1.9, y, top + 0.05), (0.7, 1.3, 0.20))):
        n = B.n
        block(B, (cx, cy, cz), size, CONCRETE * rng.uniform(0.8, 1.1), None, 0.07)
        T.append(np.zeros(B.n - n))


def _piers(root):
    rng = np.random.default_rng(29)
    B, T, S = Builder(), [], Builder()
    ys = [FIRST - SPAN * k for k in range(8)]
    for y in ys:
        _pier(B, T, S, y, rng)
    # shallow relieving arches between the piers, one ring of voussoirs a side, some of it fallen
    for y in ys[:-1]:
        c = V(0, y - SPAN / 2, 0)
        R = SPAN / 2 - 0.9
        for sx in (-1, 1):
            n = 27
            for k in range(n):
                a = math.pi * (k + 0.5) / n
                if rng.random() < 0.10:
                    continue
                p = c + V(sx * 2.35, R * math.cos(a), Z - DECK - 0.55 - 5.4 + 5.0 * math.sin(a))
                d = norm(V(0, -R * math.sin(a), 5.0 * math.cos(a)))
                rot = np.stack([(1.0, 0, 0), d, np.cross((1.0, 0, 0), d)], 1)
                block(S, p, (0.62, 0.99, 0.62), STONE * rng.uniform(0.65, 1.3), rot, 0.05)
    # the stump of the next pier, out past the end: the road went on once
    y = FIRST + SPAN
    z, k = SEA - 4.0, 0
    rr = np.random.default_rng(4)
    while z < SEA + 9.5:
        n = 14
        for i in range(n):
            a = TAU * i / n
            hgt = SEA + 4.5 + 4.5 * float(geo.noise(np.array([[math.cos(a) * 1.4 + 5, math.sin(a) * 1.4, 0.0]]), 1.0, 91)[0])
            if z > hgt or rr.random() < 0.05:
                continue
            block(S, (2.7 * math.cos(a), y + 1.5 * math.sin(a), z + 0.35), (1.15, 0.9, 0.68), STONE * rr.uniform(0.6, 1.3), geo.rot_z(a + rr.normal(0, 0.05)), 0.09)
        z += 0.70
    v, q = geo.box((0, y, SEA), (3.6, 1.6, 9.0))
    S.add(v, q, color=V(0.02, 0.019, 0.017))
    # and pieces of the deck lying against it in the surf
    for c, size, rot in (((-4.6, y + 1.0, SEA + 0.4), (5.6, 6.5, 0.7), geo.rot_y(0.55) @ geo.rot_z(0.4)), ((3.8, y - 3.5, SEA - 0.4), (4.2, 5.0, 0.7), geo.rot_x(0.7) @ geo.rot_z(-0.3)),
                         ((1.0, y + 5.5, SEA - 0.2), (3.4, 2.6, 0.7), geo.rot_y(-0.5))):
        _lump(B, T, c, size, rng, CONCRETE, rot, 0.25)
    o = B.object('via_heads', concrete(), root, smooth=False)
    geo.set_attr(o.data, 'torn', np.concatenate(T), 'FLOAT')
    S.object('via_piers', masonry(), root, smooth=False)


def _tufts(root):
    """Dead grass and weed in the gutters and out of the cracks."""
    rng = np.random.default_rng(37)
    n = 16000
    side = rng.choice((-1, 1), n)
    x = side * (HALF - np.abs(rng.normal(0, 0.10, n)) - 0.0)
    y = rng.uniform(-104.0, END - 0.3, n)
    clump = geo.fbm(np.stack([x, y], 1), 1.3, 3, 93)
    keep = clump > 0.52
    x, y = x[keep], y[keep]
    n = len(x)
    ok = y < END + tear(x, 1) - 0.1
    x, y = x[ok], y[ok]
    n = len(x)
    L = rng.uniform(0.05, 0.24, n)
    a = rng.uniform(0, TAU, n)
    f = np.linspace(0, 1, 5)
    lean = rng.uniform(0.3, 1.1, n) * L
    wind = V(0.35, 0.75)
    pts = np.stack([x[:, None] + (np.cos(a) * lean)[:, None] * f ** 1.5 + (wind[0] * L)[:, None] * f ** 2, y[:, None] + (np.sin(a) * lean)[:, None] * f ** 1.5 + (wind[1] * L)[:, None] * f ** 2,
                    Z - 0.01 + L[:, None] * (f - 0.35 * f ** 2)], -1)
    from .grounds import straw
    hc = bpy.data.hair_curves.new('via_weeds')
    hc.add_curves([5] * n)
    hc.position_data.foreach_set('vector', pts.astype(np.float32).ravel())
    r = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    r.data.foreach_set('value', (rng.uniform(0.0012, 0.0030, n)[:, None] * (1 - 0.8 * f)).astype(np.float32).ravel())
    hc.materials.append(straw())
    geo.link(bpy.data.objects.new('via_weeds', hc), parent=root)


# ================================================================ water off the end

class _Drips:
    """Rain running off the break: strings of drops under every low point, thicker from the broken main."""

    def __init__(self, root, tips):
        rng = np.random.default_rng(83)
        tips = np.array(tips, float)
        edge = np.linspace(-OUT + 0.05, OUT - 0.05, 60)
        low = np.stack([edge, END + tear(edge, 2) - 0.55 + rng.normal(0, 0.12, 60), np.full(60, Z - DECK - 0.10)], 1)
        under = np.stack([rng.choice((-1, 1), 150) * (OUT - 0.02), rng.uniform(-96, END - 0.5, 150), np.full(150, Z - DECK)], 1)
        src = np.concatenate([tips, low, under])
        per = np.concatenate([np.full(len(tips), 5), np.full(60, 6), np.full(150, 3)])
        per[len(tips) - 1] = 420                                          # the main
        self.at = np.repeat(src, per, axis=0)
        n = len(self.at)
        main = np.repeat(np.arange(len(src)) == len(tips) - 1, per)
        self.main = main
        self.phase, self.rate = rng.random(n), np.where(main, 1.0 / 1.35, rng.uniform(0.45, 0.8, n))
        self.jit = rng.normal(0, 1, (n, 3)) * np.where(main, 0.045, 0.012)[:, None]
        self.kick = np.where(main[:, None], np.stack([rng.normal(0.05, 0.12, n), rng.normal(1.1, 0.16, n), rng.normal(0, 0.2, n)], 1), 0.0)
        self.size = np.where(main, rng.uniform(0.0025, 0.0085, n), rng.uniform(0.0022, 0.0050, n))
        unit, q = geo.ellipsoid((0, 0, 0), (1, 1, 1), nu=5, nv=6)
        self.unit = unit
        faces = (q[None] + (np.arange(n) * len(unit))[:, None, None]).reshape(-1, 4)
        self.ob = geo.mesh_obj('via_drips', np.zeros((n * len(unit), 3)), faces, mat=drop(), parent=root, rest=False)
        self.ob.visible_shadow = False

    def update(self, t):
        life = 1.0 / self.rate
        age = np.mod(t * self.rate + self.phase, 1.0) * life
        fall = np.maximum(age - np.where(self.main, 0.0, 0.25 * life), 0.0)
        v = 9.0 * fall
        p = self.at + self.jit + self.kick * fall[:, None] + np.array((0.55, 0.35, 0.0)) * (fall ** 2)[:, None]
        p[:, 2] -= 0.5 * 9.0 * fall ** 2
        long = self.size * 1.2 + np.where(self.main, 0.013, 0.0085) * v                                # drawn out by the shutter
        w = p[:, None] + self.unit[None] * np.stack([self.size, self.size, long], 1)[:, None]
        geo.set_verts(self.ob, w.reshape(-1, 3))


def build_viaduct(parent=None, only=None):
    root = geo.empty('viaduct', parent)
    want = lambda k: only is None or k in only
    if want('road'):
        _road(root)
    if want('deck'):
        _slab(root)
    tips = _end(root) if want('end') else [(0.0, END, Z - 1)]
    if want('parapet'):
        _parapet(root)
    if want('lamps'):
        _lamps(root)
    if want('barrier'):
        _barrier(root)
    if want('piers'):
        _piers(root)
    if want('weeds'):
        _tufts(root)
    _p[root.name] = _Drips(root, tips)
    set_viaduct(root, 0.0)
    return root


def set_viaduct(root, t):
    _p[root.name].update(t)
    m = bpy.data.materials.get('via_tarmac')
    if m is not None:
        m.node_tree.nodes['TIME'].outputs[0].default_value = t
