"""stage.py - puts everything together. As a module: load(), animate(), camera(). As a script:
  stage.py -- still <out.png> t=2.2 [cam=film|x,y,z,ax,ay,az,lens] [res=1920x1080] [pct=100] [spp=24] [parts=body,head,master,env]
  stage.py -- play <outdir> t0 t1 [res] [pct] [spp] [step=1]"""
import bpy, sys, os, json, time, math
import numpy as np
sys.path[:0] = ['/root/work/anime/src', '/root/work/anime/env']
import look, fight, motion, faces
from mathutils import Vector, Matrix, Quaternion
R = '/root/work/anime/'
SH = R + 'share/'
FPS = 24


def append(part, coll):
    with bpy.data.libraries.load(SH + part + '.blend', link=False) as (a, b):
        b.collections = [coll]
        b.worlds = a.worlds[:1] if part == 'env' else []
    c = b.collections[0]
    bpy.context.scene.collection.children.link(c)
    if part == 'env' and b.worlds:
        bpy.context.scene.world = b.worlds[0]
    # one light for all
    for g in list(bpy.data.node_groups):
        if g.name.startswith('LIGHTS.'):
            g.user_remap(bpy.data.node_groups['LIGHTS'])
            bpy.data.node_groups.remove(g)
    for im in bpy.data.images:
        if im.source == 'FILE' and im.filepath and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath)):
            n = os.path.basename(im.filepath.replace('\\', '/'))
            for d in (SH + 'tex/', R + part + '/', R + 'head/', R + 'env/', R + 'master/'):
                if os.path.exists(d + n):
                    im.filepath = d + n
                    break
            else:
                print('MISSING PICTURE', im.name, im.filepath)
    objs = list(c.all_objects)
    for o in list(objs):                   # a skeleton that was left outside the collection
        for m in o.modifiers:
            if m.type == 'ARMATURE' and m.object and m.object not in objs:
                objs.append(m.object)
                c.objects.link(m.object)
    print(part, len(objs), 'objects', sum(len(o.data.vertices) for o in objs if o.type == 'MESH'), 'points')
    return c, objs


def fix_shadow(objs, bias=.014, cap=.012):
    """the shadow ray must start outside the ink shell, or a far figure shades itself"""
    done = set()
    for o in objs:
        if o.type != 'MESH':
            continue
        for md in o.modifiers:
            if md.type == 'NODES' and md.node_group and md.node_group.name.startswith('OUTLINE'):
                for it in md.node_group.interface.items_tree:
                    if it.item_type == 'SOCKET' and it.in_out == 'INPUT' and it.name == 'Max':
                        try:
                            v = md[it.identifier]
                        except Exception:
                            v = getattr(md.properties.inputs, it.identifier).value
                        look._set(md, 'Max', min(float(v), cap))
        for sl in o.material_slots:
            m = sl.material
            if m and m.name not in done and m.use_nodes:
                done.add(m.name)
                for n in m.node_tree.nodes:
                    if n.bl_idname == 'ShaderNodeRaycast' and n.inputs['Position'].is_linked:
                        add = n.inputs['Position'].links[0].from_node
                        for i in add.inputs:
                            if i.is_linked and i.links[0].from_node.bl_idname == 'ShaderNodeVectorMath' and i.links[0].from_node.operation == 'SCALE':
                                s = i.links[0].from_node.inputs['Scale']
                                s.default_value = max(s.default_value, bias)


# ---------- numbers -> curves ----------
class Bag:
    def __init__(s, idb, name, kind):
        s.a = bpy.data.actions.new(name)
        sl = s.a.slots.new(id_type=kind, name=name)
        s.cb = s.a.layers.new('L').strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
        ad = idb.animation_data_create()
        ad.action = s.a
        ad.action_slot = sl

    def fc(s, path, i, F, v, interp=1):
        c = s.cb.fcurves.new(path, index=i)
        n = len(F)
        c.keyframe_points.add(n)
        co = np.empty(2 * n, 'f4')
        co[0::2], co[1::2] = F, v
        c.keyframe_points.foreach_set('co', co)
        c.keyframe_points.foreach_set('interpolation', np.full(n, interp, 'i4'))
        c.update()


def rig_anim(rig, f, f0, f1):
    z = np.load(f)
    a, b = max(f0 - 3, 0), min(f1 + 4, len(z['Q']))
    F = np.arange(a, b)
    B = Bag(rig, rig.name + '_move', 'OBJECT')
    for p in rig.pose.bones:
        p.rotation_mode = 'QUATERNION'
    for nm, q in [(z['names'], z['Q'])] + ([(z['dnames'], z['D'])] if 'D' in z else []):
        for j, n in enumerate(nm):
            for i in range(4):
                B.fc(f'pose.bones["{n}"].rotation_quaternion', i, F, q[a:b, j, i])
    for i in range(3):
        B.fc('pose.bones["pelvis"].location', i, F, z['L'][a:b, i])


def key_anim(objs, table, f0, f1, tag):
    """expressions: every object that has the shape key gets it"""
    F = np.arange(max(f0 - 3, 0), f1 + 4)
    seen = set()
    for o in objs:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if not sk or sk.name in seen:
            continue
        seen.add(sk.name)
        if sk.animation_data and sk.animation_data.drivers:      # trouser keys drive themselves
            continue
        B = None
        for kb in sk.key_blocks[1:]:
            kb.value = 0
            if kb.name in table:
                B = B or Bag(sk, tag + '_' + o.name, 'KEY')
                B.fc(f'key_blocks["{kb.name}"].value', 0, F, np.array([table[kb.name](f / FPS) for f in F]))


def node_anim(tree, node, fn, f0, f1, tag):
    """one number of a node tree over time"""
    F = np.arange(max(f0 - 3, 0), f1 + 4)
    k = 'NODETREE'
    b = NB.get(tree.as_pointer()) or NB.setdefault(tree.as_pointer(), Bag(tree, tag, k))
    b.fc(f'nodes["{node}"].outputs[0].default_value', 0, F, np.array([fn(f / FPS) for f in F]))


