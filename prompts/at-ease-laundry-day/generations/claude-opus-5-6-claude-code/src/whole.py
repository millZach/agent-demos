"""The whole film with its real surfaces, light and weather (step 4 and 5). Every picture can be drawn alone, from any start.
  blender -b -P whole.py -- <folder> <first> <last> <step> [w h samples] [key=value ...]          FILM pictures 1..3828 (src/clock.py)
Day (1..853) and night (1081..3828) are the movement seconds, 854..1080 is the insert dusk to night: there the scene stands at 14.2, only sock, rope, sky, rain, trees and windows go on.
Movement: heron_move, ox_move, people_move, sock_move, laundry_move, line_move, heron_tear. Surfaces and light: the parts themselves.
Sky, exposure, wetness, rain, storm in the trees and the thing in focus are curves over the film (tables below).
keys: without=ox,village,land,people,tear,rain,trees,splash,mirror  exposure=0  blur=0  skipdone=1  noise=.02"""
import json, math, os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, stills, film, line_move, shade, clock, stay
from kit import V, unit
from curve import Curve
from mathutils import Matrix, Vector
ROOT, say, FPS = stills.ROOT, stills.say, 60
sec = lambda f: (f - 1) / FPS
s5 = lambda a, b, t: float(line_move.s5(a, b, t))


def table(T, t):
    """Smooth way through (second, value ...): at rest at every entry."""
    t = max(t, T[0][0]); i = max(k for k, q in enumerate(T) if q[0] <= t + 1e-9); a, b = T[i], T[min(i + 1, len(T) - 1)]
    k = s5(a[0], b[0], t) if b[0] > a[0] else 0.
    return [x + (y - x) * k for x, y in zip(a[1:], b[1:])]


SKY = [(0., 'sun'), (8.2, 'sun'), (10.6, 'gust'), (13., 'gust'), (16.6, 'storm'), (47.6, 'storm'), (51.2, 'after'), (60., 'after')]
EXPO = [(0, 0.), (13, 0.), (16.6, .15), (31, .15), (36, .3), (41, .5), (47.6, .45), (50., .8), (52., .8), (53.9, .2), (57.6, .1), (60, 0.)]                       # on top of the sky's own, from the approved stills
SHINE = [(0, 1.), (13, 1.), (16.6, .2), (31, .2), (47.6, .2), (51.2, 1.), (60, 1.)]                                       # how much of the low bright gap wet roofs may mirror
NIGHT = [(0, 0.), (24.6, 0.), (27.4, .35), (34.5, .35), (38.6, .65), (43., .6), (46., .35), (48.5, .2), (52., 0.), (60, 0.)]        # a little more at night: the Ox is painted dark, at 0:40 its thin tool must be seen
STOP = [(0, 9.), (6, 11.), (12, 9.), (19.5, 7.), (26, 7.), (28, 9.), (38, 9.), (40, 6.), (44, 6.), (46.8, 2.8), (47.6, 2.8), (50, 9.), (57, 16.), (60, 16.)]


def sky(land, t):
    i = max(k for k, q in enumerate(SKY) if q[0] <= t + 1e-9); a, b = SKY[i], SKY[min(i + 1, len(SKY) - 1)]
    S = land.weather(a[1]) if a[1] == b[1] else land.weather(a[1], b[1], s5(a[0], b[0], t))
    shade.put(t); return S


def straight(idb):
    film.linear(idb)


def keyed(o, F, M):
    """Moves an object by one key per picture, straight lines between. M: 4x4 per picture."""
    o.rotation_mode = 'QUATERNION'; o.animation_data_clear(); last = None; Q = []
    for m in M:
        q = Matrix(np.asarray(m, float).tolist()).to_quaternion()
        if last is not None and q.dot(last) < 0: q.negate()
        last = q; Q.append((m[0][3], m[1][3], m[2][3], *q))
    Q = np.array(Q, float); o.location, o.rotation_quaternion = Q[0, :3], Q[0, 3:]
    for p in ('location', 'rotation_quaternion'): o.keyframe_insert(p, frame=int(F[0]))
    ac = o.animation_data.action; fc = [c for l in ac.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]
    for c in fc:
        j = c.array_index + (3 if c.data_path == 'rotation_quaternion' else 0); k = c.keyframe_points
        k.add(len(F) - len(k)); k.foreach_set('co', np.stack([np.asarray(F, float), Q[:, j]], 1).ravel()); k.foreach_set('interpolation', [1] * len(F)); c.update()


def seen(o, F, on):
    """Shows an object only in some pictures (steps, one key per change)."""
    last = None
    for f, v in zip(F, on):
        if v != last: o.hide_render = not v; o.keyframe_insert('hide_render', frame=int(f)); last = v
    if o.animation_data and o.animation_data.action:
        for l in o.animation_data.action.layers:
            for st in l.strips:
                for bag in st.channelbags:
                    for c in bag.fcurves:
                        if c.data_path == 'hide_render': c.keyframe_points.foreach_set('interpolation', [0] * len(c.keyframe_points))


