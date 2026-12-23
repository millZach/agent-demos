"""Decay, shared by the rooms: paint coming off plaster in layers, rust, broken glazed tile, foul standing
water, rotten boards, holes in the lath, and everything that has fallen on the floor.

Where paint stops is decided twice from one number. skin() writes 'peel' (metres-scale, numpy) on the mesh and
uses it for the relief and for where the hanging flakes are rooted; paintwork() adds millimetre noise to the
same number, so the edge you see is crisp at any distance and still sits where the flakes hang.
"""

import math

import numpy as np

from . import geo, mats
from .geo import Builder, V, catmull, norm, smoothstep

RUST = (0.105, 0.040, 0.015)
CREAM = (0.265, 0.232, 0.142)
MOULD = (0.0085, 0.0095, 0.0070)
GORE = (0.0300, 0.0050, 0.0036)


def _pos(t, local=False):
    return t.attr('rest').outputs['Vector'] if local else t.n('NewGeometry').outputs['Position']


def _up(t):
    """1 on something facing the ceiling, 0 on a wall."""
    n = t.n('SeparateXYZ', None, Vector=t.n('NewGeometry').outputs['Normal']).outputs['Z']
    return t.ramp(n, 0.35, 0.85)


# ---------------------------------------------------------------- materials

def _stains(t, pos, base, rough, lime=(0.300, 0.272, 0.205)):
    """What pipes and hands leave. Attributes, both absent (0) unless the builder writes them: 'weep' (0..1, under
    a leak: rust runs with a crust of lime down their middle), 'rub' (0..1, a band greasy bodies have polished).
    Returns colour, roughness and the crust's height."""
    weep, rub = t.attr('weep').outputs['Fac'], t.attr('rub').outputs['Fac']
    # a run feels its way down: it wanders a finger's width, pinches, dries out and starts again
    sway = t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 3.7, 2), 0.5), 0.075),
                  t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 23.0, 3), 0.5), 0.0085))
    pos0, pos = pos, t.vmath('ADD', pos, t.vmath('MULTIPLY', sway, (1.0, 1.0, 0.0)))
    long = t.noise(t.vmath('MULTIPLY', pos, (34.0, 34.0, 1.15)), 1.0, 5, 0.62)
    fine = t.noise(t.vmath('MULTIPLY', pos, (120.0, 120.0, 4.2)), 1.0, 4, 0.62)
    dry = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (15.0, 15.0, 5.0)), 1.0, 5, 0.62), 0.34, 0.62)
    weep = t.math('MULTIPLY', weep, t.math('ADD', 0.62, t.math('MULTIPLY', dry, 0.45)))
    m = t.math('ADD', weep, t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', long, 0.5), 1.10),
                                   t.math('MULTIPLY', t.math('SUBTRACT', fine, 0.5), 0.50)))
    run = t.ramp(m, 0.42, 0.72)
    tone = t.mix(t.ramp(m, 0.55, 0.95), (0.085, 0.036, 0.011), (0.030, 0.013, 0.006))
    base = t.mix(t.math('MULTIPLY', run, 0.86), base, tone)
    knob = t.noise(t.vmath('MULTIPLY', pos, (46.0, 46.0, 15.0)), 1.0, 6, 0.68)
    c = t.math('ADD', t.math('MULTIPLY', weep, 1.0), t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', long, 0.5), 0.75),
                                                            t.math('MULTIPLY', t.math('SUBTRACT', knob, 0.5), 0.95)))
    crust = t.ramp(c, 0.80, 0.93)
    base = t.mix(t.math('MULTIPLY', crust, 0.88), base, t.vmath('MULTIPLY', lime, t.ramp(knob, 0.32, 0.70, 0.45, 1.15)))
    rough = t.math('ADD', rough, t.math('SUBTRACT', t.math('MULTIPLY', crust, 0.45), t.math('MULTIPLY', run, 0.10)))
    smear = t.noise(t.vmath('MULTIPLY', pos0, (2.6, 2.6, 46.0)), 1.0, 5, 0.64)
    g = t.ramp(t.math('ADD', rub, t.math('MULTIPLY', t.math('SUBTRACT', smear, 0.5), 1.0)), 0.38, 0.80)
    base = t.mix(t.math('MULTIPLY', g, 0.74), base, (0.0100, 0.0080, 0.0055))
    rough = t.math('ADD', t.math('MULTIPLY', rough, t.math('SUBTRACT', 1.0, g)),
                   t.math('MULTIPLY', g, t.ramp(smear, 0.35, 0.65, 0.20, 0.36)))
    return base, t.math('MAXIMUM', rough, 0.08), t.math('MULTIPLY', crust, t.math('ADD', 0.35, knob))