NB = {}


# ---------- camera ----------
def camera(f0=None, f1=None, fixed=None):
    cd = bpy.data.cameras.new('CAM')
    co = bpy.data.objects.new('CAM', cd)
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co
    cd.sensor_width = 36
    cd.clip_start, cd.clip_end = .05, 60000
    co.rotation_mode = 'QUATERNION'

    def mat(p, a, roll):
        q = (Vector(a) - Vector(p)).to_track_quat('-Z', 'Y')
        return q @ Matrix.Rotation(math.radians(-roll), 3, 'Z').to_quaternion()
    if fixed is not None:
        co.location = fixed[:3]
        co.rotation_quaternion = mat(fixed[:3], fixed[3:6], 0)
        cd.lens = fixed[6]
        return co
    S = fight.shots()
    F = np.arange(max(f0 - 3, 0), f1 + 4)
    P, Q, L = [], [], []
    shot = lambda t: next((c for n, a, b, c in S if a - 1e-6 <= t < b - 1e-6), S[-1][3])
    for f in F:
        t = f / FPS
        e = min(max(f, f0), f1) / FPS
        if shot(t) is not shot(e):                  # beyond the piece it goes on moving, so the smear of its last picture is whole, but never over a cut
            t = e
        c = shot(t)
        p, a, l, r = c.at(t)
        q = mat(p, a, r)
        if Q and q.dot(Q[-1]) < 0:
            q.negate()
        P.append(p), Q.append(q), L.append(l)
    B = Bag(co, 'cam', 'OBJECT')
    for i in range(3):
        B.fc('location', i, F, np.array(P)[:, i])
    for i in range(4):
        B.fc('rotation_quaternion', i, F, np.array(Q)[:, i])
    B2 = Bag(cd, 'lens', 'CAMERA')
    B2.fc('lens', 0, F, np.array(L))
    return co


