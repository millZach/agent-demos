"""bl rebook.py -- <in.blend> <out.blend> <swaps.json> [layout.json] : other rows of books on a few shelves where neighbouring bookcases showed the same ones side by side.
A swap: {"where", "bay": 16 numbers, "shelf": the shelf's numbers, "remove": [names], "add": [[row, gap before it, distance from the shelf's front, name]]}
With layout.json the list that build.py takes the library from is changed in the same way (written back in place)."""
import bpy, sys, os, json
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); S = json.load(open(a[2])); D = bpy.data


def rowcol(n):
    c = D.collections.get(n)
    if c is None:      # not used in this part of the film so far: link it from the file the other rows come from
        lib = next(k.library for k in D.collections if k.name.startswith('BK_row') and k.library)
        with D.libraries.load(lib.filepath, link=True) as (src, dst): dst.collections = [n]
        c = D.collections[n]; print('REBOOK linked', n, 'from', lib.filepath)
    return c


def box(c):
    P = [o.matrix_world @ Vector(p) for o in c.all_objects if o.type == 'MESH' for p in o.bound_box]; return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


done = []
for g in S:
    old = [D.objects.get(n) for n in g['remove']]
    if not all(old): print('REBOOK', g['where'], 'is not in this part' if not any(old) else 'ONLY PARTLY HERE'); continue
    m = g['bay']; bay = Matrix((m[0:4], m[4:8], m[8:12], m[12:16])); s = g['shelf']; x = s['x0'] + 0.008; col = list(old[0].users_collection)
    for row, gap, front, name in g['add']:
        c = rowcol(row); lo, hi = box(c); x += gap; y = min(s['y_front'] + front - lo.y, s['y_back'] - hi.y); mw = bay @ Matrix.Translation((x - lo.x, y, s['z'] - min(0, lo.z) + 0.0005)); x += hi.x - lo.x
        assert D.objects.get(name) is None, name; assert hi.z - lo.z < s['clear_h'], (name, hi.z - lo.z, s['clear_h'])
        e = old[0].copy(); e.name = name; e.instance_collection = c; e.matrix_world = mw
        for k in col: k.objects.link(e)
        done.append([row, 'library', [round(v, 7) for r in mw for v in r], name])
    assert x <= s['x1'] + 0.004, (g['where'], x, s['x1'])
    for o in old: D.objects.remove(o)
    print('REBOOK', g['where'], g['remove'], '->', [q[0] for q in g['add']], 'free at the end %.3f m' % (s['x1'] - x))
bpy.context.view_layer.update()
for n in done:
    e = D.objects[n[3]]; assert e.instance_type == 'COLLECTION' and (e.matrix_world.translation - Vector((n[2][3], n[2][7], n[2][11]))).length < 1e-5, n[3]
if len(a) > 3 and done:
    L = json.load(open(a[3])); gone = {n for g in S for n in g['remove']}; k = len(L['pieces']); L['pieces'] = [p for p in L['pieces'] if p[3] not in gone] + done; json.dump(L, open(a[3], 'w')); print('REBOOK layout', k, '->', len(L['pieces']), 'pieces')
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=True, relative_remap=True); print('REBOOK saved', a[1], len(done), 'new rows'); sys.stdout.flush(); os._exit(0)