# ---- the clothes line -----------------------------------------------------------------------------
class Rope:
    """Two loops of three-strand hemp. The twist runs with the rope, the ends rise with the guns, points carry their speed."""
    def __init__(s):
        import laundry, sock
        s.sock, s.r, s.pitch, s.old, s.dusk, s.base = sock, .0042, .038, [], False, {}
        s.mat, s.col = laundry.hemp(), bpy.data.collections.new('ROPES'); bpy.context.scene.collection.children.link(s.col)

    def way(s, y, t, up):
        if s.dusk:                                                              # t = second of the insert: the rope of 14.2, swaying a little
            if y not in s.base: s.dusk = False; s.base[y] = s.way(y, clock.CUT, up); s.dusk = True
            Q = s.base[y].copy(); u = (Q[:, 0] - line_move.X0) / line_move.L; k = 4 * u * (1 - u) / .955; a, b = clock.sway(t); Q[:, 1] += a * k; Q[:, 2] += b * k; return Q
        x = np.linspace(line_move.X0, line_move.X1, 240); l = lift(x, up)
        A = [np.stack([x, a, b + l], 1) for a, b in (line_move.strand(x, y, t), line_move.back(x, y, t))]
        return np.concatenate([A[0], A[1][::-1], A[0][:1]])

    def strands(s, y, t, t0, up, n):
        Q = s.way(y, t, up); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); run = (lambda q: float(line_move.travel(clock.CUT if s.dusk else q)) if y < 0 else 0.)
        g = run(t0) % s.pitch + np.arange(n) * s.pitch / 9 + run(t) - run(t0)
        return s.sock.plies([np.stack([np.interp(g, d, Q[:, k]) for k in range(3)], 1)], s.r * .58, s.pitch)

    def draw(s, t, up):
        was, e = s.old or [None] * 2, .25 / FPS; s.old = []
        for y in (-.6, .6):
            n = int((np.linalg.norm(np.diff(s.way(y, t, up), axis=0), axis=1).sum() - .06) / s.pitch * 9)
            a, b, c = (np.concatenate(s.strands(y, q, t, up, n)) for q in (t - e, t, t + e))
            s.old.append(stay.curves(was[len(s.old)], f'rope_{y:+.1f}', [n] * 3, b, np.full(len(b), s.r * .56), np.random.default_rng(5).random(3), (c - a) / (2 * e), s.mat, s.col, 0))


def lift(x, up):
    """The guns lift the ends of the line. Nothing changes at x = -2.4, where the sock is hung up again."""
    u = (np.asarray(x, float) - line_move.X0) / line_move.L
    return (up[0] * (1 - u) + up[1] * u) * (1 - 4 * u * (1 - u) / .96)


class Wash:
    """The laundry with real linen, each pin a real clothespin that leans with its cloth."""
    def __init__(s, K, f0, f1, dusk=False):
        import laundry, laundry_move, sock
        s.L = laundry_move.Laundry(mats=True, wet=0.); s.mod = laundry_move; s.skip = ()
        if dusk: s.breeze()
        off = clock.CUT if dusk else 0.
        s.wets = [m.node_tree.nodes['wet'].outputs[0] for m in bpy.data.materials if m.name.startswith('linen_') and m.use_nodes and 'wet' in m.node_tree.nodes]
        for o in s.L.ob.values():
            q = o.modifiers.new('sub', 'SUBSURF'); q.levels = q.render_levels = 1
        F = np.arange(f0 - 2, f1 + 3); s.P = {}
        stock = []
        for v in range(4):
            r = sock.clothespin(K, f'washpin{v}', .5 + .1 * v); stock.append(list(r.children)); bpy.data.objects.remove(r)
        quarter = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])
        for i, (n, D) in enumerate(s.L.D.items()):
            gone = laundry_move.OFF_AT.get(n, 99.); on = [(off or sec(f)) < gone for f in F]
            uv = np.stack([s.L.R[n][0], s.L.R[n][1]], 1)
            for j, p in enumerate(D[3]):
                k = int(np.argmin(np.abs(uv[:, 0] - uv[p, 0]) + np.abs(uv[:, 1] - .10)))
                e = bpy.data.objects.new(f'wpin_{n}_{j}', None); s.L.col.objects.link(e); M = []
                free = s.L.falls[n][1] + 1.26 if n in s.L.falls else 99.            # shaken off: the pin stays on the rope
                for f in F:
                    t = max(0. if not dusk else -.1, sec(f) - off); tt = min(t, free); Q = s.L.at(n, tt); a, b = Q[p], Q[k] - Q[p]
                    lean = .45 * math.atan2(b[1], -b[2]); c, q = math.cos(lean), math.sin(lean)
                    R = np.array([[1, 0, 0], [0, c, -q], [0, q, c]]) @ quarter; m = np.eye(4); m[:3, :3] = R; m[:3, 3] = a - R @ np.array([0, 0, .012]); M.append(m)
                keyed(e, F, M); s.P[e] = [m[0, 3] for m in M]
                for c in stock[(i * 3 + j) % 4]:
                    o = bpy.data.objects.new(f'{e.name}_{c.name[-1]}', c.data); s.L.col.objects.link(o); o.parent = e; seen(o, F, on)
        for q in stock:
            for c in q: bpy.data.objects.remove(c)
        s.F = F

    def breeze(s):
        """The insert: the washing that stays outside goes on blowing. It leaves 14.2 with its own movement and arrives at 14.2 again: the 3.8 s after it flow over into the 3.8 s before it,
        both moved to where the rope hangs at 14.2. at(n, u) and ripple(n, u) then take insert seconds."""
        L, P, C = s.L, s.mod.PIECES, clock.CUT; at, rip = L.at, L.ripple; s.skip = [n for n, t in s.mod.OFF_AT.items() if t <= C]; mix = lambda u: s5(.7, 3.1, u)
        def one(n, t):
            y = P[n][0]; x = P[n][1] + (float(line_move.travel(C)) if L.D[n][2] else 0.); a, b = line_move.strand(x, y, C), line_move.strand(x, y, t)
            return at(n, t) + np.array([float(line_move.travel(C)) - float(line_move.travel(t)) if L.D[n][2] else 0., a[0] - b[0], a[1] - b[1]])
        def both(n, u):
            k = mix(u); Q = one(n, C + u) if k < 1 else 0.; Q = Q * (1 - k) + (one(n, C - clock.D + u) * k if k > 0 else 0.)
            v = (P[n][1] + (float(line_move.travel(C)) if L.D[n][2] else 0.) - line_move.X0) / line_move.L; a, b = clock.sway(u); q = 4 * v * (1 - v) / .955; return Q + np.array([0, a * q, b * q])
        L.at = both; L.ripple = lambda n, u: rip(n, C + u) * (1 - mix(u)) + rip(n, C - clock.D + u) * mix(u)

    def draw(s, t, up, w):
        for q in s.wets: q.default_value = w
        s.L.draw(t, s.skip)
        if max(up) > 1e-4:
            for n, o in s.L.ob.items():
                if o.hide_render or (n in s.L.falls and t > s.L.falls[n][1] + 1.): continue
                x0 = s.mod.PIECES[n][1] + (float(line_move.travel(t)) if s.L.D[n][2] else 0.); o.location.z = float(lift(x0, up))


