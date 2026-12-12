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

from . import geo, mats
from .door import DOOR_H, DOOR_W, HALF, SIDE_DOORS, set_eyes, side_door
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import Hardware
from .props import MOON, WARM, caged_bulb, haze_box, lettering, light, loose_feathers

HEIGHT = shots.CORRIDOR['height']
Y0, Y1 = shots.CORRIDOR['y0'], shots.CORRIDOR['y1']
DAY0, DAY1 = shots.DAYROOM['y0'], shots.DAYROOM['y1']
DOOR0, DOOR1 = shots.DAYDOOR
FAR = shots.DAYROOM['x0']                  # day-room face of the corridor's right wall
END = shots.CELL['y0']                     # cell face of the end wall
DADO = 1.37
GREEN = V(0.082, 0.180, 0.135)
PAINT = (0.250, 0.330, 0.230)
LAMPS = ((2.4, 55.0), (6.2, 48.0), (10.4, 40.0), (14.6, 45.0), (18.3, 24.0))     # y, watts


def _undulation(x, y):
    p = np.stack([x, y], axis=-1)
    z = (geo.fbm(p, 1.25, 3, 201) - 0.5) * 0.014
    z -= 0.0035 * np.exp(-((x - 0.18) / 0.30) ** 2)          # a path worn down the middle
    return z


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
    """An axis-aligned box given by its faces."""
    v, q = geo.box(((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2), (xb - xa, yb - ya, zb - za))
    B.add(v, q, color=color)


def peeling(root, rng, name, origin, u, v, n, ulim, height, paint, seed, hole=None, res=None, cutout=None):
    """Plaster with paint lifting off it, as real relief."""
    P_ = []
    if res is None and ulim[1] - ulim[0] > 11:          # fine near the front door, coarser far down
        spans = ((ulim[0], ulim[0] + 10, 0.0085), (ulim[0] + 10, ulim[1], 0.015))
    else:
        spans = ((ulim[0], ulim[1], res or 0.0085),)
    for part, (a, b, step) in enumerate(spans):
        nu, nv = int((b - a) / step) + 1, int(height / step) + 1
        U, Vv = np.meshgrid(np.linspace(a, b, nu), np.linspace(0, height, nv), indexing='ij')
        p2 = np.stack([U, Vv], axis=-1)
        m = geo.fbm(p2, 1.7, 5, seed, 0.58) + (geo.noise(p2, 11.0, seed + 1) - 0.5) * 0.16 \
            + (geo.noise(p2, 34.0, seed + 2) - 0.5) * 0.06
        m += 0.12 * smoothstep(height - 0.5, height, Vv) + 0.10 * smoothstep(0.25, 0.0, Vv)
        thr = 0.575
        painted = smoothstep(thr + 0.006, thr - 0.006, m)
        edge = np.exp(-((m - (thr - 0.014)) / 0.016) ** 2) * painted
        curl = geo.noise(p2, 7.0, seed + 3)
        off = painted * 0.0035 + edge * 0.011 * smoothstep(0.40, 0.75, curl)
        off += (geo.fbm(p2, 18.0, 3, seed + 4) - 0.5) * 0.004 * (1 - painted) + (geo.noise(p2, 2.0, seed + 5) - 0.5) * 0.008
        col = np.zeros(U.shape + (3,))
        col[:] = paint

        def mix(mask, c, k=1.0):
            mm = (mask * k)[..., None]
            col[:] = col * (1 - mm) + np.array(c) * mm

        mix(smoothstep(0.45, 0.72, geo.fbm(p2, 3.2, 5, seed + 6)), (0.17, 0.19, 0.11), 0.7)
        bare = V(0.33, 0.285, 0.19)
        plaster = bare * (0.6 + 0.8 * geo.fbm(p2, 8.0, 4, seed + 7))[..., None]
        deep = smoothstep(0.65, 0.70, m)[..., None]
        plaster = plaster * (1 - deep) + V(0.145, 0.075, 0.038) * deep
        col = col * painted[..., None] + plaster * (1 - painted[..., None])
        col *= (1 + 0.45 * edge)[..., None]
        run = geo.fbm(np.stack([U * 15.0, Vv * 0.8], axis=-1), 1.0, 4, seed + 8)
        mix(smoothstep(0.55, 0.72, run) * smoothstep(height * 0.1, height, Vv), (0.105, 0.065, 0.022), 0.8)
        stain = geo.fbm(p2, 1.1, 5, seed + 9)
        mix(smoothstep(0.58, 0.68, stain), (0.15, 0.10, 0.035), 0.6)
        mix(np.exp(-((stain - 0.58) / 0.008) ** 2), (0.07, 0.045, 0.015), 0.7)
        mix(smoothstep(height - 0.35, height, Vv) * smoothstep(0.45, 0.65, geo.fbm(p2, 9.0, 4, seed + 10)),
            (0.022, 0.028, 0.014), 0.85)
        P = origin + u * U[..., None] + v * Vv[..., None] + n * off[..., None]
        faces = geo.grid_faces(nu, nv)
        if np.dot(np.cross(u, v), n) < 0:
            faces = faces[:, ::-1]
        if hole is not None or cutout is not None:
            cu = (U[:-1, :-1] + U[1:, 1:]) / 2
            cv = (Vv[:-1, :-1] + Vv[1:, 1:]) / 2
            mask = hole(cu, cv) if hole else False
            if cutout is not None:
                mask = mask | cutout(cu, cv)
            faces = faces[~mask.ravel()]
        geo.mesh_obj('%s_%d' % (name, part), P.reshape(-1, 3), faces, color=col.reshape(-1, 3),
                     mat=mats.vcol('plasterpaint', 0.62, 90.0, 0.003), parent=root)
        P_.append((U, Vv, edge, curl))
    # loose flakes hanging off the edges
    U, Vv, edge, curl = P_[0]
    cand = np.argwhere((edge > 0.7) & (curl > 0.55))
    if len(cand) == 0:
        return
    pick = cand[rng.choice(len(cand), min(int(32 * (ulim[1] - ulim[0])), len(cand)), replace=False)]
    F = Builder()
    for i, j in pick:
        if hole is not None and hole(U[i:i + 1, j:j + 1], Vv[i:i + 1, j:j + 1]).any():
            continue
        c = origin + u * U[i, j] + v * Vv[i, j] + n * 0.006
        a = rng.uniform(0, 6.3)
        t = u * math.cos(a) + v * math.sin(a)
        s = np.cross(n, t)
        ln, wd = rng.uniform(0.012, 0.05), rng.uniform(0.008, 0.026)
        rows = []
        for k in np.linspace(0, 1, 6):
            lift = n * (ln * rng.uniform(0.4, 0.9) * k * k)
            w = wd * (1 - k * 0.75) * rng.uniform(0.7, 1.2)
            rows.append([c + t * ln * k + s * w + lift, c + t * ln * k - s * w + lift])
        # Cut the transom after drawing the flakes so later doors and loose feathers keep their seed.
        tint = V(*paint) * rng.uniform(0.7, 1.5)
        if cutout is None or not cutout(U[i, j], Vv[i, j]):
            F.add(np.array(rows).reshape(-1, 3), geo.grid_faces(6, 2), color=tint)
    if F.n:
        F.object(name + '_flakes', mats.vcol('plasterpaint', 0.62, 90.0, 0.003), root, smooth=False)


# ---------------------------------------------------------------- the corridor itself

@mats.cached
def _corridor_glaze():
    """Kiln ripple under a continuous glaze. Mineral runs soften the reflection where it has dulled."""
    t = mats.Tree('corridor_glaze')
    pos = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    cloud = t.noise(pos, 5.5, 4, 0.61)
    runs = t.noise(t.vmath('MULTIPLY', pos, (22.0, 22.0, 1.8)), 1.0, 4, 0.58)
    scale = t.math('MULTIPLY', t.ramp(runs, 0.50, 0.72), t.ramp(cloud, 0.38, 0.64))
    base = t.vmath('MULTIPLY', col, t.ramp(cloud, 0.30, 0.69, 0.79, 1.08))
    base = t.mix(t.math('MULTIPLY', scale, 0.65), base, (0.068, 0.054, 0.030))
    ripple = t.noise(pos, 18.0, 3, 0.52)
    rough = t.math('ADD', t.ramp(ripple, 0.30, 0.72, 0.18, 0.29), t.math('MULTIPLY', scale, 0.23))
    t.surface(t.principled(Base_Color=base, Roughness=rough, IOR=1.52, Normal=t.bump(ripple, 0.00075, 0.45)))
    return t.m


def _hall_dado(root, name, rng, frame, a, b, height, **kw):
    # Keep flat fracture faces and skirting out of the smoothed, glazed mesh.
    worn, pressed = Builder(), Builder()
    dado(worn, rng, frame, a, b, height, pressed=pressed, **kw)
    pressed.object(name, _corridor_glaze(), root)
    worn.object(name + '_worn', mats.tile_glaze(), root, smooth=False)


def _floor(root, rng):
    B = Builder()
    frame = (V(0, 0, 0), V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))

    def colour(i, j, mid):
        c = V(0.30, 0.265, 0.185) if (i + j) % 2 else V(0.048, 0.070, 0.055)
        if abs(mid[0]) > HALF - 0.17:
            c = V(0.060, 0.032, 0.022)
        return c * rng.uniform(0.75, 1.15)

    zfn = lambda x, y: float(_undulation(np.array(x), np.array(y)))
    split = Y0 + 64 * 0.156
    tiled(B, rng, frame, (-HALF, HALF), (Y0, split), (0.156, 0.156), 0.0045, colour, zfn=zfn, crack=0.10,
          missing=0.010)
    tiled(B, rng, frame, (-HALF, HALF), (split, END), (0.156, 0.156), 0.0045, colour, zfn=zfn, crack=0.04,
          missing=0.006)
    B.object('corridor_tiles', mats.tile_glaze(), root, smooth=False)
    x = np.linspace(-HALF - 0.02, HALF + 0.02, 150)
    y = np.linspace(Y0 - 0.02, END, 1000)
    X, Y = np.meshgrid(x, y, indexing='ij')
    Z = _undulation(X, Y) - 0.0045 + (geo.noise(np.stack([X, Y], axis=-1), 55.0, 202) - 0.5) * 0.002
    P = np.stack([X, Y, Z], axis=-1)
    col = V(0.060, 0.050, 0.032) * (0.5 + geo.fbm(P, 7.0, 4, 203))[..., None]
    geo.mesh_obj('corridor_grout', P.reshape(-1, 3), geo.grid_faces(len(x), len(y)), color=col.reshape(-1, 3),
                 mat=mats.vcol('concrete', 0.55, 180.0, 0.002), parent=root)
    v, q = geo.box((0, (Y0 + END) / 2, -0.0022), (2 * HALF, END - Y0, 0.0001))
    geo.mesh_obj('corridor_water', v, q[1:2], mat=mats.water(), parent=root, smooth=False)
    # dirt, grit and flakes of paint lying about
    n = 2400
    x = np.sign(rng.random(n) - 0.5) * (HALF - 0.02 - rng.random(n) ** 3 * 0.9)
    y = rng.uniform(Y0 + 0.1, Y1 - 0.2, n)
    G = Builder()
    for i in range(n):
        r = rng.uniform(0.002, 0.011) * (1.5 if abs(x[i]) > HALF - 0.12 else 1.0)
        z = float(_undulation(np.array(x[i]), np.array(y[i]))) + r * 0.12
        flake = rng.random() < 0.35
        vv, qq = geo.ellipsoid((x[i], y[i], z), (r * (1.8 if flake else 1), r, r * (0.10 if flake else 0.5)),
                               rot=geo.rot_z(rng.uniform(0, 6.3)), nu=5, nv=7)
        col = V(0.16, 0.22, 0.15) if flake and rng.random() < 0.6 else V(0.09, 0.07, 0.04)
        G.add(vv, qq, color=col * rng.uniform(0.5, 1.5))
    G.object('corridor_grit', mats.vcol('grit', 0.8, 200.0, 0.001), root, smooth=False)


