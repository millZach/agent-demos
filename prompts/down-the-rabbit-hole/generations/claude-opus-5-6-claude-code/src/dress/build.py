"""Builds assets/dress.blend.
bl build.py <sim.npy> [--static FRAME]            still version, no caches
bl build.py <sim.npy> --name billow [--frames N]  writes cache/dress/<name>_<layer>.abc first, then the blend that loads them
  --cacheonly  write the caches and stop      --step 0.004  mesh spacing
"""
import bpy, sys, os, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, garment as G, mats
from frames import Frames
from mathutils import Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
opt = lambda n, d: type(d)(argv[argv.index(n) + 1]) if n in argv else d
SIM = argv[0]; STAT = opt('--static', -1); NAME = opt('--name', 'billow'); STEP = opt('--step', 0.0046); OUT = opt('--out', C.ASSET + '/dress.blend')
fr = Frames(SIM, STEP, opt('--valid', 0), opt('--sweep', ''), opt('--first', 0)); FIRST = fr.first; NF = opt('--frames', len(fr.P) * fr.SK)


def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)


clear(); sc = bpy.context.scene; sc.render.fps = 60; sc.frame_start = 1; sc.frame_end = NF


def make(name, V, F, uv, st, mi, paint=None):
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set('co', np.asarray(V, 'f4').ravel())
    m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel().astype('i4')); m.polygons.add(len(F))
    m.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i4')); m.polygons.foreach_set('material_index', mi.astype('i4'))
    for n, d in (('metre', uv), ('st', st)): m.uv_layers.new(name=n).data.foreach_set('uv', d.astype('f4').ravel())
    if paint is not None: m.attributes.new('paint', 'FLOAT', 'POINT').data.foreach_set('value', paint.astype('f4'))
    m.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); m.update(calc_edges=True); m.validate()
    o = bpy.data.objects.new(name, m); return o


def layer_mesh(layer, f=0):
    return [fr.verts(layer, f)] + fr.topology(layer)


# ------------------------------------------------------------ caches
if STAT < 0:
    t0 = time.time()
    for layer in [x for x in opt('--layers', 'skirt,apron,petti').split(',') if x]:
        V, F, uv, st, mi = layer_mesh(layer, 0); n = len(V); pc = '%s/%s_%s.pc2' % (C.CACHE, NAME, C.FILES[layer])      # written by bake.py
        o = make('DRS_' + layer, V, F, uv, st, mi); sc.collection.objects.link(o)
        md = o.modifiers.new('pc', 'MESH_CACHE'); md.cache_format = 'PC2'; md.filepath = pc; md.frame_start = 1; md.forward_axis = 'POS_Y'; md.up_axis = 'POS_Z'; md.interpolation = 'LINEAR'
        for x in bpy.context.selected_objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o
        tmp = '%s/%s_%s.tmp.abc' % (C.CACHE, NAME, layer)
        bpy.ops.wm.alembic_export(filepath=tmp, start=1, end=NF, selected=True, uvs=False, normals=False, face_sets=False, flatten=True, packuv=False, export_hair=False, export_particles=False, evaluation_mode='RENDER')
        os.replace(tmp, '%s/%s_%s.abc' % (C.CACHE, NAME, C.FILES[layer])); os.remove(pc); bpy.data.objects.remove(o)
        print('CACHE', layer, n, 'verts', '%.0fs' % (time.time() - t0), flush=True)
    if '--cacheonly' in argv: print('BUILD DONE caches'); sys.exit()
    clear()

# ------------------------------------------------------------ the blend
col = bpy.data.collections.new('DRS_alice'); sc.collection.children.link(col)
eye = bpy.data.objects.new('DRS_eye', None); eye.empty_display_size = .05; col.objects.link(eye)
MT = mats.build()
summary = []


def add(o, ms):
    col.objects.link(o); o.parent = eye
    for m in ms: o.data.materials.append(MT[m])
    lo = np.array(o.bound_box).min(0); hi = np.array(o.bound_box).max(0)
    summary.append(dict(name=o.name, w=round(float(hi[0] - lo[0]), 3), d=round(float(hi[1] - lo[1]), 3), h=round(float(hi[2] - lo[2]), 3), tris=len(o.data.polygons) * 2, kind='costume', moving=[], note=''))
    return o


def part(name, d, ms): return add(make(name, d['V'], d['F'], d['uv'], d['st'], d['mi'], d['paint']), ms)


F0 = max(STAT, 0)
for layer, ms in (('skirt', ['blue_skirt']), ('apron', ['white_apron', 'white_frill']), ('petti', ['white_petti'])):
    o = add(make('DRS_' + layer, *layer_mesh(layer, F0)), ms)
    if STAT < 0:
        fp = '%s/%s_%s.abc' % (C.CACHE, NAME, C.FILES[layer]); bpy.ops.cachefile.open(filepath=fp); cf = bpy.data.cache_files[-1] if len(bpy.data.cache_files) == 1 else [c for c in bpy.data.cache_files if layer in c.filepath][0]
        cf.name = 'DRS_%s' % layer; md = o.modifiers.new('cache', 'MESH_SEQUENCE_CACHE'); md.cache_file = cf; md.read_data = {'VERT'}; md.use_vertex_interpolation = True
        bpy.context.view_layer.update(); pths = [x.path for x in cf.object_paths]; md.object_path = pths[-1] if pths else '/DRS_%s/DRS_%s' % (layer, layer); print('path', layer, pths)
        summary[-1]['note'] = 'moves: Mesh Sequence Cache %s, %d frames at 60 fps' % (fp, NF)
part('DRS_bodice', G.bodice(), ['blue_plain', 'white_plain', 'button'])
part('DRS_bib', G.bib(), ['white_plain', 'white_frill', 'white_band', 'button'])
for s in 'LR':
    part('DRS_sleeve_' + s, G.sleeve(s), ['blue_plain', 'blue_plain', 'button'])
    legs = [part('DRS_stocking_shin_' + s, G.shin(), ['stocking']), part('DRS_boot_' + s, G.boot(s), ['boot', 'sole', 'lace', 'eyelet', 'lining', 'toecap'])]
    for o, k in zip(legs, (1, 1)):
        o.rotation_mode = 'QUATERNION'; pq = None
        for f in (range(1, NF + 1, 2) if STAT < 0 else [1]):
            Mx = Matrix(C.leg_frames(s, (FIRST + (F0 if STAT >= 0 else f - 1)) / 60.)[k].tolist()); q = Mx.to_quaternion()
            if pq and q.dot(pq) < 0: q.negate()
            pq = q.copy(); o.location = Mx.to_translation(); o.rotation_quaternion = q
            if STAT < 0: o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        
for x in summary:
    if 'boot' in x['name'] or 'stocking' in x['name']: x['note'] = 'moves: keyframed object, drifts with the leg'
json.dump(summary, open(OUT.replace('.blend', '.parts.json'), 'w'), indent=1)      # times.py adds the caches and writes assets/dress.json
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.blend', '.tmp.blend'), copy=True, compress=False)
os.replace(OUT.replace('.blend', '.tmp.blend'), OUT)
print('BUILD DONE', OUT, sum(x['tris'] for x in summary), 'tris')
