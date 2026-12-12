"""The day room (shots.DAYROOM): worn boards, tiled and peeling walls, barred windows letting in the
storm's light, the cheval mirror, the table with the half-built spoon bicycle, the pedaller's stool, the
wall wheel and its chalk tallies, the rocker's floor pad, an iron bed, a wheelchair, a stopped clock.

build_dayroom() returns the root. set_dayroom(root, t) moves the slipping spoon and the lamps.
Its west wall (the iron screen and doorway) is the corridor's, so build both.
"""

import math

import numpy as np

import shots

from . import geo, mats
from .cell import Wall, stool
from .corridor import block, capping, dado, hanging_lamp, peeling, radiator, set_lamps, tile, wheel
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware
from .props import MOON, WARM, bicycle, caged_bulb, haze_box, lettering, letters, light, loose_feathers, scratch

X0, X1 = shots.DAYROOM['x0'], shots.DAYROOM['x1']
Y0, Y1 = shots.DAYROOM['y0'], shots.DAYROOM['y1']
HEIGHT = shots.DAYROOM['height']
DADO = 1.214
TILE_GREEN = V(0.070, 0.150, 0.128)
UPPER = (0.285, 0.290, 0.205)
MIRROR_AHEAD = 0.85                       # as the animatic stands it in front of the arguer
MIRROR_W, MIRROR_H = 1.48, 1.63           # the pane
# watts, set against the lighting estimate (stills/sets.py --light)
PENDANT, SCONCE, WINDOW_WATTS, CEILING_FILL = 46.0, 16.0, 58.0, 12.0
TABLE_X, TABLE_Y, TABLE_TOP = 6.6, 12.85, 0.462


# ---------------------------------------------------------------- materials

@mats.cached
def old_wood():
    t = mats.Tree('old_wood')
    col = t.attr('col').outputs['Color']
    pos = t.n('NewGeometry').outputs['Position']
    grain = t.noise(t.vmath('MULTIPLY', pos, (55.0, 2.2, 55.0)), 1.0, 6, 0.65, 1.2)
    base = t.vmath('MULTIPLY', col, t.ramp(grain, 0.3, 0.7, 0.55, 1.35))
    wear = t.ramp(t.noise(pos, 2.1, 8, 0.72), 0.52, 0.68)
    base = t.mix(t.math('MULTIPLY', wear, 0.6), base, (0.16, 0.12, 0.08))
    dirt = t.ramp(t.noise(pos, 5.0, 7, 0.7), 0.52, 0.70)
    base = t.mix(t.math('MULTIPLY', dirt, 0.7), base, (0.012, 0.008, 0.004))
    rough = t.ramp(t.noise(pos, 1.6, 5), 0.38, 0.66, 0.14, 0.55)
    normal = t.bump(t.noise(pos, 30.0, 3), 0.0015, 0.4, t.bump(grain, 0.0009, 0.7))
    t.surface(t.principled(Base_Color=base, Roughness=rough, Normal=normal, Specular_IOR_Level=0.5))
    return t.m


@mats.cached
def tarnished_silver():
    t = mats.Tree('tarnished_silver')
    rest = t.attr('rest').outputs['Vector']
    tarn = t.ramp(t.noise(rest, 45.0, 7, 0.72), 0.46, 0.64)
    base = t.mix(tarn, (0.74, 0.72, 0.66), (0.16, 0.12, 0.07))
    t.surface(t.principled(Base_Color=base, Metallic=1.0, Roughness=t.ramp(tarn, 0.0, 1.0, 0.16, 0.45, False),
                           Normal=t.bump(t.noise(rest, 120.0, 3), 0.0004, 0.5)))
    return t.m


@mats.cached
def mirror_glass():
    """Silvered glass: a true mirror across its middle, the silvering gone only in a ragged band round
    the edge. Reads the 'pane' attribute (0..1 across and up a pane of MIRROR_W x MIRROR_H). It must not
    be called 'uv': Cycles takes that name to mean a real UV map, finds none and reads zero everywhere,
    which foxed the whole glass into a brown board."""
    t = mats.Tree('mirror_glass')
    pos = t.n('NewGeometry').outputs['Position']
    sep = t.n('SeparateXYZ', None, Vector=t.attr('pane').outputs['Vector'])
    du = t.math('SUBTRACT', 0.5, t.math('ABSOLUTE', t.math('SUBTRACT', sep.outputs['X'], 0.5)))
    dv = t.math('SUBTRACT', 0.5, t.math('ABSOLUTE', t.math('SUBTRACT', sep.outputs['Y'], 0.5)))
    inset = t.math('MINIMUM', t.math('MULTIPLY', du, MIRROR_W), t.math('MULTIPLY', dv, MIRROR_H))   # metres
    ragged = t.math('ADD', inset, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 13.0, 6, 0.65), 0.5), 0.20))
    fox = t.ramp(ragged, 0.025, 0.075, 1.0, 0.0)
    specks = t.math('MULTIPLY', t.ramp(t.noise(pos, 55.0, 3), 0.70, 0.76), t.ramp(inset, 0.06, 0.22, 1.0, 0.0))
    fox = t.math('MAXIMUM', fox, specks)
    base = t.mix(fox, (0.88, 0.90, 0.89), (0.085, 0.070, 0.042))
    rough = t.math('ADD', t.math('MULTIPLY', fox, 0.45), t.ramp(t.noise(pos, 3.0, 5), 0.50, 0.72, 0.002, 0.010))
    t.surface(t.principled(Base_Color=base, Metallic=1.0, Roughness=rough))
    return t.m


@mats.cached
def night_window():
    t = mats.Tree('night_window')
    pos = t.n('NewGeometry').outputs['Position']
    cloud = t.noise(pos, 1.7, 5, 0.6)
    col = t.mix(t.ramp(cloud, 0.35, 0.7), (0.03, 0.05, 0.10), (0.20, 0.30, 0.48))
    streak = t.noise(t.vmath('MULTIPLY', pos, (38.0, 38.0, 3.0)), 1.0, 4, 0.6)
    col = t.mix(t.ramp(streak, 0.58, 0.70), col, (0.42, 0.55, 0.75))
    t.surface(t.n('Emission', None, Color=col, Strength=1.2))
    return t.m


# ---------------------------------------------------------------- the shell

