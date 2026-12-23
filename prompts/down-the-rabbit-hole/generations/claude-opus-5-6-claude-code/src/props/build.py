"""bl build.py [--only a,b] [--out file.blend] : builds the prop family. Without --only it replaces assets/props.blend and props.json"""
import bpy, sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
import kit, mats, items
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
only = opt('--only'); names = only.split(',') if only else list(items.A)
ROOT = '/root/work/alice/assets/'; out = opt('--out', ROOT + ('props.blend' if not only else '../tmp/props_test.blend'))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
mats.R['gold_old'] = lambda n: mats.metal(n, (.62, .42, .17), (.13, .075, .03), .34, .9, .0004)
kinds = {}
try:
    for a in json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/plan.json')): kinds[a['name']] = (a['kind'], a['note'].replace('PLANNED ', ''))
except FileNotFoundError: pass
isglass = lambda m: m.startswith('glass') or m in ('oil', 'physic')
info = []; fail = []; T0 = time.time()
for nm in names:
    t = time.time(); full = 'PRP_' + nm
    try:
        d = items.A[nm](); g = d['body']; parts = d.get('parts', {}); floor = d.get('floor', True); reach = d.get('reach', min(.09, float(np.ptp(g.V, axis=0).max()) * .35))
        solid = [g.split(isglass)[0]]
        for k, p in parts.items(): R = np.array(Euler([np.radians(a) for a in (p[4] if len(p) > 4 else (0, 0, 0))]).to_matrix()); q = p[0].copy(); q.V = q.V @ R.T + np.array(p[1]); solid.append(q)
        allg = kit.G().join(*solid); st = np.concatenate([[0], np.cumsum(allg.S)]); L = allg.L.tolist(); bvh = BVHTree.FromPolygons(allg.V.tolist(), [L[a:b] for a, b in zip(st, st[1:])]) if len(allg.V) else None
        dk = d.get('dust', dict(loose=.35, float=.1, hang=.5).get(kinds.get(full, ('loose', ''))[0], 1.))
        lo = min(q.V[:, 2].min() for q in ([g] + solid[1:])); fl = (lo - .0004,) if floor else None
        def pt(q, off=None, R=None):
            if d.get('paint', True) is False or bvh is None: return np.zeros((len(q.V), 4), np.float32)
            if off is None: r_ = kit.paint(q, bvh, fl, reach); r_[:, 1] *= dk; return r_
            w = q.copy(); w.V = w.V @ R.T + np.array(off); r_ = kit.paint(w, bvh, fl, reach); r_[:, 1] *= dk; return r_
        col = bpy.data.collections.new(full); bpy.context.scene.collection.children.link(col); obs = []
        rest, gl = g.split(isglass); body = rest if len(rest.V) else gl; bo = bpy.data.objects.new(full, kit.mesh(full, body, mats.get, pt(body))); col.objects.link(bo); obs.append(bo); moving = []
        if len(rest.V) and len(gl.V): o = bpy.data.objects.new(full + '__glass', kit.mesh(full + '__glass', gl, mats.get, pt(gl))); o.parent = bo; col.objects.link(o); obs.append(o)
        for k, p in parts.items():
            rot = Euler([np.radians(a) for a in (p[4] if len(p) > 4 else (0, 0, 0))]); R = np.array(rot.to_matrix()); o = bpy.data.objects.new(f'{full}__{k}', kit.mesh(f'{full}__{k}', p[0], mats.get, pt(p[0], p[1], R))); o.location = p[1]; o.rotation_euler = rot; o.parent = bo; col.objects.link(o); obs.append(o); moving.append(dict(object=o.name, axis=p[2], note=p[3]))
        P = [body.V, gl.V] + [q.V for q in solid[1:]]; P = np.concatenate([q for q in P if len(q)]); tris = int(sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)); sz = np.ptp(P, axis=0); kd = kinds.get(full, ('loose', ''))
        info.append(dict(name=full, w=round(float(sz[0]), 4), d=round(float(sz[1]), 4), h=round(float(sz[2]), 4), min=[round(float(v), 4) for v in P.min(0)], tris=tris, kind=kd[0], moving=moving, note=d.get('note') or kd[1])); print(f'OK {nm} {tris} tris {sz.round(3)} z0 {P[:,2].min():.4f} {time.time()-t:.1f}s', flush=True)
    except Exception: fail.append(nm); print('FAIL', nm); traceback.print_exc(limit=-3)
bpy.context.preferences.filepaths.save_version = 0
tmp = out[:-6] + '.tmp%d.blend' % os.getpid(); bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True, relative_remap=False); os.replace(tmp, out)
if not only: json.dump(info, open(ROOT + 'props.json.tmp', 'w'), indent=1); os.replace(ROOT + 'props.json.tmp', ROOT + 'props.json')
print(f'SAVED {out} assets {len(info)} failed {fail} tris {sum(a["tris"] for a in info)} {time.time()-T0:.0f}s')
