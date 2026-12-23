"""What has been left in the corridor: the gurney with its straps, the row of hooks and harnesses, a kicked-over
bucket, silt and rubbish along the walls, sodden paper and leaves, and the water that still comes down.

set_drips(root, t) is a pure function of film time."""

from assets.hide import hide as _hide
import math

import numpy as np

from . import geo, mats, ruin
from .feathers import FeatherSet, realise
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware

IRON = V(0.060, 0.062, 0.052)


# ---------------------------------------------------------------- materials

@mats.cached
def ticking():
    """A mattress nobody has turned in decades: striped cotton gone brown in tide lines, split along its cracks.
    'rest' is in the mattress' own metres."""
    t = mats.Tree('ticking')
    pos = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    sep = t.n('SeparateXYZ', None, Vector=pos)
    s = t.math('FRACT', t.math('MULTIPLY', sep.outputs['X'], 26.0))
    stripe = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', s, 0.5)), 0.10, 0.13)
    base = t.mix(stripe, (0.050, 0.058, 0.070), (0.235, 0.205, 0.145))
    base = t.mix(0.35, base, col)
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 7.0, 7, 0.7), 0.3, 0.7, 0.45, 1.15))
    tide = t.noise(pos, 3.0, 7, 0.60, 0.4)
    for level, much in ((0.50, 0.75), (0.56, 0.65), (0.61, 0.8)):
        ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', tide, level)), 0.001, 0.010, 1.0, 0.0)
        base = t.mix(t.math('MULTIPLY', ring, much), base, (0.030, 0.016, 0.007))
    base = t.mix(t.math('MULTIPLY', t.ramp(tide, 0.50, 0.60), 0.68), base, (0.040, 0.021, 0.009))
    warped = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.noise(pos, 11.0, 4), (0.09, 0.09, 0.09)))
    crack = t.ramp(t.voronoi(warped, 15.0, 'DISTANCE_TO_EDGE'), 0.004, 0.020, 1.0, 0.0)
    crack = t.math('MULTIPLY', crack, t.ramp(t.noise(pos, 3.4, 4), 0.42, 0.55))
    base = t.mix(t.math('MULTIPLY', crack, 0.92), base, (0.008, 0.006, 0.004))
    weave = t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', sep.outputs['X'], 4200.0)),
                   t.math('SINE', t.math('MULTIPLY', sep.outputs['Y'], 4200.0)))
    h = t.math('ADD', t.math('MULTIPLY', crack, -3.0), t.math('MULTIPLY', weave, 0.12))
    h = t.math('ADD', h, t.noise(pos, 60.0, 5, 0.7))
    t.surface(t.principled(Base_Color=base, Roughness=t.ramp(tide, 0.5, 0.62, 0.92, 0.55), Sheen_Weight=0.15,
                           Normal=t.bump(h, 0.0016, 1.0, t.bump(t.noise(pos, 9.0, 4, 0.6, 0.8), 0.014, 0.6))))
    return t.m


@mats.cached
def paper():
    """Case notes off the floor of a flooded office: foxed, printed rules and typing long since run."""
    t = mats.Tree('wet_paper')
    pos = t.attr('rest').outputs['Vector']               # the sheet's own metres
    col = t.attr('col').outputs['Color']
    world = t.n('NewGeometry').outputs['Position']
    sep = t.n('SeparateXYZ', None, Vector=pos)
    row = t.math('MULTIPLY', sep.outputs['Y'], 118.0)
    line = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.math('FRACT', row), 0.5)), 0.14, 0.20, 1.0, 0.0)
    cell = t.n('CombineXYZ', None, X=t.math('MULTIPLY', sep.outputs['X'], 330.0), Y=t.math('FLOOR', row),
               Z=sep.outputs['Z']).outputs[0]
    text = t.math('MULTIPLY', line, t.ramp(t.noise(cell, 1.0, 2), 0.46, 0.52))
    margin = t.math('MULTIPLY', t.ramp(t.math('ABSOLUTE', sep.outputs['X']), 0.074, 0.078, 1.0, 0.0),
                    t.ramp(t.math('ABSOLUTE', sep.outputs['Y']), 0.112, 0.118, 1.0, 0.0))
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(world, 13.0, 6, 0.7), 0.3, 0.7, 0.45, 1.15))
    base = t.mix(t.math('MULTIPLY', t.math('MULTIPLY', text, margin), 0.62), base, (0.022, 0.018, 0.016))
    ring = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', t.noise(world, 9.0, 5, 0.6), 0.52)), 0.0, 0.014, 1.0, 0.0)
    base = t.mix(t.math('MULTIPLY', ring, 0.55), base, (0.045, 0.026, 0.011))
    t.surface(t.principled(Base_Color=base, Roughness=0.36, Specular_IOR_Level=0.45,
                           Normal=t.bump(t.noise(world, 48.0, 5, 0.62, 0.6), 0.0016, 0.8)))
    return t.m


