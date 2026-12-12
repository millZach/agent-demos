"""The bicycle off the drawing, made real: svg/final/src/bike.js in metres, aged, wet and bendable.

Bike space: +X forward, +Y left (so the drive side faces -Y), +Z up, tyres on z = 0, origin midway
between the axles. `px(x, y, side)` takes the drawing's own bicycle coordinates.

    root = build_bike()
    set_bike(root, theta=..., roll=..., bend=0..1)   crank angle, extra wheel turn, fall damage
    anchor(root, 'grip_L'|'grip_R'|'saddle')         where a hand holds it, in world space
    rider_pose(theta)                                Pelican pose that sits on it

Every state is computed from the rest shape, so any frame renders alone.
"""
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

TEAL = V(0.006, 0.150, 0.170)
GOLD = V(0.78, 0.50, 0.12)
BLACK = V(0.010, 0.010, 0.012)
TAN = V(0.50, 0.28, 0.12)
BROWN = V(0.090, 0.030, 0.008)
SADDLE = V(0.17, 0.056, 0.018)


# ---------------------------------------------------------------- materials

@mats.cached
def bike_paint():
    t = mats.Tree('bike_paint')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 26.0, 5, 0.6), 0.3, 0.7, 0.72, 1.18))
    chip = t.math('MULTIPLY', t.ramp(t.noise(pos, 150.0, 4, 0.65), 0.56, 0.61),
                  t.ramp(t.noise(pos, 15.0, 4, 0.7), 0.47, 0.60))
    rust = t.mix(t.noise(pos, 300.0, 3), (0.025, 0.012, 0.006), (0.24, 0.080, 0.018))
    base = t.mix(chip, base, rust)
    grime = t.ramp(t.noise(pos, 9.0, 6, 0.7), 0.52, 0.72)
    base = t.mix(t.math('MULTIPLY', grime, 0.55), base, (0.035, 0.028, 0.016))
    p = t.principled(Base_Color=base, Roughness=t.ramp(chip, 0.0, 1.0, 0.17, 0.70, False),
                     Coat_Weight=t.ramp(chip, 0.0, 1.0, 0.8, 0.0, False), Coat_Roughness=0.025,
                     Normal=t.bump(chip, -0.0005, 1.0), Specular_IOR_Level=0.55)
    t.surface(p)
    return t.m


@mats.cached
def bike_metal(kind='chrome'):
    """Tarnished plating; 'chain' is the same steel mostly gone to rust."""
    t = mats.Tree('bike_' + kind)
    pos = t.attr('rest').outputs['Vector']
    lo, hi, tone = ((0.52, 0.64, (0.62, 0.63, 0.65)) if kind == 'chrome' else (0.44, 0.58, (0.22, 0.20, 0.18)))
    spot = t.ramp(t.noise(pos, 70.0, 7, 0.72), lo, hi)
    rust = t.mix(t.noise(pos, 260.0, 3), (0.030, 0.013, 0.006), (0.26, 0.090, 0.022))
    base = t.mix(spot, tone, rust)
    p = t.principled(Base_Color=base, Metallic=t.ramp(spot, 0.0, 1.0, 1.0, 0.15, False),
                     Roughness=t.math('ADD', t.ramp(t.noise(pos, 24.0, 5), 0.35, 0.65, 0.08, 0.30),
                                      t.math('MULTIPLY', spot, 0.45)),
                     Normal=t.bump(t.math('MULTIPLY', spot, t.noise(pos, 500.0, 3)), 0.0005, 0.8))
    t.surface(p)
    return t.m


@mats.cached
def bike_rubber():
    t = mats.Tree('bike_rubber')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 80.0, 5, 0.65), 0.3, 0.7, 0.68, 1.22))
    mud = t.ramp(t.noise(pos, 21.0, 6, 0.72), 0.54, 0.68)
    base = t.mix(t.math('MULTIPLY', mud, 0.75), base, (0.032, 0.022, 0.012))
    p = t.principled(Base_Color=base, Roughness=t.ramp(mud, 0.0, 1.0, 0.36, 0.7, False), Coat_Weight=0.45,
                     Coat_Roughness=0.05, Normal=t.bump(t.noise(pos, 650.0, 3), 0.0004, 0.8))
    t.surface(p)
    return t.m


