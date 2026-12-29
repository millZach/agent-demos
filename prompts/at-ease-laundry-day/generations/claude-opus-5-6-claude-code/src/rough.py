"""The grey rough version of the whole film: movement, camera, light and weather, no materials.
  blender -b -P rough.py -- <folder> <first> <last> <step> [w h samples] [key=value ...]
Picture f = 1 + 60 t. Red is only the sock, the child's other sock and the lamp. Parts that are not there yet stay in their rest pose.
keys: without=ox,village,land,people,rain,tear,laundry  cam=<json>  blur=1  gain=0.0"""
import json, math, os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, stills
from curve import Curve
from mathutils import Matrix, Vector
ROOT, FPS = stills.ROOT, 60
say, sec = stills.say, lambda f: (f - 1) / FPS
s5 = lambda a, b, t: (lambda k: k * k * k * (10 - 15 * k + 6 * k * k))(min(1., max(0., (t - a) / (b - a))))
WEATHER = [(0., 'sun', 0.), (8.2, 'sun', .1), (10.6, 'gust', .1), (13., 'gust', 0.), (16.6, 'storm', .15), (47.6, 'storm', .3), (51.2, 'after', .1), (60., 'after', .1)]      # second, state, exposure on top


def sky(land, t):
    i = max(k for k, q in enumerate(WEATHER) if q[0] <= t + 1e-9); a, b = WEATHER[i], WEATHER[min(i + 1, len(WEATHER) - 1)]
    k = s5(a[0], b[0], t) if b[0] > a[0] else 0.
    if a[1] == b[1]: S = land.weather(a[1])
    else: S = land.weather(a[1], b[1], k)
    import shade; shade.put(t); return S['expo'] + a[2] * (1 - k) + b[2] * k


GREY = [('people_sock', (.42, .012, .010)), ('her_glass', None), ('her_lens', None), ('ox_glass', None), ('glass', None), ('ox_lamp', None), ('LAND_cloud', None), ('ox_mirror', None), ('VIL_pane', None), ('VIL_smoke', None),
        ('sock_', None), ('hemp_', None), ('pinwood_', None), ('wool_red', (.42, .012, .010)), ('wool_darn', (.55, .12, .08)), ('wool_inside', (.2, .01, .01)),
        ('her_black', .02), ('her_bore', .03), ('her_rubber', .035), ('her_dark', .06), ('her_mach', .10), ('her_blade', .05), ('her_moss', .09), ('her_ivy', .10), ('her_soil', .04), ('her_root', .16), ('her_', .50),
        ('ox_black', .02), ('ox_bore', .03), ('ox_rubber', .035), ('ox_dark', .05), ('ox_blade', .04), ('ox_moss', .09), ('ox_ivy', .10), ('ox_vine', .10), ('ox_', .10), ('ox', .10),
        ('people_skin', .52), ('people_hair', .20), ('people_blouse', .60), ('people_apron', .55), ('people_eye', .03), ('people_wood', .30), ('people_', .22),
        ('VIL_white', .6), ('VIL_blossom', .5), ('VIL_linen', .6), ('VIL_leaf', .13), ('VIL_ivy', .12), ('VIL_moss', .11), ('VIL_grass', .16), ('VIL_slate', .11), ('VIL_door', .14), ('VIL_', .20),
        ('leaf_', .11), ('bark', .14), ('grass_', .11), ('ear', .2), ('flower', .3), ('land_slate', .16), ('land_river', .12), ('land_', .13), ('LAND_', .13), ('linen', .72), ('hemp', .33), ('pinwood', .55), ('', .28)]


def clay():
    """Every surface becomes plain grey, only its brightness tells what it is."""
    n = 0
    for m in bpy.data.materials:
        c = next(v for k, v in GREY if m.name.startswith(k))
        if m.name.startswith('linen_') and len(m.name) >= 12: q = [int(m.name[i:i + 2], 16) / 255 for i in (6, 8, 10)]; c = .1 + .75 * (.25 * q[0] + .6 * q[1] + .15 * q[2])
        if c is None: continue
        c = (c, c, c * 1.02) if isinstance(c, float) else c
        m.use_nodes = True; T = m.node_tree; T.nodes.clear()
        b, o = T.nodes.new('ShaderNodeBsdfPrincipled'), T.nodes.new('ShaderNodeOutputMaterial')
        b.inputs['Base Color'].default_value = (*c, 1.); b.inputs['Roughness'].default_value = .62; b.inputs['Specular IOR Level'].default_value = .3
        T.links.new(b.outputs[0], o.inputs[0]); n += 1
    say('grey:', n, 'materials')