def plain_world():
    """until the painted world is there: sky ramp and a mirror"""
    w = bpy.data.worlds.new('W')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = look.NT(w.node_tree)
    w.node_tree.nodes.clear()
    g = t.n('ShaderNodeTexCoord')
    s = t.n('ShaderNodeSeparateXYZ')
    t.l(g.outputs['Generated'], s.inputs[0])
    r = t.n('ShaderNodeValToRGB')
    t.l(s.outputs[2], r.inputs[0])
    cr = r.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0, look.lin('#f7b45c')
    cr.elements[1].position, cr.elements[1].color = .55, look.lin('#2c6b7c')
    for p, c in ((.1, '#ee7d6c'), (.22, '#a85a80')):
        cr.elements.new(p).color = look.lin(c)
    b = t.n('ShaderNodeBackground')
    t.l(r.outputs[0], b.inputs[0])
    o = t.n('ShaderNodeOutputWorld')
    t.l(b.outputs[0], o.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=4000)
    p = bpy.context.object
    p.name = 'plain_lake'
    m = bpy.data.materials.new('plain_lake')
    m.use_nodes = True
    t = look.NT(m.node_tree)
    m.node_tree.nodes.clear()
    gl = t.n('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0
    gl.inputs[0].default_value = (.82, .80, .86, 1)
    o = t.n('ShaderNodeOutputMaterial')
    t.l(gl.outputs[0], o.inputs[0])
    p.data.materials.append(m)


W = None


def world(f0, f1):
    """the painted world; scene frame = film frame, so it runs on film time"""
    global W, RINGS
    import env
    if os.path.exists(SH + 'body_hero.npz') and os.path.exists(SH + 'body_master.npz'):
        import fx
        RINGS = fx.rings_extra()
    W = env.build_env(bpy.context.scene, t0=0.0, fps=FPS)
    OB['env'] = list(W.collection.all_objects)
    W.lake['lines'].outputs[0].default_value = .30      # the long pale lines on the water looked like scratches
    rings_on_lake(f0, f1)
    # where the broken moon hangs: it stays for a whole take, so it never jumps on screen
    t = (f0 + f1) / 2 / FPS
    az, el, rad = next(m for a, b, m in MOON if a <= t < b)
    env.place_moon(W.moon, az, el, rad)


MOON = [(-1, 22.1, (6.5, 16.6, 5.2)), (22.1, 24.5, (6.5, 16.6, 5.2)), (24.5, 99, (6.5, 16.6, 5.2))]


def feet():
    """when and where feet (or bodies) touch the water: [(x, y, seconds, strength)]"""
    out = []
    for k, st in (('hero', .941), ('master', 1.242)):
        f = SH + f'body_{k}.npz'
        if not os.path.exists(f):
            continue
        z = np.load(f)
        nm = list(z['names'])
        P = z['P']
        for b, lim in (('foot_l', .13), ('foot_r', .13), ('ball_l', .07), ('ball_r', .07), ('pelvis', .22), ('hand_l', .10), ('hand_r', .10)):
            if b not in nm:
                continue
            p = P[:, nm.index(b)]
            sc = st / .941
            low = p[:, 2] < lim * sc
            v = np.r_[0, np.diff(p[:, 2])] * FPS
            for i in np.where(low[1:] & ~low[:-1])[0] + 1:
                s = min(1.3, .25 + abs(v[i]) * .16)
                out.append((float(p[i, 0]), float(p[i, 1]), i / FPS, s))
            # a foot that slides or stands draws small rings now and then
            sp = np.linalg.norm(np.diff(p[:, :2], axis=0, prepend=p[:1, :2]), axis=1) * FPS
            if b.startswith('ball'):
                last = -9
                for i in np.where(low)[0]:
                    gap = .9 if sp[i] < .25 else .28               # a sliding foot: few and weak ones, many strong ones looked like scribbles
                    if i / FPS - last > gap:
                        out.append((float(p[i, 0]), float(p[i, 1]), i / FPS, .22 if sp[i] < .25 else min(.42, .14 + sp[i] * .03)))
                        last = i / FPS
    return out


def ring_slots(n=12):
    """hands the rings of the whole film out to the twelve slots of the lake, once, so that every piece of film shows the same"""
    R = sorted(feet() + RINGS, key=lambda r: r[2])
    kept = []
    for r in R:                                              # two feet at the same place make one ring
        near = next((q for q in reversed(kept[-12:]) if abs(r[2] - q[2]) < .10 and math.dist(r[:2], q[:2]) < .4), None)
        if near is None:
            kept.append(r)
        elif r[3] > near[3]:
            kept[kept.index(near)] = r
    S = [[] for _ in range(n)]
    left = lambda s, t: 0 if not s else s[-1][3] * math.exp(-.85 * (t - s[-1][2]))      # how strong the old ring still is
    for r in kept:
        k = min(range(n), key=lambda k: left(S[k], r[2]))
        if left(S[k], r[2]) < .6 * r[3]:
            S[k].append(r)
    return S


RINGS = []           # extra rings from the effects: (x, y, seconds, strength)


def lake_speed(fr):
    """how fast the camera moves in every picture, m/s, without the jumps, a little smoothed"""
    S = fight.shots()

    def at(t):
        t = min(max(t, 0), 40.999)
        c = next((c for n, a, b, c in S if a - 1e-6 <= t < b - 1e-6), S[-1][3])
        return np.array(c.at(t)[0], float)
    k = np.arange(fr[0] - 6, fr[-1] + 7)
    v = np.array([np.linalg.norm(at((f + .5) / FPS) - at((f - .5) / FPS)) * FPS for f in k])
    v[v > 90] = 0
    w = np.exp(-(np.arange(-6, 7) / 2.4) ** 2 / 2)
    return np.convolve(v, w / w.sum(), 'same')[6:-6]


def rings_on_lake(f0, f1):
    tree = W.lake_object.data.materials[0].node_tree
    B = Bag(tree, 'rings', 'NODETREE')
    n = 0
    for k, s in enumerate(ring_slots()):
        v = [r for r in s if r[2] * FPS <= f1 + 1]
        first = max([i for i, r in enumerate(v) if r[2] * FPS <= f0] or [0])
        v = v[first:]
        n += len(v)
        if not v:
            v = [(0, 0, 1e6, 0)]
        F = np.array([-10] + [math.floor(r[2] * FPS) for r in v[1:]], float)
        for i, q in enumerate(('X', 'Y', 'Start', 'Strength')):
            B.fc(f'nodes["r{k:02d}_{q}"].outputs[0].default_value', 0, F, np.array([r[i] for r in v], float), interp=0)
    # pale ring lines right before the lens look like scratches on the film: they fade in from 1.9 to 3.7 m
    for n in list(tree.nodes):
        x = n.inputs[0].links[0].from_node if n.type == 'MIX_SHADER' and n.inputs[0].is_linked else None
        if x is None or x.type != 'MATH' or x.operation != 'MAXIMUM' or not x.inputs[0].is_linked:
            continue
        src = x.inputs[0].links[0].from_socket
        r = tree.nodes.new('ShaderNodeMapRange')
        r.interpolation_type = 'SMOOTHSTEP'
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 1.9, 3.7
        tree.links.new(tree.nodes.new('ShaderNodeCameraData').outputs['View Distance'], r.inputs['Value'])
        m = tree.nodes.new('ShaderNodeMath')
        m.operation = 'MULTIPLY'
        tree.links.new(src, m.inputs[0]), tree.links.new(r.outputs[0], m.inputs[1]), tree.links.new(m.outputs[0], x.inputs[0])
        print('ring lines fade near the lens')
    # a camera that rushes over the water passes a small wave with every picture: then these waves can only flicker, so they lie down
    calm, L = tree.nodes['waves'], tree.links
    fr = np.arange(int(f0) - 2, int(f1) + 3)
    v = lake_speed(fr)
    todo = [l.to_node for l in calm.outputs[0].links if l.to_node.type == 'MATH' and l.to_socket == l.to_node.inputs[1]]
    for n in todo:
        x = n.outputs[0].links[0].to_node.inputs['Vector'].links[0].from_node      # back from "times strength" to the noise it belongs to
        while x.type != 'TEX_NOISE':
            i = [i for i in x.inputs if i.is_linked]
            x = i[0].links[0].from_node
        sc = x.inputs['Vector'].links[0].from_node.inputs['Scale'].default_value
        lo, top = {True: (.10, .85), False: (.08, .72)}[sc > .8]
        if sc < .2:
            continue
        u = np.clip((v / FPS * sc - lo) / (.45 - lo), 0, 1)
        val = 1 - top * u * u * (3 - 2 * u)
        if val.min() > .999:
            continue
        q = tree.nodes.new('ShaderNodeValue')
        q.name = f'lie_{sc:.2f}'
        m = tree.nodes.new('ShaderNodeMath')
        m.operation = 'MULTIPLY'
        L.new(calm.outputs[0], m.inputs[0]), L.new(q.outputs[0], m.inputs[1]), L.new(m.outputs[0], n.inputs[1])
        B.fc(f'nodes["{q.name}"].outputs[0].default_value', 0, fr.astype(float), val)
        print(f'waves {sc:.2f}: strength {val.min():.2f} to {val.max():.2f}')
    print('rings', n)


# ---------- the mask ----------
BREAK = 33.12           # second at which it breaks
GO, DOWN = 35.16, 35.95           # the half of the mask starts to fall; it touches the lake (camera keys in fight.py)
HALF = ('shard_horn_l', 8)       # what falls to the water at the end of the shot: the horn and its nearest pieces


def switch(o, on, f0, f1):
    """on: [(second, shown?)]"""
    o.hide_viewport = False
    B = Bag(o, o.name + '_show', 'OBJECT') if not o.animation_data or not o.animation_data.action else None
    F = [-10] + [math.ceil(t * FPS - 1e-6) for t, _ in on[1:]]
    if B:
        B.fc('hide_render', 0, np.array(F, float), np.array([0. if v else 1. for _, v in on]), interp=0)
    return B


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def spot(cam, t, sx, sy, dy):
    """the place that stands at (sx, sy) of the picture (-1..1) at second t, dy metres nearer to the camera than what it looks at"""
    p, a, l, r = cam.at(t)
    z = np.asarray(a) - p
    D = np.linalg.norm(z) + dy
    z = z / np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1.])
    x /= np.linalg.norm(x)
    y = np.cross(x, z)
    q = l / 18
    return p + z * D + x * (sx * D / q) + y * (sy * D / q * 9 / 16)


