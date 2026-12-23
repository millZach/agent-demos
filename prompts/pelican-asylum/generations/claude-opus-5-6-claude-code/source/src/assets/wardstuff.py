"""What stands and lies in the ruined day room, and what was done there: mended chairs, restraint straps, tin and
enamel, instruments, radiators, the drawings, the tallies, the claw marks. ward.py is the shell under it all;
dayroom.py says where each thing goes. Wood is built from ward.stick(), into a ward.Kit.
"""

import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import geo, mats, props, ruin, ward
from .feathers import FeatherSet, realise
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware
from .ward import DADO, UP, X0, X1, Y0, Y1, Kit, stick

CREAMY, SAGE, BROWN, BLACKISH = V(0.215, 0.200, 0.140), V(0.095, 0.120, 0.090), V(0.060, 0.032, 0.018), V(0.022, 0.018, 0.014)


# ---------------------------------------------------------------- materials

@mats.cached
def enamel():
    """White enamel on iron: chipped black, each chip with its own halo of rust; scum of whatever was in it."""
    t = mats.Tree('ward_enamel')
    m = t.math
    pos = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    c = t.noise(pos, 42.0, 5, 0.62)
    chip = t.ramp(c, 0.625, 0.632)
    halo = m('MULTIPLY', t.ramp(c, 0.560, 0.625), m('SUBTRACT', 1.0, chip))
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 13.0, 6, 0.66), 0.3, 0.7, 0.58, 1.1))
    base = t.mix(m('MULTIPLY', halo, 0.72), base, (0.085, 0.034, 0.012))
    base = t.mix(chip, base, t.mix(t.ramp(t.noise(pos, 160.0, 4), 0.4, 0.6), (0.012, 0.010, 0.009), (0.070, 0.028, 0.012)))
    scum = t.ramp(t.noise(pos, 21.0, 8, 0.72), 0.46, 0.64)
    base = t.mix(m('MULTIPLY', scum, 0.72), base, (0.036, 0.026, 0.014))
    rough = m('ADD', 0.20, m('ADD', m('MULTIPLY', scum, 0.45), m('MULTIPLY', chip, 0.45)))
    h = m('ADD', m('MULTIPLY', chip, -1.0), m('MULTIPLY', m('MULTIPLY', scum, t.noise(pos, 240.0, 3)), 0.5))
    t.surface(t.principled(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.5, Normal=t.bump(h, 0.0007, 1.0)))
    return t.m


@mats.cached
def bottle_glass():
    t = mats.Tree('ward_bottle')
    m = t.math
    pos = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    dust = t.ramp(t.noise(pos, 60.0, 7, 0.7), 0.42, 0.64)
    up = t.ramp(t.n('SeparateXYZ', None, Vector=t.n('NewGeometry').outputs['Normal']).outputs['Z'], 0.0, 0.8, 0.35, 1.0)
    dust = m('MULTIPLY', dust, up)
    clear = t.principled(Base_Color=t.vmath('MULTIPLY', col, (0.25, 0.25, 0.25)), Roughness=0.05, Specular_IOR_Level=0.6, IOR=1.5, Coat_Weight=0.5)
    tr = t.n('BsdfTransparent', None, Color=col)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.45)
    t.set(mix, '1', clear)
    t.set(mix, '2', tr)
    d = t.n('BsdfDiffuse', None, Color=(0.085, 0.075, 0.055, 1))
    out = t.n('MixShader')
    t.set(out, '0', m('MULTIPLY', dust, 0.75))
    t.t.links.new(mix.outputs[0], out.inputs[1])
    t.t.links.new(d.outputs[0], out.inputs[2])
    t.surface(out)
    return t.m


@mats.cached
def paper():
    """A sheet of old cheap paper. 'fuv' is metres on the sheet and its number, 'mask' (edge, wet, dirt)."""
    t = mats.Tree('ward_paper')
    m = t.math
    a, b, chance = ward._parts(t, 'fuv')
    edge, wet, filth = ward._parts(t, 'mask')
    own = ward._combine(t, a, b, m('MULTIPLY', chance, 71.0))
    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(t.noise(own, 9.0, 6, 0.68), 0.3, 0.7, 0.66, 1.10))
    brown = m('ADD', edge, m('MULTIPLY', m('SUBTRACT', t.noise(own, 24.0, 6, 0.7), 0.5), 0.9))
    base = t.mix(m('MULTIPLY', t.ramp(brown, 0.35, 0.95), 0.72), base, (0.115, 0.070, 0.030))
    ring = t.ramp(m('ABSOLUTE', m('SUBTRACT', t.noise(own, 7.0, 5, 0.6, 0.4), 0.55)), 0.0, 0.012, 1.0, 0.0)
    base = t.mix(m('MULTIPLY', ring, 0.55), base, (0.105, 0.062, 0.026))
    fox = m('MULTIPLY', t.ramp(t.noise(own, 130.0, 4, 0.7), 0.62, 0.70), t.ramp(t.noise(own, 11.0, 4), 0.46, 0.60))
    base = t.mix(m('MULTIPLY', fox, 0.7), base, (0.070, 0.036, 0.014))
    d = t.ramp(m('ADD', filth, m('MULTIPLY', m('SUBTRACT', t.noise(own, 17.0, 8, 0.72), 0.5), 1.3)), 0.25, 0.85)
    base = t.mix(m('MULTIPLY', d, 0.72), base, (0.034, 0.027, 0.018))
    base = t.vmath('MULTIPLY', base, t.mix(wet, (1, 1, 1), (0.42, 0.38, 0.31)))
    crease = m('ABSOLUTE', m('SUBTRACT', t.noise(own, 26.0, 3, 0.5, 0.8), 0.5))
    h = m('ADD', t.ramp(crease, 0.0, 0.03), m('MULTIPLY', t.noise(own, 420.0, 3), 0.25))
    n = t.bump(h, 0.0010, 0.7)
    p = t.principled(Base_Color=base, Roughness=t.ramp(wet, 0.0, 1.0, 0.88, 0.32, False), Specular_IOR_Level=0.35, Normal=n)
    tr = t.n('BsdfTranslucent', None, Color=base, Normal=n)
    mix = t.n('MixShader')
    t.set(mix, '0', 0.18)
    t.set(mix, '1', p)
    t.set(mix, '2', tr)
    t.surface(mix)
    return t.m


