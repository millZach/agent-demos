"""Does anything that moves go through something solid? A ray along the path of every moving object (its own keyed place, frame by frame, while it is shown) against everything that stands still.
bl pathray.py -- <film.blend> [first last]      the lamps have their own test (lampray.py)"""
import bpy, sys, os, re, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; f0, f1 = (int(a[1]), int(a[2])) if len(a) > 2 else (0, 2399); F = np.arange(f0, f1 + 1)
def curve(o, p, i=None): return next((f for f in kit.fcurves(o) if f.data_path == p and (i is None or f.array_index == i)), None) if o.animation_data and o.animation_data.action else None
M = []
for o in sc.objects:
    if o.type == 'CAMERA' or o.name in ('fill', 'sky_shaft') or o.name.startswith(('LMP_', 'HND_', 'SLV_', 'DRS_')) or o.parent: continue
    c = [curve(o, 'location', i) for i in range(3)]
    if not all(c): continue
    p = np.array([[k.evaluate(int(f)) for k in c] for f in F]); h = curve(o, 'hide_render'); s = np.array([h.evaluate(int(f)) < .5 if h else True for f in F])
    if not h:      # shown through its parts
        q = [curve(k, 'hide_render') for k in o.children_recursive]; q = [x for x in q if x]
        if q: s = np.array([min(x.evaluate(int(f)) for x in q) < .5 for f in F])
    M.append((o.name, p, s))
print('PATH objects', len(M))
for o in sc.objects:
    if o.name.startswith(('LMP_', 'DRS_', 'HND_', 'SLV_', 'RAB_', 'RBT_')) or any(o.name == m[0] for m in M) or (o.parent and any(o.parent.name == m[0] for m in M)): o.hide_viewport = True
sc.frame_set(int(F[0])); sc.render.use_simplify = False; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); n = 0
for name, p, s in M:
    seen = []
    for j in range(len(F) - 1):
        if not (s[j] and s[j + 1]): continue
        u, v = Vector(p[j]), Vector(p[j + 1]); d = v - u
        if d.length < 2e-4: continue
        hit, loc, nor, idx, ob, mw = sc.ray_cast(dg, u, d.normalized(), distance=d.length); n += 1
        if hit: seen.append((int(F[j + 1]), ob.name, round(loc.z, 2), round(math.hypot(loc.x, loc.y), 2)))
    if seen: print('PATH', name, '; '.join('frame %d %s z %.2f r %.2f' % q for q in seen[:8]), f'({len(seen)} hits)')
print('PATH DONE', n, 'rays'); sys.stdout.flush(); os._exit(0)
