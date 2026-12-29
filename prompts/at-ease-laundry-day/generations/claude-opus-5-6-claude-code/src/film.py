"""Draws moving pictures of the film (first clip: 0:20 to 0:25). Every picture can be drawn alone: nothing depends on earlier ones.
  blender -b -P film.py -- <folder> <first> <last> <step> [w h samples] [key=value ...]          frame = 1 + 60 * second
keys: without=ox,village,land,tear,rain,sock,...  exposure=  blur=0  skipdone=1"""
import importlib, json, math, os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, stills
from kit import V, unit
from flight import Curve
from mathutils import Matrix, Vector
ROOT, say, FPS = stills.ROOT, stills.say, 60
sec = lambda f: (f - 1) / FPS


class Camera:
    def __init__(s):
        p = ROOT + '/flow/camera_clip.json'                       # refit20.py, until Astra has taken it over
        C = json.load(open(p if os.path.exists(p) else ROOT + '/flow/camera.json'))
        s.c = Curve([c['t'] for c in C], [[*c['pos'], *c['target'], c['lens']] for c in C])

    def at(s, t):
        q = s.c(t)
        return q[:3], q[3:6], float(q[6])

    def frame(s, t):
        """4x4: columns right, up, back, position."""
        p, g, _ = s.at(t)
        f = unit(g - p); r = unit(np.cross(f, (0, 0, 1.)))
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, np.cross(r, f), -f, p
        return M