@mats.cached
def paintwork(under='brick'):
    """Two coats of old gloss on plaster on brick (or lath). Attributes: col (top coat), peel (0 at the edge of
    the top coat, positive where it has gone), damp (0..1), wuv (metres along and up the wall)."""
    t = mats.Tree('paintwork_' + under)
    pos = _pos(t)
    col = t.attr('col').outputs['Color']
    damp = t.attr('damp').outputs['Fac']
    f1, f2 = t.noise(pos, 24.0, 6, 0.64), t.noise(pos, 150.0, 4, 0.62)
    m = t.math('ADD', t.attr('peel').outputs['Fac'],
               t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', f1, 0.5), 0.085),
                      t.math('MULTIPLY', t.math('SUBTRACT', f2, 0.5), 0.020)))
    # small chips knocked out all over
    chip = t.ramp(t.noise(pos, 33.0, 5, 0.66), 0.655, 0.663)
    chip = t.math('MULTIPLY', chip, t.ramp(t.noise(pos, 2.7, 4), 0.42, 0.56))
    gone = t.math('MAXIMUM', t.ramp(m, -0.002, 0.001), chip)
    m2 = t.math('ADD', m, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 10.0, 5, 0.6), 0.5), 0.15))
    gone2 = t.math('MULTIPLY', t.ramp(m2, 0.036, 0.040), gone)
    gone3 = t.ramp(m, 0.134, 0.139)
    # crazing of the paint: a coarse net and a fine one, only in places
    warped = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 15.0, 3), (0.06, 0.06, 0.06)))
    net = t.ramp(t.voronoi(warped, 13.0, 'DISTANCE_TO_EDGE'), 0.0, 0.020, 1.0, 0.0)
    net = t.math('MULTIPLY', net, t.ramp(t.noise(pos, 1.9, 4), 0.47, 0.60))
    fine = t.ramp(t.voronoi(warped, 62.0, 'DISTANCE_TO_EDGE'), 0.0, 0.055, 1.0, 0.0)
    fine = t.math('MULTIPLY', fine, t.ramp(t.noise(pos, 2.6, 4), 0.50, 0.62))
    crack = t.math('MULTIPLY', t.math('MAXIMUM', net, t.math('MULTIPLY', fine, 0.7)), t.math('SUBTRACT', 1.0, gone))
    # long structural cracks go through everything
    far = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 4.0, 6, 0.6), (0.34, 0.34, 0.34)))
    long = t.ramp(t.voronoi(far, 0.85, 'DISTANCE_TO_EDGE'), 0.0, 0.0042, 1.0, 0.0)

    top = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 3.4, 7, 0.66), 0.30, 0.70, 0.62, 1.22))
    top = t.mix(t.math('MULTIPLY', t.ramp(t.noise(pos, 0.9, 6, 0.6), 0.45, 0.66), 0.55), top, (0.120, 0.105, 0.048))
    lip = t.math('MULTIPLY', t.ramp(m, -0.013, -0.001), t.math('SUBTRACT', 1.0, gone))
    top = t.mix(t.math('MULTIPLY', lip, 0.45), top, t.vmath('MULTIPLY', col, (1.9, 1.85, 1.75)))
    mid = t.vmath('MULTIPLY', CREAM, t.ramp(t.noise(pos, 18.0, 6, 0.68), 0.28, 0.72, 0.55, 1.25))
    bare = t.vmath('MULTIPLY', (0.225, 0.200, 0.155), t.ramp(t.noise(pos, 60.0, 6, 0.7), 0.28, 0.72, 0.62, 1.28))
    bare = t.mix(t.ramp(t.noise(pos, 2.4, 7, 0.68), 0.46, 0.64), bare, (0.105, 0.072, 0.036))
    wuv = t.attr('wuv').outputs['Vector']
    if under == 'brick':
        b = t.n('TexBrick', None, Vector=wuv, Color1=(0.135, 0.046, 0.026, 1), Color2=(0.070, 0.030, 0.021, 1),
                Mortar=(0.125, 0.112, 0.090, 1), Scale=1.0, Mortar_Size=0.0065, Mortar_Smooth=0.35, Brick_Width=0.226,
                Row_Height=0.076)
        core = t.vmath('MULTIPLY', b.outputs[0], t.ramp(t.noise(pos, 42.0, 5, 0.7), 0.28, 0.72, 0.42, 1.35))
        dent = t.math('MULTIPLY', b.outputs[1], -0.9)
    else:
        v = t.n('SeparateXYZ', None, Vector=wuv).outputs['Y']
        saw = t.math('FRACT', t.math('MULTIPLY', v, 28.0))
        gap = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', saw, 0.5)), 0.36, 0.42)
        core = t.vmath('MULTIPLY', (0.135, 0.092, 0.052),
                       t.ramp(t.noise(t.vmath('MULTIPLY', pos, (60.0, 3.0, 60.0)), 1.0, 5, 0.65), 0.28, 0.72, 0.4, 1.4))
        core = t.mix(gap, core, (0.006, 0.005, 0.004))
        dent = t.math('MULTIPLY', gap, -1.6)
    base = t.mix(gone, top, mid)
    base = t.mix(gone2, base, bare)
    base = t.mix(gone3, base, core)
    # shadow and dirt in the lee of every edge
    lee = t.math('MULTIPLY', t.ramp(m, 0.0, 0.016, 1.0, 0.0), gone)
    lee = t.math('MAXIMUM', lee, t.math('MULTIPLY', t.ramp(m, 0.139, 0.158, 1.0, 0.0), gone3))
    base = t.vmath('MULTIPLY', base, t.ramp(lee, 0.0, 1.0, 1.0, 0.34))
    base = t.mix(t.math('MULTIPLY', t.math('MAXIMUM', crack, long), 0.90), base, (0.010, 0.008, 0.005))
    # water: tide lines, brown inside them, long runs down the wall
    tide = t.math('ADD', t.noise(pos, 0.95, 7, 0.60, 0.35), t.math('MULTIPLY', damp, 0.10))
    inside = t.ramp(tide, 0.545, 0.575)
    ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', tide, 0.552)), 0.0, 0.0065, 1.0, 0.0)
    ring = t.math('MAXIMUM', ring, t.math('MULTIPLY', t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', tide, 0.590)),
                                                          0.0, 0.004, 1.0, 0.0), 0.7))
    base = t.mix(t.math('MULTIPLY', inside, 0.55), base, t.vmath('MULTIPLY', base, (0.52, 0.36, 0.20)))
    base = t.mix(t.math('MULTIPLY', ring, 0.62), base, (0.050, 0.030, 0.011))
    run = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (19.0, 19.0, 0.62)), 1.0, 6, 0.62), 0.52, 0.66)
    run = t.math('MULTIPLY', run, t.ramp(t.noise(pos, 1.3, 4), 0.40, 0.62))
    base = t.mix(t.math('MULTIPLY', run, 0.80), base, (0.022, 0.015, 0.0070))
    # black mould, in colonies, where it is damp
    colony = t.math('ADD', t.noise(pos, 2.1, 8, 0.72), t.math('MULTIPLY', damp, 0.24))
    dots = t.ramp(t.math('ADD', t.noise(pos, 58.0, 5, 0.72), t.math('MULTIPLY', t.ramp(colony, 0.60, 0.82), 0.20)),
                  0.58, 0.66)
    mould = t.math('MULTIPLY', dots, t.ramp(colony, 0.585, 0.68))
    base = t.mix(t.math('MULTIPLY', mould, 0.93), base, MOULD)
    wet = t.math('MAXIMUM', t.math('MULTIPLY', run, 0.8), t.math('MULTIPLY', damp, inside))
    rough = t.ramp(t.noise(pos, 7.0, 5), 0.32, 0.68, 0.34, 0.62)
    rough = t.math('ADD', t.math('MULTIPLY', rough, t.math('SUBTRACT', 1.0, gone)), t.math('MULTIPLY', gone, 0.90))
    rough = t.math('MAXIMUM', t.math('SUBTRACT', rough, t.math('MULTIPLY', wet, 0.38)), 0.16)
    h = t.math('ADD', t.math('MULTIPLY', gone, -0.42), t.math('MULTIPLY', gone2, -0.30))
    h = t.math('ADD', h, t.math('MULTIPLY', gone3, t.math('ADD', dent, -1.8)))
    h = t.math('ADD', h, t.math('MULTIPLY', lip, 0.75))
    h = t.math('SUBTRACT', h, t.math('MULTIPLY', t.math('MAXIMUM', crack, long), 0.55))
    h = t.math('ADD', h, t.math('MULTIPLY', f2, t.ramp(gone, 0.0, 1.0, 0.10, 0.55, False)))
    base, rough, crust = _stains(t, pos, base, rough)
    if under == 'lath':                                  # distemper, not gloss: a ceiling is only shiny where it is wet
        rough = t.math('MAXIMUM', rough, t.ramp(wet, 0.15, 0.75, 0.56, 0.24))
    h = t.math('ADD', h, t.math('MULTIPLY', crust, 0.9))
    n1 = t.bump(t.noise(pos, 9.0, 4, 0.55), 0.0060, 0.35)
    p = t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.45, Normal=t.bump(h, 0.0026, 1.0, n1))
    t.surface(p)
    return t.m


@mats.cached
def flake():
    """A curl of old paint: the coat on its face, the cream undercoat and plaster dust on its back."""
    t = mats.Tree('paintflake')
    col = t.attr('col').outputs['Color']
    pos = _pos(t)
    back = t.n('NewGeometry').outputs['Backfacing']
    face = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 40.0, 5, 0.66), 0.3, 0.7, 0.55, 1.25))
    pale = t.vmath('MULTIPLY', CREAM, t.ramp(t.noise(pos, 70.0, 5, 0.7), 0.3, 0.7, 0.45, 1.15))
    base = t.mix(back, face, pale)
    p = t.principled(Base_Color=base, Roughness=t.ramp(back, 0.0, 1.0, 0.42, 0.9, False),
                     Normal=t.bump(t.noise(pos, 130.0, 4), 0.0007, 0.8))
    t.surface(p)
    return t.m


