"""blender -b --factory-startup -P frac/extract.py -- body mech cabin dummy     parts/*.blend -> cache/parts/<name>.npz (triangles, normals, finishes) + .json"""
import sys; sys.path.insert(0, '/work/crash/src')
from kit import *
import json
os.makedirs(f'{ROOT}/cache/parts', exist_ok=True)
for name in sys.argv[sys.argv.index('--') + 1:]:
    if not os.path.exists(f'{ROOT}/parts/{name}.blend'): print('missing', name); continue
    fresh(); c = load(name); V, N, T, M, S, info, vo, to = [], [], [], [], [], [], 0, 0; names = []
    for o in sorted(c.all_objects, key=lambda o: o.name):
        if o.type != 'MESH' or not len(o.data.polygons) or o.get('group') == 'valvegear': continue          # the valve gear would hide the pistons in the glass engine
        frosted = str(o.get('group', '')).startswith('piston')
        me = o.data; me.calc_loop_triangles(); n, m = len(me.vertices), len(me.loop_triangles)
        v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); W = np.array(o.matrix_world); v = v @ W[:3, :3].T + W[:3, 3]
        t = np.empty(m * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); mi = np.empty(m, np.int32); me.loop_triangles.foreach_get('material_index', mi)
        fs = np.empty(len(me.polygons), bool); me.polygons.foreach_get('use_smooth', fs); pi = np.empty(m, np.int32); me.loop_triangles.foreach_get('polygon_index', pi)
        # corner normals keep the sharp edges of the builder
        cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); tl = np.empty(m * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
        ids = [names.index(k) if k in names else (names.append(k) or len(names) - 1) for k in [('piston' if frosted else x.name.split('.')[0] if x else 'dark') for x in me.materials]] or [0]
        V.append(v.astype(np.float32)); T.append(t.reshape(-1, 3) + vo); N.append(cn[tl].reshape(-1, 3, 3)); M.append(np.array(ids)[np.clip(mi, 0, len(ids) - 1)].astype(np.int16))
        info.append(dict(name=o.name, kind=o.get('kind', 'solid'), thick=float(o.get('thick', .008)), mover=o.get('mover', 'body'), group=o.get('group', ''), v=[vo, vo + n], t=[to, to + m])); vo += n; to += m
    np.savez(f'{ROOT}/cache/parts/{name}.npz', V=np.concatenate(V), T=np.concatenate(T), N=np.concatenate(N), M=np.concatenate(M)); json.dump(dict(objects=info, mats=names), open(f'{ROOT}/cache/parts/{name}.json', 'w'))
    print(f'{name}: {len(info)} objects, {vo} vertices, {to} triangles')