# ---- the sock ---------------------------------------------------------------------------------------
class Sock(film.Wool):
    def __init__(s):
        import sock, sock_move
        s.sm, s.sock, s.old, s.dusk, s.w = sock_move, sock, [], False, None
        s.col = bpy.data.collections.new('SOCK'); bpy.context.scene.collection.children.link(s.col)
        s.mats = sock.wool('wool_red', sock.RED, .55), sock.wool('wool_darn', sock.DARN, .55), sock.wool('wool_inside', tuple(c * .5 for c in sock.RED[:3]) + (1,), .55)
        s.fz = 60000; rng = np.random.default_rng(3)
        s.r = [rng.random(s.fz), rng.normal(size=(s.fz, 3)), rng.gamma(1.6, .0011, s.fz)[:, None], rng.normal(size=(s.fz, 3)) * .5]
        s.r[1] /= np.linalg.norm(s.r[1], axis=1, keepdims=True); s.ln = s.r[2]

    def cloth(s, t):
        if not s.dusk: return s.sm.cloth(t)
        P = np.asarray(s.sm.insert(t) if hasattr(s.sm, 'insert') else s.sm.cloth(clock.CUT), float); a, b = clock.sway(t); return P + [0, a, b]

    def draw(s, t):
        w = .55 if s.w is None else .55 * min(1., s.w / .5)                                               # .55 in the approved clip
        for m in s.mats: m.node_tree.nodes['wet'].outputs[0].default_value = w
        s.r[2] = s.ln * (1 - .8 * w)
        film.Wool.draw(s, t)

    def ahead(s, t, w):
        """The wool of the next picture is worked out beside the drawing of this one (numbers only, no Blender)."""
        import copy
        from concurrent.futures import ThreadPoolExecutor
        if not hasattr(s, 'pool'): s.pool, s.early = ThreadPoolExecutor(1), {}
        q = copy.copy(s); w = .55 if w is None else .55 * min(1., w / .5); q.r = list(s.r); q.r[2] = s.ln * (1 - .8 * w); e = .25 / FPS
        s.early.clear(); s.early[round(t, 6)] = s.pool.submit(lambda: [q.points(q.cloth(t + d)) for d in (-e, 0, e)])


