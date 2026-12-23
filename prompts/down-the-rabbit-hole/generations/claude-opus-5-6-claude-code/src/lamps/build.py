"""bl src/lamps/build.py [--only a,b] [--out assets/lamps.blend]   builds the lamp family."""
import bpy, sys, os, math, json, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import mats

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def opt(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
only = opt('--only'); only = only.split(',') if only else None
OUT = opt('--out', '/root/work/alice/assets/lamps.blend')

bpy.ops.wm.read_factory_settings(use_empty=True)
M = mats.make()
INFO = []


def ring_path(r, z=0, n=48, c=(0, 0), plane='xy', cz=0):
    t = np.linspace(0, TAU, n, endpoint=False)
    if plane == 'xy': return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t), 0 * t + z], -1)
    if plane == 'xz': return np.stack([c[0] + r * np.cos(t), 0 * t + c[1], cz + r * np.sin(t)], -1)
    return np.stack([0 * t + c[0], c[1] + r * np.cos(t), cz + r * np.sin(t)], -1)


def rotz(P, a):
    P = np.asarray(P, float); c, s = math.cos(a), math.sin(a)
    return np.stack([P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c, P[..., 2]], -1)


# ------------------------------------------------------------------ shared parts
def burner(B, z, s=1.0, wheel=-.55, mat=None, c=(0, 0), prongs=14, wick_w=.016, seed=1):
    """Flat wick paraffin burner standing on z. Returns wick top, chimney seat height, chimney foot radius."""
    m = mat or M['burner']; C = (c[0], c[1], z); rnd = random.Random(seed)
    P = lambda pts: prof([(p[0] * s, p[1] * s) + ((p[2] * s,) if len(p) > 2 else ()) for p in pts])
    mill = lambda a, n: (lambda T, R, Z: (R * (1 + a * np.sign(np.cos(n * T)) * (np.abs(np.cos(n * T)) ** .6) * (R > R.max() * .97)), Z))
    B.lathe(P([(.0140, -.003), (.0176, -.003, .0006), (.0176, .0035, .0006), (.0165, .0042, .0004), (.0180, .0052, .0005), (.0180, .0090, .0006), (.0150, .0098)]), m, seg=120, c=C, mod=mill(.012, 40))
    B.lathe(P([(.0140, .0092), (.0155, .0105, .001), (.0185, .0130), (.0238, .0172), (.0262, .0215, .001), (.0266, .0226)]), m, seg=72, c=C)
    B.lathe(P([(.0258, .0222), (.0272, .0222, .0005), (.0272, .0234, .0005), (.0258, .0234)]), m, seg=72, c=C)
    B.pierced((.0262 * s, z + .0232 * s), (.0266 * s, z + .0330 * s), 38, 2, m, t=.0006 * s, hole=.66) if c == (0, 0) else pierced_at(B, s, z, c, m)
    # inner drum keeps the lamp from being see-through behind the holes
    B.lathe(P([(.0215, .018), (.0215, .034)]), M['void'], seg=32, c=C)
    # gallery plate with rolled lip
    B.lathe(P([(.0225, .0328), (.0298, .0328, .0005), (.0312, .0336, .0006), (.0312, .0352, .0006), (.0298, .0356, .0005), (.0225, .0350)]), m, seg=96, c=C)
    # cap over the wick
    B.lathe(P([(.0235, .0350), (.0232, .0368, .0008), (.0215, .0385), (.0185, .0425), (.0145, .0465), (.0105, .0488), (.0075, .0495), (.0002, .0497)]), m, seg=64, c=C,
            soot=lambda R, Z: .25 + .7 * (1 - ss(.008 * s, .021 * s, R)))
    # slot lip and the darkness in it
    a, b = (wick_w / 2 + .0022) * 1.0, .0032 * s
    t = np.linspace(0, TAU, 40, endpoint=False)
    sl = np.stack([a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .6, b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .9, np.full(40, .0496 * s)], -1) + np.array(C)
    B.tube(sl, .0008 * s, m, seg=8, closed=True, soot=.55)
    B.grid(np.stack([sl - [0, 0, .0001 * s], np.broadcast_to(np.array(C) + [0, 0, .0494 * s], sl.shape)], 1), M['void'], cu=True)
    # wick
    zt = .0512 * s; nu, nv = 22, 12
    U, Vv = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij')
    top = np.array([.0004 * math.sin(i * 1.9) + .0003 * rnd.uniform(-1, 1) - .0012 * abs(x) ** 6 for i, x in enumerate(np.linspace(-1, 1, nu))])[:, None]
    X = U * wick_w / 2; Zw = -.004 + (zt + .004) * Vv + top * Vv; Y = .0002 * np.sin(U * 9 + Vv * 3)
    ch = ss(zt - .0062, zt - .0004, Zw)
    B.sheet(np.stack([X + c[0], Y + c[1], Zw + z], -1), .0026 * s, M['wick'], soot=ch)
    # coronet of sprung leaves that grips the chimney
    for k in range(prongs):
        a0 = TAU * (k + .5) / prongs; tw = rnd.uniform(-.0006, .0006); hh = rnd.uniform(-.0005, .0005)
        v = np.linspace(0, 1, 12); u = np.linspace(-1, 1, 5)
        zz = (.0345 + v * (.0175 + hh / s)) * s; rr = (.0296 + .0012 * np.sin(v * math.pi) - .0012 * ss(.45, .8, v) + .0024 * ss(.8, 1, v) + tw * v) * s
        wd = (.0050 * (1 - .22 * v) * np.sqrt(np.clip(1 - ((v - .80) / .205).clip(0) ** 2, 0, 1)) + .00015) * s
        Q = np.zeros((5, 12, 3))
        for i in range(5):
            ang = a0 + u[i] * wd / rr; Q[i] = np.stack([rr * np.cos(ang) + c[0], rr * np.sin(ang) + c[1], zz + z], -1)
        B.sheet(Q, .0007 * s, m, soot=.12 * np.broadcast_to(v, (5, 12)))
    # wick winder
    d = np.array([math.cos(wheel), math.sin(wheel), 0]); o = np.array(C) + [0, 0, .0278 * s]
    B.tube([o + d * .021 * s, o + d * .032 * s, o + d * .0445 * s], .0013 * s, m, seg=10)
    B.tube([o + d * .0262 * s, o + d * .0292 * s], .0026 * s, m, seg=14)
    q = P([(.0002, -.0013), (.0076, -.0013, .0005), (.0088, -.0010, .0004), (.0088, .0010, .0004), (.0076, .0014, .0005), (.0050, .0007, .0005), (.0032, .0010, .0004), (.0002, .0012)])
    th = np.linspace(0, TAU, 96, endpoint=False); n1 = np.array([-d[1], d[0], 0]); n2 = np.array([0, 0, 1.]); G_ = np.zeros((96, len(q), 3))
    for i, a in enumerate(th):
        r = q[:, 0] * (1 + .028 * np.sign(math.cos(24 * a)) * (q[:, 0] > .0085 * s))
        G_[i] = o + d * .0452 * s + np.outer(r * math.cos(a), n1) + np.outer(r * math.sin(a), n2) + np.outer(q[:, 1], d)
    B.grid(G_, m, cu=True)
    return z + zt, z + .0353 * s, .0262 * s


