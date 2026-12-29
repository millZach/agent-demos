"""What has grown on the Heron in forty years: moss, ivy, grass, and the moss that holds its resting hand.

Moss is made of a few feathery clumps that are copied by geometry nodes (one object per joint). Ivy leaves are plain
meshes. Hanging strands sit on empties that follow their joint but always hang straight down (HER_hang_*).
Objects named HER_moss_rest* show in pose 'rest', HER_moss_catch* in every other pose (see heron.pose)."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
from kit import V, unit
from heron_kit import HPart, noise3

RNG = np.random.default_rng(404)
Z = V(0, 0, 1)


def rows(N):
    return N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)


# ================================================================================================
# building blocks
# ================================================================================================
class Soup:
    """Collects vertices and faces, with one vector attribute per vertex."""
    def __init__(s):
        s.P, s.A, s.F, s.M, s.n = [], [], [], [], 0

    def add(s, P, F, m, A=None):
        P, F = np.asarray(P, float).reshape(-1, 3), np.asarray(F, int)
        s.P.append(P)
        s.A.append(np.zeros((len(P), 3)) if A is None else np.asarray(A, float).reshape(-1, 3))
        s.F.append(F + s.n)
        s.M.append(np.full(len(F), m))
        s.n += len(P)

    def tris(s):
        return sum(len(f) for f in s.F)

    def mesh(s, name, mats):
        me = bpy.data.meshes.new(name)
        P, F = np.concatenate(s.P), np.concatenate(s.F)
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.astype('f').ravel())
        me.loops.add(len(F) * 3)
        me.loops.foreach_set('vertex_index', F.astype('i').ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3, dtype='i'))
        me.polygons.foreach_set('material_index', np.concatenate(s.M).astype('i'))
        me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        a = me.attributes.new('luv', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', np.concatenate(s.A).astype('f').ravel())
        a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', P.astype('f').ravel())
        for m in mats:
            me.materials.append(kit.material(m))
        me.update()
        me.validate()
        return me


def tube(S, pts, r0, r1, m, n=5):
    """Round stem along a polyline, getting thinner."""
    P = np.asarray(pts, float)
    k = len(P)
    T = rows(np.gradient(P, axis=0))
    a = np.where(np.abs(T[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    X = rows(np.cross(a, T))
    Y = np.cross(T, X)
    q = np.arange(n) * 2 * math.pi / n
    r = np.linspace(r0, r1, k)[:, None, None]
    G = P[:, None] + r * (np.cos(q)[None, :, None] * X[:, None] + np.sin(q)[None, :, None] * Y[:, None])
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij')
    a_, b_, c_, d_ = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
    F = np.concatenate([np.stack([a_, b_, c_], -1).reshape(-1, 3), np.stack([a_, c_, d_], -1).reshape(-1, 3)])
    S.add(G, F, m)


def clump(seed, big=False):
    """A tuft of feather moss about 7 cm across: arching stems with two rows of tiny leaves."""
    rng = np.random.default_rng(seed)
    S = Soup()
    n, m = 14, 5                                                  # the cushion below
    U, W = np.meshgrid(np.arange(n) * 2 * math.pi / n, np.linspace(0, 1, m))
    r = .034 * np.sin(W * math.pi / 2)
    G = np.stack([r * np.cos(U), r * np.sin(U), .017 * np.cos(W * math.pi / 2) - .004], -1)
    G += .006 * noise3(G, 60., seed)[..., None]
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij')
    a, b, c, d = i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n
    S.add(G, np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]), 1)
    for _ in range(46):
        q, d0 = rng.uniform(0, 2 * math.pi), .032 * math.sqrt(rng.uniform())
        o = V(d0 * math.cos(q), d0 * math.sin(q), .008)
        out = V(math.cos(q + rng.normal(0, .5)), math.sin(q + rng.normal(0, .5)), 0)
        L = rng.uniform(.022, .048)
        lean = rng.uniform(.2, 1.1) * (.4 + d0 / .032)
        t = np.linspace(0, 1, 6)[:, None]
        P = o + Z * L * (t - .30 * lean * t ** 2) + out * L * lean * .75 * t ** 1.5
        tube(S, P, .0007, .0003, 0, 3)
        k = int(rng.integers(13, 19))                             # leaf pairs
        f = np.linspace(.12, 1, k)
        C = np.stack([np.interp(f * 5, np.arange(6), P[:, c]) for c in range(3)], 1)
        T = rows(np.stack([np.interp(np.minimum(f * 5 + .3, 5), np.arange(6), P[:, c]) - np.interp(np.maximum(f * 5 - .3, 0), np.arange(6), P[:, c]) for c in range(3)], 1))
        side = rows(np.cross(T, out + Z * .3))
        nn = np.cross(side, T)
        l = (.0075 * np.sin(np.clip(f * 1.05, 0, 1) * math.pi * .86 + .30))[:, None] * rng.uniform(.8, 1.25)
        for s in (-1, 1):
            D = rows(side * s + T * .75 + nn * rng.normal(0, .25, (k, 1)))
            w = rows(np.cross(D, nn)) * l * .30
            Q = np.stack([C, C + D * l * .5 + w + nn * l * .12, C + D * l, C + D * l * .5 - w + nn * l * .12], 1)
            b_ = np.arange(k)[:, None] * 4
            S.add(Q, np.concatenate([b_ + [0, 1, 2], b_ + [0, 2, 3]]), 0)
    return S


# ---- ivy leaf: five lobes, folded along the midrib ------------------------------------------------
_h = [(0., .0), (.13, -.10), (.31, -.11), (.47, .01), (.43, .15), (.49, .27), (.60, .42), (.61, .49), (.40, .55), (.27, .64), (.14, .86), (0., 1.06)]
_mid = [(0., .16), (0., .42), (0., .70)]
LEAF = np.array(_h + [(-x, y) for x, y in _h[1:-1]] + _mid)
_r = list(range(12)) + [11 + k for k in range(10, 0, -1)]


def _leaf_faces():
    nh = len(_h)
    right = list(range(nh))
    left = [0] + [nh + k for k in range(nh - 2)] + [nh - 1]
    m0, m1, m2 = len(LEAF) - 3, len(LEAF) - 2, len(LEAF) - 1
    F = []
    for side, flip in ((right, False), (left, True)):
        fan = [(m0, 0, 4), (m1, 5, 7), (m2, 8, 10)]
        f = []
        for c, a, b in fan:
            f += [(c, side[k], side[k + 1]) for k in range(a, b)]
        f += [(m0, side[4], side[5]), (m0, side[5], m1), (m1, side[7], side[8]), (m1, side[8], m2), (m2, side[10], side[11])]
        F += [t[::-1] if flip else t for t in f]
    return np.array(F)


LEAF_F = _leaf_faces()


def leaves(S, O, D, N, size, m=0, dry=None):
    """Leaves at O, tip towards D, face towards N, 'size' long. luv = place on the leaf and a random number."""
    n = len(O)
    if not n:
        return
    D = rows(np.asarray(D, float))
    N = np.asarray(N, float)
    N = rows(N - D * (N * D).sum(1, keepdims=True))
    X = np.cross(D, N)
    size = np.broadcast_to(size, n)[:, None]
    x, y = LEAF[:, 0][None], LEAF[:, 1][None]
    wide, fold, arch = RNG.uniform(.85, 1.15, (n, 1)), RNG.uniform(.05, .40, (n, 1)), RNG.uniform(-.05, .30, (n, 1))
    z = -fold * np.abs(x) - arch * y ** 2 + RNG.normal(0, .025, (n, x.shape[1]))
    P = O[:, None] + ((x * wide)[..., None] * X[:, None] + (y + 0 * z)[..., None] * D[:, None] + z[..., None] * N[:, None]) * size[:, None]
    A = np.stack([np.broadcast_to(x, z.shape), np.broadcast_to(y, z.shape), np.broadcast_to(RNG.uniform(size=(n, 1)), z.shape)], -1)
    k = len(LEAF)
    F = (np.arange(n)[:, None, None] * k + LEAF_F[None]).reshape(-1, 3)
    S.add(P, F, m, A)


def strand(S, o, L, out, size=.075, r=.004, step=.055, bare=0., wig=.05, m=(0, 1)):
    """One ivy vine that hangs from o (own coordinates: straight down). out = away from the machine."""
    n = max(6, int(L / .06))
    t = np.linspace(0, 1, n)
    ph = RNG.uniform(0, 50)
    s = np.cross(Z, out)
    k = np.minimum(1, t * 4)
    a, b = noise3(np.stack([t * L * 1.3 + ph, 0 * t, 0 * t], 1), 1., 1) * wig * 1.6, noise3(np.stack([t * L * 1.3 + ph, 0 * t + 9, 0 * t], 1), 1., 2) * wig
    P = o + out[None] * (.05 * np.sin(np.minimum(t * L / .12, 1) * math.pi / 2) + b * k)[:, None] + s[None] * (a * k)[:, None] - Z[None] * (t * L)[:, None]
    P[0] = o - out * .02
    tube(S, P, r, r * .35, m[1], 5)
    k = max(3, int(L / step))
    f = np.sort(np.clip((np.arange(k) + RNG.uniform(0, .9, k)) / k, 0, 1))
    f = f[RNG.uniform(size=k) > bare]
    k = len(f)
    C = np.stack([np.interp(f, t, P[:, c]) for c in range(3)], 1)
    sg = np.where(np.arange(k) % 2, 1., -1.)[:, None]
    D = rows(s[None] * sg * RNG.uniform(.3, 1.1, (k, 1)) - Z[None] * RNG.uniform(.6, 1.1, (k, 1)) + out[None] * RNG.normal(.25, .3, (k, 1)))
    N = rows(out[None] + s[None] * sg * RNG.uniform(-.1, .7, (k, 1)) + Z[None] * RNG.uniform(.1, .8, (k, 1)))
    sz = size * RNG.uniform(.6, 1.25, k) * (1 - .55 * f ** 2)
    base = C + rows(D + out[None] * .4) * (sz * .45)[:, None]
    for c, b_ in zip(C, base):
        tube(S, [c, (c + b_) / 2 + Z * .003, b_], .0013, .0009, m[1], 3)
    leaves(S, base, D, N, sz, m[0])
    return P


# ================================================================================================
# the machine as a surface to grow on (rest pose, world space)
# ================================================================================================
class Body:
    def __init__(s, K):
        s.K = K
        P, F, own, mat, nv = [], [], [], [], 0
        s.names, s.joint = [], []
        for name, ob in K.parts.items():
            if ob.type != 'MESH' or 'drips' in name or name.startswith(('moss', 'ivy', 'grass', 'iris_leaf', 'eye_glass')):
                continue
            me = ob.data
            M = np.array(ob.matrix_world)
            p = np.empty(len(me.vertices) * 3, 'f')
            me.vertices.foreach_get('co', p)
            p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            me.calc_loop_triangles()
            f = np.empty(len(me.loop_triangles) * 3, 'i')
            me.loop_triangles.foreach_get('vertices', f)
            mi = np.empty(len(me.loop_triangles), 'i')
            me.loop_triangles.foreach_get('material_index', mi)
            painted = np.array([x.name.startswith(('her_paint', 'her_close', 'her_dark')) if x else False for x in me.materials] or [False])
            P.append(p)
            F.append(f.reshape(-1, 3) + nv)
            own.append(np.full(len(mi), len(s.names)))
            mat.append(painted[mi])
            nv += len(p)
            s.names.append(name)
            s.joint.append(ob.parent.name[len(K.prefix) + 1:] if ob.parent else None)
        s.P, s.F, s.own, s.paint = np.concatenate(P), np.concatenate(F), np.concatenate(own), np.concatenate(mat)
        T = s.P[s.F]
        c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        s.area = np.linalg.norm(c, axis=1) / 2
        s.N = c / np.maximum(2 * s.area, 1e-12)[:, None]
        s.bvh = BVHTree.FromPolygons(s.P.tolist(), s.F.tolist(), all_triangles=True)

    def pick(s, density, parts, ok=None):
        """Random points on the painted faces of the parts whose name starts with one of 'parts'."""
        good = np.array([n.startswith(tuple(parts)) for n in s.names])
        k = np.flatnonzero(good[s.own] & s.paint & (ok(s.N) if ok else True))
        a = s.area[k]
        n = RNG.poisson(a.sum() * density)
        i = k[np.searchsorted(np.cumsum(a) / a.sum(), RNG.uniform(size=n)).clip(0, len(k) - 1)]
        u, v = RNG.uniform(size=(2, n))
        u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
        T = s.P[s.F[i]]
        return T[:, 0] + (T[:, 1] - T[:, 0]) * u[:, None] + (T[:, 2] - T[:, 0]) * v[:, None], s.N[i], s.own[i]

    def ray(s, o, d, L):
        h = s.bvh.ray_cast(Vector(o), Vector(d), L)
        return h[3]

    def open(s, O, N, L=.5):
        """True where nothing covers the point."""
        D = rows(N * .6 + Z * .8)
        return np.array([s.ray(o + n * .012, d, L) is None for o, n, d in zip(O, N, D)], bool)

    def near(s, p, r=.4):
        q, n, i, d = s.bvh.find_nearest(Vector(p), r)
        return (None,) * 3 if q is None else (np.array(q), np.array(n), s.own[i])


# ================================================================================================
# copies by geometry nodes
# ================================================================================================
def copies(K, name, joint, O, R, scale, idx, col):
    """One object that puts copies of the clumps in 'col' at O with rotations R (n, 3, 3)."""
    M = np.linalg.inv(np.array(K.at[joint])) if joint else np.eye(4)
    O = O @ M[:3, :3].T + M[:3, 3]
    R = M[:3, :3] @ R
    me = bpy.data.meshes.new(f'{K.prefix}_{name}')
    me.vertices.add(len(O))
    me.vertices.foreach_set('co', O.astype('f').ravel())
    e = np.array([Matrix(r).to_euler('XYZ') for r in R])
    a = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', e.astype('f').ravel())
    a = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', (np.asarray(scale, float) if np.ndim(scale) == 2 else np.repeat(np.asarray(scale, float)[:, None], 3, 1)).astype('f').ravel())
    a = me.attributes.new('idx', 'INT', 'POINT')
    a.data.foreach_set('value', np.asarray(idx, 'i'))
    ob = bpy.data.objects.new(f'{K.prefix}_{name}', me)
    K.col.objects.link(ob)
    ob.parent = K.joints[joint] if joint else K.root
    m = ob.modifiers.new('copies', 'NODES')
    m.node_group = scatter(col)
    K.parts[name] = ob
    return ob


def scatter(col):
    nm = 'HER_scatter_' + col.name
    g = bpy.data.node_groups.get(nm)
    if g:
        return g
    g = bpy.data.node_groups.new(nm, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    new, link = g.nodes.new, g.links.new
    i, o = new('NodeGroupInput'), new('NodeGroupOutput')
    c = new('GeometryNodeCollectionInfo')
    c.inputs['Collection'].default_value = col
    c.inputs['Separate Children'].default_value = True
    c.inputs['Reset Children'].default_value = True
    p = new('GeometryNodeInstanceOnPoints')
    link(i.outputs[0], p.inputs['Points'])
    link(c.outputs[0], p.inputs['Instance'])
    p.inputs['Pick Instance'].default_value = True

    def named(n, t):
        a = new('GeometryNodeInputNamedAttribute')
        a.data_type = t
        a.inputs['Name'].default_value = n
        return a.outputs['Attribute']
    link(named('idx', 'INT'), p.inputs['Instance Index'])
    e = new('FunctionNodeEulerToRotation')
    link(named('rot', 'FLOAT_VECTOR'), e.inputs[0])
    link(e.outputs[0], p.inputs['Rotation'])
    link(named('scl', 'FLOAT_VECTOR'), p.inputs['Scale'])
    link(p.outputs[0], o.inputs[0])
    return g


def upright(N, lean=.45, rng=RNG):
    """Rotations whose z axis lies between N and straight up, turned at random."""
    n = len(N)
    z = rows(N + Z * lean + rng.normal(0, .18, (n, 3)))
    a = rows(rng.normal(size=(n, 3)))
    x = rows(np.cross(a, z))
    return np.stack([x, np.cross(z, x), z], -1)


def mesh_ob(K, name, S, mats, joint, origin=None):
    """Soup in world coordinates (rest pose) as an object on a joint."""
    ob = bpy.data.objects.new(f'{K.prefix}_{name}', None if not S.P else S.mesh(f'{K.prefix}_{name}', mats))
    K.col.objects.link(ob)
    if joint:
        ob.parent = K.joints[joint]
        ob.matrix_parent_inverse = K.at[joint].inverted()
    else:
        ob.parent = K.root
    K.parts[name] = ob
    return ob


def hang(K, name, p, joint):
    """Empty that sits on a joint but never tilts. Its children hang straight down in every pose."""
    j = K.joint(name, p, parent=joint)
    c = j.constraints.new('COPY_ROTATION')
    c.target = K.root
    return j


IVY = ('her_ivy', 'her_root', 'her_ivy_dry')


# ================================================================================================
def grow(K):
    rng = RNG
    bpy.context.view_layer.update()
    B = Body(K)
    col = bpy.data.collections.get('HER_moss_clumps') or bpy.data.collections.new('HER_moss_clumps')
    col.use_fake_user = True
    for i in range(5):
        S = clump(50 + i)
        ob = bpy.data.objects.new(f'HER_clump_{i}', S.mesh(f'HER_clump_{i}', ('her_sprig', 'her_moss')))
        col.objects.link(ob)
    count = dict(moss=0, leaves=0, strands=0)

    # ---- moss: on ledges, in gutters, in patches --------------------------------------------------
    #       parts                                         per m2, patch size, how much, clump size
    zones = [(('shoulder_L', 'shoulder_fork_R', 'chest', 'collar'), 330, .55, .06, 1.9),
             (('pelvis',), 260, .6, .00, 1.9),
             (('upperarm_R', 'forearm_R', 'elbow_R', 'upperarm_L'), 330, .8, .04, 1.6),
             (('thigh_L', 'foot_L', 'foot_R', 'toes_L', 'shin_R'), 300, .6, .05, 1.8),
             (('gun', 'barrel'), 330, .9, .00, 1.35),
             (('head', 'neck_top'), 250, 1.1, -.05, 1.1),
             (('hand', 'thumb_seat'), 950, 1.2, .03, 1.05),
             (('index_seg1', 'middle_seg1', 'ring_seg1', 'little_seg1', 'thumb_seg1'), 1100, 2.0, -.05, .95),
             (('index_seg2', 'middle_seg2', 'ring_seg2', 'little_seg2'), 900, 2.2, -.02, .80)]
    J = {}
    for parts, dens, f, bias, size in zones:
        O, N, own = B.pick(dens, parts, lambda n: n[:, 2] > .12)
        Q = O + np.stack([noise3(O, 1.9, 40 + q) + .5 * noise3(O, 5., 50 + q) for q in range(3)], 1) * .30 / f ** .5
        k = noise3(Q, f, 3) * .48 + noise3(Q, f * 2.7, 4) * .30 + noise3(O, f * 9, 5) * .16
        up = np.clip((N[:, 2] - .12) / .5, 0, 1)
        w = k + bias + .20 * up - .18
        keep = w > -.02
        O, N, own, w = O[keep], N[keep], own[keep], w[keep]
        corner = np.zeros(len(O))                                 # gutters and overlaps: something stands beside the point
        for q in range(4):
            a = rng.uniform(0, 2 * math.pi, len(O))
            t = np.stack([np.cos(a), np.sin(a), .15 + 0 * a], 1)
            corner += [B.ray(o + n * .03, d, .22) is not None for o, n, d in zip(O, N, t)]
        keep = (w + .06 * corner > .10 + .16 * rng.uniform(size=len(O)) ** 2) & B.open(O, N, .30)
        O, N, own, w = O[keep], N[keep], own[keep], w[keep]
        s = size * rng.uniform(.65, 1.25, len(O)) * np.clip(.38 + w * 2.4, .38, 1.35)
        for i in np.unique(own):
            q = own == i
            J.setdefault(B.joint[i], []).append((O[q] - N[q] * .004, N[q], s[q]))
    for j, L in J.items():
        O, N, s = (np.concatenate([q[i] for q in L]) for i in range(3))
        copies(K, f'moss_on_{j}', j, O, upright(N), s, rng.integers(0, 5, len(O)), col)
        count['moss'] += len(O)

    # ---- ivy that climbs: walks over the surface from a start point ------------------------------
    climb = {}

    def walk(p, d, L, size=.10, r=.009, side=.55, depth=0, gap=.075, follow=.5):
        """d = wanted direction in space. Leaves and stem go to the joint of the part under them."""
        q, n, own = B.near(p, .6)
        if q is None:
            return
        pts, nn, j0 = [], [], B.joint[own]
        ph, x = rng.uniform(0, 99), 0.
        head = unit(d)
        while x < L:
            wob = V(*(noise3(np.array([[x * 1.6 + ph, k * 7., 0.]]), 1., 7)[0] for k in range(3)))
            t = head * (1 - follow) + unit(d) * follow + wob * side * 1.6
            t = t - n * (t @ n)
            head = unit(t)
            h = B.near(q + n * .03 + head * .055, .16)
            if h[0] is None:
                break
            q, n, own = h[0], unit(n * .5 + h[1] * .5), h[2]
            if B.joint[own] != j0:
                j0 = B.joint[own] if len(pts) < 3 else j0
                if len(pts) >= 3:
                    stem(pts, nn, r, size, gap, j0, x / L)
                    pts, nn, j0 = pts[-1:], nn[-1:], B.joint[own]
            pts.append(q + n * (.010 + r * .4))
            nn.append(n)
            x += .055
            if depth < 2 and rng.uniform() < .055:
                walk(q, unit(np.cross(n, head) * rng.choice([-1, 1]) + d * .8), L * rng.uniform(.25, .55), size * .9, r * .6, side, depth + 1, gap, follow)
        if len(pts) >= 3:
            stem(pts, nn, r, size, gap, j0, 1.)

    def stem(pts, nn, r, size, gap, j, end):
        S = climb.setdefault(j, Soup())
        P, N = np.array(pts), np.array(nn)
        tube(S, P, r, r * .6, 1, 5)
        k = max(2, int(len(P) * .055 / gap * 1.6))
        f = rng.uniform(0, len(P) - 1.001, k)
        i = f.astype(int)
        C = P[i] + (P[i + 1] - P[i]) * (f - i)[:, None]
        n = N[i]
        T = rows(P[i + 1] - P[i])
        s = np.cross(n, T) * rng.choice([-1., 1.], k)[:, None]
        D = rows(s * rng.uniform(.3, 1., (k, 1)) - Z * rng.uniform(.3, 1., (k, 1)) + n * .25)
        sz = size * rng.uniform(.55, 1.3, k)
        base = C + rows(s + n * .5) * (sz * .5)[:, None] + n * .015
        leaves(S, base, D, rows(n + Z * .35 + rng.normal(0, .28, (k, 3))), sz, np.where(rng.uniform() < .06, 2, 0))
        count['leaves'] += k

    # legs: up from the ground
    for p0, d, L, n in (((-19.2, 3.6, .5), (0, .1, 1), 8.5, 9), ((-20.9, 4.4, .6), (.05, 0, 1), 7.0, 7), ((-20.6, 1.6, .7), (0, 0, 1), 5.0, 5),
                        ((-30.5, -10.4, 1.0), (.25, 0, 1), 7.5, 9), ((-28.0, -10.4, 1.2), (-.1, .1, 1), 9.0, 8), ((-34.5, -10.2, 1.6), (1, 0, .25), 5.0, 6)):
        for _ in range(n):
            walk(V(p0) + rng.normal(0, .35, 3), V(d) + rng.normal(0, .15, 3), L * rng.uniform(.45, 1.1), .12, .011)
    # over the hip, the back, the shoulders, along the arm
    for p0, d, L, n in (((-31.5, -8.6, 15.0), (.2, 0, 1), 3.2, 7), ((-31.6, -8.4, 18.5), (0, 0, 1), 4.0, 8), ((-32., -4.5, 17.5), (0, 0, 1), 4.5, 5),
                        ((-28.0, -13.2, 23.4), (.2, 1, 0), 2.6, 9), ((-28., 1.2, 23.5), (.1, -1, 0), 2.4, 7), ((-28.6, -8.8, 23.3), (.2, 1, .0), 2.6, 6),
                        ((-26.5, -2.4, 14.2), (1, .5, -.2), 3.5, 7), ((-22.6, 1.4, 12.6), (-1, -.5, .1), 2.0, 4),
                        ((-34.0, -19.5, 14.2), (.3, -.1, 1), 3.5, 5), ((-29.5, -21.0, 12.6), (-1, .1, .3), 3.0, 5)):
        for _ in range(n):
            walk(V(p0) + rng.normal(0, .45, 3), V(d) + rng.normal(0, .3, 3), L * rng.uniform(.5, 1.15), .105, .008, side=.8)
    # over the mouth of the gun
    for _ in range(9):
        walk(V(-12.9, -.35, 10.15) + rng.normal(0, .12, 3) * (2.2, 1, .2), V(rng.normal(-.2, .5), -1.2, -.35), rng.uniform(.8, 1.7), .078, .005, side=.7, gap=.05)
    # across the back of the hand
    for _ in range(7):
        walk(V(-21.8, -21.4, 10.0) + rng.normal(0, .4, 3) * (1, 1, .1), V(rng.normal(.4, .5), rng.normal(-.6, .5), 0), rng.uniform(.7, 1.8), .070, .005, side=.9, gap=.055)
    for j, S in climb.items():
        if S.P:
            mesh_ob(K, f'ivy_on_{j}', S, IVY, j)

    # ---- hanging strands: garlands from edges, each bunch on its own plumb empty ------------------
    def garland(name, parts, box, n, L, size=.085, bunch=(8, 15), apart=.42, width=.30):
        """n bunches from side faces inside box ((x0,x1),(y0,y1),(z0,z1)) where nothing is in the way below."""
        O, N, own = B.pick(260, parts, lambda q: (q[:, 2] > -.35) & (q[:, 2] < .55))
        b = np.array(box, float)
        k = ((O > b[:, 0]) & (O < b[:, 1])).all(1)
        O, N, own = O[k], N[k], own[k]
        H = rows(N * (1, 1, 0))
        def free(i):
            h = B.ray(O[i] + H[i] * .09, -Z, 12.)
            return 12. if h is None else h
        got, spots = 0, []
        for i in rng.permutation(len(O))[:4000]:
            if got == n:
                break
            if any(np.linalg.norm(O[i] - q) < apart for q in spots) or not B.open(O[i:i + 1], N[i:i + 1], .3)[0]:
                continue
            l = min(free(i) - .1, L * rng.uniform(.55, 1.2))
            if l < min(.7, L * .5):
                continue
            j = B.joint[own[i]]
            h = hang(K, f'hang_{name}{got}', O[i], j)
            S = Soup()
            near = np.flatnonzero(np.linalg.norm(O - O[i], axis=1) < width)
            for q in rng.choice(near, min(len(near), int(rng.integers(*bunch))), replace=False):
                l_ = min(free(q) - .08, l * rng.uniform(.35, 1.05))
                if l_ < .25:
                    continue
                strand(S, O[q], l_, H[q] if np.abs(H[q]).sum() > .1 else V(0, -1, 0), size, .0045, .05 * size / .075)
                count['strands'] += 1
            if not S.P:
                continue
            mesh_ob(K, f'ivy_{name}{got}', S, IVY, f'hang_{name}{got}')
            spots.append(O[i])
            got += 1
        return spots
    garland('capR', ('shoulder_fork_R',), ((-31, -25), (-15, -11), (21.2, 24.2)), 13, 3.1, .10)
    garland('capL', ('shoulder_L',), ((-31, -25), (-3, 3), (21, 24.2)), 9, 2.5, .10)
    garland('chest', ('chest',), ((-33, -25), (-11, 0), (21.0, 23.2)), 9, 2.4, .10)
    garland('armR', ('upperarm_R',), ((-40, -26), (-25, -11), (10, 21)), 8, 2.1, .10)
    garland('foreR', ('forearm_R',), ((-38, -23), (-25, -14), (8, 16)), 7, 1.5, .09)
    garland('hipR', ('pelvis', 'thigh_R'), ((-34, -28), (-10, -5), (11, 16.6)), 9, 2.6, .10)
    garland('hipL', ('pelvis',), ((-34, -28), (-6, -1.5), (12.5, 16.6)), 3, 1.8, .10)
    garland('thighL', ('thigh_L',), ((-30, -21.5), (-5, 4), (9.5, 15)), 12, 2.4, .10)
    garland('gun', ('gun',), ((-26, -19), (-1.4, 1.4), (8.2, 10.6)), 4, 1.1, .085)
    garland('mouth', ('barrel',), ((-13.3, -12.25), (-1.3, -.55), (8.9, 9.9)), 5, 1.25, .078, (6, 10), .16, .15)
    garland('hand', ('hand',), ((-26, -19), (-25, -19), (8.4, 9.8)), 5, .75, .068, (2, 5), .5, .16)

    # ---- grass where dust has settled ------------------------------------------------------------
    for j, spots in (('waist', ((-30.2, -4.6, 24), (-30.4, -7.8, 24), (-29.0, -8.6, 24))), ('shoulder_L', ((-28.4, .3, 25), (-27.4, -.2, 25))), ('swing_R', ((-28.3, -12.4, 25),)),
                     ('body', ((-31.6, -4.6, 18), (-31.2, -8.0, 18))), ('elbow_L', ((-23.6, .5, 12), (-24.4, -.55, 12))), ('hip_L', ((-26., -.9, 16), (-23.4, .7, 15))),
                     ('ankle_L', ((-20.6, 3.0, 3), (-19.4, 3.9, 3)))):
        S = Soup()
        for p in spots:
            h = B.bvh.ray_cast(Vector(p), Vector((0, 0, -1)), 6.)
            if h[0] is None:
                continue
            tuft(S, np.array(h[0]), int(rng.integers(26, 46)), rng.uniform(.20, .42))
        if S.P:
            mesh_ob(K, f'grass_{j}', S, ('her_grass',), j)

    hand_moss(K, B, col, count)
    torn(K, col, count)
    print('PLANTS', count, flush=True)


def tuft(S, o, n, h):
    """Thin bent blades."""
    for _ in range(n):
        q = RNG.uniform(0, 2 * math.pi)
        d = V(math.cos(q), math.sin(q), 0)
        L, lean = h * RNG.uniform(.5, 1.2), RNG.uniform(.15, .9)
        t = np.linspace(0, 1, 6)
        P = o + d * RNG.uniform(0, .06) + d[None] * (L * lean * t ** 2)[:, None] + Z[None] * (L * (t - .35 * lean * t ** 2))[:, None]
        w = np.cross(d, Z)[None] * (.0032 * (1 - t ** 1.6) + .0003)[:, None]
        G = np.stack([P - w, P + w], 1).reshape(-1, 3)
        F = [(2 * i, 2 * i + 1, 2 * i + 3) for i in range(5)] + [(2 * i, 2 * i + 3, 2 * i + 2) for i in range(5)]
        S.add(G, F, 0)


# ================================================================================================
# the moss that holds the resting hand, whole and torn
# ================================================================================================
TOWER = V(-22, -22, 0)
RIM = 7.90                                                        # top of the tower wall


def mat_mesh(K, name, X, Y, H, W, joint=None):
    """A bumpy felt over the height field H where W > 0."""
    n, m = X.shape
    keep = W > 0
    f = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
    G = np.stack([X, Y, H - .05 * np.clip(1 - W * 6, 0, 1)], -1)
    i, j = np.nonzero(f)
    a, b, c, d = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1
    F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    u, inv = np.unique(F, return_inverse=True)
    S = Soup()
    S.add(G.reshape(-1, 3)[u], inv.reshape(F.shape), 0)
    return mesh_ob(K, name, S, ('her_moss',), joint)


def hand_moss(K, B, col, count):
    """HER_moss_rest: one thick mat over fingers and stones. HER_moss_catch_tower: what stays on the wall."""
    rng = RNG
    h = .035
    x, y = np.arange(-24.2, -17.6, h), np.arange(-26.2, -20.4, h)
    X, Y = np.meshgrid(x, y, indexing='ij')
    H = np.full(X.shape, -1.)
    rad = np.hypot(X + 22, Y + 22)
    ring = np.clip(np.minimum(rad - 2.42, 3.46 - rad) / .14, 0, 1)
    todo = np.argwhere((rad > 2.0) & (rad < 3.75))
    for i, j in todo:
        q = B.bvh.ray_cast(Vector((X[i, j], Y[i, j], 11.)), Vector((0, 0, -1)), 6.)
        if q[0] is not None:
            H[i, j] = q[0][2]
    P = np.stack([X, Y, 0 * X], -1)
    stone = RIM - .03 + .05 * noise3(P, 2.2, 1) + .03 * noise3(P, 6., 2)
    hand_ = H > 7.6
    F = np.where(hand_, H, np.where(ring > 0, stone, stone - .6))

    def blur(A, k):
        for _ in range(k):
            A = (A + np.roll(A, 1, 0) + np.roll(A, -1, 0)) / 3
            A = (A + np.roll(A, 1, 1) + np.roll(A, -1, 1)) / 3
        return A
    lump = .035 * noise3(P, 3.1, 6) + .022 * noise3(P, 8., 7) + .010 * noise3(P, 19., 8)
    near = blur(hand_.astype(float), 9)
    far = np.where(hand_, 0., 9.)                                   # distance to the hand seen from above
    for _ in range(45):
        for ax in (0, 1):
            for q in (-1, 1):
                far = np.minimum(far, np.roll(far, q, ax) + h)
        for q in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            far = np.minimum(far, np.roll(far, q, (0, 1)) + h * 1.414)
    # banks between the fingers and against their sides, thinning out over the stones, rolling over the outer edge
    lap = blur(np.where(ring > 0, stone, stone - .05), 2) - 1.6 * np.clip(rad - 3.26, 0, 1) ** 1.3 - 1.2 * np.clip(2.50 - rad, 0, 1)
    bank = (.30 + .13 * noise3(P, 1.7, 21)) * np.exp(-(far / .30) ** 1.2) * np.clip((3.55 - rad) / .3, 0, 1)
    mat = lap + .045 + bank + lump * 1.3
    w = 1.05 * np.exp(-(far / .85) ** 1.4) + .50 * noise3(P, 1.3, 9) + .34 * noise3(P, 4.2, 10) - .34
    W = np.where((rad > 2.36) & (rad < 3.56), w, -1)
    mat_mesh(K, 'moss_rest', X, Y, mat, W)

    def stubble(name, Z_, W_, dens, size, joint=None):
        i, j = np.nonzero(W_ > .015)
        k = rng.uniform(size=len(i)) < dens * h * h
        i, j = i[k], j[k]
        gx, gy = np.gradient(Z_, h)
        N = rows(np.stack([-gx[i, j], -gy[i, j], 1 + 0 * gx[i, j]], 1))
        O = np.stack([X[i, j], Y[i, j], Z_[i, j]], 1) + np.column_stack([rng.uniform(-h / 2, h / 2, (len(i), 2)), 0 * i - .010])
        s = size * rng.uniform(.65, 1.3, len(i)) * np.clip(.6 + W_[i, j] * 2, .6, 1.25)
        copies(K, name, joint, O, upright(N, .5), s, rng.integers(0, 5, len(i)), col)
        count['moss'] += len(i)
    stubble('moss_rest_tufts', mat, W, 620, 1.15)
    # threads of ivy over the mat
    S = Soup()
    for _ in range(9):
        a, r = rng.uniform(-1.45, -.35), rng.uniform(2.6, 3.3)
        d = unit(V(rng.normal(), rng.normal(), 0))
        P_, p = [], V(-22 + r * math.cos(a), -22 + r * math.sin(a), 0)
        for t in range(int(rng.integers(14, 30))):
            i, j = int(round((p[0] - x[0]) / h)), int(round((p[1] - y[0]) / h))
            if not (0 <= i < len(x) and 0 <= j < len(y)) or W[i, j] <= 0:
                break
            P_.append(V(p[0], p[1], mat[i, j] + .035))
            d = unit(d + rng.normal(0, .35, 3) * (1, 1, 0))
            p = p + d * .055
        if len(P_) > 4:
            P_ = np.array(P_)
            tube(S, P_, .005, .003, 1)
            k = len(P_)
            leaves(S, P_ + rng.normal(0, .02, (k, 3)) + Z * .02, rng.normal(0, 1, (k, 3)) * (1, 1, .2), rows(Z + rng.normal(0, .35, (k, 3))), .062 * rng.uniform(.6, 1.25, k), 0)
    if S.P:
        mesh_ob(K, 'moss_rest_ivy', S, IVY, None)
    # after the hand has left: a torn collar round its print, lower, ragged
    print_ = blur(hand_.astype(float), 2)
    W2 = np.where((rad > 2.30) & (rad < 3.55), near * 1.6 + .5 * noise3(P, 1.3, 9) + .45 * noise3(P, 6., 11) - .50, -1)
    W2 = np.where(print_ > .55 + .25 * noise3(P, 7., 12), -1, W2)
    mat2 = stone + .05 + 1.4 * np.maximum(lump, -.02) + .10 * np.clip(print_ * 2, 0, 1) * (1 + noise3(P, 9., 13))
    mat_mesh(K, 'moss_catch_tower', X, Y, mat2, W2)
    stubble('moss_catch_tower_tufts', mat2, W2, 620, 1.1)


def torn(K, col, count):
    """HER_moss_catch_*: roots, threads and moss that hang from the raised hand. Placed in pose 'catch'."""
    import heron
    rng = RNG
    heron.pose(K, 'catch')

    def under(name, density, zmax=-.30):
        ob = K.parts[name]
        M = np.array(ob.matrix_world)
        me = ob.data
        p = np.empty(len(me.vertices) * 3, 'f')
        me.vertices.foreach_get('co', p)
        p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles()
        f = np.empty(len(me.loop_triangles) * 3, 'i')
        me.loop_triangles.foreach_get('vertices', f)
        mi = np.empty(len(me.loop_triangles), 'i')
        me.loop_triangles.foreach_get('material_index', mi)
        f = f.reshape(-1, 3)
        ok = np.array([m.name != 'her_rubber' for m in me.materials])[mi]
        T = p[f]
        c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        a = np.linalg.norm(c, axis=1) / 2
        n = c / np.maximum(2 * a, 1e-12)[:, None]
        k = np.flatnonzero(ok & (n[:, 2] < zmax))
        m = rng.poisson(a[k].sum() * density)
        i = k[np.searchsorted(np.cumsum(a[k]) / a[k].sum(), rng.uniform(size=m)).clip(0, len(k) - 1)]
        u, v = rng.uniform(size=(2, m))
        u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
        O = T[i, 0] + (T[i, 1] - T[i, 0]) * u[:, None] + (T[i, 2] - T[i, 0]) * v[:, None]
        # only faces that see the ground
        from mathutils.bvhtree import BVHTree as BT
        bv = BT.FromPolygons(p.tolist(), f.tolist(), all_triangles=True)
        see = np.array([bv.ray_cast(Vector(o + n_ * .004), Vector((0, 0, -1)), 1.)[0] is None for o, n_ in zip(O, n[i])], bool)
        return O[see], n[i][see]

    def seat(name, joint, o):
        """Plumb empty placed in the catch pose."""
        W = np.array(K.joints[joint].matrix_world)
        rest = np.array(K.at[joint]) @ np.linalg.inv(W) @ np.append(o, 1)
        h = hang(K, name, rest[:3], joint)
        return h

    def give(name, S, joint, o):
        """Soup around o in catch space, on a plumb empty."""
        seat(f'hang_{name}', joint, o)
        for k in range(len(S.P)):
            S.P[k] = S.P[k] - o + np.array(K.at[f'hang_{name}'])[:3, 3]
        mesh_ob(K, f'moss_catch_{name}', S, ('her_root', 'her_sprig', 'her_ivy', 'her_moss', 'her_soil'), f'hang_{name}')

    # upside-down moss that came along, and roots in bunches
    for bone, dens, bunches, lng in (('index_seg1', 150, 5, .34), ('index_seg2', 190, 6, .42), ('index_seg3', 150, 4, .30), ('middle_seg1', 90, 2, .30), ('ring_seg1', 90, 2, .30), ('little_seg1', 80, 2, .26), ('hand', 26, 5, .5)):
        j = K.parts[bone].parent.name[len(K.prefix) + 1:]
        O, N = under(bone, dens)
        k = noise3(O, 3.2, 21) + .4 * noise3(O, 11., 22) > .12
        W = np.linalg.inv(np.array(K.joints[j].matrix_world))
        A = np.array(K.at[j])
        back = A @ W                                              # catch space to rest space
        o, n = O[k] @ back[:3, :3].T + back[:3, 3], N[k] @ back[:3, :3].T
        if len(o):
            copies(K, f'moss_catch_{bone}', j, o, upright(n, 0.), .80 * rng.uniform(.5, 1.2, len(o)), rng.integers(0, 5, len(o)), col)
            count['moss'] += len(o)
        q = np.flatnonzero(k) if k.sum() > bunches else np.arange(len(O))
        for b in range(min(bunches, len(q))):
            c = O[rng.choice(q)]
            S = Soup()
            near = np.flatnonzero(np.linalg.norm(O - c, axis=1) < .11)
            for _ in range(int(rng.integers(7, 15))):             # root threads
                o0 = O[rng.choice(near)] + Z * .012
                L = lng * rng.gamma(2.2, .30)
                m = max(5, int(L / .018))
                t = np.linspace(0, 1, m)
                ph = rng.uniform(0, 90)
                bend = np.stack([noise3(np.stack([t * L * 14 + ph, 0 * t + s_ * 5, 0 * t], 1), 1., 31) for s_ in (0, 1)], 1) * .018 * (.4 + t[:, None])
                P = o0 + np.column_stack([bend, -t * L])
                tube(S, P, rng.uniform(.0008, .0021), .0003, 0, 4)
                for _ in range(int(rng.integers(0, 4))):          # finer side roots
                    i = int(rng.integers(1, m - 1))
                    l = rng.uniform(.02, .07)
                    d = unit(V(rng.normal(), rng.normal(), -.8))
                    tube(S, [P[i], P[i] + d * l * .5, P[i] + d * l * .8 - Z * l * .35], .0006, .0002, 0, 3)
                if rng.uniform() < .30:                           # a crumb of earth caught in it
                    for _ in range(int(rng.integers(1, 4))):
                        crumb(S, P[int(rng.integers(0, max(1, int(m * .7))))] + rng.normal(0, .003, 3), rng.uniform(.0025, .0065))
            give(f'root_{bone}_{b}', S, j, c)
    # the ivy threads: one long one from the last hinge, two short ones
    for i, (bone, at_, L, size) in enumerate((('index_seg2', .92, .98, .070), ('index_seg3', .10, .52, .058), ('index_seg1', .80, .62, .066), ('index_seg2', .55, .30, .05))):
        j = K.parts[bone].parent.name[len(K.prefix) + 1:]
        O, N = under(bone, 400, -.05)
        M = np.array(K.joints[j].matrix_world)
        axis = heron.unit(np.array(K.joints['index_tip'].matrix_world)[:3, 0])
        s = (O - M[:3, 3]) @ axis
        want = at_ * (s.max() - s.min()) + s.min()
        # the side the camera sees
        c = O[np.argmin(np.abs(s - want) + .5 * np.abs(O[:, 1] - (O[:, 1].min() + .10)))]
        S = Soup()
        for k in range(2 if i < 1 else 1):
            strand(S, c + Z * .015 + rng.normal(0, .012, 3) * (1, 1, 0), L * (1 if k == 0 else .45), unit(V(.25, -1, 0) + rng.normal(0, .3, 3) * (1, 1, 0)), size, .0028, .075, .12, .06, (2, 0))
        end = c - Z * L
        for _ in range(4):                                        # torn end: loose fibres
            d = unit(V(rng.normal(0, .5), rng.normal(0, .5), -1))
            tube(S, [end + Z * .02, end - Z * .01 + d * .01, end + d * .05], .0008, .0002, 0, 3)
        give(f'ivy_{i}', S, j, c)
        count['strands'] += 1
    heron.pose(K, 'rest')


def crumb(S, c, r):
    """Small lump of earth."""
    n, m = 7, 5
    U, W = np.meshgrid(np.arange(n) * 2 * math.pi / n, np.linspace(0, math.pi, m))
    D = np.stack([np.sin(W) * np.cos(U), np.sin(W) * np.sin(U), np.cos(W)], -1)
    G = c + D * r * (1, 1, 1.4) * (1 + .75 * noise3(D * 1.7 + c * 40, 1., 3))[..., None]
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij')
    a, b, c_, d = i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n
    S.add(G, np.concatenate([np.stack([a, b, c_], -1).reshape(-1, 3), np.stack([a, c_, d], -1).reshape(-1, 3)]), 4)
