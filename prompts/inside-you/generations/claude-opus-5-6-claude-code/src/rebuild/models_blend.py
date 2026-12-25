"""Makes the Blender files of the finished parts, small enough for a repository (under 100 MB each).
   blender -b [neuron/neuron.blend] -P models_blend.py -- <neuron | spine | membrane | branch> <out.blend> [second of the film] [largest number of triangles]
   Run in /root/work/insideyou with the parts built (rebuild/setup.sh). The scenes are those of the film, at one moment."""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; name, out = a[0], a[1]; t = float(a[2]) if len(a) > 2 else 0; most = int(float(a[3])) if len(a) > 3 else 1500000
def thinner(o, n):
    k = len(o.data.polygons)
    if k <= n: return
    m = o.modifiers.new('fewer', 'DECIMATE'); m.ratio = n / k; d = bpy.context.evaluated_depsgraph_get(); q = bpy.data.meshes.new_from_object(o.evaluated_get(d)); o.modifiers.clear(); old = o.data; o.data = q; bpy.data.meshes.remove(old) if old.users == 0 else None
    print('THINNER', o.name, k, '->', len(q.polygons), flush=True)
if name == 'neuron':                                                          # neuron/thin.npz: surface2.npz with fewer triangles (thin_neuron.py), so that this also runs with little memory
    import numpy as np; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
    with bpy.data.libraries.load(os.path.abspath('neuron/neuron.blend'), link=False) as (src, dst): dst.objects = [o for o in src.objects if not o.startswith(('neighbour', 'fluid', 'neuron'))]; dst.materials = list(src.materials); dst.worlds = list(src.worlds)
    [S.collection.objects.link(o) for o in dst.objects if o and o.name not in S.collection.objects]; S.world = bpy.data.worlds[0] if bpy.data.worlds else None; S.camera = next((o for o in dst.objects if o.type == 'CAMERA'), None)
    d = np.load('neuron/thin.npz'); v, f = d['v'], d['f']; m = bpy.data.meshes.new('neuron'); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype='i4')); m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    print('MATERIALS', [x.name for x in bpy.data.materials]); m.materials.append(next(x for x in bpy.data.materials if x.name.startswith(('neuron', 'cell')))); o = bpy.data.objects.new('neuron', m); S.collection.objects.link(o)
    sys.path.insert(0, 'lead'); import look; look.camera((-500, -1080, 330), (0, 0, 190), 32, 5.6)
else:
    sys.path.insert(0, 'film'); sys.path.insert(0, 'lead'); import importlib, stage, numpy as np, json; load = np.load
    def lenient(p, *a, **k):                                                  # single pieces of the background that were not kept: an empty shape instead
        if os.path.exists(str(p)): return load(p, *a, **k)
        print('LEFT OUT', p, flush=True)
        if str(p).endswith('.npy'): return np.zeros((1, 8), 'f4')
        return dict(v=np.zeros((3, 3), 'f4'), t=np.array([[0, 1, 2]]), n=np.tile(np.array([0, 0, 1.], 'f4'), (3, 1)), x=np.zeros((1, 8), 'f4'))
    np.load = lenient; stage.start(); sc = importlib.import_module('scene_' + name); 
    if name == 'branch':
        sc.lipids = lambda *a, **k: None; setv = sc.setv
        def known(k, *a):
            if k in bpy.data.node_groups: setv(k, *a)
        sc.setv = known
    sc.build(stage); print('BUILT', flush=True)
    try: sc.at(stage, t)
    except KeyError as e: print('at() ended early:', e, flush=True)
    stage.light(t)
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name == 'micrograph']      # the flat grey picture of the film's slice, made from the model itself
    used = {n.inputs['Object'].default_value for g in bpy.data.node_groups for n in g.nodes if n.type == 'OBJECT_INFO' and n.inputs['Object'].default_value}
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.hide_render and o not in used: bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.modifiers]: thinner(o, most)
bpy.data.orphans_purge(do_recursive=True); print('OBJECTS', len(bpy.data.objects), 'TRIANGLES', sum(len(m.polygons) for m in bpy.data.meshes))
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True); print('SAVED', out, round(os.path.getsize(out) / 1e6, 1), 'MB')
