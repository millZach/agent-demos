"""Crash Test: puts everything together and renders any moment of the film.
WHO=crash-film tools/b src/film.py -- --at 10.5 [--res 1920x1080 --spp 96 --out out/test] [--gray] [--frac frac_proxy --parts proxy]
WHO=crash-film tools/b src/film.py -- --t0 8 --t1 12 --fps 30 --out out/prev1"""
import sys; sys.path[:0] = ['/work/crash/src', '/work/crash/frac', '/work/crash/look', '/work/crash/soft']
from kit import *
import argparse, json, importlib, traceback, clock as ck, cam as camera
A = argparse.ArgumentParser(); A.add_argument('--at', type=float, nargs='*'); A.add_argument('--t0', type=float); A.add_argument('--t1', type=float); A.add_argument('--fps', type=int, default=60); A.add_argument('--every', type=int, default=1); A.add_argument('--first', type=int, default=0)
A.add_argument('--res', default='1280x720'); A.add_argument('--spp', type=int, default=64); A.add_argument('--noise', type=float, default=.03); A.add_argument('--out', default='out/test'); A.add_argument('--gray', action='store_true'); A.add_argument('--parts', nargs='*', default=['body', 'mech', 'cabin', 'dummy']); A.add_argument('--frac', default='frac')
A.add_argument('--redo', action='store_true'); A.add_argument('--quality', type=int, default=92, help='of the JPEG pictures, final 98'); A.add_argument('--noblur', action='store_true', help='way back without motion blur'); A.add_argument('--exr', action='store_true'); A.add_argument('--only', nargs='*'); A.add_argument('--cam', default='', help='x,y,z,tx,ty,tz,lens instead of the film camera'); A.add_argument('--nohall', action='store_true'); A.add_argument('--bounces', type=int, default=16); A.add_argument('--keep', action='store_true', help='keep the scene on the card between pictures (faster, to be compared)'); A = A.parse_args(sys.argv[sys.argv.index('--') + 1:])
frames = [round(t * A.fps) for t in A.at] if A.at else [f for f in range(math.ceil(A.t0 * A.fps - 1e-6), math.ceil(A.t1 * A.fps - 1e-6)) if f % A.every == A.first]
OUT = f'{ROOT}/{A.out}'; os.makedirs(OUT, exist_ok=True); EXT = '.exr' if A.exr else '.jpg'
if not A.redo: frames = [f for f in frames if not os.path.exists(f'{OUT}/{f:05d}{EXT}')]
if not frames: print('nothing to do'); sys.exit(0)
SW0, SW1 = float(os.environ.get('WHOLE', 1.5)), 41.88                                  # between these moments the car is made of pieces, outside of them it is one whole car
SHUT = .5 * min(1, A.fps / 30); HB = SHUT / 2 / A.fps; BL0 = ck.REL; blurs = lambda t: BL0 < t < SW1 and not A.noblur          # on the way back things move up to 45 pixels from picture to picture: blurred along the real path. HB = half the exposure
try: import mats; mats_ok = not A.gray
except Exception as e: mats_ok = False; print('no look/mats.py yet:', e)
TINT = dict(steel=(.50, .10, .10), glass=(.45, .60, .66), wood=(.46, .30, .16), ice=(.62, .72, .80), butter=(.80, .68, .32), rubber=(.52, .07, .09), body=(.5, .5, .5), hall=(.42, .42, .42))
def clay(zone, name=''):
    k = 'clay_' + zone + ('_' + name if name in ('window', 'dummy_yellow', 'tire', 'chrome', 'paint_white') else ''); m = bpy.data.materials.get(k)
    if m: return m
    m = bpy.data.materials.new(k); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); c = np.array(TINT[zone])
    if name == 'dummy_yellow': c = np.array((.75, .5, .08))
    if name == 'tire': c = c * .35
    if name in ('chrome', 'paint_white'): c = c * .5 + .4
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .5
    if name == 'window' or zone == 'glass' and name != 'tire': b.inputs['Alpha'].default_value = .35 if name == 'window' else .62
    return m
def material(name, zone=None):
    name = name.split('.')[0]; stay = name.endswith('!stay'); name = name.replace('!stay', '')
    if A.gray or not mats_ok: return clay(zone or 'body', name) if A.gray else mat(name)
    try: return mats.base(name) if zone is None else mats.turn(name, zone, stay=True) if stay else mats.turn(name, zone)
    except Exception: traceback.print_exc(); return mat(name)
