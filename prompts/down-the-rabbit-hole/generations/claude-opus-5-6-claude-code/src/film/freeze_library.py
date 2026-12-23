"""bl freeze_library.py -- <film.blend> <out.json> : reads the library out of a finished build (every bookcase, book row, lamp and thing on the walkways, with its name because the wood and
cloth colours of a copy depend on it, and the planks of the walkways). build.py builds the library from assets/library_layout.json, so the final film has exactly the library of the preview"""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); P = []; D = {}
for c in ('library', 'lamps'):
    for o in bpy.data.collections[c].objects:
        if o.instance_type != 'COLLECTION' or not o.instance_collection: continue
        n = o.name[2:].rsplit('.', 1)[0] if o.name[-4:-3] == '.' else o.name[2:]
        if c == 'lamps' and n not in ('LAMPV_moderator', 'LAMPV_table'): continue
        P.append([n, c, [round(x, 7) for r in o.matrix_world for x in r], o.name])
k = 0
while bpy.data.objects.get(f'deck{k}'):
    me = bpy.data.objects[f'deck{k}'].data; uv = me.uv_layers.active.data; L = []
    for q in range(len(me.vertices) // 32):                       # a plank: 4 pieces of 8 corners, 3 faces each
        co = me.vertices[q * 32].co; p = me.polygons[q * 12]; assert p.vertices[0] == q * 32, (k, q, list(p.vertices))
        v, w0 = uv[p.loop_start].uv; L.append([round(co.z, 6), round(w0, 6), round(v, 6)])
    D[k] = L; k += 1
json.dump({'from': os.path.basename(a[0]), 'pieces': P, 'planks': D}, open(a[1], 'w')); print('FREEZE', len(P), 'pieces', {k: len(v) for k, v in D.items()}, 'planks')