@mats.cached
def bike_gilt():
    t = mats.Tree('bike_gilt')
    col = t.attr('col').outputs['Color']
    pos = t.attr('rest').outputs['Vector']
    worn = t.ramp(t.noise(pos, 120.0, 5, 0.7), 0.60, 0.68)
    base = t.mix(worn, col, (0.02, 0.055, 0.055))
    p = t.principled(Base_Color=base, Metallic=0.35, Roughness=0.24, Coat_Weight=0.6, Coat_Roughness=0.03)
    t.surface(p)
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

def _wheel_bend(v, bend):
    """Potato-chip buckle and a flat spot, in wheel space (axle at the origin)."""
    rho = np.hypot(v[:, 0], v[:, 2])
    th = np.arctan2(v[:, 0], v[:, 2])
    w = smoothstep(0.03, 0.22, rho)
    out = v.copy()
    out[:, 1] += bend * w * (0.028 * np.sin(2 * th + 0.7) + 0.006 * np.sin(3 * th))
    d = np.angle(np.exp(1j * (th - 2.35)))
    k = 1 - bend * w * 0.11 * np.exp(-(d / 0.34) ** 2)
    out[:, 0] *= k
    out[:, 2] *= k
    return out


def _fork_bend(v, bend):
    top, bottom = px(1255, 550)[2], FRONT[2]
    t = np.clip((top - v[:, 2]) / (top - bottom), 0, 1.15)
    out = v.copy()
    out[:, 0] -= 0.045 * bend * t ** 2
    return out


