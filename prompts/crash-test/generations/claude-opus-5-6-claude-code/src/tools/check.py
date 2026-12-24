"""blender -b --factory-startup -P tools/check.py -- <part name>      no graphics card needed. Checks parts/<name>.blend"""
import sys; sys.path.insert(0, '/work/crash/src')
from kit import *
name = sys.argv[sys.argv.index('--') + 1]; fresh(); c = load(name); bad = 0; tot = 0; lo, hi = np.full(3, 9e9), np.full(3, -9e9)
for o in c.all_objects:
    e = []
    if o.type != 'MESH': print('XX', o.name, 'is a', o.type); bad += 1; continue
    if any(abs(a - b) > 1e-6 for r, s in zip(o.matrix_world, Matrix()) for a, b in zip(r, s)): e.append('transform not applied')
    if o.modifiers: e.append('modifiers left')
    k = o.get('kind')
    if k not in ('sheet', 'solid'): e.append(f'kind is {k}')
    me = o.data; n = len(me.vertices); tot += n; v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    if n == 0 or not np.isfinite(v).all(): e.append('empty or not finite'); print('XX', o.name, e); bad += 1; continue
    lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
    for m in me.materials:
        if m is None or m.name.split('.')[0] not in FINISH: e.append(f'finish {m and m.name}')
    bm = bmesh.new(); bm.from_mesh(me); over = sum(len(x.link_faces) > 2 for x in bm.edges); open_ = sum(len(x.link_faces) < 2 for x in bm.edges); wind = sum(len(x.link_faces) == 2 and not x.is_contiguous for x in bm.edges); loose = sum(not x.link_faces for x in bm.verts)
    if over: e.append(f'{over} edges with more than 2 faces')
    if wind: e.append(f'{wind} edges with flipped neighbours')
    if loose: e.append(f'{loose} loose vertices')
    if k == 'solid':
        if open_: e.append(f'{open_} open edges in a solid')
        elif bm.calc_volume(signed=True) <= 0: e.append('inside out')
    bm.free()
    if e: bad += 1; print('XX', o.name, '; '.join(e))
print(f'{name}: {len(c.all_objects)} parts, {tot} vertices, x {lo[0]:.3f}..{hi[0]:.3f} y {lo[1]:.3f}..{hi[1]:.3f} z {lo[2]:.3f}..{hi[2]:.3f}'); print('CHECK', 'FAILED, parts with faults: %d' % bad if bad else 'OK')
