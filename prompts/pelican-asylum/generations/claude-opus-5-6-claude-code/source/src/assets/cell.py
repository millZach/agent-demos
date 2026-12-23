"""The isolation cell: tufted canvas padding, scratched bicycles, a restraint stool, a padded door.

`build_cell()` returns a dict with the root empty; the pelican sits at the origin, the camera
looks toward +Y. Walls: x = +-1.75, y = 1.25 (back) and -2.6, height 3 m.
"""

from assets.hide import hide as _hide
import math

import numpy as np

from . import geo, mats, ruin
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware
from .props import (MOON, SODIUM, WARM, bicycle, caged_bulb, haze_box, letters, light, loose_feathers,
                    scratch)

X0, X1, Y0, Y1, Z1 = -1.75, 1.75, -2.6, 1.25, 3.0
SEAT_TOP = 0.335
DOOR = (0.20, 1.02, 0.0, 1.92)          # on the back wall, in wall coordinates (u0, u1, v0, v1)


class Wall:
    """A padded surface: origin, in-plane axes u and v, size, and the tufting that gives it depth."""

    def __init__(self, name, origin, u, v, size, depth=0.075, cell=(0.50, 0.58), seed=0, seams=1.17,
                 holes=()):
        self.name = name
        self.o, self.u, self.v = V(*origin), V(*u), V(*v)
        self.n = np.cross(self.u, self.v)
        self.size, self.depth, self.cell, self.seed, self.seams, self.holes = size, depth, cell, seed, seams, holes

    def height(self, U, Vv):
        sx, sy = self.cell
        P = np.stack([U, Vv], axis=-1)
        wob = (geo.noise(P, 3.1, self.seed + 1) - 0.5) * 0.045
        p = (U + wob) / sx + Vv / sy
        q = (U + wob) / sx - Vv / sy
        a, b = np.abs(np.sin(math.pi * p)), np.abs(np.sin(math.pi * q))
        amp = 0.72 + 0.56 * geo.noise(np.stack([np.floor(p), np.floor(q)], axis=-1) + 0.5, 1.0, self.seed + 2)
        h = self.depth * ((a + 0.05) * (b + 0.05) / 1.1025) ** 0.34 * amp
        # puckers radiating from every button
        pr, qr = np.round(p), np.round(q)
        du = U + wob - (pr + qr) / 2 * sx
        dv = Vv - (pr - qr) / 2 * sy
        r = np.hypot(du, dv)
        ang = np.arctan2(dv, du)
        nz = geo.noise(P, 9.0, self.seed + 3)
        h += 0.0065 * (np.abs(np.sin(ang * 5 + nz * 5 + pr * 2.1)) ** 0.5 - 0.6) * np.exp(-r / 0.085) \
            * smoothstep(0.012, 0.045, r)
        h += (geo.fbm(P, 6.0, 4, self.seed + 4) - 0.5) * 0.016
        if self.seams:
            d = np.abs((U + self.seams / 2) % self.seams - self.seams / 2)
            h *= 0.25 + 0.75 * smoothstep(0.012, 0.085, d)
        h *= 0.35 + 0.65 * smoothstep(0.0, 0.09, Vv)
        return np.maximum(h, 0.004)

    def place(self, uv, lift=0.0):
        U, Vv = uv[..., 0], uv[..., 1]
        h = self.height(U, Vv) + lift
        return self.o + self.u * U[..., None] + self.v * Vv[..., None] + self.n * h[..., None]

    def surface(self, uv):
        e = 0.004
        p = self.place(uv)
        a = self.place(uv + (e, 0)) - self.place(uv - (e, 0))
        b = self.place(uv + (0, e)) - self.place(uv - (0, e))
        return p, norm(np.cross(a, b))

    def build(self, res, parent, tint=(0.30, 0.285, 0.195), floor=False, mat=None, fresh=None):
        W, H = self.size
        nu, nv = int(W / res) + 1, int(H / res) + 1
        U, Vv = np.meshgrid(np.linspace(0, W, nu), np.linspace(0, H, nv), indexing='ij')
        uv = np.stack([U, Vv], axis=-1)
        h = self.height(U, Vv)
        P = self.o + self.u * U[..., None] + self.v * Vv[..., None] + self.n * h[..., None]
        P2 = np.stack([U, Vv], axis=-1)
        col = np.zeros(U.shape + (3,))
        col[:] = tint

        def mix(mask, c, k=1.0):
            m = (mask * k)[..., None]
            col[:] = col * (1 - m) + np.array(c) * m

        crease = smoothstep(0.75, 0.05, h / self.depth)
        mix(crease, (0.055, 0.042, 0.022), 0.72)
        panel = geo.noise(np.stack([np.floor(U / (self.seams or 1.1)), 0 * U], axis=-1) + 0.5, 1.0, self.seed + 5)
        col *= (0.86 + 0.28 * panel)[..., None]
        mix(smoothstep(0.50, 0.74, geo.fbm(P2, 1.6, 5, self.seed + 6)), (0.17, 0.115, 0.045), 0.75)
        mix(smoothstep(0.58, 0.72, geo.fbm(P2, 3.7, 5, self.seed + 7)), (0.095, 0.060, 0.025), 0.6)
        if not floor:
            low = smoothstep(0.62, 0.05, Vv + (geo.fbm(P2, 7.0, 4, self.seed + 8) - 0.5) * 0.45)
            mix(low, (0.075, 0.055, 0.028), 0.78)
            drip = geo.fbm(np.stack([U * 17.0, Vv * 0.9], axis=-1), 1.0, 4, self.seed + 9)
            run = smoothstep(0.56, 0.70, drip) * smoothstep(0.7, 2.4, Vv + geo.noise(P2, 4.0, self.seed + 10))
            mix(run, (0.085, 0.050, 0.020), 0.75)
            grease = np.exp(-((Vv - 0.78) / 0.28) ** 2) * smoothstep(0.42, 0.70, geo.fbm(P2, 2.4, 4, self.seed + 11))
            mix(grease, (0.12, 0.09, 0.045), 0.6)
        keep = np.ones((nu - 1, nv - 1), bool)
        for u0, u1, v0, v1 in self.holes:
            cu = (U[:-1, :-1] + U[1:, 1:]) / 2
            cv = (Vv[:-1, :-1] + Vv[1:, 1:]) / 2
            keep &= ~((cu > u0) & (cu < u1) & (cv > v0) & (cv < v1))
        faces = geo.grid_faces(nu, nv)[keep.ravel()]
        attrs = {'uv': (np.stack([U, Vv, 0 * U], axis=-1).reshape(-1, 3), 'FLOAT_VECTOR')}
        attrs['cloth_uv'] = attrs['uv']          # mats.canvas() reads this one (the door), the padding 'uv'
        if fresh is not None:                    # a second, unstained colour for cell_padding()
            clean = np.asarray(fresh) * (1 - 0.45 * crease)[..., None]
            attrs['fresh'] = (clean.reshape(-1, 3), 'FLOAT_VECTOR')
        geo.mesh_obj('cell_' + self.name, P.reshape(-1, 3), faces, color=col.reshape(-1, 3), mat=mat or mats.padding(),
                     parent=parent, attrs=attrs)

    def buttons(self, B, rng):
        sx, sy = self.cell
        W, H = self.size
        for p in range(-14, 22):
            for q in range(-20, 22):
                u, v = (p + q) / 2 * sx, (p - q) / 2 * sy
                if not (0.07 < u < W - 0.07 and 0.07 < v < H - 0.07):
                    continue
                if any(a - 0.04 < u < b + 0.04 and c - 0.04 < v < d + 0.04 for a, b, c, d in self.holes):
                    continue
                if self.seams and abs((u + self.seams / 2) % self.seams - self.seams / 2) < 0.03:
                    continue
                uv = np.array([[u, v]])
                wob = (geo.noise(uv, 3.1, self.seed + 1) - 0.5) * 0.045
                uv = uv - np.stack([wob, 0 * wob], axis=1)
                p0, n = self.surface(uv)
                if rng.random() < 0.07:                      # torn out: tufts of stuffing
                    for _ in range(34):
                        d = norm(n[0] + rng.normal(0, 0.8, 3))
                        path = catmull([p0[0], p0[0] + d * rng.uniform(0.008, 0.02),
                                        p0[0] + d * 0.02 + rng.normal(0, 0.008, 3) + V(0, 0, -0.008)], 8)
                        vv, qq, tt = geo.tube(path, 0.0011, 5)
                        B.add(vv, qq, tt, color=(0.50, 0.42, 0.24))
                    continue
                a = norm(np.cross(n[0], (0.2, 0.9, 0.4)))
                rot = np.stack([a, np.cross(n[0], a), n[0]], axis=1)
                vv, qq = geo.ellipsoid(p0[0] + n[0] * 0.003, (0.019, 0.019, 0.0095), rot=rot, nu=10, nv=18)
                B.add(vv, qq, color=V(0.11, 0.085, 0.038) * rng.uniform(0.6, 1.3))