def attr(me, name, kind, dom, data, field): a = me.attributes.get(name) or me.attributes.new(name, kind, dom); a.data.foreach_set(field, np.ascontiguousarray(data, np.float32).ravel()); return a
class Moving:
    """a mesh whose vertices are written anew for every picture"""
    def __init__(s, name, V, T, mi, mats_, zone, N=None, cut=None, rnd=None):
        s.name, s.zone, s.rest, s.n = name, zone, np.asarray(V, np.float32), len(V); me = s.me = bpy.data.meshes.new(name); o = s.o = bpy.data.objects.new(name, me); CAR.objects.link(o)
        me.vertices.add(s.n); me.vertices.foreach_set('co', s.rest.ravel()); m = len(T); me.loops.add(m * 3); me.loops.foreach_set('vertex_index', np.ascontiguousarray(T, np.int32).ravel()); me.polygons.add(m); me.polygons.foreach_set('loop_start', np.arange(m, dtype=np.int32) * 3)
        for k in mats_: me.materials.append(material(k, zone))
        me.polygons.foreach_set('material_index', np.ascontiguousarray(mi, np.int32)); me.polygons.foreach_set('use_smooth', np.ones(m, bool)); me.update(calc_edges=True)
        attr(me, 'rest', 'FLOAT_VECTOR', 'POINT', s.rest, 'vector')
        if cut is not None: attr(me, 'cut', 'FLOAT', 'POINT', cut, 'value')
        if rnd is not None: attr(me, 'rnd', 'FLOAT', 'POINT', rnd, 'value')
        s.N = N is not None
        if s.N: attr(me, 'custom_normal', 'FLOAT_VECTOR', 'POINT', N, 'vector')
        s.N0, s.still = N, True
    def rigid(s, t):
        if not s.still: s.me.attributes['position'].data.foreach_set('vector', s.rest.ravel()); s.N and s.me.attributes['custom_normal'].data.foreach_set('vector', s.N0.ravel()); s.me.update(); s.still = True
        s.o.location.x = float(ck.drive(t))
    def speed(s, v):
        """Cycles blurs every point along the attribute 'velocity' (metres per second)"""
        if v is None and 'velocity' not in s.me.attributes: return
        attr(s.me, 'velocity', 'FLOAT_VECTOR', 'POINT', np.broadcast_to(np.float32(0 if v is None else v), (s.n, 3)), 'vector')
    def write(s, P, N=None):
        s.o.location.x = 0; s.me.attributes['position'].data.foreach_set('vector', np.ascontiguousarray(P, np.float32).ravel())
        if N is not None: s.me.attributes['custom_normal'].data.foreach_set('vector', np.ascontiguousarray(N, np.float32).ravel())
        s.me.update(); s.me.update_tag(); s.still = False
def rate(f, t):
    """metres per film second of every point, over the time the shutter is open"""
    a, b = f(t - HB), f(t + HB); return None if a is None or b is None else (np.asarray(b, np.float32) - np.asarray(a, np.float32)) / np.float32(2 * HB)
def ride(p, wheel, t):
    """the rebound: points in the car's own space -> world, with the drive, the hop, the tilt and the springs of Whole.pose. wheel: 0 body, 1 front wheel, 2 rear wheel (the wheels are locked while it skids)"""
    dz, pitch = ck.spring(t); h = ck.hop(t); a = pitch + .10 * h; c, k = math.cos(a), math.sin(a); d = float(ck.drive(t)); x, z = p[:, 0] - 4.162, p[:, 2] - .355; q = np.array(p, np.float32); q[:, 0] = 4.162 + c * x + k * z + d; q[:, 2] = .355 - k * x + c * z + dz + h
    w = wheel > 0; q[w] = p[w]; q[w, 0] += d; q[w, 2] += h + (4.162 - .86) * math.sin(.10 * h) * (wheel[w] == 1); return q
def film(way, part, t):
    """way(scene second) -> world points of a part in the slow clock of the pieces; here they get the car's real motion at film second t"""
    q = float(ck.W(t)); P = way(q); return P if t <= ck.REL else ride(P - np.array([float(ck.D(q)), 0, 0], np.float32), part.wheel, t)
