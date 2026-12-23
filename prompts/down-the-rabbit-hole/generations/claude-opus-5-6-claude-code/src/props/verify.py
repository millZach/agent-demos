"""opens assets/props.blend and checks it against the contract"""
import bpy, json, os
import numpy as np
A = '/root/work/alice/assets/'; bpy.ops.wm.open_mainfile(filepath=A + 'props.blend'); J = {a['name']: a for a in json.load(open(A + 'props.json'))}; bad = []
cols = [c for c in bpy.data.collections]; print('collections', len(cols), 'json', len(J), 'objects', len(bpy.data.objects), 'materials', len(bpy.data.materials))
if {c.name for c in cols} != set(J): bad.append(('names differ', {c.name for c in cols} ^ set(J)))
for o in bpy.data.objects:
    if o.type != 'MESH' or o.modifiers: bad.append((o.name, o.type, 'modifiers' if o.modifiers else ''))
    if o.type == 'MESH':
        v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v)
        if not np.isfinite(v).all(): bad.append((o.name, 'bad vertices', int((~np.isfinite(v)).sum())))
        if len(v) and np.abs(v).max() > 1: bad.append((o.name, 'far vertex', float(np.abs(v).max())))
    if len(o.users_collection) != 1: bad.append((o.name, 'collections', len(o.users_collection)))
    if o.type == 'MESH' and any(m is None for m in o.data.materials): bad.append((o.name, 'empty material'))
    if not o.name.startswith(o.users_collection[0].name): bad.append((o.name, 'name'))
    if '__' not in o.name and tuple(o.location) != (0, 0, 0): bad.append((o.name, 'origin'))
for c in cols:
    if c.name not in J: continue
    a = J[c.name]; k = a['kind']; z = a['min'][2]
    if k in ('stand', 'loose', 'row') and not a['name'].endswith('key_gold') and abs(z) > .0036: bad.append((c.name, 'bottom z', z))
    for m in a['moving']:
        o = bpy.data.objects.get(m['object'])
        if not o or not o.parent: bad.append((m, 'moving part'))
for i in bpy.data.images:
    if i.source == 'FILE' and (i.packed_file or not i.filepath.startswith('/root/work/alice/tex/') or not os.path.exists(i.filepath)): bad.append((i.name, i.filepath, 'image'))
bn = {n.type for m in bpy.data.materials for n in m.node_tree.nodes}
if bn & {'BEVEL', 'AMBIENT_OCCLUSION'} or bpy.data.lights or bpy.data.cameras: bad.append(('forbidden', bn & {'BEVEL', 'AMBIENT_OCCLUSION'}, len(bpy.data.lights), len(bpy.data.cameras)))
print('images', len(bpy.data.images), sorted({os.path.basename(i.filepath) for i in bpy.data.images if i.filepath})); print('moving', [m['object'] for a in J.values() for m in a['moving']]); print('BAD', len(bad)); [print('  ', b) for b in bad]