def walls():
    W, D = X1 - X0, Y1 - Y0
    back = Wall('back', (X0, Y1, 0), (1, 0, 0), (0, 0, 1), (W, Z1), seed=100, holes=(DOOR,))
    left = Wall('left', (X0, Y0, 0), (0, 1, 0), (0, 0, 1), (D, Z1), seed=200)
    right = Wall('right', (X1, Y1, 0), (0, -1, 0), (0, 0, 1), (D, Z1), seed=300)
    front = Wall('front', (X1, Y0, 0), (-1, 0, 0), (0, 0, 1), (W, Z1), seed=400)
    floor = Wall('floor', (X0, Y0, -0.035), (1, 0, 0), (0, 1, 0), (W, D), depth=0.032, cell=(0.86, 0.86),
                 seed=500, seams=0.875)
    return back, left, right, front, floor


def _door(wall, parent, rng):
    u0, u1, v0, v1 = DOOR
    hw = Hardware(71)
    inset = Wall('door', tuple(wall.o + wall.u * (u0 + 0.045) + wall.n * -0.01), wall.u, (0, 0, 1),
                 (u1 - u0 - 0.09, v1 - 0.05), depth=0.045, cell=(0.30, 0.40), seed=600, seams=0,
                 holes=((0.20, 0.54, 1.09, 1.30),))
    inset.build(0.006, parent, tint=(0.24, 0.215, 0.14))
    B = Builder()
    inset.buttons(B, rng)
    B.object('cell_door_buttons', mats.vcol('button', 0.55, 400.0, 0.0006), parent)
    iron = Builder()
    paint = (0.045, 0.062, 0.048)

    def at(u, v, d=0.0):
        return wall.o + wall.u * u + wall.v * v + wall.n * d

    def bar(a, b, w, d):
        c = (at(*a) + at(*b)) / 2
        size = np.abs(at(*b) - at(*a)) + np.abs(wall.u) * w + np.array((0, 0, 1)) * w + np.abs(wall.n) * d
        v, q = geo.box(c, size)
        iron.add(v, q, color=paint)

    # frame and the observation slot
    bar((u0, 0, 0.03), (u0, v1, 0.03), 0.075, 0.09)
    bar((u1, 0, 0.03), (u1, v1, 0.03), 0.075, 0.09)
    bar((u0, v1, 0.03), (u1, v1, 0.03), 0.075, 0.09)
    su0, su1, sv0, sv1 = u0 + 0.045 + 0.20, u0 + 0.045 + 0.54, 1.09, 1.30
    for a, b in (((su0, sv0, 0.04), (su1, sv0, 0.04)), ((su0, sv1, 0.04), (su1, sv1, 0.04)),
                 ((su0, sv0, 0.04), (su0, sv1, 0.04)), ((su1, sv0, 0.04), (su1, sv1, 0.04))):
        bar(a, b, 0.030, 0.035)
    for k in range(1, 5):
        u = su0 + (su1 - su0) * k / 5
        v_, q_, t_ = geo.tube(np.array([at(u, sv0, 0.025), at(u, sv1, 0.025)]), 0.008, 12)
        iron.add(v_, q_, t_, color=(0.05, 0.04, 0.03))
    for u, v in ((su0 - 0.03, sv0 - 0.03), (su1 + 0.03, sv0 - 0.03), (su0 - 0.03, sv1 + 0.03), (su1 + 0.03, sv1 + 0.03)):
        hw.rivet(at(u, v, 0.056), wall.n, 0.008)
    for k in range(12):
        v = 0.10 + k * (v1 - 0.2) / 11
        hw.rivet(at(u0, v, 0.078), wall.n, 0.009)
        hw.rivet(at(u1, v, 0.078), wall.n, 0.009)
    iron.object('cell_door_iron', mats.rust(), parent, smooth=False)
    # corridor beyond the slot: a dim warm wall
    v_, q_ = geo.box(at((su0 + su1) / 2, (sv0 + sv1) / 2, -0.30), (0.6, 0.02, 0.4))
    geo.mesh_obj('cell_beyond', v_, q_, mat=mats.vcol('beyond', 0.9, 30.0, 0.01), parent=parent,
                 color=np.tile((0.05, 0.09, 0.07), (8, 1)), smooth=False)
    light('cell_beyond_light', 'POINT', tuple(at(su0 - 0.02, sv1 + 0.06, -0.12)), 3.0, SODIUM, parent, size=0.03)
    hw.emit('cell_door', parent)


def _seat(parent, centre, top=SEAT_TOP):
    """A bolted-down restraint stool with a split leather cushion."""
    cx, cy = centre
    SEAT_TOP = top
    hw = Hardware(72)
    B = Builder()
    for k in range(14):
        a = k / 14 * geo.TAU
        w = 0.058
        c = V(cx + math.cos(a) * 0.108, cy + math.sin(a) * 0.108, (SEAT_TOP - 0.060) / 2)
        v, q = geo.box((0, 0, 0), (0.022, w, SEAT_TOP - 0.062), rot=geo.rot_z(a))
        B.add(v + c, q, color=V(0.095, 0.052, 0.024) * (0.7 + 0.6 * ((k * 0.618) % 1)))
    B.object('seat_staves', mats.vcol('wood', 0.5, 90.0, 0.002), parent, smooth=False)
    t = np.linspace(0, geo.TAU, 72)
    for z, r in ((0.055, 0.1215), (SEAT_TOP - 0.092, 0.1215)):
        ring = np.stack([cx + r * np.cos(t), cy + r * np.sin(t), 0 * t + z], axis=1)
        hw.strap(ring, np.stack([np.cos(t), np.sin(t), 0 * t], axis=1), width=0.028, thick=0.0035, stitch=False)
        for a in np.linspace(0, geo.TAU, 15)[:-1]:
            hw.rivet(V(cx + (r + 0.004) * math.cos(a), cy + (r + 0.004) * math.sin(a), z),
                     (math.cos(a), math.sin(a), 0), 0.0055)
    # cushion
    prof = np.array([(0.0, 0.150), (SEAT_TOP - 0.070, 0.160), (SEAT_TOP - 0.045, 0.176), (SEAT_TOP - 0.016, 0.170),
                     (SEAT_TOP - 0.002, 0.140), (SEAT_TOP + 0.004, 0.08), (SEAT_TOP + 0.002, 0.001)])[1:]
    path = catmull([(r * 0.84, z) for z, r in prof], 24)
    th = np.linspace(0, geo.TAU, 96, endpoint=False)
    v = np.stack([cx + path[:, 0:1] * np.cos(th), cy + path[:, 0:1] * np.sin(th),
                  path[:, 1:2] * np.ones((1, len(th)))], axis=-1)
    v[..., 2] += (geo.noise(v, 26.0, 91) - 0.5) * 0.008
    col = LEATHER * (0.7 + 0.8 * geo.noise(v, 18.0, 92))[..., None]
    geo.mesh_obj('seat_cushion', v.reshape(-1, 3), geo.grid_faces(len(path), 96, True),
                 color=col.reshape(-1, 3), mat=mats.leather(), parent=parent)
    ring = v[8]
    hw.stitches(ring, np.stack([np.cos(th), np.sin(th), 0 * th], axis=1))
    hw.emit('seat', parent)


