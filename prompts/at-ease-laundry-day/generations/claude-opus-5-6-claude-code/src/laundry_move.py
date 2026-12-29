"""The laundry through the whole film: one cloth simulation per piece, -1.5 to 60 s, pinned to the moving rope (line_move).
  sim:  blender -b -P laundry_move.py -- sim <piece> <folder> [t1]     processor only
  look: numpy file <folder>/<piece>.npy (pictures from 0 s, points, 3) int16, tenths of millimetres from <piece>.json's middle point
  L = Laundry(folder); L.draw(t)  makes or moves the meshes in Blender, with velocity for the motion blur"""
import json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import laundry, line_move
from laundry import PIECES
FPS, PRE = 60, 1.5
ROOT = os.environ.get('ATEASE', '/work/atease')
FRONT = lambda n: PIECES[n][0] < 0
OFF_AT = {'sheet7': 8.75, 'shirt4': 11.9, 'sheet6': 14.0}                 # taken off the rope by the people
CAM = None
PULL = float(os.environ.get('PULL', 60))
DRIFT = float(os.environ.get('DRIFT', 5))
KP, KR = float(os.environ.get('KP', .2)), float(os.environ.get('KR', .35))
DRAG, SLOW = float(os.environ.get('DRAG', .02)), .13                       # air: linen falls with 1.3 m/s at .01 and .13 m/s at .13; SLOW calms the start
FALL = {'sheet3': (31.12, 31.38, 1), 'sheet4': (31.55, 31.83, -1)}         # the ropes spring tight and shake two wet sheets off: first corner lets go, then the rest; side of the first corner


def camera(t):
    global CAM
    if CAM is None:
        from curve import Curve
        p = ROOT + '/flow/camera.json'
        C = json.load(open(p)); CAM = Curve([c['t'] for c in C], [c['pos'] for c in C])
    return CAM(max(0., min(60., t)))


def puff(name, t):
    """Gusts of their own: the first sheet strikes the lens at 0:00 and falls away, the second one lifts at 2.1 s to show the mint."""
    s = line_move.s5
    if name == 'sheet6': return 150. * float(s(-1.2, -.7, t) - s(-.42, -.24, t)) - PULL * float(s(.05, .35, t) - s(.75, 1.15, t)), 1.
    if name == 'sheet2': return 58. * float(s(2.0, 2.4, t) - s(3.1, 4.0, t)), 1.
    return 0., 1.


_PH = None


def flap(t, x=0.):
    """(strength 0..1, turns so far): waves that run down a cloth in strong wind. Blender's cloth has no such feedback between cloth and air."""
    global _PH
    if _PH is None:
        T = np.arange(-2., 62., 1 / 120); r = np.array([line_move.wind(max(q, 0.), 0.)[1] for q in T]); _PH = T, np.cumsum(.7 + 2.5 * np.clip((r - 35.) / 200., 0, 1)) / 120
    r = np.mean([line_move.wind(max(t + d, 0.), x)[1] for d in (-.15, 0., .15)])
    return float(line_move.s5(28., 215., r)) * (1 - .25 * float(line_move.wet(t))), float(np.interp(t, *_PH))


def pins_at(name, uv, pinned, t):
    y, x = PIECES[name][:2]
    k = laundry.SLACK[PIECES[name][2]]
    X = x + uv[pinned, 0] * k + (float(line_move.travel(max(t, 0.))) if y < 0 else 0.)
    return X