def _walls(root, rng):
    mortar = Builder()
    for side in (-1, 1):
        n = V(-side, 0, 0)
        frame = (V(side * HALF, 0, 0), V(0, 1, 0), V(0, 0, 1), n)
        doors = [(y - DOOR_W / 2, y + DOOR_W / 2) for s, y, _ in SIDE_DOORS if s == side]
        solid = ((Y0, Y1),) if side < 0 else ((Y0, DAY0), (DAY1, Y1))
        inside = lambda a, b: any(s0 - 0.05 < a < s1 + 0.05 for s0, s1 in doors)
        for part, (a, b) in enumerate(solid):
            _hall_dado(root, 'corridor_dado%d_%d' % (side, part), rng, frame, a, b, DADO, skip=inside)
            here = [s for s in doors if a <= s[0] and s[1] <= b]
            edges = [a] + [e for s in here for e in (s[0] - 0.07, s[1] + 0.07)] + [b]
            for k, (c, d) in enumerate(zip(edges[::2], edges[1::2])):
                x = side * (HALF - 0.004)
                capping(root, 'corridor_cap%d_%d_%d' % (side, part, k), (x, c, DADO + 0.016), (x, d, DADO + 0.016))
                xa, xb = sorted((side * (HALF + 0.012), side * (HALF + 0.112)))
                block(mortar, xa, xb, c, d, 0.0, DADO, (0.075, 0.062, 0.040))
            peeling(root, rng, 'corridor_upper%d_%d' % (side, part), V(side * HALF, 0, DADO), V(0, 1, 0), V(0, 0, 1),
                    n, (a, b), HEIGHT - DADO, PAINT, seed=210 + side,
                    hole=lambda U, Vv: np.logical_or.reduce(
                        [(U > c - 0.05) & (U < d + 0.05) & (Vv < DOOR_H + 0.06 - DADO) for c, d in doors]))
    mortar.object('corridor_mortar', mats.vcol('mortar', 0.85, 150.0, 0.003), root, smooth=False)
    peeling(root, rng, 'corridor_ceiling', V(-HALF, 0, HEIGHT), V(0, 1, 0), V(1, 0, 0), V(0, 0, -1), (Y0, Y1),
            2 * HALF, (0.235, 0.215, 0.155), seed=215)


