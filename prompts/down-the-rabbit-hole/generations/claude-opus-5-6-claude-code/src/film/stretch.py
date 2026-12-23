"""the floating dress stays in the scene for half a second after the falling one has taken over, so their shadows can cross-fade (see FADE in mend.py). -- <film.blend> <out.blend>"""
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); n = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.name.startswith('DRS_') and o.name.endswith('_F') and 'sleeve' not in o.name and 'thigh' not in o.name:
        fc = next(f for f in kit.fcurves(o) if f.data_path == 'hide_render'); kit.fcurves(o).remove(fc); kit.key(o, 'hide_render', [0, 1710, 2013], [1, 0, 1], interp=0); n += 1
print('STRETCHED', n); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=False); sys.stdout.flush(); os._exit(0)