def build_cell(parent=None, seat=(-0.07, 0.0), res=0.0075, seed=9):
    root = geo.empty('cell', parent)
    rng = np.random.default_rng(seed)
    back, left, right, front, floor = walls()
    for w in (back, left, right):
        w.build(res, root)
    front.build(res * 3, root)
    floor.build(res, root, tint=(0.20, 0.17, 0.11), floor=True)
    B = Builder()
    for w in (back, left, right):
        w.buttons(B, rng)
    floor.buttons(B, rng)
    B.object('cell_buttons', mats.vcol('button', 0.55, 400.0, 0.0006), root)
    # leather tape over the panel seams
    hw = Hardware(73)
    for w in (back, left, right):
        x = w.seams
        while x < w.size[0] - 0.05:
            if not any(a - 0.06 < x < b + 0.06 for a, b, _, _ in w.holes):
                v = np.linspace(0.03, 2.4, 170)
                uv = np.stack([np.full_like(v, x), v], axis=1)
                p, n = w.surface(uv)
                hw.strap(p + n * 0.002, n, width=0.040, thick=0.004, color=LEATHER * 0.75)
                for i in range(8, 170, 17):
                    hw.rivet(p[i] + n[i] * 0.007, n[i], 0.009)
            x += w.seams
    hw.emit('cell_seams', root)
    # ceiling
    v, q = geo.box((0, (Y0 + Y1) / 2, Z1 + 0.06), (X1 - X0 + 0.3, Y1 - Y0 + 0.3, 0.1))
    geo.mesh_obj('cell_ceiling', v, q, color=np.tile((0.16, 0.15, 0.11), (8, 1)),
                 mat=mats.vcol('plaster', 0.85, 60.0, 0.004), parent=root, smooth=False)
    _door(back, root, rng)

    # drawings: every bicycle wrong
    r = np.random.default_rng(seed + 1)

    def on(wall, strokes, **kw):
        scratch(strokes, wall.surface, r, parent=root, name='scratch_' + wall.name, **kw)

    on(back, bicycle(2.52, 0.66, 0.40, r, 'no_down_tube'), width=0.0075)
    on(back, letters('NO DOWN TUBE', 2.36, 1.08, 0.052, r), width=0.0056)
    on(back, bicycle(1.22, 1.02, 0.25, r, 'through'), width=0.0055)
    on(back, bicycle(1.52, 1.22, 0.22, r, 'odd'), width=0.0048)
    on(back, letters('AGAIN', 1.19, 0.76, 0.068, r), width=0.0062)
    on(back, letters('AGAIN', 1.24, 0.635, 0.056, r), width=0.0050)
    on(back, letters('AGAIN', 1.17, 0.52, 0.048, r), width=0.0042)
    on(back, letters('THE LEFT FOOT', 2.42, 0.37, 0.048, r), width=0.0048)
    tally = []
    for g in range(7):
        x = 1.62 + (g % 3) * 0.14
        y = 0.92 - (g // 3) * 0.14
        for k in range(4):
            tally.append(np.array([(x + k * 0.022, y), (x + k * 0.022 + r.normal(0, 0.006), y + 0.09)]))
        if g < 6:
            tally.append(np.array([(x - 0.015, y + 0.015), (x + 0.082, y + 0.07)]))
    on(back, tally, width=0.0042)
    on(back, bicycle(1.30, 1.50, 0.34, r, 'odd'), width=0.0055)
    on(back, bicycle(2.35, 1.40, 0.30, r, 'through'), width=0.005)
    for wall, base in ((left, 2.3), (right, 0.5)):
        on(wall, bicycle(base, 0.8, 0.42, r, 'through'), width=0.006)
        on(wall, bicycle(base + 0.65, 1.35, 0.30, r, 'odd'), width=0.0055)
        on(wall, letters('IT WAS A PELICAN', base - 0.2, 0.46, 0.05, r), width=0.0045)

    _seat(root, seat)
    pts = []
    for _ in range(70):
        a, d = rng.uniform(0, geo.TAU), rng.uniform(0.18, 1.15) ** 1.2
        x, y = seat[0] + math.cos(a) * d, seat[1] + math.sin(a) * d * 0.8
        uv = np.array([[x - X0, y - Y0]])
        pts.append((x, y, floor.place(uv)[0, 2] + 0.006))
    loose_feathers(np.array(pts), rng, root, 'cell_feathers', (0.04, 0.13))

    # light: one warm lamp overhead, a bulkhead lamp in frame, moonlight through a high barred window
    light('cell_key', 'AREA', (-0.95, -0.85, 2.20), 50.0, WARM, root, target=(0.0, -0.05, 0.72), size=0.26)
    caged_bulb('cell_bulkhead', (-0.60, Y1 - 0.075, 1.19), (0, -1, 0), root, power=20.0, strength=22.0)
    light('cell_moon', 'SPOT', (-1.55, 0.75, 2.55), 380.0, MOON, root, target=(0.05, -0.05, 0.80), size=0.03,
          spot=math.radians(46), blend=0.4)
    bars = Builder()
    for k in range(-2, 3):
        c = V(-1.38, 0.62, 2.33) + V(0.55, 0.835, 0.0) * k * 0.045
        v, q, t = geo.tube(np.array([c + V(0, 0, -0.2), c + V(0, 0, 0.2)]), 0.008, 8)
        bars.add(v, q, t, color=(0.02, 0.02, 0.02))
    bars.object('cell_window_bars', mats.vcol('iron', 0.5, 220.0, 0.001, metal=0.8), root)
    light('cell_fill', 'AREA', (1.2, -2.0, 1.5), 4.0, (0.62, 0.72, 0.85), root, target=(0, 0, 0.6), size=1.2)
    haze_box('cell_haze', (X0 + 0.02, Y0 + 0.02, 0.01), (X1 - 0.02, Y1 - 0.02, Z1 - 0.02), 0.028, root)
    return dict(root=root, seat_top=SEAT_TOP, walls=(back, left, right, front, floor))


# ---------------------------------------------------------------- the same cell, fitted to the film's layout
# shots is imported inside: the still-test job packs only assets/, and build_cell() above must not need it.

SEAT_BACK = 0.215          # the bird's rump sits this far behind its root, as in the approved still


def stool_spot(name):
    """(x, y, top) of an actor's stool from shots.ACTORS and shots.SEATS; 'ours' is shots.CELL_SEAT."""
    import shots

    a = shots.CELL_SEAT if name == 'ours' else shots.ACTORS[name]
    h = math.radians(a['heading'])
    return a['x'] - SEAT_BACK * math.cos(h), a['y'] - SEAT_BACK * math.sin(h), shots.SEATS[name]


# The cell stools' seat: an oval, wide across and deep behind. The front is shallow because the sitter's
# thighs come down 12 cm forward of the stool's centre.
SEAT_RX, SEAT_FRONT, SEAT_REAR = 0.298, 0.122, 0.208
SEAT_THICK = 0.088
FLOOR = 0.045                          # the cell's padded floor (shots.ground stands feet at 0.05)


@mats.cached
def stoolwood(seat):
    """Elm that has been sat on, soaked, scrubbed with lye, bitten and clawed. Grain along y in the seat."""
    t = mats.Tree('stoolwood%d' % seat)
    M = t.math
    pos, col = t.attr('rest').outputs['Vector'], t.attr('col').outputs['Color']
    along = (60.0, 3.2, 60.0) if seat else (44.0, 44.0, 4.0)
    g = t.noise(t.vmath('MULTIPLY', pos, along), 1.0, 7, 0.66, 0.8)
    fine = t.noise(t.vmath('MULTIPLY', pos, tuple(k * 4.5 for k in along)), 1.0, 4, 0.66)
    base = t.vmath('MULTIPLY', col, t.ramp(g, 0.28, 0.72, 0.30, 1.25))
    grey = t.ramp(t.noise(pos, 7.0, 7, 0.70), 0.40, 0.62)
    base = t.mix(M('MULTIPLY', grey, 0.75), base, t.vmath('MULTIPLY', (0.115, 0.098, 0.074), t.ramp(g, 0.28, 0.72, 0.35, 1.25)))
    split = t.ramp(t.noise(t.vmath('MULTIPLY', pos, tuple(k * 1.3 for k in along)), 1.0, 3, 0.5, 0.5), 0.300, 0.335, 1.0, 0.0)
    # claws and buckles: cuts every way, dark at the bottom, pale on the lip
    q = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=6.0).outputs['Color'], (0.05, 0.05, 0.05)))
    cut = None
    for k, way in enumerate(((95.0, 9.0, 60.0), (12.0, 85.0, 50.0), (70.0, 40.0, 11.0))):
        c = t.ramp(M('ABSOLUTE', M('SUBTRACT', t.noise(t.vmath('ADD', t.vmath('MULTIPLY', q, way), (k * 7.1, 3.3, k * 2.9)), 1.0, 1, 0.4), 0.5)), 0.0, 0.016, 1.0, 0.0)
        c = M('MULTIPLY', c, t.ramp(t.noise(pos, 9.0 + 3 * k, 3), 0.50, 0.60))
        cut = c if cut is None else M('MAXIMUM', cut, c)
    dirt = t.ramp(M('ADD', t.noise(pos, 4.2, 9, 0.72), M('MULTIPLY', M('SUBTRACT', fine, 0.5), 0.25)), 0.42, 0.62)
    base = t.mix(M('MULTIPLY', dirt, 0.86), base, (0.0145, 0.0105, 0.0070))
    pool = t.noise(pos, 6.5, 6, 0.6, 0.4)
    shore = t.ramp(M('ABSOLUTE', M('SUBTRACT', pool, 0.56)), 0.0, 0.010, 1.0, 0.0)
    base = t.mix(M('MULTIPLY', shore, 0.55), base, (0.0140, 0.0085, 0.0050))
    base = t.mix(M('MULTIPLY', M('MAXIMUM', split, cut), 0.92), base, (0.0060, 0.0042, 0.0030))
    h = M('ADD', M('MULTIPLY', g, 0.9), M('ADD', M('MULTIPLY', fine, 0.45), M('MULTIPLY', M('MAXIMUM', split, cut), -1.8)))
    rough = M('ADD', t.ramp(grey, 0.0, 1.0, 0.42, 0.80, False), M('MULTIPLY', dirt, -0.10))
    t.surface(t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.40, Normal=t.bump(h, 0.0016, 1.0, t.bump(t.noise(pos, 19.0, 3), 0.0040, 0.5))))
    return t.m


