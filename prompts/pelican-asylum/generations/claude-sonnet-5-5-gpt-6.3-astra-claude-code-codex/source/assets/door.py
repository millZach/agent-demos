"""Doors: the locked steel doors along the corridor, and the cell door that slams.

build_cell_door() returns one root; set_cell_door(root, t) swings it from film time alone.
side_door() is part of the corridor; set_eyes() drives whoever is behind the slots.

Anything on the swinging door takes its texture from the 'rest' attribute, never from world position,
or the rust would crawl across it as it moves.
"""

import math

import numpy as np

import shots

from . import geo, mats
from .cell import Wall
from .geo import Builder, V, catmull, norm
from .hardware import LEATHER, Hardware
from .props import lettering

HALF = shots.CORRIDOR['half_width']
DOOR_W, DOOR_H = 0.96, 2.14
# (side, y, number): where the grey-box has them, clear of the cards and the day-room screen
SIDE_DOORS = ((-1, 2.1, 3), (-1, 5.5, 5), (-1, 8.1, 7), (-1, 11.2, 9), (-1, 14.4, 11), (-1, 17.6, 15),
              (1, 2.1, 4), (1, 5.3, 6), (1, 18.5, 16))
# slots that are watching on the way in; every slot is once the typing starts
ALWAYS = {(-1, 2.1), (-1, 8.1), (1, 5.3), (-1, 14.4), (-1, 17.6), (1, 18.5)}
EYE_Z, EYE_GAP, EYE_R = 1.55, 0.052, 0.017


@mats.cached
def door_rust():
    """mats.rust(), but stuck to the object instead of the room."""
    t = mats.Tree('door_rust')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    mask = t.ramp(t.noise(pos, 6.5, 9, 0.72), 0.49, 0.56)
    streak = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (22.0, 22.0, 1.8)), 1.0, 5, 0.65), 0.52, 0.68)
    mask = t.math('MAXIMUM', mask, t.math('MULTIPLY', streak, 0.85))
    rcol = t.mix(t.noise(pos, 48.0, 5, 0.7), (0.035, 0.014, 0.006), (0.27, 0.10, 0.028))
    base = t.mix(mask, col, rcol)
    h = t.math('ADD', t.math('MULTIPLY', t.noise(pos, 130.0, 5, 0.7), mask), t.math('SUBTRACT', 1.0, mask))
    p = t.principled(Base_Color=base, Roughness=t.ramp(mask, 0.0, 1.0, 0.3, 0.82, False),
                     Metallic=t.ramp(mask, 0.0, 1.0, 0.55, 0.15, False), Normal=t.bump(h, 0.002, 0.9))
    t.surface(p)
    return t.m


