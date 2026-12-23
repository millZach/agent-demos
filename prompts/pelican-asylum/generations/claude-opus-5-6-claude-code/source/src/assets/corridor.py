"""The admissions corridor: cracked tile under standing water, glazed dado, peeling paint,
steel doors with barred slots, patient cards, the day-room screen, pipes, caged lamps.

Runs along +Y from the front door (y = 0) to the cell doorway (y = 20); the layout is shots.py's.
build_corridor() returns the root. set_corridor(root, t, eye) sets the lamp stutter and the eyes
behind the slots for any film time. The cell door itself is door.build_cell_door().
The front wall and front door at y = 0 belong to the outdoor set, not to this module.
"""

import math

import numpy as np

import shots

from . import geo, mats, ruin, tilework, wreck
from .door import DOOR_H, DOOR_W, HALF, RUB_Z, SIDE_DOORS, Steel, set_eyes, side_door
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import Hardware
from .props import MOON, WARM, caged_bulb, haze_box, lettering, light

HEIGHT = shots.CORRIDOR['height']
Y0, Y1 = shots.CORRIDOR['y0'], shots.CORRIDOR['y1']
DAY0, DAY1 = shots.DAYROOM['y0'], shots.DAYROOM['y1']
DOOR0, DOOR1 = shots.DAYDOOR
FAR = shots.DAYROOM['x0']                  # day-room face of the corridor's right wall
END = shots.CELL['y0']                     # cell face of the end wall
DADO = 1.37
GREEN = V(0.082, 0.180, 0.135)
CARD_LAMP = (0.30, 0.34, 10.0)              # the hood over a card: metres above its edge, in front of it, watts
PAINT = (0.250, 0.330, 0.230)
HAZE = 0.022
WATER = -0.0022                                                     # the level it stands at
# (y, watts, how it is): one is failing, one hangs by its flex, one is dead
LAMPS = ((2.4, 150.0, 'steady'), (6.2, 165.0, 'failing'), (10.4, 105.0, 'loose'), (14.6, 0.0, 'dead'), (18.3, 26.0, 'steady'))
BULB = (1.0, 0.70, 0.41)
HOODS = (0.070, 0.052, 0.0, 0.070, 0.0)
# where the floor has sunk: x, y, half width, half length, metres
POOLS = ((-0.95, 1.10, 0.75, 0.85, 0.012), (0.95, 3.75, 0.70, 1.10, 0.015), (-1.00, 6.70, 0.72, 1.15, 0.017),
         (0.45, 8.95, 1.15, 1.25, 0.015), (-0.70, 12.85, 0.95, 1.20, 0.019), (0.45, 16.0, 1.10, 1.50, 0.015),
         (-0.10, 18.7, 0.85, 0.80, 0.011))
# leaks: metres along the hall, spread, strength, height it starts from
LEAKS = {-1: ((0.55, 0.09, 0.75, 3.0), (3.12, 0.085, 0.95, 3.0), (4.47, 0.045, 0.70, 3.0), (6.74, 0.050, 0.80, 3.0), (7.18, 0.15, 1.00, 3.0),
              (9.02, 0.060, 0.75, 3.0), (10.25, 0.10, 0.85, 3.0), (12.75, 0.24, 1.05, 3.0), (15.27, 0.09, 0.85, 3.0), (16.62, 0.05, 0.7, 3.0),
              (18.75, 0.13, 0.95, 3.0)),
         1: ((0.42, 0.06, 0.75, 3.0), (3.10, 0.10, 0.90, 3.0), (4.20, 0.075, 1.00, 3.0), (6.15, 0.09, 0.80, 3.0), (7.17, 0.05, 0.80, 3.0),
             (9.05, 0.22, 1.00, 0.95), (14.7, 0.12, 0.80, 0.95), (17.4, 0.10, 0.9, 3.0), (19.4, 0.09, 0.8, 3.0))}
# tiles off the walls: along, up, half width, half height
BARE = {-1: ((0.62, 0.62, 0.30, 0.24), (3.02, 0.98, 0.25, 0.21), (3.62, 0.13, 0.30, 0.14), (4.42, 0.52, 0.30, 0.27), (6.42, 0.80, 0.28, 0.30),
             (7.30, 0.30, 0.24, 0.24), (9.05, 0.42, 0.26, 0.32), (10.22, 1.05, 0.32, 0.23), (12.72, 0.70, 0.50, 0.46), (13.55, 1.22, 0.17, 0.14),
             (15.45, 0.95, 0.33, 0.28), (16.70, 0.35, 0.28, 0.25), (18.85, 0.72, 0.30, 0.34)),
        1: ((0.72, 0.92, 0.28, 0.24), (3.02, 0.55, 0.20, 0.24), (3.55, 1.08, 0.28, 0.18), (4.28, 0.48, 0.24, 0.34), (6.38, 0.60, 0.34, 0.28),
            (7.35, 1.10, 0.20, 0.18), (8.80, 0.46, 0.42, 0.28), (10.50, 0.28, 0.28, 0.22), (14.65, 0.50, 0.34, 0.28), (16.25, 0.25, 0.28, 0.18),
            (19.45, 0.80, 0.26, 0.26))}
# plaster down from the ceiling, as (along, across from the left wall) of ruin.skin: centre, half sizes, seed
HOLES = (((9.10, HALF + 0.86), (0.72, 0.46), 881), ((13.05, HALF - 0.78), (0.98, 0.52), 883))


def _undulation(x, y):
    p = np.stack([x, y], axis=-1)
    z = (geo.fbm(p, 1.25, 3, 201) - 0.5) * 0.013 + 0.0004
    z -= 0.0030 * np.exp(-((x - 0.18) / 0.30) ** 2)          # a path worn down the middle
    wob = (geo.fbm(p, 1.9, 3, 204) - 0.5) * 0.85
    for px, py, rx, ry, deep in POOLS:
        z = z - deep * smoothstep(1.0, 0.25, np.hypot((x - px) / rx, (y - py) / ry) + wob)
    return z


def _weep(side, z0=0.0):
    """How wet the wall is under its leaks, as a function of (along, up from z0)."""
    def weep(a, b):
        a, z = np.asarray(a, float), np.asarray(b, float) + z0
        out = np.zeros(np.broadcast(a, z).shape)
        for y, wide, much, top in LEAKS[side]:
            wander = (geo.noise(np.stack([0 * z + y * 3.1, z], axis=-1), 1.6, 87) - 0.5) * 0.16
            w = wide * (0.75 + 0.42 * np.maximum(top - z, 0) ** 0.8)
            q = np.exp(-np.abs((a - y - wander) / w) ** 1.6) * much * (0.62 + 0.38 * np.exp(-np.maximum(top - z, 0) / 1.2))
            out = np.maximum(out, q * smoothstep(top + 0.05, top - 0.02, z))
        return out
    return weep


def _rub(z0=0.0):
    """The band of the wall that every bird marched along here has leaned on."""
    def rub(a, b):
        a, z = np.asarray(a, float), np.asarray(b, float) + z0
        p = np.stack([a, 0 * z + 0.5], axis=-1)
        mid = RUB_Z + (geo.noise(p, 0.8, 91) - 0.5) * 0.12
        return (0.35 + 0.55 * geo.noise(p, 0.6, 92)) * np.exp(-np.abs((z - mid) / 0.105) ** 2.2)
    return rub


def _dragged(x, y):
    """ruin.floor_tile's 'path': metres aside of the smear, metres along it, how much of it is left."""
    k = geo.catmull([(0.55, 0.6, 0), (0.42, 2.2, 0), (-0.10, 4.2, 0), (-0.42, 6.3, 0), (-0.12, 8.4, 0), (0.36, 10.2, 0), (0.48, 12.2, 0),
                     (0.12, 14.4, 0), (-0.22, 16.4, 0), (0.02, 18.4, 0), (0.0, 20.4, 0)], 400)
    mid, lean = np.interp(y, k[:, 1], k[:, 0]), np.interp(y, k[:, 1], np.gradient(k[:, 0], k[:, 1]))
    line = np.stack([y, 0 * y], axis=-1)
    much = smoothstep(1.0, 3.0, y) * (0.35 + 1.05 * smoothstep(0.30, 0.62, geo.fbm(line, 0.55, 3, 95)))
    return np.stack([(x - mid) / np.sqrt(1 + lean ** 2), y, np.clip(much, 0, 1.25)], axis=-1)


# ---------------------------------------------------------------- tile and plaster, shared with the day room