@mats.cached
def rusted(local=False):
    """Painted iron left in the damp. What paint is left stands proud of the rust that is lifting it."""
    t = mats.Tree('rusted%d' % local)
    pos = _pos(t, local)
    col = t.attr('col').outputs['Color']
    big, f = t.noise(pos, 3.6, 8, 0.68), t.noise(pos, 36.0, 6, 0.68)
    m = t.math('ADD', t.math('SUBTRACT', big, 0.545), t.math('MULTIPLY', t.math('SUBTRACT', f, 0.5), 0.24))
    down = t.noise(t.vmath('MULTIPLY', pos, (30.0, 30.0, 1.1)), 1.0, 5, 0.62)
    m = t.math('ADD', m, t.math('MULTIPLY', t.ramp(down, 0.50, 0.70), 0.060))
    off = t.ramp(m, -0.002, 0.004)
    pit = t.math('MULTIPLY', t.ramp(t.noise(pos, 78.0, 5, 0.7), 0.615, 0.635), t.ramp(big, 0.42, 0.52))
    off = t.math('MAXIMUM', off, pit)
    lip = t.math('MULTIPLY', t.ramp(m, -0.024, -0.002), t.math('SUBTRACT', 1.0, off))
    grit = t.noise(pos, 210.0, 5, 0.72)
    rc = t.mix(t.ramp(t.noise(pos, 11.0, 7, 0.70), 0.36, 0.62), (0.0165, 0.0075, 0.0048), RUST)
    fresh = t.math('MULTIPLY', t.ramp(m, 0.0, 0.032, 1.0, 0.0), off)
    rc = t.mix(t.math('MULTIPLY', fresh, 0.65), rc, (0.190, 0.072, 0.020))
    rc = t.vmath('MULTIPLY', rc, t.ramp(grit, 0.28, 0.72, 0.42, 1.45))
    paint = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 7.0, 6, 0.68), 0.3, 0.7, 0.52, 1.25))
    bleed = t.math('MULTIPLY', t.ramp(down, 0.47, 0.64), t.ramp(big, 0.40, 0.54))
    paint = t.mix(t.math('MULTIPLY', bleed, 0.62), paint, (0.060, 0.026, 0.010))
    paint = t.mix(t.math('MULTIPLY', lip, 0.40), paint, t.vmath('MULTIPLY', col, (2.1, 2.0, 1.9)))
    filth = t.ramp(t.noise(pos, 2.0, 8, 0.72), 0.44, 0.66)
    base = t.mix(off, paint, rc)
    base = t.mix(t.math('MULTIPLY', filth, 0.62), base, (0.011, 0.009, 0.006))
    rough = t.math('ADD', t.ramp(t.noise(pos, 17.0, 5), 0.32, 0.68, 0.24, 0.50), t.math('MULTIPLY', off, 0.42))
    rough = t.math('ADD', rough, t.math('MULTIPLY', filth, 0.18))
    h = t.math('ADD', t.math('MULTIPLY', off, t.math('SUBTRACT', t.math('MULTIPLY', grit, 1.3), 1.05)),
               t.math('MULTIPLY', lip, 0.55))
    p = t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.45, Normal=t.bump(h, 0.0013, 1.0))
    t.surface(p)
    return t.m


@mats.cached
def coated(local=True):
    """A steel door painted every few years for a century: dark top coat, cream under it, red lead, then rust, each
    showing as a ring round the next. Attributes: col (top coat), wear (0..1: hands, boots and claws have been
    here; near 1 it is bare bright steel), weep and rub as in _stains()."""
    t = mats.Tree('ruin_coated%d' % local)
    pos = _pos(t, local)
    col = t.attr('col').outputs['Color']
    wear = t.attr('wear').outputs['Fac']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    big, f, ff = t.noise(pos, 4.2, 8, 0.67), t.noise(pos, 31.0, 6, 0.66), t.noise(pos, 135.0, 4, 0.66)
    m = t.math('ADD', t.math('SUBTRACT', big, 0.585), t.math('MULTIPLY', t.math('SUBTRACT', f, 0.5), 0.26))
    m = t.math('ADD', m, t.math('ADD', t.math('MULTIPLY', wear, 0.30), t.math('MULTIPLY', t.math('SUBTRACT', ff, 0.5), 0.05)))
    m = t.math('ADD', m, t.ramp(z, 0.0, 0.42, 0.080, 0.0))
    chip = t.math('MULTIPLY', t.ramp(t.noise(pos, 58.0, 5, 0.66), 0.640, 0.648), t.ramp(t.noise(pos, 3.7, 4), 0.42, 0.56))
    off1 = t.math('MAXIMUM', t.ramp(m, -0.001, 0.0015), chip)
    off2 = t.ramp(t.math('ADD', m, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 17.0, 5, 0.6), 0.5), 0.10)), 0.018, 0.021)
    off3 = t.ramp(t.math('ADD', m, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 23.0, 5, 0.6), 0.5), 0.09)), 0.040, 0.045)
    off2, off3 = t.math('MULTIPLY', off2, off1), t.math('MULTIPLY', off3, off1)
    lip = t.math('MULTIPLY', t.ramp(m, -0.016, -0.001), t.math('SUBTRACT', 1.0, off1))
    grit = t.noise(pos, 240.0, 5, 0.72)
    # brush marks and runs in the top coat, laid on up and down
    combed = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 6.0, 2), 0.5), 0.05), (1.0, 1.0, 0.0)))
    brush = t.noise(t.vmath('MULTIPLY', combed, (210.0, 210.0, 11.0)), 1.0, 4, 0.66)
    top = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 6.0, 7, 0.68), 0.3, 0.7, 0.58, 1.28))
    top = t.mix(t.math('MULTIPLY', lip, 0.50), top, t.vmath('MULTIPLY', col, (2.5, 2.4, 2.2)))
    cream = t.vmath('MULTIPLY', (0.205, 0.178, 0.105), t.ramp(f, 0.28, 0.72, 0.42, 1.2))
    lead = t.vmath('MULTIPLY', (0.105, 0.026, 0.014), t.ramp(ff, 0.28, 0.72, 0.55, 1.25))
    rc = t.mix(t.ramp(t.noise(pos, 11.0, 7, 0.70), 0.36, 0.62), (0.0165, 0.0075, 0.0048), RUST)
    rc = t.vmath('MULTIPLY', rc, t.ramp(grit, 0.28, 0.72, 0.42, 1.45))
    scr = t.noise(t.vmath('MULTIPLY', pos, (300.0, 300.0, 22.0)), 1.0, 3, 0.6)
    bright = t.math('MULTIPLY', t.ramp(t.math('ADD', wear, t.math('MULTIPLY', t.math('SUBTRACT', f, 0.5), 0.7)), 0.80, 0.98), off1)
    steel = t.mix(t.ramp(scr, 0.36, 0.62), (0.090, 0.078, 0.066), (0.290, 0.265, 0.235))
    base = t.mix(off1, top, cream)
    base = t.mix(off2, base, lead)
    base = t.mix(off3, base, rc)
    base = t.mix(bright, base, steel)
    filth = t.math('MULTIPLY', t.ramp(t.noise(pos, 2.3, 9, 0.72), 0.43, 0.64), t.math('SUBTRACT', 1.0, bright))
    base = t.mix(t.math('MULTIPLY', filth, 0.60), base, (0.012, 0.0095, 0.006))
    rough = t.ramp(brush, 0.30, 0.70, 0.23, 0.36)
    rough = t.math('ADD', rough, t.math('ADD', t.math('MULTIPLY', off3, 0.42), t.math('MULTIPLY', filth, 0.22)))
    rough = t.math('SUBTRACT', rough, t.math('MULTIPLY', bright, 0.22))
    base, rough, crust = _stains(t, pos, base, rough, lime=(0.120, 0.088, 0.052))
    h = t.math('ADD', t.math('MULTIPLY', off1, -0.45), t.math('ADD', t.math('MULTIPLY', off2, -0.30), t.math('MULTIPLY', lip, 0.35)))
    h = t.math('ADD', h, t.math('MULTIPLY', off3, t.math('SUBTRACT', t.math('MULTIPLY', grit, 1.5), 0.95)))
    h = t.math('ADD', h, t.math('ADD', t.math('MULTIPLY', brush, t.ramp(off1, 0.0, 1.0, 0.085, 0.0, False)), t.math('MULTIPLY', crust, 0.5)))
    n1 = t.bump(t.noise(pos, 6.5, 3, 0.5), 0.0045, 0.30)
    p = t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.45,
                     Metallic=t.math('MULTIPLY', bright, 0.85), Normal=t.bump(h, 0.0012, 1.0, n1))
    t.surface(p)
    return t.m


def _chips(t, pos, base, rough, cut=0.672, clay=(0.235, 0.170, 0.110)):
    """Shells knocked out of the glaze down to the clay. Returns colour, roughness, height."""
    c = t.ramp(t.noise(pos, 21.0, 6, 0.60), cut, cut + 0.007)
    rim = t.ramp(t.noise(pos, 21.0, 6, 0.60), cut - 0.013, cut)
    c2 = t.vmath('MULTIPLY', clay, t.ramp(t.noise(pos, 90.0, 5, 0.7), 0.3, 0.7, 0.45, 1.2))
    base = t.mix(t.math('MULTIPLY', t.math('SUBTRACT', rim, c), 0.55), base, (0.012, 0.009, 0.006))
    return t.mix(c, base, c2), t.math('ADD', rough, t.math('MULTIPLY', c, 0.6)), t.math('MULTIPLY', c, -1.0)


