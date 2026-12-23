"""Reads the arm motion of one action out of assets/hands.blend (never writes to it).   bl extract.py <action>
cache/sleeves/m_<action>.npz: per side bone matrices [frames, 4, 4, 4] in eye space (left side mirrored into right-hand terms), and where the skin of the real
hand and wrist sits in the frame of the lower forearm bone: rad[station, angle] = largest radius over the clip."""
import bpy, sys, os, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; act = argv[0]; C = '/root/work/alice/cache/sleeves/'; os.makedirs(C, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath='/root/work/alice/assets/hands.blend'); sc = bpy.context.scene
rig = bpy.data.objects['HND_rig']; a = bpy.data.actions['HND_' + act]
rig.animation_data_create(); rig.animation_data.action = a
if a.slots and rig.animation_data.action_slot is None: rig.animation_data.action_slot = a.slots[0]
f0, f1 = map(int, a.frame_range); BN = ['UpperArm', 'Forearm_up', 'Forearm_lo', 'Hand']; D = {'f0': f0, 'f1': f1}
for o in bpy.data.objects:
    if 'sleeve' in o.name:
        for m in o.modifiers: m.show_viewport = False
MX = np.diag([-1., 1, 1, 1]); M = {s: [] for s in 'RL'}; NA = 48
ST = np.arange(-.030, .1901, .005); rad = {s: np.zeros((len(ST), NA)) for s in 'RL'}; ends = {s: [] for s in 'RL'}
for f in range(f0, f1 + 1):
    sc.frame_set(f)
    for s in 'RL':
        m = np.array([np.array(rig.matrix_world @ rig.pose.bones['%s.%s' % (b, s)].matrix) for b in BN])
        if s == 'L': m = MX @ m @ MX
        M[s].append(m)
        if (f - f0) % 20 == 0:
            o = bpy.data.objects['HND_hand_' + s].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = o.data; v = np.empty(3 * len(me.vertices), 'f4'); me.vertices.foreach_get('co', v)
            v = v.reshape(-1, 3).astype(float); mw = np.array(o.matrix_world); v = v @ mw[:3, :3].T + mw[:3, 3]
            if s == 'L': v = v * [-1, 1, 1]
            r0 = np.empty(3 * len(v), 'f4'); bpy.data.objects['HND_hand_' + s].data.vertices.foreach_get('co', r0); v = v[r0.reshape(-1, 3)[:, 1] + .36 > -.006]      # only the skin above the wrist crease, no thumb that passes by
            lo = m[2].copy(); lo[:3, 3] = m[3][:3, 3]; q = (v - lo[:3, 3]) @ lo[:3, :3]                     # wrist crease = 0, +Y to the fingers
            st = np.round((-q[:, 1] - ST[0]) / .005).astype(int); ok = (st >= 0) & (st < len(ST)); th = np.floor((np.arctan2(q[:, 0], q[:, 2]) / (2 * np.pi) % 1) * NA).astype(int) % NA
            np.maximum.at(rad[s], (st[ok], th[ok]), np.hypot(q[ok, 0], q[ok, 2])); ends[s].append((-q[:, 1]).max())
for s in 'RL':
    D['M' + s] = np.array(M[s]); D['rad' + s] = rad[s]; m = D['M' + s]
    print(s, 'S', m[0, 0, :3, 3].round(3), 'E', m[0, 1, :3, 3].round(3), 'W', m[0, 3, :3, 3].round(3), 'skin reaches up the arm', np.round(max(ends[s]), 3))
    e = np.degrees(np.arccos(np.clip((m[:, 0, :3, 1] * m[:, 1, :3, 1]).sum(1), -1, 1))); w = np.degrees(np.arccos(np.clip((m[:, 2, :3, 1] * m[:, 3, :3, 1]).sum(1), -1, 1)))
    print('  elbow bend %.0f..%.0f  wrist bend %.0f..%.0f' % (e.min(), e.max(), w.min(), w.max()))
    for i in range(0, len(ST), 2): print('  %+.3f' % ST[i], (rad[s][i][::4] * 1000).round(1))
D['ST'] = ST; np.savez(C + 'm_%s.npz' % act, **D); print('EXTRACT', act, f0, f1)