def _floor(root, rng):
    B = Builder()
    frame = (V(0, 0, 0), V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
    x = X0
    while x < X1 - 0.01:
        w = min(0.17, X1 - x)
        y = Y0 - rng.uniform(0.0, 1.5)
        while y < Y1:
            length = rng.uniform(1.1, 2.4)
            a, b = max(y, Y0), min(y + length, Y1)
            y += length
            if b - a < 0.05:
                continue
            poly = [V(x + 0.0025, a + 0.002), V(x + w - 0.0025, a + 0.002), V(x + w - 0.0025, b - 0.002),
                    V(x + 0.0025, b - 0.002)]
            col = V(0.105, 0.060, 0.028) * rng.uniform(0.6, 1.35)
            tile(B, poly, frame, rng.normal(0, 0.0012), rng.normal(0, 0.0015, 2), col, thick=0.02, bevel=0.0022)
        x += w
    B.object('dayroom_boards', old_wood(), root, smooth=False)
    G = Builder()
    block(G, X0, X1, Y0, Y1, -0.05, -0.024, (0.008, 0.006, 0.004))
    G.object('dayroom_subfloor', mats.vcol('void', 1.0, 10.0, 0.001), root, smooth=False)


# every wall as (origin, along, inward normal, from, to)
WALLS = dict(north=(V(0, Y1, 0), V(1, 0, 0), V(0, -1, 0), X0, X1),
             south=(V(0, Y0, 0), V(1, 0, 0), V(0, 1, 0), X0, X1),
             far=(V(X1, 0, 0), V(0, 1, 0), V(-1, 0, 0), Y0, Y1))
# (wall, centre along it, width): the animatic's four windows
WINDOWS = (('far', 9.2, 1.1), ('far', 13.6, 1.1), ('north', 6.4, 1.0), ('north', 8.4, 1.0))
WIN_Z, WIN_H = 2.15, 1.25
MOONLIT = (('north', 6.4), ('far', 13.6))     # these two throw the shadows of their bars


def _walls(root, rng):
    mortar = Builder()
    for k, (name, (o, u, n, a, b)) in enumerate(WALLS.items()):
        B = Builder()
        dado(B, rng, (o, u, V(0, 0, 1), n), a, b, DADO, paint=TILE_GREEN)
        B.object('dayroom_dado_%s' % name, mats.tile_glaze(), root, smooth=False)
        p0, p1 = o + u * a + n * 0.004 + V(0, 0, DADO + 0.016), o + u * b + n * 0.004 + V(0, 0, DADO + 0.016)
        capping(root, 'dayroom_cap_%s' % name, p0, p1)
        c0, c1 = o + u * a - n * 0.012, o + u * b - n * 0.11
        block(mortar, min(c0[0], c1[0]), max(c0[0], c1[0]), min(c0[1], c1[1]), max(c0[1], c1[1]), 0.0, DADO,
              (0.075, 0.062, 0.040))
        holes = [(c, w) for wall, c, w in WINDOWS if wall == name]

        def hole(U, Vv, holes=holes):
            out = np.zeros(U.shape, bool)
            for c, w in holes:
                out |= (np.abs(U - c) < w / 2) & (np.abs(Vv - (WIN_Z - DADO)) < WIN_H / 2)
            return out

        peeling(root, rng, 'dayroom_upper_%s' % name, o + V(0, 0, DADO), u, V(0, 0, 1), n, (a, b), HEIGHT - DADO,
                UPPER, seed=230 + k, hole=hole, res=0.011)
    mortar.object('dayroom_mortar', mats.vcol('mortar', 0.85, 150.0, 0.003), root, smooth=False)
    peeling(root, rng, 'dayroom_ceiling', V(X0, 0, HEIGHT), V(0, 1, 0), V(1, 0, 0), V(0, 0, -1), (Y0, Y1), X1 - X0,
            (0.225, 0.210, 0.150), seed=235, res=0.016)


def _window(root, index, wall, centre, width):
    """A recessed, barred sash window with the storm behind it."""
    o, u, n, _, _ = WALLS[wall]
    u0, u1, z0, z1 = centre - width / 2, centre + width / 2, WIN_Z - WIN_H / 2, WIN_Z + WIN_H / 2

    def P(a, z, depth):                      # depth > 0 goes into the wall
        return o + u * a - n * depth + V(0, 0, z)

    def box(B, a0, a1, za, zb, d0, d1, color):
        p, q = P(a0, za, d0), P(a1, zb, d1)
        lo, hi = np.minimum(p, q), np.maximum(p, q)
        block(B, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], color)

    reveal, sash, iron = Builder(), Builder(), Builder()
    plaster = (0.22, 0.20, 0.14)
    box(reveal, u0 - 0.07, u0, z0, z1, 0.003, 0.25, plaster)
    box(reveal, u1, u1 + 0.07, z0, z1, 0.003, 0.25, plaster)
    box(reveal, u0 - 0.07, u1 + 0.07, z1, z1 + 0.07, 0.003, 0.25, plaster)
    box(reveal, u0 - 0.07, u1 + 0.07, z0 - 0.07, z0, 0.003, 0.25, plaster)
    box(reveal, u0 - 0.06, u1 + 0.06, z0 - 0.055, z0 + 0.004, -0.070, 0.22, (0.17, 0.16, 0.13))   # stone sill
    wood = (0.12, 0.11, 0.08)
    for a0, a1 in ((u0, u0 + 0.045), (u1 - 0.045, u1), (centre - 0.018, centre + 0.018)):
        box(sash, a0, a1, z0, z1, 0.14, 0.175, wood)
    for z in (z0 + 0.025, z0 + WIN_H / 3, z0 + 2 * WIN_H / 3, z1 - 0.025):
        box(sash, u0, u1, z - 0.020, z + 0.020, 0.14, 0.175, wood)
    for a in np.linspace(u0 + 0.07, u1 - 0.07, 5):
        v, q, t = geo.tube(np.array([P(a, z0 - 0.02, 0.035), P(a, z1 + 0.02, 0.035)]), 0.012, 12)
        iron.add(v, q, t, color=(0.024, 0.022, 0.018))
    for z in (z0 + 0.18, z1 - 0.18):
        box(iron, u0, u1, z - 0.016, z + 0.016, 0.020, 0.050, (0.024, 0.022, 0.018))
    reveal.object('dayroom_window%d_reveal' % index, mats.vcol('plasterpaint', 0.62, 90.0, 0.003), root, smooth=False)
    sash.object('dayroom_window%d_sash' % index, mats.vcol('wood', 0.5, 90.0, 0.002), root, smooth=False)
    iron.object('dayroom_window%d_bars' % index, mats.rust(), root, smooth=False)
    G = Builder()
    box(G, u0, u1, z0, z1, 0.220, 0.224, (0.1, 0.1, 0.1))
    pane = G.object('dayroom_window%d_night' % index, night_window(), root, smooth=False)
    pane.visible_shadow = False                      # the moon outside shines through it
    if (wall, centre) in MOONLIT:
        light('day_moon%d' % index, 'SPOT', tuple(P(centre + 0.2, WIN_Z + 0.95, 1.5)), 420.0, MOON, root,
              target=tuple(P(centre - 0.2, 0.2, -1.5)), size=0.04, spot=math.radians(52), blend=0.5)
    # the storm's glow through every pane, thrown in and down over the floor
    light('day_sky%d' % index, 'AREA', tuple(P(centre, WIN_Z, -0.09)), WINDOW_WATTS, MOON, root,
          target=tuple(P(centre, WIN_Z - 0.8, -1.6)), size=0.8)


# ---------------------------------------------------------------- spoons

def spoon(B, hw, a, b, up=(0.0, 0.0, 1.0), color=(0.7, 0.68, 0.62), twine=False):
    """One real spoon from the end of its handle `a` to the tip of its bowl `b`; the bowl faces `up`."""
    a, b = V(*a), V(*b)
    L = np.linalg.norm(b - a)
    x = (b - a) / L
    upv = V(*up) - x * np.dot(V(*up), x)
    if np.linalg.norm(upv) < 1e-4:
        upv = np.cross(x, (0.31, 0.77, 0.55))
    upv = norm(upv)
    side = np.cross(upv, x)
    bowl = min(max(0.36 * L, 0.036), 0.072)
    neck = L - bowl * 0.93
    s = np.linspace(0, 1, 26)
    path = a + x * (s * neck)[:, None] + upv * (0.045 * L * np.sin(math.pi * s) * (s - 0.35))[:, None]
    half = np.interp(s, [0, 0.07, 0.24, 0.76, 1.0], [0.0040, 0.0092, 0.0072, 0.0033, 0.0045])
    thick = np.interp(s, [0, 0.76, 1.0], [0.0019, 0.0024, 0.0016])
    N, S = np.tile(upv, (26, 1)), np.tile(side, (26, 1))
    v, q, t, _, _ = geo.loft(path, N, S, half, thick, thick, 10)
    B.add(v, q, t, color=color)
    s = np.linspace(0, 1, 18)
    w = bowl * 0.34 * np.sin(math.pi * (0.05 + 0.92 * s)) ** 0.62
    across = np.linspace(-1, 1, 13)
    depth = bowl * 0.17 * np.sin(math.pi * s)
    start = a + x * (L - bowl)
    grid = (start + x[None, None, :] * (s * bowl)[:, None, None] + side[None, None, :] * (w[:, None] * across[None, :])[..., None]
            - upv[None, None, :] * (depth[:, None] * (1 - across[None, :] ** 2))[..., None])
    for drop in (0.0, 0.0016):
        B.add((grid - upv * drop).reshape(-1, 3), quads=geo.grid_faces(18, 13), color=color)
    rim = np.vstack([grid[:, 0], grid[::-1, -1]])
    v, q, t = geo.tube(rim - upv * 0.0008, 0.0013, 8)
    B.add(v, q, t, color=color)
    if twine:
        th = np.linspace(0, geo.TAU * 3.2, 56)
        c = a + x * 0.012
        coil = c + side * (0.0105 * np.cos(th))[:, None] + upv * (0.0075 * np.sin(th))[:, None] + x * (th * 0.0009)[:, None]
        hw.wire(coil, 0.0014, sides=6, builder=hw.thread)


