"""bl same.py -- <a.blend> <b.blend> : what is different between two builds: objects that are only in one, moved, or keyed differently"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
def read(p):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(p)); d = {}
    for o in bpy.data.objects:
        if o.library: continue
        k = [0.0, 0.0]; ad = o.animation_data
        if ad and ad.action:
            for la in ad.action.layers:
                for st in la.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            n = len(fc.keyframe_points); co = np.empty(2 * n, np.float32); fc.keyframe_points.foreach_get('co', co); k[0] += n; k[1] += float(np.abs(co[1::2]).sum())
        d[o.name] = (tuple(round(x, 4) for r in o.matrix_world for x in r), int(k[0]), round(k[1], 1), o.data.name.split('.')[0] if o.data else '')
    return d
A = read(a[0]); B = read(a[1]); oa, ob = sorted(set(A) - set(B)), sorted(set(B) - set(A)); print('DIFF counts', len(A), len(B)); print('DIFF only in the first', len(oa), oa[:20]); print('DIFF only in the second', len(ob), ob[:20])
mv = [n for n in A if n in B and max(abs(x - y) for x, y in zip(A[n][0], B[n][0])) > 2e-3]; ky = [n for n in A if n in B and A[n][1:3] != B[n][1:3] and abs(A[n][2] - B[n][2]) > 1e-3 * abs(A[n][2]) + .5]
print('DIFF moved', len(mv), mv[:30]); print('DIFF keyed differently', len(ky), ky[:20])
