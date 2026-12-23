"""The cartoon: the pelican off the drawing, sculpted as an animated feature would make it, riding its bicycle.

Bike space (assets/bike.py): origin on the ground midway between the axles, +X forward, +Y left, +Z up; -Y is the
drive side. It is built round the very seat, pedals and grips the real rider uses, a little larger than the real bird,
so that the real pair is found inside it when it cracks open (match_pose and toon_bike.match_bike put it there).

    root = build_toon(parent=None, name='toon', seed=1, lod=0)
    set_toon(root, t, crank, wheel, mood, look=(0, 0), blink=0.0, wind=0.0, breath=None, wet=0.0)
    toon_objects(root)                      every mesh and curves object, posed in place
    match_pose(t, crank, mood, look)        keys for pelican.Pelican.pose that sit the real bird in the cartoon
    performance(t, mood)                    suggested look, blink and wind for this moment

Any state is computed from the rest shape and the arguments alone.
"""
import math

import bpy
import numpy as np

from . import geo, mats
from .bike import LEG_FOLDED, LEG_OUT, SEAT, SEAT_PITCH, THETA0, _hip, _on_pedal, _shin, px
from .geo import TAU, Builder, V, catmull, norm, rot_x, rot_y, rot_z, smoothstep
from .toon_bike import ToonBike, drops, lerp_node, match_bike, wet_of           # noqa: F401 (match_bike: for the integrator)

C0 = V(*SEAT)
PIVOT = V(-0.205, 0.0, 0.720)               # where it sits
H0, HEAD_PITCH = V(0.185, 0.0, 1.042), 0.27     # the real rider's head
HINGE, OPEN0 = V(0.214, 0.0, 1.004), 0.24       # the jaw as sculpted stands this far open
K = 40                                          # stations between body and head
LEGSIDE = {'L': 1, 'R': -1}
BONES = ['sp%d' % i for i in range(K)] + ['jaw', 'tail', 'tongue'] + [n + s for s in 'LR' for n in (
    'drum', 'tars', 'foot', 'hand', 'elbow', 'eye', 'brow')]
BI = {n: i for i, n in enumerate(BONES)}

WHITE = V(0.77, 0.765, 0.75)
SHADE = V(0.52, 0.60, 0.84)                     # the drawing's lavender in the hollows of the plumage
INK = V(0.012, 0.013, 0.030)
ORANGE, YELLOW, RED = V(0.72, 0.165, 0.001), V(0.89, 0.385, 0.006), V(0.44, 0.014, 0.001)
LEG = V(0.72, 0.180, 0.002)

# the body, neck and head as outline pairs in the plane of the ride: back (x, z), belly (x, z), half width, egg
BODY = np.array([
    (-0.462, 0.795, -0.462, 0.780, 0.010, 0.00), (-0.440, 0.826, -0.447, 0.754, 0.050, 0.02),
    (-0.385, 0.872, -0.385, 0.724, 0.095, 0.06), (-0.300, 0.920, -0.290, 0.706, 0.132, 0.11),
    (-0.200, 0.966, -0.180, 0.699, 0.158, 0.13), (-0.105, 0.988, -0.060, 0.696, 0.167, 0.15),
    (-0.028, 0.997, 0.045, 0.712, 0.160, 0.13), (0.020, 1.006, 0.125, 0.752, 0.140, 0.10),
    (0.047, 1.021, 0.172, 0.812, 0.110, 0.06), (0.065, 1.040, 0.187, 0.868, 0.084, 0.02),
    (0.080, 1.068, 0.189, 0.915, 0.0715, 0.00), (0.103, 1.097, 0.196, 0.950, 0.0670, 0.00),
    (0.140, 1.119, 0.213, 0.970, 0.0675, 0.03), (0.182, 1.124, 0.234, 0.978, 0.0665, 0.05),
    (0.222, 1.111, 0.254, 0.985, 0.0590, 0.04), (0.250, 1.086, 0.272, 0.996, 0.046, 0.00),
    (0.268, 1.058, 0.280, 1.015, 0.028, 0.00), (0.273, 1.040, 0.278, 1.030, 0.006, 0.00)])
NT = len(BODY) - 1
NECK0, NECK1 = 5.8, 12.2                        # table rows between which the neck bends
# the upper bill: top (x, z), bottom (x, z), half width
BILL = np.array([
    (0.222, 1.070, 0.234, 1.008, 0.034), (0.262, 1.066, 0.272, 0.996, 0.0405), (0.300, 1.051, 0.306, 0.984, 0.0385),
    (0.360, 1.031, 0.364, 0.967, 0.0345), (0.440, 1.004, 0.442, 0.945, 0.0310), (0.530, 0.974, 0.531, 0.919, 0.0295),
    (0.620, 0.945, 0.620, 0.895, 0.0310), (0.690, 0.922, 0.690, 0.876, 0.0325), (0.738, 0.906, 0.733, 0.862, 0.0300),
    (0.772, 0.889, 0.760, 0.847, 0.0240), (0.794, 0.867, 0.776, 0.832, 0.0165), (0.802, 0.842, 0.786, 0.817, 0.0095),
    (0.798, 0.816, 0.789, 0.806, 0.0034)])
# the lower jaw, one side: x, z of its top edge, half width between the two blades
JAW = np.array([(0.2095, 1.0165, 0.0400), (0.243, 0.994, 0.0405), (0.300, 0.964, 0.0365), (0.400, 0.905, 0.0330), (0.500, 0.846, 0.0295),
                (0.600, 0.786, 0.0240), (0.660, 0.748, 0.0165), (0.694, 0.725, 0.0085), (0.710, 0.713, 0.0000)])
# the pouch: fraction along the jaw, its lowest outline there (x, z), how far it bellies out sideways
POUCH = np.array([(0.00, 0.202, 0.988, 0.000), (0.05, 0.186, 0.945, 0.024), (0.12, 0.186, 0.890, 0.042), (0.21, 0.205, 0.832, 0.052),
                  (0.32, 0.250, 0.782, 0.056), (0.44, 0.325, 0.745, 0.055), (0.56, 0.420, 0.722, 0.050), (0.68, 0.515, 0.711, 0.041),
                  (0.80, 0.598, 0.713, 0.028), (0.88, 0.645, 0.721, 0.013), (0.935, 0.674, 0.733, 0.002)])
EYE_C, EYE_R = V(0.2130, 0.0440, 1.0590), 0.0340
EYE_AXIS = norm(V(0.44, 1.0, 0.13))


# ---------------------------------------------------------------- small maths

def spline(table, q, x=None):
    """Natural cubic spline through the rows of `table` (at 0, 1, 2 .. or at x), at q."""
    Y = np.asarray(table, float)
    n = len(Y)
    x = np.arange(n, dtype=float) if x is None else np.asarray(x, float)
    h = np.diff(x)
    A, r = np.eye(n), np.zeros_like(Y)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * ((Y[i + 1] - Y[i]) / h[i] - (Y[i] - Y[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, r)
    q = np.clip(np.asarray(q, float), x[0], x[-1])
    i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, n - 2)
    a, b, hh = (x[i + 1] - q)[..., None], (q - x[i])[..., None], h[i][..., None]
    return (m[i] * a ** 3 + m[i + 1] * b ** 3) / (6 * hh) + (Y[i] / hh - m[i] * hh / 6) * a + (Y[i + 1] / hh - m[i + 1] * hh / 6) * b


def rigid(R, about, move=(0, 0, 0)):
    """4x4: turn by R about a point, then move."""
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = V(*about) - R @ V(*about) + V(*move)
    return m


def frame(origin, x, hint):
    x = norm(np.asarray(x, float))
    y = norm(hint - x * np.dot(hint, x))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), origin
    return m


def turn(axis, a):
    axis = norm(axis)
    c, s = math.cos(a), math.sin(a)
    x, y, z = axis
    X = np.array([(0, -z, y), (z, 0, -x), (-y, x, 0)])
    return np.eye(3) + s * X + (1 - c) * X @ X


def lerp3(a, b, k):
    return a * (1 - k) + b * k


def mixc(col, other, k):
    k = np.asarray(k)[..., None]
    return col * (1 - k) + np.asarray(other) * k


# ---------------------------------------------------------------- materials

@mats.cached
def plumage():
    """Every cut feather: fine clean barbs, a soft edge, light through it; it goes slick in the rain."""
    t = mats.Tree('toon_plumage')
    wet = wet_of(t)
    f = t.n('SeparateXYZ', None, Vector=t.attr('fuv').outputs['Vector'])
    b, out, luck = f.outputs['X'], f.outputs['Y'], f.outputs['Z']
    b = t.math('ADD', b, t.math('MULTIPLY', luck, 31.7))
    num = t.math('FLOOR', b)
    ridge = t.math('SUBTRACT', 1.0, t.math('ABSOLUTE', t.math('SUBTRACT', t.math('MULTIPLY', t.math('SUBTRACT', b, num), 2.0), 1.0)))
    chance = t.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=t.n('CombineXYZ', None, X=num, Y=t.math('MULTIPLY', luck, 77.0)).outputs[0]).outputs['Value']
    end = t.math('SUBTRACT', 1.0, t.math('MULTIPLY', t.math('MULTIPLY', chance, chance), 0.17))
    apart = t.math('GREATER_THAN', ridge, t.ramp(out, 0.76, 1.0, 0.0, 0.70))
    alpha = t.math('MULTIPLY', t.math('GREATER_THAN', end, out), apart)
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.math('ADD', 0.93, t.math('MULTIPLY', chance, 0.10)))
    col = t.vmath('MULTIPLY', col, t.math('ADD', 0.88, t.math('MULTIPLY', t.ramp(ridge, 0.0, 0.7), 0.12)))
    col = t.vmath('MULTIPLY', col, lerp_node(t, wet, 1.0, 0.86))
    n = t.bump(ridge, 0.00014, 0.45)
    p = t.principled(Base_Color=col, Roughness=lerp_node(t, wet, t.ramp(t.n('RGBToBW', None, Color=col).outputs[0], 0.05, 0.4, 0.34, 0.54), 0.30), Sheen_Weight=0.30, Sheen_Roughness=0.4, Specular_IOR_Level=0.36,
                     Normal=n, Coat_Weight=t.math('MULTIPLY', wet, 0.45), Coat_Roughness=0.16)
    tr = t.n('BsdfTranslucent', None, Color=col, Normal=n)
    body = t.n('MixShader')
    t.set(body, '0', 0.30)
    t.set(body, '1', p)
    t.set(body, '2', tr)
    cut = t.n('MixShader')
    t.set(cut, '0', alpha)
    t.set(cut, '1', t.n('BsdfTransparent').outputs[0])
    t.set(cut, '2', body.outputs[0])
    t.surface(cut)
    return t.m


@mats.cached
def fuzz():
    t = mats.Tree('toon_fuzz')
    wet = wet_of(t)
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], lerp_node(t, wet, 1.0, 0.88))
    h = t.n('BsdfHairPrincipled', {'parametrization': 'COLOR'}, Color=col)
    for k, val in (('Roughness', lerp_node(t, wet, 0.42, 0.24)), ('Radial Roughness', 0.5), ('IOR', 1.5)):
        t.set(h, k, val)
    d = t.n('BsdfDiffuse', None, Color=col)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.48)
    t.set(mix, '1', h)
    t.set(mix, '2', d)
    t.surface(mix)
    return t.m


@mats.cached
def underdown():
    """What shows between the feathers: soft, matt, a little blue."""
    t = mats.Tree('toon_underdown')
    pos = t.attr('rest').outputs['Vector']
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(pos, 160.0, 4, 0.65), 0.3, 0.7, 0.86, 1.1))
    t.surface(t.principled(Base_Color=col, Roughness=0.75, Sheen_Weight=0.6, Sheen_Roughness=0.5, Subsurface_Weight=0.25,
                           Subsurface_Radius=(1.0, 0.75, 0.6), Subsurface_Scale=0.008, Normal=t.bump(t.noise(pos, 420.0, 4, 0.65), 0.0012, 0.9)))
    return t.m


@mats.cached
def horn():
    """The bill: thick lacquered keratin, light under the surface, fine grain running to the tip."""
    t = mats.Tree('toon_horn')
    wet = wet_of(t)
    pos = t.attr('rest').outputs['Vector']
    grain = t.attr('fuv').outputs['Vector']             # along the bill, round it
    streak = t.noise(t.vmath('MULTIPLY', grain, (5.0, 26.0, 1.0)), 1.0, 5, 0.6)
    fine = t.noise(t.vmath('MULTIPLY', grain, (14.0, 90.0, 1.0)), 1.0, 4, 0.6)
    col = t.attr('col').outputs['Color']
    col = t.mix(t.ramp(streak, 0.46, 0.72, 0.0, 0.46), col, t.vmath('MULTIPLY', col, (0.80, 0.52, 0.30)))
    col = t.mix(t.ramp(fine, 0.50, 0.72, 0.0, 0.50), col, t.vmath('MULTIPLY', col, (1.08, 1.28, 1.3)))
    mott = t.noise(pos, 38.0, 6, 0.68)
    col = t.vmath('MULTIPLY', col, t.ramp(mott, 0.30, 0.72, 0.88, 1.08))
    pit = t.ramp(t.voronoi(t.vmath('MULTIPLY', grain, (30.0, 60.0, 1.0)), 1.0), 0.05, 0.16, 1.0, 0.0)
    pit = t.math('MULTIPLY', pit, t.ramp(t.noise(pos, 30.0, 3), 0.52, 0.62))
    col = t.mix(t.math('MULTIPLY', pit, 0.5), col, (0.22, 0.030, 0.002))
    n = t.bump(t.math('SUBTRACT', t.math('ADD', t.math('MULTIPLY', streak, 1.0), t.math('MULTIPLY', fine, 0.5)), t.math('MULTIPLY', pit, 0.5)), 0.0010, 0.60)
    bead = t.bump(t.math('MULTIPLY', drops(t, pos, 190.0), wet), 0.0012, 0.9)
    t.surface(t.principled(Base_Color=col, Roughness=t.ramp(fine, 0.3, 0.7, 0.27, 0.42), Normal=n, Subsurface_Weight=0.18,
                           Subsurface_Radius=(1.0, 0.42, 0.10), Subsurface_Scale=0.010, Coat_Weight=lerp_node(t, wet, 0.55, 1.0),
                           Coat_Roughness=lerp_node(t, wet, 0.09, 0.03), Coat_Normal=bead, Specular_IOR_Level=0.5))
    return t.m


@mats.cached
def pouch_skin():
    """A thin wet membrane: a third of the light goes straight through (that is how the fish shows), a third glows."""
    t = mats.Tree('toon_pouch')
    wet = wet_of(t)
    pos = t.attr('rest').outputs['Vector']
    warp = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=22.0, Detail=3.0).outputs['Color'], (0.05, 0.05, 0.05)))
    vein = t.ramp(t.voronoi(warp, 21.0, 'DISTANCE_TO_EDGE'), 0.0, 0.045, 1.0, 0.0)
    vein = t.math('MULTIPLY', vein, t.ramp(t.noise(pos, 13.0, 3), 0.42, 0.62))
    thin = t.ramp(t.voronoi(warp, 58.0, 'DISTANCE_TO_EDGE'), 0.0, 0.05, 1.0, 0.0)
    vein = t.math('MAXIMUM', vein, t.math('MULTIPLY', thin, t.ramp(t.noise(pos, 19.0, 3), 0.50, 0.66, 0.0, 0.55)))
    col = t.mix(t.math('MULTIPLY', vein, 0.62), t.attr('col').outputs['Color'], (0.66, 0.085, 0.004))
    pebble = t.noise(pos, 330.0, 4, 0.6)
    n = t.bump(t.math('ADD', pebble, t.math('MULTIPLY', vein, 1.2)), 0.00045, 0.7)
    p = t.principled(Base_Color=col, Roughness=0.33, Normal=n, Coat_Weight=lerp_node(t, wet, 0.55, 1.0), Coat_Roughness=0.06,
                     Coat_Normal=t.bump(t.math('MULTIPLY', drops(t, pos, 190.0), wet), 0.0012, 0.9, t.bump(pebble, 0.0003, 0.4)),
                     Subsurface_Weight=0.15, Subsurface_Radius=(1.0, 0.35, 0.08), Subsurface_Scale=0.006)
    glow = t.n('BsdfTranslucent', None, Color=col)
    a = t.n('MixShader')
    t.set(a, '0', 0.50)
    t.set(a, '1', p)
    t.set(a, '2', glow)
    clear = t.n('BsdfTransparent', None, Color=t.vmath('MULTIPLY', col, (1.05, 0.95, 0.75)))
    face = t.n('LayerWeight', None, Blend=0.35).outputs['Facing']
    b = t.n('MixShader')
    t.set(b, '0', t.ramp(face, 0.0, 0.85, 0.46, 0.05))
    t.set(b, '1', a.outputs[0])
    t.set(b, '2', clear.outputs[0])
    t.surface(b)
    return t.m


