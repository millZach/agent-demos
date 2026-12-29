"""0:55 to 1:00: the line with the red sock as the Ox's eye shows it, moving with the real one.

As in the approved still (stills.mirror_line): the real sock hangs so far below the eye that its mirror image would be a few pixels. A second
line stands on the mirrored ray, only mirror rays see it. It has ONE fixed place in the world, so it wanders through the glass by itself when the
camera comes closer. place() = 4x4 from the real sock's neighbourhood to there: every copy of rope, pin or wool with this matrix in front is right.

grey film:   import ox_mirror; m = ox_mirror.Grey()  ...  m.draw(t)          (hidden before 55 s)
find again:  ox_mirror.find(pos, target, lens, spot) with the Ox at rest writes ox_mirror.json"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
FAR, UP, X, Y, T0, FROM = 1.45, .16, -2.4, -.6, 58., 55.
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def place():
    return np.array(json.load(open(HERE + '/ox_mirror.json'))['T'])


def _rope(t):
    import line_move
    y, z = line_move.strand(X, Y, t); return np.array([X, float(y), float(z)])


def find(pos, tar, lens, spot, write=True):
    import bpy
    from mathutils import Vector
    pos, z = np.asarray(pos, float), np.array([0, 0, 1.])
    f = unit(np.asarray(tar, float) - pos); r = unit(np.cross(f, z)); u = np.cross(r, f); d = unit(f + (r * spot[0] + u * spot[1]) * 36. / lens)
    dg, o = bpy.context.evaluated_depsgraph_get(), pos
    for _ in range(12):
        hit, p, n, _, ob, _ = bpy.context.scene.ray_cast(dg, Vector(o), Vector(d))
        if not hit: raise RuntimeError('no glass there')
        if any(m.material and m.material.name == 'ox_glass' for m in ob.material_slots): break
        o = np.array(p) + d * .002
    n = np.array(n); n = n if n @ d < 0 else -n; m = d - 2 * (d @ n) * n
    c, side = np.array(p) + m * FAR + z * UP, unit(np.cross(m, z)); M = np.stack([-side, unit(np.cross(z, -side)), z], 1)
    if M[:, 1] @ m < 0: M[:, :2] *= -1
    T = np.eye(4); T[:3, :3] = M; T[:3, 3] = c - M @ _rope(T0)
    if write: json.dump({'T': T.tolist(), 'sock_at': c.tolist(), 'hit': list(p)}, open(HERE + '/ox_mirror.json', 'w'))
    return T


def only_mirror(o):
    o.visible_camera = o.visible_diffuse = o.visible_transmission = o.visible_volume_scatter = o.visible_shadow = False


class Grey:
    def __init__(s):
        import bpy, kit, rough, sock, sock_move
        s.sm, s.T, s.on = sock_move, place(), None
        s.col = bpy.data.collections.new('OX_MIRROR'); bpy.context.scene.collection.children.link(s.col)
        CS, RS = sock.CS, sock.RS
        F = [(i * CS + j, i * CS + (j + 1) % CS, (i + 1) * CS + (j + 1) % CS, (i + 1) * CS + j) for i in range(RS) for j in range(CS)]
        u, v = np.array([(j + .5) / CS for i in range(RS) for j in range(CS)]), np.array([(i + .5) / RS for i in range(RS) for j in range(CS)])
        wool = []
        for n, c, e in (('mirror_red', (.42, .012, .010), (.36, .012, .012)), ('mirror_darn', (.55, .13, .09), (.42, .12, .07))):          # a little fill of its own, as in the still
            m = rough.plain(n, c); b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (*e, 1.); b.inputs['Emission Strength'].default_value = .3; wool.append(m)
        s.wool = rough.Moving('mirrorsock', np.zeros(((RS + 1) * CS, 3)), F, wool, s.col, True, ((np.abs(u - .5) < .22) & (v > .5) & (v < .655)).astype(int))
        q = s.wool.o.modifiers.new('t', 'SOLIDIFY'); q.thickness, q.offset = .003, 0
        R, x = _rope(T0), np.linspace(-7, 7, 200); P = np.stack([R[0] + x, np.full(200, R[1]), R[2] + .012 * x * x - .02 * x], 1)
        V, F = rough.tube(s.map(P), .0055); s.rope = rough.Moving('mirrorrope', V, F, [rough.plain('hemp_', (.33, .32, .30))], s.col); s.rope.put(V)
        r = sock.clothespin(kit.Kit(6, 'SM2'), 'mirrorpin', 0.); s.pin = {}
        for c in list(r.children):
            s.pin['new_' + c.name.split('.')[0].rsplit('_', 1)[1]] = c; c.parent = None; c.rotation_mode = 'QUATERNION'
            for sl in c.material_slots: sl.material = rough.plain('pinwood_', (.55, .52, .46))
        s.all = [s.wool.o, s.rope.o, *s.pin.values()]
        for o in s.all: only_mirror(o)

    def map(s, P): return np.asarray(P, float) @ s.T[:3, :3].T + s.T[:3, 3]

    def draw(s, t):
        from mathutils import Matrix
        if (t >= FROM) != s.on:
            s.on = t >= FROM
            for o in s.all: o.hide_render = not s.on
        if not s.on: return
        s.wool.put(s.map(s.sm.cloth(t))); P = dict(s.sm.parts(t))
        for n, c in s.pin.items():
            if n in P: m = Matrix((s.T @ np.array(P[n][0])).tolist()); c.location, c.rotation_quaternion = m.translation, m.to_quaternion()
