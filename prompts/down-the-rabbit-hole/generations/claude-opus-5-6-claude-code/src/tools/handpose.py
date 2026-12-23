"""handpose.py <blend> <first> <last> <step>: right hand in the jar clip. wrist bend, angle between thumb and index finger, thumb tip seen from the forearm"""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; rig = bpy.data.objects['HND_rig']; B = rig.pose.bones
print('BONES', [b.name for b in B if b.name.endswith('.R')])
for tr in rig.animation_data.nla_tracks:
    for s in tr.strips: print('STRIP', s.name, s.frame_start, s.frame_end, s.extrapolation, s.blend_type)
act = bpy.data.actions['HND_take_jar']; n = {}
for l in act.layers:
    for st in l.strips:
        for cb in st.channelbags:
            for fc in cb.fcurves:
                if '.R"' in fc.data_path: n.setdefault(fc.data_path, []).append((fc.array_index, len(fc.keyframe_points)))
print('KEYS', {k.split('"')[1] + k.split('"]')[1]: v[0][1] for k, v in list(n.items())[:40]})
f0, f1, st = map(int, a[1:4])
for f in range(f0, f1 + 1, st):
    sc.frame_set(f); d = lambda b: (B[b].tail - B[b].head).normalized(); ang = lambda u, v: math.degrees(math.acos(max(-1, min(1, u.dot(v)))))
    fo = (B['Hand.R'].head - B['Forearm_up.R'].head).normalized(); tn = [b.name for b in B if b.name.startswith('Thumb') and b.name.endswith('.R')]; ix = [b.name for b in B if b.name.startswith('Index') and b.name.endswith('.R')]; mid = [b.name for b in B if b.name.startswith('Middle') and b.name.endswith('.R')]
    tip = B[tn[-1]].tail; w = B['Hand.R'].head; al = (tip - w).dot(fo); off = ((tip - w) - fo * al).length
    palm = (B[mid[0] if len(mid) else ix[0]].tail - w).normalized()
    print(f, 'wrist %.0f' % ang(fo, palm), 'thumb-index %.0f' % ang(d(tn[-2]), d(ix[1])), 'thumb-forearm %.0f' % ang(d(tn[-1]), fo), 'thumb tip along arm %.1f cm, beside it %.1f cm' % (al * 100, off * 100), 'curl index %.0f middle %.0f' % (ang(d(ix[1]), d(ix[-1])), ang(d(mid[1]), d(mid[-1]))))
sys.stdout.flush(); os._exit(0)
