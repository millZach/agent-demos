"""Materials only the birds use, and what years without washing do to a feather's colour."""

import numpy as np

from . import quick as geo
from .geo import V, smoothstep
from .mats import Tree, cached


@cached
def raw_skin():
    """Skin of the whole bird under the feathers, bare face included. Where it has been plucked ('raw' 1) every follicle
    stands up, the red between them is broken and wet, and old crusts lie over it."""
    t = Tree('raw_skin')
    rest = t.attr('rest').outputs['Vector']
    raw = t.attr('raw').outputs['Fac']
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(rest, 55.0, 5, 0.7), 0.3, 0.72, 0.74, 1.14))
    cell = t.voronoi(rest, 175.0, rand=0.55)                                        # follicles, about 6 mm apart
    pimple = t.ramp(cell, 0.10, 0.46, 1.0, 0.0)
    pore = t.ramp(cell, 0.05, 0.13, 1.0, 0.0)
    veins = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(rest, 38.0, 6, 0.62, 1.2), 0.5)), 0.0, 0.022, 1.0, 0.0)
    red = t.mix(t.math('MULTIPLY', veins, 0.45), col, t.vmath('MULTIPLY', col, (0.62, 0.30, 0.42)))
    red = t.mix(t.math('MULTIPLY', pimple, 0.34), red, (0.47, 0.30, 0.225))
    red = t.mix(t.math('MULTIPLY', pore, 0.85), red, (0.055, 0.026, 0.024))
    crust = t.math('MULTIPLY', t.ramp(t.noise(rest, 62.0, 7, 0.72, 0.5), 0.55, 0.62), t.ramp(t.noise(rest, 17.0, 3), 0.42, 0.60))
    red = t.mix(t.math('MULTIPLY', crust, 0.92), red, (0.070, 0.026, 0.014))
    base = t.mix(raw, col, red)
    h = t.math('ADD', t.math('MULTIPLY', pimple, 1.0), t.math('MULTIPLY', crust, 1.6))
    wrinkle = t.noise(rest, 260.0, 4, 0.6)
    n1 = t.bump(wrinkle, 0.0006, 0.6)
    n2 = t.bump(t.math('MULTIPLY', h, raw), 0.0014, 0.85, n1)
    wet = t.math('MULTIPLY', raw, t.ramp(t.noise(rest, 24.0, 4), 0.50, 0.66))
    rough = t.math('ADD', t.math('SUBTRACT', 0.50, t.math('MULTIPLY', wet, 0.24)), t.math('MULTIPLY', t.math('MULTIPLY', crust, raw), 0.35))
    t.surface(t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.45, Normal=n2, Coat_Weight=t.math('MULTIPLY', wet, 0.4),
                           Coat_Roughness=0.22, Subsurface_Weight=0.30, Subsurface_Scale=0.006, Subsurface_Radius=(1.0, 0.32, 0.18)))
    return t.m


@cached
def gauze():
    """Bandage long unchanged: open weave, grey with handling. 'col' carries what has come through it."""
    t = Tree('gauze')
    uv = t.attr('cloth_uv').outputs['Vector']
    rest = t.attr('rest').outputs['Vector']
    sep = t.n('SeparateXYZ', None, Vector=uv)
    wob = t.math('MULTIPLY', t.noise(uv, 130.0, 3), 5.0)
    wx = t.math('ABSOLUTE', t.math('SINE', t.math('ADD', t.math('MULTIPLY', sep.outputs['X'], 2400.0), wob)))
    wy = t.math('ABSOLUTE', t.math('SINE', t.math('ADD', t.math('MULTIPLY', sep.outputs['Y'], 2400.0), wob)))
    thread = t.math('MAXIMUM', wx, wy)
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(thread, 0.45, 0.95, 0.50, 1.10))
    base = t.mix(t.ramp(t.noise(rest, 60.0, 6, 0.7), 0.46, 0.70), base, t.vmath('MULTIPLY', base, (0.60, 0.50, 0.36)))
    t.surface(t.principled(Base_Color=base, Roughness=0.93, Specular_IOR_Level=0.15, Sheen_Weight=0.25,
                           Normal=t.bump(t.math('ADD', thread, t.math('MULTIPLY', t.noise(uv, 240.0, 3), 0.8)), 0.0006, 0.8)))
    return t.m