class Mirror(Sock):
    """The same sock, rope and pin once more on the mirrored ray, seen only by mirror rays (ox_mirror), from 0:55."""
    def __init__(s, K):
        import laundry, ox_mirror, sock
        Sock.__init__(s); s.om, s.T, s.on = ox_mirror, ox_mirror.place(), None; s.col.name = 'OX_MIRROR'
        q = []
        for m, e in zip(s.mats, ((.36, .012, .012), (.42, .12, .07), (.36, .012, .012))):
            m = m.copy(); b = next(k for k in m.node_tree.nodes if k.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*e, 1.), .3; q.append(m)
        s.mats = q; R, x = ox_mirror._rope(ox_mirror.T0), np.linspace(-7, 7, 200)
        r = laundry.rope('mirrorrope', s.map(np.stack([R[0] + x, np.full(200, R[1]), R[2] + .012 * x * x - .02 * x], 1)), col=s.col); s.fix = [r]
        r = sock.clothespin(K, 'mirrorpin', 0.); s.pin = {}
        for c in list(r.children): s.pin['new_' + c.name.split('.')[0].rsplit('_', 1)[1]] = c; c.parent = None; c.rotation_mode = 'QUATERNION'; s.fix.append(c)
        bpy.data.objects.remove(r)
        for o in s.fix: ox_mirror.only_mirror(o); o.hide_render = True

    def map(s, P): return np.asarray(P, float) @ s.T[:3, :3].T + s.T[:3, 3]

    def cloth(s, t): return s.map(s.sm.cloth(t))

    def draw(s, t):
        for o in s.fix: stay.hide(o, t < s.om.FROM)
        if t < s.om.FROM: return
        Sock.draw(s, t); P = dict(s.sm.parts(t))
        for o in s.old: s.om.only_mirror(o)
        for n, c in s.pin.items():
            if n in P: m = Matrix((s.T @ np.array(P[n][0])).tolist()); c.location, c.rotation_quaternion = m.translation, m.to_quaternion()


def spare(K, F):
    """The spare clothespin: on the far rope, in the jaws of the Ox, until it bites at 0:47. Then sock_move has it."""
    import ox_move, sock, sock_move
    r = sock.clothespin(K, 'sparepin', 0.); C = {c.name.split('.')[0].rsplit('_', 1)[1]: c for c in r.children}
    for c in C.values(): c.parent = None
    bpy.data.objects.remove(r)
    G = [(np.array(ox_move.grip(sec(f))), float(ox_move.pin_gap(sec(f)))) for f in F]; on = [sec(f) < sock_move.BITE for f in F]
    for n, c in C.items():
        keyed(c, F, [sock_move._board(M, {'L': -1, 'R': 1}[n], o) if n in 'LR' else M for M, o in G]); seen(c, F, on)


# ---- light that changes ---------------------------------------------------------------------------------
class Gap:
    """The bright gap at the horizon: wet roofs mirror only a part of it (film.calm_roofs), the glass eyes none (it stood in them as a white wedge)."""
    def __init__(s):
        s.A = bpy.data.objects['LAND_gap']; s.A.hide_render = False; s.A.data.energy = max(s.A.data.energy, .01)
        film.calm_roofs(.2); s.B, s.C = bpy.data.objects['LAND_gap_b'], bpy.data.objects['LAND_gap_c']
        X = s.A.light_linking.receiver_collection; G = bpy.data.collections.new('EYES'); n = 0
        for o in bpy.context.scene.objects:
            if o.type == 'MESH' and (o.name.startswith(('OX_iris', 'OX_tube')) or any(m.material and m.material.name.startswith(('ox_glass', 'her_glass', 'her_lens', 'ox_mirror')) for m in o.material_slots)): G.objects.link(o); n += 1
        if n: X.children.link(G); X.collection_children[len(X.collection_children) - 1].light_linking.link_state = 'EXCLUDE'
        say('gap lamp not in', n, 'glass parts')

    def draw(s, t):
        k = table(SHINE, t)[0]; e = s.A.data.energy
        for o, q in ((s.B, k), (s.C, 1 - k)):
            o.rotation_euler = s.A.rotation_euler; o.data.energy, o.data.angle, o.data.color = e * q, s.A.data.angle, s.A.data.color; stay.hide(o, s.A.hide_render or q < 1e-3)


class Fill:
    """A quiet light of its own for the red sock at night (it lights nothing else), from the camera's side and a little above: its red is the thread of the story."""
    def __init__(s, col, power):
        d = bpy.data.lights.new('SOCKFILL', 'SUN'); s.o = bpy.data.objects.new('SOCKFILL', d); bpy.context.scene.collection.objects.link(s.o); s.power = power
        d.angle, d.color, d.energy = math.radians(40), (1., .93, .86), 0.; s.o.light_linking.receiver_collection = col; s.o.visible_glossy = False

    def draw(s, n, M, at=None, t=0.):
        d = float(np.linalg.norm(np.array(M)[:3, 3] - at)) if at is not None else 0.; k = .42 + .58 * s5(4., 16., d)      # near it needs little, far away it would be a dark speck
        s.o.data.energy = s.power * n * k * (1 - .4 * s5(42., 43.6, t)); stay.hide(s.o, n < .01)     # over the roofs it began to look like a lamp
        d = M[:3, 2] * .8 + M[:3, 0] * .35 + np.array([0, 0, .55]); q = s5(32.3, 33., t) * (1 - s5(36.7, 37.4, t))
        if q > 0 and at is not None: d = unit(d) * (1 - q) + unit(np.array([19.5, 5.8, 21.5]) - at) * q; s.o.data.energy *= 1 + 2 * q      # in the Ox's glass one sees the side that looks at the Ox
        s.o.rotation_euler = Vector(d.tolist()).to_track_quat('Z', 'Y').to_euler()