def mask(objs, f0, f1):
    """on until it breaks, then the old man's face; the pieces fly off slowly, half of it falls to the lake"""
    by = {o.name.split('.')[0] if o.name.split('.')[-1].isdigit() else o.name: o for o in objs}
    for n in ('mask', 'mask_void', 'mask_eyes'):
        if n in by:
            switch(by[n], [(-1, True), (BREAK, False)], f0, f1)
    for n in ('master_face', 'eye_l', 'eye_r', 'moustache'):
        if n in by:
            switch(by[n], [(-1, False), (BREAK, True)], f0, f1)
    sh = [o for n, o in by.items() if n.startswith('shard_')]
    fb, fe = math.ceil(BREAK * FPS), int(37.3 * FPS)
    if f1 < fb or f0 > fe:
        for o in sh:
            o.hide_render = True
        return
    for o in sh:                                   # what is switched off is not worked out: switch on first, then ask where it is
        o.hide_viewport = False
        o.hide_set(False)
    s = bpy.context.scene
    s.frame_set(fb)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    MW = {o.name: o.evaluated_get(dg).matrix_world.copy() for o in sh}
    c = sum((m.translation for m in MW.values()), Vector()) / len(sh)
    camera_at = {}
    S = fight.shots()
    cam = next(c for n, a, b, c in S if a <= 35 < b)
    r = np.random.default_rng(5)
    F = np.arange(fb, fe + 1)
    # time runs fast for the first pictures, then slowly, but no piece hangs still near his face
    tau = np.interp(F / FPS, [BREAK, BREAK + .13, 33.9, 34.75, 36.5], [0, .20, .75, 1.55, 3.6])
    print('shards', len(sh), 'middle', [round(x, 2) for x in c], 'head', [round(x, 2) for x in next(o for o in objs if o.type == 'ARMATURE').evaluated_get(dg).pose.bones['head'].matrix.translation])
    horn = next(o for o in sh if o.name.startswith(HALF[0]))            # the horn and what is nearest to it: brow, eye socket, cheek
    d_ = sorted(sh, key=lambda o: (MW[o.name].translation - MW[horn.name].translation).length if 'horn_r' not in o.name else 9)
    hold = d_[:HALF[1]]
    print('half', [o.name for o in hold])
    mid = sum((MW[o.name].translation for o in hold), Vector()) / max(1, len(hold)) if hold else c
    qh = r.normal(0, 1, 3)
    for o in sh:
        M0 = MW[o.name]
        o.parent = None
        o.matrix_world = M0
        o.rotation_mode = 'QUATERNION'
        p0 = np.array(M0.translation)
        q0 = M0.to_quaternion()
        half = o in hold
        d = p0 - np.array(c)
        v = d / max(np.linalg.norm(d), .02) * r.uniform(.5, 1.5) + r.normal(0, .25, 3) + [-.15, -.35, .25]
        ax, w = Vector(r.normal(0, 1, 3)).normalized(), r.uniform(1.5, 6)
        if 'horn_r' in o.name:                          # the old stump drops away at once
            v = np.array([-1.5, -.5, -.5])
        L, Q = [], []
        for f, t in zip(F, tau):
            if not half:
                p = p0 + v * t + np.array([0, 0, -1.6]) * t * t
                q = Quaternion(ax, w * t) @ q0
            else:                                       # the two pieces stay together and lead the camera down
                x = f / FPS
                m0 = np.array(mid)
                g = float(np.clip((x - BREAK) / 1.05, 0, 1))
                g = 1 - (1 - g) ** 2.6                                    # flung off on the free side, away from the moon
                w_ = float(ease((x - BREAK) / .80) * (1 - np.clip((x - 34.90) / (GO + .06 - 34.90), 0, 1) ** 1.6)) * 1.55     # tumbling up and out of the picture by 33.9; at 35.0 it drops in from above
                u = float(np.clip((x - BREAK) / (GO - BREAK), 0, 1))
                k = float(ease((x - GO) / .34))                            # it tips and falls, and takes the eye of the camera along
                h = float(np.clip((x - GO) / (DOWN - GO), 0, 1))
                a1 = spot(cam, min(x, DOWN), (-.50 + .03 * u) * (1 - k), (.50 - .16 * u) * (1 - k) + w_, -.42 * (1 - h))
                if x > DOWN:                                              # it stands in the water like a fin and goes under
                    a1 = a1 + [0, 0, -.30 * (x - DOWN) ** 1.3]
                e = m0 * (1 - g) + a1 * g
                R = Quaternion(Vector((.25, 1, .35)).normalized(), -.62 * g - .22 * u - 2 * math.pi * ease((x - BREAK) / 1.9) - (2 * math.pi - .84) * h ** .9)
                p = e + np.array(R @ (M0.translation - Vector(m0)))
                q = R @ q0
            if Q and q.dot(Q[-1]) < 0:
                q.negate()
            L.append(p), Q.append(q)
        B = switch(o, [(-1, False), (BREAK, True), (37.2 if half else 35.46, False)], f0, f1)
        L, Q = np.array(L), np.array(Q)
        for i in range(3):
            B.fc('location', i, F, L[:, i])
        for i in range(4):
            B.fc('rotation_quaternion', i, F, Q[:, i])


