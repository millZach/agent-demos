"""bl check.py   checks assets/clocks.blend against the contract, and that hands and pendulums turn without hitting the case"""
import bpy, json, math, os
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
R = '/root/work/alice/assets/'; bpy.ops.wm.open_mainfile(filepath=R + 'clocks.blend'); J = {a['name']: a for a in json.load(open(R + 'clocks.json'))}; bad = []
def tree(o, M=None):
    M = M or o.matrix_world; me = o.data; return BVHTree.FromPolygons([M @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
for c in bpy.data.collections:
    if c.name not in J: bad.append(f'{c.name} not in json'); continue
    a = J[c.name]; obs = {o.name: o for o in c.objects}; body = obs.get(c.name); n = 0
    if not body or body.matrix_world != Matrix(): bad.append(f'{c.name} body missing or moved')
    for o in c.objects:
        if o.type != 'MESH': bad.append(f'{o.name} is {o.type}'); continue
        if o.modifiers: bad.append(f'{o.name} has modifiers')
        if o != body and o.parent != body: bad.append(f'{o.name} not parented')
        if any(abs(s - 1) > 1e-6 for s in o.scale): bad.append(f'{o.name} scaled')
        if any(m is None or not m.name.startswith('CLK_') for m in o.data.materials): bad.append(f'{o.name} material names')
        o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    if n > 150000: bad.append(f'{c.name} {n} tris')
    for m in a['moving']:
        if m['object'] not in obs: bad.append(m['object'] + ' missing')
    bt = tree(body)
    for o in c.objects:       # swing each pendulum to its stated limit, turn each hand all the way round
        k = o.name.split('__')[-1]
        if k == 'pendulum': note = next(m['note'] for m in a['moving'] if m['object'] == o.name); lim = float(note.split('+-')[1].split(' ')[0]); T = [-lim, -lim / 2, 0, lim / 2, lim]
        elif k in ('hour', 'minute', 'second'): T = range(0, 360, 15)
        else: continue
        e = o.rotation_euler.copy(); base = None; res = []
        for t in T:
            e2 = e.copy(); e2[1] = math.radians(t); M = Matrix.Translation(o.location) @ e2.to_matrix().to_4x4(); res.append(len(tree(o, M).overlap(bt)))
        if k == 'pendulum' and max(res) > res[len(res) // 2] or k != 'pendulum' and max(res) > 0: print('TOUCH', o.name, res)
    print('ok', c.name, n, 'tris', len(c.objects), 'objects', [round(v, 3) for v in (a['w'], a['d'], a['h'])])
for i in bpy.data.images:
    if i.source != 'FILE': continue
    if i.packed_file or not i.filepath.startswith('/root/work/alice/tex/') or not os.path.exists(i.filepath): bad.append(f'image {i.name} {i.filepath}')
print('lights', len(bpy.data.lights), 'cameras', len(bpy.data.cameras), 'images', len(bpy.data.images), 'materials', len(bpy.data.materials)); print('PROBLEMS', bad)
