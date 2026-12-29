"""Re-imports final/gecko.glb into an empty scene and measures what the game would get."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, struct; import numpy as np
G = '/path/to/gecko/final/gecko.glb'; b = open(G, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); acc = J['accessors']
pr = [p for m in J['meshes'] for p in m['primitives']]; print('FILE %.2f MB' % (len(b) / 1e6), 'nodes', len(J['nodes']), 'meshes', len(J['meshes']), 'primitives', len(pr), 'materials', len(J['materials']), 'TRIS', sum(acc[p['indices']]['count'] // 3 for p in pr), 'GPU verts', sum(acc[p['attributes']['POSITION']]['count'] for p in pr), 'joints', [len(s['joints']) for s in J['skins']])
print('attributes', sorted(pr[0]['attributes'])); a0 = J['animations'][0]; t = [acc[s['input']] for s in a0['samplers']]; print('anims', [(a['name'], len(a['channels'])) for a in J['animations']], 'length %.4f s' % max(x['max'][0] for x in t), 'images', [(i.get('mimeType'), round(J['bufferViews'][i['bufferView']]['byteLength'] / 1e6, 2)) for i in J['images']])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=G); sc = bpy.context.scene; ob = next(o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) > 500); rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
def verts(f):
    sc.frame_set(int(f), subframe=f - int(f)); dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh(); v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]; e.to_mesh_clear(); return v
f0, f1 = rig.animation_data.action.frame_range if rig.animation_data and rig.animation_data.action else (0, 24); print('imported range', f0, f1); V = np.array([verts(f0 + i) for i in range(int(round(f1 - f0)) + 1)])
print('LOOP closure: max vertex gap first/last %.6f m' % np.abs(V[0] - V[-1]).max()); step = np.linalg.norm(np.diff(V, axis=0), axis=2).max(1); print('largest per-frame vertex move', step.round(3).tolist())
print('bounds rest', V[0].min(0).round(3), V[0].max(0).round(3), 'lowest point per frame (mm)', (V[..., 2].min(1) * 1000).round(1).tolist())
gi = {g.name: g.index for g in ob.vertex_groups}; w = {n: np.array([next((g.weight for g in v.groups if g.group == gi[n]), 0) for v in ob.data.vertices]) for n in ('fingers.L', 'fingers.R', 'toes.L', 'toes.R', 'belly', 'tail_3')}
SP = 2 * .070 / (.64 * 24 / 30)
for n, td in (('toes.L', 0), ('fingers.L', .34), ('toes.R', .5), ('fingers.R', .84)):
    s = (w[n] > .95); q = V[:, s]; low = q[0, :, 2] < np.inf; fr = [i for i in range(24) if .06 < ((i / 24 - td) % 1) < .64 * .97 and ((((i + 1) / 24 - td) % 1) < .64 * .97) and ((i + 1) / 24 - td) % 1 > .06]
    vy = np.array([(q[i + 1, :, 1] - q[i, :, 1]).mean() * 30 for i in fr]); vx = np.array([(q[i + 1, :, 0] - q[i, :, 0]).mean() * 30 for i in fr]); z = np.array([q[i, :, 2].min() for i in fr]) * 1000; zs = np.array([q[i, :, 2].min() for i in range(24)]) * 1000
    print('%-10s planted frames %d  ground speed %.3f..%.3f (want %.3f)  sideways %.3f  pad height mm %.1f..%.1f  swing lift %.1f' % (n, len(fr), vy.min(), vy.max(), SP, np.abs(vx).max(), z.min(), z.max(), zs.max()))
print('belly clearance mm %.1f  tail clearance mm %.1f' % (V[:, w['belly'] > .3, 2].min() * 1000, V[:, w['tail_3'] > .5, 2].min() * 1000))
