"""Doors: the locked steel doors along the corridor, and the cell door that slams.

build_cell_door() returns one root; set_cell_door(root, t) swings it from film time alone.
side_door() is part of the corridor; set_eyes() drives whoever is behind the slots.

Anything on the swinging door takes its texture from the 'rest' attribute, never from world position,
or the rust would crawl across it as it moves.
"""

from assets.hide import hide as _hide
import math

import numpy as np

import shots

from . import geo, mats, ruin
from .cell import Wall
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware
from .props import lettering

HALF = shots.CORRIDOR['half_width']
DOOR_W, DOOR_H = 0.96, 2.14
# (side, y, number): where the grey-box has them, clear of the cards and the day-room screen
SIDE_DOORS = ((-1, 2.1, 3), (-1, 5.5, 5), (-1, 8.1, 7), (-1, 11.2, 9), (-1, 14.4, 11), (-1, 17.6, 15),
              (1, 2.1, 4), (1, 5.3, 6), (1, 18.5, 16))
# slots that are watching on the way in; every slot is once the typing starts
ALWAYS = {(-1, 2.1), (-1, 8.1), (1, 5.3), (-1, 14.4), (-1, 17.6), (1, 18.5)}
EYE_Z, EYE_GAP, EYE_R = 1.55, 0.052, 0.0165
EYE_DEEP, EYE_GLOW = 0.034, 0.85        # how far behind the face of the door, and how much they give back
RUB_Z = 1.02                            # shoulder height of the birds that are marched past


def door_rust():
    return ruin.rusted(local=True)


@mats.cached
def eyeball():
    """An eye in the dark: 'rest' is in the ball's own metres with the gaze along +x, 'col' the iris. The iris gives
    back a little of the lamp, the pupil a dull ember; the cornea is wet."""
    t = mats.Tree('slot_eyeball')
    p = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    sep = t.n('SeparateXYZ', None, Vector=t.vmath('MULTIPLY', p, (1 / EYE_R,) * 3))
    out = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', sep.outputs['Y'], sep.outputs['Y']),
                                t.math('MULTIPLY', sep.outputs['Z'], sep.outputs['Z'])))
    front = t.ramp(sep.outputs['X'], 0.0, 0.1)
    ang = t.math('ARCTAN2', sep.outputs['Y'], sep.outputs['Z'])
    st = t.n('CombineXYZ', None, X=t.math('MULTIPLY', ang, 7.0), Y=t.math('MULTIPLY', out, 1.6)).outputs[0]
    fibre = t.ramp(t.noise(st, 1.0, 5, 0.7), 0.32, 0.66, 0.30, 1.25)
    iris = t.math('MULTIPLY', t.ramp(out, 0.40, 0.45), t.ramp(out, 0.72, 0.80, 1.0, 0.0))
    collar = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', out, 0.50)), 0.02, 0.10, 1.0, 0.55)
    shade = t.math('MULTIPLY', t.math('MULTIPLY', fibre, collar), t.math('MULTIPLY', iris, front))
    glow = t.vmath('MULTIPLY', col, shade)
    ember = t.math('MULTIPLY', t.ramp(out, 0.0, 0.40, 1.0, 0.25), t.math('MULTIPLY', t.ramp(out, 0.38, 0.42, 1.0, 0.0), front))
    glow = t.vmath('ADD', glow, t.vmath('MULTIPLY', (0.050, 0.012, 0.004), ember))
    base = t.vmath('ADD', t.vmath('MULTIPLY', glow, (0.7, 0.7, 0.7)), (0.004, 0.003, 0.003))
    skin = t.principled(Base_Color=base, Roughness=0.05, IOR=1.42, Emission_Color=glow, Emission_Strength=EYE_GLOW)
    t.surface(skin)
    return t.m


