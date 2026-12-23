"""The storm itself: twenty kilometres of cloud, ray-traced once into pictures the world shader then moves and lights.

    blender -b -P bakesky.py -- all            (about four minutes on one card; see bakesky.py)

A real volume with structure from two kilometres down to ten metres is far too dear to trace in every frame, and
nothing in it is nearer than some hundreds of metres, so it is traced here once from the middle of the set:

    deck.exr     RGB: the deck by moonlight and the pale horizon; A: how much of what is behind it is hidden
    scud.exr     the same for the torn rags that race under the deck
    flash.exr    R, G, B: the deck lit by strike 1, 2 and 3, from inside and from the channel below it
    scudflash.exr  the same for the rags

sky.setup_world() reads them. Every picture is an equirectangular strip, LAT0 to LAT1 degrees above the horizon.
"""
import math
import os

import bpy
import numpy as np

from . import mats
from .geo import norm

EYE = (0.0, -50.0, 15.0)
LAT0, LAT1 = -3.0, 90.0
MOON = tuple(norm(np.array((-0.255, 0.93, 0.288))))
VERSION = 'v1'
BASE, TOP = 560.0, 2300.0           # metres: the mean cloud base, the cloud top
SPAN = 11000.0                      # half the width of the storm

# What each strike lights inside the cloud: (x, y, z, watts). The channel itself hangs under the first of them.
# Those over 600 m glow through the cloud; those under it are leaders crawling along the base, and rake its relief.
STRIKES = (
    ((-420.0, 160.0, 800.0, 6.0e8), (-1500.0, 500.0, 850.0, 1.2e9), (-260.0, 60.0, 300.0, 0.7e8), (-900.0, -150.0, 380.0, 1.5e8),
     (-1900.0, 700.0, 360.0, 3.0e8), (-3400.0, -500.0, 340.0, 5.0e8)),
    ((900.0, 1500.0, 850.0, 1.0e9), (-700.0, 1900.0, 850.0, 1.0e9), (800.0, 1300.0, 300.0, 1.2e8), (300.0, 800.0, 380.0, 1.0e8),
     (1900.0, 2600.0, 360.0, 4.0e8), (-1500.0, 2900.0, 360.0, 4.0e8)),
    ((-120.0, 240.0, 800.0, 6.0e8), (-1300.0, 1700.0, 850.0, 1.2e9), (-60.0, 80.0, 300.0, 0.7e8), (700.0, 900.0, 370.0, 1.5e8),
     (-800.0, 900.0, 370.0, 1.8e8), (1800.0, 2900.0, 350.0, 5.0e8)),
)


def folder(make=False):
    """Where the pictures are: $PELICAN_SKY, or this project's cache."""
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'cache', 'sky-' + VERSION)
    places = [os.environ.get('PELICAN_SKY', ''), here]
    for p in places:
        if p and os.path.exists(os.path.join(p, 'deck.exr')) and os.path.exists(os.path.join(p, 'flash.exr')):
            return p
    if make:
        p = places[0] or here
        os.makedirs(p, exist_ok=True)
        return p
    return None


# ------------------------------------------------------------------ the cloud, as a density