@mats.cached
def glaze():
    """Glazed wall tile a hundred years on: crazed, chipped to the clay, filthy low down, weeping from the top."""
    t = mats.Tree('ruin_glaze')
    pos = _pos(t)
    col = t.attr('col').outputs['Color']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    cloud = t.noise(pos, 5.0, 6, 0.66)
    base = t.vmath('MULTIPLY', col, t.ramp(cloud, 0.28, 0.72, 0.60, 1.22))
    warped = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 28.0, 3), (0.03, 0.03, 0.03)))
    craze = t.ramp(t.voronoi(warped, 78.0, 'DISTANCE_TO_EDGE'), 0.0, 0.032, 1.0, 0.0)
    craze = t.math('MULTIPLY', craze, t.ramp(t.noise(pos, 2.4, 4), 0.42, 0.58))
    base = t.mix(t.math('MULTIPLY', craze, 0.72), base, (0.016, 0.013, 0.008))
    down = t.vmath('MULTIPLY', pos, (24.0, 24.0, 0.75))
    run = t.math('MULTIPLY', t.ramp(t.noise(down, 1.0, 6, 0.62), 0.50, 0.64), t.ramp(t.noise(pos, 1.5, 5), 0.38, 0.60))
    low = t.math('ADD', t.ramp(z, 0.02, 0.85, 0.42, 0.0), t.math('SUBTRACT', t.noise(pos, 2.0, 9, 0.74), 0.10))
    film = t.ramp(low, 0.44, 0.66)
    speck = t.ramp(t.noise(pos, 120.0, 4, 0.7), 0.35, 0.65, 0.55, 1.1)
    scum = t.vmath('MULTIPLY', (0.040, 0.031, 0.017), speck)
    base = t.mix(t.math('MULTIPLY', film, 0.88), base, scum)
    base = t.mix(t.math('MULTIPLY', run, 0.78), base, (0.034, 0.019, 0.008))
    rough = t.ramp(t.noise(pos, 13.0, 5, 0.6), 0.32, 0.70, 0.10, 0.30)
    rough = t.math('ADD', rough, t.math('ADD', t.math('MULTIPLY', film, 0.48), t.math('MULTIPLY', run, 0.22)))
    base, rough, hc = _chips(t, pos, base, rough)
    lime = t.math('MULTIPLY', t.ramp(t.noise(down, 1.4, 5, 0.6), 0.60, 0.70), t.ramp(cloud, 0.46, 0.60))
    base = t.mix(t.math('MULTIPLY', lime, 0.45), base, (0.200, 0.190, 0.150))
    h = t.math('ADD', t.math('MULTIPLY', hc, 1.4), t.math('MULTIPLY', craze, -0.18))
    h = t.math('ADD', h, t.math('MULTIPLY', t.math('MULTIPLY', film, t.noise(pos, 190.0, 4, 0.7)), 0.5))
    base, rough, crust = _stains(t, pos, base, rough)
    h = t.math('ADD', h, t.math('MULTIPLY', crust, 1.6))
    n1 = t.bump(t.noise(pos, 19.0, 3, 0.5), 0.0011, 0.5)
    p = t.principled(Base_Color=base, Roughness=rough, IOR=1.52, Normal=t.bump(h, 0.0011, 1.0, n1))
    t.surface(p)
    return t.m


@mats.cached
def floor_tile(drag=False):
    """Encaustic floor tile under dirt that has been wet and dried many times. drag: the corridor's, with the
    dark smear of whoever was pulled along it to the isolation cell."""
    t = mats.Tree('ruin_floor%d' % drag)
    pos = _pos(t)
    col = t.attr('col').outputs['Color']
    sep = t.n('SeparateXYZ', None, Vector=pos)
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 8.0, 7, 0.68), 0.28, 0.72, 0.52, 1.20))
    warped = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 20.0, 3), (0.05, 0.05, 0.05)))
    craze = t.ramp(t.voronoi(warped, 38.0, 'DISTANCE_TO_EDGE'), 0.0, 0.022, 1.0, 0.0)
    craze = t.math('MULTIPLY', craze, t.ramp(t.noise(pos, 2.2, 4), 0.46, 0.60))
    base = t.mix(t.math('MULTIPLY', craze, 0.75), base, (0.012, 0.009, 0.006))
    scuff = t.noise(t.vmath('MULTIPLY', pos, (90.0, 9.0, 1.0)), 1.0, 4, 0.7)
    base = t.mix(t.math('MULTIPLY', t.ramp(scuff, 0.60, 0.72), 0.30), base, (0.018, 0.015, 0.010))
    side = t.ramp(t.math('ABSOLUTE', sep.outputs['X']), 0.55, 1.55, 0.0, 0.20)
    mud = t.math('ADD', t.noise(pos, 1.25, 10, 0.72), side)
    film = t.ramp(mud, 0.46, 0.70)
    edge = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', mud, 0.475)), 0.0, 0.010, 1.0, 0.0)
    silt = t.vmath('MULTIPLY', (0.052, 0.041, 0.024), t.ramp(t.noise(pos, 85.0, 6, 0.72), 0.28, 0.72, 0.38, 1.25))
    base = t.mix(t.math('MULTIPLY', film, 0.90), base, silt)
    base = t.mix(t.math('MULTIPLY', edge, 0.45), base, (0.020, 0.014, 0.007))
    rough = t.ramp(t.noise(pos, 10.0, 6, 0.66), 0.32, 0.68, 0.14, 0.40)
    rough = t.math('ADD', rough, t.math('MULTIPLY', film, 0.42))
    base, rough, hc = _chips(t, pos, base, rough, 0.690, (0.150, 0.110, 0.075))
    if drag:
        # 'pool': metres of water over this point (negative: dry). Each time it dried it left a line.
        pool = t.math('ADD', t.attr('pool').outputs['Fac'],
                      t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 5.0, 7, 0.66), 0.5), 0.0042))
        for level, wide, much in ((-0.0010, 0.00030, 0.85), (-0.0024, 0.00022, 0.55), (-0.0041, 0.00030, 0.42)):
            line = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', pool, level)), wide * 0.4, wide * 1.7, 1.0, 0.0)
            base = t.mix(t.math('MULTIPLY', line, much), base, (0.014, 0.010, 0.0055))
        sunk = t.ramp(pool, -0.0012, 0.0050)
        base = t.mix(t.math('MULTIPLY', sunk, 0.80), base, t.vmath('MULTIPLY', silt, (0.55, 0.52, 0.46)))
        damp = t.ramp(pool, -0.0060, -0.0008)
        base = t.vmath('MULTIPLY', base, t.ramp(damp, 0.0, 1.0, 1.0, 0.62, False))
        rough = t.math('MAXIMUM', t.math('SUBTRACT', rough, t.math('MULTIPLY', damp, 0.30)), 0.07)
        # 'path': (metres to the side of the dragged track, metres along it, how much came off here 0..1)
        track = t.n('SeparateXYZ', None, Vector=t.attr('path').outputs['Vector'])
        aside, along, much = track.outputs['X'], track.outputs['Y'], track.outputs['Z']
        wob = t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 7.0, 5, 0.66), 0.5), 0.16)
        body = t.ramp(t.math('ADD', t.math('ABSOLUTE', aside), wob), 0.07, 0.24, 1.0, 0.0)
        heel = t.ramp(t.math('ADD', t.math('ABSOLUTE', t.math('SUBTRACT', t.math('ABSOLUTE', aside), 0.175)),
                             t.math('MULTIPLY', wob, 0.25)), 0.008, 0.034, 1.0, 0.0)
        st = t.n('CombineXYZ', None, X=t.math('MULTIPLY', aside, 64.0), Y=t.math('MULTIPLY', along, 0.85)).outputs[0]
        hair = t.ramp(t.noise(st, 1.0, 6, 0.66), 0.36, 0.64)
        st = t.n('CombineXYZ', None, X=t.math('MULTIPLY', aside, 210.0), Y=t.math('MULTIPLY', along, 3.0)).outputs[0]
        hair = t.math('MULTIPLY', hair, t.ramp(t.noise(st, 1.0, 3, 0.6), 0.30, 0.62, 0.35, 1.0))
        smear = t.math('ADD', t.math('MULTIPLY', body, hair), t.math('MULTIPLY', heel, t.ramp(hair, 0.05, 0.5, 0.3, 1.0)))
        # it dries in the hollows of the tile and is walked off the crowns
        worn = t.ramp(t.noise(pos, 26.0, 6, 0.7), 0.34, 0.56)
        smear = t.math('MULTIPLY', t.math('MULTIPLY', smear, much), worn, clamp=True)
        base = t.mix(t.math('MULTIPLY', smear, 0.93), base, GORE)
        rough = t.math('SUBTRACT', rough, t.math('MULTIPLY', smear, t.math('SUBTRACT', rough, 0.26)))
    h = t.math('ADD', t.math('MULTIPLY', hc, 1.2), t.math('MULTIPLY', craze, -0.25))
    h = t.math('ADD', h, t.math('MULTIPLY', t.math('MULTIPLY', film, t.noise(pos, 130.0, 5, 0.72)), 0.9))
    n1 = t.bump(t.noise(pos, 14.0, 4, 0.55), 0.0018, 0.5)
    t.surface(t.principled(Base_Color=base, Roughness=rough, IOR=1.5, Normal=t.bump(h, 0.0012, 1.0, n1)))
    return t.m


