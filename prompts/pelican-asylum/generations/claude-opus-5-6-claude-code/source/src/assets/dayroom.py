"""The day room (shots.DAYROOM), forty years after anybody last cleaned it, with five patients still in it.

build_dayroom() returns the root. set_dayroom(root, t) sets everything that moves for film time t: the slipping
spoon, the bulbs (one is failing), rain on the glass, the trees outside. Both are pure functions of t.
Its west wall (the iron screen and doorway) is the corridor's, so build both.
The shell is ward.py, the furniture and the marks are wardstuff.py; this file says what is where, and lights it.
"""

import math

import numpy as np

import shots

from . import geo, mats, ruin, ward, wardstuff as ws
from .cell import Wall, stool
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware
from .props import haze_box, lettering, light
from .ward import UP, Kit, stick

X0, X1 = shots.DAYROOM['x0'], shots.DAYROOM['x1']
Y0, Y1 = shots.DAYROOM['y0'], shots.DAYROOM['y1']
HEIGHT = shots.DAYROOM['height']
UPPER = (0.225, 0.220, 0.152)
MIRROR_AHEAD = 0.85                       # as the animatic stands it in front of the arguer
MIRROR_W, MIRROR_H = 1.48, 1.63           # the pane
TABLE_X, TABLE_Y, TABLE_TOP = 6.6, 12.85, 0.462


# ---------------------------------------------------------------- materials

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
    """Silvered glass: a true mirror across its middle; from the edges in, the silver has gone black and brown in
    creeping blooms, with a scatter of pinholes ahead of them. Reads 'pane' (0..1 across and up a pane of
    MIRROR_W x MIRROR_H; never call it 'uv', which Cycles takes for a UV map and reads as zero)."""
    t = mats.Tree('mirror_glass')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    sep = t.n('SeparateXYZ', None, Vector=t.attr('pane').outputs['Vector'])
    du = m('SUBTRACT', 0.5, m('ABSOLUTE', m('SUBTRACT', sep.outputs['X'], 0.5)))
    dv = m('SUBTRACT', 0.5, m('ABSOLUTE', m('SUBTRACT', sep.outputs['Y'], 0.5)))
    inset = m('MINIMUM', m('MULTIPLY', du, MIRROR_W), m('MULTIPLY', dv, MIRROR_H))                 # metres
    creep = m('ADD', inset, m('MULTIPLY', m('SUBTRACT', t.noise(pos, 6.0, 9, 0.70), 0.5), 0.34))
    lost = t.ramp(creep, 0.010, 0.060, 1.0, 0.0)
    cells = m('MULTIPLY', t.ramp(t.noise(pos, 62.0, 6, 0.74), 0.50, 0.60), t.ramp(creep, 0.03, 0.16, 1.0, 0.0))
    pins = m('MULTIPLY', t.ramp(t.noise(pos, 105.0, 3), 0.68, 0.73), t.ramp(creep, 0.08, 0.34, 1.0, 0.0))
    lost = m('MAXIMUM', lost, m('MAXIMUM', cells, pins))
    tone = t.mix(t.ramp(t.noise(pos, 19.0, 6, 0.7), 0.36, 0.62), (0.010, 0.009, 0.008), (0.062, 0.044, 0.024))
    film = m('ADD', m('MULTIPLY', t.ramp(t.noise(pos, 2.6, 8, 0.70), 0.46, 0.70), 0.10), t.ramp(sep.outputs['Y'], 0.0, 0.30, 0.13, 0.0))
    wiped = t.noise(t.vmath('MULTIPLY', pos, (6.0, 6.0, 22.0)), 1.0, 5, 0.65)
    film = m('MULTIPLY', film, t.ramp(wiped, 0.34, 0.62, 0.35, 1.0))
    silver = t.principled(Base_Color=t.mix(lost, (0.80, 0.82, 0.79), (0.10, 0.08, 0.05)), Metallic=1.0,
                          Roughness=m('ADD', m('MULTIPLY', lost, 0.40), t.ramp(t.noise(pos, 3.0, 5), 0.50, 0.72, 0.002, 0.012)))
    back = t.principled(Base_Color=tone, Roughness=0.30, Specular_IOR_Level=0.5)
    mix = t.n('MixShader')
    t.set(mix, '0', m('MULTIPLY', lost, 0.93))
    t.t.links.new(silver.outputs[0], mix.inputs[1])
    t.t.links.new(back.outputs[0], mix.inputs[2])
    dust = t.n('BsdfDiffuse', None, Color=(0.085, 0.076, 0.060, 1))
    out = t.n('MixShader')
    t.set(out, '0', film)
    t.t.links.new(mix.outputs[0], out.inputs[1])
    t.t.links.new(dust.outputs[0], out.inputs[2])
    t.surface(out)
    return t.m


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
    K = Kit()
    ws.table(K, rng, (TABLE_X, TABLE_Y), (0.70, 1.10), TABLE_TOP, V(0.066, 0.036, 0.020), legs=0.062, warp=0.003, turned_legs=True)
    K.object('dayroom_table', ward.scabbed('tabletop', -0.02), root)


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


def _mirror(root, rng):
    c, n = mirror_spot()
    side = V(-n[1], n[0], 0)
    hw = Hardware(96)
    W, B = Kit(), Builder()
    dark = V(0.050, 0.027, 0.016)
    P = lambda s, z, d=0.0: c + side * s + UP * z + n * d

    # the pane, broken across two corners: each piece still true, none quite in the plane of the others
    rect = [V(-0.74, 0.17), V(0.74, 0.17), V(0.74, 1.80), V(-0.74, 1.80)]
    parts = [rect]
    for q, ang in (((0.40, 0.42), -0.72), ((-0.52, 1.66), -0.95)):
        nrm = V(math.cos(ang), math.sin(ang))
        parts = [h for part in parts for s in (1, -1) for h in [ward._clip(part, V(*q) + nrm * s * 0.0006, nrm * s)] if len(h) >= 3]
    main = max(range(len(parts)), key=lambda i: np.ptp(np.array(parts[i]), axis=0).prod())
    for i, part in enumerate(parts):
        q = np.array(part)
        mid = q.mean(0)
        lean = (0, 0) if i == main else rng.normal(0, 0.012, 2)
        d = 0.012 + (q - mid) @ np.asarray(lean)
        v = np.stack([P(a, b, k) for (a, b), k in zip(q, d)])
        k = len(q)
        tris = [(0, j, j + 1) for j in range(1, k - 1)]
        geo.mesh_obj('dayroom_mirror_glass%d' % i, v, f3=tris, mat=mirror_glass(), parent=root, smooth=False,
                     attrs={'pane': (np.column_stack([(q[:, 0] + 0.74) / 1.48, (q[:, 1] - 0.17) / 1.63, 0 * d]), 'FLOAT_VECTOR')})

    s_ = lambda pts, w, h, up=n, **k: stick(W, rng, pts, w, h, up=up, color=dark * rng.uniform(0.8, 1.2), dirt=0.55, step=0.02, **k)
    for a in (-0.46, 0.0, 0.46):                                                      # backboards
        s_([P(a, 0.15, -0.010), P(a, 1.82, -0.010)], 0.50, 0.012)
    for a in (-0.768, 0.768):
        s_([P(a, 0.105, 0.004), P(a, 1.865, 0.004)], 0.066, 0.052, radius=0.12, mid=5, grease=0.30, rough=0.0022)
        s_([P(a * 0.982, 0.15, 0.034), P(a * 0.982, 1.82, 0.034)], 0.022, 0.014, radius=0.4)
    for z in (0.142, 1.828):
        s_([P(-0.80, z, 0.005), P(0.80, z, 0.005)], 0.066, 0.052, radius=0.12, mid=5, rough=0.0022)
        s_([P(-0.75, z + (0.014 if z < 1 else -0.014), 0.035), P(0.75, z + (0.014 if z < 1 else -0.014), 0.035)], 0.022, 0.014, radius=0.4)
    s_([P(-0.62, 1.86), P(-0.30, 1.925), P(0.0, 1.985), P(0.10, 1.975)], 0.050, 0.034, radius=0.4, taper=(0.7, 1, 1, 0.5), rough=0.004)       # the crest, half gone
    for a in (-0.87, 0.87):
        z = np.array([0.0, 0.10, 0.16, 0.55, 0.98, 1.04, 1.45, 1.86, 1.90, 1.95])
        r = np.interp(np.linspace(0, 1.95, 60), z, np.array([0.026, 0.040, 0.028, 0.036, 0.028, 0.042, 0.030, 0.026, 0.044, 0.010]))
        s_([P(a, 0.0), P(a, 1.95)], 0.070, 0.070, radius=0.49, taper=r / 0.035, mid=1)
        for d in (-0.30, 0.30):
            s_([P(a, 0.17), P(a, 0.075, d * 0.55), P(a, 0.018, d)], 0.050, 0.044, up=(0, 0, 1), radius=0.35, taper=(1.1, 0.8), grease=0.3)
        hw.wire(np.array([P(a, 1.0), P(a * 0.92, 1.0)]), 0.014, sides=10)
        hw.rivet(P(a * 1.035, 1.0), side * math.copysign(1, a), 0.028)
    s_([P(-0.87, 0.15), P(0.87, 0.15)], 0.046, 0.046, up=(0, 0, 1), radius=0.45)
    # held together: cord round the post and the frame, where it was thrown against something
    xf = lambda v: np.asarray(v, float)
    for a, z, turns in ((0.82, 1.32, 9), (-0.82, 0.62, 7)):
        ws.lash(B, rng, xf, P(a, z, 0.0), UP, 0.066, turns=turns, r=0.0042)
    W.object('dayroom_mirror_frame', ward.scabbed('mirrorframe', 0.03), root)
    B.object('dayroom_mirror_cord', mats.vcol('thread', 0.7, 900.0, 0.0003), root)
    hw.emit('dayroom_mirror_hw', root)


