"""coll.py <blend> <collection> ... : what a collection is made of"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0]))
for n in a[1:]:
    c = bpy.data.collections.get(n)
    if not c: print('no', n); continue
    O = list(c.all_objects); print('==', n, len(O), 'objects')
    for o in O[:14]: print('  ', o.name, o.type, o.data.name if o.data else (o.instance_collection.name if o.instance_collection else '-'), (len(o.data.vertices), len(o.data.polygons)) if o.type == 'MESH' else '', [round(x, 3) for x in o.matrix_world.translation], [m.type + ':' + m.name for m in o.modifiers], 'shadow' if o.visible_shadow else 'noshadow')
sys.stdout.flush(); os._exit(0)