def _about(pivot, axis, angle):
    p = Vector(tuple(pivot))
    return Matrix.Translation(p) @ Matrix.Rotation(angle, 4, Vector(tuple(axis)).normalized()) @ Matrix.Translation(-p)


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
        return B.object('%s_%s_%s' % (self.name, group, tag), mat, self.g[group], smooth=smooth)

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
            rod(B, a, b, r, color=TEAL, sides=28)
            self.tubes.append((a, b, r))
        for s in (1, -1):
            rod(B, bb + V(0, 0.028 * s, 0), REAR + V(0, 0.060 * s, 0), 0.0088, 0.0060, color=TEAL)
            rod(B, px(809, 486, 0.015 * s), REAR + V(0, 0.060 * s, 0), 0.0068, 0.0055, color=TEAL)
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
        self.emit(badge, 'frame', mats.brass(), 'badge')
        # seat post and cable clips
        rod(C, px(805, 472), px(788, 414), 0.0098, color=V(0.5, 0.5, 0.5))
        rod(C, px(806.5, 477), px(803, 466), 0.0158, color=V(0.5, 0.5, 0.5))
        for x in (900, 1060, 1170):
            y = 484 - (x - 808) * 0.074
            rod(C, px(x - 3, y, -0.002), px(x + 3, y - 0.45, -0.002), 0.0135, color=V(0.5, 0.5, 0.5), steps=2)
        self.emit(B, 'frame', bike_paint(), 'tubes')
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
        v, q, t, _, _ = geo.loft(cen, np.tile(V(0, 0, 1), (n, 1)), np.tile(V(0, 1, 0), (n, 1)), half, h, h * 0.8,
                                 40, power=0.8)
        L = Builder().add(v, q, t, color=SADDLE)
        self.emit(L, 'saddle', mats.leather(), 'leather')
        B = Builder()
        for x, y, side in ((716, 410, 0.047), (727, 418, 0.056), (740, 420, 0.058), (868, 407, 0.0145)):
            for s in (1, -1):
                blob(B, px(x, y, side * s), (0.0042, 0.0026, 0.0042), nu=8, nv=12)
        self.emit(B, 'saddle', mats.brass(), 'rivets')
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
        self.emit(L, 'bars', mats.leather(), 'grips')
        # bell, drive side
        base = px(1252, 378, -0.062)
        B = Builder()
        prof = [(0.024, 0.0), (0.0235, 0.006), (0.021, 0.0125), (0.016, 0.018), (0.009, 0.0215), (0.0015, 0.023)]
        a = np.linspace(0, TAU, 49)[:-1]
        v = np.stack([np.stack([r * np.cos(a), r * np.sin(a), np.full(48, z)], axis=1) for r, z in prof])
        B.add(v.reshape(-1, 3) + base, geo.grid_faces(len(prof), 48, True))
        wire(B, np.stack([base + V(0.0242 * math.cos(k), 0.0242 * math.sin(k), 0.0008)
                          for k in np.linspace(0, TAU * 1.05, 30)]), 0.0017, 60, 8)
        blob(B, base + V(0, 0, 0.0255), (0.0042, 0.0042, 0.0035))
        rod(B, base + V(0, 0, -0.012), base + V(0, 0, 0.002), 0.008)
        wire(B, [base + V(-0.004, 0, -0.004), base + V(-0.030, -0.004, -0.002), base + V(-0.034, -0.008, 0.006)],
             0.0026, 16)
        self.emit(B, 'bars', mats.brass(), 'bell')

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
                        out[:, 0] -= 0.043 * bend * np.clip((hi - v[:, 2]) / (hi - lo), 0, 1)
                        return out
                    self.bendable.append((ob, B_.arrays()[0], follow))

    # ------------------------------------------------------------ wheels

    def _wheel(self, key):
        Rm, a, b = R - 0.0136, 0.0136, 0.0128
        nth, nph = 480, 32
        th = np.linspace(0, TAU, nth, endpoint=False)
        ph = np.linspace(0, TAU, nph, endpoint=False)
        T, F = np.meshgrid(th, ph, indexing='ij')
        tread = np.cos(F) > 0.56
        rad = Rm + a * np.cos(F) - tread * 0.0007 * (np.sin(T * 120 + 3 * np.abs(np.sin(F))) > 0.55)
        v = np.stack([rad * np.sin(T), b * np.sin(F), rad * np.cos(T)], axis=-1).reshape(-1, 3)
        col = np.where(tread[..., None], BLACK, TAN * (0.85 + 0.3 * geo.noise(
            np.stack([T * 6, F * 3, T * 0], axis=-1), 1.0, 91))[..., None])
        col = np.where((np.cos(F) < -0.55)[..., None], BLACK * 2.0, col)
        col = np.where((np.abs(np.cos(F) - 0.50) < 0.07)[..., None], BLACK * 3.0, col)
        quads = geo.grid_faces(nth + 1, nph, True)
        quads = quads % (nth * nph)
        tyre = Builder().add(v, quads, color=col.reshape(-1, 3))
        # lettering on both sidewalls
        for text, start in (('NULL ISLAND', -math.pi / 2), ('PELAGIA', math.pi / 2)):
            tv, tri = geo.text_mesh(text, 0.0135, max_edge=0.0028)
            for s in (-1, 1):
                r = Rm - 0.0014 + tv[:, 1]
                ang = start + (-s) * tv[:, 0] / (Rm - 0.0014)
                y = s * (b * np.sqrt(np.clip(1 - ((r - Rm) / a) ** 2, 0.05, 1)) + 0.0005)
                tyre.add(np.stack([r * np.sin(ang), y, r * np.cos(ang)], axis=1), tris=tri, color=BROWN)
        parts = [(tyre, bike_rubber(), 'tyre')]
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
        gone = (4, 5, 13) if key == 'front' else ()
        for i in range(36):
            an = i / 36 * TAU
            s = 1 if i % 2 else -1
            hubang = an + (1.12 if i % 4 < 2 else -1.12)
            p0 = V(0.0225 * math.sin(hubang), 0.030 * s, 0.0225 * math.cos(hubang))
            p1 = V(0.2268 * math.sin(an), 0.0028 * s, 0.2268 * math.cos(an))
            rod(whole if i in gone else spokes, p0, p1, 0.00115, sides=6, steps=12)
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
        parts += [(spokes, bike_metal('chrome'), 'spokes'), (nips, mats.brass(), 'nipples')]
        if whole.n:
            parts += [(whole, bike_metal('chrome'), 'whole'), (broken, bike_metal('chrome'), 'broken')]
        for B, mat, tag in parts:
            ob = self.emit(B, key, mat, tag)
            if key == 'front':
                self.bendable.append((ob, B.arrays()[0], _wheel_bend))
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

    def _cables(self):
        self.cable_obs = []
        front, rear = self._cable_paths(Matrix())
        for i, pts in enumerate((front, rear)):
            B = Builder()
            wire(B, pts, 0.0029, 120, 10, color=BLACK * 1.5)
            ob = self.emit(B, 'frame', bike_rubber(), 'cable%d' % i)
            self.cable_obs.append(ob)

    def _beads(self):
        rng = self.rng
        B = Builder()
        up = V(0, 0, 1)
        runs = list(self.tubes) + [(px(718, 394), px(884, 400), 0.0), (px(1130, 400, -0.208), px(1180, 392, -0.207), 0.012)]
        for a, b, r in runs:
            d = norm(b - a)
            n = norm(up - d * np.dot(up, d))
            s = np.cross(d, n)
            for _ in range(int(np.linalg.norm(b - a) * 230)):
                ang = rng.normal(0, 0.85)
                size = 0.0006 + 0.0019 * rng.random() ** 3
                out = n * math.cos(ang) + s * math.sin(ang)
                at = a + (b - a) * rng.random() + out * (r + size * 0.25)
                blob(B, at, (size, size, size * 0.75), nu=6, nv=9)
        for a, b, r in self.tubes[1:4]:                         # drops about to fall from the undersides
            for u in rng.uniform(0.15, 0.85, 3):
                at = a + (b - a) * u - V(0, 0, r + 0.004)
                blob(B, at, (0.0026, 0.0026, 0.0045))
                blob(B, at + V(0, 0, 0.004), (0.0009, 0.0009, 0.0034), nu=8, nv=10)
        self.emit(B, 'frame', mats.droplet(), 'rain')

    # ------------------------------------------------------------ state

    def set(self, theta=THETA0, roll=0.0, bend=0.0):
        """theta: crank angle (rad, pedalling forward is +). roll: extra wheel angle from being wheeled
        (distance / R). bend: 0 as drawn .. 1 after the fall."""
        g = self.g
        wheel = GEARING * (theta - THETA0) + roll
        g['rear'].rotation_euler = (0, wheel, 0)
        g['front'].rotation_euler = (0, wheel, 0)
        g['front'].location = tuple(FRONT - V(0.045 * bend, 0, 0))
        g['cog'].rotation_euler = (0, GEARING * (theta - THETA0), 0)
        # when the flat spot rolls underneath, the front end drops onto it
        rim = np.linspace(0, TAU, 360, endpoint=False)
        r = R * (1 - bend * 0.11 * np.exp(-(np.angle(np.exp(1j * (rim - 2.35))) / 0.34) ** 2))
        drop = max(0.0, R - float(np.max(-r * np.cos(rim + wheel))))
        g['lurch'].matrix_basis = _about(REAR, (0, 1, 0), math.atan2(drop, FRONT[0] - REAR[0]))
        g['crank'].rotation_euler = (0, theta, 0)
        for key, a, tilt_at, lean in (('pedal_r', theta, theta, 0.45 * bend),
                                      ('pedal_l', theta + math.pi, theta + math.pi, 0.0)):
            s = -1 if key == 'pedal_r' else 1
            g[key].location = tuple(BB + V(CRANK * math.cos(a), 0.066 * s, -CRANK * math.sin(a)))
            g[key].rotation_euler = (lean, 0.13 * math.sin(tilt_at + 2.4) + 0.03 + 0.2 * lean, 0)
        head = norm(self.HEAD_TOP - self.HEAD_BOT)
        g['steer'].matrix_basis = _about(self.HEAD_BOT, head, 0.11 * bend)
        bars = _about(px(1250, 404), (0, 0, 1), 0.30 * bend) @ _about(px(1250, 404), (1, 0, 0), 0.15 * bend)
        g['bars'].matrix_basis = bars
        g['saddle'].matrix_basis = _about(px(797, 445), px(788, 416) - px(805, 472), 0.30 * bend)
        for ob, rest, fn in self.bendable:
            geo.set_verts(ob, fn(rest, bend))
        broke = bend > 0.35
        self.whole.hide_render = self.whole.hide_viewport = broke
        self.broken.hide_render = self.broken.hide_viewport = not broke
        p = CHAIN['p']
        off = (theta * CHAIN['r1']) % (2 * p)
        for i, ob in enumerate(self.links):
            a, sag_a = chain_at(i * p + off)
            b, sag_b = chain_at(i * p + off + p)
            wa = px(a[0], a[1]) + V(0, CHAIN_Y - 0.010 * bend * sag_a, -0.045 * bend * sag_a)
            wb = px(b[0], b[1]) + V(0, CHAIN_Y - 0.010 * bend * sag_b, -0.045 * bend * sag_b)
            d = wb - wa
            ob.location = tuple(wa)
            ob.rotation_euler = (0, math.atan2(-d[2], d[0]), math.atan2(d[1], math.hypot(d[0], d[2])))
        steer_bars = g['steer'].matrix_basis @ bars
        for ob, pts in zip(self.cable_obs, self._cable_paths(steer_bars)):
            B = Builder()
            wire(B, pts, 0.0029, 120, 10)
            geo.set_verts(ob, B.arrays()[0])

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
