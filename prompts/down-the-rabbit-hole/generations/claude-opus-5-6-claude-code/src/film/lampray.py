"""Do the falling lamps go through anything solid? A ray along the path of every lamp of the rain, frame by frame, against everything that stands still.
bl lampray.py -- <film.blend> [first last]   (needs <film>_glow.npz beside it)"""
import bpy, sys, os, re, math
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; src = os.path.abspath(a[0]); G = np.load(src.replace('.blend', '_glow.npz')); P, E, cp = G['P'].astype(float), G['E'].astype(float), G['cam_p'].astype(float)
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; f0, f1 = (int(a[1]), int(a[2])) if len(a) > 2 else (0, 2399)
for o in sc.objects:      # only what stands still
    if re.search(r'_(R\d\d|H\d|W|W_ROOT)$', o.name) or o.name.startswith(('DRS_', 'HND_', 'SLV_', 'RAB_')) or (o.animation_data and o.animation_data.action and not o.name.startswith('CLK_')): o.hide_viewport = True
sc.render.use_simplify = False; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); n = 0
for i in range(-7, 46):      # -7 to -1: the seven lamps that keep her company
    p, e = P[7 + i], E[7 + i]; seen = []
    for f in range(f0, f1):
        if e[f] <= 0 or e[f + 1] <= 0: continue
        u, v = Vector(p[f]), Vector(p[f + 1]); d = v - u
        if d.length < 1e-4: continue
        hit, loc, nor, idx, ob, mw = sc.ray_cast(dg, u, d.normalized(), distance=d.length); n += 1
        if hit: seen.append((f + 1, ob.name, round(loc.z, 2), round(math.hypot(loc.x, loc.y), 2), round((loc - Vector(cp[f])).length, 1)))
    if seen: print('RAY', f'R{i:02d}' if i >= 0 else f'H{i + 8}', '; '.join('frame %d %s z %.2f r %.2f, %.1f m from her' % s for s in seen[:14]), f'({len(seen)} hits)' if len(seen) > 14 else '')
print('RAY DONE', n, 'rays'); sys.stdout.flush(); os._exit(0)