def _screen(root, rng):
    """The day-room side of the corridor: a tiled half wall, iron bars above, the double-width doorway."""
    hw = Hardware(90)
    iron, wood, core = Builder(), Builder(), Builder()
    bar_paint = (0.030, 0.036, 0.030)
    for part, (a, b) in enumerate(((DAY0 + 0.07, DOOR0 - 0.07), (DOOR1 + 0.07, DAY1 - 0.07))):
        for x, nx in ((HALF, -1.0), (FAR, 1.0)):
            frame = (V(x, 0, 0), V(0, 1, 0), V(0, 0, 1), V(nx, 0, 0))
            name = 'corridor_dwarf%d_%d' % (part, int(nx) + 1)
            if nx < 0:
                _hall_dado(root, name, rng, frame, a, b, 0.851, cap_row=False)
            else:
                B = Builder()
                dado(B, rng, frame, a, b, 0.851, cap_row=False)
                B.object(name, mats.tile_glaze(), root, smooth=False)
        block(core, HALF + 0.012, FAR - 0.012, a, b, 0.0, 0.851, (0.075, 0.062, 0.040))
        block(wood, HALF - 0.045, FAR + 0.045, a - 0.02, b + 0.02, 0.851, 0.885, (0.080, 0.045, 0.022))
        block(wood, HALF - 0.025, FAR + 0.025, a - 0.02, b + 0.02, 0.885, 0.925, (0.095, 0.052, 0.024))
        xm = (HALF + FAR) / 2
        n = int(round((b - a) / 0.235))
        ys = a + (np.arange(n) + 0.5) * (b - a) / n
        for y in ys:
            v, q, t = geo.tube(np.array([(xm, y, 0.92), (xm, y, HEIGHT + 0.01)]), 0.0115, 12)
            iron.add(v, q, t, color=bar_paint)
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
    iron.object('corridor_screen', mats.rust(), root, smooth=False)
    wood.object('corridor_screen_wood', mats.vcol('wood', 0.5, 90.0, 0.002), root, smooth=False)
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
    mortar, jamb = Builder(), Builder()
    for part, (a, b) in enumerate(((-HALF, -half - 0.07), (half + 0.07, HALF))):
        _hall_dado(root, 'corridor_end_dado%d' % part, rng, frame, a, b, DADO)
        capping(root, 'corridor_end_cap%d' % part, (a, Y1 - 0.004, DADO + 0.016), (b, Y1 - 0.004, DADO + 0.016))
        block(mortar, a, b, Y1 + 0.012, END - 0.002, 0.0, HEIGHT, (0.075, 0.062, 0.040))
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
    jamb.object('corridor_celljamb', mats.rust(), root, smooth=False)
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
    light(key + '_light', 'AREA', (c[0] * 0.45, y - 0.80, 2.30), 5.0, WARM, root, target=tuple(c), size=0.25)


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