FOCUS = [(39.6, (-1.8, .3, 9.52)), (42.6, (-1.8, .3, 9.52)), (45.4, (-2.4, -.76, 8.9)), (47.8, (-2.4, -.78, 8.93))]


class View:
    """the camera asked by movement seconds"""
    def __init__(s, cam, off): s.cam, s.off = cam, off
    def at(s, t): return s.cam.at(t + s.off)
    def frame(s, t): return s.cam.frame(t + s.off)


def focus(S, t):
    p, g, _ = S['cam'].at(t); f = unit(g - p); d = float(np.linalg.norm(g - p))
    if t > 38 and t < 50:
        q = table([(38., *(p + f * d)), *[(a, *b) for a, b in FOCUS], (50., *(p + f * d))], t); d = float((np.array(q) - p) @ f)
    if 19. < t < 27.5 and 'mid' in S:
        k = s5(19., 19.9, t) * (1 - s5(25.6, 27.4, t)); d = d * (1 - k) + film.focus(S, t) * k
    return max(.25, d)


class Cam(film.Camera):
    """one curve in film seconds: the old way until 14.2, Astra's insert, the old way 3.8 s later"""
    def __init__(s, path=None, insert=None):
        C = json.load(open(path or next(p for p in (ROOT + '/flow/camera2.json', ROOT + '/flow/camera.json') if os.path.exists(p)))); I = insert or ROOT + '/flow/insert.json'
        I = json.load(open(I)) if os.path.exists(I) else [dict(min(C, key=lambda c: abs(c['t'] - clock.CUT)), u=0.), dict(min(C, key=lambda c: abs(c['t'] - clock.CUT - .1)), u=clock.D)]
        K = [(c['t'], c) for c in C if c['t'] < clock.CUT - 1e-6] + [(clock.CUT + c['u'], c) for c in I] + [(c['t'] + clock.D, c) for c in C if c['t'] > clock.CUT + 1e-6]
        s.c = Curve([k[0] for k in K], [[*c['pos'], *c['target'], c['lens']] for _, c in K])


def near_sock(S, T):
    u = T - clock.CUT; p, g, _ = S['full'].at(T); f = unit(g - p); return float((S['sock'].cloth(min(clock.D, max(0., u))).mean(0) - p) @ f)


def pins(K, sm, f0, f1, dusk):
    """old and new pin of the sock; in the insert they come from insert_pins(u) and ride on the swaying rope"""
    if not dusk: sm.keypins(K, f0 - 1, f1 + 1); return
    old = sm.parts
    def parts(t):
        u = t - clock.CUT; a, b = clock.sway(u); q = {}; sm.parts = old          # insert_pins asks parts() itself
        r = sm.insert_pins(u) if hasattr(sm, 'insert_pins') else old(clock.CUT); sm.parts = parts
        for n, (M, v) in r.items(): M = np.array(M, float); M[1, 3] += a; M[2, 3] += b; q[n] = (M, v)
        return q
    sm.parts = parts; sm.keypins(K, f0 - 1, f1 + 1); sm.parts = old


