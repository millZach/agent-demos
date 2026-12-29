"""Puts everything together and draws the four stills.
  blender -b -P stills.py -- <name> <out.png> [w h samples] [key=value ...]
names: wide (0:08), catch (0:23), pin (0:41), place (0:46.4), lamp (0:58)
keys: without=ox,people,...  exposure=0.2  cam=x,y,z,tx,ty,tz,lens"""
import importlib, json, math, os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import V, unit
from mathutils import Matrix, Vector

ROOT = os.environ.get('ATEASE', '/work/atease')
T0 = time.time()
STILL = {'wide': dict(t=8., light='sun', wet=0., pose=('rest', 'rest'), focus=(0, 0, 9), f=11.),
         'catch': dict(t=23., light='storm', wet=1., pose=('catch', 'catch'), focus=(-17.95, -26.1, 12.75), f=7., exposure=.15),
         'pin': dict(t=41., light='storm', wet=1., pose=('pin', 'pin'), focus=(-1.8, .3, 9.52), f=8., exposure=.5),
         'place': dict(t=46.4, light='storm', wet=1., pose=('place', 'place'), focus=(-2.4, -.76, 8.9), f=9.),
         'click': dict(t=47., light='storm', wet=1., pose=('place', 'place'), focus=(-2.4, -.78, 8.93), f=2.8, cam=((-1.25, -2.75, 9.12), (-1.98, -.75, 9.12), 37.), exposure=.45),
         'lamp': dict(t=58., light='after', wet=.8, pose=('rest', 'rest'), focus=(19.0, 6.93, 21.55), f=16., cam=((13.55, 6.1, 22.27), (19.5, 7., 21.5), 92.))}


def say(*a):
    print(f'[stills {time.time() - T0:5.1f}s]', *a, flush=True)


def add(path, name):
    """Append one collection of another file."""
    if not os.path.exists(path):
        say('MISSING', path); return False
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        if name not in src.collections:
            say('no collection', name, 'in', path, src.collections[:12]); return False
        dst.collections = [name]
    bpy.context.scene.collection.children.link(dst.collections[0])
    say('added', name)
    return True


def camera_at(t):
    C = json.load(open(ROOT + '/flow/camera.json'))
    c = min(C, key=lambda q: abs(q['t'] - t))
    return c['pos'], c['target'], c['lens']


def shift(points, at):
    return np.asarray(points, float) + V(at)


def laundry_wide(K):
    import laundry, sock
    F = ROOT + '/laundry'
    laundry.hang_all(F, 'breeze', K)
    sock_on_line(K, laundry.SOCK_X, 'wind')
    laundry.ropes()


def sock_on_line(K, x, case, tight=0., wet=0.):
    import laundry, sock
    y = -.6 - .155
    z = float(laundry.line(x, tight=tight))
    G = np.load(f'{ROOT}/sock/{case}.npz')['P'][-1]
    sock.knit(shift(G, (x, y, z)), 'sock', wet)
    r = sock.clothespin(K, 'sockpin', 1.45, (x, y - .0045, z - .018))
    r.rotation_euler = (0, 0, math.pi / 2)


def mirror_line(K, pos, tar, lens, spot=(.05, .024), far=1.45, fill=.3):
    """0:58: the line with the sock as the glass shows it. The real sock lies so far below the eye that its mirror
    image would be a few pixels among the roofs. This second one stands on the mirrored ray of the wanted place in the
    picture (spot: right, up, as parts of the picture width) and only mirror rays can see it."""
    import laundry, sock
    f = unit(V(tar) - V(pos)); r = unit(np.cross(f, V((0, 0, 1)))); u = np.cross(r, f)
    d = unit(f + (r * spot[0] + u * spot[1]) * 36. / lens)
    dg, sc, o = bpy.context.evaluated_depsgraph_get(), bpy.context.scene, V(pos)
    for _ in range(12):
        hit, p, n, _, ob, _ = sc.ray_cast(dg, Vector(o), Vector(d))
        if not hit or any(m.material and m.material.name == 'ox_glass' for m in ob.material_slots):
            break
        o = V(p) + d * .002
    if not hit:
        say('mirror_line: no glass there'); return
    n = V(n) if V(n) @ d < 0 else -V(n)
    m = d - 2 * (d @ n) * n
    c, side = V(p) + m * far, unit(np.cross(m, V((0, 0, 1))))
    M = np.stack([-side, unit(np.cross(V((0, 0, 1)), -side)), V((0, 0, 1))], 1)      # sock frame: x along the rope, -y towards the glass
    if M[:, 1] @ m < 0:
        M[:, :2] *= -1
    say('mirror: hit', ob.name, V(p).round(3), 'mirrored', m.round(3), 'sock at', c.round(2))
    old = set(bpy.data.objects)
    G = np.load(ROOT + '/sock/hang.npz')['P'][-1]
    c = c + V((0, 0, .16))
    sock.knit(G @ M.T + c, 'mirrorsock', .55)
    pin = sock.clothespin(K, 'mirrorpin', 1.45, c + M @ V((0, -.0045, -.018)))
    pin.rotation_euler = Matrix(M @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])).to_euler()
    x = np.linspace(-7, 7, 200)
    laundry.rope('mirrorrope', c + np.outer(x, M[:, 0]) + np.outer(.012 * x * x - .02 * x, V((0, 0, 1))))
    for q in set(bpy.data.objects) - old:        # the wool gets a little fill light of its own: its near side is turned away from the low sun
        if q.name.startswith('mirrorsock'):
            for sl in q.material_slots:
                w = sl.material.copy(); sl.link = 'OBJECT'; sl.material = w
                b = next(k for k in w.node_tree.nodes if k.type == 'BSDF_PRINCIPLED')
                b.inputs['Emission Color'].default_value = (.36, .012, .012, 1) if 'darn' not in q.name else (.42, .12, .07, 1)
                b.inputs['Emission Strength'].default_value = fill
        q.visible_camera = q.visible_diffuse = q.visible_transmission = q.visible_volume_scatter = q.visible_shadow = False


