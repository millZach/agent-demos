"""The cartoon's bicycle: the drawing's teal roadster as an animated feature would build it. Same bike space, axles,
crank, saddle, grips and chain line as assets/bike.py, every tube a little fatter, so the real one fits inside it.

    b = ToonBike(name, parent, seed)
    b.set(crank, wheel)          radians since the film's first frame (ride.crank, ride.wheel)
    b.obs                        every mesh object

Also here, because the bird shares them: the cartoon's material helpers (wetness, polish).
"""
import math

import bpy
import numpy as np

from . import geo, mats
from .bike import (BB, CHAIN, CHAIN_Y, CRANK, FRONT, GEARING, R, REAR, S, THETA0, around, blob, chain_at, px, revolve,
                   ring_plate, rod, toothed, wire)
from .geo import TAU, Builder, V, catmull, norm

TEAL = V(0.004, 0.205, 0.195)
TEAL_DARK = V(0.002, 0.095, 0.100)
CREAM = V(0.80, 0.63, 0.40)
IVORY = V(0.86, 0.76, 0.56)
TREAD = V(0.018, 0.018, 0.026)
GOLD = V(0.86, 0.52, 0.12)
SADDLE = V(0.30, 0.085, 0.022)
STEEL = V(0.76, 0.78, 0.82)
BELLS = (V(0.95, 0.62, 0.16), V(0.80, 0.05, 0.035), V(0.10, 0.30, 0.72))


# ---------------------------------------------------------------- materials

def wet_of(t):
    """0 dry .. 1 rained on: the object's own 'wet' property (set_toon writes it)."""
    return t.n('Attribute', {'attribute_name': 'wet', 'attribute_type': 'OBJECT'}).outputs['Fac']


def lerp_node(t, k, a, b):
    """a + (b - a) k for floats or sockets."""
    return t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', 1.0, k), a), t.math('MULTIPLY', k, b))


def drops(t, pos, scale=210.0):
    """Height of standing raindrops, for a coat's normal."""
    small = t.ramp(t.voronoi(pos, scale), 0.10, 0.34, 1.0, 0.0)
    big = t.ramp(t.voronoi(pos, scale * 0.38), 0.05, 0.26, 1.0, 0.0)
    here = t.ramp(t.noise(pos, 24.0, 2), 0.42, 0.55)
    return t.math('MAXIMUM', t.math('MULTIPLY', small, here), big)


def polished(name, metallic, rough, coat, coat_rough=0.03, bump_scale=0.0, bump=0.0, sss=0.0, radius=(1.0, 0.35, 0.12),
             spread=0.012, vary=0.10, spec=0.5, sheen=0.0):
    """The cartoon's usual finish: colour from the vertices, barely mottled, under a clean coat; rain beads on it."""
    t = mats.Tree(name)
    pos = t.attr('rest').outputs['Vector']
    wet = wet_of(t)
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(pos, 34.0, 4, 0.6), 0.3, 0.7, 1 - vary, 1 + vary))
    r = t.math('MULTIPLY', rough, t.ramp(t.noise(pos, 60.0, 4, 0.6), 0.3, 0.7, 0.82, 1.2))
    normal = t.bump(t.noise(pos, bump_scale, 3, 0.6), bump, 0.7) if bump else None
    bead = t.bump(t.math('MULTIPLY', drops(t, pos), wet), 0.0010, 0.9, normal)
    kw = dict(Base_Color=col, Metallic=metallic, Roughness=lerp_node(t, wet, r, t.math('MULTIPLY', r, 0.62)),
              Coat_Weight=lerp_node(t, wet, coat, 1.0), Coat_Roughness=coat_rough, Coat_Normal=bead, Specular_IOR_Level=spec)
    if normal is not None:
        kw['Normal'] = normal
    if sss:
        kw.update(Subsurface_Weight=sss, Subsurface_Radius=radius, Subsurface_Scale=spread)
    if sheen:
        kw.update(Sheen_Weight=sheen, Sheen_Roughness=0.4)
    t.surface(t.principled(**kw))
    return t.m


@mats.cached
def paint():
    return polished('toon_paint', 0.22, 0.30, 1.0, 0.018, 900.0, 0.00006, vary=0.05)


@mats.cached
def chrome():
    return polished('toon_chrome', 1.0, 0.13, 0.0, vary=0.03)


@mats.cached
def steel():
    return polished('toon_steel', 1.0, 0.26, 0.0, vary=0.08)


@mats.cached
def brass():
    return polished('toon_brass', 1.0, 0.15, 0.35, vary=0.06)


@mats.cached
def gilt():
    return polished('toon_gilt', 0.55, 0.26, 0.8, vary=0.05)


@mats.cached
def rubber():
    return polished('toon_rubber', 0.0, 0.46, 0.10, 0.25, 420.0, 0.00022, sss=0.10, spread=0.004, vary=0.07)