@mats.cached
def foul_pad():
    """The rocker's mat: ticking gone black where it sits, tide marks out from the middle, seams rubbed white."""
    import shots
    t = mats.Tree('ward_pad')
    m = t.math
    pos = t.n('NewGeometry').outputs['Position']
    col = t.attr('col').outputs['Color']
    a = shots.ACTORS['rocker']
    s = t.n('SeparateXYZ', None, Vector=pos)
    dx, dy = m('SUBTRACT', s.outputs['X'], a['x']), m('SUBTRACT', s.outputs['Y'], a['y'])
    r = m('SQRT', m('ADD', m('MULTIPLY', dx, dx), m('MULTIPLY', dy, dy)))
    r = m('ADD', r, m('MULTIPLY', m('SUBTRACT', t.noise(pos, 5.0, 7, 0.68), 0.5), 0.55))
    weave = m('MULTIPLY', m('SINE', m('MULTIPLY', s.outputs['X'], 1500.0)), m('SINE', m('MULTIPLY', s.outputs['Y'], 1500.0)))
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(pos, 120.0, 4, 0.65), 0.3, 0.7, 0.75, 1.15))
    base = t.mix(t.ramp(t.noise(pos, 6.5, 8, 0.72), 0.42, 0.62), base, t.vmath('MULTIPLY', base, (0.42, 0.32, 0.19)))
    base = t.mix(m('MULTIPLY', t.ramp(r, 0.10, 0.44, 1.0, 0.0), 0.90), base, (0.018, 0.013, 0.008))
    for at, w in ((0.42, 0.012), (0.50, 0.007), (0.585, 0.009)):
        base = t.mix(m('MULTIPLY', t.ramp(m('ABSOLUTE', m('SUBTRACT', r, at)), 0.0, w, 1.0, 0.0), 0.62), base, (0.050, 0.028, 0.011))
    dots = m('MULTIPLY', t.ramp(t.noise(pos, 75.0, 5, 0.72), 0.58, 0.66), t.ramp(t.noise(pos, 5.0, 4), 0.44, 0.58))
    base = t.mix(m('MULTIPLY', dots, 0.85), base, (0.009, 0.009, 0.007))
    crack = m('MULTIPLY', t.ramp(t.voronoi(t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 22.0), (0.05, 0.05, 0.05))), 17.0, 'DISTANCE_TO_EDGE'),
                                 0.0, 0.020, 1.0, 0.0), t.ramp(t.noise(pos, 2.6), 0.42, 0.55))
    base = t.mix(m('MULTIPLY', crack, 0.85), base, (0.010, 0.007, 0.004))
    n1 = t.bump(m('ADD', m('MULTIPLY', weave, 0.3), t.noise(pos, 130.0, 4)), 0.0014, 0.8)
    n2 = t.bump(m('SUBTRACT', t.noise(pos, 24.0, 5, 0.6, 0.8), m('MULTIPLY', crack, 0.5)), 0.010, 0.55, n1)
    t.surface(t.principled(Base_Color=base, Roughness=t.ramp(r, 0.12, 0.50, 0.40, 0.88), Specular_IOR_Level=0.4, Normal=n2))
    return t.m


# ---------------------------------------------------------------- placing things

def placer(at, heading=90.0, tip=0.0, roll=0.0):
    """Local points (facing +y) tipped back `tip` and rolled `roll` radians, then stood at `at`."""
    R = geo.rot_z(math.radians(heading - 90.0)) @ geo.rot_x(tip) @ geo.rot_y(roll)
    at = np.asarray(at if len(at) == 3 else (*at, 0.0), float)
    return lambda v: np.asarray(v, float) @ R.T + at


def turned(B, profile, at=(0, 0, 0), color=(0.5, 0.5, 0.5), n=36, dent=0.0, seed=0, xf=None, wobble=0.0):
    """Revolve (radius, height) pairs; dent knocks it out of round."""
    th = np.linspace(0, geo.TAU, n, endpoint=False)
    prof = np.asarray(profile, float)
    r = prof[:, :1] * (1 + dent * (ward.noise(np.stack([np.cos(th) * 1.3 + seed, np.sin(th) * 1.3], 1), 1.0, seed) - 0.5) * 2)
    z = prof[:, 1:] + wobble * prof[:, :1] * np.sin(th * 2 + seed)
    v = np.stack([r * np.cos(th), r * np.sin(th), z * np.ones(n)], axis=-1).reshape(-1, 3) + np.asarray(at, float)
    B.add(v if xf is None else xf(v), geo.grid_faces(len(prof), n, True), color=color)


def rope(B, path, r=0.006, color=(0.115, 0.082, 0.045)):
    """Three strands laid round one another along a path."""
    path = np.asarray(path, float)
    length = geo.arclen(path)[-1]
    n = max(16, int(length / (r * 0.8)))
    path = catmull(path, min(n, 700))
    T, N, S = geo.frames(path, (0.3, 0.2, 0.9))
    a = geo.arclen(path) / (r * 1.6)
    for k in range(3):
        c, s = np.cos(a + k * geo.TAU / 3)[:, None], np.sin(a + k * geo.TAU / 3)[:, None]
        v, q, t = geo.tube(path + (N * c + S * s) * r * 0.52, r * 0.58, 7)
        B.add(v, q, t, color=np.asarray(color) * (0.6 + 0.8 * ward.noise(v, 60.0, k))[:, None])


def lash(B, rng, xf, p, axis, radius, turns=6, r=0.0045, wire=False, tail=True):
    """A joint bound up: wire or cord wound round something of `radius` at p along `axis`."""
    axis = norm(np.asarray(axis, float))
    u = norm(np.cross(axis, (0.31, 0.77, 0.55)))
    w = np.cross(axis, u)
    th = np.linspace(0, geo.TAU * turns, int(turns * 22))
    path = np.asarray(p, float) + (u * np.cos(th)[:, None] + w * np.sin(th)[:, None]) * (radius + r) \
        + axis * ((th / geo.TAU - turns / 2) * r * 1.9 + rng.normal(0, r * 0.35) * np.sin(th * 0.7))[:, None]
    if tail:
        end = path[-1]
        path = np.vstack([path, catmull([end, end + u * 0.03 - UP * 0.02, end + u * 0.045 - UP * rng.uniform(0.05, 0.12)], 12)[1:]])
    path = xf(path)
    if wire:
        v, q, t = geo.tube(path, r, 6)
        B.add(v, q, t, color=(0.050, 0.030, 0.020))
    else:
        rope(B, path[::2], r)