def _box(B, xa, xb, ya, yb, za, zb, color):
    v, q = geo.box(((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2), (abs(xb - xa), abs(yb - ya), abs(zb - za)))
    B.add(v, q, color=color)


# ---------------------------------------------------------------- painted steel

class Steel:
    """A Builder whose vertices also carry how worn they are (ruin.coated's 'wear')."""

    def __init__(self):
        self.B, self.w = Builder(), []

    def add(self, v, q=None, t=None, color=(0.05, 0.06, 0.05), wear=0.0):
        self.B.add(v, q, t, color=color)
        self.w.append(np.broadcast_to(np.asarray(wear, float), (len(v),)))

    def box(self, lo, hi, color, wear=0.55, r=0.0022, m=0.011):
        """A bar or plate with its arrises knocked off and the paint gone from them."""
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float)
        c, h = (lo + hi) / 2, (hi - lo) / 2
        r = min(r, h.min() * 0.6)
        for ax in range(3):
            i, j = (ax + 1) % 3, (ax + 2) % 3
            mi, mj = min(m, h[i] * 0.6), min(m, h[j] * 0.6)
            a, b = np.array((-h[i], -h[i] + mi, h[i] - mi, h[i])), np.array((-h[j], -h[j] + mj, h[j] - mj, h[j]))
            A, C = np.meshgrid(a, b, indexing='ij')
            ei, ej = np.abs(np.abs(A) - h[i]) < 1e-9, np.abs(np.abs(C) - h[j]) < 1e-9
            for s in (-1, 1):
                p = np.zeros((4, 4, 3))
                p[..., i], p[..., j] = A - np.sign(A) * ei * r * 0.45, C - np.sign(C) * ej * r * 0.45
                p[..., ax] = s * (h[ax] - (ei | ej) * r * 0.45)
                q = geo.grid_faces(4, 4)
                self.add(p.reshape(-1, 3) + c, q if s > 0 else q[:, ::-1], color=color, wear=((ei | ej) * wear).ravel())

    def tube(self, path, r, color, wear=0.2, sides=14, up=(0.21, 0.13, 0.97)):
        v, q, t = geo.tube(path, r, sides, up=up)
        self.add(v, q, t, color=color, wear=wear)

    def stud(self, p, normal, radius, color, wear=0.35, high=0.6):
        """A cup-headed rivet or bolt under the same paint as the plate."""
        n = norm(np.asarray(normal, float))
        u = norm(np.cross(n, (0.31, 0.77, 0.55)))
        a = np.linspace(0.0, math.pi / 2, 6)
        th = np.linspace(0, geo.TAU, 14, endpoint=False)
        v = (np.asarray(p, float) + (np.cos(a)[:, None, None] * (u * np.cos(th)[:, None] + np.cross(n, u) * np.sin(th)[:, None])
                                     + np.sin(a)[:, None, None] * n * high) * radius)
        self.add(v.reshape(-1, 3), geo.grid_faces(6, 14, True), color=color,
                 wear=np.repeat(np.linspace(0.1, 1.0, 6) * wear, 14))

    def plate(self, o, u, v, n, size, relief, color, wear, hole=None, step=0.0062, thick=0.045, edge=0.45):
        """A sheet of steel size (along u, along v) with relief(a, b) metres of dents and buckling; hole:
        (a0, a1, b0, b1). Its edges are rolled and turn back `thick`."""
        o, u, v, n = (np.asarray(k, float) for k in (o, u, v, n))
        near = lambda x, q: x[np.argmin(np.abs(x - q))]
        a, b = np.linspace(0, size[0], int(size[0] / step) + 1), np.linspace(0, size[1], int(size[1] / step) + 1)
        if hole:                                         # put grid lines on the edges of the opening
            for grid, cuts in ((a, hole[:2]), (b, hole[2:])):
                for q in cuts:
                    grid[np.argmin(np.abs(grid - q))] = q
        A, C = np.meshgrid(a, b, indexing='ij')
        rim = np.minimum(np.minimum(A, size[0] - A), np.minimum(C, size[1] - C))
        z = relief(A, C)
        inside = np.zeros((len(a) - 1, len(b) - 1), bool)
        if hole:
            dx = np.maximum(np.maximum(hole[0] - A, A - hole[1]), np.maximum(hole[2] - C, C - hole[3]))
            rim = np.minimum(rim, np.maximum(dx, 0.0))
            ca, cb = (a[:-1] + a[1:]) / 2, (b[:-1] + b[1:]) / 2
            inside = ((ca > hole[0]) & (ca < hole[1]))[:, None] & ((cb > hole[2]) & (cb < hole[3]))[None]
        z = z - 0.0030 * np.clip(1 - rim / 0.006, 0, 1) ** 2
        P = o + u * A[..., None] + v * C[..., None] + n * z[..., None]
        w = np.clip(wear(A, C) + edge * smoothstep(0.012, 0.0, rim), 0, 1)
        f = geo.grid_faces(len(a), len(b))
        f = f if np.dot(np.cross(u, v), n) > 0 else f[:, ::-1]
        self.add(P.reshape(-1, 3), f[~inside.ravel()], color=color, wear=w.ravel())

        def back(p, ww):
            m = len(p)
            self.add(np.vstack([p, p - n * thick]), geo.grid_faces(2, m), color=color * 0.8, wear=np.r_[ww, ww * 0.5])
        for sl in ((slice(None), 0), (slice(None), -1), (0, slice(None)), (-1, slice(None))):
            back(P[sl], w[sl])
        if hole:
            i0, i1 = (int(np.argmin(np.abs(a - q))) for q in hole[:2])
            j0, j1 = (int(np.argmin(np.abs(b - q))) for q in hole[2:])
            for sl in ((slice(i0, i1 + 1), j0), (slice(i0, i1 + 1), j1), (i0, slice(j0, j1 + 1)), (i1, slice(j0, j1 + 1))):
                back(P[sl], w[sl])

    def object(self, name, parent, weep=None, rub=None, local=True):
        ob = self.B.object(name, ruin.coated(local), parent, smooth=False)
        geo.set_attr(ob.data, 'wear', np.concatenate(self.w), 'FLOAT')
        v = np.vstack(self.B.v)
        for key, fn in (('weep', weep), ('rub', rub)):
            if fn is not None:
                geo.set_attr(ob.data, key, np.clip(fn(v), 0, 1), 'FLOAT')
        return ob


def dented(rng, size, blows, seed):
    """relief(a, b) for Steel.plate: a slow buckle and `blows` dents, most of them where boots and shoulders land."""
    hits = []
    for k in range(blows):
        low = rng.random() < 0.55
        hits.append((rng.uniform(0.1, 0.9) * size[0], (rng.uniform(0.12, 0.50) if low else rng.uniform(0.85, 1.35)),
                     rng.uniform(0.030, 0.100), rng.uniform(0.004, 0.012) * (1 if rng.random() < 0.7 else -0.8)))

    def relief(a, b):
        p = np.stack([np.asarray(a, float), np.asarray(b, float)], axis=-1)
        z = (geo.fbm(p, 2.1, 3, seed) - 0.5) * 0.0090 + (geo.noise(p, 9.0, seed + 1) - 0.5) * 0.0012
        for x, y, r, d in hits:
            q = np.hypot(p[..., 0] - x, (p[..., 1] - y) * 0.85) / r
            z = z - d * np.exp(-q ** 2 * 1.6) + d * 0.16 * np.exp(-((q - 1.25) / 0.35) ** 2)
        return z
    return relief


