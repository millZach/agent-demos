"""Cuts a stretch out of film.blend that holds only what the camera can see, or be lit and mirrored by, in that stretch. Saves memory and loading time.
bl section.py <film.blend> <out.blend> <first frame> <last frame> [--far 30]
Frames on a boundary are rendered from both neighbours and compared before the real render (see join test).
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector, Matrix
T0 = time.time(); argv = sys.argv[sys.argv.index('--') + 1:]; src, out, a, b = argv[0], argv[1], int(argv[2]), int(argv[3])
FAR = float(argv[argv.index('--far') + 1]) if '--far' in argv else 30.0
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene; cam = sc.camera


def loc(o):
    m = o.matrix_basis.copy()
    while o.parent: m = o.matrix_parent_inverse @ m; o = o.parent; m = o.matrix_basis @ m
    return m


CB = {}
def coll_box(c):
    if c.name not in CB:
        P = [(loc(o) @ Vector(p))[:] for o in c.all_objects if o.type == 'MESH' for p in o.bound_box] or [(0, 0, 0)]; P = np.array(P); lo, hi = P.min(0), P.max(0); CB[c.name] = (lo, hi)
    return CB[c.name]


objs, C, R = [], [], []
keep = set()
for o in sc.objects:
    if o.type == 'MESH': P = np.array([p[:] for p in o.bound_box]); lo, hi = P.min(0), P.max(0)
    elif o.type == 'EMPTY' and o.instance_type == 'COLLECTION' and o.instance_collection: lo, hi = coll_box(o.instance_collection)
    elif o.type == 'LIGHT': lo, hi = np.full(3, -.1), np.full(3, .1)
    else: keep.add(o.name); continue
    if any(m.type in ('MESH_SEQUENCE_CACHE', 'ARMATURE', 'SURFACE_DEFORM', 'MESH_DEFORM') for m in o.modifiers): c = (lo + hi) / 2; h = np.maximum((hi - lo) / 2, 0.8); lo, hi = c - h, c + h
    objs.append(o); C.append(lo); R.append(hi)
LO, HI = np.array(C), np.array(R); n = len(objs); seen = np.zeros(n, bool); shown = np.zeros(n, bool)
CORN = np.stack([np.stack([np.where(k & 1, HI[:, 0], LO[:, 0]), np.where(k & 2, HI[:, 1], LO[:, 1]), np.where(k & 4, HI[:, 2], LO[:, 2]), np.ones(n)], -1) for k in range(8)], 1)      # n x 8 x 4
light = np.array([o.type == 'LIGHT' or (o.type == 'EMPTY' and any(x.type == 'LIGHT' for x in o.instance_collection.all_objects)) for o in objs])
for f in sorted(set(list(range(a, b + 1, 10)) + [b])):
    sc.frame_set(f); M = np.array([[x for row in o.matrix_world for x in row] for o in objs]).reshape(n, 4, 4); W = np.einsum('nij,nkj->nki', M, CORN)[:, :, :3]
    vis = np.array([not o.hide_render for o in objs]); cm = np.array(cam.matrix_world); p = cm[:3, 3]; L = (W - p) @ cm[:3, :3]; x, y, z = L[..., 0], L[..., 1], -L[..., 2]; kx, ky = 0.6667 * 1.12, 0.375 * 1.14
    outside = (z < 0).all(1) | (x > kx * np.maximum(z, 0) + .05).all(1) | (x < -kx * np.maximum(z, 0) - .05).all(1) | (y > ky * np.maximum(z, 0) + .05).all(1) | (y < -ky * np.maximum(z, 0) - .05).all(1)
    det = np.abs(np.linalg.det(M)) > 1e-12; q = np.where(det[:, None], np.einsum('nij,j->ni', np.linalg.inv(np.where(det[:, None, None], M, np.eye(4))), np.r_[p, 1])[:, :3], 0); q = np.clip(q, LO, HI); d = np.linalg.norm(np.einsum('nij,nj->ni', M, np.c_[q, np.ones(n)])[:, :3] - p, axis=1)
    near = d < (8.5 if -40.5 < p[2] < -12.6 else 3.6); ok = vis & det & ((~outside & (d < FAR)) | near | (light & (d < 34))); seen |= ok; shown |= vis
names = {o.name for o, s in zip(objs, seen) if s} | keep
for nme in list(names):          # parents and helpers of what stays
    o = bpy.data.objects[nme]; q = o.parent
    while q: names.add(q.name); q = q.parent
    for m in o.modifiers:
        for k in ('object', 'target'):
            q = getattr(m, k, None)
            if isinstance(q, bpy.types.Object): names.add(q.name)
drop = [o for o in list(sc.objects) if o.name not in names and o.type != 'CAMERA']; tot = len(sc.objects)
bpy.data.batch_remove(drop); bpy.ops.outliner.orphans_purge(do_recursive=True, do_linked_ids=True, do_local_ids=True)
tris = sum(len(m.loop_triangles) or sum(max(0, p.loop_total - 2) for p in m.polygons) if len(m.polygons) < 2000 else len(m.loops) - 2 * len(m.polygons) for m in bpy.data.meshes); px = sum(min(1, (2048 / max(i.size[0], i.size[1], 1)) ** 2) * i.size[0] * i.size[1] for i in bpy.data.images if i.users)
sc.frame_start, sc.frame_end = a, b; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out) + '.tmp.blend', compress=False); os.replace(os.path.abspath(out) + '.tmp.blend', out)
print(f'SECTION {out} frames {a}-{b}: {len(sc.objects)} of {tot} objects, {tris / 1e6:.2f} M unique triangles, {len(bpy.data.images)} pictures {px / 1e6:.0f} Mpx at 2048, {time.time() - T0:.0f} s', flush=True); os._exit(0)