def _clip(poly, point, normal):
    """Keep the part of a convex polygon on the positive side of a line."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        da, db = np.dot(a - point, normal), np.dot(b - point, normal)
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            out.append(a + (b - a) * (da / (da - db)))
    return out


def tile(B, poly, frame, z, tilt, color, thick=0.011, bevel=0.0014):
    """Extrude a convex polygon (in wall/floor coordinates) into a chamfered tile."""
    origin, u, v, n = frame
    poly = np.asarray(poly)
    c = poly.mean(0)
    m = len(poly)
    inset = poly + norm(c - poly) * bevel * 1.5
    zz = lambda p: z + (p - c) @ tilt
    ring = lambda p, off: origin + u * p[:, :1] + v * p[:, 1:] + n * (zz(p) + off)[:, None]
    verts = np.vstack([ring(poly, -thick), ring(poly, -bevel), ring(inset, 0.0)])
    quads = []
    for r in (0, 1):
        for i in range(m):
            j = (i + 1) % m
            quads.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
    tris = [(2 * m, 2 * m + i, 2 * m + i + 1) for i in range(1, m - 1)]
    B.add(verts, quads, tris, color=color)


def _press():
    """A shallow pressed face with rolled shoulders. The skirt sinks into the bedding."""
    s = (-1.0, -0.84, 0.0, 0.84, 1.0)
    uv = np.stack(np.meshgrid(s, s), axis=-1).reshape(-1, 2)
    lift = (0.0, 0.82, 1.0, 0.82, 0.0)
    crown = np.outer(lift, lift).ravel()
    grid = np.arange(25).reshape(5, 5)
    rim = np.r_[grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]]
    back = len(uv) + np.arange(len(rim))
    skirt = np.column_stack([back, np.roll(back, -1), np.roll(rim, -1), rim])
    return (np.vstack([uv, uv[rim]]), np.r_[crown, np.zeros(len(rim))],
            np.vstack([geo.grid_faces(5, 5), skirt]))


_PRESS_UV, _CROWN, _PRESS_FACES = _press()


def _pressed_tile(B, frame, mid, half, z, tilt, col):
    origin, u, v, n = frame
    local = _PRESS_UV * half
    xy = mid + local
    # Slight differences in firing, tied to the already seeded colour of this tile.
    rise = 0.0056 + 0.010 * (col[1] - GREEN[1])
    depth = z + local @ tilt - 0.0018 + _CROWN * rise
    depth[25:] = -0.016
    verts = origin + u * xy[:, :1] + v * xy[:, 1:] + n * depth[:, None]
    faces = _PRESS_FACES if np.dot(np.cross(u, v), n) > 0 else _PRESS_FACES[:, ::-1]
    B.add(verts, faces, color=col * (0.72 + 0.30 * _CROWN[:, None]))


def tiled(B, rng, frame, ulim, vlim, size, gap, colour, offset=0.0, zfn=None, crack=0.05, missing=0.015,
          skip=None, pressed=None):
    su, sv = size
    nv = int(round((vlim[1] - vlim[0]) / sv))
    for j in range(nv):
        v0 = vlim[0] + j * sv
        shift = (offset * su) * (j % 2)
        nu = int((ulim[1] - ulim[0]) / su) + 2
        for i in range(-1, nu):
            u0 = ulim[0] + i * su + shift
            a, b = max(u0 + gap / 2, ulim[0]), min(u0 + su - gap / 2, ulim[1])
            if b - a < 0.02:
                continue
            c, d = v0 + gap / 2, v0 + sv - gap / 2
            if skip and skip((a + b) / 2, (c + d) / 2):
                continue
            if rng.random() < missing:
                continue
            poly = [V(a, c), V(b, c), V(b, d), V(a, d)]
            mid = V((a + b) / 2, (c + d) / 2)
            base = zfn(mid[0], mid[1]) if zfn else 0.0
            col = colour(i, j, mid)
            pieces = [poly]
            if rng.random() < crack:
                for _ in range(1 + (rng.random() < 0.35)):
                    p = mid + rng.uniform(-0.3, 0.3, 2) * (su, sv)
                    ang = rng.uniform(0, math.pi)
                    nrm = V(math.cos(ang), math.sin(ang))
                    new = []
                    for q in pieces:
                        for s in (1, -1):
                            half = _clip(q, p + nrm * s * 0.0012, nrm * s)
                            if len(half) >= 3:
                                new.append(half)
                    pieces = new
            for q in pieces:
                loose = len(pieces) > 1
                tilt = rng.normal(0, 0.018 if loose else 0.0022, 2)
                zz = base + rng.normal(0, 0.0016 if loose else 0.0007)
                tint = col * rng.uniform(0.9, 1.08)
                if pressed is not None and not loose:
                    _pressed_tile(pressed, frame, mid, V(b - a, d - c) * 0.5, zz, tilt, tint)
                else:
                    tile(B, q, frame, zz, tilt, tint)


def dado(B, rng, frame, a, b, height, skip=None, cap_row=True, paint=GREEN, pressed=None):
    """Glazed tiles from the floor to `height` between u = a and u = b of a wall frame."""
    def colour(i, j, mid):
        c = paint * rng.uniform(0.82, 1.14)
        if mid[1] < 0.16:
            c = V(0.045, 0.028, 0.018)
        return c

    top = height - 0.052 if cap_row else height
    tiled(B, rng, frame, (a, b), (0.0, 0.152), (0.30, 0.152), 0.004, colour, skip=skip, crack=0.12, missing=0.0)
    tiled(B, rng, frame, (a, b), (0.152, top), (0.152, 0.0777), 0.0038, colour, offset=0.5, skip=skip,
          crack=0.05, missing=0.014, pressed=pressed)
    if cap_row:
        tiled(B, rng, frame, (a, b), (height - 0.052, height), (0.152, 0.052), 0.003, colour, skip=skip,
              crack=0.04, missing=0.008, pressed=pressed)


def capping(root, name, p0, p1):
    """The rounded course along the top of a dado."""
    n = int(np.linalg.norm(np.subtract(p1, p0)) / 0.05) + 2
    v, q, t = geo.tube(np.linspace(p0, p1, n), 0.019, 14)
    geo.mesh_obj(name, v, q, t, color=np.tile((0.040, 0.075, 0.056), (len(v), 1)), mat=mats.tile_glaze(), parent=root)


def block(B, xa, xb, ya, yb, za, zb, color):
    """An axis-aligned box given by its faces (of door.Steel: with worn edges)."""
    if isinstance(B, Steel):
        return B.box((xa, ya, za), (xb, yb, zb), np.asarray(color, float))
    v, q = geo.box(((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2), (xb - xa, yb - ya, zb - za))
    B.add(v, q, color=color)


def peeling(root, rng, name, origin, u, v, n, ulim, height, paint, seed, hole=None, res=None, cutout=None, **kw):
    """Plaster with paint lifting off it (ruin.skin)."""
    ruin.skin(root, rng, name, origin, u, v, n, ulim, height, paint, seed, hole=hole, res=res, cutout=cutout, **kw)


# ---------------------------------------------------------------- the corridor itself

def _floor(root, rng):
    def colour(i, j, mid):
        c = np.where(((i + j) % 2 == 1)[:, None], V(0.285, 0.250, 0.172), V(0.046, 0.066, 0.052))
        c = np.where((np.abs(mid[:, 0]) > HALF - 0.17)[:, None], V(0.058, 0.031, 0.021), c)
        return c * rng.uniform(0.72, 1.15, (len(mid), 1))

    bend = lambda y0, slope, k: (lambda x: y0 + slope * x + 0.055 * np.sin(x * 4.1 + k) + 0.02 * np.sin(x * 11.0 + 2 * k))
    cracks = (bend(1.35, -0.28, 0.4), bend(4.05, 0.34, 1.7), bend(7.45, -0.42, 2.9), bend(11.6, 0.30, 4.0), bend(15.2, -0.25, 5.2))
    spots = ((-1.40, 2.95, 0.22, 0.34), (1.42, 6.05, 0.20, 0.42), (-1.38, 6.95, 0.26, 0.30), (0.62, 4.75, 0.12, 0.18), (1.32, 9.15, 0.30, 0.44),
             (-1.28, 12.8, 0.36, 0.52), (0.98, 14.9, 0.24, 0.30), (-0.30, 15.6, 0.17, 0.22), (1.35, 1.0, 0.20, 0.30))
    tilework.floor(root, 'corridor_tiles', rng, (-HALF, HALF), (Y0, END), _undulation, colour, WATER, _dragged, spots, cracks)
    x = np.linspace(-HALF - 0.02, HALF + 0.02, 250)
    y = np.linspace(Y0 - 0.02, END, 1560)
    X, Y = np.meshgrid(x, y, indexing='ij')
    p2 = np.stack([X, Y], axis=-1)
    d = tilework._loss(p2, spots, 70)
    Z = _undulation(X, Y) - 0.0048 + (geo.noise(p2, 55.0, 202) - 0.5) * 0.0022
    Z = Z - smoothstep(1.35, 1.0, d) * (0.0055 + 0.008 * (geo.fbm(p2, 14.0, 4, 206) - 0.4))        # the screed under lost tiles
    col = V(0.058, 0.048, 0.031) * (0.42 + 1.05 * geo.fbm(p2, 7.0, 4, 203))[..., None]
    geo.mesh_obj('corridor_grout', np.stack([X, Y, Z], axis=-1).reshape(-1, 3), geo.grid_faces(len(x), len(y)),
                 color=col.reshape(-1, 3), mat=ruin.rubbish('screed', 0.62), parent=root)
    v, q = geo.box((0, (Y0 + END) / 2, WATER), (2 * HALF, END - Y0, 0.0001))
    geo.mesh_obj('corridor_water', v, q[1:2], mat=mats.water(), parent=root, smooth=False)


def _level(x, y):
    return float(_undulation(np.array(float(x)), np.array(float(y))))


def _rubbish(root, rng):
    """Everything loose on the floor: thick along the walls and under what has come down, thin where they walk."""
    n = 15000
    edge = rng.random(n) < 0.86
    d = np.where(edge, 0.02 + np.abs(rng.normal(0, 0.13, n)) + 0.25 * rng.random(n) ** 6, rng.uniform(0.3, HALF, n))
    x = np.where(rng.random(n) < 0.5, -1, 1) * (HALF - np.minimum(d, HALF - 0.02))
    y = rng.uniform(Y0 + 0.05, Y1 - 0.05, n)
    size = np.clip(rng.pareto(2.6, n) * 0.0026 + 0.0011, 0.001, np.where(np.abs(x) > 1.12, 0.026, 0.0065))
    keep = ~((x > 0) & (y > DOOR0 - 0.05) & (y < DOOR1 + 0.05) & (np.abs(x) > 1.2) & (size > 0.006))
    x, y, size = x[keep], y[keep], size[keep]
    tones = np.array(((0.20, 0.178, 0.132), (0.125, 0.105, 0.072), (0.060, 0.045, 0.028), (0.055, 0.105, 0.078), (0.115, 0.045, 0.026), (0.19, 0.135, 0.085)))
    B = Builder()
    ruin.shards(B, rng, np.stack([x, y, _undulation(x, y)], axis=1), size, tones[rng.choice(6, len(x), p=(0.27, 0.27, 0.22, 0.08, 0.07, 0.09))],
                rng.uniform(0.2, 0.6, len(x)))
    # what came down with the ceiling: plaster in the middle, laths across it
    plaster = ((0.235, 0.210, 0.160), (0.190, 0.165, 0.120), (0.135, 0.112, 0.078), (0.215, 0.195, 0.140))
    ruin.heap(B, rng, (1.34, 9.12), 0.215, 1500, plaster, big=0.052, ground=_level(1.3, 9.1), squash=2.0)
    ruin.heap(B, rng, (-1.28, 13.0), 0.270, 2400, plaster, big=0.066, ground=_level(-1.25, 13.0), squash=2.0)
    ruin.heap(B, rng, (1.42, 4.25), 0.085, 260, plaster, big=0.020, ground=_level(1.4, 4.25), squash=2.6)
    ruin.heap(B, rng, (-1.42, 7.15), 0.11, 420, plaster, big=0.026, ground=_level(-1.4, 7.15), squash=2.6)
    B.object('corridor_rubble', ruin.rubbish(), root, smooth=False)
    K = Builder()
    slab_at = np.array([(-1.18, 12.75, 0.055), (-1.36, 13.32, 0.06), (1.38, 8.85, 0.045), (1.27, 9.42, 0.03), (-1.05, 13.25, 0.02)])
    slab_at[:, 2] += _undulation(slab_at[:, 0], slab_at[:, 1])
    ruin.shards(K, rng, slab_at, (0.17, 0.14, 0.125, 0.10, 0.09), (0.225, 0.200, 0.150), 0.11, tilt=0.30)
    K.object('corridor_slabs', ruin.rubbish(), root, smooth=False)
    L = Builder()
    for cx, cy, k, far in ((1.33, 9.1, 7, 0.10), (-1.25, 13.0, 13, 0.17)):
        for i in range(k):
            a = rng.normal(math.pi / 2, 0.55)
            l = rng.uniform(0.18, 0.62)
            c = V(cx + rng.normal(0, far), cy + rng.normal(0, 0.30), 0)
            e = V(math.cos(a), math.sin(a), 0) * l / 2
            pts = np.array([c - e, c, c + e])
            pts[:, 0] = np.clip(pts[:, 0], -HALF + 0.03, HALF - 0.03)
            pts[:, 2] = _level(cx, cy) + np.array((0.012, 0.045, 0.012)) + rng.uniform(0, 0.055, 3)
            path = catmull(pts, 12)
            T, N, S = geo.frames(path)
            vv, qq, tt, _, _ = geo.loft(path, N, S, 0.0130, 0.0032, 0.0032, 8, power=0.45)
            L.add(vv, qq, tt, color=V(0.115, 0.080, 0.046) * rng.uniform(0.5, 1.2))
    L.object('corridor_fallen_laths', ruin.timber(), root)
    # curls of paint under the walls they came off
    n = 3600
    d = 0.02 + np.abs(rng.normal(0, 0.17, n))
    side = np.where(rng.random(n) < 0.5, -1, 1)
    x, y = side * (HALF - np.minimum(d, 1.3)), rng.uniform(Y0 + 0.05, Y1 - 0.05, n)
    F = Builder()
    z = np.maximum(_undulation(x, y), WATER) + 0.0008
    big = np.abs(x) > 1.15
    for pick, tone, size in ((big, PAINT, (0.010, 0.042)), (~big, (0.20, 0.185, 0.13), (0.006, 0.018))):
        ruin.scraps(F, rng, np.stack([x, y, z], axis=1)[pick], np.array(tone) * 0.8, size)
    F.object('corridor_scraps', ruin.flake(), root)
    swept = {s: [(y - DOOR_W / 2, y + DOOR_W / 2) for t, y, _ in SIDE_DOORS if t == s] for s in (-1, 1)}
    swept[1].append((DOOR0, DOOR1))
    for s in (-1, 1):
        wreck.silt(root, 'corridor_silt%d' % s, s, HALF, (Y0 + 0.02, Y1 - 0.02), _undulation, 720 + s, swept[s])
    # leaves from the courtyard, fewer the further in
    n = 230
    y = 0.15 + 13.0 * rng.random(n) ** 2.1
    x = np.sign(rng.random(n) - 0.5) * (HALF - 0.04 - np.abs(rng.normal(0, 0.42, n)))
    x = np.clip(x, -HALF + 0.03, HALF - 0.03)
    wreck.leaves(root, 'corridor_leaves', rng, np.stack([x, y, _undulation(x, y)], axis=1), WATER)
    sheets = ((-1.18, 2.72, 0.4), (-0.98, 3.05, 1.9), (1.12, 2.35, 2.6), (1.22, 5.95, 0.9), (0.98, 6.45, 2.1), (-1.22, 7.35, 1.2), (-1.02, 9.35, 0.2),
              (-1.30, 9.75, 2.4), (1.18, 10.35, 0.6), (1.05, 7.75, 1.5), (-0.55, 5.35, 2.9), (0.72, 13.9, 0.8), (-0.85, 14.6, 2.0), (1.2, 15.8, 1.1), (0.35, 0.95, 0.5))
    wreck.papers(root, 'corridor_papers', rng, [(x, y, _level(x, y), a) for x, y, a in sheets], WATER)
    at = [(px + rng.normal(0, rx * 0.5), py + rng.normal(0, ry * 0.5)) for px, py, rx, ry, _ in POOLS for _ in range(4)]
    at += [(rng.choice((-1, 1)) * (HALF - 0.12 - abs(rng.normal(0, 0.22))), rng.uniform(0.8, Y1 - 0.8)) for _ in range(20)]
    at = [(min(max(x, -HALF + 0.08), HALF - 0.08), y) for x, y in at if _level(x, y) < 0.0]
    wreck.drowned_feathers(root, 'corridor_feathers', rng, at, WATER)


def _segments(side):
    """The runs of wall between its doors."""
    runs = []
    for a, b in (((Y0, Y1),) if side < 0 else ((Y0, DAY0), (DAY1, Y1))):
        cuts = [(y - DOOR_W / 2 - 0.074, y + DOOR_W / 2 + 0.074) for s, y, _ in SIDE_DOORS if s == side and a <= y <= b]
        edges = [a] + [e for c in cuts for e in c] + [b]
        runs += list(zip(edges[::2], edges[1::2]))
    return runs


def _tilewall(root, name, rng, side, a, b, height, seed, cap=True, x=HALF):
    frame = (V(side * x, 0, 0), V(0, 1, 0), V(0, 0, 1), V(-side, 0, 0))
    spots = [q for q in BARE[side] if a - 0.1 < q[0] < b + 0.1]
    lost = tilework.wall(root, name, rng, frame, a, b, height, GREEN, seed, spots, _weep(side), _rub(), cap=cap)
    tilework.fallen(root, name + '_down', rng, lost, lambda s, d: (side * (x - d), float(np.clip(s, Y0 + 0.05, Y1 - 0.08))), _level)


def _walls(root, rng):
    mortar = Builder()
    for side in (-1, 1):
        n = V(-side, 0, 0)
        for k, (c, d) in enumerate(_segments(side)):
            _tilewall(root, 'corridor_dado%d_%d' % (side, k), rng, side, c, d, DADO, 730 + 20 * (side + 1) + k)
            x = side * (HALF - 0.004)
            capping(root, 'corridor_cap%d_%d' % (side, k), (x, c, DADO + 0.016), (x, d, DADO + 0.016))
            xa, xb = sorted((side * (HALF + 0.030), side * (HALF + 0.112)))
            block(mortar, xa, xb, c, d, 0.0, DADO, (0.075, 0.062, 0.040))
        doors = [(y - DOOR_W / 2, y + DOOR_W / 2) for s, y, _ in SIDE_DOORS if s == side]
        for part, (a, b) in enumerate(((Y0, Y1),) if side < 0 else ((Y0, DAY0), (DAY1, Y1))):
            peeling(root, rng, 'corridor_upper%d_%d' % (side, part), V(side * HALF, 0, DADO), V(0, 1, 0), V(0, 0, 1),
                    n, (a, b), HEIGHT - DADO, PAINT, seed=210 + side,
                    hole=lambda U, Vv: np.logical_or.reduce(
                        [(U > c - 0.05) & (U < d + 0.05) & (Vv < DOOR_H + 0.06 - DADO) for c, d in doors]),
                    weep=_weep(side, DADO))
    mortar.object('corridor_mortar', mats.vcol('mortar', 0.85, 150.0, 0.003), root, smooth=False)
    over = (V(-HALF, 0, HEIGHT), V(0, 1, 0), V(1, 0, 0), V(0, 0, -1))
    holes = [ruin.ragged(c, r, seed) for c, r, seed in HOLES]
    peeling(root, rng, 'corridor_ceiling', *over, (Y0, Y1), 2 * HALF, (0.235, 0.215, 0.155), seed=215, under='lath',
            hole=ruin.either(*holes), rim=0.019, res=0.0120, flakes=75)
    for k, ((c, r, _), inside) in enumerate(zip(HOLES, holes)):
        ruin.lath(root, rng, 'corridor_hole%d' % k, *over, c, r, inside, wires=2 + k)


def _marks(root, rng):
    """Gouges in the plaster and the glaze, and somebody's count of the days."""
    B, T = Builder(), Builder()
    pale, dark = dict(under=(0.055, 0.044, 0.028), burr=(0.330, 0.300, 0.225)), dict(under=(0.020, 0.015, 0.009), burr=(0.26, 0.235, 0.175))
    for side in (-1, 1):
        plaster = ruin.on_skin((side * HALF, 0, DADO), (0, 1, 0), (0, 0, 1), (-side, 0, 0), HEIGHT - DADO, 210 + side)
        glazed = lambda uv, side=side: (np.stack([np.full(len(uv), side * (HALF - 0.0040)), uv[:, 0], uv[:, 1]], axis=1),
                                        np.tile(V(-side, 0, 0), (len(uv), 1)))
        for s, y, _ in SIDE_DOORS:
            if s != side:
                continue
            for way in (-1, 1):                          # hauled through the doorway, holding on to the wall beside it
                for _ in range(rng.integers(0, 3)):
                    l, up = rng.uniform(0.22, 0.55), rng.uniform(0.10, 0.55)
                    st = [np.stack([y + way * (DOOR_W / 2 + 0.10 + l + q[:, 1]), up + q[:, 0] + 0.40 * q[:, 1]], axis=1)
                          for q in ruin.gouges(rng, (0, 0), l, slope=rng.normal(0, 0.15), gap=rng.uniform(0.022, 0.030))]
                    st = [q[(q[:, 0] > Y0 + 0.05) & (q[:, 0] < Y1 - 0.05) & (q[:, 1] > 0.04)] for q in st]
                    ruin.score(B, rng, [q for q in st if len(q) > 3], plaster, width=0.0060, **pale)
                if rng.random() < 0.6:
                    st = ruin.gouges(rng, (y + way * (DOOR_W / 2 + rng.uniform(0.13, 0.22)), rng.uniform(0.95, 1.25)), rng.uniform(0.25, 0.6),
                                     slope=rng.normal(0, 0.10), gap=0.025)
                    ruin.score(T, rng, st, glazed, width=0.0034, **dark)
        # dragged the last metres to the isolation cell
        for z in ((0.98, 1.20) if side < 0 else (1.08,)):
            for k in range(4):
                s = np.linspace(0, 1, 30)
                q = np.stack([18.35 + s * 1.5, z + 0.026 * k - 0.22 * s ** 1.6 + 0.012 * np.sin(s * 14 + k * 0.4)], axis=1)
                ruin.score(T, rng, [q], glazed, width=0.0042, **dark)
        # the count: fives, row under row, giving up half way
        for y0, z0, cols, rows in (((2.76, 0.66, 4, 4), (8.76, 0.62, 3, 5)) if side < 0 else ((5.96, 0.64, 4, 4),)):
            strokes = []
            for r in range(rows):
                for c in range(cols if r < rows - 1 else cols // 2 + 1):
                    ox, oz = y0 + c * 0.128 + rng.normal(0, 0.005), z0 - r * 0.120 + rng.normal(0, 0.006)
                    five = [np.stack([ox + k * 0.0205 + rng.normal(0, 0.002) + rng.normal(0, 0.005) * np.linspace(0, 1, 5),
                                      oz + np.linspace(0, -rng.uniform(0.066, 0.088), 5)], axis=1) for k in range(4)]
                    five.append(np.array([(ox - 0.014, oz - 0.066), (ox + 0.036, oz - 0.042), (ox + 0.078, oz - 0.014)]))
                    strokes += five if (r, c) != (rows - 1, cols // 2) else five[:3]
            ruin.score(B, rng, strokes, plaster, width=0.0072, under=(0.017, 0.012, 0.008), burr=(0.330, 0.300, 0.225), deep=0.0024, taper=0.02)
    # both posts of the day-room doorway: what they caught hold of on the way in
    steel = dict(width=0.0070, under=(0.030, 0.014, 0.007), burr=(0.330, 0.285, 0.205), deep=0.0015)
    for y, inward in ((DOOR0, 1), (DOOR1, -1)):
        flat = lambda uv, y=y: (np.stack([np.full(len(uv), HALF - 0.0352), y + uv[:, 0], uv[:, 1]], axis=1), np.tile(V(-1, 0, 0), (len(uv), 1)))
        reveal = lambda uv, y=y, inward=inward: (np.stack([HALF - 0.035 + uv[:, 0], np.full(len(uv), y + inward * 0.0702), uv[:, 1]], axis=1),
                                                 np.tile(V(0, inward, 0), (len(uv), 1)))
        for z, l, lean in ((1.58, 0.52, 0.03), (1.06, 0.30, -0.05), (0.62, 0.24, 0.06)):
            st = ruin.gouges(rng, (rng.normal(0, 0.012), z + rng.normal(0, 0.05)), l, slope=lean, gap=0.027)
            ruin.score(T, rng, [q[np.abs(q[:, 0]) < 0.062] for q in st if (np.abs(q[:, 0]) < 0.062).sum() > 3], flat, **steel)
        deep = FAR - HALF + 0.07
        for z, l, lean in ((1.42, 0.60, 0.16), (1.18, 0.42, 0.05), (0.80, 0.36, -0.10)):
            st = ruin.gouges(rng, (deep * rng.uniform(0.25, 0.6), z + rng.normal(0, 0.05)), l, slope=lean, gap=0.030)
            ok = [q[(q[:, 0] > 0.012) & (q[:, 0] < deep - 0.012)] for q in st]
            ruin.score(T, rng, [q for q in ok if len(q) > 3], reveal, **steel)
    B.object('corridor_gouges', ruin.rubbish('scored', 0.55), root)
    T.object('corridor_tile_gouges', ruin.rubbish('scored', 0.55), root)


def _screen(root, rng):
    """The day-room side of the corridor: a tiled half wall, iron bars above, the double-width doorway."""
    hw = Hardware(90)
    iron, wood, core = Steel(), Builder(), Builder()
    bar_paint = (0.030, 0.036, 0.030)
    for part, (a, b) in enumerate(((DAY0 + 0.07, DOOR0 - 0.07), (DOOR1 + 0.07, DAY1 - 0.07))):
        for x, nx in ((HALF, -1.0), (FAR, 1.0)):
            frame = (V(x, 0, 0), V(0, 1, 0), V(0, 0, 1), V(nx, 0, 0))
            name = 'corridor_dwarf%d_%d' % (part, int(nx) + 1)
            if nx < 0:
                _tilewall(root, name, rng, 1, a, b, 0.851, 790 + part, cap=False)
            else:
                B = Builder()
                dado(B, rng, frame, a, b, 0.851, cap_row=False)
                B.object(name, mats.tile_glaze(), root, smooth=False)
        block(core, HALF + 0.030, FAR - 0.012, a, b, 0.0, 0.851, (0.075, 0.062, 0.040))
        block(wood, HALF - 0.045, FAR + 0.045, a - 0.02, b + 0.02, 0.851, 0.885, (0.080, 0.045, 0.022))
        block(wood, HALF - 0.025, FAR + 0.025, a - 0.02, b + 0.02, 0.885, 0.925, (0.095, 0.052, 0.024))
        xm = (HALF + FAR) / 2
        n = int(round((b - a) / 0.235))
        ys = a + (np.arange(n) + 0.5) * (b - a) / n
        for y in ys:
            v, q, t = geo.tube(np.array([(xm, y, 0.92), (xm, y, HEIGHT + 0.01)]), 0.0115, 12)
            iron.add(v, q, t, color=bar_paint, wear=0.22 + 0.55 * np.exp(-((v[:, 2] - 1.25) / 0.28) ** 2))      # hands
        for z in (1.95, 2.62):
            block(iron, xm - 0.020, xm + 0.020, a, b, z - 0.024, z + 0.024, bar_paint)
            for y in ys:
                hw.rivet(V(xm - 0.021, y, z), (-1, 0, 0), 0.010)
    for y in (DAY0, DOOR0, DOOR1, DAY1):
        block(iron, HALF - 0.035, FAR + 0.035, y - 0.07, y + 0.07, 0.0, HEIGHT, (0.045, 0.062, 0.048))
        for z in (0.25, 1.35, 2.45):
            for x, nx in ((HALF - 0.036, -1), (FAR + 0.036, 1)):
                hw.rivet(V(x, y - 0.04, z), (nx, 0, 0), 0.010)
                hw.rivet(V(x, y + 0.04, z), (nx, 0, 0), 0.010)
    block(iron, HALF - 0.02, FAR + 0.02, DOOR0 + 0.07, DOOR1 - 0.07, 2.52, 2.60, (0.045, 0.062, 0.048))
    block(core, HALF + 0.005, FAR - 0.005, DOOR0 + 0.07, DOOR1 - 0.07, 2.60, HEIGHT, (0.17, 0.19, 0.12))
    # closes the gap up to the day room's higher ceiling
    block(core, HALF + 0.012, FAR, DAY0 - 0.15, DAY1 + 0.15, HEIGHT + 0.012, shots.DAYROOM['height'] + 0.05,
          (0.12, 0.13, 0.09))
    block(wood, HALF - 0.01, FAR + 0.01, DOOR0 + 0.07, DOOR1 - 0.07, -0.012, 0.006, (0.13, 0.085, 0.035))
    iron.object('corridor_screen', root, local=False)
    wood.object('corridor_screen_wood', ruin.timber(True), root, smooth=False)
    core.object('corridor_screen_core', mats.vcol('plasterpaint', 0.62, 90.0, 0.003), root, smooth=False)
    hw.emit('corridor_screen_hw', root)
    # the sign, read from the corridor
    yc = (DOOR0 + DOOR1) / 2
    B = Builder()
    block(B, HALF - 0.040, HALF - 0.004, yc - 0.52, yc + 0.52, 2.70, 2.98, (0.014, 0.022, 0.018))
    B.object('corridor_daysign', mats.vcol('card', 0.55, 300.0, 0.0006), root, smooth=False)
    lettering(root, 'corridor_daysign_text', 'DAY ROOM', 0.15, (HALF - 0.040, yc, 2.84), (0, -1, 0),
              (0.62, 0.56, 0.38), max_width=0.92)


def _transom(root, jamb, half, sill, head, paint):
    """Recessed borrowed light above the isolation sign, closed at the back on the cell side."""
    left, right = -half + 0.04, half - 0.04
    bottom, top = sill + 0.026, head - 0.026
    for a, b in ((-half - 0.022, left), (right, half + 0.022)):
        block(jamb, a, b, Y1 - 0.025, Y1 + 0.23, bottom, top, paint)
    block(jamb, -half - 0.022, half + 0.022, Y1 - 0.052, Y1 + 0.23, sill - 0.022, bottom, paint)
    block(jamb, -half - 0.022, half + 0.022, Y1 - 0.025, Y1 + 0.23, top, head + 0.022, paint)
    for x in np.linspace(left, right, 9)[1:-1]:
        v, q, t = geo.tube(np.array([(x, Y1, bottom), (x, Y1, top)]), 0.014, 10)
        jamb.add(v, q, t, color=(0.022, 0.024, 0.021))

    # Diffuse sky behind rain-streaked glass. The area light sits inside the reveal, behind the bars.
    tree = mats.Tree('corridor_transom')
    p = tree.attr('rest').outputs['Vector']
    sky = tree.mix(tree.noise(p, 2.5, 3), (0.095, 0.17, 0.33), (0.24, 0.39, 0.69))
    rain = tree.noise(tree.vmath('MULTIPLY', p, (36.0, 1.0, 2.5)), 1.0, 3)
    sky = tree.vmath('MULTIPLY', sky, tree.ramp(rain, 0.36, 0.68, 0.82, 1.07))
    tree.surface(tree.n('Emission', None, Color=sky, Strength=1.6))
    z = (sill + head) / 2
    v, q = geo.box((0, Y1 + 0.21, z), (2 * half, 0.004, head - sill))
    geo.mesh_obj('corridor_transom', v, q[2:3], mat=tree.m, parent=root, smooth=False)
    glow = light('corridor_transom_light', 'AREA', (0, Y1 + 0.112, z), 21.0, MOON, root,
                 target=(0, 8.0, 0.5), size=1.18)
    glow.data.shape = 'RECTANGLE'
    glow.data.size_y = 0.27


def _end(root, rng):
    """The end wall: dark tile, the cell's doorway and frame, its sign, and a skylight just short of it."""
    half, top = shots.CELL['door_half'], shots.CELL['door_height']
    frame = (V(0, Y1, 0), V(1, 0, 0), V(0, 0, 1), V(0, -1, 0))
    mortar, jamb = Builder(), Steel()
    for part, (a, b) in enumerate(((-HALF, -half - 0.07), (half + 0.07, HALF))):
        spots = [q for q in ((-1.15, 0.72, 0.22, 0.26), (1.22, 0.35, 0.22, 0.22), (0.85, 1.10, 0.13, 0.12)) if a < q[0] < b]
        lost = tilework.wall(root, 'corridor_end_dado%d' % part, rng, frame, a, b, DADO, GREEN, 780 + part, spots, rub=_rub())
        tilework.fallen(root, 'corridor_end_down%d' % part, rng, lost, lambda s, d: (float(np.clip(s, -HALF + 0.05, HALF - 0.05)), Y1 - d),
                        _level, limit=0.30)
        capping(root, 'corridor_end_cap%d' % part, (a, Y1 - 0.004, DADO + 0.016), (b, Y1 - 0.004, DADO + 0.016))
        block(mortar, a, b, Y1 + 0.030, END - 0.002, 0.0, HEIGHT, (0.075, 0.062, 0.040))
    span, sill, head = half + 0.07, 2.735, HEIGHT - 0.055
    block(mortar, -span, span, Y1 + 0.012, END - 0.002, top + 0.09, sill, (0.075, 0.062, 0.040))
    block(mortar, -span, span, Y1 + 0.012, END - 0.002, head, HEIGHT, (0.075, 0.062, 0.040))
    block(mortar, -span, span, Y1 + 0.23, END - 0.002, sill, head, (0.075, 0.062, 0.040))
    mortar.object('corridor_end_mortar', mats.vcol('mortar', 0.85, 150.0, 0.003), root, smooth=False)
    peeling(root, rng, 'corridor_end_upper', V(0, Y1, DADO), V(1, 0, 0), V(0, 0, 1), V(0, -1, 0), (-HALF, HALF),
            HEIGHT - DADO, PAINT, seed=217,
            hole=lambda U, Vv: (np.abs(U) < half + 0.07) & (Vv < top + 0.1 - DADO),
            cutout=lambda U, Vv: (np.abs(U) < span) & (Vv > sill - DADO) & (Vv < head - DADO))
    paint = (0.040, 0.052, 0.044)
    _transom(root, jamb, span, sill, head, paint)
    for xa, xb in ((-half - 0.085, -half), (half, half + 0.085)):
        block(jamb, xa, xb, Y1 - 0.035, END, 0.0, top + 0.01, paint)
    block(jamb, -half - 0.085, half + 0.085, Y1 - 0.035, END, top + 0.01, top + 0.11, paint)
    block(jamb, -half, half, Y1 - 0.02, END, -0.012, 0.005, (0.07, 0.06, 0.045))
    run = lambda p: 0.75 * np.exp(-((np.abs(p[:, 0]) - half - 0.02) / 0.05) ** 2) * smoothstep(top + 0.05, top - 0.1, p[:, 2]) * smoothstep(0.2, 1.9, p[:, 2])
    jamb.object('corridor_celljamb', root, weep=run, rub=lambda p: 0.6 * np.exp(-((p[:, 2] - RUB_Z) / 0.16) ** 2), local=False)
    B = Builder()
    block(B, -0.52, 0.52, Y1 - 0.030, Y1 - 0.004, 2.40, 2.66, (0.014, 0.018, 0.016))
    B.object('corridor_isosign', mats.vcol('card', 0.55, 300.0, 0.0006), root, smooth=False)
    lettering(root, 'corridor_isosign_text', 'ISOLATION', 0.15, (0.0, Y1 - 0.030, 2.53), (1, 0, 0),
              (0.62, 0.56, 0.38), max_width=0.94)
    # skylight: the cold light that lies along the wet floor
    ys = Y1 - 1.8
    v, q = geo.box((0, ys, HEIGHT - 0.030), (0.80, 1.00, 0.004))
    geo.mesh_obj('corridor_skylight', v, q, mat=mats.emission('night', 0.18, 0.30, 0.55, 1.6), parent=root,
                 smooth=False)
    bars = Builder()
    for x in np.linspace(-0.40, 0.40, 6):
        v, q, t = geo.tube(np.array([(x, ys - 0.52, HEIGHT - 0.052), (x, ys + 0.52, HEIGHT - 0.052)]), 0.012, 8)
        bars.add(v, q, t, color=(0.02, 0.02, 0.02))
    for y in (ys - 0.51, ys, ys + 0.51):
        block(bars, -0.44, 0.44, y - 0.022, y + 0.022, HEIGHT - 0.075, HEIGHT - 0.035, (0.02, 0.02, 0.02))
    bars.object('corridor_skylight_bars', mats.rust(), root, smooth=False)
    # Split the existing 70 W between the long throw and the original pool reflected in the water.
    light('end_moon', 'AREA', (0, ys, HEIGHT - 0.10), 49.0, MOON, root, target=(0, ys - 2.6, 0.0), size=0.7)


def card(root, key, side, y, lines):
    """A patient card in a brass frame on a bracket, turned a little to whoever comes down the corridor."""
    index = int(key[-1])
    hw = Hardware(400 + index)
    yaw = math.radians(20)
    normal = V(-side * math.sin(yaw), -math.cos(yaw), 0)
    up = V(0, 0, 1)
    right = norm(np.cross(up, normal))
    w, h = 0.62, 0.46
    c = V(side * shots.CARD_X, y, shots.CARD_Z)
    rot = np.stack([right, up, np.cross(right, up)], axis=1)
    v, q = geo.box((0, 0, 0), (w, h, 0.012), rot=rot)
    geo.mesh_obj(key, v + c - normal * 0.006, q, color=np.tile((0.58, 0.52, 0.36), (8, 1)),
                 mat=mats.vcol('card', 0.55, 300.0, 0.0006), parent=root, smooth=False)

    def corner(a, b):
        return c + right * a * (w / 2 + 0.008) + up * b * (h / 2 + 0.008) + normal * 0.006

    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
        hw.wire(np.array([corner(*a), corner(*b)]), 0.011, sides=10)
    for a in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        hw.rivet(c + right * a[0] * (w / 2 - 0.022) + up * a[1] * (h / 2 - 0.022) + normal * 0.002, normal, 0.010)
    _card_bracket(root, hw, key, side, c, right, normal, w, h)
    ink, red =(0.016, 0.011, 0.008), (0.16, 0.020, 0.014)
    lettering(root, key + '_head', lines[0], 0.058, c + up * 0.150, right, red, max_width=w - 0.09)
    for i, text in enumerate(lines[1:]):
        lettering(root, key + '_line%d' % i, text, 0.073, c + up * (0.025 - i * 0.100), right, ink,
                  max_width=w - 0.07)
    B = Builder()
    v, q = geo.box((0, 0, 0), (w - 0.13, 0.005, 0.001), rot=rot)
    B.add(v + c + up * 0.103 + normal * 0.0015, q, color=red)
    B.object(key + '_rule', mats.vcol('ink', 0.75, 300.0, 0.0008), root, smooth=False)
    hw.emit(key + '_hw', root)
    _card_lamp(root, key, c, right, normal, up, h)


def _card_lamp(root, key, c, right, normal, up, h):
    """A tin hood on a bent arm above the card, throwing its light down it."""
    B = Builder()
    top = c + up * (h / 2 + 0.085) - normal * 0.012
    mouth = c + up * (h / 2 + CARD_LAMP[0]) + normal * CARD_LAMP[1]
    aim = norm(c - up * 0.10 - mouth)
    v, q, t = geo.tube(catmull([top, top + up * 0.12 + normal * 0.03, mouth - aim * 0.10 + up * 0.06, mouth - aim * 0.075], 26), 0.0065, 10)
    B.add(v, q, t, color=(0.040, 0.036, 0.028))
    a = norm(np.cross(aim, right))
    th = np.linspace(0, geo.TAU, 40, endpoint=False)
    prof = ((0.016, -0.085), (0.024, -0.080), (0.030, -0.045), (0.058, 0.0), (0.0565, 0.001), (0.028, -0.043), (0.004, -0.070))
    ring = np.array([[mouth + aim * z + (right * math.cos(k) + a * math.sin(k)) * r for k in th] for r, z in prof])
    B.add(ring.reshape(-1, 3), geo.grid_faces(len(prof), 40, True), color=(0.050, 0.070, 0.055))
    B.object(key + '_hood', ruin.rusted(), root)
    v, q = geo.ellipsoid(mouth - aim * 0.030, (0.013, 0.013, 0.013), nu=12, nv=16)
    geo.mesh_obj(key + '_lampbulb', v, q, mat=mats.emission('cardlamp', 1.0, 0.80, 0.52, 9.0), parent=root)
    lamp = light(key + '_light', 'SPOT', tuple(mouth - aim * 0.008), CARD_LAMP[2], WARM, root, target=tuple(c - up * 0.10), size=0.028,
                 spot=math.radians(118), blend=0.75)
    lamp.data.use_custom_distance = False


def _card_bracket(root, hw, key, side, c, right, normal, w, h):
    """An iron sign bracket, all of it where the camera can see it: a bolted plate on the wall, a braced arm
    over the card, two straps the card hangs from, and two stays at its wall-side edge."""
    B = Builder()
    iron = (0.045, 0.042, 0.034)
    top = h / 2 + 0.008
    out = right * side                                   # along the card toward its wall
    edge = c + out * (w / 2 + 0.008) - normal * 0.012
    wall_y = edge[1] - 0.012

    def rod(a, b, r=0.017):
        v, q, t = geo.tube(np.array([a, b], float), r, 12, up=(0, 1, 0))
        B.add(v, q, t, color=iron)

    z_arm = c[2] + top + 0.075
    face = side * (HALF - 0.012)
    block(B, face - 0.022, face + 0.022, wall_y - 0.042, wall_y + 0.042, c[2] - h / 2 - 0.12, z_arm + 0.27, iron)
    for z in (c[2] - h / 2 - 0.085, z_arm + 0.235, z_arm + 0.055):
        hw.rivet(V(face - side * 0.024, wall_y, z), (-side, 0, 0), 0.022)
    start = V(face, wall_y, z_arm)
    elbow = V(edge[0], edge[1], z_arm)
    tip = c - out * (w / 2 - 0.09) - normal * 0.012 + V(0, 0, top + 0.075)
    rod(start, elbow)
    rod(elbow, tip)
    rod(V(face, wall_y, z_arm + 0.23), elbow + (tip - elbow) * 0.55, 0.012)      # the brace
    v, q = geo.ellipsoid(tuple(tip), (0.028, 0.028, 0.028), nu=10, nv=14)
    B.add(v, q, color=(0.30, 0.22, 0.08))
    for s in (-0.30, 0.30):                              # the straps it hangs from
        p = c + right * s * w - normal * 0.006
        rod(V(p[0], p[1], c[2] + top - 0.012), V(p[0], p[1], z_arm + 0.010), 0.011)
        hw.rivet(V(p[0], p[1], c[2] + top) + normal * 0.012, normal, 0.016)
    for dz in (0.15, -0.15):                             # stays from the plate to the frame's edge
        rod(V(face, wall_y, c[2] + dz), edge + V(0, 0, dz), 0.015)
        hw.rivet(edge + V(0, 0, dz) + normal * 0.022, normal, 0.014)
    B.object(key + '_bracket', mats.rust(), root, smooth=False)


def _pipes(root):
    B = Builder()
    col = (0.075, 0.095, 0.075)
    for x, z, r in ((-1.45, 3.07, 0.048), (-1.30, 3.12, 0.030), (1.45, 3.02, 0.022), (1.52, 3.10, 0.015)):
        path = np.stack([np.full(240, x), np.linspace(Y0, Y1, 240), np.full(240, z)], axis=1)
        path[:, 2] += (geo.noise(path, 0.9, 41) - 0.5) * 0.012
        v, q, t = geo.tube(path, r, 18)
        B.add(v, q, t, color=col)
        for y in np.arange(0.4, Y1, 1.35):
            v, q, t = geo.tube(np.array([(x, y - 0.035, z), (x, y + 0.035, z)]), r * 1.28, 18)
            B.add(v, q, t, color=col)
            wall = math.copysign(HALF, x)
            v, q = geo.box(((x + wall) / 2, y + 0.07, z), (abs(wall - x), 0.018, 0.012))
            B.add(v, q, color=col)
    for x, y in ((-1.555, 6.72), (1.555, 4.20)):
        s = math.copysign(1, x)
        path = catmull([(x, y, 0.0), (x, y, 1.6), (x, y, 2.90), (x - s * 0.05, y, 3.04), (x - s * 0.11, y, 3.07)], 50)
        v, q, t = geo.tube(path, 0.024, 16)
        B.add(v, q, t, color=col)
        for z in (0.35, 1.9):
            v, q, t = geo.tube(np.array([(x, y, z - 0.03), (x, y, z + 0.03)]), 0.032, 16)
            B.add(v, q, t, color=col)
    B.object('corridor_pipes', mats.rust(), root)
    _lagging(root)


def _lagging(root):
    """What is left of the plaster-and-canvas lagging on the big pipe, its torn ends hanging, and the crust of lime
    under every joint that weeps."""
    rng = np.random.default_rng(47)
    W, R, C = Builder(), Builder(), Builder()
    x, z = -1.45, 3.07
    for a, b in ((0.25, 2.55), (4.95, 6.45), (7.75, 9.70), (10.6, 12.2), (13.95, 15.0), (15.9, 19.6)):
        n = int((b - a) / 0.012)
        y = np.linspace(a, b, n)
        path = np.stack([np.full(n, x), y, np.full(n, z)], axis=1)
        path[:, 2] += (geo.noise(path, 0.9, 41) - 0.5) * 0.012
        v, q, _ = geo.tube(path, 0.066, 40, caps=False)
        th = np.tile(np.linspace(0, geo.TAU, 40, endpoint=False), n)
        yy = np.repeat(y, 40)
        p = np.stack([yy, np.cos(th) * 0.066, np.sin(th) * 0.066], axis=-1)
        wrap = np.abs(((yy * 11 + th / geo.TAU) % 1.0) - 0.5) * 2          # bandage laid on in a spiral
        lift = 0.007 * smoothstep(0.80, 1.0, wrap) + (geo.fbm(p, 16.0, 4, 48) - 0.5) * 0.014
        centre = np.repeat(path, 40, axis=0)
        v = centre + (v - centre) * (1 + lift / 0.066)[:, None]
        end = np.minimum(yy - a, b - yy) - 0.05 * geo.noise(p, 9.0, 49) * 2.4
        hole = geo.fbm(p, 3.4, 4, 50) > 0.63
        gone = (end < 0.0) | hole
        q = q[~gone[q].any(1)]
        tone = V(0.225, 0.205, 0.155) * (0.30 + 1.15 * geo.fbm(p, 5.0, 5, 51))[:, None]
        W.add(v, q, color=tone)
        for at in (a + 0.05, b - 0.05, rng.uniform(a, b)):                # a strip of bandage unwinding
            l, w = rng.uniform(0.14, 0.52), rng.uniform(0.018, 0.034)
            s = np.linspace(0, 1, 26)
            p = np.stack([x + 0.062 + 0.02 * np.sin(s * 5 + at) * s, at + 0.05 * np.sin(s * 3.1 + at * 2) * s, z - 0.02 - l * s], axis=1)
            twist = 1.5 * s * math.sin(at * 7)
            d = np.stack([np.sin(twist), np.cos(twist), 0 * s], axis=1) * (w * (1 - 0.5 * geo.noise(p, 60.0, 52)) / 2)[:, None]
            R.add(np.stack([p - d, p, p + d], axis=1).reshape(-1, 3), geo.grid_faces(26, 3), color=V(0.20, 0.175, 0.125) * rng.uniform(0.4, 1.0))
    for side in (-1, 1):
        for y, wide, much, top in LEAKS[side]:
            if top < 2.0:
                continue
            px, pz, pr = (-1.45, 3.07, 0.050) if side < 0 else (1.45, 3.02, 0.024)
            for _ in range(int(16 * much)):
                yy, a = y + rng.normal(0, 0.035), rng.normal(-math.pi / 2, 0.8)
                r, l = rng.uniform(0.004, 0.013), abs(rng.normal(0, 0.030)) + 0.006
                c = V(px + pr * math.cos(a), yy, pz + pr * math.sin(a) - l * 0.6)
                v, q = geo.ellipsoid(c, (r, r, l), nu=9, nv=11)
                C.add(v + (geo.noise(v, 190.0, 53)[:, None] - 0.5) * 0.004, q, color=V(0.36, 0.30, 0.20) * rng.uniform(0.35, 1.0))
    W.object('corridor_lagging', ruin.rubbish('lagging', 0.92), root)
    R.object('corridor_lagging_rags', ruin.rubbish('lagging', 0.92), root)
    C.object('corridor_limescale', ruin.rubbish('lime', 0.55), root)


def radiator(root, x, y, yaw=0.0, name='radiator'):
    """Cast iron, nine columns; runs 0.5 m from (x, y) along +y turned by `yaw`."""
    B = Builder()
    col = (0.20, 0.19, 0.14)
    R = geo.rot_z(yaw)
    at = V(x, y, 0)

    def add(v, q, t=None):
        B.add(v @ R.T + at, q, t, color=col)

    for k in range(9):
        yy = k * 0.062
        for dx in (-0.032, 0.032):
            add(*geo.tube(catmull([(dx, yy, 0.13), (dx, yy, 0.40), (dx, yy, 0.66)], 20), 0.0215, 12))
        for z in (0.15, 0.64):
            add(*geo.ellipsoid((0, yy, z), (0.056, 0.027, 0.036), nu=10, nv=14))
    for z in (0.15, 0.64):
        add(*geo.tube(np.array([(0, -0.03, z), (0, 0.53, z)]), 0.018, 12))
    for yy in (0.03, 0.47):
        add(*geo.tube(np.array([(0, yy, 0.0), (0, yy, 0.13)]), 0.016, 10))
    B.object(name, mats.rust(), root)


def wheel(root, centre, lean, yaw, r=0.255, spokes=20, bent=True, name='wheel'):
    """The motif: a bicycle wheel, its XZ plane turned by `yaw` and tipped by `lean`."""
    R = geo.rot_z(yaw) @ geo.rot_x(lean)

    def w(p):
        return p @ R.T + centre

    tyre, rim, spoke = Builder(), Builder(), Builder()
    t = np.linspace(0, geo.TAU, 90)
    for radius, thick, B, col in ((r, 0.021, tyre, (0.008, 0.008, 0.007)), (r - 0.024, 0.011, rim, (0.30, 0.17, 0.07))):
        path = np.stack([radius * np.cos(t), 0 * t, radius * np.sin(t)], axis=1)
        v, q, tr = geo.tube(w(path), thick, 14, caps=False)
        B.add(v, q, tr, color=col)
    for k in range(spokes):
        a = k / spokes * geo.TAU
        hub = np.array((0.018 * math.cos(a + 1.2), 0.016 * (-1) ** k, 0.018 * math.sin(a + 1.2)))
        out = np.array(((r - 0.03) * math.cos(a), 0, (r - 0.03) * math.sin(a)))
        if bent and k == 7:
            out = out * 0.55 + np.array((0.03, 0.05, -0.02))
        v, q, tr = geo.tube(w(np.array([hub, out])), 0.0021, 6)
        spoke.add(v, q, tr, color=(0.35, 0.30, 0.22))
    v, q, tr = geo.tube(w(np.array([(0, -0.045, 0), (0, 0.045, 0)])), 0.019, 14)
    spoke.add(v, q, tr, color=(0.20, 0.14, 0.08))
    tyre.object(name + '_tyre', mats.vcol('rubber', 0.6, 300.0, 0.001), root)
    rim.object(name + '_rim', mats.rust(), root)
    spoke.object(name + '_spokes', mats.vcol('spokes', 0.3, 300.0, 0.0003, metal=0.9), root)


def hanging_lamp(parent, name, x, y, drop, power, height=HEIGHT, index=0, loose=False, hood=0.0):
    """Enamel shade on a conduit with a caged bulb under it. Returns the lamp's own empty. loose: built to move.
    hood: metres the shade comes down past the bulb, which cuts its light off below the ceiling."""
    root = geo.empty(name, parent)
    root['kind'], root['index'], root['power'] = 'lamp', index, power
    z = height - drop
    B = Builder()
    v, q, t = geo.tube(np.array([(x, y, height), (x, y, z + 0.05)]), 0.011, 8)
    B.add(v, q, t, color=(0.03, 0.03, 0.025))
    prof = [(0.025, 0.09), (0.055, 0.075), (0.13, 0.035), (0.205, 0.0), (0.200, -0.006), (0.125, 0.022), (0.05, 0.05)]
    if hood:
        prof[3:5] = [(0.200, 0.0), (0.209, -0.02), (0.213, -hood), (0.209, -hood - 0.002), (0.204, -0.02), (0.194, -0.004)]
    th = np.linspace(0, geo.TAU, 48, endpoint=False)
    s = np.array([[(x + r * math.cos(a), y + r * math.sin(a), z + h) for a in th] for r, h in prof])
    B.add(s.reshape(-1, 3), geo.grid_faces(len(prof), 48, True), color=(0.045, 0.085, 0.060))
    B.object(name + '_shade', ruin.rusted(local=True) if loose else mats.rust(), root)
    caged_bulb(name, (x, y, z + 0.04), (0, 0, -1), root, power=power, strength=26.0, radius=0.062)
    return root


def _loose_lamp(root, name, x, y, drop, power, index):
    """The conduit has gone and it swings from its flex, tipped over by the weight of the cage."""
    pivot = geo.empty(name + '_pivot', root)
    pivot.location = (x, y, HEIGHT - 0.01)
    pivot['kind'], pivot['phase'] = 'swing', 0.6
    tip = V(0.0, 0.0, -drop)
    path = catmull([(0, 0, 0.0), (0.012, -0.008, -drop * 0.35), (-0.014, 0.010, -drop * 0.72), (tip[0] - 0.012, 0.0, -drop + 0.02)], 40)
    B = Builder()
    v, q, t = geo.tube(path, 0.0042, 8, up=(0, 1, 0))
    B.add(v, q, t, color=(0.020, 0.017, 0.013))
    for k in range(3):                                   # the other cores, pulled out and cut
        a = k * 2.1
        end = V(0.03 * math.cos(a), 0.03 * math.sin(a), -rng_drop(k))
        v, q, t = geo.tube(catmull([(0, 0, 0), end * V(1.6, 1.6, 0.5), end], 16), 0.0017, 6, up=(0, 1, 0))
        B.add(v, q, t, color=((0.10, 0.02, 0.012), (0.02, 0.02, 0.02), (0.13, 0.11, 0.07))[k])
    B.object(name + '_flex', mats.vcol('flex', 0.6, 300.0, 0.0006), pivot)
    holder = geo.empty(name + '_tilt', pivot)
    holder.location, holder.rotation_euler = tuple(tip), (0.30, -0.36, 0.0)
    return hanging_lamp(holder, name, 0.0, 0.0, 0.09, power, height=0.0, index=index, loose=True)


def rng_drop(k):
    return (0.11, 0.19, 0.075)[k]


def _chance(n):
    x = math.sin(n * 91.7 + 13.1) * 4375.85
    return x - math.floor(x)


# Its stutter at 60 pictures a second: these would each be lit differently from both neighbours, a flash and not a flicker
HOLD = {417: 418, 498: 499, 720: 721, 3070: 3069, 3159: 3158}


def _failing(t):
    """A lamp whose starter is going: steady for a while, a stutter, then nearly out for up to a second."""
    f = round(t * shots.FPS)
    t = HOLD.get(f, f) / shots.FPS if f in HOLD else t
    beat = 1.35
    n, k = math.floor(t / beat), (t / beat) % 1.0
    if _chance(n * 16 + 3) < 0.42:                        # a bad spell: catches, drops, hangs at a red glow
        if k < 0.16 or k > 0.90:
            return 1.0 if _chance(math.floor(t * 17)) < 0.45 else 0.16
        return 0.055 + 0.05 * _chance(math.floor(t * 9))
    return 1.0 - 0.16 * _chance(math.floor(t * 15)) ** 3


def _level_of(lamp, t):
    how, i = lamp.get('how'), lamp['index']
    if how == 'dead':
        return 0.0
    if how == 'failing':
        return _failing(t)
    dip = _chance_old(int(t * 11) + i * 37)
    if how:
        return 0.35 if dip < 0.018 else 1.0
    return 0.22 if dip < (0.12 if i in (1, 3) else 0.025) else 1.0


def _chance_old(n):
    x = math.sin(n * 91.7) * 4375.85
    return x - math.floor(x)


def set_lamps(root, t):
    """The lamps under `root` at film time t. 'how' on a lamp is steady, failing, dead or loose; without it the lamp
    has the stutter the animatic uses. A 'swing' empty rocks what hangs from it."""
    for ob in root.children_recursive:
        if ob.get('kind') == 'swing':
            p = ob['phase']
            ob.rotation_euler = (0.060 * math.sin(t * 3.36 + p) + 0.014 * math.sin(t * 5.1), 0.044 * math.sin(t * 3.36 + p + 1.25), 0.10 * math.sin(t * 0.8))
        if ob.get('kind') != 'lamp':
            continue
        k = _level_of(ob, t)
        for part in ob.children:
            if part.type == 'LIGHT':
                part.data.energy = ob['power'] * k
            elif '_bulb' in part.name:
                for node in part.data.materials[0].node_tree.nodes:
                    if node.type == 'EMISSION':
                        node.inputs['Strength'].default_value = 26.0 * k if ob.get('how') else (26.0 if k == 1.0 else 3.0)


def set_corridor(root, t, eye=None):
    set_lamps(root, t)
    set_eyes(root, t, eye)
    wreck.set_drips(root, t)


def build_corridor(parent=None, seed=12):
    root = geo.empty('corridor', parent)
    rng = np.random.default_rng(seed)
    _floor(root, rng)
    _walls(root, rng)
    _screen(root, rng)
    _end(root, rng)
    for i, (side, y, number) in enumerate(SIDE_DOORS):
        side_door(root, i, side, y, number, rng)
    for key, side, y, lines in shots.CARDS:
        card(root, key, side, y, lines)
    _marks(root, rng)
    _pipes(root)
    _rubbish(root, rng)
    radiator(root, HALF - 0.10, 3.16)
    wheel(root, V(-HALF + 0.10, 3.42, 0.272), 0.17, math.pi / 2 + 0.16)
    wreck.bucket(root, HALF - 0.30, 4.66, 2.5, _level)
    wreck.hooks(root, rng, -1, HALF, (6.24, 6.52), name='harness0')
    wreck.hooks(root, rng, -1, HALF, (6.92, 7.17, 7.42), name='harness1', bare=(1,))
    wreck.gurney(root, rng, -1.12, 16.0, 0.155)
    for i, (x, y, top, period, lands) in enumerate(((1.16, 3.95, HEIGHT - 0.01, 2.7, 15.2), (-0.55, 12.72, HEIGHT - 0.03, 1.9, 20.6),
                                                    (-1.12, 7.18, 2.99, 1.55, 17.1), (0.70, 8.86, HEIGHT - 0.03, 2.3, 18.35),
                                                    (-0.92, 13.25, HEIGHT - 0.03, 2.6, 43.4), (0.30, 16.2, HEIGHT - 0.01, 3.1, 51.2))):
        wreck.drip(root, i, x, y, top, period, lands, WATER)

    for i, (y, power, how) in enumerate(LAMPS):
        name = 'lamp_bird' if i == 0 else 'lamp_%d' % i
        lamp = _loose_lamp(root, name, -0.62, y - 0.10, 0.78, power, i) if how == 'loose' else \
            hanging_lamp(root, name, 0.0, y, 0.55, power, index=i, hood=HOODS[i])
        lamp['how'] = how
        for part in lamp.children:                       # the light sits inside its own bulb
            if '_bulb' in part.name:
                part.visible_shadow = False
            elif part.type == 'LIGHT':
                part.data.color = BULB

    haze_box('corridor_haze', (-HALF + 0.02, Y0, 0.0), (HALF - 0.02, Y1 - 0.06, HEIGHT - 0.01), HAZE, root)
    set_corridor(root, 0.0)
    return root
