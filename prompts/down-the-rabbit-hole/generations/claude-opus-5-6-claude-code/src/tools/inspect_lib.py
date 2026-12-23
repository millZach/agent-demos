import bpy, sys
argv = sys.argv[sys.argv.index('--') + 1:]
for f in argv:
    bpy.ops.wm.open_mainfile(filepath=f)
    print('=====', f)
    for c in bpy.data.collections:
        print('COL', c.name, [ (o.name, o.type, len(o.data.polygons) if o.type == 'MESH' else '', [round(x, 3) for x in o.location], o.parent.name if o.parent else None, [m.type for m in o.modifiers]) for o in c.objects ][:12])
    print('IMAGES', len(bpy.data.images), 'ACTIONS', [a.name for a in bpy.data.actions][:20])
