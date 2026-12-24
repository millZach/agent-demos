"""check.py -- [new.blend] [old.blend]: is the new body fit to replace the old one? Leaves with an error if not. Default: trial against shared"""
import bpy, sys, json, numpy as np
R = '/root/work/anime/'; a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; new, old = (a + [R + 'tmp/body/body.blend', R + 'share/body.blend'][len(a):])[:2]
def read(p):
    bpy.ops.wm.open_mainfile(filepath=p); c = bpy.data.collections['BODY']; r = bpy.data.objects['hero_rig']; d = dict(bad=[])
    d['outside'] = sorted(o.name for o in bpy.data.objects if o.name not in c.objects)
    d['bones'] = {b.name: (b.parent.name if b.parent else '', np.array(b.matrix_local), b.length) for b in r.data.bones}; d['dyn'] = str(r['dyn'])
    d['objects'] = {o.name: dict(type=o.type, mods=[m.name for m in o.modifiers], mats=[m.name for m in o.data.materials] if o.type == 'MESH' else [], keys=[k.name for k in o.data.shape_keys.key_blocks] if o.type == 'MESH' and o.data.shape_keys else [], groups=sorted(g.name for g in o.vertex_groups), sim=o.get('sim')) for o in c.objects}
    d['points'] = {}
    for o in c.objects:
        if o.type != 'MESH': continue
        n = len(o.data.vertices); d['points'][o.name] = n; X = np.empty(n * 3); o.data.vertices.foreach_get('co', X)
        if not np.isfinite(X).all(): d['bad'].append(o.name + ': broken coordinates')
        k = sum(1 for v in o.data.vertices if not sum(g.weight for g in v.groups) > 0)
        if k: d['bad'].append(f'{o.name}: {k} points without weight')
        u = [g.name for g in o.vertex_groups if g.name not in r.data.bones and g.name != 'pin']
        if u: d['bad'].append(f'{o.name}: groups without a bone {u}')
    A = bpy.data.objects['hero_pants'].data.shape_keys.animation_data.drivers; d['drivers'] = sorted((q.data_path, q.driver.expression) for q in A)
    if not all(q.driver.is_valid for q in A): d['bad'].append('driver not valid')
    d['glow'] = {n: round(bpy.data.materials[n].node_tree.nodes['GLOW'].outputs[0].default_value, 4) for n in ('hero_core', 'hero_vent')}; return d
O = read(old); N = read(new); bad = list(N['bad'])
if list(O['bones']) != list(N['bones']): bad.append(f"bones differ: {set(O['bones']) ^ set(N['bones'])} or their order")
else:
    for k, (p, M, l) in O['bones'].items():
        q = N['bones'][k]; e = np.abs(M - q[1]).max()
        if p != q[0] or e > 1e-5 or abs(l - q[2]) > 1e-5: bad.append(f'bone {k} moved by {e:.5f}')
for k in ('outside', 'dyn', 'drivers', 'glow'):
    if O[k] != N[k]: bad.append(f'{k}: {O[k]} -> {N[k]}')
if set(O['objects']) != set(N['objects']): bad.append(f"objects differ: {set(O['objects']) ^ set(N['objects'])}")
for n in set(O['objects']) & set(N['objects']):
    for k, v in O['objects'][n].items():
        w = N['objects'][n][k]
        if k == 'groups': 
            if v != w: print('note: groups of', n, 'changed:', sorted(set(v) ^ set(w)))
        elif k == 'mods' and v == [m for m in w if m != 'lines']: print('note:', n, 'has drawn lines now')
        elif v != w: bad.append(f'{n}.{k}: {v} -> {w}')
h = json.load(open(R + 'body/hands.json')); print('bones', len(N['bones']), 'dyn', sum(k.startswith('dyn_') for k in N['bones']), 'mech', sum(k.startswith('mech') for k in N['bones']), 'drivers', len(N['drivers']), 'hands', {k: len(v) for k, v in h.items()}); print('points old -> new', {k: (O['points'].get(k), v) for k, v in N['points'].items()})
if bad: print('NOT FIT:', *bad, sep='\n  '); raise SystemExit(4)
print('FIT to replace')
