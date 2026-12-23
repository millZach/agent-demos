"""bl layout.py -- <film.blend> <out.json> [collections: library,lamps,...] : where every placed piece stands: [asset, collection, 16 numbers]. build.py reads assets/library_layout.json so that the
library is the same in every build"""
import bpy, sys, os, json
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); out = []; want = a[2].split(',') if len(a) > 2 else ['pantry', 'library', 'clocks', 'lamps', 'float', 'top', 'bottom', 'shell']
for c in want:
    k = bpy.data.collections.get(c)
    if not k: print('LAYOUT no collection', c); continue
    n = 0
    for o in k.objects:
        if o.instance_type == 'COLLECTION' and o.instance_collection: out.append([o.name.split('I_', 1)[-1].rsplit('.', 1)[0] if '.' in o.name else o.name[2:], c, [round(x, 6) for r in o.matrix_world for x in r]]); n += 1
    print('LAYOUT', c, n, 'pieces')
json.dump(out, open(a[1], 'w')); print('LAYOUT saved', len(out))
