"""bl seam.py <float blend> <drop blend> : is float frame 271 really drop frame 1? Also the counts and what the caches deliver."""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; R = {}
for w, p, fs in (('float', a[0], (270, 271, 272)), ('drop', a[1], (1, 2))):
    bpy.ops.wm.open_mainfile(filepath=p)
    for f in fs:
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for o in bpy.data.objects:
            if o.type != 'MESH': continue
            e = o.evaluated_get(dg); m = e.data; v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v); M = np.array(e.matrix_world); R[w, f, o.name] = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
for n in sorted({k[2] for k in R}):
    d = lambda x, y: 1000 * np.linalg.norm(R[x + (n,)] - R[y + (n,)], axis=1).max(); print('SEAM %-20s cut %.4f mm | step before %.2f mm, step after in float %.2f, in drop %.2f' % (n, d(('float', 271), ('drop', 1)), d(('float', 270), ('float', 271)), d(('float', 271), ('float', 272)), d(('drop', 1), ('drop', 2))))
