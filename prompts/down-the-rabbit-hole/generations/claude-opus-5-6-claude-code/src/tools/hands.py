"""hands.py -- <section.blend> <out.npz> <first> <last>: hands and sleeves, eye and the watch for every frame, plus which floating things come within 0 mm of the hands (triangle test)"""
import bpy, sys, os, time, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; sys.path.insert(0, '/root/work/alice/src/film'); exec('import repair; repair.apply()' if '--fix' in a else ''); f0, f1 = int(a[2]), int(a[3]); sc.render.use_motion_blur = False; t0 = time.time()
def loc(o):      # matrix inside its own collection
    m = o.matrix_basis.copy()
    while o.parent: m = o.matrix_parent_inverse @ m; o = o.parent; m = o.matrix_basis @ m
    return m
def tri(me): me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); return v.reshape(-1, 3), t.reshape(-1, 3)
BODY = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith(('HND_', 'SLV_'))]; SOLID = {}
for o in sc.objects:
    if o in BODY or o.name.startswith(('DRS_',)): continue
    if o.type == 'MESH' and ('pocketwatch' in o.name or o.name.startswith(('LMP_', 'PRP_', 'CLK_', 'BK_', 'ERT_'))) : v, t = tri(o.data); SOLID[o.name] = (o, v, t)
    elif o.type == 'EMPTY' and o.instance_type == 'COLLECTION' and o.instance_collection and o.name.startswith('I_'):
        V, T, n = [], [], 0
        for q in o.instance_collection.all_objects:
            if q.type != 'MESH' or len(q.data.polygons) > 400000: continue
            v, t = tri(q.data); M = np.array(loc(q)); V.append(v @ M[:3, :3].T + M[:3, 3]); T.append(t + n); n += len(v)
        if V: SOLID[o.name] = (o, np.concatenate(V).astype(np.float32), np.concatenate(T))
print('BODY', [o.name for o in BODY], 'SOLID', len(SOLID), round(time.time() - t0, 1), flush=True)
R = {k: np.linalg.norm(v[1] - (v[1].min(0) + v[1].max(0)) / 2, axis=1).max() for k, v in SOLID.items()}; hits = []; out = {}
for f in range(f0, f1 + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); B = []
    for o in BODY:
        if o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); v, t = tri(me); M = np.array(e.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); B.append((o.name, v, t)); out[f'{o.name}|{f}'] = v[::7].astype(np.float32)
    out[f'cam|{f}'] = np.array(sc.camera.matrix_world); w = bpy.data.objects.get('CLK_pocketwatch_W_ROOT')
    if w: out[f'watch|{f}'] = np.array(w.matrix_world)
    if not B: continue
    lo = np.min([b[1].min(0) for b in B], 0); hi = np.max([b[1].max(0) for b in B], 0); trees = None
    for k, (o, v, t) in SOLID.items():
        if o.hide_render: continue
        M = np.array(o.matrix_world); c = M[:3, :3] @ ((v.min(0) + v.max(0)) / 2) + M[:3, 3]; r = R[k] * np.linalg.norm(M[:3, 0])
        if (c + r < lo).any() or (c - r > hi).any(): continue
        if trees is None: trees = [(n, BVHTree.FromPolygons(b.tolist(), s.tolist())) for n, b, s in B]
        x = v @ M[:3, :3].T + M[:3, 3]; T2 = BVHTree.FromPolygons(x.tolist(), t.tolist())
        for n, T1 in trees:
            q = T1.overlap(T2)
            if q: hits.append((f, n, k, len(q)))
    if f % 20 == 0: print(f, round(time.time() - t0, 1), hits[-3:], flush=True)
np.savez_compressed(a[1], **out); import json; json.dump(hits, open(a[1][:-4] + '.json', 'w'))
import collections; C = collections.defaultdict(list); [C[(n, k)].append(f) for f, n, k, _ in hits]
for (n, k), L in sorted(C.items()): print('HIT', n, k, len(L), 'frames', min(L), '-', max(L))
print('DONE', f0, f1); sys.stdout.flush(); os._exit(0)
