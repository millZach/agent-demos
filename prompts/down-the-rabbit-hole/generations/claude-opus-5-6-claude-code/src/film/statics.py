"""statics.py -- <film.blend> [reach 2.4] : what stands inside what. Every fixed lamp, pot, book and clock near her path against the furniture and each other. Each thing is
shrunk a little and lifted 4 mm first, so that standing on a shelf does not count. CPU only, about a minute."""
import bpy, sys, os, time, re, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; reach = float(a[1]) if len(a) > 1 else 2.4; T0 = time.time(); cam = sc.camera
def animated(o):
    while o:
        ad = o.animation_data
        if ad and (ad.action or len(ad.nla_tracks)): return True
        if any(m.type in ('MESH_SEQUENCE_CACHE', 'ARMATURE') for m in getattr(o, 'modifiers', [])): return True
        o = o.parent
    return False
E = []; fr = list(range(200, 2170, 12))
for f in fr: sc.frame_set(f); E.append(cam.matrix_world.translation[:])
E = np.array(E); sc.frame_set(700); dg = bpy.context.evaluated_depsgraph_get(); cache = {}; trees = {}
def mesh_np(o):
    k = o.data.name
    if k not in cache:
        me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); cache[k] = (v.reshape(-1, 3), t.reshape(-1, 3))
    return cache[k]
def tree(o):
    k = o.data.name
    if k not in trees: v, t = mesh_np(o); trees[k] = BVHTree.FromPolygons(v.tolist(), t.tolist()) if len(t) else None
    return trees[k]
I = []; mv = {}
for ins in dg.object_instances:
    o = ins.object
    if o.type != 'MESH': continue
    root = ins.parent.original if ins.is_instance and ins.parent else o.original
    if root.name not in mv: mv[root.name] = animated(root) or (root.hide_render and not ins.is_instance)
    if mv[root.name] or o.name.startswith(('ERT', 'HND', 'SLV', 'DRS', 'RBT', 'Plane')): continue
    M = np.array(ins.matrix_world); bb = (np.array([c[:] for c in o.bound_box]) @ M[:3, :3].T) + M[:3, 3]; lo, hi = bb.min(0), bb.max(0); d = np.linalg.norm(np.maximum(0, np.maximum(lo - E, E - hi)), axis=1); j = int(d.argmin())
    if d[j] > reach: continue
    I.append((root.name, o.original, M, lo, hi, float(d[j]), fr[j]))
LO = np.array([i[3] for i in I]); HI = np.array([i[4] for i in I]); print('things near her', len(I), round(time.time() - T0, 1), 's', flush=True)
fam = lambda n: n[:3]; R = {}; PT = {}; n = 0; rng = np.random.default_rng(1)
base = lambda n: re.sub(r'(LAMPV_\w+)$', '', n)
for i, (rn, o, M, lo, hi, d, f) in enumerate(I):
    if fam(o.name) not in ('LMP', 'PRP', 'BK_', 'CLK'): continue
    v, t = mesh_np(o)
    if not len(t): continue
    q = np.nonzero(((LO < hi - .004) & (HI > lo + .004)).all(1))[0]; q = [k for k in q if I[k][0] != rn and k != i]
    if not q: continue
    w = v @ M[:3, :3].T + M[:3, 3]; c = (lo + hi) / 2; w = c + (w - c) * 0.94; w[:, 2] += .004
    if len(t) > 6000: t = t[rng.choice(len(t), 6000, False)]
    for k in q:
        r2, o2, M2, l2, h2, d2, f2 = I[k]
        if fam(o2.name) in ('LMP', 'PRP', 'BK_', 'CLK') and k < i: continue
        T = tree(o2)
        if T is None: continue
        Mi = np.linalg.inv(M2); loc = w @ Mi[:3, :3].T + Mi[:3, 3]; ov = BVHTree.FromPolygons(loc.tolist(), t.tolist()).overlap(T); n += 1
        if ov:
            p = w[np.unique(t[[x[0] for x in ov]])]; s = float(np.linalg.norm(p.max(0) - p.min(0))); key = (rn, base(o.name), r2, o2.name)
            if s > .012: PT[key] = [((p.max(0) + p.min(0)) / 2).tolist()] + p[rng.choice(len(p), min(len(p), 4), False)].tolist(); R[key] = (round(s * 100, 1), round(d, 2), f, [round(float(x), 2) for x in c])
    if time.time() - T0 > 100: print('STOPPED at', i, 'of', len(I)); break
print('pairs tried', n, round(time.time() - T0, 1), 's')
for key, val in sorted(R.items(), key=lambda x: x[1][1]): print('IN', key[1], 'inside', key[3], '| %.1f cm across, %.2f m from her at frame %d, at %s' % (val[0], val[1], val[2], val[3]), '|', key[0], '|', key[2])
# where each of these is seen best: largest in the picture, inside it, with nothing in front
from bpy_extras.object_utils import world_to_camera_view as w2c
from mathutils import Vector
import json
best = {}
for f in range(200, 2170, 6):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = cam.matrix_world.translation.copy()
    for key, val in R.items():
        for c in PT[key]:
            p = Vector(c); d = (p - e).length
            if d > 3.2: continue
            v = w2c(sc, cam, p)
            if v.z <= 0 or not (0.02 < v.x < .98 and .02 < v.y < .98): continue
            size = val[0] / 100 / d
            if size <= best.get(key, (0,))[0]: continue
            hit, loc, *_ = sc.ray_cast(dg, e, (p - e).normalized(), distance=d - 0.06)
            tries = 0; o = e
            while hit and tries < 6 and any(k in (_[2].name if _[2] else '') for k in ('glass', 'dome', 'flame')): o = loc + (p - e).normalized() * .002; hit, loc, *_ = sc.ray_cast(dg, o, (p - e).normalized(), distance=max(d - .06 - (o - e).length, .001)); tries += 1
            if hit: continue
            best[key] = (size, f, round(v.x, 3), round(1 - v.y, 3), round(d, 2))
print('SEEN', len(best), 'of', len(R), round(time.time() - T0, 1), 's')
L = sorted(best.items(), key=lambda x: -x[1][0]); json.dump([[k[1], k[3], *v, k[0], k[2]] for k, v in L], open(a[2] if len(a) > 2 else 'cache/seen.json', 'w'))
for k, v in L[:70]: print('SEE %.3f frame %d at %.2f %.2f, %.2f m' % v, k[1], '|', k[3], '|', k[0], '|', k[2])
print('done'); sys.stdout.flush(); os._exit(0)
