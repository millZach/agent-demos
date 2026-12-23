"""Gives an already built film or section file the soft lights of timeline.py (SOFT, SHAFT). build.py writes them itself from now on.
blender -b -P src/film/soften.py -- <in.blend> <out.blend>        or, for the haze table:  python soften.py <in_glow.npz> <out_glow.npz>"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as tl
SPAN = dict(H1=(217, 1320), H2=(276, 1320), H3=(636, 1296), H4=(648, 2401), H5=(1308, 2085), H6=(1308, 2052), H7=(1356, 2106)); ROW = {f'H{i + 1}': i for i in range(7)}
src, dst = sys.argv[-2:]
if src.endswith('.npz'):
    z = np.load(src); d = {k: z[k] for k in z.files}; E = d['E'].copy()
    for t, (a, b) in SPAN.items():
        w = np.nonzero(E[ROW[t]])[0]; assert w[0] == a, (t, w[0], a); E[ROW[t]] = (E[ROW[t]] * tl.come_and_go(t, a, b)).astype(np.float32)
    d['E'] = E; np.savez_compressed(dst, **d); print('SOFT', dst); sys.exit()
import bpy, kit
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); done = []
for t, (a, b) in SPAN.items():
    r = tl.come_and_go(t, a, b)
    for li in {o.data for o in bpy.context.scene.objects if o.type == 'LIGHT' and o.name.startswith('LMP_') and o.name.endswith('_' + t)}:
        if 'soft' in li: print('ALREADY SOFT', li.name); continue
        fc = next(f for f in kit.fcurves(li) if f.data_path == 'energy'); n = len(fc.keyframe_points); co = np.empty(2 * n, np.float32); fc.keyframe_points.foreach_get('co', co)
        fr = np.clip(np.rint(co[0::2]).astype(int), 0, tl.N); co[1::2] *= r[fr]; fc.keyframe_points.foreach_set('co', co)
        for h in ('handle_left', 'handle_right'):
            v = np.empty(2 * n, np.float32); fc.keyframe_points.foreach_get(h, v); v[1::2] = co[1::2]; fc.keyframe_points.foreach_set(h, v)
        fc.update(); li['soft'] = 1; done.append((t, n, [round(fc.evaluate(q), 2) for q in (a, a + 10, a + 25, a + 60, b - 30, b - 1)]))
o = bpy.data.objects.get('sky_shaft')
if o and 'soft' not in o.data:
    cu = kit.fcurves(o.data); cu.remove(next(f for f in cu if f.data_path == 'energy')); fc = kit.key(o.data, 'energy', *tl.shaft_light()); o.data['soft'] = 1; done.append(('shaft', [round(fc.evaluate(q), 2) for q in (60, 64, 72, 100, 140, 300, 345, 390)]))
print('SOFT', done); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst) + '.tmp.blend', compress='--compress' in sys.argv); os.replace(os.path.abspath(dst) + '.tmp.blend', dst); print('SAVED', dst)