def _table(root, rng):
    wood = Builder()
    frame = (V(0, 0, 0), V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
    x0, x1, y0, y1 = TABLE_X - 0.35, TABLE_X + 0.35, TABLE_Y - 0.55, TABLE_Y + 0.55
    for k in range(4):
        a, b = x0 + k * 0.175 + 0.0015, x0 + (k + 1) * 0.175 - 0.0015
        tile(wood, [V(a, y0), V(b, y0), V(b, y1), V(a, y1)], frame, TABLE_TOP, V(0, 0),
             V(0.135, 0.078, 0.037) * rng.uniform(0.75, 1.25), thick=0.042, bevel=0.004)
    dark = (0.070, 0.040, 0.020)
    for xa, xb, ya, yb in ((x0 + 0.04, x0 + 0.065, y0 + 0.05, y1 - 0.05), (x1 - 0.065, x1 - 0.04, y0 + 0.05, y1 - 0.05),
                           (x0 + 0.04, x1 - 0.04, y0 + 0.04, y0 + 0.065), (x0 + 0.04, x1 - 0.04, y1 - 0.065, y1 - 0.04)):
        block(wood, xa, xb, ya, yb, 0.335, 0.420, dark)
    for lx in (x0 + 0.055, x1 - 0.055):
        for ly in (y0 + 0.055, y1 - 0.055):
            z = np.array([0.0, 0.03, 0.05, 0.11, 0.15, 0.30, 0.33, 0.42])
            r = np.array([0.018, 0.026, 0.019, 0.022, 0.032, 0.022, 0.034, 0.034])
            path = np.stack([np.full(8, lx), np.full(8, ly), z], axis=1)
            v, q, t = geo.tube(path, r, 20, up=(0, 1, 0))
            wood.add(v, q, t, color=dark)
    wood.object('dayroom_table', old_wood(), root, smooth=False)


def _spoon_bicycle(root, rng):
    """A bicycle stood up out of spoons: no down tube, handlebars at the wrong end, and a fork that slips."""
    hw = Hardware(95)
    B = Builder()
    face = (-1.0, 0.0, 0.0)

    def P(u, v, dx=0.0):
        return V(TABLE_X + dx, TABLE_Y + u, TABLE_TOP + 0.006 + v)

    for cu in (-0.30, 0.30):
        for i in range(9):
            a0, a1 = geo.TAU * i / 9, geo.TAU * (i + 0.93) / 9
            spoon(B, hw, P(cu + 0.17 * math.cos(a0), 0.17 + 0.17 * math.sin(a0)),
                  P(cu + 0.17 * math.cos(a1), 0.17 + 0.17 * math.sin(a1)), face, twine=True)
        for ang in (0.7, 2.9):          # two spokes of twine, both slack
            ends = [P(cu + 0.16 * math.cos(ang), 0.17 + 0.16 * math.sin(ang)), P(cu + 0.01, 0.15),
                    P(cu - 0.16 * math.cos(ang), 0.17 - 0.16 * math.sin(ang))]
            hw.wire(catmull(ends, 24), 0.0013, sides=6, builder=hw.thread)
    for a, b in (((-0.30, 0.17), (-0.06, 0.46)), ((-0.06, 0.46), (0.18, 0.45)), ((-0.30, 0.17), (0.0, 0.18)),
                 ((0.0, 0.18), (-0.08, 0.50))):
        pa, pb = P(*a, dx=-0.014), P(*b, dx=-0.014)
        n = max(1, int(math.ceil(np.linalg.norm(pb - pa) / 0.165)))
        for i in range(n):
            s0, s1 = i / n - 0.04 * (i > 0), (i + 1) / n
            spoon(B, hw, pa + (pb - pa) * s0, pa + (pb - pa) * s1, face, twine=True)
    spoon(B, hw, P(-0.06, 0.46, -0.028), P(-0.20, 0.62, -0.028), face, twine=True)
    # spares lying about the top
    flat = TABLE_TOP + 0.008
    lying = [(-0.45, -0.22, 0.3), (0.40, -0.20, 2.4), (0.10, -0.25, 1.1), (-0.20, 0.24, 4.0)]
    lying += [(rng.uniform(-0.48, 0.48), rng.choice((-1, 1)) * rng.uniform(0.12, 0.27), rng.uniform(0, 6.3))
              for _ in range(10)]
    for k, (u, w, ang) in enumerate(lying):
        a = V(TABLE_X + w, TABLE_Y + u, flat + 0.0035 * (k % 3))
        spoon(B, hw, a, a + V(0.13 * math.cos(ang), 0.13 * math.sin(ang), 0.0), (0, 0, 1))
    B.object('dayroom_spoonbike', tarnished_silver(), root)
    # a dented tin bowl holding the rest
    cx, cy = TABLE_X + 0.17, TABLE_Y + 0.43
    prof = [(0.045, 0.002), (0.078, 0.052), (0.086, 0.056), (0.079, 0.060), (0.070, 0.052), (0.040, 0.008), (0.002, 0.008)]
    th = np.linspace(0, geo.TAU, 48, endpoint=False)
    s = np.array([[(cx + r * math.cos(a), cy + r * math.sin(a), TABLE_TOP + z) for a in th] for r, z in prof])
    geo.mesh_obj('dayroom_tinbowl', s.reshape(-1, 3), geo.grid_faces(len(prof), 48, True),
                 color=np.tile((0.30, 0.31, 0.27), (len(prof) * 48, 1)), mat=mats.rust(), parent=root)
    S = Builder()
    for k in range(5):
        ang = k * 1.31
        a = V(cx - 0.02 * math.cos(ang), cy - 0.02 * math.sin(ang), TABLE_TOP + 0.015)
        spoon(S, hw, a + V(0.085 * math.cos(ang), 0.085 * math.sin(ang), 0.085), a, (0, 0, 1))
    S.object('dayroom_spoonsinbowl', tarnished_silver(), root)
    # the one that slips: its own object, so set_dayroom() can drop it
    loose = geo.empty('dayroom_loosespoon', root)
    loose['kind'] = 'loose'
    loose.location = tuple(P(0.19, 0.45, -0.036))
    L = Builder()
    spoon(L, hw, (0.0, 0.0, 0.0), (0.0, 0.12, -0.24), face)
    L.object('dayroom_loosespoon_mesh', tarnished_silver(), loose)
    hw.emit('dayroom_twine', root)


# ---------------------------------------------------------------- the mirror

def mirror_spot():
    """(centre on the floor, inward normal) of the cheval mirror."""
    a = shots.ACTORS['arguer']
    h = math.radians(a['heading'])
    return V(a['x'] + MIRROR_AHEAD * math.cos(h), a['y'] + MIRROR_AHEAD * math.sin(h), 0), V(-math.cos(h), -math.sin(h), 0)


def _mirror(root):
    c, n = mirror_spot()
    side = V(-n[1], n[0], 0)
    up = V(0, 0, 1)
    rot = np.stack([side, up, np.cross(side, up)], axis=1)
    hw = Hardware(96)
    W = Builder()
    dark = V(0.075, 0.036, 0.017)

    def P(s, z, d=0.0):
        return c + side * s + up * z + n * d

    corners = np.array([P(-0.74, 0.17, 0.012), P(0.74, 0.17, 0.012), P(0.74, 1.80, 0.012), P(-0.74, 1.80, 0.012)])
    uv = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], float)
    geo.mesh_obj('dayroom_mirror_glass', corners, [(0, 1, 2, 3)], mat=mirror_glass(), parent=root, smooth=False,
                 attrs={'pane': (uv, 'FLOAT_VECTOR')})

    def rail(s0, s1, z0, z1, d0, d1, col=dark):
        v, q = geo.box((0, 0, 0), (s1 - s0, z1 - z0, d1 - d0), rot=rot)
        flip = np.dot(np.cross(side, up), n)
        W.add(v + P((s0 + s1) / 2, (z0 + z1) / 2, (d0 + d1) / 2), q if flip > 0 else q[:, ::-1], color=col)

    rail(-0.76, 0.76, 0.15, 1.82, -0.016, 0.004, dark * 0.5)             # backboard
    for s0, s1, z0, z1 in ((-0.80, -0.735, 0.11, 1.86), (0.735, 0.80, 0.11, 1.86), (-0.80, 0.80, 0.11, 0.175),
                           (-0.80, 0.80, 1.795, 1.86)):
        rail(s0, s1, z0, z1, -0.022, 0.030)
        rail(s0 + 0.017, s1 - 0.017, z0 + 0.017, z1 - 0.017, 0.030, 0.040, dark * 1.4)
    crest = catmull([P(-0.62, 1.86), P(-0.30, 1.93), P(0.0, 1.99), P(0.30, 1.93), P(0.62, 1.86)], 50)
    v, q, t = geo.tube(crest, 0.022, 14)
    W.add(v, q, t, color=dark)
    for s in (-0.87, 0.87):
        z = np.array([0.0, 0.10, 0.16, 0.55, 0.98, 1.04, 1.45, 1.86, 1.90, 1.95])
        r = np.array([0.026, 0.040, 0.028, 0.036, 0.028, 0.042, 0.030, 0.026, 0.044, 0.006])
        v, q, t = geo.tube(np.array([P(s, zz) for zz in z]), r, 20, up=(0, 1, 0))
        W.add(v, q, t, color=dark)
        for d in (-0.30, 0.30):
            foot = catmull([P(s, 0.16), P(s, 0.07, d * 0.55), P(s, 0.022, d)], 24)
            v, q, t = geo.tube(foot, np.linspace(0.032, 0.022, 24), 12)
            W.add(v, q, t, color=dark)
        for zz in (1.0,):
            hw.wire(np.array([P(s, zz), P(s * 0.92, zz)]), 0.014, sides=10)
            hw.rivet(P(s * 1.035, zz), side * math.copysign(1, s), 0.028)
    v, q, t = geo.tube(np.array([P(-0.87, 0.15), P(0.87, 0.15)]), 0.024, 12)
    W.add(v, q, t, color=dark)
    W.object('dayroom_mirror_frame', old_wood(), root)
    hw.emit('dayroom_mirror_hw', root)