@mats.cached
def flesh():
    """Lids, mouth, tongue, legs and feet: soft skin with a dimpled grain, moist."""
    t = mats.Tree('toon_flesh')
    wet = wet_of(t)
    pos = t.attr('rest').outputs['Vector']
    cell = t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 120.0), (0.003, 0.003, 0.003))), 270.0, 'DISTANCE_TO_EDGE')
    dimple = t.ramp(cell, 0.0, 0.32)
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(pos, 42.0, 5, 0.6), 0.3, 0.7, 0.84, 1.14))
    col = t.mix(t.ramp(dimple, 0.0, 1.0, 0.26, 0.0, False), col, t.vmath('MULTIPLY', col, (0.72, 0.45, 0.35)))
    t.surface(t.principled(Base_Color=col, Roughness=lerp_node(t, wet, 0.40, 0.26), Normal=t.bump(dimple, 0.00030, 0.40), Subsurface_Weight=0.32,
                           Subsurface_Radius=(1.0, 0.32, 0.10), Subsurface_Scale=0.010, Coat_Weight=lerp_node(t, wet, 0.28, 1.0),
                           Coat_Roughness=lerp_node(t, wet, 0.16, 0.05), Coat_Normal=t.bump(t.math('MULTIPLY', drops(t, pos), wet), 0.0010, 0.9)))
    return t.m


@mats.cached
def moist():
    """Inside of the mouth, the fish, the claws: smooth, wet, coloured by the vertices."""
    t = mats.Tree('toon_moist')
    pos = t.attr('rest').outputs['Vector']
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(pos, 70.0, 4), 0.3, 0.7, 0.85, 1.12))
    t.surface(t.principled(Base_Color=col, Roughness=0.30, Coat_Weight=0.7, Coat_Roughness=0.06, Subsurface_Weight=0.2,
                           Subsurface_Radius=(1.0, 0.3, 0.2), Subsurface_Scale=0.006, Normal=t.bump(t.noise(pos, 260.0, 3), 0.0004, 0.5)))
    return t.m


@mats.cached
def eyeball():
    """fuv = (0 at the pupil's edge .. 1 at the limbus, angle, 0 pupil | 1 iris | 2 white)."""
    t = mats.Tree('toon_eyeball')
    f = t.n('SeparateXYZ', None, Vector=t.attr('fuv').outputs['Vector'])
    s, ang, kind = f.outputs['X'], f.outputs['Y'], f.outputs['Z']
    ring = t.n('CombineXYZ', None, X=t.math('COSINE', ang), Y=t.math('SINE', ang), Z=t.math('MULTIPLY', s, 0.16)).outputs[0]
    f1 = t.noise(ring, 9.0, 3, 0.6)
    f2 = t.noise(ring, 34.0, 3, 0.6)
    col = t.mix(t.ramp(s, 0.05, 0.75), (1.0, 0.42, 0.030), (0.62, 0.150, 0.006))
    col = t.mix(t.ramp(f1, 0.40, 0.66, 0.0, 0.85), col, (1.0, 0.62, 0.10))
    col = t.vmath('MULTIPLY', col, t.ramp(f2, 0.30, 0.70, 0.42, 1.45))
    col = t.mix(t.ramp(s, 0.0, 0.16, 0.85, 0.0), col, (0.20, 0.035, 0.004))                 # the ruff round the pupil
    col = t.mix(t.ramp(s, 0.74, 1.0), col, (0.045, 0.010, 0.004))                           # and the dark edge
    white = t.mix(t.ramp(s, 1.0, 1.9), (0.62, 0.52, 0.44), (0.88, 0.87, 0.84))
    pos = t.attr('rest').outputs['Vector']
    vein = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 150.0), (0.02, 0.02, 0.02))), 95.0, 'DISTANCE_TO_EDGE'), 0.0, 0.03, 1.0, 0.0)
    white = t.mix(t.math('MULTIPLY', vein, t.ramp(s, 1.6, 2.7, 0.0, 0.35)), white, (0.70, 0.12, 0.08))
    col = t.mix(t.math('GREATER_THAN', kind, 1.5), col, white)
    col = t.mix(t.math('LESS_THAN', kind, 0.5), col, (0.0012, 0.0010, 0.0014))
    t.surface(t.principled(Base_Color=col, Roughness=0.38, Specular_IOR_Level=t.ramp(kind, 0.4, 0.6, 0.0, 0.5), Subsurface_Weight=t.ramp(kind, 1.4, 1.6, 0.0, 0.30), Subsurface_Radius=(1.0, 0.45, 0.3),
                           Subsurface_Scale=0.004, Normal=t.bump(f2, 0.0004, 0.6)))
    return t.m


@mats.cached
def cornea():
    """The wet front of the eye. Not refractive: it must let the light in to the iris and still catch the sun."""
    t = mats.Tree('toon_cornea')
    g = t.n('MixShader')
    t.set(g, '0', 0.45)
    t.set(g, '1', t.n('BsdfGlossy', None, Color=(1, 1, 1, 1), Roughness=0.03).outputs[0])
    t.set(g, '2', t.n('BsdfGlossy', None, Color=(1, 1, 1, 1), Roughness=0.17).outputs[0])
    mix = t.n('MixShader')
    t.set(mix, '0', t.n('Fresnel', None, IOR=1.45).outputs[0])
    t.set(mix, '1', t.n('BsdfTransparent').outputs[0])
    t.set(mix, '2', g.outputs[0])
    # the painter's highlight: a white spot where a high window would be mirrored, lit by whatever light there is
    q = t.n('SeparateXYZ', None, Vector=t.n('TexCoord').outputs['Reflection']).outputs
    rf = t.n('CombineXYZ', None, X=q['X'], Y=t.math('MULTIPLY', t.math('ABSOLUTE', q['Y']), -1.0), Z=q['Z']).outputs[0]
    dot = lambda d: t.n('VectorMath', {'operation': 'DOT_PRODUCT'}, **{'0': rf, '1': tuple(norm(V(*d)))}).outputs['Value']
    spot = t.ramp(dot((0.42, -0.62, 0.78)), 0.948, 0.966)
    lit = t.n('MixShader')
    t.set(lit, '0', t.math('MULTIPLY', spot, 0.94))
    t.set(lit, '1', mix.outputs[0])
    t.set(lit, '2', t.n('BsdfDiffuse', None, Color=(0.95, 0.95, 0.95, 1)).outputs[0])
    t.surface(lit)
    return t.m


# ---------------------------------------------------------------- feathers

def _half(kind, x):
    if kind == 'scallop':
        a, xm, xe, p = 0.30, 0.56, 0.52, 2.2
    elif kind == 'spike':
        a, xm, xe, p = 0.45, 0.30, 0.25, 1.35
    else:
        a, xm, xe, p = 0.34, 0.34, 0.70, 2.4
    w = a + (1 - a) * np.sin(np.clip(x / xm, 0, 1) * math.pi / 2)
    return w * np.sqrt(np.clip(1 - (np.maximum(x - xe, 0) / (1 - xe)) ** p, 0, 1)) if kind != 'spike' else \
        w * np.clip(1 - (np.maximum(x - xe, 0) / (1 - xe)) ** p, 0, 1)


BARB = {'scallop': 44, 'blade': 120, 'spike': 90}


def petals(kind, root, x, z, length, width, color, rng, nx=11, ny=7, curl=0.0, bend=0.0, camber=0.22, tipc=None, tip_at=0.6, shade=0.55, edge=0.35, shaft=None, part=1.0):
    """Many feathers at once. root, x (along), z (out) are (n, 3). Returns verts (n, m, 3), quads, colours, fuv and how far
    out along the feather each vertex is (n, m) with the outward direction (n, 3)."""
    n = len(root)
    x = norm(x)
    z = norm(z - x * np.sum(z * x, axis=1, keepdims=True))
    y = np.cross(z, x)
    u = 1 - (1 - np.linspace(0, 1, nx)) ** 1.5
    w = np.linspace(-1, 1, ny)
    U, W = np.meshgrid(u, w, indexing='ij')
    U, W = U.ravel(), W.ravel()
    half = _half(kind, U)
    L, D = np.broadcast_to(length, (n,))[:, None], np.broadcast_to(width, (n,))[:, None] / 2
    curl, bend = np.broadcast_to(curl, (n,))[:, None], np.broadcast_to(bend, (n,))[:, None]
    # a vane that has parted once or twice, and a slight wave
    k1, d1 = rng.uniform(0.45, 0.94, (n, 2)), rng.uniform(0.04, 0.26, (n, 2)) * (rng.random((n, 2)) < 0.62) * part
    notch = np.zeros((n, len(U)))
    for s in (0, 1):
        hit = (W > 0) if s else (W < 0)
        notch += d1[:, s:s + 1] * np.exp(-((U[None] - k1[:, s:s + 1]) / 0.035) ** 2) * hit[None] * np.abs(W)[None]
    wide = half[None] * (1 - notch)
    ph = rng.uniform(0, TAU, (n, 1))
    along = (U - 0.10 * np.abs(W) ** 1.6 * (1 - U))[None] * L
    side = W[None] * wide * D + bend * U[None] ** 2 * L
    up = (-camber * W[None] ** 2 * half[None] + 0.13 * np.exp(-(W[None] / 0.16) ** 2) * (1 - 0.6 * U[None]) + 0.05 * np.sin(U[None] * 5 + ph) * W[None]) * D \
        + curl * U[None] ** 2 * L
    v = root[:, None, :] + x[:, None, :] * along[..., None] + y[:, None, :] * side[..., None] + z[:, None, :] * up[..., None]
    base = np.broadcast_to(color, (n, 3))[:, None, :] * np.ones((1, len(U), 1))
    if tipc is not None:
        k = smoothstep(tip_at - 0.12, tip_at + 0.12, U)[None, :, None]
        base = base * (1 - k) + np.asarray(tipc) * k
    lum = base.max(axis=-1, keepdims=True)
    tint = SHADE / SHADE.max()
    deep = (shade * smoothstep(0.62, 0.05, U) + edge * smoothstep(0.55, 1.0, np.abs(W)) * smoothstep(1.0, 0.5, U))[None, :, None]
    col = base * (1 - deep) + lum * tint * 0.80 * deep
    if shaft is not None:
        k = (np.exp(-(W / 0.10) ** 2) * smoothstep(1.0, 0.55, U))[None, :, None]
        col = col * (1 - k) + np.asarray(shaft) * k
    fuv = np.empty((n, len(U), 3), np.float32)
    fuv[..., 0] = (U * BARB[kind] - np.abs(W) * BARB[kind] * 0.22 + (W < 0) * 200)[None]
    fuv[..., 1] = np.maximum(np.abs(W), smoothstep(0.93, 1.0, U))[None]
    fuv[..., 2] = rng.random(n)[:, None]
    q = geo.grid_faces(nx, ny)
    quads = (q[None] + (np.arange(n) * nx * ny)[:, None, None]).reshape(-1, 4)
    return v, quads, col, fuv, np.broadcast_to(U ** 2, (n, len(U))) * L, z


def edge_barbs(kind, root, x, z, length, width, color, rng, per, curl=0.0, camber=0.22, thick=0.00016, reach=0.16):
    """Short hairs standing off the rims of feathers: the fuzz that takes the rim light. Strands (m, 4, 3), radii, colours, owner."""
    n = len(root)
    x = norm(x)
    z = norm(z - x * np.sum(z * x, axis=1, keepdims=True))
    y = np.cross(z, x)
    own = np.repeat(np.arange(n), per)
    m = len(own)
    s = np.where(rng.random(m) < 0.5, 1.0, -1.0)
    u = 1 - rng.random(m) ** 1.5 * 0.75
    h = _half(kind, u)
    L, D = np.broadcast_to(length, (n,))[own], np.broadcast_to(width, (n,))[own] / 2
    c = np.broadcast_to(curl, (n,))[own]
    end = np.where(u > 0.985, rng.uniform(-1, 1, m), 1.0) * s
    a = root[own] + x[own] * (u * L)[:, None] + y[own] * (end * h * D * 0.93)[:, None] + z[own] * ((-camber * h) * D + c * u * u * L)[:, None]
    out = norm(y[own] * (s * h ** 0.5)[:, None] + x[own] * (1.25 - 0.6 * h)[:, None] + z[own] * rng.normal(0.10, 0.22, m)[:, None] + rng.normal(0, 0.16, (m, 3)))
    ln = (reach * L * rng.uniform(0.35, 1.0, m))[:, None]
    fall = x[own] * 0.30 - z[own] * 0.12
    pts = np.stack([a + (out * k + fall * k * k) * ln for k in (-0.15, 0.3, 0.68, 1.0)], axis=1)
    rad = np.array([1.0, 0.85, 0.55, 0.12])[None] * (thick * rng.uniform(0.7, 1.3, m))[:, None]
    return pts, rad, np.broadcast_to(color, (n, 3))[own], own


# ---------------------------------------------------------------- the bird

