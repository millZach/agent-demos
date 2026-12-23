"""bl shutter.py -- <section.blend> [step 8] : does anything change while the shutter is open (-.25 to +.25 of a frame) that motion blur cannot follow?
Compares every object, copy and moving mesh at the two ends: things that come or go, meshes whose number of points changes, copies that jump (numbered differently), and lists geometry nodes. Processor only."""
import bpy, sys, os, re, time, collections, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; p = a[0]; step = int(a[1]) if len(a) > 1 else 8; m = re.search(r'_(\d{4})_(\d{4})\.blend$', p); A, B = int(m[1]), int(m[2]); t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(p)); s = bpy.context.scene
gn = [g.name for g in bpy.data.node_groups if g.type == 'GEOMETRY']; us = [(o.name, k.name) for o in bpy.data.objects for k in o.modifiers if k.type == 'NODES']; ps = [o.name for o in bpy.data.objects if o.particle_systems]
print(f'SHUTTER {A}-{B} blur {s.render.use_motion_blur} shutter {s.render.motion_blur_shutter} position {s.render.motion_blur_position}; geometry node groups {len(gn)} {gn[:6]}; objects with nodes {len(us)} {us[:6]}; particle systems {len(ps)}', flush=True)
def snap(f, sub):
    s.frame_set(f, subframe=sub) if sub >= 0 else s.frame_set(f - 1, subframe=1 + sub); dg = bpy.context.evaluated_depsgraph_get(); I = {}; V = {}
    for i in dg.object_instances:
        o = i.object
        if o.type not in ('MESH', 'CURVES', 'CURVE', 'POINTCLOUD', 'LIGHT') or not i.show_self: continue
        k = (i.parent.original.name if i.is_instance and i.parent else '', o.original.name if o.original else o.name, tuple(i.persistent_id) if i.is_instance else ()); I[k] = np.array(i.matrix_world)
        if o.type == 'MESH' and not i.is_instance and (o.original.modifiers or o.original.data.shape_keys):
            n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); V[o.original.name] = v.reshape(-1, 3).copy()
    return I, V, np.array(s.camera.evaluated_get(dg).matrix_world)
bad = collections.defaultdict(list); far = []; n = 0
for f in range(A, B + 1, step):
    IA, VA, ca = snap(f, -.25); IB, VB, cb = snap(f, .25); n += 1; ia, ib = np.linalg.inv(ca), np.linalg.inv(cb)
    for k in set(IA) ^ set(IB): bad['comes or goes inside the shutter', k[1]].append(f)
    K = [k for k in IA if k in IB]; X = np.stack([ia @ IA[k] for k in K])[:, :3, 3]; Y = np.stack([ib @ IB[k] for k in K])[:, :3, 3]; d = np.linalg.norm(X - Y, axis=1); z = np.maximum(-np.minimum(X[:, 2], Y[:, 2]), .15); q = d / z      # how far it moves over the picture, in units of its distance (1 = about 1900 pixels)
    med = np.median(q)
    for i in np.where((q > .20) & (d > .30))[0]: bad['jumps while the shutter is open', K[i][1]].append((f, round(float(d[i]), 2), round(float(z[i]), 2)))
    for k in VA:
        if k not in VB: bad['mesh gone at the end', k].append(f)
        elif len(VA[k]) != len(VB[k]): bad['number of points changes', k].append((f, len(VA[k]), len(VB[k])))
        else:
            e = np.linalg.norm(VA[k] - VB[k], axis=1); far.append((float(e.max()), k, f))
            if e.max() > .12: bad['points jump inside the mesh', k].append((f, round(float(e.max()), 3), int((e > .12).sum())))
for (w, k), v in sorted(bad.items()): print(f'FOUND {A}-{B} {w}: {k} in {len(v)} frames, {v[:4]}', flush=True)
far.sort(reverse=True); print(f'SHUTTER DONE {A}-{B}: {n} frames, {len(K)} things, {len(VA)} moving meshes, fastest cloth or mesh point inside one shutter {[(round(x, 3), k, f) for x, k, f in far[:3]]}, {time.time() - t0:.0f} s', flush=True)