@mats.cached
def hide():
    t = mats.Tree('toon_leather')
    pos = t.attr('rest').outputs['Vector']
    wet = wet_of(t)
    warp = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 90.0), (0.006, 0.006, 0.006)))
    grain = t.ramp(t.voronoi(warp, 420.0, 'DISTANCE_TO_EDGE'), 0.0, 0.25)
    col = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(pos, 26.0, 5, 0.6), 0.3, 0.72, 0.72, 1.34))
    col = t.vmath('MULTIPLY', col, t.ramp(grain, 0.0, 1.0, 0.72, 1.0, False))
    n = t.bump(grain, 0.00045, 0.8)
    t.surface(t.principled(Base_Color=col, Roughness=lerp_node(t, wet, t.ramp(t.noise(pos, 40.0, 4), 0.3, 0.7, 0.30, 0.44), 0.22),
                           Normal=n, Coat_Weight=lerp_node(t, wet, 0.35, 1.0), Coat_Roughness=0.10,
                           Coat_Normal=t.bump(t.math('MULTIPLY', drops(t, pos), wet), 0.0010, 0.9)))
    return t.m


# ---------------------------------------------------------------- shapes

def plate(outer, holes, half, bevel=0.0006):
    """A solid plate in the XZ plane (outline and round holes, bevelled edges), centred on y = 0: verts, tris."""
    cu = bpy.data.curves.new('_plate', 'CURVE')
    cu.dimensions, cu.fill_mode = '2D', 'BOTH'
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = max(half - bevel, 1e-5), bevel, 2, -bevel
    for loop in [outer] + list(holes):
        sp = cu.splines.new('POLY')
        sp.points.add(len(loop) - 1)
        co = np.zeros((len(loop), 4), np.float32)
        co[:, 0], co[:, 1], co[:, 3] = loop[:, 0], loop[:, 1], 1.0
        sp.points.foreach_set('co', co.ravel())
        sp.use_cyclic_u = True
    ob = geo.link(bpy.data.objects.new('_plate', cu))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v, _, tri = geo.mesh_arrays(ev.to_mesh())
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1), tri