# ---------- cracks run over the mask before it breaks ----------
CRACK = [(31.58, 0), (31.67, .060), (32.00, .085), (32.36, .092), (32.41, .145), (32.68, .155), (32.73, .215), (32.90, .225), (32.95, .310), (33.12, .460)]     # how far (m) from the blow, in jerks
CRACK_LIGHT = [(31.58, 0), (32.36, .0), (32.41, .22), (32.68, .22), (32.73, .50), (32.90, .50), (32.95, .85), (33.12, 1.5)]                                       # the light in the cracks
BLOW = (.030, -.10, -.115)       # where the fist met it, from the middle of the mask at rest: the chin, a little on the camera's side


def cracks(objs, f0, f1):
    """the cracks are exactly the edges along which the mask will fall apart: distance of every point to the next piece"""
    if f1 < CRACK[0][0] * FPS or f0 > BREAK * FPS + 1:
        return
    from mathutils.kdtree import KDTree
    by = {o.name.split('.')[0]: o for o in objs}
    mk = by['mask']
    rig = next(o for o in objs if o.type == 'ARMATURE')
    sh = [o for n, o in by.items() if n.startswith('shard_') and 'horn' not in n]
    keep = [(o, o.hide_viewport) for o in sh]
    for o in sh:
        o.hide_viewport = False
        o.hide_set(False)
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    P, G = [], []
    for k, o in enumerate(sh):
        M = np.array(o.evaluated_get(dg).matrix_world)
        co = np.empty(len(o.data.vertices) * 3, 'f4')
        o.data.vertices.foreach_get('co', co)
        P.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        G.append(np.full(len(o.data.vertices), k))
    M = np.array(mk.evaluated_get(dg).matrix_world)
    rig.data.pose_position = 'POSE'
    for o, h in keep:
        o.hide_viewport = h
    P, G = np.vstack(P), np.concatenate(G)
    co = np.empty(len(mk.data.vertices) * 3, 'f4')
    mk.data.vertices.foreach_get('co', co)
    V = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    c = (P.max(0) + P.min(0)) / 2
    T = []
    for k in range(len(sh)):                          # one tree for each piece
        p = P[G == k]
        t = KDTree(len(p))
        for i, x in enumerate(p):
            t.insert(x, i)
        t.balance()
        T.append(t)
    D = np.array([[t.find(x)[2] for t in T] for x in V])
    D.sort(1)
    d2 = np.where(D[:, 0] < .006, D[:, 1] - D[:, 0], .05)          # points that belong to no piece (horns) stay whole
    far = np.linalg.norm(V - (c + np.array(BLOW)), axis=1)
    for n, v in (('crk', np.clip(1 - d2 / .012, 0, 1)), ('blw', np.clip(1 - far / .5, 0, 1))):
        a = mk.data.attributes.get(n) or mk.data.attributes.new(n, 'FLOAT', 'POINT')
        a.data.foreach_set('value', v.astype('f4'))
    print('cracks: points on an edge', int((d2 < .0015).sum()), 'of', len(V), 'mask', [round(float(x), 3) for x in P.max(0) - P.min(0)])
    F = np.arange(max(f0 - 2, 0), f1 + 3)
    for m in {s.material for s in mk.material_slots if s.material}:
        em = next((n for n in m.node_tree.nodes if n.type == 'EMISSION'), None)
        if not em or not em.inputs[0].is_linked or m.name.startswith('M_gem') or m.name.startswith('INK'):
            continue
        t = look.NT(m.node_tree)
        old = em.inputs[0].links[0].from_socket
        v = {}
        for n in ('crack_R', 'crack_G'):
            v[n] = t.n('ShaderNodeValue')
            v[n].name = n
        at = lambda n: t.n('ShaderNodeAttribute', attribute_name=n).outputs['Fac']
        e = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, at('crk')), .012)                       # metres to the crack
        r = t.m('MULTIPLY', t.m('SUBTRACT', 1.0, at('blw')), .5)                         # metres to the blow
        k = t.m('DIVIDE', t.m('SUBTRACT', v['crack_R'].outputs[0], r), .055, clamp=True)   # thin towards its end
        w = t.m('MULTIPLY', k, .0017)
        line = t.m('MULTIPLY', t.step(t.m('SUBTRACT', w, e), 0.0, .00035), t.m('GREATER_THAN', k, .02))
        g = v['crack_G'].outputs[0]
        hot = t.v('SCALE', look.lin('#c9fff2')[:3], s=t.m('MULTIPLY', g, 1.9))
        c_ = t.mix(line, old, t.mix(t.m('MINIMUM', t.m('MULTIPLY', g, 1.6), 1.0), look.lin('#1c1030'), hot))
        halo = t.m('MULTIPLY', t.m('MULTIPLY', t.m('EXPONENT', t.m('DIVIDE', e, -.0042)), k), t.m('MULTIPLY', g, .55), clamp=True)
        c_ = t.mix(halo, c_, look.lin('#9dffe8'), 'SCREEN')
        t.put(em.inputs[0], c_)
        for n, T_ in (('crack_R', CRACK), ('crack_G', CRACK_LIGHT)):
            node_anim(m.node_tree, n, lambda x, T_=T_: float(np.interp(x, [a for a, _ in T_], [b for _, b in T_])), f0, f1, 'crack_' + m.name)