def ward_cloth(name, number=None, stripe=(0.105, 0.120, 0.145), ground=(0.300, 0.275, 0.225), wool=False, at=(0.0, 0.0), size=1.0):
    """What the ward puts on them: ticking smock or blanket, boiled thin, never clean. number: an image of digits (orderly.stencil),
    laid at cloth position `at`. 'cloth_uv' metres, 'edge' metres from the nearest edge."""
    t = Tree(name)
    uv = t.attr('cloth_uv').outputs['Vector']
    edge = t.attr('edge').outputs['Fac']
    sep = t.n('SeparateXYZ', None, Vector=uv)
    warp = t.math('ADD', sep.outputs['X'], t.math('MULTIPLY', t.noise(uv, 7.0, 3), 0.010))
    if wool:
        band = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', sep.outputs['Y'], 0.42)), 0.020, 0.024, 1.0, 0.0)
    else:
        band = t.ramp(t.math('ABSOLUTE', t.math('SINE', t.math('MULTIPLY', warp, 210.0))), 0.80, 0.90)
        pair = t.ramp(t.math('ABSOLUTE', t.math('SINE', t.math('ADD', t.math('MULTIPLY', warp, 210.0), 0.62))), 0.985, 0.995)
        band = t.math('MAXIMUM', band, pair)
    faded = t.ramp(t.noise(uv, 11.0, 6, 0.7), 0.30, 0.72, 0.30, 0.95)
    slub = t.math('ADD', t.noise(t.vmath('MULTIPLY', uv, (300.0, 22.0, 1.0)), 1.0, 3), t.noise(t.vmath('MULTIPLY', uv, (22.0, 300.0, 1.0)), 1.0, 3))
    base = t.vmath('MULTIPLY', t.mix(t.math('MULTIPLY', band, faded), ground, stripe), t.ramp(slub, 0.72, 1.30, 0.74, 1.16))
    if number is not None:
        k = 2560.0 / size
        place = t.vmath('ADD', t.vmath('MULTIPLY', t.vmath('SUBTRACT', uv, (*at, 0.0)), (k / 1536.0, -k / 768.0, 0.0)), (0.5, 0.5, 0.0))
        tex = t.n('TexImage', {'extension': 'CLIP', 'interpolation': 'Cubic'}, Vector=place)
        tex.image = number
        gone = t.ramp(t.noise(uv, 120.0, 6, 0.75), 0.34, 0.50)
        base = t.mix(t.math('MULTIPLY', t.math('MULTIPLY', tex.outputs['Color'], gone), 0.86), base, (0.016, 0.014, 0.016))
    # years of it: tide marks inside tide marks, piss at the hem, food down the front, rust, mould
    for scale, mid, tone, much in ((4.0, 0.55, (0.115, 0.074, 0.032), 0.70), (7.5, 0.58, (0.150, 0.092, 0.040), 0.62), (12.0, 0.60, (0.090, 0.060, 0.034), 0.55)):
        q = t.noise(t.vmath('ADD', uv, (scale, scale * 0.3, 0.0)), scale, 6, 0.62, 0.5)
        ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', q, mid)), 0.0, 0.012, 1.0, 0.0)
        inside = t.ramp(q, mid, mid + 0.03)
        base = t.mix(t.math('MULTIPLY', t.math('MAXIMUM', ring, t.math('MULTIPLY', inside, 0.55)), much), base, tone)
    hem = t.math('MULTIPLY', t.ramp(edge, 0.0, 0.13, 1.0, 0.0), t.ramp(t.noise(uv, 9.0, 6, 0.7, 0.4), 0.34, 0.62))
    base = t.mix(t.math('MULTIPLY', hem, 0.85), base, (0.060, 0.042, 0.024))
    mould = t.math('MULTIPLY', t.ramp(t.voronoi(t.vmath('ADD', uv, (3.0, 1.0, 0.0)), 150.0), 0.12, 0.26, 1.0, 0.0), t.ramp(t.noise(uv, 8.0, 4), 0.55, 0.66))
    base = t.mix(t.math('MULTIPLY', mould, 0.8), base, (0.026, 0.030, 0.022))
    blood = t.ramp(t.noise(uv, 15.0, 8, 0.70, 0.6), 0.605, 0.630)
    base = t.mix(t.math('MULTIPLY', blood, 0.88), base, (0.060, 0.018, 0.010))
    h = t.math('ADD', slub, t.math('MULTIPLY', t.noise(uv, 420.0, 3), 1.6 if wool else 0.5))
    n1 = t.bump(h, 0.0022 if wool else 0.0010, 0.85)
    n2 = t.bump(t.noise(uv, 40.0, 5, 0.62, 0.8), 0.0050, 0.6, n1)
    p = t.principled(Base_Color=base, Roughness=0.94, Specular_IOR_Level=0.14, Sheen_Weight=0.35 if wool else 0.12, Sheen_Roughness=0.5, Normal=n2)
    # frayed at the edge, and worn through here and there
    fray = t.math('SUBTRACT', edge, t.math('MULTIPLY', t.ramp(t.noise(t.vmath('MULTIPLY', uv, (190.0, 190.0, 1.0)), 1.0, 5, 0.75), 0.35, 0.75), 0.013))
    hole = t.ramp(t.noise(uv, 19.0, 6, 0.72, 0.4), 0.700, 0.712, 1.0, 0.0)
    alpha = t.math('MULTIPLY', t.ramp(fray, -0.0002, 0.0002), hole)
    cut = t.n('MixShader')
    t.set(cut, '0', alpha)
    t.set(cut, '1', t.n('BsdfTransparent').outputs[0])
    t.set(cut, '2', p)
    t.surface(cut)
    return t.m