class Broken:                                           # glass, wood, ice
    def __init__(s, zone):
        import move; z = s.z = move.Zone(zone, A.frac); s.zone = zone; r = rng(zone).random(z.n); names = list(z.J['mats']); mi = z.mat.astype(np.int32)
        s.m = Moving(zone, z.V, z.T, mi, names, zone, z.N, (z.cls >= 3).astype(np.float32), r[z.frag]); s.t0 = min(z.tc1.min(), z.ta.min(), z.first) - .05; P, N = z.at(s.t0 - .1); s.m.rest = P - np.array([float(ck.D(s.t0 - .1)), 0, 0], np.float32); s.m.still = False; mv = np.array([dict(L=0, wheel_F=1, wheel_R=2).get(str(o['mover'])[:7], 0) for o in z.J['objects']]); s.wheel = mv[z.obj][z.frag]
    def compute(s, t):
        if t < s.t0: return None
        P, N = s.z.at(float(ck.W(t))); return film(lambda q: P, s, t), N, rate(lambda q: film(lambda k: s.z.at(k)[0], s, q), t) if blurs(t) else None          # numbers only: runs beside the drawing of the picture before
    def apply(s, t, d): s.m.rigid(t) if d is None else s.m.write(*d[:2]); s.m.speed(None if d is None else d[2])