# ---------- light on the figures ----------
def aura_paint():
    """mint light on red cloth and skin must not turn grey: the colour is multiplied and only a little light laid on top"""
    n_ = 0
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        for nd in list(m.node_tree.nodes):
            if nd.type != 'MIX' or nd.blend_type != 'SCREEN' or not nd.inputs[7].is_linked:
                continue
            if nd.inputs[7].links[0].from_socket.name != 'aura_col':
                continue
            t = look.NT(m.node_tree)
            c, au = nd.inputs[6].links[0].from_socket, nd.inputs[7].links[0].from_socket
            to = [l.to_socket for l in nd.outputs[2].links]
            sp = t.n('ShaderNodeSeparateColor')
            t.l(c, sp.inputs[0])
            red = t.m('MULTIPLY', t.m('SUBTRACT', sp.outputs[0], sp.outputs[1]), 2.2, clamp=True)
            own = t.v('MULTIPLY', c, t.v('ADD', t.v('SCALE', au, s=.95), (.42, .42, .42)))
            lay = t.v('SCALE', au, s=t.m('SUBTRACT', .40, t.m('MULTIPLY', red, .33)))
            r = t.v('ADD', own, lay)
            for x in to:
                t.l(r, x)
            n_ += 1
    print('aura painted on', n_)


def lights_anim(f0, f1):
    """the light in him falls on whoever is near, and colours his own edge"""
    import fx
    fx.ready()
    F = np.arange(max(f0 - 1, 0), f1 + 2)
    t = F / FPS
    tree = look.lights()
    B = Bag(tree, 'light', 'NODETREE')
    c = fx.HERO.at('spine_03', t)
    d = np.linalg.norm(c - fx.MAST.at('spine_03', t), axis=1)
    a = np.array([faces.ramp(x, faces.AWAKE) for x in t])
    near = np.clip(1.5 - d / 5, 0, 1)
    for i in range(3):
        B.fc(f'nodes["aura_pos"].inputs[{i}].default_value', 0, F, c[:, i])
    B.fc('nodes["aura_pow"].outputs[0].default_value', 0, F, a * near * .9)
    rim, mint = np.array(look.lin(look.PAL['rim'])), np.array(look.lin('#a8ffe9'))
    solo = a * (1 - near)
    # the smaller the figures stand in the picture, the broader and hotter the edge the low sun draws round them
    m = fx.MAST.at('spine_03', t)
    big = np.zeros(len(t))
    for i, x in enumerate(t):
        e, _, _, lens = fx.cam(min(x, fight.END - 1e-3))
        big[i] = lens / 36 / max(min(np.linalg.norm(e - c[i]), np.linalg.norm(e - m[i])), .3)          # a metre, in parts of the picture width
    wide = np.clip((.32 - big) / .17, 0, 1)
    if 'rim_shift' in tree.nodes:
        B.fc('nodes["rim_shift"].outputs[0].default_value', 0, F, .17 * wide)
    for i in range(4):
        B.fc('nodes["rim_col"].outputs[0].default_value', i, F, (rim[i] * (1 - solo) + mint[i] * solo) * (1 + (.30 * wide if i < 3 else 0)))


def scarf_cloth(objs):
    """the loose ends of the scarf: light and shade run softly into each other and lie closer together, the sun edge is narrow on flat cloth, the back is a darker, warm red"""
    m = bpy.data.materials.get('hero_scarf_end')
    ends = [o for o in objs if o.name.startswith('hero_scarf_end')]
    if m is None or not ends:
        return
    for n in m.node_tree.nodes:
        if n.bl_idname != 'ShaderNodeMapRange' or n.inputs['From Min'].is_linked:
            continue
        a, b = n.inputs['From Min'], n.inputs['From Max']
        mid = (a.default_value + b.default_value) / 2
        if abs(mid - .10) < .002:                            # where light turns to shade
            a.default_value, b.default_value = -.12, .34
        elif abs(mid - (1 - .42)) < .002:                    # the sun edge
            a.default_value, b.default_value = .86, .97
        elif abs(mid - .30) < .002:                          # the light of the awakening: it only tints the red, a whole end never turns mint
            a.default_value, b.default_value, n.inputs['To Max'].default_value = .05, .90, .40
    for n in m.node_tree.nodes:
        if n.type == 'MIX':
            for i in n.inputs:
                if i.type == 'RGBA' and not i.is_linked and max(abs(p - q) for p, q in zip(i.default_value, look.lin(look.PAL['scarf']))) < .002:
                    i.default_value = look.lin('#cc2446')
    k = m.copy()
    k.name = 'hero_scarf_back'
    t = look.NT(k.node_tree)
    e = next(n for n in k.node_tree.nodes if n.type == 'EMISSION')
    t.l(t.v('MULTIPLY', e.inputs[0].links[0].from_socket, (.60, .52, .50)), e.inputs[0])
    for o in ends:
        o.data.materials.append(k)
        o.modifiers['thick'].material_offset = len(o.data.materials) - 1


def broad_rim():
    """lets the width of the sun edge be keyed: a further output of the shared light, taken off the edge in every cel material"""
    g = look.lights()
    if 'rim_shift' not in g.nodes:
        g.interface.new_socket('rim_shift', in_out='OUTPUT', socket_type='NodeSocketFloat')
        n = g.nodes.new('ShaderNodeValue')
        n.name = 'rim_shift'
        n.outputs[0].default_value = 0.
        g.links.new(n.outputs[0], next(x for x in g.nodes if x.bl_idname == 'NodeGroupOutput').inputs['rim_shift'])
    done = 0
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        L = next((x for x in m.node_tree.nodes if x.bl_idname == 'ShaderNodeGroup' and x.node_tree == g), None)
        if L is None or not L.outputs['rim_dir'].is_linked:
            continue
        for a in L.outputs['rim_dir'].links:
            dot = a.to_node
            for b in dot.outputs['Value'].links:
                if b.to_node.bl_idname != 'ShaderNodeMapRange':
                    continue
                for d in b.to_node.outputs[0].links:                      # the product of both conditions; the other one is the edge
                    e = next((x.links[0].from_node for x in d.to_node.inputs if x.is_linked and x.links[0].from_node != b.to_node), None)
                    if e is None or e.bl_idname != 'ShaderNodeMapRange' or e.inputs['From Min'].is_linked:
                        continue
                    t = look.NT(m.node_tree)
                    for k in ('From Min', 'From Max'):
                        v = e.inputs[k].default_value
                        t.l(t.m('SUBTRACT', v, t.m('MULTIPLY', L.outputs['rim_shift'], .4 if m.name.startswith('hero_scarf_') else 1.)), e.inputs[k])
                    done += 1
    print('broad rim in', done, 'materials')


