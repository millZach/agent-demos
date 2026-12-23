"""where.py <blend> <frames> : where hands, watch and jar are, in the picture (0..1 from top left) and in metres"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; cam = sc.camera; rig = bpy.data.objects.get('HND_rig')
def proj(p):
    L = cam.matrix_world.inverted() @ p; z = -L.z; return (round(.5 + L.x / z * .75, 2), round(.5 - L.y / z * .75 * 16 / 9, 2), round(z, 2)) if z > .01 else ('behind', round(z, 2))
W = [o for o in bpy.data.objects if o.name.startswith('CLK_pocketwatch') and o.name.endswith('_ROOT')]
for f in [int(x) for x in a[1].split(',')]:
    sc.frame_set(f); print(f'--- {f} {f / 60:.2f}s cam', [round(x, 3) for x in cam.matrix_world.translation])
    for s in 'LR':
        for b in ('Hand', 'Index_4', 'Thumb_3', 'Little_4', 'Forearm_up'):
            pb = rig.pose.bones.get(f'{b}.{s}')
            if pb: p = rig.matrix_world @ pb.tail if b not in ('Hand', 'Forearm_up') else rig.matrix_world @ pb.head; print(f'  {b}.{s} screen {proj(p)}  world {[round(x, 3) for x in p]}')
    for w in W: print('  ', w.name, proj(w.matrix_world.translation), [round(x, 3) for x in w.matrix_world.translation])
sys.stdout.flush(); os._exit(0)
