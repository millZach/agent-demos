"""Do the arm bones in assets/hands.blend (or the given file) move exactly as in the frozen reference?  bl armcheck.py [file]"""
import bpy, sys, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=argv[0] if argv else '/root/work/alice/assets/hands.blend'); D = np.load('/root/work/alice/cache/hands/arms_ref.npz'); rig = bpy.data.objects['HND_rig']; MX = np.diag([-1., 1, 1, 1])
for c in ('reach_up', 'take_jar', 'drift', 'brace', 'rest'):
    if 'HND_' + c not in bpy.data.actions: continue
    rig.animation_data.action = bpy.data.actions['HND_' + c]; e = [0, 0, 0]; n = len(D[c + 'R'])
    for f in range(1, n + 1, 7):
        bpy.context.scene.frame_set(f)
        for s in 'RL':
            for j, b in enumerate(('UpperArm', 'Forearm_up', 'Forearm_lo', 'Hand')):
                m = np.array(rig.pose.bones[b + '.' + s].matrix); m = MX @ m @ MX if s == 'L' else m; d = m - D[c + s][f - 1][j]; e[0 if j < 3 else 1] = max(e[0 if j < 3 else 1], np.abs(d[:3, 3]).max() * 1e3); e[2] = max(e[2], np.degrees(np.abs(d[:3, :3]).max()) if j < 3 else 0)
    print('ARMS', c, 'arm bones off by %.3f mm %.3f deg, wrist point %.3f mm' % (e[0], e[2], e[1]))