def plain(name, c):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*c, 1.); b.inputs['Roughness'].default_value = .7
    return m


class Moving:
    """A mesh with new places in every picture."""
    def __init__(s, name, V, F, mats, col, smooth=True, idx=None):
        me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.polygons.foreach_set('use_smooth', [smooth] * len(F))
        for m in mats: me.materials.append(m)
        if idx is not None: me.polygons.foreach_set('material_index', idx)
        s.o = bpy.data.objects.new(name, me); col.objects.link(s.o)

    def put(s, V): s.o.data.vertices.foreach_set('co', np.asarray(V, 'f').ravel()); s.o.data.update()


def tube(P, r, n=6):
    """Rope as a thin tube: points and faces."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); A = np.cross(T, (0, 0, 1.)); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A)
    q = np.arange(n) / n * 2 * math.pi
    return (P[:, None] + r * (np.cos(q)[None, :, None] * A[:, None] + np.sin(q)[None, :, None] * B[:, None])).reshape(-1, 3), [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]


class Line:
    """Ropes, wheels, laundry with pins, sock."""
    def __init__(s, a):
        import laundry, laundry_move, line_move, sock
        s.lm, s.sock = line_move, sock
        s.col = bpy.data.collections.new('LINE'); bpy.context.scene.collection.children.link(s.col)
        s.hemp, wood = plain('hemp_', (.33, .32, .30)), plain('pinwood_', (.55, .52, .46))
        s.x = np.linspace(line_move.X0, line_move.X1, 160); s.ropes = []
        for y in (-.6, .6):
            for f in (line_move.strand, line_move.back):
                V, F = tube(s.path(f, y, 0.), .0055); s.ropes.append((f, y, Moving('rope', V, F, [s.hemp], s.col)))
        K = kit.Kit(5, 'SM'); s.wheels = []
        for k, x in ((-1, line_move.X0), (1, line_move.X1)):
            for y in (-.6, .6): s.wheels.append(laundry.pulley(K, x, y, k))
        have = [n for n in laundry.PIECES if os.path.exists(ROOT + f'/laundry/move/{n}.json')]; s.L = laundry_move.Laundry(names=have) if 'laundry' not in a.get('without', '') else None
        s.pins = []
        for n in (s.L.D if s.L else []):
            k = len(s.L.D[n][3]); V = np.zeros((8 * k, 3)); F = [tuple(8 * j + i for i in f) for j in range(k) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
            s.pins.append((n, Moving('pins_' + n, V, F, [wood], s.col, False)))
        s.box = np.array([[x, y, z] for x in (-.006, .006) for y in (-.008, .008) for z in (-.022, .06)])
        try:
            import sock_move; s.sm = sock_move
        except Exception as e: s.sm = None; say('MISSING sock_move', e)
        CS, RS = sock.CS, sock.RS
        F = [(i * CS + j, i * CS + (j + 1) % CS, (i + 1) * CS + (j + 1) % CS, (i + 1) * CS + j) for i in range(RS) for j in range(CS)]
        u, v = np.array([(j + .5) / CS for i in range(RS) for j in range(CS)]), np.array([(i + .5) / RS for i in range(RS) for j in range(CS)])
        darn = (np.abs(u - .5) < .22) & (v > .5) & (v < .655)
        s.wool = Moving('sock', np.zeros(((RS + 1) * CS, 3)), F, [plain('sock_red', (.42, .012, .010)), plain('sock_darn', (.55, .13, .09))], s.col, True, darn.astype(int))
        sub = s.wool.o.modifiers.new('t', 'SOLIDIFY'); sub.thickness, sub.offset = .003, 0
        s.K = K; s.pin3 = {}
        for n in ('old', 'new', 'spare'):
            r = sock.clothespin(K, 'grey' + n, 0.)
            for c in list(r.children):
                s.pin3[n + '_' + c.name.split('.')[0].rsplit('_', 1)[1]] = c; c.parent = None; c.rotation_mode = 'QUATERNION'
                for sl in c.material_slots: sl.material = wood
        d = s.dropo = bpy.data.objects.new('drop', bpy.data.meshes.new('drop')); s.col.objects.link(d)
        import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.); bm.to_mesh(d.data); bm.free(); d.data.materials.append(plain('pinwood_', (.55, .52, .46))); d.hide_render = True

    def path(s, f, y, t): a, b = f(s.x, y, t); return np.stack([s.x, a, b], 1)

    def draw(s, t):
        lm = s.lm
        for f, y, m in s.ropes: m.put(tube(s.path(f, y, t), .0055)[0])
        if s.L:
            s.L.draw(t)
            for n, m in s.pins:
                m.o.hide_render = s.L.ob[n].hide_render
                if not m.o.hide_render: m.put((s.L.pins(n, t)[:, None] + s.box[None]).reshape(-1, 3))
        if s.sm:
            s.wool.put(s.sm.cloth(t)); P = dict(s.sm.parts(t))
            if 'ox_move' in sys.modules:                                       # the spare pin on the far rope, then in the jaws, until it bites
                ox_move = sys.modules['ox_move']; M, o = np.array(ox_move.grip(t)), float(ox_move.pin_gap(t))
                P.update(spare_L=(s.sm._board(M, -1, o), t < s.sm.BITE), spare_R=(s.sm._board(M, 1, o), t < s.sm.BITE), spare_spring=(M, t < s.sm.BITE))
            for n, c in s.pin3.items():
                c.hide_render = n not in P or not P[n][1]
                if n in P: m = Matrix(np.array(P[n][0]).tolist()); c.location, c.rotation_quaternion = m.translation, m.to_quaternion()
            if hasattr(s.sm, 'drop'): c, r, v = s.sm.drop(t); s.dropo.location, s.dropo.scale, s.dropo.hide_render = [float(q) for q in c], [float(r)] * 3, not v


def build(f0, f1, a):
    skip = a.get('without', '').split(',')
    if 'land' in skip: kit.fresh()
    else: bpy.ops.wm.open_mainfile(filepath=ROOT + '/land/land.blend')
    sc = bpy.context.scene; kit.use_gpu(sc); sc.render.fps, sc.frame_start, sc.frame_end = FPS, f0 - 2, f1 + 2
    import heron, ox, land
    S = {'land': None if 'land' in skip else land}
    H = heron.load() if 'heron' not in skip and stills.add(ROOT + '/heron/heron.blend', 'HER') else None
    O = ox.load() if 'ox' not in skip and stills.add(ROOT + '/ox/ox.blend', 'OX') else None
    if 'village' not in skip and stills.add(ROOT + '/village/village.blend', 'VILLAGE'):
        import village; S['village'] = village
    if S['land']: land.haze_everything()
    if H: heron.pose(H, 'rest')
    if O: ox.pose(O, 'rest')
    clay()
    for o in bpy.data.objects:                                                # what nobody misses in grey
        if o.name.startswith(('VIL_smoke',)) or 'drips' in o.name or o.name.startswith('OX_drops'): o.hide_render = True
    for part, K in (('heron', H), ('ox', O)):
        if not K: continue
        try:
            M = __import__(part + '_move'); M.key(K, f0, f1); S[part] = M; say(part, 'moves')
        except Exception as e: say('MISSING', part, 'movement:', repr(e)[:200])
    if H and 'tear' not in skip and f1 > 1205:
        try:
            import heron_tear; heron_tear.load(H, max(min(f0, 1500), 1201) - 1, min(f1, 1520) + 1); S['tear'] = heron_tear; clay(); say('moss tears')
        except Exception as e: say('MISSING tear', repr(e)[:200])
    if 'people' not in skip:
        try:
            import people_move; a0, a1 = sec(f0), sec(f1); q = people_move.SCENES; who = ''.join(k for k in q if a1 > q[k][1] - .2 and a0 < q[k][2] + .2)
            if who: people_move.load(who, fine=0); people_move.key(None, f0, f1); S['people'] = people_move; say('people move', who)
        except Exception as e: say('MISSING people', repr(e)[:200])
    S['line'] = Line(a); clay()
    if O and f1 > 3300:
        try: import ox_mirror; S['mirror'] = ox_mirror.Grey(); say('sock in the glass')
        except Exception as e: say('MISSING mirror', repr(e)[:200])
    if a.get('names'): print('NAMES', sorted(m.name for m in bpy.data.materials))
    p = a.get('cam', ROOT + '/flow/camera.json'); C = json.load(open(p)); S['cam'] = Curve([c['t'] for c in C], [[*c['pos'], *c['target'], c['lens']] for c in C])
    c = bpy.data.cameras.new('film'); o = S['camob'] = bpy.data.objects.new('film', c); sc.collection.objects.link(o); sc.camera = o
    c.sensor_width, c.clip_start, c.clip_end = 36., .03, 30000
    if 'rain' not in skip and f1 > 900 and f0 < 3010:
        import film
        class Cam:
            def frame(s, t):
                q = S['cam'](t); f = (q[3:6] - q[:3]) / np.linalg.norm(q[3:6] - q[:3]); r = np.cross(f, (0, 0, 1.)); r /= np.linalg.norm(r); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, np.cross(r, f), -f, q[:3]; return M
        S['rain'] = film.Rain(Cam(), o, dens=2.6)
    return S


def shoot(S, f, path):
    sc = bpy.context.scene; t = sec(f); c0 = time.time(); sc.frame_set(f)
    q = S['cam'](t); o = S['camob']; o.location = q[:3]; o.rotation_euler = Vector(q[3:6] - q[:3]).to_track_quat('-Z', 'Y').to_euler(); o.data.lens = q[6]
    bpy.context.view_layer.update()
    if S['land']: sc.view_settings.exposure = sky(S['land'], t) + S['gain']
    if 'village' in S:
        S['village'].shutters(s5(15.6, 17.2, t) - s5(51.5, 54.5, t))
    S['line'].draw(t)
    if 'mirror' in S: S['mirror'].draw(t)
    if 'people' in S: S['people'].draw(t)
    if 'rain' in S:
        k = s5(15.1, 17., t) * (1 - s5(47.5, 49.9, t))
        S['rain'].draw(t, o.data.lens) if k > .02 else None
        if S['rain'].old: S['rain'].old.hide_render = k <= .02
    c1 = time.time(); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    print(f' took scene {c1 - c0:.1f} all {time.time() - c0:.2f}', flush=True)


if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:]
    a = dict(k.split('=', 1) for k in q if '=' in k); q = [k for k in q if '=' not in k]
    out, f0, f1, st = q[0], *(int(k) for k in q[1:4]); w, h, spp = (int(k) for k in q[4:7]) if len(q) > 6 else (960, 540, 12)
    os.makedirs(out, exist_ok=True); F = [f for f in range(f0, f1 + 1, st) if not (a.get('skipdone') and os.path.exists(f'{out}/{f:05d}.png'))]
    if F:
        S = build(F[0], F[-1], a); S['gain'] = float(a.get('gain', 0.))
        sc = bpy.context.scene; r, y = sc.render, sc.cycles
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        y.samples, y.use_adaptive_sampling, y.adaptive_threshold, y.use_denoising = spp, True, .05, True
        y.debug_bvh_type = a.get('bvh', 'DYNAMIC_BVH')
        y.max_bounces, y.diffuse_bounces, y.glossy_bounces, y.transmission_bounces, y.transparent_max_bounces = 5, 2, 2, 4, 8
        y.sample_clamp_indirect, y.use_light_tree, y.caustics_reflective, y.caustics_refractive, y.use_animated_seed = 6., False, False, False, True
        r.use_motion_blur = a.get('blur', '0') == '1'; r.motion_blur_shutter = .5; r.motion_blur_position = 'CENTER'; r.use_persistent_data = a.get('keep', '1') == '1' and not r.use_motion_blur
        sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'; r.image_settings.file_format = 'PNG'
        say('ready')
        for f in F: shoot(S, f, f'{out}/{f:05d}.png')
