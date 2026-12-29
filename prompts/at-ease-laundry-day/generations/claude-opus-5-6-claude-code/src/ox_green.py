"""Forty years of growth on the Ox: moss, grass, ferns, birch saplings, ivy. Rays from the sky onto the resting
machine decide where rain and seeds stayed. Everything is instanced (geometry nodes, prototypes in the collection
OX_plants) and hangs on the joint of the part it grows on. Fixed seed."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
from kit import V, euler, frame, unit
from ox_kit import smooth, vnoise
from ox_mats import mat, srgb

X, Y, Z = np.eye(3)
NOT_ON = ('drops', 'lens', 'carriage', 'tube', 'iris', 'lamp', 'eyebox', 'set_', 'jaw', 'door', 'bay', 'neckhose', 'neckram', 'neck', 'pulley')


# ---- materials ---------------------------------------------------------------------------------------------
def leafy(name, a, b, dry, rough=.55, trans=.35, vary=.5, scale=8.):
    m, N = mat(name)
    rnd = N.new('ShaderNodeObjectInfo').outputs['Random']
    P = N.new('ShaderNodeNewGeometry').outputs['Position']
    big = N.noise(P, .8, 3)
    f = N.noise(P, scale, 4)
    k = N.add(N.mul(rnd, vary), N.mul(f, 1 - vary))
    c = N.mix(N.step(k, .25, .75), a, b)
    c = N.mix(N.mul(N.step(N.add(N.mul(big, .7), N.mul(rnd, .3)), .50, .68), .75), c, dry)
    c, r, w = N.wetten(c, rough, .72, .22)
    d = N.bsdf(c, r, 0., None, Specular_IOR_Level=.4)
    t = N.new('ShaderNodeBsdfTranslucent')
    N.put(t.inputs[0], N.mix(.5, c, b))
    x = N.new('ShaderNodeMixShader')
    x.inputs[0].default_value = trans
    N.t.links.new(d.outputs[0], x.inputs[1])
    N.t.links.new(t.outputs[0], x.inputs[2])
    N.out(x.outputs[0])
    return m


def bark():
    m, N = mat('ox_birch')
    P = N.attr('rest')
    n = N.noise(P, 14., 5, .6, stretch=(1., 1., 4.))
    c = N.mix(N.step(n, .55, .66), srgb(168, 160, 146), srgb(44, 38, 33))
    c = N.mix(N.mul(N.step(N.noise(P, 3., 4), .45, .7), .5), c, srgb(96, 98, 76))
    c, r, w = N.wetten(c, .8, .6, .35)
    N.out(N.bsdf(c, r, 0., N.bump(n, .004, .7)))
    return m


kit.MAKERS.update({
    'ox_moss': lambda: leafy('ox_moss', srgb(52, 60, 20), srgb(118, 126, 42), srgb(98, 88, 44), .8, .25, .35, 30.),
    'ox_ivy': lambda: leafy('ox_ivy', srgb(46, 66, 26), srgb(108, 128, 52), srgb(96, 96, 46), .36, .32, .6),
    'ox_grass': lambda: leafy('ox_grass', srgb(62, 78, 30), srgb(118, 128, 58), srgb(150, 138, 92), .6, .35, .6),
    'ox_fern': lambda: leafy('ox_fern', srgb(48, 70, 26), srgb(96, 118, 48), srgb(112, 96, 52), .55, .35, .5),
    'ox_birchleaf': lambda: leafy('ox_birchleaf', srgb(74, 98, 34), srgb(132, 148, 62), srgb(140, 140, 66), .45, .4, .5),
    'ox_dead': lambda: leafy('ox_dead', srgb(58, 44, 32), srgb(104, 82, 56), srgb(84, 66, 48), .75, .1, .7),
    'ox_vine': lambda: leafy('ox_vine', srgb(54, 45, 33), srgb(92, 80, 60), srgb(70, 62, 44), .8, .0, .5),
    'ox_birch': bark,
})


# ---- prototypes ----------------------------------------------------------------------------------------------
class Bag:
    def __init__(self):
        self.P, self.F, self.M, self.n, self.slots = [], [], [], 0, []

    def add(self, P, F, m):
        P, F = np.asarray(P, float), np.asarray(F, int)
        if m not in self.slots:
            self.slots.append(m)
        self.P.append(P)
        self.F.append(F + self.n)
        self.M.append(np.full(len(F), self.slots.index(m)))
        self.n += len(P)

    def mesh(self, name, smooth_=False):
        P, F, M = np.concatenate(self.P), np.concatenate(self.F), np.concatenate(self.M)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.astype('f').ravel())
        me.loops.add(F.size)
        me.loops.foreach_set('vertex_index', F.astype('i').ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3).astype('i'))
        me.polygons.foreach_set('material_index', M.astype('i'))
        me.polygons.foreach_set('use_smooth', np.full(len(F), smooth_))
        me.update(calc_edges=True)
        for m in self.slots:
            me.materials.append(kit.material(m))
        kit.bake_rest(me)
        return me


def many(R, T, S, P, F):
    """Copies of the small mesh (P, F): R (k,3,3), T (k,3), S (k,)"""
    k, n = len(T), len(P)
    Q = np.einsum('kij,nj->kni', R, P) * np.asarray(S)[:, None, None] + T[:, None]
    return Q.reshape(-1, 3), (F[None] + np.arange(k)[:, None, None] * n).reshape(-1, 3)


def rots(z, spin):
    """Frames with their z along the given directions, spun about it."""
    z = z / np.linalg.norm(z, axis=1, keepdims=True)
    a = np.where(np.abs(z[:, 2:]) < .95, Z[None], X[None])
    x = np.cross(a, z)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(z, x)
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    return np.stack([x * c + y * s, y * c - x * s, z], -1)


def tube(b, pts, r0, r1, m, seg=5):
    Q = np.asarray(pts, float)
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.cross(T, V(.31, .22, .92))
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(T, A)
    a = np.arange(seg) * 2 * np.pi / seg
    r = np.linspace(r0, r1, len(Q))[:, None, None]
    P = (Q[:, None] + r * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3)
    F = []
    for i in range(len(Q) - 1):
        for j in range(seg):
            p, q = i * seg + j, i * seg + (j + 1) % seg
            F += [(p, q, q + seg), (p, q + seg, p + seg)]
    b.add(P, F, m)


def leaf_ivy():
    h = np.array([(0, -.04), (.20, -.17), (.47, -.04), (.33, .17), (.55, .43), (.24, .45), (0, 1.)])
    o = np.concatenate([h, (h[1:-1] * (-1, 1))[::-1]])
    P = np.concatenate([[(0, .22)], o])
    z = .16 * np.abs(P[:, 0]) - .10 * P[:, 1] ** 2
    n = len(o)
    return np.column_stack([P, z]), np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])


def leaf_plain(w=.42):
    P = np.array([(0, 0, 0), (w, .42, .07), (0, 1, -.08), (-w, .42, .07), (0, .45, 0)])
    return P, np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])


def protos(g):
    col = {}

    def out(kind, i, b, sm=False):
        c = col.setdefault(kind, bpy.data.collections.new('OX_plants_' + kind))
        ob = bpy.data.objects.new(f'OXP_{kind}_{i}', b.mesh(f'OXP_{kind}_{i}', sm))
        c.objects.link(ob)
    # moss: a cushion of small leafy shoots, 10 cm across
    lp, lf = np.array([(-.22, 0, 0), (.22, 0, 0), (0, .9, .35)]), np.array([(0, 1, 2)])
    for i in range(5):
        b = Bag()
        n = 420
        a, q = g.uniform(0, 2 * np.pi, n), .05 * np.sqrt(g.uniform(0, 1, n))
        lob = 1 + .28 * np.sin(2 * a + i) + .18 * np.sin(3 * a + 2 * i)
        p = np.stack([q * lob * np.cos(a), q * lob * np.sin(a)], 1)
        dome = .020 * np.sqrt(np.maximum(0, 1 - (q / .052) ** 2)) + .006 * vnoise(np.column_stack([p, p[:, 0] * 0 + i]), 60., 3)[:, 0]
        top = np.column_stack([p, dome])
        d = np.column_stack([p * 9, np.full(n, .55)]) + g.normal(0, .22, (n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        for k in range(5):                                          # whorls of tiny leaves up each shoot
            at = top + d * (.0032 * k - .004)
            for s in range(2):
                b.add(*many(rots(d, g.uniform(0, 6.28, n)), at, g.uniform(.0042, .0068, n) * (1 - .10 * k), lp, lf), 'ox_moss')
        out('moss', i, b)
    # grass tufts, 25 cm
    for i in range(4):
        b = Bag()
        for _ in range(46):
            a, h, w = g.uniform(0, 6.28), g.uniform(.10, .30), g.uniform(.0022, .0042)
            c, lean = V(*(g.normal(0, .022, 2)), 0), g.uniform(.05, .55)
            t = np.linspace(0, 1, 6)
            dr, sd = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
            mid = c + np.outer(t ** 1.8 * lean * h, dr) + np.outer(h * (t - .28 * lean * t ** 3), Z)
            wd = (w * (1 - t ** 2.2) + .0002)[:, None] * sd
            P = np.concatenate([mid - wd, mid + wd])
            F = [q for k in range(5) for q in ((k, k + 1, k + 7), (k, k + 7, k + 6))]
            b.add(P, F, 'ox_grass')
        out('grass', i, b)
    # ferns, 45 cm fronds
    for i in range(3):
        b = Bag()
        for j in range(8):
            a, L = 2 * np.pi * (j + g.uniform(-.3, .3)) / 8, g.uniform(.28, .5)
            t = np.linspace(0, 1, 9)
            dr, sd = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
            path = np.outer(L * .75 * t, dr) + np.outer(L * (.75 * t - .72 * t ** 2.4), Z)
            tube(b, path, .0022, .0006, 'ox_fern', 3)
            for u in np.linspace(.14, .98, 19):
                q = np.array([np.interp(u, t, path[:, k]) for k in range(3)])
                w = L * .26 * math.sin(math.pi * min(1, u * .82 + .16)) ** .8
                for s in (-1, 1):
                    tip = q + sd * s * w + dr * w * .28 - Z * w * .18
                    f = dr * L * .021
                    b.add([q - f, q + f, tip, (q + tip) / 2 + f * 1.3 + Z * .004], [(0, 1, 3), (0, 3, 2)], 'ox_fern')
        out('fern', i, b)
    # single leaves
    for kind, m, L in (('ivy', 'ox_ivy', (.052, .066, .080)), ('dead', 'ox_dead', (.035, .045, .055))):
        for i, l in enumerate(L):
            b = Bag()
            P, F = leaf_ivy() if kind == 'ivy' else leaf_plain()
            if kind == 'dead':
                P = P + np.column_stack([0 * P[:, 0], 0 * P[:, 0], .35 * P[:, 0] ** 2 + .12 * np.sin(P[:, 1] * 4 + i)])
            b.add(P * l, F, m)
            out(kind, i, b)
    # birch saplings, 2 to 3.5 m
    for i, H in enumerate((3.4, 2.7, 2.1)):
        b = Bag()
        t = np.linspace(0, 1, 16)
        bow = g.normal(0, .10, 2)
        trunk = np.column_stack([bow[0] * t ** 2 * H + .03 * np.sin(t * 9 + i), bow[1] * t ** 2 * H + .03 * np.cos(t * 7), H * t])
        tube(b, trunk, .010 * H, .003, 'ox_birch', 7)
        lv, lf = leaf_plain(.36)
        LP, LD = [], []
        for u in np.concatenate([np.linspace(.16, .97, int(21 * H / 2))]):
            q = np.array([np.interp(u, t, trunk[:, k]) for k in range(3)])
            a, L = g.uniform(0, 6.28), H * .34 * (1.05 - u) ** .7 * g.uniform(.7, 1.15)
            d = V(math.cos(a), math.sin(a), g.uniform(.45, 1.5))
            s = np.linspace(0, 1, 7)
            br = q + np.outer(s * L, unit(d)) - np.outer(.22 * L * s ** 2, Z)
            tube(b, br, .0034 * H * (1.1 - u), .0009, 'ox_birch', 4)
            for v in np.linspace(.25, 1, 6):
                c = np.array([np.interp(v, s, br[:, k]) for k in range(3)])
                e = unit(d + g.normal(0, .7, 3)) * L * .30
                tw = c + np.outer(np.linspace(0, 1, 4), e) - np.outer(np.linspace(0, 1, 4) ** 2 * L * .10, Z)
                tube(b, tw, .0016, .0005, 'ox_birch', 3)
                k = int(g.integers(11, 19))
                w = g.uniform(.1, 1, k)
                LP.append(np.array([[np.interp(x, np.linspace(0, 1, 4), tw[:, j]) for j in range(3)] for x in w]))
                LD.append(np.column_stack([g.normal(0, 1, (k, 2)), g.uniform(-1.1, .1, k)]))
        LP, LD = np.concatenate(LP), np.concatenate(LD)
        R = rots(np.cross(LD, g.normal(0, 1, LD.shape)), g.uniform(0, 6.28, len(LD)))
        b.add(*many(R, LP, g.uniform(.040, .072, len(LP)), lv, lf), 'ox_birchleaf')
        out('birch', i, b)
    return col


def scatter_group(kind, col):
    """Points with 'rot' (euler), 'sca', 'idx' -> instances of the collection."""
    t = bpy.data.node_groups.new('OX_scatter_' + kind, 'GeometryNodeTree')
    t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i, o, n, c = (t.nodes.new(k) for k in ('NodeGroupInput', 'NodeGroupOutput', 'GeometryNodeInstanceOnPoints', 'GeometryNodeCollectionInfo'))
    c.inputs['Collection'].default_value = col
    c.inputs['Separate Children'].default_value = True
    c.inputs['Reset Children'].default_value = True
    n.inputs['Pick Instance'].default_value = True
    L = t.links.new
    L(i.outputs[0], n.inputs['Points'])
    L(c.outputs[0], n.inputs['Instance'])
    for a, ty, s in (('rot', 'FLOAT_VECTOR', 'Rotation'), ('sca', 'FLOAT', 'Scale'), ('idx', 'INT', 'Instance Index')):
        q = t.nodes.new('GeometryNodeInputNamedAttribute')
        q.data_type = ty
        q.inputs['Name'].default_value = a
        L(q.outputs['Attribute'], n.inputs[s])
    L(n.outputs[0], o.inputs[0])
    return t


# ---- where things grow ----------------------------------------------------------------------------------------
class Ground:
    """The resting machine as one surface that rays can hit."""
    def __init__(self, K):
        P, F, own, self.names, n = [], [], [], [], 0
        for name, ob in K.parts.items():
            if name.startswith(NOT_ON) or ob.parent is None:
                continue
            me = ob.data
            me.calc_loop_triangles()
            co = np.empty(len(me.vertices) * 3, 'f')
            me.vertices.foreach_get('co', co)
            tr = np.empty(len(me.loop_triangles) * 3, 'i')
            me.loop_triangles.foreach_get('vertices', tr)
            P.append(co.reshape(-1, 3))
            F.append(tr.reshape(-1, 3) + n)
            own.append(np.full(len(tr) // 3, len(self.names)))
            self.names.append((name, ob.parent.name[len(K.prefix) + 1:]))
            n += len(me.vertices)
        P, F, self.own = np.concatenate(P), np.concatenate(F), np.concatenate(own)
        me = bpy.data.meshes.new('tmp')
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.ravel())
        me.loops.add(F.size)
        me.loops.foreach_set('vertex_index', F.astype('i').ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3).astype('i'))
        me.update(calc_edges=True)
        ob = bpy.data.objects.new('tmp', me)
        bpy.context.scene.collection.objects.link(ob)
        self.tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)

    def fall(self, xy, z0=40.):
        """Rays straight down. -> points, normals, part index (-1 = missed)"""
        P, N, I = np.zeros((len(xy), 3)), np.zeros((len(xy), 3)), np.full(len(xy), -1)
        dn = Vector((0, 0, -1))
        zz = np.broadcast_to(z0, len(xy))
        for i, (x, y) in enumerate(xy):
            p, n, f, _ = self.tree.ray_cast(Vector((x, y, float(zz[i]))), dn)
            if p is not None:
                P[i], N[i], I[i] = p, n, self.own[f]
        N *= np.where(N[:, 2:] < 0, -1, 1)
        return P, N, I

    def near(self, p, r=1.):
        q, n, f, d = self.tree.find_nearest(Vector(p), r)
        return (None, None, -1) if q is None else (np.array(q), np.array(n), int(self.own[f]))


def grow(K):
    g = np.random.default_rng(1986)
    G = Ground(K)
    col = protos(g)
    grp = {k: scatter_group(k, c) for k, c in col.items()}
    bag = {}                                                     # (kind, joint) -> rows

    def put(kind, part, P, N, sca, up=0.):
        """up 0 = stands on the surface, 1 = grows to the sky"""
        P, N = np.atleast_2d(P), np.atleast_2d(N)
        z = N * (1 - up) + Z * up
        R = rots(z, g.uniform(0, 6.28, len(P)))
        bag.setdefault((kind, G.names[part][1]), []).append((P, R, np.broadcast_to(sca, len(P)).copy()))

    # --- moss and grass from a rain of rays
    s = .072
    xx, yy = np.meshgrid(np.arange(13, 40.5, s), np.arange(-3, 28, s))
    xy = np.stack([xx, yy], -1).reshape(-1, 2) + g.uniform(-.5, .5, (xx.size, 2)) * s
    P, N, I = G.fall(xy)
    ok = I >= 0
    P, N, I = P[ok], N[ok], I[ok]
    nm = np.array([n for n, j in G.names])[I]
    wt = np.full(len(P), .30)
    for k, w in dict(back=.52, shelf=.95, collar=.55, pauldron_L=.60, pauldron_R=.60, skirt=.5, thigh_R=.55, thigh_L=.2, foot_R=.62, toes_R=.55, foot_L=.6, shin_L=.6, forearm_R=.46, upperarm_R=.42, upperarm_L=.35, headshell=.34,
                     headarmor=.22, headfront=.10, headfit=.05, palm=.55, gun=.26, barrel=.0, bracefeet=.75, bracemount=.1, chest=.35, body_fit=.1).items():
        wt[nm == k] = w
    big, mid = vnoise(P, .42, 5)[:, 0], vnoise(P, 1.7, 6)[:, 1]
    lie = smooth(N[:, 2], .30, .92)
    crown = smooth(P[:, 2], 22.3, 23.) * (nm == 'back')
    f = wt * lie * (1 + .9 * big + .55 * mid) + .25 * crown * (.4 + big)
    fine_ = vnoise(P, 5.5, 12)[:, 0]
    m = (f + .10 * fine_ > .40 + g.uniform(-.05, .05, len(P))) & (P[:, 0] > 17.8)
    k = np.nonzero(m)[0]
    for part in np.unique(I[k]):
        q = k[I[k] == part]
        put('moss', part, P[q] - N[q] * .006, N[q], g.uniform(.8, 1.25, len(q)) * (.55 + 2.6 * np.clip(f[q] - .36, 0, .38)), .15)
    # grass and ferns only where soil could gather: flat or in a trough
    soil = m & (N[:, 2] > .86) & (f > .56)
    q = np.nonzero(soil & (g.uniform(0, 1, len(P)) < .16 + .30 * np.isin(nm, ('shelf', 'back'))))[0]
    for part in np.unique(I[q]):
        w = q[I[q] == part]
        put('grass', part, P[w], N[w], g.uniform(.6, 1.5, len(w)), .8)
    q = np.nonzero(soil & (f > .62) & np.isin(nm, ('shelf', 'back', 'pauldron_L', 'pauldron_R', 'collar', 'thigh_R', 'foot_R')) & (g.uniform(0, 1, len(P)) < .018))[0]
    for i in q:
        put('fern', I[i], P[i], N[i], g.uniform(.6, 1.25), .75)
    # saplings: a few, each where something could root
    for x, y, kd, sc in ((30.6, 5.6, 0, 1.), (31.3, 8.5, 1, 1.), (29.6, 9.6, 2, .95), (26.3, 3.5, 2, 1.05), (26.2, 10.9, 1, .92), (24.6, 15.4, 2, .9), (24.9, -.9, 2, .72), (31.9, 6.4, 2, .8)):
        p, n, i = G.fall(np.array([(x, y)]))
        if i[0] < 0:
            continue
        bag.setdefault((f'birch{kd}', G.names[i[0]][1]), []).append((p - Z * .03, rots(np.array([Z + V(*g.normal(0, .07, 2), 0)]), g.uniform(0, 6.28, 1)), np.array([sc])))
        a, d = g.uniform(0, 6.28, 90), .38 * np.sqrt(g.uniform(0, 1, 90))
        q, w, j = G.fall(np.column_stack([x + d * np.cos(a), y + d * np.sin(a)]))
        o = j == i[0]
        put('moss', i[0], q[o], w[o], g.uniform(1.4, 2.6, o.sum()), .3)
        put('grass', i[0], q[o][:26], w[o][:26], g.uniform(.6, 1.2, len(q[o][:26])), .8)

    # --- the lower lip of the slit: fine cushions, a few dead leaves
    xy = np.column_stack([g.uniform(18.25, 19.05, 2600), g.uniform(4.55, 9.45, 2600)])
    P, N, I = G.fall(xy, 21.35)
    f = vnoise(P, 1.1, 9)[:, 0] + .6 * vnoise(P, 4., 8)[:, 1] + .35 * np.abs(P[:, 1] - 7) / 2.4
    o = (I >= 0) & (N[:, 2] > .25) & (P[:, 2] > 20.3) & (P[:, 2] < 21.1) & (f > .22)
    for part in np.unique(I[o]):
        q = o & (I == part)
        put('moss', part, P[q] - N[q] * .003, N[q], g.uniform(.35, .85, q.sum()), .2)
    o = np.nonzero((I >= 0) & (N[:, 2] > .8) & (P[:, 2] < 21.1) & (P[:, 2] > 20.3) & (g.uniform(0, 1, len(P)) < .022))[0]
    for i in o:
        put('dead', I[i], P[i] + Z * .004, unit(N[i] + g.normal(0, .25, 3)), g.uniform(.8, 1.2))

    # --- ivy: stems creep over the steel or hang from an edge
    stems = {}

    def ivy(path, normals, part, dens=26, size=(.75, 1.35), r=.006, bush=.022):
        path = np.asarray(path)
        if len(path) < 4:
            return
        jt = G.names[part][1]
        stems.setdefault(jt, []).append((path, r))
        L = np.linalg.norm(np.diff(path, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(L)])
        n = max(2, int(s[-1] * dens))
        t = np.sort(g.uniform(0, s[-1], n))
        q = np.stack([np.interp(t, s, path[:, k]) for k in range(3)], 1)
        nn = np.stack([np.interp(t, s, np.asarray(normals)[:, k]) for k in range(3)], 1)
        nn = nn / np.linalg.norm(nn, axis=1, keepdims=True)
        z = nn + g.normal(0, .38, (n, 3)) + Z * .25
        z /= np.linalg.norm(z, axis=1, keepdims=True)
        dn = -Z + g.normal(0, .55, (n, 3))                               # tips point down, blades face outwards
        y = dn - z * (dn * z).sum(1, keepdims=True)
        y /= np.linalg.norm(y, axis=1, keepdims=True)
        R = np.stack([np.cross(y, z), y, z], -1)
        q = q + nn * g.uniform(.012, .05, (n, 1)) + g.normal(0, bush, (n, 3))
        taper = 1 - .45 * (t / s[-1]) ** 2
        bag.setdefault(('ivy', jt), []).append((q, R, g.uniform(*size, n) * taper))

    def creep(p, d, L, step=.07, dens=24):
        """Climb over the surface from p, first in direction d, always a bit upwards."""
        q, n, part = G.near(p)
        if part < 0:
            return
        Q, NN, first = [], [], G.names[part][1]
        d = unit(d)
        for _ in range(int(L / step)):
            Q.append(q + n * .010)
            NN.append(n)
            d = unit(d * .86 + Z * .10 + g.normal(0, .20, 3))
            d = unit(d - n * (d @ n))
            a, b, c = G.near(q + d * step + n * .02, .25)
            if c < 0 or G.names[c][1] != first or np.linalg.norm(a - q) < step * .2:
                break
            q, n = a, b if b @ n > 0 or abs(b @ n) < .2 else -b
        ivy(Q, NN, part, dens)

    def hang(p, n, part, L, step=.08):
        """Over the edge and down, kept off the steel behind it."""
        o = unit(n * V(1, 1, 0) + 1e-6)
        Q, NN = [p + Z * .01 - o * .25, p + Z * .035], [n, n]
        q, v = p + Z * .02, unit(o * .8 + Z * .1)
        w, ph = g.normal(0, .09, 2), g.uniform(0, 6)
        for k in range(int(L / step)):
            v = unit(v * .62 + V(0, 0, -.62) + V(w[0] * math.sin(k * .3 + ph), w[1] * math.cos(k * .23 + ph), 0))
            q = q + v * step
            a, b, c = G.near(q, .16)
            if c >= 0:
                away = q - a
                dist = np.linalg.norm(away)
                b = b if b @ away > 0 else -b
                if dist < .07:
                    q = a + b * .07
            if q[2] < .4:
                break
            Q.append(q)
            NN.append(o)
        ivy(Q, NN, part, 34, (.9, 2.1), .0055, .05)
    # edges: a drop of more than 1.2 m next to a surface that carries growth
    s = .16
    xx, yy = np.meshgrid(np.arange(19, 34, s), np.arange(-3, 28, s))
    P, N, I = G.fall(np.stack([xx, yy], -1).reshape(-1, 2))
    H = np.where(I >= 0, P[:, 2], 0.).reshape(xx.shape)
    want = dict(pauldron_L=270, pauldron_R=170, back=230, shelf=20, upperarm_R=60, forearm_R=70, collar=45, thigh_R=50, skirt=26, gun=12)
    hold = {}
    for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        J = np.roll(H, (-a, -b), (0, 1))
        for i in np.nonzero(((H - J) > 1.2).ravel() & (I >= 0))[0]:
            hold.setdefault(G.names[I[i]][0], []).append((i, V(b, a, 0)))
    for part, n in want.items():
        e = hold.get(part, [])
        if not e:
            continue
        c = np.array([P[i] for i, _ in e])
        k = np.exp(3.4 * vnoise(c, .38, 21)[:, 0])
        # a few heavy bunches: long in the middle, short and thick at the sides, rooted in a mat on top; bare steel between them
        left = n
        for j in g.choice(len(e), min(len(e), 60), False, k / k.sum()):
            if left <= 0:
                break
            m, W, long_ = int(np.clip(g.gamma(2.2, 5.5), 2, 30)), g.uniform(.22, .75), float(np.clip(g.gamma(3.4, .95), .8, 7.)) * (.55 if part in ('gun', 'skirt') else 1.)
            left -= m
            d = np.linalg.norm(c - c[j], axis=1)
            near = np.nonzero(d < W * 2.2)[0]
            for t in g.choice(near, m, True, (lambda w: w / w.sum())(np.exp(-(d[near] / W) ** 2) + 1e-6)):
                i, o = e[t]
                q = P[i] + V(*g.uniform(-.08, .08, 2), 0)
                hang(q, unit(o + N[i] * .4), I[i], max(.3, long_ * math.exp(-(d[t] / W) ** 2 * .8) * g.uniform(.25, 1.05)))
                if g.uniform() < .5:
                    creep(P[i] - o * .15, -o + g.normal(0, .7, 3), g.uniform(.5, 1.8), .08, 40)
    # creepers up the standing leg, the kneeling shin, the brace feet and the back
    for c, rr, n, z, L in ((V(17.4, 14, 0), 2.7, 26, (.3, 1.4), (1.5, 6.5)), (V(18.0, 13.9, 0), 2.1, 24, (2.4, 4.), (2, 6)), (V(31, 2.4, 0), 3.4, 26, (.4, 2.2), (1., 4.5)), (V(27, 2.3, 0), 2.2, 14, (.6, 3.4), (1.5, 6)),
                           (V(30.5, 7, 0), 5.2, 34, (12.8, 19.), (2, 7)), (V(18.9, 2.05, 0), .9, 5, (.2, .4), (.4, 1.2)), (V(18.9, -2.05, 0), .9, 5, (.2, .4), (.4, 1.2))):
        for _ in range(n):
            a = g.uniform(0, 6.28)
            creep(c + V(rr * math.cos(a), rr * math.sin(a), g.uniform(*z)), Z + g.normal(0, .5, 3), g.uniform(*L))
    for _ in range(7):                                                      # beside the slit, never over it
        creep(V(18.6, g.choice([3.9, 3.75, 10.25]) + g.normal(0, .12), g.uniform(20.3, 20.7)), Z + g.normal(0, .4, 3), g.uniform(.6, 1.7), .035, 34)

    # --- build
    tot = {}
    for (kind, jt), rows in bag.items():
        P, R, S = (np.concatenate([r[i] for r in rows]) for i in range(3))
        idx = np.full(len(P), int(kind[5:])) if kind.startswith('birch') else g.integers(0, len(col[kind].objects), len(P))
        kd = 'birch' if kind.startswith('birch') else kind
        me = bpy.data.meshes.new(f'OX_g_{kind}_{jt}')
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.astype('f').ravel())
        e = np.column_stack([np.arctan2(R[:, 2, 1], R[:, 2, 2]), np.arcsin(np.clip(-R[:, 2, 0], -1, 1)), np.arctan2(R[:, 1, 0], R[:, 0, 0])])
        for n, ty, d, f_ in (('rot', 'FLOAT_VECTOR', e, 'vector'), ('sca', 'FLOAT', S, 'value'), ('idx', 'INT', idx, 'value')):
            a = me.attributes.new(n, ty, 'POINT')
            a.data.foreach_set(f_, np.asarray(d, 'i' if ty == 'INT' else 'f').ravel())
        ob = bpy.data.objects.new(me.name, me)
        K.col.objects.link(ob)
        K.hang(ob, jt)
        ob.modifiers.new('grow', 'NODES').node_group = grp[kd]
        tot[kd] = tot.get(kd, 0) + len(P)
    for jt, S in stems.items():
        b = Bag()
        for path, r in S:
            tube(b, path, r, r * .35, 'ox_vine', 4)
        ob = bpy.data.objects.new('OX_g_vines_' + jt, b.mesh('OX_g_vines_' + jt, True))
        K.col.objects.link(ob)
        K.hang(ob, jt)
    tris = {k: sum(len(o.data.polygons) for o in c.objects) for k, c in col.items()}
    print('GREEN', tot, 'prototype triangles', sum(tris.values()), 'seen triangles', sum(int(tot.get(k, 0) * v / max(1, len(col[k].objects))) for k, v in tris.items()))
