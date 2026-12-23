"""collide.py -- <film.blend> [first last step] : what touches what. Everything that moves near her (lamps, jar, hands, sleeves, watch, things in the air) against
everything that stands still, and against the camera. CPU only."""
import bpy, sys, os, time, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; f0, f1, st = (int(a[1]), int(a[2]), int(a[3])) if len(a) > 3 else (0, 2399, 6)
T0 = time.time(); cam = sc.camera
def animated(o):
    while o:
        ad = o.animation_data
        if ad and (ad.action or len(ad.nla_tracks)): return True
        if any(m.type in ('MESH_SEQUENCE_CACHE', 'ARMATURE') for m in getattr(o, 'modifiers', [])): return True
        o = o.parent
    return False
tops = [o for o in sc.objects if not o.hide_render or (o.animation_data and o.animation_data.action)]
mov = [o for o in tops if animated(o)]; movset = {o.name for o in mov}
print('objects', len(tops), 'moving', len(mov), round(time.time() - T0, 1), flush=True)
# path of the eye
eye = {}
for f in range(f0, f1 + 1, st): sc.frame_set(f); eye[f] = cam.matrix_world.translation.copy()
E = np.array([eye[f][:] for f in eye])
# static triangles within 2.2 m of the path (3.0 m only for what is big)
V, F, own, names = [], [], [], []; nv = 0
sc.frame_set(f0); dg = bpy.context.evaluated_depsgraph_get(); cache = {}
def mesh_np(o):
    k = o.data.name_full if hasattr(o.data, 'name_full') else o.data.name
    if k not in cache:
        me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); cache[k] = (v.reshape(-1, 3), t.reshape(-1, 3))
    return cache[k]
Es = E[::2]
for ins in dg.object_instances:
    o = ins.object
    if o.type != 'MESH': continue
    root = ins.parent.original if ins.is_instance and ins.parent else o.original
    if root.name in movset: continue
    nm = root.name if not ins.is_instance else (root.instance_collection.name if root.instance_collection else root.name) + ':' + o.original.name
    M = np.array(ins.matrix_world); bb = np.array([M[:3, :3] @ np.array(c[:]) + M[:3, 3] for c in o.bound_box]); lo, hi = bb.min(0), bb.max(0)
    d = np.linalg.norm(np.maximum(0, np.maximum(lo - Es, Es - hi)), axis=1).min()
    if d > 1.9: continue
    v, t = mesh_np(o.original)
    if len(t) == 0: continue
    w = (v @ M[:3, :3].T + M[:3, 3]).astype(np.float32); c = w[t].mean(1); near = np.zeros(len(t), bool)
    for q in range(0, len(Es), 6): near |= ((c - Es[q]) ** 2).sum(1) < 2.0 ** 2
    if not near.any(): continue
    t = t[near]; V.append(w); F.append(t + nv); own += [len(names)] * len(t); names.append(nm); nv += len(w)
V = np.concatenate(V); F = np.concatenate(F); own = np.array(own); print('static triangles near her', len(F), round(time.time() - T0, 1), 's', flush=True)
# slices of depth, so that each tree stays small
z = V[F][:, :, 2].mean(1); H = 1.0; trees = {}
def tree(k):
    if k not in trees:
        m = np.nonzero((z > (k - .15) * H) & (z < (k + 1.15) * H))[0]
        if not len(m): trees[k] = None
        else: u, inv = np.unique(F[m], return_inverse=True); trees[k] = (BVHTree.FromPolygons(V[u].tolist(), inv.reshape(-1, 3).tolist()), m)
    return trees[k]
