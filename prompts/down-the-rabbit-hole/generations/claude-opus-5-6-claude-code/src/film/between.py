"""between.py -- <film.blend> <frames,> : her hands and sleeves a quarter frame before and after each frame: how far do points stray from where the whole frames say they should be"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; FR = [int(x) for x in a[1].split(',')]; sc.render.use_simplify = False
O = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('HND_hand', 'SLV_')) and 'sleeve' not in o.name[:10]]
def pts(q):
    sc.frame_set(int(np.floor(q)), subframe=float(q - np.floor(q))); dg = bpy.context.evaluated_depsgraph_get(); r = {}; cam = np.array(sc.camera.evaluated_get(dg).matrix_world.inverted())
    for o in O:
        e = o.evaluated_get(dg)
        if e.hide_render: continue
        m = e.to_mesh(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3)[::37]; M = cam @ np.array(e.matrix_world); r[o.name] = v @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear()
    return r
bad = 0
for f in FR:
    P = {d: pts(max(f + d, -0.25)) for d in (-.25, 0, .25)}
    for n in P[0]:
        t = []
        for d in (-.25, .25):
            if n in P[d] and len(P[d][n]) == len(P[0][n]): t.append(float(np.linalg.norm(P[d][n] - P[0][n], axis=1).max()))
            else: t.append(9.0)
        if max(t) > .03: bad += 1; print('STRAY frame', f, n, 'before %.3f m after %.3f m' % tuple(t))
print('frames', len(FR), 'strays', bad); sys.stdout.flush(); os._exit(0)