@mats.cached
def foul_water():
    """Shallow standing water: a clean mirror at a slant, murk looking down, scum gathered on it in rafts."""
    t = mats.Tree('foul_water')
    pos = _pos(t)
    ripple = t.noise(pos, 6.0, 3, 0.5, 0.6)
    normal = t.bump(ripple, 0.0040, 0.28)
    fres = t.n('Fresnel', None, IOR=1.34, Normal=normal)
    gl = t.principled(Base_Color=(0.92, 0.95, 0.93, 1), Metallic=1.0, Roughness=0.010, Normal=normal)
    tr = t.n('BsdfTransparent', None, Color=(0.40, 0.36, 0.25, 1))
    mix = t.n('MixShader')
    t.set(mix, '0', t.ramp(fres.outputs[0], 0.0, 1.0, 0.040, 1.0, False))
    t.set(mix, '1', tr)
    t.set(mix, '2', gl)
    raft = t.math('MULTIPLY', t.ramp(t.noise(pos, 3.0, 8, 0.70, 0.9), 0.57, 0.63),
                  t.ramp(t.noise(pos, 95.0, 4, 0.7), 0.42, 0.56))
    scum = t.principled(Base_Color=(0.055, 0.046, 0.026, 1), Roughness=0.55, Normal=t.bump(raft, 0.0008, 0.7))
    out = t.n('MixShader')
    t.set(out, '0', t.math('MULTIPLY', raft, 0.85))
    t.t.links.new(mix.outputs[0], out.inputs[1])
    t.t.links.new(scum.outputs[0], out.inputs[2])
    t.surface(out)
    return t.m


@mats.cached
def timber(floor=False, local=False):
    """Old wood. The varnish has gone except in the lee of things; what is left is grey, split and dirty. The
    grain follows the longest side, given by 'col' alone, so the caller lays boards along y (floor) or not."""
    t = mats.Tree('ruin_timber%d%d' % (floor, local))
    pos = _pos(t, local)
    col = t.attr('col').outputs['Color']
    along = (70.0, 2.4, 70.0) if floor else (34.0, 34.0, 9.0)
    g = t.noise(t.vmath('MULTIPLY', pos, along), 1.0, 7, 0.68, 0.9)
    pore = t.noise(t.vmath('MULTIPLY', pos, tuple(k * 5.0 for k in along)), 1.0, 4, 0.66)
    raw = t.mix(t.ramp(g, 0.30, 0.68), (0.036, 0.029, 0.021), (0.118, 0.097, 0.070))
    raw = t.mix(0.35, raw, t.vmath('MULTIPLY', col, (1.2, 1.15, 1.1)))
    old = t.vmath('MULTIPLY', col, t.ramp(g, 0.28, 0.70, 0.45, 1.30))
    kept = t.ramp(t.math('ADD', t.noise(pos, 2.3, 9, 0.72), t.math('MULTIPLY', t.math('SUBTRACT', g, 0.5), 0.12)),
                  0.545 if floor else 0.515, 0.560 if floor else 0.530)
    base = t.mix(kept, raw, old)
    split = t.ramp(t.noise(t.vmath('MULTIPLY', pos, tuple(k * 1.4 for k in along)), 1.0, 3, 0.5, 0.5), 0.300, 0.325, 1.0, 0.0)
    split = t.math('MULTIPLY', split, t.ramp(t.noise(pos, 3.1, 3), 0.40, 0.56))
    base = t.mix(t.math('MULTIPLY', split, 0.92), base, (0.004, 0.003, 0.002))
    dirt = t.noise(pos, 1.5, 10, 0.72)
    film = t.ramp(dirt, 0.48, 0.70)
    base = t.mix(t.math('MULTIPLY', film, 0.80), base, t.vmath('MULTIPLY', (0.024, 0.019, 0.012),
                                                              t.ramp(t.noise(pos, 90.0, 5, 0.7), 0.3, 0.7, 0.5, 1.4)))
    tide = t.noise(pos, 0.8, 7, 0.6, 0.4)
    damp = t.ramp(tide, 0.545, 0.60)
    ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', tide, 0.550)), 0.0, 0.006, 1.0, 0.0)
    base = t.vmath('MULTIPLY', base, t.ramp(damp, 0.0, 1.0, 1.0, 0.42))
    base = t.mix(t.math('MULTIPLY', ring, 0.35), base, (0.135, 0.122, 0.095))
    if floor:
        dust = t.math('MULTIPLY', t.ramp(t.noise(pos, 0.7, 8, 0.7), 0.42, 0.62), t.ramp(pore, 0.40, 0.62, 0.35, 1.0))
        base = t.mix(t.math('MULTIPLY', dust, 0.34), base, (0.150, 0.138, 0.112))
    rough = t.ramp(kept, 0.0, 1.0, 0.86, 0.30, False)
    rough = t.math('ADD', rough, t.math('MULTIPLY', film, 0.22))
    rough = t.math('MAXIMUM', t.math('SUBTRACT', rough, t.math('MULTIPLY', damp, 0.52)), 0.11)
    h = t.math('ADD', t.math('MULTIPLY', g, 0.8), t.math('MULTIPLY', pore, 0.45))
    h = t.math('ADD', h, t.math('MULTIPLY', split, -1.7))
    h = t.math('ADD', h, t.math('MULTIPLY', kept, 0.22))
    n1 = t.bump(t.noise(pos, 9.0, 3), 0.0030, 0.35)
    t.surface(t.principled(Base_Color=base, Roughness=rough, Normal=t.bump(h, 0.0012, 1.0, n1),
                           Specular_IOR_Level=0.45))
    return t.m


@mats.cached
def rubbish(name='rubbish', rough=0.9):
    """Broken plaster, tile, grit: colour from the mesh, dust and dirt over it."""
    t = mats.Tree('ruin_' + name)
    pos = _pos(t)
    col = t.attr('col').outputs['Color']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 55.0, 6, 0.7), 0.28, 0.72, 0.50, 1.28))
    base = t.mix(t.math('MULTIPLY', t.ramp(t.noise(pos, 9.0, 6, 0.7), 0.44, 0.66), 0.55), base, (0.030, 0.023, 0.014))
    t.surface(t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.35,
                           Normal=t.bump(t.noise(pos, 160.0, 5, 0.7), 0.0013, 0.9)))
    return t.m


# ---------------------------------------------------------------- walls and ceilings

THRESHOLD = 0.560


