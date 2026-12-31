"""Two pieces of the film as Blender files of their own: the rock needle with the torn silk, and the village in the last sun. Built from the prepared data with the materials of scene.py, cut out, with light and a camera.
blender -b --factory-startup --python-exit-code 1 --python tools/models.py -- needle out/needle.blend [film=ridge60] [second=6.4] [wide=170] [silk=260] [near=250] [look=out/needle.png]          needs the prepared ridge (tools/final60.sh prep ridge)
blender -b --factory-startup --python-exit-code 1 --python tools/models.py -- village out/village.blend [wide=150] [look=out/village.png]                                    needs the still of the village (SHOT=village tools/make.sh "village silk prep")
DEV=cpu draws the look without a card."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a_ = sys.argv[sys.argv.index('--') + 1:]; WHAT, FILE = a_[0], os.path.abspath(a_[1]); OPT = dict(q.split('=', 1) for q in a_[2:]); LOOK = OPT.get('look')
if WHAT == 'needle': os.environ.update(SHOT='ridge', FLY='whole', FPS='60', IRON='1'); keys = ['film=' + OPT.get('film', 'ridge60'), 'birds=0', 'rimed=.2']
else: os.environ.update(SHOT='village'); os.environ.pop('FLY', None); keys = []
os.environ.setdefault('TDD', ROOT); sys.argv = ['blender', '--', *keys, 'w=1280', 'spp=64']; __file__ = f'{ROOT}/src/scene.py'; text = open(__file__, encoding='utf8').read()
exec(compile(text[:text.index('# ---------- moving pictures ----------')], __file__, 'exec'), globals())          # the whole scene, up to the drawing


def cut(o, keep):
    """The same mesh with only those points (and the faces that have all their points)."""
    me = o.data; n = len(me.vertices); nf = len(me.polygons); new = bpy.data.meshes.new(o.name); used = keep.copy()
    if nf:
        vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); ls = np.empty(nf, np.int32); me.polygons.foreach_get('loop_start', ls); lt = np.diff(np.r_[ls, len(vi)]); ok = np.logical_and.reduceat(keep[vi], ls); inside = np.repeat(ok, lt); vi = vi[inside]; lt = lt[ok]; used = np.zeros(n, bool); used[vi] = True
    new.vertices.add(int(used.sum())); at = (np.cumsum(used) - 1).astype(np.int32)
    if nf and len(vi): new.loops.add(len(vi)); new.loops.foreach_set('vertex_index', at[vi]); new.polygons.add(len(lt)); new.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(lt)[:-1]].astype(np.int32))
    for q in me.attributes:
        if q.domain != 'POINT' or q.data_type not in ('FLOAT', 'FLOAT_VECTOR', 'INT') or q.name.startswith('.'): continue
        w = 3 if q.data_type == 'FLOAT_VECTOR' else 1; key = 'vector' if w == 3 else 'value'; v = np.empty(n * w, np.int32 if q.data_type == 'INT' else np.float32); q.data.foreach_get(key, v); v = v.reshape(n, w)[used].ravel(); (new.attributes.get(q.name) or new.attributes.new(q.name, q.data_type, 'POINT')).data.foreach_set(key, v)
    new.update(calc_edges=True); nf and new.shade_smooth(); [new.materials.append(m) for m in me.materials]; o.data = new; bpy.data.meshes.remove(me); return len(new.vertices)


def points(o): n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(n, 3)
def around(o, r): p = points(o); return np.hypot(p[:, 0] - MID[0], p[:, 1] - MID[1]) < r
def gone(os_): [bpy.data.objects.remove(o, do_unlink=True) for o in list(os_)]
def material(o, m): o.data.materials.clear(); o.data.materials.append(m)


R = float(OPT.get('wide', 170 if WHAT == 'needle' else 150))
if WHAT == 'needle':
    from thorns import HORNS
    MID = HORNS[-62][0]; i = int(round((float(OPT.get('second', 6.4)) - SECOND(0)) * 60)); sec = SECOND(i); o = bpy.data.objects['Silk']; put = lambda me, n, v, key='vector': me.attributes[n].data.foreach_set(key, np.ascontiguousarray(v, np.float32).ravel())

    def full(n, m):
        while n.shape[0] < m: n = packed.between(n)
        return n

    X = packed.load(SHOOT['files'][i]); q = np.load(f'{B}/shape_{i + 1:04d}.npz'); put(o.data, 'position', TEAR.points(X, sec)); put(o.data, 'smooth_n', more(full(q['n'].astype(np.float32) / 32767, NET))); [put(o.data, k, more(q[k].ravel().astype(np.float32) / 255), 'value') for k in ('wet', 'over', 'gilt', 'soak') if k in q.files]; t_ = bpy.data.objects['Loose threads of the tear']; put(t_.data, 'position', tubes(*TEAR.threads(X, sec, WATER))[0])
    [setattr(n_.outputs[0], 'default_value', sec) for m in bpy.data.materials if m.node_tree for n_ in m.node_tree.nodes if n_.name.startswith('film second')]
    gone(CN.objects); land, rock, needle = ground('Snow and rock', True), stone('Carved rock', True), stone('Needle', True, False, 2)
    for o in list(CD.objects):
        if cut(o, around(o, R)) == 0: gone([o]); continue
        if o.name.startswith('land'): material(o, land)
        elif o.name.startswith('rock'): material(o, needle if 'thorns' in o.name else rock); 'thorns' in o.name and setattr(o, 'name', 'Needle')
    cut(bpy.data.objects['Silk'], around(bpy.data.objects['Silk'], float(OPT.get('silk', 260)))); e_ = np.array(flight(sec)['pos']); d_ = np.array([MID[0], MID[1], 196.]) - e_; e_ = np.array([MID[0], MID[1], 196.]) - d_ / np.linalg.norm(d_) * float(OPT.get('near', 250)); d_ = np.array([MID[0] + 18., MID[1], 204.]) - e_; cam_ = dict(pos=tuple(e_), yaw=math.degrees(math.atan2(d_[0], d_[1])), pitch=math.degrees(math.atan2(d_[2], math.hypot(d_[0], d_[1]))), lens=30.)          # nearer than the camera of the film, from the same side
else:
    q = np.load(f'{DATA}/village_meshes.npz'); names = [k[:-2] for k in q.files if k.endswith('_v')]; V_ = np.concatenate([q[n + '_v'] for n in names]); MID = (*(np.percentile(V_[:, :2], 2, 0) + np.percentile(V_[:, :2], 98, 0)) / 2, float(np.median(V_[:, 2]))); gone(CS.objects); gone([o for c_ in (CD, CN) for o in c_.objects if o.name.startswith(('Village', 'rock'))]); land = ground('Snow', False)
    for o in [*CD.objects, *CN.objects]:
        if cut(o, around(o, R)) == 0: gone([o]); continue
        if o.name.startswith('land'): material(o, land)
        if o.name in CD.objects: CD.objects.unlink(o); CN.objects.link(o)
    gone([o for o in CX.objects if o.type == 'LIGHT' and 'silk' in o.name]); [(setattr(o.light_linking, 'receiver_collection', None), setattr(o.light_linking, 'blocker_collection', None)) for o in CX.objects if o.type == 'LIGHT']          # in the film every lamp knows what it may light; here everything stands in the last sun
    [mesh(f'Village {n}', q[n + '_v'].astype(np.float32), q[n + '_f'].astype(np.int32), houses(n, None, None), CN, wu=q[n + '_uv'][:, 0], wv=q[n + '_uv'][:, 1], tone=q[n + '_tone']) for n in names]; z = MID[2]; e_ = np.array([MID[0] - 95., MID[1] - 150., z + 62.]); d_ = np.array([MID[0], MID[1], z + 4.]) - e_; cam_ = dict(pos=tuple(e_), yaw=math.degrees(math.atan2(d_[0], d_[1])), pitch=math.degrees(math.atan2(d_[2], math.hypot(d_[0], d_[1]))), lens=30.)
r, u, f = cam_axes(cam_); co.animation_data_clear(); co.matrix_world = Matrix(((r[0], u[0], -f[0], cam_['pos'][0]), (r[1], u[1], -f[1], cam_['pos'][1]), (r[2], u[2], -f[2], cam_['pos'][2]), (0, 0, 0, 1))); cam.lens = cam_['lens']; S.render.film_transparent = False
for c_ in list(S.collection.children):
    if not c_.all_objects: S.collection.children.unlink(c_)
for m_ in bpy.data.materials:          # in the film the trees of the day ask two rows of pictures whether there is silk above them; in a file of its own the day is always there and no picture outside the file is needed
    for n_ in [n_ for n_ in m_.node_tree.nodes if n_.type == 'TEX_IMAGE' and n_.image and n_.image.source == 'SEQUENCE'] if m_.node_tree else []:
        for l_ in list(n_.outputs[0].links): to_ = l_.to_socket; m_.node_tree.links.remove(l_); to_.default_value = 1. if isinstance(to_.default_value, float) else (1.,) * len(to_.default_value)
        m_.node_tree.nodes.remove(n_)
for _ in range(4): bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
S.render.image_settings.media_type = 'IMAGE'; S.render.image_settings.file_format = 'PNG'; os.makedirs(os.path.dirname(FILE), exist_ok=True); bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=FILE, compress=True); print('[models]', WHAT, f'{os.path.getsize(FILE) / 1e6:.1f} MB,', sum(len(o.data.polygons) for o in S.objects if o.type == 'MESH'), 'faces;', ', '.join(f'{o.name} {len(o.data.vertices)}' for o in S.objects if o.type == 'MESH')[:700], flush=True)
if LOOK: S.render.filepath = os.path.abspath(LOOK); S.render.resolution_x, S.render.resolution_y = 960, 540; bpy.ops.render.render(write_still=True); print('[models] look drawn', flush=True)
