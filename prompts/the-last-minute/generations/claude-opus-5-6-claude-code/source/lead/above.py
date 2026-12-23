"""does anything from underground stick out above the road? nice -n 10 blender -b --factory-startup -t 4 -P lead/above.py -- <piece> <time> [time ...]
Lists every visible object of the parts that belong below the street whose top is above it while it stands near the hatch, where the camera could see it."""
import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *
import assembly
A = sys.argv[sys.argv.index('--') + 1:]; seg, TT = A[0], [float(x) for x in A[1:]]
fresh(60); poses = assembly.build(seg); print('[above] collections:', ', '.join(f'{c.name} {len(c.all_objects)}' for c in bpy.data.collections)[:1500])
BELOW = [c for c in bpy.data.collections if any(k in c.name.lower() for k in ('well', 'machine', 'drum', 'deep', 'crane', 'axle', 'hero', 'shaft'))]
for t in TT:
    for p in poses: p(t)
    bpy.context.view_layer.update(); L = {}
    for c in BELOW:
        for o in c.all_objects:
            if o.hide_render or o.type not in ('MESH', 'CURVE') or not o.bound_box: continue
            P = [o.matrix_world @ Vector(v) for v in o.bound_box]; z = max(p.z for p in P); x0, x1, y0, y1 = min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P)
            if z > Z_STREET + .25: L.setdefault(o.name.split('.')[0].rstrip('0123456789_'), []).append((z, x0, x1, y0, y1, c.name))
    print(f'[above] {seg} {t}:', 'nothing' if not L else '')
    for k, v in sorted(L.items(), key=lambda q: -max(x[0] for x in q[1]))[:40]: b = max(v); print(f'[above]    {k} x{len(v)} ({b[5]}): top {b[0]:.1f}, x {b[1]:.1f}..{b[2]:.1f}, y {b[3]:.1f}..{b[4]:.1f}')