def sim(name, out, t1=60., T0=0., fall=0):                                   # fall 1: first corner lets go, 2: free, without any pin
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS
    X, F, uv, e, pinned, pin = laundry.piece(name)
    y, x, kind, w, h, _ = PIECES[name]
    S0 = laundry.start(name, X, uv, pin)
    pinned = np.array(pinned)
    z0 = uv[pinned, 1]
    PRE_, unit = PRE, 1e-4
    if fall:                                                                  # goes on from the finished simulation, half a second before the first corner lets go
        A_ = np.load(f'{ROOT}/laundry/move/{name}.npy', mmap_mode='r'); T0, PRE_, unit = FALL[name][0] - 1., 0., 4e-4
        S0 = A_[int(round(T0 * FPS))] * 1e-4 + np.array(json.load(open(f'{ROOT}/laundry/move/{name}.json'))['mid'])
        if fall == 1: t1 = FALL[name][1]
        else:
            A_ = np.load(out.replace('fall2', 'fall1') + f'/{name}.npy', mmap_mode='r'); S0 = A_[-1] * unit + np.array(json.load(open(out.replace('fall2', 'fall1') + f'/{name}.json'))['mid']); T0 = FALL[name][1]; pinned = pinned[:0]; z0 = uv[pinned, 1]
        t1 = t1 - T0
    me = bpy.data.meshes.new(name); me.from_pydata(S0.tolist(), [], F.tolist()); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    g = ob.vertex_groups.new(name='pin'); g.add([int(i) for i in pinned], 1., 'REPLACE')
    basis = ob.shape_key_add(name='Basis')
    flat = ob.shape_key_add(name='flat'); flat.data.foreach_set('co', X.astype('f').ravel()); flat.value = 0.
    c = ob.modifiers.new('c', 'CLOTH'); s = c.settings
    s.rest_shape_key = flat
    area = .5 * np.linalg.norm(np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]), axis=1).sum()
    m0 = float(max(.0002, (.17 if kind == 'cloth' else .24) * area / len(X)))
    s.quality, s.time_scale, s.mass = 7, 1., m0
    s.tension_stiffness, s.compression_stiffness = 20, 12
    s.shear_stiffness, s.bending_stiffness = 3, (.012 if kind == 'cloth' else .06)
    s.tension_damping = s.compression_damping = 2; s.shear_damping, s.bending_damping = 2, .3
    s.air_damping, s.vertex_group_mass = SLOW, '' if fall == 2 else 'pin'       # linen: falls flat with about 1.6 m/s
    cs = c.collision_settings
    cs.use_self_collision, cs.self_distance_min, cs.collision_quality = True, .006, 2
    n = int(round((t1 + PRE_) * FPS)) + 1
    c.point_cache.frame_start, c.point_cache.frame_end = 1, n
    sc.frame_start, sc.frame_end = 1, n
    seed = sum(map(ord, name)); W = []
    for kind_, nz, sz in (('WIND', .8, 0), ('TURBULENCE', .6, 1.1), ('TURBULENCE', .5, .4), ('WIND', .3, 0), ('FORCE', 0., 0)):
        bpy.ops.object.effector_add(type=kind_, location=(0, 12, laundry.ZL), rotation=(math.radians(90), 0, math.radians(-12)))
        o = bpy.context.object; f = o.field; f.noise, f.seed, f.strength = nz, seed % 90 + 1, 0.
        if sz: f.size, f.flow = sz, 0.
        if kind_ == 'FORCE':                                                  # keeps cloth off the lens
            f.falloff_type, f.use_max_distance, f.distance_max, f.falloff_power = 'SPHERE', True, 1.0, 0.
        W.append(o)
    mid = np.array([x, y - line_move.OFF, 8.])
    N = len(X); P = np.lib.format.open_memmap(f'{out}/{name}.npy', 'w+', np.int16, (int(round(t1 * FPS)) + 1, N, 3))
    T = (np.arange(n) / FPS - PRE_ + T0); K = np.arange(1, n + 1, dtype=float); t0 = time.time()
    # the pins ride on the rope: one keyed empty and hook per pinned point, before the cloth
    pos = np.zeros((n, len(pinned), 3))
    for i, t in enumerate(T):
        X_ = pins_at(name, uv, pinned, t); a, b = line_move.strand(X_, y, max(t, 0.))
        pos[i] = np.stack([X_, a, b + z0], 1)
    if fall:
        ta, tb, side_ = FALL[name]; first = uv[pinned, 0] * side_ > w * .3; tau = np.maximum(T - ta, 0.)
        if fall == 1: pos[:, first, 2] -= (np.minimum(3.2 * tau ** 2, 1.2))[:, None]
        if fall == 1: pos[:, first, 0] -= side_ * np.minimum(1.3 * tau ** 2, .6)[:, None]
        H = np.load(ROOT + '/laundry/ground.npz'); gx, gy, gz = H['x'], H['y'], H['z']; a, b = len(gx), len(gy)
        gm = bpy.data.meshes.new('ground'); gm.from_pydata([(gx[i], gy[j], gz[i, j]) for i in range(a) for j in range(b)], [], [(i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1, i * b + j + 1) for i in range(a - 1) for j in range(b - 1)])
        go = bpy.data.objects.new('ground', gm); sc.collection.objects.link(go); go.modifiers.new('c', 'COLLISION'); go.collision.thickness_outer, go.collision.cloth_friction, go.collision.damping = .03, 25., .9
        cs.use_collision, cs.distance_min = True, .02
        if 'noground' in os.environ.get('TRY', ''): bpy.data.objects.remove(go); cs.use_collision = False
        if 'noself' in os.environ.get('TRY', ''): cs.use_self_collision = False
        if 'norest' in os.environ.get('TRY', ''): s.rest_shape_key = None
    k = line_move.s5(0, 4 if fall else 40, np.arange(n))[:, None, None]; pos = S0[pinned][None] * (1 - k) + pos * k

    def curves(idb, path, V, count):
        idb.animation_data_create()
        if not idb.animation_data.action: idb.animation_data.action = bpy.data.actions.new(name + path)
        for q in range(count):
            idb.keyframe_insert(path, index=q, frame=1) if count > 1 else idb.keyframe_insert(path, frame=1)
        act = idb.animation_data.action
        fc = [f for f in (act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]) if f.data_path.endswith(path)]
        for q, f in enumerate(sorted(fc, key=lambda f: f.array_index)):
            f.keyframe_points.add(n - len(f.keyframe_points)); f.keyframe_points.foreach_set('co', np.stack([K, V[:, q] if V.ndim > 1 else V], 1).ravel()); f.keyframe_points.foreach_set('interpolation', [1] * n); f.update()
    for j, v in enumerate(pinned):
        h = bpy.data.objects.new(f'h{j}', None); sc.collection.objects.link(h); h.location = S0[v]
        bpy.context.view_layer.update()
        mo = ob.modifiers.new(f'h{j}', 'HOOK'); mo.object = h; mo.vertex_indices_set([int(v)]); mo.matrix_inverse = h.matrix_world.inverted(); mo.falloff_type = 'NONE'
        curves(h, 'location', pos[:, j], 3)
        while ob.modifiers.find(mo.name) > j: bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_move_up(modifier=mo.name)
    A = np.array([line_move.wind(max(t, 0.), float(pos[i, :, 0].mean()) if len(pinned) else x) for i, t in enumerate(T)]); q = np.array([puff(name, t)[0] for t in T]); side = puff(name, 0.)[1]
    A = np.stack([KP * A[:, 0] - KP * 40., KR * A[:, 1]], 1).clip(2., None)       # calm air hardly lifts it, the gust blows it flat
    if name == 'sheet6': A[(T > -.1) & (T < 1.6), 0] *= .25
    wt = np.array([float(line_move.wet(t)) for t in T])
    W[3].location.y, W[3].rotation_euler.x = 12 * side, math.radians(90 * side)
    dr = SLOW + (DRAG - SLOW) * line_move.s5(*((1.5, 2.3) if name == 'sheet6' else (-.5, .3)), T) if not fall else np.full(n, DRAG if fall == 1 else .006)
    if fall == 2: A = 2. + (A - 2.) * (.1 + .9 * np.exp(-(T - T0) / .3))[:, None]          # a loose cloth goes with the wind, it no longer blows past it
    for w_, v in ((W[0], A[:, 0]), (W[1], A[:, 1]), (W[2], A[:, 1] * .6), (W[3], q), (W[4], np.where(T > (.95 if name == 'sheet6' else .1), 26., 0.))): curves(w_, 'field.strength', v, 1)
    D = np.cumsum(.5 + DRIFT * np.clip((A[:, 1] / KR - 30.) / 220., 0., 1.)) / FPS             # eddies travel with the wind, down the cloth and along the line: it flaps
    curves(W[1], 'location', np.stack([0 * D, 12 - .5 * D, laundry.ZL - .85 * D], 1), 3); curves(W[2], 'location', np.stack([-.9 * D, 12 + 0 * D, laundry.ZL - .45 * D], 1), 3)
    curves(W[4], 'location', np.array([camera(t) for t in T]), 3)
    curves(ob, 'modifiers["c"].settings.mass', m0 * (1 + .9 * wt), 1); curves(ob, 'modifiers["c"].settings.air_damping', dr * (1 + .3 * wt), 1)
    if 'nowind' in os.environ.get('TRY', ''):
        for w_ in W: bpy.data.objects.remove(w_)
    for i in range(1, n + 1):
        t = T[i - 1]; sc.frame_set(i); j = int(round((t - T0) * FPS))
        if j >= 0:
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh()
            q_ = np.empty(N * 3, 'f'); m.vertices.foreach_get('co', q_); ev.to_mesh_clear()
            sh = np.array([float(line_move.travel(max(t, 0.))) if y < 0 else 0., 0, 0])
            P[j] = np.clip((q_.reshape(-1, 3) - mid - sh) / unit, -32767, 32767).astype(np.int16)
        if i % 300 == 0: print(f'{name} {t:.1f} s after {time.time() - t0:.0f} s', flush=True)
    P.flush(); json.dump(dict(mid=mid.tolist(), front=y < 0, unit=unit, t0=T0), open(f'{out}/{name}.json', 'w'))
    Q = P[::6].astype(float) * unit; v = np.abs(np.diff(P[:, ::7].astype(float), axis=0)).max((1, 2)) * unit * FPS
    print('MOVE', name, 'points', N, 'seconds', round(time.time() - t0), 'reach y', Q[..., 1].min().round(2), Q[..., 1].max().round(2), 'z', Q[..., 2].min().round(2), Q[..., 2].max().round(2), 'fastest', v.max().round(1), 'at', round(int(v.argmax()) / FPS, 2), 'clipped', int((np.abs(P) >= 32767).sum()))


