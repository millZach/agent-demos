"""bl lightsat.py <film or section.blend> <first> <last> : every light and glowing surface that changes between these frames: energy, place, hidden or not"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; A, B = int(a[1]), int(a[2]); T = {}
L = [o for o in sc.objects if o.type == 'LIGHT']; print('LIGHTS', len(L))
for f in range(A, B + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for o in L:
        e = o.evaluated_get(dg); p = e.matrix_world.translation; T.setdefault(o.name, []).append((e.data.energy * (0 if (o.hide_render) else 1), *p, *e.data.color, e.data.shadow_soft_size if hasattr(e.data, 'shadow_soft_size') else 0))
cam = sc.camera; C = []
for f in range(A, B + 1): sc.frame_set(f); C.append(tuple(cam.matrix_world.translation))
C = np.array(C); print('CAMERA', [tuple(round(x, 3) for x in c) for c in C])
R = []
for n, v in T.items():
    v = np.array(v); en = v[:, 0]; d = np.linalg.norm(v[:, 1:4] - C, axis=1); s = en / np.maximum(d, .2) ** 2; j = np.abs(np.diff(s)).max(); R.append((j, n, en, d, s))
R.sort(key=lambda r: -r[0])
for j, n, en, d, s in R[:16]: print('LIGHT', n, 'energy', [round(float(x), 2) for x in en], 'distance', [round(float(x), 2) for x in d], 'energy / distance squared', [round(float(x), 2) for x in s])
E = []
for m in bpy.data.materials:
    for tree in [m.node_tree] if m.node_tree else []:
        ad = tree.animation_data
        if ad and ad.action:
            from bpy_extras import anim_utils
            fcs = []
            for la in ad.action.layers:
                for st in la.strips:
                    for cb in st.channelbags: fcs += list(cb.fcurves)
            for fc in fcs:
                v = [fc.evaluate(f) for f in range(A, B + 1)]
                if max(v) - min(v) > 1e-4: E.append((m.name, fc.data_path[-50:], [round(x, 3) for x in v]))
for e in E[:20]: print('SURFACE', e)
