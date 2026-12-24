"""parts.py -- skeleton | moon | islands <k> <n> : one part of the geometry -> tmp/env/geo/<part>.blend (processor only)"""
import bpy, sys, os, time
sys.path.insert(0, '/root/work/anime/env')
import geo
A = sys.argv[sys.argv.index('--') + 1:]; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); c = bpy.context.scene.collection
P = lambda n: bpy.data.materials.new('P_' + n)
if A[0] == 'skeleton': o = geo.skeleton(P('bone'), P('horn'), P('moss'), c); n = 'skeleton'
elif A[0] == 'moon': e, o = geo.moon(P('moon'), c); o = o + [e]; n = 'moon'
else: o = geo.islands((P('rock'), P('grass'), P('trunk')), c, int(A[1]), int(A[2])); n = f'islands{int(A[1]):02d}'
D = '/root/work/anime/tmp/env/geo'; os.makedirs(D, exist_ok=True); bpy.data.libraries.write(f'{D}/{n}.tmp', set(o)); os.replace(f'{D}/{n}.tmp', f'{D}/{n}.blend')
print('PART', n, len(o), sum(len(x.data.vertices) for x in o if x.type == 'MESH'), f'{time.time() - t:.0f}s')
