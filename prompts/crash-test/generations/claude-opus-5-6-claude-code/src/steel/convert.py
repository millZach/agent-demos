"""parts/body.blend + parts/mech.blend -> steel/in_real.pkl (everything of the nose, triangles, car space). No graphics card.
nice blender -b --factory-startup -P steel/convert.py"""
import sys; sys.path.insert(0, '/work/crash/src')
from kit import *
import clock as ck, pickle, collections
XC = ck.ZONE['steel'][2]; fresh(); P = []; skip = []
for lib in ('body', 'mech'):
    for o in load(lib).all_objects:
        me = o.data; n = len(me.vertices)
        if o.type != 'MESH' or not n: continue
        v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float); mv, gr = o.get('mover', 'body'), str(o.get('group', ''))
        if mv in ('wheel_RL', 'wheel_RR') or (v[:, 0].min() >= XC - .003 and not mv.startswith('wheel_F')): continue
        if not mv.startswith('wheel_F') and any(k in (o.name + gr).lower() for k in ('engine', 'fan', 'piston', 'gearbox', 'crank', 'pulley', 'manifold', 'carb', 'valve', 'aircleaner', 'air_cleaner')) and 'radiator' not in gr: skip.append((o.name, gr, round(float(v[:, 0].min()), 2))); continue
        me.calc_loop_triangles(); k = len(me.loop_triangles); f = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get('vertices', f); fm = np.empty(k, np.int32); me.loop_triangles.foreach_get('material_index', fm)
        P.append(dict(name=o.name, v=v, f=f.reshape(-1, 3).astype(int), fm=fm.astype(int), kind=o['kind'], thick=float(o['thick']), mover=mv, group=gr or o.name, mat=[m.name.split('.')[0] for m in me.materials]))
pickle.dump(P, open(f'{ROOT}/steel/in_real.pkl', 'wb')); print(len(P), 'parts; left to others:', sorted(set(g for _, g, _ in skip)))
c = collections.defaultdict(lambda: [0, 0, 9, -9, set()])
for p in P: r = c[(p['mover'], p['group'], p['kind'])]; r[0] += 1; r[1] += len(p['v']); r[2] = min(r[2], p['v'][:, 0].min()); r[3] = max(r[3], p['v'][:, 0].max()); r[4] |= set(p['mat'])
for k, r in sorted(c.items()): print(k, r[0], 'parts', r[1], 'v  x %.2f..%.2f' % (r[2], r[3]), sorted(r[4]))
