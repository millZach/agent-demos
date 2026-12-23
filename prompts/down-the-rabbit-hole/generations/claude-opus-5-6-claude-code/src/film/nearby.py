"""nearby.py -- <film.blend> <first> <last> [reach .8] : which moving things come close to her eye, when, how near, how fast"""
import bpy, sys, os, numpy as np
from bpy_extras.object_utils import world_to_camera_view as w2c
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; f0, f1 = int(a[1]), int(a[2]); reach = float(a[3]) if len(a) > 3 else .8; R = {}; last = {}
for f in range(f0, f1 + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera.evaluated_get(dg); e = cam.matrix_world.translation; Mi = cam.matrix_world.inverted(); now = {}
    for ins in dg.object_instances:
        o = ins.object
        if o.type != 'MESH' or o.name.startswith(('HND', 'SLV', 'DRS')): continue
        M = ins.matrix_world; c = M.translation
        if (c - e).length > 2.0: continue
        root = ins.parent.original.name if ins.is_instance and ins.parent else o.original.name; P = [M @ Vector(q) for q in o.bound_box]; ce = sum(P, Vector()) / 8; rad = max((p - ce).length for p in P); L = Mi @ ce; dist = L.length - rad * .8; key = (root, o.original.name)
        if root == 'FILM_cam': continue
        now[key] = L.copy()
        if dist < reach and L.z < 0:
            v = (L - last[key]).length * 60 if key in last else 0; s = R.setdefault(key, []); s.append((round(dist, 2), f, round(v, 1), [round(x, 2) for x in L]))
    last = now
for k, s in sorted(R.items(), key=lambda x: min(x[1])[0]): m = min(s); print('NEAR', k, '%.2f m at frame %d, %.1f m/s, seen from the eye at %s, frames %d-%d' % (m[0], m[1], m[2], m[3], s[0][1], s[-1][1]))
print('done'); sys.stdout.flush(); os._exit(0)