def _field(p2, height, seed):
    """How far the paint has gone (0 at the edge of what is left), and how damp the wall is."""
    m = geo.fbm(p2, 1.7, 5, seed, 0.58) + (geo.noise(p2, 11.0, seed + 1) - 0.5) * 0.12
    up, foot = smoothstep(height - 0.55, height, p2[..., 1]), smoothstep(0.28, 0.0, p2[..., 1])
    m = m + 0.105 * up + 0.10 * foot
    damp = np.clip(0.95 * up ** 1.5 + 0.75 * foot + 1.6 * (geo.fbm(p2, 0.75, 4, seed + 12) - 0.53), 0, 1)
    return m - THRESHOLD, damp


def relief(p2, peel, seed):
    """How far skin()'s surface stands off its plane, for its 'peel' there."""
    lost = smoothstep(0.118, 0.150, peel)
    blown = np.exp(-((peel - 0.085) / 0.040) ** 2) * smoothstep(0.40, 0.70, geo.noise(p2, 2.6, seed + 3))
    off = 0.0018 * smoothstep(0.004, -0.004, peel) + 0.0080 * blown - 0.0150 * lost
    return off + (geo.fbm(p2, 16.0, 3, seed + 4) - 0.5) * 0.0030 + (geo.noise(p2, 1.6, seed + 5) - 0.5) * 0.0050


def on_skin(origin, u, v, n, height, seed):
    """surface(uv) for score(): points on a wall made by skin() with the same arguments."""
    origin, u, v, n = (np.asarray(k, float) for k in (origin, u, v, n))

    def surface(uv):
        off = relief(uv, _field(uv, height, seed)[0], seed)
        return origin + u * uv[:, :1] + v * uv[:, 1:] + n * off[:, None], np.tile(n, (len(uv), 1))
    return surface


def skin(root, rng, name, origin, u, v, n, ulim, height, paint, seed, hole=None, res=None, cutout=None,
         under='brick', flakes=95, weep=None, rub=None, rim=0.0):
    """A plastered, painted surface from origin + u*ulim[0] to origin + u*ulim[1], `height` along v, facing n.
    weep, rub: functions of (U, Vv) for the attributes of those names (see _stains). A hole made by ragged() is cut
    along its true outline, bare and damp round about; rim: how thick the broken plaster is there."""
    origin, u, v, n = (np.asarray(k, float) for k in (origin, u, v, n))
    spans = ((ulim[0], ulim[1], res or 0.0085),)
    if res is None and ulim[1] - ulim[0] > 11:          # fine near the front door, coarser far down
        spans = ((ulim[0], ulim[0] + 10, 0.0085), (ulim[0] + 10, ulim[1], 0.013))
    F = Builder()
    for part, (a, b, step) in enumerate(spans):
        nu, nv = int((b - a) / step) + 1, int(height / step) + 1
        U, Vv = np.meshgrid(np.linspace(a, b, nu), np.linspace(0, height, nv), indexing='ij')
        p2 = np.stack([U, Vv], axis=-1)
        peel, damp = _field(p2, height, seed)
        torn = getattr(hole, 'reach', None)
        if torn is not None:
            r = torn(U, Vv)
            peel = np.maximum(peel, 0.20 * smoothstep(1.75, 1.02, r) - 0.075 + (geo.noise(p2, 9.0, seed + 8) - 0.5) * 0.05)
            damp = np.maximum(damp, smoothstep(2.6, 1.1, r))
        off = relief(p2, peel, seed)
        col = np.empty(U.shape + (3,))
        col[:] = paint
        P = origin + u * U[..., None] + v * Vv[..., None] + n * off[..., None]
        faces = geo.grid_faces(nu, nv)
        if np.dot(np.cross(u, v), n) < 0:
            faces = faces[:, ::-1]
        cu, cv = (U[:-1, :-1] + U[1:, 1:]) / 2, (Vv[:-1, :-1] + Vv[1:, 1:]) / 2
        gone = np.zeros(cu.shape, bool)
        for cut in (hole, cutout):
            if cut is not None:
                gone |= cut(cu, cv)
        attrs = {'peel': (peel.ravel(), 'FLOAT'), 'damp': (damp.ravel(), 'FLOAT'),
                 'wuv': (np.stack([U, Vv, 0 * U], axis=-1).reshape(-1, 3), 'FLOAT_VECTOR')}
        for key, fn in (('weep', weep), ('rub', rub)):
            if fn is not None:
                attrs[key] = (np.asarray(fn(U, Vv), float).ravel(), 'FLOAT')
        if torn is not None:
            _tear(root, '%s_edge%d' % (name, part), P, torn, r, gone, step, u, v, n, rim, seed)
        geo.mesh_obj('%s_%d' % (name, part), P.reshape(-1, 3), faces[~gone.ravel()], color=col.reshape(-1, 3),
                     mat=paintwork(under), parent=root, attrs=attrs)
        # curls of paint: rooted just inside the edge of what is left, reaching out over the bare wall
        gu, gv = np.gradient(peel, step)
        steep = np.hypot(gu, gv)
        near = np.argwhere((peel > -0.016) & (peel < 0.002) & (steep > 0.12))
        count = min(int(flakes * (b - a) * height), len(near))
        if count:
            pick = near[rng.choice(len(near), count, replace=False)]
            i, j = pick[:, 0], pick[:, 1]
            keep = np.ones(count, bool)
            for cut in (hole, cutout):
                if cut is not None:
                    keep &= ~cut(U[i, j], Vv[i, j])
            i, j = i[keep], j[keep]
            curls(F, rng, P[i, j], u, v, n, gu[i, j], gv[i, j], np.asarray(paint, float))
    if F.n:
        F.object(name + '_flakes', flake(), root)


def _tear(root, name, P, torn, r, gone, step, u, v, n, rim, seed):
    """Move the stepped edge of a ragged() hole onto its real outline (P is changed in place) and give the plaster
    its thickness there: two crumbling coats of it."""
    nu, nv = r.shape
    gu, gv = np.gradient(r, step)
    pad = np.pad(gone, 1, mode='edge')
    around = np.stack([pad[:-1, :-1], pad[1:, :-1], pad[:-1, 1:], pad[1:, 1:]])
    edge = around.any(0) & ~around.all(0) & (np.abs(r - 1.0) < 0.35)
    k = np.clip((r[edge] - 1.0) / np.maximum(gu[edge] ** 2 + gv[edge] ** 2, 1e-6), -40, 40)
    du, dv = np.clip(-k * gu[edge], -step, step), np.clip(-k * gv[edge], -step, step)
    P[edge] += u * du[:, None] + v * dv[:, None]
    if not rim:
        return
    quads, idx = [], np.arange(nu * nv).reshape(nu, nv)
    side = gone[1:] != gone[:-1]                                    # edges that run along v
    i, j = np.nonzero(side)
    quads.append(np.stack([idx[i + 1, j], idx[i + 1, j + 1]], axis=1))
    side = gone[:, 1:] != gone[:, :-1]
    i, j = np.nonzero(side)
    quads.append(np.stack([idx[i, j + 1], idx[i + 1, j + 1]], axis=1))
    pairs = np.vstack(quads)
    pairs = pairs[edge.ravel()[pairs].all(1)]
    if not len(pairs):
        return
    used, back = np.unique(pairs, return_inverse=True)
    pairs = back.reshape(-1, 2)
    at = P.reshape(-1, 3)[used]
    g = np.stack([gu.ravel()[used], gv.ravel()[used]], axis=1)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    into = -(u * g[:, :1] + v * g[:, 1:])                            # toward the middle of the hole
    rows, cols = [at], [np.tile((0.150, 0.128, 0.092), (len(at), 1))]
    for d, reach, tone in ((0.30, 0.004, 0.200), (0.42, 0.013, 0.235), (0.72, 0.017, 0.150), (1.0, 0.026, 0.105)):
        jag = geo.noise(at, 95.0, seed + int(d * 100))[:, None]
        rows.append(at - n * rim * (d + (jag - 0.5) * 0.14) + into * reach * (0.2 + 1.5 * jag))
        cols.append(np.tile(np.array((1.0, 0.90, 0.68)) * tone, (len(at), 1)) * (0.6 + 0.8 * jag))
    m = len(at)
    faces = np.vstack([np.stack([pairs[:, 0] + a * m, pairs[:, 1] + a * m, pairs[:, 1] + (a + 1) * m,
                                 pairs[:, 0] + (a + 1) * m], axis=1) for a in range(len(rows) - 1)])
    geo.mesh_obj(name, np.vstack(rows), faces, color=np.vstack(cols), mat=rubbish(), parent=root)