def _ward_stool(parent, centre, top, cuffs=False):
    """The cell's restraint stool: a thick worn plank seat with an iron hoop, on four splayed legs braced
    low down and shod with iron plates bolted to the floor. It has to read as a stool from the back wall,
    with the bird's own legs in front of it, so the seat overhangs and there is daylight between the legs."""
    cx, cy = centre
    under = top - SEAT_THICK                             # underside of the seat
    hw = Hardware(75)
    pale, base, grime = V(0.250, 0.180, 0.110), V(0.105, 0.066, 0.036), V(0.030, 0.020, 0.012)

    def shade(v, worn):
        """Vertex colour of old wood: grain along y, pale where it is rubbed, dark where hands never get."""
        grain = geo.noise(v * V(70.0, 5.0, 70.0), 1.0, 61)
        blotch = geo.noise(v, 11.0, 62)
        k = np.clip(worn * (0.35 + 1.3 * blotch), 0, 1)[..., None]
        col = base * (1 - k) + pale * k
        col = col * (0.62 + 0.75 * grain)[..., None]
        dirt = np.clip((geo.noise(v, 6.0, 63) - 0.52) * 5.0, 0, 1)[..., None]
        return col * (1 - 0.75 * dirt) + grime * 0.75 * dirt

    # the seat: three planks turned to an oval, a rounded edge, dished a little
    prof = np.array([(0.001, under), (0.60, under), (0.90, under + 0.001), (0.965, under + 0.007),
                     (0.995, under + 0.019), (1.0, under + 0.030), (1.0, top - 0.026), (0.990, top - 0.010),
                     (0.962, top - 0.001), (0.915, top + 0.002), (0.62, top - 0.002), (0.001, top - 0.005)])
    th = np.linspace(0, geo.TAU, 240, endpoint=False)
    depth = np.where(np.sin(th) > 0, SEAT_FRONT, SEAT_REAR)          # the camera's side is +y

    def turned(p):
        """Revolve a (radius fraction, height) profile into the seat's oval."""
        return np.stack([cx + p[:, 0:1] * SEAT_RX * np.cos(th), cy + p[:, 0:1] * depth * np.sin(th),
                         p[:, 1:2] * np.ones((1, len(th)))], axis=-1)

    v = turned(prof)
    joint = np.minimum(np.abs(v[..., 0] - cx - 0.086), np.abs(v[..., 0] - cx + 0.081))
    seam = np.clip(1 - joint / 0.0055, 0, 1)
    chip = geo.noise(v, 31.0, 64)
    v[..., 0] += (cx - v[..., 0]) * 0.030 * np.clip((chip - 0.66) * 5, 0, 1) * (prof[:, 0:1] > 0.93)
    v[..., 2] -= 0.0045 * seam * (v[..., 2] > under + 0.02)
    rim = np.exp(-((v[..., 2] - top + 0.006) / 0.014) ** 2) * (prof[:, 0:1] > 0.9)
    col = shade(v, 0.30 + 0.75 * rim) * (1 - 0.8 * seam)[..., None]
    geo.mesh_obj('stool_seat', v.reshape(-1, 3), geo.grid_faces(len(prof), len(th), True), color=col.reshape(-1, 3),
                 mat=stoolwood(True), parent=parent)

    # iron: a hoop round the seat's edge, collars and floor plates on the legs
    iron = Builder()
    z0, z1 = under + 0.016, under + 0.052
    hoop = np.array([(0.985, z0), (1.020, z0 + 0.002), (1.026, (z0 + z1) / 2), (1.020, z1 - 0.002), (0.985, z1)])
    iron.add(turned(hoop).reshape(-1, 3), geo.grid_faces(len(hoop), len(th), True), color=(0.055, 0.045, 0.036))
    for a in np.linspace(0, geo.TAU, 23)[:-1]:
        c, s = math.cos(a), math.sin(a)
        ry = SEAT_FRONT if s > 0 else SEAT_REAR
        n = norm(V(c / SEAT_RX, s / ry, 0.0))
        hw.rivet(V(cx + SEAT_RX * 1.027 * c, cy + ry * 1.027 * s, (z0 + z1) / 2), n, 0.0070)

    # four splayed legs, braced
    head_z, foot_z, brace_z = under + 0.012, FLOOR + 0.012, FLOOR + 0.150
    wood = Builder()

    def leg_at(sx, sy, z):
        """sy +1 the front pair, set back to leave the sitter's own legs their room; -1 the rear pair."""
        f = (head_z - z) / (head_z - foot_z)
        y = 0.040 + 0.055 * f if sy > 0 else -(0.115 + 0.062 * f)
        return V(cx + sx * (0.200 + 0.088 * f), cy + y, z)

    def timber(a, b, r0, r1, sides=10, n=24):
        path = np.linspace(a, b, n)
        r = np.linspace(r0, r1, n) * (1 + 0.10 * (geo.noise(path, 23.0, 65) - 0.5))
        vv, qq, tt = geo.tube(path, r, sides, up=(0, 1, 0) if abs(b[2] - a[2]) > 0.1 else (0, 0, 1))
        wood.add(vv, qq, tt, color=shade(vv, 0.50) * 0.92)

    for sx in (-1, 1):
        for sy in (-1, 1):
            head, foot = leg_at(sx, sy, head_z), leg_at(sx, sy, foot_z)
            timber(head, foot, 0.038, 0.030)
            for za, zb, r in ((under - 0.030, under + 0.002, 0.043), (foot_z, foot_z + 0.045, 0.034)):
                cv, cq, ct = geo.tube(np.array([leg_at(sx, sy, za), leg_at(sx, sy, zb)]), r, 14, up=(0, 1, 0))
                iron.add(cv, cq, ct, color=(0.050, 0.041, 0.033))
            bv, bq = geo.box((foot[0] + sx * 0.012, foot[1] + sy * 0.010, FLOOR + 0.008), (0.100, 0.092, 0.016))
            iron.add(bv, bq, color=(0.048, 0.040, 0.033))
            for k in (-1, 1):
                hw.rivet(V(foot[0] + sx * 0.045, foot[1] + sy * 0.010 + k * 0.030, FLOOR + 0.017), (0, 0, 1), 0.008)
        timber(leg_at(sx, -1, brace_z), leg_at(sx, 1, brace_z), 0.019, 0.019)
    mid = leg_at(1, 1, brace_z + 0.004)[0] - cx
    waist = cy - 0.030
    timber(V(cx - mid, waist, brace_z + 0.004), V(cx + mid, waist, brace_z + 0.004), 0.021, 0.021)
    if cuffs:
        _cuffs(iron, hw, cx, cy, under, leg_at)
    wood.object('stool_legs', stoolwood(False), parent)
    iron.object('stool_iron', ruin.rusted(), parent, smooth=False)
    hw.emit('stool', parent)