class Far:
    """0:33 to 0:37: the Ox sees the sock on the Heron's finger. In the true mirror image it is two points wide; a bigger copy that only mirror rays see makes it a small red spot."""
    def __init__(s, wool, k): s.w, s.k, s.o = wool, k, {}
    def draw(s, t):
        import ox_mirror
        m = np.asarray(s.w.cloth(t), float).reshape(-1, 3).mean(0); q = m + unit(np.array([19.5, 5.8, 21.5]) - m) * 7.; off = not 32.4 < t < 37.6
        for o in s.w.old:
            if o.name.startswith('sock_fuzz'): continue
            c = s.o.get(o.name)
            if c is None:
                c = s.o[o.name] = bpy.data.objects.new('far_' + o.name, o.data); s.w.col.objects.link(c); ox_mirror.only_mirror(c)
                w = o.data.materials[0].copy(); b = next(n for n in w.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (.5, .012, .010, 1.), .45
                c.material_slots[0].link = 'OBJECT'; c.material_slots[0].material = w
            c.matrix_world = Matrix.Translation(q.tolist()) @ Matrix.Scale(s.k, 4) @ Matrix.Translation((-m).tolist()); stay.hide(c, off)


# ---- all of it ----------------------------------------------------------------------------------------------
def build(part, f0, f1, a):
    """part = part of the clock, f0..f1 = scene pictures. In the dusk m0 = m1 = 853: machines and laundry get one key and stand still."""
    dusk = part == 'dusk'; m0, m1 = (clock.GA, clock.GA) if dusk else (f0, f1); second = lambda f: clock.CUT if dusk else sec(f)
    skip = a.get('without', '').split(',')
    kit.fresh() if 'land' in skip else bpy.ops.wm.open_mainfile(filepath=ROOT + '/land/land.blend')
    sc = bpy.context.scene; sc.render.fps, sc.render.fps_base, sc.frame_start, sc.frame_end = FPS, 1., f0 - 2, f1 + 2
    import heron, ox, land, props
    S = {'part': part, 'land': None if 'land' in skip else land, 'moves': None, 'tear': None, 'gain': float(a.get('exposure', 0.))}; F = np.arange(f0 - 2, f1 + 3)
    H = S['H'] = heron.load() if 'heron' not in skip and stills.add(ROOT + '/heron/heron.blend', 'HER') else None
    O = S['O'] = ox.load() if 'ox' not in skip and stills.add(ROOT + '/ox/ox.blend', 'OX') else None
    if 'village' not in skip and stills.add(ROOT + '/village/village.blend', 'VILLAGE'):
        import village; S['village'] = village
    still = {o.name for o in sc.objects}; near = lambda a_, b_: m1 > a_ * 60 and m0 < b_ * 60 + 1
    close = lambda t: 16.6 < t < 19.8 or 32.8 < t < 37. or t > 54.8                                # glass near the camera shows what stands behind it: there all plants stay
    slim = S['land'] and a.get('thin', '1') != '0'
    if slim and (dusk or not any(close(sec(f)) for f in F)):
        import thin; q = View(Cam(a.get('cam'), a.get('insert')), clock.D if part == 'night' else 0.); thin.thin([(q.frame(max(0., sec(f))), q.at(max(0., sec(f)))[2]) for f in F], which=thin.VILLAGE)
    if 'trees' not in skip: S['trees'] = film.Trees(1.)
    if H:
        if near(19.5, 48.5):
            heron.pose(H, 'catch'); bpy.context.view_layer.update(); S['beads'] = film.beads(H, props)
            if near(20, 26.5) and 'splash' not in skip: S['splash'] = film.Splash(H, 1200, 1590)
            if near(43, 48) and 'splash' not in skip:
                heron.pose(H, 'place'); bpy.context.view_layer.update(); q = np.array(bpy.data.objects['HER_index_tip'].matrix_world)[:3, 3]
                S['splash2'] = film.Splash(H, 2580, 2880, at=tuple(q), r=1.6)
        else: heron.pose(H, 'rest')
        if m1 <= 1205: heron.pose(H, 'rest')                                                        # before the finger tears loose the moss is still whole (the tear itself is loaded from 1206 on)
        pot = bpy.data.objects.get('HER_pot')
        if pot:
            bpy.context.view_layer.update(); old = set(bpy.data.objects); props.mint(pot.matrix_world.translation)
            for o in set(bpy.data.objects) - old: M = o.matrix_world.copy(); o.parent = pot; o.matrix_parent_inverse = pot.matrix_world.inverted(); o.matrix_world = M
        import heron_move; heron_move.key(H, *((m0, m0 - 1) if dusk else (f0 - 1, f1 + 1))); S['moves'] = heron_move; say('Heron moves')
        if m1 > 1205 and 'tear' not in skip:
            import heron_tear; heron_tear.load(H, max(min(f0, 1500), 1201) - 1, min(f1, 1520) + 1); S['tear'] = heron_tear; say('moss tears')
    if O: import ox_move; ox_move.key(O, *((m0, m0 - 1) if dusk else (f0 - 1, f1 + 1))); S['ox'] = ox_move; say('Ox moves')
    kit.PAINT = 'heron'; K = kit.Kit(5, 'SM')
    import laundry
    S['pul'] = []; bpy.context.view_layer.update()
    for k, x, names in ((-1, laundry.X0, ('HER_pulley_a', 'HER_pulley_b')), (1, laundry.X1, ('OX_pulley_a', 'OX_pulley_b'))):
        for y, n in zip((-.6, .6), names):
            q = laundry.pulley(K, x, y, k); e = bpy.data.objects.get(n)                                  # the wheels ride on the guns
            if e and q: q.parent = e; q.matrix_parent_inverse = Matrix.Translation((x, y, laundry.ZL)).inverted()
            S['pul'].append(e)
    S['rope'], S['wash'] = Rope(), Wash(K, f0, f1, dusk); say('line and laundry')
    import sock_move; sock_move.side = 'night' if part == 'night' else 'day'                     # 14.20 exists twice: calm at dusk, in the gust at night
    S['sock'] = Sock(); S['rope'].dusk = S['sock'].dusk = dusk; pins(K, S['sock'].sm, f0, f1, dusk); spare(K, np.array([m0]) if dusk else np.arange(f0 - 1, f1 + 2)) if O else None
    if near(22.6, 34): S['drips'] = film.Drips(S['sock'])
    if near(48.3, 51.6):
        o = S['drop'] = props.mesh('lastdrop', *ball(), props.water(), sc.collection); o.hide_render = True
    if 'people' not in skip:
        import people_move; q = people_move.SCENES; who = '' if dusk else ''.join(k for k in q if sec(f1) > q[k][1] - .2 and sec(f0) < q[k][2] + .2 and (k != 'A' or part == 'day'))     # she went in before 14.2
        if part != 'day': d_ = people_move.door; people_move.door = lambda t: 0. if t < 40 else d_(t)
        people_move.load(who); people_move.key(None, *((m0, m0) if dusk else (f0 - 1, f1 + 1))); S['people'] = people_move; say('people move', who)   # '' = nobody there, but wheel, rope and pin basket
    full = Cam(a.get('cam'), a.get('insert')); cam = S['cam'] = View(full, clock.D if part == 'night' else 0.); S['full'] = full; c = bpy.data.cameras.new('film'); o = S['camob'] = bpy.data.objects.new('film', c); sc.collection.objects.link(o); sc.camera = o
    c.sensor_width, c.clip_start, c.clip_end, c.dof.use_dof = 36., .03, 30000, True
    S['mid'] = lambda t: np.asarray(S['sock'].sm.cloth(t), float).mean(0)
    keyed(o, F, [cam.frame(max(0., sec(f))) for f in F])
    for f in F:
        t = max(0., sec(f)); c.lens, c.dof.focus_distance, c.dof.aperture_fstop = cam.at(t)[2], focus(S, t) if not dusk else max(.25, near_sock(S, t)), table(STOP, min(60., second(f)))[0]
        for p in ('lens', 'dof.focus_distance', 'dof.aperture_fstop'): c.keyframe_insert(p, frame=int(f))
    straight(c)
    if 'rain' not in skip and (dusk or part == 'night' and near(14, 50)): S['rain'] = film.Rain(full, o); S['share'] = np.random.default_rng(2).random(len(S['rain'].p))
    if S['land']:
        land.haze_everything(); sky(land, max(16.6, min(47., second(f0)))); S['clouds'] = film.Clouds(.045); S['gap'] = Gap(); import night; S['night'] = night.Night(**{k: float(a[k]) for k in night.P if k in a and k not in ('tint', 'mooncol')}); S['nm'] = night
    if part != 'day' and S['land']: S['fill'] = Fill(S['sock'].col, float(a.get('fill', 2.2)))
    if near(50, 60) and O and 'mirror' not in skip:
        S['mirror'] = Mirror(K); say('sock in the glass')
    if near(32.4, 37.6) and O and part == 'night' and float(a.get('far', 16)) > 0: S['far'] = Far(S['sock'], float(a.get('far', 16)))
    if O: ox_move.noglare()
    if slim:
        import thin; near_glass = not dusk and any(close(sec(f)) for f in F)
        thin.thin([(cam.frame(max(0., sec(f))), cam.at(max(0., sec(f)))[2]) for f in F], far=not near_glass)
        if not near_glass: thin.groups(list(F), lambda f: (cam.frame(max(0., sec(f))), cam.at(max(0., sec(f)))[2]))
    k = 0                                                                                     # nothing that stands still asks for movement
    for ob in sc.objects:
        if ob.type in ('MESH', 'CURVES', 'POINTCLOUD', 'CURVE'):
            ob.cycles.use_deform_motion = False
            if ob.name in still and not any(r and film.up(ob, r.root) for r in (H, O)) and not (ob.animation_data and ob.animation_data.action) and not (ob.parent and ob.parent.name.startswith(('HER', 'OX'))): ob.cycles.use_motion_blur = False; k += 1
    say('ready, standing still:', k); return S


def ball(n=12, m=8):
    P = [(math.sin(math.pi * j / m) * math.cos(6.2832 * i / n), math.sin(math.pi * j / m) * math.sin(6.2832 * i / n), math.cos(math.pi * j / m)) for j in range(m + 1) for i in range(n)]
    return P, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)]