def pierced_at(B, s, z, c, m):
    n = len(B.v); B.pierced((.0262 * s, z + .0232 * s), (.0266 * s, z + .0330 * s), 40, 2, m, t=.0006 * s, hole=.66)
    for a in B.v[n:]: a += np.array([c[0], c[1], 0])


def chimney(asset, col, parent, z, r0, H, bulge, neck, top, t=.0015, c=(0, 0), seg=96, bz=.17, nz=.44, seed=3, soot_top=1.0):
    """Blown chimney: straight foot, slight bulge round the flame, long taper, fire-polished rim."""
    B = MB()
    out = curve([(r0, 0), (r0, .045 * H), (r0 * 1.03, .075 * H), (bulge * .97, bz * .78 * H), (bulge, bz * H), (bulge * .965, bz * 1.32 * H), ((bulge + neck) / 2, (bz + nz) / 2 * H),
                 (neck, nz * H), ((neck + top) / 2, .70 * H), (top, .93 * H), (top * 1.03, H)], 5)
    d = np.gradient(out, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    inn = out - np.stack([d[:, 1], -d[:, 0]], -1) * t
    so = lambda R, Z: np.clip(soot_top * (.66 * ss(.80 * H, 1.01 * H, Z) + .20 * ss(.40 * H, .95 * H, Z)) + .10 * ss(.10 * H, 0, Z), 0, 1)
    C = (c[0], c[1], z)
    B.lathe(out, M['chimney'], seg=seg, c=C, soot=so); B.lathe(inn, M['chimney'], seg=seg, c=C, soot=so)
    for k, rr in ((-1, .00115), (0, .0010)):
        p = (out[k] + inn[k]) / 2
        th = np.linspace(0, TAU, 14, endpoint=False)
        B.lathe(np.stack([p[0] + rr * 1.0 * np.cos(th), p[1] + rr * .9 * np.sin(th)], -1), M['rim'], seg=seg, c=C, closed=True)
    o = B.build(asset + '__glass', col, wob=.0005, wobscale=22, seed=seed); o.parent = parent
    return o


def chain(B, p0, p1, L, w, r, mat, rot=0.0):
    """Wire links from p0 down to p1. L inside length of a link."""
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; D = np.linalg.norm(d); d /= D
    n = max(1, round(D / L)); L = D / n
    u = np.cross(d, [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
    for i in range(n):
        a = rot + (i % 2) * math.pi / 2 + .15 * math.sin(i * 2.3); s = u * math.cos(a) + v * math.sin(a); c = p0 + d * L * (i + .5)
        t = np.linspace(0, TAU, 28, endpoint=False); hl = L / 2 + r * 1.0
        x = w / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .75; y = hl * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .85
        B.tube(c + np.outer(x, s) + np.outer(y, d), r, mat, seg=9, closed=True)


def finish(asset, col, kind, fl, L, moving=(), note='', extra=None):
    bpy.context.view_layer.update()
    lo = np.full(3, 1e9); hi = -lo; tr = 0
    for o in col.objects:
        if o.type != 'MESH': continue
        o.data.calc_loop_triangles(); tr += len(o.data.loop_triangles)
        if o.name.endswith('__flame'): continue
        mw = np.array(o.matrix_world); n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        lo = np.minimum(lo, v.min(0)); hi = np.maximum(hi, v.max(0))
    d = dict(name=asset, w=round(hi[0] - lo[0], 3), d=round(hi[1] - lo[1], 3), h=round(hi[2] - lo[2], 3), min=[round(x, 3) for x in lo], max=[round(x, 3) for x in hi], tris=tr, kind=kind,
             moving=list(moving), light=dict(object=L.name, energy=L.data.energy, radius=L.data.shadow_soft_size, color=[round(x, 3) for x in L.data.color], at=[round(x, 4) for x in L.matrix_world.translation]),
             flame=dict(object=fl.name, height=round(max(v.co.z for v in fl.data.vertices), 4), at=[round(x, 4) for x in fl.matrix_world.translation], shape_keys=[k.name for k in fl.data.shape_keys.key_blocks], props=['weightless', 'power']), note=note)
    d['light']['note'] = 'Animate energy with the flame: about energy*power*(1-0.93*weightless), colour toward (0.25,0.42,1) when weightless. The light has nodes that fade it out within about 6 cm so the bare light never shows in the chimney; keep them.'
    d.update(extra or {}); INFO.append(d); print('BUILT', asset, d['w'], d['d'], d['h'], tr, flush=True)


def new(asset):
    c = bpy.data.collections.new(asset); bpy.context.scene.collection.children.link(c); return c


# ------------------------------------------------------------------ 1. brass table lamp
def table_brass():
    A = 'LMP_table_brass'; col = new(A); B = MB(); b = M['brass']
    foot = join(prof([(.0002, .004), (.050, .004, .001), (.069, .0002, .001), (.0745, .0004, .0012), (.0755, .0040, .0014), (.0745, .0076, .0014), (.0695, .0090, .001), (.0690, .0125, .001), (.0705, .0138, .0008), (.0700, .0158, .0008), (.0635, .0172, .0012)]),
                curve([(.0635, .0172), (.0600, .0205), (.0500, .0262), (.0370, .0315), (.0275, .0370), (.0240, .0410)], 5),
                prof([(.0240, .0410), (.0262, .0418, .0006), (.0268, .0434, .0006), (.0262, .0450, .0006), (.0215, .0460, .0008), (.0200, .0474, .0006)]),
                curve([(.0200, .0474), (.0155, .0525), (.0128, .0600), (.0126, .0650)], 5),
                prof([(.0126, .0650), (.0150, .0656, .0004), (.0150, .0668, .0004), (.0142, .0676, .0004)]),
                curve([(.0142, .0676), (.0185, .0705), (.0212, .0752), (.0188, .0800), (.0142, .0828)], 6),
                prof([(.0142, .0828), (.0150, .0836, .0004), (.0150, .0848, .0004), (.0130, .0856, .0005)]),
                curve([(.0130, .0856), (.0132, .0910), (.0175, .0965), (.0260, .1000)], 5),
                prof([(.0260, .1000), (.0290, .1004, .0006), (.0290, .1022, .0006), (.0272, .1030, .0006)]),
                curve([(.0272, .1030), (.0390, .1065), (.0520, .1140), (.0600, .1250), (.0622, .1330)], 7),
                prof([(.0622, .1330), (.0634, .1336, .0004), (.0638, .1352, .0005), (.0634, .1368, .0004), (.0620, .1374, .0004)]),
                curve([(.0620, .1374), (.0592, .1460), (.0520, .1560), (.0400, .1635), (.0290, .1672)], 7),
                prof([(.0290, .1672), (.0290, .1684, .0004), (.0265, .1692, .0006), (.0225, .1700, .0008), (.0195, .1725, .0008), (.0195, .1760, .0006), (.0150, .1764)]))
    B.lathe(foot, b, seg=104, soot=lambda R, Z: .20 * ss(.155, .172, Z))
    # filler cap on the shoulder
    a = -1.0; r, z = .0435, .1622; n = np.array([.42 * math.cos(a), .42 * math.sin(a), .9]); n /= np.linalg.norm(n); c = np.array([r * math.cos(a), r * math.sin(a), z])
    q = prof([(.0070, -.002), (.0082, .0010, .0004), (.0082, .0016, .0004), (.0068, .0020, .0003), (.0068, .0052, .0007), (.0050, .0060, .0006), (.0002, .0063)])
    u = np.cross(n, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(n, u); th = np.linspace(0, TAU, 80, endpoint=False)
    B.grid(np.array([c + np.outer(q[:, 0] * (1 + .03 * np.sign(math.cos(20 * t)) * ((q[:, 1] > .0025) & (q[:, 1] < .0050))) * math.cos(t), u) + np.outer(q[:, 0] * math.sin(t), v) + np.outer(q[:, 1], n) for t in th]), b, cu=True)
    zw, zs, r0 = burner(B, .1780, 1.0, wheel=-.62)
    o = B.build(A, col, wob=.0005, wobscale=16, dents=[((.058, -.026, .127), .013, (-.0011, .0005, 0)), ((-.045, -.040, .149), .010, (.0007, .0006, -.0006)), ((-.03, -.066, .006), .012, (.0004, .0012, .0008))], seed=1)
    chimney(A, col, o, zs, r0 - .0004, .420 - zs, .0335, .0212, .0182)
    fl = flame(A, col, (0, 0, zw), o, M['flame'], w=.0200, d=.0088, h=.035, wick_w=.0165, rot=.12)
    finish(A, col, 'standing', fl, light(A, col, fl, 10.0, dz=.014), note='1860s brass paraffin table lamp. Origin bottom centre.')


# ------------------------------------------------------------------ 2. pressed glass finger lamp
def finger():
    A = 'LMP_finger'; col = new(A); s = .80
    out = join(prof([(.0002, .0060), (.0280, .0050, .002), (.0385, .0006, .001), (.0430, .0004, .0010), (.0452, .0026, .0014), (.0450, .0058, .0014), (.0415, .0082, .001)]),
               curve([(.0415, .0082), (.0330, .0115), (.0230, .0165), (.0180, .0215), (.0182, .0255)], 5),
               curve([(.0182, .0255), (.0290, .0300), (.0410, .0385), (.0468, .0490), (.0480, .0570), (.0455, .0670), (.0370, .0765), (.0240, .0830), (.0172, .0860), (.0165, .0900), (.0163, .0930)], 6))
    lev = .0615
    cav = join(prof([(.0163, .0930), (.0125, .0930, .0008), (.0123, .0870, .001)]), curve([(.0123, .0870), (.0200, .0810), (.0320, .0735), (.0395, .0660), (.0410, lev + .0010), (.0398, lev)], 6), prof([(.0398, lev), (.02, lev - .0002), (.0002, lev - .0002)]))
    pr = join(out, cav); no = len(out)
    def mod(T, R, Z):
        k = np.zeros(pr.shape[0]); k[:no] = 1
        a = k * (.052 * ss(.027, .036, Z) * (1 - ss(.055, .066, Z)))               # flutes on the bowl
        f = k * .020 * (1 - ss(.0085, .017, Z)) * ss(.030, .040, R)                 # scalloped foot
        bead = k * .014 * np.exp(-((Z - .0672) / .0011) ** 2)
        return R * (1 - a * (1 - np.abs(np.cos(8 * T)) ** .7) * 1.0 - f * (1 - np.abs(np.cos(8 * T))) + bead * (np.cos(40 * T) > 0)), Z
    Gs = MB(); Gs.lathe(pr, M['pressed'], seg=192, mod=mod)
    # applied ring handle with thumb rest
    t = np.linspace(-2.62, 2.62, 34); rr = .0165; hp = np.stack([.0615 + rr * np.cos(t), 0 * t, .0520 + rr * 1.05 * np.sin(t)], -1)
    Gs.tube(hp, .0042 + .0012 * np.abs(t / 2.62) ** 4, M['pressed'], seg=16, squash=1.25)
    Gs.tube(curve([(.066, 0, .0688), (.073, 0, .0712), (.0795, 0, .0725)], 5), np.array([.0036, .0041, .0043, .0043, .0042, .0040, .0037, .0033, .0028, .0020, .0009]), M['pressed'], seg=14, squash=1.7)
    # brass
    B = MB(); b = M['burner']
    B.lathe(prof([(.0150, .0860), (.0178, .0862, .0004), (.0190, .0880, .0006), (.0190, .0925, .0006), (.0178, .0945, .0006), (.0150, .0952)]), M['brass_old'], seg=80)
    zw, zs, r0 = burner(B, .0965, s, wheel=-.75, prongs=12, wick_w=.0125, seed=5)
    # the wick hangs in the oil, curling on the floor of the bowl
    v = np.linspace(0, 1, 26); mid = curve([(0, 0, .098), (.001, .0005, .070), (-.004, .002, .052), (-.012, -.002, .0385), (-.002, -.008, .0345), (.012, -.006, .0350)], 5)
    dW = np.array([.0062, 0, 0]); W2 = np.stack([mid + np.outer(np.full(len(mid), k), [.0062, .0012, 0]) for k in np.linspace(-1, 1, 5)], 0)
    B.sheet(W2, .0020, M['wick'])
    o = B.build(A, col, wob=.0003, seed=2)
    g = Gs.build(A + '__font', col, wob=.0004, wobscale=26, seed=4); g.parent = o
    Ol = MB(); Ol.lathe(join(curve([(.0002, .0325), (.0200, .0335), (.0330, .0390), (.0400, .0480), (.0412, .0560), (.0405, lev - .0004)], 6)), M['oil'], seg=72)
    q = Ol.build(A + '__oil', col, attrs=False); q.parent = o
    chimney(A, col, o, zs, r0 - .0003, .240 - zs, .0262, .0172, .0148, t=.0013, bz=.24, nz=.56, seed=6)
    fl = flame(A, col, (0, 0, zw), o, M['flame'], w=.0162, d=.0078, h=.029, wick_w=.0130, rot=-.10)
    finish(A, col, 'standing', fl, light(A, col, fl, 6.5, dz=.0125, radius=.011, near=(.035, .054)), note='Pressed glass hand lamp, ring handle to +X, paraffin and wick visible. Origin bottom centre.')


# ------------------------------------------------------------------ 4. chamberstick
def candle(B, z0, z1, r, seed, drips, seg=132, rows=120, tilt=0.0):
    """Dripped candle standing from z0 to z1. drips: (angle, length, half width, thickness)."""
    rnd = np.random.RandomState(seed); th = np.linspace(0, TAU, seg, endpoint=False)
    top = np.zeros(seg)
    for (a, L, w, h) in drips:
        d = np.angle(np.exp(1j * (th - a))); top -= .0011 * np.exp(-(d / .35) ** 2)
    top += .0009 * np.sin(th * 2 + seed) + .0004 * np.sin(th * 5 + 1)
    v = np.linspace(0, 1, rows) ** .8; R = np.zeros((seg, rows)); Z = np.zeros((seg, rows))
    for j, t in enumerate(v):
        z = z0 + (z1 - z0) * t; Z[:, j] = z + top * t ** 6
        rr = np.full(seg, r * (1.03 - .05 * t)) + .00025 * np.sin(z * 260 + 2 * np.sin(th)) + .0002 * np.sin(3 * th + z * 90)
        for (a, L, w, h) in drips:
            ze = z1 - L; wob = .10 * math.sin(z * 120 + a * 3) + .05 * math.sin(z * 310 + a)
            d = np.angle(np.exp(1j * (th - a - wob))) * r
            s = 1 / (1 + math.exp(-(z - ze) / .0006)); bulb = math.exp(-((z - ze - w * 1.1) / (w * 1.5)) ** 2)
            rr += h * s * (.62 + .30 * math.sin(z * 150 + a * 7) * .5 + .85 * bulb) * np.exp(-(np.abs(d) / (w * (1 + .35 * bulb))) ** 2.6)
        R[:, j] = rr
    P = np.stack([R * np.cos(th)[:, None], R * np.sin(th)[:, None], Z], -1)
    # melted cup
    lip = P[:, -1:]; rows2 = []
    for (k, dz) in ((.965, .0005), (.90, .0004), (.83, -.0004), (.74, -.0016), (.60, -.0025), (.40, -.0029), (.20, -.0028), (.001, -.0022)):
        q = lip.copy(); q[..., :2] *= k; q[..., 2] = q[..., 2] * (1 - (1 - k) * .0) + dz
        if k < .8: q[..., 2] = z1 - .0008 + dz
        rows2.append(q)
    B.grid(np.concatenate([P] + rows2, 1), M['wax'], cu=True, soot=0.0)
    # twisted wick, bent over and charred
    w = curve([(0, 0, z1 - .006), (.0001, 0, z1 + .001), (.0004, .0002, z1 + .005), (.0010, .0002, z1 + .0085)], 6)
    B.tube(w, np.linspace(.00085, .00065, len(w)), M['wick'], seg=8, soot=np.broadcast_to(np.concatenate([[0], ss(z1 - .004, z1 + .0045, np.r_[w[0, 2], w[:, 2], w[-1, 2]]), [1]]), (8, len(w) + 4)))
    return (w[-1][0], w[-1][1], z1 + .0072)


def blob(B, c, r, h, mat, seed=0, seg=26):
    rnd = random.Random(seed); a, b = rnd.uniform(0, 6), rnd.uniform(0, 6)
    B.lathe(curve([(.0002, h), (r * .45, h * .92), (r * .8, h * .55), (r, h * .12), (r * 1.02, -.0006)], 4), mat, seg=seg, c=c, mod=lambda T, R, Z: (R * (1 + .16 * np.sin(2 * T + a) + .08 * np.sin(3 * T + b)), Z))


def chamberstick():
    A = 'LMP_chamberstick'; col = new(A); B = MB(); b = M['brass']
    B.lathe(prof([(.0002, .0010), (.030, .0010, .001), (.048, .0002, .001), (.054, .0004, .002), (.0700, .0095, .004), (.0755, .0140, .001), (.0772, .0150, .0009), (.0776, .0166, .0009), (.0764, .0176, .0009), (.0745, .0168, .001), (.0690, .0118, .004), (.0535, .0030, .003), (.0300, .0028), (.0215, .0030, .0008),
                  (.0205, .0052, .001), (.0190, .0058, .0008), (.0150, .0085, .002), (.0112, .0130, .002), (.0100, .0190, .003), (.0112, .0232, .001), (.0132, .0240, .0006), (.0136, .0254, .0006), (.0132, .0268, .0006), (.0126, .0280, .001), (.0128, .0540, .002), (.0140, .0562, .001), (.0212, .0582, .0010), (.0224, .0590, .0006), (.0222, .0602, .0005), (.0205, .0600, .001), (.0128, .0580, .001), (.0116, .0560, .001), (.0114, .0400)]), b, seg=112)
    # flat strap ring handle and thumb plate
    t = np.linspace(-2.75, 2.45, 40); hp = np.stack([.0935 + .0165 * np.cos(t), 0 * t, .0205 + .0165 * np.sin(t)], -1)
    B.tube(hp, .0045, b, seg=14, squash=.32, up=(0, 1, 0))
    U, V = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 14), indexing='ij'); wd = .0095 * np.sqrt(np.clip(1 - (V * 1.0) ** 4, 0, 1)) * (.55 + .45 * ss(0, .4, V)) + .0002
    B.sheet(np.stack([.0905 + V * .0260, U * wd, .0372 + .0022 * V + .0024 * U ** 2 - .0016 * np.sin(V * 3.1)], -1), .0013, b)
    drips = [(-1.9, .070, .0024, .0034), (-1.42, .041, .0019, .0027), (-2.55, .026, .0018, .0024), (.3, .078, .0025, .0036), (1.3, .046, .0021, .0027), (2.4, .060, .0023, .0031), (-.75, .019, .0017, .0022), (-1.08, .056, .0016, .0021)]
    wt = candle(B, .0420, .1420, .0106, 3, drips)
    for (a, r, s, h) in ((-1.9, .0165, .0050, .0021), (.3, .0170, .0046, .0022), (2.4, .0160, .0040, .0018), (-1.75, .044, .0052, .0014), (-1.3, .050, .0028, .0011), (.45, .036, .0040, .0014)):
        blob(B, (r * math.cos(a), r * math.sin(a), .0600 if r < .03 else .0030), s, h, M['wax_cold'], seed=int(r * 1e4))
    o = B.build(A, col, wob=.00035, wobscale=18, dents=[((-.05, -.056, .014), .013, (.0007, .0010, -.0006))], seed=7)
    fl = flame(A, col, wt, o, M['flame'], w=.0088, d=.0084, h=.030, wick_w=.0026, wick_d=.0026, kind='round', ballr=.0065)
    finish(A, col, 'standing', fl, light(A, col, fl, 4.5, dz=.0135, radius=.010, near=None), note='Brass chamberstick, ring handle to +X, dripped candle. Origin bottom centre.')


# ------------------------------------------------------------------ 6. hanging lamp
def hanging():
    A = 'LMP_hanging'; col = new(A); B = MB(); b = M['brass_old']; br = M['brass']
    zc = -.335                                                     # crown
    B.tube(curve([(0, 0, -.034), (.010, 0, -.038), (.0135, 0, -.026), (.009, 0, -.014), (.0, 0, -.009), (0, 0, .0)], 7), .0024, b, seg=12)      # ceiling hook, open side +X
    chain(B, (0, 0, -.0365), (0, 0, zc + .030), .0185, .0135, .0015, b)
    B.tube(ring_path(.0095, plane='xz', cz=zc + .0225), .0020, b, seg=12, closed=True)
    # smoke bell and crown
    B.lathe(join(prof([(.0002, .0150), (.0040, .0145, .001), (.0055, .0110, .001), (.0040, .0080, .001), (.0070, .0060, .001)]), curve([(.0070, .0060), (.0220, .0010), (.0400, -.0060), (.0500, -.0160)], 6), prof([(.0500, -.0160), (.0535, -.0175, .0006), (.0530, -.0192, .0005), (.0490, -.0180, .0006)]),
                 curve([(.0490, -.0180), (.0385, -.0080), (.0210, -.0010), (.0002, .0020)], 6)), br, seg=80, c=(0, 0, zc), soot=lambda R, Z: .9 * (Z < R * -.16 + .0015) * (1 - .5 * ss(.02, .05, R)))
    # harp: two rods down to the carrier ring
    zr = -.712; rc = .0660
    for sx in (-1, 1):
        B.tube(curve([(sx * .006, 0, zc + .009), (sx * .040, 0, zc + .004), (sx * .073, 0, zc - .020), (sx * .083, 0, zc - .065), (sx * .080, 0, zc - .20), (sx * .078, 0, zc - .30), (sx * .0735, 0, zr + .012), (sx * rc, 0, zr)], 7), .0024, b, seg=12)
        B.lathe(prof([(.0002, -.006), (.0038, -.0045, .001), (.0050, 0, .002), (.0038, .0045, .001), (.0002, .006)]), br, seg=24, c=(sx * (rc + .004), 0, zr))
    B.lathe(prof([(.0632, -.0040), (.0668, -.0040, .0006), (.0672, .0, .0006), (.0668, .0040, .0006), (.0632, .0040, .0005), (.0632, -.0040)]), b, seg=96, c=(0, 0, zr))
    # font sits in the ring
    B.lathe(join(prof([(.0002, -.800), (.0045, -.7985, .001), (.0060, -.7940, .001), (.0040, -.7900, .001), (.0070, -.7875, .001)]), curve([(.0070, -.7875), (.0200, -.7830), (.0420, -.7680), (.0580, -.7430), (.0628, -.7200), (.0628, -.7120)], 7),
                 prof([(.0628, -.7120), (.0665, -.7078, .0008), (.0668, -.7058, .0006), (.0635, -.7045, .0010)]), curve([(.0635, -.7045), (.0540, -.6950), (.0380, -.6880), (.0240, -.6850)], 6), prof([(.0240, -.6850), (.0195, -.6840, .001), (.0195, -.6790, .0006), (.0150, -.6785)])), br, seg=96)
    zw, zs, r0 = burner(B, -.6770, 1.0, wheel=-.9, seed=9)
    # shade carrier: a ring at the top of the shade and three arms
    zt = -.508; rt = .0560
    B.tube(ring_path(rt + .0035, zt + .001, 72), .0019, br, seg=10, closed=True)
    for sx in (-1, 1): B.tube([(sx * (rt + .003), 0, zt + .001), (sx * .070, 0, zt + .003), (sx * .0815, 0, zt + .001)], .0017, br, seg=8)
    o = B.build(A, col, wob=.0005, wobscale=12, dents=[((.03, -.048, -.752), .014, (-.0006, .0012, .0003))], seed=11)
    S = MB(); out = join(prof([(rt, zt + .012), (rt + .0018, zt + .010, .0006), (rt + .0005, zt + .004, .001), (rt + .001, zt)]), curve([(rt + .001, zt), (.070, zt - .012), (.100, zt - .034), (.132, zt - .062), (.153, zt - .086), (.1605, zt - .099)], 7))
    d = np.gradient(out, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; inn = out - np.stack([-d[:, 1], d[:, 0]], -1) * .0026
    S.lathe(join(out, prof([out[-1], (.1612, zt - .1013), (inn[-1][0], inn[-1][1])]), inn[::-1], [out[0]]), M['opal'], seg=128, soot=lambda R, Z: .22 * ss(zt - .02, zt + .012, Z))
    s = S.build(A + '__shade', col, wob=.0008, wobscale=9, seed=12); s.parent = o
    chimney(A, col, o, zs, r0 - .0004, .200, .0335, .0215, .0185, seed=13)
    fl = flame(A, col, (0, 0, zw), o, M['flame'], w=.0200, d=.0088, h=.034, wick_w=.0165, rot=.2)
    finish(A, col, 'hanging', fl, light(A, col, fl, 10.0, dz=.014, near=(.042, .082), floor=.006), note='Origin at the ceiling hook, hangs to z=-0.80. Swings about its origin.')


import more
more.register(globals())
ALL = [table_brass, finger, more.moderator, chamberstick, more.lantern, hanging, more.bracket, more.iron]
for f in ALL:
    if only and f.__name__ not in only: continue
    f()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + '.tmp%d.blend' % os.getpid()
bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=False, check_existing=False, relative_remap=False); os.replace(tmp, OUT)
j = OUT.replace('.blend', '.json')
if only and os.path.exists(j) and '--fresh' not in argv:
    pass
open(j + '.t', 'w').write(json.dumps(INFO, indent=1)); os.replace(j + '.t', j)
print('SAVED', OUT, [i['name'] for i in INFO])