def _chain(iron, path, link=0.021, wire=0.0026, color=(0.052, 0.043, 0.035)):
    """Links strung along a path, every other one turned."""
    s = geo.arclen(path)
    n = max(int(s[-1] / (link * 0.72)), 2)
    at = np.linspace(0, s[-1], n)
    p = np.stack([np.interp(at, s, path[:, k]) for k in range(3)], 1)
    t = norm(np.gradient(p, axis=0))
    a = np.linspace(0, geo.TAU, 13)[:-1]
    for i in range(n):
        u = norm(np.cross(t[i], (0.31, 0.72, 0.62)))
        w = np.cross(t[i], u)
        k = u if i % 2 else w
        ring = p[i] + np.outer(np.cos(a) * link * 0.5 + 0.18 * link * np.sign(np.cos(a)), t[i]) + np.outer(np.sin(a) * link * 0.30, k)
        v, q, tr = geo.tube(np.vstack([ring, ring[:2]]), wire, 6, caps=False)
        iron.add(v, q, tr, color=V(*color) * (0.7 + 0.6 * ((i * 0.618) % 1)))


def _cuffs(iron, hw, cx, cy, under, leg_at):
    """A leather cuff on a chain from each side of the seat, and one on the floor by the front legs."""
    rng = np.random.default_rng(int(abs(cx) * 100) + (cx > 0))
    for k, (sx, sy, drop, turn) in enumerate(((-1, 0.030, 0.165, 0.5), (1, 0.010, 0.205, -0.7), (rng.choice((-1, 1)), 0.150, 0.0, 0.2))):
        if k < 2:
            a = V(cx + sx * (SEAT_RX + 0.012), cy + sy, under + 0.030)
            sag = catmull([a, a + V(sx * 0.018, 0.004, -0.020), a + V(sx * 0.020, 0.010, -drop)], 30)
            e = sag[-1] + V(0, 0, -0.050)
            up = V(0, 0, 1.0)
            axis = norm(V(math.cos(turn), math.sin(turn), 0.25))
        else:
            a = leg_at(sx, 1, FLOOR + 0.090)
            e = V(a[0] + sx * 0.085, a[1] + 0.105, FLOOR + 0.030)
            sag = catmull([a, a + V(sx * 0.020, 0.030, -0.060), a + V(sx * 0.040, 0.055, FLOOR + 0.006 - a[2]), e + V(-sx * 0.040, -0.030, -0.022)], 30)
            up, axis = norm(V(-sx * 0.6, -0.5, 0.35)), norm(V(0.35, -0.55, 0.75))
        _chain(iron, sag)
        v, q = geo.box(a, (0.018, 0.018, 0.026))
        iron.add(v, q, color=(0.05, 0.04, 0.03))
        # the cuff hangs open: a broad stiff strap in a ring, lined with what is left of its felt
        up = norm(up - axis * np.dot(up, axis))
        side = np.cross(axis, up)
        t = np.linspace(-0.42, geo.TAU - 1.25, 60) + math.pi / 2
        r = 0.041 * (1 + 0.10 * np.cos(2 * t + 0.6))
        r[-14:] += np.linspace(0, 0.020, 14) ** 1.0
        c = e + (r * np.cos(t))[:, None] * side + (r * np.sin(t))[:, None] * up
        n = np.cos(t)[:, None] * side + np.sin(t)[:, None] * up
        hw.strap(c, n, width=0.046, thick=0.0052, holes=3)
        hw.buckle(c[8] + n[8] * 0.004, norm(c[9] - c[7]), n[8], width=0.028, length=0.034)
        for d in (-0.012, 0.012):
            hw.rivet(c[26] + axis * d + n[26] * 0.006, n[26], 0.0042)


def stool(parent, name, cuffs=False):
    x, y, top = stool_spot(name)
    if name == 'pedaller':                       # its legs go round beside it: the narrow barrel stool
        _seat(parent, (x, y), top)
    else:
        _ward_stool(parent, (x, y), top, cuffs)


@mats.cached
def cell_padding():
    """mats.padding() with a Value node, 'clean': 0 is the patient's cell, 1 a freshly made-up one."""
    t = mats.Tree('cell_padding')
    col = t.attr('col').outputs['Color']
    fresh = t.attr('fresh').outputs['Vector']
    clean = t.n('Value')
    clean.name = 'clean'
    pos = t.n('NewGeometry').outputs['Position']
    sep = t.n('SeparateXYZ', None, Vector=t.attr('uv').outputs['Vector'])
    weave = t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', sep.outputs['X'], 1250.0)),
                   t.math('SINE', t.math('MULTIPLY', sep.outputs['Y'], 1250.0)))
    fine = t.noise(pos, 120.0, 4, 0.65)
    speck = t.ramp(fine, 0.3, 0.7, 0.82, 1.13)
    base = t.vmath('MULTIPLY', col, speck)
    blot = t.ramp(t.noise(pos, 5.5, 8, 0.72), 0.52, 0.66)
    base = t.mix(blot, base, t.vmath('MULTIPLY', base, (0.66, 0.54, 0.36)))
    ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(pos, 3.1, 6, 0.62, 0.5), 0.6)), 0.0, 0.01, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', ring, 0.6), base, (0.055, 0.036, 0.016))
    crack = t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 22.0), (0.05, 0.05, 0.05))),
                             16.0, 'DISTANCE_TO_EDGE'), 0.0, 0.016, 1.0, 0.0)
    crack = t.math('MULTIPLY', crack, t.ramp(t.noise(pos, 2.6), 0.50, 0.62))
    crack = t.math('MULTIPLY', crack, t.math('SUBTRACT', 1.0, clean.outputs[0]))
    base = t.mix(t.math('MULTIPLY', crack, 0.75), base, (0.03, 0.022, 0.012))
    base = t.mix(clean.outputs[0], base, t.vmath('MULTIPLY', fresh, speck))
    n1 = t.bump(t.math('ADD', t.math('MULTIPLY', weave, 0.3), fine), 0.0016, 0.8)
    n2 = t.bump(t.noise(pos, 24.0, 5, 0.6, 0.8), 0.012, 0.5, n1)
    n3 = t.bump(crack, -0.002, 0.8, n2)
    t.surface(t.principled(Base_Color=base, Roughness=t.ramp(t.noise(pos, 4.0, 4), 0.35, 0.65, 0.5, 0.82),
                           Normal=n3, Specular_IOR_Level=0.4, Sheen_Weight=0.2))
    return t.m


def set_isolation(root, t, segment=None):
    """The film has one cell, the bound patient's, marks and all: that is the default. segment 'B' makes it
    freshly made up, which the old story needed."""
    ours = segment == 'B'
    cell_padding().node_tree.nodes['clean'].outputs[0].default_value = 1.0 if ours else 0.0
    for group in root.children:
        if group.get('kind') == 'patient':
            for ob in group.children_recursive:
                _hide(ob, ours)