class Laundry:
    def __init__(s, folder=None, wet=0., mats=True, names=None):
        s.F = folder or ROOT + '/laundry/move'; s.D, s.ob = {}, {}
        s.falls = {}
        for n in FALL:
            f = f'{ROOT}/laundry/fall/{n}.npy'
            if os.path.exists(f[:-3] + 'json'): j = json.load(open(f[:-3] + 'json')); s.falls[n] = np.load(f, mmap_mode='r'), j['t0'], j['unit']
        s.col = bpy.data.collections.new('LAUNDRY'); bpy.context.scene.collection.children.link(s.col)
        for n in names or PIECES:
            f = f'{s.F}/{n}.npy'
            if not os.path.exists(f): print('MISSING laundry', n); continue
            j = json.load(open(f[:-3] + 'json')); X, T, uv, e, pinned, pin = laundry.piece(n)
            s.R = getattr(s, 'R', {}); s.R[n] = uv[:, 0].copy(), -uv[:, 1].clip(None, 0.), (sum(map(ord, n)) * .37) % 1.
            s.D[n] = np.load(f, mmap_mode='r'), np.array(j['mid']), j['front'], pin, pinned, T
            me = bpy.data.meshes.new('l_' + n); me.from_pydata(X.tolist(), [], T.tolist()); me.polygons.foreach_set('use_smooth', [True] * len(T))
            a = me.attributes.new('uvm', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.concatenate([uv, np.zeros((len(uv), 1))], 1).astype('f').ravel())
            a = me.attributes.new('edge', 'FLOAT', 'POINT'); a.data.foreach_set('value', e.astype('f'))
            me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
            c = PIECES[n][5]
            if mats: me.materials.append(laundry.linen('linen_%02x%02x%02x' % tuple(int(round(k * 255)) for k in c[:3]), c, wet))
            o = s.ob[n] = bpy.data.objects.new('l_' + n, me); s.col.objects.link(o)

    def at(s, n, t):
        if n in s.falls and t > s.falls[n][1]:                                # two sheets are shaken off when the ropes spring tight
            q = s.falls[n]; w = float(line_move.s5(q[1], q[1] + .45, t)); Q = s.read(q[0], q[2], (t - q[1]) * FPS) + s.D[n][1]
            return Q if w >= 1 else Q * w + (1 - w) * s.held(n, t)
        return s.held(n, t)

    def held(s, n, t):
        P, mid, front, *_ = s.D[n]
        return s.read(P, 1e-4, t * FPS) + mid + np.array([(float(line_move.travel(t)) if front else 0.) + (.11 if n == 'pillow1' else 0.), 0, 0])      # pillow1: room for the Ox's jaws at 47.6

    def read(s, P, unit, k):
        k = min(max(k, 0.), len(P) - 1.001); i = int(k); x = k - i
        i0, i3 = max(i - 1, 0), min(i + 2, len(P) - 1)
        a, b, c, d = (P[q].astype(np.float32) for q in (i0, i, min(i + 1, len(P) - 1), i3))
        Q = b + .5 * x * (c - a + x * (2 * a - 5 * b + 4 * c - d + x * (3 * (b - c) + d - a)))
        return Q * unit

    def draw_at(s, t, T0):                                                   # tests that start later in the film
        for n, o in s.ob.items():
            Q = s.at(n, t - T0); Q[:, 0] += (float(line_move.travel(t)) - float(line_move.travel(t - T0))) if s.D[n][2] else 0.
            F = s.D[n][5]; c = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); N = np.stack([np.bincount(F.ravel(), np.repeat(c[:, i], 3), len(Q)) for i in range(3)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            Q = Q + N * s.ripple(n, t)[:, None]
            o.data.vertices.foreach_set('co', Q.astype('f').ravel()); o.data.update()

    def ripple(s, n, t):
        """metres along the normal"""
        x0 = PIECES[n][1] + (float(line_move.travel(t)) if s.D[n][2] else 0.); E, ph = flap(t, x0); u, d, r = s.R[n]; k = r * 6.283; q = 6.283
        a = (.006 + .085 * E) * (1 + .35 * np.sin(1.9 * t + k)) * np.minimum(d, 1.9) ** 1.35 / 1.9 ** .6
        w = np.sin(q * (d / 1.25 - ph + .22 * u + r)) + .42 * np.sin(q * (d / .7 - 1.63 * ph - .55 * u + 2.3 * r)) + .5 * u * np.sin(q * (u * .55 + 1.21 * ph + 1.7 * r))
        return a * w

    def pins(s, n, t):
        return s.at(n, t)[s.D[n][3]]

    def draw(s, t, skip=()):
        e = .25 / FPS
        for n, o in s.ob.items():
            gone = n in skip or t >= OFF_AT.get(n, 99.)
            if o.hide_render != gone or o.hide_viewport != gone: o.hide_render = o.hide_viewport = gone
            if gone: continue
            a, b, Q, F = s.at(n, t - e), s.at(n, t + e), s.at(n, t), s.D[n][5]; me = o.data
            c = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); N = np.stack([np.bincount(F.ravel(), np.repeat(c[:, i], 3), len(Q)) for i in range(3)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            a, b, Q = a + N * s.ripple(n, t - e)[:, None], b + N * s.ripple(n, t + e)[:, None], Q + N * s.ripple(n, t)[:, None]
            me.vertices.foreach_set('co', Q.astype('f').ravel()); me.attributes['velocity'].data.foreach_set('vector', ((b - a) / (2 * e)).astype('f').ravel()); me.update()


if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:]
    if q[0] == 'sim':
        os.makedirs(q[2], exist_ok=True); sim(q[1], q[2], float(q[3]) if len(q) > 3 else 60., float(q[4]) if len(q) > 4 else 0., 1 if 'fall1' in q[2] else 2 if 'fall2' in q[2] else 0)