def _box(B, xa, xb, ya, yb, za, zb, color):
    v, q = geo.box(((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2), (abs(xb - xa), abs(yb - ya), abs(zb - za)))
    B.add(v, q, color=color)


# ---------------------------------------------------------------- the doors along the corridor

def _eyes(parent, index, side, y):
    """Two eyes in the dark. The empty carries what set_eyes() needs."""
    root = geo.empty('eyes%d' % index, parent)
    root.location = (side * (HALF + 0.024), y, EYE_Z)
    root['kind'], root['index'], root['side'], root['y'] = 'eyes', index, side, y
    root['always'] = (side, y) in ALWAYS
    for k in (-1, 1):
        c = V(0.0, k * EYE_GAP, 0.0)
        v, q = geo.ellipsoid(c, (EYE_R * 0.9, EYE_R, EYE_R), nu=14, nv=20)
        geo.mesh_obj('slot_eye', v, q, mat=mats.emission('eyeglint', 0.62, 0.44, 0.11, 0.9), parent=root)
        v, q = geo.ellipsoid((0, 0, 0), (0.0062, 0.0062, 0.0062), nu=10, nv=14)
        pupil = geo.mesh_obj('slot_pupil', v, q, color=np.zeros((len(v), 3)), mat=mats.eye(), parent=root)
        pupil['kind'], pupil['k'] = 'pupil', k
        pupil.location = (-side * EYE_R * 0.78, k * EYE_GAP, 0.0)


def side_door(parent, index, side, y, number, rng):
    """A riveted steel door set into the wall at x = side * HALF, with a barred slot you can see into."""
    root = geo.empty('door%d' % number, parent)
    hw = Hardware(300 + index)
    iron = Builder()
    face = V(-side, 0, 0)
    X = lambda depth: side * (HALF + depth)          # depth > 0 goes into the wall
    paint = V(0.055, 0.085, 0.068) * rng.uniform(0.7, 1.3)
    y0, y1 = y - DOOR_W / 2, y + DOOR_W / 2
    sy0, sy1, sz0, sz1 = y - 0.20, y + 0.20, EYE_Z - 0.09, EYE_Z + 0.09

    def box(da, db, ya, yb, za, zb, col=paint):
        _box(iron, X(da), X(db), ya, yb, za, zb, col)

    for ya, yb, za, zb in ((y0, sy0, 0.01, DOOR_H), (sy1, y1, 0.01, DOOR_H), (sy0, sy1, 0.01, sz0),
                           (sy0, sy1, sz1, DOOR_H)):
        box(0.0, 0.05, ya, yb, za, zb)
    for ya, yb in ((y0 - 0.07, y0), (y1, y1 + 0.07)):
        box(-0.022, 0.15, ya, yb, 0.0, DOOR_H + 0.07, paint * 0.6)
    box(-0.022, 0.15, y0, y1, DOOR_H, DOOR_H + 0.07, paint * 0.6)
    for za, zb in ((0.30, 0.40), (1.02, 1.12), (1.78, 1.88)):
        box(-0.014, 0.0, y0 + 0.02, y1 - 0.02, za, zb, paint * 0.85)
        for ry in np.linspace(y0 + 0.06, y1 - 0.06, 9):
            hw.rivet(V(X(-0.016), ry, (za + zb) / 2), face, 0.011)
    for ya, yb, za, zb in ((sy0 - 0.035, sy1 + 0.035, sz0 - 0.035, sz0), (sy0 - 0.035, sy1 + 0.035, sz1, sz1 + 0.035),
                           (sy0 - 0.035, sy0, sz0, sz1), (sy1, sy1 + 0.035, sz0, sz1)):
        box(-0.016, 0.0, ya, yb, za, zb, paint * 0.9)
    for k in (-1, 0, 1):
        yy = y + k * 0.105
        v, q, t = geo.tube(np.array([(X(-0.010), yy, sz0), (X(-0.010), yy, sz1)]), 0.0075, 12)
        iron.add(v, q, t, color=(0.09, 0.075, 0.05))
    for zz in (0.55, 1.55):
        v, q, t = geo.tube(np.array([(X(-0.014), y1 - 0.02, zz - 0.09), (X(-0.014), y1 - 0.02, zz + 0.09)]), 0.021, 16)
        iron.add(v, q, t, color=paint * 0.6)
    hx = X(-0.052)
    hw.wire(catmull([(X(0.0), y0 + 0.10, 0.90), (hx, y0 + 0.10, 0.92), (hx, y0 + 0.10, 1.08), (X(0.0), y0 + 0.10, 1.10)], 20),
            0.011, sides=10)
    box(-0.012, 0.0, y0 + 0.065, y0 + 0.135, 0.76, 0.87, paint * 0.5)
    iron.object('corridor_door%d' % number, mats.rust(), root, smooth=False)
    lettering(root, 'door_number%d' % number, str(number), 0.13, (X(0.0), y, 1.98), (0, -side, 0),
              (0.34, 0.30, 0.19), max_width=0.4)
    v, q = geo.box((X(0.14), y, EYE_Z), (0.02, 0.52, 0.34))
    geo.mesh_obj('slot_dark%d' % number, v, q, color=np.tile((0.004, 0.005, 0.004), (8, 1)),
                 mat=mats.vcol('void', 1.0, 10.0, 0.001), parent=root, smooth=False)
    _eyes(root, index, side, y)
    hw.emit('corridor_door%d_hw' % number, root)
    return root


def set_eyes(root, t, eye=None):
    """Show, blink and aim the eyes under `root` for film time t; `eye` is the camera position."""
    for ob in root.children_recursive:
        if ob.get('kind') != 'eyes':
            continue
        n, side, y = ob['index'], ob['side'], ob['y']
        out = t >= shots.T['typing_start'] + (n % 5) * 0.22
        blink = (t * 0.37 + n * 0.29) % 1.0 < 0.045
        visible = bool(ob['always'] or out) and not blink
        shift = 0.0 if eye is None else max(-0.04, min(0.04, (eye[1] - y) * 0.03))
        ob.location = (side * (HALF + 0.024), y + shift, EYE_Z)
        for part in ob.children:
            part.hide_render = part.hide_viewport = not visible
            if part.get('kind') == 'pupil':
                centre = V(0.0, part['k'] * EYE_GAP, 0.0)
                aim = V(-side, 0.0, 0.0)
                if eye is not None:
                    aim = norm(V(*eye) - (V(*ob.location) + centre))
                    # never let the pupil slide round the back of the eye
                    aim = norm(V(-side * max(-side * aim[0], 0.55), aim[1], aim[2]))
                part.location = tuple(centre + aim * EYE_R * 0.78)


# ---------------------------------------------------------------- the one that slams

def set_cell_door(root, t=None, segment=None, angle=None, slot=1.0):
    """Pose the door from film time (shots.cell_door_swing: shut before the eye match, open after it until
    the slam). `angle` overrides it, in degrees open into the corridor. slot: 1 shutter hanging open."""
    a = shots.cell_door_swing(t, segment) if angle is None else angle
    for ob in root.children_recursive:
        if ob.get('kind') == 'hinge':
            ob.rotation_euler = (0.0, 0.0, -math.radians(a))
        elif ob.get('kind') == 'shutter':
            ob.rotation_euler = (math.pi * slot, 0.0, 0.0)


def build_cell_door(parent=None, res=0.006):
    """Steel and rivets outside, padded canvas inside (the side the film's cell camera sees), hinged on its
    left, barred slot, drop shutter."""
    half, top = shots.CELL['door_half'], shots.CELL['door_height']
    w = 2 * half
    root = geo.empty('celldoor', parent)
    hinge = geo.empty('celldoor_hinge', root)
    plane = shots.CELL['y0'] - 0.3                      # the bars stand in this plane (shots.SLOT)
    hinge.location = (-half, plane + 0.02, 0.0)
    hinge['kind'] = 'hinge'
    hw = Hardware(81)
    rng = np.random.default_rng(81)
    paint = V(0.050, 0.068, 0.056)
    iron = Builder()
    # the slot and its bars are shots.SLOT: the camera passes between them
    SL = shots.SLOT
    su0, su1, sv0, sv1 = half + SL['x0'], half + SL['x1'], SL['z0'], SL['z1']
    front = V(0, -1, 0)                                           # outward face, local
    for xa, xb, za, zb in ((0.006, w - 0.006, 0.012, sv0), (0.006, w - 0.006, sv1, top - 0.008),
                           (0.006, su0, sv0, sv1), (su1, w - 0.006, sv0, sv1)):
        _box(iron, xa, xb, -0.038, 0.032, za, zb, paint)
    for z in (0.25, 1.15, 1.98):
        _box(iron, 0.03, w - 0.03, -0.054, -0.038, z - 0.04, z + 0.04, paint * 0.8)
        for x in np.linspace(0.08, w - 0.08, 12):
            hw.rivet(V(x, -0.056, z), front, 0.012)
    for x in (0.04, w - 0.04):
        for z in np.linspace(0.10, top - 0.10, 14):
            hw.rivet(V(x, -0.040, z), front, 0.009)
    for xa, xb, za, zb in ((su0 - 0.045, su1 + 0.045, sv0 - 0.045, sv0), (su0 - 0.045, su1 + 0.045, sv1, sv1 + 0.045),
                           (su0 - 0.045, su0, sv0, sv1), (su1, su1 + 0.045, sv0, sv1)):
        _box(iron, xa, xb, -0.058, -0.038, za, zb, paint * 0.9)
    for x in (su0 - 0.022, su1 + 0.022):
        for z in (sv0 - 0.022, sv1 + 0.022):
            hw.rivet(V(x, -0.060, z), front, 0.011)
    for bar in SL['bars']:
        x = half + bar
        v, q, t = geo.tube(np.array([(x, -0.020, sv0), (x, -0.020, sv1)]), SL['bar_radius'], 18)
        iron.add(v, q, t, color=(0.075, 0.062, 0.045))
    for z in (0.45, 1.80):
        v, q, t = geo.tube(np.array([(0.0, -0.048, z - 0.11), (0.0, -0.048, z + 0.11)]), 0.026, 18)
        iron.add(v, q, t, color=paint * 0.6)
        _box(iron, 0.0, 0.24, -0.052, -0.040, z - 0.035, z + 0.035, paint * 0.7)
    # lock box and its pull ring
    _box(iron, w - 0.21, w - 0.05, -0.070, -0.038, 0.78, 1.00, paint * 0.55)
    t_ = np.linspace(0, geo.TAU, 40)
    hw.wire(np.stack([w - 0.13 + 0.045 * np.cos(t_), np.full(40, -0.082), 0.86 + 0.045 * np.sin(t_)], axis=1),
            0.007, closed=True)
    _box(iron, half - 0.14, half + 0.14, -0.048, -0.038, 1.70, 1.89, V(0.008, 0.008, 0.007))
    iron.object('celldoor_iron', door_rust(), hinge, smooth=False)
    plate = lettering(hinge, 'celldoor_number', '18', 0.15, (half, -0.049, 1.795), (1, 0, 0), (0.50, 0.43, 0.27))
    plate.data.materials[0] = mats.brass()

    # padded inside face, the same tufted canvas as the walls it belongs to
    pad = Wall('door_pad', (w - 0.03, 0.032, 0.03), (-1, 0, 0), (0, 0, 1), (w - 0.06, top - 0.06), depth=0.032,
               cell=(0.30, 0.40), seed=600, seams=0,
               holes=((w - 0.03 - su1 - 0.02, w - 0.03 - su0 + 0.02, sv0 - 0.05, sv1 - 0.01),))
    pad.build(res, hinge, tint=(0.26, 0.23, 0.15), mat=mats.canvas())
    B = Builder()
    pad.buttons(B, rng)
    B.object('celldoor_buttons', mats.leather(), hinge)

    # the camera is inside the cell: leather binding round the pad and round the slot, so no cut edge shows
    trim = Builder()

    def bind(x0, x1, z0, z1, y, radius, every):
        for a, b, up in (((x0, z0), (x0, z1), (0, 1, 0)), ((x1, z0), (x1, z1), (0, 1, 0)),
                         ((x0, z0), (x1, z0), (0, 0, 1)), ((x0, z1), (x1, z1), (0, 0, 1))):
            pts = np.linspace(V(a[0], y, a[1]), V(b[0], y, b[1]), 60)
            v, q, t = geo.tube(pts, radius, 18, up=up)
            trim.add(v, q, t, color=LEATHER * (0.65 + 0.7 * geo.noise(v, 14.0, 35))[:, None])
            n = max(2, int(np.linalg.norm(pts[-1] - pts[0]) / every))
            for k in range(n):
                p = pts[0] + (pts[-1] - pts[0]) * ((k + 0.5) / n)
                hw.rivet(V(p[0], y + radius, p[2]), (0.0, 1.0, 0.0), radius * 0.30)

    bind(0.035, w - 0.035, 0.040, top - 0.040, 0.046, 0.026, 0.17)
    bind(su0 - 0.030, su1 + 0.030, sv0 - 0.030, sv1 + 0.030, 0.052, 0.024, 0.11)
    trim.object('celldoor_binding', mats.leather(), hinge)

    shutter = geo.empty('celldoor_shutter', hinge)
    shutter.location = (half, -0.068, sv0 - 0.040)
    shutter['kind'] = 'shutter'
    S = Builder()
    _box(S, -0.235, 0.235, -0.008, 0.0, 0.012, 0.37, paint * 0.9)
    for x in (-0.18, 0.18):
        v, q, t = geo.tube(np.array([(x - 0.035, -0.004, 0.006), (x + 0.035, -0.004, 0.006)]), 0.012, 12)
        S.add(v, q, t, color=paint * 0.6)
    v, q = geo.ellipsoid((0.0, -0.022, 0.32), (0.018, 0.016, 0.018), nu=10, nv=14)
    S.add(v, q, color=(0.09, 0.07, 0.04))
    S.object('celldoor_shutter_plate', door_rust(), shutter, smooth=False)
    hw.emit('celldoor_hw', hinge)
    set_cell_door(root, angle=0.0)
    return root