def clawed(rng, slot, size):
    """Scratches for ruin.score() on a door whose slot is (a0, a1, b0, b1): the little ones all round it, and the long
    ones that run down from it."""
    a0, a1, b0, b1 = slot
    fine, long = [], []
    for _ in range(64):
        x, y = rng.uniform(a0 - 0.02, a1 + 0.02), b0 - 0.045 - abs(rng.normal(0, 0.045))
        if rng.random() < 0.35:
            side = rng.random() < 0.5
            x, y = (a0 - 0.045 - abs(rng.normal(0, 0.03)) if side else a1 + 0.045 + abs(rng.normal(0, 0.03))), rng.uniform(b0 - 0.03, b1)
        ang, l = -math.pi / 2 + rng.normal(0, 0.50), rng.uniform(0.02, 0.085)
        s = np.linspace(0, 1, 5)[:, None]
        fine.append(V(x, y) + s * l * V(math.cos(ang), math.sin(ang)) + s ** 2 * rng.normal(0, 0.010, 2))
    for _ in range(rng.integers(4, 8)):
        long += ruin.gouges(rng, (rng.uniform(a0 - 0.06, a1 + 0.06), b0 - rng.uniform(0.045, 0.12)), rng.uniform(0.25, 0.75),
                            slope=rng.normal(0, 0.14), gap=rng.uniform(0.020, 0.030))
    for _ in range(3):
        long += ruin.gouges(rng, (rng.uniform(0.15, size[0] - 0.15), rng.uniform(0.45, 0.80)), rng.uniform(0.15, 0.38),
                            slope=rng.normal(0, 0.35), gap=rng.uniform(0.020, 0.030))
    return fine, long


# ---------------------------------------------------------------- the doors along the corridor

def _eyes(parent, index, side, y):
    """Someone standing close behind the slot. The empty carries what set_eyes() needs."""
    root = geo.empty('eyes%d' % index, parent)
    root.location = (side * (HALF + EYE_DEEP), y, EYE_Z)
    root['kind'], root['index'], root['side'], root['y'] = 'eyes', index, side, y
    root['always'] = (side, y) in ALWAYS
    iris = V(*((0.52, 0.27, 0.045), (0.58, 0.42, 0.15), (0.46, 0.15, 0.035), (0.50, 0.36, 0.09))[index % 4])
    lids, head = Builder(), Builder()
    for k in (-1, 1):
        v, q = geo.ellipsoid((0, 0, 0), (EYE_R,) * 3, nu=28, nv=40)
        ball = geo.mesh_obj('slot_eye', v, q, color=np.tile(iris, (len(v), 1)), mat=eyeball(), parent=root)
        ball['kind'], ball['k'] = 'ball', k
        ball.location = (0.0, k * EYE_GAP, 0.0)
        # wrinkled lids: a hood round the ball, open toward the slot, the upper one heavier
        a = np.linspace(0.0, 1.0, 16)
        th = np.linspace(0, geo.TAU, 48, endpoint=False)
        openup = 0.80 + 0.10 * np.cos(2 * th) - 0.20 * np.clip(np.sin(th), 0, 1) ** 2       # th = pi/2 is up
        ang = openup + a[:, None] * (2.2 - openup)
        r = EYE_R * (1.10 + 0.55 * a[:, None] ** 0.8 + 0.05 * np.sin(a[:, None] * 26))
        p = np.stack([-side * np.cos(ang) * r, k * EYE_GAP + np.sin(ang) * r * np.cos(th), np.sin(ang) * r * np.sin(th)], axis=-1)
        p = p + ((geo.noise(p, 260.0, 9 + k) - 0.5) * 0.0016)[..., None]
        lids.add(p.reshape(-1, 3), geo.grid_faces(16, 48, True), color=(0.016, 0.011, 0.009))
    v, q = geo.ellipsoid((side * 0.090, 0.0, 0.015), (0.075, 0.098, 0.115), nu=24, nv=32)
    v = v + (geo.noise(v, 70.0, 5)[:, None] - 0.5) * 0.006
    head.add(v, q, color=(0.012, 0.011, 0.012))
    lids.object('slot_lids', mats.leather(), root)
    head.object('slot_head', mats.vcol('slot_down', 0.9, 260.0, 0.003), root)