# ---------------------------------------------------------------- the other patients' places

def _wall_wheel(root, rng):
    cy = shots.ACTORS['counter']['y']
    wheel(root, V(X1 - 0.075, cy, 1.05), 0.0, math.pi / 2, r=0.46, spokes=18, bent=False, name='dayroom_wallwheel')
    B = Builder()
    v, q, t = geo.tube(np.array([(X1 + 0.01, cy, 1.05), (X1 - 0.08, cy, 1.05)]), 0.028, 16)
    B.add(v, q, t, color=(0.05, 0.05, 0.04))
    B.object('dayroom_wheelpin', mats.rust(), root)

    def surface(uv):
        p = np.stack([np.full(len(uv), X1 - 0.019), uv[:, 0], uv[:, 1]], axis=1)
        return p, np.tile((-1.0, 0.0, 0.0), (len(uv), 1))

    strokes = []
    for row, z in enumerate((1.70, 1.50, 1.30)):
        for g in range(5 if row < 2 else 2):
            y = cy + 0.62 + g * 0.22
            for k in range(4):
                strokes.append(np.array([(y + k * 0.032, z), (y + k * 0.032 + rng.normal(0, 0.008), z + 0.14)]))
            strokes.append(np.array([(y - 0.022, z + 0.025), (y + 0.118, z + 0.11)]))
    scratch(strokes, surface, rng, width=0.008, name='dayroom_chalk', color=(0.55, 0.57, 0.52), parent=root)


def _floor_pad(root, rng):
    a = shots.ACTORS['rocker']
    pad = Wall('rockerpad', (a['x'] - 0.55, a['y'] - 0.55, 0.012), (1, 0, 0), (0, 1, 0), (1.1, 1.1), depth=0.085,
               cell=(0.37, 0.37), seed=700, seams=0)
    pad.build(0.008, root, tint=(0.24, 0.22, 0.15), floor=True)
    B = Builder()
    pad.buttons(B, rng)
    B.object('dayroom_pad_buttons', mats.vcol('button', 0.55, 400.0, 0.0006), root)
    S = Builder()
    block(S, a['x'] - 0.56, a['x'] + 0.56, a['y'] - 0.56, a['y'] + 0.56, 0.0, 0.022, (0.12, 0.10, 0.06))
    S.object('dayroom_pad_base', mats.vcol('leather', 0.6, 200.0, 0.001), root, smooth=False)


def _cushion(root, name, centre, radii, color, seed, sag=0.0, mat=None):
    """A soft rounded slab: mattress, pillow, folded blanket, seat."""
    lat = np.linspace(-math.pi / 2, math.pi / 2, 44)
    lon = np.linspace(0, geo.TAU, 120, endpoint=False)
    U, W = np.meshgrid(lat, lon, indexing='ij')

    def se(c, p):
        return np.sign(c) * np.abs(c) ** p

    p = np.stack([se(np.cos(U), 0.35) * se(np.cos(W), 0.3), se(np.cos(U), 0.35) * se(np.sin(W), 0.3),
                  se(np.sin(U), 0.75)], axis=-1) * np.asarray(radii)
    q = p + np.asarray(centre)
    q[..., 2] += (geo.fbm(q, 7.0, 3, seed) - 0.5) * radii[2] * 0.7 - sag * np.exp(-(p[..., 0] / (radii[0] * 0.5)) ** 2) \
        * (p[..., 2] > 0)
    col = np.asarray(color) * (0.7 + 0.6 * geo.fbm(q, 4.0, 4, seed + 1))[..., None]
    uv = np.stack([q[..., 0], q[..., 1], 0 * q[..., 0]], axis=-1)
    geo.mesh_obj(name, q.reshape(-1, 3), geo.grid_faces(len(lat), len(lon), True), color=col.reshape(-1, 3),
                 mat=mat or mats.canvas(), parent=root, attrs={'cloth_uv': (uv.reshape(-1, 3), 'FLOAT_VECTOR')})


