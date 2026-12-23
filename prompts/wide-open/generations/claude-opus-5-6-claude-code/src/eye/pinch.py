"""Our shirt is a thin shell; at the seam of the sleeve and in the neck hole its two sides touch in a few places, and there the cloth crumples into dark specks (seen in 3252, 3354).
heal(V, F, eye) lays the outer side smooth again over each of them. Metres, quads, eye = where we look from. Gives the new points and which faces stay."""
import numpy as np


def normals(V, F):
    a, b, c, d = (V[F[:, i]] for i in range(4)); N = np.cross(c - a, d - b); A = np.linalg.norm(N, axis=1); return N / np.maximum(A, 1e-15)[:, None], A


def crumpled(V, F):
    N, A = normals(V, F); vn = np.zeros_like(V)
    for i in range(4):
        np.add.at(vn, F[:, i], N * A[:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-15)[:, None]; return N, np.stack([(vn[F[:, i]] * N).sum(1) for i in range(4)], 1).min(1)


def heal(V, F, eye, near=.0038, far=.0068):
    V = V.astype(float).copy(); stay = np.ones(len(F), bool); N, turn = crumpled(V, F); m = V[F].mean(1); see = eye - m; see /= np.linalg.norm(see, axis=1, keepdims=True); outer = (N * see).sum(1) > .1
    e = np.sort(np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2), 1); u, n = np.unique(e, axis=0, return_counts=True); P = np.concatenate([V[u[n > 2]].mean(1), m[turn < .5]]); P = P[(P[:, 1] > -.02) & (P[:, 2] > -.26)]; C = []
    while len(P):
        k = np.linalg.norm(P - P[0], axis=1) < .006; C.append(P[k].mean(0)); P = P[~k]
    done = 0
    for c in C:
        r = np.linalg.norm(m - c, axis=1); g = (r > .003) & (r < .013) & outer & (turn > .8)
        if g.sum() < 25:
            continue
        n0 = N[g].mean(0); n0 /= np.linalg.norm(n0); a = np.cross(n0, (0, 0, 1.)); a /= np.linalg.norm(a); b = np.cross(n0, a); f = lambda X: np.stack([(X - c) @ a, (X - c) @ b, (X - c) @ n0], 1); B = lambda q: np.stack([np.ones(len(q)), q[:, 0], q[:, 1], q[:, 0] ** 2, q[:, 0] * q[:, 1], q[:, 1] ** 2], 1)
        q = f(m[g]) * 1e3; w = np.exp(-(np.hypot(q[:, 0], q[:, 1]) / 7) ** 2)[:, None] + .02; k = np.linalg.lstsq(B(q) * w, q[:, 2:3] * w, rcond=None)[0]
        i = np.unique(F[(r < .011) & (outer | (turn < .5))]); q = f(V[i]) * 1e3; h = (B(q) @ k)[:, 0]; t = np.clip((far * 1e3 - np.hypot(q[:, 0], q[:, 1])) / ((far - near) * 1e3), 0, 1); t = t * t * (3 - 2 * t) * (np.abs(h - q[:, 2]) < 6)
        V[i] += ((h - q[:, 2]) * t / 1e3)[:, None] * n0; j = np.nonzero(r < .009)[0]; M, _ = normals(V, F[j]); stay[j[(M @ n0 < .05)]] = False; done += 1
    return V, stay, done


def mend(o, eye=(.0, .20, .06)):
    """the same on Blender's shirt, in place"""
    import bmesh
    me = o.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L)
    if len(L) != 4 * len(me.polygons):
        print("cloth: not all quads, left as it is"); return
    W, stay, n = heal(V.reshape(-1, 3), L.reshape(-1, 4), np.array(eye)); me.vertices.foreach_set("co", W.astype(np.float32).ravel()); b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.nonzero(~stay)[0]], context="FACES_ONLY"); b.to_mesh(me); b.free(); me.update()
    print("cloth: smoothed", n, "places where the two sides touch,", int((~stay).sum()), "faces taken away")