class Piece:
    """One object, bound: rest points, bones and weights, and which way each point flutters."""

    def __init__(self, toon, name, mat, kind='MESH'):
        self.toon, self.name, self.mat, self.kind = toon, name, mat, kind
        self.B = Builder()
        self.idx, self.wt, self.flut, self.ph = [], [], [], []
        self.radius, self.count = [], []

    def bind(self, n, w, flut=None, phase=None):
        idx, wt = w
        self.idx.append(np.broadcast_to(idx, (n, idx.shape[-1])))
        self.wt.append(np.broadcast_to(wt, (n, wt.shape[-1])))
        self.flut.append(np.zeros((n, 3)) if flut is None else flut)
        self.ph.append(np.zeros(n) if phase is None else np.broadcast_to(phase, (n,)))

    def add(self, v, w, quads=None, tris=None, color=WHITE, fuv=None, flut=None, phase=None):
        v = np.asarray(v, float).reshape(-1, 3)
        c = np.asarray(color, float)
        self.B.add(v, quads, tris, c if c.ndim == 1 else c.reshape(-1, 3), None if fuv is None else np.asarray(fuv).reshape(-1, 3))
        self.bind(len(v), w, flut, phase)

    def feathers(self, made, w):
        """made: from petals(); w: weights per feather (n, k)."""
        v, quads, col, fuv, far, z = made
        n, m = v.shape[:2]
        idx, wt = np.broadcast_to(w[0], (n, w[0].shape[-1])), np.broadcast_to(w[1], (n, w[1].shape[-1]))
        ph = self.toon.rng.uniform(0, TAU, n)
        self.add(v, (np.repeat(idx, m, 0), np.repeat(wt, m, 0)), quads=quads, color=col, fuv=fuv,
                 flut=(z[:, None, :] * far[..., None]).reshape(-1, 3), phase=np.repeat(ph, m))

    def strands(self, pts, radius, color, w):
        n, m = pts.shape[:2]
        self.B.add(pts.reshape(-1, 3), color=np.repeat(np.broadcast_to(color, (n, 3)), m, 0))
        self.radius.append(radius.reshape(-1))
        self.count += [m] * n
        self.bind(n * m, (np.repeat(np.broadcast_to(w[0], (n, w[0].shape[-1])), m, 0), np.repeat(np.broadcast_to(w[1], (n, w[1].shape[-1])), m, 0)))

    def done(self):
        if not self.B.n:
            return self
        T = self.toon
        k = max(i.shape[1] for i in self.idx)
        pad = lambda a: np.pad(a, ((0, 0), (0, k - a.shape[1])))
        self.idx = np.concatenate([pad(i) for i in self.idx]).astype(np.int32)
        self.wt = np.concatenate([pad(i) for i in self.wt]).astype(np.float32)
        self.flut = np.concatenate(self.flut).astype(np.float32)
        self.ph = np.concatenate(self.ph).astype(np.float32)
        self.moves = bool(np.abs(self.flut).max() > 0)
        v, c, _, _ = self.B.arrays()
        self.rest = v.astype(np.float32)
        used = self.wt.max(axis=0) > 0
        self.idx, self.wt = self.idx[:, used], self.wt[:, used]
        # all points of a strand share its weights, so a strand needs one matrix, not four
        self.per = self.count[0] if self.kind != 'MESH' and len(set(self.count)) == 1 else 1
        name = '%s_%s' % (T.name, self.name)
        if self.kind == 'MESH':
            self.ob = self.B.object(name, self.mat, T.root)
        else:
            cu = bpy.data.hair_curves.new(name)
            cu.add_curves(self.count)
            cu.attributes['position'].data.foreach_set('vector', self.rest.ravel())
            rad = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
            rad.data.foreach_set('value', np.concatenate(self.radius).astype(np.float32))
            rgba = np.ones((len(v), 4), np.float32)
            rgba[:, :3] = c
            cu.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', rgba.ravel())
            cu.materials.append(self.mat)
            self.ob = geo.link(bpy.data.objects.new(name, cu), parent=T.root)
        T.pieces.append(self)
        T.obs.append(self.ob)
        self.B = None
        return self

    def write(self, v):
        v = np.asarray(v, np.float32)
        if self.kind == 'MESH':
            self.ob.data.vertices.foreach_set('co', v.ravel())
            self.ob.data.update()
        else:
            self.ob.data.attributes['position'].data.foreach_set('vector', v.ravel())
            self.ob.data.update_tag()

    def pose(self, M, ruffle, gust, t):
        M = M.astype(np.float32)
        r = self.rest
        if self.moves and (ruffle or gust):
            r = r + self.flut * (ruffle + gust * np.sin(self.ph + np.float32(t * 21.0)) * (0.6 + 0.4 * np.sin(self.ph * 3 + np.float32(t * 8.3))))[:, None]
        idx, wt = self.idx[::self.per], self.wt[::self.per]
        m = M[idx[:, 0], :3] * wt[:, 0, None, None]
        for k in range(1, idx.shape[1]):
            m += M[idx[:, k], :3] * wt[:, k, None, None]
        r = r.reshape(-1, self.per, 3)
        self.write(np.matmul(r, m[:, :, :3].transpose(0, 2, 1)) + m[:, None, :, 3])


def on(bone, n=1):
    return np.full((n, 1), BI[bone]), np.ones((n, 1))


def spine(b):
    """Weights for a share b of the way from body (0) to head (1)."""
    x = np.clip(np.atleast_1d(b), 0, 1) * (K - 1)
    i = np.minimum(x.astype(int), K - 2)
    f = x - i
    return np.stack([i, i + 1], axis=1), np.stack([1 - f, f], axis=1)


def blend_weights(*parts):
    """[(bone or weights, share (n,))...]"""
    idx, wt = [], []
    for w, k in parts:
        k = np.asarray(k, float)
        if isinstance(w, str):
            w = on(w, len(k))
        idx.append(np.broadcast_to(w[0], (len(k), w[0].shape[1])))
        wt.append(np.broadcast_to(w[1], (len(k), w[1].shape[1])) * k[:, None])
    return np.concatenate(idx, axis=1), np.concatenate(wt, axis=1)


def body_at(t, th):
    """Points of the body's skin: t in table rows (0 tail .. NT forehead), th round it (0 left, pi/2 back)."""
    r = spline(BODY, t)
    D, E = np.stack([r[..., 0], 0 * r[..., 0], r[..., 1]], -1), np.stack([r[..., 2], 0 * r[..., 0], r[..., 3]], -1)
    w, egg = np.maximum(r[..., 4], 0.001), r[..., 5]
    c, s = np.cos(th), np.sin(th)
    c = np.sign(c) * np.abs(c) ** 0.94
    p = (D + E) / 2 + (D - E) / 2 * s[..., None]
    p[..., 1] += w * c * (1 - egg * s)
    return p


def neck_share(t):
    return smoothstep(NECK0, NECK1, t)


def soft_most(a, b, w):
    """The larger of two numbers with the corner rounded off over about w."""
    return 0.5 * (a + b + math.sqrt((a - b) ** 2 + w * w))


def pedal_leg(theta, side):
    """bike.rider_pose's leg without its two corners: there the leg goes dead straight at the far side of the stroke, which
    throws the hock 25 mm in one frame. Here the foot rises on its toes a little sooner and the knee never locks."""
    a = theta + (math.pi if side > 0 else 0.0)
    hip, (foot, tilt), long = _hip(side), _on_pedal(a, side), SHIN[0]
    away = float(np.linalg.norm(hip - foot))
    straight = (hip - foot) / away
    near = -soft_most(-away, -(long + LEG_OUT - GIVE), 0.022)
    foot, tilt = foot + straight * (away - near), tilt + 7.0 * (away - near)
    back = norm(V(-1, 0, 0) + straight * straight[0])
    span = min(soft_most(near - long + GIVE, LEG_FOLDED, 0.022), LEG_OUT + 0.004)
    c = max(-1.0, min(1.0, (near * near + long * long - span * span) / (2 * near * long)))
    shin = rot_z(-0.20 * side) @ ((straight * c + back * math.sqrt(1 - c * c)) * long)
    return foot, tilt, 0.20 * side, shin


GIVE = 0.018
SHIN = (_shin(),)