def _doorway(root, half, top, y):
    """A leather roll round the doorway on the cell side. It closes the cut edge of the padding against the
    iron jambs the corridor builds (corridor_celljamb), and a lower one finishes the padded floor."""
    hw = Hardware(74)
    B = Builder()
    r, cx, zt = 0.044, half + 0.040, top + 0.050

    def roll(a, b, radius, up):
        pts = np.linspace(V(*a), V(*b), 90)
        swell = radius * (1.0 + 0.07 * (geo.noise(pts, 17.0, 33) - 0.5))
        v, q, t = geo.tube(pts, swell, 24, up=up)
        B.add(v, q, t, color=LEATHER * (0.65 + 0.7 * geo.noise(v, 14.0, 34))[:, None])

    for x in (-cx, cx):
        roll((x, y, 0.0), (x, y, zt), r, (0, 1, 0))
        for z in np.arange(0.12, zt - 0.05, 0.19):
            hw.rivet(V(x, y + r, z), (0.0, 1.0, 0.0), 0.011)
    roll((-cx, y, zt), (cx, y, zt), r, (0, 0, 1))
    for x in np.arange(-cx + 0.12, cx - 0.05, 0.19):
        hw.rivet(V(x, y + r, zt), (0.0, 1.0, 0.0), 0.011)
    roll((-half, y - 0.012, 0.016), (half, y - 0.012, 0.016), 0.030, (0, 0, 1))
    B.object('cell_doorway_roll', mats.leather(), root)
    hw.emit('cell_doorway', root)


DRAIN = (0.05, 21.20)
BULB = (-0.62, 23.05, 2.14)