class Cached:                                           # steel, butter, rubber: simulated
    def __init__(s, zone):
        c = os.path.realpath(f'{ROOT}/cache/{zone}')                # a link that can be switched to a newer run: all four files from the same one
        d = np.load(f'{c}/mesh.npz', allow_pickle=True); s.zone = zone; s.T = np.load(f'{c}/t.npy'); s.P = np.load(f'{c}/pos.npy', mmap_mode='r'); p = f'{c}/strain.npy'; s.S = np.load(p, mmap_mode='r') if os.path.exists(p) else None
        mt, mn = d['mat'].copy(), [str(k) for k in d['mats']]
        if zone == 'steel': mt[np.isin(d['part'], [i for i, k in enumerate(d['parts']) if str(k).startswith('lamp_face')]) & (mt == mn.index('chassis'))] = mn.index('paint_red')          # the panel behind the headlamps shows its other side at the rim of the fender: painted too
        s.m = Moving(zone, d['rest'], d['tris'], mt, mn, zone, d['nrm0'] if 'nrm0' in d else d['nrm'] if 'nrm' in d else None); s.rest = d['rest']; s.sh = None
        if 'nrm0' in d: from soft import Shade; s.sh = Shade(d)          # normals of the original parts, turned along with the surface
        attr(s.m.me, 'strain', 'FLOAT', 'POINT', np.zeros(len(s.rest)), 'value')
        pn = [str(k) for k in d['parts']]; w = np.array([(1 if zone == 'steel' else 2) if k.split('_')[0] in ('tire', 'wheelcover', 'rim', 'drum') and k[-2:] in ('FL', 'FR', 'RL', 'RR') else 0 for k in pn])[d['part']]; s.wheel = np.zeros(len(s.rest), int); s.wheel[d['tris'].ravel()] = np.repeat(w, 3)
        # the simulation wrote its states up to 0.02 ms too early or too late, that is 0.3 mm at 56 km/h: a hairline that opened and closed between steel and glass. Taken out while the border still stands
        s.lag = None
        if zone == 'steel': b = np.nonzero(np.abs(s.rest[:, 0] - ck.ZONE['steel'][2]) < 5e-4)[0]; s.lag = np.array([np.median(np.asarray(s.P[i])[b, 0] - s.rest[b, 0]) - float(ck.D(x)) - 1e-4 if x < 6.8 else 0. for i, x in enumerate(s.T)], np.float32); s.lag *= np.float32(1 - ck.smooth((s.T - 6.2) / .5))
        # way back for steel: every region runs its own history backwards, a little out of step
        s.k = None
    def sample(s, t):
        i = int(np.clip(np.searchsorted(s.T, t, side='right') - 1, 0, len(s.T) - 2)); k = float(np.clip((t - s.T[i]) / max(s.T[i + 1] - s.T[i], 1e-6), 0, 1)); a, b = np.asarray(s.P[i], np.float32), np.asarray(s.P[i + 1], np.float32); st = None if s.S is None else (s.S[i] * (1 - k) + s.S[i + 1] * k) / 255.; P = a * (1 - k) + b * k
        if s.lag is not None: P[:, 0] -= s.lag[i] * (1 - k) + s.lag[i + 1] * k
        return P, st
    def compute(s, t):
        if t < s.T[0]: return None
        u = float(ck.W(t))
        if u > s.T[-1] and s.zone != 'steel':                                    # already whole again: it only rides along
            if t >= SW1: return None
            home = lambda q: ride(s.rest, s.wheel, q); return home(t), np.zeros(len(s.rest), np.float32), s.sh(s.rest) if s.sh else None, rate(home, t) if blurs(t) else None
        way = lambda q: s.unfold(q) if s.zone == 'steel' and u > 40 else s.sample(min(q, s.T[-1])) if q <= s.T[-1] else (s.rest + np.array([float(ck.D(q)), 0, 0], np.float32), None); P, st = way(u); return film(lambda q: P, s, t), st, s.sh(P) if s.sh else None, rate(lambda q: film(lambda k: way(k)[0], s, q), t) if blurs(t) else None
    def apply(s, t, d):
        s.m.speed(None if d is None else d[3])
        if d is None: s.m.rigid(t); return
        s.m.write(d[0], d[2]); d[1] is not None and attr(s.m.me, 'strain', 'FLOAT', 'POINT', d[1], 'value')
    def unfold(s, t):
        """steel pops out dent by dent: patches of the skin run back through their own folding with different timing and a small overshoot"""
        if s.k is None:
            r = rng('dents'); c = s.rest[r.integers(0, len(s.rest), 90)]; d = np.full(len(s.rest), 9e9, np.float32); s.k = np.zeros(len(s.rest), np.float32); j = np.zeros(len(s.rest), int)
            for i, q in enumerate(c): e = ((s.rest - q) ** 2).sum(1); m = e < d; d[m] = e[m]; j[m] = i
            s.k = r.random(90).astype(np.float32)[j]; s.d = np.sqrt(d); s.key = np.array([np.interp(x, ck._KX[:2], [1.5, 8.0]) for x in np.linspace(0, 1.3, 14)])
        x = s.rest[:, 0]; end = np.interp(x, np.asarray(ck._KX), [47.5, 46.2, 44.9, 43.4, 42.2, 40.9]) - .30 * s.k - .02; dur = 1.15 - .35 * s.k; q = np.clip((t - (end - dur)) / dur, 0, 1); q = q * q * (3 - 2 * q)            # 0 folded, 1 straight
        tE = s.T[-2] if s.T[-1] - s.T[-2] > 1 else s.T[-1]; tau = tE + (1.45 - tE) * q;          # tE: the moment from which the wreck stands still
        F = np.asarray(s.T); i = np.clip(np.searchsorted(F, tau, side='right') - 1, 0, len(F) - 2); P = np.empty_like(s.rest); st = np.zeros(len(P), np.float32); home = s.rest + np.array([float(ck.D(t)), 0, 0], np.float32); sh = lambda tt: np.float32(ck.D(tt))
        for a in np.unique(i):
            m = i == a; w = ((tau[m] - F[a]) / max(F[a + 1] - F[a], 1e-6)).astype(np.float32)[:, None]; p0, p1 = np.asarray(s.P[a], np.float32)[m], np.asarray(s.P[a + 1], np.float32)[m]; P[m] = p0 * (1 - w) + p1 * w
            if s.S is not None: st[m] = (np.asarray(s.S[a])[m] * (1 - w[:, 0]) + np.asarray(s.S[a + 1])[m] * w[:, 0]) / 255.
        # shape relative to the car, then carried along by the car as it leaves
        car = P - np.stack([ck.D(tau), np.zeros(len(P)), np.zeros(len(P))], 1).astype(np.float32); world = P * (1 - q[:, None]) + (car + np.array([float(ck.D(t)), 0, 0], np.float32)) * q[:, None]; e = ck.smooth((q - .8) / .2)[:, None]; return (world * (1 - e) + home * e).astype(np.float32), st * (1 - q)
