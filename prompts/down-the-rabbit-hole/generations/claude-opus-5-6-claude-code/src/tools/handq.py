import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector, Quaternion
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; rig = bpy.data.objects['HND_rig']; B = rig.pose.bones
def cur(act):
    o = {}
    for l in act.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves: o[(fc.data_path, fc.array_index)] = fc
    return o
T, R = cur(bpy.data.actions['HND_take_jar']), cur(bpy.data.actions['HND_rest'])
q = lambda C, b, f: Quaternion([C[(f'pose.bones["{b}"].rotation_quaternion', i)].evaluate(f) for i in range(4)])
fmt = lambda x: '(%.3f %.3f %.3f %.3f)' % tuple(x)
for f in (270, 290, 296, 305, 330): print('take', f, 'Hand', fmt(q(T, 'Hand.R', f)), 'thumb1', fmt(q(T, 'Thumb_1.R', f)), 'lo', fmt(q(T, 'Forearm_lo.R', f)))
for f in (1, 180): print('rest', f, 'Hand', fmt(q(R, 'Hand.R', f)), 'thumb1', fmt(q(R, 'Thumb_1.R', f)), 'lo', fmt(q(R, 'Forearm_lo.R', f)))
ang = lambda u, v: math.degrees(math.acos(max(-1, min(1, u.dot(v)))))
sc.frame_set(674); ad = rig.animation_data
for t in ad.nla_tracks: t.mute = True
def show(tag):
    bpy.context.view_layer.update(); fo = (B['Hand.R'].head - B['Forearm_up.R'].head).normalized(); w = B['Hand.R'].head; p = (B['Middle_1.R'].tail - w).normalized(); M = rig.matrix_world; cam = sc.camera.matrix_world.inverted(); print(tag, 'wrist %.0f' % ang(fo, p), 'mid dir cam', [round(x, 2) for x in ((cam.to_3x3() @ M.to_3x3()) @ p)], 'forearm dir cam', [round(x, 2) for x in ((cam.to_3x3() @ M.to_3x3()) @ fo)])
for b in B:
    if (f'pose.bones["{b.name}"].rotation_quaternion', 0) in T: b.rotation_quaternion = q(T, b.name, 296)
    for i in range(3):
        k = (f'pose.bones["{b.name}"].location', i)
        if k in T: b.location[i] = T[k].evaluate(296)
show('clip 296')
B['Hand.R'].rotation_quaternion = (1, 0, 0, 0); show('straight')
B['Hand.R'].rotation_quaternion = q(R, 'Hand.R', 1); show('rest hand')
for u in (.3, .5, .7, .85): B['Hand.R'].rotation_quaternion = q(T, 'Hand.R', 296).slerp(Quaternion((1, 0, 0, 0)), u); show(f'towards straight {u}')
print('mode', B['Hand.R'].rotation_mode, 'constraints', [(b.name, [c.type for c in b.constraints]) for b in B if len(b.constraints)][:6], 'drivers', len(ad.drivers))
sys.stdout.flush(); os._exit(0)