def curls(B, rng, at, u, v, n, du, dv, paint, droop=0.35):
    """Many curled scraps at once. (du, dv) points off the paint; gravity (-v, when v is up) pulls the tips."""
    k = len(at)
    if not k:
        return
    d = np.stack([du, dv], axis=1)
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) + rng.normal(0, 0.35, (k, 2))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    along = d[:, :1] * u + d[:, 1:] * v
    side = np.cross(n, along)
    ns, nw = 9, 5
    big = rng.random(k) < 0.07
    L = np.where(big, rng.uniform(0.045, 0.095, k), rng.uniform(0.008, 0.038, k))
    W = L * rng.uniform(0.35, 1.0, k)
    s = np.linspace(0, 1, ns)
    a0 = np.where(big, rng.uniform(0.04, 0.18, k), rng.uniform(0.06, 0.38, k))
    turn = np.where(rng.random(k) < 0.24, rng.uniform(1.8, 4.2, k), rng.uniform(0.2, 1.2, k)) * np.where(big, 0.55, 1.0)
    ang = a0[:, None] + turn[:, None] * s ** 1.35
    ds = L[:, None] / (ns - 1)
    fwd = np.concatenate([np.zeros((k, 1)), np.cumsum(np.cos(ang[:, :-1]) * ds, axis=1)], axis=1)
    out = np.concatenate([np.zeros((k, 1)), np.cumsum(np.sin(ang[:, :-1]) * ds, axis=1)], axis=1)
    sag = droop * L[:, None] * s ** 2 * rng.uniform(0.0, 1.0, (k, 1))
    w = W[:, None] * (1 - 0.55 * s ** 1.6) * (0.75 + 0.5 * rng.random((k, ns)))
    skew = rng.normal(0, 0.30, (k, 1)) * L[:, None] * s
    t = np.linspace(-0.5, 0.5, nw)
    cup = -0.16 * W[:, None] * (1 - (2 * t) ** 2)                                # rolled across as well
    p = (at[:, None, None] - along[:, None, None] * 0.004
         + along[:, None, None] * fwd[:, :, None, None] + n * (out[:, :, None, None] + 0.0012 + cup[:, None, :, None] * 0.4)
         + side[:, None, None] * (w[:, :, None] * t + skew[:, :, None])[..., None]
         - np.asarray(v) * sag[:, :, None, None] * abs(v[2]))
    base = geo.grid_faces(ns, nw)
    if np.dot(np.cross(along[0], side[0]), n) < 0:
        base = base[:, ::-1]
    faces = (base[None] + (np.arange(k) * ns * nw)[:, None, None]).reshape(-1, 4)
    tint = paint * rng.uniform(0.55, 1.35, (k, 1))
    B.add(p.reshape(-1, 3), faces, color=np.repeat(tint, ns * nw, axis=0))


def ragged(centre, radii, seed):
    """An irregular hole as a test on (U, V), for skin(hole=...) and lath()."""
    cu, cv = centre
    ru, rv = radii

    def reach(U, Vv):
        p = np.stack([np.asarray(U, float), np.asarray(Vv, float)], axis=-1)
        r = np.hypot((p[..., 0] - cu) / ru, (p[..., 1] - cv) / rv)
        return r + (geo.fbm(p, 3.2, 4, seed) - 0.5) * 0.95 + (geo.noise(p, 21.0, seed + 5) - 0.5) * 0.16

    def inside(U, Vv, grow=1.0):
        return reach(U, Vv) < grow
    inside.reach = reach                                 # below 1 inside; skin() cuts along 1 exactly
    return inside


def either(*holes):
    """Several ragged() holes as one."""
    def reach(U, Vv):
        return np.minimum.reduce([h.reach(U, Vv) for h in holes])

    def inside(U, Vv, grow=1.0):
        return reach(U, Vv) < grow
    inside.reach = reach
    return inside


def lath(root, rng, name, origin, u, v, n, centre, radii, inside, across=0.036, depth=0.30, wires=0):
    """What shows through a hole in the plaster: laths, a third of them snapped and hanging, joists, dark."""
    origin, u, v, n = (np.asarray(k, float) for k in (origin, u, v, n))
    W, K = Builder(), Builder()
    wood = V(0.110, 0.078, 0.046)
    cu, cv = centre
    ru, rv = radii[0] * 1.55, radii[1] * 1.55
    down = V(0, 0, -1)

    def strip(a, b, width, thick, col, bend=0.0, hang=0.0):
        """A split strip from a to b (u coordinates, v, depth); bend lets its free end drop away."""
        s = np.linspace(0, 1, 12)
        path = a + (b - a) * s[:, None] + (n * bend + down * hang) * (s ** 2)[:, None]
        t_ = norm(np.gradient(path, axis=0))
        nn = norm(np.cross(t_, np.tile(v, (12, 1))))
        vv, qq, tt, _, _ = geo.loft(path, nn, np.cross(nn, t_), np.full(12, width / 2), np.full(12, thick / 2),
                                    np.full(12, thick / 2), 8, power=0.45)
        W.add(vv, qq, tt, color=col * (0.55 + 0.9 * geo.noise(vv, 30.0, 7))[:, None])

    at = lambda a, b, d: origin + u * a + v * b - n * d
    rows = np.arange(cv - rv, cv + rv, across)
    for y in rows:
        y = y + rng.normal(0, 0.003)
        col = wood * rng.uniform(0.45, 1.25)
        a, b = cu - ru, cu + ru
        if rng.random() < 0.42 and inside(cu, y, 0.75):
            snap = cu + rng.uniform(-0.55, 0.55) * radii[0]
            gap = rng.uniform(0.02, 0.30)
            fall = rng.uniform(0.0, 0.16) * (rng.random() < 0.6)
            strip(at(a, y, 0.016), at(snap - gap / 2, y, 0.016), 0.026, 0.006, col, fall, fall * 0.8)
            fall = rng.uniform(0.02, 0.24) * (rng.random() < 0.6)
            strip(at(b, y, 0.016), at(snap + gap / 2, y, 0.016), 0.026, 0.006, col, fall, fall * 0.8)
        elif rng.random() < 0.88:
            strip(at(a, y, 0.016), at(b, y, 0.016), 0.026, 0.006, col)
    for x in np.arange(cu - ru, cu + ru, 0.38):
        strip(at(x, cv - rv, 0.075), at(x, cv + rv, 0.075), 0.05, 0.10, wood * 0.42)
    corners = [at(cu - ru, cv - rv, 0.0), at(cu + ru, cv + rv, depth)]
    lo, hi = np.minimum(*corners), np.maximum(*corners)
    vv, qq = geo.box((lo + hi) / 2, hi - lo)
    face = [q for q in qq if np.abs(np.dot(norm(np.cross(vv[q[1]] - vv[q[0]], vv[q[2]] - vv[q[0]])), n)) < 0.5
            or np.dot(vv[q].mean(0) - (lo + hi) / 2, n) < 0]
    K.add(vv, np.array(face), color=(0.006, 0.005, 0.004))
    for _ in range(wires):
        x, y = cu + rng.uniform(-0.5, 0.5) * radii[0], cv + rng.uniform(-0.5, 0.5) * radii[1]
        p = at(x, y, 0.05)
        drop = rng.uniform(0.35, 1.05)
        way = V(rng.normal(0, 0.10), rng.normal(0, 0.10), 0)
        path = catmull([p, p + down * drop * 0.45 + way, p + down * drop + way * 0.4,
                        p + down * (drop + 0.02) + way * 1.5 + V(0.02, 0.02, 0.05)], 40)
        vv, qq, tt = geo.tube(path, 0.0045, 7, up=(0, 1, 0))
        K.add(vv, qq, tt, color=(0.016, 0.013, 0.010))
    W.object(name + '_lath', timber(), root)
    K.object(name + '_void', rubbish('void', 0.95), root, smooth=False)