def _drain(root, floor):
    """A cast iron grate where the floor has sunk, half blocked with hair and straw."""
    x, y = DRAIN
    z = floor.place(np.array([[x - floor.o[0] + 0.14, y - floor.o[1]]]))[0, 2] - 0.020
    iron, pit = Builder(), Builder()
    t = np.linspace(0, geo.TAU, 49)
    ring = np.stack([x + 0.088 * np.cos(t), y + 0.088 * np.sin(t), 0 * t + z], 1)
    v, q, tr = geo.tube(ring, 0.0075, 10, caps=False)
    iron.add(v, q, tr, color=(0.05, 0.04, 0.03))
    for k in range(-4, 5):
        d = k * 0.0185
        h = math.sqrt(max(0.086 ** 2 - d * d, 0))
        if k == 2:
            h *= 0.35                       # one bar broken out
        v, q = geo.box((x + d, y - (0.086 * 0.55 if k == 2 else 0), z - 0.001), (0.0075, 2 * h, 0.009))
        iron.add(v, q, color=(0.05, 0.04, 0.03))
    iron.object('cell_drain', ruin.rusted(), root, smooth=False)
    prof = np.array([(0.20, z - 0.004), (0.094, z - 0.006), (0.084, z - 0.020), (0.078, z - 0.12), (0.001, z - 0.13)])
    a = np.linspace(0, geo.TAU, 48, endpoint=False)
    v = np.stack([x + prof[:, :1] * np.cos(a), y + prof[:, :1] * np.sin(a), prof[:, 1:] * np.ones((1, 48))], -1)
    geo.mesh_obj('cell_drain_pit', v.reshape(-1, 3), geo.grid_faces(len(prof), 48, True), color=np.tile((0.012, 0.009, 0.006), (v.size // 3, 1)),
                 mat=mats.vcol('pit', 0.35, 60.0, 0.003), parent=root)


NEAR = 1.60                 # metres of side wall next to the door that are built torn


def build_isolation(parent=None, res=0.0075, seed=9):
    """The padded cell at the end of the corridor (shots.CELL), open at the front for door.build_cell_door().

    The film's camera stands at the back wall looking at the door, with the two bound birds on their stools
    between; of the side walls it sees the metre nearest the door. One caged bulb, and whatever comes in from the
    corridor when the door is open. Returns the root.
    """
    import shots
    from . import padding

    c = shots.CELL
    x0, x1, y0, y1, z1, half, top = (c['x0'], c['x1'], c['y0'], c['y1'], c['height'], c['door_half'],
                                     c['door_height'])
    bx, by = shots.ACTORS['strapped']['x'], shots.ACTORS['strapped']['y']
    W, D = x1 - x0, y1 - y0
    root = geo.empty('isolation', parent)
    marks = geo.empty('cell_marks', root)
    marks['kind'] = 'patient'
    rng = np.random.default_rng(seed)
    fib = padding.Fibres()

    back = Wall('back', (x0, y1, 0), (1, 0, 0), (0, 0, 1), (W, z1), seed=100)
    # only the stretch of a side wall next to the door is ever seen sharp; past that it is plain padding
    left = padding.Torn('left', (x0, y0, 0), (0, 1, 0), (0, 0, 1), (NEAR, z1), depth=0.095, cell=(0.41, 0.47), seed=200)
    right = padding.Torn('right', (x1, y0 + NEAR, 0), (0, -1, 0), (0, 0, 1), (NEAR, z1), depth=0.095, cell=(0.41, 0.47), seed=300, seams=1.59)
    far = (Wall('left_far', (x0, y0 + NEAR, 0), (0, 1, 0), (0, 0, 1), (D - NEAR, z1), seed=210),
           Wall('right_far', (x1, y1, 0), (0, -1, 0), (0, 0, 1), (D - NEAR, z1), seed=310))
    # the door wall: thinner than the others, which leaves the orderlies a little more room beside the door
    front = padding.Torn('front', (x1, y0, 0), (-1, 0, 0), (0, 0, 1), (W, z1), depth=0.060, cell=(0.41, 0.47), seed=400, slack=0.70,
                         holes=((x1 - half - 0.01, x1 + half + 0.01, -0.01, top + 0.04),))
    # the padded floor stands about 45 mm proud, where shots.ground() puts the feet, and has sunk round the drain
    du, dv = DRAIN[0] - x0, DRAIN[1] - y0
    floor = padding.Torn('floor', (x0, y0, 0.017), (1, 0, 0), (0, 1, 0), (W, D), depth=0.036, cell=(0.437, 0.50),
                         seed=500, seams=0.875, slack=0.45, dip=(du, dv, 0.42, 0.026))
    back.build(res * 3, root, mat=mats.canvas(), tint=(0.17, 0.140, 0.085))        # behind the lens: bounce light only
    for w in far:
        w.build(res * 2, root, mat=mats.canvas(), tint=(0.17, 0.140, 0.085))

    # -------- what has been done to it. u runs along each wall, v is height; every bicycle is wrong
    r = np.random.default_rng(seed + 1)

    # The camera faces the door. Words go on the door wall above the two birds' heads (they hide it lower
    # down), either side of the doorway; at the end of the film the frame stops at v = 1.89 there. On the
    # door wall u runs from the screen's left; of the side walls only the metre next to the door wall is in
    # the picture, and they are seen so aslant that the quilting breaks up small letters.
    def words(wall, text, u, v, h, width, wide=1.0, through=0.08):
        strokes = [st * (wide, 1) + (u * (1 - wide), 0) for st in letters(text, u, v, h, r, jitter=0.045, clear=True)]
        wall.slate.write(strokes, width * 1.18, r, goes=3, stray=0.0040, through=through)

    def draw(wall, strokes, width):
        rough = [catmull(st, max(len(st) * 3, 9), sharp=True) for st in strokes]
        wall.slate.write([st + (geo.noise(st * 22.0 + 3.0 * k, 1.0, 41)[:, None] - 0.5) * 0.020 + r.normal(0, 0.0022, st.shape) for k, st in enumerate(rough)],
                         width * 1.35, r, goes=3, stray=0.0070)

    def tallies(wall, u0, v0, groups, width):
        for g in range(groups):
            x, y = u0 + (g % 3) * 0.14, v0 - (g // 3) * 0.14
            for k in range(4):
                wall.slate.write([np.array([(x + k * 0.022, y), (x + k * 0.022 + r.normal(0, 0.006), y + 0.09)])], width, r, 2)
            if g < groups - 1:
                wall.slate.write([np.array([(x - 0.015, y + 0.015), (x + 0.082, y + 0.07)])], width, r, 2)

    words(front, 'WHO CLOSED', 0.11, 1.765, 0.085, 0.0100)
    words(front, 'THE TAB', 0.22, 1.645, 0.085, 0.0100)
    words(front, 'AGAIN', 0.07, 1.525, 0.075, 0.0088)
    words(front, 'NO DOWN TUBE', 2.48, 1.770, 0.070, 0.0086)
    words(front, 'THE LEFT FOOT', 2.46, 1.650, 0.068, 0.0084)
    words(front, 'AGAIN', 3.00, 1.530, 0.072, 0.0086)
    draw(front, bicycle(0.30, 0.98, 0.36, r, 'through'), 0.0066)
    draw(front, bicycle(2.70, 1.00, 0.40, r, 'no_down_tube'), 0.0070)
    tallies(front, 0.22, 0.62, 6, 0.0060)
    # seen this aslant a full square hides what is written behind it: under these words the filling is gone
    left.calm.append((0.06, 1.41, 1.02, 1.71, 0.22))
    right.calm.append((0.54, 1.43, 1.50, 1.73, 0.22))
    words(left, 'IT WAS A', 0.12, 1.590, 0.098, 0.0112, 1.30, through=0.0)
    words(left, 'PELICAN', 0.15, 1.435, 0.098, 0.0112, 1.30, through=0.0)
    draw(left, bicycle(0.28, 0.98, 0.42, r, 'through'), 0.0070)
    draw(left, bicycle(0.40, 1.82, 0.26, r, 'odd'), 0.0062)
    words(right, 'IT WAS A', 0.590, 1.610, 0.098, 0.0112, 1.30, through=0.0)
    words(right, 'PELICAN', 0.640, 1.455, 0.098, 0.0112, 1.30, through=0.0)
    draw(right, bicycle(0.820, 1.02, 0.40, r, 'no_down_tube'), 0.0070)
    tallies(right, 0.840, 0.62, 9, 0.0060)

    # squares gutted to the boards, rips, split seams, rakes: (wall, centre, half width and height, turn)
    for wall, at, size, turn, k in ((front, (3.265, 1.115), (0.115, 0.215), 0.10, 1), (front, (0.085, 0.985), (0.095, 0.170), -0.12, 2),
                                    (left, (0.955, 1.060), (0.165, 0.235), 0.08, 3), (right, (0.505, 0.760), (0.175, 0.255), -0.10, 4),
                                    (left, (0.330, 0.420), (0.170, 0.130), 0.25, 5)):
        wall.gutted.append((at, size, 900 + k))
        wall.slate.gut(at, size, 900 + k, turn)
    rips = ((front, ((0.965, 1.425), (0.985, 1.270), (0.955, 1.120), (0.985, 0.960)), 0.050),
            (front, ((2.415, 1.490), (2.450, 1.330), (2.430, 1.180), (2.475, 1.010), (2.455, 0.860)), 0.062),
            (front, ((3.120, 1.475), (3.150, 1.400), (3.225, 1.330), (3.245, 1.270)), 0.030), (front, ((0.335, 1.470), (0.290, 1.390), (0.215, 1.320), (0.190, 1.200)), 0.028),
            (front, ((2.600, 0.640), (2.760, 0.560), (2.950, 0.590)), 0.060), (front, ((0.930, 1.960), (1.040, 1.900)), 0.020),
            (front, ((2.350, 0.520), (2.400, 0.350), (2.370, 0.180)), 0.045), (front, ((1.060, 0.640), (1.020, 0.420), (1.050, 0.240)), 0.045),
            (left, ((0.055, 1.300), (0.090, 1.120), (0.060, 0.930), (0.095, 0.780)), 0.050), (left, ((0.600, 0.730), (0.760, 0.690), (0.900, 0.610)), 0.045),
            (left, ((0.780, 1.370), (0.850, 1.300), (0.960, 1.255), (0.985, 1.200)), 0.030), (left, ((1.170, 1.700), (1.172, 1.450), (1.168, 1.200)), 0.034),
            (left, ((1.168, 0.720), (1.172, 0.500), (1.170, 0.260)), 0.050),
            (right, ((1.540, 1.360), (1.515, 1.190), (1.545, 1.010), (1.520, 0.860)), 0.052), (right, ((0.560, 1.450), (0.600, 1.360), (0.690, 1.300), (0.700, 1.210)), 0.034),
            (right, ((1.000, 0.770), (1.160, 0.720), (1.330, 0.760)), 0.040), (right, ((0.440, 1.900), (0.442, 1.640), (0.438, 1.400)), 0.032),
            (floor, ((1.050, 0.560), (1.230, 0.640), (1.420, 0.610)), 0.050), (floor, ((2.250, 1.120), (2.420, 1.060), (2.560, 1.130)), 0.040),
            (floor, ((0.875, 1.700), (0.876, 1.450), (0.874, 1.150)), 0.036), (floor, ((2.625, 0.900), (2.624, 0.640), (2.626, 0.360)), 0.036))
    for k, (wall, line, width) in enumerate(rips):
        wall.slate.rip(line, width, 0.35, seed=700 + k)
    for wall, a, b, claws, through in ((front, (0.700, 1.500), (0.830, 1.120), 4, 0.012), (front, (2.560, 1.480), (2.640, 1.170), 4, 0.010),
                                       (front, (0.420, 0.880), (0.560, 0.640), 4, 0.0), (front, (3.080, 0.900), (2.960, 0.660), 4, 0.012),
                                       (left, (0.420, 1.330), (0.620, 1.120), 4, 0.010), (left, (0.840, 1.780), (0.980, 1.520), 4, 0.0),
                                       (left, (0.700, 0.560), (0.560, 0.270), 4, 0.012), (right, (1.280, 1.400), (1.430, 1.130), 4, 0.012),
                                       (right, (0.660, 1.900), (0.800, 1.720), 4, 0.0), (right, (0.740, 0.860), (0.900, 0.600), 4, 0.0),
                                       (floor, (1.300, 1.300), (1.560, 1.130), 4, 0.010), (floor, (2.150, 0.700), (1.980, 0.420), 4, 0.0),
                                       (floor, (2.000, 1.450), (2.300, 1.420), 4, 0.0), (floor, (1.000, 0.950), (1.250, 1.050), 4, 0.0)):
        wall.slate.rake(a, b, r, claws, 0.023, 0.0068, through)
    # the cloth has rotted away round the drain
    Y, X = np.mgrid[: floor.slate.H, : floor.slate.W] * floor.slate.px
    P = np.stack([X, Y], -1)[int((dv - 0.25) / floor.slate.px): int((dv + 0.25) / floor.slate.px), int((du - 0.25) / floor.slate.px): int((du + 0.25) / floor.slate.px)]
    at = np.s_[int((dv - 0.25) / floor.slate.px): int((dv + 0.25) / floor.slate.px), int((du - 0.25) / floor.slate.px): int((du + 0.25) / floor.slate.px)]
    rot = 0.093 - np.hypot(P[..., 0] - du, P[..., 1] - dv) + (geo.fbm(P, 16.0, 4, 77) - 0.5) * 0.050
    floor.slate.tear[at] = np.maximum(floor.slate.tear[at], rot)

    # -------- the cloth, what is behind it, what holds it together
    B, boards, nets, hw = Builder(), Builder(), Builder(), Hardware(76)
    lean = lambda *spots: (lambda U, Vv: np.clip(0.06 + sum(k * np.exp(-(((U - u) / a) ** 2 + ((Vv - v) / b) ** 2)) for u, v, a, b, k in spots), 0, 1.1))
    grease = dict(front=lean((0.98, 1.05, 0.20, 0.55, 0.85), (2.44, 1.00, 0.20, 0.60, 0.85), (0.05, 0.75, 0.30, 0.45, 0.75), (3.36, 0.75, 0.30, 0.45, 0.75)),
                  left=lean((0.05, 0.80, 0.34, 0.50, 0.85), (0.80, 0.55, 0.55, 0.30, 0.65), (1.6, 0.7, 0.5, 0.4, 0.5)),
                  right=lean((1.55, 0.80, 0.34, 0.50, 0.85), (0.70, 0.50, 0.55, 0.30, 0.65)),
                  floor=lean((du, dv - 0.5, 0.42, 0.60, 0.70), (1.15, 1.55, 0.35, 0.35, 0.6), (2.25, 1.55, 0.35, 0.35, 0.6), (1.7, 2.2, 1.2, 0.8, 0.45)))
    drained = lambda U, Vv: np.clip(1.05 * np.exp(-(((U - du) / 0.40) ** 2 + ((Vv - dv) / 0.34) ** 2)) + 0.40 * np.exp(-((Vv - 0.05) / 0.22) ** 2), 0, 1.1)
    tint = {'floor': (0.190, 0.160, 0.110)}
    for w, lost in ((front, 0.34), (left, 0.34), (right, 0.34), (floor, 0.5)):
        w.tufts(B, rng, fib, lost)
        ob = w.build(res * 1.1 if w is not front else res, root, tint=tint.get(w.name, (0.405, 0.362, 0.265)), floor=w is floor,
                     grease=grease[w.name], damp=drained if w is floor else None)
        w.sew(B, fib)
        w.filling(root, rng, fib, 1.0 if w is not floor else 0.8, down=0.040)
        w.boards(root, boards, nets)
    front.patch(root, hw, fib, rng, (3.235, 1.390 + 0.27), (0.150, 0.120), 0.12, (0.185, 0.165, 0.120), 21)
    front.patch(root, hw, fib, rng, (0.560, 1.340), (0.160, 0.130), -0.10, (0.225, 0.190, 0.130), 22, loose=0.35)
    left.patch(root, hw, fib, rng, (0.640, 1.215 - 0.02), (0.150, 0.180), 0.10, (0.185, 0.175, 0.140), 23, loose=0.30)
    right.patch(root, hw, fib, rng, (1.300, 1.830), (0.170, 0.130), 0.08, (0.215, 0.175, 0.105), 24)
    right.patch(root, hw, fib, rng, (0.700, 1.250), (0.150, 0.170), -0.16, (0.150, 0.140, 0.105), 25, loose=0.4)
    B.object('cell_buttons', mats.vcol('button', 0.55, 400.0, 0.0006), root)
    boards.object('cell_boards', ruin.timber(), root, smooth=False)
    nets.object('cell_netting', ruin.rusted(), root)
    hw.emit('cell_mending', root)
    _doorway(root, half, top, y0 + 0.040)
    _drain(root, floor)

    hw = Hardware(73)
    for w in (left, right):
        x = w.seams
        while x < w.size[0] - 0.05:
            v = np.linspace(0.03, z1 - 0.25, 170)
            v = v[(v < 1.02) | (v > 1.31)] if w is left and x < 1.5 else v
            for part in np.split(v, np.flatnonzero(np.diff(v) > 0.1) + 1):
                uv = np.stack([np.full_like(part, x), part], axis=1)
                p, n = w.surface(uv)
                p = p + n * (0.004 + 0.020 * smoothstep(0.62, 0.75, geo.noise(uv, 5.0, 90)))[:, None]
                hw.strap(p, n, width=0.040, thick=0.004, color=LEATHER * 0.75)
                for i in range(8, len(part), 17):
                    hw.rivet(p[i] + n[i] * 0.005, n[i], 0.009)
            x += w.seams
    hw.emit('cell_seams', root)

    v, q = geo.box((0, (y0 + y1) / 2, z1 + 0.06), (W + 0.3, D + 0.1, 0.1))
    geo.mesh_obj('cell_ceiling', v, q, color=np.tile((0.10, 0.09, 0.06), (8, 1)),
                 mat=mats.vcol('plaster', 0.85, 60.0, 0.004), parent=root, smooth=False)

    # both stools: the bound one's, and the one ours is backed onto (shots.CELL_SEAT)
    stool(root, 'strapped', cuffs=True)
    stool(root, 'ours', cuffs=True)
    sx, sy = 0.0, shots.CELL_SEAT['y']
    pts = []
    for _ in range(120):
        a, d = rng.uniform(0, geo.TAU), rng.uniform(0.18, 1.35) ** 1.2
        x = min(max(sx + math.cos(a) * d, x0 + 0.12), x1 - 0.12)
        y = min(max(sy + math.sin(a) * d * 0.8, y0 + 0.12), y1 - 0.12)
        pts.append((x, y, floor.place(np.array([[x - x0, y - y0]]))[0, 2] + 0.006))
    loose_feathers(np.array(pts), rng, marks, 'cell_feathers', (0.03, 0.12))
    down = next(o for o in marks.children if o.name.startswith('cell_feathers')).data       # trodden, most of them
    rest = geo.mesh_arrays(down)[0]
    tread = 0.16 + 0.74 * geo.noise(np.round(rest / 0.06) * 0.06, 9.0, 57)[:, None] ** 1.6 * (1.0, 0.95, 0.85)
    old = np.empty(len(rest) * 4, np.float32)
    down.attributes['col'].data.foreach_get('color', old)
    geo.set_attr(down, 'col', old.reshape(-1, 4)[:, :3] * tread, 'FLOAT_COLOR')
    # what has fallen out: drifts of straw under each gutted square and along the walls, trodden thin in the middle
    m = 5600
    drift = [((1.60, 20.42), 0.20, 1.5), ((-1.52, 20.45), 0.20, 1.5), ((-1.50, 21.24), 0.26, 2.2), ((1.50, 21.40), 0.26, 2.4),
             ((-1.50, 20.66), 0.18, 1.2), ((0.72, 20.46), 0.14, 0.7), ((-0.76, 20.48), 0.16, 0.8), ((0.0, 21.2), 0.75, 0.9)]
    share = np.array([d[2] for d in drift])
    which = rng.choice(len(drift), m, p=share / share.sum())
    xy = np.array([d[0] for d in drift])[which] + rng.normal(0, 1, (m, 2)) * np.array([d[1] for d in drift])[which][:, None]
    xy = np.clip(xy, (x0 + 0.05, y0 + 0.03), (x1 - 0.05, y1 - 0.1))
    xy = xy[np.hypot(xy[:, 0] - DRAIN[0], xy[:, 1] - DRAIN[1]) > 0.07]
    m = len(xy)
    pile = np.max([d[2] * 0.012 * np.exp(-((xy - d[0]) ** 2).sum(1) / d[1] ** 2) for d in drift[:-1]], axis=0)
    z = floor.place(xy - (x0, y0))[:, 2] + 0.002 + pile * rng.random(m)
    a = rng.uniform(0, geo.TAU, m)
    way = np.stack([np.cos(a), np.sin(a), rng.normal(0.02, 0.10, m)], 1)
    P = padding.straws(rng, np.column_stack([xy, z]), way, rng.uniform(0.015, 0.085, m), 0.05, 0.0)
    P[..., 2] = np.maximum(P[..., 2], z[:, None] - 0.004)
    fib.add(P, rng.uniform(0.0005, 0.0012, m), padding.STRAW * rng.uniform(0.25, 1.7, (m, 1)))
    fib.emit('cell_straw', marks)

    # One caged bulb on the camera's side, just over the top of the picture and off to one side: both faces and the
    # necks under them take it, the padding is raked by it, and everything behind falls away. Any higher and each head
    # blacks out its own neck. The other light is the corridor's own, when the door stands open.
    caged_bulb('cell_lamp', BULB, (0.0, -0.45, -0.89), root, color=(1.0, 0.775, 0.495), power=150.0, strength=60.0, radius=0.075)
    for ob in root.children:
        if ob.name.startswith('cell_lamp_bulb'):
            ob.visible_shadow = False
    for ob in root.children:
        if ob.type == 'LIGHT':
            ob.visible_camera = False
    haze_box('cell_haze', (x0 + 0.02, y0 + 0.02, 0.01), (x1 - 0.02, y1 - 0.02, z1 - 0.02), 0.020, root)
    set_isolation(root, 0.0)
    return root