def rounded(loop, n=80):
    """A closed smooth outline through a few points."""
    p = np.asarray(loop, float)
    q = catmull(np.vstack([p[-2:], p, p[:2]]), n * 3)
    a = int(np.argmin(((q[: n * 3 // 2] - p[0]) ** 2).sum(1)))
    b = n * 3 // 2 + int(np.argmin(((q[n * 3 // 2:] - p[0]) ** 2).sum(1)))
    return q[a:b][:: max(1, (b - a) // n)]


def fat(p, q, r0, r1=None, bulge=0.0, n=24):
    """Path and radii of a tube that swells a little at its ends, as a drawn tube does."""
    u = np.linspace(0, 1, n)
    r = np.linspace(r0, r0 if r1 is None else r1, n) * (1 + bulge * (np.abs(2 * u - 1) ** 4))
    return p + (q - p) * u[:, None], r


class ToonBike:
    def __init__(self, name='toon_bike', parent=None, seed=1):
        self.name, self.seed = name, seed
        self.root = geo.empty(name, parent)
        self.obs, self.g = [], {}
        for key, at in (('frame', None), ('rear', REAR), ('front', FRONT), ('cog', REAR), ('crank', BB), ('pedal_l', None),
                        ('pedal_r', None)):
            self.g[key] = geo.empty('%s_%s' % (name, key), self.root)
            if at is not None:
                self.g[key].location = tuple(at)
        self._frame()
        self._saddle()
        self._cockpit()
        self._brakes()
        for key in ('rear', 'front'):
            self._wheel(key)
        self._drive()
        self.set(0.0, 0.0)

    def emit(self, B, group, mat, tag, sharp=None):
        ob = B.object('%s_%s_%s' % (self.name, group, tag), mat, self.g[group])
        if sharp is not None:
            ob.data.set_sharp_from_angle(angle=sharp)
        self.obs.append(ob)
        return ob

    # ------------------------------------------------------------ frame and fork

    def _tube(self, B, a, b, r0, r1=None, color=TEAL, bulge=0.0, sides=32):
        path, r = fat(a, b, r0, r1, bulge)
        v, q, t = geo.tube(path, r, sides)
        B.add(v, q, t, color=color)

    def _lug(self, B, G, joint, toward, radius, length):
        """A cast socket with a pointed, gold-lined edge."""
        t = norm(toward - joint)
        up = norm(np.cross(t, V(0, 1, 0)))
        side = np.cross(t, up)
        psi = np.linspace(0, TAU, 73)[:-1]
        reach = length * (0.48 + 0.52 * np.abs(np.cos(psi)) ** 5)
        ring = up * np.cos(psi)[:, None] + side * np.sin(psi)[:, None]
        rows = []
        for u, lift in ((-0.05, 0.0030), (0.3, 0.0030), (0.7, 0.0028), (0.93, 0.0024), (0.99, 0.0014), (1.0, -0.0006)):
            rows.append(joint + t * (u * reach)[:, None] + ring * (radius + lift))
        B.add(np.concatenate(rows), geo.grid_faces(len(rows), len(psi), True), color=TEAL_DARK)
        edge = joint + t * reach[:, None] * 1.0 + ring * (radius + 0.0007)
        v, q, tr = geo.tube(np.vstack([edge, edge[:2]]), 0.0011, 8, caps=False)
        G.add(v, q, tr, color=GOLD)

    def _frame(self):
        B, G, C = Builder(), Builder(), Builder()
        ht, hb, st = px(1222, 438), px(1252, 540), px(806, 474)
        head = norm(hb - ht)
        self._tube(B, ht - head * 5 * S, hb + head * 5 * S, 0.0232, bulge=0.06)
        self._tube(B, px(808, 484), px(1228, 453), 0.0158, bulge=0.10)
        self._tube(B, px(1245, 524), BB, 0.0198, bulge=0.08)
        self._tube(B, BB, st, 0.0178, bulge=0.08)
        for s in (1, -1):
            self._tube(B, BB + V(0, 0.028 * s, 0), REAR + V(0, 0.062 * s, 0), 0.0112, 0.0082)
            self._tube(B, px(809, 486, 0.016 * s), REAR + V(0, 0.062 * s, 0), 0.0092, 0.0076)
            blob(B, REAR + V(0.006, 0.0625 * s, 0), (0.021, 0.0045, 0.016), TEAL_DARK, nu=16, nv=28)
            # fork blade: fat at the crown, raked forward at the tip
            path = catmull([px(x, y, d * s) for x, y, d in ((1255, 550, 0.044), (1282, 632, 0.051), (1308, 710, 0.054),
                                                            (1324, 749, 0.056), (1340, 773, 0.058))], 56)
            rad = np.linspace(0.0148, 0.0082, 56)
            v, q, t = geo.tube(path[:36], rad[:36], 28)
            B.add(v, q, t, color=TEAL)
            v, q, t = geo.tube(path[34:], rad[34:] + 0.0009, 28)
            C.add(v, q, t, color=STEEL)
            v, q, t = geo.tube(path[33:36], rad[33:36] + 0.0018, 28)
            G.add(v, q, t, color=GOLD)
            blob(C, FRONT + V(0, 0.059 * s, 0), (0.0125, 0.0050, 0.0125), STEEL, nu=16, nv=28)
        rod(B, px(746, 577, -0.038), px(746, 577, 0.038), 0.0062, color=TEAL)
        v, q = revolve([(0.001, -0.040), (0.026, -0.0395), (0.0315, -0.036), (0.0315, 0.036), (0.026, 0.0395), (0.001, 0.040)], 48)
        B.add(v + BB, q, color=TEAL)
        for joint, toward, r, ln in ((ht, hb, 0.0235, 0.034), (hb, ht, 0.0235, 0.034), (px(1228, 453), px(808, 484), 0.0162, 0.052),
                                     (px(808, 484), px(1228, 453), 0.0162, 0.050), (st, BB, 0.0182, 0.046),
                                     (px(1244, 525), BB, 0.0202, 0.058), (BB, px(1245, 524), 0.0204, 0.062), (BB, st, 0.0184, 0.058)):
            self._lug(B, G, joint, toward, r, ln)
        for s in (1, -1):                                       # pinstripe
            rod(G, px(890, 481.8) + V(0, 0.0160 * s, 0), px(1160, 461.9) + V(0, 0.0160 * s, 0), 0.0009, color=GOLD, sides=8)
        dv = px(1245, 524) - BB
        along = norm(dv)
        for k, half, col in ((0.27, 0.0017, GOLD), (0.31, 0.0046, IVORY), (0.79, 0.0046, IVORY), (0.83, 0.0017, GOLD)):
            c = BB + dv * k
            rod(G, c - along * half, c + along * half, 0.0204, color=col, sides=40, steps=3)
        up = norm(np.cross(along, V(0, 1, 0)))
        up = up if up[2] > 0 else -up
        v, tri = geo.text_mesh('PELAGIA', 0.0290, max_edge=0.003)
        for s in (-1, 1):
            reading = along if s < 0 else -along
            psi = v[:, 1] / 0.0200
            G.add(BB + dv * 0.55 + reading * v[:, 0:1] * 1.06 + 0.02005 * (np.cos(psi)[:, None] * V(0, s, 0) + np.sin(psi)[:, None] * up),
                  tris=tri, color=V(0.98, 0.74, 0.30))
        # head badge: a gold shield with a pelican's curl on it
        bc = ht + (hb - ht) * 0.5
        face = norm(V(0.50, -1.0, 0.0) - head * np.dot(V(0.50, -1.0, 0.0), head))
        side = norm(np.cross(head, face))
        lp = rounded(np.array([(0, -21), (8, -17), (12, -6), (12, 3), (8, 13), (0, 23), (-8, 13), (-12, 3), (-12, -6), (-8, -17)], float) * S, 60)
        n = len(lp)
        for k, lift in ((1.0, 0.0), (0.93, 0.0022), (0.55, 0.0034), (0.02, 0.0038)):
            pts = lp * k
            rad = np.sqrt(np.maximum(0.0238 ** 2 - pts[:, 0] ** 2, 0)) + lift
            row = bc + head * pts[:, 1:2] + side * pts[:, 0:1] + face * rad[:, None]
            rows = row if k == 1.0 else np.concatenate([rows, row])
        badge = Builder().add(rows, geo.grid_faces(4, n, True), color=BELLS[0])
        out = rows[n: 2 * n]
        v, q, t = geo.tube(np.vstack([out, out[:3]]), 0.0014, 10, caps=False)
        badge.add(v, q, t, color=BELLS[0])
        f = 0.0285
        wire(badge, [bc + head * 0.012 + face * f, bc - side * 0.004 + head * 0.004 + face * f, bc + side * 0.004 - head * 0.004 + face * f,
                     bc - head * 0.012 + face * (f - 0.001)], 0.0021, 30, 10, color=TEAL_DARK)
        self.emit(badge, 'frame', brass(), 'badge')
        # post, clamp, crown, headset, cable clips
        rod(C, px(805, 472), px(788, 414), 0.0125, color=STEEL, sides=28)
        rod(C, px(806.5, 478), px(802.5, 464), 0.0205, color=STEEL, sides=32)
        blob(C, px(1252.5, 548), (0.026, 0.057, 0.015), STEEL, rot=geo.rot_y(0.28), nu=18, nv=36)
        rod(C, hb, px(1257, 560), 0.020, color=STEEL)
        for k in (0.006, 0.015):
            rod(C, hb + head * (k - 0.0045), hb + head * k, 0.0262, steps=3, sides=40, color=STEEL)
            rod(C, ht - head * (k - 0.0045), ht - head * k, 0.0256, steps=3, sides=40, color=STEEL)
        for x in (900, 1060, 1170):
            y = 484 - (x - 808) * 0.074
            rod(C, px(x - 3.5, y, -0.002), px(x + 3.5, y - 0.5, -0.002), 0.0172, color=STEEL, steps=3, sides=32)
        self.emit(B, 'frame', paint(), 'tubes')
        self.emit(G, 'frame', gilt(), 'gilt')
        self.emit(C, 'frame', chrome(), 'post')
        K = Builder()                                           # brake cables
        for pts in ([px(1205, 399, -0.19), px(1240, 360, -0.165), px(1292, 366, -0.095), px(1312, 428, -0.045), px(1300, 500, -0.022),
                     px(1271, 546, -0.004)],
                    [px(1201, 396, 0.19), px(1228, 362, 0.155), px(1264, 376, 0.075), px(1252, 424, 0.0), px(1204, 445, -0.018),
                     px(1060, 455, -0.018), px(930, 464, -0.018), px(830, 470, -0.022), px(794, 504, -0.032), px(764, 540, -0.026),
                     px(734, 570, -0.006)]):
            wire(K, pts, 0.0037, 140, 12, color=TREAD * 1.6)
        self.emit(K, 'frame', rubber(), 'cables')

    # ------------------------------------------------------------ saddle, bars, bell, brakes

    def _saddle(self):
        table = np.array([(700, 402, 428, 0.026), (708, 394, 438, 0.058), (730, 390, 441, 0.075), (766, 394, 432, 0.061),
                          (800, 398, 428, 0.036), (832, 398, 424, 0.0250), (862, 396, 420, 0.0215), (884, 399, 417, 0.0165),
                          (894, 404, 412, 0.006)], float)
        xs = np.linspace(700, 894, 72)
        top, bot, half = geo.profile(table, xs)
        cen = np.stack([px(x, (a + b) / 2) for x, a, b in zip(xs, top, bot)])
        n = len(xs)
        h = (bot - top) / 2 * S
        v, q, t, _, _ = geo.loft(cen, np.tile(V(0, 0, 1), (n, 1)), np.tile(V(0, 1, 0), (n, 1)), half, h, h * 0.9, 56, power=0.72)
        self.emit(Builder().add(v, q, t, color=SADDLE), 'frame', hide(), 'saddle')
        T, B, C = Builder(), Builder(), Builder()
        for s in (1, -1):                                       # a line of cream stitches round the skirt
            k = np.linspace(706, 888, 33)
            _, bt, hf = geo.profile(table, k)
            tp = geo.profile(table, k)[0]
            for x, yb, yt, w in zip(k, bt, tp, hf):
                c = px(x, yb * 0.72 + yt * 0.28, (w * 0.94 + 0.0004) * s)
                blob(T, c, (0.0024, 0.0011, 0.0010), IVORY, nu=6, nv=8)
        self.emit(T, 'frame', rubber(), 'stitches')
        for x, y, side in ((707, 414, 0.048), (718, 422, 0.0665), (734, 424, 0.0725), (878, 409, 0.0175)):
            for s in (1, -1):
                blob(B, px(x, y, side * s), (0.0058, 0.0036, 0.0058), BELLS[0], nu=12, nv=18)
        self.emit(B, 'frame', brass(), 'rivets')
        for s in (1, -1):
            wire(C, [px(872, 414, 0.010 * s), px(838, 434, 0.024 * s), px(790, 440, 0.029 * s), px(752, 440, 0.036 * s),
                     px(730, 452, 0.040 * s)], 0.0040, 50, 14, color=STEEL)
            a = np.linspace(0, 5 * TAU, 220)
            u = a / (5 * TAU)
            coil = px(732, 430, 0.038 * s) + np.stack([np.cos(a) * 17 * S, np.sin(a) * 17 * S, -u * 42 * S], axis=1)
            v, q, t = geo.tube(coil, 0.0038, 14)
            C.add(v, q, t, color=STEEL)
            for y in (430, 472):
                rod(C, px(732, y - 2.4, 0.038 * s), px(732, y + 2.4, 0.038 * s), 0.0255, color=STEEL, steps=3, sides=32)
        rod(C, px(787, 436, -0.034), px(787, 436, 0.034), 0.0078, color=STEEL)
        rod(C, px(732, 470, -0.040), px(732, 470, 0.040), 0.0052, color=STEEL)
        wire(C, [px(732, 470), px(764, 462), px(794, 450)], 0.0062, 24, 14, color=STEEL)
        self.emit(C, 'frame', chrome(), 'springs')

    def _cockpit(self):
        C, L = Builder(), Builder()
        rod(C, px(1224, 442), px(1212, 398), 0.0130, color=STEEL, sides=28)
        wire(C, [px(1212, 408), px(1214, 402), px(1228, 404), px(1250, 404)], 0.0134, 40, 24, color=STEEL)
        rod(C, px(1250, 404, -0.028), px(1250, 404, 0.028), 0.0168, color=STEEL, sides=32)
        blob(C, px(1212, 396), (0.0145, 0.0145, 0.0075), STEEL, nu=14, nv=24)
        for s in (1, -1):
            pts = [px(x, y, d * s) for x, y, d in ((1250, 404, 0.0), (1261, 389, 0.055), (1264, 379, 0.115), (1242, 381, 0.172),
                                                   (1205, 391, 0.200), (1172, 402, 0.207), (1124, 415, 0.208))]
            wire(C, pts, 0.0112, 80, 24, color=STEEL)
            path = catmull([px(1188, 398.5, 0.2055 * s), px(1154, 406, 0.2078 * s), px(1118, 416.5, 0.208 * s)], 120)
            wind = np.arange(120) / 120 * TAU * 11
            v, q, t = geo.tube(path, 0.0158 * (1 + 0.055 * np.abs(np.sin(wind / 2)) ** 0.6), 28)
            L.add(v, q, t, color=SADDLE * 0.9)
            blob(C, px(1116, 417, 0.208 * s), (0.0085, 0.0165, 0.0165), STEEL, nu=14, nv=24)
            wire(C, [px(x, y, d * s) for x, y, d in ((1190, 399, 0.190), (1206, 408, 0.187), (1206, 428, 0.187), (1190, 443, 0.189),
                                                     (1162, 447, 0.191), (1142, 441, 0.193))], 0.0060, 50, 14, color=STEEL)
            blob(C, px(1194, 399, 0.192 * s), (0.019, 0.0135, 0.015), STEEL, nu=14, nv=24)
        self.emit(C, 'frame', chrome(), 'bars')
        self.emit(L, 'frame', hide(), 'grips')
        # the bell, a size too big
        base = px(1254, 384, -0.064)
        B, K = Builder(), Builder()
        r = np.array([(0.0325, 0.0), (0.0335, 0.0020), (0.0325, 0.0045), (0.0312, 0.0095), (0.0282, 0.0165), (0.0225, 0.0230), (0.0150, 0.0275),
                      (0.0070, 0.0298), (0.0004, 0.0304)])
        a = np.linspace(0, TAU, 65)[:-1]
        v = np.stack([np.stack([p * np.cos(a), p * np.sin(a), np.full(64, z)], axis=1) for p, z in r])
        col = BELLS[(self.seed - 1) % len(BELLS)]
        B.add(v.reshape(-1, 3) + base, geo.grid_faces(len(r), 64, True), color=col)
        blob(B, base + V(0, 0, 0.0315), (0.0050, 0.0050, 0.0040), col, nu=12, nv=20)
        wire(B, [base + V(-0.006, 0, -0.004), base + V(-0.036, -0.005, -0.002), base + V(-0.044, -0.010, 0.008)], 0.0036, 24, 14, color=BELLS[0])
        blob(B, base + V(-0.045, -0.011, 0.0105), (0.0066, 0.0066, 0.0040), BELLS[0], nu=10, nv=18)
        rod(K, base + V(0, 0, -0.012), base + V(0, 0, 0.002), 0.0100, color=STEEL)
        self.emit(B, 'frame', brass(), 'bell')
        self.emit(K, 'frame', chrome(), 'bellpost')

    def _brakes(self):
        C, P = Builder(), Builder()
        for pivot, axle, fore in ((px(1257, 556), FRONT, V(0.020, 0, 0)), (px(746, 577), REAR, V(-0.014, 0, 0.005))):
            to = norm(pivot - axle)
            tang = V(-to[2], 0, to[0])
            pad = axle + to * 0.2325
            for s in (1, -1):
                wire(C, [pivot + fore + V(0, 0.004 * s, 0) + to * 0.013, pivot + fore + V(0, 0.034 * s, 0),
                         (pivot + pad) / 2 + V(0, 0.042 * s, 0) + fore * 0.6, pad + to * 0.006 + V(0, 0.030 * s, 0)],
                     np.linspace(0.0080, 0.0056, 30), 30, 14, color=STEEL)
                v, q = geo.ellipsoid(pad + V(0, 0.0185 * s, 0), (0.021, 0.0050, 0.0068), np.stack([tang, V(0, 1, 0), to], axis=1), 12, 18)
                P.add(v, q, color=V(0.10, 0.045, 0.030))
                rod(C, pad + V(0, 0.020 * s, 0), pad + V(0, 0.033 * s, 0), 0.0046, steps=3, color=STEEL)
            rod(C, pivot, pivot + fore * 1.35, 0.0076, color=STEEL)
            blob(C, pivot + fore * 1.45, (0.0088, 0.0088, 0.0088), STEEL)
        self.emit(C, 'frame', chrome(), 'calipers')
        self.emit(P, 'frame', rubber(), 'pads')

    # ------------------------------------------------------------ wheels

    def _wheel(self, key):
        a, b = 0.0172, 0.0182
        Rm = R - a
        nth, nph = 480, 40
        T, F = np.meshgrid(np.linspace(0, TAU, nth, endpoint=False), np.linspace(0, TAU, nph, endpoint=False), indexing='ij')
        c = np.cos(F)
        tread = np.clip((c - 0.62) / 0.06, 0, 1)
        lugs = np.sin(T * 96 + 2.2 * np.abs(np.sin(F)) * 3)
        rad = Rm + a * np.sign(c) * np.abs(c) ** 0.94 - tread * 0.0010 * (lugs > 0.45)
        v = np.stack([rad * np.sin(T), b * np.sin(F), rad * np.cos(T)], axis=-1).reshape(-1, 3)
        tone = 0.90 + 0.20 * geo.noise(np.stack([np.sin(T) * 3, np.cos(T) * 3, F], axis=-1), 1.3, 91)
        col = np.where(tread[..., None] > 0.5, TREAD, CREAM * tone[..., None])
        rib = np.abs(c - 0.52) < 0.045
        col = np.where(rib[..., None], CREAM * 0.55, col)
        quads = geo.grid_faces(nth + 1, nph, True) % (nth * nph)
        tyre = Builder().add(v, quads, color=col.reshape(-1, 3))
        for text, start in (('NULL ISLAND', -math.pi / 2), ('PELAGIA', math.pi / 2)):
            tv, tri = geo.text_mesh(text, 0.0165, max_edge=0.0030)
            for s in (-1, 1):
                r = Rm - 0.0030 + tv[:, 1]
                ang = start - s * tv[:, 0] / (Rm - 0.0030)
                y = s * (b * np.sqrt(np.clip(1 - (np.abs(r - Rm) / a) ** 2.1, 0.05, 1)) + 0.0006)
                tyre.add(np.stack([r * np.sin(ang), y, r * np.cos(ang)], axis=1), tris=tri, color=V(0.21, 0.080, 0.022))
        self.emit(tyre, key, rubber(), 'tyre')
        rim = Builder()
        v, q = revolve([(0.2190, -0.0075), (0.2212, -0.0112), (0.2262, -0.0126), (0.2360, -0.0130), (0.2392, -0.0108), (0.2370, 0.0),
                        (0.2392, 0.0108), (0.2360, 0.0130), (0.2262, 0.0126), (0.2212, 0.0112), (0.2190, 0.0075), (0.2184, 0.0),
                        (0.2190, -0.0075)], 256)
        rim.add(v, q, color=STEEL)
        hub = rim
        v, q = revolve([(0.001, -0.070), (0.0060, -0.0695), (0.0110, -0.0640), (0.0118, -0.0385), (0.0300, -0.0355), (0.0322, -0.0310),
                        (0.0300, -0.0270), (0.0160, -0.0215), (0.0136, 0.0), (0.0160, 0.0215), (0.0300, 0.0270), (0.0322, 0.0310),
                        (0.0300, 0.0355), (0.0118, 0.0385), (0.0110, 0.0640), (0.0060, 0.0695), (0.001, 0.070)], 64)
        hub.add(v, q, color=STEEL)
        for s in (1, -1):
            v, q = revolve([(0.001, s * 0.0605), (0.0140, s * 0.0610), (0.0152, s * 0.0625), (0.0152, s * 0.0680), (0.0138, s * 0.0700),
                            (0.001, s * 0.0705)], 6)
            hub.add(v, q, color=STEEL)
        self.emit(rim, key, chrome(), 'rim', sharp=0.7)
        G = Builder()
        for s in (1, -1):
            v, q = revolve([(0.2288 + 0.0011 * math.cos(k), 0.0128 * s + 0.0009 * math.sin(k)) for k in np.linspace(0, TAU, 9)], 220)
            G.add(v, q, color=GOLD)
        W = Builder()
        for i in range(36):
            an = i / 36 * TAU
            s = 1 if i % 2 else -1
            hubang = an + (1.12 if i % 4 < 2 else -1.12)
            p0 = V(0.0255 * math.sin(hubang), 0.0315 * s, 0.0255 * math.cos(hubang))
            p1 = V(0.2205 * math.sin(an), 0.0035 * s, 0.2205 * math.cos(an))
            rod(W, p0, p1, 0.00150, sides=8, steps=4, color=STEEL)
            inward = norm(p0 - p1)
            path = p1 + inward * np.array([-0.002, 0.004, 0.012, 0.0135])[:, None]
            v, q, t = geo.tube(path, np.array([0.0036, 0.0034, 0.0029, 0.0014]), 10)
            G.add(v, q, t, color=GOLD)
        va = V(math.sin(2.72), 0, math.cos(2.72))
        rod(W, va * 0.221, va * 0.196, 0.0036, sides=14, steps=3, color=STEEL)
        rod(W, va * 0.198, va * 0.184, 0.0050, sides=14, steps=3, color=STEEL * 0.2)
        self.emit(W, key, chrome(), 'spokes')
        self.emit(G, key, brass(), 'nipples')

    # ------------------------------------------------------------ drive train

    def _drive(self):
        ch = CHAIN
        p = ch['p']
        first = math.ceil(ch['L1'] / p) * p
        ring_phase = ch['nt'] + (first - ch['L1']) / ch['r1']
        start = ch['L1'] + ch['A1'] + ch['L2']
        cog_phase = ch['nb'] + (math.ceil(start / p) * p - start) / ch['r2']
        r1 = ch['r1'] * S
        outer = toothed(r1, 48, ring_phase)
        ca = np.linspace(0, TAU, 25)[:-1]
        holes = []
        for k in range(5):                                      # five rounded windows between five arms, and five bolts
            a = k / 5 * TAU + 0.2 + TAU / 10
            pts = [(0.036, -0.12), (0.040, -0.26), (0.056, -0.40), (0.0665, -0.44), (0.0710, -0.36), (0.0725, 0.0), (0.0710, 0.36), (0.0665, 0.44),
                   (0.056, 0.40), (0.040, 0.26), (0.036, 0.12), (0.0345, 0.0)]
            holes.append(rounded(np.array([(r * math.cos(a + d), -r * math.sin(a + d)) for r, d in pts]), 60))
        C, D = Builder(), Builder()
        v, tri = plate(outer, holes, 0.0024, 0.0008)
        C.add(v + V(0, CHAIN_Y - 0.0004, 0), tris=tri, color=STEEL)
        v, tri = plate(around(r1 - 7.5 * S, np.linspace(0, TAU, 121)[:-1]), [around(r1 - 11.5 * S, np.linspace(0, TAU, 121)[:-1])], 0.0036, 0.0010)
        C.add(v + V(0, CHAIN_Y - 0.0004, 0), tris=tri, color=STEEL)
        v, q = revolve([(0.001, -0.0100), (0.020, -0.0096), (0.0265, -0.0070), (0.0300, 0.0), (0.0300, 0.0030), (0.001, 0.0035)], 56)
        C.add(v + V(0, CHAIN_Y - 0.001, 0), q, color=STEEL)
        for k in range(5):
            a = k / 5 * TAU + 0.2
            for rr in (0.0660, 0.0420):
                blob(D, V(rr * math.cos(a), CHAIN_Y - 0.0035, -rr * math.sin(a)), (0.0052, 0.0030, 0.0052), GOLD, nu=10, nv=18)
        for side, way in ((-1, 1.0), (1, -1.0)):
            y = 0.0655 * side
            u = np.linspace(0, 1, 28)
            path = np.stack([V(way * CRANK * k, y, 0) for k in u])
            w = np.interp(u, [0, 0.12, 0.5, 0.88, 1.0], [0.0190, 0.0165, 0.0118, 0.0118, 0.0135])
            v, q, t, _, _ = geo.loft(path, np.tile(V(0, 0, 1), (28, 1)), np.tile(V(0, way, 0), (28, 1)), 0.0078, w, w, 32, power=0.72)
            C.add(v, q, t, color=STEEL)
            blob(C, V(0, y + 0.0065 * side, 0), (0.0205, 0.0105, 0.0205), STEEL, nu=18, nv=32)
            blob(C, V(0, y + 0.0165 * side, 0), (0.0085, 0.0045, 0.0085), STEEL * 0.35, nu=12, nv=20)
            blob(C, V(way * CRANK, y + 0.0060 * side, 0), (0.0145, 0.0085, 0.0145), STEEL, nu=16, nv=28)
        rod(C, V(0, -0.072, 0), V(0, 0.072, 0), 0.0115, color=STEEL)
        self.emit(C, 'crank', chrome(), 'chainset', sharp=0.6)
        self.emit(D, 'crank', brass(), 'bolts')
        K = Builder()
        outer = toothed(ch['r2'] * S, 16, cog_phase)
        v, tri = plate(outer, [around(0.0125, ca)], 0.0024, 0.0007)
        K.add(v + V(0, CHAIN_Y, 0), tris=tri, color=STEEL * 0.9)
        self.emit(K, 'cog', steel(), 'sprocket', sharp=0.6)
        for key, side in (('pedal_r', -1), ('pedal_l', 1)):
            C, A = Builder(), Builder()
            mid = 0.071 * side
            rod(C, V(0, 0, 0), V(0, mid + 0.042 * side, 0), 0.0066, color=STEEL)
            rod(C, V(0, mid - 0.042, 0), V(0, mid + 0.042, 0), 0.0122, color=STEEL, sides=28)
            for dy in (-0.042, 0.042):                          # rounded side plates
                lp = rounded(np.array([(-0.053, -0.006), (-0.053, 0.006), (-0.040, 0.0105), (0.040, 0.0105), (0.053, 0.006), (0.053, -0.006),
                                       (0.040, -0.0115), (-0.040, -0.0115)]), 72)
                v, tri = plate(lp, [], 0.0034, 0.0012)
                C.add(v + V(0, mid + dy, 0), tris=tri, color=STEEL)
            for x in (-0.030, 0.030):                           # rubber blocks with grooves
                y = np.linspace(-0.036, 0.036, 46)
                w = 0.0125 * (1 - 0.10 * (np.cos(y / 0.036 * math.pi * 6) > 0.35))
                v, q, t, _, _ = geo.loft(np.stack([np.full(46, x), mid + y, np.full(46, 0.001)], axis=1), np.tile(V(0, 0, 1), (46, 1)),
                                         np.tile(V(-1, 0, 0), (46, 1)), w * 1.12, w, w, 32, power=0.60)
                A.add(v, q, t, color=TREAD * 1.7)
            for x in (-0.0535, 0.0535):
                v, q = geo.ellipsoid((x, mid, -0.001), (0.0032, 0.024, 0.0062), nu=12, nv=20)
                A.add(v, q, color=V(0.95, 0.33, 0.015))
            self.emit(C, key, chrome(), 'cage', sharp=0.6)
            self.emit(A, key, rubber(), 'blocks')
        # the chain, one mesh of 88 links written afresh each frame
        pm = p * S
        k = np.linspace(math.pi / 2, 3 * math.pi / 2, 11)
        lobe = 0.0060
        loop = np.vstack([np.stack([lobe * np.cos(k), lobe * np.sin(k)], axis=1), [(pm / 2, -0.0038)],
                          np.stack([pm - lobe * np.cos(k), -lobe * np.sin(k)], axis=1), [(pm / 2, 0.0038)]])
        self.link_t = []
        faces, cols, at = [], [], 0
        for kind in (0, 1):
            L = Builder()
            half = 0.0052 if kind else 0.0032
            for s in (1, -1):
                v, tri = plate(loop, [], 0.0010, 0.0005)
                L.add(v + V(0, half * s, 0), tris=tri, color=STEEL * (1.0 if kind else 0.80))
            if kind:
                for x in (0.0, pm):
                    for s in (1, -1):
                        v, q = geo.ellipsoid((x, (half + 0.0009) * s, 0), (0.0026, 0.0014, 0.0026), nu=6, nv=12)
                        L.add(v, tris=np.concatenate([q[:, :3], q[:, [0, 2, 3]]]), color=STEEL * 0.7)
            else:
                for x in (0.0, pm):
                    v, q = revolve([(0.0046, -0.0026), (0.0046, 0.0026)], 16)
                    L.add(v + V(x, 0, 0), tris=np.concatenate([q[:, :3], q[:, [0, 2, 3]]]), color=STEEL * 0.8)
            v, c, _, f3 = L.arrays()
            self.link_t.append((v, c, f3))
        verts = []
        self.link_n = []
        for i in range(88):
            v, c, f3 = self.link_t[i % 2]
            verts.append(v)
            cols.append(c)
            faces.append(f3 + at)
            at += len(v)
        self.chain_rest = np.concatenate(verts)
        self.chain_id = np.repeat(np.arange(88), [len(self.link_t[i % 2][0]) for i in range(88)])
        B = Builder().add(self.chain_rest, tris=np.concatenate(faces), color=np.concatenate(cols))
        self.chain_ob = self.emit(B, 'frame', steel(), 'chain', sharp=0.6)
        s = np.linspace(0, ch['L'], 4001)
        self.chain_s = s
        self.chain_p = np.array([px(*chain_at(min(k, ch['L'] - 1e-6))[0]) for k in s]) + V(0, CHAIN_Y, 0)

    # ------------------------------------------------------------ state

    def set(self, crank, wheel):
        g = self.g
        theta = THETA0 + crank
        g['rear'].rotation_euler = g['front'].rotation_euler = (0, wheel % TAU, 0)
        g['cog'].rotation_euler = (0, (GEARING * crank) % TAU, 0)
        g['crank'].rotation_euler = (0, theta % TAU, 0)
        for key, a, s in (('pedal_r', theta, -1), ('pedal_l', theta + math.pi, 1)):
            g[key].location = tuple(BB + V(CRANK * math.cos(a), 0.066 * s, -CRANK * math.sin(a)))
            g[key].rotation_euler = (0, 0.13 * math.sin(a + 2.4) + 0.03, 0)
        ch = CHAIN
        p = ch['p']
        off = (theta * ch['r1']) % (2 * p)
        at = np.arange(89) * p + off
        P = np.stack([np.interp(at % ch['L'], self.chain_s, self.chain_p[:, k]) for k in range(3)], axis=1)
        d = norm(P[1:] - P[:-1])
        up = np.stack([-d[:, 2], 0 * d[:, 0], d[:, 0]], axis=1)
        i = self.chain_id
        v = self.chain_rest
        geo.set_verts(self.chain_ob, P[i] + d[i] * v[:, :1] + V(0, 1, 0) * v[:, 1:2] + up[i] * v[:, 2:3])


def match_bike(crank, wheel):
    """Arguments of bike.set_bike that put the real bicycle exactly where the cartoon's is."""
    return dict(theta=THETA0 + crank, roll=wheel - GEARING * crank)