def hang_strap(hw, rng, xf, p, out, length, width=0.032, buckle=True):
    """A restraint strap: round the member at p, then hanging, stiff with age, its end curling."""
    out = norm(np.asarray(out, float))
    side = np.cross(out, UP)
    p = np.asarray(p, float)
    k = rng.uniform(-0.05, 0.05)
    pts = [p - out * 0.045 + UP * 0.018, p + UP * 0.026, p + out * 0.034 + UP * 0.008, p + out * 0.042 - UP * length * 0.35 + side * k * 0.4,
           p + out * 0.034 - UP * length * 0.75 + side * k, p + out * (0.034 + rng.uniform(0.02, 0.07)) - UP * length + side * k * 1.4]
    path = catmull(pts, max(24, int(length / 0.008)))
    T = norm(np.gradient(path, axis=0))
    normal = np.cross(np.tile(side, (len(path), 1)), T)
    normal = normal * np.sign(normal[len(path) // 2] @ out)
    o = xf(np.zeros((1, 3)))
    P, Nn = xf(path), xf(normal) - o
    hw.strap(P, Nn, width=width, thick=0.0045, color=LEATHER * rng.uniform(0.7, 1.5), holes=5)
    if buckle:
        i = int(len(path) * 0.55)
        hw.buckle(P[i], P[i + 1] - P[i - 1], Nn[i], width=width, length=width)


# ---------------------------------------------------------------- chairs and tables

def chair(K, B, hw, rng, at, heading, paint, tip=0.0, roll=0.0, lost=(), straps=0, mended=True, dirt=0.45):
    """A slat-backed ward chair. lost: any of 'slat', 'top', 'rail', 'plank', 'leg'."""
    xf = placer(at, heading, tip, roll)
    s = lambda pts, w, h, up=(0, 0, 1), **k: stick(K, rng, pts, w, h, up=up, color=paint * rng.uniform(0.85, 1.1), xf=xf, dirt=dirt, **k)
    for i, x in enumerate((-0.18, 0.18)):
        if not ('leg' in lost and i == 1):
            s([(x, 0.172, 0.0), (x * 0.955, 0.160, 0.45)], 0.034, 0.034, up=(0, 1, 0), taper=(0.78, 1.0), radius=0.22)
        else:
            s([(x * 0.96, 0.163, 0.27), (x * 0.955, 0.160, 0.45)], 0.034, 0.034, up=(0, 1, 0), taper=(0.3, 1.0), radius=0.22, rough=0.004)
        s([(x, -0.205, 0.0), (x * 0.955, -0.172, 0.45), (x * 0.92, -0.182, 0.68), (x * 0.90, -0.228, 0.945)], 0.034, 0.030, up=(0, 1, 0), radius=0.25, grease=0.25)
        if not ('rail' in lost and i == 0):
            s([(x * 0.97, -0.185, 0.175), (x * 0.97, 0.165, 0.175)], 0.020, 0.020, radius=0.45)
        s([(x * 0.955, -0.165, 0.424), (x * 0.955, 0.155, 0.424)], 0.022, 0.050)
    for y, z in ((-0.185, 0.225), (0.165, 0.265), (0.158, 0.424), (-0.168, 0.424)):
        s([(-0.172, y, z), (0.172, y, z)], 0.020, 0.020 if z < 0.4 else 0.050, up=(0, 0, 1) if z < 0.4 else (0, 0, 1), radius=0.4 if z < 0.4 else 0.16)
    for k, x in enumerate((-0.142, 0.0, 0.142)):
        if 'plank' in lost and k == 2:
            continue
        d = rng.normal(0, 0.004)
        s([(x, -0.205, 0.464 + d), (x * 1.02, 0.0, 0.4615), (x * 1.04, 0.205, 0.464 - d)], 0.138, 0.024, cup=0.0035, mid=5, grease=0.55)
    for k, (z, h, y) in enumerate(((0.665, 0.070, -0.186), (0.775, 0.062, -0.203), (0.885, 0.088, -0.222))):
        if ('slat' in lost and k == 1) or ('top' in lost and k == 2):
            stub = rng.uniform(0.05, 0.11)
            s([(-0.165, y, z), (-0.165 + stub, y - 0.012, z - 0.004)], h, 0.013, up=(0, 1, 0), taper=(1, 0.95, 0.35), rough=0.003)
            continue
        s([(-0.166, y, z), (0.0, y - 0.024, z + 0.002), (0.166, y, z)], h, 0.013, up=(0, 1, 0), grease=0.35)
    if mended:
        for _ in range(rng.integers(1, 3)):
            x, y, z = ((0.172, 0.163, 0.40), (-0.172, 0.163, 0.26), (0.170, -0.180, 0.62), (-0.172, -0.178, 0.43))[rng.integers(4)]
            lash(B, rng, xf, (x, y, z), (0, 0, 1), 0.021, turns=int(rng.integers(4, 9)), wire=rng.random() < 0.5, r=0.0024 if rng.random() < 0.4 else 0.0042)
    for k in range(straps):
        x = (-0.168, 0.168)[k % 2]
        hang_strap(hw, rng, xf, (x, -0.195, 0.72) if k < 2 else (x, 0.10, 0.44), (math.copysign(1, x), 0, 0), rng.uniform(0.22, 0.42))


def restraint_chair(K, B, hw, rng, at, heading, paint, roll=0.0):
    """Heavy, bolted together, arms and a box for the feet: straps at the wrists, the chest and the ankles."""
    xf = placer(at, heading, 0.0, roll)
    s = lambda pts, w, h, up=(0, 0, 1), **k: stick(K, rng, pts, w, h, up=up, color=paint * rng.uniform(0.85, 1.1), xf=xf, dirt=0.5, **k)
    for x in (-0.235, 0.235):
        s([(x, 0.225, 0.0), (x, 0.225, 0.665)], 0.052, 0.052, up=(0, 1, 0), radius=0.14, mid=4)
        s([(x, -0.215, 0.0), (x, -0.210, 0.50), (x, -0.290, 1.06)], 0.052, 0.048, up=(0, 1, 0), radius=0.14, mid=4)
        s([(x * 1.03, -0.245, 0.682), (x * 1.03, 0.285, 0.690)], 0.092, 0.028, cup=0.002, mid=5, grease=0.85)
        s([(x, -0.20, 0.405), (x, 0.21, 0.405)], 0.030, 0.085)
        s([(x, -0.20, 0.12), (x, 0.21, 0.12)], 0.028, 0.050)
        for y, z in ((0.225, 0.405), (0.225, 0.12), (-0.212, 0.405), (0.225, 0.62)):
            hw.rivet(xf(np.array([(x * 1.12, y, z)]))[0], xf(np.array([(math.copysign(1, x), 0, 0)]))[0] - xf(np.zeros((1, 3)))[0], 0.010)
    for y in (-0.205, 0.215):
        s([(-0.22, y, 0.405), (0.22, y, 0.405)], 0.028, 0.085)
    s([(-0.22, 0.215, 0.12), (0.22, 0.215, 0.12)], 0.028, 0.050)
    for k in range(4):
        x = -0.165 + 0.110 * k
        s([(x, -0.20, 0.462), (x, 0.0, 0.457), (x, 0.245, 0.462)], 0.106, 0.028, cup=0.003, mid=5, grease=0.75)
    for k in range(3):
        x = -0.135 + 0.135 * k
        s([(x, -0.196, 0.50), (x, -0.238, 0.78), (x + rng.normal(0, 0.004), -0.282, 1.085 - 0.03 * (k == 0))], 0.126, 0.020, up=(0, 1, 0), cup=0.002, mid=5, grease=0.6)
    for z, y in ((0.60, -0.232), (0.97, -0.288)):
        s([(-0.23, y, z), (0.23, y, z)], 0.060, 0.022, up=(0, 1, 0))
    for x in (-0.242, 0.242):
        hang_strap(hw, rng, xf, (x, 0.165, 0.702), (math.copysign(1, x), 0, 0), rng.uniform(0.26, 0.36), width=0.046)
        hang_strap(hw, rng, xf, (x, -0.02, 0.702), (math.copysign(1, x), 0, 0), rng.uniform(0.18, 0.26), width=0.040, buckle=False)
    hang_strap(hw, rng, xf, (0.20, -0.255, 0.86), (0.35, 1, 0), 0.46, width=0.050)
    hang_strap(hw, rng, xf, (-0.10, 0.235, 0.135), (0, 1, 0), 0.10, width=0.040, buckle=False)
    # the chest strap still done up across it, sagging
    u = np.linspace(-1, 1, 60)
    path = np.stack([0.235 * u, -0.225 + 0.20 * (1 - u ** 2) ** 0.6, 0.765 - 0.055 * (1 - u ** 2)], 1)
    nn = np.stack([u * 0.6, np.full(60, 1.0), 0 * u], 1)
    o = xf(np.zeros((1, 3)))
    hw.strap(xf(path), xf(nn) - o, width=0.050, thick=0.005, color=LEATHER * 1.2)
    hw.buckle(xf(path)[36], xf(path)[37] - xf(path)[35], (xf(nn) - o)[36], width=0.050, length=0.042)


def table(K, rng, at, size, top, paint, lost=None, legs=0.055, warp=0.006, turned_legs=False, apron=0.095):
    """Boards across a frame on four legs. lost: which board is missing."""
    (x, y), (w, d) = at, size
    count = max(3, int(round(w / 0.155)))
    pitch = w / count
    for k in range(count):
        a = x - w / 2 + (k + 0.5) * pitch
        if k == lost:
            continue
        z = [top - 0.018 + rng.normal(0, 0.0012) for _ in range(3)]
        e = rng.uniform(-0.012, 0.012, 2)
        stick(K, rng, [(a, y - d / 2 + e[0], z[0]), (a, y, z[1] - 0.001), (a, y + d / 2 + e[1], z[2])], pitch - rng.uniform(0.002, 0.006), 0.034,
              color=paint * rng.uniform(0.75, 1.2), cup=rng.uniform(0.0005, warp * 0.5), mid=7, dirt=0.50, grease=0.45, rough=0.0016)
    for ya in (y - d / 2 + 0.055, y + d / 2 - 0.055):
        stick(K, rng, [(x - w / 2 + 0.05, ya, top - 0.036 - apron / 2), (x + w / 2 - 0.05, ya, top - 0.036 - apron / 2)], 0.022, apron, color=paint * 0.8, dirt=0.6)
    for xa in (x - w / 2 + 0.055, x + w / 2 - 0.055):
        stick(K, rng, [(xa, y - d / 2 + 0.05, top - 0.036 - apron / 2), (xa, y + d / 2 - 0.05, top - 0.036 - apron / 2)], 0.022, apron, color=paint * 0.8, dirt=0.6)
        for ya in (y - d / 2 + 0.055, y + d / 2 - 0.055):
            lean = rng.normal(0, 0.006, 2)
            stick(K, rng, [(xa + lean[0], ya + lean[1], -0.004), (xa, ya, top - 0.036)], legs, legs, up=(0, 1, 0), color=paint * 0.8, dirt=0.75,
                  taper=(0.62, 0.9, 0.62, 1.05, 0.85, 1.1, 1.0, 1.0) if turned_legs else (0.72, 1.0), radius=0.46 if turned_legs else 0.14, mid=2)


# ---------------------------------------------------------------- tin, enamel, food, medicine

def plate(E, F, rng, at, radius=0.105, food=True, tone=(0.40, 0.40, 0.35), xf=None):
    """A tin plate with what was left on it years ago."""
    x, y, z = at
    seed = int(rng.integers(1, 900))
    r = radius
    turned(E, [(0.002, 0.004), (r * 0.62, 0.0), (r * 0.70, 0.004), (r * 0.92, 0.017), (r, 0.0185), (r * 0.99, 0.021), (r * 0.90, 0.0195), (r * 0.68, 0.007), (r * 0.60, 0.0035), (0.002, 0.0065)],
           at, np.asarray(tone) * rng.uniform(0.7, 1.1), dent=0.03, seed=seed, wobble=0.012)
    if food:
        n = 34
        a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij')
        rr = np.hypot(a, b)
        p = np.stack([a, b], -1)
        h = (ward.fbm(p + seed, 2.4, 4, seed) - 0.30 - 0.42 * rr ** 2) * 0.052 + (ward.fbm(p + seed, 15.0, 3, seed) - 0.5) * 0.009
        P = np.stack([x + a * r * 0.72, y + b * r * 0.72, z + 0.0045 + h], -1)
        keep = (h[:-1, :-1] > -0.004) & (rr[:-1, :-1] < 0.95)
        tones = V(0.060, 0.040, 0.020) * (1 - smoothstep(0.45, 0.62, ward.fbm(p + seed, 4.0, 4, seed + 3)))[..., None] \
            + V(0.105, 0.115, 0.085) * smoothstep(0.45, 0.62, ward.fbm(p + seed, 4.0, 4, seed + 3))[..., None]
        F.add(P.reshape(-1, 3), geo.grid_faces(n, n)[keep.ravel()], color=tones.reshape(-1, 3))


def mug(E, rng, at, turn=0.0, tone=(0.46, 0.45, 0.38), over=False):
    xf = placer((at[0], at[1], at[2] + (0.043 if over else 0.0)), math.degrees(turn), math.pi / 2 * 0.98 if over else 0.0)
    seed = int(rng.integers(1, 900))
    turned(E, [(0.002, 0.003), (0.037, 0.0), (0.0400, 0.006), (0.0420, 0.084), (0.0440, 0.087), (0.0420, 0.089), (0.0395, 0.084), (0.0360, 0.010), (0.002, 0.008)],
           (0, 0, 0), np.asarray(tone) * rng.uniform(0.75, 1.1), dent=0.035, seed=seed, xf=xf)
    a = np.linspace(-1.35, 1.35, 16)
    v, q, t = geo.tube(np.stack([0.040 + 0.028 * np.cos(a), 0 * a, 0.045 + 0.030 * np.sin(a)], 1), 0.0050, 8, up=(0, 1, 0))
    E.add(xf(v), q, t, color=np.asarray(tone) * 0.8)


def bowl(E, F, rng, at, tone=(0.44, 0.44, 0.38), food=False):
    turned(E, [(0.002, 0.005), (0.040, 0.0), (0.046, 0.004), (0.077, 0.044), (0.086, 0.050), (0.0865, 0.0525), (0.080, 0.050), (0.071, 0.040), (0.040, 0.009), (0.002, 0.010)],
           at, np.asarray(tone) * rng.uniform(0.7, 1.1), dent=0.03, seed=int(rng.integers(1, 900)))
    if food:
        turned(F, [(0.070, 0.036), (0.060, 0.031), (0.035, 0.026), (0.001, 0.029)], at, (0.048, 0.034, 0.018), dent=0.08, wobble=0.05)


def bottle(G, L, rng, at, color, height=0.19, radius=0.030, label=True, broken=False, lying=False):
    xf = placer((at[0], at[1], at[2] + (radius if lying else 0)), rng.uniform(0, 360), math.pi / 2 if lying else 0.0)
    r, h = radius, height
    prof = [(0.002, 0.004), (r * 0.9, 0.0), (r, 0.005), (r, h * 0.60), (r * 0.94, h * 0.68), (r * 0.42, h * 0.80), (r * 0.38, h * 0.92), (r * 0.52, h * 0.93), (r * 0.52, h), (r * 0.30, h)]
    if broken:
        prof = prof[:4]
    turned(G, prof, (0, 0, 0), color, n=28, xf=xf, wobble=0.55 if broken else 0.0)
    if label:
        a = np.linspace(-0.9, 1.0, 18)
        z = np.linspace(h * 0.16, h * 0.50, 8)
        A, Z = np.meshgrid(a, z, indexing='ij')
        P = np.stack([(r + 0.0007) * np.cos(A), (r + 0.0007) * np.sin(A), Z], -1).reshape(-1, 3)
        e = np.maximum(np.abs(A) / 0.95, np.abs(Z - h * 0.33) / (h * 0.17)) ** 6
        L.add(xf(P), geo.grid_faces(18, 8), color=(0.27, 0.235, 0.155), fuv=np.stack([A * r, Z, 0 * A + rng.random()], -1).reshape(-1, 3),
              mask=np.stack([e, 0 * e, 0 * e + 0.45], -1).reshape(-1, 3))


def tray(B, rng, at, size, color=(0.16, 0.165, 0.145), turn=0.0, tip=0.0):
    """A dented enamel tray with a rolled rim."""
    xf = placer(at, 90 + math.degrees(turn), tip)
    w, d = size
    nx, ny = 40, 30
    a, b = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing='ij')
    sq = lambda t: np.sign(t) * np.abs(t) ** 0.9
    e = np.maximum(np.abs(a), np.abs(b))
    r = (np.abs(a) ** 8 + np.abs(b) ** 8) ** (1 / 8)
    k = np.where(e > 0, e / np.maximum(r, 1e-6), 1)
    z = 0.020 * smoothstep(0.86, 1.0, e) + (ward.noise(np.stack([a * 1.5, b * 1.5], -1), 1.0, int(rng.integers(99))) - 0.5) * 0.006
    P = np.stack([sq(a) * k * w / 2, sq(b) * k * d / 2, z + 0.003], -1)
    B.add(xf(P.reshape(-1, 3)), geo.grid_faces(nx, ny), color=color)
    rim = np.concatenate([P[:, 0], P[-1, 1:], P[-2::-1, -1], P[0, -2:0:-1]])
    v, q, t = geo.tube(np.vstack([rim, rim[:2]]), 0.0038, 7, caps=False)
    B.add(xf(v), q, t, color=color)


def instruments(I, rng, at, count=9, spread=(0.13, 0.08)):
    """Forceps, scissors, probes, a gag and a syringe, dropped in a dish."""
    for k in range(count):
        a = rng.uniform(-0.5, 0.5) + (math.pi if rng.random() < 0.5 else 0)
        xf = placer((at[0] + rng.uniform(-1, 1) * spread[0], at[1] + rng.uniform(-1, 1) * spread[1], at[2] + 0.003 + 0.0035 * (k % 4)), math.degrees(a), 0.0)
        kind = k % 4
        tone = (0.30, 0.29, 0.26)

        def rod(pts, r):
            v, q, t = geo.tube(catmull(pts, 24), r, 8)
            I.add(xf(v), q, t, color=tone)

        L = rng.uniform(0.12, 0.17)
        if kind in (0, 1):                                       # two arms crossing, ring handles
            for s in (-1, 1):
                rod([(s * 0.016, -L * 0.42, 0), (s * 0.010, -L * 0.15, 0.001), (-s * 0.004, L * 0.12, 0.002 * s), (-s * 0.002, L * 0.52, 0)], np.linspace(0.0026, 0.0014, 24))
                th = np.linspace(0, geo.TAU, 20)
                rod(np.stack([s * 0.018 + 0.011 * np.cos(th), -L * 0.42 - 0.012 + 0.013 * np.sin(th), 0 * th], 1), 0.0019)
        elif kind == 2:                                          # a probe with a hooked end
            rod([(0, -L * 0.6, 0), (0, 0, 0), (0, L * 0.45, 0), (0.007, L * 0.54, 0.004), (0.013, L * 0.50, 0.007)], 0.0016)
        else:                                                    # syringe
            turned(I, [(0.001, 0), (0.0075, 0.0), (0.0075, 0.075), (0.002, 0.080), (0.0009, 0.135)], (0, 0, 0), (0.34, 0.33, 0.28), n=14,
                   xf=lambda v: xf(v @ geo.rot_x(-math.pi / 2).T + (0, -0.05, 0.008)))
            rod([(0, -0.085, 0.008), (0, -0.05, 0.008)], 0.0022)


def radiator(B, rng, at, yaw=0.0, sections=9, height=0.70, tip=0.0, roll=0.0, color=(0.150, 0.140, 0.100)):
    """Cast iron, three tubes to a section, running along local +y from `at`; its feet at z = 0."""
    R = geo.rot_z(yaw) @ geo.rot_y(tip) @ geo.rot_x(roll)
    at = np.asarray(at, float)
    put = lambda v, q, t=None: B.add(v @ R.T + at, q, t, color=np.asarray(color) * (0.65 + 0.6 * ward.noise(v, 14.0, 3))[:, None])
    pitch = 0.060
    for k in range(sections):
        y = k * pitch
        for dx in (-0.056, 0.0, 0.056):
            path = catmull([(dx, y, 0.115), (dx * 1.05, y, 0.20), (dx, y, height * 0.55), (dx * 1.05, y, height - 0.13), (dx, y, height - 0.045)], 26)
            r = 0.0185 + 0.0022 * np.sin(np.linspace(0, math.pi * 3, 26)) ** 2
            put(*geo.tube(path, r, 12))
        for z, rz in ((0.125, 0.034), (height - 0.050, 0.040)):
            put(*geo.ellipsoid((0, y, z), (0.082, 0.0275, rz), nu=12, nv=20))
        for z in (0.30, 0.45):
            put(*geo.tube(np.array([(-0.056, y, z), (0.056, y, z)]), 0.008, 8))
        put(*geo.tube(np.array([(0, y - 0.030, height * 0.92 - 0.02), (0, y - 0.026, height * 0.92 - 0.02)]), 0.022, 12))
    end = (sections - 1) * pitch
    for z in (0.125, height - 0.055):
        put(*geo.tube(np.array([(0, -0.05, z), (0, end + 0.05, z)]), 0.016, 10))
    for y in (0.02, end - 0.02):
        for dx in (-0.055, 0.055):
            put(*geo.tube(np.array([(dx, y, 0.12), (dx * 1.25, y, 0.03), (dx * 1.35, y, 0.0)]), (0.015, 0.012, 0.017), 10))
    # valve and the pipe it was fed by
    put(*geo.tube(catmull([(0, end + 0.04, 0.125), (0, end + 0.10, 0.125), (0, end + 0.125, 0.10), (0, end + 0.13, -0.05)], 20), 0.0125, 10))
    put(*geo.tube(np.array([(0, end + 0.095, 0.125), (0, end + 0.095, 0.185)]), 0.010, 10))
    put(*geo.ellipsoid((0, end + 0.095, 0.195), (0.027, 0.027, 0.012), nu=8, nv=14))


# ---------------------------------------------------------------- paper and what is on it

def scrawl(K, strokes, surface, rng, width=0.0032, color=(0.012, 0.010, 0.009), keep=None):
    """Ink or charcoal lines on any surface, all in one mesh. keep(uv) -> bool drops what is off the edge."""
    for st in strokes:
        st = np.asarray(st, float)
        seg = np.linalg.norm(np.diff(st, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        if s[-1] < 0.004:
            continue
        n = max(int(s[-1] / 0.007), 4)
        q = np.linspace(0, s[-1], n)
        uv = np.stack([np.interp(q, s, st[:, 0]), np.interp(q, s, st[:, 1])], 1)
        uv = uv + (ward.noise(uv, 45.0, 81)[:, None] - 0.5) * 0.005
        t = norm(np.gradient(uv, axis=0))
        side = np.stack([-t[:, 1], t[:, 0]], 1)
        w = width * rng.uniform(0.7, 1.3) * (0.45 + 1.0 * ward.noise(uv + rng.random(), 32.0, 83)) * np.clip(np.minimum(q, s[-1] - q) / 0.012, 0.3, 1.0)
        rows = [surface(uv + side * (w * k)[:, None]) for k in (-0.5, 0.5)]
        faces = geo.grid_faces(n, 2)
        if keep is not None:
            ok = keep(uv)
            faces = faces[ok[:-1] & ok[1:]]
        if len(faces):
            K.add(np.stack(rows, 1).reshape(-1, 3), faces, color=color)


def madness(rng, w, h):
    """What is drawn on one sheet w by h: a wrong bicycle, over and over, or something worse."""
    kind = rng.random()
    s = lambda k: rng.uniform(-k, k)
    out = []
    flaws = ('no_down_tube', 'through', 'odd')
    if kind < 0.60:
        out += props.bicycle(w * (0.20 + s(0.05)), h * (0.42 + s(0.06)), w * rng.uniform(0.48, 0.58), rng, flaws[rng.integers(3)])
        if rng.random() < 0.45:                                  # gone over again, harder, a little off
            out += props.bicycle(w * (0.21 + s(0.05)), h * (0.42 + s(0.06)), w * rng.uniform(0.46, 0.58), rng, flaws[rng.integers(3)])
    elif kind < 0.78:                                            # wheels, only wheels
        for _ in range(rng.integers(3, 7)):
            r = h * rng.uniform(0.12, 0.30)
            cx, cy = w * rng.uniform(0.25, 0.75), h * rng.uniform(0.3, 0.7)
            for _ in range(rng.integers(1, 5)):
                out.append(props.circle(cx, cy, r * rng.uniform(0.92, 1.05), rng, wob=0.08))
            for a in rng.uniform(0, 6.28, 7):
                out.append(np.array([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))]))
    elif kind < 0.90:                                            # four small ones, each worse
        for i in range(4):
            out += props.bicycle(w * (0.08 + 0.46 * (i % 2)), h * (0.24 + 0.44 * (i // 2)), w * 0.26, rng, flaws[i % 3])
    else:                                                        # scrubbed out until the paper tore
        t = np.linspace(0, 1, 90)
        out.append(np.stack([w * (0.5 + 0.38 * np.sin(t * 61) * (0.6 + 0.4 * rng.random(90))), h * (0.12 + 0.76 * t)], 1))
        out += props.bicycle(w * 0.2, h * 0.45, w * 0.55, rng, 'through')
    if rng.random() < 0.30:
        out += [np.array([(w * (0.10 + s(0.05)), h * (0.12 + s(0.05))), (w * (0.90 + s(0.05)), h * (0.88 + s(0.05)))]),
                np.array([(w * (0.10 + s(0.05)), h * (0.88 + s(0.05))), (w * (0.88 + s(0.05)), h * (0.10 + s(0.05)))])]
    if rng.random() < 0.30:
        out += props.letters(('AGAIN', 'NO', 'WRONG', 'AGAIN AGAIN', 'WHERE IS IT')[rng.integers(5)], w * 0.10, h * 0.06, h * rng.uniform(0.09, 0.14), rng, clear=True)
    return out


class Papers:
    """All the sheets of the room in one mesh, all their ink in another."""

    def __init__(self, rng):
        self.rng, self.K, self.ink = rng, Kit(), Kit()

    def sheet(self, centre, right, up, w=0.25, h=0.18, hang=True, ground=None, curl=1.0, wet=0.0, dirt=0.3, blank=False, tone=1.0, off=0.004):
        """`right` and `up` lie in its face, their cross is where it looks. hang: pinned at the top, the rest coming
        away. ground: lying, bent to what it lies on."""
        rng = self.rng
        right, up = norm(np.asarray(right, float)), norm(np.asarray(up, float))
        face = norm(np.cross(right, up))
        c = np.asarray(centre, float)
        seed = int(rng.integers(1, 9999))
        corner = rng.uniform(0, 1, 4) ** 2.2 * 0.055 * curl
        roll = rng.uniform(0.0, 0.030) * curl
        ph = rng.uniform(0, 6, 3)
        tear = None
        if rng.random() < 0.45:
            a = rng.uniform(0, geo.TAU)
            tear = (V(math.cos(a), math.sin(a)), 0.5 * (abs(math.cos(a)) * w + abs(math.sin(a)) * h) * rng.uniform(0.55, 0.95))

        def lift(u, v):                                          # u, v from the middle, -1..1 at the edges
            z = 0.0022 * np.sin(u * 4 + ph[0]) + 0.0018 * np.sin(v * 5 + ph[1] + u * 2) + 0.004 * (ward.noise(np.stack([u, v], -1), 1.7, seed) - 0.4) * curl
            for k, (su, sv) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
                d = np.clip((su * u + sv * v) / 2, 0, 1)
                z = z + corner[k] * (0.25 if hang and sv > 0 else 1.0) * smoothstep(0.35, 1.0, d) ** 1.4
            if hang:
                z = z + roll * np.clip((0.7 - v) / 1.7, 0, 1) ** 2
            return np.maximum(z, 0.0003)

        def surface(uv, extra=0.0006):
            u, v = uv[..., 0] - w / 2, uv[..., 1] - h / 2
            z = lift(u / w * 2, v / h * 2)
            p = c + right * u[..., None] + up * v[..., None]
            if ground is not None:
                p[..., 2] = ground.height(p[..., 0], p[..., 1]) + 0.0012 + off + z * (1 - 0.85 * wet) + extra
                return p
            return p + face * (z + off + extra)[..., None]

        n1, n2 = 22, 17
        U, Vv = np.meshgrid(np.linspace(0, w, n1), np.linspace(0, h, n2), indexing='ij')
        rag = lambda a, b: (ward.noise(np.stack([a * 60, b * 60], -1), 1.0, seed) - 0.5) * 0.005
        U = U + rag(U, Vv) * (np.abs(U / w - 0.5) > 0.49)
        Vv = Vv + rag(Vv + 3, U) * (np.abs(Vv / h - 0.5) > 0.49)
        uv = np.stack([U, Vv], -1)

        def torn(q):
            if tear is None:
                return np.zeros(q.shape[:-1], bool)
            d = (q - (w / 2, h / 2)) @ tear[0]
            return d + (ward.noise(q, 60.0, seed) - 0.5) * 0.016 > tear[1]

        P = surface(uv, 0.0)
        mid = (uv[:-1, :-1] + uv[1:, 1:]) / 2
        faces = geo.grid_faces(n1, n2)[~torn(mid).ravel()]
        e = np.maximum(np.abs(U / w - 0.5), np.abs(Vv / h - 0.5)) * 2
        mask = np.stack([smoothstep(0.62, 1.05, e), np.full(e.shape, wet), np.full(e.shape, dirt)], -1)
        luck = rng.random()
        self.K.add(P.reshape(-1, 3), faces, color=V(0.385, 0.345, 0.245) * rng.uniform(0.62, 1.05) * tone,
                   fuv=np.stack([U, Vv, 0 * U + luck], -1).reshape(-1, 3), mask=mask.reshape(-1, 3))
        if not blank:
            inside = lambda q: (q[:, 0] > 0.003) & (q[:, 0] < w - 0.003) & (q[:, 1] > 0.003) & (q[:, 1] < h - 0.003) & ~torn(q)
            tone = V(0.011, 0.009, 0.008) if rng.random() < 0.8 else V(0.045, 0.010, 0.007)
            scrawl(self.ink, madness(rng, w, h), surface, rng, width=rng.uniform(0.0020, 0.0036), color=tone, keep=inside)

    def emit(self, root):
        self.K.object('dayroom_papers', paper(), root)
        if self.ink.n:
            self.ink.object('dayroom_ink', mats.vcol('ink', 0.75, 300.0, 0.0008), root)


# ---------------------------------------------------------------- what was done to the walls and the floor

def on_wall(wall, off=0.0035):
    """(surface for props.scratch / scrawl, a test for where there is still something to write on)."""
    o, u, n, _, _ = ward.WALLS[wall]

    def surface(uv):
        p = o + u * uv[..., :1] + UP * uv[..., 1:] + n * off
        return p, np.broadcast_to(n, p.shape)

    def sound(uv):
        U, Z = uv[..., 0], uv[..., 1]
        ok = np.where(Z < DADO + 0.03, ward._lost(wall, U, Z) < -0.03, ward._peel(wall, U, Z) < 0.075)
        return ok & ~ward._near_window(wall, U, Z, 0.07)
    return surface, sound


def _cut(strokes, sound):
    """Strokes broken wherever the surface under them has gone."""
    out, all_ = [], []
    for st in strokes:
        st = np.asarray(st, float)
        n = max(3, int(np.linalg.norm(np.diff(st, axis=0), axis=1).sum() / 0.012))
        all_.append(catmull(st, n) if len(st) == 2 else st)
    if not all_:
        return out
    good = np.split(sound(np.concatenate(all_)), np.cumsum([len(q) for q in all_])[:-1])
    for q, ok in zip(all_, good):
        if ok.all():
            out.append(q)
            continue
        run = []
        for p, k in zip(q, ok):
            if k:
                run.append(p)
            else:
                if len(run) > 2:
                    out.append(np.array(run))
                run = []
        if len(run) > 2:
            out.append(np.array(run))
    return out


def tallies(root, rng, wall, boxes, name, color, width, pitch=(0.150, 0.118), height=0.082, fill=0.92, off=0.0035):
    """Fives, in rows that started straight."""
    surface, sound = on_wall(wall, off)
    strokes = []
    for u0, u1, z0, z1 in boxes:
        for r, z in enumerate(np.arange(z1 - height, z0, -pitch[1])):
            u = u0 + rng.uniform(0, 0.03)
            slope = rng.normal(0, 0.012)
            while u < u1 - 0.10:
                if rng.random() < fill:
                    zz = z + slope * (u - u0) + rng.normal(0, 0.005)
                    hh, gap, lean = height * rng.uniform(0.8, 1.15), rng.uniform(0.017, 0.026), rng.normal(0, 0.006)
                    k = 5 if rng.random() < 0.95 else rng.integers(2, 5)
                    for i in range(min(k, 4)):
                        x = u + i * gap + rng.normal(0, 0.002)
                        strokes.append(np.array([(x, zz + rng.normal(0, 0.004)), (x + lean + rng.normal(0, 0.003), zz + hh + rng.normal(0, 0.005))]))
                    if k == 5:
                        strokes.append(np.array([(u - 0.014, zz + hh * rng.uniform(0.15, 0.35)), (u + 3 * gap + 0.016, zz + hh * rng.uniform(0.65, 0.9))]))
                u += pitch[0] * rng.uniform(0.82, 1.10)
    props.scratch(_cut(strokes, sound), surface, rng, width=width, name=name, color=color, parent=root, ghost=False, lift=0.0006)


def claws(root, rng, wall, places, name, color=(0.200, 0.165, 0.120), width=0.0042, off=0.0040):
    """places: (along, top, length, how many swipes, spread)."""
    surface, sound = on_wall(wall, off)
    strokes = []
    for u, z, length, count, spread in places:
        for _ in range(count):
            strokes += ruin.gouges(rng, (u + rng.normal(0, spread), z + rng.normal(0, spread * 0.45)), length * rng.uniform(0.4, 1.15), slope=rng.normal(0, 0.28), gap=rng.uniform(0.016, 0.026))
    props.scratch(_cut(strokes, sound), surface, rng, width=width, name=name, color=color, parent=root, ghost=True, taper=0.05, tip=0.12, lift=0.0006)


def wall_drawings(root, rng, wall, items, name, color=(0.013, 0.011, 0.010), width=0.0065):
    """items: ('bike', along, height, size) or (words, along, height, letter height), straight on the wall."""
    surface, sound = on_wall(wall, 0.0042)
    o, u, n, _, _ = ward.WALLS[wall]
    sign = 1.0 if np.dot(np.cross(u, UP), n) > 0 else -1.0       # which way reads left to right
    strokes = []
    for what, at, z, size in items:
        if what == 'bike':
            new = props.bicycle(0.0, z, size, rng, ('no_down_tube', 'through', 'odd')[rng.integers(3)])
        elif what == 'wheel':
            new = [props.circle(0, z, size * rng.uniform(0.95, 1.05), rng, wob=0.05) for _ in range(5)]
            new += [np.array([(0, z), (size * math.cos(a), z + size * math.sin(a))]) for a in np.sort(rng.uniform(0, 6.28, 23))]
        else:
            new = props.letters(what, 0.0, z, size, rng, clear=True)
        strokes += [np.stack([at + sign * s[:, 0], s[:, 1]], 1) for s in (np.asarray(k, float) for k in new)]
    props.scratch(_cut(strokes, sound), surface, rng, width=width, name=name, color=color, parent=root, ghost=True, taper=0.01, tip=0.5, lift=0.0004)


def floor_claws(root, rng, ground, places, name='dayroom_floor_claws'):
    """Where feet have dragged: (x, y, heading in degrees, length, how many, spread)."""
    pale, dark = [], []
    for x, y, a, length, count, spread in places:
        for _ in range(count):
            h = math.radians(a + rng.normal(0, 24))
            d, s = V(math.cos(h), math.sin(h)), V(-math.sin(h), math.cos(h))
            p = V(x + rng.normal(0, spread), y + rng.normal(0, spread))
            l, bow = length * rng.uniform(0.4, 1.2), rng.normal(0, 0.05)
            for k in (-1, 0, 1):
                t = np.linspace(0, 1, 12)
                path = p + s * k * 0.024 * (1 + 0.3 * t[:, None]) + d * (t[:, None] * l * rng.uniform(0.75, 1.0)) + s * (bow * np.sin(t * 3))[:, None]
                (pale if rng.random() < 0.6 else dark).append(path)

    # the boards themselves, near each place: a scratch lies on the wood and stops at the gaps
    me = next(ob for ob in root.children if ob.name.startswith('dayroom_boards')).data
    co, q = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loops), np.int32)
    me.vertices.foreach_get('co', co)
    me.loops.foreach_get('vertex_index', q)
    co = co.reshape(-1, 3)
    start, size = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get('loop_start', start)
    me.polygons.foreach_get('loop_total', size)
    q = q[start[size == 4][:, None] + np.arange(4)]
    mid = co[q].mean(1)
    near = np.zeros(len(q), bool)
    for x, y, a, length, count, spread in places:
        near |= np.hypot(mid[:, 0] - x, mid[:, 1] - y) < length * 1.3 + spread * 3.2 + 0.1
    used, q = np.unique(q[near & (mid[:, 2] > -0.03)], return_inverse=True)
    tree = BVHTree.FromPolygons(co[used].tolist(), q.reshape(-1, 4).tolist())

    def level(uv):
        out = np.full(len(uv), -1.0)
        for i, (x, y) in enumerate(uv):
            hit = tree.ray_cast(Vector((x, y, 0.2)), Vector((0, 0, -1)), 0.3)[0]
            if hit is not None:
                out[i] = hit.z
        return out

    def surface(uv):
        return np.column_stack([uv, level(uv)]), np.broadcast_to(UP, (len(uv), 3))

    def ok(uv):
        z = level(uv)
        flat = [np.abs(z - level(uv + (d, 0))) < 0.0030 for d in (-0.006, 0.006)]
        return (z > -0.05) & flat[0] & flat[1] & (ground.pool(uv[..., 0], uv[..., 1]) < 0.05)
    for lines, tone, tag in ((pale, (0.118, 0.092, 0.062), ''), (dark, (0.010, 0.007, 0.005), '_old')):
        props.scratch(_cut(lines, ok), surface, rng, width=0.0046, name=name + tag, color=tone, parent=root, ghost=False, taper=0.05, tip=0.15, lift=0.0004)


def feathers(root, rng, ground, count=420):
    """Moulted, trodden and wet: singly everywhere, and in felted clumps where they drift."""
    clumps = ((8.35, 15.15, 46, 0.16), (9.25, 15.35, 40, 0.14), (8.9, 16.55, 34, 0.14), (6.25, 10.75, 30, 0.13), (4.85, 15.35, 34, 0.15), (9.45, 11.65, 30, 0.10),
              (5.95, 13.85, 26, 0.14), (7.05, 13.95, 24, 0.12), (3.3, 14.0, 24, 0.2), (8.3, 10.6, 24, 0.14))
    x, y = [rng.uniform(X0 + 0.15, X1 - 0.12, count)], [rng.uniform(Y0 + 0.15, Y1 - 0.12, count)]
    for cx, cy, n, s in clumps:
        x.append(cx + rng.normal(0, s, n))
        y.append(cy + rng.normal(0, s, n))
    x, y = np.concatenate(x), np.concatenate(y)
    ok = (x > X0 + 0.05) & (x < X1 - 0.05) & (y > Y0 + 0.05) & (y < Y1 - 0.05) & ~ward.hole(x, y, 1.1)
    x, y = x[ok], y[ok]
    n = len(x)
    ang = rng.uniform(0, geo.TAU, n)
    d = np.stack([np.cos(ang), np.sin(ang), rng.normal(0.03, 0.05, n)], 1)
    z = np.stack([rng.normal(0, 0.22, n), rng.normal(0, 0.22, n), np.ones(n)], 1)
    L = rng.uniform(0.035, 0.15, n)
    wet = np.clip(ground.damp(x, y) + 0.5 * ground.filth(x, y), 0, 1)
    tone = V(0.46, 0.42, 0.34) * rng.uniform(0.45, 1.15, n)[:, None] * (1 - 0.72 * wet[:, None])
    black = rng.random(n) < 0.14
    tone[black] = V(0.012, 0.011, 0.012)
    P = np.stack([x, y, ground.height(x, y) + rng.uniform(0.001, 0.007, n)], 1)
    fs = FeatherSet()
    fs.add(P, d, z, L, L * np.where(wet > 0.5, 0.15, 0.25), tone, curl=rng.uniform(0.02, 0.18, n), bend=rng.normal(0, 0.16, n), tip=0.7)
    B = Builder()
    realise(fs, 'pointed', 14, rng, B)
    B.object('dayroom_feathers', mats.feather(), root)


def stuffing(B, rng, at, count=60, size=0.05, color=(0.155, 0.118, 0.066), up=0.5):
    """Horsehair and straw coming out of something."""
    for _ in range(count):
        p = np.asarray(at, float) + rng.normal(0, size * 0.45, 3) * (1, 1, 0.3)
        d = norm(rng.normal(0, 1, 3) + V(0, 0, up))
        pts = [p, p + d * size * 0.5, p + d * size * 0.8 + rng.normal(0, size * 0.35, 3), p + d * size * 0.8 + rng.normal(0, size * 0.5, 3) - V(0, 0, size * 0.4)]
        v, q, t = geo.tube(catmull(pts, 9), 0.0009, 4)
        B.add(v, q, t, color=np.asarray(color) * rng.uniform(0.35, 1.3))


def sling(root, name, corners, sag, rng, seed, mat, color, holes=0.60, bias=None):
    """Hide or cloth stretched between four corners (a, b, c, d in order), sagged, split and torn through."""
    a, b, c, d = (np.asarray(k, float) for k in corners)
    n = 64
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing='ij')
    P = (a * (1 - u[..., None]) + b * u[..., None]) * (1 - v[..., None]) + (d * (1 - u[..., None]) + c * u[..., None]) * v[..., None]
    nn = norm(np.cross(b - a, d - a))
    p2 = np.stack([u, v], -1)
    drop = sag * (np.sin(math.pi * u) * np.sin(math.pi * v)) ** 0.7 + (ward.fbm(p2 + seed, 4.0, 4, seed) - 0.5) * 0.020
    r = ward.fbm(p2 * (1.0, 2.6) + seed, 3.0, 4, seed + 1) + 0.10 * (ward.noise(p2, 30.0, seed) - 0.5)
    if bias is not None:
        r = r + 0.30 * np.exp(-((u - bias[0]) ** 2 + (v - bias[1]) ** 2) / 0.03)
    lip = smoothstep(holes - 0.07, holes, r)
    P = P - nn * (drop + 0.0 * lip)[..., None] + nn * (0.022 * lip * ward.noise(p2, 9.0, seed + 2))[..., None]
    tone = np.asarray(color) * (0.6 + 0.8 * ward.fbm(p2, 5.0, 4, seed + 3))[..., None] * (1 + 1.6 * lip)[..., None]
    uv = np.stack([u * np.linalg.norm(b - a), v * np.linalg.norm(d - a), 0 * u], -1)
    for off in (0.0, 0.003):
        (v3, col, cuv), tris = ward.carve([k.reshape(-1, 3) for k in (P - nn * off, tone, uv)], geo.grid_faces(n, n), r - holes)
        geo.mesh_obj(name + ('_back' if off else ''), v3, f3=tris, color=col, mat=mat, parent=root,
                     attrs={'cloth_uv': (cuv, 'FLOAT_VECTOR')})
    return P[(r > holes - 0.05) & (r < holes)]
