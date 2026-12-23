"""Which objects jump, appear or vanish between frames (posing only, no rendering):
blender -b --factory-startup --python film/objjumps.py -- <from> <to> [what=A] [parts,comma]"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy
import numpy as np
import build, stage

a = sys.argv[sys.argv.index('--') + 1:]
lo, hi, what = int(a[0]), int(a[1]), a[2] if len(a) > 2 else 'A'
parts = set(a[3].split(',')) if len(a) > 3 else stage.needs(lo / 60, what)
if hasattr(build, 'setup_scene'):
    build.setup_scene((640, 360), 8, 0.1, gpu=False)
film = build.Film(parts)


def shot(f):
    film.apply(f, what)
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for i in dg.object_instances:
        ob = i.object
        if i.is_instance or ob.type not in ('MESH', 'CURVES', 'LIGHT', 'POINTCLOUD'):
            continue
        name, m = ob.name, np.array(i.matrix_world)
        if ob.original.hide_render:
            continue
        if ob.type == 'LIGHT':
            out[name] = np.append(m[:3, 3], ob.data.energy)[None]
            continue
        d = ob.data
        pts = d.vertices if ob.type == 'MESH' else d.points
        n = len(pts)
        if not n:
            continue
        co = np.empty(n * 3, np.float32)
        (pts.foreach_get('co', co) if ob.type == 'MESH' else pts.foreach_get('position', co))
        co = co.reshape(-1, 3)[::max(1, n // 4000)]
        out[name] = co @ m[:3, :3].T + m[:3, 3]
    return out


S = {}
for f in range(lo - 2, hi + 2):
    S[f] = shot(f)
    print('POSED', f, len(S[f]), flush=True)


def step(f, k):
    p, q = S[f - 1].get(k), S[f].get(k)
    return None if p is None or q is None or p.shape != q.shape else np.linalg.norm(q - p, axis=1)


found = []
for f in range(lo, hi):
    for k in set(S[f]) | set(S[f - 1]):
        d = step(f, k)
        if d is None:
            if k in S[f] and k in S[f - 1]:
                found.append((3.0, f, k, 'other number of points %d -> %d' % (len(S[f - 1][k]), len(S[f][k]))))
            else:
                found.append((4.0, f, k, 'appears' if k in S[f] else 'vanishes'))
            continue
        x, y = step(f - 1, k), step(f + 1, k)
        if x is None or y is None:
            continue
        e = d - 2.0 * np.maximum(x, y)
        if (e > 0.02).sum() > 0:
            found.append((float(np.sort(e)[-max(1, len(e) // 200)]) , f, k, 'moves %.3f m, its neighbours %.3f; %d of %d points jump, at %s' % (
                d[e.argmax()], max(x[e.argmax()], y[e.argmax()]), (e > 0.02).sum(), len(e), np.round(S[f][k][e.argmax()], 2))))
for x in sorted(found, key=lambda x: (x[1], -x[0])):
    if not any(w in x[2] for w in ('rain', 'drip', 'splash', 'breath', 'drop')):
        print('JUMP %.3f frame %d %s: %s' % x)
print('DONE', len(found))