def side_door(parent, index, side, y, number, rng):
    """A riveted steel door set into the wall at x = side * HALF, with a barred slot you can see into."""
    root = geo.empty('door%d' % number, parent)
    local = np.random.default_rng(3000 + number)
    hw = Hardware(300 + index)
    n = V(-side, 0, 0)
    X = lambda depth: side * (HALF + depth)          # depth > 0 goes into the wall
    paint = V(0.047, 0.076, 0.060) * local.uniform(0.75, 1.30) * V(local.uniform(0.9, 1.15), 1, local.uniform(0.9, 1.15))
    y0, y1 = y - DOOR_W / 2, y + DOOR_W / 2
    slot = (DOOR_W / 2 - 0.20, DOOR_W / 2 + 0.20, EYE_Z - 0.09, EYE_Z + 0.09)
    hatch = (DOOR_W / 2 - 0.17, DOOR_W / 2 + 0.17, 0.565, 0.725)
    relief = dented(local, (DOOR_W, DOOR_H), 9 + number % 4, 310 + index)
    S = Steel()

    def wear(a, b):
        p = np.stack([a, b], axis=-1)
        w = 0.62 * np.exp(-((a - 0.10) / 0.055) ** 2 - ((b - 1.0) / 0.17) ** 2)                   # round the handle
        w = np.maximum(w, 0.55 * smoothstep(0.34, 0.05, b) * (0.4 + geo.noise(p, 8.0, 41)))       # boots
        dx = np.maximum(np.maximum(slot[0] - a, a - slot[1]), 0)
        dz = np.maximum(np.maximum(slot[2] - b, b - slot[3]), 0)
        return np.maximum(w, 0.72 * np.exp(-(np.hypot(dx, dz * 0.8) / 0.065) ** 2))

    S.plate((X(0.0), y0, 0.0), (0, 1, 0), (0, 0, 1), n, (DOOR_W, DOOR_H), relief, paint, wear, hole=slot)
    at = lambda a, b, d=0.0: V(X(-d), y0 + a, b)      # on the face, d metres proud of it

    def surface(uv):
        d = relief(uv[:, 0], uv[:, 1])
        return np.stack([np.full(len(uv), X(0.0)) - side * d, y0 + uv[:, 0], uv[:, 1]], axis=1), np.tile(n, (len(uv), 1))

    # frame of angle iron let into the brick
    for ya, yb in ((y0 - 0.075, y0 - 0.004), (y1 + 0.004, y1 + 0.075)):
        S.box((X(-0.026), ya, 0.0), (X(0.15), yb, DOOR_H + 0.075), paint * 0.62)
        for z in (0.35, 1.05, 1.75):
            S.stud((X(-0.027), (ya + yb) / 2, z), n, 0.011, paint * 0.62)
    S.box((X(-0.026), y0 - 0.075, DOOR_H + 0.004), (X(0.15), y1 + 0.075, DOOR_H + 0.075), paint * 0.62)
    # straps across, riveted, one with a rivet or two gone
    for za, zb in ((0.28, 0.385), (1.10, 1.195), (1.80, 1.895)):
        S.box((X(0.004), y0 + 0.018, za), (X(-0.0155), y1 - 0.018, zb), paint * 0.88)
        for ry in np.linspace(y0 + 0.055, y1 - 0.055, 9):
            if local.random() < 0.93:
                S.stud((X(-0.0155), ry + local.normal(0, 0.002), (za + zb) / 2), n, 0.0115, paint * 0.9)
    # a heavy frame round the slot, bars, and its shutter shoved half open on its rail
    for ya, yb, za, zb in ((slot[0] - 0.040, slot[1] + 0.040, slot[2] - 0.040, slot[2]), (slot[0] - 0.040, slot[1] + 0.040, slot[3], slot[3] + 0.040),
                           (slot[0] - 0.040, slot[0], slot[2], slot[3]), (slot[1], slot[1] + 0.040, slot[2], slot[3])):
        S.box(at(ya, za, -0.004), at(yb, zb, 0.0185), paint * 0.92, wear=0.85)
    for ya in (slot[0] - 0.020, slot[1] + 0.020):
        for za in (slot[2] - 0.020, slot[3] + 0.020):
            S.stud(at(ya, za, 0.0185), n, 0.008, paint * 0.9)
    for k in (-1, 0, 1):
        yy = y + k * 0.105
        bow = 0.006 * local.normal()
        S.tube(catmull([(X(-0.008), yy, slot[2] - 0.01), (X(-0.008 - abs(bow)), yy + bow, EYE_Z), (X(-0.008), yy, slot[3] + 0.01)], 16),
               0.0078, V(0.050, 0.042, 0.030), wear=0.62)
    for z in (slot[2] - 0.052, slot[3] + 0.052):
        S.box(at(0.03, z - 0.006, 0.0), at(DOOR_W - 0.05, z + 0.006, 0.022), paint * 0.7, m=0.004)
    shove = 0.02 + 0.05 * local.random()
    S.box(at(slot[1] + 0.042 + shove, slot[2] - 0.044, 0.006), at(min(slot[1] + 0.21 + shove, DOOR_W - 0.02), slot[3] + 0.044, 0.0125), paint * 0.8)
    # food hatch: a flap on two knuckles with a turn-button, sprung open a finger's width on some
    gap = 0.004 if number % 3 else 0.022
    for ya, yb, za, zb in ((hatch[0] - 0.022, hatch[1] + 0.022, hatch[2] - 0.022, hatch[2]), (hatch[0] - 0.022, hatch[1] + 0.022, hatch[3], hatch[3] + 0.022),
                           (hatch[0] - 0.022, hatch[0], hatch[2], hatch[3]), (hatch[1], hatch[1] + 0.022, hatch[2], hatch[3])):
        S.box(at(ya, za, -0.002), at(yb, zb, 0.009), paint * 0.9)
    S.box(at(hatch[0] + 0.004, hatch[2] + 0.004, gap), at(hatch[1] - 0.004, hatch[3] - 0.004, gap + 0.006), paint * 0.95, wear=0.8)
    for ya in (hatch[0] + 0.07, hatch[1] - 0.07):
        S.tube(np.array([at(ya - 0.025, hatch[2] - 0.002, 0.012), at(ya + 0.025, hatch[2] - 0.002, 0.012)]), 0.0085, paint * 0.7, wear=0.4)
    S.box(at(DOOR_W / 2 - 0.012, hatch[3] - 0.045, gap + 0.006), at(DOOR_W / 2 + 0.012, hatch[3] + 0.018, gap + 0.012), paint * 0.6, wear=0.9)
    # strap hinges with their knuckles
    for zz in (0.55, 1.50):
        for a, b in ((-0.105, -0.038), (-0.034, 0.034), (0.038, 0.105)):
            S.tube(np.array([(X(-0.022), y1 - 0.004, zz + a), (X(-0.022), y1 - 0.004, zz + b)]), 0.0205, paint * 0.62, wear=0.30, sides=18)
        S.box(at(DOOR_W - 0.30, zz - 0.030, 0.0), at(DOOR_W - 0.012, zz + 0.030, 0.011), paint * 0.72)
        for q in (0.27, 0.19, 0.11, 0.05):
            S.stud(at(DOOR_W - q, zz + 0.010 * (-1) ** int(q * 100), 0.011), n, 0.009, paint * 0.7)
    # draw bolt, its keeper on the frame, padlock; pull handle worn to the steel; lock box
    zb = 0.935
    S.box(at(-0.055, zb - 0.032, 0.0), at(0.33, zb + 0.032, 0.008), paint * 0.6)
    S.tube(np.array([at(-0.060, zb, 0.026), at(0.255, zb, 0.026)]), 0.0125, V(0.055, 0.046, 0.034), wear=0.80, sides=18)
    for a in (0.03, 0.16, 0.24):
        S.box(at(a - 0.016, zb - 0.028, 0.004), at(a + 0.016, zb + 0.028, 0.0415), paint * 0.62, m=0.006)
    S.box(at(-0.066, zb - 0.036, 0.024), at(-0.022, zb + 0.036, 0.044), paint * 0.5)
    S.tube(catmull([at(0.205, zb, 0.030), at(0.207, zb - 0.012, 0.055), at(0.207, zb - 0.065, 0.058)], 14), 0.0065, V(0.055, 0.046, 0.034), wear=0.9)
    lock = at(0.118, zb - 0.075, 0.020)
    S.box(lock - V(0.011, 0.024, 0.028), lock + V(0.011, 0.024, 0.028), V(0.075, 0.062, 0.040), wear=0.7, m=0.006)
    t_ = np.linspace(0, math.pi, 16)
    S.tube(np.stack([np.full(16, lock[0]), lock[1] + 0.015 * np.cos(t_), lock[2] + 0.026 + 0.026 * np.sin(t_)], axis=1), 0.0042, V(0.09, 0.08, 0.06), wear=0.8)
    S.tube(catmull([at(0.085, 1.02, 0.0), at(0.085, 1.035, 0.052), at(0.085, 1.10, 0.060), at(0.085, 1.165, 0.052), at(0.085, 1.18, 0.0)], 26),
           0.0115, V(0.050, 0.042, 0.032), wear=0.95, sides=16)

    runs = [(local.uniform(slot[0] - 0.02, slot[1] + 0.02), local.uniform(0.014, 0.075), local.uniform(0.45, 0.88)) for _ in range(5)]

    def weep(p):
        a, b = p[:, 1] - y0, p[:, 2]
        a = a + (geo.noise(np.stack([0 * b + number, b], axis=-1), 2.3, 57) - 0.5) * 0.07
        run = 0.0
        for at_, wide, much in runs:
            run = np.maximum(run, much * np.exp(-np.abs((a - at_) / wide) ** 1.5))
        run = run * smoothstep(slot[2] + 0.03, slot[2] - 0.03, b) * smoothstep(-0.25, 1.25, b)
        for z in (0.55, 1.50):
            run = np.maximum(run, 0.60 * np.exp(-((a - DOOR_W + 0.05) / 0.09) ** 2) * smoothstep(z, z - 0.04, b) * smoothstep(z - 0.62, z, b))
        return run

    def rub(p):
        a, b = p[:, 1] - y0, p[:, 2]
        return 0.62 * np.exp(-((a - 0.11) / 0.10) ** 2 - ((b - 1.04) / 0.22) ** 2) + 0.42 * np.exp(-((b - RUB_Z) / 0.10) ** 2)

    S.object('corridor_door%d' % number, root, weep, rub, local=False)
    claws = Builder()
    fine, long = clawed(local, slot, (DOOR_W, DOOR_H))
    clear = lambda st: ~((np.abs(st[:, 0] - DOOR_W / 2) < 0.20) & (np.abs(st[:, 1] - 0.645) < 0.10)).any()
    ruin.score(claws, local, [s for s in fine if clear(s)], surface, width=0.0022, under=(0.080, 0.064, 0.048), burr=(0.300, 0.265, 0.200), deep=0.0012)
    ruin.score(claws, local, [s for s in long if clear(s)], surface, width=0.0080, under=(0.030, 0.013, 0.006), burr=(0.330, 0.285, 0.205), deep=0.0022)
    claws.object('corridor_door%d_claws' % number, ruin.rubbish('scored', 0.55), root)
    lettering(root, 'door_number%d' % number, str(number), 0.15, (X(-0.004), y, 2.005), (0, -side, 0), (0.24, 0.21, 0.135), max_width=0.4)
    dark = Builder()                                  # the room behind it, as far as anyone can see in
    lo, hi = V(min(X(0.045), X(0.40)), y - 0.42, EYE_Z - 0.38), V(max(X(0.045), X(0.40)), y + 0.42, EYE_Z + 0.34)
    v, q = geo.box((lo + hi) / 2, hi - lo)
    toward = [f for f in q if np.dot(v[f].mean(0) - (lo + hi) / 2, n) < 0.1]
    dark.add(v, np.array(toward), color=(0.006, 0.006, 0.005))
    dark.object('slot_dark%d' % number, mats.vcol('void', 1.0, 10.0, 0.001), root, smooth=False)
    _eyes(root, index, side, y)
    return root


