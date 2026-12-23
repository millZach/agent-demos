"""Join the parts into assets/earth.blend and write assets/earth.json. bl merge.py"""
from mathutils.bvhtree import BVHTree
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ertlib import *
import plan
from mathutils import Quaternion
wipe(); sc = bpy.context.scene
for part in ('leaves', 'small', 'mouth', 'passage'):
    if not os.path.exists(PARTS + part + '.blend'):
        print('MISSING', part); continue
    cs = load(part)
    for n, c in cs.items():
        if n.startswith('ERT_'):
            sc.collection.children.link(c)
    for coll_ in (bpy.data.materials, bpy.data.images):
        for x in list(coll_):
            m = re.match(r'(.+)\.\d{3}$', x.name)
            if m and m.group(1) in coll_ and (isinstance(x, bpy.types.Material) or coll_[m.group(1)].filepath == x.filepath):
                x.user_remap(coll_[m.group(1)]); coll_.remove(x)
# undersides of the leaves: keep more of the photographed vein detail
for m_ in bpy.data.materials:
    if m_.name.startswith('ERT_leaf_'):
        for l_ in m_.node_tree.links:
            if l_.from_socket.name == 'Backfacing':
                l_.to_node.inputs[1].default_value = .28
# leaves blown a little way into the passage, and a few on the well floor by the wall
P = bpy.data.collections.get('ERT_passage')
if P and bpy.data.meshes.get('ERT_leaf_01'):
    r = np.random.default_rng(4); pool = [m for m in bpy.data.meshes if m.name.startswith(('ERT_leaf_', 'ERT_heapleaf_'))]; pool.sort(key=lambda m: m.name)
    V_ = []; F_ = []; k_ = 0        # the real floor under them, so that every leaf lies on stone
    for o in P.objects:
        if o.type != 'MESH' or o.name.startswith('ERT_passage__leaf'): continue
        me = o.data; co = np.zeros(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); W_ = np.array(o.matrix_basis); co = co.reshape(-1, 3) @ W_[:3, :3].T + W_[:3, 3]; ok = (co[:, 2] < .10) & (co[:, 2] > -.10) & (np.abs(co[:, 0]) < 1.7) & (co[:, 1] > 1)
        if not ok.any(): continue
        me.calc_loop_triangles(); t_ = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t_); t_ = t_.reshape(-1, 3); t_ = t_[ok[t_].all(1)]; new = np.cumsum(ok) - 1; V_.append(co[ok]); F_.append(new[t_] + k_); k_ += int(ok.sum())
    bvh = BVHTree.FromPolygons(np.concatenate(V_).tolist(), np.concatenate(F_).tolist(), all_triangles=True); print('floor for leaves', k_)
    for i in range(230):
        y = 1.5 + abs(r.normal()) * (1.1 if i < 130 else 2.8) if i < 205 else r.uniform(5.8, 14); hw = .72 if y < 5.7 else 1.33; x = r.choice([-1, 1]) * (hw - abs(r.normal()) * .16) if r.random() < .62 else r.uniform(-hw, hw)
        me = pool[int(r.integers(0, len(pool)))]; co = np.zeros(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); s = r.uniform(.8, 1.1)
        q = Quaternion(Vector((r.normal(), r.normal(), 0)).normalized(), r.normal() * .10 + (math.pi if r.random() < .5 else 0)) @ Quaternion((0, 0, 1), r.uniform(0, 6.28)); R = np.array(q.to_matrix()); zmin = (co.reshape(-1, 3) @ R.T)[:, 2].min() * s
        o = bpy.data.objects.new(f'ERT_passage__leaf{i:03d}', me); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q; o.scale = (s,) * 3; w_ = co.reshape(-1, 3) @ R.T * s; w_ = w_[::max(1, len(w_) // 60)]; gaps = []
        for q_ in w_:
            hit = bvh.ray_cast(Vector((x + q_[0], y + q_[1], .3)), Vector((0, 0, -1)), 1.)
            if hit[0] is not None: gaps.append(q_[2] - hit[0].z)
        if not gaps or np.ptp(w_[:, 2]) > .060: bpy.data.objects.remove(o); continue
        o.location = (x, y, -float(np.percentile(gaps, 6)) + .0005); P.objects.link(o)
bpy.context.view_layer.update()
hp = bpy.data.collections.get('ERT_heap')      # nothing may stand up like a flagpole in her face
for o in list(hp.objects) if hp else []:
    zs = [(o.matrix_world @ Vector(v)).z for v in o.bound_box]
    if o.name != 'ERT_heap__core' and (max(zs) > .72 or min(zs) < -.06):
        print('dropped from the heap', o.name, o.data.name, round(min(zs), 2), round(max(zs), 2)); bpy.data.objects.remove(o)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
base = {a['name']: a for a in plan.planned()}; L = []; bad = 0
for c in sorted(sc.collection.children, key=lambda c: c.name):
    lo = np.full(3, 1e9); hi = -lo; t = 0
    for o in c.all_objects:
        b = np.array([o.matrix_world @ Vector(v) for v in o.bound_box]); lo = np.minimum(lo, b.min(0)); hi = np.maximum(hi, b.max(0)); t += tris(o.data)
        bad += len(o.modifiers)
    a = base.get(c.name, dict(name=c.name, kind='loose', moving=[], note='')); w, d, h = (hi - lo).round(4).tolist()
    a.update(w=w, d=d, h=h, tris=int(t), min=lo.round(3).tolist(), max=hi.round(3).tolist(), objects=len(c.all_objects))
    if a['note'] == 'planned size':
        a['note'] = {'root': 'origin where it leaves the wall (wall plane Y=0), grows to -Y and down', 'leaf': 'centred, lies flat with the tip to +Y; colour varies per copy through Object Info Random', 'stic': 'centred, along X', 'clod': 'centred', 'dais': 'centred near the middle of mass', 'peta': 'centred'}.get(c.name[4:8], '')
    if c.name == 'ERT_heap':
        a['note'] += ' Leaves and sticks are objects sharing 50 meshes; the resting places come from a rigid body drop.'
    L.append(a); print(c.name, w, d, h, t, len(c.all_objects))
for i in bpy.data.images:
    if i.source == 'FILE':
        i.filepath = os.path.realpath(bpy.path.abspath(i.filepath))
miss = [i.filepath for i in bpy.data.images if i.source == 'FILE' and not os.path.exists(bpy.path.abspath(i.filepath))]
print('modifiers left', bad, 'missing images', miss, 'lights/cams', len(bpy.data.lights), len(bpy.data.cameras), 'materials', len(bpy.data.materials), 'images', len(bpy.data.images))
out = ROOT + 'assets/earth.blend'; tmp = ROOT + 'cache/earth/earth_tmp.blend'
bpy.ops.wm.save_as_mainfile(filepath=tmp, check_existing=False, relative_remap=False); os.replace(tmp, out); plan.write(L)
print('WROTE', out, os.path.getsize(out) // 2 ** 20, 'MB', len(L), 'assets')