def _bed(root):
    """An iron hospital bed against the south wall, with its restraint straps still across it."""
    x0, x1, y0, y1 = 6.9, 9.0, Y0 + 0.09, Y0 + 0.87
    ym = (y0 + y1) / 2
    B = Builder()
    col = (0.16, 0.17, 0.13)

    def pipe(a, b, r=0.019):
        v, q, t = geo.tube(np.array([a, b], float), r, 14, up=(0, 1, 0) if a[2] != b[2] else (0, 0, 1))
        B.add(v, q, t, color=col)

    for x, top in ((x0, 0.84), (x1, 1.14)):
        for y in (y0, y1):
            pipe((x, y, 0.0), (x, y, top), 0.023)
            v, q = geo.ellipsoid((x, y, top + 0.018), (0.034, 0.034, 0.034), nu=12, nv=18)
            B.add(v, q, color=(0.35, 0.27, 0.12))
        for z in (top - 0.03, 0.52):
            pipe((x, y0, z), (x, y1, z))
        for y in np.linspace(y0, y1, 7)[1:-1]:
            pipe((x, y, 0.52), (x, y, top - 0.03), 0.009)
    for y in (y0, y1):
        pipe((x0, y, 0.40), (x1, y, 0.40), 0.022)
    for x in np.linspace(x0, x1, 11):
        pipe((x, y0, 0.41), (x, y1, 0.41), 0.005)
    B.object('dayroom_bed_iron', mats.rust(), root)
    _cushion(root, 'dayroom_mattress', (7.95, ym, 0.495), (1.01, 0.36, 0.078), (0.34, 0.30, 0.21), 61, sag=0.045)
    _cushion(root, 'dayroom_pillow', (8.68, ym, 0.585), (0.21, 0.28, 0.062), (0.42, 0.39, 0.29), 63)
    _cushion(root, 'dayroom_blanket', (7.18, ym, 0.592), (0.23, 0.385, 0.036), (0.055, 0.060, 0.058), 65)
    hw = Hardware(97)
    for x in (7.72, 8.20):
        y = np.linspace(y0 + 0.01, y1 - 0.01, 80)
        z = 0.572 - 0.040 * math.exp(-((x - 7.95) / 0.5) ** 2) - 0.10 * smoothstep(0.30, 0.40, np.abs(y - ym))
        path = np.stack([np.full(80, x), y, z], axis=1)
        hw.strap(path, np.tile((0.0, 0.0, 1.0), (80, 1)), width=0.050, thick=0.005)
        hw.buckle(path[26], path[27] - path[25], (0, 0, 1), width=0.050, length=0.040)
    hw.emit('dayroom_bed_straps', root)


def _wheelchair(root, at, heading):
    """Standing at `at`, facing `heading` degrees: built at the origin facing +y, then turned there."""
    root = geo.empty('dayroom_wheelchair_spot', root)
    root.location, root.rotation_euler = (at[0], at[1], 0.0), (0.0, 0.0, math.radians(heading - 90.0))
    cx, cy = 0.0, 0.0
    for s in (-0.31, 0.31):
        wheel(root, V(cx + s, cy - 0.05, 0.321), 0.0, math.pi / 2, r=0.30, spokes=16, bent=False,
              name='dayroom_chairwheel%d' % (s > 0))
        wheel(root, V(cx + s * 0.8, cy + 0.44, 0.092), 0.0, math.pi / 2, r=0.072, spokes=6, bent=False,
              name='dayroom_caster%d' % (s > 0))
    B = Builder()
    col = (0.045, 0.050, 0.040)

    def pipe(points, r=0.015):
        v, q, t = geo.tube(catmull(points, 30), r, 12)
        B.add(v, q, t, color=col)

    for s in (-0.25, 0.25):
        x = cx + s
        pipe([(x, cy - 0.17, 0.32), (x, cy - 0.17, 0.52), (x, cy - 0.19, 1.04), (x, cy - 0.28, 1.07)])
        pipe([(x, cy - 0.17, 0.50), (x, cy + 0.12, 0.50), (x, cy + 0.30, 0.50)])
        pipe([(x, cy - 0.17, 0.73), (x, cy + 0.06, 0.73), (x, cy + 0.24, 0.71), (x, cy + 0.25, 0.50)])
        pipe([(x, cy + 0.28, 0.50), (x, cy + 0.40, 0.30), (x * 1.0, cy + 0.48, 0.16)])
        pipe([(cx + s * 0.8, cy + 0.44, 0.09), (x, cy + 0.34, 0.30), (x, cy + 0.28, 0.50)], 0.012)
    pipe([(cx - 0.31, cy - 0.05, 0.32), (cx, cy - 0.05, 0.32), (cx + 0.31, cy - 0.05, 0.32)], 0.012)
    block(B, cx - 0.20, cx + 0.20, cy + 0.44, cy + 0.58, 0.130, 0.148, col)
    B.object('dayroom_wheelchair', mats.rust(), root)
    _cushion(root, 'dayroom_chairseat', (cx, cy + 0.06, 0.525), (0.235, 0.225, 0.030), LEATHER * 1.1, 71,
             mat=mats.leather())
    back = Builder()
    block(back, cx - 0.235, cx + 0.235, cy - 0.192, cy - 0.172, 0.62, 0.99, LEATHER)
    back.object('dayroom_chairback', mats.leather(), root, smooth=False)


def _clock(root):
    """Stopped. Low enough on the north wall to be in frame, between the mirror and the first window."""
    c = V(5.45, Y1 - 0.045, 2.16)
    B = Builder()
    v, q = geo.ellipsoid(tuple(c), (0.215, 0.018, 0.215), nu=24, nv=56)
    B.add(v, q, color=(0.10, 0.060, 0.030))
    B.object('dayroom_clock_case', mats.vcol('wood', 0.5, 90.0, 0.002), root)
    F = Builder()
    v, q = geo.ellipsoid(tuple(c + V(0, -0.017, 0)), (0.178, 0.005, 0.178), nu=24, nv=56)
    F.add(v, q, color=(0.60, 0.54, 0.38))
    F.object('dayroom_clock_face', mats.vcol('card', 0.55, 300.0, 0.0006), root)
    for i in range(1, 13):
        a = geo.TAU * i / 12
        lettering(root, 'dayroom_clock_%d' % i, str(i), 0.038, c + V(0.145 * math.sin(a), -0.024, 0.145 * math.cos(a)),
                  (1, 0, 0), (0.016, 0.011, 0.008))
    H = Builder()
    for ang, length, r in ((math.radians(86), 0.085, 0.0075), (math.radians(288), 0.135, 0.0050)):
        tip = V(length * math.sin(ang), 0, length * math.cos(ang))
        v, q, t = geo.tube(np.array([c + V(0, -0.030, 0) - tip * 0.18, c + V(0, -0.030, 0) + tip]), r, 8)
        H.add(v, q, t, color=(0.008, 0.007, 0.006))
    H.object('dayroom_clock_hands', mats.vcol('ink', 0.75, 300.0, 0.0008), root)


# ---------------------------------------------------------------- the furniture of a day room

WOOD = V(0.150, 0.085, 0.040)
STEEL = (0.20, 0.22, 0.19)


def _turn(v, at, heading, tip=0.0):
    """Local points (facing +y) tipped back `tip` radians about x, then stood at `at` facing `heading` deg."""
    v = np.asarray(v, float)
    if tip:
        c, s = math.cos(tip), math.sin(tip)
        v = v @ np.array(((1, 0, 0), (0, c, -s), (0, s, c))).T
    a = math.radians(heading - 90.0)
    c, s = math.cos(a), math.sin(a)
    return v @ np.array(((c, -s, 0), (s, c, 0), (0, 0, 1))).T + np.asarray(at, float)


def _bar(B, points, r, color, at, heading, tip=0.0, sides=10):
    v, q, t = geo.tube(np.array(points, float), r, sides, up=(0, 1, 0) if points[0][2] != points[-1][2] else (0, 0, 1))
    B.add(_turn(v, at, heading, tip), q, t, color=color)


def _slab(B, centre, size, color, at, heading, tip=0.0):
    v, q = geo.box(centre, size)
    B.add(_turn(v, at, heading, tip), q, color=color)


def _revolve(B, profile, at, color, squash=1.0, n=32):
    """A turned shape from (radius, height) pairs: mugs, bowls, bottles, shades."""
    th = np.linspace(0, geo.TAU, n, endpoint=False)
    s = np.array([[(at[0] + r * math.cos(a), at[1] + r * squash * math.sin(a), at[2] + z) for a in th]
                  for r, z in profile])
    B.add(s.reshape(-1, 3), geo.grid_faces(len(profile), n, True), color=color)