def shoot(S, f, path, draw=True, after=None):
    sc = bpy.context.scene; p = S['part']; x = sec(f) - (clock.CUT if p == 'dusk' else 0.); t = clock.CUT if p == 'dusk' else min(60., max(0., x)); T = clock.film(p, x)
    c = [time.time()]; sc.frame_set(f); c.append(time.time()); w = sc['wet'] = clock.wet(p, x)
    if S['land']:
        k = clock.weather(p, x); q = sky(S['land'], k); e = S['night'].draw(clock.night(p, x), clock.lit(p, x)) + table(NIGHT, k)[0] * clock.night(p, x); sc.view_settings.exposure = q['expo'] + table(EXPO, k)[0] + S['gain'] + e; S['clouds'].draw(clock.clouds(p, x)); S['gap'].draw(k)
        if 'fill' in S: S['fill'].draw(clock.night(p, x), S['full'].frame(T), np.asarray((S['sock'].sm.insert(x) if p == 'dusk' else S['sock'].sm.cloth(t)), float).reshape(-1, 3).mean(0), t if p == 'night' else 0.)
    if 'village' in S:
        v = S['village']; v.wet(w); S['nm'].shutters(clock.shutters(p, x)) if 'nm' in S else v.shutters(clock.shutters(p, x))
        try: v.rain(clock.rain(p, x))
        except Exception: pass
    if 'trees' in S: S['trees'].A = .22 + .85 * clock.storm(p, x); S['trees'].draw(T)
    c.append(time.time()); z = [e.matrix_world.translation.z - line_move.ZL if e else 0. for e in S['pul']]
    up = (.5 * (z[0] + z[1]), .5 * (z[2] + z[3])); S['rope'].draw(x if p == 'dusk' else t, up); S['wash'].draw(x if p == 'dusk' else t, (0., 0.) if p == 'dusk' else up, w); c.append(time.time())
    S['sock'].w = w if t < 20 else None; S['sock'].draw(x if p == 'dusk' else t)
    if 'drips' in S: S['drips'].draw(t)
    if 'drop' in S: q, r, v = S['sock'].sm.drop(t); o = S['drop']; o.location, o.scale = [float(k) for k in q], [float(r)] * 3; stay.hide(o, not v)
    if 'people' in S: S['people'].draw(t)
    if 'mirror' in S: S['mirror'].draw(t)
    if 'far' in S: S['far'].draw(t)
    for k in ('splash', 'splash2'):
        if k in S: S[k].draw(t)
    c.append(time.time()); n = 0
    if 'rain' in S:
        k = clock.rain(p, x); R, roof = S['rain'], []
        if S['H']:
            j = S['H'].joints; q = [np.array(j[x].matrix_world)[:3, 3] for x in ('index_1', 'index_2', 'index_3', 'index_tip')]; roof = [(q[0], q[1], .34), (q[1], q[2], .28), (q[2], q[3], .22)]
        R.keep = None if k > .999 else S['share'] < k
        if k > .01: n = R.draw(T, S['camob'].data.lens, roof)
        if R.old: stay.hide(R.old, k <= .01)
    if S['tear'] and hasattr(S['tear'], 'frame'): S['tear'].frame(f)
    if not draw: return
    if after:
        x_ = sec(after) - (clock.CUT if p == 'dusk' else 0.); t_ = clock.CUT if p == 'dusk' else min(60., max(0., x_)); S['sock'].ahead(x_ if p == 'dusk' else t_, clock.wet(p, x_) if t_ < 20 else None)
    c.append(time.time()); sc.render.filepath = path; bpy.ops.render.render(write_still=True); c.append(time.time())
    say(f'{p} {f} second {t:.2f} film {T:.2f} drops {n}: keys, weather, line, sock and people, rain, drawing', *(round(b - a_, 1) for a_, b in zip(c, c[1:]))); print(f' took {c[-1] - c[0]:.1f}', flush=True)