class Whole:
    """the undamaged car: real objects with real motion, so motion blur works"""
    def __init__(s):
        s.body = bpy.data.objects.new('car_body', None); s.root = bpy.data.objects.new('car_root', None); s.wheels = {}; s.head = bpy.data.objects.new('car_head', None); s.objs = []
        for e in (s.root, s.body, s.head): CAR.objects.link(e)
        s.body.parent = s.root; s.head.parent = s.body; ax = dict(wheel_FL=(.86, -.775), wheel_FR=(.86, .775), wheel_RL=(4.162, -.775), wheel_RR=(4.162, .775)); s.pivot = np.array([2.615, -.38, 1.112])
        p = f'{ROOT}/notes/head_pivot.json'
        if os.path.exists(p): s.pivot = np.array(json.load(open(p)))
        for k, (x, y) in ax.items(): e = bpy.data.objects.new(k, None); CAR.objects.link(e); e.parent = s.root; e.location = (x, y, .355); e.rotation_mode = 'XYZ'; s.wheels[k] = e
        s.head.location = s.pivot; s.head.rotation_mode = 'XYZ'
        for p in A.parts:
            if not os.path.exists(f'{ROOT}/parts/{p}.blend'): continue
            for o in list(load(p, CAR).all_objects):
                if o.get('group') == 'valvegear': bpy.data.objects.remove(o, do_unlink=True); continue          # left in the scene it would stand still in the hall while the car moves
                if o.type != 'MESH': continue
                o['fin'] = ','.join(sl.material.name.split('.')[0] if sl.material else 'dark' for sl in o.material_slots)
                for i, sl in enumerate(o.material_slots): sl.material = material(sl.material.name if sl.material else 'dark')
                if o.get('kind') == 'sheet': md = o.modifiers.new('thick', 'SOLIDIFY'); md.thickness = o.get('thick', .008); md.offset = -1; md.use_even_offset = False
                me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); attr(me, 'rest', 'FLOAT_VECTOR', 'POINT', v, 'vector'); mv = o.get('mover', 'body')
                if mv in s.wheels: o.parent = s.wheels[mv]; o.location = -s.wheels[mv].location
                elif mv == 'dummy_head': o.parent = s.head; o.location = Vector(-s.pivot)
                else: o.parent = s.body
                s.objs.append(o)
    def show(s, on):
        for o in s.objs:
            if o.hide_render == on: o.hide_render = not on
    def pose(s, t):
        dz, pitch = ck.spring(t); s.root.location = (float(ck.drive(t)), 0, ck.hop(t)); s.body.location = (0, 0, dz); s.root.rotation_euler = (0, 0, 0)
        # pitch about the rear axle: nose up is a turn about +y for a car that points to -x
        a = pitch + .10 * ck.hop(t); s.body.rotation_mode = 'XYZ'; s.body.rotation_euler = (0, a, 0); c, k = math.cos(a), math.sin(a); s.body.location = Vector((4.162 - (4.162 * c + .355 * k), 0, dz + .355 - (-4.162 * k + .355 * c)))
        roll = (float(ck.drive(t)) - (ck.STOPX if t > 20 else 0)) / .362 * (t < 20 or t > 44); h = ck.hop(t)          # locked while it skids backwards, turning again when the cable pulls
        for n, e in s.wheels.items(): e.rotation_euler = (0, roll, 0); e.location.z = .355 + ((4.162 - .86) * math.sin(.10 * h) if n[6] == 'F' else 0)
        c = camera.state(t)[0]; v = c - (s.pivot + np.array([float(ck.drive(t)), 0, 0])); s.head.rotation_euler = (0, 0, math.atan2(-v[1], -v[0]) * float(ck.ease(t, *ck.TURN)))          # it looks at the camera and keeps looking
sc = fresh(); sc.render.fps = A.fps; CAR = coll('CAR'); res = tuple(int(x) for x in A.res.split('x')); gpu(A.spp, res, bounces=10, trans=A.bounces); sc.cycles.adaptive_threshold = A.noise; sc.cycles.use_auto_tile = False; sc.render.use_persistent_data = A.keep; t0 = time.time()
hall_ok = False
if not A.nohall and not A.gray:
    try: import hall; hall.build(coll('HALL')); hall_ok = True
    except Exception as e: print('no hall yet:', repr(e)[:200])
if not hall_ok:
    studio(); b = bpy.data.objects.new('block', mesh('block', [(x, y, z) for x in (-1.5, 0) for y in (-2, 2) for z in (0, 2.2)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], False)); coll('STUDIO').objects.link(b); b.data.materials.append(clay('hall'))