def _chair(B, at, heading, rng, toppled=False):
    """A slat-backed wooden ward chair; `heading` is the way the sitter faces."""
    col = WOOD * rng.uniform(0.7, 1.25)
    tip = math.pi / 2 if toppled else 0.0
    at = (at[0], at[1], 0.215 if toppled else 0.0)           # on its back it rests on the posts
    for x in (-0.18, 0.18):
        _bar(B, [(x, 0.17, 0.0), (x * 0.95, 0.16, 0.45)], 0.019, col, at, heading, tip)
        _bar(B, [(x, -0.20, 0.0), (x * 0.95, -0.17, 0.45), (x * 0.9, -0.215, 0.93)], 0.020, col, at, heading, tip)
        _bar(B, [(x * 0.97, -0.185, 0.17), (x * 0.97, 0.165, 0.17)], 0.011, col, at, heading, tip)
    for y in (-0.185, 0.165):
        _bar(B, [(-0.175, y, 0.22), (0.175, y, 0.22)], 0.011, col, at, heading, tip)
    _slab(B, (0.0, -0.005, 0.462), (0.43, 0.41, 0.036), col * 1.1, at, heading, tip)
    for z, h, y in ((0.71, 0.075, -0.190), (0.865, 0.095, -0.210)):
        _slab(B, (0.0, y, z), (0.36, 0.022, h), col, at, heading, tip)


def _dining_table(B, at, size, top, rng):
    x, y, (w, d) = at[0], at[1], size
    n = max(2, int(round(d / 0.16)))
    for k in range(n):
        y0, y1 = y - d / 2 + k * d / n + 0.0015, y - d / 2 + (k + 1) * d / n - 0.0015
        block(B, x - w / 2, x + w / 2, y0, y1, top - 0.038, top, WOOD * rng.uniform(0.8, 1.25))
    for ya, yb in ((y - d / 2 + 0.05, y - d / 2 + 0.075), (y + d / 2 - 0.075, y + d / 2 - 0.05)):
        block(B, x - w / 2 + 0.07, x + w / 2 - 0.07, ya, yb, top - 0.14, top - 0.04, WOOD * 0.7)
    for lx in (x - w / 2 + 0.07, x + w / 2 - 0.07):
        for ly in (y - d / 2 + 0.07, y + d / 2 - 0.07):
            v, q, t = geo.tube(np.array([(lx, ly, 0.0), (lx, ly, top - 0.04)]), 0.030, 14, up=(0, 1, 0))
            B.add(v, q, t, color=WOOD * 0.7)


def _tray(B, hw, centre, size, color=(0.34, 0.36, 0.31)):
    """A tin tray with a rolled rim."""
    x, y, z = centre
    w, d = size[0] / 2, size[1] / 2
    block(B, x - w, x + w, y - d, y + d, z, z + 0.006, color)
    rim = []
    for cx, cy, a0 in ((w - 0.03, d - 0.03, 0.0), (-w + 0.03, d - 0.03, 0.5), (-w + 0.03, -d + 0.03, 1.0),
                       (w - 0.03, -d + 0.03, 1.5)):
        for a in np.linspace(a0, a0 + 0.5, 6) * math.pi:
            rim.append((x + cx + 0.03 * math.cos(a), y + cy + 0.03 * math.sin(a), z + 0.022))
    hw.wire(np.array(rim), 0.006, closed=True, sides=8)


def _mug(B, hw, at, turn, enamel=(0.62, 0.62, 0.55), on_side=False):
    x, y, z = at
    prof = [(0.002, 0.004), (0.036, 0.0), (0.042, 0.088), (0.037, 0.088), (0.033, 0.012), (0.002, 0.012)]
    if on_side:
        th = np.linspace(0, geo.TAU, 32, endpoint=False)
        u, w = V(math.cos(turn), math.sin(turn), 0), V(-math.sin(turn), math.cos(turn), 0)
        s = np.array([[V(x, y, z + 0.042) + u * h + w * (r * math.cos(a)) + V(0, 0, r * math.sin(a)) for a in th]
                      for r, h in prof])
        B.add(s.reshape(-1, 3), geo.grid_faces(len(prof), 32, True), color=enamel)
        return
    _revolve(B, prof, at, enamel)
    a = np.linspace(-1.35, 1.35, 16)
    hw.wire(np.stack([x + (0.040 + 0.026 * np.cos(a)) * math.cos(turn), y + (0.040 + 0.026 * np.cos(a)) * math.sin(turn),
                      z + 0.046 + 0.030 * np.sin(a)], axis=1), 0.0055, sides=8)


def _bowl(B, at, enamel=(0.55, 0.57, 0.52)):
    _revolve(B, [(0.002, 0.006), (0.045, 0.0), (0.078, 0.045), (0.086, 0.050), (0.074, 0.048), (0.040, 0.010),
                 (0.002, 0.012)], at, enamel)


def _bottle(B, at, color, height=0.20, radius=0.034):
    r, h = radius, height
    _revolve(B, [(0.002, 0.003), (r, 0.0), (r, h * 0.62), (r * 0.42, h * 0.80), (r * 0.36, h * 0.94),
                 (r * 0.50, h), (0.002, h)], at, color, n=24)


def _paper(root, name, centre, right, up, rng, width=0.30, height=0.21, words=None):
    """A sheet with a wrong bicycle on it. `right` and `up` lie in its face; their cross is where it looks."""
    right, up = norm(V(*right)), norm(V(*up))
    face = norm(np.cross(right, up))
    c = V(*centre)
    curl = rng.uniform(0.002, 0.011)
    phase = rng.uniform(0, 6)

    def surface(uv):
        u, v = uv[:, 0] - width / 2, uv[:, 1] - height / 2
        lift = curl * (u / width * 2) ** 2 + 0.002 * np.sin(v * 31 + phase)
        return c + right * u[:, None] + up * v[:, None] + face * (lift + 0.0035)[:, None], np.tile(face, (len(uv), 1))

    u, v = np.meshgrid(np.linspace(0, width, 14), np.linspace(0, height, 10), indexing='ij')
    uv = np.stack([u.ravel(), v.ravel()], axis=1)
    p, _ = surface(uv)
    col = V(0.48, 0.44, 0.33) * (0.72 + 0.5 * geo.fbm(p, 11.0, 3, 5))[:, None]
    geo.mesh_obj(name, p - face * 0.0015, geo.grid_faces(14, 10), color=col, mat=mats.vcol('card', 0.55, 300.0, 0.0006),
                 parent=root)
    strokes = bicycle(width * 0.17, height * 0.46, width * 0.56, rng, ('no_down_tube', 'through', 'odd')[rng.integers(3)])
    if words:
        strokes += letters(words, width * 0.12, height * 0.09, height * 0.13, rng, clear=True)
    scratch(strokes, surface, rng, width=0.0034, name=name + '_ink', parent=root, ghost=False)


def _screen_panels(root, hw):
    """A folding ward screen: three iron frames with stained canvas, zigzag, on little feet."""
    B, C = Builder(), Builder()
    corners = [(2.30, 15.25), (2.78, 15.66), (2.62, 16.22), (3.12, 16.62)]
    for k, (a, b) in enumerate(zip(corners[:-1], corners[1:])):
        a, b = V(a[0], a[1], 0), V(b[0], b[1], 0)
        along = norm(b - a)
        for p in (a + along * 0.015, b - along * 0.015):
            v, q, t = geo.tube(np.array([p, p + V(0, 0, 1.72)]), 0.013, 10, up=(0, 1, 0))
            B.add(v, q, t, color=(0.34, 0.36, 0.31))
        for z in (0.17, 1.70):
            v, q, t = geo.tube(np.array([a + V(0, 0, z), b + V(0, 0, z)]), 0.011, 10)
            B.add(v, q, t, color=(0.34, 0.36, 0.31))
        u, w = np.meshgrid(np.linspace(0.06, 0.94, 40), np.linspace(0.22, 1.64, 60), indexing='ij')
        normal = np.cross(along, (0.0, 0.0, 1.0))
        fold = 0.018 * np.sin(u * math.pi * 9 + k) * np.sin(math.pi * (w - 0.22) / 1.42) ** 0.4
        p = a + (b - a) * u[..., None] + np.array((0, 0, 1.0)) * w[..., None] + normal * fold[..., None]
        col = V(0.27, 0.25, 0.18) * (0.5 + 0.9 * geo.fbm(p, 3.5, 4, 30 + k))[..., None]
        uv = np.stack([u * 0.55, w, 0 * u], axis=-1)
        geo.mesh_obj('dayroom_screen_cloth%d' % k, p.reshape(-1, 3), geo.grid_faces(40, 60), color=col.reshape(-1, 3),
                     mat=mats.canvas(), parent=root, attrs={'cloth_uv': (uv.reshape(-1, 3), 'FLOAT_VECTOR')})
        for s in (0.06, 0.94):
            for z in np.linspace(0.25, 1.62, 7):
                hw.rivet(a + (b - a) * s + V(0, 0, z), -normal, 0.007)
    B.object('dayroom_screen_frame', mats.rust(), root)