def _field(t, scud):
    """(cloud 0..1, rain 0..1) at the shading point, metres."""
    pos = t.n('NewGeometry').outputs['Position']
    p = t.vmath('MULTIPLY', pos, (0.001,) * 3)                       # kilometres
    sep = t.n('SeparateXYZ', None, Vector=pos)
    x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    flat = t.vmath('MULTIPLY', p, (1.0, 1.0, 0.0))
    M, A, S = (lambda a, b: t.math('MULTIPLY', a, b)), (lambda a, b: t.math('ADD', a, b)), (lambda a, b: t.math('SUBTRACT', a, b))

    def curl(vec, scale, amount, detail=3.0):
        c = t.n('TexNoise', None, Vector=vec, Scale=scale, Detail=detail).outputs['Color']
        return t.vmath('ADD', vec, t.vmath('MULTIPLY', t.vmath('SUBTRACT', c, (0.5,) * 3), (amount,) * 3))

    def billow(vec, scale, smooth=0.35):
        n = t.n('TexVoronoi', {'feature': 'SMOOTH_F1'}, Vector=vec, Scale=scale, Smoothness=smooth)
        return S(1.0, n.outputs['Distance'])

    if scud:
        q = curl(p, 1.3, 0.55, 4.0)
        wide = t.noise(t.vmath('MULTIPLY', q, (1.0, 1.0, 2.2)), 1.05, 3.0, 0.55)
        fine = t.noise(curl(p, 9.0, 0.10), 9.5, 7.0, 0.66)
        lump = billow(q, 5.2)
        mid = A(250.0, M(S(t.noise(flat, 0.9, 2.0), 0.5), 220.0))
        level = S(1.0, t.math('POWER', M(t.math('ABSOLUTE', S(z, mid)), 1 / 130.0), 1.6))
        d = A(A(M(S(wide, 0.60), 4.2), M(S(fine, 0.5), 2.1)), A(M(S(lump, 0.5), 0.65), M(S(level, 1.0), 0.55)))
        return t.ramp(d, 0.0, 0.75), None

    q = curl(p, 0.42, 1.10)
    q2 = curl(q, 2.3, 0.26)
    # rolls under the base, lying across the wind, and a lowered wall to the west
    roll = t.noise(t.vmath('MULTIPLY', q, (0.62, 1.75, 0.4)), 0.85, 3.0, 0.5)
    wide = t.noise(t.vmath('MULTIPLY', q, (1.0, 1.0, 0.0)), 0.20, 3.0, 0.5)
    base = A(BASE, A(M(S(wide, 0.5), 820.0), M(S(roll, 0.5), -760.0)))
    lift = M(S(z, base), 1 / 230.0)
    big, small = billow(q2, 1.55), billow(q2, 4.3)
    tiny = billow(curl(p, 6.0, 0.10), 12.0)
    fine = t.noise(curl(p, 5.0, 0.12), 8.0, 9.0, 0.68)
    d = A(t.math('MINIMUM', lift, 1.5), A(M(S(big, 0.52), 1.70), M(S(small, 0.52), 1.45)))
    d = A(d, A(M(S(tiny, 0.5), 0.85), M(S(fine, 0.5), 2.7)))
    d = S(d, t.ramp(z, TOP * 0.72, TOP, 0.0, 3.0))
    # thin places, where some sky shows through
    d = S(d, t.ramp(t.noise(q, 0.36, 4.0, 0.55), 0.54, 0.70, 0.0, 2.1))
    # the break the moon looks through: torn by the same noise
    off = t.vmath('SUBTRACT', pos, EYE)
    along = t.n('VectorMath', {'operation': 'DOT_PRODUCT'})
    t.set(along, '0', off)
    t.set(along, '1', MOON)
    s = t.math('MAXIMUM', along.outputs['Value'], 1.0)
    away = t.n('VectorMath', {'operation': 'LENGTH'})
    axis = t.vmath('MULTIPLY', t.n('CombineXYZ', None, X=s, Y=s, Z=s).outputs[0], MOON)
    t.set(away, '0', t.vmath('MULTIPLY', t.vmath('SUBTRACT', off, axis), (0.62, 0.62, 1.55)))
    ang = A(t.math('DIVIDE', away.outputs['Value'], s), M(S(t.noise(q2, 1.9, 5.0, 0.62), 0.5), 0.42))
    d = S(d, t.ramp(ang, 0.010, 0.150, 3.6, 0.0))
    # rain shafts under the base, leaning with the wind, none of them over the set
    fallen = M(S(BASE, z), 0.00038)
    lean = t.n('CombineXYZ', None, X=t.math('SUBTRACT', M(x, 0.001), fallen), Y=t.math('SUBTRACT', M(y, 0.001), M(fallen, 0.8)), Z=0.0).outputs[0]
    where = t.ramp(t.noise(lean, 0.62, 3.0, 0.55), 0.52, 0.68)
    streak = t.ramp(t.noise(lean, 4.2, 5.0, 0.6), 0.30, 0.74, 0.35, 1.0)
    far = t.math('SQRT', A(M(x, x), M(y, y)))
    rain = M(M(where, streak), M(t.ramp(far, 1100.0, 2100.0), t.ramp(z, BASE + 60.0, BASE - 160.0)))
    return t.ramp(d, 0.0, 0.20), rain