import bmesh
def hull(o):          # a simple closed skin around the thing
    v, t = mesh_np(o); q = v if len(v) < 1500 else v[:: len(v) // 1500 + 1]; bm = bmesh.new(); [bm.verts.new(p) for p in q.tolist()]
    try: r = bmesh.ops.convex_hull(bm, input=bm.verts)
    except Exception: bm.free(); return None
    bm.verts.ensure_lookup_table(); fs = [[x.index for x in fc.verts] for fc in bm.faces]; bm.verts.index_update(); fs = [[x.index for x in fc.verts] for fc in bm.faces]; vs = np.array([x.co[:] for x in bm.verts]); bm.free(); return vs, fs
hulls = {}; hits = {}; camhits = {}; worst = {}
soft = ('HND_hand', 'SLV_', 'DRS_', 'RBT_')
for f in range(f0, f1 + 1, st):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = np.array(eye[f][:]); k = int(np.floor(e[2] / H))
    # the camera itself
    for kk in (k - 1, k, k + 1):
        T = tree(kk)
        if T:
            p, n, i, d = T[0].find_nearest(Vector(e))
            if d is not None and d < 0.16: camhits.setdefault(names[own[T[1][i]]], []).append((f, round(d, 3)))
    for ins in dg.object_instances:
        o = ins.object
        if o.type != 'MESH': continue
        root = ins.parent.original if ins.is_instance and ins.parent else o.original
        if root.name not in movset or (not ins.is_instance and (o.hide_render)) or root.evaluated_get(dg).hide_render: continue
        M = np.array(ins.matrix_world); c = M[:3, 3]
        if np.linalg.norm(c - e) > 3.0 and not o.name.startswith(soft): continue
        if o.name.startswith(('DRS_', 'RBT_')): continue
        if o.name.startswith(soft):
            me = o.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3); o.to_mesh_clear(); t = t[::5]; u, inv = np.unique(t, return_inverse=True); vs, fs = v[u], inv.reshape(-1, 3).tolist()
        else:
            key = o.original.data.name
            if key not in hulls: hulls[key] = hull(o.original)
            if hulls[key] is None: continue
            vs, fs = hulls[key]; vs = vs @ M[:3, :3].T + M[:3, 3]
        dc = np.linalg.norm(vs - e, axis=1).min()
        if dc < 0.10 and not o.name.startswith(('HND', 'SLV')): camhits.setdefault('MOVING ' + root.name + ':' + o.name, []).append((f, round(float(dc), 3)))
        mt = BVHTree.FromPolygons(vs.tolist(), fs)
        for kk in range(int(np.floor(vs[:, 2].min() / H)), int(np.floor(vs[:, 2].max() / H)) + 1):
            T = tree(kk)
            if not T: continue
            ov = mt.overlap(T[0])
            if ov:
                by = {}
                for i_, j in ov: by.setdefault(names[own[T[1][j]]], []).append(fs[i_])
                for nm, fl in by.items():
                    q = vs[np.unique(np.concatenate([list(x) for x in fl]))]; size = float(np.linalg.norm(q.max(0) - q.min(0))); key_ = (root.name.split('.')[0] + ('' if not ins.is_instance else ':' + o.name), nm); hits.setdefault(key_, []).append(f); w_ = worst.get(key_, (0, 0)); worst[key_] = max(w_, (size, f))
    if (f - f0) // st % 40 == 0: print('frame', f, round(time.time() - T0, 1), 's', len(hits), flush=True)
def runs(L):
    L = sorted(set(L)); r = [[L[0], L[0]]]
    for x in L[1:]:
        if x - r[-1][1] <= st * 2: r[-1][1] = x
        else: r.append([x, x])
    return ' '.join(f'{p}-{q}' for p, q in r)
print('=== CAMERA closer than 16 cm to')
for k_, L in sorted(camhits.items(), key=lambda x: min(d for _, d in x[1])): print('CAM', k_, 'min', min(d for _, d in L), 'm, frames', runs([f for f, _ in L]))
print('=== TOUCHING')
for (m, s), L in sorted(hits.items(), key=lambda x: (x[0][0], x[1][0])): print('HIT', m, '|', s, '|', runs(L), '| crossing up to %.1f cm across, frame %d' % (worst[(m, s)][0] * 100, worst[(m, s)][1]))
print('done', round(time.time() - T0, 1)); sys.stdout.flush(); os._exit(0)