def smooth(a, b, x):
    k = min(1., max(0., (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


# ---- wool ------------------------------------------------------------------------------------
class Wool:
    """The knitted sock from the baked flight; yarns get the speed of every point, so motion blur is right."""
    def __init__(s, wet=.55, fuzz=60000):
        import sock
        d = np.load(ROOT + '/sock/flight.npz')
        s.P, s.T, s.sock, s.wet, s.old = d['P'].astype(float), d['T'], sock, wet, []
        s.col = bpy.data.collections.new('SOCK'); bpy.context.scene.collection.children.link(s.col)
        s.mats = sock.wool('wool_red', sock.RED, wet), sock.wool('wool_darn', sock.DARN, wet), sock.wool('wool_inside', tuple(c * .5 for c in sock.RED[:3]) + (1,), wet)
        s.fz = fuzz
        rng = np.random.default_rng(3)
        s.r = rng.random(fuzz), rng.normal(size=(fuzz, 3)), rng.gamma(1.6, .0011, fuzz)[:, None] * (1 - .8 * wet), rng.normal(size=(fuzz, 3)) * .5
        s.r[1][:] /= np.linalg.norm(s.r[1], axis=1, keepdims=True)

    def cloth(s, t):
        k = (t - s.T[0]) * FPS
        i = int(np.clip(math.floor(k + 1e-6), 1, len(s.P) - 3)); x = k - i
        a, b, c, d = s.P[i - 1:i + 3]
        return (b + .5 * x * (c - a + x * (2 * a - 5 * b + 4 * c - d + x * (3 * (b - c) + d - a))))

    def points(s, G):
        k = s.sock
        G = G.reshape(k.RS + 1, k.CS, 3)
        rows, darn = k.yarns(G)
        A = np.concatenate(rows)
        # loose fibres turn with the cloth: their directions are kept in the frame of the nearest ring
        ring = np.repeat(np.arange(len(rows)), [len(r) for r in rows])
        pick = np.clip((s.r[0] * len(A)).astype(int), 1, len(A) - 2)
        c = np.gradient(G.mean(1), axis=0); e = G[:, 0] - G[:, k.CS // 2]
        j = np.clip((ring[pick] + .5) / len(rows) * k.RS, 0, k.RS).astype(int)
        z = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-9)
        x = e - (e * z).sum(1)[:, None] * z; x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
        F = np.stack([x, np.cross(z, x), z], 2)[j]
        d, b = np.einsum('nij,nj->ni', F, s.r[1]), np.einsum('nij,nj->ni', F, s.r[3])
        P0 = A[pick] + d * .0009
        H = np.stack([P0, P0 + (d + b * .3) * s.r[2] * .5, P0 + (d + b) * s.r[2]], 1)
        u, v = np.tile(np.arange(k.CS) / k.CS, k.RS + 1), np.repeat(np.arange(k.RS + 1) / k.RS, k.CS)
        P, _, _, N = k.frames(G, u, v)
        Y, D = k.plies(rows), k.plies(darn, .0005, .0046)
        return [(np.concatenate(Y), [len(q) for q in Y]), (np.concatenate(D), [len(q) for q in D]), (H.reshape(-1, 3), [3] * s.fz), (P - N * .0019, None)]

    def draw(s, t):
        import stay
        was, e = s.old or [None] * 4, .25 / FPS; s.old = []
        A, B, C = s.early.pop(round(t, 6)).result() if round(t, 6) in getattr(s, 'early', {}) else (s.points(s.cloth(t + q)) for q in (-e, 0, e))
        for (p0, _), (p, n), (p1, _), name, rad, m in zip(A, B, C, ('sock_yarn', 'sock_darn', 'sock_fuzz', 'sock_skin'), (.00092, .00058, None, None), (0, 1, 0, 2)):
            v = ((p1 - p0) / (2 * e)).astype('f')
            if n is None:
                k = s.sock; s.skin = p
                if 'faces' not in s.__dict__: s.faces = [(i * k.CS + j, i * k.CS + (j + 1) % k.CS, (i + 1) * k.CS + (j + 1) % k.CS, (i + 1) * k.CS + j) for i in range(k.RS) for j in range(k.CS)]
                o = stay.grid(was[3], name, p, s.faces, v, s.mats[m], s.col)
            else:
                o = stay.curves(was[len(s.old)], name, n, p, np.full(len(p), rad, 'f') if rad else np.tile(np.array([.00006, .00005, .00002], 'f'), len(n)), np.random.default_rng(5).random(len(n)), v, s.mats[m], s.col, 0 if rad else None)
            s.old.append(o)


# ---- rain ------------------------------------------------------------------------------------
class Rain:
    """Real drops that fall through the valley, the same ones from picture to picture. A cube of drops goes with the camera and wraps
    around. Each streak is the way of one drop across the picture while the shutter is open, camera movement included, so the
    object rides on the camera and gets no second blur."""
    def __init__(s, cam, camob, dens=7.3, half=13., seed=8, near=.9, open_=60 / 42, turn=.3):
        import props, sock
        s.cam, s.half, s.near, s.dt, s.sock, s.old, s.turn = cam, half, near, open_ / FPS, sock, None, turn
        rng = np.random.default_rng(seed)
        n = int(dens * (2 * half) ** 3)
        s.p = rng.uniform(-half, half, (n, 3))
        s.size = np.clip(rng.gamma(4., .0003, n), .0005, .0030)
        sp = 9.6 - 10.3 * np.exp(-600 * s.size)
        s.v = np.stack([np.full(n, 1.2), np.full(n, -3.2), -sp], 1) + rng.normal(0, .25, (n, 3))
        s.mat, s.camob = props.rainmat(), camob
        s.col = bpy.data.collections.get('RAIN') or bpy.data.collections.new('RAIN')
        if s.col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(s.col)

    def draw(s, t, lens, roof=()):
        """roof: list of (a, b, radius): nothing falls just below these beams."""
        M = s.cam.frame(t)
        c = M[:3, 3]
        P = (s.p + s.v * t - c + s.half) % (2 * s.half) - s.half + c
        L = (P - c) @ M[:3, :3]
        d = -L[:, 2]
        hx = 18 / lens * 1.10
        ok = (d > s.near) & (d < s.half) & (np.abs(L[:, 0]) < d * hx + .15) & (np.abs(L[:, 1]) < d * hx * 9 / 16 + .25)
        if getattr(s, 'keep', None) is not None: ok &= s.keep              # a part of the drops, while rain begins and ends
        P, v, size, d, rnd = P[ok], s.v[ok], s.size[ok], d[ok], np.flatnonzero(ok)
        keep = np.ones(len(P), bool)
        for a, b, r in roof:
            a, b = V(a), V(b)
            e = b - a
            k = np.clip(((P - a)[:, :2] @ e[:2]) / max(1e-9, e[:2] @ e[:2]), 0, 1)
            q = a + k[:, None] * e
            keep &= ~((np.linalg.norm((P - q)[:, :2], axis=1) < r) & (P[:, 2] < q[:, 2] + r * .8) & (P[:, 2] > q[:, 2] - 3.))
        P, v, size, d, rnd = P[keep], v[keep], size[keep], d[keep], rnd[keep]
        e = s.dt / 2
        Q = []
        for k in (-e, 0, e):                                          # a camera that tilts as fast as the rain falls would turn it into snow: only a third of its turning counts
            W = s.cam.frame(t + k); R = s.cam.frame(t + k * s.turn)[:3, :3]
            Q.append((P + v * k - W[:3, 3]) @ R)
        px = np.linalg.norm(Q[2][:, :2] / -Q[2][:, 2:] - Q[0][:, :2] / -Q[0][:, 2:], axis=1) * lens / 36 * 2560
        s.len = np.percentile(px, [10, 50, 90]).round(1)
        w = np.clip(px / 16, .3, 1) * np.maximum(size * .5, d * 18 / lens / 1280 * .40) * np.clip((s.half - d) / 5., 0, 1) ** .4 * np.clip((d - s.near) / .3, 0, 1)
        import stay
        s.old = stay.curves(s.old, 'rain', [3] * len(P), np.stack(Q, 1), np.repeat(w, 3), (rnd * .6180339) % 1, None, s.mat, s.col, 16384)
        if s.old.parent != s.camob: s.old.parent = s.camob
        return len(P)


class Splash:
    """Rain that hits the finger: every hit throws a few tiny drops that fly for a tenth of a second. Places are fixed on the bones."""
    def __init__(s, H, f0, f1, eye=(-17.58, -27.2, 12.43), at=(-18.4, -26., 12.7), r=1.9, rate=46., seed=4):
        import props
        rng = np.random.default_rng(seed)
        s.P, s.J, s.t0, s.V, s.r, s.old = [], [], [], [], [], None
        for o in stills.meshes('HER', at, r):
            n = o.name.split('_')[1]
            if n in ('moss', 'ivy', 'grass', 'root', 'hang') or 'drips' in o.name or not o.parent or len(o.data.polygons) == 0:
                continue
            M = np.array(o.matrix_world); me = o.data; me.calc_loop_triangles()
            v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            t = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', t); T = v[t.reshape(-1, 3)]
            c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(c, axis=1)
            up = np.abs(c[:, 2]) / np.maximum(a, 1e-12)
            ok = (up > .35) & (np.linalg.norm(T.mean(1) - V(at), axis=1) < r) & (a > 1e-10)
            if not ok.any(): continue
            T, w = T[ok], (a * up)[ok] / 2
            n = rng.poisson(w.sum() * rate * ((f1 - f0) / FPS + .3))
            k = rng.choice(len(T), n, p=w / w.sum()); b = np.sort(rng.random((n, 2)), 1)
            p = T[k, 0] * b[:, :1] + T[k, 1] * (b[:, 1:] - b[:, :1]) + T[k, 2] * (1 - b[:, 1:])
            Mi = np.linalg.inv(np.array(o.parent.matrix_world))
            m = rng.integers(4, 11, n)
            s.P.append(np.repeat(p @ Mi[:3, :3].T + Mi[:3, 3], m, 0)); s.J += [o.parent] * m.sum()
            s.t0.append(np.repeat(rng.uniform(sec(f0) - .25, sec(f1), n), m))
            q = rng.normal(size=(m.sum(), 3)); q[:, 2] = np.abs(q[:, 2]) * 1.1 + .35
            s.V.append(q / np.linalg.norm(q, axis=1, keepdims=True) * rng.uniform(.35, 1.15, (m.sum(), 1)))
            s.r.append(np.clip(rng.gamma(3., .00011, m.sum()), .00012, .0008))
        s.P, s.t0, s.V, s.r = (np.concatenate(q) for q in (s.P, s.t0, s.V, s.r))
        s.names = sorted({j.name for j in s.J}); s.J = np.array([s.names.index(j.name) for j in s.J])
        s.mat = props.water()
        say('splash drops in all', len(s.P), 'on', len(s.names), 'bones')

    def draw(s, t):
        import stay
        a = t - s.t0
        k = np.flatnonzero((a > 0) & (a < .16))
        if not len(k):
            if s.old: stay.cloud(s.old, 'splash', np.zeros((0, 3)), [], [], s.mat, bpy.context.scene.collection)
            return 0
        M = np.array([np.array(bpy.data.objects[n].matrix_world) for n in s.names])[s.J[k]]
        p = np.einsum('nij,nj->ni', M[:, :3, :3], s.P[k]) + M[:, :3, 3]
        a = a[k][:, None]
        g = np.array([0, 0, -9.81])
        P, v = p + s.V[k] * a + .5 * g * a * a, s.V[k] + g * a
        s.old = stay.cloud(s.old, 'splash', P, s.r[k] * np.clip((.16 - a[:, 0]) / .05, 0, 1), v, s.mat, bpy.context.scene.collection)
        return len(k)


class Drips:
    """Drops that gather at the lowest places of the wool after the landing, grow, let go and fall (one of them at 23.45)."""
    def __init__(s, wool, seed=3):
        import props
        rng = np.random.default_rng(seed)
        s.w, s.old, s.props = wool, None, props
        q = wool.cloth(23.6); low = []
        for i in np.unique(np.floor(q[:, 0] / .045).astype(int)):
            k = np.flatnonzero(np.floor(q[:, 0] / .045).astype(int) == i)
            low.append(k[np.argmin(q[k][:, 2])])
        low = sorted(low, key=lambda k: q[k, 2])[:5]
        s.D = [(k, 22.75 + .7 * i + .2 * rng.random() - (.0 if i else 0), .7 if i == 0 else rng.uniform(1.4, 2.4), rng.uniform(.0030, .0046)) for i, k in enumerate(low)]
        s.D[0] = (low[0], 22.70, .75, .0044)                                   # lets go at 23.45

    def draw(s, t):
        prof = [(.35, .15), (.42, 0), (.62, -.35), (.92, -.8), (1., -1.2), (.90, -1.6), (.62, -1.95), (.25, -2.12), (.02, -2.15)]
        n, VP, VF, VV = 14, [], [], []
        for k, a, grow, r in s.D:
            for j in range(4):                                              # the same place fills again
                x = t - a - j * (grow + .15)
                if x < 0: break
                y = max(0., x - grow)
                if y > 1.2: continue
                e = 1 / 240
                at = s.w.cloth(t - y)[k]; v = (s.w.cloth(t - y + e)[k] - s.w.cloth(t - y - e)[k]) / (2 * e)
                z = min(1., x / grow) ** .6
                p = at + (v * y + np.array([0, 0, -4.905 * y * y])) - np.array([0, 0, .001])
                sp = v + np.array([0, 0, -9.81 * y])
                rr, i0 = r * (.25 + .75 * z), len(VP)
                rnd = min(1., y / .05)
                for w, h in prof:
                    a_ = -h / 2.15 * math.pi; w2, h2 = math.sin(min(math.pi, a_ + .12)) * .95, -1.1 - math.cos(a_) * -.95 * -1
                    w3, h3 = w * (1 - rnd) + w2 * rnd, h * (1 - rnd) + (-1.1 + .95 * math.cos(a_)) * rnd
                    VP += [(p[0] + rr * w3 * math.cos(6.2832 * i / n), p[1] + rr * w3 * math.sin(6.2832 * i / n), p[2] + rr * h3) for i in range(n)]; VV += [sp] * n
                for q in range(len(prof) - 1):
                    VF += [(i0 + q * n + i, i0 + q * n + (i + 1) % n, i0 + (q + 1) * n + (i + 1) % n, i0 + (q + 1) * n + i) for i in range(n)]
        if VP or s.old:
            import stay
            s.old = stay.grid(s.old, 'drips', np.array(VP, 'f').reshape(-1, 3), VF, np.array(VV, 'f').reshape(-1, 3), s.props.water(), bpy.context.scene.collection, room=(24 * 126 + 8, 24 * 112))


class Trees:
    """Storm in the trees: the shared tree models bend from the root up, branches swing later, leaves tremble. Same picture from any start."""
    def __init__(s, power=1.):
        s.T, s.A = [], power
        for i, o in enumerate(sorted((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('near_', 'mid_'))), key=lambda o: o.name)):
            p = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', p); p = p.reshape(-1, 3)
            H = float(p[:, 2].max()); z = np.clip(p[:, 2] / H, 0, 1); r = np.hypot(p[:, 0], p[:, 1])
            s.T.append((o, p, z ** 1.7 * H, np.minimum(1., r / (.16 * H)) * z, (p @ np.array([1.1, .9, .7], 'f')), (p @ np.array([9., 7., 11.], 'f')), H, i * 1.7, o.name.startswith('near')))
        s.F = []
        for n in ('VIL_foliage_leaf', 'VIL_foliage_blossom'):
            o = bpy.data.objects.get(n)
            if o:
                p = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', p); s.F.append((o, p.reshape(-1, 3)))
        say('trees that move', len(s.T), 'points', sum(len(q[1]) for q in s.T))

    def draw(s, t):
        w, A = 2 * math.pi, s.A
        for o, p, bend, br, f1, f2, H, ph, near in s.T:
            q = .62 * (20. / H) ** .6
            a = .012 * A * (.8 + .9 * math.sin(w * .42 * q * t + ph) + .45 * math.sin(w * .93 * q * t + ph * 2.3))
            b = .006 * A * (.9 * math.sin(w * .37 * q * t + ph * 1.9 + 1) + .5 * math.sin(w * 1.1 * q * t + ph))
            d = np.empty_like(p)
            k = br * (.0085 * A * min(H, 20.))
            c = np.float32(w * .85 * q * t + ph)
            d[:, 0] = bend * a + k * np.sin(f1 + c); d[:, 1] = bend * b + k * .8 * np.sin(f1 * 1.3 + c * 1.17 + 2); d[:, 2] = k * .55 * np.sin(f1 * .8 + c * 1.31 + 4)
            if near:
                d[:, 2] += .022 * A * br * np.sin(f2 + np.float32(w * 2.9 * t)); d[:, 0] += .018 * A * br * np.sin(f2 * 1.3 + np.float32(w * 2.3 * t))
            o.data.vertices.foreach_set('co', (p + d).ravel()); o.data.update()
        for o, p in s.F:
            h = np.clip((p[:, 2] - 1.) / 5., 0, 1); f = p @ np.array([1.3, 1.1, .9], 'f')
            d = np.stack([h * .06 * np.sin(f + np.float32(w * .8 * t)), h * .05 * np.sin(f * 1.4 + np.float32(w * .95 * t) + 1), h * .03 * np.sin(f * 1.7 + np.float32(w * 1.6 * t) + 2)], 1) * A
            o.data.vertices.foreach_set('co', (p + d.astype('f')).ravel()); o.data.update()


# ---- the scene -------------------------------------------------------------------------------
def linear(ob):
    """All keys of an object straight from one picture to the next."""
    ad = ob.animation_data
    if ad and ad.action:
        for l in ad.action.layers:
            for st in l.strips:
                for b in st.channelbags:
                    for c in b.fcurves:
                        c.keyframe_points.foreach_set('interpolation', [1] * len(c.keyframe_points))


class Clouds:
    """The storm deck drifts with the wind. A flat deck: the direction is looked up shifted by (wind / height) * seconds * its own z, so the
    bright gap at the horizon stays where it is and the clouds overhead travel fastest. No shift at 0:22 (the approved catch)."""
    def __init__(s, speed=.045, t0=22.):
        t = bpy.data.worlds['LAND_sky'].node_tree
        c = next(n for n in t.nodes if n.type == 'TEX_COORD').outputs['Generated']
        to = [l.to_socket for l in c.links if l.to_node.type in ('SEPXYZ', 'SEPARATE_XYZ')]
        sep, com, mul, add = (t.nodes.new(k) for k in ('ShaderNodeSeparateXYZ', 'ShaderNodeCombineXYZ', 'ShaderNodeVectorMath', 'ShaderNodeVectorMath'))
        nor = t.nodes.new('ShaderNodeVectorMath')
        mul.operation, add.operation, nor.operation = 'MULTIPLY', 'ADD', 'NORMALIZE'
        t.links.new(c, sep.inputs[0])
        for i in range(3):
            t.links.new(sep.outputs[2], com.inputs[i])
        t.links.new(com.outputs[0], mul.inputs[0]); t.links.new(c, add.inputs[0]); t.links.new(mul.outputs[0], add.inputs[1]); t.links.new(add.outputs[0], nor.inputs[0])
        for q in to:
            t.links.new(nor.outputs[0], q)
        s.v, s.k, s.t0 = mul.inputs[1], speed, t0
        say('clouds drift, wired to', len(to), 'places')

    def draw(s, t):
        d = -s.k * (t - s.t0)                                         # the picture is looked up against the wind
        s.v.default_value = (-.25 * d, -1. * d, 0.)


def build(f0, f1, a):
    skip = a.get('without', '').split(',')
    if 'land' in skip:
        kit.fresh()
    else:
        bpy.ops.wm.open_mainfile(filepath=ROOT + '/land/land.blend')
    sc = bpy.context.scene
    kit.use_gpu(sc)
    import heron, ox, land, laundry, props
    sc.render.fps, sc.render.fps_base = FPS, 1.
    sc.frame_start, sc.frame_end = f0 - 2, f1 + 2
    H = O = None
    if 'heron' not in skip and stills.add(ROOT + '/heron/heron.blend', 'HER'):
        H = heron.load()
    if 'ox' not in skip and stills.add(ROOT + '/ox/ox.blend', 'OX'):
        O = ox.load(); ox.pose(O, 'catch')
    if 'village' not in skip and stills.add(ROOT + '/village/village.blend', 'VILLAGE'):
        import village
        village.wet(1.); village.shutters(1.)
    sc['wet'] = 1.
    still = {o.name for o in sc.objects}
    S = {'H': H, 'moves': None, 'tear': None}
    if 'trees' not in skip:
        S['trees'] = Trees(float(a.get('storm', 1.)))
    if 'smoke' in skip:
        for q in sc.objects:
            if q.name.startswith('VIL_smoke'):
                q.hide_render = True
    if H:
        heron.pose(H, 'catch'); heron.iris(H, .75)
        bpy.context.view_layer.update()
        S['beads'] = beads(H, props)
        S['splash'] = Splash(H, f0, f1)
        try:
            import heron_move
            heron_move.key(H, f0 - 1, f1 + 1); S['moves'] = heron_move
            say('Heron moves')
        except ImportError as e:
            say('MISSING heron_move', e)
        if 'tear' not in skip:
            try:
                import heron_tear
                heron_tear.load(H, f0 - 1, f1 + 1); S['tear'] = heron_tear
                say('moss tears')
            except ImportError as e:
                say('MISSING heron_tear', e)
    kit.PAINT = 'heron'
    K = kit.Kit(5, 'SM')
    stills.pulleys(K)
    laundry.ropes()
    cam = S['cam'] = Camera()
    c = bpy.data.cameras.new('film'); o = S['camob'] = bpy.data.objects.new('film', c)
    sc.collection.objects.link(o); sc.camera = o
    c.sensor_width, c.clip_start, c.clip_end = 36., .03, 30000
    c.dof.use_dof = True
    o.rotation_mode = 'QUATERNION'
    fl = np.load(ROOT + '/sock/flight.npz')
    S['mid'] = Curve(fl['T'], fl['P'].mean(1))
    last = None
    for f in range(f0 - 2, f1 + 3):
        t = sec(f)
        M = Matrix(cam.frame(t).tolist())
        q = M.to_quaternion()
        if last is not None and q.dot(last) < 0:
            q.negate()
        last = q
        o.location, o.rotation_quaternion = M.translation, q
        c.lens = cam.at(t)[2]
        c.dof.focus_distance, c.dof.aperture_fstop = focus(S, t), 7.
        for d, p in ((o, 'location'), (o, 'rotation_quaternion'), (c, 'lens'), (c, 'dof.focus_distance')):
            d.keyframe_insert(p, frame=f)
    linear(o); linear(c)
    if 'sock' not in skip:
        S['wool'] = Wool(); S['drips'] = Drips(S['wool'])
    if 'rain' not in skip:
        S['rain'] = Rain(cam, o)
    L = {'expo': 0.}
    if 'land' not in skip:
        land.haze_everything()
        L = land.light('storm')
    else:
        kit.daylight(sc, 35, 200)
    if 'land' not in skip and float(a.get('drift', .045)):
        S['clouds'] = Clouds(float(a.get('drift', .045)))
    if 'land' not in skip:
        calm_roofs(float(a.get('shine', .2)))
    for q in a.get('noshine', '').split(','):
        if q in bpy.data.objects:
            bpy.data.objects[q].visible_glossy = False
    S['expo'] = L['expo'] + float(a.get('exposure', .15))
    # nothing that stands still asks for movement
    k = 0
    for ob in sc.objects:
        if ob.type in ('MESH', 'CURVES', 'POINTCLOUD', 'CURVE'):
            ob.cycles.use_deform_motion = False
            if ob.name in still and not (H and up(ob, H.root)):
                ob.cycles.use_motion_blur = False; k += 1
    say('ready, standing still:', k)
    return S


def calm_roofs(shine):
    """Storm: the low bright gap burns wet roofs and paths out to white. The machines keep its full shine, village and land get only
    a part of the shine and all of the light. (Light linking; needs use_light_tree = False.)"""
    A = bpy.data.objects['LAND_gap']
    if A.hide_render or A.data.energy < 1e-3:
        return
    D, X = bpy.data.collections.new('DULL'), bpy.data.collections.new('NOT_DULL')
    own = {'HER', 'OX', 'SOCK', 'RAIN', 'PROPS', 'PEOPLE', 'PEOPLE_home', 'PEOPLE_rope'}
    bright = {o.name for n in own if n in bpy.data.collections for o in bpy.data.collections[n].all_objects}
    for o in bpy.context.scene.objects:
        if o.type in ('MESH', 'CURVE', 'CURVES') and (o.name.startswith(('land_', 'LAND_', 'wall_', 'farm_', 'VIL')) or ('VILLAGE' in bpy.data.collections and o.name in bpy.data.collections['VILLAGE'].all_objects)) and o.name not in bright:
            D.objects.link(o)
    X.children.link(D); X.collection_children[0].light_linking.link_state = 'EXCLUDE'
    e = A.data.energy
    for n, k, g in (('LAND_gap_b', shine, True), ('LAND_gap_c', 1 - shine, False)):
        o = A.copy(); o.data = A.data.copy(); o.name = n; o.data.energy = e * k; o.visible_glossy = g
        bpy.context.scene.collection.objects.link(o); o.light_linking.receiver_collection = D
    A.light_linking.receiver_collection = X
    say('calmer roofs and paths:', len(D.objects), 'objects')


def up(o, root):
    while o:
        if o == root:
            return True
        o = o.parent
    return False


def focus(S, t):
    """What is sharp: the sock, then the seam and the lifting finger, then the wool on the rubber."""
    p, g, _ = S['cam'].at(t)
    f = unit(g - p)
    red = V(S['mid'](t))
    tip = np.array(S['moves'].tip(t))[:3, 3] if S['moves'] else V(-18, -26, 12.8)
    d = lambda q: float((q - p) @ f)
    a, b, c = d(red), d(tip), d(red - np.array([0, .05, 0]))
    k, m = smooth(20.15, 20.6, t), smooth(21.7, 22.35, t)
    return (a * (1 - k) + b * k) * (1 - m) + c * m


def beads(H, props):
    """Rain beads and hanging drops on the last bones of the index finger, fastened to them (seen from 1.3 m at 0:23)."""
    at, eye = V(-17.95, -26.1, 12.75), V(-17.58, -27.2, 12.43)
    out = []
    for i, o in enumerate(stills.meshes('HER', at, 1.1)):
        if o.name.split('_')[1] in ('moss', 'ivy', 'grass') or 'drips' in o.name or not o.parent:
            continue
        b = props.drops([o], at, 1.1, 5200 if 'seg3' in o.name else 700, seed=5 + i, eye=eye, size=(.0007, .0034), lift=.0002, name=f'beads{i}')
        q = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        q = q[np.linalg.norm(q - at, axis=1) < .75]
        parts = [b]
        if len(q) > 20 and 'seg3' in o.name:
            k = np.floor(q[:, 0] / .11).astype(int)
            parts.append(props.hanging(sorted([q[k == j][np.argmin(q[k == j][:, 2])] for j in np.unique(k)], key=lambda p: p[2])[:7], name=f'hang{i}'))
        for b in parts:
            if b:
                M = b.matrix_world.copy(); b.parent = o.parent; b.matrix_parent_inverse = o.parent.matrix_world.inverted(); b.matrix_world = M
                out.append(b.name)
    say('beads on', len(out), out[:6])
    return out


def settings(S, w, h, spp, a):
    sc = bpy.context.scene
    r, y = sc.render, sc.cycles
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    y.samples, y.use_adaptive_sampling, y.adaptive_threshold, y.use_denoising = spp, True, float(a.get('noise', .02)), True
    y.max_bounces, y.diffuse_bounces, y.glossy_bounces, y.transmission_bounces, y.transparent_max_bounces = 10, 3, 5, 8, 24
    y.sample_clamp_indirect, y.use_light_tree, y.caustics_reflective, y.caustics_refractive = 8., False, False, False
    y.use_animated_seed = True
    r.use_motion_blur, r.motion_blur_shutter = a.get('blur', '1') != '0', .5
    r.motion_blur_position = 'CENTER'
    r.use_persistent_data = a.get('keep', '0') == '1'
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    sc.view_settings.exposure = S['expo']
    r.image_settings.file_format, r.image_settings.color_depth = 'PNG', a.get('depth', '8')


def shoot(S, f, path):
    sc = bpy.context.scene
    t = sec(f)
    c0 = time.time()
    sc.frame_set(f)
    c1 = time.time()
    if 'trees' in S:
        S['trees'].draw(t)
    if 'clouds' in S:
        S['clouds'].draw(t)
    if 'wool' in S:
        S['wool'].draw(t); S['drips'].draw(t)
    if 'splash' in S:
        S['splash'].draw(t)
    c2 = time.time()
    n = 0
    if 'rain' in S:
        roof = []
        if S['H']:
            j = S['H'].joints
            q = [np.array(j[k].matrix_world)[:3, 3] for k in ('index_1', 'index_2', 'index_3', 'index_tip')]
            roof = [(q[0], q[1], .34), (q[1], q[2], .28), (q[2], q[3], .22)]
        n = S['rain'].draw(t, S['camob'].data.lens, roof)
    if S['tear'] and hasattr(S['tear'], 'frame'):
        S['tear'].frame(f)
    c3 = time.time()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    say(f'   scene {c1 - c0:.1f} wool {c2 - c1:.1f} rain and moss {c3 - c2:.1f} drawing {time.time() - c3:.1f}')
    return n


if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:]
    a = dict(k.split('=', 1) for k in q if '=' in k)
    q = [k for k in q if '=' not in k]
    out, f0, f1, st = q[0], *(int(k) for k in q[1:4])
    w, h, spp = (int(k) for k in q[4:7]) if len(q) > 6 else (640, 360, 16)
    os.makedirs(out, exist_ok=True)
    F = [f for f in range(f0, f1 + 1, st) if not (a.get('skipdone') and os.path.exists(f'{out}/{f:05d}.png'))]
    if F:
        S = build(F[0], F[-1], a)
        settings(S, w, h, spp, a)
        for f in F:
            t0 = time.time()
            n = shoot(S, f, f'{out}/{f:05d}.png')
            say(f'frame {f} second {sec(f):.2f} drops {n} took {time.time() - t0:.1f}')
    say('ALL DONE', len(F))
