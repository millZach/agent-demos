"""armpath.py <blend> <first> <last> <step>: right arm after she lets go of the jar. wrist, elbow and nearest piece of sleeve in the picture's frame (x right, y up, z towards us, cm) and in the cupboard's frame"""
import bpy, sys, os, numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; cam = sc.camera; rig = bpy.data.objects['HND_rig']
cup = [o for o in sc.objects if o.instance_collection and o.instance_collection.name.startswith('JNR_pan_cupboard_b')]
print('cupboards', [(o.name, tuple(round(x, 2) for x in o.location)) for o in cup]); f0, f1, st = map(int, a[1:4]); sc.frame_set(f0)
cup = min(cup, key=lambda o: (o.matrix_world.translation - cam.matrix_world.translation).length); L = cup.matrix_world.inverted()
S = [o for o in sc.objects if o.name.startswith(('SLV_take_jar_R', 'SLV_take_jar_L', 'HND_hand')) and o.type == 'MESH']; print([o.name for o in S])
for f in range(f0, f1 + 1, st):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); C = cam.matrix_world.inverted(); B = rig.pose.bones; r = [f'{f}']
    w, e = rig.matrix_world @ B['Hand.R'].head, rig.matrix_world @ B['Forearm_up.R'].head
    fm = lambda v: '(%5.1f %5.1f %5.1f)' % tuple(100 * x for x in v)
    r.append('wrist cam ' + fm(C @ w) + ' elbow cam ' + fm(C @ e) + ' | wrist cup ' + fm(L @ w) + ' elbow cup ' + fm(L @ e) + ' eye cup ' + fm(L @ cam.matrix_world.translation))
    for o in S:
        ev = o.evaluated_get(dg)
        if ev.hide_render: continue
        me = ev.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); M = np.array(C @ ev.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear(); d = np.linalg.norm(v, axis=1); i = d.argmin()
        vis = (v[:, 2] < -.02) & (np.abs(v[:, 0] / v[:, 2]) < .667) & (np.abs(v[:, 1] / v[:, 2]) < .375); r.append('%s near %.1f at %s in picture %d %%' % (o.name[4:], 100 * d[i], fm(v[i]), round(100 * vis.mean())))
    print(' '.join(r), flush=True)
sys.stdout.flush(); os._exit(0)