class Toon:
    def __init__(self, parent, name, seed, lod):
        self.name, self.seed, self.lod = name, seed, lod
        self.rng = np.random.default_rng(100 + seed)
        self.root = geo.empty(name, parent)
        self.pieces, self.obs = [], []
        self.bike = ToonBike(name + '_bike', self.root, seed)
        self.obs += self.bike.obs
        self.thin = 0.45 if lod else 1.0
        self.legs0 = self._legs(0.0, np.eye(4), 0.0, 0.0)
        self._skin()
        self._coat()
        self._head_fuzz()
        self._wings()
        self._hands()
        self._thighs()
        self._shanks()
        self._feet()
        self._tail()
        self._bill()
        self._jaw()
        self._fish()
        self._eyes()
        self._brows()
        self._crest()
        self.set(0.0, 0.0, 0.0, 0.0)

    def piece(self, name, mat, kind='MESH'):
        return Piece(self, name, mat, kind)

    # ------------------------------------------------------------ body, neck and head

    def bare(self, p):
        """1 on the naked orange skin of the face: round the eye and on to the bill."""
        q = np.stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]], axis=1)
        d = np.linalg.norm(q - EYE_C, axis=1) + (geo.noise(p, 160.0, 5) - 0.5) * 0.004
        ring = smoothstep(0.0435, 0.0395, d)
        line = 0.247 - 0.10 * np.abs(p[:, 2] - 1.035)
        lore = smoothstep(0.0, 0.006, p[:, 0] - line)
        return np.maximum(ring, lore)

    def _skin(self):
        nt, nth = (110, 64) if self.lod else (190, 112)
        t, th = np.linspace(0, NT, nt), np.linspace(0, TAU, nth, endpoint=False)
        T, H = np.meshgrid(t, th, indexing='ij')
        v = body_at(T.ravel(), H.ravel())
        q = geo.grid_faces(nt, nth, True, flip=True)
        tri = np.concatenate([q[:, :3], q[:, [0, 2, 3]]])
        n = geo.vertex_normals(v, tri)
        if np.sum(n * (v - V(-0.1, 0, 0.83))) < 0:
            n, q, tri = -n, q[:, ::-1], tri[:, ::-1]
        # cheeks, a brow over each eye, a socket for the ball
        a = np.stack([v[:, 0], np.abs(v[:, 1]), v[:, 2]], axis=1)
        d = 0.0085 * np.exp(-(np.linalg.norm((a - V(0.196, 0.058, 1.000)) / V(1.25, 1, 1), axis=1) / 0.024) ** 2)
        de = np.linalg.norm(a - EYE_C, axis=1)
        d += 0.0045 * np.exp(-((de - 0.044) / 0.008) ** 2)
        v = v + n * d[:, None]
        # the socket: whatever would stand in front of the eyeball is pushed in behind it
        flip = np.where(v[:, 1:2] < 0, -1.0, 1.0) * V(0, 1, 0) + V(1, 0, 1)
        a = v * flip - EYE_C
        ax = a @ EYE_AXIS
        rad = np.linalg.norm(a - ax[:, None] * EYE_AXIS, axis=1)
        deep = np.minimum(ax, -0.013 + 0.018 * (rad / 0.037) ** 4)
        v = v + (EYE_AXIS * np.where((rad < 0.050) & (ax > -0.02), deep - ax, 0)[:, None]) * flip
        self.skin = dict(v=v, n=n, tri=tri, t=T.ravel(), th=H.ravel(), w=spine(neck_share(T.ravel())))
        dt = body_at(np.maximum(T.ravel() - 0.02, 0), H.ravel()) - body_at(np.minimum(T.ravel() + 0.02, NT), H.ravel())
        self.skin['back'] = norm(dt - n * np.sum(dt * n, axis=1, keepdims=True))       # toward the tail, along the skin
        bare = self.bare(v)
        col = mixc(np.tile(lerp3(WHITE, SHADE, 0.40), (len(v), 1)), lerp3(ORANGE, YELLOW, 0.55), bare)
        P = self.piece('skin', underdown())
        P.add(v, self.skin['w'], quads=q, color=col)
        P.done()
        P.ob.data.materials.append(flesh())
        P.ob.data.polygons.foreach_set('material_index', (bare[q].mean(1) > 0.5).astype(np.int32))

    def soft(self, t, n):
        """Where the plumage is plush rather than cut feathers: head, neck and the whole breast."""
        front = smoothstep(-0.05, 0.45, n @ V(0.90, 0, -0.30))
        return np.maximum(smoothstep(7.6, 9.2, t), smoothstep(4.7, 6.3, t) * front)

    def _pick(self, count, weight):
        """Random points on the skin, more where weight(v) is high: barycentric mix of what the skin knows."""
        s = self.skin
        a, b, c = (s['v'][s['tri'][:, k]] for k in range(3))
        cen = (a + b + c) / 3
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) * weight(cen, s['t'][s['tri'][:, 0]], s['n'][s['tri'][:, 0]])
        tri = self.rng.choice(len(area), count, p=area / area.sum())
        r1, r2 = np.sqrt(self.rng.random(count)), self.rng.random(count)
        w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], axis=1)[..., None]
        T = s['tri'][tri]
        get = lambda k: np.sum(s[k][T] * w, axis=1)
        return get('v'), norm(get('n')), norm(get('back')), np.sum(s['t'][T] * w[..., 0], axis=1)

    def _coat(self):
        """Layered contour feathers over body and neck, small at the throat, broad on the back."""
        rng, s = self.rng, self.skin
        grow = 1.35 if self.lod else 1.0

        ln = np.interp(s['t'], [0, 1, 3, 5, 6.5, 8, 9.2, 10.2], [0.030, 0.046, 0.058, 0.060, 0.052, 0.038, 0.027, 0.020]) * grow
        tri = s['tri']
        tt = s['t'][tri].mean(1)
        rad = ln[tri].mean(1) * 0.40
        rad[(tt > 10.0) | (self.soft(tt, s['n'][tri[:, 0]]) > 0.72)] = 0
        p, n, near, _ = geo.surface_sample(s['v'], s['n'], tri, lambda c: rad, rng, density=5.0)
        t, L = s['t'][near], ln[near] * rng.uniform(0.86, 1.14, len(near))
        x = norm(s['back'][near] + n * 0.07 + rng.normal(0, 0.06, (len(p), 3)))
        W = L * np.interp(t, [0, 5, 8, 10], [0.74, 0.76, 0.66, 0.56]) * rng.uniform(0.9, 1.1, len(p))
        tone = WHITE * (1 + rng.normal(0, 0.025, len(p)))[:, None]
        under = smoothstep(0.80, 0.70, p[:, 2])[:, None]
        tone = tone * (1 - 0.18 * under) + SHADE * 0.18 * under
        made = petals('scallop', p - n * 0.002, x, n, L, W, tone, rng, 9 if self.lod else 12, 5 if self.lod else 7, curl=rng.normal(0.0, 0.02, len(p)),
                      bend=rng.normal(0, 0.03, len(p)), shade=0.40, edge=0.20)
        w = (s['w'][0][near], s['w'][1][near])
        P = self.piece('coat', plumage())
        P.feathers(made, w)
        P.done()
        F = self.piece('coatfuzz', fuzz(), 'CURVES')
        pts, r, c, own = edge_barbs('scallop', p - n * 0.002, x, n, L, W, tone, rng, 6 if self.lod else 16)
        F.strands(pts, r, c * 0.98, (w[0][own], w[1][own]))
        self.coat_count = len(p)
        F.done()

    def _head_fuzz(self):
        """Short dense plush on head and neck, combed back from the bill, in soft clumps."""
        rng = self.rng
        n = int(98000 * self.thin)

        def want(c, t, nn):
            return self.soft(t, nn) * (1 - self.bare(c)) * smoothstep(NT - 0.3, NT - 1.2, t) * np.interp(t, [6, 9, 11], [0.55, 0.75, 1.0])
        p, nor, back, t = self._pick(n, want)
        keep = self.bare(p) < 0.45
        p, nor, back, t = p[keep], nor[keep], back[keep], t[keep]
        m = len(p)
        crown = smoothstep(11.0, 12.6, t) * smoothstep(0.55, 0.9, nor[:, 2])
        L = (np.interp(t, [4.7, 7.0, 9, 11, 13, 15, 17], [0.030, 0.029, 0.021, 0.0150, 0.0125, 0.0085, 0.006]) + 0.004 * crown) * rng.uniform(0.7, 1.2, m)
        # clumps: strands near one another lean to a common point
        cell = np.floor(p / np.interp(t, [5, 8, 11], [0.0125, 0.0100, 0.0078])[:, None] + geo.noise(p, 60.0, 3)[:, None] * 0.8).astype(np.int64)
        key = (cell[:, 0] * 73856093) ^ (cell[:, 1] * 19349663) ^ (cell[:, 2] * 83492791)
        _, inv = np.unique(key, return_inverse=True)
        cnt = np.bincount(inv)
        mid = np.stack([np.bincount(inv, p[:, k]) / cnt for k in range(3)], axis=1)[inv]
        lean = rng.normal(0, 0.16, (len(cnt), 3))[inv]
        d = norm(back + lean + rng.normal(0, 0.10, (m, 3)))
        side = np.cross(nor, d)
        wave = (geo.noise(p, 45.0, 8) - 0.5)[:, None] * 0.6
        rows = []
        for u in (0.0, 0.28, 0.62, 1.0):
            q = p + (d + side * wave * u) * (L * u)[:, None] + nor * (L * (0.62 * u - 0.30 * u * u) + 0.0012 * u)[:, None]
            rows.append(q + (mid + d * (L * u)[:, None] + nor * (0.35 * L * u)[:, None] - q) * (0.36 * u * u))
        pts = np.stack(rows, axis=1)
        r = np.array([1.0, 0.92, 0.62, 0.14])[None] * (np.interp(t, [5, 8, 11], [0.00036, 0.00029, 0.00023]) * rng.uniform(0.7, 1.3, m))[:, None]
        a = np.stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]], axis=1)
        col = np.tile(WHITE * 1.03, (m, 1)) * rng.uniform(0.94, 1.04, m)[:, None]
        blush = np.exp(-(np.linalg.norm((a - V(0.198, 0.064, 1.002)) / V(1.2, 1, 0.9), axis=1) / 0.022) ** 2)
        col = mixc(col, V(0.95, 0.42, 0.34), 0.55 * blush)
        col = mixc(col, V(0.93, 0.78, 0.45), 0.30 * smoothstep(0.93, 0.80, p[:, 2]) * smoothstep(0.10, 0.17, p[:, 0]))     # a cream breast
        P = self.piece('plush', fuzz(), 'CURVES')
        P.strands(pts, r, col, spine(neck_share(t)))
        P.done()

    # ------------------------------------------------------------ wings and hands

    LEAD = [(-0.165, 0.054, 0.984), (-0.080, 0.110, 0.978), (0.000, 0.158, 0.943), (0.062, 0.192, 0.884), (0.115, 0.211, 0.823), (0.162, 0.2125, 0.774),
            (0.192, 0.2085, 0.748)]
    LOW = [(-0.445, 0.084, 0.824), (-0.345, 0.146, 0.773), (-0.222, 0.189, 0.728), (-0.092, 0.212, 0.700), (0.026, 0.221, 0.688), (0.118, 0.221, 0.694),
           (0.172, 0.213, 0.716)]

    def wing_at(self, u, f, side, lift=0.0):
        A, Z = spline(self.LEAD, u * 6), spline(self.LOW, u * 6)
        c = Z - A
        T = spline(self.LEAD, np.minimum(u * 6 + 0.05, 6)) - spline(self.LEAD, np.maximum(u * 6 - 0.05, 0))
        N = norm(np.cross(c, T))
        N = N * np.where(N[..., 1:2] < 0, -1, 1)
        belly = (0.048 * (1 - 0.48 * u) * np.sin(math.pi * np.clip(f, 0, 1.0)) ** 0.8 + lift)[..., None]
        p = A + c * f[..., None] + N * belly
        flip = V(1, side, 1)
        return p * flip, norm(c) * flip, N * flip, norm(T) * flip, np.linalg.norm(c, axis=-1)

    def _wing_weights(self, u, side):
        s = 'L' if side > 0 else 'R'
        h = smoothstep(0.42, 0.98, u)
        return blend_weights(('sp0', (1 - h) ** 2), ('elbow' + s, 2 * h * (1 - h)), ('hand' + s, h * h))

    def _wings(self):
        rng = self.rng
        P, F, U = self.piece('wings', plumage()), self.piece('wingfuzz', fuzz(), 'CURVES'), self.piece('wingbase', underdown())
        dense = 0.75 if self.lod else 1.0
        for side in (1, -1):
            # the web of the wing behind the feathers, and the arm along its front
            uu, ff = np.meshgrid(np.linspace(0.02, 1, 60), np.linspace(0, 0.80, 16), indexing='ij')
            v, *_ = self.wing_at(uu.ravel(), ff.ravel(), side, -0.006)
            U.add(v, self._wing_weights(uu.ravel(), side), quads=geo.grid_faces(60, 16), color=lerp3(WHITE, SHADE, 0.45))
            ua = np.linspace(0.16, 1.0, 60)
            path, _, N, _, _ = self.wing_at(ua, np.full(60, 0.05), side, -0.014)
            r = np.interp(ua, [0.16, 0.35, 0.7, 1.0], [0.012, 0.031, 0.0235, 0.0190])
            v, q, tr = geo.tube(path, r, 32)
            U.add(v, self._wing_weights(np.r_[np.repeat(ua, 32), 0.16, 1.0], side), quads=q, tris=tr, color=lerp3(WHITE, SHADE, 0.22))
            # plush down the arm
            m = int(15000 * self.thin)
            u, a = rng.uniform(0.18, 1.0, m), rng.uniform(0, TAU, m)
            c, along, N, T, _ = self.wing_at(u, np.full(m, 0.05), side, -0.014)
            B2 = norm(np.cross(T, N))
            o = N * np.cos(a)[:, None] + B2 * np.sin(a)[:, None]
            at = c + o * np.interp(u, [0.16, 0.35, 0.7, 1.0], [0.012, 0.031, 0.0235, 0.0190])[:, None]
            tuft = np.floor(u * 46 + 0.5 * np.sin(a * 5)).astype(int) * 40 + np.floor((a + 0.35 * np.sin(u * 60)) / TAU * 13).astype(int)
            _, tuft = np.unique(tuft, return_inverse=True)
            lean, pale = rng.normal(0, 0.26, (tuft.max() + 1, 3))[tuft], rng.uniform(0.84, 1.04, tuft.max() + 1)[tuft]
            d = norm(along + o * 0.42 + T * 0.25 + lean + rng.normal(0, 0.11, (m, 3)))
            L = 0.019 * rng.uniform(0.7, 1.25, m) * np.interp(u, [0.18, 0.6, 1.0], [1.1, 1.0, 0.8])
            pts = np.stack([at + d * (L * k)[:, None] + o * (L * 0.25 * math.sin(k * 2.4))[:, None] for k in (0, 0.33, 0.68, 1.0)], axis=1)
            F.strands(pts, np.array([1, 0.9, 0.6, 0.12])[None] * (0.00026 * rng.uniform(0.7, 1.3, m))[:, None], WHITE * (pale * rng.uniform(0.93, 1.05, m))[:, None], self._wing_weights(u, side))
            # the rows, nearest the lower edge first: black flight feathers, then coverts over them
            rows = [(0.47, 21, 'ink', 0.0), (0.41, 20, 'long', 0.0042), (0.34, 20, 'mid', 0.0065), (0.25, 24, 'mid', 0.0080), (0.17, 28, 'small', 0.0090),
                    (0.10, 33, 'small', 0.0098), (0.035, 38, 'small', 0.0100), (-0.02, 42, 'small', 0.0090)]
            for f, count, kind, lift in rows:
                count = int(count * (dense if kind != 'ink' else 1))
                u0, u1 = {'ink': (0.02, 0.93), 'long': (0.02, 0.96), 'mid': (0.02, 0.98), 'small': (0.03, 1.0)}[kind]
                u = np.linspace(u0, u1, count) + rng.normal(0, 0.004, count)
                p, c, N, T, chord = self.wing_at(u, np.full(count, f), side, lift)
                if kind == 'ink':
                    L = chord * 0.55 + np.interp(u, [0, 0.12, 0.35, 0.7, 1], [0.078, 0.064, 0.047, 0.040, 0.012])
                    W = np.interp(u, [0, 0.10, 0.35], [0.048, 0.044, 0.0345])
                    col, shade, edge, tipc, form, nx, ny, curl = INK, 0.0, 0.0, None, 'blade', 20, 7, -0.03
                elif kind == 'long':
                    L = chord * 0.36 + 0.016
                    W, col, shade, edge, tipc, form, nx, ny, curl = np.full(count, 0.0300), WHITE, 0.55, 0.45, None, 'blade', 18, 7, -0.02
                elif kind == 'mid':
                    L = chord * 0.25 + 0.012
                    W, col, shade, edge, tipc, form, nx, ny, curl = np.full(count, 0.0270), WHITE, 0.55, 0.45, None, 'scallop', 13, 7, -0.01
                else:
                    L = np.minimum(chord * 0.14 + 0.014, 0.046)
                    W, col, shade, edge, tipc, form, nx, ny, curl = L * 0.66, WHITE, 0.50, 0.45, None, 'scallop', 11, 7, 0.0
                j = 0.06 if kind == 'ink' else 0.15
                L, W = L * rng.uniform(1 - j, 1 + j, count), W * rng.uniform(0.92, 1.10, count)
                x = norm(c + T * np.interp(u, [0, 0.5, 1], [-0.05, -0.18, 0.10])[:, None] + N * (0.055 + rng.normal(0, 0.016, count) * (kind != 'ink'))[:, None] + rng.normal(0, 0.022 if kind == 'ink' else 0.055, (count, 3)))
                tone = np.broadcast_to(col, (count, 3)) * ((1 if kind == 'ink' else 0.93) + rng.normal(0, 0.035, count))[:, None]
                w = self._wing_weights(u, side)
                P.feathers(petals(form, p, x, N, L, W, tone, rng, nx, ny, curl=curl, bend=rng.normal(0, 0.02 if kind == 'ink' else 0.05, count), shade=shade, edge=edge,
                                  shaft=V(0.070, 0.080, 0.150) if kind == 'ink' else V(0.50, 0.49, 0.50)), w)
                if kind != 'ink':
                    pts, r, cc, own = edge_barbs(form, p, x, N, L, W, tone, rng, 8 if self.lod else 22, curl=curl, reach=0.10)
                    F.strands(pts, r, cc, (w[0][own], w[1][own]))
        for q in (U, P, F):
            q.done()

    def _hands(self):
        """Four plump finger feathers curled over each grip, a thumb under it, small feathers at the wrist."""
        rng = self.rng
        P, F, C = self.piece('hands', underdown()), self.piece('handfuzz', fuzz(), 'CURVES'), self.piece('cuffs', plumage())
        grip = lambda x: px(np.interp(x, [0, 1], [1118, 1186]), np.interp(x, [0, 1], [416, 399]), 0.0) + V(0, 0.2075, 0)
        for side in (1, -1):
            s = 'L' if side > 0 else 'R'
            flip = V(1, side, 1)
            for i in range(5):
                k = i / 3
                g = grip(0.12 + 0.76 * min(k, 1.0))
                if i < 4:                                       # over the top and down the outside
                    ln = (0.88, 1.0, 0.97, 0.82)[i]
                    ctrl = np.array([(-0.030 + 0.010 * k, -0.004, 0.032), (-0.012 + 0.004 * k, 0.002, 0.0295), (0.001, 0.013, 0.0235), (0.005, 0.0245, 0.0080),
                                     (0.006, 0.0265, -0.0110 * ln), (0.003, 0.0205, -0.0270 * ln), (-0.002, 0.0110, -0.0360 * ln)])
                    r0 = 0.0092
                else:                                           # the thumb, inside
                    g = grip(0.62)
                    ctrl = np.array([(-0.034, -0.006, 0.026), (-0.022, -0.017, 0.016), (-0.006, -0.0225, 0.001), (0.010, -0.020, -0.012), (0.020, -0.012, -0.019)])
                    r0 = 0.0085
                n, m = 34, 20
                path = catmull(g + ctrl, n)
                T = norm(np.gradient(path, axis=0))
                Nn = norm(path - (g + V(0, 0, -0.002)) - V(1, 0, 0) * (path - g)[:, :1])
                Nn = norm(Nn - T * np.sum(Nn * T, axis=1, keepdims=True))
                S = np.cross(T, Nn)
                u = np.linspace(0, 1, n)
                r = r0 * np.interp(u, [0, 0.25, 0.6, 0.85, 0.95, 1.0], [0.85, 1.0, 1.02, 0.86, 0.58, 0.12])
                a = np.linspace(0, TAU, m, endpoint=False)
                ridge = 1 + 0.07 * np.exp(-(np.angle(np.exp(1j * (a - math.pi / 2))) / 0.25) ** 2)
                v = path[:, None] + (S[:, None] * np.cos(a)[None, :, None] * 1.06 + Nn[:, None] * (np.sin(a) * ridge * 0.74)[None, :, None]) * r[:, None, None]
                col = mixc(np.tile(WHITE * 0.98, (n * m, 1)), lerp3(WHITE, SHADE, 0.75), np.repeat(smoothstep(0.35, 1.0, u), m) * 0.75)
                P.add(v.reshape(-1, 3) * flip, on('hand' + s, n * m), quads=geo.grid_faces(n, m, True, flip=side < 0), color=col)
                h = int(1500 * self.thin)
                iu, ia = rng.uniform(0, n - 1.01, h), rng.uniform(0, TAU, h)
                j = iu.astype(int)
                f = (iu - j)[:, None]
                c, tt, nn, ss = (q[j] * (1 - f) + q[j + 1] * f for q in (path, T, Nn, S))
                o = norm(ss * np.cos(ia)[:, None] + nn * np.sin(ia)[:, None])
                at = c + (ss * np.cos(ia)[:, None] * 1.06 + nn * np.sin(ia)[:, None] * 0.74) * np.interp(iu, np.arange(n), r)[:, None]
                d = norm(tt + o * 0.30 + rng.normal(0, 0.14, (h, 3)))
                L = 0.0070 * rng.uniform(0.6, 1.2, h)
                pts = np.stack([at + d * (L * q)[:, None] + o * (0.0014 * math.sin(q * 2.6)) for q in (0, 0.35, 0.7, 1.0)], axis=1) * flip
                F.strands(pts, np.array([1, 0.9, 0.6, 0.12])[None] * (0.00019 * rng.uniform(0.7, 1.3, h))[:, None],
                          mixc(np.tile(WHITE, (h, 1)), lerp3(WHITE, SHADE, 0.7), smoothstep(0.35, 1.0, iu / n) * 0.6), on('hand' + s, h))
            # small loose feathers over the knuckles, where the arm's plush ends
            for ring in range(4):
                cnt = (12, 13, 12, 10)[ring]
                a = np.linspace(-2.2, 2.2, cnt) + rng.normal(0, 0.10, cnt)
                push = 0.0095 * ring
                c = V(0.176 - push * 0.8, 0.2085, 0.7610 + push * 0.62) + rng.normal(0, 0.0018, (cnt, 3))
                fwd = norm(V(0.80, 0.10, -0.52))
                upv = norm(V(0.52, 0, 0.80))
                o = upv * np.cos(a)[:, None] + V(0, 1, 0) * np.sin(a)[:, None]
                root = c + o * (0.0165 + 0.0022 * ring)
                L = 0.031 * rng.uniform(0.70, 1.20, cnt)
                x = norm(fwd + o * (0.20 + rng.normal(0, 0.06, cnt))[:, None] + rng.normal(0, 0.13, (cnt, 3)))
                tone = WHITE * rng.uniform(0.95, 1.04, cnt)[:, None]
                C.feathers(petals('scallop', root * flip, x * flip, o * flip, L, L * 0.46, tone, rng, 12, 7, curl=-0.10, edge=0.15, shade=0.35), on('hand' + s, cnt))
                pts, r, cc, own = edge_barbs('scallop', root * flip, x * flip, o * flip, L, L * 0.46, tone, rng, 34, curl=-0.10, reach=0.30)
                F.strands(pts, r, cc, on('hand' + s, len(own)))
        for q in (P, F, C):
            q.done()

    # ------------------------------------------------------------ legs

    def _legs(self, crank, Mb, panic, t):
        """Where each leg is: top (on the body), hock, foot base, foot turn. The pedals decide until panic lets go."""
        out = {}
        for i, (key, s) in enumerate((('L', 1), ('R', -1))):
            top = (Mb @ np.r_[C0 + rot_y(-SEAT_PITCH) @ V(-0.040, 0.076 * s, -0.030), 1.0])[:3]
            foot, pitch, yaw, shin = pedal_leg(THETA0 + crank, s)
            shin = rot_z(yaw) @ shin
            ln = float(np.linalg.norm(shin))
            if panic > 0:
                k = panic * (0.80 + 0.20 * math.sin(t * 9.1 + 2.1 * i))
                a = -1.35 * crank + math.pi * i + 0.8 * math.sin(t * 5.3 + i)
                air = V(-0.030, 0.172 * s, 0.300) + V(0.085 * math.cos(a), 0.012 * s * math.sin(a * 1.3), 0.072 * math.sin(a))
                bent = V(-0.62 - 0.22 * math.cos(a), 0.04 * s, 0.76)
                foot = lerp3(foot, air, k)
                shin = norm(lerp3(norm(shin), norm(bent), k)) * ln
                pitch = pitch * (1 - k) + k * (0.55 + 0.45 * math.sin(a + 1.1))
                yaw = yaw * (1 + 0.8 * k)
            hock = foot + shin
            out[key] = dict(top=top, hock=hock, foot=foot, turn=rot_z(yaw) @ rot_y(pitch), pitch=pitch, yaw=yaw, side=s, ln=ln)
        return out

    def _leg_frames(self, legs):
        M = {}
        for key, g in legs.items():
            left = V(0, 1, 0)
            M['drum' + key] = frame(g['top'], g['hock'] - g['top'], left)
            M['tars' + key] = frame(g['hock'], g['foot'] - g['hock'], g['turn'] @ left)
            f = np.eye(4)
            f[:3, :3], f[:3, 3] = g['turn'], g['foot']
            M['foot' + key] = f
        return M

    def _thighs(self):
        """Feathered drumsticks, from inside the body to a full cuff above the hock."""
        rng = self.rng
        P, F, U = self.piece('thighs', plumage()), self.piece('thighfuzz', fuzz(), 'CURVES'), self.piece('thighbase', underdown())
        fr = self._leg_frames(self.legs0)
        for key, s in LEGSIDE.items():
            g = self.legs0[key]
            L0 = float(np.linalg.norm(g['hock'] - g['top']))
            M = fr['drum' + key]
            prof = lambda u: np.interp(u, [0, 0.20, 0.40, 0.58, 0.72, 0.80], [0.068, 0.074, 0.065, 0.049, 0.034, 0.023])
            put = lambda q: q @ M[:3, :3].T + M[:3, 3]
            wt = lambda u: blend_weights(('sp0', 1 - smoothstep(0.06, 0.42, u)), ('drum' + key, smoothstep(0.06, 0.42, u)))
            uu = np.linspace(0, 0.80, 40)
            v, q, tr = geo.tube(np.stack([uu * L0, 0 * uu, 0 * uu], axis=1), prof(uu) * 0.90, 40)
            U.add(put(v), wt(np.r_[np.repeat(uu, 40), 0, 0.8]), quads=q, tris=tr, color=lerp3(WHITE, SHADE, 0.45))
            roots, xs, zs, Ls, Ws, us = [], [], [], [], [], []
            rows = np.linspace(0.70, 0.12, 9 if self.lod else 12)
            for j, u in enumerate(rows):
                r = float(prof(u))
                L = float(np.interp(u, [0.1, 0.7], [0.066, 0.042]))
                cnt = max(9, int(TAU * r / (L * 0.36)))
                a = (np.arange(cnt) + 0.5 * (j % 2)) / cnt * TAU + rng.normal(0, 0.05, cnt)
                o = np.stack([0 * a, np.cos(a), np.sin(a)], axis=1)
                roots.append(np.stack([np.full(cnt, u * L0), 0 * a, 0 * a], axis=1) + o * r * 0.94)
                xs.append(norm(V(1, 0, 0) + o * 0.03 + rng.normal(0, 0.05, (cnt, 3))))
                zs.append(o)
                Ls.append(L * rng.uniform(0.88, 1.12, cnt))
                Ws.append(np.full(cnt, L * 0.62))
                us.append(np.full(cnt, u))
            root, x, z, L, W, u = (np.concatenate(k) for k in (roots, xs, zs, Ls, Ws, us))
            n = len(root)
            low = smoothstep(0.35, 0.75, u)[:, None]
            tone = (WHITE * (1 - 0.16 * low) + SHADE * 0.16 * low) * (1 + rng.normal(0, 0.03, n))[:, None]
            R = M[:3, :3].T
            P.feathers(petals('scallop', put(root), x @ R, z @ R, L, W, tone, rng, 12, 7, curl=rng.normal(-0.05, 0.04, n), edge=0.24, shade=0.45), wt(u))
            pts, r, c, own = edge_barbs('scallop', put(root), x @ R, z @ R, L, W, tone, rng, 8 if self.lod else 38, curl=-0.05, reach=0.26)
            w = wt(u)
            F.strands(pts, r, c, (w[0][own], w[1][own]))
        for q in (U, P, F):
            q.done()

    def _shanks(self):
        """Bare orange legs: a smooth shank, a round hock, a long shin with overlapping plates down its front."""
        P = self.piece('legs', flesh())
        fr = self._leg_frames(self.legs0)
        for key, s in LEGSIDE.items():
            g = self.legs0[key]
            L0, L1 = float(np.linalg.norm(g['hock'] - g['top'])), g['ln']
            for bone, xs, rad, plates in (
                    ('drum' + key, np.linspace(0.62, 1.012, 40) * L0, lambda x: np.interp(x / L0, [0.62, 0.82, 0.93, 1.02], [0.0165, 0.0180, 0.0210, 0.0215]), False),
                    ('tars' + key, np.linspace(-0.022, L1 + 0.004, 190), lambda x: np.interp(
                        x, [-0.022, -0.012, 0.0, 0.016, 0.045, L1 * 0.6, L1 - 0.03, L1 + 0.004], [0.004, 0.0185, 0.0258, 0.0262, 0.0205, 0.0186, 0.0195, 0.0225]), True)):
                M = fr[bone]
                n, m = len(xs), 44
                a = np.linspace(0, TAU, m, endpoint=False)
                r = rad(xs)
                r = np.convolve(np.pad(r, 6, mode='edge'), np.ones(13) / 13, 'valid') if plates else r
                rr = r[:, None] * np.ones((1, m))
                front = np.exp(-(np.angle(np.exp(1j * (a - math.pi / 2))) / 0.95) ** 4)
                col = np.tile(LEG, (n * m, 1)).reshape(n, m, 3)
                if plates:
                    # no two plates alike: their joints wander, lean and dip across the shin
                    pr = np.random.default_rng(71 + self.seed * 2 + s)
                    ends = np.r_[-0.03, -0.03 + np.cumsum(0.0128 * pr.uniform(0.72, 1.30, 40))]
                    off = np.angle(np.exp(1j * (a - math.pi / 2)))
                    lean, dip = np.interp(xs, ends, pr.normal(0, 0.0022, 41)), np.interp(xs, ends, pr.uniform(-0.0004, 0.0024, 41))
                    at = np.interp(xs[:, None] + lean[:, None] * np.sin(off) + dip[:, None] * (1 - np.cos(off)) * 1.4, ends, np.arange(41.0))
                    ph, size = at % 1.0, pr.uniform(0.45, 1.15, 42)[np.clip(at.astype(int), 0, 41)]
                    on_ = smoothstep(0.012, 0.035, xs) * smoothstep(L1 + 0.004, L1 - 0.02, xs)
                    lift = (0.0016 * size * np.sin(ph ** 0.75 * math.pi * 0.80) - 0.0006) * front[None] * on_[:, None]
                    rr = rr + lift
                    seam = np.exp(-((np.minimum(ph, 1 - ph)) / 0.085) ** 2) * front[None] * on_[:, None]
                    col = mixc(col, V(0.40, 0.060, 0.004), seam * 0.72)
                    col = mixc(col, YELLOW, 0.34 * (front[None] * on_[:, None]) * (1 - seam))
                    col = mixc(col, V(0.62, 0.115, 0.006), 0.40 * np.exp(-(xs / 0.022) ** 2)[:, None] * np.ones((1, m)))
                v = np.stack([xs[:, None] * np.ones((1, m)), rr * np.cos(a), rr * np.sin(a)], axis=-1).reshape(-1, 3)
                P.add(v @ M[:3, :3].T + M[:3, 3], on(bone, n * m), quads=geo.grid_faces(n, m, True), color=col.reshape(-1, 3))
        P.done()

    def _feet(self):
        """Big soft webbed feet: three toes and the web between them fused into one skin, a hind toe, blunt dark claws."""
        P, C = self.piece('feet', flesh()), self.piece('claws', moist())
        fr = self._leg_frames(self.legs0)
        toes = ((0.52, 0.116), (0.02, 0.132), (-0.50, 0.116), (math.pi - 0.15, 0.046))
        B, claws, paths = Builder(), Builder(), []
        v, q = geo.ellipsoid((0.002, 0, 0.002), (0.029, 0.0255, 0.0205))
        B.add(v, q)
        for ang, ln in toes:
            d = V(math.cos(ang), math.sin(ang), 0)
            ss = np.linspace(0, 1, 40)
            z = 0.020 * (1 - ss) ** 2 - 0.0120 * ss + 0.0060 * np.sin(np.pi * ss)
            loc = d * (ss * ln)[:, None] + np.stack([0 * ss, 0 * ss, z], axis=1)
            rad = np.interp(ss, [0, 0.2, 0.8, 0.95, 1], [0.0170, 0.0128, 0.0098, 0.0092, 0.0060]) * (1 + 0.10 * np.maximum(0, np.sin(ss * 3 * np.pi)) ** 2)
            v, q, t = geo.tube(loc, rad, 20)
            B.add(v, q, t)
            v, q = geo.ellipsoid(loc[-1], (0.0085, 0.0085, 0.0075))
            B.add(v, q)
            tip = loc[-1]
            cl = catmull([tip + d * 0.001 + V(0, 0, 0.0020), tip + d * 0.013 + V(0, 0, 0.0030), tip + d * 0.026 + V(0, 0, -0.0075)], 18)
            v, q, t = geo.tube(cl, np.interp(np.linspace(0, 1, 18), [0, 0.3, 0.8, 1], [0.0070, 0.0062, 0.0028, 0.0006]), 14)
            claws.add(v, q, t, color=V(0.060, 0.022, 0.012))
            paths.append(loc)
        for k in range(2):
            pa, pb = paths[k], paths[k + 1]
            ns, nw = 34, 22
            w = np.linspace(0, 1, nw)
            S = np.linspace(0, 1, ns)[:, None] * (0.985 - 0.13 * np.sin(np.pi * w))[None]
            base = np.linspace(0, 1, len(pa))
            A = np.stack([np.interp(S, base, pa[:, c]) for c in range(3)], axis=-1)
            Q = np.stack([np.interp(S, base, pb[:, c]) for c in range(3)], axis=-1)
            G = A * (1 - w)[None, :, None] + Q * w[None, :, None]
            G[..., 2] -= 0.0030 * np.sin(np.pi * w)[None] * S - 0.0009 * np.cos(np.pi * w * 5)[None] * S
            top, bot = G + V(0, 0, 0.0030), G - V(0, 0, 0.0030)
            quads = np.concatenate([geo.grid_faces(ns, nw), geo.grid_faces(ns, nw, flip=True) + ns * nw])
            rim = [i for i in range(nw)] + [i * nw + nw - 1 for i in range(1, ns)] + [(ns - 1) * nw + i for i in range(nw - 2, -1, -1)] + [i * nw for i in range(ns - 2, 0, -1)]
            side = np.array([(a, b, b + ns * nw, a + ns * nw) for a, b in zip(rim, rim[1:] + rim[:1])])
            B.add(np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)]), np.concatenate([quads, side]))
        v, n, tri = geo.voxel_union(B, voxel=0.0030 if self.lod else 0.0020, smooth_iters=5, smooth_factor=0.5)
        # colour: the webs lighter and thinner, the toes deep, creases between them
        d = np.full(len(v), 9.0)
        for loc in paths:
            d = np.minimum(d, np.sqrt(((v[:, None, :2] - loc[None, ::3, :2]) ** 2).sum(-1)).min(1))
        web = smoothstep(0.007, 0.014, d) * smoothstep(0.010, 0.03, v[:, 0])
        col = mixc(np.tile(LEG, (len(v), 1)), lerp3(ORANGE, YELLOW, 0.55), 0.8 * web)
        crease = np.exp(-((d - 0.0105) / 0.0028) ** 2) * smoothstep(0.012, 0.03, v[:, 0])
        col = mixc(col, V(0.45, 0.075, 0.004), 0.55 * crease)
        col = mixc(col, V(0.60, 0.13, 0.02), 0.5 * smoothstep(-0.012, -0.022, v[:, 2]))
        self.foot_rest = v
        cv, cc, cq, ct = claws.arrays()
        for key in 'LR':
            M = fr['foot' + key]
            P.add(v @ M[:3, :3].T + M[:3, 3], on('foot' + key, len(v)), tris=tri, color=col)
            C.add(cv @ M[:3, :3].T + M[:3, 3], on('foot' + key, len(cv)), quads=cq, tris=ct, color=cc)
        P.done()
        C.done()

    def _tail(self):
        rng = self.rng
        P, F = self.piece('tail', plumage()), self.piece('tailfuzz', fuzz(), 'CURVES')
        for n, L0, z0, spread, W, lift in ((13, 0.152, 0.786, 0.80, 0.046, 0.05), (11, 0.120, 0.803, 0.68, 0.044, 0.17), (9, 0.086, 0.817, 0.54, 0.042, 0.29)):
            a = np.linspace(-1, 1, n) * spread
            o = np.argsort(-np.abs(a))
            a = a[o]
            root = np.stack([np.full(n, -0.418), 0.040 * np.sin(a) * 1.3, z0 - 0.010 * np.abs(a) + 0.0006 * np.arange(n)], axis=1)
            x = norm(np.stack([-np.cos(a), np.sin(a), lift - 0.10 * np.abs(a)], axis=1))
            z = norm(np.stack([0.2 * np.ones(n), 0.25 * np.sin(a), np.ones(n)], axis=1))
            L = L0 * (1 - 0.14 * np.abs(a)) * rng.uniform(0.96, 1.04, n)
            tone = WHITE * (0.95 + rng.normal(0, 0.02, n))[:, None]
            P.feathers(petals('scallop', root, x, z, L, W, tone, rng, 20, 9, curl=0.05, edge=0.42, shade=0.50, shaft=V(0.50, 0.49, 0.50), part=0.25), on('tail', n))
            pts, r, c, own = edge_barbs('scallop', root, x, z, L, np.full(n, W), tone, rng, 60, curl=0.05, reach=0.08)
            F.strands(pts, r, c, on('tail', len(own)))
        P.done()
        F.done()

    # ------------------------------------------------------------ bill, pouch, mouth

    def _bill(self):
        P = self.piece('bill', horn())
        n, m = (110, 56) if self.lod else (200, 96)
        k = np.linspace(0, len(BILL) - 1, n)
        r = spline(BILL, k)
        D, E, w = np.stack([r[:, 0], 0 * k, r[:, 1]], 1), np.stack([r[:, 2], 0 * k, r[:, 3]], 1), np.maximum(r[:, 4], 0.0012)
        a = np.linspace(0, TAU, m, endpoint=False)
        c, s = np.cos(a), np.sin(a)
        up = np.where(s >= 0, np.abs(s) ** 1.10, -np.abs(s) ** 0.42)
        x = np.sign(c) * np.abs(c) ** np.where(s >= 0, 0.95, 0.55)
        wide = x * (1 - 0.20 * np.maximum(s, 0))
        cen, h = (D + E) / 2 * 1.0, (D - E) / 2
        cen = cen * 0.82 + E * 0.18                              # widest low down, where the edge is
        hi, lo = (D - cen), (cen - E)
        v = cen[:, None] + np.where(up[None, :, None] >= 0, hi[:, None] * up[None, :, None], lo[:, None] * up[None, :, None])
        v[..., 1] += w[:, None] * wide[None]
        al = (k / (len(BILL) - 1))[:, None] * np.ones((1, m))
        th = np.ones((n, 1)) * a[None]
        top = np.abs(np.angle(np.exp(1j * (th - math.pi / 2))))
        X = v[..., 0]
        # a ridge along the top with a groove either side, a groove above the cutting edge, a nostril
        d = 0.0030 * np.exp(-(top / 0.20) ** 2) - 0.0020 * np.exp(-((top - 0.48) / 0.13) ** 2) - 0.0013 * np.exp(-((top - 1.38) / 0.08) ** 2)
        d = d * smoothstep(0.27, 0.32, X) * smoothstep(0.79, 0.74, X)
        nos = np.exp(-(((X - 0.327) / 0.0155) ** 2 + ((top - 0.62) / 0.12) ** 2) ** 1.3)
        lip = np.exp(-(((X - 0.327) / 0.021) ** 2 + ((top - 0.62) / 0.19) ** 2) ** 2)
        d += 0.0016 * (lip - nos) - 0.0058 * nos
        nor = norm(v - cen[:, None])
        v = v + nor * d[..., None]
        inside = smoothstep(math.pi / 2 + 0.55, math.pi / 2 + 0.75, top)
        # colours: golden at the face, orange out along it, a bright ridge, a red hook with a lapped edge
        col = np.tile(lerp3(ORANGE, YELLOW, 0.25), (n, m, 1)).reshape(n, m, 3)
        col = mixc(col, YELLOW, 0.75 * smoothstep(0.36, 0.25, X))
        col = mixc(col, YELLOW * V(1, 1.06, 1.3), 0.62 * np.exp(-(top / 0.30) ** 2))
        col = mixc(col, V(0.64, 0.115, 0.001), 0.50 * np.exp(-((top - 1.18) / 0.34) ** 2))
        col = mixc(col, YELLOW, 0.70 * np.exp(-((top - 1.60) / 0.11) ** 2))
        edge = 0.728 + 0.012 * np.cos(top * 2.2) + 0.004 * np.sin(top * 9)
        nail = smoothstep(-0.0025, 0.0025, X - edge)
        v = v + nor * (0.0016 * nail * smoothstep(0.80, 0.75, X))[..., None]
        col = mixc(col, V(0.42, 0.055, 0.003), 0.7 * np.exp(-((X - edge + 0.0035) / 0.0030) ** 2))
        col = mixc(col, RED, nail)
        col = mixc(col, V(0.90, 0.10, 0.04), nail * 0.5 * np.exp(-(top / 0.45) ** 2))
        col = mixc(col, V(0.34, 0.020, 0.016), inside * (1 - nail))
        col = mixc(col, V(0.055, 0.008, 0.002), smoothstep(0.35, 0.8, nos))
        fuv = np.stack([al * 8, np.where(th > math.pi * 1.5, th - TAU, th) * 1.2, 0 * al], axis=-1)
        P.add(v, spine(np.ones(n * m)), quads=geo.grid_faces(n, m, True, flip=True), color=col.reshape(-1, 3), fuv=fuv)
        P.done()
        # the edge of the upper bill, for the corner of the mouth
        self.tomium = np.stack([np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, n), q) for q in (E[:, 0], w * 0.80, E[:, 2] + 0.004)], axis=1)

    def _jaw_at(self, u):
        """The lower jaw's top edge: x, z, half width, at u 0..1."""
        return spline(JAW, np.asarray(u) * (len(JAW) - 1))

    def _jaw(self):
        # both blades as one hoop
        n, m = 150, 24
        k = np.linspace(0, 1, n)
        kk = np.r_[k, k[::-1][1:]]
        sd = np.r_[-np.ones(n), np.ones(n - 1)]
        j = self._jaw_at(kk)
        path = np.stack([j[:, 0], j[:, 2] * sd, j[:, 1] - 0.0100], axis=1)
        blunt = np.exp(-((kk - 1) / 0.03) ** 2)
        path[:, 0] -= 0.004 * blunt
        T = norm(np.gradient(path, axis=0))
        up = norm(np.tile(V(0.50, 0, 0.86), (len(kk), 1)) - T * (T @ V(0.50, 0, 0.86))[:, None])
        S = np.cross(T, up)
        h = np.interp(kk, [0, 0.1, 0.35, 0.8, 0.93, 1], [0.008, 0.0128, 0.0118, 0.0105, 0.0090, 0.0072])
        b = np.interp(kk, [0, 0.1, 0.35, 0.8, 0.93, 1], [0.006, 0.0082, 0.0070, 0.0066, 0.0072, 0.0074])
        a = np.linspace(0, TAU, m, endpoint=False)
        v = path[:, None] + up[:, None] * (np.sin(a) * h[:, None])[..., None] + S[:, None] * (np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.8 * b[:, None])[..., None]
        col = np.tile(lerp3(ORANGE, YELLOW, 0.42), (len(kk), m, 1))
        col = mixc(col, YELLOW, 0.6 * np.maximum(np.sin(a), 0)[None] * np.ones((len(kk), 1)))
        edge = 0.660 + 0.004 * np.cos(a * 2)[None]
        X = v[..., 0]
        nail = smoothstep(-0.002, 0.002, X - edge)
        col = mixc(col, V(0.42, 0.055, 0.003), 0.7 * np.exp(-((X - edge + 0.003) / 0.0028) ** 2))
        col = mixc(col, RED, nail)
        fuv = np.stack([kk[:, None] * 8 * np.ones((1, m)), np.ones((len(kk), 1)) * a[None], 0 * X], axis=-1)
        P = self.piece('jaw', horn())
        P.add(v, on('jaw', v.shape[0] * m), quads=geo.grid_faces(len(kk), m, True), color=col, fuv=fuv)
        P.done()
        # the pouch: written afresh each frame (it swings), so only its grid is built here
        nu, nv = (64, 56) if self.lod else (232, 150)
        u, w = np.linspace(0, 1, nu), np.linspace(0, math.pi, nv)
        q = spline(POUCH[:, 1:], u * POUCH[-1, 0], x=POUCH[:, 0])
        j = self._jaw_at(u * 0.965)
        rim = np.stack([j[:, 0], 0 * u, j[:, 1] - 0.014], axis=1)
        low = np.stack([q[:, 0], 0 * u, q[:, 1]], axis=1)
        dep = np.sin(w) ** 0.80
        v = rim[:, None] + (low - rim)[:, None] * dep[None, :, None]
        v[..., 1] = -np.cos(w)[None] * (np.maximum(j[:, 2:3], 0.001) + np.maximum(q[:, 2:3], 0) * np.sin(w)[None])
        # pleats fanning from the throat, as drawn
        out = norm(np.stack([0.25 * (low - rim)[:, None, 0] * dep[None] * 4, v[..., 1] * 9, (low - rim)[:, None, 2] * dep[None] * 4], axis=-1))
        pleat = 0.0021 * np.cos(u[:, None] * 74 + 1.2 * np.cos(w)[None] ** 2) * smoothstep(0.62, 0.20, u)[:, None] * np.sin(w)[None] ** 0.6
        v = v + out * pleat[..., None]
        U, D = u[:, None] * np.ones((1, nv)), np.ones((nu, 1)) * dep[None]
        col = np.tile(V(1.0, 0.47, 0.040), (nu, nv, 1))
        col = mixc(col, V(0.93, 0.21, 0.008), np.clip(smoothstep(0.35, 0.02, U) * 0.85 + 0.75 * smoothstep(0.45, 0.0, D) + 0.6 * smoothstep(0.70, 1.0, U), 0, 0.92))
        col = mixc(col, V(1.0, 0.62, 0.12), 0.5 * np.exp(-(((U - 0.60) / 0.2) ** 2 + ((D - 0.68) / 0.3) ** 2)))
        col = mixc(col, V(0.66, 0.085, 0.004), 0.30 * smoothstep(0.4, -0.8, np.cos(u[:, None] * 74 + 1.2 * np.cos(w)[None] ** 2)) * smoothstep(0.55, 0.15, U))
        P = self.piece('pouch', pouch_skin())
        P.add(v, on('jaw', nu * nv), quads=geo.grid_faces(nu, nv), color=col)
        P.done()
        self.pieces.remove(P)
        self.pouch = dict(piece=P, u=U.ravel(), d=D.ravel(), out=out.reshape(-1, 3), side=np.sign(v[..., 1]).ravel(), col=col.reshape(-1, 3))
        # the corners of the mouth: red skin from the upper edge to the lower
        nk, nm = 26, 18
        k, mm = np.meshgrid(np.linspace(0, 1, nk), np.linspace(0, 1, nm), indexing='ij')
        reach = k * (1 - 0.62 * np.sin(math.pi * mm) ** 0.8)
        A = np.stack([np.interp(reach * 0.36, np.linspace(0, 1, 40), self.tomium[:, c]) for c in range(3)], axis=-1)
        j = self._jaw_at(reach * 0.40)
        Q = np.stack([j[..., 0], j[..., 2] * 0.90, j[..., 1] - 0.004], axis=-1)
        P = self.piece('gape', moist())
        for s in (1, -1):
            f = V(1, s, 1)
            g = A * (1 - mm)[..., None] + Q * mm[..., None]
            g[..., 1] -= 0.006 * np.sin(math.pi * mm)
            c = mixc(np.tile(V(0.42, 0.022, 0.018), (nk, nm, 1)), V(0.75, 0.10, 0.05), smoothstep(0.75, 1.0, k))
            P.add((g * f).reshape(-1, 3), blend_weights((spine(np.ones(nk * nm)), 1 - mm.ravel()), ('jaw', mm.ravel())),
                  quads=geo.grid_faces(nk, nm, flip=s < 0), color=c)
        # the back of the throat
        y, z = np.meshgrid(np.linspace(-1, 1, 20), np.linspace(0, 1, 16), indexing='ij')
        g = np.stack([0.236 - 0.020 * (1 - y ** 2), 0.034 * y, 1.012 - 0.030 * z - 0.02 * z * z], axis=-1)
        P.add(g, blend_weights((spine(np.ones(g.size // 3)), 1 - z.ravel()), ('jaw', z.ravel())), quads=geo.grid_faces(20, 16),
              color=mixc(np.tile(V(0.30, 0.012, 0.012), (20, 16, 1)), V(0.05, 0.002, 0.002), np.exp(-(y / 0.6) ** 2)))
        P.done()
        # tongue
        n, m = 60, 28
        u = np.linspace(0, 1, n)
        path = catmull([(0.222, 0, 0.978), (0.262, 0, 0.964), (0.302, 0, 0.941), (0.340, 0, 0.917), (0.374, 0, 0.899)], n)
        T = norm(np.gradient(path, axis=0))
        up = np.cross(T, V(0, 1, 0)) * -1
        up = up * np.sign(up[:, 2:3])
        wd = 0.0205 * np.interp(u, [0, 0.3, 0.75, 0.93, 1], [0.8, 1.0, 0.92, 0.60, 0.08])
        a = np.linspace(0, TAU, m, endpoint=False)
        gro = 1 - 0.34 * np.exp(-((a - math.pi / 2) / 0.30) ** 2)
        v = path[:, None] + V(0, 1, 0) * (np.cos(a) * wd[:, None])[..., None] + up[:, None] * (np.sin(a) * gro * wd[:, None] * 0.46)[..., None]
        col = mixc(np.tile(V(0.80, 0.115, 0.095), (n, m, 1)), V(0.92, 0.24, 0.17), 0.7 * np.maximum(np.sin(a), 0)[None] * np.ones((n, 1)))
        P = self.piece('tongue', moist())
        s = smoothstep(0.10, 0.85, np.repeat(u, m))
        P.add(v, blend_weights(('jaw', 1 - s), ('tongue', s)), quads=geo.grid_faces(n, m, True), color=col)
        P.done()

    def _fish(self):
        """The passenger: a plump striped fish, seen through the skin of the pouch."""
        B = Builder()
        n, m = 48, 28
        u = np.linspace(0, 1, n)
        x = 0.052 - 0.112 * u
        h = np.interp(u, [0, 0.06, 0.2, 0.42, 0.7, 0.9, 1.0], [0.002, 0.0125, 0.0235, 0.0275, 0.0175, 0.0085, 0.0070])
        w = h * np.interp(u, [0, 0.4, 1], [0.62, 0.55, 0.30])
        a = np.linspace(0, TAU, m, endpoint=False)
        v = np.stack([x[:, None] * np.ones((1, m)), w[:, None] * np.cos(a), h[:, None] * np.sin(a)], axis=-1)
        s = np.sin(a)[None] * np.ones((n, 1))
        col = mixc(np.tile(V(0.055, 0.016, 0.003), (n, m, 1)), V(0.15, 0.050, 0.008), smoothstep(0.2, -0.6, s))
        col = mixc(col, V(0.30, 0.11, 0.012), 0.85 * smoothstep(0.45, 0.7, np.sin(u[:, None] * 42 + 1.2 * s)) * smoothstep(0.25, 0.35, u)[:, None] * smoothstep(-0.5, 0.0, s))
        B.add(v, geo.grid_faces(n, m, True), color=col)
        fin = lambda pts, c: self._fin(B, np.array(pts, float), c)
        fc = V(0.035, 0.013, 0.005)
        fin([(-0.054, 0.0), (-0.072, 0.013), (-0.090, 0.028), (-0.083, 0.006), (-0.082, -0.004), (-0.090, -0.027), (-0.070, -0.012)], fc)
        fin([(0.020, 0.022), (0.004, 0.041), (-0.014, 0.040), (-0.026, 0.030), (-0.034, 0.017), (-0.010, 0.020)], fc)
        fin([(0.004, -0.024), (-0.010, -0.038), (-0.020, -0.034), (-0.020, -0.020)], fc)
        for sd in (1, -1):
            v, q = geo.ellipsoid((0.036, 0.0105 * sd, 0.0045), (0.0062, 0.0035, 0.0062), nu=12, nv=20)
            B.add(v, q, color=(0.85, 0.84, 0.78))
            v, q = geo.ellipsoid((0.0368, 0.0130 * sd, 0.0045), (0.0034, 0.0020, 0.0034), nu=8, nv=14)
            B.add(v, q, color=(0.004, 0.004, 0.006))
            v, q = geo.ellipsoid((0.012, 0.0145 * sd, -0.006), (0.011, 0.0016, 0.0062), rot=rot_y(-0.5), nu=10, nv=18)
            B.add(v, q, color=fc * 1.3)
        v, c, q, tr = B.arrays()
        self.fish_rest = v
        P = self.piece('fish', moist())
        P.add(v, on('jaw', len(v)), quads=q, tris=tr, color=c)
        P.done()
        self.pieces.remove(P)
        self.fish = P

    @staticmethod
    def _fin(B, loop, color):
        from .toon_bike import rounded
        lp = rounded(loop, 40)
        c = lp.mean(0)
        k = np.linspace(0, 1, 6)
        rows = [np.stack([c[0] + (lp[:, 0] - c[0]) * q, np.full(len(lp), s * 0.0018 * (1 - q ** 2)), c[1] + (lp[:, 1] - c[1]) * q], axis=1) for s, q in
                [(1, q) for q in k] + [(-1, q) for q in k[::-1]]]
        B.add(np.concatenate(rows), geo.grid_faces(12, len(lp), True), color=color)

    # ------------------------------------------------------------ eyes, lids, brows, crest

    def eye_frame(self, side):
        a = EYE_AXIS * V(1, side, 1)
        u = norm(V(0, 0, 1) - a * a[2])
        return np.stack([a, np.cross(u, a), u], axis=1), EYE_C * V(1, side, 1)          # out, sideways, up

    def _ball(self, pupil):
        """Eyeball in its own frame (x out): white, a dished iris, the pupil's floor. pupil: share of the iris."""
        R, ri = EYE_R, EYE_R * 0.655
        al0 = math.asin(ri / R)
        m = 72
        rows = []
        for al in np.linspace(math.pi * 0.62, al0 + 0.02, 26):
            rows.append((R * math.cos(al), R * math.sin(al), 1.0 + (al - al0) / (math.pi / 2 - al0) * 2.4, 2))
        lx = R * math.cos(al0)
        rows.append((lx - 0.0006, ri * 0.985, 1.0, 1))
        rp = ri * pupil
        for s in np.linspace(0.97, 0.0, 22):
            r = rp + (ri * 0.985 - rp) * s
            rows.append((lx - 0.0010 - 0.0052 * (1 - (r / ri) ** 2), r, s, 1))
        dx = lx - 0.0010 - 0.0052 * (1 - (rp / ri) ** 2)
        rows += [(dx - 0.0004, rp * 0.985, 0.0, 0), (dx - 0.0030, rp * 0.90, 0.0, 0), (dx - 0.0038, rp * 0.4, 0.0, 0), (dx - 0.0040, 0.0, 0.0, 0)]
        rows = np.array(rows)
        a = np.linspace(0, TAU, m, endpoint=False)
        v = np.stack([rows[:, :1] * np.ones((1, m)), rows[:, 1:2] * np.cos(a), rows[:, 1:2] * np.sin(a)], axis=-1)
        fuv = np.stack([rows[:, 2:3] * np.ones((1, m)), np.ones((len(rows), 1)) * a, rows[:, 3:4] * np.ones((1, m))], axis=-1)
        return v.reshape(-1, 3), geo.grid_faces(len(rows), m, True, flip=True), fuv

    def _eyes(self):
        v, q, fuv = self._ball(0.42)
        P, C = self.piece('eyes', eyeball()), self.piece('corneas', cornea())
        self.eye_rest = {}
        R, m = EYE_R * 1.012, 72
        al = np.linspace(0, math.pi * 0.60, 44)
        bulge = 0.0050 * np.maximum(1 - (al / 0.80) ** 2, 0) ** 1.4
        a = np.linspace(0, TAU, m, endpoint=False)
        cv = np.stack([(R * np.cos(al) + bulge)[:, None] * np.ones((1, m)), (R * np.sin(al))[:, None] * np.cos(a), (R * np.sin(al))[:, None] * np.sin(a)], axis=-1)
        cq = geo.grid_faces(44, m, True)
        flat = cv.reshape(-1, 3)
        if np.sum(np.cross(flat[cq[:, 1]] - flat[cq[:, 0]], flat[cq[:, 2]] - flat[cq[:, 0]]) * flat[cq[:, 0]]) < 0:
            cq = cq[:, ::-1]
        for key, s in LEGSIDE.items():
            E, c = self.eye_frame(s)
            P.add(v @ E.T + c, on('eye' + key, len(v)), quads=q if s < 0 else q, color=(1, 1, 1), fuv=fuv)
            C.add(cv.reshape(-1, 3) @ E.T + c, on('eye' + key, 44 * m), quads=cq)
        P.done()
        C.done()
        self.eyes = P
        # lids: rebuilt each frame
        L = self.piece('lids', flesh())
        for key, s in LEGSIDE.items():
            v, col = self._lid(s, 0.95, 0.85, 1.08, 1.0, 0.0)
            L.add(v, spine(np.ones(len(v))), quads=geo.grid_faces(self.lid_rows, 96, True, flip=True), color=col)
        L.done()
        self.pieces.remove(L)
        self.lids = L

    lid_rows = 22

    def _lid(self, side, upper, lower, wide, size, tilt):
        """The orange skin round an eye, from inside the rim over a rolled edge and back into the head. Angles are from the
        eye's axis: upper and lower edge heights (upper may pass below zero: shut), half width of the opening."""
        E, c = self.eye_frame(side)
        n = 96
        ph = np.linspace(0, TAU, n, endpoint=False)
        cs, sn = np.cos(ph), np.sin(ph)
        ay = wide * np.sign(cs) * np.abs(cs) ** 0.92                              # sideways
        az = np.where(sn >= 0, upper * np.abs(sn) ** 0.88, -lower * np.abs(sn) ** 0.88)
        az = az + tilt * ay
        out_r = 1.72
        oy, oz = out_r * cs, out_r * sn
        R = EYE_R * size
        rows = []
        #   share of the way out, height over the ball
        prof = [(-0.05, -0.0008), (-0.018, 0.0002), (0.0, 0.0012), (0.012, 0.0026), (0.030, 0.0038), (0.055, 0.0045), (0.085, 0.0047), (0.12, 0.0045),
                (0.16, 0.0041), (0.205, 0.0036), (0.245, 0.0038), (0.29, 0.0044), (0.34, 0.0048), (0.40, 0.0048), (0.47, 0.0044), (0.55, 0.0036),
                (0.63, 0.0022), (0.71, 0.0002), (0.79, -0.0025), (0.86, -0.0055), (0.93, -0.009), (1.0, -0.013)]
        for k, h in prof:
            y, z = ay + (oy - ay) * k, az + (oz - az) * k
            ang = np.hypot(y, z)
            d = np.stack([np.cos(ang), np.sin(ang) * y / np.maximum(ang, 1e-6), np.sin(ang) * z / np.maximum(ang, 1e-6)], axis=1)
            rows.append(d * (R * 1.012 + h * 1.35))
        v = np.concatenate(rows)
        k = np.repeat([p[0] for p in prof], n)
        up = np.tile(np.maximum(sn, 0), len(prof))
        col = np.tile(lerp3(ORANGE, YELLOW, 0.42), (len(v), 1))
        col = mixc(col, V(0.62, 0.10, 0.03), smoothstep(0.015, -0.03, k))                                 # moist inner rim
        lash = smoothstep(0.10, 0.45, up) * smoothstep(-0.01, 0.006, k) * smoothstep(0.082, 0.062, k)
        col = mixc(col, V(0.030, 0.009, 0.006), lash)                                                      # the drawn line of the upper lid
        col = mixc(col, V(0.60, 0.11, 0.006), 0.6 * np.exp(-((k - 0.205) / 0.028) ** 2))                   # the fold
        col = mixc(col, V(0.80, 0.16, 0.006), 0.5 * smoothstep(0.45, 0.75, k))
        return v @ E.T + c, col

    def _brows(self):
        rng = self.rng
        P = self.piece('brows', plumage())
        for key, s in LEGSIDE.items():
            f = V(1, s, 1)
            n = 20
            u = np.linspace(0, 1, n)
            tt, th = np.interp(u, [0, 1], [14.35, 12.15]), np.interp(u, [0, 0.35, 0.7, 1], [0.84, 0.93, 0.90, 0.76]) + rng.normal(0, 0.012, n)
            root = body_at(tt, th)
            e = 1e-3
            z = norm(np.cross(body_at(tt, th + e) - root, body_at(tt + e, th) - root))
            z = z * np.sign(z[:, 1:2])
            root = root + z * 0.0085
            x = norm(norm(np.gradient(root, axis=0)) + z * 0.10 + V(0, 0, 0.16))
            L = 0.0230 * np.interp(u, [0, 0.3, 0.8, 1], [0.95, 1.0, 0.95, 0.80]) * rng.uniform(0.85, 1.15, n)
            col = V(0.030, 0.020, 0.026)
            P.feathers(petals('spike', root * f, x * f, z * f, L, 0.0115 * np.interp(u, [0, 0.4, 1], [1.0, 1.0, 0.6]), col, rng, 10, 5, curl=-0.10, shade=0, edge=0), on('brow' + key, n))
        P.done()

    def _crest(self):
        """Blond spikes. Each is redrawn every frame as a tapering, grooved plume."""
        rng = np.random.default_rng(31 + self.seed)
        base = [(0.096, 0.000, 1.094, 2.62, 0.098), (0.108, 0.012, 1.104, 2.30, 0.125), (0.118, -0.010, 1.110, 1.98, 0.138), (0.131, 0.006, 1.116, 1.72, 0.132),
                (0.146, -0.007, 1.120, 1.50, 0.108), (0.160, 0.004, 1.121, 1.26, 0.080), (0.112, -0.020, 1.102, 2.18, 0.092), (0.128, 0.020, 1.110, 1.84, 0.090)]
        if self.seed % 2 == 0:
            base = [(0.090, 0.004, 1.088, 2.75, 0.110), (0.104, -0.010, 1.102, 2.44, 0.120), (0.118, 0.009, 1.110, 2.08, 0.105), (0.132, -0.004, 1.117, 1.66, 0.146),
                    (0.148, 0.006, 1.120, 1.38, 0.092), (0.110, 0.022, 1.100, 2.25, 0.080), (0.126, -0.021, 1.109, 1.90, 0.088)]
        self.plumes = [dict(root=V(x, y, z), ang=a, L=l, yaw=y * 14 + rng.normal(0, 0.05), ph=rng.uniform(0, TAU), s=rng.choice([-1, 1])) for x, y, z, a, l in base]
        self.crest_n, self.crest_m = 40, 14
        P = self.piece('crest', plumage())
        for p in self.plumes:
            v, col, fuv = self._plume(p, 0.0, 0.0, 0.0, 0.0)
            P.add(v, spine(np.ones(len(v))), quads=geo.grid_faces(self.crest_n, self.crest_m, True), color=col, fuv=fuv)
        P.done()
        # each plume is dressed in fine blond barbs, laid along it and lifting off towards the tip
        F = self.piece('crestfuzz', fuzz(), 'CURVES')
        for p in self.plumes:
            b = 110 if self.lod else 850
            p['b'] = dict(u=rng.random(b) ** 0.8 * 0.97, q=rng.uniform(0, TAU, b), reach=rng.uniform(0.12, 0.30, b), lift=rng.uniform(0.4, 2.2, b) ** 1.3, stray=rng.normal(0, 1, b))
            pts = self._barbs(p, 0.0, 0.0, 0.0, 0.0)
            gold = mixc(np.tile(V(0.95, 0.67, 0.165), (b, 1)), V(0.86, 0.37, 0.020), smoothstep(0.25, 1.0, p['b']['u']))
            gold = mixc(gold, V(0.93, 0.84, 0.62), smoothstep(0.24, 0.0, p['b']['u'])) * rng.uniform(0.72, 1.12, b)[:, None]
            F.strands(pts, np.array([1.0, 0.95, 0.8, 0.5, 0.10])[None] * (0.00030 * rng.uniform(0.7, 1.35, b))[:, None], gold, spine(np.ones(b)))
        F.done()
        for q in (P, F):
            self.pieces.remove(q)
        self.crest, self.crestfuzz = P, F

    def _barbs(self, p, mood, t, sway, bob):
        b = p['b']
        path, T, S, N, w, u = self._plume(p, mood, t, sway, bob, bones=True)
        out = []
        for k in (0.0, 0.25, 0.5, 0.75, 1.0):
            at = b['u'] + b['reach'] * k
            i = np.clip(at, 0, 1) * (len(u) - 1)
            j = np.minimum(i.astype(int), len(u) - 2)
            f = (i - j)[:, None]
            c, tt, ss, nn = (q[j] * (1 - f) + q[j + 1] * f for q in (path, T, S, N))
            ww = np.interp(b['u'], u, w)
            thick = ww * (0.96 + 0.55 * k ** 1.4 * b['lift']) * (1 - 0.45 * k ** 2)
            over = np.maximum(at - 1, 0) * p['L']
            thick = thick * (1 - 0.72 * smoothstep(0.55, 1.05, at))
            out.append(c + tt * over[:, None] * 0.75 + ss * (np.cos(b['q']) * thick)[:, None] + nn * (np.sin(b['q']) * thick * 0.50 + b['stray'] * k ** 2 * 0.0011)[:, None])
        return np.stack(out, axis=1)

    def _plume(self, p, mood, t, sway, bob, bones=False):
        n, m = self.crest_n, self.crest_m
        u = np.linspace(0, 1, n)
        up = lerp3(p['ang'], math.pi / 2 + (p['ang'] - 1.95) * 0.52 + 0.10, mood)
        # S curve when merry, stiff when not; the tips trail the head
        whip = 1.05 * (1 - mood) - 0.12 * mood
        a = up + whip * (0.10 - 0.95 * u + 1.15 * u ** 2) * 0.9 + (bob * 1.0) * u ** 1.5 + mood * 0.05 * np.sin(t * 43 + p['ph'] + 5 * u) * u
        ya = p['yaw'] + sway * u ** 1.5 + mood * 0.05 * np.sin(t * 37 + p['ph'] * 2 + 4 * u) * u
        L = p['L'] * (1.20 + 0.04 * mood)
        d = np.stack([np.cos(a) * np.cos(ya), np.sin(ya), np.sin(a) * np.cos(ya)], axis=1)
        path = p['root'] - d[0] * 0.012 + np.cumsum(d, axis=0) * L / n
        T = norm(np.gradient(path, axis=0))
        S = norm(np.cross(T, V(0.25, 1, 0.1)))          # flat side turned to the side view
        N = np.cross(S, T)
        w = 0.0088 * np.interp(u, [0, 0.10, 0.30, 0.55, 0.80, 0.94, 1], [0.45, 0.72, 1.0, 0.86, 0.50, 0.20, 0.02]) * (L / 0.12) ** 0.35
        if bones:
            return path, T, S, N, w, u
        q = np.linspace(0, TAU, m, endpoint=False)
        groove = 1 - 0.55 * np.exp(-(np.angle(np.exp(1j * (q - math.pi / 2))) / 0.45) ** 2) - 0.55 * np.exp(-(np.angle(np.exp(1j * (q + math.pi / 2))) / 0.45) ** 2)
        v = path[:, None] + S[:, None] * (np.cos(q) * w[:, None])[..., None] + N[:, None] * (np.sin(q) * groove * w[:, None] * 0.42)[..., None]
        col = mixc(np.tile(V(0.90, 0.58, 0.120), (n, m, 1)), V(0.84, 0.35, 0.018), smoothstep(0.30, 1.0, u)[:, None] * np.ones((1, m)))
        col = mixc(col, V(0.92, 0.82, 0.58), smoothstep(0.22, 0.0, u)[:, None] * np.ones((1, m)))
        fuv = np.stack([(u[:, None] * 60 - np.abs(np.cos(q)) * 9), 0.70 * np.abs(np.cos(q))[None] * np.ones((n, 1)), np.full((n, m), p['ph'])], axis=-1)
        return v.reshape(-1, 3), col, fuv

    # ------------------------------------------------------------ performance

    def _state(self, t, crank, mood, look, breath):
        """Every number the pose is made of. Merry and terrified are played at once and mixed, so all between is smooth."""
        k = float(np.clip(mood, 0, 1))
        g = 1 - k
        th = THETA0 + crank
        s2, c2 = math.sin(2 * th), math.cos(2 * th)
        br = 0.5 + 0.5 * math.sin(t * 7.2) if breath is None else breath
        q = lambda f, p=0.0: math.sin(t * f + p)
        # the body rides the stroke: down as each foot pushes, over the pushing leg, and the head answers late
        bob = 0.0095 * g * math.cos(2 * th - 2.4) + k * 0.004 * q(47)
        roll = 0.060 * g * math.sin(th - 0.35) + k * (0.05 * q(17.3) + 0.02 * q(39, 1))
        yaw = 0.030 * g * math.sin(th - 0.9) + k * 0.03 * q(13.7, 2)
        pitch = 0.022 * g * math.cos(2 * th - 1.4) + k * (0.290 + 0.020 * q(29))
        squash = 0.020 * g * math.cos(2 * th - 2.1) + 0.012 * g * (br - 0.5) + k * 0.040
        body = rigid(rot_z(yaw) @ rot_x(roll) @ rot_y(-pitch) @ np.diag((1 - 0.6 * squash, 1 - 0.4 * squash, 1 + squash)), PIVOT, (-0.010 * k, 0, bob + 0.020 * k))
        carried = (body @ np.r_[H0, 1.0])[:3]
        # the head hangs back against the bob, nods to the beat, looks where it is told
        lag = V(0.0070 * g * math.cos(2 * th - 1.0), 0.012 * g * math.sin(th - 1.3), -0.55 * bob + 0.0075 * g * math.cos(2 * th - 3.6))
        head_at = carried + lag + k * V(-0.012 + 0.004 * q(31), 0.006 * q(19, 1), 0.022 + 0.004 * q(43))
        ly, lp = look
        hy = 0.42 * math.tanh(ly) + 0.045 * g * math.sin(th - 1.7) + k * 0.10 * q(11.3)
        hp = HEAD_PITCH - 0.45 * lp + 0.035 * g * math.sin(2 * th - 1.6) - 0.030 * g + k * (-0.40 + 0.03 * q(27, 2))
        hr = 0.075 * g * math.sin(th - 1.9) - 0.10 * g * math.tanh(ly) + k * 0.06 * q(15.1, 1)
        laugh = max(0.0, math.sin(t * 12.4 - 0.6)) * (0.55 + 0.45 * math.sin(t * 2.1 + 0.4))
        gape = g * (0.245 + 0.050 * math.sin(2 * th - 2.3) + 0.070 * laugh) + k * (0.76 + 0.05 * q(23) + 0.035 * q(41, 1))
        return dict(k=k, g=g, th=th, br=br, bob=bob, roll=roll, yaw=yaw, pitch=pitch, squash=squash, body=body, head_at=head_at, hy=hy, hp=hp, hr=hr, gape=gape,
                    s2=s2, c2=c2)

    def _matrices(self, S, t, crank, look, legs):
        k, g, th = S['k'], S['g'], S['th']
        M = np.tile(np.eye(4), (len(BONES), 1, 1))
        Rh = rot_z(S['hy']) @ rot_y(S['hp']) @ rot_x(S['hr']) @ rot_y(-HEAD_PITCH)
        head = np.eye(4)
        head[:3, :3], head[:3, 3] = Rh, S['head_at'] - Rh @ H0
        b = np.linspace(0, 1, K)
        for i in range(K):
            M[i] = S['body'] * (1 - b[i]) + head * b[i]
            bow = 4 * b[i] * (1 - b[i])                         # the neck's own whip between the two
            M[i][:3, 3] += bow * V(0.0060 * g * math.cos(2 * th - 1.9) - 0.022 * k, 0.010 * g * math.sin(th - 0.8), 0.004 * g * math.cos(2 * th - 3.0) + 0.006 * k)
        M[BI['jaw']] = head @ rigid(rot_y(S['gape'] - OPEN0), HINGE)
        lick = 0.05 * g * math.sin(2 * th - 2.9) + k * (0.30 + 0.20 * math.sin(t * 33.0)) - 0.02 * g
        M[BI['tongue']] = M[BI['jaw']] @ rigid(rot_y(-lick) @ rot_z(0.18 * k * math.sin(t * 25.0) + 0.06 * g * math.sin(th - 2.0)), (0.262, 0, 0.972))
        wag = 0.20 * g * math.sin(2 * th - 1.2) + 0.05 * k * math.sin(t * 51)
        M[BI['tail']] = S['body'] @ rigid(rot_z(wag) @ rot_y(0.16 * g * math.cos(2 * th - 2.8) + 0.10 * g - 0.12 * k), (-0.400, 0, 0.800))
        fr, fr0 = self._leg_frames(legs), self._leg_frames(self.legs0)
        for key, s in LEGSIDE.items():
            for bone in ('drum', 'tars', 'foot'):
                m = fr[bone + key]
                if bone == 'drum':
                    a, z = legs[key], self.legs0[key]
                    st = np.linalg.norm(a['hock'] - a['top']) / np.linalg.norm(z['hock'] - z['top'])
                    m = m @ np.diag((st, 1 / math.sqrt(st), 1 / math.sqrt(st), 1.0))
                M[BI[bone + key]] = m @ np.linalg.inv(fr0[bone + key])
            grip = V(0.215, 0.2075 * s, 0.7125)
            hand = rigid(rot_x(0.10 * g * s * math.sin(th - 0.6)) @ rot_y(0.06 * g * S['c2'] - 0.10 * k), grip)
            M[BI['hand' + key]] = hand
            flap = V(-0.004, 0.012 * s, 0.006) * g * math.sin(2 * th - 1.8) + V(-0.02, 0.050 * s, 0.035) * k * (0.6 + 0.4 * math.sin(t * 21 + s))
            m = (S['body'] + hand) / 2
            m[:3, 3] += flap
            M[BI['elbow' + key]] = m
            E, c = self.eye_frame(s)
            want = Rh.T @ (rot_z(look[0]) @ rot_y(-look[1]) @ V(1, 0, 0))
            ax = E[:, 0]
            ang = math.acos(max(-1.0, min(1.0, float(want @ ax))))
            lim = 0.52
            turn_by = lim * math.tanh(0.42 * ang / lim)
            G = turn(np.cross(ax, want) if ang > 1e-4 else V(0, 0, 1), turn_by) if ang > 1e-4 else np.eye(3)
            dart = k * V(0, 0.05 * math.sin(t * 61 + s), 0.05 * math.sin(t * 53))
            G = rot_z(dart[1]) @ rot_y(dart[2]) @ G
            size = 1 + 0.15 * k
            M[BI['eye' + key]] = head @ rigid(G * size, c, ax * 0.0030 * k)
            brow = rigid(turn(E[:, 0], -s * (0.30 * g + 0.46 * k)), (0.212, 0.050 * s, 1.100), V(0.001, 0.004 * s, 0.005 * g + 0.005 * g * (0.5 + 0.5 * S['s2']) + 0.021 * k))
            M[BI['brow' + key]] = head @ brow
        return M, head

    def set(self, t, crank, wheel, mood, look=(0.0, 0.0), blink=0.0, wind=0.0, breath=None, wet=0.0):
        S = self._state(t, crank, mood, look, breath)
        k, g, th = S['k'], S['g'], S['th']
        legs = self._legs(crank, S['body'], smoothstep(0.35, 0.95, k), t)
        M, head = self._matrices(S, t, crank, look, legs)
        Mf = M.astype(np.float32)
        self.bike.set(crank, wheel)
        ruffle = 0.05 * k + 0.012 * g * (1 + S['s2'])
        gust = 0.010 * g + 0.030 * k + 0.12 * wind
        for p in self.pieces:
            p.pose(Mf, ruffle, gust, t)
        # the ball's pupil: wide and bright when merry, a pin when not
        pupil = 0.60 * g + 0.15 * k
        v, _, _ = self._ball(pupil)
        E = self.eyes
        half = len(v)
        for i, (key, s) in enumerate(LEGSIDE.items()):
            F, c = self.eye_frame(s)
            E.rest[i * half:(i + 1) * half] = v @ F.T + c
        E.pose(Mf, 0, 0, t)
        # lids: a smile pushes the lower one up; fear pulls both off the ball
        shut = float(np.clip(blink, 0, 1))
        rows = []
        for key, s in LEGSIDE.items():
            up = (0.84 + 0.05 * S['s2']) * g + 1.22 * k + 0.20 * look[1] * g
            lo = 0.64 * g + 1.16 * k - 0.12 * look[1] * g
            wide = 1.12 * g + 1.24 * k
            up = up * (1 - shut) + (-lo * 0.62 + 0.02) * shut
            lo = lo * (1 - 0.40 * shut)
            v, _ = self._lid(s, up, lo, wide, 1 + 0.15 * k, 0.10 * g * (1 - shut))
            rows.append(v + EYE_AXIS * V(1, s, 1) * 0.0030 * k)
        v = np.concatenate(rows)
        self.lids.write(v @ head[:3, :3].T + head[:3, 3])
        # crest: leans and flicks with the head, straight up in fear
        sway = -0.16 * g * math.sin(th - 2.7) - 0.25 * wind * math.sin(t * 9)
        bob = 0.17 * g * math.cos(2 * th - 1.3) + wind * (0.35 + 0.12 * math.sin(t * 17))
        v = np.concatenate([self._plume(p, k, t, sway, bob)[0] for p in self.plumes])
        self.crest.write(v @ head[:3, :3].T + head[:3, 3])
        v = np.concatenate([self._barbs(p, k, t, sway, bob).reshape(-1, 3) for p in self.plumes])
        self.crestfuzz.write(v @ head[:3, :3].T + head[:3, 3])
        self._pose_pouch(S, t, M[BI['jaw']], wind)
        for ob in self.obs:
            if ob.get('wet') != wet:
                ob['wet'] = float(wet)
                ob.update_tag()
        return S

    def _pose_pouch(self, S, t, jaw, wind):
        """It is a bag with a fish in it: it swings behind the head, bounces behind the bob and flaps when it screams."""
        k, g, th = S['k'], S['g'], S['th']
        q = self.pouch
        u, d, P = q['u'], q['d'], q['piece']
        v = P.rest.astype(float)
        swing = 0.020 * g * math.sin(th - 2.5) + k * 0.016 * math.sin(t * 19.0)
        drop = 0.010 * g * math.cos(2 * th - 3.9) - 0.018 * k
        fore = 0.007 * g * math.cos(2 * th - 2.9) - 0.030 * k
        v[:, 1] += swing * d ** 1.4 * smoothstep(0.0, 0.25, u)
        v[:, 2] -= drop * d ** 1.3 * smoothstep(0.02, 0.3, u)
        v[:, 0] += fore * d ** 1.3
        amp = (0.0015 * g + 0.0125 * k + 0.006 * wind) * np.sin(np.clip(u, 0, 1) * math.pi) ** 0.6 * d ** 0.7
        wave = np.sin(17 * u - t * 38.0 + 1.4 * q['side']) + 0.45 * np.sin(31 * u - t * 61.0 + 2.0 * d)
        v += q['out'] * (amp * wave)[:, None]
        P.write(v @ jaw[:3, :3].T + jaw[:3, 3])
        wall = v
        # the fish rides in the belly of it, tail going
        f = self.fish_rest.copy()
        tail = smoothstep(0.02, -0.09, f[:, 0])
        f[:, 1] += (0.010 + 0.012 * k) * tail * math.sin(t * 9.0 + 1.0) + 0.012 * k * tail * math.sin(t * 34.0)
        R = rot_y(0.52 + 0.10 * g * math.sin(2 * th - 3.4) + 0.35 * k * math.sin(t * 14.0)) @ rot_z(0.10 * math.sin(t * 2.3))
        at = V(0.432 + 0.010 * g * math.sin(t * 2.9) + fore * 0.6, -0.0235 + swing * 0.40, 0.795 - drop * 0.7 + 0.004 * math.sin(t * 3.7))
        flat = f[:, 1].copy()
        f = f @ R.T + at
        # it lies along the skin of the pouch: the skin's own curve, averaged softly so that nothing jumps from frame to frame
        near = np.where((q['side'] < 0) & (d > 0.04) & (d < 0.93))[0][::6]                # always the same points
        W, G = wall[near].astype(np.float32), f.astype(np.float32)
        skin = np.empty(len(f))
        for a in range(0, len(f), 512):
            h = ((G[a:a + 512, None, 0] - W[None, :, 0]) ** 2 + (G[a:a + 512, None, 2] - W[None, :, 2]) ** 2) / 0.013 ** 2
            h = np.exp(h.min(1, keepdims=True) - h)
            skin[a:a + 512] = h @ W[:, 1] / h.sum(1)
        f[:, 1] = skin + 0.0125 + 0.55 * flat
        # and darkens it
        q2 = (wall - at) @ R
        x, z = q2[:, 0], q2[:, 2]
        xs = [-0.092, -0.088, -0.070, -0.056, -0.047, -0.026, 0.005, 0.030, 0.045, 0.052, 0.056]
        top = np.interp(x, xs, [0.0, 0.026, 0.013, 0.008, 0.012, 0.032, 0.040, 0.0235, 0.0125, 0.002, -0.01])
        low = np.interp(x, xs, [0.0, 0.026, 0.013, 0.008, 0.0085, 0.020, 0.0275, 0.0235, 0.0125, 0.002, -0.01])
        gap = np.maximum(z - top, -z - low)
        k2 = smoothstep(0.0030, -0.0030, gap) * (wall[:, 1] < 0)
        band = smoothstep(0.35, 0.75, np.sin(x * 420 + 60 * z)) * smoothstep(-0.05, -0.03, x) * smoothstep(0.026, 0.018, x) * smoothstep(0.022, 0.012, np.abs(z))
        eye = np.exp(-((np.hypot(x - 0.036, z - 0.0045) - 0.0058) / 0.0016) ** 2)
        k2 = k2 * (0.80 - 0.50 * band - 0.55 * eye)
        c = np.ones((len(wall), 4), np.float32)
        c[:, :3] = mixc(q['col'], V(0.26, 0.052, 0.004), k2)
        P.ob.data.attributes['col'].data.foreach_set('color', c.ravel())
        P.ob.data.update()
        self.fish.write(f @ jaw[:3, :3].T + jaw[:3, 3])


# ---------------------------------------------------------------- the contract

_toons = {}


def build_toon(parent=None, name='toon', seed=1, lod=0):
    T = Toon(parent, name, seed, lod)
    _toons[T.root.name] = T
    return T.root


def set_toon(root, t, crank, wheel, mood, look=(0.0, 0.0), blink=0.0, wind=0.0, breath=None, wet=0.0):
    """Pose the pair. t seconds; crank and wheel radians turned (ride.crank, ride.wheel); mood 0 merry .. 1 terrified; look
    (yaw + to its left, pitch + up) in radians from straight ahead; blink 0 .. 1; wind 0 .. 1; breath 0 .. 1 or None for
    its own; wet 0 dry .. 1 streaming with rain (beads and a slick shine on everything)."""
    _toons[root.name].set(t, crank, wheel, mood, look, blink, wind, breath, wet)


def toon_objects(root):
    return list(_toons[root.name].obs)


def toon_of(root):
    return _toons[root.name]


def performance(t, mood=0.0):
    """What an animator would add: glances at the camera on its right, blinks on the turns of the head."""
    m = float(np.clip(mood, 0, 1))
    bump = lambda a, b, c, d: float(smoothstep(a, b, t) * smoothstep(d, c, t))
    cheek = bump(0.58, 0.82, 1.42, 1.68)
    look = (-1.25 * cheek * (1 - m), 0.10 * cheek * (1 - m) + 0.12 * m)
    blink = max(bump(0.60, 0.66, 0.68, 0.76), bump(1.50, 1.56, 1.58, 1.66)) * (1 - m)
    return dict(look=look, blink=blink, wind=0.10 + 0.55 * m)


def match_pose(t, crank, mood=0.0, look=(0.0, 0.0), breath=None, fear=None):
    """The real rider (motion.rider_bird, in the same root) posed exactly inside the cartoon of this moment."""
    from .pelican import STAND
    S = Toon._state(None, t, crank, mood, look, breath)
    legs = Toon._legs(None, crank, S['body'], smoothstep(0.35, 0.95, S['k']), t)
    c = (S['body'] @ np.r_[C0, 1.0])[:3]
    bone = lambda p: (S['body'] @ np.r_[p, 1.0])[:3]
    n1, n2 = V(0.125, 0.0, 0.885), V(0.095, 0.0, 0.975)
    d = S['head_at'] - H0
    p = dict(STAND, body=tuple(c), pitch=SEAT_PITCH + S['pitch'], body_roll=S['roll'], head=tuple(S['head_at']), head_yaw=S['hy'], head_pitch=S['hp'],
             head_roll=S['hr'], neck1=tuple(lerp3(bone(n1), n1 + d, 0.30)), neck2=tuple(lerp3(bone(n2), n2 + d, 0.68)), beak_open=S['gape'], pouch=1.0,
             fear=S['k'] if fear is None else fear, crest=1.0)
    p.update(feet=tuple(tuple(legs[s]['foot']) for s in 'LR'), foot_pitch=tuple(legs[s]['pitch'] for s in 'LR'), foot_yaw=tuple(legs[s]['yaw'] for s in 'LR'),
             tarsus=tuple(tuple(rot_z(-legs[s]['yaw']) @ (legs[s]['hock'] - legs[s]['foot'])) for s in 'LR'))
    return p
