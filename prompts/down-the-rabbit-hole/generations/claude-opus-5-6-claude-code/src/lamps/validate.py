"""bl src/lamps/validate.py   checks assets/lamps.blend against the contract"""
import bpy, os
bpy.ops.wm.open_mainfile(filepath='/root/work/alice/assets/lamps.blend'); bad = []
def ck(c, m):
    if not c: bad.append(m)
want = ['table_brass', 'finger', 'moderator', 'chamberstick', 'lantern', 'hanging', 'bracket', 'iron']
for w in want:
    A = 'LMP_' + w; c = bpy.data.collections.get(A); ck(c, 'missing ' + A)
    if not c: continue
    b = bpy.data.objects.get(A); f = bpy.data.objects.get(A + '__flame'); l = bpy.data.objects.get(A + '__light')
    ck(b and tuple(b.location) == (0, 0, 0), A + ' origin'); ck(f and l and l.parent == f and f.parent == b, A + ' parenting')
    ck([k.name for k in f.data.shape_keys.key_blocks] == ['Basis', 'flicker_a', 'flicker_b', 'stretch', 'ball', 'low'], A + ' keys')
    ck(f['weightless'] == 0 and f['power'] == 1, A + ' props'); ck(f.data.materials[0].cycles.emission_sampling == 'NONE', A + ' sampling')
    for o in c.objects: ck(not o.modifiers and tuple(round(s, 4) for s in o.scale) == (1, 1, 1), o.name + ' modifiers or scale'); ck(o.name.startswith(A), o.name)
    kb = f.data.shape_keys.key_blocks
    print(A, len(c.objects), 'objects', [o.name.split('__')[-1] for o in c.objects], 'heights mm', {k.name: round(max(v.co.z for v in k.data) * 1000) for k in kb}, 'ball width', round(1000 * (max(v.co.x for v in kb['ball'].data) - min(v.co.x for v in kb['ball'].data)), 1))
for i in bpy.data.images:
    if i.source == 'FILE': ck(not i.packed_file and i.filepath.startswith('/root/work/alice/tex/') and os.path.exists(i.filepath), 'image ' + i.filepath)
for m in bpy.data.materials: ck(m.name.startswith('LMP_'), 'material ' + m.name); ck(not any(n.type in ('BEVEL', 'AMBIENT_OCCLUSION') for n in m.node_tree.nodes), m.name + ' slow node')
ck(not bpy.data.cameras, 'camera'); print('images', [os.path.basename(i.filepath) for i in bpy.data.images]); print('BAD', bad or 'nothing')