def probe(pos, tar, lens, spot):
    """What the mirrored ray at a place of the picture meets, one thing after the other."""
    f = unit(V(tar) - V(pos)); r = unit(np.cross(f, V((0, 0, 1)))); u = np.cross(r, f)
    d = unit(f + (r * spot[0] + u * spot[1]) * 36. / lens)
    dg, sc, o, turned = bpy.context.evaluated_depsgraph_get(), bpy.context.scene, V(pos), False
    for _ in range(30):
        hit, p, n, _, ob, _ = sc.ray_cast(dg, Vector(o), Vector(d))
        if not hit:
            say('probe', spot, 'leaves towards', d.round(3)); return
        say('probe', spot, ob.name, [m.material.name for m in ob.material_slots if m.material][:3], V(p).round(2), 'cam', ob.visible_camera, 'glossy', ob.visible_glossy, ob.hide_render)
        if not turned and any(m.material and m.material.name == 'ox_glass' for m in ob.material_slots):
            d = d - 2 * (d @ V(n)) * V(n); turned = True
        o = V(p) + d * .003


def pulleys(K):
    import laundry
    for s, x in ((-1, laundry.X0), (1, laundry.X1)):
        for y in (-.6, .6):
            laundry.pulley(K, x, y, s)


def meshes(col, c, r):
    """Mesh objects of a collection whose box comes within r of c."""
    out = []
    for o in bpy.data.collections[col].all_objects:
        if o.type != 'MESH' or o.hide_render:
            continue
        B = np.array([o.matrix_world @ Vector(k) for k in o.bound_box])
        if (B.min(0) < V(c) + r).all() and (B.max(0) > V(c) - r).all():
            out.append(o)
    return out