# ---------------------------------------------------------------- the other patients' places

def _wall_wheel(root, rng):
    """A bicycle wheel on an iron pin, spokes missing, turned by one bird so long the rim is polished."""
    cy = shots.ACTORS['counter']['y']
    c = V(X1 - 0.080, cy, 1.05)
    tyre, rim, spoke = Builder(), Builder(), Builder()
    t = np.linspace(0, geo.TAU, 150)
    ring = lambda r, dx=0.0: np.stack([np.full(t.shape, c[0] + dx) + 0.004 * np.sin(t * 2 + 0.7), c[1] + r * np.cos(t), c[2] + r * np.sin(t)], 1)
    a = np.linspace(0.35, 0.35 + geo.TAU * 0.93, 150)                       # perished, and hanging off where it split
    slack = 0.055 * np.clip((a - (a[-1] - 0.9)) / 0.9, 0, 1) ** 2
    path = np.stack([c[0] - slack * 0.8 + 0.004 * np.sin(a * 2 + 0.7), c[1] + (0.462 + slack) * np.cos(a), c[2] + (0.462 + slack) * np.sin(a) - slack * 0.8], 1)
    v, q, tr = geo.tube(path, 0.0195 * (0.9 + 0.2 * ward.noise(path, 9.0, 4)), 14)
    tyre.add(v, q, tr, color=V(0.020, 0.018, 0.016)[None] * (0.5 + 1.2 * ward.noise(v, 30.0, 5))[:, None])
    for r, w in ((0.437, 0.0125), (0.424, 0.0075)):
        v, q, tr = geo.tube(ring(r), w, 12, caps=False)
        rim.add(v, q, tr, color=(0.090, 0.070, 0.048))
    lost = {4, 11, 12, 21, 27}
    for k in range(32):
        if k in lost:
            continue
        g = k / 32 * geo.TAU
        hub = c + V(0.022 * (-1) ** k, 0.020 * math.cos(g + 1.25 * (-1) ** (k // 2)), 0.020 * math.sin(g + 1.25 * (-1) ** (k // 2)))
        out = c + V(0, 0.428 * math.cos(g), 0.428 * math.sin(g))
        pts = [hub, (hub + out) / 2, out]
        if k in (3, 18):                                                     # sprung out of the rim
            pts = [hub, hub + (out - hub) * 0.45 + V(-0.05, 0, 0), hub + (out - hub) * 0.62 + V(-0.13, 0.02, -0.03)]
        v, q, tr = geo.tube(catmull(pts, 14), 0.0017, 6)
        spoke.add(v, q, tr, color=(0.16, 0.12, 0.08))
    v, q, tr = geo.tube(np.array([c - V(0.045, 0, 0), c + V(0.045, 0, 0)]), 0.021, 16)
    spoke.add(v, q, tr, color=(0.12, 0.085, 0.05))
    v, q, tr = geo.tube(np.array([(X1 + 0.03, cy, 1.05), (X1 - 0.150, cy, 1.052)]), 0.011, 12)
    rim.add(v, q, tr, color=(0.05, 0.05, 0.04))
    v, q, tr = geo.tube(np.array([(X1 + 0.03, cy, 1.05), (X1 - 0.004, cy, 1.05)]), 0.050, 22)
    rim.add(v, q, tr, color=(0.05, 0.05, 0.04))
    tyre.object('dayroom_wallwheel_tyre', mats.vcol('perished', 0.85, 160.0, 0.0022), root)
    rim.object('dayroom_wallwheel_rim', mats.rust(), root)
    spoke.object('dayroom_wallwheel_spokes', mats.iron(), root)


def _floor_pad(root, rng):
    a = shots.ACTORS['rocker']
    pad = Wall('rockerpad', (a['x'] - 0.55, a['y'] - 0.55, 0.012), (1, 0, 0), (0, 1, 0), (1.1, 1.1), depth=0.085,
               cell=(0.37, 0.37), seed=700, seams=0)
    B, S = Builder(), Builder()
    pad.buttons(B, rng)

    def crushed(ob):
        """Forty years of one bird: beaten flat in the middle, lumpy round it, curling at one corner."""
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        x, y = co[:, 0] - a['x'], co[:, 1] - a['y']
        p = np.stack([x, y], 1)
        k = 0.42 + 0.95 * ward.fbm(p, 3.1, 4, 705) - 0.34 * np.exp(-(np.hypot(x + 0.03, y + 0.02) / 0.36) ** 2)
        co[:, 2] = 0.008 + (co[:, 2] - 0.008) * k + (ward.fbm(p, 8.0, 4, 706) - 0.5) * 0.020 * (co[:, 2] > 0.03)
        co[:, 2] += 0.055 * np.clip((x - y - 0.72) / 0.35, 0, 1) ** 2
        co[:, 0] += (ward.fbm(p, 2.2, 3, 707) - 0.5) * 0.07
        co[:, 1] += (ward.fbm(p, 2.2, 3, 708) - 0.5) * 0.07
        me.vertices.foreach_set('co', co.reshape(-1))
        me.update()

    before = set(root.children)
    pad.build(0.008, root, tint=(0.165, 0.145, 0.095), floor=True, mat=ws.foul_pad())
    for ob in set(root.children) - before:
        if ob.type == 'MESH':
            crushed(ob)
    for x, y, k in ((-0.50, -0.42, 170), (0.44, -0.52, 150), (-0.55, 0.30, 90), (0.52, 0.18, 90)):      # burst along the edge
        ws.stuffing(S, rng, (a['x'] + x, a['y'] + y, 0.045), k, 0.075)
    crushed(B.object('dayroom_pad_buttons', mats.vcol('button', 0.55, 400.0, 0.0006), root))
    S.object('dayroom_pad_stuffing', mats.vcol('horsehair', 0.9, 300.0, 0.0002), root)
    K = Kit()                                                               # sacking under it, rotted into the floor
    n = 90
    u, w = np.meshgrid(np.linspace(-0.62, 0.62, n), np.linspace(-0.62, 0.62, n), indexing='ij')
    p = np.stack([u, w], -1)
    edge = np.maximum(np.abs(u), np.abs(w)) + (ward.fbm(p, 6.0, 4, 703) - 0.5) * 0.16
    z = 0.010 + (ward.fbm(p, 9.0, 4, 704) - 0.5) * 0.022
    P = np.stack([a['x'] + u, a['y'] + w, np.maximum(z, 0.001)], -1)
    K.add(P.reshape(-1, 3), geo.grid_faces(n, n)[(edge[:-1, :-1] < 0.60).ravel()], color=(0.060, 0.048, 0.030),
          fuv=np.stack([u, w, 0 * u + 0.3], -1).reshape(-1, 3))
    K.object('dayroom_pad_base', ward.rag(), root)


def _bed(root, rng):
    """An iron bed against the south wall, its mattress burst, its straps still done up."""
    x0, x1, y0, y1 = 6.9, 9.0, Y0 + 0.10, Y0 + 0.88
    ym = (y0 + y1) / 2
    B = Builder()
    col = (0.150, 0.150, 0.115)

    def pipe(a, b, r=0.019):
        v, q, t = geo.tube(np.array([a, b], float), r, 14, up=(0, 1, 0) if a[2] != b[2] else (0, 0, 1))
        B.add(v, q, t, color=col)

    for x, top in ((x0, 0.84), (x1, 1.14)):
        for y in (y0, y1):
            pipe((x, y, -0.01), (x, y, top), 0.023)
        for z in (top - 0.03, 0.52):
            pipe((x, y0, z), (x, y1, z))
        for k, y in enumerate(np.linspace(y0, y1, 7)[1:-1]):
            if (k, x) != (3, x0):
                pipe((x, y, 0.52), (x + (0.10 if k == 1 else 0), y, top - 0.03), 0.009)
    for y in (y0, y1):
        pipe((x0, y, 0.40), (x1, y, 0.40), 0.022)
    for x in np.linspace(x0, x1, 11):
        pipe((x, y0, 0.41), (x, y1, 0.41), 0.005)
    B.object('dayroom_bed_iron', mats.rust(), root)
    n, m = 150, 60
    u, w = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing='ij')
    p = np.stack([u * 1.03, w * 0.40], -1)
    e = np.clip(1 - np.abs(u) ** 10, 0, 1) ** 0.5 * np.clip(1 - np.abs(w) ** 6, 0, 1) ** 0.5
    hollow = 0.075 * np.exp(-((u + 0.05) / 0.55) ** 2 - (w / 0.7) ** 2)
    burst = smoothstep(0.55, 0.60, ward.fbm(p, 2.8, 4, 61) + 0.12 * np.exp(-((u - 0.35) / 0.2) ** 2))
    z = 0.425 + 0.125 * e - hollow + (ward.fbm(p, 7.0, 4, 62) - 0.5) * 0.045 - 0.055 * burst
    P = np.stack([7.95 + u * 1.03, ym + w * 0.375, z], -1)
    stripe = 0.5 + 0.5 * np.tanh(6 * np.sin(p[..., 1] * 130))
    tone = V(0.185, 0.165, 0.115) * (0.55 + 0.45 * stripe)[..., None] * (1 - burst[..., None]) + V(0.060, 0.045, 0.025) * burst[..., None]
    K = Kit()
    K.add(P.reshape(-1, 3), geo.grid_faces(n, m), color=tone.reshape(-1, 3), fuv=np.stack([p[..., 0], p[..., 1], 0 * u + 0.61], -1).reshape(-1, 3))
    K.object('dayroom_mattress', ward.rag(), root)
    S = Builder()
    for x, y in ((8.25, ym + 0.1), (8.35, ym - 0.05), (7.5, ym + 0.2), (8.1, y1 - 0.02), (7.3, y1)):
        ws.stuffing(S, rng, (x, y, 0.53), 130, 0.09)
    S.object('dayroom_mattress_stuffing', mats.vcol('horsehair', 0.9, 300.0, 0.0002), root)
    hw = Hardware(97)
    for x in (7.42, 8.02, 8.62):
        y = np.linspace(y0 - 0.02, y1 + 0.02, 80)
        z = 0.585 - 0.050 * math.exp(-((x - 7.95) / 0.5) ** 2) - 0.15 * smoothstep(0.33, 0.42, np.abs(y - ym))
        path = np.stack([np.full(80, x) + 0.03 * np.sin(y * 5), y, z], axis=1)
        hw.strap(path, np.tile((0.0, 0.0, 1.0), (80, 1)), width=0.054, thick=0.005)
        hw.buckle(path[50], path[51] - path[49], (0, 0, 1), width=0.054, length=0.042)
    hw.emit('dayroom_bed_straps', root)


def _wheelchair(root, rng, at, heading):
    """Built facing +y at the origin and turned there: rust all through, one tyre off, the hide split open."""
    root = geo.empty('dayroom_wheelchair_spot', root)
    root.location, root.rotation_euler = (at[0], at[1], -0.012), (0.012, -0.030, math.radians(heading - 90.0))
    I, T, S = Builder(), Builder(), Builder()
    col = (0.070, 0.072, 0.056)

    def pipe(points, r=0.0135):
        path = catmull(points, 34)
        v, q, t = geo.tube(path, r * (0.95 + 0.12 * ward.noise(path, 30.0, 3)), 12)
        I.add(v, q, t, color=col)

    def ring(x, y, z, r, spokes, missing=(), tyre=True, wob=0.006):
        a = np.linspace(0, geo.TAU, 110)
        base = lambda rr: np.stack([x + wob * np.sin(a * 2 + x), y + rr * np.cos(a), z + rr * np.sin(a)], 1)
        v, q, t = geo.tube(base(r - 0.020), 0.0105, 10, caps=False)
        I.add(v, q, t, color=col)
        if tyre:
            v, q, t = geo.tube(base(r), 0.0165, 12, caps=False)
            T.add(v, q, t, color=V(0.020, 0.018, 0.016)[None] * (0.5 + 1.2 * ward.noise(v, 26.0, 5))[:, None])
        for k in range(spokes):
            if k in missing:
                continue
            g = k / spokes * geo.TAU
            h = g + 1.1 * (-1) ** (k // 2)
            v, q, t = geo.tube(np.array([(x + 0.022 * (-1) ** k, y + 0.018 * math.cos(h), z + 0.018 * math.sin(h)),
                                         (x, y + (r - 0.024) * math.cos(g), z + (r - 0.024) * math.sin(g))]), 0.0017 if spokes > 10 else 0.005, 6)
            S.add(v, q, t, color=(0.13, 0.095, 0.06))
        v, q, t = geo.tube(np.array([(x - 0.034, y, z), (x + 0.034, y, z)]), 0.017 if spokes > 10 else 0.012, 14)
        I.add(v, q, t, color=col)

    ring(-0.315, -0.05, 0.321, 0.30, 28, {2, 3, 9, 17, 22})
    ring(0.315, -0.05, 0.321, 0.30, 28, {5, 6, 7, 19}, tyre=False)
    for s in (-0.355, 0.355):                                               # the hand rims
        a = np.linspace(0, geo.TAU, 90)
        v, q, t = geo.tube(np.stack([np.full(90, s), -0.05 + 0.255 * np.cos(a), 0.321 + 0.255 * np.sin(a)], 1), 0.0085, 10, caps=False)
        I.add(v, q, t, color=col)
    a = np.linspace(0, geo.TAU * 0.95, 90)                                  # the tyre that came off, round the hub
    path = np.stack([0.345 + 0.02 * np.sin(a * 3), -0.03 + 0.28 * np.cos(a), 0.060 + 0.045 * np.sin(a) + 0.05 * np.abs(np.sin(a * 0.5))], 1)
    v, q, t = geo.tube(path, 0.0165, 12)
    T.add(v, q, t, color=(0.018, 0.016, 0.014))
    for s in (-0.25, 0.25):
        ring(s * 0.8, 0.44, 0.092, 0.075, 5, wob=0.0)
        pipe([(s, -0.17, 0.32), (s, -0.17, 0.52), (s, -0.19, 1.04), (s, -0.28, 1.07)])
        pipe([(s, -0.17, 0.50), (s, 0.12, 0.50), (s, 0.30, 0.50)])
        pipe([(s, -0.17, 0.73), (s, 0.06, 0.73), (s, 0.24, 0.71), (s, 0.25, 0.50)])
        pipe([(s, 0.28, 0.50), (s, 0.40, 0.30), (s, 0.48, 0.16)])
        pipe([(s * 0.8, 0.44, 0.09), (s, 0.34, 0.30), (s, 0.28, 0.50)], 0.012)
        pipe([(s, -0.17, 0.33), (s, 0.05, 0.40), (s, 0.28, 0.48)], 0.009)
    pipe([(-0.31, -0.05, 0.32), (0, -0.05, 0.32), (0.31, -0.05, 0.32)], 0.012)
    pipe([(-0.25, -0.16, 0.34), (0.0, 0.0, 0.42), (0.25, 0.26, 0.49)], 0.008)
    pipe([(0.25, -0.16, 0.34), (0.0, 0.0, 0.42), (-0.25, 0.26, 0.49)], 0.008)
    K = Kit()
    for s in (-0.25, 0.25):
        stick(K, rng, [(s, -0.13, 0.752), (s, 0.20, 0.742)], 0.055, 0.022, color=(0.05, 0.03, 0.018), radius=0.3, grease=0.8)
    stick(K, rng, [(-0.21, 0.50, 0.135), (-0.02, 0.51, 0.139)], 0.13, 0.016, color=(0.05, 0.03, 0.018), dirt=0.8)
    stick(K, rng, [(0.02, 0.49, 0.110), (0.20, 0.54, 0.150)], 0.13, 0.016, up=(0.3, 0.1, 1), color=(0.05, 0.03, 0.018), dirt=0.8)
    K.object('dayroom_wheelchair_wood', ward.scabbed(), root)
    I.object('dayroom_wheelchair', mats.rust(), root)
    T.object('dayroom_wheelchair_tyres', mats.vcol('perished', 0.85, 160.0, 0.0022), root)
    S.object('dayroom_wheelchair_spokes', mats.iron(), root)
    hide = LEATHER * 0.9
    rims = [ws.sling(root, 'dayroom_chairseat', ((-0.255, -0.17, 0.515), (0.255, -0.17, 0.515), (0.255, 0.27, 0.512), (-0.255, 0.27, 0.512)), 0.085,
                     rng, 71, mats.leather(), hide, holes=0.62, bias=(0.62, 0.55)),
            ws.sling(root, 'dayroom_chairback', ((0.25, -0.185, 0.61), (-0.25, -0.185, 0.61), (-0.25, -0.200, 1.00), (0.25, -0.200, 1.00)), 0.045,
                     rng, 73, mats.leather(), hide, holes=0.62, bias=(0.35, 0.60))]
    F = Builder()
    for edge in rims:
        for p in edge[rng.choice(len(edge), min(9, len(edge)), replace=False)] if len(edge) else ():
            ws.stuffing(F, rng, p, 22, 0.045)
    if F.n:
        F.object('dayroom_wheelchair_stuffing', mats.vcol('horsehair', 0.9, 300.0, 0.0002), root)
    hw = Hardware(94)
    xf = ws.placer((0, 0, 0))
    for x in (-0.262, 0.262):
        ws.hang_strap(hw, rng, xf, (x, 0.10, 0.758), (math.copysign(1, x), 0, 0), 0.30, width=0.036)
    ws.hang_strap(hw, rng, xf, (0.18, -0.20, 0.90), (0.2, -1, 0), 0.34, width=0.044)
    hw.emit('dayroom_wheelchair_straps', root)


def _clock(root):
    """Stopped, its glass gone, the minute hand hanging."""
    c = V(5.45, Y1 - 0.045, 2.10)
    B, F, H = Builder(), Builder(), Builder()
    turn = lambda v: v @ geo.rot_x(math.pi / 2).T @ geo.rot_y(0.10).T + c
    ws.turned(B, [(0.215, 0.0), (0.215, 0.030), (0.200, 0.046), (0.183, 0.040), (0.180, 0.020)], n=60, color=(0.050, 0.044, 0.034), xf=turn)
    ws.turned(F, [(0.182, 0.020), (0.10, 0.0205), (0.001, 0.021)], n=60, color=(0.30, 0.265, 0.180), xf=turn)
    B.object('dayroom_clock_case', mats.rust(), root)
    F.object('dayroom_clock_face', ws.enamel(), root)
    for i in range(1, 13):
        a = geo.TAU * i / 12 + 0.10
        lettering(root, 'dayroom_clock_%d' % i, str(i), 0.036, c + V(0.145 * math.sin(a), -0.024, 0.145 * math.cos(a)), (1, 0, 0), (0.016, 0.011, 0.008))
    for ang, length, r in ((math.radians(100), 0.085, 0.0065), (math.radians(176), 0.135, 0.0042)):
        tip = V(length * math.sin(ang), 0, length * math.cos(ang))
        v, q, t = geo.tube(np.array([c + V(0, -0.030, 0) - tip * 0.15, c + V(0, -0.030, 0) + tip]), r, 8)
        H.add(v, q, t, color=(0.012, 0.009, 0.007))
    H.object('dayroom_clock_hands', mats.iron(), root)


def _screen(root, rng):
    """A folding ward screen: three iron frames, the cloth rotted off most of them."""
    B, C, hw = Builder(), Kit(), Hardware(93)
    corners = [(2.30, 15.25), (2.78, 15.66), (2.62, 16.22), (3.12, 16.62)]
    for k, (a, b) in enumerate(zip(corners[:-1], corners[1:])):
        a, b = V(a[0], a[1], 0), V(b[0], b[1], 0)
        along = norm(b - a)
        lean = V(0.02, -0.03, 0) * k
        for p in (a + along * 0.015, b - along * 0.015):
            v, q, t = geo.tube(np.array([p, p + lean + V(0, 0, 1.72)]), 0.0125, 10, up=(0, 1, 0))
            B.add(v, q, t, color=(0.17, 0.165, 0.125))
        for z in (0.17, 1.70):
            v, q, t = geo.tube(np.array([a + lean * z / 1.7 + V(0, 0, z), b + lean * z / 1.7 + V(0, 0, z)]), 0.0105, 10)
            B.add(v, q, t, color=(0.17, 0.165, 0.125))
        nrm = np.cross(along, UP)
        top = (a + b) / 2 + lean + V(0, 0, 1.69)
        ward._cloth(C, rng, top, np.linalg.norm(b - a) - 0.05, 1.46 if k != 1 else 0.95, along, nrm, (0.175, 0.150, 0.095), folds=9, seed=510 + k)
    B.object('dayroom_screen_frame', mats.rust(), root)
    C.object('dayroom_screen_cloth', ward.rag(), root)


# ---------------------------------------------------------------- the furniture of a day room

def _furniture(root, rng, ground):
    hw = Hardware(99)
    W, Tin, En, Gl, Lb, Cord, Food, Inst = Kit(), Builder(), Builder(), Builder(), Kit(), Builder(), Builder(), Builder()

    # the long table under the north windows: a meal nobody cleared, forty years old
    top = 0.742
    ws.table(W, rng, (6.75, 15.55), (1.50, 0.78), top, V(0.085, 0.088, 0.066), lost=6, legs=0.064, warp=0.010)
    ws.plate(En, Food, rng, (6.34, 15.42, top))
    ws.plate(En, Food, rng, (6.86, 15.36, top), 0.112)
    ws.plate(En, Food, rng, (7.28, 15.70, top + 0.004), 0.100, food=False)
    ws.bowl(En, Food, rng, (6.60, 15.70, top), food=True)
    ws.bowl(En, Food, rng, (7.12, 15.38, top), (0.32, 0.30, 0.23), food=True)
    ws.mug(En, rng, (6.52, 15.34, top), 2.0)
    ws.mug(En, rng, (7.06, 15.66, top), 0.6, over=True)
    ws.mug(En, rng, (6.16, 15.66, top), 4.0, (0.14, 0.18, 0.19))
    ws.tray(Tin, rng, (6.95, 15.72, top + 0.012), (0.40, 0.29), turn=0.35, tip=-0.05)

    # chairs, none of them whole
    chair = lambda at, h, paint, **k: ws.chair(W, Cord, hw, rng, at, h, paint, **k)
    chair((6.36, 14.88), 97.0, ws.CREAMY, lost=('slat',), straps=2)
    chair((7.22, 14.90), 62.0, ws.BROWN, lost=('plank', 'rail'), roll=0.02, straps=2)
    ws.restraint_chair(W, Cord, hw, rng, (7.34, 15.76), 196.0, V(0.105, 0.098, 0.068))
    chair((7.50, 13.26), 203.0, ws.SAGE, lost=('top',), straps=2)
    chair((7.42, 16.60, 0.0), 262.0, ws.BLACKISH, lost=('leg',), roll=0.10, tip=0.05)
    chair((9.42, 16.52), 232.0, ws.CREAMY, lost=('slat',), straps=2)
    chair((6.28, 8.42), 62.0, ws.BROWN, lost=('rail',))
    chair((5.02, 10.92, 0.215), -101.0, ws.SAGE, tip=math.pi / 2 + 0.20, roll=0.10, lost=('slat', 'rail'), straps=1)
    chair((3.35, 10.35, 0.19), 20.0, ws.BROWN, tip=0.4, roll=math.pi / 2 - 0.12, lost=('top', 'leg'), mended=False)
    chair((8.95, 9.05, 0.19), 160.0, ws.CREAMY, tip=0.1, roll=-math.pi / 2 + 0.10, lost=('plank',), mended=False)

    # tin on the floor where it was put down, or thrown
    z = lambda x, y: float(ground.height(np.array(x), np.array(y)))
    for x, y, food in ((5.42, 10.44, True), (6.62, 9.92, True), (4.98, 13.62, True), (8.02, 15.02, True), (5.72, 12.02, False), (8.40, 10.30, True), (3.72, 13.10, False)):
        ws.plate(En, Food, rng, (x, y, z(x, y)), rng.uniform(0.095, 0.115), food=food)
    ws.tray(Tin, rng, (5.62, 9.98, z(5.62, 9.98)), (0.40, 0.30), turn=0.7)
    for x, y, over in ((5.70, 10.72, True), (6.92, 10.02, False), (8.22, 14.86, True), (5.28, 13.78, True), (7.72, 13.72, True), (8.72, 12.62, True)):
        ws.mug(En, rng, (x, y, z(x, y)), rng.uniform(0, 6), over=over)
    ws.bowl(En, Food, rng, (7.98, 15.42, z(7.98, 15.42)), food=True)
    ws.bowl(En, Food, rng, (5.18, 10.10, z(5.18, 10.10)), food=False)

    # the medicine trolley
    tx, ty = 5.45, 16.50
    for zz, tip in ((0.32, 0.0), (0.80, 0.012)):
        ws.tray(Tin, rng, (tx, ty, zz), (0.76, 0.46), tip=tip)
    for x in (tx - 0.35, tx + 0.35):
        for y in (ty - 0.20, ty + 0.20):
            v, q, t = geo.tube(np.array([(x, y, 0.07), (x, y, 0.94)]), 0.0115, 10, up=(0, 1, 0))
            Tin.add(v, q, t, color=(0.17, 0.17, 0.14))
            a = np.linspace(0, geo.TAU, 22)
            v, q, t = geo.tube(np.stack([x + 0.0 * a, y + 0.034 * np.cos(a), 0.044 + 0.034 * np.sin(a)], 1), 0.010, 8, caps=False)
            Tin.add(v, q, t, color=(0.03, 0.028, 0.025))
    for y in (ty - 0.20, ty + 0.20):
        v, q, t = geo.tube(np.array([(tx - 0.35, y, 0.94), (tx + 0.35, y, 0.94)]), 0.0095, 10)
        Tin.add(v, q, t, color=(0.17, 0.17, 0.14))
    amber, green, clear = (0.20, 0.075, 0.016), (0.05, 0.11, 0.055), (0.42, 0.44, 0.38)
    for k in range(9):
        ws.bottle(Gl, Lb, rng, (tx - 0.30 + 0.062 * k, ty + 0.12 - 0.045 * (k % 2) + rng.normal(0, 0.006), 0.822), (amber, green, amber, clear)[k % 4],
                  rng.uniform(0.12, 0.215), rng.uniform(0.021, 0.034), label=k % 3 != 1, broken=k == 5)
    ws.bottle(Gl, Lb, rng, (tx + 0.02, ty - 0.13, 0.822), amber, 0.17, 0.028, lying=True)
    ws.bowl(En, Food, rng, (tx + 0.27, ty - 0.10, 0.820))
    ws.turned(En, [(0.002, 0.006), (0.085, 0.0), (0.125, 0.050), (0.138, 0.055), (0.120, 0.052), (0.080, 0.008), (0.002, 0.010)], (tx - 0.18, ty - 0.09, 0.820), (0.42, 0.41, 0.35), dent=0.02)
    ws.instruments(Inst, rng, (tx - 0.18, ty - 0.09, 0.828), 10, (0.045, 0.03))
    ws.instruments(Inst, rng, (tx + 0.10, ty - 0.10, 0.822), 6, (0.09, 0.05))
    for x, y in ((5.05, 16.02), (5.72, 15.98), (6.05, 13.98), (4.80, 13.95), (8.35, 11.80)):
        ws.bottle(Gl, Lb, rng, (x, y, z(x, y)), (amber, clear)[int(x * 10) % 2], rng.uniform(0.13, 0.19), rng.uniform(0.022, 0.032), lying=True)
    ws.instruments(Inst, rng, (5.62, 15.78, z(5.62, 15.78) + 0.004), 5, (0.16, 0.10))

    # a bench along the south wall, a drip stand, a locker: seen only in the mirror
    for y in (7.98, 8.13):
        stick(W, rng, [(3.80, y, 0.425), (4.6, y, 0.418), (5.45, y, 0.425)], 0.145, 0.036, color=ws.BROWN, grease=0.5)
    for x in (3.92, 5.33):
        for y in (7.95, 8.16):
            stick(W, rng, [(x, y, 0.0), (x, y, 0.405)], 0.05, 0.05, up=(0, 1, 0), color=ws.BROWN)
    v, q = geo.box((9.39, 8.10, 0.37), (0.38, 0.40, 0.66))
    Tin.add(v, q, color=(0.12, 0.13, 0.10))
    for pts, r in (([(8.95, 9.02, 0.03), (9.03, 9.05, 1.86)], 0.011), ([(9.03, 9.05, 1.84), (9.16, 9.05, 1.89)], 0.006), ([(9.03, 9.05, 1.84), (8.90, 9.05, 1.88)], 0.006)):
        v, q, t = geo.tube(np.array(pts), r, 10, up=(0, 1, 0))
        Tin.add(v, q, t, color=(0.16, 0.16, 0.13))
    ws.bottle(Gl, Lb, rng, (9.16, 9.05, 1.66), clear, 0.20, 0.045)
    Cord_path = catmull([(9.16, 9.05, 1.66), (9.20, 8.96, 1.15), (9.02, 8.72, 0.62), (8.80, 8.55, 0.60)], 50)
    v, q, t = geo.tube(Cord_path, 0.004, 6)
    Cord.add(v, q, t, color=(0.09, 0.05, 0.025))

    W.object('dayroom_ward_wood', ward.scabbed(), root)
    Tin.object('dayroom_ward_tin', mats.rust(), root)
    En.object('dayroom_ward_enamel', ws.enamel(), root)
    Food.object('dayroom_ward_food', ruin.rubbish('food', 0.62), root)
    Gl.object('dayroom_ward_bottles', ws.bottle_glass(), root)
    Lb.object('dayroom_ward_labels', ws.paper(), root)
    Cord.object('dayroom_ward_cord', mats.vcol('thread', 0.7, 900.0, 0.0003), root)
    Inst.object('dayroom_ward_instruments', mats.iron(), root)
    hw.emit('dayroom_ward_hw', root)

    # radiators: one torn off the wall, one foot through the floor
    R = Builder()
    ws.radiator(R, rng, (6.16, Y1 - 0.14, 0.0), yaw=-math.pi / 2)
    ws.radiator(R, rng, (8.62, Y1 - 0.13, 0.0), yaw=-math.pi / 2, sections=8)
    ws.radiator(R, rng, (X1 - 0.14, 8.93, 0.0))
    ws.radiator(R, rng, (X1 - 0.20, 13.22, -0.02), yaw=0.10, tip=-0.17, roll=-0.10, sections=10)
    R.object('dayroom_radiators', mats.rust(), root)


def _obsessions(root, rng, ground):
    """The drawings, on the board, off the board and over the wall; the count beside the wheel; the claws."""
    K = Kit()
    for k in range(7):                                                      # the board: planks, one hanging
        zz = 1.215 + k * 0.133
        a, b = 14.93, 16.46
        path = [(X1 - 0.032, a, zz), (X1 - 0.034, b, zz)] if k else [(X1 - 0.032, a, zz + 0.01), (X1 - 0.10, b - 0.12, zz - 0.17)]
        stick(K, rng, path, 0.129, 0.020, up=(-1, 0, 0), color=V(0.075, 0.056, 0.036), dirt=0.6, mid=6, cup=0.003, rough=0.002)
    for y in (14.92, 16.47):
        stick(K, rng, [(X1 - 0.040, y, 1.14 if y < 15 else 1.24), (X1 - 0.040, y, 2.12)], 0.052, 0.036, up=(-1, 0, 0), color=ws.BROWN)
    stick(K, rng, [(X1 - 0.040, 14.90, 2.12), (X1 - 0.040, 16.49, 2.11)], 0.052, 0.036, up=(-1, 0, 0), color=ws.BROWN)
    K.object('dayroom_board', ward.scabbed('board', -0.05), root)
    P, hw = ws.Papers(rng), Hardware(92)
    face = lambda tilt: ((0, -1, tilt), (0, tilt, 1))
    _, sound = ws.on_wall('far')
    y = np.concatenate([rng.uniform(14.98, 16.36, 38), rng.normal(15.6, 0.62, 34)])
    zz = np.concatenate([rng.uniform(1.30, 2.06, 38), rng.uniform(0.86, 2.35, 34)])
    for k, (a, b) in enumerate(zip(y, zz)):
        on_board = k < 38
        if a > Y1 - 0.14 or a < 14.2 or (not on_board and 14.90 < a < 16.5 and b > 1.12) or (not on_board and not sound(np.array([[a, b]]))[0]):
            continue
        w = rng.uniform(0.15, 0.27)
        P.sheet((X1 - (0.046 if on_board else 0.004) - 0.0011 * (k % 9), a, b), *face(rng.normal(0, 0.13)), w, w * rng.uniform(0.66, 0.80), curl=rng.uniform(0.5, 1.7),
                dirt=rng.uniform(0.1, 0.6), wet=0.35 * (rng.random() < 0.3), tone=rng.uniform(0.6, 1.05))
        hw.rivet(V(X1 - 0.054 - 0.0011 * (k % 9) if on_board else X1 - 0.012, a + rng.normal(0, 0.01), b + w * 0.30), (-1, 0, 0), 0.0055)
    _, north = ws.on_wall('north')
    for a, b in ((9.55, 1.42), (9.36, 1.20), (9.62, 1.05), (9.12, 1.50), (9.60, 1.78), (5.92, 1.38), (5.80, 1.62), (7.02, 1.32), (4.35, 1.52)):
        if north(np.array([[a, b]]))[0]:
            tilt = rng.normal(0, 0.15)
            w = rng.uniform(0.16, 0.26)
            P.sheet((a, Y1 - 0.004, b), (1, 0, tilt), (-tilt, 0, 1), w, w * 0.72, curl=rng.uniform(0.6, 1.8), dirt=rng.uniform(0.1, 0.6), tone=rng.uniform(0.6, 1.0))
            hw.rivet(V(a, Y1 - 0.012, b + w * 0.30), (0, -1, 0), 0.0055)
    # strewn: thick where the camera goes, thinner toward the walls, most of them trodden or wet through
    x = np.concatenate([rng.uniform(4.7, 8.9, 44), rng.uniform(X0 + 0.4, X1 - 0.4, 22), rng.normal(8.9, 0.45, 12)])
    yy = np.concatenate([rng.uniform(9.3, 15.1, 44), rng.uniform(Y0 + 0.4, Y1 - 0.4, 22), rng.normal(15.0, 0.5, 12)])
    for k, (a, b) in enumerate(zip(x, yy)):
        if a > X1 - 0.2 or b > Y1 - 0.2 or ward.hole(np.array(a), np.array(b), 1.35):
            continue
        g = rng.uniform(0, geo.TAU)
        wet = float(np.clip(ground.damp(a, b) * 1.1, 0, 1))
        w = rng.uniform(0.17, 0.29)
        P.sheet((a, b, 0), (math.cos(g), math.sin(g), 0), (-math.sin(g), math.cos(g), 0), w, w * rng.uniform(0.68, 0.78), hang=False, ground=ground,
                curl=rng.uniform(0.1, 1.3) * (1 - 0.8 * wet), wet=wet, dirt=rng.uniform(0.25, 0.95), blank=rng.random() < 0.18, tone=rng.uniform(0.55, 0.95), off=0.0008 * (k % 5))
    P.emit(root)
    hw.emit('dayroom_pins', root)
    ws.wall_drawings(root, rng, 'far', [('bike', 14.93, 1.30, 0.40), ('bike', 16.92, 1.70, 0.36), ('bike', 16.80, 1.36, 0.30), ('AGAIN', 16.93, 2.24, 0.085), ('bike', 14.30, 1.32, 0.30),
                                        ('wheel', 14.62, 0.95, 0.17), ('wheel', 16.72, 0.92, 0.15), ('NO DOWN TUBE', 12.98, 1.245, 0.045)], 'dayroom_wall_bikes')
    ws.wall_drawings(root, rng, 'north', [('bike', 8.96, 1.62, 0.34), ('bike', 9.30, 1.30, 0.30), ('AGAIN', 8.98, 1.36, 0.060), ('AGAIN', 9.00, 1.27, 0.050), ('bike', 5.70, 1.72, 0.40),
                                          ('IT WAS A PELICAN', 5.60, 1.36, 0.060), ('wheel', 9.52, 0.92, 0.15), ('wheel', 8.86, 0.98, 0.12)], 'dayroom_wall_bikes_n')
    # the count
    old, new = V(0.150, 0.130, 0.095), V(0.330, 0.310, 0.245)
    ws.tallies(root, rng, 'far', ((9.80, 10.66, 1.26, 2.30), (11.72, 13.00, 1.26, 2.20), (10.70, 11.70, 1.62, 2.12)), 'dayroom_tally', new, 0.0062)
    ws.tallies(root, rng, 'far', ((9.86, 10.70, 1.26, 1.95), (11.70, 12.98, 1.26, 1.72)), 'dayroom_tally_old', old, 0.0050, pitch=(0.138, 0.104), height=0.070)
    ws.tallies(root, rng, 'far', ((11.72, 12.60, 0.70, 1.13), (10.02, 10.62, 0.72, 1.12)), 'dayroom_tally_tile', V(0.150, 0.140, 0.110), 0.0030, pitch=(0.130, 0.094), height=0.062, fill=0.75, off=0.0052)
    # claws
    ws.claws(root, rng, 'far', ((15.45, 0.95, 0.42, 9, 0.16), (16.35, 1.02, 0.50, 7, 0.14), (12.75, 1.90, 0.55, 4, 0.18), (10.45, 1.0, 0.40, 5, 0.10), (14.35, 1.12, 0.46, 5, 0.12)), 'dayroom_claws_far',
             color=(0.165, 0.140, 0.105), width=0.0036, off=0.0052)
    ws.claws(root, rng, 'north', ((8.55, 0.92, 0.42, 9, 0.18), (9.35, 1.08, 0.46, 6, 0.14), (9.05, 2.05, 0.60, 4, 0.14), (6.05, 1.02, 0.40, 5, 0.12), (4.60, 1.95, 0.60, 4, 0.16)), 'dayroom_claws_north',
             color=(0.165, 0.140, 0.105), width=0.0036, off=0.0052)
    ws.floor_claws(root, rng, ground, ((6.30, 10.50, 38, 0.30, 7, 0.12), (5.72, 10.45, 60, 0.26, 5, 0.10), (8.10, 15.10, 40, 0.34, 8, 0.16), (4.35, 14.05, 110, 0.32, 8, 0.18),
                                       (6.15, 13.55, 20, 0.30, 6, 0.14), (8.55, 11.55, 80, 0.36, 8, 0.16), (8.75, 10.40, 88, 0.36, 6, 0.12), (4.70, 12.75, 20, 0.40, 7, 0.22), (5.55, 12.95, 40, 0.34, 6, 0.18)))


# ---------------------------------------------------------------- light

def _revolve(B, profile, at, color, squash=1.0, n=32):
    """A turned shape from (radius, height) pairs: mugs, bowls, bottles, shades."""
    th = np.linspace(0, geo.TAU, n, endpoint=False)
    s = np.array([[(at[0] + r * math.cos(a), at[1] + r * squash * math.sin(a), at[2] + z) for a in th]
                  for r, z in profile])
    B.add(s.reshape(-1, 3), geo.grid_faces(len(profile), n, True), color=color)


COLD = (0.60, 0.76, 1.0)
TUNGSTEN = (1.0, 0.66, 0.34)


def _flicker(t, kind):
    """How much of its light a bulb gives at film time t. 'fail': the one at the mirror, dying."""
    def chance(k, s):
        x = math.sin((k + s) * 91.7) * 4375.85
        return x - math.floor(x)

    if kind == 'fail':
        slow = 0.80 + 0.14 * math.sin(2.3 * t) * math.sin(5.9 * t + 1.0)
        k = int(t * 17)
        drop = 0.16 if chance(k, 3) < 0.10 else 0.55 if chance(k, 5) < 0.16 else 1.0
        return slow * drop
    return 0.95 + 0.03 * math.sin(3.1 * t + len(kind)) + 0.02 * math.sin(11.0 * t)


@mats.cached
def filament(name):
    """An old lamp seen from outside: the hot wire in the middle of dusty glass."""
    t = mats.Tree('ward_bulb_' + name)
    pos = t.attr('rest').outputs['Vector']
    face = t.n('LayerWeight', None, Blend=0.35).outputs['Facing']
    hot = t.ramp(face, 0.0, 0.55, 1.0, 0.10)
    dust = t.ramp(t.noise(pos, 90.0, 5, 0.7), 0.3, 0.7, 0.45, 1.1)
    e = t.n('Emission', None, Color=(1.0, 0.60, 0.26, 1), Strength=0.0)
    e.name = 'glow'
    gain = t.n('Value')
    gain.name = 'gain'
    gain.outputs[0].default_value = 1.0
    t.set(e, 'Strength', t.math('MULTIPLY', t.math('MULTIPLY', hot, dust), gain.outputs[0]))
    t.surface(e)
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


def _bulb(root, name, at, watts, kind='weak', hang=None, shade=None, size=0.02, glow=22.0):
    """A bare bulb in a brass holder. hang: height its flex comes down from (or None). shade: 'half' for the
    broken half of an enamel shade. Its light and glow follow _flicker (set_dayroom)."""
    lamp = geo.empty(name, root)
    lamp['kind'], lamp['power'], lamp['way'], lamp['glow'] = 'bulb', watts, kind, glow
    at = V(*at)
    B, I = Builder(), Builder()
    prof = [(0.0125, 0.050), (0.0135, 0.040), (0.020, 0.024), (0.0285, 0.004), (0.0300, -0.010), (0.0255, -0.026), (0.0145, -0.038), (0.001, -0.042)]
    _revolve(B, prof, at, (1, 1, 1), n=24)
    glass = B.object(name + '_glass', filament(name), lamp)
    glass.visible_shadow = glass.visible_diffuse = False
    _revolve(I, [(0.006, 0.112), (0.0165, 0.104), (0.0180, 0.080), (0.0165, 0.072), (0.0172, 0.048), (0.013, 0.046)], at, (0.05, 0.042, 0.028), n=20)
    if hang is not None:
        top = V(at[0] + 0.05, at[1] - 0.03, hang)
        path = catmull([top, top * 0.5 + at * 0.5 + V(0.022, 0.015, 0.0), at + V(0.002, 0.004, 0.30), at + V(0, 0, 0.108)], 70)
        s = np.linspace(0, 1, 70) * (hang - at[2]) * 150
        for k in (0, math.pi):
            twist = path + np.stack([np.cos(s + k), np.sin(s + k), 0 * s], 1) * 0.0030
            v, q, t = geo.tube(twist, 0.0031, 6, up=(0, 1, 0))
            I.add(v, q, t, color=(0.030, 0.021, 0.014))
    if shade == 'half':
        th = np.linspace(0.3, 0.3 + math.pi * 1.30, 40)
        prof = [(0.022, 0.110), (0.055, 0.098), (0.115, 0.062), (0.165, 0.030), (0.170, 0.026), (0.163, 0.024), (0.110, 0.055), (0.050, 0.090)]
        g = np.array([[(r * math.cos(a), r * math.sin(a), z + 0.010 * math.sin(a * 5) * r / 0.17) for a in th] for r, z in prof])
        g = g @ geo.rot_x(0.16).T + at
        E = Builder()
        E.add(g.reshape(-1, 3), geo.grid_faces(len(prof), 40), color=(0.120, 0.135, 0.105))
        E.object(name + '_shade', mats.rust(), lamp)
    I.object(name + '_holder', mats.iron(), lamp)
    light(name + '_light', 'POINT', tuple(at - V(0, 0, 0.012)), watts, TUNGSTEN, lamp, size=size)
    return lamp


def set_dayroom(root, t):
    ward.set_ward(root, t)
    k = min(1.0, max(0.0, (t - shots.T['spoon_slip']) / 0.3))
    slip = k * k * (3 - 2 * k)
    for ob in root.children_recursive:
        kind = ob.get('kind')
        if kind == 'loose':
            ob.location = (TABLE_X - 0.036, TABLE_Y + 0.19 + 0.06 * slip, TABLE_TOP + 0.456 - 0.19 * slip * slip)
            ob.rotation_euler = (-1.25 * slip * slip, 0.0, 0.0)
        elif kind == 'bulb':
            f = _flicker(t, ob['way'])
            for part in ob.children:
                if part.type == 'LIGHT':
                    part.data.energy = ob['power'] * f
                elif part.name.endswith('_glass'):
                    part.data.materials[0].node_tree.nodes['gain'].outputs[0].default_value = ob['glow'] * f ** 1.6


def _storm_light(root):
    """Cold light through the bars. Each beam is one hard source well outside, so the bars and the tree draw
    themselves on the floor and in the dust; the soft part is the sky the window sees."""
    beams = (('far', 9.2, (5.9, 10.35, 0.75), 3700.0), ('far', 13.6, (6.6, 13.9, 0.1), 3600.0),
             ('north', 6.4, (5.75, 14.5, 0.0), 4600.0), ('north', 8.4, (8.72, 15.55, 0.70), 4400.0))
    for k, (wall, centre, target, watts) in enumerate(beams):
        o, u, n, _, _ = ward.WALLS[wall]
        mouth = o + u * centre + V(0, 0, ward.WIN_Z + 0.02)
        way = norm(mouth - V(*target))
        light('day_moon%d' % k, 'SPOT', tuple(mouth + way * 3.2), watts, COLD, root, target=target, size=0.05, spot=math.radians(44), blend=0.25)
        soft = light('day_sky%d' % k, 'AREA', tuple(mouth + n * 0.06), 34.0, COLD, root, target=tuple(mouth + n * 1.6 - V(0, 0, 0.9)), size=0.95)
        soft.visible_glossy = soft.visible_camera = False       # the window itself is what the water shows


def build_dayroom(parent=None, seed=21):
    root = geo.empty('dayroom', parent)
    rng = np.random.default_rng(seed)
    ground = ward.floor(root, rng)
    ward.dirt(root, rng, ground)
    for wall in ward.WALLS:
        ward.dado(root, rng, wall, coarse=wall == 'south')
        ward.bricks(root, rng, wall)
        ward.upper(root, rng, wall, UPPER, res=0.0105 if wall != 'south' else 0.018)
    ruin.skin(root, rng, 'dayroom_ceiling', V(X0, 0, HEIGHT), V(0, 1, 0), V(1, 0, 0), V(0, 0, -1), (Y0, Y1), X1 - X0,
              (0.185, 0.175, 0.125), seed=235, res=0.022, under='lath', flakes=20)
    for i, spec in enumerate(ward.WINDOWS):
        ward.window(root, rng, i, *spec)
    ward.branches(root, rng, 1, 'far', 13.6)
    ward.branches(root, rng, 2, 'north', 6.4)
    ward.fallen(root, rng, ground)
    # a skin of paint as big as a bird, letting go of the wall over the corner
    F = Builder()
    o, u, n, _, _ = ward.WALLS['north']
    ward.sheet(F, rng, o, u, n, 9.30, 2.42, 0.62, 1.15, UPPER, 0.006, curl=1.5)
    ward.sheet(F, rng, o, u, n, 7.86, 1.50, 0.26, 0.52, UPPER, 0.006, curl=2.4)
    o, u, n, _, _ = ward.WALLS['far']
    ward.sheet(F, rng, o, u, n, 12.72, 2.10, 0.46, 0.62, UPPER, 0.006, curl=2.0)
    ward.sheet(F, rng, o, u, n, 16.72, 2.70, 0.40, 0.90, UPPER, 0.006, curl=1.7)
    F.object('dayroom_paint_sheets', ruin.flake(), root)
    _table(root, rng)
    _spoon_bicycle(root, rng)
    _mirror(root, rng)
    stool(root, 'pedaller')
    _wall_wheel(root, rng)
    _floor_pad(root, rng)
    _bed(root, rng)
    _wheelchair(root, rng, (7.95, 12.30), 203.0)
    _clock(root)
    _screen(root, rng)
    _furniture(root, np.random.default_rng(seed + 7), ground)
    _obsessions(root, np.random.default_rng(seed + 8), ground)
    ws.feathers(root, np.random.default_rng(seed + 9), ground)
    hw, S = Hardware(98), Builder()
    for (x, y), ang in (((6.05, 12.55), 2.2), ((6.10, 13.30), 0.6), ((5.55, 12.9), 4.4), ((5.95, 12.10), 1.1), ((6.22, 13.72), 5.2), ((7.18, 13.55), 3.0)):
        p = V(x, y, float(ground.height(np.array(x), np.array(y))) + 0.006)
        spoon(S, hw, p, p + V(0.17 * math.cos(ang), 0.17 * math.sin(ang), 0.0), (0, 0, 1))
    S.object('dayroom_droppedspoons', tarnished_silver(), root)

    _storm_light(root)
    c, n = mirror_spot()
    side = V(-n[1], n[0], 0)
    _bulb(root, 'dayroom_bulb_table', (6.45, 12.95, 1.86), 56.0, 'weak', hang=HEIGHT, shade='half')
    _bulb(root, 'dayroom_bulb_mirror', c + side * 0.60 + n * 0.42 + V(0, 0, 1.70), 34.0, 'fail', hang=HEIGHT)
    _bulb(root, 'dayroom_bulb_wheel', (X1 - 0.40, 11.50, 2.03), 48.0, 'wheel', hang=2.55)
    _bulb(root, 'dayroom_bulb_corner', (X1 - 0.38, 14.72, 1.88), 58.0, 'corner', hang=2.75)
    haze_box('dayroom_haze', (X0 + 0.02, Y0 + 0.02, 0.0), (X1 - 0.02, Y1 - 0.02, HEIGHT - 0.02), 0.011, root)
    set_dayroom(root, 0.0)
    return root