whole = Whole() if any(f / A.fps < SW0 or f / A.fps >= SW1 for f in frames) else None; parts = []
if any(SW0 <= f / A.fps < SW1 for f in frames):
    for z in ('glass', 'wood', 'ice'):
        if (not A.only or z in A.only) and os.path.exists(f'{ROOT}/cache/{A.frac}/{z}.npz'): parts.append(Broken(z))
    for z in ('steel', 'butter', 'rubber'):
        if (not A.only or z in A.only) and os.path.exists(f'{ROOT}/cache/{z}/pos.npy'): parts.append(Cached(z))
    import dust; DUST = dust.build(CAR, A, material, [p for p in parts if isinstance(p, Broken)])
else: DUST = None
cd = bpy.data.cameras.new('film'); co = bpy.data.objects.new('film', cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_start = .02; cd.sensor_width = 36
def aim(t):
    if A.cam: q = [float(k) for k in A.cam.split(',')]; p, tg, lens, fd, fs = np.array(q[:3]), np.array(q[3:6]), q[6], 1, 0
    else: p, tg, lens, fd, fs = camera.state(t)
    co.location = p; co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (Vector(tg) - Vector(p)).to_track_quat('-Z', 'Y'); cd.lens = lens; cd.dof.use_dof = fs > 0; cd.dof.focus_distance = fd; cd.dof.aperture_fstop = max(fs, .1)
def key(objs, t, fr):
    """write motion for blur: the pose just before and after this picture"""
    for k in (-1, 0, 1):
        whole.pose(t + k / A.fps); aim(t + k / A.fps)
        for o in objs: o.keyframe_insert('location', frame=fr + k); o.keyframe_insert('rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=fr + k)
from concurrent.futures import ThreadPoolExecutor
pool = ThreadPoolExecutor(6); ahead = lambda f: (f, {p.zone: pool.submit(p.compute, f / A.fps) for p in parts} if SW0 <= f / A.fps < SW1 else {}); nxt = None
print(f'scene ready in {time.time() - t0:.1f} s, {len(frames)} pictures', flush=True)
for n, f in enumerate(frames):
    if not A.redo and n and os.path.exists(f'{OUT}/{f:05d}{EXT}'): continue          # another job has drawn it in the meantime
    now = nxt if nxt and nxt[0] == f else ahead(f); t1 = time.time(); t = f / A.fps; intact = t < SW0 or t >= SW1; sc.frame_set(f)
    if mats_ok: mats.set_time(t)
    if whole: whole.show(intact)
    for p in parts:
        if p.m.o.hide_render != intact: p.m.o.hide_render = intact
        if not intact: p.apply(t, now[1][p.zone].result())
    if DUST: DUST.pose(t, intact, HB if blurs(t) else 0)
    if hall_ok and hasattr(hall, 'pose'): hall.pose(t, A.fps)
    if intact and whole:
        objs = [whole.root, whole.body, whole.head, co, *whole.wheels.values()]
        for o in objs: o.animation_data_clear()
        key(objs, t, f); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = SHUT; sc.frame_set(f); cd.dof.focus_distance = camera.state(t)[3]
    elif blurs(t):
        co.animation_data_clear(); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = SHUT
        for k in (-1, 1, 0): aim(t + k / A.fps); co.keyframe_insert('location', frame=f + k); co.keyframe_insert('rotation_quaternion', frame=f + k)
        sc.frame_set(f); cd.dof.focus_distance = camera.state(t)[3]
    else: co.animation_data_clear(); sc.render.use_motion_blur = False; aim(t)
    now = None; nxt = ahead(frames[n + 1]) if n + 1 < len(frames) else None          # the next picture is worked out while this one is drawn
    t2 = time.time(); s = sc.render.image_settings; s.file_format = 'OPEN_EXR' if A.exr else 'JPEG'
    if A.exr: s.color_mode = 'RGB'; s.color_depth = '16'; s.exr_codec = 'DWAA'
    else: s.quality = A.quality
    tmp = f'{OUT}/.{os.getpid()}_{f:05d}{EXT}'; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f'{OUT}/{f:05d}{EXT}'); print(f'[film] {f} t {t:.3f} pose {t2 - t1:.1f} s render {time.time() - t2:.1f} s', flush=True)