def touch(A, B):
    """Which of the parts A go into the parts B (triangles that cross)."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()

    def tree(o):
        e = o.evaluated_get(dg); m = e.to_mesh()
        t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]) if m.polygons else None
        e.to_mesh_clear()
        return t
    TA, TB = ([(o.name, t) for o in Q for t in [tree(o)] if t] for Q in (A, B))
    say('touch: parts', len(TA), 'against', [n for n, _ in TB])
    for n, t in TA:
        for m, u in TB:
            k = t.overlap(u)
            if k:
                say('   CROSSING', n, m, len(k))


def build(name, a):
    S = STILL[name]
    skip = a.get('without', '').split(',')
    bpy.ops.wm.open_mainfile(filepath=ROOT + '/land/land.blend')
    sc = bpy.context.scene
    kit.use_gpu(sc)
    say('land')
    import heron, ox, land, laundry, props
    H = O = None
    if 'heron' not in skip and add(ROOT + '/heron/heron.blend', 'HER'):
        H = heron.load()
    if 'ox' not in skip and add(ROOT + '/ox/ox.blend', 'OX'):
        O = ox.load()
    if 'village' not in skip and add(ROOT + '/village/village.blend', 'VILLAGE'):
        import village
        village.wet(S['wet'])
        if name in ('catch', 'pin', 'place', 'click'):
            village.shutters(1.)
    if 'people' not in skip and name == 'wide':
        add(ROOT + '/people/people.blend', 'PEOPLE')
    sc['wet'] = S['wet']
    bpy.context.view_layer.update()
    if H:
        heron.pose(H, S['pose'][0])
        heron.iris(H, .75 if name == 'catch' else .3)
        if 'head' in a:
            heron.head(H, *[float(k) for k in a['head'].split(',')])
    if O:
        ox.pose(O, S['pose'][1])
    if name == 'click':                      # both hands at the sock: the Heron still steadies the cuff, the clothespin goes on
        x, z = -2.4, float(laundry.line(-2.4, tight=1.))
        if H:
            q = [float(k) for k in a.get('tip', '-2.452,-.80,9.0').split(',')]
            heron.pose(H, heron.reach(H, V(q), 30, -26, (2., 6., 11.), roll=4, elbow=14., end='front', start=json.loads(H.root['poses'])['place']))
            heron.head(H, **json.loads(H.root['looks'])['place'])
        if O:
            ox.hold(O, ox.reach(V((x, -.7595, z - .018 + float(a.get('up', .01)))), 90., 0., 1.45, V((-.62, -.55, -.55)), tuple(ox.PLACE['arm']), V((-.25, .15, 1.)), V((12.5, 12.5, 13.5))))
    bpy.context.view_layer.update()
    say('posed')
    kit.PAINT = 'heron'
    K = kit.Kit(5, 'SM')
    pulleys(K)
    pos, tar, lens = camera_at(S['t'])
    if 'cam' in S:
        pos, tar, lens = S['cam']
    if 'cam' in a:
        q = [float(k) for k in a['cam'].split(',')]
        pos, tar, lens = q[:3], q[3:6], q[6]
    if name == 'wide':
        laundry_wide(K)
        if 'HER_pot' in bpy.data.objects:
            props.mint(bpy.data.objects['HER_pot'].matrix_world.translation)
        h = bpy.data.objects.get('VIL_basket_hook')
        props.basket(h.matrix_world.translation if h else (13.2, -2.3, 8.6))
    if name == 'catch':
        import sock, wool
        T = np.array(bpy.data.objects['HER_index_tip'].matrix_world) if H else None
        d = np.load(ROOT + '/sock/tip_real.npz') if os.path.exists(ROOT + '/sock/tip_real.npz') else np.load(ROOT + '/sock/tip2.npz')
        sock.knit(shift(d['P'][-1], (-18, -26, 12.8)), 'sock', .55)
        if T is not None:
            say('fingertip at', T[:3, 3].round(3))
    if name in ('pin', 'place', 'click'):
        import sock
        laundry.ropes(tight=1.)
        if name in ('place', 'click'):
            G = np.load(ROOT + '/sock/hang.npz')['P'][-1]
            sock.knit(shift(G, (-2.4, -.755, float(laundry.line(-2.4, tight=1.)))), 'sock', .55)
        g = bpy.data.objects.get('OX_grip')
        r = sock.clothespin(K, 'heldpin', 1.45 if name == 'click' else 1., None)
        if name == 'click':
            r.location = (-2.4, -.7595, float(laundry.line(-2.4, tight=1.)) - .018 + float(a.get('up', .01)))
            r.rotation_euler = (0, 0, math.pi / 2)
            bpy.context.view_layer.update()
            touch(meshes('HER', S['focus'], .5) + meshes('OX', S['focus'], .5), [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(('sock', 'rope', 'heldpin')))])
        elif g:
            r.parent = bpy.data.objects['OX_pin']
            say('grip at', np.array(g.matrix_world)[:3, 3].round(3))
    if name == 'lamp':
        laundry.ropes()
        sock_on_line(K, -2.4, 'hang', wet=.8)
        if O:
            ox.lamp(O, 1.); ox.iris(O, .8)
            if 'nod' in a:
                ox.head(O, *[float(k) for k in a['nod'].split(',')])
            if 'tilt' in a:
                ox.glass_tilt(O, *[float(k) for k in a['tilt'].split(',')])
            bpy.context.view_layer.update()
            if 'nomirror' not in a:
                mirror_line(K, pos, tar, lens, tuple(float(k) for k in a.get('spot', '.05,.024').split(',')), float(a.get('far', 1.45)), float(a.get('fill', .3)))
            say('glass axis', np.array(O.joints['glass'].matrix_world).round(3).tolist())
    if name in ('catch', 'place', 'click') and H and 'dry' not in a:
        at = V(S['focus'])
        near = meshes('HER', at, 1.1) + (meshes('OX', at, .8) if name != 'catch' and O else [])
        props.drops(near, at, 1.1, 5200, eye=pos, size=(.0007, .0034), lift=.0002)
        low = []
        for src, k in ((bpy.data.objects['sock_skin'], 3), *((o, 7) for o in near if 'index_3' in o.name or 'seg3' in o.name or 'pad' in o.name)):
            q = np.array([src.matrix_world @ v.co for v in src.data.vertices])
            q = q[np.linalg.norm(q - at, axis=1) < .75]
            if len(q) > 20:
                b = np.floor(q[:, 0] / (.07 if k == 3 else .11)).astype(int)
                low += sorted([q[b == i][np.argmin(q[b == i][:, 2])] for i in np.unique(b)], key=lambda p: p[2])[:k]
        say('hanging drops', len(low))
        if low:
            props.hanging(low)
    if S['light'] == 'storm':
        props.rain(pos, tar, lens, int(a.get('rain', 9000 if name == 'catch' else 4500)), float(a.get('rfar', 13. if name == 'catch' else 11.)), seed=8, near=.9 if name == 'catch' else .7, shutter=1 / 42,
                   keep_out=[((-18, -26, 12.8), .35)] if name == 'catch' else [((-1.8, .3, 9.52) if name == 'pin' else (-2.4, -.76, 8.85), .3)])
    say('things')
    if float(a.get('bounce', 200 if name == 'click' else 0)):                                 # pale paving and wet slate throw some light up under the hands
        l = bpy.data.lights.new('bounce', 'AREA'); l.shape, l.size, l.color = 'DISK', 7., (.86, .93, 1.)
        l.energy = float(a.get('bounce', 200))
        o = bpy.data.objects.new('bounce', l); bpy.context.scene.collection.objects.link(o)
        o.location, o.rotation_euler = (-.6, -2., 3.2), (math.pi, 0, 0)
        o.visible_camera = o.visible_glossy = False
    land.haze_everything()
    L = land.light(S['light'])
    if name == 'lamp' and 'LAND_gap' in bpy.data.objects:
        bpy.data.objects['LAND_gap'].visible_glossy = False         # else this wide lamp stands in the glass as a white wedge
    return S, L, pos, tar, lens


def shoot(path, S, L, pos, tar, lens, w, h, spp, a):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('film'); o = bpy.data.objects.new('film', c)
    sc.collection.objects.link(o)
    c.sensor_width, c.lens, c.clip_start, c.clip_end = 36., lens, .03, 30000
    o.location = pos
    o.rotation_euler = (Vector(tar) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    fo = [float(k) for k in a['focus'].split(',')] if 'focus' in a else S['focus']
    c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, float((V(fo) - V(pos)) @ unit(V(tar) - V(pos))), float(a.get('f', S['f']))
    sc.camera = o
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    y = sc.cycles
    y.samples, y.use_adaptive_sampling, y.adaptive_threshold, y.use_denoising = spp, True, .01, True
    y.max_bounces, y.diffuse_bounces, y.glossy_bounces, y.transmission_bounces, y.transparent_max_bounces = 10, 3, 5, 8, 24
    y.sample_clamp_indirect, y.use_light_tree, y.caustics_reflective, y.caustics_refractive = 8., False, False, False
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    sc.view_settings.exposure = L['expo'] + float(a.get('exposure', S.get('exposure', 0)))
    r.image_settings.file_format, r.filepath = 'PNG', path
    if 'save' in a:
        bpy.ops.wm.save_as_mainfile(filepath=a['save'], compress=False)
    if 'probe' in a:
        bpy.context.view_layer.update()
        for q in a['probe'].split(';'):
            probe(pos, tar, lens, tuple(float(k) for k in q.split(',')))
    say('render')
    if 'stats' in a:
        n = {}
        for i in bpy.context.evaluated_depsgraph_get().object_instances:
            o = i.object.original if not i.is_instance else i.instance_object.original
            n[o.name] = n.get(o.name, 0) + 1
        T = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), n.get(o.name, 0), o.name, [m.type for m in o.modifiers]) for o in bpy.data.objects if o.type == 'MESH' and n.get(o.name)), key=lambda q: -q[0])
        say('instances', sum(n.values()), 'meshes', len(T), 'triangles stored', sum(t[0] for t in T))
        for t in T[:25]:
            say('  ', *t)
        say('images', sorted(((round(i.size[0] * i.size[1] * i.channels * (4 if i.is_float else 1) / 1e6), i.name) for i in bpy.data.images), reverse=True)[:14])
    bpy.ops.render.render(write_still=True)
    say('done', path)


if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:]
    a = dict(k.split('=', 1) for k in q if '=' in k)
    q = [k for k in q if '=' not in k]
    w, h, spp = (int(k) for k in q[2:5]) if len(q) > 4 else (960, 540, 48)
    B = build(q[0], a)
    shoot(q[1], *B, w, h, spp, a)
