"""blender -b --factory-startup -P soft/export.py -- body mech cabin    writes cache/soft_raw/raw.pkl (rear parts only, car space). No graphics card."""
import sys, pickle; sys.path.insert(0, '/work/crash/src')
from kit import *
names = sys.argv[sys.argv.index('--') + 1:]; out = []; fresh()
for nm in names:
    if not os.path.exists(f'{ROOT}/parts/{nm}.blend'): print('missing', nm); continue
    for o in load(nm).all_objects:
        if o.type != 'MESH': continue
        me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        rear = o.get('mover', '') in ('wheel_RL', 'wheel_RR')
        if v[:, 0].max() < 3.77 and not rear: continue
        me.calc_loop_triangles(); k = len(me.loop_triangles); f = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get('vertices', f); li = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get('loops', li); cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); mi = np.empty(k, np.int32); me.loop_triangles.foreach_get('material_index', mi)
        mm = [(m.name.split('.')[0] if m else 'dark') for m in me.materials] or ['dark']
        out.append(dict(name=o.name, v=v, f=f.reshape(-1, 3), m=np.clip(mi, 0, len(mm) - 1), mats=mm, cn=cn.reshape(-1, 3)[li].reshape(-1, 3, 3), kind=o.get('kind', 'solid'), thick=float(o.get('thick', .008)), mover=o.get('mover', 'body'), group=o.get('group', ''), src=nm))
os.makedirs(f'{ROOT}/cache/soft_raw', exist_ok=True); pickle.dump(out, open(f'{ROOT}/cache/soft_raw/raw.pkl', 'wb')); print(len(out), 'rear parts', sum(len(p['v']) for p in out), 'vertices')