def _lamp(root, name, power, index):
    lamp = geo.empty(name, root)
    lamp['kind'], lamp['index'], lamp['power'] = 'lamp', index, power
    return lamp


def _open_bulb(lamp):
    """A point light sits inside its bulb mesh; without this the glass swallows every ray it gives."""
    for ob in lamp.children:
        if ob.type == 'MESH' and '_bulb' in ob.name:
            ob.visible_shadow = False


def _sconce(root, name, wall, normal, power, index):
    """A bracket lamp on a wall: plate, swan-neck arm, enamel shade, caged bulb."""
    lamp = _lamp(root, name, power, index)
    p, n = V(*wall), norm(V(*normal))
    end = p + n * 0.23 + V(0, 0, 0.02)
    B = Builder()
    v, q, t = geo.tube(np.array([p, p + n * 0.022]), 0.062, 24)
    B.add(v, q, t, color=(0.06, 0.07, 0.05))
    v, q, t = geo.tube(catmull([p + n * 0.02, p + n * 0.09 + V(0, 0, 0.09), p + n * 0.19 + V(0, 0, 0.11),
                                end + V(0, 0, 0.065)], 30), 0.011, 10)
    B.add(v, q, t, color=(0.06, 0.07, 0.05))
    _revolve(B, [(0.022, 0.080), (0.050, 0.064), (0.125, 0.004), (0.118, 0.0), (0.045, 0.048)], end,
             (0.10, 0.17, 0.12))
    B.object(name + '_bracket', mats.rust(), lamp)
    caged_bulb(name, tuple(end + V(0, 0, 0.030)), (0, 0, -1), lamp, power=power, strength=26.0, radius=0.045)
    _open_bulb(lamp)


def _table_lamp(root, name, at, power, index):
    """A brass lamp with a lit cloth shade."""
    lamp = _lamp(root, name, power, index)
    x, y, z = at
    B = Builder()
    _revolve(B, [(0.002, 0.0), (0.090, 0.0), (0.082, 0.022), (0.022, 0.040), (0.012, 0.16), (0.024, 0.19),
                 (0.009, 0.215), (0.008, 0.30)], at, (0.45, 0.31, 0.10))
    B.object(name + '_base', mats.brass(), lamp)
    S = Builder()
    _revolve(S, [(0.145, 0.225), (0.088, 0.395)], at, (0.8, 0.5, 0.25), n=40)
    shade = S.object(name + '_shade', mats.emission(name + 'shade', 1.0, 0.55, 0.22, 2.4), lamp)
    shade.visible_shadow = False                          # light through cloth
    light(name + '_light', 'POINT', (x, y, z + 0.30), power, WARM, lamp, size=0.05)


def _furniture(root, rng):
    hw = Hardware(99)
    W = Builder()                                   # wood
    S = Builder()                                   # painted tin and steel
    E = Builder()                                   # enamel and glass
    C = Builder()                                   # cloth

    # the long table under the north windows, laid with trays that were never cleared
    _dining_table(W, (6.75, 15.55), (1.50, 0.78), 0.74, rng)
    for at, heading in (((6.36, 14.88), 92.0), ((7.20, 14.93), 74.0), ((7.86, 15.60), 187.0)):
        _chair(W, at, heading, rng)
    for k, (x, y) in enumerate(((6.38, 15.46), (6.96, 15.50))):
        _tray(S, hw, (x, y, 0.742), (0.44, 0.32))
        _mug(E, hw, (x - 0.12, y + 0.05, 0.750), 2.2 + k)
        _bowl(E, (x + 0.06, y - 0.01, 0.750))
        _mug(E, hw, (x + 0.15, y + 0.07, 0.750), 0.4, (0.20, 0.30, 0.34))
    _table_lamp(root, 'daylamp_table', (7.32, 15.68, 0.74), 18.0, 14)

    # chairs about the room: one pulled to the spoons, two by the north wall, one by the bed, one over
    _chair(W, (7.52, 13.22), 197.0, rng)
    _chair(W, (7.42, 16.62), 268.0, rng)
    _chair(W, (9.38, 16.52), 236.0, rng)
    _chair(W, (6.28, 8.45), 62.0, rng)
    _chair(W, (5.05, 11.55), 118.0, rng, toppled=True)
    _tray(S, hw, (4.78, 10.98, 0.004), (0.44, 0.32))
    _mug(E, hw, (5.42, 11.04, 0.002), 0.7, on_side=True)
    _bowl(E, (4.55, 10.72, 0.002))

    # the medicine trolley under the clock
    tx, ty = 5.45, 16.52
    for z in (0.32, 0.80):
        _tray(S, hw, (tx, ty, z), (0.74, 0.44))
    for x in (tx - 0.34, tx + 0.34):
        for y in (ty - 0.19, ty + 0.19):
            v, q, t = geo.tube(np.array([(x, y, 0.07), (x, y, 0.93)]), 0.012, 10, up=(0, 1, 0))
            S.add(v, q, t, color=STEEL)
            a = np.linspace(0, geo.TAU, 20)
            hw.wire(np.stack([x + 0.0 * a, y + 0.036 * np.cos(a), 0.046 + 0.036 * np.sin(a)], axis=1), 0.010,
                    closed=True, sides=6)
    for k in range(6):
        _bottle(E, (tx - 0.26 + 0.075 * k, ty + 0.09 - 0.03 * (k % 2), 0.808),
                [(0.16, 0.07, 0.025), (0.07, 0.15, 0.09), (0.55, 0.56, 0.50)][k % 3], 0.17 + 0.03 * (k % 3), 0.028)
    _bowl(E, (tx + 0.22, ty - 0.06, 0.808))
    _mug(E, hw, (tx - 0.12, ty - 0.10, 0.808), 1.0)
    _revolve(E, [(0.002, 0.008), (0.085, 0.0), (0.125, 0.055), (0.140, 0.062), (0.115, 0.060), (0.002, 0.020)],
             (tx + 0.10, ty, 0.328), (0.60, 0.61, 0.55), squash=0.72)
    _cushion(root, 'dayroom_towels', (tx - 0.18, ty, 0.372), (0.14, 0.17, 0.042), (0.50, 0.48, 0.38), 81)

    # beside the bed: a locker with a lamp, a drip stand, slippers kicked off
    block(S, 9.20, 9.58, 7.90, 8.30, 0.06, 0.70, (0.24, 0.27, 0.21))
    block(W, 9.18, 9.60, 7.88, 8.32, 0.70, 0.725, WOOD)
    hw.wire(np.array([(9.32, 8.318, 0.55), (9.46, 8.318, 0.55)]), 0.007, sides=8)
    _table_lamp(root, 'daylamp_bed', (9.38, 8.08, 0.725), 14.0, 15)
    for pts, r in (([(8.95, 9.02, 0.03), (8.95, 9.02, 1.86)], 0.012), ([(8.95, 9.02, 1.84), (9.08, 9.02, 1.88)], 0.006),
                   ([(8.95, 9.02, 1.84), (8.82, 9.02, 1.88)], 0.006)):
        v, q, t = geo.tube(np.array(pts), r, 10, up=(0, 1, 0))
        S.add(v, q, t, color=STEEL)
    for k in range(5):
        a = geo.TAU * k / 5
        v, q, t = geo.tube(np.array([(8.95, 9.02, 0.07), (8.95 + 0.24 * math.cos(a), 9.02 + 0.24 * math.sin(a), 0.025)]),
                           0.012, 8)
        S.add(v, q, t, color=STEEL)
    _bottle(E, (9.08, 9.02, 1.64), (0.30, 0.36, 0.34), 0.20, 0.045)
    hw.wire(catmull([(9.08, 9.02, 1.64), (9.14, 8.94, 1.15), (9.02, 8.70, 0.62), (8.80, 8.55, 0.60)], 50), 0.004,
            sides=6)
    for x, y, a in ((7.34, 8.98, 1.35), (7.52, 9.10, 2.05)):
        v, q = geo.ellipsoid((0, 0, 0), (0.052, 0.125, 0.030), nu=12, nv=20)
        C.add(_turn(v, (x, y, 0.030), math.degrees(a)), q, color=(0.12, 0.07, 0.05))

    # a bench along the south wall with the day's folded blankets
    block(W, 3.80, 5.45, 7.86, 8.22, 0.40, 0.445, WOOD)
    for x in (3.90, 4.62, 5.35):
        block(W, x - 0.03, x + 0.03, 7.90, 8.18, 0.0, 0.40, WOOD * 0.65)
    _cushion(root, 'dayroom_bench_blanket', (4.18, 8.04, 0.492), (0.30, 0.155, 0.050), (0.28, 0.13, 0.09), 83)
    _cushion(root, 'dayroom_bench_blanket2', (4.20, 8.04, 0.570), (0.27, 0.145, 0.034), (0.24, 0.26, 0.20), 85)
    _tray(S, hw, (4.95, 8.04, 0.447), (0.40, 0.28))
    _mug(E, hw, (4.86, 8.05, 0.455), 2.6)
    _bowl(E, (5.05, 8.02, 0.455))

    W.object('dayroom_ward_wood', old_wood(), root)
    S.object('dayroom_ward_tin', mats.vcol('plasterpaint', 0.30, 90.0, 0.0015, metal=0.35), root)
    E.object('dayroom_ward_enamel', mats.vcol('enamel', 0.18, 90.0, 0.0005), root)
    C.object('dayroom_ward_slippers', mats.leather(), root)
    _screen_panels(root, hw)

    # the noticeboard of drawings, and sheets gone astray over the floor
    B = Builder()
    block(B, X1 - 0.050, X1 - 0.020, 14.95, 16.45, 1.16, 2.06, (0.20, 0.12, 0.05))
    B.object('dayroom_board', mats.vcol('wood', 0.8, 400.0, 0.002), root, smooth=False)
    for k, (y, z) in enumerate(((16.22, 1.84), (15.86, 1.80), (15.47, 1.87), (15.13, 1.78), (16.12, 1.44),
                                (15.72, 1.40), (15.30, 1.43))):
        tilt = rng.normal(0, 0.07)
        _paper(root, 'dayroom_pinned%d' % k, (X1 - 0.056, y, z), (0, -1, tilt), (0, tilt, 1), rng)
        hw.rivet(V(X1 - 0.068, y, z + 0.085), (-1, 0, 0), 0.010)
    for k, (x, y) in enumerate(((5.30, 13.38), (4.82, 11.42), (7.52, 11.50), (3.16, 14.18), (5.86, 14.52), (6.62, 9.22),
                                (4.62, 9.72), (8.06, 13.84), (5.58, 10.72), (3.05, 10.62), (4.20, 10.55), (7.05, 12.05))):
        a = rng.uniform(0, geo.TAU)
        right, up = (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0)
        _paper(root, 'dayroom_sheet%d' % k, (x, y, 0.006 + 0.001 * k), right, up, rng,
               words='AGAIN' if k % 4 == 0 else None)
    hw.emit('dayroom_ward_hw', root)


