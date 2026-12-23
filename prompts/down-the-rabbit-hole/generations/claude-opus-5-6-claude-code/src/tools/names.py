import bpy, sys, collections
a = sys.argv[sys.argv.index('--') + 1:]; c = bpy.data.collections[a[0]]
for o in c.all_objects:
    if o.type == 'MESH' and any(k in (o.name + ' ' + ' '.join(m.name for m in o.data.materials if m)).lower() for k in a[1:]):
        b = [o.matrix_world @ __import__('mathutils').Vector(v) for v in o.bound_box]; print('OBJ', o.name, [m.name for m in o.data.materials if m], [round(min(v[i] for v in b), 2) for i in range(3)], [round(max(v[i] for v in b), 2) for i in range(3)])
