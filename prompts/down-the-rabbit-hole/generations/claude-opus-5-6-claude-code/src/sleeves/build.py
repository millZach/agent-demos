"""Finished sleeves: bl build.py cache <action> <action>   writes cache/sleeves/SLV_<action>_<R|L>.abc
                     bl build.py blend                     writes assets/sleeves.blend and sleeves.json from every cache there is"""
import bpy, sys, os, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, mats
C = '/root/work/alice/cache/sleeves/'; ROOT = '/root/work/alice/'; ACTS = ['reach_up', 'rest', 'take_jar', 'drift', 'brace']; argv = sys.argv[sys.argv.index('--') + 1:]; t0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; sc.render.fps = 60; sc.render.fps_base = 1; sc.frame_start = 1
if argv[0] == 'cache':
    for act in argv[1:]:
        for side in 'RL':
            g = geo.Sleeve(act, side); n = g.N + (1 if g.m['loop'] else 0); name = 'SLV_%s_%s' % (act, side); pc = C + name + '.pc2'; sc.frame_end = n
            with open(pc, 'wb') as fh:
                fh.write(b'POINTCACHE2\0'); np.array([1, g.nv], '<i4').tofile(fh); np.array([0, 1], '<f4').tofile(fh); np.array([n], '<i4').tofile(fh)
                for f in range(1, n + 1): v = g.verts(1 if f > g.N else f).astype('<f4'); assert np.isfinite(v).all(); v.tofile(fh)
            o = mats.mesh(name, g.verts(1), g.F, g.uv, g.st, g.mi, []); sc.collection.objects.link(o); md = o.modifiers.new('pc', 'MESH_CACHE'); md.cache_format = 'PC2'; md.filepath = pc; md.frame_start = 1; md.forward_axis = 'POS_Y'; md.up_axis = 'POS_Z'; md.interpolation = 'LINEAR'
            for x in bpy.context.selected_objects: x.select_set(False)
            o.select_set(True); bpy.context.view_layer.objects.active = o; tmp = C + name + '.tmp.abc'
            bpy.ops.wm.alembic_export(filepath=tmp, start=1, end=n, selected=True, uvs=False, normals=False, face_sets=False, flatten=True, packuv=False, export_hair=False, export_particles=False, evaluation_mode='RENDER')
            os.replace(tmp, C + name + '.abc'); os.remove(pc); bpy.data.objects.remove(o); np.savez(C + name + '_mesh.npz', V=g.verts(1), F=g.F, uv=g.uv, st=g.st, mi=g.mi, N=n, loop=g.m['loop']); print('CACHE', name, g.nv, 'verts', n, 'frames', '%.0f s' % (time.time() - t0), flush=True)
else:
    col = bpy.data.collections.new('SLV_alice'); sc.collection.children.link(col); eye = bpy.data.objects.new('SLV_eye', None); eye.empty_display_size = .03; col.objects.link(eye); MT = mats.build(); js = []
    for act in ACTS:
        for side in 'RL':
            name = 'SLV_%s_%s' % (act, side); p = C + name + '.abc'
            if not os.path.exists(p): continue
            d = np.load(C + name + '_mesh.npz'); o = mats.mesh(name, d['V'], d['F'], d['uv'], d['st'], d['mi'], MT); col.objects.link(o); o.parent = eye
            old = set(bpy.data.cache_files); bpy.ops.cachefile.open(filepath=p); cf = (set(bpy.data.cache_files) - old).pop(); cf.name = name; md = o.modifiers.new('cache', 'MESH_SEQUENCE_CACHE'); md.cache_file = cf; md.read_data = {'VERT'}; md.use_vertex_interpolation = True
            sc.frame_set(1); bpy.context.view_layer.update(); pths = [x.path for x in cf.object_paths]; md.object_path = pths[-1] if pths else '/%s/%s' % (name, name)
            sc.frame_set(int(d['N']) // 2); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; x = np.empty(3 * len(e.vertices), 'f4'); e.vertices.foreach_get('co', x); x = x.reshape(-1, 3); mv = np.linalg.norm(x - d['V'], axis=1).max(); lo, hi = x.min(0), x.max(0); print(name, 'path', md.object_path, 'moves up to %.0f mm' % (mv * 1000)); assert mv > .001
            js.append(dict(name=name, kind='costume', w=round(float(hi[0] - lo[0]), 3), d=round(float(hi[1] - lo[1]), 3), h=round(float(hi[2] - lo[2]), 3), tris=2 * len(d['F']), moving=[dict(object=name, axis='-', note='Mesh Sequence Cache %s, frames 1 to %d at 60 fps%s' % (p, d['N'], ', loops (last frame = first frame)' if d['loop'] else ''))], note='goes with action HND_%s; frame 1 of the cache = frame 1 of the action' % act))
    sc.frame_set(1); sc.frame_end = 420; tmp = ROOT + 'assets/sleeves.tmp.blend'; bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True); os.replace(tmp, ROOT + 'assets/sleeves.blend')
    js.append(dict(name='SLV_alice', kind='note', w=0, d=0, h=0, tris=0, moving=[], rerun='bash /root/work/alice/src/sleeves/make.sh            (all actions found in hands.blend)   or   make.sh "rest take_jar"   for some of them',
                   note='Parent SLV_eye like HND_eye, use one pair (R, L) at a time and hide HND_sleeve_R/_L. To start a clip at film frame F set the frame_offset of the cache file (bpy.data.cache_files["SLV_<action>_R"]) to F - 1, scene at 60 fps, or key override_frame/frame for loops: 361 at the end of a round, then 1.02 at 0.02 frame later (Blender merges keys less than 0.01 frame apart, and the sleeve then stands still). Blue brightness: node group SLV_blue_gain, node gain.'))
    json.dump(js, open(ROOT + 'assets/sleeves.json.tmp', 'w'), indent=1); os.replace(ROOT + 'assets/sleeves.json.tmp', ROOT + 'assets/sleeves.json'); print('SAVED sleeves.blend', [j['name'] for j in js])