def _bucket(root, x, y):
    prof = [(0.095, 0.0), (0.118, 0.20), (0.124, 0.215), (0.118, 0.222), (0.110, 0.205), (0.090, 0.012), (0.002, 0.012)]
    th = np.linspace(0, geo.TAU, 48, endpoint=False)
    v = np.array([[(x + r * math.cos(a), y + r * math.sin(a), z) for a in th] for r, z in prof])
    geo.mesh_obj('bucket', v.reshape(-1, 3), geo.grid_faces(len(prof), 48, True),
                 color=np.tile((0.09, 0.10, 0.09), (len(prof) * 48, 1)), mat=mats.rust(), parent=root)


def hanging_lamp(parent, name, x, y, drop, power, height=HEIGHT, index=0):
    """Enamel shade on a conduit with a caged bulb under it. Returns the lamp's own empty."""
    root = geo.empty(name, parent)
    root['kind'], root['index'], root['power'] = 'lamp', index, power
    z = height - drop
    B = Builder()
    v, q, t = geo.tube(np.array([(x, y, height), (x, y, z + 0.05)]), 0.011, 8)
    B.add(v, q, t, color=(0.03, 0.03, 0.025))
    prof = [(0.025, 0.09), (0.055, 0.075), (0.13, 0.035), (0.205, 0.0), (0.200, -0.006), (0.125, 0.022), (0.05, 0.05)]
    th = np.linspace(0, geo.TAU, 48, endpoint=False)
    s = np.array([[(x + r * math.cos(a), y + r * math.sin(a), z + h) for a in th] for r, h in prof])
    B.add(s.reshape(-1, 3), geo.grid_faces(len(prof), 48, True), color=(0.045, 0.085, 0.060))
    B.object(name + '_shade', mats.rust(), root)
    caged_bulb(name, (x, y, z + 0.04), (0, 0, -1), root, power=power, strength=26.0, radius=0.062)
    return root