def raw_colour(pts, seed, bruise=0.3):
    """Plucked skin: pink where it still heals, red where it is worried at, grey-violet bruises and yellowing at the rim."""
    col = np.tile(V(0.415, 0.240, 0.188), (len(pts), 1))
    red = smoothstep(0.42, 0.66, geo.fbm(pts, 42.0, 4, seed + 1))[:, None]
    col = col * (1 - 0.75 * red) + V(0.285, 0.080, 0.060) * 0.75 * red
    dark = smoothstep(0.62, 0.80, geo.fbm(pts, 60.0, 4, seed + 2))[:, None]
    col = col * (1 - 0.8 * dark) + V(0.155, 0.032, 0.022) * 0.8 * dark
    blue = smoothstep(0.52, 0.76, geo.fbm(pts, 20.0, 3, seed + 3))[:, None] * bruise
    col = col * (1 - blue) + V(0.165, 0.115, 0.135) * blue
    return col


def soil(pts, col, bl, filth, seed, tint=(1.0, 1.0, 1.0)):
    """Feather colour after years of it. bl: the points in body space; filth 0..1. Black feathers only get duller."""
    white = smoothstep(0.10, 0.35, col.max(axis=1))[:, None]
    grease = (0.35 + 0.65 * smoothstep(0.30, 0.68, geo.fbm(pts, 7.0, 4, seed)))[:, None] * filth
    out = col * (1 - 0.78 * grease) + col * V(0.62, 0.52, 0.36) * 0.78 * grease
    # what it stands and sits in: belly, vent, tail and thighs
    under = np.maximum(smoothstep(0.01, -0.15, bl[:, 2]), smoothstep(-0.19, -0.30, bl[:, 0]))
    crust = (under * smoothstep(0.36, 0.60, geo.fbm(pts, 16.0, 5, seed + 4) + 0.16 * under))[:, None] * min(1.0, 0.45 + 0.6 * filth)
    out = out * (1 - crust) + V(0.150, 0.098, 0.050) * crust
    mat = smoothstep(0.58, 0.70, geo.fbm(pts, 11.0, 5, seed + 7))[:, None] * 0.85 * filth
    out = out * (1 - mat) + V(0.115, 0.082, 0.052) * mat
    speck = smoothstep(0.66, 0.74, geo.noise(pts, 150.0, seed + 9))[:, None] * 0.55 * filth
    out = out * (1 - speck) + V(0.070, 0.048, 0.030) * speck
    return (out * white + col * (0.75 + 0.25 * (1 - filth)) * (1 - white)) * np.array(tint)
