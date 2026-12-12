"""The isolation cell: tufted canvas padding, scratched bicycles, a restraint stool, a padded door.

`build_cell()` returns a dict with the root empty; the pelican sits at the origin, the camera
looks toward +Y. Walls: x = +-1.75, y = 1.25 (back) and -2.6, height 3 m.
"""

import math

import numpy as np

from . import geo, mats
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


def _ward_stool(parent, centre, top):
    """The cell's restraint stool: a thick worn plank seat with an iron hoop, on four splayed legs braced
    low down and shod with iron plates bolted to the floor. It has to read as a stool from the back wall,
    with the bird's own legs in front of it, so the seat overhangs and there is daylight between the legs."""
    cx, cy = centre
    under = top - SEAT_THICK                             # underside of the seat
    hw = Hardware(75)
    pale, base, grime = V(0.40, 0.265, 0.135), V(0.185, 0.103, 0.045), V(0.050, 0.030, 0.015)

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
                 mat=mats.vcol('wood', 0.5, 90.0, 0.002), parent=parent)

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
    wood.object('stool_legs', mats.vcol('wood', 0.5, 90.0, 0.002), parent)
    iron.object('stool_iron', mats.rust(), parent, smooth=False)
    hw.emit('stool', parent)


def stool(parent, name):
    x, y, top = stool_spot(name)
    if name == 'pedaller':                       # its legs go round beside it: the narrow barrel stool
        _seat(parent, (x, y), top)
    else:
        _ward_stool(parent, (x, y), top)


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
                ob.hide_render = ob.hide_viewport = ours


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