def set_lamps(root, t):
    """The stutter the animatic uses, from film time alone."""
    for lamp in root.children_recursive:
        if lamp.get('kind') != 'lamp':
            continue
        i = lamp['index']
        x = math.sin((int(t * 11) + i * 37) * 91.7) * 4375.85
        dip = 0.22 if (x - math.floor(x)) < (0.12 if i in (1, 3) else 0.025) else 1.0
        for ob in lamp.children:
            if ob.type == 'LIGHT':
                ob.data.energy = lamp['power'] * dip
            elif '_bulb' in ob.name:
                for node in ob.data.materials[0].node_tree.nodes:
                    if node.type == 'EMISSION':
                        node.inputs['Strength'].default_value = 26.0 if dip == 1.0 else 3.0


def set_corridor(root, t, eye=None):
    set_lamps(root, t)
    set_eyes(root, t, eye)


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
    _pipes(root)
    radiator(root, HALF - 0.10, 3.16)
    wheel(root, V(-HALF + 0.10, 3.42, 0.272), 0.17, math.pi / 2 + 0.16)
    _bucket(root, HALF - 0.20, 4.50)

    for i, (y, power) in enumerate(LAMPS):
        hanging_lamp(root, 'lamp_bird' if i == 0 else 'lamp_%d' % i, 0.0, y, 0.55, power, index=i)
    # the key and fills of the approved still, then the same pattern on down the corridor
    light('corridor_key', 'AREA', (-0.95, 2.05, 2.30), 24.0, WARM, root, target=(-0.14, 4.0, 0.70), size=0.35)
    light('corridor_cool', 'AREA', (1.30, 2.9, 1.7), 8.0, MOON, root, target=(-0.14, 3.8, 0.65), size=0.6)
    light('corridor_low', 'AREA', (0.95, 1.5, 0.55), 3.0, WARM, root, target=(-0.14, 3.55, 0.40), size=0.8)
    for k, (x, y, colour, watts) in enumerate(((-1.30, 8.0, MOON, 7.0), (1.30, 12.4, WARM, 6.0),
                                               (-1.30, 15.6, MOON, 8.0))):
        light('corridor_fill%d' % k, 'AREA', (x, y, 2.0), watts, colour, root, target=(0.0, y + 1.0, 0.3), size=0.6)

    n = 80
    y = rng.uniform(1.0, Y1 - 0.6, n)
    x = rng.uniform(-HALF + 0.08, HALF - 0.08, n)
    pts = np.stack([x, y, _undulation(x, y) + 0.004], axis=1)
    loose_feathers(pts, rng, root, 'corridor_feathers', (0.04, 0.12))
    haze_box('corridor_haze', (-HALF + 0.02, Y0, 0.0), (HALF - 0.02, Y1 - 0.06, HEIGHT - 0.01), 0.023, root)
    set_corridor(root, 0.0)
    return root
