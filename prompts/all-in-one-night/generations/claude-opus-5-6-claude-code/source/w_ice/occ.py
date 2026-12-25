"""closeness of other metal, baked per vertex into the attribute "occ" (1 = free, 0 = shut in). Takes the place of the Ambient Occlusion node, which makes OptiX compile for minutes"""
from lib import *
from mathutils.bvhtree import BVHTree
def islands(n, E):
    """number of the connected part every vertex belongs to"""
    L = np.arange(n)
    while True:
        a, b = L[E[:, 0]], L[E[:, 1]]; m = np.minimum(a, b); K = L.copy(); np.minimum.at(K, a, m); np.minimum.at(K, b, m); K = K[K]; K = K[K]
        if (K == L).all(): return L
        L = K
def rays(n, k, up):
    """k directions round every normal n, cosine weighted, turned by a different angle at every vertex"""
    i = np.arange(k); r = np.sqrt((i + .5) / k); z = np.sqrt(1 - r * r) if up else np.full(k, .9); r = r if up else np.sqrt(1 - z * z); a = i * 2.399963 + np.random.default_rng(3).random(len(n))[:, None] * 6.2832
    h = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]); u = np.cross(n, h); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(n, u)
    return u[:, None] * (r * np.cos(a))[..., None] + w[:, None] * (r * np.sin(a))[..., None] + n[:, None] * np.broadcast_to(z, a.shape)[..., None]
def bake(C, mat, dist=.0075, k=20):
    done = {}
    for o in [o for o in C.all_objects if o.type == "MESH" and mat in list(o.data.materials)]:
        m = o.data
        if m.name in done: continue
        bpy.context.view_layer.update(); sc = np.mean([abs(x) for x in o.matrix_world.to_scale()]); d = dist / sc; e = d * .012; nv = len(m.vertices)
        V = np.empty(nv * 3, np.float32); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); Nn = np.empty(nv * 3, np.float32); m.vertices.foreach_get("normal", Nn); Nn = Nn.reshape(-1, 3).astype(float); bad = np.linalg.norm(Nn, axis=1) < .5; Nn[bad] = (0, 0, 1)
        E = np.empty(len(m.edges) * 2, np.int32); m.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); mi = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get("material_index", mi); F = np.empty(len(m.polygons) * 3, np.int32); m.polygons.foreach_get("vertices", F); F = F.reshape(-1, 3)
        T = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True); cast = T.ray_cast; use = np.zeros(nv, bool); use[F[mi == list(m.materials).index(mat)].ravel()] = True; idx = np.nonzero(use)[0]
        def free(ix, n, k_, far, up=True):
            D = rays(n, k_, up); P = V[ix] + n * e; return np.array([sum(cast(p, q, far)[0] is None for q in dd) / k_ for p, dd in zip(P.tolist(), D.tolist())])
        # which side of a part is seen: the one from which more rays get away
        L = islands(nv, E)[idx]; q = np.random.default_rng(1).permutation(len(idx)); u, inv = np.unique(L[q], return_inverse=True); srt = np.argsort(inv, kind="stable"); st = np.searchsorted(inv[srt], np.arange(len(u))); rank = np.empty(len(q), int); rank[srt] = np.arange(len(q)) - st[inv[srt]]; pick = rank < 10
        ix = idx[q[pick]]; s_ = free(ix, Nn[ix], 6, .3 / sc) - free(ix, -Nn[ix], 6, .3 / sc); vote = np.zeros(len(u)); np.add.at(vote, inv[pick], s_); side = np.empty(len(idx)); side[q] = np.where(vote < -1e-9, -1.0, 1.0)[inv]
        a = np.ones(nv); a[idx] = free(idx, Nn[idx] * side[:, None], k, d); w = np.ones(nv); b = a.copy(); ok = use[E].all(1); np.add.at(b, E[ok, 0], a[E[ok, 1]] * .5); np.add.at(b, E[ok, 1], a[E[ok, 0]] * .5); np.add.at(w, E[ok, 0], .5); np.add.at(w, E[ok, 1], .5); a = b / w
        q_ = m.attributes.get("occ") or m.attributes.new("occ", "FLOAT", "POINT"); q_.data.foreach_set("value", a.astype(np.float32)); done[m.name] = 1
        print(f"occ {o.name}: {len(idx)} of {nv} vertices, {len(u)} parts, {int((vote < -1e-9).sum())} turned, scale {sc:.3f}, mean {a[idx].mean():.3f}, darkest {a[idx].min():.2f}", flush=True)