def set_eyes(root, t, eye=None):
    """Show, blink and aim the eyes under `root` for film time t; `eye` is the camera position."""
    for ob in root.children_recursive:
        if ob.get('kind') != 'eyes':
            continue
        n, side, y = ob['index'], ob['side'], ob['y']
        out = t >= shots.T['typing_start'] + (n % 5) * 0.22
        blink = (t * 0.37 + n * 0.29) % 1.0 < 0.045
        there = bool(ob['always'] or out)
        shift = 0.0 if eye is None else max(-0.03, min(0.03, (eye[1] - y) * 0.03))
        sway = 0.004 * math.sin(t * 1.7 + n * 2.1)
        ob.location = (side * (HALF + EYE_DEEP), y + shift + sway, EYE_Z + 0.003 * math.sin(t * 1.1 + n))
        for part in ob.children:
            ball = part.get('kind') == 'ball'
            _hide(part, not there or (ball and blink))
            if ball and there:
                aim = V(-side, 0.0, 0.0)
                if eye is not None:
                    aim = norm(V(*eye) - (V(*ob.location) + V(0.0, part['k'] * EYE_GAP, 0.0)))
                    # never let the pupil slide round the back of the eye
                    aim = norm(V(-side * max(-side * aim[0], 0.62), aim[1], aim[2]))
                part.rotation_euler = (0.0, math.asin(max(-1.0, min(1.0, -aim[2]))), math.atan2(aim[1], aim[0]))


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