def _cloud(scud):
    t = mats.Tree('scud_bake' if scud else 'deck_bake')
    body, rain = _field(t, scud)
    sigma = t.math('MULTIPLY', body, 0.020 if scud else 0.026)
    if rain is not None:
        sigma = t.math('ADD', sigma, t.math('MULTIPLY', rain, 0.00075))
    t.volume(t.n('VolumeScatter', None, Color=(0.965, 0.972, 0.985, 1), Anisotropy=0.35 if scud else 0.45, Density=sigma))
    return t.m


def scene(kind, width, samples, bounces=5, look=None):
    """kind: deck, scud, flash0..2 or scudflash0..2. Sets up everything but the call to render."""
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    sc = bpy.context.scene
    scud = kind.startswith('scud')
    lo, hi, half = (60.0, 520.0, 3800.0) if scud else (-26.0, TOP, SPAN)
    from . import geo, render
    v, q = geo.box((EYE[0], EYE[1], (lo + hi) / 2), (half * 2, half * 2, hi - lo))
    geo.mesh_obj('storm', v, q, mat=_cloud(scud), smooth=False, rest=False)
    render.setup(width, int(round(width * (LAT1 - LAT0) / 360.0)), samples, 0.03)
    sc.render.film_transparent = True
    c = sc.cycles
    c.volume_biased = True
    c.volume_step_rate = 0.32 if scud else 0.075
    c.volume_max_steps = 1024
    c.volume_bounces, c.max_bounces = bounces, bounces + 1
    c.use_light_tree = False
    c.sample_clamp_indirect = 0.0
    cam = bpy.data.cameras.new('dome')
    cam.type = 'PANO'
    p = cam if hasattr(cam, 'panorama_type') else cam.cycles
    p.panorama_type = 'EQUIRECTANGULAR'
    p.latitude_min, p.latitude_max = math.radians(LAT0), math.radians(LAT1)
    p.longitude_min, p.longitude_max = -math.pi, math.pi
    cam.clip_start, cam.clip_end = 0.1, 60000.0
    ob = bpy.data.objects.new('dome', cam)
    sc.collection.objects.link(ob)
    ob.location = EYE
    ob.rotation_euler = (math.pi / 2, 0.0, 0.0)                      # looking along +Y: north is the middle of the strip
    sc.camera = ob
    if look:                                                         # through a lens, to judge it
        from mathutils import Vector
        cam.type, cam.lens = 'PERSP', look[1]
        ob.rotation_euler = Vector(look[0]).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
    bg = sc.world.node_tree.nodes['Background']
    if 'flash' not in kind:
        from .sky import _sun, _World
        _sun('moon', tuple(-v for v in MOON), 2.4, (0.74, 0.84, 1.0), None, 0.02)
        # the moon's road on the sea, thrown back up at the underside, and a little from the open west
        _sun('sea_shine', (-MOON[0], -MOON[1], 0.20), 0.30, (0.70, 0.82, 1.0), None, 0.5)
        _sun('west_shine', (0.95, 0.10, 0.16), 0.10, (0.76, 0.84, 1.0), None, 0.6)
        w = _World(sc.world)
        d = w.vmath('NORMALIZE', w.n('TexCoord').outputs['Generated'], (0, 0, 0))
        z = w.n('SeparateXYZ', None, Vector=d).outputs['Z']
        flat = norm(np.array((MOON[0], MOON[1], 0.0)))
        toward = w.math('MULTIPLY', w.math('ADD', w.dot(d, tuple(flat)), 1.0), 0.5)
        # night under the storm: a pale band along the horizon, most of it below the moon; black sea; a dim upper sky
        band = w.math('EXPONENT', w.math('MULTIPLY', w.math('MULTIPLY', z, z), -90.0))
        glow = w.math('MULTIPLY', band, w.math('ADD', 0.028, w.math('MULTIPLY', w.math('POWER', toward, 3.0), 0.115)))
        glow = w.math('ADD', glow, w.ramp(z, 0.05, 0.6, 0.0, 0.055))
        w.surface(w.n('Background', None, Color=w.scale((0.80, 0.90, 1.0), glow), Strength=1.0))
    else:
        bg.inputs['Strength'].default_value = 0.0
        bg.inputs['Color'].default_value = (0, 0, 0, 1)
        from .props import light
        for i, (x, y, z, watts) in enumerate(STRIKES[int(kind[-1])]):
            light('strike%d' % i, 'POINT', (x, y, z), watts, (1, 1, 1), size=25.0)
            print('NOTE strike light', x, y, z, watts, flush=True)
    return sc