def set_dayroom(root, t):
    set_lamps(root, t)
    k = min(1.0, max(0.0, (t - shots.T['spoon_slip']) / 0.3))
    slip = k * k * (3 - 2 * k)
    for ob in root.children_recursive:
        if ob.get('kind') == 'loose':
            ob.location = (TABLE_X - 0.036, TABLE_Y + 0.19 + 0.06 * slip, TABLE_TOP + 0.456 - 0.19 * slip * slip)
            ob.rotation_euler = (-1.25 * slip * slip, 0.0, 0.0)


def build_dayroom(parent=None, seed=21):
    root = geo.empty('dayroom', parent)
    rng = np.random.default_rng(seed)
    _floor(root, rng)
    _walls(root, rng)
    for i, spec in enumerate(WINDOWS):
        _window(root, i, *spec)
    _table(root, rng)
    _spoon_bicycle(root, rng)
    _mirror(root)
    stool(root, 'pedaller')
    _wall_wheel(root, rng)
    _floor_pad(root, rng)
    _bed(root)
    _wheelchair(root, (7.95, 12.30), 203.0)
    _clock(root)
    _furniture(root, np.random.default_rng(seed + 7))
    for k, (x, y) in enumerate(((6.40, Y1 - 0.10), (8.40, Y1 - 0.10))):
        radiator(root, x, y, yaw=-math.pi / 2, name='dayroom_radiator_n%d' % k)
    for k, y in enumerate((8.95, 13.35)):
        radiator(root, X1 - 0.10, y, name='dayroom_radiator_f%d' % k)

    # pendants on long cords, low enough for the camera to see them burning
    for i, (x, y, z, power) in enumerate(((6.60, 12.85, 1.90, PENDANT), (3.70, 13.75, 2.12, PENDANT),
                                          (6.55, 9.55, 2.10, PENDANT), (3.10, 9.35, 2.30, PENDANT))):
        _open_bulb(hanging_lamp(root, 'daylamp_%d' % i, x, y, HEIGHT - z, power, height=HEIGHT, index=10 + i))
    for k, (wall, normal) in enumerate((((X1 - 0.02, 10.30, 1.92), (-1, 0, 0)), ((X1 - 0.02, 14.60, 1.92), (-1, 0, 0)),
                                        ((7.40, Y1 - 0.02, 1.92), (0, -1, 0)), ((2.75, Y1 - 0.02, 1.92), (0, -1, 0)),
                                        ((5.60, Y0 + 0.02, 1.88), (0, 1, 0)), ((8.00, Y0 + 0.02, 1.88), (0, 1, 0)))):
        _sconce(root, 'daylamp_wall%d' % k, wall, normal, SCONCE, 20 + k)
    light('day_ceiling', 'AREA', (5.6, 12.2, HEIGHT - 0.06), CEILING_FILL, (0.86, 0.78, 0.62), root,
          target=(5.6, 12.2, 0.0), size=3.2)

    n = 110
    x = rng.uniform(X0 + 0.15, X1 - 0.15, n)
    y = rng.uniform(Y0 + 0.15, Y1 - 0.15, n)
    loose_feathers(np.stack([x, y, np.full(n, 0.006)], axis=1), rng, root, 'dayroom_feathers', (0.04, 0.12))
    hw = Hardware(98)
    S = Builder()
    for a, ang in (((6.05, 12.55), 2.2), ((6.10, 13.30), 0.6), ((5.55, 12.9), 4.4)):
        p = V(a[0], a[1], 0.010)
        spoon(S, hw, p, p + V(0.17 * math.cos(ang), 0.17 * math.sin(ang), 0.0), (0, 0, 1))
    S.object('dayroom_droppedspoons', tarnished_silver(), root)
    haze_box('dayroom_haze', (X0 + 0.02, Y0 + 0.02, 0.0), (X1 - 0.02, Y1 - 0.02, HEIGHT - 0.02), 0.016, root)
    set_dayroom(root, 0.0)
    return root