def _slashed(pad, parent, rng, slot):
    """What the last one did to the inside: three claws at a time through the canvas. Each cut gapes in the middle:
    frayed pale lips curling out, a dark hollow, horsehair swelling from it, a few threads still holding across."""
    C, H = Builder(), Builder()
    mid = (slot[0] + slot[1]) / 2
    # top of the pull (along the door, up), its length, its lean, how far the widest cut gapes
    sets = ((mid - 0.17, slot[2] - 0.12, 0.62, -0.16, 0.040), (mid + 0.15, slot[2] - 0.07, 0.44, 0.12, 0.030),
            (mid - 0.04, 0.66, 0.36, 0.22, 0.034), (mid + 0.30, 0.86, 0.40, -0.10, 0.024), (mid - 0.32, 1.92, 0.34, 0.08, 0.020))
    across = np.array((-1.0, -0.86, -0.70, -0.52, -0.25, 0.0, 0.25, 0.52, 0.70, 0.86, 1.0))
    lift = np.array((0.0004, 0.0046, 0.0066, 0.0034, 0.0009, 0.0006, 0.0009, 0.0034, 0.0066, 0.0046, 0.0004))
    lip = np.array((0.55, 0.90, 1.0, 0.45, 0.0, 0.0, 0.0, 0.45, 1.0, 0.90, 0.55))[None, :, None]
    canvas, hollow, hair = V(0.285, 0.250, 0.170), V(0.0110, 0.0075, 0.0045), V(0.115, 0.078, 0.040)
    for a, b, l, lean, gape in sets:
        cuts = ruin.gouges(rng, (a, b), l, slope=lean, gap=0.058)
        for which, q in enumerate(cuts):
            q = q[(q[:, 0] > 0.07) & (q[:, 0] < pad.size[0] - 0.07) & (q[:, 1] > 0.08)]
            if len(q) < 5:
                continue
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
            m = max(int(s[-1] / 0.0045), 12)
            at = np.linspace(0, s[-1], m)
            k = int(rng.integers(1, 9999))
            uv = np.stack([np.interp(at, s, q[:, 0]), np.interp(at, s, q[:, 1])], axis=1)
            uv = uv + (np.stack([geo.noise(uv, 14.0, k), geo.noise(uv, 14.0, k + 1)], axis=1) - 0.5) * 0.016
            d = norm(np.gradient(uv, axis=0))
            aside = np.stack([-d[:, 1], d[:, 0]], axis=1)
            f = at / s[-1]
            w = 0.5 * gape * (1.0, 0.72, 0.5)[which % 3] * np.sin(math.pi * np.clip(f, 0.004, 0.996) ** 0.72) ** 0.8
            w = np.maximum(w * (0.55 + 0.9 * geo.noise(uv, 11.0, k + 2)), 0.0016)
            rag = geo.noise(np.stack([at[:, None] + 0 * across, 0 * at[:, None] + across * 2.7], axis=-1), 210.0, k + 3)
            off = across * (1 + 0.42 * (rag - 0.5))
            here, nr = pad.surface((uv[:, None] + aside[:, None] * (w[:, None] * off)[..., None]).reshape(-1, 2))
            up = lift * (0.25 + 1.5 * rag) * np.clip(w / 0.007, 0.25, 1.5)[:, None]
            col = hollow * (1 - lip) + canvas * lip * (0.45 + 0.9 * rag[..., None])
            C.add(here + nr * up.reshape(-1, 1), geo.grid_faces(m, len(across)), color=np.clip(col, 0.004, 1).reshape(-1, 3))
            many = rng.poisson(270.0 * w[3:m - 3])           # hair wherever it gapes, thickest where it is widest
            root = np.repeat(np.arange(3, m - 3), many)
            if len(root):
                P, N = pad.surface(uv[root] + aside[root] * (w[root] * rng.uniform(-0.62, 0.62, len(root)))[:, None])
                for i, p, n in zip(root, P, N):
                    along = norm(n * rng.uniform(0.15, 0.9) + rng.normal(0, 0.8, 3))
                    r = rng.uniform(0.010, 0.030) * (0.5 + 45 * w[i])
                    path = catmull([p + n * 0.0008, p + n * 0.004 + along * r * 0.55,
                                    p + n * 0.002 + along * r + rng.normal(0, 0.007, 3) - V(0, 0, 0.35 * r)], 6)
                    v, fc, t = geo.tube(path, rng.uniform(0.0004, 0.0009), 4, up=(0.3, 0.2, 0.9))
                    H.add(v, fc, t, color=hair * rng.uniform(0.3, 1.6))
            for _ in range(rng.integers(3, 8)):              # threads of the weave
                i = int(rng.integers(3, m - 3))
                j = int(np.clip(i + rng.integers(-3, 4), 0, m - 1))
                (p0, p1), (n0, n1) = pad.surface(np.stack([uv[i] - aside[i] * w[i] * 0.8, uv[j] + aside[j] * w[j] * (0.8 if rng.random() < 0.6 else 0.1)]))
                path = catmull([p0 + n0 * 0.005, (p0 + p1) / 2 + n0 * rng.uniform(0.004, 0.009) - V(0, 0, rng.uniform(0, 0.008)), p1 + n1 * 0.005], 8)
                v, fc, t = geo.tube(path, 0.00065, 4, up=(0.3, 0.2, 0.9))
                H.add(v, fc, t, color=canvas * rng.uniform(0.6, 1.1))
    C.object('celldoor_slashes', ruin.rubbish('slit', 0.9), parent)
    H.object('celldoor_horsehair', ruin.rubbish('hair', 0.6), parent)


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
    paint = V(0.043, 0.060, 0.049)
    iron = V(0.052, 0.043, 0.031)
    # the slot and its bars are shots.SLOT: the camera passes between them
    SL = shots.SLOT
    su0, su1, sv0, sv1 = half + SL['x0'], half + SL['x1'], SL['z0'], SL['z1']
    front = V(0, -1, 0)                                           # outward face, local
    FACE = -0.038
    size, foot = (w - 0.012, top - 0.020), 0.012
    slot = (su0 - 0.006, su1 - 0.006, sv0 - foot, sv1 - foot)      # on the sheet
    relief = dented(rng, size, 13, 820)
    S = Steel()

    def wear(a, b):
        p = np.stack([a, b], axis=-1)
        k = 0.60 * np.exp(-((a - size[0] + 0.10) / 0.07) ** 2 - ((b - 1.0) / 0.24) ** 2)
        k = np.maximum(k, 0.60 * smoothstep(0.36, 0.05, b) * (0.4 + geo.noise(p, 8.0, 43)))
        dx = np.maximum(np.maximum(slot[0] - a, a - slot[1]), 0)
        dz = np.maximum(np.maximum(slot[2] - b, b - slot[3]), 0)
        return np.maximum(k, 0.72 * np.exp(-(np.hypot(dx, dz * 0.7) / 0.080) ** 2))

    S.plate((0.006, FACE, foot), (1, 0, 0), (0, 0, 1), front, size, relief, paint, wear, hole=slot, thick=0.070)
    at = lambda x, z, d=0.0: V(x, FACE - d, z)
    for z in (0.25, 1.15, 1.98):
        S.box(at(0.026, z - 0.046, -0.004), at(w - 0.026, z + 0.046, 0.0165), paint * 0.86)
        for x in np.linspace(0.07, w - 0.07, 12):
            if rng.random() < 0.95:
                S.stud(at(x + rng.normal(0, 0.002), z, 0.0165), front, 0.0125, paint * 0.85)
    for x in (0.036, w - 0.036):
        for z in np.linspace(0.10, top - 0.10, 14):
            S.stud(at(x, z, 0.0), front, 0.0095, paint * 0.9)
    for xa, xb, za, zb in ((su0 - 0.048, su1 + 0.048, sv0 - 0.048, sv0), (su0 - 0.048, su1 + 0.048, sv1, sv1 + 0.048),
                           (su0 - 0.048, su0, sv0, sv1), (su1, su1 + 0.048, sv0, sv1)):
        S.box(at(xa, za, -0.004), at(xb, zb, 0.021), paint * 0.92, wear=0.85)
    for x in (su0 - 0.024, su1 + 0.024):
        for z in (sv0 - 0.024, sv1 + 0.024):
            S.stud(at(x, z, 0.021), front, 0.011, paint * 0.9)
    for bar in SL['bars']:
        x = half + bar
        S.tube(np.array([(x, -0.020, sv0 - 0.01), (x, -0.020, (sv0 + sv1) / 2), (x, -0.020, sv1 + 0.01)]), SL['bar_radius'], iron, wear=0.70, sides=20)
    for z in (0.45, 1.80):
        for za, zb in ((-0.120, -0.044), (-0.040, 0.040), (0.044, 0.120)):
            S.tube(np.array([(0.0, -0.050, z + za), (0.0, -0.050, z + zb)]), 0.026, paint * 0.6, wear=0.35, sides=20)
        S.box(at(0.0, z - 0.040, 0.002), at(0.40, z + 0.040, 0.017), paint * 0.70)
        for x in (0.06, 0.15, 0.25, 0.35):
            S.stud(at(x, z + 0.012 * (-1) ** int(x * 100), 0.017), front, 0.0115, paint * 0.7)
    # lock box with its pull ring, and two draw bolts shot into the jamb
    S.box(at(w - 0.225, 0.775, 0.0), at(w - 0.045, 1.005, 0.034), paint * 0.55, m=0.014)
    for x, z in ((w - 0.21, 0.79), (w - 0.06, 0.79), (w - 0.21, 0.99), (w - 0.06, 0.99)):
        S.stud(at(x, z, 0.034), front, 0.007, paint * 0.55)
    t_ = np.linspace(0, geo.TAU, 41)
    S.tube(np.stack([w - 0.135 + 0.047 * np.cos(t_), FACE - 0.044 - 0.004 * np.sin(t_), 0.858 + 0.047 * np.sin(t_)], axis=1), 0.0078, iron, wear=0.95)
    S.box(at(w - 0.150, 0.892, 0.034), at(w - 0.120, 0.922, 0.050), paint * 0.5)
    for z in (0.60, 1.90):
        S.box(at(w - 0.36, z - 0.034, 0.0), at(w - 0.030, z + 0.034, 0.007), paint * 0.6)
        S.tube(np.array([at(w - 0.34, z, 0.026), at(w - 0.004, z, 0.026)]), 0.0135, iron, wear=0.85, sides=18)
        for x in (w - 0.30, w - 0.19, w - 0.07):
            S.box(at(x - 0.017, z - 0.030, 0.003), at(x + 0.017, z + 0.030, 0.043), paint * 0.6, m=0.006)
        S.tube(catmull([at(w - 0.245, z, 0.030), at(w - 0.245, z - 0.014, 0.058), at(w - 0.245, z - 0.070, 0.061)], 14), 0.0070, iron, wear=0.95)
    S.box(at(half - 0.14, 1.70, 0.0), at(half + 0.14, 1.89, 0.010), V(0.008, 0.008, 0.007), wear=0.3)

    def weep(p):
        x, z = p[:, 0], p[:, 2]
        x = x + (geo.noise(np.stack([0 * z + 3.3, z], axis=-1), 2.3, 57) - 0.5) * 0.07
        run = 0.80 * np.exp(-np.abs((x - su0 + 0.015) / 0.060) ** 1.5)
        for at_, wide, much in ((half - 0.07, 0.022, 0.62), (half + 0.06, 0.055, 0.55), (su1 - 0.01, 0.024, 0.85)):
            run = np.maximum(run, much * np.exp(-np.abs((x - at_) / wide) ** 1.5))
        run = run * smoothstep(sv0 + 0.02, sv0 - 0.04, z) * smoothstep(-0.35, 1.05, z)
        for q in (0.45, 1.80):
            run = np.maximum(run, 0.65 * np.exp(-((x - 0.03) / 0.10) ** 2) * smoothstep(q, q - 0.04, z) * smoothstep(q - 0.6, q, z))
        for q in (0.60, 1.90):
            run = np.maximum(run, 0.60 * np.exp(-((x - w + 0.18) / 0.12) ** 2) * smoothstep(q, q - 0.05, z) * smoothstep(q - 0.5, q, z))
        return run * (p[:, 1] < 0.0)

    def rub(p):
        x, z = p[:, 0], p[:, 2]
        return 0.65 * np.exp(-((x - w + 0.13) / 0.13) ** 2 - ((z - 0.95) / 0.26) ** 2) + 0.45 * np.exp(-((z - RUB_Z) / 0.10) ** 2)

    S.object('celldoor_iron', hinge, weep, rub)

    def surface(uv):
        d = relief(uv[:, 0], uv[:, 1])
        return np.stack([0.006 + uv[:, 0], FACE - d, foot + uv[:, 1]], axis=1), np.tile(front, (len(uv), 1))

    claws = Builder()
    fine, long = clawed(rng, slot, size)
    ruin.score(claws, rng, fine, surface, width=0.0022, under=(0.080, 0.064, 0.048), burr=(0.300, 0.265, 0.200), deep=0.0012)
    ruin.score(claws, rng, long, surface, width=0.0085, under=(0.030, 0.013, 0.006), burr=(0.330, 0.285, 0.205), deep=0.0022)
    claws.object('celldoor_claws', ruin.rubbish('scored', 0.55), hinge)
    plate = lettering(hinge, 'celldoor_number', '18', 0.15, (half, FACE - 0.011, 1.795), (1, 0, 0), (0.50, 0.43, 0.27))
    plate.data.materials[0] = mats.brass()

    # padded inside face, the same tufted canvas as the walls it belongs to
    pad = Wall('door_pad', (w - 0.03, 0.032, 0.03), (-1, 0, 0), (0, 0, 1), (w - 0.06, top - 0.06), depth=0.032,
               cell=(0.30, 0.40), seed=600, seams=0,
               holes=((w - 0.03 - su1 - 0.02, w - 0.03 - su0 + 0.02, sv0 - 0.05, sv1 - 0.01),))
    pad.build(res, hinge, tint=(0.26, 0.23, 0.15), mat=mats.canvas())
    B = Builder()
    pad.buttons(B, rng)
    B.object('celldoor_buttons', mats.leather(), hinge)
    _slashed(pad, hinge, rng, (w - 0.03 - su1, w - 0.03 - su0, sv0 - 0.03, sv1 - 0.03))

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
    S.object('celldoor_shutter_plate', ruin.coated(local=True), shutter, smooth=False)
    hw.emit('celldoor_hw', hinge)
    set_cell_door(root, angle=0.0)
    return root