def pieces(me):
    """number of the connected piece every vertex belongs to"""
    e = np.empty(len(me.edges) * 2, 'i4')
    me.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    lab = np.arange(len(me.vertices))
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
        new = lab.copy()
        np.minimum.at(new, e[:, 0], m)
        np.minimum.at(new, e[:, 1], m)
        new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def moustache(objs):
    """the two halves start under the nose, thin, and meet there; they were blunt and stood off the lip"""
    for o in objs:
        if o.name.split('.')[0] != 'moustache':
            continue
        keys = [o.data.vertices] + ([k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])
        base = np.empty(len(o.data.vertices) * 3, 'f4')
        o.data.vertices.foreach_get('co', base)
        base = base.reshape(-1, 3)
        ax = np.abs(base[:, 0])
        u = np.clip((ax - .010) / .036, 0, 1)
        u = u * u * (3 - 2 * u)
        near = (base[:, 2] > 2.0) & (ax < .05)
        for V in keys:
            co = np.empty(len(V) * 3, 'f4')
            V.foreach_get('co', co)
            co = co.reshape(-1, 3)
            t = np.where(near, .22 + .78 * u, 1)
            cz, cy = 2.0225, base[near, 1].mean()
            co[:, 2] = np.where(near, cz + (co[:, 2] - cz) * t - .0050 * (1 - u), co[:, 2])
            co[:, 1] = np.where(near, cy + (co[:, 1] - cy) * t, co[:, 1])
            co[:, 0] = np.where(near, np.sign(base[:, 0]) * np.maximum(np.abs(co[:, 0]) - .0100 * (1 - u), .0004), co[:, 0])
            V.foreach_set('co', co.ravel())
        o.data.update()


