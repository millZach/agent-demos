"""Where a patient's bill goes against the furniture, posed only, no card. -- <patient> <from> <to> <step>
Prints the bill's path in plan and height, and every piece of furniture any part of the bird's head or bill enters."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, stage
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
who, a, b, step = sys.argv[sys.argv.index('--') + 1], *map(int, sys.argv[sys.argv.index('--') + 2:])
build.setup_scene((480, 270), 1, 0.02, gpu=False)
what = stage.passes(a)[0][0]
film = build.Film(stage.needs(a / 60, what))
film.apply(a, what)
bpy.context.view_layer.update()
import shots
at = shots.ACTORS[who]
dg = bpy.context.evaluated_depsgraph_get()
def verts(o):
    m = o.evaluated_get(dg).data
    v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', v)
    w = np.array(o.matrix_world); return v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
near = []
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.hide_render and len(o.data.vertices):
        n = o.name
        if n.startswith('dayroom'): near.append(o)
print('CHECK day room parts', len(near), flush=True)
trees = {}
for o in near:
    if any(k in o.name for k in ('haze', 'glow', 'pane', 'air')): continue
    m = o.evaluated_get(dg).data
    v = verts(o)
    if len(v) > 4_000_000 or not ((np.abs(v[:, 0] - at['x']) < 1.6) & (np.abs(v[:, 1] - at['y']) < 1.6)).any(): continue
    trees[o.name] = BVHTree.FromPolygons([Vector(p) for p in v], [tuple(p.vertices) for p in m.polygons])
print('CHECK trees', {k: 1 for k in trees}.keys(), flush=True)
for f in range(a, b, step):
    film.apply(f, what); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    cam = bpy.context.scene.camera.matrix_world.translation
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or 'beak' not in o.name.lower() and 'bill' not in o.name.lower(): continue
        v = verts(o)
        if np.hypot(*(v[:, :2].mean(0) - (at['x'], at['y']))) > 1.2: continue
        d = np.hypot(v[:, 0] - at['x'], v[:, 1] - at['y'])
        tip = v[d.argmax()]
        hits = {}
        pick = v[::max(1, len(v) // 600)]
        for name, t in trees.items():
            q = [t.find_nearest(Vector(p), 0.05) for p in pick]
            g = [x[3] for x in q if x[0] is not None]
            if g: hits[name] = '%.0f mm x%d' % (1000 * min(g), len(g))
        print('CHECK %d %s tip %.2f %.2f %.2f  min %s max %s cam %.2f %.2f %.2f near %s' % (f, o.name, *tip, v.min(0).round(2), v.max(0).round(2), *cam, hits), flush=True)
