import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
with bpy.data.libraries.load('/root/work/alice/assets/joinery.blend') as (s, d): d.objects = [n for n in s.objects if n in ('JNR_pan_shelf_b', 'JNR_pan_cupboard_b', 'JNR_pan_cupboard_b__door_r')]
for o in d.objects:
    M = np.array(o.matrix_world); lev = {}
    for p in o.data.polygons:
        n = p.normal
        if abs(n.z) > .97 and p.area > .0004:
            v = np.array([o.data.vertices[i].co[:] for i in p.vertices]); z = round(float(v[:, 2].mean()), 3); k = (z, 'up' if n.z > 0 else 'dn'); L = lev.setdefault(k, [0, 9, -9, 9, -9]); L[0] += p.area; L[1] = min(L[1], v[:, 0].min()); L[2] = max(L[2], v[:, 0].max()); L[3] = min(L[3], v[:, 1].min()); L[4] = max(L[4], v[:, 1].max())
    print(o.name)
    for k in sorted(lev):
        if lev[k][0] > .02: print('   z', k, 'area %.3f x %.3f..%.3f y %.3f..%.3f' % tuple(lev[k]))
import json; m = json.load(open('/root/work/alice/assets/joinery.json')) if os.path.exists('/root/work/alice/assets/joinery.json') else {}
for k in ('JNR_pan_shelf_b', 'JNR_pan_cupboard_b'): print(k, m.get(k))
sys.stdout.flush(); os._exit(0)
