"""no pictures, no card: does the camera come too close to anything, or pass through it? Real parts, new path.
nice -n 10 blender -b --factory-startup -t 4 -P lead/touch.py -- <piece> [step in s] [from s] [to s]"""
import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *
import timeline as tl, cam, assembly, time as _t
A = sys.argv[sys.argv.index('--') + 1:]; seg = A[0]; st = float(A[1]) if len(A) > 1 else 1 / 30
ORDER = ['roof', 'fall', 'well', 'swap', 'years', 'dive', 'stone', 'rise', 'new', 'up', 'tick', 'midnight']; CUT = [0, 4.6, 7.86, 15.9, 24.1, 31.9, 35.4, 37.7, 40.1, 48.4, 51.8, 56.0, 60.0]; i = ORDER.index(seg); t0, t1 = CUT[i], CUT[i + 1]; t0 = float(A[2]) if len(A) > 2 else t0; t1 = float(A[3]) if len(A) > 3 else t1
bpy.context.scene.render.fps = 60; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; poses = assembly.build(seg)
for o in bpy.data.objects:      # models that are only copied from stand at the origin and are never drawn themselves
    if o.hide_render and not o.animation_data: o.location = (0, 0, 1e5)
g = (1 + 5 ** .5) / 2; n = 160; D = [Vector((math.cos(2 * math.pi * k / g) * math.sqrt(1 - (1 - 2 * (k + .5) / n) ** 2), math.sin(2 * math.pi * k / g) * math.sqrt(1 - (1 - 2 * (k + .5) / n) ** 2), 1 - 2 * (k + .5) / n)) for k in range(n)]
sc = bpy.context.scene; near = []; prev = None; w0 = _t.time(); t = t0
while t < t1 - 1e-6 and _t.time() - w0 < 420:
    for p in poses: p(t)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); p, q, h = cam.state(t); b = (9e9, '', None)
    for d in D:
        ok, loc, nr, ix, ob, mx = sc.ray_cast(dg, p, d, distance=3.0)
        if ok and (loc - p).length < b[0]: b = ((loc - p).length, ob.name, d)
    if prev is not None and (p - prev).length > 1e-4:
        v = p - prev; ok, loc, nr, ix, ob, mx = sc.ray_cast(dg, prev, v.normalized(), distance=v.length)
        if ok: print(f'[touch] {seg} {t:6.2f} s  PASSES THROUGH {ob.name}', flush=True)
    near.append((b[0], t, b[1], b[2] and q.inverted() @ b[2])); prev = p; t += st
lim = .012 if seg in ('roof', 'tick') else .10 if seg == 'stone' else .45; last = -9
for d, t, o, v in near:
    if d < lim and t - last > .12: last = t; print(f'[touch] {seg} {t:6.2f} s  {d:.3f} m from {o}, {"in view" if v.z < -.55 else "beside or behind"}', flush=True)
m = min(near, key=lambda r: r[0]); print(f'[touch] {seg}: {len(near)} steps to {near[-1][1]:.2f} s in {_t.time() - w0:.0f} s, closest {m[0]:.3f} m from {m[2]} at {m[1]:.2f} s', flush=True)
