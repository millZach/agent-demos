"""Checks on world 5's finished geometry (W5_CHECK=1): nothing inside the tile's globe, nothing past the sky globe, nothing between the camera and the tile."""
from base import *
def run(W):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); near, far, tri, ni, cache, inst = [], [], 0, 0, {}, {}
    for it in dg.object_instances:
        ob = it.object
        if ob.type != 'MESH' or not len(ob.data.vertices) or not ob.name.startswith('W5_'): continue
        k = ob.data.name
        if k not in cache: v = np.empty(len(ob.data.vertices) * 3, 'f4'); ob.data.vertices.foreach_get('co', v); cache[k] = v.reshape(-1, 3)
        M = np.array(it.matrix_world); v = cache[k]; c = (v.min(0) + v.max(0)) / 2; rad = np.linalg.norm(v - c, axis=1).max() * np.linalg.norm(M[:3, :3], axis=0).max(); p = M[:3, :3] @ c + M[:3, 3]; ni += 1; tri += len(ob.data.polygons)
        if np.linalg.norm(p) - rad < 3.2: near.append((ob.name, v @ M[:3, :3].T + M[:3, 3]))
        if np.linalg.norm(p) + rad > 39.2: q = np.linalg.norm(v @ M[:3, :3].T + M[:3, 3], axis=1).max(); far.append((round(float(q), 2), ob.name))
    r = {}
    for n, P in near: r[n] = min(r.get(n, 9), float(np.linalg.norm(P, axis=1).min()))
    print('CHECK instances', ni, 'faces shown', tri, 'unique', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('W5_') and len(o.users_collection) and o.users_collection[0] is W.lib)); print('CHECK closest to the origin (must be .1563 or more)', sorted((round(v, 4), n) for n, v in r.items())[:6]); print('CHECK furthest out (must be under 40)', sorted(far)[-5:])
    names = [n for n, _ in near]; P = np.concatenate([p for _, p in near]); own = np.concatenate([np.full(len(p), j) for j, (_, p) in enumerate(near)]); worst = {}
    for f in range(908, 1124, 6):
        fr, i, u = state(f); d = R * math.exp(-u * LN); e = cam_dir(fr['az'], fr['el']); q = P - d * e; far_ = np.linalg.norm(q, axis=1); ray = q / far_[:, None]; b = -d * (ray @ e); disc = b * b - (d * d - RC * RC); hit = (b > 0) & (disc > 0) & (far_ < b - np.sqrt(np.maximum(disc, 0)) - 1e-5)      # the ray through this point would meet the ball further on
        if hit.any():
            q_ = 1 - np.arccos(np.clip(-(ray @ e), -1, 1)) / math.asin(RC / d)      # 0 at the edge of the ball, 1 in its middle
            for j in np.unique(own[hit]): worst.setdefault(names[j], {})[f] = round(100 * float(q_[hit & (own == j)].max()), 1)
    print('CHECK covers the rim of the tile, deepest bite in % of its radius per frame:', worst or 'nothing'); print('CHECK done', flush=True)