def clear_cloth(objs, gap=.012, deep=.14, first=12800):
    """loose hair lies ON the cloth: a lock that runs under the mantle or the robe is lifted out, ring by ring (8 points each), so it keeps its shape.
    `first`: up to there the mesh is the braid, which the chains already lay on the cloth"""
    by = {o.name.split('.')[0]: o for o in objs}
    o = by['beard']
    a = o.data.attributes.new('ring', 'INT', 'POINT')
    a.data.foreach_set('value', np.maximum((np.arange(len(o.data.vertices)) - first) // 8, -1).astype('i4'))
    r = by['robe'].copy()                                   # the solved robe without its fine layers: quick to ask for the nearest place
    r.name = 'robe_drive'
    by['robe'].users_collection[0].objects.link(r)
    for m in list(r.modifiers):
        if m.name not in ('rig', 'cloth'):
            r.modifiers.remove(m)
    r.hide_render = True
    r.hide_viewport = False
    g = bpy.data.node_groups.new('CLEAR_CLOTH', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    t = look.NT(g)
    gi, go = t.n('NodeGroupInput'), t.n('NodeGroupOutput')
    geo = gi.outputs[0]
    at = t.n('GeometryNodeInputNamedAttribute', data_type='INT')
    at.inputs[0].default_value = 'ring'
    ring = next(q for q in at.outputs if q.enabled and q.name == 'Attribute')

    def over_ring(kind, value, dtype, out):
        q = t.n(kind, data_type=dtype, domain='POINT')
        ins = [x for x in q.inputs if x.enabled]
        t.put(ins[0], value)
        t.l(ring, ins[1])
        return next(x for x in q.outputs if x.enabled and x.name == out)
    for d in (by['mantle_drive'], r):
        inf = t.n('GeometryNodeObjectInfo', transform_space='RELATIVE')
        inf.inputs['Object'].default_value = d
        me = inf.outputs['Geometry']
        px = t.n('GeometryNodeProximity', target_element='FACES')
        t.l(me, next(i for i in px.inputs if i.type == 'GEOMETRY'))
        sm = t.n('GeometryNodeSampleNearestSurface', data_type='FLOAT_VECTOR')
        t.l(me, sm.inputs[0])
        t.l(t.n('GeometryNodeInputNormal').outputs[0], next(i for i in sm.inputs if i.name == 'Value' and i.enabled))
        n = t.v('NORMALIZE', next(q for q in sm.outputs if q.name == 'Value' and q.enabled))
        p = t.n('GeometryNodeInputPosition').outputs[0]
        v = t.v('SUBTRACT', p, px.outputs['Position'])
        dn, ln = t.v('DOT_PRODUCT', v, n), t.v('LENGTH', v)
        near = t.m('LESS_THAN', ln, deep)
        flat = t.m('MAXIMUM', t.m('GREATER_THAN', t.m('ABSOLUTE', dn), t.m('MULTIPLY', ln, .72)), t.m('LESS_THAN', ln, .006))      # beside the edge of the sheet is not under it
        need = t.m('MULTIPLY', t.m('MULTIPLY', near, flat), t.m('MAXIMUM', t.m('SUBTRACT', gap, dn), 0))
        top = over_ring('GeometryNodeFieldMinAndMax', need, 'FLOAT', 'Max')
        way = t.v('NORMALIZE', over_ring('GeometryNodeFieldAverage', t.v('SCALE', n, s=need), 'FLOAT_VECTOR', 'Mean'))
        st = t.n('GeometryNodeSetPosition')
        t.l(geo, st.inputs[0])
        t.put(st.inputs['Selection'], t.m('GREATER_THAN', ring, -.5))
        t.put(st.inputs['Offset'], t.v('SCALE', way, s=top))
        geo = st.outputs[0]
    t.l(geo, go.inputs[0])
    md = o.modifiers.new('clear', 'NODES')
    md.node_group = g
    o.modifiers.move(len(o.modifiers) - 1, 1 + next(i for i, m in enumerate(o.modifiers) if m.type == 'ARMATURE'))


COLL = dict(body='BODY', head='HEAD', master='MASTER', env='ENV')
o_ = {}                                                     # the options of the command line
OB = {}


def load(parts, f0, f1, anim=True):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for p in parts:
        if p == 'env':
            world(f0, f1)
            continue
        if p == 'fx':
            continue
        c, OB[p] = append(p, COLL[p])
        fix_shadow(OB[p])
        if p == 'body':
            scarf_cloth(OB[p])
        if p == 'master':
            moustache(OB[p])
        rig = next((o for o in OB[p] if o.type == 'ARMATURE'), None)
        if anim and rig and os.path.exists(SH + f'anim_{p}.npz'):
            rig_anim(rig, SH + f'anim_{p}.npz', f0, f1)
    if 'env' not in OB:
        plain_world()
    if anim:
        if 'head' in OB:
            key_anim(OB['head'], faces.hero(), f0, f1, 'hero')
            for t in bpy.data.node_groups:
                if t.name.startswith('HEAD_STATE') and 'AWAKE' in t.nodes:
                    node_anim(t, 'AWAKE', lambda t: faces.ramp(t, faces.AWAKE), f0, f1, 'awake')
        if 'master' in OB:
            key_anim(OB['master'], faces.master(), f0, f1, 'master')
    for m in bpy.data.materials:           # core and vents of the gauntlets
        if m.use_nodes and 'GLOW' in m.node_tree.nodes and m.name.startswith('hero_'):
            node_anim(m.node_tree, 'GLOW', faces.core if 'core' in m.name else faces.vent, f0, f1, m.name)
        if anim and m.use_nodes and 'eye_power' in m.node_tree.nodes:
            node_anim(m.node_tree, 'eye_power', faces.mask_eyes, f0, f1, 'mask_eyes')
    if 'body' in OB and anim:
        for o in OB['body']:
            if o.name.startswith('hero_gauntlets'):
                key_anim([o], dict(vents_l=faces.vents_open, vents_r=faces.vents_open), f0, f1, 'vents')
    if 'master' in OB:
        if o_.get('clear', '1') == '1':
            clear_cloth(OB['master'])
        cracks(OB['master'], f0, f1)
        mask(OB['master'], f0, f1)
    if anim:
        broad_rim()
        lights_anim(f0, f1)
    if 'fx' in parts:
        import fx
        fx.build(f0, f1)
    aura_paint()
    # nothing here is lit by lamps: without this Cycles sorts a million glowing triangles as lamps for every picture
    for m in bpy.data.materials:
        m.cycles.emission_sampling = 'NONE'
    if sc.world:
        sc.world.cycles.sampling_method = 'NONE'
    sc.frame_start, sc.frame_end = f0, f1


def opts(a):
    o = {}
    for x in a:
        if '=' in x:
            k, v = x.split('=', 1)
            o[k] = v
    return o


if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--') + 1:]
    o = opts(A)
    o_.update(o)
    A = [x for x in A if '=' not in x]
    t_ = time.time()
    res = tuple(int(x) for x in o.get('res', '1920x1080').split('x'))
    parts = o.get('parts', 'body,head,master,env,fx').split(',')
    if A[0] == 'still':
        ts = [float(x) for x in o['t'].split(',')]
        fs = [int(round(t * FPS)) for t in ts]
        load(parts, min(fs), max(fs))
        s = look.setup(res, int(o.get('pct', 100)), int(o.get('spp', 24)))
        cam = o.get('cam', 'film')
        if cam == 'film':
            camera(min(fs), max(fs))
        else:
            camera(fixed=[float(x) for x in cam.split(',')])
        if o.get('fin', '1') == '1' and cam == 'film':
            import finish
            finish.build(s, min(fs), max(fs))
        s.render.compositor_device = o.get('comp', 'GPU')
        print('loaded', round(time.time() - t_, 1))
        for i, f in enumerate(fs):
            s.frame_set(f)
            if 'FINISH' in bpy.data.node_groups and o.get('smear', '1') == '1':
                print('smear', f, round(finish.smear(s, f), 2))
            s.render.filepath = A[1] if len(fs) == 1 else A[1].replace('.png', f'_{f:04d}.png')
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print('drawn', f, round(time.time() - t, 1), 's')
    else:
        f0, f1 = int(round(float(A[2]) * FPS)), int(round(float(A[3]) * FPS)) - 1
        load(parts, f0, f1)
        s = look.setup(res, int(o.get('pct', 100)), int(o.get('spp', 8)))
        camera(f0, f1)
        if o.get('fin', '1') == '1':
            import finish
            finish.build(s, f0, f1)
        s.render.compositor_device = o.get('comp', 'GPU')
        s.render.image_settings.file_format = 'JPEG'
        s.render.image_settings.quality = int(o.get('q', 90))
        os.makedirs(A[1], exist_ok=True)
        print('loaded', round(time.time() - t_, 1))
        t = time.time()
        for f in range(f0, f1 + 1, int(o.get('step', 1))):
            p = f'{A[1]}/f_{f:04d}.jpg'
            if os.path.exists(p):
                continue
            s.frame_set(f)
            if 'FINISH' in bpy.data.node_groups and o.get('smear', '1') == '1':
                finish.smear(s, f)
            s.render.filepath = p
            bpy.ops.render.render(write_still=True)
        print('drawn', f0, f1, round((time.time() - t) / max(1, f1 - f0 + 1), 2), 's each')