def build_isolation(parent=None, res=0.0075, seed=9):
    """The padded cell at the end of the corridor (shots.CELL), open at the front for door.build_cell_door().

    The film's camera stands at the back wall looking at the door, with the two bound birds on their stools
    between. The lighting is the approved still's rig, turned to face them. Returns the root.
    """
    import shots

    c = shots.CELL
    x0, x1, y0, y1, z1, half, top = (c['x0'], c['x1'], c['y0'], c['y1'], c['height'], c['door_half'],
                                     c['door_height'])
    bx, by = shots.ACTORS['strapped']['x'], shots.ACTORS['strapped']['y']
    W, D = x1 - x0, y1 - y0
    root = geo.empty('isolation', parent)
    rng = np.random.default_rng(seed)

    back = Wall('back', (x0, y1, 0), (1, 0, 0), (0, 0, 1), (W, z1), seed=100)
    left = Wall('left', (x0, y0, 0), (0, 1, 0), (0, 0, 1), (D, z1), seed=200)
    right = Wall('right', (x1, y1, 0), (0, -1, 0), (0, 0, 1), (D, z1), seed=300)
    # the door wall: thinner than the others, which leaves the orderlies a little more room beside the door
    front = Wall('front', (x1, y0, 0), (-1, 0, 0), (0, 0, 1), (W, z1), depth=0.045, seed=400,
                 holes=((x1 - half - 0.01, x1 + half + 0.01, -0.01, top + 0.04),))
    # the padded floor stands about 45 mm proud, where shots.ground() puts the feet
    floor = Wall('floor', (x0, y0, 0.017), (1, 0, 0), (0, 1, 0), (W, D), depth=0.032, cell=(0.86, 0.86),
                 seed=500, seams=0.875)
    canvas, white = cell_padding(), (0.46, 0.45, 0.37)
    back.build(res * 3, root, mat=canvas, fresh=white)                 # behind the lens: bounce light only
    for w in (left, right, front):
        w.build(res, root, mat=canvas, fresh=white)
    floor.build(res, root, tint=(0.20, 0.17, 0.11), floor=True, mat=canvas, fresh=(0.34, 0.33, 0.27))
    B = Builder()
    for w in (left, right, front, floor):
        w.buttons(B, rng)
    B.object('cell_buttons', mats.vcol('button', 0.55, 400.0, 0.0006), root)
    _doorway(root, half, top, y0 + 0.040)

    hw = Hardware(73)
    for w in (left, right):
        x = w.seams
        while x < w.size[0] - 0.05:
            v = np.linspace(0.03, z1 - 0.25, 170)
            uv = np.stack([np.full_like(v, x), v], axis=1)
            p, n = w.surface(uv)
            hw.strap(p + n * 0.002, n, width=0.040, thick=0.004, color=LEATHER * 0.75)
            for i in range(8, 170, 17):
                hw.rivet(p[i] + n[i] * 0.007, n[i], 0.009)
            x += w.seams
    hw.emit('cell_seams', root)

    v, q = geo.box((0, (y0 + y1) / 2, z1 + 0.06), (W + 0.3, D + 0.1, 0.1))
    geo.mesh_obj('cell_ceiling', v, q, color=np.tile((0.16, 0.15, 0.11), (8, 1)),
                 mat=mats.vcol('plaster', 0.85, 60.0, 0.004), parent=root, smooth=False)

    # what the patient left behind: every bicycle wrong; u runs along each wall, v is height
    marks = geo.empty('cell_marks', root)
    marks['kind'] = 'patient'
    r = np.random.default_rng(seed + 1)

    def on(wall, strokes, **kw):
        scratch(strokes, wall.surface, r, parent=marks, name='scratch_' + wall.name, **kw)

    # the words are read across the cell, a little past the focus: heavy, blunt-ended strokes
    def words(wall, text, u, v, h, width):
        on(wall, letters(text, u, v, h, r, clear=True), width=width, taper=0.006, tip=0.7, lift=0.0055)

    def tallies(wall, u0, v0, groups, width):
        strokes = []
        for g in range(groups):
            x, y = u0 + (g % 3) * 0.14, v0 - (g // 3) * 0.14
            for k in range(4):
                strokes.append(np.array([(x + k * 0.022, y), (x + k * 0.022 + r.normal(0, 0.006), y + 0.09)]))
            if g < groups - 1:
                strokes.append(np.array([(x - 0.015, y + 0.015), (x + 0.082, y + 0.07)]))
        on(wall, strokes, width=width)

    # The camera faces the door. Words go on the door wall above the two birds' heads (they hide it lower
    # down), either side of the doorway; at the end of the film the frame stops at v = 1.89 there. On the
    # door wall u runs from the screen's left; of the side walls only the metre next to the door wall is in
    # the picture, and they are seen so aslant that the quilting breaks up small letters.
    words(front, 'WHO CLOSED', 0.11, 1.765, 0.085, 0.0095)
    words(front, 'THE TAB', 0.22, 1.645, 0.085, 0.0095)
    words(front, 'AGAIN', 0.07, 1.525, 0.075, 0.0085)
    words(front, 'NO DOWN TUBE', 2.48, 1.770, 0.070, 0.0082)
    words(front, 'THE LEFT FOOT', 2.46, 1.650, 0.068, 0.0080)
    words(front, 'AGAIN', 3.00, 1.530, 0.072, 0.0082)
    on(front, bicycle(0.30, 0.98, 0.36, r, 'through'), width=0.0070)
    on(front, bicycle(2.70, 1.00, 0.40, r, 'no_down_tube'), width=0.0075)
    tallies(front, 0.22, 0.62, 6, 0.0055)
    words(left, 'IT WAS A', 0.14, 1.575, 0.092, 0.0100)
    words(left, 'PELICAN', 0.17, 1.430, 0.092, 0.0100)
    on(left, bicycle(0.28, 0.98, 0.42, r, 'through'), width=0.0072)
    on(left, bicycle(0.40, 1.82, 0.26, r, 'odd'), width=0.0060)
    words(right, 'IT WAS A', 2.58, 1.600, 0.092, 0.0100)
    words(right, 'PELICAN', 2.61, 1.455, 0.092, 0.0100)
    on(right, bicycle(2.72, 1.02, 0.40, r, 'no_down_tube'), width=0.0072)
    tallies(right, 2.74, 0.62, 9, 0.0055)

    # both stools: the bound one's, and the one ours is backed onto (shots.CELL_SEAT)
    stool(root, 'strapped')
    stool(root, 'ours')
    sx, sy = 0.0, shots.CELL_SEAT['y']
    pts = []
    for _ in range(90):
        a, d = rng.uniform(0, geo.TAU), rng.uniform(0.18, 1.35) ** 1.2
        x = min(max(sx + math.cos(a) * d, x0 + 0.12), x1 - 0.12)
        y = min(max(sy + math.sin(a) * d * 0.8, y0 + 0.12), y1 - 0.12)
        pts.append((x, y, floor.place(np.array([[x - x0, y - y0]]))[0, 2] + 0.006))
    loose_feathers(np.array(pts), rng, marks, 'cell_feathers', (0.04, 0.13))

    # lit from the camera's side: the birds face it. A warm key on the bound one, a softer whiter lamp on
    # ours so the two do not merge, the moon across the bound one, a cool rim from beside the door.
    light('cell_key', 'AREA', (-1.46, 22.82, 2.22), 19.0, WARM, root, target=(-0.25, 21.85, 1.0), size=0.53)
    light('cell_ours', 'AREA', (1.35, 22.80, 2.05), 11.0, (0.95, 0.92, 0.86), root, target=(0.55, 21.85, 1.0),
          size=0.54)
    # A cold strip of corridor light skims the nape and leaves a sliver on the wet bill.
    edge = light('cell_transom', 'AREA', (-0.12, y0 + 0.32, 2.08), 22.0, MOON, root,
                 target=(bx, by + 0.18, 1.40), size=0.74)
    edge.data.shape, edge.data.size_y = 'RECTANGLE', 0.17
    # over the doorway side, for the writing; the point light sits in its own bulb, which would shadow it
    caged_bulb('cell_ceiling_lamp', (0.0, y0 + 0.95, z1 + 0.005), (0, 0, -1), root, power=14.0, strength=5.0,
               radius=0.065)
    for ob in root.children:
        if ob.name.startswith('cell_ceiling_lamp_bulb'):
            ob.visible_shadow = False
    moon = V(max(bx - 1.55, x0 + 0.14), min(by + 0.75, y1 - 0.30), 2.55)
    aim_at = V(bx + 0.05, by - 0.05, 1.05)
    light('cell_moon', 'SPOT', tuple(moon), 260.0, MOON, root, target=tuple(aim_at), size=0.055,
          spot=math.radians(46), blend=0.4)
    bars = Builder()
    d = norm(aim_at - moon)
    across = norm(np.cross(d, (0.0, 0.0, 1.0)))
    for k in range(-2, 3):
        p = moon + d * 0.28 + across * k * 0.045
        v, q, t = geo.tube(np.array([p + V(0, 0, -0.2), p + V(0, 0, 0.2)]), 0.008, 8)
        bars.add(v, q, t, color=(0.02, 0.02, 0.02))
    # only their shadow is wanted: the film's cameras can look straight at where they hang
    bars.object('cell_window_bars', mats.vcol('iron', 0.5, 220.0, 0.001, metal=0.8), root).visible_camera = False
    light('cell_fill', 'AREA', (x1 - 0.15, y0 + 0.40, 1.5), 4.0, (0.62, 0.72, 0.85), root, target=(0.4, by, 0.9),
          size=1.2)
    for ob in root.children:
        if ob.type == 'LIGHT':
            ob.visible_camera = False                      # the cool one hangs in the middle of the picture
    haze_box('cell_haze', (x0 + 0.02, y0 + 0.02, 0.01), (x1 - 0.02, y1 - 0.02, z1 - 0.02), 0.028, root)
    set_isolation(root, 0.0)
    return root
