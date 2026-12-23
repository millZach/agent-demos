"""Check assets/books.blend against the asset contract.  bl verify.py"""
import bpy, json, os
bpy.ops.wm.read_factory_settings(use_empty=True)
P = '/root/work/alice/assets/'
with bpy.data.libraries.load(P + 'books.blend') as (s, d):
    d.collections = list(s.collections); extra = dict(cameras=len(s.cameras), lights=len(s.lights), worlds=len(s.worlds), actions=len(s.actions))
want = ['BK_row_%02d' % i for i in range(1, 25)] + ['BK_map_%02d' % i for i in range(1, 5)] + ['BK_frame_%02d' % i for i in range(1, 9)] + ['BK_open_%02d' % i for i in range(1, 6)] + ['BK_page_%02d' % i for i in range(1, 9)] + ['BK_single_%02d' % i for i in range(1, 13)] + ['BK_stack_%02d' % i for i in range(1, 5)]
C = {c.name: c for c in bpy.data.collections}; J = {x['name']: x for x in json.load(open(P + 'books.json'))}; bad = []
print('MISSING', [n for n in want if n not in C], 'EXTRA', [n for n in C if n not in want], 'JSON DIFF', sorted(set(J) ^ set(want)), extra)
for n in want:
    if n not in C: continue
    c = C[n]; obs = list(c.all_objects); V = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]; lo = [min(v[i] for v in V) for i in range(3)]; hi = [max(v[i] for v in V) for i in range(3)]; tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    if any(o.type != 'MESH' or o.modifiers for o in obs): bad.append((n, 'not a plain mesh'))
    if any(tuple(round(q, 5) for q in o.scale) != (1, 1, 1) for o in obs): bad.append((n, 'scale'))
    if any(v.co.x != v.co.x for o in obs for v in o.data.vertices): bad.append((n, 'nan'))
    if any(not o.data.materials or None in list(o.data.materials) for o in obs): bad.append((n, 'material'))
    k = n.split('_')[1]; j = J[n]
    if tris != j['tris'] or abs(hi[0] - lo[0] - j['w']) > .003 or abs(hi[2] - lo[2] - j['h']) > .004: bad.append((n, 'json does not match', tris, j['tris'], round(hi[0] - lo[0], 3), j['w'], round(hi[2] - lo[2], 3), j['h']))
    if k in ('row', 'single', 'stack') and abs(lo[2]) > .003: bad.append((n, 'not standing on z=0', round(lo[2], 4)))
    if k in ('map', 'frame') and not (hi[2] < .03 and hi[1] < .004): bad.append((n, 'peg origin', [round(q, 3) for q in lo + hi]))
    if k == 'row' and not 15000 <= tris <= 60000: bad.append((n, 'tris', tris))
    if k == 'page' and tris > 400: bad.append((n, 'tris', tris))
for m in bpy.data.materials:
    if m.name.startswith('BK_'):
        t = {q.bl_idname for q in m.node_tree.nodes}
        if t & {'ShaderNodeBevel', 'ShaderNodeAmbientOcclusion'}: bad.append((m.name, 'bevel or ao node'))
for i in bpy.data.images:
    p = bpy.path.abspath(i.filepath)
    if i.source == 'FILE' and (i.packed_file or not p.startswith('/root/work/alice/tex/') or not os.path.exists(p)): bad.append((i.name, 'image', p))
print('IMAGES', len(bpy.data.images), 'MATERIALS', len(bpy.data.materials), 'MB', round(os.path.getsize(P + 'books.blend') / 1e6, 1))
for b in bad: print('BAD', *b)
print('VERIFIED', len(want), 'assets,', len(bad), 'remarks')