LOCK = []
def card():
    """The one card is shared with another film: everything is loaded first, then this program takes the lock and keeps it until it ends (CARD=<lock file>)."""
    if os.environ.get('CARD') and not LOCK:
        import fcntl
        LOCK.append(open(os.environ['CARD'], 'a')); fcntl.flock(LOCK[0], fcntl.LOCK_SH if os.environ.get('LOCKOPT') == '-s' else fcntl.LOCK_EX)
    if os.environ.get('GO') and not LOCK:                                      # batch.sh holds the lock for several programs: tell it we are loaded, wait for its word
        LOCK.append(1); open(f"{os.environ['GO']}.ready.{os.getpid()}", 'w').close()
        while not os.path.exists(os.environ['GO'] + '.go'): time.sleep(.2)


if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:]; a = dict(k.split('=', 1) for k in q if '=' in k); q = [k for k in q if '=' not in k]
    out, f0, f1, st = q[0], *(int(k) for k in q[1:4]); w, h, spp = (int(k) for k in q[4:7]) if len(q) > 6 else (960, 540, 32); os.makedirs(out, exist_ok=True)
    F = [f for f in range(f0, f1 + 1, st) if not (a.get('skipdone') and os.path.exists(f'{out}/{f:05d}.png'))]
    for p in ('day', 'dusk', 'night'):                                          # one part per scene; give one part per program where memory counts
        G = [(g, *clock.part(g)) for g in F]; G = [(g, f) for g, q, f in G if q == p]
        if G:
            S = build(p, G[0][1], G[-1][1], a); S['expo'] = 0.
            if a.get('twin') == '1' and len(G) > 1: import twin; t0 = time.time(); b4 = clock.part(G[0][0] - 1) if G[0][0] > 1 else ('', 0); twin.make(lambda f: shoot(S, f, '', False), G[0][1], G[1][1], say=say, also=b4[1] if b4[0] == p else None); say(f'twins took {time.time() - t0:.1f} s')
            t0 = time.time(); card()
            kit.use_gpu(bpy.context.scene); film.settings(S, w, h, spp, a); say(f'waited {time.time() - t0:.0f} s for the card'); t0 = time.time()
            for i, (g, f) in enumerate(G):
                shoot(S, f, f'{out}/{g:05d}.png', True, G[i + 1][1] if i + 1 < len(G) else None)
                if time.time() - t0 > float(a.get('hold', 1e9)): say('time is up, the rest comes later'); break
    say('ALL DONE', len(F))
    sys.stdout.flush(); os._exit(0)                                              # once it hung for minutes while tidying up and kept its memory
