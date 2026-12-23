import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; cam = sc.camera
sh = [o for o in bpy.data.objects if o.instance_collection and o.instance_collection.name in ('JNR_pan_shelf_b', 'JNR_pan_cupboard_b')]
jar = [o for o in bpy.data.objects if 'marmalade' in o.name and o.name.endswith('_ROOT')]; print([o.name for o in sh], [o.name for o in jar])
for s in sh:
    for o in s.instance_collection.all_objects:
        if o.type == 'MESH': v = np.array([(o.matrix_world @ x.co)[:] for x in o.data.vertices]); print('  ', s.name, o.name, 'lo', v.min(0).round(3), 'hi', v.max(0).round(3), len(v))
j = jar[0]; ob = [o for o in bpy.data.objects if o.parent == j and o.type == 'MESH']; v = np.array([(o.matrix_local @ x.co)[:] for o in ob for x in o.data.vertices]); print('jar lo', v.min(0).round(3), 'hi', v.max(0).round(3))
s = min(sh, key=lambda s: 0 if 'shelf_b' in s.name else 1); c = max(sh, key=lambda s: 0 if 'shelf_b' in s.name else 1)
rig = bpy.data.objects['HND_rig']
for f in list(range(430, 480, 2)):
    sc.frame_set(f); L = s.matrix_world.inverted(); p = L @ j.matrix_world.translation; e = L @ cam.matrix_world.translation; h = L @ (rig.matrix_world @ rig.pose.bones['Hand.R'].head); t = L @ (rig.matrix_world @ rig.pose.bones['Index_4.R'].tail)
    print('take', f, 'jar', [round(x, 3) for x in p], 'eye', [round(x, 3) for x in e], 'wristR', [round(x, 3) for x in h], 'tipR', [round(x, 3) for x in t])
for f in list(range(618, 712, 3)):
    sc.frame_set(f); L = c.matrix_world.inverted(); p = L @ j.matrix_world.translation; e = L @ cam.matrix_world.translation; h = L @ (rig.matrix_world @ rig.pose.bones['Hand.R'].head); t = L @ (rig.matrix_world @ rig.pose.bones['Index_4.R'].tail); hl = L @ (rig.matrix_world @ rig.pose.bones['Hand.L'].head)
    print('put', f, 'jar', [round(x, 3) for x in p], 'eye', [round(x, 3) for x in e], 'wristR', [round(x, 3) for x in h], 'tipR', [round(x, 3) for x in t], 'wristL', [round(x, 3) for x in hl])
sys.stdout.flush(); os._exit(0)
