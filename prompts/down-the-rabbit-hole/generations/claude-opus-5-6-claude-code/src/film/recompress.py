import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1]; bpy.ops.wm.open_mainfile(filepath=A); bpy.ops.wm.save_as_mainfile(filepath=A + '.tmp.blend', compress=True); os.replace(A + '.tmp.blend', A); print('RECOMPRESSED', os.path.getsize(A) >> 20, 'MB')