# ---------------------------------------------------------------- what has fallen

def shards(B, rng, at, size, color, thick=0.30, tilt=0.22):
    """Broken six-sided pieces, all built in one pass. `size`, `color` and `thick` per piece or for all."""
    k = len(at)
    if not k:
        return
    size = np.broadcast_to(np.asarray(size, float), (k,))
    color = np.broadcast_to(np.asarray(color, float), (k, 3))
    thick = np.broadcast_to(np.asarray(thick, float), (k,))
    a = np.sort(rng.uniform(0, geo.TAU, (k, 6)) * 0.35 + np.arange(6) * geo.TAU / 6, axis=1)
    r = rng.uniform(0.45, 1.05, (k, 6))
    ring = np.stack([r * np.cos(a), r * np.sin(a), 0 * a], axis=-1)
    top = ring * rng.uniform(0.70, 0.98, (k, 6, 1))
    top[..., 2] = rng.uniform(0.75, 1.15, (k, 6))
    p = np.concatenate([ring, top], axis=1)
    p[..., 2] = (p[..., 2] - 0.0) * thick[:, None]
    p *= size[:, None, None]
    rx, ry = rng.normal(0, tilt, k), rng.normal(0, tilt, k)
    c, s = np.cos(rx)[:, None], np.sin(rx)[:, None]
    y, z = p[..., 1] * c - p[..., 2] * s, p[..., 1] * s + p[..., 2] * c
    x = p[..., 0].copy()
    c, s = np.cos(ry)[:, None], np.sin(ry)[:, None]
    x, z = x * c + z * s, -x * s + z * c
    z = z - z.min(1, keepdims=True) * 0.75
    p = np.stack([x, y, z], axis=-1) + np.asarray(at)[:, None]
    i = np.arange(6)
    quads = np.stack([i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i], axis=1)
    tris = np.array([(6, 6 + j, 6 + j + 1) for j in range(1, 5)])
    base = (np.arange(k) * 12)[:, None, None]
    B.add(p.reshape(-1, 3), (quads[None] + base).reshape(-1, 4), (tris[None] + base).reshape(-1, 3),
          color=np.repeat(color * rng.uniform(0.6, 1.3, (k, 1)), 12, axis=0))


def heap(B, rng, centre, spread, count, colors, big=0.045, ground=0.0, squash=1.0):
    """A pile where something came down: large pieces in the middle, crumbs thrown well out."""
    r = np.abs(rng.normal(0, 1, count)) ** 1.1 * spread
    a = rng.uniform(0, geo.TAU, count)
    size = np.clip(big * rng.pareto(2.2, count) * 0.42 * np.exp(-r / spread * 0.45) + 0.0022, 0.002, big * 2.0)
    lift = np.clip(0.055 * np.exp(-(r / spread * 1.5) ** 2) * spread / 0.4, 0, 0.12) * rng.random(count)
    at = np.stack([centre[0] + r * np.cos(a), centre[1] + r * np.sin(a) * squash, ground + lift], axis=1)
    pick = np.asarray(colors)[rng.integers(0, len(colors), count)]
    shards(B, rng, at, size, pick, rng.uniform(0.18, 0.7, count))


def scraps(B, rng, at, paint, size=(0.012, 0.055)):
    """Flakes of paint lying about, curled up off the floor."""
    k = len(at)
    a = rng.uniform(0, geo.TAU, k)
    curls_at = np.asarray(at, float)
    L = rng.uniform(*size, k) * np.where(rng.random(k) < 0.12, 1.8, 1.0)
    nu, nv = 6, 4
    s, w = np.linspace(-0.5, 0.5, nu), np.linspace(-0.5, 0.5, nv)
    roll = rng.uniform(0.6, 3.6, k)
    R = L / roll
    x = R[:, None] * np.sin(roll[:, None] * s)
    z = R[:, None] * (1 - np.cos(roll[:, None] * s))
    flip = rng.random(k) < 0.4
    z = np.where(flip[:, None], z.max(1, keepdims=True) - z, z)
    y = (L * rng.uniform(0.4, 1.0, k))[:, None, None] * w * (0.7 + 0.6 * rng.random((k, nu, 1)))
    c, sn = np.cos(a)[:, None, None], np.sin(a)[:, None, None]
    X = x[:, :, None] * c - y * sn
    Y = x[:, :, None] * sn + y * c
    p = curls_at[:, None, None] + np.stack([X, Y, np.broadcast_to(z[:, :, None], X.shape)], axis=-1)
    faces = (geo.grid_faces(nu, nv)[None] + (np.arange(k) * nu * nv)[:, None, None]).reshape(-1, 4)
    B.add(p.reshape(-1, 3), faces, color=np.repeat(np.asarray(paint) * rng.uniform(0.5, 1.4, (k, 1)), nu * nv, axis=0))


def gouges(rng, centre, length, slope=0.0, gap=0.021, claws=3):
    """Strokes for props.scratch(): the parallel tracks of one clawed foot dragged down a surface."""
    out = []
    bow = rng.normal(0, 0.10)
    s = np.linspace(0, 1, 14)
    for k in range(claws):
        l = length * rng.uniform(0.72, 1.0)
        x = centre[0] + (k - (claws - 1) / 2) * gap * (1 + 0.25 * s) + slope * s * l + bow * l * s * (1 - s)
        out.append(np.stack([x, centre[1] - s * l + rng.normal(0, 0.006)], axis=1))
    return out


def score(B, rng, strokes, surface, width=0.0035, under=(0.028, 0.012, 0.006), burr=(0.150, 0.130, 0.090), deep=0.0016,
          taper=0.05):
    """Furrows ploughed in paint, plaster or glaze: a dark groove between two raised, paler burrs that break off
    here and there. strokes: 2-D polylines; surface(uv Nx2) -> (points, normals), as for props.scratch()."""
    across = np.array((-1.0, -0.62, -0.30, 0.0, 0.30, 0.62, 1.0))
    under, burr = np.asarray(under, float), np.asarray(burr, float)
    for st in strokes:
        st = np.asarray(st, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(st, axis=0), axis=1))])
        if s[-1] < 0.004:
            continue
        q = np.linspace(0, s[-1], max(int(s[-1] / 0.004), 6))
        uv = np.stack([np.interp(q, s, st[:, 0]), np.interp(q, s, st[:, 1])], axis=1)
        k = int(rng.integers(1, 9999))
        uv = uv + (np.stack([geo.noise(uv, 45.0, k), geo.noise(uv, 45.0, k + 1)], axis=1) - 0.5) * 0.0045
        d = norm(np.gradient(uv, axis=0))
        aside = np.stack([-d[:, 1], d[:, 0]], axis=1)
        end = np.clip(np.minimum(q / (taper * 0.4), (s[-1] - q) / taper), 0.12, 1.0)
        press = 0.55 + 0.9 * geo.noise(uv, 16.0, k + 2)
        w = width * 0.5 * end * press
        rag = geo.noise(np.stack([q[:, None] + 0 * across, 0 * q[:, None] + across * 3.1], axis=-1), 170.0, k + 3)
        off = across * (1 + 0.55 * (rag - 0.5))
        p, nr = surface((uv[:, None] + aside[:, None] * (w[:, None] * off)[..., None]).reshape(-1, 2))
        up = np.array((0.00025, 0.0011, 0.0005, 0.00015, 0.0005, 0.0011, 0.00025)) * (0.35 + 1.3 * rag) * end[:, None]
        p = p + nr * up.reshape(-1, 1) * (deep / 0.0016)
        mixk = np.clip(np.array((0.55, 1.0, 0.25, 0.0, 0.25, 1.0, 0.55)) * (0.25 + 1.4 * rag), 0, 1)[..., None]
        col = under * (1 - mixk) + burr * mixk
        B.add(p, geo.grid_faces(len(q), len(across)), color=col.reshape(-1, 3))