@mats.cached
def leaf():
    t = mats.Tree('wet_leaf')
    pos = t.attr('rest').outputs['Vector']
    col = t.attr('col').outputs['Color']
    base = t.vmath('MULTIPLY', col, t.ramp(t.noise(t.n('NewGeometry').outputs['Position'], 90.0, 5, 0.7), 0.3, 0.7, 0.4, 1.4))
    t.surface(t.principled(Base_Color=base, Roughness=0.24, Specular_IOR_Level=0.5,
                           Normal=t.bump(t.noise(pos, 70.0, 4), 0.0008, 0.7)))
    return t.m


# ---------------------------------------------------------------- the gurney

def gurney(root, rng, x, y, yaw, name='gurney'):
    """An iron trolley, 1.86 x 0.60 m and 0.78 m high, its long axis turned `yaw` from +y, its middle at (x, y)."""
    from . import props
    holder = geo.empty(name, root)
    holder.location, holder.rotation_euler = (x, y, 0.0), (0.0, 0.0, yaw)
    F, hw = Builder(), Hardware(640)
    L, W, H = 1.86, 0.60, 0.66
    paint = V(0.200, 0.195, 0.160)

    def rod(points, r, col=paint, n=None, sides=12):
        p = np.asarray(points, float)
        p = catmull(p, n or max(8, 6 * len(p))) if len(p) > 2 else p
        v, q, t = geo.tube(p, r, sides, up=(0.13, 0.27, 0.95))
        F.add(v, q, t, color=col)

    hx, hy = W / 2, L / 2
    ring = []
    for cx, cy, a0 in ((hx, hy, 0.0), (-hx, hy, 0.5), (-hx, -hy, 1.0), (hx, -hy, 1.5)):
        for a in np.linspace(0, 0.5, 6):
            r = 0.06
            ring.append((cx - math.copysign(r, cx) + math.cos((a0 + a) * math.pi) * r,
                         cy - math.copysign(r, cy) + math.sin((a0 + a) * math.pi) * r, H))
    ring.append(ring[0])
    v, q, t = geo.tube(np.array(ring), 0.0155, 14)
    F.add(v, q, t, color=paint)
    for cy in np.linspace(-hy + 0.10, hy - 0.10, 8):     # flat steel laths under the mattress, two of them sprung
        sag = 0.012 + 0.03 * (rng.random() < 0.3)
        s = np.linspace(-1, 1, 13)
        p = np.stack([s * hx, np.full(13, cy), H - 0.004 - sag * (1 - s ** 2)], axis=1)
        v, q, t, _, _ = geo.loft(p, *geo.frames(p)[1:], 0.016, 0.0016, 0.0016, 8, power=0.5)
        F.add(v, q, t, color=paint * 0.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            foot = V(sx * hx * 0.94, sy * hy * 0.80, 0.135)
            rod([(sx * hx, sy * hy * 0.80, H), (sx * hx, sy * hy * 0.80, 0.40), foot], 0.0135)
            _castor(F, hw, foot, rng, paint)
        rod([(sx * hx, -hy * 0.80, 0.235), (sx * hx, hy * 0.80, 0.235)], 0.0105)
        # side rail, one end dropped out of its socket
        z0 = H + 0.225
        drop = 0.115 if sx > 0 else 0.0
        rod([(sx * (hx + 0.018), -0.62, H + 0.02), (sx * (hx + 0.018), -0.60, z0), (sx * (hx + 0.018), 0.0, z0 - drop * 0.45),
             (sx * (hx + 0.018), 0.60, z0 - drop), (sx * (hx + 0.018), 0.62, H - 0.02 - drop * 0.4)], 0.0095, n=48)
        for cy in np.linspace(-0.40, 0.40, 5):
            k = (cy + 0.6) / 1.2
            rod([(sx * (hx + 0.018), cy, H), (sx * (hx + 0.018), cy, z0 - drop * k)], 0.0062, sides=8)
    for sy in (-1, 1):
        rod([(-hx, sy * hy * 0.80, 0.235), (hx, sy * hy * 0.80, 0.235)], 0.0105)
    rod([(-hx + 0.02, hy, H), (-hx + 0.02, hy + 0.10, H + 0.25), (0, hy + 0.12, H + 0.28), (hx - 0.02, hy + 0.10, H + 0.25),
         (hx - 0.02, hy, H)], 0.0125, n=44)               # push bar at the head
    F.object(name + '_frame', ruin.coated(local=True), holder)

    # the mattress: slumped, a body's hollow down it, one corner burst
    nu, nv = 74, 200
    a, b = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
    mx, my = W / 2 - 0.012, L / 2 - 0.02
    edge = (1 - np.abs(a) ** 9) * (1 - np.abs(b) ** 26)
    p2 = np.stack([a * mx, b * my], axis=-1)
    lie = np.exp(-(a / 0.52) ** 2) * (0.55 + 0.45 * np.cos(b * 2.6 + 0.3))
    top = 0.105 * np.clip(edge, 0, 1) ** 0.45 - 0.034 * lie + (geo.fbm(p2, 7.0, 4, 641) - 0.5) * 0.030
    for cx in (-0.5, 0.0, 0.5):                          # tufts
        for cy in np.linspace(-0.82, 0.82, 7):
            top -= 0.017 * np.exp(-(((a - cx) * mx) ** 2 + ((b - cy) * my) ** 2) / 0.030 ** 2)
    P = np.stack([a * mx * (1 + 0.02 * np.sin(b * 9)), b * my, H + 0.012 + np.maximum(top, 0.0)], axis=-1)
    under = P.copy()
    under[..., 2] = H + 0.006
    f = geo.grid_faces(nu, nv)
    tone = V(0.120, 0.095, 0.058) * (0.5 + geo.fbm(p2, 3.0, 4, 642))[..., None]
    geo.mesh_obj(name + '_mattress', P.reshape(-1, 3), f, color=tone.reshape(-1, 3), mat=ticking(), parent=holder)
    geo.mesh_obj(name + '_under', under.reshape(-1, 3), f[:, ::-1], color=tone.reshape(-1, 3) * 0.4, mat=ticking(), parent=holder)

    # straps: two still lie across it, three hang down the open side to the floor
    def over(xx):
        i = int(np.clip((xx / mx + 1) / 2 * (nu - 1), 0, nu - 1))
        return i

    for cy, way in ((-0.52, 1), (0.06, -1), (0.55, 1)):
        j = int((cy / my + 1) / 2 * (nv - 1))
        s = np.linspace(-1, 1, 30) * way
        xs = s * mx
        zs = np.array([P[over(q), j, 2] for q in xs]) + 0.004
        path = np.stack([xs, cy + 0.02 * np.sin(s * 2.5), zs], axis=1)
        side = way * (hx + 0.022)
        ln = rng.uniform(0.36, 0.58)
        curl = rng.uniform(-0.06, 0.06)
        path = np.vstack([path, [(side, cy + 0.02, H + 0.035), (side + way * 0.014, cy + 0.025, H - 0.06),
                                 (side + way * 0.004, cy + 0.03 + curl * 0.5, H - ln * 0.6),
                                 (side + way * 0.018, cy + 0.035 + curl, H - ln)]])
        path = catmull(path, 80)
        out = np.stack([smoothstep(H + 0.06, H - 0.02, path[:, 2]) * way, 0 * path[:, 0],
                        1 - smoothstep(H + 0.06, H - 0.02, path[:, 2]) + 0.02], axis=1)
        hw.strap(path, out, width=0.046, thick=0.0046, holes=4, color=LEATHER * 0.9)
        hw.buckle(path[-18], path[-17] - path[-18], out[-18], width=0.046, length=0.036)
    # a cuff at the end of its own strap, hanging open over the foot
    for way, cy in ((1, -0.80), (-1, -0.80), (1, 0.30)):
        side = way * (hx + 0.024)
        drop = rng.uniform(0.16, 0.30)
        path = catmull([(side, cy, H), (side + way * 0.012, cy + 0.01, H - drop * 0.5), (side + way * 0.006, cy, H - drop)], 24)
        hw.strap(path, np.tile((way, 0, 0), (24, 1)), width=0.028, thick=0.004)
        t_ = np.linspace(0.35, geo.TAU - 0.55, 40)
        r = 0.050
        cuff = np.stack([side + way * 0.012 + r * 0.55 * np.cos(t_), cy + r * np.sin(t_),
                         np.full(40, H - drop - 0.022) - 0.012 * np.cos(t_)], axis=1)
        hw.strap(cuff, np.stack([np.cos(t_), np.sin(t_), 0 * t_], axis=1), width=0.052, thick=0.006, color=LEATHER * 1.1)
        hw.buckle(cuff[4], cuff[5] - cuff[4], V(math.cos(t_[4]), math.sin(t_[4]), 0), width=0.030, length=0.026)
    hw.emit(name + '_hw', holder)
    return holder


def _castor(F, hw, foot, rng, paint):
    """A fork and a small spoked wheel, swivelled any way it was left."""
    a = rng.uniform(0, math.tau)
    d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
    c = V(foot[0], foot[1], 0.068) + d * 0.022
    for k in (-1, 1):
        v, q, t = geo.tube(catmull([foot, foot + s * k * 0.020 - V(0, 0, 0.02), c + s * k * 0.021], 10), 0.0055, 8)
        F.add(v, q, t, color=paint * 0.7)
    th = np.linspace(0, geo.TAU, 40)
    ring = lambda r: c + d * (r * np.cos(th))[:, None] + V(0, 0, 1) * (r * np.sin(th))[:, None]
    v, q, t = geo.tube(ring(0.058), 0.0105, 12, caps=False)
    F.add(v, q, t, color=(0.010, 0.010, 0.009))
    v, q, t = geo.tube(ring(0.046), 0.0055, 8, caps=False)
    F.add(v, q, t, color=paint * 0.5)
    for k in range(6):
        b = k * math.pi / 3
        v, q, t = geo.tube(np.array([c, c + d * 0.046 * math.cos(b) + V(0, 0, 0.046 * math.sin(b))]), 0.0032, 6, up=tuple(s))
        F.add(v, q, t, color=paint * 0.5)
    v, q, t = geo.tube(np.array([c - s * 0.024, c + s * 0.024]), 0.0085, 10)
    F.add(v, q, t, color=paint * 0.4)


# ---------------------------------------------------------------- hooks and harness

def hooks(root, rng, side, wall, ys, z=1.92, name='harness', bare=()):
    """A board of iron hooks on the wall x = side * wall, a restraint harness hanging from each but those in bare."""
    W, I, hw = Builder(), Builder(), Hardware(660)
    n = V(-side, 0, 0)
    a, b = min(ys) - 0.12, max(ys) + 0.12
    s = np.linspace(a, b, 60)
    board = np.stack([np.full(60, side * (wall - 0.012)), s, z + 0.004 * np.sin(s * 9)], axis=1)
    v, q, t, _, _ = geo.loft(board, np.tile(V(0, 0, 1), (60, 1)), np.tile(n, (60, 1)), 0.013, 0.052, 0.052, 16, power=0.35)
    W.add(v, q, t, color=(0.075, 0.046, 0.026))
    for k, y in enumerate(ys):
        x0 = side * (wall - 0.024)
        path = catmull([(x0, y, z + 0.032), (x0 - side * 0.045, y, z + 0.035), (x0 - side * 0.074, y, z + 0.062)], 14)
        v, q, t = geo.tube(path, 0.0055, 10)
        I.add(v, q, t, color=IRON)
        path = catmull([(x0, y, z - 0.020), (x0 - side * 0.030, y, z - 0.040), (x0 - side * 0.052, y, z - 0.030),
                        (x0 - side * 0.058, y, z - 0.004)], 16)
        v, q, t = geo.tube(path, 0.0055, 10)
        I.add(v, q, t, color=IRON)
        v, q = geo.box((x0, y, z + 0.004), (0.005, 0.026, 0.090))
        I.add(v, q, color=IRON)
        for dz in (-0.033, 0.040):
            hw.rivet(V(x0 - side * 0.004, y, z + dz), n, 0.0048)
        if k not in bare:
            _harness(hw, rng, side, V(x0 - side * 0.048, y, z - 0.034), k)
    W.object(name + '_board', ruin.timber(), root)
    I.object(name + '_hooks', ruin.rusted(), root)
    hw.emit(name + '_hw', root)


def _harness(hw, rng, side, top, k):
    """Loops of heavy strap over one hook, stiff with age, with a wing cuff or two at their ends."""
    n = V(-side, 0, 0)
    for i in range(3 + k % 2):
        drop = rng.uniform(0.42, 0.92)
        wide = rng.uniform(0.05, 0.13)
        out = 0.008 + 0.013 * i
        lean = rng.normal(0, 0.035)
        a = V(top[0] - side * out, top[1] - 0.010, top[2])
        pts = [a + V(0, -wide * 0.35, -0.05), a + V(0, -wide + lean * 0.5, -drop * 0.55), a + V(-side * 0.006, -wide * 0.5 + lean, -drop * 0.95),
               a + V(-side * 0.010, wide * 0.25 + lean, -drop), a + V(-side * 0.006, wide + lean, -drop * 0.70), a + V(0, wide * 0.75, -drop * 0.3),
               a + V(0, wide * 0.25, -0.03), a + V(0, 0, 0.008), a + V(0, -wide * 0.35, -0.05)]
        path = catmull(pts, 110)
        path[:, 0] += -side * 0.006 * np.sin(np.linspace(0, 9, 110) + k)
        width = rng.choice((0.024, 0.032, 0.040))
        hw.strap(path, np.tile(n, (110, 1)), width=width, thick=0.0042, color=LEATHER * rng.uniform(0.6, 1.35), stitch=i < 2)
        for at in rng.integers(20, 88, 2):
            hw.buckle(path[at], path[at + 1] - path[at], n, width=width, length=width * 0.85)
    if k % 2 == 0:                                       # a tail with a cuff
        drop = rng.uniform(0.85, 1.10)
        a = top + V(-side * 0.055, 0.015, 0)
        path = catmull([a, a + V(0, 0.012, -drop * 0.5), a + V(-side * 0.01, -0.01, -drop)], 50)
        hw.strap(path, np.tile(n, (50, 1)), width=0.026, thick=0.004, holes=5, color=LEATHER * 0.8)
        t_ = np.linspace(0.4, geo.TAU - 0.3, 44)
        c = path[-1] + V(0, 0, -0.045)
        loop = np.stack([c[0] - side * 0.018 * np.cos(t_), c[1] + 0.048 * np.sin(t_), c[2] + 0.052 * np.cos(t_)], axis=1)
        out = np.stack([0 * t_ - side * 0.3 * np.cos(t_), np.sin(t_), np.cos(t_)], axis=1)
        hw.strap(loop, out, width=0.050, thick=0.0055, color=LEATHER)
        hw.buckle(loop[20], loop[21] - loop[20], out[20], width=0.028, length=0.024)


# ---------------------------------------------------------------- small things on the floor

def bucket(root, x, y, yaw, ground, name='bucket', tipped=True):
    """A galvanised pail with a rolled rim, dented, its bail fallen over; on its side unless told otherwise."""
    prof = [(0.092, 0.0), (0.097, 0.012), (0.099, 0.020), (0.108, 0.10), (0.119, 0.205), (0.1235, 0.212), (0.1240, 0.219),
            (0.120, 0.2225), (0.1165, 0.214), (0.106, 0.10), (0.090, 0.014), (0.002, 0.014)]
    nth = 72
    th = np.linspace(0, geo.TAU, nth, endpoint=False)
    v = np.array([[(r * math.cos(a), r * math.sin(a), z) for a in th] for r, z in prof]).reshape(-1, 3)
    dent = np.exp(-((v - V(0.09, 0.05, 0.13)) ** 2).sum(1) / 0.055 ** 2)
    v[:, :2] *= (1 - 0.20 * dent)[:, None]
    q = geo.grid_faces(len(prof), nth, True)
    base = np.array([(0, i, i + 1) for i in range(1, nth - 1)])
    B, wire = Builder(), Builder()
    B.add(v, q, base[:, ::-1], color=(0.115, 0.118, 0.110))
    t_ = np.linspace(-0.15, math.pi + 0.15, 40)
    bail = np.stack([0.128 * np.cos(t_), 0.05 * np.sin(t_) + 0.02, 0.200 - 0.115 * np.sin(t_)], axis=1)
    v2, q2, t2 = geo.tube(bail, 0.0030, 8)
    B.add(v2, q2, t2, color=(0.060, 0.055, 0.045))
    ob = B.object(name, ruin.rusted(local=True), root)
    if tipped:
        ob.rotation_euler = (0.0, math.pi / 2 - 0.13, yaw)
        ob.location = (x, y, ground(x, y) + 0.110)
    else:
        ob.location, ob.rotation_euler = (x, y, ground(x, y)), (0, 0, yaw)
    return ob


def silt(root, name, side, wall, ylim, ground, seed, gaps=(), step=0.0085, wide=0.40):
    """A bank of grit, plaster dust and rot against the foot of a wall, thinning to nothing. gaps: y ranges swept
    by a door."""
    nx, ny = int(wide / step), int((ylim[1] - ylim[0]) / step)
    d, y = np.meshgrid(np.linspace(0.0, wide, nx), np.linspace(*ylim, ny), indexing='ij')
    x = side * (wall - d)
    p = np.stack([d, y], axis=-1)
    much = 0.25 + 1.5 * smoothstep(0.36, 0.72, geo.fbm(p * V(0.2, 1.0), 1.7, 4, seed))
    for a, b in gaps:
        much = much * (1 - 0.80 * smoothstep(a - 0.06, a + 0.05, y) * smoothstep(b + 0.06, b - 0.05, y))
    h = 0.021 * much * np.exp(-d / (0.050 + 0.075 * much)) + (geo.fbm(p, 13.0, 5, seed + 1, 0.62) - 0.5) * 0.0105 - 0.0050
    z = ground(x, y) + np.maximum(h, -0.010)
    f = geo.grid_faces(nx, ny)
    f = f if side < 0 else f[:, ::-1]
    use = (h.ravel()[f] > -0.0035).any(1)
    used, back = np.unique(f[use], return_inverse=True)
    P = np.stack([x, y, z], axis=-1).reshape(-1, 3)[used]
    wet = smoothstep(0.004, -0.002, P[:, 2])[:, None]
    tone = V(0.080, 0.062, 0.038) * (0.35 + 1.2 * geo.fbm(P, 9.0, 4, seed + 2))[:, None] * (1 - 0.45 * wet)
    geo.mesh_obj(name, P, back.reshape(-1, 4), color=tone, mat=ruin.rubbish(), parent=root)


def leaves(root, name, rng, at, water):
    """Blown in from the courtyard and drowned: flat, dark, a few with a lifted edge."""
    B = Builder()
    nu, nv = 9, 5
    for x, y, z in at:
        L = rng.uniform(0.030, 0.075)
        s = np.linspace(0, 1, nu)
        w = L * rng.uniform(0.26, 0.42) * np.sin(math.pi * np.clip(s, 0.02, 0.985)) ** 0.75 * (1 - 0.35 * s)
        w = w * (1 + 0.18 * np.sin(s * 19 + rng.uniform(0, 6)))
        t = np.linspace(-1, 1, nv)
        lift = rng.uniform(0, 0.30) * (rng.random() < 0.4)
        X = L * (s - 0.5)[:, None] + 0 * t
        Y = w[:, None] * t
        Z = np.maximum(z, water) + 0.0016 + lift * (np.abs(Y) * 0.8 + 0.35 * L * np.maximum(s - 0.6, 0)[:, None]) \
            + 0.0012 * np.sin(X * 160 + Y * 240)
        a = rng.uniform(0, math.tau)
        P = np.stack([x + X * math.cos(a) - Y * math.sin(a), y + X * math.sin(a) + Y * math.cos(a), Z], axis=-1)
        c = V(*((0.050, 0.026, 0.010), (0.030, 0.019, 0.010), (0.072, 0.040, 0.012), (0.024, 0.022, 0.012))[rng.integers(4)])
        shade = np.where(np.abs(t) < 0.01, 0.55, 1.0)
        B.add(P.reshape(-1, 3), geo.grid_faces(nu, nv),
              color=np.broadcast_to(c * rng.uniform(0.6, 1.3), (nu, nv, 3)).reshape(-1, 3) * np.tile(shade, nu)[:, None])
    B.object(name, leaf(), root)


def papers(root, name, rng, at, water, size=(0.21, 0.27)):
    """Sheets stuck down by the wet, corners lifting. at: (x, y, z, yaw)."""
    nu, nv = 30, 38
    a, b = np.meshgrid(np.linspace(-0.5, 0.5, nu), np.linspace(-0.5, 0.5, nv), indexing='ij')
    V_, R_, F_, C_ = [], [], [], []
    for k, (x, y, z, yaw) in enumerate(at):
        w, h = size[0] * rng.uniform(0.8, 1.05), size[1] * rng.uniform(0.8, 1.05)
        X, Y = a * w, b * h
        p2 = np.stack([X, Y], axis=-1)
        corner = np.minimum.reduce([np.hypot(X - sx * w / 2, Y - sy * h / 2) + rng.uniform(0, 0.12) for sx in (-1, 1) for sy in (-1, 1)])
        Z = max(z, water) + 0.0022 + 0.0045 * geo.fbm(p2, 17.0, 3, 670 + k) + 0.030 * np.maximum(0, 1 - corner / 0.055) ** 2
        torn = geo.fbm(p2, 22.0, 3, 690 + k) * 0.05
        edge = np.minimum(np.minimum(X + w / 2, w / 2 - X), np.minimum(Y + h / 2, h / 2 - Y))
        bite = np.hypot(X - rng.uniform(-0.5, 0.5) * w, Y - rng.choice((-0.5, 0.5)) * h) - rng.uniform(0.02, 0.09) + torn
        gone = (edge < torn * 0.10) | (bite < 0.018)
        f = geo.grid_faces(nu, nv)
        f = f[~gone.ravel()[f].any(1)]
        c, s = math.cos(yaw), math.sin(yaw)
        V_.append(np.stack([x + X * c - Y * s, y + X * s + Y * c, Z], axis=-1).reshape(-1, 3))
        R_.append(np.stack([X, Y, np.full(X.shape, k * 3.7)], axis=-1).reshape(-1, 3))
        F_.append(f + k * nu * nv)
        C_.append(np.tile(V(0.30, 0.265, 0.185) * rng.uniform(0.45, 1.0), (nu * nv, 1)))
    ob = geo.mesh_obj(name, np.vstack(V_), np.vstack(F_), color=np.vstack(C_), mat=paper(), parent=root)
    geo.set_attr(ob.data, 'rest', np.vstack(R_), 'FLOAT_VECTOR')


def drowned_feathers(root, name, rng, at, water):
    """Moulted feathers trodden into the wet: flat, stuck together, brown at the edges. at: (x, y) of each clump."""
    pts, d, z, L = [], [], [], []
    for x, y in at:
        k = rng.integers(1, 6)
        a0 = rng.uniform(0, math.tau)
        for _ in range(k):
            a = a0 + rng.choice((0.0, math.pi)) + rng.normal(0, 0.35)
            pts.append((x + rng.normal(0, 0.085), y + rng.normal(0, 0.085), water + rng.uniform(0.0010, 0.0036)))
            d.append((math.cos(a), math.sin(a), rng.normal(0.0, 0.014)))
            z.append((rng.normal(0, 0.06), rng.normal(0, 0.06), 1.0))
            L.append(rng.uniform(0.045, 0.15))
    k = len(pts)
    L = np.array(L)
    fs = FeatherSet()
    fs.add(np.array(pts), np.array(d), np.array(z), L, L * rng.uniform(0.13, 0.22, k),
           V(0.24, 0.20, 0.14) * rng.uniform(0.25, 1.1, k)[:, None], curl=rng.uniform(0.0, 0.03, k), bend=rng.normal(0, 0.22, k), tip=0.6)
    B = Builder()
    realise(fs, 'pointed', 14, rng, B)
    B.object(name, mats.feather(), root)


# ---------------------------------------------------------------- water still coming down

def drip(parent, index, x, y, top, period, lands, water):
    """One leak. A drop leaves (x, y, top) so that one lands at film time `lands` and every `period` seconds, and its
    ring runs out over the water."""
    root = geo.empty('drip%d' % index, parent)
    root['kind'], root['top'], root['period'], root['lands'], root['water'] = 'drip', top, period, lands, water
    root.location = (x, y, 0.0)
    v, q = geo.ellipsoid((0, 0, 0), (0.0030, 0.0030, 0.0042), nu=10, nv=14)
    ob = geo.mesh_obj('drip%d_drop' % index, v, q, mat=mats.droplet(), parent=root)
    ob['part'] = 'drop'
    r = np.linspace(0.0, 1.0, 46)
    th = np.linspace(0, geo.TAU, 60, endpoint=False)
    front = np.exp(-((r - 0.80) / 0.085) ** 2) * np.cos((r - 0.80) * 46.0)
    front += 0.45 * np.exp(-((r - 0.50) / 0.10) ** 2) * np.cos((r - 0.50) * 40.0)
    zz = (front - front.min()) * smoothstep(1.0, 0.92, r) - 0.02
    P = np.stack([r[:, None] * np.cos(th), r[:, None] * np.sin(th), np.broadcast_to(zz[:, None], (46, 60))], axis=-1)
    ob = geo.mesh_obj('drip%d_ring' % index, P.reshape(-1, 3), geo.grid_faces(46, 60, True)[:, ::-1], mat=ruin.foul_water(), parent=root)
    ob['part'] = 'ring'


def set_drips(root, t):
    for ob in root.children_recursive:
        if ob.get('kind') != 'drip':
            continue
        fall = math.sqrt(2 * (ob['top'] - ob['water']) / 9.81)
        k = (t - ob['lands']) / ob['period']
        since = (k - math.floor(k)) * ob['period']       # seconds after the last one landed
        until = ob['period'] - since
        for part in ob.children:
            if part['part'] == 'drop':
                swell = 1.0
                if until > fall:                         # still growing on the lip it hangs from
                    z = ob['top']
                    swell = max(0.05, 1 - (until - fall) / (ob['period'] - fall)) ** 0.33
                else:
                    z = ob['top'] - 0.5 * 9.81 * (fall - until) ** 2
                part.location = (0, 0, z)
                part.scale = (swell,) * 3
            else:
                show = since < 1.15
                _hide(part, not show)
                if show:
                    r = 0.012 + 0.27 * since ** 0.80
                    part.scale = (r, r, 0.0027 * math.exp(-since * 1.6) * smoothstep(1.15, 0.75, since) * smoothstep(0.0, 0.05, since) + 1e-5)
                    part.location = (0, 0, ob['water'] + 0.0002)
